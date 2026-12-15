"""The transcript-reading capability a frontend may provide.

Every frontend writes its transcript in its own format, and some write none,
so a frontend hangs its own reader off `Protocol.transcript` and the rest keep
the `NULL_TRANSCRIPT` default.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path


class TranscriptReader(ABC):
    """Reads one frontend's transcript format."""

    @abstractmethod
    def context_tokens(self, transcript_path: str) -> int | None:
        """Return the context-token count the transcript's latest turn reports.

        Args:
            transcript_path: Path to the transcript, as named by the payload.

        Returns:
            The token count, or None if it cannot be determined.
        """

    @abstractmethod
    def turn_assistant_text(self, transcript_path: str) -> str:
        """Return the assistant text written since the last real user prompt.

        Args:
            transcript_path: Path to the transcript, as named by the payload.

        Returns:
            This turn's assistant text, or "" if it cannot be read.
        """

    def subagent_context_tokens(self, transcript_path: str, agent_id: str) -> int | None:
        """Return the context-token count from a subagent's own transcript.

        Only meaningful for a frontend that gives each subagent its own
        transcript file; a frontend without one leaves this at the default.

        Args:
            transcript_path: Path to the main session's transcript, as named
                by the payload.
            agent_id: The subagent's own agent id.

        Returns:
            The token count, or None if this frontend has no subagent
            transcript, or it cannot be determined.
        """
        return None

    def custom_entries(self, transcript_path: str, custom_type: str) -> list[tuple[str, Any]]:
        """Return the id and data of each extension entry of one type, oldest first.

        Args:
            transcript_path: Path to the transcript, as named by the payload.
            custom_type: The entry type the extension saved it under.

        Returns:
            Each matching entry's (id, data), or [] if this frontend saves none.
        """
        return []

    def session_usage(self, transcript_path: str) -> dict[str, dict[str, int]] | None:
        """Return the session's milliseconds waited per tool name and its token totals, with no other text.

        Args:
            transcript_path: Path to the transcript, as named by the payload.

        Returns:
            `{"tool_wait_ms": {tool: ms}, "tokens": {"input" | "output" | "cache_write": n}}`,
            or None if this frontend's transcript carries no usage or cannot be read.
        """
        return None

    def is_teammate(self, transcript_path: str) -> bool:
        """Return True if the transcript belongs to an agent-team teammate running as its own session.

        Args:
            transcript_path: Path to the transcript, as named by the payload.

        Returns:
            True for a teammate transcript, False otherwise or if it cannot be determined.
        """
        return False

    def team_lead_session_id(self, transcript_path: str) -> str | None:
        """Return the session id of the lead of the team a teammate transcript belongs to.

        Args:
            transcript_path: Path to the transcript, as named by the payload.

        Returns:
            The lead's session id, or None if not a teammate or it cannot be determined.
        """
        return None

    def subagent_report(self, transcript_path: str, agent_id: str) -> str:
        """Return the final report a subagent wrote in its own transcript.

        Only meaningful for a frontend that gives each subagent its own
        transcript file; a frontend without one leaves this at the default.

        Args:
            transcript_path: Path to the transcript, as named by the payload.
            agent_id: The subagent's own agent id.

        Returns:
            The subagent's report, or "" if this frontend has no subagent
            transcript, or none can be read.
        """
        return ""


class NullTranscriptReader(TranscriptReader):
    """Reader for frontends that expose no transcript in a format we can read."""

    def context_tokens(self, transcript_path: str) -> int | None:
        """Return None - there is no transcript to read.

        Returns:
            None, always.
        """
        return None

    def turn_assistant_text(self, transcript_path: str) -> str:
        """Return "" - there is no transcript to read.

        Returns:
            An empty string, always.
        """
        return ""


NULL_TRANSCRIPT: TranscriptReader = NullTranscriptReader()


def parse_entry(line: str | bytes) -> dict[str, Any] | None:
    """Parse a single JSONL line, or None if it isn't a JSON object.

    Returns:
        The parsed entry, or None if the line is not valid JSON or not an object.
    """
    try:
        entry = json.loads(line)
    except ValueError:
        return None
    return entry if isinstance(entry, dict) else None


def read_entries(path: Path) -> list[dict[str, Any]]:
    """Parse a JSONL transcript, skipping any line that isn't a JSON object.

    Returns:
        The parsed entries, or [] if the file cannot be read.
    """
    try:
        with path.open(encoding="utf-8") as handle:
            return [entry for line in handle if (entry := parse_entry(line)) is not None]
    except OSError:
        return []
