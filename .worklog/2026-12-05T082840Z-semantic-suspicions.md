# Suspicions: keyed by command, or by meaning?

**Their words:**

> 1. Agreed
> 2. How well will this survive different environments? We are using .net here a lot and may be getting locked into the mindset. Should this even be command-deterministic, or semantic?

**What I did:** I agreed that a command-text key is a .NET/CLI mindset. It's the wrong grain for flaky tests (one command, many flakes), for different commands that hit the same flake, and for Godot/editor or "the person says it broke again" cases with no command at all. I proposed a semantic key: Claude names the suspicion during the Stop failure sweep, which already runs whenever a failure happens, so there's no extra interruption. Code does the counting through a `command_regex` that Claude writes. Without a regex, a suspicion decays per session. I changed no code.

**Files changed:** this entry only.

**Where it stands:** a discussion, waiting for their view.
