"""The hooks' side of the suspicions ledger (core/suspicions.py, io/suspicions.py).

- SessionStart (a new session, not a resume): suspicions no command can count down lose 1; a
  damaged ledger is reported to the person, once per session start.
- PostToolUse, a Bash command that succeeded: each suspicion it matches loses 1, unless it is the
  identical rerun of a command that failed this turn (that one is a sighting, not a clean run).
- Stop: the failure sweep gets the ledger index when a failure passed on an identical rerun or
  matches a suspicion; and at most once per session, a suspicion over its threshold is raised,
  also on the Stop right after Claude recorded the sighting that took it over.
Hooks never stop for the ledger: a damaged file is never rewritten, the feature skips it, and
the person is told at each SessionStart and, the first time a hook finds it, once per session.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Mapping, Sequence

from nsit.core import failures, suspicions, texts
from nsit.core.suspicions import Suspicion
from nsit.io import failed_runs as runs_file
from nsit.io import session
from nsit.io import suspicions as ledger_file

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext

NEW_SESSION = "startup"  # SessionStart sources that begin a session (not resume/clear/compact)


def at_session_start(ctx: HookContext) -> str | None:
    """Count a new session down; the message for the person if the ledger can't be read."""
    if ctx.state_dir is None:
        return None
    try:
        if ctx.payload.get("source") == NEW_SESSION:
            ledger_file.change(
                ctx.state_dir, suspicions.session_started, ctx.settings.state.lock_timeout_s
            )
        else:
            ledger_file.load(ctx.state_dir)
        runs_file.load(ctx.state_dir)
    except suspicions.Unreadable as exc:
        _mark_reported(ctx, exc)
        return texts.suspicions_unreadable(exc.file, str(exc))
    return None


def guarded(ctx: HookContext, work: Callable[[], object]) -> str:
    """Run `work`; if it finds a damaged ledger file, the notice for the person (once per session
    per file), else ""."""
    try:
        work()
    except suspicions.Unreadable as exc:
        return damaged(ctx, exc)
    return ""


def damaged(ctx: HookContext, exc: suspicions.Unreadable) -> str:
    """The notice for a damaged ledger file, the first time this session; "" after that."""
    return texts.suspicions_unreadable(exc.file, str(exc)) if _mark_reported(ctx, exc) else ""


def _mark_reported(ctx: HookContext, exc: suspicions.Unreadable) -> bool:
    current = ctx.session
    return current is None or bool(current.add(session.REPORTED, [f"damaged:{exc.file}"]))


def after_success(ctx: HookContext, command: str, records: Sequence[Mapping[str, Any]]) -> None:
    """A clean run counts down the suspicions it matches. Raises suspicions.Unreadable."""
    if ctx.state_dir is None or _is_rerun(command, records):
        return
    if not any(s.matches(command) for s in ledger_file.load(ctx.state_dir)):
        return  # nothing to count: no locked write
    ledger_file.change(
        ctx.state_dir,
        lambda old: suspicions.clean_run(old, command),
        ctx.settings.state.lock_timeout_s,
    )


def at_stop(ctx: HookContext, records: Sequence[Mapping[str, Any]]) -> tuple[str, str]:
    """(text for the failure sweep, text raising one suspicion); "" where there is nothing.
    Raises suspicions.Unreadable."""
    current = ctx.session
    if ctx.state_dir is None or current is None:
        return "", ""
    ledger = ledger_file.load(ctx.state_dir)
    related = [r for r in records if r.get("rerun_passed") or _matching(ledger, r)]
    sweep = texts.suspicion_sweep(ledger, ctx.settings.suspicions.raise_at) if related else ""
    return sweep, _raise(ctx, ledger)


def raise_due(ctx: HookContext) -> str:
    """The raise text for a suspicion over its threshold, once per session; "" otherwise.
    Raises suspicions.Unreadable."""
    if ctx.state_dir is None:
        return ""
    return _raise(ctx, ledger_file.load(ctx.state_dir))


def _raise(ctx: HookContext, ledger: Sequence[Suspicion]) -> str:
    current = ctx.session
    limits = ctx.settings.suspicions
    if current is None or limits.questions != "on" or current.load().get(session.SUSPICION_RAISED):
        return ""
    due = suspicions.due(ledger, limits)
    if due is None:
        return ""
    current.put(session.SUSPICION_RAISED, due.id)
    return texts.suspicion_raise(due)


def _is_rerun(command: str, records: Sequence[Mapping[str, Any]]) -> bool:
    return any(failures.bare(str(r.get("command"))) == failures.bare(command) for r in records)


def _matching(ledger: Sequence[Suspicion], record: Mapping[str, Any]) -> bool:
    command = record.get("command")
    return isinstance(command, str) and any(s.matches(command) for s in ledger)
