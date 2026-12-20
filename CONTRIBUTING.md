# Contributing

Thanks for helping. Small fixes can go straight to a pull request. For anything bigger, open an issue first so we can agree on the idea.

## Run it from source

```bash
git clone https://github.com/mmgh900/crewcall && cd crewcall
claude --plugin-dir plugins/crewcall
```

Use a throwaway company while you work, so you don't touch your real one:

```bash
export CREWCALL_HOME="$(mktemp -d)"
```

The demo is the fastest way to see a change in the meeting room: `python3 plugins/crewcall/scripts/crewcall.py demo`.

## Tests

```bash
python3 -m unittest discover -s tests     # config, hooks, meeting rules, a whole standup over HTTP
claude plugin validate plugins/crewcall
claude plugin test plugins/crewcall       # the pane
```

## What to keep

- **No dependencies.** The hooks and the room use the Python standard library and run on 3.9. Anything that needs a package is optional and has a fallback.
- **Hooks never get in the way.** Outside the configured folders they do nothing, and an error inside one must not reach the session.
- **Nothing speaks for the owner.** The room needs its key for everything, and a message between sessions is never permission.
- **Plain words.** Text that sessions or people read should be short and clear.

## Where things are

| | |
|---|---|
| `plugins/crewcall/scripts/hook.py` | All command hooks |
| `plugins/crewcall/scripts/crewlib.py` | Config, cards, files |
| `plugins/crewcall/scripts/room.py` | Meeting rules, no HTTP |
| `plugins/crewcall/scripts/room_server.py`, `room.html` | The server and the page |
| `plugins/crewcall/scripts/voices.py`, `voice_server.py` | Sound |
| `plugins/crewcall/hooks/register.tsx` | The pane |
| `plugins/crewcall/skills/` | What `/crewcall:...` does |
| `web-demo/` | The demo as one static page with no server: `python3 web-demo/build.py` writes `docs/web-demo/index.html` from `room.html` and `demo_room.py`. Rebuild after changing either; a test fails until you do |
| `plugins/crewcall/templates/` | The files a new company starts with |
