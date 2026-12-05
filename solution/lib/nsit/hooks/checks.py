"""Running check scripts after edits (docs/design-notes.md, "Fuzzy scopes" and "Guardrail").

After Edit, Write or MultiEdit, and for each file a Bash command wrote (bash_writes.py; Sonnet
often writes files with `cat > … <<EOF`, docs/trials/java-loop-2.md, Bug 1), every rule with
strength = "check" whose paths or content match the file runs its script:
`python3 .memory/checks/<id>.py <file>`, from the repo root, with a timeout from settings.
Exit 0 passes. Anything else fails: Claude gets the end of the output (filtered for secrets)
next to the edit's or the command's result, and the rule counts as broken.

A script runs only if its content was approved on this machine (io/trust.py). A new, changed
or missing script is skipped, and the person is told once per session how to approve it. A
check that times out is reported, not counted as failed.
"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Sequence, Tuple

from nsit.core import failures, match, texts
from nsit.core.model import Entry, Strength
from nsit.core.secrets import Scanner
from nsit.hooks import common, enforce
from nsit.io import session, trust
from nsit.io.files import read_head
from nsit.io.store import MEMORY_DIR
from nsit.trust_command import command_for

if TYPE_CHECKING:
    from pathlib import Path

    from nsit.hooks.runner import HookContext

EDIT_TOOLS = frozenset({"Edit", "Write", "MultiEdit"})


@dataclass(frozen=True)
class Outcome:
    failed: list[tuple[Entry, str, str, list[str], int]]  # entry, check, file, output, withheld
    timed_out: list[str]
    not_approved: list[tuple[str, str]]  # check, trust state


def after_edit(ctx: HookContext) -> dict[str, Any]:
    tool_input = ctx.payload.get("tool_input")
    raw = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    path = match.relative(raw, ctx.root) if isinstance(raw, str) else None
    if ctx.payload.get("tool_name") not in EDIT_TOOLS or path is None:
        return {}
    outcome = for_paths(ctx, [path])
    return _answer(ctx, outcome, texts.check_failed) if outcome else {}


def for_paths(ctx: HookContext, paths: list[str]) -> Outcome | None:
    """Run the matching checks on each file as it is now; None when no check matched."""
    if ctx.state_dir is None:
        return None
    rules = [e for e in common.load(ctx).entries if e.strength is Strength.CHECK and e.check]
    if not rules:
        return None
    outcome = Outcome([], [], [])
    ran = False
    for path in paths:
        if path.startswith(f"{MEMORY_DIR}/"):
            continue
        text = read_head(ctx.root / path, ctx.settings.matching.max_scan_bytes)  # as written
        matched = match.for_file(rules, path, text)
        if matched:
            ran = True
            _run_all(ctx, ctx.state_dir, matched, path, outcome)
    return outcome if ran else None


def _run_all(
    ctx: HookContext, state_dir: Path, entries: list[Entry], path: str, outcome: Outcome
) -> None:
    recorder = failures.Recorder(
        Scanner(ctx.settings.secrets.extra_patterns), ctx.settings.failures
    )
    for entry in entries:
        check = str(entry.check)
        state = trust.state_of(ctx.root, state_dir, check)
        if state is not trust.State.TRUSTED:
            if (check, state.value) not in outcome.not_approved:
                outcome.not_approved.append((check, state.value))
            continue
        try:
            done = subprocess.run(
                [sys.executable, check, path],
                cwd=ctx.root,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=ctx.settings.checks.timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired:
            if check not in outcome.timed_out:
                outcome.timed_out.append(check)
            continue
        if done.returncode != 0:
            kept, withheld = recorder.clean_output((done.stdout + done.stderr).splitlines())
            outcome.failed.append((entry, check, path, kept, withheld))


FailedText = Callable[[Sequence[Tuple[Entry, str, str, Sequence[str], int]]], str]


def answer_for_bash(ctx: HookContext, outcome: Outcome) -> dict[str, Any]:
    """After a Bash command: `reason` (the failures, for Claude) and `systemMessage`, if any."""
    return _answer(ctx, outcome, texts.check_failed_after_command)


def _answer(ctx: HookContext, outcome: Outcome, failed_text: FailedText) -> dict[str, Any]:
    answer: dict[str, Any] = {}
    if outcome.failed:
        rules = list({id(entry): entry for entry, *_ in outcome.failed}.values())
        offers = enforce.broken(ctx, rules)
        reason = failed_text(outcome.failed) + "".join(f"\n{o}" for o in offers)
        answer.update({"decision": "block", "reason": reason})
    notices = []
    if outcome.timed_out:
        notices.append(texts.check_timed_out(outcome.timed_out, ctx.settings.checks.timeout_s))
    fresh = _not_told_yet(ctx, outcome.not_approved)
    if fresh:
        notices.append(texts.checks_need_approval(fresh, [command_for(c) for c, _ in fresh]))
    if notices:
        answer["systemMessage"] = "\n".join(notices)
    return answer


def _not_told_yet(ctx: HookContext, rows: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """The scripts the person wasn't told about yet this session, in this state."""
    current = ctx.session
    if current is None:
        return rows
    fresh = set(current.add(session.CHECKS_TOLD, [f"{c}:{s}" for c, s in rows]))
    return [(c, s) for c, s in rows if f"{c}:{s}" in fresh]
