# Authors: Juhi Dixit (CPE 551 group project)
# Date: December 8, 2026
# Description: Tests of the DocumentType class (backend/explainer/document_type.py) and the three document
#              types built from it. Run them with: pytest tests/test_document_type.py
"""Tests for DocumentType: where a document's story ends, what counts as a step, and the title card's line."""
from explainer.document_type import DOCUMENT_TYPES, MANUAL, POLICY, TEXTBOOK, DocumentType


def make_manual():
    return DocumentType("manual", ["warranty", "troubleshooting"], ["step", "attach", "insert", "tighten"],
                        "{title}, step by step.")


# ---- __init__ ------------------------------------------------------------------------------------------------

def test_init_keeps_the_values_it_is_given():
    kind = make_manual()
    assert kind.name == "manual"
    assert kind.end_headings == ["warranty", "troubleshooting"]
    assert kind.step_words == ["step", "attach", "insert", "tighten"]
    assert kind.intro == "{title}, step by step."


# ---- is_end_matter -------------------------------------------------------------------------------------------

def test_an_end_heading_is_end_matter():
    assert make_manual().is_end_matter("warranty")


def test_end_matter_ignores_case_and_spaces_at_the_ends():
    assert make_manual().is_end_matter("  WARRANTY ")
    assert make_manual().is_end_matter("Troubleshooting")


def test_other_headings_are_not_end_matter():
    assert not make_manual().is_end_matter("Step 2: Attach the legs")
    assert not make_manual().is_end_matter("Warranty card inside")  # only the whole heading counts


# ---- is_step -------------------------------------------------------------------------------------------------

def test_text_starting_with_a_number_and_a_dot_is_a_step():
    assert make_manual().is_step("3. Put the shelf on the floor.")


def test_text_starting_with_step_and_a_number_is_a_step():
    assert make_manual().is_step("Step 3 Put the shelf on the floor.")
    assert make_manual().is_step("step 12: put the shelf on the floor.")


def test_two_step_words_make_a_step():
    assert make_manual().is_step("Attach the side panel, then tighten the four screws.")


def test_one_step_word_is_not_enough():
    assert not make_manual().is_step("Tighten the screws by hand only.")


def test_step_words_count_as_whole_words_only():
    # "steps" and "attachment" are not the words "step" and "attach"
    assert not make_manual().is_step("The attachment has three steps in all.")


def test_plain_text_is_not_a_step():
    assert not make_manual().is_step("This table is made of solid birch.")


# ---- visual_for and title_line -------------------------------------------------------------------------------

def test_a_step_gets_a_process_flow():
    assert make_manual().visual_for("Insert the dowels and attach the top.", "text_card") == "process_flow"


def test_anything_else_keeps_the_fallback():
    assert make_manual().visual_for("This table is made of solid birch.", "comparison") == "comparison"


def test_title_line_fills_in_the_title():
    assert make_manual().title_line("Birch Side Table") == "Birch Side Table, step by step."


def test_repr_shows_the_name():
    assert repr(make_manual()) == "DocumentType('manual')"


# ---- the three types -----------------------------------------------------------------------------------------

def test_the_three_types_are_document_types():
    for kind in (TEXTBOOK, MANUAL, POLICY):
        assert isinstance(kind, DocumentType)


def test_document_types_maps_each_name_to_its_object():
    assert DOCUMENT_TYPES == {"textbook": TEXTBOOK, "manual": MANUAL, "policy": POLICY}
    for name, kind in DOCUMENT_TYPES.items():
        assert kind.name == name


def test_textbook_keeps_todays_end_matter_and_title_card():
    for heading in ("Key Terms", "Chapter Summary", "Review Questions", "Critical Thinking Questions"):
        assert TEXTBOOK.is_end_matter(heading)
    assert TEXTBOOK.title_line("Photosynthesis") == "Photosynthesis, in about two minutes."


def test_manual_stops_at_the_warranty_and_says_step_by_step():
    assert MANUAL.is_end_matter("Warranty")
    assert "step by step" in MANUAL.title_line("Birch Side Table")
    assert MANUAL.is_step("Insert the four dowels, then attach the legs.")
