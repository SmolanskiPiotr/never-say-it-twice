"""Files a Bash command changes get their path and content rules, and blocks are reported."""

from __future__ import annotations

import io
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli

ENTRY = """\
[[entry]]
id = "{id}"
text = "{text}"
why = "A reason."
said_by = "Ann"
recorded_by = "Ann"
when_utc = 2026-12-04T18:00:00Z
source = "said in review"
{extra}
"""

NO_PRINT = ENTRY.format(
    id="service-no-console-output",
    text="No System.out in the service layer.",
    extra=(
        'strength = "block"\n\n[entry.scope]\npaths = ["src/service/**"]\n'
        "content = 'System\\.out'"
    ),
)
GENERATED = ENTRY.format(
    id="generated-is-generated",
    text="Never edit generated/; change the generator instead.",
    extra='strength = "block"\n\n[entry.scope]\npaths = ["generated/**"]',
)
FROZEN = ENTRY.format(
    id="migrations-frozen",
    text="Never edit a committed migration; add a new one.",
    extra='strength = "block"\n\n[entry.scope]\npaths = ["migrations/**"]\ncommitted_only = true',
)
RECORDS = ENTRY.format(
    id="domain-records",
    text="Value types in domain/ are records.",
    extra='[entry.scope]\npaths = ["src/domain/**"]',
)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    for folder in ("src/service", "src/domain", "generated", "migrations", ".memory"):
        (path / folder).mkdir(parents=True)
    (path / "src/service/Loans.java").write_text("class Loans {\n}\n")
    (path / "generated/Api.java").write_text("class Api {}\n")
    (path / "migrations/0001_start.sql").write_text("CREATE TABLE a (x INTEGER);\n")
    conventions = "\n".join([NO_PRINT, GENERATED, FROZEN, RECORDS])
    (path / ".memory/conventions.toml").write_text(conventions)
    subprocess.run(["git", "-C", str(path), "add", "."], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(path),
            "-c",
            "user.name=Ann",
            "-c",
            "user.email=a@example.invalid",
            "commit",
            "-q",
            "-m",
            "start",
        ],
        check=True,
    )
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def hook(repo: Path, event: str, name: str, payload: dict[str, Any]) -> dict[str, Any]:
    out = io.StringIO()
    body = {"cwd": str(repo), "session_id": "s", "hook_event_name": name, **payload}
    assert cli.main(["hook", event], stdin=io.StringIO(json.dumps(body)), out=out, cwd=repo) == 0
    answer: dict[str, Any] = json.loads(out.getvalue())
    return answer


def bash(repo: Path, command: str, write: Any, call: str = "t1", ok: bool = True) -> dict[str, Any]:
    """Run the hooks around a Bash call; `write` stands in for what the command does."""
    tool = {"tool_name": "Bash", "tool_input": {"command": command}, "tool_use_id": call}
    hook(repo, "pre-tool-use", "PreToolUse", tool)
    write()
    if ok:
        return hook(repo, "post-tool-use", "PostToolUse", {**tool, "tool_response": {}})
    failure = {**tool, "error": "Exit code 1"}
    return hook(repo, "post-tool-use-failure", "PostToolUseFailure", failure)


def context(answer: dict[str, Any]) -> str:
    text: str = answer.get("hookSpecificOutput", {}).get("additionalContext", "")
    return text


def test_a_content_block_broken_through_bash_is_reported(repo: Path) -> None:
    target = repo / "src/service/Loans.java"
    answer = bash(
        repo,
        "sed -i 's/}/System.out.println(1);}/' src/service/Loans.java",
        lambda: target.write_text("class Loans {\nSystem.out.println(1);}\n"),
    )
    assert answer["decision"] == "block"
    assert "[service-no-console-output]" in answer["reason"]
    assert "src/service/Loans.java" in answer["reason"]
    assert "service-no-console-output" in answer["systemMessage"]
    assert "[service-no-console-output]" not in context(answer)  # said once, in the reason


def test_a_new_file_through_a_heredoc_is_checked_whole(repo: Path) -> None:
    target = repo / "src/service/Overdue.java"
    answer = bash(
        repo,
        "cat > src/service/Overdue.java <<'EOF'\n...\nEOF",
        lambda: target.write_text("class Overdue { void a() { System.out.println(1); } }\n"),
    )
    assert answer["decision"] == "block"


