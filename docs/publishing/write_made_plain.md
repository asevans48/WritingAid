# Write made plain

The design for pass 5 (pieces LF.1 to LF.10), on `look_and_feel_v5`. Every
session doing an LF piece reads this file whole before its brief.

## What the writer asked

On 23 December the writer asked for an honest answer: is the Write screen
simple enough to pick up without being told, leaving aside setting up models
and Export? The answer, from the screen pictures of that day and the menus as
the harness counts them:

- **Yes** for writing itself: the page has nearly the whole window; font,
  size, B I U and the heading style are where any word processor puts them;
  Improve is the one button that stands out; Chat is a box and a Send button;
  the list at the left reads like files and folders.
- **Not yet** for getting feedback on a chapter. There are six ways in
  (Review ▸ Analyze's seven reports, "Critique this chapter", Feedback's
  "Find the next fixes", Feedback's separate "Analyze" box, the Tests menu's
  twenty or so checks, and Chat) and nothing says which to use.
- **Some names describe the app's parts, not what a writer wants:**
  "Companion", "the Improve window", "Mode: General Assistant", a model's
  token count in Chat's head. "Draft" points two ways (the Draft menu holds
  saving and Word files; "Write a draft" is under Review). "Tests" reads as
  software tests and holds reading checks.
- **Some things are there twice,** such as "Check consistency" in the Review
  menu.
- **The Planner's empty state** tells the writer to "Switch Chat to Writer
  mode + Output: Outline".
- **Three things look broken:** the Planner is cut off at the right now that
  the panel opens at 300 px; the panel's tab names are too pale to read; the
  pickers in the Light theme show a grey square for their arrow.

The writer's answer (23 Dec): do the small fixes now, plan the larger ones,
build them the same night, test at the end. "lets plan feedback
simplification and any name changes. lets also plan the removal of
multiplicity. if we can make the planner more intuitive lets do it."

## Part 1. The small fixes

Four pieces, each its own brief. None moves or renames anything.

