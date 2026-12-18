"""The `cline-hook` command line parser."""

from __future__ import annotations

import argparse
from importlib.metadata import version

from cline_hooks.core.host.install import binary_names


def _add_plugins_parser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add the `plugins` subcommand, which lists plugins or disables or enables one."""
    plugins_parser = sub.add_parser("plugins", help="List installed plugins, or disable or enable one")
    toggle_group = plugins_parser.add_mutually_exclusive_group()
    toggle_group.add_argument("--disable", metavar="NAME", help="Stop the named plugin running on any hook")
    toggle_group.add_argument("--enable", metavar="NAME", help="Let a disabled plugin run again")
    plugins_parser.add_argument("--reason", help="Why the plugin is disabled, shown in the plugin list")


def _listed_names(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> str:
    """Return the usage metavar naming only the subcommands that have help, so those added without it stay hidden."""
    listed = {action.dest for action in sub._choices_actions}  # ruff: ignore[private-member-access]
    return "{" + ",".join(name for name in sub.choices if name in listed) + "}"


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser.

    Returns:
        The configured argument parser.
    """
    from cline_hooks.core.host.frontends import FRONTENDS  # ruff: ignore[import-outside-top-level]

    parser = argparse.ArgumentParser(prog=binary_names()[0], description="AI coding assistant lifecycle hooks")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('cline-hooks')}")
    sub = parser.add_subparsers(dest="command")

    install_parser = sub.add_parser("install", help="Install hooks")
    install_sub = install_parser.add_subparsers(dest="install_mode")
    uninstall_parser = sub.add_parser("uninstall", help="Remove installed hooks")
    uninstall_sub = uninstall_parser.add_subparsers(dest="uninstall_mode", required=True)

    for frontend in FRONTENDS:
        installer = frontend.installer
        if installer is None:
            continue
        frontend_parser = install_sub.add_parser(frontend.name, help=installer.help)
        if installer.argument is not None:
            frontend_parser.add_argument(installer.argument.name, help=installer.argument.help)
        frontend_parser.add_argument(
            "--force", action="store_true", help="Repoint existing cline-hook entries even where their binary exists"
        )
        uninstall_frontend = uninstall_sub.add_parser(frontend.name, help=f"Remove {frontend.display_name} hooks")
        if installer.argument is not None:
            uninstall_frontend.add_argument(installer.argument.name, help=installer.argument.help)

    cline_parser = uninstall_sub.add_parser("cline")
    cline_parser.add_argument("target_dir", help="Directory the Cline hooks were installed into")
    uninstall_sub.add_parser("copilot")
    uninstall_sub.metavar = _listed_names(uninstall_sub)

    _add_plugins_parser(sub)

    retro_parser = sub.add_parser("retro-count", description="Read or reset the retrospective session counter")
    retro_group = retro_parser.add_mutually_exclusive_group(required=True)
    retro_group.add_argument("--get", action="store_true", help="Print the current session count")
    retro_group.add_argument("--reset", action="store_true", help="Reset the session count to zero")

    ack_parser = sub.add_parser(
        "handoff-ack", help="Release sessions blocked by an owed or awaited handoff acknowledgement"
    )
    ack_parser.add_argument(
        "--clear", action="store_true", required=True, help="Clear every owed and awaited acknowledgement"
    )

    unlock_parser = sub.add_parser("unlock", description="Drop this session's checkout locks")
    unlock_parser.add_argument("path", nargs="?", help="Unlock only this file, default every lock the session holds")
    unlock_parser.add_argument("--session", required=True, help=argparse.SUPPRESS)

    serve_parser = sub.add_parser("serve")
    serve_parser.add_argument("--stop", action="store_true", help="Stop the running hook server")

    sub.add_parser("timings", description="Print the hook server's p50 and p99 time per frontend from the log")

    sub.metavar = _listed_names(sub)
    return parser
