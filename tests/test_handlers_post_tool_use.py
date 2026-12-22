from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, cast
from unittest.mock import patch

import pytest

from cline_hooks.core.hook.hook_kwargs import ToolFailedKwargs, TrackToolUseKwargs
from cline_hooks.core.hook.models import HookInput, HookInputPostToolUse
from cline_hooks.core.hook.response import emit
from cline_hooks.core.plugin import (
    HookResult,
    HooksPlugin,
)
from cline_hooks.core.protocol import RawPayload, set_protocol
from cline_hooks.core.vocabulary import CanonicalHook, PluginScope
from cline_hooks.frontends.pi import PiProtocol
from cline_hooks.handlers.hooks.post_tool_use import handle_post_tool_use
from tests.conftest import CanonicalProtocol

if TYPE_CHECKING:
    from collections.abc import Callable
    import logging
    from pathlib import Path

    from tests.conftest import StubTranscript

    StubTranscriptT = Callable[..., StubTranscript]


def parse_data(raw: str) -> HookInput:
    return CanonicalProtocol().parse(RawPayload.from_stdin(raw))


_BASE = {
    "clineVersion": "1.0",
    "timestamp": "2024-01-01T00:00:00Z",
    "taskId": "task-1",
    "userId": "user-1",
    "workspaceRoots": ["/workspace"],
    "hookName": "PostToolUse",
}


def _make_hook(  # ruff: ignore[too-many-parameters, too-many-positional-parameters]
    tool_name: str,
    success: bool = True,
    result: str | None = None,
    parameters: dict[str, object] | None = None,
    workspace_roots: list[str] | None = None,
    transcript_path: str | None = None,
) -> HookInputPostToolUse:
    data = {
        **_BASE,
        "workspaceRoots": workspace_roots if workspace_roots is not None else ["/workspace"],
        "postToolUse": {
            "toolName": tool_name,
            "parameters": parameters or {},
            "success": success,
            "executionTimeMs": 10,
            "result": result,
        },
    }
    if transcript_path is not None:
        data["transcriptPath"] = transcript_path
    hook = parse_data(json.dumps(data))
    assert isinstance(hook, HookInputPostToolUse)
    return hook


def _run(hook: HookInputPostToolUse) -> dict[str, object] | None:
    output: list[str] = []
    try:
        with patch("builtins.print", side_effect=lambda s, **kw: output.append(s)):
            outcome = handle_post_tool_use(hook)
            if outcome is not None and outcome.message is not None:
                emit(outcome)
    except SystemExit:
        pass
    return cast("dict[str, object]", json.loads(output[0])) if output else None


class TestForwardsAgentType:
    def test_agent_type_forwarded_to_plugins(self) -> None:
        captured: list[dict[str, object]] = []

        def _fake_collect(_plugins: object, _hook_name: str, **kwargs: object) -> object:
            captured.append(kwargs)
            from cline_hooks.core.plugin import HookResult

            return HookResult()

        hook = _make_hook("read_file", parameters={"path": "/x.py"})
        hook.agentType = "Explore"
        with (
            patch(
                "cline_hooks.handlers.hooks.post_tool_use.collect_hook_results",
                side_effect=_fake_collect,
            ),
            patch("builtins.print"),
        ):
            handle_post_tool_use(hook)
        assert captured
        assert captured[0].get("agent_type") == "Explore"

    def test_subagent_task_id_is_the_per_agent_state_key(self) -> None:
        captured: list[dict[str, object]] = []

        def _fake_collect(_plugins: object, _hook_name: str, **kwargs: object) -> object:
            captured.append(kwargs)
            from cline_hooks.core.plugin import HookResult

            return HookResult()

        hook = _make_hook("read_file", parameters={"path": "/x.py"})
        hook.agentId = "agent-7"
        with (
            patch(
                "cline_hooks.handlers.hooks.post_tool_use.collect_hook_results",
                side_effect=_fake_collect,
            ),
            patch("builtins.print"),
        ):
            handle_post_tool_use(hook)
        assert captured
        assert all(kw.get("task_id") == "task-1:agent-7" for kw in captured)
        assert all(kw.get("agent_id") == "agent-7" for kw in captured)


class _CapturingPlugin(HooksPlugin):
    def __init__(self, scope: str, captured: list[dict[str, object]]) -> None:
        self._scope = scope
        self._captured = captured

    def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
        if hook_name == self._scope:
            self._captured.append(kwargs)
        return None


