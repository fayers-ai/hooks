from __future__ import annotations

import contextlib
import json
from typing import TYPE_CHECKING, cast
from unittest.mock import patch

import pytest

from cline_hooks.core.hook.outcome import Disposition, Outcome
from cline_hooks.core.hook.response import emit
from cline_hooks.core.plugin import HookResult, HooksPlugin, hookimpl
from cline_hooks.core.protocol import RawPayload, set_protocol
from cline_hooks.core.shared.specs import CommandRulesSpec
from cline_hooks.core.vocabulary import CanonicalHook, PluginScope
from cline_hooks.frontends.pi import PiProtocol
from cline_hooks.handlers.commands import CommandRule
from cline_hooks.handlers.hooks.pre_tool_use import handle_pre_tool_use
from cline_hooks.state.store import TaskStateStore
from tests.conftest import UNSUPPORTED_SYNTAX, CanonicalProtocol

if TYPE_CHECKING:
    from collections.abc import Callable
    import logging

    from pytest_mock import MockerFixture

    from cline_hooks.core.hook.models import HookInput, HookInputPreToolUse


def parse_data(raw: str) -> HookInput:
    return CanonicalProtocol().parse(RawPayload.from_stdin(raw))


_BASE = {
    "clineVersion": "1.0.0",
    "timestamp": "0",
    "taskId": "task-1",
    "userId": "user-1",
    "workspaceRoots": [],
    "hookName": "PreToolUse",
}


def _make_hook(
    tool_name: str,
    parameters: dict[str, object],
    workspace_roots: list[str] | None = None,
) -> HookInputPreToolUse:
    return cast(
        "HookInputPreToolUse",
        parse_data(
            json.dumps({
                **_BASE,
                "workspaceRoots": workspace_roots if workspace_roots is not None else [],
                "preToolUse": {"toolName": tool_name, "parameters": parameters},
            })
        ),
    )


def _pi_outcome(tool_name: str, tool_input: dict[str, object], parent_tool_call_id: str | None = None) -> Outcome:
    payload = {
        "hook_event_name": "tool_call",
        "session_id": "t",
        "tool_name": tool_name,
        "tool_input": tool_input,
        "parent_tool_call_id": parent_tool_call_id,
    }
    set_protocol(PiProtocol())
    hook = PiProtocol().parse(RawPayload.from_stdin(json.dumps(payload)))
    outcome: Outcome = handle_pre_tool_use(cast("HookInputPreToolUse", hook))
    return outcome


def _run_pi(tool_name: str, tool_input: dict[str, object], parent_tool_call_id: str | None = None) -> str | None:
    outcome = _pi_outcome(tool_name, tool_input, parent_tool_call_id)
    return outcome.message if outcome.disposition is Disposition.BLOCK else None


def _run(
    tool_name: str,
    parameters: dict[str, object],
    workspace_roots: list[str] | None = None,
) -> dict[str, object] | None:
    hook = _make_hook(tool_name, parameters, workspace_roots)
    output: list[str] = []
    try:
        with patch("builtins.print", side_effect=lambda s, **kw: output.append(s)):
            outcome = handle_pre_tool_use(hook)
            if outcome.message is not None:
                emit(outcome)
    except SystemExit:
        pass
    return cast("dict[str, object]", json.loads(output[0])) if output else None


_DANGER_MESSAGE = "faketool --danger is not allowed."


class _RulesOwner(HooksPlugin):
    hookspecs = CommandRulesSpec


class _FakeToolRulePlugin(HooksPlugin):
    @hookimpl
    def command_rules(self) -> list[CommandRule]:
        return [
            CommandRule(command="faketool", blocked_flags=frozenset({"--danger"}), message=_DANGER_MESSAGE),
            CommandRule(command="topcmd", message="topcmd is not allowed.", top_level_only=True),
        ]


