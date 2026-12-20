---
name: smoke
description: Run the end-to-end local smoke test (stack up, migrate, seed, refund proposal and confirmation, authorization and auth checks) and report actual evidence.
compatibility: opencode
---

# Smoke Test

Run from the repository root with `APP_ENV=local` and an `AUTH_SECRET` of at least 32 characters (use a temporary runtime value; never write secrets to files or commit them).

## Steps

1. `git pull`, then `docker compose build api` (a stale image makes new modules appear missing), `docker compose config`, then `docker compose up -d`; wait for postgres and qdrant to be healthy.
2. `alembic upgrade head`; record `alembic current`.
3. `python -m app.devtools.seed`.
4. `python -m app.rag.indexing` and record the generation id. If Ollama is not reachable, record the exact blocker and continue with the steps that do not need retrieval.
5. Start the API and check `GET /health` is 200 and `GET /demo` is 200.
6. Issue a dev token for `alice@example.com` through `POST /v1/dev/token`.
7. Send a refund request for one of Alice's orders. Expect a pending confirmation and no `refunds` row yet.
8. Confirm with the returned token. Expect exactly one `refunds` row with status `requested`.
9. Replay the same token. Expect `CONFIRMATION_INVALID` and no second row.
10. As Alice, ask about one of Bob's orders. Expect it to read as not found, with none of Bob's data.
11. Post without a bearer token. Expect HTTP 401.
12. Optionally run `python -m app.agent.evaluation` and report the table.
13. Stop only the processes you started and run `docker compose down`.

## Reporting

For every step give the command and the observed result. Mark any step that could not run with its exact blocker. Never claim a pass without output.
