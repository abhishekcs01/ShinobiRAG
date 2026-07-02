"""Unit tests for alias resolver."""

from shinobirag.domain.models.document import Document
from shinobirag.domain.schemas.metadata import ChunkMetadata, DocumentCategory
from shinobirag.knowledge.aliases.resolver import AliasResolver


def test_resolve_pervy_sage():
    resolver = AliasResolver()
    assert resolver.resolve_to_canonical("Pervy Sage") == "Jiraiya"


def test_resolve_kyubi():
    resolver = AliasResolver()
    assert resolver.resolve_to_canonical("Kyubi") == "Kurama"


def test_find_in_text():
    resolver = AliasResolver()
    found = resolver.find_in_text("Who is the Pervy Sage?")
    assert "Jiraiya" in found


def test_get_related():
    resolver = AliasResolver()
    related = resolver.get_related("Jiraiya")
    assert "Naruto Uzumaki" in related


def test_enrich_document():
    resolver = AliasResolver()
    doc = Document(
        title="Jiraiya",
        content="Jiraiya was a legendary shinobi.",
        metadata=ChunkMetadata(title="Jiraiya", category=DocumentCategory.CHARACTER),
    )
    enriched = resolver.enrich_document(doc)
    assert "Also known as:" in enriched.content
    assert "Pervy Sage" in enriched.metadata.aliases
