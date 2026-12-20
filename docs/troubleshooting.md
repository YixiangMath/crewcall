# Troubleshooting

Start here:

```bash
~/.crewcall/crewcall doctor
```

**`~/.crewcall/crewcall` doesn't exist.** It's written by setup, and when a session starts in one of your folders. Run `/crewcall:setup`.

**A session doesn't join.** Joining is opt-in: ask it to ("join the crew", or `/crewcall:join`). It must work under one of the `folders` in `config.json`, and the plugin must have been installed before the session started. Start a new session, or send `/reload-plugins` and then a message. `claude plugin list` shows whether Crewcall is on.

**Nobody comes to the standup.** Sessions join when their turn ends. The hub wakes idle ones with `SendMessage`, which needs Claude Code 2.1.224 or later; otherwise send each one any message. Only invited people are called, so check `--invite`.

**Sessions ask for permission all the time.** Allow the one command they use: see [Fewer permission prompts](getting-started.md#fewer-permission-prompts).

**"This link is missing its key".** Open the full link, including the part after `#`. A new meeting has a new link.

**The room closed while people were talking.** It ends after `maxMinutes` or `quietMinutes`. Change them in the [config](configuration.md).

**A session keeps being sent back to a meeting that is over.** It's sent back once to pick up the minutes. If it repeats, run `doctor`; it says whether a standup is live.

**My scripts that run `claude -p` get the Crewcall hint.** Start them with `CREWCALL_OFF=1`, or set `rules.joinHint` to `false`.

**I want it quiet for a while.** Set `"folders": []` in `config.json`, or start one session with `CREWCALL_OFF=1 claude`.

**The brief says nothing new.** It starts where your last brief ended. `crewcall brief --since 1d` or `--all` looks further back without moving the mark.

**The pane is empty.** `/crew` needs a company and at least one person who was active in the last seven days.

**Something else.** Start a session with `CREWCALL_DEBUG=1 claude`, repeat the problem, and look at `~/.crewcall/.state/errors.log`. Then [open an issue](https://github.com/mmgh900/crewcall/issues/new/choose). Logs and reports can contain private work, so check what you paste.
