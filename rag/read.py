from __future__ import annotations

import logging
import sys
from typing import Any

from ollama import Client
from qdrant_client import QdrantClient

from rag.assemble import AssembledDoc, assemble_top_documents
from rag.clarify import combined_user_search_query, run_clarify
from rag.context_budget import pack_documents
from rag.embed_ollama import default_embed_model, embed_texts, make_client
from rag.ollama_safe import ollama_request_str
from rag.qdrant_io import connect
from rag.read_map_reduce import map_reduce_context
from rag.retrieve import group_by_document, search_hits
from rag.read_ui import ReadUI, StepState, quiet_rag_loggers_for_ui
from rag.settings import (
    ensure_env_loaded,
    ollama_read_model,
    qdrant_api_key,
    qdrant_url,
    rag_qdrant_collection,
    rag_read_clarify_enabled,
    rag_read_clarify_max_prompts,
    rag_read_map_reduce_enabled,
    rag_read_max_context_chars,
    rag_read_top_docs,
    rag_read_top_hits,
)

logger = logging.getLogger(__name__)

_FINAL_SYSTEM = """You are the final assistant in a RAG pipeline.

Rules:
- Use ONLY the retrieved reference block (user message starting with "REFERENCE") for facts. Do not invent URLs, hosts, IDs, headers, or JSON fields that are not stated or clearly implied there.
- NEVER dump the raw reference back (full page text, nav chrome, cookie banners, "### Document" headers). Synthesize into a readable answer.
- Do NOT begin your reply with the words "CONTEXT" or "REFERENCE" or "### Document".
- Match the language of the user's last question when reasonable. Use Markdown: short intro, bullets, code fences where useful.

Completeness (default style):
- Prefer answers that are **practically complete**, not bare minimum. Add a line or two of explanation so the user understands what to do.
- For API / HTTP examples: include **every concrete detail that appears in REFERENCE** — e.g. full URL if given, or path plus the documented base/host if REFERENCE states both; HTTP method; important headers or auth notes if mentioned; sample body when present. If only a path is documented, show the path and say the base URL comes from the official host in REFERENCE (quote it if present).
- If the user asks for an example (приклад, sample, curl, JSON), give a **workable** example using REFERENCE; surround JSON/curl in fenced code blocks. If something is missing from REFERENCE (e.g. no full URL), say what is missing instead of guessing.

Intent:
- Address the latest user question and question type; on follow-ups, do not repeat an earlier generic answer — answer the new ask.
- Do not add your own "Джерела/Sources" URL list; the app will append canonical page links from the index after your reply.

The reference is not your earlier message; do not echo it."""


def _answer(
    client: Client,
    model: str,
    *,
    conversation: list[dict[str, Any]],
    context_block: str,
    map_reduced: bool,
) -> str:
    # Long context must not be a second `system` message — many local models echo it instead of answering.
    ref_label = (
        "REFERENCE (map-reduced notes from indexed sources; DO NOT reproduce verbatim).\n\n"
        if map_reduced
        else "REFERENCE (verbatim excerpts from indexed sources; DO NOT reproduce verbatim).\n\n"
    )
    ref_body = ollama_request_str(ref_label + context_block)
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": _FINAL_SYSTEM},
        {"role": "user", "content": ref_body},
    ]
    for m in conversation:
        role = m.get("role")
        content = m.get("content")
        if role in ("user", "assistant") and isinstance(content, str):
            msgs.append({"role": role, "content": ollama_request_str(content)})
    focus = _last_user_text(conversation)
    msgs.append(
        {
            "role": "user",
            "content": ollama_request_str(
                "Primary question to answer now (prioritize THIS over repeating a generic overview):\n"
                f"{focus}\n\n"
                "Use the REFERENCE block only as evidence. Give a **complete, explained** answer when possible "
                "(URLs, method, headers, body — only if present in REFERENCE). Do not paste REFERENCE verbatim."
            ),
        },
    )
    resp = client.chat(model=model, messages=msgs, stream=False)
    out = resp.message.content if resp.message else ""
    return out if isinstance(out, str) else ""


