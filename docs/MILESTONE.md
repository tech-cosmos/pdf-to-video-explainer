# Milestone submission

Due 11:30 pm, Nov 18 2026. Checked against `docs/course/course-project.pdf`.

## What to submit
All the files in this repository (`backend/`, `frontend/`, `samples/`, `tests/`, `requirements.txt`, `README.md`),
so the program runs from a fresh clone.

## How to run it
Python 3.12 or later.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest                                   # 30 tests
python backend/manage.py runserver 8000  # terminal 1
streamlit run frontend/app.py            # terminal 2
```

Then click **Use the sample** in the app to load OpenStax Concepts of Biology, Chapter 5.
MongoDB is optional: without `MONGODB_URI` the backend uses an in-memory stand-in (mongomock).

## Checklist

### Milestone (page 3)
- [x] Runs from a fresh clone following the README (`pip install -r requirements.txt`, `pytest`: 30 passed)
- [x] Reads and stores data in a meaningful way: PDF -> block table (PyMuPDF + pandas) -> storyboard; projects saved in MongoDB
- [x] A limited set of interactions that use the data, with output (upload or sample, edit the storyboard, open past projects)
- [ ] Comments as directed: no file has a header with names and date yet; `urls.py`, `apps.py`, `wsgi.py`, `config/urls.py` and the `__init__.py` files have no header at all
- [x] Meaningful variable names

### General requirements (pages 1-2)
- [x] Python 3.12.0 or later (README fixed in this PR)
- [ ] At least two meaningful classes, each in its own .py file: `Project` (`backend/explainer/project.py`) is merged; `Scene` (#5) is in progress
- [x] Functionality grouped into functions across several .py files (`pipeline.py`, `storage.py`, `views.py`, `cutscene.py`, `project.py`)
- [x] A GUI (Streamlit) is the main way to use it, with at least five interactive elements (more in #10 to #13)
- [x] At least two advanced modules doing real work: pandas and PyMuPDF (also pymongo)
- [x] Most of the data processing is our own code (`pipeline.py`); the video render is an external service (Cutscene)
- [x] Real data I/O: PDF and CSV files, MongoDB
- [x] At least five meaningful pytest tests (30)
- [x] Clear instructions on how to use the program (README)
- [ ] Generative AI used only for the GUI: flagged for Shiv, see the PR

## Open items
1. Second class: `Scene` (#5).
2. A header comment (names, date, short description) in every .py file.
3. Shiv's decision on the gen-AI flag in the PR.
