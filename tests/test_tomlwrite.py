from __future__ import annotations

import datetime as dt
import math

import pytest

from nsit.core import tomlread
from nsit.core.blocks import split
from nsit.core.model import Entry, Kind
from nsit.core.settings import Settings
from nsit.core.tomlwrite import render_entry, render_value
from nsit.core.validate import parse_entry

UTC = dt.timezone.utc
SETTINGS = Settings()

MINIMAL = """\
[[entry]]
id = "style-utc"
text = "Store every timestamp in UTC."
why = "The servers run in three time zones."
said_by = "Piotr"
recorded_by = "Piotr"
when_utc = 2026-12-04T12:13:37Z
source = "the servers are in three zones, so UTC everywhere"
"""

FULL = """\
[[entry]]
id = "catalogue-hands-off"
text = "Don't change CataloguePage.cs until the redesign branch is merged."
why = "The redesign rewrites it; changes here would conflict."
said_by = "Ann"
recorded_by = "Piotr"
when_utc = 2026-12-04T12:13:37Z
source = "leave that page alone until the redesign is merged"
scope = { paths = ["src/Bookshelf.Api/CataloguePage.cs", "src/**/*.cshtml"], content = 'class\\s+CataloguePage', task = "changing the catalogue page" }
anchors = ["CataloguePage.Render"]
trigger = { path_glob = "src/Bookshelf.Api/CataloguePage.cs" }
strength = "check"
check = ".memory/checks/catalogue-hands-off.py"
expires = { branch_merged = "redesign" }
flips = 2
rejected = [
  { text = "Edit it now and merge later", when_utc = 2026-12-03T09:00:00Z, why = "Too many conflicts.", by = "Ann" },
  { text = "Freeze the whole API", when_utc = 2026-12-03T09:05:00Z, why = "Too broad.", by = "Piotr" },
]
owner_team = "web"
"review interval" = 30
"""

CANONICAL = [
    (Kind.PRINCIPLE, MINIMAL),
    (Kind.CONSTRAINT, FULL),
    (
        Kind.CONSTRAINT,
        MINIMAL.replace(
            'source = "the servers are in three zones, so UTC everywhere"\n',
            'source = "commit 1a2b3c4"\nscope = { task = "deploying" }\n'
            "expires = { date_after = 2026-12-20T00:00:00Z }\n",
        ),
    ),
    (
        Kind.CONSTRAINT,
        MINIMAL.replace(
            'source = "the servers are in three zones, so UTC everywhere"\n',
            'source = "failure"\nscope = { paths = ["README.md"] }\n'
            'expires = { file_contains = { path = "README.md", text = "v2 shipped" } }\n',
        ),
    ),
    (
        Kind.GOTCHA,
        MINIMAL.replace(
            'source = "the servers are in three zones, so UTC everywhere"\n',
            "source = \"failure\"\ntrigger = { command_regex = '^dotnet\\s+build$' }\n"
            'strength = "block"\n',
        ),
    ),
]


def parse_block(text: str, kind: Kind) -> Entry:
    rule_file, problems = split(text, kind.file_name)
    assert problems == [], problems
    assert rule_file is not None
    (block,) = rule_file.blocks
    entry, entry_problems = parse_entry(kind, block.raw, SETTINGS)
    assert entry is not None, entry_problems
    return entry


@pytest.mark.parametrize(("kind", "text"), CANONICAL)
def test_a_canonical_block_is_written_back_byte_for_byte(kind: Kind, text: str) -> None:
    assert render_entry(parse_block(text, kind)) == text


@pytest.mark.parametrize(("kind", "text"), CANONICAL)
def test_writing_then_reading_gives_the_same_entry(kind: Kind, text: str) -> None:
    entry = parse_block(text, kind)
    assert parse_block(render_entry(entry), kind) == entry


