# Authors: Juhi Dixit (CPE 551 group project)
# Date: November 18, 2026
# Description: Tests for the Project class: creating it, adding render jobs and saving to and loading from a document.
"""Tests for the Project class (backend/explainer/project.py). Run them with: pytest tests/test_project.py"""
import time

from explainer.project import Project


def make_project(**extra):
    """A small project with made-up data, so each test starts from the same place."""
    return Project(title="Photosynthesis", source="OpenStax", stats={"pages": 14}, blocks=[{"text": "hi"}],
                   storyboard=[{"scene": 1}], book_terms=["chlorophyll"], **extra)


# ---- __init__ ----------------------------------------------------------------------------------------------

def test_init_keeps_the_values_it_is_given():
    project = make_project()
    assert project.title == "Photosynthesis"
    assert project.source == "OpenStax"
    assert project.stats == {"pages": 14}
    assert project.blocks == [{"text": "hi"}]
    assert project.storyboard == [{"scene": 1}]
    assert project.book_terms == ["chlorophyll"]


def test_a_new_project_gets_a_12_character_id():
    project_id = make_project().project_id
    assert isinstance(project_id, str)
    assert len(project_id) == 12  # secrets.token_hex(6)


def test_two_new_projects_get_different_ids():
    assert make_project().project_id != make_project().project_id


def test_a_given_id_is_kept():
    assert make_project(project_id="abc123").project_id == "abc123"


def test_created_defaults_to_now_as_whole_seconds():
    before = int(time.time())
    project = make_project()
    after = int(time.time())
    assert isinstance(project.created, int)
    assert before <= project.created <= after


def test_a_given_created_time_is_kept():
    assert make_project(created=1000).created == 1000


def test_jobs_start_empty():
    assert make_project().jobs == []


def test_projects_do_not_share_one_jobs_list():
    # The mutable-default trap: with `jobs=[]` in the signature, every project would share the same list.
    first = make_project()
    second = make_project()
    first.add_job({"job_id": "a", "started": 1})
    assert second.jobs == []


def test_a_given_jobs_list_is_kept():
    jobs = [{"job_id": "a", "started": 1}]
    assert make_project(jobs=jobs).jobs == jobs


# ---- to_document / from_document ---------------------------------------------------------------------------

def test_to_document_puts_the_id_under_underscore_id():
    doc = make_project(project_id="abc123", created=1000).to_document()
    assert doc["_id"] == "abc123"
    assert "project_id" not in doc


def test_to_document_has_every_other_attribute_under_its_own_name():
    doc = make_project(project_id="abc123", created=1000).to_document()
    assert doc == {"_id": "abc123", "title": "Photosynthesis", "source": "OpenStax", "created": 1000,
                   "stats": {"pages": 14}, "blocks": [{"text": "hi"}], "storyboard": [{"scene": 1}],
                   "book_terms": ["chlorophyll"], "jobs": []}


def test_from_document_builds_a_project():
    doc = {"_id": "abc123", "title": "T", "source": "S", "created": 5, "stats": {}, "blocks": [],
           "storyboard": [{"scene": 1}], "book_terms": [], "jobs": [{"job_id": "j", "started": 2}]}
    project = Project.from_document(doc)
    assert isinstance(project, Project)
    assert project.project_id == "abc123"
    assert project.title == "T"
    assert project.created == 5
    assert project.storyboard == [{"scene": 1}]
    assert project.jobs == [{"job_id": "j", "started": 2}]


def test_a_project_survives_the_round_trip():
    original = make_project(project_id="abc123", created=1000, jobs=[{"job_id": "j", "started": 2}])
    again = Project.from_document(original.to_document())
    assert again.to_document() == original.to_document()


# ---- add_job / latest_job ----------------------------------------------------------------------------------

def test_add_job_appends_to_the_jobs():
    project = make_project()
    job = {"job_id": "a", "started": 1}
    project.add_job(job)
    assert project.jobs == [job]
    project.add_job({"job_id": "b", "started": 2})
    assert [j["job_id"] for j in project.jobs] == ["a", "b"]


def test_latest_job_is_none_without_renders():
    assert make_project().latest_job() is None


def test_latest_job_is_the_one_with_the_largest_started():
    project = make_project()
    project.add_job({"job_id": "old", "started": 10})
    project.add_job({"job_id": "newest", "started": 30})
    project.add_job({"job_id": "middle", "started": 20})  # added last, but not the newest
    assert project.latest_job()["job_id"] == "newest"
