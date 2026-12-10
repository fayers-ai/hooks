"""Resource limits for processes a hook starts."""

from __future__ import annotations

import resource


def lift_cpu_limit() -> None:
    """Raise the CPU time soft limit to the hard limit, for a long-running child of a hook.

    Pass it as ``preexec_fn`` so a child such as ``llm-prompts update`` is not stopped by the hook's CPU cap.
    """
    hard = resource.getrlimit(resource.RLIMIT_CPU)[1]
    resource.setrlimit(resource.RLIMIT_CPU, (hard, hard))
