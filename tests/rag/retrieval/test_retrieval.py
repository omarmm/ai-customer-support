import asyncio
import time
from types import SimpleNamespace

import pytest

from app.rag.embeddings.exceptions import EmbeddingTimeoutError
from app.rag.retrieval.contracts import (
    RetrievalCandidate,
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
    RetrievalResponseContractError,
    RetrievalVectorSearchError,
)
from app.rag.retrieval.service import RetrievalLimits, RetrievalService
from app.rag.vector_storage.contracts import (
    VECTOR_DIMENSION,
    GenerationInfo,
    SearchCandidate,
    SearchPointsRequest,
    SearchPointsResult,
)
from app.rag.vector_storage.exceptions import (
    VectorGenerationBuildFailed,
    VectorGenerationNotFound,
    VectorStoreUnavailable,
)

GEN = "a" * 64
OTHER_GEN = "b" * 64
EMB = "c" * 64


def info(generation_id=GEN, embedding=EMB, points=3):
    return GenerationInfo(
        generation_id=generation_id,
        embedding_config_id=embedding,
        collection_name=f"knowledge_vectors_g_{generation_id}",
        point_count=points,
        vector_size=VECTOR_DIMENSION,
        distance="Cosine",
        is_active=True,
    )


def candidate(chunk_id="c1", generation_id=GEN, score=0.9):
    return SearchCandidate(
        payload={
            "chunk_id": chunk_id,
            "document_id": "d" * 64,
            "source_path": "a.md",
            "title": "A",
            "format": "markdown",
            "content": "secret chunk text",
            "start_offset": 0,
            "end_offset": 4,
            "chunk_index": 0,
            "chunking_config_id": "e" * 64,
            "embedding_config_id": EMB,
            "generation_id": generation_id,
        },
        score=score,
    )


class FakeEmbedder:
    def __init__(self, embedding=EMB, error=None, delay=0.0):
        self.embedding = embedding
        self.error = error
        self.delay = delay
        self.calls = []

    async def embed_query(self, query):
        self.calls.append(query)
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error:
            raise self.error
        return SimpleNamespace(
            embedding_config_id=self.embedding,
            vector=tuple([0.1] * VECTOR_DIMENSION),
            retry_count=1,
        )


class FakeStore:
    def __init__(self, snapshot=None, candidates=(), active_error=None,
                 search_error=None, search_delay=0.0, result_generation=None,
                 on_snapshot=None):
        self.snapshot = snapshot or info()
        self.candidates = tuple(candidates)
        self.active_error = active_error
        self.search_error = search_error
        self.search_delay = search_delay
        self.result_generation = result_generation
        self.on_snapshot = on_snapshot
        self.active_calls = 0
        self.search_requests = []

    def get_active_generation_info(self):
        self.active_calls += 1
        if self.active_error:
            raise self.active_error
        snapshot = self.snapshot
        if self.on_snapshot:
            self.on_snapshot(self)
        return snapshot

    def search(self, request: SearchPointsRequest):
        self.search_requests.append(request)
        if self.search_delay:
            time.sleep(self.search_delay)
        if self.search_error:
            raise self.search_error
        return SearchPointsResult(
            self.result_generation or request.generation_id, self.candidates
        )


def make(embedder=None, store=None, limits=None, events=None):
    return RetrievalService(
        embedder or FakeEmbedder(),
        store or FakeStore(candidates=[candidate()]),
        limits or RetrievalLimits(),
        event_sink=(events.append if events is not None else (lambda e: None)),
    )


@pytest.mark.asyncio
async def test_success_returns_pinned_envelope_and_emits_metadata_only_event():
    events = []
    store = FakeStore(candidates=[candidate("c1"), candidate("c2", score=0.5)])
    service = make(store=store, events=events)

    result = await service.retrieve(
        RetrievalRequest("where is my refund?", limit=2, filters={"format": ["markdown"]}),
        correlation_id="req-1",
    )

    assert isinstance(result, RetrievalResult)
    assert result.active_generation_id == GEN
    assert [c.chunk_id for c in result.results] == ["c1", "c2"]
    assert isinstance(result.results[0], RetrievalCandidate)
    sent = store.search_requests[0]
    assert sent.generation_id == GEN and sent.limit == 2
    assert dict(sent.filters) == {"format": ("markdown",)}
    event = events[0]
    assert event.outcome == "success" and event.result_count == 2
    assert event.filter_field_names == ("format",)
    assert event.correlation_id == "req-1" and event.retry_count == 1
    assert event.active_generation_id == GEN and event.error_code is None
    dump = repr(event)
    assert "refund" not in dump and "secret chunk text" not in dump
    assert "markdown" not in dump.replace("filter_field_names", "")


