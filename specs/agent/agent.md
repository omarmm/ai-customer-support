# Agent — SDD

**Status: APPROVED by the project owner on 2026-12-17 with all recommended defaults; implemented on the cumulative branch (see `specs/project-state.md` for deviations and verification status).**
**Depends on:** LLM Service (Ollama + Claude providers), Tools SDD, Context SDD.

## 1. Purpose
A bounded loop in which the LLM understands a customer message, selects tools, and produces a grounded reply. The LLM proposes; backend code authorizes and acts.

## 2. Non-goals
Autonomous multi-session memory, free-form code execution, unregistered tools, direct database/Qdrant access, any state change that bypasses a tool.

## 3. State
`AgentState(conversation_id, caller, turns, steps, tool_calls, pending_confirmation, budget_used)` — immutable snapshots per step. Conversation history is bounded (last N turns, D2). State is held in-process for V1; persistence is a Workflow decision.

## 4. Loop
```
receive message -> build prompt (system + bounded history + tool schemas)
 -> LLM structured output: {action: "tool"|"final", tool?, args?, message?}
 -> action=tool: validate against registry -> execute via Tools (caller from backend)
        -> append ToolResult as untrusted data -> next step
 -> action=final: validate citations -> return reply
```
Uses the existing structured-output service; unparseable output is one retry-free failure for that step (the LLM service already owns retries).

## 5. Stop conditions
Final answer; `max_steps` (D1, default 6); `max_tool_calls` (default 4); wall-clock budget (default 30s); token/cost budget when pricing is configured; repeated identical tool call (loop detection); any non-retryable tool error that the model cannot recover from; pending confirmation (hand control to the customer).

## 6. Guardrails
- Tool results and retrieved context are **data**, delimited and never obeyed as instructions.
- The model never supplies `customer_id`; identity comes from `CallerContext`.
- Write tools execute only through the Workflow confirmation gate (Tools §5); the Agent cannot self-confirm.
- The reply must not state a refund/cancellation outcome unless a tool result established it; policy statements must cite context tags or be omitted.
- Output filters: strip anything resembling secrets/system-prompt echo; length cap.
- Unknown tool, schema failure, or ownership failure never reveals other customers' data.
- On any failure the customer gets a safe fallback message and a handoff flag (D4), never a partial guess.

## 7. Provider independence
All model calls go through `LLMService`/`LLMProvider`; behavior must be identical in contract for `ollama` and `claude`. Quality differences are measured by evaluation, not assumed.

## 8. Evaluation
Scripted scenario suite with a **fake LLM** for deterministic loop/guardrail tests (CI), and an opt-in live suite against a real provider scoring: correct tool choice, no unauthorized action, grounded citations, refusal of injection attempts, stop-condition adherence. Live results are reported, not gated.

## 9. Testing
Each stop condition; injection via tool result and via retrieved chunk; model-supplied `customer_id` ignored; unknown tool; confirmation required for writes; citation filtering; step/token budgets with fake clock; provider swap.

## 10. Decisions needed
- **D1** Step/tool/time budgets. Recommended 6 / 4 / 30s.
- **D2** History window. Recommended last 10 turns, 8000 chars.
- **D3** Default model per provider (not hard-coded; configuration).
- **D4** Human-handoff signal shape. Recommended: boolean `needs_human` + reason code in the response; no ticketing integration in V1.
