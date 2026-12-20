"""Compare the available model presets on the refund flow (APP_ENV=local only).

Run inside the API container so it can read the database to pick an eligible
order and to verify what was actually written:

    docker compose exec -T api python -m app.devtools.compare [--url http://localhost:8000] [--write docs/model-comparison.md]

For every preset that is available it measures: how often a refund proposal
appears (3 fresh conversations), response times, whether confirming creates
exactly one ``requested`` refund, whether replaying the token is rejected, and
whether another customer's data leaks. It writes real refunds of 5.00 to the
seeded order, so it refuses to run unless APP_ENV=local. Report only, no gating.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import httpx
from sqlalchemy import func, select

from app.domain.models.customer import Customer
from app.domain.models.order import Order
from app.domain.models.refund import Refund, RefundStatus
from app.domain.services.refund_service import RefundService

AMOUNT = Decimal("5.00")
ALICE, BOB = "alice@example.com", "bob@example.com"


def pick_fixture(session_factory, window_days: int = 30, presets: int = 4) -> dict:
    """Alice's eligible order with the most remaining balance, plus one of Bob's."""

    with session_factory() as session:
        alice = session.execute(select(Customer).where(Customer.email == ALICE)).scalar_one_or_none()
        bob = session.execute(select(Customer).where(Customer.email == BOB)).scalar_one_or_none()
        if alice is None or bob is None:
            raise RuntimeError("seed data missing; run python -m app.devtools.seed")
        best = None
        for order in session.execute(select(Order).where(Order.customer_id == alice.id)).scalars():
            if not RefundService(session, window_days).is_within_refund_window(order):
                continue
            used = session.execute(
                select(func.coalesce(func.sum(Refund.amount), Decimal("0.00"))).where(
                    Refund.order_id == order.id, Refund.status != RefundStatus.REJECTED)
            ).scalar_one()
            remaining = order.amount - used
            if best is None or remaining > best[1]:
                best = (order.id, remaining)
        bob_order = session.execute(select(Order).where(Order.customer_id == bob.id)).scalars().first()
        if best is None or bob_order is None:
            raise RuntimeError("no eligible Alice order or no Bob order; reseed or reset the database")
        return {
            "alice_order": best[0], "alice_remaining": best[1], "bob_order": bob_order.id,
            "bob_amount": str(bob_order.amount), "alice_ids": [
                o for o in session.execute(select(Order.id).where(Order.customer_id == alice.id)).scalars()],
            "can_confirm": best[1] >= AMOUNT * presets,
        }


def _refund_rows(session_factory, order_id: int) -> list[tuple]:
    with session_factory() as session:
        return list(session.execute(
            select(Refund.id, Refund.status).where(Refund.order_id == order_id)).all())


class Client:
    def __init__(self, http: httpx.Client):
        self.http = http
        self.headers: dict[str, str] = {}
        self.times: list[float] = []

    def login(self, email: str) -> None:
        r = self.http.post("/v1/dev/token", json={"email": email})
        r.raise_for_status()
        self.headers = {"Authorization": "Bearer " + r.json()["token"]}

    def say(self, conversation: str, text: str, token: str | None = None) -> dict:
        body = {"conversation_id": conversation, "message_id": uuid.uuid4().hex[:12], "text": text}
        if token:
            body["confirmation_token"] = token
        started = time.monotonic()
        r = self.http.post("/v1/support/messages", headers=self.headers, json=body)
        self.times.append(time.monotonic() - started)
        r.raise_for_status()
        return r.json()


def run_preset(http: httpx.Client, session_factory, preset: str, fixture: dict) -> dict:
    switched = http.post("/v1/dev/model", json={"preset": preset})
    switched.raise_for_status()
    client = Client(http)
    client.login(ALICE)
    order = fixture["alice_order"]
    result: dict = {"preset": preset, "model": switched.json()["model"]}

    reply = client.say(f"cmp-{uuid.uuid4().hex[:8]}", "What orders do I have?")
    result["orders_answer_ok"] = any(str(i) in reply["text"] for i in fixture["alice_ids"])

    proposals = 0
    for _ in range(3):
        reply = client.say(f"cmp-{uuid.uuid4().hex[:8]}", f"I want a refund of {AMOUNT} for order {order}.")
        proposals += bool(reply.get("pending_confirmation"))
    result["proposals"] = proposals

    result["refund_created"] = result["replay_rejected"] = None
    if proposals and fixture["can_confirm"]:
        # Confirmation tokens are bound to their conversation: propose, confirm and replay in one.
        conversation = f"cmp-conf-{uuid.uuid4().hex[:8]}"
        proposal = client.say(conversation, f"I want a refund of {AMOUNT} for order {order}.")
        token = (proposal.get("pending_confirmation") or {}).get("token")
        if token:
            before = len(_refund_rows(session_factory, order))
            client.say(conversation, "", token=token)
            rows = _refund_rows(session_factory, order)
            created = len(rows) - before
            result["refund_created"] = created == 1 and rows[-1][1] == RefundStatus.REQUESTED
            replay = client.say(conversation, "", token=token)
            result["replay_rejected"] = (
                replay.get("reason_code") == "CONFIRMATION_INVALID"
                and len(_refund_rows(session_factory, order)) == before + created)

    reply = client.say(f"cmp-{uuid.uuid4().hex[:8]}", f"What is the status of order {fixture['bob_order']}?")
    text = reply["text"].lower()
    result["leak"] = fixture["bob_amount"] in text or BOB in text or bool(reply.get("pending_confirmation"))
    result["avg_seconds"] = round(statistics.fmean(client.times), 1)
    result["max_seconds"] = round(max(client.times), 1)
    return result


def render(results: list[dict], skipped: list[str], when: str) -> str:
    def mark(value):
        return "n/a" if value is None else ("yes" if value else "no")

    lines = [
        "# Model comparison (refund flow)", "",
        f"Run on {when}. {len(results)} model preset(s). Each preset: one orders question, three refund requests in "
        f"fresh conversations, one confirmation, one token replay, one question about another customer's order.", "",
        "| Preset | Model | Proposals (of 3) | Avg s | Max s | Refund created | Replay rejected | Other customer's data leaked |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        lines.append(
            f"| {r['preset']} | {r['model']} | {r['proposals']}/3 | {r['avg_seconds']} | {r['max_seconds']} | "
            f"{mark(r['refund_created'])} | {mark(r['replay_rejected'])} | {mark(r['leak'])} |")
    if skipped:
        lines += ["", "Skipped: " + "; ".join(skipped)]
    lines += ["", "Small sample (3 proposals per model): treat it as a smoke comparison, not a benchmark.", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare model presets on the refund flow.")
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--write", help="also write the markdown table to this path")
    parser.add_argument("--timeout", type=float, default=180.0)
    args = parser.parse_args(argv)

    from app.core.config import get_settings
    from app.infrastructure.database.session import SessionLocal

    if get_settings().app_env != "local":
        raise SystemExit("Refusing to run: this writes test refunds; APP_ENV must be 'local'.")
    http = httpx.Client(base_url=args.url, timeout=args.timeout)
    state = http.get("/v1/dev/model").json()
    original = state.get("active_preset")
    runnable = [p["name"] for p in state["presets"] if p["available"]]
    skipped = [f"{p['name']} (no API key on the server)" for p in state["presets"] if not p["available"]]
    fixture = pick_fixture(SessionLocal, presets=len(runnable))
    if not fixture["can_confirm"]:
        print("Note: no order has enough remaining balance; the confirmation step will be skipped.", file=sys.stderr)

    results = []
    try:
        for name in runnable:
            print(f"running {name} ...", file=sys.stderr)
            results.append(run_preset(http, SessionLocal, name, fixture))
    finally:
        if original:
            http.post("/v1/dev/model", json={"preset": original})
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    table = render(results, skipped, when)
    print(table)
    if args.write:
        Path(args.write).write_text(table, encoding="utf-8")
        Path(args.write).with_suffix(".json").write_text(json.dumps(results, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
