"""The read-only `mem` commands: status (the default), list and show. They never write anything."""

from __future__ import annotations

import argparse
from pathlib import Path

from nsit.commands import (
    EXIT_OK,
    EXIT_REFUSED,
    Context,
    Streams,
    open_context,
    open_memory,
    state_dir_of,
)
from nsit.core import blocks, suspicions, texts
from nsit.core.model import Entry, Kind, Strength
from nsit.core.secrets import Scanner, hard
from nsit.io import git
from nsit.io import suspicions as ledger_file
from nsit.io.store import MEMORY_DIR


def status(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx, code = open_memory(cwd, io)
    if ctx is None:
        return code
    loaded = ctx.store.load_all()
    rows = [
        (kf.kind.file_name, len(kf.entries), getattr(ctx.settings.budgets, kf.kind.value))
        for kf in loaded
    ]
    problems = [p for kf in loaded for p in kf.problems]
    io.out.write(texts.status(f"{MEMORY_DIR}/", rows, problems))
    io.out.write(_suspicions_line(ctx))
    return EXIT_OK


def _suspicions_line(ctx: Context) -> str:
    """How many intermittent failures are being watched on this machine ("" if none)."""
    folder = state_dir_of(ctx)
    if folder is None:
        return ""
    try:
        return texts.suspicions_count(len(ledger_file.load(folder)))
    except suspicions.Unreadable as exc:
        return texts.suspicions_unreadable(str(ledger_file.path(folder)), str(exc))


def list_entries(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    kinds = [Kind(args.kind)] if args.kind else list(Kind)
    secrets = ctx.store.holding_secrets(ctx.settings.secrets.extra_patterns)
    for kind in kinds:
        for entry in ctx.store.load(kind).entries:
            if (entry.kind, entry.id) not in secrets:
                io.out.write(_line(entry, full=args.full))
    withheld = [what for (kind, _), what in secrets.items() if kind in kinds]
    if withheld:
        io.out.write(texts.secrets_withheld(withheld))
    return EXIT_OK


def show(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    secrets = ctx.store.holding_secrets(ctx.settings.secrets.extra_patterns)
    for kind_file in ctx.store.load_all():
        if (kind_file.kind, args.id) in secrets:
            io.err.write(texts.secrets_withheld([secrets[(kind_file.kind, args.id)]]))
            return EXIT_REFUSED
        if any(e.id == args.id for e in kind_file.entries):
            text = ctx.store.block_text(kind_file.kind, args.id)
            if text is not None:
                where = kind_file.path.relative_to(ctx.root)
                io.out.write(f"# {where}\n{text.rstrip()}\n")
                return EXIT_OK
    io.err.write(texts.not_found(args.id))
    return EXIT_REFUSED


def history(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    """One rule's git history: every commit that changed its lines, with the change. Lines that
    look like a secret (one removed from the file may still be in history) are withheld."""
    ctx, code = open_memory(cwd, io)
    if ctx is None:
        return code
    kinds = [Kind(args.kind)] if args.kind else list(Kind)
    timeout = ctx.settings.git.timeout_s
    for kind in kinds:
        path = f"{MEMORY_DIR}/{kind.file_name}"
        committed = git.file_at(ctx.root, "HEAD", path, timeout)
        rule_file, _ = blocks.split(committed or "", kind.file_name)
        found = blocks.find(rule_file, args.id) if rule_file else []
        if len(found) != 1:
            continue
        lines = blocks.entry_lines(rule_file, found[0]) if rule_file else (0, 0)
        log = git.line_history(ctx.root, path, lines, ctx.settings.git.history_shown, timeout)
        if log is None:
            io.err.write(texts.history_unavailable(args.id))
            return EXIT_REFUSED
        scanner = Scanner(ctx.settings.secrets.extra_patterns)
        shown = log.splitlines()
        kept = [line for line in shown if not hard(scanner.scan_text(line, "history"))]
        io.out.write(texts.history(args.id, path, ctx.settings.git.history_shown))
        io.out.write("".join(f"{line}\n" for line in kept))
        if len(kept) < len(shown):
            io.out.write(texts.history_withheld(len(shown) - len(kept)))
        return EXIT_OK
    io.err.write(texts.history_not_committed(args.id))
    return EXIT_REFUSED


def where_it_applies(entry: Entry) -> str:
    """One short phrase: where or when the entry is brought up."""
    parts = []
    if entry.scope.paths:
        committed = " (committed files only)" if entry.scope.committed_only else ""
        parts.append("paths " + ", ".join(entry.scope.paths) + committed)
    if entry.scope.content:
        parts.append(f"files matching /{entry.scope.content}/")
    if entry.scope.task:
        parts.append(f"when {entry.scope.task}")
    if entry.trigger:
        parts.append(f"{entry.trigger.kind.value} {entry.trigger.pattern}")
    if entry.expires:
        parts.append(f"until {entry.expires.kind.value} {entry.expires.value}")
    return "; ".join(parts) or "everywhere"


def _line(entry: Entry, *, full: bool) -> str:
    strength = "" if entry.strength is Strength.REMIND else f" [{entry.strength.value}]"
    line = f"{entry.kind.value} {entry.id}{strength}: {entry.text} ({where_it_applies(entry)})\n"
    if not full:
        return line
    when = entry.when_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    return (
        line
        + f"    why: {entry.why}\n"
        + f"    said by {entry.said_by}, recorded by {entry.recorded_by}, {when}\n"
    )
