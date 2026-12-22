# One project, its subprojects (phase J): the design

Written 10 December 2026, from the writer's request and their answers the
same day. No code was changed in writing it. Every phase J brief
(`pieces/232-…` to `pieces/245-…`) builds to this file; a session reads it
whole before its piece.

## What the writer asked for

> "ensuring backwards compatibility, we need to create synergy in the app.
> we currently have manuscripts, podcasts, and other types. lets organize
> around projects in the left sidebar and, ensuring we keep the style, we
> can add subprojects. novellas would become a subproejct. … each
> subproject to a proejct could be any type. clicking on the subproject
> changes the UI to match instead of completely changing everything. the
> main projects worldbuilding, characters, and encyclopedia are still
> relevant to each subproject. we should allow users to bring in plots,
> writing, and information from each of the other sub-projects. … ENSURE
> backwards compatibility. ENSURE content is not overwritten. ENSURE that
> the style is kept."

Their answers to the planning questions, 10 December:

| Asked | Answered |
|---|---|
| What the sidebar lists | **The open project** with its subprojects. Other projects are opened from File, as today. |
| The main manuscript | "lets have the main project be a **title layer** in the sidebar since sub-projects live underneath. users click the title to get to the main project elements like the overall timeline, worldbuilding, and characters." |
| The plot | "**own plot**. however, we should be able to **bring in the plot from other sub-projects**. the sub-project plots should also be **used as context when useful**. to help, the main project should keep a **timeline (the one in worldbuilding)** which should connect events, descriptions, and what it does as well as the individual sub-projects and plots within them. this is not required. each sub-project could technically be its own plot." |
| What "bring in" does | **Let the model read them. Show beside, read-only.** "ensure **linked plots update as the owning project updates them**". (A copy was offered and not chosen.) |
| How much of a plot can be linked | **The whole plot or chosen parts.** |
| Levels | **One level, with groups:** a named heading in the sidebar; the heading is only a label. |
| Another project file | **Yes, as a copy:** "Add a project as a subproject…", a preview first, the other file never changed. |
| What a model reads by default | **Linked ones, others a tick away.** |

## What is there already

Most of the machinery exists. Phase J changes how it is drawn and adds
what is missing; it does not rebuild it.

- **Subprojects are stored today** (`WriterProject.subprojects`,
  `Subproject`, `src/models/project.py`). On screen they are "novellas".
  `project.manuscript` is always the open one; **on disk `manuscript` is
  always the main one**, so an older version of the app opens the file.
- **Each has a kind of its own** (G.1): Novel, Video series, Podcast,
  Editorial series, Journalism, in `<project>.kind.json` ▸
  `"manuscript_kinds"`. One lookup, `project_kind.kind_of(project)`,
  answers for the open one; words, checks, minutes, reports, packages and
  exports follow it.
- **One tree at the left** (D.10, `src/ui/manuscript_tree.py`) lists the
  main manuscript, each novella and their chapters, with every action on
  a right-click. Since N.5 it sits beside every screen in a window
  1280 px wide or more (`src/ui/chapters_away.py`), under a head card
  with the project's name (`write_frame.ChaptersHead`).
- **Characters, World (with History & Timeline and the Encyclopedia) and
  the Plot are the project's**, shared by every manuscript.
- **Across manuscripts today:** Move to ▸, Adapted from ▸, Adapt into ▸,
  Said before ▸, From the earlier books, Order in the series…, the
  release calendar. None copies text; none links a plot.

**What is missing,** and so what phase J builds:

1. The sidebar is a list of manuscripts under a card. The writer wants
   the **project as the title**, subprojects under it, each visibly of its
   kind, in **groups**.
2. Some screens and figures do **not follow the open subproject** (found
   in the audit: the Publish package is not refreshed on a switch; every
   subproject's publishing goal is a novella's, so a podcast gets a
   novella's typical lengths; the head card counts in "words" for a timed
   kind; "novella" is written straight into about 45 texts).
3. There is **one plot for the whole project**. The writer wants one for
   each subproject, linked across subprojects, with the project's
   timeline tying them together.
