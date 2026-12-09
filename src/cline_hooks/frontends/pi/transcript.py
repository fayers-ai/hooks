"""Pi's transcript reader: its session JSONL, a tree of entries linked by `parentId`."""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cline_hooks.core.host.transcript import TranscriptReader, latest_entry_field, parse_entry

if TYPE_CHECKING:
    from collections.abc import Iterator


class PiTranscriptReader(TranscriptReader):
    """Reads the active branch of pi's session JSONL."""

    title_command = "/name"

    def context_tokens(self, transcript_path: str) -> int | None:
        """Return None - pi's bridge reports the context usage itself.

        Returns:
            None, always.
        """
        return None

    def turn_assistant_text(self, transcript_path: str) -> str:
        """Return the assistant text written since the last user prompt on the active branch.

        Args:
            transcript_path: Path to the session JSONL file.

        Returns:
            Newline-joined assistant text, or "" if the file is unreadable or has none.
        """
        texts: list[str] = []
        for entry in _branch_from_leaf(transcript_path):
            role = _role(entry)
            if role == "user":
                break
            if role == "assistant":
                texts[:0] = _text_blocks(entry["message"])
        return "\n".join(texts)

    def session_title(self, transcript_path: str) -> str | None:
        """Return the latest session name set with `/name`, `--name` or an extension.

        Args:
            transcript_path: Path to the session JSONL file.

        Returns:
            The name, "" if none is set, or None if the file is unreadable.
        """
        return latest_entry_field(transcript_path, "session_info", "name")

    def custom_entries(self, transcript_path: str, custom_type: str) -> list[tuple[str, Any]]:
        """Return the id and data of each `custom` entry of one `customType` on the active branch, oldest first.

        Args:
            transcript_path: Path to the session JSONL file.
            custom_type: The `customType` the extension saved the entry under.

        Returns:
            Each matching entry's (id, data), or [] if the file is unreadable or has none.
        """
        return [
            (entry["id"], entry.get("data"))
            for entry in reversed(list(_branch_from_leaf(transcript_path)))
            if entry.get("type") == "custom" and entry.get("customType") == custom_type
        ]


def _branch_from_leaf(transcript_path: str) -> Iterator[dict[str, Any]]:
    """Yield the entries from the last entry back to the root, following `parentId`.

    Args:
        transcript_path: Path to the session JSONL file.

    Yields:
        Each entry on the active branch, newest first, or none if the file is unreadable.
    """
    with contextlib.suppress(OSError), Path(transcript_path).open("rb") as handle:
        offsets: dict[str, tuple[str | None, int]] = {}
        leaf_id: str | None = None
        offset = 0
        for line in handle:
            entry = parse_entry(line)
            if entry is not None and entry.get("type") != "session" and isinstance(entry.get("id"), str):
                parent_id = entry.get("parentId")
                offsets[entry["id"]] = (parent_id if isinstance(parent_id, str) else None, offset)
                leaf_id = entry["id"]
            offset += len(line)
        seen: set[str] = set()
        while leaf_id in offsets and leaf_id not in seen:
            seen.add(leaf_id)
            leaf_id, start = offsets[leaf_id]
            handle.seek(start)
            entry = parse_entry(handle.readline())
            if entry is not None:
                yield entry


def _role(entry: dict[str, Any]) -> str | None:
    """Return the role of a message entry, or None for any other entry."""
    message = entry.get("message")
    if entry.get("type") != "message" or not isinstance(message, dict):
        return None
    role = message.get("role")
    return role if isinstance(role, str) else None


def _text_blocks(message: dict[str, Any]) -> list[str]:
    """Return the text of every text block in a message's content."""
    content = message.get("content")
    if not isinstance(content, list):
        return []
    return [
        block["text"]
        for block in content
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
    ]
