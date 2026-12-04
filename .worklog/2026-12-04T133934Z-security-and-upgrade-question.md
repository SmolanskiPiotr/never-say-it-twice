# Security advisories for dependencies, and how updates reach users

**Their words:**
one thing I now thought about: upgrade and security. Say a critical security issue is found in a library this plugin uses - do we have a sensible way of verifying that? Also if a new version goes into repo, can we update without doing tedious pull and copy?

**What I did:**
- I answered from the architecture draft and the earlier docs check.
- On security: the only third-party library is the vendored `tomli`, and it is only used on Python below 3.11. I proposed:
  - pinning it with an exact version and hash in a requirements file;
  - a script that fills `vendor/` from that file, so nothing is copied by hand;
  - `pip-audit` at development time;
  - turning on Dependabot alerts on GitHub, which they can do with one click.
  I also gave the alternative of requiring Python 3.11+, which removes the dependency but leaves out the system Python on macOS and Ubuntu 22.04.
- On updates: I pointed out that `plugin.json` pins `"version": "0.1.0"`, so installed copies won't update until that string changes. Users update with `claude plugin update`. During development, `--plugin-dir` loads the plugin in place, so no copying is needed there.
- I changed no files apart from this entry.

**Files changed:**
- `.worklog/2026-12-04T133934Z-security-and-upgrade-question.md` (this entry)

**Where it stands:**
Waiting for them: whether to fold the dependency and versioning approach into `docs/architecture.md`.
