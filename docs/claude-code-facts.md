# Claude Code facts the design relies on

What the docs say (checked 2026-12-04, Claude Code 2.1.332 installed), for handover step 2. Sources: [hooks](https://code.claude.com/docs/en/hooks), [hooks guide](https://code.claude.com/docs/en/hooks-guide), [plugins overview](https://code.claude.com/docs/en/plugins/overview), [plugins reference](https://code.claude.com/docs/en/plugins-reference), [skills](https://code.claude.com/docs/en/skills), [install](https://code.claude.com/docs/en/plugins/install).

Parts of the long pages were read through a summary, not word for word. Those items are marked *(summary)*. Items marked **verify** should be tried in a real session before the architecture relies on them.

## Hook events we use

Every event gets `session_id`, `transcript_path`, `cwd`, `hook_event_name`, and usually `permission_mode`.

| Event | Extra input | Can add context for Claude | Can block | `systemMessage` shown to user |
|---|---|---|---|---|
| SessionStart | `source` (`startup`, `resume`, `clear`, `compact`, `fork`) | yes: plain stdout or `hookSpecificOutput.additionalContext` | no | yes |
| UserPromptSubmit | `prompt` | yes: plain stdout or `additionalContext` | yes (`decision: "block"` or exit 2) | yes |
| PreToolUse | `tool_name`, `tool_input`, `tool_use_id` | yes: `additionalContext` | yes: `permissionDecision: "deny"` + `permissionDecisionReason` (or exit 2, stderr = reason) | yes |
| PostToolUse | as PreToolUse + `tool_response`, `duration_ms` | yes: `additionalContext`; `decision: "block"` + `reason` puts feedback next to the result | no (tool already ran) | yes |
| PostToolUseFailure | `tool_name`, `tool_input`, `error`, `is_interrupt`, `duration_ms` | yes: `additionalContext` | no | yes |
| Stop | `stop_hook_active`, `last_assistant_message` | yes | yes: `decision: "block"` + `reason` makes Claude continue | yes |
| PreCompact | `trigger` (`manual`, `auto`), `custom_instructions` | plain stdout becomes **compaction instructions**, not context | exit 2 blocks compaction | **no**, discarded |
| SessionEnd | `reason` | no | no | **no**: all JSON output discarded; 1.5 s total budget |

- `additionalContext` must be inside `hookSpecificOutput` with `hookEventName`; a top-level `additionalContext` is silently ignored.
- Stdout counts as JSON only if it is one JSON object and nothing else.
- Context output is capped at **10,000 characters per hook**. Past that, Claude gets a file path and a 2,000-character preview.
- A failed Bash call: the command is in `tool_input.command`. The exit code has no field of its own; it is the first line of `error` (`Exit code N`). PostToolUseFailure does not fire on permission denials or invalid input. **verify** that a Bash command exiting non-zero fires PostToolUseFailure and not PostToolUse.
- Stop hooks: after 8 continuations in a row with no tool call, Claude Code overrides the block *(summary)*. Use `stop_hook_active` to avoid loops.

## Exit codes

- `0`: success; stdout is parsed as above. Claude never sees stderr from a hook that exits 0.
- `2`: blocking error; stderr is the reason, sent to Claude where the event can block. On SessionStart it is shown to the user only.
- Anything else: a non-blocking error. The action goes ahead, and the user sees a `<hook> hook failed` notice with stderr. A hook config can set `onFailure: "block"` to change this; we won't.

## Matchers, parallelism, timeouts

- The matcher is checked against the tool name (Pre/PostToolUse, PostToolUseFailure), `source` (SessionStart), `trigger` (PreCompact) or `reason` (SessionEnd). UserPromptSubmit and Stop take no matcher.
- If the matcher holds only letters, digits, `_`, `-`, `|` and `,`, it's an exact name or list (`Edit|Write`). Otherwise it's an **unanchored** JS regex (`Edit.*` also matches `NotebookEdit`).
- A per-handler `if` field takes permission-rule syntax (`Bash(git *)`, `Edit(*.cs)`) on tool events.
- **All matching hooks run in parallel**, and PostToolUse fires concurrently for parallel tool calls. Every hook's `additionalContext` is kept.
- `timeout` is in **seconds**, per handler. The default is 600 for command hooks, lowered to 30 on UserPromptSubmit. A timed-out PreToolUse hook does **not** block the call: it fails open on its own.
- `async: true` exists. We don't use it (no background processes).

## Plugins

- **Layout** from the plugin root: `.claude-plugin/plugin.json`, `skills/<name>/SKILL.md`, `commands/*.md` (legacy; "prefer `skills/`"), `agents/`, `hooks/hooks.json`, `.mcp.json`, `bin/`.
- **`bin/` is on the Bash tool's PATH** while the plugin is enabled, so Claude can run `mem` as a bare command. The docs don't say whether it's also on PATH for hooks; hooks should call `"${CLAUDE_PLUGIN_ROOT}/bin/mem"` (quoted).
- **`hooks/hooks.json`**: `{"description": "...", "hooks": {"PreToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/bin/...\"", "timeout": 5}]}]}}`. An exec form with `args` also exists and needs no shell quoting.
- **`${CLAUDE_PLUGIN_ROOT}`**: the installed copy's absolute path; it changes on update. It's exported to hook processes and substituted in skill and command Markdown, but it's **not** in the environment of Bash-tool commands.
- **`${CLAUDE_PLUGIN_DATA}`**: `~/.claude/plugins/data/<plugin-id>/`, one per plugin (not per project). It survives updates and is deleted on uninstall unless `--keep-data`. It's exported to hooks and substituted in plugin skill text; it's not in the Bash-tool environment.
- **`${CLAUDE_PROJECT_DIR}`**: the project root, for hooks; it stays the root inside a worktree.
- **Installing copies the plugin** to `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`. Anything outside `solution/` isn't there, so vendored libraries must sit inside `solution/`. `--plugin-dir` (as `try-plugin` uses) loads it in place.
- **Install commands**: `/plugin marketplace add owner/repo`, then `/plugin install name@marketplace`. The one-step form is `/plugin install name --marketplace owner/repo` (v2.1.275+).
- `claude plugin validate <path> [--strict]` checks paths stay inside the plugin and warns on missing `author`/`version`, a non-kebab-case name, a `CLAUDE.md` at the plugin root (it isn't loaded), and an unquoted `${CLAUDE_PLUGIN_ROOT}` in a shell-form hook.

## Command and skill names

- Custom commands are **merged into skills**. Both are namespaced: `skills/mem/SKILL.md` in plugin `never-say-it-twice` is `/never-say-it-twice:mem`. A **skill** can also be called by its bare name (`/mem`) unless another command has that name. For `commands/*.md` files the docs show only the namespaced form.
- The name comes from the skill's folder, or from frontmatter `name`.
- Useful frontmatter: `description`, `when_to_use`, `argument-hint`, `disable-model-invocation: true` (only the user can invoke it), `user-invocable: false` (only Claude can), `allowed-tools`, `model`.
- Arguments: `$ARGUMENTS`, `$0`, `$1`, …; there are no real subcommands. `/mem doctor` is `/mem` with `$ARGUMENTS = "doctor"`.

## What this changes in the design

1. **The wrap-up sweep can't run at SessionEnd.** SessionEnd can't reach Claude, show the user anything, or take more than 1.5 s. PreCompact can only steer the summary, not make Claude propose entries. **Proposed:** do the sweep at **Stop** (`decision: "block"` with a short "check for rules worth keeping" reason, once per turn that had a capture signal, guarded by `stop_hook_active`). PreCompact stdout can still tell the summary to keep pending candidates. SessionEnd at most writes the checkpoint, within 1.5 s.
2. **"Fail open, but loudly" works with `systemMessage`** on SessionStart, UserPromptSubmit, Pre/PostToolUse, PostToolUseFailure and Stop, but **not** on PreCompact or SessionEnd. Errors there go to the local error log, and the next SessionStart reports them.
3. **Learning from failures has a real event:** PostToolUseFailure gives `tool_input.command` and `error` (first line `Exit code N`). The design holds.
4. **Concurrent writes are confirmed:** hooks run in parallel and PostToolUse fires concurrently. The lock plus atomic rename is needed, not optional.
5. **Commands should be skills** in `skills/<name>/SKILL.md`, with `disable-model-invocation: true` on the read-only shortcuts (`/principles`, `/gotchas`, `/mem-haiku`). `/mem` stays one skill taking `$ARGUMENTS`. Bare names work unless they clash; the namespaced form always works.
6. **`bin/mem` on PATH** fits the design as is.
7. **Where local state lives:** the design says `$XDG_STATE_HOME/<plugin>/<repo-id>/`. `CLAUDE_PLUGIN_DATA` is the documented alternative, but it's not in the Bash-tool environment, so `mem` would have to be told the path when Claude calls it. Keeping XDG (falling back to `~/.local/state`, on macOS too) works the same from hooks and from Claude, and stays out of a clone's reach. **Proposed: keep XDG.**
8. **The session-start budget fits:** ~1,500 tokens is far under the 10,000-character cap.
9. **Timeouts:** set small explicit `timeout` values (seconds) per hook. A timed-out PreToolUse fails open by itself, which matches the policy. The time-out itself isn't announced, so the internal deadline must hit first and print the `systemMessage`.

## Checked with the probe plugin (2026-12-04, Claude Code 2.1.332)

The probe is `tests/probe/` (see its README). It ran headless with `claude -p` and the same settings as `./try-plugin` (`--setting-sources project,local`, `--plugin-dir`).

- **Confirmed: a Bash command exiting non-zero fires PostToolUseFailure, not PostToolUse.** `error` is `Exit code N`, followed by a newline and the command's stderr when there is any (`false` gave just `Exit code 1`; `ls /missing` gave `Exit code 2\nls: cannot access …`). `is_interrupt` is `false`. A command that succeeds fires PostToolUse, with `tool_response` = `{stdout, stderr, interrupted, isImage, noOutputExpected}`.
- **Confirmed: `systemMessage` reaches the user.** It's emitted as a user-facing event: `{"type": "system", "subtype": "informational", "level": "notice", "content": "PreToolUse:Bash says: <message>"}`. Claude Code puts `<event>:<tool> says:` in front. It isn't in Claude's context. **Seen interactively too:** each message is a dim, indented line under the tool call ("Ran 1 shell command · 1 failed"). It's visible without verbose mode, but quiet, so our messages must be short and start with the plugin's name.
- **Confirmed: bare `/mem` reaches the plugin skill**, and arguments arrive in `$ARGUMENTS` (`/mem doctor` gives `args=[doctor]`). The namespaced form `/nsit-probe:mem status` works too, interactively as well. Arguments arrive exactly as typed (`Doctor` stays `Doctor`), so `mem` should match subcommands without regard to case.

## Found while trying the plugin (2026-12-04, store merge)

- **Claude Code's Bash safety check refuses a heredoc with an inline TOML table that holds a quote.** `mem add` with `trigger = { command_regex = '^dotnet build' }` in the heredoc was refused before running: "Contains brace with quote character (expansion obfuscation)". The same data written as a table header (`[trigger]` and then `command_regex = '^dotnet build'` on the next line) went through. `mem` accepts both forms. The `mem` skill (recall/04) must tell Claude to write `scope`, `trigger` and `expires` as `[table]` headers, and `rejected` as `[[rejected]]`, never as inline tables.
- **Headless runs need the Skill tool allowed.** With `claude -p --allowedTools "Bash(mem:*)"` only, Claude reported "the mem skill failed to launch" and called `mem` without the skill's guidance (it added an unknown `name` field). With `--allowedTools Skill "Bash(mem:*)" …` it loaded the skill and wrote a clean entry. Scenario tests must allow `Skill`. In interactive sessions the person is asked to allow it as usual.

## Found while building failures/01 (2026-12-04, Claude Code 2.1.332)

- **Tool hook payloads carry `prompt_id`**, the same for every hook in one turn (seen on PostToolUseFailure and PostToolUse). We use it to tell which successful commands came after a failure in the same turn. Recorded payloads: `tests/payloads/`.
- **PreCompact and JSON on stdout: undocumented.** The hooks page says exit-0 stdout becomes instructions for the compaction summary, and that PreCompact's `systemMessage` and `continue` are discarded, but not whether a JSON object is parsed or used as text. So for PreCompact our wrapper prints plain text, or nothing at all.
