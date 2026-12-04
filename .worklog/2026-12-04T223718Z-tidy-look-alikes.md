# tidy/01: catching a reworded returning rule

**Their words:**
Skill and mem notice

**What I did:**
- `core/history.py`: `look_alikes(old, new, limits)` lists the positions the old entry had already set aside, still in `rejected`, that share most of their words with the new rule (the existing `similar` thresholds).
  - My first version left out "positions set aside by this change" by comparing timestamps. A test showed it breaks when two replaces fall in the same second, so I based it on the stored entry instead.
- `io/store.py`: `EditResult` now also carries the entry as written and, for a replace, the entry it replaced.
- `commands.py`: `_write` returns the result, so `add` and `replace` use it directly. After a replace, `mem` prints the look-alikes with what to do.
- `texts.rejected_look_alikes`: tell the person, and replace again with the position's exact text if it's the same rule.
- Skill:
  - bring a rejected position back with its exact text;
  - if `mem` lists look-alikes, judge whether one says the same thing;
  - `mem replace <<'EOF'` takes no id or kind argument (haiku tried one in both runs).
- Tests: 2 more in `tests/test_history.py`. Gates: 569 passed, 1 skipped on 3.15; 570 passed on 3.8.
- I reran the real session (haiku, a fresh copy of the same fixture, two turns):
  - Claude again pointed out that four spaces had been set aside before, and why.
  - It still proposed reworded text. After the yes it got the notice, told the person the new rule is the earlier "four spaces" position, and offered to clear it, rather than changing the text the person had approved without asking.
  - It tried `mem replace csharp-indent` first and recovered with `--help`. That was before the skill line I added after this run.
- I updated the drift-log entry with the choice and the rerun.

**Files changed:**
- `solution/lib/nsit/core/history.py`, `solution/lib/nsit/core/texts.py`, `solution/lib/nsit/io/store.py`, `solution/lib/nsit/commands.py`
- `solution/skills/mem/SKILL.md`
- `tests/test_history.py`
- `docs/drift-log.md`
- `.worklog/` (this entry)

**Where it stands:**
Done, not committed. A reworded returning rule is now always reported to the person, but clearing it takes their yes.
