from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.agent.agent import FALLBACK_MESSAGE, AgentConfig, SupportAgent
from app.domain.models.refund import Refund
from app.domain.models.support import PendingAction, SupportMessage
from app.llm.services.llm_service import LLMService
from app.tools.base import CallerContext
from app.tools.builtin import build_registry
from app.workflow.support import InboundMessage, InvalidSupportMessage, SupportWorkflow
from tests.agent.test_agent import Retriever, ScriptedProvider, final, tool

ALICE = CallerContext(1, "corr-a")
BOB = CallerContext(2, "corr-b")


class Clock:
    def __init__(self):
        self.value = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value


def make(session_factory, replies, clock=None):
    provider = ScriptedProvider(replies)
    registry = build_registry(session_factory, Retriever(), context_max_chars=1000)
    agent = SupportAgent(LLMService(provider), registry, AgentConfig(model="m"))
    workflow = SupportWorkflow(
        session_factory=session_factory, agent=agent, registry=registry,
        now=clock or Clock(), token_factory=iter(f"token-{i:08d}" for i in range(100)).__next__,
    )
    return workflow, provider


def msg(text="hi", message_id="m1", caller=ALICE, token=None, conversation_id="conv1"):
    return InboundMessage(conversation_id, message_id, caller, text, token)


def refunds(session_factory):
    with session_factory() as s:
        return s.execute(select(Refund)).scalars().all()


@pytest.mark.asyncio
async def test_order_status_question(session_factory):
    workflow, _ = make(session_factory, [tool("lookup_order", order_id=10), final("Order 10 is delivered.")])

    reply = await workflow.handle(msg("status of order 10"))

    assert reply.text == "Order 10 is delivered." and reply.pending_confirmation is None
    assert reply.correlation_id == "corr-a"


@pytest.mark.asyncio
async def test_refund_requires_confirmation_then_executes_once(session_factory):
    workflow, _ = make(session_factory, [tool("request_refund", order_id=10, amount="25.00")])

    proposal = await workflow.handle(msg("refund 25 on order 10", "m1"))

    assert proposal.reason_code == "CONFIRMATION_REQUIRED"
    token = proposal.pending_confirmation["token"]
    assert refunds(session_factory) == []

    done = await workflow.handle(msg("", "m2", token=token))
    assert "submitted" in done.text and "#1" in done.text
    assert len(refunds(session_factory)) == 1

    reused = await workflow.handle(msg("", "m3", token=token))
    assert reused.reason_code == "CONFIRMATION_INVALID"
    assert len(refunds(session_factory)) == 1


@pytest.mark.asyncio
async def test_token_is_stored_hashed_only(session_factory):
    workflow, _ = make(session_factory, [tool("request_refund", order_id=10, amount="5.00")])

    proposal = await workflow.handle(msg("refund", "m1"))

    token = proposal.pending_confirmation["token"]
    with session_factory() as s:
        row = s.execute(select(PendingAction)).scalar_one()
        stored = s.execute(select(SupportMessage)).scalar_one()
    assert token not in row.token_hash and len(row.token_hash) == 64
    assert token not in stored.reply_json


@pytest.mark.asyncio
@pytest.mark.parametrize("who", ["wrong_customer", "wrong_conversation", "expired", "garbage"])
async def test_invalid_confirmations_are_rejected_uniformly(session_factory, who):
    clock = Clock()
    workflow, _ = make(session_factory, [tool("request_refund", order_id=10, amount="25.00")], clock)
    token = (await workflow.handle(msg("refund", "m1"))).pending_confirmation["token"]

    if who == "wrong_customer":
        attempt = msg("", "m2", caller=BOB, token=token)
    elif who == "wrong_conversation":
        attempt = msg("", "m2", token=token, conversation_id="other")
    elif who == "expired":
        clock.value += timedelta(minutes=6)
        attempt = msg("", "m2", token=token)
    else:
        attempt = msg("", "m2", token="not-a-real-token")

    reply = await workflow.handle(attempt)

    assert reply.reason_code == "CONFIRMATION_INVALID"
    assert refunds(session_factory) == []


