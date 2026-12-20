from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.agent.agent import AgentConfig, SupportAgent
from app.api.support import dev_router, router as support_router
from app.core.config import get_settings
from app.devtools.knowledge_admin import IndexJobs, build_admin, default_index_runner
from app.infrastructure.database.session import SessionLocal
from app.llm.cost import CostCalculator, PricingTable
from app.llm.providers.factory import build_llm_provider
from app.llm.retry import RetryPolicy
from app.llm.services.llm_service import LLMService
from app.rag.chunking.composition import build_chunking_service
from app.rag.embeddings.composition import build_embedding_service
from app.rag.retrieval.composition import build_retrieval_service
from app.rag.vector_storage.composition import build_vector_store
from app.tools.builtin import build_registry
from app.workflow.support import SupportWorkflow

settings = get_settings()


def build_support_workflow(application: FastAPI, runtime_settings=None) -> SupportWorkflow:
    """Compose the support stack. Performs no network I/O.

    ``runtime_settings`` lets the local-only model switcher rebuild the stack
    with a different provider/model; production composition passes nothing.
    """

    cfg = runtime_settings or settings

    llm = LLMService(
        build_llm_provider(cfg),
        retry_policy=RetryPolicy.from_settings(cfg),
        cost_calculator=CostCalculator(PricingTable.from_settings(cfg)),
    )
    registry = build_registry(
        SessionLocal,
        application.state.retrieval_service,
        context_max_chars=cfg.context_max_chars,
    )
    agent = SupportAgent(
        llm,
        registry,
        AgentConfig(
            model=cfg.llm_model,
            max_steps=cfg.agent_max_steps,
            max_tool_calls=cfg.agent_max_tool_calls,
            time_budget_seconds=cfg.agent_time_budget_seconds,
            history_turns=cfg.agent_history_turns,
            history_chars=cfg.agent_history_chars,
            context_max_chars=cfg.context_max_chars,
        ),
    )
    return SupportWorkflow(
        session_factory=SessionLocal,
        agent=agent,
        registry=registry,
        confirmation_ttl_seconds=cfg.confirmation_ttl_seconds,
        max_message_chars=cfg.support_message_max_chars,
    )


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.settings = settings
    application.state.session_factory = SessionLocal
    application.state.chunking_service = build_chunking_service(settings)
    application.state.embedding_service = build_embedding_service(settings)
    application.state.vector_store = build_vector_store(settings)
    application.state.retrieval_service = build_retrieval_service(
        settings,
        application.state.embedding_service,
        application.state.vector_store,
    )
    application.state.support_workflow = build_support_workflow(application)
    application.state.workflow_builder = lambda runtime: build_support_workflow(application, runtime)
    application.state.active_preset = None
    application.state.knowledge_admin = build_admin(settings)
    application.state.index_jobs = IndexJobs(default_index_runner(settings))
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(support_router)
if settings.app_env == "local":
    app.include_router(dev_router)


@app.get("/health")
def health():
    return {"status": "ok"}
