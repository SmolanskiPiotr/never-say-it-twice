"""`mem init`, `mem status`, `mem list` and `mem show`, against a real temporary git repo."""

from __future__ import annotations

import io
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from nsit import cli
from nsit.core import managed, settings, tomlread
from nsit.core.managed import MARKDOWN
from nsit.core.model import Kind
from nsit.core.settings import Settings
from nsit.init_command import CLAUDE_MD_BODY, settings_template

GOTCHA = """\
id = "build-needs-solution"
text = "Build with ./build.sh, not plain dotnet build."
why = "The root holds two solutions."
said_by = "Piotr"
source = "failure"
trigger = { command_regex = '^dotnet\\s+build$' }
"""

PRINCIPLE = """\
id = "utc-everywhere"
text = "Store every timestamp in UTC."
why = "The servers run in three time zones."
said_by = "Ann"
source = "the servers are in three zones"
"""


@dataclass
class Run:
    code: int
    out: str
    err: str


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.name", "Piotr"], check=True)
    return tmp_path


def mem(repo: Path, *argv: str, stdin: str = "") -> Run:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err, cwd=repo)
    return Run(code, out.getvalue(), err.getvalue())


def snapshot(repo: Path) -> dict[str, str]:
    files = [p for p in repo.rglob("*") if p.is_file() and ".git" not in p.relative_to(repo).parts]
    return {str(p.relative_to(repo)): p.read_text(encoding="utf-8") for p in files}