class TestUnsupportedShellSyntax:
    @pytest.mark.parametrize("command", UNSUPPORTED_SYNTAX)
    def test_command_bashlex_cannot_parse_is_allowed(self, command: str) -> None:
        assert _run("execute_command", {"command": command}) is None

    def test_rule_is_checked_inside_a_command_bashlex_cannot_parse(self, use_plugins: Callable[..., None]) -> None:
        use_plugins(_RulesOwner(), _FakeToolRulePlugin())
        result = _run("execute_command", {"command": "[[ -n x ]] && faketool --danger"})
        assert result is not None
        assert result.get("errorMessage") == _DANGER_MESSAGE


class TestClearBlocksOnPass:
    def test_stale_block_cleared_after_successful_run(self) -> None:
        store = TaskStateStore()
        store.record_block("task-1", "execute_command", "some old reason")
        assert len(store.get_blocks("task-1")) == 1
        _run("execute_command", {"command": "ls -la"})
        assert store.get_blocks("task-1") == []

    def test_no_stale_blocks_when_no_previous_blocks(self) -> None:
        store = TaskStateStore()
        _run("execute_command", {"command": "ls -la"})
        assert store.get_blocks("task-1") == []

    def test_subagent_pass_does_not_clear_mains_blocks(self) -> None:
        store = TaskStateStore()
        store.record_block("task-1", "execute_command", "main's block")
        hook = cast(
            "HookInputPreToolUse",
            parse_data(
                json.dumps({
                    **_BASE,
                    "agentId": "agent-7",
                    "preToolUse": {"toolName": "execute_command", "parameters": {"command": "ls -la"}},
                })
            ),
        )
        with patch("builtins.print"), contextlib.suppress(SystemExit):
            handle_pre_tool_use(hook)
        assert len(store.get_blocks("task-1")) == 1

    def test_mains_pass_does_not_clear_a_running_subagents_blocks(self) -> None:
        store = TaskStateStore()
        store.record_block("task-1:agent-7", "execute_command", "subagent's block")
        _run("execute_command", {"command": "ls -la"})
        assert len(store.get_blocks("task-1:agent-7")) == 1

    def test_subagent_block_recorded_under_its_own_state_key(self) -> None:
        store = TaskStateStore()
        hook = cast(
            "HookInputPreToolUse",
            parse_data(
                json.dumps({
                    **_BASE,
                    "agentId": "agent-7",
                    "preToolUse": {"toolName": "execute_command", "parameters": {"command": "ls -la"}},
                })
            ),
        )
        with (
            patch(
                "cline_hooks.handlers.hooks.pre_tool_use.collect_hook_results",
                return_value=HookResult(block="blocked"),
            ),
            patch("builtins.print"),
            contextlib.suppress(SystemExit),
        ):
            handle_pre_tool_use(hook)
        assert len(store.get_blocks("task-1:agent-7")) == 1
        assert store.get_blocks("task-1") == []


class TestForwardsAgentType:
    def _run_capturing_kwargs(self, agent_type: str) -> list[dict[str, object]]:
        captured: list[dict[str, object]] = []

        def _fake_collect(_plugins: object, _hook_name: str, **kwargs: object) -> object:
            captured.append(kwargs)
            from cline_hooks.core.plugin import HookResult

            return HookResult()

        hook = cast(
            "HookInputPreToolUse",
            parse_data(
                json.dumps({
                    **_BASE,
                    "agentType": agent_type,
                    "preToolUse": {
                        "toolName": "read_file",
                        "parameters": {"path": "/x.py"},
                    },
                })
            ),
        )
        with (
            patch(
                "cline_hooks.handlers.hooks.pre_tool_use.collect_hook_results",
                side_effect=_fake_collect,
            ),
            patch("builtins.print"),
            contextlib.suppress(SystemExit),
        ):
            handle_pre_tool_use(hook)
        return captured

    def test_agent_type_forwarded_to_plugins(self) -> None:
        captured = self._run_capturing_kwargs("Explore")
        assert captured
        assert all(kw.get("agent_type") == "Explore" for kw in captured)

    def test_empty_agent_type_forwarded(self) -> None:
        captured = self._run_capturing_kwargs("")
        assert captured
        assert all(kw.get("agent_type") == "" for kw in captured)


