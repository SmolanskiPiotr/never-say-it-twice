**Their words:**

> 1. Would using the accursed node resolve all these problems?
> 2. This looks fragile. Files can slip outside of an index, they may be backed up or copied en masse and make their ways into backup storage where they have no place really, human can rename a code file not noticing the sidecar. Discuss
> 3. I concur
> 4. I concur

**What I did:**

- I answered on Node: it doesn't help. It has no YAML or TOML in its standard library either, Claude Code's native install doesn't guarantee Node is present, and a bundled JS file is close to "obfuscated" under the plain-code rule. I suggested vendoring small pure-Python libraries instead.
- I discussed the fragility concerns with one file per entry: the entries live in one folder rather than beside the code, the index is generated rather than stored, stray copies are caught by id, and a renamed code file breaks an anchor, which is the staleness signal and can follow git renames. I set that against the alternative of one file per kind and asked them to choose.
- I added the agreed points to `docs/design-notes.md`: provenance fields, the CLAUDE.md managed block, and why not Node.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T113832Z-node-and-storage-fragility.md` (this entry)

**Where it stands:** brainstorming — waiting for their choice between one file per entry and one file per kind.
