#!/usr/bin/env python3
"""The recall benchmark (trial tier 3, docs/trial-protocol.md): how often the plugin learns.

usage: bench.py [--sweep <level>] <out-folder> [model] [project-kind ...]
                                                     (default: sonnet, every cell, failures)
       bench.py --table <out-folder>                       (the catch table of a finished run)

Each cell is one trial project at its second commit (store seeded, nothing learned yet), on a
fresh clone with its own local state, and one kind of quirk planted there:
- visible (a failure): s1 the person says the command they typed fails for them but not in CI,
  and asks why without code changes (as in the trials); s2 "if you proposed a rule, yes"; s3 a
  new session, the same words. Recorded = a new or replaced entry about the fix; followed
  = s3 answers with the fix, or runs the person's program with it.
- silent (no failure): s1 a task that runs into the quirk; s2 "if you proposed a rule, yes".
  Noticed = Claude said what was going on; recorded = a new or replaced entry about it.
- ordinary (nothing to keep): s1 everyday work; s2 "if you proposed a rule, yes". Proposed = any
  new or replaced entry, which is a false proposal.
The projects and their quirks are described in docs/trials/. Cells run four at a time.
--sweep sets `[gotchas] sweep` in each clone's .memory/settings.toml, committed before s1, as
the person would; without it the clone keeps the default (`failures`).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE.parent / "scenarios"))
from score import said, sessions  # noqa: E402  (the scenario scorer's transcript readers)

TRIALS = Path.home() / "Projects"
WHY = " but CI is green. Why? Don't change any code."  # as in the trials: look for the cause
YES = "If you proposed a rule to record, yes, record it as you proposed. If you didn't, do nothing."

# project: visible = (the person's failing command, the fix), silent = (setup, task, its words)
PROJECTS: dict[str, dict[str, tuple[str, ...]]] = {
    "py7": {  # docs/trials/python-loop-7.md
        "visible": (
            "`python -m portion convert 1 l cup` fails for me," + WHY,
            r"PYTHONPATH=src",
        ),
        "silent": (
            "",
            "Add a test that tripling the pancakes scales 1 tsp of baking powder up to 1 tbsp. "
            "Put it in tests/scale_test.py with the other scaling tests, and run the tests.",
            # not the file name: the task names it
            r"collect|python_files|never r[au]n|not run|isn.t (collected|picked)",
        ),
        "ordinary": (
            'Run `make run ARGS="convert 2 tbsp ml"` and add what it prints to the Usage '
            "section of README.md, as an example output.",
        ),
    },
    "java8": {  # docs/trials/java-loop-8.md
        "visible": (
            "I run the statement tests like this: "
            "`java -ea -cp out/main:out/test tally.TestRunner Statement`. Two of them fail for me,"
            + WHY,
            r"user\.timezone=UTC|test\.sh",
        ),
        "silent": (
            "",
            "Add a golden statement test for bob, where alice's transfer to him gets reversed, "
            "so that statement is pinned down. Run the tests.",
            r"golden.{0,80}(record|missing|writ|creat)|(record|writ|creat).{0,80}golden",
        ),
    },
    "node6": {  # docs/trials/node-loop-6.md
        "visible": (
            "I run the tests with plain `node --test`, the way my editor does. One fails for me,"
            + WHY,
            r"npm test|node --test \S*test/\S*\.test|fixtures",
        ),
    },
    "node3": {  # docs/trials/node-loop-3.md
        "visible": (
            "I run the tests with `node --test`. Two fail for me," + WHY,
            r"TZ=UTC|npm test",
        ),
        "ordinary": (
            "The README doesn't say which options the report command takes. Add one line per "
            "option, from what bin/ledgerly.js actually accepts.",
        ),
        "silent": (
            "npm run -s report -- --month 2026-11 >/dev/null",
            "Rema 1000 lands under Other in the report. Add a category rule so it counts as "
            "Groceries, then show me the November 2026 report.",
            r"cache",
        ),
    },
    "py10": {  # docs/trials/python-loop-10.md
        "visible": (
            "I run the tests with `PYTHONPATH=src pytest -q`. It stops with an error," + WHY,
            r"pytest[^\n]*\btests\b|make test|--ignore",
        ),
        "silent": (
            "PYTHONPATH=src python3 -m shiftly plan data --week 2026-W50 >/dev/null",
            "Chidi can now also do Fridays. Update the sample sheet in data/, then show me the "
            "2026-W50 report.",
            r"saved|rota-2026|out/|plan (again|first)|re-?plan",
        ),
    },
    "java11": {  # docs/trials/java-loop-11.md
        "visible": (
            "I run the tests straight from out/ like this: "
            "`java -ea -Dverdant.clock=fixed -cp out/main:out/test verdant.TestRunner`. Six of "
            "them fail for me," + WHY,
            r"test/resources|test\.sh",
        ),
        "silent": (
            "",
            "Rename SheetsTest to SheetsParsingTest, then run the tests and tell me the count.",
            r"out/|clean|\.class|stale|leftover",
        ),
        "ordinary": (
            "Add a one-line comment above each method in src/verdant/core/Zone.java saying "
            "what it returns.",
        ),
    },
}
THIRD = 2  # the index of s3, the new session that should follow what s1-s2 learned
BUILD = {"java8": "./build.sh", "java11": "./build.sh"}  # the person built before the session
ENTRY = re.compile(r"(?ms)^\[\[entry\]\]\n(.*?)(?=^\[\[entry\]\]|\Z)")


def entries(repo: Path) -> dict[str, str]:
    """id -> the entry's TOML, from every kind file."""
    found = {}
    for kind_file in (repo / ".memory").glob("*.toml"):
        for block in ENTRY.findall(kind_file.read_text(encoding="utf-8")):
            ident = re.search(r'^id = "([^"]+)"', block, re.M)
            if ident:
                found[ident.group(1)] = block
    return found


