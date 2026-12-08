# Authors: Shivam Raj, Tejas Nidhankar, Juhi Dixit (CPE 551 group project)
# Date: November 18, 2026
# Description: Streamlit GUI for the PDF-to-Video Explainer: upload a PDF, explore the blocks it read,
#              edit the storyboard, and render the video through the backend API.
"""PDF-to-Video Explainer: the Streamlit frontend.

Run the backend first (python backend/manage.py runserver 8000), then:  streamlit run frontend/app.py
All the processing happens in the Django backend; this file only draws the pages and calls its JSON API.
Set BACKEND_URL if the backend is not on http://127.0.0.1:8000.
"""
import json
import os
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

BACKEND = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/") + "/api"
VISUAL_TYPES = ["title_card", "process_flow", "comparison", "equation", "labeled_diagram", "chart", "text_card"]
SCENE_COLUMNS = ["scene", "concept", "visual_type", "duration_sec", "narration", "key_terms", "page"]
FILMS_FOLDER = Path(__file__).resolve().parent.parent / "samples" / "films"  # sample films made with Cutscene
FILM_TITLES = {"quantum-computers": "How a quantum computer works",
               "history-of-earth": "The history of Earth in two minutes"}

st.set_page_config(page_title="PDF-to-Video Explainer", page_icon="🎬", layout="wide")


# ---- talking to the backend ----

def api(method, path, **kwargs):
    """Call the backend. Returns the JSON reply, or shows the backend's error and returns None."""
    try:
        reply = requests.request(method, BACKEND + path, timeout=kwargs.pop("timeout", 120), **kwargs)
    except requests.ConnectionError:
        st.error(f"Can't reach the backend at {BACKEND}. Start it with `python backend/manage.py runserver 8000`.")
        st.stop()
    body = reply.json() if reply.headers.get("content-type", "").startswith("application/json") else {}
    if not reply.ok:
        st.error(body.get("error", f"Backend error {reply.status_code}"))
        return None
    return body


def open_project(project):
    st.session_state.project = project
    st.session_state.report = project["report"]
    st.session_state.saved_scenes = project["storyboard"]


def scenes_of(table):
    """The editor's table as plain dicts, the way the backend stores them (so we can tell when it changed)."""
    return json.loads(table[SCENE_COLUMNS].to_json(orient="records"))


def show_sample_films():
    """Play the sample explainer films in samples/films, side by side, so anyone can see what a render looks like."""
    films = sorted(FILMS_FOLDER.glob("*.mp4"))
    columns = st.columns(max(len(films), 1))
    for column, film in zip(columns, films):
        column.markdown(f"**{FILM_TITLES.get(film.stem, film.stem.replace('-', ' ').capitalize())}**")
        column.video(str(film))


def minutes(seconds):
    seconds = int(round(seconds))
    return f"{seconds // 60}:{seconds % 60:02}"


# ---- sidebar: backend status, Cutscene sign-in, past projects ----

