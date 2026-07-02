"""CLI script to rebuild FAISS and BM25 indexes from existing chunks."""

import sys

from shinobirag.core.config import get_settings
from shinobirag.core.factories import build_ingestion_pipeline
from shinobirag.core.logging import setup_logging


def main() -> int:
    settings = get_settings()
    setup_logging(settings)

    pipeline = build_ingestion_pipeline(settings)
    count = pipeline.rebuild_index_only()
    print(f"Rebuilt indexes with {count} chunks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
