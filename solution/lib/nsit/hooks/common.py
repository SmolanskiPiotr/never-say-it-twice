"""What several hooks share: loading the entries they may show."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from nsit.core.model import Entry, Kind
from nsit.io import session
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
    secrets = store.holding_secrets(ctx.settings.secrets.extra_patterns)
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
