"""Embedding service using Sentence Transformers."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)

BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class EmbeddingService:
    """Lazy-loaded embedding model with L2-normalized vectors for cosine similarity."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model = None
        self._query_cache: dict[str, NDArray[np.float32]] = {}
        self._cache_maxsize = 256

    def _load_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading embedding model: %s", self._settings.embedding_model)
            self._model = SentenceTransformer(self._settings.embedding_model)
        return self._model

    @property
    def dimension(self) -> int:
        model = self._load_model()
        return model.get_sentence_embedding_dimension()

    def _prepare_query(self, query: str) -> str:
        model_name = self._settings.embedding_model.lower()
        if "bge" in model_name:
            return f"{BGE_QUERY_PREFIX}{query}"
        return query

    def encode(self, texts: list[str], batch_size: int = 32) -> NDArray[np.float32]:
        """Encode texts into L2-normalized embedding vectors."""
        if not texts:
            return np.array([], dtype=np.float32).reshape(0, self.dimension)

        model = self._load_model()
        vectors = model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        return np.asarray(vectors, dtype=np.float32)

    def encode_query(self, query: str) -> NDArray[np.float32]:
        """Encode a single query string with in-process caching."""
        prepared = self._prepare_query(query)
        if prepared in self._query_cache:
            return self._query_cache[prepared]

        vector = self.encode([prepared])[0]
        if len(self._query_cache) >= self._cache_maxsize:
            oldest = next(iter(self._query_cache))
            del self._query_cache[oldest]
        self._query_cache[prepared] = vector
        return vector
