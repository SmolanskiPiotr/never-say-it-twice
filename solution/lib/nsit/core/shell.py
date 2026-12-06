"""Reading a shell command line well enough to match rules against it. Knows no program.

The one place that splits a command into the commands of its chain
(docs/consolidation-review.md, section 2). It works on the text as written, with no tokens:
rules are regexes over what Claude typed, so each part keeps its quotes and spacing.

- The chain splits at `&&`, `||`, `;`, `|`, `|&`, `&` and new lines, but not inside quotes,
  `$( … )` or backticks, and not at the `&` of a redirection (`2>&1`, `>&2`, `&>`).
- A here-document's body is text, not commands (`cat > x.sh <<'EOF'`), so it is left out,
  unless the command reading it is a shell (`bash <<'EOF'`): then its lines are commands too.
- A `# comment` is left out.
- `bare_command` drops what can stand in front of a command without changing which program
  runs (`time`, `env`, `VAR=x`, `(`, `sudo`, `xargs`, `command`), so a `^`-anchored rule sees
  that program; `by_name` also drops its path (`/usr/bin/git` is `git`).
- `with_exports` puts each `export NAME=value` in front of the commands after it, as the shell
  does, so a rule asking for `TZ=UTC` sees it on `export TZ=UTC && mvn test`.
- `pipelines` gives each pipeline of two or more commands as one text, so a rule about a pipe
  ("never pipe npm test") sees `time npm test | tail` behind `cd x &&`.
- `blank_quotes` empties quoted arguments (`git commit -m ""`), so a rule about a program
  doesn't see that program named in a message (docs/trials/python-loop-10.md, Bug 2).
- `inline_scripts` gives the script a shell runs from `-c '…'` (or `eval '…'`), whose text is
  commands, not an argument.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Sequence

SHELLS = frozenset({"bash", "sh", "zsh", "dash", "ksh"})
# Longest first, so `&&` is not read as two `&`.
_SEPARATORS = ("&&", "||", "|&", ";", "|", "\n")
_PIPES = frozenset({"|", "|&"})
_HEREDOC = re.compile(r"<<(-?)[ \t]*(?:'([^'\n]*)'|\"([^\"\n]*)\"|\\?([\w.-]+))")
_COMMENT_AFTER = " \t\n;&|()"


@dataclass(frozen=True)
class Part:
    """One command of a chain, as written, and the separator after it ("" at the end)."""

    text: str
    after: str = ""


@dataclass(frozen=True)
class Chain:
    parts: tuple[Part, ...]
    text: str  # the command without here-document bodies and comments, spacing as written

    @property
    def is_pipeline(self) -> bool:
        """A pipe reports its last command's exit code, so its success says nothing."""
        return any(p.after in _PIPES for p in self.parts)


@dataclass
class _Heredoc:
    delimiter: str
    strip_tabs: bool
    feeds_shell: bool


