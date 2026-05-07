from __future__ import annotations

def chunk_text(text: str, size: int) -> list[str]:
    """Non-overlapping UTF-8 character windows."""
    if size <= 0:
        raise ValueError("chunk size must be positive")
    if not text:
        return []
    return [text[i : i + size] for i in range(0, len(text), size)]
