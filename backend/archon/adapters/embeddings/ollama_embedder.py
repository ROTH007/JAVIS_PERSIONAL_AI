"""Ollama embedding adapter (POST /api/embed). Phase 1: skeleton only."""

from __future__ import annotations


class OllamaEmbedder:
    def __init__(self, model_id: str, dimensions: int, base_url: str = "http://127.0.0.1:11434"):
        self.model_id = model_id
        self.dimensions = dimensions
        self.base_url = base_url

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("Ollama embeddings arrive with the Knowledge Base phase")
