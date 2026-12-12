# cline-hooks

One `fai-hooks` command runs lifecycle hooks for Antigravity, Claude Code, Codex, Kiro, OpenCode and Pi. Plugins add notes to a session or block a tool call.

## Install

```bash
uv tool install "git+https://github.com/fayers-ai/hooks.git"
```

With [llm-prompts](https://github.com/fayers-ai/prompts), add this to `~/.config/llm-prompts/config.toml` and run `llm-prompts setup`:

```toml
[[tools]]
name = "cline-hooks"
source = "git+https://github.com/fayers-ai/hooks.git"
```

## Use

Register the hooks with each assistant:

```bash
fai-hooks install claude-code
fai-hooks install pi
fai-hooks install kiro ~/.kiro/agents/my-agent.json
```

`fai-hooks install --help` lists every assistant. `fai-hooks uninstall <assistant>` removes only the cline-hooks entries. `fai-hooks plugins` lists the loaded plugins.

`cline-hook` still works as a deprecated alias for `fai-hooks` and prints a warning.

## Docs

- [Configuration](docs/configuration.md): env vars and command notes
- [Frontends](docs/frontends.md): install notes and the hooks each assistant fires
- [Plugins](docs/plugins.md): what the bundled plugins do and how to write your own
