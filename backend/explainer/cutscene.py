# Authors: Shivam Raj (CPE 551 group project)
# Date: November 18, 2026
# Description: Client for the Cutscene MCP server: signs in, sends the storyboard as text, starts the render and
#              polls its status until the video's download link is ready.
"""Send a storyboard to Cutscene (cutscene.dev), which animates, narrates and renders the film.

Cutscene is reached through its MCP server, using the official MCP Python SDK as the client. The flow is
create_video (opens a job) -> submit_answers (our storyboard as text answers) -> start_video (queues the
render) -> get_status (poll until it is done and returns a download link). Only text leaves the computer:
the scene list we built, never the PDF itself.

Signing in: Cutscene needs a token. We use CUTSCENE_TOKEN if it is set, otherwise the token saved by Cutscene's
browser sign-in in ~/.config/cutscene/token. sign_in_start/sign_in_check run that sign-in for the app.
"""
import asyncio
import json
import os
from pathlib import Path

import requests
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared._httpx_utils import create_mcp_http_client

CUTSCENE_URL = os.environ.get("CUTSCENE_URL", "https://cutscene.dev")
TOKEN_FILE = Path(os.environ.get("CUTSCENE_TOKEN_FILE", Path.home() / ".config" / "cutscene" / "token"))
MODELS = ("opus", "fable")
SPEEDS = ("quick", "studio")


# ---- signing in ------------------------------------------------------------------------------------------------

def token():
    if os.environ.get("CUTSCENE_TOKEN"):
        return os.environ["CUTSCENE_TOKEN"]
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text().strip()
    return ""


def sign_in_start():
    """Returns sign_in_url (open it in a browser), user_code (shown on that page) and device_code (keep it)."""
    reply = requests.post(f"{CUTSCENE_URL}/device", timeout=30)
    reply.raise_for_status()
    return reply.json()


def sign_in_check(device_code):
    """After the person signs in on the page, this returns their email and saves the token. While they haven't
    yet it returns {"pending": True}. Errors (waitlist, expired) come back as {"error": ...}."""
    reply = requests.post(f"{CUTSCENE_URL}/device/token", json={"device_code": device_code}, timeout=30)
    body = reply.json()
    if reply.status_code == 200:
        TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        TOKEN_FILE.write_text(body["access_token"])
        TOKEN_FILE.chmod(0o600)
        return {"signed_in": True, "email": body.get("email", "")}
    if body.get("error") == "authorization_pending":
        return {"pending": True}
    return {"error": body.get("error_description") or body.get("error", "sign-in failed")}


# ---- what we send ----------------------------------------------------------------------------------------------

def brief_text(title, scenes):
    """The storyboard written out scene by scene, so the film follows our plan instead of making its own."""
    lines = [f"An explainer built from a student project's storyboard for '{title}'. Follow it scene by scene: "
             "use each scene's narration as the voice-over, its key terms as the on-screen labels, its visual "
             "type and its length. Do not add facts that are not in the storyboard.", ""]
    for scene in scenes.to_dict("records"):
        lines.append(f"Scene {scene['scene']} ({scene['visual_type']}, {scene['duration_sec']} s): "
                     f"{scene['concept']}")
        if scene["key_terms"]:
            lines.append(f"  Labels: {scene['key_terms']}")
        lines.append(f"  Narration: {scene['narration']}")
    return "\n".join(lines)


def build_answers(title, scenes, source, voice="warm, calm, clear voice", model="opus", speed="quick"):
    """Map our storyboard onto Cutscene's questionnaire (the question ids come from create_video)."""
    total = int(round(scenes["duration_sec"].sum()))
    return {
        "video_type": "explainer",
        "pitch": f"{title}: an explainer for students who have not read the chapter yet.",
        "key_messages": "\n".join(scenes["concept"].iloc[1:]),  # the concepts to teach, in order
        "sources": source,
        "narration": voice,
        "audience_tone": "first-year college students; calm and precise",
        "avoid": "Any fact, number or claim that is not in the storyboard.",
        "format": str(min(max(total, 30), 180)),
        "speed": speed if speed in SPEEDS else "quick",
        "model": model if model in MODELS else "opus",
    }


# ---- talking to the MCP server ---------------------------------------------------------------------------------

def result(reply):
    if reply.is_error:
        raise RuntimeError(reply.content[0].text)
    return reply.structured_content or json.loads(reply.content[0].text)


def _client(auth):
    http = create_mcp_http_client(headers={"Authorization": f"Bearer {auth}"})
    return Client(streamable_http_client(f"{CUTSCENE_URL}/mcp", http_client=http))


async def _send(title, brief, answers, auth, start):
    async with _client(auth) as client:
        job = result(await client.call_tool("create_video", {"product_name": title, "brief": brief}))
        job_id = job["job_id"]
        check = result(await client.call_tool("submit_answers", {"job_id": job_id, "answers": answers}))
        if check["missing_required"]:
            raise RuntimeError(f"Cutscene still needs: {check['missing_required']}")
        if not start:
            return {"job_id": job_id, **check}
        status = result(await client.call_tool("start_video", {"job_id": job_id, "model": answers["model"]}))
        return {"job_id": job_id, **status}


async def _status(job_id, auth):
    async with _client(auth) as client:
        return result(await client.call_tool("get_status", {"job_id": job_id}))


def run(coroutine):
    """Run one async MCP conversation. The SDK wraps errors in exception groups; pass on the first real one so
    the frontend shows a readable message ("unknown job_id") instead of "unhandled errors in a TaskGroup"."""
    try:
        return asyncio.run(coroutine)
    except BaseExceptionGroup as group:
        first = group
        while isinstance(first, BaseExceptionGroup):
            first = first.exceptions[0]
        raise RuntimeError(str(first).removeprefix("Error executing tool ")) from first


def send(title, scenes, source, auth, voice="warm, calm, clear voice", model="opus", speed="quick", start=True):
    """Open a job with our storyboard and (if start) queue the render. Returns the job id and its state."""
    answers = build_answers(title, scenes, source, voice, model, speed)
    return run(_send(title, brief_text(title, scenes), answers, auth, start))


def status(job_id, auth):
    """state is queued, working, completed or failed; when completed, video_url is the MP4 and page the film's
    permanent page on cutscene.dev."""
    return run(_status(job_id, auth))
