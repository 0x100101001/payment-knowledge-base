from __future__ import annotations

import argparse
import logging
import sys

from rag.read import main as read_main
from rag.settings import ensure_env_loaded
from rag.write import run_write

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s %(message)s",
)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="python -m rag",
        description="RAG: index crawled docs into Qdrant (write) and interactive read (read).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    w = sub.add_parser("write", help="index latest snapshots (LATEST) into Qdrant")
    w.add_argument(
        "--resource",
        type=str,
        metavar="ID",
        help="only this resource id (directory under sources/ with LATEST)",
    )
    w.add_argument(
        "--dry-run",
        action="store_true",
        help="log chunk counts only; no Ollama/Qdrant calls",
    )
    w.add_argument(
        "--force-thinking",
        action="store_true",
        help="regenerate all *.thinking.md in snapshot even if they exist",
    )
    w.set_defaults(_fn=_cmd_write)

    r = sub.add_parser("read", help="interactive Q&A over indexed sources (Qdrant + Ollama)")
    r.set_defaults(_fn=_cmd_read)

    args = p.parse_args(argv)
    return args._fn(args)


def _cmd_write(args: argparse.Namespace) -> int:
    ensure_env_loaded()
    return run_write(
        resource_filter=args.resource,
        dry_run=args.dry_run,
        force_thinking=args.force_thinking,
    )


def _cmd_read(_args: argparse.Namespace) -> int:
    ensure_env_loaded()
    return read_main()


if __name__ == "__main__":
    sys.exit(main())
