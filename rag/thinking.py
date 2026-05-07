from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from ollama import Client

from rag.chunking import chunk_text
from rag.settings import ollama_chat_model, ollama_host, rag_thinking_max_input_chars

logger = logging.getLogger(__name__)

_THINKING_SUFFIX = ".thinking.md"

SYSTEM_PROMPT = """You analyze technical documentation in Markdown. Your output is ONLY Markdown (no JSON). Do not invent facts beyond the source text.

The answer MUST contain these headings in this exact order:

## Summary

## Topics

## Example questions

Under ## Summary write 3–8 short sentences about what the page is for.
Under ## Topics use a Markdown bullet list of concrete topics or capabilities.
Under ## Example questions use a Markdown bullet list of natural user questions this page answers.

You MAY start with optional YAML front matter (lines between ---) including keys: url, source_file, thinking_model, created_at (ISO-8601). Then a blank line, then the headings.

Do not wrap the entire response in a Markdown code fence."""

SYSTEM_PROMPT_FRAGMENT = """You analyze ONE contiguous FRAGMENT of a longer technical documentation page (Markdown). Your output is ONLY Markdown. Do not invent facts beyond THIS fragment.

The answer MUST contain these headings in this exact order:

## Summary

## Topics

## Example questions

Describe only what appears in THIS fragment: under ## Summary say what this part covers; under ## Topics list topics from this fragment; under ## Example questions list questions this fragment helps answer.

Do NOT include YAML front matter in your answer. Do not wrap the entire response in a Markdown code fence."""


def thinking_path_for_source_md(source_md_name: str) -> str:
    """e.g. abc123.md -> abc123.thinking.md"""
    p = Path(source_md_name)
    return f"{p.stem}{_THINKING_SUFFIX}"


def _chat(client: Client, chat_model: str, system: str, user: str) -> str:
    resp = client.chat(
        model=chat_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    content = (resp.message.content or "").strip()
    if not content:
        raise RuntimeError("empty response from thinking model")
    return content


def generate_thinking_markdown(
    *,
    client: Client,
    chat_model: str,
    source_md: str,
    url: str,
    source_file: str,
    resource_id: str,
    crawl_ts: str,
) -> str:
    user = (
        f"context:\n- resource_id: {resource_id}\n- crawl_timestamp: {crawl_ts}\n"
        f"- url: {url}\n- source_file: {source_file}\n\n"
        f"--- Source markdown ---\n\n{source_md}"
    )
    return _chat(client, chat_model, SYSTEM_PROMPT, user)


def generate_thinking_fragment(
    *,
    client: Client,
    chat_model: str,
    fragment_md: str,
    url: str,
    source_file: str,
    resource_id: str,
    crawl_ts: str,
    fragment_index: int,
    fragment_total: int,
) -> str:
    user = (
        f"context:\n- resource_id: {resource_id}\n- crawl_timestamp: {crawl_ts}\n"
        f"- url: {url}\n- source_file: {source_file}\n"
        f"- source_fragment: {fragment_index + 1} of {fragment_total} (same page, split for size limits)\n\n"
        f"--- Source markdown (fragment only) ---\n\n{fragment_md}"
    )
    return _chat(client, chat_model, SYSTEM_PROMPT_FRAGMENT, user)


def ensure_thinking_file(
    snapshot_dir: Path,
    *,
    url: str,
    source_md_name: str,
    source_body: str,
    client: Client,
    chat_model: str,
    resource_id: str,
    crawl_ts: str,
    force: bool,
) -> Path:
    rel = thinking_path_for_source_md(source_md_name)
    out = snapshot_dir / rel
    if out.is_file() and not force:
        logger.info("skip thinking (exists): %s", out)
        return out

    max_chars = rag_thinking_max_input_chars()
    parts = chunk_text(source_body, max_chars) if len(source_body) > max_chars else [source_body]
    n = len(parts)
    logger.info("thinking: %s (%d source fragment(s), max_input_chars=%d)", out, n, max_chars)

    if n == 1:
        text = generate_thinking_markdown(
            client=client,
            chat_model=chat_model,
            source_md=parts[0],
            url=url,
            source_file=source_md_name,
            resource_id=resource_id,
            crawl_ts=crawl_ts,
        )
        out.write_text(text.strip() + "\n", encoding="utf-8")
        return out

    pieces: list[str] = []
    for i, frag in enumerate(parts):
        logger.info("thinking fragment %d/%d for %s", i + 1, n, source_md_name)
        piece = generate_thinking_fragment(
            client=client,
            chat_model=chat_model,
            fragment_md=frag,
            url=url,
            source_file=source_md_name,
            resource_id=resource_id,
            crawl_ts=crawl_ts,
            fragment_index=i,
            fragment_total=n,
        )
        pieces.append(f"## Thinking source fragment {i + 1} / {n}\n\n{piece.strip()}")

    created = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    header = (
        "---\n"
        f"url: {url}\n"
        f"source_file: {source_md_name}\n"
        f"resource_id: {resource_id}\n"
        f"source_crawl_timestamp: {crawl_ts}\n"
        f"thinking_model: {chat_model}\n"
        f"thinking_source_fragments: {n}\n"
        f"created_at: {created}\n"
        "---\n\n"
    )
    out.write_text(header + "\n\n".join(pieces) + "\n", encoding="utf-8")
    return out


def run_thinking_for_snapshot(
    snapshot_dir: Path,
    run_urls: list[dict],
    *,
    resource_id: str,
    crawl_ts: str,
    force: bool,
) -> None:
    client = Client(host=ollama_host())
    model = ollama_chat_model()
    for rec in run_urls:
        if not rec.get("success"):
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
        ensure_thinking_file(
            snapshot_dir,
            url=url,
            source_md_name=fname,
            source_body=body,
            client=client,
            chat_model=model,
            resource_id=resource_id,
            crawl_ts=crawl_ts,
            force=force,
        )
