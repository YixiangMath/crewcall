---
name: report
description: Say where the Crewcall crew stands, from its reports, logs and channel. Use when the person asks what's going on, what everyone did, what is waiting on them, or for a daily or weekly summary of their sessions' work.
argument-hint: "[today, this week, a team or a name]"
---

# Say where things stand

For a plain list of what happened since they last asked, `/crewcall:brief` is quicker and runs no model. This skill is for a judgement on top: what matters, and what to decide first.

Read, don't ask around. Waking every session for a status costs more than it tells you.

1. `~/.crewcall/crewcall map` for who is here, and `~/.crewcall/crewcall brief --keep` for what is new.
2. In the company folder (`~/.crewcall` unless `CREWCALL_HOME` says otherwise): every `teams/*/report.md`, the recent lines of `logs/*.md` for the period they asked about, and `channel.md`.
3. If a report is older than its team's logs, trust the logs and say the report is behind.

Then tell them, shortest first:

- **What needs them**, each as a decision they can make in one line. If nothing does, say so.
- **What got done**, by what it means to them rather than by who did it or which file changed.
- **What is moving or stuck**, and on whom.

Say only what the files show. If something is claimed as finished but you only have the person's word for it, check it (the pull request, the page) or say it isn't checked.
