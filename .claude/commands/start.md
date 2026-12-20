---
description: Start the whole local stack in one go (env, Docker, migrate, seed, index) and tell me where to open the demo
---

Run `scripts/dev-up.sh` from the repo root and report its real output.

Rules:
- Do not write secrets anywhere except `.env` (which is git-ignored) and never print them.
- If a step fails, show the exact error, diagnose the cause from logs (`docker compose logs api`), and fix only configuration problems (never application code) before retrying once.
- Warnings about missing Ollama models are not failures: tell me the exact `ollama pull` commands.
- End with the demo URL and which models are usable right now (Ollama models present, whether `ANTHROPIC_API_KEY` is set).
