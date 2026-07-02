"""Domain models for documents and chunks."""

from datetime import UTC, datetime
from uuid import uuid4

from pydantic import BaseModel, Field

from shinobirag.domain.schemas.metadata import ChunkMetadata


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Document(BaseModel):
    """A logical document (wiki page or seed entry)."""

    document_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    content: str
    metadata: ChunkMetadata
    created_at: datetime = Field(default_factory=_utc_now)

    @property
    def slug(self) -> str:
        """Filesystem-safe slug derived from title."""
        return (
            self.title.lower()
            .replace(" ", "_")
            .replace("(", "")
            .replace(")", "")
            .replace("'", "")
        )


class Chunk(BaseModel):
    """A text chunk with metadata for vector indexing."""

    chunk_id: str = Field(default_factory=lambda: str(uuid4()))
    document_id: str
    text: str
    chunk_index: int = 0
    metadata: ChunkMetadata

    def to_index_record(self) -> dict:
        """Serialize for FAISS metadata sidecar."""
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "text": self.text,
            "chunk_index": self.chunk_index,
            "metadata": self.metadata.model_dump(),
        }

    @classmethod
    def from_index_record(cls, record: dict) -> "Chunk":
        """Deserialize from FAISS metadata sidecar."""
        metadata = record.get("metadata", {})
        if isinstance(metadata, dict):
            metadata = ChunkMetadata(**metadata)
        return cls(
            chunk_id=record["chunk_id"],
            document_id=record["document_id"],
            text=record["text"],
            chunk_index=record.get("chunk_index", 0),
            metadata=metadata,
        )


class RetrievedChunk(BaseModel):
    """A chunk returned from similarity search."""

    chunk_id: str
    text: str
    score: float
    metadata: ChunkMetadata
    chunk_index: int = 0
    document_id: str = ""

    @classmethod
    def from_chunk(cls, chunk: Chunk, score: float) -> "RetrievedChunk":
        return cls(
            chunk_id=chunk.chunk_id,
            text=chunk.text,
            score=score,
            metadata=chunk.metadata,
            chunk_index=chunk.chunk_index,
            document_id=chunk.document_id,
        )
