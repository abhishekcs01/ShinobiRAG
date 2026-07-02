# ShinobiRAG

An enterprise-grade Retrieval-Augmented Generation (RAG) assistant for the Naruto universe. ShinobiRAG answers questions about characters, jutsu, villages, arcs, organizations, and more — always grounded in retrieved context from a custom knowledge base.

## Features

- **Modern RAG pipeline** — hybrid retrieval (FAISS + BM25), reranking, context compression, LLM generation
- **Multi-source ingestion** — Fandom Wiki, Narutopedia, curated seed files, markdown
- **Metadata filtering** — filter by category, village, character, clan, organization
- **Source attribution** — every answer cites retrieved chunks with scores
- **Conversation memory** — SQLite-backed multi-turn sessions
- **Streaming responses** — SSE streaming via FastAPI
- **Local LLM via Ollama** — configurable model through `.env`
- **Streamlit UI** — chat interface with sidebar controls

## Architecture

```
User → Streamlit → FastAPI → RAG Orchestrator
                              ├── Retriever (BGE + FAISS + BM25)
                              ├── LLM Provider (Ollama)
                              └── SQLite Memory
```

See [docs/architecture.md](docs/architecture.md) for full details.

## Prerequisites

- Windows 11 + WSL Ubuntu 24.04 (or Linux/macOS)
- Python 3.11
- Conda (recommended)
- [Ollama](https://ollama.com/) with a pulled chat model (e.g. `qwen2.5:7b-instruct`)

## Setup

```bash
# Clone and enter project
cd ShinobiRAG

# Create conda environment
conda create -n shinobirag python=3.11 -y
conda activate shinobirag

# Install dependencies and package
pip install -r requirements.txt
pip install -e .

# Configure environment
cp .env.example .env
# Edit .env — set OLLAMA_MODEL to a model from `ollama list`
```

## Build Knowledge Base

```bash
# Ingest curated seed data (fast, works offline)
shinobirag-ingest

# Optional: scrape wiki sources
shinobirag-scrape --source fandom --categories Characters,Jutsu --pages-per-category 10
shinobirag-ingest
```

## Run

```bash
# Option A — dev launcher (backend + frontend)
npm start

# Option B — manual
uvicorn shinobirag.api.main:app --reload --host 0.0.0.0 --port 8000
streamlit run frontend/streamlit_app.py
```

- API docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health
- Streamlit UI: http://localhost:8501

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Service health and index status |
| POST | `/api/v1/chat` | Stream chat response (SSE) |
| GET | `/api/v1/sources` | List metadata values in index |
| GET | `/api/v1/documents` | Browse indexed chunks |
| POST | `/api/v1/ingest` | Trigger ingestion pipeline |
| POST | `/api/v1/rebuild-index` | Rebuild FAISS from chunks |

### Example Chat Request

```bash
curl -N -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Who is Itachi Uchiha?", "top_k": 5}'
```

## Configuration

All settings are in `.env`. Key variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_MODEL` | (auto-detect) | Must match `ollama list` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API endpoint |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Sentence Transformers model |
| `TOP_K` | `6` | Chunks retrieved per query |
| `SIMILARITY_THRESHOLD` | `0.30` | Minimum score to answer |
| `CHUNK_SIZE` | `900` | Characters per chunk |
| `CHUNK_OVERLAP` | `150` | Overlap between chunks |

## Project Structure

```
src/shinobirag/     # Installable Python package
├── api/            # FastAPI routes and app factory
├── core/           # Config, logging, factories
├── domain/         # Models and API schemas
├── pipeline/       # Scraping, cleaning, chunking, embedding, validation
├── retrieval/      # RAG query pipeline
├── storage/        # FAISS, BM25, embeddings, memory (code only)
├── knowledge/      # Entity graph and alias resolution (code only)
└── llm/            # Ollama provider
knowledge/          # Knowledge assets (source tracked; pipeline outputs gitignored)
├── source/         # Curated seeds and markdown (version-controlled)
├── processed/      # Cleaned documents
├── chunks/         # Chunked JSONL
├── indexes/        # FAISS and BM25 indexes
├── reports/        # Validation reports
└── cache/          # Crawl state and raw scrape cache
database/           # Runtime SQLite (conversations.db)
frontend/           # Streamlit UI
tests/              # Unit and integration tests
docs/               # Architecture and development guides
```

## Development

```bash
# Run tests
pytest tests/ -v

# Lint
ruff check src tests
ruff format src tests
```

See [docs/development.md](docs/development.md) for adding scrapers, seed files, and tuning retrieval.

Upgrading from the old layout? See [docs/MIGRATION.md](docs/MIGRATION.md).

## License

MIT
