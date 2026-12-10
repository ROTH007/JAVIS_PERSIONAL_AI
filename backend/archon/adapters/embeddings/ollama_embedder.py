"""Local embeddings through the official `ollama` client."""

from typing import Any

import httpx
import ollama

from archon.adapters.llm.ollama_errors import translated_errors
from archon.core.contracts.errors import InvalidOutput


class OllamaEmbedder:
    def __init__(
        self,
        *,
        model_id: str,
        dimensions: int,
        base_url: str,
        timeout_s: float = 120,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.model_id = model_id
        self.dimensions = dimensions
        self.base_url = base_url
        extra: dict[str, Any] = {"trust_env": False}
        if transport is not None:
            extra["transport"] = transport
        self._client = ollama.Client(host=base_url, timeout=timeout_s, **extra)

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        with translated_errors():
            response = self._client.embed(model=self.model_id, input=texts)
        vectors = [list(v) for v in response.embeddings]
        if len(vectors) != len(texts) or any(len(v) != self.dimensions for v in vectors):
            raise InvalidOutput(
                f"expected {len(texts)} vectors of {self.dimensions} dimensions "
                f"from '{self.model_id}'"
            )
        return vectors
