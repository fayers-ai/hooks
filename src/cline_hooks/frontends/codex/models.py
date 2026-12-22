"""Codex's payload models: where its raw tool input differs from Claude Code's."""

from __future__ import annotations

import re
from typing import Any

from pydantic import model_validator

from cline_hooks.core.payload import ToolParams

_PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.MULTILINE)


def patch_paths(patch: str) -> list[str]:
    """List the paths a Codex patch adds, updates, deletes or moves to, in order, without repeats.

    Returns:
        The affected paths.
    """
    return list(dict.fromkeys(_PATCH_PATH.findall(patch)))


class CodexApplyPatchParams(ToolParams):
    """Parameters for a Codex `apply_patch` call, whose `command` holds the patch text."""

    path: str | None = None
    paths: list[str] | None = None
    diff: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _from_patch(cls, data: dict[str, Any]) -> dict[str, Any]:
        patch = data.get("command")
        if not isinstance(patch, str) or not patch:
            return data
        paths = patch_paths(patch)
        return {**data, "paths": paths, "path": paths[0] if paths else None, "diff": patch}
