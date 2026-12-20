import ast
from pathlib import Path

import app.rag.retrieval as retrieval_package
from app.core.config import Settings
from app.main import app
from app.rag.retrieval.composition import build_retrieval_service
from app.rag.retrieval.service import RetrievalService


def settings(**extra) -> Settings:
    return Settings(
        app_env="test", app_name="x", database_url="postgresql://t",
        qdrant_url="http://q", ollama_url="http://o", llm_provider="ollama", **extra,
    )


def test_composition_reads_limits_from_settings_without_io():
    service = build_retrieval_service(
        settings(retrieval_max_concurrency=2, retrieval_queue_capacity=3,
                 retrieval_max_query_length=50),
        embedding_service=object(), vector_store=object(),
    )

    assert isinstance(service, RetrievalService)
    assert service._limits.max_concurrency == 2
    assert service._limits.queue_capacity == 3
    assert service._limits.max_query_length == 50


def test_lifespan_wires_exactly_one_retrieval_service_and_no_endpoint():
    from fastapi.testclient import TestClient

    with TestClient(app) as client:
        assert isinstance(client.app.state.retrieval_service, RetrievalService)
    paths = {getattr(route, "path", "") for route in app.routes}
    assert not any("retriev" in path or "search" in path for path in paths)


def test_retrieval_layer_imports_no_infrastructure_modules():
    forbidden = ("qdrant_client", "httpx", "fastapi", "sqlalchemy")
    root = Path(retrieval_package.__file__).parent
    for path in root.glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                assert not name.startswith(forbidden), (path.name, name)
                assert "providers" not in name, (path.name, name)
