# Authors: Shivam Raj (CPE 551 group project)
# Date: November 18, 2026
# Description: The team workflow script: shows directives, tickets and PRs, takes a ticket, submits a PR and
#              answers directives, all through the GitHub CLI.
"""How the team works on this repo: directives and tickets are GitHub issues, and this script reads and
updates them for you (it calls the GitHub CLI, `gh`). Standard library only, so it runs anywhere.

Everyone:
    python tools/team.py status              directives for you, your tickets, your PRs
    python tools/team.py take 12             take ticket #12: assigns it to you and makes its branch
    python tools/team.py submit              run the tests, push, open the PR for the ticket you're on
    python tools/team.py done 3 "what I did" answer directive #3
Lead only:
    python tools/team.py directive "Title" --to juhidixit,tejasnidhankarofficial-cyber --body "..."
    python tools/team.py ticket "Title" --to juhidixit --body-file ticket.md
Claude Code hooks (see .claude/settings.json):
    status --hook  at session start, and  check  before every message (prints only new directives)
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

LEAD = "tech-cosmos"
TEAM = {"tech-cosmos": "Shiv", "tejasnidhankarofficial-cyber": "Tejas", "juhidixit": "Juhi"}
REPO_DIR = Path(__file__).resolve().parent.parent
HAND_SECTION = "You write by hand"
HAND_MARKER = "Hand-written by"
RECHECK_SECONDS = 30 * 60  # `check` repeats a directive you haven't answered every 30 minutes, not every message


class TeamError(Exception):
    pass


# ---- talking to git and GitHub ---------------------------------------------------------------------------

def run(*args, check=True):
    done = subprocess.run(args, cwd=REPO_DIR, capture_output=True, text=True, encoding="utf-8")
    if check and done.returncode != 0:
        raise TeamError(f"`{' '.join(args)}` failed: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def gh(*args, check=True):
    if not shutil.which("gh"):
        raise TeamError("GitHub CLI not installed. Install it (https://cli.github.com), then run `gh auth login`.")
    return run("gh", *args, check=check)


def gh_json(*args):
    return json.loads(gh(*args) or "null")


def cache_file(name):
    git_dir = Path(run("git", "rev-parse", "--git-dir"))
    return (git_dir if git_dir.is_absolute() else REPO_DIR / git_dir) / f"team-{name}.json"


def me():
    """Your GitHub login, remembered after the first call so the hooks stay fast."""
    path = cache_file("me")
    if path.exists():
        return json.loads(path.read_text())["login"]
    login = gh("api", "user", "--jq", ".login")
    path.write_text(json.dumps({"login": login}))
    return login


def name(login):
    return TEAM.get(login, login)


# ---- reading issues --------------------------------------------------------------------------------------

ISSUE_FIELDS = "number,title,assignees,comments,url,body"


def issues(label):
    return gh_json("issue", "list", "--label", label, "--state", "open", "--limit", "100", "--json", ISSUE_FIELDS)


def assignees(issue):
    return [a["login"] for a in issue["assignees"]]


def answered_by(issue):
    """Logins that replied 'Done:' on a directive."""
    return {c["author"]["login"] for c in issue["comments"] if c["body"].strip().lower().startswith("done")}


def is_for(issue, login):
    """A directive is for you when it names you, or names nobody (then it is for everyone but the lead)."""
    named = assignees(issue) or [n for n in [meant_for(issue)] if n]
    return login in named if named else login != LEAD


def open_directives_for(login):
    return [d for d in issues("directive") if is_for(d, login) and login not in answered_by(d)]


def section(body, heading):
    """The text under '## heading' in an issue body, up to the next heading."""
    match = re.search(rf"^##\s*{re.escape(heading)}\s*$(.*?)(?=^##\s|\Z)", body or "", re.M | re.S)
    text = match.group(1).strip() if match else ""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()
    return "" if text.lower() in ("", "none", "-", "n/a") else text


def meant_for(issue):
    """The login on a ticket's '**For:**' line. The lead writes it so a ticket can name someone who hasn't
    accepted the repo invite yet (GitHub can only assign collaborators); `take` then assigns it."""
    match = re.search(r"^\*\*For:\*\*\s*`?([A-Za-z0-9-]+)`?", issue.get("body") or "", re.M)
    return match.group(1) if match else ""


def slug(title):
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40].rstrip("-")


def ticket_of_branch():
    branch = run("git", "branch", "--show-current", check=False)
    match = re.match(r"(\d+)-", branch)
    return (int(match.group(1)) if match else None), branch


# ---- commands --------------------------------------------------------------------------------------------

def status(hook=False):
    login = me()
    lead = login == LEAD
    role = "the LEAD" if lead else f"a ticket taker; the lead is {LEAD} ({name(LEAD)})"
    lines = [f"# Team status: you are {login} ({name(login)}), {role}. Rules: AGENTS.md"]

    directives = open_directives_for(login)
    lines.append(f"\n## Directives for you ({len(directives)}): do these first, then "
                 "`python tools/team.py done N \"what you did\"`" if directives else "\n## Directives for you: none")
    for d in directives:
        lines.append(f"- #{d['number']} {d['title']}\n  {d['body'].strip()[:600]}")

    tickets = issues("ticket")
    mine = [t for t in tickets if login in assignees(t) or (not t["assignees"] and meant_for(t) == login)]
    lines.append(f"\n## Your tickets ({len(mine)})")
    for t in mine:
        waiting = "" if login in assignees(t) else f" (not taken yet: `python tools/team.py take {t['number']}`)"
        lines.append(f"- #{t['number']} {t['title']}{waiting}")
    if not mine:
        lines.append("- none" if lead else "- none for you yet.")
    current, branch = ticket_of_branch()
    if current:
        lines.append(f"On branch `{branch}`: working on #{current}.")

    prs = gh_json("pr", "list", "--state", "open", "--json", "number,title,author,reviewDecision,url")
    own = [p for p in prs if p["author"]["login"] == login]
    if own:
        lines.append("\n## Your open PRs")
        for p in own:
            state = {"CHANGES_REQUESTED": "CHANGES REQUESTED: read the review and fix",
                     "APPROVED": "approved, the lead merges it"}.get(p["reviewDecision"], "waiting for review")
            lines.append(f"- #{p['number']} {p['title']}: {state}")

    if lead:
        lines += lead_status(prs, tickets)
    if not hook:
        lines.append("\nCommands: status | take N | submit [--i-wrote-it] | done N \"...\"")
    print("\n".join(lines))


def lead_status(prs, tickets):
    lines = []
    review = [p for p in prs if p["author"]["login"] != LEAD and p["reviewDecision"] != "APPROVED"]
    if review:
        lines.append("\n## PRs to review")
        lines += [f"- #{p['number']} {p['title']} by {name(p['author']['login'])}" for p in review]
    for d in issues("directive"):
        named = assignees(d) or [n for n in [meant_for(d)] if n] or [login for login in TEAM if login != LEAD]
        waiting = [name(n) for n in named if n not in answered_by(d)]
        lines.append(f"- directive #{d['number']} {d['title']}: "
                     + (f"waiting on {', '.join(waiting)}" if waiting else "everyone answered, close it"))
    for t in tickets:
        if not t["assignees"]:
            who = meant_for(t)
            lines.append(f"- ticket #{t['number']} {t['title']}: "
                         + (f"for {name(who)}, not taken yet" if who else "nobody has it"))
        elif t["comments"] and t["comments"][-1]["author"]["login"] != LEAD:
            lines.append(f"- ticket #{t['number']} {t['title']}: QUESTION from "
                         f"{name(t['comments'][-1]['author']['login'])}: {t['comments'][-1]['body'][:200]}")
    return ["\n## Team"] + lines if lines else lines


def check():
    """Before every message: print directives you haven't answered, but each one only every 30 minutes."""
    login = me()
    path = cache_file("check")
    seen = json.loads(path.read_text()) if path.exists() else {}
    now = time.time()
    if now - seen.get("_last_run", 0) < 60:  # at most one GitHub call a minute
        return
    seen["_last_run"] = now
    fresh = []
    for d in open_directives_for(login):
        if now - seen.get(str(d["number"]), 0) > RECHECK_SECONDS:
            fresh.append(d)
            seen[str(d["number"])] = now
    path.write_text(json.dumps(seen))
    if fresh:
        print("NEW DIRECTIVE from the lead. Before anything else, tell the user and do it:")
        for d in fresh:
            print(f"- #{d['number']} {d['title']}\n  {d['body'].strip()[:600]}")
        print('When finished: python tools/team.py done N "what you did"')


