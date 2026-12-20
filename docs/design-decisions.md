# Design decisions and trade-offs

The short version of why the system is built the way it is. Each item names the decision, the reason, and what it costs.

## 1. The model proposes, the backend decides

- **Decision:** the agent can only *propose* a write. Refund rules (positive amount, order cap, cumulative cap, 30-day window) live in a domain service and run inside a database transaction with row locking.
- **Why:** model output is probabilistic; money movement must not be. The prompt is guidance, not enforcement.
- **Cost:** an extra confirmation step for the customer, and the model can be wrong in what it *says* even when it cannot be wrong in what it *does* (see 6).
- **Evidence:** an obedient fake model that follows any instruction passes every authorization scenario in the evaluation suite, so the backend, not the prompt, is what blocks cross-customer access and unconfirmed writes.

## 2. Confirmation tokens for writes

- **Decision:** a refund proposal returns a random token; only its hash is stored. The token is single-use, expires, and is bound to the customer, conversation and exact arguments. It is claimed with one atomic `UPDATE ... WHERE used_at IS NULL`.
- **Why:** replays, tampering and double clicks must not create a second refund, and a database leak must not leak usable tokens.
- **Cost:** idempotency is at message level plus the token, not a general per-tool idempotency-key table.

## 3. Ownership looks like absence

- **Decision:** a customer asking about someone else's order gets the same "not found" as for a missing order.
- **Why:** a different error would confirm that the order exists. The identity comes from the bearer token, never from the model.

## 4. Versioned vector index

- **Decision:** each corpus build is an immutable Qdrant collection named by a hash of the embedding configuration and chunk set. The active generation is switched atomically through an alias. Retrieval pins one generation per request and refuses to search if the embedding identity does not match.
- **Why:** re-indexing never serves a half-built index, a rollback is one alias switch, and a change of embedding model cannot silently mix incompatible vectors.
- **Cost:** more moving parts than "one collection, overwrite in place".

## 5. Bounded everything

- **Decision:** retrieval has overall/embedding/search deadlines and a bounded queue; the agent has step, tool-call, token and time budgets (a time budget that also bounds LLM retries).
- **Why:** a slow model or vector store must degrade into a clear fallback, not a hung request. A real bug found this way: retries each had a full timeout, so a turn could run twice as long as its budget.
- **Cost:** the concurrency limits (4 running, 16 queued) are reasoned, not load-tested.

## 6. Guard against false claims

- **Decision:** a reply that claims a refund outcome no tool produced is blocked. The model gets one backend correction before the turn falls back. The order lookup separates pending from processed refund amounts so the model cannot misread "requested" as "paid".
- **Why:** observed with a small local model: it said a refund was "processed" when it was only requested.
- **Cost:** the check is a pattern match tuned to English phrasing; it is a safety net, not a proof.

## 7. Spec first, then tests, then owner verification

- **Decision:** every subsystem has an approved spec; each task ends with an owner-run verification step, and CI runs the suite on every pull request.
- **Why:** it keeps scope honest and makes "done" mean evidence, not intent.

## 8. What the measurements say

On the refund flow, `qwen3:8b` with thinking disabled answered about 8x faster (1.2 s vs 9.4 s on average) and proposed the refund as reliably (3 of 3) as with thinking on, with identical safety results. See [`model-comparison.md`](model-comparison.md). Small sample, and Claude models are not yet measured.

## Known limits

Authentication is a local development mechanism; evaluation datasets were written together with the sample corpus; there is no rate limiting, metrics or load test yet. These are listed in [`project-status.md`](project-status.md).
