# Plugins

Plugins add command rules, build tool detection, research tools, tooling notes, and notes or blocks on any hook. Each extension point belongs to one owning plugin, and other plugins contribute to it.

`fai-hooks plugins` lists the loaded plugins, bundled and installed, and their extension points. The bundled plugins are in `src/cline_hooks/plugins/` and cover:

- Build tool detection and build failure alerts
- Shell command rules, such as `rm -f`, commit messages, inline JSON parsing and the push block
- Fixup guard: blocks a new commit that overlaps an unpushed one
- Skill guard: when a command or edit needs a skill, or a part file, that is not read yet, delivers its text. A command that needs a skill is blocked until the skill is read, and the block carries the skill text. Parts attach their text and let the call run. A read-only git call delivers the installed text of a skill that other git calls need, and runs without a block. The `skill-commands.json` file in the installed skills directory maps each command to its skills, as `{"<command>": [{"skill": "<name>", "block": <bool>}]}`
- File structure note: a new file that takes a folder to `MAX_FILES_PER_FOLDER` (`plugins/file_structure.py`) gets a note to use a subfolder, except at the repo root
- Guards for files managed by llm-prompts
- Research lookups, and the research trace at `Stop`
- Tooling notes, startup blocks and context usage notes
- Nudges for commit size, retrospectives, memory, delegation, plan handoff and stopped subagents
- Handoff acknowledgement between sessions
- Checkout lock: one editing session per file and per git working tree
- Bash timeout: a Pi bash call with no timeout gets `DEFAULT_BASH_TIMEOUT_SECONDS` (`plugins/bash_timeout.py`)
- Writer redirect: a Pi writer's edit in the primary checkout goes to its worktree
- Build redirect: a build piped into `grep`, `head` or `tail` writes to a log that the filter reads, where the frontend allows a rewrite. Other filtered builds are blocked
- Fork watch: a Pi fork's `llm-prompts watch` call is blocked with how to wait, unless it is a single plain watch call with `--help` or a `--timeout` from 0 to 600 seconds
- Fork guard: a lead's test run or debugger gets a note to use a fork, and a read of a file over `_LARGE_FILE_THRESHOLD` lines (`plugins/tool_guards.py`) is blocked and sent to a fork
- Tracking of skill loads, memory writes, agent spawns and MCP tool use

## Creating a plugin

1. Subclass `HooksPlugin`. Mark each extension point you contribute to with `@hookimpl`, using the extension point's name as the method name:

```python
import logging

from cline_hooks.plugin_api import (
    CanonicalHook,
    CommandRule,
    HookResult,
    HooksPlugin,
    PreToolUseKwargs,
    ToolingNote,
    hookimpl,
)


class MyPlugin(HooksPlugin):
    @hookimpl
    def build_commands(self) -> frozenset[str]:
        """Register custom build tool names."""
        return frozenset({"make", "cmake"})

    @hookimpl
    def command_rules(self) -> list[CommandRule]:
        """Block dangerous commands or enforce conventions."""
        return [
            CommandRule(
                command="docker",
                blocked_flags=frozenset({"--privileged"}),
                message="--privileged is not allowed.",
            ),
        ]

    @hookimpl
    def ecosystem_tooling_note(self, workspace_roots: list[str]) -> ToolingNote | None:
        """Supply this plugin's ecosystem tooling note for these workspace roots."""
        return None

    def on_hook(self, hook_name: str, *, logger: logging.Logger, **kwargs: object) -> HookResult | None:
        """Handle any hook event, returning notes and/or a block reason."""
        if hook_name == CanonicalHook.PRE_TOOL_USE:
            logger.debug("%s for tool %s", hook_name, PreToolUseKwargs.build(kwargs).tool_name)
        return None
```

   `cline_hooks.plugin_api` is the stable import path for plugins. Import everything a plugin uses from it, not from the modules behind it. It also exports `HookKwargs`, `PreShellKwargs`, `ToolFailedKwargs` and `TrackToolUseKwargs`. Build one from `kwargs` with its `build` method, after checking `hook_name`. It also exports `CanonicalHook`, `CanonicalTool`, `PluginScope`, `UserFacingNote`, `StartupBlock`, `ParsedCommand` and `extract_commands`.

   `on_hook` kwargs also carry `headless`, a bool. It is true when the session has no UI, such as a pi session started with `-p` or with `PI_CONTEXT_HEADLESS=1`. It is false on frontends that do not report it. A plugin that writes for a person to read, such as a startup block, can skip a headless session.

   Implement only the methods you need. A method may take a subset of the extension point's parameters. `@hookimpl(tryfirst=True)` runs first. `@hookimpl(optionalhook=True)` is ignored when the owner is not installed.

   A plugin that only fits some repos overrides `applies(self, workspace_roots: list[str]) -> bool`, which returns `True` by default. When it returns `False` for a hook's workspace roots, the plugin gets no `on_hook` call for that hook and its extension point contributions are left out. `fai-hooks plugins` shows whether each plugin applies to the current directory. Keep `applies` cheap, as it runs for each hook.

   An `on_hook` that raises is logged with the command, and the hook notes that the plugin was skipped. A gate plugin sets `fails_closed = True` on its class, so an exception on a pre-tool hook blocks the tool call with the error instead. The block names the `cline-hook plugins --disable <Name>` command. No fail-closed block stops that command for any plugin name, run on its own.

