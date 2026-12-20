# How it works

Crewcall is a Claude Code plugin with four parts: command hooks, skills, a pane, and a meeting room. The hooks and the room are plain Python with no packages.

## Hooks

| When | What the hook does |
|---|---|
| A session starts | For a member: gives it the board and the team map. For anyone else: nothing |
| You send a prompt | For a member: adds channel posts it hasn't seen, and any note left from its last turn. For anyone else: one line, once, saying Crewcall is here; the join command only if you asked it to join |
| A subagent starts | For a member: tells it which session it works for, so it doesn't try to join |
| A Bash command finishes | Logs commits and pushes. If a standup is live, passes on the invitation |
| A turn ends | After a long turn with nothing new in the log, writes a line from the turn's final message, and a "Waiting on" line if it ended on a question. If a lead's report is behind, leaves a note for the next prompt. During a standup, brings the session into the room |

A hook checks first that the session works under one of your folders. If not, or if something goes wrong inside the hook, it does nothing and your session carries on.

## Roles

There are three layers and no more. The **hub** takes your requests and routes them. A **lead** owns an area. An **engineer** does one piece of work. The rules they follow are in `~/.crewcall/HANDBOOK.md`, which you can change.

Names, teams and who reports to whom come from the cards in `~/.crewcall/crew`.

## The brief

`crewcall brief` reads `logs/`, `channel.md`, the Decisions and Tasks in `meetings/`, and the "Waiting on" section of every team report. It groups them by team, newest first, and keeps a mark per owner in `.state/brief.json` so the next brief starts where this one ended. A log line that starts with `Decided:` counts as a decision. A session's latest line that starts with `Waiting on <you>:` counts as waiting until it logs something else or you send that session a prompt. The hooks write such a line for the hub and leads when a long turn ends on a question.

Log stamps keep the month, day and minute, so a brief reads a stamp from a later date than today as last year's.

## The meeting room

`crewcall meeting` starts a small web server on your computer, only reachable from it, for as long as the meeting lasts.

- **Sessions** take part with a command. `room wait` gives them what was said and what is asked of them. `room say` speaks.
- **The room** decides who may speak, keeps the queue, and writes the minutes.
- **The page** shows it all, plays or speaks the lines, and sends what you say.

No model runs the meeting. The turn-taking is ordinary code, and the only intelligence in the room is your own sessions.

## What uses tokens

| | Tokens |
|---|---|
| The demo, the pane, the room itself, `crewcall brief`, log lines written by the hooks | None |
| `/crewcall:brief` | One session reads the brief's output |
| A session that hasn't joined | One line on its first prompt |
| Session start, for members | The board and the team map. Keep the board short |
| A prompt, for members | New channel posts, usually none |
| End of a long turn | Nothing, unless a log line or a lead's report is missing; then a one-line note on the next prompt |
| A standup | Each invited session reads what is said and answers, for as long as it lasts. This is the expensive one |

In one test, a two-question standup with two sessions on Haiku came to about $0.04 at API prices. Larger models and longer conversations cost more.

Turn off the parts you don't want in the [config](configuration.md).

## Privacy

Crewcall sends nothing anywhere and has no telemetry. Your sessions talk to Claude as they always do. Two things reach the internet, both only if you choose them: installing the natural voices, and [your browser's speech recognition](voice.md#talking-without-installing-anything).
