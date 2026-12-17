import httpx
import pytest

from app.core.config import Settings
from app.llm.contracts import LLMRequest
from app.llm.providers.claude import ClaudeProvider
from app.llm.providers.exceptions import (
    LLMProviderAuthenticationError,
    LLMProviderConnectionError,
    LLMProviderHTTPError,
    LLMProviderInvalidRequestError,
    LLMProviderModelNotFoundError,
    LLMProviderRateLimitError,
    LLMProviderResponseError,
    LLMProviderTimeoutError,
    LLMProviderUnavailableError,
)
from app.llm.providers.factory import build_llm_provider
from app.llm.providers.ollama import OllamaProvider

REQUEST = LLMRequest(
    system_prompt="You are support.", user_prompt="Refund?", model="claude-test"
)


def provider(handler, **kwargs) -> ClaudeProvider:
    return ClaudeProvider(
        api_key="sk-test-secret",
        base_url="http://claude.test",
        transport=httpx.MockTransport(handler),
        **kwargs,
    )


@pytest.mark.asyncio
async def test_generates_response_and_sends_expected_request():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["headers"] = request.headers
        seen["body"] = request.read().decode()
        return httpx.Response(
            200,
            json={
                "model": "claude-test",
                "content": [
                    {"type": "text", "text": "Hello "},
                    {"type": "thinking", "thinking": "ignored"},
                    {"type": "text", "text": "there."},
                ],
                "usage": {"input_tokens": 12, "output_tokens": 5},
            },
        )

    response = await provider(handler).generate(REQUEST)

    assert seen["url"] == "http://claude.test/v1/messages"
    assert seen["headers"]["x-api-key"] == "sk-test-secret"
    assert seen["headers"]["anthropic-version"] == "2023-06-01"
    assert '"max_tokens":4096' in seen["body"]
    assert '"system":"You are support."' in seen["body"]
    assert response.content == "Hello there."
    assert response.provider == "claude"
    assert response.usage.input_tokens == 12
    assert response.usage.output_tokens == 5
    assert response.usage.total_tokens == 17


@pytest.mark.asyncio
async def test_missing_or_malformed_usage_stays_unknown():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "content": [{"type": "text", "text": "ok"}],
                "usage": {"input_tokens": "x"},
            },
        )

    response = await provider(handler).generate(REQUEST)

    assert response.model == "claude-test"
    assert response.usage.input_tokens is None
    assert response.usage.total_tokens is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "error"),
    [
        (429, LLMProviderRateLimitError),
        (401, LLMProviderAuthenticationError),
        (403, LLMProviderAuthenticationError),
        (400, LLMProviderInvalidRequestError),
        (413, LLMProviderInvalidRequestError),
        (404, LLMProviderModelNotFoundError),
        (500, LLMProviderUnavailableError),
        (529, LLMProviderUnavailableError),
        (418, LLMProviderHTTPError),
    ],
)
async def test_http_errors_are_classified(status, error):
    p = provider(lambda request: httpx.Response(status, json={}))

    with pytest.raises(error) as caught:
        await p.generate(REQUEST)

    assert caught.value.status_code == status
    assert "sk-test-secret" not in str(caught.value)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "body",
    [
        {"content": []},
        {"content": [{"type": "tool_use"}]},
        {"content": "text"},
        {},
        [],
    ],
)
async def test_invalid_content_is_response_error(body):
    p = provider(lambda request: httpx.Response(200, json=body))

    with pytest.raises(LLMProviderResponseError):
        await p.generate(REQUEST)


@pytest.mark.asyncio
async def test_invalid_json_is_response_error():
    p = provider(lambda request: httpx.Response(200, content=b"not json"))

    with pytest.raises(LLMProviderResponseError):
        await p.generate(REQUEST)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("raised", "error"),
    [
        (httpx.ConnectError("boom"), LLMProviderConnectionError),
        (httpx.ReadTimeout("slow"), LLMProviderTimeoutError),
    ],
)
async def test_transport_failures_are_normalized(raised, error):
    def handler(request):
        raise raised

    with pytest.raises(error):
        await provider(handler).generate(REQUEST)


def test_requires_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    with pytest.raises(ValueError):
        ClaudeProvider()


@pytest.mark.parametrize("value", [0, -1, True])
def test_rejects_invalid_max_tokens(value):
    with pytest.raises(ValueError):
        ClaudeProvider(api_key="k", max_tokens=value)


def test_repr_never_contains_key():
    assert "sk-test-secret" not in repr(provider(lambda r: None))


def settings(**overrides) -> Settings:
    values = {
        "app_env": "test",
        "app_name": "x",
        "database_url": "postgresql://test",
        "qdrant_url": "http://q",
        "ollama_url": "http://ollama.test",
        "llm_provider": "ollama",
    }
    values.update(overrides)
    return Settings(**values)


def test_factory_selects_providers():
    assert isinstance(build_llm_provider(settings()), OllamaProvider)
    claude = build_llm_provider(
        settings(llm_provider="Claude", anthropic_api_key="k")
    )
    assert isinstance(claude, ClaudeProvider)


def test_factory_fails_closed():
    with pytest.raises(ValueError):
        build_llm_provider(settings(llm_provider="unknown"))
    with pytest.raises(ValueError):
        build_llm_provider(settings(llm_provider="claude"))
