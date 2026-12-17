"""Opt-in VS281-E identity lifecycle tests against the pinned Qdrant runtime.

RUN_QDRANT_INTEGRATION=1 QDRANT_URL=http://localhost:6333 \
    pytest tests/rag/vector_storage/test_qdrant_identity_integration.py

The tests own only disposable generations and never touch a pre-existing
``knowledge_vectors_active`` alias: they skip when one is already assigned.
"""

from __future__ import annotations

import hashlib
import os
import uuid
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from qdrant_client import QdrantClient
from qdrant_client.http import models

from app.core.config import Settings
from app.rag.vector_storage.composition import build_vector_store
from app.rag.vector_storage.contracts import (
    VECTOR_DIMENSION,
    ActivateGenerationRequest,
    CreateGenerationRequest,
    GetGenerationInfoRequest,
    UpsertPointInput,
    UpsertPointsRequest,
    VerifyGenerationRequest,
)
from app.rag.vector_storage.exceptions import (
    VectorGenerationBuildFailed,
    VectorGenerationNotFound,
)

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_QDRANT_INTEGRATION") != "1",
    reason="requires the project's healthy Qdrant container",
)

ACTIVE_ALIAS = "knowledge_vectors_active"


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


@dataclass
class Env:
    store: object
    client: QdrantClient
    suffix: str
    created: list[str]

    def generation_id(self, label: str) -> str:
        return _digest(f"{self.suffix}:{label}")

    def create(self, label: str, embedding_config_id: str) -> str:
        generation_id = self.generation_id(label)
        info = self.store.create_generation(
            CreateGenerationRequest(
                generation_id=generation_id,
                embedding_config_id=embedding_config_id,
                vector_size=VECTOR_DIMENSION,
            )
        )
        self.created.append(info.collection_name)
        return generation_id

    def upsert_one(self, generation_id: str, embedding_config_id: str) -> None:
        chunk_id = f"{self.suffix}-{generation_id[:8]}"
        text = "A disposable VS281-E chunk."
        result = self.store.upsert_points(
            UpsertPointsRequest(
                generation_id,
                [
                    UpsertPointInput(
                        chunk_id=chunk_id,
                        vector=tuple([0.01] * VECTOR_DIMENSION),
                        payload={
                            "chunk_id": chunk_id,
                            "document_id": f"doc-{self.suffix}",
                            "source_path": "knowledge/vs281-e.md",
                            "title": "VS281-E fixture",
                            "format": "markdown",
                            "content": text,
                            "start_offset": 0,
                            "end_offset": len(text),
                            "chunk_index": 0,
                            "chunking_config_id": _digest("vs281-e-chunking"),
                            "embedding_config_id": embedding_config_id,
                        },
                    )
                ],
            )
        )
        assert result.succeeded is True

    def active_target(self) -> str | None:
        for alias in self.client.get_aliases().aliases:
            if alias.alias_name == ACTIVE_ALIAS:
                return alias.collection_name
        return None


@pytest.fixture
def env() -> Iterator[Env]:
    settings = Settings(
        app_env="test",
        app_name="AI Customer Support Backend",
        database_url="postgresql://test",
        qdrant_url=os.environ["QDRANT_URL"],
        qdrant_api_key=os.getenv("QDRANT_API_KEY"),
        ollama_url="http://localhost:11434",
        llm_provider="ollama",
    )
    client = QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key,
        timeout=10.0,
        check_compatibility=False,
    )
    state = Env(
        store=build_vector_store(settings),
        client=client,
        suffix=uuid.uuid4().hex,
        created=[],
    )
    if state.active_target() is not None:
        client.close()
        pytest.skip("an active alias already exists; refusing to touch it")
    try:
        yield state
    finally:
        try:
            if state.active_target() in state.created:
                client.update_collection_aliases(
                    change_aliases_operations=[
                        models.DeleteAliasOperation(
                            delete_alias=models.DeleteAlias(alias_name=ACTIVE_ALIAS)
                        )
                    ]
                )
            for name in state.created:
                if client.collection_exists(name):
                    client.delete_collection(name)
        finally:
            client.close()


