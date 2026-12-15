from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
import importlib
import importlib.metadata
import logging
import pkgutil
import re
import shutil
from types import ModuleType
from typing import TYPE_CHECKING, Any, ClassVar

import pluggy

from cline_hooks.core.payload import rewritten_parameters
from cline_hooks.core.vocabulary import DISABLE_PLUGIN, NO_RESET_TASK_START_SOURCES, PRE_TOOL_HOOKS, CanonicalHook
import cline_hooks.plugins as _plugins_pkg
from cline_hooks.state.files.disabled_plugins import disabled_plugins
from cline_hooks.state.store import count

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Mapping, Sequence

logger = logging.getLogger("hooks.plugin_loader")

ENTRY_POINT_GROUP = "cline_hooks"
hookspec = pluggy.HookspecMarker("cline_hooks")
hookimpl = pluggy.HookimplMarker("cline_hooks")


@dataclass
class UserFacingNote:
    """A note destined for the user rather than the model.

    Attributes:
        user_text: Human-readable copy, free of model-directive text, shown
            directly to the user on frontends that support a user channel.
    """

    user_text: str


@dataclass
class HookResult:
    """Result from a plugin hook handler.

    Attributes:
        notes: Context strings to inject into the response.
        block: If set, block the tool call with this reason.
        user_notes: Notes destined for the user rather than the model.
        updated_input: The tool's complete input as it should run, on
            frontends that can change a call's input.
        fallback_notes: Context strings shown only on frontends that cannot
            apply `updated_input`.
        skills: The note carrying each required skill's text, by skill key.
        passive_notes: Notes for a Stop that need no reply. A frontend that can
            show them without a new turn does, and the rest treat them as notes.
    """

    notes: list[str] = field(default_factory=list)
    block: str | None = None
    user_notes: list[UserFacingNote] = field(default_factory=list)
    updated_input: dict[str, Any] | None = None
    fallback_notes: list[str] = field(default_factory=list)
    skills: dict[str, str] = field(default_factory=dict)
    passive_notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class AgentInfo:
    """Identity of the subagent or teammate a hook call is running in.

    Attributes:
        agent_type: The agent type name, empty when unknown.
        agent_id: The subagent id, None for the main agent and teammates.
        parent_task_id: The spawning task's id, None unless running in a subagent.
        is_teammate: True for a split-pane agent-team teammate.
    """

    agent_type: str = ""
    agent_id: str | None = None
    parent_task_id: str | None = None
    is_teammate: bool = False


def is_subagent(kwargs: Mapping[str, object]) -> bool:
    """Return True if a hook call is running inside a spawned subagent.

    A subagent carries a non-empty agent_id, and a split-pane agent-team teammate
    carries is_teammate; the main agent loop has neither.

    Args:
        kwargs: The raw keyword arguments passed to on_hook.

    Returns:
        True for a subagent or teammate, False otherwise.
    """
    agent_id = kwargs.get("agent_id")
    return (isinstance(agent_id, str) and bool(agent_id)) or kwargs.get("is_teammate") is True


LIFECYCLE_RESET_HOOKS = frozenset({CanonicalHook.TASK_START, CanonicalHook.TASK_COMPLETE, CanonicalHook.SUBAGENT_STOP})


def reset_on_lifecycle(
    hook_name: str,
    kwargs: Mapping[str, object],
    reset: Callable[[str], None],
    hooks: frozenset[CanonicalHook] = LIFECYCLE_RESET_HOOKS,
) -> bool:
    """Reset a task's plugin state on the lifecycle hooks in ``hooks``.

    TASK_START resets unless the task resumed or compacted, TASK_COMPLETE always
    resets, and SUBAGENT_STOP resets only inside a subagent.

    Args:
        hook_name: The hook or plugin-scope name.
        kwargs: The raw keyword arguments passed to on_hook.
        reset: Clears the plugin's state for a task ID.
        hooks: The lifecycle hooks the plugin resets on.

    Returns:
        True when hook_name is one of ``hooks``, so the plugin has nothing else to do.
    """
    if hook_name not in hooks:
        return False
    task_id = kwargs.get("task_id")
    resets = {
        CanonicalHook.TASK_START: kwargs.get("source") not in NO_RESET_TASK_START_SOURCES,
        CanonicalHook.TASK_COMPLETE: True,
        CanonicalHook.SUBAGENT_STOP: is_subagent(kwargs),
    }[CanonicalHook(hook_name)]
    if isinstance(task_id, str) and resets:
        reset(task_id)
    return True


