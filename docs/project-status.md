# Project status

Legend: ✅ done and verified · 🟡 built, but not yet measured on real data · ⬜ open

```text
AI Customer Support Backend
├── Foundation
│   ├── ✅ Typed settings, FastAPI app, health check
│   ├── ✅ PostgreSQL + Alembic migrations
│   └── ✅ Docker Compose, one-command start (scripts/dev-up.sh)
├── Domain (deterministic, the final authority)
│   ├── ✅ Customer / Order / Refund persistence
│   ├── ✅ Refund rules: positive amount, order cap, cumulative cap, 30-day window
│   └── ✅ Row-level locking against concurrent refunds
├── LLM layer
│   ├── ✅ Provider abstraction, strict structured output, prompt registry
│   ├── ✅ Retries, timeouts, token and cost tracking
│   ├── ✅ Ollama provider (thinking on/off setting)
│   └── 🟡 Claude provider (unit-tested; no live run yet)
├── RAG
│   ├── ✅ Ingestion → token-aware chunking → embeddings
│   ├── ✅ Versioned Qdrant index (immutable generations, atomic alias switch)
│   ├── ✅ Retrieval: deadlines, bounded concurrency, identity check
│   ├── ✅ Context construction with source citations
│   ├── ✅ Index builder (python -m app.rag.indexing)
│   └── 🟡 Retrieval evaluation: runner done, dataset is a small starter set
├── Tools and agent
│   ├── ✅ Ownership-enforced tools (other customers' orders look missing)
│   ├── ✅ Writes can only be proposed, never executed by the agent
│   ├── ✅ Bounded loop, prompt-leak canary, unsupported-outcome guard
│   └── 🟡 Scenario evaluation: 8 scenarios, passes with a deliberately obedient fake model
├── Workflow and API
│   ├── ✅ POST /v1/support/messages with bearer auth
│   ├── ✅ Idempotent messages, single-use hashed confirmation tokens
│   └── ✅ Owner-tested: refund proposal, confirmation, replay rejection, missing order
├── Developer experience
│   ├── ✅ /demo page with live model switching and response times
│   └── ✅ Terminal chat with per-model latency stats
├── Quality gates
│   ├── ✅ 1,300+ tests; owner-run verification of every task
│   └── ✅ CI on GitHub Actions (PostgreSQL service; live Ollama/Qdrant suites stay opt-in)
└── Open work (prioritised)
    ├── 1. ✅ CI on GitHub Actions (done)
    ├── 2. 🟡 Model comparison recorded for qwen vs qwen-fast (docs/model-comparison.md); Haiku and Sonnet still to add
    ├── 3. ⬜ Real evaluation data: your own policies and human-reviewed labels
    ├── 4. ⬜ Production authentication (today: dev-grade HMAC token, local only)
    ├── 5. ⬜ Rate limiting, metrics, structured logging
    ├── 6. ⬜ Load test: concurrency limits (4 / queue 16) are not measured
    ├── 7. ⬜ OpenAI adapter (optional)
    └── 8. ⬜ Portfolio polish: demo GIF, architecture diagram in README (done), short write-up
```

## Known limitations (stated honestly)

- Authentication is a local development mechanism, not an identity provider.
- `qwen3:8b` does not propose refunds reliably; a stronger model is more dependable.
- The unsupported-outcome guard is a regex tuned to English phrasing.
- Policy answers are not verified against the retrieved text. Found in the knowledge UI test: after a gift-card document was deleted and re-indexed, `qwen3:8b` (`qwen-fast`) still invented a gift-card policy 3 out of 3 times, sometimes citing a document that does not mention it, and once claimed price matching that no document states. Prompt changes did not fix it. Next options: try a Claude model, or add a backend check that a policy reply's key terms appear in the cited chunk.
- Retrieval and agent evaluation sets were written together with the sample corpus, so the scores are a smoke signal, not independent ground truth.
- Database tests for concurrency need PostgreSQL; most other tests run offline.

## CV description

**AI Customer Support Backend** (personal project, [github.com/omarmm/ai-customer-support](https://github.com/omarmm/ai-customer-support))

- Designed and built an AI support agent in Python (FastAPI, PostgreSQL, Qdrant) where the LLM only proposes actions and deterministic backend code authorizes them; refunds require a single-use, hashed confirmation token and run under row-level locking.
- Implemented a RAG pipeline with a versioned vector index (immutable Qdrant generations switched atomically via alias) and source-cited answers.
- Built a provider-agnostic LLM layer supporting local Qwen (Ollama) and Claude, with retries, cost tracking, and runtime model switching for side-by-side latency comparison.
- Added guardrails against prompt injection, cross-customer data access and false outcome claims, validated with a scenario evaluation suite and 1,300+ automated tests.
- Followed a specification-first workflow (approved specs, task breakdowns, owner verification gates) and Dockerized the stack with a one-command local start.
