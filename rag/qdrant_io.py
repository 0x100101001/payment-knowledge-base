from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

logger = logging.getLogger(__name__)


def connect(url: str, api_key: str | None) -> QdrantClient:
    if api_key:
        return QdrantClient(url=url, api_key=api_key, prefer_grpc=False)
    return QdrantClient(url=url, prefer_grpc=False)


def ensure_collection(client: QdrantClient, name: str, vector_size: int) -> None:
    names = {c.name for c in client.get_collections().collections}
    if name in names:
        info = client.get_collection(name)
        params = info.config.params.vectors
        if params is None:
            raise RuntimeError(f"collection {name} has no vector config")
        if isinstance(params, dict):
            raise RuntimeError(f"collection {name} uses named vectors; expected a single vector")
        size = params.size
        if size is None:
            raise RuntimeError(f"cannot read vector size for collection {name}")
        if int(size) != vector_size:
            raise RuntimeError(
                f"collection {name} has vector size {size}, expected {vector_size}"
            )
        return
    client.create_collection(
        collection_name=name,
        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
    )
    logger.info("created Qdrant collection %s (dim=%s)", name, vector_size)


def delete_by_resource_id(client: QdrantClient, collection: str, resource_id: str) -> None:
    client.delete(
        collection_name=collection,
        points_selector=Filter(
            must=[FieldCondition(key="resource_id", match=MatchValue(value=resource_id))]
        ),
    )
    logger.info("deleted points in %s for resource_id=%r", collection, resource_id)


def state_point_exists(client: QdrantClient, collection: str, point_id: str) -> bool:
    res = client.retrieve(collection_name=collection, ids=[point_id], with_payload=False)
    return len(res) > 0


def upsert_state(
    client: QdrantClient,
    collection: str,
    *,
    point_id: str,
    vector: list[float],
    payload: dict[str, Any],
) -> None:
    client.upsert(
        collection_name=collection,
        points=[PointStruct(id=point_id, vector=vector, payload=payload)],
    )


def upsert_chunks(
    client: QdrantClient,
    collection: str,
    points: list[PointStruct],
    *,
    batch: int = 64,
) -> None:
    for i in range(0, len(points), batch):
        client.upsert(collection_name=collection, points=points[i : i + batch])


def zero_vector(dim: int) -> list[float]:
    return [0.0] * dim


def point_id_uuid(ns: UUID, key: str) -> str:
    """Qdrant accepts UUID strings as point ids."""
    from uuid import uuid5

    return str(uuid5(ns, key))
