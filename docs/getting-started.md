# Getting started

This takes about ten minutes. You need [Claude Code](https://code.claude.com/docs) and Python 3.9 or newer (`python3 --version`).

## 1. Install the plugin

```
/plugin install crewcall --marketplace mmgh900/crewcall
```

Start a new session afterwards, so its hooks are loaded.

## 2. Set up the company

Open a session in the folder that holds your projects, for example `~/code`, and run `/crewcall:setup`. It asks four things:

| Question | A good answer |
|---|---|
| What should sessions call you? | Your first name |
| Which folder holds the work? | The folder above your projects. Sessions under it can join when you ask them to. Don't choose your home folder |
| Which teams? | Areas someone can own: `web`, `api`, `growth`. One is a fine start; add more later |
| What does each team look after? | Words you'd say out loud: "checkout", "database". They decide who answers when you don't name anyone |

It writes a folder, `~/.crewcall`, and offers to make the current session your hub.

## 3. Bring in a lead or two

Joining is opt-in. Sessions in the folder carry on as before until you ask them; each gets one line saying Crewcall is there, and nothing more.

Open a session in one of your projects and tell it, for example, "you lead web" or "join the crew". Before answering, it joins: it picks a name, joins the web team and gets a face. Do the same for a second team if you have one.

Check who is here with `/crew`, or:

```bash
~/.crewcall/crewcall map
```

## 4. Give the hub some work

Ask the hub for something that belongs to one of the teams. It passes it to the lead who owns it and tells you who has it.

Claude Code sessions can message each other (version 2.1.224 and later, in the terminal and the desktop app). The hub finds the lead with `ListAgents` and sends the work with `SendMessage`; if the lead is idle, the message starts a new turn there. With an older Claude Code, the hub posts to the channel, which the lead reads on its next prompt, or gives you a message to paste.

## 5. Catch up

Later, when you come back:

```
/crewcall:brief
```

It lists, team by team and newest first, what each session did, what was decided and what is waiting on you, since your last brief. It reads the files and runs no model. In a terminal, `~/.crewcall/crewcall brief` prints the same. `--since 3d` or `--all` looks further back.

The log lines come from the sessions' work: commits and pushes, and a line from the final message of each long turn. Leads keep "Waiting on" in their team's report.

## 6. Hold a standup

```
/crewcall:standup
```

The room opens in your browser. Press **Join**. The hub wakes the leads that are idle, the others arrive as their current turns end, and each posts an update. Ask one of them something by name. Press **End meeting** when you're done, and find the minutes in `~/.crewcall/meetings/`.

## Fewer permission prompts

Most log lines are written by the hooks, which need no permission. Sessions still run `~/.crewcall/crewcall` for a manual log line, a channel post or a meeting, and Claude Code asks you each time. If you want to allow that one command, run `/permissions` and add this rule under Allow, or add it to `permissions.allow` in `~/.claude/settings.json`, with the full path to your home folder:

```json
"Bash(/Users/sam/.crewcall/crewcall:*)"
```

Setup offers the exact rule if you want it, and leaves adding it to you. It covers this command and nothing else.

## Next

- [Make meetings useful](meetings.md)
- [Change teams, rules and limits](configuration.md)
