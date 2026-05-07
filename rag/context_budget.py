from __future__ import annotations

import logging
from dataclasses import dataclass

from rag.assemble import AssembledDoc

logger = logging.getLogger(__name__)

_TRUNC_MARK = "\n\n[...truncated...]\n\n"


@dataclass(frozen=True)
class PackedDoc:
    resource_id: str
    crawl_ts: str
    url: str
    filename: str
    score: float
    text: str
    truncated: bool


def _split_budget(weights: list[float], budget: int) -> list[int]:
    if not weights:
        return []
    s = sum(weights) or 1.0
    raw = [max(256, int(budget * w / s)) for w in weights]
    total = sum(raw)
    if total <= budget:
        return raw
    over = total - budget
    i = len(raw) - 1
    while over > 0 and i >= 0:
        take = min(over, max(0, raw[i] - 256))
        if take > 0:
            raw[i] -= take
            over -= take
        i -= 1
    return raw


def _truncate_head_tail(s: str, max_chars: int) -> tuple[str, bool]:
    if max_chars < 128 or len(s) <= max_chars:
        return s, False
    mark_len = len(_TRUNC_MARK)
    if max_chars <= mark_len + 64:
        return s[:max_chars], True
    head = (max_chars - mark_len) // 2
    tail = max_chars - mark_len - head
    return s[:head] + _TRUNC_MARK + s[-tail:], True


def pack_documents(
    docs: list[AssembledDoc],
    *,
    max_chars: int,
) -> tuple[str, list[PackedDoc]]:
    """Allocate context budget across documents (proportional to retrieval score)."""
    if not docs:
        return "", []
    max_chars = max(max_chars, 512)
    headers: list[str] = []
    for d in docs:
        headers.append(
            f"### Document: {d.filename}\nURL: {d.url}\nresource_id={d.resource_id} crawl_ts={d.crawl_ts}\n\n"
        )
    sep = "\n\n---\n\n"
    overhead = sum(len(h) for h in headers) + (len(sep) * (len(docs) - 1) if len(docs) > 1 else 0)
    body_budget = max(256 * len(docs), max_chars - overhead)
    weights = [max(0.01, float(d.score)) for d in docs]
    quotas = _split_budget(weights, body_budget)
    packed: list[PackedDoc] = []
    blocks: list[str] = []
    for d, header, q in zip(docs, headers, quotas, strict=True):
        room = max(0, q)
        body, trunc = _truncate_head_tail(d.text, room)
        if trunc:
            logger.info(
                "context budget: truncated document %r (chars=%d quota=%d)",
                d.filename,
                len(d.text),
                room,
            )
        blocks.append(header + body)
        packed.append(
            PackedDoc(
                resource_id=d.resource_id,
                crawl_ts=d.crawl_ts,
                url=d.url,
                filename=d.filename,
                score=d.score,
                text=body,
                truncated=trunc,
            )
        )
    text = sep.join(blocks)
    if len(text) > max_chars:
        # Rare: headers filled budget; hard-trim whole block string
        text = text[:max_chars]
    return text, packed
