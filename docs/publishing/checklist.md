# Checklist: how to proceed from here

Written 24 November 2026. It covers what is built and waiting for you, the
decisions that block later work, and the order of the remaining pieces. The
plan, rules and tracker are in [README.md](README.md); this file is only the
order of work. Tick items here as you go.

**Keeping this file current.** Every session that does a piece updates this
file before it stops (the README's *How to work through this plan*, step 3,
and each brief's *When you finish* say the same):

- tick the piece in section 5;
- add to section 1 what the writer should try, as tick boxes under a heading
  with the piece's number;
- add to section 3 any decision it needs;
- correct "Where things stand" below.

The writer ticks sections 1 to 3. A session never ticks those for them.

**Where things stand** (27 November): everything up to and including
H.1, D.4, D.5, P.2b, 4.3 and the chapter's prose profile is **committed**
(d0d347e and 58226e9, after 0733233). **Built since, not committed:**

- **Round 1.** P.6 (LanguageTool's n-gram data, installed, Download /
  Remove in Settings ▸ Language: harder confused words caught 13% → 38%,
  no new false alarms; and a fix: the LanguageTool server now stops when
  the app, a script or a test run ends). P.8 (character analysis: "Across
  the book" on each character, and a scan in the Critique's Character
  check). V.1 (a voice fingerprint on every rating). V.2 (voice groups,
  thresholds calibrated on 64 published books: Born in Blood and Teller
  County form two groups; Tempest has too few ratings yet).
- **Round 2.** V.3 (the model names each new or merged group in the
  background; untried with a real model). V.4 (rewrites learn from rated
  examples in the passage's voice group; "keep this project's ratings to
  itself"). V.5 (managing the groups: Training Studio ▸ Browse rows ▸
  "rated rewrites, by voice"). 6.1 (Read Aloud ▾ → Listen and mark: M
  marks a sentence). 6.2 (marks become 👂 notes and Next-fix cards).
- **Round 3.** D.9's second session (67 more "nothing to do" boxes now a
  status-bar line; 116 in all). D.8's second session (one coloured main
  button and the kit's colours on Plot, Characters, World, Visuals, Video
  Studio, Publishing, Drafts and Print). 0.3's screen check (the safety
  check also opens every screen on a copy, saves it from the window and
  compares). The D.2a design for the One Improve window (reviewed 25
  November: decision 16).
- **Two fixes you asked for** (25 November): Listen and mark reads only
  the highlighted text (the whole chapter when nothing is highlighted);
  pause no longer stutters (the player is stopped and resumed from the
  place, a quarter-second back).
- **D.2b** (25 November): the One Improve window. Suggestions and Overly
  descriptive? open one window with tabs 💡 Suggestions · 📝 Critique ·
  🔍 Expand; the old windows are one tick away (Settings ▸ Features ▸
  Improve window, ticked by default). The right-click is counted 7 / 11
  (was 9 / 13), as decision 16 says; the baseline was lowered to match.
- **D.2c** (26 November): Rephrase joins as the third tab (✨ Rephrase,
  Ctrl+3). Ctrl+R, ✨, the right-click, a style flag's ✨ Rewrite with AI
  and the draft window's Rephrase open the Improve window on it; its 25
  options sit behind ▸ Change options; no "Discard your edit?". Rating
  rows are the same as the old window's (tested column by column). The
  old Rephrase window is behind the same switch. Every D.2 piece is done.
- **8.1a** (26 November): the job-queue design is written (no code) and
  reviewed: its eight questions answered as recommended (decision 17).
- **4.2** (26 November): **dropped at its gate.** The voice measure tells a
  different human author apart (74% of chapters) but not a model's
  rewrites of your own passages (0 of 14 sets caught; they move it about
  0.25, your own chapters differ by up to 0.6). Nothing built; the proof
  is `scripts/voice_drift_gate.py` and the numbers are in the brief's
  *Outcome*. You agreed to drop it (section 3).
- **9.3** (26 November): the submission package, in Publish ▸ Publishing
  (the list's first entry, 📦 Submission package): synopsis, query letter,
  blurb, and readers and comps with where the book sits. Filled in from the
  story without a model; drafts in your voice with one (untried with a real
  model). Drafts kept in `<project>.submission.json` beside the project,
  earlier versions kept. Its four questions are answered (section 3).
- **A fix** (26 November): Expand (Overly descriptive?) showed nothing until
  the model had answered, after the whole Suggestions run when that ran
  first. The word scan (no model, milliseconds) now shows at once, and the
  AI's review takes its place when it comes.
- **Your section 3 answers** (26 November): every open question answered
  (the recommendations, with your changes: retire the old screens only
  once everything is checked; the shared-folder warning should exist).
  The agreed figures are in `screens_baseline.json`.
- **Round 6** (26 November): three small pieces from those answers.
  The grammar check's results no longer reach an editor that is being
  torn down (the abort seen only in tests). Rephrase ratings carry the
  style of the option you rated, and "Auto-detect from text" is back in
  the character-voice list. Save As warns when the folder already holds
  another project and offers a new subfolder.
- **D.10, your request** (26 November, round 7): **built.** One tree in
  the Write screen's left panel holds the main manuscript and every novella
  with their chapters, always shown. Chapters move by drag-and-drop or
  right-click ▸ Move to ▸ (main → novella, between novellas, and back),
  with Undo. The top row of manuscript tabs and Novellas ▾ are gone, one
  switch away (Settings ▸ Features ▸ Manuscript tree). The Write screen
  went from 19 buttons and 29 menu items to 18 and 28; the baseline was
  lowered to match. Its section 3 items are answered.
- **Other formats: planned** (26 November, your request; README decision
  18). The app is to work for video story scripts, podcasts, editorial
  series and journalism as well as novels, keeping every story feature.
  A new phase, **F**, of sixteen pieces is written
  (`pieces/70-…` to `pieces/85-…`) and starts after the final sweep; F.0 is
  a design for your review. The sweep briefs (U.3a, U.3b, 9.1) and rule 11
  have notes so the remaining work does not make it harder. Your answers
  are recorded in section 3, "Other formats".
- **Round 8** (26 November): **U.3a** (the fit-and-scroll sweep of the
  screens used most) is built. Write, the side panel (Companion, Planner,
  Feedback), the Critique in its own window, the stage chooser, the
  manuscript tree and Settings now fit at 1024 × 600 and at 150%. The side
  panel needed 1,094 px and now needs 713: the line under the text no
  longer refuses to shrink. "Add Hierarch" reads "Add Hierarchy". No count
  rose. Left for U.3b: Video Studio (1,407 px wide), which keeps the main
  window from fitting, and World's height. **F.0** (the other-formats
  design) is written and reviewed: its seven questions, the Studio-card
  bug and U.3a's two things were answered on 26 November (section 3).

