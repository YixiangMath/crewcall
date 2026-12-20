# Crewcall

Know what your Claude Code sessions did, decided, and need from you.

Sessions you put on the crew keep a work log that the hooks fill for them: commits, pushes, and a line from the end of each long turn. Leads keep a short report per team. `/crewcall:brief`, or `~/.crewcall/crewcall brief` in a terminal, reads those files and tells you, team by team, what happened since you last asked and what is waiting on you. It runs no model. When you want to talk it through, `/crewcall:standup` opens a meeting room in your browser where the sessions answer you, and the decisions go into the minutes.

After installing, run `/crewcall:setup` in Claude Code. It asks a few questions and writes one config. Until then the plugin does nothing. Afterwards it acts only in the project folders you chose, and a session joins the crew only when you ask it to.

You need Python 3.9 or newer. Everything stays on your computer.

The guides, the demo and the source are at https://github.com/mmgh900/crewcall
