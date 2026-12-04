**Their words:**

> 1. I concur. No redaction, it's fragile and recording a misinterpreted rule in a garbled way is a tripmine that may stink up the whole store. I'd rather not have anything recorded at all. Emit a message to the chat maybe? What do you think?
> 2. I concur. We may make this list extensible in the later development, but it's fine for now.
> 3. when -> whenUtc. Each time you store any timestamp always store utc and always mark clearly that it's utc. The rest looks good
> 4. I dislike the proliferation of magic numbers we have here. 10 principles, 40 entries, this is hardcoded and may ill apply between different projects. What about having a separate category, MemorySettings where these rules are encoded and the user may modify them?
> 5. I concur
> 6. /mem would be the only command for the user?
> 7. I concur
> 8. No, once we finish planning I will move this to a Fedora box

**What I did:**

- I updated `docs/design-notes.md` and marked the gap resolutions agreed:
  - a secret match refuses the write, with a chat message that never repeats the value and no override;
  - UTC timestamps named `*_utc` ending in `Z`; I suggested `when_utc` rather than `whenUtc` to follow TOML's snake_case;
  - limits move into `.memory/settings.toml` as configuration rather than a memory kind, with built-in defaults, and secret patterns can only be added;
  - `/mem` is the only user command, with plain language handled by a skill;
  - Fedora instead of WSL.
- I answered their questions in the chat.

**Files changed:** `docs/design-notes.md`, `.worklog/2026-12-04T122025Z-gaps-agreed-settings-utc.md` (this entry)

**Where it stands:** design gaps settled; waiting for them to move to planning (on the Fedora machine) or raise anything else.
