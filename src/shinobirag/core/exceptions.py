"""Application-specific exceptions and FastAPI handlers."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class ShinobiRAGError(Exception):
    """Base exception for domain errors."""

    def __init__(self, message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class IndexNotFoundError(ShinobiRAGError):
    """Raised when the FAISS index is missing."""

    def __init__(self, message: str = "Vector index not found. Run ingestion first."):
        super().__init__(message, status_code=status.HTTP_503_SERVICE_UNAVAILABLE)


class RetrievalError(ShinobiRAGError):
    """Raised when retrieval fails."""

    def __init__(self, message: str = "Failed to retrieve context."):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


class LLMProviderError(ShinobiRAGError):
    """Raised when the LLM provider fails."""

    def __init__(self, message: str = "LLM provider error."):
        super().__init__(message, status_code=status.HTTP_502_BAD_GATEWAY)


class IngestionError(ShinobiRAGError):
    """Raised when ingestion pipeline fails."""

    def __init__(self, message: str = "Ingestion pipeline failed."):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the FastAPI app."""

    @app.exception_handler(ShinobiRAGError)
    async def shinobi_error_handler(_request: Request, exc: ShinobiRAGError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error_type": exc.__class__.__name__},
        )
