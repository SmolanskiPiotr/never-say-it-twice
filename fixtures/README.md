# Fixtures

- `demo-app/`: Bookshelf, a small C# app of our own for scenario tests and the demo. Its files are the state of `main`.
- `py-app/`, `node-app/`, `rust-app/`, `godot-app/`: one small app per stack, each with a real quirk of that stack (see each one's README). `scripts/make-stack-fixture <py|node|rust|godot> [folder]` makes a fresh repo of one.
- `redesign/`: files that replace their `demo-app/` counterparts on the `redesign` branch.
- `unitly/`: Unitly, a small .NET unit converter, the project the demo video is recorded on ([docs/demo-script.md](../docs/demo-script.md)). `unitly-json-output/` holds the file its `json-output` branch adds. `scripts/make-demo <folder>` makes a fresh repo of it, with two rules already in its memory.

Never use these in place: `scripts/make-fixture [folder]` copies them into a new git repo with a short history, so every scenario starts clean.
