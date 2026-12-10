"""Ollama adapter (local, default provider).

Phase 1: skeleton only. Phase 2 implements it with the official `ollama` Python client:
- chat/stream  -> POST /api/chat (stream, `format` = JSON Schema, `tools`, `think`, `keep_alive`)
- health       -> /api/version + /api/ps
- list_models  -> /api/tags, validated against config at startup
All client errors must be mapped to archon.core.contracts.errors.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from archon.core.contracts.llm import HealthStatus, LLMResult, Message, ProviderKind

_NOT_YET = "Ollama integration arrives in Phase 2"


class OllamaProvider:
    def __init__(self, base_url: str = "http://127.0.0.1:11434", timeout_s: float = 120) -> None:
        self.name = "ollama"
        self.kind: ProviderKind = "local"
        self.base_url = base_url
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
        return HealthStatus(provider=self.name, available=False, detail="not implemented (Phase 2)")

    def list_models(self) -> list[str]:
        raise NotImplementedError(_NOT_YET)