def _agent_info(kwargs: Mapping[str, object]) -> AgentInfo | None:
    """Build the agent identity a hook call is running in from its flat agent kwargs.

    Args:
        kwargs: The raw keyword arguments passed to on_hook.

    Returns:
        The agent identity, or None when the call carries no agent type, id or teammate flag.
    """
    agent_type, agent_id = str(kwargs.get("agent_type") or ""), str(kwargs.get("agent_id") or "")
    is_teammate = kwargs.get("is_teammate") is True
    if not (agent_type or agent_id or is_teammate):
        return None
    task_id = str(kwargs.get("task_id", ""))
    parent_task_id = None
    if agent_id and task_id.endswith(f":{agent_id}"):
        parent_task_id = task_id.removesuffix(f":{agent_id}")
    return AgentInfo(agent_type, agent_id or None, parent_task_id, is_teammate)


_workspace_roots: ContextVar[list[str] | None] = ContextVar("workspace_roots", default=None)


@contextmanager
def workspace(workspace_roots: list[str]) -> Generator[None, None, None]:
    """Skip, while active, each plugin whose `applies` is False for these workspace roots.

    Args:
        workspace_roots: The workspace roots of the hook being handled.

    Yields:
        None, while the workspace is active.
    """
    token = _workspace_roots.set(workspace_roots)
    try:
        yield
    finally:
        _workspace_roots.reset(token)


def applies_here(plugin: HooksPlugin) -> bool:
    """Return whether a plugin applies to the active workspace, which is every plugin outside one.

    Args:
        plugin: The plugin to check.

    Returns:
        False only when a workspace is active and the plugin's `applies` returns False for it.
    """
    roots = _workspace_roots.get()
    return roots is None or plugin.applies(roots)


def collect_hook_results(plugins: list[HooksPlugin], hook_name: str, **kwargs: object) -> HookResult:
    """Collect and merge HookResults from all plugins for a given hook.

    Args:
        plugins: The loaded plugin instances.
        hook_name: The hook event name.
        **kwargs: Hook-specific keyword arguments passed to each plugin.

    Returns:
        A merged HookResult with all notes, the final input and the first block reason found.
        Each plugin sees the `parameters` (and `command`) as the earlier plugins rewrote them.
        Disabled plugins and plugins that do not apply to the active workspace are skipped.
        A plugin whose `on_hook` or `applies` raises is noted and skipped, or blocks a tool if `fails_closed`
        (except a command that disables a plugin).

    Raises:
        MemoryError: A plugin ran out of memory, which the caller handles for the whole hook.
    """
    kwargs.setdefault("agent", _agent_info(kwargs))
    task_id = str(kwargs.get("task_id") or "")
    merged = HookResult()
    disabled = disabled_plugins()
    for plugin in sorted((p for p in plugins if type(p).__name__ not in disabled), key=lambda p: p.runs_last):
        plugin_logger = plugin.logger.getChild(hook_name)
        try:
            result = plugin.on_hook(hook_name, logger=plugin_logger, **kwargs) if applies_here(plugin) else None
        except MemoryError:
            raise
        except Exception as exc:
            plugin_logger.exception("Hook raised on command: %r", cmd := str(kwargs.get("command", "")))
            result = HookResult(notes=[f"{(name := type(plugin).__name__)} failed on {hook_name}, so it was skipped."])
            if plugin.fails_closed and hook_name in PRE_TOOL_HOOKS and not re.fullmatch(rf"{DISABLE_PLUGIN} \w+", cmd):
                result = HookResult(block=f"{name} raised {exc!r}. Run `{DISABLE_PLUGIN} {name}` to turn it off.")
        if result is None:
            continue
        count(task_id, "plugins", f"{type(plugin).__name__}:{hook_name}")
        if result.notes or result.user_notes or result.block or result.updated_input or result.skills:
            plugin_logger.info("Produced a hook result")
        merged.notes.extend(note for note in [*result.notes, *result.skills.values()] if note.strip())
        merged.skills = {**result.skills, **merged.skills}
        merged.passive_notes.extend(note for note in result.passive_notes if note.strip())
        merged.user_notes.extend(result.user_notes)
        merged.fallback_notes.extend(note for note in result.fallback_notes if note.strip())
        if result.updated_input is not None:
            merged.updated_input = result.updated_input
            kwargs["parameters"] = rewritten_parameters(str(kwargs.get("tool_name", "")), result.updated_input)
            if "command" in kwargs:
                kwargs["command"] = result.updated_input.get("command", kwargs["command"])
        if result.block and merged.block is None:
            merged.block = result.block
            count(task_id, "blocks", type(plugin).__name__)
    return merged


