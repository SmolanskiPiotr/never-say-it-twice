# Start the Java trial rerun on 0.12.0, with /mem-haiku

**Their words:**

> no. Let's run the exact same java trial again. Same entry criteria
>
> During the trial try the /haiku command as well, give me the output
>
> Start in a new session

**What I did:** I read the `mem-haiku` skill and the first trial's runner files. I started a side session, "Java trial rerun on 0.12.0, plus /mem-haiku", with this brief:
- clone the trial project at the seeded commit `4103e09` into `~/Projects/nsit-trial-java-2`, with a fresh state folder and the same Sonnet runner;
- replay Ben's exact prompts and manual steps, recovered from the first run's transcripts;
- run `/never-say-it-twice:mem-haiku` before sitting 1 and after the last sitting, and report both outputs verbatim;
- write `docs/trials/java-heavy-rerun.md`, comparing each sitting and each fixed bug with run 1;
- don't change `solution/`, commit or push.

**Files changed:** this entry only.

**Where it stands:** not finished. The rerun is going in its side session.
