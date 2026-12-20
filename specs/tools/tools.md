# Tools — SDD

**Status: APPROVED by the project owner on 2026-12-17 with all recommended defaults; implemented on the cumulative branch (see `specs/project-state.md` for deviations and verification status).**
**Depends on:** Domain business rules (R1–R7), `RefundService`, Retrieval/Context SDD.

## 1. Purpose
Define the typed capabilities the Agent may invoke. A tool *proposes or reads*; the backend decides. Tools hold no business rules.

## 2. Critical prerequisite — caller identity and ownership
`RefundService.request_refund(order_id, amount)` and order lookups take an `order_id` with **no notion of who is asking**. A tool that passes an LLM-supplied `order_id` through would let any customer act on any order. Therefore:
- Every tool call receives an **authenticated `CallerContext(customer_id, correlation_id)` supplied by the backend, never by the model**.
- Every order-scoped tool verifies `order.customer_id == caller.customer_id` before reading or acting; a non-owned order is reported exactly like a missing order (no existence leak).
- How a customer is authenticated at the API boundary is **not specified anywhere yet** (see D1). Until it is, tools can only be built and tested with an injected `CallerContext`; no public endpoint may expose them.

## 3. Tool interface
`Tool` = `name`, `description`, strict JSON-schema input (extra fields rejected), `read_only: bool`, and `async execute(args, caller) -> ToolResult`. `ToolResult` is `ok | error(code, safe_message)` with JSON-serializable data. A registry holds the closed set of tools; the model can only name registered tools.

## 4. V1 tool set
| Tool | Kind | Behavior |
| --- | --- | --- |
| `lookup_order` | read | Own order by id: status, amount, created_at, refund amounts split into `refunds_pending_amount` (requested or approved) and `refunds_processed_amount` (paid out), plus `refundable_remaining` (which counts both). |
| `list_my_orders` | read | Caller's orders, newest first, bounded (≤20). |
| `get_customer_profile` | read | Caller's name/email only. |
| `search_policy` | read | Retrieval + Context SDD; returns attributed context, never raw vectors. |
| `request_refund` | write (proposal) | See §5. |
Cancellation is **out of V1** (no cancellation service exists; `business-rules.md` defines none).

## 5. Write-tool policy
- `request_refund(order_id, amount)` calls `RefundService.request_refund` after the ownership check; result is a `REQUESTED` refund, not an approval. All existing validations (amount, window, cumulative) remain authoritative; domain errors map to safe, stable error codes.
- **Confirmation gate:** the Agent must obtain explicit customer confirmation of order and amount before a write tool executes; the gate is enforced by the Workflow (not by prompt wording), via a one-time confirmation token bound to (caller, tool, normalized args) with a short expiry (D3).
- **Idempotency:** write calls carry an idempotency key; a replay returns the first result and creates no second refund (requires a persistence change; D4).

## 6. Validation, errors, logging
Schema validation first, ownership second, domain third. Errors expose codes and safe messages, never SQL/stack/identifiers of other customers. Every execution logs `(correlation_id, tool, outcome, error_code, duration)` — never argument values beyond ids, never PII, never retrieved text.

## 7. Testing
Per-tool: valid, invalid schema, extra fields, non-owned order ≡ missing order, each domain error mapping; registry rejects unknown names; write tool without valid confirmation never reaches `RefundService`; replay is idempotent; logging contains no PII; concurrency covered by existing R6 tests.

## 8. Decisions needed
- **D1** Authentication model for end customers (blocking for any endpoint). Recommended: out of scope for this SDD; require an upstream authenticated `customer_id` and add a separate Auth SDD.
- **D2** Confirm cancellation is excluded from V1. Recommended: yes.
- **D3** Confirmation token expiry. Recommended 5 minutes, single use.
- **D4** Persisted idempotency record (new table + migration). Recommended: yes.
