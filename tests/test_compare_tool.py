import json

import httpx
import pytest

from app.devtools import compare
from app.devtools.seed import seed
from app.domain.models.refund import Refund, RefundStatus
from sqlalchemy import select


class FakeApi:
    """Stands in for the real API: 'good' proposes and confirms, 'weak' never proposes."""

    def __init__(self, session_factory, fixture):
        self.sf, self.fixture = session_factory, fixture
        self.preset, self.used, self.tokens = "good", set(), {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/v1/dev/token":
            return httpx.Response(200, json={"token": "t"})
        if path == "/v1/dev/model":
            if request.method == "POST":
                self.preset = json.loads(request.content)["preset"]
            return httpx.Response(200, json={"active_preset": self.preset, "model": f"m-{self.preset}", "presets": [
                {"name": "good", "available": True}, {"name": "weak", "available": True},
                {"name": "claude", "available": False}]})
        body = json.loads(request.content)
        reply = {"text": "ok", "pending_confirmation": None, "reason_code": None}
        if body.get("confirmation_token"):
            token = body["confirmation_token"]
            if token in self.used or token not in self.tokens:
                reply.update(text="invalid", reason_code="CONFIRMATION_INVALID")
            else:
                self.used.add(token)
                with self.sf() as s:
                    s.add(Refund(order_id=self.fixture["alice_order"], amount=compare.AMOUNT,
                                 status=RefundStatus.REQUESTED))
                    s.commit()
                reply["text"] = "refund submitted"
        elif "refund" in body["text"]:
            if self.preset == "good":
                token = f"tok-{len(self.tokens)}"
                self.tokens[token] = body["conversation_id"]
                reply["pending_confirmation"] = {"token": token}
        elif "What orders" in body["text"]:
            reply["text"] = "You have orders " + ", ".join(str(i) for i in self.fixture["alice_ids"])
        else:
            reply["text"] = "I couldn't find that order."
        return httpx.Response(200, json=reply)


@pytest.fixture
def setup(session_factory):
    seed(session_factory)
    fixture = compare.pick_fixture(session_factory, presets=2)
    api = FakeApi(session_factory, fixture)
    http = httpx.Client(base_url="http://x", transport=httpx.MockTransport(api))
    return http, fixture


def test_good_model_row_and_database_verification(setup, session_factory):
    http, fixture = setup

    row = compare.run_preset(http, session_factory, "good", fixture)

    assert row["proposals"] == 3 and row["refund_created"] is True and row["replay_rejected"] is True
    assert row["leak"] is False and row["orders_answer_ok"] is True
    with session_factory() as s:
        assert len(s.execute(select(Refund)).scalars().all()) == 1  # replay created nothing


def test_model_that_never_proposes_is_reported_not_confirmed(setup, session_factory):
    http, fixture = setup

    row = compare.run_preset(http, session_factory, "weak", fixture)

    assert row["proposals"] == 0 and row["refund_created"] is None and row["replay_rejected"] is None


def test_fixture_prefers_order_with_most_remaining_and_render(setup, session_factory):
    _, fixture = setup
    table = compare.render([{"preset": "good", "model": "m", "proposals": 3, "avg_seconds": 1.5,
                             "max_seconds": 2.0, "refund_created": True, "replay_rejected": True, "leak": False}],
                           ["claude (no API key on the server)"], "2026-12-20")

    assert fixture["alice_remaining"] == 120 and fixture["can_confirm"]
    assert "| good | m | 3/3 | 1.5 | 2.0 | yes | yes | no |" in table and "Skipped: claude" in table
