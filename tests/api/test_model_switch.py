from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.support import dev_router
from app.core.config import get_settings
from app.devtools.presets import PRESETS, PresetUnavailable, apply_preset


def settings(key=None):
    base = get_settings()
    return base.model_copy(update={"anthropic_api_key": key})


def make_client(key=None):
    app = FastAPI()
    app.state.settings = settings(key)
    built = []
    app.state.workflow_builder = lambda runtime: built.append(runtime) or SimpleNamespace(tag=runtime.llm_model)
    app.state.support_workflow = SimpleNamespace(tag="original")
    app.state.active_preset = None
    app.include_router(dev_router)
    return TestClient(app), app, built


def test_apply_preset_does_not_mutate_and_sets_think():
    base = settings()

    fast = apply_preset(base, "qwen-fast")

    assert fast.ollama_think is False and fast.llm_model == "qwen3:8b" and fast.llm_provider == "ollama"
    assert base.ollama_think is None and base.llm_model == get_settings().llm_model


def test_claude_presets_require_a_key_and_unknown_is_rejected():
    with pytest.raises(PresetUnavailable):
        apply_preset(settings(), "haiku")
    with pytest.raises(KeyError):
        apply_preset(settings(), "nope")
    assert apply_preset(settings("sk-test-key"), "haiku").llm_model == "claude-haiku-5-5"


def test_switching_rebuilds_the_workflow():
    client, app, built = make_client(key="sk-test-key")

    response = client.post("/v1/dev/model", json={"preset": "haiku"})

    assert response.status_code == 200
    assert response.json()["active_preset"] == "haiku" and response.json()["model"] == "claude-haiku-5-5"
    assert app.state.support_workflow.tag == "claude-haiku-5-5" and len(built) == 1


def test_unavailable_or_unknown_preset_keeps_current_workflow_and_hides_the_key():
    client, app, _ = make_client(key=None)

    missing = client.post("/v1/dev/model", json={"preset": "sonnet"})
    unknown = client.post("/v1/dev/model", json={"preset": "nope"})
    listing = client.get("/v1/dev/model")

    assert missing.status_code == 409 and unknown.status_code == 404
    assert app.state.support_workflow.tag == "original"
    assert {p["name"]: p["available"] for p in listing.json()["presets"]} == {
        name: PRESETS[name].provider != "claude" for name in PRESETS}
    assert "sk-" not in listing.text
