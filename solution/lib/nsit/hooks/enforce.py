"""Stopping a rule being broken again (docs/design-notes.md, section 7; plan: enforce/01).

- Broken: a command matching a command rule runs after Claude was told the rule this session
  (in the session-start index, or in full before an earlier command). Counted once per session
  in the local stats: what matters is the same mistake coming back across sessions. A rule
  with strength = "note" is never broken this way: its command is right to run.
- Offer: every `enforce.breaks_before_block_offer` breaks, Claude is asked to offer the person a
  hard block for that rule. Only the person can say yes (`mem replace` with strength = "block").
- Block: a rule with strength = "block" refuses a matching call in PreToolUse (`deny`), with the
  rule as the reason for Claude and a short notice for the person. Commands match the command
  rule; file edits match the rule's paths, or its content pattern against the new text only.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Sequence

from nsit.core import match, texts
from nsit.core.model import Entry, Strength
from nsit.hooks.common import key
from nsit.io import clock, session, stats

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext


def deny(ctx: HookContext, blocks: Sequence[Entry]) -> dict[str, Any]:
    """Refuse the call. Each refused attempt also counts as a break (once per session)."""
    broken(ctx, blocks)
    return refuse(texts.blocked(blocks), texts.blocked_notice([e.id for e in blocks]))


def refuse(reason: str, notice: str) -> dict[str, Any]:
    """Refuse a call for a reason other than a rule (protecting the plugin's own guarantees)."""
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        },
        "systemMessage": notice,
    }


def command_breaks(ctx: HookContext, matched: Sequence[Entry], command: str) -> list[str]:
    """Count the matched command rules Claude was already told about as broken, unless the
    person wrote that command out in this turn's message (they asked for it; it's theirs to
    break). Returns the block offers due, as texts for Claude."""
    current = ctx.session
    if current is None or not matched:
        return []
    data = current.load()
    told = {str(i) for i in (data.get(session.SHOWN) or []) + (data.get(session.INDEXED) or [])}
    written = [str(w) for w in data.get(session.WRITTEN) or []]
    return broken(
        ctx,
        [
            e
            for e in matched
            if key(e) in told
            and e.strength in COUNTED
            and not match.requested(e.command_pattern(), command, written)
        ],
    )


# Strengths whose matching command counts as a break. A "note" rule's command is the right one
# to run, with something to know first (the asan preset needs its runtime packages), so running
# it again breaks nothing; a block rule's attempts are counted by deny() instead.
COUNTED = frozenset({Strength.REMIND, Strength.CHECK})


def broken(ctx: HookContext, entries: Sequence[Entry]) -> list[str]:
    """Record the entries as broken (once per session each); the block offers now due."""
    current = ctx.session
    if current is None or not entries:
        return []
    fresh = current.add(session.BROKEN, [key(e) for e in entries])
    if not fresh:
        return []
    stats.record(current.state_dir, fresh, stats.BROKEN, clock.now_utc(), current.lock_timeout_s)
    counts = stats.load(current.state_dir)
    every = ctx.settings.enforce.breaks_before_block_offer
    offers = []
    for entry in entries:
        times = counts.get(key(entry), {}).get(stats.BROKEN, 0)
        due = key(entry) in fresh and isinstance(times, int) and times % every == 0
        if due and entry.strength is not Strength.BLOCK:
            offers.append(texts.block_offer(entry, times))
    return offers
