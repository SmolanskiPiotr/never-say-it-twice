**Their words:**

> ok, I can live with that and I can see the utility in writing a script for edge cases. I would however like to add a solid guardrail here. If for a rule to work a script has to be written, tell the user plainly that's the case and paste the link to the script itself

**What I did:**

- I recorded their guardrail as decided in `docs/design-notes.md`: a proposal says plainly when a rule needs a script, and links to the script once it's written. Changing or deleting a script follows the same rule.
- I proposed an extra guardrail, marked pending: hooks run a check only if its content hash was approved on that machine (a local trust list outside git), so a clone or a teammate's commit can't run new code through your hooks unseen. I showed what the proposal card would look like.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T120926Z-script-disclosure-guardrail.md` (this entry)

**Where it stands:** brainstorming — waiting for their OK on the local trust list.
