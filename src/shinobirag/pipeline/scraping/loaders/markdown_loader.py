"""Load curated Markdown files with YAML frontmatter."""

from __future__ import annotations

import re
from pathlib import Path

from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import Document
from shinobirag.domain.schemas.metadata import ChunkMetadata, DataSource, DocumentCategory

logger = get_logger(__name__)

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)


def _parse_frontmatter(raw: str) -> tuple[dict[str, str | list[str]], str]:
    match = FRONTMATTER_RE.match(raw)
    if not match:
        return {}, raw

    fm_block, body = match.group(1), match.group(2)
    metadata: dict[str, str | list[str]] = {}
    for line in fm_block.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key in ("aliases", "tags") and value.startswith("["):
            items = re.findall(r'["\']([^"\']+)["\']', value)
            metadata[key] = items
        elif key in ("aliases", "tags"):
            metadata[key] = [v.strip() for v in value.split(",") if v.strip()]
        else:
            metadata[key] = value
    return metadata, body.strip()


class MarkdownLoader:
    """Load documents from knowledge/source/markdown/**/*.md."""

    def __init__(self, markdown_path: Path) -> None:
        self._path = markdown_path

    def load_all(self) -> list[Document]:
        if not self._path.is_dir():
            logger.info("Markdown path does not exist: %s", self._path)
            return []

        documents: list[Document] = []
        for path in sorted(self._path.rglob("*.md")):
            try:
                doc = self._load_file(path)
                if doc:
                    documents.append(doc)
            except Exception as exc:
                logger.warning("Failed to load markdown %s: %s", path, exc)

        logger.info("Loaded %d markdown documents", len(documents))
        return documents

    def _load_file(self, path: Path) -> Document | None:
        raw = path.read_text(encoding="utf-8")
        fm, body = _parse_frontmatter(raw)
        if not body.strip():
            return None

        title = str(fm.get("title", path.stem.replace("_", " ")))
        category_str = str(fm.get("category", "general"))
        try:
            category = DocumentCategory(category_str)
        except ValueError:
            category = DocumentCategory.GENERAL

        aliases = fm.get("aliases", [])
        tags = fm.get("tags", [])
        if isinstance(aliases, str):
            aliases = [aliases]
        if isinstance(tags, str):
            tags = [tags]

        metadata = ChunkMetadata(
            title=title,
            category=category,
            character=str(fm["character"]) if fm.get("character") else None,
            clan=str(fm["clan"]) if fm.get("clan") else None,
            village=str(fm["village"]) if fm.get("village") else None,
            organization=str(fm["organization"]) if fm.get("organization") else None,
            arc=str(fm["arc"]) if fm.get("arc") else None,
            source=DataSource.SEED,
            aliases=list(aliases),
            tags=list(tags) + ["markdown"],
        )
        return Document(title=title, content=body, metadata=metadata)
