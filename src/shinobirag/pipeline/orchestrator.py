"""End-to-end ingestion pipeline."""

from __future__ import annotations

import json
import re

from shinobirag.core.config import Settings
from shinobirag.core.exceptions import IngestionError
from shinobirag.core.logging import get_logger
from shinobirag.domain.models.document import Chunk, Document
from shinobirag.domain.schemas.metadata import DataSource
from shinobirag.pipeline.chunking.chunker import TextChunker
from shinobirag.pipeline.cleaning.cleaners import normalize_title, sanitize_text
from shinobirag.pipeline.embedding.index_builder import IndexBuilder
from shinobirag.pipeline.scraping.base import FandomWikiScraper
from shinobirag.pipeline.scraping.loaders.markdown_loader import MarkdownLoader
from shinobirag.pipeline.scraping.loaders.seed_loader import SeedLoader
from shinobirag.pipeline.validation.kb_validator import KBValidator
from shinobirag.knowledge.aliases.resolver import AliasResolver
from shinobirag.storage.embeddings.service import EmbeddingService
from shinobirag.storage.sparse.bm25_store import BM25Store
from shinobirag.storage.vector.faiss_store import FaissVectorStore

logger = get_logger(__name__)


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


class IngestionPipeline:
    """Orchestrates scrape → clean → enrich → chunk → embed → index."""

    def __init__(
        self,
        settings: Settings,
        embedding_service: EmbeddingService | None = None,
        vector_store: FaissVectorStore | None = None,
        bm25_store: BM25Store | None = None,
    ) -> None:
        self._settings = settings
        self._embeddings = embedding_service
        self._vector_store = vector_store
        self._bm25_store = bm25_store
        self._chunker = TextChunker(settings)
        self._seed_loader = SeedLoader(settings.seeds_path)
        self._markdown_loader = MarkdownLoader(settings.markdown_path)
        self._alias_resolver = AliasResolver()
        self._validator = KBValidator(settings)

    def load_seeds(self) -> list[Document]:
        """Load curated seed documents."""
        return self._seed_loader.load_all()

    def load_markdown(self) -> list[Document]:
        """Load curated markdown documents."""
        return self._markdown_loader.load_all()

    def scrape(
        self,
        source: str = "fandom",
        categories: list[str] | None = None,
        pages_per_category: int = 20,
        tier: str = "core",
        include_movies: bool | None = None,
    ) -> list[Document]:
        """Scrape wiki sources and save raw documents."""
        include_movies = (
            include_movies if include_movies is not None else self._settings.crawl_include_movies
        )
        documents: list[Document] = []

        if source in ("fandom", "all", "narutopedia"):
            with FandomWikiScraper(
                rate_limit_seconds=self._settings.crawl_rate_limit_seconds,
                checkpoint_path=self._settings.crawl_checkpoint_path,
                capped_max_pages=self._settings.crawl_capped_max_pages,
            ) as scraper:
                if categories:
                    documents.extend(scraper.scrape_categories(categories, pages_per_category))
                else:
                    documents.extend(
                        scraper.scrape_registry(tier=tier, include_movies=include_movies)
                    )

        self._save_raw(documents, source)
        return documents

    def _save_raw(self, documents: list[Document], source: str) -> None:
        out_dir = self._settings.raw_path / source
        out_dir.mkdir(parents=True, exist_ok=True)
        for doc in documents:
            path = out_dir / f"{doc.slug}.json"
            path.write_text(doc.model_dump_json(indent=2), encoding="utf-8")

    def clean_and_normalize(self, documents: list[Document]) -> list[Document]:
        """Clean text and deduplicate by normalized title (seeds win conflicts)."""
        seen: dict[str, Document] = {}
        for doc in documents:
            cleaned_content = sanitize_text(doc.content)
            if len(cleaned_content) < 50:
                continue
            key = normalize_title(doc.title)
            cleaned_doc = Document(
                document_id=doc.document_id,
                title=doc.title,
                content=cleaned_content,
                metadata=doc.metadata,
                created_at=doc.created_at,
            )
            if key not in seen:
                seen[key] = cleaned_doc
                continue

            existing = seen[key]
            if (
                cleaned_doc.metadata.source == DataSource.SEED
                and existing.metadata.source != DataSource.SEED
            ):
                seen[key] = cleaned_doc
            elif cleaned_doc.metadata.source == existing.metadata.source and len(
                cleaned_content
            ) > len(existing.content):
                seen[key] = cleaned_doc
            elif (
                cleaned_doc.metadata.source != DataSource.SEED
                and existing.metadata.source == DataSource.SEED
            ):
                continue
            elif len(cleaned_content) > len(existing.content):
                seen[key] = cleaned_doc
        return list(seen.values())

    def deduplicate_documents(self, documents: list[Document], threshold: float = 0.85) -> list[Document]:
        """Remove near-duplicate documents by content similarity."""
        unique: list[Document] = []
        token_sets: list[set[str]] = []
        for doc in documents:
            tokens = _tokenize(doc.content)
            if any(_jaccard(tokens, seen) >= threshold for seen in token_sets):
                continue
            unique.append(doc)
            token_sets.append(tokens)
        removed = len(documents) - len(unique)
        if removed:
            logger.info("Removed %d near-duplicate documents", removed)
        return unique

    def enrich_aliases(self, documents: list[Document]) -> list[Document]:
        """Apply alias enrichment before chunking."""
        return [self._alias_resolver.enrich_document(doc) for doc in documents]

    def save_processed(self, documents: list[Document]) -> None:
        """Persist processed documents to disk."""
        for doc in documents:
            source = doc.metadata.source.value
            out_dir = self._settings.processed_path / source
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"{doc.slug}.json"
            path.write_text(doc.model_dump_json(indent=2), encoding="utf-8")

    def load_processed(self) -> list[Document]:
        """Load all processed documents from disk."""
        documents: list[Document] = []
        if not self._settings.processed_path.is_dir():
            return documents
        for path in self._settings.processed_path.rglob("*.json"):
            documents.append(Document.model_validate_json(path.read_text(encoding="utf-8")))
        return documents

    def chunk_documents(self, documents: list[Document]) -> list[Chunk]:
        """Chunk documents and persist to JSONL."""
        chunks = self._chunker.chunk_documents(documents)
        self._save_chunks(chunks)
        return chunks

    def _save_chunks(self, chunks: list[Chunk]) -> None:
        path = self._settings.chunks_path
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            for chunk in chunks:
                f.write(json.dumps(chunk.to_index_record(), ensure_ascii=False) + "\n")

    def load_chunks(self) -> list[Chunk]:
        """Load chunks from JSONL file."""
        path = self._settings.chunks_path
        if not path.is_file():
            return []
        chunks: list[Chunk] = []
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    chunks.append(Chunk.from_index_record(json.loads(line)))
        return chunks

    def build_index(self, chunks: list[Chunk] | None = None) -> int:
        """Embed chunks and build FAISS + BM25 indexes."""
        if self._embeddings is None or self._vector_store is None:
            raise IngestionError("Embedding service and vector store are required to build index.")

        chunks = chunks or self.load_chunks()
        builder = IndexBuilder(
            self._settings,
            self._embeddings,
            self._vector_store,
            self._bm25_store,
        )
        return builder.build(chunks)

    def validate_index(self) -> dict:
        """Run KB validation and persist report."""
        return self._validator.validate_and_save()

    def run_full_pipeline(
        self,
        include_seeds: bool = True,
        include_markdown: bool = True,
        scrape_source: str = "none",
        categories: list[str] | None = None,
        pages_per_category: int = 20,
        tier: str = "core",
        include_movies: bool | None = None,
        run_validation: bool = True,
    ) -> dict[str, int | dict | float]:
        """Run the complete ingestion pipeline."""
        documents: list[Document] = []

        if include_seeds:
            documents.extend(self.load_seeds())

        if include_markdown:
            documents.extend(self.load_markdown())

        if scrape_source != "none":
            documents.extend(
                self.scrape(
                    source=scrape_source,
                    categories=categories,
                    pages_per_category=pages_per_category,
                    tier=tier,
                    include_movies=include_movies,
                )
            )

        if not documents:
            documents = self.load_processed()

        cleaned = self.clean_and_normalize(documents)
        deduped = self.deduplicate_documents(cleaned)
        enriched = self.enrich_aliases(deduped)
        self.save_processed(enriched)
        chunks = self.chunk_documents(enriched)
        count = self.build_index(chunks)

        stats: dict[str, int | dict | float] = {
            "documents": len(enriched),
            "chunks": len(chunks),
            "indexed": count,
        }

        if run_validation:
            validation = self.validate_index()
            stats["validation"] = validation
            stats["coverage"] = validation.get("coverage", 0.0)

        logger.info("Ingestion complete: %s", stats)
        return stats

    def rebuild_index_only(self) -> int:
        """Rebuild FAISS and BM25 indexes from existing chunks file."""
        chunks = self.load_chunks()
        if not chunks:
            raise IngestionError("No chunks file found. Run full ingestion first.")
        return self.build_index(chunks)

    def rebuild_from_processed(
        self,
        include_seeds: bool = True,
        include_markdown: bool = True,
        run_validation: bool = True,
    ) -> dict[str, int | dict | float]:
        """Re-chunk and re-index all documents on disk (seeds, markdown, processed)."""
        documents: list[Document] = []

        if include_seeds:
            documents.extend(self.load_seeds())

        if include_markdown:
            documents.extend(self.load_markdown())

        documents.extend(self.load_processed())

        if not documents:
            raise IngestionError("No documents found on disk to rebuild from.")

        cleaned = self.clean_and_normalize(documents)
        deduped = self.deduplicate_documents(cleaned)
        enriched = self.enrich_aliases(deduped)
        self.save_processed(enriched)
        chunks = self.chunk_documents(enriched)
        count = self.build_index(chunks)

        stats: dict[str, int | dict | float] = {
            "documents": len(enriched),
            "chunks": len(chunks),
            "indexed": count,
        }

        if run_validation:
            validation = self.validate_index()
            stats["validation"] = validation
            stats["coverage"] = validation.get("coverage", 0.0)

        logger.info("Rebuild from processed complete: %s", stats)
        return stats
