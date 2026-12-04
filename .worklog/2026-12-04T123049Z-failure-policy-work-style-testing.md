**Their words:**

> ok. I'm not going to write any dumb prompt like "do it well, make no mistakes", but make sure architecture is formalized before doing development work, think about failure points beforehand. Also if this plugin fails for whatever reason I want the user notified, I don't want a parasite process in the background doing God knows what
>
> Work style: once plan is ready, divide development into atomic tasks, each able to be committed as a separate branch-push. Our branching strategy will be featureName/stepName unless you have a better idea. We will merge to main only at the end of each feature/stage. No pull requests needed. Testing?

**What I did:**

- I added to `docs/design-notes.md`:
  - a failure policy, marked decided: architecture written first with a failure-mode section; fail open but always tell the user; no background processes;
  - a work style, proposed: branches named `<feature>/<NN>-<step>`, stacked steps, a `--no-ff` merge to `main` at the end of each feature, no rebasing or force-pushing. I flagged that git can't have both a branch `store` and a branch `store/01-model`, and that every feature must be merged before the deadline because `main` is what gets scored;
  - a testing proposal, by layer: static checks, unit, hook contract, integration, and Claude scenarios at the end of each feature.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T123049Z-failure-policy-work-style-testing.md` (this entry)

**Where it stands:** waiting for their OK on the work style and testing proposal; then planning.
