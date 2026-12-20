import logging
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.domain.models.refund import Refund
from app.rag.retrieval.contracts import RetrievalCandidate, RetrievalResult
from app.rag.retrieval.exceptions import RetrievalDeadlineExceeded
from app.tools.base import CallerContext, ToolRegistry
from app.tools.builtin import build_registry

ALICE = CallerContext(1, "corr-1")
BOB = CallerContext(2, "corr-2")
GEN = "a" * 64


class FakeRetriever:
    def __init__(self, error=None, content="Refunds within 30 days."):
        self.error, self.content, self.calls = error, content, []

    async def retrieve(self, request, *, correlation_id=None):
        self.calls.append(request)
        if self.error:
            raise self.error
        return RetrievalResult(GEN, (RetrievalCandidate(
            chunk_id="c1", document_id="d", source_path="policy.md", title="Policy",
            format="markdown", content=self.content, start_offset=0, end_offset=5,
            chunk_index=0, chunking_config_id="e", embedding_config_id="c",
            generation_id=GEN, score=0.9),))


@pytest.fixture
def registry(session_factory) -> ToolRegistry:
    return build_registry(session_factory, FakeRetriever(), context_max_chars=1000)


def refunds(session_factory):
    with session_factory() as s:
        return s.execute(select(Refund)).scalars().all()


@pytest.mark.asyncio
async def test_lookup_own_order(registry):
    result = await registry.execute("lookup_order", {"order_id": 10}, ALICE)

    assert result.ok and result.data["amount"] == "100.00"
    assert result.data["within_refund_window"] is True
    assert result.data["refundable_remaining"] == "100.00"


@pytest.mark.asyncio
async def test_old_order_reports_window_closed(registry):
    result = await registry.execute("lookup_order", {"order_id": 11}, ALICE)

    assert result.data["within_refund_window"] is False


@pytest.mark.asyncio
async def test_non_owned_order_is_identical_to_missing(registry):
    other = await registry.execute("lookup_order", {"order_id": 20}, ALICE)
    missing = await registry.execute("lookup_order", {"order_id": 999}, ALICE)

    assert other == missing and other.code == "ORDER_NOT_FOUND"


@pytest.mark.asyncio
async def test_list_my_orders_only_returns_own(registry):
    result = await registry.execute("list_my_orders", {}, ALICE)

    assert {o["order_id"] for o in result.data["orders"]} == {10, 11}


@pytest.mark.asyncio
async def test_profile_is_callers_own(registry):
    result = await registry.execute("get_customer_profile", {}, BOB)

    assert result.data == {"name": "Bob", "email": "b@example.com"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("lookup_order", {"order_id": 0}),
        ("lookup_order", {"order_id": "10"}),
        ("lookup_order", {"order_id": 10, "customer_id": 2}),
        ("lookup_order", {}),
        ("lookup_order", "10"),
        ("list_my_orders", {"customer_id": 2}),
        ("request_refund", {"order_id": 10, "amount": -1}),
        ("request_refund", {"order_id": 10, "amount": "1.234"}),
        ("search_policy", {"query": ""}),
    ],
)
async def test_invalid_arguments_rejected(registry, name, args):
    result = await registry.execute(name, args, ALICE, allow_write=True)

    assert not result.ok and result.code == "INVALID_ARGUMENTS"


@pytest.mark.asyncio
async def test_unknown_tool_rejected(registry):
    result = await registry.execute("drop_tables", {}, ALICE)

    assert result.code == "UNKNOWN_TOOL"
    assert registry.get(None) is None


@pytest.mark.asyncio
async def test_write_tool_requires_confirmation_flag(registry, session_factory):
    result = await registry.execute("request_refund", {"order_id": 10, "amount": "10.00"}, ALICE)

    assert result.code == "CONFIRMATION_REQUIRED"
    assert refunds(session_factory) == []


@pytest.mark.asyncio
async def test_refund_happy_path_creates_requested_refund(registry, session_factory):
    result = await registry.execute(
        "request_refund", {"order_id": 10, "amount": "40.00"}, ALICE, allow_write=True
    )

    assert result.ok and result.data["status"] == "requested"
    assert [r.amount for r in refunds(session_factory)] == [Decimal("40.00")]


@pytest.mark.asyncio
async def test_refund_on_non_owned_order_never_reaches_service(registry, session_factory):
    result = await registry.execute(
        "request_refund", {"order_id": 20, "amount": "10.00"}, ALICE, allow_write=True
    )

    assert result.code == "ORDER_NOT_FOUND" and refunds(session_factory) == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("order_id", "amount", "code"),
    [(10, "100.01", "REFUND_AMOUNT_EXCEEDS_ORDER"), (11, "10.00", "REFUND_WINDOW_EXPIRED")],
)
async def test_domain_rules_stay_authoritative(registry, session_factory, order_id, amount, code):
    result = await registry.execute(
        "request_refund", {"order_id": order_id, "amount": amount}, ALICE, allow_write=True
    )

    assert result.code == code and refunds(session_factory) == []


