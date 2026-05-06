from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

_ID_RE = re.compile(r"^[a-zA-Z0-9_-]+$")


@dataclass(frozen=True)
class Resource:
    id: str
    urls: list[str]


def _validate_resource_id(rid: str) -> None:
    if not rid or not _ID_RE.match(rid):
        raise ValueError(
            f"Invalid resource id {rid!r}: use only letters, digits, underscore, hyphen"
        )


def _normalize_resources(data: dict[str, Any]) -> list[Resource]:
    raw = data.get("resources")
    if raw is None:
        raise ValueError("Missing top-level key 'resources'")

    out: list[Resource] = []

    if isinstance(raw, dict):
        for rid, body in raw.items():
            _validate_resource_id(rid)
            if not isinstance(body, dict):
                raise ValueError(f"resources.{rid} must be a mapping with 'urls'")
            urls = body.get("urls")
            if not isinstance(urls, list) or not all(isinstance(u, str) for u in urls):
                raise ValueError(f"resources.{rid}.urls must be a list of strings")
            out.append(Resource(id=rid, urls=list(urls)))
        return out

    if isinstance(raw, list):
        for i, item in enumerate(raw):
            if not isinstance(item, dict):
                raise ValueError(f"resources[{i}] must be a mapping")
            rid = item.get("id")
            if not isinstance(rid, str):
                raise ValueError(f"resources[{i}].id must be a string")
            _validate_resource_id(rid)
            urls = item.get("urls")
            if not isinstance(urls, list) or not all(isinstance(u, str) for u in urls):
                raise ValueError(f"resources[{i}].urls must be a list of strings")
            out.append(Resource(id=rid, urls=list(urls)))
        return out

    raise ValueError("'resources' must be a dict or a list")


def load_sources(path: Path) -> list[Resource]:
    if not path.is_file():
        raise FileNotFoundError(f"Sources file not found: {path}")
    text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()
    if suffix in (".yaml", ".yml"):
        data = yaml.safe_load(text)
    elif suffix == ".json":
        data = json.loads(text)
    else:
        raise ValueError(f"Unsupported sources file type: {path}")

    if not isinstance(data, dict):
        raise ValueError("Root of sources file must be a mapping")
    return _normalize_resources(data)