@pytest.mark.asyncio
async def test_zero_point_generation_returns_valid_empty_result():
    events = []
    service = make(store=FakeStore(snapshot=info(points=0)), events=events)

    result = await service.retrieve(RetrievalRequest("hello"))

    assert result.results == () and result.active_generation_id == GEN
    assert events[0].outcome == "success" and events[0].result_count == 0


@pytest.mark.asyncio
async def test_alias_change_after_snapshot_searches_only_pinned_generation():
    def flip(store):
        store.snapshot = info(generation_id=OTHER_GEN)

    store = FakeStore(candidates=[candidate()], on_snapshot=flip)
    await make(store=store).retrieve(RetrievalRequest("q"))

    assert store.active_calls == 1
    assert store.search_requests[0].generation_id == GEN


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", ["", "   ", None, 5])
async def test_invalid_query_makes_no_upstream_calls(bad):
    with pytest.raises(InvalidRetrievalRequest):
        RetrievalRequest(bad)


@pytest.mark.asyncio
async def test_overlong_query_rejected_before_upstream_calls():
    embedder, store, events = FakeEmbedder(), FakeStore(), []
    service = make(embedder, store, RetrievalLimits(max_query_length=5), events)

    with pytest.raises(InvalidRetrievalRequest):
        await service.retrieve(RetrievalRequest("123456"))
    with pytest.raises(InvalidRetrievalRequest):
        await service.retrieve("not a request")

    assert embedder.calls == [] and store.active_calls == 0
    assert events[0].outcome == "failure"
    assert events[0].error_code == "INVALID_RETRIEVAL_REQUEST"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"limit": 0}, {"limit": 21}, {"limit": True}, {"limit": "5"},
        {"filters": {}}, {"filters": {"nope": ["x"]}}, {"filters": {"format": []}},
        {"filters": {"format": [""]}}, {"filters": {"format": "markdown"}},
        {"filters": {"format": [str(i) for i in range(21)]}},
        {"filters": {"chunk_index": ["1"]}},
    ],
)
def test_request_validation(kwargs):
    with pytest.raises(InvalidRetrievalRequest):
        RetrievalRequest("q", **kwargs)


def test_query_is_preserved_exactly():
    assert RetrievalRequest("  keep  me  ").query == "  keep  me  "


@pytest.mark.asyncio
async def test_missing_active_generation_is_error_not_empty_result():
    store = FakeStore(active_error=VectorGenerationNotFound("none"))
    embedder = FakeEmbedder()

    with pytest.raises(ActiveGenerationNotFound):
        await make(embedder, store).retrieve(RetrievalRequest("q"))

    assert embedder.calls == []


@pytest.mark.asyncio
async def test_invalid_generation_identity_maps_to_search_error_with_cause():
    cause = VectorGenerationBuildFailed("bad metadata")
    store = FakeStore(active_error=cause)

    with pytest.raises(RetrievalVectorSearchError) as caught:
        await make(store=store).retrieve(RetrievalRequest("q"))

    assert caught.value.__cause__ is cause


@pytest.mark.asyncio
async def test_incompatible_identity_fails_before_search():
    store = FakeStore(candidates=[candidate()])
    embedder = FakeEmbedder(embedding="f" * 64)

    with pytest.raises(IncompatibleEmbeddingSpace):
        await make(embedder, store).retrieve(RetrievalRequest("q"))

    assert store.search_requests == []


@pytest.mark.asyncio
async def test_embedding_failure_preserves_cause_and_skips_search():
    cause = EmbeddingTimeoutError("slow")
    store = FakeStore()

    with pytest.raises(RetrievalEmbeddingError) as caught:
        await make(FakeEmbedder(error=cause), store).retrieve(RetrievalRequest("q"))

    assert caught.value.__cause__ is cause
    assert store.search_requests == []


@pytest.mark.asyncio
async def test_search_failure_preserves_cause_without_retry():
    cause = VectorStoreUnavailable("down")
    store = FakeStore(search_error=cause)

    with pytest.raises(RetrievalVectorSearchError) as caught:
        await make(store=store).retrieve(RetrievalRequest("q"))

    assert caught.value.__cause__ is cause
    assert len(store.search_requests) == 1


@pytest.mark.asyncio
async def test_candidate_generation_mismatch_returns_no_partial_result():
    store = FakeStore(candidates=[candidate("ok"), candidate("bad", generation_id=OTHER_GEN)])

    with pytest.raises(RetrievalResponseContractError):
        await make(store=store).retrieve(RetrievalRequest("q"))


@pytest.mark.asyncio
async def test_search_result_generation_mismatch_is_contract_error():
    store = FakeStore(candidates=[candidate()], result_generation=OTHER_GEN)

    with pytest.raises(RetrievalResponseContractError):
        await make(store=store).retrieve(RetrievalRequest("q"))


