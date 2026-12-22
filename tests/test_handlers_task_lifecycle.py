from __future__ import annotations

import json
from pathlib import Path
from typing import cast
from unittest.mock import patch

import git
import pytest

from cline_hooks.core.hook.models import (
    HookInputSubagentStart,
    HookInputTaskCancel,
    HookInputTaskComplete,
    HookInputTaskResume,
    HookInputTaskStart,
    TaskStartFields,
)
from cline_hooks.core.plugin import HookResult, HooksPlugin, UserFacingNote
from cline_hooks.core.protocol import set_protocol
from cline_hooks.frontends.claude_code import ClaudeCodeProtocol
from cline_hooks.frontends.kiro import KiroProtocol
from cline_hooks.handlers.context.git_context import get_dirty_count
from cline_hooks.handlers.hooks.task_lifecycle import (
    _format_block_history,
    handle_subagent_start,
    handle_task_cancel,
    handle_task_complete,
    handle_task_resume,
    handle_task_start,
)
from cline_hooks.state.store import TaskBlockEvent, TaskStateStore
from cline_hooks.state.track.agents import agent_use_count, has_agent_use, record_agent_use
from cline_hooks.state.track.finished import finished_keys, live_keys, mark_finished
from cline_hooks.state.track.memory import has_memory_writes, record_memory_write
from cline_hooks.state.track.skills import is_skill_called, record_skill
from cline_hooks.state.track.workspace import record_workspace, should_note_workspace_change
from tests.conftest import CanonicalProtocol


def _task_start(
    roots: list[str] | None = None, source: str = "", agent_type: str = "", agent_id: str | None = None
) -> HookInputTaskStart:
    return HookInputTaskStart(
        taskId="task-1",
        workspaceRoots=roots or ["/workspace"],
        hookName="TaskStart",
        taskStart=TaskStartFields(source=source),
        agentType=agent_type,
        agentId=agent_id,
    )


def _task_resume(roots: list[str] | None = None) -> HookInputTaskResume:
    return HookInputTaskResume(
        taskId="task-1",
        workspaceRoots=roots or ["/workspace"],
        hookName="TaskResume",
    )


def _task_cancel(roots: list[str] | None = None) -> HookInputTaskCancel:
    return HookInputTaskCancel(
        taskId="task-1",
        workspaceRoots=roots or ["/workspace"],
        hookName="TaskCancel",
    )


def _task_complete(roots: list[str] | None = None) -> HookInputTaskComplete:
    return HookInputTaskComplete(
        taskId="task-1",
        workspaceRoots=roots or ["/workspace"],
        hookName="TaskComplete",
    )


class TestFormatBlockHistory:
    def test_includes_header(self) -> None:
        blocks = [TaskBlockEvent("tool", "reason", "2024-01-01T00:00:00Z")]
        result = _format_block_history(blocks)
        assert "previously interrupted" in result

    def test_includes_each_block(self) -> None:
        blocks = [
            TaskBlockEvent("tool-a", "reason A", "2024-01-01T00:00:00Z"),
            TaskBlockEvent("tool-b", "reason B", "2024-01-01T01:00:00Z"),
        ]
        result = _format_block_history(blocks)
        assert "tool-a" in result
        assert "reason B" in result


class TestGetDirtyCount:
    def test_counts_unstaged_and_untracked_files_but_not_staged_ones(self, tmp_path: Path) -> None:
        (tmp_path / "staged.txt").write_text("s")
        git.Repo.init(tmp_path).index.add(["staged.txt"])
        assert get_dirty_count([str(tmp_path)]) == 0

        (tmp_path / "staged.txt").write_text("changed")
        (tmp_path / "sub").mkdir()
        (tmp_path / "sub" / "new.txt").write_text("n")

        assert get_dirty_count([str(tmp_path)]) == 2

    def test_returns_none_where_git_cannot_read_the_index(self, tmp_path: Path) -> None:
        git.Repo.init(tmp_path)
        (tmp_path / ".git" / "index").write_text("corrupt")
        assert get_dirty_count([str(tmp_path)]) is None

    def test_returns_none_for_invalid_repo(self, tmp_path: Path) -> None:
        assert get_dirty_count([str(tmp_path)]) is None

    def test_returns_none_for_empty_roots(self) -> None:
        assert get_dirty_count([]) is None


