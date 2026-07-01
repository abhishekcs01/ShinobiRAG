"""Knowledge base validation after index build."""

from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from app.core.config import Settings
from app.core.logging import get_logger
from app.services.vectordb.faiss_store import FaissVectorStore

logger = get_logger(__name__)

_EXPECTED_PATH = Path(__file__).resolve().parents[2] / "data" / "expected_entities.json"


class KBValidator:
    """Verify indexed entities against expected checklist."""

    def __init__(self, settings: Settings, store: FaissVectorStore | None = None) -> None:
        self._settings = settings
        self._store = store or FaissVectorStore(settings)
        self._expected = self._load_expected()

    def _load_expected(self) -> dict[str, list[str]]:
        if not _EXPECTED_PATH.is_file():
            return {}
        with _EXPECTED_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)

    def validate(self) -> dict:
        """Generate validation report from current index."""
        if not self._settings.index_exists:
            return {"index_ready": False, "error": "Index not found"}

        self._store.ensure_loaded()
        records = self._store.list_metadata()

        categories: Counter[str] = Counter()
        indexed_titles: set[str] = set()
        indexed_aliases: set[str] = set()

        for record in records:
            meta = record.get("metadata", {})
            cat = meta.get("category", "general")
            if isinstance(cat, dict):
                cat = cat.get("value", "general")
            categories[str(cat)] += 1

            title = meta.get("title", "")
            if title:
                indexed_titles.add(title.lower())
            for alias in meta.get("aliases", []):
                indexed_aliases.add(str(alias).lower())

        missing: list[dict[str, str]] = []
        total_expected = 0
        found_expected = 0

        for category, entities in self._expected.items():
            for entity in entities:
                total_expected += 1
                entity_lower = entity.lower()
                if entity_lower in indexed_titles or entity_lower in indexed_aliases:
                    found_expected += 1
                else:
                    missing.append({"entity": entity, "category": category})

        coverage = (found_expected / total_expected * 100) if total_expected else 100.0

        return {
            "index_ready": True,
            "total_chunks": len(records),
            "categories": dict(categories),
            "characters_indexed": categories.get("character", 0),
            "jutsu_indexed": categories.get("jutsu", 0),
            "villages_indexed": categories.get("village", 0),
            "organizations_indexed": categories.get("organization", 0),
            "timeline_events_indexed": categories.get("timeline", 0),
            "arcs_indexed": categories.get("arc", 0),
            "tailed_beasts_indexed": categories.get("tailed_beast", 0),
            "missing_important_entities": missing[:50],
            "missing_count": len(missing),
            "expected_count": total_expected,
            "found_count": found_expected,
            "coverage": round(coverage, 1),
            "validated_at": datetime.now(UTC).isoformat(),
        }

    def validate_and_save(self) -> dict:
        """Validate and persist report to disk."""
        report = self.validate()
        if report.get("index_ready"):
            out_path = self._settings.validation_report_path
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

            timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
            archive = out_path.parent / f"kb_validation_{timestamp}.json"
            archive.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
            logger.info("Validation report saved to %s (coverage=%.1f%%)", out_path, report.get("coverage", 0))
        return report
