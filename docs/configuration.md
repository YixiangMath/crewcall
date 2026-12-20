# Configuration

Everything is in `~/.crewcall/config.json`. Setup writes it; you can edit it at any time. Sessions pick up changes on their next prompt.

```json
{
  "version": 1,
  "company": "Paper Planes",
  "owner": { "name": "Sam", "aliases": [] },
  "folders": ["~/code"],
  "teams": [
    { "id": "web", "name": "Web", "topics": ["page", "checkout", "design"] },
    { "id": "api", "name": "Api", "topics": ["database", "payments"] }
  ],
  "rules": { "log": true, "report": true, "autoLog": true, "autoLogCommits": true, "logBlocking": false, "joinHint": true, "longTurnSeconds": 120 },
  "meeting": { "port": 47620, "voice": "auto", "language": "English", "maxMinutes": 45, "quietMinutes": 10, "record": false, "everyoneWords": [] }
}
```

| Setting | Meaning |
|---|---|
| `owner.name` | What sessions call you |
| `owner.aliases` | Other spellings of your name, for example in another script |
| `folders` | Sessions working under these folders can join the company when you ask them. An empty list pauses Crewcall |
| `teams[].id` | Lower-case, used for the folder `teams/<id>` |
| `teams[].topics` | Words that route an unaddressed question to this team in a meeting |
| `rules.log` | A long turn should leave a line in the work log |
| `rules.autoLog` | The Stop hook writes that line itself from the turn's final message, with no command and no permission prompt |
| `rules.report` | Remind leads to keep their team's `report.md` up to date |
| `rules.autoLogCommits` | Add commits and pushes to the log automatically |
| `rules.logBlocking` | `false`: a missing log line or report becomes a note on the next prompt. `true`: the turn is held until it is written, as in 0.1 |
| `rules.joinHint` | Tell a session that hasn't joined, once, that Crewcall is here. `false` says nothing until you ask it to join |
| `rules.longTurnSeconds` | How long a turn must take before it owes a log line |
| `meeting.port` | The first port to try; the next free one is used |
| `meeting.voice` | `auto`, `natural`, `system`, `browser` or `off`. See [Voice](voice.md) |
| `meeting.language` | The language sessions use in meetings |
| `meeting.maxMinutes` | The meeting ends after this long |
| `meeting.quietMinutes` | The meeting ends after this much silence |
| `meeting.record` | Keep the sound next to the minutes (needs `ffmpeg`) |
| `meeting.everyoneWords` | Extra words that mean "everyone", for example in another language |

## The files

| File | What it is | Who writes it |
|---|---|---|
| `BOARD.md` | Priorities and house rules. Every session gets it when it starts, so keep it short | The hub, and you |
| `HANDBOOK.md` | How the company works. Change it to suit you | You |
| `TEAM-MAP.md` | Who is here | Generated |
| `channel.md` | One-line posts for everyone | Everyone |
| `crew/` | One card per session | `crewcall join` |
| `logs/` | One work log per person | The hooks, and anyone by hand |
| `teams/<id>/report.md` | Where a team stands | Its lead |
| `meetings/` | Minutes | The room |
| `.state/brief.json` | When you last read the brief | `crewcall brief` |
| `photos/` | Your own pictures, optional | You |

## Environment variables

| Variable | Effect |
|---|---|
| `CREWCALL_HOME` | Use another folder instead of `~/.crewcall`, for example for a second company |
| `CREWCALL_OFF=1` | Turns the hooks off for that session |
| `CREWCALL_DEBUG=1` | Writes hook errors to `.state/errors.log` in the company folder |

## The command

`~/.crewcall/crewcall` is created when a company session starts, and follows plugin updates. `crewcall --help` lists everything.
