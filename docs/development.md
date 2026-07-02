# Development Guide

## Local Setup

```bash
conda create -n shinobirag python=3.11 -y
conda activate shinobirag
pip install -r requirements.txt
pip install -e .
cp .env.example .env
```

## Running Services

```bash
# API
uvicorn shinobirag.api.main:app --reload --host 0.0.0.0 --port 8000

# Frontend
streamlit run frontend/streamlit_app.py

# Or both via npm
npm start
```

## Building the Knowledge Base

```bash
# Seeds only (fast, offline)
shinobirag-ingest

# Scrape Fandom Wiki then ingest
shinobirag-scrape --source fandom --categories Characters,Jutsu --pages-per-category 10
shinobirag-ingest --no-seeds

# Rebuild FAISS from existing chunks
shinobirag-rebuild-index
```

## Adding a New Seed File

1. Create `knowledge/source/seeds/your_topic.json` with this structure:

```json
{
  "entries": [
    {
      "title": "Page Title",
      "content": "Full text content...",
      "metadata": {
        "title": "Page Title",
        "category": "character",
        "source": "seed",
        "tags": ["tag1"]
      }
    }
  ]
}
```

2. Run `shinobirag-ingest` or trigger `POST /api/v1/ingest`.

## Adding a New Scraper

1. Subclass `FandomWikiScraper` in `src/shinobirag/pipeline/scraping/base.py`.
2. Set `api_url`, `source`, and `base_article_url` in a new module under `pipeline/scraping/`.
3. Register in `IngestionPipeline.scrape()`.

## Tuning Retrieval

| Variable | Effect |
|----------|--------|
| `CHUNK_SIZE` | Larger = more context per chunk, fewer chunks |
| `CHUNK_OVERLAP` | Higher = better boundary coverage |
| `TOP_K` | More chunks sent to LLM |
| `SIMILARITY_THRESHOLD` | Higher = stricter refusal for weak matches |

## Swapping Embedding Model

1. Set `EMBEDDING_MODEL` in `.env`.
2. Delete `knowledge/indexes/` artifacts.
3. Run `shinobirag-rebuild-index`.

## Running Tests

```bash
pytest tests/ -v
```

## Linting

```bash
ruff check src tests
ruff format src tests
```
