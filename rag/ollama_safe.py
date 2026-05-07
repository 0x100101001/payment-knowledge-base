from __future__ import annotations


def ollama_request_str(s: str) -> str:
    """Make text safe for httpx JSON (UTF-8): strip lone surrogate code points."""
    if not s:
        return s
    return s.encode("utf-8", errors="replace").decode("utf-8")
