# Demo script moved to the Claude desktop app

**Their words:**
let's not do it this way. This is fiddly as hell and console workflow is fairly unreadable. I would like to show this plugin working in claude desktop. So I guess making that demo from console, then opening and trusting the folder and showing the output, right?

**What I did:**
- I rewrote `docs/demo-script.md` for the desktop app's Code tab. Setup stays in the console: install the plugin from GitHub with the two `claude plugin` commands (the desktop app shares that config), then `scripts/make-demo`. Then open and trust the folder, and check with `/mem`.
- Every beat is now a prompt in the app. The merge for the expiry beat is a prompt too. "What was kept" uses the app's side pane instead of `git diff`. I added an "After recording" pointer to the README's uninstall steps.
- I checked that GitHub's `main` has plugin 0.15.18 and that the plugin isn't installed in the person's Claude Code yet.
- Not verified: the desktop app was not part of the headless rehearsal. The script says the first take doubles as one.

**Files changed:** docs/demo-script.md; this work-log entry.

**Where it stands:** committed on `main`. Waiting for the person to install the plugin and record.
