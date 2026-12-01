# Checklist: the design pass (Nocturne)

Started afresh on 30 November 2026. This file is the order of work for
phase N, the rebuild of the app's look. The look is in
[docs/design/DESIGN.md](../design/DESIGN.md); the plan, rules and tracker
are in [README.md](README.md); each piece's brief is in [pieces/](pieces/).

**The earlier checklist is not here.** Everything through round 99 (the
pieces from 0.1 to the box pieces) is built and committed, so its things
to try, its answered questions and its commit lines were taken out of this
file. Nothing was lost: the whole of it is in git, as of commit `ac3b35b`:

    git show ac3b35b:docs/publishing/checklist.md

Questions in it that you had not answered, and things in it you had not
tried, are still open there. They are not repeated here.

**Keeping this file current.** Every session that does a piece updates this
file before it stops:

- tick the piece in section 5;
- correct, in section 1 under the piece's phase, what the writer should
  try, if what was built differs from what is listed;
- add a commit line under "When you are happy" at the end of section 1;
- add to the end of section 3 any decision it needs, with a
  recommendation;
- add a Round bullet to "Where things stand", and correct the Tests line.

The writer ticks sections 1 to 3. A session never ticks those for them. A
session records an answer the writer gives in italics under its item.

**Where things stand** (30 November): the app is the light app described in
[DESIGN_v2.md](../design/DESIGN_v2.md). Nothing of phase N is built.

- **Round 100** (30 November): **the design pass, planned.** No code
  changed and no test was run. Your twelve mocks of a dark look
  (`docs/design/stitch_modern_dark_ui_redesign/`) became a design the app
  can be built to, [DESIGN.md](../design/DESIGN.md) ("Nocturne": slate
  surfaces, one violet accent, three bundled fonts, a dark value for each
  of the thirteen flag colours, and a table of what each screen takes from
  its mock and what it does not). Today's look is kept as the Light
  theme. Two of the mocks' colours were corrected after measuring: their
  grey for small text is 3.8 : 1 on a panel (4.5 is the least that reads
  well) and white on their violet button is 4.2 : 1. The work is
  thirteen pieces in four phases, with a brief each. Found while
  planning: the briefs of the built pieces are no longer in `pieces/` in
  the working tree (they are in git), and `DESIGN.md` at the top of the
  repository had moved to `docs/design/DESIGN_v1.md`; the two links to it
  were corrected.
