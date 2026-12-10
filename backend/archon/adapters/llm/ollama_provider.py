"""Local models through the official `ollama` client."""

import json
import time
from collections.abc import Iterator, Sequence
from typing import Any

import httpx
import ollama

from archon.adapters.llm.ollama_errors import translated_errors
from archon.core.contracts.errors import InvalidOutput, ProviderError
from archon.core.contracts.llm import HealthStatus, LLMResult, Message, ToolProposal, Usage

HEALTH_TIMEOUT_S = 3.0


def _tagged(model: str) -> str:
    return model if ":" in model else f"{model}:latest"


class OllamaProvider:
    name = "ollama"

    def __init__(
        self,
        *,
        base_url: str,
        timeout_s: float,
        num_ctx: int | None = None,
        keep_alive: str | None = None,
        think: bool = False,
        required_models: Sequence[str] = (),
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url
        self.timeout_s = timeout_s
        self.num_ctx = num_ctx
        self.keep_alive = keep_alive
        self.think = think
        self.required_models = tuple(required_models)
        # trust_env=False: never route local traffic through a system proxy.
        extra: dict[str, Any] = {"trust_env": False}
        if transport is not None:
            extra["transport"] = transport
        self._client = ollama.Client(host=base_url, timeout=timeout_s, **extra)
        self._probe = ollama.Client(host=base_url, timeout=HEALTH_TIMEOUT_S, **extra)

    def _request(
        self, messages: list[Message], model: str, options: dict[str, Any] | None
    ) -> dict[str, Any]:
        merged = dict(options or {})
        think = merged.pop("think", self.think)
        if self.num_ctx:
            merged.setdefault("num_ctx", self.num_ctx)
        return {
            "model": model,
            "messages": [m.model_dump() for m in messages],
            "options": merged,
            "think": think,
            "keep_alive": self.keep_alive,
        }

    def chat(
        self,
        messages: list[Message],
        *,
        model: str,
        tools: list[dict[str, Any]] | None = None,
        schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> LLMResult:
        started = time.perf_counter()
        with translated_errors():
            response = self._client.chat(
                **self._request(messages, model, options), tools=tools, format=schema
            )
        text = response.message.content or ""
        structured = None
        if schema is not None:
            try:
                structured = json.loads(text)
            except json.JSONDecodeError as exc:
                raise InvalidOutput("the model did not return valid JSON") from exc
            if not isinstance(structured, dict):
                raise InvalidOutput("the model did not return a JSON object")
        return LLMResult(
            text=text,
            structured_output=structured,
            tool_proposals=[
                ToolProposal(tool=call.function.name, params=dict(call.function.arguments))
                for call in response.message.tool_calls or []
            ],
            usage=Usage(
                tokens_in=response.prompt_eval_count or 0,
                tokens_out=response.eval_count or 0,
                latency_ms=int((time.perf_counter() - started) * 1000),
            ),
            provider=self.name,
            model=model,
            finish_reason=response.done_reason or "stop",
        )

    def stream(
        self,
        messages: list[Message],
        *,
        model: str,
        tools: list[dict[str, Any]] | None = None,
        options: dict[str, Any] | None = None,
    ) -> Iterator[str | ToolProposal]:
        with translated_errors():
            request = self._request(messages, model, options)
            for chunk in self._client.chat(**request, tools=tools, stream=True):
                for call in chunk.message.tool_calls or []:
                    yield ToolProposal(
                        tool=call.function.name, params=dict(call.function.arguments)
                    )
                if chunk.message.content:
                    yield chunk.message.content

    def health(self) -> HealthStatus:
        started = time.perf_counter()
        try:
            with translated_errors():
                installed = {_tagged(m.model) for m in self._probe.list().models if m.model}
        except ProviderError as exc:
            return HealthStatus(provider=self.name, available=False, detail=str(exc))
        missing = sorted({m for m in self.required_models if _tagged(m) not in installed})
        return HealthStatus(
            provider=self.name,
            available=not missing,
            latency_ms=int((time.perf_counter() - started) * 1000),
            detail=f"missing models: {', '.join(missing)}" if missing else None,
        )

    def list_models(self) -> list[str]:
        with translated_errors():
            return [m.model for m in self._probe.list().models if m.model]
