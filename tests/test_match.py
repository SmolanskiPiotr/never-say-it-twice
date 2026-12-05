from __future__ import annotations

from pathlib import Path

import pytest

from nsit.core.match import bare_command, content_matches, glob_matches, relative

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


@pytest.mark.parametrize(
    ("part", "bare"),
    [
        ("javac -d out A.java", "javac -d out A.java"),
        ("time javac A.java", "javac A.java"),
        ("time -p javac A.java", "javac A.java"),
        ("LC_ALL=C javac A.java", "javac A.java"),
        ("A=1 B='x y' env -i nice -n 5 javac A.java", "javac A.java"),
        ("timeout 900 javac A.java", "javac A.java"),
        ("timeout 5m javac A.java", "javac A.java"),
        ("(javac A.java)", "javac A.java"),
        ("{ javac A.java", "javac A.java"),  # the chain split already took `; }` away
        ("! javac A.java", "javac A.java"),
        ("timed javac", "timed javac"),
        ("echo time javac", "echo time javac"),
        ("env", "env"),
    ],
)
def test_bare_command_drops_what_stands_in_front(part: str, bare: str) -> None:
    assert bare_command(part) == bare
