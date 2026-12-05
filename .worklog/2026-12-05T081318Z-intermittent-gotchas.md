# Gotcha: intermittent ones too

**Their words:**

> let's talk more. Because hard "deterministic" implies this will happen always. There are gotchas that are repeatable, but not certain. Eg you have two post-build steps that race. If step A wins, everything works well, if step B wins it all falls apart and step A wins 3/4 of the times. Not hard determinism, but a repeatable failure that still has to be detected

**What I did:** I changed the test: a gotcha has a lasting cause in the environment, whether it fails every time or only sometimes. I explained that intermittent gotchas look like flakes within one session, so spotting them may need cross-session memory of "failed, then passed when rerun unchanged". I laid out the options and asked which they want. I changed no code.

**Files changed:** this entry only.

**Where it stands:** a discussion, waiting for their choice.
