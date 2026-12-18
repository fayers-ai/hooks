"""Hooks takes tool event fields from the core frontend's `parse_event`."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import TYPE_CHECKING

from fai_core.definitions.ai.frontends.claude_code import ClaudeCode

from cline_hooks.core.frontend import select_protocol
from cline_hooks.core.hook.models import (
    HookInput,
    HookInputPostToolUse,
    HookInputPreToolUse,
    PostToolUseFields,
    PreToolUseFields,
)
from cline_hooks.core.protocol import RawPayload
from cline_hooks.core.vocabulary import CanonicalTool

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fai_core import HookEvent
    import pytest


FIXTURES = Path(__file__).parent.parent / "fixtures"


def _parse(hook: str) -> HookInput:
    raw = (FIXTURES / hook / "claude-code.json").read_text(encoding="utf-8")
    payload = RawPayload(raw=raw, data=json.loads(raw), env={"CLAUDECODE": "1"})
    return select_protocol(payload).from_payload(payload).parse(payload)


def _pre() -> PreToolUseFields:
    hook = _parse("PreToolUse")
    assert isinstance(hook, HookInputPreToolUse)
    assert hook.preToolUse is not None
    return hook.preToolUse


def _post() -> PostToolUseFields:
    hook = _parse("PostToolUse")
    assert isinstance(hook, HookInputPostToolUse)
    assert hook.postToolUse is not None
    return hook.postToolUse


def test_pre_tool_use_fields_come_from_core(monkeypatch: pytest.MonkeyPatch) -> None:
    original = ClaudeCode.parse_event

    def overridden(self: ClaudeCode, payload: Mapping[str, object]) -> HookEvent:
        event = original(self, payload)
        fields = {**event.fields, "tool_name": "read", "raw_tool_name": "CoreRaw"}
        return dataclasses.replace(event, fields=fields)

    monkeypatch.setattr(ClaudeCode, "parse_event", overridden)
    tool = _pre()
    assert tool.toolName == CanonicalTool.READ
    assert tool.rawToolName == "CoreRaw"


def test_post_tool_use_result_comes_from_core(monkeypatch: pytest.MonkeyPatch) -> None:
    original = ClaudeCode.parse_event

    def overridden(self: ClaudeCode, payload: Mapping[str, object]) -> HookEvent:
        event = original(self, payload)
        fields = {**event.fields, "success": False, "result": "from-core", "execution_time_ms": 7}
        return dataclasses.replace(event, fields=fields)

    monkeypatch.setattr(ClaudeCode, "parse_event", overridden)
    tool = _post()
    assert (tool.success, tool.result, tool.executionTimeMs) == (False, "from-core", 7)
