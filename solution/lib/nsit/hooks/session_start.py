"""SessionStart: give Claude the digest, and tell the person what needs their attention.

- Claude gets (as additionalContext): every principle in full, an index of task rules, and short
  notices, within the session-start token budget (core/select.py).
- The person gets (as a systemMessage) only what needs them: an entry that looks like it holds a
  secret (it is left out of the digest), settings that couldn't be used, and hook failures since
  the last session start.
- Old session files are cleaned up.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from nsit.commands import load_settings
from nsit.core import texts
from nsit.core.model import Kind
from nsit.core.problems import Severity
from nsit.core.select import digest
from nsit.hooks import common
from nsit.io import session

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext


def handle(ctx: HookContext) -> dict[str, Any]:
    loaded = common.load(ctx)
    entries, secret_ids = loaded.entries, loaded.secrets

    notices = []
    broken = len(
        {
            (kf.kind, p.where)
            for kf in loaded.kind_files
            for p in kf.problems
            if p.severity is Severity.ERROR
        }
    )
    if broken:
        notices.append(texts.entries_with_errors(broken))

    messages = []
    if secret_ids:
        messages.append(texts.secret_in_store(sorted(secret_ids.values())))
    _, settings_problems = load_settings(ctx.root)
    if settings_problems:
        messages.append(texts.settings_problems_short(len(settings_problems)))
    if ctx.state_dir is not None:
        lock_s = ctx.settings.state.lock_timeout_s
        failures = session.new_error_lines(ctx.state_dir, lock_s)
        if failures:
            messages.append(texts.failures_since_last_time(len(failures), ctx.state_dir))
        session.remove_old(ctx.state_dir, ctx.settings.state.session_retention_days, time.time())
        shown = [e.id for e in entries if e.kind is Kind.PRINCIPLE]
        session.add_all(ctx.state_dir, ctx.session_id, session.SHOWN, shown, lock_s)

    answer: dict[str, Any] = {}
    text = digest(entries, notices, ctx.settings)
    if text:
        answer["hookSpecificOutput"] = {"hookEventName": "SessionStart", "additionalContext": text}
    if messages:
        answer["systemMessage"] = "\n".join(messages)
    return answer
