from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from qdrant_client.models import PointStruct

from rag.chunking import chunk_text
from rag.embed_ollama import default_embed_model, embed_texts, make_client
from rag.point_ids import chunk_point_id, state_point_id
from rag.qdrant_io import (
    connect,
    delete_by_resource_id,
    ensure_collection,
    state_point_exists,
    upsert_chunks,
    upsert_state,
    zero_vector,
)
from rag.settings import (
    ensure_env_loaded,
    ollama_chat_model,
    project_root,
    qdrant_api_key,
    qdrant_url,
    rag_chunk_size,
    rag_qdrant_collection,
    rag_qdrant_state_collection,
)
from rag.thinking import run_thinking_for_snapshot, thinking_path_for_source_md

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _ChunkDoc:
    resource_id: str
    crawl_ts: str
    url: str
    filename: str
    content_kind: str
    chunk_index: int
    chunk_count: int
    text: str


def _sources_root() -> Path:
    return project_root() / "sources"


def list_indexable_resources(sources: Path) -> list[str]:
    out: list[str] = []
    if not sources.is_dir():
        return out
    for p in sorted(sources.iterdir()):
        if p.is_dir() and (p / "LATEST").is_file():
            out.append(p.name)
    return out


def _load_run(snapshot_dir: Path) -> dict[str, Any]:
    path = snapshot_dir / "run.json"
    if not path.is_file():
        raise FileNotFoundError(f"missing run.json: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _build_chunk_docs(
    *,
    resource_id: str,
    crawl_ts: str,
    snapshot_dir: Path,
    run: dict[str, Any],
    chunk_size: int,
    include_thinking: bool = True,
) -> list[_ChunkDoc]:
    docs: list[_ChunkDoc] = []
    urls = run.get("urls")
    if not isinstance(urls, list):
        return docs
    for rec in urls:
        if not isinstance(rec, dict) or not rec.get("success"):
            continue
        fname = rec.get("file")
        url = rec.get("url")
        if not isinstance(fname, str) or not isinstance(url, str):
            continue
        md_path = snapshot_dir / fname
        if not md_path.is_file():
            continue
        body = md_path.read_text(encoding="utf-8")
        if not body.strip():
            continue
        parts = chunk_text(body, chunk_size)
        n = len(parts)
        for i, t in enumerate(parts):
            docs.append(
                _ChunkDoc(
                    resource_id=resource_id,
                    crawl_ts=crawl_ts,
                    url=url,
                    filename=fname,
                    content_kind="source",
                    chunk_index=i,
                    chunk_count=n,
                    text=t,
                )
            )
        if not include_thinking:
            continue
        think_name = thinking_path_for_source_md(fname)
        think_path = snapshot_dir / think_name
        if think_path.is_file():
            tb = think_path.read_text(encoding="utf-8")
            if tb.strip():
                tparts = chunk_text(tb, chunk_size)
                tn = len(tparts)
                for i, t in enumerate(tparts):
                    docs.append(
                        _ChunkDoc(
                            resource_id=resource_id,
                            crawl_ts=crawl_ts,
                            url=url,
                            filename=fname,
                            content_kind="thinking",
                            chunk_index=i,
                            chunk_count=tn,
                            text=t,
                        )
                    )
    return docs


def run_write(
    *,
    resource_filter: str | None = None,
    dry_run: bool = False,
    force_thinking: bool = False,
) -> int:
    ensure_env_loaded()
    root = project_root()
    sources = root / "sources"
    chunk_size = rag_chunk_size()
    main_col = rag_qdrant_collection()
    state_col = rag_qdrant_state_collection()

    resources = list_indexable_resources(sources)
    if resource_filter is not None:
        resources = [r for r in resources if r == resource_filter]
        if not resources:
            logger.error("unknown resource %r (no LATEST under sources/)", resource_filter)
            return 1

    ollama = None
    qclient = None
    dim = 0
    embed_model = default_embed_model()
    chat_model = ollama_chat_model()

    if not dry_run:
        ollama = make_client()
        _, dim = embed_texts(ollama, embed_model, ["dimension-probe"])
        if dim <= 0:
            logger.error("could not determine embedding dimension")
            return 1
        qclient = connect(qdrant_url(), qdrant_api_key())
        ensure_collection(qclient, main_col, dim)
        ensure_collection(qclient, state_col, dim)

    code = 0
    for rid in resources:
        base = sources / rid
        crawl_ts = (base / "LATEST").read_text(encoding="utf-8").strip()
        if not crawl_ts:
            logger.warning("empty LATEST for %s", rid)
            code = 1
            continue
        snap = base / crawl_ts
        if not snap.is_dir():
            logger.error("snapshot dir missing: %s", snap)
            code = 1
            continue
        try:
            run = _load_run(snap)
        except (OSError, json.JSONDecodeError) as e:
            logger.error("%s", e)
            code = 1
            continue

        state_id = state_point_id(rid, crawl_ts)
        if not dry_run and state_point_exists(qclient, state_col, state_id):  # type: ignore[arg-type]
            logger.info("skip resource %r snapshot %r (already indexed)", rid, crawl_ts)
            continue

        urls = run.get("urls")
        if not dry_run and isinstance(urls, list):
            try:
                run_thinking_for_snapshot(
                    snap,
                    urls,
                    resource_id=rid,
                    crawl_ts=crawl_ts,
                    force=force_thinking,
                )
            except Exception:
                logger.exception("thinking failed for %s/%s", rid, crawl_ts)
                code = 1
                continue

        chunks = _build_chunk_docs(
            resource_id=rid,
            crawl_ts=crawl_ts,
            snapshot_dir=snap,
            run=run,
            chunk_size=chunk_size,
            include_thinking=not dry_run,
        )
        if not chunks:
            logger.warning("no chunks for %s/%s", rid, crawl_ts)
            code = 1
            continue

        logger.info(
            "resource %r snapshot %r: %d chunks (chunk_size=%d)%s",
            rid,
            crawl_ts,
            len(chunks),
            chunk_size,
            " [dry-run: source only]" if dry_run else "",
        )

        if dry_run:
            continue

        assert ollama is not None and qclient is not None
        texts = [c.text for c in chunks]
        vectors, dim2 = embed_texts(ollama, embed_model, texts)
        if dim2 != dim:
            logger.error("embedding dimension changed mid-run")
            return 1

        delete_by_resource_id(qclient, main_col, rid)

        points: list[PointStruct] = []
        for c, vec in zip(chunks, vectors, strict=True):
            pid = chunk_point_id(
                c.resource_id,
                c.crawl_ts,
                c.url,
                c.content_kind,
                c.chunk_index,
            )
            payload = {
                "content_kind": c.content_kind,
                "filename": c.filename,
                "source_crawl_timestamp": c.crawl_ts,
                "url": c.url,
                "resource_id": c.resource_id,
                "chunk_index": c.chunk_index,
                "chunk_count": c.chunk_count,
                "text": c.text,
                "indexed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            points.append(PointStruct(id=pid, vector=vec, payload=payload))

        upsert_chunks(qclient, main_col, points)
        indexed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        upsert_state(
            qclient,
            state_col,
            point_id=state_id,
            vector=zero_vector(dim),
            payload={
                "resource_id": rid,
                "crawl_timestamp": crawl_ts,
                "indexed_at": indexed_at,
                "point_count": len(points),
                "ollama_embed_model": embed_model,
                "ollama_chat_model": chat_model,
            },
        )
        logger.info("indexed %d points for %s/%s", len(points), rid, crawl_ts)

    return code
