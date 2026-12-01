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
  unchanged; no count rises (section 3 has six questions).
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
  no count rises (section 3 has six questions).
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
  (byte for byte); no count rises (section 3 has six questions).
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
  no count rises (section 3 has six questions).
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
- **Round 40** (28 November): **G.1, a kind for each manuscript** (phase
  G's first piece; the code a stopped session left was reviewed and
  finished; no model). A novella (or the main manuscript) can be a podcast
  season or a video series inside a Novel project: right-click it in the
  tree ▸ **Kind ▸**, or choose the kind beside the name in ＋ New
  novella…. Everything that follows the kind follows the open manuscript
  (words, checks, minutes, cues, reports, packages, exports); the tree
  shows each manuscript in its own words; switching manuscripts redraws
  once. Stored in `kind.json` (`"manuscript_kinds"`), only when used. A
  Novel unchanged; no count rises (section 3 has four questions).
- **Round 41** (28 November): **S.1, small changes from your answers**
  (all twelve; no model). Before it, a crash risk G.1's session found was
  fixed: opening a chapter queued a focus call that could land on an editor
  already closed (`store_notice.focus_if_alive`, with a test). Then: one
  🎯 Smart Pick in the corpus library, whose log opens for a download;
  Enter's button plain in seven dialogs; LanguageTool's comma suggestions
  and a foreign phrase (three unknown words in a row) no longer flagged:
  spelling 68% → 79% right, grammar 85% → 91%, flags on clean passages
  3.56 → 2.14 per 1,000 words, catches unchanged; "Switch it off" on the
  card for every check but spelling and overused words; ▶ Add a video… on
  a manuscript's row; the deck editor's MP4 keeps each video's own sound
  under the voice-over; no AI Generate picture for a real person; the
  two script and source submenus counted as one group each; Lede & Kicker
  for articles, as measures. A Novel unchanged (section 3 has five
  questions).
- **Round 42** (28 November): **M.1, one model at a time** (no model run).
  The app and the scripts share one lock for the on-device model
  (`src/ai/device_lock.py`, in `/tmp/writingaid-<your user id>/`), so a
  measurement no longer needs the app closed: a script started while the
  app has the model waits and says so once (`--no-wait` stops instead);
  a model action in the app started while a script has it says "The model
  is busy with a measurement. This will start when it ends." in the status
  bar, with Cancel, and the window never freezes. The app lets go of its
  model after 60 s idle while a script waits, and loads it again on the
  next use. A model on a server never waits. Nothing stored; a Novel
  unchanged; no count rises (section 3 has four questions).
- **Round 42b** (28 November): **the two model reruns** (step 4; no code).
  With M.1's lock, run one at a time with your Critique model (Cydonia).
  P.5: caught 16 of 21 with the rules alone and with the model; clean
  passages 0.99 flags per 1,000 words with the rules alone, 2.98 with the
  model, so the model now adds false alarms (a question in section 3).
  Claims: the model 7 of 27 right (26%); it stays in the report only.
  Reports: `miss_rates_model_28nov.md` / `.json` (new). The run first
  wrote over S.1's full 60-passage `miss_rates.md`; that was put back, so
  `miss_rates.md` is still S.1's rules-only measurement.
- **Round 43** (28 November): **M.2, checks scored from your answers**
  (no model). Every answer to a flag now counts for its check, per kind
  of manuscript (a Novel, a script, an article): a fix from the card, Fix
  all, the editor's Replace with or an edit on the card's flagged words is
  right (Ctrl+Z takes it back); Not a problem, Not a claim, Common
  knowledge and Meant are not right. Revise ▸ Prose Profile ▸ Checks shows
  each figure under its box ("right 17 of 20 in your scripts · 8 of 9 on
  the samples"). The Hook and Claims reports' scored lines and the model's
  notes have Right · Not right; a model's note becomes an issue only after
  20 of your answers at four in five, per model. Hard to say and Could be
  misheard are offered as trials in scripts. Stored in 4.3's place (the
  old counts read as the Novel's), only when you answer. A Novel
  unchanged; no count rises (section 3 has six questions).
- **Round 43b** (28 November): **M.2's crash, found and fixed.** The fatal
  error M.2's first run hit came back in a later full run: a segmentation
  fault in M.2's undo watcher (`src/ui/answer_scores_ui.py`). Its queued
  check held the editor's document, which Qt owns, so when Qt deleted it
  first the check touched freed memory (the app could have crashed the
  same way after a chapter closed). The watcher now forgets a document
  when Qt destroys it and looks it up by its token. One test added. The
  Claims report's model figure follows the rerun: 7 of 27 (26%; it said
  7 of 26). Full suite twice in a row: 2,833 passed.
- **Round 44** (28 November): **G.2, Adapted from** (no model). In a
  hybrid project, a part's right-click in the tree has **Adapted from ▸**:
  each other manuscript, then its parts, ticked where linked (a pick links
  or unlinks, with Undo on the status bar); the series page's Status menu
  has the same. The source part's hover says where it went ("Adapted as
  Episode 1 of The Fall") and its right-click ▸ **Adapted as ▸** opens it.
  When a source's text changes after the link (or after you last marked it
  reviewed), a quiet note says so in the tree's hover, the series page's
  What's next line and the Companion's next-fix card: "“The Pier” (Night
  Shift) changed since this episode was written · Show what changed · Mark
  as reviewed". Show what changed opens the chapter's Drafts window with
  the saved copy from then beside the text, what changed marked. An edit
  put back exactly raises nothing. Links follow a renamed, reordered or
  moved part; deleting either end says so in the Delete question and drops
  only the link. Stored in `kind.json` under `"adapted_from"`, only once
  you link; a project of one kind sees nothing new; no count rises
  (section 3 has five questions).
- **Round 45** (28 November): **G.15, One release calendar** (no model;
  nothing new stored). On the series page (Revise ▸ Critique, the status
  columns on) of a project where two or more manuscripts have parts, a
  line above the table: **Show: This manuscript · Everything, by date**
  ("This season" in a season's words). Everything, by date puts every
  part of every manuscript in one table in the grid's place, by publish
  date (undated ones after, in the project's order): its date, its name
  in its own words ("Episode 1 “Low Tide”"), which manuscript, status,
  length, link and, where G.2 links exist, what it is adapted from or as.
  What's next reads across all of them. Click a date, status or link to
  change it (the same store as the series page, so the other view shows
  it); click a title to open the part in Write. **Export: CSV… ·
  Calendar (.ics)…** (the dates, titles only). A project of one
  manuscript sees nothing new; no count rises (section 3 has four
  questions).
- **Round 46** (28 November): **G.13, a voice for each format** (no
  model run). In a project whose manuscripts are of more than one kind,
  your voice is read per kind: the written voice from the novels, the
  spoken voice from what is said in the scripts (labels, cues and
  headings left out), the article voice from the nonfiction. Rephrase,
  Suggestions, the Companion's fixes, Draft in my voice and the
  Critique's voice each use the voice of the manuscript they work on and
  say which ("In your spoken voice."); a kind with too little text yet
  says so and uses the project's voice. Revise ▸ Prose Profile has a
  **Your voice** row where there is a choice: which voice, and for
  scripts with two or more speakers **Read for** one speaker (stored in
  `kind.json` only when chosen). A Novel, and any project with one
  voice, reads, stores and shows its voice exactly as before; no count
  rises (section 3 has four questions).
- **Round 47** (28 November): **G.12, one canon across formats and the
  spoiler guard** (fake models in the tests; one local-model run of the cross-format cases: Cydonia caught 8 of 11 differences with no notes on retellings; the spoiler guard 0 of 2 from its facts, section 3 (f)). In a project
  whose manuscripts are of more than one kind (or joined by Adapted
  from), the Critique's row for a part gains **Across formats** under
  Continuity: the model's contradictions with what another manuscript
  tells ("In “The Pier” (Night Shift): …"), what a part tells differently
  from the part it is adapted from (a number, date, season, time of day
  or name; no model), and the spoiler guard ("Gives away … (…, out 3
  March) on 12 January"), each with both places and Right · Not right or
  Meant · Fix · Not a spoiler. All notes, never counted. A project of
  one manuscript, or of one kind with no links, reads exactly as before;
  no count rises (section 3 has six questions).
- **Round 47b** (28 November): **a small fix after G.12.**
  `check_outcomes.kind_now(project, None)` meant "the open manuscript",
  while G.1's lookup means the main one by None; G.12 had to work round it.
  It now takes G.1's meaning (the open manuscript when no manuscript is
  given). No caller passed None, so nothing counted changes; 72 tests of
  the scoring, G.1 and G.12 pass.
- **Round 48** (28 November): **G.14, start an adaptation** (fake models
  in the tests; one real try: Gemma 4 26B drafted a 3-scene chapter into
  a script in 7 s, facts kept). A part's right-click in the
  manuscript tree has **Adapt into ▸**: each other manuscript, or
  **＋ New manuscript…** with a kind. It makes a new, empty (planned)
  part at the end of that manuscript, linked Adapted from the source, its
  plan the source's scenes (the people in each, key lines quoted, the
  target length), shown in the side panel's outline and checked by the
  Critique's Scene outline. A small window, **Start an adaptation**,
  shows the outline; **Draft it** asks your model (Settings ▸ Per-Task
  Models ▸ Adaptation drafts, else your Writing model) for a first draft
  in the new kind's form and voice, a section at a time (Stop keeps what
  is done), shown as the model's until you **Accept** or **Discard** it.
  The original never changes. Nothing new is stored but the part, its
  plan and the link; no count rises (section 3 has five questions).
- **Round 49** (28 November): **G.3, the two-column script and the shot
  list** (no model). In a Video series, the 🎬 Cue or speaker menu (Insert
  tab's 📝 arrow, right-click ▸ More, Ctrl+Shift+K) has **Two columns…**:
  a read-only window with what is said beside what is shown and the time
  down the side; a click on a row goes to that place in the script; Copy,
  and Export to Word or a web page. Two new cues, **On-screen text**
  (`[TEXT: …]`) and **Graphic** (`[GFX: …]`), left out of the minutes,
  Read Aloud and the checks like the others. The **Shot list** (cues
  grouped by kind, as a checklist with times) is in the Video package and
  in Export Script's save box ("Word, also the shot list"); a Podcast's
  package has the **Sound sheet** (music, sound, ad breaks). Nothing new
  stored; no count rises (section 3 has four questions).
- **Round 50** (28 November): **G.6, talk time and breaks** (no model).
  In a Podcast (and a Video series with two voices or more) the 🎬 Cue or
  speaker menu has **Who speaks…**: each speaker's time and share in the
  episode and across the season, "Not labelled" for words before any
  label, and a quiet note when one voice is over a share you set (Off to
  start). The Podcast package's **Speakers** gains each voice's talk
  time. A break can take a length (`[AD BREAK 60s]`, `[AD BREAK: sponsor,
  1:30]`, and a new **Break** cue, `[BREAK: interval, 30 s]`): shown
  beside the minutes ("+ 2 min of breaks"), later times move on by it,
  and the breaks are listed with their times in the Sound sheet and the
  show notes. A break with no length counts nothing, as before. Stored
  only when you choose a share (`"talk_share"` in `kind.json`); no count
  rises (section 3 has four questions).
- **Round 51** (28 November): **G.4, teleprompter and captions** (no
  model). Export Script (a Video series) and Export Transcript (a
  Podcast) keep their save box and its types, and gain five more after
  them: **Teleprompter** (.txt: only what is said, short lines broken at
  sentence and clause ends, a blank line at each paragraph, the speaker's
  name in capitals when it changes, Say it as applied, cues and headings
  left out), **Teleprompter, with [pause]** (.txt: breaks, music and
  sounds kept as "[pause]"), **Teleprompter, full screen in a browser**
  (.html: large type on black, a Show [pause] tick on the page) and
  **Captions, estimated times** (.srt and .vtt: two lines of up to 42
  characters, timed from your pace and moved on by timed breaks, as the
  cue list is). Nothing new stored; no screen or count changed (section 3
  has three questions).
- **Round 52** (28 November): **G.5, the pacing map** (no model). In the
  Critique's **Hook & Retention** report, each video's or episode's
  **Pacing, in minutes** part gains **The pacing map**: a strip along its
  minutes with a mark at each visual cue (a video: Visual, B-roll,
  On-screen text, Graphic) or each change of voice and music or sound
  cue (a podcast), and at each break (a timed one takes its length); F.6's
  stretches with no question, turn or reveal shaded under it. Each
  stretch longer than the limit with nothing new is a line with its ↗
  ("1 min 2 s with nothing new on screen, from 0:18"); a script with no
  cues gets one line, not one per stretch; the marks follow as a list
  (what a screen reader reads). The lines are **measures**: 6 of 8 right
  (75%) on ten new marked scripts (`benchmark/spoken/pacing.json`), with
  Right · Not right, an issue only once your answers reach four in five.
  The limit (a video 45 s, a podcast 3 min) is a new row in Prose Profile
  ▸ Length ▸ Change…; stored only when changed (`"pacing_limit"` in
  `kind.json`); no count rises (section 3 has five questions).
- **Round 53** (28 November): **G.7, the guest sheet** (a model adds the
  questions; tried with fakes only). A Podcast's or Video series'
  package gains **Guest sheet** in its list (after Speakers, or after
  Pinned comment): **Guests ▾** (ticks from Story ▸ People or
  Characters), and for each guest an **Introduction, to read out**, the
  **Questions** in order with follow-ups (tick when asked; drag or
  right-click ▸ Move up / Move down; double-click to change) and
  **Avoid**. ✍ **Fill in** from their page and the plan without a model,
  or ✍ **Draft questions** with your model, which is sent only the page
  and the plan: never their notes or secret, a real person's role, on the
  record, source or say-it, the sources, or the Avoid list (a planted
  marker in each is never in the prompt); your own and ticked questions
  are kept. **Insert into script** puts the questions in Write at the
  cursor as `HOST: …` lines (follow-ups as notes), replacing nothing,
  one Ctrl+Z. Copy, Word and Markdown; the whole package's export leaves
  it out. Stored as the part's document in `submission.json` (earlier
  versions kept); nothing new until it is opened; no count rises
  (section 3 has four questions).
- **Round 54** (28 November): **G.8, bring in a transcript** (no model).
  On a Podcast or Video series manuscript, the tree's right-click (and a
  part's) has **＋ New episode from a transcript…**: choose an .srt,
  .vtt, plain text or Word file and a preview shows the speakers found
  (each matched to a known person, **New person…**, or **Leave as
  written**), the length, **Times** (a heading every 1, 2, 5 or 10
  minutes, or none), what will be made and the first lines; **Cancel**
  changes nothing. **Bring it in** makes a new part at the end (never over
  one), puts the text in through the editor (one Ctrl+Z), marks it
  **Recorded** on the series page, and starts it with the checks for the
  ear off (✓ Checks ▾ ▸ Style checks ▸ **Check this transcript for the
  ear too**). A file that is not what it says is refused in one sentence
  and nothing is made. Stored in `kind.json` (`"transcripts"`) only once
  used; no count rises (section 3 has four questions).
- **Round 55** (28 November): **G.9, the quote ledger and the fact-check
  sheet** (no model). In a true story, the Critique's **Claims** tab has
  a line at its top, **View: Claims · Quotes**. **Quotes** lists every
  quotation in the manuscript (curly, straight and single quotation
  marks, and `>` block quotations; titles and scare quotes left out) with
  who the text says said it (matched to People), its source (a link in
  its sentence, else the speaker's People source), the source's date, on
  the record or not, ↗ to go there, and its state as three links:
  **Unchecked · Checked against the recording or notes · Approved by the
  speaker**. A quotation with no source, or naming someone whose source is
  off the record, comes first; one given twice in other words says "Also
  in Part 3, worded differently". **Export the claims list…** gains the
  **fact-check sheet** (Word, web page, CSV): every claim and quotation in
  order with its part, sentence, the source's public details or "none",
  and its state. The finder: right 35 times in 36 on marked passages, the
  speaker 30 of 35. States stored in `kind.json` (`"quote_states"`) only
  once set; no count rises (section 3 has four questions).
- **Round 56** (28 November): **G.10, right of reply and corrections**
  (no model). In a true story, a person's page on **People** has **Asked
  for comment**: each time you asked them (the date, how, about what), the
  answer (no reply yet, declined, replied on a date) and a tick **Say so
  in the article**; how you reached them stays private. The Critique's
  **Claims** tab reads **View: Claims · Quotes · Right of reply**: each
  allegation against a named person, "not asked" first, then "asked 12
  Nov, no reply" and the like; a note, not a flag. Where you ticked Say so,
  "Dana Shaw did not reply to a request for comment." is offered with
  **Insert after this sentence** (one Ctrl+Z; never put in by itself). A
  published article part's **Article package** gains **Corrections** (the
  date, what was wrong, what it says now; **＋ Add a correction**);
  **Export Article** prints them at the end, newest first, and the series
  page shows "Published · ✎ 2". Stored only once used; no count rises
  (section 3 has five questions).
- **Round 57** (28 November): **G.11, title variants and fit to length**
  (no model needed; a model adds a note). The **Article package** starts
  with **Headline**: one headline a line, the part's title first; the
  **Standfirst** gains **＋ Another standfirst**. Under a Headline,
  Standfirst, a video's Title options and Thumbnail text, or an episode's
  title, **Which to use** lists each with ✓ on the one to use (**Use
  this**), its length ("40 of about 60 characters") and whether the piece
  delivers it ("In the opening: … · Not in the text: secret · “Seven
  mistakes”: the text lists five"); **Use as the title** renames the part
  (with Undo). Export Article prints the ✓ headline and standfirst; the
  part's title is unchanged unless you choose. With a model, **Ask the
  model whether the article delivers each** adds the model's view as a
  note with Right · Not right. A part over its target shows **Length: …
  over your target · Where to cut**: the sections with their words and
  minutes, the longest marked, and **Tighten in Improve ↗**, which opens
  the part in Write and the Improve window on that section; nothing is
  cut for you. Stored only once you mark a variant; no count rises
  (section 3 has five questions).
- **Round 58** (28 November): **G.16, series tools for novels** (and
  seasons of any kind; a model adds to it). The tree's right-click on a
  manuscript gains **Order in the series…** (two or more manuscripts): the
  books in reading order, with ticks, Move up / Move down, Save. Once an
  order is set, a later book's chapter shows **From the earlier books ▸**
  at the end of the Companion's Where you left off (where each person was
  left, open threads, facts fixed so far, each with where it came from; no
  model); the package gains **Previously** for that book (every earlier
  chapter's summary in order; with your model a page of prose in the
  book's voice, marked as a draft, kept with its earlier versions); and
  the story read takes its chapters against the earlier books' facts (a
  note under Continuity, **Across the books**, never counted). With no
  order nothing changes and nothing is stored; no count rises (section 3
  has six questions).
- **Round 59** (28 November): **G.17, readers' comments** (every kind; no
  model). **File ▸ Import Readers' Comments…** (and a link at the foot of
  the side panel's Feedback tab) brings a Word file's comments and tracked
  changes, or a list of notes (.txt, .md, .csv), into the open manuscript.
  A preview first: each reader and how many notes, how many were placed
  on their words, on their chapter only or not at all, the tracked changes
  as suggestions, and how many were brought in before; Cancel changes
  nothing; the same file twice adds nothing. Feedback ▸ **Readers** (only
  once something is brought in) lists each note with the reader's name,
  Go to and Dismiss, a reader filter and Dismiss a reader's notes… (asks
  first). Tracked changes wait on the Companion's Next fixes card, ✓
  Accept or Decline one at a time; the import never changes the text.
  Readers' names stay in `<project>.readers.json` and reach no model; no
  count rises (section 3 has five questions).
- **Round 60** (28 November): **G.18, callbacks** (series of any kind;
  a model adds to it). Write ▸ Details ▸ Where you left off ends with
  **Said before ▸** on a part with earlier parts (a Novel's chapter only
  in a later book of a series): the earlier parts that mention the same
  people, places or topics, each with its date and sentence, **Open** and
  **Insert a callback** ("[callback: Episode 3, Walt Hensley]" at the
  cursor, nothing replaced, Ctrl+Z takes it out); and the promises not yet
  returned to ("next week", "in a later episode", "more on that later";
  with your model, its notes with Right · Not right). Earlier means by
  order and by date where set, never a later part. A video's Description
  and an episode's Show notes gain **Mentioned** with the earlier parts'
  links. Nothing new stored; no count rises (section 3 has four
  questions).
- **Round 61** (28 November): **C.1, the Tests tab** (characters; a
  model adds to it). Write has a fifth ribbon tab, **Tests** (inner tabs
  4 → 5, as you agreed): 🎭 Emotion, 🧠 Personality, 🗣 Voice ▾ (Lines out
  of voice; Test an emotion ▸ a character ▸ an emotion or A situation…),
  🎤 Interview ▾ (greyed until C.2) and **Model: <name> ⇄ Change…** (the
  downloaded models and task servers, for this session; Use for Character
  tasks saves your Character model). Results go to Details under a
  **Tests** heading at the top, newest first, with Go to, Right · Not
  right per model, and for a test of an emotion Sounds like them ·
  Doesn't, Copy and Keep (into the character's notes only). With no model
  every button still gives something (the emotion scan, 20 of 34 right on
  the marked passages, against Cydonia 24B's 30 of 34; your notes and their lines' measures; the voice
  scan; "needs a model"), and a model that fails or is slow gives the same
  with one sentence why. **Skyfall 31B v4.2** is in the download list. A
  model's readings are kept in `<project>.readiness.json` ▸ `"tests"`;
  nothing is stored until one runs; no other count rises (section 3 has
  five questions).
- **Round 62** (28 November): **C.2, the character interview** (needs a
  model for the answers). The AI Assistant has an **Interview** mode,
  opened from Write ▸ Tests ▸ **🎤 Interview ▾** (no longer greyed),
  **🎤 Interview…** on a character's page, or the Mode list. At its top:
  the character (🎤 Mara ▾), **As they are at the end of** (the book, or
  any part: nothing later reaches the model), Model ⇄ Change… (the same
  as the Tests tab's) and 🗂 Kept ▾. The starting questions are links;
  "OOC:" asks the model why. After each answer the app checks it against
  the facts known by then ("this goes against: …", no model), and offers
  **Save to their page** (into the character's notes only) and **Copy**.
  Without a model, or when it fails, the plain line with their notes and
  lines; nothing is stored. Interviews are kept in
  `<project>.readiness.json` ▸ `"interviews"`, the newest 20 per
  character (it asks before dropping one). Hidden in a true story. No
  count rises (section 3 has four questions).
- **Round 63** (28 November): **C.3, emotional state in the Critique and
  in Suggestions.** Revise ▸ Critique ▸ Reports to run has a new tick box,
  **Emotion**, unticked to start for every kind (hidden in a true story);
  nothing in a Critique changes until you tick it, and the tick is kept for
  that project. Ticked, each chapter gets an Emotion tab: each character's
  feelings scene by scene as a strip and a list with Go to, and the model's
  notes (jump, no reaction, told, flat, against the notes) with Right · Not
  right, notes until that model has 20 answers at four in five; without a
  model, the scan by scene. The Whole manuscript row joins each
  character's arc across the book. In the Improve window, Suggestions keep
  the passage's feelings (the Tests tab's reading, or read first), offer
  **Suggestion 4 · show the feeling** where a feeling is told, and note a
  rewrite that "changes Mara's fear to calm". No count rises (section 3 has
  four questions).
- **Round 64** (28 November): **C.4, Who said it?** Write ▸ Tests ▸
  🗣 Voice ▾ ▸ **Who said it?** reads the highlight, or the scene at the
  cursor, takes each line's speaker from its tag or beat as the answer, and
  sees whether the voices can be told apart without them. Without a model a
  scan gives each line to the speaker whose usual lines (elsewhere in the
  manuscript) measure most like it; with one, the model guesses. The card
  gives the figure beside chance ("6 of 6 right; chance is 3 in 6"), each
  line with the chosen and the tagged speaker and Go to, who was mistaken for
  whom, and "Mara and Jonah sound alike here" with Right · Not right. **Try
  it yourself** hides the names and lets you pick; **Show the answers** puts
  your score beside the scan's and the model's; **Keep the score** is the
  only way a scan or your score is kept. On 41 passages of published novels
  the scan was right for 163 of 331 lines, where chance is 158: published
  voices do not differ in those four measures. Cydonia 24B (compact) was
  right for 67 of 154, chance 74, unsure for 62. No count rises (section 3
  has three questions).
- **Round 65** (28 November): **C.5, Whose head?** Write ▸ Tests gains
  **🎬 Scene ▾** (agreed with C.4 to C.7) with **Whose head?**: on the
  highlight or the scene at the cursor, a strip of each paragraph's point
  of view against the chapter plan's ("planned: Mara · this scene: Mara,
  then Jonah in paragraph 4"), each slip with its words, Go to and Right ·
  Not right · **Meant**. Without a model the Companion's head-hop rule
  (moved, unchanged) on every paragraph; first person says it is told from
  one head; with no planned point of view, a plain line and the thought
  verbs it found. With a model, prompt 9, or the book check's stored slips
  with no call when they are current. The scan found 7 of 13 planted slips
  (2 false) on 20 marked passages; Cydonia 24B (compact) found 12 of 13 but gave 13 false ones, and never said all-knowing narration. At 1024 × 600 with
  Details open, Emotion and Personality fold into 🎭 Character ▾. No count
  rises (section 3 has four questions).
- **Round 66** (29 November): **C.6, Cold read.** Write ▸ Tests ▸ 🎬 Scene
  ▾ ▸ **Cold read** (in 👁 Reader ▾ once that is built with C.15 to C.18),
  for every kind: in a true story, where the character tests are hidden, a
  new **📄 Passage ▾** holds it. On the highlight or the scene at the
  cursor: without a model a scan of what a first reader trips on (a name
  the manuscript has not used before with nothing to say who they are, a
  "he" or "she" they can't place, an opening with no place or time: 5 of
  6, 6 of 6 and 5 of 6 planted, 2 false flags, on 18 marked passages);
  with a model, prompt 10 given nothing but the words, each answer set
  beside your notes, your plan's setting and time, and the events your
  plan has later ("a first reader sees this coming"), UNCLEAR with Go to.
  **Copy for a reader** puts the words and six questions on the clipboard;
  nothing is sent. Cydonia 24B (compact) found 9 of 18 (every placeless opening, by saying it couldn't tell where; 1 of 6 names, 2 of 6 pronouns). No count rises (section 3 has four questions).
- **Round 67** (29 November): **C.7, Wants and subtext.** Write ▸ Tests ▸
  🎬 Scene ▾ ▸ **Wants and subtext** (between Whose head? and Cold read), on
  the highlight or the exchange at the cursor. Without a model (not a
  scan: it judges nothing) each speaker's goal from their page, their share
  of the words, and what the text shows with Go to: questions left
  unanswered in the next line, changes of subject, lines that trail off.
  With a model, prompt 11: one line per speaker (wants · says · leaves
  unsaid · tactic · gets it) with Right · Not right, beside their goal; the
  turn; "everyone says what they want here: no subtext" as a note. Hidden
  in a true story. Cydonia 24B (compact) got the want right for 21 of 30
  speakers on 15 exchanges written for it, and never gave the "no subtext"
  note (0 of 6 plain exchanges). No count rises (section 3 has three
  questions).
- **Round 68** (29 November): **C.8, Tone.** Write ▸ Tests ▸ 🎬 Scene ▾ ▸
  **Tone** (first in the menu; in a true story 📄 Passage ▾ ▸ Tone), on the
  highlight or the scene at the cursor, for every kind: the passage's mood,
  kept apart from what the characters feel (Emotion), as you asked.
  Without a model the scan: tone words in the narration and, for tense and
  urgent, the rhythm; the likeliest tone and its words, no strength, and a
  Rhythm line. It names the right tone (or one of its family) for 22 of 25
  passages written for it, so it is shown. With a model, prompt 12, blind
  to your plan: the tone and strength, what sets it, a strip of where it
  turns, what pulls against it. Every card sets it beside the chapter
  plan's Tone ("reads as eerie; your plan says lighthearted", a note with
  Right · Not right) and beside a current Emotion reading of the same words
  (one line, information only). Cydonia 24B (compact) got the tone right on 23 of 25 and found all 5 planted turns, but also said a turn in 16 of the 20 passages with none. No count rises (section 3
  has four questions).
- **Round 69** (29 November): **C.9, Who knows what.** Write ▸ Tests ▸
  🎬 Scene ▾ ▸ **Who knows what**, below a line "this chapter", on the
  whole chapter whatever is highlighted; also 🔎 Who knows what ▸ on a
  character's page. Hidden in a true story. The facts are the style
  sheet's for this chapter and the ones before it (never a later one), each
  with who was in its scene. Without a model, per character: May know (was
  there), Told (your notes say), Wasn't there, your story-memory notes, and
  the scan's Speaks of it ("Was Mara told?", Right · Not right · Meant): it
  found 3 of 6 planted "too soon" lines, none false, in three sample
  projects written for it, so it is shown. With a model, prompt 13: Knows ·
  Doesn't know · Assumes with Go to, Too soon as the model's note, what the
  reader knows that they don't. **＋ Note who knows…** keeps your line in
  story memory, so the card stops asking. Your interviews (C.2) now give a
  character only what they were there for or were told. Prompt 13 lives in
  its own module, registered in the one list of prompts: the pattern for
  C.11 to C.18. Cydonia 24B (compact): knows right 18 of 25, doesn't know
  right 7 of 21, too soon found 1 of 6 (1 false). No count rises (section 3
  has four questions).
- **Round 70** (29 November): **C.13, Say it aloud.** Write ▸ Tests ▸
  🗣 Voice ▾ ▸ **Say it aloud** (last), on the highlight or the scene at the
  cursor; in a true story, where the other Voice tests are hidden, the
  button **🗣 Say it aloud** itself, beside 📄 Passage ▾. No model in any
  tier: the card is headed Scan and comes at once. It is the checks for the
  ear (F.5), all five, ticked or not, found the way the page finds them, so
  on a script the card lists what the page's marks would. A Novel: the
  spoken lines only, grouped by speaker, with a tick **Read the narration
  too (for an audiobook)** on the card, remembered for the session. A Video
  series or Podcast: the words as heard (labels, cues and headings left
  out); an article: every paragraph. Each line that trips, in the check's
  own words, with Go to and how long it takes to say at the project's pace;
  the longest stretch without a breath; per speaker, how many of their
  lines trip; **🔊 Read it aloud** (the toolbar's Read Aloud on the same
  words). Right · Not right counts for the ear check itself, the same count
  as its marks on the page (so a trial still counts). Nothing is stored, no
  tick or mark changes. No count rises (section 3 has four questions).
- **Round 71** (29 November): **C.11, Senses.** Write ▸ Tests ▸ 🎬 Scene ▾ ▸
  **Senses** (after Tone), on the highlight or the scene at the cursor; in a
  true story under 📄 Passage ▾. In the narration only (dialogue left out),
  with the Sensory detail check's word lists: a bar per sense (how many
  sentences use it, of how many), "Never used here: smell, taste", a strip
  of the paragraphs, and the words with Go to. **Compare with the whole
  manuscript** works out the same shares when you press it, kept until the
  app closes. With a model, figures of speech ("a cold stare") are taken
  out of the counts and listed. Information, not a flag: no Right · Not
  right, nothing toward readiness, **nothing stored in any tier**. The scan:
  73 of the 87 words it counts on 15 passages written for it are the sense
  it says, so it is shown; Cydonia 24B took out 6 of 13 figures and kept 73
  of 74 real sense words. No count rises (section 3 has three questions).
- **Round 72** (29 November): **C.14, Check against the facts.** Write ▸
  Tests ▸ 🎬 Scene ▾ ▸ **Check against the facts** (after Who knows what,
  under "this chapter"), on the highlight or the scene at the cursor; hidden
  in a true story. It reads the passage against the style sheet's facts from
  the chapters before it (never this one or a later one) and the Physical
  description of the people named. When the book check has read the chapter
  as it is now with a model, its Continuity findings are shown "from the
  book check" with no new reading. Without a model, two scans: **Differs from
  their page** ("grey eyes" beside a page's green; an age or height; Right ·
  Not right · Meant) finds 7 of 8 planted with 2 false, and **Touches a fact:
  check it** sets 6 of 12 planted contradictions beside their fact, on 29
  passages, so both are shown. With a model: Goes against, with the fact's
  own words (Go to opens its chapter), and This passage establishes, never
  written to the style sheet. Cydonia 24B (compact, after the full suite) quoted all 20 planted places, but gave 25 notes elsewhere, 12 of them on the 10 passages with nothing wrong. No count rises (section 3 has
  four questions).
- **Round 73** (29 November): **C.12, Whose narration?** Write ▸ Tests ▸
  🗣 Voice ▾ ▸ **Whose narration?** (before Say it aloud), greyed with what it
  needs until two characters each have a chapter whose plan names them as its
  point of view, with 1,500 words of narration between their chapters; hidden
  in a true story. One card: **This passage** (the highlight or the scene at
  the cursor, dialogue and narrators' names removed: whose telling is it
  nearest, beside the chapter's planned narrator) and **the manuscript**
  (eight passages spread through the narrators' chapters, the same each time),
  with C.4's figure beside chance, "Mara's and Jonah's chapters read alike"
  (Right · Not right), Try it yourself and Keep the score; Go to opens a
  passage's own chapter. The scan (each passage to the nearest narrator by
  `voice_fingerprint`, measured from their other chapters): 20 of 48 passages
  on two published novels told by several narrators, chance 17, so it is
  shown, just. With a model, prompt 15 in its own module. Cydonia 24B (compact, after the full suite) gave the chapter's narrator for 31 of 36 passages (chance 18: the compact prompt asks three narrators, so on The Moonstone only the three with most chapters, 12 passages), 2 unsure, 2 naming someone not listed, no unreadable answer, 103 s; on The Tenant of Wildfell Hall 21 of 24 (chance 12). Its readings stay notes, scored from your answers (M.2). No count
  rises (section 3 has four questions).
- **Round 74** (29 November): **C.15, Hook and opening, and 👁 Reader ▾.**
  Write ▸ Tests gains **👁 Reader ▾** after 🎬 Scene ▾ (the button you agreed),
  holding **Cold read** (moved from 🎬 Scene ▾ and from a true story's 📄
  Passage ▾) and **Hook and opening**: on the highlight or, with nothing
  highlighted, the open chapter's first 300 words (a script's first 30
  seconds), any chapter; its ending too when the words reach it. Without a
  model the first sentence and the Opening pages' own scans on these lines
  (words before something happens: 8 of 16 openings placed right; sentences
  that look back: 12 of 18 found, 4 false; both shown), or for a script
  F.6's first question, turn or reveal in seconds. With a model, prompt 17
  in its own module: Hook, Promises, Pull (the Reader's pull scale), Waiting,
  Ending. The Opening pages' own current reading is shown with no call, with
  Ask … about these lines. Open Opening pages or Open the Hook report.
  Nothing counts toward readiness. Cydonia 24B (compact, after the full suite) named a hook in all 16 openings, the 4 dull ones too, and never gave a pull below 3; every quote was in the text. No count rises (the Tests tab
  reports 7 buttons, 12 menu items); at 1024 × 600 with Details open a
  Novel's ⇄ Change… goes onto a second line (section 3 has three questions).
- **Round 75** (29 November): **C.16, Pacing and tension.** Write ▸ Tests ▸
  👁 Reader ▾ gains **Pacing and tension** (after Hook and opening; **Pacing**
  in an Editorial series or Journalism, with no model asked), on the
  highlight or the scene at the cursor. In every tier, the measures: sentence
  length, paragraph length and the share of dialogue here, beside the open
  chapter's and the whole manuscript's (and the genre's published figures
  where set); a script in seconds at its pace. A strip marks each paragraph's
  sentence length, with the slowest and fastest paragraph and Go to. The
  tension is on the tension curve's own scale, 1 to 5 (the brief said 0 to 5;
  section 3 asks): the curve's current reading of whole scenes is shown with
  no call; otherwise prompt 18 (in its own module) reads each paragraph, drawn
  on the same strip, with the Peak, each Lull (a note) and the Shape. Open the
  tension curve (and the pacing map for a script). Nothing counts toward
  readiness; measures are never stored. Cydonia 24B (compact, after the full suite), read twice on 25 passages (102 paragraphs): every paragraph rated, 87% the same both times, 99% within one point, weighted kappa 0.95 (it repeats, by 7.2's bar; that is not a proof it is right); 37 of 39 quotes in the text; no unreadable answer. No count rises (the
  Tests tab reports 7 buttons, 13 menu items; section 3 has two questions).
- **Round 76** (29 November): **C.17, Reader engagement.** Write ▸ Tests ▸
  👁 Reader ▾ gains **Reader engagement** (after Pacing and tension), on the
  highlight or the scene at the cursor, in every project. Without a model,
  where a reader may drift (a scan, each part the book check's own: a
  paragraph over 150 words with no dialogue or action, sentences in a row that
  look back, description the Overly descriptive scan would trim), each with
  Go to and Right · Not right; what the text shows (paragraph lengths, the
  longest, the share of dialogue). With a model, prompt 19 (in its own module):
  held, drifted or skimmed per paragraph, the Best line, each Lost me (a note)
  and the Pull. The book check's pull for the chapter is shown beside when its
  outline is current. Every card says "One reader's view, never a prediction of
  where real readers stop". Copy for a reader (three questions) and Open
  Reader's pull. Nothing counts toward readiness. The scan's parts are right
  for 1 of 2, 2 of 2 and 1 of 2 paragraphs named on 16 passages written for it
  (together 4 of 9 drifts found). Cydonia 24B (compact, after the full suite)
  marked every paragraph and kept every quote, but called only 1 of the 9
  marked drifts a drift; 5 of its 12 Lost me lines were on one. No count rises
  (the Tests tab reports 7 buttons, 14 menu items; section 3 has two
  questions).
- **Round 77** (29 November): **C.18, Setups and payoffs.** Write ▸ Tests ▸
  👁 Reader ▾ gains **Setups and payoffs** (after Reader engagement), on the
  highlight or the scene at the cursor, in every project: the last of the C
  pieces. Without a model, a scan of the names and things in the words
  followed through the other chapters: **Returns here** ("first in chapter
  1", Open) and **Comes back later** ("again in chapter 9", Open); on 8
  sample manuscripts written for it 12 of 15 and 7 of 7 are right, so both
  are shown; **Only here** is right for 3 of 15 (mostly scenery), so it is
  not shown. The setups and payoffs the chapter's outline recorded in these
  words are shown "from the book check" when current (with a model chosen,
  instead of a new reading, with Ask … about these lines). With a model,
  prompt 20 (in its own module), given the earlier setups the book check
  recorded and has not seen paid off (never a later chapter's): Sets up and
  Pays off; then the app looks ahead in the later chapters' outlines and
  text: "returns in chapter 9", or "not returned to in what has been read"
  (a question, with Right · Not right · Meant). In a series, G.18's
  promises. Open Setups never paid off. Nothing counts toward readiness.
  Cydonia 24B (compact, after the full suite) found 7 of 11 marked payoffs
  (3 false) and 10 of 13 marked setups; no unreadable answer. No count rises (the Tests tab reports 7 buttons, 15 menu
  items; section 3 has two questions).
- **Round 78** (29 November): **G.19, the sweep for phase G** (and for the
  character tests C.1 to C.18; C.10 waits for the server). The 47 findings
  the pieces left were worked through by harm. **Privacy:** a character's
  secret is never sent to a model, nor put in the AI-context export, when the
  project's people may be real (a true story, or any Journalism or Editorial
  series manuscript in it); a novel's own secrets still go to your model for
  dialogue help. **The model loader:** Cydonia and Skyfall load with the
  tokenizer fix transformers warned about (on 400,000 characters, 4 tokens
  of 106,834 differ). **Counts:** answers on the scorecard's list and the
  model's three no longer count as checks. **The Claims report** finds an
  allegation by a one-word People name, as Write does. **Fits:** at 1024 ×
  600 with Details open and at 150%, 🎤 Interview ▾ folds into 🎭 Character ▾
  (your answer to C.15 (a)): the Tests row is one line; its Model line says
  "No model" there instead of "Model: n…"; the package's manuscript picker
  elides a long name; From the earlier books no longer squeezes its header.
  **Numbers and words:** the breath check's seconds use the project's pace;
  Hook & Retention's times, the Critique's Episode length and the Prose
  Profile's Length count timed breaks, as the pacing map does; Who speaks…
  names "Walt Ober" and "Host" as the package does; a quote in a Tests card
  never shows doubled marks; a video's drafting prompt names [TEXT: …] and
  [GFX: …]; Write's empty page says "Start writing your episode..." in a
  podcast; Settings ▸ Per-Task Models shows "Writing & rephrasing"; Setups
  and payoffs reads a name that opens a sentence (20 of 26 found, was 19);
  Bulk Cut Chapters and Drop novella say when parts have Adapted from links
  and drop them, as Delete does. **The proofreading model** is no longer asked
  for tense slips or colon changes (your answer to P.5); measured after with
  Cydonia: on untouched passages 0.99 flags per 1,000 words with the model
  (was 2.98; the rules alone 0.99), caught 15 of 21 (was 16; model runs vary). **The harness** reports a screen it could not count (F.6's
  four hook screens had been dropped in silence) and now counts the hybrid
  sample with each manuscript open (recorded, all at or below a Novel's):
  1,852 images of 466 screens, "RESULT: no problems". No count rises.
- **Round 79** (29 November): **K.1, keys in the keychain**, the last piece
  that needs no server. Claude's, OpenAI's and Gemini's keys, the model
  server's and each task server's move from the two settings files to the
  system keychain (the one the Hugging Face token already used), the first
  time you press Save in Settings: each is copied, read back, and only then
  left out of the files, each file first copied beside itself
  (`config.before-keychain-<date>.json`, `ai_config.before-keychain-<date>.json`).
  If one does not read back, nothing changes. Settings ▸ 🔑 API Keys says
  where the keys are, with **Keep them in the file as well** for an older
  version of the app; the status bar says once "Keys now live in the
  keychain. An older version of the app will ask for them again." Without
  a keychain everything is as before. The real keychain is refused in
  tests and in the harness. The harness: 1,856 images of 467 screens (one more, settings_keys, drawn, not counted), "RESULT: no problems". No count rises.
- **Round 79b** (29 November): **the EPUB export test's flake, fixed.**
  `test_compilation_export`'s Kindle case failed once in K.1's full run:
  ebooklib stamps the EPUB's `dcterms:modified` to the second, so two
  exports either side of a second boundary differ in that one line. The
  test now compares the files with that line left out (the app is
  unchanged); 27 of 27 pass, three runs in a row.
- **Round 80** (29 November): **D.15, the Companion: tests apart from the
  chapter's details** (your request of 29 Nov; README decision 24). A row
  of three views under the Companion's title line, **This chapter ·
  Whole book · Tests (4)**: one group at a time; Tests is greyed until a
  test is run, and a run shows it. Each test result is a framed card:
  its name, a chip saying Scan, You or the model, ✕, what was read and
  when, one row per finding with Go to · Right · Not right at its end, and
  for a scan one faint line, "A scan; a model reads this better · why ▸",
  that opens the sentence and figure. The newest card is open, two are
  folded to a line, the rest are behind Earlier ▸. Notes as you write and
  Reader's eye no longer keep an empty box or greyed buttons. The ribbon's
  Details reads **Companion**. Nothing is stored. Counts: the Companion's
  inner tabs 0 → 3 (agreed), sections 7, buttons 11 (15 with a note, as
  before); Write 12. The harness: 40 images of 10 screens (one new,
  tests_results_many, drawn, not counted), "RESULT: no problems".
- **Round 81** (29 November): **D.16, the AI sidebar is called Chat**
  (your request of 29 Nov; README decision 25). Words only: the
  toolbar's ✨ AI reads **✨ Chat** (tooltip "Show or hide Chat
  (Ctrl+B)"); the folded strip at the right edge reads **◀ C h a t**,
  one letter a line as before ("Show Chat (Ctrl+\\)"); the tab and the
  title inside it read **💬 Chat**; and every sentence on screen that
  named the AI Assistant says Chat (Interview's tips, a beat's ✨, Ask
  AI in the draft window, the empty Chapter Outline, the chat's reply
  when an outline is complete). The Mode list (General Assistant,
  Interview…) and "Assistant" beside a reply stay. Nothing stored,
  no object name, setting or shortcut changed; no count changed. The
  harness: 36 images of 9 screens, "RESULT: no problems".
- **Round 82** (29 November): **D.17, the chapter outline lives in the
  Planner** (your request of 29 Nov; README decision 25). The sidebar's
  📋 Chapter Outline tab is gone; its beats are **Write ▸ Planner ▸
  Events**, shown once, as cards: tick, edit the title and the text in
  place, ↑ ↓ or drag to move, × to remove (now asked first), ✨ to ask
  Chat about that beat, click to select, and 📝 Source for the
  outline's markdown; each card also has the event's arc stage and its
  place on the arc, as the Planner's rows had. AI Generate, From Text,
  Auto-Order and Clear Plot Arc are where they were. Where the chat
  used to switch to the outline tab, Write's side panel opens at
  Planner ▸ Events. The Planner's own conversation is now called
  **🤖 Ask about the plan ▶** (section 3's D.16 (b), as recommended),
  and its 🗑 Clear shows only when that conversation is open. Nothing
  stored changed; a plan opens without being written. Counts: Planner
  8 / 0 / 2 / 5 as before, for a Novel and each kind; `outline`
  retired. The harness: 40 images of 10 screens (one new,
  planner_beats, drawn, not counted), "RESULT: no problems".
- **Round 83** (29 November): **D.18, Chat joins the side panel, and
  the separate sidebar goes** (your request of 29 Nov; README decision
  25; section 3's D.16 to D.19 (a)). On Write the side panel's tabs read
  **Planner · Feedback · Companion · Chat**; on every other screen (and
  on Write with no chapter open) the same panel stands at the right edge
  with **Chat alone**, open as the sidebar was, with Hide ✕. It is one
  chat, moved, never rebuilt: the conversation, the mode, what you typed
  and where you scrolled stay as you change screen or chapter. A reply
  while Chat is out of sight marks the tab **Chat •**. Ctrl+B and ✨ Chat
  show the panel at Chat or hide it; **Ctrl+\\ now works** (shows and
  hides the side panel, as ◧ Panel); ✨ on a beat, Ask About This, 🎤
  Interview…, Ask AI in the draft window and a spoken command all open
  the panel at Chat. The separate sidebar (its ▶ Hide bar, its tab and
  the folded ◀ C h a t strip) is gone. Where the panel is narrow, Chat's
  head says **📌 Keep** and **+ Event** (full words in the tooltip). Also
  a fix: the chat's reply for one beat (✨, then the model's beat) used to
  be undone by the next save; it is now kept. Nothing stored changed.
  Counts: the side panel's tabs 3 → 4 (agreed), Chat 8 buttons as
  before, nothing else changed. The harness: 100 images of 25 screens
  (one new, chat_panel, drawn, not counted), "RESULT: no problems".
- **Round 84** (30 November): **D.19, Review's results in the
  Companion** (your request of 29 Nov; README decision 25; section 3's
  D.16 to D.19 (b) to (d), as recommended). The Companion's third view
  is called **Results**: Review's cards first, then the Tests cards. 🔍
  Analyze ▾'s six single reports still run and are kept and rated in
  the Critique, but you stay on Write: a card shows the report under way
  (Cancel is the Critique's Stop), then its first five findings with Go
  to, Right · Not right where the Critique has them (one count, shared
  with the Critique), "and N more ▸" and **Open in the Critique ▸**. No
  model: the scan's result with Change…; a failure or a cancel: one
  sentence and Try again. A report kept for the chapter comes back,
  folded, while its text is unchanged. **Style issues panel…** and
  **Check consistency…** show their first five findings as a card, with
  **Open the full list ▸** (the Next fixes stepper, the Consistency check
  box). **Shift** held on any of these entries does what it did before;
  **Critique this chapter (all reports)** is unchanged. Nothing stored
  changed. Counts: none changed (Review 3 buttons, 22 menu items). The
  harness: 36 images of 9 screens (one new, companion_results, drawn, not
  counted), "RESULT: no problems".
- **Round 84b** (30 November): **parallel tests, and tests kept out of your
  preferences.** With `pytest-xdist` (you installed it in `venv`), the full
  suite runs on 4 workers: 3,859 passed in 4 min 4 s (12 min 39 s run one
  at a time). The first parallel run found that tests had been writing
  your real macOS app preferences (`~/Library/Preferences/com.writingaid.ChatWidget`,
  `.Timeline`, `.WindowGeometry`: the chat divider, the timeline view and
  window places; a QSettings plist ignores HOME). Window layout only: no
  project, setting in `~/.creativeos` or key. `tests/conftest.py` now gives
  each test process its own scratch folder for these; the app is
  unchanged; a full run left your preference files untouched (checked).
  Move a window or the chat divider back once if it opens out of place.
  CLAUDE.md's suite command now has `-n 4`.
- **Round 85** (30 November): **D.20, the whole side panel on every
  screen** (your request of 30 Nov: "open the companion with the chat
  window from outside the write module", meaning the whole panel).
  Beside Plot, Characters, World, Revise and the rest, the side panel
  reads **Planner · Feedback · Companion · Chat**, on the tab last used.
  It is the open chapter's own panel, moved beside the screen and back
  (never a second copy), so a Planner edit there is that chapter's and is
  saved with it, and Dismiss, Right · Not right and Keep work in place.
  A line above the tabs names the chapter last open in Write ("Chapter 2
  · The Pier") with **Change ▾** to pick another without going to Write.
  With no chapter open yet, Planner and Feedback say "Open a chapter
  here, or in Write" and the Companion shows Whole book. Go to, Read it
  aloud, Accept, Insert and Fix all take you to Write on that chapter and
  act there; Ctrl+Z takes them back. Nothing stored changed. Counts: the
  panel away from Write 1 tab → 4 (asked for), nothing else changed; the
  panel is 340 px at its narrowest there (Chat alone was 300) so the
  Planner does not scroll sideways. The harness: 104 images of 26
  screens (fifteen new, panel_away_*, drawn, not counted), "RESULT: no
  problems".
- **Round 86** (30 November): **L.1, any task on any model** (your
  request of 29 Nov: the server "can be used for any task we tell it to be
  used for"). The ten features that followed their task's model only when
  it was a trained one now follow it whatever it is (a server of its own,
  an online model, a model on this computer): the Assistant's chat (by its
  mode), long-form writing and insert here, the project summary and chat
  shortening, the Rephrase window's agent and speaker detection, a
  character's Personality and Strengthen profile, Worldbuilding's
  Strengthen, field suggestions and the world-word window, the planner and
  Feedback, Export ▸ summary, and Video Studio's text work. With every row
  on (default) each uses exactly the model it used before; **with General
  chat / lookup set, the Assistant now uses it** (that is the fix). A new
  row, **Book check & long reads**, after Critique & analysis (your answer
  (a)): (default) is the Critique's model, and with none the default model
  (your answer (b)). **A server… ▸ Also use for:** a tick per task and
  Every task, with one question naming the models it replaces. Saving
  Settings or the box is picked up without a restart. The planner's cloud
  path, which failed every time a cloud key was set, works. Nothing in a
  project changes; nothing new is stored but `model_for_book`. No count
  rises. The harness: 1,912 images of 482 screens, "RESULT: no problems".
- **Round 87** (30 November): **L.2, the server as a connection** (your
  words of 29 Nov: completions first, both routes, each model's own
  setup, drop a task only on success, failure or its time limit). The app
  now speaks your box's own `/tasks` route as well as completions
  (completions first; `/tasks` for short questions, since it takes the
  question in the address). **A server… ▸ Test** says which route the
  address speaks, lists the models and says how fast the chosen one writes
  and reads, its context size (or "not reported"), and whether it thinks
  first and can be told not to. **Models on this server** holds each
  model's setup (thinking, prompt size, time limit, tries, waits, longer
  each try, speed) and **One question at a time** (ticked). One question at
  a time goes to a server, yours ahead of background work, with Cancel in
  the status bar after 5 seconds; the time limit follows the question's
  size and the measured speed; a time-out, a dropped connection or a busy
  server is asked again (3 tries, 5 s then 30 s); a refused key opens the
  box once ("The server at 10.0.0.50 wants a key") and is not treated as
  off; short questions go with thinking off. **Checked once on your box**
  (tiny prompts): critic writes 30 tokens a second and reads 421; thinking
  off "Blue" in 0.2 s, on in 1.3 s; a `/tasks` round trip "OK" in 2.1 s.
  New in the settings file, only after a Test: `task_server_profiles`.
  Nothing in a project changes. No count rises. The harness: 1,916 images of 483 screens (one
  more, task_server_key, drawn, not counted), "RESULT: no problems".
- **Round 88** (30 November): **L.3, prompt size by the model, not the
  place** (your request of 29 Nov; README decision 23). A model's prompt
  size (compact, standard or large) now comes from the model: your choice
  in **A server… ▸ Models on this server ▸ Prompt size**, then, for a
  server you have tested, its context (under 16,000 tokens: compact) and
  the size in its name (under 40B compact, 100B and over large), then, as
  before, where it runs. The Prompt size list says what Automatic found
  ("Automatic: large, from 120b"); for your `critic` it reads "Automatic:
  standard" with "The name gives no size. Choose Large for a large model."
  **Large asks for nothing new yet** (8.3 writes the large prompts), so
  today only a small model on a server you have tested (or set to Compact)
  is sent anything different: the compact prompts. **With no setup changed,
  every prompt is the text it was** (32 features compared byte for byte
  with a fake). The book check's estimate now says what will happen with
  its model ("pieces of 350 words" or "of 1,200", "on your server").
  Nothing new is stored; nothing in a project changes; no count rises.
  The harness: 1,920 images of 484 screens (one more, task_server_size, drawn, not counted), "RESULT: no problems".
- **Round 89** (30 November): **L.7, every request fits its model** (your
  words of 29 Nov: "please make sure the requests that will be sent
  appropriately manage context (same for the local models)"). Every request
  is now counted against its model's context before it is sent: the figure
  you type in **A server… ▸ a model ▸ Context** (new), else what Test found;
  for a model on this computer, what its own files declare (Gemma 4 26B:
  262,144 tokens); for an online model, a short table. The count errs high
  (measured against Gemma 4's, Mistral's and Qwen's own tokenizers: never
  under, about a third over on prose). Too long: the chat's oldest turns are
  summarised by its own model (a faint line says so, once), the reply is
  held to what is left, and last the words asked about are read by their
  opening and close, **said on the card** ("read the first 1,500 and last
  500 of 6,100 words"); a request that still would not fit is not sent and
  you are told why in a plain sentence. A server that says "too long" gets
  one shorter request, and its Context is corrected. **Plot's chat now
  keeps every message on screen** (its shortening used to take the oldest
  off). **A request that fits is sent exactly as before** (37 features
  compared byte for byte with a fake), and **a model whose context is not
  known is sent as before**: on your box nothing changes until you type its
  Context (section 3). Nothing in a project changes; no count rises.
  The harness: 1,920 images of 484 screens, "RESULT: no problems" (the A
  server… box shows Context; no screen added). Checked once on your box: an
  invented 28-turn chat to `fast` with a Context of 6,000 went as one
  summary and one answer, and the answer still knew the names.
- **Round 90** (30 November): **L.4, a second reading.** A model's card in
  the Companion's Results view ends with the link **Ask another model ▾**
  when a second model is set up (as in Settings, a downloaded model, a
  task's server, an online model with a key; not the one that made it).
  It runs the same test on the same words with that model, at its own
  prompt size; the Tests tab's model is not changed. The two readings share
  one card, the larger model's first, the other under **Also read by
  ‹model› ▾**; a line ends "· differs: critic says anger 2/5" or "· two
  models say". **Right · Not right** on a note both made counts once for
  each model, under its own name. A second model that fails leaves the
  first card as it was, with one sentence. Both readings are kept (the
  second with two small keys, `second` and `size`); nothing in a project
  changes; no count rises. Also fixed: a card that had read only part of
  the words (L.7) showed that note in its chip, and the model's name below.
  The harness: one screen added, drawn, not counted (second_reading_novel),
  "RESULT: no problems". Checked once on your box: an invented passage,
  Emotion by `fast` then by `critic`: both lines "two models say"; with
  thinking left on, `fast` spent its answer thinking (section 3).
- **Round 91** (30 November): **L.6, before anything goes online.** A
  server's stand-in is never an online model any more (your answer (d)):
  when the box does not answer, a model on this computer stands in, or you
  get the plain result and the status bar says "Claude (online) was not
  asked in its place". **Keep this project on my own machines**, a new tick
  under the Kind in Prose Profile ▸ Project Targets: for that project no
  online model and no server outside your home network is ever asked,
  whatever a task is set to; General's model (when it is at home) or your
  local model is used instead, and the status bar says so once ("Claude is
  set for this task; this project stays on your machines, so Gemma 12B is
  used"), else the plain result. It is kept in `<project>.private.json`,
  written only when ticked. The Tests tab's Model: line and Ask another
  model ▾ follow it. On an online model, Check the book with the model…
  says "This sends all 31 chapters (about 92,000 words) to Claude, in about
  217 requests." and the editorial letter asks once first. Unticked, every
  model you chose is asked as before. No count rises; two boxes drawn, not
  counted. Nothing was sent online and the box was not called.
- **Round 92** (30 November): **S.2, before the box pieces: three
  fixes.** On your box, a reading whose allowance all went on thinking (an
  empty answer) is now asked once more with thinking off, at the same
  allowance, and you see nothing unless that fails too; where Test saw a
  model think and thinking stays on, the request asks for 2,048 more tokens
  for the thinking. A model you have not set up is asked exactly as before
  first. Checked once on the box: `fast`, a 120-token reading spent
  thinking, answered on the second ask in 1.6 s ("Mara: grief 5 / Jonah:
  concern 4"). For the tests: no test can load a real model any more (it
  fails), and a LanguageTool server a test starts is stopped when that test
  process ends, however it ends (checked with the real server: gone 0.4 s
  after its process was killed), never one your app started. Nothing
  stored; no screen changed. The two older LanguageTool servers from L.6's
  runs (68799, 69480) are still running and yours to stop.
- **Round 93** (30 November): **8.1b, the job queue.** "Check the book with
  the model…" is now a job that belongs to the app: it keeps going while you
  write, the button beside it reads **Pause** / **Resume** with a **Cancel**
  link while paused, and one line at the right of the status bar says how it
  stands on every screen ("📖 Book check · 3 of 12"). Quit part way and it
  carries on by itself two minutes after you next open the project; if the
  box stops answering it waits (trying every 5 minutes, for up to 12 hours)
  instead of reading on with another model; a refused key pauses it. It
  writes only the readiness file (as before) and a small
  `‹project›.jobs.json`; a chapter's result is kept only if the project is
  still open and the chapter's words are the ones read. Checked on the box
  with an invented three-chapter book on `fast`: quit after chapter 1 (the
  request in hand, 34 s, finished; nothing more sent); a fresh process
  carried on by itself and finished in 184 s, chapter 1 not judged again. No
  count rises; two screens drawn, not counted.
- **Round 94** (30 November): **8.3, server prompts, measured.** Gemma 4
  and the box (`critic`, `coder`, `fast`, thinking off and on) on the
  benchmark samples; the comparison is `docs/publishing/server_prompts.md`.
  The box has a context of 49,152 tokens and writes about 29 tokens a
  second. **Thinking off is better** for short answers and long reads
  alike: with it on, 9 of 21 readings came back unreadable and every long
  read spent its allowance thinking, at ten to twenty times the time. The
  box with the standard prompt did as well as or better than Gemma 4 on
  every test but two single samples (Cold read 5 of 6 against 2, Who knows
  what 21 of 25 against 13). A model set to **Large** now reads the whole
  chapter (up to 12,000 words) in the story read, the chapter's outline and
  tension by scene: on chapters whose contradiction came after 3,800 words
  it caught 4 of 4 (0 of 4 before), and the outline reached the last scene
  5 times in 6 (0 before). Nothing else changes for any other model; no
  screen changes. The online model is not measured yet (section 3).
- **Round 95** (30 November): **L.5, read once, used by all.** "Check the
  book with the model…" has one more tick, **And read it for the Tests
  tab**: after the check, the same model reads each chapter for the Tests
  tab (Who knows what, Hook and opening, and each scene's Tone, Pacing and
  tension, Setups and payoffs) as a job like the book check, skipping
  chapters it already read as they are. With no model, or the box off, a
  test then shows the stored reading first ("From an earlier reading ·
  critic, 30 Nov") above the plain result; one whose words changed says
  "From before your changes" with Read again. Gemma 4's reading of words the
  box read shares the box's card, the box's first; both are kept. The
  "From an earlier reading" block for Gemma's compact prompts was built and
  measured (box: 64 requests, 260 s; Gemma 4: worse with it on the short
  samples) and is **off** (section 3). No count rises; one screen drawn.
- **Round 96** (30 November): **P.7, reader's eye for the whole book.**
  "Check the book with the model…" has a third tick, **And read it with a
  reader's eye**: after the check, the same model reads each chapter as a
  first reader (the Companion's Reader's eye, one request a chapter) as a
  job like the book check: where a reader is hooked, where they may put the
  book down, and how the chapter leaves them. The Critique's scorecard has
  a new row, **Hooks and drop-offs** (▲2 ▼1 in each chapter's cell;
  information, never counted), and the editorial letter a section, "How a
  reader may feel, chapter by chapter", both drawn from the kept readings,
  with or without a model; the Companion's Reader's eye shows a kept
  reading ("From an earlier reading · critic, 30 Nov · Read again") instead
  of asking again, and now lists where a reader is hooked first. Works for
  the main manuscript and each novella. Measured once on the box (`fast`,
  46 s) and on Gemma 4 on four invented chapters: both put a hook on the
  planted hook and a drop-off in the planted dull stretch in 4 of 4. No
  count rises; three screens drawn.
- **Round 97** (30 November): **C.10, relationships across the book.** A
  character's page in Story ▸ Characters has **🤝 How they see ▸** after
  Who knows what: choose another character who shares a chapter, and a
  card under the button shows, with no model, the chapters both appear in,
  the lines where each names the other and the kept Who knows what lines
  where one assumes something about the other. **Read how they see each
  other** reads each shared chapter as a job (one request a chapter, on the
  Book check & long reads model; a local or online model is offered with a
  rough time, online asking first); the card then shows how each sees the
  other chapter by chapter (trust, warmth, tension, each with its words and
  Go to), where it turns, and the model's notes against your notes with
  Right · Not right. Kept per pair and chapter in the readiness file; a
  changed chapter is read again alone. Hidden in a true story. Measured
  once on the box (`fast`, 53 s) and on Gemma 4 on two invented books: the
  planted turn 2 of 2 on both, the planted contradiction of the notes 2 of
  2 on both. No count rises; two screens drawn.
- **Round 98** (30 November): **the try of V.6 and L.1 to L.3 against the
  box.** Nothing new on screen. The voice jobs ran on Voice profiling = the
  box's `fast`: a voice group named, the profiles written (3 requests, 13 s),
  the Critique's voice reading (14.8 s) and "Dialogue fits the speaker" in
  its own request; your question went between the background ones, never
  two requests at once, and the on-device model's lock was never waited on.
  Test on both box addresses; a `/tasks` number kept by one process was
  fetched by a fresh one with nothing sent twice. Three small fixes: a
  server whose port takes no connection is now "off" after one try (13.5 s;
  it was three tries and 77 s, "didn't answer within 2025 seconds"); a
  stand-in that is another server is named with its address; the `/tasks`
  address takes every model the box lists (it refused `critic` after a Test
  with `fast`). One finding for you: the box cleared a planted line where
  one character spoke exactly like another (section 3).
- **Round 99** (30 November): **dead code removed.** Nothing on screen
  changed and no feature went. Two whole files that the app could not reach
  were deleted: `src/ui/video_studio_widget.py` (the old Video Studio,
  replaced by `src/ui/video_studio/`) and `src/ai/video_generation_agent.py`
  (it could not even be imported; the new studio's scenes, "Ask AI to
  improve" and prompt refining live in `src/video_studio/ai_director.py`).
  Unused classes and functions were taken out of 19 files, 520 lines,
  among them the old `MapCanvas` (the map uses `EnhancedMapCanvas`),
  `AnnotationSidebar`, `Chapter.save_plan_to_file` (plans are saved with the
  chapter) and thin wrappers nothing called, with the imports only they
  used. Kept and asked about in section 3: the character timeline folder,
  and helpers that look like lost wiring rather than dead code.

Tests: 4,439 after round 99 (the dead-code removal took out one test, `test_video_prompt_llm_uses_the_one_list`, which read the deleted video agent's source, and one line of `tests/test_any_task_on_any_model.py`'s allowed list; checked 30 Nov on 4 workers, 4 min 39 s, first run, no failures). Before it: 4,440 after round 98 (the try against the box added 7: `tests/test_box_try.py`; no existing test changed; checked 30 Nov on 4 workers, 4 min 25 s, first run, no failures; no screen code changed, so no harness run). Before it: 4,433 after round 97 (C.10 added 34: `tests/test_relations.py`; one existing file changed by one line: `tests/test_prompt_size_by_model.py` (its list of files asking `is_local_llm` gains `src/ai/relations.py`); checked 30 Nov on 4 workers, 5 min 58 s; the first run had one failure, `tests/test_setups_payoffs.py::test_prompt_20_is_in_the_one_registry_from_its_own_module`, which expects C.18's module last in `PROMPT_MODULES`: C.10's module now goes before it, that test unchanged, and the second run passed in full). Before it: 4,399 after round 96 (P.7 added 30: `tests/test_reader_eye.py`; two existing files changed, one line each place: `tests/test_checks_by_kind.py` (the Checks row has one more check: "33 of 33 on", "32 of 33 on") and `tests/test_prompt_size_by_model.py` (its list of files asking `is_local_llm`: `src/ai/reader_eye.py` in place of `src/ui/companion_panel.py`); checked 30 Nov on 4 workers, 4 min 17 s; the first run had exactly those three failures, the second passed in full). Before it: 4,369 after round 95 (L.5 added 22: `tests/test_read_once.py`; no existing test changed; checked 30 Nov on 4 workers, 4 min 4 s, first run, no failures). Before it: 4,347 after round 94 (8.3 added 21: `tests/test_server_prompts.py`; no existing test changed; checked 30 Nov on 4 workers, 4 min 2 s, first run, no failures). Before it: 4,326 after round 93 (8.1b added 25: `tests/test_job_queue.py`; one test of `tests/test_reader_engagement.py` now says its editor has no main window, as an earlier test's main window waiting to be deleted was found among the top-level windows once the new file changed which tests share a worker (L.2's `test_hook_opening` failure was the same); checked 30 Nov on 4 workers, 4 min 13 s, no failures (and the run before it, before one last small change); on the way: a worker crash where the new file dropped its QApplication when it ran first on a worker (it now holds it), and once `tests/test_companion.py::test_model_judges_the_notes`, passing alone and in the next three runs, not 8.1b; see 8.1b's *Outcome*). Before it: 4,301 after round 92 (S.2 added 25: `tests/test_before_the_box.py`; one test of `tests/test_server_as_connection.py` now expects the second ask after an empty answer with thinking off at the same allowance, not doubled (the agreed change); `tests/conftest.py` now refuses every real model loader and watches LanguageTool servers (`tests/run_guards.py`, new); checked 30 Nov on 4 workers, 4 min 5 s, first run, no failures. The two tests L.6 saw fail now and then, and L.4's worker abort, were not reproduced in 6 group runs: see S.2's *Outcome*). Before it: 4,276 after round 91 (L.6 added 65: `tests/test_before_online.py`; `tests/test_any_task_on_any_model.py`'s silent-server tests (eleven with the parametrised ones) changed for the agreed change of behaviour, section 3 (d): they give this computer a local model, which now stands in where the online default did; checked 30 Nov on 4 workers, 4 min 12 s, first run, no failures. While working, an 18-file group on 4 workers had `tests/test_voice_profiling_model.py::test_the_notice_goes_to_the_status_bar_and_stops_when_the_window_closes` fail twice in four runs and `tests/test_manuscript_kinds.py::test_kind_menu_sets_the_kind_and_undo_puts_it_back` once; both pass alone and in the full run; not explained (see L.6's *Outcome*)). Before it: 4,211 after round 90 (L.4 added 24: `tests/test_second_reading.py`; no existing test changed; checked 30 Nov on 4 workers, 4 min 8 s, first run, no failures. While working, a group of 26 related files on 4 workers had a worker abort twice in five runs, inside `ChapterEditor.__init__` in `tests/test_review_cards.py` and `tests/test_panel_every_screen.py` with a LanguageTool server starting on another thread, also without the new file: older, not L.4; not seen in the full run). Before it: 4,187 after round 89 (L.7 added 78: `tests/test_every_request_fits.py`; no existing test changed; checked 30 Nov on 4 workers, 4 min 9 s, first run, no failures). Before it: 4,109 after round 88 (L.3 added 102: `tests/test_prompt_size_by_model.py`; no existing test changed; checked 30 Nov on 4 workers, 3 min 52 s, first run, no failures). Before it: 4,007 after round 87 (L.2 added 49: `tests/test_server_as_connection.py`; one line of `tests/test_one_model_at_a_time.py` now gives its stand-in server's answer through `model_server.chat_data`, which the server client asks instead of `chat`; checked 30 Nov on 4 workers, 4 min 4 s: 4,006 passed and 1 failed, `tests/test_hook_opening.py::test_the_scans_notes_are_counted_under_scan_and_the_link_says_where`, which passes alone and with its neighbours on 4 workers (3 runs of 3). Not L.2: its link looks for any main window among the application's top-level windows (`analysis_menu.main_window_of`), so when an earlier test on the same worker has left a main window alive the sentence it checks differs; the new file changed which tests share a worker. Not changed here). Before it: 3,958 after round 86 (L.1 added 76: `tests/test_any_task_on_any_model.py`; no existing test changed; checked 30 Nov on 4 workers, 3 min 58 s, first run, no failures). Before it: 3,882 after round 85 (D.20 added 23: `tests/test_panel_every_screen.py`; nine tests of `tests/test_chat_side_panel.py` changed for the agreed change of behaviour: beside the other screens the panel is now the chapter's whole panel on the tab last used, not Chat alone, so they look at the box and the chapter's own panel, and with no chapter open the box's own tabs are the four. Checked 30 Nov on 4 workers, 4 min 4 s, first run, no failures). Before it: 3,859 after round 84 (D.19 added 35: `tests/test_review_cards.py`; three existing tests files changed for the agreed change of behaviour: `tests/test_analysis_reports.py` (Writing hints from the menu now leaves Write showing with its card; Shift held goes to the Critique, as the test had it), `tests/test_retire_trial_screens.py` (Style issues panel… shows the card; D.6's stepper is checked with Shift held) and `tests/test_companion_views.py` (three lines: the view is called Results); and `tests/conftest.py` makes Python's collector wait while a test sets the app's style sheet. Checked 30 Nov, 12 min 27 s, 3,859 passed; then once more on the final code (a weak reference added while the first run was going): 3,859 passed again, 12 min 39 s. While working, the piece's tests with the ten files around them stopped with a segmentation fault in 9 runs of 16, always where the next file built a main window (`QApplication::setStyle`; a crash report of 28 Nov has the same place): Python's collector, running during Qt's walk over every widget, freed a widget an earlier test had left in a reference cycle. With the collector waiting during that call the group passed 6 runs of 6). Before it: 3,824 after round 83 (D.18 added 30: `tests/test_chat_side_panel.py`; four existing tests files changed: `tests/test_chat_names.py` (the folded strip and the sidebar's tab went: its tab, Ctrl+B and no-old-words tests use the new panel, and the strip's fit test measures the panel's Chat tab and Hide ✕), `tests/test_outline_in_planner.py` (two lines: four tabs; ✨ ends at Chat), `tests/test_left_off_feedback.py` (four tabs keep 4 px padding; the tab-name rule is looked for in `chat_side`) and `tests/test_next_fixes.py` (one line: four tabs, not three); checked 29 Nov, 12 min 10 s. A first run had one failure, that line of `tests/test_next_fixes.py`, which counted three side-panel tabs; it now expects the four and the second run passed in full). Before it: 3,794 after round 82 (D.17 added 28: `tests/test_outline_in_planner.py`; two existing tests changed: `tests/test_chat_names.py` no longer excepts the Planner's "🤖 AI Assistant ▶" (now "🤖 Ask about the plan ▶"), and one line of `tests/test_kind_sweep.py` expects 20 screens per kind (the outline screen retired); checked 29 Nov, 11 min 31 s, first run, no failures). Before it: 3,766 after round 81 (D.16 added 12: `tests/test_chat_names.py`; no existing test changed, none read these words; checked 29 Nov, 9 min 59 s. A first run stopped with a segmentation fault in the new test, which looked for Ctrl+B by walking `findChildren(QAction)`: after a few hundred earlier tests one of the window's actions came back as a stale wrapper (the PyQt trap in CLAUDE.md; it never happens with the file alone, and no single earlier file causes it). The test now walks the menu bar's and toolbars' actions; the 300 tests up to it passed, then the second full run passed in full). Before it: 3,754 after round 80 (D.15 added 20: `tests/test_companion_views.py`; five existing tests changed: `tests/test_left_off_feedback.py` expects the ribbon's button to say Companion, `tests/test_fit_sweep_u3b.py` gives the panel a note before its buttons are measured, and the narrow-panel checks of `tests/test_who_said_it.py`, `tests/test_whose_narration.py` and `tests/test_whose_head.py` look at the cards instead of C.1's label, now hidden; checked 29 Nov, 9 min 59 s. A first run had 3 failures, those three checks, which read the hidden label's width (640 px, never laid out); they now check the cards (widget lookup only) and the second run passed in full). Before it: 3,734 after round 79 (K.1 added 21: `tests/test_keys_in_keychain.py`; no existing test changed; checked 29 Nov, 9 min 8 s. A first run had one failure, `tests/test_harden_saving.py::test_interrupted_creativeos_settings_write_leaves_old_settings`: the test builds the settings object without its constructor, and the new save read a field only the constructor sets. Fixed in `creativeos_config.save`; the test is unchanged. The second run had 3,733 pass and one failure, `tests/test_compilation_export.py::test_the_export_menu_writes_what_it_wrote_before[kindle]`, which passes alone (3 runs out of 3). This is an older timing flake, not K.1: ebooklib stamps the EPUB's `dcterms:modified` to the second, so two exports either side of a second boundary differ by one digit (content.opf). Not changed here; the test could pass a fixed `mtime`). Before it: 3,713 pass after round 78 (G.19 added 26: `tests/test_phase_g_sweep.py`; three tests of the Tests row's fit at 1024 × 600 and 150% (`tests/test_tests_tab.py`, `tests/test_whose_head.py`, `tests/test_hook_opening.py`) now expect 🎤 Interview ▾ folded into 🎭 Character ▾ and one line; two lines of `tests/test_talk_time.py` expect "Host"; two of `tests/test_setups_payoffs.py` expect 20 of 26; one of `tests/test_kind_sweep.py` expects the hybrid's recorded counts; checked 29 Nov, 9 min 32 s; a first run had 5 failures in `tests/test_project_kind.py`, passing alone: the words filter was held from an application pytest had dropped (the new test file was the first to install it), fixed in `kind_words.install_filter`; the second run passed in full). Before it: 3,687 pass after round 77 (C.18 added 29: `tests/test_setups_payoffs.py`; one line each of `tests/test_hook_opening.py`, `tests/test_pacing_tension.py` and `tests/test_reader_engagement.py` now expects Setups and payoffs after Reader engagement in 👁 Reader ▾; checked 29 Nov, 8 min 49 s, first run, no failures). Before it: 3,658 pass after round 76 (C.17 added 27: `tests/test_reader_engagement.py`; one line each of `tests/test_hook_opening.py` and `tests/test_pacing_tension.py` now expects Reader engagement after Pacing and tension in 👁 Reader ▾; checked 29 Nov, 8 min 39 s, first run, no failures). Before it: 3,631 pass after round 75 (C.16 added 27: `tests/test_pacing_tension.py`; one line of `tests/test_hook_opening.py` now expects Pacing and tension after Hook and opening in 👁 Reader ▾; checked 29 Nov, 8 min 32 s, first run, no failures). Before it: 3,604 pass after round 74 (C.15 added 29: `tests/test_hook_opening.py`; Cold read moved into 👁 Reader ▾, so one line each of `tests/test_cold_read.py`, `tests/test_whose_head.py`, `tests/test_tone.py`, `tests/test_wants_subtext.py`, `tests/test_who_knows.py` and `tests/test_check_facts.py` (🎬 Scene ▾'s list; and `test_who_knows.py`'s separator index) and of `tests/test_cold_read.py`, `tests/test_tone.py` and `tests/test_senses.py` (📄 Passage ▾'s list), and `tests/test_whose_head.py`'s order line (👁 Reader ▾ between Scene ▾ and Interview ▾); checked 29 Nov, 8 min 25 s, first run, no failures). Before it: 3,575 pass after round 73 (C.12 added 34: `tests/test_whose_narration.py`; one line of `tests/test_tests_tab.py` now expects Whose narration? before Say it aloud in 🗣 Voice ▾; checked 29 Nov, 8 min 9 s, first run, no failures). Before it: 3,541 pass after round 72 (C.14 added 29: `tests/test_check_facts.py`; one line each of `tests/test_tone.py`, `tests/test_cold_read.py`, `tests/test_wants_subtext.py`, `tests/test_whose_head.py` and `tests/test_who_knows.py` now expects Check against the facts at the end of 🎬 Scene ▾; checked 29 Nov, 7 min 52 s, first run on the final code, no failures; an earlier run was stopped part way, with nothing failed, when a last change was made). Before it: 3,512 pass after round 71 (C.11 added 28: `tests/test_senses.py`; one line each of `tests/test_tone.py`, `tests/test_cold_read.py`, `tests/test_wants_subtext.py`, `tests/test_whose_head.py` and `tests/test_who_knows.py` now expects Senses after Tone; checked 29 Nov, 7 min 40 s, first run, no failures). Before it: 3,484 pass after round 70 (C.13 added 21: `tests/test_say_aloud.py`; one line of `tests/test_tests_tab.py` now expects Say it aloud at the end of 🗣 Voice ▾; checked 29 Nov, 7 min 37 s, first run, no failures). Before it: 3,463 pass after round 69 (C.9 added 29: `tests/test_who_knows.py`; one line each of `tests/test_tone.py`, `tests/test_cold_read.py`, `tests/test_wants_subtext.py` and `tests/test_whose_head.py` now expects "this chapter" and Who knows what at the end of 🎬 Scene ▾; checked 29 Nov, 7 min 32 s, twice, no failures: the second run after the parser learnt Cydonia's "[scene 1]"). Before it: 3,434 pass after round 68 (C.8 added 26: `tests/test_tone.py`; one line each of `tests/test_cold_read.py`, `tests/test_wants_subtext.py` and `tests/test_whose_head.py` now expects Tone first in 🎬 Scene ▾ (and 📄 Passage ▾); checked 29 Nov, 7 min 16 s, twice, no failures: the second run after a small change to how an unreadable plan is compared). Before it: 3,408 pass after round 67 (C.7 added 25: `tests/test_wants_subtext.py`; one line each of `tests/test_cold_read.py` and `tests/test_whose_head.py` now expects Wants and subtext in 🎬 Scene ▾; checked 29 Nov, 7 min 6 s, first run, no failures). Before it: 3,383 pass after round 66 (C.6 added 25: `tests/test_cold_read.py`; one line of `tests/test_whose_head.py` now expects Cold read in 🎬 Scene ▾; checked 29 Nov, 7 min 4 s, first run, no failures). Before it: 3,358 pass after round 65 (C.5 added 25: `tests/test_whose_head.py`; one test of `tests/test_tests_tab.py`, the fit at 1024 × 600 and 150%, now accepts 🎭 Character ▾ in place of Emotion and Personality when they fold; checked 29 Nov, 7 min 1 s, first run, no failures). Before it: 3,333 pass after round 64 (C.4 added 30: `tests/test_who_said_it.py`; one line of `tests/test_tests_tab.py` now expects Who said it? in 🗣 Voice ▾; checked 28 Nov, 6 min 41 s, first run, no failures). Before it: 3,303 pass after round 63 (C.3 added 34: `tests/test_emotion_critique_suggestions.py`; no existing test changed; checked 28 Nov, 6 min 37 s, first run, no failures). Before it: 3,269 pass after round 62 (C.2 added 29: `tests/test_character_interview.py`; one line of `tests/test_tests_tab.py` now expects 🎤 Interview ▾ enabled; checked 28 Nov, 6 min 30 s, first run, no failures). Before it: 3,240 pass after round 61 (C.1 added 37: `tests/test_tests_tab.py`; two tests in `tests/test_write_ribbon.py` now expect the fifth tab; checked 28 Nov, 6 min 28 s, first run, no failures). Before it: 3,203 pass after round 60 (G.18 added 22: `tests/test_callbacks.py`; checked 28 Nov, 6 min 10 s, first run, no failures). Before it: 3,181 pass after round 59 (G.17 added 25: `tests/test_readers_comments.py`; checked 28 Nov, 6 min 7 s, first run, no failures). Before it: 3,156 pass after round 58 (G.16 added 26: `tests/test_series_tools.py`; checked 28 Nov, 5 min 59 s; a first run had one failure, S.1's test expecting ▶ Add a video… right after Kind ▸ on a manuscript's right-click, where Order in the series… had been put; the entry moved after it, the test unchanged; the second run passed in full). Before it: 3,130 pass after round 57 (G.11 added 20: `tests/test_title_variants.py`; two existing tests' lists of the Article package's documents now start with Headline; checked 28 Nov, 5 min 52 s, first run, no failures). Before it: 3,110 pass after round 56 (G.10 added 31: `tests/test_right_of_reply.py`; G.9's and G.7's private-marker tests now plant requests for comment too; checked 28 Nov, 5 min 51 s, first run, no failures). Before it: 3,079 pass after round 55 (G.9 added 28: `tests/test_quote_ledger.py`; checked 28 Nov, 5 min 51 s, first run, no failures). Before it: 3,051 pass after round 54 (G.8 added 30: `tests/test_transcript_import.py`; checked 28 Nov, 5 min 50 s; a first run had one failure, `tests/test_next_fixes.py`'s count of Style checks' switches, which counted the new hidden entry; it is now tickable only when shown, the test unchanged; the second run passed in full). Before it: 3,021 pass after round 53 (G.7 added 18: `tests/test_guest_sheet.py`; checked 28 Nov, 5 min 42 s, first run, no failures). Before it: 3,003 pass after round 52 (G.5 added 20: `tests/test_pacing_map.py`; checked 28 Nov, 5 min 42 s, first run, no failures). Before it: 2,983 pass after round 51 (G.4 added 18: `tests/test_prompter_captions.py`; checked 28 Nov, 5 min 42 s; a first run had one failure, `tests/test_companion.py::test_session_state_round_trip`, an older timing flake: the test fails whenever the clock passes a whole second between its two `mark_opened` calls (the session key holds the second), reproduced with a fake clock; not changed here; the second run passed in full). Before it: 2,965 pass after round 50 (G.6 added 27: `tests/test_talk_time.py`; checked 28 Nov, 5 min 44 s, first run, no failures). Before it: 2,938 pass after round 49 (G.3 added 17: `tests/test_script_columns.py`; checked 28 Nov, 5 min 44 s, first run, no failures). Before it: 2,921 pass after round 48 (G.14 added 19: `tests/test_adaptation.py`; checked 28 Nov, 5 min 36 s; a first run found one failure, `test_sources_list`'s guard that model code never reads the sources list: G.14's source-link carrying moved out of `src/ai`, then the second run passed in full). Before it: 2,902 pass after round 47 (G.12 added 18: `tests/test_one_canon.py`; checked 28 Nov, 5 min 43 s, first run, no failures). Before it: 2,884 pass after round 46 (G.13 added 16: `tests/test_voice_per_format.py`; checked 28 Nov, 5 min 46 s, first run, no failures). Before it: 2,868 pass after round 45 (G.15 added 18: `tests/test_release_calendar.py`; checked 28 Nov, 5 min 35 s, first run, no failures). Before it: 2,850 pass after round 44 (G.2 added 17: `tests/test_adapted_from.py`; checked 28 Nov, 5 min 21 s, first run, no failures). Before it: 2,833 pass after round 43b (the fix for M.2's crash added 1; checked twice in a row 28 Nov, 5 min 18 s; no fatal error). Before it: 2,832 pass after round 43 (M.2 added 17: `tests/test_checks_scored_from_answers.py`; checked 28 Nov, 5 min 28 s; a first run stopped with a fatal error part way, not seen in the two runs since; the second found a double count in the final sweep's Fix all, fixed). Before it: 2,815 pass after round 42 (M.1 added 19: `tests/test_one_model_at_a_time.py`; checked 28 Nov, 5 min 18 s, first run). Before it: 2,796 after round 41 (S.1 added 43: `tests/test_small_changes_s1.py`; the crash fix before it, in `tests/test_store_notice.py`; checked 28 Nov, 5 min 17 s; a first full run found one older test expecting Journalism's reports without Lede & Kicker, fixed). Before it: 2,752 after round 40, 2,727 after round 39.

- **Tried 27 November:** you tried U.3b, D.11, 7.4, the tension follow-ups
  with your chosen model and V.4's addendum: all pass (noted under each in
  section 1; the boxes are yours to tick).

What is waiting for you (updated 30 November, after round 93):

- **The build that needs no server is complete.** Steps 1 to 24 of the
  README's [What is left to build](README.md#what-is-left-to-build-no-server-needed)
  are built, the last being K.1 (keys in the keychain, round 79). Of the
  six L pieces listed after it (L.1, L.2, L.3, L.7, L.4, L.6), built with
  a fake server, **all six are built (rounds 86 to 91)**, and S.2 (three
  fixes before the box pieces, round 92).
- **What remains to build needs the remote server:** 8.1b is built (round
  93); **P.7** (the reader's eye for the whole book), **8.3** (server
  prompts), **C.10** (relationships across the book) (8.3, L.5, P.7 and
  C.10 are built: rounds 94 to 97), and **V.6's try** with the real Qwen server (V.6's
  Outcome, "What to try with the real Qwen server").
- **Still yours:** **try** what is built (section 1; the newest groups are
  F.1 to F.15's, V.6's, phase G's, the character tests', G.19's,
  K.1's, D.15's, D.16's, D.17's, D.18's, D.19's, D.20's, L.1's, L.2's, L.3's, L.7's and L.4's), **answer** section 3's open questions (the newest: G.19's,
  K.1's, D.15's, D.16's, D.17's, D.18's, D.19's, D.20's, L.1's, L.2's, L.3's, L.7's and L.4's), the **model tries
  in the app** (8.2, 9.3's model tier, V.3's names, F.11's and F.12's
  Draft in my voice, F.8's Claims report, V.6's server), and **commit**
  rounds 1 to 40 and on, to round 95 (the commit lines at the end of
  section 1). Then, with the box on: 8.3, L.5, P.7, C.10, and V.6's try
  (8.1b's group in section 1 is new).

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
- [ ] With a model (one model at a time: a script waits for it, M.1): rewrite the same few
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
- [ ] **The real model trial, one model at a time** (since M.1 a
      measurement script and the app take turns with the on-device model
      by themselves; it crashed the app once when two programs used it at
      a time): with a model set up,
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
- [ ] With a model (a batch run waits for the model, M.1): the proofreading pass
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

**A kind for each manuscript (G.1, round 40)**
- [ ] In a Novel project with a novella, right-click the novella in the
      tree ▸ **Kind ▸**: "Same as the project (Novel)" is ticked. Choose
      Podcast: the status bar says "“…” is now a Podcast. Its text is
      unchanged." with **Undo**. Hover its row: "Season — … episode(s)" and
      "Podcast: its own kind"; the main manuscript's row still says
      "Main manuscript — … chapter(s)".
- [ ] Open the season: Write says Episodes, the bottom bar shows minutes,
      `[B-ROLL: …]` and `HOST:` are drawn as cues and speakers, ✓ Checks ▾ ▸
      Style checks has the ear checks ticked. Open the novel again: all as
      before (Chapters, no minutes, brackets plain). Switch back and forth
      a few times: the open chapter and its place are kept.
- [ ] With the season open, Revise ▸ Prose Profile: Kind still says Novel
      (the project's), a line says the season is a Podcast, and "Words
      (Podcast)" lists Episode · Season · Main feed. Change a check in
      Checks: open the novel again: its checks are as they were.
- [ ] ＋ New novella…: the name box has a list beside the name, Novel
      chosen. Choose Video series: the new one opens as a video series.
- [ ] Choose "Same as the project" on the season: it is a Novel again and
      its cues are plain brackets; choose Podcast again: they come back.
      Nothing in the text changed.
- [ ] Revise ▸ Critique with the season chosen: the scorecard and the
      series page speak of episodes and minutes; with the novel chosen, as
      before.
- [ ] Save, close and reopen the project: each manuscript keeps its kind.
      A project you have not given any manuscript a kind opens, looks and
      saves as before (no new file beside it).
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens
      hybrid_write_novel hybrid_write_podcast hybrid_kind_menu
      hybrid_profile_podcast hybrid_new_novella` ends "RESULT: no
      problems".

**Small changes from your answers (S.1, round 41)**
- [ ] Training Studio ▸ Add data ▸ the corpus library: one **🎯 Smart
      Pick…**, beside Check missing PD only (the bottom row no longer has
      one); it opens Smart Pick as before. Fold "▸ Download log", tick an
      entry and Download: the log opens for it. Fold it while it runs: it
      stays folded and the bars still move.
- [ ] Video Studio: open the slide editor, a group's editor, the slide
      preview, a group's preview, a scene's Voiceover and its hops; and
      Training Studio ▸ Add data. No button is coloured in them now; Enter
      still presses the one it pressed (↑, 🎤 Record, ⏮ Prev, ⏸ Pause,
      📥 Import…, + Add, Cancel).
- [ ] Write a line with "At last he said" in it: no comma flag. Write
      "She was un peu sauvage that night.": no misspelling. "She was un
      peu wild.": "un" and "peu" are still underlined.
- [ ] Dismiss a readiness check that has no ✓ Checks ▾ switch (Reader's
      pull, Point-of-view slips …) as Not a problem until it is toned down:
      the line offers **Switch it off**; click it and its findings leave the
      card, and it is unticked in Revise ▸ Prose Profile ▸ Checks.
- [ ] In the tree, right-click a manuscript (the main one, then a novella)
      ▸ **▶ Add a video…** after Kind ▸: the video becomes a card in the
      Studio (All chapters). Right-click again: **▶ Video ▸** with Open
      “…” in the Studio and Add another video….
- [ ] A chapter with two videos ▸ ▶ Video ▸ 🎞 Arrange, transitions and
      voice-over…: under the list, **Keep each video's own sound** is
      ticked. Export MP4… with a voice-over: the videos' sound plays under
      it, quieter. Untick and export again: the pictures and the voice-over
      only, as before.
- [ ] In a Journalism project (or a true story), Story ▸ People: a
      person's picture has Upload but no Generate. Untick "A true story" in
      a podcast: Generate is back.
- [ ] Journalism or Editorial series: Revise ▸ Critique ▸ Detailed
      critique ▸ Reports to run has **Lede & Kicker**, unticked. Tick it and
      run: The lede and The kicker, every finding marked as a measure.
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens write
      tt_library vs_chapter_deck checks_critique_journalism` ends "RESULT:
      no problems".

**One model at a time (M.1, round 42)**
- [ ] With the app open and an on-device model set up, use Rephrase (or
      the chat) once, so the model is loaded. In a terminal, run
      `venv/bin/python scripts/score_claims.py --model --no-wait`: it
      stops at once with "The on-device model is in use by the app
      (process …). Not waiting (--no-wait)…".
- [ ] The same without `--no-wait`: it prints once that it is waiting for
      the app. Leave the app alone for a minute: the app lets go of its
      model and the script carries on ("The on-device model is free:
      carrying on.").
- [ ] While that script runs, use Rephrase in the app: the status bar
      says "The model is busy with a measurement. This will start when it
      ends." with **Cancel**; the window still moves and types. Press
      Cancel: the line goes and Rephrase says it was cancelled. Try again
      and let the script finish: Rephrase then runs by itself.
- [ ] With a model on a server (Settings ▸ Per-Task Models ▸ A server…)
      for a task, use that task while a script holds the on-device model:
      it runs at once, no waiting.

**Checks scored from your answers (M.2, round 43)** (run the safety
check from 0.3 first: answers are counted in each project's readiness
file, under the key 4.3 already uses)
- [ ] In a Novel, open Revise ▸ Prose Profile ▸ Checks ▸ Change… before
      answering anything: the list looks as before (no lines under the
      boxes).
- [ ] In a Novel, answer a few flags on the next-fix card (Accept, Not a
      problem) and fix a spelling from the editor's hover card or
      right-click (Replace with). Each now counts: under the check's box in
      Checks a small line says "too few answers yet (3)" (and, where it
      was measured, "· 8 of 9 on the samples"). From 20 answers it says
      "right 17 of 20 in your novels".
- [ ] Accept a fix on the card, then press Ctrl+Z: the count goes back
      (the line under the box loses one).
- [ ] With a flag on the card, change its words by hand in the editor
      (type over "very"): that counts once as right.
- [ ] In a Podcast or Video series (or a podcast season of a Novel
      project, G.1), the same answers count for "your scripts", apart from
      the novel's; in Editorial series or Journalism, "your articles".
- [ ] In a Podcast, the next-fix card's status line offers "Try “Hard to
      say” on this episode? … Try it · No thanks". Try it ticks it in
      ✓ Checks ▾ › Style checks; its flags say "on trial: right 3 of 5 so
      far". (At 20 answers: four in five right offers "Keep it as a full
      check"; fewer and it switches itself off, with **Keep it on**.)
- [ ] Revise ▸ Critique ▸ Hook & Retention on a podcast episode: each
      measure and issue has small **Right** · **Not right** links; with a
      model, so has each of the model's notes ("The model: no hook …"),
      and the report names the model and how many of its notes you have
      answered. Click one: the line says "you said right" and the status
      line gives the figure. The model's notes stay notes until that model
      has 20 answers at four in five.
- [ ] The same on the Claims report's "The model: may need a source"
      lines (a true story, with a model).
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens
      scored_profile_podcast scored_hook_podcast scored_card_podcast`
      ends "RESULT: no problems".

**Adapted from (G.2, round 44)** (run the safety check from 0.3 first:
links are kept in each project's `kind.json`; best tried on a copy of a
project with a novel and a podcast or video season, G.1)
- [ ] In a Novel with no season of another kind, right-click a chapter in
      the tree: the menu is as before (no Adapted from).
- [ ] Give a season its own kind (its row's right-click ▸ Kind ▸ Podcast).
      Right-click one of its episodes ▸ **Adapted from ▸**: the novel is
      listed (“📖 … · Novel”) with its chapters. Tick one: the status bar
      says "“Low Tide” is adapted from “The Pier” (…)." with **Undo**; try
      Undo, then tick it again.
- [ ] Hover over the episode in the tree: "Adapted from Chapter 2 “The
      Pier” (…)". Hover over the chapter: "Adapted as Episode 1 of The
      Fall (“Low Tide”)"; its right-click ▸ **Adapted as ▸** opens the
      episode.
- [ ] Change a sentence in that chapter and save. Open the episode: the
      Companion's Next fixes says "“The Pier” (…) changed since this
      episode was written · Show what changed · Mark as reviewed", and so
      does the episode's hover in the tree. Undo the change exactly (same
      words) and save: the note goes.
- [ ] Change it again, save, then **Show what changed**: the chapter's
      Drafts window opens with the saved copy from when you linked it,
      what changed marked (struck through: gone; green: added), beside
      the current text. Its buttons (Set as Active Draft, Delete …) say it
      is not a draft and change nothing.
- [ ] **Mark as reviewed**: the note goes (and stays gone until the
      chapter changes again).
- [ ] Revise ▸ Critique, the season chosen in Path to publish: the What's
      next line carries the same note with its two links; click a cell in
      the Status column: the menu has **Adapted from ▸** too.
- [ ] Move the chapter to another manuscript (drag, or Move to ▸), rename
      it, reorder it: the episode stays linked.
- [ ] Delete the episode (or the chapter): the Delete question says "…
      is adapted from it: the link goes; that chapter is kept." Answer No:
      nothing changes. Answer Yes: only the link goes; the other part is
      untouched.
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens
      adapted_menu_podcast adapted_card_podcast adapted_series_podcast
      adapted_compare` ends "RESULT: no problems".

**One release calendar (G.15, round 45)** (nothing new is stored: the
dates, statuses and links are the series page's; best tried on a copy of
a project with a novel and a podcast or video season, G.1)
- [ ] In a project with one manuscript (or with the status columns off,
      as a Novel's are until "Show status, length, video and date"),
      Revise ▸ Critique looks as before: no "Show:" line.
- [ ] In a project with a season, choose the season in Path to publish
      (its columns are on): above What's next, "Show: **This season** ·
      Everything, by date".
- [ ] Click **Everything, by date**: the grid gives way to one table of
      every part of every manuscript, dated ones first by date, the
      undated after in the tree's order. Each title is in its own words
      ("Chapter 2 “The Pier”", "Episode 1 “Low Tide”"); In says which
      manuscript ("The Fall · Podcast"); length is minutes for an episode
      or video, words for a chapter. What's next names the first part,
      by date, not yet at the next status, "… across the project".
- [ ] Click a part's Publish date and type "3 December 2026": the row
      moves to its place. Click **This season**: the same date is in the
      series page's Publish date column. Change it there, then back to
      Everything, by date: it moved again.
- [ ] Click a Status cell: the series page's menu (Planned, From its
      stage, Recorded or Filed, Published, Stage ▸, Adapted from ▸).
      Click a Link cell: the link menu.
- [ ] Click a part's title: Write opens on it, switching manuscripts if
      it is in another.
- [ ] With an episode adapted from a chapter (G.2): an **Adapted** column
      says "from “The Pier” (…)" on the episode and "as “Low Tide” (…)"
      on the chapter.
- [ ] **Export: CSV…** and open the file in a spreadsheet: one row per
      part, in the calendar's order. **Calendar (.ics)…** and open it in
      Calendar (or import it): one all-day event per dated part, named
      "Low Tide (The Fall)", nothing else in it.
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens
      calendar_choice_podcast calendar_everything
      calendar_everything_novel` ends "RESULT: no problems".

**A voice for each format (G.13, round 46)** (nothing is stored unless
you choose a speaker; best tried on a copy of a project with a novel and a
podcast or video season, G.1)
- [ ] In a Novel project (either of your two), Revise ▸ Prose Profile
      looks as before: no Your voice row. Rephrase a passage: the
      console's prompt has no "This is the author's" line.
- [ ] In a project with a podcast season: Revise ▸ Prose Profile ▸
      **Your voice** shows **Spoken · Podcast** with the season open
      (**Written · Novel** with the novel open). The line under it says
      which manuscripts it is used for and what it was read from. Choose
      the other one in the list: the line changes; nothing is saved.
- [ ] With an episode open, select a passage ▸ Improve ▸ Suggestions:
      when they arrive, the status line says "In your spoken voice."
      Rephrase says the same. With a chapter of the novel open: "In your
      written voice."
- [ ] Publish ▸ the podcast package ▸ **Draft in my voice** on an
      episode: the status line ends "In your spoken voice."; the novel's
      Blurb drafts "In your written voice.".
- [ ] Revise ▸ Critique the season with a model: the Voice section
      starts with "In your spoken voice." (and the model's reading of
      what is said, made again once for a season that had one).
- [ ] A season with only a line or two: its voice line says "Too little
      said in your spoken voice yet (… words), so your written voice (the
      project's) is used.", and the actions say the same.
- [ ] In a script with HOST: and GUEST: lines, **Read for** appears
      beside the voice; choose **Host**: the line is read from the host's
      lines only and the actions say "In your spoken voice (Host).".
      Choose **Every speaker** again: back as it was (`kind.json` loses
      `"voice_speaker"`).
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens
      hybrid_profile_voice hybrid_profile_podcast prose_profile
      kinds_podcast_prose_profile` ends "RESULT: no problems".

**One canon across formats (G.12, round 47)** (best tried on a copy of a
project with a novel and a podcast or video season, G.1, with an episode
marked Adapted from a chapter, G.2; nothing is stored until you answer)
- [ ] In a Novel project (either of your two), Revise ▸ Critique: a
      chapter's row looks as before, with no Across formats block.
- [ ] In the copy, change a number in the episode that is adapted from
      a chapter ("three ships" in the chapter, "four ships" in the
      episode). Check readiness, click the episode's row: under
      Continuity, **Scene › Across formats** says "“…” (…) says “three
      ships”; this episode says “four ships” (a number)". **Open “…”**
      opens the chapter in Write at the words.
- [ ] Check the book with your model (the novel first, then the season):
      a fact the episode tells differently from the novel ("blue eyes"
      against "grey") is a note marked *the model*, "In “…” (…): …",
      and Continuity's line says "Also read against N facts from the
      project's other formats". Click **Not right**: the note goes and
      is listed under "You answered these" with **take that back**.
- [ ] Give a novel chapter that reveals something a publish date in
      March, and an episode that mentions it a date in January (the
      series page's Publish date). The episode's row says "Gives away
      “…” (…, out … March) on … January". **Not a spoiler** hides it;
      **Fix** selects the sentence in Write. Before any dates are set the
      block says what it needs.
- [ ] Whole manuscript row ▸ Show the style sheet: **From the project's
      other formats** lists the season's facts.
- [ ] Optional: `venv/bin/python scripts/measure_misses.py --cross-only`
      (add `--model` to include your model; never alongside the tests)
      writes `miss_rates_cross.md`.
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens
      canon_notes_podcast canon_spoiler_podcast canon_sheet_novel
      critique` ends "RESULT: no problems".

**Start an adaptation (G.14, round 48)** (best tried on a copy of a
project; nothing is made until you pick an entry)
- [ ] In a Novel project, right-click a chapter in the tree: **Adapt into
      ▸** sits after Move to ▸ and holds **＋ New manuscript…** (and the
      project's novellas, if any). Close the menu: nothing changed.
- [ ] In the copy, Adapt into ▸ ＋ New manuscript…: name it, choose
      **Podcast**, OK. A new season appears in the tree holding episode 1,
      titled as the chapter, empty, and it opens. The status bar says what
      was made. The side panel's outline lists the chapter's scenes, each
      with its length, the people in it and its key lines; the first line
      gives the target length (set one in Prose Profile ▸ Length to see it).
- [ ] The episode's hover in the tree says "Adapted from Chapter … (…)";
      the chapter itself is unchanged (its words, its Drafts).
- [ ] Choose two chapters (Ctrl-click) and Adapt into ▸ the season: one
      new episode, titled "First to Second", with both chapters' scenes.
- [ ] In the **Start an adaptation** window, **Draft it** (a model set up;
      try Settings ▸ Per-Task Models ▸ **Adaptation drafts**, or leave it at
      (default) for your Writing model). Sections arrive one by one; the
      result is a script with `##` headings, `HOST:` labels and cues, says
      which model drafted it and which voice, and lists what the model could
      not place. Check it against the chapter: no new facts.
- [ ] **Stop** part way: what was drafted stays. **Accept**: the draft is
      in the episode; Ctrl+Z in Write takes it out. Type in an empty
      adapted episode, then Accept a draft: it is not put over your words
      (it goes to the clipboard, the window says so).
- [ ] **Discard** ▸ Keep it, empty: the episode stays with its outline.
      Discard ▸ Remove it: the episode goes; the chapter is untouched.
- [ ] In a journalism copy with sources linked in an article, adapt it and
      Accept a draft: links whose words survive come across; the others are
      listed.
- [ ] Revise ▸ Critique the new episode after writing some of it: the
      Scene outline's "Planned, not found in the draft" lists the source
      scenes not yet told.
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens
      adapt_menu_novel adapt_menu_single adapt_window_podcast
      adapt_draft_podcast adapt_write_podcast` ends "RESULT: no problems".

**The two-column script and the shot list (G.3, round 49)** (nothing is
stored; best tried on a Video series copy with a few cues)
- [ ] In a Video series script, Ctrl+Shift+K (or the Insert tab's 📝
      arrow ▸ 🎬 Cue or speaker): the cues now include **On-screen text**
      and **Graphic**; pick one, type its words: `[TEXT: Pier 9]` is drawn
      quietly like the others and the minutes do not change.
- [ ] Same menu ▸ **Two columns…**: what is said on the left, what is
      shown on the right, the time down the side; each cue sits beside
      the line it is in or comes just before. Headings are bold rows.
- [ ] Click a row: Write selects that line (and its cues) in the script.
      Type something in the script: the window catches up a moment later.
- [ ] **Copy**, then paste into a spreadsheet: three columns (time, said,
      shown). **Export…** as Word and as a web page: both open as a table.
- [ ] A script with no cues: Two columns shows Time and Said only and
      says there are no cues yet.
- [ ] Publish ▸ Publishing ▸ 📦 Video package ▸ **Shot list** (one video,
      and the whole series): cues grouped by kind, each "☐ time  what
      (section)"; notes are left out.
- [ ] Export ▸ Export Script: the save box's second type, **Word, also
      the shot list**: the file ends with a Shot list section. Plain
      "Word" is as before.
- [ ] In a Podcast: the 🎬 menu is as before (no On-screen text, Graphic
      or Two columns); 📦 Podcast package ▸ **Sound sheet** lists music,
      sound and ad breaks with times.
- [ ] In a Novel, `[TEXT: x]` typed in a chapter stays plain text, and the
      menus have nothing new.
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens
      columns_video_series columns_no_cues cues_menu_video_series
      package_video_shots package_podcast_sounds` ends "RESULT: no
      problems".

**Talk time and breaks (G.6, round 50)** (best tried on a Podcast copy
whose script has two or three speakers)
- [ ] In a Podcast script, Ctrl+Shift+K (or the Insert tab's 📝 arrow ▸
      🎬 Cue or speaker): **Who speaks…** under Speaker. It opens a window:
      each speaker's time and share in this episode, then across the
      season; words before the first label are "Not labelled".
- [ ] Type in the script (add a line for the guest): the window catches
      up a moment later.
- [ ] **Note when one voice has over** ▸ 60%: if the host has more, a
      quiet line says so (no flag anywhere). Back to **Off**: the line
      goes.
- [ ] Add `[AD BREAK 60s]` and `[AD BREAK: sponsor, 1:30]` (or pick
      **Break** in the menu and type `interval, 30s`): Write's bar says
      "… min + 3 min of breaks"; the spoken minutes are the same as before;
      the cue list's times after each break move on by its length.
- [ ] Publish ▸ Publishing ▸ 📦 Podcast package ▸ **Speakers**: each
      voice's "speaks for m:ss (n% of the talk)". **Sound sheet**: the
      breaks with their lengths. A fresh **Show notes** (empty it and
      Fill in from the script): "In this episode" lists the breaks at
      their times; no talk time there.
- [ ] A Video series with two speakers has Who speaks… too; one with a
      single narrator does not. A Novel's menus have nothing new, and
      `[BREAK: x]` in a chapter stays plain text.
- [ ] Optional: `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen
      venv/bin/python scripts/screen_harness.py --out /tmp/screens
      talk_podcast talk_video_series cues_menu_talk_podcast
      talk_write_podcast package_podcast_speakers` ends "RESULT: no
      problems".

**Teleprompter and captions (G.4, round 51)** (best tried on a copy of a
Video series or a Podcast whose script has two speakers and an ad break)
- [ ] Export ▸ **Export Script** (or Export Transcript for a Podcast): the
      save box lists Word, then the types it had, then **Teleprompter**,
      **Teleprompter, with [pause]**, **Teleprompter, full screen in a
      browser** and **Captions, estimated times** (.srt and .vtt).
- [ ] Save as **Teleprompter (*.txt)** and open it: only what is said, in
      short lines, a blank line between paragraphs, HOST or WALT on their
      own line when the voice changes; no cue, no heading. Then **with
      [pause]**: "[pause]" where the breaks, music and sounds are.
- [ ] Save the **full screen** web page, open it in a browser, go full
      screen (Ctrl+Cmd+F on a Mac): big light words on black; the **Show
      [pause]** tick at the top shows the pauses.
- [ ] On a true-story Podcast with a person's **Say it as** filled in:
      the teleprompter shows the name as you wrote it there; the captions
      keep the spelling.
- [ ] Save **Captions (*.srt)** and load it with the video or audio in a
      player (VLC, or YouTube Studio's subtitles ▸ upload "with timing"):
      the lines appear in order, two at most; after `[AD BREAK: sponsor,
      1:30]` the times jump by 1:30. Change the pace (Prose Profile ▸
      Length) and export again: the times follow.
- [ ] A Novel's Export menu still says Export Publisher Ready and writes
      what it did.

**The pacing map (G.5, round 52)** (best tried on a copy of a Video
series with a few B-roll cues and one long stretch of talk, and of a
Podcast with two voices)
- [ ] Revise ▸ Critique ▸ Detailed critique: tick **Hook & Retention**,
      Run Critique on one video. In the **Hook and retention** tab, under
      **Pacing, in minutes**: "The pacing map, 0:00 to …", a strip across
      the width with a coloured mark at each cue, the long stretch in
      orange, the times under it, a short key.
- [ ] Below the strip: "1 min 2 s with nothing new on screen, from 0:18:
      “…”" with **↗**: click it and Write opens at that place. The line
      says it is a measure (6 of 8 on the marked scripts) and has
      **Right** · **Not right**.
- [ ] "Along the video (N marks):" lists each cue with its time; an
      `[AD BREAK: sponsor, 1:30]` shows as "1:07–2:37 Ad break: sponsor
      (1 min 30 s)", and every mark after it is 1:30 later, as in the Cue
      list.
- [ ] A video with no cues at all: one line, "No visual cues in this
      video: …", not one per stretch.
- [ ] On a Podcast: the marks are each change of voice (HOST, then WALT)
      and each music or sound cue; a stretch of one voice over 3 min is a
      line ("… with the same voice and no music or sound, from …").
- [ ] Prose Profile ▸ Length ▸ Change…: a **Pacing map** row (45 s for a
      video, 180 s for a podcast). Set 30 s, run the report again: more
      lines. **Reset** puts it back. Only a changed limit is saved (the
      safety check says "pacing map: a finding after 30 s …").
- [ ] Save the critique and Load it: the strip is drawn again.
- [ ] A Novel's Critique and Prose Profile are as before: no Hook &
      Retention box, no Length row.
- [ ] Optional: `venv/bin/python scripts/score_hook_checks.py` ends its
      table with the pacing map's line (75%, 6 of 8), and
      `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python
      scripts/screen_harness.py --out /tmp/screens pacing_map_video_series
      pacing_map_podcast pacing_map_no_cues runtime_profile_podcast` ends
      "RESULT: no problems".

**The guest sheet (G.7, round 53)** (best tried on a copy of a Podcast
whose episode has a HOST and a guest who is on Story ▸ Characters or
People)
- [ ] Publish ▸ Publishing ▸ 📦 Podcast package, an episode in the list,
      then **Guest sheet** in the document list: the guest who speaks in
      the episode is there, with "My guest today is …" and a line from
      their page, questions from the episode's plan (its scenes), "Where
      can people find you?", and [bracketed] prompts where something is
      missing. Their talk time is under the name.
- [ ] Tick a question; drag another to the top; right-click one ▸ Add a
      follow-up and type it; type a line under **Avoid**. Choose another
      document and come back, or close the app and open it again: all of
      it is as you left it.
- [ ] **Guests ▾**: tick a second person; they are added, filled in.
      Untick the first after changing their questions: it asks first;
      More ▾ › Earlier versions has the sheet as it was.
- [ ] With your model set up: **✍ Draft questions**. New questions with
      follow-ups replace the app's; yours and the ticked ones stay at the
      top; the status says the model drafted them. Read them before you
      use them. On a true story, give the person a Role and a source with
      notes: nothing of those is in the questions' wording (the model was
      not told).
- [ ] Put the cursor in the episode in Write, then **Insert into
      script**: `HOST: …` lines at the cursor, follow-ups as `[NOTE:
      Follow-up: …]`, nothing of yours replaced; Ctrl+Z in Write takes
      them out in one go.
- [ ] More ▾ › **Copy the sheet**, and **Export this document…** as Word
      and as Markdown: both read well for the recording. **Export the
      whole package…** has no guest sheet in it.
- [ ] A Video series' Video package has a Guest sheet too (after Pinned
      comment). A Novel's package is as before (four documents).

**Bring in a transcript (G.8, round 54)** (best tried on a copy of a
Podcast; a caption file from YouTube or a recording service, or one the
app wrote with Export Transcript ▸ Captions)
- [ ] In Write, right-click the season in the tree: **＋ New episode from
      a transcript…** is just above ＋ New season…. Choose an .srt file.
      The preview shows the file's words and length "by its own times",
      the title (its file name), each speaker with their turns and words,
      and **Times: A heading every 5 minutes**.
- [ ] A speaker whose label is a character's name (or HOST) is already
      matched; "Speaker 1" says **Leave as written**. Pick **Host** for
      it, and **New person…** for another (type their name). The first
      lines below follow each change.
- [ ] **Cancel**: nothing is made, no one is added to Characters.
- [ ] Again, then **Bring it in**: a new episode at the end opens in
      Write with `HOST: …` lines, `## 0:01`-style headings every few
      minutes and any `[MUSIC]` as a cue; your other episodes are as they
      were. The series page (Critique ▸ Path to publish) shows it
      **Recorded**; the new person is on the Characters tab. Ctrl+Z in
      Write empties it, and Redo puts it back.
- [ ] 🎬 Cue or speaker ▸ **Who speaks…** shows each voice's talk time;
      the Podcast package's Speakers, Show notes and Timestamps fill in
      from it.
- [ ] ✓ Checks ▾ ▸ Style checks: with Too long for one breath ticked, the
      transcript shows no ear flags; **Check this transcript for the ear
      too** (under the ear switches) turns them on for it. On another
      episode the entry is not there.
- [ ] Try a plain-text transcript with `[00:12:03]` times and "Name:"
      labels, and a Word one with bold labels; and a file that is not a
      transcript (rename a photo to .srt): one sentence says why and
      nothing is made.
- [ ] A Novel's tree has no such entry (nor a hybrid novel's main
      manuscript; its podcast season has it).

**The quote ledger and the fact-check sheet (G.9, round 55)** (best tried
on a copy of a Journalism or Editorial series project with a few quotes
and a source or two)
- [ ] Revise ▸ Critique with **Claims** ticked, Run Critique, open the
      **Claims** tab: under its heading, **View: Claims · Quotes**. Click
      **Quotes**.
- [ ] Every quotation in the manuscript is listed, with ↗ (goes to it in
      Write), "Part 2: … · Said by: Ana Ruiz (People) · Source: …, on the
      record, 12 Nov 2026". A title or a scare quote in quotation marks
      ("the so-called “efficiency review”") is not listed; a `>` block
      quotation is.
- [ ] The ones with **No source linked** come first, under **Look at
      these first**. Link a source to a word of one's sentence in Write
      (highlight, right-click ▸ 🔗 Source), come back and click Quotes
      again: it has moved to the rest.
- [ ] Give a real person on People a source that is **off the record**,
      and quote them by name: their quotation says **Names someone whose
      source is off the record** and comes first. A quote from "a council
      employee" with that source does not.
- [ ] Click **Checked against the recording or notes** on one, and
      **Approved by the speaker** on another: the one chosen turns bold,
      the count at the end follows, and both are still set after closing
      and reopening the project. **Unchecked** takes it back.
- [ ] Quote the same person twice with slightly different words in two
      parts: each says "Also in Part …, worded differently."
- [ ] **Export the fact-check sheet…** (or Export the claims list… and
      choose a Fact-check sheet type): Word, web page and CSV each open,
      one row per claim and quotation in order, with the source's public
      details or "none". No source's "how to reach it", notes or
      off-the-record name, and nothing from People, is in it. The
      Markdown claims list is as before.
- [ ] A Novel (not ticked "A true story") has no Claims tab and so no
      quotes; its dialogue is never listed.

**Right of reply and corrections (G.10, round 56)** (best tried on a copy
of a Journalism or Editorial series project with an allegation against a
named person on People)
- [ ] Story ▸ People ▸ a person: in the **Real person** group, **Asked for
      comment** reads "Not asked yet." Click **＋ Asked for comment**: a
      request dated today. Fill in How, About and the Answer; choose
      **Replied** and an "on" date appears. **Remove** asks first.
- [ ] Revise ▸ Critique with **Claims** ticked, Run Critique, open the
      **Claims** tab: **View: Claims · Quotes · Right of reply**. Click
      **Right of reply**: each allegation against a named person, **Not
      asked** first, then **Asked** with "asked 12 Nov, no reply" (or
      declined, or replied). How you reached them is not shown.
- [ ] Tick **Say so in the article** on the person's request (no reply
      yet, or declined), come back and click Right of reply: "For the
      article: “… did not reply to a request for comment.”" and **Insert
      after this sentence**. Click it: the part opens in Write with the
      sentence after the allegation; Ctrl+Z takes it out. Once in, it
      reads "In the article: …".
- [ ] On the series page (Critique, Progress columns) set an article's
      Status to **Published**. Publish ▸ Publishing ▸ 📦 Article package,
      that part: the list now has **Corrections**. Fill in the date, What
      was wrong and What it says now; **＋ Add a correction** adds another
      at the end. Another part, not published, has no Corrections.
- [ ] Export ▸ Export Article for that part (Markdown, web page, Word):
      **Corrections** at the end, newest first. The series page's Status
      reads "Published · ✎ 2". An article with none exports as before;
      the article's own text is never changed by the app.
- [ ] Export the article and the fact-check sheet: no "how", "about" or
      date of a request is in either.
- [ ] A Novel (not ticked "A true story") shows Characters as before and
      has no Claims tab; nothing above appears.

**Title variants and fit to length (G.11, round 57)** (best tried on a
copy of a Journalism project, then a Podcast or Video series with a target
length)
- [ ] Publish ▸ Publishing ▸ 📦 Article package, one article: the list
      starts with **Headline**, showing "1. <its title>" and a prompt.
      Type two more headlines, one a line. Under the buttons, **Which to
      use**: each with its length ("… of about 60 characters", "(16 over)"
      when long) and what the text delivers ("In the opening: …", "Only
      later: … (paragraph 6)", "Not in the text: …"); a headline promising
      "seven" things in an article with five headings says so.
- [ ] Click **Use this** on the second: the ✓ moves. Export ▸ Export
      Article: the second headline is printed; the article's title in the
      tree is unchanged. Click **Use as the title** on one: the part is
      renamed (the status bar's Undo puts it back).
- [ ] **Standfirst**: click **＋ Another standfirst**, write a second
      paragraph, **Use this** on it, and export: only that standfirst is
      printed. An article you never touched exports exactly as before.
- [ ] On a Video series: **Title options** and **Thumbnail text** show the
      same lines ("… of about 5 words" for the thumbnail). With your model
      set up (Settings ▸ Per-Task Models ▸ Critique), **Ask the model
      whether the video delivers each**: each answer under its title as
      "The model (…), a note: …", with **Right** · **Not right** on a "no".
- [ ] Revise ▸ Prose Profile ▸ Length ▸ Change…: set **Each episode** to
      end below an episode's length. Back in the Podcast package, that
      episode: "**Length**: about … min, … over your target … **Where to
      cut ▾**". Open it: the sections with their words and minutes, the
      longest marked. **Tighten in Improve ↗**: the episode opens in Write
      and the Improve window opens on that section. Close it: nothing has
      changed.
- [ ] A Novel's Submission package is as before: no Headline, no lines
      under the buttons.

**Series tools (G.16, round 58)** (best tried on a copy of one of your
Novel projects with novellas; take a checkpoint first)
- [ ] Open the copy without doing anything new: the Critique, Write's
      Details and the package look exactly as before (no Previously, no
      From the earlier books line), and no `kind.json` appears beside the
      project.
- [ ] In Write, right-click the main manuscript in the tree: **Order in
      the series…** sits after Kind ▸ and ▶ Add a video…. Open it: your manuscripts, all
      ticked. Put them in reading order (drag, or Move up / Move down),
      untick any that is not part of the series, and **Save**. The status
      bar names the order. Tick only one and Save: it says two are needed.
- [ ] Open a chapter of the second book. Details ▸ Where you left off ends
      with **From the earlier books ▸**. Click it: who was last seen where,
      the facts the style sheet holds about them, your open subplots and
      tensions, story memory and the earlier books' facts, each saying
      where it came from. (The style sheet fills in as the Critique reads
      chapters with a model; with none read yet it says so.) Click again
      to fold it. A chapter of the first book shows nothing.
- [ ] Publish ▸ Publishing ▸ 📦 Submission package, the second book in the
      manuscript list: the document list ends with **Previously**. It
      fills in with every chapter of the earlier book in order, each with
      its plan's summary, the model's stored outline, or its scenes. With
      your model set up, **✍ Draft in my voice**: a page of prose, the
      status line saying it is the model's draft; **More ▾ › Earlier
      versions** has the filled-in one. Choose the first book: Previously
      is gone from the list.
- [ ] Revise ▸ Critique, the second book, **Check readiness** with your
      model: a chapter that tells a fact differently from the first book
      gets **Scene › Across the books** under Continuity (a note, not
      counted), with Open … to the earlier chapter and Right · Not right.
      The first book is never read against the second.
- [ ] Back in Order in the series…, **No order**: everything above goes
      back to how it was (the later books' story checks read again once
      at the next model check).
- [ ] On a Podcast copy with two seasons: the same in its words ("From the
      earlier seasons", "Episode 1 …" in Previously).

**Readers' comments (G.17, round 59)** (best tried on a copy of one of
your Novel projects; take a checkpoint first)
- [ ] Open the copy without doing anything new: the Feedback tab is as
      before but for a small **Import Readers' Comments…** link at its
      foot; no Readers heading, and no `readers.json` beside the project.
- [ ] Send a chapter to a beta reader as Word (Draft ▸ 📄 Chapter ▾ ▸
      Export to Word…, or the whole book from File ▸ Export Chapter /
      Book…), or open one already returned. In Word, add two comments and
      a few tracked changes (a word cut, a word replaced, a sentence
      added). Save it.
- [ ] **File ▸ Import Readers' Comments…**, pick it: the preview names the
      readers with their counts, how many were placed on their words, on
      their chapter only or not placed, and the tracked changes as
      suggestions. **Cancel**: nothing has changed (no `readers.json`).
- [ ] Again, **Import**: the chapter's text is exactly as it was. The side
      panel opens on Feedback: **Readers (N)** lists the open chapter's
      notes with the reader's name; **Go to** selects the words a comment
      is on.
- [ ] **Go through them on the fix card**: the Companion's Next fixes
      card shows one suggestion, the sentence as it is and as the reader
      would have it. **✓ Accept**: it goes in (Ctrl+Z takes it back).
      **Decline** on the next: the text stays. Both show on the note in
      Readers ("accepted", "declined") with **Bring back**.
- [ ] Import the same file again: the preview says it was brought in
      before and there is nothing new; Import is greyed.
- [ ] With two readers: choose one in the filter, **Dismiss <name>'s
      notes…**: it asks first; Cancel keeps them. Yes hides them; **Undo**
      (or "N dismissed · Bring them back") shows them again.
- [ ] A list of notes: a `.txt` or `.md` with lines like "Chapter 2: the
      middle drags", "p. 41: who is this?", "“burned the letter” — why?"
      and "From: Ana" at the top. The preview's **Whose notes** starts as
      Ana; the notes land on their chapter, their page's chapter or their
      quoted words; the rest are listed for the whole manuscript.
- [ ] On a Podcast or Video series copy: the same in its words
      ("Episode 2: …" places on episode 2; "listed for the whole
      season").

**Callbacks (G.18, round 60)** (best tried on a copy of a Podcast or Video
series project with a few episodes; take a checkpoint first)
- [ ] Open the copy and the first episode: Details ▸ Where you left off is
      as before (no Said before line). Open the third: the section ends
      with **Said before ▸**.
- [ ] Click it: the earlier episodes that name the same people, places
      or topics, each with its date (from the series page) and the
      sentence. A later episode is never listed. Click **Open**: that
      episode opens in Write with the sentence selected.
- [ ] Back on the third episode, put the cursor where you would call back,
      and **Insert a callback**: "[callback: Episode 1, …]" appears at the
      cursor and nothing else changes; Ctrl+Z takes it out.
- [ ] Type "Next week, the ferry timetable." in the first episode. On the
      second, Said before lists it under **Promises not yet returned to**;
      write a line about the ferry timetable in the second, and on the
      third it shows as returned to.
- [ ] With your model set up (Settings, the Critique's model): **Ask the
      model for the promises left open**. Its promises show as "The model
      (name), a note", each with **Right** · **Not right**; answer a few.
      Revise ▸ Prose Profile ▸ Checks ▸ Change… lists "The model's open
      promises (name)" under "Also scored from your answers".
- [ ] Type a link for the first episode on the series page (Revise ▸
      Critique, the Link cell). Publish ▸ Publishing ▸ the package, the
      third episode, **Show notes** (a video: **Description**), opened for
      the first time: **Mentioned** lists the first episode with its link.
- [ ] A Novel with novellas: nothing new until the books are in order
      (Order in the series…); then a chapter of the second book shows
      Said before under From the earlier books.

**The Tests tab (C.1, round 61)** (best tried on a copy of a Novel with
a few characters and some dialogue; the model steps need a model set up)
- [ ] Write: the tab names read **Home · Review · Insert · Draft · Tests**,
      then Details. Click **Tests**: 🎭 Emotion, 🧠 Personality, 🗣 Voice ▾,
      🎤 Interview ▾ (greyed: "Built in C.2"), and on the right **Model:**
      with ⇄ Change…. Hover each: its name, then what it reads.
- [ ] Highlight a passage where a character feels something and press
      **🎭 Emotion**. Details opens on **Tests**: one line per character
      with the emotion, the words, **Go to** (selects them; the text does
      not change), and the card's heading names who read it (**Scan** with
      no model, or the model's short name).
- [ ] Put the cursor in a paragraph with nothing highlighted and press
      **🧠 Personality**: the card says "the paragraph at the cursor".
      With no model it lays out your notes on each character and their
      lines' measures; with one, the traits the words show, whether they
      fit your notes, and anything out of character with **Right** · **Not
      right**.
- [ ] **🗣 Voice ▾ ▸ Lines out of voice** on a stretch of dialogue: the
      lines that don't sound like their speaker, each with Go to (a scan
      with no model, named as one).
- [ ] **🗣 Voice ▾ ▸ Test an emotion ▸** a character ▸ **fear** (or **A
      situation…** and type one). With no model: "needs a model", their
      notes, six of their lines and Change…. With one: three lines marked
      as the model's, **Sounds like them** · **Doesn't**, **Copy**, **Keep**.
      Keep, then open Story ▸ Characters ▸ that character: the lines are at
      the end of their Notes, headed as the model's. Nothing else changed.
- [ ] **⇄ Change…**: your settings' model first, then the models already
      downloaded (Cydonia, and Skyfall once you download it from Settings ▸
      Local Models) and any task servers. Pick one: the Model line names it
      for this session. **Use for Character tasks** saves it as your
      Character model (Settings ▸ Per-Task Models ▸ Character generation).
- [ ] With a model: run Emotion, close the chapter and open it again: the
      reading comes back under Tests. Type a word inside the passage: the
      card says "The text has changed since this was read."
- [ ] While a test runs, press another: "One test at a time". Press
      **Cancel** on the running card: it goes, and its answer never shows.
- [ ] Run a test while a measurement script holds the on-device model:
      the card says it is waiting, and the test starts when the script
      ends.
- [ ] A Journalism project (or a ticked true story): the Tests tab hides
      the character buttons and says why.
- [ ] Settings ▸ Local Models: **Skyfall 31B v4.2 - MLX [Creative]** is in
      the list (about 18 GB; 32 GB of memory).

**The character interview (C.2, round 62)** (best tried on a copy of a
Novel whose style sheet has facts, Critique ▸ the story check; the answers
need a model)
- [ ] Write ▸ Tests ▸ **🎤 Interview ▾**: it is no longer greyed and lists
      your characters, those in the highlight first. Pick one: the AI
      Assistant opens in **Interview** mode with them, and its lines say
      "Answers are the model's guess at how they would speak. They are not
      the story."
- [ ] Story ▸ Characters ▸ a character: **🎤 Interview…** at the foot of
      the page does the same. In the Assistant, Mode ▸ **Interview** with
      nobody chosen says "Choose who to interview" with each name as a
      link.
- [ ] With no model: "An interview needs a model: choose one in Settings ▸
      Character, or Change… here.", your notes and six of their lines. Ask
      something: the same line; nothing is kept (🗂 Kept ▾ does not appear).
- [ ] With a model: click a starting question. The answer is headed with
      their name and "(Cydonia 24B's guess)". Ask "OOC: why did you say
      that?": the model answers out of character and quotes what it used.
- [ ] **As they are at the end of ▾**: choose an early part and ask about
      something that happens later: they should not know it (the prompt
      holds no later fact; 👁 Preview shows exactly what the model is
      given).
- [ ] Ask something whose answer could clash with the style sheet (an
      age, a place, a name): a clash shows "⚠ this goes against: …" under
      the answer.
- [ ] **Save to their page** under an answer, then look at the
      character's Notes: the answer is at the end, headed "[From an
      interview, <date>, <model>: “<question>”]". No other field changed.
      **Copy** puts the answer on the clipboard.
- [ ] 📌 Remember and + Arc event are hidden while in Interview, and back
      in the other modes.
- [ ] **🗂 Kept ▾**: the interview is there; Reopen continues it, Delete…
      asks first.
- [ ] While an answer is coming, Cancel drops it; with a measurement
      script holding the on-device model it says "Waiting for the
      on-device model…".
- [ ] **⇄ Change…** in the interview and on the Tests tab are the same
      choice: change one, both Model lines follow.
- [ ] A Journalism project (or a ticked true story): no 🎤 Interview on the
      Tests row or a character's page.

**Emotion in the Critique and in Suggestions (C.3, round 63)** (best tried
on a copy of a Novel with characters on Story ▸ Characters and a chapter
with two or more scenes; the model parts need a model)
- [ ] Revise ▸ Critique ▸ Detailed critique ▸ Reports to run: **Emotion** is
      there, after the others, **unticked**. Press **All**: it stays
      unticked; your other reports are as before.
- [ ] Tick Emotion, close the project, open it again: still ticked. Open
      your other project: unticked there. **None** unticks it.
- [ ] Ticked, Run Critique on one chapter with no model: an **Emotion** tab
      says "A scan: a model reads this better", gives each character's
      feeling per scene with the words that suggest it, and lists feelings
      the narration names under "Told, not shown (a scan's notes)", each
      with Right · Not right.
- [ ] With a model (the Character model if you set one, else the
      Critique's): the tab shows **The arc**, a strip of the scenes per
      character (the chapter plan's point of view first) and the list
      under it; click ↗ beside a quote: the words are selected in Write.
- [ ] Under it, **What <model> noticed**: each note's quote and why. Answer
      a few with Right · Not right: the report says how many of that
      model's notes are answered; nothing counts as an issue until 20, four
      in five right.
- [ ] Click the scorecard's **Whole manuscript** row: **Emotion across the
      book** lists each character's arc per chapter (marked *scan* where no
      model has read the chapter); the number opens that chapter's row.
- [ ] Highlight a passage where a character's feeling is named ("she felt
      afraid") and open ✨ Improve this ▸ 💡 Suggestions… with a model: the
      status line says "Reading what the characters feel here…", then "They
      keep what the characters feel"; a **Suggestion 4 · show the feeling**
      appears, its Why starting "Mara's fear is named, not shown."
- [ ] Run Write ▸ Tests ▸ 🎭 Emotion on a passage first, then Suggestions
      on the same words: "(the Tests tab's reading)", with no extra wait.
- [ ] A suggestion that reads as a different feeling shows "⚠ This rewrite
      … changes Mara's fear to calm." (a note; Accept still works).
- [ ] A Journalism project (or a ticked true story): no Emotion box, and
      Suggestions add nothing about feelings.

**Who said it? (C.4, round 64)** (best tried on a copy of a Novel whose
characters are on Story ▸ Characters and speak with tags, "…," Mara said;
the model part needs a model)
- [ ] Put the cursor in a scene with dialogue (nothing highlighted) and
      choose Write ▸ Tests ▸ 🗣 Voice ▾ ▸ **Who said it?**. Details opens on
      Tests: the card says which scene it read ("scene 2 from “…”").
- [ ] With no model: "By their measures alone (sentence length,
      contractions, questions, formal words), the scan told who was
      speaking in … lines; chance is …". Each line shows the chosen and the
      tagged speaker with ✓ or ✗; a line with no tag says "no answer key".
      Click **Go to** on a line: it is selected in the text, nothing
      changes.
- [ ] A speaker with fewer than five tagged lines elsewhere in the
      manuscript is named under "Left out". A scene with one speaker, or
      fewer than five tagged lines, says "Who said it? needs two speakers
      with tagged lines here."
- [ ] Press **Try it yourself**: the names are hidden; pick a speaker for
      each line from its **Who? ▾** menu, then **Show the answers**. A
      card headed **You** gives your score, with the scan's (and a model's,
      if one read the same words) beside it.
- [ ] Close the chapter and open it again: your score and the scan's are
      gone (nothing is kept). Run it again and press **Keep the score**:
      after reopening, the kept card is back.
- [ ] With a model: the card is headed with its name, says "unsure" where
      it could not tell (counted as wrong) and gives a short reason per
      line. Where two speakers are mistaken for each other three times or
      more, "… sound alike here" has Right · Not right.
- [ ] Hover over **Who said it?** in the menu: the tooltip gives the scan's
      figure on the marked passages.
- [ ] A Journalism project (or a ticked true story): no Voice ▾, so no Who
      said it?.

**Whose head? (C.5, round 65)** (best tried on a copy of a Novel whose
chapter plan sets the point of view, Story ▸ Plot or the chapter's plan;
the model part needs a model)
- [ ] Write ▸ Tests has a new button, **🎬 Scene ▾**, after 🗣 Voice ▾.
      Put the cursor in a scene (nothing highlighted) and choose **🎬 Scene
      ▾ ▸ Whose head?**. Details opens on Tests: the card says which scene
      it read and "planned: Mara · this scene: Mara, then Jonah in
      paragraph 4, …".
- [ ] With no model: "Paragraphs: 1 Mara · 2 ? · 3 Mara · 4 Jonah, slip
      · …" ("?" where the narration names only someone else); each likely
      slip ("¶4 into Jonah's head: “Jonah wondered” Go to") with **Right ·
      Not right · Meant**. Go to selects the words; nothing changes. The
      card ends "A scan: a model reads this better" with its figure.
- [ ] A scene told in the first person: "first person: told from inside
      one head", and no slips from the scan.
- [ ] A chapter with no point of view in its plan, and no model: "Set
      this chapter's point of view in its plan, or use a model.", with the
      thought and feeling verbs it found when they are on more than one
      character.
- [ ] With a model: the card is headed with its name, the strip comes
      from the model, each slip says what it tells us that the point of
      view could not know, and **Meant** counts as "you meant it". A
      scene told by an all-knowing narrator says "told by an all-knowing
      narrator: slips are not counted" and lists its notes.
- [ ] Run the book check (with a model) on a chapter, then Whose head? on
      it without changing the words: the card says "From the book check"
      and appears at once (no wait, no model loaded).
- [ ] The Companion's "Head-hop?" note under the cursor still appears as
      before (its rule moved, unchanged).
- [ ] At 1024 × 600 with Details open (or at 150%), 🎭 Emotion and
      🧠 Personality fold into one **🎭 Character ▾** menu so the row stays
      on one line; widen the window and they come back.
- [ ] A Journalism project (or a ticked true story): no 🎬 Scene ▾.

**Cold read (C.6, round 66)** (best tried on a copy of a Novel whose
chapter plan has Locations, a Timeline position and planned events, and on
a copy of an article; the model part needs a model)
- [ ] Put the cursor in a scene (nothing highlighted) and choose **🎬 Scene
      ▾ ▸ Cold read**. Details opens on Tests: the card says which scene it
      read.
- [ ] With no model: each thing the scan thinks a first reader trips on,
      with Go to and **Right · Not right**: **New name** (someone named for
      the first time in the manuscript with nothing near to say who they
      are), **Who is it?** (a "he" or "she" with two people of it just
      before, or a pronoun before anyone is named), **No place or time**
      (only when the words begin a scene or the chapter). Go to selects the
      words; nothing changes. A name already used in an earlier chapter is
      not called new.
- [ ] **Copy for a reader**, then paste into an email: the words as they
      are (cues kept in a script) and six questions under them. Nothing is
      sent and nothing is kept.
- [ ] With a model: the card says "given nothing but these words"; each
      person with who the model takes them to be beside your notes ("not in
      your characters" for someone with no page); Where and When beside your
      plan; Next with "a first reader sees this coming" when it matches an
      event your plan has later in the chapter (Right · Not right); where it
      got lost, with Go to; Read on.
- [ ] A Journalism or Editorial series project (or a ticked true story):
      the character buttons stay hidden; **📄 Passage ▾ ▸ Cold read** runs,
      in the kind's words ("in the series"); in a true story When also shows
      your timeline's dates for this part.
- [ ] A Podcast: the card says "a first listener".
- [ ] At 1024 × 600 with Details open in a Journalism project, the row
      still shows 📄 Passage ▾, the line saying why, "Model: …" and Change….

**Wants and subtext (C.7, round 67)** (best tried on a copy of a Novel
whose characters have a Want on their page; the model part needs a model)
- [ ] Put the cursor in a conversation (nothing highlighted) and choose
      **🎬 Scene ▾ ▸ Wants and subtext** (between Whose head? and Cold
      read). Details opens on Tests: the card says "the exchange at the
      cursor", and a short line of action between two lines is read with
      them. Highlight some lines instead: it reads just those.
- [ ] With no model (the card is headed **Your notes**): each speaker with
      their share of the words and their goal from their page; under them
      the questions that get no answer in the next line, the changes of
      subject and the lines that trail off, each with Go to. It ends "What
      the text shows; a model reads what they want." Nothing is kept.
- [ ] With the cursor in a paragraph of narration with no dialogue near:
      the card says it is not an exchange, never empty.
- [ ] With a model: one line per speaker ("… wants … · says … · leaves
      unsaid … · deflects · doesn't get it") with Right · Not right; where
      the gap shows, with Go to; "this goes beside their goal: …" when what
      they want here is not the goal on their page; the turn, with Go to;
      and in a plain exchange "Everyone says what they want here: no
      subtext". Go to selects the words; nothing changes.
- [ ] A Journalism project (or a ticked true story): no Wants and subtext.

**Tone (C.8, round 68)** (best tried on a copy of a Novel with a Tone in a
chapter's plan; the model part needs a model)
- [ ] Highlight a few paragraphs (or put the cursor in a scene) and choose
      **🎬 Scene ▾ ▸ Tone** (first in the menu). Details opens on Tests: the
      card says what it read. Its tooltip says it reads the passage's mood,
      not what the characters feel (that is Emotion).
- [ ] With no model (headed **Scan**): the likeliest tone and the words
      that suggest it, each with Go to and Right · Not right, no strength;
      a Rhythm line (average sentence length, short sentences in a row,
      dashes and ellipses); "How strong it is, where it turns and what
      pulls against it: a model reads this." Nothing is kept.
- [ ] Your plan: with a Tone in the chapter's plan that differs (say
      "lighthearted" on a gloomy scene), "Reads as …; your plan says
      lighthearted" with Right · Not right; with "dark and brooding" on an
      ominous scene, "Your plan says dark and brooding: alike."; with an
      empty Tone field, the link "Set a tone in the chapter's plan to
      compare." opens the Planner (nothing is written to the plan).
- [ ] With a model: the tone and its strength (and a second), what sets
      it (words, rhythm or image) with Go to, a strip of the paragraphs
      showing where it turns, each turn with Right · Not right, and what
      pulls against it. Go to selects the words; nothing changes.
- [ ] Run Emotion on the same highlight first (with a model), then Tone:
      the Tone card adds a grey line "Mara feels calm; the passage reads
      ominous". It has no Right · Not right (information only).
- [ ] A Journalism project (or a ticked true story): **📄 Passage ▾** holds
      Tone and Cold read; Tone reads the article, and the plan line says
      the kind's word ("the article's plan").

**Who knows what (C.9, round 69)** (best tried on a copy of a Novel whose
chapters the book check has read with a model, so the style sheet has facts;
the model part needs a model)
- [ ] Open a chapter and choose **🎬 Scene ▾ ▸ Who knows what**, below the
      line "this chapter". Details opens on Tests: "Reads the whole chapter,
      whatever is highlighted." Its tooltip gives the scan's figure.
- [ ] With no model: each character in the chapter, with **May know (was
      there)**, **Wasn't there** (with who was there), **Your notes** (your
      story-memory lines naming them). Only facts from this chapter and the
      ones before appear, never a later chapter's.
- [ ] Where someone speaks of a fact from a scene they weren't in, **Speaks
      of it** with Go to and "Was Mara told?", Right · Not right · **Meant**.
      Press **＋ Note who knows…** beside it, keep the line ("Mara was told
      about the letter by Jonah"), and run it again: it no longer asks. The
      line is in the Companion's Story memory; nothing else changed.
- [ ] In a project the book check has never read with a model: "The facts
      come from the book check with a model; your notes are below.", your
      notes and ＋ Note who knows….
- [ ] With a model: per character **Knows · Doesn't know · Assumes** with
      Go to; a false belief "a false belief: the reader knows otherwise
      (chapter 2)"; assumptions about another character on their own line;
      **Too soon** as the model's note with Right · Not right · Meant; what
      the reader knows that they don't, under the characters. Add a story
      memory line and look again: "The facts or your notes have changed
      since this was read."
- [ ] Story ▸ Characters, a character's page: **🔎 Who knows what ▸** after
      🎤 Interview…: the open chapter, or another chapter that names them;
      Write opens on it with the card.
- [ ] Interview a character (C.2) at a chapter after a scene they weren't
      in: they no longer know what came out there, unless a story-memory
      line says they were told.
- [ ] A Journalism project (or a ticked true story): no Who knows what, and
      no button on a character's page.

**Say it aloud (C.13, round 70)** (no model needed; best tried on a copy of
a Novel with dialogue, and on a podcast or video script)
- [ ] Highlight a scene with dialogue (or put the cursor in one) and choose
      **🗣 Voice ▾ ▸ Say it aloud** (last in the menu). Details opens on
      Tests at once, headed Scan: "Reads the spoken lines only: N lines, N
      words, about N s aloud at 150 words a minute."
- [ ] A long spoken line (25 words or more with no full stop) is listed
      under its speaker with **Out of breath**, Go to, and how long it
      takes to say; a tongue-twister shows **Hard to say** with Go to on
      the words. Narration is not listed.
- [ ] Click **☐ Read the narration too (for an audiobook)**: the card is
      read again with every paragraph, and narration that trips is listed
      under **Narration**. Run it again: the tick is remembered (until you
      close the app).
- [ ] The card ends with the longest stretch without a breath (with Go to),
      **Lines that trip, per speaker** ("Mara 1 of 3 lines · …"), and
      **🔊 Read it aloud**, which selects the words and starts Read Aloud.
- [ ] Press **Right** or **Not right** on a finding: it says "you said …",
      and the check's figure in Revise ▸ Prose Profile ▸ Checks ▸ Change…
      counts it, as fixing (or "Not a problem" on) its mark on the page
      would.
- [ ] In a podcast or video script: the card reads the words as heard
      (speaker labels, cues and headings left out), each line under its
      speaker label, timed at your pace; it lists what ✓ Checks ▾ ▸ Style
      checks ▸ For the ear would mark with all five ticked. Your ticks and
      the page's marks are unchanged afterwards.
- [ ] A Journalism project (or a ticked true story): **🗣 Say it aloud** is a
      button beside 📄 Passage ▾, and reads every paragraph of the article.

**Senses (C.11, round 71)** (no model needed; best tried on a copy of a
Novel, and on an article)
- [ ] Highlight a scene (or put the cursor in one) and choose **🎬 Scene ▾ ▸
      Senses** (second, after Tone). Details opens on Tests at once, headed
      Scan: "Counts the narration's sentences (N), the dialogue left out",
      then a bar for each of sight, sound, touch, smell and taste ("2 of 7
      sentences, 1 sentence in 4").
- [ ] Under the bars: "Never used here: smell, taste." (or that every sense
      is used); a strip of the paragraphs ("1 sight, touch · 2 none · 3
      sound, smell"); and each sense's words with **Go to**, which selects
      the word and changes nothing.
- [ ] A word inside dialogue ("Can you smell the rain?") is not counted.
- [ ] Click **Compare with the whole manuscript**: each bar gains "1
      sentence in 9 across the manuscript", and a line says how many
      sentences and chapters it read, "worked out now and not kept". In a
      novella it compares with the novella; in another kind it says the
      kind's word.
- [ ] There is no Right · Not right on the card: it is information, and a
      scene with one sense is not a mistake. Nothing appears in the Critique
      or the readiness checks, and nothing is kept: close the app, open it
      again, and nothing of it is in the project.
- [ ] With a model set up (Change…), run it again: the card is headed with
      the model's name and lists **Figures of speech, not counted** ("a
      cold stare"), taken out of the bars. Still nothing is kept.
- [ ] A Journalism project (or a ticked true story): **📄 Passage ▾** holds
      Tone, **Senses** and Cold read.

**Check against the facts (C.14, round 72)** (no model needed for the first
items; best tried on a copy of a Novel the book check has read with a model,
so the style sheet has facts)
- [ ] Give a character a Physical description on their page (Story ▸
      Characters), for example "green eyes, red hair, thirty-four years
      old". In a later chapter write a sentence that names them with "grey
      eyes", highlight it and choose **🎬 Scene ▾ ▸ Check against the
      facts** (last, after Who knows what). Details opens on Tests, headed
      Scan: "Against N facts from the chapters before this one and the page
      of …", then **Differs from their page**: "Mara's eyes: “grey” here;
      their page says green eyes." with Go to, Right · Not right · Meant.
- [ ] The same colour ("green eyes"), or a near one (grey hair beside a
      page's white), gives no note.
- [ ] A sentence that names something the style sheet recorded earlier ("the
      grey mare") is listed under **Touches a fact: check it**, beside the
      fact and its own words. **Go to** on the fact's words opens the
      chapter it came from and selects them. A fact from this chapter or a
      later one never appears.
- [ ] In a project the book check has never read with a model: "No facts
      are recorded yet …", and the page check only.
- [ ] With a model set up (Change…), run the book check on the chapter
      (Revise ▸ Critique) and then the test without changing the text: the
      card says "From the book check (…), with no new reading", and no model
      runs. Change a word and run it again: the model reads it.
- [ ] The model's card: **Goes against** with the passage's words and the
      fact (Right · Not right · Meant), and **This passage establishes**;
      open the style sheet (Critique ▸ Show the style sheet): nothing new
      was written there. Close and reopen the chapter: the model's card is
      kept; the scan's is not.
- [ ] A Journalism project (or a ticked true story): it is not offered.

**Whose narration? (C.12, round 73)** (no model needed; best tried on a copy
of a Novel told by two or more point-of-view characters)
- [ ] In a project where no chapter's plan names a point of view (or only one
      character's does), open **🗣 Voice ▾**: **Whose narration?** (between
      Who said it? and Say it aloud) is greyed, and hovering it says "needs
      two narrators, each with a chapter whose plan names its point of view,
      and 1,500 words of narration or more between that narrator's chapters".
- [ ] Set the point of view in the plans of chapters told by two characters
      (the chapter's plan, Point of view). Open 🗣 Voice ▾ again: the line is
      offered; its tooltip gives the scan's figure (20 of 48; chance 17).
- [ ] Put the cursor in a scene and choose it. Details opens on Tests, headed
      Scan: **This passage** (the scene at the cursor): "reads most like
      Jonah's chapters; this is Mara's chapter ✗" (or ✓), then **The
      manuscript**: "By their measured telling alone (…), the scan told who
      was telling it in 5 of 8 passages; chance is 4 in 8.", who was taken
      for whom, and eight passages, the dialogue and the names shown as [N],
      each "— Mara's chapter ✓" or "reads like Jonah; Mara's chapter ✗".
- [ ] Run it twice without changing the text: the same eight passages.
- [ ] **Go to** on a passage from this chapter selects it; on one from
      another chapter it opens that chapter and selects it. Nothing in the
      text changes.
- [ ] **Try it yourself**: the passages in full with the names hidden, a
      **Who? ▾** menu on each; pick, then **Show the answers**: a card headed
      You with your score beside the scan's. Nothing is kept until **Keep the
      score**; then it comes back when the chapter is reopened.
- [ ] Two narrators who read alike (taken for each other in three passages
      or more, or measured the same): "Mara's and Jonah's chapters read
      alike", with Right · Not right.
- [ ] With a model (Change…): the card is headed with its name; the figure,
      This passage, a short reason per passage (not on an on-device model),
      and the scan's figure beneath. Close and reopen the chapter: the model's
      card is kept; the scan's is not.
- [ ] A Journalism project (or a ticked true story): it is not offered.

**Hook and opening, and 👁 Reader ▾ (C.15, round 74)** (no model needed; best
tried on a copy of a Novel, then a Podcast)
- [ ] Write ▸ Tests: **👁 Reader ▾** is after 🎬 Scene ▾. It holds **Cold read**
      (no longer in 🎬 Scene ▾) and **Hook and opening**. Cold read works as
      before.
- [ ] Open a chapter that is not the first, put the cursor anywhere and choose
      **Hook and opening**. Details opens on Tests, headed Scan: "the opening
      (the first 300 words)", **First sentence**, **Something happens** (how
      many words in), and the sentences before it that **look back**, each with
      Go to and Right · Not right. Nothing in the text changes.
- [ ] Highlight a paragraph and run it again: the card reads the highlight.
      Highlight the chapter's last paragraph: with a model, the card has an
      **Ending** line.
- [ ] **Open Opening pages** opens Revise ▸ Critique on the Opening pages row
      (once readiness has been checked).
- [ ] With a model (Change…): **Hook** (Go to, and its kind), **Promises**,
      **Pull** (of 5, the Reader's pull scale), **Waiting**; a pull of 2 or
      less, or "nothing here catches a first reader", has Right · Not right.
      Close and reopen the chapter: the model's card is kept; the scan's is
      not.
- [ ] After Check readiness with a model, run it on the first chapter's
      opening: the card says "From the book check" with its answer and no new
      reading; **Ask … about these lines** reads them with the model.
- [ ] A Podcast or Video series: the card reads "the opening (the first 30
      seconds)" and gives **The first hook** in seconds; the link is **Open the
      Hook report**; no "chapter" in its words.
- [ ] A Journalism project (or a ticked true story): the row shows 🗣 Say it
      aloud, 📄 Passage ▾ (Tone, Senses), 👁 Reader ▾ (Cold read, Hook and
      opening). At 1024 × 600 with Details open it is one row.
- [ ] At 1024 × 600 with Details open (or at 150%), a Novel's row: Emotion and
      Personality fold into 🎭 Character ▾, and ⇄ Change… sits on a second
      line (section 3 asks).

**Pacing and tension (C.16, round 75)** (no model needed; best tried on a copy
of a Novel with scene breaks, then a Podcast and a Journalism project)
- [ ] Write ▸ Tests ▸ **👁 Reader ▾** holds Cold read, Hook and opening and
      **Pacing and tension**.
- [ ] Put the cursor in a scene and choose **Pacing and tension**. Details
      opens on Tests, headed Scan: **Sentences**, **Paragraphs** and
      **Dialogue** here, beside "this chapter" and "the manuscript"; a strip of
      marks, one per paragraph; **Slowest** and **Fastest** with Go to; "a
      model reads the tension". Nothing in the text changes.
- [ ] Highlight a few paragraphs and run it again: the card reads the
      highlight.
- [ ] With a model (Change…): a **Tension** row under the strip, **Peak**,
      each **Lull** with Right · Not right, and **Shape**. Close and reopen the
      chapter: the model's card is kept (its measures worked out again); the
      scan's is not.
- [ ] After the tension curve has rated the chapter (Check readiness with a
      model), run it on a whole scene: "From the tension curve" with the
      scene's rating and no new reading; **Ask … about each paragraph** reads
      it with the model. Highlight half a scene: the model reads it.
- [ ] **Open the tension curve** opens Revise ▸ Critique on this chapter with
      the Scene outline open (once readiness has been checked).
- [ ] A Podcast or Video series: sentences and paragraphs in seconds "(at …
      words a minute)", no Dialogue line, and **Open the pacing map**.
- [ ] A Journalism project: the entry reads **Pacing**; the card has the
      measures ("Quoted words") and no tension line, and no model is loaded.

**Reader engagement (C.17, round 76)** (no model needed; best tried on a copy
of a Novel with a long descriptive paragraph, then a Podcast)
- [ ] Write ▸ Tests ▸ **👁 Reader ▾** holds Cold read, Hook and opening,
      Pacing and tension and **Reader engagement**.
- [ ] Put the cursor in a scene and choose **Reader engagement**. Details
      opens on Tests, headed Scan: **Where a reader may drift (a scan)**, each
      paragraph with why (over 150 words with no dialogue and no action;
      sentences in a row that look back; sentences the Overly descriptive scan
      would trim), Go to and Right · Not right; **What the text shows** (the
      paragraphs' lengths, the longest with Go to, the share of dialogue); "One
      reader's view, never a prediction of where real readers stop." Nothing
      in the text changes.
- [ ] With a model (Change…): a strip of ● held, ◐ drifted, ○ skimmed, the
      **Best** line, each **Lost me** with Right · Not right, and the **Pull**
      after the last line. Close and reopen the chapter: the model's card is
      kept; the scan's is not.
- [ ] After Check readiness with a model (so the chapter has its outline),
      run it again: **The book check's pull** for this chapter is beside, with
      where a reader might stop and Go to. Change a word in the chapter and run
      it again: that line is gone (the outline is out of date).
- [ ] **Copy for a reader** puts the words and three questions on the
      clipboard (nothing is sent). **Open Reader's pull** opens Revise ▸
      Critique on this chapter's Reader's pull (once readiness has been
      checked).
- [ ] A Podcast: "One listener's view…", no dialogue share; a Journalism
      project: 👁 Reader ▾ after 📄 Passage ▾, and it runs there too.

**Setups and payoffs (C.18, round 77)** (no model needed; best tried on a
copy of a Novel of several chapters, then a Podcast with "more on that
later" in an earlier episode)
- [ ] Write ▸ Tests ▸ **👁 Reader ▾** holds Cold read, Hook and opening,
      Pacing and tension, Reader engagement and **Setups and payoffs**.
- [ ] Put the cursor in a scene of a middle chapter and choose **Setups and
      payoffs**. Details opens on Tests, headed Scan: **Returns here** (a
      name or a thing named twice that an earlier chapter mentions: "first in
      chapter 2", **Open** goes there) and **Comes back later** ("again in
      chapter 9"); "Not shown: things named only here". Nothing in the text
      changes.
- [ ] With a model (Change…): **Sets up** (each with its kind and what a
      reader will expect, and "→ returns in chapter …" or "→ not returned to
      in what has been read: is it paid off later, or left open on purpose?"
      with Right · Not right · **Meant**) and **Pays off** (each with the
      earlier setup it answers and Open). Close and reopen the chapter: the
      model's card is kept; the scan's is not.
- [ ] After Check readiness with a model (so the chapters have their
      outlines), run it again on a scene where the outline recorded a setup:
      "From the book check …" with no new reading; **Ask … about these
      lines** reads it with the model, the book check's lines beside. Earlier
      chapters' setups the outline saw paid off are not offered to the model.
- [ ] **Open Setups never paid off** opens Revise ▸ Critique on the whole
      manuscript's row (once readiness has been checked).
- [ ] A Podcast: **Promises**: one from an earlier episode that this one
      returns to ("Returns to a promise from episode 1"), and one made here
      with where it is returned to. A Journalism project: 👁 Reader ▾ after
      📄 Passage ▾, and it runs there too.

**Round 78: the sweep for phase G (G.19)**
- [ ] At 1024 × 600 with Details open (or at 150%), Write ▸ Tests shows
      🎭 Character ▾ · 🗣 Voice ▾ · 🎬 Scene ▾ · 👁 Reader ▾ · the Model line ·
      ⇄ Change… on one line. 🎭 Character ▾ holds Emotion, Personality and
      **🎤 Interview ▸** with your characters; choosing one opens the
      interview. Widen the window: the buttons come back as before.
- [ ] With no model chosen, at 150% the Model line reads "No model" (the
      tooltip says the rest).
- [ ] In a Journalism project (or one ticked "A true story"), give a
      character a Secret and ask the AI Assistant about them, or Improve a
      line of their dialogue with a model: the secret is not in what is sent
      (File ▸ Export for LLM Context (Markdown) leaves it out too). In a Novel it is
      sent as before.
- [ ] Load Cydonia or Skyfall: the "incorrect regex pattern" warning no longer
      prints.
- [ ] A Podcast with `[AD BREAK 60s]` early in an episode: Hook & Retention's
      times, Revise ▸ Critique's Episode length and the Prose Profile's Length
      now include the break ("+ 1 min of breaks"), matching the pacing map.
- [ ] 🎬 ▸ Who speaks… lists "Host" and a character's full name, as the
      package's Speakers does.
- [ ] Publish ▸ Publishing with a novella whose name is long: the package's
      manuscript list elides it and the page does not scroll sideways.
- [ ] Bulk Cut Chapters with a part that has an Adapted from link: the line
      under the list says so; after the cut the link is gone. Drop novella
      says the same.
- [ ] Settings ▸ Per-Task Models: "Writing & rephrasing" and "Critique &
      analysis" read as written.

**Round 79: keys in the keychain (K.1)**
- [ ] Before you start: take a writing-only checkpoint and record the
      stores (`venv/bin/python scripts/check_project_safety.py
      --stores-record before.json`).
- [ ] Settings ▸ 🔑 API Keys: under the keys, "🔒 When you save, the keys
      move to the system keychain. An older version of the app will then
      ask for them again." and **Keep them in the file as well**
      (unticked). Press **Save**: the status bar says "Keys now live in the
      keychain. An older version of the app will ask for them again."
- [ ] Open Settings again: your keys are in their boxes as before, and the
      line now reads "🔒 Keys live in the system keychain." The foot of
      Settings says the keys are kept in the system keychain.
- [ ] Keychain Access (Applications ▸ Utilities): search "WriterPlatform":
      `claude_api_key`, `openai_api_key`, `gemini_api_key`,
      `server_api_key` and `task_server_key:<address>` for each key you had
      (and `huggingface_token`, as before).
- [ ] `~/.creativeos/config.json` and `~/.writer_platform/ai_config.json`:
      every key setting is still there, empty; beside each file, a copy
      named `…before-keychain-<date>-<time>.json` with the keys as they were.
- [ ] Use a cloud model, the model server and a task on its own server
      (V.6's A server…): each works as before.
- [ ] `venv/bin/python scripts/check_project_safety.py --stores-compare
      before.json`: a line for each file ("5 key(s) moved to the keychain
      (the file as it was: …)"), and "RESULT: stores intact".
- [ ] Change a key in Settings and Save: the new one is used, and the file
      stays empty.
- [ ] Optional, if you use an older version of the app as well: tick
      **Keep them in the file as well** and Save: the keys are back in the
      files (and still in the keychain).

**Round 80: the Companion, tests apart from the chapter's details (D.15)**
- [ ] Open a chapter and the side panel's **Companion** (the ribbon's
      button now says **Companion**, where it said Details): under the
      chapter's name, a row **This chapter · Whole book · Tests**. This
      chapter shows Where you left off down to Reader's eye; Whole book
      shows Story memory and Your style sheet. **Tests** is greyed; hover
      it: "Run a test from Write ▸ Tests".
- [ ] With no notes yet, Notes as you write is one faint line, with no
      empty box and no greyed buttons. Finish a paragraph that makes a
      note: the list and Go to · 💡 Suggest fix · 💬 Ask · Dismiss appear.
      Reader's eye shows its button and one line of what it gives; press
      it: the result box appears.
- [ ] Highlight a passage and run Write ▸ Tests ▸ 🎭 Emotion: the
      Companion switches to **Tests (1)**. The card: **▾ 🎭 Emotion**, a
      chip **Scan** (or your model's name), ✕, then "3 paragraphs from
      “…” · 20:31". Each character is a row with **Go to · Right · Not
      right** at its right end, in the normal size. At the foot: "A
      scan; a model reads this better · why ▸"; click **why ▸**: the
      sentence and the figure.
- [ ] Press Go to, Right and Not right on a row: they do what they did
      (Go to selects the words; Right is counted once and the row says
      "you said right").
- [ ] Run four more tests: the newest card is open, the next two show
      their name and one line ("Mara: fear · Jonah: calm"), the rest are
      behind **Earlier (2) ▸**. Click a folded card's name: it opens.
- [ ] **✕** on a card: it goes. Open another chapter and come back: a
      model's kept reading is back.
- [ ] Choose **Whole book**, then open another chapter: the Companion is
      still on Whole book. Type in the chapter: the view does not change.
      Press the ribbon's **Companion** twice (closed, then open): it opens
      on This chapter at Where you left off.
- [ ] Feedback ▸ a note from the Companion ▸ **Open in the Companion**
      while the Companion is on Whole book: it goes to This chapter and
      the note.
- [ ] Narrow the side panel as far as it goes (or work at 1024 × 600):
      a card's actions go under the row's words; nothing is cut or
      scrolls sideways.

**Round 81: the AI sidebar is called Chat (D.16)**
- [ ] Look at the toolbar at the top: **✨ Chat** where it said ✨ AI,
      between Export and Settings. Hover it: "Show or hide Chat
      (Ctrl+B)". Click it, then press Ctrl+B: the sidebar folds and opens
      as before.
- [ ] Fold the sidebar (▶ Hide): the strip at the right edge reads
      **◀ C h a t** down the strip, all four letters, where it said
      A I + O. Hover it: "Show Chat (Ctrl+\\)". Click it: the sidebar
      opens.
- [ ] The sidebar's tab says **💬 Chat** and the title inside it
      **💬 Chat**. The Mode list still says General Assistant,
      Interview…; a reply is still headed Assistant.
- [ ] Write ▸ Tests ▸ hover 🎤 Interview ▾ and a character in it: "…
      in Chat". A character's page ▸ hover 🎤 Interview…: "talk with
      this character in Chat". A beat's ✨ in the Planner: "Ask Chat to
      help with this beat".
- [ ] At 1024 × 600 (or at 150%), fold the sidebar: nothing of "Chat"
      is cut, and the strip is as narrow as before.

**Round 82: the chapter outline lives in the Planner (D.17)**
- [ ] The sidebar (✨ Chat) has one tab, 💬 Chat: the 📋 Chapter Outline
      tab is gone.
- [ ] Open a chapter that has an outline, then Write ▸ Planner ▸
      Events: its beats are there once, as cards, each with ⋮ and its
      number, a tick, the title, ↑ ↓ × ✨, the arc stage and a slider,
      and the beat's text under it. The Chapter Arc above shows the
      same beats.
- [ ] Tick a beat; double-click its title and rename it; double-click
      its text and change it. Open another chapter and come back: all
      three kept, and the beat kept its arc stage.
- [ ] Move a beat with ↑ / ↓, then drag a card onto another: the cards
      and the arc follow. Change a card's stage: its dot moves on the
      arc.
- [ ] × on a beat with a title asks "Delete beat?"; Cancel keeps it.
- [ ] **+ Add** adds a card with its title ready to type. **📝 Source**
      shows the outline as markdown; **☑ Checklist** goes back.
- [ ] ✨ on a beat: the beat is highlighted and Chat opens with a
      prompt about that beat (as the outline tab's ✨ did).
- [ ] In Chat, Writer mode + Output: Outline, ask for an outline: the
      beats land in Planner ▸ Events, which opens by itself (it used to
      switch to the outline tab).
- [ ] A chapter you planned before, with an event added in the Planner
      that the outline did not have: it shows as a card after the
      others. Close without editing: the project file is not written
      for it.
- [ ] The Planner's conversation reads **🤖 Ask about the plan ▶**; its
      🗑 Clear shows when it is open.
- [ ] At 1024 × 600 (or at 150%): the Events tab scrolls, a long beat
      title shows its start, nothing is cut sideways.

**Round 83: Chat joins the side panel (D.18)**
- [ ] Open a chapter on Write and press ✨ Chat (or Ctrl+B): the side
      panel opens at its fourth tab, **Chat**, beside Planner, Feedback
      and Companion. Everything Chat had is there: Mode, Clear, 📌
      Remember (📌 Keep when narrow), 👁 Preview, the prompt's height,
      Send and 🎤.
- [ ] Ask Chat something; while it answers, click **Companion**. The
      reply lands, and the tab reads **Chat •** until you look at it.
- [ ] Go to Story ▸ Plot, Characters, World, and Revise: the same panel
      is at the right with **Chat alone**, the same conversation, scrolled
      where you left it. **Hide ✕** hides it; ✨ Chat brings it back.
- [ ] Back on Write: the side panel is as you left it there (open or
      shut, on the tab you last had).
- [ ] With Chat showing on Write, open another chapter: Chat stays
      showing, same conversation.
- [ ] **Ctrl+\\** shows and hides the side panel (as ◧ Panel does);
      **Ctrl+B** / ✨ Chat shows it at Chat, or hides it when Chat is
      showing.
- [ ] ✨ on a beat (Planner ▸ Events), Ask About This in the Critique,
      🎤 Interview… on a character's page, and 💬 Ask AI about this… in
      the draft window: each opens the panel at Chat.
- [ ] ✨ on a beat, answer the chat's questions until it writes the
      beat: the card's text changes. Save, close and reopen the project:
      the Planner's event text is the chat's (it used to go back).
- [ ] There is no separate sidebar any more: no ◀ C h a t strip at the
      right edge, no second panel beside Write's.
- [ ] Right-click the Write tab ▸ Open in Its Own Window: Chat stays in
      the main window (Chat alone); Write's Chat tab says where it is.
      Close the window: Chat is Write's fourth tab again.
- [ ] At 1024 × 600 (or at 150%): the four tab names are whole; Chat's
      head fits on one line.

**Round 84: Review's results in the Companion (D.19)**
- [ ] Open a chapter on Write, Review ▸ 🔍 Analyze ▾ ▸ **Writing hints**
      (or any of the six single reports). You stay on Write: the side
      panel opens on Companion ▸ **Results** with a card "🔍 Writing hints"
      saying it is running in the Critique, with **Cancel**.
- [ ] When it finishes, the card shows the report's first five findings;
      **Go to** on one selects the quoted words; **and N more ▸** and
      **Open in the Critique ▸** show the Critique on the report's tab,
      where it is rated and kept as before.
- [ ] Where the Critique shows **Right · Not right** on a line, the card
      does too; answer on the card, then look in the Critique: it says
      "you said right" there, and answering again there counts nothing.
- [ ] Hold **Shift** while choosing an Analyze ▾ report: you go to the
      Critique, as before. **Critique this chapter (all reports)** opens
      the Critique as before.
- [ ] With no model set up: the card says so in one line with
      **Change…** (the Critique's Analysis model list), then the scan's
      findings; never an empty card.
- [ ] Press **Cancel** on a running card: one sentence, "Stopped before
      it finished…", with **Try again**.
- [ ] Run a report, open another chapter and come back: the report's
      card is there, folded. Type a word and reopen: it is not (the text
      changed since).
- [ ] ✓ Checks ▾ ▸ **Style issues panel…**: a card with the first five
      style issues, each with Go to; **Open the full list ▸** steps
      through every one in Next fixes, as the entry did (Shift on the
      entry does the same).
- [ ] ✓ Checks ▾ (or 🔍 Analyze ▾) ▸ **Check consistency…**: a card
      with the first five issues, in the box's order; **Open the full
      list ▸** opens the Consistency check box with Change all and Ignore
      (Shift on the entry does the same).
- [ ] The Companion's third view now reads **Results (n)**, counting the
      tests and Review's cards together; ✕ on a card takes it off.
- [ ] At 1024 × 600 (or at 150%): the cards' Go to links stay at the
      rows' ends or go under them; nothing is cut.

**Round 85: the whole side panel on every screen (D.20)**
- [ ] Open a chapter on Write, then go to Story ▸ Characters (and Plot,
      World, Revise): the side panel at the right reads **Planner ·
      Feedback · Companion · Chat**, on the tab you last used, under a
      line naming the chapter ("Chapter 2 · The Pier").
- [ ] Beside Characters, add an event in Planner, tick one, move one,
      change the description. Go back to Write: the Planner shows them.
      Save, close and reopen the project: they are kept.
- [ ] **Change ▾** on that line: the chapters, the current one ticked.
      Pick another: the panel shows that chapter's Planner, Feedback and
      Companion, on the same tab, and you stay beside Characters. Write
      shows that chapter when you go back.
- [ ] Beside Characters, on the Companion: **Right · Not right** or
      **Keep** on a test's card, or **Dismiss** on a note or in
      Feedback: it is done in place, as on Write.
- [ ] Beside Characters: **Go to** on a note or a card, **Accept** on a
      next fix, **Insert a callback**, **Read it aloud**: you are taken to
      Write on that chapter and it is done there; Ctrl+Z takes a change
      back.
- [ ] **Ctrl+B** / ✨ Chat opens the panel at Chat (again: hides it);
      **Ctrl+\\** and **Hide ✕** hide and show it, beside any screen; it
      stays as you left it as you move between screens. Write's own panel
      opens or stays shut as you left it on Write.
- [ ] Open a project and go to Characters before opening any chapter:
      the line says "No chapter open", Planner and Feedback say "Open a
      chapter here, or in Write", and the Companion shows **Whole book**
      (story memory, your style sheet).
- [ ] Put Write in its own window: the panel stays in the main window,
      and Write's window says so beside the text. Put Story in its own
      window: a faint line at its foot says where the panel is.
- [ ] At 1024 × 600 (or at 150%): the four tab names are whole, Change ▾
      is whole, a long chapter name ends in "…", and the Planner does not
      scroll sideways.

**Round 86: any task on any model (L.1)**
- [ ] With every row of Settings ▸ 🎯 Per-Task Models on (default): the
      Assistant's chat, long-form writing, Rephrase, Personality,
      Strengthen, the world-word window, the planner and Export ▸ summary
      answer with the same model as before.
- [ ] Set **General chat / lookup** to another model (an online one, or
      your box with A server…) and Save: the Assistant's chat in its
      general mode answers with it (the console says which), without a
      restart. Set **Plot / outline generation**: the chat's chapter and
      plot modes, the Planner's AI and Feedback use it.
- [ ] Set **Writing & rephrasing**: Rephrase's first choice reads
      "‹model› (your Writing model)" and uses it; long-form writing and
      insert here in the Assistant use it; word suggestions use the new
      one after Save, without a restart.
- [ ] Set **Character generation**: Assess personality and Strengthen on
      a character's page use it. Set **Worldbuilding**: Strengthen on a
      world element and the world-word window use it.
- [ ] With a cloud key set and no Plot model, ask the chapter planner's
      AI something: it answers (before, it failed every time).
- [ ] A new row, **Book check & long reads**, after Critique & analysis
      (its tooltip says what it covers). On (default): the book check, its
      proofreading and the editorial letter use the Critique model, as
      before. Set it to another model: those three use it, and the Improve
      window's critique keeps the Critique model.
- [ ] With no Critique or Plot model set but a default model: Check
      readiness ▸ judge with the model uses the default model (before, it
      had none).
- [ ] In any row, **A server…**: below Test, **Also use for:** a tick per
      task in two columns, the row's own task ticked and greyed, and
      **Every task**. Tick two tasks, one of which has a model now, and
      OK: one question names it ("… uses Cydonia 24B now. Use the server
      instead?"). **No** leaves the box open and nothing changes; **Yes**:
      both rows now read "Server: …". Cancel on Settings keeps nothing.
- [ ] With the server off: the status bar says once that "the “General
      chat / lookup” server" (the task whose row holds it) didn't answer,
      and which model stood in; a Tests tab card made meanwhile heads
      "‹model›, standing in for the server".
- [ ] At 1024 × 600 (or at 150%): the A server… box's ticks stay in two
      columns and OK is reachable.

**Round 87: the server as a connection (L.2)**
- [ ] Settings ▸ 🎯 Per-Task Models ▸ any row ▸ **A server…**: Address
      `10.0.0.50:4000`, Key empty, **Test**: "This server wants a key. Type
      it in Key, then Test again.", the cursor in Key.
- [ ] With the key, **Test** (about 10 s): "Connected to 10.0.0.50:4000.
      Models: critic, coder, fast. “critic” answered … It writes about 23
      words a second and reads about 316. Context size: not reported. It
      thinks before answering; thinking can be turned off for short
      questions." **Models on this server** lists the three, critic chosen,
      with its setup below: Thinking can be turned off ticked, Time limit
      Automatic, Tries 3, Wait 5 s then 30 s, Speed "about 23 words a second
      written, 316 read".
- [ ] Change critic's **Tries** to 2 and **OK**, then open the box again:
      it shows 2. **Remove** on a model asks first. **＋ Add a model** adds
      the name in Model name.
- [ ] Give a task `10.0.0.50:4000` with critic and use it (the Critique,
      or the Assistant's chat with General chat / lookup set): it answers;
      a short one (a voice group's name, word suggestions) comes back in
      well under a second (thinking off).
- [ ] Address `10.0.0.50:8000`, **Test**: "Connected to 10.0.0.50:8000
      (its own /tasks route; long questions go by completions) … This
      server takes one prompt at a time … It takes the question in the
      address, so long questions go by the completions route." A short
      question from a task on it answers; a long one (a chapter's Critique)
      goes to port 4000 by itself once both addresses have been tested.
- [ ] Ask two things of the box at once (a Critique, then the Assistant's
      chat): the second waits; after 5 s the status bar says "The server is
      answering another question. This will start when it ends." with
      **Cancel**. Cancel: the second does not run and nothing more is sent.
- [ ] Give a wrong key in the box and use the task: the A server… box
      opens once, headed "The server at 10.0.0.50 wants a key"; the status
      bar says which model stood in. Type the right key and OK: the next
      question goes to the box.
- [ ] Turn the box off: as before, said once, the stand-in used, nothing
      hangs; a Tests card made meanwhile heads "‹model›, standing in for the
      server". Hover the task's "Server: …" entry in its list: "· last
      answered 30 Nov, 21:40".
- [ ] At 1024 × 600 (or 150%): the A server… box scrolls, OK and Cancel
      stay below.

**Round 88: prompt size by the model (L.3)**
- [ ] Settings ▸ 🎯 Per-Task Models ▸ a row on `10.0.0.50:4000` ▸ **A
      server…** ▸ Models on this server ▸ **critic**: Prompt size reads
      "Automatic: standard", with "The name gives no size. Choose Large for
      a large model." under it. Choose **Large**: the line goes. OK, open
      the box again: Large is kept.
- [ ] **＋ Add a model** named `gemma-4-e4b` (or any name with a size):
      Prompt size reads "Automatic: compact, from e4b"; one with `120b` in
      its name, "Automatic: large, from 120b".
- [ ] With critic on **Large**, use the Critique and a Tests-tab reading on
      the box: they look and read as before (large asks for nothing new
      until 8.3).
- [ ] Set critic to **Compact** and run a Tests-tab reading: the card is
      the same card, from the shorter prompt Gemma 4 gets; set it back.
- [ ] The Critique ▸ **Check the book with the model…** with Book check &
      long reads on the box: the estimate says "… on your server: it
      proofreads in pieces of 1,200 words" (critic on Automatic or Large),
      or "it gets the short prompts, so it proofreads in pieces of 350
      words" (on Compact). With Gemma 4 for the Critique: "… on this
      computer: it gets the short prompts …".
- [ ] Nothing else changes for a model on this computer or online: the
      Improve window, the Companion and the Tests tab with Gemma 4 read as
      before.

**Round 89: every request fits its model (L.7)**
- [ ] Settings ▸ 🎯 Per-Task Models ▸ a row on `10.0.0.50:4000` ▸ **A
      server…** ▸ Models on this server ▸ **critic**: under Prompt size a
      **Context** box reads "Not reported". Type the context the box's
      llama.cpp runs with (its `-c` / `n_ctx`; section 3 (a)), OK, open the
      box again: the figure is kept.
- [ ] With a Context typed, use the Assistant's chat on the box for a long
      conversation (twenty questions or more, long answers): the chat shows
      every message; at some point one faint line says "Earlier messages are
      summarised for the model.", once, and the answers still know what was
      said early on.
- [ ] Plot ▸ the AI tab: ask more than twelve questions. **Every earlier
      message stays on screen** (before this round the oldest vanished); the
      answers read as before.
- [ ] To see the shortening on purpose: set critic's Context to a small
      figure (4096), select a long scene and run a Tests-tab reading (📄
      Passage ▾ ▸ Tone, say) on the box: the card's heading ends "· read the
      first … and last … of … words", and the findings point only into the
      opening and the close. Set the Context back.
- [ ] With the Context still small, select a whole long chapter and ask the
      Assistant about it: the answer comes with "The model was given part of
      the chapter: it read the first … and last … of … words." A question far
      too long for the model is not sent: the chat says "This request is too
      long for critic: … Ask about less of the text, or give the task a model
      with more room in Settings ▸ Per-Task Models."
- [ ] Gemma 4 on this computer and an online model: everything reads and
      answers as before (their context is large: nothing is shortened).

**Round 90: a second reading (L.4)**
- [ ] Write ▸ Tests: run 🎭 Emotion on a passage with your Tests model
      (Cydonia or Gemma 4). With a task's server set up (or an online key),
      the card ends with **Ask another model ▾**. Click it: the list holds
      the other models (as in Settings, Downloaded, Task servers, Online),
      not the one that made the card.
- [ ] Choose the box's `critic`: the running card says "A second reading,
      to show beside ‹model›'s."; then one card holds both readings, the
      larger first (critic, if its Prompt size is Large or Standard), the
      other under **Also read by ‹model› ▾**. The ribbon's Model: line has
      not changed.
- [ ] Lines where they disagree end "· differs: … says …"; lines both made
      end "· two models say". Press **Right** on a "two models say" line:
      both lines say "you said right" (Prose Profile ▸ Checks ▸ Change… ▸
      Also scored shows one answer for each model).
- [ ] Open another chapter and come back: the card shows the larger
      model's reading first and **Also read by ‹model› ▸** folded; click it
      to open.
- [ ] With the box off, ask it: the first card stays as it was, with one
      sentence at its foot ("… so there is no second reading.").
- [ ] With only one model set up (no server, no online key, nothing
      downloaded besides it): no Ask another model ▾. With no model: the
      scan, as before.

**Round 91: before anything goes online (L.6)**
- [ ] Revise ▸ Prose Profile ▸ Project Targets: under the Kind and its
      line, **Keep this project on my own machines** (unticked). Hover it:
      the tooltip says no online model is asked for this project. Nothing
      new is beside the project file until you tick it.
- [ ] With your box off and a task (say General chat / lookup) on the box,
      ask the chat something. With a local model set up (Settings ▸ Local
      Models), it answers and the status bar says it stood in. Without one
      (only an online key): no answer, and the status bar says "… Claude
      (online) was not asked in its place: a stand-in is never an online
      model …".
- [ ] Set a task to Claude (Settings ▸ Per-Task Models), tick **Keep this
      project on my own machines**, and use that task: the status bar says
      "Claude is set for this task; this project stays on your machines, so
      ‹your local model› is used." and the answer comes from it. A file
      `‹project›.private.json` is now beside the project file. Untick: the
      file goes, and the task asks Claude again.
- [ ] Ticked, with no local model and no box: the task gives what it shows
      without a model, and the status bar says nothing was sent.
- [ ] Ticked, Write ▸ Tests: the Model: line names your local model; hover
      it for why. Ask another model ▾ lists no "(online)" entries.
- [ ] Unticked, with Book check & long reads (or the Critique) on Claude:
      Revise ▸ Critique ▸ Check the book with the model… shows a paragraph
      "This sends all ‹n› chapters (about ‹words› words) to Claude, in about
      ‹n› requests." With the box chosen instead: no such paragraph.
- [ ] Unticked, on Claude: Write the editorial letter: a box says what it
      sends ("an outline of the book's ‹n› chapters … in one request") with
      Write it · Cancel. Cancel writes nothing. On the box: no box.
- [ ] Open another project: the tick is that project's own (unticked unless
      you ticked it there).

**Round 92: before the box pieces (S.2)**
- [ ] With a task on the box and `fast` not set up (or set up with
      "Thinking can be turned off"), run a Tests-tab reading (🎭 Emotion)
      on a passage: you get a reading, with nothing said about thinking,
      even when the model would have spent its allowance thinking.
- [ ] In Settings ▸ Per-Task Models ▸ A server…, choose `critic`, clear
      "Thinking can be turned off" (Test must have seen it think) and run
      the reading: it is never asked with thinking off; if it answers
      nothing, the status bar says so and another model or the plain
      result stands in.
- [ ] With Always off ticked for a model, readings come back as before
      (no thinking).
- [ ] After a test run of your own (or a crashed one), `ps aux | grep
      languagetool` shows no server whose parent is gone; one your app
      started is still there while the app is open.

**Round 93: the book check as a job (8.1b)**
- [ ] Revise ▸ Critique ▸ **Check the book with the model…** ▸ Start: the
      button beside it reads **Pause**, the progress row fills as before,
      and the right of the status bar says "📖 Book check · 3 of 12" on
      every screen. Go to Write and keep writing: it carries on.
- [ ] Press **Pause**: it stops after the request in hand; the row says
      "Paused at chapter … · You paused it." with **Resume** and a
      **Cancel** link; the status bar says "⏸ Book check paused · …". Close
      the app and open it again: it stays paused. **Resume** carries on from
      the next chapter not yet judged (judged chapters are not asked again).
- [ ] Start a check and quit the app part way (no question is asked). Open
      the project again: the status bar says "📖 Book check carries on in 2
      minutes · …", and two minutes later it carries on by itself.
- [ ] With a check running on the box, switch the box off (or pull its
      network): the job stops sending, the row says "⚠ The model server
      stopped answering at chapter … (“…”). … chapters are kept. Trying again
      every 5 minutes; Resume tries now." and the status bar notice says the
      same once (Help ▸ Recent messages keeps it). Nothing else answers in
      the box's place. Switch the box on: within 5 minutes "The model server
      is back; carrying on at chapter …" and it finishes.
- [ ] Give the box's address a wrong key: the job pauses with "The server
      wants a key" and is not tried again until you press Resume.
- [ ] When it finishes: "Book check done: … chapters judged." once, and
      "✓ Book check done · see the scorecard" in the status bar until you
      click it (it opens the Critique).
- [ ] Edit a chapter while the check is judging it: that chapter is still
      to judge afterwards (Check the book with the model… counts it).
- [ ] Open another project while a check runs: it pauses ("You opened
      another project"); open the first project again and it carries on.
- [ ] A file `‹project›.jobs.json` is beside the project only once you have
      started a check; nothing else of yours changes. Run the safety check
      before and after (it lists the jobs file by state only).
- [ ] While a check runs on this computer's model, ask for a Rephrase: it
      goes ahead of the check's next request.
- [ ] With **Also judge changed chapters in the background** ticked: a
      quiet job starts only when chapters changed and none is unfinished;
      its "done" message is not shown.

**Round 94: server prompts, measured (8.3)**
- [ ] Read `docs/publishing/server_prompts.md`: the box beside Gemma 4,
      thinking off against on, and the large prompts with their figures.
- [ ] In Settings ▸ Per-Task Models ▸ A server…, choose `critic` and set
      Prompt size to **Large**; tick **Always off** (the measurements'
      advice, section 3). Do the same for `fast` and `coder` if you use them.
- [ ] With the Critique's model on `critic` (Large), run **Check the book
      with the model…** on a project with a long chapter (over 3,500
      words): a contradiction or jump near its end can now be found, and the
      chapter's outline (the Critique's outline view) covers its last scene.
      Nothing on screen changes; each chapter takes a little longer (about
      12 s for the story read and 30 s for the outline of a 5,000-word
      chapter on the box).
- [ ] With the same model set back to Standard (or on Gemma), the same
      check reads the first 3,500 words, as before.
- [ ] Optional: in the A server… box, type **49152** in Context for each
      role (the figure the box gave); the app also learns it by itself the
      first time a request is too long.

**Round 95: read once, used by all (L.5)**
- [ ] On a project you are happy for the box to read, with the Critique's
      model on `critic` (Large, thinking Always off): **Check the book with
      the model…** shows a second tick, **And read it for the Tests tab**.
      Tick it and Start. The status bar says "📖 Book check · …", then
      "📖 Read for the Tests tab · 1 of 12"; the scorecard's row says "Read
      for the Tests tab · Chapter 1 of 12" with Pause. About 2 + 3 per scene
      requests a chapter (5 to 15 s each on the box).
- [ ] Pause and Resume it; quit part way and open the project again: it
      carries on by itself two minutes later, like the book check.
- [ ] When it is done, turn the box off (or choose no model in Tests ▸
      Change…). Write ▸ Tests: put the cursor in a scene and press **🎬 Scene
      ▾ ▸ Tone**: the card says "From an earlier reading · critic, 30 Nov"
      above the scan. The same for Who knows what, Hook and opening, Pacing
      and tension, Setups and payoffs.
- [ ] Change a sentence in that scene and press Tone again: the stored card
      says "From before your changes…" with **Read again**.
- [ ] With Gemma 4 as the Tests model, press Tone on a scene the box read:
      one card, the box's reading first, Gemma's under "Also read by".
- [ ] Run the check again with the tick on and nothing changed: "Read for
      the Tests tab: 0 chapters read; 12 unchanged since the last read." Edit
      one chapter: only that one is read again.
- [ ] Unticked, the check runs as before and nothing new is written.

**Round 96: reader's eye for the whole book (P.7)**
- [ ] On a project you are happy for the box to read, with the Critique's
      model on `critic` (Large, thinking Always off): **Check the book with
      the model…** shows a third tick, **And read it with a reader's eye**.
      Tick it and Start. After the check (and the Tests tab's read, if that
      is ticked) the status bar says "📖 Reader's eye · 1 of 12" and the
      scorecard's row "Reader's eye · Chapter 1 of 12" with Pause. One
      request a chapter (about 10 to 20 s each on the box).
- [ ] When it is done, the Critique's scorecard has a column **Hooks and
      drop-offs** (Structure): "▲2 ▼1" in each chapter. Hover a cell: how
      the chapter leaves a reader, and whose reading it is. Click it: each
      hook and drop-off, with the words; a click goes to them. The readiness
      figure and the verdict are the same as before (it is information).
- [ ] Does each drop-off land where you would expect a reader to drift, and
      each hook where you meant one? (Say in section 3 if most do not.)
- [ ] Open the **editorial letter** (write it again if it was written
      before): after the issues, "How a reader may feel, chapter by chapter",
      one line a chapter with its marks, how it leaves a reader, "Hooked:"
      and "May stop:". A chapter's name opens its row.
- [ ] Write ▸ Companion ▸ Reader's eye on a chapter the job read: it shows
      "From an earlier reading · critic, 30 Nov · Read again" at once, with
      "Where a reader is hooked" first; nothing is sent. **Read again** asks
      your Companion model and shows its reading; the box's stays kept.
- [ ] Turn the box off (or choose no model): the cell, the letter's section
      and the Companion's kept reading are all still shown. Change a
      sentence in a chapter: its cell says "–" (needs a model) until it is
      read again; the next run with the tick reads only that chapter.
- [ ] A novella: pick it in the scorecard and run the check with the tick:
      its chapters get their marks, and its letter its own section.
- [ ] Unticked, the check runs as before and nothing is read with a
      reader's eye. Revise ▸ Prose Profile ▸ Checks lists "Hooks and
      drop-offs" (33 checks for a Novel now), so it can be switched off.

**Round 97: relationships across the book (C.10)**
- [ ] Story ▸ Characters, open a main character's page: after 🔎 Who knows
      what ▸ there is **🤝 How they see ▸**. Its menu lists the others who
      share a chapter with them, most shared first ("Jonah · 6 chapters
      together").
- [ ] Choose one with the box off (or no model): the card under the button
      shows "Together in 6 chapters (1, 3–5, 9)", a row a chapter with the
      lines where each names the other (Go to on the quote), and any Who
      knows what line where one assumes something about the other. Nothing
      is written by looking.
- [ ] With the Book check & long reads model on the box (`critic`, Large,
      thinking Always off), on a project you are happy for the box to read:
      press **Read how they see each other**. The status bar says "📖 How
      they see each other · 1 of 6", and the card "Reading… chapter 1 of 6",
      then about how long is left. One request a chapter (about 5 to 10 s
      each on the box). You can keep writing.
- [ ] When it is done: **How Mara sees Jonah** and **How Jonah sees Mara**
      (trust, warmth, tension a chapter, each with its words and Go to),
      **Where it turns**, and any **Against your notes** with Right · Not
      right. Do the turns fall where you meant them? (Say in section 3 if
      most do not.)
- [ ] Change a sentence in one shared chapter and press the link again:
      only that chapter is read.
- [ ] With a model on this computer as the Book check model: the link says
      "What the text shows; the reading needs the server or another model."
      and gives a rough time ("6 chapters, about 8 minutes on Cydonia 24B").
      With an online model, pressing it first shows a box saying what is
      sent; Cancel sends nothing.
- [ ] A Journalism project, or one ticked a true story: the button is not
      there.

**Round 98: the try against the box (V.6, L.1 to L.3)**
- [ ] Settings ▸ 🎯 Per-Task Models ▸ **Voice profiling** ▸ A server… ▸
      `10.0.0.50:4000`, your key, **Test**: "“fast” answered (“Blue”) in
      about 2 s. It writes about 22 words a second and reads about 331…".
      Choose `fast` (or `critic`), OK, Save. Leave Writing & rephrasing on
      Gemma 4.
- [ ] Training Studio ▸ 🔎 Browse rows… ▸ rated rewrites, by voice: unnamed
      groups are named by the box within a minute; right-click ▸ **Write the
      voice profiles with the model**: each group gets a 📝 row (hover: "Written
      by fast"). Do the four lines sound like your voice?
- [ ] Critique a chapter of a project you are happy for the box to read:
      the Voice section's reading comes from `fast`, and "Dialogue fits the
      speaker" is judged by it (the server's log shows the requests). Are the
      flags it clears really fine? (Section 3, round 98.)
- [ ] While the profiles are being written, ask the Chat something on the
      box: it answers between them, without waiting for them all.
- [ ] Set Voice profiling's address to a port nothing answers on (e.g.
      `10.0.0.50:4999`) and ask for the profiles: in about 15 s the status bar
      says once that it couldn't reach the server and which model stood in
      (with its address when it is another server); nothing hangs. Put the
      address back.
- [ ] A task on the `/tasks` address (`10.0.0.50:8000`) with `critic`, after
      a Test there with `fast`: it is asked, not refused.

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
- [ ] Commit round 40: G.1 (a kind for each manuscript:
      `src/ui/manuscript_kind_ui.py`, `scripts/harness_hybrid.py`,
      `tests/test_manuscript_kinds.py` (new); `src/models/project_kind.py`,
      `src/data/check_switches.py`, `src/data/kind_checks.py`,
      `src/data/runtime.py`, `src/data/novella_content.py`,
      `src/ai/readiness.py`, `src/export/compilation.py`,
      `src/ui/project_kind_row.py`, `src/ui/manuscript_tree.py`,
      `src/ui/series_columns.py`, `src/ui/scorecard_widget.py`; call lines
      in `src/ui/main_window.py`, `src/ui/manuscript_editor.py`;
      `scripts/kind_samples.py`, `scripts/screen_harness.py`,
      `scripts/check_project_safety.py`; `tests/test_manuscript_tree.py`,
      `tests/test_unreachable_windows_novella_backups.py` (one expectation,
      one fixture); the G.1 brief, the later G briefs' and M.2's *What has
      changed*, this file and the README). Several of these files also
      carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 41: S.1 (`tests/test_small_changes_s1.py` and
      `docs/publishing/miss_rates_model_27nov_languagetool.md` / `.json`
      (new); `src/ui/training_tool_window.py`, `src/ui/fold_log.py`,
      `src/ui/video_studio/` (`slide_editor_dialog.py`,
      `group_editor_dialog.py`, `slide_preview_window.py`,
      `group_preview_window.py`, `voiceover_editor.py`,
      `hop_manager_dialog.py`, `chapter_deck_editor.py`,
      `chapter_video_ui.py`), `src/utils/proofing.py`,
      `src/utils/editor_flags.py`, `src/ui/check_outcomes_ui.py`,
      `src/video_studio/chapter_video.py`, `src/video_studio/stitcher.py`,
      `src/ui/manuscript_tree.py`, `src/ui/people_ui.py`,
      `src/ai/hook_report.py`, `src/ui/hook_report_ui.py`,
      `src/models/project_kind.py` (a comment); the crash fix in
      `src/ui/manuscript_editor.py` and `src/ui/store_notice.py` with
      `tests/test_store_notice.py`; `scripts/screen_harness.py`;
      `tests/test_one_look_third.py`, `tests/test_manuscript_tree.py`,
      `tests/test_hook_retention.py`, `tests/test_checks_by_kind.py` (one
      expectation each);
      `docs/publishing/check_scores.md` / `.json`, `miss_rates.md` /
      `.json`, `screens_baseline.json`, `screens.md`; the S.1 brief, the
      *What has changed* of M.1, M.2, G.3, G.4, G.9, G.11 and G.19, this
      file and the README). Several of these files also carry earlier
      rounds' changes: commit those rounds first.
- [ ] Commit round 42: M.1 (`src/ai/device_lock.py`,
      `src/ui/model_wait_notice.py` and `tests/test_one_model_at_a_time.py`
      (new); `src/ai/mlx_utils.py`, `src/ai/llm_client.py`, a call line in
      `src/ui/main_window.py`; `scripts/measure_misses.py`,
      `scripts/score_claims.py`, `scripts/score_hook_checks.py`,
      `scripts/voice_examples_model_trial.py`,
      `scripts/tension_repeat_trial.py` (their help); `tests/conftest.py`
      (the tests' own lock folder); the M.1 brief, the *What has changed*
      of 8.1b and M.2, this file and the README). Several of these files
      also carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 43: M.2 (`src/data/answer_scores.py`,
      `src/ui/answer_scores_ui.py`, `scripts/harness_scored.py` and
      `tests/test_checks_scored_from_answers.py` (new);
      `src/data/check_outcomes.py`, `src/ai/intentional.py`,
      `src/ai/hook_report.py`, `src/ai/claims_report.py`,
      `src/ui/check_outcomes_ui.py`, `src/ui/kind_checks_row.py`,
      `src/ui/next_fixes.py`, call lines in `src/ui/enhanced_text_editor.py`
      and `src/ui/grader_widget.py`; `scripts/screen_harness.py`,
      `scripts/check_project_safety.py`; `tests/test_hook_retention.py` and
      `tests/test_checks_earn_their_place.py` (one expectation each); the
      M.2 brief, the *What has changed* of G.5, G.7, G.11, G.12, G.14, G.16,
      G.18 and G.19, this file and the README). Several of these files also
      carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 44: G.2 (Adapted from: `src/data/adapted_from.py`,
      `src/ui/adapted_from_ui.py`, `scripts/harness_adapted.py` and
      `tests/test_adapted_from.py` (new); `src/models/chapter_backups.py`
      (pinned copies), `src/ui/revision_dialog.py` (the saved copy to
      compare with), `src/data/chapter_move.py`, `src/ui/manuscript_tree.py`,
      `src/ui/series_columns.py`, `src/ui/next_fixes.py`; call lines in
      `src/ui/manuscript_editor.py`; `scripts/screen_harness.py`,
      `scripts/check_project_safety.py`; the G.2 brief, the *What has
      changed* of G.12, G.14, G.15 and G.19, this file and the README).
      Several of these files also carry earlier rounds' changes: commit
      those rounds first.
- [ ] Commit round 45: G.15 (One release calendar:
      `src/data/release_calendar.py`, `src/ui/release_calendar_ui.py`,
      `scripts/harness_calendar.py` and `tests/test_release_calendar.py`
      (new); call lines in `src/ui/series_columns.py` and
      `src/ui/scorecard_widget.py`; `src/data/safe_store.py` (an optional
      `newline`); `scripts/screen_harness.py`; the G.15 brief, the *What
      has changed* of G.12, G.14, G.16 and G.19, this file and the
      README). Several of these files also carry earlier rounds' changes:
      commit those rounds first.
- [ ] Commit round 46: G.13 (A voice for each format:
      `src/ai/format_voice.py`, `src/ui/voice_row.py` and
      `tests/test_voice_per_format.py` (new); `src/ai/writer_voice.py`,
      `src/ai/voice_profile.py`, `src/ai/submission_package.py`,
      `src/ai/media_package.py`, `src/ai/article_package.py`,
      `src/ui/prose_profile_widget.py`, `src/ui/submission_package_view.py`,
      `src/ui/improve_tabs.py`, `src/ui/improve_rephrase.py`,
      `src/ui/rephrase_dialog.py`; a call line in `src/ui/grader_widget.py`;
      `scripts/harness_hybrid.py`, `scripts/check_project_safety.py`; the
      G.13 brief, the *What has changed* of G.6, G.8, G.14 and G.19, this
      file and the README). Several of these files also carry earlier
      rounds' changes: commit those rounds first.
- [ ] Commit round 47: G.12 (One canon across formats and the spoiler
      guard: `src/ai/canon_across.py`, `src/ai/spoiler_guard.py`,
      `src/utils/pair_checks.py`, `src/ui/canon_ui.py`,
      `scripts/harness_canon.py`, `benchmark/story/cross_cases.json` and
      `tests/test_one_canon.py` (new); `src/ai/readiness.py`,
      `src/ai/readiness_checks/story.py`, `src/ai/story_read.py`,
      `src/ai/story_ledger.py`, `src/data/answer_scores.py`,
      `src/data/check_outcomes.py`; call lines in
      `src/ui/readiness_issues.py`; `scripts/measure_misses.py`,
      `scripts/screen_harness.py`, `scripts/check_project_safety.py`;
      `docs/publishing/miss_rates_cross_model_28nov.md` and `.json`; the G.12 brief, the *What has changed* of G.14, G.16 and
      G.19, this file and the README). Several of these files also carry
      earlier rounds' changes: commit those rounds first.
- [ ] Commit round 48: G.14 (Start an adaptation: `src/ai/adaptation.py`,
      `src/ui/adaptation_ui.py`, `scripts/harness_adaptation.py` and
      `tests/test_adaptation.py` (new); `src/config/creativeos_config.py`;
      a call line in `src/ui/manuscript_tree.py`; `scripts/screen_harness.py`;
      the G.14 brief, the *What has changed* of G.3, G.16 and G.19, this
      file and the README). Several of these files also carry earlier
      rounds' changes: commit those rounds first.
- [ ] Commit round 49: G.3 (the two-column script and the shot list:
      `src/data/script_columns.py`, `src/ui/script_columns_ui.py`,
      `src/export/two_column_export.py`, `scripts/harness_script_columns.py`
      and `tests/test_script_columns.py` (new); `src/data/script_marks.py`,
      `src/ui/script_marks_ui.py`, `src/ai/media_package.py`,
      `src/export/script_export.py`, `src/ui/script_export_ui.py`;
      `scripts/screen_harness.py`; the G.3 brief, the *What has changed* of
      G.4, G.5, G.6, G.8 and G.19, this file and the README). Several of
      these files also carry earlier rounds' changes: commit those rounds
      first.
- [ ] Commit round 50: G.6 (talk time and breaks: `src/data/talk_time.py`,
      `src/ui/talk_time_ui.py`, `scripts/harness_talk_time.py` and
      `tests/test_talk_time.py` (new); `src/data/script_marks.py`,
      `src/data/runtime.py`, `src/data/script_columns.py`,
      `src/ai/media_package.py`, `src/ui/script_marks_ui.py`;
      `scripts/screen_harness.py`, `scripts/check_project_safety.py`; the
      G.6 brief, the *What has changed* of G.4, G.5, G.7, G.8 and G.19,
      this file and the README). Several of these files also carry earlier
      rounds' changes: commit those rounds first.
- [ ] Commit round 51: G.4 (teleprompter and captions:
      `src/data/prompter.py`, `src/export/prompter_export.py` and
      `tests/test_prompter_captions.py` (new); `src/export/script_export.py`,
      `src/ui/script_export_ui.py`, `src/data/script_marks.py`; the G.4
      brief, the *What has changed* of G.5, G.8 and G.19, this file and the
      README). Several of these files also carry earlier rounds' changes:
      commit those rounds first.
- [ ] Commit round 52: G.5 (the pacing map: `src/data/pacing_map.py`,
      `src/ai/pacing_report.py`, `src/ui/pacing_map_ui.py`,
      `benchmark/spoken/pacing.json`, `scripts/harness_pacing_map.py` and
      `tests/test_pacing_map.py` (new); `src/ai/hook_report.py`,
      `src/ai/hook_retention.py`, `src/ui/length_row.py`, one line in
      `src/ui/grader_widget.py`; `scripts/score_hook_checks.py`,
      `scripts/check_project_safety.py`, `scripts/screen_harness.py`; the
      G.5 brief, the *What has changed* of G.8, G.19 and C.16, this file
      and the README). Several of these files also carry earlier rounds'
      changes: commit those rounds first.
- [ ] Commit round 53: G.7 (the guest sheet: `src/data/guest_sheet.py`,
      `src/ai/guest_questions.py`, `src/ui/guest_sheet_ui.py`,
      `src/export/guest_sheet_export.py`, `scripts/harness_guest_sheet.py`
      and `tests/test_guest_sheet.py` (new); `src/ai/media_package.py`,
      `src/ui/submission_package_view.py`, `src/data/submission_store.py`,
      `src/data/series_status.py`; `scripts/check_project_safety.py`,
      `scripts/screen_harness.py`; the G.7 brief, the *What has changed*
      of G.8, G.9 and G.19, this file and the README). Several of these
      files also carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 54: G.8 (bring in a transcript:
      `src/data/transcript_import.py`, `src/ui/transcript_ui.py`,
      `scripts/harness_transcript.py` and `tests/test_transcript_import.py`
      (new); `src/utils/ear_flags.py`, `src/utils/editor_flags.py`,
      `src/ui/style_checks_menu.py`, `src/ui/manuscript_tree.py`,
      `src/ui/manuscript_editor.py` (one line), `src/data/chapter_move.py`;
      `scripts/check_project_safety.py`, `scripts/screen_harness.py`; the
      G.8 brief, the *What has changed* of G.9 and G.19, this file and the
      README). Several of these files also carry earlier rounds' changes:
      commit those rounds first.
- [ ] Commit round 55: G.9 (the quote ledger and the fact-check sheet:
      `src/utils/quote_finder.py`, `src/data/quote_ledger.py`,
      `src/ui/quote_ledger_ui.py`, `src/export/fact_check_export.py`,
      `scripts/harness_quotes.py`, `benchmark/nonfiction/quotes.json` and
      `tests/test_quote_ledger.py` (new); `src/ui/claims_report_ui.py`,
      `src/ui/analysis_menu.py`; `scripts/score_claims.py`,
      `scripts/check_project_safety.py`, `scripts/screen_harness.py`; the
      G.9 brief, the *What has changed* of G.10, G.11 and G.19, this file
      and the README). Several of these files also carry earlier rounds'
      changes: commit those rounds first.
- [ ] Commit round 56: G.10 (right of reply and corrections:
      `src/data/right_of_reply.py`, `src/data/corrections.py`,
      `src/ui/asked_for_comment_ui.py`, `src/ui/right_of_reply_ui.py`,
      `src/ui/corrections_ui.py`, `scripts/harness_reply.py` and
      `tests/test_right_of_reply.py` (new); `src/ai/article_package.py`,
      `src/export/article_export.py`, `src/ui/submission_package_view.py`,
      `src/ui/series_columns.py`, `src/ui/people_ui.py`,
      `src/ui/quote_ledger_ui.py`, `src/ui/claims_report_ui.py`,
      `src/data/submission_store.py`; `scripts/check_project_safety.py`,
      `scripts/screen_harness.py`; `tests/test_quote_ledger.py` and
      `tests/test_guest_sheet.py` (their private markers); the G.10 brief,
      the *What has changed* of G.11 and G.19, this file and the README).
      Several of these files also carry earlier rounds' changes: commit
      those rounds first.
- [ ] Commit round 57: G.11 (title variants and fit to length:
      `src/data/title_variants.py`, `src/data/fit_length.py`,
      `src/ui/title_variants_ui.py`, `scripts/harness_variants.py` and
      `tests/test_title_variants.py` (new); `src/ai/article_package.py`,
      `src/export/article_export.py`, `src/data/submission_store.py`,
      `src/data/answer_scores.py`, `src/ui/submission_package_view.py`;
      `scripts/check_project_safety.py`, `scripts/screen_harness.py`;
      `tests/test_article_export.py` and `tests/test_right_of_reply.py`
      (the Article package's list starts with Headline); the G.11 brief,
      the *What has changed* of G.18 and G.19, this file and the README).
      Several of these files also carry earlier rounds' changes: commit
      those rounds first.
- [ ] Commit round 58: G.16 (series tools: `src/data/book_order.py`,
      `src/ai/series_carry.py`, `src/ai/series_recap.py`,
      `src/ui/book_order_ui.py`, `src/ui/series_carry_ui.py`,
      `src/ui/series_recap_ui.py`, `scripts/harness_series.py` and
      `tests/test_series_tools.py` (new); `src/ai/canon_across.py`,
      `src/ai/spoiler_guard.py`, `src/ai/story_read.py`,
      `src/ai/readiness_checks/story.py`, `src/ui/canon_ui.py`,
      `src/ai/submission_package.py`, `src/ai/media_package.py`,
      `src/data/export_choices.py`, `src/ui/manuscript_tree.py`,
      `src/ui/companion_panel.py`, `src/ui/submission_package_view.py`;
      `scripts/check_project_safety.py`, `scripts/screen_harness.py`; the
      G.16 brief, the *What has changed* of C.2, C.9, C.14, G.18 and G.19,
      this file and the README). Several of these files also carry earlier
      rounds' changes: commit those rounds first.
- [ ] Commit round 59: G.17 (readers' comments: `src/data/reader_import.py`,
      `src/data/reader_notes.py`, `src/ui/readers_ui.py`,
      `scripts/harness_readers.py` and `tests/test_readers_comments.py`
      (new); `src/export/docx_import.py`, `src/data/chapter_move.py`,
      `src/data/check_outcomes.py`, `src/ui/feedback_sources.py`,
      `src/ui/next_fixes.py`, `src/ui/main_window.py` (one call line);
      `scripts/check_project_safety.py`, `scripts/screen_harness.py`; the
      G.17 brief, the *What has changed* of G.18 and G.19, this file and
      the README). Several of these files also carry earlier rounds'
      changes: commit those rounds first.
- [ ] Commit round 60: G.18 (callbacks: `src/ai/callbacks.py`,
      `src/ui/callbacks_ui.py`, `scripts/harness_callbacks.py` and
      `tests/test_callbacks.py` (new); `src/ui/companion_panel.py` (two
      call lines), `src/ai/media_package.py`, `src/data/answer_scores.py`;
      `scripts/screen_harness.py`; the G.18 brief, the *What has changed*
      of C.18 and G.19, this file and the README). Several of these files
      also carry earlier rounds' changes: commit those rounds first.
- [ ] Commit round 61: C.1 (the Tests tab: `src/ai/character_prompts.py`,
      `src/ai/character_tests.py`, `src/ui/tests_tab.py`,
      `src/ui/tests_cards.py`, `benchmark/characters/emotion.json`,
      `scripts/score_emotion.py`, `scripts/harness_tests_tab.py`,
      `docs/publishing/emotion_scores.md`, `docs/publishing/emotion_scores.json`
      and `tests/test_tests_tab.py` (new); `src/ui/write_ribbon.py`,
      `src/ui/companion_panel.py` (two call lines),
      `src/ui/model_picker_widget.py`, `src/ai/chat_template_fallbacks.py`,
      `src/data/answer_scores.py`; `scripts/screen_harness.py`,
      `scripts/check_project_safety.py`, `tests/test_write_ribbon.py`,
      `docs/publishing/screens_baseline.json`; the C.1 brief, the *What
      has changed* of C.2 to C.18 and G.19, this file and the README).
      Several of these files also carry earlier rounds' changes: commit
      those rounds first.
- [ ] Commit round 62: C.2 (the character interview:
      `src/ai/character_interview.py`, `src/ui/interview_chat.py` and
      `tests/test_character_interview.py` (new); `src/ai/character_prompts.py`,
      `src/ui/chat_widget.py` (call lines), `src/ui/characters_widget.py`
      (one call line), `src/ui/tests_tab.py`, `tests/test_tests_tab.py`;
      `scripts/check_project_safety.py`, `scripts/harness_tests_tab.py`;
      `docs/publishing/character_prompts.md`; the C.2 brief, the *What has
      changed* of C.9, C.14 and G.19, this file and the README). Commit
      round 61 first: several of these files carry its changes.
- [ ] Commit round 63: C.3 (emotion in the Critique and in Suggestions:
      `src/ai/emotion_report.py`, `src/ai/emotion_suggestions.py`,
      `src/ui/emotion_report_ui.py`, `scripts/harness_emotion.py` and
      `tests/test_emotion_critique_suggestions.py` (new);
      `src/ai/character_prompts.py`, `src/ai/character_tests.py`,
      `src/ai/analysis_reports.py`, `src/ai/passage_critique.py`,
      `src/ai/rewrite_quality.py`, `src/data/answer_scores.py`,
      `src/ui/answer_scores_ui.py`, `src/ui/passage_critique_dialog.py`,
      `src/ui/improve_tabs.py`, `src/ui/improve_window.py`,
      `src/ui/tests_cards.py`, `src/ui/kind_checks_ui.py`,
      `src/ui/readiness_issues.py`, `src/ui/grader_widget.py` (call lines);
      `scripts/check_project_safety.py`, `scripts/screen_harness.py`;
      `docs/publishing/character_prompts.md`; the C.3 brief, the *What has
      changed* of C.4 to C.18 and G.19, this file and the README). Commit
      rounds 61 and 62 first: several of these files carry their changes.
- [ ] Commit round 64: C.4 (Who said it?: `src/ai/who_said_it.py`,
      `src/ui/who_card.py`, `scripts/score_character_tests.py`,
      `benchmark/characters/who.json`,
      `docs/publishing/character_tests_scores.md`,
      `docs/publishing/character_tests_scores.json` and
      `tests/test_who_said_it.py` (new); `src/ai/character_prompts.py`,
      `src/ai/character_tests.py`, `src/data/answer_scores.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`;
      `scripts/check_project_safety.py`, `scripts/harness_tests_tab.py`,
      `tests/test_tests_tab.py` (one line);
      `docs/publishing/character_prompts.md`; the C.4 brief, the *What has
      changed* of C.5, C.6, C.7, C.12 and G.19, this file and the README).
      Commit rounds 61 to 63 first: several of these files carry their
      changes.
- [ ] Commit round 65: C.5 (Whose head?: `src/ai/pov_scan.py`,
      `src/ai/whose_head.py`, `src/ui/pov_card.py`,
      `benchmark/characters/pov.json` and `tests/test_whose_head.py` (new);
      `src/ai/companion.py` (the scan moved out), `src/ai/character_prompts.py`,
      `src/ai/character_tests.py`, `src/data/answer_scores.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`;
      `scripts/score_character_tests.py`, `scripts/harness_tests_tab.py`,
      `tests/test_tests_tab.py` (the fit test accepts the fold);
      `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.5 brief, the *What has changed* of C.6 to C.9, C.11, C.12, C.14
      to C.18 and G.19, this file and the README). Commit rounds 61 to 64
      first: several of these files carry their changes.
- [ ] Commit round 66: C.6 (Cold read: `src/ai/cold_read.py`,
      `src/ui/cold_card.py`, `benchmark/characters/cold.json` and
      `tests/test_cold_read.py` (new); `src/ai/character_prompts.py`,
      `src/ai/character_tests.py`, `src/data/answer_scores.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`;
      `scripts/score_character_tests.py`, `scripts/harness_tests_tab.py`,
      `tests/test_whose_head.py` (Scene ▾'s menu now ends with Cold read);
      `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.6 brief, the *What has changed* of C.7 to C.9, C.11 to C.18 and
      G.19, this file and the README). Commit rounds 61 to 65 first: several
      of these files carry their changes.
- [ ] Commit round 67: C.7 (Wants and subtext: `src/ai/wants_subtext.py`,
      `src/ui/wants_card.py`, `benchmark/characters/wants.json` and
      `tests/test_wants_subtext.py` (new); `src/ai/character_prompts.py`,
      `src/ai/character_tests.py`, `src/data/answer_scores.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`;
      `scripts/score_character_tests.py`, `scripts/harness_tests_tab.py`,
      `tests/test_cold_read.py` and `tests/test_whose_head.py` (Scene ▾'s
      menu now holds Wants and subtext);
      `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.7 brief, the *What has changed* of C.8, C.9, C.11, C.14 and
      C.15, this file and the README). Commit rounds 61 to 66 first: several
      of these files carry their changes.
- [ ] Commit round 68: C.8 (Tone: `src/ai/passage_tone.py`,
      `src/ui/tone_card.py`, `benchmark/characters/tone.json` and
      `tests/test_tone.py` (new); `src/ai/character_prompts.py`,
      `src/ai/character_tests.py`, `src/data/answer_scores.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`;
      `scripts/score_character_tests.py`, `scripts/harness_tests_tab.py`,
      `tests/test_cold_read.py`, `tests/test_wants_subtext.py` and
      `tests/test_whose_head.py` (Scene ▾ and Passage ▾ now start with
      Tone); `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.8 brief, the *What has changed* of C.9, C.11, C.14, C.15 and
      C.16, this file and the README). Commit rounds 61 to 67 first: several
      of these files carry their changes.
- [ ] Commit round 69: C.9 (Who knows what: `src/ai/prompts_knows.py`,
      `src/ai/who_knows.py`, `src/ui/knows_card.py`, `src/ui/knows_page.py`,
      `benchmark/characters/knows/` and `tests/test_who_knows.py` (new);
      `src/ai/character_prompts.py` (`PROMPT_MODULES` only),
      `src/ai/character_tests.py`, `src/ai/character_interview.py`,
      `src/data/answer_scores.py`, `src/ui/tests_tab.py`,
      `src/ui/tests_cards.py`, `src/ui/characters_widget.py`;
      `scripts/score_character_tests.py`, `scripts/harness_tests_tab.py`,
      `scripts/screen_harness.py`; `tests/test_tone.py`,
      `tests/test_cold_read.py`, `tests/test_wants_subtext.py` and
      `tests/test_whose_head.py` (Scene ▾ now ends with Who knows what);
      `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.9 brief, the *What has changed* of C.2, C.10 to C.18 and G.19,
      this file and the README). Commit rounds 61 to 68 first: several of
      these files carry their changes.
- [ ] Commit round 70: C.13 (Say it aloud: `src/ai/say_aloud.py`,
      `src/ui/aloud_card.py` and `tests/test_say_aloud.py` (new);
      `src/ai/character_tests.py`, `src/ui/tests_tab.py`,
      `src/ui/tests_cards.py`; `scripts/harness_tests_tab.py`,
      `scripts/screen_harness.py` (its note); `tests/test_tests_tab.py`
      (🗣 Voice ▾ now ends with Say it aloud);
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/tests_tab.md`; the C.13 brief, the *What has changed*
      of C.11, C.12, C.14 to C.18 and G.19, this file and the README).
      Commit rounds 61 to 69 first: several of these files carry their
      changes.
- [ ] Commit round 71: C.11 (Senses: `src/ai/senses.py`,
      `src/ai/prompts_senses.py`, `src/ui/senses_card.py`,
      `benchmark/characters/senses.json` and `tests/test_senses.py` (new);
      `src/ai/character_prompts.py` (one line: `PROMPT_MODULES`),
      `src/ai/character_tests.py`, `src/ui/tests_tab.py`,
      `src/ui/tests_cards.py`; `scripts/score_character_tests.py`,
      `scripts/harness_tests_tab.py`, `scripts/screen_harness.py` (its note);
      `tests/test_tone.py`, `tests/test_cold_read.py`,
      `tests/test_wants_subtext.py`, `tests/test_whose_head.py` and
      `tests/test_who_knows.py` (Senses in 🎬 Scene ▾ and 📄 Passage ▾);
      `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.11 brief, the *What has changed* of C.12, C.14 to C.18 and G.19,
      this file and the README). Commit rounds 61 to 70 first: several of
      these files carry their changes.
- [ ] Commit round 72: C.14 (Check against the facts: `src/ai/facts_check.py`,
      `src/ai/prompts_facts.py`, `src/ui/facts_card.py`,
      `benchmark/characters/facts.json` and `tests/test_check_facts.py` (new);
      `src/ai/character_prompts.py` (one line: `PROMPT_MODULES`),
      `src/ai/character_tests.py`, `src/data/answer_scores.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`;
      `scripts/score_character_tests.py`, `scripts/harness_tests_tab.py`,
      `scripts/screen_harness.py` (its note); `tests/test_tone.py`,
      `tests/test_cold_read.py`, `tests/test_wants_subtext.py`,
      `tests/test_whose_head.py` and `tests/test_who_knows.py` (Check against
      the facts at the end of 🎬 Scene ▾);
      `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.14 brief, the *What has changed* of C.12, C.15 to C.18 and G.19,
      this file and the README). Commit rounds 61 to 71 first: several of
      these files carry their changes.
- [ ] Commit round 73: C.12 (Whose narration?: `src/ai/whose_narration.py`,
      `src/ai/prompts_narration.py`, `src/ui/narration_card.py`,
      `benchmark/characters/narration.json` and `tests/test_whose_narration.py`
      (new); `src/ai/character_prompts.py` (one line: `PROMPT_MODULES`),
      `src/ai/character_tests.py`, `src/data/answer_scores.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`, `src/ui/who_card.py`;
      `scripts/score_character_tests.py`, `scripts/harness_tests_tab.py`,
      `scripts/screen_harness.py` (its note); `tests/test_tests_tab.py` (one
      line: 🗣 Voice ▾'s order); `docs/publishing/character_tests_scores.md`
      and `.json`, `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.12 brief, the *What has changed* of C.15 to C.18 and G.19, this
      file and the README). Commit rounds 61 to 72 first: several of these
      files carry their changes.
- [ ] Commit round 74: C.15 (Hook and opening, and 👁 Reader ▾:
      `src/ai/hook_opening.py`, `src/ai/prompts_hook.py`,
      `src/ui/hook_card.py`, `benchmark/characters/hook.json` and
      `tests/test_hook_opening.py` (new); `src/ai/character_prompts.py` (one
      line: `PROMPT_MODULES`), `src/ai/readiness.py` (`stored_opening`, the
      cache key in `_book_base` / `_book_key`),
      `src/ai/readiness_checks/opening.py` (`first_happening`,
      `looking_back`), `src/ai/hook_retention.py` (`beat_of`),
      `src/ai/chapter_digest.py` (`PULL_SCALE`), `src/ai/character_tests.py`,
      `src/data/answer_scores.py`, `src/ui/tests_tab.py`,
      `src/ui/tests_cards.py`; `scripts/score_character_tests.py`,
      `scripts/harness_tests_tab.py`, `scripts/screen_harness.py` (its note);
      `tests/test_cold_read.py`, `tests/test_whose_head.py`,
      `tests/test_tone.py`, `tests/test_wants_subtext.py`,
      `tests/test_who_knows.py`, `tests/test_check_facts.py` and
      `tests/test_senses.py` (the menu lines Cold read left);
      `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.15 brief, the *What has changed* of C.16 to C.18 and G.19, this
      file and the README). Commit rounds 61 to 73 first: several of these
      files carry their changes.
- [ ] Commit round 75: C.16 (Pacing and tension: `src/ai/passage_pace.py`,
      `src/ai/prompts_pace.py`, `src/ui/pace_card.py` and
      `tests/test_pacing_tension.py` (new); `src/ai/character_prompts.py` (one
      line: `PROMPT_MODULES`), `src/ai/scene_tension.py` (`spans`),
      `src/ai/senses.py` (`book_of`), `src/ai/character_tests.py`,
      `src/data/answer_scores.py`, `src/ui/tests_tab.py`,
      `src/ui/tests_cards.py`; `scripts/score_character_tests.py`,
      `scripts/harness_tests_tab.py`, `scripts/screen_harness.py` (its note);
      `tests/test_hook_opening.py` (Reader ▾'s list);
      `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.16 brief, the *What has changed* of C.17, C.18 and G.19, this file
      and the README). Commit rounds 61 to 74 first: several of these files
      carry their changes.
- [ ] Commit round 76: C.17 (Reader engagement: `src/ai/reader_engagement.py`,
      `src/ai/prompts_engage.py`, `src/ui/engage_card.py`,
      `benchmark/characters/engage.json` and `tests/test_reader_engagement.py`
      (new); `src/ai/character_prompts.py` (one line: `PROMPT_MODULES`),
      `src/ai/cold_read.py` (`reader_copy` takes its questions),
      `src/ai/character_tests.py`, `src/data/answer_scores.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`;
      `scripts/score_character_tests.py`, `scripts/harness_tests_tab.py`,
      `scripts/screen_harness.py` (its note); `tests/test_hook_opening.py` and
      `tests/test_pacing_tension.py` (Reader ▾'s list);
      `docs/publishing/character_tests_scores.md` and `.json`,
      `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.17 brief, the *What has changed* of C.18 and G.19, this file and
      the README). Commit rounds 61 to 75 first: several of these files carry
      their changes.
- [ ] Commit round 77: C.18 (Setups and payoffs: `src/ai/setups_payoffs.py`,
      `src/ai/prompts_setups.py`, `src/ui/setups_card.py`,
      `benchmark/characters/setups.json` and `tests/test_setups_payoffs.py`
      (new); `src/ai/character_prompts.py` (one line: `PROMPT_MODULES`),
      `src/ai/callbacks.py` (public names for its scans), `src/ui/facts_card.py`
      (`open_chapter`, `select_words`), `src/ai/character_tests.py`,
      `src/data/answer_scores.py`, `src/ui/tests_tab.py`, `src/ui/tests_cards.py`;
      `scripts/score_character_tests.py`, `scripts/harness_tests_tab.py`,
      `scripts/screen_harness.py` (its note); `tests/test_hook_opening.py`,
      `tests/test_pacing_tension.py` and `tests/test_reader_engagement.py`
      (Reader ▾'s list); `docs/publishing/character_tests_scores.md` and
      `.json`, `docs/publishing/screens_baseline.json` (its note),
      `docs/publishing/character_prompts.md`, `docs/publishing/tests_tab.md`;
      the C.18 brief, the *What has changed* of G.19, this file and the
      README). Commit rounds 61 to 76 first: several of these files carry
      their changes.
- [ ] Commit round 78: G.19 (the sweep for phase G: `tests/test_phase_g_sweep.py`
      (new); `src/models/project_kind.py` (`real_people`), `src/ai/dialogue_craft.py`,
      `src/ai/canon_index.py`, `src/ai/project_lookup.py`,
      `src/export/llm_context_exporter.py`, `src/ai/mlx_utils.py`,
      `src/data/check_outcomes.py`, `src/ai/claims_report.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`, `src/ui/ui_kit.py`
      (`FitLabel`, ElidedLabel's `short_text`), `src/ui/callbacks_ui.py`,
      `src/ui/series_carry_ui.py`, `src/ui/interview_chat.py`, `src/ui/kind_words.py`,
      `src/ui/submission_package_view.py`, `src/utils/ear_checks.py`,
      `src/ai/hook_retention.py`, `src/data/runtime.py`, `src/ai/readiness.py`,
      `src/ai/readiness_checks/structure.py`, `src/ai/prose_snapshot.py`,
      `src/data/talk_time.py`, `src/ai/adaptation.py`, `src/ai/proofread.py`,
      `src/ai/callbacks.py`, `src/ai/prompts_setups.py`,
      `src/ui/adapted_from_ui.py`, `src/ui/bulk_cut_chapters_dialog.py`,
      `src/ui/creativeos_settings_dialog.py`, call lines in
      `src/ui/manuscript_editor.py`; `scripts/screen_harness.py`,
      `scripts/harness_kind_sweep.py`, `scripts/kind_samples.py`,
      `scripts/harness_canon.py`, `scripts/check_project_safety.py`;
      `tests/test_tests_tab.py`, `tests/test_whose_head.py`,
      `tests/test_hook_opening.py`, `tests/test_talk_time.py`,
      `tests/test_setups_payoffs.py`, `tests/test_kind_sweep.py` (each says
      why); `docs/publishing/screens_baseline.json`, `docs/publishing/tests_tab.md`,
      `docs/publishing/miss_rates_g19.md` and `.json`; the G.19 brief, the
      *What has changed* of 8.3, C.10 and K.1, this file and the README).
- [ ] Commit round 79: K.1 (keys in the keychain: `src/config/key_store.py`,
      `src/ui/key_store_note.py`, `tests/test_keys_in_keychain.py` (new);
      `src/config/credential_manager.py`, `src/config/creativeos_config.py`,
      `src/config/ai_config.py`, `src/ai/task_server.py` (its note), call
      lines in `src/ui/settings_dialog.py` and `src/ui/main_window.py`;
      `scripts/check_project_safety.py`, `scripts/screen_harness.py`,
      `tests/conftest.py`; `docs/publishing/screens_baseline.json` (its
      note), `docs/publishing/larger_models.md`; the K.1 brief, the *What
      has changed* of L.1 and L.2, this file and the README).
- [ ] Commit round 80: D.15 (the Companion, tests apart from the
      chapter's details: `src/ui/test_result_card.py`,
      `src/ui/companion_views.py`, `tests/test_companion_views.py` (new);
      `src/ui/tests_cards.py` (`card_lines`, call lines), call lines in
      `src/ui/companion_panel.py` and `src/ui/feedback_sources.py`;
      `src/ui/left_off_ribbon.py`, `src/ui/tests_tab.py`,
      `src/ui/book_order_ui.py` (Companion for Details);
      `scripts/screen_harness.py`, `scripts/harness_tests_tab.py`;
      `tests/test_left_off_feedback.py`, `tests/test_fit_sweep_u3b.py`,
      `tests/test_who_said_it.py`, `tests/test_whose_narration.py`,
      `tests/test_whose_head.py`;
      `docs/publishing/screens_baseline.json`, `docs/publishing/tests_tab.md`;
      the D.15 brief, the *What has changed* of L.4, D.18 and D.19, this
      file and the README).
- [ ] Commit round 81: D.16 (the AI sidebar is called Chat: words in
      `src/ui/main_window.py` (call lines only), `src/ui/chat_widget.py`,
      `src/ui/interview_chat.py`, `src/ui/tests_tab.py`,
      `src/ui/chapter_planner_widget.py`, `src/ui/draft_editor_window.py`,
      `src/ui/outline_panel.py`; `tests/test_chat_names.py` (new);
      the screens' descriptions in `scripts/screen_harness.py` and
      `scripts/harness_tests_tab.py`; `README.md`,
      `docs/AI_AGENTS_GUIDE.md`; the D.16 brief, the *What has changed*
      of D.17 and D.18, this file and the README).
- [ ] Commit round 82: D.17 (the chapter outline lives in the Planner:
      `src/ui/planner_outline.py` (new), `src/ui/outline_panel.py`,
      `src/ui/chapter_planner_widget.py`, `src/ui/main_window.py` and
      `src/ui/manuscript_editor.py` (call lines only),
      `src/ui/companion_panel.py`, `src/ui/planner_main_button.py`;
      `tests/test_outline_in_planner.py` (new), `tests/test_chat_names.py`,
      `tests/test_kind_sweep.py`; `scripts/screen_harness.py`,
      `scripts/harness_kind_sweep.py`,
      `docs/publishing/screens_baseline.json`; the D.17 brief, the *What
      has changed* of D.18 and D.19, this file and the README).
- [ ] Commit round 83: D.18 (Chat joins the side panel, and the separate
      sidebar goes: `src/ui/chat_side.py` (new), `src/ui/main_window.py`
      and `src/ui/manuscript_editor.py` (call lines and removals only),
      `src/ui/screen_groups.py`, `src/ui/planner_outline.py`,
      `src/ui/interview_chat.py`, `src/ui/prose_profile_chapter.py`,
      `src/ui/draft_editor_window.py`, `src/ui/chat_widget.py`;
      `tests/test_chat_side_panel.py` (new), `tests/test_chat_names.py`,
      `tests/test_outline_in_planner.py`, `tests/test_left_off_feedback.py`,
      `tests/test_next_fixes.py`; `scripts/screen_harness.py`,
      `docs/publishing/screens_baseline.json`;
      the D.18 brief, the *What has changed* of D.19, this file and the
      README).
- [ ] Commit round 84: D.19 (Review's results in the Companion:
      `src/ui/review_cards.py` (new), `src/ui/analysis_menu.py`,
      `src/ui/companion_views.py`, `src/ui/companion_panel.py`,
      `src/ui/manuscript_editor.py` (call lines only);
      `tests/test_review_cards.py` (new), `tests/test_analysis_reports.py`,
      `tests/test_retire_trial_screens.py`, `tests/test_companion_views.py`,
      `tests/conftest.py`;
      `scripts/harness_tests_tab.py`, `scripts/screen_harness.py`,
      `docs/publishing/screens_baseline.json`; the D.19 brief, the *What
      has changed* of L.2, L.4 and L.7, this file and the README).
- [ ] Commit round 85: D.20 (the whole side panel on every screen:
      `src/ui/panel_away.py` (new), `src/ui/chat_side.py`,
      `src/ui/screen_groups.py` (one call line);
      `tests/test_panel_every_screen.py` (new),
      `tests/test_chat_side_panel.py`; `scripts/harness_panel_away.py`
      (new), `scripts/screen_harness.py`,
      `docs/publishing/screens_baseline.json`; the D.20 brief, the *What
      has changed* of L.4, this file and the README).
- [ ] Commit round 86: L.1 (any task on any model:
      `src/ai/task_model.py` (new), `src/ai/default_models.py` (new),
      `src/ai/task_llm.py`, `src/config/creativeos_config.py`,
      `src/ui/task_server_dialog.py`, `src/ui/per_task_model_picker.py`,
      `src/ui/scorecard_widget.py`, `src/ui/tests_tab.py`,
      `src/ui/rephrase_dialog.py`, `src/ui/characters_widget.py`,
      `src/ui/world_word_dialog.py`, `src/ai/field_synthesizer.py`,
      `src/ui/export_summary_dialog.py`, `src/ui/plot/plot_manager.py`,
      `src/ui/creativeos_settings_dialog.py`; call lines only in
      `src/ui/main_window.py`, `src/ui/manuscript_editor.py` and
      `src/ui/settings_dialog.py`; `tests/test_any_task_on_any_model.py`
      (new); the L.1 brief, the *What has changed* of L.2, L.3, L.4, L.6
      and L.7, this file and the README).
- [ ] Commit round 87: L.2 (the server as a connection:
      `src/ai/box_route.py` (new), `src/ai/server_profiles.py` (new),
      `src/ui/server_notice.py` (new), `src/ai/task_server.py`,
      `src/ai/model_server.py`, `src/ai/task_model.py`,
      `src/ai/voice_naming.py`, `src/ui/task_server_dialog.py`,
      `src/ui/model_notice.py`, `src/ui/per_task_model_picker.py`,
      `scripts/screen_harness.py`; `tests/test_server_as_connection.py`
      (new), `tests/test_one_model_at_a_time.py` (one line); the L.2 brief,
      the *What has changed* of L.3, L.4, L.6, L.7, 8.1b and 8.3, this file
      and the README).
- [ ] Commit round 88: L.3 (prompt size by the model:
      `src/ai/model_profile.py` (new), `src/ai/chapter_analysis_agent.py`
      (call lines), `src/ai/voice_naming.py`, `src/ai/submission_package.py`,
      `src/ui/task_server_dialog.py`, `src/ui/scorecard_model_run.py`,
      `src/ui/scorecard_widget.py`, `scripts/screen_harness.py`,
      `docs/publishing/screens_baseline.json` (its notes only);
      `tests/test_prompt_size_by_model.py` (new); the L.3 brief, the *What
      has changed* of 8.3, L.4 and L.7, this file and the README).
- [ ] Commit round 89: L.7 (every request fits its model:
      `src/ai/context_budget.py` and `src/ai/chat_fit.py` (new),
      `src/ai/llm_client.py`, `src/ai/task_server.py`,
      `src/ai/server_profiles.py`, `src/ai/character_tests.py`,
      `src/ai/character_interview.py`, `src/ai/proofread.py`,
      `src/ai/editorial_letter.py`, `src/ai/chapter_digest.py`,
      `src/ai/scene_tension.py`, `src/ui/task_server_dialog.py`,
      `src/ui/interview_chat.py`; call lines in `src/ui/main_window.py`,
      `src/ui/chapter_planner_widget.py` and `src/ui/plot/plot_manager.py`;
      `tests/test_every_request_fits.py` (new); the L.7 brief, the *What has
      changed* of L.4, L.6, L.5, 8.1b, 8.3, P.7 and C.10, this file and the
      README).
- [ ] Commit round 90: L.4 (a second reading: `src/ai/second_reading.py`
      and `src/ui/second_reading_ui.py` (new), `src/ai/character_tests.py`,
      `src/ui/tests_tab.py`, `src/ui/tests_cards.py`,
      `src/ui/test_result_card.py`, `scripts/check_project_safety.py`,
      `scripts/harness_tests_tab.py`, `scripts/screen_harness.py`,
      `docs/publishing/screens_baseline.json` (its notes only);
      `tests/test_second_reading.py` (new); the L.4 brief, the *What has
      changed* of L.6, L.5 and 8.3, this file and the README).
- [ ] Commit round 91: L.6 (before anything goes online:
      `src/ai/own_machines.py` and `scripts/harness_online.py` (new),
      `src/ai/llm_client.py`, `src/ai/task_server.py`, `src/ai/task_llm.py`,
      `src/ai/default_models.py`, `src/ai/character_tests.py`,
      `src/ai/second_reading.py`, `src/ai/model_profile.py`,
      `src/ai/readiness.py`, `src/ui/project_kind_row.py`,
      `src/ui/kind_words.py`, `src/ui/tests_tab.py`,
      `src/ui/scorecard_model_run.py`, `src/ui/scorecard_widget.py`,
      `scripts/check_project_safety.py`, `scripts/screen_harness.py`,
      `docs/publishing/screens_baseline.json` (its notes only);
      `tests/test_before_online.py` (new), `tests/test_any_task_on_any_model.py`
      (the silent-server tests); the L.6 brief, the *What has changed* of
      8.1b, 8.3, L.5, P.7 and C.10, this file and the README).
- [ ] Commit round 92: S.2 (before the box pieces: `src/ai/task_server.py`,
      `src/ai/context_budget.py`; `tests/run_guards.py` and
      `tests/test_before_the_box.py` (new), `tests/conftest.py`,
      `tests/test_server_as_connection.py` (one test); the S.2 brief, the
      *What has changed* of 8.1b, 8.3, L.5, P.7 and C.10, this file and the
      README).
- [ ] Commit round 93: 8.1b (the job queue: `src/data/job_store.py`,
      `src/ai/book_check_job.py`, `src/ui/job_queue.py`,
      `scripts/harness_jobs.py` and `tests/test_job_queue.py` (new);
      `tests/test_reader_engagement.py` (one test);
      `src/ai/readiness.py` (`land`), `src/ai/own_machines.py`
      (`for_project`), `src/ai/task_server.py` (`for_job`, `last_failure`,
      `tasks_held`), `src/ai/box_route.py` (`number`, `elapsed`),
      `src/ui/scorecard_widget.py`, `src/ui/main_window.py` (two call lines),
      `scripts/screen_harness.py`, `scripts/check_project_safety.py`,
      `tests/conftest.py`, `docs/publishing/screens_baseline.json`; the 8.1b
      brief, the *What has changed* of 8.3, L.5, P.7 and C.10, this file and
      the README).
- [ ] Commit round 94: 8.3 (server prompts, measured:
      `src/ai/model_profile.py` (`is_large`, `chapter_words`,
      `WHOLE_CHAPTER`), `src/ai/story_read.py`, `src/ai/chapter_digest.py`,
      `src/ai/scene_tension.py`; `scripts/measure_server_prompts.py`,
      `tests/test_server_prompts.py`, `docs/publishing/server_prompts.md` and
      `docs/publishing/server_prompts_runs/` (new); the 8.3 brief, the *What
      has changed* of L.5, P.7 and C.10, this file and the README).
- [ ] Commit round 95: L.5 (read once, used by all:
      `src/ai/read_for_tests.py`, `src/ui/read_once_ui.py`,
      `scripts/measure_read_once.py`, `tests/test_read_once.py` (new);
      `src/data/job_store.py`, `src/ui/job_queue.py`,
      `src/ui/scorecard_model_run.py`, `src/ui/scorecard_widget.py`,
      `src/ai/character_tests.py`, `src/ai/character_prompts.py`,
      `src/ai/chapter_digest.py`, `src/ai/who_knows.py`,
      `src/ai/facts_check.py`, `src/ai/prompts_knows.py`,
      `src/ai/prompts_facts.py`, `src/ui/tests_tab.py`,
      `src/ui/tests_cards.py`, `scripts/check_project_safety.py`,
      `scripts/harness_tests_tab.py`, `scripts/screen_harness.py`,
      `scripts/score_character_tests.py`;
      `docs/publishing/character_tests_scores.md`, the two
      `server_prompts_runs/2026-11-30-read-once-*.json`; the L.5 brief, the
      *What has changed* of P.7 and C.10, this file and the README).
- [ ] Commit round 96: P.7 (reader's eye for the whole book:
      `src/ai/reader_eye.py`, `src/ai/readiness_checks/reader.py`,
      `scripts/harness_reader_eye.py`, `scripts/measure_reader_eye.py`,
      `tests/test_reader_eye.py` (new); `src/ai/companion.py`,
      `src/ai/readiness_checks/__init__.py`, `src/ai/readiness.py`,
      `src/ai/editorial_letter.py`, `src/data/job_store.py`,
      `src/ui/job_queue.py`, `src/ui/scorecard_model_run.py`,
      `src/ui/scorecard_widget.py`, `src/ui/companion_panel.py`,
      `src/ui/feedback_sources.py`, `scripts/screen_harness.py`,
      `scripts/check_project_safety.py`; `tests/test_checks_by_kind.py` and
      `tests/test_prompt_size_by_model.py` (one line each, see the Tests
      line); the two `server_prompts_runs/2026-11-30-reader-eye-*.json`; the
      P.7 brief, the *What has changed* of C.10, this file and the README).
- [ ] Commit round 97: C.10 (relationships across the book:
      `src/ai/relations.py`, `src/ai/prompts_relation.py`,
      `src/ui/relation_page.py`, `scripts/harness_relations.py`,
      `scripts/measure_relations.py`, `tests/test_relations.py` (new);
      `src/ai/character_prompts.py`, `src/ai/character_tests.py`,
      `src/data/answer_scores.py`, `src/data/job_store.py`,
      `src/ui/job_queue.py`, `src/ui/characters_widget.py`,
      `scripts/screen_harness.py`, `scripts/check_project_safety.py`;
      `tests/test_prompt_size_by_model.py` (one line, see the Tests line);
      the four `server_prompts_runs/2026-11-30-relations-*.json`;
      `character_prompts.md` (prompt 14), `tests_tab.md`; the C.10 brief,
      this file and the README).
- [ ] Commit round 98: the try against the box (`src/ai/model_server.py`
      (`_request`: a connection that never opens is "unreachable"),
      `src/ai/task_server.py` (`known_names`; the stand-in named with its
      address), `tests/test_box_try.py` (new); the Outcomes of V.6, L.1, L.2
      and L.3, this file and the README).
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
      *Answered 28 Nov, the recommendations: (a) the short words are
      right. (b) fold the log behind "Log ▸". (c) keep one Smart Pick,
      beside the Check buttons. (d) restyle the Close button. (b) to
      (d) are piece S.1.*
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
      *Answered 28 Nov, the recommendations: (a) draw them plain
      (S.1). (b) no: a folded log stays folded. (c) right: Send stays
      plain, Save is that screen's coloured button.*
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
      *Answered 28 Nov, the recommendations: (a) the rerun is run by
      the session once piece M.1 (one model at a time) is built, so
      the app need not be closed. (b) as built. (c) yes:
      LanguageTool's comma suggestions are the writer's choice (S.1).
      (d) keep, and look again after (a). (e) yes: three unknown words
      in a row are a foreign phrase (S.1).*
      *Rerun 28 Nov (step 4, after M.1), Cydonia, 3 passages with 21
      mistakes, with LanguageTool: caught 16 of 21 (76%) with the rules
      alone and with the model, as on 27 Nov. Clean passages: 0.99 flags
      per 1,000 words with the rules alone, 2.98 with the model (27 Nov:
      3.97 and 3.97). After S.1 the rules alone are now cleaner than
      with the model: what the model adds on clean prose is its tense
      slip on present-tense speech ("doesn't") and colon-to-full-stop.
      Story: 2 of 3 (4 findings on the clean book, was 2); structure 3
      of 4. Report: miss_rates_model_28nov.md. See the new question "P.5
      after the rerun".*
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
      *Answered 28 Nov, the recommendations: (a) enough. (b) keep. (c)
      enough.*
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
      *Answered 28 Nov, the recommendations: all as built; (b) was
      done by F.15's sweep.*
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
      *Answered 28 Nov, the recommendations: all as built: (a) keep,
      (b) keep, (c) left to F.11 and F.12 (done), (d) enough until
      asked.*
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
      *Answered 28 Nov, the recommendations: (a) keep. (b) wait for
      the first check or export that uses a house style. (c) yes. (d)
      yes: "Switch it off" on the card for every check (S.1). (e) done
      by F.15; real scoring now comes from the writer's own answers
      (piece M.2).*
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
      *Answered 28 Nov, the recommendations: all as built. (A
      manuscript's own kind, G.1, may bring a season its own target
      later.)*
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
      *Answered 28 Nov, the recommendations: (a) keep both. (b) yes:
      count it as one group (S.1). (c) keep. (d) done by F.15.*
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
      *Answered 28 Nov, the recommendations: (a) yes: add it to the
      manuscript rows; the one test may change to "every old entry is
      there" (S.1). (b) yes: keep each video's own sound under the
      voice-over (S.1). (c) no. (d) accepted.*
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
      *Answered 28 Nov, the recommendations: (a) no: keep the card as
      the way in. (b) keep them listed. (c) the marks are accepted;
      both stay off, and may earn their way on from the writer's own
      answers (M.2). (d) not now. (e) done (F.9's Say it as, used from
      F.15).*
      *M.2 built (round 43): Hard to say and Could be misheard are offered
      as trials on a script's next-fix card and earn their way on (or off)
      from your answers; the marks need no further agreement.*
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
      *Answered 28 Nov, the recommendations: (a) no: the report is
      enough. (b) yes: offer the lede and kicker to articles as
      measures, unticked (S.1), scored from use (M.2). (c) keep them
      shown as measures. (d) not now. (e) the marks are accepted; the
      model's judgement was scored in round 38b (73% and 82%) and is
      scored from the writer's answers from M.2 on.*
      *M.2 built (round 43): the marks and the model's
      judgement are answered by the app: Right · Not right
      on each line of the Hook report, and your own answers to the flags are now counted per kind (Revise ▸ Prose
      Profile ▸ Checks shows each figure), so no passages need marking
      or handing over and the marks need no further agreement.*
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
      *Answered 28 Nov, the recommendations: (a) left to F.12 (done).
      (b) done by F.15. (c) not now. (d) captions and the teleprompter
      text are now piece G.4. (e) done by F.15.*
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
      *Answered 28 Nov, the recommendations: (a) keep it at the top
      and count it as one group (S.1). (b) as built. (c) done in F.8.
      (d) as built.*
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
      *Answered 28 Nov, the recommendations: (a) as built. (b) as
      built. (c) not now; the model's claims stay in the report (27%
      in the last run) until the writer's answers say otherwise (M.2).
      (d) the marks are accepted: a quoted sign is first-hand, and a
      bare year for a well-known event is common knowledge. No
      passages need handing over: scoring on real text comes from the
      writer's own answers (M.2); the model rerun is run by the
      session after M.1. (e) done by F.15.*
      *M.2 built (round 43): the real articles and the marks
      are answered by the app. Your
      own answers to the flags are now counted per kind (Revise ▸ Prose
      Profile ▸ Checks shows each figure), so no passages need marking
      or handing over and the marks need no further agreement.*
      *Rerun 28 Nov (step 4, after M.1), Cydonia: the model's claims 7
      right of 27 (26%; 27 Nov 27%); it found 7 of the 11 plain claims
      the patterns cannot. Below four in five: the model's claims stay
      in the Claims report only, as answered. The pattern check: 22 of
      24 right (92%), none on clean passages; its two "wrong" are the
      two marks you accepted ("in 1945", the quoted sign).*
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
      *Answered 28 Nov, the recommendations: (a) as built. (b) hide
      Generate for a real person, keep the rest (S.1). (c) as built.
      (d) the marks are accepted; real scoring through M.2. (e) Read
      Aloud and the package done by F.15; the dates go to the model
      only after it is measured.*
      *M.2 built (round 43): the real passages and the marks
      are answered by the app. Your
      own answers to the flags are now counted per kind (Revise ▸ Prose
      Profile ▸ Checks shows each figure), so no passages need marking
      or handing over and the marks need no further agreement.*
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
      *Answered 28 Nov, the recommendations: all as built; (d) not
      now. The lede and kicker: see F.6 (b).*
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
      *Answered 28 Nov, the recommendations: (a) to (d) as built; (c)
      the hover was done by F.15.*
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
      *Answered 28 Nov, the recommendations: (a) yes, later, all keys
      together: piece K.1 (after phase G). (b), (c), (d) as built.*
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
      *Answered 28 Nov, the recommendations: (a) agreed as the kinds'
      figures, and the two right-click menus are counted as one group
      each (S.1). (b) right. (c) right. (d) as built until a house
      style is added.*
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
      *Answered 28 Nov, the recommendations: yes to all four.*
- [ ] **What needed you, turned into features (28 Nov).** Three requests
      asked you to do work the app should do: close the app before a
      model measurement, mark test passages, and hand over real scripts
      and articles. Proposed instead: (1) one model at a time, enforced
      by the app (piece M.1); (2) checks scored from your own answers to
      their flags, per kind (M.2); (3) a model's notes scored the same
      way, per model (M.2).
      *Answered 28 Nov: accepted, with every open recommendation. Pieces
      S.1 (the small changes), M.1 and M.2 are built after G.1 and before
      G.2; K.1 (keys in the keychain) after phase G. README decision 20.*
      *M.1 built (round 42) and M.2 built (round 43): "give real passages"
      and "agree the marks" are answered by the app from your own answers
      (section 1, "Checks scored from your answers").*
- [ ] **G.1, a kind for each manuscript: three choices (28 Nov, round 40).**
      (a) **Prose Profile's Kind row stays the project's.** With a season
      of its own kind open, the row still shows and changes the project's
      kind, and a line under it names the season's kind and points to the
      tree's right-click ▸ Kind; the Words under it are the season's kind's.
      The other way would be a row that changes the open manuscript's kind,
      which makes the project's kind hard to reach. Right? Recommended:
      as built. (b) **＋ New novella… starts on the project's kind**, as
      the brief says, even when the open manuscript is a podcast season
      (the tree's row then reads "＋ New season…" but the box chooses
      Novel). Start it on the open manuscript's kind instead? Recommended:
      yes, the open manuscript's kind (a small change in
      `manuscript_kind_ui.NameAndKind`). (c) **Only a saved project** can
      give a manuscript its own kind (the entry lives in the file beside
      the project; an unsaved project shows Kind ▸ greyed with "Save the
      project first"). Right? Recommended: yes.

- [ ] **S.1, small changes: five choices (28 Nov, round 41).** (a)
      **"Switch it off" is still never offered for spelling or overused
      words** on the next-fix card (decision 3: they stay on); every other
      check now has it. Right? Recommended: yes. (b) **A foreign phrase gets
      no note at all** (the brief allowed one quiet note at most): three or
      more unknown words in a row are simply not underlined. Add a note?
      Recommended: no; spelling is now 79% right (15 of 19), just under
      four in five, and M.2 will score it from your answers. (c) **The
      videos' own sound** plays at 0.3 (about −10 dB) under a voice-over and
      at full level with none; the tick is on each time the editor opens
      (not remembered). Right? Recommended: yes; say if it is too loud or
      quiet. (d) **A manuscript's video** shows under the Studio's All
      chapters and gives the manuscript's row no ▶ mark (a chapter's does).
      Add the mark? Recommended: not now (the row's menu says ▶ Video ▸).
      (e) **Lede & Kicker asks no model** for an article (the model was
      scored on scripts only). Right? Recommended: yes, until M.2 scores
      it.

- [ ] **M.1, one model at a time: four choices (28 Nov, round 42).** (a)
      **Where the wait shows:** in the main window's status bar, with
      Cancel, for every model action (the one place every action's
      progress reaches), not in each action's own progress row. Right?
      Recommended: yes; a wait is rare and short-lived. (b) **The idle
      time is 60 seconds**: the app lets go of its model after a minute
      with no request while a script waits (and loads it again, 10 to
      40 s, on your next use). Right? Recommended: yes. (c) **Only the
      MLX model takes the lock:** a Hugging Face (transformers) model run
      on this computer does not. Add it? Recommended: not now (on this
      Mac the on-device models are MLX); say if you use transformers
      models. (d) **CLAUDE.md** still says "Until piece M.1 is built, a
      real on-device model run also needs the app closed: ask the writer
      first." It is your file, so the session left it. Change the line to
      "A real on-device model run waits for the model (one model at a
      time, M.1); never alongside the tests"? Recommended: yes.
- [ ] **P.5 after the rerun (28 Nov): stop asking the model for tense
      slips and colons?** You answered P.5 (d) "keep, and look again after
      the rerun". The rerun (above) shows the model now adds false alarms
      on clean prose (2.98 per 1,000 words against the rules' 0.99), all
      of them its tense slip on present-tense speech and its colon to full
      stop, and catches nothing more. Stop asking the model for those two
      (it still judges the rules' flags)? Recommended: yes, as a small
      change; rerun the measurement after it.
      *Answered 29 Nov: stop them. Done in G.19, with the measurement
      rerun after it.*
      *Done in G.19 (round 78) and measured: Cydonia 24B, 3 passages with 21 mistakes, with LanguageTool and its n-gram data (`docs/publishing/miss_rates_g19.md`; `miss_rates.md` untouched). Before (28 Nov, the P.5 rerun): caught 16 of 21 (76%) with the rules alone and with the model; flags on the untouched passages 0.99 per 1,000 words with the rules alone, 2.98 with the model (every extra one a tense slip or a colon). After (29 Nov): rules alone the same (16 of 21, 0.99); with the model 0.99 per 1,000 words on the untouched passages (its one flag a rule it kept, "Oldring"), so the model adds no false alarm now; caught 15 of 21 (71%): the model let go of one subject–verb agreement and one missing word the rules had flagged, and caught one quite/quiet they missed (model results vary from run to run). The rest of the run: contradictions 2 of 3, across formats 6 of 11 with the model, planted structure flaws 3 of 4.*
- [ ] **M.2, checks scored from your answers: six choices (28 Nov, round
      43).** (a) **When a check is toned down.** The brief says below four
      in five; your answer to 4.3 was "under two in five, keep these
      figures", and a store from before must tone the same checks. Built:
      a Novel keeps 4.3's two in five; a script's and an article's checks
      (new, nothing to change under you) are toned down below four in
      five, with the figure stated. Use four in five for Novels too?
      Recommended: no, keep your 4.3 answer for Novels. (b) **The model's
      "promise not kept" is a note again** until that model has 20 of
      your answers at four in five (F.15 had made it an issue from the
      samples' 82%). Right? Recommended: yes (decision 20: a model's note
      becomes an issue only from your answers). (c) **The trial offer**
      ("Try “Hard to say” on this episode?") stays on the card's status
      line until you choose Try it or No thanks; nothing is stored before,
      so if you never answer it is offered again next time. Right?
      Recommended: yes. (d) **A Hook report measure that earns its place**
      (20 answers, four in five right) becomes an issue by itself, with
      the figure in the report, rather than being offered with a click;
      Lede & Kicker is not offered as a trial (its unticked box in Reports
      to run is the way in). Right? Recommended: yes. (e) **Scored by
      family**: Video series and Podcast count together as "your
      scripts", Editorial series and Journalism as "your articles" (20
      answers come sooner). Score each of the five kinds apart instead?
      Recommended: as built. (f) **An edit by hand counts** only for the
      flag on the next-fix card; typing over an underlined flag in the
      editor with the card elsewhere is not counted (the flag simply goes).
      Recommended: as built.

- [ ] **G.2, Adapted from: five choices (28 Nov, round 44).** (a) **Where
      it is offered:** only in a hybrid project (a manuscript of another
      kind, G.1) or on a part that already has a link. A Novel with
      novellas, or a Podcast with two seasons, sees nothing new. Offer it
      in any project with more than one manuscript? Recommended: as
      built; say if you adapt between manuscripts of one kind. (b) **The
      note names the source by its title** ("“The Pier” (Night Shift)
      changed since this episode was written"), not "Chapter 2", so a
      podcast's screens show no novel words (the F.15 sweep's check); the
      tree's hover gives both ("Adapted from Chapter 2 “The Pier”"). Right?
      Recommended: yes. (c) **One pick per right-click:** ticking a part
      in Adapted from ▸ closes the menu (as Move to ▸ does), so an episode
      made from three chapters takes three right-clicks. A box with tick
      boxes instead? Recommended: as built (no new box); say if you link
      many at once. (d) **The saved copy is kept:** Show what changed
      uses the chapter's own saved copies (`backup_*.md`), which the app
      prunes after a few saves or 14 days; a copy a link points at is now
      never pruned (nothing new is stored for this). If the text from then
      was never saved (linked, then changed before the next save), it says
      it can't be shown and offers Mark as reviewed. Right? Recommended:
      yes. (e) **Bulk Cut Chapters and Drop novella** don't mention links:
      the links of the parts they remove stay in `kind.json`, unread and
      not shown (a restored checkpoint finds them again). Say so in their
      questions and drop them, as the single Delete does? Recommended: yes,
      in G.19's sweep.

- [ ] **G.15, One release calendar: four choices (28 Nov, round 45).**
      (a) **The choice is not remembered** between sessions: the series
      page opens on This manuscript each time (nothing is stored; while
      the app is open it stays as you left it). Remember it per project
      (one small key in `kind.json`)? Recommended: as built; say if you
      keep going back to Everything. (b) **The `.ics` event's name** is
      the part's title and its manuscript's ("Low Tide (The Fall)"), as
      two formats of one story often share a title; the brief said titles
      only. Right? Recommended: yes (still no text, notes or links). (c)
      **Where it shows:** only when the status columns are on and two or
      more manuscripts have parts; a Novel with novellas sees it once its
      columns are turned on. Offer it with the columns off too?
      Recommended: as built (the calendar is the series page's). (d)
      **A list, not a month grid:** the calendar is a table by date; a
      month view would be a new screen. Recommended: as built; the `.ics`
      file shows the dates in any calendar app.

- [ ] **G.13, A voice for each format: four choices (28 Nov, round 46).**
      (a) **Three voices, not five:** Video series and Podcast share the
      spoken voice, Editorial series and Journalism the article voice (as
      M.2 scores them), so a podcast with a video season has one voice,
      as before. Read each of the five kinds apart? Recommended: as built
      (more text per voice, and the same way you speak in both). (b)
      **Read for is offered in a one-kind Podcast or Video series** too,
      wherever the scripts have two or more speakers (the brief: "offered
      when a script has two or more"), so the Prose Profile of your podcast
      projects gains the Your voice row. Right? Recommended: yes; nothing
      changes until you choose a speaker. (c) **The voice groups and
      model-made profiles of the Training Studio** (V.2–V.6, from rated
      rewrites across projects) are not split by kind; a spoken group forms
      by itself once spoken rewrites are rated. Split them by kind?
      Recommended: as built (decision 8 keeps ratings shared, grouped by
      voice). (d) **A spoken season's model reading is made again once**
      in a hybrid project (its sample is now what is said, without labels
      and cues), at its next Critique with a model; the novel's is
      untouched. Right? Recommended: yes.

- [ ] **G.12, One canon across formats: six choices (28 Nov, round 47).**
      (a) **A model's note across formats never becomes an issue**, even
      at 20 answers and four in five: its figure is shown, but the note
      stays out of the readiness figure. Let it count once scored?
      Recommended: yes, as a small follow-up (it needs the story checks to
      count notes when the result is drawn, not when it is stored).
      (b) **Novellas of one kind are not read against each other** (a
      Novel with novellas and no Adapted from links): doing so would read
      every chapter of your two projects' novellas again once with the
      model. Read them too? Recommended: not now; offer it for G.16's
      series tools, where a series of novels is the point. (c) **The
      spoiler guard uses dates only**, not the tree's order (a season
      usually runs alongside the novel). Right? Recommended: yes.
      (d) **Meant counts as right** for a spoiler (the guard found a real
      give-away), unlike Meant on a flag (M.2 counts it as not right).
      Right? Recommended: yes. (e) **The notes show only in the
      Critique's list**, not on the tree's hover, the series page or the
      Companion's card. Add a quiet line on the series page ("2 possible
      spoilers")? Recommended: yes, beside G.2's "changed since" note,
      if you find yourself looking for them there. (f) **The spoiler guard found
      neither planted spoiler with Cydonia's facts** (0 of 2; 2 of 2 with
      the test's facts), though it raised nothing wrongly. Recommended:
      keep it as notes and let your answers score it; if it stays quiet
      on real give-aways, a follow-up can ask the model whether a part
      states a later fact (one request per dated part).

- [ ] **C.1 to C.3: which Skyfall (28 Nov).** Hugging Face has no
      mlx-community 4-bit Skyfall. Planned: **Skyfall 31B v4.2**, 4-bit
      MLX (`darthcrawl/skyfall-31b-v4.2-mlx-4bit`, about 18 GB; TheDrummer's
      newest, on Mistral's Magistral Small 2509, April 2026). The older
      **Skyfall 36B v2** (Mistral Small 2501) has a 4-bit MLX copy
      (`janboe91/Skyfall-36B-v2-mlx-4Bit`) with fewer downloads. Both are
      conversions by individuals, not mlx-community. Recommended: v4.2;
      say if you use v2 already and it should be listed too.
      *Answered 28 Nov: Skyfall 31B v4.2
      (`darthcrawl/skyfall-31b-v4.2-mlx-4bit`), as recommended.*
      *Later, 28 Nov: "i don't have room for skyfall. my remote server
      (we will do this later) is clogged on qwen 3.8." Skyfall stays in
      the download list but is not downloaded or measured; the Tests
      tab, the interview and the Emotion report are measured with
      Cydonia only. The server work (and V.6 against it) comes later.*
- [ ] **C.1 to C.3: the prompts (28 Nov).** The seven prompts are in
      [character_prompts.md](character_prompts.md) for you to read before
      C.1 is built: the emotion list (twelve, with "longing" and "flat"),
      strength 0 to 5, quotes checked against the text, only facts known
      by then, the interview's rules, and Suggestions keeping each
      character's feeling. Change anything there. Recommended: as written;
      C.1 measures them on marked passages for Cydonia and Skyfall.
      *Answered 28 Nov: the prompts are fine, as written.*
- [ ] **C.1: a fifth tab on Write's ribbon.** Tests after Draft raises
      Write's inner tabs from 4 to 5 (rule 13), as you asked. Agreed?
      Recommended: yes (no button is added to the other tabs).
      *Answered 28 Nov: agreed: "fifth tab is perfect"; Write's inner
      tabs 4 → 5.*
- [ ] **C.4 to C.7: more tests, and the rules without a model (28 Nov).**
      You asked which other tests a model like Skyfall or Cydonia can
      help with, and for rules so they work with no model.
      [tests_tab.md](tests_tab.md) has both; the prompts are 8 to 11 in
      [character_prompts.md](character_prompts.md); README decision 22.
      Six choices. (a) **Four more tests:** **Who said it?** (C.4: the
      speaker tags hidden, can the voices be told apart; a figure beside
      chance, with no model too), **Whose head?** (C.5: each paragraph's
      point of view and its slips), **Cold read** (C.6: what a first
      reader understands from the page alone, for every kind, articles
      included), **Wants and subtext** (C.7: what each speaker wants,
      says and leaves unsaid). Build them? Recommended: all four, after
      C.3 and before G.19, so the sweep covers them; drop any you would
      not use. (b) **One more button:** they go into Voice ▾ and a new
      **🎬 Scene ▾**, so the Tests tab has five buttons, not four, plus the
      Model line. Agreed? Recommended: yes (Write's other tabs
      unchanged). (c) **The rules without a model (T1 to T11)** bind
      every test on the tab, C.1 to C.3 included: always a plain result
      (a scan, your own notes and measures, or a test you answer), never
      an empty card or an error box; a model that fails gives the plain
      result with one sentence why. Agreed? Recommended: yes; C.1 is not
      built yet, so it starts with them. (d) **When a scan is shown:**
      only when it is right at least **two in five** on the marked
      passages, lower than the four in five for a check, because a scan is
      named as a scan and never counts toward readiness. Agreed?
      Recommended: yes. (e) **Scans are not stored** (they are made again
      in milliseconds), and a "Try it yourself" score only when you press
      Keep the score. Agreed? Recommended: yes, so a project gains
      nothing on disk from a test run without a model. (f) **Left out:**
      a relationship between two characters across the whole book (it
      needs the book read, the server's work), tone, "who knows what",
      and "rewrite in their voice" (the Improve window's work). Add the
      relationship test with the server pieces? Recommended: yes, beside
      P.7.
      *Answered 28 Nov, for (f): "the remote server is fine for analyzing
      a relationship. can we show assumptions for the given chapter
      though? include who knows what. rewriting a passage does belong in
      the improve window. tone is separate from emotion. tone is more
      about a passage and emotion is about character emotional state."
      Added: [C.8 Tone](pieces/120-C.8-tone.md), [C.9 Who knows
      what](pieces/121-C.9-who-knows-what.md) (the chapter's assumptions
      included), [C.10 Relationships across the
      book](pieces/122-C.10-relationships-across-the-book.md) (on the
      server, not built yet); rewriting stays in the Improve window.
      (a) to (e) still open.*
      *Answered 28 Nov (later), (a) to (e): "take the recommendations":
      build all four (C.4 to C.7) after C.3 and before G.19; the 🎬 Scene
      ▾ button; the rules T1 to T11 bind every test, C.1 to C.3
      included; a scan is shown only at two in five or better; scans are
      not stored.*
- [ ] **C.8 to C.10: three small choices (28 Nov).** (a) **Where Tone
      and Who knows what go:** both in 🎬 Scene ▾, Who knows what below a
      line because it reads the whole chapter, not the highlight; for
      Editorial series, Journalism and a true story the menu is
      📄 Passage ▾ with Tone and Cold read. Agreed? Recommended: yes (no
      more buttons). (b) **＋ Note who knows…** on the Who knows what
      card saves the line you type ("Mara was told about the will by
      Jonah") as a story-memory entry, so the card stops asking. Agreed?
      Recommended: yes; it is your typing, into the store every model
      tool already reads. (c) **Relationships across the book before the
      server arrives:** C.10 could also run on Cydonia or Skyfall, chapter
      by chapter, as a long background job (its time, measured from the
      model's speed, shown before it starts).
      Offer that? Recommended: not until the server is here; until then
      the character's page shows the plain view (the chapters they share,
      how often they speak to and about each other, and C.9's lines about
      the other).
      *Answered 28 Nov: the recommendations: (a) both in 🎬 Scene ▾ (📄
      Passage ▾ for articles and true stories); (b) ＋ Note who knows…
      saves to story memory; (c) C.10 waits for the server; until then
      the plain view on the character's page.*
- [ ] **C.11 to C.18: eight more tests (28 Nov).** *Asked for 28 Nov:
      "i like the four, reader engagement, setups and payoffs, pacing
      and tension, hook and opening."* Written as briefs:
      [Senses](pieces/123-C.11-senses.md), [Whose
      narration?](pieces/124-C.12-whose-narration.md), [Say it
      aloud](pieces/125-C.13-say-it-aloud.md), [Check against the
      facts](pieces/126-C.14-check-against-the-facts.md), and on a
      passage [Hook and opening](pieces/127-C.15-hook-and-opening.md),
      [Pacing and tension](pieces/128-C.16-pacing-and-tension.md),
      [Reader engagement](pieces/129-C.17-reader-engagement.md),
      [Setups and payoffs](pieces/130-C.18-setups-and-payoffs.md).
      Four choices. (a) **A sixth button, 👁 Reader ▾.** The sixteen
      tests kept in menus do not fit two, so they are grouped by what they read:
      Voice ▾ (how people and narrators sound, 5), Scene ▾ (what is on
      the page, 6), Reader ▾ (how it lands on a reader, 5: Cold read
      moves here). The tab then has six buttons and the Model line;
      this replaces "five buttons" in the C.4 to C.7 question above.
      Agreed? Recommended: yes. At 1024 × 600, if six do not fit,
      Emotion and Personality fold into one 🎭 Character ▾ menu at that
      width only. (b) **The four the book check already does** (hook,
      pacing and tension, engagement, setups) are built as the same
      tools asked about a passage: same scales, a stored reading shown
      when it is current, a link to the full report, and nothing they
      find counts toward readiness (the book check's own checks do
      that). Agreed? Recommended: yes; otherwise one finding would be
      counted twice. (c) **Say it aloud on a novel** reads the spoken
      lines only, with a tick to read the narration too (for an
      audiobook). Right way round? Recommended: yes. (d) **The order to
      build them.** Recommended: C.13 and C.11 first (no model needed,
      useful at once), then C.14, C.12, C.15, C.16, C.17, C.18; all
      after C.1 and before G.19. Say if another order suits you.
      *Answered 28 Nov: the recommendations: (a) a sixth button, 👁
      Reader ▾ (Emotion and Personality fold into 🎭 Character ▾ at 1024
      × 600 if six do not fit); (b) the four passage forms reuse the
      book check's tools and never count toward readiness; (c) Say it
      aloud on a novel reads the spoken lines, with a tick for the
      narration; (d) build order C.13, C.11, C.14, C.12, C.15, C.16,
      C.17, C.18, after C.4 to C.9 and before G.19.*
- [ ] **G.14, start an adaptation: five choices (28 Nov).** (a) **Adapt
      into ▸ is offered in every saved project,** a Novel of one kind
      included (holding ＋ New manuscript… and its novellas), since it is
      how a novel's podcast or article begins. The tree's menu is not
      counted. Agreed? Recommended: yes; the other way (only in a project
      that is already hybrid) means making the season by hand first. (b)
      **The outline goes into the new part's plan** (the side panel's
      outline, and 7.3's planned events), not into its text, so the part
      stays planned until you write. Agreed? Recommended: yes. (c) **"The
      source beside it"** is that outline beside the draft, not the
      source's full text in a second pane in Write (that needs changes in
      the editor's largest file). Add the pane later? Recommended: only if
      you miss it after trying; Adapted as ▸ opens the source in one click.
      (d) **A new window, Start an adaptation** (Draft it, Close; after a
      draft Accept, Discard), drawn, not counted: the draft must be shown
      before it goes into the part, and no screen shows a whole part's
      draft. Agreed? Recommended: yes. (e) **A new Per-Task Models row,
      Adaptation drafts** (empty: your Writing model), as the brief asked.
      Keep it? Recommended: yes; it changes nothing until you choose a
      model there.
- [ ] **G.3, the two-column script and the shot list: three choices (28
      Nov).** (a) **"Also the shot list" is a second Word entry in Export
      Script's save box** ("Word, also the shot list"), not a tick: a
      project without novellas opens no box before the save box, and a
      tick inside the Mac's own save box means replacing it with a plainer
      one. Agreed? Recommended: yes; the Video package's Shot list exports
      it on its own too. (b) **Two columns… is for a Video series only**;
      a Podcast keeps its menu as it was (its cues are all sound). Offer
      it to podcasts as "said beside heard"? Recommended: no, unless you
      miss it; the Sound sheet covers the crew. (c) **On-screen text and
      Graphic are offered only in a video's menu**, though a podcast
      script that has one still reads it as a cue. Agreed? Recommended:
      yes.
- [ ] **G.6, talk time and breaks: four choices (28 Nov).** (a) **Who
      speaks… is a new window** (Copy, Close; the same kind as Two
      columns), drawn, not counted: the brief asked for it beside Cue
      list; it is placed just under Speaker ▸, before Cue list, so the
      menu's existing order holds. Agreed? Recommended: yes. (b) **Break
      is offered last in the cue menu** (after Note), so the existing
      entries keep their places. Move it next to Ad break? Recommended:
      no, unless it reads oddly in use. (c) **The breaks' length shows on
      Write's bar, a part's hover and the package, not in the Critique's
      Episode length or the Prose Profile** (those read the script with
      its cues blanked out, F.4), and the package's target compares
      spoken + breaks. Should the Critique count breaks toward the target
      too? Recommended: yes, as a later small change, if you set targets
      that include ads. (d) **The share for the note is one per project**
      (`"talk_share"` in `kind.json`), not per season. Agreed?
      Recommended: yes.
- [ ] **G.4, teleprompter and captions: three choices (28 Nov).** (a)
      **Captions count a timed break's length**, as the cue list, Two
      columns and the timestamps do, so after `[AD BREAK: sponsor, 1:30]`
      every caption is 1:30 later. Right for a recording with the sponsor
      read in it; wrong for a video edited with the ads cut out. Keep it?
      Recommended: yes; if you cut ads out, a second caption type "without
      the breaks" is a small change. (b) **One file for what is exported**:
      a project without novellas opens no box before the save box, so a
      season's captions and teleprompter are one file (the captions run
      on, episode after episode). Offer "The open episode" first, as Export
      Article's box does, for these types? Recommended: yes, as a small
      change, since captions are uploaded one video at a time. (c) **Not
      "timed from the narration"**: the audio export keeps no sentence
      timings, so every caption file is estimated from the pace. Have the
      audio export keep them (a small file beside the audio) so captions
      can follow a narration? Recommended: only if you will caption the
      app's own narration; for a recorded video, a player's or YouTube's
      own timing does better.
- [ ] **G.5, the pacing map: five choices (28 Nov).** (a) **In a video,
      a change of speaker is not "something new on screen"**: only the
      visual cues (Visual, B-roll, On-screen text, Graphic) and breaks
      are, as the brief says. If your videos cut to whoever speaks, count
      a change of speaker in a video too? Recommended: no, unless your
      videos do; a `[VISUAL: …]` at the cut says it plainly. (b) **A break
      ends a stretch** (timed or not, in both kinds) and its own length is
      never a still stretch. Agreed? Recommended: yes. (c) **The limit is
      one per kind for the project** (a hybrid's videos and its podcast
      keep their own; `"pacing_limit"` in `kind.json`), not one per
      season or series. Agreed? Recommended: yes. (d) **The figure is
      6 of 8 (75%)** on ten scripts this session wrote and marked (videos
      4 of 5, episodes 2 of 3); the two wrong are a shot held on purpose
      ("hold on her, no cutaways") and a story told in one voice as the
      show's form, which no count of cues can tell. So the lines are
      measures until your Right · Not right reach four in five over 20.
      Read the marks in `benchmark/spoken/pacing.json` and change any you
      disagree with. Recommended: answer Right · Not right as you use it
      rather than mark more. (e) **The report's own times disagree where a
      script has timed breaks**: the map counts them (as the cue list,
      Two columns and captions do: "0:00 to 2:18"), F.6's first line and
      its flat stretches count the spoken words only ("about 1:48 in
      all"). Move F.6's times onto the same clock? Recommended: yes, in
      the sweep (G.19; a note is in its brief).
- [ ] **G.7, the guest sheet: four choices (28 Nov).** (a) **The Avoid
      list is never sent to the model**, so a drafted question can touch
      a subject on it; you read them first. Send it, so the model steers
      clear? Recommended: no: what a guest asked to leave out is the most
      private line on the sheet. (b) **The sheet shows a real person's
      role and "say it" (F.9's fields), and so do its Word and Markdown
      exports**, which are for the recording; F.9's rule keeps those
      fields from models and from what is published, and the sheet is
      neither. Agreed? Recommended: yes. (c) **Insert into the script puts
      in every question**, ticked or not, with no empty line for the
      guest's answer. Leave out the ticked ones, or add an empty
      `GUEST:` line after each? Recommended: as it is, unless you insert
      after recording. (d) **Guests come only from People / Characters**
      (the brief's choice): a guest must be added there first. Allow a
      name typed on the sheet? Recommended: no; their page is what fills
      the sheet in.
- [ ] **G.8, bring in a transcript: four choices (28 Nov).** (a) **The
      package's Timestamps do not take a heading's own time.** A
      transcript's headings are its real times (`## 5:10`), but F.11
      works out each section's time from the words at your pace, so the
      Timestamps list it at about the time its words take to say, titled
      "5:10". Let a heading that is a time give its own time there?
      Recommended: yes, as a small change in the sweep (G.19): only a
      heading that is nothing but a time would be read that way. (b)
      **"Leave as written"** keeps a label such as "Speaker 1:", which F.4
      does not read as a speaker (it counts in the words and the minutes,
      and Who speaks… does not see it). Read "Speaker 1"-style labels as
      speakers in a script? Recommended: no; choose a person in the
      preview (it takes a click) so every tool knows who it is. (c) **The
      entry is on the tree's right-click only** (the season's row and its
      episodes'), not in Draft ▾ beside Import from Word… (which replaces
      the open chapter) nor in File. Agreed? Recommended: yes; a new part
      is made from the tree everywhere else. (d) **A caption's "- " or
      ">>" turn with no name** comes in unlabelled, so it counts as the
      previous speaker's in Who speaks…. Label such turns "GUEST:"
      instead? Recommended: no; the app cannot tell who it is, and a
      wrong name is worse than none.
- [ ] **G.9, the quote ledger and the fact-check sheet: four choices (28
      Nov).** (a) **Where the state is kept.** The brief says both "F.8's
      answered store, extended" (the readiness file) and `kind.json`; it
      is in `kind.json` (`"quote_states"`), keyed by the quotation's own
      words, so the same words quoted twice share one state and an edit to
      the words starts it again at Unchecked. Agreed? Recommended: yes;
      a quote's check is about its words. (b) **Off the record** is
      flagged only when the quotation names the person (from People, or by
      name in the text); "a council employee said" with an off-the-record
      source is normal and not listed first. Agreed? Recommended: yes. (c)
      **A quote that is also a claim** (F.8 counts a quotation of four
      words or more) is one row in the sheet, the quote's; a sentence
      with a figure as well keeps its claim row too. Agreed? Recommended:
      yes. (d) **A transcript's turns** (G.8) are not listed as quotes:
      only words in quotation marks or a block quotation are. List a
      transcript's guest turns too, with their times? Recommended: not
      now; a whole interview would fill the ledger, and a script's
      quotations are already listed.
- [ ] **G.10, right of reply and corrections: five choices (28 Nov).**
      (a) **The fact-check sheet** has no right-of-reply column. Add one
      ("asked 12 Nov, no reply", never how)? Recommended: yes, in a later
      small piece; an editor checking an allegation asks exactly that. (b)
      **Per person, not per allegation:** the person's latest request
      stands for every allegation against them. Agreed? Recommended: yes;
      one request usually covers the whole story. (c) **The sentence
      offered** is only for no reply ("… did not reply to a request for
      comment.") or declined ("… declined to comment."), never for a reply,
      and always to insert by hand. Agreed? Recommended: yes. (d) **The
      export's wording** of a correction is labelled ("**2 December
      2026.** What was wrong: … What it says now: …"). Prefer a newspaper
      sentence ("An earlier version of this article said …")?
      Recommended: keep the labels; a sentence would put words in your
      mouth. (e) **Where they go:** in a one-part export, Corrections come
      after the text and before the Sources list. Agreed? Recommended: yes.
- [ ] **G.11, title variants and fit to length: five choices (28 Nov).**
      (a) **Where to cut is in the package only** (under the part's
      documents, Publish ▸ Publishing). Offer it from Write's bottom bar
      or the Prose Profile's Length row too? Recommended: not now; the bar
      already gives up its width at 1024 × 600, and the package is where
      a part is got ready to publish. (b) **Headlines are not drafted by
      a model** (Fill in from the text lists the title and a prompt),
      while a video's Title options are. Draft headline variants with
      the model too? Recommended: yes, in a later small piece, through the
      same Draft in my voice. (c) **A marked video title, thumbnail text
      or episode title is only marked**: the Video and Podcast packages'
      exports still print every option. Print the marked one first (or
      alone)? Recommended: first, marked "(chosen)", in a later small
      piece. (d) **The limits** are fixed: headline and titles about 60
      characters, standfirst about 45 words, thumbnail text about 5
      words. Agreed? Recommended: yes; make them settable only if they
      get in the way. (e) **The Article package opens on Headline**, not
      Standfirst as before (Headline is first in its list). Agreed?
      Recommended: yes; it is the first thing a reader sees.
- [ ] **G.16, series tools: six choices (28 Nov).** (a) **G.12's question
      (b), answered by the order:** novellas of one kind are read against
      each other only once you put them in order (Order in the series…),
      and then only a later book against the earlier ones; with no order
      nothing is read again. Agreed? Recommended: yes. (b) **Setting an
      order reads the later books again once** at the next Critique with a
      model (their chapters' facts to read against changed). Fine?
      Recommended: yes; it happens only when you set or change the order.
      (c) **Where each person was left is what was recorded** (the style
      sheet's facts, the last part naming them, the stored outline's
      changes), not a reading of whether they are alive or what they know.
      Add a model's reading of that (one request per later book, a note)?
      Recommended: try the plain one on your two projects first. (d) **The
      export's compilation starts in the book order** until you export one
      with an order of your own. Agreed? Recommended: yes. (e) **The
      spoiler guard stays a hybrid project's**: in a series of one kind
      the earlier books come out first. Agreed? Recommended: yes. (f)
      **Previously is in the package only** (Publish ▸ Publishing), not
      also on the Companion's line. Agreed? Recommended: yes; it is a
      document to keep and edit.
- [ ] **G.17, readers' comments: five choices (28 Nov).** (a) **Where the
      entry is:** File ▸ Import Readers' Comments… (after Export Audio
      Book…) and a link at the foot of the Feedback tab. The brief's "File
      ▸ Import, where the import check lives" does not exist (Import from
      Word is in Draft ▸ 📄 Chapter ▾ and replaces a chapter), and the
      Feedback tab has no menu. Agreed? Recommended: yes; putting it in
      📄 Chapter ▾ too would raise the Draft tab's menu count. (b) **No
      mark in the margin:** a placed comment is shown in Feedback ▸ Readers
      with Go to, not as a chapter annotation, because annotations are kept
      inside the project file (where an older app drops them and the
      Attributions tab reads them), which would put readers' names in the
      project file. Agreed? Recommended: yes. (c) **One suggestion a
      sentence per reader:** two changes by one reader in one sentence are
      accepted or declined together (✎ edit takes part of one). Agreed?
      Recommended: yes; split them only if it gets in the way. (d)
      **💡 More options… is hidden for a reader's suggestion,** because it
      opens Suggestions, which sends the card's words (the reader's name
      among them) to a model. Agreed? Recommended: yes. (e) **Pages are
      about 250 words** (the standard manuscript page), used only to choose
      the chapter of a note that gives a page and nothing else. Agreed?
      Recommended: yes.
- [ ] **G.18, callbacks: four choices (28 Nov).** (a) **A Novel sees Said
      before only in a later book of a series** (the brief: "only where
      the feedback already shows", beside From the earlier books); in a
      single book every chapter would list the earlier chapters that name
      its people. Show it in every Novel chapter after the first?
      Recommended: no; try it on a series first. (b) **The reminder is
      spoken text until you word it:** "[callback: Episode 3, Walt]" is
      not a cue, so it counts in the minutes and shows on the teleprompter
      until replaced. Make it a cue (left out like [NOTE: …])? Recommended:
      no; it is meant to be replaced before recording, and a cue would
      hide it. (c) **Topics are plain words said three times or more**
      (six letters or longer), with the style sheet's subjects and story
      memory's names; a topic said once in passing is missed. Agreed?
      Recommended: yes; it keeps the list short. (d) **The model's
      promises are kept only while the app runs** (asked again after a
      restart; your Right · Not right answers are kept). Agreed?
      Recommended: yes; nothing new is stored.
- [ ] **C.1, the Tests tab: five choices (28 Nov).** (a) **Test an
      emotion is a menu, not a window:** 🗣 Voice ▾ ▸ Test an emotion ▸ a
      character (those in the highlight first) ▸ an emotion, or A
      situation… (a one-line box). Agreed? Recommended: yes; no new
      window. (b) **Where results go:** a **Tests** heading at the top of
      the Companion (above This chapter), opened with the side panel when a
      result arrives; a chapter's kept model readings come back when it
      opens. Agreed? Recommended: yes. (c) **Lines out of voice without a
      model** shows the lines furthest from the speaker's usual measures,
      named as a scan, though no marked set measures it yet (T6 asks for a
      figure). Keep it showing until C.4's measuring session marks a set
      (`score_character_tests.py`)? Recommended: yes; its card says "not
      yet measured". (d) **A model's invented quote:** the character's
      emotion is still shown, without Go to, and the card counts "1
      dropped: quote not in the text"; a "held back" or a trait whose quote
      is invented is not shown. Agreed? Recommended: yes. (e) **The marks
      in `benchmark/characters/emotion.json`** are one editor's (30
      passages, 34 characters): skim them, and change any you read
      differently (then `venv/bin/python scripts/score_emotion.py --write`).
      Recommended: yes, before a model's figure is relied on.
- [ ] **C.2, the interview: three choices (28 Nov).** (a) **Ask another
      the same** (optional in the brief) was not built: it would repeat
      the last question to a second character with the two answers side
      by side, which needs a second column in a narrow Assistant. Build it
      later as a link under an answer ("Ask Jonah the same") that opens
      the second answer below the first? Recommended: yes, as a small
      follow-up, below rather than beside. (b) **What they know** is the
      style sheet's facts about them or naming them, up to the chosen part,
      not yet narrowed to the scenes they were in; C.9 narrows it. Agreed?
      Recommended: yes. (c) **Changing "As they are at the end of" or the
      character starts a new interview** (the one before stays kept), so
      one interview never mixes two points. Agreed? Recommended: yes.
      (d) **The OOC answer's quotes:** in one real try Cydonia quoted your
      notes and her line correctly but invented a "known fact" and said it
      had not guessed. Check an OOC answer's quotes against what it was
      given and mark one it was not given ("not in what it was given"),
      as C.1 does for a passage's quotes? Recommended: yes, a small
      follow-up.
- [ ] **C.3, emotion in the Critique and Suggestions: four choices (28
      Nov).** (a) **Suggestions read the feelings first** for every passage
      with a named character whenever a model exists (one more call; the
      brief asked for it), unless the Tests tab already read the same
      words. Keep it, or read first only when the Emotion report is ticked
      for the project? Recommended: keep it, and look at the wait on your
      local model; tick it off later if it slows you. (b) **Two on-device
      models:** with a Character model set and a different Critique (or
      Suggestions) model, the two take turns loading (one at a time, M.1),
      which is slow. Leave the Character setting empty to use the
      Critique's model for Emotion, or set both to the same? Recommended:
      both Cydonia, unless Skyfall reads feelings better for you.
      (c) **Mark a few chapters** for prompt 6 (each scene's feelings, and
      the jumps and missed reactions) so a model's notes can be scored on
      samples too, not only from your answers? Recommended: yes, three or
      four chapters, when you have time; until then the notes stay notes.
      (d) **The rewrite check's emotion note** uses the scan, which reads
      idioms literally ("could not look away" as shame). It is a note,
      never a block. Keep it? Recommended: yes, and answer whether it was
      right; drop it if it is wrong more often than not.
- [ ] **C.4, Who said it?: three choices (28 Nov).** (a) **The scan is at
      chance on published novels:** by sentence length, contractions,
      questions and formal words alone it named the tagged speaker for 163
      of 331 lines in 41 passages of eleven novels, where chance is 158.
      That clears two in five (T6), so it is shown, always with chance
      beside it; it says how far your voices differ in those measures, not
      who speaks. Keep showing it, or show it only when it beats chance on
      the marked passages? Recommended: keep it, with chance beside it; it
      is most useful when your speakers *should* measure differently, and
      Try it yourself and a model do the real test. (Cydonia 24B, on the
      same passages with the compact prompt, was right for 67 of 154 lines
      where chance is 74, and unsure for 62: it is not the real test yet
      either; Skyfall may do better, once downloaded.) (b) **A script's
      speaker labels are not read:** in a Video series or Podcast the lines
      are "HOST: …", not quoted with tags, so Who said it? says it needs two
      speakers. Read the labels as the answer key and hide them? Recommended:
      yes, as a small follow-up, if you would use it on scripts.
      (c) **🎬 Scene ▾ is not on the tab yet:** you agreed to it with C.4 to
      C.7, but C.4 is under 🗣 Voice ▾ and an empty menu would be a button
      with nothing in it, so the first Scene test (C.5, Whose head?) adds
      it. Agreed? Recommended: yes.

- [ ] **C.5, Whose head?: four choices (28 Nov).** (a) **Meant** on a slip
      counts as "intended", as the book check's own "Is that intended?"
      does, and so, like Not right, it keeps the model's slips from
      becoming issues. Keep that, or count Meant as the model being right
      (it did find where the point of view moves)? Recommended: keep it;
      you decide which slips are worth raising, and a book that means its
      slips should not be told about them. (b) **The scan finds a slip only
      where the narration names the character** ("Jonah wondered"; not
      "his stomach turned"), counts nothing in the first person, and calls
      "She could tell Marcus felt…" a slip: on 20 short passages written
      for it (by the session, knowing the rule, so likely generous) it
      found 7 of 13 planted slips with 2 false ones. That clears two in
      five, so it is shown, named as a scan. (Cydonia 24B found 12 of 13 but
      gave 13 false ones, and called no all-knowing passage all-knowing.) Mark a few passages of your
      own (each paragraph's point of view) so the scan and the models are
      scored on your prose? Recommended: yes, five or six scenes when you
      have time; until then your Right · Not right answers score it.
      (c) **The book check's stored slips are used only when a model is
      set up**, as the brief says. Without a model the same stored reading
      could still be shown (it costs nothing and sends nothing). Show it in
      every tier? Recommended: yes, as a small follow-up. (d) **Emotion and
      Personality fold into 🎭 Character ▾** where the six buttons do not
      fit on one line (1024 × 600 with Details open, and 150%), as
      tests_tab.md planned; at 1440 × 900 nothing changes. Keep the fold,
      or let the row wrap onto a second line there instead? Recommended:
      keep the fold (one line of ribbon on a small screen).
- [ ] **C.6, Cold read: four choices (29 Nov).** (a) **Cold read is in
      🎬 Scene ▾ for now**, after Whose head?, not in 👁 Reader ▾: a button
      with one entry would be a button for nothing else, so the first of
      C.15 to C.18 adds Reader ▾ and moves Cold read into it. In a true
      story it is in 📄 Passage ▾ (shown only there). Agreed? Recommended:
      yes. (b) **A "he" or "she" before any name** is flagged on the words
      you highlight even when the name is just above them, because a first
      reader given only those words would trip there. Keep, or check only
      the scene at the cursor? Recommended: keep, and answer Not right when
      it is noise. (c) **The new-name rule** counts a name as introduced
      when any role, relation or description word is in the same or the
      next sentence, even someone else's ("“Kessler's already been,” the
      constable said" is missed), and calls any capitalised name not after
      "in", "at" or "the" a person, so a place named bare ("Leith was
      quiet") can come up as a new name. Keep it as a scan, with Right ·
      Not right? Recommended: yes. (d) **Mark a few passages of your own**
      (five or six scenes, each with who and where a first reader should
      take from it, and what you know a reader stumbles on) so the scan and
      the models are scored on your prose? The 18 marked passages were
      written by the session knowing the scan's rules. Recommended: yes,
      when you have time; until then your Right · Not right answers score
      it.
- [ ] **C.7, Wants and subtext: three choices (29 Nov).** (a) **The
      measures without a model follow the brief's rule** (a reply sharing
      no distinctive word with the line before changes the subject; a
      question whose reply neither opens with an answer nor takes up a word
      of it goes unanswered). On a first try they also caught replies that
      keep to the subject in other words ("It's only the understudy" after
      "you got the part") and missed answers in other words ("She wants
      more tests" after "What did she say?"). They are shown as what the
      text shows, with no Right · Not right. Keep them as they are, or add
      Right · Not right so your answers score them like a scan's?
      Recommended: keep them as they are for now; they judge nothing and
      the card says so. (b) **"Everyone says what they want here: no
      subtext"** is given when every speaker's SAYS shares a word with their
      WANTS and none leaves anything unsaid. With Cydonia's compact answers
      it never appeared (0 of 6 plain exchanges), because it always names
      something left unsaid. Keep the rule, or give the note when SAYS
      shares a word with WANTS whatever UNSAID says? Recommended: keep it
      (a note that never says "no subtext" wrongly is the safer one), and
      look again once your answers have scored it. (c) **The goals sent and
      shown are the page's Want and Motivations.** Send Need as well
      (the character's unconscious truth)? Recommended: no; it is what a
      model should find, not a goal to read against.

- [ ] **C.8, Tone: four choices (29 Nov).** (a) **The scan is shown**:
      it names the right tone (or one of its family) for 22 of 25 passages,
      but the session wrote those passages knowing its word lists, so the
      figure is likely generous; on your prose it will be lower. Mark five
      or six of your own scenes with their tone, so the scan and the models
      are scored on your writing? Recommended: yes, when you have time; until
      then your Right · Not right answers score it (under "scan").
      (b) **The scan's tone is set beside your plan too**, as the scan's
      note with Right · Not right (the brief named only a model's note).
      Keep it? Recommended: keep it; it is counted apart from the models'.
      (c) **A plan's Tone the app cannot read** ("a slow build": no word on
      the list or among the synonyms) is shown as "Your plan says a slow
      build: not one of the tones the app knows, so nothing is compared",
      with no note. Keep that, or compare anyway (every reading would
      then "differ")? Recommended: keep it; add the words you use to the
      synonyms instead. (d) **Cydonia says a turn almost everywhere**: on
      the compact prompt it found all 5 planted turns but also gave a
      SHIFT in 16 of the 20 passages with none. The turns are shown as
      notes with Right · Not right. Leave them, or hide a turn whose tone
      before and after are alike (the same tone or family)? Recommended:
      leave them for now and let your answers score them; if they keep
      coming back "Not right", hide the alike ones (one rule, a small
      change).

- [ ] **C.9, Who knows what: four choices (29 Nov).** (a) **Speaks of it
      is shown**: it found 3 of the 6 planted "too soon" lines in three
      sample projects, none false, but only lines in the fact's own words
      (0 of 3 in other words), and the session wrote the samples knowing
      how it reads. Keep it shown? Recommended: yes (it clears two in five
      and was never wrong there); your Right · Not right answers score it
      under "scan". (b) **A fact about the character themselves** whose
      scene they weren't in ("Hugo's real father was the coachman", told
      while Hugo was away) is under Wasn't there, can be flagged, and is not
      given to them in an interview. Keep that strict reading? Recommended:
      yes; a story-memory line ("Hugo knows who his father was") answers it.
      (c) **Your story-memory lines reach the prompt** (those naming a
      character in the chapter, 12 at most) and the interview's "told"; a
      line naming a later chapter by number or title is left out, but one
      that gives the ending away in other words would be sent. Keep it?
      Recommended: yes; pin nothing that gives the ending away, or word it
      with its chapter ("in chapter 9 the pier burns") so it is left out.
      (d) **May know follows only the fact's own scene**, not a later scene
      where someone tells them (the scan does follow that, before it asks).
      Follow it on the lists too? Recommended: not yet; on a long book it
      reads every later scene for every fact on each press; your ＋ Note
      who knows… lines cover it meanwhile.

- [ ] **C.13, Say it aloud: four choices (29 Nov).** (a) **An article**
      (Editorial series, Journalism) reads every paragraph, with no tick and
      no per-speaker line (quoted sources are not speakers there). Keep it?
      Recommended: yes; an article read aloud is read whole. (b) **The time
      aloud for a Novel** is at 150 words a minute (the spoken pace a new
      podcast starts with), since a Novel has only a reading pace; a script
      uses your pace. The finding's own words still say seconds at 150 (F.5
      left that). Keep it? Recommended: yes; an audiobook pace could be a
      setting later if you want one. (c) **The checks were scored on
      scripts, not novels**: on published fiction F.5 found Too long for
      one breath about 10 times and Losing the thread 5 times per 1,000
      words, so a Novel's card with the narration ticked will be long.
      Keep the tick off to start? Recommended: yes (as built); your Right ·
      Not right answers on a Novel are counted for novels apart from
      scripts, so they will show whether it serves. (d) **🔊 Read it
      aloud** on the card (a link, not asked for in the brief) selects the
      words and starts the toolbar's Read Aloud. Keep it? Recommended: yes;
      it is the test's name, and reuses Read Aloud ("Say it as" included).

- [ ] **C.11, Senses: three choices (29 Nov).** (a) **No Right · Not right
      on the card.** The brief says nothing on it is a note, so the bars,
      the strip and the words carry no answer buttons, and a model's
      figures of speech are not scored either (M.2 has nothing to count).
      Keep it? Recommended: yes for the counts; if you want to know whether
      a model's "figure of speech" calls can be trusted, Right · Not right
      on each figure could be added later, counted per model. (b) **The
      word lists are P.2b's** (the Sensory detail check's, about 340
      words), so the two always agree; they miss some words ("cried",
      "beeped", "lightning", "headlights": of the 80 sense words marked, 6
      are not in them and 1 is put under another sense) and count some in another meaning ("heard the news",
      "his father was quiet"). Grow the lists? Recommended: not now: a
      larger list changes the Sensory detail check's flags too, and a model
      takes the other meanings out; say if you want them grown for both.
      (c) **Compare with the whole manuscript** is a link on the card,
      worked out when you press it (a long book takes a moment) and kept
      until the app closes, never stored. Keep it a link? Recommended:
      yes, as the brief says ("worked out when asked").

- [ ] **C.14, Check against the facts: three choices (29 Nov).** (a) **The
      page sent to a model is the Physical description only.** The brief
      allows "another field of their page"; the Backstory is left out
      because it can hold what a reader learns only later (and the secret
      and notes are never sent). Send the Backstory too? Recommended: no;
      the scans read the Physical description only as well. (b) **Differs
      from their page gives a sentence that names no one to the last person
      named in its paragraph**, so "Mara looked into Jonah's brown eyes. Her
      own green eyes were wet." notes Jonah's eyes as green: 2 false of 9
      notes on its 29 passages (and one line of dialogue about the other
      person missed). It still clears two in five (7 of 8 found), so it is
      shown as the scan's note. Keep it? Recommended: yes; a later piece
      could read "she" and "his" against each character. (c) **Touches a
      fact has no Right · Not right**: it says where to look ("check it"),
      not that anything differs, as the brief says, so there is nothing to
      score. Keep it so? Recommended: yes. (d) **Cydonia 24B finds every
      planted contradiction but calls much else one** (20 of 20 found; 25
      notes elsewhere, 12 on the 10 passages with nothing wrong). Its notes
      stay notes, scored per model by your Right · Not right · Meant (M.2).
      Tell it in the prompt to answer NONE unless the two cannot both be
      true? Recommended: yes, as a change to prompt 16 measured on the same
      29 passages before it is kept (a small piece of its own).
- [ ] **C.12, Whose narration?: four choices (29 Nov).** (a) **The scan is
      shown, but only just.** On two published novels told by several
      narrators (The Tenant of Wildfell Hall, The Moonstone: all first person,
      all past tense) it named the chapter's narrator for 20 of 48 passages,
      where chance gives 17; two in five is 19.2. On narrators told
      differently (first person present against third person past) it is
      right every time in the tests. Keep it shown, with chance beside it?
      Recommended: yes, as T6 says; your Right · Not right on its "read
      alike" notes (counted under "scan") will show whether it serves you.
      (b) **A passage is whole paragraphs**, 120 words and five sentences or
      more, so most are 120 to 250 words rather than "about 120" (a shorter
      piece is too little for the measures). Keep it so? Recommended: yes.
      (c) **This passage is sent to a model as one more numbered passage**
      (nine in all, six on an on-device model), last, and not counted in the
      figure. Keep it in the one call? Recommended: yes (one call, the same
      samples). (d) **A narrator with one chapter only** is compared with but
      never asked about (there is no other chapter to measure them from), and
      the card names them. Keep it so? Recommended: yes.
- [ ] **C.15, Hook and opening, and 👁 Reader ▾: three choices (29 Nov).**
      (a) **At 1024 × 600 with Details open, and at 150%, a Novel's Tests row
      no longer fits on one line**: with 👁 Reader ▾ it has seven buttons, so
      even with Emotion and Personality folded into 🎭 Character ▾, ⇄ Change…
      goes onto a second line (every button whole; the ribbon a line taller).
      Keep it so, or fold 🎤 Interview ▾ into 🎭 Character ▾ as well at those
      widths (an Interview ▸ entry with the characters), which keeps one line?
      Recommended: fold Interview into Character ▾ there (it is about a
      character too); it was tried and fits, but changes what two existing
      tests check at those widths, so it waits for your word. (b) **The book
      check's reading is the Opening pages' Hook and inciting incident**, read
      on the manuscript's first ~2,500 words, so it is shown for any words
      that start there (a short first chapter's next one too) and stands in
      for prompt 17 until you press **Ask … about these lines**. Keep it so?
      Recommended: yes, as the rule says (a stored reading shown, not made
      again); the link costs nothing until pressed. (c) **The Opening pages
      scans are shown at 8 of 16 and 12 of 18** on openings the session wrote
      knowing their rules; they miss an action by "someone" or by a thing
      ("The wave hit"), take a state for an action ("Sheep grazed"), and miss
      look-backs in other words ("Three winters before"). They are the
      scorecard's own scans, so improving them changes the Opening pages row
      too. Leave them? Recommended: yes for now; your Right · Not right on the
      look-backs (counted under "scan") will show whether they serve you.
      *Answered 29 Nov, (a): fold 🎤 Interview ▾ into 🎭 Character ▾ at
      the narrow widths (1024 × 600 with Details open, and 150%), so the
      row is one line; the two tests that check those widths change
      accordingly. Done in G.19.*
- [ ] **C.16, Pacing and tension: two choices (29 Nov).** (a) **The tension
      scale is 1 to 5, not 0 to 5.** The brief and prompt 18 said "0 to 5, the
      curve's scale", but the tension curve's own scale runs 1 (calm: nothing
      at stake) to 5 (peak). It was built on the curve's 1 to 5, its five
      lines put in the prompt word for word, so a paragraph's tension and a
      scene's are read on the same words; "flat" is a note when every
      paragraph is 1 or 2. Keep it so? Recommended: yes (no second scale).
      (b) **The genre's figures are shown as their range** ("Sentences:
      published thrillers 12 to 18 words"), not as a number beside the
      passage's: they were counted by the book check's sentence counter,
      which splits a little differently from the pacing measures the card
      uses. Keep it so? Recommended: yes; the range says enough, and a later
      piece could count both the same way.
- [ ] **C.17, Reader engagement: two choices (29 Nov).** (a) **The scan is
      shown on a small measure.** On 16 passages the session wrote (49
      paragraphs, 9 marked as where a reader drifts), each of its three parts
      names only 2 paragraphs, and 1, 2 and 1 of them are marked drifts, so
      each clears two in five; together they find 4 of the 9 drifts. It cannot
      see a drift in a speech (an explanation in dialogue) or in short
      sentences that go round in circles, and the action test it borrows from
      the Opening pages takes "Clouds moved" for something happening. Keep it
      shown? Recommended: yes, as T6 says; your Right · Not right on its notes
      (counted under "scan") will show whether it serves you. (b) **The book
      check's pull is shown beside, never instead of, a reading.** It is one
      figure for the whole chapter, with no paragraphs, so a model is still
      asked about the passage (the rule "a stored reading shown, not made
      again" is kept by never asking the book check's question again). Keep it
      so? Recommended: yes.
- [ ] **C.18, Setups and payoffs: two choices (29 Nov).** (a) **"Only here"
      is not shown.** The brief asks for it ("only here: the brass key"), but
      on 8 sample manuscripts the session wrote, only 3 of the 15 things the
      scan names only here are threads left hanging; the rest are scenery a
      scene names twice (a kettle, a candle, a torch), below two in five
      (T6), so the card says "Not shown: things named only here". Returns
      here (12 of 15) and Comes back later (7 of 7) are shown. Keep it so?
      Recommended: yes; a model's "not returned to in what has been read"
      answers the same question with judgement. The other way: show Only
      here as information, without Right · Not right. (b) **The book check's
      reading of these words stands in for a new one.** When the chapter's
      outline is current and recorded a setup or payoff inside the words, a
      chosen model is not asked (as C.15 and C.16 do), with **Ask … about
      these lines** for a fresh reading; the outline records at most three
      setups for a whole chapter, so a scene may show only one. Keep it so?
      Recommended: yes (the rule "a current stored reading is shown, not made
      again"); Ask is one click.

- [ ] **G.19, the sweep for phase G: six things (29 Nov, round 78).**
      (a) **The hybrid's counts are recorded** (`screens_baseline.json` ▸
      `"kinds"`, `hybrid_novel`, `hybrid_podcast`, `hybrid_video_series`, each
      main screen, the panels and the right-click): **none is above a
      Novel's.** Every count above a Novel's, all already put to you: Attributions
      for Journalism and Editorial series, 3 buttons and 3 menu items (Novel
      1 / 0: the sources list's ＋ New source and More ▾); the chapter text's
      right-click for Video series and Podcast, 8 / 12 (Novel 7 / 11: 🎬 Cue or
      speaker ▸), and for Journalism and Editorial series with a highlight,
      12 (Novel 11: 🔗 Source ▸). Nothing to decide unless you want those
      lowered. (b) **A secret is kept back from every model in
      a project whose people may be real**: ticked a true story, or the
      project or any of its manuscripts Journalism or Editorial series. The
      characters are shared by every manuscript, so in a novel with a
      journalism season the novel's own characters' secrets are kept back
      too (Improve's dialogue help and the Assistant lose the "hides: …"
      line there). Keep it so? Recommended: yes (it cannot leak by mistake);
      (c) below would let a novel in a hybrid keep them. (c) **A true story
      is the project's tick, not a manuscript's** (`pk.true_story` follows
      the open manuscript's kind): a podcast season adapted from a
      journalism piece in an unticked Novel project keeps its carried source
      links in the file but does not draw them (G.14's Outcome). Add "A true
      story" to the tree's Kind ▸ for one manuscript (stored in `kind.json`
      only when ticked)? Recommended: yes, as a small piece; it would also
      refine (b). (d) **The title page's word for another kind** is still
      "Novel" (Publishing shows "called Novel" for a Video series' main
      manuscript), as your F.14 (c) answer left it to F.11 and F.12, whose
      exports now take Publisher Ready's place. Default it to the kind's word
      ("A Season by …", "A Series by …"; a word you set stays)? Recommended:
      yes; it changes one existing test that says "the title page as F.1 left
      it", so it waits for your word. (e) **G.6 (c) is done as recommended**:
      the Critique's Episode length and the Prose Profile's Length now add
      timed breaks ("+ 1 min of breaks") and count them toward the target,
      as Write's bar and the package do. Right? Recommended: yes. (f)
      **Setups and payoffs reads a name that opens a sentence** ("Calder took
      the stand") when the text never has it in small letters: on its 8
      samples 20 of the 26 marked things are found (was 19); Returns here is
      13 of 17 (was 12 of 15); Only here stays hidden (3 of 17). "Rain fell."
      with no other "rain" still reads as a name. Keep it? Recommended: yes.

- [ ] **L.1 to L.6: the server and larger models (29 Nov).** *Asked for
      29 Nov: "lets embellish the remote server component and make sure it
      can be used for any task we tell it to be used for. the model is a
      120b parameter Qwen-3.8 flash next model. is there anything that can
      be done ot leverage this and more powerful frontier models online as
      well without compromising features using smaller models like gemma 4
      locally?"* The plan is [larger_models.md](larger_models.md) (README
      decision 23); nothing is built. **What was found:** your server can
      be set for any task today, but ten features ignore it (the AI
      Assistant's chat, the Rephrase window's own agent, a character's
      Personality assessment and Strengthen profile, Worldbuilding's
      Strengthen, the world-word window, the chapter planner, the project
      summary, Export's summary, Video Studio's text work), and a server
      always gets the long prompts whatever model it runs. Six pieces are
      written: L.1 to L.4 and L.6 can be built now with a stand-in server;
      L.5 needs your box and the job queue. **First, about the box:**
      **does your API answer at `/v1/chat/completions` and `/v1/models`**
      (the shape llama.cpp, vLLM and Ollama serve)? That is the only shape
      the app speaks. If it has its own route, the least work is two more
      routes on the box (a twenty-line sketch is in larger_models.md, *The
      box*); the other way is a piece that teaches the app your route.
      Recommended: the two routes on the box.
      *Answered 29 Nov: the box (off for now) is at `10.0.0.50`. Its
      standard route is its own: port 8000, `POST /tasks` with a prompt
      and a model ("Sending the data JSON encoded is preferable"; the
      sample used the model `fast`). It also answers
      `/v1/chat/completions` on port 4000 with a key (the sample used the
      model `critic`, thinking turned off), which you used for testing
      and is "NOT the standard". So the app will learn `/tasks`: this is
      now part of L.2, and nothing needs adding to the box. Still to
      find out when the box is on: what `/tasks` sends back (the answer,
      or a task number to ask about again), whether it takes a system
      prompt and a word limit, and every model name it offers. If you
      can paste one JSON request to `/tasks` and what comes back, L.2
      can be built before the box is on.*
      *Added 29 Nov: "tasks sends back the task id. there is also a
      completions route which can accept requests. In both case, please
      ask for the bearer auth key." So: `/tasks` gives a task number and
      the app fetches the answer afterwards (L.2), which lets a long read
      carry on with the app closed (8.1b keeps the numbers); the
      completions route answers at once and suits what you wait for; and
      the app asks you for the key whenever a server wants one and has
      none, in the A server… box (no key is written anywhere in the
      plan). The answer is fetched with `GET /tasks/<job_id>` (your
      sample: `curl http://10.0.0.50:8000/tasks/<job_id>`). Still to find
      out when the box is on: what that reply looks like while a task is
      waiting, done or failed, and the full list of model names.*
      *Added later on 29 Nov, your words: "i would only drop a task once
      it is known as a failure or success or after a timeout appropriate
      for the response. I like completions quite a bit ... setting up the
      model is probably its own config screen including the name, whether
      we can turn off thinking dynamically, a default timeout, number of
      retries, backoffs, and timeout increases when appropriate ... we
      are achieving write speeds of 30 tokens/second right now. not sure
      about read speeds." All four are in the plan: completions is used
      first; a task is dropped only on success, failure or its time limit
      (Cancel only stops the app waiting); each model has its own setup
      (larger_models.md, "A model's setup on a server"); Test measures
      the writing and reading speeds, and the time limit follows them.*
      **Two new choices from this:** (i) **Where the model's setup
      lives.** Recommended: inside the A server… box, as a list "Models
      on this server" with the settings under the chosen name, so no new
      top-level screen is added; say if you would rather have a separate
      window opened from it. (j) **The overnight job: completions or
      `/tasks`?** Completions is simpler and is what you like; `/tasks`
      lets the box carry on with the app closed. Recommended: build both
      (L.2 does), start with completions, and point Book check & long
      reads at port 8000 only if you want to close the app overnight.
      *Added 29 Nov, your words: "please make sure the requests that will
      be sent appropriately manage context (same for the local models).
      compacting and other things are probably required." A new piece,
      L.7, and rule L9 (larger_models.md, "Fitting a request to its
      model"): every request is counted against its model's context
      before it is sent; the instructions and the words you asked about
      are kept, and the rest shrinks in a set order (old chat turns
      become a summary, facts are kept by relevance, an earlier chapter
      gives its outline); the whole chat stays on screen and on disk; a
      card says when it did not read all the words.* (k) **When the words
      you asked about do not fit at all** (a long chapter on a small
      model): read them in pieces and join the answers where the test
      can be joined, otherwise read the opening and the close and say so
      on the card. Recommended: yes; the other way is to refuse and ask
      you to highlight less. (l) **Build order with L.7:** L.1, L.2, L.3,
      L.7, then L.4 and L.6. Recommended: as listed, since L.7 is what
      makes a long request to any model safe.
      Then: (a) **A new task in
      Settings ▸ Per-Task Models, "Book check & long reads"**, so the book
      check, proofreading and the editorial letter can go to the server
      while the Improve window's critique stays on a quick model; it
      follows Critique & analysis until you set it. Recommended: yes.
      (b) **The book check with only a default model set** has no model
      today (the Critique falls back to the default; the book check does
      not). Make it fall back too? Recommended: yes. (c) **One question at
      a time to the server**, the one you are waiting for first, unless
      you untick it for that server. Recommended: yes for a 120B model.
      (d) **When the server doesn't answer, may an online model stand in
      without asking?** Today it may, and you are told once. Recommended:
      no: stand in with a model on this computer, or give the plain
      result; and L.6 adds "Keep this project on my own machines" for a
      project that must never go online. (e) **Wake the box from the
      app** (wake-on-LAN; it needs the box's hardware address and the box
      set to allow it)? Recommended: not yet; say if turning it on by hand
      becomes a nuisance. (f) **An online model on the benchmark
      samples**, when 8.3 measures the large prompts (the samples are
      written for the tests; none is your book), to see what the strongest
      reader scores beside the server and Gemma 4? Recommended: yes, one
      model of your choosing. (g) **Build order:** L.1, L.2, L.3, then L.4
      and L.6; with the box on: you try the server (section 1 of those
      pieces), then 8.1b, 8.3, L.5, P.7, C.10. Recommended: as listed.
      (h) **The model's name on the box**, as `/v1/models` lists it, and
      the address: nothing to send me; they go in Settings ▸ Per-Task
      Models ▸ A server… when the box is on.
      *Answered 29 Nov (later): "take the recommendations", and "lets
      ensure we build the server components this round": (a) yes, a Book
      check & long reads task; (b) yes, the book check falls back to the
      default model; (c) one request at a time to the server; (d) no
      online stand-in without asking (a local model or the plain result;
      L.6 adds Keep this project on my own machines); (e) no wake-on-LAN
      yet; (f) yes, one online model on the benchmark samples when 8.3
      measures (8.3 asks which); (g)/(l) the order L.1, L.2, L.3, L.7,
      L.4, L.6, then with the box on 8.1b, 8.3, L.5, P.7, C.10 and V.6's
      try; (h) nothing to send; (i) the model setup inside the A server…
      box; (j) both completions and /tasks, completions first; (k) read
      in pieces and joined where the test can be joined, else the
      opening and the close, said on the card.*
- [ ] **K.1, keys in the keychain: four things (29 Nov, round 79).**
      (a) **The copies beside the settings files hold your keys in plain
      text** (`config.before-keychain-….json`, `ai_config.before-keychain-….json`;
      rule 15 asked for them). Recommended: keep them until you have used
      the app with the keys from the keychain for a while, then delete them
      yourself; the app never deletes them. (b) **Three more keys are still
      in plain text**: the CreativeOS launcher's Hugging Face token
      (`huggingface_token` in `~/.creativeos/config.json`; Settings' own
      token was already in the keychain), the Knowledge page's Britannica
      key and the image settings' DALL·E key. Move them the same way?
      Recommended: yes, in a small follow-up; the launcher's token would
      join the keychain entry Settings already uses, so the follow-up first
      checks which of the two you use. (c) **The keychain is read first**
      (the brief): after the move a key typed into an older version of the
      app is not used while the keychain holds one, and where the two
      settings files held different keys for the same provider, the key in
      the app's Settings was kept (the other is in its file's copy).
      Recommended: as built; tick Keep them in the file as well if you go
      back and forth. (d) **The launcher's own Settings window** does not
      start the move (the app's Settings does); after the move it saves a
      key to the keychain like Settings does. Recommended: as built.

- [ ] **D.15: the Companion, tests apart from the chapter's details (29
      Nov).** *Asked for 29 Nov: "the companion sidebar (not the planner
      or feedback), is pretty cluttered. Tests and details run together
      and are not well delineated. Lets plan to fix this".* The plan is
      [the D.15 brief](pieces/138-D.15-the-companion-tests-apart-from-details.md)
      (README decision 24); nothing is built. **What is wrong today:**
      every test result is one block of text with only a blank line
      between results; the Tests heading sits on top of Where you left
      off and the rest; each result repeats its own explanation; Notes
      as you write and Reader's eye keep a large empty box when they
      have nothing. **Planned whatever you answer:** each result a
      framed card (the test's name, a chip saying Scan, You or the
      model, what was read and when, each finding on its own row with
      Go to · Right · Not right at its end, one folded line of
      explanation); older results fold to one line; empty sections give
      their room back. (a) **How Tests is set apart.** Either a small
      row of three views at the top of the Companion, **This chapter ·
      Whole book · Tests (4)**, so only one group shows at a time and a
      test run shows Tests; or one scroll as today with a "TESTS" line
      and the cards below Whole book. The first raises the Companion's
      inner tabs from 0 to 3 (no button or section is added); the second
      changes no count. Recommended: the three views, since the scroll
      is already eight sections long. (b) **How many results stay
      open:** the newest open, the next two folded to a line, the rest
      behind "Earlier ▸". Recommended: yes. (c) **Dismiss on a card
      (✕)** takes it off the list; a stored reading stays stored.
      Recommended: yes. (d) **One name.** The ribbon's button says
      Details and the panel's tab says Companion, for the same place.
      Call both Companion, both Details, or leave them? Recommended:
      both **Companion** (the Feedback tab and the cards already say
      "Open in the Companion"); it is a change of two words and waits
      for your answer. (e) **When to build:** before the L pieces, since
      it needs no model and you see it every day. Recommended: yes.
      *Answered 29 Nov: "i'll take the recommendations". So: (a) the
      three views, This chapter · Whole book · Tests (inner tabs 0 → 3,
      agreed); (b) the newest open, two folded, the rest behind Earlier
      ▸; (c) the ✕ on a card; (d) both called Companion (the ribbon's
      Details button is renamed); (e) built next, before the L pieces.
      All five are in the brief as settled.*

- [ ] **D.16 to D.19: one side panel, with Chat in it (29 Nov).** *Asked
      for 29 Nov: "for things like tests and the items in the review tab
      of the write module, lets make those element appear in the
      companion sidebar. Also, lets change the reference to the AI
      sidebar in the top to Chat and the label of the sidebars expand
      button from AI + O to Chat. Finally, have the chat roll into the
      companion sidebar with its elements. Once that is done, we can
      remove the separate sidebar ... The chapter outline tab in the AI +
      O sidebar can be removed and rolled into planner as they do the
      same thing".* Four pieces are written (README decision 25); nothing
      is built. **D.16** the names: the toolbar's AI, the folded strip's
      "A I + O", the tab and its title all say Chat. **D.17** the chapter
      outline's beats (tick, edit, move, remove, ✨ help) go into
      Planner ▸ Events, then the sidebar's outline tab goes. **D.18**
      Chat becomes the fourth tab, Planner · Feedback · Companion · Chat,
      then the separate sidebar goes; Ctrl+B and the toolbar's Chat open
      it. **D.19** what the Review tab finds shows as cards in the
      Companion. (a) **Chat beside the other screens.** The side panel
      exists only on Write today, and the chat is used beside Plot,
      Characters, World and Revise (and 🎤 Interview… opens it from a
      character's page). So that nothing is lost, the plan shows the same
      panel on those screens with **Chat alone**. Recommended: yes. The
      other way is the chat on Write only, which removes it elsewhere.
      (b) **Analyze's six single reports** (Promises, Prose, Characters,
      Worldbuilding, Plot & pacing, Writing hints) take you to the
      Critique today. Planned: they still run and are kept in the
      Critique, but you stay on Write with the report's card in the
      Companion and "Open in the Critique ▸" on it; **Critique this
      chapter (all reports)** still opens the Critique. Recommended: yes.
      (c) **Style issues panel… and Check consistency…** show their first
      findings as a card, with the full panel or box one click from the
      card (and still from the menu with Shift held). Recommended: yes.
      (d) **The Companion's third view** (D.15's "Tests") will hold
      Review's cards too: call it **Results**? Recommended: yes. (e)
      **Order:** D.15, D.16, D.17, D.18, D.19, all before the L pieces.
      Recommended: yes.
      *Answered 29 Nov: "take the recommendations": (a) yes, the same
      panel with Chat alone beside Plot, Characters, World and Revise;
      (b) yes, the six single reports keep you on Write with a card and
      Open in the Critique ▸; (c) yes, Style issues and Check
      consistency as a card first; (d) yes, the third view is called
      Results; (e) D.15, D.16, D.17, D.18, D.19, before the L pieces.*
- [ ] **D.15, as built (29 Nov, round 80).** (a) **The blue line's own
      button.** When the ribbon cannot be built (it never fails in the
      tests), the old "Where you left off" line above the text comes back
      with its button **Details / Hide details**. The ribbon's button says
      Companion; this one was left as it was, since the brief named only
      the ribbon's. Call it **Companion / Hide Companion** too?
      Recommended: yes, in a small follow-up (two tests name it). (b) **A
      model's card has no foot line.** A scan's card ends with "A scan; a
      model reads this better · why ▸"; a model's card ends with its last
      finding. A foot such as "Cydonia 24B's reading: a note until you
      have scored it" would say what kind of result it is. Recommended:
      leave it as built (one line fewer on every model card; the chip
      already names the model). (c) **Companion opens This chapter.** The
      ribbon's Companion opens the panel at Where you left off, as Details
      did, even when you last chose Whole book or Tests; your choice is
      kept for the chapters you open next. Recommended: as built.
      *Answered 29 Nov: "i'll take the recommendations returned by D15":
      (a) rename the fallback line's button Companion / Hide Companion
      in a small follow-up; (b) leave model cards without a foot line;
      (c) Companion opens This chapter, as built.*
- [ ] **D.16, as built (29 Nov, round 81).** (a) **Ctrl+\\ does
      nothing, and never has.** The folded strip's tooltip says "Show Chat
      (Ctrl+\\)" and ▶ Hide's says "Collapse the sidebar (Ctrl+\\)", as
      they did before, but no shortcut in the app uses that key; Ctrl+B
      (View ▸ Toggle Chat) is the one that folds and opens the sidebar.
      D.16 changes names only, so it was left. Recommended: D.18 binds
      Ctrl+\\ to show and hide the side panel, as its brief plans, and
      until then the tooltips stay as they are (a change of one key each
      if you would rather they said Ctrl+B now). (b) **The Planner's own
      🤖 AI Assistant ▶.** The Planner has its own folding conversation
      about the chapter's plan (its main button when AI is set up). It is
      not the sidebar, so it kept its name. Call it **🤖 Ask about the
      plan ▶**, or **Chat** too? Recommended: leave it until D.17, which
      moves the outline into the Planner and can name it with the rest
      (two Chats on one screen would confuse).
      *Answered 29 Nov: "take the recommendations": (a) D.18 binds
      Ctrl+\\; (b) the Planner's own panel renamed in D.17 (done: "🤖 Ask
      about the plan ▶").*
- [ ] **D.17, as built (29 Nov, round 82).** (a) **The Planner's
      conversation is now "🤖 Ask about the plan ▶"** (D.16 (b) above,
      built as recommended). Keep it? Recommended: yes. (b) **🗑 Clear
      (that conversation's) shows only while it is open**, so that the
      Events tab's new 📝 Source adds no button (the Planner stays at 8).
      Recommended: as built. (c) **A beat's text is its event's text
      too.** Editing a card's text now also sets the event's short text
      (`description`, which the Planner's assistant and the consistency
      check read); before, the outline tab's edits left it as it was.
      Recommended: as built. (d) **× now asks first** ("Delete beat?"),
      as the Planner's 🗑 did; the outline tab removed without asking.
      Recommended: as built. (e) **Where the chat lands an outline**
      it now opens Write at Planner ▸ Events (it used to switch the
      sidebar to the outline tab, which hid Chat; from Plot or
      Characters it now takes you to Write). Recommended: as built; say
      if you would rather it stayed on your screen with a line in the
      status bar.
- [ ] **D.18, as built (29 Nov, round 83).** (a) **Write opens without
      Chat showing.** Before, the sidebar was open beside every screen
      at start, Write included. Now on Write the chat is the side
      panel's fourth tab, and the panel opens shut as it always did, so
      Chat is one Ctrl+B away there (beside the other screens it is
      open, as before). Recommended: as built; the other way opens
      Write's panel at Chat every time a project opens. (b) **The
      conversation is short at 1024 × 600 in Write's panel** (about 75
      px until you drag its divider; about 105 px beside the other
      screens, as in the sidebar), because the panel starts below the
      group tabs. Recommended: a small follow-up that gives the
      conversation the room when the window is short (folding the mode's
      two description lines), since this piece was not to redesign the
      chat. (c) **Ctrl+B on Write hides the whole side panel** when Chat
      is showing (the brief's words); Ctrl+\\ and ◧ Panel do the same.
      Recommended: as built. (d) **The tab says "Chat"**, plain like its
      three neighbours (the sidebar's said "💬 Chat"; the chat's own
      title still does). Recommended: as built. (e) **Narrow words in
      Chat's head:** 📌 Remember → 📌 Keep and + Arc event → + Event when
      the panel is at its narrowest. Recommended: as built; say if you
      would rather other words.
      *Answered 29 Nov: "take the recommendations": (a) keep "🤖 Ask
      about the plan"; (b) to (e) as built.*
- [ ] **D.19, as built (30 Nov, round 84).** (a) **Style issues panel…
      was already in the Companion.** Since D.6 it opened Next fixes,
      stepping through every style issue (the brief thought it opened a
      panel of its own). As you answered (c), it now shows a card with the
      first five in Results, the stepper one click away (Open the full
      list ▸, or Shift on the entry). Keep the card first? Recommended:
      yes, as built (the same as Check consistency…); the other way puts
      the entry back to the stepper alone. (b) **Review's cards sit above
      the Tests cards** in Results, not mixed by time, so a test run after
      a report shows under the report's card. Recommended: as built (each
      group keeps its own folding); say if you would rather have one list,
      newest first. (c) **A kept report's card** (an Analyze report from an
      earlier session, shown folded when the chapter opens) has only what
      the Critique's history keeps: its major and minor findings, the time
      and whether a model made it (the chip says "A model", not its name),
      and it counts as current while the chapter has the same number of
      words. Recommended: as built; a fuller card would need the history
      to keep more, a change to a stored file and its own piece. (d)
      **Right · Not right** shows on a card only where the Critique has it
      (M.2's lines); the 👍 / 👎 training ratings stay in the Critique.
      Recommended: as built.
- [ ] **D.20, as built (30 Nov, round 85).** (a) **A change to the text
      that lands while you are beside another screen shows Write.** Go
      to, Accept, Insert and Read it aloud take you to Write first, as the
      brief asks; the same guard also catches a Chat reply in Writer mode
      or long-form drafting that writes into the chapter while you are
      beside Characters (before, the hidden chapter changed out of
      sight). Recommended: as built (text never changes where you cannot
      see it); the other way limits it to the panel's own buttons. (b)
      **One "tab last used".** The panel is one panel, so a tab chosen
      beside Characters is the one Write's panel shows next, and the
      other way round. Recommended: as built (the brief's words). (c)
      **Change ▾ lists the manuscript open in Write**, not its novellas;
      a novella's chapter is opened from Write's list (then Change ▾ lists
      that novella). Recommended: as built; a submenu per novella in a
      small follow-up if you want it. (d) **The chapter picked with Change
      ▾ is opened in Write too** (one panel, one chapter: Write shows it
      when you go back). Recommended: as built. (e) **The panel beside the
      screens is 340 px at its narrowest** (Chat alone was 300), so the
      Planner never scrolls sideways; at 1024 × 600 Plot, Characters,
      World and Revise get 680 px (they need 477). Recommended: as built.
      (f) **With no chapter open, the Companion is a Companion with no
      chapter**, on Whole book (This chapter and Results greyed), the
      only one until a chapter opens. Recommended: as built.
- [ ] **L.1, as built (30 Nov, round 86).** (a) **"AI turned off" and a
      task's model.** With AI turned off in Settings, the places that
      checked it first (the Assistant, long-form writing, insert here,
      Video Studio, the world-word window, Personality) still give no
      model even when their task has one; the Critique, the book check,
      the Tests tab and the rest never checked it and still use their
      task's model. Should "off" stop every model, whatever the task?
      Recommended: yes, in a small follow-up (one check in
      `task_model.for_task`), since "off" should mean off. (b) **A
      server's stand-in is, for now, what each feature used before**,
      which can be your online default; your answer (d) (never online
      without asking) is built in L.6. Recommended: as planned. (c) **The
      Rephrase window's two choices.** With a Writing model set, the first
      choice ("Cloud LLM") now names it and uses it; **Local SLM** still
      uses AI Settings' local model. Recommended: as built; say if you
      would rather the first choice keep its old words. (d) **Also use for
      from the Critique tab's own picker** writes the ticked tasks to the
      settings at once (that picker saves at once); in Settings they are
      saved with Save. Recommended: as built. (e) **The project's search
      index** still builds its embedding client from your default cloud
      provider: it is not a writing task. Recommended: leave it.
- [ ] **L.2, as built (30 Nov, round 87).** (a) **Can `/tasks` take a JSON
      body?** Today it takes the question in the address, so the app sends
      it only short questions (up to about 7,000 characters) and sends
      longer ones by completions. If the box took `{"prompt", "model",
      "system", "max_tokens"}` as JSON (FastAPI: a request body), the app
      would use it by itself (it reads `/openapi.json`), and the overnight
      job (8.1b) could leave whole chapters on the box with the app closed.
      Recommended: add the JSON body on the box before 8.1b; until then,
      Book check & long reads on port 4000. (b) **A way to drop a task.**
      A task still running at its time limit (an unknown model name stays
      "running" for ever) is treated as failed but keeps running on the
      box: it has no route to drop one. Recommended: a `DELETE
      /tasks/{job_id}` on the box; the app uses it when `/openapi.json`
      lists it. (c) **The context size.** LiteLLM reports none, so Test
      says "not reported" and L.3's Automatic cannot use it. Recommended:
      type the context size into LiteLLM's model settings
      (`max_input_tokens`; the app reads `/model/info`), or tell me the
      figure and L.3 offers a field for it. (d) **"Last answered"** is in
      the tooltip of a task's "Server: …" entry and in the box, not in the
      row's own words (they would widen Settings' rows). Recommended: as
      built. (e) **Test asks the chosen model only** (four short requests);
      the other names keep the starting values until you choose one and
      Test. Recommended: as built; fast and coder are quick to test.
- [ ] **L.3, as built (30 Nov, round 88).** (a) **`critic` on Large.** Your
      box names its models by role and reports no context, so Automatic
      finds nothing and says "Automatic: standard". Large asks for nothing
      new until 8.3, so setting it now changes nothing today and is ready
      for 8.3. Recommended: set critic to Large in the A server… box; set
      fast to Compact only if it is a small model (which model is fast?).
      (b) **An online model's name is not read.** A small model reached
      online (a Llama 8B through Hugging Face, say) still gets the standard
      prompts, because reading its name would change what an existing setup
      sends with nothing changed by you (rule 11). Recommended: read it too,
      in a small follow-up, so a small online model gets the compact prompts
      as a small one on your server does; say no to keep online models as
      they are. (c) **A server you have never tested** is sized as before
      (standard) even when its name says small: the name and context are
      read once you press Test or set its models up, the same line L.2 drew
      for every setting. Recommended: as built. (d) **The context field**
      (L.2's (c)): not added; Prompt size is the simpler choice for the
      prompt's size, and the figure matters for L.7's budget. Recommended:
      add it with L.7 if LiteLLM's `max_input_tokens` is not set. (e) **The
      estimate's time** still uses rough seconds per request (15 to 45 on
      this computer or a server, 3 to 8 online); your box's measured speed
      (30 tokens a second written, 421 read) could give a truer figure.
      Recommended: yes, in a small follow-up. (f) **The thresholds**: under
      40B compact, 100B and over large, a context under 16,000 tokens
      compact. Recommended: as built until 8.3 measures.
- [ ] **L.7, as built (30 Nov, round 89).** (a) **The Context for your
      box.** LiteLLM reports none, so on your box nothing is fitted yet (a
      guess never shortens or refuses a request). Recommended: type the
      context llama.cpp was started with (`-c` / `n_ctx`, per model) into
      A server… ▸ each model ▸ Context, or set `max_input_tokens` in
      LiteLLM's model settings and press Test; tell me the figures if you
      would like them checked. (b) **A model whose context is not known**
      (a model trained in the Training Studio, a Hugging Face model online,
      your box until (a)) is sent as before. The app could use a careful
      figure by prompt size (8,192 compact, 16,384 standard, 32,768 large)
      and shorten on it. Recommended: no until 8.3 measures; a guess would
      change requests that work today. (c) **The chats' fixed sizes** (the
      Assistant's 12 turns, the planner's 12,000 and Plot's 16,000
      characters) are kept, and a chat is shortened further only when it
      does not fit. Retiring them would let a large model keep more of a
      long chat word for word, but changes what a long chat sends today.
      Recommended: yes, in a small follow-up after you have tried this
      round. (d) **The part that does not change first** in every prompt
      (instructions, cards and facts before the passage, so llama.cpp reads
      less the second time): not done, since it changes the text of every
      prompt. Recommended: in 8.3, measured on the box. (e) **The
      Critique's reports and the other fixed cuts** rely on the last guard:
      too long, their earlier turns and reply are shortened, else the plain
      sentence. Recommended: as built; give a report its own way to shrink
      if you see the sentence with a small model. (f) **"What was sent ▸"**
      is a line (in the chats, under an interview answer, in the card's
      heading, in the letter's note), not a new fold-out on cards.
      Recommended: as built (no new control).
- [ ] **L.4, as built (30 Nov, round 90).** (a) **Thinking on a reading.**
      Checked on your box with no setup, `fast` spent the Emotion reading's
      700 tokens thinking (asked twice) and gave no answer; with Always off
      it answered in 5.5 s. L.2 turns thinking off only for questions of 400
      tokens or fewer. Recommended: tick **Always off (long reads too)** for
      `fast` in A server… (and for `critic` if you see the same); 8.3 can
      measure whether thinking helps a reading. (b) **Readings made before
      this round with Change…** (one test, the same words, two models) now
      share one card too. Recommended: as built (it is what "both are kept,
      the larger shown first" says). (c) **A second reading never has a
      stand-in**: if the server does not answer, you get one sentence, not a
      reading by another model. Recommended: as built (you chose that
      model). (d) **Ask another model ▾ on Review's cards** (an Analyze ▾
      report) is not built (the brief). Recommended: not until you ask; the
      Critique's own picker already runs a report again with another model.
- [ ] **L.6, as built (30 Nov, round 91).** (a) **Where the tick lives.**
      There is no Project ▸ Properties; the tick is where the project's
      kind is set (Revise ▸ Prose Profile ▸ Project Targets, under the
      Kind), which adds no count. Recommended: as built; say if it should
      also be offered in the New project box. (b) **The model at home** for
      a kept project is General chat / lookup's model when that is on this
      computer or your box, else AI Settings' local model (when local models
      are on). A task's own box (Critique on `critic`, say) is not borrowed
      for other tasks. Recommended: as built; set General to the box if you
      want the box to answer for a kept project. (c) **No online stand-in,
      ticked or not** (your answer (d)): with only an online key and the box
      off, a task on the box now gives the plain result instead of Claude's
      answer. Recommended: as built. (d) **A server outside your home
      network** (a rented machine at a public address) counts as online:
      passed over for a kept project, listed "(online)" in Ask another
      model ▾. Recommended: as built; if you use one you trust, say so and
      the A server… box can get a "this server is mine" tick. (e) **The
      letter asks every time** it is written on an online model (the book
      check's own box already asked before each run). Recommended: as
      built. (f) **Background judging** ("Also judge changed chapters in
      the background") on an online model says its size once, in that box;
      the later quiet runs ask nothing. Recommended: as built; untick it if
      you would rather be asked each time. (g) **"AI turned off"** (L.1's
      (a)) is unchanged here. (h) **A background run still going when you
      open another project** reads the tick of the project open at the
      moment it sends. Recommended: 8.1b carries each job's own project's
      tick (noted in its brief).
- [ ] **S.2, as built (30 Nov, round 92).** (a) **"Always on" for
      thinking.** The A server… box has two ticks ("Thinking can be turned
      off", "Always off"), no Always on. S.2 reads Always on as: Test saw
      the model think, and "Thinking can be turned off" is clear; such a
      model is never asked again with thinking off after an empty answer.
      Recommended: as built (no new control); say if you want a third
      choice, Thinking: Automatic · Always on · Always off, in place of the
      two ticks. (b) **The two flaky tests and the worker abort** were not
      reproduced (6 group runs and the full suite passed). The likely
      causes are written in S.2's *Outcome*: the Companion's notice keeps
      the newest window's sender, and Python's collector may free an old
      widget on the grammar worker's thread while LanguageTool starts.
      Recommended: leave them until they show again; the next time one
      fails, its worker's earlier tests are the place to look. (c) **The
      two old LanguageTool servers** (68799 and 69480, started 04:18 and
      04:21, parent gone) could not be stopped from a session. Recommended:
      stop them yourself (`kill 68799 69480`); new ones are stopped by S.2.

- [ ] **8.1b, as built (30 Nov, round 93).** (a) **The request in hand at
      Pause, quit or a project switch.** Pause lets it finish and keeps its
      chapter (design §9); quitting lets it finish too if the app is still
      running, else that chapter is judged again next time; after a project
      switch its result is dropped (rule 15: the project is no longer the
      open one). Recommended: as built. (b) **A chapter edited while the job
      reads it** is dropped and left to judge; the job does not go round
      again for it (the next check, or the background option, does).
      Recommended: as built; say if a finished job should take one more
      pass over chapters changed meanwhile. (c) **The overnight job on
      `/tasks`.** The box still takes the question in the address, so a
      chapter-sized question goes by completions (port 4000), and that
      request is lost if the app quits mid-request (the chapter is asked
      again next time); short questions on port 8000 keep their task number
      in the job file and are fetched after a restart. Recommended: as L.2's
      (a): a JSON body on `/tasks`; then point Book check & long reads at
      port 8000 if you want the box to work on with the app closed. (d)
      **"Waits its turn"** is a sixth state (`queued`) beside 8.1a's five.
      Recommended: as built. (e) **A model busy in another program** (M.1)
      during a job makes it wait and retry like a server that went away;
      Cancel on the wait pauses it ("You cancelled the wait for the
      model"). Recommended: as built. (f) **The Critique's "Stop"** still
      reads Stop when no job runner is there (only inside tests and the
      harness); in the app it is Pause / Resume. Recommended: as built.

- [ ] **8.3, as built (30 Nov, round 94).** (a) **Thinking on the box.**
      Measured: thinking off is better for short answers and long reads
      alike (with it on, 9 of 21 readings were unreadable or cut off, every
      long read spent its allowance thinking, and each took 30 to 140 s in
      place of 2 to 30). The app's default leaves thinking on for any
      question over 400 tokens (L.2), which is where it does the most harm.
      Recommended: tick **Always off** for `critic`, `fast` and `coder` in
      the A server… box (your setting; the app's default is not changed, by
      rule 11). Say if the default itself should become "off for all" for
      a model Test sees thinking. (b) **Prompt size Large for `critic`**:
      the large prompts now exist (the whole chapter in the story read, the
      outline and tension). Recommended: set it (it was recommended in
      L.3's question, and is what the measurements used). (c) **Which
      online model, and how its key is given, for the third measurement**
      ("L.1 to L.6" (f) said yes to one). Not measured: the session may not
      touch the keychain. Recommended: Claude Sonnet (the strongest reader
      the app already names), its key in a file of your own read from
      standard input by `scripts/measure_server_prompts.py --online
      claude:<model> … --key-stdin < <file>` (the command is in
      `server_prompts.md` §4; about 250 requests), run by you or by the next session once you say
      which. (d) **`critic`, `coder` and `fast` look like one model**: the
      same speed and nearly the same answers. Recommended: if they are, use
      one name everywhere (`critic`); if `fast` is meant to be a smaller,
      quicker model, it is not answering faster today. (e) **More false
      notes on long chapters**: on the long samples the story read raised
      19 findings on two clean books, the same with 3,500 words or the whole
      chapter (Gemma 4: 9). Recommended: as built; your Right · Not right
      will show whether the box's notes on your chapters hold up (M.2 keeps
      them notes until scored at 4 in 5). (f) **Box time** was about 2 h 35
      min, over the 2 hours, because thinking-on requests were so slow.
      Recommended: nothing; noted.

- [ ] **L.5, as built (30 Nov, round 95).** (a) **The "From an earlier
      reading" block is off.** Gemma 4 given the box's outline and facts of
      the chapter did worse on the samples (Who knows what: 11 of 25 known
      facts right, against 14 without; Check against the facts: 17 of 20
      found, against 20, though false notes fell from 8 to 4). The samples
      are one short scene each, so the block only repeated what Gemma
      already had; it is meant for long chapters whose scenes the compact
      prompt cuts to 600 words. Recommended: leave it off; measure it once
      on long chapters (a sample set of chapters over 3,000 words would be
      needed: say if one should be written), and turn it on only where it
      scores at least as well. (b) **The book's readings are shown when a
      test is pressed, not as cards when a chapter opens** (12 to 20 a
      chapter would bury your own). Recommended: as built; say if you want
      a "Readings from the book (14)" line instead. (c) **The tick is
      remembered** once ticked, so the next check reads for the Tests tab
      too. Recommended: as built. (d) **Which model's reading is "current"
      for skipping** is per model: running the read on `fast` after `critic`
      reads every chapter again (both kept). Recommended: as built.

- [ ] **P.7, as built (30 Nov, round 96).** (a) **The reader's eye is a
      tick of its own, not part of the book check.** Inside the check it
      would add a request a chapter to every check and to the background
      option's quiet runs without asking. Recommended: as built; say if one
      Start should always read it. (b) **Reader's pull stays on the
      chapter's outline.** The old build notes said the new reading could
      become its source; it would then need a second request for the same
      figure, and the two could disagree. Recommended: as built (Reader's
      pull from the outline, the places from the reader's eye). (c) **The
      box's estimate does not count the reader's requests** (one a chapter;
      the tick's tooltip says so), and the online line ("This sends all 31
      chapters… in about 217 requests") counts the check's only.
      Recommended: add them to both when ticked, in a small later change;
      say if you want it. (d) **The measurement is small**: four invented
      chapters of about 200 words with planted hooks and a planted dull
      stretch, 4 of 4 on the box and on Gemma 4. It shows the reading lands
      on the right places, not how often a real quiet stretch is found.
      Recommended: try it on a project (section 1) and use Right · Not right
      on the Companion's notes; the row stays information (decision 3) until
      something scores it. (e) **The Companion now shows a kept reading
      first** in place of asking again; Read again asks. Recommended: as
      built (rule L5).

- [ ] **C.10, as built (30 Nov, round 97).** (a) **No reading across
      the book as a whole.** Each shared chapter is read on its own (that
      chapter, the two cards and its Who knows what lines, nothing else);
      the turns are found by joining those readings (the model's own "what
      changes" and any measure that moves by two or more). A last request
      with every chapter's reading could name the arc in its own words, but
      it would be asked again whenever any chapter changes, and C.3's kept
      emotional arcs are not sent either (the brief's test: only the
      chapter, the cards and its C.9 lines). Recommended: as built; say if
      you want a one-paragraph summary of the arc as a later small change.
      (b) **A model on this computer or online is offered**, with the
      number of chapters and a rough time (online asks first, and a project
      kept on your machines never reaches it). The brief recommended
      leaving it off until the server arrived; the server is here, and the
      choice is yours each time. Recommended: as built; say if it should
      be the server only. (c) **"Against your notes" read a betrayal as
      going against a note** once on each model in the measurement (she
      "trusts him more than her family", then leaves him when he betrays
      her). The prompt asks for actions against the notes "not a change the
      story itself has caused". Recommended: as built; they are the model's
      notes with Right · Not right, so your answers score it (M.2).
      (d) **The measurement is small**: two invented four-chapter books with
      a planted betrayal and a planted contradiction; the box found both in
      2 of 2, Gemma 4 the turn 2 of 2 and the contradiction 2 of 2 but not
      the fall in trust (it marked trust "not shown"). Recommended: try it
      on a pair you know well (section 1).
- [ ] **The try against the box (30 Nov, round 98).** (a) **"Dialogue fits
      the speaker" cannot judge without the voices.** The scan flagged the
      planted line (Tom speaking exactly like Margaret) and one false one;
      the box cleared both ("Pedantic phrasing suits Tom"), because the
      judging prompt shows only the flagged line, not how each speaker
      usually talks. Recommended: a small piece that adds two or three of
      each speaker's usual lines to that check's judging request, measured
      on Gemma 4 and the box before it is switched on; until then the scan's
      flags on this check are best read with the model's clearing as a note.
      (b) **The box's context is not known until a request is refused.**
      LiteLLM reports none, so the app assumes 16,384 tokens for `fast`
      (32,768 when set to Large) until the box refuses a request and names
      49,152 (8.3). Recommended: type 49,152 in each box model's **Context**
      field in the A server… box (no code change). (c) **A voice job with
      nothing to stand in** (the box off, Writing & rephrasing on Gemma 4
      not in memory) writes nothing in the background and says "No other
      model is set up to stand in", though Gemma 4 is set up (it is only not
      loaded, on purpose). Recommended: leave the behaviour; the words could
      say "Gemma 4 is not loaded, so nothing was written" in a later small
      change.


**Dead code, round 99 (30 Nov): kept, for you to decide.** (a) **The
character timeline** (`src/ui/characters/`, 376 lines: life events for a
character on a drawn timeline, with witnesses) has never been reachable in
the app since the first commit, though the data it edits (`life_events` on a
character) is still in the model. It is a folder, so it was not deleted.
Recommended: delete it unless you want a timeline of a character's life on
their page, in which case it becomes a small piece to wire in. (b) **Helpers
that look like lost wiring, not dead code**, kept: `format_bytes` (the corpus
manager's sizes "by your chosen rules": ≥ 0.8 GB in GB, then MB, then KB;
nothing shows sizes with it); `stop_background_backfill` (the voice
fingerprint backfill is never stopped on quit); `claims_answers.take_back`
(taking back a "Not a problem" answer on a claim: no button calls it);
`WorldbuildingAgent.check_consistency` (a model consistency check for a world
element: no button calls it). Recommended: wire `format_bytes` and
`stop_background_backfill` in a small change; delete `take_back` and
`check_consistency` unless you want those features. (c) Helpers used only by
tests or the harness (about 45) were kept: they are how those check the app.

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
- [x] [V.6](pieces/57b-V.6-voice-profiling-model.md) Voice profiling's own model (any task on its own server) — built 28 Nov, round 38, for review (section 1, "Voice profiling's own model (V.6)"); tried against the box 30 Nov (round 98)

**D2. The writing habit** (no model needed)
- [x] [H.1](pieces/67-H.1-the-writing-habit.md) Daily and weekly goals, a streak shared across projects (cutting and revising count), a nudge to move on that you can turn off — built, for review

**E. Needs a model** (one model at a time: a run waits for the model, M.1; or on the server)
- [ ] Try [8.2](pieces/65-8.2-editorial-letter.md) Editorial letter with a real model; it is built but untried
- [x] [7.4](pieces/59b-7.4-scene-markers.md) Scene markers kept beside the text — built 27 Nov, round 12, reviewed 27 Nov (section 1, "Scene markers (7.4)")
- [x] Tension follow-ups — built 27 Nov, round 13, reviewed 27 Nov (7.2's Outcome, second addendum; Cydonia now passes with the firmer prompt): remember an unreadable tension answer per chapter text so it isn't asked again; a firmer tension prompt; rerun the proof on Gemma and Cydonia (app closed)
- [x] [7.2](pieces/58-7.2-reverse-outline-with-a-model.md) Reverse outline with a model — built 26–27 Nov, round 11, for review (section 1, "The reverse outline with a model (7.2)"): tension proven (25 of 25 repeat ratings identical); scene readings and tension in the Critique's outline; the two checks were already on the scorecard. V.4's real trial ran in the same round (V.4's Outcome)
- [x] [4.2](pieces/53-4.2-voice-drift.md) Voice drift (prove the measure first; drop it if it fails) — dropped 26 Nov at its gate: the measure cannot tell a model's rewrites from your prose; proof in `scripts/voice_drift_gate.py`
- [x] [9.3](pieces/62-9.3-submission-package-and-marketability.md) Submission package and marketability — built 26 Nov, for review (untried with a real model; section 1, "The submission package (9.3)")

**F. When the server is connected**
- [x] [8.1a](pieces/63-8.1a-job-queue-design.md) Job queue: design — written and reviewed 26 Nov; the eight questions answered as recommended (README decision 17). 8.1b can start once the server is connected.
- [x] [8.1b](pieces/64-8.1b-job-queue-build.md) Job queue: build — built 30 Nov (round 93), for review; checked once on the box
- [x] [P.7](pieces/37-P.7-reader-s-eye-for-the-whole-book.md) Reader's eye for the whole book — built 30 Nov (round 96), for review; measured once on the box and Gemma 4 (invented chapters)
- [x] [8.3](pieces/66-8.3-server-prompts.md) Server prompts — built 30 Nov (round 94), for review; measured on the box and Gemma 4 (`server_prompts.md`); the online model waits for section 3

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
Build order, with S.1, M.1 and M.2 placed among them: the README's [What is left to build](README.md#what-is-left-to-build-no-server-needed). Every brief has a *Code to read first* section.
- [x] [G.1](pieces/90-G.1-a-kind-for-each-manuscript.md) A kind for each manuscript (M) — built 28 Nov (round 40), for review: Kind ▸ on the tree's manuscript right-click, the kind beside the name in ＋ New novella…, one lookup (`project_kind.kind_of`) for the open manuscript; stored in `kind.json` (`"manuscript_kinds"`); a Novel unchanged
- [x] [G.2](pieces/91-G.2-adapted-from.md) Adapted from (M) — built 28 Nov (round 44), for review: the tree's chapter right-click ▸ Adapted from ▸ (and the series page's Status menu), Adapted as ▸ on the source, a quiet note when a source changes (tree hover, What's next, the Companion's card) with Show what changed and Mark as reviewed; stored in `kind.json` (`"adapted_from"`); a project of one kind unchanged
- [x] [G.3](pieces/92-G.3-the-two-column-script-and-the-shot-list.md) The two-column script and the shot list (M) — built 28 Nov (round 49), for review: Two columns… in a Video series' 🎬 menu (said beside shown, times, click to go there, Copy, Export Word/HTML); `[TEXT: …]` and `[GFX: …]` cues; Shot list (Video package, Export Script's save box) and Sound sheet (Podcast package); nothing new stored
- [x] [G.4](pieces/93-G.4-teleprompter-and-captions.md) Teleprompter and captions (S) — built 28 Nov (round 51), for review: five more types in Export Script / Export Transcript's save box: Teleprompter (.txt), Teleprompter, with [pause] (.txt), Teleprompter, full screen in a browser (.html), Captions, estimated times (.srt, .vtt); nothing stored
- [x] [G.5](pieces/94-G.5-the-pacing-map.md) The pacing map (S) — built 28 Nov (round 52), for review: the pacing map in Hook & Retention's Pacing part (a strip, a measure for each stretch over the limit with nothing new, the marks as a list); the limit in Prose Profile ▸ Length; stored only when changed (`"pacing_limit"` in `kind.json`)
- [x] [G.6](pieces/95-G.6-talk-time-and-breaks.md) Talk time and breaks (S) — built 28 Nov (round 50), for review: Who speaks… (each speaker's time and share in the episode and the season, a note over a share you set) for a Podcast and a two-voice Video series; talk time in the package's Speakers; `[AD BREAK 60s]`, `[AD BREAK: sponsor, 1:30]` and `[BREAK: …]` beside the minutes and listed with their times; stored only when a share is set
- [x] [G.7](pieces/96-G.7-the-guest-sheet.md) The guest sheet (S) — built 28 Nov (round 53), for review: Guest sheet in a Podcast's or Video series' package (guests from People / Characters, an introduction, questions in order with follow-ups, ticked and moved, Avoid); Fill in without a model, Draft questions with your model (sent only the page and the plan); Insert into the script adds `HOST: …` lines at the cursor, replacing nothing; Copy, Word, Markdown; stored in `submission.json` beside the part's package, earlier versions kept
- [x] [G.8](pieces/97-G.8-bring-in-a-transcript.md) Bring in a transcript (M) — built 28 Nov (round 54), for review: ＋ New episode from a transcript… on a Podcast or Video series manuscript's right-click in the tree; .srt, .vtt, text or Word; a preview (speakers matched, a new person or left as written, the length, times as headings or none); Cancel changes nothing; a new recorded part at the end through the editor, the ear checks off for it until turned on; stored in `kind.json` (`"transcripts"`) only once used
- [x] [G.9](pieces/98-G.9-the-quote-ledger-and-the-fact-check-sheet.md) The quote ledger and the fact-check sheet (M) — built 28 Nov (round 55), for review: the Claims report's second view, Quotes (every quotation, who said it from People, its source, date and record, a state you set: unchecked, checked, approved; no source or off the record first; "worded differently" noted); the fact-check sheet as Word, HTML or CSV from the claims export (public source details only); stored in `kind.json` (`"quote_states"`) only once set
- [x] [G.10](pieces/99-G.10-right-of-reply-and-corrections.md) Right of reply and corrections (S) — built 28 Nov (round 56), for review: People ▸ Asked for comment (how is private); the Claims tab's Right of reply view (not asked first, a note; the sentence offered, inserted only by you); a published article's Corrections in its package, at the end of Export Article newest first, marked ✎ on the series page; stored in `kind.json` (`"people"` → `"asked"`) and `submission.json` (`"article_corrections"`) only once used
- [x] [G.11](pieces/100-G.11-title-variants-and-fit-to-length.md) Title variants and fit to length (S) — built 28 Nov (round 57), for review: Headline and Standfirst variants in the Article package (the ✓ one exported; the title unchanged unless Use as the title); every package's titles with their length and whether the piece delivers them (no model; the model's view a note, scored through M.2); Where to cut for a part over its target, opening Improve on a chosen section; stored only once a variant is marked (`"use"` in `submission.json`)
- [x] [G.12](pieces/101-G.12-one-canon-across-formats-and-the-spoiler-guard.md) One canon across formats, and the spoiler guard (M; a model adds to it) — built 28 Nov (round 47), for review: Across formats under Continuity in the Critique (the model's notes against the other formats' facts, what differs from the source part, the spoiler guard); one-manuscript projects unchanged (section 1, "One canon across formats (G.12)")
- [x] [G.13](pieces/102-G.13-a-voice-for-each-format.md) A voice for each format (M) — built 28 Nov (round 46), for review: the voice read per kind of manuscript and used by every "in my voice" action, saying which; Prose Profile ▸ Your voice; Read for one speaker; a one-kind project unchanged (section 1, "A voice for each format (G.13)")
- [x] [G.14](pieces/103-G.14-start-an-adaptation.md) Start an adaptation (M; needs a model for the draft) — built 28 Nov (round 48), for review: a part's right-click ▸ Adapt into ▸ makes a new planned part in another (or a new) manuscript, linked Adapted from, its plan the source's scenes; Draft it shows the model's draft to Accept or Discard; the original never changes (section 1, "Start an adaptation (G.14)")
- [x] [G.15](pieces/104-G.15-one-release-calendar.md) One release calendar (S) — built 28 Nov (round 45), for review: Show: This manuscript · Everything, by date on the series page (a project with more than one manuscript), What's next across them, CSV and `.ics` export; nothing new stored; a project of one manuscript unchanged (section 1, "One release calendar (G.15)")
- [x] [G.16](pieces/105-G.16-series-tools-for-novels.md) Series tools for novels (M; a model adds to it) — built 28 Nov (round 58), for review: Order in the series… on a manuscript's right-click in the tree; From the earlier books in the Companion's Where you left off (people, open threads, facts fixed so far; no model); Previously in the package (every earlier chapter's summary in order; a page of prose with the writer's model, marked as a draft, versions kept); a later book read against the earlier books' facts (notes, Across the books); with no order nothing changes; stored in `kind.json` (`"book_order"`) only once set (section 1, "Series tools (G.16)")
- [x] [G.17](pieces/106-G.17-readers-comments.md) Readers' comments (M) — built 28 Nov (round 59), for review: Import Readers' Comments… (File, and the Feedback tab's foot) for a Word file's comments and tracked changes or a list of notes, every kind; a preview first, Cancel changes nothing, the same file twice adds nothing; Feedback ▸ Readers (only once used); tracked changes as suggestions on the Next fixes card, Accept or Decline one at a time; no model; stored in `readers.json` only once something is brought in (section 1, "Readers' comments (G.17)")
- [x] [G.18](pieces/107-G.18-callbacks.md) Callbacks (S; a model adds to it) — built 28 Nov (round 60), for review: Said before ▸ in the Companion's Where you left off, Insert a callback, open promises (phrases; the model's as scored notes), Mentioned in the package; nothing new stored; no count rises
- [x] [G.19](pieces/108-G.19-sweep-for-phase-g.md) Sweep for phase G (M, repeatable; last) — built 29 Nov (round 78), for review

**From the answers of 28 Nov** (README decision 20; S.1, M.1 and M.2 after G.1 and before G.2; K.1 after G.19)
- [x] [S.1](pieces/109-S.1-small-changes-from-the-answers.md) Small changes from the answers (twelve small things) — built 28 Nov, round 41
- [x] [M.1](pieces/110-M.1-one-model-at-a-time.md) One model at a time (S): no more "close the app first" — built 28 Nov (round 42), for review (section 1, "One model at a time (M.1, round 42)")
- [x] [M.2](pieces/111-M.2-checks-scored-from-your-answers.md) Checks scored from your answers (M) — built 28 Nov (round 43), for review (section 1, "Checks scored from your answers (M.2, round 43)")
- [x] [K.1](pieces/112-K.1-keys-in-the-keychain.md) Keys in the keychain (S) — built 29 Nov (round 79), for review (section 1, "Round 79: keys in the keychain (K.1)")

**Characters** (added 28 Nov; README decision 21; after G.18, before G.19)
- [x] [C.1](pieces/113-C.1-the-tests-tab-emotion-personality-and-voice.md) The Tests tab: emotion, personality and voice (adds Skyfall to the download list; the prompts: [character_prompts.md](character_prompts.md)) — built 28 Nov (round 61), for review: Write ▸ Tests (inner tabs 4 → 5, agreed), results in Details, a plain result in every tier, Skyfall listed, a model's readings in `readiness.json` ▸ `"tests"`
- [x] [C.2](pieces/114-C.2-character-interview.md) Character interview — built 28 Nov (round 62), for review: the AI Assistant's Interview mode (Tests ▸ 🎤 Interview ▾, a character's page, the Mode list), only facts up to the chosen part, the fact check, Save to their page (notes only), Copy, the newest 20 kept per character in `readiness.json` ▸ `"interviews"`, the plain line without a model, hidden in a true story
- [x] [C.3](pieces/115-C.3-emotional-state-in-the-critique-and-in-suggestions.md) Emotional state in the Critique and in Suggestions — built 28 Nov (round 63), for review: Reports to run ▸ Emotion (unticked to start for every kind, the tick kept per project), the arc by scene, the model's notes with Right · Not right (notes until 20 answers at four in five), the scan without a model, the Whole manuscript row's arcs; Suggestions keep the reading, Show the feeling, the rewrite check's note; no count rises

**More tests** (proposed 28 Nov; README decision 22; [tests_tab.md](tests_tab.md); after C.3, before G.19; waiting for your answer to "C.4 to C.7" in section 3)
- [x] [C.4](pieces/116-C.4-who-said-it.md) Who said it? — built 28 Nov (round 64), for review: 🗣 Voice ▾ ▸ Who said it? on the highlight or the scene at the cursor; the figure beside chance; Try it yourself; Keep the score (the only way a scan or your score is kept); no count rises
- [x] [C.5](pieces/117-C.5-whose-head.md) Whose head? — built 28 Nov (round 65), for review: 🎬 Scene ▾ ▸ Whose head? on the highlight or the scene at the cursor; the strip of each paragraph's point of view, its slips with Right · Not right · Meant; the book check's stored slips used with no call; the Companion's rule moved, unchanged; no count rises
- [x] [C.6](pieces/118-C.6-cold-read.md) Cold read — built 29 Nov (round 66), for review: 🎬 Scene ▾ ▸ Cold read (👁 Reader ▾ later) on the highlight or the scene at the cursor, for every kind (a true story's 📄 Passage ▾); the scan (a new name, a pronoun a first reader can't place, an opening with no place or time; 5, 6 and 5 of 6 planted, 2 false); prompt 10 given only the passage, its answers beside your notes, plan and planned events; Copy for a reader; no count rises
- [x] [C.7](pieces/119-C.7-wants-and-subtext.md) Wants and subtext — built 29 Nov (round 67), for review: 🎬 Scene ▾ ▸ Wants and subtext on the highlight or the exchange at the cursor; without a model the speakers' goals and what the text shows (unanswered questions, changes of subject, lines that trail off); prompt 11, one line per speaker beside their goal, the turn, the "no subtext" note; hidden in a true story; Cydonia 24B (compact) want right 21 of 30; no count rises
- [x] [C.8](pieces/120-C.8-tone.md) Tone — built 29 Nov (round 68), for review: 🎬 Scene ▾ ▸ Tone (first) on the highlight or the scene at the cursor, for every kind (a true story's 📄 Passage ▾); the scan (tone words in the narration and the rhythm; 22 of 25 passages written for it) or, below the bar, the plan and the rhythm; prompt 12 blind to the plan, the strip of where it turns; your plan's Tone beside it as a note; the characters' Emotion beside it as information; Cydonia 24B (compact) tone right 23 of 25, turns said too often (16 of 20 with none); no count rises
- [x] [C.9](pieces/121-C.9-who-knows-what.md) Who knows what, and what they assume — built 29 Nov (round 69), for review: 🎬 Scene ▾ ▸ Who knows what below a line "this chapter", on the whole chapter; per character May know, Told, Wasn't there (with who was there), your notes, and the scan's Speaks of it (3 of 6 planted lines, none false); prompt 13 in its own module, registered in the one registry; Knows · Doesn't know · Assumes, Too soon, the reader's irony; ＋ Note who knows… into story memory; on a character's page too; C.2's interview narrowed to what they were there for or told; no count rises
- [x] [C.10](pieces/122-C.10-relationships-across-the-book.md) Relationships across the book — built 30 Nov (round 97), for review: 🤝 How they see ▸ on a character's page; what the text shows in every tier; a job reads each shared chapter (prompt 14) and keeps it per pair; how each sees the other, where it turns, notes against your notes; measured once on the box and Gemma 4 (invented chapters); no count rises

**Eight more tests** (asked for 28 Nov; README decision 22; each needs C.1; before G.19)
- [x] [C.11](pieces/123-C.11-senses.md) Senses — built 29 Nov (round 71), for review: 🎬 Scene ▾ ▸ Senses (📄 Passage ▾ in a true story) on the highlight or the scene at the cursor; in the narration, a bar per sense (sentences that use it, of how many), never used here, the paragraphs' strip, the words with Go to; Compare with the whole manuscript, when asked, in memory only; with a model, prompt 21 takes figures of speech out of the counts; information, no note; nothing stored in any tier; no count rises
- [x] [C.12](pieces/124-C.12-whose-narration.md) Whose narration? — built 29 Nov (round 73), for review: 🗣 Voice ▾ ▸ Whose narration? (before Say it aloud; greyed with what it needs until two narrators have planned chapters) on the highlight or the scene at the cursor and eight passages spread through the narrators' chapters, names and dialogue removed; the scan by `voice_fingerprint` from each narrator's other chapters (20 of 48 on two published novels, chance 17); C.4's card, figure, Try it yourself and Keep the score; prompt 15 in its own module; Go to opens a passage's chapter; hidden in a true story; no count rises
- [x] [C.13](pieces/125-C.13-say-it-aloud.md) Say it aloud — built 29 Nov (round 70), for review: 🗣 Voice ▾ ▸ Say it aloud (🗣 Say it aloud in a true story) on the highlight or the scene at the cursor; F.5's five checks for the ear, ticked or not, on a Novel's spoken lines (☐ Read the narration too, for an audiobook), a script as heard, or an article's paragraphs; each line that trips with Go to and its time aloud, the longest stretch without a breath, per speaker; Right · Not right in the ear check's own counts; 🔊 Read it aloud; no model, nothing stored; no count rises
- [x] [C.14](pieces/126-C.14-check-against-the-facts.md) Check against the facts — built 29 Nov (round 72), for review: 🎬 Scene ▾ ▸ Check against the facts (after Who knows what) on the highlight or the scene at the cursor, against the earlier chapters' facts and the Physical description of those named; the book check's current Continuity shown with no call; Differs from their page (a scan's note) and Touches a fact; prompt 16 in its own module, This passage establishes never written to the style sheet; hidden in a true story; no count rises
- [x] [C.15](pieces/127-C.15-hook-and-opening.md) Hook and opening, on a passage — built 29 Nov (round 74), for review: 👁 Reader ▾ after 🎬 Scene ▾ (Cold read moved into it; after 📄 Passage ▾ in a true story) ▸ Hook and opening, on the highlight or the open chapter's first 300 words (a script's first 30 seconds); the first sentence and the Opening pages' own scans (8 of 16 placed, 12 of 18 look-backs, 4 false), F.6's hook for a script; prompt 17 in its own module (Hook, Promises, Pull, Waiting, Ending); the Opening pages' current reading shown with no call; Open Opening pages or the Hook report; nothing toward readiness; no count rises
- [x] [C.16](pieces/128-C.16-pacing-and-tension.md) Pacing and tension, on a passage — built 29 Nov (round 75), for review: 👁 Reader ▾ ▸ Pacing and tension ("Pacing" in an article, no model asked), on the highlight or the scene at the cursor; the measures in every tier (sentence and paragraph length, dialogue, beside the chapter's and the manuscript's, the genre's where set; seconds for a script), a strip per paragraph; the tension curve's current reading of whole scenes shown with no call; prompt 18 in its own module on the curve's 1 to 5; Open the tension curve; nothing toward readiness; measures never stored; no count rises
- [x] [C.17](pieces/129-C.17-reader-engagement.md) Reader engagement, on a passage — built 29 Nov (round 76), for review: 👁 Reader ▾ ▸ Reader engagement on the highlight or the scene at the cursor; where a reader may drift (the Opening pages' and the Overly descriptive scans, each shown at two in five; 4 of 9 marked drifts found) and what the text shows; prompt 19 in its own module (held, drifted, skimmed; Best; Lost me; Pull); the book check's pull beside when current; one reader's view on every card; Copy for a reader; Open Reader's pull; nothing toward readiness; no count rises
- [x] [C.18](pieces/130-C.18-setups-and-payoffs.md) Setups and payoffs, on a passage — built 29 Nov (round 77), for review: 👁 Reader ▾ ▸ Setups and payoffs on the highlight or the scene at the cursor; the scan of names and things followed through the other chapters (Returns here 12 of 15, Comes back later 7 of 7 shown; Only here 3 of 15, not shown); the book check's outline of these words shown with no call when current; prompt 20 in its own module (Sets up, Pays off) with the earlier setups the book check has not seen paid off; the app looks ahead (returns in chapter N, or a question with Meant); G.18's promises in a series; Open Setups never paid off; nothing toward readiness; no count rises

**The server and larger models** (asked for 29 Nov; README decision 23; [larger_models.md](larger_models.md); "L.1 to L.6" answered 29 Nov: the recommendations)
- [x] [L.1](pieces/131-L.1-any-task-on-any-model.md) Any task on any model (no real server needed) — built 30 Nov (round 86), for review
- [x] [L.2](pieces/132-L.2-the-server-as-a-connection.md) The server as a connection (no real server needed) — built 30 Nov (round 87), for review; checked once on the box
- [x] [L.3](pieces/133-L.3-prompt-size-by-the-model.md) Prompt size by the model, not the place (no real server needed) — built 30 Nov (round 88), for review
- [x] [L.7](pieces/137-L.7-every-request-fits-its-model.md) Every request fits its model (no real server needed; asked for 29 Nov) — built 30 Nov (round 89), for review
- [x] [L.4](pieces/134-L.4-a-second-reading.md) A second reading (no real server needed) — built 30 Nov (round 90), for review; checked once on the box
- [x] [L.6](pieces/136-L.6-before-anything-goes-online.md) Before anything goes online (no server needed) — built 30 Nov (round 91), for review
- [x] [L.5](pieces/135-L.5-read-once-used-by-all.md) Read once, used by all — built 30 Nov (round 95), for review; measured once on the box and Gemma 4; the prompt block is off (section 3)
- [x] The try of [V.6](pieces/57b-V.6-voice-profiling-model.md) and [L.1](pieces/131-L.1-any-task-on-any-model.md) to [L.3](pieces/133-L.3-prompt-size-by-the-model.md) against the box — tried 30 Nov (round 98), for review: the voice jobs, tasks through `task_model`, Test, a `/tasks` number across a restart and Prompt size on the real box; three small fixes (see each brief's "Tried against the box")

**The Companion** (asked for 29 Nov; README decision 24, settled 29 Nov; the next piece to build)
- [x] [D.15](pieces/138-D.15-the-companion-tests-apart-from-details.md) The Companion: tests apart from the chapter's details (no model needed; built 29 Nov, round 80)
- [x] [D.16](pieces/139-D.16-the-ai-sidebar-is-called-chat.md) The AI sidebar is called Chat (asked for 29 Nov; decision 25; built 29 Nov, round 81)
- [x] [D.17](pieces/140-D.17-the-chapter-outline-lives-in-the-planner.md) The chapter outline lives in the Planner (asked for 29 Nov; decision 25; built 29 Nov, round 82)
- [x] [D.18](pieces/141-D.18-chat-joins-the-side-panel.md) Chat joins the side panel, and the separate sidebar goes (asked for 29 Nov; decision 25; built 29 Nov, round 83)
- [x] [D.19](pieces/142-D.19-reviews-results-in-the-companion.md) Review's results in the Companion (asked for 29 Nov; decision 25; built 30 Nov, round 84)

- [x] [D.20](pieces/143-D.20-the-companion-beside-chat-on-every-screen.md) The whole side panel (Planner · Feedback · Companion · Chat) on every screen (asked for 30 Nov; after D.19, before the L pieces; built 30 Nov, round 85)

- [x] [S.2](pieces/144-S.2-before-the-box-pieces.md) Before the box pieces: three fixes (written 30 Nov from L.4 and L.6's findings) — built 30 Nov (round 92), for review; checked once on the box

## 6. Finished when

- [ ] Every box in the README tracker is ticked or deliberately cut (the plan for novels ends at 9.1; phase F, other formats, follows it).
- [ ] Every check that is on by default meets the quality target (P.5).
- [ ] The harness counts are at or under `screens_baseline.json` on every
      screen.
- [ ] Both of your projects pass the safety check from 0.3, and open in the
      version of the app from before this plan with nothing missing.
