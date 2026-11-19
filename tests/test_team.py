# Authors: Shivam Raj (CPE 551 group project)
# Date: November 18, 2026
# Description: Tests of the parts of tools/team.py that don't need GitHub: reading a ticket's sections and
#              deciding who a directive is for.
"""The parts of tools/team.py that don't need GitHub: reading tickets and deciding who a directive is for."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import team  # noqa: E402

TICKET = """## Goal
Scenes become objects.

## Agent builds
Wire Scene into storyboard().

## You write by hand
<!-- One small Python class -->
A `Scene` class with `__init__`, `to_dict()` and `words()`.

## Folders
backend/explainer/pipeline.py
"""


def test_section_reads_one_heading_without_comments():
    assert team.section(TICKET, "You write by hand") == "A `Scene` class with `__init__`, `to_dict()` and `words()`."
    assert team.section(TICKET, "Folders") == "backend/explainer/pipeline.py"
    assert team.section("## You write by hand\nNone\n", "You write by hand") == ""
    assert team.section("no headings", "Goal") == ""


def test_slug():
    assert team.slug("Turn scenes into a Scene class!") == "turn-scenes-into-a-scene-class"
    assert len(team.slug("x" * 100)) == 40


def directive(assigned, replies):
    return {"assignees": [{"login": a} for a in assigned],
            "comments": [{"author": {"login": who}, "body": body} for who, body in replies]}


def test_who_a_directive_is_for():
    everyone = directive([], [])
    assert team.is_for(everyone, "juhidixit") and not team.is_for(everyone, team.LEAD)
    only_tejas = directive(["tejasnidhankarofficial-cyber"], [])
    assert team.is_for(only_tejas, "tejasnidhankarofficial-cyber") and not team.is_for(only_tejas, "juhidixit")


def test_done_replies():
    d = directive([], [("juhidixit", "Done: set up, tests pass"), ("tejasnidhankarofficial-cyber", "on it")])
    assert team.answered_by(d) == {"juhidixit"}


def test_meant_for():
    assert team.meant_for({"body": "**For:** `juhidixit`\n\n## Goal\nx"}) == "juhidixit"
    assert team.meant_for({"body": "## Goal\nx"}) == ""


def test_directive_for_one_person_before_invite_accepted():
    d = {**directive([], []), "body": "**For:** `juhidixit`\n\nDo the thing."}
    assert team.is_for(d, "juhidixit") and not team.is_for(d, "tejasnidhankarofficial-cyber")
