# How happy are we with the flake detection?

**Their words:**

> so how happy are we with this style of flake detection?

**What I did:** I gave an honest assessment. Precision looks good: facts, not judgement, and no false entries from real bugs. Real-world catch rate is unproven: our D scenario favours it, and the common real pattern (a failure, then edits, then a pass) still looks like a fix. Grouping by command is coarse. I said what would raise confidence. I changed no code.

**Files changed:** none (this entry only).

**Where it stands:** a discussion. wrapup/04 is committed, not merged; the review (05) hasn't started.
