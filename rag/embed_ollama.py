from __future__ import annotations

import logging
from typing import Sequence

from ollama import Client

from rag.ollama_safe import ollama_request_str
from rag.settings import ollama_embed_model, ollama_host

logger = logging.getLogger(__name__)

_DEFAULT_BATCH = 32


def embed_texts(client: Client, model: str, texts: Sequence[str]) -> tuple[list[list[float]], int]:
    """Returns (list of embedding vectors, dimension)."""
    if not texts:
        return [], 0
    out: list[list[float]] = []
    dim = 0
    batch = list(texts)
    for i in range(0, len(batch), _DEFAULT_BATCH):
        chunk = [ollama_request_str(t) for t in batch[i : i + _DEFAULT_BATCH]]
        resp = client.embed(model=model, input=chunk)
        embs = resp.embeddings
        if not embs:
            raise RuntimeError("empty embeddings from Ollama")
        for vec in embs:
            if dim == 0:
                dim = len(vec)
            elif len(vec) != dim:
                raise RuntimeError("inconsistent embedding dimensions from Ollama")
            out.append(list(vec))
    return out, dim


def make_client() -> Client:
    return Client(host=ollama_host())


def default_embed_model() -> str:
    return ollama_embed_model()