def test_text_already_there_is_not_a_new_break(repo: Path) -> None:
    target = repo / "src/service/Loans.java"
    target.write_text("class Loans {\nSystem.out.println(1);\n}\n")
    subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "-c",
            "user.name=Ann",
            "-c",
            "user.email=a@example.invalid",
            "commit",
            "-qam",
            "old",
        ],
        check=True,
    )
    answer = bash(
        repo,
        "sed -i '1i // note' src/service/Loans.java",
        lambda: target.write_text("// note\nclass Loans {\nSystem.out.println(1);\n}\n"),
    )
    assert "decision" not in answer


def test_a_path_block_needs_the_command_to_name_the_file(repo: Path) -> None:
    target = repo / "generated/Api.java"
    answer = bash(repo, "./gen.sh", lambda: target.write_text("class Api { int x; }\n"))
    assert "decision" not in answer  # the generator owns generated/
    answer = bash(
        repo,
        "sed -i 's/{}/{ int y; }/' generated/Api.java",
        lambda: target.write_text("class Api { int y; }\n"),
        call="t2",
    )
    assert "[generated-is-generated]" in answer["reason"]


def test_path_rules_of_written_files_are_shown_once(repo: Path) -> None:
    target = repo / "src/domain/Book.java"
    answer = bash(
        repo, "cat > src/domain/Book.java", lambda: target.write_text("record Book() {}\n")
    )
    assert "[domain-records]" in context(answer)
    assert "src/domain/Book.java, which your command just changed" in context(answer)
    again = bash(repo, "touch src/domain/Book.java", target.touch, call="t2")
    assert "[domain-records]" not in context(again)


def test_files_changed_before_the_command_are_left_alone(repo: Path) -> None:
    old = repo / "src/domain/Old.java"
    old.write_text("record Old() {}\n")
    os.utime(old, (1_000_000_000, 1_000_000_000))  # written well before the command
    answer = bash(repo, "ls", lambda: None)
    assert answer == {}


def test_a_failing_command_still_gets_its_writes_checked(repo: Path) -> None:
    target = repo / "src/service/Loans.java"
    answer = bash(
        repo,
        "sed -i 's/}/System.out.println(1);}/' src/service/Loans.java && ./build.sh",
        lambda: target.write_text("class Loans {\nSystem.out.println(1);}\n"),
        ok=False,
    )
    assert "decision" not in answer  # PostToolUseFailure takes context only
    assert "[service-no-console-output]" in context(answer)
    assert answer["hookSpecificOutput"]["hookEventName"] == "PostToolUseFailure"


def test_too_many_written_files_are_a_build_not_a_write(repo: Path) -> None:
    (repo / ".memory/settings.toml").write_text("[matching]\nmax_bash_written_files = 2\n")

    def build() -> None:
        for i in range(3):
            (repo / f"src/service/Gen{i}.java").write_text("System.out.println(1);\n")

    assert "decision" not in bash(repo, "./build.sh", build)


# A block on committed files only (docs/trials/python-medium.md, Bug 1): old migrations are
# frozen, and a new one is the very thing the rule asks for.


def test_a_committed_only_block_passes_a_new_file_through_bash(repo: Path) -> None:
    target = repo / "migrations/0002_more.sql"
    answer = bash(
        repo,
        "printf 'ALTER TABLE a ADD COLUMN y INTEGER;\\n' > migrations/0002_more.sql",
        lambda: target.write_text("ALTER TABLE a ADD COLUMN y INTEGER;\n"),
    )
    assert "decision" not in answer
    assert "[migrations-frozen]" not in context(answer)


def test_a_committed_only_block_still_refuses_a_committed_file_through_bash(repo: Path) -> None:
    target = repo / "migrations/0001_start.sql"
    answer = bash(
        repo,
        "sed -i 's/x INTEGER/x TEXT/' migrations/0001_start.sql",
        lambda: target.write_text("CREATE TABLE a (x TEXT);\n"),
    )
    assert "[migrations-frozen]" in answer["reason"]


def file_call(repo: Path, tool: str, name: str, **fields: str) -> dict[str, Any]:
    body = {"tool_name": tool, "tool_input": {"file_path": str(repo / name), **fields}}
    return hook(repo, "pre-tool-use", "PreToolUse", {**body, "tool_use_id": "f1"})


def test_a_committed_only_block_passes_a_new_file_through_write(repo: Path) -> None:
    answer = file_call(repo, "Write", "migrations/0002_more.sql", content="SELECT 1;\n")
    assert "permissionDecision" not in json.dumps(answer)
    old = file_call(
        repo, "Edit", "migrations/0001_start.sql", old_string="x INTEGER", new_string="x TEXT"
    )
    assert old["hookSpecificOutput"]["permissionDecision"] == "deny"
