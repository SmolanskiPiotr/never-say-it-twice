# Plan the step branches

**Their words:**
Yes, plan them

**What I did:**
- I wrote `docs/plan.md`: nine features (bootstrap, store, recall, failures, expiry, enforce, tidy, extras, handin), each split into stacked `<feature>/<NN>-<step>` branches. Every step has a definition of done.
- The plan includes target merge dates up to the deadline, what to drop first if time runs short, and the gates every step must pass.
- I put the three open Claude Code behaviours into an early probe step, `bootstrap/03-probe`, so any design change comes before the code relies on it.
- I checked that the .NET 10 SDK is installed and proposed a small C# fixture project of our own, copied into a fresh git repo for each scenario.
- I updated `docs/handover.md`: the architecture is marked agreed, and the plan is drafted and waiting for review.

**Files changed:**
- `docs/plan.md` (new)
- `docs/handover.md`
- `.worklog/2026-12-04T134625Z-plan-step-branches.md` (this entry)

**Where it stands:**
Waiting for them to review the plan, mainly the C# fixture, the order and the cut list. Nothing is committed.
