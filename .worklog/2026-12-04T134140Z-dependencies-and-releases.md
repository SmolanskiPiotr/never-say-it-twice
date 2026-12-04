# Add dependencies and releases to the architecture

**Their words:**
Yes, add it

**What I did:**
- I added a "Dependencies and releases" section to `docs/architecture.md`:
  - one vendored library, pinned with an exact version and hash in `solution/vendor/requirements.txt`, and filled by `scripts/vendor.sh`;
  - security advisories checked with `pip-audit` and Dependabot alerts;
  - the plugin version raised on every merge to `main` that changes `solution/`, and how users update;
  - why requiring Python 3.11+ was not chosen.
- I added the new folder and script to the layout tree.
- I added two items to `docs/rules-checklist.md`: raise the version when `solution/` changed, and a clean `pip-audit` run with `vendor/` matching the script's output.
- I checked for `pip-audit`: it is not installed. I gave them the install command.

**Files changed:**
- `docs/architecture.md`
- `docs/rules-checklist.md`
- `.worklog/2026-12-04T134140Z-dependencies-and-releases.md` (this entry)

**Where it stands:**
Done. Two one-click steps are for them: install `pip-audit`, and turn on Dependabot alerts on GitHub. The three open points in the architecture are still waiting. Nothing is committed.
