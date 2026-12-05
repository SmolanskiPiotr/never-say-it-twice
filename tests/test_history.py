"""Replacing a rule keeps a short history: the old text in `rejected`, and a `flips` count."""

from __future__ import annotations

import datetime as dt
import io
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli
from nsit.core import history as history_module
from nsit.core import tomlread
from nsit.core.history import carried, look_alikes, same_position
from nsit.core.model import Entry, Kind, Rejected
from nsit.core.settings import Settings
from nsit.core.validate import parse_entry
from nsit.io.store import MEMORY_DIR

SETTINGS = Settings()
DAY = dt.timedelta(days=1)
START = dt.datetime(2026, 12, 1, 9, 0, 0, tzinfo=dt.timezone.utc)
TABS = "Indent with tabs."
SPACES = "Indent with four spaces."
TWO = "Indent with two spaces."


def make(text: str, when: dt.datetime, why: str = "Because.", **changes: Any) -> Entry:
    raw: dict[str, Any] = {
        "id": "indent",
        "text": text,
        "why": why,
        "said_by": "Ann",
        "recorded_by": "Ann",
        "when_utc": when,
        "source": "said in review",
        "scope": {"paths": ["src/**"]},
    }
    raw.update(changes)
    entry, problems = parse_entry(Kind.CONVENTION, raw, SETTINGS)
    assert entry is not None, problems
    return entry


def texts(entry: Entry) -> list[str]:
    return [r.text for r in entry.rejected]


# --- core --------------------------------------------------------------------------------------


def test_changing_the_text_keeps_the_old_one_and_counts_a_flip() -> None:
    new = carried(make(TABS, START), make(SPACES, START + DAY, why="The formatter uses spaces."))
    assert new.text == SPACES
    assert new.flips == 1
    (old,) = new.rejected
    assert old == Rejected(TABS, START + DAY, "The formatter uses spaces.", "Ann")


def test_changing_only_the_reason_is_not_a_flip() -> None:
    new = carried(make(TABS, START), make("indent  with TABS", START + DAY, why="Clearer."))
    assert new.flips == 0
    assert new.rejected == ()
    assert new.why == "Clearer."


def test_flip_flopping_keeps_each_position_once_with_the_newest_reason() -> None:
    entry = make(TABS, START)
    for i, (text, why) in enumerate(
        [(SPACES, "Spaces 1."), (TABS, "Tabs 2."), (SPACES, "Spaces 3."), (TABS, "Tabs 4.")]
    ):
        entry = carried(entry, make(text, START + (i + 1) * DAY, why=why))
    assert entry.text == TABS
    assert entry.flips == 4
    (spaces,) = entry.rejected  # bounded by the alternatives, not the flips
    assert spaces.text == SPACES
    assert spaces.why == "Tabs 4."  # why it was last set aside
    assert spaces.when_utc == START + 4 * DAY


def test_an_old_rule_returning_leaves_the_rejected_list() -> None:
    entry = carried(make(TABS, START), make(SPACES, START + DAY))
    entry = carried(entry, make(TWO, START + 2 * DAY))
    assert texts(entry) == [TABS, SPACES]
    entry = carried(entry, make("indent with tabs", START + 3 * DAY))  # tabs come back
    assert texts(entry) == [SPACES, TWO]
    assert entry.flips == 3


def test_a_reason_given_for_the_old_text_wins() -> None:
    given = {"text": TABS, "when_utc": START + DAY, "why": "Tabs broke the diff view.", "by": "Bo"}
    new = carried(make(TABS, START), make(SPACES, START + DAY, rejected=[given]))
    (old,) = new.rejected
    assert old.why == "Tabs broke the diff view."
    assert old.by == "Bo"


def test_stored_positions_are_kept_when_the_new_entry_leaves_them_out() -> None:
    first = make(SPACES, START, rejected=[{"text": TWO, "when_utc": START, "why": "x", "by": "A"}])
    new = carried(first, make(TABS, START + DAY))
    assert texts(new) == [TWO, SPACES]


@pytest.mark.parametrize(
    ("a", "b", "same"),
    [
        (TABS, "indent with tabs", True),
        (TABS, "  Indent   with\ttabs.  ", True),
        (TABS, "Indent with tabs only.", False),
    ],
)
def test_same_position_ignores_spacing_case_and_a_final_stop(a: str, b: str, same: bool) -> None:
    assert same_position(a, b) is same