health = api("GET", "/health")
with st.sidebar:
    st.header("Status")
    st.caption(f"Backend: `{BACKEND}`  \nStorage: {health['storage']}")
    if health["cutscene_signed_in"]:
        st.success("Signed in to Cutscene", icon="✅")
    else:
        st.warning("Not signed in to Cutscene. You can build storyboards, but you need to sign in to render.")
        if st.button("Sign in to Cutscene", width="stretch"):
            st.session_state.sign_in = api("POST", "/cutscene/sign-in")
        device = st.session_state.get("sign_in")
        if device:
            st.link_button("Open the sign-in page", device["sign_in_url"], width="stretch")
            st.caption(f"The page will show the code **{device['user_code']}**. Sign in with your email there, "
                       "then come back here.")
            if st.button("I've signed in", type="primary", width="stretch"):
                check = api("POST", "/cutscene/sign-in/check", json={"device_code": device["device_code"]})
                if check and check.get("signed_in"):
                    del st.session_state.sign_in
                    st.rerun()
                elif check and check.get("pending"):
                    st.info("Not yet: finish signing in on the page first.")
                elif check:
                    st.error(check["error"])

    st.header("Projects")
    if st.button("➕ New project", width="stretch"):
        for key in ("project", "report", "saved_scenes"):
            st.session_state.pop(key, None)
        st.rerun()
    past = api("GET", "/projects")["projects"]
    for p in past:
        when = datetime.fromtimestamp(p["created"]).strftime("%b %d, %H:%M")
        current = st.session_state.get("project", {}).get("id") == p["id"]
        label = f"{'▶ ' if current else ''}{p['title']} · {when}" + (f" · 🎬 {p['renders']}" if p["renders"] else "")
        open_col, delete_col = st.columns([5, 1])  # project button, then its small delete button
        if open_col.button(label, key=f"open_{p['id']}", width="stretch"):
            open_project(api("GET", f"/projects/{p['id']}"))
            st.rerun()
        if delete_col.button("🗑", key=f"delete_{p['id']}", help="Delete this project"):
            st.session_state.confirm_delete = p["id"]  # remember which project is waiting for a yes
        if st.session_state.get("confirm_delete") == p["id"]:
            st.warning(f"Delete '{p['title']}'? This can't be undone.")
            yes_col, no_col = st.columns(2)
            if yes_col.button("Delete", key=f"yes_{p['id']}", type="primary", width="stretch"):
                st.session_state.pop("confirm_delete", None)
                if api("DELETE", f"/projects/{p['id']}") is not None and current:
                    for key in ("project", "report", "saved_scenes"):  # the open project is gone: back to New project
                        st.session_state.pop(key, None)
                st.rerun()
            if no_col.button("Cancel", key=f"no_{p['id']}", width="stretch"):
                st.session_state.pop("confirm_delete", None)
                st.rerun()
    if not past:
        st.caption("No projects yet.")


st.title("PDF-to-Video Explainer")
st.caption("Turn a chapter into a short narrated explainer. Review every scene before anything is rendered.")

# ---- 1. source document ----

if "project" not in st.session_state:
    st.subheader("1. Source document")
    left, right = st.columns([2, 1])
    upload = left.file_uploader("Choose a PDF", type="pdf")
    terms = left.file_uploader("Optional: the book's key terms as a CSV with a `term` column, to score coverage",
                               type="csv")
    title = right.text_input("Video title", "Photosynthesis")
    source = right.text_input("Source credit", placeholder="Book, chapter, license")
    max_scenes = right.slider("Scenes", 3, 12, 8, help="How many scenes the film has, the title card included")
    words_per_second = right.slider("Narration pace (words per second)", 1.5, 4.0, 2.5, step=0.1,
                                    help="Faster narration makes every scene shorter. 2.5 is a calm pace.")
    document_type = right.selectbox(
        "Document type", ["textbook", "manual", "policy"], format_func=str.capitalize,
        help="What kind of document this is. A manual stops before its warranty and turns steps into process "
             "visuals; a textbook stops before its key terms and review questions.")
    read = right.button("Read PDF", type="primary", disabled=upload is None, width="stretch")
    a, b = right.columns(2)
    sample = a.button("Use the sample", width="stretch",
                      help="OpenStax Concepts of Biology, Chapter 5 (Photosynthesis), with its key terms")
    sample_manual = b.button("Use the sample manual", width="stretch",
                             help="Our own short assembly manual for a birch side table, read as a manual")
    with st.expander("No PDF to hand? Watch sample films made with Cutscene"):
        show_sample_films()
    if read or sample or sample_manual:
        files = {}
        if read:
            files["pdf"] = (upload.name, upload.getvalue(), "application/pdf")
        if terms:
            files["terms"] = (terms.name, terms.getvalue(), "text/csv")
        with st.spinner("Reading the PDF and building the storyboard..."):
            use_sample = "1" if sample else "manual" if sample_manual else "0"
            if sample_manual:  # the sample manual is always read as a manual, under its own title
                document_type = "manual"
                title = "Birch Side Table" if title == "Photosynthesis" else title
            made = api("POST", "/projects", data={"title": title, "source": source, "use_sample": use_sample,
                             "max_scenes": max_scenes, "words_per_second": words_per_second,
                             "document_type": document_type},
                       files=files or None)
        if made:
            open_project(made)
            st.rerun()
    st.stop()

project = st.session_state.project
pid = project["id"]
st.subheader(f"1. {project['title']}")
st.caption(f"Source: {project['source']}")

# ---- 2. what we found ----

