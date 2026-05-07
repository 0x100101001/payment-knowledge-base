"""Deterministic Qdrant point ids shared by write and read."""

from __future__ import annotations

from uuid import UUID

from rag.qdrant_io import point_id_uuid

# Must stay stable across releases (same as historical rag/write.py).
INDEX_POINT_NAMESPACE = UUID("018d3f3e-7f4a-7b3e-9c2d-0a1b2c3d4e5f")
STATE_POINT_NAMESPACE = UUID("028e4f4e-805b-4c4f-ad3e-1b2c3d4e5f01")


def chunk_point_key(
    resource_id: str,
    crawl_ts: str,
    url: str,
    content_kind: str,
    chunk_index: int,
) -> str:
    return f"{resource_id}|{crawl_ts}|{url}|{content_kind}|{chunk_index}"


def chunk_point_id(
    resource_id: str,
    crawl_ts: str,
    url: str,
    content_kind: str,
    chunk_index: int,
) -> str:
    return point_id_uuid(
        INDEX_POINT_NAMESPACE,
        chunk_point_key(resource_id, crawl_ts, url, content_kind, chunk_index),
    )


def state_point_id(resource_id: str, crawl_ts: str) -> str:
    return point_id_uuid(STATE_POINT_NAMESPACE, f"{resource_id}:{crawl_ts}")
