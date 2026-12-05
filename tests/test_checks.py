"""Check scripts: approved on this machine with `mem trust`, run after matching edits."""

from __future__ import annotations

import io
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from nsit import cli

FAKE_GITHUB_TOKEN = (
    "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
)  # split so no scanner flags this file
SCRIPT = ".memory/checks/no-todo.py"
CHECK_SOURCE = """\
import sys
text = open(sys.argv[1]).read()
if "TODO" in text:
    print(sys.argv[1] + ": has a TODO; finish it or open an issue")
    sys.exit(1)
"""
RULE = """\
[[entry]]
id = "no-todo"
text = "Don't leave TODO comments in src/; finish the work or open an issue."
why = "TODOs in src/ were never done."
said_by = "Ann"
recorded_by = "Ann"
when_utc = 2026-12-04T18:00:00Z
source = "said in review"
strength = "check"
check = ".memory/checks/no-todo.py"
scope = { paths = ["src/**"] }
"""


@dataclass
class Run:
    code: int
    out: str
    err: str


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory" / "checks").mkdir(parents=True)
    (path / ".memory" / "conventions.toml").write_text(RULE)
    (path / SCRIPT).write_text(CHECK_SOURCE)
    (path / "src").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def mem(repo: Path, *argv: str, stdin: str = "") -> Run:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err, cwd=repo)
    return Run(code, out.getvalue(), err.getvalue())


class Terminal(io.StringIO):
    """stdin as a person's terminal: what they type."""

    def isatty(self) -> bool:
        return True


def approve(repo: Path, check: str, typed: str = "yes\n") -> Run:
    """`mem trust <check>` in the person's own terminal, where they type `typed`."""
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(["trust", check], stdin=Terminal(typed), out=out, err=err, cwd=repo)
    return Run(code, out.getvalue(), err.getvalue())


def hook(repo: Path, event: str, payload: dict[str, Any], session: str = "s") -> dict[str, Any]:
    stdin = json.dumps({"cwd": str(repo), "session_id": session, **payload})
    run = mem(repo, "hook", event, stdin=stdin)
    assert run.code == 0
    answer: dict[str, Any] = json.loads(run.out)
    return answer


def edited(repo: Path, name: str, text: str, session: str = "s") -> dict[str, Any]:
    """Write the file as the edit left it, then run PostToolUse for that Write."""
    (repo / name).write_text(text)
    payload = {"tool_name": "Write", "tool_input": {"file_path": str(repo / name), "content": text}}
    return hook(repo, "post-tool-use", payload, session)


def denied(answer: dict[str, Any]) -> bool:
    decision: object = answer.get("hookSpecificOutput", {}).get("permissionDecision")
    return decision == "deny"


# --- mem trust ---------------------------------------------------------------------------------


def test_mem_trust_lists_checks_and_approves_one(repo: Path) -> None:
    assert "new       .memory/checks/no-todo.py" in mem(repo, "trust").out
    run = approve(repo, SCRIPT)
    assert run.code == 0
    assert "approved .memory/checks/no-todo.py on this machine" in run.out
    assert "trusted   .memory/checks/no-todo.py" in mem(repo, "trust").out
    (repo / SCRIPT).write_text(CHECK_SOURCE + "# changed\n")
    assert "changed   .memory/checks/no-todo.py" in mem(repo, "trust").out


@pytest.mark.parametrize("target", ["run-tests.sh", ".memory/checks/../../x.py", "/opt/x.py"])
def test_mem_trust_refuses_what_is_not_a_check(repo: Path, target: str) -> None:
    run = mem(repo, "trust", target)
    assert run.code != 0
    assert "not a check script" in run.err


def test_mem_trust_refuses_a_missing_script(repo: Path) -> None:
    assert "no file at" in mem(repo, "trust", ".memory/checks/nope.py").err


def test_approving_needs_a_person_at_a_terminal(repo: Path) -> None:
    """Claude's Bash tool has no terminal, so it can't approve by any way of running mem."""
    run = mem(repo, "trust", SCRIPT)  # stdin is a pipe, as in Claude's Bash tool
    assert run.code != 0
    assert "run this in your own terminal" in run.err
    assert f"trust {SCRIPT}" in run.err
    assert "new       .memory/checks/no-todo.py" in mem(repo, "trust").out


