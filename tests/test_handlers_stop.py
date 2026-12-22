from __future__ import annotations

import io
import json
from typing import TYPE_CHECKING, cast
from unittest.mock import patch

import pytest

from cline_hooks._main import _run_hook
from cline_hooks.core.hook.models import (
    HookInputStop,
    HookInputSubagentStop,
    StopFields,
)
from cline_hooks.core.plugin import HookResult, HooksPlugin
from cline_hooks.core.protocol import set_protocol
from cline_hooks.frontends.claude_code import ClaudeCodeProtocol
from cline_hooks.handlers.hooks.stop import handle_stop, handle_subagent_stop
from cline_hooks.state.store import TaskStateStore
from cline_hooks.state.track.agents import has_agent_use, record_agent_use
from cline_hooks.state.track.finished import finished_keys, live_keys, mark_started
from cline_hooks.state.track.memory import (
    has_memory_writes,
    record_memory_write,
)
from cline_hooks.state.track.skills import is_skill_called, record_skill
from cline_hooks.state.track.workspace import record_workspace, should_note_workspace_change
from tests.conftest import CanonicalProtocol

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from tests.conftest import StubTranscript

    StubTranscriptT = Callable[..., StubTranscript]


def _stop(*, stop_hook_active: bool = False, transcript_path: str = "") -> HookInputStop:
    return HookInputStop(
        taskId="task-1",
        workspaceRoots=["/workspace"],
        hookName="Stop",
        transcriptPath=transcript_path,
        stop=StopFields(stopHookActive=stop_hook_active),
    )


def _subagent_stop(*, agent_id: str = "agent-7", stop_hook_active: bool = False) -> HookInputSubagentStop:
    return HookInputSubagentStop(
        taskId="task-1",
        workspaceRoots=["/workspace"],
        hookName="SubagentStop",
        agentId=agent_id,
        subagentStop=StopFields(stopHookActive=stop_hook_active),
    )


def _run(hook: HookInputStop) -> dict[str, object]:
    output: list[str] = []
    with (
        patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
        pytest.raises(SystemExit),
    ):
        handle_stop(hook)
    return cast("dict[str, object]", json.loads(output[0]))


def _run_subagent(hook: HookInputSubagentStop) -> dict[str, object]:
    output: list[str] = []
    with (
        patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
        pytest.raises(SystemExit),
    ):
        handle_subagent_stop(hook)
    return cast("dict[str, object]", json.loads(output[0]))


def _run_raw(hook: HookInputStop) -> str:
    output: list[str] = []
    with (
        patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
        pytest.raises(SystemExit),
    ):
        handle_stop(hook)
    return output[0]


def _run_payload(payload: dict[str, object]) -> str:
    """Feed one native payload through the hook entry point, as its frontend would.

    Returns:
        Everything the hook printed, joined.
    """
    output: list[str] = []
    with (
        patch("sys.stdin", io.StringIO(json.dumps(payload))),
        patch("builtins.print", side_effect=lambda s, **kw: output.append(str(s))),
        patch.dict("os.environ", {}, clear=True),
        pytest.raises(SystemExit),
    ):
        _run_hook()
    return "".join(output)


def _seed_state(key: str) -> None:
    record_skill(key, "some-skill")
    record_memory_write(key, "create_entities")
    record_agent_use(key, "Agent")
    record_workspace(key, ["/workspace"])
    TaskStateStore().record_block(key, "Bash", "reason")


def _has_state(key: str) -> bool:
    return (
        is_skill_called(key, "some-skill")
        and has_memory_writes(key)
        and has_agent_use(key)
        and should_note_workspace_change(key, ["/other"])
        and bool(TaskStateStore().get_blocks(key))
    )


class TestHandleStopClaudeCode:
    def test_no_research_allows_empty_stdout(self) -> None:
        output: list[str] = []
        set_protocol(ClaudeCodeProtocol())
        try:
            with (
                patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
                pytest.raises(SystemExit) as exc,
            ):
                handle_stop(_stop())
        finally:
            set_protocol(CanonicalProtocol())
        assert exc.value.code == 0
        assert output == []


