from __future__ import annotations

import datetime as dt
import shlex
from dataclasses import replace
from typing import Any

import pytest

from nsit.core import settings as settings_module
from nsit.core import tomlread
from nsit.core.model import Entry, ExpiryKind, Kind, Scope, Strength, Trigger, TriggerKind
from nsit.core.problems import Problem, Severity
from nsit.core.settings import Settings
from nsit.core.validate import check_kind, parse_entry
from nsit.io.clock import now_utc
from nsit.trust_command import command_for

UTC = dt.timezone.utc
WHEN = dt.datetime(2026, 12, 4, 12, 13, 37, tzinfo=UTC)
SETTINGS = Settings()


def base(**changes: Any) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "id": "style-utc",
        "text": "Store every timestamp in UTC.",
        "why": "The servers run in three time zones.",
        "said_by": "Piotr",
        "recorded_by": "Piotr",
        "when_utc": WHEN,
        "source": "the servers are in three zones, so UTC everywhere",
    }
    raw.update(changes)
    return {k: v for k, v in raw.items() if v is not None}


def parse(kind: Kind, raw: dict[str, Any]) -> tuple[Entry | None, list[Problem]]:
    return parse_entry(kind, raw, SETTINGS)


def errors(problems: list[Problem]) -> list[str]:
    return [f"{p.field}: {p.message}" for p in problems if p.severity is Severity.ERROR]


def warnings(problems: list[Problem]) -> list[str]:
    return [p.field for p in problems if p.severity is Severity.WARNING]


# --- a valid entry of every kind ---------------------------------------------------------------

VALID = {
    Kind.PRINCIPLE: base(),
    Kind.DECISION: base(
        rejected=[{"text": "Local time", "when_utc": WHEN, "why": "Ambiguous.", "by": "Ann"}]
    ),
    Kind.CONVENTION: base(scope={"paths": ["migrations/**"]}),
    Kind.GOTCHA: base(trigger={"command_regex": r"^dotnet build$"}),
    Kind.TOOLING: base(),
    Kind.CONSTRAINT: base(scope={"paths": ["src/**"]}, expires={"branch_merged": "redesign"}),
}


@pytest.mark.parametrize("kind", list(Kind))
def test_a_valid_entry_of_every_kind(kind: Kind) -> None:
    entry, problems = parse(kind, VALID[kind])
    assert errors(problems) == []
    assert warnings(problems) == []
    assert entry is not None
    assert entry.kind is kind
    assert entry.strength is Strength.REMIND
    assert entry.when_utc == WHEN


def test_the_kind_is_the_file() -> None:
    assert [k.file_name for k in Kind] == [
        "principles.toml",
        "decisions.toml",
        "conventions.toml",
        "gotchas.toml",
        "tooling.toml",
        "constraints.toml",
    ]


def test_an_entry_read_from_toml() -> None:
    text = """
[[entry]]
id = "migrations-append-only"
text = "Never edit a merged migration; add a new one."
why = "Deployed databases have already run the old one."
said_by = "Piotr"
recorded_by = "Piotr"
when_utc = 2026-12-04T12:13:37Z
source = "never touch 0001 again"
scope = { paths = ["migrations/**"] }
trigger = { path_glob = "migrations/*.sql" }
strength = "block"
"""
    (raw,) = tomlread.loads(text)["entry"]
    entry, problems = parse(Kind.CONVENTION, raw)
    assert errors(problems) == []
    assert entry is not None
    assert entry.strength is Strength.BLOCK
    assert entry.trigger is not None
    assert entry.trigger.kind is TriggerKind.PATH_GLOB
    assert entry.scope.paths == ("migrations/**",)


# --- the rule each kind adds -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kind", "raw", "expected"),
    [
        (Kind.PRINCIPLE, base(scope={"paths": ["src/**"]}), "scope"),
        (Kind.PRINCIPLE, base(trigger={"path_glob": "*.cs"}), "scope"),
        (Kind.CONVENTION, base(), "scope"),
        (Kind.GOTCHA, base(), "scope"),
        (Kind.CONSTRAINT, base(scope={"paths": ["src/**"]}), "expires"),
    ],
)
def test_kind_rules(kind: Kind, raw: dict[str, Any], expected: str) -> None:
    entry, problems = parse(kind, raw)
    assert entry is None
    assert [e.split(":")[0] for e in errors(problems)] == [expected]


