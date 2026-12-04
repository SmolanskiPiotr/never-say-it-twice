# tidy/02-doctor: report, don't half-recover

**Their words:**
I would say broken data is broken and skipping parts of it incurs risks. The broken lines may be what puts the rest in proper context

My instinct is to report clearly and offer to work together fixing this instead of attempting half recovery. Thoughts?

**What I did:**
- I discussed it; no code or files changed apart from this entry.
- I agreed with reporting and fixing together. My experiment backs it up: union also produced lines that parse but are wrong (the `rejected` list got both branches' "tabs" lines, and the entry kept only one branch's `when_utc`), so partial recovery could pass off mixed data as good.
- I suggested three things to go with it:
  - a louder session-start notice that names the file and says none of its rules are used;
  - `doctor` flagging a rule file that both sides of a merge changed, even when it still parses;
  - for the fix, `doctor` showing each merge parent's own clean version of the file, which git still has, so Claude and the person work from those rather than the mixed lines.

**Files changed:**
- `.worklog/` (this entry)

**Where it stands:**
Waiting for them to agree to that shape before I build the doctor.
