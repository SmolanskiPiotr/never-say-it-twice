# bootstrap/02-vendor

**Their words:**
yes, start. And no need for the command, I have some basic it literacy :)

**What I did:**
- I updated my memory: I commit only, never push, and don't spell out the push command. My first edit of the memory file failed; I rewrote the index, but the memory file itself still says to give the command. That needs fixing next turn.
- I created the branch `bootstrap/02-vendor` from the tip of `bootstrap/01-skeleton`.
- I pinned `tomli==2.5.0` in `solution/vendor/requirements.txt`, using the hash of its pure-Python wheel only. uv showed that it is the newest version supporting Python 3.8, and the hash is one of those PyPI lists.
- I wrote `scripts/vendor.sh`:
  - it downloads the pinned wheels with pip, hash-checked and pure wheels only;
  - it clears `vendor/` except `requirements.txt`;
  - it unpacks the package source and keeps only `METADATA` and the licence from `dist-info`, refusing unsafe paths.
- I ran the script twice and the result was identical.
- I added `nsit/core/tomlread.py`, which uses `tomllib` on 3.11+ and the vendored `tomli` before that, and `tests/test_tomlread.py`.
- The 3.8 test run caught a real catch: pytest loads its own `tomli` before our path is set. The vendored-copy check now runs in a clean subprocess.
- Results:
  - all gates pass: 8 passed and 1 skipped on 3.15, 9 passed on 3.8;
  - `pip-audit` finds no known vulnerabilities;
  - `claude plugin validate` passes with warnings;
  - `./check` shows only the README FAIL, which is expected until `bootstrap/05-readme`.

**Files changed:**
- `solution/vendor/requirements.txt`, `solution/vendor/tomli/*`, `solution/vendor/tomli-2.5.0.dist-info/{METADATA,licenses/LICENSE}`
- `scripts/vendor.sh`
- `solution/lib/nsit/core/tomlread.py`, `tests/test_tomlread.py`
- `pyproject.toml` (the vendor folder added to the mypy and pytest paths)
- `.worklog/2026-12-04T135820Z-bootstrap-vendor.md` (this entry)

**Where it stands:**
`bootstrap/02-vendor` meets its definition of done. Not committed: waiting for them.
