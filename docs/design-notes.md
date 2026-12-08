# Design notes

Decisions and open questions from brainstorming. Not a plan.

## Decided (2026-12-04)

- **Audience:** a working developer, me first. Build something I'll actually use, not something tuned to the scoring.
- **Language:** Python for the plugin's scripts. No Node.
- **Writing entries:** Claude proposes an entry during normal work and the developer confirms it in the session. No batch review of memory diffs at push time.
- **Shared use:** memory lives in the repo and is shared by a team. Every entry records who said it.
- **CLAUDE.md:** a pointer to the memory, not a place to store it. The plugin owns a small managed block there and never touches text a person wrote. The context itself is loaded by hooks.
- **Provenance:** `said_by` (who stated the rule) and `recorded_by` (who accepted it in their session), both from `git config user.name`, never an email address.
- **Git is required for now (decided 2026-12-04):** `mem` refuses outside a git repo or without `user.name`. Support for projects without git is planned after the plugin is releasable ([plan.md](plan.md), part 9).
- **Format:** TOML. Vendor `tomli` (read, only on Python < 3.11); writing uses the plugin's own canonical writer (`core/tomlwrite.py`), so it runs on Python 3.8+ with nothing to install.
- **Layout:** one file per kind in `.memory/` (`principles.toml`, `gotchas.toml`, …), each a list of `[[entry]]` blocks. Chosen because a human reviews 1–2 changed files instead of many new ones, and adding a kind means adding a file. Known costs: two branches appending to the same file conflict at the end (decided 2026-12-04: `merge=union` on the kind files; dropped 2026-12-05 after a real merge showed union interleaves entries into invalid TOML. They now give a normal conflict; see [architecture.md](architecture.md)), and one rule's history needs `git log -L` or a `history <id>` command.
- **Writing order:** new entries always go at the end of their file.
- **Ids:** stable, never line numbers; superseding, anchors and history all refer to them. A `history <id>` command wraps `git log -L`.
- **Expired entries:** removed from the file, no archive; git keeps the history.
- **Replacing a rule (accepted 2026-12-04):** an id names a *topic* (`style-brace-placement`), not a statement. Replacing a rule edits the entry in place under the same id. The entry keeps a short `rejected` list: positions that are currently *not* the rule, each with when and why. It isn't a chain: an alternative appears at most once (newest reason wins), and a position that becomes the rule again leaves the list. Its length is bounded by the number of distinct alternatives, not the number of flips. A `flips` counter records how often the topic changed; a high count means the topic is contested (see rule collisions below). **Merges are not flips** (2026-12-05, Java trial): `mem replace --merged-from <id>` writes a rule that now covers another one. The old text isn't rejected and `flips` stays, the absorbed rule's `rejected` and `flips` carry over, and the absorbed rule is removed (git keeps it; `mem` gives the `git log -S` command that finds it). When the absorbed rule was said by someone else, `mem` names both in `said_by` (2026-12-05, Python loop run 4, [trials/python-loop-4.md](trials/python-loop-4.md)). **Widening isn't a flip either** (2026-12-05, Python loop trial 1): `mem replace --widened` is for a new text that still says all the old one did (a second cause, another command), so nothing is rejected and `flips` stays. It also covers a detail that was wrong from the start, such as an example (Java loop run 2), and keeps the stored `source` (2026-12-05, Node loop run 3, [trials/node-loop-3.md](trials/node-loop-3.md)). A part that was right when agreed and no longer holds is a change of mind: a plain replace, so the dropped part is kept under `rejected`. **A rename keeps the history** (2026-12-05, Python loop run 7, [trials/python-loop-7.md](trials/python-loop-7.md)): an id still names a topic and normally stays, but when the person asks for a new one, `mem replace --renamed-from <old-id>` replaces the rule in place under the new id with the usual history (a changed text is rejected and counts a flip; `--widened` works as usual). The new id must be unused in every kind. **Two questions, two sets of flags** (2026-12-06, [consolidation-review.md](consolidation-review.md), section 1): which rules become this one (no flag, `--merged-from`, `--renamed-from`, the last two combinable) and whether the position stands (`--widened`; a merge always stands). One function, `history.carried`, applies both. Whenever the position stands, the stored `source` is kept, for a merge too.
- **Not Node:** it doesn't help. Node has no YAML or TOML parser built in either, and Claude Code's native installer doesn't guarantee Node is installed.