class _UserNotePlugin(HooksPlugin):
    def on_hook(self, hook_name: str, **kwargs: object) -> HookResult | None:
        if hook_name == "TaskStart":
            return HookResult(user_notes=[UserFacingNote(user_text="USER TEXT")])
        return None


class TestHandleTaskStart:
    def _run(self, hook: HookInputTaskStart) -> dict[str, object]:
        output: list[str] = []
        with (
            patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
            pytest.raises(SystemExit),
        ):
            handle_task_start(hook)
        return cast("dict[str, object]", json.loads(output[0]))

    def test_cancel_is_false(self, tmp_path: Path) -> None:
        result = self._run(_task_start([str(tmp_path)]))
        assert result["cancel"] is False

    def test_agent_use_reset_on_start(self, tmp_path: Path) -> None:
        record_agent_use("task-1", "Agent")
        self._run(_task_start([str(tmp_path)]))
        assert not has_agent_use("task-1")

    def test_per_agent_entries_reset_on_start(self, tmp_path: Path) -> None:
        record_agent_use("task-1:agent-a", "Agent")
        record_skill("task-1:agent-a", "git-usage")
        record_memory_write("task-1:agent-a", "create_entities")
        self._run(_task_start([str(tmp_path)]))
        assert not has_agent_use("task-1:agent-a")
        assert not is_skill_called("task-1:agent-a", "git-usage")
        assert not has_memory_writes("task-1:agent-a")

    def test_finished_agents_reset_on_start(self, tmp_path: Path) -> None:
        mark_finished("task-1:agent-a")
        self._run(_task_start([str(tmp_path)]))
        assert finished_keys("task-1") == set()

    def test_skill_preserved_on_compact(self, tmp_path: Path) -> None:
        record_skill("task-1", "git-usage")
        self._run(_task_start([str(tmp_path)], source="compact"))
        assert is_skill_called("task-1", "git-usage")

    def test_memory_writes_preserved_on_compact(self, tmp_path: Path) -> None:
        record_memory_write("task-1", "create_entities")
        self._run(_task_start([str(tmp_path)], source="compact"))
        assert has_memory_writes("task-1")

    def test_agent_use_preserved_on_compact(self, tmp_path: Path) -> None:
        record_agent_use("task-1", "Agent")
        self._run(_task_start([str(tmp_path)], source="compact"))
        assert has_agent_use("task-1")

    def test_skill_preserved_on_resume(self, tmp_path: Path) -> None:
        record_skill("task-1", "git-usage")
        self._run(_task_start([str(tmp_path)], source="resume"))
        assert is_skill_called("task-1", "git-usage")

    def test_skill_reset_on_startup(self, tmp_path: Path) -> None:
        record_skill("task-1", "git-usage")
        self._run(_task_start([str(tmp_path)], source="startup"))
        assert not is_skill_called("task-1", "git-usage")

    def test_subagent_start_keeps_the_parent_skills(self, tmp_path: Path) -> None:
        record_skill("task-1", "git-usage")
        record_skill("task-1:agent-a", "deploy")
        self._run(_task_start([str(tmp_path)], source="startup", agent_type="writer", agent_id="agent-a"))
        assert is_skill_called("task-1", "git-usage")
        assert not is_skill_called("task-1:agent-a", "deploy")

    def test_plugins_receive_source_on_start(self, tmp_path: Path) -> None:
        captured: dict[str, object] = {}

        class _CapturingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                if hook_name == "TaskStart":
                    captured.update(kwargs)

        with (
            patch(
                "cline_hooks.handlers.hooks.task_lifecycle.load_plugins",
                return_value=[_CapturingPlugin()],
            ),
        ):
            self._run(_task_start([str(tmp_path)], source="compact"))
        assert captured.get("source") == "compact"

    def test_plugins_receive_agent_type_on_start(self, tmp_path: Path) -> None:
        captured: dict[str, object] = {}

        class _CapturingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                if hook_name == "TaskStart":
                    captured.update(kwargs)

        with (
            patch(
                "cline_hooks.handlers.hooks.task_lifecycle.load_plugins",
                return_value=[_CapturingPlugin()],
            ),
        ):
            self._run(_task_start([str(tmp_path)], agent_type="Explore"))
        assert captured.get("agent_type") == "Explore"

    def test_subagent_task_id_is_the_per_agent_state_key(self, tmp_path: Path) -> None:
        captured: dict[str, object] = {}

        class _CapturingPlugin(HooksPlugin):
            def on_hook(self, hook_name: str, **kwargs: object) -> None:
                if hook_name == "TaskStart":
                    captured.update(kwargs)

        hook = _task_start([str(tmp_path)])
        hook.agentId = "agent-7"
        with (
            patch(
                "cline_hooks.handlers.hooks.task_lifecycle.load_plugins",
                return_value=[_CapturingPlugin()],
            ),
        ):
            self._run(hook)
        assert captured.get("task_id") == "task-1:agent-7"
        assert captured.get("agent_id") == "agent-7"

    def _run_raw(self, hook: HookInputTaskStart) -> str:
        output: list[str] = []
        with (
            patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
            pytest.raises(SystemExit),
        ):
            handle_task_start(hook)
        return output[0] if output else ""

    def test_user_note_goes_to_system_message_on_claude_code(self, tmp_path: Path) -> None:
        set_protocol(ClaudeCodeProtocol("SessionStart"))
        try:
            with (
                patch(
                    "cline_hooks.handlers.hooks.task_lifecycle.load_plugins",
                    return_value=[_UserNotePlugin()],
                ),
            ):
                raw = self._run_raw(_task_start([str(tmp_path)]))
        finally:
            set_protocol(CanonicalProtocol())
        payload = json.loads(raw)
        assert payload["systemMessage"] == "USER TEXT"

    def test_user_note_not_shown_to_model_without_user_channel(self, tmp_path: Path) -> None:
        set_protocol(KiroProtocol())
        try:
            with (
                patch(
                    "cline_hooks.handlers.hooks.task_lifecycle.load_plugins",
                    return_value=[_UserNotePlugin()],
                ),
            ):
                raw = self._run_raw(_task_start([str(tmp_path)]))
        finally:
            set_protocol(CanonicalProtocol())
        assert "USER TEXT" not in raw
        assert "systemMessage" not in raw

    def test_plugin_problems_reach_the_model_and_the_user(self, tmp_path: Path) -> None:
        set_protocol(ClaudeCodeProtocol("SessionStart"))
        try:
            with (
                patch(
                    "cline_hooks.handlers.hooks.task_lifecycle.get_plugin_problems",
                    return_value=["FakePlugin failed to load and is ignored"],
                ),
            ):
                raw = self._run_raw(_task_start([str(tmp_path)]))
        finally:
            set_protocol(CanonicalProtocol())
        payload = json.loads(raw)
        note = "cline-hooks plugin problems:\n- FakePlugin failed to load and is ignored"
        assert payload["systemMessage"] == note
        assert note in payload["hookSpecificOutput"]["additionalContext"]


