# Architecture

How the plugin is built. The *what* and *why* are in [design-notes.md](design-notes.md); the Claude Code behaviour this relies on is in [claude-code-facts.md](claude-code-facts.md). Draft, 2026-12-04.

## Principles

1. **Claude compiles, scripts execute.** All understanding happens in the session's own Claude, once, when a rule is written. At run time the scripts only match paths, text, commands and exit codes. There are no model calls and no network.
2. **Hooks never write the repo.** Hooks read `.memory/` and write only local state (stats, candidates, the error log). Every change to `.memory/` or `CLAUDE.md` goes through `mem`, which Claude calls after the person has accepted the proposal in the chat. Even an expired entry is only *reported* by a hook; removing it is a proposal like any other.
3. **One gate for writes.** Every persistent write, whether repo or local state, goes through one module that scans for secrets, validates, locks and renames atomically.
4. **Pure core, thin adapters.** The core takes data and returns data. It does no I/O, reads no clock and runs no git, so unit tests need no fixtures. Adapters (hook, CLI, store, git, state) do the I/O.
5. **Fail open, loudly.** See *Failure handling* below.

## Layout

```
solution/
  .claude-plugin/plugin.json
  hooks/hooks.json            one entry per event, all calling bin/mem
  bin/mem                     #!/usr/bin/env python3: puts lib/ and vendor/ on sys.path, calls nsit.cli.main
  skills/
    mem/SKILL.md              /mem [status|doctor|history|trust|forget|init] and plain-language "remember / forget"
    principles/SKILL.md       read-only shortcut (disable-model-invocation)
    gotchas/SKILL.md          read-only shortcut
    mem-haiku/SKILL.md        read-only shortcut
  lib/nsit/
    core/                     pure, no I/O
      model.py                Entry, Kind, Scope, Trigger, Expiry, Rejected (frozen dataclasses)
      validate.py             schema and per-kind rules; UTC-only timestamps
      tomlread.py             tomllib (3.11+) or vendored tomli
      tomlwrite.py            our canonical writer (see Store)
      secrets.py              the secret scanner
      history.py              what mem replace keeps: rejected positions and flips
      match.py                path_glob, content_regex, command_regex
      expiry.py               predicates over facts supplied by the caller (git, files, now_utc)
      select.py               what to show: session-start digest, per-call matches, budgets
      similar.py              duplicate detection (same scope plus word overlap)
      settings.py             built-in defaults merged with .memory/settings.toml
      texts.py                every sentence shown to Claude or the user, in one reviewable place
    io/
      store.py                read and write .memory/*.toml: lock, block-level edit, atomic rename
      state.py                local state folder: trust, stats, candidates, session flags, error log
      git.py                  the only place that runs git; every call has a timeout
      clock.py                now_utc(), the only clock
    hooks/                    one module per event: parse stdin, call core, print one JSON object
    cli.py                    the mem subcommands
    doctor_command.py         mem doctor: looks over the whole memory, proposes fixes, changes nothing
  vendor/
    requirements.txt          exact version + sha256 of every vendored library (only tomli)
    tomli/                    public, readable, with its licence; filled by scripts/vendor.sh, never by hand
```

At the repo root, outside the plugin: `scripts/vendor.sh` (development only, not shipped).

`.memory/` in the user's repo holds `principles.toml`, `decisions.toml`, `conventions.toml`, `gotchas.toml`, `tooling.toml`, `constraints.toml`, `settings.toml` and `checks/`.

Local state lives in `${XDG_STATE_HOME:-~/.local/state}/never-say-it-twice/<repo-id>/`. `<repo-id>` is a short sha256 of the real path of `git rev-parse --git-common-dir`, so all worktrees of one repo share it.

## Components

