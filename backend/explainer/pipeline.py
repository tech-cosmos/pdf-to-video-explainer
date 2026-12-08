# Authors: Shivam Raj, Tejas Nidhankar (CPE 551 group project)
# Date: November 18, 2026
# Description: Our PDF processing: reads the PDF's text blocks with PyMuPDF, cleans and labels them, splits the
#              chapter into topics, scores key terms and builds the storyboard of Scene objects.
"""Our data processing for the PDF-to-Video Explainer.

PyMuPDF only hands us the raw text of each page: its blocks, and in each block the spans with their
font size, bold flag and position. Everything after that is our own code, written with the standard
library: removing page headers and footers, putting blocks in reading order, telling headings from
paragraphs, splitting the chapter into topics, scoring key terms, picking narration sentences,
choosing a visual type and timing each scene. pandas holds the block table so we can filter,
group and count it.
"""
import json
import math
import re
from collections import Counter

import pandas as pd
import pymupdf

from .document_type import TEXTBOOK
from .scene import Scene

STOPWORDS = set("""a an the and or but if of to in on at by for with from as is are was were be been being
this that these those it its into than then there their they them which who whom what when where why how
can could may might must shall should will would do does did not no nor so such also only very more most
some any each other both all many much one two three first second new use used using called known like
we you your our he she his her has have had about after before during while between through over under
out up down amount stored""".split())

# (visual type, cue words, how many cues it needs), checked in this order; text_card when none match
VISUAL_RULES = [
    ("equation", ["=", "→", "equation", "formula"], 2),
    ("process_flow", ["first", "then", "next", "stage", "step", "cycle", "process"], 3),
    ("comparison", ["whereas", "versus", "unlike", "compared", "in contrast", "differ"], 1),
    ("labeled_diagram", ["structure", "located", "inside", "consists of", "layer", "membrane"], 2),
    ("chart", ["percent", "%", "increase", "decrease", "rate", "data"], 2),
]
SKIP_SECTIONS = ("chapter outline", "learning objectives")
END_MATTER = set(TEXTBOOK.end_headings)  # the textbook default; each DocumentType has its own end headings
BOX_LABELS = {"link to learning", "visual connection"}  # side boxes whose text sits right under the label
TITLED_BOXES = {"everyday connection", "evolution connection", "career connection"}  # the box has its own title
WORDS_PER_SECOND = 2.5  # a calm narration pace, 150 words a minute
MAX_SCENES = 8


# ---- 1. read: the only step that uses PyMuPDF --------------------------------------------------------------

def read_blocks(pdf_path):
    """One row per text block, with its box, largest font size, bold flag and the bold phrases inside it."""
    rows = []
    doc = pymupdf.open(pdf_path)
    for page in doc:
        width, height = page.rect.width, page.rect.height
        for block in page.get_text("dict")["blocks"]:
            if block["type"] != 0:  # 1 = image
                continue
            spans = [s for line in block["lines"] for s in line["spans"] if s["text"].strip()]
            if not spans:
                continue
            text = " ".join(" ".join(s["text"] for s in line["spans"]).strip() for line in block["lines"])
            x0, y0, x1, y1 = block["bbox"]
            rows.append({
                "page": page.number + 1, "x0": x0, "y0": y0, "x1": x1, "y1": y1,
                "page_width": width, "page_height": height,
                "text": re.sub(r"\s+([.,;:])", r"\1", " ".join(text.split())),
                "font_size": round(max(s["size"] for s in spans), 1),
                "is_bold": all(s["flags"] & 16 for s in spans),  # bit 4 of the span flags means bold
                "bold_phrases": bold_phrases(spans),
            })
    doc.close()
    return pd.DataFrame(rows)


def bold_phrases(spans):
    """Bold runs inside a mostly regular block: textbooks bold each new term where it is defined. Joins a term
    that wraps onto the next line ("light-" + "dependent reactions") and skips labels like "FIGURE 5.3"."""
    phrases, current = [], ""
    for s in spans:
        if s["flags"] & 16:
            current = current + s["text"] if current.endswith("-") else (current + " " + s["text"]).strip()
        elif current:
            phrases.append(current)
            current = ""
    if current:
        phrases.append(current)
    if len(phrases) and all(s["flags"] & 16 for s in spans):
        return []  # the whole block is bold: a heading, not a term
    return [p.strip() for p in phrases if not p.isupper() and not re.match(r"(FIGURE|Figure)\s", p)]


