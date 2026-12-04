**Their words:**

> ok, some more rules:
>
> 1. If anything fails, research first, don't guess. If you instantly have 80%+ confidence that you know what went wrong, fine, do a fast fix, but otherwise do research instead of embarking on a try/wtf loop
> 2. Once roadmap is formalized and tasks planned, each task should be done without undue sprawl. If you see an occasion to do more and cheaply: ask. Otherwise stick to atomicity of a work unit
> 3. If there's an action you need and the user can perform it by clicking something once or executing a simple command, just ask instead of writing a book in python trying to do the same
> 4. If you have a good reason to deviate from a task plan, do so, but give me a drift digest at the end of the task: what was done differently, why, what is the possible impact. Before deciding on deviation reference the hackathon rules
> 5. At the end of each major feature, before merging to main, reference the hackathon rules. Check if we haven't broken any, check if we aren't drifting into something we just weren't supposed to do
> 6. Do maintenance before each main merge. Scan the code, look for scar tissue, workaround accumulation and stacked sly fixes, gemination of the same code, see if a refactoring task would be a good idea. Let's try to keep it all lean, readable and maintainable
>
>
>
> Discuss

**What I did:**

- I discussed the six rules and suggested a refinement for each: a cap on fix attempts, a definition of done per task, a drift log file, and concrete maintenance checks with tools.
- I pointed out that rules 4 and 5 depend on the hackathon rules, which live in `README.md`, and that file has to be replaced before hand-in. I proposed keeping the brief in `docs/` and making a rules checklist.
- I proposed putting the rules in `CLAUDE.md` so every session loads them. I wrote nothing yet, because they asked to discuss.

**Files changed:** `.worklog/2026-12-04T124506Z-working-rules-discussion.md` (this entry)

**Where it stands:** waiting for them to agree before I write the rules into `CLAUDE.md` and add the brief and checklist.