class TestHandleTeammateStart:
    def test_teammate_is_live_under_its_lead_session(self, tmp_path: Path) -> None:
        team_dir = tmp_path / "teams" / "session-lead01"
        team_dir.mkdir(parents=True)
        (team_dir / "config.json").write_text(json.dumps({"leadSessionId": "lead-1"}), encoding="utf-8")
        transcript = tmp_path / "t.jsonl"
        entry = {"type": "user", "teamName": "session-lead01", "agentName": "probe"}
        transcript.write_text(json.dumps(entry) + "\n", encoding="utf-8")
        hook = HookInputSubagentStart(
            taskId="mate-1", workspaceRoots=["/workspace"], hookName="SubagentStart", transcriptPath=str(transcript)
        )
        set_protocol(ClaudeCodeProtocol("SubagentStart"))
        with (
            patch("cline_hooks.frontends.claude_code.transcript.home_dir", return_value=tmp_path),
            patch("builtins.print"),
            pytest.raises(SystemExit),
        ):
            handle_subagent_start(hook)
        assert live_keys("lead-1") == {"lead-1:mate-1"}


class TestHandleSubagentStart:
    @staticmethod
    def _start(agent_id: str) -> None:
        hook = HookInputSubagentStart(
            taskId="task-1", workspaceRoots=["/workspace"], hookName="SubagentStart", agentId=agent_id
        )
        with patch("builtins.print"), pytest.raises(SystemExit):
            handle_subagent_start(hook)

    def test_counts_each_agent_once_under_the_parent_session(self) -> None:
        for agent_id in ("agent-a", "agent-a", "agent-b"):
            self._start(agent_id)
        assert agent_use_count("task-1") == 2

    def test_restart_makes_a_finished_agent_live_again(self) -> None:
        mark_finished("task-1:agent-a")
        self._start("agent-a")
        assert live_keys("task-1") == {"task-1:agent-a"}
        assert finished_keys("task-1") == set()

    def test_a_start_without_an_agent_id_records_nothing(self) -> None:
        self._start("")
        assert not has_agent_use("task-1")


