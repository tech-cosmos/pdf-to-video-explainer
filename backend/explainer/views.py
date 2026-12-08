# Authors: Shivam Raj, Tejas Nidhankar, Juhi Dixit (CPE 551 group project)
# Date: November 18, 2026
# Description: The JSON API views the Streamlit frontend calls: create, open, edit and delete projects and start renders.
"""The backend's JSON API. The Streamlit frontend calls these; see urls.py for the routes.

Each view is a plain function: read the request, call pipeline / storage / cutscene, answer with JSON.
"""
import json
import os
import tempfile

import pandas as pd
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from . import cutscene, pipeline, storage
from .document_type import DOCUMENT_TYPES
from .render_job import RenderJob

SCENE_DEFAULTS = {"concept": "", "visual_type": "text_card", "duration_sec": 6.0, "narration": "",
                  "key_terms": "", "page": None}


def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def records(table):
    """A DataFrame as plain JSON-safe dicts (numpy numbers and NaN become Python numbers and None)."""
    return json.loads(table.to_json(orient="records"))


def clean_scenes(scenes):
    """Fill the gaps in rows the user added in the editor and number the scenes 1, 2, 3..."""
    out = []
    for number, scene in enumerate(scenes, start=1):
        row = {key: scene.get(key) if scene.get(key) is not None else default
               for key, default in SCENE_DEFAULTS.items()}
        row["scene"] = number
        row["duration_sec"] = float(row["duration_sec"])
        out.append(row)
    return out


def storyboard_report(project):
    """Everything the frontend shows under the storyboard: length, key-term coverage, captions and the exact
    text that would be sent to Cutscene."""
    board = pd.DataFrame(project.storyboard)
    report = {"scenes": len(board), "length_sec": round(float(board["duration_sec"].sum()), 1) if len(board) else 0,
              "captions_srt": pipeline.captions_srt(board) if len(board) else "", "coverage": None}
    if project.book_terms and len(board):
        covered, missed, share = pipeline.coverage(board, project.book_terms)
        report["coverage"] = {"covered": sorted(covered), "missed": sorted(missed), "share": share}
    if len(board):
        report["cutscene_preview"] = {"brief": cutscene.brief_text(project.title, board),
                                      "answers": cutscene.build_answers(project.title, board, project.source)}
    return report


def project_json(project):
    document = project.to_document()
    return {"id": document.pop("_id"), **document, "report": storyboard_report(project)}


# ---- routes ----------------------------------------------------------------------------------------------------

@require_GET
def health(request):
    return JsonResponse({"ok": True, "storage": storage.backend_name(), "cutscene_signed_in": bool(cutscene.token())})


@csrf_exempt
@require_http_methods(["GET", "POST"])
def projects(request):
    if request.method == "GET":
        return JsonResponse({"projects": [
            {"id": p["_id"], "title": p["title"], "source": p["source"], "created": p["created"],
             "renders": len(p.get("jobs", []))} for p in storage.recent()]})
    return create_project(request)


def create_project(request):
    """POST a PDF (field "pdf") with a title, or use_sample=1 for the bundled OpenStax chapter (use_sample=manual
    for our sample furniture manual). document_type (textbook, manual or policy) says what kind of document it is,
    so the storyboard follows it: a manual stops before its warranty and its steps get process visuals. An optional CSV
    with a "term" column ("terms") is the answer key we score coverage against. Optional max_scenes (3-12) and
    words_per_second (1.5-4.0) set the number of scenes and the narration pace."""
    title = request.POST.get("title", "").strip() or "Untitled"
    use_sample = request.POST.get("use_sample", "0")
    type_name = request.POST.get("document_type", "").strip().lower() or ("manual" if use_sample == "manual" else
                                                                         "textbook")
    if type_name not in DOCUMENT_TYPES:
        return error(f"document_type must be one of: {', '.join(DOCUMENT_TYPES)}")
    document_type = DOCUMENT_TYPES[type_name]
    if use_sample == "manual":
        pdf_bytes = (settings.SAMPLE_PDF.parent / "sample_manual_side_table.pdf").read_bytes()
        source = "Birch Side Table assembly manual (our own sample, written for this project)"
        book_terms = []
    elif use_sample == "1":
        pdf_bytes = settings.SAMPLE_PDF.read_bytes()
        source = settings.SAMPLE_SOURCE
        book_terms = list(pd.read_csv(settings.SAMPLE_TERMS)["term"])
    elif "pdf" in request.FILES:
        pdf_bytes = request.FILES["pdf"].read()
        source = request.POST.get("source", "").strip() or request.FILES["pdf"].name
        book_terms = []
    else:
        return error("send a PDF in the 'pdf' field, or use_sample=1 (or use_sample=manual)")
    if "terms" in request.FILES:
        terms = pd.read_csv(request.FILES["terms"])
        if "term" not in terms.columns:
            return error("the key terms CSV needs a 'term' column")
        book_terms = list(terms["term"].dropna().astype(str))
    # The two sliders: how many scenes the film has, and how fast the narrator speaks (words per second).
    try:
        max_scenes = int(request.POST.get("max_scenes", pipeline.MAX_SCENES))
        words_per_second = float(request.POST.get("words_per_second", pipeline.WORDS_PER_SECOND))
    except ValueError:
        return error("max_scenes must be a whole number and words_per_second a number")
    if not 3 <= max_scenes <= 12:
        return error("max_scenes must be between 3 and 12")
    if not 1.5 <= words_per_second <= 4.0:
        return error("words_per_second must be between 1.5 and 4.0")

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(pdf_bytes)
    try:
        blocks = pipeline.process_pdf(f.name, document_type)
    except Exception:  # not really a PDF, damaged or encrypted
        return error("could not read that file as a PDF (is it damaged or password-protected?)")
    finally:
        os.unlink(f.name)
    if blocks.empty:
        return error("no text found in that PDF (is it a scan?)")

    board = pipeline.storyboard(blocks, title, max_scenes, words_per_second, document_type)
    counts = blocks["block_type"].value_counts()
    stats = {"pages": int(blocks["page"].nunique()), "blocks": len(blocks),
             "headings": int(counts.get("heading", 0)), "body_font_size": float(pipeline.body_font_size(blocks))}
    columns = ["page", "block_no", "block_type", "section", "font_size", "is_bold", "word_count", "text"]
    project = storage.create(title, source, stats, records(blocks[columns]), clean_scenes(records(board)),
                             book_terms)
    return JsonResponse(project_json(project), status=201)


