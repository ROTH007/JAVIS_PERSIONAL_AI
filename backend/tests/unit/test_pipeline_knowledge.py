from archon.adapters.db.memory_conversations import InMemoryConversationRepository
from archon.adapters.db.memory_knowledge import InMemoryKnowledgeRepository
from archon.adapters.llm.fake_provider import FakeProvider
from archon.core.contracts.errors import ProviderUnavailable
from archon.core.events import EventBus
from archon.core.pipeline import ArchonPipeline
from archon.modules.ai_providers.config import ProvidersConfig
from archon.modules.ai_providers.manager import ProviderManager
from archon.modules.knowledge import KnowledgeService, NewKnowledge
from tests.knowledge_helpers import BagOfWordsEmbedder, config


def _pipeline(
    embedder: BagOfWordsEmbedder,
) -> tuple[ArchonPipeline, FakeProvider, KnowledgeService]:
    fake = FakeProvider("local")
    cfg = ProvidersConfig.model_validate(
        {
            "default_provider": "local",
            "providers": {"local": {"kind": "local"}},
            "models": {"local": {"main": "m"}},
            "embeddings": {"provider": "local", "model_role": "main", "dimensions": 1024},
            "routing": {"chat": [["local", "main"]]},
        }
    )
    manager = ProviderManager({"local": fake}, cfg.routing, cfg)
    svc = KnowledgeService(InMemoryKnowledgeRepository(), embedder, config())
    pipeline = ArchonPipeline(manager, EventBus(), InMemoryConversationRepository(), svc)
    return pipeline, fake, svc


def test_trusted_knowledge_is_added_to_context_with_labels() -> None:
    pipeline, fake, svc = _pipeline(BagOfWordsEmbedder())
    svc.add(
        NewKnowledge(
            title="Main project",
            content="The main project lives in D work",
            category="Project",
            source_type="project",
        )
    )
    svc.add(
        NewKnowledge(
            title="Rumour",
            content="The main project lives in E work",
            category="Project",
            source_type="document",
        )
    )
    ctx = pipeline.run("where does the main project live")
    sent = fake.calls[0][1]
    context = [
        m.content for m in sent if m.role == "system" and "Knowledge you may use" in m.content
    ]
    assert len(context) == 1
    assert "[Main project | Trusted | Project]" in context[0]
    assert "Rumour" not in context[0]  # Pending is never put in front of the model
    assert [h.title for h in ctx.sources] == ["Main project"]
    assert sent[-1].content == "where does the main project live"


class BrokenEmbedder(BagOfWordsEmbedder):
    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        if self.calls > 1:
            raise ProviderUnavailable("ollama down")
        return super().embed(texts)


def test_chat_still_answers_when_embeddings_are_down() -> None:
    pipeline, _fake, svc = _pipeline(BrokenEmbedder())
    svc.add(NewKnowledge(title="Fact", content="x y z", category="User", source_type="project"))
    ctx = pipeline.run("hello")
    assert ctx.result is not None and ctx.result.text
    assert ctx.sources == []