def test_a_gotcha_may_use_a_scope_instead_of_a_trigger() -> None:
    entry, problems = parse(Kind.GOTCHA, base(scope={"task": "running the tests"}))
    assert entry is not None
    assert errors(problems) == []


def test_a_decision_without_rejected_alternatives_is_only_a_warning() -> None:
    entry, problems = parse(Kind.DECISION, base())
    assert entry is not None
    assert warnings(problems) == ["rejected"]


# --- required fields, ids, lengths, names -------------------------------------------------------


@pytest.mark.parametrize(
    "field", ["id", "text", "why", "said_by", "recorded_by", "when_utc", "source"]
)
def test_every_required_field(field: str) -> None:
    entry, problems = parse(Kind.TOOLING, base(**{field: None}))
    assert entry is None
    assert f"{field}: is required" in errors(problems)


@pytest.mark.parametrize("bad", ["Style_UTC", "style utc", "-style", "style--utc", "style-"])
def test_ids_are_kebab_case_slugs(bad: str) -> None:
    entry, _ = parse(Kind.TOOLING, base(id=bad))
    assert entry is None


@pytest.mark.parametrize(
    ("field", "limit"),
    [
        ("id", SETTINGS.limits.id_max_chars),
        ("text", SETTINGS.limits.text_max_chars),
        ("why", SETTINGS.limits.why_max_chars),
        ("source", SETTINGS.limits.source_max_chars),
    ],
)
def test_length_limits(field: str, limit: int) -> None:
    at_limit = "a" * limit
    over = "a" * (limit + 1)
    assert parse(Kind.TOOLING, base(**{field: at_limit}))[0] is not None
    entry, problems = parse(Kind.TOOLING, base(**{field: over}))
    assert entry is None
    assert any(f"the limit is {limit}" in e for e in errors(problems))


def test_limits_come_from_settings() -> None:
    tight, _ = settings_module.load({"limits": {"text_max_chars": 10}})
    entry, _ = parse_entry(Kind.TOOLING, base(text="eleven char"), tight)
    assert entry is None


def test_names_are_never_email_addresses() -> None:
    entry, problems = parse(Kind.TOOLING, base(said_by="sam@example.com"))
    assert entry is None
    assert any("email" in e for e in errors(problems))


def test_blank_strings_are_refused() -> None:
    entry, _ = parse(Kind.TOOLING, base(why="   "))
    assert entry is None


# --- UTC only ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [
        dt.datetime(2026, 12, 4, 12, 0, 0),  # naive: local time
        dt.datetime(2026, 12, 4, 12, 0, 0, tzinfo=dt.timezone(dt.timedelta(hours=1))),
        dt.date(2026, 12, 4),
        "2026-12-04T12:00:00Z",  # a string, not a TOML datetime
    ],
)
def test_only_utc_timestamps(value: object) -> None:
    entry, problems = parse(Kind.TOOLING, base(when_utc=value))
    assert entry is None
    assert any(e.startswith("when_utc") for e in errors(problems))


def test_utc_from_toml_text() -> None:
    for text, ok in [
        ("t = 2026-12-04T12:00:00Z", True),
        ("t = 2026-12-04T12:00:00+00:00", True),
        ("t = 2026-12-04T12:00:00", False),
        ("t = 2026-12-04T13:00:00+01:00", False),
    ]:
        entry, _ = parse(Kind.TOOLING, base(when_utc=tomlread.loads(text)["t"]))
        assert (entry is not None) is ok, text


def test_rejected_times_are_utc_too() -> None:
    bad = [{"text": "x", "when_utc": dt.datetime(2026, 1, 1), "why": "y", "by": "Ann"}]
    entry, problems = parse(Kind.DECISION, base(rejected=bad))
    assert entry is None
    assert any(p.where == "style-utc.rejected[0]" for p in problems)


