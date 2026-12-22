# A Studio for each subproject (phase B): the design

Written 12 December 2026, from the writer's request and their answers the
same day. No code was changed in writing it. Every phase B brief
(`pieces/272-…` to `pieces/282-…`) builds to this file; a session reads it
whole before its piece. It follows [subprojects.md](subprojects.md)
(phase J), whose words and rules it keeps.

## What the writer asked for

> "Lets plan another set of feature. We need to move the Video studio
> into the subprojects. This would mean allow it in a novella, as a video
> series, as part of a podcast, or pretty much anything. ENSURE backwards
> compatibility. Ensur we can bring in subproject data into the video
> series and create video series if the video studio for a project is
> currently populated. Update the tabs accordingly."

Their answers to the planning questions, 12 December:

| Asked | Answered |
|---|---|
| A project's Studio already has cards. What happens to it? | **Offer one video series.** A quiet line in the Studio offers it, with a preview. Until the writer says yes the project is exactly as today. Yes makes one new Video series subproject that takes the cards; an episode's own video file (▶ Add a video…) stays with its episode. (Making it by itself on open, and a second choice that splits the cards among the subprojects, were offered and not chosen.) |
| What does the new series hold beside the cards? | **A video for each chapter:** one Video (a part with an empty script) for each chapter that has cards, named after it and marked Adapted from it; each card moves under its Video. No script text is written. |
| What can a subproject's Studio bring in from the others? | **A part's text; its plot; its cards, linked; its cards, as a copy;** and, in their words, "manuscript and other information that could be useful context". |
| The tabs | **Studio second in a series:** in a Video series subproject the line reads Write · Studio · Plot · Revise · Publish. Every other kind keeps today's order. |

## What is there already

- **One Studio for the whole project.** `WriterProject.video_studio` is
  one `VideoStudio` (`src/video_studio/models.py`), stored in the project
  file under `video_studio`. It holds:
  - the **cards** (`scenes`; a `Scene`), each tied to a part by
    `chapter_id` or to none;
  - the **lines** between cards (`hops`), which give the story order;
  - the **decks**: `chapter_decks` and `slide_decks`, each tied to a part
    by `chapter_id`;
  - `video_editor_sessions`, one for each stitched video file, found by
    the file's path;
  - `character_references`;
  - its **look**: `style_preset`, `style_description`,
    `default_duration_seconds`, `grid_cols`, `grid_rows`,
    `use_ai_prompt_refinement`, `backend_preference`, and the part last
    worked on (`active_chapter_id`).
- **The files** (clips, pictures, sound) are in
  `<project>_video_studio/scenes/<card id>/…` beside the project, by the
  card's id. A checkpoint takes or leaves that folder as a whole
  ("Include Video Studio").
- **The Studio tab is already on the open subproject's line** (J.4b,
  11 Dec), alone in its group, in every kind. But what it shows is the
  project's one Studio: on a switch only the list of parts is filled
  again (`subproject_switch._video_studio`), so "All chapters" shows
  every card in the project.
- **A part's own video** (F.10, S.1): a video file added to a chapter, a
  subproject or the project (▶ Add a video…) is an ordinary card, noted
  in `<project>.kind.json` under `chapter_videos`, `manuscript_videos`
  and `project_videos`, by card id.
- **Adapted from** (G.2) links a part to the parts of another subproject
  it was made from, in `kind.json` ▸ `"adapted_from"`, by chapter id, and
  says quietly when a source has changed.
- **Video series is a kind** (F.1, G.1): one script per video, timed in
  minutes. A subproject of any kind can be made from ＋ New subproject…
  (J.2).
- **The Studio reads text** in five places, all from the open
  subproject only (`project.manuscript`): **Pull from chapter** (the
  scene editor, `chapter_text_picker.py`), **AI fill from chapter**
  (`studio_widget._ai_fill_from_chapter`), the AI director
  (`src/video_studio/ai_director.py`), the slide agent, and the chat's
  reach (`src/ai/chat_reach.py`).
- **Deleting a card deletes its clip files at once**
  (`studio_widget._delete_scene`). An editor deletes a picture when it
  closes only if nothing else in the Studio names the file
  (`pending_removals.still_used`).
