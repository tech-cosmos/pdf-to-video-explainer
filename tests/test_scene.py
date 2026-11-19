# Authors: Tejas Nidhankar (CPE 551 group project)
# Date: November 18, 2026
# Description: Tests of the Scene class: its values, the duration worked out from the narration, word_count(),
#              to_dict()/from_dict() and __repr__().
"""Tests for the Scene class (backend/explainer/scene.py). Run them with: pytest tests/test_scene.py"""
from explainer import pipeline
from explainer.scene import Scene

NARRATION = "Light is a form of energy that travels in waves."  # 10 words, so 10 / 2.5 + 1.5 = 5.5 seconds


def make_scene(**extra):
    """A small scene with made-up data, so each test starts from the same place."""
    values = dict(number=3, concept="What Is Light Energy?", visual_type="diagram", narration=NARRATION,
                  key_terms=["light", "energy", "waves"], page=7)
    values.update(extra)
    return Scene(**values)


# ---- __init__ ----------------------------------------------------------------------------------------------

def test_init_keeps_the_values_it_is_given():
    scene = make_scene()
    assert scene.number == 3
    assert scene.concept == "What Is Light Energy?"
    assert scene.visual_type == "diagram"
    assert scene.narration == NARRATION
    assert scene.key_terms == ["light", "energy", "waves"]
    assert scene.page == 7


def test_a_given_duration_is_kept():
    assert make_scene(duration_sec=4.0).duration_sec == 4.0


def test_duration_is_worked_out_from_the_narration_when_not_given():
    assert make_scene().duration_sec == 5.5


def test_worked_out_duration_matches_pipeline_duration():
    narration = "Plants capture sunlight with chlorophyll and turn it into sugar they can store for later."
    assert make_scene(narration=narration).duration_sec == pipeline.duration(narration)


# ---- word_count() ------------------------------------------------------------------------------------------

def test_word_count_counts_the_words_of_the_narration():
    assert make_scene().word_count() == 10


def test_word_count_of_an_empty_narration_is_zero():
    assert make_scene(narration="", duration_sec=1.5).word_count() == 0


# ---- to_dict() ---------------------------------------------------------------------------------------------

def test_to_dict_has_the_storyboard_columns():
    assert make_scene().to_dict() == {
        "scene": 3, "concept": "What Is Light Energy?", "visual_type": "diagram", "page": 7,
        "key_terms": "light, energy, waves", "narration": NARRATION, "duration_sec": 5.5,
    }


def test_to_dict_with_no_key_terms_gives_an_empty_string():
    assert make_scene(key_terms=[]).to_dict()["key_terms"] == ""


# ---- from_dict() -------------------------------------------------------------------------------------------

def test_from_dict_is_a_classmethod_that_makes_a_scene():
    row = make_scene().to_dict()
    assert isinstance(Scene.from_dict(row), Scene)


def test_from_dict_splits_key_terms_back_into_a_list():
    row = make_scene().to_dict()
    assert Scene.from_dict(row).key_terms == ["light", "energy", "waves"]


def test_from_dict_with_an_empty_key_terms_string_gives_no_terms():
    row = make_scene(key_terms=[]).to_dict()
    assert Scene.from_dict(row).key_terms == []


def test_from_dict_keeps_the_duration_in_the_row():
    row = make_scene(duration_sec=4.0).to_dict()  # e.g. the title card, whose 4.0 s is not worked out
    assert Scene.from_dict(row).duration_sec == 4.0


def test_to_dict_then_from_dict_gives_the_same_dict_back():
    row = make_scene().to_dict()
    assert Scene.from_dict(row).to_dict() == row


# ---- __repr__() --------------------------------------------------------------------------------------------

def test_repr_is_short_and_names_the_scene():
    text = repr(make_scene())
    assert text.startswith("Scene(")
    assert "3" in text
    assert "What Is Light Energy?" in text
    assert "5.5" in text
    assert NARRATION not in text  # short: no full narration
