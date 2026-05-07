from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from qdrant_client import QdrantClient

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HitPayload:
    resource_id: str
    crawl_ts: str
    url: str
    filename: str
    content_kind: str
    chunk_index: int
    chunk_count: int
    text: str


@dataclass(frozen=True)
class ScoredHit:
    score: float
    payload: HitPayload


@dataclass
class DocGroup:
    resource_id: str
    crawl_ts: str
    url: str
    max_score: float
    source_chunk_count: int | None
    filename: str | None

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.resource_id, self.crawl_ts, self.url)


def _as_str(payload: dict[str, Any], key: str) -> str | None:
    v = payload.get(key)
    return v if isinstance(v, str) else None


def _as_int(payload: dict[str, Any], key: str) -> int | None:
    v = payload.get(key)
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return None


def parse_hit_payload(payload: dict[str, Any] | None) -> HitPayload | None:
    if not payload:
        return None
    rid = _as_str(payload, "resource_id")
    crawl = _as_str(payload, "source_crawl_timestamp")
    url = _as_str(payload, "url")
    fname = _as_str(payload, "filename")
    kind = _as_str(payload, "content_kind")
    if not rid or not crawl or not url or not fname or not kind:
        return None
    ci = _as_int(payload, "chunk_index")
    cc = _as_int(payload, "chunk_count")
    text = payload.get("text")
    if ci is None or cc is None or not isinstance(text, str):
        return None
    return HitPayload(
        resource_id=rid,
        crawl_ts=crawl,
        url=url,
        filename=fname,
        content_kind=kind,
        chunk_index=ci,
        chunk_count=cc,
        text=text,
    )


def search_hits(
    client: QdrantClient,
    collection: str,
    vector: list[float],
    *,
    limit: int,
) -> list[ScoredHit]:
    resp = client.query_points(
        collection_name=collection,
        query=vector,
        limit=limit,
        with_payload=True,
        with_vectors=False,
    )
    out: list[ScoredHit] = []
    for pt in resp.points:
        if pt.payload is None:
            continue
        pl = parse_hit_payload(dict(pt.payload))
        if pl is None:
            continue
        score = float(pt.score) if pt.score is not None else 0.0
        out.append(ScoredHit(score=score, payload=pl))
    return out


def group_by_document(hits: list[ScoredHit]) -> list[DocGroup]:
    """One row per (resource_id, crawl_ts, url); score = max hit score."""
    acc: dict[tuple[str, str, str], DocGroup] = {}
    for h in hits:
        pl = h.payload
        k = (pl.resource_id, pl.crawl_ts, pl.url)
        g = acc.get(k)
        src_n = pl.chunk_count if pl.content_kind == "source" else None
        if g is None:
            acc[k] = DocGroup(
                resource_id=pl.resource_id,
                crawl_ts=pl.crawl_ts,
                url=pl.url,
                max_score=h.score,
                source_chunk_count=src_n,
                filename=pl.filename if pl.content_kind == "source" else None,
            )
        else:
            g.max_score = max(g.max_score, h.score)
            if src_n is not None:
                if g.source_chunk_count is not None and g.source_chunk_count != src_n:
                    logger.warning(
                        "conflicting source chunk_count for %r: %s vs %s",
                        pl.url,
                        g.source_chunk_count,
                        src_n,
                    )
                g.source_chunk_count = src_n
            if g.filename is None and pl.content_kind == "source":
                g.filename = pl.filename
    groups = list(acc.values())
    groups.sort(key=lambda x: x.max_score, reverse=True)
    return groups
