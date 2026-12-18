"""Tests for the served-event timing line and the report built from it."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cline_hooks.hook_server.timings import _LINE, report, timing_line

if TYPE_CHECKING:
    from pathlib import Path


def test_the_timing_line_names_the_hook_and_parses() -> None:
    line = timing_line(0.0125, [0.005, 0.002], "PreToolUse")

    assert line == "Served total_ms=12.500 handler_ms=7.000 hook=PreToolUse"
    match = _LINE.search(f"INFO hooks.server[claude/1]: {line}")
    assert match
    assert match["hook"] == "PreToolUse"


def test_the_report_reads_old_lines_without_a_hook_name(tmp_path: Path) -> None:
    log = tmp_path / "hooks.log"
    log.write_text(
        "INFO hooks.server[claude/1]: Served total_ms=10.000 handler_ms=2.000\n"
        "INFO hooks.server[claude/1]: Served total_ms=20.000 handler_ms=4.000 hook=PreToolUse\n",
        encoding="utf-8",
    )

    assert len(report(log)) == 1
    assert "n=2" in report(log)[0]
