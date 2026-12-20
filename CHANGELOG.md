# Changelog

## 0.2.0

- `crewcall voice install` works again: torch is pinned to 2.15.0, because torch 2.16 removed `torch.jit.script`, which the English text front end still needs

## 0.1.0

The first release.

- Hub, leads and engineers, with a board, team map, work logs, reports and a channel
- Live standups in the browser, with minutes
- Your system's voices by default; natural voices and Whisper as an optional install on Apple silicon
- A crew pane
- `/crewcall:setup`, `/crewcall:standup`, `/crewcall:hire`, `/crewcall:report`
- A demo that needs no sessions