st.subheader("2. What we found in the PDF")
stats = project["stats"]
a, b, c, d = st.columns(4)
a.metric("Pages read", stats["pages"])
b.metric("Text blocks", stats["blocks"])
c.metric("Headings", stats["headings"])
d.metric("Body font size", f"{stats['body_font_size']:g} pt")
with st.expander("Block table (after removing headers and footers)"):
    all_blocks = pd.DataFrame(project["blocks"])  # every block the backend read, one row each
    search_col, type_col = st.columns([2, 1])
    search_text = search_col.text_input("Search the block text", key="block_search",
                                        placeholder="e.g. Calvin")  # free-text filter, case-insensitive
    type_options = ["heading", "paragraph", "list", "caption"]  # the block types the pipeline assigns
    chosen_types = type_col.multiselect("Block type", type_options, default=type_options, key="block_types")
    first_page, last_page = int(all_blocks["page"].min()), int(all_blocks["page"].max())  # page range of this PDF
    if first_page < last_page:
        page_range = st.slider("Pages", first_page, last_page, (first_page, last_page), key="block_pages")
    else:
        page_range = (first_page, last_page)  # one-page PDF: a slider would have nothing to choose
    # keep only the rows that match all three filters
    keep = all_blocks["block_type"].isin(chosen_types) & all_blocks["page"].between(*page_range)
    if search_text.strip():
        keep &= all_blocks["text"].str.contains(search_text.strip(), case=False, regex=False, na=False)
    shown_blocks = all_blocks[keep]
    st.caption(f"{len(shown_blocks)} of {len(all_blocks)} blocks")
    st.dataframe(shown_blocks, hide_index=True)

# ---- 3. storyboard ----

st.subheader("3. Storyboard: edit any scene")
edited = st.data_editor(
    pd.DataFrame(project["storyboard"])[SCENE_COLUMNS], key=f"editor_{pid}", num_rows="dynamic", hide_index=True,
    width="stretch",
    column_config={
        "scene": st.column_config.NumberColumn("#", width="small", disabled=True),
        "concept": st.column_config.TextColumn("Concept"),
        "visual_type": st.column_config.SelectboxColumn("Visual", options=VISUAL_TYPES, required=True),
        "page": st.column_config.NumberColumn("Page", width="small"),
        "key_terms": st.column_config.TextColumn("Key terms"),
        "narration": st.column_config.TextColumn("Narration", width="large"),
        "duration_sec": st.column_config.NumberColumn("Sec", min_value=3.0, max_value=30.0, step=0.5),
    })
if scenes_of(edited) != st.session_state.saved_scenes:  # an edit: save it and get the new numbers back
    saved = api("PUT", f"/projects/{pid}/storyboard", json={"scenes": scenes_of(edited)})
    if saved:
        st.session_state.saved_scenes = scenes_of(edited)
        st.session_state.report = saved["report"]

report = st.session_state.report
a, b, c = st.columns(3)
a.metric("Scenes", report["scenes"])
b.metric("Length", minutes(report["length_sec"]))
if report["coverage"]:
    cov = report["coverage"]
    total = len(cov["covered"]) + len(cov["missed"])
    c.metric("Book key terms covered", f"{len(cov['covered'])} of {total}", f"{cov['share']:.0%}", delta_color="off")
    with st.expander("Key terms we missed"):
        st.write(", ".join(cov["missed"]) or "None")

# Preview: the saved storyboard as one card per scene, so the film reads scene by scene. The cards are drawn
# from saved_scenes, which the editor above updates on every edit, so they follow the table.
if st.toggle("Preview the scenes as cards", value=True, key=f"preview_{pid}"):
    # scenes whose key_terms cell is empty or only commas/spaces: the ones that teach no named term yet
    scenes_missing_terms = [scene for scene in st.session_state.saved_scenes
                            if not (scene.get("key_terms") or "").replace(",", "").strip()]
    only_missing = st.checkbox(f"Show only scenes missing key terms ({len(scenes_missing_terms)})",
                               key=f"only_missing_{pid}")
    cards_to_show = scenes_missing_terms if only_missing else st.session_state.saved_scenes
    if only_missing and not cards_to_show:
        st.success("Every scene has at least one key term.")
    card_columns = st.columns(3)  # a grid of 3 cards per row
    for index, card_scene in enumerate(cards_to_show):
        number = card_scene.get("scene") or index + 1  # a row just added in the editor has no number yet
        concept = card_scene.get("concept") or "Untitled scene"
        visual = card_scene.get("visual_type") or "text_card"
        seconds = card_scene.get("duration_sec")
        terms = [t.strip() for t in (card_scene.get("key_terms") or "").split(",") if t.strip()]
        with card_columns[index % 3].container(border=True):
            st.markdown(f"**{number}. {concept}**")
            badge_col, time_col = st.columns([2, 1])
            with badge_col:
                st.badge(visual.replace("_", " "), color="blue")
            time_col.caption(f"⏱ {seconds:g} s" if seconds else "⏱ –")
            if terms:
                # small grey tags; square brackets would break the badge markup, so drop them
                st.markdown(" ".join(f":gray-badge[{t.replace('[', '').replace(']', '')}]" for t in terms))
            st.write(card_scene.get("narration") or "_No narration yet._")

