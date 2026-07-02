"""Unit tests for hybrid RRF fusion."""

from shinobirag.domain.models.document import RetrievedChunk
from shinobirag.domain.schemas.metadata import ChunkMetadata
from shinobirag.retrieval.hybrid_fusion import reciprocal_rank_fusion


def _chunk(chunk_id: str, score: float) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        text=f"text {chunk_id}",
        score=score,
        metadata=ChunkMetadata(title=chunk_id),
        document_id=f"doc-{chunk_id}",
    )


def test_rrf_merges_lists():
    list_a = [_chunk("a", 0.9), _chunk("b", 0.8)]
    list_b = [_chunk("b", 0.7), _chunk("c", 0.6)]
    fused = reciprocal_rank_fusion([list_a, list_b])
    ids = [c.chunk_id for c in fused]
    assert "b" in ids
    assert ids.index("b") < ids.index("c")


def test_rrf_alias_boost():
    chunk = RetrievedChunk(
        chunk_id="jiraiya",
        text="Jiraiya content",
        score=0.5,
        metadata=ChunkMetadata(title="Jiraiya", aliases=["Pervy Sage"]),
        document_id="doc-1",
    )
    other = _chunk("other", 0.9)
    fused = reciprocal_rank_fusion(
        [[other], [chunk]],
        query_terms={"pervy", "sage"},
    )
    jiraiya = next(c for c in fused if c.chunk_id == "jiraiya")
    assert jiraiya.score > 0