- **A chapter moved to another subproject** takes its cards' ties with
  it when its id changes (`chapter_move._retarget_studio`,
  `chapter_video.follow_cards`).

**What is missing,** and so what phase B builds:

1. There is one Studio. The writer wants **one for each subproject**,
   of any kind.
2. A project whose Studio already has cards should be **offered a Video
   series subproject** made from them.
3. A Studio reads only its own subproject. The writer wants it to
   **bring in** another subproject's text, plot, cards and background.
4. The tabs should put **Studio second in a Video series**.

**Found while planning** (each mended in the piece named):

- On a switch the Studio forgets the part the writer was last working
  on when that part is in another subproject, and marks the project as
  changed (`_populate_chapter_combo` clears `active_chapter_id`). B.2.
- `chapter_video._tidy` drops the note of a part's video when "the
  Studio no longer has" its card. Once a Studio is one subproject's,
  every other subproject's cards would look gone. B.2 makes it look in
  every Studio; **B.1 must not be tried on a real project before B.2 is
  built.**
- The AI director reads the text of the card's own part. A card moved
  under a new Video with an empty script would leave it nothing to
  read. So the text rule (B.4) is built before the offer (B.5, B.6).

## The words

- **A subproject's Studio**: its cards, the lines between them, its
  decks and its look. In the code, a `VideoStudio`.
- **A card** is what the Studio's own controls call a scene ("scene
  card"). A piece keeps the word each control uses today.
- **The shared Studio** is the one every project has today. The first
  subproject always holds it, and so does every subproject that has no
  Studio of its own.
- **Linked** and **copied** mean what they mean for plots in phase J: a
  link is read from its owner each time and cannot be changed where it
  is shown; a copy is the borrower's to change.
- A part is named in its own subproject's words (`project_kind.say`):
  "video", "episode", "chapter". No text says "chapter", "novella" or
  "manuscript" straight.
- New words for the screen go in one module,
  `src/ui/studio_words.py` (B.3), as J.2's are in `subproject_words.py`.

## Every card stays in the project file

This is the rule the rest hangs on.

**`video_studio` in the project file holds every card of every
subproject, in the field and the shape it has today.** The new file
beside the project says only which subproject a card belongs to, and
each Studio's own look. It holds no card.

So:

- **An older version of the app shows every card,** on its one board,
  as it always did, and can change any of them. Nothing is unseen
  there and nothing can be lost by saving there.
- **If the new file is lost or cannot be read, no work is lost.** Every
  card is still in the project file with its tie to its part. The
  subprojects share one Studio again until the file is put right.
- The checkpoint, the safety check and every tool that reads
  `video_studio` from the file keep working on one field.
- **No file in `<project>_video_studio` is moved, copied or renamed by
  any piece.** Cards are found by id; the folder is by card id; ids do
  not change.

### In memory

`project.video_studio` is the **open** subproject's Studio, the way
`project.manuscript` is the open manuscript. The many places that read
`project.video_studio` then read the right Studio without being
changed.

- `subproject_studios.swap` points it at the right one when a
  subproject is opened (`activate_subproject`). Only pointers move.
- `model_dump` writes the **merge**: one `video_studio` holding the
  shared Studio's look and lists, then each own Studio's cards, lines
  and decks, in the subprojects' order. For a project with no Studio of
  its own that is the one object, dumped as today: **byte for byte.**
- On load the one `video_studio` is **split** by the rule below.

### Which Studio a card is in

One function answers, `subproject_studios.scope_of(project, card)`:

1. the new file's `"cards"` names a subproject for it, and that
   subproject has a Studio of its own: that one;
2. else its `chapter_id` is a part of a subproject that has a Studio of
   its own: that one;
3. else the shared Studio.

- A **deck** goes by its `chapter_id` (rules 2 and 3).
- A **line** belongs to the Studio that holds both its cards. A line
  whose cards are in two Studios is kept aside, written back on every
  save, and drawn in neither. It is drawn again if its cards come
  together.
