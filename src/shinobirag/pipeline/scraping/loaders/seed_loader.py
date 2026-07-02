"""Load curated seed documents from JSON files."""

import json
from pathlib import Path

from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import Document
from shinobirag.domain.schemas.metadata import ChunkMetadata, DataSource

logger = get_logger(__name__)


class SeedLoader:
    """Load hand-curated seed files from knowledge/source/seeds/."""

    def __init__(self, seeds_path: Path) -> None:
        self._seeds_path = seeds_path

    def load_all(self) -> list[Document]:
        """Load all JSON seed files."""
        documents: list[Document] = []
        if not self._seeds_path.is_dir():
            logger.warning("Seeds path does not exist: %s", self._seeds_path)
            return documents

        for path in sorted(self._seeds_path.glob("*.json")):
            documents.extend(self.load_file(path))

        logger.info("Loaded %d seed documents from %s", len(documents), self._seeds_path)
        return documents

    def load_file(self, path: Path) -> list[Document]:
        """Load a single seed JSON file."""
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        entries = data.get("entries", data if isinstance(data, list) else [])
        documents: list[Document] = []

        for entry in entries:
            meta_raw = entry.get("metadata", {})
            meta_raw.setdefault("title", entry.get("title", "Untitled"))
            meta_raw["source"] = DataSource.SEED.value
            metadata = ChunkMetadata(**meta_raw)

            documents.append(
                Document(
                    title=entry["title"],
                    content=entry["content"],
                    metadata=metadata,
                )
            )

        return documents
