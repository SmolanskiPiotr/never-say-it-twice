# recall/02-session-start

**Their words:**
Yes, start 02

**What I did:**
- I created the branch `recall/02-session-start` from `recall/01-wrapper`.
- `core/select.py` builds the digest, kept within `session_start.max_tokens` (estimated at 4 characters per token, a constant with its reason written down). It holds:
  - every principle in full, with why, who and the date;
  - notices, which are never cut;
  - one index line per rule for a task, or per non-principle that applies nowhere in particular, cut to `index_line_chars`;
  - when the index doesn't fit, "…and N more: run `mem list`".
  - Rules scoped to paths, contents or commands are left to the other hooks.
- `hooks/session_start.py`:
  - Claude gets the digest as `additionalContext`, with a notice counting entries that have errors.
  - The person gets a `systemMessage` only when something needs them: a stored entry with a hard secret finding (left out of the digest, its id never echoed if the id itself looks secret), bad settings, or hook failures since the last session start (counted with an `errors.seen` marker).
  - It records the principles it showed in the session file, and deletes session files older than the retention setting.
- `io/session.py`: I added `add_all`, `new_error_lines` and `remove_old`.
- `core/texts.py`: the new messages.
- I added `tests/test_session_start.py` with 14 tests, using recorded SessionStart payloads:
  - what goes in the digest and what doesn't;
  - empty and path-only memories adding nothing;
  - long index lines cut;
  - 200 entries staying within budget, with principles and notices whole;
  - a smaller budget showing fewer lines;
  - a stored secret left out and reported;
  - the error notice, bad settings, failures reported once, principles recorded as shown, and old sessions cleaned up.
- The tests caught two bugs in my first version, both fixed:
  - an entry whose id held the soft word "token" was hidden, because the id check used both tiers instead of the hard tier only;
  - a broken entry was counted once per missing field.
- All gates pass: 377 passed and 1 skipped on 3.15, 378 passed on 3.8.
- I checked it in a real headless session (haiku) on a fixture with one principle and one task rule. The hook took 0.06 s. Asked without reading any files, Claude gave the UTC principle with Ann, the date and the reason. For the migration rule it gave the rule and said the who and why need `mem show`, which is the intended behaviour.

**Files changed:**
- `solution/lib/nsit/core/select.py`, `solution/lib/nsit/hooks/session_start.py` (new)
- `solution/lib/nsit/hooks/events.py`, `solution/lib/nsit/io/session.py`, `solution/lib/nsit/core/texts.py`
- `tests/test_session_start.py` (new)
- `.worklog/2026-12-04T160510Z-recall-session-start.md` (this entry)

**Where it stands:**
`recall/02-session-start` meets its definition of done. Not committed: waiting for them.
