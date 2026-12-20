---
name: standup
description: Start a live Crewcall standup, a meeting room in the browser where the person talks with their Claude Code sessions. Use when they ask for a standup, a meeting, a sync, a call with the team, or the Crewcall demo.
argument-hint: "[who to invite: leads, all, or names]"
---

# Start a standup

1. Work out who to invite from what they said: `leads` (the hub and every lead) unless they named people or asked for everyone. `~/.crewcall/crewcall map` shows who is here.

   If the command doesn't exist, no company is set up: offer `/crewcall:setup`, or the demo, which needs nothing: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/crewcall.py" demo`, run in the background.

2. Start it **in the background**, because it runs until the meeting ends:

   `~/.crewcall/crewcall meeting --invite leads`

   It opens the room in their browser and prints the link. The link carries the meeting's key, so give it to them and nobody else. Add `--record` only if they ask to keep the audio.

3. Wake everyone invited. Sessions that are working get the invitation by themselves, but an idle session hears nothing until a message arrives. Claude Code sessions can message each other (version 2.1.224 and later): use `ListAgents` to find each invited session by its title (the team map has the titles), then `SendMessage` each one a single line: "The standup is live. End your turn and the Crewcall hook brings you in." An idle session starts a new turn when the message arrives. If you don't have those tools, say which sessions are idle and ask them to send each one any message.

4. If you are invited too, end your turn. The hook puts you in the room.

When it's over, the minutes are in the company folder under `meetings/`. If you are the hub, give each task to the person whose name is on it and put decisions that change priorities on the board.
