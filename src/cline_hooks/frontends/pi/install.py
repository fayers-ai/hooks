"""Pi hook installation - writes a bridge extension into pi's extensions directory."""

from __future__ import annotations

import contextlib
import os
from pathlib import Path
import shlex
import subprocess
from typing import TYPE_CHECKING, ClassVar

from cline_hooks.core.host.install import Installer, remove_bridge, resolve_binary, write_bridge

if TYPE_CHECKING:
    from cline_hooks.core.protocol import Protocol


def home_dir() -> Path:
    """Return pi's config directory.

    Returns:
        `$PI_CODING_AGENT_DIR` where set, else ~/.pi/agent.
    """
    override = os.environ.get("PI_CODING_AGENT_DIR")
    return Path(override).expanduser() if override else Path.home() / ".pi" / "agent"


_INSTALL_KEY_PLACEHOLDER = "__CLINE_HOOK_INSTALL_KEY__"
_INSTALL_KEY_SCRIPT = "from cline_hooks.server import install_key; print(install_key())"
_INSTALL_KEY_TIMEOUT_SECONDS = 30


def server_install_key(binary: Path) -> str:
    """Return the hook server's install key in the Python environment `binary` runs in.

    Returns:
        The key its `#!` interpreter prints, or "" where the binary has none or it fails.
    """
    try:
        with binary.open("rb") as script:
            first = script.readline().decode().strip()
        if not first.startswith("#!"):
            return ""
        completed = subprocess.run(
            [*shlex.split(first[2:]), "-c", _INSTALL_KEY_SCRIPT],
            capture_output=True,
            text=True,
            check=True,
            timeout=_INSTALL_KEY_TIMEOUT_SECONDS,
        )
    except (OSError, UnicodeDecodeError, ValueError, subprocess.SubprocessError):
        return ""
    return completed.stdout.strip()


class PiInstaller(Installer):
    """Installs cline-hooks as a pi extension.

    Pi runs no hook commands, only TypeScript extensions, so the installer
    writes one that pipes each registered event to the cline-hook binary.
    """

    help: ClassVar[str] = "Install Pi hooks into extensions/cline-hooks.ts in $PI_CODING_AGENT_DIR or ~/.pi/agent"

    def extension_path(self) -> Path:
        """Return where the bridge extension is written.

        Returns:
            Path to cline-hooks.ts in pi's global extensions directory.
        """
        return home_dir() / "extensions" / "cline-hooks.ts"

    def server_client_path(self) -> Path:
        """Return where the hook server client the extension imports is written.

        Returns:
            Path to server.ts in a cline-hooks folder next to the extension, which pi does not load on its own.
        """
        return self.extension_path().with_suffix("") / "server.ts"

    def install(self, protocol_cls: type[Protocol], target: str | None, *, force: bool = False) -> None:
        """Write the bridge extension, pointed at the resolved binary.

        Args:
            protocol_cls: The pi protocol; the extension relays its hooks.
            target: Unused; pi's install takes no argument.
            force: Unused; the extension is always repointed at the resolved binary.
        """
        key = server_install_key(resolve_binary())
        write_bridge(__package__, "cline-hooks/server.ts", self.server_client_path(), {_INSTALL_KEY_PLACEHOLDER: key})
        write_bridge(__package__, "extension.ts", self.extension_path())

    def uninstall(self, protocol_cls: type[Protocol], target: str | None) -> None:
        """Delete the bridge extension and its hook server client.

        Args:
            protocol_cls: Unused; the extension has no other entries.
            target: Unused; pi's install takes no argument.
        """
        remove_bridge(self.extension_path())
        self.server_client_path().unlink(missing_ok=True)
        with contextlib.suppress(OSError):
            self.server_client_path().parent.rmdir()