def test_a_merge_is_not_a_change_of_mind() -> None:
    old = carried(make(TABS, START), make(SPACES, START + DAY))
    other = carried(
        make("Wrap at 100.", START, id="wrap"), make("Wrap at 120.", START + DAY, id="wrap")
    )
    both = "Indent with four spaces and wrap at 120."
    new = carried(old, make(both, START + 2 * DAY), [other], stands=True)
    assert new.text == both
    assert new.flips == 2  # one from each rule's own past, none for the merge
    assert texts(new) == [TABS, "Wrap at 100."]  # neither merged text is "rejected"


def test_a_merge_back_to_a_rejected_position_takes_it_off_the_list() -> None:
    old = carried(make(TABS, START), make(SPACES, START + DAY))
    new = carried(
        old, make(TABS, START + 2 * DAY), [make("Wrap at 100.", START, id="wrap")], stands=True
    )
    assert texts(new) == []


# --- through mem replace -----------------------------------------------------------------------

RULE = """\
id = "indent"
text = "{text}"
why = "{why}"
said_by = "Ann"
source = "said in review"

[scope]
paths = ["src/**"]
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.name", "Ann"], check=True)
    return tmp_path


def mem(repo: Path, *argv: str, stdin: str = "") -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err, cwd=repo)
    return code, out.getvalue(), err.getvalue()


def stored(repo: Path) -> dict[str, Any]:
    text = (repo / MEMORY_DIR / Kind.CONVENTION.file_name).read_text(encoding="utf-8")
    (entry,) = tomlread.loads(text)["entry"]
    found: dict[str, Any] = entry
    return found


def test_mem_replace_keeps_the_history_and_prints_it(repo: Path) -> None:
    assert mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=TABS, why="A."))[0] == 0
    code, out, err = mem(repo, "replace", stdin=RULE.format(text=SPACES, why="The formatter."))
    assert code == 0, err
    entry = stored(repo)
    assert entry["flips"] == 1
    assert [r["text"] for r in entry["rejected"]] == [TABS]
    assert entry["rejected"][0]["why"] == "The formatter."
    assert "flips = 1" in out
    assert TABS in out


def test_mem_stamps_a_rejected_position_given_without_when_or_by(repo: Path) -> None:
    rule = RULE.format(text=SPACES, why="A.") + '\n[[rejected]]\ntext = "Tabs."\nwhy = "No."\n'
    code, _, err = mem(repo, "add", "--kind", "convention", stdin=rule)
    assert code == 0, err
    (position,) = stored(repo)["rejected"]
    assert position["by"] == "Ann"
    assert position["when_utc"].utcoffset().total_seconds() == 0


def test_flips_is_counted_by_mem_never_given(repo: Path) -> None:
    code, _, err = mem(
        repo, "add", "--kind", "convention", stdin="flips = 3\n" + RULE.format(text=TABS, why="A.")
    )
    assert code == cli.EXIT_REFUSED
    assert "Leave out flips" in err


def test_mem_replace_lists_a_reworded_rejected_position(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    mem(repo, "replace", stdin=RULE.format(text=TABS, why="B."))
    reworded = "Indent C# with four spaces, not tabs."
    code, out, _ = mem(repo, "replace", stdin=RULE.format(text=reworded, why="C."))
    assert code == 0
    assert "looks like positions indent set aside before" in out
    assert f"  - {SPACES}\n" in out
    assert f"  - {TABS}\n" not in out  # set aside by this very change: not a look-alike
    code, out, _ = mem(repo, "replace", stdin=RULE.format(text=SPACES, why="C."))
    assert "looks like" not in out  # brought back with its exact text: it left the list
    assert [r["text"] for r in stored(repo)["rejected"]] == [TABS, reworded]


def test_look_alikes_are_earlier_positions_sharing_most_words() -> None:
    old = carried(make(TABS, START), make(SPACES, START + DAY))
    back = carried(old, make("Indent with tabs, not spaces.", START + 2 * DAY))
    assert [p.text for p in look_alikes(old, back, SETTINGS.similar)] == [TABS]
    new = carried(old, make("Keep lines under 100 characters.", START + 2 * DAY))
    assert look_alikes(old, new, SETTINGS.similar) == []


# A rename that kept the text listed the rule's own rejected alternative as a look-alike and told
# Claude how to bring it back (docs/trials/java-loop-8.md, Bug 1).
EVEN = "Round amounts with RoundingMode.HALF_EVEN, once, at the end."
UP = "RoundingMode.HALF_UP"


def test_look_alikes_are_none_when_the_text_is_unchanged() -> None:
    gone = {"text": UP, "when_utc": START, "why": "Drift.", "by": "Ann"}
    old = make(EVEN, START, rejected=[gone])
    same = carried(old, make(EVEN + "\n", START + DAY, why="Said again."))
    assert look_alikes(old, same, SETTINGS.similar) == []
    back = carried(old, make("Round amounts with RoundingMode.HALF_UP.", START + DAY))
    assert [p.text for p in look_alikes(old, back, SETTINGS.similar)] == [UP]


def test_mem_replace_keeping_the_text_names_no_look_alike(repo: Path) -> None:
    rule = RULE.format(text=EVEN, why="A.") + (
        f'\n[[rejected]]\ntext = "{UP}"\nwhen_utc = 2026-10-20T09:00:00Z\n'
        'why = "Drift."\nby = "Ann"\n'
    )
    assert mem(repo, "add", "--kind", "convention", stdin=rule)[0] == 0
    code, out, err = mem(repo, "replace", stdin=rule.replace('"A."', '"A, said again."'))
    assert code == 0, err
    assert "looks like" not in out
    code, out, err = mem(
        repo, "replace", "--renamed-from", "indent", stdin=rule.replace('"indent"', '"rounding"')
    )
    assert code == 0, err
    assert "renamed indent to rounding" in out
    assert "looks like" not in out
    assert [r["text"] for r in stored(repo)["rejected"]] == [UP]


def test_mem_replace_merged_from_removes_the_other_rule_and_counts_no_flip(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    wrap = RULE.format(text="Wrap at 120.", why="B.").replace('"indent"', '"wrap"')
    code, _, err = mem(
        repo, "add", "--kind", "convention", "--different-because", "wrapping", stdin=wrap
    )
    assert code == 0, err
    both = "Indent with four spaces and wrap at 120."
    code, out, err = mem(
        repo, "replace", "--merged-from", "wrap", stdin=RULE.format(text=both, why="A and B.")
    )
    assert code == 0, err
    entry = stored(repo)  # exactly one entry left in the file
    assert entry["text"] == both
    assert "flips" not in entry
    assert "rejected" not in entry
    assert "merged wrap into indent" in out


def test_mem_replace_refuses_a_merge_from_an_unknown_or_the_same_rule(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    for other, says in (("nope", "nope"), ("indent", "into itself")):
        code, _, err = mem(
            repo, "replace", "--merged-from", other, stdin=RULE.format(text=TABS, why="B.")
        )
        assert code == cli.EXIT_REFUSED
        assert says in err
    assert stored(repo)["text"] == SPACES


def test_mem_replace_widened_counts_no_flip_and_rejects_nothing(repo: Path) -> None:
    # python-loop-1.md, Bug 3: adding a second cause to a rule isn't a change of mind
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    wider = "Indent with four spaces, and wrap at 120."
    code, _, err = mem(repo, "replace", "--widened", stdin=RULE.format(text=wider, why="A, B."))
    assert code == 0, err
    entry = stored(repo)
    assert entry["text"] == wider
    assert "flips" not in entry
    assert "rejected" not in entry


def test_mem_replace_widened_keeps_earlier_history(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    mem(repo, "replace", stdin=RULE.format(text=TABS, why="B."))  # a real flip
    wider = "Indent with tabs, and wrap at 120."
    code, _, err = mem(repo, "replace", "--widened", stdin=RULE.format(text=wider, why="B, C."))
    assert code == 0, err
    entry = stored(repo)
    assert entry["flips"] == 1
    assert [r["text"] for r in entry["rejected"]] == [SPACES]


def test_widened_keeps_the_stored_source() -> None:
    # node-loop-3.md, Bug 1: a widening replaced the person's words with a note about the change
    old = make(SPACES, START)
    new = make("Indent with four spaces, and wrap at 120.", START + DAY, source="wrap added")
    stored_entry = carried(old, new, stands=True)
    assert stored_entry.source == "said in review"
    assert stored_entry.text == new.text
    assert stored_entry.flips == 0
    assert stored_entry.rejected == ()


def test_mem_replace_widened_keeps_the_source_and_says_so(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    wider = "Indent with four spaces, and wrap at 120."
    rule = RULE.format(text=wider, why="A, B.").replace("said in review", "the macro was retired")
    code, out, err = mem(repo, "replace", "--widened", stdin=rule)
    assert code == 0, err
    entry = stored(repo)
    assert entry["text"] == wider
    assert entry["source"] == "said in review"
    assert "kept indent's source" in out
    assert "without --widened" in out


def test_mem_replace_widened_with_the_same_source_says_nothing_about_it(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    wider = "Indent with four spaces, and wrap at 120."
    code, out, err = mem(repo, "replace", "--widened", stdin=RULE.format(text=wider, why="A, B."))
    assert code == 0, err
    assert "kept indent's source" not in out


def test_a_plain_mem_replace_still_takes_the_new_source(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    rule = RULE.format(text=TABS, why="B.").replace("said in review", "we switched")
    code, out, err = mem(repo, "replace", stdin=rule)
    assert code == 0, err
    assert stored(repo)["source"] == "we switched"
    assert "kept indent's source" not in out


def test_merged_said_by_names_each_author_once() -> None:
    # python-loop-4.md, Bug 1: a merge of Hanne's and Oskar's rules said only "Hanne"
    new = make(TABS, START, said_by="Hanne")
    oskar = make("Wrap at 120.", START, id="wrap", said_by="Oskar")
    hanne = make("Docstrings first.", START, id="doc", said_by="hanne")
    assert history_module.merged_said_by(new, [oskar, hanne], 80) == "Hanne, Oskar"
    both = make(TABS, START, said_by="Oskar and Hanne")
    assert history_module.merged_said_by(both, [oskar], 80) == "Oskar and Hanne"
    assert history_module.merged_said_by(new, [oskar], 10) == "Hanne"  # wouldn't fit: unchanged


def test_mem_replace_merged_from_keeps_the_other_author_and_says_how_to_find_the_rule(
    repo: Path,
) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    wrap = (
        RULE.format(text="Wrap at 120.", why="B.")
        .replace('"indent"', '"wrap"')
        .replace('said_by = "Ann"', 'said_by = "Bo"')
    )
    code, _, err = mem(
        repo, "add", "--kind", "convention", "--different-because", "wrapping", stdin=wrap
    )
    assert code == 0, err
    both = "Indent with four spaces and wrap at 120."
    code, out, err = mem(
        repo, "replace", "--merged-from", "wrap", stdin=RULE.format(text=both, why="A and B.")
    )
    assert code == 0, err
    assert stored(repo)["said_by"] == "Ann, Bo"
    assert 'said_by is now "Ann, Bo"' in out
    assert "git log -S 'id = \"wrap\"' -- .memory" in out


def test_mem_replace_merged_from_says_when_an_author_did_not_fit(repo: Path) -> None:
    (repo / MEMORY_DIR).mkdir()
    (repo / MEMORY_DIR / "settings.toml").write_text("[limits]\nname_max_chars = 5\n")
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    wrap = (
        RULE.format(text="Wrap at 120.", why="B.")
        .replace('"indent"', '"wrap"')
        .replace('said_by = "Ann"', 'said_by = "Bo"')
    )
    mem(repo, "add", "--kind", "convention", "--different-because", "wrapping", stdin=wrap)
    code, out, err = mem(
        repo, "replace", "--merged-from", "wrap", stdin=RULE.format(text=TABS + " Wrap.", why="C.")
    )
    assert code == 0, err
    assert stored(repo)["said_by"] == "Ann"
    assert "wrap: said by Bo" in out


# --- renaming ----------------------------------------------------------------------------------
# Asked to rename round-eighths to round-quarters as its text changed, Claude went through
# `mem add --different-because` and `mem forget`: the flip was lost and the escape hatch was used
# for a rule that wasn't different (docs/trials/python-loop-7.md, Bug 1).


def renamed(text: str, why: str, new_id: str = "indentation") -> str:
    return RULE.format(text=text, why=why).replace('"indent"', f'"{new_id}"')


def test_mem_replace_renamed_from_keeps_the_history_under_the_new_id(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=TABS, why="A."))
    code, out, err = mem(
        repo, "replace", "--renamed-from", "indent", stdin=renamed(SPACES, "The formatter.")
    )
    assert code == 0, err
    entry = stored(repo)  # exactly one entry left, under the new id
    assert entry["id"] == "indentation"
    assert entry["flips"] == 1
    assert [r["text"] for r in entry["rejected"]] == [TABS]
    assert "renamed indent to indentation" in out
    assert "git log -S 'id = \"indent\"' -- .memory" in out


def test_mem_replace_renamed_from_with_widened_counts_no_flip(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    wider = "Indent with four spaces, and wrap at 120."
    code, _, err = mem(
        repo,
        "replace",
        "--renamed-from",
        "indent",
        "--widened",
        stdin=renamed(wider, "A, B."),
    )
    assert code == 0, err
    entry = stored(repo)
    assert (entry["id"], entry["text"], entry["source"]) == ("indentation", wider, "said in review")
    assert "flips" not in entry


def test_mem_replace_renamed_from_keeps_the_rules_place_in_the_file(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=TABS, why="A."))
    wrap = RULE.format(text="Wrap at 120.", why="B.").replace('"indent"', '"wrap"')
    mem(repo, "add", "--kind", "convention", "--different-because", "wrapping", stdin=wrap)
    code, _, err = mem(repo, "replace", "--renamed-from", "indent", stdin=renamed(SPACES, "C."))
    assert code == 0, err
    text = (repo / MEMORY_DIR / Kind.CONVENTION.file_name).read_text(encoding="utf-8")
    ids = [e["id"] for e in tomlread.loads(text)["entry"]]
    assert ids == ["indentation", "wrap"]


def test_mem_replace_renamed_from_refuses_an_unknown_same_or_taken_id(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=TABS, why="A."))
    wrap = RULE.format(text="Wrap at 120.", why="B.").replace('"indent"', '"wrap"')
    mem(repo, "add", "--kind", "convention", "--different-because", "wrapping", stdin=wrap)
    for old, new_id, says in (
        ("nope", "indentation", "No entry has the id nope"),
        ("indent", "indent", "already its id"),
        ("indent", "wrap", "already a rule"),
    ):
        code, _, err = mem(
            repo, "replace", "--renamed-from", old, stdin=renamed(SPACES, "C.", new_id)
        )
        assert code == cli.EXIT_REFUSED, (old, new_id)
        assert says in err, err
    text = (repo / MEMORY_DIR / Kind.CONVENTION.file_name).read_text(encoding="utf-8")
    assert [e["text"] for e in tomlread.loads(text)["entry"]] == [TABS, "Wrap at 120."]


def test_mem_replace_renamed_from_refuses_an_id_in_another_kind(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=TABS, why="A."))
    gotcha = RULE.format(text="Make fails here.", why="B.").replace('"indent"', '"indentation"')
    mem(repo, "add", "--kind", "gotcha", "--different-because", "a gotcha", stdin=gotcha)
    code, _, err = mem(repo, "replace", "--renamed-from", "indent", stdin=renamed(SPACES, "C."))
    assert code == cli.EXIT_REFUSED
    assert "already a rule in gotcha" in err


def test_renamed_from_and_merged_from_go_together(repo: Path) -> None:
    # a merge into a new id (python-loop-7 follow-up; docs/consolidation-review.md, section 1)
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    wrap = RULE.format(text="Wrap at 120.", why="B.").replace('"indent"', '"wrap"')
    wrap = wrap.replace('said_by = "Ann"', 'said_by = "Bo"')
    mem(repo, "add", "--kind", "convention", "--different-because", "wrapping", stdin=wrap)
    both = "Indent with four spaces and wrap at 120."
    code, out, err = mem(
        repo,
        "replace",
        "--renamed-from",
        "indent",
        "--merged-from",
        "wrap",
        stdin=renamed(both, "A and B."),
    )
    assert code == 0, err
    entry = stored(repo)  # one entry left, under the new id
    assert (entry["id"], entry["text"], entry["said_by"]) == ("indentation", both, "Ann, Bo")
    assert "flips" not in entry
    assert "rejected" not in entry
    assert "renamed indent to indentation" in out
    assert "merged wrap into indentation" in out


def test_a_merge_cannot_take_in_the_rule_it_renames(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    code, _, err = mem(
        repo,
        "replace",
        "--renamed-from",
        "indent",
        "--merged-from",
        "indent",
        stdin=renamed(SPACES, "A."),
    )
    assert code == cli.EXIT_REFUSED
    assert "can't be merged into itself" in err


def test_a_merge_keeps_the_stored_source_and_says_so(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=RULE.format(text=SPACES, why="A."))
    wrap = RULE.format(text="Wrap at 120.", why="B.").replace('"indent"', '"wrap"')
    mem(repo, "add", "--kind", "convention", "--different-because", "wrapping", stdin=wrap)
    both = RULE.format(text="Indent with four spaces and wrap at 120.", why="A and B.")
    both = both.replace("said in review", "merge those two")
    code, out, err = mem(repo, "replace", "--merged-from", "wrap", "--widened", stdin=both)
    assert code == 0, err
    assert stored(repo)["source"] == "said in review"
    assert "a merge keeps what was said" in out
