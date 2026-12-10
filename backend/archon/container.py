"""Composition root. The ONLY place that knows which adapter implements which contract."""

from __future__ import annotations

from dataclasses import dataclass

from archon.adapters.embeddings.fake_embedder import FakeEmbedder
from archon.adapters.embeddings.ollama_embedder import OllamaEmbedder
from archon.adapters.llm.claude_provider import ClaudeProvider
from archon.adapters.llm.fake_provider import FakeProvider
from archon.adapters.llm.ollama_provider import OllamaProvider
from archon.core.contracts.embeddings import EmbeddingProvider
from archon.core.contracts.llm import LLMProvider
from archon.core.events import EventBus
from archon.core.pipeline import ArchonPipeline
from archon.modules.ai_providers import ProviderManager, RouteStep
from archon.settings import Settings


@dataclass
class Container:
    settings: Settings
    providers: ProviderManager
    embedder: EmbeddingProvider
    events: EventBus
    pipeline: ArchonPipeline


def _build_providers(settings: Settings) -> dict[str, LLMProvider]:
    cfg = settings.providers
    built: dict[str, LLMProvider] = {}
    for name, pcfg in cfg.providers.items():
        if not pcfg.enabled:
            continue
        if name == "ollama":
            built[name] = OllamaProvider(pcfg.base_url or "http://127.0.0.1:11434", pcfg.timeout_s)
        elif name == "claude":
            built[name] = ClaudeProvider(lambda: settings.anthropic_api_key, pcfg.timeout_s)
        elif name == "fake":
            built[name] = FakeProvider(models=list(cfg.models.get("fake", {}).values()))
    return built


def build_container(
    settings: Settings | None = None,
    *,
    providers: dict[str, LLMProvider] | None = None,
) -> Container:
    settings = settings or Settings()
    cfg = settings.providers

    if settings.use_fake_providers:
        fake = providers.get("fake") if providers else None
        provider_map: dict[str, LLMProvider] = {"fake": fake or FakeProvider()}
        fake_model = cfg.models.get("fake", {}).get("main", "fake-main")
        routes = {task: [RouteStep("fake", fake_model)] for task in cfg.routing}
        embedder: EmbeddingProvider = FakeEmbedder(cfg.embeddings.dimensions)
    else:
        provider_map = providers or _build_providers(settings)
        routes = {
            task: [RouteStep(e.provider, cfg.model_for(e.provider, e.model_role)) for e in entries]
            for task, entries in cfg.routing.items()
            if all(e.provider in provider_map for e in entries)
        }
        emb = cfg.embeddings
        embedder = OllamaEmbedder(cfg.model_for(emb.provider, emb.model_role), emb.dimensions)

    manager = ProviderManager(
        provider_map,
        routes,
        cloud_enabled=lambda: cfg.cloud_enabled and settings.claude_key_present,
    )
    events = EventBus()
    return Container(
        settings=settings,
        providers=manager,
        embedder=embedder,
        events=events,
        pipeline=ArchonPipeline(manager, events),
    )
