from __future__ import annotations

from archon.adapters.embeddings.fake_embedder import FakeEmbedder
from archon.adapters.llm.claude_provider import ClaudeProvider
from archon.adapters.llm.fake_provider import FakeProvider
from archon.adapters.llm.ollama_provider import OllamaProvider
from archon.core.contracts.embeddings import EmbeddingProvider
from archon.core.contracts.llm import LLMProvider, Message


def test_all_llm_adapters_satisfy_the_contract() -> None:
    for provider in (FakeProvider(), OllamaProvider(), ClaudeProvider()):
        assert isinstance(provider, LLMProvider)


def test_fake_embedder_satisfies_contract_and_is_deterministic() -> None:
    emb = FakeEmbedder(dimensions=16)
    assert isinstance(emb, EmbeddingProvider)
    a, b = emb.embed(["hello", "hello"])
    assert a == b and len(a) == 16
    assert abs(sum(v * v for v in a) - 1.0) < 1e-9


def test_fake_provider_scripts_and_streams() -> None:
    fake = FakeProvider(replies=["one two three"])
    words = list(fake.stream([Message(role="user", content="hi")], model="m"))
    assert "".join(words) == "one two three"
    echo = fake.chat([Message(role="user", content="ping")], model="m")
    assert "ping" in echo.text and echo.provider == "fake"


def test_stub_adapters_report_unavailable() -> None:
    assert OllamaProvider().health().available is False
    assert ClaudeProvider().health().detail == "no API key set"


def test_control_and_repository_shapes() -> None:
    from archon.core.contracts.repositories import AuditEvent, KnowledgeHit, MemoryItem
    from archon.core.contracts.tools import (
        ActionProposal,
        ExecutionResult,
        Tool,
        VerificationResult,
    )
    from archon.modules.execution.registry import ToolRegistry

    hit = KnowledgeHit(item_id="i", chunk_id="c", content="x", source="doc", trust_status="Pending")
    assert hit.access_level == "Normal"
    assert MemoryItem(id="m", kind="preference", content="tea").kind == "preference"
    assert AuditEvent(actor="system", event_type="boot").payload == {}

    registry = ToolRegistry()
    registry.register(Tool(name="git_status", description="git status", risk_tier=2))
    assert registry.get("git_status") is not None and len(registry.all()) == 1
    assert ActionProposal(task_id="t", tool="git_status").params == {}
    assert ExecutionResult(action_id="a", exit_code=0).stdout == ""
    assert VerificationResult(execution_id="e", verdict="unverifiable").evidence == {}
