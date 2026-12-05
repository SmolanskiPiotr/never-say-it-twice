# Gotcha: the person's definition

**Their words:**

> for me a gotcha is an unexpected or not obvious but deterministic quirk of the environment. You expect something to work, but it doesn't. For example the environment has a post - compilation run that will throw a wobbler on perfectly legitimate #IF DEBUG, so those have to be avoided. In Godot a gotcha may be the fact that Godot runs nodes bottom-up and a child node cannot detect and execute logic on parent node in initialization. All of those can be discovered semantically, by agent itself, you can't hard-rule that

**What I did:** I went through what their definition means for the design. It makes two changes: Claude writes the definition down and proposes a gotcha in the flow of work, and the Stop sweep only nudges, it doesn't decide. I recommended that plan and asked whether to go ahead. I changed no code.

**Files changed:** this entry only.

**Where it stands:** waiting for them to approve the plan.
