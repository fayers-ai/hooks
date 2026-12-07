low := `command -v nice > /dev/null && echo "nice -n 10"`
# Half the cores this process may use, at least 4 where it may use that many.
test_cores := `python3 -c 'import os; n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(); print(max(n // 2, min(n, 4)))'`

@_default: lint _local

[parallel]
ci: lint-check _checks test-cov

[parallel]
_local: _checks test

[parallel]
_checks: type-check dead-code duplicate-code ascii-code file-length ts-lint ts-type-check

@_uv:
    uv -V 2> /dev/null || { echo 'Please install uv: https://docs.astral.sh/uv/getting-started/installation/'; exit 1;}

lint: _uv
    uv run ruff check --fix --show-fixes src/ tests/
    uv run ruff format src/ tests/

lint-check: _uv
    uv run ruff check src/ tests/
    uv run ruff format --check src/ tests/

type-check: _uv
    {{low}} uv run mypy src/ tests/

dead-code: _uv
    {{low}} uv run vulture

duplicate-code: _uv
    {{low}} uv run pylint --disable=all --enable=duplicate-code --score=n src/

# Fail on any non-ascii character in code. Write one as an escape such as \u00b7.
ascii-code:
    git grep -nP '[^\x00-\x7f]' -- '*.py' '*.ts' '*.js' '*.mjs'; test $? -eq 1

max_file_lines := "400"

# Fail on a code file changed since the merge-base with origin/main: a new file over max_file_lines, or a longer one over max_file_lines plus 10%. Test files are exempt.
file-length:
    #!/bin/sh
    warn() { echo "file-length: $*" >&2; }
    if ! git fetch -q origin main 2> /dev/null; then
        git rev-parse -q --verify origin/main > /dev/null || { warn "cannot fetch origin/main, skipping."; exit 0; }
        warn "cannot fetch origin/main, using the local copy."
    fi
    base="$(git merge-base origin/main HEAD 2> /dev/null)"
    if [ -z "$base" ] && [ "$(git rev-parse --is-shallow-repository)" = true ]; then
        git fetch -q --unshallow origin 2> /dev/null
        base="$(git merge-base origin/main HEAD 2> /dev/null)"
    fi
    if [ -z "$base" ] && git rev-parse -q --verify HEAD^2 > /dev/null; then
        base="$(git rev-parse HEAD^1)"
    fi
    [ -n "$base" ] || { warn "cannot find the merge base, skipping."; exit 0; }
    changes="$(git diff -M --name-status --diff-filter=d "$base")" || exit 1
    tab="$(printf '\t')"
    { printf '%s\n' "$changes"; git ls-files --others --exclude-standard | sed "s/^/A$tab/"; } | {
        status=0
        while IFS="$tab" read -r kind old new; do
            file="${new:-$old}"
            case "$file" in *.py|*.ts|*.js|*.mjs) ;; *) continue ;; esac
            case "$file" in tests/*|*/tests/*|*.test.ts|*.test.js|test_*.py|*/test_*.py) continue ;; esac
            lines="$(wc -l < "$file")"
            before="$(git show "$base:$old" 2> /dev/null | wc -l)"
            limit={{max_file_lines}}
            [ "$before" -gt 0 ] && limit=$(( {{max_file_lines}} * 11 / 10 ))
            if [ "$lines" -gt "$limit" ] && [ "$lines" -gt "$before" ]; then
                echo "$file has $lines lines, over the limit of $limit (was $before)." >&2
                status=1
            fi
        done
        exit $status
    }

@_pnpm:
    pnpm install --frozen-lockfile --silent

ts-lint: _pnpm
    {{low}} pnpm exec biome check --error-on-warnings

ts-type-check: _pnpm
    {{low}} pnpm exec tsc -p tsconfig.json

test *args: _uv
    {{low}} uv run pytest -vv --nf {{ if args =~ '--pdb' { "-p no:xdist" } else { "-n " + test_cores + " --dist worksteal" } }} {{args}}

test-cov: (test "--cov")

# Records the Claude Code hook entries before the upgrade smoke test.
upgrade-seed:
    #!/bin/sh
    set -eu
    settings="$HOME/.claude/settings.json"
    record="${XDG_STATE_HOME:-$HOME/.local/state}/cline-hooks-upgrade-smoke/hooks.json"
    if ! jq -e '[.hooks[]?[]?.hooks[]? | select(.type == "command")] | length > 0' "$settings" > /dev/null; then
        echo "upgrade-seed: $settings has no hook commands. Run 'cline-hook install claude-code' first." >&2
        exit 1
    fi
    mkdir -p "$(dirname "$record")"
    jq '.hooks' "$settings" > "$record"
    echo "upgrade-seed: recorded the hook entries of $settings in $record"

# Checks that every Claude Code hook command still exists and accepts a PreToolUse payload.
upgrade-smoke:
    #!/bin/sh
    set -eu
    settings="$HOME/.claude/settings.json"
    record="${XDG_STATE_HOME:-$HOME/.local/state}/cline-hooks-upgrade-smoke/hooks.json"
    fail() { echo "upgrade-smoke: $*" >&2; exit 1; }
    [ -f "$record" ] || fail "$record is missing. Run 'just upgrade-seed' first."
    missing="$(jq -r --slurpfile now "$settings" 'keys[] | select(($now[0].hooks[.] // []) | length == 0)' "$record")"
    [ -z "$missing" ] || fail "$settings lost the hook events: $(echo $missing)"
    commands="$(jq -r '[.hooks[]?[]?.hooks[]? | select(.type == "command") | .command] | unique[]' "$settings")"
    [ -n "$commands" ] || fail "$settings has no hook commands."
    payload="$(jq -cn --arg cwd "$PWD" '{session_id: "upgrade-smoke", transcript_path: "", cwd: $cwd, hook_event_name: "PreToolUse", tool_name: "Read", tool_input: {file_path: ($cwd + "/README.md")}}')"
    echo "$commands" | while IFS= read -r command; do
        set -f
        set -- $command
        set +f
        while [ $# -gt 0 ]; do
            case "$1" in *=*) shift ;; *) break ;; esac
        done
        [ $# -gt 0 ] || fail "the hook command '$command' names no program."
        case "$1" in
            */*) [ -f "$1" ] && [ -x "$1" ] || fail "the hook command '$command' runs $1, which is missing or not executable." ;;
            *) command -v "$1" > /dev/null || fail "the hook command '$command' runs $1, which is not on PATH." ;;
        esac
        if ! output="$(printf '%s' "$payload" | sh -c "$command" 2>&1)"; then
            printf '%s\n' "$output" >&2
            fail "the hook command '$command' failed on a PreToolUse payload."
        fi
        echo "upgrade-smoke: ok: $command"
    done
