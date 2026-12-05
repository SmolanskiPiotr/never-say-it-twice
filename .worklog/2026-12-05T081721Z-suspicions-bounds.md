# Suspicions: how to bound them, and why not investigate at once

**Their words:**

> holding a memory of suspicions sounds like a better solution long term, but only if we keep a hard guard on it balooning. Transient, but not datetime-bound (a run may happen once a week or there may be a long lull in development). 
>
> It's a hard one really. We can't just store there every failure, this will become pointless and useless very quickly. At the same time if suspicions land there, why were they not just investigated? Thinking out loud here

**What I did:** I worked through it with them and proposed a shape:
- Admit only "failed, then passed when rerun identically with no edits in between".
- Let suspicions decay by clean runs of the same command, not by time.
- Keep a hard cap from settings.
- Raise a suspicion at a threshold that sits behind the person's say-so, with dismissal remembered.
- Answer "why not investigate now?": one flake isn't evidence. I changed no code.

**Files changed:** this entry only.

**Where it stands:** a discussion, waiting to hear whether the shape is right.
