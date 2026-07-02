# Migration Guide

This guide documents layout changes for upgrading a local dev environment.

## Latest: Enterprise layout (`knowledge/` + `database/`)

| Old | New |
|-----|-----|
| `knowledge_base/seeds/` | `knowledge/source/seeds/` |
| `knowledge_base/markdown/` | `knowledge/source/markdown/` |
| `storage/artifacts/processed/` | `knowledge/processed/` |
| `storage/artifacts/chunks/` | `knowledge/chunks/` |
| `storage/artifacts/reports/` | `knowledge/reports/` |
| `storage/artifacts/raw/crawl_state.json` | `knowledge/cache/crawl_state.json` |
| `storage/artifacts/raw/` | `knowledge/cache/raw/` |
| `storage/indexes/faiss/`, `storage/indexes/bm25/` | `knowledge/indexes/faiss/`, `knowledge/indexes/bm25/` |
| `storage/db/conversations.db` | `database/conversations.db` |
| `src/shinobirag/ingestion/` | `src/shinobirag/pipeline/` (scraping, cleaning, chunking, embedding, validation) |
| `src/shinobirag/knowledge/validation/` | `src/shinobirag/pipeline/validation/` |

### One-Time Migration

```bash
# From project root
pip install -e .

mkdir -p knowledge/source knowledge/processed knowledge/chunks knowledge/indexes knowledge/reports knowledge/cache/raw database

mv knowledge_base/seeds knowledge/source/ 2>/dev/null || true
mv knowledge_base/markdown knowledge/source/ 2>/dev/null || true
mv storage/artifacts/processed/* knowledge/processed/ 2>/dev/null || true
mv storage/artifacts/chunks/* knowledge/chunks/ 2>/dev/null || true
mv storage/artifacts/reports/* knowledge/reports/ 2>/dev/null || true
mv storage/artifacts/raw/crawl_state.json knowledge/cache/ 2>/dev/null || true
mv storage/artifacts/raw/*/ knowledge/cache/raw/ 2>/dev/null || true
mv storage/indexes/faiss/* knowledge/indexes/faiss/ 2>/dev/null || true
mv storage/indexes/bm25/* knowledge/indexes/bm25/ 2>/dev/null || true
mv storage/db/conversations.db database/ 2>/dev/null || true

# Remove obsolete directories
rm -rf dataset data knowledge_base storage

# Update environment
cp .env.example .env   # or manually update path variables in .env
```

## Earlier: `app/` + `dataset/` + `data/` layout

| Old | New (intermediate, now superseded) |
|-----|-----|
| `app/` package | `src/shinobirag/` |
| `scripts/*.py` | `shinobirag.cli.*` console commands |
| `dataset/seeds/` | `knowledge_base/seeds/` → `knowledge/source/seeds/` |
| `dataset/markdown/` | `knowledge_base/markdown/` → `knowledge/source/markdown/` |
| `dataset/chunks/`, `processed/`, `raw/`, `reports/` | `storage/artifacts/` → `knowledge/` |
| `data/faiss/`, `data/bm25/`, `data/sqlite/` | `storage/indexes/`, `storage/db/` → `knowledge/indexes/`, `database/` |
| `app/data/*.json` | `src/shinobirag/knowledge/data/` |

## Rebuild If Indexes Are Missing

```bash
shinobirag-ingest
# or, if chunks already exist:
shinobirag-rebuild-index
```

## CLI Commands

| Old | New |
|-----|-----|
| `python -m scripts.ingest` | `shinobirag-ingest` |
| `python -m scripts.scrape` | `shinobirag-scrape` |
| `python -m scripts.rebuild_index` | `shinobirag-rebuild-index` |
| `python -m scripts.validate_kb` | `shinobirag-validate-kb` |
| `uvicorn app.main:app` | `uvicorn shinobirag.api.main:app` |

## Import Changes

| Old | New |
|-----|-----|
| `shinobirag.ingestion.pipeline` | `shinobirag.pipeline.orchestrator` |
| `shinobirag.ingestion.scrapers.*` | `shinobirag.pipeline.scraping.*` |
| `shinobirag.ingestion.loaders.*` | `shinobirag.pipeline.scraping.loaders.*` |
| `shinobirag.ingestion.cleaners` | `shinobirag.pipeline.cleaning.cleaners` |
| `shinobirag.ingestion.enrichers.*` | `shinobirag.pipeline.cleaning.enrichers.*` |
| `shinobirag.ingestion.chunker` | `shinobirag.pipeline.chunking.chunker` |
| `shinobirag.knowledge.validation.kb_validator` | `shinobirag.pipeline.validation.kb_validator` |
