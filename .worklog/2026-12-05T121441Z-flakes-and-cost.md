# Are uncaught flakes desired? How was cost calculated?

**Their words:**

> flakes not reaching the ledger - 0 on every model. If we assume flakes are just random transient errors and not idicators of deeper failure, this is the desired behaviour, isn't it?
>
> How did you calculate the cost?

**What I did:** I answered both. On flakes: it's desired for truly random blips, but our fixtures' flakes are repeatable races (a fixed wait against a slower fill), and those are what the ledger is for; we never tested a truly random blip. On cost: it comes from the `total_cost_usd` field that `claude -p --output-format json` reports per session, summed per run, which is Claude Code's estimate from token use at API prices, not what a subscription bills. I checked one result file to confirm the field and its token breakdown. I changed no code.

**Files changed:** none (this entry only).

**Where it stands:** a discussion; the review pass is next unless they say otherwise.
