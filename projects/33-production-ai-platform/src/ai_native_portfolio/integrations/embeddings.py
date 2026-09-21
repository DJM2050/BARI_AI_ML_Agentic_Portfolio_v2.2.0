from __future__ import annotations

from dataclasses import dataclass
from hashlib import blake2b
from math import sqrt
from typing import Protocol
import re

_TOKEN = re.compile(r"[A-Za-z0-9_]+")


class EmbeddingProvider(Protocol):
    dimensions: int
    def embed(self, texts: list[str]) -> list[list[float]]: ...


@dataclass
class HashEmbeddingProvider:
    """Deterministic local fallback for tests and offline demos.

    It is not a semantic model; production deployments should use a validated
    embedding model or provider via SentenceTransformerEmbeddingProvider or a
    dedicated embedding service.
    """
    dimensions: int = 128

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        for token in _TOKEN.findall(text.lower()):
            digest = blake2b(token.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign
        norm = sqrt(sum(x * x for x in vec))
        return [x / norm for x in vec] if norm else vec

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]


class SentenceTransformerEmbeddingProvider:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", *, normalize: bool = True) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:  # pragma: no cover - optional production dependency
            raise RuntimeError("Install the 'rag' optional dependencies to use sentence-transformers") from exc
        self._model = SentenceTransformer(model_name)
        self.normalize = normalize
        dims = self._model.get_sentence_embedding_dimension()
        self.dimensions = int(dims) if dims else 0

    def embed(self, texts: list[str]) -> list[list[float]]:
        values = self._model.encode(texts, normalize_embeddings=self.normalize)
        return [list(map(float, row)) for row in values]
