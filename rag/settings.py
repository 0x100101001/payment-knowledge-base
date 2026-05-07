from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

_ENV_LOADED = False


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def ensure_env_loaded() -> None:
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    load_dotenv(project_root() / ".env")
    _ENV_LOADED = True


def ollama_host() -> str:
    ensure_env_loaded()
    return os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")


def ollama_embed_model() -> str:
    ensure_env_loaded()
    return os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text-v2-moe:latest")


def ollama_chat_model() -> str:
    ensure_env_loaded()
    return os.environ.get("OLLAMA_CHAT_MODEL", "qwen3:14b")


def qdrant_url() -> str:
    ensure_env_loaded()
    return os.environ.get("QDRANT_URL", "http://127.0.0.1:6333").rstrip("/")


def qdrant_api_key() -> str | None:
    ensure_env_loaded()
    v = os.environ.get("QDRANT_API_KEY", "").strip()
    return v or None


def rag_qdrant_collection() -> str:
    ensure_env_loaded()
    return os.environ.get("RAG_QDRANT_COLLECTION", "kb_chunks")


def rag_qdrant_state_collection() -> str:
    ensure_env_loaded()
    return os.environ.get("RAG_QDRANT_STATE_COLLECTION", "kb_index_state")


def rag_chunk_size() -> int:
    ensure_env_loaded()
    raw = os.environ.get("RAG_CHUNK_SIZE", "2000")
    try:
        n = int(raw)
    except ValueError as e:
        raise ValueError(f"Invalid RAG_CHUNK_SIZE={raw!r}") from e
    if n < 128:
        raise ValueError("RAG_CHUNK_SIZE must be >= 128")
    return n


def ollama_read_model() -> str:
    """Model for rag read (clarify, answer, optional map-reduce). Falls back to chat model."""
    ensure_env_loaded()
    v = os.environ.get("OLLAMA_READ_MODEL", "").strip()
    return v if v else ollama_chat_model()


def rag_read_top_hits() -> int:
    ensure_env_loaded()
    raw = os.environ.get("RAG_READ_TOP_HITS", "32")
    try:
        n = int(raw)
    except ValueError as e:
        raise ValueError(f"Invalid RAG_READ_TOP_HITS={raw!r}") from e
    if n < 1:
        raise ValueError("RAG_READ_TOP_HITS must be >= 1")
    return n


def rag_read_top_docs() -> int:
    ensure_env_loaded()
    raw = os.environ.get("RAG_READ_TOP_DOCS", "4")
    try:
        n = int(raw)
    except ValueError as e:
        raise ValueError(f"Invalid RAG_READ_TOP_DOCS={raw!r}") from e
    if n < 1:
        raise ValueError("RAG_READ_TOP_DOCS must be >= 1")
    return n


def rag_read_max_context_chars() -> int:
    ensure_env_loaded()
    raw = os.environ.get("RAG_READ_MAX_CONTEXT_CHARS", "32000")
    try:
        n = int(raw)
    except ValueError as e:
        raise ValueError(f"Invalid RAG_READ_MAX_CONTEXT_CHARS={raw!r}") from e
    if n < 1024:
        raise ValueError("RAG_READ_MAX_CONTEXT_CHARS must be >= 1024")
    return n


def rag_read_clarify_enabled() -> bool:
    ensure_env_loaded()
    return os.environ.get("RAG_READ_CLARIFY_ENABLED", "true").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def rag_read_clarify_max_prompts() -> int:
    """Max interactive clarification prompts per one `>>>` line (0 = never ask, only build search_query)."""
    ensure_env_loaded()
    raw = os.environ.get("RAG_READ_CLARIFY_MAX_PROMPTS", "1")
    try:
        n = int(raw)
    except ValueError as e:
        raise ValueError(f"Invalid RAG_READ_CLARIFY_MAX_PROMPTS={raw!r}") from e
    if n < 0:
        raise ValueError("RAG_READ_CLARIFY_MAX_PROMPTS must be >= 0")
    return n


def rag_read_map_reduce_enabled() -> bool:
    ensure_env_loaded()
    return os.environ.get("RAG_READ_MAP_REDUCE_ENABLED", "false").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def rag_read_map_doc_chars() -> int:
    """Max UTF-8 chars of each assembled source doc passed into one map call."""
    ensure_env_loaded()
    raw = os.environ.get("RAG_READ_MAP_DOC_CHARS", "12000")
    try:
        n = int(raw)
    except ValueError as e:
        raise ValueError(f"Invalid RAG_READ_MAP_DOC_CHARS={raw!r}") from e
    if n < 512:
        raise ValueError("RAG_READ_MAP_DOC_CHARS must be >= 512")
    return n


def rag_thinking_max_input_chars() -> int:
    """Max UTF-8 chars of source .md per thinking API call (large pages split first)."""
    ensure_env_loaded()
    raw = os.environ.get("RAG_THINKING_MAX_INPUT_CHARS", "").strip()
    if raw:
        try:
            n = int(raw)
        except ValueError as e:
            raise ValueError(f"Invalid RAG_THINKING_MAX_INPUT_CHARS={raw!r}") from e
    else:
        try:
            tokens = int(os.environ.get("RAG_THINKING_MAX_INPUT_TOKENS", "3000"))
        except ValueError as e:
            raise ValueError("Invalid RAG_THINKING_MAX_INPUT_TOKENS") from e
        n = tokens * 4
    if n < 512:
        raise ValueError("thinking input chunk must be >= 512 characters")
    return n