### Core (pure)
- **model and validate:** the schema from the design notes. `validate` returns a list of problems and never raises on bad user data. Rejection is a value, not an exception.
- **tomlread:** parses. Unknown fields are kept so they survive a rewrite.
- **tomlwrite:** emits one `[[entry]]` block in canonical form: a fixed key order, one key per line, inline tables for `scope`/`trigger`/`expires`, arrays of inline tables for `rejected`, and timestamps as `YYYY-MM-DDTHH:MM:SSZ`. Rendering a parsed block gives back the same bytes.
- **secrets:** two tiers. Hard: built-in patterns, extra patterns from settings, and a random-string rule that skips SHAs, UUIDs and identifiers. Soft: secret words (not as part of a path or file name) and secret-looking `NAME=value`, sent to Claude for review. It returns *which field*, *what kind* and the tier, never the matched value.
- **history:** what `mem replace` stores. When the text changes, the old text joins `rejected` (once per position, the newest reason winning) and `flips` goes up; a position that becomes the rule again leaves the list. The store applies it to the entry it reads under the lock.
- **match:** globs over repo-relative POSIX paths and regexes with a size cap on the text searched. It knows no programming language.
- **expiry:** decides `date_after`, `branch_merged`, `anchor_gone` and `file_contains` from facts the adapter gathered. This keeps it pure and testable with faked git.
- **select:** builds the session-start digest within the token budget (principles in full, one index line per task-scoped entry, notices) and picks the entries for a tool call. It skips entries already shown in this session.
- **similar:** finds near-duplicates on every add.
- **texts:** the wording of every nudge, notice and block reason.

### Store (repo files)
- **Block-level edits, not whole-file rewrites.** A file is split at `[[entry]]` header lines into a preamble (comments) and entry blocks. Add appends a block; replace swaps one block's bytes; forget removes one block. Every other byte, including hand formatting and comments, stays as it was. The diff a person reviews is exactly the changed rule.
- **Lock and atomic rename.** An exclusive `fcntl.flock` on `.memory/.lock` (git-ignored by `mem init`) is taken with a timeout. Writing goes to a temp file in the same folder, then fsync, then `os.replace`. The file is re-read *under the lock* before editing, so two sessions can't lose each other's writes.
- After a write, `mem` re-parses the file and validates it. If that fails, the original is put back and the write is refused.

