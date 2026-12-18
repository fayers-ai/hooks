"""A generic hooks frontend built from a core definition that has no hooks package.

Core's `parse_event` turns the payload into an event, and the exit-code
contract carries the answer back. A hooks package for the frontend replaces
this, where it needs a native output channel, install step or detection.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, NoReturn

from cline_hooks.core.frontend import REGISTERED_FRONTENDS, frontend
from cline_hooks.core.hook.models import HOOK_INPUTS, HookInput
from cline_hooks.core.protocol import HookRegistration, Protocol, exit_allow, exit_block
from cline_hooks.core.vocabulary import CanonicalHook

if TYPE_CHECKING:
    from collections.abc import Mapping

    from fai_core import Frontend

    from cline_hooks.core.frontend import FrontendSpec
    from cline_hooks.core.protocol import RawPayload


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


class GenericProtocol(Protocol):
    """Parse through a core frontend's `parse_event`, answer through exit codes."""

    core: ClassVar[type[Frontend]]
    supported_hooks: ClassVar[Mapping[CanonicalHook, HookRegistration]] = {
        hook: HookRegistration(hook.value) for hook in CanonicalHook
    }

    @classmethod
    def detect(cls, payload: RawPayload) -> bool:
        """Never claim a payload: the environment or settings name this frontend.

        Returns:
            False.
        """
        return False

    def parse(self, payload: RawPayload) -> HookInput:
        """Parse the payload with the core definition's `parse_event`.

        Returns:
            The matching HookInput subclass, carrying the event's fields.
        """
        event = self.core().parse_event(payload.data or {})
        data: dict[str, Any] = {
            "hookName": event.hook_name.value,
            "taskId": event.task_id,
            "workspaceRoots": list(event.workspace_roots),
            "transcriptPath": event.transcript_path,
            "agentType": event.agent_type,
            "agentId": event.agent_id,
            "headless": event.headless,
            "anchorId": event.anchor_id,
            "contextAnchors": list(event.context_anchors) if event.context_anchors is not None else None,
        }
        input_cls = HOOK_INPUTS.get(event.hook_name.value, HookInput)
        if input_cls.payload_field:
            data[input_cls.payload_field] = {_camel(key): value for key, value in event.fields.items()}
        return input_cls.build(data)

    def allow(self, message: str | None = None, *, system_message: str | None = None) -> NoReturn:
        """Allow via exit 0, context on stdout."""
        exit_allow(message)

    def block(self, message: str) -> NoReturn:
        """Block via exit 2, error on stderr."""
        exit_block(message)


def generic_spec(core: type[Frontend]) -> FrontendSpec:
    """Register a generic hooks frontend for a core frontend.

    Args:
        core: The core definition that supports hooks.

    Returns:
        The registered spec.
    """
    protocol = type(f"{core.__name__}Protocol", (GenericProtocol,), {"core": core})
    frontend(name=core.name, display_name=core.name)(protocol)
    return REGISTERED_FRONTENDS[core.name]
