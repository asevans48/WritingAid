---
version: alpha
name: WritingAid
description: >
  The design of WritingAid as it stands on 30 Nov 2026, before the design
  pass. A desktop writing app (PyQt6, macOS and Windows) for novels, video
  series, podcasts, editorial series and journalism. One light theme, an
  indigo accent, flat white surfaces on a pale grey window.
omitted:
  - section: motion
    reason: The app has no animation today. Panels and sections open and close at once.
colors:
  primary: "#6366f1"
  primary-dark: "#4f46e5"
  primary-light: "#818cf8"
  primary-tint: "#eef2ff"
  primary-border: "#c7d2fe"
  primary-ink: "#312e81"
  secondary: "#4b5563"
  tertiary: "#ec4899"
  tertiary-ink: "#be185d"
  neutral: "#f5f5f5"
  surface: "#ffffff"
  surface-soft: "#f9fafb"
  surface-muted: "#f3f4f6"
  surface-hover: "#e5e7eb"
  paper-warm: "#fffdf7"
  border: "#e5e7eb"
  border-strong: "#d1d5db"
  ink: "#1f2937"
  ink-strong: "#1a1a1a"
  ink-soft: "#4b5563"
  ink-faint: "#6b7280"
  ink-disabled: "#9ca3af"
  on-primary: "#ffffff"
  success: "#10b981"
  success-ink: "#059669"
  success-tint: "#ecfdf5"
  success-border: "#6ee7b7"
  warning: "#f59e0b"
  warning-ink: "#b45309"
  warning-tint: "#fffbeb"
  warning-border: "#fde68a"
  error: "#ef4444"
  error-ink: "#dc2626"
  error-tint: "#fef2f2"
  error-border: "#fecaca"
  info: "#3b82f6"
  info-ink: "#0369a1"
  info-tint: "#f0f9ff"
  info-border: "#bfdbfe"
  violet: "#8b5cf6"
  violet-ink: "#6d28d9"
  violet-tint: "#ede9fe"
  console: "#111827"
  tooltip: "#1a1a1a"
  flag-spelling: "#dc2626"
  flag-grammar: "#16a34a"
  flag-overused-word: "#2563eb"
  flag-repeated-phrase: "#7c3aed"
  flag-style: "#d97706"
  stage-structure: "#6366f1"
  stage-scene: "#3b82f6"
  stage-line: "#f59e0b"
  stage-copyedit: "#10b981"
  stage-proof: "#ec4899"
typography:
  screen-title:
    fontFamily: Helvetica Neue
    fontSize: 24px
    fontWeight: 700
  subheading:
    fontFamily: Helvetica Neue
    fontSize: 16px
    fontWeight: 600
  group-title:
    fontFamily: Helvetica Neue
    fontSize: 14px
    fontWeight: 600
  tab:
    fontFamily: Helvetica Neue
    fontSize: 14px
    fontWeight: 500
  body:
    fontFamily: Helvetica Neue
    fontSize: 13px
    fontWeight: 400
  button:
    fontFamily: Helvetica Neue
    fontSize: 13px
    fontWeight: 500
  muted:
    fontFamily: Helvetica Neue
    fontSize: 12px
    fontWeight: 400
  panel-tab:
    fontFamily: Helvetica Neue
    fontSize: 11px
    fontWeight: 500
  button-small:
    fontFamily: Helvetica Neue
    fontSize: 11px
    fontWeight: 400
  section-header:
    fontFamily: Helvetica Neue
    fontSize: 10px
    fontWeight: 700
    letterSpacing: 1px
  chip:
    fontFamily: Helvetica Neue
    fontSize: 10px
    fontWeight: 700
  manuscript:
    fontFamily: Arial
    fontSize: 16px
    fontWeight: 400
rounded:
  sm: 4px
  md: 6px
  lg: 8px
