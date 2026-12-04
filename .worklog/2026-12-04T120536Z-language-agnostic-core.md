**Their words:**

> No c# or godot parser, what I'm talking about is different platforms and different languages using different semantic domains and structures. We have to retain utility whether it's writing c# or terraform script or some old XAML UI.

**What I did:**

- I agreed and set out the principle: the plugin core knows only paths, text, commands and exit codes. Claude's knowledge of the language is used once, when a rule is written, to turn the rule into the cheapest deterministic trigger (glob, then regex, then check command); at run time the scripts only match text.
- I gave examples in C#, Terraform and XAML, explained the fallback to a soft task scope, and proposed treating "a trigger that matches zero files" as a language-agnostic staleness signal.
- I recorded this as decided in `docs/design-notes.md`.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T120536Z-language-agnostic-core.md` (this entry)

**Where it stands:** brainstorming — waiting for their next topic.
