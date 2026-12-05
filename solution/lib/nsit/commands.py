"""The `mem` commands that change `.memory/`: add, replace and forget.

Claude runs them only after the person has accepted the change in the chat. Each takes the entry
as TOML on stdin (a heredoc), so nothing has to survive shell quoting. The write pipeline
(docs/architecture.md, "CLI"): parse -> secret gate -> stamp provenance -> validate -> similar
check -> budget -> locked, atomic, one-block write -> read back -> print the block as written.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, TextIO

from nsit.core import expiry, history, texts, tomlread
from nsit.core import settings as settings_module
from nsit.core.model import Entry, ExpiryKind, Kind
from nsit.core.problems import Problem, Severity
from nsit.core.secrets import Scanner, hard, soft
from nsit.core.settings import Settings
from nsit.core.similar import similar
from nsit.core.validate import parse_entry
from nsit.io import clock, git, state
from nsit.io.files import LockTimeout, read_text
from nsit.io.store import MEMORY_DIR, EditResult, Store

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_USAGE = 2
SET_BY_MEM = ("recorded_by", "when_utc", "flips")


@dataclass(frozen=True)
class Context:
    root: Path
    settings: Settings
    store: Store
    user: str | None


@dataclass(frozen=True)
class Streams:
    stdin: str
    out: TextIO
    err: TextIO
    terminal: TextIO | None = None  # stdin, when a person is typing at it (`mem trust` asks them)


def open_context(cwd: Path, err: TextIO) -> Context | None:
    root = git.toplevel(cwd, Settings().git.timeout_s)
    if root is None:
        err.write(texts.not_in_repo(cwd))
        return None
    settings, problems = load_settings(root)
    if problems:
        err.write(texts.settings_problems(problems))
    user = git.user_name(root, settings.git.timeout_s)
    return Context(root, settings, Store(root, settings), user)


def open_memory(cwd: Path, io: Streams) -> tuple[Context | None, int]:
    """For the commands that read the whole memory: the context, or None and the exit code
    (refused outside a repo; OK, with how to set it up, where there's no .memory/ yet)."""
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return None, EXIT_REFUSED
    if not ctx.store.dir.is_dir():
        io.out.write(texts.not_set_up())
        return None, EXIT_OK
    return ctx, EXIT_OK


def state_dir_of(ctx: Context) -> Path | None:
    """This repo's folder in the local state (trust list, stats, sessions, the ledger)."""
    common = git.common_dir(ctx.root, ctx.settings.git.timeout_s)
    return state.repo_state_dir(common, os.environ) if common else None


def load_settings(root: Path) -> tuple[Settings, list[Problem]]:
    path = root / MEMORY_DIR / settings_module.SETTINGS_FILE
    text = read_text(path)
    if not text:
        return Settings(), []
    try:
        raw = tomlread.loads(text)
    except tomlread.TOMLDecodeError as exc:
        return Settings(), [Problem(settings_module.SETTINGS_FILE, "", f"is not valid TOML: {exc}")]
    return settings_module.load(raw)


def read_entry(text: str) -> tuple[dict[str, Any] | None, str]:
    """The entry from stdin: plain `key = value` lines, or one `[[entry]]` block."""
    if not text.strip():
        return None, "give the entry as TOML on stdin (a heredoc)"
    try:
        raw = tomlread.loads(text)
    except tomlread.TOMLDecodeError as exc:
        return None, f"the entry on stdin is not valid TOML: {exc}"
    entries = raw.get("entry")
    if isinstance(entries, list):
        if len(raw) != 1 or len(entries) != 1 or not isinstance(entries[0], dict):
            return None, "give exactly one entry on stdin"
        return entries[0], ""
    return raw, ""


# --- add and replace ---------------------------------------------------------------------------


def add(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    entry, code = _prepare(ctx, Kind(args.kind), args, io)
    if entry is None:
        return code
    loaded = ctx.store.load(entry.kind)
    budget: int = getattr(ctx.settings.budgets, entry.kind.value)
    others = [e for kind_file in ctx.store.load_all() for e in kind_file.entries]
    refusal = _cannot_add(entry, len(loaded.entries), budget, others)
    if refusal:
        io.err.write(refusal)
        return EXIT_REFUSED
    lookalikes = similar(entry, others, ctx.settings)
    if lookalikes and not args.different_because:
        io.err.write(texts.similar(lookalikes))
        return EXIT_REFUSED
    if _write(lambda: ctx.store.add(entry), texts.added, ctx, io) is None:
        return EXIT_REFUSED
    count = len(loaded.entries) + 1
    if count * 100 >= budget * ctx.settings.budgets.near_full_percent:
        io.out.write("\n" + texts.near_full(entry.kind, count, budget))
    _check_anchors(entry, ctx, io)
    return EXIT_OK


def _cannot_add(entry: Entry, count: int, budget: int, others: list[Entry]) -> str:
    """Why the entry can't be added (its kind is full, or another kind has its id); "" if it can."""
    if count >= budget:
        return texts.budget_full(entry.kind, count, budget)
    taken = sorted({e.kind.value for e in others if e.id == entry.id and e.kind is not entry.kind})
    return texts.id_in_other_kind(entry.id, taken) if taken else ""


def replace(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    raw, problem = read_entry(io.stdin)
    if raw is None:
        io.err.write(texts.bad_input(problem))
        return EXIT_USAGE
    renamed_from: str | None = args.renamed_from
    kind = _kind_of(ctx, renamed_from or str(raw.get("id", "")), args.kind, io.err)
    if kind is None:
        return EXIT_REFUSED
    entry, code = _prepare(ctx, kind, args, io)
    if entry is None:
        return code
    absorbed = _absorbed(ctx, entry, args.merged_from or [], renamed_from, io.err)
    if absorbed is None or not _can_rename(ctx, renamed_from, entry, io.err):
        return EXIT_REFUSED
    given = entry.said_by
    said_by = history.merged_said_by(entry, absorbed, ctx.settings.limits.name_max_chars)
    entry = dataclasses.replace(entry, said_by=said_by)
    code = _replace(ctx, entry, absorbed, args, io)
    if code == EXIT_OK:
        unnamed = [r for r in absorbed if not history.named(r.said_by) <= history.named(said_by)]
        if said_by != given:
            io.out.write("\n" + texts.merged_authors_kept(entry.id, said_by))
        if unnamed:
            io.out.write("\n" + texts.merged_authors_missing(entry.id, unnamed))
    return code


def _can_rename(ctx: Context, old_id: str | None, entry: Entry, err: TextIO) -> bool:
    """A rename (`--renamed-from`) needs a new id that no rule has yet, in any kind. True when
    there is no rename."""
    if old_id is None:
        return True
    if entry.id == old_id:
        err.write(texts.renamed_to_itself(old_id))
        return False
    taken = sorted(
        {kf.kind.value for kf in ctx.store.load_all() for e in kf.entries if e.id == entry.id}
    )
    if taken:
        err.write(texts.rename_id_taken(entry.id, taken))
        return False
    return True


def _replace(
    ctx: Context, entry: Entry, absorbed: tuple[Entry, ...], args: argparse.Namespace, io: Streams
) -> int:
    """Write the replacement, remove what it merged in, and say what else to look at."""
    widened: bool = args.widened
    renamed_from: str | None = args.renamed_from
    result = _write(
        lambda: ctx.store.replace(entry, absorbed, widened, renamed_from), texts.replaced, ctx, io
    )
    if result is None or result.entry is None:
        return EXIT_REFUSED
    if not _remove_absorbed(ctx, entry.id, absorbed, io):
        return EXIT_REFUSED
    if renamed_from is not None:
        io.out.write("\n" + texts.renamed(renamed_from, entry.id))
    _check_anchors(entry, ctx, io)
    old = result.previous
    if (widened or absorbed) and old is not None and entry.source != old.source:
        io.out.write("\n" + texts.kept_source(entry.id, old.source, merged=bool(absorbed)))
    alike = history.look_alikes(old, result.entry, ctx.settings.similar) if old else []
    if alike:
        io.out.write("\n" + texts.rejected_look_alikes(entry.id, [p.text for p in alike]))
    return EXIT_OK


def _absorbed(
    ctx: Context, entry: Entry, ids: list[str], renamed_from: str | None, err: TextIO
) -> tuple[Entry, ...] | None:
    """The rules a merge takes in (`--merged-from`), as stored; None if one can't be."""
    found: list[Entry] = []
    for entry_id in dict.fromkeys(ids):
        if entry_id in (entry.id, renamed_from):
            err.write(texts.merged_from_itself(entry_id))
            return None
        kind = _kind_of(ctx, entry_id, None, err)
        if kind is None:
            return None
        found.extend(e for e in ctx.store.load(kind).entries if e.id == entry_id)
    return tuple(found)


def _remove_absorbed(ctx: Context, into: str, absorbed: tuple[Entry, ...], io: Streams) -> bool:
    """Remove each merged rule; the merged one already holds what they said."""
    for rule in absorbed:
        try:
            result = ctx.store.remove(rule.kind, rule.id)
        except LockTimeout:
            io.err.write(texts.busy() + texts.merge_unfinished(rule.id))
            return False
        if not result.ok:
            io.err.write(texts.invalid(result.problems) + texts.merge_unfinished(rule.id))
            return False
        io.out.write(texts.merged_away(rule.id, into, str(result.path.relative_to(ctx.root))))
    return True


def _check_anchors(entry: Entry, ctx: Context, io: Streams) -> None:
    """Warn about anchor texts no tracked file holds: a typo there would end the rule at once."""
    anchors = expiry.needs([entry]).anchors
    if not anchors:
        return
    found = git.tracked_texts_found(ctx.root, anchors, MEMORY_DIR, ctx.settings.git.timeout_s)
    if set(found) != anchors:
        io.out.write("\n" + texts.anchors_unchecked())
        return
    expires = entry.expires
    ending = [str(expires.value)] if expires and expires.kind is ExpiryKind.ANCHOR_GONE else []
    gone = [a for a in sorted(anchors) if not found[a]]
    if gone:
        io.out.write(
            "\n"
            + texts.anchors_not_found(
                [a for a in gone if a in ending], [a for a in gone if a not in ending]
            )
        )


def _prepare(
    ctx: Context, kind: Kind, args: argparse.Namespace, io: Streams
) -> tuple[Entry | None, int]:
    """Read, gate, stamp and validate the entry on stdin. None and an exit code if refused."""
    raw, problem = read_entry(io.stdin)
    if raw is None:
        io.err.write(texts.bad_input(problem))
        return None, EXIT_USAGE
    if not _passes_secret_gate(raw, ctx.settings, args.secret_reviewed, io):
        return None, EXIT_REFUSED
    given = [field for field in SET_BY_MEM if field in raw]
    if given:
        io.err.write(texts.set_by_mem(given))
        return None, EXIT_REFUSED
    if ctx.user is None:
        io.err.write(texts.no_git_user())
        return None, EXIT_REFUSED
    now_utc = clock.now_utc()
    stamped = {**raw, "recorded_by": ctx.user, "when_utc": now_utc}
    if isinstance(raw.get("rejected"), list):
        stamped["rejected"] = [_stamped_position(p, raw, now_utc) for p in raw["rejected"]]
    entry, problems = parse_entry(kind, stamped, ctx.settings)
    if entry is None:
        io.err.write(texts.invalid([p for p in problems if p.severity is Severity.ERROR]))
        return None, EXIT_REFUSED
    if problems:
        io.err.write(texts.warnings(problems))
    return entry, EXIT_OK


def _stamped_position(position: object, raw: dict[str, Any], now_utc: dt.datetime) -> object:
    """A rejected position given without `when_utc` or `by` gets now and the entry's said_by."""
    if not isinstance(position, dict):
        return position  # the validator reports it
    return {"when_utc": now_utc, "by": raw.get("said_by"), **position}


def _passes_secret_gate(
    raw: dict[str, Any], settings: Settings, reviewed: str | None, io: Streams
) -> bool:
    findings = Scanner(settings.secrets.extra_patterns).scan(raw)
    if hard(findings):
        io.err.write(texts.secret_hard(hard(findings)))
        return False
    if soft(findings) and not reviewed:
        io.err.write(texts.secret_soft(soft(findings)))
        return False
    if soft(findings) and reviewed:
        io.out.write(texts.secret_reviewed(reviewed))
    return True


def _kind_of(ctx: Context, entry_id: str, given: str | None, err: TextIO) -> Kind | None:
    if given:
        return Kind(given)
    kinds = [kf.kind for kf in ctx.store.load_all() if any(e.id == entry_id for e in kf.entries)]
    if not kinds:
        err.write(texts.not_found(entry_id))
        return None
    if len(kinds) > 1:
        err.write(texts.ambiguous(entry_id, kinds))
        return None
    return kinds[0]


def _write(
    edit: Callable[[], EditResult], heading: Callable[[str], str], ctx: Context, io: Streams
) -> EditResult | None:
    """Run the edit and print what was written. The result, or None if refused."""
    try:
        result = edit()
    except LockTimeout:
        io.err.write(texts.busy())
        return None
    if not result.ok:
        io.err.write(texts.invalid(result.problems))
        return None
    io.out.write(heading(str(result.path.relative_to(ctx.root))) + result.block)
    return result


# --- forget ------------------------------------------------------------------------------------


def forget(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    kind = _kind_of(ctx, args.id, args.kind, io.err)
    if kind is None:
        return EXIT_REFUSED
    copies = ctx.store.copies(kind, args.id)
    try:
        result = ctx.store.remove(kind, args.id)
    except LockTimeout:
        io.err.write(texts.busy())
        return EXIT_REFUSED
    if not result.ok:
        io.err.write(texts.invalid(result.problems))
        return EXIT_REFUSED
    io.out.write(texts.forgotten(args.id, str(result.path.relative_to(ctx.root)), copies))
    return EXIT_OK
