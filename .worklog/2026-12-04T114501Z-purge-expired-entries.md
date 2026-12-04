**Their words:**

> * Add at the end: accepted
> * stable ids: accepted
> * is there any utility in keeping expired entries? I don't see any, but maybe you do? Otherwise I'd just purge them with holy fire
> * accepted

**What I did:**

- I recorded the accepted points (add at the end, stable ids, history command) in `docs/design-notes.md`.
- I answered the question about expired entries: an archive adds nothing that git doesn't already keep. The one real use is not learning a deliberately retired rule again, so I proposed purging, with a one-line `replaces` note kept on the entry that replaced it. That's in the notes, marked pending their OK.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T114501Z-purge-expired-entries.md` (this entry)

**Where it stands:** brainstorming — waiting for their OK on the `replaces` note.
