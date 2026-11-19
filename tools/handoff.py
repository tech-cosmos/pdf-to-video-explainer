# Authors: Shivam Raj (CPE 551 group project)
# Date: November 18, 2026
# Description: Moves a ticket to the next person at set times if nobody has opened a PR for it yet; run by a
#              GitHub Action during the handoff window.
"""Hand a ticket to the next person if nobody has opened a PR for it by a set time.

The GitHub Action in .github/workflows/handoff.yml runs this every few minutes during the handoff window:

    python tools/handoff.py --ticket 7 --first juhidixit \
        --step 2026-11-18T21:30-05:00=tejasnidhankarofficial-cyber --step 2026-11-18T22:30-05:00=tech-cosmos

The ticket counts as done once it is closed or any PR says "Closes #7". Until then, after each step's time the
ticket moves to that step's person: assigned on GitHub, named on its **For:** line, and told in a comment.
Running it again does nothing new, so a late or repeated run is safe. Try it with --dry-run and --now.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone


def gh(*args, check=True):
    done = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and done.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])}: {done.stderr.strip()}")
    return done


def is_done(number):
    issue = json.loads(gh("issue", "view", str(number), "--json", "state").stdout)
    if issue["state"] != "OPEN":
        return "the ticket is closed"
    prs = json.loads(gh("pr", "list", "--state", "all", "--limit", "100", "--json", "number,body").stdout)
    for pr in prs:
        if re.search(rf"\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#{number}\b", pr["body"] or "", re.I):
            return f"PR #{pr['number']} is open for it"
    return ""


def owner_now(first, steps, now):
    """Who should have the ticket at this moment: the person of the last step whose time has passed."""
    owner = first
    for when, login in steps:
        if now >= when:
            owner = login
    return owner


def current_owner(issue):
    if issue["assignees"]:
        return issue["assignees"][0]["login"]
    match = re.search(r"^\*\*For:\*\*\s*`?([A-Za-z0-9-]+)`?", issue["body"] or "", re.M)
    return match.group(1) if match else ""


def clock(when):
    """9:30 pm, in the time zone the step was written in (the Action's own clock is UTC)."""
    return f"{when.hour % 12 or 12}:{when.minute:02d} {'pm' if when.hour >= 12 else 'am'}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ticket", type=int, required=True)
    parser.add_argument("--first", required=True, help="who has the ticket before the first step")
    parser.add_argument("--step", action="append", default=[], help="ISO-time=login, in order")
    parser.add_argument("--now", help="pretend it is this ISO time (for testing)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    steps = []
    for step in args.step:
        when, login = step.rsplit("=", 1)
        steps.append((datetime.fromisoformat(when), login))
    now = datetime.fromisoformat(args.now) if args.now else datetime.now(timezone.utc)
    chain = [args.first] + [login for _, login in steps]

    done = is_done(args.ticket)
    if done:
        print(f"#{args.ticket}: nothing to do, {done}.")
        return 0
    issue = json.loads(gh("issue", "view", str(args.ticket), "--json", "assignees,body").stdout)
    expected, current = owner_now(args.first, steps, now), current_owner(issue)
    if current == expected or (current in chain and chain.index(current) > chain.index(expected)):
        print(f"#{args.ticket}: stays with {current}.")
        return 0

    later = [(when, login) for when, login in steps if when > now]
    until = f", who has it until {clock(later[0][0])}. After that it goes to @{later[0][1]}" if later else ""
    passed = [when for when, _ in steps if when <= now]
    message = (f"{clock(passed[-1])} handoff: there is no PR for this ticket yet, so it moves from @{current} to "
               f"@{expected}{until}. Open the PR with `python tools/team.py submit` (it says `Closes #{args.ticket}`).")
    print(f"#{args.ticket}: {current} -> {expected}\n{message}")
    if args.dry_run:
        return 0

    body = re.sub(r"^\*\*For:\*\*.*$", f"**For:** `{expected}`", issue["body"], count=1, flags=re.M)
    if body == issue["body"] and "**For:**" not in body:
        body = f"**For:** `{expected}`\n\n{body}"
    gh("issue", "edit", str(args.ticket), "--body", body)
    if current and issue["assignees"]:
        gh("issue", "edit", str(args.ticket), "--remove-assignee", current, check=False)
    added = gh("issue", "edit", str(args.ticket), "--add-assignee", expected, check=False)
    if added.returncode != 0:
        message += f"\n\n(@{expected} isn't a collaborator yet, so this is on the **For:** line. Accept the repo invite.)"
    gh("issue", "comment", str(args.ticket), "--body", message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
