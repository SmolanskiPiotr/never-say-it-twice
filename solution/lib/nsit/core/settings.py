"""Settings: built-in defaults, overridden by `.memory/settings.toml`.

Every limit the plugin uses lives here; there are no magic numbers elsewhere. The file can only
override values that exist. Each value keeps its default's type, every number must be at
least 1, and a word setting must be one of its CHOICES. Lists replace the default, except
`secrets.extra_patterns`, which only ever adds to the built-in patterns.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from typing import Any, Mapping

from nsit.core.problems import Problem


@dataclass(frozen=True)
class Limits:
    id_max_chars: int = 60
    text_max_chars: int = 200
    why_max_chars: int = 300
    source_max_chars: int = 200
    name_max_chars: int = 80


@dataclass(frozen=True)
class Budgets:
    """How many entries each kind may hold. Principles are always loaded, so they get few."""

    principle: int = 10
    decision: int = 40
    convention: int = 40
    gotcha: int = 40
    tooling: int = 40
    constraint: int = 40
    # After an add, say how full the kind is once it holds at least this share of its budget.
    near_full_percent: int = 80


@dataclass(frozen=True)
class SessionStart:
    max_tokens: int = 1500
    index_line_chars: int = 60


@dataclass(frozen=True)
class Deadlines:
    """Internal deadline per hook, in milliseconds. Shorter than the timeouts in hooks.json."""

    session_start_ms: int = 4000
    user_prompt_submit_ms: int = 500
    pre_tool_use_ms: int = 800
    # PostToolUse runs check scripts: above checks.timeout_s, below the 30 s in hooks.json.
    post_tool_use_ms: int = 25000
    post_tool_use_failure_ms: int = 500
    stop_ms: int = 1000
    pre_compact_ms: int = 1000


@dataclass(frozen=True)
class Checks:
    timeout_s: int = 20


@dataclass(frozen=True)
class Similar:
    """When a new entry counts as similar to an existing one in the same place."""

    min_shared_words: int = 2
    min_overlap_percent: int = 60  # of the shorter text's meaningful words


@dataclass(frozen=True)
class Git:
    timeout_s: int = 3
    history_scanned: int = 500  # main-line commits looked through to decide branch_merged
    history_shown: int = 20  # commits `mem history` shows for one rule, newest first
    fingerprint_untracked_max: int = 200  # more untracked files than this: no fingerprint


@dataclass(frozen=True)
class Matching:
    max_scan_bytes: int = 262144
    # Files a Bash command changed that get their rules checked; more than this is a build or a
    # generator's output, not a hand write, and is left alone.
    max_bash_written_files: int = 20


@dataclass(frozen=True)
class Capture:
    keywords: tuple[str, ...] = (
        "never",
        "always",
        "from now on",
        "don't",
        "do not",
        "because",
        "remember",
        "until",
    )


@dataclass(frozen=True)
class Failures:
    """What is kept of a failed command (core/failures.py)."""

    output_lines: int = 20  # the last lines of its output
    line_max_chars: int = 300  # each output line is cut to this
    command_max_chars: int = 300
    commands_after: int = 5  # successful commands noted after it in the same turn
    max_pending: int = 5  # failures waiting for the Stop sweep; the oldest go first
    sweep_output_lines: int = 3  # output lines per failure shown to Claude at Stop


SWEEP_FAILURES = "failures"
SWEEP_LONG_TURNS = "long_turns"
SWEEP_ALL_TURNS = "all_turns"


@dataclass(frozen=True)
class Gotchas:
    """How hard the Stop sweep looks for gotchas (docs/design-notes.md, "Sweep levels").

    failures: only turns where a command failed (the failure sweep); no extra cost.
    long_turns: also turns with at least `long_turn_tool_calls` Bash/Edit/Write calls.
    all_turns: also every turn with at least one of those calls.
    """

    sweep: str = SWEEP_FAILURES
    long_turn_tool_calls: int = 10


@dataclass(frozen=True)
class Suspicions:
    """The local ledger of intermittent failures (core/suspicions.py, docs/design-notes.md).

    A new suspicion starts at `flake_weight`; each time it is seen again it gains that much, and
    each clean run of a matching command takes 1 away. So `flake_weight` sets the rarest flake
    worth catching: with 5, anything failing more often than about 1 run in 6 climbs.
    """

    flake_weight: int = 5
    raise_at: int = 10  # the score at which Claude asks the person (twice this after a "no")
    kept: int = 20  # suspicions kept; when full, the lowest score goes
    questions: str = "on"  # "off": keep the ledger, never ask
    # A command that failed and later passed on the same code is a sighting, with no judgement
    # (docs/rnd/same-code-flakes.md). "off": only Claude's own `mem suspect` feeds the ledger.
    same_code: str = "on"
    commands_watched: int = 50  # failed commands remembered with their code fingerprint


@dataclass(frozen=True)
class Enforce:
    breaks_before_block_offer: int = 3


@dataclass(frozen=True)
class Doctor:
    merges_checked: int = 20  # recent merges `mem doctor` looks at for files both sides changed


@dataclass(frozen=True)
class State:
    session_retention_days: int = 7
    lock_timeout_s: int = 5


@dataclass(frozen=True)
class Secrets:
    extra_patterns: tuple[str, ...] = ()


@dataclass(frozen=True)
class Settings:
    limits: Limits = field(default_factory=Limits)
    budgets: Budgets = field(default_factory=Budgets)
    session_start: SessionStart = field(default_factory=SessionStart)
    deadlines: Deadlines = field(default_factory=Deadlines)
    checks: Checks = field(default_factory=Checks)
    git: Git = field(default_factory=Git)
    similar: Similar = field(default_factory=Similar)
    matching: Matching = field(default_factory=Matching)
    capture: Capture = field(default_factory=Capture)
    failures: Failures = field(default_factory=Failures)
    gotchas: Gotchas = field(default_factory=Gotchas)
    suspicions: Suspicions = field(default_factory=Suspicions)
    enforce: Enforce = field(default_factory=Enforce)
    doctor: Doctor = field(default_factory=Doctor)
    state: State = field(default_factory=State)
    secrets: Secrets = field(default_factory=Secrets)


SETTINGS_FILE = "settings.toml"
# The values a word setting may take, by its place in the file.
CHOICES: dict[str, tuple[str, ...]] = {
    "gotchas.sweep": (SWEEP_FAILURES, SWEEP_LONG_TURNS, SWEEP_ALL_TURNS),
    "suspicions.questions": ("on", "off"),
    "suspicions.same_code": ("on", "off"),
}


# Settings that did something once and do nothing now. Files written by older `mem init` list
# them, so they are skipped quietly rather than reported as unknown.
RETIRED = frozenset({"stale"})  # [stale] max_files_scanned: content staleness, until 0.14.0


def load(raw: Mapping[str, Any]) -> tuple[Settings, list[Problem]]:
    """Merge parsed settings.toml over the defaults. Bad values are reported and ignored."""
    problems: list[Problem] = []
    merged = _merge(Settings(), raw, "", problems)
    return merged, problems


def _merge(default: Any, raw: Mapping[str, Any], path: str, problems: list[Problem]) -> Any:
    known = {f.name: f for f in dataclasses.fields(default)}
    changes: dict[str, Any] = {}
    for key, value in raw.items():
        where = f"{path}{key}"
        if where in RETIRED:
            continue
        if key not in known:
            problems.append(_problem(where, "unknown setting"))
            continue
        current = getattr(default, key)
        if dataclasses.is_dataclass(current):
            if isinstance(value, dict):
                changes[key] = _merge(current, value, f"{where}.", problems)
            else:
                problems.append(_problem(where, "must be a table"))
            continue
        accepted = _accept(current, value, where, problems)
        if accepted is not None:
            changes[key] = accepted
    return dataclasses.replace(default, **changes)


def _accept(current: object, value: object, where: str, problems: list[Problem]) -> object | None:
    ok, message = _check(current, value, where)
    if not ok:
        problems.append(_problem(where, message))
        return None
    if isinstance(value, list):
        return tuple(value)
    return value


def _check(current: object, value: object, where: str) -> tuple[bool, str]:
    """Whether `value` may replace `current`, and what to say if not."""
    if isinstance(current, int):
        # bool is an int in Python; a setting that is a number must not accept true/false.
        number = isinstance(value, int) and not isinstance(value, bool) and value >= 1
        return number, "must be a whole number of at least 1"
    if isinstance(current, tuple):
        words = isinstance(value, list) and all(isinstance(v, str) and v for v in value)
        return words, "must be a list of non-empty strings"
    if isinstance(current, str) and where in CHOICES:
        return value in CHOICES[where], "must be one of " + ", ".join(CHOICES[where])
    return False, "cannot be set"


def _problem(where: str, message: str) -> Problem:
    return Problem(where=SETTINGS_FILE, field=where, message=message)