def test_hand_formatting_becomes_canonical() -> None:
    hand = """\
[[ entry ]]   # tidy me
source="the servers are in three zones, so UTC everywhere"
id   = "style-utc"
text = 'Store every timestamp in UTC.'
why = \"\"\"The servers run in three time zones.\"\"\"
said_by = "Piotr"
recorded_by = "Piotr"
when_utc = 2026-12-04T12:13:37+00:00
strength = "remind"
flips = 0
anchors = []
"""
    assert render_entry(parse_block(hand, Kind.PRINCIPLE)) == MINIMAL


def test_unknown_fields_come_last_sorted_and_survive() -> None:
    entry = parse_block(FULL, Kind.CONSTRAINT)
    assert entry.extra == {"owner_team": "web", "review interval": 30}
    assert render_entry(entry).endswith('owner_team = "web"\n"review interval" = 30\n')


# --- one value of each type --------------------------------------------------------------------

VALUES = [
    ("plain", '"plain"'),
    ("", '""'),
    ('say "hi"', '"say \\"hi\\""'),
    ("tab\there", '"tab\\there"'),
    ("two\nlines", '"two\\nlines"'),
    ("bell\x07", '"bell\\u0007"'),
    ("del\x7f", '"del\\u007F"'),
    ("zażółć ✓", '"zażółć ✓"'),
    (r"^dotnet\s+build$", r"'^dotnet\s+build$'"),  # a regex: literal string
    ("it's a\\b", '"it\'s a\\\\b"'),  # backslash and quote: basic string
    ("back\\slash\nnewline", '"back\\\\slash\\nnewline"'),
    (0, "0"),
    (-42, "-42"),
    (True, "true"),
    (False, "false"),
    (1.5, "1.5"),
    (1e100, "1e+100"),
    (float("inf"), "inf"),
    (float("-inf"), "-inf"),
    (float("nan"), "nan"),
    (dt.datetime(2026, 12, 4, 12, 13, 37, tzinfo=UTC), "2026-12-04T12:13:37Z"),
    (dt.datetime(2026, 12, 4, 12, 13, 37, 250000, tzinfo=UTC), "2026-12-04T12:13:37.250000Z"),
    (dt.date(2026, 12, 4), "2026-12-04"),
    (dt.time(9, 30), "09:30:00"),
    ([], "[]"),
    (["a", "b"], '["a", "b"]'),
    ([1, [2, 3]], "[1, [2, 3]]"),
    ({}, "{}"),
    ({"a": 1, "b c": "d"}, '{ a = 1, "b c" = "d" }'),
    ({"outer": {"inner": True}}, "{ outer = { inner = true } }"),
]


@pytest.mark.parametrize(("value", "expected"), VALUES)
def test_each_value_type(value: object, expected: str) -> None:
    assert render_value(value) == expected


@pytest.mark.parametrize(("value", "_"), VALUES)
def test_each_value_reads_back_the_same(value: object, _: str) -> None:
    parsed = tomlread.loads(f"v = {render_value(value)}")["v"]
    if isinstance(value, float) and math.isnan(value):  # nan is never equal to itself
        assert math.isnan(parsed)
    else:
        assert parsed == value


def test_unwritable_values_are_an_error() -> None:
    with pytest.raises(TypeError):
        render_value(object())


def test_committed_only_is_written_and_read_back() -> None:
    text = (
        '[[entry]]\nid = "migrations-frozen"\ntext = "Never edit an old migration."\n'
        'why = "Shops ran them."\nsaid_by = "Cara"\nrecorded_by = "Cara"\n'
        'when_utc = 2026-12-05T16:00:00Z\nsource = "said"\n'
        'scope = { paths = ["migrations/**"], committed_only = true }\nstrength = "block"\n'
    )
    entry = parse_block(text, Kind.CONVENTION)
    assert entry.scope.committed_only
    assert "committed_only = true" in render_entry(entry)
    assert parse_block(render_entry(entry), Kind.CONVENTION) == entry