def _last_user_text(conversation: list[dict[str, Any]]) -> str:
    for m in reversed(conversation):
        if m.get("role") == "user" and isinstance(m.get("content"), str):
            return ollama_request_str(m["content"].strip())
    return ""


def _sources_footer(assembled: list[AssembledDoc]) -> str:
    """Markdown block: page URLs (and resource id) used to build context."""
    if not assembled:
        return ""
    seen: set[str] = set()
    lines: list[str] = []
    for d in assembled:
        u = (d.url or "").strip()
        if not u or u in seen:
            continue
        seen.add(u)
        fn = (d.filename or "").strip() or "(page)"
        rid = (d.resource_id or "").strip()
        ts = (d.crawl_ts or "").strip()
        meta = f"`{rid}`"
        if ts:
            meta += f", crawl `{ts}`"
        lines.append(f"- [{fn}]({u}) — resource {meta}")
    if not lines:
        return ""
    body = "\n".join(lines)
    return f"\n\n---\n\n**Джерела (сторінки з індексу):**\n\n{body}"


def _clarify_loop(
    ollama: Client,
    read_model: str,
    conversation: list[dict[str, Any]],
    ui: ReadUI,
    step: StepState,
    *,
    clarify_enabled: bool,
    debug: bool,
    max_clarify_prompts: int,
) -> str:
    if not clarify_enabled:
        # Caller marks "clarify" complete after "query" — no interactive step.
        return _last_user_text(conversation)
    prompts_shown = 0
    try:
        for _guard in range(16):
            permit = prompts_shown < max_clarify_prompts
            r = run_clarify(ollama, read_model, conversation, permit_user_question=permit)
            if debug:
                print(
                    f"[debug] clarify permit={permit!r} needs={r.needs_clarification!r} "
                    f"search_query={r.search_query!r}",
                    file=sys.stderr,
                    flush=True,
                )
            if not r.needs_clarification:
                sq = ollama_request_str(r.search_query.strip())
                if not sq:
                    sq = combined_user_search_query(conversation) or _last_user_text(conversation)
                ui.complete_phase(step, "clarify")
                return sq
            if not permit:
                sq = ollama_request_str(r.search_query.strip())
                if not sq:
                    sq = combined_user_search_query(conversation) or _last_user_text(conversation)
                ui.complete_phase(step, "clarify")
                return sq
            q = r.question_to_user or "Уточніть, будь ласка: що саме вас цікавить?"
            ans = ui.prompt_clarify(step, q)
            conversation.append({"role": "user", "content": ollama_request_str(ans)})
            prompts_shown += 1
        out = combined_user_search_query(conversation) or _last_user_text(conversation)
        ui.complete_phase(step, "clarify")
        return out
    except EOFError:
        ui.complete_phase(step, "clarify")
        raise


