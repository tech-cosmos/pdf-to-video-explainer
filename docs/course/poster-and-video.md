# Poster and video: what the professor asked for

Sources, all in this folder:
- `professor-notes-2026-11-20.md`: what the professor said in class on 2026-11-20 (summary and transcript).
- `poster-template.pptx`: the official template. Slide 1 has the instructions and slide 2 is the poster.
- `poster-design-handout.pdf`: the design handout (UC Davis Undergraduate Research Center).
- `video-presentation.pdf`: the professor's handout for the video (length, the two parts, rubric).

For the poster, where these disagree, the professor's notes win, then the template, then the handout. For the
video, the handout wins over the class notes.

## Due date
The video, the poster and everything else for the final is due **on the 9th** (the professor said "the 9th"
in class on Nov 20, so this should be December 9; check Canvas). The template says no resubmissions after the
second late day.

## Video (10 points)
From `video-presentation.pdf`, plus what he said in class.
- **Length: roughly 3-5 minutes, in two parts.** (In class he mentioned "the two minutes", which is the
  minimum length of the live demo; the handout's 3-5 minutes is what counts.)
  1. **Advertisement, at least 1 minute.** Persuade people to use the app: name the user's need and how we meet it,
     and show its best sides (ease of use, speed, looks, what it can do). Our own style: acting, animation,
     anything but a slide deck. Professional and respectful.
  2. **Live demonstration, at least 2 minutes.** Run the app live and show **all of its major features**: explain
     how it works, show input and output. Cut out long waits (a render takes 20-60 minutes).
- **Every member takes part and speaks for roughly the same time.** Credit everyone at the end.
- **Never show code**, in either part, and **nothing that looks like a PowerPoint**.
- **No AI-generated voices.** Gen AI may change how you look for a few seconds, but the voice must be our own. A
  Cutscene film with its AI narrator can be shown as the app's output, but we narrate the presentation ourselves.
- Clear audio and readable video. Captions are optional but nice. Free software that adds a watermark is fine.
- Upload it to YouTube as **Unlisted** (he stressed this) and submit the **link** on Canvas. No .mp4 files.
- Rubric: advertisement 5 (the user's need and how we meet it 2, best aspects 2, style 1); live demo 5 (all the
  major functionality, live).

## Python
Everything should be Python, including the GUI. Streamlit and Dash are what he recommends. Our app is
Streamlit + Django, so we're fine.

## Poster (optional, 10 bonus points)
Not printed, so it's a file. Use `poster-template.pptx` slide 2 and don't change its size (48 × 36 in, landscape).

**Header:** project title, every student, and their departments (superscript numbers if there's more than one).

**Sections** (in template order, read top to bottom, then left to right):
1. **Introduction** (left column): the problem, how we solve it, and why anyone should care. At most three
   short paragraphs. This is the hook.
2. **List of major features** (left column, below): what the system does for the user.
3. **Software overview** (middle column, the most important section): screenshots of the GUI, example results
   or charts if we have any, and **UML diagrams of the major classes** (the top 3 if there are many).
4. **Materials and methods** (right column): technologies, languages, libraries and APIs, with their **logos and
   names**.
5. **Future development** (right column): what we'd add next and how it would extend the software.
6. **Acknowledgements** (optional).

**Rules:**
- **White background.** No coloured background (both the professor and the template say so). Colour in images and
  text is fine, used sparingly: 2–3 colours.
- **One font**, sans-serif. The template uses IBM Plex Sans for text (Saira for the title). No Papyrus or Comic Sans.
- **Sizes:** title about 85 pt, authors 56, sub-headings 36, body 24 at least (never 12), captions 18. The
  template's own sizes are larger (title 125, headings 60, body 30), and that's fine.
- **No ALL CAPS.** Use sentence case, bold or italics for emphasis, and left-aligned text (not justified).
- **Visual, not a wall of text.** Roughly 20% text, 40% figures, 40% white space. Short passages or bullets.
- **Line things up.** Misalignment is the first thing people notice.
- **Our own images and diagrams**, not clip art. **No screenshots of code.** No GIFs.
- Check every image at 100% zoom so nothing is blurry. Export the .pptx to PDF at the end.
- A good-faith effort is expected; he's happy to give feedback on a draft.

## What we already have for it
- GUI screenshots and three archify diagrams (architecture, PDF pipeline, team workflow) in `docs/images/` and
  `docs/diagrams/`.
- Classes for the UML: `Project` (Juhi) and `Scene` (Tejas), plus whichever processing class matters most.
- Sample films made with Cutscene in `samples/films/` (stills for the poster, clips for the video).
