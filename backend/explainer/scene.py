# Authors: Tejas Nidhankar (CPE 551 group project)
# Date: November 18, 2026
# Description: The Scene class: one scene of the storyboard (what it shows, what the narrator says, how long it lasts).
# Written by Claude at Tejas's request (ticket #5), not hand-written, so the "I wrote it by hand" box on the PR
# is not ticked.

WORDS_PER_SECOND = 2.5  # narration speed, the same as pipeline.WORDS_PER_SECOND
PAUSE_SEC = 1.5  # extra time at the end of each scene, the same as pipeline.duration()


class Scene:
    """One scene of the storyboard: a concept from the chapter, its narration and how long it lasts."""

    def __init__(self, number, concept, visual_type, narration, key_terms, page, duration_sec=None):
        self.number = number  # position in the storyboard, starting at 1
        self.concept = concept  # the heading the scene explains
        self.visual_type = visual_type  # e.g. "title_card", "diagram", "text_card"
        self.narration = narration  # what the narrator says
        self.key_terms = key_terms  # list of strings
        self.page = page  # the PDF page the concept comes from
        # Work the duration out from the narration unless it is given (the title card gives its own).
        if duration_sec is None:
            duration_sec = round(self.word_count() / WORDS_PER_SECOND + PAUSE_SEC, 1)
        self.duration_sec = duration_sec  # seconds

    def word_count(self):
        """How many words the narration has."""
        return len(self.narration.split())

    def to_dict(self):
        """The scene as one row of the storyboard table, with key_terms joined into one string."""
        return {
            "scene": self.number,
            "concept": self.concept,
            "visual_type": self.visual_type,
            "page": self.page,
            "key_terms": ", ".join(self.key_terms),
            "narration": self.narration,
            "duration_sec": self.duration_sec,
        }

    @classmethod
    def from_dict(cls, row):
        """The reverse of to_dict(): a Scene from one storyboard row."""
        terms_text = row["key_terms"]
        # "".split(", ") would give [""], so an empty string means no terms.
        terms = terms_text.split(", ") if terms_text else []
        return cls(row["scene"], row["concept"], row["visual_type"], row["narration"], terms, row["page"],
                   row["duration_sec"])

    def __repr__(self):
        return f"Scene({self.number}, {self.concept!r}, {self.duration_sec} s)"
