"""The read-only `mem` commands: status (the default), list and show. They never write anything."""

from __future__ import annotations

import argparse
from pathlib import Path

from nsit.commands import EXIT_OK, EXIT_REFUSED, Streams, open_context
from nsit.core import texts
from nsit.core.model import Entry, Kind, Strength
from nsit.io.store import MEMORY_DIR


def status(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    if not ctx.store.dir.is_dir():
        io.out.write(texts.not_set_up())
        return EXIT_OK
    loaded = ctx.store.load_all()
    rows = [
        (kf.kind.file_name, len(kf.entries), getattr(ctx.settings.budgets, kf.kind.value))
        for kf in loaded
    ]
    problems = [p for kf in loaded for p in kf.problems]
    io.out.write(texts.status(f"{MEMORY_DIR}/", rows, problems))
    return EXIT_OK


def list_entries(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    kinds = [Kind(args.kind)] if args.kind else list(Kind)
    for kind in kinds:
        entries = ctx.store.load(kind).entries
        for entry in entries:
            io.out.write(_line(entry, full=args.full))
    return EXIT_OK


def show(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    for kind_file in ctx.store.load_all():
        if any(e.id == args.id for e in kind_file.entries):
            text = ctx.store.block_text(kind_file.kind, args.id)
            if text is not None:
                where = kind_file.path.relative_to(ctx.root)
                io.out.write(f"# {where}\n{text.rstrip()}\n")
                return EXIT_OK
    io.err.write(texts.not_found(args.id))
    return EXIT_REFUSED


def where_it_applies(entry: Entry) -> str:
    """One short phrase: where or when the entry is brought up."""
    parts = []
    if entry.scope.paths:
        parts.append("paths " + ", ".join(entry.scope.paths))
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
