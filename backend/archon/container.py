"""The only place that wires concrete adapters to contracts."""

from archon.adapters.db.conversations import SqlConversationRepository
from archon.adapters.db.memory_conversations import InMemoryConversationRepository
from archon.adapters.db.session import is_reachable, make_engine, make_session_factory
from archon.adapters.embeddings import build_embedder
from archon.adapters.llm import build_llm_provider
from archon.api.deps import Services
from archon.core.contracts.conversations import ConversationRepository
from archon.core.events import EventBus
from archon.core.pipeline import ArchonPipeline
from archon.modules.ai_providers.manager import ProviderManager
from archon.modules.ai_providers.secrets import SecretStore
from archon.settings import Settings


def build_services(settings: Settings) -> Services:
    config = settings.providers
    secrets = SecretStore({k: v.get_secret_value() for k, v in settings.secrets.items()})

    def has_api_key(name: str) -> bool:
        env_name = config.providers[name].api_key_env
        return bool(env_name and secrets.has(env_name))

    adapters = {
        name: build_llm_provider(
            name,
            base_url=entry.base_url,
            api_key_env=entry.api_key_env,
            timeout_s=entry.timeout_s,
            num_ctx=entry.num_ctx,
            keep_alive=entry.keep_alive,
            think=entry.think,
            required_models=list(config.models.get(name, {}).values()),
        )
        for name, entry in config.providers.items()
    }
    manager = ProviderManager(adapters, config.routing, config, has_api_key=has_api_key)

    emb = config.embeddings
    embedder = build_embedder(
        emb.provider,
        model_id=config.models[emb.provider][emb.model_role],
        dimensions=emb.dimensions,
        base_url=config.providers[emb.provider].base_url,
    )
    engine = make_engine(settings.env.database_url.get_secret_value())
    conversations: ConversationRepository = (
        InMemoryConversationRepository()
        if settings.env.archon_history == "memory"
        else SqlConversationRepository(make_session_factory(engine))
    )

    return Services(
        settings=settings,
        providers=manager,
        pipeline=ArchonPipeline(manager, EventBus(), conversations),
        embedder=embedder,
        conversations=conversations,
        secrets=secrets,
        database_reachable=lambda: is_reachable(engine),
    )
