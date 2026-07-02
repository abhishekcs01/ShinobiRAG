"""Ollama LLM provider."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from shinobirag.core.config import Settings
from shinobirag.core.exceptions import LLMProviderError
from shinobirag.core.logging import get_logger
from shinobirag.llm.base import ChatMessage
from shinobirag.llm.model_resolver import OllamaModelResolver

logger = get_logger(__name__)


class OllamaProvider:
    """Ollama chat API provider."""

    def __init__(self, settings: Settings, resolver: OllamaModelResolver | None = None) -> None:
        self._settings = settings
        self._base_url = settings.ollama_base_url.rstrip("/")
        self._resolver = resolver or OllamaModelResolver(settings)
        self._client: httpx.AsyncClient | None = None

    @property
    def model(self) -> str:
        return self._resolver.resolve()

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=120.0)
        return self._client

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float,
        max_tokens: int,
        stream: bool = True,
    ) -> AsyncIterator[str]:
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": stream,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }

        try:
            client = self._get_client()
            async with client.stream(
                "POST",
                f"{self._base_url}/api/chat",
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    if data.get("done"):
                        break
                    content = data.get("message", {}).get("content", "")
                    if content:
                        yield content
        except httpx.HTTPError as exc:
            logger.error("Ollama request failed: %s", exc)
            raise LLMProviderError(f"Ollama error: {exc}") from exc

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()