4. Nothing shows another subproject **beside** the one being written.
5. A model working on one subproject is told nothing of the others
   except through the chat's search.
6. A separate project file cannot be brought in.

## The words

- **Subproject** is the word on screen for every piece of writing a
  project holds, whatever its kind. It replaces "novella" (and the kinds'
  "Season" and "Series") in the sidebar, its menus and its boxes. A
  kind's own words stay inside its screens ("Episode", "Article",
  "minutes").
- **The first subproject** is what the code and the file call the main
  manuscript. Nothing stored is renamed: `manuscript`,
  `active_subproject_id`, `Subproject.kind` (`"novella"`), the
  `subprojects/` folder and every side file's `"main"` key stay.
- A name the writer gave ("The Fall", "Novella 1") is never changed.
- All of these words come from one place, `src/ui/subproject_words.py`
  (J.2), so no text is written twice.

## The sidebar

At 1440 wide, in Nocturne. The same widgets in Light, plainly drawn.

```
┌ PROJECT ─────────────────┐   the title layer: click for the project's
│ Teller County            │   own things (Story ▸ World)
│ 3 subprojects · 84,210 w │
│ Characters · World ·     │   links to screens the app has today
│ Timeline · Encyclopedia  │
└──────────────────────────┘
 ‹ Prev            Next ›
 ▾ The Storm            12      the open subproject: its parts under it
    ● 1. The Pier
      2. Low Water
 ▸ The Fall              5
 NIGHT SHIFT                    a group: a heading only
 ▸ Season 1   PODCAST    8      a kind chip when the project mixes kinds
 ▸ Season 2   PODCAST    3
 ＋ New subproject…
 [+ Chapter]  [↑] [↓]
 Daily goal ▬▬▬▬░░
```

- **The title layer** is the head card that is there today, with the
  project's name as its title. A click goes to the project's own
  screens: Story, on World or Characters, whichever was used last (World
  the first time). The four links go to Story ▸ Characters, Story ▸
  World, World's History & Timeline section and World's Encyclopedia
  section. They are links to screens that exist; no screen is added and
  no control moves. The card is drawn as chosen (the violet edge of a
  chosen card) while Story ▸ Characters or Story ▸ World is showing, and
  the open subproject's row is drawn as chosen otherwise.
- **The title's right-click** holds what is about the whole project:
  New subproject…, New group…, Add a project as a subproject… (J.12),
  the project critique and the continuity check. Each of these that is
  on a row's menu today stays there too (rule 11).
- **A subproject row** is today's manuscript row: its name, a count of
  its parts, and a chip with its kind when the project holds more than
  one kind. A click opens it and the screen in front redraws for its
  kind; nothing else changes. Its right-click keeps every entry it has.
- **A group** is a heading row in small capitals over its members. It
  holds no writing and has no kind. Collapsing it is remembered.
- **Narrow** (rule 12, and the narrow-rows rule): a name elides, the chip
  goes first ("PODCAST" → "POD" is not allowed: the chip is dropped and
  the kind is in the tooltip), then the count. The links wrap onto two
  lines; under 200 px they become one "Project ▾" menu with the same
  four entries. No icon-only buttons.
- **A project with one subproject** (every project made before phase J
  that has no novella) shows the title card, its one row and
  "＋ New subproject…". No chip, no group, and none of phase J's other
  controls: there is nothing to bring in or read from.

*19 Dec (phase E, E.2 and E.2b): the list is beside every screen, in both
themes at every width, and can be closed (‹ List, List ›). The card's line
of links is no longer drawn: Characters, World, Timeline, Encyclopedia,
Prose Profile and Visuals are rows under the card, opened and closed by
Screens ▾, and Plot, Revise, Publish and Studio are rows under the open
subproject, above its parts. A click on a part shows Write. The design is in
[simple_layout.md](simple_layout.md).*

*19 Dec (E.13): the project is the first row of the tree and everything is
under it, its screens first. A first manuscript with nothing in it has no
row while there are other subprojects; the project's row stands for it. A
novella's chip says Novella in every project; `Subproject.kind` is as it
was.*

