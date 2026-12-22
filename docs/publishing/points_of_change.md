# Every level, and every point of change (phase PC): the design

Written 20 December 2026, from the writer's request the same day and
their answers to the planning questions. No code was changed in writing
it. Every phase PC brief (`pieces/342-…` to `pieces/355-…`) builds to
this file; a session reads it whole before its piece.

**Phase PC is built on the branch that holds phase E** (the list with
the project at its top, E.13), after the follow-ups now running (S.7 to
S.14) and **before phase Z**, because these are writing features and the
writer writes with the app from Monday 21 December. If the writer says
so, phase Z goes first; nothing in either phase needs the other.

The phase is named PC (points of change). The single letters left, I and
O, read as the digits 1 and 0 (decision 43).

## What the writer asked for

> "prose profile is at the project level. at the project level, we
> should analyze prose for the project. these should also be per
> subproject, analyzing the individual subproject as a whole in
> subproject or allowing us to select a chapter/document/script/etc. We
> should be able to drill down into the subproject and
> chapter/document/etc. at the project level on the prose profile
> screen. Visuals should let us create variations of visuals and attach
> them to projects. This way, we can visualize how characters, worlds,
> and other elements change. In each project, we should have a
> worldbuilding element that allows us to capture worldbuilding
> components at each point of change."

Their answers, 20 December:

| Asked | Answered |
|---|---|
| How the phase is tested | Phase E's follow-ups rule for **every** piece: built first, tested after; the phase's sweep runs everything. |
| What a point of change is | "a point of change might be anywhere on a timeline, within an act, or in a chapter. it is based more on defining events." A point of change is **a defining event the writer marks, on the timelines the app already has.** No second timeline. |
| What a variation is | "a separate picture with notes and an attachment to the timeline": a picture of its own, with its own notes, attached to a point and to what it shows. |
| A large project's analysis | "can run in the background." |
| The machine and the model | "We need to be mindful of users resources. They may be stuck or choose to work with/without AI, use online frontier models, have a lot of resources, or have a chromebook with few resources. This tool is the free hook into what we hope is a publishing ecosystem." A standing rule (R1 below). |

So the phase has three parts, joined by one idea, the point of change:

- **(A) Prose Profile at every level.** The whole project, one
  subproject, one part; from the project's row the writer drills down
  to a subproject and to a part, and from a subproject's row they start
  at that subproject.
- **(B) Pictures that change.** A variation is a picture of its own with
  notes, attached to the project, a character or a world element, and to
  a point of change, so a character or a place can be seen as it was at
  each point.
- **(C) The world at each point.** A record, per project, of what
  changes in the world at each point of change: a place ruined, a
  faction's leader gone, a law passed. The World screen can show an
  element as it was at any point.

## What is there today (read on 20 December)

### Prose Profile

- **The screen** is `ProseProfileWidget` (`src/ui/prose_profile_widget.py`),
  laid out by `prose_profile_page.build` (`src/ui/prose_profile_page.py`):
  four tiles (Target, Measured, On target, Voice), a "Project and scope"
  card that holds the kind, checks, length and voice rows **but no choice
  of scope**, Project Targets, and on the right the "This chapter" panel
  (`ChapterProfilePanel`, `src/ui/prose_profile_chapter.py`) with the
  radar (`prose_radar.measures`), "Against your voice" and "Notes on this
  chapter".
- **What it measures.** `prose_snapshot.measure(project, text, title,
  scope)` (`src/ai/prose_snapshot.py`): sentence length and variety,
  dialogue, adverbs and passives per 1,000 words, readability, length or
  runtime, an article's own rows; each against the genre's published
  figures. All counting, no model. The numbers come from
  `readiness.CheckContext(...).stats()` with only the two style kinds it
  shows (SP.10).
- **On what text.** "This chapter" is the part open in Write, read from
  its live editor. Beside it, `Page._start_book` / `_measure_book`
  measure "the whole manuscript" in the background (`background.run_background`).
  **That has three faults** this phase mends first (PC.1):
  1. it always reads the **main** manuscript, even with a subproject open;
  2. it joins `c.content` without loading a chapter that is not in
     memory, so an unopened chapter counts as empty;
  3. it cuts the joined text at 400,000 characters, so a long book's end
     is never measured.
- **Kept:** the targets only, in `WriterProject.prose_profile` (project
  file) and through `prose_extras`. Measured figures are kept in memory
  (`prose_snapshot._CACHE`, eight entries) and never stored.
- **Where it is in the list:** one row under the project (E.13). E.13's
  Outcome: "It has none [no way to open it on a subproject] … A second
  row would have opened the same page twice." This phase gives it that
  way.
