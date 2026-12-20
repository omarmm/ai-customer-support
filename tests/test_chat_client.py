import httpx
import pytest

from app.devtools import chat


def make_transport(replies):
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/v1/dev/token":
            return httpx.Response(200, json={"token": "t", "customer_id": 1, "name": "Alice"})
        return httpx.Response(200, json=replies.pop(0))

    return httpx.MockTransport(handler), seen


def run(monkeypatch, capsys, inputs, replies):
    transport, seen = make_transport(replies)
    real = httpx.Client
    monkeypatch.setattr(chat.httpx, "Client", lambda **kw: real(transport=transport, **kw))
    lines = iter(inputs)
    monkeypatch.setattr("builtins.input", lambda _="": next(lines))
    assert chat.main([]) == 0
    return capsys.readouterr().out, seen


def reply(text, pending=None):
    return {"text": text, "citations": [], "pending_confirmation": pending,
            "needs_human": False, "reason_code": None, "correlation_id": "c"}


def test_confirm_flow_sends_token_once(monkeypatch, capsys):
    pending = {"token": "TOK", "tool": "request_refund", "order_id": 5, "amount": "10.00"}
    out, seen = run(monkeypatch, capsys, ["refund order 5", "/yes", "/yes", "/quit"],
                    [reply("Please confirm.", pending), reply("Done.")])

    messages = [r for r in seen if r.url.path == "/v1/support/messages"]
    assert len(messages) == 2
    assert b'"confirmation_token":"TOK"' in messages[1].content.replace(b" ", b"")
    assert "nothing to confirm" in out and "2 requests" in out
    assert "TOK" not in out  # the confirmation token is never printed


def test_no_drops_proposal_without_calling_api(monkeypatch, capsys):
    pending = {"token": "TOK", "tool": "request_refund", "order_id": 5, "amount": "10.00"}
    out, seen = run(monkeypatch, capsys, ["refund", "/no", "/yes", "/quit"],
                    [reply("Confirm?", pending)])

    assert len([r for r in seen if r.url.path == "/v1/support/messages"]) == 1
    assert "dropped" in out


def test_unreachable_server_returns_error(monkeypatch, capsys):
    def boom(request):
        raise httpx.ConnectError("x")

    real = httpx.Client
    monkeypatch.setattr(chat.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(boom), **kw))

    assert chat.main([]) == 1
