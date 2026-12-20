# Run and verify the support assistant locally

## 1. Start the stack

    cp .env.example .env
    # edit .env: set AUTH_SECRET (at least 32 random characters) and APP_ENV=local
    docker compose up -d
    alembic upgrade head
    python -m app.devtools.seed          # refuses unless APP_ENV=local
    uvicorn app.main:app --reload

LLM provider:

- Local: `LLM_PROVIDER=ollama`, `LLM_MODEL=qwen3:8b` (pull the model first).
- Claude: `LLM_PROVIDER=claude`, `ANTHROPIC_API_KEY=...` in `.env` only. Never commit it.

Build the knowledge index (so `search_policy` has content). `knowledge/` ships with a small sample policy corpus; replace it with your real documents:

    python -m app.rag.indexing

This ingests, chunks and embeds `knowledge/`, builds a new generation, verifies the point count and activates it via the alias. Re-running with unchanged documents changes nothing.

## 2. Try it as a customer asking for a refund

1. Open `http://localhost:8000/demo` (available only when `APP_ENV=local`).
2. Sign in as `alice@example.com` (seed data: orders of 120.00, 45.50 and 80.00 where the last is 75 days old).
3. Ask: "I want a refund for my latest order".
4. The assistant proposes a refund and shows Confirm / Cancel. Nothing is written until you confirm.
5. Confirm. A `refunds` row with status `requested` is created. Confirming again does nothing.
6. Try as Alice: ask about Bob's order (`bob@example.com` order). It must behave as if the order does not exist.

## 3. Verification commands

    RUN_QDRANT_INTEGRATION=1 QDRANT_URL=http://localhost:6333 pytest tests/rag/vector_storage/
    pytest tests
    python -m app.rag.evaluation.retrieval evaluation/retrieval/starter.jsonl   # needs the index built
    python -m app.agent.evaluation                                              # APP_ENV=local, seeded DB, real LLM

Then run `verify-task` as usual.

## Not run during development

Qdrant integration tests (VS281-E), live Ollama and Claude calls, `tests/domain` (needs PostgreSQL), the migration on PostgreSQL, docker compose, and the two evaluation commands above against live services. `starter.jsonl` and the sample `knowledge/` corpus were written together, so treat the scores as a smoke signal, not a quality measurement, until you replace them with real policies and human-reviewed labels.
