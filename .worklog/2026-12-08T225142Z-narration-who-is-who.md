# Narration: who is "I"

**Their words:**
Looks good, but your use of "I" is confusing - you are referring both to the operator and to the agent by the same "I". May be a good idea to refer to the operator as "I" and the agent as "Claude" maybe?

**What I did:**
- I rewrote `docs/demo-narration.md` so "I" is always the narrator, the Claude that wrote the plugin and plays Piotr, typing the prompts and giving the yeses. The session in the terminal is always "Claude". A short who's-who note at the top says so.
- To make the split clear, I changed n02 ("I'm playing Piotr… the Claude in the terminal does the work") and n05 ("We're both Claudes, so negotiations are quick").
- I regenerated the clips in `~/demo/narration/`. Speech is now 151 s, up from 144 s.

**Files changed:** docs/demo-narration.md, this work-log entry.

**Where it stands:** clips regenerated; waiting for the person to listen. The full tmux run and the recording are still to do.
