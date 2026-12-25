---
version: alpha
name: WritingAid Nocturne
description: >
  The look WritingAid is being rebuilt to, written 30 Nov 2026 from the
  twelve Stitch mocks in stitch_modern_dark_ui_redesign/ and their token
  file (nocturne_editorial/DESIGN.md). A dark desktop writing app (PyQt6,
  macOS and Windows): slate surfaces, one violet accent, emerald for
  "ready", mono type for figures. The app as it stood before this pass is
  in DESIGN_v2.md and stays available as the Light theme.
omitted:
  - section: motion
    reason: The app has no animation and this pass adds none.
colors:
  canvas: "#090d16"
  panel: "#0f172a"
  card: "#1e293b"
  elevated: "#334155"
  border-subtle: "#1e293b"
  border: "#334155"
  border-strong: "#475569"
  border-field: "#64748b"
  text: "#f8fafc"
  text-body: "#cbd5e1"
  text-soft: "#94a3b8"
  text-faint: "#7c8aa0"
  text-disabled: "#64748b"
  primary: "#8b5cf6"
  primary-fill: "#7c3aed"
  primary-fill-hover: "#6d28d9"
  primary-text: "#a78bfa"
  primary-tint: "rgba(139, 92, 246, 0.12)"
  on-primary: "#ffffff"
  success: "#10b981"
  success-text: "#34d399"
  success-tint: "rgba(16, 185, 129, 0.12)"
  warning: "#f59e0b"
  warning-text: "#fbbf24"
  warning-tint: "rgba(245, 158, 11, 0.12)"
  error: "#f43f5e"
  error-text: "#fb7185"
  error-fill-hover: "#e11d48"
  error-tint: "rgba(244, 63, 94, 0.10)"
  info: "#38bdf8"
  info-tint: "rgba(56, 189, 248, 0.12)"
  page: "#0f172a"
  page-text: "#f8fafc"
  diff-added: "rgba(16, 185, 129, 0.18)"
  diff-removed: "rgba(244, 63, 94, 0.18)"
  flag-spelling: "#f43f5e"
  flag-grammar: "#10b981"
  flag-overused-word: "#38bdf8"
  flag-repeated-phrase: "#c084fc"
  flag-style: "#fbbf24"
  flag-passive: "#fb923c"
  flag-adverbs: "#fbbf24"
  flag-weak-intensifiers: "#facc15"
  flag-wordy: "#10b981"
  flag-cliches: "#e879f9"
  flag-repeated-starts: "#22d3ee"
  flag-echoes: "#2dd4bf"
  flag-style-sheet: "#f472b6"
  wash-long-sentence: "rgba(56, 189, 248, 0.12)"
  wash-hard-to-read: "rgba(244, 63, 94, 0.12)"
  wash-sticky: "rgba(245, 158, 11, 0.12)"
  stage-structure: "#8b5cf6"
  stage-scene: "#06b6d4"
  stage-line: "#f59e0b"
  stage-copyedit: "#10b981"
  stage-proof: "#f43f5e"
  score-ready: "#10b981"
  score-needs-work: "#f59e0b"
  score-problem: "#f43f5e"
  score-not-counted: "#475569"
typography:
  screen-title:
    fontFamily: Plus Jakarta Sans
    fontSize: 22px
    fontWeight: 700
    letterSpacing: -0.02em
  subheading:
    fontFamily: Plus Jakarta Sans
    fontSize: 16px
    fontWeight: 600
  group-title:
    fontFamily: Plus Jakarta Sans
    fontSize: 14px
    fontWeight: 600
  tab:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: 500
  inner-tab:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: 500
  body:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: 400
  button:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: 500
  hint:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: 400
  button-small:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: 500
  eyebrow:
    fontFamily: JetBrains Mono
    fontSize: 10px
    fontWeight: 500
    letterSpacing: 0.08em
  metric:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: 500
    letterSpacing: 0.03em
  chip:
    fontFamily: JetBrains Mono
    fontSize: 10px
    fontWeight: 500
  manuscript:
    fontFamily: the writer's choice
    fontSize: the writer's choice
    lineHeight: 1.75
rounded:
  sm: 4px
  md: 6px
  lg: 8px
  xl: 12px
spacing:
  gap: 6px
  panel: 8px
  card: 12px
  dialog: 12px
  group: 16px
  toolbar: 8px
components:
  button-primary:
    backgroundColor: "{colors.primary-fill}"
    textColor: "{colors.on-primary}"
    typography: "{typography.button}"
    rounded: "{rounded.md}"
    padding: 8px 16px
    height: 28px
  button-primary-hover:
    backgroundColor: "{colors.primary-fill-hover}"
  button-primary-disabled:
    backgroundColor: "{colors.elevated}"
    textColor: "{colors.text-disabled}"
  button-plain:
    backgroundColor: transparent
    borderColor: "{colors.border}"
    textColor: "{colors.text}"
    typography: "{typography.button}"
    rounded: "{rounded.md}"
    padding: 7px 15px
    height: 28px
  button-plain-hover:
    backgroundColor: "{colors.card}"
    borderColor: "{colors.border-strong}"
  button-plain-checked:
    backgroundColor: "{colors.primary-tint}"
    borderColor: "{colors.primary}"
    textColor: "{colors.text}"
  button-plain-small:
    backgroundColor: transparent
    borderColor: "{colors.border}"
    textColor: "{colors.text-body}"
    typography: "{typography.button-small}"
    rounded: "{rounded.sm}"
    padding: 3px 8px
  button-remove:
    backgroundColor: "{colors.error-tint}"
    borderColor: "{colors.error}"
    textColor: "{colors.error-text}"
    typography: "{typography.button}"
    rounded: "{rounded.md}"
    padding: 6px 14px
  button-remove-hover:
    backgroundColor: "{colors.error-fill-hover}"
    textColor: "{colors.on-primary}"
  input:
    backgroundColor: "{colors.panel}"
    borderColor: "{colors.border-field}"
    textColor: "{colors.text}"
    placeholderColor: "{colors.text-faint}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: 8px 12px
  input-focus:
    borderColor: "{colors.primary}"
  card:
    backgroundColor: "{colors.card}"
    borderColor: "{colors.border}"
    textColor: "{colors.text-body}"
    rounded: "{rounded.lg}"
    padding: 12px
  list-row-selected:
    backgroundColor: "{colors.primary-fill}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.md}"
    padding: 8px 12px
  list-row-hover:
    backgroundColor: "{colors.card}"
  tab-selected:
    textColor: "{colors.text}"
    underlineColor: "{colors.primary}"
    underlineWidth: 2px
    typography: "{typography.tab}"
    padding: 10px 16px
  tab-unselected:
    textColor: "{colors.text-soft}"
  segmented:
    backgroundColor: "{colors.canvas}"
    rounded: "{rounded.md}"
    padding: 2px
  segmented-selected:
    backgroundColor: "{colors.card}"
    textColor: "{colors.text}"
    rounded: "{rounded.sm}"
  section-bar:
    backgroundColor: "{colors.card}"
    textColor: "{colors.text}"
    typography: "{typography.eyebrow}"
    rounded: "{rounded.lg}"
  status-chip:
    textColor: the colour of what it names
    backgroundColor: that colour at 12%
    borderColor: that colour
    typography: "{typography.chip}"
    rounded: "{rounded.sm}"
    padding: 1px 6px
  tooltip:
    backgroundColor: "{colors.elevated}"
    borderColor: "{colors.border-strong}"
    textColor: "{colors.text}"
    typography: "{typography.hint}"
    rounded: "{rounded.sm}"
    padding: 4px 8px
  menu:
    backgroundColor: "{colors.card}"
    borderColor: "{colors.border-strong}"
    rounded: "{rounded.lg}"
  menu-item-selected:
    backgroundColor: "{colors.elevated}"
    textColor: "{colors.text}"
    rounded: "{rounded.sm}"
    padding: 8px 24px 8px 12px
