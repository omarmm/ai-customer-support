"""V1 tools. Every order-scoped tool enforces ownership; a non-owned order is
indistinguishable from a missing one (no existence leak)."""

from __future__ import annotations

import asyncio
from decimal import Decimal
from typing import Any, Callable

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.exceptions import (
    InvalidRefundAmountError,
    OrderNotFoundError,
    RefundAmountExceedsOrderError,
    RefundWindowExpiredError,
)
from app.domain.models.customer import Customer
from app.domain.models.order import Order
from app.domain.models.refund import Refund, RefundStatus
from app.domain.services.refund_service import RefundService
from app.rag.context.builder import Retriever
from app.rag.retrieval.contracts import RetrievalRequest
from app.rag.retrieval.exceptions import InvalidRetrievalRequest
from app.tools.base import CallerContext, Tool, ToolResult

SessionFactory = Callable[[], Session]

ORDER_NOT_FOUND = ToolResult.error("ORDER_NOT_FOUND", "No matching order was found.")
MAX_LIST = 20


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class OrderIdArgs(_Strict):
    order_id: int = Field(gt=0)


class NoArgs(_Strict):
    pass


class RefundArgs(_Strict):
    order_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2, strict=False)


class PolicyArgs(_Strict):
    query: str = Field(min_length=1, max_length=2000)


def _owned_order(session: Session, order_id: int, customer_id: int) -> Order | None:
    return session.execute(
        select(Order).where(Order.id == order_id, Order.customer_id == customer_id)
    ).scalar_one_or_none()


def _refunded_total(session: Session, order_id: int) -> Decimal:
    return session.execute(
        select(func.coalesce(func.sum(Refund.amount), Decimal("0.00"))).where(
            Refund.order_id == order_id, Refund.status != RefundStatus.REJECTED
        )
    ).scalar_one()


def _refund_amounts(session: Session, order_id: int) -> tuple[Decimal, Decimal]:
    """(pending, processed). Pending = requested or approved, not yet paid out."""

    rows = session.execute(
        select(Refund.status, func.coalesce(func.sum(Refund.amount), Decimal("0.00")))
        .where(Refund.order_id == order_id, Refund.status != RefundStatus.REJECTED)
        .group_by(Refund.status)
    ).all()
    by_status = {status: amount for status, amount in rows}
    pending = by_status.get(RefundStatus.REQUESTED, Decimal("0.00")) + by_status.get(
        RefundStatus.APPROVED, Decimal("0.00")
    )
    return pending, by_status.get(RefundStatus.PROCESSED, Decimal("0.00"))


def _order_summary(session: Session, order: Order, window_days: int) -> dict[str, Any]:
    refunded = _refunded_total(session, order.id)
    pending, processed = _refund_amounts(session, order.id)
    return {
        "order_id": order.id,
        "status": order.status.value,
        "amount": str(order.amount),
        "created_at": order.created_at.isoformat(),
        "refunds_pending_amount": str(pending),
        "refunds_processed_amount": str(processed),
        "refundable_remaining": str(max(order.amount - refunded, Decimal("0.00"))),
        "within_refund_window": RefundService(
            session, window_days
        ).is_within_refund_window(order),
    }


class LookupOrderTool(Tool):
    name = "lookup_order"
    description = "Look up one of the customer's own orders by id: status, amount, refunds."
    input_model = OrderIdArgs

    def __init__(self, session_factory: SessionFactory, refund_window_days: int = 30):
        self._sessions = session_factory
        self._window = refund_window_days

    def _run(self, args: OrderIdArgs, caller: CallerContext) -> ToolResult:
        with self._sessions() as session:
            order = _owned_order(session, args.order_id, caller.customer_id)
            if order is None:
                return ORDER_NOT_FOUND
            return ToolResult.success(**_order_summary(session, order, self._window))

    async def execute(self, args, caller):
        return await asyncio.to_thread(self._run, args, caller)


class ListMyOrdersTool(Tool):
    name = "list_my_orders"
    description = "List the customer's own recent orders (newest first, at most 20)."
    input_model = NoArgs

    def __init__(self, session_factory: SessionFactory, refund_window_days: int = 30):
        self._sessions = session_factory
        self._window = refund_window_days

    def _run(self, caller: CallerContext) -> ToolResult:
        with self._sessions() as session:
            orders = (
                session.execute(
                    select(Order)
                    .where(Order.customer_id == caller.customer_id)
                    .order_by(Order.created_at.desc(), Order.id.desc())
                    .limit(MAX_LIST)
                )
                .scalars()
                .all()
            )
            return ToolResult.success(
                orders=[_order_summary(session, o, self._window) for o in orders]
            )

    async def execute(self, args, caller):
        return await asyncio.to_thread(self._run, caller)


