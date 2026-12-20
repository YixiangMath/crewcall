---
name: hire
description: Bring a new Claude Code session onto the Crewcall crew, as a lead for a new area or an engineer for one piece of work. Use when someone asks to hire, add a teammate, start a session for a task, or when a lead has separate work worth its own session.
argument-hint: "[what the new person should do]"
---

# Hire someone

**Check it's worth a session.** A new session costs tokens and attention for as long as it lives. Hire for work that stands on its own, ends in something of its own (a branch, a document), and would be worth opening separately. For a quick search, a review or a check, use a subagent.

**Check you're the one to hire.** The hub hires leads, leads hire engineers, engineers ask their lead. No fourth layer. If the area belongs to another team, pass the request to its lead.

**Check nobody collides.** Two sessions never edit the same files at once. Give the new one its own git worktree or branch, or wait.

## Write the brief

Someone who has seen nothing should be able to start from it. Start it with the words "Join the crew as": joining is opt-in, and those words are what makes the Crewcall hook hand the new session its join command.

- who they are: a suggested name, `--team`, `--role`, `--lead`, and a short task
- the goal, and what done looks like
- what to read first: `HANDBOOK.md`, the team's report, the files that matter
- where to work, and what not to touch
- when to come back: what they decide themselves, and what they ask you

## Start the session

- If you have a tool that starts sessions, use it with the brief, in the project folder.
- If the session already exists and is idle, and you have `SendMessage`, send it the brief.
- Otherwise give the person you work for the brief as one block to paste, with the command to open a session there: `cd <folder> && claude`.

When the brief arrives, the new session's hook gives it the join command. Check with `~/.crewcall/crewcall map` that it joined, with the right lead.

## Let people go

When the work is merged or dropped: `~/.crewcall/crewcall retire <Name>`, then close the session. Their log stays.
