# Merge failures into main

**Their words:**
Merge it

**What I did:**
- I merged `failures/02-propose-and-recall` into `main` with `--no-ff` as `fd4d04b`, "Merge failures: learning from what went wrong (0.4.0)". I used the merge message drafted in the previous reply.
- I checked `main` after the merge:
  - the version is 0.4.0;
  - the gates pass;
  - `./check` has no FAIL and one WARN: the previous reply's work-log entry isn't committed yet. It goes in with the next commit, along with this one.
- I didn't push.

**Files changed:**
- `.worklog/2026-12-04T185659Z-merge-failures.md` (this entry)

**Where it stands:**
Done. The next feature in `docs/plan.md` is `expiry`, starting with `expiry/01-predicates`, when they say so.
