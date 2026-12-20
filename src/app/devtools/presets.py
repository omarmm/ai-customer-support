"""Model presets for local experiments (APP_ENV=local only).

A preset is a named (provider, model, thinking) combination so a developer can
switch the running assistant without editing ``.env``. Claude presets need
``ANTHROPIC_API_KEY`` to be set on the server; the key itself is never exposed.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Preset:
    name: str
    provider: str
    model: str
    think: bool | None
    description: str


PRESETS: dict[str, Preset] = {p.name: p for p in (
    Preset("qwen", "ollama", "qwen3:8b", None, "local qwen3:8b, model default (thinks first, slow)"),
    Preset("qwen-fast", "ollama", "qwen3:8b", False, "local qwen3:8b with thinking off (fast, less careful)"),
    Preset("haiku", "claude", "claude-haiku-5-5", None, "Claude Haiku 5.5 via API (fast, cheap)"),
    Preset("sonnet", "claude", "claude-sonnet-5-5", None, "Claude Sonnet 5.5 via API (stronger)"),
)}


class PresetUnavailable(Exception):
    """The preset exists but cannot be used with the current configuration."""


def is_available(settings, preset: Preset) -> bool:
    return preset.provider != "claude" or bool(settings.anthropic_api_key)


def apply_preset(settings, name: str):
    """Return a copy of ``settings`` with the preset applied (settings are not mutated)."""

    preset = PRESETS.get(name)
    if preset is None:
        raise KeyError(name)
    if not is_available(settings, preset):
        raise PresetUnavailable("ANTHROPIC_API_KEY is not set on the server.")
    return settings.model_copy(update={
        "llm_provider": preset.provider,
        "llm_model": preset.model,
        "ollama_think": preset.think,
    })