class TestHandleSubagentStop:
    def test_dispatches_with_the_subagent_state_key(self) -> None:
        captured: list[dict[str, object]] = []

        def _fake_collect(_plugins: object, _hook_name: str, **kwargs: object) -> HookResult:
            captured.append(kwargs)
            return HookResult()

        with (
            patch("cline_hooks.handlers.hooks.stop.collect_hook_results", side_effect=_fake_collect),
            patch("builtins.print"),
            pytest.raises(SystemExit),
        ):
            handle_subagent_stop(_subagent_stop())
        assert captured
        assert captured[0].get("task_id") == "task-1:agent-7"
        assert captured[0].get("agent_id") == "agent-7"

    def test_stop_hook_active_allows_without_dispatch(self) -> None:
        with (
            patch("cline_hooks.handlers.hooks.stop.collect_hook_results") as mock_collect,
            patch("builtins.print"),
            pytest.raises(SystemExit) as exc,
        ):
            handle_subagent_stop(_subagent_stop(stop_hook_active=True))
        mock_collect.assert_not_called()
        assert exc.value.code == 0

    def test_no_research_for_an_internal_agent_with_empty_agent_type_allows(self) -> None:
        hook = _subagent_stop(agent_id="internal-agent-1")
        hook.agentType = ""
        result = _run_subagent(hook)
        assert result == {"cancel": False}

    @pytest.mark.parametrize("stop_hook_active", [False, True])
    def test_subagent_stop_clears_only_the_subagents_state(self, stop_hook_active: bool) -> None:
        for key in ("task-1", "task-1:agent-7"):
            _seed_state(key)
        _run_subagent(_subagent_stop(stop_hook_active=stop_hook_active))
        assert _has_state("task-1")
        assert not _has_state("task-1:agent-7")

    def test_subagent_stop_keeps_the_subagents_state_when_a_plugin_note_gives_feedback(self) -> None:
        class _NotingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
                return HookResult(notes=["PLUGIN NOTE"])

        for key in ("task-1", "task-1:agent-7"):
            _seed_state(key)
        with patch("cline_hooks.handlers.hooks.stop.load_plugins", return_value=[_NotingPlugin()]):
            result = _run_subagent(_subagent_stop())
        assert "PLUGIN NOTE" in cast("str", result["errorMessage"])
        assert _has_state("task-1")
        assert _has_state("task-1:agent-7")

    def test_subagent_stop_without_agent_id_clears_nothing(self) -> None:
        _seed_state("task-1")
        _run_subagent(_subagent_stop(agent_id=""))
        assert _has_state("task-1")

    @pytest.mark.parametrize("stop_hook_active", [False, True])
    def test_subagent_stop_marks_the_subagent_finished(self, stop_hook_active: bool) -> None:
        _run_subagent(_subagent_stop(stop_hook_active=stop_hook_active))
        assert finished_keys("task-1") == {"task-1:agent-7"}

    def test_subagent_stop_removes_the_subagent_from_the_live_set(self) -> None:
        mark_started("task-1:agent-7")
        _run_subagent(_subagent_stop())
        assert live_keys("task-1") == set()


class TestHandleStopPluginDispatch:
    def test_plugin_note_appears_when_handler_has_no_notes_of_its_own(self) -> None:
        class _NotingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
                return HookResult(notes=["PLUGIN NOTE"])

        with patch(
            "cline_hooks.handlers.hooks.stop.load_plugins",
            return_value=[_NotingPlugin()],
        ):
            result = _run(_stop())
        assert result["cancel"] is True
        assert "PLUGIN NOTE" in cast("str", result["errorMessage"])

    def test_plugin_block_string_surfaces_as_feedback_text(self) -> None:
        class _BlockingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
                return HookResult(block="plugin block text")

        with patch(
            "cline_hooks.handlers.hooks.stop.load_plugins",
            return_value=[_BlockingPlugin()],
        ):
            result = _run(_stop())
        assert result["cancel"] is True
        assert "plugin block text" in cast("str", result["errorMessage"])

    def test_plugin_returning_nothing_leaves_output_byte_identical(self) -> None:
        class _QuietPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
                return None

        baseline = _run_raw(_stop())

        with patch(
            "cline_hooks.handlers.hooks.stop.load_plugins",
            return_value=[_QuietPlugin()],
        ):
            with_plugin = _run_raw(_stop())
        assert with_plugin == baseline

    def test_subagent_task_id_is_the_per_agent_state_key(self) -> None:
        captured: list[dict[str, object]] = []

        def _fake_collect(_plugins: object, _hook_name: str, **kwargs: object) -> HookResult:
            captured.append(kwargs)
            return HookResult()

        hook = _stop()
        hook.agentId = "agent-7"
        with (
            patch("cline_hooks.handlers.hooks.stop.collect_hook_results", side_effect=_fake_collect),
            patch("builtins.print"),
            pytest.raises(SystemExit),
        ):
            handle_stop(hook)
        assert captured
        assert captured[0].get("task_id") == "task-1:agent-7"
        assert captured[0].get("agent_id") == "agent-7"


_KIRO_STOP: dict[str, object] = {"hook_event_name": "stop", "cwd": "/workspace", "session_id": "native-1"}


class _ClosingMessagePlugin(HooksPlugin):
    def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
        return HookResult(notes=[f"closing: {kwargs['last_assistant_message']}"])


def test_a_kiro_stop_reads_the_closing_message_from_assistant_response(use_plugins: Callable[..., None]) -> None:
    use_plugins(_ClosingMessagePlugin())
    output = _run_payload({**_KIRO_STOP, "assistant_response": "It is pivotal."})
    assert "closing: It is pivotal." in output


def test_an_antigravity_stop_reads_the_closing_message_from_its_transcript(
    tmp_path: Path, use_plugins: Callable[..., None]
) -> None:
    use_plugins(_ClosingMessagePlugin())
    transcript = tmp_path / "transcript.jsonl"
    transcript.write_text(
        json.dumps({"source": "USER_EXPLICIT", "content": "Fix it."})
        + "\n"
        + json.dumps({"source": "MODEL", "content": "It is pivotal."})
        + "\n"
    )
    output = _run_payload({
        "executionNum": 1,
        "terminationReason": "model_stop",
        "error": "",
        "fullyIdle": True,
        "conversationId": "native-1",
        "workspacePaths": ["/workspace"],
        "transcriptPath": str(transcript),
        "artifactDirectoryPath": str(tmp_path),
        "modelName": "gemini",
    })
    assert "closing: It is pivotal." in output
