**Their words:**

> what about more fuzzy hooks? Say I am extending a Node3D class in Godot which relies on partials everywhere and two such extensions are in different parts of the projects, but still extend the same class. I always want to ensure tree enter and tree exit are defined on extending any in-built Godot class. How would that trigger the rules?

**What I did:**

- I explained why a path scope fails here and proposed three kinds of scope: path, content (a regex over the edited file) and task (meaning).
- I showed that C# partials defeat a regex on one file, and proposed that rules like this be backed by a small project-owned check script that groups partials by class name and works out "built-in Godot class" as a base type not defined in the project. It runs after edits or at Stop and reports failures back to Claude.
- I asked whether the rule should also apply to classes extending them indirectly.
- I added a "Fuzzy scopes (draft)" section to `docs/design-notes.md`.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T120216Z-fuzzy-scopes-godot.md` (this entry)

**Where it stands:** brainstorming — waiting for their view on project-owned check scripts and whether the rule covers indirect inheritance.