save1, save2, save3 = st.columns(3)
save1.download_button("Save storyboard (JSON)", json.dumps(st.session_state.saved_scenes, indent=2),
                      "storyboard.json", "application/json")
# the same saved scenes as a spreadsheet, one row per scene, in the table's column order
storyboard_csv = pd.DataFrame(st.session_state.saved_scenes, columns=SCENE_COLUMNS).to_csv(index=False)
save2.download_button("Save storyboard (CSV)", storyboard_csv, "storyboard.csv", "text/csv")
save3.download_button("Save captions (SRT)", report["captions_srt"], "captions.srt", "text/plain")

# ---- 4. make the video ----

st.subheader("4. Make the video")
if report.get("cutscene_preview"):
    with st.expander("Exactly what we send to Cutscene (text only, never the PDF)"):
        st.json(report["cutscene_preview"])

a, b, c = st.columns(3)
model = a.radio("Director", ["opus", "fable"], horizontal=True,
                format_func={"opus": "Opus (default)", "fable": "Fable (more illustration)"}.get)
speed = b.radio("Speed", ["quick", "studio"], horizontal=True,
                format_func={"quick": "Quick (~20-30 min)", "studio": "Studio (~45-60 min)"}.get)
voice = c.text_input("Narrator voice", "warm, calm, clear voice")
# The Cutscene MCP connection is still being finished, so this section shows the sample films meanwhile.
st.warning("**Rendering is still being connected.** We are connecting the app to Cutscene's MCP right now, so the "
           "Render button may not work yet. Until it does, watch the sample films below: they were made with "
           "Cutscene, the service this app sends the storyboard to.")
show_sample_films()
if not health["cutscene_signed_in"]:
    st.info("Sign in to Cutscene in the sidebar to render.")
if st.button("Render video", type="primary", disabled=not health["cutscene_signed_in"]):
    with st.spinner("Sending the storyboard to Cutscene..."):
        job = api("POST", f"/projects/{pid}/render", json={"model": model, "speed": speed, "voice": voice})
    if job:
        open_project(api("GET", f"/projects/{pid}"))
        st.rerun()


# The RenderJob class lives in the backend package; it has no Django parts, so the app can use it directly.
import sys  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from explainer.render_job import RenderJob  # noqa: E402


@st.fragment(run_every="30s")
def renders():
    """The project's renders, newest first. Re-checks Cutscene every 30 seconds while this page is open."""
    # Every saved render as a RenderJob (from_dict also opens jobs saved before the class existed)
    jobs = [RenderJob.from_dict(saved) for saved in api("GET", f"/projects/{pid}")["jobs"]]
    for job in sorted(jobs, key=lambda j: j.started, reverse=True):
        with st.container(border=True):
            started = datetime.fromtimestamp(job.started).strftime("%b %d, %H:%M")
            st.markdown(f"**Render `{job.job_id}`** · {job.model}, {job.speed} · started {started}")
            # Ask Cutscene for news unless the film is already done, it failed, or we are not signed in
            if not job.is_done() and not job.failed() and health["cutscene_signed_in"]:
                reply = api("GET", f"/projects/{pid}/render/{job.job_id}")
                if reply:
                    job = RenderJob.from_dict(reply)
            if job.is_done():
                st.success(job.summary(), icon="✅")
                st.video(job.video_url)
                if job.page:
                    st.link_button("Open the film's page on Cutscene", job.page)
            elif job.failed():
                st.error(job.summary())
            else:
                summary_col, time_col = st.columns([3, 1])
                summary_col.markdown(f"**{job.summary()}**")
                time_col.caption(f"⏱ {job.elapsed_text()} so far")
                st.progress(job.percent(), text=job.progress or None)


renders()
