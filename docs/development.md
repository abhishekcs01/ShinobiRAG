# Development Guide

## Local Setup

```bash
conda create -n shinobirag python=3.11 -y
conda activate shinobirag
pip install -r requirements.txt
cp .env.example .env
```

## Running Services

```bash
# API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Frontend
streamlit run frontend/streamlit_app.py
```

## Building the Knowledge Base

```bash
# Seeds only (fast, offline)
python -m scripts.ingest

# Scrape Fandom Wiki then ingest
python -m scripts.scrape --source fandom --categories Characters,Jutsu --pages-per-category 10
python -m scripts.ingest --no-seeds

# Rebuild FAISS from existing chunks
python -m scripts.rebuild_index
```

## Adding a New Seed File

1. Create `dataset/seeds/your_topic.json` with this structure:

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

2. Run `python -m scripts.ingest` or trigger `POST /api/v1/ingest`.

## Adding a New Scraper

1. Subclass `MediaWikiScraper` in `app/services/ingestion/scrapers/base.py`.
2. Set `api_url`, `source`, and `base_article_url`.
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
2. Delete `data/faiss/` artifacts.
3. Run `python -m scripts.rebuild_index`.

## Running Tests

```bash
pytest tests/ -v
```

## Linting

```bash
ruff check app tests scripts
ruff format app tests scripts
```
