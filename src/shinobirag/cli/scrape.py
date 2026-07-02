"""CLI script to scrape Naruto wiki sources."""

import argparse
import sys

from shinobirag.core.config import get_settings
from shinobirag.core.factories import build_scrape_pipeline
from shinobirag.core.logging import setup_logging


def main() -> int:
    parser = argparse.ArgumentParser(description="Scrape Naruto wiki sources")
    parser.add_argument(
        "--source",
        choices=["fandom", "narutopedia", "all"],
        default="fandom",
    )
    parser.add_argument(
        "--tier",
        choices=["core", "all"],
        default="core",
        help="Crawl tier when not using --categories",
    )
    parser.add_argument(
        "--categories",
        default=None,
        help="Comma-separated wiki categories (overrides --tier)",
    )
    parser.add_argument("--pages-per-category", type=int, default=20)
    parser.add_argument("--include-movies", action="store_true")
    args = parser.parse_args()

    settings = get_settings()
    setup_logging(settings)

    pipeline = build_scrape_pipeline(settings)

    categories = None
    if args.categories:
        categories = [c.strip() for c in args.categories.split(",") if c.strip()]

    docs = pipeline.scrape(
        source=args.source,
        categories=categories,
        pages_per_category=args.pages_per_category,
        tier=args.tier,
        include_movies=args.include_movies,
    )
    cleaned = pipeline.clean_and_normalize(docs)
    enriched = pipeline.enrich_aliases(cleaned)
    pipeline.save_processed(enriched)
    print(f"Scraped and saved {len(enriched)} documents")
    return 0


if __name__ == "__main__":
    sys.exit(main())
