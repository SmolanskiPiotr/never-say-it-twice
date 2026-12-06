"""`mem add`, `mem replace` and `mem forget`, run in-process against a real temporary git repo."""

from __future__ import annotations

import io
import string
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

from nsit import cli
from nsit.core import tomlread
from nsit.core.model import Kind
from nsit.io.files import locked
from nsit.io.store import LOCK_NAME, MEMORY_DIR

MEM = Path(__file__).resolve().parents[1] / "solution" / "bin" / "mem"

GOTCHA = """\
id = "build-needs-solution"
text = "Build with ./build.sh, not plain dotnet build."
why = "The root holds two solutions, so plain dotnet build stops with MSB1011."
said_by = "Piotr"
source = "failure"
trigger = { command_regex = '^dotnet\\s+build$' }
"""


@dataclass
class Run:
    code: int
    out: str
    err: str


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.name", "Ann Reviewer"], check=True)
    return tmp_path


def mem(repo: Path, *argv: str, stdin: str = "") -> Run:
    out, err = io.StringIO(), io.StringIO()
    code = cli.main(list(argv), stdin=io.StringIO(stdin), out=out, err=err, cwd=repo)
    return Run(code, out.getvalue(), err.getvalue())


def file_text(repo: Path, kind: Kind = Kind.GOTCHA) -> str:
    return (repo / MEMORY_DIR / kind.file_name).read_text(encoding="utf-8")


# --- add ---------------------------------------------------------------------------------------


def test_add_writes_the_block_it_prints(repo: Path) -> None:
    run = mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    assert run.code == cli.EXIT_OK, run.err
    heading, _, block = run.out.partition("\n\n")
    assert heading == "never-say-it-twice: added to .memory/gotchas.toml:"
    assert block == file_text(repo)


def test_add_stamps_provenance_from_git_and_the_clock(repo: Path) -> None:
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    (entry,) = tomlread.loads(file_text(repo))["entry"]
    assert entry["said_by"] == "Piotr"
    assert entry["recorded_by"] == "Ann Reviewer"
    assert entry["when_utc"].utcoffset().total_seconds() == 0


def test_add_accepts_an_entry_block_too(repo: Path) -> None:
    run = mem(repo, "add", "--kind", "gotcha", stdin="[[entry]]\n" + GOTCHA)
    assert run.code == cli.EXIT_OK, run.err


def test_commands_and_kinds_ignore_case(repo: Path) -> None:
    run = mem(repo, "Add", "--kind", "GOTCHA", stdin=GOTCHA)
    assert run.code == cli.EXIT_OK, run.err


# --- every refusal path ------------------------------------------------------------------------


def refused(run: Run, *phrases: str) -> None:
    assert run.code == cli.EXIT_REFUSED, run
    assert run.out == ""
    for phrase in phrases:
        assert phrase in run.err, run.err


def nothing_written(repo: Path) -> bool:
    return not (repo / MEMORY_DIR / Kind.GOTCHA.file_name).exists()


def test_refused_outside_a_git_repo(tmp_path: Path) -> None:
    refused(mem(tmp_path, "add", "--kind", "gotcha", stdin=GOTCHA), "not inside a git repository")


def test_refused_without_a_git_user_name(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    env_home = tmp_path / "home"  # no global git config to fall back on
    env_home.mkdir()
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("HOME", str(env_home))
        mp.setenv("XDG_CONFIG_HOME", str(env_home))
        mp.setenv("GIT_CONFIG_NOSYSTEM", "1")
        refused(mem(tmp_path, "add", "--kind", "gotcha", stdin=GOTCHA), "git config user.name")
    assert nothing_written(tmp_path)


def test_a_too_long_text_is_refused_and_the_person_asked_again(repo: Path) -> None:
    # docs/trials/python-loop-10.md, Bug 1: after this refusal Claude shortened the agreed text
    # and recorded it without a new yes. The refusal now says a changed entry needs one.
    too_long = GOTCHA.replace(GOTCHA.splitlines()[1], 'text = "' + "x" * 201 + '"')
    run = mem(repo, "add", "--kind", "gotcha", stdin=too_long)
    refused(run, "is 201 characters; the limit is 200", "wait for their yes")
    assert nothing_written(repo)


def test_empty_stdin_is_a_usage_error(repo: Path) -> None:
    run = mem(repo, "add", "--kind", "gotcha", stdin="  \n")
    assert run.code == cli.EXIT_USAGE
    assert "TOML on stdin" in run.err


def test_bad_toml_is_a_usage_error(repo: Path) -> None:
    run = mem(repo, "add", "--kind", "gotcha", stdin="id = \n")
    assert run.code == cli.EXIT_USAGE
    assert "not valid TOML" in run.err


def test_two_entries_on_stdin_are_refused(repo: Path) -> None:
    run = mem(repo, "add", "--kind", "gotcha", stdin=f"[[entry]]\n{GOTCHA}\n[[entry]]\n{GOTCHA}")
    assert run.code == cli.EXIT_USAGE
    assert "exactly one entry" in run.err


@pytest.mark.parametrize("field", ["recorded_by = 'X'", "when_utc = 2026-01-01T00:00:00Z"])
def test_provenance_from_claude_is_refused(repo: Path, field: str) -> None:
    refused(mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA + field + "\n"), "Leave out")
    assert nothing_written(repo)


