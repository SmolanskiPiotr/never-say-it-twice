**Their words:**

> 1. Ok, let's go with that
> 2. I'm leaning towards one file per kind. This will also be more graceful if new kinds are introduced and for a human doing a diff on 1-2 files is way easier than doing it on 15 new memory entries.

**What I did:**

- I recorded both decisions in `docs/design-notes.md`: TOML with vendored `tomli`/`tomli_w` (Python 3.8+), and one file per kind in `.memory/`, with the costs we know about (conflicts when both branches append, per-rule history).
- I replied with the practical consequences of one file per kind: merge handling, keeping ids stable, how entries are ordered, and that expired entries need to leave the file so it stays short.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T114142Z-toml-one-file-per-kind.md` (this entry)

**Where it stands:** brainstorming — format and layout decided; waiting for their next topic.
