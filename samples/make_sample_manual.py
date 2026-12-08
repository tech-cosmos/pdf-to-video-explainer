# Authors: Juhi Dixit (CPE 551 group project)
# Date: December 8, 2026
# Description: Makes samples/sample_manual_side_table.pdf, a short assembly manual we wrote ourselves for a made-up
#              birch side table (the repo is public, so no copied manual). Run: python samples/make_sample_manual.py
"""Writes the sample manual as a PDF with PyMuPDF: a title, a parts list, numbered steps, a safety warning and a
warranty section, laid out the way real manuals are (bold headings, plain body text)."""
from pathlib import Path

import pymupdf

OUT = Path(__file__).resolve().parent / "sample_manual_side_table.pdf"
TITLE = "Birch Side Table: Assembly Instructions"

# (kind, text): "heading", "paragraph" or "item" (a line of the parts list)
CONTENT = [
    ("paragraph", "Thank you for choosing the Birch Side Table. This guide shows you how to build the table in about "
                  "thirty minutes. Read every step once before you start, work on a soft clean floor so the wood is "
                  "not scratched, and keep small parts in a bowl so nothing rolls away while you build."),
    ("heading", "Parts and tools"),
    ("item", "• A: tabletop (1)    • B: legs (4)    • C: side rails (2)    • D: front and back rails (2)"),
    ("item", "• E: lower shelf (1)    • F: wooden dowels (16)    • G: cam bolts (8)    • H: cam locks (8)"),
    ("item", "• I: felt pads (4)    • Tools: the Allen key in the box and a Phillips screwdriver"),
    ("heading", "Step 1: Lay out the parts"),
    ("paragraph", "Open the box and place every part on the floor, finished side down. Check each part against the "
                  "parts list and count the dowels, bolts and locks. Turn the legs so the pre-drilled holes face "
                  "inward. If a part is missing or damaged, stop here and contact the store before you go on."),
    ("heading", "Step 2: Insert the dowels"),
    ("paragraph", "Insert two wooden dowels into the holes at each end of the four rails. Push each dowel in by hand "
                  "until half of it shows, then tap it gently with the palm of your hand. Do not use glue, because "
                  "the cam locks hold the frame together and glue would make the table impossible to take apart."),
    ("heading", "Step 3: Attach the side rails"),
    ("paragraph", "Screw a cam bolt into each of the eight holes on the inside of the legs. Then attach a side rail "
                  "between two legs, so the dowels slide into the leg holes. Insert a cam lock into the rail, turn it "
                  "clockwise with the Allen key until it grips the bolt, and repeat for the other side."),
    ("heading", "Step 4: Connect the front and back rails"),
    ("paragraph", "Stand the two side frames up, about forty centimetres apart. Slide the front rail onto the dowels "
                  "of both frames, then connect the back rail the same way. Insert the remaining cam locks and turn "
                  "each one a half turn only for now, so the frame can still move a little while you fit the shelf."),
    ("heading", "Step 5: Fit the lower shelf"),
    ("paragraph", "Tilt the frame onto its side and slide the lower shelf into the grooves along the inside of the "
                  "four rails. The smooth face of the shelf points up. Align the front edge of the shelf with the "
                  "front rail, then turn the frame upright again and press the shelf down until it sits flat."),
    ("heading", "Step 6: Attach the tabletop"),
    ("paragraph", "Place the tabletop upside down on the soft floor. Turn the frame over and set it on the tabletop so "
                  "the dowels at the top of the legs line up with the holes. Press the frame down evenly, then insert "
                  "and fasten the four corner screws with the Phillips screwdriver."),
    ("heading", "Step 7: Tighten and level the table"),
    ("paragraph", "Tighten every cam lock a full turn with the Allen key until it stops. Stick a felt pad under each "
                  "leg, turn the table upright and place it where it will stand. If it rocks, loosen the cam locks "
                  "on the short leg, press the table down and tighten them again."),
    ("heading", "Safety warning"),
    ("paragraph", "The table holds up to fifteen kilograms on the top and five on the shelf. Never stand or sit on it, "
                  "and keep it away from heaters and open flames. Small parts are a choking hazard, so keep the bolts "
                  "and locks away from young children while you build. Check the cam locks every six months."),
    ("heading", "Warranty"),
    ("paragraph", "This table has a five-year limited warranty against defects in materials and workmanship when it "
                  "is used indoors as described in this guide. The warranty does not cover scratches, water damage or "
                  "parts that were changed. Keep your receipt as proof of purchase."),
]


def main():
    doc = pymupdf.open()
    page = doc.new_page()
    width, height = page.rect.width, page.rect.height
    margin, y = 60, 70
    page.insert_textbox(pymupdf.Rect(margin, y, width - margin, y + 60), TITLE, fontsize=20, fontname="hebo")
    y += 50
    for kind, text in CONTENT:
        size, font, gap = {"heading": (13, "hebo", 8), "paragraph": (10, "helv", 14),
                           "item": (10, "helv", 3)}[kind]
        room = 200  # more than any block needs; insert_textbox says how much of it was left over
        if y + room > height - 50:  # start a new page rather than split a block
            page, y = doc.new_page(), 70
        left = page.insert_textbox(pymupdf.Rect(margin, y, width - margin, y + room), text, fontsize=size,
                                   fontname=font)
        if left < 0:
            raise RuntimeError(f"did not fit: {text[:40]}")
        y += room - left + gap
    doc.save(OUT)
    print(f"wrote {OUT} ({len(doc)} pages)")


if __name__ == "__main__":
    main()
