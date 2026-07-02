"""Build dense and sparse indexes from document chunks."""

from __future__ import annotations

from shinobirag.core.config import Settings
from shinobirag.core.exceptions import IngestionError
from shinobirag.domain.models.document import Chunk
from shinobirag.storage.embeddings.service import EmbeddingService
from shinobirag.storage.sparse.bm25_store import BM25Store
from shinobirag.storage.vector.faiss_store import FaissVectorStore


class IndexBuilder:
    """Embed chunks and build FAISS + BM25 indexes."""

    def __init__(
        self,
        settings: Settings,
        embedding_service: EmbeddingService,
        vector_store: FaissVectorStore,
        bm25_store: BM25Store | None = None,
    ) -> None:
        self._settings = settings
        self._embeddings = embedding_service
        self._vector_store = vector_store
        self._bm25_store = bm25_store

    def build(self, chunks: list[Chunk]) -> int:
        """Embed chunks and persist FAISS + BM25 indexes."""
        if not chunks:
            raise IngestionError("No chunks available to build index.")

        texts = [c.text for c in chunks]
        vectors = self._embeddings.encode(texts)
        self._vector_store.build_index(chunks, vectors)
        bm25 = self._bm25_store or BM25Store(self._settings)
        bm25.build_index(chunks)
        return len(chunks)
