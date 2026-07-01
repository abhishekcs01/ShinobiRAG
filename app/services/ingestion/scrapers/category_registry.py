"""Declarative registry of Fandom wiki categories for tiered crawling."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.schemas.metadata import DocumentCategory

TIER_FULL = "full"
TIER_CAPPED = "capped"
CrawlTier = Literal["full", "capped"]

SKIP_CATEGORY_PATTERNS = frozenset(
    {
        "candidates_for_deletion",
        "stub",
        "articles_needing_cleanup",
        "pages_with_broken_file_links",
        "disambiguation",
        "redirects",
        "maintenance",
        "templates",
        "images",
        "files",
    }
)


@dataclass(frozen=True)
class CategoryEntry:
    """A wiki category mapped to a document category and crawl tier."""

    wiki: str
    category: DocumentCategory
    tier: CrawlTier = TIER_FULL
    max_pages: int | None = None


CORE_REGISTRY: list[CategoryEntry] = [
    CategoryEntry("Characters", DocumentCategory.CHARACTER, TIER_FULL),
    CategoryEntry("Jutsu", DocumentCategory.JUTSU, TIER_FULL),
    CategoryEntry("Story_Arcs", DocumentCategory.ARC, TIER_FULL),
    CategoryEntry("Organizations", DocumentCategory.ORGANIZATION, TIER_FULL),
    CategoryEntry("Clans", DocumentCategory.CLAN, TIER_FULL),
    CategoryEntry("Villages", DocumentCategory.VILLAGE, TIER_FULL),
    CategoryEntry("Tailed_Beasts", DocumentCategory.TAILED_BEAST, TIER_FULL),
    CategoryEntry("Akatsuki", DocumentCategory.ORGANIZATION, TIER_FULL),
]

EXTENDED_REGISTRY: list[CategoryEntry] = [
    CategoryEntry("Kage", DocumentCategory.KAGE, TIER_FULL),
    CategoryEntry("Battles", DocumentCategory.BATTLE, TIER_FULL),
    CategoryEntry("Events", DocumentCategory.TIMELINE, TIER_FULL),
    CategoryEntry("Kekkei_Genkai", DocumentCategory.KEKKEI_GENKAI, TIER_FULL),
    CategoryEntry("Summoning", DocumentCategory.SUMMONING, TIER_FULL),
    CategoryEntry("Weapons", DocumentCategory.WEAPON, TIER_FULL),
    CategoryEntry("Nature_Transformations", DocumentCategory.NATURE_TRANSFORMATION, TIER_FULL),
    CategoryEntry("Relationships", DocumentCategory.RELATIONSHIP, TIER_FULL),
    CategoryEntry("Titles", DocumentCategory.TITLE_ALIAS, TIER_FULL),
    CategoryEntry("Episodes", DocumentCategory.EPISODE, TIER_CAPPED, max_pages=100),
    CategoryEntry("Movies", DocumentCategory.MOVIE, TIER_CAPPED, max_pages=20),
]

CATEGORY_MAP: dict[str, DocumentCategory] = {
    "characters": DocumentCategory.CHARACTER,
    "jutsu": DocumentCategory.JUTSU,
    "story arcs": DocumentCategory.ARC,
    "clans": DocumentCategory.CLAN,
    "villages": DocumentCategory.VILLAGE,
    "organizations": DocumentCategory.ORGANIZATION,
    "tailed beasts": DocumentCategory.TAILED_BEAST,
    "akatsuki": DocumentCategory.ORGANIZATION,
    "kage": DocumentCategory.KAGE,
    "battles": DocumentCategory.BATTLE,
    "events": DocumentCategory.TIMELINE,
    "kekkei genkai": DocumentCategory.KEKKEI_GENKAI,
    "summoning": DocumentCategory.SUMMONING,
    "weapons": DocumentCategory.WEAPON,
    "nature transformations": DocumentCategory.NATURE_TRANSFORMATION,
    "relationships": DocumentCategory.RELATIONSHIP,
    "titles": DocumentCategory.TITLE_ALIAS,
    "episodes": DocumentCategory.EPISODE,
    "movies": DocumentCategory.MOVIE,
}


def get_registry(tier: str = "core", include_movies: bool = False) -> list[CategoryEntry]:
    """Return category entries for the requested crawl tier."""
    entries = list(CORE_REGISTRY)
    if tier == "all":
        entries.extend(EXTENDED_REGISTRY)
    if not include_movies:
        entries = [e for e in entries if e.category != DocumentCategory.MOVIE]
    return entries


def should_skip_category(category_name: str) -> bool:
    """Return True for maintenance/noise wiki categories."""
    lowered = category_name.lower().replace("_", " ")
    normalized = category_name.lower()
    for pattern in SKIP_CATEGORY_PATTERNS:
        if pattern in lowered or pattern.replace("_", " ") in lowered or pattern in normalized:
            return True
    return False