## What follows the subproject, and what is the project's

| The project's (the same whichever subproject is open) | The subproject's (changes when another is opened) |
|---|---|
| Characters / People | Its parts (chapters, episodes, articles) and their plans, drafts and backups |
| World: every section, the maps, History & Timeline, the Encyclopedia | Its kind, and so its words, checks, minutes or words, reports, packages, exports |
| Story memory, the style sheet, the dictionary | **Its plot** (from J.5) |
| The Prose Profile (genre, tone, voice; a voice per format since G.13) | Its Critique, readiness, stages, Next fixes |
| Generated pictures (Visuals) | Its publishing route, package and sweep |
| Chat sessions | What its models read from other subprojects (J.10) |
| The Studio's character references and video editor sessions | **Its Studio** (from B.1): its cards, the lines between them, its decks and its look; what it links, copied and reads from the others |

"Clicking on the subproject changes the UI to match instead of
completely changing everything" is proved by a test (J.3): on a switch,
no screen is built again, the World and Characters screens are not
touched at all (the same widgets, the same selection, the same scroll
place), and each screen that follows the subproject redraws once.

*11 Dec (J.4b, decision 37): the main tabs now follow this table, on two
lines: the project's (its name, then Characters · World · Prose Profile
· Visuals) over the open subproject's (its name, then Write · Plot ·
Revise · Publish · Studio). "Story ▸ Plot" and "Story ▸ World" in this
file now mean the Plot tab and the World tab.*

*12 Dec (phase B planned, decision 39): the Video Studio moves to the
right-hand column. From B.1 each subproject can have a Studio of its
own (its cards, the lines between them, its decks and its look);
character references stay the project's. The design is in
[subproject_studios.md](subproject_studios.md). Until B.1 is built the
table above is as the app is.*

*16 Dec (B.11): built (B.1 to B.10); the table above now says so. A
subproject from before B.1 shares the first subproject's Studio until
the writer gives it one of its own; a subproject made since has its own
from the start. Every card is still in the project file's one
`video_studio`; `<project>.studios.json` says which Studio a card is in.
In a Video series the line reads Write · Studio · Plot · Revise ·
Publish (B.3).*

*19 Dec (phase E, E.2b): the two lines of tabs are gone from the window.
The same table is now the list itself: the project's screens are rows under
its card, the open subproject's are rows under its own, above its parts
(Studio first in a Video series). What follows a switch is unchanged.*

## Stored: two new files, written only when used

Both are named the R.7 way (`state_files.own_path`), read and written
with `safe_store` (a temporary file swapped in; an unreadable file is set
aside and the writer told, never treated as empty), stamped
`"version": 1`, and **keep every key they do not know** (a file is read
whole, the known keys changed, and the whole written back). A project
that uses none of phase J has neither file, and its project file is byte
for byte what it was.

### `<project>.subprojects.json` (`src/data/subproject_store.py`, J.4)

```json
{
  "version": 1,
  "groups": [
    {"id": "g3f1", "name": "Night Shift", "members": ["a1b2c3d4", "e5f6a7b8"]}
  ],
  "plot_links": {
    "a1b2c3d4": [
      {"from": "main", "all": true},
      {"from": "e5f6a7b8", "events": ["ev1"], "subplots": ["sp1"], "promises": ["pr1"]}
    ]
  },
  "timeline": {
    "<historical event id>": [
      {"scope": "a1b2c3d4"},
      {"scope": "main", "event": "<plot event id>"}
    ]
  },
  "reads": {"a1b2c3d4": {"on": ["e5f6a7b8"], "off": []}},
  "added": [{"scope": "9c8d7e6f", "from": "Harrow Road.writerproj", "when": "2026-12-20"}]
}
```

Scopes are the keys every side file already uses: `"main"` for the first
subproject, a subproject's id for the others
(`readiness_state.scope_key`). A key naming a subproject that is gone is
kept and ignored, as the other side files do.

### `<project>.plots.json` (`src/data/plot_store.py`, J.5)

