---
name: join
description: Put this Claude Code session on the Crewcall crew, with a name, a team and a lead. Use when the person says to join the crew, says "you lead web" or "you're the hub", or hands this session a hire brief.
argument-hint: "[name, team, role]"
---

# Join the crew

Only join when the person asked for it, in this session or in the brief they gave you. Joining is opt-in.

1. Find this session's id. The Crewcall hook puts the full join command, with the id, in your context when the person asks you to join. This session's id is also `${CLAUDE_SESSION_ID}`.
2. Look at who is here: `~/.crewcall/crewcall map`.
3. Join:

   `~/.crewcall/crewcall join --session <id> --name <one first name nobody has> --team <team> --role <hub|lead|engineer> --lead <lead's name, for an engineer> --emoji <one emoji> --task "<a few words>"`

   Be an engineer unless the person or the hub made you a lead or the hub. The command prints your session title: set it if you have a tool for that.
4. Read `~/.crewcall/HANDBOOK.md`, then carry on with what you were asked.

After joining, the Crewcall hooks give you the board when a session starts, new channel posts on each prompt, and write a log line from your final message after a long turn. To leave: `~/.crewcall/crewcall retire <Name>`.