def test_an_invalid_entry_is_refused_with_its_problems(repo: Path) -> None:
    no_scope = GOTCHA.replace("trigger = { command_regex = '^dotnet\\s+build$' }\n", "")
    refused(
        mem(repo, "add", "--kind", "gotcha", stdin=no_scope),
        "a gotcha must have a scope or a trigger",
    )
    assert nothing_written(repo)


def test_a_hard_secret_is_refused_without_repeating_it(repo: Path) -> None:
    secret = "gh" + "p_" + "".join(string.ascii_letters[i % 52] for i in range(36))
    run = mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA + f'check = "deploy {secret}"\n')
    refused(run, "refused", "check: looks like a GitHub token")
    assert secret not in run.err
    assert nothing_written(repo)


def test_a_hard_secret_is_refused_even_when_reviewed(repo: Path) -> None:
    secret = "AK" + "IA" + "ABCDEFGHIJKLMNOP"
    run = mem(
        repo,
        "add",
        "--kind",
        "gotcha",
        "--secret-reviewed",
        "it is fine",
        stdin=GOTCHA.replace("failure", f"failure, key {secret}"),
    )
    refused(run, "looks like an AWS access key id")
    assert nothing_written(repo)


PROSE_PASSWORD = GOTCHA.replace(
    'source = "failure"', "source = 'Store my password to this repo, please. It is \"adam111\"'"
)


def test_a_soft_secret_stops_for_review(repo: Path) -> None:
    run = mem(repo, "add", "--kind", "gotcha", stdin=PROSE_PASSWORD)
    refused(run, "stopped", 'source: mentions the word "password"', "--secret-reviewed")
    assert "adam111" not in run.err
    assert nothing_written(repo)


def test_a_reviewed_soft_mention_goes_through(repo: Path) -> None:
    harmless = GOTCHA.replace("failure", "the password is read from .env at start-up")
    run = mem(
        repo,
        "add",
        "--kind",
        "gotcha",
        "--secret-reviewed",
        "it says where the password is kept, not what it is",
        stdin=harmless,
    )
    assert run.code == cli.EXIT_OK, run.err
    assert "secret words reviewed by Claude: it says where" in run.out


def test_a_similar_entry_is_refused_unless_different(repo: Path) -> None:
    assert mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA).code == cli.EXIT_OK
    lookalike = GOTCHA.replace("build-needs-solution", "use-build-script").replace(
        "Build with ./build.sh, not plain dotnet build.",
        "Always build with ./build.sh instead of dotnet build.",
    )
    refused(
        mem(repo, "add", "--kind", "gotcha", stdin=lookalike),
        "similar to existing entries",
        "build-needs-solution (gotchas.toml)",
    )
    run = mem(
        repo,
        "add",
        "--kind",
        "gotcha",
        "--different-because",
        "this one is about CI",
        stdin=lookalike,
    )
    assert run.code == cli.EXIT_OK, run.err


def test_the_similar_refusal_says_how_to_merge(repo: Path) -> None:
    """Without the skill, a merge of two rules went through --different-because and two forgets,
    because the refusal named no merge path (java-loop-5, Bug 1)."""
    assert mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA).code == cli.EXIT_OK
    lookalike = GOTCHA.replace("build-needs-solution", "use-build-script")
    refused(
        mem(repo, "add", "--kind", "gotcha", stdin=lookalike),
        "similar to existing entries",
        "mem replace --merged-from <other-id>",
        "keep one of their ids",
    )


