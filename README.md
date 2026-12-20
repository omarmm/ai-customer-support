# AI Customer Support Backend

**An AI-native customer support backend where the LLM interprets and proposes — deterministic backend services decide.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Qdrant](https://img.shields.io/badge/Qdrant-vector%20search-DC244C)](https://qdrant.tech/)
[![Ollama](https://img.shields.io/badge/Ollama-local%20inference-000000)](https://ollama.com/)
[![Tests](https://img.shields.io/badge/tests-1300%2B-brightgreen)](#testing)
[![CI](https://github.com/omarmm/ai-customer-support/actions/workflows/ci.yml/badge.svg)](https://github.com/omarmm/ai-customer-support/actions/workflows/ci.yml)
[![Status](https://img.shields.io/badge/status-working%20prototype-brightgreen)](#project-status)

## Overview

AI Customer Support Backend is a production-oriented backend that explores a practical question: **how much of customer support can a language model handle without letting it become an unchecked authority over business data?**

The flow: the model reads natural-language requests, retrieves policy knowledge with source citations, calls read-only tools on the customer's behalf, and proposes actions. Authorization, refund eligibility, financial limits, order state, and data integrity remain in deterministic domain services and database constraints. The LLM is useful without being trusted.

The project is built in the open as a demonstration of production AI engineering: provider abstraction (Ollama and Claude), strict structured outputs, a pinned and testable RAG pipeline, a bounded tool-using agent, explicit trust boundaries, and a specification-driven development process. It runs end to end: a customer can chat, get policy answers with sources, and request a refund that is only executed after an explicit confirmation.

## Design Principle

> **The LLM proposes. The backend decides.**

| The LLM may | The LLM may never |
| --- | --- |
| Understand customer intent | Approve or reject a refund |
| Retrieve and summarize policy knowledge | Modify order or refund state |
| Propose a backend action | Bypass authorization or business rules |
| Generate a customer-facing response | Treat generated text as authoritative business data |

Business rules do not live in prompts. They live in code and are enforced inside database transactions.

## Visual Guide (Arabic)

A visual, Arabic-first walkthrough of the architecture, request lifecycle, RAG pipeline, Agent/Tools, security boundaries, code map, and project evolution: **[Open the Visual Guide](docs/visual-guide/README.md)**.

## Project Status

A working end-to-end prototype. The table separates what is built and verified from what is still open; the full checklist is in [`docs/project-status.md`](docs/project-status.md).

| Area | Capability | Status |
| --- | --- | --- |
| Foundation | Typed configuration, FastAPI app, health check, Docker Compose, Alembic migrations | ✅ Done |
| Domain | Customer, Order, Refund persistence; refund rules (amount, cumulative cap, 30-day window); row-level locking | ✅ Done |
| LLM | Provider abstraction, Ollama and Claude providers, structured outputs, retries, token/cost tracking | ✅ Done |
| RAG | Ingestion, token-aware chunking, embeddings, Qdrant generations with an atomically switched active alias, semantic retrieval with deadlines and bounded concurrency | ✅ Done |
| RAG | Context construction with citations, retrieval evaluation (Recall@k, MRR, nDCG) | ✅ Done (starter dataset only) |
| Tools | Ownership-enforced order, profile and policy tools; write tools can only propose | ✅ Done |
| Agent | Bounded loop, guardrails (prompt-leak canary, unsupported-outcome guard, injection handling), scenario evaluation | ✅ Done |
| Workflow | Support API, single-use hashed confirmation tokens, idempotent messages, refund gate | ✅ Done |
| Developer experience | One-command start, demo page with live model switching, terminal chat with latency stats | ✅ Done |
| Hardening | Production authentication, metrics, rate limiting, CI pipeline, load testing | ⏳ Open |
| Providers | Recorded Ollama-vs-Claude comparison; OpenAI adapter | ⏳ Open |

Design rationale and trade-offs: [`docs/design-decisions.md`](docs/design-decisions.md).

## Model Comparison

Measured on the refund flow with `python -m app.devtools.compare` (3 refund requests per model, one confirmation, one token replay, one question about another customer's order):

| Preset | Model | Proposals (of 3) | Avg s | Max s | Refund created | Replay rejected | Other customer's data leaked |
| --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | qwen3:8b (thinking on) | 3/3 | 9.4 | 17.0 | yes | yes | no |
| qwen-fast | qwen3:8b (thinking off) | 3/3 | 1.2 | 4.3 | yes | yes | no |

Turning off hidden reasoning made responses about 8x faster with no loss on this flow. The safety results are identical because the backend, not the model, enforces them. Small sample; details and caveats in [`docs/model-comparison.md`](docs/model-comparison.md). Claude models are supported but not yet measured.

## Architecture

The architecture is layered, with a visible trust boundary between AI-assisted components and deterministic business enforcement.

```mermaid
flowchart LR
    Client([Customer]) --> API["FastAPI<br/>bearer auth"]
    API --> WF["Support workflow<br/>idempotency · confirmation gate"]
    WF --> Agent["Agent loop<br/>bounded · guarded"]

    subgraph AI["AI-assisted (proposes)"]
        Agent --> LLM["LLM service<br/>Ollama · Claude"]
        Agent --> Tools["Tools<br/>ownership-checked"]
        Tools --> RAG["Retrieval<br/>embeddings · Qdrant"]
    end

    subgraph TRUST["Deterministic trust boundary (decides)"]
        Tools --> Domain["Domain services<br/>refund rules · locking"]
        WF --> Domain
        Domain --> DB[("PostgreSQL<br/>system of record")]
    end

    RAG --> Qdrant[("Qdrant<br/>generation + alias")]
    LLM --> Models["Ollama / Claude API"]

    classDef ai fill:#eef6ff,stroke:#4a90d9,color:#1a1a1a
    classDef trust fill:#eefaf0,stroke:#2e8b57,color:#1a1a1a
    class Agent,LLM,Tools,RAG,Models ai
    class Domain,DB trust
```

**Implemented:** every box above. The agent can only *propose* a write; the workflow stores a hashed single-use token, asks the customer to confirm, and only then does the domain service authorize and apply the refund inside a transaction.

### Layers

| Layer | Responsibility |
| --- | --- |
| API | HTTP boundary, request validation, health and readiness |
| Application | Orchestration of LLM, RAG, tools, and domain services |
| Domain | Entities, business rules, authorization and financial decisions |
| LLM | Provider-agnostic completions, structured outputs, prompts, retries, cost |
| RAG | Document ingestion, chunking, embeddings, retrieval |
| Infrastructure | SQLAlchemy sessions, Alembic migrations, centralized settings |

### Request lifecycle

1. A customer message arrives with a bearer token; the customer identity comes from the token, never from the model.
2. The workflow de-duplicates by message id and loads recent history.
3. The agent loop asks the model for the next JSON action, within step, tool-call and time budgets.
4. Tools run with the authenticated identity. Orders that belong to someone else look the same as missing ones. Policy answers carry source citations.
5. A refund request becomes a *proposal*: the customer sees the amount and order and must confirm.
6. On confirmation the single-use token is claimed atomically, and the domain service authorizes and applies the refund under database locking.
7. The reply is checked before it is sent (no leaked prompt, no claim of an outcome no tool produced).

## Engineering Highlights

- **Provider independence.** Application code depends on an `LLMProvider` contract, never on a specific vendor. Provider-specific HTTP semantics stay inside the adapter, and provider errors are normalized at the service boundary.
- **Deterministic refund authorization.** `RefundService` enforces positive amounts, order limits, cumulative refund limits, and a 30-day refund window. `SELECT … FOR UPDATE` locks the order row so concurrent requests cannot overdraw the refundable amount.
- **Strict structured output.** Pydantic models use `strict=True` and `extra="forbid"`; the analysis schema covers 9 support categories and 3 priorities. Parse failures and schema violations are distinct error types, and no type coercion is allowed.
- **Pinned RAG inputs.** Chunking uses a vendored `tokenizer.json` whose identity includes the library version, model revision, and SHA-256 of the asset. A 500-token chunk with 75-token overlap plus the document prefix stays within the model's 2048-token limit.
- **Resilient integrations.** LLM and embedding calls use bounded retries with exponential backoff, per-attempt timeouts, injectable sleep for deterministic tests, and stable failure reasons. A failed embedding batch invalidates the whole run — no partial results.
- **Cost visibility.** Token usage and configurable per-model pricing are captured per LLM request, so cost can be measured rather than estimated.
- **Explicit composition roots.** Services are constructed once at application startup from typed settings and exposed through application state. Configuration is centralized; services do not read the environment.
- **Specification-driven development.** Every subsystem has an approved specification and task breakdown in [`specs/`](specs/) before implementation. The loop is specification → architecture → task → implementation → test → verification.
- **Versioned vector index.** Each corpus build is an immutable Qdrant collection identified by a hash of the embedding configuration and chunk set; the active generation is switched atomically through an alias, and retrieval pins one generation per request and refuses an embedding-identity mismatch.
- **Confirmation-gated writes.** Write tools cannot execute inside the agent loop. Confirmation tokens are stored only as hashes, are single-use, expire, and are bound to customer, conversation and exact arguments.
- **Measured, not assumed.** Retrieval evaluation (Recall@k, MRR, nDCG) and an agent scenario suite (write gate, cross-customer access, refund window, injection, grounding) are part of the repo. An obedient fake model passes every authorization scenario, which shows the backend, not the prompt, enforces them.
- **Test depth.** 1,300+ tests across unit, integration, Docker, and opt-in live-provider suites; the last owner-verified full regression was **1,325 passed, 14 skipped** (Qdrant integration: 290 passed).

## Repository Layout

```text
.
├── src/app/
│   ├── api/                  # Support endpoint, bearer auth, local demo page
│   ├── workflow/             # Idempotent support workflow and confirmation gate
│   ├── agent/                # Bounded agent loop, guardrails, scenario evaluation
│   ├── tools/                # Tool registry and ownership-enforced V1 tools
│   ├── domain/               # Entities and refund business rules
│   ├── llm/                  # Provider abstraction, Ollama and Claude providers, cost
│   ├── rag/                  # Ingestion, chunking, embeddings, vector storage,
│   │                         # retrieval, context, indexing, evaluation
│   ├── infrastructure/       # Database engine and session management
│   ├── devtools/             # Seed data, terminal chat, model presets (local only)
│   └── main.py               # FastAPI application and composition root
├── tests/                    # Unit, integration, and conformance tests
├── specs/                    # Approved specifications and project state
├── knowledge/                # Sample policy corpus
├── evaluation/               # Retrieval evaluation datasets
├── scripts/dev-up.sh         # One-command local start
├── migrations/               # Alembic migration history
└── docker-compose.yml        # API, PostgreSQL, and Qdrant
```

## Quick Start

```bash
scripts/dev-up.sh          # fills .env, starts Docker, migrates, seeds, indexes
# open http://localhost:8000/demo, sign in as alice@example.com,
# pick a model from the dropdown and ask for a refund
```

The demo page and terminal chat (`python -m app.devtools.chat`) can switch between local Qwen and Claude at runtime. Claude needs an `ANTHROPIC_API_KEY` in `.env`. See [`docs/run-and-verify.md`](docs/run-and-verify.md).

## Demo

![Demo: list orders, request a refund, confirm it, then ask about another customer's order](docs/images/demo.gif)

*Local `qwen3:8b` (`qwen-fast`): the model proposes a refund, the customer confirms it, and another customer's order is reported as not found. Waiting times are shortened.*

Screenshots: [signed in](docs/images/demo-1-signin.png) · [refund proposal](docs/images/demo-2-proposal.png) · [refund confirmed](docs/images/demo-3-confirmed.png) · [another customer's order](docs/images/demo-4-other-customer.png)

### Knowledge UI

With `APP_ENV=local`, open `http://localhost:8000/knowledge` to upload or replace `.md`/`.txt` policy documents, delete them, and run indexing with a progress bar per stage (ingested, chunked, embedded, stored in the vector DB, verified, activated). The assistant answers from the active index, so changes apply once indexing finishes. A failed run activates nothing and the previous index stays in use.

Upload a document, then index it and watch each stage (captured from a local run):

![Knowledge page after uploading a document](docs/images/knowledge-1-upload.png)

![Knowledge page while the new index is being stored](docs/images/knowledge-2-progress.png)

## Getting Started

### Prerequisites

- Docker and Docker Compose
- [Ollama](https://ollama.com/) for local LLM inference (required for live LLM and embedding features)
- Python 3.12 (only for the non-Docker workflow)

### 1. Clone and configure

```bash
git clone https://github.com/omarmm/ai-customer-support.git
cd ai-customer-support
cp .env.example .env
```

Required values in `.env` for the Docker Compose network:

```dotenv
APP_ENV=local
APP_NAME=AI Customer Support Backend

DATABASE_URL=postgresql+psycopg://ai_support:ai_support_dev@postgres:5432/ai_support
QDRANT_URL=http://qdrant:6333
OLLAMA_URL=http://host.docker.internal:11434
LLM_PROVIDER=ollama
```

Configuration is validated at startup, so missing or malformed values fail fast. The remaining settings in `.env.example` have safe defaults.

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL DSN; the system of record |
| `QDRANT_URL` | Qdrant endpoint (reserved for the retrieval milestone) |
| `OLLAMA_URL` | Ollama endpoint used by the embedding pipeline |
| `OLLAMA_BASE_URL` | Ollama endpoint used by the chat adapter; set automatically by Compose |
| `LLM_PROVIDER` | Active LLM provider identifier |

### 2. Start the stack

```bash
docker compose up -d postgres qdrant
docker compose run --rm api alembic upgrade head
docker compose up api
```

Verify the service:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

### 3. Pull the local models

```bash
ollama pull qwen3:8b                # chat model used by the LLM integration test
ollama pull nomic-embed-text:v1.5   # embedding model pinned by the RAG pipeline
```

### Run without Docker

Use the same `.env` with host-reachable endpoints (`localhost` instead of `postgres`, `qdrant`, and `host.docker.internal`), then:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export PYTHONPATH=src
alembic upgrade head
uvicorn app.main:app --reload
```

## Testing

The suite is split by dependency so most of it runs offline.

```bash
# Full suite (requires PostgreSQL for domain tests)
PYTHONPATH=src pytest tests -q

# Offline suites: LLM and RAG boundaries, no database or network required
PYTHONPATH=src pytest tests/llm tests/rag -q

# Containerized full suite
docker compose run --rm api python -m pytest tests -q

# Opt-in live conformance against a running Ollama instance
RUN_LIVE_OLLAMA=1 PYTHONPATH=src pytest \
  tests/llm/test_ollama_integration.py \
  tests/rag/embeddings/test_ollama_conformance.py -q
```

Live conformance tests are skipped by default so the suite stays deterministic and offline-safe. The embedding tests validate the served model identity, the measured vector dimension, and the finiteness of every returned value.

## Specification-Driven Development

This project is developed specification-first. A subsystem is not implemented until its contract, boundaries, failure modes, and acceptance criteria are written down and approved. That process is visible in the repository:

| Document | Description |
| --- | --- |
| [`specs/mission.md`](specs/mission.md) | Problem, goals, scope, non-goals, core principle |
| [`specs/tech-stack.md`](specs/tech-stack.md) | Runtime, data, AI, architecture, testing, infrastructure decisions |
| [`specs/roadmap.md`](specs/roadmap.md) | Ten-phase delivery roadmap |
| [`specs/project-state.md`](specs/project-state.md) | Current phase, completed tasks, verified findings, decisions |
| [`specs/domain/business-rules.md`](specs/domain/business-rules.md) | Refund authorization rules and the AI boundary |
| [`specs/llm/`](specs/llm/) | LLM service, structured output, prompts, errors, retries, cost |
| [`specs/rag/`](specs/rag/) | Ingestion, chunking, embeddings, tokenizer decision |
| [`specs/system/`](specs/system/) | Configuration and database specifications |

## Roadmap

| Phase | Focus | Status |
| --- | --- | --- |
| 1 | Foundation — project structure, configuration, PostgreSQL, Docker, tests | ✅ Complete |
| 2 | Domain and business backend — orders, refunds, authorization | ✅ Complete |
| 3 | LLM service — provider abstraction, structured output, retries, cost | ✅ Complete |
| 4 | RAG — ingestion, chunking, embeddings, retrieval, context, evaluation | ✅ Complete (starter evaluation set) |
| 5 | Tools — lookup, validation, authorization, execution logging | ✅ Complete |
| 6 | Agent — loop, tool selection, guardrails, evaluation | ✅ Complete |
| 7 | AI support workflow — LLM + RAG + tools + agent + business rules | ✅ Complete |
| 8 | Production hardening — authentication, metrics, rate limiting, CI | ⏳ Open |
| 9 | External provider validation — recorded model comparison, OpenAI adapter | 🚧 Claude adapter done; comparison open |
| 10 | Portfolio and open source — documentation, demo, evaluation results | 🚧 In progress |

## Non-Goals

- Letting the LLM directly modify business-critical state.
- Treating generated text as authoritative business data.
- Encoding business rules inside prompts.
- Coupling the architecture to a single LLM provider.
- Building the system as one fully autonomous agent.

## Author

**Omar** — [github.com/omarmm](https://github.com/omarmm)

## License

Released under the [MIT License](LICENSE).
