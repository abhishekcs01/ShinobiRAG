"""Unit tests for context compressor."""

from shinobirag.core.config import Settings
from shinobirag.domain.models.document import RetrievedChunk
from shinobirag.domain.schemas.metadata import ChunkMetadata, DocumentCategory
from shinobirag.retrieval.context_compressor import ContextCompressor


def _chunk(text: str) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id="c1",
        document_id="d1",
        text=text,
        score=0.9,
        metadata=ChunkMetadata(title="Test", category=DocumentCategory.CHARACTER),
    )


def test_compress_within_budget():
    settings = Settings(context_max_chars=500)
    compressor = ContextCompressor(settings)
    long_text = " ".join(["Sentence about Itachi Uchiha and the clan massacre."] * 20)
    chunks = [_chunk(long_text)]
    result = compressor.compress_chunks("Itachi Uchiha clan", chunks)
    assert len(result) == 1
    assert len(result[0].text) <= 500


def test_short_text_unchanged():
    settings = Settings(context_max_chars=6000)
    compressor = ContextCompressor(settings)
    text = "Itachi Uchiha was a shinobi."
    chunks = [_chunk(text)]
    result = compressor.compress_chunks("Itachi", chunks)
    assert result[0].text == text


def test_multiple_chunks_respect_total_budget():
    settings = Settings(context_max_chars=500)
    compressor = ContextCompressor(settings)
    chunks = [
        _chunk(" ".join(["Naruto Uzumaki is the jinchuriki."] * 15)),
        _chunk(" ".join(["Kurama is the Nine-Tails beast."] * 15)),
    ]
    result = compressor.compress_chunks("Naruto Kurama", chunks)
    total = sum(len(c.text) for c in result)
    assert total <= 500