@dataclass
class _Reader:
    source: str
    i: int = 0
    buf: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)
    parts: list[Part] = field(default_factory=list)
    pending: list[_Heredoc] = field(default_factory=list)
    depth: int = 0  # inside `$( … )`

    def read(self) -> Chain:
        while self.i < len(self.source):
            self._step()
        self._flush("")
        return Chain(tuple(self.parts), "".join(self.kept).strip())

    def _step(self) -> None:
        s, i = self.source, self.i
        c = s[i]
        if c == "\\":
            self._take(2)
        elif c in "'\"`":
            self._quoted(c)
        elif s.startswith("$(", i):
            self.depth += 1
            self._take(2)
        elif self.depth:
            self.depth += {"(": 1, ")": -1}.get(c, 0)
            self._take(1)
        elif c == "#" and (i == 0 or s[i - 1] in _COMMENT_AFTER):
            end = s.find("\n", i)
            self.i = len(s) if end < 0 else end
        elif s.startswith("<<<", i):  # a here-string: its word follows on the same line
            self._take(3)
        elif s.startswith("<<", i):
            self._heredoc()
        else:
            self._separator_or_char()

    def _separator_or_char(self) -> None:
        sep = self._separator()
        if not sep:
            self._take(1)
            return
        self._flush(sep)
        self.kept.append(sep)
        self.i += len(sep)
        if sep == "\n":
            self._bodies()

    def _separator(self) -> str:
        s, i = self.source, self.i
        for sep in _SEPARATORS:
            if s.startswith(sep, i):
                return sep
        if s[i] != "&":
            return ""
        redirection = (i > 0 and s[i - 1] in "<>") or s.startswith(">", i + 1)
        return "" if redirection else "&"

    def _quoted(self, quote: str) -> None:
        s, j = self.source, self.i + 1
        while j < len(s) and s[j] != quote:
            j += 2 if s[j] == "\\" and quote != "'" else 1
        self._take(j + 1 - self.i)

    def _heredoc(self) -> None:
        found = _HEREDOC.match(self.source, self.i)
        if found is None:
            self._take(2)
            return
        delimiter = next(g for g in found.groups()[1:] if g is not None)
        words = bare_command("".join(self.buf).strip()).split()
        program = words[0].rsplit("/", 1)[-1] if words else ""
        self.pending.append(_Heredoc(delimiter, bool(found.group(1)), program in SHELLS))
        self._take(found.end() - self.i)

    def _bodies(self) -> None:
        """Skip the bodies of the here-documents started on the line just ended."""
        for doc in self.pending:
            body: list[str] = []
            while self.i < len(self.source):
                end = self.source.find("\n", self.i)
                end = len(self.source) if end < 0 else end
                line = self.source[self.i : end]
                self.i = end + 1
                if (line.lstrip("\t") if doc.strip_tabs else line) == doc.delimiter:
                    break
                body.append(line)
            if doc.feeds_shell:
                self.parts.extend(split("\n".join(body)).parts)
        self.pending = []

    def _take(self, n: int) -> None:
        text = self.source[self.i : self.i + n]
        self.buf.append(text)
        self.kept.append(text)
        self.i += n

    def _flush(self, after: str) -> None:
        text = "".join(self.buf).strip()
        self.buf = []
        if text:
            self.parts.append(Part(text, after))


def split(command: str) -> Chain:
    return _Reader(command).read()


def parts(command: str) -> list[str]:
    """The commands in a chain (`cd src && dotnet build`), each stripped, empty ones dropped."""
    return [p.text for p in split(command).parts]


def joined(chain_parts: Sequence[Part]) -> str:
    """Parts put back into one command line."""
    out = []
    for part in chain_parts:
        out.append(part.text)
        if part.after:
            out.append("\n" if part.after == "\n" else f" {part.after} ")
    return "".join(out).strip().rstrip(";&|").strip()


def is_pipeline(command: str) -> bool:
    return split(command).is_pipeline


def program(part: str) -> str:
    """The name of the program a part runs (`/x/bin/mem add` -> `mem`), "" if none."""
    words = bare_command(part).split()
    return words[0].rsplit("/", 1)[-1] if words else ""


# What can stand in front of a command without changing which program runs: a subshell or group
# opening, `VAR=value` assignments, and wrappers that run the rest (`time`, `env`, `sudo -u bob`,
# `xargs -n 1`, `command`). Each wrapper's options go with it: the ones that take a value (`-u
# bob`) with their value, others (`-E`, `--preserve-env`) alone, and a number (`nice -n 5`,
# `timeout 10s`). `command -v` and `-V` only print what a name is, so they are left as they are.
_GROUPING = re.compile(r"^[({!\s]+|[)}\s]+$")
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=(?:'[^']*'|\"[^\"]*\"|\S*)\s+")
_WRAPPERS = {  # wrapper: its short options that take a value
    "time": "fo",
    "env": "uCS",
    "nice": "n",
    "nohup": "",
    "exec": "a",
    "timeout": "sk",
    "stdbuf": "ioe",
    "ionice": "cnp",
    "command": "",
    "builtin": "",
    "sudo": "ugCDhprtUT",
    "doas": "uC",
    "xargs": "IndPaLsE",
}


def _wrapper(name: str, valued: str) -> re.Pattern[str]:
    value = rf"-[{valued}]\s+\S+|" if valued else ""
    return re.compile(rf"^{name}(?:\s+(?:{value}--?\S+|[0-9][0-9.]*[smhd]?)(?=\s))*\s+")


_WRAPPER = [_wrapper(name, valued) for name, valued in _WRAPPERS.items()]
_LOOKUP = re.compile(r"^command\s+-[a-zA-Z]*[vV]")
# A program named by its path (`/usr/bin/git`, `./node_modules/.bin/jest`), or with a `\` that
# skips an alias (`\git`): the program is the name after the last `/`.
_PROGRAM_PATH = re.compile(r"^\\?(?:[^\s/]*/)+(?=[^\s/])|^\\(?=\w)")


