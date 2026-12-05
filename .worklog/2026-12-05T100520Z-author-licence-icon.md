# Author, licence and icon

**Their words:**

> so with the ledger we are done today before evening and we have days to test, review, describe and demo, right? 
>
> By the way slap author and license on it. Piotr Smolański, let's go with Apache. I don't know if you can talk directly to codex installed on this machine, if so ask it for the icon
>
> Then we are wrapping up the gotchas and the ledger

**What I did:**
- I committed gotchas/02 (82cf36f).
- I made the branch `handin/02-author-licence`.
- A helper agent read the Claude Code plugins reference for me. It reported that `author` is an object with a name, `license` is an SPDX string, and `icon` is a path inside the plugin that only Anthropic's directory reads.
- I added author and Apache-2.0 to `plugin.json` and the marketplace entry, copied the standard Apache 2.0 text into `LICENSE` (root and `solution/`), and added a Licence section to the README.
- I found Codex CLI inside the ChatGPT app and ran it in an empty scratch folder with a generic prompt. It drew an SVG icon, which I rendered to `solution/icon.png` and set as `icon`. I sent them a preview.
- The gates and `./check` pass, and `claude plugin validate` passes.

**Files changed:** LICENSE, solution/LICENSE, solution/icon.svg, solution/icon.png, solution/.claude-plugin/plugin.json, .claude-plugin/marketplace.json, README.md, docs/drift-log.md.

**Where it stands:** committing this step next, then merge prep for gotchas, then the ledger.
