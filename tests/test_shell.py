"""core/shell.py: splitting a command line into the commands of its chain."""

from __future__ import annotations

import pytest

from nsit.core import shell
from nsit.core.shell import bare_command


@pytest.mark.parametrize(
    ("command", "parts"),
    [
        ("dotnet build", ["dotnet build"]),
        ("cd src && dotnet build || echo no", ["cd src", "dotnet build", "echo no"]),
        ("a; b | c & d\ne", ["a", "b", "c", "d", "e"]),
        ("a |& b", ["a", "b"]),
        ("  ", []),
        # quotes, substitutions and redirections don't split
        ('git commit -m "wip; dotnet build fixed"', ['git commit -m "wip; dotnet build fixed"']),
        ("echo 'a && b' && c", ["echo 'a && b'", "c"]),
        ('echo "say \\"x; y\\"" ; z', ['echo "say \\"x; y\\""', "z"]),
        ("echo $(date; ls) && x", ["echo $(date; ls)", "x"]),
        ("echo $((1 + 2)); x", ["echo $((1 + 2))", "x"]),
        ("echo `a; b`; c", ["echo `a; b`", "c"]),
        ("dotnet build 2>&1 | tail -5", ["dotnet build 2>&1", "tail -5"]),
        ("make >&2; x", ["make >&2", "x"]),
        ("make &> log & wait", ["make &> log", "wait"]),
        ("a \\; b", ["a \\; b"]),
        # comments
        ("x # a; b", ["x"]),
        ("echo a#b; c", ["echo a#b", "c"]),
        # here-strings are on one line
        ('a <<< "x;y"\nb', ['a <<< "x;y"', "b"]),
    ],
)
def test_parts(command: str, parts: list[str]) -> None:
    assert shell.parts(command) == parts


def test_a_heredoc_body_is_text_not_commands() -> None:
    command = "cat > x.sh <<'EOF'\ndotnet build\nrm -rf out\nEOF\nls"
    chain = shell.split(command)
    assert [p.text for p in chain.parts] == ["cat > x.sh <<'EOF'", "ls"]
    assert "dotnet" not in chain.text


@pytest.mark.parametrize(
    "command",
    [
        "mem add --kind gotcha <<EOF\nid = 'x; dotnet build'\nEOF",
        'mem add <<"END"\ndotnet build\nEND',
        "mem add <<-EOF\n\tdotnet build\n\tEOF",
    ],
)
def test_heredoc_delimiters(command: str) -> None:
    assert len(shell.parts(command)) == 1


def test_a_heredoc_a_shell_reads_is_commands() -> None:
    assert shell.parts("bash <<'EOF'\ncd src && dotnet build\nEOF\nls") == [
        "bash <<'EOF'",
        "cd src",
        "dotnet build",
        "ls",
    ]


def test_an_unclosed_heredoc_or_quote_takes_the_rest() -> None:
    assert shell.parts("cat <<EOF\nnever closed; x") == ["cat <<EOF"]
    assert shell.parts("echo 'never closed; x") == ["echo 'never closed; x"]


@pytest.mark.parametrize(
    ("command", "pipeline"),
    [
        ("dotnet test | tail", True),
        ("dotnet test |& tail", True),
        ("dotnet test || echo failed", False),
        ('grep "a|b" file', False),
        ("cat <<EOF\na | b\nEOF", False),
    ],
)
def test_is_pipeline(command: str, pipeline: bool) -> None:
    assert shell.is_pipeline(command) is pipeline


@pytest.mark.parametrize(
    ("command", "texts"),
    [
        ("export TZ=UTC && mvn test", ["export TZ=UTC", "TZ=UTC mvn test"]),
        (
            "export A=1 B='x y'; declare -x C=2\nmake",
            ["export A=1 B='x y'", "A=1 B='x y' declare -x C=2", "A=1 B='x y' C=2 make"],
        ),
        ("TZ=UTC; mvn test", ["TZ=UTC", "mvn test"]),  # not exported: the program doesn't see it
    ],
)
def test_with_exports(command: str, texts: list[str]) -> None:
    assert shell.with_exports(shell.split(command).parts) == texts


