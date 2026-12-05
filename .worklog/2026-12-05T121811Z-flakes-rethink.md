# A blip scenario; rethinking flakes

**Their words:**

> yes, do, but let's talk about flakes. Our current approach does not catch them at all. Is there a completely different approach that could? Or is it just a fool's errand that's just as well abandoned

**What I did:**
- I added scenario G (a one-off cold-start failure: only the very first run fails) to the runner and ran it on Python and Node with haiku and Sonnet. Nothing was raised or recorded, and the ledger stayed empty. Sonnet proposed one gotcha after reading the test code, and nothing was recorded without a yes.
- I tested a different flake approach offline on the existing transcripts: the same command on code with no edits since the failure, both failing and passing. In 18 of the 29 flaky runs where a failure was visible, that signature appeared, against about 1 in 15 for the current approach.
- I described the approach, its costs and its risks, and asked whether to prototype it.

**Files changed:** scripts/scenarios/prompts.sh, scripts/scenarios/run, scripts/scenarios/README.md, docs/scenario-results.md.

**Where it stands:** waiting for their decision on prototyping the same-code approach. wrapup/03 is not merged.
