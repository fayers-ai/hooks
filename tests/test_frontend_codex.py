from __future__ import annotations

import pytest

from cline_hooks.core.frontend import select_protocol
from cline_hooks.core.hook.models import HookInputPreToolUse
from cline_hooks.core.protocol import RawPayload
from cline_hooks.frontends.claude_code.protocol import ClaudeCodeProtocol
from cline_hooks.frontends.codex.protocol import CodexProtocol


def _payload(data: dict[str, object], env: dict[str, str] | None = None) -> RawPayload:
    return RawPayload(raw="{}", data=data, env=env or {})


def _codex_stop() -> dict[str, object]:
    return {"hook_event_name": "Stop", "session_id": "s1", "turn_id": "t1", "stop_hook_active": False}


class TestDetection:
    def test_claims_a_payload_carrying_a_turn_id(self) -> None:
        assert CodexProtocol.detect(_payload(_codex_stop())) is True

    def test_selects_codex_over_claude_code_for_such_a_payload(self) -> None:
        assert select_protocol(_payload(_codex_stop())) is CodexProtocol

    @pytest.mark.parametrize("data", [{"hook_event_name": "Stop", "session_id": "s1"}, {"turn_id": 3}, {"turn_id": ""}])
    def test_rejects_a_payload_without_a_codex_turn_id(self, data: dict[str, object]) -> None:
        assert CodexProtocol.detect(_payload(data)) is False

    def test_rejects_unparseable_input(self) -> None:
        assert CodexProtocol.detect(RawPayload(raw="not json", data=None, env={})) is False

    def test_a_claude_code_payload_still_selects_claude_code(self) -> None:
        payload = _payload({"hook_event_name": "Stop", "session_id": "s1"}, {"CLAUDECODE": "1"})
        assert select_protocol(payload) is ClaudeCodeProtocol


class TestToolNames:
    @pytest.mark.parametrize(
        ("raw_name", "tool", "tool_input"),
        [
            ("exec_command", "execute_command", {"cmd": "ls"}),
            ("apply_patch", "replace_in_file", {"command": "*** Begin Patch\n*** End Patch"}),
        ],
    )
    def test_a_native_codex_pre_tool_use_reaches_consumers_under_the_canonical_name(
        self, raw_name: str, tool: str, tool_input: dict[str, str]
    ) -> None:
        data: dict[str, object] = {
            "hook_event_name": "PreToolUse",
            "session_id": "s1",
            "turn_id": "t1",
            "cwd": "/project",
            "tool_name": raw_name,
            "tool_input": tool_input,
        }
        hook = CodexProtocol().parse(_payload(data))
        assert isinstance(hook, HookInputPreToolUse)
        assert hook.preToolUse is not None
        assert hook.preToolUse.toolName == tool
