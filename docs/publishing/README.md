# Plan: Write made plain (look and feel, pass 5)

Started afresh on 23 December 2026, on the branch `look_and_feel_v5`.

Everything in the earlier plan is built, tested and merged. A writer can sit
down and write with the app. This pass is about one thing: **a new writer
should be able to use the Write screen without being told how.** Typing,
formatting, Improve, Chat and moving between chapters already work that way.
Getting feedback on a chapter does not: there are six ways in, some named
after how the app is built, and some things appear twice.

The pass has two parts, with a break between them:

- **Part 1, the small fixes.** Four things that look broken or are hard to
  read. Built first.
- **Part 2, the larger changes.** One home for each thing on Write, plainer
  names, one way in to feedback, a Planner that explains itself. Built after
  the writer has read the plan in [write_made_plain.md](write_made_plain.md)
  and answered its questions.

Everything is tested once, at the end (LF.10).

**Not in this pass:** setting up models (the writer expects a learning curve
there) and Export, which is an expert's tool. Screens other than Write are
touched only where they share a part with Write.

## Where the earlier plan is

Nothing was deleted.

- [README-to-23-dec.md](README-to-23-dec.md): the plan, rules, tracker and
  decisions up to 23 December (phases 0 to Z, SP, PC and the follow-ups).
- [checklist-to-23-dec.md](checklist-to-23-dec.md): its checklist, rounds 100
  to 317. Things to try and questions not answered there are still open
  there; the ones that matter to this pass are repeated in
  [checklist.md](checklist.md).
- [pieces/](pieces/): the earlier briefs, numbers up to 387, stay where they
  are (two tests read them). This pass's briefs start at 388.
- The phase documents ([simple_layout.md](simple_layout.md),
  [speed.md](speed.md), [right_context.md](right_context.md) and the rest)
  stay as the record of why things are as they are. A session reads one only
  when its brief says so.

## How to work through this plan

1. **One piece per session,** in the order of the tracker below. The brief is
   in `pieces/`. Read [write_made_plain.md](write_made_plain.md) whole first:
   it is short, and it has the map of where everything goes, the dangers and
   the rules.
2. **Check the branch first:** `git branch --show-current` must answer
   `look_and_feel_v5`. Stop if it does not.
