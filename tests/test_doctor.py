"""`mem doctor`, and what merges do to rule files (with and without the old merge=union)."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

import pytest

from nsit import cli
from nsit.core.model import Kind
from nsit.io.store import MEMORY_DIR

FAKE_GITHUB_TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"  # split so no scanner flags it
CONVENTIONS = f"{MEMORY_DIR}/{Kind.CONVENTION.file_name}"


def rule(entry_id: str, text: str, why: str = "A reason.", said_by: str = "Ann") -> str:
    return (
        f'id = "{entry_id}"\ntext = "{text}"\nwhy = "{why}"\nsaid_by = "{said_by}"\n'
        f'source = "said in review"\n\n[scope]\npaths = ["src/**"]\n'
    )


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    git(tmp_path, "init", "-q", "-b", "main", str(path))
    for key, value in [("user.name", "Ann"), ("user.email", "a@x.invalid")]:
        git(path, "config", key, value)
    git(path, "config", "commit.gpgsign", "false")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    assert mem(path, "init")[0] == 0
    (path / "src").mkdir()
    (path / "src" / "app.py").write_text("print('app')\n")
    assert (
        mem(path, "add", "--kind", "convention", stdin=rule("indent", "Indent with tabs."))[0] == 0
    )
    assert (
        mem(path, "add", "--kind", "convention", stdin=rule("naming", "Keep functions short."))[0]
        == 0
    )
    commit(path, "base")
    return path


def git(cwd: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    return done.stdout


def commit(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def mem(repo: Path, *argv: str, stdin: str = "") -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err, cwd=repo)
    return code, out.getvalue(), err.getvalue()


def on_branch(repo: Path, branch: str, *changes: tuple[str, str]) -> None:
    """From main: make a branch, run each (`mem` command, stdin), and commit."""
    git(repo, "switch", "-q", "main")
    git(repo, "switch", "-q", "-c", branch)
    for command, stdin in changes:
        code, _, err = mem(repo, *command.split(), stdin=stdin)
        assert code == 0, err
    commit(repo, branch)


def merge(repo: Path, *branches: str) -> bool:
    """Merge each branch into main; False if git stopped on a conflict."""
    git(repo, "switch", "-q", "main")
    for branch in branches:
        done = subprocess.run(
            ["git", "merge", "-q", "--no-ff", "-m", f"merge {branch}", branch],
            cwd=repo,
            capture_output=True,
            check=False,
        )
        if done.returncode != 0:
            return False
    return True


def with_old_union_block(repo: Path) -> None:
    """What `mem init` wrote before it dropped merge=union."""
    lines = "\n".join(f".memory/{k.file_name} merge=union" for k in Kind)
    block = f"# never-say-it-twice:start\n{lines}\n# never-say-it-twice:end\n"
    (repo / ".gitattributes").write_text(block)
    commit(repo, "the old union block")


def doctor(repo: Path) -> str:
    code, out, err = mem(repo, "doctor")
    assert code == 0, err
    return out


# --- merges ------------------------------------------------------------------------------------


def test_two_branches_adding_rules_now_stop_at_a_plain_conflict(repo: Path) -> None:
    on_branch(repo, "a", ("add --kind convention", rule("tests", "Write the test before the fix.")))
    on_branch(repo, "b", ("add --kind convention", rule("logs", "Log in UTC.")))
    assert merge(repo, "a")
    assert not merge(repo, "b")  # loud at merge time, for the person to resolve
    assert "<<<<<<<" in (repo / CONVENTIONS).read_text()


def test_union_breaks_even_two_added_rules_and_doctor_says_how_to_repair(repo: Path) -> None:
    with_old_union_block(repo)
    on_branch(repo, "a", ("add --kind convention", rule("tests", "Write the test before the fix.")))
    on_branch(repo, "b", ("add --kind convention", rule("logs", "Log in UTC.")))
    assert merge(repo, "a", "b")  # union: no conflict, no warning
    out = doctor(repo)
    assert "merge=union" in out
    assert "run `mem init`" in out
    assert f"{CONVENTIONS} can't be read" in out
    assert "None of its 3 rules are used." in out  # union merged two headers into one
    assert '("merge b")' in out
    assert out.count("git diff ") == 2
    assert f":{CONVENTIONS} > {CONVENTIONS}" in out
    # The repair as told: put back the first side, redo the second side's rule with mem.
    side = out.split("git show ")[1].split(":")[0]
    (repo / CONVENTIONS).write_text(git(repo, "show", f"{side}:{CONVENTIONS}"))
    assert mem(repo, "add", "--kind", "convention", stdin=rule("logs", "Log in UTC."))[0] == 0
    said = mem(repo, "init")[1]
    assert "removed the old merge=union block" in said
    assert not (repo / ".gitattributes").exists()
    assert "no problems found" in doctor(repo)


def test_committed_conflict_markers_are_reported_with_both_sides(repo: Path) -> None:
    on_branch(repo, "a", ("replace", rule("indent", "Indent with four spaces.", "Formatter.")))
    on_branch(repo, "b", ("replace", rule("indent", "Indent with two spaces.", "Guide.", "Bo")))
    assert merge(repo, "a")
    assert not merge(repo, "b")
    commit(repo, "merge b, markers and all")  # what a hurried person might do
    out = doctor(repo)
    assert f"{CONVENTIONS} can't be read" in out
    assert "Both sides of merge" in out
    assert "<<<<<<<" not in out  # the lines are left to the commands; no file dump


def test_session_start_names_an_unreadable_file(repo: Path) -> None:
    (repo / CONVENTIONS).write_text((repo / CONVENTIONS).read_text() + 'text = "again"\n')
    out = io.StringIO()
    stdin = io.StringIO(json.dumps({"cwd": str(repo), "session_id": "s", "source": "startup"}))
    assert cli.main(["hook", "session-start"], stdin=stdin, out=out, cwd=repo) == 0
    answer = json.loads(out.getvalue())
    context = answer["hookSpecificOutput"]["additionalContext"]
    assert "conventions.toml can't be read" in context
    assert "none of its 2 rules are used" in context
    assert "stored entries have errors" not in context  # the file, not one entry
    assert f"{CONVENTIONS} can't be read" in answer["systemMessage"]


def test_a_rule_mixed_from_both_sides_that_still_reads_is_flagged(repo: Path) -> None:
    text = (repo / CONVENTIONS).read_text()
    # Two sides change different lines of one rule: git combines them, cleanly, into a rule
    # that is neither side's version.
    git(repo, "switch", "-q", "-c", "b")
    (repo / CONVENTIONS).write_text(text.replace('why = "A reason."', 'why = "Side b."', 1))
    commit(repo, "b")
    git(repo, "switch", "-q", "main")
    git(repo, "switch", "-q", "-c", "c")
    (repo / CONVENTIONS).write_text(
        text.replace('paths = ["src/**"] }', 'paths = ["src/c/**"] }', 1)
    )
    commit(repo, "c")
    assert merge(repo, "b", "c")
    out = doctor(repo)
    assert "indent match neither side of merge" in out
    assert "naming" not in out


def test_a_duplicated_id_is_reported_and_forget_takes_every_copy(repo: Path) -> None:
    text = (repo / CONVENTIONS).read_text()
    (repo / CONVENTIONS).write_text(text + "\n" + text.split("\n\n")[0] + "\n")
    out = doctor(repo)
    assert "indent.id: appears 2 times in conventions.toml" in out
    assert "removes every copy" in out
    code, said, _ = mem(repo, "forget", "indent")
    assert code == 0
    assert "removed all 2 copies of indent" in said
    assert "no problems found" in doctor(repo)


# --- the other checks --------------------------------------------------------------------------


def test_doctor_reports_checks_stale_rules_secrets_ids_and_settings(repo: Path) -> None:
    checks = repo / MEMORY_DIR / "checks"
    checks.mkdir()
    (checks / "unused.py").write_text("print('hi')\n")
    (checks / "leaky.py").write_text(f"TOKEN = '{FAKE_GITHUB_TOKEN}'\n")
    gated = rule("gated", "No TODO in src.").replace(
        "\n[scope]", 'strength = "check"\ncheck = ".memory/checks/gone.py"\n\n[scope]'
    )
    assert mem(repo, "add", "--kind", "convention", stdin=gated)[0] == 0
    anchored = 'id = "for-now"\ntext = "Old helper."\nwhy = "x"\nsaid_by = "Ann"\nsource = "x"\n'
    anchored += 'anchors = ["NoSuchSymbol"]\n\n[trigger]\npath_glob = "src/**"\n'
    assert (
        mem(repo, "add", "--kind", "gotcha", "--different-because", "a gotcha", stdin=anchored)[0]
        == 0
    )
    gotchas = repo / MEMORY_DIR / "gotchas.toml"  # naming in a 2nd kind, as a merge can leave it
    gotchas.write_text(gotchas.read_text().replace('"for-now"', '"naming"'))
    (repo / MEMORY_DIR / "settings.toml").write_text("[checks]\ntimeout_s = 0\n")
    out = doctor(repo)
    assert ".memory/checks/leaky.py" in out
    assert ".memory/checks/unused.py" in out
    assert "gated: .memory/checks/gone.py" in out
    assert "anchor NoSuchSymbol" in out
    assert ".memory/checks/leaky.py:1 (" in out
    assert FAKE_GITHUB_TOKEN not in out
    assert "naming is a rule in convention and gotcha." in out
    assert "checks.timeout_s" in out


def test_doctor_without_memory_says_how_to_set_it_up(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Ann")
    assert "mem init" in doctor(tmp_path)