@pytest.mark.parametrize(
    ("part", "name"),
    [("mem add --kind x", "mem"), ("/opt/p/bin/mem list", "mem"), ("time make", "make"), ("", "")],
)
def test_program(part: str, name: str) -> None:
    assert shell.program(part) == name


def test_joined() -> None:
    chain = shell.split("a&&b ;c|d")
    assert shell.joined(chain.parts) == "a && b ; c | d"
    assert shell.joined(chain.parts[1:3]) == "b ; c"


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


def test_pipelines_are_whole_pipes_with_their_exports() -> None:
    chain = shell.split("export A=1 && cd x && time npm test 2>&1 | tail -3; ls | wc -l && pwd")
    assert shell.pipelines(chain.parts) == ["A=1 time npm test 2>&1 | tail -3", "A=1 ls | wc -l"]
    assert shell.pipelines(shell.split("npm test && ls").parts) == []
    assert shell.pipelines(shell.split('echo "a | b"').parts) == []


@pytest.mark.parametrize(
    ("text", "blanked"),
    [
        ('git commit -am "pytest config: quieter output"', 'git commit -am ""'),
        ("echo 'npm publish' && ls", "echo '' && ls"),
        ('grep "a \\"b\\" c" f', 'grep "" f'),
        ("a \\'b c", "a \\'b c"),  # an escaped quote opens nothing
        # kept as written: an assignment's value, and a string that runs a command
        ('PYTHONPATH="src" pytest', 'PYTHONPATH="src" pytest'),
        ("cd x && TZ='UTC' mvn test", "cd x && TZ='UTC' mvn test"),
        ('git commit --message="x"', 'git commit --message=""'),
        ('echo "$(npm publish)"', 'echo "$(npm publish)"'),
        ('echo "`npm publish`"', 'echo "`npm publish`"'),
        ("unclosed 'npm publish", "unclosed ''"),
    ],
)
def test_blank_quotes_empties_quoted_arguments(text: str, blanked: str) -> None:
    assert shell.blank_quotes(text) == blanked


@pytest.mark.parametrize(
    ("part", "scripts"),
    [
        ("bash -c 'npm publish'", ["npm publish"]),
        ('sh -c "cd x && npm publish"', ["cd x && npm publish"]),
        ("/bin/bash -lc 'npm publish'", ["npm publish"]),
        ("bash -e -c 'make'", ["make"]),
        ('eval "npm publish"', ["npm publish"]),
        ("eval make", ["make"]),
        ("bash script.sh", []),
        ("bashful -c 'x'", []),
        ("echo bash -c 'x'", []),
    ],
)
def test_inline_scripts_are_what_a_shell_runs_from_c(part: str, scripts: list[str]) -> None:
    assert shell.inline_scripts(part) == scripts


@pytest.mark.parametrize(
    ("part", "bare"),
    [
        ("sudo git push", "git push"),
        ("sudo -u bob git push", "git push"),
        ("sudo -E git push", "git push"),
        ("sudo --preserve-env git push", "git push"),
        ("doas -u bob make", "make"),
        ("xargs git push", "git push"),
        ("xargs -n 1 -I % git push origin %", "git push origin %"),
        ("command git push", "git push"),
        ("builtin command git push", "git push"),
        ("time -p make", "make"),
        ("env -u X make", "make"),
        ("exec -a name make", "make"),
        # left as they are
        ("command -v git", "command -v git"),
        ("command -V git", "command -V git"),
        ("./deploy.sh prod", "./deploy.sh prod"),
        ("git -C a/b push", "git -C a/b push"),
    ],
)
def test_bare_command_drops_wrappers_with_their_options(part: str, bare: str) -> None:
    assert bare_command(part) == bare


@pytest.mark.parametrize(
    ("part", "named"),
    [
        ("/usr/bin/git push", "git push"),
        ("./node_modules/.bin/jest x", "jest x"),
        ("../tools/lint a/b.py", "lint a/b.py"),
        ("\\git push", "git push"),
        ("git push", "git push"),
        ("cat a/b/c", "cat a/b/c"),
    ],
)
def test_by_name_drops_the_path_of_the_program_only(part: str, named: str) -> None:
    assert shell.by_name(part) == named
