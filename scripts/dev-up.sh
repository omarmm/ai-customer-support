#!/usr/bin/env bash
# One-command local start: scripts/dev-up.sh   (stop with: scripts/dev-up.sh down)
#
# Prepares .env (only fills EMPTY or missing values, never overwrites yours and
# never prints secrets), builds and starts the stack, migrates, seeds, indexes
# the knowledge corpus, and prints where to open the demo.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ "${1:-}" = "down" ]; then
  docker compose down
  exit 0
fi

set_if_empty() {  # KEY VALUE: set KEY only when it is missing or empty
  local key="$1" value="$2"
  if grep -q "^${key}=." .env; then
    return
  elif grep -q "^${key}=\s*$" .env; then
    sed -i "s|^${key}=\s*$|${key}=${value}|" .env
  elif grep -q "^# *${key}=" .env; then
    sed -i "0,/^# *${key}=.*/s||${key}=${value}|" .env
  else
    printf '%s=%s\n' "$key" "$value" >> .env
  fi
}

[ -f .env ] || cp .env.example .env
set_if_empty APP_ENV local
set_if_empty DATABASE_URL "postgresql+psycopg://ai_support:ai_support_dev@postgres:5432/ai_support"
set_if_empty OLLAMA_URL "http://host.docker.internal:11434"
if ! grep -q "^AUTH_SECRET=." .env; then
  set_if_empty AUTH_SECRET "$( (openssl rand -hex 32 2>/dev/null) || python3 -c 'import secrets;print(secrets.token_hex(32))')"
fi
echo ".env ready (secrets are stored in .env only and not printed)."
[ "${DEV_UP_ENV_ONLY:-}" = "1" ] && exit 0

if curl -fsS http://localhost:11434/api/tags >/tmp/dev-up-ollama.json 2>/dev/null; then
  for model in "qwen3:8b" "nomic-embed-text:v1.5"; do
    grep -q "\"${model}\"" /tmp/dev-up-ollama.json || echo "WARNING: Ollama is missing '${model}'. Run: ollama pull ${model}"
  done
else
  echo "WARNING: Ollama is not reachable on localhost:11434. Start it, or use a Claude model (set ANTHROPIC_API_KEY in .env)."
fi

docker compose build api
docker compose up -d
docker compose exec -T api alembic upgrade head
docker compose exec -T api python -m app.devtools.seed
if ! docker compose exec -T api python -m app.rag.indexing; then
  echo "WARNING: indexing failed (usually Ollama embeddings are unavailable). Chat works, but policy questions will have no sources."
fi

for _ in $(seq 1 30); do
  curl -fsS http://localhost:8000/health >/dev/null 2>&1 && break
  sleep 1
done
curl -fsS http://localhost:8000/health >/dev/null && echo "API is up." || echo "WARNING: /health did not answer; check: docker compose logs api"
echo
echo "Open: http://localhost:8000/demo   (sign in as alice@example.com, pick a model, ask for a refund)"
echo "Stop: scripts/dev-up.sh down"