- **Round 9** (26 November): **the Studio cards fix** (a moved chapter's
  cards, decks and chosen chapter follow its new id after a clash; Undo
  puts them back) and **U.3b** (the fit-and-scroll sweep of the remaining
  screens). The whole main window, Write included, fits 1024 × 600 again:
  Video Studio needed 1,407 px and now 216; the main window 1,415 × 641,
  now 508 × 472; World 677 × 545, now 401 × 170. All 58 screens the
  harness draws pass at all four sizes. Narrow rows now shorten, then wrap
  (your rule): 💡 Fix, ✓ Beat, ✕ in the Companion; ⭐ Best and Save on the
  rating bar; 🎤 Slides, 📑 Export, ✨ Refine in the Studio; ➕ Add in World.
  No count rose. About 80 windows the harness cannot open yet (the Studio's
  editors, the Training Studio's run dialogs) are listed in U.3b's Outcome.

- **Round 10** (26 November): **D.11, the old screens retired** (your
  answer: the four groups work). Gone: the ten-tab mode and Settings ▸ Main
  tabs; the two old analysis windows and "Show in a window (old)"; the old
  Rephrase, Suggestions and Overly descriptive? paths and Settings ▸
  Features ▸ Improve window; the manuscript tab row, Novellas ▾ and
  Settings ▸ Features ▸ Manuscript tree. Every action has a home (the
  capability checklist is in D.11's Outcome). "Move main chapters into
  this novella" now goes through D.10's move: renamed in place, with Undo.
  Your stored settings stay in the file, unread. No count rose; about 1,170
  lines fewer. Then the model queue started (the V.4 real trial, then 7.2).

- **Round 11** (26–27 November): **the model queue** (the app closed, the
  on-device Gemma model, one job at a time; resumed once after the session
  stopped). **V.4's real trial:** 16 of your rated passages, 2 rewrites
  each, with today's examples and with V.4's. Examples in the passage's own
  voice rose from 66% to 83%; voice fit 0.912 → 0.919, which is within
  chance (better 6, same 5, worse 5): V.4 does no harm and does what it was
  built for, but a real gain would need about 100 pairs or your own blind
  ratings. **7.2 built:** tension rated twice per chapter agreed 25 of 25
  (bar: 90% within one point and kappa 0.6), so the Critique's scene
  outline now shows the model's scenes (who, what happens, what it is for)
  and "Tension N of 5: why", and the chart's tension line is joined up. A
  fix to 8.2's outline reader came with it (the model sometimes returned
  the prompt's field names as a fake scene).

- **Round 12** (27 November): **7.2 on Cydonia** (fails the bar on
  readable answers; Gemma passes; section 3) and **7.4, scene markers kept
  beside the text**: right-click a paragraph ▸ More ▸ 📝 Note or scene
  break ▸ Scene break here; a dashed line in the margin; "Use the model's
  scenes" in the Critique's Scene outline; ✕ and Undo; markers follow edits
  and moves; the outline, tension and chart use them; export unchanged
  unless you tick "Mark scene breaks". Your text and its saved files are
  never touched. Then the tension follow-ups started (the app closed).

- **Round 13** (27 November): **the tension follow-ups.** An unreadable
  tension answer is remembered (with the chapter's text, markers, model and
  prompt), so that model isn't asked again until one of them changes. A
  firmer prompt: **Cydonia now passes** (readable 29% → 100%; kappa 0.85 at
  the app's setting), and Gemma still does (kappa 1.00). Gemma is steadier,
  uses more of the scale and is about 6× faster (about 11 s a chapter
  against 70 s); Cydonia reads scenes more finely. The outlines did not
  change. Choose the Critique's model in Settings (section 3).

- **Round 14** (27 November): **D.12, your three answers to D.11.** The
  old Suggestions and Overly descriptive? windows are deleted (no way in
  since D.11; their tests now check the Improve window); one more
  never-reachable window, the Studio's chapter-deck editor, is kept for you
  to decide (section 3). "Turn main manuscript into a novella…" now moves
  by renaming, with Undo, like "Move main chapters into this novella", and
  both questions say what Undo covers and what it does not. Two saves in
  one second now keep two saved copies of a chapter (a `_2` name). A list
  of other actions with no undo and no warning is in D.12's Outcome.

- **Round 15** (27 November): **D.13, Write's ribbon.** Home · Review ·
  Insert · Draft over one row; the top row and the Chapter Title row are
  gone (Total is on the bottom row beside Words; the draft controls are on
  Draft; Analyze ▾ is on Review), so the text has 95 px more at 1024 × 600.
  Chapters are renamed in the tree: double-click, F2 or right-click ▸
  Rename…, with Undo. Every shortcut works whichever tab shows; the Write
  menu and right-click are unchanged. Visible buttons 18 → 11.

- **Round 15b** (27 November): **the query letter addressed to your
  agent** (9.3 addendum, your answer 4 of 26 Nov). On the Query letter, a
  **To** list beside the document picker chooses an agent from your list:
  the letter then says "Dear <name>," and has one line from what the list
  holds (agency, and what they represent from a "Represents: …" line in
  their Notes). "No agent chosen" gives today's letter back. **Compose
  Email to Agent** now works: it addresses the letter to that agent and
  opens a draft in your mail program (their address in To, the letter as
  the body). Nothing is ever sent. A letter you have edited is never
  refilled: you are asked before its greeting alone changes, and the old
  text is kept in Earlier versions. No model needed; screen counts
  unchanged.

- **Round 16** (27 November): **D.14, Undo and warnings** (your answers to
  D.12). Undo after "Turn main manuscript into a novella…" also removes
  the novella while it is still empty. The last move stays on the tree's
  right-click ("Undo the last move (…)") until you next save the project
  yourself; the autosaves don't end it. The Studio deletes an action's
  images only when its window closes, and never a picture used elsewhere.
  A checkpoint restore unpacks beside the project, then swaps, so a failed
  restore really leaves it unchanged. Plot's Remove tension / theme and
  Consistency's hint say what is true. Every delete D.12 listed now asks
  one plain question ("… This can't be undone.", Cancel the default).
  Screen counts unchanged.

- **Round 16b** (27 November): **D.13b, the ribbon polished, and 7.4's two
  export answers.** The tab names are legible (body-text size, room round
  them, the chosen one bold and underlined, a hover tint, a focus ring) and
  wrap under "◂ Chapters" on a narrow Write instead of scrolling. Every
  control has an icon and words (✨ Improve, 🎬 Scene break here, ◂
  Chapters) and hover text that leads with its name, then its shortcut,
  then what it does; screen readers get the same. The renames: this
  chapter's "📄 Draft ▾" is **📄 Chapter ▾** (the "This chapter:" label is
  gone) and the manuscript's "Drafts ▾" is **📚 Manuscript ▾**; same menus,
  same entries. **Publisher Ready** now always puts a centred "#" at the
  scenes you marked, and **Export Chapter / Book** remembers your "Mark
  scene breaks" tick per project. The text has 5 px less than after D.13
  (still 90 px more than before D.13 at 1024 × 600); no count rose.
  Your answers the same day: the three old "Drafts ▾" messages now say
  "📚 Manuscript ▾ ▸ …" (a one-off wording change in `manuscript_editor.py`,
  as you allowed); Read Aloud's 🗣 is now 🔊, the same height as the rest;
  no group captions. Also fixed: a ribbon test that failed in about half
  of full runs. In a long session PyQt could hand back an old wrapper
  for a toolbar entry, so the font box sometimes stayed on the hidden old
  toolbar; the ribbon now asks the toolbar which widget each entry holds
  (`write_ribbon._placed_widget`). This could have happened in the app.

- **Round 17** (27 November): **D.13c, "Where you left off" on the
  ribbon, one Feedback tab, whole tab names.** The "Where you left off"
  line moved from above the text to the right end of the ribbon's tab-names
  row, on every tab (shortened with "…" only when there is no room; hover
  shows it all): the text gains 36 px when the line shows. **Details** now
  opens the whole side panel on the Companion with "Where you left off"
  open and at the top: before, if that section had ever been closed (or the
  Companion was scrolled down), Details showed only its one header row.
  The **Feedback** tab keeps your feedback and Analyze first, then lists,
  for the open chapter, what the Companion (notes, Reader's eye), the
  Critique (readiness findings, reports) and the Improve window (this
  session, and your saved ratings) said, under three headings that fold,
  each item with Go to and Open in …; read-only, nothing written. **Tab
  names** were cut ("Plan…", "Feedb…") on the Mac because the panel set
  their size on the tab but not the tab bar, which Qt measures with; the bar
  now has the same font, so names shorten only when the panel is really too
  narrow (also the main window's AI Assistant / Chapter Outline tabs and
  the AI debug panel). Feedback's count rose as you asked (sections 0 → 3,
  buttons 3 → 6: the headings); nothing else rose.

- **Round 17b** (27 November): **your follow-up to D.13c.** The blue
  "Where you left off" line is gone; **Details** is now an entry after
  Draft on the ribbon's tab row (it opens and closes the whole side panel
  on the Companion, at Where you left off, and is underlined while that
  shows). The left-off words are still the Companion's first section.
  Write's visible buttons 11 → 12 (Details), noted in
  `screens_baseline.json` as your request.

- **Round 18** (27 November): **D.14b, novella Undo and Improve notes
  kept.** Undo after a move that made a novella now removes it only when
  it holds nothing of its own: no chapters, drafts, files in its folder,
  nothing saved for it beside the project (readiness results, route,
  editorial letter, submission drafts, Critique reports, Improve notes …)
  and no name or description changed since; otherwise it is kept and the
  status bar says why ("kept: it has submission drafts"). Worldbuilding,
  characters and plot are shared by the whole project, so nothing there
  belongs to a novella. The Improve window's critiques and versions are
  kept per project (`<project>.improve_notes.json`, newest 200 windows per
  chapter), shown in the Feedback tab while their passage is in the
  chapter, each with **Dismiss** (hidden, kept in the file); they follow a
  moved chapter and Undo puts them back. No count rose.

- **Round 18b** (27 November): **your answers to D.14b.** Undo now keeps a
  novella only for what you made in it (chapters, drafts, a changed name
  or description, files in its folder, a publishing route, scene markers,
  submission drafts); results the app worked out (readiness checks, the
  editorial letter, the voice reading, Improve notes, Critique reports) no
  longer keep it, and stay in their files. `src/data/novella_content.py`
  and its test.

- **Round 19** (27 November): **U.3b's second session, the windows that
  open on something.** The screen harness now opens 112 more windows on
  samples built in a scratch folder (no model, no network): the Video
  Studio's editors, the Training Studio's dialogs, the Model Hub's test
  history, Write's tools, Plot's and World's editors. About 60 did not
  fit 1024 × 600 or 150 % (the slide editor opened 1,100 × 680, the
  corpus library needed 1,172 px, the AI package import 1,306 px, many
  Training Studio dialogs 640–740 px high); all fit now, buttons visible,
  long hints wrapping, button rows wrapping with shorter words first.
  Nothing a window does changed; no count rose (the new windows joined
  `screens_baseline.json` as found). Two new shared parts:
  `ui_kit.wrap_details` and `ui_kit.flow_row`.

- **Round 20** (27 November): **D.8's third session, one look for the
  Training Studio, the Model Hub, the assistant and the Video Studio's
  editors.** Each screen shows one coloured button (the Enter / OK / Save
  one: Add Data, Start Training, Done, Download checked, each dialog's
  run or apply, the assistant's Send, the scene editor's Save); buttons
  that remove or stop stay red; the rest are plain, and every colour in
  those files comes from the palette. The Drafts window's Close no
  longer looks disabled (its five coloured buttons are plain too;
  Snapshot Current Draft is the coloured one). The corpus library's
  download log folds behind a "▸ Download log" heading, folded at first
  only on a short screen and then as you leave it. Same controls, places
  and words; no count rose. New: `src/ui/fold_log.py`; `ui_kit.make_remove`,
  `stay_plain`, `TINTS`.

- **Round 21** (27 November): **the order-dependent test failures, fixed.**
  (1) "wrapped C/C++ object of type Task has been deleted": some test
  files make the QApplication as a local and drop it when the test ends
  (`test_editor_toolbar.py`'s fixture and a dozen single tests). When
  such a file ran first, the application was destroyed after each test,
  taking with it a finished background task still on the background
  list (`background._RUNNING`; its "finished" message was never
  delivered, as no events ran). Any later file that waits on that list
  (`test_scene_marks.py`, `test_companion.py`, `test_heard_notes.py`,
  `test_next_fixes.py`, `test_intentional.py`…) then failed. Smallest
  case: `test_editor_toolbar.py` followed by any of them. Not an app
  bug: the app keeps one QApplication for its whole life (and its
  quit-time wait already skips such tasks). `tests/conftest.py` now
  forgets deleted tasks before and after every test. (2) The pause test
  in `test_tts_pause.py` checked that the player had been let go at the
  instant it ended, racing the playback thread; on a busy machine it
  failed (reproduced under load). It now waits for that, and checks the
  place it plays on from against the times it measured instead of a
  fixed window: as strict as before, stricter on a quiet machine. (3) The
  stale-wrapper lesson from the ribbon: two more type checks on objects
  Qt may have made itself now ask Qt (`inherits`): Return in a one-line
  box in the Improve window (`improve_window.py`), and which window shows
  a message (`notify.py`). Same behaviour; no count changed.

- **Round 22** (27 November): **P.5, the worst checks fixed** (from
  section 2's run with Cydonia). (1) **Spelling reads the book's own
  spelling:** in a new project, British spellings (colour, splendour,
  parlourmaid) pass when the chapter leans British, and older verb forms
  (bloweth, goeth) pass; a stray "colour" in an American chapter is still
  flagged. Your two projects keep American-only spelling; if one spells
  the British way, the Critique says so once with "Accept British
  spellings in this book · Keep marking them". "Dr. Agathon" is no longer
  read as a sentence start, in every project. Q.2 Spelling: 44% → 68% of
  flags right, 4.8 → 1.9 per 1,000 words of clean prose; the miss
  measure's clean passages 4.75 → 1.90 (8.93 → 3.97 on the 27 Nov
  sample); nothing caught before is missed. (2) **The model's
  proofreading** no longer adds commas (optional in fiction) or
  punctuation already in the text ("girl," "know."): 6 of its 8 false
  alarms on the 27 Nov sample; a model rerun confirms it (section 3). (3)
  **The measurement ran without LanguageTool** because the script used it
  only with `--languagetool`; it now uses it when installed, as the app
  does: 305 of 409 caught (75%) against 230 (56%). Nothing hidden; no
  count rose.

- **Round 22b** (27 November): **the model rerun, twice.** P.5's
  proofreading fix holds: with the model, false alarms on clean passages
  fell from 11.9 to 3.97 per 1,000 words (the same as the rules alone).
  The rerun also showed the model clearing right LanguageTool flags (a
  space before a comma; "I is" in narration), because the never-clear
  list knew only the app's own rule names. LanguageTool's names were added
  (`src/ai/readiness_judge.py`: `COMMA_PARENTHESIS_WHITESPACE` and the like
  always; `PERS_PRONOUN_AGREEMENT`, `HE_VERB_AGR`, `NON3PRS_VERB` in
  narration, judged in speech). Second rerun: with the model 16 of 21
  caught, the same as the rules alone (was 14); story contradictions 2 of
  3 (was 1 of 3); structure 3 of 4 (the head-hop still missed). The one
  agreement still missed is very likely in dialogue, where the model judges
  it by design. Model: Cydonia, the app closed, one run at a time.

- **Round 23** (27 November): **9.1, the final sweep**, the last piece
  for novels. Write ▸ Review ▸ ✓ Checks ▾ ▸ **🧹 Final sweep of the
  book…** (or "Start the final sweep" on the scorecard's Whole manuscript
  row, shown when every chapter is at Copyedit or later) checks the book,
  then opens each chapter with copyedit findings in turn, the Companion's
  Next fixes at Copyedit: "Final sweep: chapter 4 of 12, 31 left in the
  book", **Next chapter with copyedit findings →** when one is done. A
  spelling card offers **Fix all N like this…**; after a Fix all, **The
  same in the next chapter (N more)** opens the next chapter with those
  words and shows the list there, for you to confirm. Every change goes
  through the chapter's editor (its own undo); nothing writes a chapter
  file. What the sweep changed is listed in the Critique ▸ Whole
  manuscript ▸ **What the last sweep changed**, each with Go to and Put
  back (kept in `<project>.final_sweep.json`). Stages are never moved. Also
  the two test-only weak spots (round 6): the editor's typing timer has a
  parent, and the one-look test no longer starts LanguageTool or leaves an
  editor half-closed (the rest was round 21's fix). Screen counts
  unchanged (one more entry in ✓ Checks ▾). Phase F (F.1) is next.

- **Round 24** (27 November): **F.1, the project's kind and its words**,
  the first piece of phase F. File ▸ New Project asks for a **Name** and
  a **Kind** (Novel, Video series, Podcast, Editorial series,
  Journalism); Revise ▸ Prose Profile ▸ Project Targets starts with the
  **Kind** row (the list, **A true story**, and **Words** "Episode ·
  Season · Main feed" with **Change…** to rename each word, and Reset).
  For a kind other than Novel the words follow everywhere they are shown
  as built: the tree ("＋ New season…"), every menu and right-click,
  tooltips, message boxes, the status bar, buttons and short labels, the
  Companion's card, the scorecard, the exports' headings, the title bar
  ("Night Shift (Podcast)"), and one line in front of model prompts. A
  Novel looks and behaves exactly as before (only the Kind row is new),
  and its file saves byte for byte the same: the kind is written only
  when it is not Novel (`project_kind`, `project_words`, `true_story` at
  the top of the file, which an older app keeps and ignores). Screen
  counts unchanged.

- **Round 25** (27 November): **F.14, export a compilation or one novella
  on its own.** In a project with novellas, Export ▸ Kindle, Barnes &
  Noble, Publisher Ready and Word Document (and the toolbar's Export)
  open a small box first: **The open manuscript** (chosen at the start:
  the export is exactly as before), **Another on its own**, or **The
  whole project, as a compilation** (tick the manuscripts, change the
  order, give it a title: one title page, a contents page, and a page per
  part with its word and word count, in every format, the EPUB with one
  table of contents). **Call it**: Novel, Novella, Story, Short Story,
  Collection or your own word, with the usual word for the length, kept
  per manuscript; the Publishing tab shows it beside each route ("called
  [Novel]"), which is where a one-manuscript project sets it. File ▸
  Export Chapter / Book has the same choice under Entire book. A project
  without novellas sees nothing new at export time; existing exports are
  byte for byte the same and nothing is stored until you choose. Screen
  counts unchanged (the box has 2 buttons, 4 with the compilation's Move
  up and Move down; it appears only with novellas).

- **Round 26** (27 November): **F.2, checks by kind.** Each kind starts
  with the checks that fit it (one table beside the kinds). **Video
  series and Podcast** keep every story check (a true story too); only
  Pacing for the genre starts off, until F.6 measures pacing in minutes.
  **Editorial series and Journalism** start with the fiction-only checks
  off (overly descriptive, both dialogue checks, point of view, scenes
  that change nothing, plot jumps, characters, subplots, the opening's
  hook, first event, first action and backstory, pacing) and the
  Critique's Pacing, Tension, Plot, Dialog, Canon and Worldbuilding
  reports unticked; spelling, grammar, consistency, repetition, style
  and readability stay on. No new kind is compared with published
  novels. Revise ▸ Prose Profile gains a **Checks** row ("18 of 32 on,
  as Journalism starts", **Change…** opens a tick box per check, and
  Reset) for every kind, so any readiness check can be switched per
  project; an unticked check leaves the Critique, the next fixes and the
  final sweep (its results are kept), and the scorecard's note says how
  many are off. Changing kind keeps every switch you set. A Novel runs
  exactly the checks it ran (same cache keys and history; nothing
  written until you untick one). Screen counts unchanged. House style
  (AP, Chicago) is not offered yet: no check uses it (section 3).

- **Round 26b** (27 November): **a crash fix found while checking F.2.**
  The "a saved file could not be read" notice is kept app-wide; shown over
  a window that had closed, or after the application was gone (shutting
  down), it aborted the whole process. Seen in tests only (one pair of test
  files), but a file set aside while the app closes could have done it.
  The notice now stops when its window closes and never opens a box
  without a live window and application (`src/ui/store_notice.py`; new
  `tests/test_store_notice.py`, 2 tests). Full suite 2,387 passed.

- **Round 27** (27 November): **F.3, runtime and targets.** For a
  **Video series** or **Podcast** the Write screen's bottom bar shows
  the minutes where the count is ("Words: 1840 · about 12 min · target
  18–25 min", "Total: 9,400 · about 1 h 3 min"), worked out from the
  spoken words (headings, cues, speaker labels and scene breaks left
  out) at your speaking pace (150 words a minute to start). **Editorial
  series** and **Journalism** keep words and show the reading time (230
  words a minute). Revise ▸ Prose Profile gains a **Length** row for
  those kinds only (pace, a target for each episode and each season,
  from … to …, and Reset); the Critique's Chapter length and Manuscript
  length (information, never counted), the Prose Profile's This chapter
  and the Publishing tab show the length beside your target instead of
  the novel figures; the tree's hovers add the minutes. Stored in
  `<project>.kind.json`, only once you set something. A Novel is exactly
  as before (no row, no minutes, the same notes and cache keys, nothing
  written). Screen counts unchanged.

- **Round 28** (27 November): **F.4, speakers and cues.** In a **Video
  series** or **Podcast** script, cues (`[B-ROLL: the pier at night]`,
  `[MUSIC: …]`, `[SOUND: …]`, `[VISUAL: …]`, `[NOTE: …]`, `[AD BREAK]`,
  any case) and speaker labels at the start of a paragraph (`HOST:`,
  `WALT:`; known names only: your characters, Host, Co-host, Guest,
  Narrator) are drawn in a quiet grey (cues in italics) and never
  underlined. Add them from right-click ▸ More ▸ **🎬 Cue or speaker**
  ▸, **Ctrl+Shift+K** at the cursor, or Insert ▸ 📝's arrow: a cue at
  the cursor (a highlight becomes its words), **Speaker ▸** for the
  paragraph (from your characters), **Cue list** with times and sections
  (click to go there) and **Copy cue list**. Read Aloud, Listen and mark
  and Export audio file… skip cues, labels and headings; the minutes and
  now the word counts shown for these two kinds count spoken words only;
  the checks skip them. Plain text in the chapter, so save, export and
  Word import keep them. A Novel is exactly as before (a bracket is a
  bracket; no new menu entry; the key does nothing). No count rises for
  a Novel; the right-click for a script is counted item by item
  (section 3).
- **Round 29** (27 November): **F.10, a chapter's video in the Studio.**
  Right-click a chapter in the tree ▸ **▶ Add a video…**: the file is
  copied into the project (the Studio's own rule; your file stays where
  it is) and becomes a card for that chapter in the Video Studio, which
  opens on it. The tree shows **▶** beside a chapter with a video; its
  right-click becomes **▶ Video ▸** (open each one in the Studio, add
  another, 🎞 Arrange, transitions and voice-over…). That last entry, also
  on a Studio card's right-click, opens the **chapter-deck editor** you
  kept for this piece (order, a transition into each, length, voice-over,
  Export MP4 or PowerPoint); it now fits a small screen. A missing file
  shows "⚠ file missing" on the card and nothing is lost; a file over
  1 GB asks first. For every kind, Novel included; a Novel project from
  before looks and saves exactly as before. No count rises; no new
  button (section 3 has four questions).
- **Round 30** (27 November): **F.5, checks for the ear.** Five new
  checks in ✓ Checks ▾ ▸ Style checks, under "For the ear (scripts read
  aloud):": **Too long for one breath**, **Hard to say**, **Reads badly
  aloud** (with the words to say: "$40m" → "40 million dollars", "15%" →
  "15 percent", "e.g." → "for example" …), **Could be misheard** and
  **Losing the thread**. They read a script with its cues, speaker labels
  and headings left out. Measured on 25 marked script passages: three met
  four in five and start ticked in a **Video series** or **Podcast**
  (breath 4 of 5, reads badly aloud 11 of 12, losing the thread 3 of 3);
  hard to say (3 of 5) and could be misheard (7 of 11) start unticked
  everywhere, and each switch's tip says why. For those two kinds the
  Companion's Next fixes card now starts "Listen first: 🔊 Read it aloud ·
  👂 Listen and mark". In a Novel they are listed, unticked; nothing else
  changes. No count rises (section 3 has five questions).
- **Round 31** (27 November): **F.6, hook and retention.** For a **Video
  series** or **Podcast**, the Critique's Reports to run gain **Hook &
  Retention** (ticked; hidden for every other kind). Run, it gives a
  **Hook and retention** tab per video or episode, saved in the history:
  the first 30 seconds (the first question, turn or reveal, and a promise
  of what's coming), whether the ending comes back to the promise, stretches
  of over a minute with no question, turn or reveal (in minutes, with the
  tension ratings where the chapter has them), whether the end points to
  the next one and, after the first, whether the opening gives someone new
  a way in, and the close and any call to action. No model needed; with a
  model one more request judges the hook and the promise, marked as the
  model's. Measured on 15 marked scripts: no hook (4 of 5), no promise (3
  of 3), a flat stretch (4 of 5) and no way in (2 of 2) met four in five
  and show as issues; the promise kept (1 of 6), nothing pointing on (2 of
  3) and no close (2 of 4) did not and show as measures, saying why. The
  scene outline shows each scene's minutes for those two kinds. A Novel
  unchanged; no count rises (section 3 has five questions).
- **Round 32** (27 November): **F.11, video and podcast packages.** In
  Publish ▸ Publishing, where the submission package is, a **Video series**
  now sees **📦 Video package** (title options, description, tags,
  timestamps, thumbnail text, pinned comment, cue list) and a **Podcast**
  **📦 Podcast package** (episode title, summary, show notes, speakers,
  transcript), for each video or episode and for a whole series or season
  (a **For** list). Everything is filled in from the script without a
  model: the timestamps from the `##` headings at your pace, the cues and
  speakers from the script, the description from the opening's promise,
  with [brackets] for what is missing; "Draft in my voice" uses your model
  for the wording, never for the timestamps, cues, speakers or transcript.
  Correct the timestamps by hand once the video exists; the description
  follows. Earlier versions are kept, and a document you have changed is
  never refilled without asking. The Export menu's Publisher Ready becomes
  **Export Script** (video) or **Export Transcript** (podcast, cues left
  out). Also fixed: opening the package after starting the app emptied a
  stored synopsis (9.3's view). A Novel's package and its file unchanged;
  no count rises (section 3 has five questions).
- **Round 33** (27 November): **F.7, the sources list.** For a true story
  (Journalism, Editorial series, or a Video series, Podcast or Novel
  ticked "A true story"), **Revise ▸ Attributions** gains **Sources** in
  its Filter by list: every source (a person, a document, a link, a
  recording) with every place it is used, and its page: name, kind, who
  or what it is, the date, how to reach it, on the record, notes, kept as
  you type. **＋ New source**, and More ▾: Delete source… (asks first; its
  links go, your text stays), Copy the list and Export the list… (no
  private details). On **Write**, highlight a quote or a claim,
  right-click ▸ **🔗 Source** ▸ and choose the source (or ＋ New source…);
  the words are drawn quietly and open their source from the right-click
  or the margin mark. The link follows your edits and goes quietly if you
  delete its words. Sources are kept in `<project>.sources.json`, made
  when you add the first; how to reach a source and your notes never leave
  your computer or reach a model, and an off-the-record name is withheld.
  A Novel unchanged (byte for byte); no Novel count rises (section 3 has
  four questions).
- **Round 34** (27 November): **F.8, unsourced claims.** For a true story,
  each sentence that states a figure, a date, a quote, a claim credited in
  the text ("according to", "studies show"), a superlative ("the largest
  in the county's history") or an allegation against a named person, with
  no source linked to it, gets a **dotted line** on Write, even with Style
  off (✓ Checks ▾ ▸ Style checks ▸ "For a true story:" ▸ **Unsourced
  claims**: ticked for Journalism and Editorial series, offered unticked
  for a true-story video, podcast or novel). Its hover card: **Link a
  source…** (the 🔗 Source list for the claim's words), **Not a claim**,
  **Common knowledge** (remembered like Not a problem), More ▾. Resting on
  linked words shows their source's name. Revise ▸ Critique gains a
  **Claims** report: every claim, still open or sourced (with the source's
  name) or answered, with Copy and Export the claims list, and "the app
  never says whether a claim is true"; with a model it adds claims in
  plain sentences, marked as the model's. Measured on 28 marked passages:
  20 of 22 flags right (91%), none on clean passages. A Novel unchanged
  (byte for byte); no count rises (section 3 has five questions).
- **Round 35** (28 November): **F.9, real people and the timeline.** For a
  true story, Story ▸ Characters reads **People**: each person's page gains
  **Role in the story**, **On the record**, **Source** (from the sources
  list, or ＋ a new one with their name) and, for a video or podcast, **Say
  it as**; the Story Arc Engine and Backstory are hidden, not deleted.
  Story ▸ Plot's events read **Timeline**: **By date**, each event with its
  date, the chapters that tell it, its sources and a ⚠ line where a chapter
  tells it differently; **By act** as before. The event editor gains
  **Date**, **Told in** and **Sources**. The Critique's Continuity reads
  each chapter against the dated timeline, no model. Measured on 36 marked
  passages: 12 of 12 flags right (first run 9 of 12), none on clean
  passages. A one-word name from People now counts in an unsourced
  allegation (F.8 re-scored: 22 of 24). A Novel unchanged (byte for byte);
  no count rises (section 3 has five questions).
- **Round 36** (28 November): **F.12, the article export.** For an
  Editorial series and Journalism, Export ▸ **Export Article** takes
  Publisher Ready's place (the same entry): a small box asks for the open
  part or the whole series (with more than one series, another or a
  compilation), then Markdown, HTML or Word. The article has the headline
  (the part's title), standfirst, byline and date, the text with its
  headings, links, quotations and lists, your pull quotes after the
  paragraph that holds them, and the sources as links on their words and
  a list at the end with only their public details; no manuscript
  formatting. Publish ▸ Publishing's first entry is **📦 Article package**
  (Standfirst, Byline, Date, Pull quotes, per part and per series). A Novel
  unchanged (its exports untouched); no count rises (section 3 has five
  questions).
- **Round 37** (28 November): **F.13, the series page.** Revise ▸
  Critique's scorecard gains four columns first, under **Progress**:
  each part's **Status** (planned, drafted, revised, recorded or filed,
  published; drafted and revised follow the chapter's stage), its
  **Length** (minutes for a video or episode, words otherwise, the target
  in the hover), its **Video or link** (the Studio's videos and a link you
  type) and its **Publish date** (an article's is its package's Date),
  and a "What's next" line above the table. Click a cell to change it. On
  for every kind but a Novel, where a link under the table offers it. A
  Novel unchanged; no count rises (section 3 has four questions).

- **Round 38** (28 November): **V.6, Voice profiling's own model.**
  Settings ▸ Per-Task Models has a **Voice profiling** row (between
  Critique & analysis and General), and every task's list ends with **A
  server…**: an address, a model name and an optional key, with a **Test**
  link that lists the server's models. Choose your Qwen server there for
  Voice profiling and keep Gemma for the rest. It names your voice groups,
  reads your voice for the Critique, judges "Dialogue fits the speaker",
  and writes a short **voice profile** for each group and for your voice
  overall (Diction, Rhythm, Imagery, Avoid), shown in Training Studio ▸
  Browse rows ▸ rated rewrites, by voice, editable there, and used when
  rewriting in that voice. Left on (default), nothing changes. A server
  that doesn't answer hands over to today's model and the status bar says
  so once. No count rises (section 3 has four questions).

- **Round 38b** (28 November): **the two waiting model scorings** (the app
  closed, Cydonia, one at a time). F.6's hook reading: the model's "hook?"
  right 11 times in 15 (73%), "promise kept?" 9 in 11 (82%); the scan's own
  flags unchanged. F.8's claims in plain sentences: the model found 7 of 11
  but only 7 of its 26 picks were claims (27%): far below 4 in 5, so its
  picks stay a labelled list in the Claims report ("the model's reading")
  and are never drawn on Write (F.8 (c)); F.15 should say so in the report
  or hide that part. Logs kept in the session's scratch folder.
- **Round 39** (28 November): **F.15, the sweep for the new kinds** (phase
  F's last piece; no model run). The harness draws every main screen for a
  sample of each kind (87 screens, four sizes) and now flags any
  "Chapter", "Novella", "Manuscript" or "Book" left on screen in a project
  of another kind: the ones it found are in the kind's words now (the
  Critique's introduction, scorecard, finding list, scene outline, letter
  and report headers, the Companion, Feedback, help paragraphs, the Studio,
  Attributions, the Import guide). Publish ▸ Publishing hides the route
  for every kind but a Novel; the spoken kinds' length columns say
  "(min)", "Say it as" is read aloud and listed for a host, the voice is
  read from what is said, headings are spell-checked; a true story's
  next-fix card has Link a source…; the Claims and Hook reports state the
  model's scores (a model "no hook" is a note now); an article's Prose
  Profile drops the novel guide; the series page's Status hover says which
  package documents are ready. Each kind's counts are recorded and
  compared; the safety check covers every side file; the test that failed
  once is fixed (a timestamp held "555"). A Novel unchanged (section 3 has
  four questions).

Tests: 2,727 pass after round 39 (F.15 added 34: `tests/test_kind_sweep.py` 27, `tests/test_project_safety_check.py` 7; checked 28 Nov, twice in a row, 5 min 6 s each).

- **Tried 27 November:** you tried U.3b, D.11, 7.4, the tension follow-ups
  with your chosen model and V.4's addendum: all pass (noted under each in
  section 1; the boxes are yours to tick).

What is waiting for you (updated 28 November, after round 39):

- **Phase F is complete** (round 39, F.15: the sweep for the new kinds).
  Every piece of the plan that needs no server is built. What remains is
  yours: **try** what is built (section 1; the newest groups are F.1 to
  F.15's and V.6's), **answer** the open questions (section 3; the latest
  are F.12's, F.13's, V.6's and F.15's, the last items before section 4),
  the **model tries in the app** (below: 8.2, 9.3's model tier, V.3's
  names, F.11's and F.12's Draft in my voice, F.8's Claims report, F.6's
  hook reading, V.6's server), and **commit** rounds 1 to 39 (the commit
  lines at the end of section 1). Then, **when the server is connected**:
  8.1b, P.7 and 8.3 (section 5). Real scripts, articles and passages of
  yours, if you give some, would let F.2's unmeasured checks, F.5's ear
  checks, F.6's measures, F.8's claims and F.9's timeline be scored on
  real text (each brief's Outcome says how).

- **Decide (section 3).** Every question asked so far is answered,
  recorded in italics under each item (the latest: D.12, D.13, D.13b,
  D.13c, D.14, D.14b, 7.4, the query letter). The boxes are yours to tick.
  New since: 9.1's three things, F.1's, F.14's, F.2's, F.3's, F.4's,
  F.10's, F.5's, F.6's, F.11's, F.7's, F.8's and F.9's (the last thirteen
  items before section 4).
- **Try it (section 1).** *27 Nov: you have tried what is built through
  round 18b and say it works well now.* New pieces from here on (U.3b's
  second session, D.8, P.5, 9.1, F.1, F.14, F.2, F.3, F.4, F.10, F.5, F.6, F.11, F.7, F.8, F.9) add their own
  groups to try (9.1: "The final sweep (9.1)"; F.1: "Project kind and its
  words (F.1)"; F.14: "Export a compilation or one novella (F.14)"; F.2:
  "Checks by kind (F.2)"; F.3: "Runtime and targets (F.3)"; F.4:
  "Speakers and cues (F.4)"; F.10: "A chapter's video in the Studio
  (F.10)"; F.5: "Checks for the ear (F.5)"; F.6: "Hook and retention
  (F.6)"; F.11: "Video and podcast packages (F.11)"; F.7: "Sources list
  (F.7)"; F.8: "Unsourced claims (F.8)"; F.9: "Real people and the
  timeline (F.9)").
- ~~**Run the measurement (section 2)** with the app closed: P.5 waits for
  it.~~ Done 27 Nov, and P.5 built from it (round 22); one model rerun to
  confirm P.5 (section 3). Also the genre script (P.3): `venv/bin/python
  scripts/genre_baseline.py`, then `--show`.
- **With a model, in the app:** try 8.2 (the outline reader), 9.3's model
  tier, V.3's group names and F.11's "Draft in my voice" on a podcast's
  show notes and a video's description (section 1, "Video and podcast
  packages (F.11)"), and F.8's Claims report with your model (section 1,
  "Unsourced claims (F.8)"); with the app closed, `venv/bin/python
  scripts/score_claims.py --model` scores the model's claims on the
  marked passages. Model runs: app closed for batch runs, one
  model at a time, never alongside tests. The Critique's model is yours to
  choose in Settings (Gemma recommended for tension; round 13).
- **Commit** when you are happy: rounds 1 to 13 as before (the commit lines
  at the end of section 1), then round 14 (D.12), 15 (D.13), 15b (the
  query letter), 16 (D.14), 16b (D.13b and its answers), 17 (D.13c and its
  Details follow-up), 18 (D.14b, with 18b's change), 19 (U.3b's second
  session), 20 (D.8's third session), 21 (the test fixes), 22 (P.5), 22b,
  23 (9.1), 24 (F.1), 25 (F.14), 26 (F.2), 26b, 27 (F.3), 28 (F.4),
  29 (F.10), 30 (F.5), 31 (F.6), 32 (F.11), 33 (F.7), 34 (F.8), 35
  (F.9), 36 (F.12), 37 (F.13), 38 (V.6) and 39 (F.15). Full suite: see
  "Tests" above.
- **Next pieces (section 5): what remains.**
  - Free to run now, no model, no app (queued, one at a time): ~~a second
    U.3b session~~ done (round 19: 112 more windows drawn and fitted;
    section 1, "Fit and scroll, second session (U.3b)"); ~~more one-look
    sessions (D.8) for the Training Studio, the assistant and the Studio's
    editors~~ done (round 20: section 1, "One look, third session
    (D.8)"); ~~a test-only fix for an order-dependent failure ("wrapped
    C/C++ object … has been deleted" when some files run in a hand-picked
    set; the full suite passes)~~ done (round 21, with the pause test's
    timing).
  - Checks: ~~P.5 after section 2's measurement~~ done (round 22).
  - When the server is connected: 8.1b (8.1a is reviewed: decision 17),
    P.7, 8.3. These are the only pieces left.
  - ~~Next for novels: **9.1**, the final sweep~~ done (round 23, 27 Nov:
    section 1, "The final sweep (9.1)"). The plan for novels is built.
  - Queued, in order (27 Nov): U.3b's second session (done, round 19), D.8's
    sessions (done, round 20), the test-only fix (done, round 21), then the section 2 measurement with the
    model (the app closed) and P.5 from its report (both done, round 22), then 9.1.
  - **Phase F**, other formats (section 5, group H; F.0's design
    reviewed, README decision 18): ~~**F.1** (the project's kind and its
    words)~~ done (round 24, 27 Nov: section 1, "Project kind and its
    words (F.1)"); ~~**F.14** (export a compilation, or one novella on its
    own)~~ done (round 25, 27 Nov: section 1, "Export a compilation or one
    novella (F.14)"); ~~**F.2** (checks by kind)~~ done (round 26, 27
    Nov: section 1, "Checks by kind (F.2)"); ~~**F.3** (runtime and
    targets)~~ done (round 27, 27 Nov: section 1, "Runtime and targets
    (F.3)"); ~~**F.4** (speakers and cues)~~ done (round 28, 27 Nov:
    section 1, "Speakers and cues (F.4)"); ~~**F.10** (a chapter's video
    in the Studio)~~ done (round 29, 27 Nov: section 1, "A chapter's video
    in the Studio (F.10)"); ~~**F.5** (checks for the ear)~~ done (round
    30, 27 Nov: section 1, "Checks for the ear (F.5)"); ~~**F.6** (hook
    and retention)~~ done (round 31, 27 Nov: section 1, "Hook and
    retention (F.6)"; its model tier is measured with the app closed:
    `venv/bin/python scripts/score_hook_checks.py --model`); ~~**F.11**
    (video and podcast packages)~~ done (round 32, 27 Nov: section 1,
    "Video and podcast packages (F.11)"; its model tier is tried in the
    app with your model); ~~**F.7** (the sources list)~~ done (round 33,
    27 Nov: section 1, "Sources list (F.7)"); ~~**F.8** (unsourced
    claims)~~ done (round 34, 27 Nov: section 1, "Unsourced claims (F.8)";
    its model tier is measured with the app closed: `venv/bin/python
    scripts/score_claims.py --model`); ~~**F.9** (real people and the
    timeline)~~ done (round 35, 28 Nov: section 1, "Real people and the
    timeline (F.9)"); ~~**F.12** (the article export)~~ done (round 36, 28
    Nov: section 1, "Article export (F.12)"); ~~**F.13** (the series
    page)~~ done (round 37, 28 Nov: section 1, "The series page (F.13)");
    ~~**F.15** (the sweep), last~~ done (round 39, 28 Nov: section 1,
    "Sweep for the new kinds (F.15)"). **Phase F is complete.**

## 1. Try what is built

*27 Nov: you have tried what is built, through round 18b, and say it is
working well now (the things that were not were fixed along the way:
rounds 14 to 18b). The boxes below are yours to tick; this note stands for
your report.*

Do this in the app, on a real project. Restart the app first.

**The crash fix (0.5)**
- [ ] In Critique ▸ Readiness check, double-click a cell, a chapter name and a
      check name, in the main manuscript and in a novella. No crash.
- [ ] If it crashes: copy the end of `~/.creativeos/crash.log` and say what
      you double-clicked.

**Fix all (3.4)**
- [ ] Hover over a misspelling that appears several times. Tick "Fix all N
      like this" (click the box or its text). The card stays open.
- [ ] Click a fix. Every place changes; the status bar says how many.
- [ ] One Ctrl+Z puts them all back.
- [ ] With the box unticked, a fix changes one place only.
- [ ] "See all N…" lists each place and lets you untick some.

**Chapter stages (3.1)**
- [ ] The Companion's chapter header shows "Stage: … · change". Change it;
      it is still set after a restart.
- [ ] In the scorecard, right-click a chapter name ▸ Move to…; move several
      chapters at once.
- [ ] Tell the assistant "move chapters 3 and 4 to copyedit". Ask for a
      chapter that does not exist: it says "Nothing was moved".

**The next-fix queue (3.2) and Not a problem (3.3)**
- [ ] The Companion's Next fixes shows one fix at a time, and only fixes for
      the chapter's stage.
- [ ] Accept changes the text and shows the next fix; Ctrl+Z undoes it.
- [ ] Skip sends a fix to the back; Back returns to the last one.
- [ ] Shortcuts: accept Ctrl+Shift+Enter, skip Ctrl+Shift+], back
      Ctrl+Shift+[, not a problem Ctrl+Shift+Backspace.
- [ ] Not a problem: the pattern stops appearing in every chapter, and after
      a restart. Undo, or "take that back" in the Critique, brings it back.
- [ ] "Today's three fixes ▸" still opens the old list.

**Style checks in the queue and the menu (D.3)**
- [ ] Repeated sentence starts and long or hard sentences appear in the queue
      at the line stage. "More options" opens the rewrite window.
- [ ] Write menu ▸ Style checks: switching a check on or off keeps the Style
      tab's boxes in step.

**Critique links and its own window (2.5)**
- [ ] In the Critique's issue list, click a flagged word: the chapter opens
      with the passage selected.
- [ ] A repeated finding shows "Each place: 1 2 3 …"; each number goes to its
      own place.
- [ ] A failing check shows "What it looks for: …".
- [ ] Click "⧉ Own window". The Critique opens beside the main window, which
      shows Write. A link in the Critique selects the passage in Write.
      *(Since D.4 the button is gone: use Critique ▸ Critique in Its Own
      Window, or right-click the Critique's tab. See "Fewer top-level tabs
      (D.4)" below.)*
- [ ] Close the Critique window: it is back in its tab, as it was.

**One state file per project (R.7)**
- [ ] Open Teller County and save. Beside `Teller County.writerproj` there
      are now `Teller County.readiness.json` and
      `Teller County.companion_state.json`; the old `readiness.json` and
      `companion_state.json` are still there, unchanged.
- [ ] Chapter stages, dismissed patterns, the scorecard's results and the
      Companion's notes are all as they were.

**The right-click menu (D.1)**
- [ ] Right-click a red-underlined word in Write: its fixes are at the top,
      with the "Fix all N like this" box.
- [ ] Select a sentence and right-click: Cut and Copy are there; "✨ Improve
      this" holds Rephrase, Suggestions and Overly descriptive?.
- [ ] More ▸ holds Add Annotation, Heading Style and Text to Speech.
- [ ] Right-click in a sentence without selecting anything: "✨ Improve this
      sentence" is the first entry (after a flagged word's fixes), with
      Rephrase, Suggestions and Overly descriptive?; choosing one selects
      the sentence and opens the tool.

**Export and import (9.2)**
- [ ] Export ▸ Export Publisher Ready on Teller County. Open it in Pages or
      Word: title page with "about N words", the header "Surname / Title / 1"
      on the first page of text, each chapter on a new page, italics as
      italics (no asterisks), "#" at scene breaks.
- [ ] Export ▸ Export for Kindle; open it in Books. Italics, no asterisks,
      every chapter in the contents.
- [ ] In a scratch chapter with some text, Draft tab ▸ 📄 Chapter ▾ ▸ Import from Word: it
      asks first; after importing, Ctrl+Z brings the old text back.
- [ ] Import a Word file with italics, save, reopen: the italics are still
      there.

**Scene outline (7.1)**
- [ ] In the Critique, click a chapter's row. Under its stage, click "Scene
      outline (N scenes) ▸": each scene with its length, dialogue share and
      speakers. Click a scene's first words: Write opens there.
- [ ] If a chapter shows one scene but has several, its breaks are not
      marked with a line of *** (or * * *, #) or two blank lines; say how
      you mark them and the splitter can learn it.

**Show less at once (D.7)**
- [ ] Write: the novella buttons are one "Novellas ▾"; the manuscript-draft
      ＋, 🗑 and ↗ are one  📝 adds an
      annotation and its arrow lists them. Ctrl+Shift+N still adds one.
- [ ] Hover a flagged word: fixes, the Fix-all box and Ignore in view;
      "More ▾" shows Ask, Suggest in context and See all on the card.
- [ ] Set a chapter to Copyedit: the Companion opens "Your style sheet" and
      closes Reader's eye and Story memory. Open one by hand: it stays open
      when you come back to the chapter.
- [ ] File ▸ Drafts holds the four items the Drafts menu had.

**Fewer interruptions (D.9, first session: Write, Companion, Critique, main window)**
- [ ] Right-click a blank line ▸ More ▸ … or press Rephrase with nothing
      selected: "Select some text first" appears at the bottom of the
      window, no box to close.
- [ ] Export a chapter or the manuscript: the bottom line says where, with
      **Show file** beside it (opens Finder at the file).
- [ ] Help ▸ Recent messages lists every quiet message of the session.
- [ ] Settings ▸ Features ▸ Messages ▸ "Show a box for every message" on:
      the boxes come back. Off again: quiet.
- [ ] Anything about deleting, moving, replacing or an error still opens a
      box (for example 📚 Manuscript ▾ ▸ Drop this draft).

**One look (D.8, first session: Write, side panel, Companion, Critique, Settings)**
- [ ] Write: no coloured buttons; ◀ Prev, Next ▶, ＋ ↑ ↓, ⇅ Split View,
      Analyze ▾, 📄 Chapter ▾ and ◧ Panel are white with a thin border, in the
      same places. With the panel open, ◧ Panel shows a pale tint.
- [ ] Side panel ▸ Style: the counts beside each check are readable blue
      numbers; clicking one still filters the list.
- [ ] Side panel ▸ Companion: "🎯 Find the next fixes" is the one coloured
      button; with a fix showing, ✓ Accept is.
- [ ] Side panel ▸ Planner: with AI set up, "🤖 AI Assistant ▶" is the one
      coloured button; with AI off in Settings, "+ Add" (chapter events)
      is. "Check vs Chapter" is plain;
      "Clear Plot Arc" still stands out in red. Feedback ▸ "▼ Analysis" is
      readable.
- [ ] Critique: "Run Critique" is the one coloured button (your choice);
      Check readiness is plain but the same size. Run a critique: the
      report reads as before.
- [ ] Settings (not drawn by the harness yet, so look closely): "💾 Save" is
      the one coloured button; every page opens and its notes are coloured
      as before (green for good, amber for warnings, red for errors).
- [ ] Open the side-by-side draft view (⇅ Split View): its labels and
      buttons look calm and work as before.

**The app-wide tidy (D.8, your answer: all screens at once)**
- [ ] Plot, Characters, World, the assistant and the other screens: buttons
      that had no style of their own are now white with a thin border
      instead of indigo, at the same size and in the same places.
- [ ] In a dialog, the OK/Save button (the one Enter presses) is still
      coloured.
- [ ] Buttons that set their own colours (red for removing, a few green
      ones) are unchanged; D.8's later sessions go through those.

**Missing reports (P.2a)**
- [ ] Write ▸ ✓ Checks ▸ Style checks: four new switches, unticked: Few
      transitions, Pronouns, Alliteration, Acronyms. The Style tab has the
      same four, with no count beside them until ticked.
- [ ] Tick each (with Style highlighting on) on a chapter you know: are the
      flags ones you would want to see? Note any that are wrong under
      P.2a's *Review notes*.
- [ ] Few transitions ticked: the Style tab's summary shows "transitions
      in N% of sentences".
- [ ] Acronyms: one written two ways (F.B.I. and FBI) offers the form you
      use most; "Fix all N" makes the chapter consistent. An acronym you
      spelled out earlier in the chapter is not flagged.
- [ ] Companion ▸ Find the next fixes, with a chapter at the line stage:
      flags of a ticked new check are in the queue; unticked, they are not.
- [ ] Restart the app: the four are off again (no style switch is
      remembered; see section 3).
- [ ] With the app closed, run
      `venv/bin/python scripts/score_checks.py --languagetool` to add the
      four rows to check_scores.md.

**Mark as intentional (4.1)** (run the safety check from 0.3 first: this
writes the readiness file and adds style sheet rules)
- [ ] In Write, right-click a flagged word you meant (a fragment, dialect, a
      repeated word): "📌 This is intentional" is after Ignore. Choose it:
      the underline goes, and the status line says what went into your style
      sheet.
- [ ] Open another chapter with the same word or phrase: not flagged there
      either. Restart the app: still not flagged.
- [ ] Side panel ▸ Companion ▸ Your style sheet: the line is there.
      Double-click it to reword it. Delete it: the flag comes back.
- [ ] Critique ▸ a chapter with a query (point-of-view slip, plot jump):
      "That's intended" now also adds a line to your style sheet; "take that
      back" removes both.
- [ ] Companion ▸ Find the next fixes ▸ Not a problem: the status line now
      also offers "It's intentional: add it to my style sheet". Undo after it
      takes back both.
- [ ] Save the editor's brief: each quirk is listed once under "Deliberate
      choices", and your own notes appear with their text.

**Draft beside plan (7.3)** (no model; run the safety check from 0.3 first:
a correction writes the readiness file)
- [ ] Critique ▸ a chapter whose outline in the side panel has planned
      events. The closed "Scene outline (N scenes) ▸" line now says how many
      planned events are not drafted and how many scenes are not in the plan.
- [ ] Open it: under each scene, "Plan: … (suggested)" or "Not in the
      plan". Below the scenes, "Planned, not found in the draft". Are the
      suggestions right? It matches by shared names and words, so a plan
      worded very differently from the draft gets fewer matches (it should
      not get wrong ones); say which it got wrong.
- [ ] Click "change" beside a scene: tick the events it holds, or "Not in
      the plan". It now says "(yours)". Restart the app: still yours. "Use
      the suggestion" in the same menu goes back.
- [ ] The small chart under it: every scene of the book, the chapter shown
      in colour, bars for words per scene and a line for dialogue share.
      Without a model it is pacing, not tension (tension waits for 7.2).
- [ ] A chapter with no planned events says so and still shows the chart.

**Every measure compared with the genre (P.3)** (no model; nothing
changes until you build the figures, and building them reads only the
books already downloaded)
- [ ] Before building anything: Critique ▸ Check readiness gives the same
      cells as before (the fixed figures are unchanged without genre data).
- [ ] With the app closed, run `venv/bin/python scripts/genre_baseline.py`.
      It lists each genre with its book count; a genre with fewer than five
      books says "too little data". Most genres list 5 to 15 Gutenberg books
      in the Training Studio, but only the ones you have downloaded count
      (fantasy lists only 3, so it can never qualify as things stand).
      `--show` prints what is stored.
- [ ] Set the Prose Profile's genre to one with enough books. Check
      readiness: the scorecard's note says once, that day, "Now compared
      with published … (N books) rather than fixed figures", and names any
      check that is now stricter.
- [ ] Click an Adverbs or Passive voice cell: the issue list says "Adverbs
      18 per 1,000 words; published thrillers 6 to 15 per 1,000 words
      (12 books)". Pacing shows sentences, dialogue and readability beside
      the genre; Chapter length and Sentence variety use the genre's range.
- [ ] A genre with too few books: the same cells say "too little data to
      compare (N books; 5 needed)" and keep the old figure.
- [ ] Do the ranges look right for your genre? They come from
      public-domain books (19th and early 20th century), not contemporary ones; say if a
      figure is off for books like yours.

**Retire the trial screens (D.6)** (no model needed; nothing stored changes)
- [ ] Open a chapter and the side panel: three tabs, Planner, Feedback,
      Companion. No Style tab.
- [ ] ✓ Checks ▾ → Style issues panel…: the Companion opens on Next fixes,
      and the card steps through **every style issue in the chapter**, in
      order, whatever the chapter's stage. The first time only, a line says
      where the Style tab went. Accept is the old Fix, 💡 More options… the
      old ✨ Rewrite with AI, Not a problem the old Ignore (Undo puts it back).
- [ ] On a card, "Only Adverbs" (or whichever check) steps through that
      check's issues alone, as clicking a count in the Style tab did.
      "Check again" goes back to the chapter's queue.
- [ ] ✓ Checks ▾ → Style checks: the first line is the old tab's summary
      ("12 issues · 4.1/1,000 words", and the transitions share when Few
      transitions is ticked); below it the switches, each with its count.
- [ ] Ticking Style in ✓ Checks ▾ opens the same style list, as it used to
      open the Style tab.
- [ ] With a model set up: "The three that matter most" (a link on the
      card's status line) shows the model's three picks on the card, with
      rewrites in your voice. Without one the link is not shown.
- [ ] On any card, "✎ edit" (after the before-and-after) lets you change
      the suggestion, or the sentence when there is none, before Accept.
- [ ] Critique ▸ a scorecard cell ▸ work through them in the Companion: the
      fixes now show on the card ("From the scorecard: …"), the first one
      selected in the text.
- [ ] A rewrite with a warning ("⚠ This rewrite …") shows the warning on
      the card, as the old list did.

**Contact details on the title page** (9.2 addendum; no model needed; stored once for all your books)
- [ ] Publishing tab ▸ Publishing Actions: beside the publishing route,
      "Your details for the title page": Name, Pen name, Phone, Email,
      Address. Type in them; there is no Save button, each is kept as you type.
- [ ] Settings ▸ 👤 Your Details shows the same fields (not the pen name,
      which belongs to the book). Change one there and press Save; the
      Publishing tab shows the change. Cancel leaves it as it was.
- [ ] Export ▸ Export Publisher Ready. Top left of the title page, single
      spaced: your name, each address line, phone, email. The title is still
      about halfway down.
- [ ] With a pen name: "A Novel by <pen name>" and the header "Pen-surname /
      Title / 1"; your real name stays top left. With no pen name, the byline
      is your name.
- [ ] Leave a field empty (say phone): it is simply left out, no blank line.
- [ ] The other project: the contact details are already there (they are
      yours, not the book's); its pen name is its own.

**Remembered style switches** (P.2a addendum; no model needed; per project)
- [ ] Open an existing project: ✓ Checks ▾ ▸ Style checks shows the same
      ticks as before (Few transitions, Pronouns, Alliteration, Acronyms
      unticked), Style highlighting off.
- [ ] Tick Pronouns, untick Adverbs, switch Style on. Quit and reopen the
      app (or switch chapters): the ticks and Style are as you left them,
      and the highlighting shows them.
- [ ] Open the other project: its ticks are its own, untouched by the first.
- [ ] File ▸ New Project, then a chapter: under Style checks, only the
      checks that meet four in five are ticked (Weak intensifiers, Wordy
      phrases, Hard-to-read sentences, Pronouns, Acronyms, Your style
      sheet); Spelling, Grammar and Overused words are on. Save it, quit,
      reopen: still the same. Your existing projects keep their ticks.
- [ ] Spelling, Grammar and Overused words are remembered the same way.
      Show highlights, Re-check as I type, Mode and Focus are not (they
      start as before).

**CONLIT sentence length (P.3)** (no model; nothing changes until you re-run the script)
- [ ] Check CONLIT is where the app looks: `~/.creativeos/conlit/CONLIT_META.csv`
      (or the path written in `~/.creativeos/conlit_path.txt`). If it is
      elsewhere, add `--conlit /path/to/CONLIT_META.csv` to the next command.
- [ ] With the app closed, re-run `venv/bin/python scripts/genre_baseline.py`.
      Near the top it says "CONLIT: N books from …" (not "not found").
- [ ] Then `venv/bin/python scripts/genre_baseline.py --show`. Each genre
      ends "sentence length from: …". Mystery, science fiction and romance
      should say "CONLIT (contemporary, CONLIT, … books)", literary
      "CONLIT (contemporary historical fiction, CONLIT, … books)"; the rest
      "Gutenberg books measured by the app". Do the CONLIT ranges (in the
      app's words per sentence) look right for books like yours?
- [ ] In the same output, the "Check:" line: median characters per token
      near 4.5 (and word length near 3.7) means CONLIT counts punctuation as
      tokens, as assumed. Near 5.3 (and 4.2) means it does not: tell the next
      session, and the conversion (÷ 1.12) should be dropped.
- [ ] A project whose genre is mystery, science fiction, romance or literary:
      Critique ▸ Check readiness ▸ Pacing for the genre says "Sentences …
      words; published mysteries … to … words (contemporary, CONLIT, …
      books)". The other measures still give their Gutenberg book counts.
- [ ] The first check that day says once, in the grey line under the
      verdict, that sentence length is now compared with contemporary books.

**The writing habit (H.1)** (no model; nothing changes until you set a goal,
apart from one link; the record is new, `~/.creativeos/writing_habit.json`,
so run the safety check from 0.3 first and take a checkpoint)
- [ ] Open a chapter with no goal set. "Where you left off" in the
      Companion shows what it did before, plus one link, "Set a daily goal…".
- [ ] Click it, set words a day and/or words a week, OK. The line now reads
      "Today: N of GOAL words · this week N of GOAL · N days in a row", and
      the link becomes "Your writing record…".
- [ ] Your days from before H.1 are there: open "Your writing record…" and
      check that the days you wrote in recent weeks are shaded (only words
      added were kept before H.1, so a cutting-only day from before will not
      show).
- [ ] Type a few sentences and save (or switch chapter). The line's
      numbers go up after the save.
- [ ] Delete a paragraph and save. The streak still counts today (cutting
      is writing); in the record window, today shows the words cut.
- [ ] Paste a long passage (over 300 words) and save. In the record window
      it is listed as "pasted or imported", not as words added, and does not
      count toward the goal. On a day with only a paste, the streak does not
      grow.
- [ ] Reach a goal: one line in the status bar, "Daily goal met: … words"
      (or the weekly one). No box.
- [ ] Write in both projects on the same day. The streak counts the day
      once, and today's words are the two projects' together; clicking
      today in the record window lists both projects and their chapters.
- [ ] In the record window: the 12 weeks run left to right, Monday at the
      top; clicking a day lists what you worked on; "Goals…" changes the
      goals; it fits at your smallest screen.
- [ ] Settings ▸ ✨ AI Features ▸ Writing habit shows the same goals and
      the nudge switch. Setting a goal to "No goal" there takes the line
      away again.
- [ ] The nudge appears only after 7 writing days of revising with almost no
      new words on an unfinished novel or novella (no chapter given a
      stage). If you see it: "Keep revising" closes it for at least 7 more
      writing days; "Stop these nudges" turns it off and the Settings switch
      turns it back on; "Go to the next chapter" opens the chapter after the
      one you last worked on.

**Fewer top-level tabs (D.4)** (no model; nothing in your projects
changes; three new window settings, all in the file that already keeps
window positions)
*Your note, 26 Nov: you have been testing and using the five tabs and they
work well. Tick the items below as you confirm each; then the old ten tabs
can go in "Retire the old screens".*
*Needed before the old screens retire (26 Nov). Your answer, 26 Nov: "everything is working" (all of this group), so retirement can start; the boxes stay yours to tick.*
- [ ] The main window has five tabs: Write · Story · Revise · Publish ·
      Studio. Write and Publish look exactly as before (no second row of
      tabs). Hovering Story, Revise or Studio lists the screens inside.
- [ ] Story holds Plot, Characters and World; Revise holds Critique, Prose
      Profile and Attributions; Studio holds Visuals and Video Studio, each
      under its old name. Every screen works as it did.
- [ ] Open Characters, then Write, then Story again: Story opens on
      Characters. Restart: the app opens on Write, and Story still opens on
      Characters.
- [ ] Each way in still lands on the right screen: Critique ▸ Open Critique
      Tab and Critique Current Chapter (Revise ▸ Critique); a Critique
      link, Go to line, an assistant passage link, an annotation in
      Attributions, and "📝 Open in writer" in Video Studio (all to Write).
- [ ] Right-click a group's tab, e.g. Story ▸ "Open “Story” in Its Own
      Window" (Multi-Window Mode does not need to be on). The first time it
      sits beside the main window; the Story tab says "Story is open in its
      own window. Show it · Bring it back here". Both links work.
- [ ] In that window, right-click Characters ▸ "Open “Characters” in Its
      Own Window": Characters gets a window of its own. Right-click another
      of its tabs ▸ "Bring “Story” Back to the Main Window".
- [ ] Right-click a screen's tab inside a group (e.g. Revise ▸ Attributions)
      ▸ Open in Its Own Window. Choosing Attributions again from the main
      window raises its window. Close it: it is back in its tab.
- [ ] Move a window somewhere, close it, open it again: it comes back
      where you left it (also after a restart).
- [ ] The Critique: Critique ▸ "Critique in Its Own Window" works as
      before (it opens where you last left it), and the menu entry then
      reads "Bring the Critique Back to Its Tab". The "⧉ Own window" button
      on the scorecard is gone.
- [ ] View ▸ Multi-Window Mode: switching it on says to right-click a tab;
      switching it off brings every window back.
- [ ] Settings ▸ ✨ AI Features ▸ Main tabs: untick "Group the tabs into
      five" and Save. The ten tabs are back at once, in the old order,
      still showing the screen you were on. Tick it and Save to return.
- [ ] At your smallest screen, a grouped screen (e.g. Story ▸ Plot) still
      fits: the second row of tabs takes about 28 px.

**Analyses as Critique reports (D.5)** (run the safety check from 0.3 first:
critique history and saved critiques gain new keys; nothing in your
projects changes. With a model, run it with the app's model as usual.)
*Needed before the old screens retire (26 Nov). Your answer, 26 Nov: "everything is working" (all of this group), so retirement can start; the boxes stay yours to tick.*
- [ ] Write ▸ 🔍 Analyze ▾ still lists the same entries. Choose "Prose —
      tone, style && voice": the app switches to Revise ▸ Critique (or
      raises the Critique's own window if it is out), runs, and opens on the
      "Prose profile fit" tab with the same sections the old window had.
- [ ] Do the same for Promises, Characters (two tabs: Character check and
      Characters), Worldbuilding, and Plot && pacing (Plot vs plan, Plot,
      Pacing). Each result is as good as the old window's, or better; say
      which is weaker if one is.
- [ ] "Writing hints" now gives hints (what works, quoted hints, one thing
      to try) instead of "will be integrated soon".
- [ ] Rate a report (the rating bar, a chapter's rating, 👍/👎 on a
      finding); Save Critique, then Load Critique: it comes back.
- [ ] Click a "↗" after a quote: Write opens with the passage selected.
- [ ] On the tab: "Copy" copies the report; "Run again" runs it again;
      "Show in a window (old)" opens the old window (during the trial).
- [ ] Run the same analysis twice: the second shows "Progress since the
      last critique"; a full "Critique this chapter" is not mixed with it.
- [ ] With AI switched off (or no model), each entry says so in one line
      on its tab and shows the scan; no empty window.
- [ ] While a critique runs, an Analyze ▾ entry says to wait or press Stop.

**More missing reports (P.2b)** (no model needed; nothing stored changes
except the ticks you make, as with P.2a)
- [ ] Write ▸ ✓ Checks ▾ ▸ Style checks: four more switches, unticked in
      your two projects: Homonyms, Sensory detail, Sentence structure,
      Vague words. Each shows its count for the chapter even while off.
- [ ] Homonyms ticked (with Style highlighting on): type "She took a sneak
      peak" and "He gave the horse free reign". Each is flagged, and the
      card offers "peek" / "rein" for that one place. There is **no** "Fix
      all N like this" box on a homonym, even when it appears twice.
- [ ] Homonyms on a chapter you know: does it flag anything that is right?
      (It should leave "the peak of the hill", "rain poured over the roof",
      "couldn't bear it" alone.) Note any wrong flag under P.2b's *Review
      notes*.
- [ ] Sensory detail ticked: the Style checks summary at the top of the
      submenu adds "senses: sight N%, sound N%, …" for the chapter. A long
      paragraph of pure telling is tinted; a summary you meant as summary
      may be too (that is why it is off).
- [ ] Sentence structure ticked: four or more sentences in a row of about
      the same length, or three in a row opening with an -ing phrase
      ("Turning, she …"), a "when / as" clause, a preposition or an -ly
      word, are tinted. Are they ones you would change?
- [ ] Vague words ticked: "stuff", "kind of", "all sorts of things", "or
      something", "nice", "aspect" … are marked in narration, never inside
      quotation marks. A first-person narrator's voice will draw some you
      meant.
- [ ] A **new** project starts with Homonyms ticked; the other
      three are unticked. Your two projects keep their ticks.
- [ ] Each ticked check's flags reach the Companion's next-fix queue at the
      line stage and its list of every style issue.

**Checks earn their place (4.3)** (run the safety check from 0.3 first:
each project's readiness file gains an `"outcomes"` key; nothing else
changes. No model needed.)
- [ ] Work through a chapter on the Companion's Next fixes card: Accept,
      Skip, Not a problem. Then Revise ▸ Critique, hover a check's column
      heading: it ends "Fixes accepted here: N of M (x%) …" for this book.
      Your other project shows its own figures, not these.
- [ ] Not a problem, then Undo at once: the answer is not counted (the
      figure does not move).
- [ ] "Fix all N like this" on a misspelling counts as N accepts under
      Spelling and grammar left.
- [ ] Right-click a flag ▸ 📌 This is intentional, or That's intended in
      the Critique: counted once, as "not a problem or intended".
- [ ] Turn down a check's fixes about 20 times, accepting few (Weak
      intensifiers is the quickest). At the answer that tips it, the card
      says it is toned down and offers "Switch it off · Keep it as it was".
      Nothing is switched off until you click: ✓ Checks ▾ ▸ Style checks
      still has it ticked.
- [ ] Toned down: its findings come after the others of the stage on the
      card ("toned down for this book: bring it back"); its Critique column
      is fainter, and the tooltip says why; its details below the grid say
      why, with "Bring it back". ✓ Checks ▾ ▸ Style checks shows
      "· toned down" after its name, and each switch's tooltip gives its
      rate.
- [ ] Bring it back (card or Critique): it is drawn as before and back in
      its place; the tooltip still has its counts.
- [ ] Switch it off from the card: the check's tick goes in ✓ Checks ▾ ▸
      Style checks, stays off after a restart, and can be ticked again.
      Spelling and overused words are never offered off.

**The chapter's prose profile (your request, 25 November)**
- [ ] Open a chapter in Write, then the Prose Profile tab (📊 Revise). Below
      the targets, "This chapter: …" lists sentence length and variety,
      dialogue, adverbs, passive voice, readability and length, each beside
      its target for your genre (published books where the app has figures,
      else its genre guide), with ✓, ▲ or ▼.
- [ ] Change the Genre field: the measures follow a moment later, before you
      save. Open another chapter and come back: it shows that one.
- [ ] "Full review in the Critique" runs the Prose profile fit report on the
      chapter (tone, style and voice; needs a model). "Send the summary to the
      chat" puts the same summary in the AI chat.
- [ ] In the AI chat, type "prose profile" (or "summarise my prose", "how
      does this chapter compare to the genre?"): the summary comes at once,
      with no model. "Review my prose" gives the summary and starts the full
      report in the Critique. "Critique this chapter" still runs the full
      critique, as before.
- [ ] Ask the chat about your sentence length or dialogue: it now knows the
      chapter's figures.
- [ ] On a small window, the Prose Profile tab scrolls.

**A voice fingerprint on every rating (V.1)**
- [ ] Open the app and wait about a minute: a one-time copy of your ratings
      store appears beside it, `~/.creativeos/rephrase_history.db.before-voice`
      (about 1.9 GB), and the terminal says "[voice fingerprint] … rating(s)
      fingerprinted".
- [ ] Run `venv/bin/python scripts/check_project_safety.py --stores-compare
      before.json`: "stores intact", with one new table, `voice_fingerprints`.
- [ ] Rate a rewrite in Rephrase: it saves as before, with no delay.
- [ ] Quit within a minute of opening and reopen: nothing is lost, and the
      fingerprinting finishes on a later start.

**Character analysis (P.8)**
- [ ] Story ▸ Characters → a main character → open **Across the book**
      (under Personality Arc). The chapters listed are the ones they appear
      in; coming back to that character, it opens at once.
- [ ] A character who disappears for a stretch: "⚠ Away for N chapters"
      names the right chapters; clicking a chapter opens it in Write at the
      passage.
- [ ] A character with a lot of dialogue: if a chapter is marked as a
      change in their speech, is it a real one, or a line the scan gave to
      the wrong speaker?
- [ ] Restart: the section is open or closed as you left it.
- [ ] With a model: "Ask the model how … changes across the book" answers
      in the section while you keep working. With AI off, it says the arc
      needs a model.
- [ ] Write → 🔍 Analyze ▾ → Characters on a chapter where someone returns
      after an absence: the Character check report shows "Across the book
      (a scan)", and its ↗ links open the passages.

**LanguageTool in full (P.6)**
- [ ] Settings ▸ Language: "LanguageTool Extra Data" shows "~9.0 GB
      download, ~15.4 GB on disk", "✓ Installed" and **Remove**.
- [ ] In a chapter, type "Don't forget to put on the breaks." and "She was
      quiet happy.": both are flagged, offering brakes and quite.
- [ ] Grammar flags work as before, and "Fix all" is never offered for
      confused words.
- [ ] Optional: Remove (confirm): the button becomes Download and those two
      sentences are no longer flagged. Download again (2–3 minutes) and
      watch the progress bar; it carries on if Settings is closed.
- [ ] Quit the app, then run `ps aux | grep languagetool-server`: no
      server is left from that run.

**Voice groups (V.2)** (nothing to see on screen until V.5)
- [ ] Start the app and wait about a minute (V.1 copies and fingerprints
      first): `~/.creativeos/voice_groups.json` appears, with two groups,
      Born in Blood and Teller County.
- [ ] `venv/bin/python scripts/voice_thresholds.py --writer` prints the
      calibration table and your two projects' separation (about 1.40,
      well apart), and says a second rebuild gives the same groups.
- [ ] The app opens at its usual speed; the grouping runs in the
      background.

**Listen and mark (6.1)**
- [ ] Write → 🗣 Read Aloud ▾ → 👂 Listen and mark: the chapter is read
      sentence by sentence, the one being read highlighted in yellow.
- [ ] Space pauses and resumes (or click the Read Aloud button); it carries
      on from the same sentence.
- [ ] M marks the sentence being read (violet, underlined; the button says
      "1 marked"); M again on it unmarks it.
- [ ] Esc or ⏹ Stop reading stops it; the highlight goes, and M and Space
      type normally again.
- [ ] Highlight a few sentences, then Listen and mark: only those are read
      and only those can be marked; it stops at the end of the highlight,
      and your highlight comes back. With nothing highlighted, the whole
      chapter is read from the top. *(Fixed 25 Nov: a highlight used to be
      ignored.)*
- [ ] Read Aloud ▾ → Marks in this chapter: each mark listed; choosing one
      selects its sentence. Edit a marked sentence: the list says "(the
      text has changed)" and keeps the mark.
- [ ] With a neural voice (Kokoro, Chatterbox, VibeVoice): is the pause
      between sentences acceptable?
- [ ] After listening, the text and Undo are unchanged.

**Marks become notes (6.2)**
- [ ] Listen and mark two or three sentences, then stop: each is a 👂 note
      in Companion › Notes as you write ("Marked while listening: …").
- [ ] Select one ▸ 💡 Suggest fix: Suggestions opens on that sentence.
      Accept a rewrite: the note goes, and stays gone after reopening.
      Suggest fix again and cancel: the mark stays.
- [ ] Chapter at Line stage ▸ 🎯 Find the next fixes: the marks are near
      the front. Skip one: it comes back at the end. More options… or ✎
      edit and Accept: cleared from both places.
- [ ] Not a problem on a mark: only that mark goes; similar sentences are
      still flagged elsewhere.
- [ ] Edit a marked sentence by hand: the note says "(the text has
      changed)" and stays until Dismiss.
- [ ] At Copyedit stage, the marks aren't in the queue but are still in
      the notes.

**Rewrites learn from the same voice (V.4)** (after V.2's groups exist:
start the app once and wait a minute)
- [ ] Rephrase a passage in Teller County, then hover the options list: it
      says the examples came "from your voice group …" (the first-person
      one). In Born in Blood it names the third-person group.
- [ ] Rephrase in Tempest: "from all your ratings" (too few ratings yet).
- [ ] Suggestions: after a result, hover a rating button; its last line
      says where the examples came from.
- [ ] With V.5's switch: turn on "Keep this project's ratings to itself"
      for Teller County, rephrase in Tempest, and check the console's
      `[examples]` line uses none of Teller County's. Turn it off again.
- [ ] With a model (app closed for sessions): rewrite the same few
      passages before and after, and compare the voice fit.

**Manage ratings by voice (V.5)**
- [ ] Training Studio ▸ 🔎 Browse rows… ▸ Source "rated rewrites, by
      voice": your groups, each with its projects, "one project" or how
      alike, and rating counts; Tempest under Unsorted with how many more
      rated passages it needs.
- [ ] Type a phrase from a rewrite in Search: only that rating shows.
- [ ] Right-click a group ▸ Rename…, then Rebuild the groups: the name
      stays.
- [ ] Right-click a project ▸ Move to another group (📌 appears); Rebuild;
      it stays. Ctrl+Z puts it back.
- [ ] Select two groups ▸ Merge: if the voices differ it asks first; Undo
      splits them back.
- [ ] Right-click a project ▸ Keep this project's ratings to itself: 🔒
      appears; untick it or Undo.
- [ ] Open a project, right-click a rating ▸ Change rating, then Remove
      this rating… (asks first; only that one goes).
- [ ] Switch Source back to "All": the table and its buttons are as before.
- [ ] Rule 15: run the safety check on both projects and the stores
      comparison before and after trying these.

**The screen check (0.3)**
*Needed before the old screens retire (26 Nov). Your answer, 26 Nov: "everything is working" (all of this group), so retirement can start; the boxes stay yours to tick.*
- [ ] `venv/bin/python scripts/check_project_safety.py "<path to Adelphus -
      Born in Blood.writerproj>"`: ends "RESULT: safe", with a line
      "screens: opened N on the copy …" and "original untouched".
- [ ] The same on Teller County: 2 manuscripts (the empty main one and
      the novella), no PROBLEM lines.
- [ ] Note each project's screen count and result in the table at the end
      of piece 0.3's Outcome.
- [ ] Open the app as usual: chat input size, Plot's collapsed sections and
      window sizes are as you left them.

**Fewer interruptions, the other screens (D.9, second session)**
- [ ] Video Studio: Deck or Stitch on a scene with nothing yet: a
      status-bar line, not a box.
- [ ] Characters: Strengthen with no project open: a status-bar line; the
      Strengthen report itself is still a box.
- [ ] Worldbuilding builders: Edit or Remove with nothing selected: a
      status-bar line.
- [ ] Chapter editor: Read aloud on an empty chapter: a status-bar line;
      Help ▸ Recent messages lists it.
- [ ] Training Studio and any editor dialog: messages still open a box.

**One look, the other screens (D.8, second session)**
- [ ] Story ▸ Plot: "➕ Add Event" is the only coloured button; each other
      tab has its own coloured ➕ Add; Discuss with AI has a coloured Ask.
- [ ] Story ▸ Characters: "Add" coloured, Generate plain; with nothing
      selected, the right side shows one quiet line.
- [ ] Story ▸ World: in Factions, Star Systems, Power Hierarchies and Maps,
      only the Add button is coloured.
- [ ] Studio ▸ Visuals: "Generate Image" coloured (scroll down to it).
- [ ] Studio ▸ Video Studio: "➕ Add" coloured; in a card's conversation,
      Send coloured, Apply Last plain.
- [ ] Publish: "Add" coloured; the empty right side reads "Add or select
      an agent/publisher", centred.
- [ ] Write ▸ Draft tab ▸ 📚 Manuscript ▾ (the Drafts panel): 💾 Save coloured, Close plain.

**The model names the groups (V.3)**
- [ ] With your on-device model loaded (use Rephrase once first), open
      Training Studio ▸ 🔎 Browse rows… ▸ "rated rewrites, by voice":
      within a minute or so each group shows "Name — one line"; hovering
      shows the measured description.
- [ ] Rename a group, then Rebuild the groups: your name stays.
- [ ] Merge two groups the model named: the result is named afresh
      shortly after. Merge one you named: it keeps your name.
- [ ] Rephrase while the groups view is open: Rephrase isn't slowed;
      naming waits its turn.
- [ ] With no model (or AI off): plain descriptions, no errors.
- [ ] If "The model reads … as one voice. Merge them?" appears: Decline
      and it stays gone; Accept merges (with the usual warning if the
      voices differ).

**Two fixes you asked for (25 November)**
- [ ] **Listen and mark with a highlight:** highlight a few sentences, then
      Read Aloud ▾ → 👂 Listen and mark. Only those sentences are read and
      can be marked, it stops at the end of the highlight, and your
      highlight comes back. With nothing highlighted, the whole chapter is
      read from the top.
- [ ] **Pause no longer stutters** (Kokoro, and every voice that plays a
      sound file: Chatterbox, VibeVoice, Edge, the basic Mac voices). Read
      Aloud, then ⏸ Pause: silence, with no looping scrap of sound.
      ▶ Resume carries on from where it stopped, a quarter-second earlier
      so no word is clipped. Also try Space while listening and marking,
      and pausing in the short gap between paragraphs.

**The One Improve window (D.2b)**
*Needed before the old screens retire (26 Nov). Your answer, 26 Nov: "everything is working" (all of this group), so retirement can start; the boxes stay yours to tick.*
- [ ] Highlight a sentence or two, right-click ▸ ✨ Improve this ▸ 💡
      Suggestions…: one window, "Improve — …", with tabs 💡 Suggestions ·
      📝 Critique · 🔍 Expand. Suggestions runs at once; the versions list,
      Your version, the changes and the rating row are below the tabs.
- [ ] Click 📝 Critique: the critique is there with no second wait (same
      model call). Click 🔍 Expand: the overly descriptive statements are
      there too, also without a new wait.
- [ ] Right-click ▸ 🔍 Overly descriptive?…: the same window opens on
      Expand. Apply an expansion with **Apply to passage**: "Your text,
      expanded" appears at the top of the versions. Rate it (it can be
      rated now), then ✓ Accept: the passage changes in the chapter, and
      Ctrl+Z undoes it.
- [ ] Edit a version in Your version (✏ edited shows), pick another
      version, come back: your edit is still there, with no question.
      ↺ Reset brings the original back.
- [ ] Rate a suggestion, use 🚫 Avoid a phrase… on a selected phrase, and
      Talk it through ("make it darker"): new versions go to the top.
- [ ] From the Companion: the next-fix card's 💡 More options… and a
      note's 💡 Suggest fix open the window on Suggestions with Focus
      filled; accept from any tab and the note or fix clears. The
      Companion's Expand… and the Critique's "Ways to expand it…" open it
      on Expand.
- [ ] Keys: Ctrl+1 / Ctrl+2 / Ctrl+4 switch tabs, Ctrl+Return accepts,
      Esc closes, Return in Focus regenerates (and does not accept).
- [ ] On the small laptop screen (1024 × 600): the window fits, the middle
      scrolls, Close and ✓ Accept stay in view. Talk it through is a
      closed section there; on a wide window (drag it past 1,200 px) it is
      a column beside Your version.
- [ ] With AI off: Suggestions says there is no model and links to
      🔍 Expand, which shows the word scan.
- [ ] Settings ▸ Features ▸ Improve window: untick it, and the old
      Suggestions and Overly descriptive? windows open exactly as before;
      tick it again for the new one. Rephrase (Ctrl+R, ✨) is unchanged
      until D.2c.

**The One Improve window: Rephrase joins (D.2c)**
*Needed before the old screens retire (26 Nov). Your answer, 26 Nov: "everything is working" (all of this group), so retirement can start; the boxes stay yours to tick.*
- [ ] Highlight a phrase and press Ctrl+R (or ✨ on the toolbar): the
      Improve window opens on ✨ Rephrase, the third of four tabs. The
      line under the tabs says it works on exactly what you highlighted;
      the summary line shows your styles, tone, point of view and Cloud or
      Local.
- [ ] Open ▸ Change options: genre, the seven styles, point of view,
      character voice, the twelve tones with Custom, Cloud / Local are all
      there. Change a few: the summary line follows. Close the window and
      reopen it: the section is open or closed as you left it.
- [ ] Check the Scene (↻ Refresh rebuilds it), then Generate Options: the
      options come in as "Rephrase · concise", "Rephrase · clearer", … in
      the versions list, with Why and the changes from your highlight.
- [ ] Edit one option in Your version, pick another, come back: your edit
      is still there and no "Discard your edit?" question appears.
      ↺ Reset brings the option back.
- [ ] Rate an option and keep editing: the status says "Saving as … after
      you finish editing…", then "✓ Saved as … (edited) for training".
      Rate another Poor, then ✓ Accept it anyway.
- [ ] ✓ Accept: exactly your highlighted text is replaced (not the whole
      sentence), and Ctrl+Z undoes it.
- [ ] Talk it through on the Rephrase tab ("make it darker"): new versions
      go to the top; edits on the earlier ones stay.
- [ ] Switch to 💡 Suggestions in the same window: it runs on the whole
      sentence. Pick a suggestion or a rephrase and accept either.
- [ ] A style flag's hover card ▸ ✨ Rewrite with AI, and the next-fix
      card's 💡 More options… on a style flag: the window opens on
      Rephrase with the flag's hint at the top of Scene.
- [ ] Right-click ▸ ✨ Improve this ▸ ✨ Rephrase with AI…: the same.
- [ ] In a draft window, right-click ▸ ✨ Rephrase with AI…: the whole
      Improve window opens over the draft window (Suggestions and Expand
      work there too); Accept changes the draft and marks it unsaved.
- [ ] ▾ context beside the passage shows the text around it.
- [ ] With AI off: Rephrase says it uses the Python libraries, and
      Suggestions' no-model line links to ✨ Rephrase and 🔍 Expand.
- [ ] Settings ▸ Features ▸ Improve window: untick it, and Ctrl+R opens
      the old Rephrase window exactly as before (with its question); tick
      it again.
- [ ] If you train on your ratings: rate and accept a few rephrases, and
      check they appear in Training Studio ▸ Browse rows as before.

**Voice drift (4.2)** (dropped at its gate: nothing in the app changed)
- [ ] Read the 4.2 brief's *Outcome*: the table, and "Why it fails". Do you
      agree the piece should be dropped (section 3, "4.2: voice drift")?
- [ ] If you want to see the numbers yourself, with the app closed (it only
      reads; about 10 s):
      `venv/bin/python scripts/voice_drift_gate.py --writer --earlier-drafts
      "/Volumes/USB321FD/writing/Adelphus/Adelphus - The Fall/chapters"`.
      Section 4 a) is the test that failed: the model's versions of your
      passages score about the same as your own.
- [ ] Critique ▸ Check readiness: the scorecard has the same columns as
      before (no Voice drift column), and the Improve window's versions
      show their voice fit as before.

**The submission package (9.3)**
- [ ] Publish ▸ Publishing: the list's first entry is 📦 Submission
      package. Choose it: the synopsis is filled in from your plot,
      characters and story memory, with [brackets] where something is
      missing. Is anything in it wrong, or taken from the wrong place?
- [ ] Look at the Query letter, Blurb and Readers and comps the same way.
      The blurb and query should keep the ending back; the synopsis gives it.
- [ ] Readers and comps: tick one or two candidates and type a title of
      your own; then Fill in from the story (More ▾). Both appear, and the
      query letter's "It will appeal to readers of …" uses them once you
      fill it in again.
- [ ] Edit a draft, choose an agent, come back: your edit is there. Then
      Fill in from the story: the new text arrives and More ▾ › Earlier
      versions has your edit; restore it.
- [ ] The status line says where the drafts are kept: beside the project,
      `<project>.submission.json`. Check it is there and that nothing changed
      in the chapters.
- [ ] More ▾ › Export this document… and Export the whole package… (Word):
      open them in Pages or Word.
- [ ] If the book has a novella: the manuscript picker shows, and each has
      its own package.
- [ ] At 1024 × 600 (or a small window): the page scrolls, and Draft and
      More ▾ stay reachable.
- [ ] **The real model trial, with the app closed or the model not otherwise
      in use** (nothing else generating; the on-device model crashed the
      app once when used by two things at a time): with a model set up,
      choose each document and press ✍ Draft in my voice. Does it read like
      you? Does the query name only the comps you ticked, and no sales or
      awards? Is "Where it sits" still the app's figures? Does your earlier
      text appear under Earlier versions?

**A fix you asked for (26 November): Expand no longer keeps you waiting**
- [ ] Right-click ▸ 🔍 Overly descriptive?… (or the 🔍 Expand tab): the word
      scan's statements are listed and highlighted at once, with "The AI is
      checking them…" (or "…once Suggestions is done", when Suggestions ran
      first). When the AI answers, its list takes their place. More ideas
      waits for the AI.
- [ ] Apply one of the word scan's expansions before the AI answers: it is
      kept when the AI answers, and More ideas then works.
- [ ] With the old windows (Settings ▸ Features ▸ Improve window unticked),
      Overly descriptive? shows the word scan at once too.

**Round 6 (26 November)**
- [ ] **Shared-folder warning:** File ▸ Save As, and choose a folder that
      already holds another project's `.writerproj` file. One box: "Another
      project is in this folder", with **Save in New Folder** (the default),
      **Save Here Anyway** and Cancel. Save in New Folder puts the project in
      a new folder named after it (a number is added if that name is taken)
      and leaves the other project alone. An ordinary Save never asks.
- [ ] **Rephrase ratings carry the right style:** in Rephrase (the Improve
      window's tab, or the old window), rate the second or third option.
      In Training Studio ▸ Browse rows, the new row's style is that
      option's ("clearer/…", "elaborate/…"), not always "concise/…". Rows
      from before keep what they had.
- [ ] **Auto-detect from text:** Rephrase ▸ Change options ▸ character
      voice: "Auto-detect from text" is the first entry. Choose it on a
      line of dialogue: the summary reads "Voice: auto-detect" and the
      rephrase is in the speaker's voice.
- [ ] Nothing to try for the grammar fix: it only stops a late result from
      reaching an editor that is being closed. Grammar underlines should
      appear as before.

**The manuscript tree (D.10)**
*Needed before the old screens retire (26 Nov). Your answer, 26 Nov: "everything is working" (all of this group), so retirement can start; the boxes stay yours to tick.*
- [ ] Write: the top row of manuscript tabs and Novellas ▾ are gone. The
      left panel shows 📖 Main Manuscript with its chapters under it, each
      novella as 📘 with its chapter count, and "＋ New novella…" at the end.
      With no novellas, the chapters are still under Main Manuscript.
- [ ] Click a novella's row: it opens, as its tab did. Click a chapter
      under another manuscript: the app switches to it and opens the
      chapter. Arrow keys move through the rows; Enter opens.
- [ ] Right-click a manuscript row: everything the tab's menu had (critique,
      continuity, rename, description, turn main into a novella, drop
      novella, new novella). Right-click a chapter: its old menu, plus
      **Move to ▸**.
- [ ] **On a copy of a project first:** drag a chapter up or down inside
      its manuscript (the same as ↑ ↓). Drag a chapter from the main
      manuscript onto a novella, from one novella to another, and back to
      the main manuscript. Select several and drag them together. Drop one
      on "＋ New novella…".
- [ ] After a move, the status bar says "Moved “…” to …" with **Undo** for
      30 seconds. Press Undo: the chapter is back where it was, with its
      drafts, saved copies, notes and marks.
- [ ] Move a chapter with Move to ▸ too, and check its drafts (right-click ▸
      Drafts…) and its notes in the Companion came with it.
- [ ] While "Editing:" shows a draft, a move is refused with a message
      (section 3 asks whether it should switch back by itself).
- [ ] At 1024 × 600: the tree fits and scrolls, and long names are
      shortened with "…".
- [ ] Settings ▸ Features ▸ Manuscript tree: untick it, and the tab row,
      Novellas ▾ and the chapter list are back exactly as before; tick it
      again.

**Fit and scroll on the screens used most (U.3a)**
- [ ] On the small laptop screen (1024 × 600), or the window made that
      small: Write with the side panel open (Companion, Planner, Feedback)
      fits beside the text with nothing cut off. The line under the text
      ("Words: …", the reading level, the grammar status) shortens with
      "…"; hover for the full text.
- [ ] The Chapter Title box grows to two or three lines for a long title
      and shrinks back.
- [ ] The toolbar's font size shows "12" whole, and the heading box shows
      "Normal" whole.
- [ ] The Companion's note buttons (Go to, Suggest fix, Ask, Dismiss) and
      the scorecard's legend wrap onto a second line in a narrow panel,
      instead of making it wider.
- [ ] World ▸ Hierarchies: the button reads "➕ Add Hierarchy".
- [ ] The Critique in its own window, narrow: "Check the book with the
      model…" wraps, a long manuscript name shortens, and the page scrolls
      sideways instead of cutting things off.
- [ ] A chapter's stage chooser with a long novella name: the heading and
      chapter names wrap.
- [ ] Settings opens within the screen at 1024 × 600, with every page
      whole.
- [ ] At exactly 1024 px with the side panel closed: is 🗣 Read Aloud behind
      the toolbar's ››? (Section 3 asks whether to narrow the chapter
      list to bring it back.)

**Studio cards follow a moved chapter (the small fix, 26 Nov)**
- [ ] Rare to see: it needs two chapters with the same id, one in the
      main manuscript and one in a novella (a chapter copied between
      them). Move the main one into that novella. Its Video Studio cards,
      chapter deck and slide deck still belong to it (Studio ▸ the
      chapter list), and ↶ Undo moves them back with it. Without a clash
      nothing in the Studio changes.

**Fit and scroll on the remaining screens (U.3b)**
- [ ] At 1024 × 600, all five tabs fit, and no window is wider than the
      screen.
- [ ] Video Studio narrow (or in its own window): the toolbar wraps and
      reads 🎤 Slides, 📑 Export, ✨ Refine; widen it and the full words come
      back. Hover the Backends line to read all of it.
- [ ] World ▸ History & Timeline on a small screen scrolls. World in its
      own window: the search, filter and sort row and the Factions buttons
      wrap.
- [ ] A narrow Companion: 💡 Fix, ✓ Beat, ✕; hover each for the full name.
      Wide: Suggest fix, Mark beat done, Dismiss as before.
- [ ] The rating bar, narrow: ⭐ Best and Save (hover: Excellent, Save for
      training).
- [ ] Video Studio: Save and Load on the toolbar, and "+" beside them
      opens Arrange, Clear and Fit (each does what its button did).
- [ ] World ▸ Hierarchies: "➕ Add Hierarchy" reads whole again.
- [ ] Video Studio opens without its side panel: the canvas has the whole
      width. Right-click empty canvas: **Backend status…** and **Hints…**
      each open a small window. ▶◀ brings the panel back; reopen the app
      and it is still open (and stays closed once you close it).
- [ ] The Critique in its own window at 150 %: the verdict's words sit
      under the verdict.
- [ ] The World editors (map event, place, landmark, star system,
      military, magic), the Import guide, Import AI data, the CreativeOS
      launcher and Model Hub open within the screen, with Save / Close
      visible; Model Hub's ☆ stars show.
      *27 Nov: you tried these and they pass.*

**The old screens retired (D.11)** (try on a copy of a project first)
- [ ] Open the app: five tabs, the manuscript tree, no tab row above
      Write; Settings has no Main tabs, Improve window or Manuscript tree
      boxes. Nothing asks a question at start.
- [ ] Ctrl+R, ✨, the right-click ✨ Improve this ▸ entries and a draft
      window's Rephrase all open the Improve window.
- [ ] Analyze ▾ ▸ any entry: the report shows "Run again · Copy" (no
      "Show in a window (old)").
- [ ] Right-click a novella in the tree ▸ "Move main chapters into this
      novella": it asks first (mentioning Undo), moves every main chapter
      with its drafts, and the status bar offers Undo; Undo puts everything
      back.
      *27 Nov: you tried these and they pass.*

**The reverse outline with a model (7.2)** (run the safety check from 0.3
first; one more request per chapter when the book is checked with the
model, about 2–6 seconds on the on-device model)
- [ ] Revise ▸ Critique ▸ "Check the book with the model…", then open a
      chapter's Scene outline ▸: under each scene, the model's scenes (who,
      what happens → what it is for, or "changes nothing?") and "Tension N
      of 5: why". The chart's tension line runs through the chapters.
- [ ] Do the scene readings and tension numbers match your sense of the
      chapters? (On Born in Blood ch. 1 the trial model called all four
      scenes "changes nothing": a misreading; see section 3.)
- [ ] Change a chapter and check it again: its readings are redone; an
      unchanged chapter keeps its stored ones.

**Scene markers (7.4)** (try on a copy of a project first; nothing in
your text changes)
- [ ] Right-click a paragraph ▸ More ▸ 📝 Note or scene break ▸ Scene break
      here: a thin dashed line appears above it; hover for "Scene 2". The
      status bar offers Undo. Right-click it again ▸ Remove scene break.
- [ ] Type or cut text above a marked paragraph: the line follows it.
- [ ] Revise ▸ Critique ▸ a chapter's Scene outline ▸: marked scenes read
      "· marked ✕"; ✕ removes one; the Undo link and Cmd+Z put it back. On a
      chapter checked with the model, "Use the model's scenes" lists the
      paragraphs first, then "Mark these N".
- [ ] The tension chart and the outline show one entry per marked scene.
- [ ] Move a marked chapter to a novella and Undo: the markers go and
      come back with it.
- [ ] File ▸ Export Chapter: 
- [ ] Add Annotation is now under More ▸ 📝 Note or scene break ▸ on the
      right-click (still one click on the toolbar's 📝, and Ctrl+Shift+N).
      *27 Nov: you tried these and they pass.*

**Tension with your chosen model (round 13)** (the app's model, as usual)
- [ ] Settings ▸ the Critique's model: choose Gemma or Cydonia. Then
      "Check the book with the model…": tension lines and the chart's curve
      appear for each chapter.
- [ ] Check again without changing anything: no chapter is rated again
      (fast). Change one chapter: only it is asked again.
      *27 Nov: you tried these and they pass.*

**V.4's real trial (information; nothing changed in the app)**
- [ ] Read the addendum in V.4's Outcome: the side-by-side rewrites, and
      whether "more examples in your own voice" matches what you see when
      you rephrase.
      *27 Nov: you read it.*

**Unreachable windows, the novella move and backups (D.12)** (try on a
copy of a project first)
- [ ] Right-click ✨ Improve this ▸ Suggestions… and Overly descriptive?…:
      the Improve window opens, as since D.11 (the old windows are gone).
- [ ] Right-click the main manuscript in the tree ▸ "Turn main manuscript
      into a novella…": name it; the question says what Undo covers. Yes:
      the novella opens on its first chapter, the main manuscript is empty,
      "Chapters Moved" says so, and the status bar offers Undo.
- [ ] Click Undo within 30 seconds: the chapters and drafts come back to
      the main manuscript; the novella stays, empty (drop it if you like).
- [ ] Right-click a novella ▸ "Move main chapters into this novella": the
      question has the same Undo words.
- [ ] Save a chapter twice quickly (type, Cmd+S, type, Cmd+S), then
      right-click the chapter ▸ Revert to Saved Copy ▸: both copies are
      listed (a "(2)" after one in the same second), and each restores.
- [ ] Read D.12's Outcome list of other actions that can't be undone and
      don't warn: which should warn (section 3)?

**Write's ribbon (D.13)** (try on a copy of a project first)
- [ ] Open Write: four tab names (Home · Review · Insert · Draft) over one
      row; Home shows font, size, B I U, heading style and ✨ Improve. No top row,
      no Chapter Title row; the text starts higher.
- [ ] Bottom row: "Words: N  Total: N" then the reading level and grammar
      status; ◧ Panel still at the right.
- [ ] Review: ✓ Checks ▾, 🗣 Read Aloud, 🔍 Analyze ▾, each with every entry
      it had. Insert: 📝 Annotation, 📋 View annotations, 🎬 Scene break here
      (put the cursor in a paragraph; on a marked paragraph it reads Remove
      scene break). Draft: Editing:, Drafts ▾, ⇅ Split View, then "This
      chapter:" 📄 Draft ▾.
- [ ] With Review or Draft showing, try Cmd+B, Cmd+I, Cmd+U, Cmd+R,
      Cmd+Shift+N and Cmd+Shift+H: each works as before.
- [ ] Pick a tab, switch chapters, quit and reopen: the same tab shows.
- [ ] The ◂ Chapters before the tab names hides and shows the chapter tree.
- [ ] In the tree, double-click a chapter (or select it and press F2):
      edit the title, Enter keeps it; Esc cancels; an empty title is
      refused. Right-click ▸ Rename… does the same. The status bar's Undo
      (or Cmd+Z in the tree) puts the old title back. The new title shows
      in exports and the Critique.
- [ ] Narrow the window (or open the side panel): the row wraps onto a
      second line; nothing is cut off.

**The query letter addressed to your agent (9.3 addendum)**
- [ ] On an agent's page, add a line to Notes such as "Represents: gothic
      and literary horror", and fill in Agency and Email.
- [ ] 📦 Submission package ▸ Query letter: the **To** list (beside the
      document picker) shows "To: no agent chosen" and your agents. Choose
      one: the letter now opens "Dear <name>," and has a line naming their
      agency and what they represent. Is the line's wording right for you?
- [ ] Choose "To: no agent chosen": the letter is back to "Dear [Agent's
      name],". More ▾ › Earlier versions has the addressed one.
- [ ] Edit the letter (a word in the hook), then choose another agent:
      you are asked before only the greeting changes. Say No: nothing
      changes. Choose again and say Yes: your edit is still there, only
      "Dear …," changed, and Earlier versions has the text before.
- [ ] On an agent's page, **Compose Email to Agent**: your mail program
      opens a draft (not sent) to their address, subject "Query: <title>",
      with the letter addressed to them. Close it without sending. Back in
      the package, the Query letter shows that agent in To.
- [ ] Compose Email for an agent with no email stored: the draft opens
      with To empty for you to fill in.
- [ ] At 1024 × 600, with a long agent name: the To list fits on the row
      (the name is cut short; hover shows it in full).

**Undo and warnings (D.14)**
- [ ] On a copy of a project: right-click 📖 Main Manuscript ▸ Turn main
      manuscript into a novella…. Read the question: does it say plainly
      what Undo does and how long it lasts?
- [ ] Wait until the status bar's Undo has gone (30 s), switch chapter a
      few times, then right-click any manuscript row: "Undo the last move
      (3 chapters to Novella 1)" is there. Choose it: the chapters and
      drafts are back, and "Novella 1" is gone from the tree.
- [ ] Do the move again, add a chapter to the novella, then Undo: the
      novella is kept, with your new chapter, and the status bar says why.
- [ ] Move a chapter (Move to ▸ or drag), then File ▸ Save Project (or
      Ctrl+S): the right-click no longer offers Undo. Right-click a
      chapter after a move (before saving): the entry sits under Move to ▸.
- [ ] Try a few deletes: World ▸ a place's Remove, a map item's Delete,
      Plot ▸ a timeline card's Delete, Characters ▸ Remove snapshot, the
      Companion's Story memory Delete, the Planner's ✕ on an event, a
      Feedback ×. Each asks once, names the item, says it can't be undone,
      and Enter (or Esc) keeps it. Too many questions anywhere?
- [ ] Plot ▸ Remove tension / Remove theme: no longer says "You can re-add
      it later". Consistency (Check consistency…): the hint says only the
      open chapter's changes can be undone.
- [ ] Video Studio, on a copy: in a scene, Remove an action with images
      (or Edit it ▸ Delete image). The question says the files go when the
      window closes. Before closing, look in the Studio folder: the files
      are still there; after Close, gone (a picture used elsewhere stays).
- [ ] Checkpoints: restore one on a copy of a project. It still works as
      before, and "Before restore (auto)" is made first.

**The ribbon, polished (D.13b)** (try on a copy of a project first)
- [ ] Open Write: Home · Review · Insert · Draft read clearly, the chosen
      tab bold and underlined; hovering another tints it. Nothing squashed
      at 1024 × 600 or with the text enlarged.
- [ ] Every button on the four tabs has an icon and words: Home's ✨ is
      "✨ Improve"; Insert's scene button is "🎬 Scene break here"; the ◂
      before the tab names reads "◂ Chapters". B, I and U look bold, italic
      and underlined.
- [ ] Hover each control: the tip starts with its name, then its shortcut
      if it has one (for example "Bold (⌘B): …", "Improve (⌘R): …",
      "Annotation (⇧⌘N): …"), then one sentence. Hover a tab name: it says
      what the tab holds. ✓ Checks ▾'s tip says which checks are on.
- [ ] Draft: "Editing:", **📚 Manuscript ▾** (was Drafts ▾: Save the
      manuscript as a new draft, Drop this draft…, Open a draft in its own
      window…), ⇅ Split View, then **📄 Chapter ▾** (was "This chapter:" 📄
      Draft ▾: Save draft, View drafts…, Import from Word…, Export to
      Word…, Clean up formatting). Each entry works as before.
- [ ] Keyboard: press Tab until the tab names have a ring; ← → switch tabs;
      Tab on reaches each control, each with a ring. (On a Mac, turn on
      System Settings ▸ Keyboard ▸ Keyboard navigation first.) With
      VoiceOver on, each control is read by its name.
- [ ] Narrow the window (or open the side panel): the tab names go under
      "◂ Chapters" rather than behind scroll arrows; the controls wrap as
      before.
- [ ] Export ▸ Export Publisher Ready on a project with scene markers:
      each marked scene starts with a centred "#"; a chapter without
      markers looks as before; your text is unchanged.
- [ ] File ▸ Export Chapter / Book on a project with markers: tick "Mark
      scene breaks", export; export again: it is still ticked. Open the
      other project: unticked there. Untick and export: next time it is
      unticked. Cancel never changes it.
- [ ] Review: Read Aloud shows 🔊 (was 🗣) and sits level with Checks and
      Analyze. With no drafts, Split View's message says "📚 Manuscript ▾ ▸
      Save the manuscript as a new draft".

**Where you left off, Feedback and whole tab names (D.13c)**
- [ ] Open a chapter: the row reads Home · Review · Insert · Draft ·
      **Details**, on every tab. There is no blue "Where you left off" line
      above the text or on the ribbon (your follow-up, 27 Nov).
- [ ] Press **Details**: the whole side panel opens on the Companion with
      "Where you left off" open and at the top (even if you had closed that
      section); Details is underlined while it shows. Press it again: the
      panel closes. Open the panel with ◧ Panel: Details is underlined too.
- [ ] The side panel's tab names read **Planner · Feedback · Companion**
      whole (also "Companion (3)") at 1024 × 600 and on a large screen;
      they shorten only if you drag the panel very narrow. The same for the
      main window's 💬 AI Assistant / 📋 Chapter Outline tabs.
- [ ] **Feedback** tab: your feedback (+ Feedback) and Analysis are as
      before, first. Under them: **From the Companion**, **From the
      Critique**, **From the Improve window**, each with a count, folding
      (remembered).
- [ ] Write a few paragraphs until the Companion has notes, and run
      Reader's eye: they show under From the Companion. **Go to** selects
      the passage; **Open in the Companion** shows that note. Dismiss one in
      the Companion: it is gone from the Feedback tab too.
- [ ] Run Revise ▸ Critique on the chapter: its findings that need work
      (check, words, why) and its reports' findings, newest first, show
      under From the Critique; Go to and **Open in the Critique** (on this
      chapter's row). Dismiss one in the Critique: gone here too.
- [ ] Open ✨ Improve on a passage and close it: its critique points and
      versions show under From the Improve window (this session); with data
      collection on, versions you rated or accepted stay. **Open in
      Improve** opens it on that passage.

**Novella Undo and Improve notes kept (D.14b)**
- [ ] Right-click Main Manuscript ▸ Turn main manuscript into a novella…,
      then Undo (status bar or right-click ▸ Undo the last move): the
      chapters go back and the status bar says "“Novella 1” was removed."
- [ ] Do it again, then (before Undo) give the novella something of its
      own: a submission draft (Publish ▸ Submission package), or its
      description changed. Undo: the chapters go back, the novella stays,
      and the status bar says why ("kept: it has submission drafts"). A
      Critique run on it alone does not keep it (round 18b, your answer).
- [ ] Move to ▸ ＋ A new novella… on one chapter, with a description, then
      Undo: the novella goes (the description came with the move; your
      answer: keep it that way).
- [ ] Open ✨ Improve on a passage, get a critique and a version, close it.
      Close and reopen the project: under Feedback ▸ From the Improve
      window they are still there. `<project>.improve_notes.json` sits
      beside the project file.
- [ ] Press **Dismiss** on one: it goes from the list (and stays gone
      after reopening). Change the passage's words in the chapter: its
      notes no longer show.
- [ ] Move that chapter to a novella: its Improve notes show there. Undo:
      they are back with it in the main manuscript.

**Fit and scroll, second session (U.3b)** (round 19; try on a small
screen, or the app's window at about 1024 × 600, and at 150 %)
- [ ] Video Studio ▸ 🎤 Slide editor opens within the screen with Close
      visible. Narrow it: the slide list's ↑ ↓ Remove 🗑 Group wrap, and
      the stitch row reads ↑ Up, ↓ Down, 🗑 Remove (hover: the full
      words); widen it and the full words come back.
- [ ] Edit a group (Slide editor ▸ a group ▸ Edit group…) in a narrow
      window: the audio buttons, the tracks bar and the tray buttons wrap
      instead of running off the right; nothing is cut at the side.
- [ ] A scene's editor and an action's editor: the long hints wrap, the
      Generate rows wrap (🎬 Video clip, 📋 Copy prompt … when narrow), and
      the AI chat's Clear and Apply Last show their whole words.
- [ ] Edit audio on a take: on a short screen the edits scroll and
      Apply / Close stay at the bottom.
- [ ] Training Studio ▸ the corpus library: the bottom buttons wrap,
      shorter (⬇ Download, 📁 Add folder… …) when narrow; Close stays on
      the right.
- [ ] Training Studio ▸ Fix data ▸ any tool (genre scope, prompt fit, Scrub
      rows, variability), the pacing and rephrase pairs, Upload, Import
      from a project, and the corpus quality check: each opens within the
      screen and scrolls, its buttons always visible.
- [ ] File ▸ import an AI package: each mode's name on its button, what it
      does underneath; clicking those words still picks the mode.
- [ ] Write ▸ Advanced search: the eleven type boxes wrap in a narrow
      window. Read Aloud settings, the script maker, Export ▸ Audio and
      the Drafts window open within the screen with their buttons shown.
- [ ] World's editors (faction, fauna, flora, myth, place, technology,
      history event, economy, a military branch) and Map settings open no
      taller than the screen less its menu bar.
- [ ] At full size (1440 × 900 or larger) every one of these looks as
      before.

**One look, third session (D.8)**
- [ ] Training Studio, step 1: "➕ Add Data…" is the only coloured button;
      ✨ Build Training Recipe and 🩹 Fix Data… are plain (still bold).
- [ ] Step 3: "▶ Start Training" coloured, "☁️ Train on Modal…" plain,
      "⏹ Cancel Modal run" red. Step 4: "✓ Done — Save & Close" coloured;
      the rating panel's "💾 Save test" plain (also in the Model Hub, where
      "▶ Run on selected model" is coloured).
- [ ] Add data ▸ Open the corpus library on the laptop (1024 × 600): the
      log is folded under "▸ Download log" and the list shows about three
      rows; click the heading, the log opens; close and reopen the
      library, it stays as you left it. On a big screen it starts open.
- [ ] The corpus library: only "⬇ Download checked" coloured; both
      🎯 Smart Pick buttons still there, now plain; Close and "Check all
      (visible)" plain. A download still shows its progress and log.
- [ ] Fix data's windows (genre scope, prompt fit, near-duplicates, scrub
      rows), Upload, Pacing and Rephrase pairs, Import from a project,
      Smart download: one coloured run / apply button; the delete ones
      red; Close plain. Enter does what it did.
- [ ] The checkpoint manifest: "✓ Save as new draft…" coloured, Cancel
      plain; ✓ Keep and ✗ Reject still turn green and red when picked.
- [ ] The AI assistant: the header bar is a quiet grey (was indigo) with
      Clear, + Arc event and 📌 Remember plain; Send is the coloured
      button; after a reply, ⭐ Excellent, 👍 Good and Skip are plain.
- [ ] Video Studio ▸ a scene's editor and an action: Save is the coloured
      button; the chat's Send is plain.
- [ ] Write ▸ Draft ▸ Revisions (the Drafts window): Close reads clearly
      (white, thin border); Snapshot Current Draft coloured, Delete
      Selected red, the other four plain.

**The worst checks fixed or hidden (P.5)**
- [ ] Open either of your projects: spelling flags as before (they keep
      American-only spelling until you choose). In a new project, type "the
      colour of the theatre" in a chapter written the American way: still
      flagged.
- [ ] New project, a chapter written the British way (colour, realised,
      neighbour, splendour, parlourmaid): none flagged; a typo (recieve,
      colur) still is. "The wind bloweth where it listeth": not flagged;
      "beneth": flagged.
- [ ] "You don't know Dr. Agathon Carver": Agathon not flagged (any project).
- [ ] An existing project with a chapter in British spelling: Critique ▸
      Check readiness shows the line "This book spells the British way …"
      under the verdict. Click "Accept British spellings in this book": the
      flags go, in the editor too; the other project is unchanged. (Or
      "Keep marking them": the line goes and nothing changes.) The next
      day the line does not come back either way.
- [ ] With a model (the app closed for batch runs): the proofreading pass
      no longer flags "missing comma after introductory phrase" or a
      full stop that is already there.
- [ ] Read [miss_rates.md](miss_rates.md) (rules only, with LanguageTool
      now) and [check_scores.md](check_scores.md) (with the P.2 rows); the
      27 Nov model report is [miss_rates_model_27nov.md](miss_rates_model_27nov.md).

**The final sweep (9.1)** (round 23; try it on a copy of each project
first: the sweep only changes text you accept, but it opens every chapter)
- [ ] Put every chapter of a manuscript at Copyedit (scorecard: right-click
      a chapter's name, or the stage in the Companion's header). Critique ▸
      click **Whole manuscript**: "Final sweep: every chapter is at
      Copyedit or later … **Start the final sweep**". With one chapter
      still earlier, the link is not there.
- [ ] Write ▸ Review ▸ **✓ Checks ▾ ▸ 🧹 Final sweep of the book…** with a
      chapter still before Copyedit: one question names it; Cancel changes
      nothing and no stage moves.
- [ ] Start it: the first chapter with copyedit findings opens, the side
      panel on the Companion with Next fixes in view, its line "Final
      sweep: chapter 1 of 12, N left in the book". Accept, Skip, Not a
      problem and the keys work as always.
- [ ] Finish a chapter's findings: "**Next chapter with copyedit
      findings →**" opens the next one that has any (clean chapters are
      passed by). "Next chapter →" on a card leaves the rest of a chapter
      as it is; at the end it is listed under "Still to fix", and its name
      takes you back.
- [ ] In a chapter, Accept a fix, then ⌘Z: the change goes. Leave a chapter
      without accepting anything: its text is exactly as it was.
- [ ] On a misspelling that appears more than once: **Fix all N like
      this…** shows the list (untick any). Afterwards, **The same in the
      next chapter (N more)** opens the next chapter with that word and its
      list; confirm or cancel each chapter.
- [ ] At the end: "The final sweep is done … (N changes in M chapters).
      **What the sweep changed**" opens the Critique's list: each change in
      its sentence (struck out red, new green), with **Go to** and **Put
      back** (Put back goes through the editor: ⌘Z there changes it
      again). Check readiness: the copyedit columns are clear.
- [ ] A chapter at Proof is swept at Copyedit and keeps its Proof stage;
      **End the sweep** puts each chapter's card back at its own stage.
- [ ] End-to-end on copies of both projects (the notes in the brief): move
      a chapter between manuscripts and Undo; both novella moves ("Move
      main chapters into this novella", "Turn main manuscript into a
      novella…") and Undo; mark a scene from the right-click and from the
      Critique's outline ("Use the model's scenes", ✕, Undo), move that
      chapter to a novella and back; export with and without "Mark scene
      breaks"; the chapter's text and its `revision_*.md` unchanged byte
      for byte. Run the 0.3 safety check before and after.

**Project kind and its words (F.1)**
- [ ] File ▸ New Project: one box with **Name** and **Kind**; the line
      under the list says what each kind is. Make a throwaway **Podcast**:
      the tree reads "＋ New season…", the sidebar "Episodes", the title
      bar "… (Podcast)".
- [ ] In that project, right-click a chapter ("Delete Episode", Move to ▸
      "＋ A new season…") and the main manuscript ("Turn main feed into a
      season…"); hover the tree; open ✓ Checks ▾ ("🧹 Final sweep of the
      show…"), the Draft tab ("📄 Episode ▾"), a question box (Turn main
      feed into a season…, then Cancel). Your chapter titles and names
      stay as you wrote them, even one called "Chapter One".
- [ ] Revise ▸ Prose Profile: the **Kind** row at the top of Project
      Targets. Change the kind: "Kind changed to … Nothing is removed.
      **Undo**", and Write follows at once. **Change…** opens the words:
      type "Show" for Chapter (the plural follows), look at Write, then
      **Reset**. **A true story** shows for Novel, Video series and
      Podcast only.
- [ ] Export the podcast: Publisher Ready heads each chapter "Episode N";
      the Word and text exports head a chapter with no title "Episode N".
- [ ] Set the kind back to **Novel**: every word is back as before, and
      a renamed word comes back if you choose Podcast again.
- [ ] **Your two projects** (on copies, safety check before and after):
      they open as Novels with nothing asked; the only new thing is the
      Kind row reading Novel. Save: the project file is unchanged (no
      `project_kind`, `project_words` or `true_story`).
- [ ] Optional: open a Podcast copy in the previous version of the app:
      it opens as a Novel with today's words and keeps the kind when
      saved.

**Export a compilation or one novella (F.14)**
- [ ] **A project with one manuscript:** Export ▸ Publisher Ready goes
      straight to the save box, as before, and the file is the same as
      before. Publishing tab ▸ Publishing Actions: your manuscript's row
      reads "called [Novel]" with the length note under it. Click the
      field: Novel, Novella, Story, Short Story, Collection; or type your
      own word. Export Publisher Ready again: the title page says "A Short
      Story by …" (or your word; "An" before a vowel).
- [ ] **A project with novellas** (a copy; safety check before and
      after): Export ▸ Publisher Ready opens a box. Leave **The open
      manuscript** and press Export…: the file is the one you got before.
- [ ] **Another on its own:** pick a novella, set **Call it** (look at the
      line under it: its words and "usually called a …"), Export…: its own
      title page, its own word count, only its chapters. Export it again:
      the word is remembered for that novella only.
- [ ] **The whole project, as a compilation:** untick one manuscript, put
      a novella first (drag, or Move up), give it a title, Call it
      Collection. Publisher Ready: one title page "A Collection by …" with
      the total words, a Contents page, then each part on a new page (its
      title, "A Novella", about N words) and its chapters, numbered from 1
      in each part. Kindle: the book opens with one table of contents,
      each part holding its chapters. Word Document: the same order.
- [ ] File ▸ Export Chapter / Book: under **Entire book**, the same
      choice; try the compilation as RTF or plain text.
- [ ] Nothing changed in your chapters; the project file saves as before
      (no new keys). The box opens again with your last compilation.
- [ ] Optional: a Podcast copy with seasons: the box says "The open
      season" and offers Season, Show, Collection.

**Checks by kind (F.2)**
- [ ] Revise ▸ Prose Profile in **your two projects** (on copies, safety
      check before and after): under Words, **Checks** reads "32 of 32
      on, as a Novel starts". Open the Critique: the same columns and
      results as before, and nothing is checked again that was cached.
- [ ] Make a throwaway **Journalism** project with a chapter of text:
      Checks reads "18 of 32 on, as Journalism starts". **Change…**: the
      unticked boxes are the fiction ones (Overly descriptive, Dialogue
      fits the speaker, Dialogue problems, Point-of-view slips, Scenes
      that change nothing, …); hover one: "Journalism starts with this
      off." Check readiness in the Critique: no dialogue or point-of-view
      column cell, and the note says "14 checks are off for this project
      (Revise ▸ Prose Profile ▸ Checks)." Open **Reports to run** (the
      Detailed critique section): Pacing, Tension & Stakes, Plot &
      Promises, Dialog, Canon and Worldbuilding are unticked.
- [ ] In that project tick **Dialogue fits the speaker** and untick
      **Clichés**: the line says "…, set by you"; the Critique and the
      Companion's next fixes follow. Change the kind to **Novel**:
      Dialogue stays on, Clichés stays off, every other check comes back
      on. Undo: back to Journalism, Clichés still off (Dialogue, now the
      same as a Novel starts, follows the kind again: F.0 §5). **Reset**:
      back to how Journalism starts.
- [ ] A **Podcast** (or Video series): "31 of 32 on, as a Podcast starts";
      only Pacing for the genre is off, every story check is on, every
      report is ticked. Tick **A true story**: nothing changes.
- [ ] In a Novel copy, untick one check (say Sentence variety), check
      readiness, then tick it again: its results come back without a new
      check; the line returns to "as a Novel starts".

**Runtime and targets (F.3)**
- [ ] **Your two projects** (on copies, safety check before and after):
      the Write screen's bottom bar still reads "Words: N" and "Total: N";
      Revise ▸ Prose Profile has no Length row; the Critique's Chapter
      length and Manuscript length and the Publishing tab's line say what
      they said before; no `.kind.json` appears beside the project.
- [ ] Make a throwaway **Podcast** with a chapter of script: a
      `## Cold open` heading, `HOST: Welcome back.`, a `[MUSIC: low drone]`
      line and some prose. The bar reads "Words: … · about N min": the
      minutes leave out the heading, the cue and "HOST:" (the word count
      does not). Hover the manuscript in the tree: "… words, about N min".
- [ ] Revise ▸ Prose Profile ▸ **Length**: "Pace 150 words a minute ·
      Each episode no target · Each season no target" and the show's
      line. **Change…**: set the pace to 130 (the minutes grow), Each
      episode 18 to 25. The bar adds "target 18–25 min". Check readiness
      in the Critique: hover the Episode length cell: "… N min short of
      your target of 18–25 min for each episode. Information only." The
      readiness figure does not change. Publish ▸ Publishing: the
      season's line is beside its target, not the novel ranges.
- [ ] Close and reopen the project: the pace and targets are kept
      (`<project>.kind.json` beside the project file). **Reset**: back to 150 and no
      targets.
- [ ] Change the kind to **Journalism**: the bar says "about N min to
      read", the Length row is in words (Each article 800 to 1,200) with
      no pace. Back to Podcast: your minutes targets come back. Back to
      Novel: no minutes anywhere.

**Speakers and cues (F.4)**
- [ ] **Your two projects** (on copies, safety check before and after):
      a line you write with brackets or a colon (`[sic]`, `Note: …`,
      even `[B-ROLL: x]`) looks, reads aloud, counts and is checked as
      before; right-click ▸ More has no 🎬 entry; Insert ▸ 📝's arrow
      has its two entries only; Ctrl+Shift+K does nothing; nothing new
      appears beside the project file.
- [ ] Make a throwaway **Podcast** (characters: add "Walt Hensley") and
      paste a script: `## Cold open`, `NARRATOR: Nobody saw the truck
      leave.`, `[B-ROLL: the pier at night, rain]`, `Walt: I told them
      twice. [MUSIC: low drone fades in] Nobody wrote it down.`, `HOST:
      Welcome back.`, `[AD BREAK]`. The cues are grey italics, the labels
      grey; a misspelling inside a cue is not underlined, one in the prose
      is. "Note: the bridge was closed" stays ordinary text.
- [ ] Put the cursor in a paragraph and press **Ctrl+Shift+K** (or
      right-click ▸ More ▸ 🎬 Cue or speaker ▸, or Insert ▸ 📝's arrow):
      **B-roll** types `[B-ROLL: ]` with the cursor inside; highlight a
      few words and choose **Music**: they become `[MUSIC: …]`.
      **Speaker ▸ Host**, then **Walt Hensley** (it writes `WALT:`), then
      **No speaker**: only the label changes. Ctrl+Z undoes each.
- [ ] **Cue list (N)**: each cue with its time ("0:42  B-roll: …") and
      its section on hover; click one: it is selected in the text.
      **Copy cue list** and paste it into a note: time, kind, words,
      section, one per line.
- [ ] **Read Aloud** the chapter, then **Listen and mark** it: neither
      says "B-roll", "Host" or the headings. Export audio file… the same.
- [ ] The bar's "Words: N · about M min": N now counts the spoken words
      only (so do Total, the tree's hovers and the Prose Profile's Length);
      the Critique's Episode length the same.
- [ ] Close and reopen, export to Word, import that Word file into a
      chapter: every cue and label is still there, as typed.
- [ ] Change the kind to **Novel**: the line under the Kind row adds
      "Cues and speaker lines stay in the text, as ordinary text."; the
      script is plain black text, counted and checked as prose. Undo: grey
      again.

**A chapter's video in the Studio (F.10)**
- [ ] **Your two projects** (on copies, safety check before and after):
      open each; the tree shows no ▶ anywhere (even beside chapters that
      have Studio cards from before); the Studio's cards look as before;
      close without doing anything: nothing new beside the project file.
- [ ] Save a throwaway project, right-click a chapter ▸ **▶ Add a
      video…** and choose a short video. The app switches to the Video
      Studio on that chapter, the new card is selected, and the status
      line says what to do next. Back on Write: **▶** beside the chapter;
      hover it.
- [ ] Look in the project's folder: the video is copied into
      `<project>_video_studio/scenes/<card id>/` as `upload_001_…`; your
      own file is where it was, unchanged.
- [ ] Right-click the chapter again: **▶ Video ▸** with **Open “…” in the
      Studio**, **Add another video…** and **🎞 Arrange, transitions and
      voice-over…**. Add a second video; both open from there.
- [ ] **🎞 Arrange, transitions and voice-over…**: the chapter's cards in
      order; move one with ↑ Up / ↓ Down, pick a transition into the
      second, set a length, open the voice-over editor. Close and reopen
      it: your changes are kept. **Export MP4…** (ffmpeg installed): the
      file plays with the transitions and voice-over; the box says the
      videos' own sound is not in it (section 3). Export again with the
      same name: the save box asks before replacing it.
- [ ] Double-click a video's card: its editor, with "The video for
      “…”." in the description (in a Podcast or Video series with cues,
      the chapter's cue list with times under it).
- [ ] In the Studio, right-click the empty canvas ▸ **▶ Add a video…**:
      on a chapter, a card for it; on "All chapters", the project's own
      video (no ▶ in the tree).
- [ ] Rename or move the copied file away, then right-click the chapter ▸
      ▶ Video ▸ Open: the card says **⚠ file missing**, the status line
      names the file; the card and chapter are kept. Put it back: the note
      goes.
- [ ] Move the project folder somewhere else and open it: the videos are
      still found (looked for in the project's own Studio folder).
- [ ] Drag a chapter with a video to a novella and back (and Undo): the ▶
      and the card stay with it.
- [ ] Delete a video's card in the Studio (it asks): your own file and
      the chapter are kept; the ▶ goes when it was the last.
- [ ] A Video series project: the same, in its words ("Delete Video"
      beside ▶ Video ▸). At 1024 × 600 and 150%: the deck editor fits,
      long names elide or wrap.

**Checks for the ear (F.5)**
- [ ] In a new **Podcast** (or Video series) project, open ✓ Checks ▾ ▸
      Style checks: at its foot, "For the ear (scripts read aloud):" and
      five switches; **Too long for one breath**, **Reads badly aloud** and
      **Losing the thread** are ticked, **Hard to say** and **Could be
      misheard** are not. Hover each: how it scored on the marked scripts
      and why it starts the way it does.
- [ ] Write a narrator's line of 30 words or more, a line with "$40m",
      "15%" and "e.g.", and one with an aside in brackets. Open the
      Companion's **Next fixes** and press 🎯 Find the next fixes: the
      long line, the figures and the bracket are on the card, with "say it
      this way" as the suggestion for the figures. Accept one.
- [ ] Turn on ✓ Checks ▾ ▸ **Style**: the same flags are highlighted in the
      text. Hover one: the card, its suggestion, **Fix all** for a figure
      used twice, and **Not a problem**.
- [ ] Put a long cue in the script (`[B-ROLL: …]` of 30 words, with "50%"
      in it) and a speaker label before a line: neither is flagged, and
      the label's word is not counted in the line's length.
- [ ] Tick **Hard to say** and **Could be misheard**: "six slick ships
      slipped", "asked strangers", "can't sell", "Fifteen percent" are
      flagged. Do the flags help, or mostly get in the way (section 3)?
- [ ] Open a chapter: the Next fixes card starts "Listen first: 🔊 Read it
      aloud · 👂 Listen and mark". Click each: Read Aloud starts (pause and
      resume as on the toolbar); Listen and mark starts, M marks a
      sentence, and the marks become notes as before.
- [ ] Change the project's kind to Novel (Revise ▸ Prose Profile ▸ Kind):
      the ear checks you did not change go unticked; one you ticked by
      hand stays. Change it back: they come back.
- [ ] A **Novel** project: Style checks lists the five, unticked, with
      their counts; the Next fixes card reads as before; nothing is
      highlighted until you tick one.
- [ ] Review the marks in `benchmark/spoken/marked.json` (each says why):
      do you agree with the judgment calls (Walt's "can't", "next
      street", "thirty years", the spoken list)? Then
      `venv/bin/python scripts/score_ear_checks.py` shows the scores
      again.
- [ ] At 1024 × 600 and 150%: the card's first line wraps in a narrow
      Companion; the Style checks menu shows all five (it scrolls or
      splits into columns when the screen is short).

**Hook and retention (F.6)**
- [ ] In a **Podcast** (or Video series) project, open Revise ▸ Critique ▸
      Detailed critique ▸ Reports to run: **Hook & Retention** is there,
      ticked, after Worldbuilding Analysis. Hover it: what it looks at, in
      your kind's words (listener, episodes). Hover **Pacing**: it says the
      pacing in minutes is in Hook & Retention.
- [ ] Untick every report but Hook & Retention and press Run Critique on
      an episode, with no model chosen (or "dashboard only" ticked): a
      **Hook and retention** tab opens with five parts: The opening, The
      promise kept, Pacing in minutes, Between episodes, The ending. The
      times read as m:ss at your pace (Revise ▸ Prose Profile ▸ Length).
- [ ] An episode that opens on a description with no question: "No
      question, turn or reveal in the first 30 seconds" is a major issue.
      Put a question in the first two sentences and run again: it is gone,
      with "Hook at 0:04, a question".
- [ ] A cold open that starts with `[MUSIC: …]` and a speaker label: the
      opening is judged on the first spoken words, and the times leave the
      cue out.
- [ ] A long middle (over 150 words at 150 a minute) with no question, turn
      or reveal: "1:10–2:40 (1 min 30 s) with no question, turn or reveal",
      with a ↗ link that opens the episode there.
- [ ] Episode 2 without "Last week …" in its first 30 seconds: "No way in
      for someone new" (a minor issue). Episode 1 is not asked.
- [ ] The measures (promise kept, nothing pointing on, no close) are listed
      as "A measure, not an issue", with how each scored. Do they help, or
      should they go (section 3)?
- [ ] With a model chosen: the tab adds "The model's reading (one reader's
      view)": the hook yes or no, what the opening promises, and whether the
      ending keeps it, with your story promises (Story ▸ Plot ▸ Promises)
      beside them. A "no" is listed as "The model: …".
- [ ] Save the critique, load it again, and look in the critique history:
      the Hook and retention tab comes back.
- [ ] Open the episode's row in the scorecard ▸ Scene outline: each scene
      ends "· 0:24–2:08, 1 min 44 s".
- [ ] Change the kind to Novel: the box goes (and a Novel's Critique, its
      reports and its outline are as before). Untick it in a Podcast, change
      to Video series: it stays unticked.
- [ ] Review the marks in `benchmark/spoken/hooks.json` (15 scripts, each
      part marked); then `venv/bin/python scripts/score_hook_checks.py`
      shows the scores again.
- [ ] At 1024 × 600 and 150%: the box sits in the reports grid; the tab's
      lines wrap.

**Video and podcast packages (F.11)**
- [ ] In a **Podcast** project with a few episodes (a `## heading` or two
      in each, a speaker label or two, a `[MUSIC: …]` cue), open Publish ▸
      Publishing: the list's first entry reads **📦 Podcast package**. Click
      it: "Podcast package", a document list (Episode title, Summary, Show
      notes, Speakers, Transcript) and a **For** list ("…: whole season",
      "1. …", "2. …"), on your first episode.
- [ ] **Show notes:** the summary, then "In this episode" with a time for
      each heading (the first at 0:00), then the speakers. Change your pace
      (Revise ▸ Prose Profile ▸ Length) and press ✍ Fill in from the script
      (or Draft in my voice): the times move. The status line says how long
      the episode runs and how the times were worked out.
- [ ] **Speakers:** each speaker in order, with a character's full name
      and a line about them, and [brackets] for Host and Guest.
- [ ] **Transcript:** what is said, with the speaker labels and headings,
      no cues. Your script is unchanged.
- [ ] Choose "…: whole season" in For: each document for the season
      (episodes in order, where each one starts, the whole transcript).
- [ ] In a **Video series**: 📦 **Video package** with Title options,
      Description, Tags, Timestamps, Thumbnail text, Pinned comment and Cue
      list. The Description ends with "Chapters" and the times; the Tags
      stay under 500 characters (the status counts them).
- [ ] **Correct the times by hand:** in Timestamps, change a time and go
      to another document and back: your times stay. Open Description and
      press ✍ Fill in from the script: it uses your times. Add a heading to
      the script and open Timestamps again: your text is kept, and the
      status says the script has changed and how to bring it up to date;
      the button does, keeping your times in More ▾ › Earlier versions.
- [ ] A document you have **not** touched (say the Cue list) follows the
      script by itself when you add a cue.
- [ ] Give a chapter a video (▶ Add a video…, F.10): the Timestamps status
      says how long the video runs beside the script's estimate.
- [ ] With your model set up: **Draft in my voice** on Show notes,
      Summary, Description, Title options. Check nothing is invented (no
      guest, link or figure the script doesn't hold), the times and
      speakers under the model's text are the app's, and Earlier versions
      holds the filled-in text. On Timestamps, Cue list, Speakers and
      Transcript the button says ✍ Fill in from the script and More ▾'s
      model entry is greyed.
- [ ] More ▾ › Export this document… and Export the whole package…: Word
      or text; the package has a title page ("Night Shift: Cold Case").
- [ ] **Export ▸ Export Transcript** (Podcast) and **Export ▸ Export
      Script** (Video series), in Publisher Ready's place (the toolbar's
      Export does the same): the transcript leaves the cues out, the script
      keeps them. With seasons, the box asks what to export first.
- [ ] Change the kind to Novel: the entry is 📦 Submission package again
      with your synopsis and the rest as before, and Export Publisher Ready
      is back. Change back: your podcast documents are still there.
- [ ] Restart the app with a synopsis you wrote, open the package: your
      synopsis is there (before this round it was emptied and refilled).
- [ ] At 1024 × 600 and 150%: the For list elides a long title (the full
      one on hover), the status wraps, Draft and More ▾ stay in view.

**Sources list (F.7)**

Use a **Journalism** or **Editorial series** project (or tick "A true
story" on a Video series or Podcast in Revise ▸ Prose Profile ▸ Project
Targets). Take a checkpoint first.

- [ ] Revise ▸ **Attributions**: Filter by starts on **Sources**, with
      "No sources yet…" in the right. Press **＋ New source**: a source is
      added and the cursor is in its Name. Fill in Name, Kind, Who or what,
      Date, How to reach it, untick or keep **On the record**, and Notes.
      Choose another source and come back: everything is as you typed it.
- [ ] Put a web address in How to reach it: **Open** appears beside it and
      opens your browser (the app itself fetches nothing).
- [ ] On **Write**, highlight a quote or a claim, right-click ▸ **🔗
      Source** ▸ your source. The words get a faint blue tint and a thin
      line, and a mark in the margin. Right-click with nothing highlighted
      somewhere else: no 🔗 Source entry.
- [ ] Highlight other words ▸ 🔗 Source ▸ **＋ New source…**: name and
      kind only; Link. The new source is on Attributions with this place
      under it.
- [ ] **Edit around a link:** type a line above it, and a word inside the
      quote. Save, switch chapters and back: the link covers the new words
      (Attributions shows them, on the right line). Cut the quote and paste
      it further down; save: the link went with it.
- [ ] **Delete the linked words** and save: the link is gone, quietly; the
      source is still on the list.
- [ ] Right-click on linked words ▸ 🔗 Source ▸ **Open “…”**: Attributions
      opens on that source. Click the margin mark: the same. **Unlink**:
      the link goes, the words stay.
- [ ] On a source's page, **USED IN**: click a place; Write opens that
      chapter (in a novella too) with the words highlighted.
- [ ] More ▾ ▸ **Delete source…**: the question names it, says how many
      places link to it, and that your text stays; Cancel keeps it. Delete
      one: its links go, your text is unchanged.
- [ ] More ▾ ▸ **Copy the list** and **Export the list…**: no phone
      numbers, no notes; an off-the-record source reads "Unnamed source"; a
      web link's address is there.
- [ ] Save, close, reopen: the sources and the links are there. Beside the
      project file is `<name>.sources.json`; the project file has no
      notes or contact details in it.
- [ ] Change the kind to Novel: Attributions has no Sources entry (its
      links still show under All as attributions) and the words are plain.
      Change back: everything is there.
- [ ] **A Novel** you already have: Attributions and the right-click are
      exactly as before, and no `.sources.json` appears.
- [ ] At 1024 × 600 and 150%: the source's page scrolls, the list's
      columns elide, ＋ New source and More ▾ stay in view.

**Unsourced claims (F.8)**

Use a **Journalism** or **Editorial series** project with a few sources
(F.7). Take a checkpoint first.

- [ ] On **Write**, type or paste a paragraph with a figure ("$40
      million"), a date ("on March 3, 2025"), a quote of four words or more,
      "according to …", "the largest in the county's history" and "Councillor
      … accused …". Each sentence gets a **dotted line**, with ✓ Checks ▾ ▸
      Style off. An opinion ("the worst decision"), a question, a scene
      ("It was a grey morning") and your own "I …" sentences are not marked.
- [ ] ✓ Checks ▾ ▸ **Style checks**: at the foot, "For a true story:" ▸
      **Unsourced claims (n)**, ticked, its tip saying how it scored. Untick
      it: the lines go at once. Tick it again.
- [ ] Rest the pointer on a dotted line: the card says **Unsourced claim**,
      what it found, and "The app does not say whether it is true."; then
      **Link a source…**, **Not a claim**, **Common knowledge**, and
      More ▾ (Ask, Rewrite with AI, Ignore).
- [ ] **Link a source…**: the claim's words are highlighted and the 🔗
      Source list opens under them; choose a source: the line goes. Link
      "said …" in a quote's sentence instead: the quote's line goes too (a
      link anywhere in a sentence covers it).
- [ ] Rest the pointer on linked words: "🔗 Source: <name> (<kind>)".
- [ ] **Common knowledge** on one ("in 1945"), **Not a claim** on another:
      both go, here and in every chapter with the same words, and stay gone
      after you close and reopen the project.
- [ ] Companion ▸ **Next fixes**: the open claims are offered at the line
      stage; Not a problem there works as Not a claim.
- [ ] Revise ▸ **Critique** ▸ Reports to run: **Claims** is ticked. Run it
      without a model: the Claims tab says the app never says whether a
      claim is true, then **Still open**, **Sourced** (with each source's
      name; "Unnamed source" off the record) and **Answered**; each ↗ goes to
      the sentence.
- [ ] In the Claims tab, **Copy the claims list** and **Export the claims
      list…**: Markdown with every chapter run, no links, the same first
      line. Is it what an editor or a lawyer needs?
- [ ] **With your model** (Settings, the Critique's model), run Claims
      again: "Claims in plain sentences: the model's reading" lists
      sentences the scan missed ("Nobody on the council had read it").
      Are they right?
- [ ] A **Podcast** or **Video series** ticked "A true story": Unsourced
      claims and the Claims box are there, unticked; a `[NOTE: source?]`
      cue is never marked. Not ticked: neither is there.
- [ ] **A Novel** you already have: no Unsourced claims in the menu, no
      Claims box, no dotted lines, every card as before.
- [ ] At 1024 × 600 and 150%: the card wraps and shows its four controls;
      the Claims tab scrolls.

**Real people and the timeline (F.9)**
- [ ] Open a **Journalism** project (or tick "A true story" on a Podcast):
      Story's inner tab reads **People**, and Story ▸ Plot's first tab
      **📍 Timeline**. Untick: **Characters** and **📍 Plot Events** come
      back at once.
- [ ] Story ▸ People, a person: a **Real person** group under Basic
      Information: **Role in the story**, **On the record**, **Source**,
      and (video or podcast) **Say it as**. Type in each, open another
      person and come back, close and reopen the project: all kept.
- [ ] **Source** ▸ **＋ New source with this name**: Revise ▸ Attributions
      ▸ Sources lists them, as a Person. Delete that source there: the
      person's Source reads "(source deleted)".
- [ ] A person's page has no **Story Arc Engine** and no **Backstory**,
      and a line says they are hidden and kept. Untick "A true story": they
      are back with what you wrote in them.
- [ ] Story ▸ Plot ▸ Timeline ▸ **Edit** an event: **When it happened**:
      type a date (1962-03-04, March 1962, 1962) and see "Read as …"; tick
      the chapters that tell it and its sources; Save.
- [ ] The Timeline **By date**: events in the order they happened, each
      with 📅 its date and "Told in: … · Sources: …"; undated ones under
      **No date yet**. **By act**: today's view with ↑ ↓, the dates still
      on the cards. Is By date the right start?
- [ ] Write a sentence that gives an event another year ("When the dam
      failed in 1963") or the wrong order ("Two weeks after the audit came
      out, the council voted…"): the event's card shows ⚠ with the chapter
      and the words, and Revise ▸ Critique's **Continuity** lists it ("Read
      against your timeline …"), with or without a model.
- [ ] Unsourced claims (F.8): "Shaw accused the clerk…" is now marked when
      Dana Shaw is one of the People.
- [ ] **A Novel** you already have: Characters and Plot exactly as before.
- [ ] At 1024 × 600 and 150%: a person's page and the event editor
      scroll; the Timeline's lines wrap.

**Article export (F.12)**
- [ ] Make (or open) a **Journalism** or **Editorial series** project, open
      a part, and open **Export**: the entry reads **Export Article** where
      Publisher Ready was (the toolbar's Export does the same). Set the kind
      back to Novel: Publisher Ready is back.
- [ ] Export Article: the box offers **The open part** (chosen) and **The
      open series**; with a second series also **Another on its own** and
      **The whole project, as a compilation**. No "Call it". Export… then
      the save box: Markdown, Web page (HTML), Word.
- [ ] Open the Markdown file: the headline once, the standfirst in
      italics, "By … · today's date", your subheads one level down, your
      links, `>` quotations and lists kept, `* * *` for a scene break.
- [ ] Open the HTML in a browser, and paste it into your newsletter
      editor: headings, links, quotations and the pull quotes come through
      in its own look. Open the Word file in Word or Pages: single spacing,
      no title page, links you can click.
- [ ] Link a source to some words (Revise ▸ Attributions, or 🔗 Source on
      the words): a web-link source becomes a link on those words; every
      source the part uses is listed at the end under **Sources**. An
      off-the-record source reads "Unnamed source"; nothing you typed in
      How to reach it or Notes appears.
- [ ] Publish ▸ Publishing: the first entry reads **📦 Article package**.
      The For list has each series ("whole series") and each part. Fill
      in **Standfirst**, change the **Byline**, set a **Date**, and copy a
      sentence or two into **Pull quotes** (one per line). Export again:
      each is in the article, the pull quotes after the paragraph that
      holds them; anything still in [brackets] is left out.
- [ ] With your model set up: Standfirst ▸ ✍ **Draft in my voice**. It
      says only what the part says; your earlier text is in More ▾ ▸
      Earlier versions. (Byline, Date and Pull quotes are never drafted.)
- [ ] Export the **whole series**: the series' title, standfirst and byline
      once at the top, each part under it, one Sources list at the end.
- [ ] Type a name the app gives an extension to (for example "Mine" when
      Mine.md exists): it asks before replacing it.
- [ ] **A Novel** you already have: Export menu, Publisher Ready and the
      submission package exactly as before.
- [ ] At 1024 × 600 and 150%: the box fits (a long part title is cut short
      with …), and the package's status line wraps.

**The series page (F.13)**
- [ ] Open a Podcast or Video series (or set a copy's kind in Revise ▸
      Prose Profile) and go to Revise ▸ Critique. The scorecard's first
      four columns are **Progress: Status, Length, Video or link, Publish
      date**, and above the table: "What's next: … · 1 of 3 episodes
      published".
- [ ] Click a **Status** cell: Planned, From its stage, Recorded,
      Published, and Stage ▸. Mark one episode Published and one
      Recorded; close the project, open it again: they are kept. "What's
      next" moves on.
- [ ] Put a chapter at **Copyedit** (Stage ▸, or right-click its name):
      its status reads **Revised**. A chapter with no text reads Planned.
- [ ] Click **Video or link** ▸ Type the link…: a 🔗 shows; 🔗 Open the
      link opens it in your browser. A chapter with a video in the Studio
      (F.10) shows ▶ and "Open “…” in the Studio" in the same menu.
- [ ] Click **Publish date** and type "1 December 2026": it shows "1 Dec
      2026". Type "next Tuesday": it says it can't read it and changes
      nothing.
- [ ] **Length** shows minutes for a video or episode; hover it: the words,
      the time at your pace and your target beside it (Prose Profile ▸
      Length).
- [ ] A **Journalism** or Editorial series project: the status reads
      **Filed** for recorded, the column is **Link**, and the Publish date
      is the same as the Article package's **Date** (set one, look at the
      other).
- [ ] Move an episode to another season (Write ▸ the tree ▸ Move to): its
      status, link and date go with it. Undo puts it back.
- [ ] **A Novel** you already have: the scorecard as before, with **Show
      status, length, video and date** at the end of the legend's row.
      Click it: the columns appear ("chapters published"); **Hide the
      status columns** takes them away.
- [ ] At 1024 × 600 and 150%: the four columns stay first, the table
      scrolls sideways, the What's next line wraps.

**Voice profiling's own model (V.6)** (try the server part with the app
open on any project; nothing is written until a profile is)
- [ ] Settings ▸ 🎯 Per-Task Models: a **Voice profiling** row sits
      between Critique & analysis and General chat / lookup, on
      (default). Hover it: it says what it covers and what (default)
      keeps.
- [ ] Open any task's list: **A server…** is at the foot, under "Your own
      server"; "My model server" (the app-wide one) is still there.
- [ ] On the Voice profiling row choose **A server…**. Enter your Qwen
      server's address (e.g. `192.168.1.50:8080`) and click **Test**: "✓
      Connected. Models: …" and the Model name list fills. Pick the 122B
      model (blank = the server's default), a key only if it asks for one,
      **OK**, then **Save**. The row reads "Server: … on …". Reopen
      Settings: it is still there. Leave Writing & rephrasing and Critique
      & analysis on Gemma.
- [ ] Test with a wrong address: "✗ Couldn't reach the server …", and the
      box stays usable.
- [ ] Training Studio ▸ 🔎 Browse rows… ▸ Source: rated rewrites, by
      voice. Unnamed groups get names from Qwen; then right-click ▸
      **Write the voice profiles with the model**. Each group gets a 📝 row
      (Diction: …) and "📝 Your voice overall" appears above the groups;
      hover for the whole description and "Written by qwen…".
- [ ] Right-click a group ▸ **Edit voice profile…**, change a line, OK: the
      row says "· your words". Ctrl+Z puts it back. Edit it again, then
      right-click ▸ **Rewrite it with the model…**: you are asked first;
      Cancel keeps your words.
- [ ] Rephrase a passage in Teller County or Born in Blood: the console
      shows the prompt starting with "THIS VOICE IN WORDS".
- [ ] Check a chapter with dialogue with the model: "Dialogue fits the
      speaker" is judged by Qwen (the server's log shows the request); the
      other checks by Gemma as before.
- [ ] Turn the Qwen server off and write the profiles again (or rephrase):
      the status bar says once that another model stood in; nothing hangs.
- [ ] Set Voice profiling back to (default): names, the Critique and
      rewrites work as before; profiles already written stay and are used.

**Sweep for the new kinds (F.15)** (try on a copy of a project, or a new
one of each kind: File ▸ New Project ▸ Kind; nothing is written to a
Novel. Before trying it on a real project, take a checkpoint and run the
safety check, which now covers every side file:
`venv/bin/python scripts/check_project_safety.py "<project file>"`)
- [ ] Open a Podcast (or set a copy's Kind to Podcast in Revise ▸ Prose
      Profile). Go through Write, Story, Revise ▸ Critique, Prose Profile,
      Attributions, Publish and the Studio: no "Chapter", "Novella",
      "Manuscript" or "Book" left anywhere you look (the Critique's
      introduction, the scorecard's verdict line and note, the list under
      the table, "Check the season with the model…", Feedback's empty
      notes, the Studio's "All episodes"). Set the Kind back to Novel:
      every word is as it was.
- [ ] In the Critique, click a part's row: the list under the table reads
      "Show in episode", "For this episode's full reports…"; the words you
      wrote (a flagged word, the sentence around it, a planned event) are
      exactly as you wrote them.
- [ ] Publish ▸ Publishing in a Podcast, Video series, Editorial series or
      Journalism project: no agent / self list; each season's length and
      its title-page word are still there. Set the Kind to Novel: the list
      is back with your route.
- [ ] A Podcast's scorecard: "Episode length (min)" and "Season length
      (min)" head the length columns. In an Editorial series, Write's bottom bar
      reads "Total: … · about N min" (the open part's line keeps "to read").
- [ ] A true-story Podcast or Video series: give a person a **Say it as**
      (Story ▸ People), then Read Aloud a line with their name: it is said
      that way. Publish ▸ 📦 Podcast package ▸ Speakers ends with "How to
      say the names"; the show notes don't mention it.
- [ ] Type `## Cold opne` as a heading in a script: "opne" is underlined;
      cues (`[B-ROLL: …]`) and speaker labels still are not.
- [ ] In Journalism, find the next fixes on a part with an unsourced claim:
      the card's line has **Link a source…**; click it: the claim is
      highlighted and the sources list opens under it.
- [ ] Run the Claims report with your model: its model part says "On
      marked passages 7 of its 26 picks were claims (27%) …". Run Hook &
      Retention with your model on an episode: it says the model's scores,
      and a "no hook" from the model is listed as a note, not an issue.
- [ ] Revise ▸ Prose Profile in Journalism: "This chapter" shows sentence
      length, variety and "In quotation marks" as information ("no fiction
      guide for an article"); a Novel's rows are as before.
- [ ] Revise ▸ Critique's series page in a Podcast: hover a part's Status:
      it says which package documents have words ("Podcast package: Episode
      title ready; not yet: Summary …").
- [ ] At 1024 × 600 and at 150%, open Write in its own window beside
      another screen in an Editorial series: nothing is cut off.
- [ ] Optional: run the harness (it draws every screen of each kind and
      checks the words): `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens` ends
      "RESULT: no problems"; the `kinds_*` images show each kind.

**Other formats (planned; nothing built)**
- [ ] Read README decision 18 and the list of phase F pieces (section 5,
      group H). Is anything missing or wrong for the videos, podcasts and
      series you have in mind?

**When you are happy**
Already committed by you: phase 3, D.3, 2.5 and 0.5 (7e48893); R.7, D.1,
9.2, 7.1 (206300a); D.7 and D.9 (ccc779b); D.8, P.2a, 4.1, 7.3, P.3, D.6,
the contact details, the remembered style switches, CONLIT sentence length
and decisions 3 and 9 (0733233); H.1, D.4, D.5, P.2b, 4.3 and the
chapter's prose profile (d0d347e, 58226e9).
- [ ] Commit round 1: V.1, P.8, P.6 and V.2.
- [ ] Commit round 2: 6.1, 6.2, V.3, V.4 and V.5.
- [ ] Commit round 3: D.9's and D.8's second sessions, the D.2a design
      and 0.3's screen check.
- [ ] Commit the two fixes: Listen and mark reads only the highlight
      (`src/ui/listen_mark.py`), and pause without the stutter
      (`src/services/tts_service.py`, `tests/test_tts_pause.py`). The D.2a
      answers (decision 16) are in the docs.
- [ ] Commit D.2b: the One Improve window with Suggestions, Critique and
      Expand (`src/ui/improve.py`, `improve_window.py`, `improve_tabs.py`,
      the helpers moved in `passage_critique_dialog.py`, call lines in
      `manuscript_editor.py` and `settings_dialog.py`, the harness and
      baseline (right-click 7 / 11), `tests/test_improve_window.py` and the
      test changes named in D.2b's *Outcome*), and two old Expand glitches
      fixed after review ("can't" shown as code; "very, very cold" cut to
      "very, cold": `overdescription_panel.py`, `src/ai/overdescription.py`).
- [ ] Commit D.2c: Rephrase joins the Improve window
      (`src/ui/improve_rephrase.py`, `tests/test_improve_rephrase.py`; changes
      in `improve.py`, `improve_window.py`, `improve_tabs.py`,
      `rephrase_dialog.py` (`hosted`, two signals); call lines in
      `manuscript_editor.py` and `draft_editor_window.py`; the harness's
      `improve_rephrase` screen; `tests/test_improve_window.py` and
      `tests/test_one_look.py` as D.2c's *Outcome* says; the docs).
- [ ] Commit 4.2: voice drift, dropped at its gate (`scripts/voice_drift_gate.py`,
      `tests/test_voice_drift_gate.py`; the 4.2 brief's Status and *Outcome*,
      the README tracker, `cut.md`, `inventory.md`, this file).
- [ ] Commit 9.3: the submission package (`src/ai/submission_package.py`,
      `src/data/submission_store.py`, `src/ui/submission_package_view.py`,
      the list entry and scroll in `src/ui/agent_manager_widget.py`, the
      harness's `publishing_package` screen, `tests/test_submission_package.py`;
      the 9.3 brief's Status and *Outcome*, the README tracker, this file).
- [ ] Commit the Expand fix: the word scan shows at once while the AI checks
      (`src/ui/improve_tabs.py`, `src/ui/overdescription_panel.py`, four tests
      in `tests/test_improve_window.py` and `tests/test_overdescription.py`).
- [ ] Commit round 6: the grammar results (`src/ui/grammar_results.py`, two
      call lines in `enhanced_text_editor.py`, `tests/test_grammar_results.py`);
      the Rephrase slips (`src/ui/rephrase_dialog.py`,
      `tests/test_rephrase_slips.py`, one assertion in
      `tests/test_improve_rephrase.py`); the shared-folder warning
      (`src/ui/save_location.py`, two call lines in `main_window.py`,
      `tests/test_save_location.py`).
- [ ] Commit D.10: the manuscript tree (`src/ui/manuscript_tree.py`,
      `src/data/chapter_move.py`, two call lines in `manuscript_editor.py`,
      three in `settings_dialog.py`, `tests/test_manuscript_tree.py`,
      `tests/test_chapter_move.py`, the change in `tests/test_show_less.py`,
      the "write" figures in `screens_baseline.json`, the D.10 brief).
- [ ] Commit the phase F docs: the sixteen briefs (`pieces/70-…` to
      `pieces/85-…`), README decision 18, the tracker and rule 11's note,
      the notes in the U.3a, U.3b and 9.1 briefs, this file.
- [ ] Commit U.3a: the fit-and-scroll sweep (`src/ui/ui_kit.py`'s
      `ElidedLabel`, `FlowLayout` and `grow_with_text`; changes in
      `companion_panel.py`, `scorecard_widget.py`, `rating_bar.py`,
      `chapter_stage_ui.py`, `worldbuilding/hierarchy_builder.py`,
      `grader_widget.py`; call lines in `manuscript_editor.py` and
      `settings_dialog.py`; the harness's new screens and cut-off check;
      `tests/test_fit_sweep_u3a.py`; the U.3a and U.3b briefs).
- [ ] Commit F.0's design (the F.0 brief) and the notes it added to the
      other phase F briefs.
- [ ] Commit round 13: the tension follow-ups (`src/ai/scene_tension.py`,
      `tests/test_scene_tension.py`, `tests/test_readiness_judge.py`, 7.2's
      second addendum).
- [ ] Commit round 12: 7.4 (`src/data/scene_marks.py`,
      `src/ui/scene_marks_ui.py`, `tests/test_scene_marks.py`;
      `reverse_outline.py`, `scene_tension.py`, `plan_match.py`,
      `outline_section.py`, `plan_section.py`, `readiness_issues.py`,
      `write_menu.py`, `export_document_dialog.py`,
      `manuscript_exporter.py`, `chapter_move.py`; call lines in
      `manuscript_editor.py` and `main_window.py`; `tests/test_one_look.py`;
      the 7.4 brief and notes in 9.1 and F.6) and the Cydonia trial
      (`scripts/tension_repeat_trial.py`, 7.2's addendum).
- [ ] Commit round 11: 7.2 (`src/ai/scene_tension.py`,
      `src/ai/scene_reading.py`, `src/ui/outline_section.py`,
      `src/ai/readiness_checks/editor.py`, `src/ai/chapter_digest.py`,
      `tests/test_scene_tension.py`, `tests/test_scene_reading.py`,
      `tests/test_readiness_judge.py`, `scripts/tension_repeat_trial.py`,
      the 7.2 brief and notes in 7.3, 8.1b, 8.3, F.6) and V.4's trial
      (`scripts/voice_examples_model_trial.py`, the V.4 brief's addendum).
- [ ] Commit D.11 (the old screens retired): `src/ui/secondary_window.py`
      and `tests/test_promise_check_dialog.py` deleted; `screen_groups.py`,
      `main_window.py`, `settings_dialog.py`, `manuscript_editor.py`,
      `manuscript_tree.py`, `write_toolbar.py`, `analysis_menu.py`,
      `src/ai/analysis_reports.py`, `improve.py`, `draft_editor_window.py`,
      `scripts/screen_harness.py`; `tests/test_retire_old_screens.py` and
      the changed tests; the D.11 brief and notes in 9.1 and U.3b.
- [ ] Commit the Studio cards fix (`src/data/chapter_move.py`,
      `tests/test_chapter_move_studio.py`, the note in the F.0 and F.10
      briefs).
- [ ] Commit U.3b (`src/ui/ui_kit.py`; `scripts/screen_harness.py`; the
      Companion, rating bar, World, scorecard and test-history widgets;
      call lines in Characters, Visuals, the World editors, the import
      dialogs, Model Hub, the launcher, `studio_widget.py` and
      `training_tool_window.py`; `tests/test_fit_sweep_u3b.py` and the
      U.3a test's one change; the U.3b brief and notes in F.10, F.15, 9.1;
      then your three U.3b answers: `ui_kit.fold_into_menu`, the Studio's
      "+" call line, World's 290 px cap, the harness's "+" group and
      `screens_baseline.json`); and the Studio side panel dropped by
      default (`src/ui/video_studio/studio_side_panel.py`, one call line
      in `studio_widget.py`, the right-click hook in `scene_canvas.py`,
      `tests/test_studio_side_panel.py`).
- [ ] Commit the second round of section 3 answers (26 Nov): F.0's seven,
      the Studio-card fix, U.3a's two (this file, README decision 18 and
      the tracker, the F.0 brief's *Review notes*, the U.3b brief's notes).
- [ ] Commit the section 3 answers (26 Nov): the new figures in
      `screens_baseline.json` and the harness's comments
      (`scripts/screen_harness.py`), the answers in this file, the 8.1a
      brief's *Review notes*, and README decision 17 and the tracker.
- [ ] Commit round 14: D.12 (`src/ui/passage_critique_dialog.py`,
      `src/ui/overdescription_panel.py`, `src/ui/improve_tabs.py`,
      `src/ui/manuscript_tree.py`, `src/models/chapter_backups.py`,
      `src/models/project.py`, call lines in `manuscript_editor.py`,
      `scripts/screen_harness.py`; `tests/test_unreachable_windows_novella_backups.py`
      and the moved tests in `test_overdescription.py`,
      `test_rewrite_quality.py`, `test_passage_suggestions.py`,
      `test_companion.py`, `test_rewrite_chat.py`, `test_improve_window.py`,
      `test_screen_harness.py`, `test_notify.py`; the D.12 brief).
- [ ] Commit round 15: D.13 (`src/ui/write_ribbon.py`,
      `src/ui/manuscript_tree.py`, `src/ui/scene_marks_ui.py`, call lines in
      `manuscript_editor.py`, `scripts/screen_harness.py`,
      `docs/publishing/screens_baseline.json`; `tests/test_write_ribbon.py`
      and the changed counts in `test_show_less.py` and
      `test_manuscript_tree.py`; the D.13 brief, this file and the README
      tracker).
- [ ] Commit the 9.3 addendum: the query addressed to your agent
      (`src/ai/query_address.py`, `src/ui/query_email.py`, small changes in
      `src/ai/submission_package.py`, `src/data/submission_store.py`,
      `src/ui/submission_package_view.py`, `src/ui/agent_manager_widget.py`;
      `tests/test_query_to_agent.py`; the 9.3 brief's *Outcome* addendum,
      this file).
- [ ] Commit round 16: D.14 (`src/ui/ui_kit.py` (`confirm_delete`),
      `src/ui/manuscript_tree.py`, `src/ui/planner_deletes.py`,
      `src/video_studio/pending_removals.py`,
      `src/services/project_checkpoint.py`,
      `src/ui/project_checkpoints_dialog.py`, `src/ui/consistency_dialog.py`,
      `src/ui/video_studio/scene_editor.py`, `scene_action_dialog.py`,
      `video_editor_dialog.py`, `chapter_deck_editor.py` (docstring),
      `src/ui/plot/plot_manager.py`, `src/ui/characters_widget.py`,
      `src/ui/characters/character_timeline.py`, `src/ui/companion_panel.py`,
      `src/ui/feedback_widget.py`, `src/ui/grader_widget.py`, sixteen files
      in `src/ui/worldbuilding/`; call lines only in `main_window.py` and
      `chapter_planner_widget.py`; `tests/test_undo_and_warnings.py` and
      the changed `test_unreachable_windows_novella_backups.py`,
      `test_intentional.py`; the D.14 brief, this file and the README
      tracker).
- [ ] Commit round 16b: D.13b (`src/ui/write_ribbon.py`,
      `src/data/scene_marks.py`, `src/ui/export_document_dialog.py`,
      `src/export/manuscript_exporter.py`, `src/ui/listen_mark.py`,
      `scripts/screen_harness.py` (one `GROUPED_MENUS` line), two call
      lines in `src/ui/main_window.py`; `tests/test_ribbon_polish.py` and
      the renamed words in `tests/test_write_ribbon.py` and
      `tests/test_show_less.py`; the D.13b brief, this file and the README
      tracker). With it, your answers the same day: the three messages and
      🔊 Read Aloud in `src/ui/manuscript_editor.py` (five string changes),
      `tests/test_listen_mark.py`, the harness's 🔊 group line, and the
      ribbon fix (`write_ribbon._placed_widget`).
- [ ] Commit round 17: D.13c (`src/ui/left_off_ribbon.py`,
      `src/ui/feedback_sources.py`, `src/ui/tab_names.py`,
      `src/ui/companion_panel.py`, `src/ui/feedback_widget.py`, one call
      line each in `src/ui/improve_window.py`, `src/ui/ai_debug_panel.py`
      and `src/ui/main_window.py`, three in `src/ui/manuscript_editor.py`,
      the tab bar's weight in `src/ui/write_ribbon.py`,
      `scripts/screen_harness.py` (the new screens),
      `docs/publishing/screens_baseline.json` (Feedback 3 → 6 buttons,
      0 → 3 sections, with its `_about` note); `tests/test_left_off_feedback.py`;
      the D.13c brief, this file and the README tracker).
      With it, the follow-up: `src/ui/left_off_ribbon.py` (Details after
      Draft; the blue line hidden), `docs/publishing/screens_baseline.json`
      (write 12), `tests/test_left_off_feedback.py`, `tests/test_companion.py`,
      `tests/test_write_ribbon.py`, `tests/test_show_less.py`,
      `tests/test_manuscript_tree.py`.
- [ ] Commit round 18: D.14b (`src/data/novella_content.py`,
      `src/data/improve_notes.py`, `src/ui/manuscript_tree.py`
      (`remember_made`, `_drop_made`, the Undo words),
      `src/ui/feedback_sources.py` (the notes file, Dismiss),
      `src/data/chapter_move.py` (the notes follow a move);
      `tests/test_novella_undo_improve_notes.py`, and the changed words in
      `tests/test_undo_and_warnings.py` and
      `tests/test_unreachable_windows_novella_backups.py`; the D.14b brief,
      this file and the README tracker).
- [ ] Commit round 19: U.3b's second session (`scripts/harness_windows.py`
      (new), `scripts/screen_harness.py` (`WINDOW_SCREENS`),
      `docs/publishing/screens_baseline.json` (112 windows as found),
      `src/ui/ui_kit.py` (`wrap_details`, `flow_row`; `scroll_dialog`
      keeps a wrapping row and a lone Close below), call lines in
      `training_tool_window.py`, `slide_editor_dialog.py`,
      `group_editor_dialog.py`, `manuscript_editor.py`,
      `enhanced_text_editor.py`, and small edits in the Studio's
      `scene_editor.py`, `scene_action_dialog.py`, `audio_editor_dialog.py`,
      `hop_manager_dialog.py`, `card_editor_dialog.py`,
      `chapter_text_picker.py`, `chapter_deck_export_dialog.py`,
      `conversation_panel.py`, `install_dialog.py`;
      `llm_package_dialog.py`, `revision_dialog.py`, `export_audio_dialog.py`,
      `draft_editor_window.py`, `creativeos_settings_dialog.py`,
      `test_history_widgets.py`, `training_insights_widgets.py`,
      `model_drift_dialog.py`, `checkpoint_manifest_dialog.py`,
      `consistency_dialog.py`, `flag_chat_dialog.py`, `world_word_dialog.py`,
      `add_event_to_arc_dialog.py` and eleven World files
      (`worldbuilding/*_builder.py`, `map_settings_dialog.py`,
      `worldbuilding_importer.py`); `tests/test_fit_sweep_u3b_windows.py`;
      the U.3b brief, this file and the README tracker).
- [ ] Commit round 20: D.8's third session (`src/ui/fold_log.py` (new),
      `src/ui/ui_kit.py` (`make_remove`, `REMOVE_BUTTON`, `stay_plain`,
      `TINTS`), `src/ui/styles.py` (three palette names),
      `training_tool_window.py`, `training_insights_widgets.py`,
      `checkpoint_manifest_dialog.py`, `model_drift_dialog.py`,
      `test_history_widgets.py`, `model_hub_window.py`,
      `model_picker_widget.py`, `chat_widget.py`, `revision_dialog.py`,
      and in `video_studio/`: `audio_editor_dialog.py`,
      `chapter_deck_editor.py`, `chapter_deck_export_dialog.py`,
      `chapter_prose_window.py`, `chapter_text_picker.py`,
      `conversation_panel.py`, `group_editor_dialog.py`,
      `group_preview_window.py`, `install_dialog.py`,
      `scene_action_dialog.py`, `scene_canvas.py`, `scene_editor.py`,
      `slide_editor_dialog.py`, `slide_preview_window.py`,
      `social_upload_dialog.py`, `video_editor_dialog.py`,
      `video_record_dialog.py`, `voiceover_editor.py`;
      `tests/test_one_look_third.py` (new), `tests/test_one_look.py`; the
      D.8 brief, this file and the README tracker). Several of these files
      also carry round 19's changes: commit round 19 first, or both
      together.
- [ ] Commit round 21: the test fixes (`tests/conftest.py` (deleted
      background tasks forgotten around every test),
      `tests/test_tts_pause.py` (the pause test waits on conditions),
      `src/ui/improve_window.py` and `src/ui/notify.py` (two type checks
      ask Qt); this file and the README tracker).
- [ ] Commit round 22: P.5 (`src/utils/spelling_auto.py` and
      `src/ui/spelling_note.py` (new), `src/utils/spelling_varieties.py`,
      `src/utils/spell_checker.py`, `src/utils/editor_flags.py`,
      `src/ai/readiness.py`, `src/ai/proofread.py`,
      `src/utils/proof_store.py`, `src/ui/scorecard_widget.py`,
      `scripts/measure_misses.py`, `scripts/score_checks.py`,
      `tests/test_p5_worst_checks.py` (new), `tests/conftest.py`,
      `tests/test_spelling_varieties.py`; `docs/publishing/check_scores.md`
      and `.json`, `miss_rates.md` and `.json`,
      `miss_rates_model_27nov.md` and `.json` (new); the P.5 brief, this
      file and the README tracker). `editor_flags.py` and others may also
      carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 22b: LanguageTool's sure rules never cleared by the model
      (`src/ai/readiness_judge.py`, one test in `tests/test_p5_worst_checks.py`)
      and the regenerated `miss_rates.md` / `.json` (with the model).
- [ ] Commit round 23: 9.1 (`src/ui/final_sweep.py` and
      `src/data/sweep_record.py` (new), call lines in `src/ui/next_fixes.py`,
      `src/ui/fix_all.py`, `src/ui/readiness_issues.py`,
      `src/ui/scorecard_widget.py`, `src/ui/manuscript_editor.py`;
      `QTimer(self)` in `src/ui/enhanced_text_editor.py`;
      `tests/test_final_sweep.py` (new), `tests/test_one_look.py`;
      `scripts/screen_harness.py` (three screens);
      `docs/publishing/screens_baseline.json` (`_about` note only); the 9.1
      and F.1 briefs, this file and the README tracker). Several of these
      files also carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 24: F.1 (`src/models/project_kind.py`,
      `src/ui/kind_words.py`, `src/ui/project_kind_row.py`,
      `src/ui/new_project_box.py` (new); `src/ui/prose_profile_widget.py`,
      `src/ui/manuscript_tree.py`, `src/ui/final_sweep.py`,
      `src/ui/next_fixes.py`, `src/ui/companion_panel.py`,
      `src/ui/scorecard_widget.py`, `src/ui/grader_widget.py`,
      `src/export/manuscript_exporter.py`, `src/export/standard_manuscript.py`,
      `src/ai/story_memory.py`; call lines in `src/ui/main_window.py` and
      `src/ui/manuscript_editor.py`; `tests/test_project_kind.py` (new),
      `tests/conftest.py`; `scripts/screen_harness.py` (ten screens and
      the kinds' counts); `docs/publishing/screens_baseline.json`
      (`_about` note only); the F.1 brief and notes in the F.2, F.3, F.14
      and F.15 briefs, this file and the README tracker). Several of these
      files also carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 25: F.14 (`src/data/export_choices.py`,
      `src/export/compilation.py`, `src/ui/export_choice.py`,
      `tests/test_compilation_export.py` (new);
      `src/export/manuscript_exporter.py`, `src/export/standard_manuscript.py`,
      `src/ui/export_document_dialog.py`, `src/ui/publishing_route.py`;
      call lines in `src/ui/main_window.py`; `scripts/screen_harness.py`
      (six screens); `docs/publishing/screens_baseline.json` (`_about`
      note only); `docs/publishing/export_checklist.md` (C1–C7); the F.14
      brief and notes in the F.11, F.12 and F.15 briefs, this file and the
      README tracker). Several of these files also carry earlier rounds'
      changes: commit those rounds first.
- [ ] Commit round 26: F.2 (`src/data/kind_checks.py`,
      `src/ui/kind_checks_row.py`, `src/ui/kind_checks_ui.py`,
      `tests/test_checks_by_kind.py` (new); `src/models/project_kind.py`,
      `src/ai/readiness.py`, `src/ai/prose_snapshot.py`,
      `src/data/check_switches.py`, `src/ui/project_kind_row.py`,
      `src/ui/prose_profile_widget.py`, `src/ui/style_checks_menu.py`,
      `src/ui/feedback_sources.py`, `src/ui/chapter_stage_ui.py`; call
      lines in `src/ui/main_window.py`, `src/ui/grader_widget.py` and
      `src/ui/scorecard_widget.py`; `scripts/screen_harness.py` (nine
      screens and each kind's Critique counts);
      `docs/publishing/screens_baseline.json` (`_about` note only); the
      F.2 brief and notes in the F.3, F.5, F.6, F.8 and F.15 briefs, this
      file and the README tracker). Several of these files also carry
      earlier rounds' changes: commit those rounds first.
- [ ] Commit round 26b: the notice crash fix (`src/ui/store_notice.py`,
      `tests/test_store_notice.py`).
- [ ] Commit round 27: F.3 (runtime and targets: `src/data/runtime.py`,
      `src/ui/length_row.py`, `src/ui/runtime_ui.py`,
      `tests/test_runtime_targets.py` (new);
      `src/ai/readiness_checks/structure.py`, `src/ai/readiness.py`,
      `src/ai/prose_snapshot.py`, `src/ui/prose_profile_widget.py`,
      `src/ui/publishing_route.py`, `src/ui/manuscript_tree.py`; call lines
      in `src/ui/manuscript_editor.py` and `src/ui/main_window.py`;
      `scripts/screen_harness.py` (six screens); the F.3 brief and notes in
      the F.4, F.6, F.11, F.13 and F.15 briefs, this file and the README
      tracker). Several of these files also carry earlier rounds' changes:
      commit those rounds first.
- [ ] Commit round 28: F.4 (speakers and cues: `src/data/script_marks.py`,
      `src/ui/script_marks_ui.py`, `tests/test_speakers_and_cues.py` (new);
      `src/data/runtime.py`, `src/ui/runtime_ui.py`, `src/ai/readiness.py`,
      `src/ai/prose_snapshot.py`, `src/utils/editor_flags.py`,
      `src/ui/listen_mark.py`, `src/ui/export_audio_dialog.py`,
      `src/ui/write_menu.py`, `src/ui/write_ribbon.py`,
      `src/ui/project_kind_row.py`, `src/ui/manuscript_tree.py`; call lines
      in `src/ui/enhanced_text_editor.py`; `scripts/screen_harness.py` (four
      screens); the F.4 brief and notes in the F.5, F.6, F.8, F.10, F.11
      and F.15 briefs, this file and the README tracker). Several of these
      files also carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 29: F.10 (a chapter's video in the Studio:
      `src/video_studio/chapter_video.py`,
      `src/ui/video_studio/chapter_video_ui.py`,
      `tests/test_chapter_video.py` (new);
      `src/ui/video_studio/scene_canvas.py`,
      `src/ui/video_studio/chapter_deck_editor.py`,
      `src/ui/manuscript_tree.py`, `src/data/chapter_move.py`; call lines in
      `src/ui/manuscript_editor.py` and `src/ui/video_studio/studio_widget.py`;
      `scripts/screen_harness.py` (four screens), `scripts/harness_windows.py`
      (the deck editor), `docs/publishing/screens_baseline.json`; the F.10
      brief and notes in the F.11, F.13 and F.15 briefs, this file and the
      README tracker). Several of these files also carry earlier rounds'
      changes: commit those rounds first.
- [ ] Commit round 30: F.5 (checks for the ear: `src/utils/ear_checks.py`,
      `src/utils/ear_flags.py`, `src/ui/ear_review.py`,
      `scripts/score_ear_checks.py`, `benchmark/spoken/marked.json`,
      `tests/test_ear_checks.py` (new); `src/utils/style_checks.py`,
      `src/utils/editor_flags.py`, `src/ai/fix_queue.py`,
      `src/models/project_kind.py`, `src/data/check_switches.py`,
      `src/data/kind_checks.py`, `src/ui/style_checks_menu.py`,
      `src/ui/next_fixes.py`, `tests/test_one_style_analyser.py` (the five
      names); `scripts/screen_harness.py` (six screens),
      `docs/publishing/screens_baseline.json` (its note); the F.5 brief and
      notes in the F.6, F.8 and F.15 briefs, this file and the README
      tracker). Several of these files also carry earlier rounds' changes:
      commit those rounds first.
- [ ] Commit round 31: F.6 (hook and retention: `src/ai/hook_retention.py`,
      `src/ai/hook_report.py`, `src/ui/hook_report_ui.py`,
      `scripts/score_hook_checks.py`, `benchmark/spoken/hooks.json`,
      `tests/test_hook_retention.py` (new); `src/ai/analysis_reports.py`
      (the report kind), `src/models/project_kind.py` (`reports_on`),
      `src/ui/kind_checks_ui.py`, `src/ui/outline_section.py`, a call line
      in `src/ui/grader_widget.py`; `scripts/screen_harness.py` (four
      screens), `docs/publishing/screens_baseline.json` (its note); the F.6
      brief and notes in the F.11, F.13 and F.15 briefs, this file and the
      README tracker). Several of these files also carry earlier rounds'
      changes: commit those rounds first.
- [ ] Commit round 32: F.11 (video and podcast packages:
      `src/ai/media_package.py`, `src/export/script_export.py`,
      `src/ui/script_export_ui.py`, `tests/test_media_package.py` (new);
      `src/data/submission_store.py` (the `"chapters"` part),
      `src/data/script_marks.py` (`transcript_text`),
      `src/ai/submission_package.py` (`generate`'s optional `system`),
      `src/ui/submission_package_view.py` (the kind's package, the For
      list, the flush fix), `src/ui/agent_manager_widget.py`,
      `src/data/chapter_move.py` (`_move_packages`),
      `src/ui/export_choice.py`, two call lines in `src/ui/main_window.py`;
      `scripts/screen_harness.py` (three screens),
      `docs/publishing/screens_baseline.json` (its note); the F.11 brief
      and notes in the F.12, F.13 and F.15 briefs, this file and the
      README tracker). Several of these files also carry earlier rounds'
      changes: commit those rounds first.
- [ ] Commit round 33: F.7 (the sources list:
      `src/data/sources_store.py`, `src/data/source_links.py`,
      `src/ui/source_links_ui.py`, `src/ui/sources_view.py`,
      `tests/test_sources_list.py` (new); `src/ui/attributions_tab.py`,
      `src/ui/write_menu.py`, `src/ui/runtime_ui.py`; call lines in
      `src/ui/manuscript_editor.py`, `src/ui/enhanced_text_editor.py` and
      `src/ui/main_window.py`; `scripts/screen_harness.py` (eight screens,
      each kind's Attributions counts); the F.7 brief and notes in the F.8,
      F.9, F.12 and F.15 briefs, this file and the README tracker). Several
      of these files also carry earlier rounds' changes: commit those
      rounds first.
- [ ] Commit round 34: F.8 (unsourced claims:
      `src/utils/claim_checks.py`, `src/utils/claim_flags.py`,
      `src/ai/claims_answers.py`, `src/ai/claims_report.py`,
      `src/ui/claims_ui.py`, `src/ui/claims_report_ui.py`,
      `scripts/score_claims.py`, `benchmark/nonfiction/claims.json`,
      `tests/test_unsourced_claims.py` (new); `src/utils/style_checks.py`,
      `src/utils/editor_flags.py`, `src/models/project_kind.py`,
      `src/ai/fix_queue.py`, `src/ai/flag_judge.py`,
      `src/ai/analysis_reports.py`, `src/ui/style_checks_menu.py`,
      `src/ui/write_toolbar.py`, `src/ui/kind_checks_ui.py`,
      `src/ui/analysis_menu.py`; call lines in
      `src/ui/enhanced_text_editor.py` and `src/ui/grader_widget.py`;
      `tests/test_one_style_analyser.py` and `tests/test_checks_by_kind.py`
      (one line each); `scripts/screen_harness.py` (six screens),
      `docs/publishing/screens_baseline.json` (its note); the F.8 brief and
      notes in the F.9, F.12 and F.15 briefs, this file and the README
      tracker). Several of these files also carry earlier rounds' changes:
      commit those rounds first.
- [ ] Commit round 35: F.9 (People and the timeline:
      `src/utils/timeline_checks.py`, `src/data/people_timeline.py`,
      `src/ui/people_ui.py`, `src/ui/people_timeline_ui.py`,
      `src/ui/plot/timeline_fields.py`, `src/ui/plot/timeline_by_date.py`,
      `scripts/score_timeline.py`, `benchmark/nonfiction/timeline.json`,
      `tests/test_people_timeline.py` (new);
      `src/ai/readiness_checks/story.py`, `src/data/chapter_move.py`,
      `src/utils/claim_checks.py`, `src/utils/claim_flags.py`,
      `src/ai/claims_report.py`, `scripts/score_claims.py`,
      `benchmark/nonfiction/claims.json`, `src/ui/plot/plot_timeline.py`,
      `src/ui/plot/plot_event_editor.py`, `src/ui/characters_widget.py`,
      `src/ui/attributions_tab.py`; a call line in `src/ui/main_window.py`;
      `tests/test_unsourced_claims.py` (the score's words, twice);
      `scripts/screen_harness.py` (12 screens, each kind's Characters and
      Plot counts); the F.9 brief and notes in the F.12, F.13 and F.15
      briefs, this file and the README tracker). Several of these files
      also carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 36: F.12 (Article export: `src/ai/article_package.py`,
      `src/export/article_export.py`, `src/data/article_sources.py`,
      `src/ui/article_export_ui.py`, `tests/test_article_export.py` (new);
      `src/ai/media_package.py`, `src/ui/submission_package_view.py`,
      `src/export/script_export.py`, `src/ui/script_export_ui.py`,
      `src/ui/export_choice.py`; `tests/test_media_package.py` (one line:
      Journalism's entry is now Export Article); `scripts/screen_harness.py`
      (four screens; counts start as a Novel),
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/export_checklist.md` (R1–R8); the F.12 brief and
      notes in the F.13 and F.15 briefs, this file and the README
      tracker). Several of these files also carry earlier rounds' changes:
      commit those rounds first.
- [ ] Commit round 37: F.13 (the series page: `src/data/series_status.py`,
      `src/ui/series_columns.py`, `tests/test_series_page.py` (new);
      `src/ui/scorecard_widget.py` (call lines), `src/data/chapter_move.py`
      (`_move_series`); `scripts/screen_harness.py` (six screens); the
      F.13 brief and a note in the F.15 brief, this file and the README
      tracker). Several of these files also carry earlier rounds' changes:
      commit those rounds first.
- [ ] Commit round 38: V.6 (Voice profiling's own model:
      `src/ai/task_server.py`, `src/ai/voice_llm.py`,
      `src/ai/voice_profiles.py`, `src/ui/task_server_dialog.py`,
      `src/ui/model_notice.py`, `src/ui/voice_profiles_view.py`,
      `tests/test_voice_profiling_model.py` (new);
      `src/config/creativeos_config.py`, `src/ai/task_llm.py`,
      `src/ai/llm_client.py`, `src/ai/agent_suite.py`,
      `src/ai/voice_naming.py`, `src/ai/readiness.py`,
      `src/ai/rewrite_quality.py`, `src/ui/per_task_model_picker.py`,
      `src/ui/voice_groups_view.py`, `src/ui/creativeos_settings_dialog.py`;
      call lines in `src/ui/settings_dialog.py`, `src/ui/main_window.py`,
      `src/ui/grader_widget.py`; `scripts/screen_harness.py` (three
      screens); the V.6 brief (57b), this file and the README tracker).
      Several of these files also carry earlier rounds' changes: commit
      those rounds first.
- [ ] Commit round 39: F.15 (the sweep for the new kinds:
      `scripts/kind_samples.py`, `scripts/harness_kind_sweep.py`,
      `src/ui/kind_html.py`, `tests/test_kind_sweep.py` (new);
      `src/ui/kind_words.py`, `src/ui/scorecard_widget.py`,
      `src/ui/readiness_issues.py`, `src/ui/plan_section.py`,
      `src/ui/feedback_sources.py`, `src/ui/companion_panel.py`,
      `src/ui/attributions_tab.py`, `src/ui/character_book_section.py`,
      `src/ui/writer_contact_form.py`, `src/ui/people_timeline_ui.py`,
      `src/ui/publishing_route.py`, `src/ui/series_columns.py`,
      `src/ui/claims_ui.py`, `src/ui/next_fixes.py`, `src/data/runtime.py`,
      `src/data/script_marks.py`, `src/data/series_status.py`,
      `src/ai/writer_voice.py`, `src/ai/media_package.py`,
      `src/ai/hook_report.py`, `src/ai/claims_report.py`,
      `src/ai/prose_snapshot.py`, `src/ai/readiness.py`,
      `src/ai/readiness_checks/copyedit.py`,
      `src/ai/readiness_checks/opening.py`; call lines in
      `src/ui/grader_widget.py`, `src/ui/prose_profile_widget.py`,
      `src/ui/json_import_dialog.py`, `src/ui/import_guide_dialog.py`,
      `src/ui/feedback_widget.py`, `src/ui/enhanced_text_editor.py`,
      `src/ui/export_audio_dialog.py`, `src/ui/listen_mark.py`,
      `src/ui/video_studio/studio_widget.py`,
      `src/ui/video_studio/chapter_deck_editor.py`;
      `scripts/screen_harness.py`, `scripts/check_project_safety.py`,
      `docs/publishing/screens_baseline.json` (`"kinds"`);
      `tests/test_project_safety_check.py`, `tests/test_sources_list.py`
      (the fix), `tests/test_hook_retention.py` (one assertion); the F.15
      brief, this file and the README tracker). Several of these files also
      carry earlier rounds' changes: commit those rounds first.
- [ ] For anything you reject, untick it in the README tracker and write why
      under the piece's *Review notes*.

## 2. Run the measurement

- [ ] **Close the app first.** A model run while the app uses the on-device
      model crashed it once.
- [ ] Run:
      `venv/bin/python scripts/measure_misses.py --model --editor --limit 3 --cases 4`
- [ ] Read [miss_rates.md](miss_rates.md). Two things to look for: whether
      agreement mistakes are caught again with the model, and the new list
      of example flags on clean passages.
- [ ] Keep the report; P.5 works from it.
      *Answered 27 Nov: the session runs the measurement itself (the app
      closed, the on-device model, one run at a time, never beside tests),
      after the sweeps, then builds P.5 from the report. Keep the app closed
      until it says it is done.*
      *Run 27 Nov, three times (Cydonia): before P.5, 52% / 62% caught
      (rules / model) and 8.9 / 11.9 false alarms per 1,000 words; after P.5
      and the never-clear fix, with LanguageTool, 76% / 76% and 3.97 / 3.97.
      The first report is kept as `miss_rates_model_27nov.md`.*
      *Run 27 Nov (model mlx-community/Cydonia-24B-v3.1-4bit, without
      LanguageTool): spelling and grammar caught 52% with the rules alone,
      62% with the model; clean passages 8.93 flags per 1,000 words rules
      only, 11.9 with the model; story contradictions 1 of 3; structure 3 of
      4 (head-hop missed). Kept as
      [miss_rates_model_27nov.md](miss_rates_model_27nov.md); P.5 built
      from it (round 22), and miss_rates.md is now its rules-only rerun.*

## 3. Decide

Write each answer in the README under *Decisions*, or tell the session.

- [x] **8. Shared state files.** Decided 24 November: a file per project
      ([R.7](pieces/22b-R.7-one-state-file-per-project.md)).
- [x] **13. The Write screen's buttons.** Decided: group by row, 24 to 18 (D.7).
- [x] **14. Book-wide fixes.** Decided: chapter by chapter, each with its own undo (9.1).
- [x] **15. Where the reverse outline shows.** Decided: in the Critique (7.1).
- [ ] **9. Fix all for every kind of flag.** Confirm, or name kinds to leave
      out (their/there, for example). *Answered 24 Nov: leave out confused
      words. Done (`fix_all.is_confusable`).*
- [ ] **10. Two ways to detach the Critique.** Merge them in D.4 (the plan),
      or drop one entry now. *Answered 24 Nov: merge in D.4.*
- [ ] **11. What to retire.** After using them: may the old three-fixes list
      and the Style tab go? Does a submenu count as one menu entry?
      *Answered 24 Nov: both may go (D.6 can start). A submenu counts as
      one when its items are one closely related group; different actions
      (Rephrase, Suggestions, Critique) count separately.*
- [ ] **12. The on-device model.** Accept that model measurements run with
      the app closed until 8.1. *Answered 24 Nov: yes.*
- [ ] **Still open from before:** 2 (what is left out of parity), 3 (the
      four-in-five quality target), 5 (voice groups), 6 (whether you want
      P.1). *Answered 24 Nov: 2, parity to put the app on a par with others
      (plagiarism stays out; integrations such as YouTube, KDP and Barnes &
      Noble come after the first working product; the writing habit is in
      and important, it needs a brief; community comes after the first
      working product, on its own web page); 6, P.1 is dropped; 3, style checks must meet 4 in 5, spelling and
      overused words stay on (built for new projects). 5 answered 25 Nov:
      broad = shared across projects, manageable = you manage the groups;
      the number of groups is never chosen: it is how many strong, distinct
      voices there is evidence for (projects and narrators are grouped, the
      most alike merging while the group stays strong; "square root of n"
      was an example only, the method left to the session); a per-project switch keeps
      a project's ratings to itself (off by default). Then: groups grow and
      shrink with the data (yours are proposed, never changed silently); you
      can set starting groups and combine groups; the model names each new
      or merged group (yours keep their names); at most 8 groups made by the
      app, and a merge suggested above 8 in all. And groups stay strong:
      a project or narrator with too few ratings waits in Unsorted, the app never makes a
      loose group to hit a count, and merging loose voices asks you first. In README decision 5
      and the V.1 to V.5 briefs.*
- [ ] **The new counts (D.1, D.7).** The harness counts every menu item as
      clutter. What changed:
      *Answered 24 Nov: agreed, with the new counting. `screens_baseline.json` now holds the new figures (the 0.2 ones kept inside it).*

      | Menu or screen | Before | Now | Baseline |
      |---|---|---|---|
      | Right-click, with a selection | 22 | 26 | 22 |
      | Right-click, without one | 12 | 15 | 12 |
      | Write, visible buttons | 24 | 19 | 24 |
      | Write, items behind menu buttons | 40 | 48 | 29 |

      - The top levels of the right-click menus are 9 (was 11) and 6.
      - The right-click rise is entries that were hidden by a bug, the two
        group headings, and Improve without a selection.
      - Write's 8 new menu items are the 8 buttons now in Novellas ▾,
        Drafts ▾ and 📝 ▾.
      - Agree the new figures and a session updates `screens_baseline.json`,
        which makes the one failing test pass.

      **Counted by decision 11 (D.6, 24 Nov; information, nothing to tick
      here).** A submenu or menu button of one closely related group counts
      as one entry (the list is in [screens.md](screens.md)). With that
      rule, and the Style tab retired, every count is at or under the
      baseline and the harness test passes without a new baseline:

      | Menu or screen | Every item (old rule) | Grouped (decision 11) | Baseline |
      |---|---|---|---|
      | Right-click, with a selection | 26 | 13 | 22 |
      | Right-click, without one | 15 | 9 | 12 |
      | Write, visible buttons | 19 | 19 | 24 |
      | Write, items behind menu buttons | 53 | 29 | 29 |
      | Style tab, buttons | 15 | retired: 0 | 15 |
      | Companion, buttons and sections | 15 and 7 | 15 and 7 | 18 and 7 |
      | Critique, buttons | 6 | 6 | 11 |

      Write's 53 includes one new line, the Style checks summary. Lowering
      the baseline to these figures is still yours to agree.
- [ ] **Contact details for the title page (9.2).** Standard manuscript format
      puts your address, phone and email under your name. The app has nowhere
      to keep them. Add a place (Publishing tab), or keep adding them by hand?
      *Answered 24 Nov: one place to update name, phone, email and address. Built: try it in section 1 ("Contact details on the title page").*
- [ ] **Saving into a shared folder.** Two projects saved in one folder could
      also collide over chapter folders (found in R.7; neither of your
      projects is set up that way). Want a warning when saving a project into
      a folder that already holds another project file? That would be a
      small piece of its own, since it touches saving.
      *Answered 26 Nov: yes, the warning should exist. A small piece of its own, since it touches saving ("Shared-folder warning", section 5).*
- [ ] **D.9: did a quiet message go somewhere you'd rather keep a box?**
      You said you'd likely have notes once you see it. Each moved message
      is one word to move back (``notify.done``/``notify.empty`` →
      ``QMessageBox.information``); name it under D.9's *Review notes*. Also
      still open: "Draft #N saved" and "Created draft …" stay boxes unless
      you say move them.
      *Answered 24 Nov: "Draft #N saved" and "Created draft …" are visible but no box: a bold, tinted status-bar line for 20 seconds. Done.*

      *Answered 26 Nov (the recommendations): no; keep them quiet.*
- *(Answered 24 Nov: you said go; left here for reference.)* **D.9's list has arrived.** Read the table in
      [D.9's Outcome](pieces/48e-D.9-fewer-interruptions.md#outcome). It
      sorts 68 message boxes:
      - 9 "done" messages become a status-bar line;
      - 40 "nothing to do" messages become a quiet line;
      - 19 stay boxes.

      Two of the boxes could also move if you agree: "Draft #N saved" and
      "Created draft …". Mark changes under its *Review notes* and say go.

- [ ] **D.8: the app-wide button colour.** Every button that sets no style
      of its own is indigo, from the app-wide style in `styles.py`. D.8
      made the screens above plain one by one. Changing the app-wide rule to
      plain would make every other screen calm at once (Plot, Characters,
      World, the assistant…), but changes all of them in one go, before
      each is looked at. Do it now, or screen by screen as D.8 repeats?
      *Answered 24 Nov: "do a tidy without losing features, in one go".
      Done: see "The app-wide tidy" in section 1.*
- [ ] **D.8: the main button on two screens.** The Critique's coloured
      button is now "Check readiness" (Run Critique is plain, same size);
      the Planner has none (its candidates are "+ Add" and "AI Generate").
      Say if you want either the other way.
      *Answered 24 Nov: the Critique's is Run Critique; on the Planner the
      plan comes first, and with AI set up the conversation is the
      centrepiece. Done: Run Critique is coloured, Check readiness plain;
      the Planner colours "+ Add" without AI and "🤖 AI Assistant" with it.*

- [ ] **P.2a: remember the style switches?** No style check's tick is kept
      between sessions today (Style on/off included), so the four new
      checks must be ticked again after each restart. Keep it that way, or
      remember the ticks per project (a small stored-data change, its own
      piece)? If remembered, should Pronouns and Acronyms, which meet the 4
      in 5 target on the marked set, start on for new projects? Few
      transitions and Alliteration do not (they flag deliberate choices) and
      would stay off.
      *Answered 24 Nov: yes, remember them per project, and Pronouns and Acronyms start on for new projects. Built (P.2a addendum); try it in section 1, "Remembered style switches".*
- [ ] **P.2a: Write's menu count.** The four switches take Write's menu
      items from 48 to 52 (baseline 29). Part of decision 11 (does a submenu
      count as one entry?).
      *Answered 24 Nov: settled by the new counting (29).*
- [ ] **4.1: one more entry on a flagged word's right-click menu.**
      "📌 This is intentional" is added to the flag section, after Ignore;
      nothing was folded into it, because Ignore lasts only the session and
      Add to Dictionary only covers spelling. The harness right-clicks plain
      text, so its counts do not change. Keep it as an entry of its own?
      *Answered 24 Nov: keep it.*
- [ ] **4.1: should Not a problem also hide the underline?** Today the
      card's Not a problem stops a pattern in the report and the queue, but
      the editor still underlines it; "This is intentional" hides it
      everywhere. Keep that difference, or make Not a problem hide the
      underline too (a one-word change in `intentional.intended_keys`)?
      *Answered 24 Nov: yes. Done (`intentional.intended_keys`).*

- [ ] **P.3: use CONLIT for sentence length?** CONLIT (the Training
      Studio's download: statistics for about 2,750 contemporary books) has sentence
      length for mystery, science fiction, romance and historical fiction, from
      many books each, but it is counted with a different tokenizer
      (it likely counts punctuation as words), so its figures would not
      compare with the app's own count and could mislead. P.3 leaves it out
      and uses only books measured by the app's own checks. Keep it out, or
      add it once the two counts have been compared on the same books?
      *Answered 24 Nov: CONLIT works; use it. Built: its tokens per sentence are divided by
      1.12 to give the app's words per sentence (measured on the benchmark prose), and it
      sets sentence length for genres it has five or more books for. Try it in section 1
      ("CONLIT sentence length (P.3)").*
- [ ] **P.3: five books before a genre is used.** With fewer, a range is
      so narrow that published chapters fail it (shown on the benchmark in
      P.3's *Outcome*). Keep five, or ask for more?
      *Answered 24 Nov: five is fine.*
- [ ] **H.1: the nudge's numbers.** The nudge asks when a project's last
      7 writing days grew the manuscript by under 200 words in all (words
      added minus words cut). Keep 7 and 200, or change them (two constants,
      `NUDGE_DAYS` and `NUDGE_MIN_NEW` in `src/data/writing_habit.py`)?
      *Answered 24 Nov: keep the nudges as they are unless you turn them off.*
- [ ] **H.1: does pasted or imported text keep the streak?** A day whose
      only change was a paste or an import of more than 300 words counts as
      a writing day today (the words are listed as "pasted or imported", not
      written, and never count toward a goal). Keep that, or count only
      typing, cutting and revising?
      *Answered 24 Nov: a paste or an import alone does not count. Done:
      such a day is still recorded and shown, but is not a writing day.*
- [ ] **D.4: the new top-level tab count.** The harness now counts the
      main window's top-level tabs: 5, against 10 in
      `screens_baseline.json` (`main_window.top_level_tabs`). Agree 5 as
      the new baseline and a session writes it in. Every other count is
      unchanged. One count the harness does not keep rose: right-clicking a
      top-level tab offers one entry ("Open … in Its Own Window") without
      Multi-Window Mode switched on (before, the menu was empty unless it
      was on); the brief asked for this.
      *Answered 26 Nov (the recommendations): agreed. Written into `screens_baseline.json` (top_level_tabs 5).*
- [ ] **D.4: when to retire the old ten tabs.** During the trial, Settings ▸
      ✨ AI Features ▸ Main tabs switches back to the ten (rule 11). When
      you have used the five groups on both projects and agree, a small
      step removes that switch, and the old `SecondaryWindow` (no longer
      used) with it; the stored setting is left in place, unread. Say when,
      or keep the switch for good.
      *Answered 26 Nov: Retire once everything in section 1 is checked, in one piece with the other old screens, so nothing is there twice ("Retire the old screens", section 5).*
      *Changed 26 Nov: retirement waits only on the four groups for the old screens (D.4, D.5, the One Improve window D.2b and D.2c, the manuscript tree D.10) and the 0.3 safety check; the rest of section 1 is checked before 9.1.*
- [ ] **D.4: reopen windows at start-up?** A screen left in its own window
      comes back into its tab when the app restarts (as the Critique's
      window always has: 2.5 recorded it but nothing reopened it). Keep
      that, or reopen whatever was out (a small change to what the app
      shows at start)?
      *Answered 26 Nov (the recommendations): keep as built: a screen comes back into its tab.*

- [ ] **D.5: when to retire the old analysis windows.** During the trial,
      each analysis's tab has "Show in a window (old)". When you have used
      the reports on both projects and agree, a small step removes the two
      old windows (`ProseAnalysisDialog`, `PromiseCheckDialog`) and that
      link. Say when.
      *Answered 26 Nov: Retire once everything in section 1 is checked, in one piece with the other old screens, so nothing is there twice ("Retire the old screens", section 5).*
      *Changed 26 Nov: retirement waits only on the four groups for the old screens (D.4, D.5, the One Improve window D.2b and D.2c, the manuscript tree D.10) and the 0.3 safety check; the rest of section 1 is checked before 9.1.*
- [ ] **D.5: the new reports in the full critique?** Promises, Prose
      profile fit, Character check, Plot vs plan and Writing hints run only
      from Analyze ▾ (and "Run again"). Adding them as tick boxes in
      Detailed critique would add five controls to the Critique. Keep them
      out, or add them (and to which runs: "Critique this chapter (all
      reports)" too)?
      *Answered 26 Nov (the recommendations): keep them out (no new controls).*

- [ ] **4.3: when is a check toned down?** Built: after at least 20
      answers to its fixes (Accept, Not a problem, intended; Skip does not
      count) with fewer than two in five accepted, since it was last
      brought back. Keep these figures, or name others (a later or earlier
      point, or a different share).
      *Answered 26 Nov (the recommendations): keep these figures.*

- [ ] **The chapter's prose profile: the Companion's chat too?** "Prose
      profile" and "review my prose" work in the AI Assistant chat (side
      panel). The Companion's chat doesn't know them yet. Add them there
      (a few call lines, no new controls), or keep one place for them?
      *Answered 26 Nov (the recommendations): keep one place (the AI Assistant chat).*

- [ ] **V.1: the one-time copy of the ratings store.** Before it adds the
      fingerprints, V.1 copies the whole store aside once (rule 15):
      `rephrase_history.db.before-voice`, about 1.9 GB, because the store
      also holds about 200,000 downloaded corpus rows. Your own ratings are
      about 6,000 rows. Keep the full copy (safest; needs 1.9 GB once), or
      copy only your own rows (a few MB; the corpus rows can be downloaded
      again)? Nothing is copied until the app next opens.
      *Answered 26 Nov: keep the full copy (safest, rule 15); confirmed by you. Note: your own rated rewrites are 398 rows, not about 6,000 as written above.*
- [ ] **V.1/V.2: which ratings shape the voice groups.** Only Rephrase
      ratings get a fingerprint. The 250 rows made from downloaded corpora,
      and rows with no project, are left out of the grouping (they aren't
      your voice) and keep working as today. Say if you want any kept in.
      *Answered 26 Nov (the recommendations): as built: corpus rows and rows with no project stay out of the grouping.*
- [ ] **P.8: where it shows.** Built in both places: the full section on
      each character (Story ▸ Characters), and a scan of the chapter's
      characters in the Critique's Character check (no controls added).
      Keep both?
      *Answered 26 Nov (the recommendations): keep both.*
- [ ] **P.8: how sensitive.** An absence counts from 3 chapters. Speech is
      compared only in chapters where the character has 5 or more lines,
      against 8 or more elsewhere; a change is marked when line length
      doubles (and differs by 5+ words) or contractions, formality or
      swearing flip. Keep these, or name others after trying it?
      *Answered 26 Nov (the recommendations): keep these figures.*
- [ ] **P.8: two limits.** Novellas are analysed one manuscript at a time,
      not across all of them; the model's arc answer isn't saved (asked
      again after reopening). Worth more work, or fine as is?
      *Answered 26 Nov (the recommendations): fine as is.*
- [ ] **P.6: keep the n-gram data?** It uses 15.4 GB. Harder confused
      words caught went from 13% to 38% (all seeded mistakes 71% → 75%),
      with no new false alarms on clean prose; the Q.2 table didn't move
      (its three misses, to/too and it is/its, aren't pairs the data
      covers). Remove in Settings ▸ Language deletes it.
      *Answered 26 Nov (the recommendations): keep it.*
- [ ] **Old LanguageTool servers still running.** About 40 were left by
      earlier app, script and test runs (24 and 25 November) before the
      fix; each holds memory. The session wasn't allowed to stop them.
      With the app closed: `pkill -f languagetool-server`.
      *Answered 26 Nov (the recommendations): done; none are left from before the fix (only the running app's own).*
- [ ] **V.2: two calibration choices (technical; confirm or ask).**
      "Same voice" was measured as the first half of a book against its
      second half (ratings come from different chapters), giving "alike"
      at 0.45 and "different" at 0.67, and 30 distinct passages before a
      project counts. And one source is split into two voices only at a
      higher bar (1.25): at the ordinary one, 29 of 55 single books split
      wrongly; at 1.25, 1 of 55. Naming narrators makes them separate
      sources anyway.
      *Answered 26 Nov (the recommendations): confirmed.*
- [ ] **V.2: a group with one project** reads "very alike" (nothing to
      compare). V.5 will show "one project" instead, unless you prefer
      otherwise.
      *Answered 26 Nov (the recommendations): show "one project".*
- [ ] **6.1: listening choices.** Built: with text highlighted, only the
      highlight is read and marked; otherwise the whole chapter from the top
      (*answered 25 Nov: your fix*); Space, M and Esc
      are taken over only while listening; M toggles a mark. With a neural
      voice each sentence is made separately, so there may be a pause
      between sentences: acceptable, or use the system voice for Listen?
      Listening across several chapters with marks is left out ("Read
      chapters…" is unchanged).
      *Answered 26 Nov (the recommendations): the pause between sentences with a neural voice is acceptable; several chapters stay left out.*
- [ ] **V.4: order of examples within a group.** Built: your "excellent"
      ratings first, then this project's, as today, and closest in voice
      within each. Measured without a model on 87 rated passages: voice
      fit 0.894, against 0.885 today and 0.871 for closest-in-voice alone
      (so that wasn't used). The big gain is a new book in a known voice:
      all its examples come from its own voice, against about half today.
      The real test, new rewrites with a model, is still to run.
      *Answered 26 Nov (the recommendations): keep as built.*
- [ ] **V.4: a kept-to-itself project and the groups.** Its ratings are
      never used as examples elsewhere, but still help decide the voice
      groups. Leave them out of the grouping too?
      *Answered 26 Nov (the recommendations): keep as built (still helps decide the groups).*
- [ ] **V.4: where the switch is kept.** In a small file beside the
      project, `<project>.ratings.json`. If you rename or move a project,
      its old ratings keep the old path, so the switch no longer covers
      them. Fine, or worth handling?
      *Answered 26 Nov (the recommendations): fine as is.*
- [ ] **V.5: where it lives.** In the Training Studio's Browse rows, the
      one screen that already lists and removes ratings, so you leave the
      writing app to reach it. A shortcut in the writing app would add a
      menu entry (rule 13). Add one, or keep it in the Studio?
      *Answered 26 Nov (the recommendations): keep it in the Studio (no new menu entry).*
- [ ] **V.5: changing a rating to Poor or Bad** leaves its "accepted" flag
      as it was (as rating changes always have). Should it also mark the
      rewrite as not accepted?
      *Answered 26 Nov (the recommendations): keep as built (the accepted flag is left as it was).*
- [ ] **6.2: marks and stages.** Marks are line-stage fixes (they show in
      Next fixes at Line, always in the notes). The brief said "unless you
      say otherwise", but a control for it would add to a count. Keep as
      built, have marks follow the chapter's stage, or add a stage choice
      to Read Aloud ▾ → Marks in this chapter?
      *Answered 26 Nov (the recommendations): keep as built (line-stage fixes).*
- [ ] **V.3: naming with only the on-device model.** The model is never
      loaded just to name groups, so names appear after something else
      (Rephrase) has loaded it. Right, or should opening the groups view
      load it?
      *Answered 26 Nov (the recommendations): right as built (never loaded just to name groups).*
- [ ] **V.3: the description shown.** The model's one line replaces the
      measured description in the tree (the measured one moves to the
      tooltip). Keep, or show both?
      *Answered 26 Nov (the recommendations): keep (the measured line in the tooltip).*
- [ ] **D.2a: review the One Improve window design** (its brief, section
      *Design*). In short: one window, "Improve", with four tabs:
      💡 Suggestions · ✨ Rephrase · 🔍 Expand · 📝 Critique (Critique is
      Suggestions' what-works/what-doesn't, moved to its own tab, same
      model call). Each tab's options on top (Rephrase's 25 options behind
      "▸ Change options"); below, shared by all tabs: the versions (each
      labelled with its tab), your version (editable, ↺ Reset), the
      changes and why, ratings, Talk it through, and Close / ✓ Accept,
      which never scroll away. All 12 ways in land there; ratings, models
      and voice-group examples work exactly as today; old windows stay
      behind a trial switch. One tab shows 9–11 buttons, against 24 across
      the three windows now. Mock-ups at 1024×600 and 1440×900 are in the
      brief. Then answer:
      1. Critique last (as built) or second?
      2. Count right-click ✨ Improve this ▸ as one group (9/13 → 7/11;
         nothing on screen changes)? Recommended: yes.
      3. Tab name "Expand" (old name in its tooltip) or "Overly
         descriptive?"? Recommended: Expand.
      4. Trial switch starts on? Recommended: on, as D.4's five tabs.
      5. Allow rating a version made in Expand? Recommended: yes.
      6. Drop Rephrase's "Discard your edit?" question (edits now stay with
         their version)?
      7. The draft window's Rephrase opens the whole window (Suggestions and
         Expand work on drafts too)? Recommended: yes.

      *Answered 25 Nov:*
      1. Critique is second.
      2. Yes, one group.
      3. Expand.
      4. On.
      5. Yes, it can be rated.
      6. Drop the question: selecting the rephrased text replaces the
         highlighted text.
      7. Yes, the whole window.

      *Recorded in the D.2a, D.2b and D.2c briefs and README decision 16.*
- [ ] **0.3: the screen check's lines.** (a) A section that was empty and
      that the window fills with defaults (the Video Studio always does)
      is a note, not a problem: right? (b) The screen step runs on every
      safety check (`--no-screens` leaves it out): keep, or make it
      opt-in? (c) Each manuscript opens one chapter, the first with text:
      enough, or every chapter (slower)?
      *Answered 26 Nov (the recommendations): (a) yes, a note; (b) keep it on every safety check; (c) one chapter is enough.*
- [ ] **D.8: main buttons and two small things.** (a) Where a screen had
      a choice, "Add" was made the main button (the plan first, as on the
      Planner): Video Studio Add over Stitch, Publishing Add over Publish,
      Characters Add over Generate. Should any switch to the AI action
      when AI is set up, like the Planner? (b) The Plot screen and the
      Planner use slightly different greens and oranges for the arc
      stages: make them one set? (c) "➕ Add Hierarchy" reads "Add
      Hierarch" at 1024×600 (as before): shorten the label or widen the
      list?
      *Answered 26 Nov (the recommendations): (a) keep Add as the main button; (b) leave the two sets of colours as they are; (c) fix it in the U.3 sweep (confirmed by you).*
- [ ] **D.9: four kinds of box left on purpose.** Say which to make quiet:
      (a) "Image saved to …" and the chapter-deck exports (4): a status
      line with Show file, like other exports? (b) "Open a project before
      saving / loading a storyboard" (2)? (c) the map tool's instructions
      (3): a status line lasts only 8 seconds, so keep them as boxes?
      (d) 165 boxes in separate windows (Training Studio 47, Video Studio's
      editors 74, Settings 10, others): give those windows a status line
      so they can go quiet too?
      *Answered 26 Nov (the recommendations): keep all four kinds as boxes.*
- [ ] **D.2b: the Improve window's figures and Talk it through.**
      (a) Agree the window's counts as its baseline: Suggestions tab 10
      buttons, Critique 9, Expand 12; 1 section; 3 tabs (4 after D.2c).
      Recommended: agree (the three old windows had 24 buttons between
      them). (b) Talk it through is a column only when the window is
      1,200 px wide or more (the app's rule for "narrow"); the window opens
      1,100 wide, so it starts as a closed section until you widen it.
      Keep that, or open the window wider (about 1,250) where the screen
      allows, so the column shows at once? Recommended: keep; the window
      remembers its size once you widen it.
      *Answered 26 Nov (the recommendations): (a) agreed, written into `screens_baseline.json`; (b) keep (a closed section below 1,200 px).*
- [ ] **D.2c: the Rephrase tab's figures.** Agree them as part of the
      window's baseline: 12 buttons, 2 sections (▸ Change options, Talk it
      through), 4 tabs, the 25 options out of view until opened (the old
      window: 9 buttons and the 25 options in view). Recommended: agree.
      *Answered 26 Nov (the recommendations): agreed, written into `screens_baseline.json` (`improve_rephrase`).*
- [ ] **D.2c: two old Rephrase slips, found while building (not changed,
      so the rows stay the same as before).** (a) Every Rephrase rating
      row is stamped with the *first* option's style ("concise/neutral"),
      whichever option you rated, so the training data cannot tell styles
      apart. Fix it, as a small piece of its own (new rows only; old rows
      stay as they are)? Recommended: yes. (b) "Auto-detect from text" never
      shows in the character-voice list, so speaker detection never runs
      from it. Fix it in the same small piece? Recommended: yes.
      *Answered 26 Nov (the recommendations): fix both, as a small piece of its own (new rows only).*
- [ ] **D.2c: when to retire the three old windows.** Once you have used
      the Improve window on both projects, retiring the old Rephrase,
      Suggestions and Overly descriptive? windows (and the switch) is its
      own small step (rule 11). Recommended: after a week of use on both
      projects.
      *Answered 26 Nov: Retire once everything in section 1 is checked, in one piece with the other old screens, so nothing is there twice ("Retire the old screens", section 5).*
      *Changed 26 Nov: retirement waits only on the four groups for the old screens (D.4, D.5, the One Improve window D.2b and D.2c, the manuscript tree D.10) and the 0.3 safety check; the rest of section 1 is checked before 9.1.*
- [ ] **6.2: order and undo.** Marks come before other line fixes of the
      same standing. Clearing a mark has no undo (like Dismiss on notes
      today). Both fine?
      *Answered 26 Nov (the recommendations): both fine.*
- [ ] **8.1a: review the job-queue design** (its brief, section
      *Design*). In short: "Check the book with the model…" becomes a
      job that belongs to the app, not the Critique screen, so it keeps
      going while you write, with the Critique closed. A small file beside
      the project (`<project>.jobs.json`) remembers an unfinished check;
      results stay in the readiness file as today, so resuming simply
      carries on from the first chapter not yet judged. If the model
      server stops answering part-way, the job pauses with a plain
      message, tries again every 5 minutes and carries on by itself. One
      job at a time, always inside the app, giving way to you between
      requests, so the on-device model is never run twice at once. The
      Check readiness button reads Pause / Resume while a job exists; one
      line at the right of the status bar shows "📖 Book check · 12 of
      40" on any screen. A job never changes your text, only adds
      results. No new window, no new button. Then answer:
      1. Carry on by itself two minutes after the project opens, with no
         question when you quit? Recommended: yes.
      2. Server gone: retry every 5 minutes for up to 12 hours, then stay
         paused? Recommended: yes (refused keys are never retried).
      3. Keep the Mac awake while a check runs (the screen still sleeps)?
         Recommended: yes.
      4. Allow jobs on the on-device model, taking turns with you?
         Recommended: yes (or: server and cloud only).
      5. Rename the button "Stop" to "Pause" / "Resume"? Recommended: yes.
      6. Show the status-bar line on every screen while a job exists?
         Recommended: yes.
      7. A later small piece so measurement scripts refuse to start while
         the app holds the on-device model (what crashed it)?
         Recommended: yes, after 8.1b; decision 12 stands until then.
      8. Switching project pauses the job until you reopen that project?
         Recommended: yes.
      *Answered 26 Nov (the recommendations): yes to all eight. 8.1b can start (needs the server).*
- [ ] **4.2: voice drift** (dropped at its gate; the brief's *Outcome*).
      1. **Drop it, as the brief says?** The measure catches 74% of
         chapters by another author, but none of the 14 sets of a model's
         rewrites of your passages, and the rewrite mark caught only 1 in 5
         model rewrites. Thresholds tried: a chapter has moved at **0.70**
         (4.4% of untouched published chapters reach it; 2 of your 46
         untouched chapters, both earlier drafts of Born in Blood); a
         lower bar of 0.40 would still miss the tone rewrites and would
         mark one untouched chapter in five. Recommended: **drop it** (done;
         it is in `cut.md`, and the script stays so it can be rerun).
      2. **Try again later with a word-based measure?** Rates of common
         words saw the 74 plain rewrites (0.44 against 0.00 for your own
         text) but not the tone rewrites (0.28), and 74 rewrites are too
         few to set a bar on. Recommended: **not now**; rerun the script
         when there are a few hundred plain rewrites rated, and reopen 4.2
         only if section 4 a) then separates (most sets over the bar, your
         own sets under it).
      *Answered 26 Nov (the recommendations): 1. drop it; 2. not now.*
- [ ] **9.3: the submission package** (the brief's *Outcome*).
      1. **Its screen counts.** With nothing chosen, the Publishing tab is
         as in the baseline (4 buttons, 1 section). With the package open
         it shows 6 buttons and 4 menu items (Draft and More ▾ added), as
         an agent's page adds Compose Email. Make those figures the
         package's own baseline (`publishing_package`)? Recommended: yes.
      2. **Comparable titles.** The genre list holds only public-domain
         classics, so the candidates are old books, and the screen says
         agents want recent ones. Keep candidates from the genre list as
         built, or show none and leave only your own line?
         Recommended: keep them, with the note (they are honest and help
         with "who it's for").
      3. **Opening an empty document fills it in by itself** (from the
         story, no model, saved to the drafts file). Keep, or wait for a
         click? Recommended: keep (an empty page says nothing).
      4. **The query letter and the agent list.** Address the query to the
         agent chosen in the list, and make Compose Email open it?
         Recommended: yes, as a small later step (not built here).
      *Answered 26 Nov (the recommendations): 1. yes, written into `screens_baseline.json` (`publishing_package`); 2. keep the candidates with the note; 3. keep; 4. yes, as a small later step.*
- [ ] **A crash seen only in tests: the grammar check's results.** Found
      while 9.3 was built. Five test files run together without the rest
      of the suite (publishing goal, writer contact, one look, screen
      harness, fewer top-level tabs) abort in
      `enhanced_text_editor._on_grammar_results`. They did the same before
      9.3. The full suite passes, and your `crash.log` shows no crash.
      Since the app sets no exception hook, an error raised there in the
      app would close it. Track it down as a small fix of its own? That
      file is over 3,000 lines, so the fix goes in a new module with only
      call lines in the editor. Recommended: yes, before the U.3 sweep.
      *Answered 26 Nov (the recommendations): yes, a small fix before the U.3 sweep.*
- [ ] **Round 6: two test-only weak spots, found while fixing the grammar
      abort (not changed).** (a) The editor's typing timer has no parent
      (`QTimer()` in `enhanced_text_editor.py`), so an editor being closed
      can lose it first; the new check covers grammar results, but giving
      the timer a parent (`QTimer(self)`) removes the cause. (b) The one-look
      test starts a real LanguageTool server and leaves a half-closed editor
      behind; and six tests in `tests/test_next_fixes.py` fail when run after
      the other editor tests (they pass alone and in the full suite).
      Recommended: fix both in 9.1's final sweep (a one-line change in the
      editor and test set-up only).
      *Answered 26 Nov: fix both in 9.1's final sweep.*
- [ ] **D.10: two things.** (a) **A stray folder.** If a move needs a
      folder name that an unused folder already has, that folder is kept
      beside it as `chapter_NNN_2` (never deleted), and Undo gives it its
      name back. Keep that, or move such folders somewhere else?
      Recommended: keep. (b) **Moving while a draft is open.** While
      "Editing:" shows a draft, a move is refused with a message. Keep, or
      have the app switch back to the manuscript by itself and then move?
      Recommended: keep (a move changes the manuscript, not the draft, and
      switching by itself could surprise). The old tab row is retired with
      the other old screens, as you said.
      *Answered 26 Nov: (a) keep the numbered folder; (b) keep the refusal.*
- [ ] **D.10: the older whole-manuscript move.** "Move main chapters into
      this novella" (from before D.10) copies, checks, then deletes, where
      D.10's chapter move renames in place and can be undone. Bring the
      older one onto the new move, as a small piece? Recommended: yes,
      with the "Retire the old screens" piece.
      *Answered 26 Nov: yes.*
- [ ] **Other formats (phase F).** *Answered 26 Nov, recorded in README
      decision 18 and the F.0 brief:* a kind per project (Novel, Video
      series, Podcast, Editorial series, Journalism); the words set by the
      kind and editable; an uploaded video goes to the Studio for the
      selected chapter and becomes a card refined there; spoken kinds gain
      a runtime estimate, hook and retention checks, checks for the ear,
      speakers and cues; nonfiction gains a sources list, an
      unsourced-claim check, real people and a timeline, with fiction
      checks off; publishing prepares a video package, a podcast package,
      an article export, a series page, a compilation of a project with
      its novellas, and one novella on its own as a novel, story or short
      story; a new phase after the final sweep. A video stands for a
      chapter in a novel, novella or story, and for an episode in a video
      series or podcast (confirmed 26 Nov). **Still to answer, in
      F.0's design:** the exact words for each kind; how a true story is
      marked; where a video file is kept (copied or linked).
      *Answered 26 Nov in F.0's seven questions below.*
- [ ] **F.0: review the project-kinds design** (its brief, section
      *Design*). In short: the kind is one key in the project file, written
      only when the kind is not Novel, so **a Novel project's file never
      changes**. One module holds the kinds and their words; for a Novel
      every screen shows exactly today's text. Kind-only data (minutes,
      targets, series status, People, dates, which card is a chapter's
      video) goes in a new `<project>.kind.json`, and sources in a private
      `<project>.sources.json`, each made only when first used. Changing
      kind deletes nothing and offers Undo. New Project gains a Kind field;
      the kind is changed in Revise ▸ Prose Profile ▸ Project Targets.
      Build order: F.1, F.14, F.2, F.3, then spoken (F.4, F.10, F.5, F.6,
      F.11, F.13), then nonfiction (F.7, F.8, F.9, F.12), then F.15. Then
      answer:
      1. **The words.** Main manuscript: Main channel (Video series), Main
         feed (Podcast), Main column (Editorial series), Main collection
         (Journalism); Novella: Series, Season, Series, Series; Chapter:
         Video, Episode, Part, Article; a heading inside one: Section or
         Segment; "Project" stays. Recommended: as listed.
      2. **A true story** is a tick, not a sixth kind; not shown for
         Editorial series or Journalism (always true); also offered for a
         Novel (memoir). Recommended: yes.
      3. **A chapter's video is copied into the project** (the Studio's
         rule today), with its size and the free space shown first for
         files over 1 GB. Recommended: yes.
      4. **The one visible change in a Novel project** is the Kind row in
         Prose Profile and in New Project. Recommended: accept.
      5. **Marking in a script:** `## Heading` for sections (they become
         timestamps), `[B-ROLL: …]`, `[MUSIC: …]`, `[AD BREAK]` for cues,
         `HOST: …` for a speaker (only known names count). Recommended:
         accept.
      6. **Each kind's export takes Publisher Ready's place** in its
         Export menu (Script, Transcript, Article), so no menu grows.
         Recommended: yes.
      7. **Series status:** drafted and revised come from the chapter
         stages; only planned, recorded (or filed) and published are
         stored. Recommended: yes.
      *Answered 26 Nov (the recommendations, all seven): 1. the words as
      listed; 2. a tick, not a sixth kind; 3. copied into the project;
      4. accepted; 5. accepted; 6. yes, it takes Publisher Ready's place;
      7. yes. Recorded in README decision 18 and the F.0 brief. F.1 can
      start after 9.1.*
- [ ] **A bug the design found, already affecting novels: moving a chapter
      can lose its Studio cards.** When D.10's move has to give a chapter a
      new id (another chapter in the target has the same one), it updates
      the characters' readings but not the Studio's cards and decks, which
      keep the old id. The cards stay in the Studio, but no longer belong
      to the chapter. Rare (ids are random; it needs a chapter copied
      between manuscripts), but it should not happen. Fix it as a small
      piece now (the Studio's chapter ids join the move and its Undo)?
      Recommended: yes, next.
      *Answered 26 Nov: yes, next ("Studio cards follow a moved chapter",
      section 5).*
- [ ] **Three more things the design found (no action now; for the
      pieces named).** (a) Saving writes every field of the project with
      its default, so any new field on a project, chapter, character or
      card would change every Novel project's file; phase F adds no field
      to them (F.1 tests it). (b) The Studio stores full paths to its
      media, so a moved project folder loses them (F.10 looks in the
      project's own folder first). (c) The export uses the open
      manuscript only; a novella is exported by opening it first (F.14
      fixes this).
- [ ] **U.3a: two things.** (a) **Read Aloud at exactly 1024 px.** With
      the side panel closed, 🗣 Read Aloud now sits behind the toolbar's
      ››, because the chapter list takes its natural 250 px (before, the
      editor's oversized minimum squeezed it to 228). Narrow the list to
      about 220 px on every screen to bring Read Aloud back, or keep it?
      Recommended: keep (it is one click away, and the list's names are
      easier to read). (b) **Wrapping rows.** The Companion's note buttons
      and the scorecard legend now wrap onto a second line in a narrow
      panel, instead of making the panel wider. Keep? Recommended: keep.
      *Answered 26 Nov: (a) keep. (b) Wrap only where it doesn't look odd:
      **shorten, then wrap.** Details (the legend, notes text) wrap freely.
      Titles and headings never wrap: they shorten with … and show the full
      text on hover. Buttons first switch to shorter words, icon kept, full
      name in the tooltip (💡 Suggest fix → 💡 Fix, Mark beat done → ✓ Beat,
      Dismiss → ✕), and wrap only if that still doesn't fit. Icon-only
      buttons stay only where they already are (🗑️). Applied in U.3b, to
      U.3a's rows too (the U.3b brief).* Built in U.3b (section 1).
- [ ] **7.2: three things.** (a) **Which model the Critique uses.** With
      no Critique model chosen, it falls back to your Plot model
      (`model_for_plot`: Cydonia 24B, in `~/.creativeos/config.json`); the
      tension proof ran on Gemma 4 26B (your main local model). Choose
      Gemma for the Critique (Settings, one choice), or have a session rerun
      the proof on Cydonia (app closed)? Recommended: rerun on Cydonia, so
      the proof holds for the model you actually use.
      *Answered 27 Nov: try Cydonia as well.* **Done 27 Nov: Cydonia fails
      the bar, Gemma passes** (7.2's Outcome, addendum). Cydonia's tension
      answers could be read only 29% of the time (it rates beats in its own
      format and runs out of room); its judgement itself is steady. Its
      scene outline is better (finer scenes, no fake scenes, Born in Blood
      ch. 1 read correctly: 0 of 4 "changes nothing" against Gemma's 4 of
      4), but it is about 7 times slower (about 80 s a chapter against 12).
      With Cydonia today the app shows no tension and no check is affected,
      but it asks the unreadable tension question again on every check
      (about 19 s a chapter). Nothing changed. **Three answers needed:**
      1. **Stop the wasted request:** remember "couldn't be read" with the
         chapter's text, so a model that fails isn't asked again until the
         chapter changes. Recommended: yes, a small fix.
      2. **The Critique's model:** Gemma (tension works, about 7× faster)
         or Cydonia (better scene reading, no tension). One model does both
         (rule 2: no per-request model setting). Recommended: Gemma if the
         tension curve matters to you; Cydonia if the outline matters more.
      3. **A firmer tension prompt** (pre-filled answer line), then rerun
         the proof on both models: later, optional. Recommended: yes, as a
         small piece after 1, since it could give Cydonia tension too.
      For (c), "changes nothing": with Cydonia it reads as plausible quiet
      beats; Gemma's misreading caused the over-flagging. Recommended: keep
      it on.
      *Answered 27 Nov: 1. yes, stop the wasted request. 2. Tension
      matters more, and the better substantive model matters; the model
      stays yours to choose in Settings (the Critique's model; nothing
      hard-wired). Until step 3 says otherwise, choose Gemma as the
      Critique's local model there. 3. yes, a firmer prompt and a rerun on
      both models. Queued after 7.4 (1 needs no model; 3 runs with the app
      closed).* **Done 27 Nov (round 13):** 1 built; 3: both pass with the
      new prompt (Gemma kappa 1.00 / 0.96, Cydonia 0.85 / 0.78; Cydonia only
      uses 3 to 5, Gemma 2 to 5). **Your choice in Settings ▸ the Critique's
      model:** Gemma (recommended: steadier, fuller curve, about 6× faster)
      or Cydonia (finer scenes, no false "changes nothing"). Note: chapters
      rated with the old prompt keep those ratings until they change, so a
      book can mix the two (all within one point on Gemma).
      (b) **Scene breaks.**
      Your chapters have no break lines, so the outline and the chart see
      one scene per chapter (the model found 1 to 6). Adding `***` between
      scenes gives the chart a point per scene and plan matching more to go
      on. Your call as the writer; nothing changes if you don't.
      *Answered 27 Nov: add markers for scenes, but not in the text. Brief
      written: [7.4 Scene markers](pieces/59b-7.4-scene-markers.md) (kept
      beside the chapter; added from the outline's "Use the model's scenes"
      or the right-click; shown as a margin line; exports unchanged unless
      you tick "Mark scene breaks"). Built after the Cydonia run.*
      (c) **"Scenes that change nothing"** over-flags on this model (all
      four of Born in Blood ch. 1). Keep the check on, turn it off by
      default, or decide after (a)? Recommended: decide after the Cydonia
      rerun.
- [ ] **7.4: four things.** (a) **Where "Scene break here" sits.** To keep
      the right-click count at 7 / 11, More ▸ 📝 Add Annotation became a
      submenu, More ▸ 📝 Note or scene break ▸ (Add Annotation, View
      Annotations, Scene break here), counted as one 📝 group, as the
      toolbar's 📝 is. Add Annotation is one level deeper on the right-click
      (still one click on the toolbar and Ctrl+Shift+N). Keep that, or put
      the scene entry straight in More ▸ and raise the baseline by one?
      Recommended: keep. (b) **Publisher Ready** ignores markers (it has no
      dialog). Always mark them there, or never? Recommended: always, since
      a publisher-ready file should show scene changes. (c) **The export
      tick** starts off each time. Remember your last choice? Recommended:
      yes, per project. (d) **Older tension ratings** stay hidden for a
      chapter once it is marked, until the next check with the model rates
      the marked scenes. Fine? Recommended: fine.
      *Answered 27 Nov: the recommendations: (a) keep; (b) Publisher Ready
      always marks scene breaks; (c) remember the export tick per project;
      (d) fine. (b) and (c) are built with D.13b.*
- [ ] **V.4: the real trial (information).** No measurable gain and no
      harm (+0.007, within chance on 16 pairs). Keep V.4 as built?
      Recommended: keep (it does what it was built for); revisit with your
      own blind ratings later if you want proof.
      *Answered 27 Nov: keep as built.*
- [ ] **D.11: three things found while retiring.** (a) **Two old
      windows kept in the code, with no way in:** the old Suggestions
      (`PassageCritiqueDialog`) and Overly descriptive? (`ExpandStatementDialog`)
      windows. The Improve window uses parts of their modules and about a
      dozen tests check features through them. Delete them too (moving those
      tests onto the Improve window)? Recommended: yes, in 9.1's sweep.
      (b) **"Turn main manuscript into a novella…"** still uses the older
      copy, check and delete move. Bring it onto D.10's move with Undo, like
      "Move main chapters into this novella"? Recommended: yes, a small
      piece. (c) **A bug that predates this:** a chapter's saved copies
      (`backup_*.md`) are named to the second, so two saves in the same
      second write the same file (the earlier copy of that second is lost;
      rule 15). Fix it as a small piece (a unique name, nothing else
      changes)? Recommended: yes, next.
      *Answered 27 Nov: (a) delete every old window that can no longer be
      reached (not waiting for 9.1). (b) yes, use the undoable move, and
      warn people plainly about anything that cannot be undone. (c) yes,
      fix the backup bug. Built as one piece, D.12 (round 14).*
- [ ] **D.12: four things.** (a) **The Studio's chapter-deck editor**
      (`ChapterDeckEditorDialog`: reorder a chapter deck, a transition into
      each part, one voice-over over it all) has never had a way in, and
      nothing else does those things; F.10 plans to reuse it. Keep it for
      F.10, or delete it? Recommended: keep for F.10. (b) **Undo after
      "Turn main manuscript into a novella…"** puts the chapters and drafts
      back but leaves the new novella, empty (the question says so). Should
      Undo also remove it when it is still empty? Recommended: yes, a small
      change. (c) **Undo lasts 30 seconds** on the status bar (or until
      another message): long enough for a whole-manuscript move?
      Recommended: keep it until the next move instead, for these two
      moves. (d) **Other actions with no undo and no warning** (D.12's
      Outcome: World's Remove buttons, the Plot timeline's Delete, the
      Companion's Story memory and style-sheet Delete, the Planner's delete
      buttons, Consistency ▸ Change all's wording, two Studio image
      deletes, a failed checkpoint restore's wording): which should ask
      first, or say so? Recommended: one small piece that adds "can't be
      undone" questions to the deletes of whole items and fixes the three
      wrong wordings.
      *Answered 27 Nov: (a) keep the chapter-deck editor (for F.10).
      (b) yes, Undo also removes the novella when it is still empty.
      (c) 30 seconds is fine, but better to keep Undo until the first save
      after the move (read as: the status bar's Undo still goes after 30 s,
      and the move stays undoable from the tree's right-click until the
      project is next saved). (d) fix the bugs (the Studio image deletes,
      the restore message, the wrong wordings) and add a warning to the
      deletes. Brief: [D.14](pieces/48j-D.14-undo-and-warnings.md), queued
      after D.13.*
- [ ] **D.13: one thing.** The Draft tab now holds both "Drafts ▾" (save,
      drop or open a draft of the whole manuscript) and this chapter's
      "📄 Draft ▾" (its saved drafts, Word import / export, clean up
      formatting); a "This chapter:" label sits between them. Rename the
      chapter's button (for example "📄 Chapter ▾"), or keep it as it is?
      Recommended: rename it to "📄 Chapter ▾" (same menu, same entries).
      *Answered 27 Nov: rename both: this chapter's button becomes
      "📄 Chapter ▾" and the manuscript's "Drafts ▾" becomes "Manuscript ▾"
      (same menus, same entries). Also: the ribbon's tab names look
      squashed; make them legible, like Word, with icons and accessible
      hover text. Brief: [D.13b](pieces/48k-D.13b-ribbon-polish.md).*
- [ ] **What the agent represents: a Notes line, or a field of its own?**
      The letter reads it from a line in the agent's Notes starting
      "Represents:" (also "Looking for:", "Wishlist:", "MSWL:"), so the
      project file and the agent's page are unchanged. A "Represents" box
      on the agent's page would be easier to find but adds a field to the
      project file (older versions ignore it). Recommended: keep the Notes
      line (it's said in the Notes placeholder); add a field only if you
      find yourself forgetting it.
      *Answered 27 Nov: keep the Notes line.*
- [ ] **The greeting: full name, or "Dear Ms./Mr. Surname"?** The letter
      says "Dear Ada Voss," because the app doesn't know how an agent
      wishes to be addressed. Recommended: keep the full name (safe and
      common); you can edit any letter, and the app only asks before
      changing a greeting you've written.
      *Answered 27 Nov: the full name.*
- [ ] **D.14: three things.** (a) **A novella you named yourself.** Undo
      after ＋ New novella… ▸ "Move into …" and after Move to ▸ ＋ A new
      novella… also removes the (still empty) novella, as after "Turn main
      manuscript into a novella…". Keep that, or keep the novella in those
      two and remove it only after "Turn main…"? Recommended: keep (Undo
      then puts everything as it was before the click). (b) **One-line
      entries.** Small list entries outside a window with Cancel (an ally's
      name, a moon, a city, a tier of government) now ask too. Keep, or let
      those go without a question? Recommended: keep for now; say if it
      gets in the way. (c) **Dismiss on a Listen mark** in the Companion
      clears the mark with no question. Add one? Recommended: no (it is a
      note about the text, and dismissing is what the button is for).
      *Answered 27 Nov: (a) Undo removes a novella (one you named too) only
      when it has no chapters and no other content of its own: no
      worldbuilding, characters, plot or other metadata. (b) yes, a small
      one-line entry asks before it is deleted (as built). (c) Dismiss on a
      Listen mark doesn't ask (as built). (a) is built in
      [D.14b](pieces/48m-D.14b-novella-undo-and-improve-notes.md).*
- [ ] **D.13b: three messages still say "Drafts ▾".** When you drop a
      draft with none chosen, or open Split View / a pop-out with no
      drafts, the message says "…choose Drafts ▾ ▸ Drop this draft" or
      "Create a draft first (Drafts ▾ ▸ Save the manuscript as a new
      draft)". The words live in `manuscript_editor.py` (over 3,000 lines,
      so a session changes only call lines there). Change the three
      messages to "📚 Manuscript ▾ ▸ …"? Recommended: yes (three string
      changes, nothing else).
      *Answered 27 Nov: yes, the one-off wording fix is fine. Done.*
- [ ] **D.13b: Read Aloud's 🗣 is taller.** The 🗣 emoji draws 5 px taller
      than the other icons, so Read Aloud stands a little taller than
      Checks and Analyze (as it did in D.13). Swap it for 🔊 (same height
      as the rest; also in the right-click's "🔊 Text to Speech")? The
      words are set in `manuscript_editor.py` and the harness groups the
      menu by "🗣 Read Aloud", so it is a small change of its own.
      Recommended: swap to 🔊 when the messages above are changed.
      *Answered 27 Nov: swap. Done (🔊 Read Aloud).*
- [ ] **D.13b: group captions.** Word-style captions under the controls
      ("Font", "Checks", "Notes", "Drafts") were optional and not added:
      they would cost about 14 px of text at 1024 × 600. Want them anyway?
      Recommended: no; the hover text names every control.
      *Answered 27 Nov: no captions.*
- [ ] **D.13c: was this "only opens for its own row"?** The side panel
      already ran the full height beside the ribbon and the text; what
      Details did not do was open "Where you left off": if you had closed
      that section once, Details showed only its header row (and if the
      Companion was scrolled, somewhere further down). Details now opens
      the section and scrolls to it, for now only (your closed choice is
      kept for next time). Is that what you saw? If it was something else
      (for example the panel shorter than the window), say where.
      *Answered 27 Nov: we wanted the Companion folded into the Write
      ribbon as a button; the current version (Details after Draft) works
      well.*
- [ ] **D.13c: Improve's words after this session.** The Improve window
      keeps nothing of its own: its critique and versions vanish when it
      closes, and only rated versions are saved (with data collection on).
      The Feedback tab keeps them in memory for this session. Keep them
      across sessions (a small per-project file beside the project)?
      Recommended: no for now; try it first.
      *Answered 27 Nov: the Improve critiques should remain (kept across
      sessions). Built in [D.14b](pieces/48m-D.14b-novella-undo-and-improve-notes.md).*
- [ ] **D.13c: the Feedback tab's counts.** The three headings add three
      sections and three buttons (they fold); the baseline was raised
      because you asked for this content. Fine, or fold them into one
      "From elsewhere" heading (one section, one button)? Recommended:
      keep three; each names its source.
      *Answered 27 Nov: keep the three headings.*
- [ ] **D.14b: a novella's description.** The description you type when
      naming a novella (＋ A new novella…, ＋ New novella… ▸ Move into …)
      came with the move, so Undo takes it back with the novella; only one
      written or changed afterwards keeps the novella. Keep, or keep any
      novella that has a description? Recommended: keep as built.
      *Answered 27 Nov: keep the current behaviour.*
- [ ] **D.14b: a renamed novella.** Renaming the novella after the move
      keeps it at Undo ("it has a new name"). Keep, or let Undo remove a
      renamed but otherwise empty novella? Recommended: keep (nothing you
      did is undone silently).
      *Answered 27 Nov: keep it: a renamed novella is kept under its new name.*
- [ ] **D.14b: results the app saved.** Anything saved for the novella as
      a whole keeps it, including what the app makes when you ask it (a
      voice reading, book-level readiness checks, an editorial letter).
      Fine, or count only what you wrote (drafts, submission documents,
      description, files)? Recommended: fine (they cost model time).
      *Answered 27 Nov: the recommendation given in chat: count only what
      you made (chapters, drafts, a changed name or description, files in
      its folder, a publishing route, scene markers, submission drafts).
      The app's own results (readiness checks, book checks, digests,
      tension, the editorial letter, the voice reading, Improve notes,
      Critique reports) no longer keep a novella; they can be made again
      and stay in their files, unread. Done (round 18b).*
- [ ] **D.14b: the Improve notes cap.** The newest 200 Improve windows per
      chapter are kept; the oldest goes after that. Enough?
      *Answered 27 Nov: 200 is enough.*
- [ ] **U.3b: three things.** (a) **The short words.** ⭐ Excellent →
      ⭐ Best, Save for training → Save, and in the Studio 🎤 Slides,
      📑 Export, ✨ Refine (the full words return when there is room and
      always head the tooltip). Right, or name others? (b) **"➕ Add
      Hierarchy" always reads "➕ Add"**, because World's hierarchy column is
      capped at 250 px on every screen. Keep, or widen the cap to about
      290 px so the full words show on larger screens? Recommended: widen
      (one number; nothing else moves). (c) **The Studio toolbar at
      420 px** takes five lines, about half the height. Folding Save,
      Load, Arrange, Clear and Fit into one "Board ▾" menu would make it
      three, but that is a declutter piece (it changes what is on
      screen), not a sweep. Do it as a small piece, or leave it?
      Recommended: a small piece, with the next D.8 session.
      *Answered 26 Nov: (a) the short words are fine. (b) widen: the cap is
      290 px, so "➕ Add Hierarchy" reads whole. (c) show Save and Load and
      fold the rest into a "+" menu: done (Arrange, Clear, Fit behind "+";
      `video_studio` in `screens_baseline.json` is now 10 buttons and 1
      grouped menu entry, was 12 and 0).*
- [ ] **U.3b's second session (round 19): four things.** (a) **The short
      words**, shown only when a row lacks room (full words return with
      room and always head the tooltip): the slide editor's ↑ Up, ↓ Down,
      🗑 Remove; a group's 🗑 All images, 🗑 All audio, ⤴ All to tray; a
      scene's 🎬 Video clip, 🖼 Image still, 📤 Upload, 📋 Copy prompt,
      ✨ Refined prompt, 📑 Stitch deck, 📁 Folder; an action's
      🖼 Generate; Edit audio's 🎧 Preview trim; the corpus library's
      ⬇ Download, 🎯 Use for training, ➕ Add URL…, 📁 Add folder…,
      🗑 Remove. Right, or name others? (b) **The corpus library on a
      small screen** shows about two rows of its list, because the
      download log under it keeps 110 px. Fold the log behind a
      "Log ▸" heading that opens while a download runs? Recommended: yes,
      in the next D.8 session (it changes what shows, so not a sweep).
      (c) **The corpus library has two 🎯 Smart Pick buttons** (one in
      each row) doing the same thing. Keep both, or keep the one beside
      the Check buttons? Recommended: keep one (a button fewer). (d) **The
      Drafts window's Close button** is styled grey with white words and
      looks disabled (it works). Restyle it as the app's other Close
      buttons? Recommended: yes, one line.
- [ ] **D.8's third session (round 20): three things.** (a) **Enter's
      button in dialogs with no main action** still shows coloured, from
      the app-wide `:default` look: the slide editor's ↑, a group's
      🎤 Record, the slide preview's ⏮ Prev, the group preview's ⏸ Pause,
      Voiceover's 📥 Import…, the hop list's + Add, Add data's Cancel.
      Where a screen has its own main button this session kept the other
      plain (`stay_plain`, Enter unchanged). For these, keep the colour
      (it shows what Enter presses), or draw them plain too (Enter still
      presses them)? Recommended: plain, one line each. (b) **The
      download log** stays folded during a download if you folded it (the
      progress bars still show). Should it open by itself while a
      download runs? Recommended: no, the bars say enough. (c) **The
      scene editor's chat Send** is plain now, because the editor's Save
      is its coloured button; session 2 had kept Send coloured. Right?
- [ ] **P.5 (round 22): a model rerun, and four questions.** (a) **Confirm
      with the model**, the app closed:
      `venv/bin/python scripts/measure_misses.py --model --editor --limit 3 --cases 4`
      (with LanguageTool now, as the app; add `--no-languagetool` to
      compare like for like with 27 Nov). Expected: about 3 flags per 1,000
      words on clean passages with the model instead of 11.9, and catches
      not lower. (b) **British spelling in your two projects:** they keep
      American-only spelling, and the Critique offers the switch once if a
      book spells the British way. Right, or should new projects too start
      American-only? Recommended: as built. (c) **LanguageTool's comma
      suggestions** ("At last, he said", "suggested, hopefully") are 3 of
      its 7 flags on clean prose. Treat them like the model's commas (the
      writer's choice, not flagged)? Recommended: yes, in the next P.5
      round (the grammar check meets the target either way). (d) **The
      model's "tense slip"** on present-tense speech ("she doesn't drink")
      and colon-to-full-stop changes: keep asking the model for tense
      slips? Recommended: keep, and look again after (a). (e) **Spelling
      is still below 4 in 5** (68%): what is left is a French phrase, a
      dialect word, three rare words and a name used once. It stays on
      (decision 3). Try treating three unknown words in a row as a foreign
      phrase next? Recommended: yes, small.
- [ ] **9.1: three things.** (a) **"Fix all N like this…" on the card**
      is offered for spelling and grammar findings only (the kinds the
      editor itself flags); consistency and style-sheet findings are fixed
      one at a time. Enough? Recommended: yes. (b) **While a sweep runs,
      every chapter of that manuscript opens with its card at Copyedit**,
      also when you open one by hand from the tree (so the sweep carries
      on wherever you go), until it ends or you click End the sweep. Keep,
      or only for chapters the walk opens? Recommended: keep. (c) **The
      record keeps the newest 20 sweeps per manuscript** (the Critique
      shows the last one). Enough? Recommended: yes.
- [ ] **F.1: five things.** (a) **Two words F.0 did not name**, set as
      follows: "manuscript" on its own (the main one or a novella, as in
      "Move to another manuscript") reads as the kind's novella word
      (Series, Season, Series, Series), and "book" (the whole work: "🧹
      Final sweep of the book…", "31 left in the book") reads Series,
      Show, Series, Collection. Right? Recommended: as built (each can be
      renamed per project under Change…). (b) **Long texts keep the novel
      words for now:** the Critique's report bodies and finding lists, the
      Companion's notes, Feedback's items and help paragraphs mix the
      app's words with quotations of your text, so they are not swapped
      blindly; menus, tooltips, boxes, buttons, short labels and the named
      screens follow now. Leave those to F.15's sweep? Recommended: yes.
      (c) **Undo for a kind change** is a link under the Kind row, where
      the change was made, instead of on the status bar (F.0 §5). Keep?
      Recommended: yes. (d) **A Novel can rename its words too** (Change…
      shows for every kind, for example "Part" for "Chapter"). Keep?
      Recommended: yes; nothing changes unless you type a word. (e)
      **Counts stay in words** ("1,840 words") for every kind until F.3
      adds minutes beside them. Right? Recommended: yes.
- [ ] **F.14: four things.** (a) **The box opens only in a project with
      novellas**; a project with one manuscript exports as before and sets
      its title-page word in the Publishing tab, beside the route. Keep,
      or always ask before Publisher Ready? Recommended: keep (no extra
      step where there is nothing to choose). (b) **The word shows only
      where a title page already says one** (Publisher Ready) **and on a
      compilation's pages**; one manuscript's Word, RTF, text and ODT
      exports keep "by Ann Writer", and the EPUB has no title page.
      Recommended: keep (adding it would change those files). (c) **Other
      kinds' title page** still says "A Novel by …" until you pick a word
      (the kind's words are offered: Season, Show, Series, Collection);
      their own exports (F.11, F.12) take Publisher Ready's place later.
      Default to the kind's word instead? Recommended: leave it to F.11
      and F.12. (d) **Print** (File ▸ Print Entire Manuscript…) still prints the open
      manuscript only, and a compilation's byline is the main
      manuscript's author. Enough? Recommended: yes, until asked.
- [ ] **F.2: five things.** (a) **The Checks row shows for every kind,**
      a Novel too ("32 of 32 on, as a Novel starts"), so any readiness
      check can be switched off per project as the brief asks; it is a
      second line beside the Kind row (F.0 §9 q4 accepted only the Kind
      row). Keep, or show it only for the other kinds? Recommended: keep
      (nothing changes unless you untick a box). (b) **House style (none,
      AP, Chicago)** is not offered: no check depends on one yet, so the
      choice would do nothing. Add it with the first check or export that
      uses it (a serial-comma or numbers rule, F.8, F.12)? Recommended:
      yes, wait. (c) **Pacing for the genre starts off for Video series
      and Podcast** until F.6 measures pacing in minutes (F.0's "→"); the
      Critique's Pacing report stays ticked for them. Right? Recommended:
      yes. (d) **"Switch it off" on the next-fix card** (4.3) is still
      offered only for checks with a ✓ Checks ▾ switch; the other checks
      are switched in the Checks row. Offer it on the card for every check
      now that each has a switch? Recommended: yes, as a small follow-up
      (it adds a link to a Novel's card when a check is toned down). (e)
      **No check is measured on scripts or articles**: every check that
      stays on for a new kind is unmeasured against four in five (F.2's
      Outcome lists them), and the Prose Profile's "This chapter" still
      shows fiction rows (dialogue share) for nonfiction, against the
      fixed guide. Leave both to F.15? Recommended: yes.
- [ ] **F.3: five things.** (a) **One target for each episode and one
      for each season, per project** (from … to …, either end optional);
      a season or an episode cannot have a target of its own yet. Enough?
      Recommended: yes, until a season really needs its own
      (`kind.json` has room for it). (b) **Reading time for Editorial
      series and Journalism** (the brief's "may"): shown beside the
      words at 230 words a minute, and their targets are in words. Keep?
      Recommended: yes. (c) **What the minutes leave out before F.4
      draws them:** headings, scene breaks, cues (`[B-ROLL: …]`,
      `[MUSIC: …]`, `[AD BREAK]`, …) and speaker labels for known names
      only (a character's name or first name, Host, Co-host, Guest,
      Narrator); the word count beside the minutes stays the ordinary
      count. Right? Recommended: yes. (d) **The bottom bar's Total**
      shows the minutes but not the season's target (the bar is narrow;
      the target is in the Critique, the Publishing tab and the Prose
      Profile), and at 1024 × 600 the episode's line is cut first, its
      full text on hover. Keep? Recommended: yes. (e) **The pace is set
      by hand** (150 to start); measuring it from Read Aloud or a
      recording is a later step. Right? Recommended: yes.
- [ ] **F.4: four things.** (a) **The word count shown for a Video
      series or Podcast now counts spoken words only** (the bar's Words
      and Total, the tree's hovers, the Prose Profile's Length, the
      Critique's length notes), as the F.4 brief says ("not counted in
      words or minutes"); this replaces F.3 (c)'s "the word count stays
      the ordinary count". The stored count and the **writing habit** still
      count every word typed, cues included. Keep both? Recommended: yes
      (the screens agree with the minutes; the habit measures your typing).
      (b) **Right-click ▸ More ▸ 🎬 Cue or speaker ▸** is counted item by
      item for a script (right-click 20 / 24 instead of a Novel's 7 / 11;
      a Novel is unchanged). Count it as one group under decision 11
      (one subject's handful: the cues, the speaker, the cue list; it
      would be 8 / 12)? Recommended: yes. (c) **The key is Ctrl+Shift+K**
      (unused elsewhere) and opens the same menu at the cursor; the menu
      writes cues in capitals and a character's first name in capitals
      (`WALT:`). Keep? Recommended: yes. (d) **Headings in a script are
      not spell-checked** (F.0 §2 says the checks skip them, so a typo in
      `## Cold opne` is not underlined), and book-wide scans across
      chapters still read cue words. Leave both to F.15? Recommended: yes.
- [ ] **F.10: four things.** (a) **"Add a video…" on a manuscript's row**
      (the brief: "on the project or a manuscript") is not built: D.10's
      test pins a manuscript row's menu to its old entries exactly, and
      today's tests must pass unchanged. The project's own video is on the
      Studio's empty canvas instead (right-click ▸ ▶ Add a video… on "All
      chapters"). Add it to the manuscript rows too (a series' or
      season's trailer), changing that one test from "exactly the old
      entries" to "every old entry is there"? Recommended: yes, as a
      small follow-up. (b) **The deck editor's MP4 leaves out each
      video's own sound**: the Studio's stitcher has always kept only the
      pictures, and the voice-over is mixed over them (the box says so
      after an export). Keep each video's own sound under the voice-over
      (a small piece in `stitcher.py`)? Recommended: yes. (c) **The copy
      runs in the foreground** with a busy cursor (a 1 GB file holds the
      window for a few seconds; over 1 GB it asks first). Move it to the
      background with progress? Recommended: no, unless your videos are
      often that large. (d) **Three new right-click entries, none
      counted:** the chapter's ▶ Add a video… / ▶ Video ▸ (one entry), a
      Studio card's 🎞 Arrange, transitions and voice-over… (cards with a
      chapter) and the empty canvas's ▶ Add a video… (a saved project). No
      button was added (the Studio's toolbar is still Save, Load and +).
      Accept? Recommended: yes.
- [ ] **F.5: five things.** (a) **Style highlighting still starts off**
      for a Video series or Podcast, as for every project: the ear
      checks' findings are on the Next fixes card and counted in the
      Style checks menu, and are underlined (with the hover card, Fix all
      and "Not a problem") once ✓ Checks ▾ ▸ Style is on. Start scripts
      with Style on? That would also underline every other style check
      ticked (passive, wordy …). Recommended: no; keep the card as the
      way in. (b) **A Novel's, an Editorial series' and Journalism's Style
      checks list the five, unticked** (F.0 §3: "off (offered)"); five
      more lines in that submenu, which still counts as one entry. Keep
      them listed, or hide them outside the spoken kinds? Recommended:
      keep (a novelist writing a reading for an audiobook can use them).
      (c) **Hard to say (3 of 5) and Could be misheard (7 of 11) start
      off everywhere.** Their wrong flags were deliberate choices: a
      tongue-twister on purpose, a character's "can't", "next street", a
      child's "fourteen years old", "thirty years". Do you agree with those
      marks (`benchmark/spoken/marked.json`)? A changed mark can move a
      check over the line; rerun `scripts/score_ear_checks.py` and the
      table follows. Recommended: keep the marks; keep both off. (d)
      **"Say it this way" is rule-based** (figures, symbols,
      abbreviations); the audio export's model step ("format text for
      speech") is not wired to the card, and the Improve window already
      rewrites a highlighted line with a model. Add a model "say it this
      way" for scripts? Recommended: not now; with F.11's packages if
      wanted. (e) **Names that read badly aloud** (how to say "Siobhan")
      are not flagged: the app cannot know. Add a "say it as" note per
      character or person later (F.9 or F.11)? Recommended: yes, later.
- [ ] **F.6: five things.** (a) **Pacing in minutes is a part of the
      report, not a scorecard column.** Pacing for the genre stays off for
      Video series and Podcast (F.2), and no new readiness check was made:
      a new column would change the Checks list ("32 of 32") for a Novel
      too. Make flat stretches a scorecard column (counted in the readiness
      figure) for these kinds? Recommended: no; the report is enough, and a
      stretch is a judgment, not a fix. (b) **Editorial series and
      Journalism are not offered the opening and ending parts** (the lede
      and the kicker; F.0: "if F.6 offers them"). They are measured on
      scripts only, so the four-in-five target is unknown for articles.
      Offer them (with a marked set of articles, in F.12 or F.15)?
      Recommended: yes, later, with F.12. (c) **The three measures below
      four in five** (the promise kept 1 of 6: a scan of the opening's
      words cannot tell a kept promise in other words; nothing pointing on
      2 of 3: "And the lamp room door was open." points on without a word
      for it; no close 2 of 4) are shown as measures, not issues. Keep them
      shown, or hide them until a model judges them? Recommended: keep;
      the model judges the promise. (d) **A call to action is information
      only**: no setting asks for one. Add "I want a call to action" to
      the Length row, so a missing one becomes an issue? Recommended: not
      now. (e) **The marked scripts** (`benchmark/spoken/hooks.json`, 15
      scripts) were written and marked by the session that wrote the scan,
      and three rules changed after the first run (see the brief's
      Outcome). Do you agree with the marks (above all harbour-walk's hook
      and grandmas-letters' close)? And run the model's judgement on them
      with the app closed (`venv/bin/python scripts/score_hook_checks.py
      --model`)? Recommended: yes to both.
- [ ] **F.11: five things.** (a) **Editorial series and Journalism still
      show the Novel's submission package** (synopsis, query, blurb) and
      Publisher Ready; F.0 §3 has the package off for them. Leave them
      until F.12, whose article (headline, standfirst, byline) takes that
      place? Recommended: yes, leave them to F.12. (b) **The Publishing
      tab's route (agent / self) still shows** for a Video series or
      Podcast (F.0 §3: off); its length line under it is useful. Hide the
      route for those kinds and keep the length line, in F.15's sweep?
      Recommended: yes, in F.15. (c) **The timestamps are worked out from
      the script** and corrected by hand; when a chapter's video is in the
      Studio the status shows its real length beside the estimate. Add a
      one-click "fit the times to the video's length" (scaling every time)?
      Recommended: not now; with reading the times from the video, later.
      (d) **One export per kind** (F.0): Script for a video, Transcript for
      a podcast. A video's transcript (for captions) and a podcast's script
      (cues kept, for the recording) are not offered. Add the other one as
      a document in the package (no new menu entry)? Recommended: not now;
      say if you need captions. (e) **The voice sent with model prompts**
      is measured on the chapters as stored, cues and speaker labels
      included (`writer_voice`; the same for every model feature in a
      script). Measure it on the spoken text for these kinds, in F.15?
      Recommended: yes.
- [ ] **F.7: four things.** (a) **Where 🔗 Source ▸ sits on the
      right-click.** It is at the top level (with a highlight, or on linked
      words), as the brief asks ("select, right-click, choose"), so a true
      story's right-click with a highlight is 13 items counted one by one
      (16 {32} with three sources) against a Novel's 11; grouped as one
      menu, as decision 11 groups Synonyms, it is 12. Keep it at the top
      and count it as one group? Recommended: yes (it is the main action
      for a journalist; a Novel never sees it). Or move it under More ▸
      like F.4's 🎬 Cue or speaker. (b) **What is private.** How to reach
      a source and the notes are never exported or sent to a model; an
      off-the-record source's name is withheld ("Unnamed source") in
      exports and in the project file; a web link's address is exported
      (it is the citation). Recommended: as built. Say if "who or what" or
      the date should be private too. (c) **No hover card on linked
      words**: they open from the right-click or the margin mark. Show the
      source's name on hover in F.8's hover card (the one for unsourced
      claims)? Recommended: yes, in F.8. (d) **A Novel ticked "A true
      story"** (a memoir) gets the sources list too, as F.0's answer to
      question 2 has the tick switch it on. Recommended: as built.
- [ ] **F.8: five things.** (a) **Drawn with Style off.** Unsourced claims
      show whenever the switch is ticked, even with ✓ Checks ▾ ▸ Style off
      (F.0's sketch shows them on a journalist's page; it is about sources,
      not style), while the other style checks still need Style on; they
      hide while drafting, as every style check does. Recommended: as built.
      (b) **A link anywhere in a sentence covers its claims** (linking "said
      Mayor Ruiz" covers the quote; in "Organisers put the crowd at 2,000;
      police said about 800" linking the police figure covers the
      organisers' too). Recommended: as built; finer only if it misleads
      you. (c) **The model's claims are in the Claims report only**, not
      drawn on Write. Draw them too, with a lighter line marked as the
      model's? Recommended: not now; after `score_claims.py --model` shows
      how often it is right. (d) **The marked passages**
      (`benchmark/nonfiction/claims.json`, 28) were written and marked by
      the session that wrote the check, and four rules changed after the
      first run (75% then, 91% now; see the brief's Outcome). Do you agree
      with the marks (above all: is a quoted sign first-hand, and is "in
      1945" common knowledge)? Give a few real articles of yours, linked and
      marked, to score it on (F.15), and run the model's part with the app
      closed (`venv/bin/python scripts/score_claims.py --model`)?
      Recommended: yes to all three. (e) **The next-fix card** lists claims
      with its usual buttons; F.0's sketch had **Link a source…** on it too.
      Add it there (in F.15's sweep)? Recommended: yes. (A true-story
      Video series, Podcast or Novel is offered the check and the report
      unticked, as F.0 §3 says; no house style is needed by it.)
- [ ] **F.9: five things.** (a) **The Timeline is the plot's events with
      a date**, not World ▸ History & Timeline (that is an invented world's
      history), as the brief says. Recommended: as built. (b) **Which parts
      hide for a real person:** only the Story Arc Engine and Backstory
      (the brief's "arc type, invented backstory"). Hide Character Depth
      and Love Interests too, and the AI **Generate** picture (a made-up
      picture of a real person)? Recommended: hide Generate for a real
      person; keep the rest. (c) **The Timeline starts By date**, with By
      act a link away (remembered on this computer). Recommended: as built.
      (d) **The marked passages** (`benchmark/nonfiction/timeline.json`,
      36) were written and marked by the session that wrote the check; two
      rules came after the first run (9 of 12 then), and eight passages were
      written after them (3 of 3). Agree with the marks, and give a few
      real passages of yours with their dates to score it on (F.15)?
      Recommended: yes. (e) **Say it as** shows for a true-story video or
      podcast only and is not yet used: should Read Aloud say the name that
      way, and F.11's package list it for a host? And should the model's
      continuity read be given the timeline's dates? Recommended: Read
      Aloud and the package in F.15; the dates to the model only after
      measuring it.
- [ ] **F.12: five things.** (a) **Pull quotes are typed in the Article
      package** (one per line, copied from the text), not marked in the
      text itself; a right-click "Pull quote" on selected words would add
      a counted right-click entry. Recommended: as built. (b) **Sources go
      both ways at once:** a link on the words (web sources) and a list at
      the end, with no choice in the box. Offer "links only / list only"?
      Recommended: as built until a site needs otherwise. (c) **The date**
      is the day of the export until you type one, per part (and per
      series). Recommended: as built. (d) **No reading time** ("4 min
      read", F.3's figure) in the export. Add it under the byline?
      Recommended: not now; most newsletter tools add their own. (e)
      **Editorial series and Journalism now see the Article package** in
      place of the Novel's submission package (F.0 §3 had it off for them;
      F.11 left it on "for now"). Their synopsis and query drafts are kept
      in the drafts file and come back if the kind is set to Novel.
      Recommended: as built. (F.6's question (b), the lede and kicker, is
      still open: this brief did not include them.)
- [ ] **F.13: four things.** (a) **Revised means Copyedit or Proof.**
      Drafted and revised come from the chapter's stage (F.0 §9 q7): a part
      at Copyedit or Proof reads Revised, any other part with text
      Drafted, one with no text Planned. Should **Line** count as revised
      too? Recommended: as built (line editing is still revising). (b)
      **A Novel's offer is a link** at the end of the legend's row under
      the table ("Show status, length, video and date"): the one visible
      change for a Novel, and turning it on is kept for that project only.
      Recommended: as built. (c) **No package column:** which parts have
      their title and description (F.11) or standfirst (F.12) ready, and
      F.6's hook note, are not shown; a fifth column would crowd 1024 ×
      600. Add it to the Status hover instead? Recommended: in the hover,
      in F.15's sweep. (d) **Dates are per part:** a season's or series'
      own date (a premiere) is not stored; the Whole season row counts the
      dated parts. Recommended: as built.
- [ ] **V.6: four things.** (a) **The key is kept like the cloud keys**,
      in plain text in `~/.creativeos/config.json` (`task_server_keys`, by
      the server's address), because that is where Claude's, OpenAI's,
      Gemini's and the app-wide server's keys already are; only the Hugging
      Face token uses the Mac's keychain. Move all keys (and this one) to
      the keychain as a piece of its own? Recommended: yes, later, all
      together. (b) **Which readiness checks count as voice checks?** Built:
      only "Dialogue fits the speaker" goes to the Voice profiling model
      (with the rest of its stage to the Critique's model, as before);
      "Point-of-view slips" and the passive-voice check stay with the
      Critique. Add point of view? Recommended: as built (point of view is
      read with the story). (c) **With Voice profiling on (default),
      profiles are written only when you ask** (with the Rephrase model);
      only a Voice profiling model writes them in the background, so empty
      settings change nothing. Should the Rephrase model also write them in
      the background? Recommended: as built. (d) **The General model does
      not take over the voice jobs** when Voice profiling is (default)
      (names stay with the Rephrase model, the voice reading with the
      Critique's), because that would change today's behaviour for anyone
      with a General model set. Recommended: as built.
- [ ] **F.15: four things.** (a) **Three counts above a Novel's,
      recorded as found** (each kind's counts are now in
      `screens_baseline.json` under `"kinds"` and checked from now on):
      Attributions for Journalism and Editorial series, 3 buttons and 3
      menu items (a Novel's 1 and 0: F.7's ＋ New source and More ▾ for the
      sources list); the chapter text's right-click 20 / 24 for Video
      series and Podcast (F.4's 🎬 Cue or speaker ▸, item by item) and 7 /
      13 for Journalism and Editorial series (F.7's 🔗 Source ▸). Agree
      them as the kinds' figures? Recommended: yes, and group the two
      right-click menus as F.4 (b) and F.7 (a) ask (8 / 12 and 7 / 12),
      which would bring them under a Novel's but one. (b) **A model's "no
      hook" is a note now, its "promise not kept" still an issue**: the
      model's hook answer was right 11 times in 15 (73%, round 38b), below
      four in five; the kept-promise answer 9 in 11 (82%). The F.6 addendum
      left this to F.15, which applied decision 3. Right? Recommended: yes.
      (c) **The route (agent / self) is hidden for every kind but a
      Novel**, as F.0 §3 says and F.11 (b) recommended for the spoken kinds
      (F.12 asked the same for its kinds); the length line and the
      title-page word stay, and the stored route comes back with Novel.
      Right? Recommended: yes. (d) **An article's Prose Profile** (Editorial
      series, Journalism) shows sentence length, sentence variety and the
      share in quotation marks as information, with no target (F.2 (e):
      they were measured against a novel's guide); scripts keep the rows.
      Right, or give articles targets of their own (a house style, F.2
      (b))? Recommended: as built until a house style is added.
- [ ] **Phase G: the plan itself (28 Nov).** You asked for the features for
      each kind and for hybrid projects to be worked in, backwards
      compatible. It was written as 19 pieces (G.1 to G.19, README
      decision 19) and started without a design review, on these choices:
      (a) **a kind for each manuscript**, the project's kind the default,
      set from the tree's manuscript right-click and Prose Profile's Kind
      row; (b) **no new screens**: each feature goes where its kind
      already has a place; (c) **model judgements** (cross-format
      contradictions, spoilers, callbacks, "does the piece deliver the
      title") are notes, not flags, until scored; (d) **speech to text is
      left out**: a transcript is brought in as a file. Right?
      Recommended: yes to all four. Any piece can be cut or reordered in
      its brief before it is built.

## 4. For every piece from here on

The routine from the README, as a checklist:

- [ ] Read the brief, including *What has changed since this brief was
      written* and *Build notes*. Write any changes under *Review notes*.
- [ ] Start a fresh session: "Do the piece in docs/publishing/pieces/NN-….md.
      Read docs/publishing/README.md first."
- [ ] The session ends with: its tests passing, the full suite run once,
      screenshots for a piece with a screen, the *Outcome* filled in, the
      tracker ticked, **this checklist updated**, nothing committed.
- [ ] For a piece that changes a screen: the capability checklist is ticked,
      and the before-and-after test shows chapter text unchanged (rule 11,
      *Updating the app*).
- [ ] Try it on a real project. Commit if you are happy.
- [ ] If the piece changed something a later brief assumes, check that
      brief's *What has changed* section was updated.

## 5. The remaining pieces, in order

**A. Simplify the interface** (no model needed; display only unless noted)
- [x] [R.7](pieces/22b-R.7-one-state-file-per-project.md) One state file per project — built, for review
- [x] [D.6](pieces/48b-D.6-retire-the-trial-screens.md) Retire the trial screens — built, for review
- [x] [D.1](pieces/44-D.1-tidy-the-right-click-menu.md) Tidy the right-click menu — built, for review
- [x] [D.7](pieces/48c-D.7-show-less-at-once.md) Show less at once — built, for review
- [x] [D.9](pieces/48e-D.9-fewer-interruptions.md) Fewer interruptions — both sessions built, for review (116 boxes quiet across every screen in the main window; boxes in separate windows stay, see section 3)
- [x] [D.8](pieces/48d-D.8-one-look.md) One look — two sessions built, for review (Write, Companion, Critique, Settings; then Plot, Characters, World, Visuals, Video Studio, Publishing, Drafts, Print). Left for a later session if wanted: Training Studio, the assistant, Video Studio's editors; third session 27 Nov, round 20, for review
- [x] [D.4](pieces/49-D.4-fewer-top-level-tabs.md) Fewer top-level tabs (reads saved window layouts) — built, for review
- [x] [D.2a](pieces/45-D.2a-one-improve-window-design.md) One Improve window: design — written and reviewed 25 Nov; the seven questions are answered (README open decision 16). D.2b can start.
- [x] [D.2b](pieces/46-D.2b-one-improve-window-build-with-suggestions-and-ex.md) — built 25 Nov, for review (section 1, "The One Improve window (D.2b)")
- [x] then [D.2c](pieces/47-D.2c-one-improve-window-rephrase-joins.md) — built 26 Nov, for review (section 1, "The One Improve window: Rephrase joins (D.2c)"). Every D.2 piece is done.
- [x] [D.5](pieces/49b-D.5-analyses-run-as-critique-reports.md) Analyses run as Critique reports (adds kinds to critique history) — built, for review
- [x] Two small fixes before the sweep (answered 26 Nov, section 3) — built 26 Nov, round 6: the grammar check's results handler that aborts in tests (a new module, call lines only in `enhanced_text_editor.py`); and the two old Rephrase slips (each rating stamped with the option you rated; "Auto-detect from text" back in the character-voice list; new rows only)
- [x] Shared-folder warning (answered 26 Nov, section 3) — built 26 Nov, round 6 (Save As and a new project's first save; ordinary saves never ask): warn when a project is saved into a folder that already holds another project file, since the two could collide over chapter folders. Touches saving, so a small piece of its own (rule 15: nothing overwritten)
- [x] [D.10](pieces/48f-D.10-manuscript-tree.md) — built 26 Nov, for review (section 1, "The manuscript tree (D.10)"). One manuscript tree on the left (your request, 26 Nov): manuscripts and novellas with their chapters in the left panel; chapters moved by drag-and-drop or right-click; the top row of manuscript tabs and Novellas ▾ go (behind a switch until retired). Before U.3, so the sweep sees the final Write screen
- [x] [U.3a](pieces/50-U.3a-fit-and-scroll-sweep-the-screens-used-most.md) — built 26 Nov, for review (section 1, "Fit and scroll on the screens used most (U.3a)"); ("➕ Add Hierarchy" fixed there, section 3 D.8 (c)); then [U.3b](pieces/51-U.3b-fit-and-scroll-sweep-the-remaining-screens.md) — built 26 Nov, round 9, reviewed 27 Nov (section 1, "Fit and scroll on the remaining screens (U.3b)"): the main window fits 1024 × 600 again; 58 screens pass at all sizes; narrow rows shorten, then wrap. Left for an optional second session: about 80 windows the harness cannot open yet (its Outcome); second session 27 Nov, round 19, for review: the harness opens 112 more windows on samples (the Studio's editors, the Training Studio's dialogs, Write's, Plot's and World's editors); every one opens within 1024 × 600 and 150 % with its buttons visible, rows wrapping and hints wrapping; counts unchanged, 112 baseline entries added as found
- [x] Studio cards follow a moved chapter (answered 26 Nov, section 3) — built 26 Nov, round 9, for review (section 1, "Studio cards follow a moved chapter"; `chapter_move._retarget_studio`, `tests/test_chapter_move_studio.py`): when D.10's move gives a chapter a new id, the Studio's cards and decks for it take the new id too, and Undo puts them back. Small; touches the Studio's saved data, so rule 15 (nothing lost)
- [x] [D.11](pieces/48g-D.11-retire-the-old-screens.md) Retire the old screens — built 26 Nov, round 10, reviewed 27 Nov (you tried it: it passes) (section 1, "The old screens retired (D.11)"). once the four groups for them in section 1 are checked (D.4, D.5, D.2b and D.2c, D.10) and the 0.3 safety check has run on both projects (answered 26 Nov: avoid redundancy; the gate narrowed to those groups the same day): the old manuscript tab row (D.10); the old ten tabs and Settings ▸ Main tabs (D.4); the older whole-manuscript move brought onto D.10's undoable chapter move (answered 26 Nov); the old analysis windows and "Show in a window (old)" (D.5); the old Rephrase, Suggestions and Overly descriptive? windows and Settings ▸ Features ▸ Improve window (D.2c). One piece; stored settings left in place, unread (rule 11); counts go down, never up
- [x] [D.12](pieces/48h-D.12-unreachable-windows-the-novella-move-and-backups.md) Unreachable windows, the novella move and backups — built 27 Nov, round 14, for review (section 1, "Unreachable windows, the novella move and backups (D.12)"): the old Suggestions and Overly descriptive? windows deleted (tests moved onto the Improve window); "Turn main manuscript into a novella…" through D.10's undoable move, both whole-manuscript questions saying what Undo covers; same-second saved copies no longer overwrite each other; a list of other unwarned irreversible actions
- [x] [D.13](pieces/48i-D.13-write-ribbon.md) Write's ribbon (the writer's idea, 27 Nov): Home · Review · Insert · Draft over one compact row; the top row goes (Total words to the bottom row); Analyze ▾ and Draft ▾ into the ribbon; the Chapter Title row goes, chapters rename in the tree — built 27 Nov, round 15, for review (section 1, "Write's ribbon (D.13)")
- [x] [9.3 addendum](pieces/62-9.3-submission-package-and-marketability.md) The query addressed to your agent (answered 26 Nov) — built 27 Nov, round 15b, for review (section 1, "The query letter addressed to your agent (9.3 addendum)")
- [x] [D.14](pieces/48j-D.14-undo-and-warnings.md) Undo and warnings (the writer's answers to D.12, 27 Nov): Undo removes the empty novella and lasts until the next save; the two Studio image deletes and the restore message fixed; a "can't be undone" question before every unwarned delete — built 27 Nov, round 16, for review (section 1, "Undo and warnings (D.14)")
- [x] [D.13b](pieces/48k-D.13b-ribbon-polish.md) The ribbon, polished, and 7.4's two export answers: legible tab names (wrap when narrow), an icon and words and name-first hover text and screen-reader names on every control, 📄 Chapter ▾ and 📚 Manuscript ▾; Publisher Ready marks scene breaks; the export tick remembered per project; text −5 px (still +90 px since D.13 at 1024 × 600); no count rose — built 27 Nov, round 16b, for review
- [x] [D.13c](pieces/48l-D.13c-left-off-feedback-and-panel-tabs.md) "Where you left off" on the ribbon, one Feedback tab, whole tab names: the line at the right of the ribbon's tab-names row on every tab (+36 px of text); Details opens the whole panel on "Where you left off", open and at the top; the Feedback tab lists the Companion's, the Critique's and the Improve window's feedback for the chapter (read-only, Go to and Open in …); tab names measured as drawn, whole unless too narrow; Feedback sections 0 → 3, buttons 3 → 6, as asked — built 27 Nov, round 17, for review (section 1, "Where you left off, Feedback and whole tab names (D.13c)")
- [x] [D.14b](pieces/48m-D.14b-novella-undo-and-improve-notes.md) Novella Undo and Improve notes kept (the writer's answers, 27 Nov): Undo removes a novella only when it has no chapters and no content of its own; the Improve window's critiques and versions kept per project for the Feedback tab — built 27 Nov, round 18, for review (section 1, Novella Undo and Improve notes kept)

**B. Better checks** (can run alongside A; no model needed)
- [x] [P.5](pieces/30-P.5-fix-or-hide-the-worst-checks.md) Fix or hide the worst checks (after step 2's report) — built 27 Nov, round 22, for review (section 1, "The worst checks fixed or hidden (P.5)"): Spelling reads the book's own spelling, the model's comma and already-there punctuation dropped, the measurement uses LanguageTool; nothing hidden; a model rerun to confirm (section 3)
- [x] [P.2a](pieces/31-P.2a-missing-reports-transitions-pronouns-alliteratio.md) Missing reports: transitions, pronouns, alliteration, acronyms — built, for review
- [x] [P.2b](pieces/32-P.2b-missing-reports-homonyms-sensory-detail-sentence.md) Missing reports: homonyms, sensory detail, sentence structure, diction — built, for review
- [x] [P.3](pieces/33-P.3-every-measure-compared-with-the-genre.md) Every measure compared with the genre — built, for review
- [x] [P.6](pieces/35-P.6-languagetool-in-full-with-its-larger-data-as-a-d.md) LanguageTool in full — built, for review (data installed: 15.4 GB in `~/.cache/language_tool_python/ngrams`)
- [ ] P.5 again, since the table changes after P.2 and P.6 (round 22 already worked from the table with P.2's rows and P.6's n-gram data; next after P.1 and P.4)

**C. After the path** (no model needed)
- [x] [4.1](pieces/52-4.1-mark-as-intentional.md) Mark as intentional — built, for review
- [x] [4.3](pieces/54-4.3-checks-earn-their-place.md) Checks earn their place — built, for review
- [x] [7.1](pieces/57-7.1-reverse-outline-without-a-model.md) Reverse outline without a model — built, for review
- [x] [7.3](pieces/59-7.3-draft-beside-plan-and-the-tension-curve.md) Draft beside plan — built, for review (no-model tier)
- [x] [6.1](pieces/55-6.1-listen-and-mark.md) Listen and mark — built, for review (untried with a real voice)
- [x] [6.2](pieces/56-6.2-marks-become-notes.md) Marks become notes — built, for review
- [x] [9.1](pieces/60-9.1-final-sweep.md) Final sweep (last: after the old screens are retired, U.3, and the rest of section 1 checked) — built 27 Nov, round 23, for review (section 1, "The final sweep (9.1)")
- [x] [9.2](pieces/61-9.2-export-and-import-check.md) Export and import check — built, for review
- [x] [P.8](pieces/36-P.8-character-analysis.md) Character analysis — built, for review (the arc part asks a model only when you click)

**D. Ratings by voice** (in order; V.1 copies the ratings database aside first)
- [x] [V.1](pieces/39-V.1-a-voice-fingerprint-on-every-rating.md) A voice fingerprint on every rating — built, for review
- [x] [V.2](pieces/40-V.2-voice-groups-without-a-model.md) Voice groups without a model — built, for review (thresholds calibrated on 64 published books)
- [x] [V.4](pieces/42-V.4-suggestions-learn-from-the-same-voice.md) Suggestions learn from the same voice — built, for review (the real gate needs a model)
- [x] [V.5](pieces/43-V.5-manage-ratings-by-voice.md) Manage ratings by voice — built, for review (Training Studio ▸ Browse rows ▸ "rated rewrites, by voice")
- [x] [V.3](pieces/41-V.3-a-model-names-and-refines-the-groups.md) A model names and refines the groups — built, for review (untried with a real model)
- [x] [V.6](pieces/57b-V.6-voice-profiling-model.md) Voice profiling's own model (any task on its own server) — built 28 Nov, round 38, for review (section 1, "Voice profiling's own model (V.6)"; untried with a real server)

**D2. The writing habit** (no model needed)
- [x] [H.1](pieces/67-H.1-the-writing-habit.md) Daily and weekly goals, a streak shared across projects (cutting and revising count), a nudge to move on that you can turn off — built, for review

**E. Needs a model** (run with the app closed, or on the server)
- [ ] Try [8.2](pieces/65-8.2-editorial-letter.md) Editorial letter with a real model; it is built but untried
- [x] [7.4](pieces/59b-7.4-scene-markers.md) Scene markers kept beside the text — built 27 Nov, round 12, reviewed 27 Nov (section 1, "Scene markers (7.4)")
- [x] Tension follow-ups — built 27 Nov, round 13, reviewed 27 Nov (7.2's Outcome, second addendum; Cydonia now passes with the firmer prompt): remember an unreadable tension answer per chapter text so it isn't asked again; a firmer tension prompt; rerun the proof on Gemma and Cydonia (app closed)
- [x] [7.2](pieces/58-7.2-reverse-outline-with-a-model.md) Reverse outline with a model — built 26–27 Nov, round 11, for review (section 1, "The reverse outline with a model (7.2)"): tension proven (25 of 25 repeat ratings identical); scene readings and tension in the Critique's outline; the two checks were already on the scorecard. V.4's real trial ran in the same round (V.4's Outcome)
- [x] [4.2](pieces/53-4.2-voice-drift.md) Voice drift (prove the measure first; drop it if it fails) — dropped 26 Nov at its gate: the measure cannot tell a model's rewrites from your prose; proof in `scripts/voice_drift_gate.py`
- [x] [9.3](pieces/62-9.3-submission-package-and-marketability.md) Submission package and marketability — built 26 Nov, for review (untried with a real model; section 1, "The submission package (9.3)")

**F. When the server is connected**
- [x] [8.1a](pieces/63-8.1a-job-queue-design.md) Job queue: design — written and reviewed 26 Nov; the eight questions answered as recommended (README decision 17). 8.1b can start once the server is connected.
- [ ] [8.1b](pieces/64-8.1b-job-queue-build.md) Job queue: build
- [ ] [P.7](pieces/37-P.7-reader-s-eye-for-the-whole-book.md) Reader's eye for the whole book
- [ ] [8.3](pieces/66-8.3-server-prompts.md) Server prompts

**G. Optional and loose ends**
- ~~[P.1](pieces/38-P.1-side-by-side-comparison.md) Side-by-side comparison~~ dropped (decision 6, 24 Nov)
- [x] [0.3](pieces/03-0.3-safety-net-for-your-two-projects.md) The screen check that was left to follow — built, for review (run it on both projects: section 1)
- [x] The 4 old failures in `tests/test_overuse_context.py`: the test setup hid the WordNet data; fixed in `tests/conftest.py`
- [x] Your request (25 Nov): the chapter's prose profile — the Prose Profile tab measures the chapter open in Write (`src/ai/prose_snapshot.py`, `src/ui/prose_profile_chapter.py`); the AI chat answers "prose profile" at once and "review my prose" with the full report (`src/ai/prose_chat.py`) — built, for review
- [x] Order-dependent test failures fixed — built 27 Nov, round 21, for review

**H. Other formats: phase F** (after 9.1; your request, 26 Nov; README decision 18)
- [x] [F.0](pieces/70-F.0-project-kinds-design.md) Project kinds: design (no code) — written and reviewed 26 Nov: the seven questions answered as recommended (README decision 18). F.1 can start after 9.1.
- [x] [F.1](pieces/71-F.1-project-kind-and-its-words.md) Project kind and its words (everything else needs it) — built 27 Nov, round 24, for review (section 1, "Project kind and its words (F.1)")
- [x] [F.2](pieces/72-F.2-checks-by-kind.md) Checks by kind — built 27 Nov, round 26, for review (section 1, "Checks by kind (F.2)")
- [x] [F.10](pieces/80-F.10-a-chapters-video-in-the-studio.md) A chapter's video in the Studio (needs only F.1; can come early) — built 27 Nov, round 29, for review (section 1, "A chapter's video in the Studio (F.10)")
- [x] [F.14](pieces/84-F.14-export-a-compilation-or-one-novella.md) Export a compilation, or one novella on its own (needs only 9.2; can come early) — built 27 Nov, round 25, for review (section 1, "Export a compilation or one novella (F.14)")
- [x] Spoken: ~~[F.3](pieces/73-F.3-runtime-and-targets.md) Runtime and targets~~ (F.3 built 27 Nov, round 27, for review: section 1, "Runtime and targets (F.3)"), ~~[F.4](pieces/74-F.4-speakers-and-cues.md) Speakers and cues~~ (F.4 built 27 Nov, round 28, for review: section 1, "Speakers and cues (F.4)"), ~~[F.5](pieces/75-F.5-written-for-the-ear.md) Checks for the ear~~ (F.5 built 27 Nov, round 30, for review: section 1, "Checks for the ear (F.5)"), ~~[F.6](pieces/76-F.6-hook-and-retention.md) Hook and retention (a model adds to it)~~ (F.6 built 27 Nov, round 31, for review: section 1, "Hook and retention (F.6)")
- [x] Nonfiction: ~~[F.7](pieces/77-F.7-sources-list.md) Sources list~~ (F.7 built 27 Nov, round 33, for review: section 1, "Sources list (F.7)"), ~~[F.8](pieces/78-F.8-unsourced-claims.md) Unsourced claims (a model adds to it)~~ (F.8 built 27 Nov, round 34, for review: section 1, "Unsourced claims (F.8)"), ~~[F.9](pieces/79-F.9-people-and-timeline.md) Real people and the timeline~~ (F.9 built 28 Nov, round 35, for review: section 1, "Real people and the timeline (F.9)")
- [x] Publishing: ~~[F.11](pieces/81-F.11-video-and-podcast-packages.md) Video and podcast packages (a model adds to it)~~ (F.11 built 27 Nov, round 32, for review: section 1, "Video and podcast packages (F.11)"), ~~[F.12](pieces/82-F.12-article-export.md) Article export~~ (F.12 built 28 Nov, round 36, for review: section 1, "Article export (F.12)"), ~~[F.13](pieces/83-F.13-series-page.md) The series page~~ (F.13 built 28 Nov, round 37, for review: section 1, "The series page (F.13)")
- [x] [F.15](pieces/85-F.15-sweep-for-the-new-kinds.md) Sweep for the new kinds (last) — built 28 Nov, round 39, for review (section 1, "Sweep for the new kinds (F.15)"). Phase F is complete.

**G. Each kind, and hybrid projects** (added 28 Nov; README decision 19; G.1 first, G.19 last; G.2 needs G.1; G.12 and G.14 need G.2; the others need only phase F)
- [ ] [G.1](pieces/90-G.1-a-kind-for-each-manuscript.md) A kind for each manuscript (M)
- [ ] [G.2](pieces/91-G.2-adapted-from.md) Adapted from (M)
- [ ] [G.3](pieces/92-G.3-the-two-column-script-and-the-shot-list.md) The two-column script and the shot list (M)
- [ ] [G.4](pieces/93-G.4-teleprompter-and-captions.md) Teleprompter and captions (S)
- [ ] [G.5](pieces/94-G.5-the-pacing-map.md) The pacing map (S)
- [ ] [G.6](pieces/95-G.6-talk-time-and-breaks.md) Talk time and breaks (S)
- [ ] [G.7](pieces/96-G.7-the-guest-sheet.md) The guest sheet (S)
- [ ] [G.8](pieces/97-G.8-bring-in-a-transcript.md) Bring in a transcript (M)
- [ ] [G.9](pieces/98-G.9-the-quote-ledger-and-the-fact-check-sheet.md) The quote ledger and the fact-check sheet (M)
- [ ] [G.10](pieces/99-G.10-right-of-reply-and-corrections.md) Right of reply and corrections (S)
- [ ] [G.11](pieces/100-G.11-title-variants-and-fit-to-length.md) Title variants and fit to length (S)
- [ ] [G.12](pieces/101-G.12-one-canon-across-formats-and-the-spoiler-guard.md) One canon across formats, and the spoiler guard (M; a model adds to it)
- [ ] [G.13](pieces/102-G.13-a-voice-for-each-format.md) A voice for each format (M)
- [ ] [G.14](pieces/103-G.14-start-an-adaptation.md) Start an adaptation (M; needs a model for the draft)
- [ ] [G.15](pieces/104-G.15-one-release-calendar.md) One release calendar (S)
- [ ] [G.16](pieces/105-G.16-series-tools-for-novels.md) Series tools for novels (M; a model adds to it)
- [ ] [G.17](pieces/106-G.17-readers-comments.md) Readers' comments (M)
- [ ] [G.18](pieces/107-G.18-callbacks.md) Callbacks (S; a model adds to it)
- [ ] [G.19](pieces/108-G.19-sweep-for-phase-g.md) Sweep for phase G (M, repeatable; last)

## 6. Finished when

- [ ] Every box in the README tracker is ticked or deliberately cut (the plan for novels ends at 9.1; phase F, other formats, follows it).
- [ ] Every check that is on by default meets the quality target (P.5).
- [ ] The harness counts are at or under `screens_baseline.json` on every
      screen.
- [ ] Both of your projects pass the safety check from 0.3, and open in the
      version of the app from before this plan with nothing missing.