```json
{
  "version": 1,
  "plots": {
    "a1b2c3d4": {"shared": false, "plot": { …a StoryPlanning, as the project file writes one… }}
  }
}
```

The plots have a file of their own so that nothing else written beside
the project can damage them. A second copy of each plot is written into
the subproject's own `subprojects/<id>/subproject.json` (which exists
today as a recovery copy), under `"plot"`; if the plots file is missing
or unreadable and that copy is there, it is used and the writer is told.

*As built (J.5): the copy is used when the plots file is **unreadable**;
when it is **missing**, every subproject shares, as the J.5 brief said,
and the copy is kept (question J.5 (c)). Beside `"plot"` the copy holds
`"plot_shared"`, so a subproject set to share again is recovered
sharing.*

## A plot for each subproject

**In the project file `story_planning` is always the first subproject's
plot,** exactly as `manuscript` is always the main manuscript. In memory
`project.story_planning` is the **open** subproject's plot, exactly as
`project.manuscript` is the open manuscript. The 204 places in 45 files
that read `project.story_planning` then read the right plot without being
changed.

Three states, so that no project changes under the writer:

| A subproject | Its plot | How it is stored |
|---|---|---|
| made before J.5, or by an older version of the app | **shares the first subproject's plot**, editable there, exactly as today | nothing: it has no entry in `plots.json` |
| made from J.5 on, or given a plot of its own | **its own plot** | an entry with `"shared": false` |
| given its own, then set to share again | shares again; **its own plot is kept**, unseen, and comes back if chosen again | the entry with `"shared": true` |

- An existing project is **offered** the change, never given it (rule 11,
  "defaults do not flip"): one quiet line on Story ▸ Plot of a sharing
  subproject, "The Fall shares The Storm's plot. Give it a plot of its
  own…". Saying yes starts it with an empty plot and **links the whole of
  the plot it was sharing**, so everything it showed is still there, and
  every chapter's link to a subplot or a plot event still leads
  somewhere.
- An older version of the app opening the project reads `story_planning`
  (the first subproject's plot) and shows it for every novella, as it
  always did. It never opens `plots.json`. A subproject's own plot is not
  seen there and is not lost.

**The dangers, each with a test in J.5 or J.6** (rule 15):

1. *A save while another subproject is open writes its plot over the
   first one's.* The dump is canonical: `story_planning` on disk is
   always the first subproject's, whatever is open.
2. *The Plot screen's unsaved edits land in the plot of the subproject
   just switched to.* The Plot screen is read back into the outgoing plot
   before the switch, as the outline panel is today
   (`_on_subproject_about_to_switch`).
3. *A model's plot event, asked for in one subproject, arrives after the
   writer opened another.* A result lands in the plot it was asked for
   (the scope is taken when the request starts), or is offered, never
   dropped into the open one blind.
4. *A critique or a check of a subproject that is not the open one reads
   the open one's plot.* Every reader that works inside
   `project_kind.as_manuscript(project, scope)` takes its plot from
   `subproject_plots.plot_of(project, scope)`.
5. *The plots file cannot be read.* It is set aside and the writer told;
   the recovery copies are used; a plot is never replaced by an empty
   one.
6. *A subproject is dropped.* Its entry in `plots.json` is kept (dropping
   archives the folder today; the plot stays with it), and links to it
   from other subprojects are kept and shown as "no longer here".

## Linked plots

A subproject can **bring in** another subproject's plot: all of it, or
the events, subplots and promises the writer ticks.

- A link is a **reference**, stored in `subprojects.json` ▸
  `"plot_links"`. Nothing is copied. What is drawn is read from the
  owner's plot each time, so **it updates as its owner changes it**.
- Linked items are drawn in the borrowing subproject's Plot screen, in
  their own group headed "From The Storm", each with a chip naming its
  owner. They cannot be edited there. **Open in The Storm** goes to the
  owner with the item chosen; **Show beside** opens it read-only (J.9);
  **Remove the link** unlinks and deletes nothing.
- An item its owner deleted is no longer drawn. The link is kept, and one
  quiet line says "1 linked event is no longer in The Storm · Remove the
  link".
- A link brings the owner's **own** items only, never what the owner has
  linked from a third. There are no chains and so no circles.
- Linked items count as part of the subproject's plot wherever the plot
  is read for it: a chapter's link to a subplot, the Planner's plot
  events, the Critique's plot report, a model's context. One function
  answers, `plot_links.with_linked(project, scope)`.
- **Bring in ▸** on Story ▸ Plot is the one control added. It is not
  shown in a project with one subproject.

## The project's timeline

World ▸ History & Timeline is the project's overall timeline
(`WorldBuilding.historical_events`; each has a description and
consequences, "what it does"). Phase J lets it **connect** to the
subprojects and to the plots in them. It is optional: nothing changes
for a writer who never uses it.

- A timeline event's box gains **Appears in ▸**: tick a subproject, or
  one of its plot events or subplots. The list shows a chip for each
  subproject an event appears in, and can be filtered by subproject.
- A plot event gains **On the project's timeline ▸**: connect it to a
  timeline event, or **Add to the project's timeline**, which makes a
  timeline event from its title, description and outcome (the date left
  for the writer).
- The connections are stored in `subprojects.json` ▸ `"timeline"`, by the
  timeline event's id. Nothing is added inside `worldbuilding`.
- A subproject's connected timeline events are given to a model with its
  plot (J.10).

## Beside, read-only

One window, **Beside**, shows another subproject's part or plot while
the writer works, without switching to it (`src/ui/beside_window.py`,
J.9). It is never editable; text can be selected and copied as in any
read-only box. It is agreed under rule 13 by the writer's request, as the
beat window was (decision 29). It opens from a part's right-click in the
sidebar (**Show beside**), a subproject's right-click (**Show its plot
beside**) and a linked plot item.