- **`character_references` and `video_editor_sessions` are the
  project's:** one list of each, the same list in every Studio, written
  once. (Characters are the project's; a session is found by its file.)
- **A Studio's look** is its own: the shared Studio's is in the project
  file, as today; an own Studio's is in the new file.

### Three states, so that no project changes under the writer

| A subproject | Its Studio | How it is stored |
|---|---|---|
| the first; or one made before B.1, or by an older version of the app | **the shared Studio**, exactly as today | nothing |
| made from B.1 on (the Video series the offer makes is one) | **its own**, empty to start | an entry with `"own": true` |
| made before, then given its own | its own; the cards tied to its parts go with it | an entry with `"own": true` |
| given its own, then set to share again (an Undo) | shares again; its look is kept, unseen | the entry with `"own": false` |

A project with one subproject has one Studio and nothing is stored: it
is today's project.

## Stored: one new file, written only when used

`<project>.studios.json` (`src/data/studio_store.py`, B.1), named the
R.7 way (`state_files.own_path`), read and written with `safe_store`,
stamped `"version": 1`, and **keeping every key it does not know**. A
project that uses none of phase B has no such file, and its project
file is byte for byte what it was.

```json
{
  "version": 1,
  "studios": {
    "a1b2c3d4": {"own": true,
                 "look": {"style_preset": "noir", "style_description": "",
                          "default_duration_seconds": 8.0,
                          "grid_cols": 6, "grid_rows": 8,
                          "use_ai_prompt_refinement": true,
                          "active_chapter_id": ""}}
  },
  "cards": {"scene_1a2b3c4d5e": "a1b2c3d4"},
  "sources": {"scene_1a2b3c4d5e": {"scope": "main", "chapter": "<part id>"}},
  "card_links": {"a1b2c3d4": [{"from": "main", "all": true},
                               {"from": "e5f6a7b8", "cards": ["scene_9f8e7d6c5b"]}]},
  "copied": {"scene_0a1b2c3d4e": {"from": "scene_9f8e7d6c5b", "scope": "e5f6a7b8"}},
  "offer": {"hidden": true}
}
```

- Scopes are the keys every side file uses: `"main"` for the first
  subproject, a subproject's id for the others
  (`readiness_state.scope_key`).
- A key naming a subproject or a card that is gone is kept and ignored.
- **A second copy** of each own Studio's entry (`own`, `look`, and the
  ids of its cards) is written into that subproject's
  `subprojects/<id>/subproject.json` under `"studio"`. If
  `studios.json` is missing or unreadable and those copies are there,
  they are used and the writer is told.
- `"sources"` (B.4), `"card_links"` (B.8), `"copied"` (B.7) and
  `"offer"` (B.6) are each written only by the piece that needs them.

## The dangers, each with a test (rule 15)

1. *A save while another subproject is open writes only that
   Studio.* The dump is always the merge of every Studio. (B.1)
2. *Code assigns a new Studio* (`project.video_studio = VideoStudio()`
   in `set_project` and `chat_reach`; **Load** a storyboard). The
   object found there is adopted as the open subproject's Studio; an
   object that is another subproject's Studio is refused. (B.1)
3. *An edit made just before a switch is saved into the Studio switched
   to.* The Studio's waiting save is flushed before the switch
   (`about_to_switch`). (B.2)
4. *An editor window left open across a switch edits the wrong
   Studio.* Each editor takes its Studio once, when it opens, and keeps
   it. (B.2)
5. *A clip, a picture or a model's cards asked for in one subproject
   arrive after the writer opened another.* A result lands on the card
   it was made for, found by id in every Studio
   (`subproject_studios.find_card`), or is offered. Never on the open
   Studio blind. (B.2)
6. *A part's video note is dropped because its card is in another
   Studio.* `chapter_video` looks in every Studio. (B.2)
7. *A card is deleted and its files go, while a copy of it in another
   Studio still uses them.* A file is deleted only when no card, deck
   or link in **any** Studio names it. (B.2, before B.7 makes copies)
8. *A copy is edited and its owner's file is changed in place.* A file
   another Studio's card names is copied into the card's own folder
   before it is changed. (B.7)
9. *The new file cannot be read.* It is set aside and the writer told;
   the second copies are used; every card is still in the project
   file. (B.1)
10. *A subproject is dropped.* Its cards stay in the project file and
    show in the shared Studio, tied to no part, as a dropped novella's
    do today. Its entry in the new file is kept. (B.1)
11. *A part is moved to another subproject.* Its cards follow it (rule
    2 above), unless `"cards"` pins them; the Studios are split again
    after the move and after its Undo. (B.2)
