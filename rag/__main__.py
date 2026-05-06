from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="python -m rag",
        description="RAG pipeline (not implemented yet).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    w = sub.add_parser("write", help="index markdown files (not implemented)")
    w.set_defaults(_fn=_stub_write)

    r = sub.add_parser("read", help="interactive console (not implemented)")
    r.set_defaults(_fn=_stub_read)

    args = p.parse_args(argv)
    return args._fn()


def _stub_write() -> int:
    print("rag write: not implemented yet (markdown indexing).", file=sys.stderr)
    return 0


def _stub_read() -> int:
    print("rag read: not implemented yet (interactive console).", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
