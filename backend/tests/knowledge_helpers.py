"""Shared helpers for Knowledge Base tests."""

from __future__ import annotations

import hashlib
import math
from datetime import UTC, datetime, timedelta

from archon.modules.knowledge.config import KnowledgeConfig


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kw: float) -> None:
        self.now += timedelta(**kw)


class BagOfWordsEmbedder:
    """Tiny deterministic embedder: texts sharing words get similar vectors."""

    def __init__(self, dimensions: int = 1024) -> None:
        self.dimensions = dimensions
        self.model_id = "bow-test"

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for text in texts:
            vec = [0.0] * self.dimensions
            for word in text.lower().split():
                word = word.strip(".,:;!?\"'()")
                if word:
                    idx = int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dimensions
                    vec[idx] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


def config(**retrieval: float) -> KnowledgeConfig:
    return KnowledgeConfig.model_validate(
        {
            "revalidation_days": {"System": 30, "Technical": 180},
            "authoritative_sources": ["https://docs.python.org/"],
            "chunking": {"max_tokens": 100, "overlap_tokens": 10},
            "retrieval": {"conflict_similarity": 0.8, **retrieval},
        }
    )
