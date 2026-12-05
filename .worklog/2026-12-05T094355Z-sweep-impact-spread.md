# Impact spread: catching gotchas without a failure

**Their words:**

> give me an impact spread on this. It's nice to catch a lot of stuff, but also overengineering it and turning the plugin into a god function is a real threat

**What I did:** I read the CLAUDE.md managed block that `mem init` writes. It's always in context, even with an empty memory. I compared four options (leave it, a sweep on every turn, a sweep gated by signals, one line in the managed block) for what they catch, what they cost and how much complexity they add. I also flagged that the suspicions ledger (gotchas/02–03) is the bigger god-function risk. I recommended the one-line option and asked about trimming 02–03. I changed no code.

**Files changed:** none (this entry only). gotchas/01 is still staged and not committed.

**Where it stands:** waiting for their choice.
