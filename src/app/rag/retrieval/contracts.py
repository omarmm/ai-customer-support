"""Immutable application-owned Retrieval contracts (R-3, R-5, R-6, R-13, R-15)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, Sequence

from app.rag.retrieval.exceptions import (
    InvalidRetrievalRequest,
    RetrievalResponseContractError,
)

DEFAULT_LIMIT = 5
MIN_LIMIT = 1
MAX_LIMIT = 20
MAX_FILTER_FIELDS = 5
MAX_FILTER_VALUES = 20
ALLOWED_FILTER_FIELDS = frozenset(
    {
        "document_id",
        "source_path",
        "format",
        "chunking_config_id",
        "embedding_config_id",
    }
)


@dataclass(frozen=True)
class RetrievalRequest:
    """One customer-support query. Whitespace-only queries are rejected, but the
    original query text is never trimmed or rewritten."""

    query: str
    limit: int = DEFAULT_LIMIT
    filters: Mapping[str, Sequence[str]] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.query, str) or not self.query.strip():
            raise InvalidRetrievalRequest("query must be a non-empty string")

        if (
            isinstance(self.limit, bool)
            or not isinstance(self.limit, int)
            or not MIN_LIMIT <= self.limit <= MAX_LIMIT
        ):
            raise InvalidRetrievalRequest(
                f"limit must be an integer from {MIN_LIMIT} to {MAX_LIMIT}"
            )

        if self.filters is None:
            return
        if not isinstance(self.filters, Mapping) or not self.filters:
            raise InvalidRetrievalRequest("filters must be a non-empty mapping")
        if len(self.filters) > MAX_FILTER_FIELDS:
            raise InvalidRetrievalRequest("too many filter fields")

        normalized: dict[str, tuple[str, ...]] = {}
        for field, values in self.filters.items():
            if field not in ALLOWED_FILTER_FIELDS:
                raise InvalidRetrievalRequest("unsupported filter field")
            if isinstance(values, (str, bytes)) or not isinstance(
                values, (list, tuple)
            ):
                raise InvalidRetrievalRequest("filter values must be a list of strings")
            if not values or len(values) > MAX_FILTER_VALUES:
                raise InvalidRetrievalRequest("filter value count is out of range")
            for value in values:
                if not isinstance(value, str) or not value:
                    raise InvalidRetrievalRequest(
                        "filter values must be non-empty strings"
                    )
            normalized[field] = tuple(dict.fromkeys(values))
        object.__setattr__(self, "filters", MappingProxyType(normalized))


@dataclass(frozen=True)
class RetrievalCandidate:
    chunk_id: str
    document_id: str
    source_path: str
    title: str
    format: str
    content: str
    start_offset: int
    end_offset: int
    chunk_index: int
    chunking_config_id: str
    embedding_config_id: str
    generation_id: str
    score: float

    def __post_init__(self) -> None:
        if isinstance(self.score, bool) or not isinstance(self.score, (int, float)):
            raise RetrievalResponseContractError("candidate score is invalid")
        if not math.isfinite(self.score):
            raise RetrievalResponseContractError("candidate score is not finite")
        object.__setattr__(self, "score", float(self.score))


@dataclass(frozen=True)
class RetrievalResult:
    """Complete success envelope (R-15). ``results`` may legitimately be empty."""

    active_generation_id: str
    results: tuple[RetrievalCandidate, ...]

    def __post_init__(self) -> None:
        results = tuple(self.results)
        for candidate in results:
            if candidate.generation_id != self.active_generation_id:
                raise RetrievalResponseContractError(
                    "candidate generation does not match the active generation"
                )
        object.__setattr__(self, "results", results)


@dataclass(frozen=True)
class RetrievalEvent:
    """Metadata-only completion event (R-17). Never holds query, content,
    vectors, filter values, or exception text."""

    outcome: str
    correlation_id: str | None = None
    active_generation_id: str | None = None
    embedding_config_id: str | None = None
    requested_limit: int | None = None
    result_count: int | None = None
    filter_field_names: tuple[str, ...] = ()
    embedding_duration_ms: float | None = None
    vector_search_duration_ms: float | None = None
    total_duration_ms: float | None = None
    retry_count: int | None = None
    error_code: str | None = None
