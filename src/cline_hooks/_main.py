from __future__ import annotations

import contextlib
import logging
from logging.handlers import MemoryHandler, RotatingFileHandler
import os
from pathlib import Path
import resource
import signal
import sys
import time
from typing import TYPE_CHECKING, NoReturn
import warnings

from cline_hooks.config import get_max_memory_mb
from cline_hooks.core.frontend import select_protocol
from cline_hooks.core.hook.registry import HOOK_HANDLERS
from cline_hooks.core.hook.response import allow, emit
from cline_hooks.core.host.cli import build_parser
from cline_hooks.core.plugin import workspace
from cline_hooks.core.protocol import Protocol, RawPayload, exit_allow, set_protocol
from cline_hooks.core.shared.legacy import LegacyImportWarning
from cline_hooks.core.state import set_hook_context
import cline_hooks.handlers.hooks.post_tool_use  # ruff: ignore[unused-import]
import cline_hooks.handlers.hooks.pre_compact  # ruff: ignore[unused-import]
import cline_hooks.handlers.hooks.pre_tool_use  # ruff: ignore[unused-import]
import cline_hooks.handlers.hooks.stop  # ruff: ignore[unused-import]
import cline_hooks.handlers.hooks.task_lifecycle  # ruff: ignore[unused-import]
import cline_hooks.handlers.hooks.user_prompt  # ruff: ignore[unused-import]
from cline_hooks.state.paths import get_data_dir
from cline_hooks.state.store import flush_counts
from cline_hooks.state.track.finished import touch_live
from cline_hooks.uninstall import remove_legacy_copilot_hooks, uninstall

if TYPE_CHECKING:
    import argparse
    from types import FrameType

    from cline_hooks.core.hook.models import HookInput


class _InvocationContextFilter(logging.Filter):
    """Stamps every record with the current invocation's frontend and agent."""

    def __init__(self) -> None:
        super().__init__()
        self.frontend = "-"
        self.agent = "-"

    def filter(self, record: logging.LogRecord) -> bool:
        """Attach the current invocation context to the record and always allow it through.

        Returns:
            True, unconditionally.
        """
        if self.frontend == "-" or self.agent == "main":
            record.context = self.frontend
        else:
            record.context = f"{self.frontend}/{self.agent}"
        return True


_invocation_filter = _InvocationContextFilter()

_LOG_MAX_BYTES = 10 * 1024 * 1024
_LOG_BACKUP_COUNT = 3
_BYTES_PER_MB = 1024 * 1024
_HOOK_CPU_SECONDS = 30
_MAX_PAYLOAD_CHARS = 16 * 1024 * 1024
_GIT_PACK_SHARE_OF_MEMORY = 4
_GIT_PACK_WINDOW_MB = 32

logger = logging.getLogger("hooks")

handler_seconds: list[float] = []
"""The last hook's handler time, empty where none ran. The hook server logs it."""

hook_name: list[str] = []
"""The last hook's name, empty where its input did not parse. The hook server logs it."""


