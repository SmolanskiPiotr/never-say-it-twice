"""Soft capture: the UserPromptSubmit nudge and the once-per-turn Stop sweep."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli
from nsit.core.match import capture_words
from nsit.core.settings import Settings

KEYWORDS = Settings().capture.keywords


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def hook(repo: Path, event: str, fields: dict[str, Any], session: str = "s-1") -> dict[str, Any]:
    # Shaped like Claude Code's (2.1.332) input, trimmed to the fields the hooks read.
    stdin = json.dumps({"session_id": session, "cwd": str(repo), **fields})
    out = io.StringIO()
    assert cli.main(["hook", event], stdin=io.StringIO(stdin), out=out, cwd=repo) == 0
    answer: dict[str, Any] = json.loads(out.getvalue())
    return answer


def prompt(repo: Path, text: str, session: str = "s-1") -> dict[str, Any]:
    return hook(
        repo, "user-prompt-submit", {"hook_event_name": "UserPromptSubmit", "prompt": text}, session
    )


def stop(repo: Path, active: bool = False, session: str = "s-1") -> dict[str, Any]:
    fields = {"hook_event_name": "Stop", "stop_hook_active": active, "last_assistant_message": "ok"}
    return hook(repo, "stop", fields, session)


def bash(repo: Path, command: str, session: str = "s-1") -> dict[str, Any]:
    fields = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    return hook(repo, "pre-tool-use", fields, session)


# --- keywords ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("We never edit merged migrations.", ["never"]),
        ("From now on, use ./build.sh because dotnet build fails.", ["from now on", "because"]),
        ("Don\u2019t touch the catalogue until the redesign lands.", ["don't", "until"]),
        ("ALWAYS run the checks", ["always"]),
        ("Fix the bug in the parser, please.", []),
        ("The neverending story; Alwaysville", []),  # whole words only
        ("Remember the pin", ["remember"]),
    ],
)
def test_capture_words(text: str, expected: list[str]) -> None:
    assert capture_words(text, KEYWORDS) == expected


# --- the nudge --------------------------------------------------------------------------------


def test_a_rule_like_message_gets_a_nudge(repo: Path) -> None:
    answer = prompt(repo, "Use minimal APIs, never controllers, because they are simpler.")
    output = answer["hookSpecificOutput"]
    assert output["hookEventName"] == "UserPromptSubmit"
    assert '"never", "because"' in output["additionalContext"]
    assert "propose it with the mem skill" in output["additionalContext"]


def test_an_ordinary_message_gets_nothing(repo: Path) -> None:
    assert prompt(repo, "Fix the failing test in BookStore, please.") == {}


def test_keywords_come_from_settings(repo: Path) -> None:
    (repo / ".memory" / "settings.toml").write_text('[capture]\nkeywords = ["zawsze"]\n')
    assert prompt(repo, "never do this") == {}
    assert (
        "zawsze"
        in prompt(repo, "Zawsze uruchamiaj testy.")["hookSpecificOutput"]["additionalContext"]
    )


def test_the_message_itself_is_never_stored(repo: Path, tmp_path: Path) -> None:
    prompt(repo, "Never use the staging DB, because Ann said so.")
    files = [p.read_text() for p in (tmp_path / "state").rglob("*") if p.is_file()]
    assert files
    assert not any("staging" in text for text in files)


# --- the sweep --------------------------------------------------------------------------------


def test_a_flagged_turn_is_swept_once_at_stop(repo: Path) -> None:
    prompt(repo, "From now on we always squash migrations, because the folder got huge.")
    answer = stop(repo)
    assert answer["decision"] == "block"
    assert "before you finish" in answer["reason"]
    assert stop(repo, active=True) == {}  # Claude Code's own loop guard
    assert stop(repo) == {}  # the flag was taken: once per turn


def test_an_unflagged_turn_is_not_swept(repo: Path) -> None:
    prompt(repo, "Rename BookStore to Library.")
    assert stop(repo) == {}


def test_running_mem_clears_the_flag(repo: Path) -> None:
    prompt(repo, "Never edit merged migrations, because they already ran.")
    bash(repo, "mem add --kind convention <<'EOF'\nid = \"x\"\nEOF")
    assert stop(repo) == {}


@pytest.mark.parametrize(
    "command", ["mem replace --merged-from y <<'EOF'\nEOF", "cd .. && mem forget x"]
)
def test_any_mem_write_counts(repo: Path, command: str) -> None:
    prompt(repo, "Always use UTC.")
    bash(repo, command)
    assert stop(repo) == {}


@pytest.mark.parametrize(
    "command",
    [
        "mem list",
        "cd .. && mem status",
        "git ls-files && mem show x && mem show y",
        'git commit -m "x; mem add later"',  # quoted text, not a mem command
        "mem-server add",  # another program
    ],
)
def test_reading_the_memory_leaves_the_flag(repo: Path, command: str) -> None:
    # Java trial rerun, s8: a `mem show` before any work cleared "from now on".
    prompt(repo, "From now on every public class gets a Javadoc.")
    bash(repo, command)
    assert stop(repo)["decision"] == "block"


@pytest.mark.parametrize(
    "text", ["/never-say-it-twice:mem-haiku", "/mem-haiku", "  /never-say-it-twice:mem list"]
)
def test_a_slash_command_name_is_not_the_persons_words(repo: Path, text: str) -> None:
    # Java trial rerun: the plugin's own name holds "never".
    assert prompt(repo, text) == {}
    assert stop(repo) == {}


def test_a_slash_commands_arguments_are_still_checked(repo: Path) -> None:
    answer = prompt(repo, "/review never merge on Fridays")
    assert '"never"' in answer["hookSpecificOutput"]["additionalContext"]


def test_a_path_at_the_start_is_not_a_slash_command(repo: Path) -> None:
    assert (
        "never"
        in prompt(repo, "/etc/hosts: never edit it by hand")["hookSpecificOutput"][
            "additionalContext"
        ]
    )


def test_other_commands_leave_the_flag(repo: Path) -> None:
    prompt(repo, "Always use UTC.")
    bash(repo, "dotnet build DemoApp.slnx && echo memory")
    assert stop(repo)["decision"] == "block"


def test_sessions_do_not_share_flags(repo: Path) -> None:
    prompt(repo, "Always use UTC.", session="a")
    assert stop(repo, session="b") == {}
    assert stop(repo, session="a")["decision"] == "block"
