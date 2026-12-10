import pytest

from archon.adapters.embeddings.fake_embedder import FakeEmbedder
from archon.adapters.llm.fake_provider import FakeProvider
from archon.core.contracts import repositories
from archon.core.contracts.embeddings import EmbeddingProvider
from archon.core.contracts.errors import ProviderError, ProviderTimeout
from archon.core.contracts.llm import LLMProvider, Message
from archon.core.contracts.tools import Tool
from archon.core.events import EventBus

HELLO = [Message(role="user", content="hello there")]


def test_fakes_satisfy_the_protocols() -> None:
    # The annotations let mypy check signatures; isinstance checks member presence.
    provider: LLMProvider = FakeProvider()
    embedder: EmbeddingProvider = FakeEmbedder(dimensions=8)
    assert isinstance(provider, LLMProvider)
    assert isinstance(embedder, EmbeddingProvider)


def test_fake_provider_chat_and_stream_agree() -> None:
    provider = FakeProvider()
    text = provider.chat(HELLO, model="m").text
    assert "hello there" in text
    assert "".join(provider.stream(HELLO, model="m")) == text
    assert provider.health().available
    assert provider.list_models()


def test_fake_embedder_is_deterministic() -> None:
    embedder = FakeEmbedder(dimensions=1024)
    first, second, other = embedder.embed(["a", "a", "b"])
    assert len(first) == 1024
    assert first == second != other


def test_errors_share_a_base_and_risk_tiers_are_bounded() -> None:
    assert issubclass(ProviderTimeout, ProviderError)
    with pytest.raises(ValueError):
        Tool(name="x", description="x", risk_tier=5)


def test_event_bus_isolates_failing_handlers() -> None:
    bus, seen = EventBus(), []
    bus.subscribe("e", lambda _p: 1 / 0)
    bus.subscribe("e", seen.append)
    bus.publish("e", {"n": 1})
    assert seen == [{"n": 1}]


def test_knowledge_and_memory_are_separate_contracts() -> None:
    from archon.core.contracts import knowledge

    assert knowledge.KnowledgeRepository is not repositories.MemoryRepository
    assert not hasattr(repositories, "KnowledgeRepository")
    assert not hasattr(repositories.AuditRepository, "delete")
