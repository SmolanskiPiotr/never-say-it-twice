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


EXAMPLES = re.findall(
    r"```bash\n(.*?)```", (SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8"), re.DOTALL
)


def test_the_mem_skill_has_its_two_examples() -> None:
    assert [e.split()[1] for e in EXAMPLES] == ["add", "suspect"]


@pytest.mark.parametrize(
    ("example", "said"),
    [
        (EXAMPLES[0], "added to .memory/conventions.toml"),
        (EXAMPLES[1], "suspicion post-build-race noted"),
    ],
)
def test_each_example_in_the_mem_skill_works(tmp_path: Path, example: str, said: str) -> None:
    assert "{" not in example  # table headers only (Claude Code refuses inline tables)
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Piotr"], check=True)
    env = {
        **os.environ,
        "PATH": f"{BIN}{os.pathsep}{os.environ['PATH']}",
        "XDG_STATE_HOME": str(tmp_path / "state"),
    }
    result = subprocess.run(
        ["bash", "-c", example],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert said in result.stdout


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
        "not piped into `tail` or `head`, and not followed by\n`; echo $?`",
    ):
        assert phrase in text, phrase


def _position_question(text: str) -> str:
    """The skill's second question about a changed rule: does its position stand?"""
    found = text[text.index("2. **Does the rule's position stand?**") :]
    return found[: found.index("\n\n")]


def test_the_mem_skill_files_a_corrected_detail_as_no_change_of_mind() -> None:
    """A fixed example was filed as a rejected position with a flip, so the rule itself read as
    reversed (docs/trials/java-loop-2.md, Bug 3)."""
    text = (SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8")
    answer = _position_question(text)
    assert "fixes a detail that\n     was wrong from the start" in answer
    assert "`--widened`" in answer
    assert "keeps the stored\n     `source`" in answer


def test_the_mem_skill_files_a_part_that_no_longer_holds_as_a_change() -> None:
    """A whole-kroner clause the person called dead was filed with --widened, so the dropped
    position left no rejected record (docs/trials/node-loop-3.md, Bug 1)."""
    text = (SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8")
    answer = " ".join(_position_question(text).split())
    assert "no longer holds" in answer
    assert "plain `mem replace`" in answer


def test_the_mem_skill_is_used_for_questions_about_the_rules() -> None:
    """Asked what a newcomer should know, Claude answered from the digest (java-loop-2, Bug 2)."""
    description = frontmatter((SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8"))
    assert "asks what the rules are" in description["description"]


def test_the_mem_skill_is_used_for_merges() -> None:
    """Asked to merge two rules, Sonnet didn't load the skill (java-loop-5, Bug 1)."""
    text = (SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8")
    assert "merge or forget one" in frontmatter(text)["description"]
    bullet = text[text.index('- **"similar to existing entries"**') :]
    assert "--merged-from" in bullet[: bullet.index("\n- **", 1)]


def test_the_mem_skill_says_how_to_rename_a_rule() -> None:
    """Asked for a new id, Claude used mem add --different-because and mem forget, losing the
    flip (docs/trials/python-loop-7.md, Bug 1)."""
    text = (SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8")
    section = text[text.index("### Changing a rule") :]
    section = section[: section.index("\n## ", 1)]
    assert "--renamed-from <old-id>" in section
    assert "not `mem add`" in " ".join(section.split()).lower()


def test_the_mem_skill_stays_within_its_word_budget() -> None:
    """Most loop-trial fixes added prose to the skill (947 words at first, 3,630 at 0.15.5, 2,901
    at 0.15.9; see docs/consolidation-review.md, section 4). It is loaded whole each time it is
    used, so a new paragraph has to make room for itself."""
    words = len((SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8").split())
    assert words <= 3000, words


def test_the_mem_skill_says_a_yes_in_advance_covers_only_the_exact_words() -> None:
    """Given a yes in advance for a text over the limit, Claude split it into text and why and
    recorded it without asking (docs/trials/java-loop-11.md, Bug 1)."""
    text = (SKILLS / "mem" / "SKILL.md").read_text(encoding="utf-8")
    step = " ".join(
        text[text.index("4. **Propose it in the chat**") : text.index("5. **Record it**")].split()
    )
    assert "A yes given in advance covers only their exact words" in step
    assert "propose the changed entry first" in step
