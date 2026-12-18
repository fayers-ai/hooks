"""Hooks takes the shared hook fields from the core frontend's `parse_event`."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import TYPE_CHECKING

from fai_core.definitions.ai.frontends.claude_code import ClaudeCode

from cline_hooks.core.frontend import select_protocol
from cline_hooks.core.protocol import RawPayload

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fai_core import HookEvent
    import pytest

FIXTURE = Path(__file__).parent.parent / "fixtures" / "PreToolUse" / "claude-code.json"


def test_parse_uses_the_core_parse_event(monkeypatch: pytest.MonkeyPatch) -> None:
    original = ClaudeCode.parse_event

    def overridden(self: ClaudeCode, payload: Mapping[str, object]) -> HookEvent:
        return dataclasses.replace(original(self, payload), task_id="from-core", agent_type="core-agent")

    monkeypatch.setattr(ClaudeCode, "parse_event", overridden)
    raw = FIXTURE.read_text(encoding="utf-8")
    payload = RawPayload(raw=raw, data=json.loads(raw), env={"CLAUDECODE": "1"})
    hook = select_protocol(payload).from_payload(payload).parse(payload)
    assert hook.taskId == "from-core"
    assert hook.agentType == "core-agent"
