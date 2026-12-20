"""Tool interface, caller identity, and registry (specs/tools/tools.md)."""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError

logger = logging.getLogger("app.tools")


@dataclass(frozen=True)
class CallerContext:
    """Authenticated identity supplied by the backend, never by the model."""

    customer_id: int
    correlation_id: str

    def __post_init__(self) -> None:
        if isinstance(self.customer_id, bool) or not isinstance(self.customer_id, int):
            raise ValueError("customer_id must be an integer")


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    data: dict[str, Any] = field(default_factory=dict)
    code: str | None = None
    message: str | None = None

    @staticmethod
    def success(**data: Any) -> "ToolResult":
        return ToolResult(ok=True, data=data)

    @staticmethod
    def error(code: str, message: str) -> "ToolResult":
        return ToolResult(ok=False, code=code, message=message)

    def to_payload(self) -> dict[str, Any]:
        if self.ok:
            return {"ok": True, "data": self.data}
        return {"ok": False, "error": {"code": self.code, "message": self.message}}


class Tool(ABC):
    name: str
    description: str
    input_model: type[BaseModel]
    read_only: bool = True

    @abstractmethod
    async def execute(self, args: BaseModel, caller: CallerContext) -> ToolResult: ...

    async def preflight(self, args: BaseModel, caller: CallerContext) -> ToolResult:
        """Read-only checks run before a write is proposed to the customer."""

        return ToolResult.success()

    def spec(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "read_only": self.read_only,
            "arguments": self.input_model.model_json_schema().get("properties", {}),
        }


class ToolRegistry:
    """Closed set of tools; the model can only name what is registered."""

    def __init__(self, tools: list[Tool] | None = None) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in tools or []:
            self.register(tool)

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"duplicate tool: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name) if isinstance(name, str) else None

    def specs(self) -> list[dict[str, Any]]:
        return [tool.spec() for tool in self._tools.values()]

    def validate(self, name: str, raw_args: Any) -> tuple[Tool, BaseModel] | ToolResult:
        tool = self.get(name)
        if tool is None:
            return ToolResult.error("UNKNOWN_TOOL", "That tool does not exist.")
        if not isinstance(raw_args, dict):
            return ToolResult.error("INVALID_ARGUMENTS", "Tool arguments must be an object.")
        try:
            return tool, tool.input_model.model_validate(raw_args)
        except ValidationError:
            return ToolResult.error("INVALID_ARGUMENTS", "Tool arguments are invalid.")

    async def execute(
        self,
        name: str,
        raw_args: Any,
        caller: CallerContext,
        *,
        allow_write: bool = False,
    ) -> ToolResult:
        validated = self.validate(name, raw_args)
        if isinstance(validated, ToolResult):
            self._log(caller, name, validated, 0.0)
            return validated
        tool, args = validated
        if not tool.read_only and not allow_write:
            result = ToolResult.error(
                "CONFIRMATION_REQUIRED", "This action needs customer confirmation."
            )
            self._log(caller, name, result, 0.0)
            return result

        started = time.monotonic()
        try:
            result = await tool.execute(args, caller)
        except Exception:
            logger.exception("tool execution defect", extra={"tool": name})
            result = ToolResult.error("TOOL_FAILURE", "The action could not be completed.")
        self._log(caller, name, result, time.monotonic() - started)
        return result

    async def preflight(self, name: str, raw_args: Any, caller: CallerContext):
        validated = self.validate(name, raw_args)
        if isinstance(validated, ToolResult):
            return validated
        tool, args = validated
        try:
            return await tool.preflight(args, caller)
        except Exception:
            logger.exception("tool preflight defect", extra={"tool": name})
            return ToolResult.error("TOOL_FAILURE", "The action could not be checked.")

    @staticmethod
    def _log(caller: CallerContext, name: str, result: ToolResult, seconds: float) -> None:
        # Metadata only: no arguments, no PII, no retrieved text.
        logger.info(
            "tool.executed",
            extra={
                "correlation_id": caller.correlation_id,
                "tool": name if isinstance(name, str) else "?",
                "outcome": "ok" if result.ok else "error",
                "error_code": result.code,
                "duration_ms": round(seconds * 1000, 1),
            },
        )
