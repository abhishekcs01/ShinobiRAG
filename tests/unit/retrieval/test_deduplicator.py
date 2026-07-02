"""Unit tests for chunk deduplicator."""

from shinobirag.domain.models.document import RetrievedChunk
from shinobirag.domain.schemas.metadata import ChunkMetadata, DocumentCategory
from shinobirag.retrieval.deduplicator import ChunkDeduplicator


def _chunk(doc_id: str, text: str, score: float, title: str = "Test") -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=f"chunk-{doc_id}-{score}",
        document_id=doc_id,
        text=text,
        score=score,
        metadata=ChunkMetadata(title=title, category=DocumentCategory.CHARACTER),
    )


def test_dedup_by_document_keeps_highest_score():
    dedup = ChunkDeduplicator()
    chunks = [
        _chunk("doc1", "Itachi was a shinobi of Konoha.", 0.5),
        _chunk("doc1", "Itachi was an ANBU captain.", 0.8),
    ]
    result, removed = dedup.deduplicate(chunks)
    assert len(result) == 1
    assert result[0].score == 0.8
    assert removed == 1


def test_near_duplicate_removal():
    dedup = ChunkDeduplicator()
    text = "Itachi Uchiha was a prodigy of the Uchiha clan in Konohagakure."
    chunks = [
        _chunk("doc1", text, 0.9),
        _chunk("doc2", text, 0.7),
    ]
    result, removed = dedup.deduplicate(chunks)
    assert len(result) == 1
    assert removed == 1


def test_distinct_chunks_preserved():
    dedup = ChunkDeduplicator()
    chunks = [
        _chunk("doc1", "Itachi Uchiha slaughtered his clan.", 0.9, "Itachi"),
        _chunk("doc2", "Danzo Shimura ordered the massacre.", 0.8, "Danzo"),
        _chunk("doc3", "The Uchiha clan planned a coup.", 0.7, "Uchiha Clan"),
    ]
    result, removed = dedup.deduplicate(chunks)
    assert len(result) == 3
    assert removed == 0
