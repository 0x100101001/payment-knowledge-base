from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path

from crawler.download import crawl_resource
from crawler.load_sources import load_sources
from crawler.settings import crawl_delay_seconds, project_root

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m crawler",
        description="Download documentation pages listed in sources/sources.yaml (Crawl4AI).",
    )
    src = project_root() / "sources" / "sources.yaml"
    p.add_argument(
        "--sources",
        type=Path,
        default=src,
        help=f"path to sources.yaml or sources.json (default: {src})",
    )
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--resource", type=str, metavar="ID", help="crawl a single resource id")
    g.add_argument("--all", action="store_true", help="crawl every resource from the sources file")
    p.add_argument(
        "--fail-fast",
        action="store_true",
        help="stop after the first failed page for each resource",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    root = project_root()
    sources_path = args.sources if args.sources.is_absolute() else (root / args.sources)

    try:
        delay = crawl_delay_seconds()
    except ValueError as e:
        logger.error("%s", e)
        return 1

    try:
        resources = load_sources(sources_path)
    except (OSError, ValueError) as e:
        logger.error("%s", e)
        return 1

    if args.resource:
        selected = [r for r in resources if r.id == args.resource]
        if not selected:
            logger.error("Unknown resource id %r", args.resource)
            return 1
        to_run = selected
    else:
        to_run = resources

    code = 0
    for res in to_run:
        logger.info("Crawling resource %r (%d URLs)", res.id, len(res.urls))
        rc = asyncio.run(
            crawl_resource(res, delay=delay, fail_fast=args.fail_fast),
        )
        if rc != 0:
            code = 1
    return code


if __name__ == "__main__":
    sys.exit(main())
