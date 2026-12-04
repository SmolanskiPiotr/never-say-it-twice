**Their words:**

> ok, what happens when replacement is replaced? We have rule "always curly in new line", this gets replaced by "curly can be in same line" which gets replaced by "no, idiot, always curly in new line". How will the chain look then?

**What I did:**

- I proposed dropping the chain idea. An id names a topic, so replacing a rule edits the same entry in place. The entry keeps a short `rejected` list that holds each alternative at most once and drops a position when it becomes the rule again, plus a `flips` counter that shows a contested topic.
- I walked through their brace example step by step and updated `docs/design-notes.md` (marked pending their OK).

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T114708Z-replacement-chains.md` (this entry)

**Where it stands:** brainstorming — waiting for their OK on topic ids, the `rejected` list and the `flips` counter.
