"""Base MediaWiki API scraper for Naruto wikis."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import Document
from shinobirag.domain.schemas.metadata import ChunkMetadata, DataSource, DocumentCategory
from shinobirag.pipeline.cleaning.cleaners import sanitize_text
from shinobirag.pipeline.cleaning.enrichers.content_merger import merge_content
from shinobirag.pipeline.cleaning.enrichers.html_enricher import enrich_from_html
from shinobirag.pipeline.scraping.category_crawler import CategoryCrawler
from shinobirag.pipeline.scraping.category_registry import (
    CATEGORY_MAP,
    CategoryEntry,
    get_registry,
)

logger = get_logger(__name__)


class MediaWikiScraper(ABC):
    """Shared MediaWiki API client with rate limiting."""

    def __init__(
        self,
        api_url: str,
        source: DataSource,
        rate_limit_seconds: float = 0.5,
        timeout: float = 30.0,
        checkpoint_path: Path | None = None,
        capped_max_pages: int = 100,
    ) -> None:
        self._api_url = api_url
        self._source = source
        self._rate_limit = rate_limit_seconds
        self._capped_max_pages = capped_max_pages
        self._client = httpx.Client(timeout=timeout, follow_redirects=True)
        self._crawler = CategoryCrawler(self, checkpoint_path)

    @property
    @abstractmethod
    def base_article_url(self) -> str:
        """Base URL for article pages."""

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def _get(self, params: dict[str, Any]) -> dict[str, Any]:
        import time

        time.sleep(self._rate_limit)
        response = self._client.get(self._api_url, params=params)
        response.raise_for_status()
        data = response.json()
        if "error" in data:
            raise RuntimeError(data["error"].get("info", "MediaWiki API error"))
        return data

    def get_category_members(
        self,
        category: str,
        limit: int = 50,
        cmtype: str = "page",
    ) -> list[str]:
        """List page or subcategory titles in a MediaWiki category."""
        cmtitle = category if category.startswith("Category:") else f"Category:{category}"
        titles: list[str] = []
        continue_token: str | None = None

        while len(titles) < limit:
            params: dict[str, Any] = {
                "action": "query",
                "format": "json",
                "list": "categorymembers",
                "cmtitle": cmtitle,
                "cmlimit": min(50, limit - len(titles)),
                "cmtype": cmtype,
            }
            if continue_token:
                params["cmcontinue"] = continue_token

            data = self._get(params)
            members = data.get("query", {}).get("categorymembers", [])
            for member in members:
                titles.append(member["title"])
                if len(titles) >= limit:
                    break

            continue_token = data.get("continue", {}).get("cmcontinue")
            if not continue_token:
                break

        return titles

    def fetch_page_content(self, title: str) -> tuple[str, list[str], str]:
        """Fetch wikitext, categories, and rendered HTML for a page title."""
        data = self._get(
            {
                "action": "parse",
                "format": "json",
                "page": title,
                "prop": "wikitext|categories|text",
                "disableeditsection": True,
            }
        )
        parse = data.get("parse", {})
        wikitext = parse.get("wikitext", {}).get("*", "")
        html = parse.get("text", {}).get("*", "")
        categories = [c.get("*", "") for c in parse.get("categories", [])]
        return wikitext, categories, html

    def scrape_page(
        self,
        title: str,
        default_category: DocumentCategory = DocumentCategory.GENERAL,
    ) -> Document | None:
        """Scrape a single page with wikitext + HTML enrichment."""
        try:
            wikitext, categories, html = self.fetch_page_content(title)
            if not wikitext.strip() and not html.strip():
                return None

            wikitext_clean = sanitize_text(wikitext) if wikitext.strip() else ""
            infobox_fields, section_summaries = enrich_from_html(html)
            content = merge_content(wikitext_clean, infobox_fields, section_summaries)

            if len(content) < 50:
                return None

            category = self._infer_category(categories, default_category)
            aliases = self._extract_aliases(infobox_fields)

            metadata = ChunkMetadata(
                title=title,
                category=category,
                character=title if category == DocumentCategory.CHARACTER else None,
                clan=self._extract_from_categories(categories, "Clan"),
                village=self._extract_from_categories(categories, "Village"),
                organization=self._extract_from_categories(categories, "Organization"),
                source=self._source,
                url=f"{self.base_article_url}/{quote(title.replace(' ', '_'))}",
                aliases=aliases,
                tags=[c.lower() for c in categories[:10]] + ["html_enriched"],
            )
            return Document(title=title, content=content, metadata=metadata)
        except Exception as exc:
            logger.warning("Failed to scrape page '%s': %s", title, exc)
            return None

    def scrape_pages(
        self,
        titles: list[str],
        default_category: DocumentCategory = DocumentCategory.GENERAL,
    ) -> list[Document]:
        """Scrape a list of page titles into Documents."""
        documents: list[Document] = []
        for title in titles:
            doc = self.scrape_page(title, default_category)
            if doc:
                documents.append(doc)
        return documents

    def scrape_registry(
        self,
        tier: str = "core",
        include_movies: bool = False,
    ) -> list[Document]:
        """Discover and scrape pages from the tiered category registry."""
        entries = get_registry(tier=tier, include_movies=include_movies)
        all_docs: list[Document] = []
        seen_titles: set[str] = set()

        for entry in entries:
            titles = self._crawler.discover_pages(entry, self._capped_max_pages)
            new_titles = [t for t in titles if t not in seen_titles]
            seen_titles.update(new_titles)

            docs = self.scrape_pages(new_titles, default_category=entry.category)
            all_docs.extend(docs)
            logger.info(
                "Scraped %d/%d pages from category '%s'",
                len(docs),
                len(new_titles),
                entry.wiki,
            )

        return all_docs

    def scrape_categories(
        self,
        categories: list[str],
        pages_per_category: int = 20,
    ) -> list[Document]:
        """Legacy: scrape pages from manually specified categories."""
        all_docs: list[Document] = []
        seen_titles: set[str] = set()

        for category in categories:
            default_cat = CATEGORY_MAP.get(category.lower().replace("_", " "), DocumentCategory.GENERAL)
            entry = CategoryEntry(category, default_cat, "capped", max_pages=pages_per_category)
            titles = self._crawler.discover_pages(entry, pages_per_category)
            new_titles = [t for t in titles if t not in seen_titles]
            seen_titles.update(new_titles)

            docs = self.scrape_pages(new_titles, default_category=default_cat)
            all_docs.extend(docs)
            logger.info("Scraped %d pages from category '%s'", len(docs), category)

        return all_docs

    @staticmethod
    def _infer_category(categories: list[str], default: DocumentCategory) -> DocumentCategory:
        lowered = {c.lower() for c in categories}
        for key, cat in CATEGORY_MAP.items():
            if any(key in c for c in lowered):
                return cat
        return default

    @staticmethod
    def _extract_from_categories(categories: list[str], keyword: str) -> str | None:
        pattern = re.compile(rf"{keyword}s?\s*(.+)", re.IGNORECASE)
        for cat in categories:
            match = pattern.search(cat)
            if match:
                return match.group(1).strip()
        return None

    @staticmethod
    def _extract_aliases(infobox_fields: dict[str, str]) -> list[str]:
        aliases: list[str] = []
        for key, value in infobox_fields.items():
            if "alias" in key.lower() and value:
                for part in re.split(r"[,;]", value):
                    part = part.strip()
                    if part:
                        aliases.append(part)
        return aliases


class FandomWikiScraper(MediaWikiScraper):
    """Scraper for naruto.fandom.com."""

    def __init__(
        self,
        rate_limit_seconds: float = 0.5,
        checkpoint_path: Path | None = None,
        capped_max_pages: int = 100,
    ) -> None:
        super().__init__(
            api_url="https://naruto.fandom.com/api.php",
            source=DataSource.FANDOM_WIKI,
            rate_limit_seconds=rate_limit_seconds,
            checkpoint_path=checkpoint_path,
            capped_max_pages=capped_max_pages,
        )

    @property
    def base_article_url(self) -> str:
        return "https://naruto.fandom.com/wiki"
