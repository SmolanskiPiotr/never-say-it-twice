# A semantic check for possible secrets

**Their words:**
I don't think any deterministic rule will work here. You can use a trigger firing on words like "password" or "pwd" and so on, but trying to regex this is a road to nowhere. I think this needs a third line of defense -invoking you as a semantic check after the trigger flags possible secret

**What I did:**
- I agreed, and proposed splitting the gate into two tiers:
  - a hard tier: known formats and long random strings, always refused, no bypass;
  - a soft tier: secret words such as password, pwd, passphrase, token, secret, credential, PIN and API key, plus the name=value rule moved down from the hard tier. The soft tier doesn't decide; it sends the field to a semantic check.
- I gave two ways to run the semantic check:
  - A: in the session. `mem` refuses with exit code 1 and names the field and the word, without its value. Claude re-reads the field; if it's a secret, it tells the person and offers a rephrase; if not, it re-runs with a stated reason, which applies to the soft tier only.
  - B: a Claude Code prompt hook on `mem add`/`replace` calls a separate small model. It's more independent, but it's a model call the README must disclose, and it adds latency and cost.
- I recommended A.
- I changed no code. This changes the agreed secrets design, so it needs their decision; then the design notes, drift log and README change with it.

**Files changed:**
- `.worklog/2026-12-04T151137Z-semantic-secret-check.md` (this entry)

**Where it stands:**
Waiting for them to choose A or B.
