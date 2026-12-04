# Preparing the failures merge

**Their words:**
Prepare merge

**What I did:**
- Maintenance pass over the failures branch:
  - ruff complexity rules: no findings.
  - pylint duplicate-code: no findings.
  - Markers: the same 2 justified `noqa` and the one deliberate broad except.
  - vulture: only the known items.
- From reading the docs, `architecture.md` and `design-notes.md` still described a `candidates.jsonl` queue. I fixed them in their own commit, `5a11c14`: failure records live in the session file until their turn's Stop sweep.
- One nit, left as is: `pre_tool_use.py` builds its non-principle candidate list in two places.
- I raised the plugin version to 0.4.0 in `5d2a8af`. That commit also took in two earlier work-log entries.
- Rules checklist:
  - `claude plugin validate` passes, with the same author, licence and icon warnings as before.
  - `pip-audit` is clean, and `vendor/` matches `scripts/vendor.sh`.
  - The CLAUDE.md work-log block is unchanged.
  - No commits from before kick-off, and no network code.
- I ran `./check`: All good. Gates: 478 passed, 1 skipped on 3.15; 479 passed on 3.8.
- I tried the plugin headless with haiku and the `./try-plugin` settings on a fresh fixture holding the learned build rule and a migrations append-only rule. Asked to add a column and run dotnet build, Claude:
  - read the build rule from the index;
  - added a new `0003` migration;
  - built with `./build.sh`, never plain `dotnet build`;
  - named both rules.
- I drafted the merge message (rules check, drift entries, scenario, plugin try, gates, maintenance, the piped-command limitation) in my scratchpad folder.

**Files changed:**
- `docs/architecture.md`, `docs/design-notes.md` (committed in `5a11c14`)
- `solution/.claude-plugin/plugin.json` (committed in `5d2a8af`)
- `.worklog/2026-12-04T185529Z-failures-merge-prep.md` (this entry)

**Where it stands:**
Ready to merge. Waiting for them to say "Merge it".
