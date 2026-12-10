"""Fully working scripted provider for tests and offline development."""

from collections.abc import Iterator
from typing import Any

from archon.core.contracts.errors import ProviderError
from archon.core.contracts.llm import HealthStatus, LLMResult, Message, ToolProposal, Usage


class FakeProvider:
    """Replays `replies` in order (repeating the last), or raises `error`."""

    def __init__(
        self,
        name: str = "fake",
        *,
        replies: list[str] | None = None,
        error: ProviderError | None = None,
        tool_proposals: list[ToolProposal] | None = None,
    ) -> None:
        self.name = name
        self.error = error
        self.calls: list[tuple[str, list[Message]]] = []
        self._replies = list(replies or [])
        self._tool_proposals = list(tool_proposals or [])

    def _next_reply(self, messages: list[Message]) -> str:
        if len(self._replies) > 1:
            return self._replies.pop(0)
        if self._replies:
            return self._replies[0]
        last = next((m.content for m in reversed(messages) if m.role == "user"), "")
        return f"This is a scripted reply. You said: {last}"

    def chat(
        self,
        messages: list[Message],
        *,
        model: str,
        tools: list[dict[str, Any]] | None = None,
        schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> LLMResult:
        self.calls.append((model, messages))
        del self.calls[:-100]
        if self.error:
            raise self.error
        text = self._next_reply(messages)
        return LLMResult(
            text=text,
            tool_proposals=self._tool_proposals,
            usage=Usage(
                tokens_in=sum(len(m.content.split()) for m in messages),
                tokens_out=len(text.split()),
            ),
            provider=self.name,
            model=model,
            finish_reason="stop",
        )

    def stream(
        self,
        messages: list[Message],
        *,
        model: str,
        tools: list[dict[str, Any]] | None = None,
        options: dict[str, Any] | None = None,
    ) -> Iterator[str | ToolProposal]:
        result = self.chat(messages, model=model, tools=tools)
        if tools and result.tool_proposals:
            yield from result.tool_proposals
            return
        for i, word in enumerate(result.text.split(" ")):
            yield word if i == 0 else f" {word}"

    def health(self) -> HealthStatus:
        return HealthStatus(
            provider=self.name,
            available=self.error is None,
            latency_ms=0,
            detail=None if self.error is None else str(self.error),
        )

    def list_models(self) -> list[str]:
        return ["fake-main"]
