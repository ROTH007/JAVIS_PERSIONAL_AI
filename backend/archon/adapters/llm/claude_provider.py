"""ClaudeProvider adapter. Stub: no API calls yet."""

from collections.abc import Iterator
from typing import Any

from archon.core.contracts.llm import HealthStatus, LLMResult, Message, ToolProposal


class ClaudeProvider:
    name = "claude"

    def __init__(self, *, api_key_env: str, timeout_s: float) -> None:
        self.api_key_env = api_key_env
        self.timeout_s = timeout_s

    def chat(
        self,
        messages: list[Message],
        *,
        model: str,
        tools: list[dict[str, Any]] | None = None,
        schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> LLMResult:
        raise NotImplementedError

    def stream(
        self,
        messages: list[Message],
        *,
        model: str,
        tools: list[dict[str, Any]] | None = None,
        options: dict[str, Any] | None = None,
    ) -> Iterator[str | ToolProposal]:
        raise NotImplementedError

    def health(self) -> HealthStatus:
        raise NotImplementedError

    def list_models(self) -> list[str]:
        raise NotImplementedError
