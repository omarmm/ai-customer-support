from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import get_settings
from app.rag.chunking.composition import build_chunking_service
from app.rag.embeddings.composition import build_embedding_service
from app.rag.retrieval.composition import build_retrieval_service
from app.rag.vector_storage.composition import build_vector_store

settings = get_settings()


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.chunking_service = build_chunking_service(settings)
    application.state.embedding_service = build_embedding_service(settings)
    application.state.vector_store = build_vector_store(settings)
    application.state.retrieval_service = build_retrieval_service(
        settings,
        application.state.embedding_service,
        application.state.vector_store,
    )
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    return {"status": "ok"}
