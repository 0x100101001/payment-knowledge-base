from __future__ import annotations

import asyncio
import hashlib
import importlib.metadata
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig

from crawler.load_sources import Resource
from crawler.settings import crawl_delay_seconds, project_root

logger = logging.getLogger(__name__)


def _url_to_filename(url: str) -> str:
    h = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return f"{h}.md"


def _crawl4ai_version() -> str:
    try:
        return importlib.metadata.version("crawl4ai")
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


async def crawl_resource(
    resource: Resource,
    *,
    delay: float | None = None,
    fail_fast: bool = False,
) -> int:
    """Crawl all URLs for one resource. Returns process exit code (0 or 1)."""
    delay = crawl_delay_seconds() if delay is None else delay
    root = project_root()
    sources_base = root / "sources"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_dir = sources_base / resource.id / stamp
    out_dir.mkdir(parents=True, exist_ok=True)

    browser_config = BrowserConfig(
        headless=True,
        browser_type="chromium",
        ignore_https_errors=True,
        light_mode=True,
        viewport_width=1280,
        viewport_height=720,
    )
    run_config = CrawlerRunConfig(cache_mode=CacheMode.BYPASS)

    url_records: list[dict[str, Any]] = []
    any_success = False

    async with AsyncWebCrawler(config=browser_config) as crawler:
        for i, url in enumerate(resource.urls):
            fname = _url_to_filename(url)
            fpath = out_dir / fname
            err: str | None = None
            ok = False
            try:
                result = await crawler.arun(url, config=run_config)
                ok = bool(result and result.success)
                if ok:
                    body = str(result.markdown) if result.markdown is not None else ""
                    fpath.write_text(body, encoding="utf-8")
                    any_success = True
                else:
                    err = (result.error_message if result else "no result") or "failed"
                    fpath.write_text("", encoding="utf-8")
            except Exception as e:  # noqa: BLE001
                err = str(e)
                logger.exception("Crawl failed for %s", url)
                fpath.write_text("", encoding="utf-8")

            url_records.append(
                {
                    "url": url,
                    "success": ok,
                    "file": fname,
                    "error": err,
                }
            )

            if fail_fast and not ok:
                break

            if i < len(resource.urls) - 1 and delay > 0:
                await asyncio.sleep(delay)

    run_meta = {
        "resource_id": resource.id,
        "timestamp": stamp,
        "crawl4ai_version": _crawl4ai_version(),
        "urls": url_records,
    }
    (out_dir / "run.json").write_text(
        json.dumps(run_meta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    if any_success:
        latest_path = sources_base / resource.id / "LATEST"
        latest_path.write_text(stamp + "\n", encoding="utf-8")
        return 0
    return 1
