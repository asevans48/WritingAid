# One list, one page, one panel (phase E): the design

Written 15 December 2026, from the writer's request the same day. No
code was changed in writing it. Every phase E brief (`pieces/284-…` to
`pieces/296-…`) builds to this file; a session reads it whole before its
piece.

**Phase E starts after phase J is finished (J.14 ticked) and is built on
a branch of its own.** See *The branch* below before anything else.

*Changed the same day, after the writer read the first plan. The first
plan kept today's layout as a second one, "Classic", behind a switch.
The writer: "we don't need a classic view". So there is one layout, the
new one, and the branch is the trial. See* One layout *below.*

## What the writer asked for

> "We need to further simplify the UI. What are the options. Most
> writing tools are much simpler"

> "Something like vellum is extremely simple. I also like the preview
> view."

> "this will all be post J in its own feature branch as it is tricky. we
> still need all the features and views but a simpler and easily
> understandable UI with an easy learning curve"

> "as this will be a new feature branch we will build it. look at the
> new pieces, make suggestions and move on. we don't need a classic
> view"

Vellum has one list at the left (the book's contents), the page in the
middle, a preview of the finished page at the right, almost no toolbar
and no tabs. Phase E gives this app that frame and keeps every feature
and every screen.

## What is there today (looked at on 15 December)

Drawn with the harness in Nocturne and counted from its report and the
pictures.

- **26 tabs in five groups are within reach on Write:** 4 on the
  project's line, 5 on the subproject's line, 5 on Write's ribbon, 4 on
  the side panel, and inside the panel 5 in Planner and 3 in Companion.
- **Up to five bands sit above the page:** the menu bar, the main
  toolbar (the project's name, Save, Export, Chat, Settings), the
  project's line, the subproject's line, and the ribbon.
- **Some things are shown twice.** The side panel opens from Companion
  on the ribbon, from ◧ Panel and from View ▸ Toggle Chat. Characters
  and World are tabs and also links on the title card. The daily target
  is a box under the list and a link in the Companion. The Companion's
  notes are listed again under Feedback's first heading.
- **Tools change under the hand.** B, I, U and the style are on the
  ribbon's Home tab only; on Review they are gone.
- **There is no preview.** The app prints (`src/ui/print_manuscript.py`)
  and exports (a Word file in standard manuscript format, an EPUB, RTF,
  ODT, text, and each kind's own forms), and nothing on screen shows
  what the finished page will look like.
- **The list is not always there.** It sits beside every screen only in
  Nocturne, in a window 1280 px wide or more
  (`src/ui/chapters_away.py`).

## The frame

At 1440 wide, in Nocturne. The same parts in Light, plainly drawn.

```
┌ PROJECT   Screens ▾    ┬──────────────────────────────────┬ Preview · Planner · Feedback · Chat ┐
│ 3 subprojects · 84,210 │ Arial 12  B I U  Normal ▾ Improve│ The Storm — 1. The Pier   Change ▾  │
│ ‹ Prev          Next › │      Review ▾ Insert ▾ Draft ▾   │ Show as: Manuscript page ▾   Export…│
├────────────────────────┤      Tests ▾                     │ ┌─────────────────────────────┐     │
│ Teller County          ├──────────────────────────────────┤ │ Venn / THE STORM / 1        │     │
│   Characters           │ THE STORM / 1. The Pier          │ │                             │     │
│ ▾ World                │                                  │ │        Chapter One          │     │
│     Timeline           │ The storm broke at dusk. Mara    │ │         The Pier            │     │
│     Encyclopedia       │ ran to the pier, where Dr. Voss  │ │                             │     │
│   Prose Profile        │ waited…                          │ │     The storm broke at      │     │
│   Visuals              │                                  │ │ dusk. Mara ran to the pier, │     │
│ ▾ The Storm         12 │                                  │ │ where Dr. Voss waited…      │     │
│     Plot               │                                  │ └─────────────────────────────┘     │
│     Revise             │                                  │ page 1 of about 14                  │
│     Publish            │                                  │                                     │
│     Studio             │                                  │                                     │
│   ● 1. The Pier        │                                  │                                     │
│     2. Low Water       │                                  │                                     │
│ ▸ The Fall  NOVELLA  5 │                                  │                                     │
│ ＋ New subproject…     │                                  │                                     │
│ + ↑ ↓                  │ 67 words                 ◧ Panel │                                     │
└────────────────────────┴──────────────────────────────────┴─────────────────────────────────────┘
```

Four things make it:

1. **The list is the way round.** The nine tabs above the screens are
   not drawn. Each screen is a row of the list; the parts of the open
   subproject are Write.
2. **One line of tools.** What the ribbon's Home tab holds is always on
   the line. Review, Insert, Draft and Tests are menus with the names
   the tabs had.
3. **One panel, four tabs:** Preview · Planner · Feedback · Chat. The
   Companion's sections are inside Feedback.
4. **Preview** shows the open part as its export will look.

Write goes from 26 tabs to 9 (the panel's four and the Planner's five),
and from five bands above the page to three (the menu bar, the main
toolbar, the line).

## One layout; the branch is the trial

There is no switch and no second layout. The main line keeps today's
layout until the writer merges the branch; the branch has the new one.
Three things stand in for the safety a second layout would have given:

1. **Today is written down before it changes** (E.1): everything a
   writer can do from the tabs, the ribbon, the panel, the list and the
   status line, as a list made from the running app
   (`tests/data/layout_capabilities.json`), with the harness's pictures
   and counts of the layout at the branch's first commit. Every line of
   the list gets a test in the piece that moves it, and E.11 runs them
   all.
2. **The old drawing stays built, and hidden, until the end.** The two
   tab bars, the ribbon's tab bar and the Companion's own tab are not
   torn out by the piece that stops drawing them. They are what shows
   if the new drawing cannot be built (the tab lines come back for that
   run), and they keep every other module that names them working.
   E.12 takes them out, after the last gate, as a refactor that changes
   nothing on screen.
3. **The parts are the same parts.** The rows are made from the main
   window's own tabs; the line's menus are made from the ribbon's own
   pages; the panel is the same `right_panel`. So a button a later
   piece adds to the ribbon's Review page is in Review ▾ without that
   piece knowing the ribbon is drawn differently, and a test proves it.
   No screen, tool or menu is built a second time.

**The app says where things went, once** (rule 11: what is retired
leaves a pointer). The first start with the new frame shows one quiet
notice, no box to click: "The tabs are now in the list at the left.
Review, Insert, Draft and Tests are menus above the page." E.2b and
E.3 each add their half.

**Tests that pinned the old drawing change with it.** A test that
asserted two lines of tabs, five ribbon tabs or the panel's four old
tabs is changed in the piece that replaces what it pinned, to assert
the same capability in its new place. No assertion about what a thing
*does* is dropped. Each piece lists every test it changed and why
(rule 11: "or the piece explains why one had to change").

**The branch always runs.** Every piece leaves the app whole. A writer
on the branch between two pieces has every screen and every tool, some
drawn the old way and some the new.

## The list is the way round (E.2, E.2b)

The list is J's sidebar (`project_title.ProjectTitle`, the tree in
`manuscript_tree.py`, Prev and Next, the add and move buttons, the
goal's foot). E.2 puts it beside every screen and lets it close to a
strip; E.2b adds **screen rows** to it and stops drawing the tabs.
Nothing is taken from it.

| Today's tab | Its row |
|---|---|
| Characters, World, Prose Profile, Visuals (the project's line) | Four rows under the project's own row, the first of the tree (E.13; under the title card before it), with the tabs' own icons and words |
| The card's links Timeline and Encyclopedia (J.1) | Two rows under World, set in |
| The card's links Characters and World | The rows; the card's line of links is no longer drawn |
| Write | The open subproject's row and its parts: choosing a part is Write on it |
| Plot, Revise, Publish, Studio (the subproject's line) | Four rows under the open subproject, above its parts, in the order the tabs are in (so Studio first in a Video series, once B.3 is built) |
| The project's name and the subproject's name at the head of each line | The project's row and, under it, the open subproject's row (E.13) |

- **A row takes its words, icon and place from its tab** (`tabText`,
  `tabIcon`, the bar's order), read again after every subproject
  switch and every change of kind. So what is the subproject's own
  stays its own: "People" for a true story (F.9), every kind's words,
  Studio second in a Video series (B.3). The screens behind the rows
  redraw for the kind as they do today (J.3's followers), the line's
  menus hold that kind's tools (a script's marks in Insert ▾), and
  Preview offers that kind's looks.
- **The row of the screen in front is drawn as chosen** (the violet of
  a chosen row). While a screen other than Write is in front, the open
  part keeps J's dot and is not drawn as chosen. Exactly one row is
  drawn as chosen at a time.
- **The tree's current item stays the open part.** A click on a screen
  row shows the screen and changes nothing else: not the current item,
  not the hidden `chapter_list`, not the open chapter, not "modified".
  Screen rows cannot be dragged or dropped on, and Prev, Next, the move
  buttons, the stage box and every loop over parts pass them by.
- **The title card's ▾** opens and closes the project's rows. It is
  remembered. A click on the card itself does what J.1 built (the
  project's screen used last). In a window under 700 px tall the
  project's rows start closed the first time.
- **Right-click a screen row:** "Open … in Its Own Window" and "Bring …
  Back", the entries the tabs have. A screen that is out keeps its row,
  with a note, and a click raises its window.
- **The list is beside every screen, in both themes, at every width**
  (E.2). The writer can close it (**‹ List**, the ‹ Chapters button
  renamed). Closed, it leaves a narrow strip at the window's left edge
  on every screen with one button, **List ›**. There is never a window
  with no way round.
- **Room.** If the list, a screen other than Write and the side panel
  would leave the screen under 420 px (the width U.3b proved each screen
  fits), opening the list closes the panel and opening the panel closes
  the list. The one the writer opened last wins.
- **Both lines of tabs are hidden, not removed,** until E.12. The
  screens stay pages of the main window's tab widget;
  `screen_groups.show`, `current_screen`, the old tab numbers 0 to 9,
  Multi-Window Mode and the Critique's own window work as they do.
- **If the rows cannot be built,** the tab lines are shown for that
  run and the status bar says so once.

**One thing goes, and it is said plainly:** dragging the subproject's
tabs into another order. The order is not stored today, so it lasted
only until the app closed. The rows have one order (section 3, E (p)).

## One line of tools (E.3)

| The ribbon today | On the line |
|---|---|
| Home: font, size, B, I, U, the style, ✨ Improve | On the line, always |
| Review: ✓ Checks ▾, 🔊 Read Aloud, 🔍 Analyze ▾, ✍ Write a draft | **Review ▾**, the four in that order, each with its own menu as a submenu |
| Insert: Annotation, View annotations, Scene break here (and a script's marks) | **Insert ▾** |
| Draft: Editing, 📚 Manuscript ▾, ⇅ Split View, 📄 Chapter ▾ | **Draft ▾** |
| Tests: Emotion, Personality, Voice ▾, Scene ▾, Reader ▾, Interview ▾, the Model line | **Tests ▾** |
| ◂ Chapters | **‹ List**, at the list's head (E.2) |
| Companion | Not on the line. ◧ Panel and Ctrl+\ open the panel; the Companion's sections are in Feedback (E.4) |
| Total | Where it is, on the status line |

- **The ribbon's pages stay** as the place a tool is added
  (`Ribbon.rows[name]`, `Ribbon.add`). They are drawn as menus.
- **The menus are read from the pages each time they open:** each
  button's words, whether it is on, its tick, its own menu. So
  "✓ Checks · 3" reads the same in Review ▾ as on the button, and
  nothing goes stale.
- **Every button stays alive.** `checks_btn`, `analyze_btn`,
  `draft_btn`, `tts_speak_btn` and the rest keep their names on the
  editor; code that enables, renames or clicks them works unchanged.
- **`write_ribbon.show_tab(name)`** opens the menu of that name (Home
  does nothing).
- **Narrow.** The line does not wrap. When it does not fit, the four
  menus fold into one **More ▾** with the four as submenus, then the
  font and the size go into it.
- **`write/ribbon_tab`** (the tab last used) is no longer read or
  written. It is left in place, so the app on the main line still finds
  it.

## One panel: Preview · Planner · Feedback · Chat (E.4, E.4b, E.5)

- **Feedback holds the Companion.** The tab keeps the name the writer
  gave it on 27 November ("incorporate our feedback updates from other
  sections in the Feedback tab"). Inside, top to bottom: the
  Companion's three views (This chapter · Whole book · Results), its
  sections as they are, then **From the Critique** and **From the
  Improve window**, then what the Feedback tab holds today (＋ Feedback,
  Import Readers' Comments…, Analysis).
  - "From the Companion", Feedback's first heading, is not drawn: the
    Companion's own sections are above it.
  - The Companion's widget is **moved**, not built again. Every stored
    word stays: section names, `feedback/sources_closed`, the stage's
    folding.
  - A section with nothing in it is shut and shows its one line when
    opened; it opens when it has something (E.4b). This is shown, not
    saved: a Companion section's open or shut is kept beside the
    project (`companion_state.json`), and only the writer's own click
    writes there. A section the writer has opened or shut is as they
    left it.
  - One coloured button: 🎯 Find the next fixes. Analyze is drawn plain.
  - **Everything that opens "the Companion" lands.**
    `_show_right_panel(widget)` is given a widget that is no longer a
    tab's page; one resolver (`panel_tabs.land`, E.4) finds the tab it
    is in, shows it, opens its section and scrolls to it. The old
    numbers 0 to 3 (`retired_screens.panel_tab`) still land.
  - Away from Write (`chat_side.Holder`, `panel_away`) the same tabs
    are shown, and the Whole-book Companion with no part open is
    Feedback's Whole book view.
- **Chat's head** shows the chats' chooser, Mode, the box, **Send**, 🎤
  and **More ▾**. More ▾ holds New chat, Clear, Delete, Compact, ＋ Arc
  event, 📌 Remember, 👁 Preview what is sent, and Prompt height ▸
  (taller, shorter, reset). Eleven buttons become three. Each button
  stays alive and its entry is read from it when the menu opens.
- **Preview is the first tab** (E.7). The panel opens on the tab it was
  left on; the first time, on Preview.

## The preview (E.6 to E.8)

**What it is.** A read-only picture of the part named at the panel's
head, as an export will lay it out. It changes nothing and stores
nothing in the project.

**Show as ▾** lists the looks for the subproject's kind. Each look is
made by the code that makes the export, so the two cannot drift.

| Kind | Look | Made from | Export… opens |
|---|---|---|---|
| Novel | **Manuscript page** | `standard_manuscript`'s own figures (Times New Roman 12, double spaced, 1 inch margins, half-inch indents, the heading a third of the way down, "Surname / TITLE / page" at the top, # for a break) | Export ▸ Publisher Ready |
| Novel | **E-book** | the chapter's XHTML and the style sheet `export_for_kindle` writes | Export for Kindle |
| Novel | **Printed page** | `print_manuscript.single_chapter_html` | File ▸ Print… |
| Video series (E.8) | Script, Two columns, Teleprompter, Printed page | `script_export`, `two_column_export.to_html`, `prompter_export.to_html` | that export |
| Podcast (E.8) | Transcript, Teleprompter, Printed page (a podcast has no Two columns export: question E.8 (a)) | `script_export`, `prompter_export.to_html` | that export |
| Editorial series, Journalism (E.8) | Article, Printed page | `article_export.to_html` | that export |

- **The look shown first** follows the subproject's publishing route
  (`publishing_goal.route_for`: agent → Manuscript page; self → E-book),
  until the writer chooses one. The choice is remembered for the kind,
  in the app's settings, not in the project.
- **It follows the writer.** It shows the part the panel names (E.7),
  is made again 800 ms after typing stops (2.5 seconds for a long Two
  columns, which Qt lays out in one go; E.11), and keeps the paragraph the
  cursor is in in view (E.7b). It works only while its tab is showing; with the tab
  hidden it costs nothing.
- **It is honest about what it is.** Printed page is exact: the same
  document the printer is given. Manuscript page is a likeness, line
  for line close, with "page 1 of about 14", because Word lays out the
  file an agent opens. E-book is a likeness in a narrow column, because
  an e-reader lays the text out itself. The tooltip of each look says
  which.
- **It shows only what the export writes.** No annotation, note,
  comment, source's contact or reader's name is drawn (the rule for
  every export). A test plants each and looks for it.
- **Export…** is a link at the top of the tab. It opens the export the
  look stands for, the one in the menus today.
- **No model.** The preview is the same at every tier.
- **No pictures of devices.** The page is drawn as a sheet on the
  panel's ground, in the page's token colour in both themes.

Not in the preview, each a question in the checklist's section 3: the
whole subproject from the start; a click in the preview moving the
cursor in the page; the preview in a window of its own; Vellum's book
styles chosen from pictures (a new feature the writer has not asked
for).

## Fewer standing words (E.9)

A sentence that is always on screen is kept where it tells the writer
what to do with an empty thing, and otherwise moves to the tooltip of
the thing it explains.

| Today | After E.9 |
|---|---|
| "Right-click chapter for more options", under the list | The list's tooltip. Its place is taken by **Find anything… Ctrl+K** if E.10 is built |
| The status line: Words · Total · FK grade · Reading ease · Grammar | "67 words · 84,210 in all". A click on it opens the rest and a click closes it; remembered |
| The DAILY TARGET box with no target ("Set one in Settings ▸ Writing Tools, or click here.") | One quiet link, **Set a daily target…**; the box is drawn once a target is set |
| The Planner's "Plan your chapter here. Planning data is NOT exported with your manuscript." | Shown while the plan is empty; then the Planner tab's tooltip |
| The two lines under Chat's Mode | The Mode chooser's tooltip |

A screen's one-line subtitle under its title stays where
[DESIGN.md](../design/DESIGN.md) draws one.

## Find anything (E.10; the writer said yes on 18 December)

One box, Ctrl+K, also Help ▸ Find anything… and the line under the
list. The writer types part of a name; it lists every action that has
those words, each with where it lives ("Review ▸ Checks ▸ Style
checks"), and runs the one chosen. With no second layout to go back
to, it is the answer to "where did … go?": anything not in view is one
search away, and the list teaches where it is.

- It is made by walking the live menus, the line's menus, the list's
  screen rows, the panel's tabs and Settings' pages. There is no second
  list of actions to keep.
- It lists names of controls only, never the writer's text.
- An action that is off is listed grey, with the reason its tooltip
  gives. It never runs an action whose owner has gone.
- It is a new control: rule 13 needs the writer's yes (section 3,
  E (c)). Without it the phase is complete; E.9 leaves the list's hint
  as a tooltip.

## What was built differently (E.11, 19 December)

Each is told, with why, in the Outcome of its piece. The parts above
are the plan; where the two differ, this holds.

- **The list** is in the main window's own box on every screen, Write
  too (E.2), not inside Write's page. The card's ▾ reads **Screens ▾**
  (E.2b).
- **The project is the top of the list** (E.13, the writer, 19 Dec: "the
  project needs to be the top of the hierarchy"). The tree has one root, the
  project's row. Under it, in this order: the project's screens, then every
  subproject, group heading and "＋ New subproject…". From E.2b to E.13 the
  project's rows were a small list of their own above the tree; that list is
  still built, empty and never shown, until E.12. The card keeps PROJECT,
  Screens ▾, ‹ List and the size line; the name is on the row only.
  The project's row has no arrow and is always open: Screens ▾ folds the
  project's screens and leaves the subprojects, which an arrow there could
  not do. World has an arrow of its own.
- **An empty first manuscript has no row** while the project has other
  subprojects (E.13): the project's row stands for it, and its whole
  right-click menu is in the project's, under **Main manuscript (empty) ▸**.
  While it is the open one, Write, Plot, Revise, Publish and Studio are rows
  under the project. One part, or a draft, and it has its row again.
- **Prose Profile and Visuals** are under the project only (E.13): neither
  has a choice of subproject to be opened with.
- **A video series with nothing written opens on the Studio** (E.13, the
  writer, 19 Dec): clicking its row to switch to it, or opening a project on
  it. Clicking the row again shows Write. Every other click is as it was.
- **A novella's chip says Novella** (E.13), also in a project where every
  subproject is a Novel, and so does Kind ▸ (20 Dec). What is stored is
  unchanged.
- **A long name takes two lines** (20 Dec, `long_names.py`): whole words, the
  chip on the second; when two are too few the end of the name is what
  shows. A short name's row is as it was.
- **One click on a part shows Write** (E.2b); it took two before.
- **The room rule** uses 420 px or the screen's own least width,
  whichever is more: 496 px in Nocturne, set by Attributions. Coming to
  a screen with the list and the panel both open, the list stays.
- **The line** (E.3): 🔊 Read Aloud is an entry with its own menu. When
  the line is narrow the four menus fold first, then the font and size,
  then the style and Improve.
- **Feedback** (E.4) starts with your own entries, under + Feedback;
  the small heading COMPANION is over the Companion's part.
- **A section clicked by the writer** is as they left it; Next fixes is
  never shut for being empty (E.4b).
- **The chat's eleven buttons** (E.5): Send, 🎤 and More ▾ are in view.
  Prompt height's entry says how many lines.
- **Preview** (E.7): with it or Chat in front the panel stays open from
  part to part; with Planner or Feedback it shuts, as before. With no
  part open the panel starts on Chat until another tab has been used.
- **The status line** (E.9) is text that can be clicked, with the
  figures of what is selected while something is.
- **Find anything** (E.10) was built on the writer's yes. It lists the
  line's four menus and not Home's own tools, and no menu of the
  writer's own words.

## What is stored

**Nothing in a project.** No project file, side file or folder is read
differently or written by any E piece. A project opened and saved on
the branch is byte for byte what the main line would have saved, and a
test in every piece proves it on J's from-before fixtures.

**In the app's settings** (`ui_kit._settings()`, the store the window
already uses), new keys only. The app on the main line never reads
them.

| Key | What |
|---|---|
| `layout/told` | the "where things went" notice has been shown |
| `layout/list_open` | the list shown or closed |
| `layout/project_rows_open` | the project's rows open or closed |
| `layout/panel_tab` | the panel's tab last used, by name |
| `layout/status_open` | the status line open or closed |
| `preview/look/<kind>` | the look last chosen for a kind |

Every key the main line uses (`write/ribbon_tab`,
`screen_groups/last/…`, `screen_windows/…`, `feedback/sources_closed`,
`project_title/last`) is left as it is. The branch reads those that
still mean something and writes none it no longer uses, so the writer
can run the main line's app and the branch's on the same computer.

## What every thing a writer can do today becomes

The capability list (rule 11). E.1 writes it out in full from the
running code as `tests/data/layout_capabilities.json`; every later
piece ticks its lines with a test; E.11 runs them all. Each line says
how a program finds the thing itself (`find`: a tab's key, a widget's
name, a menu entry's path), not where it is drawn, so the same line
holds before and after a piece moves it. `scripts/layout_capabilities.py`
gives the one walker (`walk`) and the one check (`reachable`: in view,
in a menu, hidden or gone); no piece writes its own. The tables above
are its headings. The lines that are not obvious:

| Today | On the branch |
|---|---|
| Right-click a main tab ▸ Open … in Its Own Window | Right-click its row |
| Drag the subproject's tabs into another order (never stored) | Gone; the rows have one order (E (p)) |
| Ctrl+B (Toggle Chat), Ctrl+\ (the panel), ✨ Chat on the main toolbar | Unchanged (Toggle Chat is Ctrl+Shift+C since SP.17 (e), 21 Dec: Ctrl+B is Bold) |
| The main toolbar (name, Save, Export, Chat, Settings) | Unchanged (section 3, E (f)) |
| Every menu of the menu bar, every right-click menu | Unchanged |
| The breadcrumb over the page, and over each screen | Unchanged |
| Companion on the ribbon (D.13c: a toggle, drawn as on while the Companion is open) | ◧ Panel, which is drawn as on while the panel is open; "Where you left off" is the first section in Feedback |
| A code path that shows a ribbon tab | Opens the menu of that name |
| A code path that shows the Companion, by widget or by number | Lands on Feedback, at its section |
| Revise's two inner tabs (Critique · Attributions) | Unchanged, inside Revise |
| Planner's five tabs, Plot's six, the Companion's three | Unchanged |

## The dangers, each with a test in the piece named

1. **A screen row is taken for a part.** Prev, Next, ↑, ↓, a drag, the
   stage box for several chapters, Move to ▸, `where(item)`, the hidden
   `chapter_list`, J.4's groups: each is run on a list with screen rows
   and must answer as it does without them. (E.2b)
2. **The tree is rebuilt and the rows are gone.** One function puts
   them back after every `rebuild`, as `project_title.mark_row` and
   J.4's `arrange` do. (E.2b)
3. **A click on a screen row changes the open part or marks the
   project changed.** It must change neither. (E.2b)
4. **The list is closed and there is no way to a screen.** The strip is
   on every screen, at start too. (E.2)
5. **The rows cannot be built.** The tab lines show for that run.
   (E.2b)
6. **A count on a hidden button goes stale in its menu.** Menus are
   read from the buttons when they open. (E.3, E.5)
7. **A later piece adds a tool and it never shows.** A test adds a
   stand-in button to each ribbon page, a stand-in tab to the main
   window and a stand-in section to the Companion, and finds each in
   its new place. (E.2b, E.3, E.4)
8. **Something opens "the Companion" and nothing shows.** Every caller
   of `_show_right_panel` found in the code is run and must end on a
   widget that is visible. (E.4)
9. **The Companion is built twice, or its background work lands on the
   one that is not shown.** It is moved; the object is the same before
   and after. (E.4)
10. **The preview makes typing stutter.** It is never in the typing
    path, works only while showing, and a 10,000-word part is measured
    and the figure written down. (E.7 measures; E.7b acts on it)
11. **The preview writes.** It works on copies; after it is made the
    project is not "modified" and no file's bytes differ. (E.6, E.7,
    E.7b)
12. **The preview shows something private, or fetches something.** A
    test plants each private field; the view opens no link and loads
    nothing from outside the project. (E.6, E.7)
13. **The preview and the export drift.** Each look is made from the
    export's own function or figures; a test changes a figure in one
    place and sees both follow. (E.6)
14. **Find anything runs something it should not.** Only live, enabled
    actions; nothing from a window that has closed. (E.10)
15. **A test that pinned the old drawing is changed and its capability
    goes unproved.** Every test a piece changes is listed with the
    capability line it now proves; E.11 checks no line is without a
    passing test. (every piece, E.11)
16. **The list, the panel and a screen do not fit at 1024 × 600.** The
    room rule above, drawn at the four sizes in both themes. (E.2,
    E.11)
17. **The app is left half done between two pieces.** Each piece ends
    with every capability line reachable, whichever pieces are built;
    a test walks the list after each. (every piece)

## Rules every phase E piece follows

These are the rules of [README.md](README.md) and
[CLAUDE.md](../../CLAUDE.md), said for this phase.

1. **No feature goes.** Each piece ticks its lines of the capability
   list with tests. A line that cannot be ticked stops the piece. The
   one thing that goes is named above (dragging the tabs' order).
2. **The same parts, drawn differently.** No piece builds a second
   copy of a screen, a tool, a menu or a list of them. It hides, moves
   and reads what is there, and the names other code uses stay.
   Nothing is moved to another screen.
3. **The old drawing is hidden, not torn out,** until E.12. A piece
   that stops drawing something leaves it built.
4. **Nothing in a project is stored, renamed or read differently.**
   Byte for byte on the from-before fixtures, in every piece.
5. **A changed test is listed.** A test that pinned the old drawing is
   changed to prove the same capability in its new place, and the
   Outcome names it and says why. No test is deleted without one that
   proves the same thing.
6. **Counts.** `screens_baseline.json` is changed in place by the piece
   that changes a screen, with the old figure and the date in its
   `_about`, as that file has always done. What decision 41 allows:
   `top_level_tabs` 9 → 0 shown, the list's screen rows, Write's
   `inner_tabs` 5 → 0, the panel's four tabs with Preview in the
   Companion's place. A figure that reads higher than before (the
   line's menus are counted where the ribbon's hidden tabs were not)
   is said plainly in the Outcome and in section 3, and the writer
   agrees it at the part's gate.
7. **Fits 1024 × 600 and 150% scaling,** in both themes, the list and
   the panel open and closed.
8. **The style is kept.** Tokens, fonts, corners and line icons from
   the theme (`styles.T`, `fonts.give`, `ui_parts`, `ui_kit`); no
   colour value in a screen; no icon-only button; one coloured main
   button a screen. A session reads [DESIGN.md](../design/DESIGN.md)
   whole. Where a mock shows tabs above the screens, the app now
   differs from the mock by the writer's request (README decision 41);
   E.11 draws the new frame into DESIGN.md.
9. **Words follow the kind** (`project_kind.say`, `kind_words`,
   `subproject_words`). Every new text of the phase is in
   `src/ui/layout_words.py` (E.1), so none is written twice.
10. **Large files get call lines only:** `main_window.py`,
    `manuscript_editor.py`. New code goes in the modules each brief
    names.
11. **No model.** No E piece sends a request. Nothing in the phase
    needs the box.
12. **Narrow rows:** details wrap, titles elide, buttons get shorter
    words before they wrap.

## The branch

The writer asked for the phase "in its own feature branch". A session
never changes git state (CLAUDE.md), so:

- **The writer makes the branch** after J.14, from a commit that holds
  all of phase J, and says its name when starting E.1 ("Do E.1 on
  branch …").
- **E.1 writes the name here:** `branch: look_and_feel_v4`, and the
  commit it was made at: `from: 863faaced6b6b8856b370d25f81f5dcad8848562`
  (19 Dec, E.1). Phase SP (rounds 226 to 237) was not committed then; it
  changes no screen, so the commit's layout is the one E.1 recorded.
- **Every E session first runs** `git branch --show-current` (it reads
  git and changes nothing). If the answer is not the name above, it
  stops and says so.
- **Rounds on the branch are headed "Round E-1", "Round E-2", …** in
  the checklist, so they cannot collide with rounds taken on the main
  line meanwhile.
- **Work on the main line while the branch is open** changes the
  shared files (README, checklist, CLAUDE.md, later briefs). The
  writer merges the main line into the branch before a piece, or builds
  nothing else until the branch is merged (section 3, E (g)).
- **"The commit the branch was made at"** is the layout as it was.
  E.1 records it (the capability list, the pictures, the counts).
  E.11 unpacks it into a scratch folder (`git archive <commit> | tar
  -x -C <scratch>`, which reads git and changes no git state) to prove
  that code still opens a project and the settings the branch wrote.

## The pieces

| | Piece | Size | Needs |
|---|---|---|---|
| **1. The frame** | | | |
| E.1 | The ground: today written down | S–M | J.14 |
| E.2 | The list beside every screen | M | E.1 |
| E.2b | The screens are rows of the list | M | E.2 |
| E.3 | One line of tools | M | E.1 |
| **2. The panel** | | | |
| E.4 | Feedback holds the Companion | M | E.1 |
| E.4b | Empty sections shut | S | E.4 |
| E.5 | The chat's head: three buttons and More | S | E.1 |
| **3. The preview** | | | |
| E.6 | The preview: what a page will look like | M | nothing (it can be built at any time; first, if the writer wants the preview early) |
| E.7 | The Preview tab | M | E.4, E.6 |
| E.7b | The preview follows the typing | S–M | E.7 |
| E.8 | The preview for the other kinds | M | E.7 |
| **4. Quiet, and done** | | | |
| E.9 | Fewer standing words | S–M, repeatable | E.2b, E.4b |
| E.10 | Find anything (only on the writer's yes) | M | E.2b, E.3 |
| E.11 | Sweep for phase E | M, repeatable | all |
| E.13 | The project at the top of the list (asked for 19 Dec; before E.12) | M | E.11 |
| E.12 | The old drawing taken out (only after the part 4 gate) | S–M | E.11, E.13 |

Each part ends with a gate the writer passes before the next starts
([checklist.md](checklist.md), section 2). No piece stores anything in
a project.

## Found while planning, and not in these pieces

Each is in the checklist's section 3 with a recommendation.

- **The main toolbar** (the project's name, Save, Export, Chat,
  Settings) is a band of its own, and each of the four has a menu entry
  and a key. It is left as it is.
- **Two menus are called Review:** the menu bar's (the critiques and
  the consistency check) and the line's Review ▾ (Checks, Read Aloud,
  Analyze, Write a draft). The ribbon's tab and the menu share the name
  today; side by side as two menus they are easier to mix up.
- **Revise opens on a grid of ten columns.** It could open on its one
  line of verdict and the next three fixes, the grid a click away.
- **The screens' titles and the rows' names differ:** the Plot row
  opens "Story Planning", Revise opens "Writing Critique & Reports",
  Publish opens "Agent Management & Publishing".
- **Inner tabs are left:** the Planner's five, Plot's six, the
  Companion's three.
- **Focus, the page alone,** is not built: with the list and the panel
  each one click from closed, Write is already the line, the page and a
  word count.
- **A narrow Nocturne button:** 📌 Remember is 76 px for a 91 px label
  in the chat at 1440 × 900 and 150% (first written down in J.4b's
  Outcome; still there on 15 December). E.5 folds that button into
  More ▾, which ends it.
