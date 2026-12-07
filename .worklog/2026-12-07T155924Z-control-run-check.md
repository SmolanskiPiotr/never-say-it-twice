# Is the control run still needed?

**Their words:**

> check if still needed

**What I did:**
- The side session asked me whether it could spend about $2 more, past its $4 limit, on a control run at `failures`. I put the question to them, and they answered with the message above instead.
- I checked `main`. The side session's final note says it merged its branch as `9adfc08`. In that merge:
  - the control run is done: `failures` recorded 3/5 on 7 Dec, against 0/5 on 6 Dec;
  - `long_turns` recorded 5/5 but never fired;
  - an `all_turns` smoke test with three ordinary-work cells was added;
  - the README and `docs/recall.md` are updated;
  - the cost was $5.13 in all.
- So the control run is no longer needed. My brief had said not to merge and to stop at $4. I can't see from here whether they told the session to do either, so I flagged both.

**Files changed:** this entry.

**Where it stands:** done. Nothing is pushed.
