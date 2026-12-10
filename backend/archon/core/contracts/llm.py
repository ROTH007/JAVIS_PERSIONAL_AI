"""LLM provider contract and the normalized result shape every provider maps to."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str


class ToolProposal(BaseModel):
    """A tool use the AI *proposes*. The AI never executes; the control layer decides."""

    tool: str
    params: dict[str, Any] = Field(default_factory=dict)
    reason: str | None = None


class Usage(BaseModel):
    tokens_in: int = 0
    tokens_out: int = 0
    latency_ms: int = 0


class LLMResult(BaseModel):
    """Normalized answer. Every provider adapter maps its response to this one shape."""

    text: str
    structured_output: dict[str, Any] | None = None
    tool_proposals: list[ToolProposal] = Field(default_factory=list)
    usage: Usage = Field(default_factory=Usage)
    provider: str
    model: str
    finish_reason: str = "stop"


class HealthStatus(BaseModel):
    provider: str
    available: bool
    latency_ms: int | None = None
    detail: str | None = None


ProviderKind = Literal["local", "cloud"]


@runtime_checkable
class LLMProvider(Protocol):
    """Port for chat-capable model providers (local, cloud, fakes, future providers)."""

    name: str
    kind: ProviderKind

    def chat(
        self,
        messages: list[Message],
        *,
        model: str,
        tools: list[dict[str, Any]] | None = None,
        schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> LLMResult: ...

    def stream(
        self,
        messages: list[Message],
        *,
        model: str,
        options: dict[str, Any] | None = None,
    ) -> Iterator[str]: ...

    def health(self) -> HealthStatus: ...

    def list_models(self) -> list[str]: ...
