"""CLI script to rebuild FAISS and BM25 indexes from existing chunks."""

import sys

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.services.embeddings.service import EmbeddingService
from app.services.ingestion.pipeline import IngestionPipeline
from app.services.vectordb.bm25_store import BM25Store
from app.services.vectordb.faiss_store import FaissVectorStore


def main() -> int:
    settings = get_settings()
    setup_logging(settings)

    pipeline = IngestionPipeline(
        settings=settings,
        embedding_service=EmbeddingService(settings),
        vector_store=FaissVectorStore(settings),
        bm25_store=BM25Store(settings),
    )

    count = pipeline.rebuild_index_only()
    print(f"Rebuilt indexes with {count} chunks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