## What a model reads from the other subprojects

- **Reads from ▸** on a subproject's right-click lists the other
  subprojects, ticked for the ones its models are given. **Ticked by
  default:** those it links a plot from, and those any of its parts is
  Adapted from. Every other is a tick away. Stored only when the writer
  changes a tick (`"reads"`).
- **What is given** (`src/ai/subproject_context.py`, J.10): for each
  ticked subproject its name and kind, its plot in outline, the stored
  summaries of its parts (the story so far, the chapter digests: no
  model is asked to make them), and the project's timeline events
  connected to either. Fitted to the model's room by `context_budget`,
  compact for a model on this computer.
- **Never given:** a private field (how to reach a source, private notes,
  anything off the record, readers' names), as everywhere else; a part
  the spoiler guard holds back (G.12).
- It is shown as what it is: the chat's context preview lists "From
  other subprojects".
- **Measured before it is on** (J.11), on the box and on Gemma 4, for
  the chat, drafting and the critique. A use stays on only if answers
  are no worse with it than without (the rule of A.53).

## Add a project as a subproject

**File ▸ Add a project as a subproject…** (also on the title's
right-click) takes another `.writerproj` and copies it in (J.12, J.13).

- **The other project is never changed.** It is copied to a scratch
  folder and read from there; its own file and folder are opened only to
  be copied.
- **A preview first,** and Cancel changes nothing: what will be made (a
  subproject for its main manuscript, one for each of its novellas,
  under a group named after it), each with its kind, its parts, their
  plans and drafts, and its plot as the new subproject's own plot; and
  what is **not** brought (critique history, readiness results, ratings,
  packages, the Video Studio), said in a line. *(B.11: still so after
  phase B. Each subproject the add makes has a Studio of its own, empty;
  the other project's cards and their files are not brought, since its
  `<project>_video_studio` folder would have to be copied. Question
  J.12's note in subproject_studios.md, "Found while planning".)*
- **Its characters and world entries are offered one by one** (J.13). A
  name the project already has: **Keep mine · Keep both · Fill in what
  mine lacks**. Nothing of the project's is replaced.
- Chapter ids that clash are given new ones, as a move does today
  (`chapter_move`).
- Undo is offered until the next save, as for a move, and only takes
  away what the add made.

## Rules every phase J piece follows

These are the rules of [README.md](README.md) and
[CLAUDE.md](../../CLAUDE.md), said for this phase.

1. **A project from before phase J opens, looks and saves as it did,**
   apart from the three things the writer asked for: the head card is
   the project's title with its four links, "＋ New novella…" reads
   "＋ New subproject…", and the sidebar's menus and boxes say
   "subproject". A Novel project's file is byte for byte unchanged by
   open, save and reopen; a test in every piece proves it. Neither new
   file appears until the writer uses the thing that needs it.
2. **Nothing stored is renamed or moved.** No piece changes
   `save_project`, `load_project` or a chapter's save and load except
   J.5, whose stated job is the plot.
3. **Nothing is overwritten.** Bringing in links; adding a project
   copies in beside what is there; a plot of its own never replaces the
   shared one. Deleting asks first.
4. **No feature goes.** Every entry of the tree's menus, the hidden
   `subproject_tabs` and `chapter_list` that other code drives, Move
   to ▸, Adapted from ▸, Adapt into ▸, Order in the series…, Kind ▸: all
   stay. Each piece that touches the sidebar carries a capability
   checklist.
5. **The style is kept.** Nocturne and Light; colours, fonts and corners
   from the theme's tokens (`styles.T`, `fonts.give`, `ui_parts`,
   `ui_kit`); no colour value in a screen; line icons, never an
   icon-only button; one coloured main button a screen. A phase J session
   reads [DESIGN.md](../design/DESIGN.md) whole. J.1 corrects its Write
   drawing.
6. **Counts.** A Novel with one subproject: no count rises above
   `screens_baseline.json`. What phase J adds (Bring in ▸, the Beside
   window, Reads from ▸, Appears in ▸) is agreed by the writer's request
   (README decision 34), is shown only in a project with more than one
   subproject, and is recorded under the baseline's hybrid entries.
7. **Fits 1024 × 600 and 150% scaling,** in both themes; the harness's
   hybrid sample (`scripts/kind_samples.build_hybrid`) is the phase's
   sample project.
8. **Large files get call lines only:** `main_window.py`,
   `manuscript_editor.py`, `plot_manager.py` (3,972 lines). New code goes
   in the new modules named in each brief.
9. **Models are the writer's choice.** Everything in phase J works with
   no model; J.10 and J.11 add to a model's work and use the task's model
   from Settings.
10. **The writer's projects are never written by a session.** J.5, J.12
    and J.13 touch stored data: the writer takes a checkpoint and runs
    `scripts/check_project_safety.py` on both projects before trying
    them.
11. **"From before" and "the code from before phase J".** J.1 saves four
    projects with the code as it is before the phase
    (`tests/fixtures/before_phase_j/`) and notes the commit. A test of
    "a project from before opens unchanged" opens a copy of one of
    them. A test of "a project saved now opens in the older code"
    unpacks that commit into a scratch folder (`git archive <commit> |
    tar -x -C <scratch>`: it reads git and changes no git state) and
    loads the project with it in a separate Python process. If the
    working tree held uncommitted work when J.1 started, the commit is
    older than the fixtures; that is fine: it is still an older version
    of the app, which is what the test is for.

## The pieces

| | Piece | Size | Stores | Needs |
|---|---|---|---|---|
| **1. The sidebar** | | | | |
| J.1 | The project as the title, its subprojects under it | M | nothing | D.10, N.5, G.1 |
| J.2 | "Subproject": the words, the new-subproject box, the right length | M | nothing | J.1 |
| J.3 | Everything follows the subproject | M | nothing | J.1 |
| J.4 | Groups in the sidebar | S | `subprojects.json` (new) | J.1 |
| **2. Plots** | | | | |
| J.5 | A plot for each subproject: how it is held and stored | M | `plots.json` (new); the project file unchanged | J.4 |
| J.6 | A plot for each subproject: on screen and for every reader | M | nothing new | J.5 |
| J.7 | Linked plots | M | `"plot_links"` | J.6 |
| J.8 | The project's timeline ties them together | M | `"timeline"` | J.7 |
| **3. Across subprojects** | | | | |
| J.9 | Beside, read-only | M | nothing | J.7 |
| J.10 | What a model reads from the other subprojects | M | `"reads"` | J.7, J.8 |
| J.11 | Measured, then drafting and the critique | M | nothing | J.10 |
| **4. Bring in a project, and the sweep** | | | | |
| J.12 | Add a project as a subproject: the writing, the plans, the plot | M | the project (a copy in) | J.5, J.4 |
| J.13 | Add a project as a subproject: its people and its world | M | the project | J.12 |
| J.14 | Sweep for phase J | M, repeatable | nothing | all |

Each part ends with a gate the writer passes before the next starts
([checklist.md](checklist.md), section 2).

## As built (J.14, 16 December)

The sweep read this file against what J.1 to J.13 built. Where they
differ, the code is as below; the Outcome of each piece has the detail.

- **The sidebar.** The title's right-click holds New subproject…, New
  group…, Add a project as a subproject… (greyed until the project is
  saved; **Undo adding “…”** there until the next save), and the project
  critique and continuity check only when there is more than one
  subproject. Under 150 px a row's count is hidden. A group heading has
  no fold arrow (its tooltip says "Click to fold"); folding is remembered
  in the app's settings, not in the file. Subprojects and groups cannot
  be reordered by hand (J.4 (a)).
- **A part of another subproject** (J.9): its right-click first shows a
  short menu, **Show beside** and **Open it and show every entry…**, so
  nothing switches unasked; the second gives every entry as before.
- **The stored shapes.** `"timeline"` entries can also be
  `{"scope": …, "subplot": …}`. `"added"` entries are `{"scope",
  "scopes", "from", "when", "group"}`. A person's private fields brought
  by an add go into `<project>.kind.json` ▸ `"people"` under the new id.
- **Linked plots** link events, subplots and promises; themes and
  tensions are not linked, given to a model or shown beside. **Bring
  in ▸** is shown only while the open subproject has a plot of its own.
  The Plot AI's "events named in the question", the date timeline (F.9),
  Visuals' "Lookup plot beat…" and the search's index read the
  subproject's own items only (linked ones reach a model through the
  marked plot context).
