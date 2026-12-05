# Clarify the unattended trial loop before starting it

**Their words:**

> I am not going to be here for a time, you will run headless.
>
> Repeat the loop: 
>
> 1. Spawn a new project in a subsession. You can use one of the previous three stacks
> 2. Run it, record bugs
> 3. Fix bugs, still in the subsession
> 4. Merge to main
> 5. Repeat, sitching the stack, step 1
>
>
> Repeat this loop until three consecutive runs surface no bugs
>
> Confirm if this needs clarification

**What I did:** I read the handover, the last work-log entry and the branch state. The Node trial session has finished: its fixes are committed on `trials/08-node-fixes` (0.13.1) but not merged to `main`, and no side session is still running. I started nothing. Instead I listed the points I want settled before running unattended, each with a default I'll use if they say go.

**Files changed:** this entry only.

**Where it stands:** waiting for them to confirm the defaults or change them.
