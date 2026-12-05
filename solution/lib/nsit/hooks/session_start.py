"""SessionStart: give Claude the digest, and tell the person what needs their attention.

- Claude gets (as additionalContext): every principle in full, an index of task rules, and short
  notices, within the session-start token budget (core/select.py).
- The person gets (as a systemMessage) only what needs them: an entry that looks like it holds a
  secret (it is left out of the digest), settings that couldn't be used, and hook failures since
  the last session start.
- Entries whose end condition is met (core/expiry.py) are left out, and Claude is told to propose
  removing them. Their keys go in the session file, so the other hooks leave them out too.
- Entries whose anchors or path globs match nothing tracked are flagged as stale (a content
  pattern never is: it often names the text the rule forbids).
- Old session files are cleaned up.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from nsit.commands import load_settings
from nsit.core import expiry, texts
from nsit.core.model import Entry, Kind
from nsit.core.problems import Severity
from nsit.core.select import digest, in_digest
from nsit.hooks import common, suspects
from nsit.io import clock, expiry_facts, session, trust
from nsit.io.store import MEMORY_DIR
from nsit.trust_command import command_for

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext


def handle(ctx: HookContext) -> dict[str, Any]:
    loaded = common.load(ctx, include_expired=True)
    facts = expiry_facts.gather(
        ctx.root, expiry.needs(loaded.entries), clock.now_utc(), ctx.settings
    )
    ended = [e for e in loaded.entries if expiry.verdict(e, facts) is expiry.State.EXPIRED]
    entries = [e for e in loaded.entries if e not in ended]
    if ctx.session is not None:
        ctx.session.add(session.SHOWN, [common.key(e) for e in entries if e.kind is Kind.PRINCIPLE])
        ctx.session.put(session.EXPIRED, [common.key(e) for e in ended])
        indexed = [
            common.key(e) for e in entries if in_digest(e) and e.command_pattern() is not None
        ]
        ctx.session.put(session.INDEXED, indexed)

    answer: dict[str, Any] = {}
    text = digest(entries, _notices(loaded, entries, ended, facts), ctx.settings)
    if text:
        answer["hookSpecificOutput"] = {"hookEventName": "SessionStart", "additionalContext": text}
    messages = _messages(ctx, loaded, entries)
    if messages:
        answer["systemMessage"] = "\n".join(messages)
    return answer


def _notices(
    loaded: common.Loaded, entries: list[Entry], ended: list[Entry], facts: expiry.Facts
) -> list[str]:
    """For Claude: expired and stale entries, and entries with errors."""
    notices = [texts.expired(e) for e in ended]
    for entry in entries:
        gone = expiry.stale(entry, facts)
        if gone:
            notices.append(texts.stale(entry, gone))
    for kf in loaded.kind_files:
        if not kf.readable:
            reason = "; ".join(p.message for p in kf.problems)
            notices.append(texts.file_unreadable(kf.kind.file_name, reason, kf.blocks_seen))
    broken = {
        (kf.kind, p.where)
        for kf in loaded.kind_files
        if kf.readable
        for p in kf.problems
        if p.severity is Severity.ERROR
    }
    if broken:
        notices.append(texts.entries_with_errors(len(broken)))
    return notices


def _messages(ctx: HookContext, loaded: common.Loaded, entries: list[Entry]) -> list[str]:
    """For the person: stored secrets, unusable settings, checks waiting for approval, and hook
    failures since last time."""
    messages = []
    unreadable = [
        f"{MEMORY_DIR}/{kf.kind.file_name}" for kf in loaded.kind_files if not kf.readable
    ]
    if unreadable:
        messages.append(texts.files_unreadable(unreadable))
    if loaded.secrets:
        messages.append(texts.secret_in_store(sorted(loaded.secrets.values())))
    _, settings_problems = load_settings(ctx.root)
    if settings_problems:
        messages.append(texts.settings_problems_short(len(settings_problems)))
    if ctx.state_dir is not None:
        waiting = [
            (c, s.value)
            for c in sorted({e.check for e in entries if e.check})
            if (s := trust.state_of(ctx.root, ctx.state_dir, c)) is not trust.State.TRUSTED
        ]
        if waiting:
            commands = [command_for(c) for c, _ in waiting]
            messages.append(texts.checks_need_approval(waiting, commands))
        failures = session.new_error_lines(ctx.state_dir, ctx.settings.state.lock_timeout_s)
        if failures:
            messages.append(texts.failures_since_last_time(len(failures), ctx.state_dir))
        session.remove_old(ctx.state_dir, ctx.settings.state.session_retention_days, time.time())
        ledger_problem = suspects.at_session_start(ctx)
        if ledger_problem:
            messages.append(ledger_problem)
    return messages
