---
name: mem-haiku
description: Write a haiku from this project's agreed rules (never-say-it-twice). Just for fun. Read-only.
disable-model-invocation: true
allowed-tools: Bash(mem:*)
---

Run `mem list --full`. Pick the rule that best sums up how this team works (or, if `$ARGUMENTS`
names a rule id or a topic, that one) and write one haiku about it: three lines of 5, 7 and 5
syllables, plain words, no title.

Below it, in one short line, name the rule it came from: `— <id>: <the rule>`.

If there are no rules yet, write a haiku about an empty memory, and mention that rules are
recorded with `/mem`. Don't change anything, and don't run any other command.
