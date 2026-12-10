from __future__ import annotations

import threading
from typing import TYPE_CHECKING

import pytest

from cline_hooks.core.protocol import set_protocol
from cline_hooks.state.track.skills import (
    is_session_end_skill,
    is_skill_called,
    is_wrap_up_skill,
    record_skill,
    required_skills_for,
    reset,
)
from tests.conftest import CanonicalProtocol, write_skill_commands

if TYPE_CHECKING:
    from pathlib import Path

_TASK = "task-1"


class TestRecordAndCheck:
    def test_skill_not_called_initially(self) -> None:
        assert not is_skill_called(_TASK, "git-usage")

    def test_record_marks_skill_as_called(self) -> None:
        record_skill(_TASK, "git-usage")
        assert is_skill_called(_TASK, "git-usage")

    def test_multiple_skills_tracked_independently(self) -> None:
        record_skill(_TASK, "git-usage")
        assert is_skill_called(_TASK, "git-usage")
        assert not is_skill_called(_TASK, "deploy")

    def test_reset_clears_skills_for_task(self) -> None:
        record_skill(_TASK, "git-usage")
        record_skill(_TASK, "deploy")
        reset(_TASK)
        assert not is_skill_called(_TASK, "git-usage")
        assert not is_skill_called(_TASK, "deploy")

    def test_reset_does_not_affect_other_tasks(self) -> None:
        record_skill(_TASK, "git-usage")
        record_skill("other-task", "git-usage")
        reset(_TASK)
        assert is_skill_called("other-task", "git-usage")

    def test_reset_clears_per_agent_entries_for_the_task(self) -> None:
        record_skill(f"{_TASK}:agent-a", "git-usage")
        reset(_TASK)
        assert not is_skill_called(f"{_TASK}:agent-a", "git-usage")

    def test_skills_isolated_per_task(self) -> None:
        record_skill(_TASK, "git-usage")
        assert not is_skill_called("other-task", "git-usage")

    def test_persists_across_reads(self) -> None:
        record_skill(_TASK, "git-usage")
        assert is_skill_called(_TASK, "git-usage")
        assert is_skill_called(_TASK, "git-usage")

    def test_concurrent_records_do_not_lose_updates(self) -> None:
        thread_count = 32
        barrier = threading.Barrier(thread_count)

        def record(index: int) -> None:
            barrier.wait()
            record_skill(_TASK, f"skill-{index}")

        threads = [threading.Thread(target=record, args=(i,)) for i in range(thread_count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        for i in range(thread_count):
            assert is_skill_called(_TASK, f"skill-{i}")


class TestIsSessionEndSkill:
    def test_use_skill_with_skill_key(self) -> None:
        assert is_session_end_skill("use_skill", {"skill": "session-end"})

    def test_cline_use_skill(self) -> None:
        assert is_session_end_skill("use_skill", {"skill_name": "session-end"})

    def test_read_skill_md(self) -> None:
        assert is_session_end_skill("read_file", {"path": "/home/user/.kiro/skills/session-end/SKILL.md"})

    def test_other_skill_not_detected(self) -> None:
        assert not is_session_end_skill("use_skill", {"skill": "git-usage"})

    def test_unrelated_tool_not_detected(self) -> None:
        assert not is_session_end_skill("execute_command", {"command": "echo hi"})


class TestIsWrapUpSkill:
    def test_session_end_is_wrap_up(self) -> None:
        assert is_wrap_up_skill("use_skill", {"skill": "session-end"})

    def test_handoff_is_wrap_up(self) -> None:
        assert is_wrap_up_skill("use_skill", {"skill": "handoff"})

    def test_handoff_via_read(self) -> None:
        assert is_wrap_up_skill("read_file", {"path": "/Users/me/.claude/skills/handoff/SKILL.md"})

    def test_unrelated_skill_not_wrap_up(self) -> None:
        assert not is_wrap_up_skill("use_skill", {"skill": "git-usage"})

    def test_unrelated_tool_not_wrap_up(self) -> None:
        assert not is_wrap_up_skill("execute_command", {"command": "echo hi"})


@pytest.mark.usefixtures("skill_commands")
class TestRequiredSkillsFor:
    def test_git_command_requires_git_usage(self) -> None:
        assert required_skills_for(["git"]) == {"git-usage": False}

    def test_blocking_command_requires_its_skill(self) -> None:
        assert required_skills_for(["deploy"]) == {"deploy": True}

    def test_each_command_adds_its_skill_in_order(self) -> None:
        assert list(required_skills_for(["deploy", "git"])) == ["deploy", "git-usage"]

    def test_unrelated_command_requires_nothing(self) -> None:
        assert required_skills_for(["just"]) == {}

    def test_empty_command_requires_nothing(self) -> None:
        assert required_skills_for([]) == {}

    def test_a_skill_blocks_where_any_of_its_commands_blocks(self, skill_commands: Path) -> None:
        write_skill_commands(
            skill_commands,
            {"a": [{"skill": "shared", "block": False}], "b": [{"skill": "shared", "block": True}]},
        )
        assert required_skills_for(["a", "b"]) == {"shared": True}

    @pytest.mark.parametrize(
        "manifest",
        ["not json", "[]", '{"deploy": "deploy"}', '{"deploy": [{"block": true}]}', '{"deploy": ["deploy"]}'],
        ids=["invalid-json", "list", "string-entries", "entry-without-skill", "string-entry"],
    )
    def test_a_malformed_manifest_guards_nothing(self, skill_commands: Path, manifest: str) -> None:
        (skill_commands / "skill-commands.json").write_text(manifest)
        assert required_skills_for(["deploy"]) == {}

    def test_a_missing_manifest_guards_nothing(self, skill_commands: Path) -> None:
        (skill_commands / "skill-commands.json").unlink()
        assert required_skills_for(["git"]) == {}

    def test_no_skills_directory_guards_nothing(self) -> None:
        set_protocol(CanonicalProtocol())
        assert required_skills_for(["git"]) == {}