# ---- 2. clean and order --------------------------------------------------------------------------------------

def drop_headers_footers(blocks):
    """Drop the running header/footer: short text near the top or bottom edge that either repeats on two or more
    pages once its digits are removed, or starts or ends with a page number ("5.2 • The Calvin Cycle 127")."""
    edge = (blocks["y1"] < blocks["page_height"] * 0.08) | (blocks["y0"] > blocks["page_height"] * 0.92)
    short = blocks["text"].str.split().str.len() <= 12
    pattern = blocks["text"].str.replace(r"\d+", "#", regex=True)
    pages_per_pattern = blocks[edge].groupby(pattern[edge])["page"].nunique()
    repeated = pattern.isin(set(pages_per_pattern[pages_per_pattern >= 2].index))
    numbered = blocks["text"].str.match(r"^\d{1,4}\s") | blocks["text"].str.contains(r"\s\d{1,4}$")
    return blocks[~(edge & short & (repeated | numbered))].copy()


def reading_order(blocks):
    """Sort blocks top to bottom, but read a two-column page left column first. A block belongs to the right
    column when it starts past the middle of the page and is narrower than half of it."""
    middle = blocks["page_width"] / 2
    narrow = (blocks["x1"] - blocks["x0"]) < middle
    blocks["column"] = ((blocks["x0"] >= middle * 0.95) & narrow).astype(int)
    blocks = blocks.sort_values(["page", "column", "y0", "x0"]).reset_index(drop=True)
    blocks["block_no"] = blocks.groupby("page").cumcount() + 1
    return blocks


# ---- 3. block types and sections ------------------------------------------------------------------------------

def body_font_size(blocks):
    """The size most of the words are set in. A heading is anything clearly bigger than this."""
    words = Counter()
    for size, text in zip(blocks["font_size"], blocks["text"]):
        words[size] += len(text.split())
    return words.most_common(1)[0][0]


def block_type(row, body_size):
    text = row["text"]
    words = len(text.split())
    if re.match(r"(FIGURE|Figure|Fig\.)\s*\d", text):
        return "caption"
    if text.startswith(("•", "▪", "–")) or re.match(r"\d+\.\s", text) and words > 8:
        return "list"
    if row["font_size"] >= body_size * 1.2 and words <= 15:
        return "heading"
    if row["is_bold"] and words <= 10 and not text.endswith("."):
        return "heading"
    return "paragraph"


def label_blocks(blocks, document_type=TEXTBOOK):
    body_size = body_font_size(blocks)
    blocks["block_type"] = blocks.apply(block_type, axis=1, body_size=body_size)
    blocks["word_count"] = blocks["text"].str.split().str.len()
    # end matter (a textbook's key terms and questions, a manual's warranty) is not part of the story, so the
    # story stops at its first heading; the document type says which headings those are
    end = blocks.index[(blocks["block_type"] == "heading") & blocks["text"].apply(document_type.is_end_matter)]
    if len(end):
        blocks = blocks.loc[:end[0] - 1].copy()
    # every heading starts a new section; a side box ("EVERYDAY CONNECTION") covers the section right after it
    section, number, in_box, after_label = "Introduction", 0, False, False
    names, numbers, boxes = [], [], []
    for kind, text in zip(blocks["block_type"], blocks["text"]):
        if kind == "heading":
            label = text.lower()
            in_box = label in BOX_LABELS or label in TITLED_BOXES or after_label
            after_label = label in TITLED_BOXES
            section, number = text, number + 1
        names.append(section)
        numbers.append(number)
        boxes.append(in_box)
    blocks["section"], blocks["section_no"], blocks["in_box"] = names, numbers, boxes
    return blocks


