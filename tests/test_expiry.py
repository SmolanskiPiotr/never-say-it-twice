"""Expiry: the pure verdicts with faked facts, then the facts gathered from real git repos."""

from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from nsit.core.expiry import Facts, Needs, State, named_in_merge, needs, verdict
from nsit.core.model import Entry, Kind
from nsit.core.settings import Settings
from nsit.core.validate import parse_entry
from nsit.io import expiry_facts

SETTINGS = Settings()
WHEN = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
NOW = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)


def constraint(entry_id: str, expires: dict[str, Any], **extra: Any) -> Entry:
    raw: dict[str, Any] = {
        "id": entry_id,
        "text": f"Rule {entry_id}.",
        "why": f"Reason for {entry_id}.",
        "said_by": "Ann",
        "recorded_by": "Piotr",
        "when_utc": WHEN,
        "source": "said in passing",
        "expires": expires,
        **extra,
    }
    entry, problems = parse_entry(Kind.CONSTRAINT, raw, SETTINGS)
    assert entry is not None, problems
    return entry


BY_DATE = constraint("freeze", {"date_after": datetime(2026, 12, 8, tzinfo=timezone.utc)})
BY_BRANCH = constraint("leave-page", {"branch_merged": "redesign"})
# An anchor is literal text that appears in the code, not a symbol path.
BY_ANCHOR = constraint("old-render", {"anchor_gone": "void Render("})
BY_FILE = constraint("flag-off", {"file_contains": {"path": "flags.txt", "text": "new_ui=on"}})


# --- verdicts with faked facts ------------------------------------------------------------------


def test_a_date_passes() -> None:
    assert verdict(BY_DATE, Facts(NOW)) is State.EXPIRED
    assert verdict(BY_DATE, Facts(datetime(2026, 12, 7, tzinfo=timezone.utc))) is State.ACTIVE


@pytest.mark.parametrize(
    ("merged", "expected"),
    [({"redesign": True}, State.EXPIRED), ({"redesign": False}, State.ACTIVE), ({}, State.UNKNOWN)],
)
def test_a_branch_merges(merged: dict[str, bool], expected: State) -> None:
    assert verdict(BY_BRANCH, Facts(NOW, merged=merged)) is expected


@pytest.mark.parametrize(
    ("present", "expected"),
    [
        ({"void Render(": False}, State.EXPIRED),
        ({"void Render(": True}, State.ACTIVE),
        ({}, State.UNKNOWN),
    ],
)
def test_an_anchor_goes(present: dict[str, bool], expected: State) -> None:
    assert verdict(BY_ANCHOR, Facts(NOW, present=present)) is expected


@pytest.mark.parametrize(
    ("contains", "expected"),
    [
        ({("flags.txt", "new_ui=on"): True}, State.EXPIRED),
        ({("flags.txt", "new_ui=on"): False}, State.ACTIVE),
        ({}, State.UNKNOWN),
    ],
)
def test_a_file_comes_to_hold_a_text(
    contains: dict[tuple[str, str], bool], expected: State
) -> None:
    assert verdict(BY_FILE, Facts(NOW, contains=contains)) is expected


def test_an_entry_without_expires_stays_active() -> None:
    raw = {"id": "x", "text": "T.", "why": "W.", "said_by": "A", "recorded_by": "B"}
    entry, _ = parse_entry(Kind.DECISION, {**raw, "when_utc": WHEN, "source": "s"}, SETTINGS)
    assert entry is not None
    assert verdict(entry, Facts(NOW)) is State.ACTIVE


def test_needs_asks_only_for_what_the_entries_use() -> None:
    anchored = constraint("a", {"date_after": NOW}, anchors=["BookStore.Add"])
    assert needs([BY_DATE, BY_BRANCH, BY_ANCHOR, BY_FILE, anchored]) == Needs(
        branches=frozenset({"redesign"}),
        anchors=frozenset({"void Render(", "BookStore.Add"}),
        files=frozenset({("flags.txt", "new_ui=on")}),
    )


@pytest.mark.parametrize(
    ("subject", "named"),
    [
        ("Merge branch 'redesign'", True),
        ("Merge branch 'redesign' into main", True),
        ("Merge pull request #12 from ann/redesign", True),
        ("Merge redesign: new catalogue page", True),
        ("Merge branch 'redesign-2'", False),
        ("Merge branch 'old-redesign'", False),
        ("Redesign the page (#12)", False),
    ],
)
def test_named_in_merge(subject: str, named: bool) -> None:
    assert named_in_merge("redesign", [subject]) is named


# --- facts from a real repo ---------------------------------------------------------------------


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.name", "Ann")
    git(path, "config", "user.email", "ann@example.test")
    git(path, "config", "commit.gpgsign", "false")
    (path / "CataloguePage.cs").write_text("class CataloguePage { void Render() {} }\n")
    (path / ".memory").mkdir()
    (path / ".memory" / "constraints.toml").write_text("# anchor_gone = 'void Render('\n")
    commit(path, "start")
    return path


def commit(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def facts(repo: Path, *entries: Entry) -> Facts:
    return expiry_facts.gather(repo, needs(entries), NOW, SETTINGS)


def start_redesign(repo: Path) -> None:
    git(repo, "switch", "-q", "-c", "redesign")
    (repo / "page.txt").write_text("new page\n")
    commit(repo, "redesign the page")
    git(repo, "switch", "-q", "main")


def test_a_branch_not_merged_yet_then_merged(repo: Path) -> None:
    start_redesign(repo)
    assert verdict(BY_BRANCH, facts(repo, BY_BRANCH)) is State.ACTIVE
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "redesign")
    assert verdict(BY_BRANCH, facts(repo, BY_BRANCH)) is State.EXPIRED


