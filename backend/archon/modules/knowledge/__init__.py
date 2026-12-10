"""Knowledge Base: governed facts with source, category, trust_status and access_level.

Separate from Memory. Nothing becomes Trusted automatically except from a source the user marked
as authoritative; AI-generated content always starts as Pending. Retrieval filters by trust.
"""

from archon.modules.knowledge.config import KnowledgeConfig
from archon.modules.knowledge.service import (
    KnowledgeError,
    KnowledgeNotFound,
    KnowledgeService,
    NewKnowledge,
)

__all__ = [
    "KnowledgeConfig",
    "KnowledgeError",
    "KnowledgeNotFound",
    "KnowledgeService",
    "NewKnowledge",
]
