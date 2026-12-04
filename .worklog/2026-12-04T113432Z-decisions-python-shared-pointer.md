**Their words:**

> 1. Not Node if we can avoid it. I believe in golden future where humans make less not more javascript, children frolic in strongly typed meadows and nothing is "undefined". So looks like Python
> 2. The entries must pop up naturally during normal development process, accepting them in diffs at push level would be clunky as hell especially if code review process is agentic. So option a
> 3. Shared. Requirements mention storing who made the rule ("Keep a decision made in passing, with who said it,") which implies suitability for team work. Let's not worry about rule collisions right now, we can revisit later, but let's make a note this can happen and two developers can have very strong opinions about Constitution and then it's Defcon 1 and nukes flying
> 4. A pointer. Let's not make it a storage vehicle

**What I did:**

- I checked the local machine: Python 3.14 is on Windows. The only WSL distros are docker-desktop and podman-machine-default; there's no general-purpose Linux distro yet.
- I wrote `docs/design-notes.md` with their four decisions and the rule-collision note they asked for, marked as open and to revisit.
- I replied with what each decision implies: Python's lack of a YAML parser in the standard library (so TOML or JSON frontmatter, or a minimum Python version), how in-session confirmation could work, git `user.name` for authorship, and what the CLAUDE.md pointer means for loading context. I asked two follow-up questions.

**Files changed:** `docs/design-notes.md` (new), `.worklog/2026-12-04T113432Z-decisions-python-shared-pointer.md` (this entry)

**Where it stands:** brainstorming — waiting for their pick on the frontmatter format and the minimum Python version.