3. **Built first, tested at the end** (the writer, 23 Dec: "lets test the
   changes at the end"). A piece runs only: its files compile and import; the
   `ALWAYS` files of `scripts/tests_for.py`; its own tests; and, because every
   piece here changes what is drawn, the screen harness for the screens it
   touched. No `tests_for.py --run`, no full harness, no full suite. Its mark
   is `[~]` "not tested: due in LF.10" until LF.10 has run.
4. **Finish as the brief's *When you finish* says,** then stop. Do not start
   the next piece.

## Rules every piece follows

The sixteen rules of the earlier plan all stand; they are written out in
[README-to-23-dec.md](README-to-23-dec.md#rules-every-piece-follows). In one
line each:

1. Three tiers, always: no model, a local model, a general model.
2. No new configuration: models are the writer's choice in Settings.
3. The writer's voice.
4. Clues, not proof.
5. The writer accepts every prose change.
6. Intuitive UI: one main action per screen.
7. Nothing crashes the app.
8. Tested.
9. Server prompts wait.
10. Stay inside the piece.
11. Backwards compatible: a project from before opens, looks and saves
    unchanged; a Novel's file byte for byte.
12. Fits any screen: 1024 × 600 and 150% scaling.
13. Declutter: no count rises above `screens_baseline.json`.
14. Leave the code smaller: files over 3,000 lines get call lines only.
15. Nothing is overwritten and nothing is lost.
16. The writer's machine and their choice.

**One thing changes in this pass** (the writer, 23 Dec: "lets also plan the
removal of multiplicity"). Rule 11 used to add "an older way in stays as a
shortcut". From this pass: **no feature is removed, but each has one home.**
A second menu entry or button that does the same thing as another is taken
off the screen. Keyboard shortcuts stay. Every line of
`tests/data/layout_capabilities.json` keeps a passing test, so nothing goes
out of reach. What was taken off, and where the thing now lives, is listed in
the piece's Outcome and in the checklist for the writer to check.

## Tracker

`[ ]` to build, `[~]` built and not yet tested (or a target missed), `[x]`
built and tested. A session changes a mark only for the piece it did.

**Part 1. The small fixes** (in this order)

1. [x] [LF.1](pieces/388-LF.1-the-pickers-in-light-draw-their-arrow.md) The pickers in Light draw their arrow (S): the font, heading style, New chat and Mode pickers show a small grey square where the arrow should be. *Built 23 Dec (round 1): Light now draws Nocturne's chevron in every picker, from one rule both themes share; Nocturne is unchanged; tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
2. [x] [LF.2](pieces/389-LF.2-the-panels-tab-names-can-be-read.md) The panel's tab names can be read (S): Preview · Planner · Feedback · Chat and Feedback's three sub-tabs are pale grey at 2.2 to 1; they need 4.5 to 1 in both themes. *Built 23 Dec (round 2): in Light a tab that is not chosen is now 6.6 to 1, the Planner's five tabs with it; an empty Results is paler (4.2 to 1) because it cannot be chosen; Nocturne is unchanged; tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
3. [x] [LF.3](pieces/390-LF.3-the-panel-fits-at-its-narrowest.md) The panel fits at its narrowest (S–M): since the panel opens at 300 px (S.27) the Planner is cut off at the right; nothing in any of the four tabs may be cut off or need sideways scrolling at 300 px. *Built 23 Dec (round 3): the Planner's five tabs, Feedback's notes and Preview fit at 300 px with no sideways bar; rows wrap, long titles end in "…", and Preview's words are smaller in a narrow panel (a question in section 3); the harness now reports a part of the panel that is cut off; tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
4. [x] [LF.4](pieces/391-LF.4-the-planner-says-what-to-do-when-it-is-empty.md) The Planner says what to do when it is empty (S): today it says "Switch Chat to Writer mode + Output: Outline". *Built 23 Dec (round 4): the empty list says what it is for, with "+ Add an event" (the Planner's "+ Add") and a line that points at From Text once there are 30 words, and says when that needs a model; tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*

**Break.** The writer reads Part 2 of
[write_made_plain.md](write_made_plain.md) and answers its questions
(section 3 of the checklist).

**Part 2. The larger changes** (in this order)

5. [x] [LF.5](pieces/392-LF.5-feedback-one-way-in.md) Feedback: one way in (M–L): one coloured button, "Get feedback on this chapter"; every other report and test under "More reports ▾"; empty sections not drawn; readers' feedback as one part. *Built 23 Dec (round 5): as planned, in `src/ui/feedback_one_way.py`; Feedback's buttons 16 → 11 and sections 9 → 6; the new menu's 29 entries are not in the harness's count (question LF.5 (b)); tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
6. [x] [LF.6](pieces/393-LF.6-the-line-one-home-each.md) The line above the page: one home each (M): Checks ▾ · Read aloud ▾ · Insert ▾ · Draft ▾ · Feedback; Review ▾ and Tests ▾ leave the line; nothing twice. Needs LF.5. *Built 23 Dec (round 6): as planned, in `src/ui/write_line.py`; at 1024 px the line's tools are drawn smaller so that all five fit; Write's menu entries 52 → 25, but its buttons 15 → 16, so the harness reports that one rise (question LF.6 (a)); tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
7. [x] [LF.7](pieces/394-LF.7-the-planner-made-plain.md) The Planner made plain (M): the list first, one outlining button, the rest under More ▾, answers that are seen, shorter tab names. *Built 23 Dec (round 7): as planned, in `src/ui/planner_plain.py`; the Planner's buttons 8 → 5; "Outline from the text" works with no model, and Compare's answer is seen; the four entries of More ▾ are not in the harness's count (question LF.7 (b)); tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
8. [x] [LF.8](pieces/395-LF.8-chats-head-and-the-words-left-over.md) Chat's head, and the words left over (S–M): the count out of the head, "Help with:", "Untitled chat", "Clear" gone, old pointers mended. *Built 23 Dec (round 8): as planned; the head's warning is in `src/ui/chat_head.py`, at three quarters of the room; a new test refuses old names on screen; questions LF.8 (a) and (b); tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
8b. [x] [LF.8b](pieces/398-LF.8b-everything-on-write-can-be-seen.md) Everything on Write can be seen (M; the writer, 23 Dec: "stick to the color scheme but make sure everything is visible"): words at 4.5 to 1, marks at 3 to 1, in both themes, with only the scheme's own colours; Preview's words never under the smallest size; the screen check fails for Write when a word falls under. After LF.8. *Built 24 Dec (round 9): 100 things in Light and 17 in Nocturne were under their figure, now none; `src/ui/seen.py` picks the readable step of a colour the theme has; Preview's words are never under 10 px, with a sideways bar in a panel under about 420 px; questions LF.8b (a) and (b); tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
8c. [x] [LF.8c](pieces/399-LF.8c-three-older-faults-mended.md) Three older faults mended (S–M; the writer, 23 Dec: "the older faults should be addressed"): "New blank version" is blank, with the words that were there proved safe in the version before it; "Export audio file…" is named for the text file it makes; a reader's name typed as a card's source is never sent to a model. After LF.8b. *Built 24 Dec (round 10): the page's words are in the version before, on disk, before the page is emptied (`src/models/blank_version.py`); the entry is "Export text for a speech program…"; a card's source is not sent; questions LF.8c (a) to (c); tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
8d. [x] [LF.8d](pieces/400-LF.8d-chats-drafting-keeps-the-words.md) Chat's drafting keeps the words (S; found by LF.8c, older than this pass; rule 15): Chat's drafting in a saved draft of the manuscript no longer writes over the main chapter's file; "write the whole chapter" keeps what was typed since the last save, or does not start. After LF.9, before LF.10. *Built 24 Dec (round 12): both faults were there and are mended, with one rule for whose files a chapter's versions go in (`src/models/own_files.py`) and the page kept before a rewrite (`src/ui/before_rewrite.py`); a worse one was found and left, a chapter deleted inside a saved draft (question LF.8d (a), to answer before LF.10); tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
8e. [x] [LF.8e](pieces/401-LF.8e-a-saved-draft-never-touches-the-main-folders.md) A saved draft never touches the main chapters' folders (S; found by LF.8d, older than this pass; rule 15): with a saved draft of the manuscript open, adding, moving or deleting one of its chapters no longer moves or deletes a main chapter's folder. After LF.8d, before LF.10. *Built 24 Dec (round 13): the fault was there and is mended by LF.8d's one rule (`src/models/own_files.py`), with a guard in the model; the question asked says what is true; one rare fault in the main manuscript's own moves was found and left (question LF.8e (c), to answer before LF.10); tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*

**The end**

9. [x] [LF.9](pieces/396-LF.9-a-first-time-walk.md) A first-time walk (S): a test that a new writer's ten first things are each found in one place, by a plain name, and that no two entries on Write have the same words. *Built 24 Dec (round 11): a test only, for a Novel and a Podcast; the ten things are each in one place; two links inside sentences are a second way to a button (questions LF.9 (a) and (b)); tested in LF.10 (round 14, 24 Dec): 11,794 passed, 125 skipped, 1 failed and mended; 7,751 passed, 5 skipped, none failed after the mends; the harness clean in both themes.*
10. [x] [LF.10](pieces/397-LF.10-the-test-round.md) The test round, and a copy to write with (M): the picker over everything changed since the last clean round (which also covers S.26, S.26b, S.27 and S.27b of 23 Dec, built and not yet through a test round), the harness in both themes, the layout check, the safety check on copies of the two projects; then a new copy of the app. *Run 24 Dec (round 14): 11,794 passed, 125 skipped, 1 failed and mended (194 changed files, 19 min 7 s); 7,751 passed, 5 skipped, none failed after the mends (14 min 52 s); left for a full run: 12 files; no full suite. The harness found a squeezed heading in the panel in Nocturne, mended, then was clean in both themes. The three menus filled as they open are counted, and the baseline changed once. The layout check passes; copies of both projects are safe. The copy is `../WritingAid-new-plain-24dec` (281 of its tests passed). The cause of the crash in `test_find_anything.py` was not found (question LF.10 (a)).*

**Part 3. After the test round** (planned 24 Dec; the writer: "finish the rest
… ill take any recommendations as I will be gone"). In this order. Each is
`[~]` "not tested: due in the next test round" until LF.16 has run; it ran on 24
Dec (round 20).

11. [x] [LF.11](pieces/402-LF.11-a-folder-the-disk-will-not-move-is-kept.md) A folder the disk will not move is kept (S; LF.8e (c), older than this pass; rule 15): a move of chapters' folders happens whole or leaves every folder as it was; no folder is deleted to make room for another; a chapter never saved takes no neighbour's folder. *Built 24 Dec (round 15): both faults were there and are mended, with three more in the same move (a drive that has gone, a stray folder in the way, a project opened after a refusal), in `src/models/folder_moves.py` and `src/ui/chapter_order.py`; the order on screen goes back and the writer is told why; dragging several places is one move; three rarer things found and left (question LF.11 (a)); tested in LF.16 (round 20, 24 Dec): the full suite, 12,358 passed, 125 skipped, none failed; the harness clean in both themes.*
12. [x] [LF.12](pieces/403-LF.12-the-panel-stays-open-when-a-chapter-is-chosen.md) The panel stays open when a chapter is chosen (S; the writer, 24 Dec: "if the user leaves the chat open, we need it to stay open"): open the app, click Write, click a chapter: Chat no longer closes. Open until the writer closes it, closed until the writer opens it. *Built 24 Dec (round 16): only Preview was carried over from the box at the right when a chapter opened, never Chat; now the panel stays on whichever of its four tabs was in sight, from the list, Next, Previous, another subproject and another project, and closed it stays closed; in `src/ui/chat_side.py`, with no new flag; questions LF.12 (a) and (b); tested in LF.16 (round 20, 24 Dec): the full suite, 12,358 passed, 125 skipped, none failed; the harness clean in both themes.*
13. [x] [LF.13](pieces/404-LF.13-three-small-things-left-over.md) Three small things left over (S): the speech text file is named for the chapter; Feedback fits at 300 px with every section open; the panel's width is remembered between starts (S.27 (a)). *Built 24 Dec (round 17): the speech text had no save window and wrote over the last one unasked, so it now asks where, offering the title as the name (`src/ui/speech_file.py`); in Feedback it was the Next fixes card that was too wide, by as much as 503 px with a long suggestion; the width you drag is kept in the app's settings as a share of the window (`src/ui/panel_width.py`); questions LF.13 (a) and (b); tested in LF.16 (round 20, 24 Dec): the full suite, 12,358 passed, 125 skipped, none failed; the harness clean in both themes.*
14. [x] [LF.14](pieces/405-LF.14-light-can-be-read-on-every-screen.md) Light can be read on every screen (M; colours only): the 621 texts under 4.5 to 1 on 313 screens outside Write, mended by cause with the scheme's own colours; the screen check then fails for those screens too. *Built 24 Dec (round 18): 646 texts on 327 screens when it began, 26 now, all of them the "Reports" tab that cannot be used yet; fields have an edge that can be seen (3.5 to 1) on every screen in Light, and Critique's stages can be read; only "Choose Color" changed in Nocturne; the harness now fails for any screen in Light; questions LF.14 (a) and (b); tested in LF.16 (round 20, 24 Dec): the full suite, 12,358 passed, 125 skipped, none failed; the harness clean in both themes.*
15. [x] [LF.15](pieces/406-LF.15-the-tests-keep-one-application.md) The tests keep one application (S–M; LF.10 (a); tests only): one `QApplication` for each test process, as the app has, and a guard; the crash report of 23 Dec read. *Built 24 Dec (round 19): both crashes were one fault of the tests, found and shown: an application let go in a server's thread was deleted under a later test; now `tests/one_app.py` makes one and `test_one_app.py` refuses another; the crash report was the writer's own app, which ended itself as it was closed (six times on 23 Dec), mended in `enhanced_text_editor.py`; questions LF.15 (a) to (c); tested in LF.16 (round 20, 24 Dec): the full suite, 12,358 passed, 125 skipped, none failed; the harness clean in both themes.*
16. [x] [LF.16](pieces/407-LF.16-the-second-test-round-and-the-full-suite.md) The second test round, the full suite, and the copy made again (M): the full suite (the writer took LF.10 (a)'s recommendation), the harness in both themes, the layout check, the safety check on copies; then `../WritingAid-new-plain-24dec-b`. *Run 24 Dec (round 20): the full suite, 12,358 passed, 125 skipped, none failed, 22 min 9 s, at the first run, so nothing was mended and it was not run again; no test process ended. The harness, every screen in both themes, is clean, with no count above the baseline; texts under 4.5 to 1: Light 26 (all "Reports", which cannot be used yet), Nocturne 0; round 14 had 625 and 1. The layout check passes; copies of both projects are safe. The copy is `../WritingAid-new-plain-24dec-b`.*

**Part 4. After the second test round** (planned 24 Dec; the writer: "ill take
all recommendations"): the pieces recommended as "a small piece after this
pass". In this order. Each is `[~]` "not tested: due in the next test round"
until LF.21 has run; it ran on 24 Dec (round 25).

17. [x] [LF.17](pieces/408-LF.17-a-deleted-chapter-is-kept-and-three-rarer-faults.md) A deleted chapter is kept, and three rarer faults (S–M; LF.8e (a), LF.11 (a); rule 15): a deleted chapter's folder goes to the project's `_deleted` folder; a refused delete is noticed; folders moved and a save that failed no longer swap words between titles; the Video Studio keeps the old recording until the new one is whole. *Built 24 Dec (round 21): all four faults were there and are mended, with two more of the same kind (a folder renamed on opening before a save that failed, whose chapter was then saved empty; an edited recording with no sound in it); a move of chapters now stands only when the save after it worked; a deleted chapter's Planner and annotations are not kept (question LF.17 (a)); tested in LF.21 (round 25, 24 Dec): 11,849 passed, 125 skipped, 2 failed, both in one test that shared a folder with the others, mended; 75 passed, none failed after it; the harness clean in both themes.*
18. [x] [LF.18](pieces/409-LF.18-a-dropped-drafts-versions-go-home.md) A dropped draft's versions go to the chapter they came from (S; LF.8e (b)): by where each came from, not by number; nothing guessed, nothing new stored. *Built 24 Dec (round 22): each copy keeps the moment its chapter was made, already stored, and goes by it; the old way also lost the versions of a chapter that matched no number or title, with the box ticked; those are now written in `_deleted`, and the window says first what goes where; a draft is dropped only when the project could be saved; a new draft's earlier versions hold the wrong words, found and left (question LF.18 (a)); tested in LF.21 (round 25, 24 Dec): 11,849 passed, 125 skipped, 2 failed, both in one test that shared a folder with the others, mended; 75 passed, none failed after it; the harness clean in both themes.*
19. [x] [LF.19](pieces/410-LF.19-read-aloud-says-when-a-voice-fails.md) Read aloud says when a voice fails (S; LF.15 (c)): the voice's message crosses to the window's thread and is shown. *Built 24 Dec (round 23): the message was sent by a timer that never rings in the voice's thread, and to the editor made last, not the one that reads; both are mended, in `src/ui/voice_says.py`; the box the app always had now comes, once, in plain words, and the button says when the voice is getting ready; voice input has the same fault, found and left (question LF.19 (a)); tested in LF.21 (round 25, 24 Dec): 11,849 passed, 125 skipped, 2 failed, both in one test that shared a folder with the others, mended; 75 passed, none failed after it; the harness clean in both themes.*
20. [x] [LF.20](pieces/411-LF.20-nocturne-can-be-read-on-every-screen.md) Nocturne can be read on every screen (M; LF.14 (b); colours only): the 225 things on 69 screens outside Write, by cause, with Nocturne's own colours; the screen check then fails for those screens too. *Built 24 Dec (round 24): 225 things on 69 screens when it began, none now, most by one change in `src/ui/seen.py`; the check now fails for any screen in either theme; what it cannot see was mended with it, among them the tick boxes of a list's rows (Bulk Cut), which had no edge that showed; Light is as it was, and may have the same fault there (question LF.20 (a)); tested in LF.21 (round 25, 24 Dec): 11,849 passed, 125 skipped, 2 failed, both in one test that shared a folder with the others, mended; 75 passed, none failed after it; the harness clean in both themes.*
21. [x] [LF.21](pieces/412-LF.21-the-third-test-round.md) The third test round, and the copy made again (M): the picker, the harness in both themes, the layout check, the safety check on copies; then `../WritingAid-new-plain-24dec-c`. *Run 24 Dec (round 25): 433 of the 466 test files, 11,849 passed, 125 skipped, 2 failed, 20 min 0 s; both were one test about models that looked at a folder other tests were writing in, now given a folder of its own; 75 passed, none failed after it. Left for a full run: 24 files; 9 more use nothing that changed. No code of the app was changed. The harness, every screen in both themes, is clean, with no count above the baseline; texts under 4.5 to 1: Light 26 (all "Reports", which cannot be used yet), Nocturne 0, as in round 20. The layout check passes; copies of both projects are safe, with a deleted chapter in them too. The copy is `../WritingAid-new-plain-24dec-c`.*

**Part 5. What was deleted comes back, and five mends** (planned 24 Dec; the
writer: "ensure we can recover from deleted … please empty _deleted after 14
days"). In this order. Each is `[~]` "not tested: due in the next test round"
until LF.30 has run; it ran on 24 Dec (round 35).

22. [x] [LF.22](pieces/413-LF.22-a-new-draft-keeps-each-versions-own-words.md) A new draft keeps each version's own words (S; LF.18 (a); rule 15): a draft made after the project was closed and opened no longer fills every earlier version with the chapter's present words. *Built 24 Dec (round 26): the fault was there, in a subproject too, and is mended by `read_in` in `src/models/draft_versions.py`; a blank version stays blank; one whose file cannot be read is empty, not given another's words; drafts made before stay as they are; an older fault, a chapter whose version in use has lost its file, was found and left (question LF.22 (a)); tested in LF.30 (round 35, 24 Dec): 11,919 passed, 125 skipped, 1 failed, a test that did not know of the new File menu entry, mended; 91 passed, 3 skipped, none failed after it; the harness clean in both themes.*
23. [x] [LF.23](pieces/414-LF.23-manage-drafts-asks-as-drop-draft-does.md) Manage Drafts asks as Drop Draft does (S; the writer: "let have a keep box for drafts"): the same window, the same box "Keep the versions of its chapters", the same deed. *Built 24 Dec (round 27): both ways in call `ask_and_drop` in `src/ui/drop_draft.py`; a page of Write that is not on the draft is left as it is; words typed in a draft's own window are kept too; the list to pick from is as it was, and cannot tell two like drafts apart (question LF.23 (a)); tested in LF.30 (round 35, 24 Dec): 11,919 passed, 125 skipped, 1 failed, a test that did not know of the new File menu entry, mended; 91 passed, 3 skipped, none failed after it; the harness clean in both themes.*
23b. [x] [LF.23b](pieces/422-LF.23b-a-chapter-whose-version-file-is-gone-says-so.md) A chapter whose version file is gone says so (S; LF.22 (a); rule 15; planned 24 Dec, the writer: "ill take the recommendation"): the chapter says which file is missing and whose words it shows, and nothing is saved under the missing number until the writer has typed or chosen a version. *Built 24 Dec (round 28): a box says it when the chapter opens (`src/ui/missing_version_ui.py`), and `src/models/missing_version.py` holds the save back; a file that is there and cannot be read, which kept the whole project from opening, is never written over: what is typed goes in a new version; Export uses the words shown without saying so (question LF.23b (a)); tested in LF.30 (round 35, 24 Dec): 11,919 passed, 125 skipped, 1 failed, a test that did not know of the new File menu entry, mended; 91 passed, 3 skipped, none failed after it; the harness clean in both themes.*
24. [x] [LF.24](pieces/415-LF.24-a-deleted-chapter-can-be-put-back.md) A deleted chapter can be put back (M; LF.17 (a); rule 15): its Planner and annotations are kept beside its words; one window in the File menu lists what was deleted and puts it back; Replace, Keep both or Cancel when it would take the place of something new. *Built 24 Dec (round 29): File ▸ Put Back Deleted… opens it (`src/ui/deleted_things.py`); a file `deleted.json` in the chapter's folder in `_deleted` holds what was only in the project file, whose format is unchanged (`src/models/deleted_store.py`); a saved draft's chapter comes back too; one deleted before this comes back with its words and versions, and the window says what was not kept; tested in LF.30 (round 35, 24 Dec): 11,919 passed, 125 skipped, 1 failed, a test that did not know of the new File menu entry, mended; 91 passed, 3 skipped, none failed after it; the harness clean in both themes.*
25. [x] [LF.25](pieces/416-LF.25-a-dropped-subproject-and-a-dropped-draft-can-be-put-back.md) A dropped subproject and a dropped draft can be put back (M; needs LF.24): a dropped draft is kept whole; both are rows in the same window, with the same question. *Built 24 Dec (round 30): all of it is written in one file, `deleted.json`, before it goes (`src/models/dropped_draft.py`, `src/models/dropped_subproject.py`; the words in `src/ui/dropped_things.py`); a subproject comes back with its drafts, plot, Studio cards and links; one dropped before this comes back without its drafts, and the window says so; Manage Drafts' list tells two like drafts apart (LF.23 (a)); what else is deleted for good is listed in the Outcome; tested in LF.30 (round 35, 24 Dec): 11,919 passed, 125 skipped, 1 failed, a test that did not know of the new File menu entry, mended; 91 passed, 3 skipped, none failed after it; the harness clean in both themes.*
26. [x] [LF.26](pieces/417-LF.26-what-was-deleted-is-erased-after-14-days.md) What was deleted is erased after 14 days (S; needs LF.24, LF.25; the writer: "please empty _deleted after 14 days"): counted from the moment of deleting; said in the question and shown as days left; never anything whose date cannot be read. *Built 24 Dec (round 31): about five seconds after a project is opened, away from the window's thread (`src/models/deleted_erased.py`, `src/ui/deleted_erasing.py`); only what has its own readable `deleted.json` goes, and whatever was deleted before LF.24 is kept, and says so in the window; every question says "kept for 14 days, then erased"; whether the old ones go too is the writer's (Part 5 (c)); tested in LF.30 (round 35, 24 Dec): 11,919 passed, 125 skipped, 1 failed, a test that did not know of the new File menu entry, mended; 91 passed, 3 skipped, none failed after it; the harness clean in both themes.*
27. [x] [LF.27](pieces/418-LF.27-voice-input-writes-what-you-say.md) Voice input writes what you say (S; LF.19 (a)): what the microphone hears, an error and the end of listening cross to the window's thread. *Built 24 Dec (round 32): "write …" goes in the open chapter at the cursor, all else is sent in Chat at once (`src/ui/voice_heard.py`); where that would lose or replace the writer's words they wait in Chat's box, not sent; cancelling lets go of the microphone; a test refuses a timer started in a thread; also "Erase its files permanently" on Python 3.10 and 3.11 (`src/models/whole_folder.py`); tested in LF.30 (round 35, 24 Dec): 11,919 passed, 125 skipped, 1 failed, a test that did not know of the new File menu entry, mended; 91 passed, 3 skipped, none failed after it; the harness clean in both themes.*
28. [x] [LF.28](pieces/419-LF.28-lights-tick-boxes-in-the-themes-colours.md) Light's tick boxes in the theme's colours (S; LF.20 (a); colours only): one rule for the tick box of every list, tree and table in Light; the check then fails for one that cannot be seen. *Built 24 Dec (round 33): an empty box's edge was the colour of a list's row and is now 4.8 to 1, in `styles.LIGHT_SEEN`; a coloured button that cannot be pressed is grey in Light (LF.24 (a); a dialog's OK had looked exactly as if it could be); Nocturne is unchanged; a form's own tick boxes are still the computer's (question LF.28 (a)), and in Nocturne a partly ticked row looks empty (LF.28 (b)); tested in LF.30 (round 35, 24 Dec): 11,919 passed, 125 skipped, 1 failed, a test that did not know of the new File menu entry, mended; 91 passed, 3 skipped, none failed after it; the harness clean in both themes.*
29. [x] [LF.29](pieces/420-LF.29-each-test-process-has-a-home-of-its-own.md) Each test process has a home of its own (S; tests only; the writer: "fix the teset processes"): no two test processes share a home folder, and a guard refuses it. *Built 24 Dec (round 34): each makes a folder of its own inside the home the command gave, before the app is imported (`tests/own_home.py`, called first in `tests/conftest.py`); the real home is never written, even when no scratch home is given; the guard (`tests/test_own_home.py`) fails when the sharing is put back; no other test needed mending; tests in one process still share its home; tested in LF.30 (round 35, 24 Dec): 11,919 passed, 125 skipped, 1 failed, a test that did not know of the new File menu entry, mended; 91 passed, 3 skipped, none failed after it; the harness clean in both themes.*
30. [x] [LF.30](pieces/421-LF.30-the-fourth-test-round.md) The fourth test round, and the copy made again (M): the picker, after everything is built (the writer, 24 Dec: "actually the testing should use the picker. lets implement the work and then test is what I meant"; it names every test file, since `tests/conftest.py` changed), the harness in both themes, the layout check, the safety check on copies; then `../WritingAid-new-plain-24dec-d`. *Run 24 Dec (round 35): 450 of the 471 test files, 11,919 passed, 125 skipped, 1 failed, 21 min 32 s; it runs the code from before phase E, which has no Put Back Deleted…, and now leaves that entry out; 91 passed, 3 skipped, none failed after it. Left for a full run: 20 files. No code of the app was changed. The harness, every screen in both themes, is clean, with no count above the baseline; texts under 4.5 to 1: Light 26 (all "Reports", which cannot be used yet), Nocturne 0, as in round 25. The layout check passes; copies of both projects are safe, a deleted chapter came back whole, and only what was deleted 14 days ago or more with a record of its own was erased. The copy is `../WritingAid-new-plain-24dec-d`.*

**Part 6. Speech with no engine** (planned 25 Dec; the writer: "if no model for
speech is present or configured, we should try to see if the computer has
speech to text. macbooks do"; then "ill take the recommendations. delete the
old things in _deleted. DO NOT touch the external usb stick when doing
this"). In this order. Each is `[~]` "not tested: due in the next test
round" until LF.35 has run; it ran on 25 Dec (round 40). No session reads or writes the drive in this
part.

31. [x] [LF.31](pieces/423-LF.31-with-no-speech-engine-the-computers-own-dictation.md) With no speech engine, the computer's own dictation (S–M; LF.27 (c)): Auto-detect tries Whisper, Moonshine, then the computer's own (macOS Dictation, started where the cursor is), and asks once before Google; one line in Settings ▸ Voice & Audio; no speech permission is ever asked for by the app. *Built 25 Dec (round 36): as planned, in `src/services/own_speech.py` and `src/ui/computer_dictation.py`; the words go where the cursor is, and nothing is sent to a model; a click on 🎤 no longer takes the keyboard; the computer's own, chosen in Settings and refused, asks about Google every time; no dictation was started, so what macOS does is for the writer to see (questions LF.31 (a) to (c)); tested in LF.35 (round 40, 25 Dec): 9,972 passed, 53 skipped, none failed; the harness clean in both themes.*
32. [x] [LF.32](pieces/424-LF.32-the-picker-never-cuts-the-files-it-always-runs.md) The picker never cuts the files it always runs (S; LF.30 (a); scripts and tests only): an `ALWAYS` file is kept by its name, whatever reason it was first chosen for. *Built 25 Dec (round 37): `nearest` in `scripts/tests_for.py`; the list is the same, in the same order, wherever no such file was cut before; for `tests/conftest.py` with `--most 450` it names all six, where it named five; nothing of the app changed; tested in LF.35 (round 40, 25 Dec): 9,972 passed, 53 skipped, none failed; the harness clean in both themes.*
33. [x] [LF.33](pieces/425-LF.33-a-switch-for-google-in-voice-and-audio.md) A switch for Google in Voice & Audio (S; LF.31 (a)): one tick box that shows the yes given to Google and takes it back; the list of what is installed names the computer's own dictation. *Built 25 Dec (round 38): as planned, `GoogleSwitch` in `src/ui/computer_dictation.py`; the question and the box read and write the yes in one way, so an old yes cannot outlive an untick; with Google chosen as the engine the box is grey and says why; in Light it has the theme's look, unlike the page's other tick box, which the computer draws (LF.28 (a)); tested in LF.35 (round 40, 25 Dec): 9,972 passed, 53 skipped, none failed; the harness clean in both themes.*
34. [x] [LF.34](pieces/426-LF.34-old-things-in-deleted-are-erased-too.md) Old things in `_deleted` are erased too (S; Part 5 (c); rule 15): what the app deleted before LF.24 goes 14 days after the stamp in its folder's name; everything else that keeps a thing stays; never tried on the drive. *Built 25 Dec (round 39): as planned, in `src/models/deleted_erased.py`; **the first opening of a project with this code erases, at once and unsaid, what the app deleted there 14 days or more ago**; only by a name just as the app gave it, and never what the project may still use (`Deleted.held`), which now keeps a new thing too; File ▸ Put Back Deleted… shows the days left for old ones; tried on the folders of the scratch copies, not with their project files, which name the drive (questions LF.34 (a) and (b)); tested in LF.35 (round 40, 25 Dec): 9,972 passed, 53 skipped, none failed; the harness clean in both themes.*
35. [x] [LF.35](pieces/427-LF.35-the-fifth-test-round.md) The fifth test round, and the copy made again (M): the picker, the harness in both themes, the layout check, the safety check on the scratch copies round 35 left (the drive is not touched); then `WritingAid-new-plain-25dec`. *Run 25 Dec (round 40): 379 of the 472 test files, 9,972 passed, 53 skipped, none failed, 19 min 14 s, at the first run, so nothing was mended. Left for a full run: 83 files, none of them one that always runs; 10 more use nothing that changed. The harness, every screen in both themes, is clean, with no count above round 35's; texts under 4.5 to 1: Light 26 (all "Reports", which cannot be used yet), Nocturne 0, as in round 35. The layout check passes; the copies of 24 December are safe, a deleted chapter came back whole, and only what was deleted 14 days ago or more was erased, old things included. The drive was not touched. **From this copy on, the first time a project is opened, everything in its `_deleted` folders that the app deleted 14 days or more ago is erased at once, old things included, with nothing said at that moment. For Teller County that is the subproject dropped on 20 October 2026. The copy `WritingAid-new-plain-24dec-d` does not do this to old things.** The copy is `../WritingAid-new-plain-25dec`.*

**Phase TK. Talk to it, and write by voice** (planned 25 Dec; the writer: "are
there ways to make the chats more conversational? I'd like to add a microphone
to the chat … is it possible to also allow users to write via dictation? is
there an auto-correct we can use? plan this. DO NOT code it. USE the device
speech to text where possible"; decision 39; [talking.md](talking.md)).
**A plan only: no TK piece is built until the writer says so.** A session
that finds these boxes unticked does not start one by itself. In this order;
each `[~]` "not tested: due in TK.13" until that round.

*Part 1. Does not wait for the trial*

- [ ] [TK.1](pieces/428-TK.1-the-computers-own-first.md) The computer's own first, and 🎤 says which is listening (S)
- [ ] [TK.2](pieces/429-TK.2-chats-microphone-made-plain.md) Chat's 🎤 made plain (S–M)
- [ ] [TK.3](pieces/430-TK.3-dictate-in-the-chapter.md) Dictate in the chapter (M)
- [ ] [TK.4](pieces/431-TK.4-dictated-words-tidied-not-changed.md) Dictated words tidied, not changed (S)
- [ ] [TK.5](pieces/432-TK.5-correct-plain-slips-as-i-type.md) Correct plain slips as I type (M)
- [ ] [TK.6](pieces/433-TK.6-names-heard-right.md) Names heard right (S–M)
- [ ] [TK.7](pieces/434-TK.7-a-reply-as-it-is-written.md) A reply as it is written (M–L)
- [ ] [TK.8](pieces/435-TK.8-chat-does-what-you-name.md) Chat does what you name, with no model (M)
- [ ] [TK.9](pieces/436-TK.9-chat-reads-its-reply-aloud.md) Chat reads its reply aloud, if you tick it (S–M)

*A break: the writer tries LF.31's five things (checklist, section 1) and answers TK (a) to (m).*

*Part 2. After the trial (briefs are written after the break, from the answers)*

- [ ] TK.10 Talk: speak, hear, speak again (M; waits for the trial): with Talk on, the microphone listens again when the reply ends; "Send when I stop speaking" is a tick, off
- [ ] TK.11 Answers that sound like talk (S–M; prompts, measured): a short answer first for a spoken question, and one question back when the request is unclear
- [ ] TK.12 A first-time walk for voice (S): one home, plain words, everything seen in both themes
- [ ] TK.13 The test round, and a copy to write with (M): the picker, the harness in both themes, the layout check, the safety check on copies

*Later, only if wanted*

- [ ] TK.14 The Mac's own recogniser heard by the app (M–L; only if wanted): a small helper app with the permission wording; needs the writer at the keyboard
- [ ] TK.15 Windows voice typing started for the writer (S; LF.31 (b)): needs a Windows machine

## Decisions

The decisions of the earlier plan stand
([README-to-23-dec.md](README-to-23-dec.md#decisions)). New in this pass:

33. **One home for each thing (23 Dec).** The writer: "lets also plan the
    removal of multiplicity." A feature is never removed; a second way in to
    the same thing is. Shortcut keys stay.
34. **Tested at the end (23 Dec).** The writer: "lets test the changes at the
    end." One test round, LF.10, for the whole pass.
35. **Part 3 (24 Dec).** The writer: "finish the rest … ill take any
    recommendations as I will be gone. we can revisit later." What the pass
    left undone is built as LF.11 to LF.15 and tested in a second round,
    LF.16, with the full suite. A piece of Part 3 is `[~]` "not tested: due
    in the next test round" until LF.16 has run.
36. **Part 4 (24 Dec).** The writer: "ill take all recommendations." The
    pieces recommended for "after this pass" are built as LF.17 to LF.20 and
    tested in a third round, LF.21, with the picker (no full suite: LF.16
    ran one).
37. **Part 5 (24 Dec).** The writer: "ensure we can recover from deleted …
    please empty _deleted after 14 days." What is deleted (a chapter, a
    subproject, a draft) is kept whole in the project's `_deleted` folders,
    can be put back from one window in the File menu, and is erased 14 days
    after it was deleted. Only what was deleted from LF.24 on (it has its
    own `deleted.json`) is ever erased; what was deleted before is kept
    until the writer says otherwise. That erasing is the one place where the app erases
    without asking at that moment: the question is asked, and says so, when
    the thing is deleted. Putting back never writes over: it asks Replace
    (the present one goes to `_deleted`), Keep both (the date it was last
    changed is added to the name) or Cancel. Built as LF.22 to LF.29 and
    tested in a fourth round, LF.30, with the picker, after everything
    is built (the writer: "actually the testing should use the picker.
    lets implement the work and then test is what I meant").
    The writer, 25 Dec: "the 14 day erasure covers deleted drafts, chapters,
    and sub projects. if an entire project is deleted. it is just gone." That
    is what LF.26 erases (its three kinds), and the app has no way to delete
    a whole project: its folder is removed outside the app, and its
    `_deleted` folders go with it. No code follows from this.
    The writer, 25 Dec, later: "delete the old things in _deleted. DO NOT
    touch the external usb stick when doing this." So what was deleted
    before LF.24 is erased after 14 days too (LF.34), counted from the
    stamp in its folder's name, and the sentence above that says it is
    kept no longer holds once LF.34 is built. No session reads or writes
    the drive to build or test it.
38. **Speech with no engine (25 Dec).** The writer: "if no model for speech
    is present or configured, we should try to see if the computer has
    speech to text. macbooks do." Auto-detect goes Whisper, Moonshine, the
    computer's own, and Google only after asking. On a Mac the computer's
    own is the system's Dictation, started for the writer where the cursor
    is; the app never asks for the speech permission itself, since macOS
    ends a program that asks without the wording for it. LF.31.
39. **Phase TK: talk to it, and write by voice (25 Dec).** The writer: "plan
    this. DO NOT code it. USE the device speech to text where possible."
    Chat's 🎤 talks to Chat and Write's Dictate writes; the computer's own
    comes first for hearing, speaking and correcting; nothing said is sent,
    and nothing is changed, by itself; auto-correct is off until the writer
    turns it on and never touches a word the project knows.
    [talking.md](talking.md) has the design. Not built until the writer
    says so.