def bare_command(part: str) -> str:
    """One command of a chain without what can stand in front of it (`time`, `VAR=x`, `(`,
    `sudo`, `xargs`), so a `^`-anchored rule sees the program that actually runs. The program
    keeps its path (`./deploy.sh`): `by_name` drops it."""
    previous = None
    while previous != part:
        previous = part
        part = _GROUPING.sub("", part)
        part = _ASSIGNMENT.sub("", part)
        if not _LOOKUP.match(part):
            for wrapper in _WRAPPER:
                part = wrapper.sub("", part)
    return part


def by_name(part: str) -> str:
    """A command with its program named without a path or a `\\` (`/usr/bin/git push` ->
    `git push`), so a rule on `^git push` sees it; a rule on `^\\./deploy\\.sh` matches the
    command as it is."""
    return _PROGRAM_PATH.sub("", part)


_EXPORT = re.compile(r"^(?:export|declare\s+-x)\s+(.*)$", re.DOTALL)
_EXPORTED = re.compile(r"[A-Za-z_]\w*=(?:'[^']*'|\"[^\"]*\"|[^\s'\"]*)")


def with_exports(chain_parts: Sequence[Part]) -> list[str]:
    """Each part's text, with the `export NAME=value` assignments made earlier in the chain put
    in front of it, as the environment it runs in (`export TZ=UTC && mvn test` runs
    `TZ=UTC mvn test`)."""
    exported: list[str] = []
    out = []
    for part in chain_parts:
        out.append(" ".join([*exported, part.text]))
        found = _EXPORT.match(part.text)
        if found:
            exported += _EXPORTED.findall(found.group(1))
    return out


def pipelines(chain_parts: Sequence[Part]) -> list[str]:
    """Each pipeline of two or more commands (`npm test | tail -3`) as one text, as written and
    with what earlier commands of the chain exported in front of it, like `with_exports`. A
    single command is not a pipeline: `with_exports` has it already."""
    written = with_exports(chain_parts)
    out = []
    start = 0
    for i, part in enumerate(chain_parts):
        if part.after in _PIPES:
            continue
        if i > start:
            piped = zip(chain_parts[start:i], chain_parts[start + 1 : i + 1])
            out.append(written[start] + "".join(f" {p.after} {q.text}" for p, q in piped))
        start = i + 1
    return out


# A quoted value right after `NAME=` at the start of a word is an assignment's value
# (`PYTHONPATH="src"`): rules ask for it, so it is not an argument to blank.
_ASSIGNED = re.compile(r"(?:^|[\s;&|(])[A-Za-z_]\w*=$")


def blank_quotes(text: str) -> str:
    """`text` with each quoted argument emptied (`git commit -m "run pytest"` ->
    `git commit -m ""`), so a rule about a program doesn't match that program named inside an
    argument. Kept as written: an assignment's quoted value, and a double-quoted string holding
    a command substitution (`"$(npm publish)"` runs it)."""
    out: list[str] = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\":
            out.append(text[i : i + 2])
            i += 2
            continue
        if c not in "'\"":
            out.append(c)
            i += 1
            continue
        j = i + 1
        while j < len(text) and text[j] != c:
            j += 2 if text[j] == "\\" and c == '"' else 1
        quoted = text[i : j + 1]
        runs = c == '"' and ("$(" in quoted or "`" in quoted)
        assigned = _ASSIGNED.search("".join(out)) is not None
        out.append(quoted if runs or assigned else c + c)
        i = j + 1
    return "".join(out)


_INLINE = re.compile(r"^(?:\S*/)?(?:(?:ba|z|da|k)?sh\b(?:\s+-[a-z]+)*?\s+-[a-z]*c|eval)\s+")


def inline_scripts(part: str) -> list[str]:
    """The script a command runs as commands: `bash -c 'npm publish'` or `eval "npm publish"`
    gives `npm publish`. `part` is one command of a chain, without what stands in front of it."""
    found = _INLINE.match(part)
    if found is None:
        return []
    rest = part[found.end() :]
    if rest[:1] in ("'", '"'):
        end = rest.find(rest[0], 1)
        return [rest[1:end] if end > 0 else rest[1:]]
    word = rest.split(maxsplit=1)
    return word[:1]
