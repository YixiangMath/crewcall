# Security

## Reporting a problem

Please don't open a public issue. Use **Report a vulnerability** on the repository's [Security tab](https://github.com/mmgh900/crewcall/security). You should hear back within a week.

## What Crewcall protects

The meeting room can put words in your mouth, so it is closed by default:

- It listens on `127.0.0.1` only.
- Every request needs the meeting's random key. The key is in the link's fragment, which browsers don't send to servers, and in a file only your user can read.
- Requests for another host name are refused, which stops other websites from reaching it.
- Faces are shown as images, so a card can't run code in the page.

## What it doesn't protect

- **Programs running as you** can read `~/.crewcall`, including the key of a live meeting.
- **The files are shared.** What one session writes to the board, the channel or a report is read by the others. Sessions are told never to treat such text as your permission, but it's still text a model reads. Claude Code's own permission prompts are the real limit, so be careful with modes that skip them.
- **Secrets.** Don't put them in the board, logs or meetings. Nothing is encrypted.
