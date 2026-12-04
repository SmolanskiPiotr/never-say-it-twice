# recall/03-pre-tool-use

**Their words:**
Yes, start 03

**What I did:**
- I created the branch `recall/03-pre-tool-use` from `recall/02-session-start`.
- `core/match.py` knows no programming language. It provides:
  - `relative()`, the repo-relative POSIX path, or None outside the repo;
  - glob matching with `*`, `?`, `[set]` and `**`, where a pattern without `/` matches the file name in any folder, as in .gitignore;
  - content regexes searched with per-line anchors;
  - `for_file()`, which matches entries by scope paths, scope content, path trigger or content trigger.
- `io/stats.py`: a `stats.json` in the local state folder with per-id `times_shown`/`times_broken` and their last-time stamps, written under the state lock.
- `hooks/common.py`: the loading SessionStart and PreToolUse share, which leaves out entries with hard secret findings. I moved this out of `session_start.py`, and the `shown` session key moved to `io/session.py`.
- `hooks/pre_tool_use.py`, for Read, Edit, Write, MultiEdit and NotebookEdit:
  - it skips files outside the repo and the memory's own files;
  - it builds the file's text from what's on disk (up to `max_scan_bytes`) plus the new text being written;
  - it matches non-principle entries and drops any already shown this session;
  - it records the rest in the session file and the stats;
  - it answers with `additionalContext`, cut to the budget with a pointer to `mem list`.
  Bash is left to `failures/02`.
- `core/texts.py`: `rule_line` and `rules_for_file`.
- I added `tests/test_match.py`, with 19 glob cases plus anchors and relative paths, and `tests/test_pre_tool_use.py`, with 14 contract tests:
  - a path scope in its folder only;
  - a path trigger;
  - a content scope;
  - new text from Write, Edit and MultiEdit;
  - NotebookEdit;
  - task rules and principles not shown here;
  - outside the repo and `.memory` skipped;
  - other tools left alone;
  - once per session;
  - stats counted;
  - secret entries never shown;
  - cutting with a pointer;
  - 200 rules through `bin/mem` in under 1 s.
- All gates pass: 411 passed and 1 skipped on 3.15, 412 passed on 3.8.
- I checked it in a real headless session (haiku) on a fixture with a committed `migrations/**` rule ("never edit a merged migration"). Asked to add a column, Claude created `0003_add_publisher.sql` and said existing migrations must not be edited. I didn't run a session without the plugin to compare, so this shows the rule arrived and was followed, not that it changed the outcome.

**Files changed:**
- `solution/lib/nsit/core/match.py`, `solution/lib/nsit/io/stats.py`, `solution/lib/nsit/hooks/common.py`, `solution/lib/nsit/hooks/pre_tool_use.py` (new)
- `solution/lib/nsit/hooks/session_start.py`, `solution/lib/nsit/hooks/events.py`, `solution/lib/nsit/io/session.py`, `solution/lib/nsit/core/texts.py`
- `tests/test_match.py`, `tests/test_pre_tool_use.py` (new), `tests/test_session_start.py`
- `.worklog/2026-12-04T161143Z-recall-pre-tool-use.md` (this entry)

**Where it stands:**
`recall/03-pre-tool-use` meets its definition of done. Not committed: waiting for them.