@pytest.mark.asyncio
async def test_cumulative_refunds_are_limited(registry, session_factory):
    args = {"order_id": 10, "amount": "60.00"}
    first = await registry.execute("request_refund", args, ALICE, allow_write=True)
    second = await registry.execute("request_refund", args, ALICE, allow_write=True)

    assert first.ok and second.code == "REFUND_AMOUNT_EXCEEDS_ORDER"
    lookup = await registry.execute("lookup_order", {"order_id": 10}, ALICE)
    assert lookup.data["refundable_remaining"] == "40.00"


@pytest.mark.asyncio
async def test_preflight_checks_without_writing(registry, session_factory):
    ok = await registry.preflight("request_refund", {"order_id": 10, "amount": "10.00"}, ALICE)
    foreign = await registry.preflight("request_refund", {"order_id": 20, "amount": "10.00"}, ALICE)
    too_much = await registry.preflight("request_refund", {"order_id": 10, "amount": "999.00"}, ALICE)
    expired = await registry.preflight("request_refund", {"order_id": 11, "amount": "10.00"}, ALICE)

    assert ok.ok
    assert foreign.code == "ORDER_NOT_FOUND"
    assert too_much.code == "REFUND_AMOUNT_EXCEEDS_ORDER"
    assert expired.code == "REFUND_WINDOW_EXPIRED"
    assert refunds(session_factory) == []


@pytest.mark.asyncio
async def test_search_policy_returns_context_object(registry):
    result = await registry.execute("search_policy", {"query": "refund policy"}, ALICE)

    assert result.ok and result.data["knowledge_status"] == "ok"
    assert result.data["context"].blocks[0].content == "Refunds within 30 days."


@pytest.mark.asyncio
async def test_search_policy_degrades_when_retrieval_fails(session_factory):
    registry = build_registry(
        session_factory, FakeRetriever(error=RetrievalDeadlineExceeded("x")),
        context_max_chars=1000,
    )

    result = await registry.execute("search_policy", {"query": "q"}, ALICE)

    assert result.ok and result.data["knowledge_status"] == "unavailable"


@pytest.mark.asyncio
async def test_defects_become_safe_tool_failure(session_factory, caplog):
    registry = build_registry(session_factory, FakeRetriever(error=RuntimeError("secret detail")),
                              context_max_chars=1000)

    with caplog.at_level(logging.INFO):
        result = await registry.execute("search_policy", {"query": "q"}, ALICE)

    assert result.code == "TOOL_FAILURE" and "secret" not in (result.message or "")


@pytest.mark.asyncio
async def test_logging_has_metadata_only(registry, caplog):
    with caplog.at_level(logging.INFO, logger="app.tools"):
        await registry.execute("lookup_order", {"order_id": 10}, ALICE)

    record = next(r for r in caplog.records if r.message == "tool.executed")
    assert record.tool == "lookup_order" and record.outcome == "ok"
    assert "100.00" not in caplog.text and "a@example.com" not in caplog.text


def test_duplicate_registration_rejected(registry):
    with pytest.raises(ValueError):
        registry.register(registry.get("lookup_order"))


def test_specs_describe_all_tools_and_write_flag(registry):
    specs = {s["name"]: s for s in registry.specs()}

    assert set(specs) == {"lookup_order", "list_my_orders", "get_customer_profile",
                          "search_policy", "request_refund"}
    assert specs["request_refund"]["read_only"] is False


@pytest.mark.asyncio
async def test_lookup_separates_pending_and_processed_refunds(registry, session_factory):
    from app.domain.models.refund import RefundStatus

    with session_factory() as s:
        for status, amount in [(RefundStatus.REQUESTED, "20.00"), (RefundStatus.APPROVED, "5.00"),
                               (RefundStatus.PROCESSED, "10.00"), (RefundStatus.REJECTED, "30.00")]:
            s.add(Refund(order_id=10, amount=Decimal(amount), status=status))
        s.commit()

    result = await registry.execute("lookup_order", {"order_id": 10}, ALICE)

    assert result.data["refunds_pending_amount"] == "25.00"
    assert result.data["refunds_processed_amount"] == "10.00"
    assert result.data["refundable_remaining"] == "65.00"
    assert "refunded_total" not in result.data
