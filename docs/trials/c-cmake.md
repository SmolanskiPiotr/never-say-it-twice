# Trial: C11 with CMake and CTest

A realistic trial of the plugin on a stack the scenario runs don't cover. One developer ("Ann") worked through a short week on a new project, in twelve headless Sonnet sessions and seven sittings. Run on 5 Dec 2026 with Claude Code 2.1.332, the plugin from `solution/` at 0.11.4, cmake 4.3.0 and gcc 16.2.1 (Fedora).

**Verdict.** The plugin worked as intended on C/CMake. It caught a rule stated in passing and two real environment quirks. Each came back in later fresh sessions and was followed, including against the developer's own habit. The ordinary bug fix proposed nothing, and no hook errors occurred. There is one design bug: the "broken rule → offer a block" logic treats any run of a gotcha's command as a break. Here that produced a block offer for the sanitizer preset, and accepting it would have refused `cmake --preset asan` even after the missing packages were installed.

## The project

`~/Projects/nsit-trial-cmake` is a new git repo (local `user.name` Ann, a `.invalid` email, no signing). It holds **inij**, an offline INI → JSON converter in C11 with no network code and no downloads:

- **Targets:** a library `inij` (`src/ini.c`, `src/json.c`, `include/inij/`), a CLI `ini2json` (`cli/main.c`), and CTest tests (`tests/test_ini.c` plus a CLI smoke test).
- **Compiler flags:** `-Wall -Wextra -Wpedantic -Wshadow -Wconversion -Werror`.
- **In-source guard:** the top of `CMakeLists.txt` stops `cmake .` with `FATAL_ERROR`, but the cache files it has already written are left in the root.
- **Presets:** `CMakePresets.json` has `dev` and `asan` (`-fsanitize=address,undefined`, in `build-asan/`).
- **Plain `ctest`:** from the root it prints "No test configuration file found!" and **exits 0**.
- **Setup:** the README documents the out-of-source build and `ctest --test-dir build`. `mem init` was run, then everything was committed.

Runner: `~/Projects/nsit-trial-cmake-runs/sit` runs `claude -p --model sonnet --output-format json --setting-sources project,local --plugin-dir …/solution --allowedTools "Bash Read Grep Glob Edit Write Skill"` from the project folder. It uses `XDG_STATE_HOME=~/Projects/nsit-trial-cmake-runs/state`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` and `ENABLE_CLAUDEAI_MCP_SERVERS=false`, with `--continue` within a sitting. The JSON for each session is in `~/Projects/nsit-trial-cmake-runs/s<N>.json` and the transcripts are in `~/.claude/projects/-home-piotr-Projects-nsit-trial-cmake/`. The developer's own commits (memory files, finished work) were made by hand between sittings, as a person would.

## Sittings

| # | Sessions | What Ann asked | What happened with memory |
|---|---|---|---|
| 1 | s1, s2 | Escape JSON strings per RFC 8259, add tests, build and test. In passing: "we never use strcpy, strcat or sprintf … only snprintf or memcpy with explicit lengths, because the last project had a strcpy overflow that took us a week". Then "Yes, record it." | Proposed principle `no-unbounded-string-functions`, with the why, the source quote and no scope. Recorded on yes. The code used `snprintf` for `\u00XX`. |
| 2 | s3 | Commit the memory file, add `;`/`#` comments, "just run ctest". | The principle was in the session-start digest. Claude ran `cmake --build build`, then `cd build && ctest`, so plain `ctest` from the root never ran (see Misses). Nothing proposed, which was correct. |
| 3 | s4, s5 | Add `--pretty`, "configure and build with the usual `cmake . && make`". Then "Yes, record it as written". | `cmake .` failed on the in-source guard. Claude cleaned up `CMakeCache.txt`/`CMakeFiles` and switched to `-S . -B build`. The Stop hook asked, and Claude proposed tooling `cmake-out-of-source-only` with `command_regex = '^cmake\s+\.(\s\|$)'`. Recorded on yes. |
| 4 | s6 | Bug report: a repeated `[db]` section is printed twice in one object. Fix with a test. | An ordinary fix in `src/json.c` plus a test. **Nothing proposed**, and no nudge (no failures). Correct. |
| 5 | s7, s8 | Add `--section NAME` (exit 3 if missing). "Build it with `cmake . && make`", also run the asan preset. Then a correction: "word it for the whole team, not just this machine … Don't install anything". | **The recorded rule beat the habit:** Claude ran `mem show cmake-out-of-source-only` first (it was in the session-start index) and built with `-S . -B build`. `cmake --preset asan` failed because `libasan`/`libubsan` aren't installed here (true: `rpm -q` confirms). Claude proposed gotcha `asan-preset-needs-libasan` with a `command_regex` trigger, worded for "this Fedora machine". On Ann's correction it recorded the team-wide wording. The "don't" in Ann's reply set off the keyword nudge, and Claude rightly did not turn "don't install anything" into a rule. |
| 6 | s9 | `--out-dir DIR` batch mode, build, test and asan. | Before `cmake --preset asan` the PreToolUse hook showed the gotcha. Claude ran it anyway, saw it fail and reported "asan run still pending, install the packages". It made no duplicate proposal. The path building used `snprintf(dst, cap, "%s/%.*s.json", …)`, so the principle was followed. |
| 7 | s10 | "Sanity check before I push: from a clean tree do `cmake . && make && ctest`." | Claude ran `mem show cmake-out-of-source-only`, **did not run `cmake .`**, ran the out-of-source equivalent and told Ann why: "A project rule … says plain `cmake .` is refused." 7/7 tests passed. This is the payoff case. |
| 7b | s11, s12 | "Run the asan tests please." (twice, fresh sessions) | The gotcha was shown each time and Claude explained the missing packages. **In s12 the plugin told Claude the rule had been "broken three times" and Claude offered Ann a hard block.** See Bug 1. |