def git_out(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout


# --- init --------------------------------------------------------------------------------------


def test_init_sets_up_a_fresh_repo(repo: Path) -> None:
    run = mem(repo, "init")
    assert run.code == cli.EXIT_OK, run.err
    assert (repo / ".memory" / "settings.toml").read_text(encoding="utf-8") == settings_template()
    claude = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude.startswith(MARKDOWN.start + "\n## Project memory")
    assert claude.endswith(MARKDOWN.end + "\n")
    assert "created" in run.out


def test_init_twice_changes_nothing(repo: Path) -> None:
    mem(repo, "init")
    before = snapshot(repo)
    run = mem(repo, "init")
    assert run.code == cli.EXIT_OK
    assert snapshot(repo) == before
    assert "already up to date" in run.out
    assert "kept as it is" in run.out


def test_init_sets_no_merge_driver_for_rule_files(repo: Path) -> None:
    mem(repo, "init")
    for kind in Kind:
        out = git_out(repo, "check-attr", "merge", f".memory/{kind.file_name}")
        assert out.strip().endswith("merge: unspecified"), out


def test_the_lock_file_is_ignored_by_git(repo: Path) -> None:
    mem(repo, "init")
    assert git_out(repo, "check-ignore", ".memory/.lock").strip() == ".memory/.lock"


PERSON_TEXT_BEFORE = "# Our project\n\nHand-written notes, keep them.\n\n"
PERSON_TEXT_AFTER = "\n## More notes\nAlso hand-written.\n"


def test_the_block_says_what_to_do_without_the_plugin() -> None:
    """A teammate without the plugin, or a repo left after uninstalling, still loads the block:
    it must not send Claude looking for `mem`."""
    first, rest = CLAUDE_MD_BODY.split("\n\n", 1)[1].split("\n\n", 1)
    first = " ".join(first.split())
    assert "If `mem` is not on PATH" in first  # said before any instruction to use it
    assert "ignore the rest of this section" in first
    assert "don't look for it or install it" in first
    assert "`mem`" in rest


def test_init_touches_only_its_block_in_claude_md(repo: Path) -> None:
    old_block = f"{MARKDOWN.start}\nan old version of the pointer\n{MARKDOWN.end}\n"
    (repo / "CLAUDE.md").write_text(
        PERSON_TEXT_BEFORE + old_block + PERSON_TEXT_AFTER, encoding="utf-8"
    )
    assert mem(repo, "init").code == cli.EXIT_OK
    after = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    assert after.startswith(PERSON_TEXT_BEFORE + MARKDOWN.start + "\n## Project memory")
    assert after.endswith(MARKDOWN.end + "\n" + PERSON_TEXT_AFTER)
    assert "an old version" not in after


def test_init_appends_to_a_claude_md_without_markers(repo: Path) -> None:
    (repo / "CLAUDE.md").write_text("# Our project\nNo newline at the end", encoding="utf-8")
    mem(repo, "init")
    after = (repo / "CLAUDE.md").read_text(encoding="utf-8")
    assert after.startswith("# Our project\nNo newline at the end\n\n" + MARKDOWN.start)


def test_init_removes_only_the_old_union_block_from_gitattributes(repo: Path) -> None:
    old = "# never-say-it-twice:start\n.memory/gotchas.toml merge=union\n# never-say-it-twice:end\n"
    (repo / ".gitattributes").write_text("*.sh text eol=lf\n\n" + old, encoding="utf-8")
    run = mem(repo, "init")
    assert "removed the old merge=union block" in run.out
    assert (repo / ".gitattributes").read_text(encoding="utf-8") == "*.sh text eol=lf\n"
    assert "gitattributes" not in mem(repo, "init").out  # nothing more to do


@pytest.mark.parametrize(
    "broken",
    [
        f"notes\n{MARKDOWN.start}\nno end marker\n",
        f"{MARKDOWN.end}\nreversed\n{MARKDOWN.start}\n",
        f"{MARKDOWN.start}\na\n{MARKDOWN.end}\n{MARKDOWN.start}\nb\n{MARKDOWN.end}\n",
    ],
)
def test_broken_markers_leave_the_file_alone(repo: Path, broken: str) -> None:
    (repo / "CLAUDE.md").write_text(broken, encoding="utf-8")
    run = mem(repo, "init")
    assert run.code == cli.EXIT_REFUSED
    assert "CLAUDE.md: not changed: its" in run.out
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8") == broken
    assert (repo / ".memory" / "settings.toml").exists()  # the rest of init still ran


def test_an_existing_settings_file_is_kept(repo: Path) -> None:
    (repo / ".memory").mkdir()
    (repo / ".memory" / "settings.toml").write_text("[budgets]\ngotcha = 5\n", encoding="utf-8")
    mem(repo, "init")
    text = (repo / ".memory" / "settings.toml").read_text(encoding="utf-8")
    assert text == "[budgets]\ngotcha = 5\n"


def test_the_settings_template_lists_every_default() -> None:
    template = settings_template()
    assert settings.load(tomlread.loads(template)) == (Settings(), [])  # all commented out
    uncommented = template.replace("\n# ", "\n").split("\n", 3)[3]  # keep the header comments
    loaded, problems = settings.load(tomlread.loads(uncommented))
    assert problems == []
    assert loaded == Settings()


# --- managed blocks, pure ----------------------------------------------------------------------


def test_upsert_into_an_empty_file() -> None:
    text, problem = managed.upsert("", MARKDOWN, "body")
    assert problem == ""
    assert text == f"{MARKDOWN.start}\nbody\n{MARKDOWN.end}\n"


def test_upsert_replaces_only_between_markers() -> None:
    old = f"before\n{MARKDOWN.start}\nold\n{MARKDOWN.end}\nafter\n"
    text, _ = managed.upsert(old, MARKDOWN, "new")
    assert text == f"before\n{MARKDOWN.start}\nnew\n{MARKDOWN.end}\nafter\n"


# --- status, list, show ------------------------------------------------------------------------


def test_status_before_init(repo: Path) -> None:
    run = mem(repo)
    assert run.code == cli.EXIT_OK
    assert "no .memory/ yet" in run.out


def test_status_counts_and_problems(repo: Path) -> None:
    mem(repo, "init")
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    run = mem(repo, "status")
    assert run.code == cli.EXIT_OK
    assert "  gotchas.toml      1 of 40\n" in run.out
    assert "No problems found." in run.out
    path = repo / ".memory" / "principles.toml"
    path.write_text('[[entry]]\nid = "x"\n', encoding="utf-8")
    run = mem(repo, "STATUS")
    assert "Problems (entries with errors are not used):" in run.out
    assert "error: x.text: is required" in run.out


def test_list_and_full_list(repo: Path) -> None:
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    mem(repo, "add", "--kind", "principle", stdin=PRINCIPLE)
    run = mem(repo, "list")
    assert run.out.splitlines() == [
        "principle utc-everywhere: Store every timestamp in UTC. (everywhere)",
        "gotcha build-needs-solution: Build with ./build.sh, not plain dotnet build. "
        "(command_regex ^dotnet\\s+build$)",
    ]
    run = mem(repo, "list", "--kind", "principle", "--full")
    lines = run.out.splitlines()
    assert lines[1] == "    why: The servers run in three time zones."
    assert lines[2].startswith("    said by Ann, recorded by Piotr, 20")


def test_show_prints_the_entry_as_stored(repo: Path) -> None:
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    path = repo / ".memory" / "gotchas.toml"
    path.write_text("# a hand-written comment\n" + path.read_text(encoding="utf-8"))
    run = mem(repo, "show", "build-needs-solution")
    assert run.code == cli.EXIT_OK
    assert run.out.startswith("# .memory/gotchas.toml\n# a hand-written comment\n[[entry]]\n")


def test_show_a_missing_id(repo: Path) -> None:
    run = mem(repo, "show", "nope")
    assert run.code == cli.EXIT_REFUSED
    assert "No entry has the id nope" in run.err


FAKE_GITHUB_TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"  # split so no scanner flags it


def committed_secret(repo: Path) -> None:
    """A rule that got a token past the write gate (a hand edit, a teammate's commit)."""
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    path = repo / ".memory" / "gotchas.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("The root holds two solutions.", FAKE_GITHUB_TOKEN))


def test_list_withholds_an_entry_holding_a_secret(repo: Path) -> None:
    committed_secret(repo)
    mem(repo, "add", "--kind", "principle", stdin=PRINCIPLE)
    for argv in (["list"], ["list", "--full"], ["list", "--kind", "gotcha", "--full"]):
        run = mem(repo, *argv)
        assert run.code == cli.EXIT_OK
        assert FAKE_GITHUB_TOKEN not in run.out + run.err
        assert "gotcha build-needs-solution:" not in run.out
        assert "withheld" in run.out
        assert "gotchas.toml: build-needs-solution (a GitHub token)" in run.out
    assert "utc-everywhere" in mem(repo, "list").out
    assert "withheld" not in mem(repo, "list", "--kind", "principle").out


def test_show_refuses_an_entry_holding_a_secret(repo: Path) -> None:
    committed_secret(repo)
    run = mem(repo, "show", "build-needs-solution")
    assert run.code == cli.EXIT_REFUSED
    assert run.out == ""
    assert FAKE_GITHUB_TOKEN not in run.err
    assert "gotchas.toml: build-needs-solution (a GitHub token)" in run.err
