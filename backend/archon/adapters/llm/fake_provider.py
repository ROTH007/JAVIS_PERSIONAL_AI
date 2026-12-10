"""Fully working scripted provider for tests and offline development.

It never touches the network. Give it scripted replies, or let it echo the last user message.
It can also be told to fail, which is how the fallback logic is tested.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator
from typing import Any

from archon.core.contracts.errors import ProviderError
from archon.core.contracts.llm import HealthStatus, LLMResult, Message, ProviderKind, Usage


class FakeProvider:
    def __init__(
        self,
        name: str = "fake",
        *,
        kind: ProviderKind = "local",
        replies: list[str] | None = None,
        fail_with: ProviderError | None = None,
        models: list[str] | None = None,
    ) -> None:
        self.name = name
        self.kind: ProviderKind = kind
        self._replies: deque[str] = deque(replies or [])
        self.fail_with = fail_with
        self._models = models or ["fake-main", "fake-embed"]
        self.calls: list[dict[str, Any]] = []

    def _reply_for(self, messages: list[Message]) -> str:
        if self._replies:
            return self._replies.popleft()
        last_user = next((m.content for m in reversed(messages) if m.role == "user"), "")
        return f"At your service, sir. You said: {last_user}"

    def chat(
        self,
        messages: list[Message],
        *,
        model: str,
        tools: list[dict[str, Any]] | None = None,
        schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> LLMResult:
        self.calls.append({"messages": messages, "model": model, "tools": tools, "schema": schema})
        if self.fail_with is not None:
            raise self.fail_with
        text = self._reply_for(messages)
        return LLMResult(
            text=text,
            usage=Usage(
                tokens_in=sum(len(m.content.split()) for m in messages),
                tokens_out=len(text.split()),
            ),
            provider=self.name,
            model=model,
        )

    def stream(
        self,
        messages: list[Message],
        *,
        model: str,
        options: dict[str, Any] | None = None,
    ) -> Iterator[str]:
        result = self.chat(messages, model=model, options=options)
        words = result.text.split(" ")
        for i, word in enumerate(words):
            yield word if i == len(words) - 1 else word + " "

    def health(self) -> HealthStatus:
        if self.fail_with is not None:
            return HealthStatus(provider=self.name, available=False, detail=str(self.fail_with))
        return HealthStatus(
            provider=self.name, available=True, latency_ms=0, detail="scripted fake"
        )

    def list_models(self) -> list[str]:
        return list(self._models)
