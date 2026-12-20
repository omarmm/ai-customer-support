from pathlib import Path
from types import SimpleNamespace

import pytest

from app.core.config import get_settings
from app.rag.chunking.composition import build_chunking_service
from app.rag.embeddings.contracts import ChunkEmbedding, EmbeddingConfig, EmbeddingResult
from app.rag.indexing import IndexingError, build_index, generation_id_for
from app.rag.ingestion.service import KnowledgeIngestionService
from app.rag.vector_storage.contracts import VECTOR_DIMENSION
from app.rag.vector_storage.exceptions import VectorGenerationNotFound

ROOT = Path(__file__).resolve().parents[2]


class FakeEmbedding:
    async def embed_chunks(self, chunks):
        config = EmbeddingConfig()
        return EmbeddingResult(config=config, embeddings=tuple(
            ChunkEmbedding(
                chunk_id=c.chunk_id, document_id=c.document_id, source_path=c.source_path,
                chunk_index=c.chunk_index, start_offset=c.start_offset, end_offset=c.end_offset,
                chunking_config_id=c.chunking_config_id, embedding_config_id=config.config_id,
                vector=tuple([0.1] * config.dimension),
            ) for c in chunks))


class FakeStore:
    def __init__(self, existing=None, active=None):
        self.generations = {existing: False} if existing else {}
        self.active = active
        self.points = []
        self.calls = []

    def get_generation_info(self, request):
        gid = request.generation_id
        if gid not in self.generations:
            raise VectorGenerationNotFound("missing")
        return SimpleNamespace(is_active=self.active == gid)

    def create_generation(self, request):
        self.calls.append("create")
        self.generations[request.generation_id] = False

    def upsert_points(self, request):
        self.calls.append("upsert")
        self.points.extend(request.points)
        return SimpleNamespace(succeeded=True)

    def verify_generation(self, request):
        self.calls.append("verify")
        self.expected = request.expected_point_count

    def activate_generation(self, request):
        self.calls.append("activate")
        previous, self.active = self.active, request.generation_id
        return SimpleNamespace(previous_generation_id=previous)


def services(knowledge_dir):
    settings = get_settings()
    ingestion = KnowledgeIngestionService.from_settings(
        SimpleNamespace(knowledge_dir=str(knowledge_dir), knowledge_max_document_bytes=1048576,
                        knowledge_max_documents_per_run=100))
    return ingestion, build_chunking_service(settings)


def test_vector_dimension_matches_embedding_config():
    assert EmbeddingConfig().dimension == VECTOR_DIMENSION


@pytest.mark.asyncio
async def test_builds_verifies_then_activates_new_generation():
    ingestion, chunking = services(ROOT / "knowledge")
    store = FakeStore(active="f" * 64)

    report = await build_index(ingestion, chunking, FakeEmbedding(), store)

    assert report.built and report.activated and report.previous_generation_id == "f" * 64
    assert report.documents == 4 and report.chunks == len(store.points) == store.expected
    assert store.calls[0] == "create" and store.calls[-2:] == ["verify", "activate"]
    assert {p.payload["source_path"] for p in store.points} >= {"refund-policy.md"}
    assert report.generation_id == generation_id_for(
        report.embedding_config_id, [p.chunk_id for p in store.points])


@pytest.mark.asyncio
async def test_rerun_with_active_generation_changes_nothing():
    ingestion, chunking = services(ROOT / "knowledge")
    first = FakeStore()
    report = await build_index(ingestion, chunking, FakeEmbedding(), first)
    again = FakeStore(existing=report.generation_id, active=report.generation_id)

    second = await build_index(ingestion, chunking, FakeEmbedding(), again)

    assert second.generation_id == report.generation_id
    assert not second.built and not second.activated
    assert again.calls == ["verify"]


@pytest.mark.asyncio
async def test_existing_inactive_generation_is_verified_and_activated_not_rebuilt():
    ingestion, chunking = services(ROOT / "knowledge")
    report = await build_index(ingestion, chunking, FakeEmbedding(), FakeStore())
    store = FakeStore(existing=report.generation_id)

    again = await build_index(ingestion, chunking, FakeEmbedding(), store)

    assert not again.built and again.activated
    assert store.calls == ["verify", "activate"]


@pytest.mark.asyncio
async def test_empty_corpus_is_refused(tmp_path):
    ingestion, chunking = services(tmp_path)
    store = FakeStore()

    with pytest.raises(IndexingError):
        await build_index(ingestion, chunking, FakeEmbedding(), store)

    assert store.calls == []


@pytest.mark.asyncio
async def test_missing_embeddings_refuse_before_touching_the_store():
    ingestion, chunking = services(ROOT / "knowledge")

    class Partial:
        async def embed_chunks(self, chunks):
            full = await FakeEmbedding().embed_chunks(chunks)
            return EmbeddingResult(config=full.config, embeddings=full.embeddings[:-1])

    store = FakeStore()
    with pytest.raises(IndexingError, match="no embedding"):
        await build_index(ingestion, chunking, Partial(), store)

    assert store.calls == []


def test_generation_identity_is_order_independent_and_content_sensitive():
    assert generation_id_for("e", ["a", "b"]) == generation_id_for("e", ["b", "a"])
    assert generation_id_for("e", ["a"]) != generation_id_for("e", ["a", "b"])
    assert generation_id_for("e", ["a"]) != generation_id_for("f", ["a"])


@pytest.mark.asyncio
async def test_progress_reports_every_stage_in_order():
    ingestion, chunking = services(ROOT / "knowledge")
    events = []

    await build_index(ingestion, chunking, FakeEmbedding(), FakeStore(),
                      progress=lambda stage, state, done, total: events.append((stage, state)))

    done = [stage for stage, state in events if state == "done"]
    assert done == ["ingest", "chunk", "embed", "build", "verify", "activate"]
    assert events[0] == ("ingest", "running")