# --- scope, trigger, expiry, strength ----------------------------------------------------------


def test_bad_regexes_are_refused() -> None:
    assert parse(Kind.GOTCHA, base(trigger={"command_regex": "("}))[0] is None
    assert parse(Kind.CONVENTION, base(scope={"content": "[a-"}))[0] is None


def test_a_trigger_has_exactly_one_kind() -> None:
    two = {"command_regex": "x", "path_glob": "y"}
    assert parse(Kind.GOTCHA, base(trigger=two))[0] is None
    assert parse(Kind.GOTCHA, base(trigger={"filename": "x"}))[0] is None


def test_unknown_scope_fields_are_refused() -> None:
    assert parse(Kind.CONVENTION, base(scope={"path": ["src/**"]}))[0] is None


@pytest.mark.parametrize(
    ("expires", "kind"),
    [
        ({"date_after": WHEN}, ExpiryKind.DATE_AFTER),
        ({"branch_merged": "redesign"}, ExpiryKind.BRANCH_MERGED),
        ({"anchor_gone": "CataloguePage.Render"}, ExpiryKind.ANCHOR_GONE),
        ({"file_contains": {"path": "README.md", "text": "v2"}}, ExpiryKind.FILE_CONTAINS),
    ],
)
def test_expiry_kinds(expires: dict[str, Any], kind: ExpiryKind) -> None:
    entry, problems = parse(Kind.CONSTRAINT, base(scope={"paths": ["x"]}, expires=expires))
    assert errors(problems) == []
    assert entry is not None
    assert entry.expires is not None
    assert entry.expires.kind is kind


def test_a_date_expiry_must_be_utc() -> None:
    expires = {"date_after": dt.datetime(2026, 12, 20)}
    assert parse(Kind.CONSTRAINT, base(scope={"paths": ["x"]}, expires=expires))[0] is None


def test_strength_check_needs_a_check_script() -> None:
    entry, problems = parse(Kind.TOOLING, base(strength="check"))
    assert entry is None
    assert "check: strength = check needs a check script" in errors(problems)
    entry, _ = parse(Kind.TOOLING, base(strength="check", check=".memory/checks/frees.py"))
    assert entry is not None


@pytest.mark.parametrize(
    "check",
    [
        "./run-tests.sh",  # a shell command: the trust list couldn't cover what it runs
        ".memory/checks/../../evil.py",
        ".memory/checks/frees.sh",
        "/opt/frees.py",
        ".memory/checks//frees.py",
        # shell characters: the path goes into a command the person pastes into a terminal
        ".memory/checks/a;rm -rf ~;b.py",
        ".memory/checks/a$(curl x|sh).py",
        ".memory/checks/a`id`.py",
        ".memory/checks/a\nrm x\n#.py",
        ".memory/checks/a b.py",
        ".memory/checks/a'b.py",
        ".memory/checks/a\\b.py",
    ],
)
def test_a_check_is_a_python_script_in_memory_checks(check: str) -> None:
    entry, problems = parse(Kind.TOOLING, base(strength="check", check=check))
    assert entry is None
    assert any(".memory/checks/<id>.py" in e for e in errors(problems))


def test_a_block_needs_something_to_match() -> None:
    assert parse(Kind.TOOLING, base(strength="block"))[0] is None
    entry, _ = parse(Kind.TOOLING, base(strength="block", trigger={"command_regex": "^x"}))
    assert entry is not None


def test_an_unknown_strength_is_refused() -> None:
    assert parse(Kind.TOOLING, base(strength="shout"))[0] is None


def test_unknown_fields_are_kept_with_a_warning() -> None:
    entry, problems = parse(Kind.TOOLING, base(owner_team="billing"))
    assert entry is not None
    assert entry.extra == {"owner_team": "billing"}
    assert warnings(problems) == ["owner_team"]


@pytest.mark.parametrize("flips", [-1, True, "2"])
def test_flips_is_a_count(flips: object) -> None:
    assert parse(Kind.TOOLING, base(flips=flips))[0] is None


