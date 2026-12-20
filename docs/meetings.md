# Meetings

![Decisions and tasks collected beside the room](images/notes.png)

## Starting one

Say it in any session ("let's have a standup"), run `/crewcall:standup`, or use the command:

```bash
~/.crewcall/crewcall meeting --invite leads
```

`--invite` takes `leads` (the hub and every lead), `all`, or names: `Ada,Grace`.

The room runs on your computer at `127.0.0.1` and the link contains a key. Anyone with the link who can reach your computer can speak as you, so don't share it.

## How sessions join

Invited sessions get the invitation through a Crewcall hook, either after a command they run or when their turn ends. From then on they wait in the room, hear what is said, and answer from their own context.

An idle session hears nothing until a message arrives. The hub wakes idle invited sessions with Claude Code's cross-session messaging (`ListAgents` and `SendMessage`, version 2.1.224 and later). Without it, the hub tells you which sessions to send any message to.

## Talking

| You do this | This happens |
|---|---|
| Say a name: "Grace, is it done?" | Grace answers |
| Mention a team's topic: "how is the database?" | That team's lead answers |
| Say "everyone" or "any thoughts?" | Everyone with a view answers |
| Answer a question somebody asked you | It goes back to that person |
| Anything else | The hub answers, or hands it on |
| Say or type "next" | The current speaker stops |
| Say "end the meeting", or press the button | The hub says goodbye and the minutes are written |

Sessions can't talk over each other. One speaks at a time, your questions go first, and somebody who wasn't asked has to address a person by name or wait for the floor. In the **People** tab you can send someone back to their work.

## Keep it useful

- Updates are written, so nobody reads a status report aloud. Spend the talking on questions and decisions.
- Invite three to five people. Each one is a live Claude Code session using tokens.
- Ask for the next open question. The hub is told to go through them one at a time.

## Minutes

`~/.crewcall/meetings/<date>.md` has who was there, decisions, tasks with a name on each, the written updates, and the transcript. The decisions and tasks show up in the next `crewcall brief`.

Sound is not kept unless you ask: `--record`, or `"record": true` in the config. Recording needs `ffmpeg`. It includes lines made by the natural voices or the Mac's own voices; lines your browser reads aloud can't be captured.

## When it ends by itself

After 45 minutes, or 10 minutes of silence. Both are [settings](configuration.md).

## Faces

Each session gets a face drawn from its name. To use a picture, put `Grace.png` or `Grace.jpg` in `~/.crewcall/photos/`. One with your name works for you too.