### Local state
- `trust.json`, `stats.json`, `suspicions.json` (the ledger of intermittent failures: core/suspicions.py, written by `mem suspect` and by hooks/same_code.py, counted down by PostToolUse and SessionStart), `failed_runs.json` (failed commands and the code fingerprint they failed on: hooks/same_code.py),  `errors.log`, `checkpoint-<branch>.toml`, and `session-<session_id>.json` (what was shown, which errors were reported, capture flags, failed commands with what ran after them, and at the higher gotcha sweep levels this turn's tool-call count, until the Stop sweep takes them). Session files older than a settings-defined age are deleted at SessionStart.
- The same lock and atomic-rename helper as the store; `errors.log` is append-only under the lock. There is no separate candidate queue: a failure is judged at the Stop of its own turn, or dropped (failures/01-02).

### Hook adapters
`hooks/hooks.json` uses the exec form, so no shell and no quoting:
`{"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/bin/mem", "args": ["hook", "pre-tool-use"], "timeout": <s>}`.

Every hook module goes through the same wrapper:
1. Read stdin and start the internal deadline (`signal.setitimer`, shorter than the configured timeout). It covers finding the repo too: the event's default deadline runs until the project's settings are read, and the project's own deadline, counted from the start, then covers the handler.
2. Find the repo root from `cwd`. If there's no `.memory/` (and not SessionStart), exit 0 at once. A repo that doesn't use the plugin pays only Python start-up.
3. Call the core and print **exactly one** JSON object. Anything else written to `sys.stdout` during the run is captured, so stray output can't corrupt it.
4. Any exception or the deadline: see *Failure handling*.

| Event | Matcher | Reads | Does | Output |
|---|---|---|---|---|
| SessionStart | `startup\|resume\|clear\|compact` | store, state, git | Validates; finds expired and stale entries, untrusted checks, errors logged since last time; loads this branch's checkpoint; clears old session files | `additionalContext`: the digest (principles, index, notices). `systemMessage` only when something needs the person (errors, secret found in `.memory/`). |
| UserPromptSubmit | none | settings | Cheap keyword filter for "never / always / from now on / because …"; sets a capture flag for this turn | `additionalContext` nudge to consider a durable rule, only on a hit |
| PreToolUse | `Read\|Edit\|Write\|MultiEdit\|NotebookEdit\|Bash` | store, stats | Extracts the path(s) or command; matches path, content (Edit/Write: the file's text plus the new text) and command triggers (against the whole command and each command of a chain) | `deny` + reason for a `block` rule (and a `systemMessage`); else `additionalContext` with matched entries not yet shown this session; a matching command rule Claude was already told counts as broken, and every N breaks adds a block offer |
| PostToolUse | `Edit\|Write\|MultiEdit\|Bash` | store, trust | Edits: runs **trusted** checks (`python3 .memory/checks/<id>.py <file>`, timeout from settings; hook timeout 30 s) for matching `check` rules; a failure counts as broken. Bash success: noted after this turn's failures (same `prompt_id`), for Claude to judge at Stop. A "success" that echoed its own non-zero exit code (`; echo $?`, `${PIPESTATUS[0]}`) is recorded as a failure instead (docs/rnd/masked-exit-codes.md). | `decision: "block"` + check output (filtered) when a check fails; `systemMessage` for an untrusted check, with a link |
| PostToolUseFailure | `Bash` | settings | Records the command and the filtered, truncated end of `error` for the Stop sweep (breaks are counted in PreToolUse, see enforce) | nothing |
| Stop | none | state | If this turn has a capture flag or a failure with commands that worked after it, and `stop_hook_active` is false, blocks once with both in one reason; failures nothing fixed are dropped. At the `long_turns` and `all_turns` gotcha sweep levels, a turn with no such failure and enough Bash/Edit/Write calls (counted by PostToolUse and PostToolUseFailure, only at those levels) gets one narrow question instead: a lasting cause confirmed this turn, with evidence | `decision: "block"` + what to judge and propose |
| PreCompact | none | state | Lists waiting failures | plain-text stdout (not JSON): compaction instructions to keep what was learned; nothing when none wait |

There's **no SessionEnd hook**: it can't reach anyone and has 1.5 s.

### CLI (`mem`)
Called by Claude (bare `mem`, on PATH through `bin/`), by the skills and by the hooks.
- Read-only: `status` (default), `doctor`, `show <id>`, `list [--kind] [--scope]`, `history <id>` (wraps `git log -L` over the entry's block), `match --path/--command` (what would fire, for debugging and tests).
- Writes, only after the person accepts in the chat: `add`, `replace <id>`, `forget <id>`, `trust <check>`, `init`, `checkpoint`.
- Writes take the entry as **TOML on stdin** (a heredoc). That avoids shell quoting and is the same format as the file. Provenance (`recorded_by`, `when_utc`) is filled in by `mem` from `git config user.name` and the clock, never by Claude. `said_by` comes from Claude, who knows who spoke.
- Write pipeline: parse → secret gate (hard: refuse; soft: refuse until `--secret-reviewed "<why>"` is given after Claude has reviewed the field) → validate → similar check (refuse with "similar to `X`" unless `--different-because "…"` is given) → budget check → lock → block edit → atomic rename → re-validate → print the changed block and file path.
- Exit codes: 0 ok, 1 refused (with a reason Claude relays), 2 usage error, 3 internal error.

### Prompt layer
- **Skills:** `mem` tells Claude *when* to propose an entry, how to phrase it (topic id, ≤200-char text, why, scope), to show it to the person and wait for a yes, then call `mem add`. It covers "remember that…" and "forget…". The shortcuts run `mem list` and format the output.
- **The managed CLAUDE.md block:** written only by `mem init`, between marker comments. It's a short pointer ("this project keeps rules in `.memory/`; they're loaded automatically; use `/mem`"). Text outside the markers is never touched.
- **Hook texts** in `core/texts.py`.

## Data flow examples

**A decision in passing.** The person says "use UTC everywhere, because the servers are in three zones". UserPromptSubmit sees "because" and nudges. Claude proposes a `decision` entry in the chat and the person says yes. Claude runs `mem add` with the entry on stdin, and `mem` stamps `recorded_by` and `when_utc`, gates it, appends it to `decisions.toml` and prints the block. In the next session, SessionStart shows it in the index (or in full, if it's a principle).

**A rule in its place.** `conventions.toml` has `scope.paths = ["migrations/**"]`. Claude reads `migrations/0042.sql`; PreToolUse matches and adds the entry as context once this session. Edits under `src/` don't see it.

**A failure learned.** `pytest` fails with "No module named app"; PostToolUseFailure records it. Claude then runs `python -m pytest`, which succeeds, and PostToolUse notes it after the failure. At Stop, Claude sees both, judges that the second fixed the first, and is asked to propose a `tooling` entry with `command_regex = "^pytest\\b"`. Next session, PreToolUse on `pytest …` brings it back. After N breaks, Claude offers to make it `block`.

**A rule ends.** A constraint has `expires = { branch_merged = "redesign" }`. At SessionStart `io/expiry_facts.py` finds `redesign` merged into the main line. The entry is left out for the session (its key goes in the session file, so PreToolUse skips it too), and the digest says "expired: … propose removing it". Claude proposes, the person accepts, and `mem forget` removes the block.

## Failure handling

The wrapper's `except BaseException` is the **only** broad except in the code, and it's commented as such. In it:
1. Append one line to `errors.log`: time, event, exception type, a short message, no payload. The message is passed through the secret scanner before writing.
2. If this kind of error hasn't been reported in this session, print `{"systemMessage": "never-say-it-twice: <event> hook failed (<kind>); memory was skipped for this call. See /mem doctor."}`. Otherwise print `{}`.
3. Exit 0. Nothing is blocked by a broken hook.

The internal deadline raises inside the wrapper, so a slow hook is handled the same way, *before* Claude Code's own timeout cancels it silently.

| What breaks | How it's noticed | What the user sees | Code path |
|---|---|---|---|
| `python3` missing or too old | the hook process exits 127 / with an import error | Claude Code's "hook failed" notice with stderr; `bin/mem` checks the version first and prints a one-line reason | none can run; README states the requirement (Python ≥ 3.8) |
| A hook raises | wrapper | one `systemMessage` per error kind per session; the log line | fail open |
| A hook is slow (big repo, slow git, huge file) | internal deadline | same as above, naming the deadline | fail open; limits in settings |
| A `.memory/*.toml` file doesn't parse (bad merge, hand edit) | tomlread at SessionStart / any read | Claude and the person are told which file, and that none of its rules are used; the other kinds still load | that kind is skipped whole; `doctor` names the merge and how to put back each side |
| An entry fails validation | validate | listed in the digest and in `doctor` | the entry is skipped, others load |
| Duplicate ids (a hand edit or a resolved conflict kept both) | validate | listed in the digest and in `doctor` | the copies are reported; `mem forget <id>` removes every copy, then `mem add` the agreed one |
| One id in two kinds (a merge of two branches) | `doctor` (`mem add` refuses to make one) | `doctor` names the id and both kinds | both rules work: session state and stats name an entry `kind:id` |
| A secret is found in `.memory/` | SessionStart scan, `doctor` | `systemMessage`: file, entry id, kind of secret, never the value | the entry is not loaded |
| A write would store a secret | the write gate, hard tier | `mem` exits 1; Claude says which field and what kind and offers to rephrase | nothing is written |
| A field mentions a secret word | the write gate, soft tier | `mem` exits 1; Claude reviews the field's meaning: a secret is handled as above, anything else is written with `--secret-reviewed` | nothing is written until the review |
| Two writers at once | flock | nothing; the second waits | lock timeout → exit 1 "busy, try again" |
| A crash mid-write | temp file + `os.replace` | nothing; the old file is intact | a leftover temp file is cleaned up by the next write |
| A check script is new or changed | hash ≠ trust list | `systemMessage` with the path and `mem trust <check>` | the check is skipped, the rule still reminds |
| A check hangs | subprocess timeout from settings | the check is reported as timed out, not failed | the rule still reminds |
| git is missing, or not a repo | `git.py` | the digest notes that git-based expiry is off | `branch_merged`/`history` are unavailable; everything else works |
| The suspicions ledger or `failed_runs.json` is damaged | io/suspicions.py, io/failed_runs.py | `systemMessage` at each SessionStart, and the first time in a session a hook finds it | the file is never rewritten; flake tracking skips it until it is fixed or deleted |
| Local state is unwritable | state.py | one `systemMessage` | stats and candidates are lost for the session; matching still works |
| Errors in PreCompact | wrapper | nothing then (it can't show a message); reported at the next SessionStart | log only |
| A Stop-hook loop | `stop_hook_active` | nothing | blocks at most once per turn |
| A trigger matches no file in the repo | `doctor`, SessionStart | "stale: … matches nothing" | flagged, not removed |

## Hook latency

- Python start-up is the main cost (~20–40 ms). Imports are kept light: no third-party packages beyond the vendored `tomli`, and the core is imported lazily per event.
- No git calls on PreToolUse/PostToolUse; the git facts SessionStart needs are gathered once.
- Content matching reads at most a settings-defined number of bytes per file.
- A parse cache in the state folder (keyed by each `.memory/*.toml` file's mtime and size) is the first optimisation *if* measurements need it. It's not built up front.
- Hook-contract tests assert a time budget per event.

## Settings (defaults built in, overridden by `.memory/settings.toml`)

Budgets per kind, and the share of a budget after which every add says how full the kind is; the session-start token budget; per-event internal deadlines; check timeout; max bytes scanned per file; candidate output lines kept; failures before offering `block`; the staleness threshold; capture keywords; extra secret patterns (adding only); the session-file retention age; the lock timeout; the git timeout; when an entry counts as similar (shared words, overlap percent).

## Dependencies and releases (agreed 2026-12-04)

**Third-party code is kept to one library.** The only one is `tomli`, used only on Python < 3.11. On 3.11+ the standard library's `tomllib` is used, and it gets fixes with OS updates. The TOML writer is ours. Adding another library needs a reason in the design notes.

**Vendoring is reproducible.**
- `solution/vendor/requirements.txt` pins each library: `name==version --hash=sha256:…`.
- `scripts/vendor.sh` empties the vendored folders and runs `pip install --no-deps --require-hashes --target solution/vendor -r solution/vendor/requirements.txt`, then removes what isn't source (`*.dist-info` except the licence, `__pycache__`). A tampered or different download fails the hash check.
- Upgrading means editing the version and hash in one file, running the script and committing. `vendor/` is never edited by hand.

**Security advisories are checked two ways.**
- `pip-audit -r solution/vendor/requirements.txt` runs at development time, before every merge to `main` (it's in the rules checklist). It queries the public advisory databases from the developer's machine. The plugin itself still makes no network calls.
- GitHub Dependabot alerts read the same `requirements.txt` and send an email when an advisory appears. They're switched on in the repo settings (Settings → Code security → Dependabot alerts). No update PRs.

**Releases reach users through the version string.**
- Claude Code keeps an installed copy until `version` in `solution/.claude-plugin/plugin.json` changes. Every merge to `main` that changes `solution/` raises it, using semver: patch for fixes, minor for features. The marketplace entry doesn't repeat the version.
- Users update with `claude plugin update never-say-it-twice@never-say-it-twice`, or by turning on auto-update for the marketplace (it's off by default for third-party marketplaces). The README says so.
- During development nothing is copied: `./try-plugin` loads `solution/` in place with `--plugin-dir`; restart the session after changes.

**Alternative not taken:** requiring Python 3.11+ would remove `tomli` altogether. It was rejected because macOS's bundled `python3` is 3.9 and Ubuntu 22.04 ships 3.10. It's easy to revisit.

## Decided points (2026-12-04)

- **Checkpoint:** Claude writes it with `mem checkpoint` (TOML on stdin, local state, never the repo), when the Stop sweep runs and the branch has unfinished work. SessionStart loads the current branch's checkpoint, and it's dropped once picked up or once the branch is merged.
- **What "broken" means for `times_broken`:** either a check for that entry fails, or a command matches the entry's `command_regex` *after* the entry was already shown in this session. The second means Claude saw the rule and ran the command anyway. When `times_broken` reaches the settings threshold, Claude offers to raise the entry to `strength = "block"`; the person decides.
- **No `merge=union` (dropped 2026-12-05, tidy/02):** the plan was `merge=union` on the kind files, so two branches appending would merge cleanly. Tried for real, union joins the two sides line by line, and rules share lines (`said_by`, `recorded_by`, `scope`, …), so git aligns on them and interleaves the entries into invalid TOML, even when both branches only add rules. The whole kind file then stops loading. So rule files merge like any file: two branches touching one file give a normal, loud conflict for the person to resolve. `mem init` removes the old union block from `.gitattributes`; `doctor` flags it. If a broken file is committed anyway (conflict markers, or union in an older repo), SessionStart names the file and says none of its rules are used, and `doctor` names the merge, gives a `git diff` for each side, and proposes putting back one side's clean file (`git show <side>:<file>`) and redoing the other side's agreed changes with `mem`. Broken data is reported whole, never half-recovered.

## Still open

- **Rule collisions between people** (see the design notes).
