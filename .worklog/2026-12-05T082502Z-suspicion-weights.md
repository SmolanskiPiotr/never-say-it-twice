# Suspicions: a weighted ledger, and not spamming

**Their words:**

> In general yes, but now with the question spam. Someone who casts javascript spells (I won't call that "programming") is absolutely used to everything falling apart for non-discernible reason and spamming him about every failure will lead him to turn off the plugin. Let's keep a boounded ledger. Hard limit on size, small index, append/replace on datetime + occurences, remove on runs without occurence
>
> Another way would be to enter something with a weight. Say you add a suspicion with weight 10, every run without this failure is -1, every run with the failure is +1, you escalate on some bounds
>
> Or you may have a better idea
>
> Thoughts?

**What I did:** I looked at the weight idea. A symmetric +1/-1 only escalates a failure rate above 50%, so a 1-in-4 race would decay away. I proposed an asymmetric score instead: +k for a flake and -1 for a clean run, so k sets the rarest flake worth catching. The counts are kept for a readable message. I added anti-spam rules (at most one question per session, a quiet setting) and pointed out the pipe trap: a piped run must not count as clean. I changed no code.

**Files changed:** this entry only.

**Where it stands:** a discussion, waiting for their view on the asymmetric score.
