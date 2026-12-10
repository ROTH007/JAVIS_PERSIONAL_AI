"""Claude API adapter (cloud, opt-in fallback / second opinion).

Phase 1: skeleton only. Phase 2 implements it with the official `anthropic` SDK
(Messages API, tool use, structured output). It is called only when cloud_enabled is true,
a key is set, and the privacy redactor has cleaned the context.
The API key is held as a SecretStr and must never be logged or returned by the API.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

from pydantic import SecretStr

from archon.core.contracts.llm import HealthStatus, LLMResult, Message, ProviderKind

_NOT_YET = "Claude API integration arrives in Phase 2"


class ClaudeProvider:
    def __init__(
        self,
        api_key: Callable[[], SecretStr | None] | None = None,
        timeout_s: float = 60,
    ) -> None:
        self.name = "claude"
        self.kind: ProviderKind = "cloud"
        self._api_key = api_key or (lambda: None)  # read lazily: the key can be set at runtime
        self.timeout_s = timeout_s

    @property
    def configured(self) -> bool:
        key = self._api_key()
        return bool(key and key.get_secret_value())

    def chat(
        self,
        messages: list[Message],
        *,
        model: str,
        tools: list[dict[str, Any]] | None = None,
        schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> LLMResult:
        raise NotImplementedError(_NOT_YET)

    def stream(
        self,
        messages: list[Message],
        *,
        model: str,
        options: dict[str, Any] | None = None,
    ) -> Iterator[str]:
        raise NotImplementedError(_NOT_YET)

    def health(self) -> HealthStatus:
        detail = "key set; not implemented (Phase 2)" if self.configured else "no API key set"
        return HealthStatus(provider=self.name, available=False, detail=detail)

    def list_models(self) -> list[str]:
        raise NotImplementedError(_NOT_YET)
