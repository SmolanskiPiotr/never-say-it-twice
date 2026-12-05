"""What several hooks share: loading the entries they may show."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from nsit.core.model import Entry, Kind
from nsit.io import clock, git, session, stats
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


def committed(ctx: HookContext, entries: list[Entry], paths: list[str]) -> set[str]:
    """Which of `paths` are in HEAD, asked of git only when an entry needs to know (a
    `committed_only` scope). If git can't say, none is: a broken lookup never refuses a write."""
    if not any(e.scope.committed_only for e in entries):
        return set(paths)
    found = git.committed(ctx.root, paths, ctx.settings.git.timeout_s)
    return found if found is not None else set()


def not_yet_shown(ctx: HookContext, matched: list[Entry]) -> list[Entry]:
    """The entries not shown yet this session, now marked as shown and counted in the stats."""
    current = ctx.session
    if current is None or not matched:
        return matched
    fresh = current.add(session.SHOWN, [key(e) for e in matched])
    stats.record(current.state_dir, fresh, stats.SHOWN, clock.now_utc(), current.lock_timeout_s)
    return [e for e in matched if key(e) in fresh]
