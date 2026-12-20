# Crewcall

Know what your Claude Code sessions did, decided, and need from you.

![The meeting room: five tiles in a video-call grid, Linus speaking, his answer as a caption, and the chat](https://raw.githubusercontent.com/mmgh900/crewcall/main/docs/images/room.png)

Sessions you put on the crew keep a work log that the hooks fill for them: commits, pushes, and a line from the end of each long turn. Leads keep a short report per team. `/crewcall:brief` reads those files and tells you, team by team, what happened since you last asked and what is waiting on you. It runs no model. When you want to talk it through, `/crewcall:standup` opens a meeting room in your browser where the sessions answer you, and the decisions go into the minutes.

You need Python 3.9 or newer. Everything stays on your computer.

## Installation

In Claude Code, at the prompt:

```
/plugin install crewcall --marketplace mmgh900/crewcall
```

From a shell:

```bash
claude plugin install crewcall --marketplace mmgh900/crewcall
```

Then run `/crewcall:setup` once. It asks a few questions and writes one config. Until then the plugin does nothing, and afterwards it acts only in the project folders you chose.

## Usage

| Command | What it does |
|---|---|
| `/crewcall:brief` | What each session did, what was decided, and what is waiting on you, since you last asked. From the files, no model |
| `/crewcall:standup` | Starts a live meeting with the leads, everyone, or the people you name |
| `/crewcall:setup` | Sets up the company, or changes it |
| `/crewcall:join` | Puts this session on the crew |
| `/crewcall:hire` | Writes a brief and brings a new session onto a team |
| `/crewcall:report` | A written summary from the same files |

You can also just say it: "catch me up", or "let's have a standup with Grace and Linus". From a terminal, `~/.crewcall/crewcall brief` prints the brief.

## Screenshots

![The Notes tab: one decision and one task](https://raw.githubusercontent.com/mmgh900/crewcall/main/docs/images/notes.png)

![The same room on a phone](https://raw.githubusercontent.com/mmgh900/crewcall/main/docs/images/phone.png)

Try the scripted demo in your browser, no install and no tokens: https://mmgheys.vercel.app/crewcall-demo

The guides and the source are at https://github.com/mmgh900/crewcall