2. Register an entry point in your `pyproject.toml`. It may name a class, a module or a package. For a module or package, every `HooksPlugin` subclass in it is used. A package loads one submodule at a time in alphabetical order, so a submodule that fails to import is skipped:

```toml
[project.entry-points."cline_hooks"]
my-plugin = "my_package:MyPlugin"
my-plugins = "my_package.plugins"
```

3. Install your package next to cline-hooks, then rerun `cline-hook install pi` if you use pi, so its extension knows your recover script.

Entry points load after the bundled plugins, sorted by name, then value. An entry point plugin whose class name matches a bundled plugin replaces it, in the bundled plugin's place. `plugins_override` takes the final plugin set, so it skips this replacement. A plugin that fails to load or register, or that still defines a removed `get_*` method, is reported at TaskStart to both the agent and the user. For an entry point that fails to load, the report names its distribution and says to run `<distribution>-recover` when that script is on PATH, or to reinstall the distribution. In pi, a `cline-hook` that cannot start, times out or exits with an error at session start is reported the same way, naming the `<distribution>-recover` script of cline-hooks or a plugin distribution found on PATH (by name) or next to `cline-hook` (by full path), or else says to reinstall and rerun `cline-hook install pi`.

A distribution can ship a recover script that repairs its install. It is named `<distribution>-recover`, as written or PEP 503 normalized (`My_Plugin` gives `My_Plugin-recover` or `my-plugin-recover`). It must be executable and on PATH. Pi also accepts one next to `cline-hook` and then names its full path. Pi ignores relative PATH entries. The distribution may write it at runtime instead of declaring it as a console script, as llm-prompts does with `llm-prompts-recover`.

## Calling a model from a Stop hook

`complete_model` runs the `model_command` setting (see [configuration](configuration.md)) and never raises. A failed call returns `ModelReply(ok=False, reason=...)`, so a watcher allows the stop. A watcher on `Stop` returns its finding as a note. Kiro turns it into a block decision, and OpenCode exits 2 so the bridge sends a synthetic message. OpenCode sets `stop_hook_active` on the next Stop. Kiro never sends it, so cline-hooks allows one Stop after a block, until the next prompt. A watcher cannot loop. The call is synchronous, bounded by `model_timeout_seconds`.

```python
from cline_hooks.plugin_api import CanonicalHook, HookResult, HooksPlugin, ModelRequest, complete_model


class TurnWatcher(HooksPlugin):
    def on_hook(self, hook_name, **kwargs):
        if hook_name != CanonicalHook.STOP or kwargs.get("agent_id"):
            return None
        reply = complete_model(ModelRequest(system="Reply OK or name the problem.", prompt=str(kwargs["last_assistant_message"])))
        if reply.ok and reply.text != "OK":
            return HookResult(notes=[reply.text])
        return None
```

## Extension points

