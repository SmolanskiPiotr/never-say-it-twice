# Sweep levels as a setting; testing for false positives

**Their words:**

> we already have the plugin configuration, right? A Claude user with a max or enterprise subscription may not care about tokens much and accuracy may be more important for them. We may have it as a config driven behaviour. Set to lowest by default, allow escalation, describe well in readme. But even on escalated level it shouldn't be an equivalent of telling llm "find me something" because then something WILL be found and the whole thing falls apart
>
> Make a note also - we need to test not only on gotchas being caught, we have to test for false positives and busy work with no cause

**What I did:**
- I confirmed the plugin has a settings file (`.memory/settings.toml`, shared through git).
- I added `gotchas/02-sweep-levels` to `docs/plan.md`: a `[gotchas] sweep` setting with three levels (`failures` as the default, `long_turns`, `all_turns`). Turns are counted by tool calls, not file types. Every level asks the same narrow question: a cause confirmed this turn, with the evidence, where "none" is the expected answer. The step also adds the one-line CLAUDE.md managed-block nudge and README text for each level.
- I moved the ledger to steps 03–04 and marked it "decide again before building".
- I added a false-positive testing section with four nothing-to-keep scenarios, a target of zero proposals and no busy work, and the count recorded per step.
- I recorded both decisions in `docs/design-notes.md`.

I changed no code.

**Files changed:** docs/plan.md, docs/design-notes.md (staged with gotchas/01, not committed).

**Where it stands:** gotchas/01 plus the plan update are staged and not committed. Waiting for their go-ahead to commit and start 02.
