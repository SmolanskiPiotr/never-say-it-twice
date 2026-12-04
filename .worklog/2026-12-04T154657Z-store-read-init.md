# store/07-mem-read-init

**Their words:**
Yes, start 07

**What I did:**
- I created the branch `store/07-mem-read-init` from `store/06-mem-write`.
- `core/managed.py`: managed blocks between marker lines. `upsert()` replaces only the text between the markers, or appends the block after one blank line when there are none. A missing end, reversed markers or a repeated block is reported, and that file is left alone.
- `nsit/read_commands.py`:
  - `mem status`, now also what plain `mem` does: counts against budgets for each kind, plus every problem found. Before set-up it says "no .memory/ yet … run: mem init".
  - `mem list [--kind] [--full]`: one line per entry, saying where it applies; `--full` adds why, said by, recorded by and when.
  - `mem show <id>`: the entry exactly as stored, comments included. I added `Store.block_text()` for this.
- `nsit/init_command.py`, `mem init`:
  - creates `.memory/`;
  - writes `settings.toml` with every default commented out, generated from the Settings dataclasses, and keeps an existing one as it is;
  - adds a managed block to `.memory/.gitignore` for `.lock` and leftover temp files;
  - adds a managed pointer block to CLAUDE.md;
  - adds a managed `merge=union` block to `.gitattributes` for the six rule files, but not `settings.toml`.
  - It runs under the store lock and reports each file as created, updated, already up to date, kept, or not changed (with why). It exits 1 if any file was left alone.
- `cli.py`: the new subcommands, plain `mem` means status, and `add`/`replace` are now the only commands that read stdin. I updated the old "no arguments" test to match.
- I added `tests/test_init_and_read.py` with 19 tests:
  - a fresh init;
  - a second init changing no byte;
  - `git check-attr` showing union for the rule files only, and `git check-ignore` for the lock;
  - CLAUDE.md text before and after the block staying byte for byte, appending to a file without markers or a final newline, and an existing `.gitattributes` kept;
  - three kinds of broken markers leaving the file alone;
  - an existing settings file kept, and the template parsing to the defaults both commented and uncommented;
  - status, list and show.
- One of my own tests had wrong expected padding; I fixed the test.
- All gates pass: 346 passed and 1 skipped on 3.15, 347 passed on 3.8.

**Files changed:**
- `solution/lib/nsit/core/managed.py`, `solution/lib/nsit/read_commands.py`, `solution/lib/nsit/init_command.py` (new)
- `solution/lib/nsit/cli.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/io/store.py`
- `tests/test_init_and_read.py` (new), `tests/test_cli.py`
- `.worklog/2026-12-04T154657Z-store-read-init.md` (this entry)

**Where it stands:**
`store/07-mem-read-init` meets its definition of done, and it is the last step of the `store` feature. Not committed: waiting for them. The `store` merge to `main` comes after it, with the rules check.
