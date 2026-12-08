# Authors: Juhi Dixit (CPE 551 group project)
# Date: December 8, 2026
# Description: The DocumentType class: what kind of document a PDF is (textbook, manual or policy), where its
#              story ends, what counts as a step, and how its title card begins.
# Written by Claude (Juhi's agent) at Juhi's request, not by hand, so the PR's hand-written box is not ticked.
import re


class DocumentType:
    """One kind of document the app can read, and how its storyboard should follow it."""

    def __init__(self, name, end_headings, step_words, intro):
        self.name = name
        self.end_headings = end_headings  # headings where the story stops, like "warranty"
        self.step_words = step_words  # words that mark a step, like "attach" or "tighten"
        self.intro = intro  # the title card's sentence, with {title} where the title goes

    def is_end_matter(self, heading):
        """True when the heading is one of the end headings, ignoring case and spaces at the ends."""
        return heading.strip().lower() in [end.lower() for end in self.end_headings]

    def is_step(self, text):
        """True when the text starts with a number ("3." or "Step 3"), or uses at least two step words."""
        if re.match(r"\s*(\d+\.(?!\d)|step\s+\d+)", text, re.IGNORECASE):
            return True
        words = set(re.findall(r"[a-z]+", text.lower()))
        used = [word for word in self.step_words if word in words]
        return len(used) >= 2

    def visual_for(self, text, fallback):
        """A process flow for a step, otherwise the visual the pipeline already picked."""
        if self.is_step(text):
            return "process_flow"
        return fallback

    def title_line(self, title):
        """The title card's narration: the intro with the title filled in."""
        return self.intro.format(title=title)

    def __repr__(self):
        return f"DocumentType({self.name!r})"


# The three kinds of document the app knows. The textbook keeps the end headings and title card we always had,
# so the biology sample gives the same storyboard as before.
TEXTBOOK = DocumentType(
    "textbook",
    ["key terms", "chapter summary", "review questions", "critical thinking questions"],
    [],
    "{title}, in about two minutes.",
)
MANUAL = DocumentType(
    "manual",
    ["warranty", "limited warranty", "troubleshooting", "customer service", "contact us"],
    ["step", "attach", "insert", "tighten", "align", "place", "turn", "screw", "slide", "connect", "fasten"],
    "{title}, step by step.",
)
POLICY = DocumentType(
    "policy",
    ["definitions", "related policies", "revision history", "contact", "appendix"],
    ["submit", "request", "approve", "notify", "review", "complete", "must"],
    "{title}: what it says and what it means for you.",
)
DOCUMENT_TYPES = {kind.name: kind for kind in (TEXTBOOK, MANUAL, POLICY)}
