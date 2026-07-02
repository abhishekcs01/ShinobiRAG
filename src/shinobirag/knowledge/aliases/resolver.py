"""Naruto entity alias resolution for ingestion and retrieval."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from shinobirag.core.config import Settings, get_settings
from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import Document
from shinobirag.domain.schemas.metadata import DocumentCategory

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def _load_entities(path: str) -> dict[str, dict]:
    entities_path = Path(path)
    if not entities_path.is_file():
        logger.warning("Entity file not found: %s", entities_path)
        return {}
    with entities_path.open("r", encoding="utf-8") as f:
        return json.load(f)


class AliasResolver:
    """Resolve aliases to canonical entities and enrich documents."""

    def __init__(self, settings: Settings | None = None) -> None:
        settings = settings or get_settings()
        self._entities = _load_entities(str(settings.entity_graph_path))
        self._alias_to_canonical: dict[str, str] = {}
        self._build_alias_index()

    def _build_alias_index(self) -> None:
        for canonical, data in self._entities.items():
            self._alias_to_canonical[canonical.lower()] = canonical
            for alias in data.get("aliases", []):
                self._alias_to_canonical[alias.lower()] = canonical

    def resolve_to_canonical(self, text: str) -> str | None:
        """Return canonical entity name if text matches an alias."""
        lowered = text.strip().lower()
        return self._alias_to_canonical.get(lowered)

    def find_in_text(self, text: str) -> list[str]:
        """Find all canonical entities mentioned in text."""
        found: list[str] = []
        lower_text = text.lower()
        sorted_aliases = sorted(self._alias_to_canonical.keys(), key=len, reverse=True)
        matched_spans: list[tuple[int, int]] = []

        for alias in sorted_aliases:
            pattern = rf"\b{re.escape(alias)}\b"
            for match in re.finditer(pattern, lower_text, flags=re.IGNORECASE):
                start, end = match.span()
                if any(start < e and end > s for s, e in matched_spans):
                    continue
                canonical = self._alias_to_canonical[alias]
                if canonical not in found:
                    found.append(canonical)
                    matched_spans.append((start, end))
        return found

    def get_aliases(self, canonical: str) -> list[str]:
        """Return all aliases for a canonical entity."""
        data = self._entities.get(canonical, {})
        return list(data.get("aliases", []))

    def get_related(self, canonical: str) -> list[str]:
        """Return related terms for query expansion."""
        data = self._entities.get(canonical, {})
        return list(data.get("related", []))

    def get_category(self, canonical: str) -> str | None:
        data = self._entities.get(canonical, {})
        return data.get("category")

    def enrich_document(self, document: Document) -> Document:
        """Inject alias text and metadata before chunking."""
        canonicals = self.find_in_text(document.title)
        if not canonicals:
            resolved = self.resolve_to_canonical(document.title)
            if resolved:
                canonicals = [resolved]

        all_aliases: list[str] = []
        for canonical in canonicals:
            all_aliases.extend(self.get_aliases(canonical))

        title_aliases = self.get_aliases(document.title) if document.title in self._entities else []
        combined_aliases = list(
            dict.fromkeys(document.metadata.aliases + all_aliases + title_aliases)
        )

        prefix = ""
        if combined_aliases:
            prefix = f"Also known as: {', '.join(combined_aliases)}.\n\n"

        enriched_content = prefix + document.content
        new_tags = list(dict.fromkeys(document.metadata.tags + [a.lower() for a in combined_aliases]))

        new_metadata = document.metadata.model_copy(
            update={"aliases": combined_aliases, "tags": new_tags}
        )

        if not new_metadata.character and canonicals:
            cat = self.get_category(canonicals[0])
            if cat == DocumentCategory.CHARACTER.value:
                new_metadata = new_metadata.model_copy(update={"character": canonicals[0]})

        return Document(
            document_id=document.document_id,
            title=document.title,
            content=enriched_content,
            metadata=new_metadata,
            created_at=document.created_at,
        )

    def flat_alias_map(self) -> dict[str, str]:
        """Return flat alias -> canonical map for backward compatibility."""
        return dict(self._alias_to_canonical)
