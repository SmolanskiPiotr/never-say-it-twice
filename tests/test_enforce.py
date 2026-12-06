"""Enforce: block rules refuse calls; broken command rules are counted and a block is offered."""

from __future__ import annotations

import io
import json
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
source = "failure"
{extra}
"""

BUILD = ENTRY.format(
    id="build-with-script",
    text="Plain dotnet build fails here; run ./build.sh instead.",
    extra="trigger = { command_regex = '^dotnet build\\s*$' }",
)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    (path / ".memory").mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def rules(repo: Path, kind_file: str, *entries: str) -> None:
    (repo / ".memory" / kind_file).write_text("\n".join(entries), encoding="utf-8")


def hook(repo: Path, event: str, payload: dict[str, Any], session: str) -> dict[str, Any]:
    out = io.StringIO()
    stdin = io.StringIO(json.dumps({"cwd": str(repo), "session_id": session, **payload}))
    assert cli.main(["hook", event], stdin=stdin, out=out, cwd=repo) == 0
    answer: dict[str, Any] = json.loads(out.getvalue())
    return answer


def start(repo: Path, session: str) -> None:
    hook(repo, "session-start", {"source": "startup"}, session)


def bash(repo: Path, command: str, session: str) -> dict[str, Any]:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    return hook(repo, "pre-tool-use", payload, session)


def tool(repo: Path, name: str, tool_input: dict[str, Any], session: str = "s") -> dict[str, Any]:
    return hook(repo, "pre-tool-use", {"tool_name": name, "tool_input": tool_input}, session)


def times_broken(tmp_path: Path, entry_key: str) -> int:
    files = list((tmp_path / "state").rglob("stats.json"))
    if not files:
        return 0
    count: int = json.loads(files[0].read_text()).get(entry_key, {}).get("times_broken", 0)
    return count


def denied(answer: dict[str, Any]) -> bool:
    decision: object = answer.get("hookSpecificOutput", {}).get("permissionDecision")
    return decision == "deny"


# --- blocks ----------------------------------------------------------------------------------


def test_a_block_rule_refuses_its_command(repo: Path, tmp_path: Path) -> None:
    rules(repo, "tooling.toml", BUILD + 'strength = "block"\n')
    answer = bash(repo, "dotnet build", "s")
    assert denied(answer)
    reason = answer["hookSpecificOutput"]["permissionDecisionReason"]
    assert "refused by an agreed rule" in reason
    assert "[build-with-script]" in reason
    assert (
        answer["systemMessage"] == "never-say-it-twice: blocked this call (rule build-with-script)."
    )
    assert times_broken(tmp_path, "tooling:build-with-script") == 1  # an attempt is a break
    assert not denied(bash(repo, "./build.sh", "s"))
    assert not denied(bash(repo, "dotnet build DemoApp.slnx", "s"))


@pytest.mark.parametrize(
    "command", ["time dotnet build", "DOTNET_NOLOGO=1 dotnet build", "(dotnet build)"]
)
def test_a_block_rule_refuses_its_command_behind_a_prefix(repo: Path, command: str) -> None:
    rules(repo, "tooling.toml", BUILD + 'strength = "block"\n')
    assert denied(bash(repo, command, "s"))


@pytest.mark.parametrize(
    "command",
    [
        'git commit -m "wip; dotnet build"',  # a separator inside quotes
        "echo 'run: && dotnet build'",
        "cat > notes.md <<'EOF'\ndotnet build\nEOF",  # a here-document's body is text
        'git commit -am "dotnet build now quiet"',  # docs/trials/python-loop-10.md, Bug 2
    ],
)
def test_a_block_rule_ignores_its_command_inside_quoted_text(repo: Path, command: str) -> None:
    # docs/consolidation-review.md, section 2, defect 1
    rules(repo, "tooling.toml", BUILD + 'strength = "block"\n')
    assert not denied(bash(repo, command, "s"))


@pytest.mark.parametrize(
    "command",
    [
        "mem status && dotnet build",
        "dotnet build; mem list",
        "bash <<'EOF'\ndotnet build\nEOF",
        "bash -c 'dotnet build'",
        'eval "dotnet build"',
    ],
)
def test_a_mem_command_in_the_chain_does_not_lift_a_block(repo: Path, command: str) -> None:
    # docs/consolidation-review.md, section 2, defect 3
    rules(repo, "tooling.toml", BUILD + 'strength = "block"\n')
    assert denied(bash(repo, command, "s"))


PIPED = ENTRY.format(
    id="no-piped-test-runs",
    text="Never pipe npm test; the pipe hides the exit code.",
    extra="strength = \"block\"\ntrigger = { command_regex = '^npm test\\b.*\\|' }",
)


@pytest.mark.parametrize(
    "command",
    ["npm test | tail -3", "LC_ALL=C npm test | tail -3", "cd x && time npm test | tail -3"],
)
def test_a_block_on_a_pipe_refuses_it_behind_a_prefix(repo: Path, command: str) -> None:
    # docs/trials/node-loop-9.md, Bug 1: only the first form was refused
    rules(repo, "tooling.toml", PIPED)
    assert denied(bash(repo, command, "s"))
    assert not denied(bash(repo, "npm test", "s"))


def test_a_mem_write_naming_the_blocked_command_is_not_refused(repo: Path) -> None:
    rules(repo, "tooling.toml", BUILD + 'strength = "block"\n')
    command = 'mem replace <<\'EOF\'\nid = "build-with-script"\ntext = "dotnet build fails"\nEOF'
    assert not denied(bash(repo, command, "s"))
    assert not denied(bash(repo, "mem show build-with-script && mem list", "s"))


GENERATED = ENTRY.format(
    id="generated-is-generated",
    text="Never edit generated/; change the generator instead.",
    extra='strength = "block"\n\n[entry.scope]\npaths = ["generated/**"]',
)


def test_a_block_rule_refuses_edits_to_its_paths_but_not_reads(repo: Path) -> None:
    rules(repo, "conventions.toml", GENERATED)
    target = str(repo / "generated" / "Api.cs")
    assert denied(tool(repo, "Edit", {"file_path": target, "old_string": "a", "new_string": "b"}))
    assert denied(tool(repo, "Write", {"file_path": target, "content": "x"}))
    read = tool(repo, "Read", {"file_path": target})
    assert not denied(read)
    assert "[generated-is-generated]" in read["hookSpecificOutput"]["additionalContext"]
    other = str(repo / "src" / "Api.cs")
    assert tool(repo, "Write", {"file_path": other, "content": "x"}) == {}


NO_NOW = ENTRY.format(
    id="no-local-time",
    text="Never write DateTime.Now; use DateTime.UtcNow.",
    extra="strength = \"block\"\n\n[entry.scope]\ncontent = 'DateTime\\.Now\\b'",
)


def test_a_content_block_looks_at_the_new_text_only(repo: Path) -> None:
    rules(repo, "conventions.toml", NO_NOW)
    old = repo / "Clock.cs"
    old.write_text("var t = DateTime.Now;\n")
    fix = {"file_path": str(old), "old_string": "DateTime.Now", "new_string": "DateTime.UtcNow"}
    assert not denied(tool(repo, "Edit", fix))  # the file holds it; the edit removes it
    bad = {"file_path": str(repo / "New.cs"), "content": "var t = DateTime.Now;"}
    assert denied(tool(repo, "Write", bad))


NO_PRINT_IN_SERVICE = ENTRY.format(
    id="service-no-console-output",
    text="No System.out or System.err in the service layer.",
    extra=(
        'strength = "block"\n\n[entry.scope]\npaths = ["src/service/**"]\n'
        "content = 'System\\.(out|err)'"
    ),
)


def test_paths_and_content_together_block_that_text_in_those_paths(repo: Path) -> None:
    rules(repo, "conventions.toml", NO_PRINT_IN_SERVICE)
    service = str(repo / "src" / "service" / "Loans.java")
    doc = {"file_path": service, "old_string": "/** Old. */", "new_string": "/** New. */"}
    assert not denied(tool(repo, "Edit", doc))  # in the paths, but not the text
    debug = {"file_path": service, "old_string": "a();", "new_string": "System.out.println(a);"}
    assert denied(tool(repo, "Edit", debug))
    cli_main = {"file_path": str(repo / "src" / "cli" / "Main.java"), "content": "System.out.x"}
    assert not denied(tool(repo, "Write", cli_main))  # the text, but not in the paths


def test_paths_and_content_together_show_the_rule_only_where_both_hold(repo: Path) -> None:
    rules(repo, "conventions.toml", NO_PRINT_IN_SERVICE)
    folder = repo / "src" / "service"
    folder.mkdir(parents=True)
    (folder / "Quiet.java").write_text("class Quiet {}\n")
    (folder / "Loud.java").write_text("class Loud { void a() { System.err.println(1); } }\n")
    (repo / "Main.java").write_text("class Main { void a() { System.out.println(1); } }\n")
    assert tool(repo, "Read", {"file_path": str(folder / "Quiet.java")}) == {}
    assert tool(repo, "Read", {"file_path": str(repo / "Main.java")}) == {}
    loud = tool(repo, "Read", {"file_path": str(folder / "Loud.java")})
    assert "[service-no-console-output]" in loud["hookSpecificOutput"]["additionalContext"]


# --- breaks and the offer --------------------------------------------------------------------


def test_running_an_indexed_command_rule_is_a_break_once_per_session(
    repo: Path, tmp_path: Path
) -> None:
    rules(repo, "tooling.toml", BUILD)
    start(repo, "s1")  # the rule is in the index: Claude was told
    answer = bash(repo, "dotnet build", "s1")
    assert "[build-with-script]" in answer["hookSpecificOutput"]["additionalContext"]
    assert not denied(answer)  # a reminder, not a block
    bash(repo, "dotnet build", "s1")
    assert times_broken(tmp_path, "tooling:build-with-script") == 1


def prompt(repo: Path, text: str, session: str) -> None:
    hook(repo, "user-prompt-submit", {"prompt": text}, session)


def test_a_command_the_person_wrote_out_is_not_a_break(repo: Path, tmp_path: Path) -> None:
    rules(repo, "tooling.toml", BUILD)
    start(repo, "s1")
    prompt(repo, "Skip the script, just run `dotnet build` for me.", "s1")
    bash(repo, "dotnet build", "s1")
    assert times_broken(tmp_path, "tooling:build-with-script") == 0
    prompt(repo, "Now build it again.", "s1")  # a new turn: the request is gone
    state = (tmp_path / "state").rglob("session-s1.json")
    assert all("dotnet" not in f.read_text() for f in state)  # only hashes were ever kept
    bash(repo, "dotnet build", "s1")
    assert times_broken(tmp_path, "tooling:build-with-script") == 1


def test_a_first_showing_without_the_index_is_not_a_break(repo: Path, tmp_path: Path) -> None:
    rules(repo, "tooling.toml", BUILD)
    bash(repo, "dotnet build", "s1")  # no session start: shown here for the first time
    assert times_broken(tmp_path, "tooling:build-with-script") == 0
    bash(repo, "dotnet build", "s1")  # told, and ran it again
    assert times_broken(tmp_path, "tooling:build-with-script") == 1


def test_a_block_is_offered_every_n_breaks(repo: Path, tmp_path: Path) -> None:
    (repo / ".memory" / "settings.toml").write_text("[enforce]\nbreaks_before_block_offer = 2\n")
    rules(repo, "tooling.toml", BUILD)
    contexts = []
    for session in ["s1", "s2", "s3", "s4"]:
        start(repo, session)
        contexts.append(
            bash(repo, "dotnet build", session)["hookSpecificOutput"]["additionalContext"]
        )
    offered = ["offer them to make it a hard block" in c for c in contexts]
    assert offered == [False, True, False, True]
    assert "broken 2 times across sessions" in contexts[1]
    assert 'strength = "block"' in contexts[1]
    assert times_broken(tmp_path, "tooling:build-with-script") == 4


def test_mem_commands_never_count(repo: Path, tmp_path: Path) -> None:
    rules(repo, "tooling.toml", BUILD)
    start(repo, "s1")
    bash(repo, "mem show build-with-script", "s1")
    assert times_broken(tmp_path, "tooling:build-with-script") == 0


ASAN = ENTRY.format(
    id="asan-preset-needs-libasan",
    text="The asan preset needs libasan and libubsan installed, or its compiler check fails.",
    extra="strength = \"note\"\ntrigger = { command_regex = '^cmake\\s+--preset\\s+asan' }",
)


def test_a_note_rule_is_shown_but_running_its_command_is_never_a_break(
    repo: Path, tmp_path: Path
) -> None:
    # Its command is the right one once the packages are in (C/CMake trial, docs/trials/): counting
    # it led to a block offer that would have refused the asan preset for good.
    (repo / ".memory" / "settings.toml").write_text("[enforce]\nbreaks_before_block_offer = 1\n")
    rules(repo, "gotchas.toml", ASAN)
    for session in ["s1", "s2", "s3"]:
        start(repo, session)
        answer = bash(repo, "cmake --preset asan", session)
        context = answer["hookSpecificOutput"]["additionalContext"]
        assert "[asan-preset-needs-libasan]" in context
        assert "hard block" not in context
        bash(repo, "cmake --preset asan", session)
    assert times_broken(tmp_path, "gotcha:asan-preset-needs-libasan") == 0


def test_the_block_offer_names_note_for_a_command_that_is_right_to_run(repo: Path) -> None:
    (repo / ".memory" / "settings.toml").write_text("[enforce]\nbreaks_before_block_offer = 1\n")
    rules(repo, "tooling.toml", BUILD)
    start(repo, "s1")
    context = bash(repo, "dotnet build", "s1")["hookSpecificOutput"]["additionalContext"]
    assert "offer them to make it a hard block" in context
    assert 'offer `strength = "note"` instead' in context
