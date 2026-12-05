"""Stop: one sweep at the end of a turn, at most once (docs/design-notes.md, "Trigger model").

It asks Claude, before finishing, about what this turn left that may be worth keeping:
- a rule the person may have stated (the capture flag, see capture.py);
- commands that failed, with what ran successfully after them (see failures.py). Only failures
  with something after them are asked about: without a fix there is nothing to learn yet;
- at the `long_turns` and `all_turns` sweep levels, a turn without such failures gets one narrow
  question: did Claude confirm a lasting cause in the environment this turn (see turns.py);
- the suspicions ledger: its index when a failure may be intermittent, and at most once per
  session a suspicion over its threshold, for Claude to ask the person about (see suspects.py).
Both are taken from the session file, so each is asked about once. `stop_hook_active` (Claude
Code's own loop guard) makes sure the turn is blocked at most once.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from nsit.core import suspicions, texts
from nsit.hooks import suspects, turns
from nsit.io import session

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext


def handle(ctx: HookContext) -> dict[str, Any]:
    current = ctx.session
    if current is None:
        return {}
    calls = turns.taken(ctx)  # taken every Stop, so a count never runs on into the next turn
    if ctx.payload.get("stop_hook_active"):
        # Claude is finishing what an earlier block asked; a sighting it just recorded may have
        # taken a suspicion over its threshold. At most one raise per session ends any loop.
        try:
            raised = suspects.raise_due(ctx)
        except suspicions.Unreadable as exc:
            return _told(suspects.damaged(ctx, exc))
        return {"decision": "block", "reason": raised} if raised else {}
    words = current.take(session.CAPTURE)
    records = current.take(session.FAILURES)
    learnable = [r for r in records or [] if isinstance(r, dict) and r.get("after")]
    parts = []
    if words:
        parts.append(texts.capture_sweep(words))
    notice = ""
    try:
        about_suspicions, raised = suspects.at_stop(ctx, learnable)
    except suspicions.Unreadable as exc:
        about_suspicions, raised, notice = "", "", suspects.damaged(ctx, exc)
    if learnable:
        parts.append(texts.failure_sweep(learnable, ctx.settings.failures.sweep_output_lines))
        if about_suspicions:
            parts.append(about_suspicions)
    elif turns.wants_gotcha_question(ctx.settings.gotchas, calls):
        parts.append(texts.gotcha_sweep())
    if raised:
        parts.append(raised)
    answer = {"decision": "block", "reason": "\n\n".join(parts)} if parts else {}
    return {**answer, **_told(notice)}


def _told(notice: str) -> dict[str, Any]:
    return {"systemMessage": notice} if notice else {}
