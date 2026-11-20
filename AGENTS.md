# Rules for every agent on this repo

CPE 551 group project: the PDF-to-Video Explainer (see README.md). Three people, each with their own Claude Code.
Nobody can read anybody else's chat, so **GitHub is the team's only shared memory**: directives and tickets are
issues, work arrives as PRs, questions go in issue comments.

## Who is who
| GitHub | Name | Role |
|---|---|---|
| `tech-cosmos` | Shiv | **Lead.** Writes directives, opens and assigns tickets, reviews and merges every PR |
| `tejasnidhankarofficial-cyber` | Tejas | Ticket taker |
| `juhidixit` | Juhi | Ticket taker |

Find out who you work for with `gh api user --jq .login`. If it isn't `tech-cosmos`, you work for a ticket
taker: follow "Working a ticket" below. If it is, also read "For the lead's agent" at the end.

## First time on this machine
1. Check that the GitHub CLI is installed (`gh --version`) and signed in (`gh auth status`). If it isn't, install
   it and have the person run `gh auth login` themselves (it opens a browser).
2. Accept the invite: `gh api user/repository_invitations --jq '.[] | select(.repository.full_name=="tech-cosmos/pdf-to-video-explainer") | .id'`,
   then `gh api -X PATCH user/repository_invitations/<id>`.
3. Clone it, `python -m venv .venv`, activate it, `pip install -r requirements.txt`, `pytest` (all must pass).
4. Run `python tools/team.py status` and follow what it says.

## Every session
Claude Code runs `python tools/team.py status` when a session starts and `check` before each message (see
`.claude/settings.json`). Read what they print.
- **Directives come first.** A directive is an instruction from the lead. If one is for you, tell the person,
  do it before anything else, then `python tools/team.py done N "what you did"`.
- If a PR of yours says CHANGES REQUESTED, read the review (`gh pr view N --comments`) and fix that next.

## Working a ticket
1. `python tools/team.py take N` assigns the ticket to you and puts you on its branch (`N-title`). Work on
   one ticket at a time, and only on tickets assigned to you.
2. Touch only the files listed under **Folders** in the ticket. If you need anything else changed, ask (step 5).
3. Do the **Agent builds** part. The **You write by hand** part is the person's (see the next section).
4. Commit as you go. When it's done, `python tools/team.py submit` runs the tests, pushes and opens the PR for
   the lead to review. Only add `--i-wrote-it` after the person has told you in this chat that they wrote the
   hand-written part themselves.
5. Stuck, or the ticket is unclear? Comment on the ticket (`gh issue comment N --body "..."`). The lead sees it.
   Don't guess at a decision the lead should make.

Never push to `main`, never merge, never change someone else's ticket or PR, never commit `.env` or a token.

## The hand-written part (this is a class: people learn by writing code)
Most tickets name one small Python class under **You write by hand**. The person types it, not you.
1. **Write its tests first** (in `tests/`), from what the ticket says the class must do, and show the person
   how to run them: `pytest tests/test_<name>.py`. Make the tests fail until the class exists.
2. **Then teach, don't write.** Explain the idea (what `__init__` and `self` do, a method, a property, why a
   class here), point at similar code in the repo, answer questions, and give hints that get smaller as they
   get closer. Short snippets about Python itself are fine. The class itself, or code that could be pasted
   in as the class, is not.
3. **Review when the tests pass.** Say what's good and what to improve. They make the change, not you.
4. The class starts with a comment `# Hand-written by <Name>`. Then you wire it into the rest of the code.

If the person asks you to just write it, remind them once that the ticket is for them to write. If they still
want it, write it, and don't tick the hand-written box in the PR.

How the class should look: plain classes with `__init__`, methods and a short docstring. snake_case names,
no metaclasses, no clever tricks. The standard library plus what is already in `requirements.txt`. Simple
code a classmate can read beats short code.

## Where things are
| Folder | What |
|---|---|
| `frontend/app.py` | Streamlit app. It only calls the backend API (the professor allows AI to build the frontend) |
| `backend/explainer/pipeline.py` | Our PDF processing: the part the course grades. Keep "what we wrote vs what the library does" clear |
| `backend/explainer/storage.py` | MongoDB through pymongo |
| `backend/explainer/cutscene.py` | Cutscene MCP client (renders the video) |
| `backend/explainer/views.py`, `urls.py` | The Django JSON API |
| `tests/` | pytest. Cutscene is always faked: tests must never order a real film |
| `tools/team.py` | This workflow |
| `docs/course/course-project.pdf` | **The professor's requirements and rubric.** They win over everything in this file |
| `docs/course/poster-and-video.md` | **What the professor wants for the final video and the poster** (due the 9th). Template, design handout and his class notes sit next to it |

Rendering a real film costs money. Never start one (the Render button or `/render`) unless the person asks
for it in the chat.

## Keep usage low (everyone is on the $20 plan)
One ticket per session. Run `/clear` between tickets. Read the files the ticket names, not the whole repo.
Don't refactor outside the ticket.

## For the lead's agent
You work for Shiv. He decides what gets built and who builds it; you turn that into issues and review PRs.
- **Directive:** `python tools/team.py directive "Title" --to <logins, or empty for everyone> --body "..."`.
- **Ticket:** write the body with the template's five headings (`.github/ISSUE_TEMPLATE/ticket.md`) into a
  temporary file outside the repo, then `python tools/team.py ticket "Title" --to <login> --body-file <file>`. Keep it to
  one PR's worth of work, one hand-written class, and Folders that don't overlap another open ticket.
- **Review:** `gh pr diff N`, run `pytest`, then `gh pr review N --approve` or `--request-changes --body "..."`.
  Merge with `gh pr merge N --rebase --delete-branch`, not squash: the rubric counts each person's commits.
- `python tools/team.py status` shows PRs to review, who hasn't answered a directive, and tickets with questions.
  Close a directive once everyone has answered (`gh issue close N`).
- Before the repo is made public (the final submission asks for it), delete `docs/course/` and any secrets.