def test_identity_lifecycle_exposes_one_trusted_identity(env: Env) -> None:
    identity = _digest(f"{env.suffix}:embedding")
    generation_id = env.create("main", identity)

    metadata = env.client.get_collection(
        f"knowledge_vectors_g_{generation_id}"
    ).config.metadata
    assert metadata == {
        "generation_id": generation_id,
        "embedding_config_id": identity,
        "metadata_schema_version": "v1",
    }

    env.upsert_one(generation_id, identity)
    verified = env.store.verify_generation(
        VerifyGenerationRequest(generation_id, identity, expected_point_count=1)
    )
    env.store.activate_generation(ActivateGenerationRequest(generation_id))

    info = env.store.get_generation_info(GetGenerationInfoRequest(generation_id))
    active = env.store.get_active_generation_info()

    assert verified.embedding_config_id == identity
    assert info.embedding_config_id == identity
    assert active.embedding_config_id == identity
    assert active.generation_id == generation_id
    assert active.collection_name == f"knowledge_vectors_g_{generation_id}"
    assert active.point_count == 1
    assert active.is_active is True
    assert info.is_active is True


def test_zero_point_generation_is_valid_and_resolvable(env: Env) -> None:
    identity = _digest(f"{env.suffix}:embedding")
    generation_id = env.create("empty", identity)

    verified = env.store.verify_generation(
        VerifyGenerationRequest(generation_id, identity, expected_point_count=0)
    )
    env.store.activate_generation(ActivateGenerationRequest(generation_id))
    active = env.store.get_active_generation_info()

    assert verified.actual_point_count == 0
    assert active.generation_id == generation_id
    assert active.point_count == 0
    assert active.embedding_config_id == identity


def test_mismatched_identity_fails_closed_and_keeps_alias(env: Env) -> None:
    stored = _digest(f"{env.suffix}:stored")
    other = _digest(f"{env.suffix}:other")
    good = env.create("good", stored)
    bad = env.create("bad", stored)
    env.store.verify_generation(VerifyGenerationRequest(good, stored, 0))
    env.store.activate_generation(ActivateGenerationRequest(good))
    before = env.active_target()

    with pytest.raises(VectorGenerationBuildFailed) as caught:
        env.store.verify_generation(VerifyGenerationRequest(bad, other, 0))

    assert caught.value.code == "VECTOR_GENERATION_BUILD_FAILED"
    assert env.active_target() == before
    assert env.store.get_active_generation_info().generation_id == good


def test_legacy_collection_without_metadata_fails_closed_unmodified(
    env: Env,
) -> None:
    identity = _digest(f"{env.suffix}:embedding")
    generation_id = env.generation_id("legacy")
    name = f"knowledge_vectors_g_{generation_id}"
    env.client.create_collection(
        collection_name=name,
        vectors_config=models.VectorParams(
            size=VECTOR_DIMENSION, distance=models.Distance.COSINE
        ),
    )
    env.created.append(name)

    with pytest.raises(VectorGenerationBuildFailed):
        env.store.verify_generation(
            VerifyGenerationRequest(generation_id, identity, 0)
        )
    with pytest.raises(VectorGenerationBuildFailed):
        env.store.get_generation_info(GetGenerationInfoRequest(generation_id))

    assert env.client.get_collection(name).config.metadata in (None, {})
    assert env.active_target() is None


def test_missing_active_alias_and_missing_generation_report_not_found(
    env: Env,
) -> None:
    with pytest.raises(VectorGenerationNotFound):
        env.store.get_active_generation_info()
    with pytest.raises(VectorGenerationNotFound):
        env.store.get_generation_info(
            GetGenerationInfoRequest(env.generation_id("absent"))
        )
