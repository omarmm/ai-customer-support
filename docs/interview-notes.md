# Interview notes

Two lines per decision: what I did, and why. Details are in [`design-decisions.md`](design-decisions.md).

1. **Model proposes, backend decides.** The agent can only propose a refund; a domain service enforces the rules inside a locked transaction. The prompt is guidance, so an obedient fake model still cannot break authorization in the evaluation suite.
2. **Confirmation tokens.** Single-use, expiring, bound to customer, conversation and exact arguments, stored only as a hash. This stops replays, tampering and double clicks.
3. **Ownership looks like absence.** Someone else's order returns the same "not found" as a missing one, so the API never confirms an order exists. Identity comes from the bearer token, never from the model.
4. **Versioned vector index.** Each corpus build is an immutable Qdrant collection named by a hash, switched through an alias. Re-indexing never serves a half-built index and rollback is one switch.
5. **Bounded everything.** Deadlines, a bounded queue and step, token and time budgets mean a slow model degrades into a clear fallback instead of a hang. I found a real bug here: retries each had a full timeout.
6. **Guard against false claims.** A reply that claims a refund no tool made is blocked and gets one backend correction. It is a pattern match, so a safety net rather than a proof.
7. **Local model, measured.** Thinking off on `qwen3:8b` cut average latency from 9.4 s to 1.2 s with the same 3/3 proposals. Claude models were not measured.
8. **What I would do next.** Production auth, rate limiting, metrics and a load test. The queue limits are reasoned, not load-tested.

## Honest limits to mention

- Built with AI assistance (Claude Code); I can explain each decision above.
- The retrieval evaluation set was written together with the corpus, so it is a regression check, not independent ground truth.
- Wording errors by the model are still possible; the backend only guarantees what the system does, not always what it says.
