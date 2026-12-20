"""Composition root for RetrievalService. Performs no network I/O."""

from __future__ import annotations

from app.core.config import Settings
from app.rag.retrieval.service import (
    ActiveVectorStore,
    QueryEmbedder,
    RetrievalLimits,
    RetrievalService,
)

__all__ = ["build_retrieval_service"]


def build_retrieval_service(
    settings: Settings,
    embedding_service: QueryEmbedder,
    vector_store: ActiveVectorStore,
) -> RetrievalService:
    return RetrievalService(
        embedder=embedding_service,
        vector_store=vector_store,
        limits=RetrievalLimits(
            max_query_length=settings.retrieval_max_query_length,
            max_concurrency=settings.retrieval_max_concurrency,
            queue_capacity=settings.retrieval_queue_capacity,
        ),
    )
