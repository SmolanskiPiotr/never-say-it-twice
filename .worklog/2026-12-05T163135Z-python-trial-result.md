# Python trial: result

**Their words:** none since the last entry. This reply follows the Python trial session's report.

**What I did:** I read `docs/trials/python-medium.md`, written by the Python trial session: 15 sessions plus a haiku, 13 seeded rules, $1.94. What the session reported:
- **What worked:** recall and following held. Bash-write recall paid off (s14), the migration block held, and Claude refused a `sed -i` way round it. The TZ quirk was learned in sitting 1, and the bug fix proposed nothing.
- **Bug 1 (medium-high):** a path-only block can't mean "existing files only", so "never edit an old migration" as a block also refuses new migrations.
- **Bug 2 (medium):** my 0.12.0 prefix stripping makes a `^(?!.*TZ=UTC)` rule match the correct `TZ=UTC …` command, so correct runs counted as breaks 5 times and triggered a block offer.
- **Miss:** the exit-5 quirk was explained and bit again.
- **Smaller:** false keyword nudges ("don't", "make sure", "instead of").

I'm passing on the haiku and the findings.

**Files changed:** this entry only (the trial session wrote `docs/trials/python-medium.md`, uncommitted).

**Where it stands:** waiting for them to decide on fixes before the Node trial.
