"""LLM provider protocol and message types."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass
class ChatMessage:
    """A single chat message."""

    role: Literal["system", "user", "assistant"]
    content: str


class LLMProvider(Protocol):
    """Interface for configurable LLM backends."""

    async def generate(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float,
        max_tokens: int,
        stream: bool = True,
    ) -> AsyncIterator[str]:
        """Stream generated tokens from the LLM."""
        ...
