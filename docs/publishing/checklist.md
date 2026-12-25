# Checklist: Write made plain (pass 5)

Started afresh on 23 December 2026, on `look_and_feel_v5`. The plan and
tracker are in [README.md](README.md); the design, with where each thing
goes, is in [write_made_plain.md](write_made_plain.md); each piece's brief
is in [pieces/](pieces/), numbers 388 on.

**The earlier checklist is not here.** Rounds 100 to 317 are in
[checklist-to-23-dec.md](checklist-to-23-dec.md); nothing was deleted.
Things to try and questions not answered there are still open there. The
ones that bear on this pass are repeated below.

Tests: **round 40 (LF.35, 25 Dec) is the last clean test round,** limited to what had
changed since round 35: LF.31 to LF.34. 379 of the 472 test files: 9,972 passed, 53
skipped, none failed, 19 min 14 s. The screens are clean in both themes. **Left for a full
run: 83 files.** The last full run is round 20 (LF.16, 24 Dec): the full suite, 12,358
passed, 125 skipped, none failed, 22 min 9 s. The one before it is round 307 of the earlier
checklist (22 Dec: 11,919 passed).

**Keeping this file current.** Every session that does a piece updates
this file before it stops: a Round bullet under *Where things stand* (take
the next round number last, after reading the file again); what the writer
should try, in section 1; a commit line at the end of section 1; any
question, with a recommendation, at the end of section 3; the mark in
section 5. A session never ticks a box in sections 1 to 3: those are the
writer's. An answer the writer gives is recorded in italics under its item.

## Where things stand

Rounds in this pass are numbered from 1.

- **Round 0** (23 December): **the plan cleared and started afresh**, as
  you asked, by Fable 5.2. The earlier plan and checklist were set aside
  under dated names (nothing deleted); this file, the new README,
  `write_made_plain.md` and the briefs for LF.1 to LF.4 were written;
  CLAUDE.md now points sessions at this pass. No code changed. Tests: not
  run; only documents changed.
