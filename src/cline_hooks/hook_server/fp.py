"""The fingerprint of the installed cline-hooks code, which tells a server it is stale."""

from __future__ import annotations

from pathlib import Path


def fingerprint_files() -> tuple[str, list[Path]]:
    """Return the cline-hooks version and the RECORD files of cline-hooks and of every plugin distribution.

    Returns:
        The version and the RECORD paths.
    """
    from importlib.metadata import (  # ruff: ignore[import-outside-top-level]
        PathDistribution,
        distribution,
        entry_points,
    )

    own = distribution("cline-hooks")
    dists = [own, *(ep.dist for ep in entry_points(group="cline_hooks") if ep.dist is not None)]
    records = [
        Path(str(dist._path)) / "RECORD"  # ruff: ignore[private-member-access]
        for dist in dists
        if isinstance(dist, PathDistribution)
    ]
    return own.version, records


def fingerprint(version: str, records: list[Path]) -> str:
    """Return `version` plus the mtime of each RECORD file and of each folder holding their distributions.

    A RECORD changes on each reinstall, and a folder changes when a distribution is added to it or removed.

    Returns:
        The fingerprint.
    """
    mtimes = []
    for path in [*records, *dict.fromkeys(record.parent.parent for record in records)]:
        try:
            mtimes.append(str(path.stat().st_mtime_ns))
        except OSError:
            mtimes.append("-")
    return "|".join([version, *mtimes])