class TestInputUpdate:
    def test_a_plugins_input_update_reaches_the_outcome(self) -> None:
        result = HookResult(updated_input={"task": "new"}, fallback_notes=["hint"])
        with patch("cline_hooks.handlers.hooks.pre_tool_use.collect_hook_results", return_value=result):
            outcome = handle_pre_tool_use(_make_hook("read_file", {"path": "/x.py"}))
        assert outcome.updated_input == {"task": "new"}
        assert outcome.fallback_notes == ("hint",)


class TestPluginNoteDoesNotSuppressToolCheck:
    def test_command_rule_block_still_fires(self, use_plugins: Callable[..., None], mocker: MockerFixture) -> None:
        use_plugins(_RulesOwner(), _FakeToolRulePlugin())
        mocker.patch(
            "cline_hooks.handlers.hooks.pre_tool_use.collect_hook_results",
            return_value=HookResult(notes=["plugin note"]),
        )
        result = _run("execute_command", {"command": "faketool --danger"})
        assert result is not None
        assert result.get("errorMessage") == _DANGER_MESSAGE

    def test_plugin_note_still_reaches_context_modification(self, mocker: MockerFixture) -> None:
        from cline_hooks.core.plugin import HookResult

        mocker.patch(
            "cline_hooks.handlers.hooks.pre_tool_use.collect_hook_results",
            return_value=HookResult(notes=["plugin note"]),
        )
        result = _run("execute_command", {"command": "ls -la"})
        assert result is not None
        assert "plugin note" in cast("str", result.get("contextModification", ""))


@pytest.mark.parametrize(
    ("tool_name", "scopes"),
    [
        (
            "mcp__x__y",
            {
                CanonicalHook.PRE_TOOL_USE,
                PluginScope.PRE_MCP_TOOL_USE,
                PluginScope.TOOL_ALLOWED,
                PluginScope.TOOL_ACCEPTED,
            },
        ),
        ("codemode", {CanonicalHook.PRE_TOOL_USE, PluginScope.TOOL_ALLOWED, PluginScope.TOOL_ACCEPTED}),
        ("process", {CanonicalHook.PRE_TOOL_USE, PluginScope.TOOL_ALLOWED, PluginScope.TOOL_ACCEPTED}),
    ],
)
def test_pi_tool_calls_reach_plugins_with_a_parent_id(tool_name: str, scopes: set[str], mocker: MockerFixture) -> None:
    collect = mocker.patch("cline_hooks.handlers.hooks.pre_tool_use.collect_hook_results", return_value=HookResult())
    payload = {"hook_event_name": "tool_call", "session_id": "t", "tool_name": tool_name, "parent_tool_call_id": "c1"}
    set_protocol(PiProtocol())
    handle_pre_tool_use(cast("HookInputPreToolUse", PiProtocol().parse(RawPayload.from_stdin(json.dumps(payload)))))
    assert {call.args[1] for call in collect.call_args_list} == scopes
    assert all(call.kwargs["parent_tool_call_id"] == "c1" for call in collect.call_args_list)


class TestPreShellPluginScope:
    def test_reaches_plugin_with_documented_kwargs(self, mocker: MockerFixture) -> None:
        from cline_hooks.core.plugin import HooksPlugin
        from cline_hooks.core.vocabulary import PluginScope

        captured: list[dict[str, object]] = []

        class _CapturingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
                if hook_name == PluginScope.PRE_SHELL:
                    captured.append(kwargs)
                return None

        mocker.patch(
            "cline_hooks.handlers.hooks.pre_tool_use.load_plugins",
            return_value=[_CapturingPlugin()],
        )
        _run("execute_command", {"command": "ls -la"}, workspace_roots=["/repo"])
        assert len(captured) == 1
        kwargs = captured[0]
        assert kwargs["command"] == "ls -la"
        assert kwargs["workspace_roots"] == ["/repo"]
        assert kwargs["agent_type"] == ""

    def test_plugin_block_blocks_the_shell_call(self, mocker: MockerFixture) -> None:
        from cline_hooks.core.plugin import HookResult, HooksPlugin
        from cline_hooks.core.vocabulary import PluginScope

        class _BlockingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
                if hook_name == PluginScope.PRE_SHELL:
                    return HookResult(block="blocked by plugin")
                return None

        mocker.patch(
            "cline_hooks.handlers.hooks.pre_tool_use.load_plugins",
            return_value=[_BlockingPlugin()],
        )
        result = _run("execute_command", {"command": "ls -la"})
        assert result is not None
        assert "blocked by plugin" in cast("str", result.get("errorMessage", ""))


