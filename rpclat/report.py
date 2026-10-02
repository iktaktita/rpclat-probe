from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from .probe import Sample, latency_stats


@dataclass(frozen=True)
class Summary:
    endpoint: str
    ok: int
    failed: int
    min_ms: float | None
    median_ms: float | None
    max_ms: float | None
    latest_block: int | None


def summarize(samples: list[Sample]) -> list[Summary]:
    grouped: dict[str, list[Sample]] = {}
    for sample in samples:
        grouped.setdefault(sample.endpoint, []).append(sample)

    summaries: list[Summary] = []
    for endpoint, rows in grouped.items():
        good = [row for row in rows if row.error is None]
        values = [row.latency_ms for row in good]
        min_ms, median_ms, max_ms = latency_stats(values)
        blocks = [row.block for row in good if row.block is not None]
        summaries.append(
            Summary(
                endpoint=endpoint,
                ok=len(good),
                failed=len(rows) - len(good),
                min_ms=min_ms,
                median_ms=median_ms,
                max_ms=max_ms,
                latest_block=max(blocks) if blocks else None,
            )
        )
    return summaries


def _fmt(value: float | None) -> str:
    return "-" if value is None else f"{value:.1f}"


def format_table(summaries: list[Summary]) -> str:
    header = f"{'endpoint':<20} {'ok':>3} {'fail':>4} {'min':>7} {'med':>7} {'max':>7} {'block':>10}"
    lines = [header, "-" * len(header)]
    for item in summaries:
        block = "-" if item.latest_block is None else str(item.latest_block)
        lines.append(
            f"{item.endpoint[:20]:<20} {item.ok:>3} {item.failed:>4} "
            f"{_fmt(item.min_ms):>7} {_fmt(item.median_ms):>7} {_fmt(item.max_ms):>7} {block:>10}"
        )
    return "\n".join(lines)


def save_sqlite(samples: list[Sample], path: Path) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.execute(
            """
            create table if not exists samples (
                endpoint text not null,
                sample_index integer not null,
                latency_ms real not null,
                block integer,
                error text
            )
            """
        )
        connection.executemany(
            "insert into samples (endpoint, sample_index, latency_ms, block, error) values (?, ?, ?, ?, ?)",
            [(s.endpoint, s.index, s.latency_ms, s.block, s.error) for s in samples],
        )
        connection.commit()
    finally:
        connection.close()
