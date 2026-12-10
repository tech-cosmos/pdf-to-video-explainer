# PDF-to-Video Explainer

CPE 551 group project. Upload a textbook chapter as a PDF. The app finds its topics and key terms, builds a scene-by-scene storyboard you can edit, and sends that storyboard to [Cutscene](https://cutscene.dev), which animates, narrates and renders the video.

![The storyboard page, with the sample chapter loaded](docs/images/app-storyboard.png)

## How it fits together

![Architecture: browser, Streamlit, Django API, MongoDB, our processing, Cutscene](docs/images/architecture.png)

- **Frontend** (`frontend/app.py`): Streamlit. It draws the pages and calls the backend. It does no processing itself.
- **Backend** (`backend/`): Django, used as a plain JSON API with no ORM or admin. It reads the PDF, builds the storyboard, saves projects and talks to Cutscene.
- **Processing** (`backend/explainer/pipeline.py`): our own code. PyMuPDF only reads the text spans and pandas holds the block table. Everything else is written with the standard library (`re`, `math`, `Counter`): removing headers and footers, reading order, telling headings from paragraphs, splitting topics, scoring key terms (TF-IDF written by hand), picking narration sentences, choosing visuals, timing scenes, coverage and SRT captions.
- **Storage** (`backend/explainer/storage.py`): MongoDB, with one document per project. Without `MONGODB_URI` it falls back to an in-memory stand-in, so the app runs before MongoDB is set up.
- **Video** (`backend/explainer/cutscene.py`): Cutscene's MCP server, called with the official `mcp` Python SDK in this order: `create_video` → `submit_answers` → `start_video` → `get_status`. Only the storyboard text is sent, never the PDF.

## What happens to the PDF

![Data flow: chapter PDF, block table, clean and order, topics and key terms, storyboard](docs/images/pipeline.png)

PyMuPDF reads the text and pandas holds the table of blocks. We wrote everything after that. You edit the storyboard that comes out before anything is rendered:

![Editing the storyboard and making the video](docs/images/app-make-video.png)

## Run it

Needs Python 3.12 or newer.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./run.sh            # backend on :8000, frontend on :8501
```

Then open http://localhost:8501 and click **Use the sample** (OpenStax *Concepts of Biology*, Chapter 5).

To run the two halves in separate terminals instead:

```bash
python backend/manage.py runserver 8000
streamlit run frontend/app.py
```

If port 8000 is taken, use `BACKEND_PORT=8010 ./run.sh`.

### Using the app

The page goes top to bottom in four steps. Everything up to step 4 works without signing in anywhere.

1. **Source document.** Choose a PDF (or click **Use the sample**). Optionally add the book's key terms as a CSV
   with a `term` column, to score how many of them the video covers. Set the video title, the source credit,
   how many **Scenes** the film has (3-12) and the **Narration pace**, then click **Read PDF**.
2. **What we found in the PDF.** Counts of pages, text blocks and headings. Open the **Block table** to see every
   block the program read; search the text, filter by block type, or narrow the page range. "N of M blocks"
   shows how many match.
3. **Storyboard.** Edit any cell of the scene table (concept, visual type, narration, key terms); length and
   key-term coverage update as you type. The scene cards below show the film scene by scene; tick
   **Show only scenes missing key terms** to find scenes that still need some. Save the storyboard as JSON or
   CSV, or the captions as SRT.
4. **Make the video.** Pick the director, speed and narrator voice and click **Render video** (needs a Cutscene
   sign-in, see below). Each render gets a card that shows where it is: queued with its place in line, working
   with a progress bar and the time so far, then the finished film. To see what a finished film looks like
   first, open **What a finished film looks like** (two sample films made with Cutscene, in `samples/films/`).
   They are also on the first page, under **No PDF to hand? Watch sample films made with Cutscene**.

The sidebar shows the backend status and every saved project: click one to open it, **➕ New project** to start
again, or 🗑 to delete one (it asks first).

### MongoDB (optional)

```bash
docker compose up -d                          # MongoDB on localhost:27017
cp .env.example .env                          # then set MONGODB_URI=mongodb://localhost:27017
```

Without it, projects live in memory and disappear when the backend stops.

### Cutscene (to render videos)

Click **Sign in to Cutscene** in the app's sidebar, sign in with your email on the page that opens, then click **I've signed in**. Your email has to be on Cutscene's approved list. The token is saved in `~/.config/cutscene/token`. You can also set `CUTSCENE_TOKEN` in `.env`. A render takes about 20-30 minutes on *quick* and 45-60 on *studio*. Everything up to the render works without signing in.

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/api/health` | backend status, storage type, Cutscene sign-in |
| GET | `/api/projects` | recent projects |
| POST | `/api/projects` | new project: multipart `pdf` + `title` (+ `source`, `terms` CSV), or `use_sample=1` |
| GET / DELETE | `/api/projects/<id>` | one project with its block table, storyboard and report |
| PUT | `/api/projects/<id>/storyboard` | save edited scenes `{"scenes": [...]}`, returns length, coverage, captions |
| POST | `/api/projects/<id>/render` | send to Cutscene `{"model": "opus"/"fable", "speed": "quick"/"studio", "voice": "..."}` |
| GET | `/api/projects/<id>/render/<job_id>` | render status, and the video link when it's done |
| POST | `/api/cutscene/sign-in`, `/api/cutscene/sign-in/check` | Cutscene browser sign-in |

## How we work as a team

![Team workflow: the lead plans, GitHub holds the issue, the ticket taker takes it and writes the class, a PR goes back for review and merge](docs/images/team.png)

Shiv leads: he writes directives and tickets as GitHub issues, and reviews and merges every PR. Tejas and Juhi take tickets. Each ticket names one small Python class that the person writes by hand. Their agent writes the tests first and gives hints, but doesn't write that class. `python tools/team.py status` shows what's waiting for you. The full rules are in [AGENTS.md](AGENTS.md).

## Tests

```bash
pytest
```

The tests run the pipeline on the sample chapter and exercise the API end to end. Cutscene is faked in the tests, so they never order a film.

## Who wrote what

The processing in `pipeline.py` is ours. The libraries only read the PDF (PyMuPDF), hold tables (pandas), serve HTTP (Django), store documents (pymongo) and speak MCP (`mcp`). Per the professor, the Streamlit frontend was built with AI.

## Diagrams

The diagrams are made with [Archify](https://github.com/tt-a1i/archify) from the JSON files in `docs/diagrams/`. Edit the JSON, then render and export it as PNG into `docs/images/`.

## Sample data

`samples/` holds OpenStax *Concepts of Biology*, Chapter 5 (CC BY 4.0, openstax.org) and its key terms list, which we use as the answer key for coverage. `samples/films/` holds two explainer films made with Cutscene, shown in the app as examples of a finished render.