<!-- EXTENSION_POINTS_START -->
| Extension point | Owner | Purpose | Return |
|-----------------|-------|---------|--------|
| `build_commands()` | `BuildToolsPlugin` | Return command names that are considered build tools. | `frozenset[str]` |
| `command_rules()` | `CommandRulesPlugin` | Return CommandRule instances this plugin wants to enforce. | `list[CommandRule]` |
| `ecosystem_tooling_note(workspace_roots)` | `EcosystemPlugin` | Return this plugin's ecosystem tooling note for these workspace roots. | `ToolingNote \| None` |
| `research_tools()` | `ResearchPlugin` | Return the tools that count as research lookups, with their detail extractors. | `dict[str, Callable[[dict[str, Any]], str]]` |
| `startup_blocks(workspace_roots)` | `StartupBlocksPlugin` | Return the startup blocks this plugin injects at session start. | `list[StartupBlock]` |
<!-- EXTENSION_POINTS_END -->

`on_hook` is not an extension point. Every plugin that applies gets each hook event, in registration order.

## Merge rules

Contributions run `tryfirst` first, then the last-registered plugin first, so entry point plugins come before bundled ones. A contribution that is `None`, raises, or has the wrong type is skipped. Raising or a wrong type is logged against the plugin.

| Extension point | Merge rule |
|-----------------|------------|
| `build_commands` | The union of all contributions. |
| `command_rules` | Concatenated in order. The first matching rule wins. |
| `research_tools` | Merged in order. The first entry for a tool name wins. |
| `ecosystem_tooling_note` | The generic note unless one replaces it, then replacing notes, then additive notes. |
| `startup_blocks` | Joined, filtered by flags and sorted by (order, title). Each body gets the characters left. A body over budget becomes its fallback note, and a fallback note that does not fit is dropped. |

## Owning an extension point

Set `hookspecs` to a class of `@hookspec` methods. The first docstring line is the purpose:

```python
from cline_hooks.plugin_api import HooksPlugin, collect_contributions, hookspec


class LintersSpec:
    """Extension point for contributing linter commands."""

    @hookspec
    def linter_commands(self) -> frozenset[str]:
        """Return command names that are considered linters."""
        raise NotImplementedError


def all_linter_commands() -> frozenset[str]:
    return frozenset().union(*collect_contributions(LintersSpec.linter_commands, frozenset))


class LintersPlugin(HooksPlugin):
    hookspecs = LintersSpec
```

`collect_contributions(spec, expected, **kwargs)` returns every contributor's result of type `expected`, in contributor order. `kwargs` are the spec's parameters by name. The list is empty when nothing contributes or the owner is not loaded. The owner decides how they merge.

## CommandRule

```python
CommandRule(
    command="rm",  # command name to match
    blocked_flags=frozenset({"-f", "--force"}),  # flags that trigger a block
    message="rm -f is not allowed.",  # message returned to the LLM
    validator=my_validator_fn,  # optional custom validator
    top_level_only=False,  # True skips calls another tool made, such as a codemode script
)
```

A `validator` gets `(cmd: ParsedCommand, all_commands: list[ParsedCommand])` and returns `True` to block.

Parse a shell command with `parse_command` from `cline_hooks.handlers.commands`, never `bashlex.parse`. It raises `bashlex.errors.ParsingError` on a command bashlex cannot finish parsing. Pass the result to `extract_commands`.

## Session counts

`cline_hooks.state.store.session_counts(state_key)` returns the counts for one session and its subagents. cline-hooks sends them nowhere. A hook event writes its counts in one update of `session-counts.json`, and writes nothing when it counted nothing. A session not counted within `_COUNTS_TTL_SECONDS` in `src/cline_hooks/state/store.py` is dropped.

| Map | Key | Counts |
|-----|-----|--------|
| `agents` | The `subagent_type` of a subagent-spawning call, or the tool name when it has none | Subagent-spawning calls |
| `skills` | The skill name or `<skill>/<part>.md` key | Skill loads |
| `commands` | The slash command a user message starts with, without the `/` | Slash commands |
| `blocks` | The class name of the blocking plugin | Blocked calls |
| `plugins` | `<PluginClass>:<hook or scope name>` | Plugin results that were not `None` |
| `tool_wait_ms` | The tool name, or `other` for a name that is not 1 to 64 letters, digits or `_.:-` | Milliseconds from each call to its result |
| `tokens` | `input`, `output` or `cache_write` | Model tokens |

At `SessionEnd`, a frontend whose transcript reader implements `session_usage` (Claude Code) replaces `tool_wait_ms` and `tokens` with the totals of the session's transcript and its subagents' transcripts, before plugins run. They hold only tool names and numbers.
