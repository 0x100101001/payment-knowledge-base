from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

_ENV_LOADED = False


def project_root() -> Path:
    """Repository root (parent of the ``crawler`` package)."""
    return Path(__file__).resolve().parent.parent


def ensure_env_loaded() -> None:
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    load_dotenv(project_root() / ".env")
    _ENV_LOADED = True


def crawl_delay_seconds() -> float:
    ensure_env_loaded()
    raw = os.environ.get("CRAWL_DELAY_SECONDS", "1.0")
    try:
        v = float(raw)
    except ValueError as e:
        raise ValueError(f"Invalid CRAWL_DELAY_SECONDS={raw!r}") from e
    if v < 0:
        raise ValueError("CRAWL_DELAY_SECONDS must be >= 0")
    return v
