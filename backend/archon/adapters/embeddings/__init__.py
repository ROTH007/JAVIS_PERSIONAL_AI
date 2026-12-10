"""Embedding adapters and their factory."""

from archon.adapters.embeddings.fake_embedder import FakeEmbedder
from archon.adapters.embeddings.ollama_embedder import OllamaEmbedder
from archon.core.contracts.embeddings import EmbeddingProvider


def build_embedder(
    provider: str, *, model_id: str, dimensions: int, base_url: str | None
) -> EmbeddingProvider:
    if provider == "ollama":
        return OllamaEmbedder(
            model_id=model_id,
            dimensions=dimensions,
            base_url=base_url or "http://127.0.0.1:11434",
        )
    if provider == "fake":
        return FakeEmbedder(model_id=model_id, dimensions=dimensions)
    raise ValueError(f"no embedding adapter for provider '{provider}'")