spacing:
  gap: 6px
  panel: 8px
  dialog: 12px
  card-x: 10px
  card-y: 8px
  group: 16px
  toolbar: 8px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    typography: "{typography.button}"
    rounded: "{rounded.md}"
    padding: 8px 16px
    height: 28px
  button-primary-hover:
    backgroundColor: "{colors.primary-dark}"
  button-primary-disabled:
    backgroundColor: "{colors.primary-light}"
  button-plain:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.button}"
    rounded: "{rounded.md}"
    padding: 7px 15px
    height: 28px
  button-plain-hover:
    backgroundColor: "{colors.surface-hover}"
  button-plain-checked:
    backgroundColor: "{colors.primary-tint}"
    textColor: "{colors.primary-ink}"
  button-plain-small:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    typography: "{typography.button-small}"
    rounded: "{rounded.sm}"
    padding: 3px 8px
  button-remove:
    backgroundColor: "{colors.error-ink}"
    textColor: "{colors.on-primary}"
    typography: "{typography.button}"
    rounded: "{rounded.md}"
    padding: 6px 14px
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-strong}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: 8px 12px
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: 8px 10px
  group-box:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.primary}"
    typography: "{typography.group-title}"
    rounded: "{rounded.lg}"
    padding: 16px
  list-row-selected:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.md}"
    padding: 10px 12px
  tab-selected:
    textColor: "{colors.primary}"
    typography: "{typography.tab}"
    padding: 12px 24px
  section-bar:
    backgroundColor: "{colors.primary-tint}"
    textColor: "{colors.primary-ink}"
    typography: "{typography.muted}"
  status-chip:
    textColor: "{colors.ink-faint}"
    typography: "{typography.chip}"
    rounded: "{rounded.lg}"
    padding: 1px 7px
  tooltip:
    backgroundColor: "{colors.tooltip}"
    textColor: "{colors.on-primary}"
    typography: "{typography.muted}"
    rounded: "{rounded.sm}"
    padding: 4px 8px
  menu-item-selected:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
    padding: 8px 24px 8px 12px
---

# WritingAid

This file describes the app **as it is built today**, so a design pass can
start from what exists. Values come from `src/ui/styles.py` and
`src/ui/ui_kit.py`; layouts come from the harness pictures in
[screens/](screens/), drawn on 30 Nov 2026 with a two-chapter sample Novel.

## Overview

WritingAid is a desktop app for one writer working on a long piece: a novel,
a video series, a podcast, an editorial series or journalism. It holds the
text, the plan, the characters and world, the checks that find problems,
and the steps to publish. It is a tool for long sessions, so the look is
quiet: a pale grey window, white surfaces, thin grey borders, and one indigo
accent that marks where you are and the one thing to do next.

The agreed direction (see `docs/publishing/look-and-feel.md`) is **the
simplest interface that is still clear, without cutting any feature**:

- **Three roles, three places.** The scorecard says *where* the work is, the
  Companion says *what next*, and the Improve window says *how*.
- **One coloured main button per screen.** Everything else is a plain white
  button.
- **One colour per kind of problem, everywhere.**
- **Empty states say what to do next,** in one line.
- **Nothing on screen the writer does not need at that moment.** Detail sits
  behind collapsible sections, menus and tabs.

**Hard limits the design pass must keep:**

- **A desktop window,** not a web page or phone screen. Every screen must fit
  **1024 × 600** and hold up at **150% text scaling**; it is also checked at
  1440 × 900 and 2560 × 1440.
- **One light theme.** There is no dark theme.
- **Five top-level tabs,** and no new top-level tabs or screens.
- **No feature is removed.** An older way in stays as a shortcut.
- **No icon-only buttons.** A button has words; in a narrow row the words
  get shorter before the row wraps, and the full words head the tooltip.
- **Built in Qt style sheets.** Flat fills, 1 px borders and rounded corners
  are cheap. Drop shadows, blur, gradients and animation are not available
  without custom drawing, so a design should not depend on them.

## Colors

One palette, defined in `src/ui/styles.py` (`COLORS`) and used by name.

