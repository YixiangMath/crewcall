<p align="center"><img src="plugins/crewcall/.claude-plugin/icon.png" width="96" alt=""></p>
<h1 align="center">Crewcall</h1>
<p align="center"><b>Run your Claude Code sessions like a small company, and hold a standup with them.</b></p>
<p align="center">
  <a href="https://github.com/mmgh900/crewcall/actions/workflows/ci.yml"><img src="https://github.com/mmgh900/crewcall/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-ff8a5c" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/dependencies-none-8bd5a8" alt="No dependencies">
</p>

![The scripted demo: sessions talk in a meeting room, the person types an answer and a question, and the decision lands in the notes](docs/images/demo.gif)

When you have more than three Claude Code sessions open, you become the messenger between them. Crewcall gives them a structure instead:

- **A hub, leads and engineers.** You talk to one session. It passes work to the lead who owns the area, and leads bring in engineers.
- **One shared memory.** A board everyone reads, a work log per session, a report per team, and a channel. All plain Markdown files on your computer.
- **Live standups.** Your sessions join a meeting room in your browser. They post updates, talk to each other, and answer you when you type or speak. You get minutes with decisions and tasks.
- **A crew pane.** See who is here, what they did, and what is waiting on you.

It's one Claude Code plugin. There is no server to run, no account, no package to install.

## Try the demo

The demo is a scripted standup with a made-up company. It needs Python 3.9 or newer and nothing else. No Claude session takes part and no tokens are used.

```bash
git clone https://github.com/mmgh900/crewcall && python3 crewcall/plugins/crewcall/scripts/crewcall.py demo
```

Your browser opens the room. Ask "how fast is the database?", or answer Ada when she asks about Thursday.

## Install

**In Claude Code**, at the prompt:

```
/plugin install crewcall --marketplace mmgh900/crewcall
```

**From a shell:**

```bash
claude plugin install crewcall --marketplace mmgh900/crewcall
```

**In the desktop app:** press **+**, then **Plugins**, **Add marketplace**, enter `mmgh900/crewcall`, and add Crewcall.

## Start your company

1. Open a Claude Code session in the folder that holds your projects and run:

   ```
   /crewcall:setup
   ```

   It asks what to call you, which folder counts, and which teams you want. That session can become your hub.

2. Open more sessions in that folder as you normally would. Each one is asked to introduce itself on its first prompt: a name, a team, a lead.

3. Say what you need to the hub. When you want to talk to everyone:

   ```
   /crewcall:standup
   ```

The [getting started guide](docs/getting-started.md) walks through the first day.

## What you can ask for

| Command | What it does |
|---|---|
| `/crewcall:setup` | Sets up the company, or changes it |
| `/crewcall:standup` | Starts a live meeting with the leads, everyone, or the people you name |
| `/crewcall:hire` | Writes a brief and brings a new session onto a team |
| `/crewcall:report` | Tells you what got done and what is waiting on you, from the files |
| `/crew` | Opens the crew pane |

You can also just say it: "let's have a standup with Grace and Linus".

## Sound is optional

| | You hear them | You talk to them | To install |
|---|---|---|---|
| **Default** | Your system's own voices | Your browser's speech recognition, if it has one | Nothing |
| **Natural voices** | Kokoro, on your Mac | Whisper, on your Mac | `crewcall voice install`, about 3 GB, Apple silicon only |
| **Text only** | Captions | You type | Nothing |

If the natural voices are missing or don't start, the meeting uses your system's voices. If there are none, it uses captions. [More about voice](docs/voice.md), including what your browser does with the sound.

## How it works

```mermaid
flowchart LR
  You -->|asks| Hub
  Hub --> L1[Lead: web]
  Hub --> L2[Lead: api]
  L1 --> E1[Engineer]
  L1 --> E2[Engineer]
  L2 --> E3[Engineer]
  Hub & L1 & L2 & E1 & E2 & E3 <-->|hooks| Files[(~/.crewcall<br>board, logs, reports, channel)]
  You <-->|browser| Room((Standup))
  Hub & L1 & L2 <-->|hooks| Room
```

Claude Code hooks do the joining up. When a session starts, it gets the board and the team map. On each prompt, it gets new posts from the channel. After a long turn, it is asked for one line in its log. When a standup starts, the hook brings the invited sessions into the room, and they speak from what they already know. [How it works in detail](docs/how-it-works.md).

Outside the folders you chose, the hooks do nothing.

## Good to know

- **It costs tokens.** Every session in a standup is a live Claude Code session reading and answering. Invite the leads, not everyone, and keep it short. [What uses tokens](docs/how-it-works.md#what-uses-tokens).
- **Your permissions still apply.** Crewcall never approves anything for you, and sessions are told that a "yes" heard in a meeting or passed on by another session is not permission.
- **Idle sessions need a nudge.** A session joins a standup when its turn ends. If it's idle, send it any message. In the Claude desktop app the hub can do that for you.
- **macOS and Linux.** On Windows, use WSL. It is developed on macOS; the tests also run on Linux.

## Guides

- [Getting started](docs/getting-started.md)
- [Meetings](docs/meetings.md)
- [Voice](docs/voice.md)
- [Configuration](docs/configuration.md)
- [How it works](docs/how-it-works.md)
- [Troubleshooting](docs/troubleshooting.md)

## Uninstall

```bash
claude plugin uninstall crewcall
```

Your company's files stay in `~/.crewcall`. Delete that folder if you don't want them.

## Contributing

Bug reports, ideas and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). For security problems, see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). Crewcall is an independent project and isn't affiliated with Anthropic.