# --- across a kind -----------------------------------------------------------------------------


def test_duplicate_ids_are_reported() -> None:
    entry, _ = parse(Kind.TOOLING, base())
    assert entry is not None
    problems = check_kind(Kind.TOOLING, [entry, entry], SETTINGS)
    assert [(p.where, p.severity) for p in problems] == [("style-utc", Severity.ERROR)]


def test_a_kind_over_budget_is_a_warning() -> None:
    entries = []
    for i in range(SETTINGS.budgets.principle + 1):
        entry, _ = parse(Kind.PRINCIPLE, base(id=f"rule-{i}"))
        assert entry is not None
        entries.append(entry)
    problems = check_kind(Kind.PRINCIPLE, entries, SETTINGS)
    assert [(p.where, p.severity) for p in problems] == [("principles.toml", Severity.WARNING)]
    assert check_kind(Kind.PRINCIPLE, entries[:-1], SETTINGS) == []


# --- the clock ---------------------------------------------------------------------------------


def test_now_is_utc_to_the_second() -> None:
    now = now_utc()
    assert now.utcoffset() == dt.timedelta(0)
    assert now.microsecond == 0


def test_what_an_entry_points_at_combines_its_scope_and_trigger() -> None:
    base = Entry(
        kind=Kind.GOTCHA,
        id="x",
        text="T.",
        why="W.",
        said_by="Ann",
        recorded_by="Ann",
        when_utc=dt.datetime(2026, 12, 4, tzinfo=dt.timezone.utc),
        source="s",
        scope=Scope(paths=("src/**",), content="class \\w+"),
    )
    assert base.path_globs() == ("src/**",)
    assert base.content_patterns() == ("class \\w+",)
    assert base.command_pattern() is None
    by_glob = replace(base, trigger=Trigger(TriggerKind.PATH_GLOB, "*.sql"))
    assert by_glob.path_globs() == ("src/**", "*.sql")
    by_content = replace(base, trigger=Trigger(TriggerKind.CONTENT_REGEX, "TODO"))
    assert by_content.content_patterns() == ("class \\w+", "TODO")
    by_command = replace(base, trigger=Trigger(TriggerKind.COMMAND_REGEX, "^make$"))
    assert by_command.command_pattern() == "^make$"
    assert by_command.path_globs() == ("src/**",)


def test_the_approval_command_is_quoted() -> None:
    command = command_for(".memory/checks/frees.py")
    assert command.endswith(" trust .memory/checks/frees.py")
    # Defence in depth: even a path that slipped past validation stays one argument.
    assert shlex.split(command_for(".memory/checks/a;rm x.py"))[-1] == ".memory/checks/a;rm x.py"


# --- committed_only (docs/trials/python-medium.md, Bug 1) --------------------------------------


def test_committed_only_narrows_paths() -> None:
    entry, problems = parse(
        Kind.CONVENTION, base(scope={"paths": ["migrations/**"], "committed_only": True})
    )
    assert errors(problems) == []
    assert entry is not None
    assert entry.scope.committed_only


@pytest.mark.parametrize(
    ("scope", "field"),
    [
        ({"content": "x", "committed_only": True}, "scope.committed_only"),  # needs paths
        ({"paths": ["migrations/**"], "committed_only": "yes"}, "committed_only"),
    ],
)
def test_committed_only_must_be_a_flag_on_paths(scope: dict[str, Any], field: str) -> None:
    _, problems = parse(Kind.CONVENTION, base(scope=scope))
    assert any(e.startswith(f"{field}:") for e in errors(problems)), errors(problems)


def test_a_retired_setting_is_skipped_quietly_and_an_unknown_one_is_not() -> None:
    # [stale] max_files_scanned did nothing after 0.14.0, but older `mem init` files list it
    _, problems = settings_module.load({"stale": {"max_files_scanned": 10}})
    assert problems == []
    _, problems = settings_module.load({"stail": {}})
    assert [p.message for p in problems] == ["unknown setting"]