12. *An older version made or changed cards.* They are in the project
    file; at the next load here they are split by the rule. (B.1)

## A video series from today's Studio

Shown where the shared Studio has cards that could move: cards tied to
a part of a subproject that is not a Video series, or tied to no part.

- **The offer** is one quiet line at the top of the Studio, in both of
  its views: "These cards can become a video series of their own. **Make
  a video series…** · Not now". "Not now" hides the line
  (`"offer": {"hidden": true}`); the same entry stays under **More ▾**,
  so it can always be found again.
- **The preview** (one box; Cancel changes nothing):
  - the name of the new subproject, offered as J.2 offers one, to
    change;
  - each subproject, and under it each part that has cards, ticked,
    with what it has ("3. Low Water · 6 cards, 1 deck");
  - "Cards tied to no part · 4", ticked;
  - a part's own video (▶ Add a video…), listed and not tickable:
    "stays with its episode";
  - what will be made, in plain words, and what will not: no script is
    written, no file is moved or copied, no part is changed;
  - how many lines between cards will not be drawn afterwards (a line
    from a card that moves to one that stays; it is kept);
  - one coloured button, **Make the video series**.
- **What yes does** (`src/data/studio_series.py`, B.5; no Qt):
  1. a new subproject of kind Video series, with a Studio of its own;
  2. for each ticked part, in reading order, a Video with the part's
     title and an empty script, added the way ＋ adds a part today;
  3. each Video marked **Adapted from** its part (G.2's own function,
     so "changed since" works from that moment);
  4. each ticked card's `chapter_id` pointed at its Video; the part's
     decks the same; the cards and decks are then in the new Studio by
     rule 2; cards tied to no part are named in `"cards"`;
  5. `"sources"` notes, for each moved card, the part it came from, so
     Pull from chapter, AI fill and the director still read the prose
     the card was made from (B.4);
  6. the new Studio takes the shared Studio's look as its starting
     look;
  7. nothing else: the parts, their text, their videos (F.10) and every
     file stay as they were.
- **Undo** is offered until the next save, as for a move, and takes
  away only what was made.
- **In an older version of the app** the project then shows one more
  subproject with empty parts, and every card on the one board, tied to
  those parts.
- A project with one subproject is offered it too: the writer asked
  for a video series wherever the Studio is populated.

**A Studio of its own for a subproject from before.** One quiet line in
a sharing subproject's Studio, as J.6 does for a plot: "The Fall shares
The Storm's Studio. Give it a Studio of its own…". Yes gives it one; the
cards tied to its parts go with it (they are already in the project
file; nothing moves on disk). Shown only in a project with more than
one subproject, never in the first.

## Bring in

### A part's text (B.4)

No new control. Where the Studio lets the writer choose a part to read
(**Pull from chapter**, **AI fill from chapter**), the list is: the
Studio's own parts; then **Adapted from**, the sources of the card's
Video; then each other subproject, by name, with its parts.

- What is chosen for a card is noted in `"sources"`. The excerpt a
  card keeps (`source_prose`) is a copy, as today.
- **One function says what a card's text is,**
  `studio_sources.text_for(project, card)`: its own part's text when
  that has any; else its noted source's; else its Video's Adapted from
  sources'. The director, the slide agent and AI fill all read through
  it.
- A changed source is already said by G.2's note on the Video. No
  second note is added.

### Its cards, as a copy (B.7)

**Bring in…** in the Studio's tools (the one control this phase adds
there; not shown in a project with one subproject) opens one box:
choose a subproject, tick cards, choose **Copy** or **Link**.

- A copy is new cards with new ids in this Studio, the lines between
  them copied, each tied to a part of this subproject the writer
  chooses, or to none.
- **The files are shared, never duplicated.** Dangers 7 and 8 above
  keep both sides safe.
- A copy's tooltip says where it came from (`"copied"`). The owner's
  cards are untouched.

### Its cards, linked (B.8)

- A link is a reference in `"card_links"`: all of a subproject's
  cards (new ones too), or the ticked ones. Nothing is copied.
- Linked cards are drawn in the **Studio view's strip**, after the
  Studio's own, in a group headed "From The Storm", each with a chip
  naming its owner, and are listed in the Board view's side panel. They
  are **not** put on the Board's grid: their places there are their
  owner's.
