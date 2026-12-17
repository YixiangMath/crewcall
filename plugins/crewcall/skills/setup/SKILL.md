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
2. **Which folder holds the work?** Every Claude Code session opened under it joins the crew, so it should be the folder with their projects, never their home folder. More than one is fine.
3. **Which teams?** Two to five areas someone can own end to end, such as `web`, `api`, `growth`. Don't split finer than they work: one team is fine for one project.
4. **What does each team look after?** A few words people would really say in a meeting ("checkout", "database", "newsletter"). They decide who answers when a question has no name on it. Include words in the other languages they speak.

## 3. Create it

```
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/crewcall.py" init --owner "Sam" --company "Paper Planes" --folder ~/code \
  --team "web:Web:page, checkout, design" --team "api:Api:database, payments"
```

Then open `BOARD.md` in the company folder and fill in Priorities and House rules from what they told you. Ask which things they always want to approve themselves; merging, releasing, spending and posting in their name are the usual ones.

## 4. Make this session the hub

If this session is under one of the folders, offer to make it the hub, the one session they talk to. It joins with the command init printed:

`~/.crewcall/crewcall join --session <this session's id> --name <a short name> --team hub --role hub --task "<scope>"`

The Crewcall hook puts the session id in your context on the next prompt, so if you don't have it yet, tell them to send any message and join then. Outside those folders, tell them to open a session in the project folder and say "you're the hub".

## 5. Tell them what happens now

Three or four plain sentences: sessions in that folder introduce themselves on their next prompt, `/crew` shows who is here, `/crewcall:standup` starts a meeting, and `/crewcall:hire` adds someone. Mention that commands like `~/.crewcall/crewcall log` will ask for permission, and that allowing the rule init printed in Claude Code's permission settings stops that. That choice is theirs: don't change their permission settings for them.

## Removing it

- **Pause:** set `"folders": []` in `config.json`. The hooks go quiet everywhere.
- **Uninstall:** `claude plugin uninstall crewcall`. Their files stay in the company folder until they delete it themselves.
