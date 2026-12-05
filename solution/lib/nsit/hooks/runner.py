"""The one wrapper every hook runs through: `mem hook <event>` (see architecture.md, hooks).

1. Read the event's JSON from stdin.
2. Find the repo. Without one, or without `.memory/`, answer `{}` at once: a project that doesn't
   use the plugin pays only Python's start-up.
3. Run the event's handler with stdout captured, so stray output can never corrupt the answer.
   The internal deadline (shorter than the timeout in hooks.json) covers finding the repo too:
   it starts with the default for the event, since the project's settings aren't known yet, and
   the project's own deadline, counted from the start, then covers the handler.
4. Print exactly one JSON object. PreCompact is the exception: its stdout is read as plain-text
   compaction instructions, so it prints the handler's instructions, or nothing.

Fail open, loudly: any failure (an exception, the deadline, bad input) still exits 0, so work is
never blocked by a broken hook. The person sees one short `systemMessage` per kind of failure per
session, and a line goes to the local error log. The `except BaseException` below is the only
broad except in the plugin, on purpose.
"""

from __future__ import annotations

import argparse
import contextlib
import io as stringio
import json
import os
import signal
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Mapping

from nsit.commands import EXIT_OK, Streams, load_settings
from nsit.core import texts
from nsit.core.secrets import scanner
from nsit.core.settings import Settings
from nsit.hooks import events, failures
from nsit.io import clock, git, session, state
from nsit.io.files import LockTimeout
from nsit.io.store import MEMORY_DIR

UNKNOWN_SESSION = "unknown"
PLAIN_TEXT_EVENTS = frozenset({"pre-compact"})  # stdout is instructions, not JSON
MIN_DEADLINE_S = 0.001  # finding the repo used up the deadline: the handler's fires at once


class DeadlineExceeded(Exception):
    """The hook ran past its internal deadline."""


@dataclass(frozen=True)
class HookContext:
    event: str
    payload: Mapping[str, Any]
    root: Path
    settings: Settings
    state_dir: Path | None
    session_id: str

    @property
    def session(self) -> session.Session | None:
        """This session's state, or None when there is no state folder."""
        if self.state_dir is None:
            return None
        return session.Session(self.state_dir, self.session_id, self.settings.state.lock_timeout_s)


def run(args: argparse.Namespace, io: Streams, cwd: Path) -> int:
    event: str = args.event
    ctx: HookContext | None = None
    started = time.monotonic()
    try:
        payload = _payload(io.stdin)
        with _deadline(_deadline_s(Settings(), event)):
            ctx = _context(event, payload, cwd)
        if ctx is None:
            io.out.write(_render(event, {}))
            return EXIT_OK
        left = _deadline_s(ctx.settings, event) - (time.monotonic() - started)
        with _deadline(max(left, MIN_DEADLINE_S)), contextlib.redirect_stdout(stringio.StringIO()):
            result = events.HANDLERS[event](ctx)
        io.out.write(_render(event, result))
    except BaseException as exc:  # noqa: BLE001  (the one broad except: fail open, loudly)
        io.out.write(_render(event, _failed(event, exc, ctx)))
    return EXIT_OK


def _render(event: str, answer: Mapping[str, Any]) -> str:
    if event in PLAIN_TEXT_EVENTS:  # a failure's systemMessage would be discarded here anyway
        text = answer.get(failures.INSTRUCTIONS)
        return f"{text}\n" if isinstance(text, str) and text else ""
    return json.dumps(answer) + "\n"


def _payload(text: str) -> Mapping[str, Any]:
    data = json.loads(text) if text.strip() else {}
    if not isinstance(data, dict):
        raise TypeError("the hook input is not a JSON object")
    return data


def _context(event: str, payload: Mapping[str, Any], cwd: Path) -> HookContext | None:
    where = Path(str(payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or cwd))
    root = git.toplevel(where, Settings().git.timeout_s)
    if root is None or not (root / MEMORY_DIR).is_dir():
        return None
    settings, _ = load_settings(root)  # settings problems are reported by SessionStart
    common = git.common_dir(root, settings.git.timeout_s)
    state_dir = state.repo_state_dir(common, os.environ) if common else None
    session_id = str(payload.get("session_id") or UNKNOWN_SESSION)
    return HookContext(event, payload, root, settings, state_dir, session_id)


def _deadline_s(settings: Settings, event: str) -> float:
    ms: int = getattr(settings.deadlines, event.replace("-", "_") + "_ms")
    return ms / 1000


@contextlib.contextmanager
def _deadline(seconds: float) -> Iterator[None]:
    def expired(signum: int, frame: object) -> None:
        raise DeadlineExceeded(f"took longer than {seconds:g} s")

    previous = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def _failed(event: str, exc: BaseException, ctx: HookContext | None) -> dict[str, Any]:
    """Log the failure, and tell the person once per kind of failure per session."""
    kind = "deadline" if isinstance(exc, DeadlineExceeded) else type(exc).__name__
    message = str(exc).replace("\n", " ")
    extra = ctx.settings.secrets.extra_patterns if ctx is not None else ()
    if scanner(extra).may_hold_secret(message):  # never log what might be a secret
        message = "(withheld: it may hold a secret)"
    current = ctx.session if ctx is not None else None
    if current is None:
        return {"systemMessage": texts.hook_failed(event, kind)}
    first_time = True
    with contextlib.suppress(OSError, LockTimeout):
        line = f"{clock.now_utc():%Y-%m-%dT%H:%M:%SZ} {event} {kind}: {message}"
        session.log_error(current.state_dir, line, current.lock_timeout_s)
        first_time = bool(current.add(session.REPORTED, [f"{event}:{kind}"]))
    return {"systemMessage": texts.hook_failed(event, kind)} if first_time else {}
