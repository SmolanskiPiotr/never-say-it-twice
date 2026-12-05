"""`mem suspect` and `mem suspicions`: the local ledger of intermittent failures.

Claude runs `mem suspect` without asking the person: the ledger is local to this machine, holds
no rules, and asks nothing until a suspicion's score reaches `suspicions.raise_at`
(core/suspicions.py). Every field is scanned for secrets first; any finding refuses the write,
since no one reviews these lines.
"""

from __future__ import annotations

import argparse
import functools
import re
from pathlib import Path

from nsit.commands import (
    EXIT_OK,
    EXIT_REFUSED,
    EXIT_USAGE,
    Context,
    Streams,
    open_context,
    read_entry,
)
from nsit.core import suspicions, texts
from nsit.core.secrets import Scanner
from nsit.core.suspicions import Suspicion
from nsit.core.validate import ID_PATTERN
from nsit.io import clock
from nsit.io import suspicions as ledger_file
from nsit.io.files import LockTimeout
from nsit.trust_command import state_dir_of

FIELDS = ("id", "text", "command_regex")


def suspect(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    """Note a suspicion (TOML on stdin), or settle one: `--dismiss <id>` or `--drop <id>`."""
    ctx, folder = _open(cwd, io)
    if ctx is None or folder is None:
        return EXIT_REFUSED
    limits = ctx.settings.suspicions
    if args.dismiss or args.drop:
        entry_id = args.dismiss or args.drop
        how = (
            functools.partial(suspicions.dismissed, entry_id=entry_id, limits=limits)
            if args.dismiss
            else functools.partial(suspicions.dropped, entry_id=entry_id)
        )
        code = _change(folder, how, ctx, io, must_exist=entry_id)
        if code == EXIT_OK:
            io.out.write(texts.suspicion_settled(entry_id, dropped=bool(args.drop)))
        return code
    fields, code = _read(ctx, io)
    if fields is None:
        return code
    stamp = f"{clock.now_utc():%Y-%m-%dT%H:%M:%SZ}"
    report = suspicions.Report(fields["id"], fields["text"], fields.get("command_regex"))

    def add(old: list[Suspicion]) -> list[Suspicion]:
        return suspicions.seen(old, report, stamp, limits)[0]

    code = _change(folder, add, ctx, io)
    if code == EXIT_OK:
        noted = next(s for s in ledger_file.load(folder) if s.id == report.id)
        io.out.write(texts.suspicion_noted(noted, limits.raise_at))
    return code


def list_them(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx, folder = _open(cwd, io)
    if ctx is None or folder is None:
        return EXIT_REFUSED
    try:
        ledger = ledger_file.load(folder)
    except suspicions.Unreadable as exc:
        io.err.write(texts.suspicions_unreadable(str(ledger_file.path(folder)), str(exc)))
        return EXIT_REFUSED
    io.out.write(texts.suspicions_list(ledger, ctx.settings.suspicions.raise_at))
    return EXIT_OK


def _open(cwd: Path, io: Streams) -> tuple[Context | None, Path | None]:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return None, None
    folder = state_dir_of(ctx)
    if folder is None:
        io.err.write(texts.suspicions_no_state())
    return ctx, folder


def _read(ctx: Context, io: Streams) -> tuple[dict[str, str] | None, int]:
    raw, problem = read_entry(io.stdin)
    if raw is None:
        io.err.write(texts.bad_input(problem))
        return None, EXIT_USAGE
    if set(raw) - set(FIELDS) or not all(isinstance(raw.get(f), str) for f in ("id", "text")):
        io.err.write(
            texts.bad_input("give id and text, and optionally command_regex; nothing else")
        )
        return None, EXIT_USAGE
    if Scanner(ctx.settings.secrets.extra_patterns).scan(raw):
        io.err.write(texts.suspicion_secret())
        return None, EXIT_REFUSED
    problems = _problems(raw, ctx)
    if problems:
        io.err.write(texts.bad_input("; ".join(problems)))
        return None, EXIT_USAGE
    return {k: str(v) for k, v in raw.items()}, EXIT_OK


def _problems(raw: dict[str, object], ctx: Context) -> list[str]:
    limits = ctx.settings.limits
    entry_id, text, regex = str(raw["id"]), str(raw["text"]), raw.get("command_regex")
    problems = []
    if not ID_PATTERN.fullmatch(entry_id) or len(entry_id) > limits.id_max_chars:
        problems.append("id: lowercase words joined by hyphens, like build-step-race")
    if not text.strip() or len(text) > limits.text_max_chars:
        problems.append(f"text: one sentence, up to {limits.text_max_chars} characters")
    if regex is not None:
        try:
            re.compile(str(regex))
        except re.error as exc:
            problems.append(f"command_regex: not a valid regex ({exc})")
    return problems


def _change(
    folder: Path, how: ledger_file.Change, ctx: Context, io: Streams, must_exist: str = ""
) -> int:
    try:
        if must_exist and all(s.id != must_exist for s in ledger_file.load(folder)):
            io.err.write(texts.suspicion_not_found(must_exist))
            return EXIT_REFUSED
        ledger_file.change(folder, how, ctx.settings.state.lock_timeout_s)
    except suspicions.Unreadable as exc:
        io.err.write(texts.suspicions_unreadable(str(ledger_file.path(folder)), str(exc)))
        return EXIT_REFUSED
    except LockTimeout:
        io.err.write(texts.busy())
        return EXIT_REFUSED
    return EXIT_OK
