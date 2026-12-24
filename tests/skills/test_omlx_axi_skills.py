import re
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
NAMES = ("omlx-axi-navigator", "omlx-axi-value-screen")
IDENTIFIER = re.compile(r"\b(?:WP\d+|wp1|Task \d+|Step \d+|python3)\b")
LINK = re.compile(r"\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*$", re.MULTILINE)


def split(name):
    text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    _, front, body = text.split("---\n", 2)
    return dict(line.split(": ", 1) for line in front.splitlines()), body


def numbers(body):
    """Lines with a number of their own, in prose or code."""
    found = []
    for line in body.splitlines():
        rest = IDENTIFIER.sub("", LINK.sub("]", re.sub(r"^\s*\d+\. ", "", line)))
        if re.search(r"\d", rest):
            found.append(line)
    return found


def anchors(path):
    headings = HEADING.findall(path.read_text(encoding="utf-8"))
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in headings}


@pytest.mark.parametrize(
    "line",
    ["Require 25% of arrivals.", "Use `N=8192`.", "floor = 0.20", "Wait 14 days."],
)
def test_a_copied_number_is_found_in_prose_and_code(line):
    assert numbers(f"Text.\n```\n{line}\n```\n") == [line]


def test_names_that_contain_digits_are_not_numbers():
    body = (
        "1. Run `python3 stage.py`, then WP1 Task 11 Step 8 in [the plan](a-2026.md).\n"
    )
    assert numbers(body) == []


@pytest.mark.parametrize("name", NAMES)
def test_skill_can_be_found_and_stays_short(name):
    fields, body = split(name)
    assert fields["name"] == name
    assert fields["description"].startswith("Use when ")
    assert len(fields["description"]) < 500
    assert len(body.split()) < 500


@pytest.mark.parametrize("name", NAMES)
def test_skill_links_to_numbers_instead_of_copying_them(name):
    assert numbers(split(name)[1]) == []


@pytest.mark.parametrize("name", NAMES)
def test_skill_links_resolve(name):
    broken = []
    for target in LINK.findall(split(name)[1]):
        file, _, anchor = target.partition("#")
        path = SKILLS / name / file
        if not path.is_file() or (anchor and anchor not in anchors(path)):
            broken.append(target)
    assert broken == []
