# AI Support Workflow — SDD

**Status: APPROVED by the project owner on 2026-12-17 with all recommended defaults; implemented on the cumulative branch (see `specs/project-state.md` for deviations and verification status).**
**Depends on:** Agent, Tools, Context SDDs.

## 1. Purpose
The application service that wires one customer message through Agent, Tools, RAG, and deterministic rules, and owns conversation state, confirmation, and idempotency.

## 2. Supported scenarios (V1)
Order status; refund eligibility explanation; refund request (with confirmation); policy questions (RAG); anything else → polite scope message. Cancellation is excluded (Tools D2).

## 3. Interface
`SupportWorkflow.handle(message: InboundMessage) -> SupportReply`
- `InboundMessage(conversation_id, caller: CallerContext, text, confirmation_token?)`.
- `SupportReply(text, citations, pending_confirmation?, needs_human, correlation_id)`.
No HTTP endpoint is part of this SDD (D1).

## 4. Refund flow
1. Agent proposes `request_refund(order, amount)`.
2. Workflow does **not** execute. It stores a pending action bound to (caller, tool, normalized args) and returns a plain-language confirmation prompt with the exact order and amount plus a one-time token.
3. Customer replies with the token. Workflow validates caller, args hash, expiry, single use, then executes through the Tools layer; domain errors become safe explanations.
4. Result is reported from the tool result only.
Eligibility *explanations* may be generated, but eligibility *decisions* come only from `RefundService`.

## 5. State and idempotency
Conversation turns and pending actions persisted (new tables, migration; D2). Message handling is idempotent per (conversation_id, message_id): a replay returns the stored reply and re-executes nothing.

## 6. Failure and fallback
Agent failure, provider outage, or retrieval unavailability produce a fixed safe reply with `needs_human=True` and an error code; no partial writes. Tool writes are atomic per `RefundService`.

## 7. Observability
Correlation ID on every step; per-message record of steps, tools, outcomes, token usage and cost (existing LLM tracking); no raw message text in logs by default (D3).

## 8. Testing
End-to-end with fake LLM + fake retrieval + test database: order status; refund happy path with confirmation; refund without/with wrong/expired/reused token; non-owned order; amount over limit; window expired; replay idempotency; provider failure fallback; injection attempt; policy question with and without knowledge.

## 9. Decisions needed
- **D1** Transport (HTTP/WebSocket) and authentication — separate SDD; recommended next.
- **D2** Persistence schema approval (conversations, messages, pending_actions, idempotency).
- **D3** Message-text logging policy. Recommended: off; ids and metadata only.
