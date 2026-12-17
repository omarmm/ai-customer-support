"""AI support workflow (specs/workflow/support-workflow.md).

Owns conversation history, the refund confirmation gate, and idempotency. The
agent proposes writes; only this module can execute one, and only with a valid,
single-use, caller-bound confirmation token.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.agent.agent import FALLBACK_MESSAGE, SupportAgent
from app.domain.models.support import PendingAction, SupportMessage
from app.tools.base import CallerContext, ToolRegistry

_ID = re.compile(r"[A-Za-z0-9_\-]{1,64}\Z")
CONFIRMATION_INVALID = (
    "That confirmation is invalid or has expired. Please ask me again and I will "
    "prepare a new one."
)
HISTORY_ROWS = 50


class InvalidSupportMessage(ValueError):
    """The inbound message violates the workflow contract."""


@dataclass(frozen=True)
class InboundMessage:
    conversation_id: str
    message_id: str
    caller: CallerContext
    text: str
    confirmation_token: str | None = None


@dataclass(frozen=True)
class SupportReply:
    text: str
    correlation_id: str
    citations: tuple[dict[str, Any], ...] = ()
    pending_confirmation: dict[str, Any] | None = None
    needs_human: bool = False
    reason_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "citations": list(self.citations),
            "pending_confirmation": self.pending_confirmation,
            "needs_human": self.needs_human,
            "reason_code": self.reason_code,
            "correlation_id": self.correlation_id,
        }

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "SupportReply":
        return SupportReply(
            text=data["text"],
            correlation_id=data["correlation_id"],
            citations=tuple(data.get("citations", ())),
            pending_confirmation=data.get("pending_confirmation"),
            needs_human=bool(data.get("needs_human", False)),
            reason_code=data.get("reason_code"),
        )


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _canonical(args: dict[str, Any]) -> str:
    return json.dumps(args, sort_keys=True, separators=(",", ":"))


@dataclass
class SupportWorkflow:
    session_factory: Callable[[], Session]
    agent: SupportAgent
    registry: ToolRegistry
    confirmation_ttl_seconds: int = 300
    max_message_chars: int = 2000
    now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
    token_factory: Callable[[], str] = lambda: secrets.token_urlsafe(24)

    # ---- public --------------------------------------------------------
    async def handle(self, message: InboundMessage) -> SupportReply:
        self._validate(message)

        stored = await asyncio.to_thread(self._load_reply, message)
        if stored is not None:
            return stored

        if message.confirmation_token:
            reply = await self._confirm(message)
            user_text = "(confirmation)"
        else:
            reply = await self._converse(message)
            user_text = message.text

        return await asyncio.to_thread(self._store_reply, message, user_text, reply)

    # ---- validation ----------------------------------------------------
    def _validate(self, message: InboundMessage) -> None:
        if not _ID.fullmatch(message.conversation_id or ""):
            raise InvalidSupportMessage("conversation_id is invalid")
        if not _ID.fullmatch(message.message_id or ""):
            raise InvalidSupportMessage("message_id is invalid")
        if not isinstance(message.text, str):
            raise InvalidSupportMessage("text must be a string")
        if message.confirmation_token is None:
            if not message.text.strip():
                raise InvalidSupportMessage("text must not be empty")
        if len(message.text) > self.max_message_chars:
            raise InvalidSupportMessage("text is too long")
        token = message.confirmation_token
        if token is not None and (not isinstance(token, str) or not 8 <= len(token) <= 200):
            raise InvalidSupportMessage("confirmation_token is invalid")

    # ---- persistence ---------------------------------------------------
    def _load_reply(self, message: InboundMessage) -> SupportReply | None:
        with self.session_factory() as session:
            row = session.execute(
                select(SupportMessage).where(
                    SupportMessage.customer_id == message.caller.customer_id,
                    SupportMessage.conversation_id == message.conversation_id,
                    SupportMessage.message_id == message.message_id,
                )
            ).scalar_one_or_none()
            return SupportReply.from_dict(json.loads(row.reply_json)) if row else None

    def _store_reply(
        self, message: InboundMessage, user_text: str, reply: SupportReply
    ) -> SupportReply:
        # The confirmation token is never persisted in plaintext; a replayed
        # proposal therefore returns without it and the customer asks again.
        persisted = reply.to_dict()
        if persisted["pending_confirmation"]:
            persisted["pending_confirmation"] = {
                key: value
                for key, value in persisted["pending_confirmation"].items()
                if key != "token"
            }
        try:
            with self.session_factory() as session:
                session.add(
                    SupportMessage(
                        customer_id=message.caller.customer_id,
                        conversation_id=message.conversation_id,
                        message_id=message.message_id,
                        user_text=user_text,
                        reply_json=json.dumps(persisted),
                    )
                )
                session.commit()
        except IntegrityError:
            existing = self._load_reply(message)
            if existing is not None:
                return existing
            raise
        return reply

    def _history(self, message: InboundMessage) -> list[tuple[str, str]]:
        with self.session_factory() as session:
            rows = (
                session.execute(
                    select(SupportMessage)
                    .where(
                        SupportMessage.customer_id == message.caller.customer_id,
                        SupportMessage.conversation_id == message.conversation_id,
                    )
                    .order_by(SupportMessage.id.desc())
                    .limit(HISTORY_ROWS)
                )
                .scalars()
                .all()
            )
            return [
                (row.user_text, json.loads(row.reply_json).get("text", ""))
                for row in reversed(rows)
            ]

    # ---- conversation --------------------------------------------------
    async def _converse(self, message: InboundMessage) -> SupportReply:
        history = await asyncio.to_thread(self._history, message)
        outcome = await self.agent.run(message.caller, history, message.text)
        cid = message.caller.correlation_id

        if outcome.kind == "pending_write":
            return await self._propose(message, outcome.pending_write)

        return SupportReply(
            text=outcome.message or FALLBACK_MESSAGE,
            correlation_id=cid,
            citations=tuple(
                {
                    "tag": c.tag,
                    "source_path": c.source_path,
                    "title": c.title,
                    "start_offset": c.start_offset,
                    "end_offset": c.end_offset,
                    "chunk_id": c.chunk_id,
                }
                for c in outcome.citations
            ),
            needs_human=outcome.needs_human,
            reason_code=outcome.reason_code,
        )

    async def _propose(self, message: InboundMessage, pending) -> SupportReply:
        token = self.token_factory()
        expires = self.now() + timedelta(seconds=self.confirmation_ttl_seconds)
        canonical = _canonical(pending.args)

        def save() -> None:
            with self.session_factory() as session:
                session.add(
                    PendingAction(
                        token_hash=_hash(token),
                        customer_id=message.caller.customer_id,
                        conversation_id=message.conversation_id,
                        tool_name=pending.tool,
                        args_json=canonical,
                        args_hash=_hash(pending.tool + canonical),
                        expires_at=expires,
                    )
                )
                session.commit()

        await asyncio.to_thread(save)
        amount, order_id = pending.args.get("amount"), pending.args.get("order_id")
        minutes = max(1, self.confirmation_ttl_seconds // 60)
        return SupportReply(
            text=(
                f"I can request a refund of {amount} for order #{order_id}. "
                f"Please confirm to proceed (this expires in {minutes} minutes)."
            ),
            correlation_id=message.caller.correlation_id,
            pending_confirmation={
                "token": token,
                "tool": pending.tool,
                "order_id": order_id,
                "amount": amount,
                "expires_at": expires.isoformat(),
            },
            reason_code="CONFIRMATION_REQUIRED",
        )

    # ---- confirmation gate ----------------------------------------------
    def _claim(self, message: InboundMessage) -> tuple[str, str] | None:
        """Atomically consume a valid token bound to this caller and conversation."""

        now = self.now()
        with self.session_factory() as session:
            row = session.execute(
                select(PendingAction).where(
                    PendingAction.token_hash == _hash(message.confirmation_token or "")
                )
            ).scalar_one_or_none()
            if (
                row is None
                or row.customer_id != message.caller.customer_id
                or row.conversation_id != message.conversation_id
                or row.used_at is not None
                or _utc(row.expires_at) <= now
                or row.args_hash != _hash(row.tool_name + row.args_json)
            ):
                return None
            # Read before commit: sessions expire attributes on commit.
            tool_name, args_json = row.tool_name, row.args_json
            claimed = session.execute(
                update(PendingAction)
                .where(PendingAction.id == row.id, PendingAction.used_at.is_(None))
                .values(used_at=now)
            ).rowcount
            session.commit()
            return (tool_name, args_json) if claimed == 1 else None

    async def _confirm(self, message: InboundMessage) -> SupportReply:
        cid = message.caller.correlation_id
        action = await asyncio.to_thread(self._claim, message)
        if action is None:
            return SupportReply(
                text=CONFIRMATION_INVALID, correlation_id=cid, reason_code="CONFIRMATION_INVALID"
            )

        result = await self.registry.execute(
            action[0], json.loads(action[1]), message.caller, allow_write=True
        )
        if result.ok:
            data = result.data
            return SupportReply(
                text=(
                    f"Done. Your refund request of {data.get('amount')} for order "
                    f"#{data.get('order_id')} has been submitted (reference "
                    f"#{data.get('refund_id')}) and is now {data.get('status')}."
                ),
                correlation_id=cid,
            )
        return SupportReply(
            text=f"I wasn't able to submit that request: {result.message}",
            correlation_id=cid,
            reason_code=result.code,
        )