- **Round 1** (23 December): **LF.1, the pickers in Light draw their
  arrow.** Every picker in the Light theme shows the same chevron as
  Nocturne instead of a small grey square. Nocturne is unchanged. 145 tests
  passed (its own, the page's and the `ALWAYS` files); the harness for Write
  and Chat is clean in both themes. **Not tested: due in LF.10.**
- **Round 2** (23 December): **LF.2, the panel's tab names can be read.** In
  the Light theme the tabs you have not chosen (Preview, Planner, Feedback,
  Chat; This chapter, Whole book, Results; and the Planner's own five) are
  dark grey, 6.6 to 1, where they were pale, 2.2 to 1. "Results" stays
  paler while it is empty. The chosen tab and Nocturne are unchanged. 98
  tests passed (its own, two files beside it and the `ALWAYS` files); the
  harness for Write and the panel's four tabs is clean in both themes. **Not
  tested: due in LF.10.**
- **Round 3** (23 December): **LF.3, the panel fits at its narrowest.** At 300
  px nothing in the panel's four tabs is cut off at the right, and nothing
  scrolls sideways. In the Planner, rows that do not fit wrap, and an event's
  title has a line of its own. The "+", "Aa" and "−" buttons in the Planner's
  Notes were drawn 2 px wide; you can see them now. Feedback's notes wrap.
  Preview shows whole lines, in smaller words. The harness now reports a part
  of the panel that is cut off. 341 tests passed and 1 failed; that one
  compares the editor with an old list of its parts, and failed before this
  piece too. Another failed once and has passed 12 times since; the cause was
  not found. The harness is clean in both themes for every screen with the
  panel in it. **Not tested: due in LF.10.**
- **Round 4** (23 December): **LF.4, the Planner says what to do when it is
  empty.** It says "The events of this chapter, in order, to tick off as you
  write them", with one coloured button, "+ Add an event". Once you have
  written 30 words, a second line points at From Text, or says that it needs a
  model. Chat's modes are not mentioned. While the list is empty, the small
  "+ Add" is not drawn, since it is the same button. 456 tests passed, none
  failed (the Planner's, the panel's and the `ALWAYS` files); the harness for
  the Planner's screens is clean in both themes. **Not tested: due in LF.10.**
- **Round 5** (23 December): **LF.5, Feedback: one way in.** The tab has one
  coloured button, "Get feedback on this chapter" (it was "Find the next
  fixes"), and "More reports ▾" beside it with the Critique, its reports, the
  reader checks and the tests. A section with nothing in it is not drawn.
  Your own notes and readers' comments are one part at the foot, "From
  readers". "Results" is now "Reports". Buttons in the tab went from 16 to 11
  and sections from 9 to 6; the new menu holds 29 entries that the count does
  not see (question LF.5 (b)). 1,074 tests passed and 1 failed, the one known
  since LF.3; the harness for five screens is clean in both themes. **Not
  tested: due in LF.10.**
- **Round 6** (23 December): **LF.6, the line above the page: one home each.**
  After Improve the line reads Checks ▾ · Read aloud ▾ · Insert ▾ · Draft ▾ ·
  Feedback. Review ▾ and Tests ▾ are gone from it: the reports and tests are in
  Feedback, under "More reports ▾". "Check consistency" and "View annotations"
  are there once each. A chapter's "Save draft" is now "Save a version". On a
  small window the tools are drawn smaller so that all five fit. Menu entries
  on Write went from 52 to 25, some of them moved to Feedback. **Buttons went
  up, from 15 to 16,** so the harness reports a problem in both themes, and
  only that one (question LF.6 (a)). In the last run 1,186 tests passed and 1
  failed, the one known since LF.3. A second, about the size box's colour,
  failed in the run before it and is also older than this piece. **Not tested:
  due in LF.10.**
- **Round 7** (23 December): **LF.7, the Planner made plain.** Events opens on
  the list, with one coloured button under it, "+ Add an event". Beside it is
  one button that makes the list for you: "Outline from the text", or "Suggest
  an outline" when the chapter has under 30 words. Put in order, Edit as text,
  Compare with the chapter and Clear all events… are in "More ▾". An answer now
  opens "Ask about this plan" by itself, so you see it; Compare no longer jumps
  to Subplots. "Outline from the text" works with no model, from the parts of
  the text. An event added while the list was shown as text used to be lost;
  that is mended. Buttons in the Planner went from 8 to 5. 1,111 tests passed
  and 3 failed, all three older than this piece (they are named in the brief);
  the harness for the Planner's screens is clean in both themes. **Not tested:
  due in LF.10.**
- **Round 8** (23 December): **LF.8, Chat's head, and the words left over.**
  "0 / 200,000" is out of Chat's head. More ▾ says "Room used: …" instead, and
  the head says "Nearly full" only when it is. "Mode: General Assistant" is
  "Help with: Anything"; the other five are named the same way, and each old
  name is in its tooltip. An untitled chat says so. "Clear" is gone: "New chat"
  did the same. Tooltips and messages in some 40 files that pointed at old
  places (the Companion, the Tests tab, Analyze, "beat") now name the new ones,
  and a test refuses the old. 3,010 tests passed, 4 were
  skipped and 2 failed: one expected the old word and is put right, the other
  is the one known since LF.3. The harness reports one thing in each theme, Write's 16
  buttons, which you agreed to. **Not tested: due in LF.10.**
- **Round 9** (24 December): **LF.8b, everything on Write can be seen.** On the
  line, in the list and in the panel's four tabs, 100 things in Light and 17 in
  Nocturne were too pale or too small. Now there are none. Words are at 4.5 to 1
  or better; arrows, ticks and the edges of fields at 3 to 1. Only colours the app
  already had were used. In Light the violet is the darker one, a ticked event
  shows its tick, and fields in the panel have an edge you can see. Preview's
  words are never under 10 px; in a narrow panel you move sideways to the end of a
  line. The screen check now fails if anything on Write gets too pale again. 3,755
  tests passed and 2 failed: one is known since LF.3, the other is a crash in the
  tests' own process that was there on 19 December (see the Outcome). The harness
  reports one thing in each theme, Write's 16 buttons, which you agreed to.
  **Not tested: due in LF.10.**
- **Round 10** (24 December): **LF.8c, three older faults mended.** "New blank
  version" is blank. The words that were there, typed ones included, are first put in
  the version before it, on disk, and read back; if that cannot be done, nothing
  changes and you are told. "Export audio file…" is now "Export text for a speech
  program…", since it makes a text file; its window says so, and that Export Audio
  Book in the File menu makes sound. Who a feedback card came from is no longer sent
  to a model. 4,896 tests passed and 1 failed, the one known since LF.3. The harness reports
  one thing in each theme, Write's 16 buttons, which you agreed to.
  **Not tested: due in LF.10.** One fault of the same kind was found and left: see
  LF.8c (c) in section 3.
- **Round 11** (24 December): **LF.9, a first-time walk.** A test that stands for a
  writer on the first day. Ten first things (bold, mend a sentence, spelling, hear it,
  a scene break, save a version, get feedback, one report, plan the chapter, ask a
  question) are each in one place under the planned name, in a Novel and in a Podcast.
  It also fails when two entries on Write are the same thing. It found two, both a
  link inside a sentence, and left them for you: LF.9 (a) and (b) in section 3.
  Nothing on screen changed. 104 tests passed, none failed (its own 34, the `ALWAYS`
  files and two beside them); the layout check passes; the harness was not run.
  **Not tested: due in LF.10.**
- **Round 12** (24 December): **LF.8d, Chat's drafting keeps the words.** Both faults
  were there. A new draft or a redo asked of Chat in a saved draft of the manuscript no
  longer writes over the main chapter's file. "Write the whole chapter" and "Replace
  chapter" first keep the page as it is, with what you typed since the last save, as a
  version on disk; if that fails, nothing starts and you are told. What you type while
  the model is planning is kept too. 3,116 tests passed and 1 failed, the one known since
  LF.3. The harness was not run, since nothing drawn changed. **Not tested: due in
  LF.10.** **A worse fault was found and left:** deleting a chapter inside a saved draft
  of the manuscript deletes the main chapter's folder. See LF.8d (a) in section 3.
- **Round 13** (24 December): **LF.8e, a saved draft never touches the main chapters'
  folders.** The fault was there: with a saved draft open, the second time you moved,
  inserted or deleted a chapter, main folders were moved or deleted. Now nothing done to
  a draft's chapters changes a file of the main manuscript or of a subproject. The
  question asked before deleting one says what goes and what is not touched, and Bulk
  Cut's window does too. A draft that had the main folders' paths lets go of them when
  you open it. The main manuscript's own moves and deletes are as before. 3,040 tests
  passed and 1 failed, the one known since LF.3. The harness was not run, since no
  screen it draws changed. **Not tested: due in LF.10.** **One rare fault in the main
  manuscript's own moves was found and left:** see LF.8e (c) in section 3.
- **Round 14** (24 December): **LF.10, the test round.** Everything in this pass is
  tested, and so are S.26 to S.27b. 11,794 tests passed and 1 failed; that one held the
  editor's old list of parts, and was brought up to date. After the mends 7,751 passed and
  none failed. No test about saving or your words failed in any run. The screen check
  found one real fault, now mended: in the panel, the heading "Where you left off" was
  squeezed until its words could not be read. It is now clean in both themes. The new menus
  in Feedback, the Companion and the Planner are counted, and Write's figures are recorded
  as 16 buttons and 25 menu entries. Copies of your two projects are safe. **The copy to
  write with is `WritingAid-new-plain-24dec`,** beside this folder; 281 of its own tests
  passed. Left for a full run: 12 files. **Not found:** why one test crashed three times on
  24 December; see LF.10 (a) in section 3. **Still in the copy:** LF.8e (c), so do not
  unplug the drive while you move chapters.
- **Round 15** (24 December): **LF.11, a folder the disk will not move is kept.** Both
  faults were there: when the disk refused to move a chapter's folder, the app deleted it
  with its versions, and a new chapter moved before its first save took its neighbour's
  folder. Now a move of chapters moves every folder or none. If the disk refuses, the list
  goes back to the order it had, nothing is deleted, and a message says why. Three more
  faults in the same move are mended: with the drive gone, chapters were given each other's
  folder names; a folder no chapter uses was deleted if it stood in the way; and opening a
  project could give a chapter another's folder. Dragging a chapter several places is now
  one move. 6,398 tests passed and none failed (223 files). The harness was not run, since
  no screen it draws changed. Nothing was tried with a real drive pulled out. **Not tested:
  due in the next test round (LF.16).** Three rarer things were found and left: see LF.11
  (a) in section 3. The copy `WritingAid-new-plain-24dec` does not have this mend.
- **Round 16** (24 December): **LF.12, the panel stays open when a chapter is chosen.** Your
  bug: open the app, click Write, click a chapter, and Chat closed. Now it stays. The panel
  is open until you close it, and closed until you open it, on the tab you left it at:
  choosing a chapter, Next, Previous, another subproject, another project and coming back to
  Write do not change it. Planner and Feedback used to close from one chapter to the next,
  and Chat could come back by itself after you had closed it; both are mended. In the last
  runs 2,048 tests passed and 3 failed, all three because they took the panel to be shut;
  they are put right and pass, and 725 more passed. One older test expected the panel to
  shut, and now expects it to stay. The harness for six screens is clean in both themes.
  Nothing was tried in the running app. **Not tested: due in the next test round (LF.16).**
  The copy `WritingAid-new-plain-24dec` does not have this mend.
- **Round 17** (24 December): **LF.13, three small things.** (1) "Export text for a speech
  program…" never asked where to save: it wrote `chapter_tts.txt` over the last one each time.
  Now the system's save window opens with the chapter's title as the name, in the last folder
  you saved one to (Documents the first time), and asks before writing over a file. (2) Feedback fits the panel at its narrowest with everything open. The
  card under Next fixes was too wide: by 8 px in Light and 31 in Nocturne, and by 400 or 500
  when a suggestion was long. "Not a problem" reads "It's fine" where there is no room for it.
  Also mended: the names This chapter, Whole book and Reports cut at both ends in Nocturne, and
  the Source box on a card you type. (3) The width you drag the panel to is there the next time
  the app starts. 3,204 tests passed and none failed (105 files). The harness for five screens
  is clean in both themes. Nothing was tried in the running app. **Not tested: due in the next
  test round (LF.16).** The copy `WritingAid-new-plain-24dec` does not have this.
- **Round 18** (24 December): **LF.14, Light can be read on every screen.** Colours only. 646
  texts on 327 screens were too pale to read easily, and now 26 are: the word "Reports" in
  Feedback, a tab that cannot be used yet. The small grey lines under headings, links, the
  words that say how something stands, and the stages in Critique are darker, each the next
  step of the same colour. The boxes you type in have a mid-grey edge on every screen, as the
  panel's have had since LF.8b; this is the change you will notice most. Nocturne is as it was,
  but for "Choose Color" in the map's windows. The screens' check now fails if any screen in
  Light has words, marks or edges that are hard to see. In the last large run 4,495 tests passed and
  2 failed: one was a mistake of this piece on a printed page, put right, and in the other the
  test process crashed; it passed each time it was run again, and why is not known (LF.15). The harness for every screen is clean in both themes. Nothing was tried in the
  running app. **Not tested: due in the next test round (LF.16).** The copy
  `WritingAid-new-plain-24dec` does not have this.
- **Round 19** (24 December): **LF.15, the tests keep one application, and the app closes without
  a crash.** The crash report of 23 December was your own app. It ended with a segmentation fault, as
  far as can be read when you closed it: six times, from the session you began at 11:59 on the 23rd to the one you began at 23:52.
  Closing let go of the editor built ahead for the next chapter, and then told it that reading aloud
  had stopped. Mended, with a test that closes a window as you do and crashed before. Your words were not at
  risk: the save comes first. The two crashes in the tests had one cause, and it was found: they shared
  an application, and one was deleted under a later test. They keep one now, as the app does, and a test refuses
  another. The files that crashed ran ten times in a row without a fault. In the last runs 7,949 tests passed and none failed (the 299 files this piece touched or that every piece runs), and 3,372 passed and none failed (113 files about the main window). One older
  test held a grey that LF.14 changed, and is put right. The harness was not run, since nothing
  drawn changed. Nothing was tried in the running app. **Not tested: due in the next test round
  (LF.16).** The copy `WritingAid-new-plain-24dec` still crashes as it closes: see LF.15 (a).
- **Round 20** (24 December): **LF.16, the second test round, with the full suite.** Everything
  built since round 14 is tested: LF.11 to LF.15. All the tests ran: 12,358 passed, 125 were
  skipped and none failed, in 22 min 9 s, the first time. No test process ended, which is what
  LF.15 was for. So nothing had to be mended, and no code changed in this round. The screen check drew every
  screen in both themes and found no problem, and no screen has more on it than before. Pale texts: 26 in
  Light, all of them "Reports", the tab in Feedback that cannot be used yet, and none in Nocturne; in round 14
  they were 625 and 1. Nothing has gone out of reach, and copies of your two projects open, save and
  reopen with nothing lost. **The copy to write with is `WritingAid-new-plain-24dec-b`,** beside this
  folder. It has the mends the last copy lacks: Chat stays open, a folder the disk will not move
  is kept, and the app closes without a crash. The last copy is still there, as it was.
  **Not done:** nothing was tried in the running app, or with a real drive pulled out.
- **Round 21** (24 December): **LF.17, a deleted chapter is kept, and three rarer faults.** A
  chapter you delete, one or several with Bulk Cut, leaves the manuscript, and its folder with
  its versions and saved copies is moved to a `_deleted` folder in the project's folder; before,
  it was erased. The question says so. If the disk refuses, nothing is deleted and you are told.
  A new chapter never writes in a folder that has files in it. If chapters are moved, added or
  deleted and the project then cannot be saved, the change is undone and you are told; before,
  closing then showed chapters under each other's titles. In the Video Studio, a recording edited
  over itself stays until the new one is whole. One more was found and mended: a chapter could
  open empty, and be saved so, after an open whose save had failed. 6,343 tests passed and 2
  failed, both because a sample project was built by writing over old folders; with that put right,
  745 passed and none failed. The two windows whose look could change are clean in both themes.
  Nothing was tried in the running app or with a real drive. **Not tested: due in the next test round
  (LF.21).** The copy `WritingAid-new-plain-24dec-b` does not have this.
- **Round 22** (24 December): **LF.18, a dropped draft's versions go to the chapter they came from.** When
  you drop a draft of the manuscript and keep its versions, each goes to the chapter it was copied from,
  even if either was moved or renamed since; before, it went by the number. **The old way also lost words:** a
  draft's chapter whose number and title matched none in the manuscript was dropped with its versions,
  though the box was ticked. If you have dropped a draft that had more chapters than the manuscript, look in
  a checkpoint made before it. Now the versions with no chapter to go to are kept as files in the project's
  `_deleted` folder. The window says first which go where. If the disk refuses, or the project cannot
  be saved, the draft is not dropped and you are told. Nothing new is stored. 7,753 passed, 53 skipped, 2 failed, in 15 min 14 s; both were the harness's list of windows, where a sample made for this piece had no agreed count. With it taken out, 271 passed and none failed. The window is
  clean in both themes. Nothing was tried in the running app. **Not tested: due in the next test round
  (LF.21).** The copy `WritingAid-new-plain-24dec-b` does not have this: until LF.21's copy, do not drop a draft in it.
- **Round 23** (24 December): **LF.19, Read aloud says when a voice fails.** Before, the reading just stopped. What went
  wrong was sent in a way that never arrives from the voice's own thread, and to the editor built ahead for
  the next chapter, not the one reading. Now a box says that the voice failed, which voice, what went wrong, and to choose
  another in Settings ▸ Voice & Audio. It comes once, however many paragraphs there are. While a voice is made ready the
  button says "⏸ Getting ready…", then "⏸ Pause". Voice input (dictation) has the same fault, and was left: see
  LF.19 (a). 3,096 passed, none skipped, 2 failed, in 5 min 43 s (both one test's stand-in for the voice; with it put right, that file and three beside it: 90 passed, none failed) (121 test files). Voices were faked: no sound was made. The harness was
  not run, since none of its screens shows the box or those words. Nothing was tried in the running app. **Not tested: due in the
  next test round (LF.21).** The copy `WritingAid-new-plain-24dec-b` does not have this.
- **Round 24** (24 December): **LF.20, Nocturne can be read on every screen.** Colours only. 225 words and marks on 69
  screens were too faint, and none is now. Most were in Critique: "Structure", "Copyedit" and "Proof" in the
  row of stages, and the line beside them. The words on buttons that cannot be pressed yet, the chosen version in
  Earlier versions, and the emotion strip are brighter or sit on a deeper violet. Reading the code for the same faults found more
  that the check cannot see, among them the tick boxes in Bulk Cut Chapters and every other list you tick:
  an empty one had no edge you could see. It has one now in Nocturne. Light is as LF.14 left it, and may have the same
  fault there: see LF.20 (a). The screens' check now fails if any screen in either theme is hard to read. 3,865
  passed, 1 skipped, none failed, in 5 min 7 s (137 test files); after one last change, 1,817 passed and 49 skipped (70 files), then 684
  passed, none failed. The harness for every screen is clean in
  both themes. Nothing was tried in the running app. **Not tested: due in the next test round (LF.21).** The copy
  `WritingAid-new-plain-24dec-b` does not have this.
- **Round 25** (24 December): **LF.21, the third test round, and the copy made again.** LF.17 to LF.20
  are tested, with the tests for what had changed, not all of them: 11,849 passed, 125 were skipped and 2
  failed, in 20 min 0 s. The two were one test, run for a podcast and for journalism. It checks that loading a model
  writes nothing in the app's own folder, and another test was writing there at that moment. The app was
  right. The test now has a folder of its own; 75 passed and none failed after it. No code of the app was changed. Left for a
  full run: 24 of the 466 test files; 9 more use nothing that changed and were not run. The screen check drew every screen in both themes and found no problem, and no screen has
  more on it than before. Pale texts are as in round 20: 26 in Light, all of them "Reports", the tab in
  Feedback that cannot be used yet, and none in Nocturne. Nothing has gone out of reach. Copies of your two
  projects open, save and reopen with nothing lost, and so do copies with a chapter deleted, whose
  folder is in `_deleted`. **The copy to write with is `WritingAid-new-plain-24dec-c`,** beside this folder:
  it has LF.17 to LF.20, which the last one lacks. The two older copies are still there, as they were.
  **Not done:** nothing was tried in the running app, with a real voice, or with a real drive pulled out.
- **Round 26** (24 December): **LF.22, a new draft keeps each version's own words.** Made after the project had been
  closed and opened, a new draft held the chapter's present words in every one of its earlier versions. Now each is read from
  its own file. The same for a subproject, and for a draft made from a draft. A blank version stays blank. One whose file is gone or
  cannot be read is empty in the draft, and is not given another's words. Your manuscript's versions were right, and are not
  touched. **Drafts you made before this keep the repeated words;** the right ones are in the manuscript's own Earlier
  versions. An older fault was found and left: see LF.22 (a). All 12 new tests failed before the mend; 158 passed, none skipped,
  none failed, in 8 s (9 test files). The harness was not run, since nothing drawn changed. Nothing was tried in the running app.
  **Not tested: due in the next test round (LF.30).** The copy `WritingAid-new-plain-24dec-c` does not have this.
- **Round 27** (24 December): **LF.23, Manage Drafts asks as Drop Draft does.** File ▸ Drafts ▸ Manage Drafts… used to
  ask one line and then delete the draft with every version in it. Now, once you have picked a draft, the window Drop Draft has opens:
  the box "Keep the versions of its chapters", ticked, and where each chapter's versions go. If the disk refuses or the project
  cannot be saved, the draft stays and you are told why. A draft open on Write takes what you typed first; if another draft or the
  manuscript is open there, that page is left as it is. Mended with it, for both ways in: words typed in a draft's own window
  and not saved are now kept too, and that window goes to the manuscript when its draft has gone. The list you pick
  from is as it was: see LF.23 (a). The 14 cases written first all failed before the change; 145 passed, none skipped, none
  failed, in 8 s (8 test files). The harness was not run, since no window's words or look changed. Nothing was tried in the running app.
  **Not tested: due in the next test round (LF.30).** The copy `WritingAid-new-plain-24dec-c` does not have this.
- **Round 28** (24 December): **LF.23b, a chapter whose version file is gone says so.** If the file of the version a
  chapter is using is missing from the project's folder, a box says so when the chapter opens: which file, where it should be,
  whose words the page shows, and what to do. Until you type or choose a version, no save writes anything for that version. Put
  the file back and open the chapter again, and it has its own words. If you type, the page is saved under that version's
  number, as always. A file that is there but cannot be read used to keep the whole project from opening; now the project opens,
  the box says so, that file is never written over, and what you type goes in a new version. Earlier versions no longer goes back to a
  version that has no file: it emptied the page. 30 of the 34 cases written first failed before the change; 334 passed, none skipped, none
  failed, in 29 s (12 test files). The harness was not run, since no screen changed; the box was drawn and read at four sizes in
  both themes. Nothing was tried in the running app. **Not tested: due in the next test round (LF.30).** The copy
  `WritingAid-new-plain-24dec-c` does not have this.
- **Round 29** (24 December): **LF.24, a deleted chapter can be put back.** File ▸ Put Back Deleted… (under Project
  Checkpoints) lists the chapters deleted from the project, the newest first: the title, which manuscript or draft it was in, its
  words and when it was deleted. Choose one and press Put Back: it returns to its place with its versions, its saved copies, its
  Planner and its annotations. If the manuscript now has a chapter with that title, you are asked: Replace (the present one is
  deleted and kept, so it can come back too), Keep Both (the one put back gets the date it was last changed, "The Pier (20 Dec
  2026)") or Cancel. If the disk refuses or the project cannot be saved, everything is as it was and the chapter is still listed. A saved draft's
  chapter comes back too. A chapter deleted before today comes back with its words, versions and copies, called "Chapter 3" or the like; its title,
  Planner and annotations were not kept then, and the window says so. In a project never saved nothing can be kept, and the
  question says that. Nothing is erased, and nothing is added to the project file. The 43 cases written first all failed before the change; 426
  passed, none skipped, none failed, in 63 s (16 test files). The harness is clean for the new window, Write and Bulk Cut in both
  themes. Nothing was tried in the running app. **Not tested: due in the next test round (LF.30).** The copy
  `WritingAid-new-plain-24dec-c` does not have this.
- **Round 30** (24 December): **LF.25, a dropped subproject and a dropped draft can be put back.** Both are rows in File ▸ Put Back
  Deleted…, beside the chapters. A subproject comes back with its chapters, its drafts, its plot, its Studio cards and its links; a draft comes back
  whole, whether or not you kept its versions. If the project has one of that name now, you are asked: Replace, Keep Both or Cancel, as for a
  chapter. If it cannot be done, everything is as it was and it is still listed. A subproject dropped before today comes back without its
  drafts, and a draft dropped before today does not come back (only its versions were kept); the window says so. Manage Drafts' list now says whose a
  draft is, and when it was made where two are alike. Three older faults were mended: a Replace of a chapter whose save failed was taken as
  done; a drop of a subproject that could not be saved lost track of some Studio cards; and the window that asks before a subproject is dropped
  had its words in one line, too wide for a small screen with the new sentence in it. Of 57 new cases run on the old code, 55 failed; 765 passed, none skipped, none failed, in 151 s. The harness is
  clean for the window in both themes. Nothing was tried in the running app. **Not tested: due in the next test round (LF.30).** The
  copy `WritingAid-new-plain-24dec-c` does not have this.
- **Round 31** (24 December): **LF.26, what was deleted is erased after 14 days.** A chapter, draft or subproject you delete is kept for 14
  days, and erased the next time the project is opened after that, about five seconds after the opening. Every question that asks before
  deleting now says "kept for 14 days, then erased", and each row in File ▸ Put Back Deleted… says how long is left ("erased in 9 days"). Nothing
  pops up when it happens. **Only what was deleted with the new code is ever erased.** What was deleted before, and anything whose date or record cannot
  be read, is kept: its row says "kept until you remove it", and names its folder. The days are counted from the moment you deleted it, never from the
  disk's dates. Nothing outside the open project's two `_deleted` folders is touched, and a link is never followed. A checkpoint keeps its own copy, and what
  you bring back from one is not erased in that sitting. Of 78 new cases, 77 failed on the old code; 1,023 passed, none skipped, 1 failed, in 4 min 45 s (40 test files); the one was
  a mistake in a new test, corrected, and its file then passed (78). The harness is clean for the window and Bulk Cut in both themes. Nothing was tried
  in the running app, and nothing was run on your projects. **Not tested: due in the next test round (LF.30).** The copy `WritingAid-new-plain-24dec-c` does not have this.
- **Round 32** (24 December): **LF.27, voice input writes what you say.** What the microphone heard, an error, and the end of listening never
  reached the window; now they do. Words beginning "write" go in the open chapter at the cursor. All others are sent in Chat at once, to the
  model you chose for Chat. Where that would have lost or replaced your own words, it stops: selected words stay, and in six other cases (another
  chapter opened meanwhile, something half typed in Chat, and so on; the list is in brief 418) your words wait in Chat's box, not sent, and the line at
  the foot of the window says why. An error is said there once, with what to do. Clicking the microphone again now lets go of it
  within a fraction of a second; it could have gone on for over a minute. Three questions are in section 3, LF.27 (a) to (c); please read (c) before you
  try it: with no speech engine on the computer, what you say goes to Google. Not about voice: "Erase its files permanently", when you drop a subproject,
  now also works on Python 3.10 and 3.11. Of 32 new cases, 26 failed on the old code; 452 passed, none skipped, none failed, in 1 min 16 s (16 test
  files). No microphone or speech model was used, and nothing was tried in the running app. The harness was not run: nothing drawn changed. **Not tested: due in the
  next test round (LF.30).** The copy `WritingAid-new-plain-24dec-c` does not have this.
- **Round 33** (24 December): **LF.28, Light's tick boxes in the theme's colours.** In Light, every list you tick now shows its boxes: a grey edge when empty,
  violet with a white tick when ticked. In a list the empty box's edge had been the colour of its row; it is now 4.8 to 1. A coloured button that
  cannot be pressed is grey in Light, where it was only a little paler (LF.24 (a)); a dialog's OK had looked exactly as if it could be pressed.
  "↺ Reset to the main page's picks", in the training library, can be read while it is off. No word moved, a button you can press looks as it
  did, and Nocturne is unchanged: 112 of 120 pictures are the same byte for byte, and the other 8 show the time. The screens' check now fails for a list's box
  that cannot be seen in Light. Of 31 new cases, 20 failed on the old code; 274 passed, none skipped, none failed, in 15 s (11 test files). The harness is
  clean for 30 screens in both themes. Two questions are in section 3, LF.28 (a) and (b). Nothing was tried in the running app. **Not tested:
  due in the next test round (LF.30).** The copy `WritingAid-new-plain-24dec-c` does not have this.
- **Round 34** (24 December): **LF.29, each test process has a home of its own.** The four processes that run the tests shared one scratch home folder,
  and in round 25 one test failed twice because another was writing there. Each now makes its own, before anything of the app is loaded, and a new
  test fails if two ever share one (tried: with the sharing put back, 4 of its 5 cases fail). Your real home folder is never written, even if the tests are started without a scratch
  one. Tests that run one after another in the same process still share its folder. All 70 test files that use the home folder were looked at; none needed
  mending. 857 passed, none skipped, none failed, in 3 min 57 s (41 files, nearly all of them among those 70), and 66 passed in the files every piece runs with the two guards. The app
  was not changed, so there is nothing for you to try. The harness was not run: nothing drawn changed. **Not tested: due in the next test round (LF.30).**
- **Round 35** (24 December): **LF.30, the fourth test round, and the copy made again.** LF.22 to LF.29, with
  LF.23b, are tested: 11,919 passed, 125 were skipped and 1 failed, in 21 min 32 s. The one opens the app's code from before phase E and
  looks for each thing in its menus; File ▸ Put Back Deleted… is new, so it was not there. The app was right. The
  test now leaves that entry out; 91 passed, 3 were skipped and none failed after it. No code of the app was changed. Nearly every test file was
  run, since LF.29 changed a file they all use; 20 of the 471 are left for a full run. The screen check drew every screen in both
  themes and found no problem, and no screen has more on it than before. Pale texts are as in round 25: 26 in Light, all
  of them "Reports", the tab in Feedback that cannot be used yet, and none in Nocturne. Nothing has gone out of reach. Copies of your two projects open, save
  and reopen with nothing lost. In a copy of each, a chapter was deleted and put back: every file was as before, and the project file differed only in its times. The
  erasing was tried there too: a chapter deleted 15 days ago went, one deleted today stayed, and so did the subproject of 20 October.
  Your drive was only read. **From this copy on, the app erases what was deleted 14 days or more ago, when its
  project is opened,** and says nothing at that moment. That is only what you delete from now on (with LF.24 or later: it has a
  `deleted.json` of its own). What is in your projects' `_deleted` folders from before, such as the subproject dropped from Teller County on
  20 October, is kept, and the app never erases it, until you answer Part 5 (c) (until LF.34).
  **The copy to write with is `WritingAid-new-plain-24dec-d`,** beside this folder: it has LF.22 to LF.29, which the last one lacks. The older copies are
  still there, as they were. **Not done:** nothing was tried in the running app, with a real voice or microphone, or on a real drive.
- **Round 36** (25 December): **LF.31, with no speech engine, the computer's own dictation.** With "Auto-detect best available" and no speech engine installed, 🎤 now asks
  macOS to start its own Dictation, and your voice no longer goes to Google unasked. What you say goes where the cursor is, in the chapter or in Chat's box; the app hears nothing and
  sends nothing. If macOS refuses, or a computer has no dictation, the app asks before it uses Google, and remembers a yes. If you chose Google in Settings, nothing is
  asked. Settings ▸ Voice & Audio has one more line in "Engine:". Three questions are in section 3, LF.31 (a) to (c). Tests: 677 passed, none skipped, none failed, in 50 s (28 files); one older
  test file was changed by a line, since Auto-detect now asks. The harness was not run: it does not draw that page. **Not done:** no dictation was started and nothing was tried in the running
  app, so whether macOS's words arrive in the app is for you to see. **Not tested: due in the next test round.** The copy `WritingAid-new-plain-24dec-d` does not have this.
- **Round 37** (25 December): **LF.32, the picker never cuts the files it always runs.** The tool that picks tests for a round promises that six files, about opening,
  saving, older projects and the window, always run. In round 35 it left one of them out. It now keeps them by name. For the change that
  caused it in round 35 it names all six, where it named five before; it names 450 of the 472 test files and leaves 22. Wherever it had cut none of the six, its list is the same
  as before. Tests: 67 passed, none skipped, none failed, in 2 s (7 files); the new test failed before the mend. The app was not changed, so there is nothing for you to try.
  The harness was not run: nothing drawn changed. **Not tested: due in the next test round (LF.35).**
- **Round 38** (25 December): **LF.33, a switch for Google in Voice & Audio.** Settings ▸ Voice & Audio has a tick box under "Engine:": "Auto-detect may use Google when nothing else here can listen. What
  you say is then sent to Google's online service." It is ticked if you have said "Use Google". Untick it and save, and you are asked again the next time; tick it and save, and you are not asked. With Google
  chosen as the engine it is grey and says why. The list of what is installed now names the computer's own dictation. Tests: 1,008 passed, none skipped, none failed, in 1 min 16 s (35 files); 14 of the 15 new ones
  fail on the code from before. The page was drawn in both themes at the smallest and the largest size, and no word is cut off. In Light the box does not look like the page's other tick box, which the computer
  draws (LF.28 (a)). **Not done:** nothing was tried in the running app. **Not tested: due in the next test round (LF.35).** The copy `WritingAid-new-plain-24dec-d` does not have this.
- **Round 39** (25 December): **LF.34, old things in `_deleted` are erased too.** **The first time a project is opened with this code, everything in its `_deleted` folders that the app deleted 14 days or more ago is erased at once, with nothing said at that moment. For your Teller County that is the subproject dropped on 20 October 2026. It cannot be taken back.** To keep it, see section 1, LF.34, before you
  open that project with this code. In the copy of 24 December it holds one chapter with no words, no versions and no drafts. Until now only what was deleted since LF.24 was erased; now a chapter, a dropped draft's versions or a
  subproject from before goes too, 14 days after the date in its folder's name. File ▸ Put Back Deleted… shows the days left for them, and an old one can be put back until then. Kept, as before: what cannot be read, what a link leads to, and
  any folder the app did not name itself. Also kept now, old or new: one that the project may still use. Tests: 536 passed, none skipped, none failed, in 17 s (14 files); 49 of the 93 new cases fail on the code from before, and 12 older cases that said "never
  erased" now say the opposite, on your word. The window was drawn in both themes with no problem. **Your drive was not touched, and nothing of yours was erased.** The erasing was tried on a copy of a copy of Teller County's folders: that subproject went, and the other 71 files are the same.
  **Not done:** it was not tried with your real project files, which name places on the drive, nor in the running app. **Not tested: due in the next test round (LF.35).** The copy `WritingAid-new-plain-24dec-d` does not have this.
- **Round 40** (25 December): **LF.35, the fifth test round, and the copy made again.** **From this copy on, the first time a project is opened, everything in its `_deleted` folders that the app deleted 14 days or more ago is erased at once, old things included, with nothing said at that moment. For Teller County that is the subproject dropped on 20 October 2026. The copy `WritingAid-new-plain-24dec-d` does not do this to old things.** To keep that subproject,
  see section 1, LF.34, before you open Teller County with the new copy. LF.31 to LF.34 are tested: 9,972 passed, 53 were skipped and none failed, in 19 min 14 s, so
  nothing was mended and no code was changed. 379 of the 472 test files ran; 83 are left for a full run, and the six that always run are not among them. The screen check drew every
  screen in both themes and found no problem, and no screen has more on it than before; it does not draw Settings ▸ Voice & Audio. Pale texts are as in round 35: 26 in Light, all of them "Reports", the
  tab in Feedback that cannot be used yet, and none in Nocturne. Nothing has gone out of reach. **Your drive was not touched, not even read,** so the two projects checked are as they were on 24 December, in the copies
  round 35 left. Those open, save and reopen with nothing lost. In a copy of each, a chapter was deleted and put back: every file was as before, and the project file differed only in its times. The erasing was tried with
  the real project files' copies: the subproject of 20 October went, and so did chapters deleted 15 days ago, with and without a record; those deleted today stayed, every other file was the same, and a second
  run erased nothing. **The copy to write with is `WritingAid-new-plain-25dec`,** beside this folder. The older copies are still there, as they were. **Not done:** nothing was tried in the running app, and no
  dictation was started and no microphone opened, so LF.31 is still for you to see.
- **Plan, after round 4** (23 December): **LF.8b planned**, by Fable 5.2,
  from your answer to LF.1 (a), LF.2 (a) and LF.3 (a): "stick to the color
  scheme but make sure everything is visible." A new piece after LF.8 and a
  new rule 11 in `write_made_plain.md`: words at 4.5 to 1, marks at 3 to 1,
  only the scheme's own colours, Preview's words never under the smallest
  size. No code changed. Tests: not run; only documents changed.
- **Plan, after round 6** (23 December): **LF.8c planned**, by Fable 5.2,
  from your words on the two older faults LF.6 found: "the older faults
  should be addressed." A new piece after LF.8b: "New blank version" is
  blank, built only as far as tests prove the words that were there are safe
  in the version before it; "Export audio file…" is named for the text file
  it makes (making real sound would be a new feature, and is put to you as a
  question); a reader's name typed as a card's source is never sent to a
  model. No code changed. Tests: not run; only documents changed.

- **Plan, after round 14** (24 December): **Part 3 planned**, by Fable 5.2, from
  your words of 24 December: "finish the rest. add a bug where the chat window
  closes … if the user leaves the chat open, we need it to stay open. ill take any
  recommendations as I will be gone. we can revisit later." Six pieces: LF.11, a
  folder the disk will not move is kept (LF.8e (c)); LF.12, the panel stays open
  when a chapter is chosen (your new bug); LF.13, three small things (the speech
  file's name, Feedback at 300 px, the panel's width between starts); LF.14, Light
  can be read on every screen (the 621 pale texts outside Write); LF.15, the tests
  keep one application (LF.10 (a)); LF.16, a second test round with the full suite,
  and the copy made again. Your answers are written under each question in section
  3. Left for after the pass, as recommended: LF.8e (a) and (b), LF.8c (a). No code
  changed. Tests: not run; only documents changed.

- **Plan, after round 20** (24 December): **Part 4 planned**, by Fable 5.2, from your
  words of 24 December: "ill take all recommendations." Five pieces, the ones recommended
  as "a small piece after this pass": LF.17, a deleted chapter is kept in a `_deleted`
  folder, with the three rarer faults when the disk refuses (LF.8e (a), LF.11 (a));
  LF.18, a dropped draft's versions go to the chapter they came from (LF.8e (b)); LF.19,
  Read aloud says when a voice fails (LF.15 (c)); LF.20, Nocturne can be read on every
  screen (LF.14 (b)); LF.21, a third test round and the copy made again. Left as they
  are, as recommended: LF.12 (a) and (b), LF.13 (a), LF.14 (a), LF.8c (a). Yours to do:
  LF.15 (a) and (b). No code changed. Tests: not run; only documents changed.
- **Plan, after round 25** (24 December): **Part 5 planned**, by Fable 5.2, from your
  words of 24 December: "let have a keep box for drafts. please empty _deleted after 14
  days. ensure we can recover from deleted. if something deleted would overwrite something
  new ask to overwrite or create a new file with the last modified date appended. fix the
  teset processes. for LF.19 (a) dictation should write what we say. fix the new draft made
  after reopening issue. for LF.20(a), we should keep the theme we chose." Nine pieces:
  LF.22, a new draft keeps each version's own words (LF.18 (a)); LF.23, Manage Drafts asks
  as Drop Draft does, with the keep box; LF.24, a deleted chapter can be put back, with its
  Planner and annotations, from one window in the File menu (LF.17 (a)); LF.25, a dropped
  subproject and a dropped draft can be put back from the same window; LF.26, what was
  deleted is erased after 14 days; LF.27, voice input writes what you say (LF.19 (a));
  LF.28, Light's tick boxes in the theme's colours (LF.20 (a)); LF.29, each test process
  has a home of its own; LF.30, a fourth test round and the copy made again. Five things
  the plan had to choose are in section 3 as Part 5 (a) to (e). No code changed. Tests:
  not run; only documents changed.
- **Plan, after round 35** (25 December): **Part 6 planned**, by Fable 5.2, from your
  two answers. "if no model for speech is present or configured, we should try to see if
  the computer has speech to text. macbooks do": one piece, LF.31, with no speech
  engine, the computer's own dictation. "the 14 day erasure covers deleted drafts,
  chapters, and sub projects. if an entire project is deleted. it is just gone": that is
  what is built, so nothing was planned for it; it is written under Part 5 (c). Round
  35 found that the tool that picks tests can leave out a file it says it never leaves
  out; that is LF.30 (a) in section 3. No code changed. Tests: not run; only documents
  changed.
- **Plan, after round 36** (25 December): **Part 6 made longer**, by Fable 5.2, from your
  answer: "ill take the recommendations. delete the old things in _deleted. DO NOT touch
  the external usb stick when doing this." Three pieces and their round: LF.32, the tool
  that picks tests never leaves out the files it always runs (LF.30 (a)); LF.33, a tick
  box in Settings ▸ Voice & Audio that shows the yes given to Google and takes it back
  (LF.31 (a)); LF.34, what was deleted before 24 December is erased after 14 days too
  (Part 5 (c)); LF.35, a fifth test round with the picker, and the copy made again. No
  session reads or writes your drive in any of them: the round checks the copies of your
  two projects that round 35 left in the scratch folder. Nothing in `_deleted` was
  removed by hand. No code changed. Tests: not run; only documents changed.
- **Plan, after round 40** (25 December): **Phase TK planned**, by Fable 5.2, from your words: "are there ways to make
  the chats more conversational? I'd like to add a microphone to the chat … is it possible to also allow users to write
  via dictation? is there an auto-correct we can use? plan this. DO NOT code it. USE the device speech to text where
  possible." The plan is [talking.md](talking.md): what the app has today (Chat already has a 🎤; nothing corrects as
  you type; replies arrive whole), the design, seven dangers and ten rules. Nine pieces have briefs (TK.1 to TK.9); four
  more wait for your trial of the Mac's dictation (TK.10 to TK.13); two are only if wanted (TK.14, TK.15). Thirteen
  questions are in section 3 as TK (a) to (m). **Nothing was built and nothing will be until you say so.** No code
  changed. Tests: not run; only documents changed.


## 1. Try what is built

Tick these yourself as you try them.

### Carried over from 23 December (built before this pass, not yet through a test round)

- [ ] **S.26 Write's line of tools is spaced for the window.** On Write,
      the tools above the page are evenly spaced; widen the window and the
      gaps grow; narrow it and they close up before anything folds into
      More ▾.
- [ ] **S.26b The size box has room on its right.** Its arrows sit inside
      the box, and "72" is not cut off.
- [ ] **S.27 The panel opens at a fifth of the window** (never under 300
      px), in the same place.
- [ ] **S.27b The panel keeps its width.** Drag it, press Next and Prev,
      click another chapter, open another project: it stays as wide as you
      left it. Resizing the window changes the page's width, not the
      panel's.
- [ ] **S.25, S.25b Quitting asks once,** from the tray's Exit, the
      window's close button, ⌘Q, and the Dock's Quit with the window
      hidden.

### Part 1. The small fixes

*(Each piece adds what to try here when it is built.)*

- [ ] **LF.1 The pickers in Light draw their arrow.** In the Light theme,
      the font and heading-style pickers on Write, and "New chat" and
      "Mode" in Chat, show a small down-arrow, not a grey square.
- [ ] **LF.2 The panel's tab names can be read.** In the Light theme, open
      the panel on Write: you can read all four tab names without looking
      for them, and still see at once which is chosen. In Feedback,
      "Results" is paler until you have run a test or a report; rest the
      pointer on it and it says why.
- [ ] **LF.3 The panel fits at its narrowest.** On Write, open the panel at
      the width it starts at. In the Planner, look at all five tabs: nothing
      runs off the right edge, and there is no bar to scroll sideways. A long
      event title ends in "…"; double-click it and you can edit all of it.
      Drag the panel wider and the titles go back beside their arrows.
- [ ] **LF.3 Preview in a narrow panel.** Open Preview: each line is whole.
      See whether the words are too small for you (question LF.3 (a)).
- [ ] **LF.4 The Planner says what to do when it is empty.** On Write, open
      the Planner on a chapter with no events. Press "+ Add an event" and type
      a title; the words go and "+ Add" is back at the head of the list. On a
      chapter with some text, the line under the button points at From Text;
      with no model set, it says it needs one.

### Part 2. The larger changes

- [ ] **LF.5 Feedback: one way in.** On Write, open Feedback in the panel.
      Press "Get feedback on this chapter": Next fixes fills under it.
- [ ] Open "More reports ▾", choose one under Reports, and find its card
      under Reports in the same tab.
- [ ] At the foot, "Add ▾", "Type a note…": a card opens, and "Which of these
      have I dealt with?" shows under it.
- [ ] **LF.6 The line, one home each.** On Write, open **Checks ▾**: turn one
      off and on, and the number on the button changes. "Check consistency
      (names, spellings)…" is here and nowhere else on Write.
- [ ] Click **Read aloud**: it reads the chapter. Its arrow has Stop reading.
- [ ] Open **Insert ▾**: Annotation here, View annotations, Scene break here.
- [ ] Open **Draft ▾**, Chapter, "Save a version". Then "Earlier versions…":
      the one you saved is there.
- [ ] Hide the panel and press **Feedback**: it opens at Feedback. The reports
      and tests that were in Analyze and Tests are in "More reports ▾".
- [ ] Make the window small: the tools get smaller, then fold into More ▾. See
      whether the small words are too small for you (question LF.6 (b)).
- [ ] **LF.7 The Planner made plain.** On Write, open Planner in the panel.
      Press "+ Add an event", type it and tick it: "The arc" opens under the
      buttons.
- [ ] In a chapter with words and no events, press "Outline from the text": the
      list fills. With no model chosen, each part of the text is an event.
- [ ] With a model chosen, open **More ▾**, "Compare with the chapter": you stay
      on Events, and "Ask about this plan" opens with the answer.
- [ ] More ▾, "Edit as text", then "Back to the list". "Clear all events…" asks
      first.
- [ ] **LF.8 Chat's head.** Open Chat in the panel: no figures beside the name.
      Open **More ▾**: "Room used: …" is there, and there is no "Clear".
- [ ] Open the list beside "Help with:". Rest the mouse on a choice: its old name
      is in the tooltip. Choose "This chapter" and ask something about it.
- [ ] In the Planner, press ✨ on an event: Chat opens at "Drafting".
- [ ] **LF.8b Everything can be seen.** Do these in Light, then in Nocturne (View ▸
      Theme, then start the app again). Look along the line above the page: every
      arrow can be seen, and the words are easy to read.
- [ ] In the panel, click Preview, Planner, Feedback and Chat: the chosen one stands
      out and the others can be read.
- [ ] In the Planner, tick an event: there is a tick in the box. The grey words in
      an empty field can be read.
- [ ] Open Preview with the panel at its narrowest: the words can be read, and the
      bar underneath takes you to the end of a line. Drag the panel wider and the
      bar goes.

**LF.8c, three older faults**

- [ ] In a chapter you can spare, type a few words, then right-click it in the list ▸
      New blank version…: the page is empty, and the earlier version is beside it.
- [ ] Draft ▾ ▸ Chapter ▸ Earlier versions…: choose the one before and "Go back to
      this version". Every word is there, the ones you had just typed too.
- [ ] Read aloud ▾ ▸ Export text for a speech program…: the window says it makes a
      text file and not sound.
- [ ] In Feedback, a card with a name in Source: with a model set, the line under
      "Which of these have I dealt with?" says what is sent, and the answer does not
      know the name.

**LF.9, a first-time walk**

- [ ] Nothing looks different. If you like, take the walk yourself: find each of the ten
      things in Round 11 without being told where. Say which one you had to look for.

**LF.8d, Chat's drafting keeps the words** (in a project you can spare, with a model set)

- [ ] Type a few words in a chapter, do not save, and ask Chat with "This chapter" chosen
      to write the whole chapter. Draft ▾ ▸ Chapter ▸ Earlier versions…: "Pre-rewrite
      draft" has every word, the ones you had just typed too.
- [ ] Draft ▾ ▸ Manuscript ▸ choose a saved draft, then Draft ▾ ▸ Write a draft… ▸ New
      draft. Go back to the main manuscript: its chapter is as it was.

**LF.8e, a saved draft and the main folders** (in a project you can spare)

- [ ] Draft ▾ ▸ Manuscript ▸ choose a saved draft. Move a chapter up twice in the list,
      then delete one: the question names the draft and says the manuscript's own chapters
      are not touched.
- [ ] Go back to the main manuscript: every chapter is there, in its order, and
      Draft ▾ ▸ Chapter ▸ Earlier versions… still opens each version.
- [ ] Only if you have moved, inserted or deleted chapters inside a saved draft before
      today: look at Earlier versions… of your main chapters. If some are missing, they
      may be under another chapter (folders could change places), in the `backup_…md`
      files in the project's `chapters` folder, in File ▸ Project Checkpoints, or in an
      earlier copy of the project. The app does not put them back by itself.

**LF.10, the test round**

- [ ] Write with the copy, `WritingAid-new-plain-24dec`.
- [ ] Feedback, with the panel at its narrowest: the heading "Where you left off" can be
      read, and nothing under it is cut off.

**LF.11, a folder the disk will not move** (in a project you can spare)

- [ ] Move a chapter up and down with ↑ and ↓, then drag one from the end of the list to the
      top. Each opens with its own words, and Draft ▾ ▸ Chapter ▸ Earlier versions… has its
      own versions.
- [ ] Insert a chapter, move it up and down at once, then write in it. Its neighbours are as
      they were.
- [ ] Only if you like, with the spare project on a stick: open it, pull the stick out, and
      move a chapter. A message says the chapters were not moved, and the list is as it was.
      Put the stick back: every chapter is there.

**LF.12, the panel stays open**

- [ ] Open the app, click Write (Chat appears), click a chapter. Chat is still there.
- [ ] Click other chapters, then Next and Prev. Chat stays, as wide as it was. Do the same on
      Preview, Planner and Feedback.
- [ ] Close the panel with "Hide ✕" and click some chapters. It stays closed until you open it
      with ◧ Panel or ✨ Chat.
- [ ] Go to Characters and come back to Write. The panel is as you left it on Write.

**LF.13, three small things**

- [ ] Read aloud ▾ ▸ Export text for a speech program… ▸ Make the text file. The save window
      offers the chapter's title, in Documents. Do it again with the same name: you are asked
      before it is written over. Cancel: nothing is written. Save one in another folder: the
      next one is offered there.
- [ ] Feedback, with the panel at its narrowest: press "Get feedback on this chapter", then
      "▾ all". Nothing is cut off and nothing moves sideways, in Light and in Nocturne.
- [ ] Drag the panel wider, close the app and open it. The panel is as wide as you left it.

**LF.14, Light can be read on every screen** (View ▸ Theme ▸ Light, then start the app again)

- [ ] Characters: the boxes you type in have an edge you can see, and "2 characters" can be read.
- [ ] Critique, with a chapter open: Structure, Copyedit and Proof can be read, and so can the
      small lines under the headings.
- [ ] Settings ▸ Models: the grey lines, and "All checks passed" in green.
- [ ] Publishing and Prose Profile: the notes and the small words. Is anything now too heavy?

**LF.15, the app closes without a crash**

- [ ] Open a project, open a chapter, write for a minute, and close the app. The Mac no longer says
      that Python quit unexpectedly, and the terminal does not say "Segmentation fault".
- [ ] The same while a chapter is being read aloud. The voice stops and the app closes.

**LF.16, the second test round**

- [ ] Write with the copy, `WritingAid-new-plain-24dec-b`, in place of `WritingAid-new-plain-24dec`.

**LF.17, a deleted chapter is kept** (in a project you can spare)

- [ ] Delete a chapter. The question says its folder goes to “_deleted” and is kept. Say yes, then
      look in the project's folder in the Finder: `_deleted` has a folder with the chapter's number
      and the time, and your words are in its `revision_…md` files.
- [ ] The chapters after it open with their own words, and Draft ▾ ▸ Chapter ▸ Earlier versions… has
      their own versions.
- [ ] Right-click a chapter in the list ▸ Bulk Cut Chapters…: the window says the same. Cut two; both
      are in `_deleted`.
- [ ] Add a chapter at the end and write in it. Close the project and open it: it is there.
- [ ] Only if you use the Video Studio: edit a recording with "Replace source file". It plays as
      edited, under the same name.

**LF.18, a dropped draft's versions** (in a project you can spare)

- [ ] Draft ▾ ▸ Manuscript ▸ Save the manuscript as a new draft, then choose it there. Move its last
      chapter to the top, add a chapter and write a line in it. Then Drop this draft…: the window says
      which chapter each one's versions go to, and that the new one has none and is kept in “_deleted”.
- [ ] Untick the box: the window says they go with the draft. Tick it again and press Drop Draft.
- [ ] Open the chapter you had moved, in the manuscript: Draft ▾ ▸ Chapter ▸ Earlier versions… has the draft's
      words for that chapter, and not another's.
- [ ] In the Finder, `_deleted` in the project's folder has a `draft_…` folder with the line you wrote.

**LF.19, Read aloud says when a voice fails**

- [ ] To make a voice fail without harm: in Settings ▸ Voice & Audio choose "Edge TTS", save, turn the
      Wi-Fi off, and click Read aloud. A box says the voice failed (Edge TTS), what went wrong and
      what to do. Press OK: the button says "Read aloud" again. (With the Wi-Fi on, that voice sends the words
      to Microsoft to be spoken.)
- [ ] Turn the Wi-Fi on, choose your own voice again, and click Read aloud. It reads as before, and the button
      says "⏸ Pause". At the end it says "Read aloud".

**LF.20, Nocturne can be read on every screen** (View ▸ Theme ▸ Nocturne)

- [ ] Critique: Structure, Copyedit and Proof in the row of stages can be read, and so can the small coloured
      words over each column of the table.
- [ ] Right-click a chapter in the list ▸ Bulk Cut Chapters…: each chapter has a tick box you can see, violet when you tick
      it. Then Cancel.
- [ ] Draft ▾ ▸ Chapter ▸ Earlier versions…: the version chosen in the list can be read.
- [ ] Plot, by act: the number on each event can be read. Is anything now too bright?

**LF.21, the third test round**

- [ ] Write with the copy, `WritingAid-new-plain-24dec-c`, in place of `WritingAid-new-plain-24dec-b`.

**LF.22, a new draft's versions** (in a project you can spare)

- [ ] Take a chapter with two or more earlier versions that differ. Close the project and open it. Draft ▾ ▸ Manuscript ▸
      Save the manuscript as a new draft, then choose it there. Draft ▾ ▸ Chapter ▸ Earlier versions…: each version has its own
      words, the same as in the manuscript.
- [ ] Drop this draft…, with the box ticked. In the manuscript, the chapter's Earlier versions has each of those versions once
      more, each with its own words.

**LF.23, Manage Drafts asks as Drop Draft does** (in a project you can spare)

- [ ] Save the manuscript as a new draft and stay in the manuscript. File ▸ Drafts ▸ Manage Drafts…, pick the draft, OK: the window
      is Drop Draft's, with "Keep the versions of its chapters" ticked and a line for each chapter. Cancel: the draft is still there.
- [ ] Do it again and press Drop Draft. The page you were on has not moved, and a chapter's Earlier versions has the draft's versions.
- [ ] Choose a draft on Write, type a line in it, and delete it from Manage Drafts with the box ticked. Write goes back to
      the manuscript, and the line you typed is in that chapter's Earlier versions.

**LF.23b, a chapter whose version file is gone** (make a new project for this; never take a file from a real one)

- [ ] In a new project, add two chapters. In the first, write a line and save the project; save a version (Draft ▾ ▸ Chapter);
      write another line and save the project again. Close the project. In the Finder, open the project's folder ▸ `chapters` ▸ `chapter_001` and move the
      `revision_…` file with the highest number to the Desktop. Open the project and that chapter: a box says which file is missing and
      whose words you see.
- [ ] Without typing, save, go to the other chapter and come back: the box comes again, and there is no new `revision_…` file in the folder.
- [ ] Move the file back from the Desktop. Go to the other chapter and come back: your last words are there, and no box.
- [ ] Do the first step again, then type a line and save: the file is there again, with what is on the page.

**LF.24, a deleted chapter can be put back** (use a chapter that does not matter)

- [ ] Give a chapter a line in its Planner and an annotation, save, and delete it. The question says you can put it back from
      File ▸ Put Back Deleted…. Open that: the chapter is at the top. Put Back: it is in its old place, with the line and the annotation.
- [ ] Delete it again, add a new chapter with the same title, and put the old one back. Keep Both: the old one has a date after
      its title. Delete that one, put it back once more under the new name, and nothing is asked.
- [ ] Do the same and choose Replace: the old one is in the new one's place, and the new one is now in the list.
- [ ] A chapter you deleted before today, if you have one: it is listed as "Chapter" and its number, with its first words, and the
      window says what was not kept.

**LF.25, a dropped subproject and a dropped draft can be put back** (in a project you can spare)

- [ ] Drop a subproject that has a draft. The question says you can put it back. Open File ▸ Put Back Deleted…: it is at the top. Put Back: it
      is in its old place in the list, with its chapters, its draft, its plot and its Studio cards.
- [ ] Drop a draft with the box clear. Put it back: its chapters are as they were.
- [ ] Drop a draft, make a new one with the same name, and put the old one back. Keep Both: the old one has a date after its name.
- [ ] Make two drafts with the same name. In File ▸ Drafts ▸ Manage Drafts… each says when it was made, and the one you choose is the one that goes.

**LF.26, what was deleted is erased after 14 days** (nothing here needs waiting)

- [ ] Delete a chapter that does not matter. The question says it is kept for 14 days, then erased. Open File ▸ Put Back Deleted…: its row ends
      "erased in 14 days", and the line at the top says the rule. Put it back.
- [ ] Open the same window in a project where you deleted something before today. Its row ends "kept until you remove it"; choose it, and the
      window says why, and which folder it is in. (Until LF.34: with that code the row says when it will be erased, or it has gone.)
- [ ] Open Drop Draft, and Bulk Cut, and cancel each: both say 14 days.

**LF.27, voice input writes what you say** (in a new empty chapter, or one that does not matter; read LF.27 (c) in section 3 first; since LF.31, choose
"Google (online, requires internet)" in Settings ▸ Voice & Audio for these, which sends your voice to Google, or install Whisper)

- [ ] Click in the chapter, click 🎤 in Chat (or Ctrl+Shift+V) and say "write the pier was empty", then pause. "the pier was empty" is where the
      cursor was, with no space or capital added, and the button is as it was before. Nothing is sent to Chat. Ctrl+Z takes it back.
- [ ] Select a word in the chapter and say "write" and something. The selected word stays; yours are after it.
- [ ] Say a question, such as "how long is this chapter". **It is sent in Chat at once,** as if you had clicked Send, and the model you chose for Chat
      answers.
- [ ] Type half a sentence in Chat, do not send it, and speak. Your spoken words are on the line below it, and nothing is sent.
- [ ] Click 🎤, then click it again without speaking. The button goes back and nothing is written.
- [ ] Click 🎤 and say nothing for ten seconds. The foot of the window says no words were heard, and the button goes back.

**LF.28, Light's tick boxes in the theme's colours** (in View ▸ Theme ▸ Light)

- [ ] Right-click a chapter ▸ Bulk Cut Chapters…. Each chapter has an empty box with a grey edge, and "Create checkpoint + delete" is grey. Tick one:
      the box is violet with a white tick, and the button is green. Then Cancel.
- [ ] Click a ticked row, so that it is chosen. Its box has a white edge, and you can still see the tick.
- [ ] File ▸ Put Back Deleted…, if something is listed that cannot be put back: choose it, and Put Back is grey. Choose one that can be, and it is violet.
- [ ] Change to Nocturne and open Bulk Cut Chapters… again. It is as it was. Then Cancel.

**LF.30, the fourth test round**

- [ ] Write with the copy, `WritingAid-new-plain-24dec-d`, in place of `WritingAid-new-plain-24dec-c`. Know before you do: it
      erases what you deleted 14 days or more ago when you open the project, but only what you delete with this copy or a later one. What is in
      `_deleted` from before is kept.

**LF.31, the computer's own dictation** (on your Mac, in a **new empty chapter**, with Settings ▸ Voice & Audio at "Auto-detect best available". None of
this has been seen working: no session may start dictation. Save first, and stop if anything looks wrong)

- [ ] Click in the chapter, then click 🎤 in Chat (or press Ctrl+Shift+V). macOS should show that it is listening. The first time, it may ask whether to turn Dictation on, or to use the
      microphone. The foot of the window says that dictation was asked to start. 🎤 does not change its look.
- [ ] Say "the pier was empty". The words should appear at the cursor as you speak. You need not say "write"; if you do, it is written too. Press Esc: macOS stops
      listening. Ctrl+Z takes the words back.
- [ ] Click in Chat's box, click 🎤 and speak. The words should be in Chat's box, and wait there until you click Send.
- [ ] Select a word you can spare, click 🎤 and speak. See whether your words take its place, and whether Ctrl+Z brings it back.
- [ ] Look for Start Dictation… in the app's Edit menu. If it is there, try it, and say whether it does the same as 🎤.
- [ ] Open Settings ▸ Voice & Audio. "Engine:" has the line "The computer's own dictation (macOS, not the app's)". Then Discard Changes.
- [ ] If the app asks about Google at any time, click Cancel. Nothing is listened to or sent.

**LF.33, a switch for Google** (in Settings ▸ Voice & Audio. Nothing here is listened to)

- [ ] Look under "Engine:". There is a tick box that says Auto-detect may use Google, and that what you say is then sent to Google. It is empty unless you have clicked Use Google before.
- [ ] Choose "Google (online, requires internet)" in "Engine:". The box turns grey; rest the pointer on it and it says why. Choose "Auto-detect best available" again, and the box can be used.
- [ ] Look at the list under "Whisper Model:". It names "The computer's own dictation".
- [ ] Tick the box, then click Discard Changes. Open Settings ▸ Voice & Audio again: the box is as it was.
- [ ] If the box was ticked and you want to be asked before Google is used, untick it and click Save & Apply. Open the page again: it is empty.

**LF.34, old things in `_deleted` are erased too.** **The first time a project is opened with this code, everything in its `_deleted` folders that the app deleted 14 days or more ago is erased at once, with nothing said at that moment. For your Teller County that is the subproject dropped on 20 October 2026. It cannot be taken back.**

- [ ] **Before you open Teller County with this code,** decide whether you want the subproject of 20 October. In the copy of 24 December it holds one chapter with no words in it. If you want it, in Finder copy the folder
      `68784726_20261020_014504` out of `subprojects/_deleted` in the project's folder to a place outside the project. Do it before you open the project: the erasing runs about five seconds after the project opens, before you could
      reach File ▸ Put Back Deleted…. To have it back in the project instead, open the project with the copy `WritingAid-new-plain-24dec-d`, which does not erase old things, and use File ▸ Put Back Deleted… there.
- [ ] The same for any other project with something in `_deleted` or `subprojects/_deleted` that you want to keep.
- [ ] Open a project, wait ten seconds, then open File ▸ Put Back Deleted…. Nothing from 14 days ago or more is listed, unless its row begins its last words with "kept".
- [ ] If something from before 24 December and less than 14 days old is listed, its row says "erased in … days". Put it back: it comes back as before.

**LF.35, the fifth test round**

- [ ] **First read LF.34 just above:** the new copy erases old deleted things the first time you open a project, the subproject of 20 October in Teller County among them.
- [ ] Write with the copy, `WritingAid-new-plain-25dec`, in place of `WritingAid-new-plain-24dec-d`.

### When you are happy

*(A commit line for each round is added here.)*

- [ ] Round 1: `LF.1: the pickers in Light draw their arrow`
- [ ] Round 2: `LF.2: the panel's tab names can be read`
- [ ] Round 3: `LF.3: the panel fits at its narrowest`
- [ ] Round 4: `LF.4: the Planner says what to do when it is empty`
- [ ] Round 5: `LF.5: Feedback has one way in`
- [ ] Round 6: `LF.6: the line above the page has one home for each thing`
- [ ] Round 7: `LF.7: the Planner made plain`
- [ ] Round 8: `LF.8: Chat's head made plain, and old names corrected`
- [ ] Round 9: `LF.8b: everything on Write can be seen`
- [ ] Round 10: `LF.8c: a blank version is blank, and two names and notes put right`
- [ ] Round 11: `LF.9: a test walks Write as a new writer would`
- [ ] Round 12: `LF.8d: Chat's drafting and rewriting keep the writer's words`
- [ ] Round 13: `LF.8e: a saved draft never touches the main chapters' folders`
- [ ] Round 14: `LF.10: the test round, a squeezed heading mended, the counts recorded`
- [ ] Round 15: `LF.11: a move of chapters moves every folder or none, and deletes none`
- [ ] Round 16: `LF.12: the panel stays open when a chapter is chosen`
- [ ] Round 17: `LF.13: the speech text asks where to save, Feedback fits, the panel's width is remembered`
- [ ] Round 18: `LF.14: Light can be read on every screen, and the harness checks it`
- [ ] Round 19: `LF.15: the app closes without a crash, and the tests keep one application`
- [ ] Round 20: `LF.16: the second test round, with the full suite`
- [ ] Round 21: `LF.17: a deleted chapter is kept, and a change that cannot be saved is undone`
- [ ] Round 22: `LF.18: a dropped draft's versions go to the chapter they came from, and none is lost`
- [ ] Round 23: `LF.19: Read aloud says when a voice fails`
- [ ] Round 24: `LF.20: Nocturne can be read on every screen, and the harness checks it`
- [ ] Round 25: `LF.21: the third test round, and a test with a folder of its own`
- [ ] Round 26: `LF.22: a new draft keeps each version's own words`
- [ ] Round 27: `LF.23: Manage Drafts asks as Drop Draft does, and can keep the versions`
- [ ] Round 28: `LF.23b: a chapter whose version file is gone says so, and nothing is saved in its place`
- [ ] Round 29: `LF.24: a deleted chapter can be put back, with its Planner and annotations`
- [ ] Round 30: `LF.25: a dropped subproject and a dropped draft can be put back`
- [ ] Round 31: `LF.26: what was deleted is erased after 14 days, and every question says so`
- [ ] Round 32: `LF.27: voice input writes what you say, and never over your words`
- [ ] Round 33: `LF.28: Light's tick boxes in the theme's colours, and a button that is off looks off`
- [ ] Round 34: `LF.29: each test process has a home folder of its own, and a test refuses sharing`
- [ ] Round 35: `LF.30: the fourth test round, and a test that knows of Put Back Deleted…`
- [ ] Round 36: `LF.31: with no speech engine, the computer's own dictation, and Google only after asking`
- [ ] Round 37: `LF.32: the tool that picks tests never leaves out the files it always runs`
- [ ] Round 38: `LF.33: a tick box in Voice & Audio shows the yes to Google, and takes it back`
- [ ] Round 39: `LF.34: what was deleted before 24 December is erased after 14 days too`
- [ ] Round 40: `LF.35: the fifth test round, clean at the first run`

## 2. At the end of the pass

- [ ] LF.10 has run: the tests for everything changed, the harness in both
      themes, the layout check, the safety check on copies of your two
      projects.
- [ ] You have written with the new copy for a morning and found nothing
      missing.

## 3. Decide

Each has a recommendation. Say "I'll take the recommendations" or answer
one by one.

### Carried over

- [ ] **S.26 (a): how much room between the tools on Write's line.**
      Recommended: try it as it is; wider or tighter is a one-number change.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." The room between the tools stays as it is.*
- [ ] **S.27 (a): a panel width you dragged, the next time the app
      starts.** Today it is kept until the app closes. Recommended: yes,
      remember it, in the app's own settings and not in a project.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." Planned as LF.13 (brief 404): the width you dragged is remembered between starts, in the app's own settings.*
      *Built on 24 Dec as LF.13: it is kept as a share of the window, so a smaller window looks the same, and the page always has at least 470 px.*
- [ ] **S.27 (b): the panel beside screens other than Write** still opens
      at about a quarter of the window. Recommended: leave it.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." The panel beside the other screens is left as it is.*
- [ ] **LanguageTool servers with no app attached.** Five were running on
      23 Dec (started 16:50 to 18:08), each at the time of one of this
      session's screen checks, with no app open. They were stopped at 18:30.
      *Done: a session now notes the servers running before its screen check
      and stops any new one when it ends.*
- [ ] **PC.4** is still waiting for you to try the app on a small machine.
- [ ] **E.12** (taking out what phase E stopped drawing) waits for a week
      of writing.

### Part 1 of this pass

- [ ] **LF.1 (a): how dark the pickers' arrow is in Light.** It is the
      size box's grey, 2.6 to 1 on white: you can see it, but it is pale.
      Recommended: leave it, so the arrows on Write's line match; if it is
      hard to see, darken both together.
      *The writer, 23 Dec: "stick to the color scheme but make sure everything is visible." Planned as LF.8b: the pickers' and the size box's arrows take a darker grey of the scheme, 3 to 1 or better.*
- [ ] **LF.2 (a): the chosen tab's violet in Light.** It is as it was, 3.9
      to 1, which is now paler than the dark grey tabs beside it; its colour
      and underline still mark it. Recommended: leave it; if it looks weak
      to you, use the darker violet the app already has (5.5 to 1).
      *The writer, 23 Dec: "stick to the color scheme but make sure everything is visible." Planned as LF.8b: the chosen tab takes the scheme's darker violet, 4.5 to 1 or better.*
- [ ] **LF.3 (a): Preview's words in a narrow panel.** To show whole lines at
      300 px, the page's words are drawn at about 7 px. They were 9 px, with
      the end of every line out of sight. From about 390 px wide nothing has
      changed. Recommended: leave it, since the preview shows how the page is
      laid out and the words are on the page beside it; drag the panel wider
      to read it. (The other way: 9 px again, and scroll sideways.)
      *The writer, 23 Dec: "stick to the color scheme but make sure everything is visible." Planned as LF.8b: Preview's words are never under the type scale's smallest size; a line too long for a narrow panel is reached by moving sideways.*

### Part 2 of this pass

The plan is Part 2 of [write_made_plain.md](write_made_plain.md), with a
picture of each screen as it would be.

- [ ] **LF (a): the line above the page.** Today: Review ▾ Insert ▾ Draft ▾
      Tests ▾. Recommended: **Checks ▾ · Read aloud ▾ · Insert ▾ · Draft ▾ ·
      Feedback**. Checks and Read aloud come out of Review, which goes;
      Tests ▾ goes into Feedback; "Feedback" is a plain button that opens the
      panel's Feedback tab. "Draft ▾" keeps its name and gains "Write a
      draft…"; a chapter's "Save draft / View drafts…" become "Save a version
      / Earlier versions…". (The other way: call it "Chapter ▾".)
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*
- [ ] **LF (b): the one button in Feedback.** Recommended: its words are
      **"Get feedback on this chapter"** (today "Find the next fixes"; it does
      the same thing). Its list keeps the name "Next fixes".
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*
- [ ] **LF (c): everything else under "More reports ▾".** The Critique, its
      six reports, the reader checks, the voice and scene tests, Interview,
      Overly descriptive and Reader's eye, grouped, in one menu beside that
      button. Recommended: yes.
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*
- [ ] **LF (d): a section of Feedback with nothing in it is not drawn**
      (except "Next fixes"). Recommended: yes.
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*
- [ ] **LF (e): readers' feedback as one part, "From readers"**: "Add ▾"
      (Type a note…, Import readers' comments…) and "Which of these have I
      dealt with?" in place of "+ Feedback", the import link and the
      "Analysis / Analyze" box. Recommended: yes.
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*
- [ ] **LF (f): the Planner's one outlining button.** "AI Generate" and
      "From Text" both find the events in a chapter that has words.
      Recommended: one button, "Outline from the text" when the chapter has
      words and "Suggest an outline" when it has none; the other buttons
      under "More ▾".
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*
- [ ] **LF (g): the names changed.** Feedback: "Results" → "Reports"; "From
      the Improve window" → "Saved from Improve"; the "Feedback" title and
      the "COMPANION" heading go. Planner: "Description" → "About"; "Todo
      List" → "To do"; "Auto-Order" → "Put in order"; "Source" → "Edit as
      text"; "Check vs Chapter" → "Compare with the chapter"; "Clear Plot
      Arc" → "Clear all events…"; the title "Chapter Planning" goes.
      Recommended: yes to all; strike any you would keep.
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*
- [ ] **LF (h): Chat's head.** The count "0 / 200,000" moves into More ▾
      and shows in the head only when a chat is nearly full; "Mode: General
      Assistant" becomes "Help with: Anything" (This chapter · The plot ·
      Drafting · The world · An interview); an untitled chat shows "Untitled
      chat"; "Clear" goes from More ▾ (it does what "New chat" does).
      Recommended: yes.
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*
- [ ] **LF (i): what is left alone.** The menu bar at the top of the window
      (it holds the shortcut keys), Shift-clicks that open an older view, and
      the right-click menu's entries that act on the words chosen. The three
      whole-chapter reading entries leave the right-click menu. Recommended:
      yes.
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*
- [ ] **LF (j): the counts' baseline.** The counts of buttons and menu
      entries on Write should fall. Recommended: LF.10 lowers
      `screens_baseline.json` to the new counts, so they cannot creep back.
      *The writer, 23 Dec: "ill take the recommendations." Part 2 is built as recommended.*

### From building Part 2

- [ ] **LF.5 (a): "✓ Accept" on a fix is a plain button.** It was coloured too,
      which made two in the tab. Recommended: leave it plain.
      *The writer, 23 Dec: "ill take the recommendations." It stays plain.*
- [ ] **LF.5 (b): the count for "More reports ▾".** The harness does not count
      a menu that is filled when it opens, so Feedback's menu entries still
      read 0. Opened and counted, with "Add ▾", they are 29 (27 in the
      Companion's part). They were on Write's line and in the tab already, and
      LF.6 takes Tests ▾ and Analyze off the line. Recommended: in LF.10,
      count this menu and record its figure in the baseline, so that it
      cannot grow unseen.
      *The writer, 23 Dec: "ill take the recommendations." LF.10 counts the menu and records its figure.*
- [ ] **LF.6 (a): Write has one button more, 16 where it had 15.** The five
      names you chose in LF (a) stand where four menus were. This is the only
      thing the harness reports. Recommended: yes, since the entries behind
      them went from 52 to 25; LF.10 then records 16 and 25 in the baseline.
      (The other way: take one off the line, such as Feedback, whose tab is in
      the panel.)
      *The writer, 23 Dec: "that i fine." Write has 16 buttons; LF.10 records 16 and 25 in the baseline and takes the by-name allowance out of the two tests.*
- [ ] **LF.6 (b): smaller tools on a small window.** Under about 950 px of line
      the tools' words are 11 px (13 px on a wide one), and "drafting" and
      "hidden" are in the Checks button's tooltip instead of on it. Without
      this the five fold into More ▾ at 1024 × 600. Recommended: keep it.
      *The writer, 23 Dec: "ill take the recommendations for the rest." Kept, unless LF.8b finds 11 px is under the smallest size of the type scale; then the line folds instead.*
      *Of the two older faults LF.6 noted ("Export audio file…" makes a text file; "New blank version" is a copy), the writer, 23 Dec: "the older faults should be addressed." Planned as LF.8c, with the reader's name that LF.5 found can reach a model.*

- [ ] **LF.7 (a): "Ask about this plan" and Chat's "The plot".** Both answer
      questions about the plan. Should they one day be one? Recommended: leave
      both. The Planner's has this chapter's events in front of it, and its
      buttons answer there.
      *The writer, 23 Dec: "ill take the recommendations." Both stay.*
- [ ] **LF.7 (b): the count for the Planner's "More ▾".** Like Feedback's, its
      four entries are not counted. Recommended: LF.10 counts it with the other
      two and records its figure.
      *The writer, 23 Dec: "ill take the recommendations." LF.10 counts it and records its figure.*
- [ ] **LF.7 (c): "Add to chapter" is a plain button.** It shows on an event
      offered in the Planner's conversation, and was coloured, which made two.
      Recommended: leave it plain.
      *The writer, 23 Dec: "ill take the recommendations." It stays plain.*
- [ ] **LF.8 (a): "Nearly full" is seldom seen for long.** It shows at three
      quarters of the model's room, which is when the chat makes itself shorter
      (compacts), so it goes again soon after. Recommended: leave it. An earlier
      warning would worry a writer about something that mends itself.
      *The writer, 24 Dec: "ill take the recommendations." The warning stays as it is.*
- [ ] **LF.8 (b): "beat" in Chat's drafting.** The Planner says "event", but
      Chat's drafting still says "beat", because it reads what you type ("split
      beat 3"). Recommended: leave it for this pass. Changing it means teaching
      it both words.
      *The writer, 24 Dec: "ill take the recommendations." "beat" stays in Chat's drafting for this pass.*
- [ ] **LF.8b (a): Nocturne's small "▾" and "▸".** They can be read (they are pale
      on dark) but they are tiny, beside Checks, Insert, More and "all". In Light
      they are bigger. Recommended: leave them; making them bigger widens the line's
      buttons, which only just fit on a small window.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." Nocturne's small "▾" and "▸" are left as they are.*
- [ ] **LF.8b (b): the edges of fields in Light.** Fields in the panel now have a
      mid-grey edge (3.5 to 1), since the pale one (1.2) did not show where a white
      field on white ends. The other screens keep the pale edge. Recommended: keep it
      in the panel, and look at the other screens after this pass.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." The mid-grey edge stays in the panel. The other screens in Light are looked at in LF.14 (brief 405).*
      *Built on 24 Dec as LF.14: the boxes you type in have the same mid-grey edge (3.5 to 1) on every screen in Light.*
- [ ] **LF.8c (a): sound from Read aloud ▾.** The app can already write sound: File ▸
      Export Audio Book… makes WAV files, for the open chapter if you choose, with the
      Kokoro, Chatterbox, Microsoft (online) or Mac voices. It cannot give each speaker
      a voice, and the Windows and Linux system voices can only be heard, not saved.
      Should Read aloud ▾ also open it? Recommended: not in this pass. The speech
      program's window now says where it is.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." Read aloud ▾ does not open Export Audio Book in this pass.*
- [ ] **LF.8c (b): a name in a card's title.** Who a card came from is not sent, but a
      title such as "Anna's notes" is. A line under the button now says so when a model
      is set. Recommended: keep the line, and leave titles as you type them.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." The line stays, and titles are left as you type them.*
- [ ] **LF.8c (c): Chat's drafting in a saved draft of the manuscript.** Asked for a
      new draft of a chapter there, its code writes over the main chapter's file on
      disk. I showed it by calling the code on an invented project; I did not try it on
      screen. Recommended: a small piece to mend it before LF.10, with Chat's "write the
      whole chapter", which may not keep what you typed since the last save. Until then,
      use Chat's drafting in the main manuscript, and save before "write the whole
      chapter".
      *Planned on 24 Dec as LF.8d (brief 400), on the writer's words of 23 Dec, "the older faults should be addressed", and rule 15. To be built after LF.9, before the test round.*
      *Built on 24 Dec as LF.8d: Chat's drafting in a saved draft no longer touches the main chapter's file, and "write the whole chapter" keeps what you typed since the last save, or does not start.*
- [ ] **LF.9 (a): the sentence in the Planner's empty list.** "Or press Outline from the
      text: it makes the list from what you have written." The name in it is a link that
      presses the button just under it, so there are two ways to one thing. It goes with
      your first event. Recommended: keep it, since it explains the button.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." The sentence and its link stay.*
- [ ] **LF.9 (b): "Listen first" in a script's Feedback.** In a Podcast or a Video series,
      Next fixes says "Listen first: Read it aloud · Listen and mark" until you ask for
      feedback. Both are in Read aloud ▾ on the line too. Recommended: keep it, since it
      tells you to listen before you mend, at the moment you would.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." "Listen first" stays.*
- [ ] **LF.8d (a): a chapter deleted inside a saved draft of the manuscript.** With a
      saved draft open (Draft ▾ ▸ Manuscript), deleting a chapter can delete the **main**
      chapter's folder on disk, with its earlier versions and backups. Moving or adding
      one there gives the draft the main chapters' folders, which leads to the same. It
      is older than this pass; I showed it on an invented project. Recommended: a small
      piece to mend it before LF.10 and before the copy you will write with. Until then,
      do not add, move or delete chapters while a saved draft is open.
      *Planned on 24 Dec as LF.8e (brief 401), on the writer's words of 23 Dec, "the older faults should be addressed", and rule 15. To be built before the test round and before any copy is made.*
      *Built on 24 Dec as LF.8e: with a saved draft open, adding, moving or deleting its chapters no longer moves or deletes any folder of the main manuscript, so you can do so again.*
- [ ] **LF.8e (a): a main chapter you delete is gone for good.** Deleting one erases its
      folder, versions and saved copies, after asking. A subproject you drop is put in a
      `_deleted` folder instead. Recommended: do the same for a chapter, as a small piece
      after this pass.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." Left for a small piece after this pass, as recommended; not planned yet.*
      *The writer, 24 Dec (later): "ill take all recommendations." Planned as LF.17 (brief 408): a deleted chapter's folder is kept in the project's `_deleted` folder.*
      *Built on 24 Dec as LF.17: the folder, with its versions and saved copies, is moved to `_deleted` in the project's folder, or the chapter is not deleted and you are told why.*
- [ ] **LF.8e (b): dropping a draft whose chapters you moved.** With "Preserve chapter
      revisions" ticked, each chapter's versions go to the main chapter with the same
      number, which may be another chapter. Nothing is lost or written over. Recommended:
      match them by where each came from, or ask, in a small piece after this pass. Until
      then, leave it ticked, and look at where they landed.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." Left for a small piece after this pass, as recommended; not planned yet. Until then, leave the box ticked and look at where the versions landed.*
      *The writer, 24 Dec (later): "ill take all recommendations." Planned as LF.18 (brief 409).*
      *Built on 24 Dec as LF.18: each version goes to the chapter it was copied from, and one with no chapter to go to is kept in the project's `_deleted` folder; before, such a one was lost, so "nothing is lost" above was wrong.*
- [ ] **LF.8e (c): a folder the disk refuses to move.** In the main manuscript, moving a
      chapter also moves its folder. If the disk refuses (a file in use, a drive that
      goes away), the app deletes the folder it could not move, with its versions. Rare; I
      showed it by making the move fail. A new chapter moved before its first save can
      also take its neighbour's folder. Both are older than this pass. Recommended: a
      small piece before LF.10, since it is about your words and your projects are on an
      outside drive.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." Planned as LF.11 (brief 402), the first piece of Part 3.*
      *Built on 24 Dec as LF.11: a move of chapters moves every folder or none, no folder is deleted to make room for another, a chapter never saved takes nobody's folder, and you are told when the disk refuses.*
- [ ] **LF.10 (a): one application for the tests.** One test crashed three times on 24
      December and did not crash in this round. It is the tests' fault, not the app's: the
      app makes its application once, and the tests make and end it hundreds of times in a
      run. Which test ends it at the wrong moment was not found. Recommended: a small piece
      in which the tests keep one application for a whole run, as the app does, with the
      full suite after it.
      *The writer, 24 Dec: "ill take any recommendations as I will be gone. we can revisit later." Planned as LF.15 (brief 406), with the full suite in LF.16 (brief 407).*
      *Built on 24 Dec as LF.15: the tests keep one application, and which test ended it was found (a chat test let go of its application in a stand-in server's thread).*
- [ ] **LF.11 (a): three rarer things, when the disk refuses.** (1) If the disk will not
      delete the last chapter's folder, the app does not notice, and a new chapter added at
      the end is written over the deleted one's first version. (2) If folders are moved and
      the save after it fails, and you then close without saving, the next open shows the
      moved chapters' words under each other's titles; nothing is lost. (3) In the Video
      Studio, editing a recording over itself deletes the old one before the new one has its
      name. (1) and (2) were shown on an invented project; (3) was read in the code.
      Recommended: one small piece after this pass, with LF.8e (a), since a deleted chapter
      kept in a `_deleted` folder settles (1) as well.
      *The writer, 24 Dec (later): "ill take all recommendations." Planned as LF.17 (brief 408), with LF.8e (a).*
      *Built on 24 Dec as LF.17: a refused delete deletes nothing, a move of chapters that cannot be saved is undone, and the old recording stays until the new one is whole.*
- [ ] **LF.12 (a): Chat beside your first chapter.** Chat is open when the app starts, and now
      stays when you click a chapter, until you close it. In a small window (1024 px) with the
      list open as well, the line above the page has room for Improve and "More ▾" only, and
      Checks, Read aloud, Insert, Draft and Feedback are in that menu. Recommended: leave it,
      since it is what you asked for, and one click on "Hide ✕" or "‹ List" gives the line its
      room.
      *The writer, 24 Dec (later): "ill take all recommendations." Left as it is.*
- [ ] **LF.12 (b): the panel beside the other screens.** Beside Characters, Plot and the rest,
      the panel is open or closed on its own: closed on Write, it can still be open beside
      Characters. A chapter you click there keeps a panel you can see. Recommended: leave it.
      In a small window it closes there by itself to make room for the list, and that should
      not close it on Write.
      *The writer, 24 Dec (later): "ill take all recommendations." Left as it is.*
- [ ] **LF.13 (a): "It's fine" for "Not a problem".** On the card under Next fixes, the three
      buttons do not fit on one line at the panel's narrowest, which is how it opens on most
      laptops. There the third one now reads "It's fine", and its tooltip starts with the full
      words. Recommended: keep it. The other way is the full words on a second line.
      *The writer, 24 Dec (later): "ill take all recommendations." "It's fine" stays.*
- [ ] **LF.13 (b): the folder offered for the speech text.** It is the one used before,
      `~/.writer_platform/tts_output`, which the Mac hides, though the save window lets you
      choose another. Recommended: offer the folder you last saved to, and Documents the first
      time.
      *Built on 24 Dec in LF.13, on the writer's words of 24 Dec, "ill take any recommendations as I will be gone": the window opens in the last folder you used, and in Documents the first time. This is the planner's reading of those words, not a new answer from the writer.*
- [ ] **LF.14 (a): empty tick boxes in Light.** On the screens other than Write, the computer
      draws the empty square of a tick box and the ring of a round choice, in a pale grey (1.9
      and 2.7 to 1; a mark needs 3). On Write they are the app's own and can be seen.
      Recommended: leave them, since they look as they do in your other apps. The other way is
      the app's own boxes on every screen.
      *The writer, 24 Dec (later): "ill take all recommendations." The computer's own tick boxes are left as they are.*
- [ ] **LF.14 (b): Nocturne on the other screens.** Some words there are still faint: in
      Critique "Structure" (2.9 to 1), "Proof" (3.1) and "Copyedit" (4.4), and the words on
      buttons that cannot be pressed yet (2.2 to 2.8). This piece was for Light and left them.
      Recommended: a small piece after this pass, done the same way.
      *The writer, 24 Dec (later): "ill take all recommendations." Planned as LF.20 (brief 411).*
      *Built on 24 Dec as LF.20: none of these is under its figure now, and the screens' check fails if one is.*
- [ ] **LF.15 (a): the copy still crashes as it closes.** `WritingAid-new-plain-24dec` was made before
      the mend. Your words are saved first, so what you see is only the Mac's message that Python quit.
      Recommended: use the next copy, which LF.16 makes, and leave this one as it is.
      *The writer, 24 Dec (later): "ill take all recommendations." Use `WritingAid-new-plain-24dec-b`, which LF.16 made; the older copy is left as it is.*
- [ ] **LF.15 (b): the Python your app runs on.** You start the app from `.venv`, which is Python 3.14.
      The tests run in `venv`, which is 3.12, and the app's own README asks for 3.10 to 3.13 for local
      models. The crash was in both. Recommended: start it with `venv/bin/python main.py`, so that what you
      use is what was tested.
      *The writer, 24 Dec (later): "ill take all recommendations." Yours to do: start the app with `venv/bin/python main.py`.*
- [ ] **LF.15 (c): Read aloud does not say when a voice fails.** The reading just stops: the message
      is sent from the voice's own thread and never arrives. Older than this pass. Recommended: a small
      piece after it.
      *The writer, 24 Dec (later): "ill take all recommendations." Planned as LF.19 (brief 410).*
      *Built on 24 Dec as LF.19: a box says which voice failed, what went wrong and what to do.*
- [ ] **LF.17 (a): a way back for what you deleted.** A deleted chapter's words, versions and saved
      copies are now in the project's `_deleted` folder, and a dropped subproject's are in
      `subprojects/_deleted`, but the app has no button that puts either back: you open the files by
      hand. A chapter's Planner and annotations are not in its folder, so they still go. Recommended:
      one small piece later that keeps those two beside the chapter's words when it is deleted, and
      one window that lists what was deleted and puts it back, for chapters and subprojects alike.
      It would store something new and add a window, so it was not built. Until then, take a
      checkpoint first if you may want the Planner back.
      *The writer, 24 Dec (evening): "ensure we can recover from deleted. if something deleted would overwrite something new ask to overwrite or create a new file with the last modified date appended." And: "please empty _deleted after 14 days." Planned as LF.24 (chapters, brief 415), LF.25 (subprojects and drafts, brief 416) and LF.26 (erased after 14 days, brief 417).*
      *Chapters: built on 24 Dec as LF.24 (round 29): File ▸ Put Back Deleted… lists them and puts one back with its Planner and annotations.*
      *Subprojects and drafts: built on 24 Dec as LF.25 (round 30): they are in the same list.*
- [ ] **LF.18 (a): the earlier versions inside a new draft.** Save the manuscript as a new draft
      after the project has been closed and opened, and the draft's copy of each chapter has the right number
      of versions, but every one holds the chapter's present words. Your manuscript's own versions are right,
      and are not touched. Dropping the draft and keeping its versions then adds those same words
      several times. Older than this pass. Recommended: a small piece that reads each version's
      own words from its file when the draft is made. It stores nothing new. Drafts made before it
      stay as they are.
      *The writer, 24 Dec (evening): "fix the new draft made after reopening issue." Planned as LF.22 (brief 413).*
      *Built on 24 Dec as LF.22 (round 26): each version is read from its own file; drafts made before it stay as they are.*
- [ ] **LF.19 (a): voice input never writes what you say.** The microphone in Chat (Ctrl+Shift+V) listens, but
      your words, an error, and the end of listening never reach the window, for the reason Read aloud's
      message did not. The button stays as if it were still listening. Older than this pass. Shown with a stand-in
      for the microphone, not in the running app. Recommended: a small piece that hands them over the way
      Read aloud now does. Words beginning "write" go into the open chapter, and all others are sent to Chat at
      once, so it should be tried with care, and it was not mended in passing.
      *The writer, 24 Dec (evening): "for LF.19 (a) dictation should write what we say." Planned as LF.27 (brief 418).*
      *Built on 24 Dec as LF.27 (round 32): "write …" goes in the open chapter, the rest is sent in Chat; what it does with each is in brief 418's Outcome.*
- [ ] **LF.20 (a): the tick boxes in a list, in Light.** In Bulk Cut Chapters, and in every other list you tick, the
      app leaves the empty box to the computer. In the test pictures its edge is the colour of the row, so
      no box is seen until it is ticked. In Nocturne it now has an edge. In Light it was left, since that piece was for Nocturne and
      LF.14 (a) left the computer's own boxes alone, and because the pictures cannot show what your Mac
      draws. Please look: in Light, right-click a chapter ▸ Bulk Cut Chapters…, then Cancel. Recommended: if you see no
      boxes, the same rule for Light, in a grey that shows, for lists only; if you see the Mac's own, leave them.
      *The writer, 24 Dec (evening): "for LF.20(a), we should keep the theme we chose." Read by the planner as: the tick boxes are drawn in the chosen theme's colours in Light too. Planned as LF.28 (brief 419); see Part 5 (d).*
      *Built on 24 Dec as LF.28 (round 33), on the planner's reading: every list, tree and table, in Light's own colours. If Part 5 (d) is answered the other way, that one rule comes out.*
- [ ] **Part 5 (a): one new entry in the File menu.** A way back for what was deleted needs a way in.
      It is planned as one entry in the File menu, beside the checkpoints, that opens one window. That
      raises a Novel's count of menu entries by one, which the plan's rule 13 leaves to you. Your
      words "ensure we can recover from deleted" are taken as the yes. Recommended: keep it as one
      entry and one window, for chapters, subprojects and drafts alike.
- [ ] **Part 5 (b): what "would overwrite something new" means, and what Replace does.** A chapter put
      back returns to the place it had, and the chapters after it move down, so nothing is written
      over by that. The question (Replace, Keep both, Cancel) is asked when the manuscript now has a
      chapter of the same title, or a subproject or draft of the same name is in the project.
      "Keep both" adds the date it was last changed to the title, as "The Pier (20 Dec 2026)".
      "Replace" does not erase the present one: it is put in `_deleted` first, so it too can be put
      back for 14 days. Recommended: as planned.
- [ ] **Part 5 (c): how the 14 days are counted.** From the moment of deleting, which is in the
      folder's name, never from the disk's own dates (copying a project changes those). The erasing
      happens quietly after a project is opened. A thing whose date cannot be read is kept. It
      includes what is in your projects' `_deleted` folders today: anything deleted on 24 December
      is erased when you open the project on or after 7 January. A checkpoint keeps its own copy.
      The questions asked when you delete will say "kept for 14 days, then erased". Recommended: as
      planned; say if you want the number in Settings.
      *The planner, 24 Dec (late), before LF.26 was built: narrowed, to be safe. Teller County holds a subproject you
      dropped on 20 October 2026, in `subprojects/_deleted`. As first planned, opening that project with the new code would
      have erased it at once, with nothing said, and that cannot be taken back. So LF.26 erases only what was deleted
      from LF.24 on, when the question you are asked says "kept for 14 days, then erased". Anything deleted before
      that is kept, and File ▸ Put Back Deleted… shows it as kept until you remove its folder yourself. Yours to
      decide: leave those kept (recommended), or say "erase the old ones too".*
      *Built that way on 24 Dec as LF.26 (round 31). The question about the old ones is still open.*
      *The writer, 25 Dec: "the 14 day erasure covers deleted drafts, chapters, and sub projects. if an entire project is
      deleted. it is just gone." The planner: that is what is built. Those three kinds are erased after 14 days, and nothing
      else is. The app has no way to delete a whole project; when you remove its folder yourself, its `_deleted` folders go
      with it, and the app keeps nothing of it. No code changed. Your answer does not speak of things deleted before 24
      December (the Teller County subproject of 20 October), and erasing cannot be taken back, so those are still kept. Say
      "erase the old ones too" if you want them to go after 14 days as well.*
      *The writer, 25 Dec, later: "delete the old things in _deleted. DO NOT touch the external usb stick when doing this."
      Read by the planner as: the app's 14 days now cover the old things too, and no session reads or writes the drive while
      building or testing it. Nothing is deleted by a session's own hand. Planned as LF.34. **Once it is built, the first time
      you open Teller County the subproject dropped on 20 October is erased at once.** If that is not what you meant, say so
      before you open that project with the new code; the copy `WritingAid-new-plain-24dec-d` does not erase old things.*
      *Built on 25 Dec as LF.34 (round 39), with that warning; how to keep the 20 October subproject is in section 1, LF.34.*
- [ ] **Part 5 (d): "we should keep the theme we chose".** Read as: in Light, the tick boxes in a list
      are drawn in Light's own colours, as Nocturne's now are, and not left to the Mac. If you
      meant the other thing (leave Light exactly as it is), say so and LF.28's rule comes out.
- [ ] **Part 5 (e): other things that are deleted for good.** Characters, places in World, single
      versions, recordings and the like are not kept in `_deleted` today. LF.25 lists them, each
      with where it goes, and builds nothing for them. Recommended: decide after reading that list;
      a checkpoint covers them meanwhile.
      *The list is made (24 Dec, round 30): it is in brief 416's Outcome, and the question is LF.25 (a) below.*
- [ ] **LF.22 (a): a chapter whose version in use has lost its file.** If that one file is gone from the project's folder
      (deleted in the Finder, or not yet copied by a sync), the chapter opens with the words of its newest other version, with no
      message, and the next save writes them under the missing version's number. No file is written over. Older than this pass;
      shown on an invented project. Recommended: a small piece that says so when the chapter opens, and saves
      nothing under that number until you have typed or chosen a version.
      *The writer, 24 Dec (evening): "ill take the recommendation." Planned as LF.23b (brief 422), built after LF.23.*
      *Built on 24 Dec as LF.23b (round 28): a box says so when the chapter opens, and nothing is saved for that version until you type or choose one.*
- [ ] **LF.23 (a): two drafts that look the same in Manage Drafts' list.** The list gives a draft's name and its number of
      chapters. If two drafts have both the same, choosing either one takes the first; and a subproject's draft does not say
      whose it is. Older than this pass; read in the code, not tried. The window that now opens shows which chapters' versions
      would go, and Cancel changes nothing, but it does not say there were two. Recommended: add the subproject's name, and the
      date the draft was made where two are alike, to the words in that list, in LF.25, which works on drafts. No new button.
      *Built on 24 Dec in LF.25 (round 30), on the planner's reading of a small choice (the writer has not answered it).*
- [ ] **LF.23b (a): exporting a chapter whose version file is missing.** The chapter says so when you open it. Export, and
      Read aloud over several chapters, use the words shown (an earlier version's) and say nothing. Read in the code, not
      tried. Recommended: a small piece after this pass, in which Export names such chapters in the window it already shows,
      before it writes the file. Until then, the box on opening the chapter is the only warning.
- [ ] **LF.24 (a): in Light, a coloured button that cannot be pressed looks as if it can.** In the new window, a chapter whose
      subproject has gone cannot be put back: the button is off and the line above it says why, but in Light the button is only a little
      paler. The same is true of every coloured main button in Light; Nocturne's goes grey. Older than this piece; seen in the
      pictures. Recommended: give it Light's own grey in LF.28, which already works on Light's colours. No button would move.
      *Built on 24 Dec in LF.28 (round 33), on the planner's reading of your standing rule "make sure everything is visible" (the writer has not answered it). A button that can be pressed looks as it did.*
- [ ] **LF.25 (a): which other things should be kept when you delete them?** Chapters, drafts and subprojects can be put back. These still go
      for good: a single version, a checkpoint, a picture, a Studio card or clip, a character, a place or other entry in World, plot events,
      annotations, Planner notes, Feedback's cards, sources, chats and voice ratings. Nearly all ask first. The full list, with where each goes,
      is in [brief 416](pieces/416-LF.25-a-dropped-subproject-and-a-dropped-draft-can-be-put-back.md)'s Outcome. Recommended: leave them; a checkpoint taken before brings back
      what is in the project's folder (one of the writing only leaves out the Studio's recordings and clips). If you want one kept, start with
      single versions, because they are your words, then characters and World's entries.
- [ ] **LF.27 (a): should what you say in Chat be sent at once?** It is sent as soon as you pause, before you can read what was heard, to the
      model you chose for Chat, which may be an online one. That is how the app was written, so it was not changed. Where sending would
      lose or replace your words, they already wait in Chat's box. Recommended: let them always wait there, and you click Send.
- [ ] **LF.27 (b): "write" followed by a comma.** A speech engine may hear "Write, the pier was empty." Only "write" and a space counts, so that
      goes to Chat and is sent. Read in the code, not tried with a real voice. Recommended: take "write" with a comma, a colon or a full stop
      after it as "write", and add a space before the words when the cursor is just after a letter.
- [ ] **LF.27 (c): your voice goes to Google when no speech engine is on the computer.** With Settings ▸ Voice & Audio at "Auto-detect best
      available", the app uses Whisper or Moonshine if one is installed, and Google's online service if not. In this project's `venv` neither
      is, and nothing on the screen says so when you click 🎤. Recommended: install `faster-whisper` before you dictate anything private (Settings names
      it), and a small piece in which Auto-detect asks once before it uses Google.
      *The writer, 25 Dec: "if no model for speech is present or configured, we should try to see if the computer has speech to
      text. macbooks do." Planned as LF.31: Auto-detect tries Whisper, Moonshine, then the computer's own, and asks before
      Google. On your Mac the computer's own is macOS Dictation, started for you where the cursor is. The other way, asking macOS
      to turn a recording into words inside the app, is left out: macOS closes a program that asks for that permission without
      the wording for it, and neither Python nor Terminal nor VS Code has the wording.*
      *Built on 25 Dec as LF.31 (round 36); not yet tried with a real voice.*
- [ ] **LF.28 (a): the other tick boxes, in Light.** The boxes in a list are now the theme's. A tick box on its own, such as "All" above the list in
      Bring in…, and the round choices are still drawn by the computer: in the test pictures a square with a pale edge (1.9 to 1) and a black
      tick, so the two kinds differ in one window. LF.14 (a) left them so. Recommended: give them the list's look in a small piece after this pass, if by
      "we should keep the theme we chose" you meant every tick box.
- [ ] **LF.28 (b): a partly ticked row, in Nocturne.** In Bring in… and Make a video series, a chapter with only some of its cards ticked shows an
      empty box in Nocturne, as if none were. Since LF.20. In Light it now has a dash. Recommended: the same dash in Nocturne, one rule, with (a) or
      before LF.30.
- [ ] **LF.30 (a): the tool that picks tests can leave out a file it says it never leaves out.** `scripts/tests_for.py` promises that
      the files about opening, saving, older projects and the window always run. When a changed file is used by every test, as in round
      35, its limit of 450 files cut one of them, `test_window_start.py`; the round ran it by hand, and it passed. Recommended: a small
      mend of the tool, with a test, before the next round. Nothing of the app changes.
      *The writer, 25 Dec: "ill take the recommendations." Planned as LF.32.*
      *Built on 25 Dec as LF.32 (round 37): all six are kept, with a test that failed before; its first use in a round is LF.35.*
- [ ] **LF.31 (a): asking before Google.** Built: under Auto-detect, with no engine and no dictation of the computer's own, the app asks before it uses Google. "Use
      Google" is remembered; Cancel is asked again the next time. If you chose the computer's own dictation in Settings and it does not start, you are asked every
      time. There is no switch in Settings to take back a yes; choosing another engine there does it. Recommended: keep it so.
      *The planner told the writer on 25 Dec: "I recommend keeping the question and adding the switch in a small piece." The
      writer: "ill take the recommendations." The question stays; the switch is planned as LF.33.*
      *Built on 25 Dec as LF.33 (round 38): the box is under "Engine:" in Settings ▸ Voice & Audio; not yet seen in the running app.*
- [ ] **LF.31 (b): Windows and Linux.** Windows has voice typing of its own (the Windows key with H), which the app could start for the writer. It cannot be tried on
      this Mac, so nothing was built: on those computers, with no engine installed, the app asks about Google. Recommended: a small piece when a Windows machine is to hand.
      *The writer, 25 Dec: "ill take the recommendations." Nothing is planned until a Windows machine is to hand.*
- [ ] **LF.31 (c): what only the running app can show.** Built: 🎤 keeps its usual look, since the app cannot know when macOS stops listening, and a second click asks macOS to
      start again. Please say, after trying section 1: do the words arrive in the chapter and in Chat's box; what does a second click do; do your words
      take the place of a selected word; does saying "new line" in Chat's box send the message; does macOS say anything when Dictation is off? Recommended: leave
      it as built until you have tried it, then mend what is wrong in one small piece.
- [ ] **LF.34 (a): a folder in `_deleted` that the app cannot place.** One with no date in its name, or not named and filled just as the app does it. Built: it is kept, and is not shown as due; if it is listed, its row says
      "kept until you remove it". Recommended: leave it so; remove it by hand if you wish.
- [ ] **LF.34 (b): another writer's older project.** The first opening erases their old deleted things, and they were never told of 14 days. Built: nothing is said. Recommended: as built while you are the only one who uses the app;
      before it is given to others, one line, shown once, when old things are about to go.
- [ ] **TK (a): try the Mac's dictation first.** Nobody has seen it in the app: a session never starts the app. Section 1, under LF.31, has
      the steps (a new empty chapter; Settings ▸ Voice & Audio at "Auto-detect best available"). Five things to tell: do the words arrive in the
      chapter and in Chat's box; what does a second click on 🎤 do; do spoken words take the place of selected words; does saying "new line" in
      Chat's box send the message; what does macOS say when Dictation is off. Part 1 of the plan is right whichever way these go; Part 2 waits
      for them. Recommended: try it before saying "build".
- [ ] **TK (b): the computer's own first, even when Whisper is installed.** You said "USE the device speech to text where possible." Under
      Auto-detect the computer's own would come before Whisper and Moonshine; choosing Whisper in Settings still uses Whisper. Recommended: yes.
- [ ] **TK (c): where "Dictate" lives on Write.** In Insert ▾, as "Dictate", with a shortcut (recommended: nothing is added to the line itself).
      Or a 🎤 on the line itself: easier to find, and one more thing on the line.
- [ ] **TK (d): Chat's 🎤 always fills Chat's box.** Since LF.31 a click on Chat's 🎤 with the cursor in the chapter dictates into the chapter.
      After TK.2 it would always go to Chat's box, and Dictate (TK.3) is the way to write. Recommended: yes.
- [ ] **TK (e): what you say waits in Chat's box until you press Enter or click Send.** Today it is sent as soon as you pause, to the model
      you chose, which may be online, before you can read what was heard. Recommended: it waits (this was LF.27 (a)). In Talk (Part 2) a tick,
      "Send when I stop speaking", off until you tick it.
- [ ] **TK (f): auto-correct starts off.** It changes your words, so the plan has it off until you tick "Correct plain slips as I type" in
      Settings ▸ Writing Analysis. It never touches a word the project knows, a capitalised word in mid-sentence, a British or older form the
      book accepts, or a word you have put back. Recommended: off at first, in the chapter and in Chat's box under one switch. Say "on" if you
      want it on from the start, or "Chat's box only".
- [ ] **TK (g): the new things on screen.** One entry in Insert ▾ (Dictate); two entries in Chat's More ▾ (Read replies aloud; Talk); one tick
      box in Settings ▸ Writing Analysis (Correct plain slips as I type); one line under Chat's box that is there only while it listens; Send
      reads "Stop" while a reply arrives. No new screen, tab or button on a line. Recommended: agree to these, and to no others without asking.
- [ ] **TK (h): a reply is read by the computer's own voice only.** Never an online voice, whatever Read aloud is set to, because a reply may
      hold your words. Recommended: yes.
- [ ] **TK (i): what Chat may do without a click.** With no model, "open Characters" or "next" is done at once; anything that changes,
      deletes, replaces, exports or runs a model is offered as a link. A spoken "yes" (Part 2) is taken only for a change Undo takes back; a
      delete or a replace always needs a click. Recommended: yes.
- [ ] **TK (j): may TK's test round copy your two projects from the stick again?** Part 6's round did not touch it, on your word, and checked
      copies from 24 December that are in a scratch folder a restart can clear. Recommended: yes, reading only, as every round before Part 6
      did; or say "no" and the round uses invented projects when the scratch copies are gone.
- [ ] **TK (k): the branch.** Recommended: stay on `look_and_feel_v5`, as you said for pass 5.
- [ ] **TK (l): hands-free on the Mac's own recogniser (TK.14).** The Mac's Dictation types for you; it does not tell the app when you have
      stopped, so Talk may need you to press Enter. Apple's recogniser would tell the app, but only a program with the permission wording may
      ask for it, so it needs a small helper app, and you at the keyboard the first time for macOS's two questions. Recommended: decide after
      the trial; not needed if pressing Enter is no trouble.
- [ ] **TK (m): a model that cannot send its reply bit by bit.** Its reply arrives whole, as now, and Chat does not pretend. Recommended: yes.

## 4. For every piece from here on

- [ ] Read the brief. Change anything you disagree with and write it under
      *Review notes* in the brief.
- [ ] A fresh session: "Do LF.n." It reads CLAUDE.md, the README's *How to
      work through this plan*, `write_made_plain.md` whole, then the brief.
- [ ] The session ends with its files compiling, the `ALWAYS` tests and its
      own tests passing, the harness clean for its screens, its Outcome
      written, and nothing staged.
- [ ] Try it. Commit when you are happy.

## 5. The pieces, in order

**Part 1. The small fixes**

- [x] [LF.1](pieces/388-LF.1-the-pickers-in-light-draw-their-arrow.md) The pickers in Light draw their arrow (S): built, round 1; tested in LF.10, round 14
- [x] [LF.2](pieces/389-LF.2-the-panels-tab-names-can-be-read.md) The panel's tab names can be read (S): built, round 2; tested in LF.10, round 14
- [x] [LF.3](pieces/390-LF.3-the-panel-fits-at-its-narrowest.md) The panel fits at its narrowest (S–M): built, round 3; tested in LF.10, round 14
- [x] [LF.4](pieces/391-LF.4-the-planner-says-what-to-do-when-it-is-empty.md) The Planner says what to do when it is empty (S): built, round 4; tested in LF.10, round 14

**Break: you read Part 2 of the plan and answer its questions.**

**Part 2. The larger changes**

- [x] [LF.5](pieces/392-LF.5-feedback-one-way-in.md) Feedback: one way in (M–L): built, round 5; tested in LF.10, round 14
- [x] [LF.6](pieces/393-LF.6-the-line-one-home-each.md) The line above the page: one home each (M; needs LF.5): built, round 6; tested in LF.10, round 14
- [x] [LF.7](pieces/394-LF.7-the-planner-made-plain.md) The Planner made plain (M): built, round 7; tested in LF.10, round 14
- [x] [LF.8](pieces/395-LF.8-chats-head-and-the-words-left-over.md) Chat's head, and the words left over (S–M): built, round 8; tested in LF.10, round 14
- [x] [LF.8b](pieces/398-LF.8b-everything-on-write-can-be-seen.md) Everything on Write can be seen (M; after LF.8): built, round 9; tested in LF.10, round 14
- [x] [LF.8c](pieces/399-LF.8c-three-older-faults-mended.md) Three older faults mended (S–M; after LF.8b): built, round 10; tested in LF.10, round 14
- [x] [LF.8d](pieces/400-LF.8d-chats-drafting-keeps-the-words.md) Chat's drafting keeps the words (S; after LF.9, before LF.10): built, round 12; tested in LF.10, round 14
- [x] [LF.8e](pieces/401-LF.8e-a-saved-draft-never-touches-the-main-folders.md) A saved draft never touches the main chapters' folders (S; after LF.8d, before LF.10): built, round 13; tested in LF.10, round 14

**The end**

- [x] [LF.9](pieces/396-LF.9-a-first-time-walk.md) A first-time walk (S): built, round 11; tested in LF.10, round 14
- [x] [LF.10](pieces/397-LF.10-the-test-round.md) The test round, and a copy to write with (M): run, round 14; 11,794 passed and 1 mended, then 7,751 passed, none failed; the screens clean in both themes

**Part 3. After the test round** (planned 24 Dec: "finish the rest")

- [x] [LF.11](pieces/402-LF.11-a-folder-the-disk-will-not-move-is-kept.md) A folder the disk will not move is kept (S): built, round 15; tested in LF.16, round 20
- [x] [LF.12](pieces/403-LF.12-the-panel-stays-open-when-a-chapter-is-chosen.md) The panel stays open when a chapter is chosen (S): built, round 16; tested in LF.16, round 20
- [x] [LF.13](pieces/404-LF.13-three-small-things-left-over.md) Three small things left over (S): built, round 17; tested in LF.16, round 20
- [x] [LF.14](pieces/405-LF.14-light-can-be-read-on-every-screen.md) Light can be read on every screen (M): built, round 18; tested in LF.16, round 20
- [x] [LF.15](pieces/406-LF.15-the-tests-keep-one-application.md) The tests keep one application (S–M): built, round 19; tested in LF.16, round 20
- [x] [LF.16](pieces/407-LF.16-the-second-test-round-and-the-full-suite.md) The second test round, the full suite, and the copy made again (M): run, round 20; the full suite, 12,358 passed, none failed; the screens clean in both themes

**Part 4. After the second test round** (planned 24 Dec: "ill take all recommendations")

- [x] [LF.17](pieces/408-LF.17-a-deleted-chapter-is-kept-and-three-rarer-faults.md) A deleted chapter is kept, and three rarer faults (S–M): built, round 21; tested in LF.21, round 25
- [x] [LF.18](pieces/409-LF.18-a-dropped-drafts-versions-go-home.md) A dropped draft's versions go to the chapter they came from (S): built, round 22; tested in LF.21, round 25
- [x] [LF.19](pieces/410-LF.19-read-aloud-says-when-a-voice-fails.md) Read aloud says when a voice fails (S): built, round 23; tested in LF.21, round 25
- [x] [LF.20](pieces/411-LF.20-nocturne-can-be-read-on-every-screen.md) Nocturne can be read on every screen (M): built, round 24; tested in LF.21, round 25
- [x] [LF.21](pieces/412-LF.21-the-third-test-round.md) The third test round, and the copy made again (M): run, round 25; 11,849 passed and 2 mended, then 75 passed, none failed; the screens clean in both themes

**Part 5. What was deleted comes back, and five mends** (planned 24 Dec: "ensure we can recover from deleted")

- [x] [LF.22](pieces/413-LF.22-a-new-draft-keeps-each-versions-own-words.md) A new draft keeps each version's own words (S): built, round 26; tested in LF.30, round 35
- [x] [LF.23](pieces/414-LF.23-manage-drafts-asks-as-drop-draft-does.md) Manage Drafts asks as Drop Draft does (S): built, round 27; tested in LF.30, round 35
- [x] [LF.23b](pieces/422-LF.23b-a-chapter-whose-version-file-is-gone-says-so.md) A chapter whose version file is gone says so (S): built, round 28; tested in LF.30, round 35
- [x] [LF.24](pieces/415-LF.24-a-deleted-chapter-can-be-put-back.md) A deleted chapter can be put back (M): built, round 29; tested in LF.30, round 35
- [x] [LF.25](pieces/416-LF.25-a-dropped-subproject-and-a-dropped-draft-can-be-put-back.md) A dropped subproject and a dropped draft can be put back (M): built, round 30; tested in LF.30, round 35
- [x] [LF.26](pieces/417-LF.26-what-was-deleted-is-erased-after-14-days.md) What was deleted is erased after 14 days (S): built, round 31; tested in LF.30, round 35
- [x] [LF.27](pieces/418-LF.27-voice-input-writes-what-you-say.md) Voice input writes what you say (S): built, round 32; tested in LF.30, round 35
- [x] [LF.28](pieces/419-LF.28-lights-tick-boxes-in-the-themes-colours.md) Light's tick boxes in the theme's colours (S): built, round 33; tested in LF.30, round 35
- [x] [LF.29](pieces/420-LF.29-each-test-process-has-a-home-of-its-own.md) Each test process has a home of its own (S): built, round 34; tested in LF.30, round 35
- [x] [LF.30](pieces/421-LF.30-the-fourth-test-round.md) The fourth test round, and the copy made again (M; with the picker, after everything is built): run, round 35; 11,919 passed and 1 mended, then 91 passed, none failed; the screens clean in both themes

**Part 6. Speech with no engine** (planned 25 Dec: "we should try to see if the computer has speech to text")

- [x] [LF.31](pieces/423-LF.31-with-no-speech-engine-the-computers-own-dictation.md) With no speech engine, the computer's own dictation (S–M): built, round 36; tested in LF.35, round 40
- [x] [LF.32](pieces/424-LF.32-the-picker-never-cuts-the-files-it-always-runs.md) The picker never cuts the files it always runs (S): built, round 37; tested in LF.35, round 40
- [x] [LF.33](pieces/425-LF.33-a-switch-for-google-in-voice-and-audio.md) A switch for Google in Voice & Audio (S): built, round 38; tested in LF.35, round 40
- [x] [LF.34](pieces/426-LF.34-old-things-in-deleted-are-erased-too.md) Old things in `_deleted` are erased too (S): built, round 39; tested in LF.35, round 40
- [x] [LF.35](pieces/427-LF.35-the-fifth-test-round.md) The fifth test round, and the copy made again (M; with the picker; the drive is not touched): run, round 40; 9,972 passed, none failed; the screens clean in both themes

**Phase TK. Talk to it, and write by voice** (planned 25 Dec: "plan this. DO NOT code it."; not built until you say so)

- [ ] [TK.1](pieces/428-TK.1-the-computers-own-first.md) The computer's own first, and 🎤 says which is listening (S)
- [ ] [TK.2](pieces/429-TK.2-chats-microphone-made-plain.md) Chat's 🎤 made plain (S–M)
- [ ] [TK.3](pieces/430-TK.3-dictate-in-the-chapter.md) Dictate in the chapter (M)
- [ ] [TK.4](pieces/431-TK.4-dictated-words-tidied-not-changed.md) Dictated words tidied, not changed (S)
- [ ] [TK.5](pieces/432-TK.5-correct-plain-slips-as-i-type.md) Correct plain slips as I type (M)
- [ ] [TK.6](pieces/433-TK.6-names-heard-right.md) Names heard right (S–M)
- [ ] [TK.7](pieces/434-TK.7-a-reply-as-it-is-written.md) A reply as it is written (M–L)
- [ ] [TK.8](pieces/435-TK.8-chat-does-what-you-name.md) Chat does what you name, with no model (M)
- [ ] [TK.9](pieces/436-TK.9-chat-reads-its-reply-aloud.md) Chat reads its reply aloud, if you tick it (S–M)
- [ ] TK.10 Talk
- [ ] TK.11 Answers that sound like talk (S–M; prompts, measured)
- [ ] TK.12 A first-time walk for voice (S)
- [ ] TK.13 The test round, and a copy to write with (M)
- [ ] TK.14 The Mac's own recogniser heard by the app (M–L; only if wanted)
- [ ] TK.15 Windows voice typing started for the writer (S; LF.31 (b))

## 6. Finished when

- Every piece above is `[x]`.
- LF.10's round is clean and `last_test_round.txt` is touched.
- Part 3: LF.16's round, with the full suite, is clean, and the copy is made again.
- Part 4: LF.21's round is clean, and the copy is made again.
- Part 5: LF.30's round is clean, and the copy is made again.
- Part 6: LF.35's round is clean, and the copy is made again.
- Phase TK is not part of "finished" until you say it is to be built.
- There is a copy of the app with the pass in it, and you have written
  with it.
