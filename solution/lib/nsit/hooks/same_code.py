"""Flakes by fact (docs/rnd/same-code-flakes.md): a command that failed and later passed on the
same code is nondeterministic, whatever anyone thinks of it.

- A Bash command fails (or prints a non-zero exit code itself): its bare form is remembered with
  the code fingerprint (io.git.code_fingerprint: HEAD, the diff, untracked files).
- The same command passes later, not piped: on the same fingerprint, that's a sighting for the
  suspicions ledger, added without asking Claude; on a different one, the failure was fixed and
  is forgotten. The pass is fingerprinted as the code was just before it ran (PreToolUse, kept
  in session state by `tool_use_id`): the fingerprint names ignored files, and the passing run
  may write its own build output, which is not a change made in between (docs/trials/
  node-light.md, Bug 1).
Only commands that failed before are fingerprinted, so ordinary runs cost nothing.
Setting `suspicions.same_code = "off"` turns it off. A damaged table is never rewritten: both
functions raise suspicions.Unreadable, and the hook tells the person (suspects.guarded). A command
that may hold a secret is never stored.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from nsit.core import suspicions
from nsit.core.failures import bare
from nsit.core.secrets import Scanner
from nsit.hooks import common
from nsit.io import clock, git
from nsit.io import failed_runs as runs_file
from nsit.io import suspicions as ledger_file

if TYPE_CHECKING:
    from pathlib import Path

    from nsit.hooks.runner import HookContext

BEFORE = "same_code_before"  # session key: tool_use_id -> the fingerprint just before that call


def failed(ctx: HookContext, command: str) -> None:
    """Remember the failure with the code it failed on (the newest `commands_watched`). A
    command that may hold a secret is never stored: nobody reviews these lines."""
    _take_before(ctx)  # the code it failed on is the code after it ran
    folder = _folder(ctx)
    if folder is not None and Scanner(ctx.settings.secrets.extra_patterns).scan_text(
        command, "command"
    ):
        return
    fingerprint = _fingerprint(ctx) if folder else None
    if folder is None or fingerprint is None:
        return
    key, kept = bare(command), ctx.settings.suspicions.commands_watched

    def remember(runs: runs_file.Runs) -> runs_file.Runs:
        runs.pop(key, None)
        runs[key] = fingerprint  # newest last: dicts keep insertion order
        return dict(list(runs.items())[-kept:])

    runs_file.change(folder, remember, ctx.settings.state.lock_timeout_s)


def before(ctx: HookContext, command: str) -> None:
    """PreToolUse, for a Bash call that will run: if the command failed before, note the
    fingerprint of the code it is about to run on. A damaged table is left for PostToolUse to
    report (`passed` or `failed` reads it again)."""
    folder = _folder(ctx)
    if folder is None or suspicions.is_pipeline(command):
        return
    try:
        watched = bare(command) in runs_file.load(folder)
    except suspicions.Unreadable:
        return
    if watched:
        common.note_call(ctx, BEFORE, _fingerprint(ctx))


def passed(ctx: HookContext, command: str) -> bool:
    """True if this pass is a sighting: the command failed before on this same code."""
    noted, was_noted = _take_before(ctx)
    folder = _folder(ctx)
    key = bare(command)
    if folder is None or suspicions.is_pipeline(command):
        return False
    if key not in runs_file.load(folder):
        return False
    now = noted if was_noted else _fingerprint(ctx)
    if now is None:
        return False  # unknown, not changed: keep the failure for a later comparison
    stored: list[str] = []
    runs_file.change(
        folder, lambda runs: _taken(runs, key, stored), ctx.settings.state.lock_timeout_s
    )
    if not stored or stored[0] != now:
        return False  # the code changed in between: a fix, not a flake
    stamp = f"{clock.now_utc():%Y-%m-%dT%H:%M:%SZ}"
    report = suspicions.same_code_report(key)
    ledger_file.change(
        folder,
        lambda old: suspicions.seen(old, report, stamp, ctx.settings.suspicions)[0],
        ctx.settings.state.lock_timeout_s,
    )
    return True


def _taken(runs: runs_file.Runs, key: str, into: list[str]) -> runs_file.Runs:
    if key in runs:
        into.append(runs.pop(key))
    return runs


def _take_before(ctx: HookContext) -> tuple[str | None, bool]:
    """The fingerprint noted before this call, and whether one was noted; removed either way."""
    value, noted = common.take_call(ctx, BEFORE)
    return (value if isinstance(value, str) else None), noted


def _folder(ctx: HookContext) -> Path | None:
    return ctx.state_dir if ctx.settings.suspicions.same_code == "on" else None


def _fingerprint(ctx: HookContext) -> str | None:
    return git.code_fingerprint(
        ctx.root, ctx.settings.git.timeout_s, ctx.settings.git.fingerprint_untracked_max
    )
