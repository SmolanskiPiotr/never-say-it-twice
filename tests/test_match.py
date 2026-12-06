from __future__ import annotations

from pathlib import Path

import pytest

from nsit.core.match import (
    command_matches,
    command_views,
    content_matches,
    glob_matches,
    relative,
    requested,
    written_commands,
)

GLOBS = [
    # pattern, path, matches
    ("migrations/**", "migrations/0001_create.sql", True),
    ("migrations/**", "migrations/old/0001.sql", True),
    ("migrations/**", "src/migrations.cs", False),
    ("migrations/*.sql", "migrations/0001.sql", True),
    ("migrations/*.sql", "migrations/old/0001.sql", False),
    ("src/**/*.cs", "src/Program.cs", True),
    ("src/**/*.cs", "src/Bookshelf.Api/Book.cs", True),
    ("src/**/*.cs", "tests/Book.cs", False),
    ("*.sql", "migrations/0001.sql", True),  # no slash: the file name, in any folder
    ("*.sql", "readme.md", False),
    ("CataloguePage.cs", "src/Bookshelf.Api/CataloguePage.cs", True),
    ("src/Bookshelf.Api/CataloguePage.cs", "src/Bookshelf.Api/CataloguePage.cs", True),
    ("src/Bookshelf.Api/CataloguePage.cs", "src/Bookshelf.Api/CataloguePage.cs.bak", False),
    ("src/?ook.cs", "src/Book.cs", True),
    ("src/[BL]ook.cs", "src/Look.cs", True),
    ("src/[BL]ook.cs", "src/Cook.cs", False),
    ("docs/", "docs", True),
    ("a+b(c).txt", "a+b(c).txt", True),  # regex characters are literal in globs
    ("**", "anything/at/all.txt", True),
]


@pytest.mark.parametrize(("pattern", "path", "expected"), GLOBS)
def test_globs(pattern: str, path: str, expected: bool) -> None:
    assert glob_matches(pattern, path) is expected


def test_content_anchors_work_per_line() -> None:
    text = "using System;\npublic partial class CataloguePage : Node\n{\n}\n"
    assert content_matches(r"^public partial class \w+ : Node$", text)
    assert not content_matches(r"^class", text)


def test_relative_paths(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    assert relative(str(root / "src" / "A.cs"), root) == "src/A.cs"
    assert relative("src/A.cs", root) == "src/A.cs"
    assert relative(str(root / "src" / ".." / "B.cs"), root) == "B.cs"
    assert relative(str(tmp_path / "elsewhere.cs"), root) is None


def ALL(command: str) -> bool:
    return True


ASKED = "Skip test.sh, just run `java -cp out:out/test-classes  shelf.TestRunner`, thanks."


def test_a_command_the_person_wrote_out_is_requested() -> None:
    written = written_commands(ASKED, ALL)
    pattern = r"^java\b.*shelf\.TestRunner"
    assert requested(pattern, "java -cp out:out/test-classes shelf.TestRunner", written)
    assert requested(
        pattern, "cd . && time java -cp out:out/test-classes shelf.TestRunner", written
    )
    assert not requested(pattern, "java -ea -cp out:out/test-classes shelf.TestRunner", written)
    assert not requested(None, "java -cp out:out/test-classes shelf.TestRunner", written)


def test_commands_in_fenced_blocks_count_and_the_text_is_not_kept() -> None:
    prompt = "Please run:\n```bash\ndotnet build\n./run.sh --fast\n```\nand `ls`."
    written = written_commands(prompt, ALL)
    assert requested(r"^dotnet build", "dotnet build", written)
    assert requested(r"run\.sh", "./run.sh --fast", written)
    assert all(len(w) == 64 and "dotnet" not in w for w in written)
    assert written_commands("no code here", ALL) == []


def test_a_command_keep_refuses_is_left_out() -> None:
    written = written_commands(
        "run `login --password adam111` then `ls`", lambda c: "pass" not in c
    )
    assert not requested(r"^login", "login --password adam111", written)
    assert requested(r"^ls", "ls", written)


# The Python trial's gotcha (docs/trials/python-medium.md, Bug 2): "unittest without TZ=UTC".
TZ_RULE = r"^(?!.*\bTZ=UTC\b).*-m unittest\b"


def _matches(pattern: str, command: str) -> bool:
    return command_matches(pattern, command)


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("TZ=UTC PYTHONPATH=src python3 -m unittest discover -s tests", False),
        ("cd . && TZ=UTC python3 -m unittest", False),
        ("PYTHONPATH=src python3 -m unittest discover -s tests", True),
        ("python -m unittest", True),
        ("make test", False),
        # what the chain exported is the environment the program runs in (consolidation-review.md,
        # section 2, defect 2); an assignment that isn't exported is not
        ("export TZ=UTC && python3 -m unittest", False),
        ("export PYTHONPATH=src TZ=UTC\npython3 -m unittest", False),
        ("TZ=UTC; python3 -m unittest", True),
    ],
)
def test_a_pattern_about_an_assignment_sees_the_command_as_written(
    command: str, expected: bool
) -> None:
    assert _matches(TZ_RULE, command) is expected


