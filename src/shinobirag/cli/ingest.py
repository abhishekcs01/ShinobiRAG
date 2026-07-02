"""CLI script to run full ingestion from seeds and/or processed data."""

import argparse
import sys

from shinobirag.core.config import get_settings
from shinobirag.core.factories import build_ingestion_pipeline
from shinobirag.core.logging import setup_logging


def main() -> int:
    parser = argparse.ArgumentParser(description="Run ShinobiRAG ingestion pipeline")
    parser.add_argument("--no-seeds", action="store_true", help="Skip seed files")
    parser.add_argument("--no-markdown", action="store_true", help="Skip markdown files")
    parser.add_argument(
        "--scrape-source",
        choices=["none", "fandom", "narutopedia", "all"],
        default="none",
    )
    parser.add_argument(
        "--tier",
        choices=["core", "all"],
        default="core",
        help="Crawl tier: core (Characters,Jutsu,Arcs,Orgs,Clans,Villages,Beasts,Akatsuki) or all",
    )
    parser.add_argument(
        "--include-movies",
        action="store_true",
        help="Include capped Movies category crawl",
    )
    parser.add_argument(
        "--categories",
        default=None,
        help="Manual category override (comma-separated). If set, ignores --tier.",
    )
    parser.add_argument(
        "--pages-per-category",
        type=int,
        default=20,
        help="Max pages per category when using --categories override",
    )
    parser.add_argument("--no-validation", action="store_true", help="Skip KB validation report")
    parser.add_argument(
        "--from-processed-only",
        action="store_true",
        help="Rebuild index from all on-disk documents (seeds, markdown, processed) without scraping",
    )
    args = parser.parse_args()

    settings = get_settings()
    setup_logging(settings)

    pipeline = build_ingestion_pipeline(settings)

    if args.from_processed_only:
        stats = pipeline.rebuild_from_processed(
            include_seeds=not args.no_seeds,
            include_markdown=not args.no_markdown,
            run_validation=not args.no_validation,
        )
        print(f"Rebuild complete: {stats}")
        return 0

    categories = None
    if args.categories:
        categories = [c.strip() for c in args.categories.split(",") if c.strip()]

    stats = pipeline.run_full_pipeline(
        include_seeds=not args.no_seeds,
        include_markdown=not args.no_markdown,
        scrape_source=args.scrape_source,
        categories=categories,
        pages_per_category=args.pages_per_category,
        tier=args.tier,
        include_movies=args.include_movies,
        run_validation=not args.no_validation,
    )
    print(f"Ingestion complete: {stats}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