@pytest.mark.parametrize("typed", ["\n", "no\n", "y\n", ""])
def test_anything_but_yes_approves_nothing(repo: Path, typed: str) -> None:
    run = approve(repo, SCRIPT, typed)
    assert run.code != 0
    assert "not approved" in run.err
    assert "new       .memory/checks/no-todo.py" in mem(repo, "trust").out


# --- running checks after edits ----------------------------------------------------------------


def test_an_unapproved_check_is_skipped_and_the_person_told_once(repo: Path) -> None:
    answer = edited(repo, "src/a.py", "# TODO later\n")
    assert "decision" not in answer
    message = answer["systemMessage"]
    assert ".memory/checks/no-todo.py (new)" in message
    assert "trust .memory/checks/no-todo.py" in message
    assert edited(repo, "src/a.py", "# TODO again\n") == {}  # told once per session


def test_an_approved_check_runs_and_its_failure_reaches_claude(repo: Path, tmp_path: Path) -> None:
    approve(repo, SCRIPT)
    answer = edited(repo, "src/a.py", "x = 1  # TODO\n")
    assert answer["decision"] == "block"
    assert "an agreed rule's check failed" in answer["reason"]
    assert "src/a.py: has a TODO" in answer["reason"]
    stats = json.loads(next((tmp_path / "state").rglob("stats.json")).read_text())
    assert stats["convention:no-todo"]["times_broken"] == 1
    assert edited(repo, "src/a.py", "x = 1\n") == {}  # passes
    assert edited(repo, "docs.md", "TODO\n") == {}  # not in the rule's paths


def test_a_changed_check_stops_running_until_approved_again(repo: Path) -> None:
    approve(repo, SCRIPT)
    (repo / SCRIPT).write_text(CHECK_SOURCE + "# changed\n")
    answer = edited(repo, "src/a.py", "# TODO\n")
    assert "decision" not in answer
    assert "(changed)" in answer["systemMessage"]


def test_a_check_that_hangs_is_stopped_and_not_counted(repo: Path) -> None:
    (repo / ".memory" / "settings.toml").write_text("[checks]\ntimeout_s = 1\n")
    (repo / SCRIPT).write_text("import time\ntime.sleep(5)\n")
    approve(repo, SCRIPT)
    answer = edited(repo, "src/a.py", "x = 1\n")
    assert "decision" not in answer
    assert "took longer than 1 s and was stopped" in answer["systemMessage"]


def test_check_output_that_may_hold_a_secret_is_withheld(repo: Path) -> None:
    (repo / SCRIPT).write_text(
        f"print('using {FAKE_GITHUB_TOKEN}')\nprint('bad')\nraise SystemExit(2)\n"
    )
    approve(repo, SCRIPT)
    reason = edited(repo, "src/a.py", "x = 1\n")["reason"]
    assert FAKE_GITHUB_TOKEN not in reason
    assert "bad" in reason
    assert "1 line(s) withheld" in reason


def test_bash_post_tool_use_still_goes_to_failure_recording(repo: Path) -> None:
    payload = {"tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_response": {}}
    assert hook(repo, "post-tool-use", payload) == {}


# --- only the person approves ------------------------------------------------------------------


def bash(repo: Path, command: str) -> dict[str, Any]:
    return hook(repo, "pre-tool-use", {"tool_name": "Bash", "tool_input": {"command": command}})


@pytest.mark.parametrize(
    "command",
    [f"mem trust {SCRIPT}", f"cd . && mem trust ./{SCRIPT}", "python3 bin/mem trust x.py"],
)
def test_claude_cannot_approve_a_check(repo: Path, command: str) -> None:
    answer = bash(repo, command)
    assert denied(answer)
    assert "Only the person approves" in answer["hookSpecificOutput"]["permissionDecisionReason"]
    assert "only you can approve a check script" in answer["systemMessage"]
    assert "(rule " not in answer["systemMessage"]  # a guard, not a rule


def test_claude_may_list_checks(repo: Path) -> None:
    assert not denied(bash(repo, "mem trust"))


def test_claude_cannot_write_into_the_state_folder(repo: Path, tmp_path: Path) -> None:
    approve(repo, SCRIPT)
    trust_file = next((tmp_path / "state").rglob("trust.json"))
    write = {"tool_name": "Write", "tool_input": {"file_path": str(trust_file), "content": "{}"}}
    refused = hook(repo, "pre-tool-use", write)
    assert denied(refused)
    assert "can't write into the plugin's local state folder" in refused["systemMessage"]
    read = {"tool_name": "Read", "tool_input": {"file_path": str(trust_file)}}
    assert not denied(hook(repo, "pre-tool-use", read))


