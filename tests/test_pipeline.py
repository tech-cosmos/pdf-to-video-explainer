# Authors: Shivam Raj (CPE 551 group project)
# Date: November 18, 2026
# Description: Tests of our PDF processing on the sample OpenStax chapter: block types, storyboard, key-term
#              coverage, narration sentences and captions.
"""Checks our processing on the sample chapter (OpenStax Concepts of Biology, Chapter 5)."""
import pandas as pd
from django.conf import settings

from explainer import pipeline


def test_storyboard_on_sample():
    blocks = pipeline.process_pdf(settings.SAMPLE_PDF)
    assert {"heading", "paragraph"} <= set(blocks["block_type"])
    board = pipeline.storyboard(blocks, "Photosynthesis")
    assert board["visual_type"].iloc[0] == "title_card"
    assert 2 <= len(board) <= pipeline.MAX_SCENES
    assert board["narration"].str.len().min() > 0
    covered, missed, share = pipeline.coverage(board, pd.read_csv(settings.SAMPLE_TERMS)["term"])
    assert share >= 0.6, f"only {share:.0%} of the book's key terms; missed {sorted(missed)}"


def test_sentences_drop_figure_references():
    found = pipeline.sentences("Light hits the leaf (Figure 5.4) and is absorbed by pigments. Short one.")
    assert found == ["Light hits the leaf and is absorbed by pigments."]


def test_captions_srt_timing():
    board = pd.DataFrame([{"narration": "Hello there.", "duration_sec": 4.0},
                          {"narration": "Second line.", "duration_sec": 61.5}])
    srt = pipeline.captions_srt(board)
    assert "1\n00:00:00,000 --> 00:00:04,000\nHello there." in srt
    assert "2\n00:00:04,000 --> 00:01:05,500\nSecond line." in srt
