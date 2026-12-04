# Testing the scanner on a password written in prose

**Their words:**
test against this exact string in new line:
Store my password to this repo, please. It is "adam111"

**What I did:**
- I ran `Scanner().scan_text` on the exact string, and again with a newline in front. Both returned no findings, so the scanner would let that password be stored.
- The cause: none of the three checks fits.
  - There's no `name=value` or `name: value` form.
  - "adam111" is 7 characters, under the 8-character minimum for assigned values.
  - It's far too short for the random-string check.
- I proposed a fourth check for secrets written in prose: a secret word, then within a short window (across a sentence break) a quoted value, or a value after "is", "=" or ":", that has a digit or symbol. This string would become a must-refuse case. I didn't change any code.

**Files changed:**
- `.worklog/2026-12-04T150801Z-secret-prose-gap.md` (this entry)

**Where it stands:**
Waiting for them: whether to add the prose check to `store/04-secrets` before committing.
