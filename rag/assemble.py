from __future__ import annotations

import logging
from dataclasses import dataclass

from qdrant_client import QdrantClient

from rag.point_ids import chunk_point_id
from rag.retrieve import DocGroup

logger = logging.getLogger(__name__)

_RETRIEVE_BATCH = 64


@dataclass(frozen=True)
class AssembledDoc:
    resource_id: str
    crawl_ts: str
    url: str
    filename: str
    score: float
    text: str
    missing_chunk_indices: tuple[int, ...]


def _retrieve_one(
    client: QdrantClient,
    collection: str,
    resource_id: str,
    crawl_ts: str,
    url: str,
    content_kind: str,
    chunk_index: int,
) -> dict | None:
    pid = chunk_point_id(resource_id, crawl_ts, url, content_kind, chunk_index)
    rows = client.retrieve(collection_name=collection, ids=[pid], with_payload=True)
    if not rows:
        return None
    p = rows[0].payload
    return dict(p) if p is not None else None


def resolve_source_chunk_count(
    client: QdrantClient,
    collection: str,
    group: DocGroup,
) -> int | None:
    if group.source_chunk_count is not None and group.source_chunk_count > 0:
        return group.source_chunk_count
    payload = _retrieve_one(client, collection, group.resource_id, group.crawl_ts, group.url, "source", 0)
    if not payload:
        logger.warning(
            "no source chunk 0 in Qdrant for resource_id=%r crawl_ts=%r url=%r",
            group.resource_id,
            group.crawl_ts,
            group.url,
        )
        return None
    cc = payload.get("chunk_count")
    if isinstance(cc, int) and cc > 0:
        return cc
    if isinstance(cc, float) and cc.is_integer():
        n = int(cc)
        return n if n > 0 else None
    return None


def assemble_source_for_group(
    client: QdrantClient,
    collection: str,
    group: DocGroup,
) -> AssembledDoc | None:
    n = resolve_source_chunk_count(client, collection, group)
    if n is None or n <= 0:
        return None
    ids = [chunk_point_id(group.resource_id, group.crawl_ts, group.url, "source", i) for i in range(n)]
    by_index: dict[int, str] = {}
    filename = group.filename or ""
    for i in range(0, len(ids), _RETRIEVE_BATCH):
        batch = ids[i : i + _RETRIEVE_BATCH]
        rows = client.retrieve(collection_name=collection, ids=batch, with_payload=True)
        for row in rows:
            pl = row.payload
            if not pl:
                continue
            d = dict(pl)
            ci = d.get("chunk_index")
            fn = d.get("filename")
            if isinstance(fn, str) and fn:
                filename = fn
            if isinstance(ci, float) and ci.is_integer():
                ci = int(ci)
            if isinstance(ci, int) and isinstance(d.get("text"), str):
                cc2 = d.get("chunk_count")
                if isinstance(cc2, int) and cc2 != n:
                    logger.warning(
                        "chunk_count mismatch for %r: payload says %s expected %s",
                        group.url,
                        cc2,
                        n,
                    )
                by_index[ci] = d["text"]
    missing = [i for i in range(n) if i not in by_index]
    if missing:
        logger.warning(
            "missing source chunks for resource_id=%r url=%r: %s",
            group.resource_id,
            group.url,
            missing,
        )
    parts = [by_index[i] for i in range(n) if i in by_index]
    text = "".join(parts)
    return AssembledDoc(
        resource_id=group.resource_id,
        crawl_ts=group.crawl_ts,
        url=group.url,
        filename=filename or "unknown.md",
        score=group.max_score,
        text=text,
        missing_chunk_indices=tuple(missing),
    )


def assemble_top_documents(
    client: QdrantClient,
    collection: str,
    groups: list[DocGroup],
    *,
    top_docs: int,
) -> list[AssembledDoc]:
    out: list[AssembledDoc] = []
    for g in groups[:top_docs]:
        doc = assemble_source_for_group(client, collection, g)
        if doc is not None:
            out.append(doc)
    return out