@pytest.mark.asyncio
async def test_unexpected_defects_are_not_wrapped_but_are_reported():
    events = []
    store = FakeStore(search_error=RuntimeError("bug"))

    with pytest.raises(RuntimeError):
        await make(store=store, events=events).retrieve(RetrievalRequest("q"))

    assert events[0].error_code == "RETRIEVAL_INTERNAL_ERROR"


@pytest.mark.asyncio
async def test_slow_embedding_hits_overall_deadline():
    limits = RetrievalLimits(overall_deadline=0.05, embedding_timeout=5.0)
    store = FakeStore(candidates=[candidate()])

    with pytest.raises(RetrievalDeadlineExceeded):
        await make(FakeEmbedder(delay=1.0), store, limits).retrieve(RetrievalRequest("q"))

    assert store.search_requests == []


@pytest.mark.asyncio
async def test_stage_timeout_before_deadline_maps_to_stage_error():
    limits = RetrievalLimits(overall_deadline=5.0, embedding_timeout=0.05)

    with pytest.raises(RetrievalEmbeddingError) as caught:
        await make(FakeEmbedder(delay=1.0), limits=limits).retrieve(RetrievalRequest("q"))

    assert isinstance(caught.value.__cause__, TimeoutError)


@pytest.mark.asyncio
async def test_no_stage_starts_after_deadline_expires():
    now = [0.0]
    store, embedder = FakeStore(candidates=[candidate()]), FakeEmbedder()
    original = store.get_active_generation_info

    def slow_snapshot():
        now[0] += 11.0
        return original()

    store.get_active_generation_info = slow_snapshot
    service = RetrievalService(
        embedder, store, RetrievalLimits(), clock=lambda: now[0],
        event_sink=lambda e: None,
    )

    with pytest.raises(RetrievalDeadlineExceeded):
        await service.retrieve(RetrievalRequest("q"))

    assert embedder.calls == [] and store.search_requests == []


@pytest.mark.asyncio
async def test_full_queue_rejects_immediately_and_queued_expiry_is_deadline():
    limits = RetrievalLimits(
        max_concurrency=1, queue_capacity=1, overall_deadline=0.2, embedding_timeout=5.0
    )
    service = make(FakeEmbedder(delay=0.1), limits=limits)

    first = asyncio.create_task(service.retrieve(RetrievalRequest("a")))
    await asyncio.sleep(0.01)
    queued = asyncio.create_task(service.retrieve(RetrievalRequest("b")))
    await asyncio.sleep(0.01)

    with pytest.raises(RetrievalCapacityExceeded):
        await service.retrieve(RetrievalRequest("c"))

    assert (await first).results
    assert (await queued).results


@pytest.mark.asyncio
async def test_queued_request_expiring_maps_to_deadline_not_capacity():
    limits = RetrievalLimits(
        max_concurrency=1, queue_capacity=1, overall_deadline=0.05, embedding_timeout=5.0
    )
    service = make(FakeEmbedder(delay=0.5), limits=limits)

    first = asyncio.create_task(service.retrieve(RetrievalRequest("a")))
    await asyncio.sleep(0.005)

    with pytest.raises(RetrievalDeadlineExceeded):
        await service.retrieve(RetrievalRequest("b"))
    with pytest.raises(RetrievalDeadlineExceeded):
        await first


@pytest.mark.asyncio
async def test_cancelled_waiter_leaves_queue_and_slot_is_reusable():
    limits = RetrievalLimits(max_concurrency=1, queue_capacity=1, embedding_timeout=5.0)
    service = make(FakeEmbedder(delay=0.1), limits=limits)

    first = asyncio.create_task(service.retrieve(RetrievalRequest("a")))
    await asyncio.sleep(0.01)
    waiter = asyncio.create_task(service.retrieve(RetrievalRequest("b")))
    await asyncio.sleep(0.01)
    waiter.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiter
    await first

    assert service._waiting == 0
    assert (await service.retrieve(RetrievalRequest("c"))).results


@pytest.mark.asyncio
async def test_cancellation_propagates_and_releases_slot():
    service = make(FakeEmbedder(delay=5.0), limits=RetrievalLimits(max_concurrency=1))
    task = asyncio.create_task(service.retrieve(RetrievalRequest("a")))
    await asyncio.sleep(0.02)
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task

    assert not service._slots.locked()


def test_limits_validation():
    for kwargs in ({"max_concurrency": 0}, {"queue_capacity": -1}, {"overall_deadline": 0}):
        with pytest.raises(ValueError):
            RetrievalLimits(**kwargs)