class HooksPlugin:
    """Base class for hook plugins.

    Override any methods to provide custom behaviour. All methods return
    empty/None by default so the core framework has zero built-in opinions.

    Attributes:
        hookspecs: The class of @hookspec methods this plugin publishes as an
            extension point, or None if it publishes none.
        handles_peer_messages: Whether this plugin still receives UserPromptSubmit
            events for cross-session peer messages, which all other plugins skip.
        runs_last: Whether this plugin runs after every plugin that does not set it,
            so it sees the result of their checks and rewrites.
        fails_closed: Whether an exception in this plugin on a pre-tool hook blocks the call instead of skipping it.
    """

    hookspecs: ClassVar[type | None] = None
    handles_peer_messages: ClassVar[bool] = False
    runs_last: ClassVar[bool] = False
    fails_closed: ClassVar[bool] = False

    @property
    def logger(self) -> logging.Logger:
        """This plugin's dedicated logger, named after its concrete class."""
        return logging.getLogger(f"hooks.{type(self).__name__}")

    def applies(self, workspace_roots: list[str]) -> bool:
        """Return whether this plugin applies to these workspace roots.

        A plugin that does not apply gets no hook events and its contributions are left out.

        Args:
            workspace_roots: The workspace roots of the hook being handled.

        Returns:
            True by default.
        """
        return True

    def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
        """Handle any hook event, returning notes and/or a block reason.

        Args:
            hook_name: The hook event name (e.g. "TaskStart", "PreToolUse").
            logger: This plugin's hook-scoped child logger.
            **kwargs: Hook-specific keyword arguments.

        Returns:
            A HookResult with notes/block, or None to do nothing.
        """
        return None


class _PluginCache:
    """Holds the cached plugin list and its plugin manager for the process lifetime."""

    def __init__(self) -> None:
        self._loaded: list[HooksPlugin] | None = None
        self._manager: pluggy.PluginManager | None = None
        self._problems: list[str] = []
        self._load_failures: list[str] = []

    def get(self) -> list[HooksPlugin] | None:
        """Return the cached plugin list, or None if not yet loaded."""
        return self._loaded

    def get_manager(self) -> pluggy.PluginManager | None:
        """Return the plugin manager built for the cached plugin list, or None if not yet built."""
        return self._manager

    def get_problems(self) -> list[str]:
        """Return the problems recorded while loading the cached plugin list."""
        return self._problems

    def get_load_failures(self) -> list[str]:
        """Return the problems recorded for plugins that failed to load."""
        return self._load_failures

    def add_problem(self, problem: str) -> None:
        """Record a problem met while loading plugins."""
        self._problems.append(problem)

    def add_load_failure(self, problem: str) -> None:
        """Record a plugin that failed to load, as a problem and as a load failure."""
        self.add_problem(problem)
        self._load_failures.append(problem)

    def set(
        self,
        plugins: list[HooksPlugin] | None,
        manager: pluggy.PluginManager | None = None,
        problems: list[str] | None = None,
        load_failures: list[str] | None = None,
    ) -> None:
        """Store the loaded plugin list, with the manager built for it and the problems met loading it, if any."""
        self._loaded = plugins
        self._manager = manager
        self._problems = problems or []
        self._load_failures = load_failures or []


_plugin_cache = _PluginCache()

REMOVED_PLUGIN_METHODS = (
    "get_build_commands",
    "get_command_rules",
    "get_state_write_tool_names",
    "get_research_tool_names",
    "get_research_detail_extractors",
    "get_tooling_note",
)


def _module_plugins(module: ModuleType) -> list[HooksPlugin]:
    """Instantiate the plugin classes defined in a module, ignoring imported ones.

    Args:
        module: The module to scan.

    Returns:
        One instance per HooksPlugin subclass defined in the module.
    """
    return [
        attr()
        for attr in vars(module).values()
        if (
            isinstance(attr, type)
            and issubclass(attr, HooksPlugin)
            and attr is not HooksPlugin
            and attr.__module__ == module.__name__
        )
    ]