def process_pdf(pdf_path, document_type=TEXTBOOK):
    """PDF -> cleaned, ordered and labelled block table."""
    return label_blocks(reading_order(drop_headers_footers(read_blocks(pdf_path))), document_type)


# ---- 4. topics, key terms and sentences ----------------------------------------------------------------------

def topics(blocks):
    """Group paragraph text by section, skipping exercises, summaries and boxes that aren't the main story."""
    out = []
    for _, group in blocks[~blocks["in_box"]].groupby("section_no"):
        section = group["section"].iloc[0]
        if section.lower().startswith(SKIP_SECTIONS):
            continue
        paragraphs = group[group["block_type"] == "paragraph"]  # lists here are mostly learning objectives
        text = " ".join(paragraphs["text"])
        if len(text.split()) < 40:
            continue
        bold = [p for phrases in paragraphs["bold_phrases"] for p in phrases]
        out.append({"section": section, "page": int(group["page"].iloc[0]),
                    "blocks": [int(b) for b in paragraphs["block_no"]], "text": text, "bold": bold})
    return out


def words_of(text):
    return re.findall(r"[a-z][a-z\-]+", text.lower())


def candidate_terms(topic):
    """Bold phrases (textbooks bold new vocabulary) plus two-word phrases without stopwords that repeat."""
    terms = Counter()
    for phrase in topic["bold"]:
        phrase = " ".join(words_of(phrase))
        if 0 < len(phrase.split()) <= 4 and phrase not in STOPWORDS:
            terms[phrase] += 3  # a bold term gets a head start
    words = words_of(topic["text"])
    for a, b in zip(words, words[1:]):
        if a not in STOPWORDS and b not in STOPWORDS:
            terms[a + " " + b] += 1
    for word in words:
        if word not in STOPWORDS and len(word) > 3:
            terms[word] += 0  # single words are candidates too, but only kept if they repeat (see key_terms)
    return terms


def key_terms(all_topics, per_topic=5):
    """Score each candidate like TF-IDF, written out by hand: how often it appears in this topic times
    log(number of topics / number of topics that mention it), so words that are everywhere ("plant",
    "energy") rank below words that belong to this topic ("Calvin cycle")."""
    texts = [" " + " ".join(words_of(t["text"])) + " " for t in all_topics]  # padded, so " cycle " is a word
    n = len(all_topics)
    result = []
    for topic, text in zip(all_topics, texts):
        scores = {}
        for term, bonus in candidate_terms(topic).items():
            count = text.count(" " + term + " ")
            if count == 0 or (bonus < 3 and count < 3):  # unbolded phrases must repeat
                continue
            spread = sum(1 for other in texts if " " + term + " " in other)
            score = (count + bonus) * math.log((n + 1) / spread)
            if score >= 1.5:  # a word found in almost every topic ("energy") scores close to zero
                scores[term] = score
        ranked = sorted(scores, key=scores.get, reverse=True)
        chosen = []
        for term in ranked:  # skip a term already inside a longer chosen one ("cycle" vs "calvin cycle")
            if not any(term in c or c in term for c in chosen):
                chosen.append(term)
            if len(chosen) == per_topic:
                break
        result.append(chosen)
    return result


def sentences(text):
    text = re.sub(r"\((Figure|FIGURE|Fig\.|Table)[^)]*\)", "", text)  # "(Figure 5.4)" reads badly aloud
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
    return [" ".join(p.split()) for p in parts if len(p.split()) >= 5]


def narration(topic, terms, max_words=40):
    """Extractive narration: keep the topic's sentences that carry the most key terms per word, in their
    original order, until we reach about max_words. Nothing is invented, so every line has a source."""
    found = sentences(topic["text"])
    def score(sentence):
        hits = sum(1 for t in terms if t in sentence.lower())
        return hits / math.sqrt(len(sentence.split()))
    best = sorted(range(len(found)), key=lambda i: score(found[i]), reverse=True)
    picked, words = [], 0
    for i in best:
        n = len(found[i].split())
        if picked and words + n > max_words:
            continue
        picked.append(i)
        words += n
        if words >= max_words * 0.7:
            break
    return " ".join(found[i] for i in sorted(picked))