- **What a model reads** (J.11, measured on the box and on Gemma 4): on
  for the chat, the Critique (a note that names a read subproject it
  contradicts goes to "Across subprojects" as a minor issue) and the
  Plot AI; **off for drafting and the beat talk** (the draft's voice was
  a little further from the writer's with it on two models of three;
  question J.11 (a)). Only the chat widens its search to the read
  subprojects.
- **Add a project** copies its people and world (J.13) but not its
  sources list (F.7), its release dates, series status, pace or targets.
  Undo is all or nothing for the subprojects.
- **World's older sections** (J.14): the World screen does not show
  `mythology` … `power_hierarchy`, their `*_elements`, the custom
  sections or a star outside a system. Every gather of the screens
  (a save, an autosave, a refresh of the search) now keeps them
  (`save_guard`, through `project_add_world.keep_unshown`); before J.14
  each save emptied them.

## Found while planning, and not in these pieces

Each is in the checklist's section 3 with a recommendation.

- **The Prose Profile is the project's.** A podcast and a novel in one
  project share a genre and a tone (the voice is already read per
  format, G.13). A genre for each subproject would be one more piece.
- **Pace, targets and talk-time share are kept per kind,** not per
  subproject: two podcasts in one project share a pace.
- **Chat sessions are the project's.** A session started in one
  subproject is listed in every other.
- **Dropping a subproject leaves its entries** in the side files, unread.
  Nothing is lost; nothing tidies them.
- **`critique_history.json` and `critique_resume.json` are named by
  folder,** so two projects saved in one folder share them (R.7 moved
  the others). *(Mended 20 Dec, S.4: each project has its own.)*
- **`chapter_move.py`'s note** says the Video Studio lists only the main
  manuscript's chapters; the code lists the open one's.