def _package_plugins(package: ModuleType) -> list[HooksPlugin]:
    """Instantiate plugins from each submodule of a package, alphabetically, isolating import failures.

    Args:
        package: The package whose submodules to scan.

    Returns:
        The plugins from every submodule that imported successfully.
    """
    plugins: list[HooksPlugin] = []
    for name in sorted(info.name for info in pkgutil.iter_modules(package.__path__, package.__name__ + ".")):
        try:
            plugins.extend(_module_plugins(importlib.import_module(name)))
        except Exception:
            logger.exception("Failed to load plugin module: %s", name)
            _plugin_cache.add_load_failure(f"Plugin module {name} failed to load and is ignored")
    return plugins


def _entry_point_plugins(obj: object) -> list[HooksPlugin]:
    """Instantiate plugins from a loaded entry point naming a class, module or package.

    Args:
        obj: The object the entry point resolved to.

    Returns:
        The plugins it provides, or an empty list if it is none of the supported kinds.
    """
    if isinstance(obj, type):
        return [obj()] if issubclass(obj, HooksPlugin) else []
    if isinstance(obj, ModuleType):
        return _package_plugins(obj) if hasattr(obj, "__path__") else _module_plugins(obj)
    return []


def _recover_names(dist: str) -> list[str]:
    """Return the `<dist>-recover` script names for a distribution, as written and PEP 503 normalized."""
    return list(dict.fromkeys(f"{name}-recover" for name in (dist, re.sub(r"[-_.]+", "-", dist).lower())))


def recover_scripts() -> list[str]:
    """Return the recover script names of cline-hooks and of every distribution shipping a plugin.

    Returns:
        The sorted `<dist>-recover` names, each as written and PEP 503 normalized.
    """
    dists = {"cline-hooks"} | {
        ep.dist.name
        for ep in importlib.metadata.entry_points(group=ENTRY_POINT_GROUP)
        if ep.dist is not None and ep.dist.name
    }
    return sorted({name for dist in dists for name in _recover_names(dist)})


def _external_load_failure(ep: importlib.metadata.EntryPoint) -> str:
    """Describe an entry point that failed to load.

    Args:
        ep: The entry point that failed to load.

    Returns:
        The problem line, naming how to repair the distribution that ships the entry point.
    """
    if ep.dist is None:
        return f"External plugin {ep.name} failed to load and is ignored"
    dist = ep.dist.name
    recover = next((name for name in _recover_names(dist) if shutil.which(name)), None)
    fix = f"Run `{recover}`" if recover else f"Reinstall {dist}"
    return f"External plugin {ep.name} from {dist} failed to load and is ignored. {fix} to repair it."


def replace_by_class_name(bundled: Sequence[HooksPlugin], external: Sequence[HooksPlugin]) -> list[HooksPlugin]:
    """Merge external plugins into the bundled ones, an external plugin replacing the bundled one with its class name.

    This is the only place that decides which plugin wins a name. A replacement takes the bundled plugin's
    place in the order, and an external plugin with no bundled namesake comes after them all.
    `plugins_override` bypasses it, as it installs the final set of plugins as given.

    Args:
        bundled: The plugins bundled with this package.
        external: The plugins entry points contribute.

    Returns:
        The merged plugins.
    """
    replacements = {type(plugin).__name__: plugin for plugin in external}
    merged = [replacements.pop(type(plugin).__name__, plugin) for plugin in bundled]
    return [*merged, *(plugin for plugin in external if type(plugin).__name__ in replacements)]


def load_plugins() -> list[HooksPlugin]:
    """Load all plugins: bundled from cline_hooks.plugins, then external entry points.

    Entry points may name a plugin class, a module or a package, and load in
    (name, value) order. An external plugin replaces the bundled plugin with the same
    class name (see `replace_by_class_name`). Results are cached for the lifetime of the process.

    Returns:
        List of loaded HooksPlugin instances.
    """
    cached = _plugin_cache.get()
    if cached is not None:
        return cached

    _plugin_cache.set(None)
    loaded_bundled = _package_plugins(_plugins_pkg)
    loaded_external: list[HooksPlugin] = []

    for ep in sorted(importlib.metadata.entry_points(group=ENTRY_POINT_GROUP), key=lambda ep: (ep.name, ep.value)):
        try:
            loaded_external.extend(_entry_point_plugins(ep.load()))
        except Exception:
            logger.exception("Failed to load external plugin: %s", ep.name)
            _plugin_cache.add_load_failure(_external_load_failure(ep))

    logger.debug("Bundled plugins: %s", ",".join([plugin.__class__.__name__ for plugin in loaded_bundled]))
    logger.debug("External plugins: %s", ",".join([plugin.__class__.__name__ for plugin in loaded_external]))
    loaded = replace_by_class_name(loaded_bundled, loaded_external)
    for plugin in loaded:
        for method in REMOVED_PLUGIN_METHODS:
            if hasattr(plugin, method):
                _plugin_cache.add_problem(f"{type(plugin).__name__} defines removed method {method}, which is ignored")

    _plugin_cache.set(loaded, None, _plugin_cache.get_problems(), _plugin_cache.get_load_failures())
    return loaded