| Piece | What is wrong | What right looks like |
|---|---|---|
| LF.1 | In Light, the pickers (font, heading style, Chat's "New chat" and "Mode") draw a small grey square where the arrow should be. Nocturne draws a chevron. | The same chevron in Light, in a grey that reads on Light's field. |
| LF.2 | The panel's tab names (Preview · Planner · Feedback · Chat) and Feedback's sub-tabs (This chapter · Whole book · Results) are `#a3a3a3` on `#efefef`, 2.2 to 1. | 4.5 to 1 or better for a tab that is not chosen, in both themes; the chosen tab still stands out. |
| LF.3 | Since S.27 the panel opens at 300 px. The Planner's head line and its row of buttons run off the right edge. | At 300 px nothing in any of the four tabs is cut off and nothing needs sideways scrolling: details wrap, titles elide, buttons get shorter words before they wrap. |
| LF.4 | The Planner's empty list says "Switch Chat to Writer mode + Output: Outline, and ask for an outline". | Plain words for what the list is for, and the ways to fill it that the Planner already has, each as a button. No mention of Chat's modes. |

## Part 2. The larger changes

Written 23 Dec from a survey of what every entry on Write calls. Nothing
here adds a feature or takes one away. It gives each thing one home, in the
place a new writer would look, under a plain name. **The writer's answers in
section 3 of the checklist stand over this part where they differ.**

### What a new writer comes to Write to do

| To… | They go to… |
|---|---|
| write and format | the page and the line above it (as now) |
| mend a sentence | **Improve** (as now) |
| turn spelling, grammar and style marks on and off | **Checks ▾** |
| hear it | **Read aloud ▾** |
| put in an annotation or a scene break | **Insert ▾** |
| start a new draft, save a version, bring in or send out a Word file | **Draft ▾** |
| be told what to fix, or get a report | **Feedback** |
| plan the chapter | the panel's **Planner** |
| ask something | the panel's **Chat** |

### The line above the page (LF.6)

Today: `font · size · B I U · style · Improve | Review ▾ Insert ▾ Draft ▾ Tests ▾`

After: `font · size · B I U · style · Improve | Checks ▾ Read aloud ▾ Insert ▾ Draft ▾ Feedback`

- **Review ▾ goes; what was in it is one step nearer.** "Checks" and "Read
  Aloud" were menus inside a menu. Each becomes its own menu on the line.
- **Checks ▾** holds what Review ▸ Checks held, in the same order, and
  "Check consistency (names, spellings)…" once (it was also under Analyze).
- **Read aloud ▾** is the same split button: a click reads the chapter; the
  arrow has Stop, Listen and mark, Read chapters…, Export audio file….
- **Insert ▾** is flat: "Annotation here", "View annotations", "Scene break
  here" (and a kind's own entries). "View annotations" was there twice.
- **Draft ▾** keeps its name and gains "Write a draft…" at its top (it was
  under Review). "Editing ▸" and "Manuscript ▸" become one "Manuscript ▸":
  the drafts to choose from, then Save as a new draft, Drop this draft…,
  Open a draft in its own window…. Split View stays. Under "Chapter ▸",
  "Save draft" and "View drafts…" become **"Save a version"** and **"Earlier
  versions…"**, so "draft" means one thing: a draft of the writing.
- **Feedback** is a plain button. It opens the panel at its Feedback tab.
  Everything that tells the writer about the chapter is there.
- **Tests ▾ and Review ▸ Analyze leave the line.** Every entry of both is in
  Feedback's "More reports ▾" (below).
- **Right-click on the page** keeps what acts on the words chosen or the
  place clicked (Improve this, the thesaurus, Look Up Context, a note or
  scene break here, heading style, read this aloud). The three entries that
  act on the whole chapter (Read Entire Chapter, Generate TTS Doc for
  Chapter, Stop Playback) are only in Read aloud ▾.
- **Not touched:** the menu bar at the top of the window (it holds the
  shortcut keys) and Shift-clicks that open an older, fuller view (they
  take no room on screen).

### Feedback: one way in (LF.5)

Today the tab stacks: a "Feedback" title and "+ Feedback"; the writer's own
cards; a "COMPANION" heading; the chapter's line and stage; three sub-tabs;
five sections each with its own button; "From the Critique"; "From the
Improve window"; "Readers"; "Import Readers' Comments…"; and an "Analysis"
box with an "Analyze" button. Fifteen buttons.

After, top to bottom:

```
 Chapter 1 · 2,340 words · Stage: First draft ▾
 ┌──────────────────────────────┐
 │  Get feedback on this chapter │   More reports ▾
 └──────────────────────────────┘
 What to fix next, most important first.

 This chapter · Whole book · Reports
 ───────────────────────────────────
 Next fixes                (the list, open)
 Notes as you write        (only when there are notes)
 Where you left off
 … any section that holds something …

 From readers                     Add ▾
   (cards)        Which of these have I dealt with?
```

- **One coloured button: "Get feedback on this chapter".** It is today's
  "Find the next fixes" (no model needed; a model adds rewrites). Its list,
  "Next fixes", is under it and open. The link "The three that matter most"
  stays beside it.
- **"More reports ▾" holds every other way of asking,** grouped, each entry
  calling what it calls today:
  - Critique this chapter… (opens Revise ▸ Critique, as now; "(all reports)"
    is dropped from its name, since it runs the reports ticked there)
  - Reports ▸ Promises & character consistency · Prose · Characters ·
    Worldbuilding · Plot & pacing · Writing hints
  - As a reader ▸ Read as a reader (today's "Reader's eye" button) · Cold
    read · Hook and opening · Pacing and tension · Reader engagement ·
    Setups and payoffs
  - Voice ▸ and Scene ▸, Emotion, Personality, Interview ▸: as in today's
    Tests menu, for the kind of writing it is
  - Overly descriptive (today's "Check this chapter" button)
  - "Model: …" and "Change… ▸" at the foot, as in today's Tests menu
- **A report's answer shows where it does today:** a card under the third
  sub-tab, which is renamed from "Results" to **"Reports"** and is chosen
  when a report arrives.
- **A section with nothing in it is not drawn** (as "Readers" already is
  not). "Overly descriptive" and "Reader's eye" appear when they have
  something to show. "Next fixes" is always drawn.
- **Readers' feedback is one part, "From readers".** "Add ▾" has "Type a
  note…" (today's "+ Feedback") and "Import readers' comments…". The
  "Analysis / Analyze" box becomes the button **"Which of these have I
  dealt with?"**, shown when there is a card to check against (it needs a
  model, and says so without one).
- **The "Feedback" title and the "COMPANION" heading go:** the tab already
  says Feedback. "From the Improve window" becomes "Saved from Improve".
- The stage, "▾ all / ▸ all", Whole book's two sections and every card are
  as they are.

### The Planner made plain (LF.7)

Today, on Events: a title, a picture of the arc, "Story Events (in order)"
with "Source" and "+ Add", the list, then AI Generate · From Text ·
Auto-Order · Clear Plot Arc, then "Ask about the plan ▶" and "Check vs
Chapter". The answers to AI Generate, From Text and Check vs Chapter are
written into the "Ask about the plan" box, which is shut, so nothing seems
to happen; Check vs Chapter also jumps to the Subplots tab (an old tab
number). That last is a fault, mended here.

After:

```
 Events · About · To do · Notes · Subplots
 ─────────────────────────────────────────
 What happens in this chapter, in order.
   1 ☐ Mara reaches the pier            ↑ ↓ ×
   2 ☐ Voss is already gone             ↑ ↓ ×
 ┌──────────────┐
 │ + Add an event │   Outline from the text     More ▾
 └──────────────┘
 ▸ The arc              (the picture; opens and shuts)
 ▸ Ask about this plan  (opens by itself when an answer comes)
```

- **The list comes first,** with one coloured button, "+ Add an event".
- **One button makes the list for the writer.** "AI Generate" and "From
  Text" do the same thing when the chapter has words (both find the events
  in it). One button stays: it reads "Outline from the text" when the
  chapter has words (today's From Text) and "Suggest an outline" when it
  has none (today's AI Generate). With no model, "Outline from the text"
  uses the scene breaks, as it was meant to.
- **"More ▾"** holds the rest: Put in order (was Auto-Order), Edit as text
  (was Source), Compare with the chapter (was Check vs Chapter), Clear all
  events… (was Clear Plot Arc; it asks first).
- **An answer is seen.** When a planner button writes an answer, the "Ask
  about this plan" box opens and shows it, and the tab does not change.
- **Shorter tab names,** which also fit the narrow panel: "Description"
  becomes "About", "Todo List" becomes "To do". The title "Chapter
  Planning" goes: the tab already says Planner.
- The other four tabs keep what they hold.

### Chat's head, and the words left over (LF.8)

- **The count "0 / 200,000" leaves the head.** It is a model's measure. It
  moves into More ▾ as a line ("Room used: …"), and the head shows a short
  warning only when a chat is nearly full, as the chat already notes.
- **"Mode:" becomes "Help with:",** and the choices are named for what they
  help with: Anything (was General Assistant) · This chapter (Chapter
  Focus) · The plot (Discuss Plot) · Drafting (Writer Mode) · The world
  (Worldbuilding) · An interview (Interview). Only the words shown change;
  what is kept in a chat and what the code asks for by name stay as they
  are.
- **An untitled chat shows "Untitled chat"** in the picker, not "New chat",
  which reads as a button.
- **More ▾ loses "Clear":** it does what "New chat" does.
- **Words left over.** Every pointer in a tooltip, a message or an empty
  state that names a thing by its old place ("Review ▸ Checks", "Run a test
  from Write ▸ Tests") names the new one.

### Everything can be seen (LF.8b)

The writer, 23 Dec, on the pale and small things the small fixes left:
"stick to the color scheme but make sure everything is visible."

- **Words** a writer reads or presses: 4.5 to 1 or better against what they
  sit on. **Marks** that are not words (an arrow, a tick, a triangle, an
  icon): 3 to 1. **A thing that cannot be used yet:** 3 to 1, and paler than
  its neighbours.
- **Only the scheme's own colours.** A darker grey or violet that the theme
  already has; never a new one.
- **Known in Light:** the pickers' and the size box's arrows (2.6); the
  chosen tab's violet (3.9); white words on the violet buttons (4.47);
  "Project" and other small headings (4.2); a link such as Preview's
  "Export…" (4.47). Nocturne already reads well and stays as it is.
- **Preview's words are never under the type scale's smallest size.** In a
  panel too narrow for a whole line at that size, the page is drawn at that
  size and moved sideways (as before LF.3, which had shrunk the words to
  about 7 px to keep lines whole).
- **It stays so:** the screen check fails for Write's screens when a word
  falls under its figure.

### What is taken off, and where the thing lives

| Taken off | The thing lives in |
|---|---|
| Review ▸ Analyze ▸ Check consistency… | Checks ▾ ▸ Check consistency… |
| Review ▸ Analyze ▸ the six reports and Critique this chapter | Feedback ▸ More reports ▾ |
| Tests ▾ on the line | Feedback ▸ More reports ▾ |
| Insert ▸ the second "View annotations" | Insert ▾ ▸ View annotations |
| Draft ▸ "Editing ▸" as a menu of its own | Draft ▾ ▸ Manuscript ▸ |
| Feedback's "Check this chapter" and "Read this chapter as a reader" buttons | Feedback ▸ More reports ▾ |
| Feedback's "Analysis / Analyze" box | Feedback ▸ From readers ▸ Which of these have I dealt with? |
| Feedback's "+ Feedback" and the "Import Readers' Comments…" link | Feedback ▸ From readers ▸ Add ▾ |
| Planner's "AI Generate" beside "From Text" | one button, named for what it will do |
| Right-click ▸ More ▸ Text to Speech ▸ the three whole-chapter entries | Read aloud ▾ |
| Chat ▸ More ▾ ▸ Clear | Chat ▸ More ▾ ▸ New chat |

### The first-time walk (LF.9)

A test that stands for a new writer. For each of ten first things (make
this bold; mend this sentence; check my spelling; hear it; put in a scene
break; save a version; get feedback; get one report; plan the chapter; ask
a question) it finds exactly one place on Write that does it, by a name a
writer would guess. And across Write's line, Feedback, the Planner and
Chat's head, no two entries have the same words.

### Questions for the writer

In section 3 of the checklist, each with a recommendation: the line's five
names (a); "Get feedback on this chapter" as the button's words (b);
everything else under "More reports ▾" (c); empty sections not drawn (d);
readers' feedback as one part (e); the Planner's one outlining button (f);
the names changed (g); Chat's count and "Help with" (h); the menu bar and
right-click left as described (i); the counts' baseline lowered in LF.10
(j).

## Dangers

Each has bitten this app before, or would bite this pass.

1. **A thing goes out of reach.** Taking a second way in off the screen must
   never take the only way in. `scripts/layout_capabilities.py --check` and
   every line of `tests/data/layout_capabilities.json` say whether it has.
2. **A feature is removed by mistake for a duplicate.** Two entries with
   alike names may call different things. An entry is a duplicate only when
   it calls the same handler, or the writer has agreed the two are one.
3. **A rename breaks a kind's words.** Words on screen follow the
   manuscript's kind (`project_kind.say`, `kind_words`). Never write
   "chapter", "novella", "manuscript" or "book" straight into text another
   kind will see. A new name goes where the old one was defined.
4. **A rename is half done.** The menu says one thing and a tooltip, a
   message box, the Help text or a test says the other. Search for the old
   word everywhere, and say in the Outcome what was found and changed.
5. **A shortcut key is lost.** Keys stay, whatever moves.
6. **Something stored changes.** Nothing in this pass is stored in a project.
   A setting that remembers which menu or tab was open keeps working with
   its old value.
7. **A count rises.** No count above `screens_baseline.json`. This pass
   should make counts fall; when one falls, the baseline is lowered to match
   in LF.10, with the writer's agreement recorded.
8. **The narrow panel.** The panel is 300 px on most laptops. Anything drawn
   in it is tried at 300 px, at 1024 × 600 and at 150%.
9. **A test of the old drawing.** A test that pins an old name or an old
   place is changed, not loosened, and listed in the Outcome with what it now
   proves.
10. **The Light theme.** Every change is looked at in both themes.

## Rules for every LF piece

1. Check the branch: `look_and_feel_v5`.
2. Nothing is stored differently. No model is needed, and none is run.
3. No feature is removed. One home each (README, *One thing changes in this
   pass*).
4. Shortcut keys stay.
5. Words follow the kind.
6. Fits at 1024 × 600, at 150%, and in the panel at 300 px.
7. Files over 3,000 lines (`manuscript_editor.py`, `main_window.py`,
   `settings_dialog.py`) get call lines only.
8. Both themes are looked at: the harness for the screens touched, with
   `--theme both`, and the pictures read by the session itself.
9. Built first, tested at the end: compile and import, the `ALWAYS` files,
   its own tests, the harness for its screens. Marked `[~]` "not tested: due
   in LF.10".
10. One piece, then stop. Anything else found is written under *Found while
    building* at the end of this file and left.
11. Everything drawn can be seen (the writer, 23 Dec: "stick to the color
    scheme but make sure everything is visible"): words at 4.5 to 1 or
    better, marks at 3 to 1, a thing that cannot be used yet at 3 to 1, no
    words under the type scale's smallest size, and only colours the theme
    already has. A piece keeps to this for what it draws; LF.8b sweeps
    Write for what is left.

## Found while building

*(A session adds a dated line here, with the piece it was doing.)*

- 23 Dec, LF.1: in Light, Chat draws "AI:" at the right, under the writer's
  question, with the reply below it at the left; in Nocturne "AI:" heads the
  reply. Seen in the `chat_panel` pictures from before and after LF.1, so
  LF.1 did not cause it. Not looked into.
- 23 Dec, LF.2: other words under 4.5 to 1 in Light on Write and its panel,
  none of them tab names, all left: the Planner's "No outline yet…" (2.5;
  LF.4 rewrites it), Chat's token count (3.2), "Project" over the list and
  "COMPANION" in Feedback (4.2), and at 4.47 the white words on the violet
  buttons ("Find the next fixes", "Ask about the plan", "Send") and
  Preview's "Export…" link. Rows of tabs outside the panel still take the
  app's pale grey in Light.
- 23 Dec, LF.3: `test_chapter_parts.py`,
  `test_an_editor_made_through_the_steps_has_the_parts_it_had_before_the_move`,
  fails, and did before LF.3: `tests/data/chapter_editor_parts.json` is older
  than S.26b's size box and other later parts of the editor. For LF.10.
- 23 Dec, LF.3: `test_taken_after_any_number_of_steps_is_finished_first` (the
  same file) failed once with `-n 4`, at step 3, and passed in the 12 runs
  after it. The cause was not found.
- 23 Dec, LF.3: with the Planner's conversation open and an event offered in
  it, two buttons are coloured ("Ask about the plan" and "Add to chapter").
  LF.7 changes the first.
- 23 Dec, LF.4: with no model set, the Planner's From Text makes nothing. "No
  local model configured…" comes back as if it were a model's answer, so its
  own way without a model never runs, and "Couldn't build an outline from the
  text" is written in the conversation, which is shut. For LF.7.
- 23 Dec, LF.4: the Planner's "Source" and "Checklist" set the focus with a
  timer that does not look first (`outline_panel._toggle_mode`). If the
  chapter's editor is deleted in the moment after the click, the error would
  close the app. Seen once, in a test that shut the editor at once.
  `soon(…)` mends it. For LF.7, which moves that button.
- 23 Dec, LF.5: the harness counts no menu that is filled as it opens, except
  the line's and Chat's. Feedback's new menus are 29 entries it reports as 0
  (question LF.5 (b)).
- 23 Dec, LF.5: "Which of these have I dealt with?" sends a card's title and
  source with its words, as Analyze did. If the writer typed a reader's name
  there, the model sees it. Imported comments and their names are never sent.
  Not changed here.
- 23 Dec, LF.6: "New blank version" (it was "New blank draft") keeps a copy of
  the chapter's words, not a blank one: `Chapter.add_revision` puts the current
  words in when it is given none. From before this pass; not changed.
- 23 Dec, LF.6: `size_box.py` writes a colour by number, so
  `test_hand_colours.py` fails. From S.26b. For LF.10.
- 23 Dec, LF.6: a Next fixes card let go by Python raised an error as it was
  hidden, which can close the app. Seen once, as a test ended. Mended, with a
  test that failed before.
- 23 Dec, LF.6: Read aloud ▾'s "Export audio file…" makes a text file for a
  speech program, not audio. Named so before this pass. For LF.8.
- 23 Dec, LF.7: LF.4's two faults above (From Text with no model; the focus
  timer) are mended. So is one more: an event added while the list was shown as
  text was lost.
- 23 Dec, LF.7: a to-do's "made on" time is written afresh at each save. From
  before this pass; not changed.
- 23 Dec, LF.7: a test in `test_panel_tabs.py` about a note that comes or goes
  fails when it is run alone. It leans on what earlier tests left in Feedback,
  since LF.5. For LF.10.
- 23 Dec, LF.8: in Light a ticked event in the Planner is a green square with no
  tick in it. For LF.8b. Chat's "AI:" at the right (LF.1's note above) is still
  there.
- 24 Dec, LF.8b: Worldbuilding, Plot, the revision window and others write the usual
  violet for words and under white words themselves (3.9 to 4.47 in Light), and
  Light's pale grey is still used for hints on the window's grey (4.2). Seen on
  the Critique, Plot, Characters and the main screens; the rest were not drawn.
- 24 Dec, LF.8b: the tick in an event's box (LF.8's note) is mended. The slider on an
  event's card is drawn by the system, with a dark bar in both themes; left.
- 24 Dec, LF.8b: a test's worker ends in `test_find_anything.py` in some runs with `-n
  4`: no application is there when the main window is made. Seen on 19 Dec too.
  Not looked into further. For LF.10.
- 24 Dec, LF.8c: the app does make sound files already: File ▸ Export Audio Book…
  writes a WAV for the open part, some of them or all. LF.8c's brief took it for a
  new feature. The speech program's window now points there.
- 24 Dec, LF.8c, about the writer's words, from before this pass, not mended:
  Chat's drafting (`beat_draft.prepare`, "a new draft" or "redo") in a chapter of a
  saved draft of the manuscript gives that chapter the main one's folder and writes
  the draft's words over the main chapter's file. Shown by calling it on an
  invented project; whether Chat can be used there on screen was not tried.
- 24 Dec, LF.8c, the same, read from the code and not tried: Chat's "write the
  whole chapter" saves the words of the last save as "Pre-rewrite draft", not what
  was typed since (`main_window._dispatch_long_form_writing` does not call
  `save_to_model` first); its first words then clear the page. And a new draft of
  the manuscript (`create_draft_from_current`) fills a version that is empty, or was
  not read in, with the chapter's present words, in the copy only.
- 24 Dec, LF.8c: the text file for a speech program is always named
  `chapter_tts.txt`, whatever part it is made from, so each writes over the last
  (`show_tts_document_generator` does not find the part's name). From before this
  pass; not changed.
- 24 Dec, LF.8c: Feedback at 300 px moves sideways when every section is open and
  holds something: by 8 px in Light and 31 px in Nocturne, where the notes' row of
  buttons is cut off. The harness has no such screen. From before this piece.
- 24 Dec, LF.9: two things on Write can still be done from two places, both by a link
  inside a sentence: the Planner's empty list names "Outline from the text" and the
  name presses the button under it; a script's Next fixes says "Listen first: Read it
  aloud · Listen and mark", which Read aloud ▾ does too. Left, and asked (LF.9 (a), (b)).
- 24 Dec, LF.8d: of LF.8c's lines above, two are mended: Chat's drafting in a saved draft
  of the manuscript, and Chat's "write the whole chapter". Left as they were: a new
  draft of the manuscript filling an empty version in its copy, and `chapter_tts.txt`.
- 24 Dec, LF.8d, about the writer's words, from before this pass, not mended: with a
  saved draft of the manuscript open, moving, adding or deleting a chapter gives the
  draft's chapters the main chapters' folders
  (`manuscript_editor._relocate_chapter_folders`), and deleting one then deletes the main
  chapter's folder on disk. Shown on an invented project. LF.8d (a).
- 24 Dec, LF.8e: the line just above is mended.
- 24 Dec, LF.8e, from before this pass, not mended: dropping a saved draft with "Preserve
  chapter revisions" gives its versions to the main chapter with the same **number**
  (`delete_draft`), which is the wrong one if chapters were moved in the draft. Shown;
  nothing is written over. LF.8e (b).
- 24 Dec, LF.8e, about the writer's words, from before this pass, not mended: in the main
  manuscript, when the disk refuses to move one chapter's folder during a move,
  `Chapter.finalize_relocation` deletes that folder. Shown by making the move fail. And a
  chapter inserted and moved with no save between takes its neighbour's folder; shown by
  calling the code. LF.8e (c).
- 24 Dec, LF.10: a section in the panel (`CollapsibleSection`) reckoned its height at the
  width its words would like, so at 300 px a full "Where you left off" squeezed its own
  heading to 10 px. Mended in `ui_kit.py`.
- 24 Dec, LF.10: the crash in `test_find_anything.py` did not come back in three runs, and
  its cause was not found. The tests make and end the application hundreds of times; the
  app does it once. LF.10 (a).
- 24 Dec, LF.11: LF.8e's last line above (a folder the disk will not move, and a chapter
  never saved) is mended. Three rarer things when the disk refuses were found and left:
  LF.11 (a).
- 24 Dec, LF.13: two of LF.8c's lines above are mended: the text file for a speech program,
  and Feedback moving sideways at 300 px.
- 24 Dec, LF.14: the pale words outside Write in Light are mended. In Nocturne the stages in
  Critique, words on buttons that cannot be pressed, and stars are under their figure on the
  other screens; found and left: LF.14 (b).
- 24 Dec, LF.14: the tests' clearing up after LF.13 (`tests/conftest.py`) failed after a test
  that breaks the settings store. Mended.
- 24 Dec, LF.15: the cause of the crash in `test_find_anything.py` (LF.8b's and LF.10's lines above)
  was found, and it is mended: the tests keep one application. The app itself crashed as it was closed, since
  SP.17; mended. Found and left: Read aloud does not say when a voice fails. LF.15 (c).
- 24 Dec, LF.17: LF.11's three rarer things are mended, and a fourth: a chapter could open empty, and be
  saved so, when its folder was renamed on opening and the save after it failed. Left: the app ended by
  force between a move of chapters and its save; and a project in the very old form (a file for each
  chapter, no folders) whose first save fails, which was read and not tried.
- 24 Dec, LF.17: in the harness's pictures of Bulk Cut's window no tick boxes are seen beside the chapters,
  in either theme. Not looked into, and not changed here.
- 24 Dec, LF.18: LF.8e's line above about dropping a saved draft is mended. It was worse than it said: the
  versions of a chapter that matched no number and no title were lost. Shown and left: a new draft fills the
  earlier versions of its copies with the chapter's present words (LF.8c's line above). LF.18 (a).
- 24 Dec, LF.19: LF.15's line above is mended: Read aloud says when a voice fails. Found and left: voice input
  (dictation) has the same fault, so what is said is never written. LF.19 (a).
- 24 Dec, LF.20: LF.14's line above about Nocturne is mended, and so are the tick boxes in Bulk Cut (LF.17's line above) in
  Nocturne. In the harness's pictures those boxes cannot be seen in Light either; left: LF.20 (a). In Light, "↺ Reset to the
  main page's picks" in the training library is 1.3 to 1 while it cannot be pressed; left.
- 24 Dec, LF.22: LF.18's line above about a new draft's earlier versions is mended (it was LF.8c's too). Found and left: a chapter
  whose version in use has lost its file opens with another version's words, unsaid, and the next save keeps them under
  that version's number. LF.22 (a).
- 24 Dec, LF.23: Manage Drafts asks and drops as Drop Draft does. Found and left: its list cannot tell two drafts with the same name and
  number of chapters apart, and takes the first. LF.23 (a).
- 24 Dec, LF.23b: LF.22's line above about a missing file is mended: the chapter says so, and nothing is saved in that version's
  place until the writer types or chooses. Found and left: Export uses the words shown and does not say so. LF.23b (a).
- 24 Dec, LF.24: what was deleted has one home, File ▸ Put Back Deleted…, under Project Checkpoints; Delete's question and Bulk Cut
  name it. Found and left: in Light a coloured button that is off looks almost as if it were on. LF.24 (a).
- 24 Dec, LF.25: a dropped subproject and a dropped draft are in File ▸ Put Back Deleted… too; LF.23's line above about Manage Drafts' list is
  mended. Found and left: a dropped subproject's draft that is open in a window of its own stays open there, and what is then typed in it is not
  saved. What else is deleted for good is listed in brief 416: LF.25 (a).
- 24 Dec, LF.26: what is deleted is erased 14 days later, when its project is opened; what was deleted before LF.24 is kept (Part 5 (c)).
- 24 Dec, LF.28: LF.20's line above about Light (a list's tick boxes, and the Reset button) is mended, and LF.24's about a coloured button that is off.
  Found and left: in Nocturne a partly ticked row in a tree looks like an empty one. LF.28 (b).
- 24 Dec, LF.30: `scripts/tests_for.py` says that its `ALWAYS` files are never cut, but `--most` cut one (`test_window_start.py`) when a changed
  file is used by every test. It was run by hand. Not mended.
