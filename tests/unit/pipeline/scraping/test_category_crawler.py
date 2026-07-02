"""Unit tests for category crawler."""

from unittest.mock import MagicMock

from shinobirag.domain.schemas.metadata import DocumentCategory
from shinobirag.pipeline.scraping.category_crawler import CategoryCrawler
from shinobirag.pipeline.scraping.category_registry import TIER_FULL, CategoryEntry


def test_discover_pages_pagination():
    scraper = MagicMock()
    scraper.get_category_members.side_effect = [
        ["Naruto Uzumaki", "Sasuke Uchiha"],
        [],
    ]
    crawler = CategoryCrawler(scraper, checkpoint_path=None)
    entry = CategoryEntry("Characters", DocumentCategory.CHARACTER, TIER_FULL)
    titles = crawler.discover_pages(entry)
    assert "Naruto Uzumaki" in titles
    assert "Sasuke Uchiha" in titles


def test_discover_skips_maintenance_categories():
    scraper = MagicMock()
    scraper.get_category_members.return_value = ["Valid Page"]
    crawler = CategoryCrawler(scraper, checkpoint_path=None)
    entry = CategoryEntry("Candidates_for_deletion", DocumentCategory.GENERAL, TIER_FULL)
    titles = crawler.discover_pages(entry)
    assert titles == []
