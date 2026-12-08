# Context size

How much of Claude's context the plugin can take, measured with `scripts/context-size` at every
merge to `main` (CLAUDE.md, "How to work here", item 7). Words, unless marked.

- **Always loaded:** skill descriptions, the session-start limit (tokens), the principle budget (entries).
- **On use:** each skill body. `mem` is the one that grew (947 words at first; see `consolidation-review.md`, section 4); `tests/test_skills.py` caps it at 3,000 (3,550 until 0.15.9).
- **Messages:** the hook and CLI messages Claude reads (string literals in `core/texts.py`, docstrings left out).

Rule: what is always loaded doesn't grow without a reason in the merge message. A skill body or the
messages growing by more than 5% since the last row needs the same, or a trim first.

| Merge | Version | Descriptions | Session start | Principles | mem | gotchas | principles | mem-haiku | Messages |
|---|---|---|---|---|---|---|---|---|---|
| before consolidation (trials/16-java-loop-8) | 0.15.5 | 126 | 1500 | 10 | 3630 | 96 | 75 | 113 | 3397 |
| consolidate/01-shell-chains | 0.15.6 | 126 | 1500 | 10 | 3630 | 96 | 75 | 113 | 3397 |
| consolidate/02-replace-flags | 0.15.7 | 126 | 1500 | 10 | 3504 | 96 | 75 | 113 | 3428 |
| consolidate/03-secret-gate | 0.15.8 | 126 | 1500 | 10 | 3504 | 96 | 75 | 113 | 3428 |
| process/consolidation-check | 0.15.8 | 126 | 1500 | 10 | 3504 | 96 | 75 | 113 | 3428 |
| consolidate/04-context-trim | 0.15.9 | 126 | 1500 | 10 | 2901 | 96 | 75 | 113 | 3364 |
| trials/17-node-loop-9 | 0.15.10 | 126 | 1500 | 10 | 2901 | 96 | 75 | 113 | 3364 |
| trials/18-python-loop-10 | 0.15.11 | 126 | 1500 | 10 | 2901 | 96 | 75 | 113 | 3391 |
| consolidate/05-quoted-args | 0.15.12 | 126 | 1500 | 10 | 2901 | 96 | 75 | 113 | 3391 |
| trials/19-java-loop-11 | 0.15.13 | 126 | 1500 | 10 | 2930 | 96 | 75 | 113 | 3391 |
| consolidate/06-quoted-fixes | 0.15.14 | 126 | 1500 | 10 | 2930 | 96 | 75 | 113 | 3391 |
| consolidate/07-block-gaps | 0.15.15 | 126 | 1500 | 10 | 2930 | 96 | 75 | 113 | 3391 |
| gotchas/03-count-mem-chains | 0.15.16 | 126 | 1500 | 10 | 2930 | 96 | 75 | 113 | 3391 |
| gotchas/04-failures-mem-chains | 0.15.17 | 126 | 1500 | 10 | 2930 | 96 | 75 | 113 | 3391 |
| handin/03-leftover-block | 0.15.18 | 126 | 1500 | 10 | 2930 | 96 | 75 | 113 | 3391 |
| handin/04-demo-project | 0.15.18 | 126 | 1500 | 10 | 2930 | 96 | 75 | 113 | 3391 |
| handin/05-demo-lifecycle | 0.15.18 | 126 | 1500 | 10 | 2930 | 96 | 75 | 113 | 3391 |