- **The texts of any scope:** `project.iter_manuscripts()`,
  `get_manuscript_for(scope)`, `find_chapter_with_scope(id)`,
  `Chapter.load_content_from_file(project_dir)`, and
  `project.chapter_texts()` (all manuscripts, lazily loaded, no scope
  filter). `project_kind.as_manuscript(project, scope)` makes a scope's
  kind, words and checks the ones in force, in a background thread too.

### Visuals

- **The screen** is `ImageGeneratorWidget` (`src/ui/image_generator_widget.py`),
  drawn as a card grid in Nocturne by `visuals_gallery.install`. It
  generates a picture (Cover Art, Character Portrait, Scene
  Visualization) from a prompt that "+ Lookup character / place / plot
  beat…" can fill; the gallery has Rename, Delete (which deletes the
  file), Save As…. It cannot bring in a picture or attach one to
  anything but the chosen character.
- **Stored:** `WriterProject.generated_images: List[GeneratedImage]`
  (`id`, `image_path` absolute, `prompt`, `image_type`, `display_name`,
  `associated_id`, `created_at`). The files are written to
  `image_output_dir`, by default `~/.writer_platform/generated_images/`,
  **outside the project**, named `generated_<time>_<seed>.png`. The seed
  is not stored.
- **Pictures elsewhere,** each one slot: `Character.image_path`,
  `Place.image_path`, a planet's two, `WorldMap.image_path`, the Studio's
  `CharacterReference.reference_image_path` (with its seed). The Studio's
  `ActionImage` / `SceneAction.favorite_image_id` is a "many candidates,
  one chosen" pattern.
- **No variation, no image-to-image** call anywhere
  (`src/video_studio/backends`, `src/ai/image_generation_agent.py`).
- **Read small:** `quiet_pictures.get` reads a thumbnail in a quiet turn.
- **Not exported, not in a prompt** (only the generator's own prompt).
- **A gap found:** the generator's online path (DALL-E) and
  `enhance_prompt` do not ask `own_machines` (a project kept on the
  writer's own machines). See *Found while planning*.

### The world, and the timelines

- **The World screen** (`ComprehensiveWorldBuildingWidget`, dressed by
  `world_page`): twenty sections (Factions … Places & Landmarks, Maps,
  History & Timeline, Encyclopedia). Every top-level element has an `id`
  and a `name`; nested parts (a moon, a city in a continent) have none.
  `world_page.element_by_id`, `ElementDetail.show_element`, `relations`,
  `named_in_text`.
- **Two timelines already, and no third is made:**
  - **the plot's** (Plot ▸ Timeline, `src/ui/plot/plot_timeline.py`,
    `PlotTimelineWidget`): each subproject's `PlotEvent`s (`id`, `act`,
    `stage`, `sort_order`, `intensity`), by act, read through
    `plot_reading.plot_for(project, scope)`;
  - **the world's** (World ▸ History & Timeline,
    `src/ui/worldbuilding/timeline_builder.py`): `HistoricalEvent`s
    (`id`, `date` as free text, `description`, `consequences`, …).
  - **J.8 joins them** (`src/data/timeline_links.py`, in
    `<project>.subprojects.json` ▸ `"timeline"`): a world event appears in
    a subproject, or at one of its plot events or subplots.
- **A chapter and an event:** no field joins them on the models; the
  link is `plan_matches` (`{scope: {chapter id: {scene: [event ids]}}}`
  in the results file) and, for true stories, F.9's `events[id].chapters`.
- **State over time today:** only a character's
  `personality_arc: List[PersonalitySnapshot]`, by chapter
  (`characters_widget._refresh_arc_list`). Nothing shows the world or a
  person "as of" a point. `who_knows.facts_up_to`, `story_so_far.up_to`
  and `story_ledger` read "up to this chapter" for a model.
- **Acts** have a number and a name (`FreytagPyramid.num_acts`,
  `act_names`) and no id.

### Stored data and older versions

- `keep_unknown_fields(WriterProject)` makes every nested model keep a
  field it does not know, so an older app no longer drops one. **But the
  project is written with a plain `model_dump`:** a new field with a
  default would be written into every project on its next save, and a
  Novel's file would no longer be byte for byte. So **nothing new goes
  inside the project file's models.** New data goes in one new side file.
- Side files follow `subproject_store.py`: `state_files.own_path`,
  `safe_store` (a temporary file swapped in; an unreadable file set aside
  and the writer told), `"version": 1`, the whole file read and written
  back with every key it does not know, a newer version read and never
  written, the file made at the first write.

## The point of change

**A point of change is a defining event the writer marks.** It is an
event on one of the timelines the app has, never an entry of a timeline
of its own:

- **a plot event** of a subproject (Plot ▸ Timeline, by act), or
- **a world event** (World ▸ History & Timeline).

The writer marks one with **A point of change** (a tick on the event's
own box and its right-click). Unmarking keeps everything recorded at it,
unshown, and marking again brings it back.

**Where it is.** A plot event is in its act, at its place in the act's
order; so a point is "within an act". It can also be placed **in a
part** ("in a chapter"): the writer picks the part, and the event is
then read as happening in that part. A world event is placed in the
story through J.8's **Appears in ▸** (at a plot event, or in a
subproject); one that is not placed is listed by its date under **Not
placed in the story yet**, with **Place it…** (J.8's own box).

**A point in a part, made from Write.** The writer is writing chapter 9
and the bridge falls. Right-click the part ▸ **Mark a point of change
here…** makes a plot event in the open subproject's plot through the
plot's own event box (title, act, and the part already filled in), and
marks it. Nothing new is made but the event the writer could have made
on the Plot screen.

**The order.** One function, `change_points.in_order(project, scope)`,
gives the points of a subproject in story order: by act, then the
order inside the act, then by the part's place when two share a slot;
world events at the plot event they are placed at. Points are per
subproject; across subprojects the order is **Order in the series**
(`book_order.order`) when it is set, and the list's order when it is
not. **The start** comes before every point: it is the world and the
people as the World and Characters screens hold them.

**Ids.** A point is named by what it marks: `plot:<scope>:<event id>`
or `world:<event id>` (`scope` is `"main"` or a subproject's id, as in
every side file). An event deleted leaves its entries in the file, kept
and unshown, as J.8's links are (`timeline_links._here`).

## (A) Prose Profile at every level

### What the writer sees

```
PROSE PROFILE                                   Measuring: Teller County ▾
[TARGET]  [MEASURED]  [ON TARGET]  [VOICE]      the tiles follow the scope

Teller County  ›  The Cresson Incident  ›  3. Low Water      breadcrumb
                                                             (each step a link)
┌ By subproject ───────────────────────────┐
│ The Cresson Incident  NOVELLA  42,100 w  │  click: measure it
│ The Cresson Videos    VIDEO    1:12:00   │
└──────────────────────────────────────────┘
Measured 12 of 40 parts…  Stop                quiet line while it runs
```

- **Measuring ▾** (one control, at the head of the page, where the
  "Project and scope" card's title is): **The whole project**, each
  subproject, and under the open one each part; **The part open in
  Write** is its first entry, so today's way stays one choice away.
- **Opened from the project's row:** the whole project. **From a
  subproject's row** (new, PC.3): that subproject as a whole. **From a
  part's right-click ▸ Prose Profile of this part:** that part. **From
  anywhere else** (the old ways in: a link, Find anything, Story ▸): as
  today, the part open in Write.
- **Drill down:** at the project, a table **By subproject**; at a
  subproject, **By part**; a row's click measures it. The breadcrumb
  goes back up. At a part, the page is today's page for that part (the
  notes card and "Against your voice" too), whether or not it is open
  in Write.
- **The words follow each scope's kind:** a subproject's own words and
  rows (minutes for a video series), through `as_manuscript`. At the
  whole project, when the kinds differ, only the rows every kind shares
  are summed; each subproject's line in the table is in its own kind.
- **The targets are the project's,** as today. A genre for each
  subproject is not in this phase (subprojects.md, *Found while
  planning*).

### How it is measured

- **Part by part,** never one joined text: each part is measured on its
  own (`prose_snapshot.measure`, inside `as_manuscript(project, scope)`),
  and a subproject's or the project's figures are **combined** from its
  parts' (`prose_scope.combine`: a per-1,000-words figure and a mean
  weighted by words; sentence variety from the parts' sentence-length
  counts, which the snapshot gives). Measuring one part and "combining"
  it alone give the same figures (a test). The 400,000-character cut
  goes: every part is counted.
- **In the background, part by part, and it can be stopped** (the
  writer's answer 4): `prose_scope.run(project, scope, on_part, on_done)`
  on `background.run_background`, one part a turn, the open part first
  in its list. The quiet line says "Measured 12 of 40 parts… Stop". A
  part already measured with the same text (by its hash) is not measured
  again. What shows is the figures so far, marked as partial until the
  last part is in.
- **Sized to the machine** (R1): no part's text is kept after it is
  measured, only its figures (a few numbers a part); the cache of
  figures is per open project, dropped when the project closes; at most
  one run at a time, a new choice stops the old run. Nothing is
  measured until the screen is shown and the scope chosen; nothing at
  start.
- **Nothing is stored.** Figures stay in memory. (A kept file of figures
  was weighed and left: it would be a new stored format for a few
  seconds saved. See question PC (a).)

## (B) Pictures that change

### What a variation is

**A variation is a picture of its own** (a new entry in the gallery and a
file of its own), with **its own notes**, made **from** another picture,
and attached to:

- **what it shows:** the project, a character, or a world element (by
  section and id); one picture may show more than one;
- **a point of change** (or The start).

A picture that is not a variation can be attached the same way, so the
first portrait of a character is "at The start" and its variations
follow.

### Ways to make one

1. **From a file…** (no model, works on any machine): the writer picks a
   picture file; it is **copied** into the project's pictures folder (see
   *Stored*) and added to the gallery. The writer's file is never moved.
