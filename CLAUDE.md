# Project notes for Claude Code

- Source of truth for project state: `specs/project-state.md`. Approved specs are under `specs/`.
- The LLM only proposes; the backend authorizes and acts (ownership checks, confirmation tokens for writes).
- Never commit secrets (`.env`, `ANTHROPIC_API_KEY`, `AUTH_SECRET`). Never merge to `master` without the owner's explicit instruction.
- Useful commands: `/start` (whole local stack), `/compare-models`, `/smoke`. OpenCode equivalents live in `.opencode/`.
- Local run guide: `docs/run-and-verify.md`. Models can be switched at runtime in `/demo` or the terminal chat (`python -m app.devtools.chat`, `/model`).
- Tests: `pytest tests` (the domain tests and the live-Ollama test need PostgreSQL and Ollama).
