"""Flakes by fact: a command that failed and later passed on the same code is a sighting for the
suspicions ledger, with no judgement (hooks/same_code.py, docs/rnd/same-code-flakes.md)."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli
from nsit.core.suspicions import same_code_report
from nsit.hooks import same_code
from nsit.io.git import code_fingerprint

SESSION = "same-code"
FAKE_GITHUB_TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"  # split so no scanner flags it
TIMEOUT_S = 5
UNTRACKED_MAX = 200
MAKE_TEST = same_code_report("make test").id


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    for key, value in (("user.name", "Ann"), ("user.email", "a@x.invalid")):
        subprocess.run(["git", "-C", str(path), "config", key, value], check=True)
    subprocess.run(["git", "-C", str(path), "config", "commit.gpgsign", "false"], check=True)
    (path / ".memory").mkdir()
    (path / ".gitignore").write_text("out/\n")
    (path / "a.py").write_text("x = 1\n")
    subprocess.run(["git", "-C", str(path), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(path), "commit", "-qm", "start"], check=True)
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def hook(repo: Path, event: str, payload: dict[str, Any]) -> dict[str, Any]:
    stdin = json.dumps({"session_id": SESSION, "prompt_id": "p", "cwd": str(repo), **payload})
    out = io.StringIO()
    assert cli.main(["hook", event], stdin=io.StringIO(stdin), out=out, cwd=repo) == 0
    answer: dict[str, Any] = json.loads(out.getvalue() or "{}")
    return answer


def fail(repo: Path, command: str = "make test") -> None:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "error": "Exit code 2\nx"}
    hook(repo, "post-tool-use-failure", payload)


def run(repo: Path, call: str, command: str = "make test", effect: Path | None = None) -> None:
    """A Bash call that passes, through PreToolUse and PostToolUse, writing `effect` as it runs."""
    pre = {"tool_name": "Bash", "tool_use_id": call, "tool_input": {"command": command}}
    hook(repo, "pre-tool-use", pre)
    if effect is not None:
        effect.parent.mkdir(parents=True, exist_ok=True)
        effect.write_text("written by the command")
    response = {"stdout": "ok", "stderr": ""}
    hook(repo, "post-tool-use", {**pre, "tool_response": response})


def ok(repo: Path, command: str = "make test", stdout: str = "ok") -> None:
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_response": {"stdout": stdout, "stderr": ""},
    }
    hook(repo, "post-tool-use", payload)


def ledger(repo: Path) -> str:
    out = io.StringIO()
    cli.main(["suspicions"], out=out, err=io.StringIO(), cwd=repo)
    return out.getvalue()


def fingerprint(repo: Path) -> str | None:
    return code_fingerprint(repo, TIMEOUT_S, UNTRACKED_MAX)


# --- the fingerprint -------------------------------------------------------------------------


def test_the_fingerprint_follows_the_code_and_which_ignored_files_exist(repo: Path) -> None:
    start = fingerprint(repo)
    assert start is not None
    assert fingerprint(repo) == start
    (repo / "out").mkdir()
    (repo / "out" / "build.log").write_text("anything")
    built = fingerprint(repo)
    assert built != start  # a new ignored folder: a setup step may have made it
    (repo / "out" / "build.log").write_text("rewritten")
    (repo / "out" / "more.log").write_text("more")
    assert fingerprint(repo) == built  # what an ignored folder holds is build output
    (repo / "a.py").write_text("x = 2\n")
    edited = fingerprint(repo)
    assert edited != built
    (repo / "b.py").write_text("y = 1\n")
    assert fingerprint(repo) not in (built, edited)  # a new untracked file is a change


def test_the_plugins_own_ignored_files_are_not_a_change(repo: Path) -> None:
    (repo / ".memory" / ".gitignore").write_text(".lock\n")
    start = fingerprint(repo)
    (repo / ".memory" / ".lock").write_text("")
    assert fingerprint(repo) == start


def test_no_fingerprint_outside_git(tmp_path: Path) -> None:
    assert code_fingerprint(tmp_path, TIMEOUT_S, UNTRACKED_MAX) is None


def test_the_fingerprint_is_unknown_past_the_untracked_cap(repo: Path) -> None:
    (repo / "b.py").write_text("y = 1\n")
    assert code_fingerprint(repo, TIMEOUT_S, 1) is not None
    (repo / "c.py").write_text("z = 1\n")
    assert code_fingerprint(repo, TIMEOUT_S, 1) is None  # c.py unhashed could hide a change


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("make test", "make-test"),
        (
            "dotnet test tests/Shop.Tests --logger trx --filter Cart",
            "dotnet test tests/Shop.Tests --logger trx --filter Order",
        ),
    ],
)
def test_commands_that_slug_alike_are_different_suspicions(one: str, other: str) -> None:
    assert same_code_report(one).id != same_code_report(other).id


def test_the_report_names_the_command() -> None:
    report = same_code_report("make test")
    assert report.id.startswith("same-code-make-test-")
    assert "failed and then passed on the same code" in report.text
    assert report.command_regex == "^make\\ test"


# --- sightings -------------------------------------------------------------------------------


def test_a_fail_then_a_pass_on_the_same_code_is_a_sighting(repo: Path) -> None:
    fail(repo, 'make test 2>&1; echo "EXIT: $?"')
    ok(repo)
    listing = ledger(repo)
    assert f"[{MAKE_TEST}] score 5" in listing
    hook(repo, "stop", {"stop_hook_active": False})  # the turn ends
    ok(repo)  # only once per failure: a later pass is a clean run
    assert f"[{MAKE_TEST}] score 4" in ledger(repo)


def test_an_unknown_fingerprint_keeps_the_failure(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fail(repo)
    with monkeypatch.context() as patch:
        patch.setattr(same_code, "_fingerprint", lambda ctx: None)  # git failed for a moment
        ok(repo)
    assert "no suspicions" in ledger(repo)
    ok(repo)  # git is back: the failure is still there to compare with
    assert MAKE_TEST in ledger(repo)


def test_a_printed_failure_counts_too(repo: Path) -> None:
    ok(repo, 'make test; echo "EXIT: $?"', stdout="FAILED\nEXIT: 1\n")
    ok(repo)
    assert "same-code-make-test" in ledger(repo)


@pytest.mark.parametrize("change", ["edit", "new file"])
def test_a_change_in_between_is_a_fix(repo: Path, change: str) -> None:
    fail(repo)
    if change == "edit":
        (repo / "a.py").write_text("x = 2\n")
    else:
        (repo / "c.py").write_text("z = 1\n")
    ok(repo)
    assert "no suspicions" in ledger(repo)


def test_a_piped_pass_proves_nothing(repo: Path) -> None:
    fail(repo)
    ok(repo, "make test | tail -5")
    assert "no suspicions" in ledger(repo)
    ok(repo)  # the failure is still remembered for a plain pass
    assert "same-code-make-test" in ledger(repo)


def test_off_keeps_the_ledger_to_claudes_own_notes(repo: Path) -> None:
    (repo / ".memory" / "settings.toml").write_text('[suspicions]\nsame_code = "off"\n')
    fail(repo)
    ok(repo)
    assert "no suspicions" in ledger(repo)


def test_only_the_newest_failed_commands_are_remembered(repo: Path) -> None:
    (repo / ".memory" / "settings.toml").write_text("[suspicions]\ncommands_watched = 2\n")
    for command in ("make a", "make b", "make c"):
        fail(repo, command)
    ok(repo, "make a")  # forgotten: the oldest of three
    ok(repo, "make c")
    listing = ledger(repo)
    assert "same-code-make-a" not in listing
    assert "same-code-make-c" in listing


def test_a_damaged_table_is_reported_and_left_alone(repo: Path, tmp_path: Path) -> None:
    fail(repo)
    [table] = list((tmp_path / "state").rglob("failed_runs.json"))
    table.write_text("[1, 2")
    ok(repo)
    assert table.read_text() == "[1, 2"
    message = hook(repo, "session-start", {"source": "startup"})["systemMessage"]
    assert "failed_runs.json can't be read" in message


def test_a_table_damaged_mid_session_is_told_once(repo: Path, tmp_path: Path) -> None:
    fail(repo)
    [table] = list((tmp_path / "state").rglob("failed_runs.json"))
    table.write_text("[1, 2")
    payload = {"tool_name": "Bash", "tool_input": {"command": "make test"}, "error": "Exit code 2"}
    first = hook(repo, "post-tool-use-failure", payload)
    assert "failed_runs.json can't be read" in first["systemMessage"]
    assert "systemMessage" not in hook(repo, "post-tool-use-failure", payload)  # once a session
    assert table.read_text() == "[1, 2"


def test_a_ledger_damaged_mid_session_is_told_at_stop(repo: Path, tmp_path: Path) -> None:
    fail(repo)
    ok(repo)  # a sighting: the ledger now exists
    [ledger_json] = list((tmp_path / "state").rglob("suspicions.json"))
    ledger_json.write_text("{")
    answer = hook(repo, "stop", {"stop_hook_active": False})
    assert "suspicions.json can't be read" in answer["systemMessage"]
    assert ledger_json.read_text() == "{"


def test_a_command_that_may_hold_a_secret_is_never_stored(repo: Path, tmp_path: Path) -> None:
    command = f'curl -H "Authorization: token {FAKE_GITHUB_TOKEN}" https://api.example.invalid'
    fail(repo, command)
    ok(repo, command)
    assert "no suspicions" in ledger(repo)
    for stored in (tmp_path / "state").rglob("*.json"):
        assert FAKE_GITHUB_TOKEN not in stored.read_text()


# --- a setup step whose output git ignores (docs/trials/node-light.md, Bug 1) ----------------


def test_a_setup_step_writing_ignored_files_is_a_fix_not_a_flake(repo: Path) -> None:
    (repo / ".gitignore").write_text("out/\ngenerated/\nsite.env\n")
    subprocess.run(["git", "-C", str(repo), "commit", "-qam", "ignore more"], check=True)
    fail(repo, "npm test")
    run(repo, "gen", "npm run gen", effect=repo / "generated" / "tokens.js")
    run(repo, "again", "npm test")
    fail(repo, "npm run build")
    run(repo, "copy", "cp site.env.example site.env", effect=repo / "site.env")
    run(repo, "build", "npm run build")
    assert "no suspicions" in ledger(repo)


def test_output_the_passing_run_writes_itself_is_not_a_change(repo: Path) -> None:
    fail(repo)
    run(repo, "rerun", effect=repo / "out" / "build.log")  # the build makes out/ as it passes
    assert f"[{MAKE_TEST}] score 5" in ledger(repo)


def test_a_pass_noted_before_it_ran_leaves_no_note_behind(repo: Path, tmp_path: Path) -> None:
    fail(repo)
    run(repo, "rerun")
    run(repo, "later")  # not watched any more: nothing noted
    for state in (tmp_path / "state").rglob("session-*.json"):
        assert json.loads(state.read_text()).get(same_code.BEFORE) in (None, {})