def test_other_patterns_still_see_through_prefixes() -> None:
    assert _matches(r"^java\b", "time java -cp out Main")
    assert _matches(r"^javac\b(?!.*\s-d\s)", "LC_ALL=C javac A.java")
    assert _matches(r"^python3? -m rota\b(?!.*--db=)", "PYTHONPATH=src python3 -m rota show")
    # a back-reference names no assignment
    assert ("make", "make") in command_views(r"(?P<x>a)(?P=x)", "time make")


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("dotnet build", True),
        ("cd src && dotnet build", True),
        ('git commit -m "wip; dotnet build fixed"', False),
        ("echo 'a && dotnet build'", False),
        ("cat > x.sh <<'EOF'\ndotnet build\nEOF", False),
        ("bash <<'EOF'\ndotnet build\nEOF", True),
        ("dotnet build 2>&1 | tail -5", True),
    ],
)
def test_a_chain_splits_only_where_the_shell_does(command: str, expected: bool) -> None:
    # docs/consolidation-review.md, section 2, defect 1
    assert _matches(r"^dotnet build", command) is expected


def test_a_written_command_with_an_export_is_requested() -> None:
    written = written_commands("run `export TZ=UTC && python3 -m unittest`", ALL)
    assert requested(TZ_RULE.replace("(?!", "(?="), "export TZ=UTC && python3 -m unittest", written)


# A rule about a pipe (docs/trials/node-loop-9.md, Bug 1): "never pipe the test run".
PIPE_RULE = r"^(npm (test|t)|node --test)\b.*\|"


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("npm test 2>&1 | tail -3", True),
        # each pipeline of a chain is matched too, as written and behind its prefixes
        ("LC_ALL=C node --test test/a.test.js | tail -3", True),
        ("time npm test | tail -3", True),
        ("cd ~/x && npm test | tail -3", True),
        ("(npm test) | tail -3", True),
        ("export LC_ALL=C && node --test | grep fail", True),
        ("npm test > out.txt; grep fail out.txt", False),
        ("npm test && tail -3 log.txt", False),
        ('git commit -m "npm test | tail hides failures"', False),
        ("ls | npm test", False),
    ],
)
def test_a_pattern_about_a_pipe_sees_each_pipeline(command: str, expected: bool) -> None:
    assert _matches(PIPE_RULE, command) is expected


def test_a_written_piped_command_is_requested() -> None:
    written = written_commands("run `cd ~/x && time npm test | tail -3`", ALL)
    assert requested(PIPE_RULE, "cd ~/x && time npm test | tail -3", written)


# A skip-if-fixed gotcha (docs/trials/python-loop-10.md, Bug 2): matched inside a commit message.
PYTEST_RULE = r"^(?!.*PYTHONPATH=src).*\bpytest\b"


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("pytest -q", True),
        ("cd x && pytest -q", True),
        ("PYTHONPATH=src pytest -q", False),
        ('git commit -am "pytest config: quieter output"', False),
        ("echo 'run pytest' && ls", False),
        ('git commit -m "x" && pytest', True),
        # what a shell runs from -c or eval is commands, not an argument
        ("bash -c 'pytest -q'", True),
        ('cd x && sh -c "pytest -q"', True),
        ('eval "pytest -q"', True),
        ("bash -c 'PYTHONPATH=src pytest -q'", False),
        ('echo "$(pytest -q)"', True),
    ],
)
def test_a_command_pattern_does_not_see_quoted_arguments(command: str, expected: bool) -> None:
    assert _matches(PYTEST_RULE, command) is expected


def test_a_pattern_naming_a_quote_sees_the_quoted_text() -> None:
    rule = r"""^git commit -m ["'](?!ABC-\d+)"""
    assert _matches(rule, 'git commit -m "wip"')
    assert not _matches(rule, 'git commit -m "ABC-12 wip"')


def test_a_written_command_with_a_quoted_argument_is_requested() -> None:
    command = 'pytest -k "slow and not db"'
    written = written_commands(f"run `{command}`", ALL)
    assert requested(r"^pytest\b", command, written)


# A fix written inside quotes (docs/trials/java-loop-11.md, Bug 2): blanked, it read as missing.
CLOCK_RULE = r"^(?!.*-Dverdant\.clock=fixed).*\bjava\b.*TestRunner"


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("java -ea -cp out verdant.TestRunner", True),
        ("java -ea -Dverdant.clock=fixed -cp out verdant.TestRunner", False),
        ('java -ea "-Dverdant.clock=fixed" -cp out verdant.TestRunner', False),
        ("java -ea '-Dverdant.clock=fixed' -cp out verdant.TestRunner", False),
        ('JAVA_TOOL_OPTIONS="-Dverdant.clock=fixed" java -cp out verdant.TestRunner', False),
        # quoted text still can't add a match
        ('git commit -m "java -cp out verdant.TestRunner fails"', False),
        ('echo "-Dverdant.clock=fixed" && java -cp out verdant.TestRunner', True),
    ],
)
def test_quoted_text_can_take_a_match_away_but_never_add_one(command: str, expected: bool) -> None:
    assert _matches(CLOCK_RULE, command) is expected
