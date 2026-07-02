"""Cross-encoder reranking for retrieved chunks."""

from __future__ import annotations

from shinobirag.core.config import Settings
from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import RetrievedChunk

logger = get_logger(__name__)


class RerankerService:
    """Optional cross-encoder reranker with graceful fallback."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model = None
        self._available: bool | None = None

    def _load_model(self) -> bool:
        if self._available is False:
            return False
        if self._model is not None:
            return True

        if not self._settings.enable_reranker:
            self._available = False
            return False

        try:
            from sentence_transformers import CrossEncoder

            logger.info("Loading reranker model: %s", self._settings.reranker_model)
            self._model = CrossEncoder(self._settings.reranker_model)
            self._available = True
            return True
        except Exception as exc:
            logger.warning("Reranker unavailable, using FAISS order: %s", exc)
            self._available = False
            return False

    @property
    def is_enabled(self) -> bool:
        return self._settings.enable_reranker and self._load_model()

    def rerank(self, query: str, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        """Rerank chunks by cross-encoder relevance scores."""
        if not chunks:
            return []

        if not self._load_model():
            return chunks

        assert self._model is not None
        pairs = [(query, chunk.text) for chunk in chunks]
        scores = self._model.predict(pairs, batch_size=16)

        reranked: list[RetrievedChunk] = []
        for chunk, score in zip(chunks, scores, strict=True):
            updated = chunk.model_copy(update={"score": float(score)})
            reranked.append(updated)

        reranked.sort(key=lambda c: c.score, reverse=True)
        return reranked