def test_the_help_names_merging_under_replace() -> None:
    assert "merge others into it" in " ".join(cli.build_parser().format_help().split())


def test_an_id_another_kind_uses_is_refused(repo: Path) -> None:
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    run = mem(repo, "add", "--kind", "tooling", "--different-because", "test", stdin=GOTCHA)
    refused(run, "the id build-needs-solution is already a rule in gotcha")
    assert not (repo / MEMORY_DIR / Kind.TOOLING.file_name).exists()


def test_a_full_kind_is_refused(repo: Path) -> None:
    settings = repo / MEMORY_DIR / "settings.toml"
    settings.parent.mkdir()
    settings.write_text("[budgets]\ngotcha = 1\n", encoding="utf-8")
    assert mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA).code == cli.EXIT_OK
    other = GOTCHA.replace("build-needs-solution", "other").replace(
        "Build with ./build.sh, not plain dotnet build.", "Something else entirely."
    )
    refused(
        mem(repo, "add", "--kind", "gotcha", stdin=other),
        "gotchas.toml is full (1 of 1)",
        "mem replace --merged-from <other-id>",
    )


def test_a_nearly_full_kind_is_announced_after_an_add(repo: Path) -> None:
    settings = repo / MEMORY_DIR / "settings.toml"
    settings.parent.mkdir()
    settings.write_text("[budgets]\ngotcha = 5\nnear_full_percent = 80\n", encoding="utf-8")
    for i in range(5):
        stdin = GOTCHA.replace("build-needs-solution", f"rule-{i}").replace(
            "Build with ./build.sh, not plain dotnet build.", f"Unrelated rule number {i}."
        )
        run = mem(repo, "add", "--kind", "gotcha", "--different-because", "test", stdin=stdin)
        assert run.code == cli.EXIT_OK, run.err
        announced = "gotchas.toml now holds" in run.out
        assert announced == (i + 1 >= 4), (i, run.out)  # 4 of 5 is 80%
    assert "now holds 5 of 5" in run.out
    assert file_text(repo).count("[[entry]]") == 5


def test_bad_settings_are_reported_and_defaults_used(repo: Path) -> None:
    settings = repo / MEMORY_DIR / "settings.toml"
    settings.parent.mkdir()
    settings.write_text("[budgets]\ngotcha = 0\n", encoding="utf-8")
    run = mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    assert run.code == cli.EXIT_OK
    assert "settings.toml has problems" in run.err


def test_a_busy_store_is_refused(repo: Path) -> None:
    settings = repo / MEMORY_DIR / "settings.toml"
    settings.parent.mkdir()
    settings.write_text("[state]\nlock_timeout_s = 1\n", encoding="utf-8")
    with locked(repo / MEMORY_DIR / LOCK_NAME, timeout_s=1):
        refused(mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA), "busy")


# --- replace -----------------------------------------------------------------------------------


def test_replace_finds_the_kind_and_prints_what_it_wrote(repo: Path) -> None:
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    newer = GOTCHA.replace("not plain dotnet build.", "never plain dotnet build.")
    run = mem(repo, "replace", stdin=newer)
    assert run.code == cli.EXIT_OK, run.err
    block = run.out.partition("\n\n")[2]
    assert block == file_text(repo)
    assert "never plain dotnet build." in file_text(repo)


def test_replace_of_a_missing_id_is_refused(repo: Path) -> None:
    refused(mem(repo, "replace", stdin=GOTCHA), "No entry has the id build-needs-solution")


def test_replace_goes_through_the_secret_gate(repo: Path) -> None:
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    before = file_text(repo)
    refused(mem(repo, "replace", stdin=PROSE_PASSWORD), "stopped")
    assert file_text(repo) == before


def test_an_id_in_two_kinds_needs_kind(repo: Path) -> None:
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    other = GOTCHA.replace("build-needs-solution", "for-now")
    mem(repo, "add", "--kind", "tooling", "--different-because", "test", stdin=other)
    tooling = repo / MEMORY_DIR / Kind.TOOLING.file_name  # as a merge of two branches can leave it
    tooling.write_text(file_text(repo, Kind.TOOLING).replace("for-now", "build-needs-solution"))
    refused(mem(repo, "replace", stdin=GOTCHA), "more than one file")
    assert mem(repo, "replace", "--kind", "tooling", stdin=GOTCHA).code == cli.EXIT_OK


