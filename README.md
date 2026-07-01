# ShinobiRAG

An enterprise-grade Retrieval-Augmented Generation (RAG) assistant for the Naruto universe. ShinobiRAG answers questions about characters, jutsu, villages, arcs, organizations, and more — always grounded in retrieved context from a custom knowledge base.

## Features

- **Modern RAG pipeline** — embedding, FAISS similarity search, context assembly, LLM generation
- **Multi-source ingestion** — Fandom Wiki, Narutopedia, curated seed files
- **Metadata filtering** — filter by category, village, character, clan, organization
- **Source attribution** — every answer cites retrieved chunks with scores
- **Conversation memory** — SQLite-backed multi-turn sessions
- **Streaming responses** — SSE streaming via FastAPI
- **Local LLM via Ollama** — configurable model through `.env`
- **Streamlit UI** — chat interface with sidebar controls

## Architecture

```
User → Streamlit → FastAPI → RAG Orchestrator
                              ├── Retriever (BGE + FAISS)
                              ├── LLM Provider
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

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env — set OLLAMA_MODEL to a model from `ollama list`
```

## Build Knowledge Base

```bash
# Ingest curated seed data (fast, works offline)
python -m scripts.ingest

# Optional: scrape wiki sources
python -m scripts.scrape --source fandom --categories Characters,Jutsu --pages-per-category 10
python -m scripts.ingest
```

## Run

```bash
# Terminal 1 — API server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 — Streamlit UI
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
| `OLLAMA_MODEL` | `qwen2.5:7b-instruct` | Must match `ollama list` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API endpoint |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Sentence Transformers model |
| `TOP_K` | `5` | Chunks retrieved per query |
| `SIMILARITY_THRESHOLD` | `0.35` | Minimum score to answer |
| `CHUNK_SIZE` | `512` | Characters per chunk |
| `CHUNK_OVERLAP` | `64` | Overlap between chunks |

## Project Structure

```
app/           # FastAPI application
├── api/       # Routes and dependency injection
├── core/      # Config, logging, exceptions
├── models/    # Domain models
├── schemas/   # API DTOs
└── services/  # RAG, LLM, ingestion, memory
dataset/       # Raw, processed, seed data
data/          # Runtime FAISS index + SQLite (gitignored)
frontend/      # Streamlit UI
scripts/       # CLI tools
tests/         # Unit and integration tests
docs/          # Architecture and development guides
```

## Development

```bash
# Run tests
pytest tests/ -v

# Lint
ruff check app tests scripts
ruff format app tests scripts
```

See [docs/development.md](docs/development.md) for adding scrapers, seed files, and tuning retrieval.

## Future Improvements

- Cross-encoder reranker after FAISS retrieval
- Hybrid BM25 + dense retrieval
- Docker Compose deployment
- RAG evaluation harness (RAGAS)
- React/Next.js frontend

## License

MIT