class TestTrackToolUsePluginScope:
    def test_reaches_plugin_with_documented_kwargs(self, use_plugins: Callable[..., None]) -> None:
        captured: list[dict[str, object]] = []
        hook = _make_hook(
            "use_mcp_tool",
            parameters={"server_name": "s", "tool_name": "t", "arguments": {}},
        )
        use_plugins(_CapturingPlugin("TrackToolUse", captured))
        _run(hook)
        assert len(captured) == 1
        kwargs = captured[0]
        assert kwargs["task_id"] == "task-1"
        assert kwargs["tool_name"] == "use_mcp_tool"
        assert kwargs["mcp_tool_name"] == "t"
        assert kwargs["workspace_roots"] == ["/workspace"]
        assert kwargs["agent_type"] == ""

    def test_not_reached_on_tool_failure(self) -> None:
        captured: list[dict[str, object]] = []
        hook = _make_hook("execute_command", success=False)
        with patch(
            "cline_hooks.handlers.hooks.post_tool_use.load_plugins",
            return_value=[_CapturingPlugin("TrackToolUse", captured)],
        ):
            _run(hook)
        assert captured == []


class TestToolFailedPluginScope:
    def test_reaches_plugin_with_documented_kwargs(self) -> None:
        captured: list[dict[str, object]] = []
        hook = _make_hook("execute_command", success=False, parameters={"command": "boom"})
        with patch(
            "cline_hooks.handlers.hooks.post_tool_use.load_plugins",
            return_value=[_CapturingPlugin("ToolFailed", captured)],
        ):
            _run(hook)
        assert len(captured) == 1
        kwargs = captured[0]
        assert kwargs["task_id"] == "task-1"
        assert kwargs["tool_name"] == "execute_command"
        assert kwargs["parameters"] == {"command": "boom"}
        assert kwargs["workspace_roots"] == ["/workspace"]
        assert kwargs["agent_type"] == ""