def take(number):
    login = me()
    issue = gh_json("issue", "view", str(number), "--json", "number,title,body,assignees,labels,state")
    if issue["state"] != "OPEN":
        raise TeamError(f"#{number} is closed.")
    if "ticket" not in [label["name"] for label in issue["labels"]]:
        raise TeamError(f"#{number} isn't a ticket.")
    others = [a for a in assignees(issue) if a != login]
    if not others and meant_for(issue) not in ("", login) and login != LEAD:
        others = [meant_for(issue)]
    if others:
        raise TeamError(f"#{number} belongs to {', '.join(name(o) for o in others)}. Ask the lead.")
    if run("git", "status", "--porcelain"):
        raise TeamError("You have uncommitted changes. Commit or put them aside, then run take again.")
    gh("issue", "edit", str(number), "--add-assignee", "@me")
    branch = f"{number}-{slug(issue['title'])}"
    run("git", "fetch", "origin", "main")
    if run("git", "branch", "--list", branch):
        run("git", "switch", branch)
    else:
        run("git", "switch", "-c", branch, "origin/main")
    print(f"Ticket #{number} is yours, on branch `{branch}`.\n\n# {issue['title']}\n\n{issue['body']}")
    hand = section(issue["body"], HAND_SECTION)
    if hand:
        print(f"\nREMINDER FOR THE AGENT: the '{HAND_SECTION}' part is written by {name(login)}, not by you. "
              "Write its tests first, then help with hints only (see AGENTS.md).")


