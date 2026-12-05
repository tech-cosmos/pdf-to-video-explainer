# Authors: Tejas Nidhankar (CPE 551 group project)
# Date: December 5, 2026
# Description: Tests of the RenderJob class: its defaults, update() from a Cutscene status reply, the done and
#              failed checks, percent(), elapsed_text(), summary(), and to_dict()/from_dict().
"""Tests for the RenderJob class (backend/explainer/render_job.py). Run them with: pytest tests/test_render_job.py"""
import time

from explainer.render_job import RenderJob

STARTED = 1_000_000  # a fixed start time, so elapsed_text() can be tested exactly


def make_job(**extra):
    """A job that started at STARTED, so each test starts from the same place."""
    return RenderJob("job42", started=STARTED, **extra)


# ---- __init__ ----------------------------------------------------------------------------------------------

def test_init_has_the_defaults():
    job = make_job()
    assert job.job_id == "job42"
    assert job.state == "queued"
    assert job.model == "opus"
    assert job.speed == "quick"
    assert job.started == STARTED
    assert job.progress == ""
    assert job.position is None
    assert job.video_url == ""
    assert job.page == ""
    assert job.error == ""


def test_init_keeps_the_values_it_is_given():
    job = RenderJob("j1", state="working", model="fable", speed="best", started=5, progress="10%", position=4,
                    video_url="https://x/v.mp4", page="https://x/page", error="oops")
    assert (job.state, job.model, job.speed, job.started) == ("working", "fable", "best", 5)
    assert (job.progress, job.position, job.video_url, job.page, job.error) == (
        "10%", 4, "https://x/v.mp4", "https://x/page", "oops")


def test_started_defaults_to_now_as_whole_seconds():
    before = int(time.time())
    started = RenderJob("j1").started
    assert isinstance(started, int)
    assert before <= started <= int(time.time())


# ---- update() ----------------------------------------------------------------------------------------------

def test_update_copies_the_keys_the_reply_has():
    job = make_job()
    job.update({"state": "completed", "progress": "100%", "position": 0, "video_url": "https://x/v.mp4",
                "page": "https://x/page", "error": ""})
    assert (job.state, job.progress, job.position, job.video_url, job.page) == (
        "completed", "100%", 0, "https://x/v.mp4", "https://x/page")


def test_update_leaves_missing_keys_as_they_were():
    job = make_job(position=3, progress="5%")
    job.update({"state": "working"})
    assert job.state == "working"
    assert job.position == 3
    assert job.progress == "5%"


def test_update_ignores_other_keys():
    job = make_job()
    job.update({"job_id": "someone-else", "model": "haiku", "state": "working"})
    assert job.job_id == "job42"
    assert job.model == "opus"


# ---- is_done() and failed() --------------------------------------------------------------------------------

def test_is_done_needs_completed_and_a_video_url():
    assert make_job(state="completed", video_url="https://x/v.mp4").is_done() is True
    assert make_job(state="completed").is_done() is False  # no film yet
    assert make_job(state="working", video_url="https://x/v.mp4").is_done() is False


def test_failed():
    assert make_job(state="failed").failed() is True
    assert make_job(state="working").failed() is False


# ---- percent() ---------------------------------------------------------------------------------------------

def test_percent_reads_the_number_out_of_progress():
    assert make_job(state="working", progress="42%").percent() == 42
    assert make_job(state="working", progress="Rendering scene 3: 67% done").percent() == 67


def test_percent_is_zero_without_a_number():
    assert make_job().percent() == 0
    assert make_job(state="working", progress="starting up").percent() == 0


def test_percent_is_100_when_done():
    assert make_job(state="completed", video_url="https://x/v.mp4").percent() == 100


def test_percent_is_a_whole_number():
    assert isinstance(make_job(state="working", progress="42%").percent(), int)


# ---- elapsed_text() ----------------------------------------------------------------------------------------

def test_elapsed_text_in_minutes():
    assert make_job().elapsed_text(now=STARTED + 12 * 60) == "12 min"
    assert make_job().elapsed_text(now=STARTED + 12 * 60 + 40) == "12 min"  # whole minutes only
    assert make_job().elapsed_text(now=STARTED) == "0 min"


def test_elapsed_text_in_hours_and_minutes():
    assert make_job().elapsed_text(now=STARTED + 65 * 60) == "1 h 05 min"
    assert make_job().elapsed_text(now=STARTED + 2 * 3600) == "2 h 00 min"


def test_elapsed_text_defaults_to_now():
    assert RenderJob("j1").elapsed_text() == "0 min"


# ---- summary() ---------------------------------------------------------------------------------------------

def test_summary_when_queued():
    assert make_job(position=3).summary() == "Queued, #3 in line"
    assert make_job().summary() == "Queued"  # no place in line known yet


def test_summary_when_working():
    assert make_job(state="working", progress="42%").summary() == "Working, 42%"


def test_summary_when_done():
    assert make_job(state="completed", video_url="https://x/v.mp4").summary() == "Done"


def test_summary_when_failed():
    assert make_job(state="failed", error="out of credits").summary() == "Failed: out of credits"


# ---- to_dict() and from_dict() -----------------------------------------------------------------------------

def test_to_dict_has_every_field():
    assert make_job(position=2).to_dict() == {
        "job_id": "job42", "state": "queued", "model": "opus", "speed": "quick", "started": STARTED,
        "progress": "", "position": 2, "video_url": "", "page": "", "error": "",
    }


def test_from_dict_is_a_classmethod_that_makes_a_job():
    assert isinstance(RenderJob.from_dict(make_job().to_dict()), RenderJob)


def test_to_dict_then_from_dict_gives_the_same_dict_back():
    data = make_job(state="working", progress="42%", position=1).to_dict()
    assert RenderJob.from_dict(data).to_dict() == data


def test_from_dict_reads_an_old_saved_job():
    """Projects saved before this class have jobs with only some of the keys: they must still open."""
    old = {"job_id": "abc123", "state": "completed", "model": "opus", "speed": "quick", "started": STARTED,
           "video_url": "https://x/v.mp4"}
    job = RenderJob.from_dict(old)
    assert job.is_done()
    assert job.progress == "" and job.position is None and job.error == ""
