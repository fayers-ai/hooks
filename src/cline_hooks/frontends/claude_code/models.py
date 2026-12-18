"""Claude Code's payload models: where its raw hook JSON differs from canonical."""

from __future__ import annotations

from pydantic import AliasChoices, Field, model_validator

from cline_hooks.core.hook.models import (
    PostToolUseFields,
    StopFields,
    TaskStartFields,
    UserPromptSubmitFields,
)
from cline_hooks.core.payload import Flag, ToolParams, diff_envelope, edit_blocks, line_range


class ClaudeCodePostToolUse(PostToolUseFields):
    """Claude Code's PostToolUse fields.

    `executionTimeMs` comes from `duration_ms`; `withheldReportAgentId` is set
    from an Agent result reporting its handback was withheld; `orphanedHandback`
    from a SubagentHandback failing because its spawner has ended.
    """

    executionTimeMs: int = Field(default=0, validation_alias="duration_ms")
    withheldReportAgentId: str = ""
    orphanedHandback: bool = False

    def frontend_kwargs(self) -> dict[str, object]:
        """Extra plugin dispatch kwargs a frontend derives from its own payload.

        Returns:
            The withheld-report agent id and orphaned-handback flag.
        """
        return {
            "withheld_report_agent_id": self.withheldReportAgentId,
            "orphaned_handback": self.orphanedHandback,
        }


class ClaudeCodeTaskStart(TaskStartFields):
    """Claude Code's TaskStart fields; `source` maps directly from the payload."""

    source: str = ""


class ClaudeCodeUserPromptSubmit(UserPromptSubmitFields):
    """Claude Code's UserPromptSubmit fields; `userMessage` comes from `prompt`."""

    userMessage: str = Field(default="", validation_alias="prompt")


class ClaudeCodeStop(StopFields):
    """Claude Code's Stop fields, from `stop_hook_active` and `last_assistant_message`."""

    stopHookActive: Flag = Field(default=False, validation_alias="stop_hook_active")
    lastAssistantMessage: str = Field(default="", validation_alias="last_assistant_message")


class ClaudeCodeReadParams(ToolParams):
    """Parameters for a Claude Code file read tool call.

    `path` is deliberately not optional - Claude Code always emits it, even
    when `file_path` is absent, unlike Kiro. `offset`/`limit` become a line range.
    """

    path: str = Field(default="", validation_alias="file_path")
    start_line: int | None = None
    end_line: int | None = None

    _line_range = model_validator(mode="before")(line_range)


class ClaudeCodeEditWriteParams(ToolParams):
    """Parameters for a Claude Code edit, multi-edit, notebook edit or write tool call.

    `MultiEdit` carries its edits as a list, rendered as one block per edit.
    """

    path: str | None = Field(default=None, validation_alias=AliasChoices("file_path", "notebook_path"))
    diff: str | None = None

    _diff = model_validator(mode="before")(
        diff_envelope("new_string", "content", "new_source", search_key="old_string")
    )
    _edits = model_validator(mode="before")(edit_blocks("old_string", "new_string"))


class ClaudeCodeShellParams(ToolParams):
    """Parameters for a Claude Code shell command execution tool call."""

    command: str = ""
