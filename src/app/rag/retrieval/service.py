"""RetrievalService: validated, deadline-bounded, all-or-nothing retrieval.

Flow (spec §18.3): validate -> admission -> resolve active-generation snapshot
-> embed query -> compare identity -> search the pinned generation -> validate
candidates -> envelope. Retrieval performs no retries of its own and never
re-resolves the alias after taking its snapshot.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Protocol, TypeVar

from app.rag.embeddings.contracts import QueryEmbedding
from app.rag.embeddings.exceptions import EmbeddingError
from app.rag.retrieval.contracts import (
    RetrievalCandidate,
    RetrievalEvent,
    RetrievalRequest,
    RetrievalResult,
)
from app.rag.retrieval.exceptions import (
    ActiveGenerationNotFound,
    IncompatibleEmbeddingSpace,
    InvalidRetrievalRequest,
    RetrievalCapacityExceeded,
    RetrievalDeadlineExceeded,
    RetrievalEmbeddingError,
    RetrievalError,
    RetrievalResponseContractError,
    RetrievalVectorSearchError,
)
from app.rag.vector_storage.contracts import (
    GenerationInfo,
    SearchPointsRequest,
    SearchPointsResult,
)
from app.rag.vector_storage.exceptions import (
    VectorGenerationNotFound,
    VectorStoreError,
)

logger = logging.getLogger("app.rag.retrieval")

T = TypeVar("T")

OVERALL_DEADLINE_SECONDS = 10.0
EMBEDDING_STAGE_SECONDS = 5.0
SEARCH_STAGE_SECONDS = 3.0


class QueryEmbedder(Protocol):
    async def embed_query(self, query: str) -> QueryEmbedding: ...


class ActiveVectorStore(Protocol):
    def get_active_generation_info(self) -> GenerationInfo: ...

    def search(self, request: SearchPointsRequest) -> SearchPointsResult: ...


@dataclass(frozen=True)
class RetrievalLimits:
    """Per-process admission and timing limits (T282/R-19/R-20)."""

    max_query_length: int = 2000
    max_concurrency: int = 4
    queue_capacity: int = 16
    overall_deadline: float = OVERALL_DEADLINE_SECONDS
    embedding_timeout: float = EMBEDDING_STAGE_SECONDS
    search_timeout: float = SEARCH_STAGE_SECONDS

    def __post_init__(self) -> None:
        if self.max_query_length < 1 or self.max_concurrency < 1:
            raise ValueError("query length and concurrency must be positive")
        if self.queue_capacity < 0:
            raise ValueError("queue_capacity must not be negative")
        for value in (self.overall_deadline, self.embedding_timeout, self.search_timeout):
            if value <= 0:
                raise ValueError("timeouts must be positive")


def _log_event(event: RetrievalEvent) -> None:
    logger.info("retrieval.completed", extra={"retrieval_event": event})


class RetrievalService:
    def __init__(
        self,
        embedder: QueryEmbedder,
        vector_store: ActiveVectorStore,
        limits: RetrievalLimits | None = None,
        *,
        clock: Callable[[], float] = time.monotonic,
        event_sink: Callable[[RetrievalEvent], None] = _log_event,
    ) -> None:
        self._embedder = embedder
        self._store = vector_store
        self._limits = limits or RetrievalLimits()
        self._clock = clock
        self._sink = event_sink
        self._slots = asyncio.Semaphore(self._limits.max_concurrency)
        self._waiting = 0

    async def retrieve(
        self, request: RetrievalRequest, *, correlation_id: str | None = None
    ) -> RetrievalResult:
        started = self._clock()
        deadline = started + self._limits.overall_deadline
        state: dict[str, Any] = {}

        try:
            self._validate(request)
        except RetrievalError as exc:
            self._emit_failure(exc.code, started, correlation_id, request, state)
            raise

        try:
            await self._admit(deadline)
        except RetrievalError as exc:
            self._emit_failure(exc.code, started, correlation_id, request, state)
            raise

        try:
            result = await self._run(request, deadline, state)
        except RetrievalError as exc:
            self._emit_failure(exc.code, started, correlation_id, request, state)
            raise
        except Exception:
            self._emit_failure(
                "RETRIEVAL_INTERNAL_ERROR", started, correlation_id, request, state
            )
            raise
        finally:
            self._slots.release()

        self._sink(
            RetrievalEvent(
                outcome="success",
                correlation_id=correlation_id,
                active_generation_id=result.active_generation_id,
                embedding_config_id=state.get("embedding_config_id"),
                requested_limit=request.limit,
                result_count=len(result.results),
                filter_field_names=self._filter_names(request),
                embedding_duration_ms=state.get("embedding_ms"),
                vector_search_duration_ms=state.get("search_ms"),
                total_duration_ms=self._ms(started),
                retry_count=state.get("retry_count"),
            )
        )
        return result

    def _validate(self, request: RetrievalRequest) -> None:
        if not isinstance(request, RetrievalRequest):
            raise InvalidRetrievalRequest("request must be a RetrievalRequest")
        if len(request.query) > self._limits.max_query_length:
            raise InvalidRetrievalRequest("query exceeds the maximum length")

    async def _admit(self, deadline: float) -> None:
        if not self._slots.locked():
            await self._slots.acquire()
            return
        if self._waiting >= self._limits.queue_capacity:
            raise RetrievalCapacityExceeded("retrieval capacity is exhausted")
        remaining = deadline - self._clock()
        if remaining <= 0:
            raise RetrievalDeadlineExceeded("retrieval deadline exceeded")
        self._waiting += 1
        try:
            await asyncio.wait_for(self._slots.acquire(), timeout=remaining)
        except TimeoutError as exc:
            raise RetrievalDeadlineExceeded("retrieval deadline exceeded") from exc
        finally:
            self._waiting -= 1

    async def _run(
        self, request: RetrievalRequest, deadline: float, state: dict[str, Any]
    ) -> RetrievalResult:
        # 1. Trusted active-generation snapshot, taken once.
        began = self._clock()
        try:
            snapshot = await self._stage(
                asyncio.to_thread(self._store.get_active_generation_info),
                self._limits.search_timeout,
                deadline,
                RetrievalVectorSearchError,
            )
        except VectorGenerationNotFound as exc:
            raise ActiveGenerationNotFound("no active generation is available") from exc
        except VectorStoreError as exc:
            raise RetrievalVectorSearchError(
                "active generation could not be resolved", cause=exc
            ) from exc
        finally:
            state["search_ms"] = self._ms(began)

        # 2. Query embedding.
        began = self._clock()
        try:
            query = await self._stage(
                self._embedder.embed_query(request.query),
                self._limits.embedding_timeout,
                deadline,
                RetrievalEmbeddingError,
            )
        except EmbeddingError as exc:
            raise RetrievalEmbeddingError("query embedding failed", cause=exc) from exc
        finally:
            state["embedding_ms"] = self._ms(began)
        state["embedding_config_id"] = query.embedding_config_id
        state["retry_count"] = query.retry_count

        # 3. Identity compatibility, before any search.
        if query.embedding_config_id != snapshot.embedding_config_id:
            raise IncompatibleEmbeddingSpace(
                "query embedding space does not match the active generation"
            )

        # 4. Search the pinned generation only (no second alias resolution).
        began = self._clock()
        try:
            search = await self._stage(
                asyncio.to_thread(
                    self._store.search,
                    SearchPointsRequest(
                        generation_id=snapshot.generation_id,
                        vector=query.vector,
                        limit=request.limit,
                        filters=request.filters,
                    ),
                ),
                self._limits.search_timeout,
                deadline,
                RetrievalVectorSearchError,
            )
        except VectorStoreError as exc:
            raise RetrievalVectorSearchError("vector search failed", cause=exc) from exc
        finally:
            state["search_ms"] = (state.get("search_ms") or 0.0) + self._ms(began)

        # 5. Validate candidates against the snapshot; all or nothing.
        return self._build_result(snapshot, search)

    async def _stage(
        self,
        awaitable: Awaitable[T],
        stage_limit: float,
        deadline: float,
        stage_error: type[RetrievalError],
    ) -> T:
        remaining = deadline - self._clock()
        if remaining <= 0:
            if asyncio.iscoroutine(awaitable):
                awaitable.close()
            raise RetrievalDeadlineExceeded("retrieval deadline exceeded")
        timeout = min(stage_limit, remaining)
        try:
            return await asyncio.wait_for(awaitable, timeout=timeout)
        except TimeoutError as exc:
            if timeout >= remaining:
                raise RetrievalDeadlineExceeded("retrieval deadline exceeded") from exc
            raise stage_error("retrieval stage timed out", cause=exc) from exc

    @staticmethod
    def _build_result(
        snapshot: GenerationInfo, search: SearchPointsResult
    ) -> RetrievalResult:
        if search.generation_id != snapshot.generation_id:
            raise RetrievalResponseContractError("search generation mismatch")
        try:
            candidates = tuple(
                RetrievalCandidate(
                    chunk_id=c.payload["chunk_id"],
                    document_id=c.payload["document_id"],
                    source_path=c.payload["source_path"],
                    title=c.payload["title"],
                    format=c.payload["format"],
                    content=c.payload["content"],
                    start_offset=c.payload["start_offset"],
                    end_offset=c.payload["end_offset"],
                    chunk_index=c.payload["chunk_index"],
                    chunking_config_id=c.payload["chunking_config_id"],
                    embedding_config_id=c.payload["embedding_config_id"],
                    generation_id=c.payload["generation_id"],
                    score=c.score,
                )
                for c in search.candidates
            )
            return RetrievalResult(snapshot.generation_id, candidates)
        except RetrievalResponseContractError:
            raise
        except (KeyError, TypeError, ValueError) as exc:
            raise RetrievalResponseContractError(
                "search candidate violates the response contract", cause=exc
            ) from exc

    def _ms(self, since: float) -> float:
        return round((self._clock() - since) * 1000.0, 3)

    @staticmethod
    def _filter_names(request: object) -> tuple[str, ...]:
        filters = getattr(request, "filters", None)
        return tuple(sorted(filters)) if filters else ()

    def _emit_failure(
        self,
        error_code: str,
        started: float,
        correlation_id: str | None,
        request: object,
        state: dict[str, Any],
    ) -> None:
        self._sink(
            RetrievalEvent(
                outcome="failure",
                correlation_id=correlation_id,
                embedding_config_id=state.get("embedding_config_id"),
                requested_limit=getattr(request, "limit", None),
                filter_field_names=self._filter_names(request),
                embedding_duration_ms=state.get("embedding_ms"),
                vector_search_duration_ms=state.get("search_ms"),
                total_duration_ms=self._ms(started),
                retry_count=state.get("retry_count"),
                error_code=error_code,
            )
        )