2. **Generate a variation…**: the original's prompt, with a box **What
   changes** ("burned, roof fallen in") added to it, sent to the picture
   backend the writer chose in Settings ▸ Image Generation, with the
   original's seed where the backend takes one, so the picture stays
   close. No backend: the entry says why and offers From a file….
   Nothing here is image-to-image; no backend in the app does that today.
3. **Make a copy to change elsewhere**: Save As… exists; it stays.

A generated variation goes where the backend writes today (the
`image_output_dir`), exactly as a generated picture does; a picture from
a file goes in the project's pictures folder.

### What the writer sees

- On **Visuals**, a picture's right-click: **Variations ▸** (Generate a
  variation…, From a file…), **Shows ▸** (the project, a character, a
  world element), **At a point ▸** (the chooser of points), **Notes…**.
  The gallery shows a picture's variations after it, smaller, in story
  order, each with its point's name. **Show ▾** on the gallery's head:
  All pictures · By what they show (the picture's chips).
- **"Over the story" strips** (PC.12): on a character's page and on a
  world element's detail, the pictures that show it, in story order,
  each under its point's name; for a world element, with the changes
  recorded at that point (part C). The strip is drawn only when the
  element has a picture attached to a point; otherwise nothing is added
  to the page.

## (C) The world at each point

### What is recorded

At a point of change, for a world element: **what changes**.

- a **note** (free text: "The bridge is gone; the ferry is the only way
  across");
- **changed fields**, chosen from the fields the element's own form has
  (its description, its status, its leader, its population…), each with
  its value **from this point on**;
- **appears here** or **gone from here** (a city founded, a faction
  destroyed); an element that appears at a point is drawn as "not yet"
  before it.

**The World screen keeps the element as the writer has it** (the base).
The record never writes into `worldbuilding`. "As of" a point is the base
with every change up to that point applied, in story order, on a copy
(`world_changes.as_of(project, element, point)`). Whether the base is
the world **at the start** or **as it is now** is question PC (b); it is
built as "at the start" unless the writer says otherwise.

Only elements with an `id` can be recorded (every top-level element). A
nested part (a city in a continent) is changed through its parent's
note. Custom encyclopedia entries have no id: their changes are a note
on the point itself.

### What the writer sees

- **World ▸ Changes** (a row under World beside Timeline and
  Encyclopedia, and an entry in World's section list, **Over the
  story**): the points in story order down the left, grouped by
  subproject and act; at a point, its changes as cards (the element, its
  note, each changed field as "Status: ruined (was: standing)"). The one
  main button: **Record a change…**: a short form (the point, the
  element, the note, the fields). An empty record says what a point of
  change is and how to mark one, in one sentence, with **Go to the
  plot's timeline** and **Go to the world's timeline**.
- **As of ▾** on an element's detail (`ElementDetail`): The start, then
  each point; the detail shows the element as of that point, with "Changed
  at …" lines. Editing still edits the base, and says so while As of is
  not The start.

## Stored: one new file, written only when used

`<project>.changes.json` (`src/data/change_points.py`, `world_changes.py`,
`picture_changes.py`; one store, `change_store.py`), named by
`state_files.own_path`, read and written with `safe_store`, `"version":
1`, keeping every key it does not know, read-only at a newer version.
**A project that uses nothing of phase PC has no such file, and its
project file is byte for byte what it was.**

```json
{
  "version": 1,
  "points": {
    "plot:main:ev12": {"part": "ch9", "note": ""},
    "world:he4": {}
  },
  "unmarked": {"plot:main:ev3": {"part": "ch2"}},
  "world": {
    "plot:main:ev12": [
      {"section": "places", "id": "pl7", "note": "The bridge is gone.",
       "fields": {"description": "…", "status": "ruined"},
       "appears": false, "gone": false}
    ]
  },
  "pictures": {
    "img_42": {"variant_of": "img_17", "notes": "After the fire.",
               "shows": [{"kind": "world", "section": "places", "id": "pl7"}],
               "point": "plot:main:ev12", "seed": 1234567}
  }
}
```

- **The pictures themselves:** a generated variation is a new
  `GeneratedImage` in the project file's `generated_images`, the list and
  shape the app writes today, made only when the writer makes one. Its
  links are in `"pictures"`, by its id. An older app shows it in the
  gallery as a picture like any other, and loses nothing.
- **A picture from a file** is copied to `<project folder>/<project
  stem>_pictures/`, a folder made at the first copy (question PC (c)).
  `image_path` is absolute, as every entry's is today; the side file
  also keeps the path relative to the project, so a project moved to
  another folder finds its copies.
- **Deleting a picture** asks first (as today) and deletes its entry in
  `"pictures"`; a variation whose original is deleted keeps its
  `variant_of`, shown as "made from a picture no longer here".
- **Carried** by Save As, checkpoints (the writing-only checkpoint too)
  and Add a project as a subproject (as the other side files are:
  PC.5 and PC.10 find each place that copies `subprojects.json` and add
  this file there).

## Where each thing goes in the frame

No new top-level tab, no new screen, no new window.

| Thing | Where | What it adds (rule 13) |
|---|---|---|
| Measuring ▾, the breadcrumb, By subproject / By part | Prose Profile, in its "Project and scope" card | one control; the tables replace nothing and show only at a project or subproject scope |
| Prose Profile under a subproject | a row under each open subproject, after Studio | one row a subproject (E.13 asked for it, decision 44) |
| Prose Profile of this part | a part's right-click | one menu entry |
| A point of change | the plot event's box and right-click; the world event's box and right-click | a tick and an entry |
| Mark a point of change here… | a part's right-click | one menu entry |
| Variations ▸, Shows ▸, At a point ▸, Notes… | a picture's right-click on Visuals | entries of one menu |
| Show ▾ | Visuals' gallery head | one control |
| Over the story | Characters' page and a world element's detail, only when there is something to show | a strip, shown only with content |
| Changes / Over the story | a row under World; an entry in World's section list | one row (decision 44) |
| As of ▾ | a world element's detail | one control |

**A Novel that uses none of it:** the only things drawn are the two rows
(Prose Profile under the open subproject, Changes under World), the
Measuring ▾ control and the right-click entries. Those are agreed by the
request (README decision 44) and recorded in `screens_baseline.json` by
the piece that adds them, with the old figure and the date in its
`_about`. Nothing else rises.

**At 1024 × 600 and 150%:** the Measuring ▾ control elides its name;
the tables scroll; Record a change…'s form is a box no taller than the
screen with its buttons in view; the strips scroll sideways.

**Words** (rule: words follow the kind). Every new text of the phase is
in one module, `src/ui/change_words.py` (PC.2 makes it): "point of
change", "The start", "Over the story", "As of", "Record a change…", and
the part words through `project_kind.word(project, "chapter")` inside
`as_manuscript` for the scope named. Never "chapter", "manuscript" or
"book" written into text another kind sees.

## Models

**Every feature in the phase works with no model** (rule 1), on any
machine. The prose figures are counts; points, changes, attachments and
pictures from a file need nothing.

- **Generating a variation** uses the picture backend the writer chose in
  Settings, as Generate does today (rule 2). Nothing is hard-wired. A
  project kept on the writer's own machines (`own_machines`) never sends
  a variation's prompt to an online backend: the entry says so and
  offers a backend on this computer or From a file….
- **The world as of a part, for a model** (PC.13, may be left out):
  when a project has a world record, a model working on a part is given
  the world elements it reads **as of the last point before that part**
  in place of the base. It follows [right_context.md](right_context.md)
  (the reply first, the window decides how much and the tier how it is
  said; nothing added to `fits_baseline.json`), is measured on the box,
  Gemma 4 and the smallest local model the writer has, alone, on
  invented text, and is on only where answers are no worse.
- **No model is asked to find the points or the changes.** That was
  weighed and left; the writer marks them (question PC (e)).

## The dangers, each with a test in the piece named

1. **A Novel's file changes.** Opened, saved and reopened, a project
   from before is byte for byte; no field is added to any model. (every
   piece; PC.14)
2. **The side file is unreadable and is taken for empty.** It is set
   aside, the writer told, nothing written over it; the record reads as
   "could not be read", never as "nothing recorded". (PC.5)
3. **A newer side file is written by this version.** Read, never
   written; the writer told. (PC.5)
4. **An event is deleted and its changes vanish.** Its entries are kept
   and unshown; marking a new event never reuses them. (PC.5, PC.7)
5. **The record writes into the world.** After any As of, any change
   recorded and any save, `worldbuilding` dumps to the same bytes. (PC.7,
   PC.9)
6. **Editing while As of is not The start edits the wrong thing.** The
   edit goes to the base, and the screen says so before the first key.
   (PC.9)
7. **A part not loaded is measured as empty.** The reader loads it; a
   test with a chapter on disk and not in memory. (PC.1)
8. **A large project's measure holds the window or fills memory.** It
   runs in the background, a part a turn; the longest pause it causes is
   counted, and no part's text is held after its turn. (PC.1, PC.4)
9. **A run lands on the wrong project or scope.** Its result is applied
   only if the project and the scope are still the ones it was asked for.
   (PC.1, PC.2)
10. **A screen of a scope measures another scope's words.** Each part is
    measured inside `as_manuscript` for its own scope; a test with a
    video series and a novel in one project. (PC.1, PC.2)
11. **A picture from a file is moved or changed.** It is copied; the
    original's bytes and place are the same after. (PC.10)
12. **Deleting a picture leaves another without its original, or deletes
    a file another entry uses.** It asks first; a file is deleted only
    when no other entry names it. (PC.10)
13. **A private detail reaches a prompt.** A variation's prompt holds
    only the original's prompt and the writer's What changes; nothing
    from a person's private fields, from the record's notes, or from the
    sources file. (PC.11, PC.13)
14. **A picture is read whole to draw a thumbnail.** Every picture of the
    phase is read at the size it is drawn (`QImageReader.setScaledSize`)
    through `quiet_pictures`. (PC.11, PC.12)
15. **A point's order is wrong when acts change.** With acts brought
    down (S.6 (a)), a point in a missing act is listed under "In an act
    you have taken out", never lost. (PC.5, PC.6)
16. **An older copy of the app loses something.** It opens a project
    with a changes file and pictures from files, saves it, and the newer
    app finds everything. (PC.14)

## Rules every phase PC piece follows

These are the rules of [README.md](README.md) and
[CLAUDE.md](../../CLAUDE.md), said for this phase.

R1. **The writer's machine and their choice of model** (the writer, 20
    Dec; suggested for the README's rules, question PC (f)). Writers may
    have no model, choose to work without one, use an online frontier
    model, have plenty of room, or have a Chromebook with very little.
    So: every feature works with no model and on a small machine; heavy
    work is put off until it is wanted, runs in the background, can be
    stopped, and is sized to the machine; nothing large is loaded at
    start or kept in memory longer than it is needed; a picture is read
    at the size it is drawn, never whole; and where a step can be timed,
    `scripts/measure_speed.py` times it before and after. This tool is
    the free way in to what the writer hopes will become a publishing
    ecosystem: it has to be good on the smallest machine first.
R2. **Built first, tested after** (the writer, 20 Dec, for every piece
    of the phase). A piece writes its tests and runs only the critical
    ones: its files compile and import, the `ALWAYS` files of
    `scripts/tests_for.py`, and its own tests of what is stored or of the
    writer's words being kept. No `tests_for.py --run`, harness or full
    suite. Its Outcome and Round bullet say **"not tested: due in
    PC.14"**, and its mark is `[~]` until PC.14 has run everything,
    mended what fails and turned the marks to `[x]`. PC.13's model runs
    are measurements, not tests, and are made in their place.
R3. **A Novel's project file is byte for byte unchanged** by open, save
    and reopen, and nothing is added to the project file's models. The
    one new file appears when the writer first marks a point, records a
    change or attaches a picture. A picture the writer generates is a
    `generated_images` entry, as today.
R4. **No second timeline.** A point of change is a plot event or a world
    event, marked. No piece makes a list of points that lives anywhere
    but on those two timelines and in the side file's marks.
R5. **Nothing is overwritten or lost** (rule 15). The record never writes
    into the world; unmarking keeps; a deleted event's entries are kept;
    a picture from a file is copied; deleting asks first.
R6. **No feature goes** (rule 11). Prose Profile's "This chapter" and
    "Your whole manuscript" stay reachable (the part open in Write is
    the first entry of Measuring ▾; the whole subproject replaces the
    "whole manuscript" figure, and says so); every Visuals button stays.
R7. **The frame.** No new top-level tab, screen or window. The two rows
    and the controls in the table above are all the phase adds; a Novel's
    other counts stay at or under `screens_baseline.json`.
    `scripts/layout_capabilities.py --check` passes, and the phase's new
    things are added to `tests/data/layout_capabilities.json` by the
    piece that makes them.
R8. **Fits 1024 × 600 and 150%,** in both themes.
R9. **The style is kept:** tokens, `fonts.give`, `ui_parts`, `ui_kit`;
    no colour value in a screen; no icon-only button; one coloured main
    button a screen; narrow rows shorten, then wrap.
R10. **Words follow the kind:** every new text in `change_words.py`; part
    words from `project_kind.word` inside `as_manuscript`.
R11. **Large files get call lines only:** `main_window.py`,
    `manuscript_editor.py`, `plot/plot_manager.py` (3,730 lines). The
    others the phase touches are under it (`characters_widget.py`
    1,928, `comprehensive_worldbuilding_widget.py` 1,022,
    `image_generator_widget.py` 918, `prose_profile_page.py` 587), but
    new code still goes in the new, small modules each brief names, with
    call lines in those.
R12. **The PyQt traps** of CLAUDE.md hold: `kind_words.kids`, `kept`,
    `soon`, a background result checked before it lands.
R13. **Invented projects only.** The writer's projects are read at most,
    never written. PC.5, PC.7 and PC.10 touch stored data: before the
    writer tries them on a real project, a checkpoint and
    `scripts/check_project_safety.py` on both projects.

## The pieces

| | Piece | Size | Stores | Needs |
|---|---|---|---|---|
| **1. Prose Profile at every level** | | | | |
| PC.1 | Every part read, and measured part by part | M | nothing | E.13 |
| PC.2 | Measuring ▾: the whole project, a subproject, a part | M | nothing | PC.1 |
| PC.3 | Prose Profile under each subproject, and of one part | S | nothing | PC.2 |
| PC.4 | A large project on a small machine | S–M | nothing | PC.2 |
| **2. Points of change** | | | | |
| PC.5 | Points of change: how they are held | S–M | **`changes.json` (new)** | E.13 |
| PC.6 | Marking a point, on the two timelines and in a part | M | through PC.5 | PC.5 |
| **3. The world at each point** | | | | |
| PC.7 | The world's changes: how they are held | S–M | **`"world"`** | PC.5 |
| PC.8 | World ▸ Changes | M | through PC.7 | PC.6, PC.7 |
| PC.9 | As of a point, on each element | S–M | nothing | PC.8 |
| **4. Pictures that change** | | | | |
| PC.10 | Pictures attached, and variations: how they are held | S–M | **`"pictures"`; a pictures folder** | PC.5 |
| PC.11 | Variations on Visuals | M | through PC.10 | PC.6, PC.10 |
| PC.12 | Over the story: the change seen | M | nothing | PC.9, PC.11 |
| **5. For a model, and the sweep** | | | | |
| PC.13 | The world as of the part, for a model: measured, then on (may be left out) | M | nothing | PC.7 |
| PC.14 | Sweep for phase PC: every test run, every mark to `[x]` | M, repeatable | nothing | all |

Parts 1 and 2 can be built in either order; part 1 first, since the
writer starts writing on Monday and the Prose Profile is the part they
will use first. Since every piece is tested in PC.14 (R2), the phase
has one gate, after PC.14, in [checklist.md](checklist.md), section 2;
the writer may try each part as it is built.

**Building time, roughly:** each S–M or M piece is one session, about 45
to 90 minutes of building with no test round (R2); thirteen pieces, about
13 to 16 hours, then PC.14's test round, about 2 to 4 hours with the full
suite and mends. PC.13's runs add about an hour on the box.

## Found while planning, and not in these pieces

Each is in the checklist's section 3 with a recommendation.

- **The picture generator does not ask `own_machines`.** A project kept
  on the writer's own machines can still send a prompt (with a
  character's, a place's or a plot beat's words in it) to DALL-E, and
  `enhance_prompt` to an online model. PC.11 keeps its own sends right;
  the existing ones are question PC (g).
- **Pictures are kept outside the project** (`~/.writer_platform/
  generated_images/`) by absolute path. A project copied to another
  computer loses its gallery's files. A checkpoint does not carry them.
- **A character's change** is recorded today only as personality arc
  snapshots by chapter. This phase shows them beside a point's pictures
  where the point is in a part with a snapshot (PC.12); a record of a
  person's changes like the world's (age, allegiance, appearance) is not
  in it (question PC (d)).
- **"Your whole manuscript"** on Prose Profile read only the main
  manuscript and unloaded chapters as empty: the figure the writer has
  seen beside "This chapter" in a project with an empty first
  manuscript was of nothing, or of the chapters opened that session.
  PC.1 mends it; PC.1's Outcome says what the writer will see differently.

## As built

Written 21 December 2026 (round 281). The names were read in the code that
day, not copied from the pieces' Outcomes. PC.4 and PC.14 are still `[~]`.

### Prose Profile at every level

- **`src/ai/prose_scope.py`** is the one reader and the one run. `Scope`
  says what is measured (the project, a subproject, a part); `subs` and
  `parts` list what is in it; `text_of` loads a part that is not open;
  `measure_part` measures one and `combine` makes the larger figure from the
  parts' figures. `run` works in the background, reports each part, and
  stops with `stop` or when another project is opened (`let_go`). `sizing`
  makes it smaller on 2 cores or fewer, or under 8 GB: 1,000 parts' figures kept and
  not 4,000, 10 showings and not 20.
- **`src/ui/prose_levels.py`** (`Levels`, `install`) is Measuring ▾, the
  breadcrumb and the tables By subproject and By part. `from_row`,
  `sub_row` and `open_part` are the three ways in: the project's row, the
  row under the open subproject, and a part's right-click. The level last
  chosen is kept in the app's settings, not in the project.
- **Different from the design:** Measuring ▾ lists the parts of every
  subproject, not only of the open one.
- **Measured (PC.4),** on this Mac only: 41 parts in 1,062 ms, the longest
  pause 33.2 ms, 0.1 MB more memory, stopped in 23.0 ms. With the machine
  slowed on purpose the longest pause was 455 ms and stopping took 118 ms:
  both miss the target. No real small machine has been measured.

### Points of change, and what changes in the world

- **`src/data/change_store.py`** is the one way to `<project>.changes.json`
  (`read`, `load`, `state`, `change`, `carry`, `summary`). The file is made
  when something is first put in it. A project never saved keeps it in
  the app's own folder until it is.
- **`src/data/change_points.py`** marks a plot event or a world event
  (`mark`, `unmark`, `marked`), puts the points in order (`in_order`,
  `all_in_order`, `up_to`) and says which have lost their event (`gone`).
  A point can hold a `"note"`: it is kept if it is there, but no screen
  sets one.
- **`src/data/world_changes.py`** keeps an element's changes at a point
  (`record`, `remove`, `at`, `changes_of`) for the 16 lists `sections()`
  names, and works out an element as of a point (`as_of`, `state_as_of`)
  on a copy. The World itself is never written by it.
- **On screen:** `src/ui/change_points_ui.py` (the tick in the event boxes,
  the card's mark, Mark a point of change here…, the point chooser),
  `src/ui/world_changes_page.py` (World ▸ Changes), `src/ui/world_as_of.py`
  (As of ▾, on the ten sections drawn as cards only) and
  `src/ui/change_words.py` (the words).
- **For a model:** `src/ai/world_as_of_context.py` adds what an element is as
  of the part being written, inside the room the search already has
  (called from `src/ai/retrieval/gather.py`). It is on for the chat, drafts
  and the critique (`ON`), from PC.13's measuring on invented text: the
  chat box's fast model scored 8 and 10 with the lines and -3 and 0
  without; Gemma 4 9 and 9, and -4 and -3; Qwen 2.5 7B 9 and 8, and 2 and
  -3. Drafts gained little (0 or -1 with, -1 or -2 without); the critique
  went from 0 to 2 on all three. The world check does not get the lines
  (question PC.13 (a)). S.20 (round 291) built them for a check of one part
  (`src/ai/world_check_as_of.py`), off until S.23 measures them.

### Pictures and their variations

- **`src/data/picture_changes.py`** attaches a picture to what it shows and
  to a point, with notes (`link`, `shows_of`, `point_of`, `notes_of`), knows
  which picture a variation came from (`variant_of`, `variations_of`), and
  brings one in from a file by copying it into `<project>_pictures/`
  (`bring_in`). `may_delete_file` keeps a file another entry still uses.
- **Different from the design:** an entry keeps the copy's file name, not a
  path, and `resolve` looks in this project's own pictures folder first. So
  a project saved elsewhere shows its own copies.
- **On screen:** `src/ui/picture_variations.py` (Variations ▸ and its box,
  Show ▾), `src/ui/over_the_story.py` (the strip on a character's or an
  element's page) and `src/ui/quiet_pictures.py` (pictures read at the size
  drawn, one at a time, after the page is there). The strip is not brought up to date while
  its page stays open.
- **What is sent to make a picture** goes through `src/ai/picture_sends.py`
  (PC.11b, added during the phase): private values are taken out, and an error is never
  drawn as if it were a prompt. A variation is sent without "enhance
  prompt". Enhancing with a model on this computer is planned (PC.11c).
- Generating a picture makes no changes file. Add a project brings no
  pictures.

### Not in it

A record of a person's changes like the world's (question PC (d)), and the
older pictures' places on disk, both as *Found while planning* says. Mark a
point here is not in the short right-click menu J.9 made.

### Tested

The test round of 21 December (round 279), then the full suite (11,275
passed, 122 skipped, none failed). Each danger's test is in
[PC.14's Outcome](pieces/355-PC.14-sweep-for-phase-pc.md).