def submit(wrote_it=False):
    number, branch = ticket_of_branch()
    if not number:
        raise TeamError("You're not on a ticket branch. Run `python tools/team.py take N` first.")
    if run("git", "status", "--porcelain"):
        raise TeamError("Commit your changes first (git add + git commit), then submit.")
    print("Running the tests...")
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=REPO_DIR, capture_output=True, text=True)
    if tests.returncode != 0:
        raise TeamError("Tests fail, so no PR yet:\n" + (tests.stdout + tests.stderr)[-3000:])
    issue = gh_json("issue", "view", str(number), "--json", "title,body")
    hand = section(issue["body"], HAND_SECTION)
    run("git", "fetch", "origin", "main")
    diff = run("git", "diff", "origin/main...HEAD")
    if hand and HAND_MARKER not in diff:
        print(f"WARNING: this ticket has a hand-written part, but no '# {HAND_MARKER} <name>' comment is in your "
              "changes. Add it at the top of the class you wrote.")
    run("git", "push", "-u", "origin", branch)
    existing = gh_json("pr", "list", "--head", branch, "--state", "open", "--json", "url")
    if existing:
        print(f"Pushed. Your PR is updated: {existing[0]['url']}")
        return
    box = "x" if wrote_it else " "
    body = (f"Closes #{number}\n\n## What changed\n{run('git', 'log', '--format=- %s', 'origin/main..HEAD')}\n\n"
            f"## Hand-written part\n{hand or 'None in this ticket.'}\n\n"
            f"- [{box}] I wrote the hand-written part myself" + ("" if hand else " (n/a)") +
            "\n- [x] `pytest` passes\n")
    args = ["pr", "create", "--base", "main", "--head", branch, "--title", f"{issue['title']} (#{number})",
            "--body", body]
    if me() != LEAD:
        args += ["--reviewer", LEAD]
    print("PR opened:", gh(*args))


def done(number, text):
    gh("issue", "comment", str(number), "--body", f"Done: {text}")
    print(f"Answered directive #{number}. The lead closes it.")


def new_issue(label, title, to, body):
    if me() != LEAD:
        raise TeamError(f"Only the lead ({LEAD}) opens {label}s. Comment on your ticket to ask for one.")
    people = [login.strip() for login in (to or "").split(",") if login.strip()]
    if len(people) == 1:
        body = f"**For:** `{people[0]}`\n\n{body}"
    args = ["issue", "create", "--label", label, "--title", title, "--body", body]
    try:
        print(gh(*args, *[a for login in people for a in ("--assignee", login)]))
    except TeamError as e:
        if "could not assign" not in str(e):
            raise
        print(gh(*args))  # they haven't accepted the invite yet
        print(f"Not assigned: {', '.join(people)} must accept the repo invite first."
              + (" The **For:** line routes it meanwhile." if len(people) == 1 else
                 " It reaches every ticket taker, since it names nobody."))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("status")
    s.add_argument("--hook", action="store_true")
    sub.add_parser("check")
    sub.add_parser("take").add_argument("number", type=int)
    sub.add_parser("submit").add_argument("--i-wrote-it", action="store_true",
                                          help="only after the person confirms they wrote the hand-written part")
    d = sub.add_parser("done")
    d.add_argument("number", type=int)
    d.add_argument("text")
    for label in ("directive", "ticket"):
        p = sub.add_parser(label)
        p.add_argument("title")
        p.add_argument("--to", default="")
        p.add_argument("--body", default="")
        p.add_argument("--body-file")
    args = parser.parse_args()
    quiet = args.command == "check" or getattr(args, "hook", False)
    try:
        if args.command == "status":
            status(args.hook)
        elif args.command == "check":
            check()
        elif args.command == "take":
            take(args.number)
        elif args.command == "submit":
            submit(args.i_wrote_it)
        elif args.command == "done":
            done(args.number, args.text)
        else:
            body = Path(args.body_file).read_text(encoding="utf-8") if args.body_file else args.body
            new_issue(args.command, args.title, args.to, body)
    except TeamError as e:
        if args.command == "check":
            return 0  # never get in the way of a message
        print(f"team.py: {e}", file=sys.stdout if quiet else sys.stderr)
        return 0 if quiet else 1
    except Exception as e:  # hooks must never fail a session
        if args.command == "check":
            return 0
        if quiet:
            print(f"team.py could not reach GitHub ({type(e).__name__}). Run `python tools/team.py status` by hand.")
            return 0
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