class GetCustomerProfileTool(Tool):
    name = "get_customer_profile"
    description = "Return the calling customer's own name and email."
    input_model = NoArgs

    def __init__(self, session_factory: SessionFactory):
        self._sessions = session_factory

    def _run(self, caller: CallerContext) -> ToolResult:
        with self._sessions() as session:
            customer = session.get(Customer, caller.customer_id)
            if customer is None:
                return ToolResult.error("CUSTOMER_NOT_FOUND", "No matching customer was found.")
            return ToolResult.success(name=customer.name, email=customer.email)

    async def execute(self, args, caller):
        return await asyncio.to_thread(self._run, caller)


class SearchPolicyTool(Tool):
    """Returns structured blocks; the Agent renders and numbers them."""

    name = "search_policy"
    description = "Search the support knowledge base for policy information."
    input_model = PolicyArgs

    def __init__(self, retriever: Retriever, max_chars: int, limit: int = 5):
        self._retriever = retriever
        self._max_chars = max_chars
        self._limit = limit

    async def execute(self, args: PolicyArgs, caller: CallerContext) -> ToolResult:
        from app.rag.context.builder import retrieve_context

        try:
            request = RetrievalRequest(args.query, limit=self._limit)
            context = await retrieve_context(
                self._retriever,
                request,
                self._max_chars,
                correlation_id=caller.correlation_id,
            )
        except InvalidRetrievalRequest:
            return ToolResult.error("INVALID_ARGUMENTS", "The search query is invalid.")
        return ToolResult(
            ok=True,
            data={
                "knowledge_status": context.status,
                "reason_code": context.reason_code,
                "context": context,
            },
        )


_DOMAIN_ERRORS: tuple[tuple[type[Exception], str, str], ...] = (
    (OrderNotFoundError, "ORDER_NOT_FOUND", "No matching order was found."),
    (InvalidRefundAmountError, "INVALID_REFUND_AMOUNT", "The refund amount is not valid."),
    (
        RefundAmountExceedsOrderError,
        "REFUND_AMOUNT_EXCEEDS_ORDER",
        "The refund amount exceeds what can still be refunded for this order.",
    ),
    (
        RefundWindowExpiredError,
        "REFUND_WINDOW_EXPIRED",
        "This order is outside the refund window.",
    ),
)


class RequestRefundTool(Tool):
    name = "request_refund"
    description = (
        "Request a refund for one of the customer's own orders. Needs customer "
        "confirmation; this only creates a refund request, not an approval."
    )
    input_model = RefundArgs
    read_only = False

    def __init__(self, session_factory: SessionFactory, refund_window_days: int = 30):
        self._sessions = session_factory
        self._window = refund_window_days

    def _preflight(self, args: RefundArgs, caller: CallerContext) -> ToolResult:
        with self._sessions() as session:
            order = _owned_order(session, args.order_id, caller.customer_id)
            if order is None:
                return ORDER_NOT_FOUND
            remaining = order.amount - _refunded_total(session, order.id)
            if args.amount > remaining:
                return ToolResult.error(
                    "REFUND_AMOUNT_EXCEEDS_ORDER",
                    "The refund amount exceeds what can still be refunded for this order.",
                )
            if not RefundService(session, self._window).is_within_refund_window(order):
                return ToolResult.error(
                    "REFUND_WINDOW_EXPIRED", "This order is outside the refund window."
                )
            return ToolResult.success(
                order_id=order.id, amount=str(args.amount), refundable_remaining=str(remaining)
            )

    async def preflight(self, args, caller):
        return await asyncio.to_thread(self._preflight, args, caller)

    def _run(self, args: RefundArgs, caller: CallerContext) -> ToolResult:
        with self._sessions() as session:
            # Ownership first; the authoritative rules stay in RefundService.
            if _owned_order(session, args.order_id, caller.customer_id) is None:
                return ORDER_NOT_FOUND
            service = RefundService(session, self._window)
            try:
                # The ownership read above opened the transaction, so the
                # service participates in it and this tool owns the commit.
                refund = service.request_refund(args.order_id, args.amount)
                result = ToolResult.success(
                    refund_id=refund.id,
                    order_id=refund.order_id,
                    amount=str(refund.amount),
                    status=refund.status.value,
                )
                session.commit()
                return result
            except Exception as exc:
                session.rollback()
                for error_type, code, message in _DOMAIN_ERRORS:
                    if isinstance(exc, error_type):
                        return ToolResult.error(code, message)
                raise

    async def execute(self, args, caller):
        return await asyncio.to_thread(self._run, args, caller)


def build_registry(
    session_factory: SessionFactory,
    retriever: Retriever,
    *,
    context_max_chars: int,
    refund_window_days: int = 30,
):
    from app.tools.base import ToolRegistry

    return ToolRegistry(
        [
            LookupOrderTool(session_factory, refund_window_days),
            ListMyOrdersTool(session_factory, refund_window_days),
            GetCustomerProfileTool(session_factory),
            SearchPolicyTool(retriever, context_max_chars),
            RequestRefundTool(session_factory, refund_window_days),
        ]
    )
