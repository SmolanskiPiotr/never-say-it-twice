# Consolidation review (2026-12-06, after trial loop run 8)

A scan of `solution/` for scar tissue after 13 trials and 29 trial bugs (plugin 0.11 → 0.15.5).
The question: are the fixes closing in on real defects, or circling them?

Short answer: the code itself is clean (one `noqa`, one broad `except` and no `TODO`s), but three
areas show the circling pattern. One of them still has live defects (section 2).

## 1. `mem replace` semantics: 8 of 29 bugs, and every bug in loop runs 3–8

| Trial | Bug | Fix |
|---|---|---|
| java-heavy B5 | a merge was filed as a flip | `--merged-from` |
| python-loop-1 B3 | a widening was filed as a flip | `--widened` |
| java-loop-2 B3 | correcting an example was filed as a flip | `--widened` covers corrections too |
| node-loop-3 B1 | a part that no longer held was filed as a correction | `--widened` narrowed again, and keeps `source` |
| python-loop-4 B1 | a merge kept one author | `merged_said_by` |
| java-loop-5 B1 | a merge went through add + forget | refusal text and skill text |
| python-loop-7 B1 | a rename went through add + forget | `--renamed-from` |
| java-loop-8 B1 | a rename listed its own rejected alternative as a look-alike | `look_alikes` skips unchanged text |

- **The orbit:** node-loop-3 partly walked back java-loop-2, and java-loop-8 is a defect in the
  run 7 fix. Every bug is low severity, and all of them concern `rejected` and `flips`.
  Nothing in the plugin acts on those fields; they are only shown.
- **Root cause:** `replace` asks Claude to sort every edit into one of four modes (plain,
  widened, merged, renamed). That is a question of meaning. Each time a trial Claude sorted an
  edit wrongly, the loop answered with another flag and another paragraph in the skill.
