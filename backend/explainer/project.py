# Authors: Juhi Dixit, Shivam Raj (CPE 551 group project)
# Date: November 18, 2026
# Description: The Project class: one uploaded PDF with its blocks, storyboard, key terms and renders.
# Hand-written by Juhi: __init__ and add_job. latest_job, to_document and from_document were written by Claude
# at Juhi's request, so the "I wrote it by hand" box on the PR is not ticked.
import secrets
import time


class Project:
    """One uploaded PDF, its storyboard and the renders (Cutscene jobs) started for it."""

    def __init__(self, title, source, stats, blocks, storyboard, book_terms, jobs=None, project_id=None, created=None):
        self.title = title
        self.source = source
        self.stats = stats
        self.blocks = blocks
        self.storyboard = storyboard
        self.book_terms = book_terms
        if jobs is None:
            jobs = []
        self.jobs = jobs
        if project_id is None:
            project_id = secrets.token_hex(6)
        self.project_id = project_id
        if created is None:
            created = int(time.time())
        self.created = created

    def add_job(self, job):
        self.jobs.append(job)

    def latest_job(self):
        """The most recent render (largest "started"), or None if there are no renders yet."""
        if not self.jobs:
            return None
        return max(self.jobs, key=lambda job: job["started"])

    def to_document(self):
        """A dict for MongoDB: the id goes under "_id", everything else under its own name."""
        return {"_id": self.project_id, "title": self.title, "source": self.source, "created": self.created,
                "stats": self.stats, "blocks": self.blocks, "storyboard": self.storyboard,
                "book_terms": self.book_terms, "jobs": self.jobs}

    @classmethod
    def from_document(cls, doc):
        """The reverse of to_document: a Project from a dict read from MongoDB."""
        return cls(title=doc["title"], source=doc["source"], stats=doc["stats"], blocks=doc["blocks"],
                   storyboard=doc["storyboard"], book_terms=doc["book_terms"], jobs=doc.get("jobs"),
                   project_id=doc["_id"], created=doc["created"])
