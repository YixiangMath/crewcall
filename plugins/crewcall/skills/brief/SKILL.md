---
name: brief
description: Catch the person up on their Crewcall crew - what each session did, what was decided, and what is waiting on them - since they last asked, straight from the files. Use when they ask to be caught up, what happened, what they missed, what is waiting on them, or for a brief.
argument-hint: "[--since 2h | --all | --team web]"
---

# Brief

Run this and show its output as it is:

`~/.crewcall/crewcall brief $ARGUMENTS`

The command reads the work logs, the channel, the minutes and each team's report. It runs no model, wakes no session and remembers when the person last asked, so the next brief starts there. Reading its output is the only cost.

- If the command doesn't exist, no company is set up here: offer `/crewcall:setup`.
- Don't rewrite, reorder or add to it unless they ask. If they want more about one item, read the file it came from (`logs/<Name>.md`, `teams/<team>/report.md` or the minutes in `meetings/`) rather than asking the session.
- Options: `--since 2h`, `3d`, `today` or a date looks further back; `--all` shows everything on file; `--team web` shows one team in full. These three leave the last-seen mark where it was.
- If they want a judgement rather than the list (what matters most, what to decide first), use `/crewcall:report`.
