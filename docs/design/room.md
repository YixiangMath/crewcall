# The meeting room: design direction

The room is where a person sits with a handful of Claude sessions for ten minutes. Nobody has a camera, so the screen is about three things: who is talking, what they said, and what got decided. Everything else stays quiet.

References are in [references.md](references.md). Screenshots of every state are in [shots/](shots/) (the old look is in [shots/before/](shots/before/)).

## Current direction: a video call (December 2026)

People read the room faster when it looks like the call they already sit in every day, so the layout now follows the common video-call pattern (as in Google Meet), without any of its branding. The sections further down describe the earlier Dribbble-led look; where they disagree, this section wins.

- **Stage:** a dark grey page (`--page #202124`) with 16:9 tiles (`--tile #3c4043`, 12px radius) that fill it in an even grid. `fit()` picks the column count that gives the largest tile; an unfinished last row is centred.
- **Faces:** each tile shows the person's portrait large and round in the middle, the way a call shows someone with the camera off. Portraits come from the company's `photos/` folder; the demo's are in `plugins/crewcall/scripts/demo-photos/`. Without a photo a session falls back to its drawn face, and you get your initial on a coloured circle.
- **Speaking:** a 3px blue outline on the tile, a pulsing blue ring around the portrait, and a round audio-bars badge in the top-right corner. Three signals, so it never rests on colour alone.
- **Name:** bottom-left, on a translucent dark label. Unusual states (thinking, up next, has the floor, on the way) sit next to the name; "listening" is the normal state and shows nothing.
- **Bottom bar:** time and "Company · Standup" on the left; round grey buttons in the middle (talk, captions, skip) and a red pill to end; People, Chat and Notes on the right open the side card at that tab, a second press closes it. Notes shows a count, Chat a dot for unread lines.
- **Side card:** white, 16px radius, slides in from the right. Tabs at the top, close button beside them.
- **Captions:** a black translucent box centred above the bar: portrait, name, then the line.
- **Phone:** tiles two by two (an odd last tile spans the row), captions above the bar, the bar holds talk, captions, skip, chat and end. The chat opens as a full-screen sheet and stays pinned to the newest line.
- **Web demo:** `web-demo/build.py` shrinks the portraits to 256px into `web-demo/photos/` (with `sips` on a Mac) and embeds them as `data:` links, so `--check` gives the same answer on any machine.

## Principles (earlier look)

- **One accent.** Coral (`--accent`) means "this is happening now": the person speaking, your own name, the main button. Nothing else uses it.
- **Status is a chip, not a colour wash.** Listening, thinking, up next and speaking each get a small pill with a dot. You can read the room from the chips alone.
- **The conversation is the content.** Captions sit under the stage like subtitles; the chat column holds the full record. Tiles stay calm so the text wins.
- **Quiet chrome.** Thin borders (`--line`), no shadows except the speaking glow, controls grouped in one dock.
- **Same page, any size.** At phone width the people become a strip of faces and the chat takes the screen.

## Layout

### Desktop (1440 x 900)

```
┌──────────────────────────────────────────────────────────────┐
│ ◆ Paper Planes  Standup     (● Ada is running the standup)  ▣│  header 56px
├───────────────────────────────────────────┬──────────────────┤
│                                           │ Chat Notes People│
│     ┌──────┐ ┌──────┐ ┌──────┐            │                  │
│     │ You  │ │ Ada  │ │Grace │            │  messages        │
│     └──────┘ └──────┘ └──────┘            │                  │
│     ┌──────┐ ┌──────┐                     │                  │
│     │Linus │ │ Maya │                     │                  │
│     └──────┘ └──────┘                     │                  │
│   ┌───────────────────────────────────┐   │ ┌──────────────┐ │
│   │ (L) Linus                          │   │ │ Ask anyone…  │ │
│   │ Four times faster. · The slow …    │   │ └──────────────┘ │
│   └───────────────────────────────────┘   │                  │
├───────────────────────────────────────────┴──────────────────┤
│                 (Talk) (cc) (skip)   [ End ]                  │  dock 84px
└──────────────────────────────────────────────────────────────┘
```