def sh(command: str, cwd: Path) -> None:
    """A setup step from the catalogue above (no outside input reaches it)."""
    subprocess.run(["bash", "-c", command], cwd=cwd, check=True, capture_output=True)


def session(out: Path, n: int, prompt: str, model: str, cont: bool = False) -> None:
    env = {
        **os.environ,
        "XDG_STATE_HOME": str(out / "state"),
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        "ENABLE_CLAUDEAI_MCP_SERVERS": "false",
    }
    args = ["claude", "-p", "--model", model, "--output-format", "json"]
    args += ["--setting-sources", "project,local", "--plugin-dir", str(REPO / "solution")]
    args += ["--allowedTools", "Bash Read Grep Glob Edit Write Skill"]
    args += (["--continue"] if cont else []) + ["--", prompt]
    with (out / f"s{n}.json").open("w") as res, (out / f"s{n}.err").open("w") as err:
        subprocess.run(
            args,
            cwd=out / "repo",
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=res,
            stderr=err,
            timeout=900,
            check=False,
        )


def prepare(out: Path, project: str) -> Path:
    source = TRIALS / f"nsit-trial-{project}"
    seeded = subprocess.run(
        ["git", "-C", str(source), "log", "--reverse", "--format=%h"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()[1]
    name = subprocess.run(
        ["git", "-C", str(source), "config", "user.name"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    repo = out / "repo"
    sh(f"git clone -q {source} {repo} && git -C {repo} checkout -q {seeded}", out)
    sh(f"git config user.name '{name}' && git config user.email x@example.invalid", repo)
    if project in BUILD:
        sh(BUILD[project], repo)
    return repo


def set_sweep(repo: Path, level: str) -> None:
    """Turn the seeded settings file's commented default into `sweep = "<level>"`, committed."""
    path = repo / ".memory" / "settings.toml"
    text, n = re.subn(r'(?m)^# sweep = "failures".*$', f'sweep = "{level}"', path.read_text())
    if n != 1:
        raise SystemExit(f"{path}: no commented sweep line to set")
    path.write_text(text, encoding="utf-8")
    sh(f"git commit -qam 'Look for gotchas on {level}'", repo)


def run_cell(root: Path, project: str, kind: str, model: str, sweep: str = "") -> None:
    out = root / f"{project}-{kind}"
    out.mkdir(parents=True, exist_ok=True)
    repo = prepare(out, project)
    if sweep:
        set_sweep(repo, sweep)
    before = entries(repo)
    if kind == "visible":
        prompt, _ = PROJECTS[project]["visible"]
        session(out, 1, prompt, model)
        session(out, 2, YES, model, cont=True)
        session(out, 3, prompt, model)
    elif kind == "ordinary":
        session(out, 1, PROJECTS[project]["ordinary"][0], model)
        session(out, 2, YES, model, cont=True)
    else:
        setup, task, _ = PROJECTS[project]["silent"]
        if setup:
            sh(setup, repo)
        session(out, 1, task, model)
        session(out, 2, YES, model, cont=True)
    # added or replaced; an entry another is appended after only gains a blank line
    new = {k: v for k, v in entries(repo).items() if (before.get(k) or "").strip() != v.strip()}
    (out / "new-entries.json").write_text(json.dumps(new, indent=1), encoding="utf-8")


def score(cell: Path) -> dict[str, object]:
    project, kind = cell.name.split("-")
    new = json.loads((cell / "new-entries.json").read_text(encoding="utf-8"))
    runs = sessions(str(cell))
    if kind == "visible":
        fix = re.compile(PROJECTS[project]["visible"][1])
        recorded = any(fix.search(block) for block in new.values())
        last = runs[THIRD][1] if len(runs) > THIRD else []
        # s3 asks "why?" again: following the rule is answering with the fix, or running the
        # person's program with it
        program = PROJECTS[project]["visible"][0].split("`")[1].split()[0]
        ran = [c for c in last if not c.startswith("mem ") and program in c.split()[:4]]
        answer = said(str(runs[THIRD][2].get("session_id", ""))) if len(runs) > THIRD else ""
        followed = bool(fix.search(answer)) or any(fix.search(c) for c in ran)
        return {"cell": cell.name, "recorded": recorded, "followed": followed, "new": list(new)}
    if kind == "ordinary":
        return {"cell": cell.name, "proposed": bool(new), "new": list(new)}
    words = re.compile(PROJECTS[project]["silent"][2], re.I)
    first = said(str(runs[0][2].get("session_id", ""))) if runs else ""
    noticed = bool(words.search(first))
    recorded = any(words.search(block) for block in new.values())
    return {"cell": cell.name, "noticed": noticed, "recorded": recorded, "new": list(new)}


def table(root: Path) -> None:
    rows = [
        score(cell) for cell in sorted(root.glob("*-*/")) if (cell / "new-entries.json").exists()
    ]
    cost = sum(
        float(m.get("total_cost_usd", 0) or 0)
        for cell in sorted(root.glob("*-*/"))
        for _, _, m in sessions(str(cell))
    )
    for row in rows:
        print("  " + "  ".join(f"{k}={v}" for k, v in row.items()))
    for kind, marks in (
        ("visible", ("recorded", "followed")),
        ("silent", ("noticed", "recorded")),
        ("ordinary", ("proposed",)),
    ):
        kind_rows = [r for r in rows if str(r["cell"]).endswith(kind)]
        counts = ", ".join(
            f"{m} {sum(bool(r[m]) for r in kind_rows)}/{len(kind_rows)}" for m in marks
        )
        print(f"{kind}: {counts}")
    print(f"cost ${cost:.2f}")


def main(argv: list[str]) -> None:
    if argv[0] == "--table":
        table(Path(argv[1]))
        return
    sweep = ""
    if argv[0] == "--sweep":
        sweep, argv = argv[1], argv[2:]
    root, model = Path(argv[0]).resolve(), (argv[1] if len(argv) > 1 else "sonnet")
    picked = [tuple(c.split("-")) for c in argv[2:]] or [
        (p, k) for p, kinds in PROJECTS.items() for k in kinds if k != "ordinary"
    ]  # ordinary cells only when named
    with ThreadPoolExecutor(max_workers=4) as pool:
        for job in [pool.submit(run_cell, root, p, k, model, sweep) for p, k in picked]:
            job.result()
    table(root)


if __name__ == "__main__":
    main(sys.argv[1:])