@csrf_exempt
@require_http_methods(["GET", "DELETE"])
def project(request, project_id):
    found = storage.get(project_id)
    if not found:
        return error("no such project", 404)
    if request.method == "DELETE":
        storage.delete(project_id)
        return JsonResponse({"deleted": project_id})
    return JsonResponse(project_json(found))


@csrf_exempt
@require_http_methods(["PUT", "POST"])
def storyboard(request, project_id):
    """Save the edited scene list and return the new report."""
    found = storage.get(project_id)
    if not found:
        return error("no such project", 404)
    try:
        scenes = json.loads(request.body)["scenes"]
    except (ValueError, KeyError):
        return error('send JSON like {"scenes": [...]}')
    found.storyboard = clean_scenes(scenes)
    storage.save_storyboard(project_id, found.storyboard)
    return JsonResponse({"storyboard": found.storyboard, "report": storyboard_report(found)})


@csrf_exempt
@require_POST
def render(request, project_id):
    """Send the saved storyboard to Cutscene and queue the film. Body: {model, speed, voice}, all optional."""
    found = storage.get(project_id)
    if not found:
        return error("no such project", 404)
    auth = cutscene.token()
    if not auth:
        return error("not signed in to Cutscene", 401)
    options = json.loads(request.body or "{}")
    board = pd.DataFrame(found.storyboard)
    if len(board) < 2:
        return error("the storyboard needs a title card and at least one scene")
    model, speed = options.get("model", "opus"), options.get("speed", "quick")
    try:
        reply = cutscene.send(found.title, board, found.source, auth,
                              voice=options.get("voice") or "warm, calm, clear voice", model=model, speed=speed)
    except Exception as e:
        return error(f"Cutscene: {e}", 502)
    # A new RenderJob for this film: started now, with the state and queue position Cutscene sent back
    job = RenderJob(reply["job_id"], model=model, speed=speed)
    job.update(reply)
    storage.add_job(project_id, job.to_dict())
    return JsonResponse({**reply, **job.to_dict()})


@require_GET
def render_status(request, project_id, job_id):
    found = storage.get(project_id)
    saved = [j for j in found.jobs if j["job_id"] == job_id] if found else []  # the job as it was saved
    if not saved:
        return error("no such render", 404)
    auth = cutscene.token()
    if not auth:
        return error("not signed in to Cutscene", 401)
    try:
        reply = cutscene.status(job_id, auth)
    except Exception as e:
        return error(f"Cutscene: {e}", 502)
    # Rebuild the saved job (old saved jobs may lack some keys), bring it up to date and save the new state
    job = RenderJob.from_dict(saved[0])
    job.update(reply)
    storage.update_job(project_id, job_id, {key: getattr(job, key) for key in RenderJob.STATUS_ATTRIBUTES})
    return JsonResponse(job.to_dict())


@csrf_exempt
@require_POST
def sign_in(request):
    """Start Cutscene's browser sign-in. Open sign_in_url, then call sign_in_check with device_code."""
    try:
        return JsonResponse(cutscene.sign_in_start())
    except Exception as e:
        return error(f"Cutscene: {e}", 502)


@csrf_exempt
@require_POST
def sign_in_check(request):
    try:
        device_code = json.loads(request.body)["device_code"]
    except (ValueError, KeyError):
        return error('send JSON like {"device_code": "..."}')
    try:
        return JsonResponse(cutscene.sign_in_check(device_code))
    except Exception as e:
        return error(f"Cutscene: {e}", 502)