- Header: brand mark, company name, the word "Standup" in muted grey. The phase (`#phase`) sits in the middle as a pill with a live dot. The panel toggle is on the right, where the panel is.
- Stage: tiles wrap in centred rows sized by `fit()` (16px gaps, 4:3 tiles, never wider than 440px so five people don't turn into billboards). An unfinished last row is centred.
- Captions: a card under the stage, max 760px wide, two lines at most. On desktop the space is kept when nobody talks so the tiles never jump.
- Side panel: 380px, its own surface with a 1px border and 18px radius. The top of the scrolling log fades out under the tabs.
- Dock: centred. Talk is a labelled pill because its label changes (Talk, Listening, Waiting). Captions and Skip are round icon buttons with tooltips. End is a red pill.

### Phone (390 x 844)

- Header shrinks to the company name and the phase pill.
- The stage becomes one horizontal strip of 52px faces with names under them. The speaking ring and status dot still show. It scrolls sideways if the team is large.
- Captions become a compact card under the strip, and the card goes away while nobody talks.
- The banner (voices warming up, the room closing) sits in the flow above the strip so it never covers a face.
- The panel fills the rest of the screen. Tabs and composer stay the same.
- The dock keeps icons only, End included, each 44px so they are easy to hit.

## Type

System font stack (SF Pro on a Mac, Segoe UI on Windows): the page loads nothing from outside, and the server's content policy blocks web fonts anyway.

| Size / line | Use |
|---|---|
| 12 / 16-18 | chip labels, timestamps, hints, system lines, section labels (caps, +0.06em) |
| 13 / 18-20 | names in the chat, tabs, phase pill, banner |
| 14 / 21 | chat, notes, people, composer, dock buttons |
| 15 / 22 | page default, tile names |
| 19 / 28 | captions (15 / 22 on a phone) |
| 30 / 36 | lobby and ended titles, -0.02em tracking |

Sizes are written straight into the rules; there are few enough that size tokens would add nothing.

Weights: 400 body, 550 to 560 names and buttons, 600 to 650 titles and the main button. Times use tabular figures.

## Colour

Dark is the default. A light set exists behind `data-theme="light"` on `<html>` (set `localStorage['crewcall-theme'] = 'light'` and reload); it costs only the token block.

| Token | Dark | Light | Notes |
|---|---|---|---|
| `--bg` | `#0b0c0f` | `#f6f6f4` | page |
| `--surface` | `#131418` | `#ffffff` | panel, header, dock |
| `--raised` | `#1a1b20` | `#efefec` | tiles, inputs, chips |
| `--raised-2` | `#23242a` | `#e6e6e2` | hover |
| `--line` | `rgb(255 255 255 / .07)` | `rgb(0 0 0 / .08)` | borders |
| `--text` | `#ededf0` | `#17181c` | 16.7:1 / 16.4:1 on `--bg` |
| `--muted` | `#9b9ea8` | `#5f626b` | dark 7.3:1 on `--bg`, 6.4:1 on `--raised`; light 5.6:1 and 5.3:1 |
| `--faint` | `#5c5f69` | `#a3a5ab` | icons and dividers only, never body text |
| `--accent` | `#ff8a5c` | `#b84a1c` | speaking, you, primary. 7.9:1 / 5.2:1 on `--surface` |
| `--on-accent` | `#1d0f08` | `#ffffff` | text on the accent, 8.0:1 / 5.2:1 |
| `--live` | `#5fd39a` | `#17784b` | listening. 10.0:1 / 5.3:1 on a chip |
| `--wait` | `#f0c46b` | `#8a5800` | thinking, notes. 11.4:1 / 5.9:1 on a chip |
| `--danger` | `#cf3b3a` | `#cf3a39` | End, with white text at 4.8:1 / 4.9:1 |

## Avatars

- Session faces stay pictures (`<img>`), never inline markup: the page draws a card's SVG as an image so it can't run anything.
- Tile avatar: a circle 40% of the tile height (48 to 132px) with a 1px inner ring.
- You: your photo, or your initial on a neutral gradient.
- Team members of a lead: up to seven 24px faces overlapped in the tile's top-left corner.
- Away (on the way, sent back to work): the face at 35% opacity in greyscale.

## Speaking indicator

Three signals, so it never depends on colour alone:

1. The tile border turns accent and a 4px accent glow appears around it.
2. A soft ring breathes around the avatar (2.4s, scale 1 to 1.08; off with reduced motion).
3. The status chip becomes a filled accent pill with three moving bars and the word "speaking".

Other chips: listening (green dot), thinking (amber dot that pulses), up next and has the floor (accent outline), on the way and sent back to work (grey).

## Captions

Card on `--surface` with a 1px border, 16px radius, 12px padding. A 30px face, the speaker's name in accent (12px, 600), then the line at 19 / 28, clamped to two lines. Bullets in an answer are joined with " · ". The Captions button hides the card (`.off`) and gives the stage the room.

## Side panel

- Tabs: a segmented control (36px track, 30px pills). Notes shows a count badge once something is noted.
- Chat: rows with a 28px face, name, "to Grace" in muted grey, time and kind ("said", "update") in 12px muted. Your own name is accent.
- Written updates: a raised card with the headline in 550 weight and the Done / Next / Needs labels bold.
- System lines: centred 12px muted text.
- Noted decisions and tasks: an amber-edged card so they stand out in the log.
- Notes tab: "Decisions" and "Tasks" with counts; each item is a row with a check mark (decision) or an open circle (task). Empty sections say what will appear there.
- People: face, name with the same status chip as the tile, the title underneath, and a quiet Remove button.

## Composer

A raised field with a 1px border that turns accent on focus. The send button is a 34px circle, grey while the field is empty and accent when there is text. Under the field, a 12px hint: "Enter to send, Shift+Enter for a new line". It grows to 150px, then scrolls. Text direction follows what is typed.

## States

- **Lobby:** a soft accent glow at the top of the page, the faces in an overlapped stack with a ring of page colour, the company as an eyebrow, a 30px title ("Ada, Grace, Linus and Maya are invited"), one line of help, a coral Join button and a quiet secondary button. Errors (missing key, no standup) use the same layout without buttons.
- **Banner:** a small pill at the top of the stage with an amber dot (voices warming up, the room closing, a microphone problem).
- **Empty:** before anyone speaks the caption card is empty and invisible; the chat shows a short "Updates and answers show up here" hint.
- **Mic on:** the Talk pill turns green with a thin level bar along its bottom edge.
- **Ended:** a check mark in an accent circle, "The standup is over", and where the minutes were saved in a monospace chip.

## Motion

Only three things move: the speaking ring, the speaking bars and the thinking dot. Tab and hover changes fade in 120ms. Everything stops under `prefers-reduced-motion`.

## Accessibility

- Text is at least 4.5:1 against what it sits on, in both themes (the figures in the colour table were computed, chips over a tile included). `--faint` is only used for bullets and dividers.
- Icon-only buttons keep a hidden text label, and their tooltip is the same text.
- Focus rings are 2px accent with a 2px offset.
- Tabs keep `role="tab"` and `aria-selected`; the captions button keeps `aria-pressed`.
- Right-to-left text works: logical properties throughout and `dir="auto"` on every message.
