from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str
    app_name: str

    database_url: str
    qdrant_url: str
    qdrant_api_key: str | None = Field(default=None, min_length=1)

    ollama_url: str
    llm_provider: str

    llm_max_retries: int = 2
    llm_retry_base_delay: float = 0.5
    llm_retry_max_delay: float = 8.0
    llm_retry_jitter: float = 0.0

    anthropic_api_key: str | None = Field(default=None, min_length=1)
    anthropic_base_url: str | None = Field(default=None, min_length=1)
    claude_max_tokens: int = Field(default=4096, gt=0)

    llm_pricing: str = ""
    llm_pricing_currency: str = "USD"

    knowledge_dir: str = "knowledge"
    knowledge_max_document_bytes: int = Field(default=1_048_576, gt=0)
    knowledge_max_documents_per_run: int = Field(default=1000, gt=0)

    knowledge_chunk_max_tokens: int = Field(default=500, gt=0)
    knowledge_chunk_overlap_tokens: int = Field(default=75, ge=0)

    embedding_batch_size: int = Field(default=16, gt=0)
    embedding_timeout_seconds: float = Field(default=30.0, gt=0)
    embedding_max_retries: int = Field(default=2, ge=0)
    embedding_retry_base_delay: float = Field(default=0.5, ge=0)
    embedding_retry_max_delay: float = Field(default=8.0, ge=0)
    embedding_retry_jitter: float = Field(default=0.0, ge=0)

    llm_model: str = Field(default="qwen3:8b", min_length=1)
    ollama_think: bool | None = None

    # Knowledge context (SDD: context D1).
    context_max_chars: int = Field(default=6000, ge=500, le=20000)

    # Agent budgets and history window (SDD: agent D1/D2).
    agent_max_steps: int = Field(default=6, ge=1, le=20)
    agent_max_tool_calls: int = Field(default=4, ge=0, le=20)
    agent_time_budget_seconds: float = Field(default=30.0, gt=0)
    agent_history_turns: int = Field(default=10, ge=0, le=50)
    agent_history_chars: int = Field(default=8000, ge=0, le=50000)

    # Workflow / API.
    support_message_max_chars: int = Field(default=2000, ge=1, le=10000)
    confirmation_ttl_seconds: int = Field(default=300, ge=30, le=3600)
    auth_secret: str | None = Field(default=None, min_length=32)
    auth_token_ttl_seconds: int = Field(default=3600, ge=60, le=86400)

    # Retrieval V1 (R-10, R-20, T282). Concurrency and queue are PER PROCESS;
    # deployment-wide capacity is workers x these values.
    retrieval_max_query_length: int = Field(default=2000, gt=0)
    retrieval_max_concurrency: int = Field(default=4, ge=1, le=32)
    retrieval_queue_capacity: int = Field(default=16, ge=0, le=128)

    model_config = SettingsConfigDict(
        case_sensitive=False,
    )

    @model_validator(mode="after")
    def _validate_chunking_settings(self) -> "Settings":
        if self.knowledge_chunk_overlap_tokens >= self.knowledge_chunk_max_tokens:
            raise ValueError(
                "knowledge_chunk_overlap_tokens must be less than "
                "knowledge_chunk_max_tokens"
            )
        return self

    @model_validator(mode="after")
    def _validate_embedding_settings(self) -> "Settings":
        if self.embedding_retry_max_delay < self.embedding_retry_base_delay:
            raise ValueError(
                "embedding_retry_max_delay must be greater than or equal to "
                "embedding_retry_base_delay"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
