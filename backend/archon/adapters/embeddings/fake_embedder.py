"""Deterministic fake embedder: same text, same unit vector. No network, no model."""

from __future__ import annotations

import hashlib
import math


class FakeEmbedder:
    def __init__(self, dimensions: int = 1024, model_id: str = "fake-embed") -> None:
        self.model_id = model_id
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def _vector(self, text: str) -> list[float]:
        values: list[float] = []
        counter = 0
        while len(values) < self.dimensions:
            digest = hashlib.sha256(f"{counter}:{text}".encode()).digest()
            values.extend((b / 255.0) * 2 - 1 for b in digest)
            counter += 1
        values = values[: self.dimensions]
        norm = math.sqrt(sum(v * v for v in values)) or 1.0
        return [v / norm for v in values]
