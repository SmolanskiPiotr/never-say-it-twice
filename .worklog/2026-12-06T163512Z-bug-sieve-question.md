# Are the trial bugs broken logic or catch failures?

**Their words:**

> the bugs being found - are they bugs in terms of broken logic, or are they catch failures? We can't hope to catch everything always, so I'm wondering on the sieve we are using

**What I did:** I listed every bug the loop runs filed (runs 1–11) and sorted them into three kinds:
- **Broken logic:** the code does the wrong thing for a given input.
- **Steering misses:** Claude did the wrong thing with the plugin's text.
- **Catch failures:** something worth learning wasn't noticed.

None of the loop's filed bugs is a catch failure. Those always went to follow-ups, and recall has never been measured. I proposed a written sieve for the trial protocol.

**Files changed:** this entry only.

**Where it stands:** waiting for them to decide whether to adopt the sieve.
