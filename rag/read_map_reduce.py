from __future__ import annotations

import logging
from typing import Any

from ollama import Client

from rag.assemble import AssembledDoc
from rag.ollama_safe import ollama_request_str
from rag.settings import rag_read_map_doc_chars

logger = logging.getLogger(__name__)

_MAP_SYS = """You compress retrieved documentation for a final answer step.
Output plain text: 5–12 short bullet lines. Only facts supported by the excerpt.
If the excerpt is irrelevant to the question, say so in one line."""


def _chat_text(client: Client, model: str, messages: list[dict[str, Any]]) -> str:
    safe: list[dict[str, Any]] = []
    for m in messages:
        role = m.get("role", "user")
        c = m.get("content", "")
        if isinstance(c, str):
            safe.append({"role": role, "content": ollama_request_str(c)})
    resp = client.chat(model=model, messages=safe, stream=False)
    c = resp.message.content if resp.message else ""
    return c.strip() if isinstance(c, str) else ""


def map_reduce_context(
    client: Client,
    model: str,
    *,
    user_question: str,
    docs: list[AssembledDoc],
) -> str:
    """Per-document map summaries, then one reduce string for the answer model."""
    cap = rag_read_map_doc_chars()
    summaries: list[str] = []
    uq = ollama_request_str(user_question)
    for d in docs:
        excerpt = ollama_request_str(d.text[:cap])
        user = ollama_request_str(
            f"User question:\n{uq}\n\n"
            f"Document: {d.filename} ({d.url})\n\nExcerpt:\n{excerpt}"
        )
        body = _chat_text(
            client,
            model,
            [
                {"role": "system", "content": _MAP_SYS},
                {"role": "user", "content": user},
            ],
        )
        summaries.append(f"## {d.filename}\n{body}")
        logger.info("map-reduce: mapped document %r (%d chars excerpt)", d.filename, len(excerpt))
    reduce_user = ollama_request_str(
        "Below are compressed notes from several documents. "
        "The final assistant must still treat them as non-authoritative notes; "
        "prefer stating uncertainty if notes conflict.\n\n" + "\n\n".join(summaries)
    )
    reduced = _chat_text(
        client,
        model,
        [
            {
                "role": "system",
                "content": "Merge the following per-document notes into one concise context block "
                "(Markdown). Deduplicate. Max ~2000 words.",
            },
            {"role": "user", "content": reduce_user},
        ],
    )
    return reduced
