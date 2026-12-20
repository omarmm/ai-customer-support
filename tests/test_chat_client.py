import httpx
import pytest

from app.devtools import chat


MODEL_STATE = {"active_preset": "qwen", "provider": "ollama", "model": "qwen3:8b",
               "presets": [{"name": "qwen", "description": "d", "available": True},
                           {"name": "sonnet", "description": "d", "available": False}]}


def make_transport(replies):
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/v1/dev/model":
            if request.method == "POST":
                return httpx.Response(409, json={"detail": "ANTHROPIC_API_KEY is not set on the server."}) \
                    if b"sonnet" in request.content else httpx.Response(200, json=MODEL_STATE)
            return httpx.Response(200, json=MODEL_STATE)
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


def test_model_switch_and_per_model_stats(monkeypatch, capsys):
    out, seen = run(monkeypatch, capsys, ["/model", "/model qwen", "hello", "/model sonnet", "/quit"],
                    [reply("hi")])

    assert "needs ANTHROPIC_API_KEY" in out          # unavailable preset is labelled
    assert "could not switch: ANTHROPIC_API_KEY is not set" in out
    assert out.count("qwen ") >= 1 and "1 requests" in out
