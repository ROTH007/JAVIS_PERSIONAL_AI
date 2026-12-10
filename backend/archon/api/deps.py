"""What the API needs from the application. Filled in by container.py."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import cast

from flask import current_app

from archon.core.contracts.conversations import ConversationRepository
from archon.core.contracts.embeddings import EmbeddingProvider
from archon.core.contracts.speech import SpeechToText, TextToSpeech
from archon.core.pipeline import ArchonPipeline
from archon.modules.ai_providers.manager import ProviderManager
from archon.modules.ai_providers.secrets import SecretStore
from archon.modules.knowledge import KnowledgeService
from archon.modules.system_monitor import SystemMonitor
from archon.settings import Settings

EXTENSION_KEY = "archon"


@dataclass
class Services:
    settings: Settings
    providers: ProviderManager
    pipeline: ArchonPipeline
    embedder: EmbeddingProvider
    conversations: ConversationRepository
    knowledge: KnowledgeService
    monitor: SystemMonitor
    secrets: SecretStore
    database_reachable: Callable[[], bool]
    stt: SpeechToText
    tts: TextToSpeech
    # Runtime preferences; in memory until there is a table for them.
    preferences: dict[str, str] = field(default_factory=dict)


def services() -> Services:
    return cast(Services, current_app.extensions[EXTENSION_KEY])