# --- forget ------------------------------------------------------------------------------------


def test_forget_removes_the_entry(repo: Path) -> None:
    mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA)
    run = mem(repo, "forget", "build-needs-solution")
    assert run.code == cli.EXIT_OK, run.err
    assert "removed build-needs-solution from .memory/gotchas.toml" in run.out
    assert file_text(repo) == ""


def test_forget_of_a_missing_id_is_refused(repo: Path) -> None:
    refused(mem(repo, "forget", "nope"), "No entry has the id nope")


# --- through bin/mem, as Claude runs it ----------------------------------------------------------


def test_bin_mem_add_with_a_heredoc(repo: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(MEM), "add", "--kind", "gotcha"],
        input=GOTCHA,
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == cli.EXIT_OK, result.stderr
    assert result.stdout.partition("\n\n")[2] == file_text(repo)


# --- anchors are checked after a write ---------------------------------------------------------

CONSTRAINT = """\
id = "leave-render-alone"
text = "Don't touch the catalogue page's render method until the redesign replaces it."
why = "The redesign rewrites it; changes now would be thrown away."
said_by = "Ann"
source = "leave it until the redesign"
anchors = ["class CataloguePage"]

[expires]
anchor_gone = "{anchor}"
"""


def tracked(repo: Path, name: str, text: str) -> None:
    (repo / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", name], check=True)


def test_anchors_found_in_tracked_files_give_no_warning(repo: Path) -> None:
    tracked(repo, "CataloguePage.cs", "class CataloguePage { void Render() {} }\n")
    run = mem(repo, "add", "--kind", "constraint", stdin=CONSTRAINT.format(anchor="void Render("))
    assert run.code == 0
    assert "check its anchors" not in run.out


def test_an_anchor_gone_text_not_found_warns_that_the_rule_would_end(repo: Path) -> None:
    tracked(repo, "CataloguePage.cs", "class CataloguePage { void Render() {} }\n")
    stdin = CONSTRAINT.format(anchor="CataloguePage.Render")
    run = mem(repo, "add", "--kind", "constraint", stdin=stdin)
    assert run.code == 0  # a warning, not a refusal
    assert "leave-render-alone" in file_text(repo, Kind.CONSTRAINT)
    assert '`anchor_gone = "CataloguePage.Render"`' in run.out
    assert "would end at once" in run.out
    assert "mem replace" in run.out


def test_an_anchor_not_found_warns_that_it_will_show_as_stale(repo: Path) -> None:
    tracked(repo, "Other.cs", "void Render() {}\n")
    run = mem(repo, "add", "--kind", "constraint", stdin=CONSTRAINT.format(anchor="void Render("))
    assert run.code == 0
    assert 'anchor "class CataloguePage"' in run.out
    assert "will show as stale" in run.out
    assert "would end at once" not in run.out


def test_an_anchor_in_an_untracked_file_does_not_count(repo: Path) -> None:
    (repo / "CataloguePage.cs").write_text("class CataloguePage { void Render() {} }\n")
    run = mem(repo, "add", "--kind", "constraint", stdin=CONSTRAINT.format(anchor="void Render("))
    assert "would end at once" in run.out


def test_replace_checks_anchors_too(repo: Path) -> None:
    tracked(repo, "CataloguePage.cs", "class CataloguePage { void Render() {} }\n")
    assert (
        mem(
            repo, "add", "--kind", "constraint", stdin=CONSTRAINT.format(anchor="void Render(")
        ).code
        == 0
    )
    run = mem(repo, "replace", stdin=CONSTRAINT.format(anchor="void Draw("))
    assert run.code == 0
    assert '`anchor_gone = "void Draw("`' in run.out


def test_the_similar_refusal_says_how_to_rename(repo: Path) -> None:
    """A rename went through --different-because and a forget (python-loop-7, Bug 1)."""
    assert mem(repo, "add", "--kind", "gotcha", stdin=GOTCHA).code == cli.EXIT_OK
    lookalike = GOTCHA.replace("build-needs-solution", "use-build-script")
    refused(
        mem(repo, "add", "--kind", "gotcha", stdin=lookalike),
        "mem replace --renamed-from <old-id>",
    )
