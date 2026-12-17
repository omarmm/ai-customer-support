"""Retrieval-owned error taxonomy (R-16).

Upstream normalized errors are chained as ``__cause__``; infrastructure
exception types never appear here and messages never carry raw upstream text.
"""

from __future__ import annotations


class RetrievalError(Exception):
    code = "RETRIEVAL_ERROR"
    retryable = False

    def __init__(self, message: str | None = None, *, cause: Exception | None = None):
        if cause is not None:
            self.__cause__ = cause
        super().__init__(message or self.code)


class InvalidRetrievalRequest(RetrievalError, ValueError):
    code = "INVALID_RETRIEVAL_REQUEST"


class ActiveGenerationNotFound(RetrievalError):
    code = "ACTIVE_GENERATION_NOT_FOUND"


class IncompatibleEmbeddingSpace(RetrievalError):
    code = "INCOMPATIBLE_EMBEDDING_SPACE"


class RetrievalEmbeddingError(RetrievalError):
    code = "RETRIEVAL_EMBEDDING_ERROR"


class RetrievalVectorSearchError(RetrievalError):
    code = "RETRIEVAL_VECTOR_SEARCH_ERROR"


class RetrievalResponseContractError(RetrievalError):
    code = "RETRIEVAL_RESPONSE_CONTRACT_ERROR"


class RetrievalDeadlineExceeded(RetrievalError):
    code = "RETRIEVAL_DEADLINE_EXCEEDED"
    retryable = True


class RetrievalCapacityExceeded(RetrievalError):
    code = "RETRIEVAL_CAPACITY_EXCEEDED"
    retryable = True
