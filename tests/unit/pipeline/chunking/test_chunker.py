"""Unit tests for semantic chunker."""

from shinobirag.core.config import Settings
from shinobirag.domain.models.document import Document
from shinobirag.domain.schemas.metadata import ChunkMetadata
from shinobirag.pipeline.chunking.chunker import TextChunker


def test_short_document_single_chunk():
    chunker = TextChunker(Settings(chunk_size=900, chunk_overlap=150))
    doc = Document(
        title="Test",
        content="Short content.",
        metadata=ChunkMetadata(title="Test"),
    )
    chunks = chunker.chunk_document(doc)
    assert len(chunks) == 1


def test_paragraph_splitting():
    chunker = TextChunker(Settings(chunk_size=200, chunk_overlap=50))
    paragraphs = ["Paragraph one with enough text to consume space."] * 8
    doc = Document(
        title="Long",
        content="\n\n".join(paragraphs),
        metadata=ChunkMetadata(title="Long"),
    )
    chunks = chunker.chunk_document(doc)
    assert len(chunks) >= 2


def test_chunk_metadata_preserved():
    chunker = TextChunker(Settings(chunk_size=900, chunk_overlap=150))
    meta = ChunkMetadata(title="Test", category="character")
    doc = Document(title="Test", content="Content here.", metadata=meta)
    chunks = chunker.chunk_document(doc)
    assert chunks[0].metadata.category.value == "character"
