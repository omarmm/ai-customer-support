---
description: Compare all available model presets on the refund flow and write a results table
---

Precondition: the stack is running (`/start`). Never change application code and never print secrets. Report only observed output.

Run inside the API container (it writes real 5.00 test refunds to the seeded order, local only):

    docker compose exec -T api python -m app.devtools.compare --write docs/model-comparison.md

It runs every preset that is available (Claude presets are skipped when `ANTHROPIC_API_KEY` is not set). Show me the resulting table exactly as printed, say which presets were skipped and why, and give one sentence on which model to rely on. If it fails, show the exact error. Do not commit; I will review `docs/model-comparison.md` first.