@pytest.mark.parametrize(
    "command",
    [
        "echo '{}' > ~/.local/state/never-say-it-twice/r/trust.json",
        "python3 -c \"open('trust.json', 'w')\"",
        "cat trust.json",
    ],
)
def test_claude_cannot_touch_the_trust_list_from_bash(repo: Path, command: str) -> None:
    answer = bash(repo, command)
    assert denied(answer)
    assert "trust list" in answer["systemMessage"]


# --- session start -----------------------------------------------------------------------------


def test_session_start_tells_the_person_which_checks_wait_for_approval(repo: Path) -> None:
    message = hook(repo, "session-start", {"source": "startup"})["systemMessage"]
    assert "check scripts not run until you approve them" in message
    assert f"trust {SCRIPT}" in message
    approve(repo, SCRIPT)
    assert "systemMessage" not in hook(repo, "session-start", {"source": "startup"}, "s2")


# --- checks on files written through Bash (docs/trials/java-loop-2.md, Bug 1) -----------------


def bash_wrote(repo: Path, name: str, text: str, ok: bool = True) -> dict[str, Any]:
    """PreToolUse for a Bash call, the file written as the command would, then its Post hook."""
    tool = {"tool_name": "Bash", "tool_input": {"command": f"cat > {name} <<'EOF'"}}
    call = {**tool, "tool_use_id": "b1"}
    hook(repo, "pre-tool-use", {**call, "hook_event_name": "PreToolUse"})
    (repo / name).write_text(text)
    if ok:
        post = {**call, "hook_event_name": "PostToolUse", "tool_response": {}}
        return hook(repo, "post-tool-use", post)
    failed = {**call, "hook_event_name": "PostToolUseFailure", "error": "Exit code 1"}
    return hook(repo, "post-tool-use-failure", failed)


def test_a_check_runs_on_a_file_written_through_bash(repo: Path) -> None:
    approve(repo, SCRIPT)
    answer = bash_wrote(repo, "src/a.py", "x = 1  # TODO\n")
    assert answer["decision"] == "block"
    assert "check failed on a file your command just changed" in answer["reason"]
    assert "check .memory/checks/no-todo.py on src/a.py said:" in answer["reason"]
    assert "src/a.py: has a TODO" in answer["reason"]
    stats = json.loads(next((repo.parent / "state").rglob("stats.json")).read_text())
    assert stats["convention:no-todo"]["times_broken"] == 1


def test_a_passing_check_after_bash_says_nothing(repo: Path) -> None:
    approve(repo, SCRIPT)
    answer = bash_wrote(repo, "src/a.py", "x = 1\n")
    assert "decision" not in answer
    assert "check" not in answer.get("systemMessage", "")


def test_a_failing_command_still_gets_its_written_files_checked(repo: Path) -> None:
    approve(repo, SCRIPT)
    answer = bash_wrote(repo, "src/a.py", "x = 1  # TODO\n", ok=False)
    assert "decision" not in answer  # PostToolUseFailure takes context only
    context = answer["hookSpecificOutput"]["additionalContext"]
    assert context.startswith("never-say-it-twice: an agreed rule's check failed on a file")


def test_an_unapproved_check_after_bash_is_skipped_and_the_person_told(repo: Path) -> None:
    answer = bash_wrote(repo, "src/a.py", "x = 1  # TODO\n")
    assert "decision" not in answer
    assert "no-todo.py" in answer["systemMessage"]


def test_a_bash_write_outside_the_checks_scope_runs_nothing(repo: Path) -> None:
    approve(repo, SCRIPT)
    answer = bash_wrote(repo, "notes.txt", "TODO later\n")
    assert "decision" not in answer


def test_a_failed_checks_rule_is_said_once_after_bash(repo: Path) -> None:
    approve(repo, SCRIPT)
    answer = bash_wrote(repo, "src/a.py", "x = 1  # TODO\n")
    assert "[no-todo]" in answer["reason"]
    assert "[no-todo]" not in answer.get("hookSpecificOutput", {}).get("additionalContext", "")
