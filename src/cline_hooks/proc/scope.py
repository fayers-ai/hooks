"""Run a command in its own transient systemd user scope where one can start.

A process left in its spawner's cgroup dies when a supervisor stops that cgroup.
The module imports only the standard library, so the hook server's client can use it before the hook code loads.
"""

from __future__ import annotations

import shutil
import subprocess

_PROBE_SECONDS = 5


def in_user_scope(command: list[str], env: dict[str, str]) -> list[str]:
    """Return `command` prefixed with `systemd-run --user --scope` where `systemd-run` can start a scope with `env`.

    Returns:
        The command, prefixed or as given.
    """
    systemd_run = shutil.which("systemd-run", path=env.get("PATH"))
    if systemd_run is None:
        return command
    scope = [systemd_run, "--user", "--scope", "--quiet", "--collect"]
    try:
        probe = subprocess.run(
            [*scope, "true"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
            timeout=_PROBE_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return command
    return [*scope, *command] if probe.returncode == 0 else command