- **The two concerns are tangled:** *identity* (same id, renamed from X, merged from Y) and
  *position* (the old text still holds, or it is now set aside) are separate questions, but the
  flags mix them up:
  - `--merged-from` and `--renamed-from` can't be used together;
  - a merge is always "the position holds" (`--widened` is silently ignored with
    `--merged-from`; see `store.replace`'s `elif absorbed` / `elif widened`);
  - a merge doesn't keep `source`, but a widening does, although neither is a change of mind.
- **Consolidation:** make the two questions separate flags. Identity: `--renamed-from` and
  `--merged-from`, allowed together. Position: one flag. `history.superseded`, `merged` and
  `widened` then become one function with an `absorbed` list and a `reversed` flag. The skill's
  replace section shrinks to two questions.
- **Stop running loop trials whose only finding is how this field gets classified.** The return
  has dropped to "low" for five runs in a row.

## 2. Command matching: regex over raw shell text (live defects)

Fix chain: java-heavy B3 (`time`, `VAR=x` and `(` prefixes) → python-medium B2 (stripping the
prefix broke lookahead patterns, patched with "a pattern naming an assignment sees only the text
as written") → c-cmake B1, node-light B3 and java-heavy B4 (exceptions for when a match isn't a
break).

Defects that are still live, each checked by running `nsit.core.match` / `nsit.hooks.capture`:

1. **Quoted separators split commands.** `git commit -m "wip; dotnet build fixed"` matches
   `^dotnet build`. A **block** rule on `^dotnet build` would refuse that commit, and a remind rule
   counts it as a break. `COMMAND_SEPARATORS` doesn't parse quotes, and it treats `&` in `2>&1`
   as a separator too (`dotnet build 2>&1 | tail` → `dotnet build 2>`, `1`, `tail`).
2. **Negative lookaheads are matched against every variant with `any()`.** The rule "tests need
   `TZ=UTC`" (`^(?!.*TZ=UTC).*mvn test`) counts `export TZ=UTC && mvn test` as a break, because the
   chain part `mvn test` passes on its own. The same goes for `gradle build && echo --offline`
   against `^gradle(?!.*--offline)`. The python-medium B2 patch fixed one shape of this bug, not
   the bug itself.
3. **Any chain that mentions `mem` skips every command rule.** In `pre_tool_use._for_command`,
   `capture.MEM_COMMAND` returns `{}` before blocks are checked. So `mem status && dotnet build`,
   `git commit -m "x; mem notes" && dotnet build` and `mem-server start` all bypass block rules,
   Bash-write tracking and break counting.

There are **four separate regex shell splitters**: `match.COMMAND_SEPARATORS`,
`suspicions.SEPARATORS` + `PIPE`, `capture.MEM_COMMAND` / `MEM_WRITE` and `failures.WRAPPERS`. There
are also **two different `bare` functions**: `match.bare_command` strips `time`/`env`/`VAR=`, while
`failures.bare` strips `| tail`/`2>&1`/`echo $?`. Their names are close, but they mean different
things.

- **Consolidation:** add one `core/shell.py` built on `shlex.shlex(punctuation_chars=True)` from
  the standard library. It provides: a list of chain parts (quote-aware), the program each part
  runs after its prefixes, whether there is a pipe, and the display wrappers. The other modules
  call it.
- **Change how matching works:** for a break or block, the pattern should match **one chain
  part, with and without its prefixes**, not the whole command. A rule that needs context across
  the whole chain (`TZ=UTC` set by `export`) can't be written as a negative lookahead anyway. It
  is a `check` rule, or a `note`.
- **Root cause behind the exceptions:** one `command_regex` serves both as "when to show the
  rule" and as "what counts as breaking it". `note` vs `remind` encodes which one is meant, but
  through `strength`, which also means escalation. That is why node-light B3 happened. Consider
  making the meaning explicit in the trigger, separate from `strength`.

## 3. The secret gate is bolted on at each write site

The design says "one gate for all writes". In practice there are 9 `Scanner(...)` construction
sites, each added when a trial or audit found a new path to persistent state:

- `failed_runs` (0.11.1)
- written-command hashes (0.12.0)
- same-code commands
- ledger, log, list/show/doctor

`io/session.py`, `io/stats.py` and `io/failed_runs.py` write whatever they are given.

- **Consolidation:** put the gate in the io layer. That means one function that every local-state
  writer calls, which drops a value with any finding (hooks have no Claude to review a soft
  finding). The per-caller scans then go away, and the next new state key can't forget it.

## 4. Prompt scar tissue

- `skills/mem/SKILL.md` grew from 947 to 3,630 words (about 4.7k tokens each time it is loaded).
  `core/texts.py` grew from 211 to 929 lines.
- Most of the loop fixes add a paragraph and change nothing in the code. The replace section
  alone has 5 paragraphs for the 4 modes.
- Once section 1 is done, the skill can drop most of that. A word budget for the skill, checked
  by `./check`, would stop it creeping back.

## Areas that are not orbiting

These fixes landed once and stayed fixed; they completed a feature rather than patching a patch:

- Bash-written files (java-heavy B1, then java-loop-2 B1 for checks)
- scope AND (java-heavy B2)
- `committed_only` (python-medium B1)
- content patterns not stale (python-loop-1 B1)
- the flake fingerprint with ignored files (node-light B1)

## Suggested order

1. **Done** on `consolidate/01-shell-chains` (0.15.6): one shell reader (`core/shell.py`) and the
   three defects in section 2 fixed with tests; see [drift-log.md](drift-log.md).
2. **Done** on `consolidate/02-replace-flags` (0.15.7): replace as two questions, one history
   function, the replace section rewritten and a word cap on the skill (sections 1 and 4).
3. **Done** on `consolidate/03-secret-gate` (0.15.8): nothing was leaking. The rule is one
   method, `Scanner.may_hold_secret`, every scanner comes from one cached function, and an
   end-to-end test reads back the whole state folder. The gate is not in the io writers; see
   [drift-log.md](drift-log.md).
4. Only then, more trial runs, aimed at matching and blocks rather than replace.
