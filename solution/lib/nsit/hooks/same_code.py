"""Flakes by fact (docs/rnd/same-code-flakes.md): a command that failed and later passed on the
same code is nondeterministic, whatever anyone thinks of it.

- A Bash command fails (or prints a non-zero exit code itself): its bare form is remembered with
  the code fingerprint (io.git.code_fingerprint: HEAD, the diff, untracked files).
- The same command passes later, not piped: on the same fingerprint, that's a sighting for the
  suspicions ledger, added without asking Claude; on a different one, the failure was fixed and
  is forgotten.
Only commands that failed before are fingerprinted on a pass, so ordinary runs cost nothing.
Setting `suspicions.same_code = "off"` turns it off. A damaged table is left alone here and
reported at SessionStart. A command that may hold a secret is never stored.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from nsit.core import suspicions
from nsit.core.failures import bare
from nsit.core.secrets import Scanner
from nsit.io import clock, git
from nsit.io import failed_runs as runs_file
from nsit.io import suspicions as ledger_file

if TYPE_CHECKING:
    from pathlib import Path

    from nsit.hooks.runner import HookContext


def failed(ctx: HookContext, command: str) -> None:
    """Remember the failure with the code it failed on (the newest `commands_watched`). A
    command that may hold a secret is never stored: nobody reviews these lines."""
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

    try:
        runs_file.change(folder, remember, ctx.settings.state.lock_timeout_s)
    except suspicions.Unreadable:
        return


def passed(ctx: HookContext, command: str) -> bool:
    """True if this pass is a sighting: the command failed before on this same code."""
    folder = _folder(ctx)
    key = bare(command)
    if folder is None or suspicions.is_pipeline(command):
        return False
    try:
        if key not in runs_file.load(folder):
            return False
        before: list[str] = []
        runs_file.change(
            folder, lambda runs: _taken(runs, key, before), ctx.settings.state.lock_timeout_s
        )
        if not before or before[0] != _fingerprint(ctx):
            return False  # the code changed in between: a fix, not a flake
        stamp = f"{clock.now_utc():%Y-%m-%dT%H:%M:%SZ}"
        report = suspicions.same_code_report(key)
        ledger_file.change(
            folder,
            lambda old: suspicions.seen(old, report, stamp, ctx.settings.suspicions)[0],
            ctx.settings.state.lock_timeout_s,
        )
    except suspicions.Unreadable:
        return False
    return True


def _taken(runs: runs_file.Runs, key: str, into: list[str]) -> runs_file.Runs:
    if key in runs:
        into.append(runs.pop(key))
    return runs


def _folder(ctx: HookContext) -> Path | None:
    return ctx.state_dir if ctx.settings.suspicions.same_code == "on" else None


def _fingerprint(ctx: HookContext) -> str | None:
    return git.code_fingerprint(
        ctx.root, ctx.settings.git.timeout_s, ctx.settings.git.fingerprint_untracked_max
    )
