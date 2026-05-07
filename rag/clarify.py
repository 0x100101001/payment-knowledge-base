from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Sequence

from ollama import Client

from rag.ollama_safe import ollama_request_str

logger = logging.getLogger(__name__)

_SYSTEM = """You help prepare a retrieval query for a technical knowledge base (payment / web docs).
Reply with a single JSON object only (no markdown fences), keys:
- "needs_clarification": boolean
- "question_to_user": string or null
- "search_query": string — concise text for semantic / vector retrieval (keywords + short paraphrase).

Bias strongly toward needs_clarification=false: if the user gave any concrete topic (product, API, regulation, etc.), that is enough to search.
Only set needs_clarification=true when the message is empty, pure gibberish, or so generic that no retrieval keywords exist.
When in doubt, set needs_clarification=false and still output a best-effort search_query from the whole transcript.

For search_query: reflect the user's intent. If they ask for an example (sample request, JSON body, curl, "приклад"), add retrieval terms like example, sample, request body, JSON, payload alongside the API/topic name so relevant chunks rank higher.

Do not include any text outside the JSON object."""

_SYSTEM_NO_FOLLOWUP = (
    _SYSTEM
    + "\n\nHard rule for this turn: needs_clarification MUST be false. "
    "The user already answered a clarification (or follow-up questions are disabled). "
    "Merge all user messages in the conversation into one search_query. "
    "question_to_user MUST be null."
)


@dataclass(frozen=True)
class ClarifyResult:
    needs_clarification: bool
    question_to_user: str | None
    search_query: str


def _extract_json_object(raw: str) -> dict[str, Any] | None:
    s = raw.strip()
    m = re.search(r"\{[\s\S]*\}\s*$", s)
    if m:
        s = m.group(0)
    try:
        obj = json.loads(s)
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def run_clarify(
    client: Client,
    model: str,
    conversation: Sequence[dict[str, Any]],
    *,
    permit_user_question: bool = True,
) -> ClarifyResult:
    """Uses the latest user message in `conversation` together with prior turns."""
    sys = _SYSTEM if permit_user_question else _SYSTEM_NO_FOLLOWUP
    msgs: list[dict[str, Any]] = [{"role": "system", "content": sys}]
    for m in conversation:
        role = m.get("role")
        content = m.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            msgs.append({"role": role, "content": ollama_request_str(content)})
    try:
        resp = client.chat(model=model, messages=msgs, stream=False, format="json")
    except Exception:
        logger.exception("clarify chat failed")
        fb = (
            combined_user_search_query(conversation)
            if not permit_user_question
            else _fallback_search_query(conversation)
        )
        return ClarifyResult(False, None, fb)
    content = resp.message.content if resp.message else ""
    if not isinstance(content, str):
        fb = (
            combined_user_search_query(conversation)
            if not permit_user_question
            else _fallback_search_query(conversation)
        )
        return ClarifyResult(False, None, fb)
    obj = _extract_json_object(content)
    if not obj:
        logger.warning("clarify: could not parse JSON, using raw user line")
        fb = (
            combined_user_search_query(conversation)
            if not permit_user_question
            else _fallback_search_query(conversation)
        )
        return ClarifyResult(False, None, fb)
    need = obj.get("needs_clarification", False)
    if isinstance(need, str):
        needs = need.strip().lower() in ("true", "1", "yes", "on")
    else:
        needs = bool(need)
    q = obj.get("question_to_user")
    question = q.strip() if isinstance(q, str) and q.strip() else None
    sq = obj.get("search_query")
    if isinstance(sq, str) and sq.strip():
        search = sq.strip()
    else:
        search = (
            combined_user_search_query(conversation)
            if not permit_user_question
            else _fallback_search_query(conversation)
        )
    if needs and not question:
        needs = False
    if not permit_user_question:
        needs = False
        question = None
    search = ollama_request_str(search)
    question = ollama_request_str(question) if question else None
    return ClarifyResult(needs, question if needs else None, search)


def _fallback_search_query(conversation: Sequence[dict[str, Any]]) -> str:
    for m in reversed(list(conversation)):
        if m.get("role") == "user" and isinstance(m.get("content"), str):
            return ollama_request_str(m["content"].strip())
    return ""


def combined_user_search_query(conversation: Sequence[dict[str, Any]]) -> str:
    """All user lines in order, for retrieval when clarify must not ask again."""
    parts: list[str] = []
    for m in conversation:
        if m.get("role") == "user" and isinstance(m.get("content"), str):
            t = m["content"].strip()
            if t:
                parts.append(t)
    return ollama_request_str("\n".join(parts))
