# Authors: Shivam Raj, Tejas Nidhankar, Juhi Dixit (CPE 551 group project)
# Date: November 18, 2026
# Description: Saves and loads projects (Project objects) in MongoDB through pymongo, with mongomock as a fallback.
"""Where projects are kept: MongoDB, through pymongo.

One document per uploaded PDF:
    {_id, title, source, created, stats, blocks, storyboard, book_terms, jobs}
blocks is the block table from pipeline.process_pdf, storyboard is the (edited) scene list, book_terms is the
answer key we check coverage against (may be empty) and jobs are the Cutscene renders started for it.

Set MONGODB_URI (for example mongodb://localhost:27017) to use a real database. Without it we fall back to
mongomock, an in-memory stand-in with the same API, so the app runs before MongoDB is set up; those projects are
lost when the backend stops.
"""
import os

import pymongo

from .project import Project

_collection = None


def backend_name():
    return "mongodb" if os.environ.get("MONGODB_URI") else "in-memory (set MONGODB_URI to keep projects)"


def projects():
    global _collection
    if _collection is None:
        uri = os.environ.get("MONGODB_URI", "")
        if uri:
            client = pymongo.MongoClient(uri, serverSelectionTimeoutMS=3000)
        else:
            import mongomock
            client = mongomock.MongoClient()
        _collection = client[os.environ.get("MONGODB_DB", "pdf_to_video")]["projects"]
    return _collection


def create(title, source, stats, blocks, storyboard, book_terms):
    project = Project(title, source, stats, blocks, storyboard, book_terms)
    projects().insert_one(project.to_document())
    return project


def get(project_id):
    """The Project with this id, or None."""
    doc = projects().find_one({"_id": project_id})
    return Project.from_document(doc) if doc else None


def recent(limit=20):
    """Newest first, without the big fields, for the project list."""
    fields = {"title": 1, "source": 1, "created": 1, "jobs": 1}
    return list(projects().find({}, fields).sort("created", -1).limit(limit))


def save_storyboard(project_id, storyboard):
    projects().update_one({"_id": project_id}, {"$set": {"storyboard": storyboard}})


def add_job(project_id, job):
    projects().update_one({"_id": project_id}, {"$push": {"jobs": job}})


def update_job(project_id, job_id, fields):
    changes = {f"jobs.$.{key}": value for key, value in fields.items()}
    projects().update_one({"_id": project_id, "jobs.job_id": job_id}, {"$set": changes})


def delete(project_id):
    return projects().delete_one({"_id": project_id}).deleted_count == 1
