# AI Customer Support Backend — Roadmap

## Phase 1 — Foundation

- Project structure
- Python environment
- FastAPI application
- Configuration management
- PostgreSQL
- Database migrations
- Health checks
- Testing foundation
- Docker development environment

## Phase 2 — Domain & Business Backend

- Users
- Orders
- Order status
- Cancellation rules
- Refund eligibility
- Authorization
- Refund decision service

The backend remains the final authority for all business-critical decisions.

## Phase 3 — LLM Service

- LLM provider abstraction
- Ollama provider
- Structured outputs
- Prompt management
- LLM error handling
- Timeouts
- Retries
- Token and cost tracking
- LLM service tests

## Phase 4 — RAG

- Knowledge document ingestion
- Chunking
- Embeddings
- Qdrant integration
- Semantic retrieval (SDD and dependency-ordered task breakdown approved; implementation blocked by Embeddings and Vector Storage amendments)
- Embeddings query-operation amendment (T279 approved; T280 verified and closed)
- Metadata filtering (included in the approved Retrieval V1 contract)
- Context construction (SDD drafted: `specs/rag/knowledge-context-and-attribution.md`, approved 2026-12-17; implemented, pending owner verification)
- Source attribution (same SDD)
- Retrieval evaluation (SDD drafted: `specs/rag/retrieval-evaluation.md`, approved 2026-12-17; implemented, pending owner verification)
- RAG failure handling (same context SDD)

## Phase 5 — Tools

(SDD drafted: `specs/tools/tools.md`, approved 2026-12-17; implemented, pending owner verification)

- Tool interface
- Order lookup tool
- Customer lookup tool
- Policy search tool
- Tool validation
- Tool authorization
- Tool execution logging
- Tool error handling

## Phase 6 — Agent

(SDD drafted: `specs/agent/agent.md`, approved 2026-12-17; implemented, pending owner verification)

- Agent state
- Agent loop
- Tool selection
- RAG integration
- State management
- Stop conditions
- Guardrails
- Agent evaluation

The agent must operate within the capabilities and constraints defined by the specifications.

## Phase 7 — AI Support Workflow

(SDD drafted: `specs/workflow/support-workflow.md`, approved 2026-12-17; implemented, pending owner verification)

Combine:

LLM
+
RAG
+
Tools
+
Agent
+
Backend Business Rules

The system will support realistic customer-support workflows such as:

- Order status
- Cancellation requests
- Refund eligibility
- Policy questions

## Phase 8 — Production Hardening

- Structured logging
- Correlation IDs
- Metrics
- Error tracking
- Rate limiting
- Security controls
- Idempotency
- Retry policies
- Fallback strategies
- AI evaluation
- Performance testing
- Cost monitoring

## Phase 9 — External Provider Validation

- OpenAI provider
- Provider comparison
- Model configuration
- Production-oriented LLM evaluation
- Cost comparison

The system must continue to support local development through Ollama.

## Phase 10 — Portfolio & Open Source

- README
- Architecture documentation
- API documentation
- SDD documentation
- Setup instructions
- Example workflows
- Evaluation results
- Architecture diagrams
- Production considerations
