"""Codex hook protocol."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, NoReturn

from cline_hooks.core.frontend import EXACT_MATCH, frontend
from cline_hooks.core.protocol import exit_allow, exit_block
from cline_hooks.core.vocabulary import CanonicalTool
from cline_hooks.frontends.claude_code.protocol import ClaudeCodeHookSpec
from cline_hooks.frontends.codex.install import CodexInstaller, home_dir
from cline_hooks.frontends.codex.models import CodexApplyPatchParams

if TYPE_CHECKING:
    from collections.abc import Mapping

    from cline_hooks.core.payload import ToolParams
    from cline_hooks.core.protocol import RawPayload


@frontend(
    name="codex",
    display_name="Codex",
    installer=CodexInstaller(),
    detect_priority=EXACT_MATCH,
    skills_dir=lambda: home_dir() / "skills",
)
class CodexProtocol(ClaudeCodeHookSpec):
    """Codex hook protocol.

    Codex reuses Claude Code's hook JSON shape but has its own tool names and
    `apply_patch` input, so it inherits that payload spec: its output channel is
    the plain exit-code contract, and its transcript format is undocumented.
    Only the `turn_id` field Codex adds to its turn-scoped events tells a Codex
    payload from a Claude Code one. Events without it, such as `SessionStart`,
    fall through to `ClaudeCodeProtocol` unless the installed hook command
    names the frontend.
    """

    own_tool_names: ClassVar[bool] = True
    tool_map: ClassVar[Mapping[str, CanonicalTool]] = {
        "Bash": CanonicalTool.SHELL,
        "exec_command": CanonicalTool.SHELL,
        "apply_patch": CanonicalTool.EDIT,
        "spawn_agent": CanonicalTool.SPAWN_AGENT,
        "send_input": CanonicalTool.SEND_MESSAGE,
        "web_search": CanonicalTool.WEB_SEARCH,
        "update_plan": CanonicalTool.BOOKKEEPING,
        "request_user_input": CanonicalTool.ASK_USER,
    }
    tool_models: ClassVar[Mapping[CanonicalTool, type[ToolParams]]] = {
        **ClaudeCodeHookSpec.tool_models,
        CanonicalTool.EDIT: CodexApplyPatchParams,
    }

    @classmethod
    def detect(cls, payload: RawPayload) -> bool:
        """Detect Codex's `turn_id` extension field.

        Returns:
            True if the payload carries a non-empty string `turn_id`, which Claude Code never sends.
        """
        data = payload.data
        if not isinstance(data, dict):
            return False
        turn_id = data.get("turn_id")
        return isinstance(turn_id, str) and bool(turn_id)

    def allow(self, message: str | None = None, *, system_message: str | None = None) -> NoReturn:
        """Allow via exit 0, context on stdout."""
        exit_allow(message)

    def block(self, message: str) -> NoReturn:
        """Block via exit 2, error on stderr."""
        exit_block(message)
