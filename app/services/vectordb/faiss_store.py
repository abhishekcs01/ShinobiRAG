"""FAISS vector store with JSONL metadata sidecar."""

from __future__ import annotations

import json

import faiss
import numpy as np
from numpy.typing import NDArray

from app.core.config import Settings
from app.core.exceptions import IndexNotFoundError
from app.core.logging import get_logger
from app.models.document import Chunk
from app.schemas.metadata import MetadataFilter

logger = get_logger(__name__)


class FaissVectorStore:
    """FAISS IndexFlatIP backed store with per-chunk metadata."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._index: faiss.Index | None = None
        self._chunks: list[Chunk] = []

    @property
    def is_loaded(self) -> bool:
        return self._index is not None and len(self._chunks) > 0

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)

    def build_index(self, chunks: list[Chunk], vectors: NDArray[np.float32]) -> None:
        """Build and persist FAISS index from chunks and precomputed vectors."""
        if not chunks:
            raise ValueError("Cannot build index from empty chunk list")

        if vectors.shape[0] != len(chunks):
            raise ValueError("Vector count must match chunk count")

        dimension = vectors.shape[1]
        index = faiss.IndexFlatIP(dimension)
        index.add(vectors)

        self._index = index
        self._chunks = chunks
        self._persist(index, chunks)
        logger.info("Built FAISS index with %d chunks (dim=%d)", len(chunks), dimension)

    def _persist(self, index: faiss.Index, chunks: list[Chunk]) -> None:
        index_path = self._settings.faiss_index_path
        meta_path = self._settings.metadata_path
        index_path.parent.mkdir(parents=True, exist_ok=True)

        faiss.write_index(index, str(index_path))
        with meta_path.open("w", encoding="utf-8") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk.to_index_record(), ensure_ascii=False) + "\n")

    def load(self) -> None:
        """Load index and metadata from disk."""
        index_path = self._settings.faiss_index_path
        meta_path = self._settings.metadata_path

        if not index_path.is_file() or not meta_path.is_file():
            raise IndexNotFoundError()

        self._index = faiss.read_index(str(index_path))
        self._chunks = []
        with meta_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    self._chunks.append(Chunk.from_index_record(json.loads(line)))

        logger.info("Loaded FAISS index with %d chunks", len(self._chunks))

    def ensure_loaded(self) -> None:
        if not self.is_loaded:
            if self._settings.index_exists:
                self.load()
            else:
                raise IndexNotFoundError()

    def search(
        self,
        query_vector: NDArray[np.float32],
        top_k: int,
        filters: MetadataFilter | None = None,
    ) -> list[tuple[Chunk, float]]:
        """Search for similar chunks; apply metadata filters via post-filtering."""
        self.ensure_loaded()
        assert self._index is not None

        fetch_k = top_k * 3 if filters and not filters.is_empty() else top_k
        fetch_k = min(fetch_k, len(self._chunks))

        query = np.asarray([query_vector], dtype=np.float32)
        scores, indices = self._index.search(query, fetch_k)

        results: list[tuple[Chunk, float]] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            chunk = self._chunks[idx]
            if filters and not filters.is_empty() and not chunk.metadata.matches_filter(filters):
                continue
            results.append((chunk, float(score)))
            if len(results) >= top_k:
                break

        return results

    def list_metadata(self) -> list[dict]:
        """Return all chunk metadata records."""
        if not self.is_loaded and self._settings.index_exists:
            self.load()
        return [c.to_index_record() for c in self._chunks]

    def unique_values(self, field: str) -> list[str]:
        """Return sorted unique values for a metadata field."""
        records = self.list_metadata()
        values: set[str] = set()
        for record in records:
            meta = record.get("metadata", {})
            val = meta.get(field)
            if val:
                values.add(str(val))
            for tag in meta.get("tags", []):
                if field == "tags":
                    values.add(tag)
        return sorted(values)

    def paginate(self, offset: int = 0, limit: int = 20) -> tuple[list[dict], int]:
        """Return paginated chunk records."""
        records = self.list_metadata()
        total = len(records)
        return records[offset : offset + limit], total