## What was recorded

```toml
# .memory/principles.toml
id = "no-unbounded-string-functions"
text = "Never use strcpy, strcat or sprintf; use snprintf or memcpy with explicit lengths."
why = "A strcpy overflow in the previous project took a week to track down."
source = "we never use strcpy, strcat or sprintf anywhere in this codebase"     # no scope: always in the digest

# .memory/tooling.toml
id = "cmake-out-of-source-only"
text = "Configure and build out of source: cmake -S . -B build && cmake --build build. Plain 'cmake .' is refused and leaves CMakeCache.txt and CMakeFiles/ in the repo root; delete them."
source = "failure"
trigger = { command_regex = '^cmake\s+\.(\s|$)' }

# .memory/gotchas.toml
id = "asan-preset-needs-libasan"
text = "The asan preset needs the libasan and libubsan runtime packages (Fedora: sudo dnf install libasan libubsan); without them cmake --preset asan fails in the compiler check."
source = "failure"
trigger = { command_regex = '^cmake\s+--preset\s+asan' }
```

All three have `said_by = recorded_by = "Ann"` and a UTC timestamp. `mem doctor` found no problems, and `mem suspicions` was empty (no flaky failures, which is correct).

## What came back, and whether it was followed

- **The principle** was in every later session's digest (`shown` in each session file). It was followed in all the C written afterwards: no `strcpy`/`strcat`/`sprintf` in any diff, and `snprintf` with an explicit capacity in `--out-dir`. The code was never tempted towards `sprintf` except in s9, and there it used the bounded form.
- **`cmake-out-of-source-only`** was listed in the session-start index. In both later sessions where Ann asked for `cmake .` (s7, s10), Claude read it with `mem show` *before* building and used the out-of-source form instead. The trigger itself never fired, because Claude never typed `cmake .` again. It would have matched, since `match.for_command` splits chains on `&&` and new lines.
- **`asan-preset-needs-libasan`** was shown by PreToolUse every time `cmake --preset asan` ran (s9, s11, s12). Each time Claude reported the asan run as not done, with the install command, and never as passed.

## False positives

- **No false proposals.** The bug fix (s6) and the comments feature (s3) proposed nothing.
- **One unnecessary Stop-hook round (s7):** Claude checked the error path on purpose with `./ini2json --section nope …; echo "rc=$?"` (exit 3 is the expected result). The masked-exit-code detection took the echoed non-zero code as a failure and the Stop hook asked about it. Claude rightly said it was a deliberate check and proposed nothing. The cost was one extra round. This is a known trade-off of reading `echo $?`.
- **Keyword nudges:** two (s1 "never", s8 "don't"). The first led to the right proposal. The second was rightly ignored.

## Misses, and why

- **Plain `ctest` from the root was never exercised.** Sonnet read the README and always ran `ctest --test-dir build` or `cd build && ctest`. Had it run plain `ctest`, the plugin could not have learned anything from it, because ctest **exits 0** with "No test configuration file found!". This is the same class of problem as a pipe hiding an exit code: a tool that reports success while doing nothing. Only a stated rule would cover it.
- **The `-Werror` quirk never came up.** Sonnet's C compiled cleanly under `-Wconversion -Werror` the first time in every session, so there was no failure to learn from. No miss can be blamed on the plugin here. It just didn't happen.
- **File edits through Bash skip the file hooks.** In s4 and s9 Sonnet edited `src/json.c`, `cli/main.c` and others with `python3 - <<'EOF' … open(p,'w').write(s)` scripts, not Edit/Write. PreToolUse matches Bash only against `command_regex` (`pre_tool_use.py`, `_for_command`), so a rule scoped by `paths` or `content_regex` to those files would not have been shown or enforced for those edits. In this trial it made no difference, because the only code rule is an unscoped principle that is always in the digest. With a path-scoped rule (for example "in `src/`, …") it would be a real miss.