---

# WritingAid Nocturne

This file describes the look the app **is being rebuilt to**. It replaces
[DESIGN_v2.md](DESIGN_v2.md), which described the light app as it stood on
30 Nov 2026 and is still the record of the Light theme. The architecture
document that used to be called DESIGN.md is [DESIGN_v1.md](DESIGN_v1.md).

- **Where it comes from:** the twelve mocks in
  [stitch_modern_dark_ui_redesign/](stitch_modern_dark_ui_redesign/) and
  their token file,
  [nocturne_editorial/DESIGN.md](stitch_modern_dark_ui_redesign/nocturne_editorial/DESIGN.md).
- **How it gets built:** phase N of the plan, thirteen pieces in four
  phases ([Implementation phases](#implementation-phases) below;
  [the plan](../publishing/README.md#what-is-left-to-build-no-server-needed)).
- **How it is checked:** [the checklist](../publishing/checklist.md).

## Overview

A writer's desk at night. Deep slate surfaces, thin borders that are only a
little lighter than what they sit on, one violet accent that marks where
you are and the one thing to do next, and emerald for anything that is
ready. Figures (word counts, grades, times, how many) are set in a
monospaced face so they read as instruments. The words of the manuscript
are the brightest thing on screen.

**The mocks give the look and the arrangement, not the feature list.**
The aim is to get as close to how the mocks look and feel as the app can,
without building anything new.
Stitch drew them from pictures of the app and filled the gaps with things
the app does not have. This pass takes three things from them:

- **the look:** colours, type, shapes and parts;
- **the placement of boxes:** where each card, list, picture and button
  sits on its screen ([Screen layouts](#screen-layouts));
- **the art:** pictures the project already holds (a character's
  portrait, a place's picture, a map, generated images, a video's frames)
  shown where the mocks show art ([Art](#art)).

It does not take a control, a screen or a line of text the app does not
already have. A box in a mock that has nothing of the app's to hold is
left out, and the boxes around it close up. What was left out, screen by
screen, is in [Screens](#screens).

**What stays from the agreed direction** (`docs/publishing/look-and-feel.md`):

- Three roles, three places: the scorecard says *where*, the Companion says
  *what next*, the Improve window says *how*.
- One coloured main button per screen. Everything else is plain.
- One colour per kind of problem, everywhere.
- An empty state says what to do next, in one line.
- Nothing on screen the writer does not need at that moment.

**Hard limits this design keeps:**

- **A desktop window.** Every screen fits **1024 × 600** and holds up at
  **150% text scaling**; it is also checked at 1440 × 900 and 2560 × 1440.
  The mocks are drawn at 1100 to 1600 wide and scroll like web pages; where
  a mock does not fit, the 1024 × 600 arrangement in this file wins.
- **No tabs above the screens** (decision 41, phase E, 19 Dec; two lines of
  tabs before it, decision 37). The list at the left is the way to every
  screen: the project's (Characters · World, with Timeline and Encyclopedia
  under it · Prose Profile · Visuals) under its card, the open subproject's
  (Plot · Revise · Publish · Studio) under its row, above its parts. Write is
  the subproject's row and its parts. In a Video series the Studio's row is
  first (B.3, decision 39). No new screens. **The mocks draw tabs here; the
  app differs from them at the writer's request.**
- **No new features.** The writer, 30 Nov: "we don't need to build any
  new features. we want to get close to the look and feel". A box a mock
  shows for something the app does not have is left out, and the boxes
  around it close up.
- **No feature is removed,** no control is added, and no count rises above
  `docs/publishing/screens_baseline.json`. An older way in stays. A box
  may move to a new place **on its own screen**; nothing moves to another
  screen, and a keyboard shortcut or menu entry that reached it still
  does.
- **No words change.** Labels, titles, menu entries and tooltips read as
  they do today. Words still follow the kind of project.
- **No icon-only buttons.** A button has words; an icon may sit before them.
- **Two themes, one set of names.** Nocturne (dark) and Light (today's
  look, unchanged). A screen names a token; it never writes a colour value.
- **Built in Qt style sheets.** Flat fills, 1 px borders and rounded
  corners. No glow, no blur, no animated transitions. A soft drop shadow is
  allowed only under things that float (menus, the hover card, dialogs).

## Colors

The token file lists two palettes: a Material one (`surface #0f131c`,
`primary #d0bcff`) and a slate one (`surface-canvas #090d16`,
`accent-electric-violet #8b5cf6`). Its own text and all twelve mocks use
the slate one, so that is the palette here. The Material names are not used.

**Surfaces, darkest to lightest.** Depth is shown by stepping up one level,
never by a shadow.

| Token | Value | Used for |
|---|---|---|
| `canvas` | #090d16 | The window behind everything; the well of a segmented control |
| `panel` | #0f172a | The chapters list, the side panel, the ribbon, text fields, the manuscript page |
| `card` | #1e293b | Cards, section bars, menus, the hover card, a hovered row |
| `elevated` | #334155 | Tooltips, the selected menu item, a pressed plain button |

**Borders.** `border-subtle` #1e293b between docked panels; `border`
#334155 around cards and plain buttons; `border-strong` #475569 on hover
and around anything that floats; `border-field` #64748b around text
fields, tick boxes and switches, which need an edge you can find (3.1 : 1
on a card).

**Text.** Measured contrast against the surface it sits on:

| Token | Value | On `panel` | On `card` | Used for |
|---|---|---|---|---|
| `text` | #f8fafc | 17.1 | 14.0 | Titles, the selected tab, button words, the manuscript |
| `text-body` | #cbd5e1 | 12.0 | 9.9 | Body text on cards and in panels |
| `text-soft` | #94a3b8 | 7.0 | 5.7 | Hints, unselected tabs, supporting lines, empty states |
| `text-faint` | #7c8aa0 | 5.1 | 4.2 | Placeholder text inside a field (fields sit on `panel`) |
| `text-disabled` | #64748b | 3.8 | 3.1 | Disabled controls only |

The mocks use #64748b for unselected tabs, placeholders and small notes. It
is under 4.5 : 1 on every surface, so here it is kept for disabled controls
and `text-soft` does those jobs. Nothing but `text` and `text-body` is
written on `elevated`.

**Violet, the one accent.** Three values, because one cannot do every job:

| Token | Value | Used for | Why |
|---|---|---|---|
| `primary` | #8b5cf6 | Lines: the selected tab's underline, the focus border, the bar beside a selected card, a ticked box | 4.2 : 1 on `panel`; enough for a line, not for small text |
| `primary-fill` | #7c3aed | Fills under white words: the main button, the selected row | White on #8b5cf6 is 4.2 : 1; on #7c3aed it is 5.7 : 1 |
| `primary-text` | #a78bfa | Violet words on a dark surface: links, an eyebrow label, a count | 6.6 : 1 on `panel`, 5.4 : 1 on `card` |

`primary-tint` (violet at 12%) fills a pressed or switched-on plain button
and a violet chip.

**Meaning.** Emerald = ready, saved, verified, on target. Amber = needs
work, waiting. Rose = a problem, and anything that deletes. Sky = plain
information. Each has a line value (`success`, `warning`, `error`,
`info`), a lighter value for words where the line value is too dark
(`success-text` #34d399, `warning-text` #fbbf24, `error-text` #fb7185) and
a tint for the fill of a chip or a soft notice. Rose words on a card use
`error-text`: #f43f5e on `card` is 4.0 : 1.

**Problem colours.** The underline in the text, the hover card's heading,
chips and the scorecard all use the same one. The token file gives five;
the app has thirteen kinds, so the other eight are the same hue as today,
lightened for a dark page. Repeated phrases move from violet to purple and
clichés to fuchsia, so neither is mistaken for the accent.

| Problem | Light (today) | Nocturne |
|---|---|---|
| Spelling | #dc2626 | #f43f5e rose |
| Grammar | #16a34a | #10b981 emerald |
| Overused word | #2563eb | #38bdf8 sky |
| Repeated phrase | #7c3aed | #c084fc purple |
| Style (general) | #d97706 | #fbbf24 amber |
| Passive voice | #ea580c | #fb923c orange |
| Adverbs | #d97706 | #fbbf24 amber |
| Weak intensifiers | #ca8a04 | #facc15 yellow |
| Wordy phrases | #16a34a | #10b981 emerald |
| Clichés | #9333ea | #e879f9 fuchsia |
| Repeated sentence starts | #0284c7 | #22d3ee cyan |
| Echoes | #0d9488 | #2dd4bf teal |
| Your style sheet | #be185d | #f472b6 pink |
| Whole-sentence flags (long, hard to read, sticky) | #dbeafe, #fee2e2, #fef3c7 | sky, rose and amber at 12% |

Every Nocturne problem colour is at least 4.8 : 1 on the page, well over
the 3 : 1 an underline needs. As words on a card (the hover card's
heading, a chip) all are 5.5 : 1 or better except Spelling's rose, which is
4.0 : 1 there; Spelling's words use `error-text` #fb7185 (5.4 : 1).

**Stage colours** (Structure › Scene › Line › Copyedit › Proof): violet
#8b5cf6, cyan #06b6d4, amber #f59e0b, emerald #10b981, rose #f43f5e.

**Scorecard cells:** emerald = ready, amber = needs work, rose = problem,
slate #475569 = needs a model or could not check (not counted). A cell is
a small chip (the colour at 12% with a 1 px border in the colour), not a
fully filled square; an empty cell is a dash in `text-disabled`.

**Changes shown in a rewrite:** added text on emerald at 18%, removed text
struck through on rose at 18%.

**Light theme.** Every token above has a Light value: the palette in
[DESIGN_v2.md](DESIGN_v2.md), unchanged. Light keeps today's fonts, shapes
and parts as well as its colours, so choosing it gives the app exactly as
it was before this pass.

**Where the tokens live (built in N.1).** Both tables are in
`src/ui/theme.py`, under the same keys. The 48 colour names screens have
always used (`COLORS['surface']`, `COLORS['ink']` …) are kept and take, in
Nocturne, the value that does the same job; the table of which is which is
in that module's docstring.

**Tints and washes are stored as solid colours.** The tokens above written
as a colour at 10–18% (`primary-tint`, the `-tint`s, the washes, the diff
colours) are kept in the table as the solid colour they make on the
surface they usually sit on: tints and chips on a card (`primary-tint`
#2b2f51, `success-tint` #1c3a43, `warning-tint` #383735, `error-tint`
#332b3e, `info-tint` #213b52), washes and the diff colours on the page
(`wash-long-sentence` #142b43, `wash-hard-to-read` #2a1c30, `wash-sticky`
#2b2726, `diff-added` #0f343a, `diff-removed` #381e33). Painted widgets
read colours through `QColor`, which cannot read `rgba(…)`. Where one sits
on a different surface the shift is slight; a piece that needs the true
blend there adds a token.

## Typography

Three families, bundled with the app (all under the SIL Open Font License)
so macOS and Windows draw the same thing. If a family fails to load, the
system font stands in.

- **Plus Jakarta Sans** for titles: screen titles, subheadings, card and
  group titles.
- **Inter** for everything you read or press: tabs, buttons, fields, lists,
  hints.
- **JetBrains Mono** for figures and small labels: word counts, grades,
  times, "3 active", "2 ch", the status line, chips, and the small
  capitals above a group ("NEXT FIXES", "WHERE YOU LEFT OFF").
- **The manuscript** keeps the writer's own font and size from the Home
  ribbon. Nocturne does not change either. Lines are set at 1.75 times the
  font size where the editor allows it.

**Two sets of sizes.** The front matter above gives the compact set. The
mocks are drawn larger, and the writer wants the app as close to them as
it can get, so there are two sets and the app picks one when it opens:

| Role | Compact | Large (the mocks') |
|---|---|---|
| Screen title | 22 px | 30 px |
| Subheading | 16 px | 20 px |
| Group and card titles | 14 px | 16 px |
| Main tabs | 14 px | 15 px |
| Inner tabs, body, buttons | 13 px | 14 px |
| Hints | 12 px | 12 px |
| Small buttons | 11 px | 12 px |
| Chips, small capitals, figures | 10–11 px | 11 px |

- **Large** is used when the app opens on a screen at least 1440 px wide
  and 900 px tall, at ordinary scaling. It is what the mocks show.
- **Compact** is used on a smaller screen and whenever text scaling is
  above 100%. It is the app's sizes of today, so every screen still fits
  1024 × 600 and holds at 150%.
- The set is chosen once, at start, with the theme; it does not change
  while a window is being resized. Spacing follows it: in Large the gaps
  are 8, 12, 16 and 20 px in place of 6, 8, 12 and 16.
- Light always uses today's sizes.
- **How the screen is read (built in N.2).** The main screen's size in the
  units Qt lays out in, before any window opens: on macOS its size in
  points (a Retina display's own doubling is not "scaling"); on Windows
  its size after the display's scaling, with Settings ▸ Accessibility ▸
  Text size above 100% meaning Compact. `WRITINGAID_SCALE` overrides it.
  The spacing built so far is 8, 12 and 16 (`GAP`, `PANEL_MARGIN`,
  `DIALOG_MARGIN`); 20 has no constant yet.
- **A width written to hold words** (a button's fixed width, a dialog's
  least width) grows with the body text in Large (`fonts.widen`), so the
  wider face never cuts a word.

**Two sizes of tab, not three:** main tabs one size; every inner tab row
(the side panel, Plot's and Revise's screens) one size smaller. Since
phase E no main tabs are drawn. All
tabs use the same 2 px underline.

**Small capitals** are set in capitals by the font (not by rewriting the
text), so the words still follow the kind of project and read correctly to
a screen reader.

Some mocks show titles in a serif face (Prose Profile, Attributions,
Settings, the Studio screens). That is a font failing to load in the mock,
not a second title style. Titles are Plus Jakarta Sans everywhere.

Nothing that holds text has a fixed height.

## Layout

**Spacing** stays on the app's grid: 6 px between controls, 8 px inside
side panels, 12 px inside cards and dialogs, 16 px inside group boxes.
Buttons and fields are at least 28 px tall.

**The window, top to bottom:** the system's own title bar and menu bar
(File, Edit, View, Review, Export, Help); the main toolbar; the list, the
screen and the side panel side by side; the status line.

**The frame** (phase E, decision 41: one list, one page, one panel). The
list and the panel are beside every screen, in both themes, at every width,
and each can be closed. Where a mock shows a row of tabs above the screens,
the ribbon's five tabs or four tabs of other names on the panel, this is
what the app has instead. The mocks draw the menus inside a custom title
bar. That is not taken: on macOS the menu bar belongs to the system, and a
hand-drawn title bar loses window snapping and full-screen behaviour.

1. **The list** (240 px at first, about 165 at the least). The project's
   title card: PROJECT in small capitals with **Screens ▾** and **‹ List**
   on its line, its size in mono. Prev / Next. The tree, with one root, the
   project's own row, which has no arrow and is always open (E.13, 19 Dec:
   the project is the top of the hierarchy). Under it the project's screens,
   one row each with the theme's line icon (Timeline and Encyclopedia under
   World, which folds); Screens ▾ opens and closes them (closed at first in
   a window under 700 px tall). Then one row per subproject, each with its
   word count right-aligned in mono and a kind chip (on a novella always, on
   the others only when the project mixes kinds); the open subproject's row
   with a 3 px violet bar at its left, its screens first under it and then
   its parts; "＋ New subproject…" as the last row. A first manuscript with
   nothing in it has no row beside other subprojects; the project's row
   stands for it. Then add
   and move buttons, the daily goal (a quiet link, **Set a daily target…**,
   until there is one) and **Find anything…** with its keys at the foot.
   One row is filled violet: the screen in front, or on Write the open part.
   With another screen in front the open part has a 6 px violet dot. A
   screen in its own window keeps its row, with "in its own window" after
   its name where there is room. Right-click a row: its own window.
   Closed, the list leaves a strip 50 px wide with **List ›**.
2. **The screen.** On Write: **one line of tools**, then the page. The line
   has the font, its size, B, I, U, the style and ✨ Improve, then **Review ▾
   · Insert ▾ · Draft ▾ · Tests ▾**; it never wraps. Too narrow, the four
   fold into **More ▾**, then the font and its size, then the style and
   Improve. The status line is one quiet text, "67 words · 84,210 in all";
   a click opens the reading figures beside it.
3. **The side panel** (340 to 420 px on a wide window; today's share of the
   width otherwise), four tabs: **Preview · Planner · Feedback · Chat**. The
   Companion is inside Feedback, under a small heading of its own; a section
   with nothing in it is shut. The chat's head has one button, More ▾.

**Room.** Where the list, a screen and the panel do not fit together (in
Nocturne at 1024 px), opening one of the two closes the other.

**The Preview's sheet.** The page as its export will look, on the panel's
ground: a sheet in the page's token colour (white in both themes) with a
thin border and no picture of a device round it, its words never under 10 px;
over it "Show as:" with its chooser and Export…, under it the page's number
in `text-soft`. E-book and the other looks with no pages are one column.

**The page.** A white sheet with 12 px corners on the dark `canvas`: in
Nocturne the page is **white with black text** (the writer's choice, 1
December 2026, question c), and everything drawn on it (flag underlines
and their washes, the sentence washes, the "found it" highlight, the
annotation margin, which sits inside the sheet) uses its paper colours,
the Light values. The window, the ribbon and the side panel around it are
dark. Light's page has the same rounded corners (the writer, 1 December:
"lights pages should be rounded as well"), the one change to Light this
pass makes on purpose. The text column is at most 720 px wide and centred,
so a line never runs the width of a large monitor.

**A screen's heading** (Story, Revise, Publish, Studio): the title in Plus
Jakarta Sans with the screen's actions on the same row at the right, main
button last. The one-line description under the title is shown when the
window is 900 px tall or more, and is the title's tooltip below that.

**List and detail** (Characters, World, Publishing): the list at the left
as a card of rows, Add (the main button) and Remove under it; the chosen
item at the right as a column of cards, each with its title at the left and
a mono small-capitals note at the right.

**Two columns that become one.** Mocks that set two or three cards side by
side (the Critique's scope, reports and model; Visuals' settings and
preview; Prose Profile) stack them in one scrolling column below 1200 px
wide.

**Narrow rows:** details wrap, titles shorten with "…", buttons switch to
shorter words before they wrap.

**Dialogs** scroll their content and keep their buttons in a bar below the
scroll area, main button last.

## Elevation & Depth

Depth is one step up the surface scale and a 1 px border.

| Level | Surface | Border | Examples |
|---|---|---|---|
| 0 | `canvas` | none | The window |
| 1 | `panel` | `border-subtle` on the inner edge | Chapters list, side panel, ribbon, the page |
| 2 | `card` | `border`; `border-strong` on hover | Cards, section bars, fields' pop-up lists |
| 3 | `card` | `border-strong`, with a soft shadow | Menus, the hover card, dialogs |

**No drawn shadow (tried in N.3).** A menu, a hover card or a dialog is
a window of its own, and Qt's drop-shadow effect cannot draw outside a
window's edge: the shadow did not show, and with the effect on, the menu
lost its 1 px edge. Level 3 is the `card` fill with the `border-strong`
edge; macOS draws its own shadow under menus.

**Selected and focused.** The mocks show a violet glow. Here: a selected
card has a 1 px `primary` border and a 3 px `primary` bar on its left
edge; a focused field or the focused page has a 1 px `primary` border
(2 px in Light, as today). No glow, no offset ring.

## Shapes

Rounded rectangles: 4 px for chips, small buttons and menu items; 6 px for
buttons, fields and list rows; 8 px for cards, menus, the hover card and
tooltips; 12 px for the page, dialogs and the largest cards. Borders are
1 px. Tabs have no box: the selected tab is `text` over a 2 px `primary`
underline. The token file's larger radii (16 px, 24 px) are not used.

## Voice & Content Strategy

Unchanged from [DESIGN_v2.md](DESIGN_v2.md). In short:

- Plain sentences. Name things as they appear on screen.
- Words follow the kind of project. Never fix "chapter", "novella",
  "manuscript" or "book" into a layout another kind will see.
- A model's judgement is shown as the model's, and as a note, not a flag.
- Every feature works with no model, and says so in place.
- Deleting asks first.

**Icons.** The mocks replace emoji with line icons: Material Symbols
Outlined, regular weight, unfilled, used 552 times across the twelve
mocks. The writer agreed to that on 30 November (question h), and on 1
December asked for it in **both themes** ("the icons should carry across
both styles"). Each emoji becomes one line icon before the same words,
drawn in the colour of the words, the same glyph the mocks use for the
same job (`auto_awesome` for Improve and the Companion, `add`,
`menu_book`, `group`, `public`, `settings`, `flag`, `check_circle`,
`expand_more`, `edit`, `search`, `close` …). An icon never stands alone:
a button still has words.

*How it is drawn (N.12, 1 Dec):* the emoji stay in the words; a bundled
font, "WritingAid Icons" (`assets/icons/`, built by
`scripts/build_icon_font.py`), draws each one as its Material glyph, and
the style sheet lists that font after every text family. The table of
emoji and glyphs is `src/ui/icons.py`'s `MAP`. Icons are 1.4 times the
text, as the mocks (the writer's answer, 1 Dec), and rows keep their height. Typographic signs
(→ ▸ ▾ ✓ ✕ ● ★ ☐ ⌘) stay text; the coloured status circles stay in
colour; emoji on the page stay as the writer typed them. A new emoji in
a label needs a line in `MAP` and a rebuild of the font.

**The mocks' invented text is not used.** "Cloud Saved", "encrypted
vault", "Canon Sync Active", "Hardware Acceleration", "Zero Telemetry",
"USCO compliant", "Live Vector v4.2" and the like describe things the app
does not do. A screen states only what is true.

## Components

- **Main button.** `primary-fill`, white words, 6 px corners. One per
  screen ("Find the next fixes", "Run Critique", "Add", "✔ Accept",
  "Send", "Create"). In a side panel it may run the panel's full width.
- **Plain button.** No fill, 1 px `border`, `text` words. Hover: `card`
  fill and `border-strong`. Pressed or switched on: `primary-tint` fill and
  a `primary` border. The small version (11 px, 4 px corners) is used in
  panels and ribbons. A button that opens a menu ends with ▾.
- **Remove button.** `error-tint` fill, `error` border, `error-text`
  words. Hover: solid #e11d48 with white words. Used for a delete or for
  stopping a paid run.
- **Text field, drop-down, number box.** `panel` fill, 1 px
  `border-field`, 6 px corners; `primary` border on focus; placeholder in
  `text-faint`.
- **Tick box and switch.** `border-field` outline when off; `primary-fill`
  with a white tick or knob when on.
- **Tabs.** Words only, 2 px `primary` underline under the selected one,
  `text-soft` for the rest. A group with one screen shows no inner tab
  row.
- **Segmented control.** For a choice of two to four views of the same
  thing ("This chapter · Whole book · Results"): a `canvas` well with the
  chosen segment raised to `card`. It replaces the tab row those views use
  today; the choices and their order do not change.
- **List.** Rows 8 × 12 px; hover `card`; the selected row `primary-fill`
  with white words. A count or a size at the right of a row is mono.
- **Collapsible section.** A card. Its bar holds the ▸/▾ arrow, the title
  in mono small capitals and an optional count. Open and shut look the
  same but for the arrow. *As built (N.3):* the count stays after the
  title ("NEXT FIXES  (3)"), because it is part of the bar's words, which
  code and tests read; moving it to the right in the colour of what it
  counts needs the bar drawn by hand, and is N.7's to decide.
- **Card.** `card` fill, 1 px `border`, 8 px corners, 12 px padding.
  A card's title is 14 px Plus Jakarta Sans; a mono small-capitals note
  may sit at its right.
- **Small capitals** (the "eyebrow"). 10 px mono capitals in `text-soft`
  above a group of fields, or in `primary-text` above a screen title.
- **Status chip.** 4 px corners, 10 px mono, the colour of what it names
  for its words and border, the same colour at 12% for its fill.
- **Title card** (J.1). The chapters list's header card as the project's
  title: the eyebrow PROJECT, the name (elides), the size line (wraps),
  then the four links in `primary-text`, which wrap onto a second line;
  under 200 px wide they give way to one plain button, "Project ▾". A
  click on the card goes to World or Characters, whichever was used
  last. While one of the project's screens (its line of tabs: Characters,
  World, Prose Profile, Visuals) is in front the card is drawn as chosen:
  a `primary` border and a 3 px `primary` bar at its left, and the open
  subproject's row loses its bar. In Light the same parts, drawn
  plainly.
- **Kind chip** (J.1). A status chip in `primary` (`primary-tint` fill,
  `primary` border, `primary-text` words; on a selected row
  `primary-fill` and `on-primary`) between a subproject's name and its
  count, only in a project of more than one kind. When the row is
  narrow the name elides first (it keeps four letters), then the chip is
  dropped (the kind stays in the tooltip); under 150 px the count goes.
- **Group heading** (J.4). A row of its own over its members in the
  chapters list: the group's name in bold small capitals with the count
  of its members. It holds no writing, has no chip and is never drawn
  as open; a click folds it (remembered). No fold arrow is drawn; its
  tooltip says "Click to fold".
- **Linked plot group** (J.7). On Plot, after the screen's tabs, one
  folding group a link, "From The Fall · 3": the owner's events as the
  screen's own cards without Edit, ↑ ↓ or Delete (the badge in the quiet
  tone), each with a chip naming its owner and the plain links **Open in
  The Fall**, **Show beside**, **Remove the link**. On the arc, linked
  events are drawn in `text-faint`.
- **Linked card** (B.8). In the Video Studio's strip, after the Studio's
  own cards and their "+", a heading "From The Fall" that wraps, then the
  owner's cards with a dashed `border-strong` edge (`primary` when
  chosen) and a status chip naming the owner. Read-only: no drag, no
  editor, Generate and Edit scene… off; the inspector says "From The Fall
  · read-only here". In the Board view they are not on the grid: the side
  panel's "Linked cards" box lists them ("From The Fall · 2 cards").
- **The Studio's boxes** (B.3, B.6, B.7). Give it a Studio of its own…
  asks in a plain message box (one sentence, **Give it its own**,
  Cancel). Make a video series and Bring in… are scrolling boxes with
  their buttons below the scrolled part: a name, a tree of ticks with
  headings (each part in its own subproject's words), a line saying what
  will and will not happen, and one coloured button (**Make the video
  series**; **Copy** or **Link**), off until something is ticked.
- **Beside window** (J.9). A window of its own beside the main window
  (over its right side when there is no room): a top row of two lists
  (the subproject, then Plot or a part) and a plain **Open in …** at the
  right, no coloured button; a part on the page's paper colours with
  12 px corners in the editor's font, the column 720 px at most and
  centred, under a closed **Plan** fold; a plot as text, by act. It is
  read-only: words can be selected and copied, never typed.
- **Appears in** (J.8). In a timeline event's box, a row of chips naming
  the subprojects (and plot events) it is connected to, and a plain
  **Change… ▾**; in the timeline's list, the same chips at the right of
  each row (over three, "+2").
- **Stat tile.** A card holding one figure: a mono small-capitals label,
  the figure at 16 px, one line under it. Used where a screen already
  shows such figures (Prose Profile, Attributions, Publishing).
- **Progress bar.** 4 px tall, `elevated` track, emerald fill (the daily
  goal, a run's progress). A plain figure sits beside it.
- **Empty state.** One line in `text-soft`, centred, saying what to do
  next. Large empty areas (a list-and-detail screen with nothing chosen)
  may put a 14 px title above the line.
- **Hover card** (over a flagged word): a `card` at level 3. The kind of
  problem in mono small capitals in its colour, and the word; one line of
  explanation; suggested replacements as small plain buttons with emerald
  words; a row of text links (More ▾, Add to dictionary, Ignore).
- **Scorecard** (Revise ▸ Critique). The headline in a card ("Ready, as
  far as checked" with an emerald dot). The table: one row per chapter,
  one column per check; **one stage band across each stage's columns**, in
  the stage's colour, in place of the stage name repeated above every
  column; cells as chips. Under it a thin bar showing the share ready,
  needing work and with a problem, then the legend as coloured dots.
- **Stage ribbon.** Structure › Scene › Line › Copyedit › Proof as words
  joined by chevrons. The stage in view is a chip in its colour; the others
  are `text-soft`. Clicking one shows or hides its checks, as today.
- **Improve window.** As today (the passage, tabs Suggestions, Critique,
  Rephrase, Expand, the versions list, "Your version", the rating row,
  Close and ✔ Accept), drawn with the parts above; changes use the
  added and removed colours.
- **Chat.** The assistant's messages on `card`, the writer's on
  `primary-tint`, each a rounded block; the prompt box grows; Send is the
  main button.
- **Charts.** The story arc: the three acts as washes of violet, emerald
  and rose at 10%, the line in `text-soft` with points in the stage or act
  colour. Bars and meters use the accent or the colour of what they
  measure, on an `elevated` track. Axis labels are mono in `text-soft`.

## Do's and Don'ts

- Do take every colour, font and corner from a token.
- Do keep one coloured main button per screen.
- Do use the problem and stage colours wherever that problem or stage
  appears, and nowhere else.
- Do design every screen at 1024 × 600 first, then check it at 150% text,
  in both themes.
- Do keep text at 4.5 : 1 or better on the surface it sits on, and a line
  that carries meaning at 3 : 1.
- Do set figures in mono and words in Inter.
- Do put each box where its screen's layout puts it, and show a picture
  the project has wherever the layout has a place for one.
- Don't add a control, a screen or a sentence because a mock shows one.
- Don't generate a picture unless the writer presses the button that
  does, and don't ship the mocks' sample pictures with the app.
- Don't stretch a picture, and don't write words straight onto one.
- Don't remove a control without keeping a way to reach what it did.
- Don't change a word on screen in this pass.
- Don't use #64748b for text that must be read.
- Don't put white words on #8b5cf6, emerald or #f43f5e: use
  `primary-fill`, a tint, or `error-fill-hover`.
- Don't use glow, blur, gradients or animation.
- Don't use icon-only buttons, an avatar, or a custom title bar.
- Don't write "chapter", "novella", "manuscript" or "book" into a layout
  that other kinds of project will see.

## Screens

Each mock, the screen it restyles, what is taken and what is not. Where
each box goes is drawn in [Screen layouts](#screen-layouts). Pictures of
today's app, in Nocturne at 1440 × 900 (N.13, 2 Dec), are in [screens/](screens/); the mocks are in
[stitch_modern_dark_ui_redesign/](stitch_modern_dark_ui_redesign/) (each
folder has `screen.png` and `code.html`).

| Mock folder | App screen | Taken | Not taken |
|---|---|---|---|
| `write_unified_manuscript_chapter_navigator` | Write, with the side panel on Companion | The three-column frame; the chapters list's header card, mono counts and violet selected row, with the add and move buttons and the daily goal's bar at its foot; the ribbon as underlined tabs with tools at the right; the line above the page naming the part and the chapter, with the chapter's target where it has one; the page as a rounded panel with a 720 px column; Companion sections as cards with mono small-capitals bars; "Find the next fixes" full width; the segmented "This chapter · Whole book · Results"; the mono status line | "Project Bible" links; "Cloud Saved"; "Flow cadence", "Pacing Analysis", "Sensory Detail +"; "Pacing Rhythm" bars; "Ask Claude about this scene…"; the model name and avatar in the top bar; the drop capital |
| `revise_critique_scorecard` | Revise ▸ Critique | The heading with its buttons at the right; the headline card; the stage ribbon as a chevron path in its own card; the scorecard card with cells as chips, the share bar and the dot legend; the hint line as its own strip; "Detailed critique" as one card with three numbered columns; the report card with its tabs and a centred empty state | "Diagnostic Engine" and "Awaiting deep LLM parse"; the invented report names and "Model persona" card; "Load previous report" |
| `revise_prose_profile` | Prose Profile (the project's line) | **Since N.14 (2 Dec, the writer asked for the mock's features):** four stat tiles (Target, Measured, On target as a count, Voice); Project and scope and Project Targets at the left, with suggestion chips and three new fields (Point of view, Comparable authors, Do not write as removable chips); at the right This chapter with a radar of its measures, "Against your voice" (the chapter beside the whole manuscript, the mock's Benchmark Proximity made honest) and "Notes on this chapter" (the mock's Live Heuristic Stream, from checks already run); both themes | "Adherence score" as a percentage (a count instead); a named author's match from a model (only from their own text, not built yet); "embedding vector", "cosine" and latency figures; "Sync Profile to Project Bible" |
| `revise_attributions_audit` | Revise ▸ Attributions | A row of stat tiles (how many, by kind and by state); the filter row as chips with counts; the list at the left as cards with a kind chip and a status chip, the chosen one bordered violet; the chosen one's detail at the right as a column of cards, with its passage quoted in a card | Copyright-office compliance tiles and guide; "Generate Publisher Statement"; the icon-only edit, bookmark and delete buttons; a green second main button |
| `story_plot_freytag_s_pyramid` | Plot (the subproject's line) | The logline in a card at the top; the arc in a card with act washes and labelled points; the inner tabs as a row with counts; events as cards in two columns under an act heading, each with its chapter and state as chips; "Add" as the one main button at the head of the list | "Hero's Journey" and "Story Grid" views; "Tension +35%" figures; the "Arc symmetry" footer; "Export Beat Sheet"; placeholder "Insert…" cards |
| `story_characters_codex` | Characters (the project's line) | The list at the left as a card of rows, each with a round picture or initials and the role under the name in mono, a search above it (never reading secrets or notes) and the count; Add as the main button under it with Remove and Strengthen side by side below; a header strip (name, role and arc chips, "in N of M chapters" once Across the book has counted, the page's actions at its right); a jump row to each card; the cards in the mock's order, each with its small tag (PORTRAIT, IDENTITY, PSYCHOLOGY…), the picture beside Upload and Generate, short pairs two across (N.16) | Nothing the page has is left out |
| `story_worldbuilding_factions` | World (the project's line) | The Section dropdown kept (the writer, 2 Dec: no chips), each entry with its count; in the eleven list sections: the list at the left as cards (a tile with the picture or first letter, the name, a type chip, a line of description, one mono line of facts); the chosen element at the right to read: a header card with its picture, type, name, "Named N times in M chapters" (a link to the first) and up to four facts, Edit… opening today's editor, its description and relations (links that choose them) in a card, its picture large under (N.16) | Inner tabs; notes in the detail (private notes stay in the editor); Filters and sorts the screen does not have; "Check Canon"; "Spoiler secret" blocks (private notes are shown as they are today); the icon-only delete |
| `publish_agent_management_publishing` | Publish ▸ Publishing | The heading with the main button at the right; the list at the left as cards with a status chip and a line of what each holds; the chosen package at the right as a card whose items are rows with a state chip and small plain buttons, with the package's main action in a strip at its foot; the details below it as a card of fields in two columns | "Query Pipeline" conversion chart; "Direct Publishing & Distribution Routes" (KDP, B&N, IngramSpark come after the first working product, decision 7); BISAC pickers the screen does not have |
| `studio_visuals_cover_art_generator` | Visuals (the project's line) | Settings at the left as a column of cards with the main button at its foot; at the right the picture large in a card, the variations as a row of thumbnails under it with the chosen one bordered violet, and the recent pictures as a row of small cards below | "Narrative context injectors"; guidance and fidelity sliders the screen does not have; "Export 300 DPI" as a second coloured button |
| `studio_video_studio` | Studio ▸ Video Studio | Two views, Studio first, Board (today's canvas) kept, switched at the tool card's left (N.15); in Studio: the preview at the top left with its controls under it; the prompt in a card below the preview; the inspector at the right as a column of cards with Generate video clip as the one main button and More ▾ holding the card's menu; the scenes as short cards in a strip across the foot, the chosen one bordered violet, the total time above; under 1200 px the inspector goes under the preview | "Canvas brushes", "Gen Variant", "Extend +4s", camera and fog figures; a second and third coloured button in the same view; the audio and beat lanes and the time ruler (not built yet) |
| `studio_asset_library` | Visuals, its gallery (not a new screen) | The gallery as a grid of picture cards, each with a kind chip on the picture and its name and source under it; the chosen picture at the right, large, with what the app knows about it in cards and its actions at the foot | The screen as a third Studio tab; its filters, sort, paging and batch actions; "Canon Locked", "Print Ready" and other invented states (question f) |
| `settings_configuration_modal` | Settings | The pages listed down a left rail in place of the tab row (question g); settings as rows in cards with the control at the right, short ones two to a row on a wide box; the button bar at the foot with Save as the main button | "Filter settings"; the invented pages and switches; "Test All Engines" and its status line; "PyQt Spec Legacy" |

**Not drawn in any mock.** These take the parts and tokens above and keep
their present arrangement: the Planner, Feedback and Chat tabs of the side
panel; the Improve window; the hover card and the right-click menu; the
Review, Insert, Draft and Tests menus (E.3); New Project; the Training Studio
and Model Hub; the map builder; every export and import box; the launcher.

**Where the mocks disagree with each other,** one answer:

| The mocks show | Here |
|---|---|
| Three different top bars | The system title bar and menu bar, then the main toolbar; no tabs (phase E) |
| The chapters list on every screen, in two layouts | On every screen, in the first layout, when the window is 1280 px wide or more; on Write only below that (the writer's yes to question e, 30 Nov) |
| Inner tabs as underlined words on some screens and filled pills on others | Underlined words everywhere |
| The daily goal's bar in emerald on some screens and violet on others | Emerald |
| Titles in a sans face on some screens and a serif on others | Plus Jakarta Sans |
| Violet `#8b5cf6` under white button words | `primary-fill` #7c3aed under white words |
| Corner radii from 4 px to 24 px | 4, 6, 8 and 12 px |

**Counts.** The ceiling is `docs/publishing/screens_baseline.json`, the
same as before this pass. Nocturne may lower a count and may not raise one.

## Screen layouts

Where the boxes go. Each drawing is the screen at 1440 wide. Every screen
has the same two fallbacks, so they are not repeated: **below 1200 px
wide, columns side by side stack into one scrolling column** in reading
order (left column first); **below 700 px tall, the line under a screen's
title and the line above the page are hidden.** The side panel, when
open, sits at the right of every screen and takes its width from the
screen's right-hand column first.

A box named here holds what the app already shows on that screen. Where
the app has nothing for a box, the box is left out.

**Write** (the frame is the same round every screen; phase E)

```
┌ PROJECT  Screens ▾ ‹ List ┬─────────────── the text ──────────────┬ side panel 340–420 ┐
│ 3 subprojects · 84,210    │ Arial 12  B I U  Normal ✨ Improve     │ Preview Planner    │
│ ‹ Prev           Next ›   │ Review ▾ Insert ▾ Draft ▾ Tests ▾     │ Feedback Chat    ✕ │
│ Teller County             ├───────────────────────────────────────┤ Show as: Manuscr… ▾│
│   Characters              │ PART / Chapter title       target · % │            Export… │
│ ▾ World                   │ ┌──────────── page ────────────────┐  │ ┌────────────────┐ │
│     Timeline              │ │                                  │  │ │ Venn / STORM / 1│ │
│     Encyclopedia          │ │    text column, 720 at most,     │  │ │                │ │
│   Prose Profile           │ │    centred                       │  │ │  Chapter One   │ │
│   Visuals                 │ │                                  │  │ │                │ │
│▌▾ Part [KIND]         2   │ │                                  │  │ │   The storm    │ │
│     Plot                  │ │                                  │  │ │ broke at dusk. │ │
│     Revise                │ │                                  │  │ │                │ │
│     Publish               │ │                                  │  │ └────────────────┘ │
│     Studio                │ │                                  │  │ page 1 of about 14 │
│     Chapter 1        67w  │ │                                  │  │                    │
│ ▸ Part [KIND]         3   │ │                                  │  │                    │
│ ＋ New subproject…        │ └──────────────────────────────────┘  │                    │
│ [+ Chapter] [↑][↓]        │ 67 words · 84,210 in all     ◧ Panel  │                    │
│ Set a daily target…       │                                       │                    │
│ Find anything… ⌘K         │                                       │                    │
└───────────────────────────┴───────────────────────────────────────┴────────────────────┘
```

- Since J.1 the list's head is the project's title card (Components,
  *Title card*); since E.13 its name is the first row of the tree, with
  everything else under it. A kind chip shows on every novella, and on
  the others only in a project of more than one kind; the open
  subproject's row has the violet bar at its left. The card and rows are the same beside every
  screen. Since J.4 a group's heading (Components, *Group heading*) can
  stand over its members, in small capitals.
- The add and move buttons sit at the foot of the chapters list, with the
  daily goal's bar under them when a goal is set (question n). Move up
  and Move down keep their words in the tooltip and as their accessible
  names; they are the two arrow buttons the list has today.
- The line above the page names the part and the chapter at the left and,
  at the right in mono, the chapter's target and how far along it is when
  the chapter has a target (question o). It is text, not a control.
- The line of tools replaced the ribbon's tab row (E.3). Its pages are still
  where a tool is added, and each is read as its menu opens.

**Revise ▸ Critique**

```
│ Title                                   [Check the book…] [Check readiness] │
│ one line about the screen                                                   │
│ ┌ headline: ● Ready, as far as checked · what is left ────────────────────┐ │
│ ┌ Structure › Scene › Line › Copyedit › Proof ────────────────────────────┐ │
│ ┌ scorecard ──────────────────────────────────────────────────────────────┐ │
│ │ ▬ stage band ▬▬▬▬▬▬▬▬ ▬ stage band ▬▬▬▬ …                               │ │
│ │ rows of chapters × columns of checks, cells as chips                    │ │
│ │ ▬▬▬▬▬▬▬▬▬▬▬▬░░░░ share bar          ● Ready ● Needs work ● Problem …    │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│ ┌ hint: click a chapter, or a cell ───────────────────────────────────────┐ │
│ ┌ ▾ Detailed critique ────────────────────────────────────────────────────┐ │
│ │ 1. SCOPE            │ 2. REPORTS TO RUN        │ 3. MODEL               │ │
│ │ ○ … ○ … ○ …         │ ☑ … ☑ … ☑ …              │ Model: … Change…       │ │
│ │                     │                          │ [   Run Critique   ]   │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│ ┌ report tabs ────────────────────────────────────────────────────────────┐ │
│ │                    empty state, or the report                           │ │
```

**Prose Profile** (the project's line since decision 37) and **Revise ▸ Attributions**

```
│ Title                                                    [buttons] [main] │
│ ┌ tile ───┐ ┌ tile ───┐ ┌ tile ───┐ ┌ tile ───┐                            │
│ ┌ what you set, or the list ────────┐ ┌ what was measured, or the chosen ┐ │
│ │ cards, top to bottom              │ │ one's detail: cards, top to      │ │
│ │ (about 58% of the width)          │ │ bottom (about 42%)               │ │
```

In Attributions the left column begins with the filter chips, and the
chosen item's passage is quoted in the first card at the right.

**Plot** (the subproject's line; Story ▸ Plot before decision 37)

```
│ Title                                                   [buttons] [main]  │
│ ┌ logline ────────────────────────────────────────────────────────────── ┐ │
│ ┌ the arc ─────────────────────────────────────────────────────────────── ┐│
│ │ ░ act I wash ░░░░│▒ act II wash ▒▒▒▒▒▒▒▒│░ act III wash ░░░            ││
│ │        ●────●───────────▲──────●──────────●                            ││
│ └────────────────────────────────────────────────────────────────────────┘│
│  Events 4 · Subplots 2 · …  (the six inner tabs, with counts)              │
│ ● ACT I · how many events                                                  │
│ ┌ event card ───────────────┐ ┌ event card ───────────────┐                │
│ ● ACT II · …                                                               │
│ ┌ event card ───────────────┐                                              │
```

**Characters** and **World** (the project's line; under Story before decision 37; list and detail)

```
│ Title                                                          [button]  │
│ (World: the kinds of element as chips with counts)                        │
│ ┌ list 230–340 ──┐ ┌ picture ─┐  name, role or kind      [its buttons]    │
│ │ ▮ chosen row   │ │          │  ┌ fact ┐┌ fact ┐┌ fact ┐┌ fact ┐         │
│ │   row          │ └──────────┘                                           │
│ │   row          │  inner tabs with counts                                │
│ └────────────────┘ ┌ card: basic information (two columns) ─────────────┐ │
│ [     Add      ]   ┌ card: description ─────────────────────────────────┐ │
│ [Remove] [next ]   ┌ card: notes ───────────┐ ┌ card: picture or map ──┐ │
```

On Characters the picture's card holds Upload and Generate beside the
picture and comes first; the fact row is World's.

**Publish ▸ Publishing**

```
│ Title                                               [Export ▾] [  main  ] │
│ ┌ list 230–300 ──┐ ┌ the chosen package ────────────────────────────────┐ │
│ │ ┌ card ● state┐│ │ name                                  its tabs     │ │
│ │ │ what it has ││ │ ┌ row: document · state chip      [Preview][Edit] ┐ │ │
│ │ └─────────────┘│ │ ┌ row …                                           ┐ │ │
│ │ ┌ card …      ┐│ │ ┌ strip: what the main action makes      [action] ┐ │ │
│ └────────────────┘ ┌ details: fields in two columns ────────────────────┐ │
```

**Visuals** (the project's line since decision 37)

```
│ Title                                                         [  main  ] │
│ ┌ settings 40% ───────────┐ ┌ the picture 60% ─────────────────────────┐ │
│ │ ┌ card: what kind      ┐│ │                                          │ │
│ │ ┌ card: what to show   ┐│ │              large, whole                │ │
│ │ ┌ card: style, size    ┐│ │                                          │ │
│ │ [      Generate       ] │ ├──────────────────────────────────────────┤ │
│ └─────────────────────────┘ │ ▢ ▢ ▢ ▢  variations, chosen one bordered │ │
│                             ┌ gallery ─────────────────────────────────┐ │
│                             │ ▢ ▢ ▢ ▢ ▢   picture cards                │ │
```

With the gallery open as the main view, it is a grid of picture cards at
the left (three across at 1440, two at 1024) and the chosen picture at
the right with its details in cards and its actions at the foot.

**Studio ▸ Video Studio**

```
│ Title                                        [buttons]        [  main  ] │
│ ┌ preview ───────────────────────────────┐ ┌ inspector 320–380 ────────┐ │
│ │                                        │ │ ┌ card ┐                   │ │
│ │                                        │ │ ┌ card ┐                   │ │
│ ├ ◂◂  ▶  ▸▸   time ▬▬▬▬▬░░░ ─────────────┤ │ ┌ card ┐                   │ │
│ ┌ the chosen block's prompt or text ─────┐ └───────────────────────────┘ │
│ ┌ timeline ─────────────────────────────────────────────────────────────┐ │
│ │ video  ▣ block ▣ block ▣ chosen ▣ block                                │ │
│ │ sound  ～～～～～～～～～                                                  │ │
```

At 1024 × 600 the inspector is the side that gives way: it becomes a
card under the preview.

*As built for phase B (B.11, 16 Dec):* the Studio shown is the open
subproject's. Above both views (Studio and Board) there may be **one
quiet line** in `text-soft` with its links in `primary-text`, wrapping
before it is cut: the offer of a video series ("These cards can become a
video series of their own. Make a video series… · Not now"; where it
does not fit, only its two links), else "1 linked card is no longer in
The Fall · Remove the link", else "The Fall shares Night Shift's
Studio. Give it a Studio of its own…"; an own, empty Studio's line
names it over the empty state. The status line starts with whose
Studio it is ("The Fall's Studio: …", "Shared with Night Shift: …")
where the project has more than one. **Bring in…** is one plain
button on the second row after More ▾ (in More ▾ where the row is
narrow), only with more than one subproject. Linked cards follow the
Studio's own in the strip, under "From The Fall" (see *Linked card*
under Components); they are not on the Board's grid, whose side panel
lists them.

**Settings**

```
┌ title ──────────────────────────────────────────────────────────── ✕ ┐
│ ┌ pages ─────┐  page title                                           │
│ │ ▮ chosen   │  ┌ card: a group of settings ───────────────────────┐ │
│ │   page     │  │ words and hint                          control  │ │
│ │   page     │  │ words and hint                          control  │ │
│ │   …        │  └──────────────────────────────────────────────────┘ │
│ └────────────┘  ┌ card …                                           ┐ │
├──────────────────────────────────────────────────────────────────────┤
│                                              [Cancel]  [    Save   ] │
└──────────────────────────────────────────────────────────────────────┘
```

## Art

The mocks are full of pictures: a portrait on a character's page, an
emblem beside a faction's name, a place's picture beside its notes, cover
art large on Visuals, frames on the Video Studio's timeline. The app
already keeps pictures for all of these (a character's image, a world
element's image, a planet's and a map's, the project's generated images,
a video's slides). This pass shows them where the layouts above have a
place for one.

- **Only pictures the project has.** Nothing is generated because a
  layout has an empty place. A model is asked for a picture only when
  the writer presses the button that asks today (Generate), and what is
  sent is what is sent today.
- **An empty place** is a `panel` box with a `border` and one line in
  `text-soft` ("No picture yet"), with the screen's own Upload and
  Generate beside it where that screen has them. It never shows a sample
  picture. The mocks' pictures are Stitch's and are not shipped.
- **Frames.** A portrait is 2 : 3; an emblem or a list thumbnail is a
  square; a place or a scene is 16 : 10; a gallery card's picture is a
  square crop; a cover is shown whole at its own shape. The picture is
  scaled to fill its frame and cropped from the centre, never stretched;
  a cover and anything on Visuals' large view is fitted whole instead.
- **Sizes at 1440:** the portrait on a character's page 140 × 210; an
  element's emblem 72 × 72; a list thumbnail 40 × 40; a notes-side
  picture the width of its card; a variation thumbnail 120 wide; a
  gallery card about 240 wide. Each scales with the window and none has
  a fixed height that could cut text beside it.
- **The frame's look:** 8 px corners (12 px on the large view), a 1 px
  `border`, the chosen one a 1 px `primary` border with the 3 px bar.
- **Words on a picture** sit on a plate: a chip with a `canvas` fill at
  80%, never bare text.
- **Loading.** Pictures are read and scaled off the main thread and the
  small sizes are kept, so a list of forty does not stutter. A file that
  is missing or cannot be read shows the empty place and a line saying
  so; the stored path is left exactly as it is (rule 15).
- **Private.** A picture goes nowhere it does not go today. Showing it
  on another part of its own screen sends nothing to a model or an
  export.
- **Both themes.** Light shows the same pictures in the same places it
  does today; the new placements are Nocturne's.

## Implementation phases

Four phases, thirteen pieces. Each phase ends with something to look at
and a point to commit; the next does not start until the writer has passed
it (the gates are in [the checklist](../publishing/checklist.md), section
2). Through phases 1 to 3 the app still opens in Light, and Nocturne is
switched on from View ▸ Theme to try what was built.

| Phase | Pieces | What is built | Sections of this file it builds | Done when |
|---|---|---|---|---|
| **1. Foundation** | N.1 the theme's tokens, with Light kept · N.2 fonts and the type scale · N.3 the shared parts · N.4 colours that bypass the tokens | The two themes and the switch; the three font families; buttons, fields, tabs, lists, menus, cards, sections and chips; every hand-written colour moved onto a token | Colors, Typography, Elevation & Depth, Shapes, Components (the general parts) | In Nocturne every screen is dark and readable. In Light every picture matches the one from before |
| **2. The writing desk** | N.5 the window · N.6 Write · N.12 icons in place of emoji, both themes (moved here 1 Dec) · N.7 the side panel and the Improve window | The frame, the chapters list and the status line; the page, the ribbon, the thirteen flag colours and the hover card; Planner, Feedback, Companion, Chat and Improve | Layout (the window, Write, the page); Screen layouts (Write); Components (hover card, segmented control, collapsible section, chat, Improve window); the Write row of Screens | Write in Nocturne matches its mock in look and in where each box sits, for everything the "Taken" column lists, with every control it has today |
| **3. The other screens** | N.8 Revise · N.9 Story · N.10 Publish and Studio · N.11 Settings and the remaining windows | The scorecard and reports; the plot, characters and world screens with their painted charts and maps; Publishing, Visuals and the Video Studio; Settings and every other box | Layout (a screen's heading, list and detail, two columns that become one); Screen layouts (every screen but Write); Art; Components (scorecard, stage ribbon, stat tile, charts); the remaining rows of Screens | Every screen is laid out as its drawing above, with the project's pictures in place, and every screen and box the harness lists is drawn in Nocturne with no problems at the four sizes |
| **4. Finish** | N.13 the sweep, and Nocturne becomes the look | the guard over every file; the default changed | Voice & Content Strategy (icons); Do's and Don'ts, as a whole | The app opens in Nocturne; no colour value is left outside the tokens; this file matches what was built |

**Order inside a phase.** Phase 1 in order. In phase 2, N.5 first. Phase 3
in any order. N.13 last.

**How close.** N.13 ends by drawing each of the twelve screens at 1440
wide beside its mock and listing every difference with its reason. The
reasons allowed are: the app has nothing true to put there; the system
draws that part (the title bar); Qt cannot draw it (glow, blur); the
writer's own choice shows there (the font of the text). Any other
difference is fixed.

**What every piece proves** is the same throughout and is in the
checklist's section 4: Light untouched, both themes at four sizes, no
count raised, no word changed, nothing moved off its screen, no colour
outside the tokens, text readable, one main button, nothing stored
changed, no picture generated or sent unasked, every kind drawn.
