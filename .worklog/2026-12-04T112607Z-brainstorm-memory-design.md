**Their words:**

> I can move development to a linux box later on, for now WSL maybe?
>
> Now let's talk approach: there are going to be a lot of entrants, every single one is going to be using the same tool and the results of the hackathon will thus have a lot of randomness. I am unlikely to win this, so let's end up with a tool I will actually use myself, otherwise it's tokens burned for no result.
>
> So: target audience is me, I, myself, a developer.
> Pain points this thing needs to solve: project memory, storable in git repo, mergeble, diff... diffable? and so on. I have always used md files, structured as The Constitution, Architecture document and Checkpoints, but those have a tendency to swell and spill, especially if proper wrap up discipline is not observed. So: state of the persistent memory has to be inspected often but cheaply. Let's divide memory into kinds, something like Major Principle, Gotcha, Stylistic Principle, Don'ts, Preferred Tools - things like that. Feedback welcome here.
> This needs to be structured, not just another plain md with the normal plain md problems. Structure needs to carry expiration date/criteria, basically what the task describes. JSONL maybe?
>
> Thoughts, please? Don't write any plans yet, we are at the brainstorming stage

**What I did:**

- I answered the WSL question: it's fine if the repo lives on the Linux filesystem and Claude Code is installed inside WSL.
- I gave brainstorming feedback with no plan: storage options (JSONL vs. one file per entry vs. an append-only event log), feedback on the memory kinds (sort them by lifecycle and how they're enforced, not by topic; "Don't" is a polarity, not a kind; Checkpoints are a different lifecycle), fields that apply across kinds (scope, expiry, anchors, provenance, strength), ways to stop memory swelling, and open questions for them.
- I wrote no code.

**Files changed:** `.worklog/2026-12-04T112607Z-brainstorm-memory-design.md` (this entry)

**Where it stands:** brainstorming — waiting for their reactions to the storage format and the kinds.
