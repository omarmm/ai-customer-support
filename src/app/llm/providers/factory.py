from app.core.config import Settings
from app.llm.providers.base import LLMProvider
from app.llm.providers.claude import ClaudeProvider
from app.llm.providers.ollama import OllamaProvider


def build_llm_provider(settings: Settings) -> LLMProvider:
    """Build the configured provider. Unknown names fail closed."""

    name = settings.llm_provider.strip().lower()

    if name == "ollama":
        return OllamaProvider(base_url=settings.ollama_url, think=settings.ollama_think)

    if name == "claude":
        return ClaudeProvider(
            api_key=settings.anthropic_api_key,
            base_url=settings.anthropic_base_url,
            max_tokens=settings.claude_max_tokens,
        )

    raise ValueError(f"Unsupported LLM provider: {settings.llm_provider!r}")
