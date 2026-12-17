"""Embedding provider with sentence-transformers and a lightweight fallback."""

from typing import List

from app.config import settings


class EmbeddingProvider:
    def __init__(self) -> None:
        self.model_name = settings.embedding_model
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed(self, texts: List[str]) -> List[List[float]]:
        try:
            model = self._load()
            return model.encode(texts, normalize_embeddings=True).tolist()
        except Exception:
            # Deterministic fallback: simple character-frequency vector
            return [self._fallback_vector(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self.embed([text])[0]

    @staticmethod
    def _fallback_vector(text: str) -> List[float]:
        import hashlib

        vec = [0.0] * 64
        for ch in text.lower():
            idx = ord(ch) % 64
            vec[idx] += 1.0
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        return [v / norm for v in vec]

    @staticmethod
    def cosine_similarity(a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        na = sum(x * x for x in a) ** 0.5
        nb = sum(y * y for y in b) ** 0.5
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)


embedding_provider = EmbeddingProvider()
