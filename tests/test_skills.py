"""The skills: well-formed, and the example in the mem skill really works."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[1] / "solution" / "skills"
BIN = SKILLS.parent / "bin"


def frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "no frontmatter"
    fields = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


@pytest.mark.parametrize("name", ["mem", "principles", "gotchas", "mem-haiku"])
def test_each_skill_is_well_formed(name: str) -> None:
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    fields = frontmatter(text)
    assert fields["name"] == name
    assert len(fields["description"]) > 40
    assert fields["allowed-tools"] == "Bash(mem:*)"


@pytest.mark.parametrize("name", ["principles", "gotchas", "mem-haiku"])
def test_the_listing_skills_are_for_people_only(name: str) -> None:
    fields = frontmatter((SKILLS / name / "SKILL.md").read_text(encoding="utf-8"))
    assert fields["disable-model-invocation"] == "true"


def test_the_mem_skill_covers_every_refusal_mem_can_give() -> None:
    text = (SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8")
    for phrase in (
        "look like secrets",
        "mention secret words",
        "--secret-reviewed",
        "similar to existing entries",
        "--different-because",
        "is full",
        "now holds N of M",
        "git config user.name is not set",
        "never as inline",
    ):
        assert phrase in text, phrase


def test_the_example_in_the_mem_skill_works(tmp_path: Path) -> None:
    text = (SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8")
    (example,) = re.findall(r"```bash\n(.*?)```", text, re.DOTALL)
    assert "{" not in example  # table headers only (Claude Code refuses inline tables)
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Piotr"], check=True)
    env = {**os.environ, "PATH": f"{BIN}{os.pathsep}{os.environ['PATH']}"}
    result = subprocess.run(
        ["bash", "-c", example],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "added to .memory/conventions.toml" in result.stdout


def test_the_mem_skill_defines_a_gotcha_by_its_lasting_cause() -> None:
    text = (SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8")
    description = frontmatter(text)["description"]
    assert "gotcha yourself" in description  # Claude finds them, not only the person
    for phrase in (
        "whose cause will\nstill be there next time",
        "only sometimes",
        "with no failing command at all",
        "One passing run proves nothing.",
        "Not a gotcha: a typo",
        "without piping their output into `tail` or `head`",
    ):
        assert phrase in text, phrase
