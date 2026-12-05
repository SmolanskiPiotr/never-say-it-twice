"""The only place that runs git. Each call has a timeout; a failure gives None, not an exception.

Missing git, a folder that isn't a repo, a slow disk: all of these mean "git facts unavailable",
and the caller carries on without them (docs/architecture.md, failure table).
"""

from __future__ import annotations

import hashlib
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from nsit.io.store import MEMORY_DIR


def _call(args: Sequence[str], cwd: Path, timeout_s: float) -> tuple[int, str] | None:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.returncode, result.stdout.rstrip("\n")


def run(args: Sequence[str], cwd: Path, timeout_s: float) -> str | None:
    """`git <args>` in `cwd`: its stdout without the trailing newline, or None if it failed."""
    done = _call(args, cwd, timeout_s)
    return done[1] if done is not None and done[0] == 0 else None


def yes_no(args: Sequence[str], cwd: Path, timeout_s: float) -> bool | None:
    """For git's yes/no commands: True on exit 0, False on exit 1, None on anything else."""
    done = _call(args, cwd, timeout_s)
    return {0: True, 1: False}.get(done[0]) if done is not None else None


def user_name(cwd: Path, timeout_s: float) -> str | None:
    """`git config user.name`, used for said_by and recorded_by. Never the email address."""
    name = run(["config", "user.name"], cwd, timeout_s)
    return name.strip() if name and name.strip() else None


def toplevel(cwd: Path, timeout_s: float) -> Path | None:
    """The root of the working tree that holds `cwd`."""
    out = run(["rev-parse", "--show-toplevel"], cwd, timeout_s)
    return Path(out) if out else None


def common_dir(cwd: Path, timeout_s: float) -> Path | None:
    """The repo's shared .git folder: the same for every worktree of one repo."""
    out = run(["rev-parse", "--git-common-dir"], cwd, timeout_s)
    if not out:
        return None
    path = Path(out)
    return (path if path.is_absolute() else cwd / path).resolve()


def main_line(cwd: Path, timeout_s: float) -> str | None:
    """The branch work is merged into: origin's default branch, else `main`, else `master`."""
    remote = run(["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"], cwd, timeout_s)
    if remote:
        return remote
    for name in ("main", "master"):
        if yes_no(["rev-parse", "--verify", "--quiet", f"refs/heads/{name}"], cwd, timeout_s):
            return name
    return None


def branch_ref(cwd: Path, branch: str, timeout_s: float) -> str | None:
    """The full ref of a local branch, else of origin's branch with that name."""
    for ref in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"):
        if yes_no(["rev-parse", "--verify", "--quiet", ref], cwd, timeout_s):
            return ref
    return None


def is_ancestor(cwd: Path, ref: str, of: str, timeout_s: float) -> bool | None:
    return yes_no(["merge-base", "--is-ancestor", ref, of], cwd, timeout_s)


def merge_subjects(cwd: Path, of: str, limit: int, timeout_s: float) -> list[str] | None:
    """The subjects of the latest `limit` merge commits on `of`."""
    out = run(["log", of, "--merges", "--format=%s", "-n", str(limit)], cwd, timeout_s)
    return out.splitlines() if out is not None else None


def tracked_texts_found(
    cwd: Path, texts: Iterable[str], exclude: str, timeout_s: float
) -> dict[str, bool]:
    """For each text, whether a tracked file (as it is on disk) outside `exclude` holds it.

    One `git grep` finds most of them. With several patterns, -o prints one of two overlapping
    matches, so each text it didn't report is confirmed on its own: "gone" must be certain,
    since it makes a rule expire. A text git couldn't answer for is left out (unknown).
    """
    wanted = sorted(set(texts))
    if not wanted:
        return {}
    pathspec = ["--", ".", f":(exclude){exclude}"]
    patterns = [arg for text in wanted for arg in ("-e", text)]
    done = _call(
        ["grep", "-F", "-o", "-h", "-I", "--no-color", *patterns, *pathspec], cwd, timeout_s
    )
    reported = set(done[1].splitlines()) if done is not None and done[0] == 0 else set()
    answers: dict[str, bool] = {}
    for text in wanted:
        if text in reported:
            answers[text] = True
            continue
        alone = yes_no(["grep", "-F", "-q", "-I", "-e", text, *pathspec], cwd, timeout_s)
        if alone is not None:
            answers[text] = alone
    return answers


def committed(cwd: Path, paths: Sequence[str], timeout_s: float) -> set[str] | None:
    """Which of `paths` (repo-relative) are in HEAD; None if git can't say (no commit yet
    gives an empty set)."""
    if not paths:
        return set()
    if yes_no(["rev-parse", "--verify", "-q", "HEAD"], cwd, timeout_s) is False:
        return set()
    out = run(["ls-tree", "-r", "--name-only", "-z", "HEAD", "--", *paths], cwd, timeout_s)
    return {f for f in out.split("\0") if f} if out is not None else None


def tracked_files(cwd: Path, timeout_s: float) -> list[str] | None:
    """Every tracked file, repo-relative, in POSIX form."""
    out = run(["ls-files", "-z"], cwd, timeout_s)
    return [f for f in out.split("\0") if f] if out is not None else None


