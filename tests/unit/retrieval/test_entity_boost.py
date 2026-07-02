"""Unit tests for entity title boosting."""

from shinobirag.domain.models.document import RetrievedChunk
from shinobirag.domain.schemas.metadata import ChunkMetadata
from shinobirag.retrieval.entity_boost import apply_entity_boost, extract_query_entity


def _chunk(title: str, score: float = 1.0) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=title.lower().replace(" ", "-"),
        text=f"Content about {title}",
        score=score,
        metadata=ChunkMetadata(title=title),
        document_id=f"doc-{title}",
    )


def test_extract_query_entity_who_is():
    assert extract_query_entity("Who is Naruto Uzumaki?") == "Naruto Uzumaki"


def test_entity_boost_promotes_exact_title_match():
    chunks = [
        _chunk("Menma Uzumaki", 7.5),
        _chunk("Naruto Uzumaki", 6.0),
    ]
    boosted = apply_entity_boost("Who is Naruto Uzumaki?", chunks)
    assert boosted[0].metadata.title == "Naruto Uzumaki"