- They cannot be changed here. **Open in The Storm** goes to the owner
  with the card chosen; **Copy it here** makes a copy (B.7); **Remove
  the link** unlinks and deletes nothing.
- A linked card can be **used in this subproject's videos**: the deck
  editor offers it as a segment, and renders the owner's clip.
- A card its owner deleted is no longer drawn; one quiet line says "1
  linked card is no longer in The Storm · Remove the link".
- A link brings the owner's **own** cards only. No chains.

### Its plot, and what else helps (B.9, B.10)

"Its plot" and "manuscript and other information that could be useful
context" are about what the Studio's **models** are given. No second
set of ticks is made:

- **The plot** is the subproject's own with what it has linked
  (`plot_links.with_linked`, J.7). Linking is done on the Plot tab.
- **The other subprojects** are the ones ticked in **Reads from ▸**
  (J.10). Ticked by default there, in addition to J.10's: any
  subproject this Studio links or copied cards from, and any its cards'
  text comes from.
- **What is given** (`src/ai/studio_context.py`): the card's text
  (`text_for`); its Video's Adapted from sources in outline; the plot;
  J.10's block for the ticked subprojects; fitted to the model's room
  by `context_budget`, compact for a model on this computer.
- **Never given:** a private field; a part the spoiler guard holds
  back (G.12).
- Shown as what it is, where the Studio shows a request's context
  today.
- **Measured before it is on** (B.10), on the box and on Gemma 4, on
  invented text: a use stays on only if the cards and prompts are no
  worse with it than without (the rule of A.53).

## The tabs

- **Studio stays on the open subproject's line in every kind.** It now
  shows that subproject's Studio.
- **In a Video series subproject the line reads Write · Studio · Plot ·
  Revise · Publish.** In every other kind: Write · Plot · Revise ·
  Publish · Studio, as today.
- The tab is **moved, not built again** (rule of J.3: no screen is
  built on a switch). `screen_groups.show`, the old tab numbers and
  detaching to a window still land on every screen.
- No tab is added: `top_level_tabs` stays 9. Visuals stays on the
  project's line: generated pictures are the project's.

*19 Dec (phase E, E.2b): no tab is drawn. Studio's place is its row's: the
rows under the open subproject are read from the tabs in their order, so in
a Video series Studio is the first of them and in every other kind the last.*

## What follows the subproject now

[subprojects.md](subprojects.md)'s table, with one line moved:

| The project's | The subproject's |
|---|---|
| Characters, World, story memory, the style sheet, the dictionary | Its parts, its kind, its plot (J.5), its Critique and its Publish |
| The Prose Profile; generated pictures (Visuals) | **Its Studio** (from B.1): cards, lines, decks, look |
| Character references and video editor sessions in the Studio | What its Studio links, copied and reads from the others |
| Chat sessions | |

## Rules every phase B piece follows

These are the rules of [README.md](README.md) and
[CLAUDE.md](../../CLAUDE.md), said for this phase.

1. **A project from before phase B opens, looks and saves as it did.**
   Its Studio shows what it showed, in every subproject. The only
   things new on screen are the offer line (where there are cards to
   move) and, in a Video series, Studio's place in the line. A Novel
   project's file is byte for byte unchanged by open, save and reopen;
   a test in every piece proves it. `studios.json` does not appear
   until the writer uses the thing that needs it.
2. **Every card stays in the project file.** No piece stores a card,
   a line or a deck anywhere else. No piece adds a field inside a
   `Scene` or any other Studio model: an older version would drop it.
3. **No file in `<project>_video_studio` is moved, copied over or
   renamed.** A file is deleted only where it is deleted today, and
   then only when nothing in any Studio names it.
4. **Nothing stored is renamed.** No piece changes `save_project`,
   `load_project` or `model_dump` except B.1, whose stated job is the
   Studio.
5. **Nothing is overwritten.** A link reads; a copy adds beside; the
   offer moves ties, not work, and can be undone. Deleting asks first.
6. **No feature goes.** Every tool of the Studio's two views, every
   editor, ▶ Add a video…, the chat's reach, Save and Load of a
   storyboard, the checkpoint's "Include Video Studio": all stay. Each
   piece that touches the Studio's screen carries a capability
   checklist.
