from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

from .probe import parse_endpoints, probe_endpoint
from .report import format_table, save_sqlite, summarize


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rpclat",
        description="Probe JSON-RPC latency and block freshness.",
    )
    parser.add_argument("endpoints", type=Path, help="file with one URL or LABEL URL per line")
    parser.add_argument("--samples", type=int, default=5, help="calls per endpoint (default: 5)")
    parser.add_argument("--timeout", type=float, default=5.0, help="request timeout in seconds (default: 5.0)")
    parser.add_argument("--db", type=Path, help="write raw samples to this sqlite file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.samples < 1:
        print("rpclat: --samples must be at least 1", file=sys.stderr)
        return 2
    if args.timeout <= 0:
        print("rpclat: --timeout must be greater than 0", file=sys.stderr)
        return 2
    try:
        endpoints = parse_endpoints(args.endpoints)
    except (OSError, ValueError) as exc:
        print(f"rpclat: {exc}", file=sys.stderr)
        return 2

    samples = []
    for endpoint in endpoints:
        samples.extend(probe_endpoint(endpoint, args.samples, args.timeout))
    print(format_table(summarize(samples)))
    if args.db is not None:
        try:
            save_sqlite(samples, args.db)
        except sqlite3.Error as exc:
            print(f"rpclat: cannot write db: {exc}", file=sys.stderr)
            return 2
    return 1 if any(sample.error for sample in samples) else 0


if __name__ == "__main__":
    raise SystemExit(main())
