# Merge tier 2, then close the block gaps

**Their words:**

> Merge, then fix gaps

**What I did:**
- I merged `test/aimed-scenarios` into `main` as `80125b0`. There was no `solution/` change; the scenario results were already in the drift log.
- On `consolidate/07-block-gaps`:
  - `shell.bare_command` now knows `command`, `builtin`, `sudo`, `doas` and `xargs`, each with its own options that take a value. `command -v`/`-V` stay as they are.
  - New `shell.by_name` drops a program's path or `\`, and the matcher also matches bare texts without the path.
- My first version dropped the path inside `bare_command` itself. The shape table caught that at once: three `./deploy.sh` rows behind a prefix failed. I made the path-free form an extra text instead.
- One table row expected the wrong result (`git -C sub push` is the pattern's limit, so it's quiet), and one shell test used a trailing `}` that the existing group rule strips. I corrected both expectations, not the code.
- Checks:
  - tests: 1,026 pass, also on Python 3.8;
  - the shape table: 77 rows and 7 load checks;
  - haiku ($0.04): node-A, py-C, py-H and node-H pass; py-A is the known turn-order miss.
- I raised the version to 0.15.15, wrote the drift log, handover and context-size row, and committed `9cf010a`.

**Files changed:** `solution/lib/nsit/core/shell.py`, `solution/lib/nsit/core/match.py`, `solution/.claude-plugin/plugin.json`, `tests/test_shapes.py`, `tests/test_shell.py`, `docs/drift-log.md`, `docs/handover.md`, `docs/context-size.md`, this entry.

**Where it stands:** tier 2 is merged. The block gaps are fixed on `consolidate/07-block-gaps`, not merged. Nothing is pushed.
