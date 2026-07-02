"""FastAPI application factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shinobirag import __version__
from shinobirag.api.routes import chat, documents, health, ingest, kb_stats
from shinobirag.core.config import get_settings
from shinobirag.core.exceptions import register_exception_handlers
from shinobirag.core.logging import get_logger, setup_logging

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Application startup and shutdown hooks."""
    settings = get_settings()
    setup_logging(settings)
    logger.info(
        "Starting ShinobiRAG v%s [%s] | Ollama=%s | index_ready=%s",
        settings.app_version,
        settings.app_env,
        settings.ollama_model,
        settings.index_exists,
    )
    yield
    logger.info("Shutting down ShinobiRAG")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="ShinobiRAG",
        description="RAG-powered Naruto Universe assistant",
        version=__version__,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(chat.router, prefix="/api/v1")
    app.include_router(ingest.router, prefix="/api/v1")
    app.include_router(documents.router, prefix="/api/v1")
    app.include_router(kb_stats.router, prefix="/api/v1")

    @app.get("/", tags=["root"])
    async def root() -> dict[str, str]:
        return {
            "name": "ShinobiRAG",
            "version": __version__,
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()
