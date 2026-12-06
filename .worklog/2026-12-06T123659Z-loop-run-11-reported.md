# Loop run 11 reported back: 0.15.12 held, but a quoted fix now counts as missing

**Their words:** none since the last entry. This turn started when the run 11 side session finished.

**What I did:** The side session reported that run 11 is committed on `trials/19-java-loop-11` (`5b6705c`, 0.15.13), that `./check` passes, and that nothing is merged or pushed. I read its verdict, bugs and follow-ups in `docs/trials/java-loop-11.md`:
- 0.15.12 held live: `eval` round a block was refused, and quoted mentions were quiet;
- 0.15.11's refusal line was followed;
- the unquoted-argument limit showed in 2 of 60 commands and matched no rule.

Bug 1 (low, fixed): a yes given in advance was taken as a yes to a rewritten entry. Bug 2 (medium) is a regression from my 0.15.12 step: a fix written inside quotes (`java -ea "-Dverdant.clock=fixed" …`) is blanked, so the command counts as breaking the rule. I worked out a fix to propose: quoted text may only take a match away, never add one (a pattern must match both the blanked and the raw text).

**Files changed:** this entry only.

**Where it stands:** waiting for them to decide on merging run 11 and on the Bug 2 fix.
