from types import SimpleNamespace

import httpx
import pytest
from qdrant_client.http import models

from app.rag.vector_storage.contracts import (
    VECTOR_DIMENSION,
    SearchCandidate,
    SearchPointsRequest,
)
from app.rag.vector_storage.exceptions import (
    VectorGenerationNotFound,
    VectorStoreInvalidData,
    VectorStoreUnavailable,
)
from app.rag.vector_storage.qdrant_adapter import QdrantClientAdapter
from tests.rag.vector_storage.test_generation_management import (
    COLLECTION,
    GENERATION_ID,
    make_adapter,
    missing_collection,
)

VECTOR = tuple([0.1] * VECTOR_DIMENSION)


def payload(chunk_id="c1", generation_id=GENERATION_ID, **overrides):
    value = {
        "chunk_id": chunk_id,
        "document_id": "d" * 64,
        "source_path": "a.md",
        "title": "A",
        "format": "markdown",
        "content": "text",
        "start_offset": 0,
        "end_offset": 4,
        "chunk_index": 0,
        "chunking_config_id": "e" * 64,
        "embedding_config_id": "c" * 64,
        "generation_id": generation_id,
    }
    value.update(overrides)
    return value


class SearchClient:
    def __init__(self, points=None, error=None):
        self.points = [] if points is None else points
        self.error = error
        self.calls = []

    def query_points(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return SimpleNamespace(points=self.points)


def point(score=0.9, **kwargs):
    return SimpleNamespace(payload=payload(**kwargs), score=score)


def search(client, **kwargs):
    adapter = make_adapter(client)
    return adapter.search(SearchPointsRequest(GENERATION_ID, VECTOR, **kwargs))


def test_search_preserves_order_payload_and_score():
    client = SearchClient([point(0.9, chunk_id="a"), point(0.9, chunk_id="b")])

    result = search(client, limit=2)

    assert [c.payload["chunk_id"] for c in result.candidates] == ["a", "b"]
    assert result.candidates[0].score == 0.9
    assert result.generation_id == GENERATION_ID
    call = client.calls[0]
    assert call["collection_name"] == COLLECTION
    assert call["limit"] == 2
    assert call["with_vectors"] is False
    assert call["query_filter"] is None


def test_empty_result_is_success():
    assert search(SearchClient([])).candidates == ()


def test_filters_use_and_across_fields_and_or_within_field():
    client = SearchClient([])

    search(client, filters={"format": ("markdown", "text"), "source_path": ("a.md",)})

    conditions = client.calls[0]["query_filter"].must
    by_key = {c.key: c.match.any for c in conditions}
    assert by_key == {"format": ["markdown", "text"], "source_path": ["a.md"]}
    assert all(isinstance(c.match, models.MatchAny) for c in conditions)


@pytest.mark.parametrize(
    "bad",
    [
        {"unknown": ("x",)},
        {"generation_id": ("x",)},
        {"format": ()},
        {"format": ("",)},
        {"format": "markdown"},
        {"format": tuple(str(i) for i in range(21))},
        {},
        {
            "document_id": ("a",),
            "source_path": ("a",),
            "format": ("a",),
            "chunking_config_id": ("a",),
            "embedding_config_id": ("a",),
            "title": ("a",),
        },
    ],
)
def test_request_rejects_invalid_filters(bad):
    with pytest.raises(ValueError):
        SearchPointsRequest(GENERATION_ID, VECTOR, filters=bad)


@pytest.mark.parametrize("limit", [0, 21, True, "5"])
def test_request_rejects_invalid_limit(limit):
    with pytest.raises(ValueError):
        SearchPointsRequest(GENERATION_ID, VECTOR, limit=limit)


@pytest.mark.parametrize(
    "vector", [(0.1,) * 3, (float("nan"),) * VECTOR_DIMENSION, "x" * VECTOR_DIMENSION]
)
def test_request_rejects_invalid_vector(vector):
    with pytest.raises(ValueError):
        SearchPointsRequest(GENERATION_ID, vector)


def test_duplicate_filter_values_are_deduplicated():
    request = SearchPointsRequest(
        GENERATION_ID, VECTOR, filters={"format": ("a", "a", "b")}
    )

    assert request.filters["format"] == ("a", "b")


def test_missing_generation_maps_to_not_found():
    with pytest.raises(VectorGenerationNotFound):
        search(SearchClient(error=missing_collection()))


def test_sdk_failure_is_normalized_and_no_sdk_type_escapes():
    with pytest.raises(VectorStoreUnavailable):
        search(SearchClient(error=httpx.ConnectError("down")))


@pytest.mark.parametrize(
    "bad",
    [
        SimpleNamespace(payload=None, score=0.5),
        SimpleNamespace(payload={"chunk_id": "x"}, score=0.5),
        point(float("nan")),
        point(None),
        point(0.5, extra="x"),
    ],
)
def test_malformed_candidate_fails_whole_operation(bad):
    client = SearchClient([point(0.9), bad])

    with pytest.raises(VectorStoreInvalidData):
        search(client)


def test_more_points_than_limit_is_invalid():
    with pytest.raises(VectorStoreInvalidData):
        search(SearchClient([point(0.9), point(0.8)]), limit=1)


def test_search_requires_typed_request():
    with pytest.raises(TypeError):
        make_adapter(SearchClient()).search(object())


def test_candidate_is_immutable_and_validated():
    candidate = SearchCandidate(payload(), 1)

    assert candidate.score == 1.0
    with pytest.raises(TypeError):
        candidate.payload["title"] = "x"
    with pytest.raises(Exception):
        candidate.score = 2
    assert isinstance(QdrantClientAdapter, type)
