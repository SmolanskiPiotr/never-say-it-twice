# bootstrap/01-skeleton

**Their words:**
Yes, start bootstrap

**What I did:**
- I created the branch `bootstrap/01-skeleton` from `main`. The uncommitted plan docs came along in the working tree.
- I added the development setup:
  - `pyproject.toml`, holding development config only: ruff targets py38, mypy strict, pytest;
  - `.gitignore`;
  - `scripts/dev-check`, which runs all four gates on explicit code paths so ruff never touches Markdown or the work log, and has a `--py38` option.
- I added the plugin skeleton:
  - `solution/bin/mem`, which checks the Python version first and sets the paths;
  - the empty `nsit` package with `core`, `io` and `hooks`;
  - `nsit/cli.py`, where `mem --version` reads `plugin.json` and the exit codes are defined.
- I added `tests/test_cli.py` with 5 tests.
- Results: ruff check and format pass, and all 5 tests pass. `mem --version` prints `never-say-it-twice 0.1.0`. `claude plugin validate solution` passes with one warning: there is no author.
- Two things are not done:
  - mypy can't find pytest, because the two are installed as separate uv tools. I asked them to reinstall mypy with pytest.
  - The Python 3.8 run needs uv to download Python 3.8, which is not on the machine. I asked for their OK.
- I found that mypy 2.x can't check for Python older than 3.10, and recorded that in `docs/drift-log.md`.

**Files changed:**
- `pyproject.toml`, `.gitignore`, `scripts/dev-check`
- `solution/bin/mem`
- `solution/lib/nsit/__init__.py`, `solution/lib/nsit/cli.py`
- `solution/lib/nsit/core/__init__.py`, `solution/lib/nsit/io/__init__.py`, `solution/lib/nsit/hooks/__init__.py`
- `tests/test_cli.py`
- `docs/drift-log.md`
- `.worklog/2026-12-04T134927Z-bootstrap-skeleton.md` (this entry)

**Where it stands:**
Blocked on them: the mypy reinstall and the OK for the Python 3.8 download. Nothing is committed.

Follow-ups:
- `plugin.json` has no `author`, which validate warns about.
- The plugin has no LICENSE. The hackathon doesn't need one; the Claude plugin directory would.
- Validate suggests declaring `network.hosts` for `bin/`. We make no network calls, so it may be worth saying so in the manifest.
- Python 3.8 and 3.9 are both end-of-life. Raising the minimum to 3.9, which is what macOS ships, may be worth discussing.
