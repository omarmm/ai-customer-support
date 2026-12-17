import json
import os

import httpx

from app.llm.contracts import LLMRequest, LLMResponse, LLMUsage
from app.llm.providers.base import LLMProvider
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

DEFAULT_BASE_URL = "https://api.anthropic.com"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_MAX_TOKENS = 4096


def _classify_http_error(status_code: int) -> LLMProviderHTTPError:
    """Classify a Claude API HTTP error using Claude-specific semantics.

    Local to this adapter, like the Ollama mapping. HTTP 529 is the API's
    "overloaded" status and is treated as transient unavailability.
    """

    if status_code == 429:
        return LLMProviderRateLimitError(status_code)

    if status_code in (401, 403):
        return LLMProviderAuthenticationError(status_code)

    if status_code in (400, 413, 422):
        return LLMProviderInvalidRequestError(status_code)

    if status_code == 404:
        return LLMProviderModelNotFoundError(status_code)

    if status_code == 529 or 500 <= status_code <= 599:
        return LLMProviderUnavailableError(status_code)

    return LLMProviderHTTPError(status_code)


class ClaudeProvider(LLMProvider):
    """LLM provider backed by the Anthropic Messages API."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not key:
            raise ValueError("A Claude API key is required (ANTHROPIC_API_KEY)")
        if isinstance(max_tokens, bool) or max_tokens <= 0:
            raise ValueError("max_tokens must be a positive integer")

        self._api_key = key
        self.base_url = (
            base_url or os.getenv("ANTHROPIC_BASE_URL", DEFAULT_BASE_URL)
        ).rstrip("/")
        self.max_tokens = max_tokens
        self.transport = transport

    def __repr__(self) -> str:
        return f"ClaudeProvider(base_url={self.base_url!r})"

    async def generate(self, request: LLMRequest) -> LLMResponse:
        payload = {
            "model": request.model,
            "max_tokens": self.max_tokens,
            "system": request.system_prompt,
            "messages": [{"role": "user", "content": request.user_prompt}],
            "temperature": request.temperature,
        }
        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": ANTHROPIC_VERSION,
            "content-type": "application/json",
        }

        try:
            async with httpx.AsyncClient(
                timeout=request.timeout,
                transport=self.transport,
            ) as client:
                response = await client.post(
                    f"{self.base_url}/v1/messages",
                    json=payload,
                    headers=headers,
                )

        except httpx.ConnectError as exc:
            raise LLMProviderConnectionError("Unable to connect to Claude API") from exc

        except httpx.TimeoutException as exc:
            raise LLMProviderTimeoutError("Claude API request timed out") from exc

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise _classify_http_error(response.status_code) from exc

        try:
            data = response.json()
        except (json.JSONDecodeError, ValueError) as exc:
            raise LLMProviderResponseError("Claude API returned invalid JSON") from exc

        content = self._extract_text(data)

        usage_data = data.get("usage") if isinstance(data, dict) else None
        input_tokens = self._token_count(usage_data, "input_tokens")
        output_tokens = self._token_count(usage_data, "output_tokens")
        total_tokens = (
            input_tokens + output_tokens
            if input_tokens is not None and output_tokens is not None
            else None
        )

        return LLMResponse(
            content=content,
            model=data.get("model", request.model),
            provider="claude",
            usage=LLMUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
            ),
        )

    @staticmethod
    def _extract_text(data: object) -> str:
        blocks = data.get("content") if isinstance(data, dict) else None
        if not isinstance(blocks, list):
            raise LLMProviderResponseError("Claude API response is missing content")

        parts = [
            block["text"]
            for block in blocks
            if isinstance(block, dict)
            and block.get("type") == "text"
            and isinstance(block.get("text"), str)
        ]
        if not parts:
            raise LLMProviderResponseError("Claude API response has no text content")
        return "".join(parts)

    @staticmethod
    def _token_count(usage: object, key: str) -> int | None:
        if not isinstance(usage, dict):
            return None
        value = usage.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            return None
        return value
