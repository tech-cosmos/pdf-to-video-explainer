# Authors: Shivam Raj, Tejas Nidhankar (CPE 551 group project)
# Date: November 18, 2026
# Description: End-to-end tests of the Django JSON API (create, edit, list, render, slider limits), with Cutscene
#              faked so no real film is ever ordered.
"""The backend's API, end to end, with Cutscene replaced by a fake so no film is ordered."""
import json

from django.test import Client

from explainer import cutscene


def make_sample(client):
    reply = client.post("/api/projects", {"title": "Photosynthesis", "use_sample": "1"})
    assert reply.status_code == 201, reply.content
    return reply.json()


def test_health():
    assert Client().get("/api/health").json()["ok"] is True


def test_create_edit_and_list():
    client = Client()
    project = make_sample(client)
    assert project["stats"]["pages"] > 0
    assert project["report"]["coverage"]["share"] >= 0.6
    scenes = project["storyboard"]
    scenes[1]["narration"] = "A new line about the chloroplast and the stroma."
    scenes.append({"concept": "Added by hand"})  # a row added in the editor, mostly empty
    reply = client.put(f"/api/projects/{project['id']}/storyboard", json.dumps({"scenes": scenes}),
                       content_type="application/json").json()
    assert reply["storyboard"][-1]["scene"] == len(scenes)
    assert reply["storyboard"][-1]["visual_type"] == "text_card"
    assert "stroma" in reply["report"]["coverage"]["covered"]
    assert project["id"] in [p["id"] for p in client.get("/api/projects").json()["projects"]]


def test_bad_upload():
    reply = Client().post("/api/projects", {"title": "x"})
    assert reply.status_code == 400


def test_fewer_scenes_and_a_faster_pace():
    """The two sliders: a smaller max_scenes gives fewer scenes, and a faster pace gives shorter scenes."""
    client = Client()
    default = make_sample(client)["storyboard"]
    small = client.post("/api/projects", {"title": "Photosynthesis", "use_sample": "1", "max_scenes": "4",
                                          "words_per_second": "4.0"}).json()["storyboard"]
    assert len(small) == 4 < len(default)
    same_scene = [s for s in default if s["concept"] == small[1]["concept"]][0]  # one scene both storyboards have
    assert small[1]["duration_sec"] < same_scene["duration_sec"]


def test_slider_values_out_of_range_are_refused():
    client = Client()
    for bad in ({"max_scenes": "2"}, {"max_scenes": "13"}, {"words_per_second": "1.0"},
                {"words_per_second": "4.5"}, {"max_scenes": "many"}):
        reply = client.post("/api/projects", {"title": "x", "use_sample": "1", **bad})
        assert reply.status_code == 400, bad


def test_render_and_status(monkeypatch):
    sent = {}
    monkeypatch.setattr(cutscene, "token", lambda: "test-token")
    def fake_send(title, board, source, auth, voice, model, speed):
        sent.update(title=title, scenes=len(board), model=model, speed=speed)
        return {"job_id": "abc123", "state": "queued", "position": 2}
    monkeypatch.setattr(cutscene, "send", fake_send)
    monkeypatch.setattr(cutscene, "status", lambda job_id, auth: {"state": "completed", "video_url": "https://x/v.mp4"})

    client = Client()
    project = make_sample(client)
    job = client.post(f"/api/projects/{project['id']}/render", json.dumps({"model": "fable", "speed": "quick"}),
                      content_type="application/json").json()
    assert job["job_id"] == "abc123" and sent["model"] == "fable" and sent["scenes"] == len(project["storyboard"])
    status = client.get(f"/api/projects/{project['id']}/render/abc123").json()
    assert status["state"] == "completed"
    saved = client.get(f"/api/projects/{project['id']}").json()["jobs"][0]
    assert saved["state"] == "completed" and saved["video_url"] == "https://x/v.mp4"


def start_fake_render(monkeypatch, client, status_reply):
    """Make a sample project and 'render' it with Cutscene faked: send() queues it as #2 in line, and status()
    answers with status_reply. No real film is ever ordered."""
    monkeypatch.setattr(cutscene, "token", lambda: "test-token")
    monkeypatch.setattr(cutscene, "send", lambda *args, **kwargs: {"job_id": "job7", "state": "queued", "position": 2})
    monkeypatch.setattr(cutscene, "status", lambda job_id, auth: status_reply)
    project = make_sample(client)
    job = client.post(f"/api/projects/{project['id']}/render", "{}", content_type="application/json").json()
    return project, job


def test_render_saves_a_render_job(monkeypatch):
    client = Client()
    project, job = start_fake_render(monkeypatch, client, {})
    assert job["state"] == "queued" and job["position"] == 2 and isinstance(job["started"], int)
    saved = client.get(f"/api/projects/{project['id']}").json()["jobs"][0]
    assert saved["job_id"] == "job7" and saved["position"] == 2 and saved["progress"] == ""


def test_render_status_while_working(monkeypatch):
    client = Client()
    project, _ = start_fake_render(monkeypatch, client, {"state": "working", "progress": "42%"})
    status = client.get(f"/api/projects/{project['id']}/render/job7").json()
    assert status["state"] == "working" and status["progress"] == "42%"
    assert status["position"] == 2  # not in the reply, so kept from before
    saved = client.get(f"/api/projects/{project['id']}").json()["jobs"][0]
    assert saved["state"] == "working" and saved["progress"] == "42%"


def test_render_status_when_failed(monkeypatch):
    client = Client()
    project, _ = start_fake_render(monkeypatch, client, {"state": "failed", "error": "out of credits"})
    status = client.get(f"/api/projects/{project['id']}/render/job7").json()
    assert status["state"] == "failed" and status["error"] == "out of credits"
    saved = client.get(f"/api/projects/{project['id']}").json()["jobs"][0]
    assert saved["error"] == "out of credits"


def test_render_status_of_an_unknown_job(monkeypatch):
    client = Client()
    project, _ = start_fake_render(monkeypatch, client, {})
    assert client.get(f"/api/projects/{project['id']}/render/no-such-job").status_code == 404


def test_render_needs_sign_in(monkeypatch):
    monkeypatch.setattr(cutscene, "token", lambda: "")
    client = Client()
    project = make_sample(client)
    assert client.post(f"/api/projects/{project['id']}/render").status_code == 401
