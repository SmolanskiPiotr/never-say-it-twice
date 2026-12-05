# What counts as a gotcha

**Their words:**

> ok, let's talk about it a bit. What do we define as "gotcha"?

**What I did:** I read how the kinds are defined in `docs/design-notes.md` (sections 2 and 7) and in `solution/skills/mem/SKILL.md`, and explained it. I pointed out that failure learning treats a non-zero exit code as the only sign of a trap, which is narrower than the definition. That gap is the piped-command case and more.

**Files changed:** this entry only.

**Where it stands:** a discussion that's still open. The question of how to catch piped failures is waiting on the person.
