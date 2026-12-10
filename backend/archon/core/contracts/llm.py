"""Language model provider contract."""

from collections.abc import Iterator
from typing import Any, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str


class ToolProposal(BaseModel):
    """The AI proposes, it never executes."""

    tool: str
    params: dict[str, Any]
    reason: str | None = None


class Usage(BaseModel):
    tokens_in: int = 0
    tokens_out: int = 0
    latency_ms: int = 0


class LLMResult(BaseModel):
    """Every provider maps to this one shape."""

    text: str
    structured_output: dict[str, Any] | None = None
    tool_proposals: list[ToolProposal] = Field(default_factory=list)
    usage: Usage
    provider: str
    model: str
    finish_reason: str


class HealthStatus(BaseModel):
    provider: str
    available: bool
    latency_ms: int | None = None
    detail: str | None = None


@runtime_checkable
class LLMProvider(Protocol):
    name: str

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
        tools: list[dict[str, Any]] | None = None,
        options: dict[str, Any] | None = None,
    ) -> Iterator[str | ToolProposal]:
        """Yield reply text, and any tool the model asks to use."""
        ...

    def health(self) -> HealthStatus: ...

    def list_models(self) -> list[str]: ...
