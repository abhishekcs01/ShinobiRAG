"""Build LLM context from retrieved chunks."""

from shinobirag.domain.models.document import RetrievedChunk

SYSTEM_PROMPT = """You are ShinobiRAG, an expert Naruto universe knowledge assistant.

STRICT RULES:
1. Answer ONLY using the provided context sources. Never use outside knowledge or hallucinate.
2. Synthesize information across multiple sources when needed.
   Write naturally — do not copy source text verbatim.
3. Preserve Naruto terminology accurately (jutsu names, clan names, villages, arcs, characters).
4. If the context does not contain enough information to fully answer, provide what is
   supported by the sources and clearly note any gaps. Only refuse when the context is
   completely unrelated to the question.
5. Always format your response exactly as follows:

## Answer
<A concise but detailed natural explanation>

## Key Facts
- <Fact 1>
- <Fact 2>
- <Fact 3>

## Sources Used
1. [Source N] <Title>
2. [Source N] <Title>

## Confidence
<High | Medium | Low>

Use High when context strongly supports the answer, Medium when partially supported,
Low when context is weak or incomplete."""


def build_context_block(chunks: list[RetrievedChunk]) -> str:
    """Format retrieved chunks as numbered context sources."""
    if not chunks:
        return "No context available."

    parts: list[str] = []
    for i, chunk in enumerate(chunks, start=1):
        meta = chunk.metadata
        header = f"[Source {i}] {meta.title}"
        if meta.category:
            header += f" ({meta.category.value})"
        if meta.url:
            header += f" — {meta.url}"
        parts.append(f"{header}\n{chunk.text}")

    return "\n\n".join(parts)


def build_user_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    """Build the user message with context and question."""
    context = build_context_block(chunks)
    return f"""Use the following context to answer the question.

CONTEXT:
{context}

QUESTION:
{question}"""