def test_a_fresh_branch_with_no_commits_of_its_own_is_not_merged(repo: Path) -> None:
    git(repo, "branch", "redesign")  # "leave the page alone until the redesign is merged"
    assert verdict(BY_BRANCH, facts(repo, BY_BRANCH)) is State.ACTIVE


def test_a_fast_forward_merge_is_not_detected_so_the_rule_stays(repo: Path) -> None:
    start_redesign(repo)
    git(repo, "merge", "-q", "--ff-only", "redesign")
    assert verdict(BY_BRANCH, facts(repo, BY_BRANCH)) is State.ACTIVE


def test_a_branch_deleted_after_merging_is_found_by_its_merge_commit(repo: Path) -> None:
    start_redesign(repo)
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "redesign")
    git(repo, "branch", "-q", "-d", "redesign")
    assert verdict(BY_BRANCH, facts(repo, BY_BRANCH)) is State.EXPIRED


def test_a_branch_nobody_has_here_is_unknown(repo: Path) -> None:
    assert verdict(BY_BRANCH, facts(repo, BY_BRANCH)) is State.UNKNOWN


def test_a_branch_deleted_without_merging_is_unknown(repo: Path) -> None:
    start_redesign(repo)
    git(repo, "branch", "-q", "-D", "redesign")
    assert verdict(BY_BRANCH, facts(repo, BY_BRANCH)) is State.UNKNOWN


def test_the_main_line_can_be_master(tmp_path: Path) -> None:
    path = tmp_path / "old"
    path.mkdir()
    git(path, "init", "-q", "-b", "master")
    git(path, "config", "user.name", "Ann")
    git(path, "config", "user.email", "ann@example.test")
    git(path, "config", "commit.gpgsign", "false")
    (path / "a.txt").write_text("a\n")
    commit(path, "start")
    start_redesign_on(path, "master")
    git(path, "merge", "-q", "--no-ff", "--no-edit", "redesign")
    assert verdict(BY_BRANCH, facts(path, BY_BRANCH)) is State.EXPIRED


def start_redesign_on(repo: Path, main: str) -> None:
    git(repo, "switch", "-q", "-c", "redesign")
    (repo / "page.txt").write_text("new page\n")
    commit(repo, "redesign the page")
    git(repo, "switch", "-q", main)


def test_an_anchor_survives_a_rename_and_goes_with_its_text(repo: Path) -> None:
    assert verdict(BY_ANCHOR, facts(repo, BY_ANCHOR)) is State.ACTIVE
    git(repo, "mv", "CataloguePage.cs", "Catalogue.cs")
    commit(repo, "rename")
    assert verdict(BY_ANCHOR, facts(repo, BY_ANCHOR)) is State.ACTIVE
    (repo / "Catalogue.cs").write_text("class CataloguePage { void Draw() {} }\n")
    assert verdict(BY_ANCHOR, facts(repo, BY_ANCHOR)) is State.EXPIRED  # on disk, not committed
    git(repo, "rm", "-q", "-f", "Catalogue.cs")
    commit(repo, "delete")
    assert verdict(BY_ANCHOR, facts(repo, BY_ANCHOR)) is State.EXPIRED


def test_overlapping_anchors_are_each_found(repo: Path) -> None:
    (repo / "notes.txt").write_text("call CataloguePage.Render here\n")
    commit(repo, "notes")
    short = constraint("short", {"anchor_gone": "Render"})
    long = constraint("long", {"anchor_gone": "CataloguePage.Render"})
    found = facts(repo, short, long)
    assert found.present == {"Render": True, "CataloguePage.Render": True}


def test_the_memory_folder_does_not_keep_an_anchor_alive(repo: Path) -> None:
    (repo / "CataloguePage.cs").unlink()
    commit(repo, "delete")
    assert (repo / ".memory" / "constraints.toml").read_text().count("void Render(")
    assert verdict(BY_ANCHOR, facts(repo, BY_ANCHOR)) is State.EXPIRED


def test_file_contains(repo: Path) -> None:
    assert verdict(BY_FILE, facts(repo, BY_FILE)) is State.ACTIVE  # no such file yet
    (repo / "flags.txt").write_text("new_ui=off\n")
    assert verdict(BY_FILE, facts(repo, BY_FILE)) is State.ACTIVE
    (repo / "flags.txt").write_text("new_ui=on\n")
    assert verdict(BY_FILE, facts(repo, BY_FILE)) is State.EXPIRED


def test_a_file_outside_the_repo_is_never_read(repo: Path, tmp_path: Path) -> None:
    (tmp_path / "secret.txt").write_text("new_ui=on\n")
    outside = constraint(
        "outside", {"file_contains": {"path": "../secret.txt", "text": "new_ui=on"}}
    )
    assert verdict(outside, facts(repo, outside)) is State.UNKNOWN


def test_without_git_everything_git_decides_is_unknown(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    start_redesign(repo)
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "redesign")
    empty = tmp_path / "no-git"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    found = facts(repo, BY_BRANCH, BY_ANCHOR, BY_DATE)
    assert verdict(BY_BRANCH, found) is State.UNKNOWN
    assert verdict(BY_ANCHOR, found) is State.UNKNOWN
    assert verdict(BY_DATE, found) is State.EXPIRED  # needs no git
