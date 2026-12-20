# Run and verify the support assistant locally

## 1. Start the stack

Easiest: `scripts/dev-up.sh` (or `/start` in Claude Code). It creates and fills `.env` (only empty values; your own are never overwritten), builds, migrates, seeds, indexes, and prints the demo URL. Stop with `scripts/dev-up.sh down`. The manual steps below do the same thing. Note that `.env.example` deliberately leaves `DATABASE_URL` and `OLLAMA_URL` empty, so copying it alone is not enough.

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
    docker compose exec -T api python -m app.devtools.compare --write docs/model-comparison.md   # compare every available model

Then run `verify-task` as usual.

## Not run during development

Qdrant integration tests (VS281-E), live Ollama and Claude calls, `tests/domain` (needs PostgreSQL), the migration on PostgreSQL, docker compose, and the two evaluation commands above against live services. `starter.jsonl` and the sample `knowledge/` corpus were written together, so treat the scores as a smoke signal, not a quality measurement, until you replace them with real policies and human-reviewed labels.

## Try it yourself from the terminal

With the stack running and seeded (`APP_ENV=local`, `AUTH_SECRET` set):

    python -m app.devtools.chat --email alice@example.com

Type a message. `/model` lists the models and `/model qwen-fast`, `/model haiku`, `/model sonnet` switch the running assistant on the fly (local only). `/quit` prints response times per model. When the assistant proposes a refund, `/yes` confirms and `/no` drops it. `/quit` prints min/avg/p90/max response time for the session, which is the simplest way to compare models. Run it from the host with `python`, or inside the image with `docker compose run --rm --service-ports api python -m app.devtools.chat --url http://api:8000`.

## Using Claude as the provider

Claude is reached through the Anthropic API, so it needs an API key. A Claude.ai or Claude Code subscription login does not work here; the key comes from the Anthropic Console and is billed per token separately.

In `.env` (never commit it):

    LLM_PROVIDER=claude
    ANTHROPIC_API_KEY=<your key>
    LLM_MODEL=claude-sonnet-5-5        # or claude-haiku-5-5 for lower cost and latency

Optional: `CLAUDE_MAX_TOKENS` (default 4096), `ANTHROPIC_BASE_URL`, and `LLM_PRICING` if you want cost tracking (add an entry for the model, same format as the example in `.env.example`). Restart the API after changing `.env`, then run the terminal chat and `python -m app.agent.evaluation` to compare against `qwen3:8b`. The key is held in a secret-safe field and is never logged or printed.

### Get a Claude API key (about 3 minutes)

1. Open https://platform.claude.com/settings/keys and sign in or create an account. This is the Claude Console, separate from claude.ai.
2. Add a payment method or buy a few dollars of API credit (usage is billed per token, apart from any Claude subscription).
3. Click Create key, name it, and copy it immediately. It starts with `sk-ant-` and is shown only once.
4. Put it in `.env` as `ANTHROPIC_API_KEY=...` (never commit that file) and restart the API. Then `/model haiku` in the chat client works.

### What "thinking" means

Qwen3 thinks silently before it answers. That makes it slower, and it is the main reason one step can take many seconds. It is not related to tools: this project's tools are plain JSON actions the backend validates, so they work the same whether thinking is on or off. `OLLAMA_THINK=false` (or the `qwen-fast` preset) only skips the silent reasoning: faster, but the model may follow the "propose a refund" instruction less carefully. Compare `qwen` and `qwen-fast` with `python -m app.agent.evaluation` before choosing.
