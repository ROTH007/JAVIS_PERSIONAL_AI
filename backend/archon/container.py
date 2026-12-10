"""The only place that wires concrete adapters to contracts."""

from pathlib import Path

from archon.adapters.db.conversations import SqlConversationRepository
from archon.adapters.db.knowledge_repo import PostgresKnowledgeRepository
from archon.adapters.db.memory_conversations import InMemoryConversationRepository
from archon.adapters.db.memory_knowledge import InMemoryKnowledgeRepository
from archon.adapters.db.models.knowledge import EMBEDDING_DIMENSIONS
from archon.adapters.db.session import is_reachable, make_engine, make_session_factory
from archon.adapters.embeddings import build_embedder
from archon.adapters.llm import build_llm_provider
from archon.adapters.os.psutil_probe import PsutilSystemProbe
from archon.adapters.speech.fallback import FallbackSpeech
from archon.adapters.speech.kokoro_voice import KokoroSpeech
from archon.adapters.speech.piper_voice import PiperSpeech
from archon.adapters.speech.whisper import WhisperTranscriber
from archon.adapters.weather.open_meteo import OpenMeteoWeather
from archon.api.deps import Services
from archon.core.contracts.conversations import ConversationRepository
from archon.core.contracts.knowledge import KnowledgeRepository
from archon.core.contracts.speech import TextToSpeech
from archon.core.contracts.system import SystemProbe
from archon.core.contracts.weather import WeatherSource
from archon.core.events import EventBus
from archon.core.pipeline import ArchonPipeline
from archon.modules.ai_providers.manager import ProviderManager
from archon.modules.ai_providers.secrets import SecretStore
from archon.modules.knowledge import KnowledgeService
from archon.modules.system_monitor import SystemMonitor
from archon.modules.voice.config import TtsConfig
from archon.settings import Settings


def _build_tts(config: TtsConfig, models_dir: Path) -> TextToSpeech:
    piper = PiperSpeech(models_dir / "piper" / f"{config.piper.voice}.onnx", config.piper.speaker)
    if config.engine == "piper":
        return piper
    kokoro = KokoroSpeech(
        models_dir / "kokoro", voice=config.kokoro.voice, speed=config.kokoro.speed
    )
    return FallbackSpeech(kokoro, piper)


def build_services(
    settings: Settings,
    probe: SystemProbe | None = None,
    weather: WeatherSource | None = None,
) -> Services:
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
    sessions = make_session_factory(engine)
    conversations: ConversationRepository = (
        InMemoryConversationRepository()
        if settings.env.archon_history == "memory"
        else SqlConversationRepository(sessions)
    )
    knowledge_repo: KnowledgeRepository
    if settings.env.archon_knowledge_store == "memory":
        knowledge_repo = InMemoryKnowledgeRepository()
    else:
        if embedder.dimensions != EMBEDDING_DIMENSIONS:
            raise ValueError(
                f"embeddings.dimensions is {embedder.dimensions} but knowledge_chunks stores "
                f"{EMBEDDING_DIMENSIONS}; changing it needs a re-embedding migration"
            )
        knowledge_repo = PostgresKnowledgeRepository(sessions)
    knowledge = KnowledgeService(knowledge_repo, embedder, settings.knowledge)

    monitor = SystemMonitor(probe or PsutilSystemProbe())
    location = settings.weather_location()
    if weather is None and location is not None:
        weather = OpenMeteoWeather(location)

    models_dir = settings.env.archon_models_dir
    voice = settings.voice

    return Services(
        settings=settings,
        tts=_build_tts(voice.tts, models_dir),
        stt=WhisperTranscriber(
            models_dir / "whisper" / voice.stt.model,
            compute_type=voice.stt.compute_type,
            threads=voice.stt.threads,
        ),
        providers=manager,
        pipeline=ArchonPipeline(
            manager,
            EventBus(),
            conversations,
            knowledge,
            monitor,
            name=settings.app.name,
            weather=weather,
        ),
        embedder=embedder,
        conversations=conversations,
        knowledge=knowledge,
        monitor=monitor,
        secrets=secrets,
        database_reachable=lambda: is_reachable(engine),
    )
