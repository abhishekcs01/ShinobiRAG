"""Category discovery with subcategory recursion and checkpointing."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from shinobirag.core.logging import get_logger
from shinobirag.pipeline.scraping.category_registry import (
    TIER_CAPPED,
    TIER_FULL,
    CategoryEntry,
    should_skip_category,
)

logger = get_logger(__name__)

MAX_SUBCATEGORY_DEPTH = 2


class CategoryCrawler:
    """Discover wiki page titles from category trees via MediaWiki API."""

    def __init__(self, scraper: Any, checkpoint_path: Path | None = None) -> None:
        self._scraper = scraper
        self._checkpoint_path = checkpoint_path
        self._state: dict[str, Any] = self._load_checkpoint()

    def _load_checkpoint(self) -> dict[str, Any]:
        if self._checkpoint_path and self._checkpoint_path.is_file():
            try:
                return json.loads(self._checkpoint_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning("Could not load crawl checkpoint: %s", exc)
        return {"completed_categories": [], "discovered_titles": {}}

    def _save_checkpoint(self) -> None:
        if not self._checkpoint_path:
            return
        self._checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        self._checkpoint_path.write_text(
            json.dumps(self._state, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def discover_pages(
        self,
        entry: CategoryEntry,
        capped_max_pages: int = 100,
    ) -> list[str]:
        """Discover page titles for a registry entry."""
        cache_key = entry.wiki
        if cache_key in self._state.get("discovered_titles", {}):
            cached = self._state["discovered_titles"][cache_key]
            logger.info(
                "Using cached discovery for category '%s' (%d pages)",
                entry.wiki,
                len(cached),
            )
            return cached

        max_pages: int | None = None
        if entry.tier == TIER_CAPPED:
            max_pages = entry.max_pages or capped_max_pages

        titles: list[str] = []
        seen: set[str] = set()

        def add_titles(new_titles: list[str]) -> None:
            for title in new_titles:
                if title not in seen:
                    seen.add(title)
                    titles.append(title)
                    if max_pages is not None and len(titles) >= max_pages:
                        return

        recurse = entry.tier == TIER_FULL
        self._collect_from_category(entry.wiki, add_titles, depth=0, max_pages=max_pages, recurse=recurse)

        self._state.setdefault("discovered_titles", {})[cache_key] = titles
        self._state.setdefault("completed_categories", [])
        if cache_key not in self._state["completed_categories"]:
            self._state["completed_categories"].append(cache_key)
        self._save_checkpoint()

        logger.info(
            "Discovered %d pages for category '%s' (tier=%s)",
            len(titles),
            entry.wiki,
            entry.tier,
        )
        return titles

    def _collect_from_category(
        self,
        category: str,
        add_titles: Callable[[list[str]], None],
        depth: int,
        max_pages: int | None,
        recurse: bool,
    ) -> None:
        if should_skip_category(category):
            return

        wiki_category = category if category.startswith("Category:") else f"Category:{category}"
        fetch_limit = max_pages if max_pages is not None else 10_000

        page_titles = self._scraper.get_category_members(
            wiki_category, limit=fetch_limit, cmtype="page"
        )
        add_titles(page_titles)
        if max_pages is not None and len(page_titles) >= max_pages:
            return

        if not recurse or depth >= MAX_SUBCATEGORY_DEPTH:
            return

        subcats = self._scraper.get_category_members(wiki_category, limit=100, cmtype="subcat")
        for subcat in subcats:
            subcat_name = subcat.replace("Category:", "")
            if should_skip_category(subcat_name):
                continue
            self._collect_from_category(subcat_name, add_titles, depth + 1, max_pages, recurse)
