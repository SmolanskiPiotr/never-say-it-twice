from __future__ import annotations

import pytest

from nsit.core.blocks import RuleFile, split

HAND_FORMATTED = """\
# Gotchas for the Bookshelf repo.
# Kept by never-say-it-twice; edit with care.

[[entry]]
id = "build-needs-solution"
text   =   "Build with ./build.sh, not plain dotnet build."   # aligned by hand
why = '''
The root holds two solutions, so plain `dotnet build` stops with MSB1011.
'''
said_by = "Piotr"
recorded_by = "Piotr"
when_utc = 2026-12-04T12:13:37Z
source = "failure"
trigger = { command_regex = "^dotnet build$" }


# The tests are a console app.
[[ entry ]]  # spaces inside the brackets are valid TOML
id = "tests-are-console"
text = "Run ./run-tests.sh; dotnet test finds nothing."
why = "No test framework, so no NuGet download."
said_by = "Piotr"
recorded_by = "Piotr"
when_utc = 2026-12-04T12:20:00Z
source = "dotnet test ran zero tests"
scope = { task = "running the tests" }

[[entry.rejected]]
text = "Add xUnit"
when_utc = 2026-12-04T12:21:00Z
why = "Needs a NuGet download."
by = "Piotr"
"""


def roundtrip(text: str) -> RuleFile:
    rule_file, problems = split(text, "gotchas.toml")
    assert problems == []
    assert rule_file is not None
    assert rule_file.join() == text
    return rule_file


def test_hand_formatted_file_round_trips_byte_for_byte() -> None:
    rule_file = roundtrip(HAND_FORMATTED)
    assert [b.raw["id"] for b in rule_file.blocks] == [
        "build-needs-solution",
        "tests-are-console",
    ]
    assert rule_file.preamble.startswith("# Gotchas for the Bookshelf repo.")


def test_comment_right_above_a_header_belongs_to_that_block() -> None:
    first, second = roundtrip(HAND_FORMATTED).blocks
    assert second.text.startswith("# The tests are a console app.\n[[ entry ]]")
    assert first.text.endswith('"^dotnet build$" }\n\n\n')  # blank lines stay above


def test_subtables_stay_inside_their_entry() -> None:
    second = roundtrip(HAND_FORMATTED).blocks[1]
    assert second.raw["rejected"] == [
        {
            "text": "Add xUnit",
            "when_utc": second.raw["rejected"][0]["when_utc"],
            "why": "Needs a NuGet download.",
            "by": "Piotr",
        }
    ]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "# only a comment\n",
        "\n\n",
        '[[entry]]\nid = "a"',  # no newline at the end
        '[[entry]]\r\nid = "a"\r\n\r\n[[entry]]\r\nid = "b"\r\n',  # Windows line endings
        '# top\n\n[[entry]]\nid = "a"\n# trailing comment\n',
        '[[entry]]\nid = "a"\n[[entry]]\nid = "b"\n[[entry]]\nid = "c"\n',
        '[[entry]]\nid = "a"\nwhy = """\nhas # a hash and [brackets]\n"""\n',
    ],
)
def test_round_trips(text: str) -> None:
    roundtrip(text)


def test_an_empty_file_has_no_blocks() -> None:
    assert roundtrip("").blocks == ()
    assert roundtrip("# nothing yet\n").preamble == "# nothing yet\n"


def test_a_comment_block_after_the_preamble_gap_stays_in_the_preamble() -> None:
    rule_file = roundtrip('# title\n\n[[entry]]\nid = "a"\n')
    assert rule_file.preamble == "# title\n\n"


def test_a_comment_touching_the_first_header_belongs_to_the_first_block() -> None:
    rule_file = roundtrip('# about a\n[[entry]]\nid = "a"\n')
    assert rule_file.preamble == ""
    assert rule_file.blocks[0].text.startswith("# about a\n")


# --- refused, never guessed at -----------------------------------------------------------------


def only_problem(text: str) -> str:
    rule_file, problems = split(text, "gotchas.toml")
    assert rule_file is None
    assert len(problems) == 1
    assert problems[0].where == "gotchas.toml"
    return problems[0].message


def test_invalid_toml_is_reported() -> None:
    assert "not valid TOML" in only_problem("[[entry]]\nid = \n")


def test_keys_before_the_first_entry_are_refused() -> None:
    assert "found: version" in only_problem('version = 1\n[[entry]]\nid = "a"\n')


def test_other_tables_are_refused() -> None:
    assert "only [[entry]] blocks" in only_problem('[meta]\nx = 1\n[[entry]]\nid = "a"\n')


def test_entry_as_a_plain_table_is_refused() -> None:
    assert "[[entry]] blocks" in only_problem('[entry]\nid = "a"\n')


def test_a_header_inside_a_multiline_string_is_refused_not_split() -> None:
    text = '[[entry]]\nid = "a"\nwhy = """\n[[entry]]\n"""\n'
    assert "can't be split" in only_problem(text)