def get_plugin_problems() -> list[str]:
    """Return the problems met loading plugins and registering their hookimpls.

    Returns:
        One short description per problem; empty if every plugin loaded cleanly.
    """
    get_plugin_manager()
    return list(_plugin_cache.get_problems())


def get_plugin_load_failures() -> list[str]:
    """Return the problems recorded for plugins that failed to load.

    Returns:
        One short description per plugin or plugin module that failed to load; empty if all loaded.
    """
    load_plugins()
    return list(_plugin_cache.get_load_failures())


def _build_plugin_manager(plugins: Sequence[HooksPlugin]) -> pluggy.PluginManager:
    """Build a plugin manager with every plugin's hookspecs added and its hookimpls registered.

    Args:
        plugins: The plugins, in registration order.

    Returns:
        A manager where a plugin whose hookimpls do not match their specs is logged and left unregistered.
    """
    manager = pluggy.PluginManager("cline_hooks")
    for plugin in plugins:
        if plugin.hookspecs is not None:
            manager.add_hookspecs(plugin.hookspecs)
    for plugin in plugins:
        try:
            manager.register(plugin)
        except pluggy.PluginValidationError:
            manager.unregister(plugin)
            plugin.logger.exception("Invalid hook implementation; plugin contributes nothing")
            _plugin_cache.add_problem(f"{type(plugin).__name__} has an invalid hook implementation and is ignored")
    return manager


def get_plugin_manager() -> pluggy.PluginManager:
    """Return the process-cached plugin manager for load_plugins().

    Returns:
        The manager holding every loaded plugin's hookspecs and hookimpls.
    """
    plugins = load_plugins()
    manager = _plugin_cache.get_manager()
    if manager is None:
        manager = _build_plugin_manager(plugins)
        _plugin_cache.set(plugins, manager, _plugin_cache.get_problems(), _plugin_cache.get_load_failures())
    return manager


@contextmanager
def plugins_override(plugins: Sequence[HooksPlugin]) -> Generator[None, None, None]:
    """Make load_plugins() and get_plugin_manager() see exactly these plugins, restoring the previous state on exit.

    The plugins are the final set: nothing is loaded or merged, so `replace_by_class_name` does not apply.

    Args:
        plugins: The plugins to install.

    Yields:
        None, while the override is active.
    """
    previous = (
        _plugin_cache.get(),
        _plugin_cache.get_manager(),
        _plugin_cache.get_problems(),
        _plugin_cache.get_load_failures(),
    )
    _plugin_cache.set(list(plugins))
    try:
        yield
    finally:
        _plugin_cache.set(*previous)


def collect_contributions[T](spec: Callable[..., object], expected: type[T], **kwargs: object) -> list[T]:
    """Collect the results every plugin's hookimpl returns for an owner's hookspec.

    None, raising and wrong-typed results are skipped; the last two are logged against the contributor.
    A raise in the contributor's `applies` counts as a raising result.
    So are the contributions of disabled plugins and of plugins that do not apply to the active workspace.

    Args:
        spec: The owner's hookspec method.
        expected: The runtime type each result must be.
        **kwargs: The spec's parameters by name.

    Returns:
        One result per enabled contributor, tryfirst first and then last-registered first; empty if the owner is not
        loaded.
    """
    hook = getattr(get_plugin_manager().hook, spec.__name__, None)
    if hook is None or not hook.has_spec():
        return []
    contributions: list[T] = []
    disabled = disabled_plugins()
    for impl in reversed(hook.get_hookimpls()):
        if type(impl.plugin).__name__ in disabled:
            continue
        contributor_logger = impl.plugin.logger.getChild(spec.__name__)
        try:
            result = impl.function(*(kwargs[name] for name in impl.argnames)) if applies_here(impl.plugin) else None
        except Exception:
            contributor_logger.exception("Contribution raised")
            continue
        if result is None:
            continue
        if not isinstance(result, expected):
            contributor_logger.error("Contribution is %s, expected %s", type(result).__name__, expected.__name__)
            continue
        contributions.append(result)
    return contributions


# Deprecated alias for backward compatibility with external plugins.
ClineHooksPlugin = HooksPlugin