## Trigger model (draft)

Two stages: a **hard** trigger (deterministic, scripts in hooks, no model) and a **soft** one (meaning, done by the session's own Claude).

- **Hard: what is touched.** File paths in tool calls (Read/Edit/Write) are the main signal, more reliable than names in the prompt, because "that function" names no file but Claude still opens it. Also Bash commands, error text from failed commands, and expiry conditions (anchor gone, branch merged, date passed). Brings back scoped entries; blocks on a `block` rule match.
- **Soft, retrieval:** task-scoped entries ("when writing migrations") can't be matched by a path. Claude sees a compact index (one line per entry) and pulls the full entry when the task fits.
- **Soft, capture:** a cheap keyword filter on the prompt ("never", "always", "from now on", "because", …) nudges Claude to check for a durable rule. A wrap-up sweep at **Stop** catches decisions that used no keyword (agreed 2026-12-04, after the docs check). The Stop hook blocks once with a short "check for rules worth keeping" reason, only when the turn had a capture signal, and `stop_hook_active` guards against loops. Neither SessionEnd nor PreCompact can do it: SessionEnd can't reach Claude or the user and has 1.5 s in all, and PreCompact only steers the summary. PreCompact may still tell the summary to keep pending candidates. See [claude-code-facts.md](claude-code-facts.md).

### Fuzzy scopes (draft)

Some rules hang on *what the code is*, not where it lives (e.g. "every class extending a built-in Godot class defines `_EnterTree` and `_ExitTree`", with C# partials spread over several folders). So there are three kinds of scope:

- **path:** globs.
- **content:** a regex over the edited file's text, checked in PreToolUse on Edit/Write. Cheap, but it misses partial parts that don't name the base class.
- **task:** meaning, matched by Claude from the index.

For rules like this, a reminder is the weak tool and a **check** is the strong one. An entry can point to a small project-owned check script (`.memory/checks/<id>.py`, plain Python, written by Claude when the rule is formed and accepted by the person). It runs after edits to matching files or at Stop, and its failure is sent back to Claude. Checks can group C# partials by class name across the repo. Escalation: remind, then check, then block.

### Language-agnostic core (decided 2026-12-04)

The plugin core knows no language. It only knows **paths, text, commands and exit codes**. Knowledge of a language lives in Claude, and it's used **once, when a rule is written**: Claude compiles the rule's meaning into the cheapest deterministic trigger the language allows (glob, then content regex, then check command), and the person accepts it with the entry. At run time the scripts only match text. "Claude compiles, scripts execute."

- Checks are **any command** that exits 0 or non-zero: an existing ecosystem tool where one exists (tflint, checkov, Roslyn analyzers, linters), otherwise a small script in `.memory/checks/`.
- If no deterministic trigger fits, the rule stays task-scoped (soft), and the entry says so.
- **Bespoke scripts are the exception, not the default.** Ephemeral rules never get one: they use a fixed set of built-in, declarative predicates (`path_glob`, `content_regex`, `command_regex`, `anchor_gone`, `branch_merged`, `date_after`, …) for both triggers and expiry. A script is written only for a **durable** rule that is **structural** (about the shape of the code), keeps being **broken** or was stated as "always/never", and has **no existing tool** to cover it. A script is code to maintain, so its rule must be worth it. When a rule goes, its check goes too (`doctor` flags orphaned checks).
- Staleness, language-agnostic: an anchor or path glob that matches **zero files** in the repo means the rule's place has gone, so flag it as stale. A content pattern matching zero files is not stale (changed 2026-12-05, Python loop trial 1): a content pattern often names the very text a rule forbids (`float(`), so matching nothing is the rule working, and any pattern can match again tomorrow.
- **Expiry, as built (expiry/01-02, 2026-12-04):** facts are gathered once at SessionStart; an expired entry is left out of everything for the session and reported to Claude as "propose removal" (removal is still the person's yes and `mem forget`). Unknown is never expired: a rule only ends on evidence. `branch_merged` means the branch tip reached the main line through a merge commit, not on its first-parent line, so a freshly created branch isn't "merged"; fast-forward and squash merges aren't seen (the rule stays). An anchor is literal text in the code, never a symbol path; `mem add`/`replace` warn when one isn't found. Stale (an anchor or path glob matching no tracked file) is flagged, not removed. Content patterns are never stale (see above); `stale.max_files_scanned` is retired, and skipped quietly in older settings files.

### Guardrail: check scripts are never silent (decided 2026-12-04)

- If a rule needs a script to work, the proposal **says so plainly** before anything is written ("this rule needs a check script to be enforced"), and after writing it gives a **link to the script file**.
- The same applies when an existing check script is changed or deleted.
- **Local trust list (decided 2026-12-04):** hooks run a check only if its current content hash was approved on this machine. The trust list is local and kept out of git, like `direnv allow`. A new or changed script is skipped, with a one-line notice and a link so you can review and approve it. A cloned repo or a teammate's commit can't make your hooks run new code without you seeing it first.

## Gap resolutions (agreed 2026-12-04)

### 1. Secrets
- **Store where a secret lives, never its value:** "`STRIPE_KEY` is read from `.env`" is fine; the key itself never is.
- **One gate for all writes:** every write to anything that persists (entries, `source` quotes, `rejected` notes, failure records, checkpoints) goes through `mem`, which scans for secrets in **two tiers** (agreed 2026-12-04, after a password written in prose, `It is "adam111"`, got past every pattern):
  - **Hard:** known key formats (`sk-…`, `ghp_…`, `AKIA…`, private-key blocks, URLs with credentials, bearer tokens) and long random-looking strings. These are near-certain, so a match **refuses the write**, with no way round it.
  - **Soft:** a trigger, not a verdict: secret words (password, pwd, passphrase, PIN, token, secret, credential, API key, …) and `NAME=value` where the name looks secret. A word that is part of a path or file name (`gen-tokens.js`, `~/.aws/credentials`) is not one: it says where something is (Node trial, 2026-12-05). Whether the text really holds a secret is a question of meaning, which no regex can settle. So `mem` stops, naming the field and the word but never the text, and **the session's own Claude reviews that field**. If it holds a secret, Claude treats it like a hard match (below). If not, Claude re-runs the write with `--secret-reviewed "<why this is not a secret>"`. That flag answers soft findings only; it never lets a hard one through.
  - Before both tiers, the `mem` skill tells Claude never to propose storing a secret at all.
  - Where no Claude can review (hooks writing to local state, such as captured failure output), a soft finding counts as hard: the text is dropped. When `doctor` and SessionStart scan files already in `.memory/`, only the hard tier warns; soft words there were reviewed when written, or written by a person.

  On a refusal: Nothing is recorded, and nothing is redacted: a garbled rule is a trap that spoils the whole store. Claude then says so in the chat: which entry, which field, what kind of secret it looked like. It **never repeats the value**. It offers to rephrase without it. **No override flag for hard matches**, because any bypass is a path to a stored secret. To cut false positives, the entropy rule skips known harmless shapes (git SHAs, UUIDs).
- **Captured failure output is filtered and truncated** before it's queued (last ~20 lines, scanned again).
- **Safety net:** `doctor` and the SessionStart hook scan `.memory/` and warn. The secret scanner gets its own tests with sample secrets.

### 2. Kinds (the file name is the kind)
| Kind | File | Rule the validator enforces |
|---|---|---|
| principle | `principles.toml` | no scope (always loaded); budget 10 |
| decision | `decisions.toml` | `why` required; `rejected` encouraged |
| convention | `conventions.toml` | must have a scope |
| gotcha | `gotchas.toml` | must have a scope or a trigger |
| tooling | `tooling.toml` | usually a `command_regex` trigger |
| constraint | `constraints.toml` | **must** have `expires` |

- **Checkpoint is not a kind.** It's personal session state, kept locally (see 5), one per branch, and dropped once the next session has picked it up or the branch is merged.
- **`polarity` dropped:** the text says "don't" well enough, and `strength = "block"` already means "don't".

### 3. Schema
Required: `id` (topic slug), `text` (≤ 200 chars), `why` (≤ 300), `said_by`, `recorded_by`, `when_utc` (TOML datetime ending in `Z`), `source` (short quote, or `commit <sha>`, or `failure`).
Optional: `scope = { paths = [...], content = "regex", task = "...", committed_only = true }` (`committed_only`: the paths cover only files already in HEAD, added 2026-12-05 after the Python trial), `anchors = [...]`, `trigger = { path_glob | content_regex | command_regex }`, `strength = "note" | "remind" | "check" | "block"` (default `remind`), `check = "<command>"`, `expires = { date_after | branch_merged | anchor_gone | file_contains }`, `rejected = [{ text, when_utc, why, by }]`, `flips`.

### Timestamps (agreed)
Every stored timestamp, in git or local, is UTC and says so in its name: `*_utc`, with a trailing `Z` (e.g. `when_utc = 2026-12-04T12:13:37Z`). Field names are snake_case, following TOML convention. The validator rejects naive or non-UTC times.

### 4. Keeping it lean
- **No magic numbers in code.** All limits live in `.memory/settings.toml` (in git, shared by the team). It is configuration, not a kind of memory. The plugin ships defaults; the file only overrides them, and `/mem init` writes it with every default listed and commented. Covers: per-kind budgets, the session-start token limit, the number of breaks before offering a block, the staleness threshold for rules never shown, the soft-capture keywords, and **extra** secret patterns (it can add patterns, never remove built-in ones).
- **Budgets (defaults):** principles ≤ 10; other kinds ≤ 40 each (soft). When a kind is full, a new entry has to merge with or retire an existing one.
- **Duplicate check on every add:** `mem add` finds similar entries (same scope plus word overlap) and answers "similar to `X`". Claude must then supersede it or say why the new one is different.
- **What SessionStart loads:** principles in full, plus one index line (id + ~60 chars) per task-scoped entry, per entry tied to no place, and per **command rule** (a `command_regex` trigger), within about 1,500 tokens. Command rules are indexed (agreed 2026-12-04) because PreToolUse context arrives with a command already on its way: to avoid a known-bad command, Claude must know the rule before choosing one. Path- and content-scoped entries never load at start; hooks bring them in when they match. The digest does end with how many of them there are, and says to answer questions about the rules with `mem list` (added 2026-12-05, [trials/java-loop-2.md](trials/java-loop-2.md), Bug 2).

### 5. Local state, outside the repo
Stored in `$XDG_STATE_HOME/<plugin>/<repo-id>/` (default `~/.local/state/…`), **not** in a git-ignored folder inside the repo. A repo could force-commit a pre-filled trust list, so the trust list must live where no clone can reach it.
Not `${CLAUDE_PLUGIN_DATA}` (confirmed 2026-12-04): Claude Code doesn't put that variable in the environment of the Bash commands Claude runs, so `mem` couldn't find its state there without being told. XDG works the same from hooks and from Claude, on Linux and macOS (falling back to `~/.local/state`).
- `trust.json`: check path → approved sha256
- `stats.json`: per id: times shown, last shown, times broken
- failure records, kept in the session file until the Stop sweep of their turn (secret-filtered; no separate `candidates.jsonl`, see section 7)
- `checkpoint-<branch>.toml`

### 6. Commands
`/mem` is the **only** slash command for the user. Everything else is automatic, or plain language ("remember that…", "forget the billing freeze") handled by a skill Claude uses. Subcommands:
- `/mem`: status: counts and budget per kind, stale anchors, expired conditions, waiting candidates, untrusted checks.
- `/mem doctor`: validation, duplicate ids after a merge, orphaned checks, triggers that match nothing, secret scan. Proposes fixes.
- `/mem history <id>`, `/mem trust <check>`, `/mem forget <id>`, `/mem init`.

Shortcuts for the user (agreed 2026-12-04), all read-only:
- `/principles`: lists the current Principles, each with `why`, who said it and `when_utc`.
- `/gotchas`: lists the Gotchas, grouped by scope.
- `/mem-haiku` (they asked for `/memHaiku`; command names are file names, so kebab-case is safer): Claude writes a haiku from the stored rules. Pure fun, no extra model call (it's the session's own Claude), and a tie-breaker extension to show in the video.

Behind it is one CLI, `bin/mem` (Python), which the hooks, the skill and Claude all call. `bin/` is on the Bash tool's PATH while the plugin is enabled, so Claude runs `mem` bare; hooks call `"${CLAUDE_PLUGIN_ROOT}/bin/mem"`.

**All of these are skills** (agreed 2026-12-04), in `skills/<name>/SKILL.md`, not `commands/` files: Claude Code has merged commands into skills. A skill answers to its bare name (`/mem`) unless something else uses it, and always to `/never-say-it-twice:mem`. The read-only shortcuts set `disable-model-invocation: true`. Subcommands are just arguments: `/mem doctor` is `/mem` with `$ARGUMENTS = "doctor"`.

### 7. Learning from failures
- After a failed Bash command, the `PostToolUseFailure` hook records the command (`tool_input.command`) and the filtered end of its `error` text (first line `Exit code N`) as a candidate.
- **Claude judges what fixed it, not a rule (agreed 2026-12-04, replacing "same tool and subcommand" pairing).** The `PostToolUse` hook notes each Bash command that succeeds after the failure in the same turn (the same `prompt_id`), up to a limit from settings. A word rule would miss the fixes that matter: `./build.sh` after `dotnet build`, `python -m pytest` after `pytest`. Which command, if any, was the fix is a question of meaning, so it goes to Claude.
- At Stop, Claude gets each failure with what ran after it, decides what (if anything) fixed it, and turns that into a Gotcha or Tooling proposal, with a `command_regex` trigger on the failing form.
- Records live in the session file, each command and output line through the secret scanner first (any finding drops that text). PreCompact prints plain-text compaction instructions naming the waiting failures; the records themselves aren't touched by compaction.
- The same wrong command broken across sessions raises `stats.times_broken` (a failed check, or the command run again after the rule was already shown that session; agreed 2026-12-04); after N times, Claude offers to make it `block`.
- **As built (enforce/01, 2026-12-04):** a command rule is broken when a matching command runs after Claude was told the rule that session, in the session-start index (command rules are indexed, see failures/02) or in full before an earlier command; counted once per session, since the same mistake coming back across sessions is the signal. Every `enforce.breaks_before_block_offer` breaks, Claude is asked to offer a block; only the person can say yes. A block refuses (`deny`) a matching command, or a file edit matching the rule's paths or writing new text that matches its content pattern (never a Read; old text in the file doesn't count). A refused attempt counts as a break too. Failed checks count from enforce/02. A rule with `strength = "note"` is never broken by running its command (decided 2026-12-05 after the C/CMake trial): its trigger matches the right command with something to know first, like the sanitizer packages a build preset needs, and a block there would refuse that command for good. A trigger that matches only a wrong form (an unquoted glob) gets no `note`: running it should count (Node trial, 2026-12-05).

- **What a gotcha is (agreed 2026-12-05, the person's definition):** a non-obvious quirk of the environment, not of the work in hand, whose cause will still be there next time. Always (a post-compile step that rejects a legitimate `#if DEBUG`) or sometimes (two post-build steps that race). Found by meaning, by Claude, often with no failing command (Godot runs `_ready` child-first); a non-zero exit is one hint among several, not the definition. Not a gotcha: a typo, Claude's own wrong assumption, a one-off blip.
- **Suspicions (agreed 2026-12-05):** an intermittent failure seen too few times to justify stopping to investigate goes into a small local ledger, never the repo. Keyed by meaning (Claude names it, optionally with a `command_regex`), not by command text, so it holds outside .NET and CLI-only work. Scored without dates: +k when Claude judges a failure to be the same suspicion again, −1 per clean matching run (pipelines never count as clean), −1 per session for one without a regex; removed at 0, capped in size. k sets the rarest flake worth catching (k = 5: about 1 in 6). The person is asked nothing until a score crosses the threshold, then at most one question per session; a dismissal resets the score; a setting turns asking off. Why: someone used to things breaking for no clear reason turns the plugin off if asked about every failure. Plan: [plan.md](plan.md), feature 8.

- **Sweep levels (agreed 2026-12-05):** how hard Stop looks for gotchas is a setting, `[gotchas] sweep`: `failures` (the default and the cheapest), `long_turns`, `all_turns`. Someone on a large plan may value accuracy over tokens; the default stays quiet. Even at `all_turns` the question is never "find something" (asked that, a model finds something, and the memory fills with noise). It asks only about a cause Claude **confirmed** this turn: something behaved unlike what it expected, it found out why, and the why is in the environment and will still be there next time. It must name the evidence; a guess or a cause it didn't confirm is a "no", "none" is the expected answer on most turns, and at most one proposal per turn. Levels are counted by tool calls, never by file types, so they hold beyond .NET.
- **False positives are tested like catches (the person's note, 2026-12-05):** scenarios with nothing to keep must end with nothing proposed and no busy work.

- **Commands that hide their exit code (decided 2026-12-05 after R&D):** a command that echoes its own exit code and prints a non-zero one is a failure, whatever the shell said. Chosen over a PreToolUse note (no measured effect) and refusing such commands (saw everything, but about +50% turns and a third of refusals hit ordinary exploration). See [rnd/masked-exit-codes.md](rnd/masked-exit-codes.md).

- **Flakes by fact (decided 2026-12-05 after R&D):** a command that failed and later passed on the same code fingerprint (HEAD, diff, untracked files; since the Node trial also the names of ignored files and folders, with the pass fingerprinted just before it runs) is a ledger sighting with no judgement. Every judgement-based way of catching flakes failed in testing, because one failure is ambiguous; this signal isn't. See [rnd/same-code-flakes.md](rnd/same-code-flakes.md).

### 8. Dev environment
Development moves to a Fedora machine once planning is done. No WSL.

## Failure policy (decided 2026-12-04)

- **Architecture is written down before any code**, as `docs/architecture.md`, with a failure-mode section: for each part, what can go wrong, how it's detected and what the user sees.
- **Fail open, but loudly.** A broken hook never blocks work; only a deliberate `block` rule does. Every failure is **reported to the user**: a short visible message from the hook (what failed, that memory was skipped for this call, "see `/mem doctor`"), shown once per session per kind of error, plus a line in a local error log in the state folder. The message is the hook's `systemMessage`. PreCompact and SessionEnd discard it, so their errors go only to the log, and the next SessionStart reports them (agreed 2026-12-04).
- **Our own deadline fires first.** A timed-out hook is cancelled quietly and its output dropped, so each hook's internal deadline is shorter than its configured `timeout`, and it exits with the visible message itself.
- **Writes are locked.** Matching hooks run in parallel, and PostToolUse fires at the same time for parallel tool calls, so every write takes a lock and uses an atomic rename.
- **No background processes.** No daemons, watchers or async hooks. Every hook runs synchronously, does its work and exits. Each hook has a timeout set in the plugin's hook config and a shorter internal deadline. The README says this.

## Work style (agreed 2026-12-04)

- Development is split into **atomic steps**; each step is one branch, committed and pushed.
- **Branch names:** `<feature>/<NN>-<step>` in kebab-case (e.g. `store/01-model`, `store/02-canonical-writer`). Numbering keeps the order visible. There's no integration branch named after the feature: git can't have both `store` and `store/01-model`.
- Steps are **stacked**: each step branches from the previous step's tip. At the end of a feature, its last step is merged into `main` with `--no-ff`. No pull requests. No rebasing, squashing or force-pushing (a hackathon rule too): mistakes are fixed with a new commit.
- `main` is what gets scored at the deadline, so every feature is merged before then and `./check` passes on `main`.

## Testing (agreed 2026-12-04)

| Layer | What | When |
|---|---|---|
| Static | `mypy --strict`, `ruff` | every step |
| Unit (pytest) | pure core: TOML round-trip is byte-identical; diffs stay minimal; secret corpus (must refuse / must allow); matchers; expiry with faked git; settings defaults and overrides; UTC validation | every step |
| Hook contract | run the hook as a subprocess with recorded JSON payloads; check output and exit code, a time budget, and fail-open (injected exception: exits OK and shows a message) | every step |
| Integration | a real temporary git repo for `branch_merged`, `anchor_gone`, renames, merges that produce duplicate ids | every step |
| Scenarios | headless `claude -p` with the plugin on a small fixture project, one scripted scenario per scored job, assertions on `.memory/` | at the end of each feature (costs tokens) |

## Open: rule collisions between people

Two developers can hold strong, opposite opinions about a Principle ("the Constitution"). The memory has to cope with:

- the same entry edited on two branches (a normal git conflict; if it's committed broken, SessionStart and `doctor` flag the file and `doctor` shows each side),
- two *different* entries that contradict each other (no git conflict, so nothing flags it),
- one person quietly superseding another person's rule.

Not solving this now. Revisit later: maybe contradiction detection when writing an entry, required sign-off for changes to Principles, or showing both sides with their authors instead of picking a winner.
