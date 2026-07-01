# ShinobiRAG Architecture

## Overview

ShinobiRAG is a production-oriented Retrieval-Augmented Generation (RAG) system for answering questions about the Naruto universe. The assistant always grounds responses in retrieved context from a custom knowledge base.

## High-Level Flow

```
User Question
    → Query Expansion (entity graph aliases + related terms)
    → Multi-Query Embedding (BGE-small)
    → Hybrid Retrieval (FAISS dense + BM25 sparse)
    → RRF Fusion → Deduplication
    → Cross-Encoder Reranking (ms-marco-MiniLM, top 20 → 6)
    → Context Merge + Compression
    → LLM Prompt (Ollama)
    → Streamed Answer + Source Attribution
```

## Layered Architecture

| Layer | Responsibility |
|-------|----------------|
| `frontend/` | Streamlit UI; calls REST API only |
| `app/api/` | HTTP routes, request validation, SSE streaming |
| `app/services/` | Business logic: RAG, ingestion, LLM, memory |
| `app/models/` | Domain models (Document, Chunk) |
| `app/schemas/` | API DTOs (Pydantic) |
| `app/core/` | Config, logging, exceptions |
| `dataset/` | Raw, processed, chunked data artifacts |
| `data/` | Runtime FAISS index, BM25 index, SQLite DB (gitignored) |
| `scripts/` | CLI for scrape, ingest, rebuild, validate |

## Folder Structure

```
app/
├── main.py                 # FastAPI app factory
├── api/
│   ├── deps.py             # Dependency injection
│   └── routes/             # REST endpoints
├── core/
│   ├── config.py           # pydantic-settings
│   ├── logging.py
│   └── exceptions.py
├── data/
│   ├── naruto_entities.json    # Entity alias graph
│   └── expected_entities.json    # Validation checklist
├── models/                 # Domain models
├── schemas/                # API schemas
└── services/
    ├── aliases/            # AliasResolver
    ├── embeddings/         # SentenceTransformer
    ├── vectordb/           # FAISS + BM25 stores
    ├── rag/                # Retriever, orchestrator, hybrid fusion
    ├── llm/                # Provider abstraction
    ├── memory/             # SQLite sessions
    ├── validation/           # KB validation reports
    └── ingestion/          # Pipeline + scrapers + enrichers
```

## Data Pipeline

1. **Discover** — Tiered category registry crawls Fandom wiki categories (full or capped)
2. **Scrape** — Wikitext primary + rendered HTML infobox/section enrichment
3. **Load seeds** — Curated JSON in `dataset/seeds/`
4. **Load markdown** — Curated `.md` with YAML frontmatter in `dataset/markdown/`
5. **Clean** — Strip wikitext/HTML, normalize whitespace
6. **Dedup** — Title + near-duplicate content removal
7. **Alias enrich** — Inject aliases into content before embedding
8. **Chunk** — Paragraph/sentence-aware chunks (900 chars, 150 overlap)
9. **Embed** — `BAAI/bge-small-en-v1.5`
10. **Index** — FAISS IndexFlatIP + BM25Okapi sparse index
11. **Validate** — Coverage report against `expected_entities.json`

## Retrieval Pipeline

| Stage | Component | Default |
|-------|-----------|---------|
| Query expansion | `QueryExpander` | up to 4 query variants |
| Dense recall | FAISS | `recall_k=20` per variant |
| Sparse recall | BM25 | `recall_k=20` |
| Fusion | RRF | `rrf_k=60` |
| Dedup | `ChunkDeduplicator` | Jaccard 0.85 |
| Rerank | Cross-encoder | top 20 → keep 6 |
| Compress | `ContextCompressor` | 6000 char budget |

## Configuration

All settings are loaded from `.env` via `app/core/config.py`. See `.env.example` for the full list.

## CLI Commands

```bash
# Full ingest from seeds + markdown + optional wiki crawl
python -m scripts.ingest --scrape-source fandom --tier core

# Validate index coverage
python -m scripts.validate_kb

# Rebuild indexes from existing chunks
python -m scripts.rebuild_index
```

## Future Improvements

- Docker Compose deployment
- RAG evaluation harness (RAGAS)
- React frontend replacement for Streamlit
- Incremental index updates (upsert)
