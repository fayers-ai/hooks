"""The hook server's per-event timing lines, and the report built from them."""

from __future__ import annotations

from collections import defaultdict
import math
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

_LINE = re.compile(
    r"\[(?P<frontend>[^\]/]*)[^\]]*\]: Served total_ms=(?P<total>[\d.]+) handler_ms=(?P<handler>[\d.]+)"
    r"(?: hook=(?P<hook>\S+))?"
)
_MS = 1000
_P99 = 99


def timing_line(total_seconds: float, handler_seconds: list[float], hook_name: str) -> str:
    """Return the log message for one served event, with `handler_ms=0.000` where no handler ran."""
    handler = sum(handler_seconds)
    return f"Served total_ms={total_seconds * _MS:.3f} handler_ms={handler * _MS:.3f} hook={hook_name}"


def _percentile(values: list[float], percent: int) -> float:
    """Return the nearest-rank percentile of `values`, which must not be empty."""
    ordered = sorted(values)
    return ordered[max(math.ceil(percent / 100 * len(ordered)) - 1, 0)]


def report(log_file: Path) -> list[str]:
    """Return one line per frontend with the event count and the p50 and p99 of total and handler time, in ms."""
    totals: dict[str, list[float]] = defaultdict(list)
    handlers: dict[str, list[float]] = defaultdict(list)
    lines = []
    for path in (*sorted(log_file.parent.glob(f"{log_file.name}.*"), reverse=True), log_file):
        lines.extend(path.read_text(encoding="utf-8", errors="replace").splitlines())
    for line in lines:
        match = _LINE.search(line)
        if match:
            totals[match["frontend"]].append(float(match["total"]))
            handlers[match["frontend"]].append(float(match["handler"]))
    return [
        f"{name:<12} n={len(totals[name])} "
        f"total p50={_percentile(totals[name], 50):.1f} p99={_percentile(totals[name], _P99):.1f} ms "
        f"handler p50={_percentile(handlers[name], 50):.1f} p99={_percentile(handlers[name], _P99):.1f} ms"
        for name in sorted(totals)
    ]


def print_timings(log_file: Path) -> int:
    """Print the report for `log_file` and its rotated files.

    Returns:
        The exit status: 0.
    """
    print("\n".join(report(log_file)) or "No served events are logged yet.")  # ruff: ignore[print]
    return 0