7. **The style is kept.** Nocturne and Light; the theme's tokens; no
   colour value in a screen; one coloured main button a screen; narrow
   rows shorten before they wrap. A phase B session that touches a
   screen reads [DESIGN.md](../design/DESIGN.md)'s Video Studio part
   and N.15's Outcome.
8. **Counts.** A Novel with one subproject and an empty Studio: no
   count rises above `screens_baseline.json`. What phase B adds (the
   offer line, Bring in…, the sharing line) is agreed by the writer's
   request (README decision 39), is shown only where it applies, and is
   recorded under the baseline's hybrid entries.
9. **Fits 1024 × 600 and 150% scaling,** in both themes.
10. **Large files get call lines only.** `studio_widget.py` is 173 KB,
    `group_editor_dialog.py` 219 KB, `slide_editor_dialog.py` 166 KB,
    `group_timeline_widget.py` 113 KB; `main_window.py` and
    `manuscript_editor.py` as ever. New code goes in the new modules
    named in each brief.
11. **Models are the writer's choice.** Everything in parts 1 and 2
    works with no model. B.9 adds to a model's work and uses the
    Studio's model from Settings; B.10 measures it, alone, on invented
    text.
12. **The writer's projects are never written by a session.** B.1 and
    B.5 touch stored data: the writer takes a checkpoint (with the
    Video Studio included, this once) and runs
    `scripts/check_project_safety.py` on both projects before trying
    them.
13. **"From before."** B.1 saves three projects with the code as it is
    before the phase (`tests/fixtures/before_phase_b/`), and tests
    "opens unchanged" on copies of them and "a project saved now opens
    in the older code" the way phase J's rule 11 does. No test runs
    ffmpeg, a video backend or a real model; the fixtures' media are
    files a few bytes long.

## The pieces

| | Piece | Size | Stores | Needs |
|---|---|---|---|---|
| **1. A Studio each** | | | | |
| B.1 | A Studio for each subproject: how it is held and stored | M | `studios.json` (new); the project file unchanged | J.4 |
| B.2 | Every reader, the right Studio | M | nothing new | B.1 |
| B.3 | On screen: Studio second in a series, a Studio of its own | M | `"studios"` | B.2 |
| **2. A video series from today's Studio** | | | | |
| B.4 | A card's text from any subproject | M | `"sources"` | B.2 |
| B.5 | A video series from the cards: how it is made | M | the project (new parts), `kind.json` (Adapted from) | B.4 |
| B.6 | The offer and its preview | M | `"offer"` | B.5, B.3 |
| **3. Bring in** | | | | |
| B.7 | Cards brought in as a copy | M | `"copied"` | B.3 |
| B.8 | Cards linked | M | `"card_links"` | B.7 |
| B.9 | What the Studio's models read from the plot and the other subprojects | M | nothing | B.4, J.7, J.10 |
| B.10 | Measured, then on | M | nothing | B.9 |
| **4. The sweep** | | | | |
| B.11 | Sweep for phase B | M, repeatable | nothing | all |

Parts 1 and 2 and B.7 and B.8 need nothing of phase J that is not
built (J.1 to J.4b). B.9 waits for J.7 and J.10. B.1 and J.5 both add
call lines to `project.py`'s `model_dump`, `model_post_init` and
`activate_subproject`; whichever is built second adds its lines beside
the first's.

Each part ends with a gate the writer passes before the next starts
([checklist.md](checklist.md), section 2).

## As built (B.11, 16 December)

The sweep read this file against what B.1 to B.10 built. Where they
differ, the code is as below; the Outcome of each piece has the detail.
`tests/test_phase_b_sweep.py` runs every action below against a
comparison of the project's folder.

- **Held and stored (B.1).** A Studio's look is every field of
  `VideoStudio` that is not a list, so it includes the backend last
  picked (`backend_preference`). `"cards"` names only a card whose part
  does not say where it is (an own Studio's card tied to no part of
  it). `studios.json` is written only when the project has an entry or
  the file is already there, and not rewritten when nothing changed. A
  file from a newer app is read and never written. A line whose cards
  are in two Studios is held aside (`_loose_hops`) and written back.
