"""SessionStart leaves expired entries out and reports them; stale pointers are flagged."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from nsit import cli

LEAVE_PAGE = """\
id = "leave-catalogue-page"
text = "Don't change CataloguePage.cs until the redesign branch is merged."
why = "The redesign rewrites the page; changes made now would be thrown away."
said_by = "Ann"
source = "leave the page alone until the redesign is merged"

[scope]
paths = ["CataloguePage.cs"]

[expires]
branch_merged = "redesign"
"""


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def commit(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "-q", "-b", "main")
    for key, value in [("user.name", "Ann"), ("user.email", "ann@example.test")]:
        git(path, "config", key, value)
    git(path, "config", "commit.gpgsign", "false")
    (path / "CataloguePage.cs").write_text("class CataloguePage { void Render() {} }\n")
    (path / ".memory").mkdir()
    commit(path, "start")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    return path


def mem_add(repo: Path, kind: str, entry: str) -> None:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(["add", "--kind", kind], stdin=io.StringIO(entry), out=out, err=err, cwd=repo)
    assert code == 0, err.getvalue()


def hook(repo: Path, event: str, payload: dict[str, Any]) -> dict[str, Any]:
    out = io.StringIO()
    stdin = io.StringIO(json.dumps({"cwd": str(repo), **payload}))
    assert cli.main(["hook", event], stdin=stdin, out=out, cwd=repo) == 0
    answer: dict[str, Any] = json.loads(out.getvalue())
    return answer


def digest(repo: Path, session: str = "s-1") -> str:
    answer = hook(repo, "session-start", {"session_id": session, "source": "startup"})
    text: str = answer.get("hookSpecificOutput", {}).get("additionalContext", "")
    return text


def edit_page(repo: Path, session: str = "s-1") -> dict[str, Any]:
    payload = {
        "session_id": session,
        "tool_name": "Edit",
        "tool_input": {"file_path": str(repo / "CataloguePage.cs"), "new_string": "x"},
    }
    return hook(repo, "pre-tool-use", payload)


def merge_redesign(repo: Path) -> None:
    git(repo, "switch", "-q", "-C", "redesign")
    (repo / "NewPage.cs").write_text("class NewPage {}\n")
    commit(repo, "the redesign")
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "redesign")


# --- expired -------------------------------------------------------------------------------------


def test_a_rule_applies_until_its_branch_is_merged(repo: Path) -> None:
    mem_add(repo, "constraint", LEAVE_PAGE)
    git(repo, "branch", "redesign")
    assert "expired" not in digest(repo)
    assert "leave-catalogue-page" in str(edit_page(repo))


def test_a_merged_branch_ends_the_rule_and_claude_is_told_to_propose_removal(repo: Path) -> None:
    mem_add(repo, "constraint", LEAVE_PAGE)
    merge_redesign(repo)
    text = digest(repo)
    assert "expired: [leave-catalogue-page] constraint" in text
    assert "branch `redesign` is merged into the main line" in text
    assert "`mem forget leave-catalogue-page`" in text
    assert edit_page(repo) == {}  # the other hooks leave it out for the rest of the session


def test_each_session_decides_again(repo: Path) -> None:
    mem_add(repo, "constraint", LEAVE_PAGE)
    git(repo, "branch", "redesign")
    digest(repo, session="before")
    merge_redesign(repo)
    assert edit_page(repo, session="before") != {}  # decided at its own start
    assert "expired: [leave-catalogue-page]" in digest(repo, session="after")
    assert edit_page(repo, session="after") == {}


def test_a_past_date_ends_a_rule(repo: Path) -> None:
    freeze = LEAVE_PAGE.replace('branch_merged = "redesign"', "date_after = 2020-01-01T00:00:00Z")
    mem_add(repo, "constraint", freeze)
    assert "its end date (2020-01-01) has passed" in digest(repo)


def test_an_unknown_branch_keeps_the_rule(repo: Path) -> None:
    mem_add(repo, "constraint", LEAVE_PAGE)  # no redesign branch here at all
    assert "expired" not in digest(repo)
    assert edit_page(repo) != {}


# --- stale ---------------------------------------------------------------------------------------

GOTCHA = """\
id = "render-is-slow"
text = "CataloguePage.Render is slow on large catalogues; page the results."
why = "It renders every book at once."
said_by = "Ann"
source = "seen in production"
anchors = ["{anchor}"]

[scope]
paths = ["{path}"]
"""


def test_live_pointers_are_not_flagged(repo: Path) -> None:
    mem_add(repo, "gotcha", GOTCHA.format(anchor="void Render(", path="*.cs"))
    assert "stale" not in digest(repo)


def test_a_gone_anchor_and_an_unmatched_path_are_flagged(repo: Path) -> None:
    mem_add(repo, "gotcha", GOTCHA.format(anchor="void Draw(", path="pages/**"))
    text = digest(repo)
    assert 'stale: [render-is-slow] gotcha: nothing tracked matches its anchor "void Draw("' in text
    assert 'path "pages/**"' in text
    assert "`mem replace`" in text
    assert "expired" not in text  # stale is reported, not removed


CONTENT = """\
id = "nodes-free-themselves"
text = "Every Node subclass frees what it allocates in _ExitTree."
why = "Leaked nodes kept the old scene alive."
said_by = "Ann"
source = "said in review"

[scope]
content = '{regex}'
"""


def test_a_content_pattern_matching_no_file_is_not_stale(repo: Path) -> None:
    # dormant, not gone: the next Node subclass will match it again
    mem_add(repo, "convention", CONTENT.format(regex=r"class \w+ : Node"))
    assert "stale" not in digest(repo)


def test_a_ban_on_text_nothing_holds_is_not_stale(repo: Path) -> None:
    # python-loop-1.md, Bug 1: "no float( in src/" matches nothing when the rule is kept
    (repo / "src").mkdir()
    (repo / "src" / "money.py").write_text("from decimal import Decimal\n")
    commit(repo, "money")
    ban = CONTENT.format(regex=r"\bfloat\(").replace("[scope]\n", '[scope]\npaths = ["src/**"]\n')
    mem_add(repo, "convention", ban)
    assert "stale" not in digest(repo)


def test_a_path_glob_matching_no_file_is_still_stale(repo: Path) -> None:
    ban = CONTENT.format(regex=r"\bfloat\(").replace("[scope]\n", '[scope]\npaths = ["lib/**"]\n')
    mem_add(repo, "convention", ban)
    text = digest(repo)
    assert 'path "lib/**"' in text
    assert "content" not in text.split("stale:")[1].split("\n")[0]