def visual_type(text, document_type=TEXTBOOK):
    """The visual our cue-word rules pick, unless the document type sees a step (then a process flow)."""
    low = text.lower()
    picked = "text_card"
    for kind, cues, needed in VISUAL_RULES:
        if sum(low.count(c) for c in cues) >= needed:
            picked = kind
            break
    return document_type.visual_for(text, picked)


def duration(narration_text):
    return round(len(narration_text.split()) / WORDS_PER_SECOND + 1.5, 1)


# ---- 5. storyboard ----------------------------------------------------------------------------------------

def storyboard(blocks, title, max_scenes=MAX_SCENES, words_per_second=WORDS_PER_SECOND, document_type=TEXTBOOK):
    """A title card, then one scene per topic, at most max_scenes in total. Each scene lasts as long as its
    narration takes at words_per_second, plus a short pause. The document type writes the title card and turns
    steps (a heading like "Step 3: ..." or a paragraph full of step words) into process-flow scenes."""
    all_topics = topics(blocks)
    terms = key_terms(all_topics)
    # The title card has a fixed 4 seconds; every other scene's length comes from its narration and the pace.
    scenes = [Scene(1, title, "title_card", document_type.title_line(title), [], int(blocks["page"].min()),
                    duration_sec=4.0)]
    ranked = sorted(range(len(all_topics)), key=lambda i: len(terms[i]) + len(all_topics[i]["text"]) / 2000,
                    reverse=True)[:max_scenes - 1]
    for i in sorted(ranked):  # keep the book's order
        topic = all_topics[i]
        line = narration(topic, terms[i])  # what the narrator says in this scene
        seconds = round(len(line.split()) / words_per_second + 1.5, 1)  # time to say it at the chosen pace
        scenes.append(Scene(
            number=len(scenes) + 1, concept=re.sub(r"^\d+(\.\d+)*\s*", "", topic["section"]),
            visual_type=document_type.visual_for(topic["section"], visual_type(topic["text"], document_type)),
            narration=line,
            key_terms=list(terms[i]), page=topic["page"], duration_sec=seconds,
        ))
    return pd.DataFrame([s.to_dict() for s in scenes])


def save_storyboard(scenes, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(scenes.to_dict("records"), f, indent=2, ensure_ascii=False)


def load_storyboard(path):
    with open(path, encoding="utf-8") as f:
        return pd.DataFrame(json.load(f))


# ---- 6. checking our results ------------------------------------------------------------------------------

def coverage(scenes, book_terms):
    """Which of the book's own Key Terms our scenes mention, as sets: covered, missed and the share covered."""
    said = " ".join(scenes["key_terms"].fillna("") + " " + scenes["narration"].fillna("")).lower()
    book = {t.lower() for t in book_terms}
    covered = {t for t in book if t in said}
    return covered, book - covered, len(covered) / len(book) if book else 0.0


def captions_srt(scenes):
    """One caption per scene, timed from the scene lengths, in the standard SRT format."""
    def stamp(seconds):
        ms = int(round(seconds * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    out, start = [], 0.0
    for number, (text, length) in enumerate(zip(scenes["narration"], scenes["duration_sec"]), start=1):
        out.append(f"{number}\n{stamp(start)} --> {stamp(start + length)}\n{text}\n")
        start += length
    return "\n".join(out)


if __name__ == "__main__":
    import sys
    table = process_pdf(sys.argv[1])
    print(table["block_type"].value_counts().to_dict(), "body size", body_font_size(table))
    board = storyboard(table, "Photosynthesis")
    pd.set_option("display.width", 200, "display.max_colwidth", 70)
    print(board[["scene", "concept", "visual_type", "key_terms", "duration_sec"]])
    for line in board["narration"]:
        print("-", line)
    if len(sys.argv) > 2:
        terms = pd.read_csv(sys.argv[2])["term"]
        covered, missed, share = coverage(board, terms)
        print(f"coverage {len(covered)}/{len(covered) + len(missed)} = {share:.0%}; missed: {sorted(missed)}")
