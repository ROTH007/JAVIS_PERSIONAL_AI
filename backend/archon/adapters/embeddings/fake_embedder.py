"""Deterministic fake: hash -> vector of the configured size. No semantic meaning."""

import hashlib


class FakeEmbedder:
    def __init__(self, *, model_id: str = "fake-embed", dimensions: int = 1024) -> None:
        self.model_id = model_id
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in texts]

    def _vector(self, text: str) -> list[float]:
        raw = hashlib.shake_256(text.encode("utf-8")).digest(self.dimensions)
        return [byte / 127.5 - 1.0 for byte in raw]
