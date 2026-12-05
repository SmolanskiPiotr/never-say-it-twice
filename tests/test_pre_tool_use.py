"""PreToolUse on file tools: the right rules, at the right moment, once per session."""

from __future__ import annotations

import datetime as dt
import io
import json
import string
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest

from nsit import cli
from nsit.core.model import Entry, Kind
from nsit.core.settings import Settings
from nsit.core.tomlwrite import render_entry
from nsit.core.validate import parse_entry
from nsit.io import stats

ROOT = Path(__file__).resolve().parents[1]
MEM = ROOT / "solution" / "bin" / "mem"
SETTINGS = Settings()
WHEN = dt.datetime(2026, 12, 4, 12, 0, tzinfo=dt.timezone.utc)


def make(kind: Kind, entry_id: str, **extra: Any) -> Entry:
    raw: dict[str, Any] = {
        "id": entry_id,
        "text": f"Rule {entry_id}.",
        "why": f"Reason for {entry_id}.",
        "said_by": "Ann",
        "recorded_by": "Piotr",
        "when_utc": WHEN,
        "source": "said in passing",
    }
    raw.update(extra)
    entry, problems = parse_entry(kind, raw, SETTINGS)
    assert entry is not None, problems
    return entry


MIGRATIONS = make(Kind.CONVENTION, "migrations-append-only", scope={"paths": ["migrations/**"]})
CATALOGUE = make(
    Kind.CONSTRAINT,
    "catalogue-hands-off",
    trigger={"path_glob": "src/**/CataloguePage.cs"},
    expires={"branch_merged": "redesign"},
)
GODOT = make(
    Kind.CONVENTION,
    "node-lifecycle",
    scope={"content": r"^public partial class \w+ : Node"},
)
TASK_ONLY = make(Kind.CONVENTION, "migration-naming", scope={"task": "writing a migration"})
PRINCIPLE = make(Kind.PRINCIPLE, "utc-everywhere")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory").mkdir()
    (path / "migrations").mkdir()
    (path / "src" / "Api").mkdir(parents=True)
    (path / "migrations" / "0001_create.sql").write_text("CREATE TABLE books;\n")
    (path / "src" / "Api" / "CataloguePage.cs").write_text("public static class CataloguePage {}\n")
    (path / "src" / "Api" / "Player.cs").write_text("public partial class Player : Node\n{}\n")
    (path / "src" / "Api" / "Book.cs").write_text("public record Book;\n")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def write(repo: Path, *entries: Entry) -> None:
    for kind in Kind:
        blocks = [render_entry(e) for e in entries if e.kind is kind]
        if blocks:
            (repo / ".memory" / kind.file_name).write_text("\n".join(blocks), encoding="utf-8")


def payload(repo: Path, tool: str, tool_input: dict[str, Any], session: str = "s-1") -> str:
    # Shaped like Claude Code's (2.1.332) PreToolUse input, trimmed to the fields the hook reads.
    return json.dumps(
        {
            "session_id": session,
            "cwd": str(repo),
            "hook_event_name": "PreToolUse",
            "tool_name": tool,
            "tool_input": tool_input,
            "tool_use_id": "toolu_01",
        }
    )


def pre(repo: Path, tool: str, tool_input: dict[str, Any], session: str = "s-1") -> str:
    """The additionalContext the hook gives, or "" if it gives none."""
    out = io.StringIO()
    stdin = io.StringIO(payload(repo, tool, tool_input, session))
    assert cli.main(["hook", "pre-tool-use"], stdin=stdin, out=out, cwd=repo) == cli.EXIT_OK
    answer = json.loads(out.getvalue())
    if not answer:
        return ""
    assert answer["hookSpecificOutput"]["hookEventName"] == "PreToolUse"
    text: str = answer["hookSpecificOutput"]["additionalContext"]
    return text


def read(repo: Path, rel: str, session: str = "s-1") -> str:
    return pre(repo, "Read", {"file_path": str(repo / rel)}, session)


# --- the right rules for the file ----------------------------------------------------------------


def test_a_path_scoped_rule_comes_up_in_its_folder_only(repo: Path) -> None:
    write(repo, MIGRATIONS)
    text = read(repo, "migrations/0001_create.sql")
    assert "agreed rules for migrations/0001_create.sql" in text
    assert "- [migrations-append-only] Rule migrations-append-only. Why: Reason" in text
    assert read(repo, "src/Api/Book.cs", session="s-2") == ""


def test_a_gotcha_with_paths_and_a_command_trigger_comes_up_on_both(repo: Path) -> None:
    # python-loop-1.md, Bug 2: a flake that bites through a test command needs the trigger too
    flaky = make(
        Kind.GOTCHA,
        "tags-order-follows-hash-seed",
        scope={"paths": ["migrations/**"]},
        trigger={"command_regex": r"^python3 -m pytest\b"},
    )
    write(repo, flaky)
    tests = pre(repo, "Bash", {"command": "python3 -m pytest -q"})
    assert "[tags-order-follows-hash-seed]" in tests
    assert "[tags-order-follows-hash-seed]" in read(repo, "migrations/0001_create.sql", "s-2")


def test_a_path_trigger(repo: Path) -> None:
    write(repo, CATALOGUE)
    assert "[catalogue-hands-off]" in read(repo, "src/Api/CataloguePage.cs")


def test_a_content_scope_matches_what_the_file_is(repo: Path) -> None:
    write(repo, GODOT)
    assert "[node-lifecycle]" in read(repo, "src/Api/Player.cs")
    assert read(repo, "src/Api/Book.cs", session="s-2") == ""