- **Round 100, later the same day: placement and pictures added.** You
  asked for more of the mocks ("the placement of boxes, generated art").
  DESIGN.md gained *Screen layouts* (a drawing of where every box sits
  on each of the nine screens, and how each folds at 1024 wide) and
  *Art* (the project's own pictures shown where the mocks show art;
  nothing generated unasked; the mocks' sample pictures not shipped).
  The briefs of N.5 to N.11 now build to those drawings. Still not
  taken: anything the app has no content for. Three questions were
  added (n, o, p) and two changed (e, f) in section 3. No code changed.
- **Round 100, later again: as close to the mocks' look as the app can
  get, and no new features.** You said "the closer we get the better",
  then "we don't need to build any new features. we want to get close to the look and feel". All
  sixteen questions are answered from that (section 3). Three things
  changed for the look: the chapters list goes on every screen with room
  for it; line icons replace emoji in Nocturne; and on a large screen
  the app uses the mocks' larger text. N.13 now ends with a side-by-side
  comparison of each screen with its mock. A phase that would have added
  the mocks' extra boxes was planned and then taken out at your word:
  the pass is four phases and thirteen pieces, as first written. Not
  taken: anything the app does not already have, a hand-drawn title bar,
  and glow. No code changed.

Tests: 4,439 after round 99 (checked 30 Nov on 4 workers, 4 min 39 s, no
failures). Round 100 changed no code and ran no tests.

## The four phases

Each phase ends with something you can look at and a point to commit. A
phase does not start until the one before it has passed its gate in
section 2.

| Phase | Pieces | What it does | What you see at the end |
|---|---|---|---|
| **1. Foundation** | N.1 to N.4 | The two themes and the switch between them; the fonts and the two sets of sizes; the shared parts (buttons, fields, tabs, cards); every hand-written colour moved onto the theme | Choose Nocturne and every screen is dark and readable, though not yet arranged like the mocks. Light is unchanged |
| **2. The writing desk** | N.5 to N.7 | The window's frame and the chapters list, on every screen where there is room; the page, the ribbon, the flags and the hover card; the side panel's four tabs and the Improve window | Write looks like the mock and is arranged like it, with everything it has today |
| **3. The other screens** | N.8 to N.11 | Revise, Story, Publish and Studio, then Settings and every remaining window, each laid out as its mock with the project's pictures in place | Every screen and box in the app is in the new look and arrangement |
| **4. Finish** | N.12, N.13 | Line icons in place of emoji; the last sweep; a side-by-side comparison with the mocks; Nocturne becomes what the app opens in | A fresh start of the app is Nocturne; Light is one menu entry away |

Throughout phases 1 to 3 the app still opens in Light. You switch to
Nocturne (View ▸ Theme, then reopen) to try what a piece built.

## 1. Try what is built

Nothing is built yet. Each list below is what to look at once its piece
is done. Open the app, choose View ▸ Theme ▸ Nocturne, and reopen it.
Compare with the mock in
[stitch_modern_dark_ui_redesign/](../design/stitch_modern_dark_ui_redesign/)
for the look, and with [screens/](../design/screens/) for what should
still be there.

**Before any piece: the plan (round 100)**
- [ ] Read [DESIGN.md](../design/DESIGN.md) beside the mocks. Is anything
      you wanted from a mock in a "Not taken" column of its *Screens*
      table?
- [ ] Read the brief of N.1 (`pieces/150-N.1-…`) before its session
      starts: it sets how the two themes are held and chosen, which every
      later piece builds on.

### Phase 1. Foundation

**Everywhere (N.1 to N.4)**
- [ ] View ▸ Theme offers Nocturne and Light. Choosing one says it takes
      effect the next time the app opens, and it does.
- [ ] In Nocturne the window is dark slate; no white box, white list or
      white field is left on any screen you open.
- [ ] No text is hard to read: no dark grey on slate, no light grey on
      white.
- [ ] Titles, buttons and figures are in the three new faces; figures
      (counts, grades, times) are monospaced.
- [ ] One violet button per screen; every other button is an outline.
- [ ] A button that deletes is rose, and still asks first.
- [ ] A colour you chose yourself (a faction's, a highlight in the text)
      is the colour you chose.
- [ ] View ▸ Theme ▸ Light, reopened, is the app exactly as it was.

### Phase 2. The writing desk

**The window (N.5)**
- [ ] The five main tabs are words with a violet line under the chosen
      one. Menus (File to Help) open dark with readable entries.
- [ ] The chapters list: the project's name and size at the top, word
      counts in a column at the right, the open chapter filled violet;
      Prev and Next under the name; add and move at the foot, with the
      daily goal's bar under them when a goal is set (question n).
- [ ] The status line reads in mono; the Panel button still opens and
      shuts the side panel; Ctrl+\ still does too.
- [ ] Detach a screen into its own window: it is dark, and goes back.

**Write (N.6)**
- [ ] The page is a rounded dark panel; on a wide window the text column
      stops at a comfortable width and is centred.
- [ ] Above the page, one line names the part and the chapter, with the
      chapter's target at the right when it has one (question o). The
      ribbon's tools are on the same row as its tabs.
- [ ] Your font and size are what they were. Bold, italic, underline and
      the heading styles look right on the dark page.
- [ ] Each kind of flag has its colour and you can tell them apart:
      spelling rose, grammar emerald, overused sky, repeated purple,
      style amber. Long, hard-to-read and sticky sentences are washed,
      and the text over a wash is still easy to read.
- [ ] Hover a flagged word: the card floats above the text, names the
      problem in its colour, and its fixes, More ▾, Add to dictionary and
      Ignore all work.
- [ ] Right-click with and without a selection: the same entries as
      before (7 and 11).
- [ ] Home, Review, Insert, Draft and Tests: every control is where it
      was. At 1024 × 600 each ribbon is still one row.
- [ ] Text you coloured or highlighted in an older chapter, if you have
      any, is still readable.
- [ ] Export a chapter and open the print preview: black on white, as
      before.

**The side panel and Improve (N.7)**
- [ ] Planner, Feedback, Companion, Chat: all four tabs, on every screen.
- [ ] Companion: This chapter / Whole book / Results as one segmented
      control; each section a card that opens and shuts and remembers;
      "Find the next fixes" the one violet button.
- [ ] A Next fix card shows the before and after with added text on green
      and removed text struck through on rose.
- [ ] Chat: your messages and the assistant's are separate blocks; the
      box grows as you type; Send works.
- [ ] Improve: the four tabs, the versions with their voice match, "Your
      version", the rating row, Close and ✔ Accept.

### Phase 3. The other screens

**Revise (N.8)**
- [ ] The scorecard reads at a glance: one coloured band per stage over
      its columns, cells as small coloured chips, a dash where nothing
      was checked.
- [ ] Under it, the bar of ready / needs work / problem and the legend.
- [ ] Top to bottom the Critique reads: the headline, the stage ribbon,
      the scorecard, the hint, "Detailed critique" (scope, reports and
      the model side by side on a wide window, with Run Critique in the
      third), then the report.
- [ ] Prose Profile and Attributions: a row of figures in tiles under
      the title, then two columns of cards.
- [ ] Click a stage on the ribbon: its checks show or hide as before.
      Click a chapter or a cell: what the checks found opens as before.
- [ ] Run a critique: the report is readable, and its links work.
- [ ] Prose Profile and Attributions show everything they showed.

**Story (N.9)**
- [ ] Plot: the logline at the top, the arc under it on dark with the
      three acts washed, then events as cards two across under each
      act's heading; all six inner tabs are there.
- [ ] Characters: the list at the left with Add under it; at the right
      the picture first, with Upload and Generate beside it, then basic
      information, description and personality as cards. Every field is
      there. In a true story the words say People.
- [ ] A character with a picture shows it; one without shows "No
      picture yet". Nothing was generated that you did not ask for.
- [ ] World: the kinds of element as chips with counts; the chosen
      element's picture beside its name, its facts in a row, and its
      picture or map beside its notes. The map, the faction graph and
      the timeline are drawn on dark and their labels are readable.
- [ ] Narrow the window to 1024 wide: the right-hand cards drop under
      the list in one column and nothing is cut.

**Publish and Studio (N.10)**
- [ ] Publishing: packages as cards at the left; the chosen one at the
      right with a row per document and its main action in a strip at
      its foot; its details below in two columns. Every button is there.
- [ ] Visuals: settings at the left with Generate at their foot; the
      picture large at the right, its variations in a row under it, the
      recent ones below.
- [ ] Visuals' gallery: a grid of picture cards, and the one you choose
      shown large at the right with what the app knows about it.
- [ ] Video Studio: the preview at the top left, the inspector at the
      right, the timeline across the foot with each block's picture on
      it; drag a block; open each editor box.
- [ ] A picture whose file you have moved away shows the empty place and
      says so; put the file back and it returns.

**Settings and the rest (N.11)**
- [ ] Settings: every page reachable from the list at the left (if
      question g was a yes); each group of settings a card, the words at
      the left and the control at the right; every setting on the page
      it was on; Save and Cancel at the foot at 1024 × 600.
- [ ] New Project, the Training Studio, the Model Hub, every export and
      import box, the launcher: dark, readable, nothing missing.

### Phase 4. Finish

**Icons (N.12)**
- [ ] Every button that had an emoji has an icon and the same words.
- [ ] The icons look the same weight as the text beside them.
- [ ] In Light the emoji are still there.

**The last look (N.13)**
- [ ] Look through N.13's side-by-side pictures (each screen at 1440 wide
      beside its mock). For each difference it lists, the reason given is
      one you accept.
- [ ] A fresh start of the app opens in Nocturne without choosing it.
- [ ] Open both of your projects: nothing is missing, and saving changes
      nothing but what you changed.
- [ ] One project of each other kind looks right.

**When you are happy**
- [ ] Commit round 100: the design pass, planned (`docs/design/DESIGN.md`
      (new), with the mocks and the two older design files beside it;
      thirteen briefs in `docs/publishing/pieces/`; this file started
      afresh; the plan's README, `look-and-feel.md`, `CLAUDE.md` and the
      app's README). No code.
- [ ] For anything you reject, untick it in the README tracker and write
      why under the piece's *Review notes*.

## 2. At the end of each phase

Your gate before the next phase starts. Each is a few minutes.

- [ ] **Phase 1 passed.** In Light the app looks exactly as it did. In
      Nocturne you opened every main tab and the side panel and could
      read everything. Committed.
- [ ] **Phase 2 passed.** You wrote in Nocturne for a session on one of
      your projects: flags, the hover card, the Companion's next fixes
      and the Improve window all worked as before. Committed.
- [ ] **Phase 3 passed.** You opened every screen and Settings in
      Nocturne at your usual window size and once at the smallest
      (1024 × 600). Nothing is missing or cut off. Committed.
- [ ] **Phase 4 passed.** The app opens in Nocturne; both projects pass
      the safety check (`scripts/check_project_safety.py`). Committed.

## 3. Decide

Sixteen questions. Each has a recommendation, and the briefs are written
to the recommendations, so building can start before they are answered.
An answer that differs changes the brief named beside it. **Questions a,
b, j and m should be answered before phase 1 starts, and e, n and o
before phase 2**; the rest can wait until the piece named.

*30 Nov, the writer: "can we add some of the placement of boxes,
generated art; etc. the look and feel is dramatically improved from
Stitch."* So each screen now takes its mock's arrangement of boxes and
shows the project's pictures where the mock shows art
([DESIGN.md](../design/DESIGN.md), *Screen layouts* and *Art*).
Questions e and f were changed to match and n, o and p were added.

*30 Nov, later, the writer: "the closer we get the better. i'll take recommendations that get there."*
So all sixteen are answered: each as recommended, except where a
different answer brings the app closer to the mocks at a cost you would
accept (e, h and m). The answer is written under each.

*30 Nov, last, the writer: "we don't need to build any new features. we want to get close to the look and feel".*
So question k is answered "none", and the phase that would have added
the mocks' extra boxes (N.14 to N.17) was taken out again. Three answers
still add something small to a screen because the mocks' look depends on
it, and each shows only what the app already has: the chapters list
beside every screen (e), the daily goal's bar under it (n) and the line
above the page (o). Say if you count any of those as a new feature and
it comes out. Nothing here
is ticked for you; untick or rewrite any answer you disagree with.

- [ ] **a. Light stays as a choice.** View ▸ Theme ▸ Nocturne / Light,
      taking effect the next time the app opens. Light is today's app
      exactly: its colours, fonts and shapes. Recommended: yes. It is how
      the pass is proved safe (Light must draw the same pictures as
      before), it suits a bright room, and it costs one menu entry.
      (N.1)
      *Answered 30 Nov: yes, as recommended. Light stays.*
- [ ] **b. When Nocturne becomes the look you get without choosing.**
      Recommended: only at the last piece (N.13), when every screen passes
      in it. Until then the app opens in Light and you switch Nocturne on
      to try each piece. Otherwise screens not yet restyled would show
      light text on white boxes. (N.1, N.13)
      *Answered 30 Nov: as recommended: at N.13.*
- [ ] **c. The page behind your text.** The mock has a dark page with
      near-white text. Recommended: the page follows the theme and there
      is no separate "paper" switch; Light is the paper choice. Exports
      and print stay black on white whatever the theme. (N.6)
      *Answered 30 Nov: as recommended: the page follows the theme.*
- [ ] **d. The font of your text.** The mock shows a serif at 14.
      Recommended: no change. Your font and size on the Home ribbon stay
      as you set them, and a new project starts as it does today. (N.6)
      *Answered 30 Nov: as recommended: your font and size are not changed.
      (This is one place the app will differ from the mock, which shows a
      serif; set a serif on the Home ribbon to match it.)*
- [ ] **e. The chapters list on every screen,** as most mocks place it.
      Recommended: yes, on a window 1280 px wide or more; below that it
      stays on Write only, as today, because at 1024 × 600 it would take
      the 240 px the side panel needs. Away from Write, choosing a
      chapter in it chooses the chapter the side panel is about (what
      Change ▾ above the panel's tabs does today; Change ▾ stays). **This
      one needs your yes before it is built:** it puts the list's buttons
      on screens that do not have them, so those screens' counts rise by
      the list's (rule 13). The "Project Bible" links under it (Dramatis
      Personae, World & Lore, Editorial Flags) are not built: they repeat
      the Story and Revise tabs. (N.5, built last in it)
      *Answered 30 Nov: **yes: the chapters list goes on every screen**
      where the window is 1280 px wide or more, and you agree to those
      screens' counts rising by the list's. N.5 builds it and records the
      new figures in `screens_baseline.json` under your agreement of this
      date. The "Project Bible" links are not built.*
- [ ] **f. The Asset Library's layout, inside Visuals.** The mock makes
      it a third Studio screen. Recommended: no new screen (rule 13), but
      Visuals' own gallery takes its layout: a grid of picture cards at
      the left and the chosen picture large at the right with what the
      app knows about it. Its filters, sort, paging and batch actions are
      not built. If you want the library as a screen of its own, it is a
      piece after N.13. (N.10)
      *Answered 30 Nov: as recommended: the layout inside Visuals, no new
      screen. Its filters and sort are not
      built.*
- [ ] **g. Settings as a list of pages down the left** in place of the row
      of tabs across the top. Recommended: yes. The same pages with the
      same names in the same order, nothing renamed or moved between
      pages; the row of tabs no longer has to scroll at 1024 wide. The
      mock's "Filter settings" box is not built. (N.11)
      *Answered 30 Nov: yes: the pages down the left.*
- [ ] **h. Line icons in place of emoji** (✍️ Write, ✨ Improve, 🔍 Analyze
      and the rest), each before the same words. Recommended: yes, as its
      own piece near the end (N.12), because emoji draw differently on
      macOS and Windows and sit badly on a dark surface. The set would be
      Material Symbols (Apache 2.0 licence), bundled. Say no and N.12 is
      skipped; nothing else depends on it.
      *Answered 30 Nov: **yes: line icons replace emoji.** N.12 is built, in
      Nocturne; Light keeps the emoji so that it stays exactly today's app.*
- [ ] **i. The top bar.** The mocks put the menus in a hand-drawn title
      bar with the model's name, the book's word count and an avatar.
      Recommended: none of the four. The system's title bar and menu bar
      stay (window snapping and full screen keep working); the model is
      chosen per task, so one name would be wrong; there are no accounts.
      (N.5)
      *Answered 30 Nov: as recommended: the system's title bar stays. A
      drawn one would be closer to the mocks but loses window snapping and
      full screen, so it does not "get there" at an acceptable cost. The model's name and the word count at the
      top are not built.*
- [ ] **j. Three bundled font families** (Plus Jakarta Sans, Inter,
      JetBrains Mono; all SIL Open Font License; about 2 MB together).
      Recommended: yes. Without them macOS and Windows draw different
      apps. Used by Nocturne only; Light keeps the system font. (N.2)
      *Answered 30 Nov: yes: the three families are bundled.*
- [ ] **k. Things the mocks invented.** Among them: a pacing-rhythm bar
      chart and "Flow cadence" under the text; a radar chart and
      "proximity" to named authors in Prose Profile; copyright-office
      compliance in Attributions; a query "pipeline" chart and
      Kindle / B&N / IngramSpark compile buttons in Publishing; Hero's
      Journey and Story Grid views of the plot; brushes and "Extend +4s"
      in the Video Studio; "Test All Engines" in Settings. Recommended:
      none is built in this pass. Tick this to confirm, or name any you
      want and it becomes a piece of its own with its own brief.
      *Answered 30 Nov, the writer: "we don't need to build any new features. we want to get close to the look and feel".
      **None is built.** No new feature and no new box of figures comes
      from the mocks; the pass is the look, the placement and the
      project's own pictures.*
- [ ] **l. Screen titles and the line under them.** The mocks keep
      today's titles ("Writing Critique & Reports", "Agent Management &
      Publishing"), which differ from the tab names. Recommended: no word
      changes in this pass; the line under a title shows when the window
      is 900 px tall or more and is the title's tooltip below that.
      (N.8 to N.10)
      *Answered 30 Nov: as recommended: no word changes.*
- [ ] **m. Sizes.** The token file sets text at 14 px and titles at
      30 px. Recommended: keep the app's sizes (13 px text, 22 px titles)
      so every screen still fits 1024 × 600 without buttons wrapping.
      (N.2)
      *Answered 30 Nov: **changed by your answer: the mocks' sizes on a
      large screen.** When the app opens on a screen at least 1440 px wide
      and 900 px tall it uses the mocks' sizes (14 px text, 30 px titles);
      on a smaller screen, and at 150% scaling, it uses the app's (13 px and
      22 px) so everything still fits 1024 × 600. Chosen when the app opens,
      like the theme. (N.2)*
- [ ] **n. The daily goal's bar at the foot of the chapters list,** as
      the mock places it, when a goal is set. Recommended: yes. It is a
      bar and a figure, not a button; the Companion's link that sets the
      goal stays where it is. (N.5)
      *Answered 30 Nov: yes.*
- [ ] **o. A line above the page** naming the part and the chapter, with
      the chapter's target and how far along it is when it has a target.
      Recommended: yes. It is text, not a control, and it is hidden when
      the window is under 700 px tall so the page keeps its height.
      The mock's "3% drafted" is shown only if the app already works out
      such a figure; nothing new is measured for it. (N.6)
      *Answered 30 Nov: yes.*
- [ ] **p. Pictures.** Recommended: every picture the project already
      has is shown where its screen's layout has a place for one (the
      portrait on a character's page, a world element's picture beside
      its name and its notes, the large picture and thumbnails on
      Visuals, frames on the Video Studio's timeline). **Nothing is
      generated unless you press Generate,** an empty place says "No
      picture yet", and the mocks' own sample pictures are not put in
      the app. Tick to confirm, or say if an empty place should offer
      to generate one. (N.9, N.10)
      *Answered 30 Nov: as recommended: the project's own pictures; nothing
      generated unasked.*

## 4. For every piece from here on

**The routine**

- [ ] Read the brief, including *What has changed since this brief was
      written*. Write any changes under *Review notes*.
- [ ] Start a fresh session: "Do the piece in docs/publishing/pieces/NN-….md."
      (Or: "Do the next piece." The next one is the first unticked line
      in section 5.)
- [ ] The session ends with: its tests passing, the full suite run once,
      the harness's pictures in both themes, the *Outcome* filled in, the
      tracker ticked, **this checklist updated**, nothing committed.
- [ ] Try it in Nocturne on a real project. Commit if you are happy.

**Every piece proves** (the session says in its *Outcome* how each was
shown; a piece is not ticked in section 5 until all hold)

- **Light is untouched.** The harness's pictures in Light match the run
  made before the piece (`--compare`), image for image. A difference is
  explained in *Outcome* or fixed.
- **Both themes, four sizes.** The piece's screens are drawn in Nocturne
  and in Light at 1024 × 600, 1440 × 900, 2560 × 1440 and 150% scaling;
  the harness ends "RESULT: no problems".
- **No count rises** above `screens_baseline.json` for a Novel, in either
  theme. No control is added, removed or renamed. A box may move on its
  own screen to where DESIGN.md's *Screen layouts* puts it; nothing moves
  to another screen. The *Outcome* lists every control on the piece's
  screens before, and where each is after.
- **Shortcuts and tab order hold.** Every keyboard shortcut still works,
  and Tab moves through a rearranged screen in reading order.
- **Pictures.** Only pictures the project has are shown; nothing is
  generated or sent to a model that was not before; a missing file
  leaves its stored path alone.
- **No words change.** A test compares the words of every button, tab,
  menu entry and title on the piece's screens with the list made before
  it.
- **No colour value outside the tokens** in any file the piece touched
  (the guard test's list grows by those files).
- **Readable.** The harness's contrast report names no text under
  4.5 : 1 on the piece's screens in Nocturne.
- **One coloured main button** on each of the piece's screens.
- **Nothing stored changes.** A project from before the piece opens,
  looks and saves unchanged, a Novel's file byte for byte, in either
  theme. The theme is an app setting, never written into a project.
- **Every kind.** The piece's screens are drawn for one project of each
  kind as well as a Novel; no "chapter", "novella", "manuscript" or
  "book" is fixed into a layout.
- The piece's tests, then the full suite once. Nothing committed or
  staged. The app not started. No harness or LanguageTool process left
  running.

## 5. The pieces, in order

One piece per session, top to bottom. No model and no server is needed
for any of them.

**Phase 1. Foundation** (in this order; nothing looks different in Light after any of them)
- [ ] [N.1](pieces/150-N.1-the-themes-tokens-with-light-kept.md) The theme's tokens, with Light kept (M)
- [ ] [N.2](pieces/151-N.2-fonts-and-the-type-scale.md) Fonts and the type scale (S–M; needs N.1)
- [ ] [N.3](pieces/152-N.3-the-shared-parts-in-nocturne.md) The shared parts in Nocturne (M; needs N.1, N.2)
- [ ] [N.4](pieces/153-N.4-colours-that-bypass-the-tokens.md) Colours that bypass the tokens (M, repeatable; needs N.1, N.3)

**Phase 2. The writing desk** (N.5 first; then N.6 and N.7 in either order)
- [ ] [N.5](pieces/154-N.5-the-window.md) The window: main tabs, menus, the status line, the chapters list (M)
- [ ] [N.6](pieces/155-N.6-write-the-page-the-ribbon-flags.md) Write: the page, the ribbon, flags, the hover card (M; needs N.5)
- [ ] [N.7](pieces/156-N.7-the-side-panel-and-the-improve-window.md) The side panel's four tabs and the Improve window (M; needs N.5)

**Phase 3. The other screens** (in any order)
- [ ] [N.8](pieces/157-N.8-revise.md) Revise: Critique and the scorecard, Prose Profile, Attributions (M)
- [ ] [N.9](pieces/158-N.9-story.md) Story: Plot, Characters, World (M)
- [ ] [N.10](pieces/159-N.10-publish-and-studio.md) Publish and Studio (M)
- [ ] [N.11](pieces/160-N.11-settings-and-the-remaining-windows.md) Settings and the remaining windows (M, repeatable)

**Phase 4. Finish**
- [ ] [N.12](pieces/161-N.12-icons-in-place-of-emoji.md) Icons in place of emoji (M, repeatable; in Nocturne)
- [ ] [N.13](pieces/162-N.13-the-sweep-and-nocturne-becomes-the-look.md) The sweep, and Nocturne becomes the look (M, repeatable; last)

## 6. Finished when

- [ ] Every piece in section 5 is ticked or deliberately skipped, and
      every gate in section 2 is ticked.
- [ ] N.13's side-by-side pictures show no difference from a mock that
      is not on its list of reasons.
- [ ] `src/ui` holds no colour value outside the theme's token tables
      (the guard test covers every file).
- [ ] The harness draws every screen in Nocturne and in Light at the four
      sizes with "RESULT: no problems" and no text under 4.5 : 1.
- [ ] Every count is at or under `screens_baseline.json`.
- [ ] Light draws the pictures it drew before N.1.
- [ ] Both of your projects pass the safety check, and open in the
      version of the app from before this pass with nothing missing.
- [ ] [DESIGN.md](../design/DESIGN.md) matches what was built: any token
      or part that changed during the build is corrected there.