def first_parent_line(cwd: Path, of: str, limit: int, timeout_s: float) -> set[str] | None:
    """The commit ids on `of`'s own line (first parents only), the latest `limit` of them."""
    out = run(["rev-list", "--first-parent", "-n", str(limit), of], cwd, timeout_s)
    return set(out.split()) if out is not None else None


def commit_id(cwd: Path, ref: str, timeout_s: float) -> str | None:
    return run(["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], cwd, timeout_s)


MERGE_AND_TWO_PARENTS = 3  # fields in a `%H %P` line of a two-parent merge


@dataclass(frozen=True)
class Merge:
    commit: str
    subject: str
    base: str  # where the two sides split
    sides: tuple[str, str]  # the first and second parent


def merges_changing_both_sides(
    cwd: Path, folder: str, limit: int, timeout_s: float
) -> dict[str, Merge] | None:
    """For each file under `folder` that both sides of a recent two-parent merge changed, the
    latest such merge. `merge=union` resolves those without a conflict, and can mix both sides'
    lines into one entry. Looks at the latest `limit` merges reachable from HEAD."""
    out = run(["log", "--merges", "-n", str(limit), "--format=%H %P%x09%s"], cwd, timeout_s)
    if out is None:
        return None
    found: dict[str, Merge] = {}
    for line in out.splitlines():
        ids, _, subject = line.partition("\t")
        commits = ids.split()
        if len(commits) != MERGE_AND_TWO_PARENTS:
            continue  # an octopus merge: not something union files come out of
        commit, first, second = commits
        base = run(["merge-base", first, second], cwd, timeout_s)
        if base is None:
            continue
        one = _changed(cwd, base, first, folder, timeout_s)
        two = _changed(cwd, base, second, folder, timeout_s)
        for path in sorted(one & two):
            found.setdefault(path, Merge(commit, subject, base, (first, second)))
    return found


def unchanged_since(cwd: Path, commit: str, path: str, timeout_s: float) -> bool | None:
    """Whether the file on disk is still exactly as `commit` left it."""
    return yes_no(["diff", "--quiet", commit, "--", path], cwd, timeout_s)


def _changed(cwd: Path, a: str, b: str, folder: str, timeout_s: float) -> set[str]:
    out = run(["diff", "--name-only", a, b, "--", folder], cwd, timeout_s)
    return set(out.splitlines()) if out else set()


def line_history(
    cwd: Path, path: str, lines: tuple[int, int], limit: int, timeout_s: float
) -> str | None:
    """`git log -L` over the first..last `lines` of `path` as HEAD has them: each commit that
    changed them, newest first, with the change. git follows the lines back through every edit."""
    first, last = lines
    return run(
        [
            "log",
            "-n",
            str(limit),
            f"-L{first},{last}:{path}",
            "--format=%h %ad %an%n    %s",
            "--date=short",
            "--no-color",
        ],
        cwd,
        timeout_s,
    )


def file_at(cwd: Path, commit: str, path: str, timeout_s: float) -> str | None:
    """The file's text as `commit` has it; None if it isn't there or git failed."""
    done = _call(["show", f"{commit}:{path}"], cwd, timeout_s)
    return done[1] + "\n" if done is not None and done[0] == 0 else None


def _raw(args: Sequence[str], cwd: Path, timeout_s: float) -> bytes | None:
    """`git <args>` as bytes, or None if it failed (for content that must hash exactly)."""
    try:
        done = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, timeout=timeout_s, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def code_fingerprint(cwd: Path, timeout_s: float, untracked_max: int) -> str | None:
    """A hash of the code as it is now: HEAD, the uncommitted diff, the untracked files git
    doesn't ignore (names and contents), and the names of the ignored ones, each folder as one
    name (`node_modules/`, `site.env`), outside .memory/. Two runs with the same fingerprint ran
    on the same code. The ignored names are there because a missing setup step usually writes
    ignored files (a generated module, an env file, installed packages): doing it is a change.
    Their contents are left out, since every build rewrites its own output.
    None if git can't say, or if there are more than `untracked_max` untracked files: hashing
    only some of them could call changed code unchanged."""
    head = _raw(["rev-parse", "HEAD"], cwd, timeout_s)
    diff = _raw(["diff", "HEAD", "--binary"], cwd, timeout_s)
    listed = _raw(["ls-files", "-o", "--exclude-standard", "-z"], cwd, timeout_s)
    ignored = _raw(
        ["ls-files", "-o", "-i", "--exclude-standard", "--directory", "-z"], cwd, timeout_s
    )
    if head is None or diff is None or listed is None or ignored is None:
        return None
    names = sorted(n for n in listed.split(b"\0") if n)
    if len(names) > untracked_max:
        return None
    digest = hashlib.sha256(head + b"\0" + diff)
    for name in names:
        digest.update(b"\0" + name + b"\0")
        try:
            digest.update((cwd / name.decode("utf-8", "surrogateescape")).read_bytes())
        except OSError:
            continue
    memory = f"{MEMORY_DIR}/".encode()
    present = sorted(n for n in ignored.split(b"\0") if n and not n.startswith(memory))
    digest.update(b"\0ignored\0" + b"\0".join(present))
    return digest.hexdigest()
