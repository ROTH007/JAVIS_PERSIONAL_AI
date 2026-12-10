"""LLM adapters and the factory that builds them by configured name."""

from collections.abc import Sequence

from archon.adapters.llm.claude_provider import ClaudeProvider
from archon.adapters.llm.fake_provider import FakeProvider
from archon.adapters.llm.ollama_provider import OllamaProvider
from archon.core.contracts.llm import LLMProvider


def build_llm_provider(
    name: str,
    *,
    base_url: str | None,
    api_key_env: str | None,
    timeout_s: float,
    num_ctx: int | None = None,
    keep_alive: str | None = None,
    think: bool = False,
    required_models: Sequence[str] = (),
) -> LLMProvider:
    if name == "ollama":
        return OllamaProvider(
            base_url=base_url or "http://127.0.0.1:11434",
            timeout_s=timeout_s,
            num_ctx=num_ctx,
            keep_alive=keep_alive,
            think=think,
            required_models=required_models,
        )
    if name == "claude":
        return ClaudeProvider(api_key_env=api_key_env or "ANTHROPIC_API_KEY", timeout_s=timeout_s)
    if name == "fake":
        return FakeProvider()
    raise ValueError(f"no adapter for provider '{name}'")