class TestHandleTaskResume:
    def _run_raw(self, hook: HookInputTaskResume, store: TaskStateStore | None = None) -> str:
        output: list[str] = []
        with (
            patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
            patch(
                "cline_hooks.handlers.hooks.task_lifecycle._store",
                store or TaskStateStore(Path("/nonexistent")),
            ),
            pytest.raises(SystemExit),
        ):
            handle_task_resume(hook)
        return output[0]

    def _run(self, hook: HookInputTaskResume, store: TaskStateStore | None = None) -> dict[str, object]:
        return cast("dict[str, object]", json.loads(self._run_raw(hook, store)))

    def test_block_history_included_when_present(self, tmp_path: Path) -> None:
        store = TaskStateStore(tmp_path / "state.json")
        store.record_block("task-1", "tool", "reason")
        result = self._run(_task_resume([str(tmp_path)]), store=store)
        assert "interrupted" in cast("str", result["contextModification"])

    def test_no_block_history_when_none(self, tmp_path: Path) -> None:
        result = self._run(_task_resume([str(tmp_path)]))
        assert "interrupted" not in cast("str", result.get("contextModification", ""))

    def test_skills_preserved_on_resume(self, tmp_path: Path) -> None:
        record_skill("task-1", "git-usage")
        self._run(_task_resume([str(tmp_path)]))
        assert is_skill_called("task-1", "git-usage")

    def test_agent_use_preserved_on_resume(self, tmp_path: Path) -> None:
        record_agent_use("task-1", "Agent")
        self._run(_task_resume([str(tmp_path)]))
        assert has_agent_use("task-1")


class TestHandleTaskCancel:
    def _run(self, hook: HookInputTaskCancel, store: TaskStateStore | None = None) -> dict[str, object]:
        output: list[str] = []
        with (
            patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
            patch(
                "cline_hooks.handlers.hooks.task_lifecycle._store",
                store or TaskStateStore(Path("/nonexistent")),
            ),
            pytest.raises(SystemExit),
        ):
            handle_task_cancel(hook)
        return cast("dict[str, object]", json.loads(output[0]))

    def test_no_output_when_no_blocks(self, tmp_path: Path) -> None:
        result = self._run(_task_cancel([str(tmp_path)]))
        assert cast("str", result.get("contextModification", "")) == ""


class TestHandleTaskComplete:
    def _run(self, hook: HookInputTaskComplete, store: TaskStateStore | None = None) -> dict[str, object]:
        output: list[str] = []
        with (
            patch("builtins.print", side_effect=lambda s, **kw: output.append(s)),
            patch(
                "cline_hooks.handlers.hooks.task_lifecycle._store",
                store or TaskStateStore(Path("/nonexistent")),
            ),
            pytest.raises(SystemExit),
        ):
            handle_task_complete(hook)
        return cast("dict[str, object]", json.loads(output[0]))

    def test_clears_blocks_on_complete(self, tmp_path: Path) -> None:
        store = TaskStateStore(tmp_path / "state.json")
        store.record_block("task-1", "tool", "reason")
        self._run(_task_complete([str(tmp_path)]), store=store)
        assert store.get_blocks("task-1") == []

    def test_no_context_injected(self, tmp_path: Path) -> None:
        result = self._run(_task_complete([str(tmp_path)]))
        assert "contextModification" not in result

    def test_agent_use_reset_on_complete(self, tmp_path: Path) -> None:
        record_agent_use("task-1", "Agent")
        self._run(_task_complete([str(tmp_path)]))
        assert not has_agent_use("task-1")

    def test_finished_agents_reset_on_complete(self, tmp_path: Path) -> None:
        mark_finished("task-1:agent-a")
        self._run(_task_complete([str(tmp_path)]))
        assert finished_keys("task-1") == set()

    def test_workspace_state_reset_on_complete(self, tmp_path: Path) -> None:
        record_workspace("task-1", [str(tmp_path)])
        self._run(_task_complete([str(tmp_path)]))
        assert should_note_workspace_change("task-1", [str(tmp_path)]) is False
        assert should_note_workspace_change("task-1", ["/other"]) is True