class TestPostToolUseChangedPaths:
    @staticmethod
    def _changed_paths(use_plugins: Callable[..., None], payload: dict[str, Any]) -> list[object]:
        received: list[object] = []

        class _Recorder(HooksPlugin):
            def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
                if hook_name in {CanonicalHook.POST_TOOL_USE, PluginScope.TOOL_FAILED}:
                    received.append(kwargs.get("changed_paths"))
                return None

        use_plugins(_Recorder())
        hook = PiProtocol().parse(RawPayload.from_stdin(json.dumps(payload)))
        assert isinstance(hook, HookInputPostToolUse)
        _run(hook)
        return received

    @staticmethod
    def _pi_shell_payload(cwd: Path | str, command: str, **fields: object) -> dict[str, Any]:
        return {
            "hook_event_name": "tool_result",
            "session_id": "task-1",
            "cwd": str(cwd),
            "tool_name": "bash",
            "tool_input": {"command": command},
            "tool_response": {"success": True, "result": "x"},
            **fields,
        }

    @pytest.mark.parametrize(
        ("success", "scope", "kwargs_model"),
        [(True, PluginScope.TRACK_TOOL_USE, TrackToolUseKwargs), (False, PluginScope.TOOL_FAILED, ToolFailedKwargs)],
    )
    def test_typed_scope_kwargs_carry_the_changed_paths(
        self,
        use_plugins: Callable[..., None],
        success: bool,
        scope: str,
        kwargs_model: type[TrackToolUseKwargs | ToolFailedKwargs],
    ) -> None:
        received: list[list[str]] = []

        class _Recorder(HooksPlugin):
            def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
                if hook_name == scope:
                    received.append(kwargs_model.build(kwargs).changed_paths)
                return None

        use_plugins(_Recorder())
        payload = self._pi_shell_payload("/workspace", "ls", changed_paths=["/workspace/a.py"])
        payload["tool_response"]["success"] = success
        hook = PiProtocol().parse(RawPayload.from_stdin(json.dumps(payload)))
        assert isinstance(hook, HookInputPostToolUse)
        _run(hook)
        assert received == [["/workspace/a.py"]]

    @pytest.mark.parametrize(
        ("tool", "success", "changed"), [("edit", True, True), ("write", True, True), ("edit", False, False)]
    )
    def test_a_file_edit_reports_its_path_once_it_succeeds(
        self, use_plugins: Callable[..., None], tool: str, success: bool, changed: bool
    ) -> None:
        payload = {
            **self._pi_shell_payload("/workspace", ""),
            "tool_name": tool,
            "tool_input": {"path": "src/a.py", "content": "x", "edits": [{"oldText": "a", "newText": "b"}]},
            "tool_response": {"success": success, "result": "x"},
        }
        assert self._changed_paths(use_plugins, payload) == [["/workspace/src/a.py"] if changed else []]

    def test_pi_changed_paths_parse_into_the_post_tool_use_fields(self) -> None:
        payload = self._pi_shell_payload("/workspace", "ls", changed_paths=["/workspace/a.py"])
        hook = PiProtocol().parse(RawPayload.from_stdin(json.dumps(payload)))
        assert isinstance(hook, HookInputPostToolUse)
        assert hook.postToolUse is not None
        assert hook.postToolUse.changedPaths == ["/workspace/a.py"]

    def test_a_payload_without_changed_paths_has_no_changed_paths(self) -> None:
        hook = _make_hook("Read")
        assert hook.postToolUse is not None
        assert hook.postToolUse.changedPaths == []

    def test_plugins_receive_the_changed_paths(self, use_plugins: Callable[..., None]) -> None:
        payload = self._pi_shell_payload("/workspace", "ls", changed_paths=["/workspace/a.py"])
        assert self._changed_paths(use_plugins, payload) == [["/workspace/a.py"]]

    def test_a_skipped_snapshot_is_logged(self, caplog: pytest.LogCaptureFixture) -> None:
        payload = self._pi_shell_payload("/workspace", "ls", changed_paths_skipped="git status timed out")
        PiProtocol().parse(RawPayload.from_stdin(json.dumps(payload)))
        assert "git status timed out" in caplog.text

    def test_shell_write_targets_outside_git_are_changed_paths(
        self, use_plugins: Callable[..., None], tmp_path: Path
    ) -> None:
        command = "echo x > out.txt; mv a.txt moved.txt; cp b.txt sub/copied.txt; echo y | tee -a teed.txt"
        changed = self._changed_paths(use_plugins, self._pi_shell_payload(tmp_path, command, changed_paths=[]))
        expected = ["a.txt", "moved.txt", "out.txt", "sub/copied.txt", "teed.txt"]
        assert changed == [[str(tmp_path / name) for name in expected]]

    def test_shell_write_targets_join_the_paths_the_frontend_saw(
        self, use_plugins: Callable[..., None], tmp_path: Path
    ) -> None:
        payload = self._pi_shell_payload(tmp_path, "echo x > .env", changed_paths=[str(tmp_path / "other.txt")])
        assert self._changed_paths(use_plugins, payload) == [[str(tmp_path / ".env"), str(tmp_path / "other.txt")]]

    def test_a_failed_shell_call_reports_only_the_paths_the_frontend_saw(
        self, use_plugins: Callable[..., None], tmp_path: Path
    ) -> None:
        payload = self._pi_shell_payload(tmp_path, "echo x > .env", changed_paths=[])
        payload["tool_response"]["success"] = False
        assert self._changed_paths(use_plugins, payload) == [[]]

    def test_a_symlink_a_shell_call_made_is_reported_under_its_own_name(
        self, use_plugins: Callable[..., None], tmp_path: Path
    ) -> None:
        (tmp_path / "a.txt").write_text("x", encoding="utf-8")
        (tmp_path / "link.txt").symlink_to("a.txt")
        payload = self._pi_shell_payload(tmp_path, "ln -s a.txt link.txt", changed_paths=[])
        assert self._changed_paths(use_plugins, payload) == [[str(tmp_path / "link.txt")]]

    def test_shell_write_targets_in_another_repo_are_changed_paths(
        self, use_plugins: Callable[..., None], tmp_path: Path
    ) -> None:
        cwd, other = tmp_path / "cwd", tmp_path / "other"
        (other / ".git").mkdir(parents=True)
        command = f"sed -i s/a/b/ {other}/a.txt"
        payload = self._pi_shell_payload(cwd, command, changed_paths=[])
        assert self._changed_paths(use_plugins, payload) == [[str(other / "a.txt")]]

    def test_shell_removals_links_and_touches_are_changed_paths(
        self, use_plugins: Callable[..., None], tmp_path: Path
    ) -> None:
        command = (
            "rm -f gone.txt; touch -d yesterday new.txt; truncate -s 0 cut.txt; ln -sf a.txt link.txt;"
            " ln -s ../lib/shared.txt;"
            " install -m 644 a.txt b.txt bin; install -d made"
        )
        changed = self._changed_paths(use_plugins, self._pi_shell_payload(tmp_path, command, changed_paths=[]))
        expected = ["bin/a.txt", "bin/b.txt", "cut.txt", "gone.txt", "link.txt", "made", "new.txt", "shared.txt"]
        assert changed == [[str(tmp_path / name) for name in expected]]


def test_post_tool_use_plugins_get_the_raw_tool_name() -> None:
    payload = {"hook_event_name": "tool_result", "session_id": "t", "tool_name": "fork_resume", "tool_input": {}}
    set_protocol(PiProtocol())
    hook = cast("HookInputPostToolUse", PiProtocol().parse(RawPayload.from_stdin(json.dumps(payload))))
    with (
        patch("cline_hooks.handlers.hooks.post_tool_use.collect_hook_results", return_value=HookResult()) as collect,
        patch("builtins.print"),
    ):
        handle_post_tool_use(hook)
    post = [call for call in collect.call_args_list if call.args[1] == CanonicalHook.POST_TOOL_USE]
    assert [call.kwargs["raw_tool_name"] for call in post] == ["fork_resume"]