def run_read_session(
    *,
    ollama: Client,
    qclient: QdrantClient,
    collection: str,
    embed_model: str,
    read_model: str,
    top_hits: int,
    top_docs: int,
    max_context: int,
    clarify_enabled: bool,
    map_reduce_enabled: bool,
    debug: bool,
    max_clarify_prompts: int,
    ui: ReadUI,
) -> None:
    conversation: list[dict[str, Any]] = []
    step_state = StepState()
    ui.welcome()

    while True:
        try:
            ui.start_new_turn(step_state)
            while True:
                raw = ui.read_main_query(step_state)
                if raw == "":
                    raise EOFError
                if not raw.strip():
                    ui.print_info("Введіть питання або команду (/help)")
                    continue
                cmd = raw.strip()
                if cmd in ("/exit", "exit", "quit"):
                    return
                if cmd == "/help":
                    ui.print_help()
                    continue
                if cmd == "/clear":
                    conversation.clear()
                    ui.print_info("Історію діалогу очищено.")
                    continue
                if cmd == "/debug":
                    debug = not debug
                    ui.print_info(f"Debug: {'on' if debug else 'off'} → stderr")
                    continue
                break

            ui.complete_phase(step_state, "query")
            conversation.append({"role": "user", "content": ollama_request_str(raw)})

            if not clarify_enabled:
                ui.complete_phase(step_state, "clarify")

            search_query = _clarify_loop(
                ollama,
                read_model,
                conversation,
                ui,
                step_state,
                clarify_enabled=clarify_enabled,
                debug=debug,
                max_clarify_prompts=max_clarify_prompts,
            )
        except EOFError:
            ui.console.print()
            break
        except KeyboardInterrupt:
            ui.console.print()
            ui.print_info("Перервано.")
            break

        if debug:
            print(f"[debug] search_query={search_query!r}", file=sys.stderr, flush=True)

        ui.show_search_line(search_query)

        emb_fail = False
        context_block = ""
        map_used = False
        assembled: list[AssembledDoc] = []

        ui.set_phase(
            step_state,
            "thinking",
            subtitle="[dim]Ембедінг · Qdrant · збір документів і контексту[/]",
        )
        with ui.thinking():
            vecs, _dim = embed_texts(ollama, embed_model, [search_query])
            if not vecs:
                emb_fail = True
            else:
                hits = search_hits(qclient, collection, vecs[0], limit=top_hits)
                groups = group_by_document(hits)
                assembled = assemble_top_documents(qclient, collection, groups, top_docs=top_docs)
                total_raw = sum(len(d.text) for d in assembled)
                map_used = bool(map_reduce_enabled and assembled and total_raw > max_context)
                if not assembled:
                    context_block = "(No documents retrieved from the index for this query.)"
                elif map_used:
                    context_block = map_reduce_context(
                        ollama,
                        read_model,
                        user_question=search_query,
                        docs=assembled,
                    )
                else:
                    context_block, _packed = pack_documents(assembled, max_chars=max_context)

        ui.complete_phase(step_state, "thinking")

        if emb_fail:
            ui.print_info("Помилка ембедінгу (Ollama).")
            continue

        ui.set_phase(
            step_state,
            "answer",
            subtitle="[dim]Фінальна відповідь за джерелами з індексу[/]",
        )
        try:
            with ui.generating_answer():
                reply = _answer(
                    ollama,
                    read_model,
                    conversation=conversation,
                    context_block=context_block,
                    map_reduced=map_used,
                )
        except Exception:
            logger.exception("answer chat failed")
            reply = "(Answer step failed; see logs.)"
        footer = _sources_footer(assembled)
        if footer:
            reply = f"{reply.rstrip()}{footer}"
        ui.complete_phase(step_state, "answer")
        ui.print_answer(reply)
        conversation.append({"role": "assistant", "content": reply})


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    quiet_rag_loggers_for_ui()
    ensure_env_loaded()
    embed_model = default_embed_model()
    read_model = ollama_read_model()
    top_hits = rag_read_top_hits()
    top_docs = rag_read_top_docs()
    max_context = rag_read_max_context_chars()
    clarify_enabled = rag_read_clarify_enabled()
    max_clarify_prompts = rag_read_clarify_max_prompts()
    map_reduce_enabled = rag_read_map_reduce_enabled()
    collection = rag_qdrant_collection()
    ollama = make_client()
    vecs, dim = embed_texts(ollama, embed_model, ["dimension-probe"])
    if dim <= 0 or not vecs:
        logger.error("could not determine embedding dimension from Ollama")
        return 1
    qclient = connect(qdrant_url(), qdrant_api_key())
    debug = False
    ui = ReadUI()
    try:
        run_read_session(
            ollama=ollama,
            qclient=qclient,
            collection=collection,
            embed_model=embed_model,
            read_model=read_model,
            top_hits=top_hits,
            top_docs=top_docs,
            max_context=max_context,
            clarify_enabled=clarify_enabled,
            map_reduce_enabled=map_reduce_enabled,
            debug=debug,
            max_clarify_prompts=max_clarify_prompts,
            ui=ui,
        )
    except KeyboardInterrupt:
        print("\n(interrupted)", flush=True)
        return 130
    return 0