@pytest.mark.asyncio
async def test_wrong_customer_attempt_does_not_burn_the_real_token(session_factory):
    workflow, _ = make(session_factory, [tool("request_refund", order_id=10, amount="25.00")])
    token = (await workflow.handle(msg("refund", "m1"))).pending_confirmation["token"]

    await workflow.handle(msg("", "m2", caller=BOB, token=token))
    done = await workflow.handle(msg("", "m3", token=token))

    assert "submitted" in done.text


@pytest.mark.asyncio
async def test_refund_on_non_owned_order_never_creates_pending_action(session_factory):
    workflow, _ = make(session_factory, [tool("request_refund", order_id=20, amount="5.00"),
                                         final("I couldn't find that order.")])

    reply = await workflow.handle(msg("refund order 20"))

    assert reply.pending_confirmation is None
    with session_factory() as s:
        assert s.execute(select(PendingAction)).scalars().all() == []


@pytest.mark.asyncio
async def test_domain_failure_after_confirmation_is_explained(session_factory):
    clock = Clock()
    workflow, _ = make(session_factory, [tool("request_refund", order_id=10, amount="60.00")], clock)
    token = (await workflow.handle(msg("refund", "m1"))).pending_confirmation["token"]
    # Another request consumes the refundable amount before the customer confirms.
    registry = workflow.registry
    await registry.execute("request_refund", {"order_id": 10, "amount": "60.00"}, ALICE, allow_write=True)

    reply = await workflow.handle(msg("", "m2", token=token))

    assert reply.reason_code == "REFUND_AMOUNT_EXCEEDS_ORDER"
    assert len(refunds(session_factory)) == 1


@pytest.mark.asyncio
async def test_replayed_message_returns_stored_reply_without_rerunning(session_factory):
    workflow, provider = make(session_factory, [final("first answer")])

    first = await workflow.handle(msg("hello", "same"))
    again = await workflow.handle(msg("hello", "same"))

    assert first.text == again.text == "first answer"
    assert len(provider.requests) == 1


@pytest.mark.asyncio
async def test_replayed_confirmation_does_not_double_refund(session_factory):
    workflow, _ = make(session_factory, [tool("request_refund", order_id=10, amount="10.00")])
    token = (await workflow.handle(msg("refund", "m1"))).pending_confirmation["token"]

    first = await workflow.handle(msg("", "m2", token=token))
    again = await workflow.handle(msg("", "m2", token=token))

    assert first.text == again.text and len(refunds(session_factory)) == 1


@pytest.mark.asyncio
async def test_history_is_scoped_to_customer_and_conversation(session_factory):
    workflow, provider = make(session_factory, [final("A1"), final("A2"), final("B1")])

    await workflow.handle(msg("first question", "m1"))
    await workflow.handle(msg("second question", "m2"))
    await workflow.handle(msg("bob here", "m3", caller=BOB))

    assert "first question" in provider.requests[1].user_prompt
    assert "first question" not in provider.requests[2].user_prompt


@pytest.mark.asyncio
async def test_agent_failure_gives_safe_fallback_and_needs_human(session_factory):
    workflow, _ = make(session_factory, ["not json"])

    reply = await workflow.handle(msg("hi"))

    assert reply.text == FALLBACK_MESSAGE and reply.needs_human
    assert reply.reason_code == "INVALID_MODEL_OUTPUT"


@pytest.mark.asyncio
async def test_policy_answer_carries_citations(session_factory):
    workflow, _ = make(session_factory, [tool("search_policy", query="refunds"),
                                         final("Within 30 days.", ["S1"])])

    reply = await workflow.handle(msg("refund policy?"))

    assert reply.citations[0]["source_path"] == "policy.md"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "bad",
    [msg("hi", "bad id!"), msg("hi", conversation_id=""), msg("   "), msg("x" * 2001),
     msg("", token="short")],
)
async def test_invalid_messages_rejected_before_any_work(session_factory, bad):
    workflow, provider = make(session_factory, [final("x")])

    with pytest.raises(InvalidSupportMessage):
        await workflow.handle(bad)

    assert provider.requests == []
