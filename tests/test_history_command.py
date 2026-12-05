"""`mem history <id>`: every commit that changed one rule, followed by git through each edit."""

from __future__ import annotations

import io
import subprocess
from pathlib import Path

import pytest

from nsit import cli
from nsit.core import blocks
from nsit.io.store import MEMORY_DIR

FAKE_GITHUB_TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"  # split so no scanner flags it
CONVENTIONS = f"{MEMORY_DIR}/conventions.toml"


def rule(entry_id: str, text: str, why: str = "A reason.") -> str:
    return (
        f'id = "{entry_id}"\ntext = "{text}"\nwhy = "{why}"\nsaid_by = "Ann"\n'
        'source = "said in review"\n\n[scope]\npaths = ["src/**"]\n'
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    for args in (
        ["init", "-q"],
        ["config", "user.name", "Ann"],
        ["config", "user.email", "a@x.invalid"],
        ["config", "commit.gpgsign", "false"],
    ):
        git(tmp_path, *args)
    assert mem(tmp_path, "init")[0] == 0
    return tmp_path


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=True)


def commit(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)


def mem(repo: Path, *argv: str, stdin: str = "") -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err, cwd=repo)
    return code, out.getvalue(), err.getvalue()


def test_history_follows_the_rule_through_each_change(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=rule("indent", "Indent with tabs."))
    commit(repo, "Rule: tabs")
    mem(repo, "add", "--kind", "convention", stdin=rule("naming", "Keep functions short."))
    commit(repo, "Rule: short functions")
    mem(repo, "replace", stdin=rule("indent", "Indent with four spaces.", "The formatter."))
    commit(repo, "Switch to spaces")
    code, out, _ = mem(repo, "history", "indent")
    assert code == 0
    assert "history of indent in .memory/conventions.toml" in out
    assert out.index("Switch to spaces") < out.index("Rule: tabs")  # newest first
    assert '+text = "Indent with four spaces."' in out
    assert '-text = "Indent with tabs."' in out
    assert "Rule: short functions" not in out  # another rule's change


def test_history_of_a_rule_not_committed_yet_is_refused(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=rule("indent", "Indent with tabs."))
    code, _, err = mem(repo, "history", "indent")
    assert code != 0
    assert "no history for it" in err
    assert "git log -S 'id = \"indent\"' -- .memory" in err  # python-loop-4.md, Bug 1


def test_history_withholds_a_secret_that_was_once_committed(repo: Path) -> None:
    mem(repo, "add", "--kind", "convention", stdin=rule("deploy", "Deploy with the script."))
    path = repo / CONVENTIONS
    clean = path.read_text()
    path.write_text(clean.replace("A reason.", f"Token {FAKE_GITHUB_TOKEN} works."))  # by hand
    commit(repo, "Oops")
    path.write_text(clean)
    commit(repo, "Remove the token")
    code, out, _ = mem(repo, "history", "deploy")
    assert code == 0
    assert FAKE_GITHUB_TOKEN not in out
    assert "withheld" in out
    assert "treat it as leaked" in out


def test_entry_lines_point_at_the_entry_without_its_comments() -> None:
    text = (
        '# about the file\n\n[[entry]]\nid = "a"\n\n# about b\n[[entry]]\nid = "b"\ntext = "x"\n\n'
    )
    rule_file, _ = blocks.split(text, "f")
    assert rule_file is not None
    assert blocks.entry_lines(rule_file, 0) == (3, 4)
    assert blocks.entry_lines(rule_file, 1) == (7, 9)