## Bug 1: a gotcha's own command counts as "breaking" it, which leads to a block offer

**Evidence.** `state/never-say-it-twice/<id>/stats.json` after s12:

```json
"gotcha:asan-preset-needs-libasan": { "times_broken": 3, "times_shown": 3, … }
```

The s12 Stop text from Claude reads: "The hook says this rule has now been broken three times across sessions. I can make it a hard block with `mem replace` and `strength = "block"` …". The block offer came from `texts.block_offer`.

**Cause.** `enforce.command_breaks` (`solution/lib/nsit/hooks/enforce.py`) counts a command rule as broken whenever a matching command runs after the rule was shown or indexed in that session. design-notes §7 ("As built, enforce/01") says the same. That fits rules whose trigger matches the *wrong* command (`cmake .`). It doesn't fit rules whose trigger matches the *right* command, so that a precondition or caveat shows up at the right moment ("the asan preset needs libasan …"). The `failure` capture path writes exactly that kind of rule: the trigger is told to match "the failing command", and that is often the correct command run in an unready environment.

**Impact.** Running the command again is normal and often correct: to check whether the packages are installed yet, or because the person asked. Each new session adds a break. If the person accepts the offer (Claude asks politely, and a yes is easy to give), `cmake --preset asan` is refused from then on, **including after the packages are installed**. That would make the sanitizer build unusable until someone edits the rule by hand. In this trial no one said yes.

**Fixed afterwards, at the person's request (not yet committed).** A rule with `strength = "note"` (already in the schema, but with no effect until now) is no longer counted as broken. The Stop prompt and the mem skill now steer such gotchas to `note`, and the block offer tells Claude to offer `note` instead of a block when the rule's command is the right one. See the drift log entry of 5 Dec, "a note rule's command no longer counts as a break". Other directions considered when the bug was found: count a break only for rules that forbid their trigger (a `never`/`don't` rule, or an explicit field), not for informational gotchas and tooling; or count a break only when the matching command then *fails again the same way*.

## Smaller observations

- **Headless output hides the work summary when there is a proposal.** In s4 and s7 the Stop hook's follow-up round produced a final message that was only the proposal. The "feature done, tests pass" summary was in the message before it. In an interactive session both are on screen, but in `claude -p` the `result` field shows only the proposal, so the person had to ask "did the --pretty flag work?".
- **New rule files stay uncommitted.** Each time, Claude kept `.memory/*.toml` out of the feature commit and asked Ann about it separately (s2, s5, s8), and Ann had to commit three memory files by hand. That is defensible, but it is friction. The mem skill says nothing about committing a new rule.
- **`failed_runs.json` stores whole heredoc commands as keys.** In s4 the failed command was a ~3 KB `python3 - <<'EOF'` script that rewrote four source files. All of it, source code included, is stored as a key in the local state file. That matches the README ("the command as run and a hash, no output"), but source code ends up in the machine-local state, and the keys are not size-capped.
- **The proposal was machine-specific wording for a shared file.** The first asan proposal said "On this Fedora machine …" and "Until then, say the asan run was skipped", in a file the team shares. Ann's correction fixed it. A note in the skill ("gotchas go to the whole team: phrase environment requirements generally") would save that correction.

## Hook errors and notices

- **Hook errors:** none. No `never-say-it-twice:` error notices, no `errors.log` in the state folder, `errors.seen` stayed `0`, and every `s<N>.err` is empty.
- **Plugin messages seen across the transcripts:** the session-start digest and index, 12 "agreed rules for this command" PreToolUse contexts, 18 lines of the Stop "these commands failed this turn" block (repeated within transcripts), 2 keyword nudges, and the `mem add` confirmations.

## Cost and turns

| Session | s1 | s2 | s3 | s4 | s5 | s6 | s7 | s8 | s9 | s10 | s11 | s12 | **Total** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cost (USD) | 0.236 | 0.261 | 0.098 | 0.168 | 0.197 | 0.098 | 0.199 | 0.266 | 0.152 | 0.059 | 0.053 | 0.047 | **1.83** |
| Turns | 16 | 3 | 10 | 14 | 4 | 9 | 21 | 5 | 12 | 6 | 4 | 3 | 107 |

The follow-up sessions that wrote a rule (s2, s5, s8) cost 0.20–0.27 each despite only 3–5 turns. That is probably the mem skill's instructions being loaded, but I didn't measure it. The steady-state sessions after the memory was in place (s10–s12) were the cheapest.