class TestRewritesFromDifferentScopes:
    def test_a_shell_rewrite_carries_the_earlier_generic_rewrite(self, mocker: MockerFixture) -> None:
        class _TimeoutPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
                if hook_name == CanonicalHook.PRE_TOOL_USE:
                    return HookResult(updated_input={**cast("dict[str, object]", kwargs["parameters"]), "timeout": 900})
                return None

        class _CommandPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
                if hook_name == PluginScope.PRE_SHELL:
                    parameters = cast("dict[str, object]", kwargs["parameters"])
                    return HookResult(updated_input={**parameters, "command": "ls -a"})
                return None

        mocker.patch(
            "cline_hooks.handlers.hooks.pre_tool_use.load_plugins", return_value=[_TimeoutPlugin(), _CommandPlugin()]
        )
        outcome = handle_pre_tool_use(_make_hook("execute_command", {"command": "ls"}))
        assert outcome.updated_input == {"command": "ls -a", "timeout": 900}


class _PreShellBlockingPlugin(HooksPlugin):
    """Test double blocking every shell call."""

    def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
        if hook_name == PluginScope.PRE_SHELL:
            return HookResult(block="blocked by plugin")
        return None


class _PreShellRecordingPlugin(HooksPlugin):
    """Test double recording every shell command it is shown."""

    def __init__(self) -> None:
        super().__init__()
        self.commands: list[object] = []

    def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
        if hook_name == PluginScope.PRE_SHELL:
            self.commands.append(kwargs["command"])
        return None


class TestCommandRuleEnforcement:
    def test_rule_message_wins_over_another_plugins_block(self, use_plugins: Callable[..., None]) -> None:
        use_plugins(_RulesOwner(), _FakeToolRulePlugin(), _PreShellBlockingPlugin())
        result = _run("execute_command", {"command": "faketool --danger"})
        assert result is not None
        assert result.get("errorMessage") == _DANGER_MESSAGE

    def test_contributed_rule_is_enforced(self, use_plugins: Callable[..., None]) -> None:
        use_plugins(_RulesOwner(), _FakeToolRulePlugin())
        result = _run("execute_command", {"command": "faketool --danger"})
        assert result is not None
        assert result.get("errorMessage") == _DANGER_MESSAGE

    def test_plugin_shell_guards_still_run_on_a_rule_blocked_command(self, use_plugins: Callable[..., None]) -> None:
        recorder = _PreShellRecordingPlugin()
        use_plugins(_RulesOwner(), _FakeToolRulePlugin(), recorder)
        result = _run("execute_command", {"command": "faketool --danger"})
        assert result is not None
        assert result.get("errorMessage") == _DANGER_MESSAGE
        assert recorder.commands == ["faketool --danger"]

    def test_a_top_level_only_rule_skips_a_nested_call(self, use_plugins: Callable[..., None]) -> None:
        use_plugins(_RulesOwner(), _FakeToolRulePlugin())
        assert _run_pi("bash", {"command": "topcmd"}, "codemode-call-1") is None
        assert _run_pi("bash", {"command": "topcmd"}) == "topcmd is not allowed."


def test_pre_tool_use_plugins_get_the_raw_tool_name(mocker: MockerFixture) -> None:
    collect = mocker.patch("cline_hooks.handlers.hooks.pre_tool_use.collect_hook_results", return_value=HookResult())
    payload = {"hook_event_name": "tool_call", "session_id": "t", "tool_name": "fork_resume", "tool_input": {}}
    set_protocol(PiProtocol())
    handle_pre_tool_use(cast("HookInputPreToolUse", PiProtocol().parse(RawPayload.from_stdin(json.dumps(payload)))))
    pre = [call for call in collect.call_args_list if call.args[1] == CanonicalHook.PRE_TOOL_USE]
    assert [call.kwargs["raw_tool_name"] for call in pre] == ["fork_resume"]
