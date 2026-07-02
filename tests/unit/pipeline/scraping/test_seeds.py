"""Unit tests for seed loading and metadata validation."""

from pathlib import Path

from shinobirag.domain.schemas.metadata import ChunkMetadata, DataSource, DocumentCategory
from shinobirag.pipeline.scraping.loaders.seed_loader import SeedLoader

SEEDS_PATH = Path(__file__).resolve().parents[4] / "knowledge" / "source" / "seeds"


def test_seed_files_exist():
    assert SEEDS_PATH.is_dir()
    files = list(SEEDS_PATH.glob("*.json"))
    assert len(files) >= 3


def test_seed_loader_loads_all_documents():
    loader = SeedLoader(SEEDS_PATH)
    documents = loader.load_all()
    assert len(documents) >= 10
    assert all(doc.content for doc in documents)
    assert all(doc.metadata.source == DataSource.SEED for doc in documents)


def test_chunk_metadata_validation():
    meta = ChunkMetadata(
        title="Naruto Uzumaki",
        category=DocumentCategory.CHARACTER,
        character="Naruto Uzumaki",
        village="Konohagakure",
        source=DataSource.SEED,
        tags=["hokage", "jinchuriki"],
    )
    assert meta.category == DocumentCategory.CHARACTER
    assert "hokage" in meta.tags


def test_metadata_filter_matching():
    from shinobirag.domain.schemas.metadata import MetadataFilter

    meta = ChunkMetadata(
        title="Itachi Uchiha",
        category=DocumentCategory.CHARACTER,
        character="Itachi Uchiha",
        organization="Akatsuki",
        source=DataSource.SEED,
    )
    assert meta.matches_filter(MetadataFilter(organization="Akatsuki"))
    assert not meta.matches_filter(MetadataFilter(village="Sunagakure"))
