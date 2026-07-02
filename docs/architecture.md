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
| `src/shinobirag/api/` | HTTP routes, request validation, SSE streaming |
| `src/shinobirag/pipeline/` | Scrape, load, clean, chunk, embed, index, validate |
| `src/shinobirag/retrieval/` | Query pipeline, orchestration, prompting |
| `src/shinobirag/storage/` | FAISS, BM25, embeddings, SQLite memory (code) |
| `src/shinobirag/knowledge/` | Entity graph and alias resolution (code) |
| `src/shinobirag/llm/` | Ollama provider abstraction |
| `src/shinobirag/domain/` | Domain models and API DTOs |
| `src/shinobirag/core/` | Config, logging, shared factories |
| `knowledge/` | Knowledge assets: source, processed, chunks, indexes, reports, cache |
| `database/` | Runtime conversation SQLite DB |
| `src/shinobirag/cli/` | Console entry points |

## Folder Structure

```
src/shinobirag/
├── api/
│   ├── main.py             # FastAPI app factory
│   ├── deps.py             # Dependency injection
│   └── routes/             # REST endpoints
├── core/
│   ├── config.py           # pydantic-settings
│   ├── factories.py        # Shared service wiring
│   ├── logging.py
│   └── exceptions.py
├── domain/
│   ├── models/             # Document, Chunk
│   └── schemas/            # API DTOs
├── pipeline/
│   ├── orchestrator.py     # End-to-end pipeline orchestrator
│   ├── scraping/           # Wiki crawlers, seed/markdown loaders
│   ├── cleaning/           # Text cleaners and HTML enrichers
│   ├── chunking/           # Text chunker
│   ├── embedding/          # Index builder (FAISS + BM25)
│   └── validation/         # KB coverage validator
├── retrieval/              # Retriever, orchestrator, reranker, fusion
├── storage/
│   ├── embeddings/
│   ├── vector/             # FAISS
│   ├── sparse/             # BM25
│   └── memory/             # SQLite sessions
├── knowledge/
│   ├── data/               # naruto_entities.json, expected_entities.json
│   └── aliases/
└── llm/
```

## Data Lifecycle

| Stage | Location | Git |
|-------|----------|-----|
| Curated inputs | `knowledge/source/seeds/`, `knowledge/source/markdown/` | tracked |
| Entity graph | `src/shinobirag/knowledge/data/` | tracked |
| Scrape cache | `knowledge/cache/raw/`, `knowledge/cache/crawl_state.json` | ignored |
| Processed docs | `knowledge/processed/` | ignored |
| Chunks | `knowledge/chunks/` | ignored |
| FAISS / BM25 | `knowledge/indexes/` | ignored |
| Validation reports | `knowledge/reports/` | ignored |
| Conversations | `database/conversations.db` | ignored |

## Data Pipeline

1. **Discover** — Tiered category registry crawls Fandom wiki categories
2. **Scrape** — Wikitext primary + rendered HTML infobox/section enrichment
3. **Load seeds** — Curated JSON in `knowledge/source/seeds/`
4. **Load markdown** — Curated `.md` in `knowledge/source/markdown/`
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

## CLI Commands

```bash
shinobirag-ingest
shinobirag-scrape --source fandom --tier core
shinobirag-rebuild-index
shinobirag-validate-kb
```

## Configuration

All settings are loaded from `.env` via `shinobirag.core.config`. See `.env.example` for the full list.

## Future Improvements

- Docker Compose deployment
- RAG evaluation harness (RAGAS)
- React frontend replacement for Streamlit
- Incremental index updates (upsert)