- **Primary, indigo (#6366f1).** The selected tab's text and underline, the
  selected row in a list, the main button, the focus border of a text field
  and of the manuscript, and links. Darker (#4f46e5) on hover; lighter
  (#818cf8) when disabled.
- **Indigo tint (#eef2ff) with indigo ink (#312e81).** The bar that heads an
  open collapsible section, and a pressed or switched-on plain button.
- **Neutral (#f5f5f5).** The window behind everything. White (#ffffff) is
  every surface on top of it: lists, cards, fields, menus, the manuscript.
- **Borders.** #e5e7eb around surfaces, #d1d5db around plain buttons.
- **Ink.** #1a1a1a for general text, #1f2937 on cards and buttons, #4b5563
  for supporting text, #6b7280 for hints and empty states, #9ca3af disabled.
- **Semantic.** Green success, amber warning, red error, blue info, each
  with a pale tint, a border and a darker text shade for soft notices.
  Red (#dc2626) is also the fill of a button that deletes.
- **Pink (#ec4899)** is a second accent, used only for the Proof stage and a
  few creative labels.
- **Warm paper (#fffdf7 / #fffbeb)** backs the planner's outline box.

**Problem colours** (underlines in the text, the hover card's heading, chips
and the scorecard all use the same one):

| Problem | Colour |
|---|---|
| Spelling | #dc2626 red |
| Grammar | #16a34a green |
| Overused word | #2563eb blue |
| Repeated phrase | #7c3aed violet |
| Style (general) | #d97706 amber |
| Passive voice | #ea580c |
| Adverbs | #d97706 |
| Weak intensifiers | #ca8a04 |
| Wordy phrases | #16a34a |
| Clichés | #9333ea |
| Repeated sentence starts | #0284c7 |
| Echoes | #0d9488 |
| Your style sheet | #be185d |
| Whole-sentence flags (long, hard to read, sticky) | pale washes: #dbeafe, #fee2e2, #fef3c7 |

**Stage colours** (the ribbon Structure › Scene › Line › Copyedit › Proof):
indigo, blue, amber, green, pink.

**Scorecard cells:** green = ready, amber = needs work, red = problem, grey =
needs a model or could not check (not counted).

## Typography

- **Interface:** the system font, Helvetica Neue on macOS and Segoe UI on
  Windows. Base size 13 px.
- **Manuscript text:** the writer's choice of font and size (Arial 12 pt by
  default), set on the Home ribbon. Headings inside the text are bold at
  28, 24, 18 and 14 pt.
- **Scale in use:** screen title 24 px bold; subheading 16 px semibold; main
  tabs and group titles 14 px; body and buttons 13 px; hints 12 px;
  side-panel tabs and small buttons 11 px; section labels and chips 10 px
  bold (section labels in capitals with 1 px letter spacing).
- **Emphasis:** hints and empty states are italic grey. A model's judgement
  is worded as the model's.
- Nothing that holds text has a fixed height, so text can grow at 150%.

## Layout

- **Spacing:** 6 px between controls, 8 px inside side panels and cards,
  12 px inside dialogs, 16 px inside group boxes, 8 px around toolbars.
  Buttons and fields are at least 28 px tall.
- **Main window, top to bottom:** menu bar (File, Edit, View, Review,
  Export, Help), the five main tabs, the screen, a status line.
- **Write screen, left to right:**
  1. **Chapters list** (about 240 px, can be hidden with "‹ Chapters"):
     Prev / Next, the tree of manuscripts and chapters, add and move
     buttons.
  2. **The text,** with a ribbon above it (Home, Review, Insert, Draft,
     Tests) and a status line below (word counts, reading grade, grammar
     status, the Panel button).
  3. **Side panel** (about 40% of the width when open): Planner, Feedback,
     Companion, Chat, with "Hide ✕". It can also sit beside the other
     screens. Ctrl+\ shows and hides it.
- **List-and-detail screens** (Characters, Publishing): a 230 px list on the
  left with Add (coloured) and Remove under it, the chosen item on the
  right.
- **Narrow rows:** details wrap, titles shorten with "…", buttons switch to
  shorter words before they wrap.
- **Dialogs** scroll their content and keep their buttons below the scroll
  area, bottom right, main button last.

## Elevation & Depth

Flat. There are no shadows. Depth is shown by fill and border only: white
surfaces with a 1 px #e5e7eb border on the #f5f5f5 window. Menus, tooltips
and the hover card float above the text with the same 1 px border. The
tooltip is the only dark surface (#1a1a1a, white text).

## Shapes

Rounded rectangles throughout: 4 px for small buttons, menu items and
tooltips; 6 px for buttons, fields, cards and list rows; 8 px for lists,
group boxes, menus, tab panes and chips. Borders are 1 px; a focused text
field or the focused manuscript has a 2 px indigo border. Tabs have no box:
a selected tab is indigo text over a 3 px indigo underline.

## Voice & Content Strategy

- **Plain sentences.** Name things as they appear on screen.
- **Words follow the kind of project.** A Novel has chapters; a Podcast has
  episodes; Journalism has articles; a true story has People and a
  Timeline, not Characters and Plot events. Designs should not fix the word
  "chapter", "novella", "manuscript" or "book" into a layout.
- **A model's judgement is shown as the model's,** and as a note, not a
  flag.
- **Every feature works with no model.** A control that needs one says so in
  place ("needs a model"), and "Model: none · Change…" sits beside it.
- **Deleting asks first,** with one plain question that names the item and
  says "This can't be undone." Cancel is the default.
- **Icons are emoji placed before the words** (✍️ Write, 📖 Story, 📊 Revise,
  📧 Publish, 🎬 Studio, ✨ Improve, ✓ Checks, 🔍 Analyze). There is no icon
  set.

## Components

- **Main button.** Indigo fill, white text, 6 px corners. One per screen
  ("Find the next fixes", "Run Critique", "Add", "✔ Accept", "Send",
  "Create").
- **Plain button.** White, 1 px #d1d5db border, dark text; grey fill on
  hover; indigo tint when pressed or switched on. A small version (11 px,
  4 px corners) is used in panels and ribbons. A button that opens a menu
  ends with ▾.
- **Remove button.** Red fill, white text, for a delete or stopping a paid
  run. "Clear Plot Arc" is a softer version: red text on a red tint.
- **Text field, drop-down, number box.** White, 1 px border, 6 px corners,
  8 × 12 px padding; 2 px indigo border on focus.
- **Tabs.** Main tabs 14 px with a 3 px underline; a group with one screen
  shows no inner tab bar. Side-panel and ribbon tabs are smaller (11 to
  13 px) with a 2 px underline.
- **List.** White box, 8 px corners; rows 10 × 12 px padding; the selected
  row is filled indigo with white text; hover is a 10% indigo wash.
- **Collapsible section.** A full-width bar with a ▸/▾ arrow, a bold title
  and an optional count "(2)"; indigo tint when open, pale grey when shut.
- **Card.** White, 1 px border, 6 px corners, 8 × 10 px padding.
- **Group box.** A white card whose title sits on its top edge in indigo.
- **Status chip.** A small outlined pill, 10 px bold, coloured for the
  problem, stage or state it names.
- **Section label.** 10 px bold grey capitals above a group of fields.
- **Empty state.** One italic grey line, centred, saying what to do next.
- **Hover card** (over a flagged word): the kind of problem in its colour
  and the word; one line of explanation; suggested replacements as indigo-
  tint buttons; a row of text links (More ▾, Add to dictionary, Ignore).
- **Scorecard** (Revise ▸ Critique): a table with one row per chapter and
  one column per check, grouped by stage; cells filled green, amber or red;
  a legend under it; a headline above it ("Ready, as far as checked").
- **Stage ribbon.** Structure › Scene › Line › Copyedit › Proof as coloured
  words; clicking one shows or hides its checks.
- **Improve window.** The chosen passage at the top; tabs Suggestions,
  Critique, Rephrase, Expand; a list of versions on the left (each with a
  voice-match figure); "Your version" to edit on the right; the changes
  shown in green (added) and red struck through (removed); a rating row;
  Close and ✔ Accept.
- **Chat.** A mode drop-down, the conversation, a growing prompt box, a
  full-width Send button.
- **Chart: story arc.** Three pale washes for the acts (blue, green, red)
  with a grey line for rising and falling action.

## Do's and Don'ts

- Do keep one coloured main button per screen; make every other button
  plain.
- Do use the problem and stage colours above wherever that problem or stage
  appears, and nowhere else.
- Do design every screen at 1024 × 600 first, then check it at 150% text.
- Do give every button words, and a shorter set of words for narrow rows.
- Do say what to do next in an empty state, in one line.
- Do keep text contrast at 4.5:1 or better on white and on #f5f5f5.
- Don't add a top-level tab, a new screen or a new window for something an
  existing place can hold.
- Don't remove a control without keeping a way to reach what it did.
- Don't rely on shadows, blur, gradients or animation.
- Don't use icon-only buttons.
- Don't write "chapter", "novella", "manuscript" or "book" into a layout
  that other kinds of project will see.
- Don't add a dark theme, a command palette, a progress ring, streaks or
  badges: each was considered and left out to avoid clutter.

## Screens

Pictures are in [screens/](screens/), at 1440 × 900 unless the name says
otherwise.

| Main tab | Screens | Picture |
|---|---|---|
| ✍️ Write | The text, its ribbon, the chapters list, the side panel | `write.png`, `write_1024x600.png`, `write_review.png`, `write_insert.png`, `write_draft.png`, `write_tests.png` |
| 📖 Story | Plot, Characters, World | `plot.png`, `characters.png`, `world.png` |
| 📊 Revise | Critique (with the scorecard), Prose Profile, Attributions | `critique.png`, `prose_profile.png`, `attributions.png` |
| 📧 Publish | Publishing | `publishing.png` |
| 🎬 Studio | Visuals, Video Studio | `visuals.png`, `video_studio.png` |

**The Write ribbon** has five tabs, and "Companion" at its right opens the
side panel:

| Tab | Controls |
|---|---|
| Home | font, size, **B** *I* U, heading style, ✨ Improve |
| Review | ✓ Checks · n ▾, 🔊 Read Aloud ▾, 🔍 Analyze ▾ |
| Insert | 📝 Annotation ▾, View annotations, 🎬 Scene break here |
| Draft | Editing: (which manuscript), Manuscript ▾, Split View, Chapter ▾ |
| Tests | Character ▾, Voice ▾, Scene ▾, Reader ▾, Model: … Change… |

**The side panel** has four tabs:

| Tab | What it holds | Picture |
|---|---|---|
| Planner | Chapter arc, story events, and inner tabs Events, Description, Todo List, Notes, Subplots | `planner.png` |
| Feedback | Notes gathered from the Companion, the Critique and the Improve window; the writer's own feedback; Analyze | `feedback.png` |
| Companion | This chapter / Whole book / Results; sections Where you left off, Notes as you write, Next fixes, Overly descriptive, Reader's eye | `companion.png` |
| Chat | A conversation with the assistant, with a mode | `chat_panel.png` |

**Windows and cards:** the Improve window (`improve.png`), the hover card on
a flagged word (`hover_card.png`), the new-project box (`new_project.png`),
Settings (`settings.png`).

**Counts on first open** (1440 × 900, a Novel; the agreed ceiling, which a
redesign may lower but not raise):

| Screen | Buttons | Sections | Inner tabs |
|---|---|---|---|
| Write | 12 | 0 | 5 |
| Planner | 8 | 2 | 5 |
| Feedback | 6 | 3 | 0 |
| Companion | 15 | 7 | 3 |
| Chat | 8 | 0 | 0 |
| Plot | 10 | 0 | 6 |
| Characters | 3 | 0 | 0 |
| World | 6 | 0 | 0 |
| Critique | 6 | 2 | 1 |
| Prose Profile | 0 | 1 | 0 |
| Attributions | 1 | 1 | 0 |
| Publishing | 4 | 1 | 0 |
| Visuals | 8 | 2 | 0 |
| Video Studio | 10 | 2 | 0 |
| Improve window | 10 | 1 | 4 |

Right-click in the text: 7 entries with nothing selected, 11 with a
selection. The full list for every window is in
`docs/publishing/screens_baseline.json`.

## Rough edges today

Seen in the pictures, and worth settling in the design pass:

- **Three sizes of tab** are in use (main 14 px, ribbon 13 px, side panel
  11 px), with two underline weights.
- **Two sizes of button** sit side by side in places (the panel's small
  11 px buttons beside full-size ones), and corner radii vary between 4, 5
  and 6 px.
- **Emoji stand in for icons** and draw differently on macOS and Windows.
- **Screen titles differ from tab names:** "Story Planning" on Plot,
  "Worldbuilding" on World, "Writing Critique & Reports" on Critique,
  "Agent Management & Publishing" on Publishing.
- **The scorecard's column headings** repeat the stage name in every column
  and the table scrolls sideways at 1440 px.
- **Large empty areas** on list-and-detail screens before anything is
  chosen.
- **The Chat's own message** is drawn as highlighted text, not a bubble.
