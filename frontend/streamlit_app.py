"""ShinobiRAG Streamlit frontend."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from typing import Any

import httpx
import streamlit as st

API_URL = os.getenv("STREAMLIT_API_URL", "http://localhost:8000")

EXAMPLE_PROMPTS = [
    "Why did Itachi kill the Uchiha Clan?",
    "Explain Sage Mode.",
    "Who trained Kakashi?",
    "Which Hokage fought Madara?",
]

CHAT_CSS = """
<style>
    .block-container {
        max-width: 820px;
        padding-top: 1.5rem;
        padding-bottom: 6rem;
    }
    [data-testid="stSidebar"] {
        min-width: 280px;
    }
    .welcome-box {
        text-align: center;
        padding: 2rem 1rem 1rem;
        color: #6b7280;
    }
    .welcome-title {
        font-size: 1.75rem;
        font-weight: 600;
        color: #111827;
        margin-bottom: 0.25rem;
    }
    .example-prompt button {
        width: 100%;
        text-align: left;
    }
</style>
"""


def _init_session() -> None:
    if "session_id" not in st.session_state:
        st.session_state.session_id = None
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "last_diagnostics" not in st.session_state:
        st.session_state.last_diagnostics = {}


def _get_api(path: str) -> dict[str, Any]:
    with httpx.Client(timeout=30.0) as client:
        response = client.get(f"{API_URL}{path}")
        response.raise_for_status()
        return response.json()


def _post_api(path: str, json_body: dict | None = None) -> dict[str, Any]:
    with httpx.Client(timeout=120.0) as client:
        response = client.post(f"{API_URL}{path}", json=json_body or {})
        response.raise_for_status()
        return response.json()


def _stream_chat(payload: dict[str, Any]) -> Iterator[str]:
    """Yield tokens incrementally from the SSE chat stream."""
    with httpx.Client(timeout=120.0) as client:
        with client.stream("POST", f"{API_URL}/api/v1/chat", json=payload) as response:
            response.raise_for_status()
            event_type = ""
            for line in response.iter_lines():
                if line.startswith("event:"):
                    event_type = line.split(":", 1)[1].strip()
                elif line.startswith("data:"):
                    data = json.loads(line.split(":", 1)[1].strip())
                    if event_type == "token":
                        token = data.get("token", "")
                        if token:
                            yield token
                    elif event_type == "session":
                        st.session_state.session_id = data.get("session_id")
                    elif event_type == "metadata":
                        st.session_state.last_diagnostics = data.get("diagnostics", {})
                        st.session_state._last_metadata = data


def _render_sidebar(health: dict[str, Any], kb_stats: dict[str, Any]) -> tuple[int, float]:
    with st.sidebar:
        st.header("ShinobiRAG")

        status = health.get("status", "unknown")
        if status == "ok":
            st.success("API: Online")
        else:
            st.warning(f"API: {status}")

        st.caption(f"Index ready: {health.get('index_ready', False)}")
        if not health.get("ollama_reachable", False):
            st.caption("Ollama: unreachable")

        st.divider()
        st.subheader("Models")
        st.caption(f"LLM: {health.get('resolved_llm_model', 'unknown')}")
        st.caption(f"Embeddings: {health.get('embedding_model', 'unknown')}")

        st.divider()
        st.subheader("Settings")
        final_k = st.slider("Context Chunks", min_value=5, max_value=8, value=6)
        temperature = st.slider("Temperature", min_value=0.0, max_value=1.0, value=0.2, step=0.05)

        st.divider()
        if st.button("Rebuild Index", use_container_width=True):
            try:
                result = _post_api("/api/v1/rebuild-index")
                st.info(f"Rebuild queued: {result.get('job_id', 'unknown')}")
            except Exception as exc:
                st.error(str(exc))

        st.divider()
        st.subheader("Knowledge Base")
        if kb_stats.get("index_ready"):
            st.metric("Chunks", kb_stats.get("chunk_count", 0))
            categories = kb_stats.get("categories", {})
            if categories:
                with st.expander("Categories", expanded=False):
                    for cat, count in sorted(categories.items()):
                        st.caption(f"{cat}: {count}")
        else:
            st.caption("Index not built yet.")

        st.divider()
        with st.expander("Retrieval Diagnostics", expanded=False):
            diag = st.session_state.get("last_diagnostics", {})
            if diag:
                st.caption(f"Normalized query: {diag.get('normalized_query', '')}")
                st.caption(f"Recall count: {diag.get('recall_count', 0)}")
                st.caption(f"Dedup removed: {diag.get('dedup_removed', 0)}")
                st.caption(f"Reranker used: {diag.get('reranker_used', False)}")
                st.caption(f"Final chunks: {diag.get('final_count', 0)}")
                st.caption(f"Retrieval latency: {diag.get('retrieval_latency_ms', 0):.0f} ms")
                scores = diag.get("scores", [])
                if scores:
                    st.caption(f"Scores: {', '.join(f'{s:.3f}' for s in scores)}")
            else:
                st.caption("Ask a question to see retrieval diagnostics.")

        if st.button("New Chat", use_container_width=True):
            st.session_state.session_id = None
            st.session_state.messages = []
            st.session_state.last_diagnostics = {}
            st.rerun()

    return final_k, temperature


def _render_welcome() -> None:
    st.markdown(
        '<div class="welcome-box">'
        '<div class="welcome-title">ShinobiRAG</div>'
        "<p>Ask anything about the Naruto universe.</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    cols = st.columns(2)
    for i, prompt in enumerate(EXAMPLE_PROMPTS):
        with cols[i % 2]:
            if st.button(prompt, key=f"example_{i}", use_container_width=True):
                st.session_state.pending_prompt = prompt
                st.rerun()


def main() -> None:
    st.set_page_config(
        page_title="ShinobiRAG",
        page_icon="🍥",
        layout="centered",
    )
    st.markdown(CHAT_CSS, unsafe_allow_html=True)
    _init_session()

    try:
        health = _get_api("/health")
    except Exception as exc:
        health = {"status": "error", "index_ready": False}
        st.error(f"API unreachable: {exc}")

    try:
        kb_stats = _get_api("/api/v1/kb/stats")
    except Exception:
        kb_stats = {}

    final_k, temperature = _render_sidebar(health, kb_stats)

    if not st.session_state.messages:
        _render_welcome()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.session_state.pop("pending_prompt", None) or st.chat_input("Message ShinobiRAG...")

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            payload: dict[str, Any] = {
                "message": prompt,
                "session_id": st.session_state.session_id,
                "top_k": final_k,
                "temperature": temperature,
            }

            try:
                placeholder = st.empty()
                placeholder.markdown("_Thinking..._")

                accumulated = ""
                for token in _stream_chat(payload):
                    accumulated += token
                    placeholder.markdown(accumulated + "▌")

                placeholder.markdown(accumulated)
                st.session_state.messages.append(
                    {"role": "assistant", "content": accumulated}
                )
            except Exception as exc:
                st.error(f"Error: {exc}")


if __name__ == "__main__":
    main()
