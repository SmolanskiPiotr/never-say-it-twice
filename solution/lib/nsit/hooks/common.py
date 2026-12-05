"""What several hooks share: loading the entries they may show."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from nsit.core import blocks
from nsit.core.model import Entry, Kind
from nsit.core.secrets import Scanner, hard
from nsit.io import session
from nsit.io.files import read_text
from nsit.io.store import KindFile, Store

if TYPE_CHECKING:
    from nsit.hooks.runner import HookContext


@dataclass(frozen=True)
class Loaded:
    entries: list[Entry]  # usable: valid, and holding nothing that looks like a secret
    kind_files: list[KindFile]
    secrets: dict[tuple[Kind, str], str]  # (kind, id) -> "file: id (what it looked like)"


def load(ctx: HookContext, include_expired: bool = False) -> Loaded:
    """The usable entries. Those SessionStart found expired this session are left out, unless
    `include_expired` (SessionStart itself, which decides again)."""
    store = Store(ctx.root, ctx.settings)
    kind_files = store.load_all()
    secrets = entries_holding_secrets(store, ctx.settings.secrets.extra_patterns)
    expired = set() if include_expired or ctx.session is None else expired_keys(ctx)
    entries = [
        e
        for kf in kind_files
        for e in kf.entries
        if (e.kind, e.id) not in secrets and key(e) not in expired
    ]
    return Loaded(entries, kind_files, secrets)


def key(entry: Entry) -> str:
    """How session state and stats name an entry: ids are unique only within a kind."""
    return f"{entry.kind.value}:{entry.id}"


def expired_keys(ctx: HookContext) -> set[str]:
    current = ctx.session
    found = current.load().get(session.EXPIRED) if current is not None else None
    return {str(k) for k in found} if isinstance(found, list) else set()


def entries_holding_secrets(store: Store, extra: tuple[str, ...]) -> dict[tuple[Kind, str], str]:
    """Every stored entry with a hard secret finding. These are never shown to Claude.

    Only the hard tier: soft words in stored rules were reviewed when written, or written by a
    person (docs/design-notes.md, "Secrets").
    """
    scanner = Scanner(extra)
    found: dict[tuple[Kind, str], str] = {}
    for kind in Kind:
        rule_file, _ = blocks.split(read_text(store.path(kind)), kind.file_name)
        for number, block in enumerate(rule_file.blocks if rule_file else (), start=1):
            findings = hard(scanner.scan(block.raw))
            if findings:
                entry_id = str(block.raw.get("id", "?"))
                # Name it by position if the id itself is what looks secret.
                shown = f"entry {number}" if hard(scanner.scan_text(entry_id, "id")) else entry_id
                found[(kind, entry_id)] = f"{kind.file_name}: {shown} ({findings[0].kind})"
    return found
