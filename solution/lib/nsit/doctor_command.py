"""`mem doctor`: look over the whole memory and say what needs fixing, and how.

It changes nothing. Every finding comes with the fix to propose to the person; Claude makes it
only on their yes, through `mem` (or git, to put back a side of a merge). Broken data is
reported whole, never half-recovered: a file that doesn't parse is named, with where it came
from, and fixed with the person (docs/design-notes.md, "Keep the instructions clean").

What it looks at:
- a merge=union block in .gitattributes, left by an earlier version (it breaks rule files);
- rule files that can't be read, and the merge that likely broke them;
- rules that a merge mixed from both sides (both sides changed the file, and a rule now matches
  neither side's version);
- entries with errors or warnings, duplicate ids, kinds over budget (as `mem status`);
- the same id in two kinds;
- check scripts no rule uses, and rules whose check script is missing;
- anchors, paths and content patterns that match nothing tracked any more;
- anything in the rule files or check scripts that looks like a secret (hard tier only);
- settings.toml problems.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from nsit.commands import EXIT_OK, EXIT_REFUSED, Context, Streams, load_settings, open_context
from nsit.core import blocks, expiry, texts
from nsit.core.model import Entry
from nsit.core.secrets import Scanner, hard
from nsit.core.validate import CHECKS_DIR
from nsit.init_command import has_union_block
from nsit.io import clock, expiry_facts, git
from nsit.io.store import MEMORY_DIR, KindFile


@dataclass(frozen=True)
class Finding:
    what: str
    details: tuple[str, ...]
    fix: str

    def parts(self) -> tuple[str, tuple[str, ...], str]:
        return self.what, self.details, self.fix


def run(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    ctx = open_context(cwd, io.err)
    if ctx is None:
        return EXIT_REFUSED
    if not ctx.store.dir.is_dir():
        io.out.write(texts.not_set_up())
        return EXIT_OK
    loaded = ctx.store.load_all()
    entries = [e for kf in loaded for e in kf.entries]
    timeout = ctx.settings.git.timeout_s
    merges = git.merges_changing_both_sides(
        ctx.root, MEMORY_DIR, ctx.settings.doctor.merges_checked, timeout
    )
    findings = [
        *_union_block(ctx),
        *_unreadable(loaded, merges or {}),
        *_mixed_by_merge(ctx, loaded, merges or {}),
        *_entry_problems(loaded),
        *_same_id_in_two_kinds(loaded),
        *_checks(ctx, entries),
        *_stale(ctx, entries),
        *_secrets(ctx, loaded),
        *_settings(ctx),
    ]
    notes = [texts.doctor_no_history()] if merges is None else []
    io.out.write(texts.doctor_report(f"{MEMORY_DIR}/", [f.parts() for f in findings], notes))
    return EXIT_OK


def _union_block(ctx: Context) -> list[Finding]:
    if not has_union_block(ctx.root):
        return []
    return [Finding(texts.doctor_union_block(), (), texts.doctor_fix_union_block())]


def _path(kf: KindFile) -> str:
    return f"{MEMORY_DIR}/{kf.kind.file_name}"


def _unreadable(loaded: list[KindFile], merges: Mapping[str, git.Merge]) -> list[Finding]:
    found = []
    for kf in loaded:
        if kf.readable:
            continue
        path = _path(kf)
        reason = "; ".join(p.message for p in kf.problems)
        merge = merges.get(path)
        found.append(
            Finding(
                texts.doctor_unreadable(path, reason, kf.blocks_seen),
                _sides(path, merge) if merge else (),
                texts.doctor_fix_from_sides(path, merge.sides[0])
                if merge
                else texts.doctor_fix_by_hand(path),
            )
        )
    return found


def _mixed_by_merge(
    ctx: Context, loaded: list[KindFile], merges: Mapping[str, git.Merge]
) -> list[Finding]:
    """Readable files a merge changed on both sides, where a rule now matches neither side."""
    timeout = ctx.settings.git.timeout_s
    found = []
    for kf in loaded:
        path = _path(kf)
        merge = merges.get(path)
        if not kf.readable or merge is None:
            continue
        if git.unchanged_since(ctx.root, merge.commit, path, timeout) is not True:
            continue  # changed since the merge: someone has been over it
        sides = [_blocks_by_id(git.file_at(ctx.root, s, path, timeout)) for s in merge.sides]
        now = _blocks_by_id(git.file_at(ctx.root, merge.commit, path, timeout))
        if None in sides or now is None:
            continue  # a side didn't parse; can't compare, and the file reads fine now
        one, two = sides[0] or {}, sides[1] or {}
        mixed = sorted(
            i for i, raw in now.items() if i in one and i in two and raw not in (one[i], two[i])
        )
        if mixed:
            found.append(
                Finding(
                    texts.doctor_mixed(path, merge.commit, mixed),
                    _sides(path, merge),
                    texts.doctor_fix_mixed(),
                )
            )
    return found


def _sides(path: str, merge: git.Merge) -> tuple[str, ...]:
    return tuple(
        texts.doctor_merge_sides(path, merge.commit, merge.subject, merge.base, merge.sides)
    )


def _blocks_by_id(text: str | None) -> dict[str, object] | None:
    if text is None:
        return None
    rule_file, _ = blocks.split(text, "")
    if rule_file is None:
        return None
    return {str(b.raw.get("id")): dict(b.raw) for b in rule_file.blocks}


def _entry_problems(loaded: list[KindFile]) -> list[Finding]:
    return [
        Finding(
            texts.doctor_entry_problems(_path(kf), len(kf.problems)),
            tuple(str(p) for p in kf.problems),
            texts.doctor_fix_entries(),
        )
        for kf in loaded
        if kf.readable and kf.problems
    ]


def _same_id_in_two_kinds(loaded: list[KindFile]) -> list[Finding]:
    kinds_of: dict[str, list[str]] = {}
    for kf in loaded:
        for entry_id in sorted({e.id for e in kf.entries}):
            kinds_of.setdefault(entry_id, []).append(kf.kind.value)
    return [
        Finding(texts.doctor_same_id(i, kinds), (), texts.doctor_fix_same_id(i))
        for i, kinds in sorted(kinds_of.items())
        if len(kinds) > 1
    ]


def _checks(ctx: Context, entries: list[Entry]) -> list[Finding]:
    folder = ctx.root / CHECKS_DIR
    scripts = {f"{CHECKS_DIR}/{p.name}" for p in folder.glob("*.py")} if folder.is_dir() else set()
    named = {e.check for e in entries if e.check}
    found = []
    unused = sorted(scripts - named)
    if unused:
        found.append(
            Finding(texts.doctor_unused_checks(), tuple(unused), texts.doctor_fix_unused())
        )
    missing = sorted(f"{e.id}: {e.check}" for e in entries if e.check and e.check not in scripts)
    if missing:
        found.append(
            Finding(texts.doctor_missing_checks(), tuple(missing), texts.doctor_fix_missing())
        )
    return found


def _stale(ctx: Context, entries: list[Entry]) -> list[Finding]:
    facts = expiry_facts.gather(ctx.root, expiry.needs(entries), clock.now_utc(), ctx.settings)
    details = []
    for entry in entries:
        gone = expiry.stale(entry, facts)
        if gone:
            details.append(f"{entry.id}: " + ", ".join(f"{g.what} {g.value}" for g in gone))
    if not details:
        return []
    return [Finding(texts.doctor_stale(), tuple(details), texts.doctor_fix_stale())]


def _secrets(ctx: Context, loaded: list[KindFile]) -> list[Finding]:
    """Every line of the rule files and check scripts, hard tier only. Never the value."""
    scanner = Scanner(ctx.settings.secrets.extra_patterns)
    folder = ctx.root / CHECKS_DIR
    files = [kf.path for kf in loaded if kf.path.is_file()]
    files += sorted(folder.glob("*.py")) if folder.is_dir() else []
    details = []
    for path in files:
        where = path.relative_to(ctx.root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            findings = hard(scanner.scan_text(line, f"{where}:{number}"))
            details += [f"{where}:{number} ({f.kind})" for f in findings[:1]]
    if not details:
        return []
    return [Finding(texts.doctor_secrets(), tuple(details), texts.doctor_fix_secrets())]


def _settings(ctx: Context) -> list[Finding]:
    _, problems = load_settings(ctx.root)
    if not problems:
        return []
    return [
        Finding(
            texts.doctor_settings(), tuple(str(p) for p in problems), texts.doctor_fix_settings()
        )
    ]