def _configure_logging() -> None:
    """Send all log records to the rotating cline-hooks log file, including those logged while finding it."""
    held = MemoryHandler(capacity=sys.maxsize)
    logging.root.addHandler(held)
    try:
        log_file = get_data_dir() / "cline-hooks.log"
    finally:
        logging.root.removeHandler(held)
    logging.basicConfig(
        level=logging.DEBUG,
        handlers=[RotatingFileHandler(log_file, maxBytes=_LOG_MAX_BYTES, backupCount=_LOG_BACKUP_COUNT)],
        format="%(asctime)s %(levelname)s %(name)s[%(context)s]: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    logging.root.handlers[0].addFilter(_invocation_filter)
    held.setTarget(logging.root.handlers[0])
    held.close()


class _CpuTimeExceededError(BaseException):
    """The hook process used up its CPU time."""


def _raise_cpu_time_exceeded(_signum: int, _frame: FrameType | None) -> NoReturn:
    raise _CpuTimeExceededError


def _within_hard_limit(limit: int, value: int) -> int:
    """Return `value`, lowered to the resource's current hard limit.

    Returns:
        The value the resource limit can be set to.
    """
    hard = resource.getrlimit(limit)[1]
    return value if hard == resource.RLIM_INFINITY else min(value, hard)


def _fit_git_in_memory_cap(max_memory_mb: int) -> None:
    """Make git child processes, which inherit the memory cap, map pack files in windows that fit it."""
    pack_limit_mb = max_memory_mb // _GIT_PACK_SHARE_OF_MEMORY
    settings = {
        "core.packedGitLimit": f"{pack_limit_mb}m",
        "core.packedGitWindowSize": f"{min(_GIT_PACK_WINDOW_MB, pack_limit_mb)}m",
    }
    count = int(raw_count) if (raw_count := os.environ.get("GIT_CONFIG_COUNT", "")).isdigit() else 0
    for index, (key, value) in enumerate(settings.items(), start=count):
        os.environ[f"GIT_CONFIG_KEY_{index}"] = key
        os.environ[f"GIT_CONFIG_VALUE_{index}"] = value
    os.environ["GIT_CONFIG_COUNT"] = str(count + len(settings))


def _limit_resources() -> None:
    """Cap this process's data, CPU time and core dumps, raising _CpuTimeExceededError at the CPU cap."""
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    signal.signal(signal.SIGXCPU, _raise_cpu_time_exceeded)
    max_memory_mb = get_max_memory_mb()
    _fit_git_in_memory_cap(max_memory_mb)
    memory_hard = resource.getrlimit(resource.RLIMIT_DATA)[1]
    # macOS can reject a finite RLIMIT_DATA, so the hook runs without a memory cap there.
    with contextlib.suppress(ValueError):
        resource.setrlimit(
            resource.RLIMIT_DATA,
            (_within_hard_limit(resource.RLIMIT_DATA, max_memory_mb * _BYTES_PER_MB), memory_hard),
        )
    # Only the soft limit is set, so a long-running child can lift it with cline_hooks.proc.limits.lift_cpu_limit.
    cpu_hard = resource.getrlimit(resource.RLIMIT_CPU)[1]
    resource.setrlimit(resource.RLIMIT_CPU, (_within_hard_limit(resource.RLIMIT_CPU, _HOOK_CPU_SECONDS), cpu_hard))


def _tool_name(hook: HookInput) -> str:
    """Return the tool a hook is about, or "-" for a hook about no tool.

    Returns:
        The tool name.
    """
    fields = getattr(hook, "preToolUse", None) or getattr(hook, "postToolUse", None)
    return str(getattr(fields, "toolName", "-"))


def _parse_hook(payload: RawPayload) -> tuple[Protocol, HookInput]:
    """Detect the frontend, configure logging for it, parse the payload, and set the agent context state applies to.

    Returns:
        The detected protocol and the parsed hook input.
    """
    proto = select_protocol(payload).from_payload(payload)
    set_protocol(proto)
    proto.configure_logging()
    hook = proto.parse(payload)
    set_hook_context(hook.stateKey, hook.anchorId, hook.contextAnchors)
    if hook.liveKey:
        touch_live(hook.liveKey)
    _invocation_filter.frontend = proto.frontend_spec.name if proto.frontend_spec else "-"
    _invocation_filter.agent = hook.agentId or hook.agentType or "main"
    return proto, hook


def _run_hook() -> NoReturn:
    """Read hook input from stdin, dispatch it, and write the session counts it gathered."""
    warnings.filterwarnings("ignore", category=LegacyImportWarning)
    try:
        _dispatch_hook()
    finally:
        try:
            flush_counts()
        except Exception:
            logger.exception("Failed to write the session counts")


def _allow_unparsed() -> NoReturn:
    """Allow a hook whose input failed to parse, even where no frontend can be selected."""
    try:
        unread = RawPayload.from_stdin("")
        set_protocol(select_protocol(unread).from_payload(unread))
    except Exception:
        logger.exception("Failed to select a protocol for the unparsed hook")
        exit_allow()
    allow()


def _dispatch_hook() -> NoReturn:
    """Read hook input from stdin and dispatch to the appropriate handler."""
    logger.debug("=== start ===")
    handler_seconds.clear()
    hook_name.clear()
    raw = sys.stdin.readline(_MAX_PAYLOAD_CHARS + 1)
    if len(raw) > _MAX_PAYLOAD_CHARS:
        logger.warning("Allowed a hook payload over %d characters without reading it", _MAX_PAYLOAD_CHARS)
        unread = RawPayload.from_stdin("")
        set_protocol(select_protocol(unread).from_payload(unread))
        allow()
    try:
        payload = RawPayload.from_stdin(raw.removesuffix("\n"))
        proto, hook = _parse_hook(payload)
    except Exception:
        logger.exception("Failed to parse hook input")
        _allow_unparsed()

    hook_name.append(str(hook.hookName))
    if not proto.fires(hook.hookName):
        logger.debug("Ignoring %s: not a hook %s fires", hook.hookName, type(proto).__name__)
        allow()

    handler = HOOK_HANDLERS.get(hook.hookName)
    if handler is not None:
        started = time.perf_counter()
        try:
            with workspace(hook.workspaceRoots):
                outcome = handler(hook)
        except (MemoryError, _CpuTimeExceededError) as error:
            resource_name = "memory" if isinstance(error, MemoryError) else "CPU time"
            logger.warning("Allowed %s for %s: the hook ran out of %s", hook.hookName, _tool_name(hook), resource_name)
            allow()
        finally:
            handler_seconds.append(time.perf_counter() - started)
        if outcome is not None:
            emit(outcome)

    allow()


def _plugins_command(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    """List the plugins, or disable or enable the one `args` names, matching names case-insensitively.

    `--enable` also matches a disabled plugin that is no longer loaded, so its entry can be removed.

    Returns:
        The exit code: 1 when listing finds a plugin that failed to load, else 0.
    """
    from cline_hooks.core.plugin import load_plugins  # ruff: ignore[import-outside-top-level]
    from cline_hooks.state.files import disabled_plugins  # ruff: ignore[import-outside-top-level]

    requested = args.disable or args.enable
    if requested is None:
        return _list_plugins()
    names = {type(plugin).__name__ for plugin in load_plugins()}
    if args.enable:
        names |= disabled_plugins.disabled_plugins().keys()
    name = next((name for name in names if name.lower() == requested.lower()), None)
    if name is None:
        parser.error(f"unknown plugin: {requested}. Run `fai-hooks plugins` to list them.")
    elif args.disable:
        disabled_plugins.disable(name, args.reason)
    else:
        disabled_plugins.enable(name)
    return 0


def _list_plugins() -> int:
    """Print all loaded plugins and their capabilities, then each plugin that failed to load to stderr.

    Returns:
        1 if any plugin failed to load, else 0.
    """
    import pluggy  # ruff: ignore[import-outside-top-level]

    from cline_hooks.core.extension_points import list_extension_points  # ruff: ignore[import-outside-top-level]
    from cline_hooks.core.plugin import (  # ruff: ignore[import-outside-top-level]
        HooksPlugin,
        get_plugin_load_failures,
        get_plugin_manager,
        load_plugins,
    )
    from cline_hooks.state.files.disabled_plugins import disabled_plugins  # ruff: ignore[import-outside-top-level]

    plugins = load_plugins()
    load_failures = get_plugin_load_failures()
    for failure in load_failures:
        print(failure, file=sys.stderr)  # ruff: ignore[print]
    if not plugins:
        print("No plugins loaded.")  # ruff: ignore[print]
        return int(bool(load_failures))

    manager = get_plugin_manager()
    extension_points = list_extension_points(plugins)
    disabled = disabled_plugins()

    for plugin in plugins:
        name = type(plugin).__name__
        owned = [
            f"{point.name}({point.params}) -> {point.return_type}: {point.purpose}"
            for point in extension_points
            if point.owner == name
        ]
        contributions = sorted(caller.name for caller in manager.get_hookcallers(plugin) or [])
        overrides_on_hook = type(plugin).on_hook is not HooksPlugin.on_hook
        print(f"{name} ({type(plugin).__module__})")  # ruff: ignore[print]
        print("  extension points:")  # ruff: ignore[print]
        for line in owned or ["none"]:
            print(f"    {line}")  # ruff: ignore[print]
        print(f"  contributes to:  {', '.join(contributions) if contributions else 'none'}")  # ruff: ignore[print]
        print(f"  on_hook:         {'overridden' if overrides_on_hook else 'not overridden'}")  # ruff: ignore[print]
        try:
            applies = "yes" if plugin.applies([str(Path.cwd())]) else "no"
        except Exception as error:
            logger.exception("%s.applies raised", name)
            applies = f"error: {type(error).__name__}: {error}"
        print(f"  applies here:    {applies}")  # ruff: ignore[print]
        if name in disabled:
            entry = disabled[name]
            state = f"disabled: {entry['reason'] or 'no reason given'} (since {entry['at']})"
        else:
            state = "enabled"
        print(f"  state:           {state}")  # ruff: ignore[print]

    try:
        manager.check_pending()
    except pluggy.PluginValidationError as error:
        print(f"check_pending: failed - {error}")  # ruff: ignore[print]
    else:
        print("check_pending: clean")  # ruff: ignore[print]
    return int(bool(load_failures))


def _parse_args(parser: argparse.ArgumentParser) -> argparse.Namespace:
    """Parse the command line, and for a subcommand print the deprecated variable warnings on stderr.

    Returns:
        The parsed arguments.
    """
    args = parser.parse_args()
    if args.command:
        from cline_hooks.settings import deprecation_warnings  # ruff: ignore[import-outside-top-level]

        for warning in deprecation_warnings():
            print(f"warning: {warning}", file=sys.stderr)  # ruff: ignore[print]
    return args


def main() -> NoReturn:  # ruff: ignore[complex-structure, too-many-branches]
    """Entrypoint - dispatches to install subcommands or hook processing."""
    _configure_logging()
    if len(sys.argv) == 1:
        _limit_resources()
        _run_hook()

    parser = build_parser()
    args = _parse_args(parser)

    if args.command == "install":
        from cline_hooks.core.host.frontends import FRONTENDS_BY_NAME  # ruff: ignore[import-outside-top-level]

        frontend = FRONTENDS_BY_NAME.get(args.install_mode or "")
        if frontend is None or frontend.installer is None:
            build_parser().parse_args(["install", "--help"])
        else:
            argument = frontend.installer.argument
            target = getattr(args, argument.name) if argument is not None else None
            remove_legacy_copilot_hooks()
            frontend.install(target, force=args.force)
        sys.exit(0)

    if args.command == "uninstall":
        uninstall(args)
        sys.exit(0)

    if args.command == "plugins":
        sys.exit(_plugins_command(parser, args))

    if args.command == "retro-count":
        from cline_hooks.state.track import retrospective  # ruff: ignore[import-outside-top-level]

        if args.reset:
            retrospective.reset()
        else:
            print(retrospective.get_count())  # ruff: ignore[print]
        sys.exit(0)

    if args.command == "handoff-ack":
        from cline_hooks.core.shared.handoff_acks import clear_acks  # ruff: ignore[import-outside-top-level]

        clear_acks()
        sys.exit(0)

    if args.command == "unlock":
        from cline_hooks.core.shared.checkout_locks import release  # ruff: ignore[import-outside-top-level]

        release(args.session, args.path)
        sys.exit(0)

    if args.command == "serve":
        from cline_hooks import server  # ruff: ignore[import-outside-top-level]

        sys.exit(server.stop() if args.stop else server.serve())

    if args.command == "timings":
        from cline_hooks.hook_server.timings import print_timings  # ruff: ignore[import-outside-top-level]

        sys.exit(print_timings(get_data_dir() / "cline-hooks.log"))

    _limit_resources()
    _run_hook()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.exception("Unexpected error", exc_info=e)
        raise
