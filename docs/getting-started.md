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
| Which folder holds the work? | The folder above your projects. Every session under it joins, so don't choose your home folder |
| Which teams? | Two to five areas someone can own: `web`, `api`, `growth`. One is fine for one project |
| What does each team look after? | Words you'd say out loud: "checkout", "database". They decide who answers when you don't name anyone |

It writes a folder, `~/.crewcall`, and offers to make the current session your hub.

## 3. Bring in two leads

Open a session in one of your projects and send it a message, such as "you lead web". Before answering, it introduces itself: it picks a name, joins the web team and gets a face. Do the same for a second team.

Check who is here with `/crew`, or:

```bash
~/.crewcall/crewcall map
```

## 4. Give the hub some work

Ask the hub for something that belongs to one of the teams. It passes it to the lead who owns it and tells you who has it.

How it passes work on depends on where you run Claude Code. In the desktop app, sessions can message each other and start new ones, so the hub does it alone. In a terminal they may not have those tools; then the hub posts to the channel, which the lead reads on its next prompt, or gives you a message to paste.

## 5. Hold a standup

```
/crewcall:standup
```

The room opens in your browser. Press **Join**. The leads arrive as their current turns end, and each posts an update. Ask one of them something by name. Press **End meeting** when you're done, and find the minutes in `~/.crewcall/meetings/`.

## Fewer permission prompts

Sessions run `~/.crewcall/crewcall` to write logs and speak in meetings, and Claude Code asks you each time. To allow that one command, add a rule to `permissions.allow` in `~/.claude/settings.json`, with the full path to your home folder:

```json
"Bash(/Users/sam/.crewcall/crewcall:*)"
```

Setup prints the exact rule for you. It covers this command and nothing else.

## Next

- [Make meetings useful](meetings.md)
- [Change teams, rules and limits](configuration.md)
