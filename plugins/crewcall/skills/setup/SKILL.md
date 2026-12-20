---
name: setup
description: Set up Crewcall, so this person's Claude Code sessions work like a small company with a hub, team leads and engineers. Use when they ask to set up, change or remove Crewcall, or when a Crewcall command says no company exists yet.
---

# Set up Crewcall

You write one small config and a folder of plain files. Everything stays on this computer.

## 1. Look first

Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/crewcall.py" doctor`.

- A company already exists: say what is set up and ask what they want to change. Settings live in `config.json` in the folder doctor names; edit that file rather than running init again.
- `python3` is missing or older than 3.9: say so and stop. Crewcall needs it.

## 2. Agree on four things

Suggest an answer to each from what you can see (the folder you're in, the repositories next to it), and ask them all in one go. Use your question tool if you have one.

1. **What should sessions call you?** Their first name is a good guess.
2. **Which folder holds the work?** Sessions opened under it can join the crew when they ask them to; sessions elsewhere never see Crewcall. It should be the folder with their projects, never their home folder. More than one is fine.
3. **Which teams?** Areas someone can own end to end, such as `web`, `api`, `growth`. Suggest one team to start with unless they clearly work on several things; they can add more later.
4. **What does each team look after?** A few words people would really say in a meeting ("checkout", "database", "newsletter"). They decide who answers when a question has no name on it. Include words in the other languages they speak.

## 3. Create it

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/crewcall.py" init --owner "Sam" --company "Paper Planes" --folder ~/code \
  --team "web:Web:page, checkout, design" --team "api:Api:database, payments"
```

Then open `BOARD.md` in the company folder and fill in Priorities and House rules from what they told you. Ask which things they always want to approve themselves; merging, releasing, spending and posting in their name are the usual ones.

## 4. Make this session the hub

If this session is under one of the folders, offer to make it the hub, the one session they talk to. It joins with the command init printed:

`~/.crewcall/crewcall join --session ${CLAUDE_SESSION_ID} --name <a short name> --team hub --role hub --task "<scope>"`

If that id didn't come through, ask them to reply "you're the hub": the Crewcall hook then puts the full command, with the id, in your context. Outside those folders, tell them to open a session in the project folder and say "you're the hub".

## 5. Tell them what happens now

A few plain sentences:

- `/crewcall:brief` (or `~/.crewcall/crewcall brief` in a terminal) tells them what the crew did, decided and needs from them since they last asked. It runs no model.
- Other sessions join only when they say so: "join the crew", "you lead web", or `/crewcall:hire` from the hub.
- `/crewcall:standup` starts a meeting, and `/crew` shows who is here.

## 6. Permission prompts, only if they want

Members' log lines are written by the hooks, which need no permission. Sessions still run `~/.crewcall/crewcall` for a manual log line, a channel post or a meeting, and Claude Code asks each time. Ask once whether they'd like to stop those prompts. Only if they say yes, show them the rule init printed, `Bash(<full path>/.crewcall/crewcall:*)`, and how to add it: run `/permissions` and add it under Allow, or put it in `permissions.allow` in `~/.claude/settings.json`. They add it themselves; never edit their settings files for them. If they say no, drop it.

## Removing it

- **Pause:** set `"folders": []` in `config.json`. The hooks go quiet everywhere.
- **Uninstall:** `claude plugin uninstall crewcall`. Their files stay in the company folder until they delete it themselves.