- **Missing or unreadable (B.1; seen by B.11).** With `studios.json`
  missing, the recovery copies are used and the writer is told so at
  every open until the next save writes the file again. With it
  unreadable, `safe_store` sets it aside and says so, and the recovery
  copies are used and said too: **two notices** for one open, not one
  (question B.11 (a)). The set-aside file is never saved over.
- **Every reader (B.2).** `studio_follow` points the board, strip and
  inspector at the open Studio on a switch (built once, loaded again).
  The part last worked on is kept when it is another subproject's (the
  list shows All). A checkpoint restored points the Studio at the
  project read again; the rest of the window is not refreshed (question
  B.2 (a)). A project's own video (▶ Add a video… on the project) goes
  into the open Studio (question B.2 (b)).
- **The tabs (B.3).** The Studio's tab is moved with `moveTab`, only
  when the line is in one of the two known orders (a line the writer
  dragged is left alone until the next start), and not while the Studio
  is in its own window. There is no breadcrumb on the Studio in
  Nocturne; the status line names whose Studio it is (question B.3 (d)).
  An Undo of **Give it its own** after a save leaves the entry with
  `"own": false`.
- **A card's text (B.4).** The slide agent and the chat's reach read no
  card's text, so they were left as they were. The slim chapter editor
  in the slide, video and group editors lists another subproject's part
  a card reads, read-only, with **Open in The Storm**.
- **The series (B.5, B.6).** Decks are noted in `"sources"` too. A part
  whose only card is its own video (F.10) is not offered. The offer's
  entry is also at the end of More ▾ and of the Board's +; after a
  partial make the line offers the unticked parts again (question B.6
  (d)). The make's Undo lasts until the writer's own save. **After an
  Undo following a save, `studios.json` keeps an empty `"cards": {}`
  where it had none** (found by B.11; read as no pins; nothing lost).
- **Copy (B.7).** Decks are not copied (question B.7 (b)). Six places
  that write a card's file at a counted or fixed name call
  `studio_cards.own_before_change(…, fresh=True)`; no editor changes a
  card's own file in place today, so the copy-on-change branch has no
  caller yet (it is tested). Bring in… is a button where the row has
  room, else an entry under More ▾.
- **Link (B.8).** `"card_links"` is keyed by Studio (`"main"` or an own
  Studio's id), so a sharing subproject's link is the shared Studio's.
  The deck editor gains **＋ Card…** where its Studio links cards. A
  linked card shows whatever part the filter shows. Show beside for a
  card is not built (question B.8 (c)).
- **What models read (B.9, B.10).** J.10's default rule gained three
  sources (cards linked, cards copied, cards' text), so the chat, the
  Critique and the Plot AI also read those subprojects (question B.9
  (b)). Measured, then on: the rewrite, the actions and the slide agent
  on both tiers; AI fill only for a model on this computer
  (`studio_context.ON`).
- **The safety check (B.11)** counts the side file's links, copies,
  sources and a hidden offer (counts only, no names).
- **Load storyboard across Studios (B.11 (b), fixed 17 Dec).** A board
  saved from one Studio and loaded into another: each card another
  Studio still holds comes in as a copy with new ids (B.7's
  `fresh_copy`), noted under `"copied"`, tied to no part when its part
  is another Studio's, and pinned where it lands; the board's lines and
  decks follow the new ids. A deck another Studio holds is left out when
  its part is that Studio's (the file still has it). The status line
  says so. A board loaded back into its own Studio, and every project
  with one Studio, load exactly as before (`src/data/studio_load.py`).

## Found while planning, and not in these pieces

Each is in the checklist's section 3 with a recommendation.

- **In an older version of the app, cards of two Studios can sit on
  one square of the board,** since each Studio has its own grid.
  Arrange there spreads them out. Nothing is lost.
- **A linked card is not on the Board's grid,** only in the strip and
  the side panel.
- **"Show beside" for a linked card** is not built: J.9's window shows
  a part or a plot.
- **Adding a project as a subproject (J.12) still does not bring its
  Studio.** Its files would have to be copied.
- **A subproject's Studio set to share again** has no control on
  screen; it is the Undo of "Give it a Studio of its own…".
- **The Studio's model, backends and install state** stay the app's
  (Settings), not a subproject's.