def test_new_text_being_written_counts(repo: Path) -> None:
    write(repo, GODOT)
    new_file = {
        "file_path": str(repo / "src/Api/Enemy.cs"),
        "content": "public partial class Enemy : Node {}",
    }
    assert "[node-lifecycle]" in pre(repo, "Write", new_file)
    edit = {
        "file_path": str(repo / "src/Api/Book.cs"),
        "old_string": "public record Book;",
        "new_string": "public partial class Book : Node {}",
    }
    assert "[node-lifecycle]" in pre(repo, "Edit", edit, session="s-2")
    multi = {
        "file_path": str(repo / "src/Api/Book.cs"),
        "edits": [{"old_string": "x", "new_string": "public partial class B : Node"}],
    }
    assert "[node-lifecycle]" in pre(repo, "MultiEdit", multi, session="s-3")


def test_notebooks_use_notebook_path(repo: Path) -> None:
    write(repo, make(Kind.CONVENTION, "notebooks", scope={"paths": ["*.ipynb"]}))
    assert "[notebooks]" in pre(repo, "NotebookEdit", {"notebook_path": str(repo / "a.ipynb")})


def test_task_rules_and_principles_are_not_shown_here(repo: Path) -> None:
    write(repo, TASK_ONLY, PRINCIPLE)
    assert read(repo, "migrations/0001_create.sql") == ""


def test_files_outside_the_repo_and_the_memory_itself_are_skipped(
    repo: Path, tmp_path: Path
) -> None:
    write(repo, make(Kind.CONVENTION, "everything", scope={"paths": ["**"]}))
    (tmp_path / "outside.txt").write_text("x")
    assert pre(repo, "Read", {"file_path": str(tmp_path / "outside.txt")}) == ""
    assert read(repo, ".memory/conventions.toml") == ""


def test_other_tools_are_left_alone(repo: Path) -> None:
    write(repo, MIGRATIONS)
    assert pre(repo, "Grep", {"pattern": "x", "path": str(repo / "migrations")}) == ""
    assert pre(repo, "Bash", {"command": "cat migrations/0001_create.sql"}) == ""


# --- once per session, counted -----------------------------------------------------------------


def test_each_rule_comes_up_once_per_session(repo: Path) -> None:
    write(repo, MIGRATIONS)
    assert read(repo, "migrations/0001_create.sql") != ""
    assert read(repo, "migrations/0001_create.sql") == ""
    assert read(repo, "migrations/0001_create.sql", session="s-2") != ""


def test_rules_for_a_file_carry_their_limits(repo: Path) -> None:
    write(repo, MIGRATIONS)
    assert "is not a rule: tell the person." in read(repo, "migrations/0001_create.sql")


def test_one_id_in_two_kinds_is_two_rules(repo: Path) -> None:
    """After a merge, the same id can be in two kinds: showing one must not hide the other."""
    twin = make(Kind.GOTCHA, "migrations-append-only", trigger={"path_glob": "src/**"})
    write(repo, MIGRATIONS, twin)
    assert "[migrations-append-only]" in read(repo, "migrations/0001_create.sql")
    assert "[migrations-append-only]" in read(repo, "src/Api/Book.cs")


def test_showing_is_counted_in_the_stats(repo: Path, tmp_path: Path) -> None:
    write(repo, MIGRATIONS)
    read(repo, "migrations/0001_create.sql", session="a")
    read(repo, "migrations/0001_create.sql", session="b")
    (state_dir,) = (tmp_path / "state" / "never-say-it-twice").iterdir()
    counts = stats.load(state_dir)["convention:migrations-append-only"]
    assert counts[stats.SHOWN] == 2
    assert counts["last_shown_utc"].endswith("Z")


def test_an_entry_holding_a_secret_is_never_shown(repo: Path) -> None:
    secret = "gh" + "p_" + "".join(string.ascii_letters[i % 52] for i in range(36))
    leaky = make(Kind.CONVENTION, "leaky", scope={"paths": ["migrations/**"]}, why=f"see {secret}")
    write(repo, leaky, MIGRATIONS)
    text = read(repo, "migrations/0001_create.sql")
    assert "[migrations-append-only]" in text
    assert "leaky" not in text
    assert secret not in text


def test_many_matching_rules_are_cut_with_a_pointer(repo: Path) -> None:
    (repo / ".memory" / "settings.toml").write_text("[session_start]\nmax_tokens = 100\n")
    many = [
        make(Kind.CONVENTION, f"rule-{i}", scope={"paths": ["migrations/**"]}) for i in range(30)
    ]
    write(repo, *many)
    text = read(repo, "migrations/0001_create.sql")
    assert len(text) <= 100 * 4
    assert "more: run `mem list`" in text


# --- latency ----------------------------------------------------------------------------------


def test_two_hundred_rules_stay_fast(repo: Path, tmp_path: Path) -> None:
    rules = [
        make(Kind.CONVENTION, f"c-{i}", scope={"paths": [f"src/area{i}/**"]}) for i in range(100)
    ]
    rules += [
        make(Kind.GOTCHA, f"g-{i}", scope={"content": rf"class Thing{i}\b"}) for i in range(100)
    ]
    write(repo, *rules)
    stdin = payload(repo, "Read", {"file_path": str(repo / "src/Api/Book.cs")})
    started = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(MEM), "hook", "pre-tool-use"],
        input=stdin,
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "XDG_STATE_HOME": str(tmp_path / "s")},
        check=True,
    )
    elapsed = time.monotonic() - started
    assert result.stdout == "{}\n"
    assert elapsed < 1.0, f"PreToolUse with 200 rules took {elapsed:.2f} s"
