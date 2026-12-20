# Changelog

## 0.2.0

- `crewcall brief` and `/crewcall:brief`: what each session did, what was decided and what is waiting on you, since your last brief, grouped by team with the newest first. It reads the files and runs no model. `--since`, `--all` and `--team` look at other windows
- Joining is opt-in. Sessions in your folders are no longer asked to join; they get one line saying Crewcall is there (`rules.joinHint`) and join when you say "join the crew", "you lead web", `/crewcall:join` or `/crewcall:hire`. Existing members carry on as before
- After a long turn, the Stop hook writes the log line itself from the turn's final message, and, for the hub and leads, a "Waiting on" line when the turn ends on a question (`rules.autoLog`). No command runs, so there is no permission prompt
- A missing log line or lead report no longer holds the turn; it becomes a note on the next prompt. `rules.logBlocking: true` restores the 0.1 behaviour
- When a standup starts, the hub wakes idle invited sessions with Claude Code's cross-session messaging (`ListAgents`, `SendMessage`)
- Setup suggests one team to start with, and offers the permission rule only if you want it
- `crewcall voice install` works again: torch is pinned to 2.15.0, because torch 2.16 removed `torch.jit.script`, which the English text front end still needs

## 0.1.0

The first release.

- Hub, leads and engineers, with a board, team map, work logs, reports and a channel
- Live standups in the browser, with minutes
- Your system's voices by default; natural voices and Whisper as an optional install on Apple silicon
- A crew pane
- `/crewcall:setup`, `/crewcall:standup`, `/crewcall:hire`, `/crewcall:report`
- A demo that needs no sessions
