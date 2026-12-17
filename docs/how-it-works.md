# How it works

Crewcall is a Claude Code plugin with four parts: command hooks, skills, a pane, and a meeting room. The hooks and the room are plain Python with no packages.

## Hooks

| When | What the hook does |
|---|---|
| A session starts | Gives it the board and the team map, and asks it to join if it has no card |
| You send a prompt | Adds channel posts it hasn't seen |
| A subagent starts | Tells it which session it works for, so it doesn't try to join |
| A Bash command finishes | Logs commits and pushes. If a standup is live, passes on the invitation |
| A turn ends | Reminds a session once if it still hasn't joined. Asks for a log line if the turn was long, and for a report from leads. During a standup, brings the session into the room |

A hook checks first that the session works under one of your folders. If not, or if something goes wrong inside the hook, it does nothing and your session carries on.

## Roles

There are three layers and no more. The **hub** takes your requests and routes them. A **lead** owns an area. An **engineer** does one piece of work. The rules they follow are in `~/.crewcall/HANDBOOK.md`, which you can change.

Names, teams and who reports to whom come from the cards in `~/.crewcall/crew`.

## The meeting room

`crewcall meeting` starts a small web server on your computer, only reachable from it, for as long as the meeting lasts.

- **Sessions** take part with a command. `room wait` gives them what was said and what is asked of them. `room say` speaks.
- **The room** decides who may speak, keeps the queue, and writes the minutes.
- **The page** shows it all, plays or speaks the lines, and sends what you say.

No model runs the meeting. The turn-taking is ordinary code, and the only intelligence in the room is your own sessions.

## What uses tokens

| | Tokens |
|---|---|
| The demo, the pane, the room itself, logs of commits | None |
| Session start | The board and the team map. Keep the board short |
| A prompt | New channel posts, usually none |
| End of a long turn | One short log line; for leads sometimes a report |
| A standup | Each invited session reads what is said and answers, for as long as it lasts. This is the expensive one |

In one test, a two-question standup with two sessions on Haiku came to about $0.04 at API prices. Larger models and longer conversations cost more.

Turn off the parts you don't want in the [config](configuration.md).

## Privacy

Crewcall sends nothing anywhere and has no telemetry. Your sessions talk to Claude as they always do. Two things reach the internet, both only if you choose them: installing the natural voices, and [your browser's speech recognition](voice.md#talking-without-installing-anything).
