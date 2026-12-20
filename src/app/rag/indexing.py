"""Build and activate a knowledge index generation (VS-GI-001 sections 5.1, 6).

Flow: ingest -> chunk -> embed -> derive generation identity -> build a NEW
generation collection -> verify point count -> activate via alias. An already
existing generation with the same identity is verified and reused, never
mutated. Activation is skipped (reported) when the generation is already active.

    python -m app.rag.indexing            (needs Ollama embeddings + Qdrant)
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from collections.abc import Callable
from dataclasses import dataclass

from app.rag.vector_storage.contracts import (
    MAX_UPSERT_BATCH_SIZE,
    ActivateGenerationRequest,
    CreateGenerationRequest,
    GetGenerationInfoRequest,
    UpsertPointInput,
    UpsertPointsRequest,
    VerifyGenerationRequest,
)
from app.rag.vector_storage.exceptions import VectorGenerationNotFound
from app.rag.vector_storage.identity import canonical_sha256


class IndexingError(Exception):
    """Raised when the index cannot be built; nothing is activated."""


@dataclass(frozen=True)
class IndexingReport:
    generation_id: str
    embedding_config_id: str
    documents: int
    chunks: int
    built: bool
    activated: bool
    previous_generation_id: str | None


def corpus_digest(chunk_ids) -> str:
    return canonical_sha256({"corpus_version": "v1", "chunk_ids": sorted(chunk_ids)})


def storage_config_id() -> str:
    return canonical_sha256({
        "identity_version": "v1",
        "storage_schema_version": "v1",
        "payload_schema_version": "v1",
        "point_id_algorithm": "uuid5-v1",
        "distance_metric": "Cosine",
        "payload_index_schema_version": "v1",
        "collection_layout": "one-collection-per-generation",
    })


def generation_id_for(embedding_config_id: str, chunk_ids) -> str:
    return canonical_sha256({
        "identity_version": "v1",
        "embedding_config_id": embedding_config_id,
        "storage_config_id": storage_config_id(),
        "corpus_digest": corpus_digest(chunk_ids),
    })


ProgressCallback = Callable[[str, str, int, int], None]
"""``progress(stage, state, done, total)``; state is running, done or failed."""

STAGES = ("ingest", "chunk", "embed", "build", "verify", "activate")


async def build_index(
    ingestion, chunking, embedding, store, progress: ProgressCallback | None = None
) -> IndexingReport:
    def report(stage: str, state: str, done: int = 0, total: int = 0) -> None:
        if progress is not None:
            progress(stage, state, done, total)

    report("ingest", "running")
    ingested = ingestion.ingest()
    if ingested.failed_count:
        raise IndexingError(
            f"{ingested.failed_count} document(s) failed ingestion; refusing to index a partial corpus"
        )
    if not ingested.documents:
        raise IndexingError("no knowledge documents found; nothing to index")

    n_docs = len(ingested.documents)
    report("ingest", "done", n_docs, n_docs)

    report("chunk", "running")
    chunked = chunking.chunk(ingested.documents)
    chunks = [chunk for document in chunked.documents for chunk in document.chunks]
    if not chunks:
        raise IndexingError("documents produced no chunks; nothing to index")
    report("chunk", "done", len(chunks), len(chunks))

    report("embed", "running", 0, len(chunks))
    embedded = await embedding.embed_chunks(chunks)
    vectors = {item.chunk_id: item.vector for item in embedded.embeddings}
    missing = [c.chunk_id for c in chunks if c.chunk_id not in vectors]
    if missing:
        raise IndexingError(f"{len(missing)} chunk(s) have no embedding; refusing to index")
    report("embed", "done", len(chunks), len(chunks))

    embedding_config_id = embedded.config.config_id
    generation_id = generation_id_for(embedding_config_id, [c.chunk_id for c in chunks])

    try:
        existing = store.get_generation_info(GetGenerationInfoRequest(generation_id))
    except VectorGenerationNotFound:
        existing = None

    built = False
    report("build", "running", 0, len(chunks))
    if existing is None:
        store.create_generation(CreateGenerationRequest(
            generation_id=generation_id,
            embedding_config_id=embedding_config_id,
            vector_size=embedded.config.dimension,
        ))
        points = [
            UpsertPointInput(
                chunk_id=chunk.chunk_id,
                vector=vectors[chunk.chunk_id],
                payload={
                    "chunk_id": chunk.chunk_id,
                    "document_id": chunk.document_id,
                    "source_path": chunk.source_path,
                    "title": chunk.title,
                    "format": chunk.format,
                    "content": chunk.content,
                    "start_offset": chunk.start_offset,
                    "end_offset": chunk.end_offset,
                    "chunk_index": chunk.chunk_index,
                    "chunking_config_id": chunk.chunking_config_id,
                    "embedding_config_id": embedding_config_id,
                },
            )
            for chunk in chunks
        ]
        for start in range(0, len(points), MAX_UPSERT_BATCH_SIZE):
            result = store.upsert_points(UpsertPointsRequest(
                generation_id, tuple(points[start:start + MAX_UPSERT_BATCH_SIZE])))
            if not result.succeeded:
                raise IndexingError("upsert did not complete; generation not activated")
            report("build", "running", min(start + MAX_UPSERT_BATCH_SIZE, len(points)), len(points))
        built = True
    report("build", "done", len(chunks), len(chunks))

    report("verify", "running")
    store.verify_generation(VerifyGenerationRequest(
        generation_id=generation_id,
        embedding_config_id=embedding_config_id,
        expected_point_count=len(chunks),
    ))

    report("verify", "done", len(chunks), len(chunks))

    info = store.get_generation_info(GetGenerationInfoRequest(generation_id))
    report("activate", "running")
    if info.is_active:
        report("activate", "done")
        return IndexingReport(generation_id, embedding_config_id, len(ingested.documents),
                              len(chunks), built, False, None)
    activation = store.activate_generation(ActivateGenerationRequest(generation_id))
    report("activate", "done")
    return IndexingReport(generation_id, embedding_config_id, len(ingested.documents),
                          len(chunks), built, True, activation.previous_generation_id)


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="Build and activate the knowledge index.").parse_args(argv)
    from app.core.config import get_settings
    from app.rag.chunking.composition import build_chunking_service
    from app.rag.embeddings.composition import build_embedding_service
    from app.rag.ingestion.service import KnowledgeIngestionService
    from app.rag.vector_storage.composition import build_vector_store

    settings = get_settings()
    try:
        report = asyncio.run(build_index(
            KnowledgeIngestionService.from_settings(settings),
            build_chunking_service(settings),
            build_embedding_service(settings),
            build_vector_store(settings),
        ))
    except IndexingError as exc:
        print(f"Indexing failed: {exc}", file=sys.stderr)
        return 1
    print(f"generation={report.generation_id}\ndocuments={report.documents} chunks={report.chunks}\n"
          f"built={report.built} activated={report.activated} previous={report.previous_generation_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
