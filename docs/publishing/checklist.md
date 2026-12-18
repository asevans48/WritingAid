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

**Where things stand** (1 December): phases 1 and 2 (N.1 to N.7 and N.12) and N.8 are built, not committed. The app
still opens as the light app described in
[DESIGN_v2.md](../design/DESIGN_v2.md); View ▸ Theme ▸ Nocturne switches to
the dark theme at the next start.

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
- **Round 101** (30 November): **N.1, the theme's tokens, with Light
  kept.** View ▸ Theme ▸ Nocturne / Light, taking effect the next time
  the app opens. Every colour the app's shared code used now comes from
  one of two tables in `src/ui/theme.py`: Light holds today's values,
  checked character for character against a copy taken before, and
  Nocturne holds DESIGN.md's. In Nocturne the window, menus, tabs,
  buttons, fields and dialogs are dark; screens that set their own
  colours still show light patches (the chapters list, the scorecard's
  cells), which N.4 and the screen pieces fix. Light is unchanged: of
  1,964 pictures, the 411 that differ from the run before are all ones
  that differ between two runs of the old code too (times, dates, folder
  names). The harness draws either theme (`--theme`) and now counts text
  that is hard to read: 2,419 in Light today, 357 in Nocturne. One
  decision while building: tints are stored as solid colours, because
  painted widgets cannot read see-through ones (DESIGN.md corrected).

- **Round 102** (30 November): **N.2, fonts and the type scale.** In
  Nocturne the interface is in Inter and titles in Plus Jakarta Sans,
  with figures and small labels in JetBrains Mono (all bundled, free
  licences, 1.7 MB). On a screen 1440 × 900 or larger it uses the mocks'
  larger sizes (14 px text, 30 px titles); on a smaller screen or at 150%
  today's sizes, so everything still fits 1024 × 600. **Your text on the
  page keeps its font in both themes**: the first drawing showed the new
  font reaching it, and one rule now keeps it as it was. Three windows no
  longer fitted with the wider font and were fixed without making text
  smaller (the Import Guide's copy buttons, the export summary, the Video
  Studio's preview, whose file name now ends in "…" when long, in Light
  too: the one change you will see in Light). Light is otherwise
  unchanged. Found: two tests that passed alone failed in the parallel
  run because they found a window an earlier test left open; both fixed.

- **Round 103** (30 November): **N.3, the shared parts.** In Nocturne
  the pieces every screen is made of now look like the mocks: outline
  buttons with no fill, one violet main button, a rose tint for buttons
  that delete, fields with a visible edge and a thin violet line when in
  use, drawn tick boxes and radio buttons, tabs over a thin violet line,
  dark lists and tables, raised menus, thin scroll bars, section bars as
  cards with small monospaced titles. Every button and field is the size
  it was. Four new parts are ready for the screen pieces (a segmented
  choice, a figure tile, a screen heading, a progress line). Found: a font
  set in code loses to the app's style sheet, so N.2's small capitals had
  come out in the ordinary font; fixed. Tried and not kept: a shadow under
  menus. One screen looks worse for now: the Planner's beat cards, whose
  small buttons are light on their own pale tints until N.4.

- **Round 104** (30 November – 1 December): **N.4, first session: the
  colours screens wrote by hand.** In Nocturne the white strip beside your
  text is gone, the chapters tree is dark, the Planner's beat cards are
  dark, the launcher is dark, and the card over a flagged word is dark;
  flagged words keep their colours on a dark wash. Hard-to-read text in
  Nocturne fell from 328 places on 148 screens to 13 on 8. Light is
  unchanged. Left for the next session: 168 colours still written by hand,
  most in the Video Studio (many of them a slide's own content).

- **Round 105** (1 December): **N.4 finished; phase 1 is complete.** In
  Nocturne every screen now reads: the last hand-coloured buttons, labels
  and boxes follow the theme, and hard-to-read text fell to one place, a
  colour swatch whose fill is the colour you choose. A picture run now
  fails if Nocturne has any other. Tooltips are floating cards, as you
  asked. Your answers of 1 December are written into the plan: a white
  page with rounded corners in both themes (N.6), icons in both themes
  and sooner (N.12 now comes right after N.6).

- **Round 106** (1 December): **N.5, the window.** In Nocturne the
  chapters list has a card at its top with your project's name and size,
  its counts and the line under the page are in figures, and your daily
  goal's bar sits at its foot when a goal is set. On a window 1280 px wide
  or more the same list now sits beside Story, Revise, Publish and Studio
  too: choose a chapter there and the side panel follows; double-click to
  go to Write. Light is unchanged.

- **Round 107** (1 December): **N.6, the page.** As you asked, the page
  is a white sheet with black text and rounded corners in Nocturne, and
  Light's page has the same rounded corners (nothing else changed in
  Light). In Nocturne the note margin sits inside the sheet, the text is
  a centred column on a wide window, flags and highlights keep their
  paper colours, one line above the page names the manuscript and the
  chapter, and the ribbon's tools sit on the same row as its tabs.

- **Round 108** (1 December): **N.12, the icons.** As you asked, in both
  themes and before the other screens: every emoji on a button, label,
  tab, menu or tree row now draws as a line icon from the mocks' own set
  (Material Symbols Outlined), in the colour of the words beside it (✨
  Improve shows the `auto_awesome` sparkle, 🗑 Delete a bin outline, 🤖 a
  robot outline). The words themselves did not change: the app draws the
  emoji with a small bundled icon font, so nothing saved, exported or
  sent to a model is different. Arrows and signs such as ▸ ▾ ✓ ✕ stay
  text; the red, yellow and green status circles keep their colour;
  emoji you type in a chapter stay in colour.

- **Round 109** (1 December): **N.7, the side panel and Improve. Phase 2
  is complete.** In Nocturne the Companion's "This chapter · Whole book ·
  Results" is one segmented control across the panel; Chat's messages are
  blocks (yours on violet, the assistant's on a card) and its Mode box,
  prompt box and small buttons are dark fields instead of white boxes;
  each Feedback note is a card; the Planner's outline box lost its orange
  edges, and the Chapter Arc is drawn in violet; in the Improve window,
  the Next fix card and the revision window, removed words are struck
  through on a rose wash and added words sit on a green one. Nothing
  moved and no word changed; Light is unchanged.

- **Round 110** (1 December): **your answers to the phase 2 questions.**
  The icons are larger, 1.4 times the text as in the mocks (they were
  1.15), in both themes; rows keep their height. The Chapter Arc's stage
  labels (Expo, Rise, Climax, Fall, End) now sit whole under the arc
  instead of half below the box's edge, in both themes. Emoji you type
  stay in colour, and a section bar's count stays after its title, as
  you chose. Also found and fixed: the two Quotes tests that failed in
  round 109's first full run failed again. The Quotes view, the
  fact-check sheet and Right of reply take the open chapter's unsaved
  words from any open main window, even one of another project, when
  its chapter has the same id. They now take them only from a window of
  the same project. In the app this could have shown another open
  book's quotations; in the tests a window left by an earlier test did.

- **Round 111** (1 December): **N.8, Revise, in Nocturne.** The
  Critique's scorecard: each cell a small chip in its state's colour with
  the figure, a dash where nothing was checked, each column's stage in
  small capitals in its colour over the check's name; the headline, the
  stage ribbon (the stages shown are chips) and the table each in a card,
  with a thin bar of ready / needs work / problem over a legend of dots.
  "Detailed critique"'s three groups sit side by side on a wide window.
  The Critique, Prose Profile and Attributions have large titles; Prose
  Profile's targets and "This chapter" sit side by side; Attributions'
  list and preview sit right under the filter (they were spread down the
  screen). Nothing moved off its screen, no word changed; Light is
  unchanged.

- **Round 112** (1 December): **L.8, local models, as you asked.** The
  Local Models Hub (from the launcher) has ➕ Add for a HuggingFace id or
  link, or a server's address; ⬇ Download and ⏹ Stop with a bar and an On
  disk column; and a Servers box. Write's Settings ▸ Per-Task Models has
  Every task as its first row (a task's own row still wins), and every
  task's list holds the saved servers and says which models are not
  downloaded yet. Nothing was downloaded or sent to a server in testing.

- **Round 113** (1 December): **the grey strip behind the tabs, as you
  asked.** On a Mac, Write · Story · Revise · Publish · Studio (and every
  other row of tabs) sat on a grey band that macOS draws under a tab bar.
  In Nocturne the tab bars now draw no band of their own, so the tabs sit
  on the dark window. Drawn with the macOS style to check (the harness
  draws without it, which is why its pictures never showed the band).
  Light is unchanged.

- **Round 114** (1 December): **N.8b, Revise closer to the mocks, as you
  asked** (labels allowed: README decision 27). The Critique: "REVISE /
  CRITIQUE" over the title, Check the book with the model… and Check
  readiness at the title's right, the verdict on one line in its colour,
  the scan note in an inset box, taller rows, "Detailed critique" as a
  card with its groups numbered 1 to 3, and "No critique run yet" as a
  centred card. Prose Profile: the targets at the left and a card of
  Kind, Checks, Length and Voice at the right. Attributions: the filter
  in a card. Also fixed: in a podcast (or any project whose set-up is
  wide) the Critique ran off the right of the window at 1440 px; it now
  stacks the set-up's groups instead. Light is unchanged.

- **Round 115** (1 December): **N.9, Story, as close to its mocks as the
  app can get** (decision 27). Plot: "STORY / PLOT" over the title; Main
  Plot Summary and Freytag's Pyramid as cards; the chart with each act in
  its own colour, the line shaded through them, a dot at each turning
  point and the stage names on small plates; the six tabs as pills; each
  act under "● ACT I · 2 events" with its events as cards two across and
  a dashed "+ Add event to Act I" card. Characters: the title at the top
  of the list, each name with its role under it. World: its heading, and
  the faction list no longer a large white box. Every card's title now
  sits inside the card in white, as the mocks draw it, on every screen.
  Light is unchanged.

- **Round 116** (1 December): **N.10, Publish and Studio.** Publishing:
  "PUBLISH / PUBLISHING" over the title, the list of agents and packages
  as cards, the two Publish to… buttons side by side; and a fix in both
  themes: in a narrow window "Your details for the title page" now goes
  under the route instead of running off the screen (the narrow Name and
  Pen name fields). Visuals: the settings at the left, the picture and
  the gallery at the right. Video Studio: its tools on one card, a
  quieter grid. The Video Studio keeps its board of cards (question
  N.10 (a)).

- **Round 117** (1 December): **N.8c, the Critique's reports, as you
  asked.** After Run Critique, the Summary and each report's tab show
  each chapter as a card, the model's narrative in an inset with a
  violet bar, the headings in small capitals, and Strengths, Major issues
  and Minor issues in green, rose and amber. The words and every link
  (the ratings, 👍 👎, ＋ Add to World…) are as they were.

- **Round 118** (1 December): **N.11, Settings and the other windows.**
  Settings' list of pages as the mock: no box round it, the chosen page
  on a violet tint with a violet edge (it was a solid violet bar). The
  launcher's "CreativeOS" as a large title. The character interview's
  replies were white bubbles with light words in Nocturne; they are dark
  cards now. Every other window (New Project, the Training Studio, the
  Models Hub, imports, exports, checkpoints) was looked at and already
  takes the look. **Phase 3 is complete.**

- **Round 119** (2 December): **N.14, Prose Profile as the mock, as you
  asked.** Four figures across the top (Target, Measured, On target as
  "4 of 6" measures, Voice); Project and scope and Project Targets at the
  left, with suggestion chips under Tone, Style and the new Point of
  view, and two more new fields, Comparable authors and Do not write
  (your rules, as chips). At the right: This chapter with a radar of its
  measures, Against your voice (the chapter beside your whole
  manuscript) and Notes on this chapter (do-not-write words found, and
  the scorecard's open issues). The new fields go to Rephrase, Improve,
  the chat and the Critique with the rest of the profile, and are saved
  only once you type in them. In both themes.

- **Round 120** (2 December): **N.13, the sweep; the app now opens in
  Nocturne**, as you agreed. An install that never chose a theme opens in
  Nocturne and says once in the status bar: "This is the new look. View ▸
  Theme ▸ Light brings back the old one." A theme you chose in View ▸
  Theme is kept. Every file of the interface is now under the colour
  guard; six keep colours for a named reason (a map's and a slide's own
  colours, which are your data, and the Video Studio's group timeline,
  drawn dark in both themes as before). Each mocked screen was set beside
  its mock can be made with `scripts/mock_pairs.py`. **Not finished:**
  the written list of each screen's differences from its mock, new
  Nocturne pictures in `docs/design/screens/`, and the safety check on
  your own projects (I found none on this computer to run it on).

- **Round 121** (2 December): **W.1, the world check in the chat**, as you
  asked. Type "check the story against the worldbuilding" (or click it in
  Worldbuilding mode): first what needs no model (names with no record, a
  character dead and then seen, a faction's capital or leader that names
  nothing), then the Worldbuilding model reads each record beside the
  passages that name it. Each discrepancy is a card: Fix the record (with
  Undo), Fix the text, It's intended, Talk it through. Nothing changes
  without your click.

- **Round 122** (2 December): **N.15, the Video Studio as its mock**,
  as you asked: two views, Studio first and Board (today's canvas,
  unchanged), switched at the left of the tool card. Studio has the
  chosen scene's preview (its clip played in place, or its still, or
  Generate links), its prompt edited in place, an inspector (who is in
  the scene, its sound, its clips; Generate video clip; More ▾ with the
  card's whole menu) and your short scene cards in a strip across the
  foot (click, double-click, right-click, drag to reorder; it asks when
  the board branches). The second row of tools is under More ▾ in
  Studio. Not built: the time ruler, and the audio and beat lanes under
  the strip.

- **Round 123** (2 December): **N.16, Characters and World as their
  mocks**, as you answered. Characters: a search over the list (it never
  reads a secret or notes), pictures or initials beside each name, a
  header strip with the page's actions, "in 7 of 12 chapters" once
  Across the book has counted, a jump row, and a small tag on each card.
  World: the Section dropdown stays, each entry with its count; in the
  eleven list sections the elements are cards and the chosen one is
  shown at the right to read, with Edit… opening today's editor. No
  count of buttons rose.

- **Round 124** (2 December): **A.1, the chat and the rebuilt screens.**
  One table of tests proves each chat change shows at once on the new
  screens with your choice kept. Two faults were found and fixed: a
  character the chat renamed could get its old name back from the open
  page, and World forgot which element you had chosen. New in the
  chat, each with an Undo link: the Prose Profile (tone, style, voice,
  genre, notes, point of view, comparable authors, the do-not-write
  list), Video Studio scenes (add, change, put in order), the open
  chapter's plan (description, to-dos, a note), and removing a character
  or world element (the app asks first; Cancel is the default). "What
  can you change?" lists it all. Clips and stills are never generated
  from the chat; it says where the buttons are. Not yet tried with a
  real model.

- **Round 125** (2 December): **N.13 finished.** The full harness in both
  themes ended "no problems" (500 screens). The pictures in
  `docs/design/screens/` are now Nocturne's. Each mocked screen was set
  beside its mock and the differences are written in N.13's Outcome
  (most are figures the mocks invent). Your three projects on USB321FD
  (Adelphus, Teller County, Data and AI Foundations) were checked on
  copies: each opens, saves and reopens with nothing lost, and the
  originals were not touched.

- **Round 126** (2 December): **One look (D.8) finished, and what was
  left.** Every colour on every screen now comes from the theme: 40
  lines that wrote a colour by name ("white", "red"), as `rgba(…)` or as
  Qt's own colours, in 23 files, took a token whose Light value is what the screen
  wrote, so Light looks the same. The Video Studio's clip timeline stays
  dark in both themes (your answer); its 31 colours are named in the
  theme. The colour test now fails on any of those forms. Only maps,
  slides and title cards keep colours of their own (they are yours).
  The harness now counts the coloured buttons each screen shows: 21
  screens showed two. Four were fixed (Modal cost's Close, the drift
  window's Measure, Fill with AI, and the Video Studio's ➕ Add in the
  Studio view, where Generate video clip is the main one); the side
  panel beside Characters is two screens, each with its own, and is
  allowed. A screen with two is now a harness problem. Typing in Story
  Planning is kept when the chat changes the outline (A.1 (c)). The
  Light pictures were compared with the app from before the pass: the
  differences seen are the icons, the rebuilt screens, the chapters list
  and the server pieces' new rows; one fault was found and fixed (the
  Characters and World lists showed a sideways scroll bar). Your three
  projects, saved by today's app, open in the app from before the pass
  with nothing missing. 0.5 and D.9 are closed with your answers.

- **Round 127** (2 December): **the open items.** The Video Studio's
  strip has its running-time ruler above the cards, and under them a
  sound lane (each scene's narration or voiceover as a bar of its
  length; click opens the scene's editor) and a beat lane (each scene's
  actions as chips). At 1024 × 600 the lanes scroll inside the strip, so
  the screen still fits. Visuals' gallery is now a grid of picture
  cards with the chosen picture large beside it and its kind, date and
  character (your answer to 3 (f) of 30 Nov, which had not been built).
  The chat's new changes were tried on your server (`critic`) with
  seven requests on a sample project: 7 of 7 did what was asked, in 4
  to 23 seconds. The trial found one fault, now fixed: "Could you make my
  prose profile's tone more wry…" was taken as "measure my prose" and
  never reached the model.

- **Round 128** (2 December): **Local Models set up as Cline sets up its
  models** (L.9, asked for today). Settings ▸ Local Models lists the
  models on this computer, the Gemma 4 family, Cydonia, Skyfall and your
  own: 13 rows here instead of 17, each with what it is good for under
  its name. **Show every model in the catalog** brings back the rest.
  Choose one to see what it is and set its **Context window**, **Max
  input tokens** and **Max output tokens**; the app keeps to them on
  every request. A model on this computer starts at 32,768 and 8,192:
  nothing the app sends today is cut. **Add a model…** takes an
  OpenAI-compatible server (List models asks it) or a Hugging Face id,
  which is then downloaded. Per-Task Models' lists are as they were
  (question L.9 (a)).

- **Round 129** (2 December): **L.9, your answers.** A model on this
  computer now starts with the context that fits this computer's memory
  beside it, worked out from the model's own shape: on this 32 GB Mac
  Gemma 4 31B starts at about 100,000 tokens, Cydonia at 86,000, Gemma 3
  27B at 20,000. Settings warns, in amber, when a context you set may
  need more memory than there is, when a model may not fit at all, and
  before a download that may not fit in memory or on the disk. Servers'
  models are not fitted: their figures are yours. Per-Task Models' lists
  show the same short list, with "More models…" for the rest.

- **Round 130** (2 December): **N.17, Settings as the two Settings
  mocks, and the daily target.** Settings' eleven pages are nine rows
  under two headings, with the mock's plainer names: AI & Privacy,
  Connections & Keys, Local Setup, Your Data, Task Routing; Images & Art,
  Voice & Audio, Writing Tools, Knowledge Bases. Training Data and Your
  Details share Your Data; AI Features and Language share Writing Tools.
  Nothing is removed, and "Filter settings…" finds a page by any word on
  it or by its old name. The foot is Test Connection, then Discard
  Changes and Save & Apply. Local Setup opens with your computer's
  memory, storage and processor. Writing Tools opens with the **Daily
  target**, and the chapters list ends with the mock's DAILY TARGET card
  (share, bar, "1,420 / 2,000 words"), in both looks. Click it to set
  the target.

- **Round 131** (2 December): **Settings ▸ Models and Local Setup,
  rebuilt as the mocks.** You were right that round 130 had changed the
  names, not the pages. Now:
  - **Local Setup** is the readiness card, then a card for each model to
    run here (Gemma 4, Cydonia, Skyfall by default, and any you add),
    each with its own Download; Add a Hugging Face model…; the Hugging
    Face key underneath.
  - **Models** is one list of every model the app can use, on this
    computer, on your servers or online, with Add OpenAI-compatible…,
    Add online model… (Claude, ChatGPT, Gemini), Use as main model and
    Remove.
  - Model Settings and API Keys are now inside Models, folded, and
    nothing is gone.
  - Also fixed: a test that crashed when run after the checkpoint tests
    (it let its QApplication go).

- **Round 132** (2 December): **N.18, one Models page in both Settings
  windows.** **Restart the app first.** Write's Settings had changed in
  round 131; an app left running still shows the old one.
  - The launcher's Settings (CreativeOS) had never been changed. Its
    Cloud Models and Local Models tabs are now one **Models** tab, and
    Write's Models and Local Setup are one **Models** page, both laid
    out as the mock.
  - The page: your computer's readiness, then **one list** of every
    model:
    - the main one first;
    - then those on this computer, your servers', and Claude, ChatGPT
      and Gemini;
    - then Gemma 4, Cydonia and Skyfall to download.
  - Each card carries the button that applies: **Download**, **Use as
    main model** or **Add its key…**. Choosing a card opens its settings
    under it.
  - **Add a model…** takes a Hugging Face model (then downloaded), an
    OpenAI-compatible server, or an online model.
  - The Hugging Face key is under the list. Every older setting is in
    **More model settings**.

- **Round 133** (2 December): **N.18, each task's list follows the
  Models list.**
  - Task Routing, the launcher's Per-Task Models and Every task now
    offer what Models has ready: the models downloaded, your servers,
    and the online models with a key.
  - **More models…** still brings back the rest, and a task keeps the
    model it uses.
  - A key typed on Models counts as soon as you open Task Routing, even
    before Save.

- **Round 134** (2 December): **added models are saved under their
  names.**
  - Fixed: an online model typed in Add a model… (for example
    claude-opus-4-7) was dropped by Write's Settings on Save, because
    its model box was a fixed list. It is now kept.
  - Online models gain Name, Description and Good for. Each added model
    (online, server, Hugging Face) is listed under its name in Models
    and in each task's list.

- **Round 135** (2 December): **the launcher's Settings and Write's are
  one.** A choice made in either window is now made in both.
  - Before, Write's old copy of your models won over the launcher's, and
    the launcher never saw the Hugging Face token Write keeps in the
    keychain.
  - On your files (worked out without writing): both now show Server ·
    critic as the main model, "prefer local" off, and Gemma 4 26B as the
    local model.
  - **Restart the app** before checking.

- **Round 136** (2 December): **on a Mac, each tool window opens
  windowed at the screen's size, never maximized.**
  - Write, the Training Studio and the Model Hub open as a normal window
    on the screen the launcher is on. Each fills the free area (inside
    the menu bar and the Dock) less 8 points at each edge, never
    maximized or full screen.
  - Before, Write had no starting size, so it took one from its contents,
    which could be larger than the screen: the likely cause of the blank
    screen.
  - Other systems are unchanged.

- **Round 137** (2 December): **A.2, large models read the whole
  manuscript.**
  - The chat's context now grows with the model: your 200,000-token
    model gets about eleven times what a small model gets, and the open
    chapter is sent whole (up to about 167,000 characters).
  - The model can call three new tools: a map of every chapter, reading
    a chapter in parts sized to it, and searching the whole manuscript.
  - It gets rules for working in chunks: plan, read in order, write
    notes after each chunk, cite chapters, say what it did not read.
  - It may take up to 12 rounds, and older rounds are compacted when
    they no longer fit.
  - These go with any message about the book or across chapters, and
    always for a large model outside Write mode.
  - A model of 16K or less is unchanged.

- **Round 138** (2 December): **A.3, web research from the chat.**
  - Give the chat a public page's address, or ask it to research
    something: it reads the page (or searches Wikipedia and reads the
    best match).
  - It answers with a SUMMARY (with each source) and HOW TO USE IT:
    where each piece belongs in World, Characters, the Encyclopedia, the
    plot or the Prose Profile.
  - When you say so, it adds them with the chat's actions, including a
    new World ▸ Encyclopedia entry that keeps its source. Each can be
    undone.
  - Never pages on this computer or your network. A project kept on
    your own machines gets no web tools.

- **Round 139** (2 December): **the list of changes.** Whenever the chat
  changes the project, a "Changes made (n)" list follows its reply, with
  anything asked for but not done listed apart. Characters and world
  elements the chat creates used to show only in the status bar.

- **Round 140** (2 December): **"Failed to save project: wrapped C/C++
  object of type QLineEdit has been deleted".**
  - I could not make it happen with your steps (editing a character,
    removing another). I tried the Characters screen in both looks and
    as a true story, and the whole main window with a real save.
  - **Fixed what can cause it:**
    - After a character was removed, the Characters screen still pointed
      at the removed character's closed page. It now lets it go.
    - Saving gathers each screen on its own. A screen whose box has
      already closed keeps its last state, and everything else is saved.
      Before, one closed box stopped the whole save, and the plot, the
      manuscript and the Prose Profile were not gathered either.
  - **If it happens again,** the save still succeeds. The status line
    says which screen kept its last state, and the console gives the
    file and line: please send me that line.

- **Round 141** (2 December): **A.4, the tiers and the adapter's frame.**
  - The app now knows five tiers of model: none, small, mid, large,
    frontier. You can set a model's tier yourself in Settings ▸ Models
    (Tier, beside its limits); Automatic works it out.
  - **No prompt or reply changes yet:** that is A.5 to A.7. A test proves
    the same request sends the same prompt on every tier.
  - Disable all AI now holds on every route, even a task's own setting.
  - A model's failure is said as a failure, never shown as the chat's
    answer or written into a chapter.
  - **Found and fixed:**
    - when General chat's server did not answer, that same server was
      chosen to stand in for itself;
    - the launcher's Settings did not save a model's limits.

- **Round 142** (3 December): **A.5, safe changes and the tool
  registry.**
  - Every change a chat reply makes now has one Undo under the reply.
  - The chat asks first, in one question with Cancel the default, before:
    - a merge;
    - deleting a plot event;
    - rebuilding a chapter's outline;
    - changing more than one field;
    - any change after it read a web page.
  - A block it could not read is listed as not done, instead of the reply
    saying it was added.
  - The chat's tools are in one registry:
    - a small model gets a fifth of the old tool documentation;
    - tags written a little wrong are read anyway;
    - a broken one is asked for once more;
    - calls, repeats and result size are capped.
  - Private values (sources' details, off-the-record names, readers'
    names) are taken out of what the tools send, in code. A web search
    holding one is refused.

- **Round 143** (3 December): **A.6, prompts by tier and house rules.**
  - A small model now gets a general chat prompt of about 3,000
    characters instead of 23,600, and a mid model about 6,000. Large
    and frontier models get the prompt as before.
  - Every chat request, and the Rephrase window, now ends with house
    rules:
    - do not invent;
    - private details never repeated;
    - your spelling (British or American, or older spellings kept);
    - your do-not-write list;
    - the manuscript kind's words;
    - quote exactly;
    - keep your voice.
  - The context preview now shows the prompt that is actually sent.

- **Round 144** (3 December): **A.7, the right amount for each model.**
  - The chat's context now follows the model's tier: a mid model gets
    exactly what it did, a small model half, a large one twice, a
    frontier model three times. What your message names (a character, a
    place) comes first.
  - The critique reads the whole chapter on a large or frontier model,
    instead of the first 2,500 words.
  - Under each reply, a note when it uses a word on your do-not-write
    list, or cites a chapter it did not read.
- **Round 145** (3 December): **A.8, everything works with no model.**
  - With no model, or with AI switched off, the chat answers from the
    project: "chapter 3", a character's or place's name, "find …",
    "chapters". Each answer says it comes from the project, not a model.
  - Assess from Writing makes a snapshot from the chapter's text and
    your notes; the export summary exports the text in full; the
    planner's outline from the text puts a beat where each part begins;
    the long-form writer shows the chapter's plan and writes nothing;
    Rephrase uses its Python
    rewrite. Each says no model made it.
  - With only a model on this computer and no online key, the planner,
    Plot's assistant and Rephrase now use that model instead of saying
    no AI is set up.
- **Round 146** (3 December): **A.9, the chat's prompts measured.**
  - Five requests, three times each, on a made-up project, with the new
    prompts against the old on three models: Qwen 2.5 7B and Gemma 4
    26B on this computer, and your server's model. No frontier model.
  - The new prompts are kept on all three. Small model: rules kept 15
    of 15 against 13, in 3.8 seconds a reply against 12.9. Mid: 14
    against 11. Your server: 15 and 15, with fewer lookup rounds.
  - What the figures changed: a small model is given the "add to the
    project" tags only when you ask to add, keep or change something
    (with them it added a plot event to every scene it wrote); a new
    house rule, add nothing unasked; a WRITING line in the small and
    mid prompts; a tag written without its ">" is now read.
  - Not measured yet: Rephrase, critique and Write mode.
- **Round 147** (3 December): **A.9 (b), Rephrase, Write mode and the
  passage critique measured**, as you answered.
  - Each was run with and without the house rules, on the same made-up
    project and the same three models (your server both as mid and as
    large): 36 requests a model. No frontier model.
  - Kept on every model and task. For example, Write mode on Gemma 4
    26B: 12 of 12 against 11; the passage critique on your server as
    mid: 12 against 11. On the server as large, Rephrase twice gave back
    an "active voice" option unchanged with the rules. Five more runs
    showed the old prompt does the same (3 times against 2), so it is
    the request, not the rules.
  - What it changed: the passage critique (the Improve window on a
    selected passage) now sends its house rules. They were written in A.6 but
    never sent.
  - Not measured: the chapter Critique reports (section 3 asks).
- **Round 148** (3 December): **A.10, chats kept, sized and asked in the
  chat**, as you asked.
  - The chat's questions (make these changes; delete) are asked under the
    reply, with two links, instead of in a pop-up. Nothing is changed
    until you follow "Make the changes" or "Delete".
  - Several chats per project: a row under the chat's header with the
    chats, New, Delete (asked in the chat) and Compact. Clear now starts
    a new chat and keeps the old one. The chats are kept beside the
    project in `<project>.chats.json`, as you chose; the project file is
    not touched, and nothing is written until you chat.
  - The header shows the active chat's context in small green text, as
    a ratio: for example 12,345 / 200,000.
  - Near three quarters of the model's context the chat compacts by
    itself; a chat compacted three times, or still too big, continues in
    a new chat that starts from its summary.
  - The chat panel has four more controls (the list and three buttons),
    as you asked: the counts rise by that much on the screens that show
    the chat.
- **Round 149** (3 December): **the chat "losing" earlier messages.**
  - Your chats file showed nothing was lost: the review of Katherine's
    page was sent with your next message, using 13,495 of 232,000 tokens.
    The model used only the new fact because nothing told it that a
    follow-up builds on its earlier replies.
  - A new house rule for the chat and Write mode says so: use what the
    earlier replies found as well as the new detail, and say what was
    taken from earlier.
  - "Thinking..." is no longer saved as a message in a chat.
- **Round 150** (4 December): **outlines and chapters drafted through
  the chat, planned.** No code changed; no test or model was run.
  - Three surveys of the code came first. What they found:
    - The chat can already write in two ways (Write mode, and the
      long-form tags), and neither checks what it wrote. The long-form
      writer's questions lead nowhere: answering them starts a new plan
      that asks again.
    - The app measures your voice with no model, and no drafting path
      uses those measurements.
    - Nothing says what a chapter's plan lacks, and nothing compares a
      plan with the earlier chapters before there is text.
    - Write mode can put a reply's raw JSON into the chapter when the
      reply is malformed, and "Replace chapter" empties the editor's
      undo with no revision made first. A.11 repairs both.
  - The plan is seventeen pieces, A.11 to A.26 with A.23b, with one shared design:
    [176](pieces/176-A.11-outlines-and-chapters-drafted-through-the-chat.md).
    Seven build or repair parts that stand alone; four tie them
    together; one measures it on Gemma 4 and your server; one keeps
    drafts as training data.
  - It is typed in the chat and offered nowhere on screen (README
    decision 28). No count rises.
  - **Added the same day, at your word:** your voice is measured only
    from words you wrote. Text the chat drafted is recorded
    (`<project>.drafted.json`) and left out until you rewrite it. With
    too few of your own words the chat warns, with the count, before any
    prose; with far too few it stops and asks for a sample. And yes,
    drafts can be kept as training data: piece A.26 puts each beat's
    request, the kept prose, the rejected tries and your own revision
    into the ratings store the Training window already exports from,
    only while data collection is on.
  - **Added later the same day, at your word:** an outline is always
    agreed first, even when the chapter has beats; the chat finds the
    chapter's payoff before outlining and holds it to nine rules; it
    offers ideas for the chapter and for the story, each resting on the
    project and new to it, used only if you take them; one message says
    what is about to be written and nothing is written before **Write
    it**; each beat is written with the whole outline and a running
    record of the chapter so far, and checked against both.
  - **You took the recommendations (4 Dec):** the brief was split into
    one design (176) and a short brief for each piece (177 to 192);
    a made-up project every piece tests on was added (A.12: its
    chapters are public-domain prose by two authors, so there is a real
    voice to measure); an early measurement was added (A.19: does
    rewriting with the named differences move a draft toward the
    writer, before the pieces that rely on it are built); the voice and
    the questions pieces were each split in two; the chapter's running
    record checks only who is present, where and when at first.
  - **Your question, "is it better to write from the outline all at
    once?"** The design now writes in pieces whose size depends on the
    model: a beat for small and mid models, a scene for large ones, and
    the whole chapter in one pass only if A.19's figures show it holds.
    Checks still run beat by beat whatever the size.
  - **Strong, and your own (4 Dec).** You have too little text to train
    a model on yet, so that is set aside; A.26 gathers the pairs
    meanwhile. Five things were added instead: your own lines asked for
    and kept word for word; a list of what is distinctive in your prose
    (favourite words, where your comparisons come from), not only its
    rhythm; several versions of each beat; the flattest sentences
    marked and sharpened with details from your pages; and the habits
    in what you change, noticed and kept as rules only when you say.
  - **The beat window (A.23b; README decision 29).** The chat opens it
    when a beat's versions are ready: a version on one side, your beat
    on the other, paragraphs taken across with a click, and a thin bar
    on top with voice, continuity, plot, your lines, flat sentences and
    words. Under about 900 points wide the two sides become two tabs.
    What you accept is the beat that is used and the pair kept for
    training.
  - Twenty-three questions are at the end of section 3, each with a
    recommendation. Only (c) holds anything back: until you answer it,
    the project file's format is not touched.

- **Round 151** (4 December): **drafting through the chat, built (A.11
  to A.26, all seventeen pieces).** Typed in the chat only ("draft
  chapter 7 with me", "outline this chapter with me"); nothing new on
  any screen except the beat window the chat opens.
  - What it does, in order: what is known and what must be fixed first;
    questions in rounds until nothing essential is missing, the payoff
    first, saved to the project only when you say; ideas if you want
    them, each resting on the project; an outline, always agreed first;
    one message saying what is about to be written, and nothing written
    before **Write it**; each beat written in three versions, checked,
    revised at most twice, and chosen by you in the beat window or by
    the app; a report of what still fails; the draft put in as a new
    revision with your text kept; what could go back to the project,
    offered unticked; and, with data collection on, the draft kept as
    training data.
  - A.19, measured on the server's model and Gemma 4: rewriting toward
    your voice with the named differences made it worse more often than
    better, so the drafting never rewrites for the voice alone; a beat at
    a time holds on both models, and the whole chapter at once does not;
    three versions of a beat leave about a third of the faults one does.
  - A.25, measured three times: every safeguard held on every run (no
    prose before **Write it**, nothing written with an essential answer
    missing, every planted gap, clash and flat payoff raised, a planted
    continuity break caught). Six checks and prompts were corrected from
    the figures; after them the server's outline passed first time and
    its draft was nearer the made-up writer than the other (2.70 against
    3.75; "yours" is under 1.2, so no draft yet sounds like its writer).
  - Found and fixed on the way: "go on" did not end the questions; the
    payoff's "late" rule, its plot match and its "opens" rule were
    wrong; "night, then morning" was called time running back; "the last
    one" took the first idea; a theme showed as a function's name; the
    sentence splitter crashed every draft; "write this chapter" in Write
    mode was taken by the new drafting session (Write mode keeps its own
    flow).
  - The keychain prompts you saw: every keychain read of the app's goes
    through one switch that refuses under a scratch home folder, which
    each run used, and every run after you said had the keychain turned
    off outright too. The server run was stopped at once. The prompt
    names the app that asked (ProWritingAid Everywhere was open).
  - Not done: the outline of the rest of the story; the long-form tags on
    the new engine (question (g)); A.25's hand counts on twenty; the
    continuity read in the measurements (no Book check model was set).
    Six questions are at the end of section 3, Round 151 (a) to (f).

- **Round 152** (4 December): **a chapter revised from its critique,
  planned.** No code changed; no test or model was run.
  - Two surveys of the code came first. What they found:
    - A critique's findings are plain sentences: no passage, no place,
      no fix per item. The reports ask the model for "Passage: … / How
      to strengthen: …" items and nothing reads them back.
    - A critique is kept by chapter title, with nothing to say the
      chapter has changed since.
    - Nothing in the app shows a change inside the chapter. Chapters
      are saved as plain text, so a highlight cannot live in the file,
      and should not.
    - The parts to build on exist: highlights that follow the text
      (the source links), the Next fixes card for one change at a time
      (readers' tracked changes use it), "put back" from the final
      sweep, the Improve window for a rewrite, and all of A.11 to A.26
      (the voice, the checks, the session in the chat).
  - The plan is ten pieces, A.27 to A.36, with one shared design:
    [194](pieces/194-A.27-a-chapter-revised-from-its-critique.md).
    Four build parts that need no model (a made-up chapter with
    planted faults, the critique as notes, the changes kept, the
    highlights and their review); two write and measure (the rules and
    the engine, an early measurement); four tie it to the chat and the
    Critique and measure the whole.
  - What you will see: **Revise from this critique…** on Revise ▸
    Critique, or "go over the critique with me" in the chat. The chat
    reads the notes out a few at a time; you say do it, do it this
    way, not that one, leave it. One message says what is about to
    change; nothing changes before **Revise it**. The revised chapter
    comes back with every change highlighted and your text kept as a
    draft. Each change: **Accept** (the highlight goes), **Put back**,
    **Rewrite…**; or **Accept all**, **Put all back**.
  - Built from what A.19 and A.25 measured: a passage at a time, never
    the chapter in one request; three versions; no rewrite for the
    voice alone; a passage that cannot be mended without inventing is
    left as it was and said.
  - **Added the same day, at your word ("Passages should flow
    naturally"):** a revised passage must read as one piece with what
    is before and after it. A rule for the model, seven checks on every
    version (a "he" with no name left behind it, a "But" with nothing
    to answer, something referred to after its sentence was cut, a
    repeated join, an echoed word, a jump in rhythm, time and place
    carried across), every join read again once the chapter is whole,
    and flow measured by figures and by hand in A.32 and A.36.
  - One new button (README decision 30). No count rises on Write.
  - **A fault you met, planned as A.37, to be built first:** "Lets plan
    this chapter." followed by the plan gave the plan back as a
    chapter's JSON. The chat only recognises a planning request under
    300 characters, and the tag the model is shown first makes a new
    chapter. A.37 sees a told plan in code, whatever its length, puts
    the description and the beats into the chapter's plan with Undo
    (asking first when it would write over what is there), and answers
    in one line. Brief:
    [205](pieces/205-A.37-a-plan-told-in-the-chat-updates-the-chapters-plan.md).
  - **Mended the same day (code, 2 tests): "I could not find the
    chapter 8".** Your chapters are in the subproject "Rifle Creek: The
    Cresson Incident"; the main manuscript has none. The chat looked up
    a chapter named by number or title in the main manuscript only
    (`plan_changes._chapters`, `chat_reach._chapter`). Both now look in
    the manuscript that is open. Full suite: 5,211 passed.
  - **Planned as A.38, to be built after A.37:** "draft chaoter 8" (a
    slip of the keys) was not seen as a request to draft, so the
    general chat wrote about 700 words into its reply, cut off
    mid-sentence, and nothing reached the chapter. A.38 reads the
    slip, sizes every request to the model's room, continues or names
    a cut reply, puts the finished draft in the chapter's editor, lets
    you type an answer wherever links are shown, and removes "follow a
    link above". Why 32,000 still cut is not yet known: its first step
    measures that on the box. Brief:
    [206](pieces/206-A.38-a-chapter-asked-for-in-the-chat-is-written-whole-into-the-chapter.md).
  - **Your answers of 4 Dec, written into the plan:** a revision is a
    new draft made by the AI, highlighted only where it changed; you
    accept one highlight at a time; **Make it the main draft** when you
    are done; the draft that was main is kept and **Delete the old
    draft…** removes it after asking. **Planned as A.39:** a summary of
    each chapter kept beside the project, so the model knows the story
    so far; you can see and correct it in the chat. Brief:
    [207](pieces/207-A.39-the-story-so-far-kept-and-given-to-the-model.md).
  - **Planned as A.40: the best way to write a beat, before any
    fine-tuning.** Seven ways are tried against today's on the made-up
    project: the model continues your own pages instead of following a
    description of them; it is given whole scenes of yours; its stock
    words are barred; sampling settings; five versions against three;
    single sentences written again; and the best of these together.
    Each is measured for closeness to the writer, copied text, fixes
    and joins. What wins becomes how that tier writes, and you get a
    page of unlabelled pairs to judge by eye. Brief:
    [208](pieces/208-A.40-the-best-way-to-write-a-beat-measured-then-used.md).
  - Ten questions are at the end of section 3, A.27 (a) to (j), each
    with a recommendation. Only (a) and (b) change what is built.
- **Round 153** (4 December): **A.37 to A.39 built**, by Opus 5.5.
  - **A.37, a plan told in the chat.** "Lets plan this chapter." and
    the plan now goes into the open chapter's plan: the description
    and the beats, with Undo, asked first when the plan already holds
    something. The reply is one line and the beat titles. A reply that
    tries to make a new chapter for one that exists asks instead. Not
    tried on the server: your message was the only real sample, and
    your story does not go to the box from a session.
  - **A.38, whole chapters into the chapter.** "draft chaoter 8" is
    read as chapter 8. Every beat request is sized to the model, and a
    beat the model cuts off is carried on (up to three times) or ends
    at its last whole sentence, never mid-sentence. A draft missing
    beats says so and offers **Go on writing**. A whole draft goes into
    an open, empty chapter at once. Every link in a session can be
    typed; anything else gets the choices in words ("follow a link
    above" is gone), and the general chat no longer answers alongside.
    A general reply cut at the limit says so with **Go on**; a passage
    of story offers **Put it in chapter N…**.
  - **A.39, the story so far.** A short summary of each chapter, kept in
    `<project>.story.json` beside the project once one is made (by the
    Book check model, or from the plan and scenes with none), stale
    when the chapter changes, your corrections kept. It goes to the
    drafting questions and the told plan. "show me the story so far",
    "chapter 5's summary is wrong: …", "read chapter 5 again".
  - What was left out is in each brief's Outcome: notably the told
    plan's "no place or point of view" note, joining a continued
    general reply into one bubble, adding beats to the chapter one at a
    time, and skipping drafting questions the summaries answer.
- **Round 177, X.2** (12 December): **X.2 built: the search's test set,
  and its plain faults mended**, by Opus 5.5. No model was run; every
  text measured is invented.
  - **The search has a score now.** 81 questions and passages on an
    invented project, each with the items that should be found, across
    seven tasks: the chat, its search tool, Rephrase, World word, a
    beat, Strengthen and the reference library.
    `scripts/measure_retrieval.py` scores what reaches each task's
    prompt. The figures are in `docs/publishing/retrieval_scores.md`,
    and a later change may not lower them.
  - **Before and after** (nDCG at 10, where 1 is perfect): overall
    0.306 to 0.539.
    - The reference library: 0.083 to 1.000.
    - The chat's search tool: 0.197 to 0.827.
    - The chat's found context: 0.562 to 0.590.
    - Rephrase, World word and Strengthen stay at 0. Each finds its own
      passage or card first; X.4 is the piece that fixes that.
  - **Four faults mended:**
    - The chat's search tool now looks under the kinds the project
      really has. Before, it never found chapter text, factions, places
      or plot events.
    - The reference library finds an article from a question written as
      a sentence. "How did medieval lords hold land?" used to find
      nothing.
    - One long item at the top no longer empties what is found.
    - The chat's found context is cut at the end of an item, never in
      the middle of a sentence. Its size is now counted in tokens, as it
      was fetched. That gives the chat up to about four times more found
      context than before (question X.2 (a)).
  - **Not done:** the critique's and the chapter planner's searches
    still name a kind nothing carries ("chapter", "theme", "tension").
    Mending the critique's would hand each report its own chapter back,
    so it waits for X.4.
- **Round 178, X.3** (12 December): **X.3 built: one budget for every
  request, the reply first**, by Opus 5.5. No model was run; every text
  measured is invented.
  - **The reply is decided first.** A new part of the app works out the
    reply a task needs from what it asks for ("under 700 words" is about
    1,720 tokens by the app's careful count), holds it to the model's
    longest reply and half its window, and gives the request what is
    left. The other tasks move onto it in X.9 to X.11.
  - **Three tasks moved:**
    - The critique reports (Pacing, Voice, Tension, Plot, Dialogue,
      Style, Canon, Grammar) ask for the reply their words need; it was
      900 tokens, so their last section, the revision pass, was the part
      cut. On a model whose longest reply is shorter, the report is
      carried on, and says so if it is still unfinished.
    - Drafting: "How the chapter before ends" now keeps the end of the
      chapter before when it is cut, not its beginning; the facts keep
      the ones about the people and places in the chapter.
    - World check: an answer that cannot be read is said ("not taken as
      agreeing"), where before it counted as no conflict.
  - **Settings ▸ Task Routing:** a line under a task's row when the model
    chosen there is too small for it (question X (a), built as
    recommended). Nothing shows otherwise.
  - **Figures:** the sweep's failing cases 624 to 582 of 2,124 ("reply
    below need" 270 to 150; nothing added to the baseline). The search's
    score is unchanged (0.539).
  - **Changed for every model whose context is not known:** the readings
    that shrink to fit now size it by the careful figure, as the brief
    asked (question X.3 (b)).
- **Round 179, X.4** (12 December): **X.4 built: one way in to the
  search**, by Opus 5.5. No model was run; every text measured is
  invented.
  - **One index per project.** The chat and every screen now share the
    project's one search index. Before, World word, Strengthen, Analyze
    and enrich, passage critique, Rephrase and the editor's two search
    windows each built their own every time they were used. An edit
    marks it changed, and the next search brings it up to date without
    starting again: 0.004 s when nothing changed, against 0.22 to 0.28
    s for a full rebuild on the invented project.
  - **A search made for the task:**
    - "Iso" also searches for Isolde Annear.
    - A long passage is searched by its names and its twelve most
      distinctive words.
    - A selected word is searched with the rest of its own sentence.
    - "Yes." or "proceed" takes its subject from the turn before.
  - **Never found:**
    - what the prompt already holds (the open chapter, the passage's
      own chapter);
    - the element being strengthened, as evidence for itself;
    - for a passage, a beat or a critique report, anything later in
      the story;
    - private details, taken out before anything leaves.
  - **Labels:** every item found says what it is ("FROM YOUR WORLD",
    "REFERENCE, not your story").
  - **Fifteen searches moved.** The Plot chat's four searches are now
    one, and so are the chapter planner's. Each keeps its old way behind
    one switch, for comparison in X.14.
  - **Figures:** the search's score rose from 0.539 to 0.635. World
    word went from 0 to 0.534, Rephrase from 0 to 0.311, a beat from
    0.611 to 0.698 and the chat from 0.590 to 0.618. The share of items
    a task must never be given fell from 0.762 to 0. The sweep is
    unchanged.
  - **Changed:** the critique reports now read passages from earlier
    chapters (question X.4 (b)). Found context stays today's size on a
    large model (question X.4 (a)).
- **Round 180, X.5** (12 December): **X.5 built: your word on what was
  found**, by Opus 5.5. No model was run; every test uses invented text.
  - **The tick.** Settings ▸ Data Collection (the CreativeOS settings)
    has **Tune what the app finds from my use**, unticked, with **Delete
    what was learned…** under it (it asks first, and deletes the app's
    note only, never a project's marks). Unticked, nothing is different
    anywhere and nothing is written.
  - **The note.** Ticked, each chat reply that searched adds one line to
    `~/.creativeos/found_log.jsonl`: which kinds of item it was given, in
    what order, the numbers behind each score, and how long each was. No
    words of your project, no names, nothing that says which item it
    was. Never for a project that keeps its ratings to itself or is kept
    on your own machines.
  - **The Preview.** Ticked, after a reply, the chat's Preview ▸ 🔍 tab
    lists "What the last reply was given": each item with **Useful ·
    Not for this** (click again to take it back), and **Something
    missing? Find it…** under them, which searches your project; click
    what should have been found. What the message you are typing would be
    given is still shown, below.
  - **Your marks.** *Not for this* and *Something missing* are kept in
    `<project>.found.json` beside the project, made only when you mark
    something (your answer X (e)). A project never marked is unchanged,
    byte for byte. Nothing the search finds changes yet: X.8 does that.
  - **Quiet signals,** noted at a fifth of a mark's weight and never
    shown: the reply names an item; the model searched the project
    itself; you searched the project within two minutes; the chat's
    rating. The rating now also records the model that answered (before,
    the default's name) and which reply's record it was.
  - **Figures:** the search's score is unchanged (0.635); the sweep is
    unchanged; Settings' counts are unchanged (15 buttons).
- **Round 181, X.6** (12 December): **X.6 built: better finding with
  no model**, by Opus 5.5. No model was run; everything measured is
  invented.
  - **The gate passed, so the new scoring is on.** It finds
    what was asked about better on every task: the test set's score
    (nDCG at 10) rose from 0.635 to 0.802. By task: the chat 0.618 to
    0.799, its search tool 0.827 to 0.947, Rephrase 0.311 to 0.642,
    World word 0.534 to 0.706, a beat 0.698 to 0.852, Strengthen 0.044
    to 0.398; the reference library stays 1.000. Nothing it must never
    be given was given.
  - **What changed in how it scores:**
    - another form of a word counts ("ruling" finds "rules");
    - a character's other names count;
    - a match in an item's name counts three times one in its text, and
      the item a name names comes first;
    - short items no longer head every list;
    - each task prefers its own kinds of item (World word prefers the
      world's entries over chapter plans);
    - for a task in one chapter, text near that chapter counts a little
      more;
    - five pieces of one chapter no longer fill the list.
  - **Speed:** a search takes 2.5 ms, against 2.4 ms before. Building
    the index takes 0.19 s, plus about 0.04 s the first time it is
    searched. Both are within the brief's fifth.
  - **One thing you may notice:** a critique report for a chapter that
    names many characters is now given those characters' cards rather
    than chapter plans.
  - Nothing is stored and no screen changed. The sweep is unchanged.
    One older test changed, explained in the Outcome.
- **12 December fix: tests and scripts kept out of your preferences.**
  Your `~/Library/Preferences/com.writingaid.WritingAid.plist` was
  rewritten on every full test run and every harness run. Its only key,
  `project_title.last` (which screen the title card opens first), was set
  to `characters`.
  - **Why:** tests that build windows in a child process
    (`test_story_look` and others) never loaded the redirect in
    `tests/conftest.py`, and the harness redirected only the window
    sizes.
  - **The fix:** new `src/utils/scratch_settings.py`. It is applied in
    `conftest.py`, in any process that imports `src` while
    `WRITINGAID_SCRATCH_SETTINGS` is set (the app never sets it), and in
    `screen_harness.py`, `measure_retrieval.py`, `fits_baseline.py` and
    `task_table.py`.
  - **Checked:** five new tests in `tests/test_scratch_settings.py`; the
    plist was unchanged after the child-process tests and a harness run.
  - **Left alone:** the key itself, since it is in your file. If the
    title card opens Characters when you expected another screen, click
    the one you want once and it is remembered.
- **Round 182, X.7** (12 December): **X.7 part-built: finding by
  meaning, the writer's choice**, by Opus 5.5. Nothing changes for you
  yet.
  - **Why only part:** there is no embedding model to measure it with.
    Your box's proxy lists only `critic`, `coder` and `fast`, and asked
    for embeddings each says "Not Found". This computer has no
    embedding model in its model folder. Nothing was downloaded.
  - **What is built:** the whole path, Off. With a model chosen, what
    the app finds is also compared by meaning and joined with the word
    order. The vectors are kept in the app's own folder, never in a
    project; private details are taken out first; the index is embedded
    in the background, and the search stays on words until it is done
    or when the model does not answer (said once).
  - **What you do not see:** the **Search by meaning** row in Settings ▸
    Task Routing is hidden until the test set says meaning helps, so
    Settings is exactly as before.
  - **To finish it:** add an embedding model to the box (one LiteLLM
    entry with `mode: embedding`), or download a small one to this
    computer (for example `BAAI/bge-small-en-v1.5`, about 130 MB). A
    session then runs `scripts/measure_retrieval.py --meaning …` alone
    and switches it on only if the score rises (question X.7 (a)).
  - **Figures:** the search's score with meaning Off is 0.802, the
    baseline, unchanged. Nothing was measured on a model. The sweep is
    unchanged.
- **Round 183, X.8** (12 December): **X.8 built: the search tuned
  from your word**, by Opus 5.5. Nothing changes for you until you mark
  something.
  - **At once, in the project you mark:** an item you mark **Not for
    this** is left out of that kind of question there from the next
    search on; one you pick under **Something missing? Find it…** comes
    first whenever the names you asked about come up again. The
    Preview's 🔍 tab ends with a line listing both, each with **Put
    back**.
  - **Learned, in shadow:** with the tick on, the app works out from
    your marks small corrections to the order and to how much each kind
    of question is given, and only notes what it would have done. The
    CreativeOS settings ▸ Data Collection now has **What the app finds:
    As built · Tuned from my use**, with a line counting your marks.
    Tuned can be chosen once there are 100 marks, the check on the marks
    held back shows it doing surely better, and the app's own test set
    does not fall; it goes back to As built by itself if Not for this
    becomes more frequent, and says so once.
  - **Figures:** the search's score is unchanged (0.802). On a made-up
    writer whose marks agree with the test set (380 marks), the test set
    rose to 0.840 tuned and the held-out check passed just (+0.017,
    interval +0.002 to +0.040). The sweep is unchanged.
  - **Also built:** phase T's model (`posterior.py`, T.2b's step 2),
    since this piece needed it first.
- **Round 184, X.9** (12 December): **X.9 built: drafting and revising
  fitted to the model you pick**, by Opus 5.5. With a model that has room,
  nothing changes: each request is the same text as before (two on
  purpose, below).
  - **On a small model,** each drafting and revising task now decides the
    reply first and fits what it sends around it, the least needed part
    shortened first; what was left out is said. A beat keeps its beat
    line, its format and the end of the text so far (a long outline falls
    to the beats around it). An outline too long for one reply is asked in
    rounds and joined; a cut one is asked again, then said. A long
    report's notes, a long chapter's passage pick, a long scene's
    adaptation and read aloud's preparation go in pieces.
  - **The Rephrase window** asks a reply as long as the passage times the
    options (800 before, for any passage); when one reply cannot hold
    them, it asks one option at a time. On this computer's model it now
    passes the same length check as everything else, and its 2,048-token
    cut is the model's own room. The Rephrase chat keeps the newest
    versions when room is short.
  - **Changed on purpose on any model:** ideas for the chapter send the
    plan's parts, not its first 9,000 characters; read aloud prepares a
    long chapter in pieces, since its reply is longer than the model's
    longest reply (before, the rest was cut).
  - **Figures:** the sweep's list of known failures went from 808 entries
    to 686 (122 removed, none added). Of drafting and revising only
    *passage: suggest* is left, for X.10 (question X.9 (a)). The search's
    score is unchanged (0.802). Nothing was run on a model.
- **Round 185, X.10** (12 December): **X.10 built: critique and checks
  fitted to the model you pick**, by Opus 5.5. Every report and check now
  decides its reply first, fits what it sends around it, and **says what
  the model read** when it was not all ("To fit the model, it read the
  first 4,817 and last 1,605 of 12,048 words … A model with more room, in
  Settings ▸ Task Routing, reads it whole.").
  - **The Critique tab's reports** read the whole chapter when the model
    has room (before: its first 1,200 or 2,500 words, silently), else its
    opening and close; the prompt's label says which. The overall summary
    reads every chapter's report (before: the first eight).
  - **Analyze** reads the whole chapter (before: a sample); *Claims* asks
    about every sentence, 40 at a time (before: the first 40).
  - **Critique this passage** asks a reply sized to the passage and the
    rewrites; when one reply cannot hold them, the rewrites come one at a
    time, and it says so under the discussion.
  - **Loose threads** follows every setup (before: the first 40) and
    keeps every setup and payoff line and the book's end (before: on a
    long book the outline lost its setups, payoffs and end). On a small
    model it reads the book in parts.
  - **Open promises** reads each earlier part whole, or its opening and
    close (before: its first 5,000 characters, so a "next time…" at a
    part's end was never seen).
  - **Also fitted:** the promise check, overly descriptive (the whole
    chapter, was 12,000 characters), the readiness judge, the editorial
    letter, the submission drafts, the recap (the oldest books shortened
    first, not the latest), continuity across manuscripts (uses the
    chapters' outlines), story so far, voice reading, scene tension, the
    chapter digest, reader's eye, relationships and the emotional arc.
  - **Changed on purpose on any model:** the 21 tasks above that read
    more than before (each listed in the Outcome). Everything else sends
    the same text as before on a roomy model.
  - **Figures:** the sweep's known failures went from 686 entries to 191
    (495 removed, none added). Of critique and checks only the
    companion's reader pass is left, for X.11. The search's score is
    unchanged (0.802); the scored checks are unchanged. Nothing was run
    on a model.
- **Round 186, X.11** (12 December): **X.11 built: the chat, the Plot
  assistant, the world and the characters fitted to the model you
  pick**, by Opus 5.5. Every block the chat sends is now a ranked part:
  the reply is decided first, and what is cut to make room is cut in
  order (earlier messages, then the wider story, then the characters and
  the world, the chapter last), and the chat says what was shortened.
  - **Write mode** asks for the reply the words you ask for need (1,000
    words when you name none), not a fixed 6,000 tokens; your own setting
    still raises it. When the model cannot write that much at once it
    says "This model can write about N words at a time here … it carries
    on from where it stopped when you ask."
  - **A small window**: a model set to Large on a small window is given
    the shorter instructions, and the chat says so once. A small model is
    given the project actions (edit the outline, the world, …) only when
    your message asks to add or change something, as it already was for
    the create tags.
  - **The project summary** no longer hides a character or place your
    message names: their cards go beside it.
  - **The Plot assistant** is fitted too, the open chapter included (it
    was refused on models up to 16,384 tokens). The chapter planner fits
    itself to the model it sends to and reads the chapter's prose whole
    when it fits.
  - **Also fitted:** the research brief (its reply is what 600 words
    need; it was cut at 700 tokens), Compact (in rounds on a long chat),
    the personality snapshot (the chapter whole, and it says what it read
    when it could not), the character profile, Strengthen, the companion's
    reader and judge, World word and the arc.
  - **Changed on purpose on any model:** six tasks (the planner, General
    chat's named cards, Write mode's reply, the reader pass, the
    personality snapshot, the research brief's reply). Everything else
    sends the same text as before on a roomy model. No copies were stored
    before the piece, so the old way (each new file's `OLD_WAY` switch)
    stood for them.
  - **Figures:** the sweep's known failures went from 191 entries to none:
    every task now fits every size of model. The search's score is
    unchanged (0.802). Nothing was run on a model.
- **Round 187, X.12** (12 December): **X.12 built: the drafting and
  revising prompts mended, each change measured on the box**, by Opus
  5.5. Every measure was run three times on today's prompts first, then
  on the new ones (about 1,000 requests, one at a time, invented text);
  a change was kept only where nothing fell beyond the gap between the
  three first runs.
  - **The kind of writing:** in a podcast or a video series a beat is
    asked for as a script (speakers' labels; cues for video), in an
    article or editorial as an article, and every instruction in this
    area uses the kind's words. A podcast's beats came back as a script
    2 of 2 (0 before). A Novel's prompts read as before.
  - **Rules that fought the task:** a beat, a revision or a rephrasing
    is told "Do not invent story facts" alone, not "if the project does
    not say, say so"; where a WHY line is asked for, it is no longer
    also told "no commentary"; Sharpen asks for one sentence and the
    ending's mend for one paragraph, not "the whole passage".
  - **Said once:** the do-not-write list, "invent nothing" and the
    beat's description; the reply's format is said last, once, with
    the shape of the answer.
  - **Into the bank:** beat talk, beat questions, reshape and seams;
    the older long-form writer in the chat gets the house rules and,
    for a small or mid model, the short lookup instructions. A small
    model's first beat-talk turn asks for less.
  - **Rephrase window:** what was found and the thesaurus entry now
    come under their own headings, not under "Scene:".
  - **Figures:** revise left more of the passage untouched (0.43–0.47 →
    0.65) with every note still met; the beat talk, questions, seams and
    a passage's rephrase held. **Put back:** reshape with the house
    rules (11 of 12 replies right in two runs of three, 12 before). Two
    lower readings were kept as noise and the Outcome says why (one
    beat cut at its reply's end; ideas kept 3 of 4 on requests that are
    the same as before). The sweep still passes everywhere; the search's
    score is unchanged (0.802).
- **Round 188, X.13** (12 December): **X.13 built: the critique, check
  and chat prompts mended, each change measured on the box**, by Opus
  5.5. About 700 requests, one at a time, on invented text; each change
  was run with its switch off and on, three rounds each, and kept only
  where nothing fell beyond the gap between the three first runs.
  - **A small model's chat:** Write, Outline, Chapter focus, Plot and
    Worldbuilding mode, the actions and insertion blocks and the Plot
    tab's assistant each have a short version, a fifth to a seventh of
    the words, every rule taken from the full one. Mid and larger models
    get today's text. Chat 74 → 75 of 78; the Plot assistant 45 → 51 of
    60 (it no longer invents themes when there are none).
  - **The kind of writing:** in a podcast, an article or a video series,
    the chat, the critique reports, story check, proofreading, the
    digest, the editorial letter and the other checks say the kind's
    word ("episode", "season"). A Novel's prompts read as before.
  - **Small faults:** no code comment or emoji in the promise check; a
    report's label says "all 812 words" when it was given all of them;
    the "quote the passage" rule said once in a report; the passage
    critique no longer asks for "one option" beside its three rewrites;
    the overly descriptive verdict on a passage is asked as steadily as
    the chapter's.
  - **The Worldbuilding chat** uses the model set for Worldbuilding in
    Settings, when there is one.
  - **Put back:** story check asking a small model for its findings and
    its facts apart (1 and 2 false findings in three runs, none before),
    and the judges' new answer line (49 of 71 verdicts right on average
    against 53). Both send what they sent before.
  - **Figures:** the sweep still passes everywhere; the search's score
    is unchanged (0.802).
- **Round 189, X.13b** (12 December): **X.13b built: the prompts that
  carry a character's voice, measured on the box**, by Opus 5.5. About
  2,000 requests, one at a time, on six invented characters and three
  invented writers; each change was run with its switch off and on,
  three rounds each.
  - **A measure of "does this sound like them"**, with no model: eight
    measures of how a character speaks (sentence length and its spread,
    contractions, questions, exclamations, formal words, swearing, rare
    words). On the invented cast it puts held-out lines nearest their own
    character 36 times in 36 ([voice_fit_scores.md](voice_fit_scores.md)).
  - **The interview** now shows a character only their lines from up to
    the point you chose (before, at the end of chapter 3 they were shown
    lines from chapters 4 to 6, and 45 of 180 answers named a later
    event; now 1). Their lines are chosen for your question (at most two
    on its subject, the rest their most typical), each trait on their
    page comes with a line on how it shows in speech, your own words on
    how they speak come first and unchanged, and a character with no
    lines or no reading is told so plainly. Answers nearest their own
    character rose from 72–75% to 77–80%, with less copied.
  - **Drafting** now gives each speaker their own lines: before, a scene
    of two people could show one of them another character's line.
  - **Put back** (each sends what it sent before): the Tests tab's three
    lines (no nearer, though copying fell to a third: section 3 asks),
    drafting's most typical lines per speaker, the passage critique's
    speech part, and your voice brief reordered.
  - **Figures:** the sweep still passes everywhere; the search's score
    is unchanged (0.802).
- **Round 199, X.14** (14 December): **X.14 built: the phase's sweep**,
  by Opus 5.5. Phase X is finished. No model was run. Your four
  questions, answered:
  - **Room:** every one of the 118 tasks fits at all 24 sizes, and
    also at a model no piece saw (6,000 tokens, Frontier): 0 fail.
    The list of allowed failures is still empty.
  - **The search:** a score of 0.802, against 0.306 before phase X.
    Every task scores higher than it did. Nothing a task must never be
    given is given (0, from 0.762). Every search goes one way in,
    which a test now checks.
  - **The prompts:** 11 of 118 tasks meet the whole standard. The
    rest, mostly the Critique, Analyze and Tests tabs' own prompts, are
    listed with why in [task_table.md](task_table.md). Moving them
    means measuring on a model, so it is proposed (section 3, X.14
    (b), (c)). A test stops any task getting worse.
  - **Tuning from feedback:** a fresh project sends exactly what it
    sent before. The search waits for 100 or more of your marks before
    it is tuned.
  - **Two privacy leaks found and mended.** In a true story, a
    person's notes written over two lines reached the search's index,
    and the Analyze tab's character check sent a person's notes. Four
    invented private details now reach no request, log or embedding
    call. A Novel sends what it sent.
  - **For you:** the closing table at the end of
    [right_context.md](right_context.md); the phase's three gates in
    section 2; seven questions in section 3 (X.14 (a) to (g)).
- **Round 226** (18 December): **speed measured, and its improvement
  planned (phase SP).** You said: "can we look for and plan out some
  speed improvements as well?" No code in the app changed and no test
  was run. The design, with every figure, is in [speed.md](speed.md);
  README decision 43.
  - **How it was measured.** A script kept outside the project built
    the app's window with no screen, no model and LanguageTool off,
    in a scratch home folder, on two invented projects: 3 chapters of
    600 words, and 40 chapters of 5,000 words with 60 people and 80
    plot events. Nothing of yours was read or written. The large run
    was made four times and the runs agree within a few per cent.
    Drawing costs less with no screen, so anything that draws will be
    somewhat slower in the app than these figures.
  - **Starting.** The window takes **1.93 to 1.95 seconds** and 477 MB
    to build. About one second and 248 MB of that is the Studio
    screen loading the video libraries (`torch`, `diffusers`) to find
    out which video backend is installed, and then using the built-in
    one whatever the answer. With that one question not asked: 0.97
    seconds and 229 MB.
  - **Opening a chapter.** 317 to 343 ms at 5,000 words, 177 ms at
    600, the same when going back to one. Every paragraph is checked
    before the page is shown, and the file that holds the checks'
    results is read from disk 6 times.
  - **That file.** It is read and taken apart 154 times (1.2 seconds
    of work) in the seconds after a large project's first chapter
    opens, and again each time Revise (100 to 123 ms) and Publish
    (75 to 77 ms) are shown. In the invented project it is 3.5 MB,
    because nonsense text raises many flags; yours will be smaller
    and the waits shorter, but it is read as often.
  - **After typing stops.** Pauses of 210, 229 and 255 ms in the
    first second, in a 5,000-word chapter: the editor looks for
    repeated words across the whole chapter, and works out
    readability, more than once for the same text.
  - **Opening a project.** The large one holds the window for 346 to
    365 ms, about 250 of it building the search's index, which
    nothing on screen needs yet.
  - **Plot.** All its cards are built again every time it is shown:
    169 to 174 ms with 80 events.
  - **Fast enough, and left alone.** A key typed (7 to 10 ms), saving
    (12 to 18 ms), reading a project from disk (7 ms), and Studio,
    Characters, World, Prose Profile and Visuals (under 16 ms each).
  - **What is planned:** eight pieces, a brief each (318 to 325). A
    kept measuring script and baseline (SP.1); then one cause a
    piece (SP.2 to SP.7), each with the figure it has to reach; then
    a sweep (SP.8) that can be run again after phases E and Z. The
    targets: the window in 1.1 seconds or less; a chapter open in
    150 ms or less; no pause over 50 ms after typing; a project into
    the window in 120 ms or less; Plot, Revise and Publish shown
    again in 30 ms or less.
  - **What does not change:** nothing looks, reads or is stored
    differently; no check is dropped; no piece runs a model. A piece
    that misses its figure says so and is not ticked.
  - **Not planned, and why:** building each screen only when it is
    first shown (about 0.9 seconds more off the start), and keeping
    one chapter editor instead of making a new one for each chapter.
    Both cross what phase E is about to redraw. SP (c) in section 3.
  - **Not measured yet (SP.1 does):** a switch between subprojects, a
    hybrid project, a 20,000-word chapter, the panel's tabs, Find, an
    export, and text of ordinary sentences.
  - **For you:** things to try are in section 1 under "Speed"; one
    gate in section 2; six questions in section 3 (SP (a) to SP (f)).
    None blocks the start. The two I would most like your word on:
    SP (b), whether to build it on the main line before phase E's
    branch (recommended), and SP (f), whether anything else feels
    slow to you that these measurements did not look at.
- **Round 225** (17 December): **articles, op-eds and papers planned
  (phase Z).** You said: "we need to work in is academic writing and
  journalism as well. journalism is fairly ripe for AI as it is
  formulaic but could also include op-eds. These should be worked into
  the tool with the new look and feel phases". No code changed and no
  test was run. The design is in
  [articles_and_papers.md](articles_and_papers.md); README decision 42.
  - **What I found first,** reading the code (nothing was run).
    Journalism is a kind already, with sources, links, the claims
    check, the quote ledger, the Article package and Export Article.
    It has no shape for a piece (a news story and an op-ed are the
    same "article"), no length for one piece, no suggested headlines,
    no pitch, no house style, and an interview's transcript can be
    brought in only for a podcast or a video. ✍ Write a draft works on
    an article, and nothing checks what it wrote against what you
    gave it. For academic writing there is nothing: no references, no
    citations, no reference list.
  - **The idea that carries both:** a part gets a **form** under its
    kind. Journalism: News story, Feature, Explainer, Op-ed. Editorial
    series: Column, Essay, Op-ed. A form gives the part's outline (as
    cards in the Planner), its usual length, a line telling a model
    how that form is written, and what can be counted about it with
    no model.
  - **The rule the phase is built round: never made up.** A model
    drafts an article or a section only from what you put in the
    part's outline cards, and writes TK where a fact is missing. The
    app then lists, with no model and with no setting to turn it off,
    every figure, name, date and quotation in the draft that is not
    in your cards (a quotation word for word), and every citation
    that matches no reference. A draft can never add a source. Both
    are measured on invented text before the new wording is on
    (Z.5, Z.15), and you get the figures.
  - **Journalism gains:** the forms; the check above; each form's
    measures in Lede & Kicker; for an op-ed, "A reader who disagrees"
    (a model's three strongest objections, as its notes); headlines
    suggested; a Pitch in the Article package; an interview brought
    in to a source, to read and pick quotes from; House style (AP or
    Chicago, the everyday rules only).
  - **Academic writing,** a sixth kind: a part is a Section, a
    subproject is a Paper, a source is a Reference. References with
    their details, from a `.bib` or `.ris` file if you have one;
    Insert ▾ ▸ Citation…; APA 7, MLA 9, Chicago author-date or IEEE;
    a reference list; a Paper package (title, authors, abstract,
    keywords); Export Paper; a Paper look in the Preview.
  - **In the new frame:** no new tab, screen or row of the list. Each
    thing goes where phase E's frame already has a place (the table
    is in the design file). So the phase is built after E.8, on the
    branch that holds phase E.
  - **Private stays private.** The sources file is still never put in
    a prompt. A name or a quote reaches a model only when you put it
    in a card, where you can see it. An interview is kept in a file
    of its own beside the project and is never sent or exported.
  - **Stored:** nothing until you use the thing, and nothing ever for
    a Novel. One new file beside a project, for interviews (Z.9).
    Four pieces touch stored data: Z.1, Z.9, Z.11, Z.12.
  - **Not in the phase, said plainly:** footnotes, figures, tables,
    equations, LaTeX and PDF, reading PDFs, looking a DOI up on the
    network, a plagiarism check, a record of what the models wrote.
    Each is a question in section 3.
  - **What is planned:** nineteen pieces in four parts, a brief each
    (299 to 317): the form of a piece (Z.1 to Z.3); Journalism (Z.4
    to Z.10); Academic writing (Z.11 to Z.16, with Z.11b); in the
    frame, and the sweep (Z.17, Z.18).
  - **For you:** things to try are in section 1 under "Articles,
    op-eds and papers"; four gates in section 2; sixteen questions in
    section 3 (Z (a) to Z (p)). None blocks the start. The ones I
    would most like your word on before their pieces: Z (c) the list
    of forms, Z (j) a record of what the models wrote (it can only
    report on drafts made after it starts recording), Z (o) the new
    file for interviews, and Z (p) a model drafting academic text at
    all.
- **Round 225, your recommendations taken** (17–18 December), by Opus 5.5, for review. You took every recommendation in section 3 (each now has your answer under it). **Built:** a checkpoint restore reloads every screen (B.2 (a)); an unreadable `studios.json` is told in one box and a missing one once (B.11 (a)); AI fill's reader reads Gemma 4's broken JSON (B.10 (b): its 12 stored replies all read, where 6 failed). **Measured, one at a time, no tests running:** AI fill on the server's critic asked as the app asks it (with the thinking room the app adds, which B.10's run left out): none cut off, 5 facts kept against 2, so **AI fill is now on for a server** (B.10 (a)); Gemma 4 again with the mended reader: 0 kept against 1, so by the rule **AI fill is now off on this computer** (new question B.10 (e)); drafting on the server's fast role once more: further from your voice (2.02 against 1.91), so **drafting stays off** (J.11 (a)). B.1 (h) was already built in B.2; J.14 (b): this round's and the last round's full runs had no worker crash, two of three.
- **Round 224, B.11 (b) fixed** (17 December), by Opus 5.5, for review, at your word ("please implement the copy"). **Load storyboard** into a Studio, of a board saved from another: each card another Studio still holds comes in as a copy with new ids (B.7's way), noted as copied from its original, tied to no part when its part is another Studio's, and kept in the Studio it was loaded into at the next open; the board's lines and decks follow the new ids; a deck the other Studio already has is left out (the file still has it). The status line says how many came in as copies. A board loaded back into its own Studio, and every project with one Studio, load exactly as before. New `src/data/studio_load.py`; three call lines in `studio_widget.py`. No stored format changes (the copies' notes use B.7's `"copied"`); no Studio folder file is touched.
- **Round 223, B.11** (16 December): **B.11: the sweep of phase B**, by Opus 5.5, for review. No model; every write on scratch copies of the three projects saved before phase B. **Checked:** each opens, is looked at (the Studio in both views, in every subproject and back), saves and reopens byte for byte, with no `studios.json`; the two Novels saved by the code from before phase B and by this code are the same file for file. Twenty phase B actions, one after another on one copy, each against a comparison of the whole folder: each wrote only what it says, the Studio's folder changed only where a changed copy got its own clip or a last card's clip was deleted, nothing was lost after any step and the safety check passed after each. A project using all of phase B opens in the code from before with every card on its board, and comes back with every card in its Studio. `studios.json` deleted or unreadable loses no card. **Fixed:** B.10's two flaky tests (test-only); the safety check now counts card links, copies, sources and a hidden offer. **Found, not fixed:** Load a storyboard saved from one Studio into another subproject's own Studio and the same cards are in two Studios (question B.11 (b); load a board only where it was saved from until then); two notices for an unreadable `studios.json` (a); an empty `"cards"` after the series' Undo (c). On your two projects the read-only safety check says safe, one Studio each. Documents brought up to date (subproject_studios.md's *As built*, subprojects.md, inventory.md, screens.md, DESIGN.md, multi_window_architecture.md, the app's README). **Gate: part 4** is yours (section 2).
- **Round 222, B.10** (16 December): **B.10 built: the Studio's background measured, then on**, by Opus 5.5, for review. The box (critic and fast) and Gemma 4, one request at a time, on an invented project (J.11's, with a Video series of six videos adapted from the novel), each request with B.9's block and without. *With / without*, critic, fast, Gemma 4: a card's rewrite kept 5/0, 6/1 and 3/0 planted facts and followed 12/10, 11/9 and 11/10 instructions; the slide agent kept 3/0, 3/0 and 1/0; AI fill kept 4/2, 7/1 and 0/0, but the critic's AI fill replies were cut short twice with the block and once without; actions were a tie on the box (they keep to the card's prose). Nothing held back was shown and nothing from another time crept in. **Now on:** the rewrite, actions and the slide agent for every model; AI fill only for a model on this computer (off on a server by that one cut-off reply). So "From other subprojects: …" now shows on Ask AI to improve, AI: extract from prose and the slide assistant in a project with more than one subproject. A Novel sends what it sent. Stores nothing. **Gate: part 3** is yours (section 2). Questions B.10 (a) to (d).
- **Round 221, B.9** (16 December): **B.9 built: what the Studio's
  models read from the plot and the other subprojects**, by Opus 5.5,
  for review. Fake models only. One block of background for AI fill, a
  card's rewrite, a card broken into actions and the slide assistant:
  what the video is Adapted from (in outline), the whole plot with its
  linked events, and what Reads from ▸ has ticked (J.10's block), fitted
  after the reply, with no private detail and nothing the spoiler guard
  holds back. **Every use is off** until B.10 measures it, so every
  request the Studio sends is byte for byte as before and no screen
  changed. One thing is live already: Reads from ▸ now also ticks, by
  default, a subproject whose Studio cards this Studio links, copied, or
  takes a card's text from ("(cards linked)", "(cards copied)", "(cards'
  text)"), and the chat, the Critique and the Plot AI read those too
  (question B.9 (b)). Stores nothing. Nothing blocks B.10.
- **Round 220, B.8** (16 December): **B.8 built: cards linked**, by
  Opus 5.5, for review. No model. Bring in…'s box now offers **Link** or
  Copy (Copy still chosen to start), and with Link a tick "All of its
  cards, and new ones as they are made". Linked cards are another
  subproject's, shown read-only at the end of the Studio view's strip
  under "From …" (dashed, with a chip naming their subproject); they
  follow their owner (a rename, a new card, a deletion), are never
  dragged into this Studio's order and are not in its running time.
  Right-click: Open in …, Copy it here, Remove the link (asked first;
  deletes nothing). The Board keeps them off its grid; its side panel
  lists "From … · N cards". A card its owner deleted gives one quiet line,
  "1 linked card is no longer in … · Remove the link". A deck can use a
  linked card (▶ Video ▸ Arrange…: ＋ Card…, shown only where a link
  exists) and renders its owner's clip. Stored: `"card_links"` in
  `studios.json`. No count rose. Five questions, B.8 (d) to (h). Nothing
  blocks B.9.
- **Round 219, B.7** (16 December): **B.7 built: cards brought in as
  a copy**, by Opus 5.5, for review. No model. In a project with more than
  one subproject the Studio has one new button, **Bring in…**, after
  More ▾ (in a narrow Studio view it is under More ▾ instead). Its box:
  From (the other Studios with cards), the cards under their chapters with
  picture, name and length, All, Put them under, and Copy. The copies are
  new cards with new ids that share their original's files; the original
  is not changed. The status bar says "Copied N cards from …" with Undo
  until your save; a copy's tooltip ends "Copied from …". A file another
  card names is never written over: six places that make a card's file
  at a worked-out name now put the new file beside it. Stored: `"copied"`
  (and the copies' `"sources"`) in `studios.json`. The hybrid Studios
  count one more button (13 → 14, recorded). Four questions, B.7 (c) to
  (f). Nothing blocks B.8.
- **Round 218, B.6** (16 December): **B.6 built: the offer and its
  preview**, by Opus 5.5, for review. No model. Where the Studio showing
  is the shared one and has cards that could move, one quiet line at the
  top, over both views: "These cards can become a video series of their
  own. Make a video series… · Not now" (narrow, the sentence goes first).
  Not now hides it for the project (`"offer": {"hidden": true}` in
  `studios.json`, the only new thing stored); "Make a video series from
  these cards…" stays at the end of More ▾ and of the Board's +. The box:
  the name (offered and checked as ＋ New subproject… does), each
  subproject with its chapters ticked ("1. Cold Case · 2 cards, 1 deck"),
  the cards tied to no chapter, what stays where it is, and what will
  happen, redrawn as you untick; one coloured button, Make the video
  series. Yes saves the Studio's waiting change, makes the series (B.5),
  shows it in the list, saves, and says "Made “…”: 3 videos, 5 cards" with
  Undo and Open it; the subproject you are in stays open. Undo lasts
  until your next save; refused, it says why in a box. No count rose.
  Five questions, B.6 (c) to (g). **Part 2 of phase B is ready for its
  gate** (section 2): on a copy first. Nothing blocks B.7.
- **Round 217, B.5** (16 December): **B.5 built: a video series from the
  cards, how it is made**, by Opus 5.5, for review. No screen (the offer
  and its box are B.6); no model. New `src/data/studio_series.py`: what
  the shared Studio could give a new video series (each chapter with
  cards, by subproject in the sidebar's order, and the cards tied to no
  chapter; a chapter's, a subproject's or the project's own video, and
  the cards of a subproject already a Video series, listed apart as
  staying); a plan that changes nothing; the making (a new Video series
  subproject with its own Studio, an empty video for each ticked
  chapter, named after it and marked Adapted from it, its cards and
  decks tied to the video, a note of where each card's text is, the
  Studio's look), rolled back whole if a step fails; and Undo, refused
  once a video has a script. No file in `<project>_video_studio` is
  touched; your chapters are not changed. Three questions, B.5 (d) to
  (f). Nothing blocks B.6.
- **Round 216, B.4** (16 December): **B.4 built: a card's text from any
  subproject**, by Opus 5.5, for review. No model; fake models in the
  tests. Pull from chapter and AI fill from chapter now list this
  subproject's parts (as before), then **Adapted from**, then each other
  subproject under its name, each part in its own words; a project with
  one subproject sees exactly today's list. Pulling from another
  subproject's chapter notes it as the card's source (`"sources"` in
  `studios.json`, the file made only then) and leaves the card where it
  is; one function, `studio_sources.text_for`, says what a card's text is
  (its own part's, else the noted one, else its Adapted from source), and
  the AI director reads through it, so a card under an empty Video still
  reads its chapter. In the slide and video editors' chapter window
  another subproject's text is read-only, with "This text is The Storm's."
  and **Open in The Storm**. A moved part's notes follow it. Two
  questions, B.4 (b) and (c). Nothing blocks B.5.
- **Round 215, B.3** (16 December): **B.3 built: Studio second in a
  series, and a Studio of its own**, by Opus 5.5, for review. No model;
  nothing new is stored. With a Video series subproject open, the
  subproject's line reads Write · Studio · Plot · Revise · Publish; with
  any other kind Studio is last, as before. The tab is moved, not built
  again, and the screen in front stays in front. A tab order you dragged
  is left alone, and nothing moves while the Studio is in its own
  window (it takes its place when it comes back). In an older
  subproject that shares the first one's Studio, one quiet line at the
  top of the Studio says so, with **Give it a Studio of its own…**; the
  box says how many scene cards and decks go with it, how many stay, that
  no file moves, and how many lines between cards will no longer be
  drawn. Undo on the status bar puts everything back, and the project
  file is then byte for byte what it was. An empty Studio of its own
  says whose it is. The Studio's status line names whose Studio it is
  ("The Fall's Studio: …", "Shared with …: …"). A project with one
  subproject shows nothing new. **Gate: part 1** (section 2) can be
  tried now. Two questions, B.3 (d) and (e).
- **Round 214, B.2** (16 December): **B.2 built: every reader, the
  right Studio**, by Opus 5.5, for review. No model; nothing new is
  stored. The Studio screen now follows the subproject you open: a
  subproject with a Studio of its own shows only its cards (board,
  strip and inspector), and two subprojects that share are not
  reloaded. The chapter you were last working on in the Studio is kept
  when you open another subproject (it shows "All chapters" there and
  comes back when you return), and the project is no longer marked
  changed by a switch. A Studio edit made just before a switch is saved
  first. A clip or picture that finishes after a switch lands on the
  card it was asked for. A chapter's ▶ video note is no longer dropped
  because its card is in another subproject's Studio. Deleting a card
  deletes a clip file only when no card in any Studio uses it. A
  chapter moved to another subproject takes its cards with it, and Undo
  brings them back. A slide or video editor left open across a switch
  keeps reading the chapters it opened on. **B.1's caution is lifted:**
  a new subproject and its own Studio can be tried on a real project
  (after a checkpoint and the safety check). One question, B.2 (a).
- **Round 213, B.1** (16 December): **B.1 built: a Studio for each
  subproject, how it is held and stored**, by Opus 5.5, for review. No
  model; no screen changed. A project's Studio can now be one
  subproject's: a subproject made from now on has its own, empty
  Studio; every subproject you have today keeps sharing the one Studio,
  exactly as before. **Every card still lives in the project file**
  under the Video Studio, so an older version of the app shows them all
  and losing the new file loses no work. Which Studio a card is in, when
  its chapter does not say, and each Studio's own look, go in a new
  `<project>.studios.json`, written only once a subproject has a Studio
  of its own (with a second copy in the subproject's folder). Three
  projects saved by the code from before (`tests/fixtures/before_phase_b/`)
  open and save byte for byte, with no new file; the older code opens a
  project with two Studios of their own and shows every card. Nothing in
  `<project>_video_studio` is read, moved or written. The safety check
  counts the Studios and proves every card is in exactly one. **Do not
  make a new subproject in a real project until B.2 is built:** the
  Studio screen does not follow the open subproject yet. Four questions,
  B.1 (e) to (h).
- **Round 212, J.14** (16 December): **J.14: the sweep of phase J**,
  by Opus 5.5, for review. No model; nothing new is stored. **One
  finding lost work, and is mended:** World's older text sections
  (Mythology, History … Power hierarchy, written by older versions of
  the app), its custom sections and a star outside a star system are not
  shown on World, and every save, autosave or search refresh emptied
  them. A test proved it first; now every save keeps what World does not
  show (question J.13 (d), the recommended way). A Novel saves byte for
  byte as before. Also mended: Beside's list said "chapters" and the
  Turn main box "Manuscript" in a podcast or video series; the safety
  check now counts Reads from; an unused piece of code from before J.1
  is gone; and the line that shows a model wait no longer hangs a slot
  on the window as it closes, the likeliest cause of the test worker
  crash seen in most rounds. **Checked, as you asked in capitals:** your
  kind of project from before phase J opens, looks and saves as it did
  (a Novel byte for byte against the older app); a project using every
  part of phase J opens in the older app with its writing and first plot
  whole; each phase J action writes only its own file; the style guard
  covers every new screen. inventory.md, DESIGN.md, subprojects.md (*As
  built*), the app's README and the AI guide are up to date. **Phase J
  is built;** its last gate (section 2, part 4) is yours. Three
  questions, J.14 (a) to (c).
- **Round 211, J.13** (16 December): **J.13 built: an added project's
  people and world**, by Opus 5.5, for review. No model. **It writes to
  the project you add to** (never to the one you add): checkpoint and
  safety check first, as for J.12. When the project you add has
  characters or world entries, the preview's button reads **Next**, and
  a second page, **People and world**, lists each of them with a tick.
  One with a name you already have shows yours and theirs: **Keep
  mine** (the default), **Keep both** ("Mara Voss (Harrow Road)") or
  **Fill in what mine lacks** (only empty fields; it says which), one by
  one or for all at once. References between entries follow, pictures
  are copied in, a person's private details come with them (not a linked
  source), timeline events come connected to the new subprojects (with
  their own connections where they had them), and Undo takes it back
  except what you changed since, which it names. Found: World's save
  empties its older text sections (question J.13 (d), for J.14). 22 new
  tests; five questions, J.13 (b) to (f).
- **Round 210, J.12** (16 December): **J.12 built: add a project as a
  subproject**, by Opus 5.5, for review. No model. **It writes to the
  project you add to** (never to the one you add): take a writing-only
  checkpoint and run the safety check on both first. File ▸ **Add a
  Project as a Subproject…** (or the title card's right-click) reads the
  other project from a copy, shows a preview (each subproject it would
  make with its kind, parts, plans, saved drafts, backups and plot; what
  is not brought; a tick and a name for each; Cancel changes nothing),
  then copies its writing in as new subprojects, under a group named
  after it when there is more than one. Ids your project already uses are
  given new ones in the copy, and every reference inside it follows. Its
  main plot becomes the first new subproject's own; a novella that
  shared it brings in the whole of it. Undo (status bar, or the title
  card's right-click) takes it all away until you save, only if nothing
  in it has changed. Characters and world come with J.13. 23 new tests;
  five questions, J.12 (c) to (g).
- **Round 209, J.11** (16 December): **J.11 built: the other
  subprojects' block, measured, then on for the chat, the Critique and
  the Plot AI.** Each use was measured with J.10's block and without it
  on an invented project of three subprojects ("The Bay Light": a novel,
  a novella and a podcast), on the box's critic and fast roles and on
  Gemma 4 on this computer (`scripts/measure_subproject_context.py`;
  six result files in `tier_runs/2026-12-16-subproject-context-*.json`).
  With the block / without: the chat answered 12 of 12 questions only
  another subproject knows on every model (against 0 or 1) and its own
  questions as well (5 of 6 both ways); the Critique caught 3 of 3
  planted contradictions on every model (against 0), with no false
  alarm on the 3 clean chapters once its ask was mended (the first
  wording raised 2 on the critic); the Plot AI used more of the other
  subprojects' facts (critic 5 against 2, fast 13 against 6, Gemma 3
  against 2) and clashed with none. Drafting kept 4 to 6 of their facts
  (against none) and contradicted none once a line asking it to keep
  them was added, but drafted a little further from the voice on the
  fast role (1.23 against 1.19) and on Gemma 4 (3.18 against 3.11), so
  by A.53's rule it stays off (question J.11 (a)). Built: new
  `src/ai/subproject_uses.py` (the amount each use reads, the Critique's
  ask and its "Across subprojects" notes, the Plot AI's place for the
  block); call lines in `beat_context.py`, `beat_draft.py`,
  `grader_widget.py`, `report_fit.py`, `main_window.py` and
  `plot_manager.py`; `subproject_context.ON` set. Nothing read, nothing
  changes: every prompt with no subproject ticked was captured before
  the piece and is byte for byte the same. No screen changed.
  16 new tests.
- **Round 208, J.10** (16 December): **J.10 built: what a model reads
  from the other subprojects**, by Opus 5.5, for review. No model was
  run. It writes `"reads"` beside the project only when you change a
  tick so it differs from what it starts with.
  - **Reads from ▸** on a subproject's right-click (only with more than
    one subproject): every other subproject with a tick. The ones it
    brings a plot in from say "(linked)", the ones a part of it is
    adapted from "(adapted from)", and start ticked; any other is a tick
    away. A tick says so on the status bar, with **Undo**.
  - **What the model is given:** one block, "From other subprojects of
    this project (background: …)": each ticked subproject's name and
    kind, its plot in outline (without what you already bring in, which
    comes with your own plot), the summaries the app already keeps for
    its parts (the story so far, else the book check's digest, else the
    plan), and the project's timeline events connected to either, once,
    by date. Nothing is summarised for it. Shorter for a model on this
    computer. When there is not room, whole subprojects are left out
    from the end, never a sentence cut. No private detail is in it, and
    a part that comes out later than the one you are on is held back.
  - **The chat is the first to use it:** after your project's own
    material, and the chat's searches can now find a passage of a
    ticked subproject, named "The Fall › …". The Preview's RAG tab
    lists "From other subprojects" with each one's size. Drafting, the
    critique and the Plot AI wait for J.11's figures.
  - **Unchanged:** every chat prompt of a project that reads nothing is
    byte for byte what it was (a test compares nine saved prompts).
  - **For you:** the J.10 things to try in section 1; the commit line;
    questions J.10 (c) to (f) at the end of section 3 ((a) and (b) were
    already there).
- **Round 207, J.9** (16 December): **J.9 built: Beside, read-only**,
  by Opus 5.5, for review. It stores nothing and writes nothing.
  - **The window:** "Beside: The Fall ▸ 1. Low Tide". At the top, which
    subproject and what to show (Plot, then each part, in that
    subproject's own words); **Open in The Fall** at the right, to go
    there and change it. A part is its text on the page, read only (you
    can select and copy), in your editor's face, the column 720 px at
    most; **Plan** above it opens the outline and beats (never your
    notes). A plot is an outline: summary, events by act with their
    outcomes, subplots, promises, then "From …" for what it brings in.
  - **Current:** redrawn when you click into it, when you save, switch
    subprojects or change the list; the chapter you are writing shows
    your unsaved words. A part or subproject that has gone is said in a
    sentence; the window stays.
  - **Ways in** (only with more than one subproject): a part's
    right-click ▸ **Show beside**; a subproject's ▸ **Show its plot
    beside**; a linked plot card's **Show beside** (greyed since J.7,
    now live). **Changed:** right-clicking a part of *another*
    subproject now shows a short menu first (Show beside · Open it and
    show every entry…); the second gives the old menu, every entry as
    before. Question J.9 (c).
  - **Where:** beside the main window when the screen has room at its
    right, over it otherwise; its size and screen are remembered; Esc
    closes it; it closes when you open another project.
  - **For you:** the J.9 things to try in section 1; the commit line;
    questions J.9 (c) and (d) at the end of section 3. The part 2 gate
    in section 2 is still yours.
- **Round 206, J.8** (16 December): **J.8 built: the project's
  timeline ties the subprojects together**, by Opus 5.5, for review.
  Stores `"timeline"` in `<project>.subprojects.json`, only once you
  make a connection; nothing is added inside the World's data.
  - **World ▸ History & Timeline:** an event's box has **Appears in:**
    (under Location) with its connections as chips and **Change… ▾**: a
    scrolling list of every subproject (tick the whole of it) with its
    plot events and subplots under it. Kept when you press Save.
  - **The list** shows a chip per subproject on each connected event
    (past three, "+2"); with more than one subproject the filter row has
    **Subproject: All ▾**, and the drawn timeline follows it. Removing a
    connected event says "Connected to 3 plot events in 2 subprojects.
    They are not deleted."
  - **Plot:** a plot event's box and a subplot's have **On the
    project's timeline:** the connected events as links (each saves the
    box and goes to the event in World), **Connect… ▾** (the timeline's
    events by date) and **Add to the project's timeline** (made on Save
    from the title, description, outcome and characters, no date; the
    status bar says so, with Undo, which keeps it if you have changed it
    since).
  - **For J.10:** `timeline_links.for_model(project, scope)` gives a
    subproject's connected events in date order, key figures by name
    only.
  - **Also changed:** the plot event's box can now be as short as 360
    (was 500), so it fits a 1024 × 600 screen at 150%; its form already
    scrolled.
  - **For you:** the J.8 things to try in section 1; the commit line; the
    part 2 gate in section 2 (J.5 to J.8 are now all built); questions
    J.8 (d) and (e) at the end of section 3.
- **Round 205, J.7** (16 December): **J.7 built: linked plots**, by
  Opus 5.5, for review. Stores `"plot_links"` in
  `<project>.subprojects.json`, only once you make a link; the project
  file and the plots file are never written by one.
  - **Bring in ▸** on Plot, beside "+ Add Event", in a project with more
    than one subproject and only while the open one has a plot of its
    own. Pick a subproject; a box offers **The whole plot** or **Chosen
    parts** (its events by act, subplots and promises, each ticked; a
    Find box past twenty), says the items stay theirs, and has one
    coloured **Bring in**. Cancel changes nothing.
  - **Linked items** sit after your own, in a folding group per owner,
    "From The Fall · 3", each on the screen's own card, read only, with
    a chip naming its owner, **Open in The Fall** (goes there with it
    chosen), **Show beside** (greyed until J.9; live since round 207) and **Remove the link**
    (Undo on the status bar). They are read from the owner each time,
    so they change when the owner's change. On the pyramid they are
    drawn grey. An item the owner deleted: "1 linked event is no longer
    in The Fall · Remove the link".
  - **Every reader sees the whole plot:** readiness (a chapter's
    subplot note can name a linked subplot), the Critique's plot report
    and the chat's plot mode and Plot AI (each linked item marked "(from
    The Fall)"). A project with no links sends exactly what it sent.
  - **Give it a plot of its own…** now brings in the whole of the plot
    it shared, so nothing it showed goes missing; its sentence says so
    and its Undo takes the link away too.
  - **Dropping a subproject** others bring in from: the drop box says
    "Night Shift brings in 4 items from this plot."; the links are kept
    and drawn "The Fall is no longer here".
  - **Not done:** themes and tensions are not linked (events, subplots
    and promises are); the date timeline and Visuals' plot beats show
    your own events only; the search's index holds no linked items
    (J.10's part).
  - **For you:** the J.7 things to try in section 1; the commit line;
    questions J.7 (d) to (f) at the end of section 3.
- **Round 204, J.6** (15 December): **J.6 built: a plot for each
  subproject, on screen and for every reader**, by Opus 5.5, for review.
  Nothing stored is new.
  - **Plot follows the open subproject.** Switch from anywhere (the
    list beside Revise too): Plot shows that subproject's plot. What you
    typed on Plot goes into the plot it was typed in, never into the one
    you switch to; a Plot screen you did not change is not read back.
    Two subprojects sharing one plot: Plot is not reloaded.
  - **One line under Plot's heading** says whose plot it is, only in a
    project with more than one subproject: "The Fall shares Night
    Shift's plot. Give it a plot of its own…", or "The Fall's own plot.
    Share Night Shift's again…". Each asks first and has Undo on the
    status bar; nothing is deleted either way.
  - **A late answer lands where it was asked.** A chat reply or a Plot
    AI card that adds or changes plot items goes into the plot of the
    subproject open when you asked, and the status bar says "Added to
    …'s plot." If that subproject was dropped meanwhile, a box offers
    Add to the open plot · Discard; with no answer nothing is added.
  - **Checks of another subproject read its own plot:** readiness and
    the book check, the Critique (its plot report too), the true-story
    timeline check and a package's tags. Visuals' "+ Lookup plot beat…"
    now follows a switch.
  - **A new subproject in a real project** is now safe to try (on a copy
    first, with the safety check).
  - **Not done:** the search's index still holds only the open
    subproject's plot items (J.10's part); linked plots are J.7's.
  - **For you:** the J.6 things to try in section 1; the commit line;
    questions J.6 (a) to (c) in section 3.
- **Round 203, later again: the plan made ready for building.** You
  said: "lets get the plan ready for opus 5.5". I read each brief as a
  session that has only the brief would, and checked it against the
  code. No code changed and no test was run.
  - **Checked:** every file, function, constant and test the fifteen
    briefs name is in the code today (about seventy names; none
    missing).
  - **Line numbers taken out** of five briefs (E.2, E.3, E.4, E.9,
    E.10). Phase J will move those lines before the branch is made;
    each now names the function and the thing to search for.
  - **Two pieces split,** because each was two jobs for one session.
    **E.4b Empty sections shut** (brief 297) was step 4 of E.4.
    **E.7b The preview follows the typing** (brief 298) was the timer,
    the cursor's paragraph and the cost in E.7. There are now fifteen
    pieces. Between E.7 and E.7b the preview shows the open part but
    does not follow typing; the part 3 gate waits for E.7b.
  - **Found while splitting:** whether a Companion section is open or
    shut is kept in `companion_state.json` beside the project, not in
    the app's settings. Shutting an empty section "by itself" the
    plain way would have written that file every time a project was
    looked at. E.4b now shows a section shut without saving it, has a
    test that the file is byte for byte unchanged, and leaves a
    section you have opened or shut as you left it.
  - **E.1 made exact.** Each line of the capability list now carries
    how a program finds the thing (a tab's key, a widget's name, a
    menu entry's path) wherever it is drawn, and E.1's script gives
    one check that every later piece and the sweep use. The brief
    names the tests to copy for building the main window.
  - **For you:** the try-lists in section 1 have E.4b and E.7b; two
    small questions are at the end of section 3 (E (r), E (s)). Still
    yours before "Do E.1": the branch's name (E (g)), and a yes or no
    to Find anything (E (c)).
- **Round 203, later the same day: no Classic view.** You read the
  plan and said: "as this will be a new feature branch we will build
  it. look at the new pieces, make suggestions and move on. we don't
  need a classic view". The plan was changed to one layout. No code
  changed and no test was run.
  - **What changed in the plan:** the switch between two layouts is
    gone, and so is the piece that made the new one the default.
    There are thirteen pieces (E.1 to E.12, with E.2b).
  - **What stands in for a second layout:** the branch itself (the
    main line keeps today's layout until you merge); E.1, which now
    writes down everything you can do today from the running app
    before anything changes; and the rule that what a piece stops
    drawing stays built and hidden, and comes back if the new drawing
    cannot be built, until E.12 takes it out after the last gate.
  - **My suggestions on reading the pieces again, each now in the
    briefs:**
    1. The list piece was two jobs. It is split: E.2 puts the list
       beside every screen and lets it close to a strip, with the tabs
       still there; E.2b then makes the screens rows and stops drawing
       the tabs. The second is the tricky one and is smaller for it.
    2. The app says where things went, once, the first time it opens
       with the new frame.
    3. A test that pinned the old drawing may now change, so each
       piece lists every test it changed and what it proves instead,
       and the sweep checks the list.
    4. Every piece leaves the app whole, so you can use the branch
       between any two pieces.
    5. The preview's first piece (E.6) needs no other piece. Say "Do
       E.6" early if you want the preview before the rest.
    6. Find anything matters more with no old layout to go back to. It
       still waits for your yes (E (c)).
  - **One thing goes:** dragging the subproject's tabs into another
    order. It was never stored, so it only lasted until the app
    closed (E (p)).
  - Seventeen questions are in section 3 under phase E. One needs
    your answer before its piece: E (c), Find anything (E.10).
- **Round 203** (15 December): **a new frame planned (phase E): one
  list, one page, one panel.** No code changed and no test was run.
  You asked to "further simplify the UI … Most writing tools are much
  simpler", said "Something like vellum is extremely simple. I also
  like the preview view", and then: "this will all be post J in its
  own feature branch as it is tricky. we still need all the features
  and views but a simpler and easily understandable UI with an easy
  learning curve". The design is in
  [simple_layout.md](simple_layout.md) and README decision 41. (The
  first plan kept today's layout as a second one; see the bullet
  above.)
  - **What I looked at first:** the main screens drawn with the harness
    in Nocturne. On Write, 26 tabs in five groups are within reach (4
    on the project's line, 5 on the subproject's, 5 on the ribbon, 4 on
    the side panel, 5 in Planner, 3 in Companion), and B, I, U go away
    when you turn to Review. Nothing on screen shows what a finished
    page will look like.
  - **What is planned,** in four parts, with a brief each (284 to
    296):
    1. The frame: today written down; the list beside every screen;
       the screens as rows of the list, with no tabs above them; one
       line of tools on Write.
    2. The panel: the Companion inside Feedback; the chat's head with
       three buttons and More ▾.
    3. The preview: a new first tab on the panel showing the open part
       as its export will look (Manuscript page, E-book, Printed page;
       then each other kind's own forms).
    4. Fewer standing words; Find anything (only if you say yes); the
       sweep; and, when you say so, the old drawing taken out.
    Write would go from 26 tabs to 9.
  - **Nothing is stored in a project.** Six new keys in the app's own
    settings; no model; no box.
  - **When:** after J.14, on a branch you make. A session checks the
    branch before it does anything and never changes git state. Rounds
    on the branch are headed "Round E-1", "Round E-2", so they cannot
    collide with rounds on the main line.
  - **Not planned, each a question in section 3:** the main toolbar;
    Revise opening on its verdict; Focus, the page alone; Vellum's
    book styles chosen from pictures.
  - **Found on the way:** the harness run in Nocturne ended "problems
    found" for one known thing, 📌 Remember 76 px wide for a 91 px
    label in the chat at 150% (first written down in J.4b's Outcome).
    E.5 folds that button into More ▾, which ends it.
- **Round 202, J.5** (15 December): **J.5 built: a plot for each
  subproject, how it is held and stored**, by Opus 5.5, for review.
  Nothing on screen changed; J.6 puts it there.
  - **In memory**, Plot's data is now the open subproject's plot, as the
    chapters already are. **On disk** the project file still holds the
    first subproject's plot under `story_planning`, whatever is open, so
    an older version of the app opens it as before.
  - **A subproject you already have shares the first plot**, exactly as
    today: no new file, and the project file is byte for byte what the
    code from before phase J writes for the same edit (tested).
  - **A subproject made from now on has its own, empty plot.** Own plots
    are kept in a new file beside the project, `<project>.plots.json`,
    written only once a subproject has one, and copied into the
    subproject's own `subproject.json`. If the plots file cannot be
    read, it is set aside, those copies are used and you are told which.
  - **Until J.6, make no new subproject in a real project:** Plot does
    not yet follow a switch.
  - The safety check reads the new file ("1 plot(s) of their own").
  - **For you:** the first thing to try under J.5 in section 1; the
    commit line; questions J.5 (c) and (d) in section 3.
- **Round 201, X.7b** (15 December): **an embedding model is
  installed and chosen as a local model is**, by Opus 5.5, for review.
  - **X.7's measure first**, alone, with your `bge-small-en-v1.5`: the
    search scored 0.802 with words alone and **0.700 with meaning
    added**, so the gate fails. The chat fell from 0.799 to 0.671 and
    Strengthen from 0.398 to 0.064; World word (0.706 to 0.786) and a
    beat (0.852 to 0.931) rose. So Search by meaning stays Off unless
    you choose it, and the line under its row says what was found.
    Embedding the test project took 13.2 s; a question takes 10 ms.
  - **Settings ▸ Models:** a card for each embedding model, marked ≈,
    at the end of the list: yours is there without being added, with
    **Use for search**. When none is on the computer, one card offers
    `bge-small-en-v1.5` (about 128 MB) to download. **Add a model…**
    has the tick **For Search by meaning (an embedding model)**, which
    sets itself for a known one.
  - **Settings ▸ Task Routing** (and the launcher's Per-Task Models):
    **Search by meaning** is always shown, Off until you choose.
  - **The Local Models Hub:** an embedding model is listed as 🔎 Search
    by meaning, with Download; Load is off; ▶ Run is its Test (on your
    model: 384 numbers a text, the two sentences meaning the same at
    0.74 against 0.38 for the third); Delete removes its files after
    asking.
  - **Only the files the app reads are downloaded**, and an embedding
    model is never offered for writing anywhere.
  - **One thing differs from the brief:** "Search by meaning" starts
    the card's line rather than being a chip, so the card fits at 150%
    (question X.7b (i)).
  - **Counts:** the launcher's Settings has one more button (the
    Download card), as decision 40 agreed.
  - **For you:** the things to try under X.7 and X.7b in section 1; the
    commit line; question X.7b (i) in section 3.
- **Round 200** (15 December): **an embedding model installed and
  chosen as a local model is, planned (X.7b).** No code changed and no
  test was run. You downloaded `BAAI/bge-small-en-v1.5` in Terminal and
  asked: "same as with local models we should allow it to be chosen and
  installed via settings and local models."
  - **Where things are today:** the model is on this computer (392 MB)
    and the app's search by meaning can see it. Nothing on screen shows
    it yet: the **Search by meaning** row is still hidden and no list
    of models holds it. So the app is as it was, and the search is
    still by words.
  - **What is planned:** one piece, X.7b (brief 283).
    - Settings ▸ Models: a card for an embedding model, with
      **Download** when it is not here and **Use for search** when it
      is; a tick for one in **Add a model…**.
    - Settings ▸ Task Routing: **Search by meaning** always shown, Off
      until you choose, with a line saying what the measure found.
    - The Local Models Hub: Add, Download and Test for one.
    - Only the files the app reads are downloaded: about 130 MB for
      this model, where the whole repository you fetched is 392 MB.
  - **It first finishes X.7:** the measure X.7 could not run, now with
    your model, alone, on the invented test set. The row is shown
    whatever the measure finds, because you asked for it; the line
    under it says what was found.
  - **What does not change:** Search by meaning is Off until you choose
    it; an embedding model is never offered for writing; nothing goes
    online; no project is touched.
  - **One thing found while planning:** the app's loader would run
    three well-known embedding models (nomic, Qwen3-Embedding,
    EmbeddingGemma) wrongly, with no error, and the search would just
    get worse. The piece checks a model's files first and says "Cannot
    be used yet" with the reason. Yours is not one of them.
  - **For you:** to build it, tell an Opus session "Do X.7b". Eight
    questions in section 3 (X.7b (a) to (h)), each built the
    recommended way. Your two answers are under X.7 (a) and (b), and in
    README decision 40.
- **Round 198, T.6** (13 and 14 December): **T.6 built: voice as a
  goal**, by Opus 5.5. **It did not pass, so the settings you get are
  unchanged**: no new entry, and with *Tune the model's settings from my
  use* unticked every request is exactly as before. Real models ran,
  alone, one request at a time, on invented characters and writers
  only: the box's `critic` for about 5 hours (1,965 requests) and
  Gemma 4 on this computer for 17 minutes (460).
  - **What was tried:** choosing the settings by how close an
    interview answer comes to the character's own voice, and a beat or
    revision to yours, counting nothing extra for overdoing it and
    taking off anything copied.
  - **Interview answers:** the settings hardly matter. On both models
    the choice stayed at today's for every voice, the clipped and the
    florid alike (+0.000). Which character is asked matters far more.
  - **Writing in your voice:** the settings do matter. A cooler
    temperature and a repetition penalty of 1.10 came nearer the
    writer's voice, but 270 beats (four hours on the box) were too few
    to prove it (+0.000, from −0.013 to +0.013). Section 3, T (p),
    asks whether to run the rest (about 12 hours).
  - **New when tuning and its questions are ticked:** under some
    interview answers, *Did that sound like Mara? Like them · Not like
    them · Not now* (no more than one question a day of any kind), and
    interview answers among the replies in **Look over replies**. Your
    answers teach the model, and they are how the voice measure is
    checked: under 4 in 5 agreement it is switched off by itself.
  - **Found on the way, not changed:** in Write's own side panel the
    Interview mode needs 635 px high at 1024 × 600, and a two-word name
    wraps its row of controls to three lines (section 3, T (s)).
- **Round 197, T.4** (13 December): **T.4 built: the per-segment
  policy**, by Opus 5.5. **It did not pass, so nothing you get
  changed**: no screen, no request, no new entry. A real model ran,
  alone, one request at a time, on invented prompts only: the box's
  `fast` for about 5 h 35 min (19,281 requests). Gemma 4 was not run.
  - **What was tried:** moving the settings every 48 tokens while the
    chat's reply is written on the box, at the app's own length (2,000
    tokens), against choosing them once as T.3 does. 3,000 replies were
    explored.
  - **Moving mid-reply added nothing.** Against T.3's choice held for
    the whole reply: −0.007 [−0.019, +0.002]. It moved a setting 0.32
    times a reply (only ever the temperature, down) and turned one back
    0.24 times. The loop guard never had to step in.
  - **The larger model (a network) did worse** than the simple one on
    all three tries (about −0.12), so it is not used.
  - **Found on the way:** at the app's 2,000 tokens, T.3's choice held
    for the reply scored +0.049 over today's (about −0.01 to +0.10),
    with fewer stock phrases (0.913 of replies clear against 0.843).
    That is offline only; T.5 (a)'s top-up is still the way to bring it
    in range.
  - What was built stays, switched on by nothing: writing in segments
    on this computer's model (with Cancel stopping at the next segment,
    and today's settings for the rest if anything fails part-way), and
    the scripts' `--segments`. One question is in section 3, T (f),
    with a recommendation.
- **Round 196, T.5** (13 December): **T.5 built: in the app, shadow
  first**, by Opus 5.5, **for the chat only** (T.3's finding). No model
  was run and the box was not called.
  - **With "Tune the model's settings from my use" unticked (as it
    starts) nothing changes**: every request is byte for byte as before,
    and a test proves it.
  - **Ticked**, the chat on the box (`fast`, `critic`) and on Gemma 4
    runs **in shadow**: it sends today's settings and only logs what the
    tuned choice would have been. Each model's setup (A server… ▸
    Models on this server; Settings ▸ Models) has one new row,
    **Settings while it writes: Fixed · Tuned**, saying "Chat replies:
    in shadow" with what has been measured, and a **Turn on** link.
  - **Turned on**, the tuned settings are used for that model's chat,
    one request at a time; it learns from your answers in the
    background (never while a reply is being written), stops and says a
    refit is due if it drifts too far, and goes back to shadow by
    itself, saying so once, if it does worse than today's.
  - **Found: on the box the chat is out of range.** The policy learned
    on replies of 450 to 750 tokens; the app's chat on the box asks for
    2,000, so it keeps today's settings there even when turned on
    ("out of range"). Gemma 4's chat (1,024) is in range. Section 3,
    T.5 (a), recommends a short top-up run on the box, then a refit.
  - The beat, the three rephrasings and revise are now logged too (at
    today's settings, never for a private project). The starting policy
    ships with the app; what it learns is removed by Delete what was
    learned…. Nine questions are in section 3, T.5, each with a
    recommendation.
- **Round 195, T.3** (12 and 13 December): **T.3 built: explored
  offline, and the per-reply policy**, by Opus 5.5. **Nothing you get
  changed**: no screen, no request. Real models ran, alone, one request
  at a time, on invented prompts only: about 12 h 30 min on the box
  (12,934 requests) and 2 h 35 min on Gemma 4.
  - **The chat on the box beat today's settings, by the rules.** Offline
    +0.063 [+0.030, +0.094]; then live, on 24 prompts it had never seen,
    576 replies: +0.046 [+0.025, +0.066], with fewer stock phrases
    (0.935 of replies clear against 0.846) and no check worse. It writes
    13% slower (51 against 58.5 tokens a second). `critic` is the same
    model as `fast` behind the proxy (checked first), so one run served
    both. In `gate.ON` **in shadow**: the app changes nothing until T.5.
  - **But the rules can see little in a chat reply** (81% of replies
    passed every check); what moved was stock phrasing and length. So
    the honest result is **the chat needs your answers**. Gemma 4's chat
    did not pass offline (+0.031 [−0.017, +0.080]) and is in shadow too,
    to gather them.
  - **Nothing else beat today's settings.** The beat and the rephrasing
    passed offline and failed live (the beat kept to its plan less, the
    rephrasing gave the same sentence more often); the revision did not
    pass offline; for the script line and the article paragraph the
    rules saw nothing to improve.
  - **One change to T.2b's model:** the trees found that the repetition
    penalty acts differently on long and short prompts, so each setting
    is now also crossed with the prompt's length (features version 2).
  - Five questions are in section 3, T (e), each with a recommendation:
    whether to go on to T.5 and T.4 (recommended: yes, the chat only).
- **Round 194, T.2b** (12 December): **T.2b built: the per-reply
  model**, by Opus 5.5. **Nothing in the app changed**: no screen, no
  request; nothing calls it yet. No model was run.
  - **What it is:** the part that will say, for a reply about to be
    written, how much better each choice of the four settings is
    expected to be than today's, and how sure it is. With no data it
    always says "today's settings"; a change is used only when it beats
    today even at the cautious end of its range.
  - **Proved on the stand-in model** (each kind of task given one of its
    themes): from 3,000 practice replies it chose opposite temperatures
    for the sea and the forest and gained +0.27 and +0.16 over today's
    settings on fresh replies; on the city, where today's settings are
    about right, +0.02. Its stated range held for 94% of fresh
    measurements (85 of 90; the brief asked for 85% to 99%).
  - **One change from the brief:** to make that range honest, the
    temperature's pairings with the other settings are also learned
    separately for each kind of task (356 numbers per choice, not about
    140). Without them the range held only 80% of the time. Section 3,
    T.2b (a).
  - **Fast enough for the app:** a choice over all 320 combinations takes
    0.5 ms; learning from one reply 1.6 ms.
  - Two small choices are in section 3, T.2b (a) and (b), each with a
    recommendation.
- **Round 193, T.2** (12 December): **T.2 built: the environment**,
  by Opus 5.5. **Nothing in the app changed**: no screen, no request.
  - **What it is:** the practice ground the settings controller will
    learn on, for development only. One reply is an episode; each
    piece of it (48 tokens) is a step; the controller picks a level for
    each of the four settings, moved at most one level a piece; the
    reward is the existing checks at the end, plus small nudges against
    loops and against changing settings back and forth. A **shield**
    raises the temperature and the repetition penalty by itself when a
    reply starts to loop.
  - **Proved on a stand-in model** (a small word maker with three
    themes that want different settings): a simple learner beat
    today's settings by 0.21 and 0.18 on two themes, choosing opposite
    settings; flipping a setting every piece scored below holding it;
    three versions written alike scored below three written
    differently (0.58 against 0.98 on the set's share).
  - **Two short live checks, alone, one invented prompt:** the box
    wrote one reply in four pieces with the settings changed part-way
    (98.6 to 99.4% of each later piece's prompt came from its cache)
    and it read as one reply; Gemma 4 did the same in three pieces.
    The box's key went only on standard input.
  - **Gymnasium 1.4.0** was installed into the project's `venv` only,
    and is named in the new `requirements-dev.txt`; the app never
    imports it (a test hides it and loads the app).
  - Three small choices are in section 3, T.2 (a) to (c), each with a
    recommendation.
- **Round 192, T.1c** (12 December): **T.1c built: Look over
  replies**, by Opus 5.5. No model was run.
  - **With *Tune the model's settings from my use* ticked**, a longer
    chat reply is noted quietly. The note holds where the reply is kept
    (the project, the chat and its place in it), never its words. Not
    noted: short replies, replies that end with a question or carry
    their own links, private projects, and a reply already asked about
    under itself.
  - **The chat's row of chats** then ends in a quiet link, **Look over
    replies (12)** (**Look over (12)** when narrow). It opens a small
    box with up to ten cards: what you asked, the reply's first three
    lines with **Show all**, and Good · Flat · Rambling · Repeats itself
    · Off the point. Click once to answer, again to take it back. **These
    were all fine** marks the rest Good at half weight; **Show ten
    more**; **Done** records the answers and takes every card shown off
    the list. With the tick off the chat is exactly as before.
  - **Delete what was learned…** empties the list too. Four small
    choices are in section 3, T.1c (a) to (d), each with a
    recommendation.
- **Round 191, T.1b** (12 December): **T.1b built: the switch, and
  the question in the chat**, by Opus 5.5. No model was run.
  - **Settings ▸ Data Collection** has two new ticks, both unticked,
    just above *Tune what the app finds from my use*: **Tune the
    model's settings from my use** (with **Delete what was learned…**,
    which asks first) and **Ask me about replies in the chat**, greyed
    until the first is ticked. Unticked, nothing is noted or asked and
    every request is exactly as before.
  - **With the first ticked** the chat's replies are noted as numbers
    (T.1's log, no words); what you do next is noted by name only
    (the same message again, **Go on**, **Put it in…**, "shorter",
    "again", "no"). Private projects and ones that keep their ratings
    to themselves are never noted.
  - **With both ticked** a longer prose reply now and then has one quiet
    line: "How was this reply? Good · Flat · Rambling · Repeats itself ·
    Off the point   Not now". One a day at most in all, never in a
    session's first five replies, ten replies apart, a week's quiet
    after Not now, a month's after three in a row go unanswered (Settings
    then says "Paused until … · Ask again"). Every question of this kind
    in any feature goes through one gate (`asking.may_ask`).
  - **Not built yet:** "Show another way" (section 3, T (k); it needs
    T.5) and Look over replies (T.1c).
  - **Found, not from this piece:** in Nocturne at 1440×900 at 150%,
    the chat panel's “📌 Remember” button is 76 px for a 91 px label
    (seen since round 186).
- **Round 190, T.1** (12 December): **T.1 built: the gauges, the four
  settings and the log**, by Opus 5.5. **Nothing you can see changes,
  and every request the app sends is exactly as before** (tested
  against requests saved from the code before this round).
  - **What the box takes**, found with small invented requests, one at
    a time: all four settings act there by their own names (`min_p`,
    `top_p`, `repetition_penalty`), so nothing has to stand in for one.
    Its figures for each word are after the temperature, so they read
    differently at each temperature. Asking for them costs nothing in
    speed (62.9 tokens a second without, 60.7 with, inside the
    noise), but the box refuses them at temperature 0. A seed does not
    repeat a reply there.
  - **The box can carry a reply on** after all: through its plain
    completions route, with the app writing the model's own template.
    So a setting could change part-way through a reply on the box too
    (section 3, T.1 (a)). Nothing on your server was changed.
  - **On this computer** (Gemma 4) the four settings act, the model's
    own figures and true entropy are read at every word-piece, and
    reading them does not slow it (46.9 against 46.8 a second).
  - **Built:** the gauges (how sure the model was, repetition with
    names left out, length, speed, the early checks), the app's existing
    checks as one score, and a log with no text in it (a line with any
    words in it is refused). The chat's reply is the one captured; the
    log is written only in the tests until T.1b gives you the tick.
  - **Left for later:** capturing a beat, a rephrasing and a revision
    (T.5), since those places do not yet know which project they serve,
    and a private project must never be logged.
- **Round 177** (12 December): **a Studio for each subproject, planned
  (phase B).** No code changed and no test was run. You asked to "move
  the Video studio into the subprojects … allow it in a novella, as a
  video series, as part of a podcast, or pretty much anything", with
  backwards compatibility, a way to "bring in subproject data into the
  video series", a video series made "if the video studio for a project
  is currently populated", and the tabs updated. Your four answers the
  same day are at the top of
  [subproject_studios.md](subproject_studios.md) and in README decision
  39.
  - **What is planned:** eleven pieces in four parts (B.1 to B.11),
    with a brief each (272 to 282).
    1. A Studio for each subproject: held and stored, every reader
       following, and Studio second in a Video series' tabs.
    2. A video series from today's cards: a card can read a part of any
       subproject; then the offer, "Make a video series…", with a
       preview and Undo.
    3. Bring in: cards as a copy, cards linked, and what the Studio's
       models read from the plot and the other subprojects, measured
       before it is on.
    4. The sweep.
  - **How it stays backwards compatible:** every card of every
    subproject stays in the project file, in today's shape. An older
    version of the app shows them all on its one board. The one new
    file, `<project>.studios.json`, says only which Studio a card is in
    and each Studio's look; if it is lost, no work is lost. No file
    under `<project>_video_studio` is moved, copied over or renamed.
  - **A project from before** keeps its one Studio in every subproject
    until you say yes to the offer, or give a subproject its own. A
    subproject made from B.1 on has its own, empty.
  - **Found while reading the code,** each mended in the piece named:
    - the Studio forgets the part you were last working on when you
      switch to another subproject, and marks the project changed
      (B.2);
    - a part's video note (▶ Add a video…) would be dropped once its
      card is in another Studio, so a new subproject's Studio is not to
      be tried on a real project until B.2 is built;
    - deleting a card deletes its clip files at once, which matters
      once cards can be copied (B.2 makes a file go only when no Studio
      names it).
  - **Order:** B.1 to B.8 need only phase J's first part, which is
    built. B.9 waits for J.7 and J.10. B.10 runs the box and Gemma 4.
  - Twenty-six questions are in section 3 under phase B, each built the
    recommended way unless you say otherwise.
- **Round 176** (12 December): **X.1 built: the sweep**, by Opus 5.5.
  No screen changed, and no `src` file.
  - **Every task's request is now checked against models of six sizes.**
    The sweep builds each of 118 tasks' requests on an invented project:
    - three subprojects, two chapters of 12,000 words;
    - 30 characters;
    - a chat of 60 turns.

    It checks each request with a stand-in model at contexts from 4,096
    to a million, with three longest replies, at the matching size and
    at Large on a small window.
  - **What fails today** is written down in
    `docs/publishing/fits_baseline.json`. A later piece may only remove
    entries from it.
    - 59 of the 118 tasks fail somewhere.
    - Of the 2,124 cases at the matching size, 624 fail.
    - Most often (405), the task reads a fixed amount whatever the
      window and does not say it left the rest out.
    - Next (270), it asks for less reply than its input needs.
  - **The worst** fail every case:
    - scene tension;
    - the promise check;
    - the personality snapshot;
    - the companion's reader pass;
    - the claims report;
    - open promises;
    - the worldbuilding and character critique reports.
  - **The table:** `docs/publishing/task_table.md` lists every task, its
    model setting, how long its instructions are, the reply it asks for,
    and how many cases fail.
  - **Two faults found outside the plan's list:**
    - The audio export never sends its "reformat for speech" request
      (it imports a file that does not exist).
    - Read Aloud asks for as many tokens as the chapter has characters.
  - **Not swept:** 17 files, each with its reason. The Video Studio is
    among them; two questions, X.1 (a) and (b).
- **Round 175** (12 December): **Y.1 built: Dataset Curation**, by
  Opus 5.5, as you asked the same day (decision 38).
  - **Model training has left this tool.** The 🎓 tile is now Dataset
    Curation, and it is one page: the old step 1 as it was, then
    section 7, **Readiness and export**. Section 7 holds:
    - the 🎯 readiness box;
    - the rows the set takes (rating floor, Expand corpus windows and
      Purpose fit, from the old Train page);
    - **Hold out a validation set** (on, 15%);
    - 📤 Export Dataset;
    - 🗑 Manage trained models…, which opens the Local Models Hub.
  - **An export writes two files:** `name.jsonl` and `name.val.jsonl`.
    Copies of a row never straddle the two, and the split is the same
    each time.
  - **The Corpus Library takes six more kinds** from ➕ Add custom…:
    Hugging Face, a file or folder on this computer, a rows file at a
    URL, DVC, git, and a cloud bucket (S3, GCS, Azure). It reads JSONL,
    JSON, CSV, TSV, Parquet and text, in the usual row shapes.
  - **The Hub has 👁 Hidden models…** beside 🗑 Delete…. It brings back
    a built-in model that Delete… hid. It was a Training Studio button,
    and without it nothing could bring one back.
  - **Removed:** Train, Test, the model page, Train on Modal, the
    training report, the drift check, MLX conversion, and the modules
    only they used. `src/cloud/` was deleted once its files were gone.
  - **What still works as before:** every old import and the launcher's
    tool id. Older presets keep their training settings. A custom
    Hugging Face entry now keeps its split and columns when the list is
    read back; before, it lost them.
  - No question needs an answer; one is noted, Y.1 (a).
- **Round 174** (11 December): **J.4b built: the main tabs on two
  lines**, by Opus 5.5, as you asked the same day (decision 37).
  - **Line 1 is the project's:** its name, then Characters, World,
    Prose Profile and Visuals. **Line 2 is the open subproject's:** its
    name, then Write, Plot, Revise (Critique, Attributions), Publish and
    Studio (Video Studio). Only one line shows a chosen tab.
  - **Plot is on the subproject's line** and still shows the project's
    one plot; J.5 and J.6 give each subproject its own.
  - The subproject's name follows a switch; a project with one
    manuscript leaves that place blank so the tabs line up.
  - Nothing removed: every screen, its menu entries, the old tab
    numbers and "Open … in Its Own Window" still work. The breadcrumbs
    and a few hints that said "Story ▸" or "Revise ▸ Prose Profile" now
    name the tab. The top-level tab count is 9, not 5, as asked (the
    baseline is updated with a note).
  - Nothing stored. Two questions: J.4b (a) and (b).
  - Harness: Light no problems. Nocturne flags 📌 Keep (58 px for 66)
    and 📌 Remember (76 px for 91, at 150%) in the chat panels. Those
    are drawn without the tab lines, so they were there before; they
    are left for the next Nocturne fix.
- **Round 173** (11 December): **J.4 built: groups in the sidebar**, by
  Opus 5.5.
  - **A group is a heading in the list** over the subprojects you put in
    it ("NIGHT SHIFT 2"). It holds no writing. Make one from the title
    card's right-click ▸ New group…; put a subproject in from its
    right-click ▸ Move to group ▸, or drag its row onto the heading.
    Rename it in place, fold it with a click (remembered on this
    computer), remove it (asked first; the subprojects stay). Each change
    has Undo.
  - **Stored** in a new file beside the project,
    `<project>.subprojects.json`, written only once you make a group; the
    project file is never touched. A version of the app from before phase
    J opens the project as it was (tested). The safety check reads the
    new file.
  - Also fixed: the title card's two continuity entries still said
    "novellas".
  - One question: J.4 (b).
- **Round 172** (11 December): **J.3 built: everything follows the
  subproject**, by Opus 5.5.
  - **Click another subproject from any screen and stay there.** Revise ▸
    Critique shows the new one; Publish shows its package (a podcast's own
    package for a podcast) and its route without a visit to Write; the
    Prose Profile's "This chapter" measures its open chapter; the list's
    title card and the status line follow.
  - **What is the project's does not move:** Story ▸ Characters and Story ▸
    World (with History & Timeline and the Encyclopedia) are not reloaded;
    the element and the section you chose stay chosen. No screen is built
    again.
  - A screen not in front catches up when you next show it, so a switch on
    Write is as quick as before.
- **Round 171** (11 December): **J.2 built: "subproject": the words,
  the new-subproject box, the right length**, by Opus 5.5.
  - **"Subproject" everywhere in the list**, for every kind: its menus,
    its row tooltips, its questions and boxes ("Drop subproject and its
    content…", "Turn main manuscript into a subproject…", "Subproject
    Description"), Review ▸ "Critique Subproject" and the continuity
    entries, and the Critique's own words. Never "Season" or "Series" in
    the list. Your names are kept ("Novella 1" stays "Novella 1");
    "chapter" still follows the kind ("episodes" in a podcast).
  - **＋ New subproject…** asks **Kind** first, then the name, which
    follows the kind ("Podcast 1") until you type your own; one violet
    **Create** button. In a project not saved yet the kind is greyed with
    a line saying why.
  - **The right length.** A podcast subproject in a novel is measured as
    a podcast (its line on Publish ▸ Publishing is in minutes), not as a
    novella; its title page says "A Podcast by …". A novella is as before.
  - Nothing stored changes: critique history keeps its labels ("across
    novellas"); only the words shown change. Not done: a question the kind
    filter relabels as it opens may still say "season tree" in a podcast,
    as before. One question: J.2 (c).
- **Round 170** (11 December): **J.1 built: the project as the title,
  its subprojects under it**, by Opus 5.5 (phase J begins).
  - **The card at the top of the list is the project's title**, in both
    themes: PROJECT, the project's name, its size ("3 subprojects · 309
    words · 1 min" on the hybrid sample), and the links **Characters ·
    World · Timeline · Encyclopedia**. A click on the card goes to Story
    ▸ World the first time, then to whichever of World and Characters you
    used last; there the card is drawn as chosen. Right-click: New
    subproject…, and the project checks when there are novellas.
  - **Each row shows its kind** (NOVEL, PODCAST, VIDEO SERIES) only when
    the project mixes kinds. The open subproject's row has a thin violet
    bar. The last row reads "＋ New subproject…" whatever is open.
  - **Narrow:** names shorten first, then a row's kind goes (it is still
    in the tooltip); the links wrap, and under 200 px become one button,
    Project ▾.
  - **Nothing stored.** A Novel saved before opens and saves unchanged.
    Four made-up projects saved with the code from before phase J (commit
    9896d59 plus the uncommitted work) are in
    `tests/fixtures/before_phase_j/` for every later J piece's test.
  - Write's count is unchanged (12). Not done: nothing the brief asked
    for was left out.
- **Round 169** (11 December): **A.59 built: a conversation before a
  passage is revised**, by Opus 5.5.
  - **Revise and Suggestions ask first.** With a passage in hand and a
    Critique model set, "revise this" or "suggest changes to this" now
    brings "The model's read: …" (when it sees a fault) and one question,
    with **Write the versions · Not now**. Your answers go into the
    versions, in your words. "just do it" or **Write the versions**
    writes them at once. "rephrase this" is as before: no talk.
  - **The editor may say the passage is fine, or that the problem is
    elsewhere.** It is shown as "The model's reading: …" and you are
    asked; nothing is done on its say.
  - **"Help me with this"** brings the change it would make, described,
    with **Use it · Not this**.
  - **An answer that names another paragraph** ("the problem is the
    paragraph before") stays with the talk; it is not taken as a new
    passage.
  - **With no Critique model**, the versions at once, as before.
  - **Measured** on five made-up passages, each with a planted fault:
    neither Gemma 4 nor the server's model said "leave it as it is" of
    any. The server gave a read of all five, Gemma of two. 4 to 5
    seconds a step.
  - Not done: the talk is not told which beat of the plan the passage
    belongs to (the app has no way to tell); it is given the chapter's
    whole plan.
  - One question added to section 3: A.59 (a).
- **Round 168** (11 December): **A.58 built: a conversation before the
  chapter is revised**, by Opus 5.5 ("build as far as you can").
  - **The notes one at a time.** With a Critique model set, "go over the
    critique with me" now talks through the critique's notes one by one,
    major first: the note, "The model's read: …" (whether the note holds
    against the people's pages, the world, your decisions, the voice and
    the genre), then one question. Your answer is read as taken, your own
    version of the change, not this one, left for you, or not decided
    yet. On a major note you turn down, the editor may push back once;
    your next answer stands. "Help me with this one" brings its own
    version with **Use it · Not this**.
  - **The old words still work, first:** "do all the major ones", "skip
    the rest", "go on" / "revise it", "also …", "leave it for me", and
    "next" (the note stays open).
  - **The revision is given what you said** for each note, in your
    words, and what was settled. Nothing new is stored: a session from
    before opens and saves byte for byte.
  - **With no Critique model** (or a reply the app cannot read), the
    rounds of before.
  - **Measured** on five made-up notes and eight scripted replies: the
    server's model read 8 of 8 answers right, Gemma 4 7 of 8 (it asked
    another question where it should have taken your own version);
    neither read a "no" as "yes". 3 to 4 seconds a step.
  - One question added to section 3: A.58 (a).
- **Round 167, two more answers** (11 December): X (e), "the new file
  is fine": your marks on what was found are kept beside the project.
  T (q), "Look over replies should open from chat": it opens from a
  link in the chat panel that shows how many wait, and only there; the
  Settings button and the line in the chat every fortnight were taken
  out of T.1c. And **These were all fine**, at half weight: "fine".
  T (q) is fully answered. No app code changed.
- **Round 167, your answers** (11 December): X (j) and T (o) taken as
  recommended, and: "We should avoid in our tuning and collection attempts from inundating users with prompts regarding the quality of output. we could do it in bulk and pick and choose appropriate responses."
  - **So the app asks seldom.** Every question about a reply's
    quality, in any feature, passes one gate: one a day in all, none
    early in a session, quiet for a week after **Not now**, and for a
    month after three in a row go unanswered.
  - **And mostly in bulk.** A new piece, T.1c: replies that would
    teach most are noted quietly (never their text), and you open
    **Look over replies** when you choose, ten at a time, answering
    the ones you want to. **These were all fine** covers the rest in
    one click. Interview answers join the same box later (T.6).
  - **Made ready to build:** T.1b's limits and tests rewritten to
    match; T.6 and T.5 point at the gate and the box.
  - **A second reader checked the eighteen newest briefs against the
    code** and found sixteen things a build session would have had to
    guess at; all are mended in the briefs (each says so under *What
    has changed*). The ones that change what you will see: your marks
    on what was found are made in one place, the chat's Preview, not
    in the world and passage screens, which show nothing of what they
    send today; what the search found is not shown in Look over
    replies, since it is not kept; the chat has no "write it again"
    or Copy to learn from, so those two quiet signals were dropped;
    the app never downloads a model for search by meaning itself.
  - One question added: T (q). T (l) is answered.
- **Round 167, your question** (11 December): "would RL help with
  character inteviews and voice?" and "we should also help ensure that
  the prompts help generate the appropriate personaltiy/voice/etc."
  - **The answer: yes, for part of it.** A model's settings shape the
    habits a voice is measured by, the best settings differ from voice
    to voice, and how close a reply came can be measured every time
    with no model. So the controller can learn settings by voice.
    Settings cannot supply a personality the prompt did not carry, so
    the prompt comes first.
  - **Two pieces added.** X.13b: a measure of "does this sound like
    them", and one voice block for every prompt that asks for a
    character's voice. T.6: the voice as part of the controller's
    goal, after T.5.
  - **Found while reading the interview:** it shows a character lines
    from every chapter, whatever point in the story you chose, so
    later events and a later manner can leak into an early interview.
    X.13b mends it.
  - Two questions added to section 3: X (j) and T (o).
- **Round 167** (11 December): **the right context, planned (phase X).**
  You asked to "look at the prompts for each task and make sure the
  ruls, prompts, and context are appropriate for the tasks, that our
  RAG finds the best context, and that the context leaves enough room
  for input and output tokes in the models the user configures for a
  task … lets ensure we can tune the RAG retrieval based on user
  feedback." No app code changed; no model was run.
  - **Every prompt was read:** the 82 files that send a model a
    request. What was found is in
    [right_context.md](right_context.md), each finding with its place
    in the code; twelve were checked a second time by hand.
  - **The search:** it is by words only (the part that compares by
    meaning was never connected). When the model searches your project
    without naming a category it looks under a name nothing carries,
    so it never finds chapter text, factions, places or plot events.
    The reference library finds nothing for a question written as a
    sentence. Six screens build a whole new index each time they open.
    Nothing records what was found for a reply.
  - **Room:** 17 of the 82 files shape their request to the model; the
    rest lean on the last guard. There are 102 fixed reply sizes and
    about 100 fixed cuts. Some cuts give wrong results: the critique
    reports are told "under 700 words" and allowed 900 tokens, so
    their last section is cut; Loose threads drops every setup and
    payoff line on a long book; Open promises reads only the start of
    each earlier part; a long scene's end is never adapted.
  - **Prompts:** the beat prompt assumes fiction for every kind of
    writing; "novel" and "chapter" are written into most system
    prompts; some rules contradict their task or are said three times;
    the chat's Write prompt is 2,578 words for every size of model; a
    code comment is sent to the model in one prompt.
  - **The plan:** fourteen pieces, X.1 to X.14. A sweep that proves
    every request fits models of six sizes; a test set that gives the
    search a score; the reply sized first; one way in to the search;
    your word on what was found (**Useful**, **Not for this**,
    **Something missing? Find it…**), acting at once in that project
    and, once you turn it on, correcting the order everywhere.
  - **Questions:** nine (X (a) to X (i)), at the end of section 3. X (e) is to be
    answered before X.5: it adds a file beside a project.
- **Round 166, the plan made ready to build** (11 December), at your
  word: "please include the function approximation function, a bayesian
  linear model on structured featurs, in the plan. please ensure the
  existing plan is ready for building". No app code changed.
  - **The model is its own piece now, T.2b,** between the environment
    and the offline runs, with its features and formulas written out
    in [sampling_controller.md](sampling_controller.md), *The per-reply
    model, exactly*. Each setting is coded against today's, so with no
    data it chooses today's settings, and it uses another only when
    that beats today at the low end of its interval.
  - **The T briefs were rewritten where they disagreed** with your
    later answers, so each now reads straight through: T.1 (the chat
    captured first; the log behind your tick), T.3 (the chat first;
    T.2b's model; trees only as a comparison), T.4 (a linear method
    first; built last; it wires its own part of the app), T.5 (the
    master tick, the app learning from answers, trying on chat replies
    only with the questions tick on).
  - **Build order for phase T:** T.1, T.1b, T.2, T.2b, T.3, T.5, T.4.
    T.5 comes before T.4 because the chat is one decision a reply.
  - **Checked:** every file a J or T brief tells a session to read
    exists; every file it does not find is one that brief creates;
    every link in the README, the checklist and the two designs
    resolves; the two lists of pieces (README and section 5) agree.
  - **Not checked, and said so in the briefs:** Gymnasium is not
    installed here, so its interface is to be read from its own
    documentation by T.2; whether the box acts on `min_p` and the
    repetition penalty is T.1's first step.
- **Round 166, your answers** (11 December): "chat output is the
  priority of this feature. can we also make sure we include feedback
  questions in the chat if enabled. users should be able to enable or
  disable the RL process". No app code changed.
  - **Chat first:** the chat's reply is now the first task logged,
    learned, put in shadow and turned on; the T briefs each say so.
  - **A new piece, T.1b,** right after T.1: two ticks beside the
    data-collection ticks, both off until you tick them (**Tune the
    model's settings from my use**, which turns the whole process on or
    off, with **Delete what was learned…**; and **Ask me about replies
    in the chat**); and a quiet line under some chat replies, "How was
    this reply? Good · Flat · Rambling · Repeats itself · Off the point
    · Not now", at most one reply in four and six a day. Not answering
    is never counted against a reply.
  - **You asked which function approximation method is best here.** A
    Bayesian linear model on structured features, for the reasons in
    [sampling_controller.md](sampling_controller.md), *Which function
    approximator*: it learns each setting's effect from every reply
    that used it, says how sure it is, updates from one answer with one
    small calculation inside the app, and needs nothing but NumPy.
    Boosted trees are kept as an offline comparison; a neural network
    only for settings moved within a reply, and only if it beats the
    linear one.
  - **Four more questions** (T (j) to (m)) and one changed (T (d)) in
    section 3.
- **Round 166** (11 December): **settings tuned as it writes, planned
  (phase T).** No app code changed and no test was run. You asked for a
  reinforcement-learning controller that tunes temperature, top_p, min_p
  and the repetition penalty for the Qwen model while it writes, since
  there is not yet enough data to fine-tune on.
  - **What I checked on the box** (three small invented requests, one at
    a time, on `fast`): it returns the probability of each token it
    wrote, and its timings, with every reply. It refuses the top-five
    list for anything longer than one token, so **true entropy is not
    available there; the gauge is surprisal**, whose average estimates
    it. A reply begun for it was **not carried on** (it started the
    sentence again), so **on the box a setting cannot change part-way
    through a reply today**: there the controller chooses once a reply.
    On this computer (MLX) it can change every segment and the entropy
    is exact. `min_p` and the repetition penalty were accepted; whether
    they act is T.1's first job.
  - **The design** is [sampling_controller.md](sampling_controller.md):
    the environment and its four engines; about 60 gauges; the action
    (a level for each setting, moved one level a segment); the reward
    (your existing checks at the end, your own answer when it comes,
    and shaping that cannot be farmed); what stops loops, a policy stuck
    on one setting, and settings swinging back and forth; and five
    stages from logging to on, each with a gate.
  - **Five pieces, T.1 to T.5** (section 5), a brief each
    (`pieces/246-…` to `pieces/250-…`), README decision 35. They do not
    depend on phase J.
  - **What to expect.** A.40 already tried one fixed set of sampling
    settings and it did not win. A controller may not either. T.3 ends
    with a plain answer, from about 7 hours of runs a model on invented
    prompts, and is the place to stop if the answer is no.
  - **Kept safe:** exploring runs only on invented prompts; the app's
    log holds numbers and no text; with the controller off, or for any
    task whose answer is parsed, the request is byte for byte today's;
    in the app it only watches (shadow) until you turn each task on.
  - **Seven questions** are at the end of section 3 under phase T.
- **Round 165** (10 December): **one project, its subprojects, planned
  (phase J).** No code changed and no test was run. You asked to
  organise the app around the project in the left sidebar, with
  subprojects of any kind under it, the screens following the one you
  click, the world, characters and encyclopedia shared, and a way to
  bring in plots, writing and information from the other subprojects;
  with backwards compatibility, nothing overwritten and the style kept.
  - **What I found first.** Most of the machinery is there: novellas are
    stored as subprojects, each can already have a kind of its own
    (G.1), and one tree lists them at the left of every screen. What is
    missing: the project as the title; the word "novella" written into
    about 45 texts; Publish not following a switch; every subproject
    measured as a novella; one plot for the whole project; nothing
    shown beside; a model told nothing of the other subprojects; no way
    to bring in another project file.
  - **Your eight answers** are at the top of
    [subprojects.md](subprojects.md), the design every J session reads:
    the open project in the sidebar; the project as the title layer; a
    plot for each subproject; a plot brought in as a link that follows
    its owner, whole or in parts, never a copy; the World's timeline
    tying them together, optional; shown beside, read-only; a model
    reads the linked ones, others a tick away; one level with groups;
    another project file added as a copy.
  - **Fourteen pieces, J.1 to J.14, in four parts** (section 5), a brief
    each (`pieces/232-…` to `pieces/245-…`), README decision 34.
  - **How your work is kept safe.** Nothing stored is renamed and the
    project file's format does not change. A plot of its own is kept in
    a new file beside the project, and the project file goes on holding
    the first subproject's plot, so an older version of the app still
    opens the project. A novella you have today keeps sharing the plot
    it shares until you choose otherwise. A link copies nothing and
    removing it deletes nothing. Another project is read from a copy,
    and its own file is never opened for writing. J.5, J.12 and J.13
    touch stored data: take a checkpoint and run the safety check
    before trying them.
  - **Twenty-eight questions** are at the end of section 3, each with a
    recommendation; the briefs are written to the recommendations, so
    building can start before you answer. The first, **J (a)**, is the
    one to read now: it is how I read "title layer".
  - **Order.** A.58 and A.59 are still unticked above phase J, so "do
    the next piece" would start A.58. Say "Do J.1" to start this phase.
- **9 Dec: the revision chat says why it made each change** (your
  request), by Opus 5.5. When you ask the chat to revise or rephrase a
  passage, the model is now asked to end each version with a line "WHY:"
  saying what it changed and why (which of your words or which note
  each change answers). The app takes that line off the version before
  it is checked or put in your text, and the chat shows it under the
  version's title: "*The model's reason:* Cut “quickly” and “happily”,
  as you asked." A version that came with no reason still comes, marked
  "*The model gave no reason for this one; weigh the changes below.*"
  Revising the whole chapter is unchanged (its prompt is not asked why).
  New `src/ai/change_reason.py` (`split`, the two asks); `revise_engine`
  (`Engine.explain`, `Version.reason`, `_reason`), `passage_work`
  (`Version.reason`), `passage_changes` (`_reason_html`);
  `scripts/measure_passage.py` counts the reasons. 20 new tests in
  `tests/test_change_reason.py`, 1 in `tests/test_passage_changes.py`.
  Measured 9 Dec on the made-up chapter (Stevenson's, public domain),
  ten passages, rephrase and revise. The server's model: a reason with
  all 43 versions offered (25 rephrasings, 18 revisions), none left in
  a version's text; versions offered per passage as on 5 Dec (2.5 and
  1.8, then 2.4 and 1.9); a request about 3 seconds longer (8.9 and 8.5
  s). Its reasons name the change ("I cut “very,” “quickly,” … as the
  note asked, keeping the sentence order"). Gemma 4: a reason with all
  39, but in the first run 2 rephrasings carried a WHY line in their
  text, because Gemma garbled a heading ("=== VERSION �2 ===") and two
  versions came as one. That was possible before today too (two
  versions shown as one); now a broken heading is still read as one, and
  a WHY line with more text after it ends a version. Run again: 24 of
  24 with a reason, none left in. Gemma's reasons are vaguer ("tightened
  the phrasing to match the writer's average sentence length"). The
  figures: `tier_runs/2026-12-09-passage-why-box.json`,
  `-passage-why-gemma-1.json` and `-passage-why-gemma-2.json`.
- **9 Dec fix: the revision chat's lines read as sentences** (your
  report), by Opus 5.5. "One revision of your selection (the model's;
  nothing is changed until you choose). I left out 2 versions: it was
  the passage unchanged; it was the passage unchanged." now reads "Here
  is one revision of your selection, written by the model. Nothing
  changes until you choose. I left out two versions: both were the
  passage unchanged." A reason given for several versions is said once
  with their number ("two were …, and one switches to past tense"), the
  verb agrees ("all three retell …"), a reason that is a whole sentence
  is framed ("it failed a check (…)"), and past three reasons the rest
  are counted ("and two for other reasons"). New `src/ui/left_out_words.py`
  (`left_out_line`, `lead_line`), a call line in `passage_changes.py`;
  10 new tests in `tests/test_left_out_words.py`.
- **9 Dec fix: the revision chat refused every version** (your report),
  by Opus 5.5. "No version of your selection to offer: every version
  failed a check (retells “I put in a work order.”, which comes before
  the passage)". The check for a rewrite that tells again what came just
  before counted shared words; a line as short as "I put in a work
  order." has only three ("put", "work", "order"), so any version that
  mentioned the work order again matched it fully and was turned down.
  Now a line with fewer than four such words is not one a version can
  retell on its own (it still counts joined with the sentence beside
  it), and the note quotes the line once, not ““like this””. A real
  retelling of a longer sentence is still caught. Three new tests in
  `tests/test_rewrite_quality.py`.
- **Round 164, your answers** (8 December), by Opus 5.5:
  - **New draft** now asks **Start a new draft · Wipe it**. A new draft is
    its own draft (📄 Chapter ▾ ▸ View drafts… has both); Wipe writes over
    the one there (**Undo all** brings it back). **Redo it** writes over
    the draft in use, with a copy of it saved among the drafts first.
  - **Found and fixed: a draft could be lost.** Since A.54, "start fresh"
    saved your text as a draft that then became the one in use, so the
    next save wrote the new draft into it; in a chapter with no drafts
    before, your old text was gone after saving. It happened only when
    the chapter was not open in the editor (the chat writing into another
    chapter). Now your text is always its own draft, and the save also
    writes any draft that has no file yet. A test saves, opens the
    project again and finds the old draft.
  - **A chapter with no beats** is planned in the chat at once ("we'll
    plan it here first"); once the outline is agreed, its beats go in the
    Planner and the writing starts, beat by beat, with any pieces kept.
  - **✍ Write a draft** moved to the Review tab, right after 🔍 Analyze ▾.
- **Round 164** (8 December): **A.61 built: a draft button, and a draft
  already there**, by Opus 5.5, as you asked. Tests written first.
  - **✍ Write a draft** is on Write's **Draft** tab, before 📄 Chapter ▾.
    It opens the chat, puts "Write a draft of chapter 7." in it as yours,
    and starts the same talk as typing it.
  - **When the chapter has a draft** (from the button or typed): "Chapter
    7 already has a draft (2,340 words). What would you like to do?"
    **Revise it · Redo it · New draft · Write after it**. You can type
    them too.
  - **Redo it** asks for the pieces to keep: highlight one and say "keep
    this", or name it ("keep the first paragraph", "… in beat 3"); then
    **That's all** or **Keep nothing**. Each piece goes into the new
    draft word for word: the code puts your words in, not the model.
  - **New draft** writes a fresh one. Both save the draft there first,
    under 📄 Chapter ▾ ▸ View drafts.
  - **Revise it** tells you to highlight the passage or name it; the next
    one you highlight or name is revised (the chat's Revise, without
    asking which kind of work). "revise the chapter" revises it from its
    critique.
  - Also understood now: "redo the draft of chapter 7", "rewrite this
    chapter", "write a new draft", "write a draft".
- **Round 163** (7 December): **A.60 built: the beat talk knows the
  story and critiques the beat**, by Opus 5.5, as you asked. Tests
  written first. The revision half of your request is added to A.58 and
  A.59's briefs, still to build.
  - **What the talk knows** before each beat: the chapter's plan, the
    people's pages, the places, how the chapter before ends, the story so
    far, your decisions, the voice, the world entries the beat names, how
    the chapter written so far ends, and the genre card (as the Critique
    reads it) when the project has one. About 5,300 characters on a mid
    model; less on a small one, more on a large.
  - **The model's read** comes before the first question: "The model's
    read: This beat repeats the end of the chapter before…". Answer it to
    change the beat, delete it ("you're right, cut it": **Delete it · Keep
    it**), or write it as it is.
  - **"Help me develop this beat"** (or "what could happen here?", "any
    ideas?"): "The model suggests for beat 5: …", a plan, not prose, with
    **Use it · Not this**. **Use it** puts it in the Planner and offers a
    new length if it moves; either way the talk goes on.
  - Measured on a made-up chapter with two planted faults (a beat that
    repeats the chapter before; the sober captain drunk), read by hand:
    with the story the server's `critic` named 2, 1 and 2 of the 2 over
    three runs and Gemma 4 named 1 (the repeat; it missed the captain's
    page); with the beat titles only, 0 or 1. Gemma named none until the
    prompt listed what to check against. About 4.5 seconds a step.
- **Round 162** (7 December): **A.57 built: a conversation before each
  beat**, by Opus 5.5, as you asked; A.58 (the chapter's revision) and
  A.59 (a passage) are planned, with briefs, to use the same talk.
  - **Before each beat** the Plot model now talks with you, one question
    at a time, with the whole conversation in hand: critical where it
    helps ("What changes in him by the end of this beat that the first
    three beats have not already shown?"). Your answer brings the next
    question, a change to the beat in the Planner (if your answer
    changes what happens), or the beat itself: "Writing beat 2: …what
    was settled." It writes when it has what it needs, after at most
    four questions on a mid model (two small, six large), or when you
    say "write it" or press **Write it**.
  - Measured with a scripted writer (made-up replies, not yours): Gemma
    4 and the server's `critic` each gave 8 questions and caught both
    replies that changed the event; Gemma read no change where there was
    none, the server one in six. About 3 to 4 seconds a question.
  - Your words "same with our editing and revision work via chat": the
    chapter's revision (A.58) and a passage's (A.59) work differently
    today, so each has its own brief to build next.
- **Round 161** (7 December): **A.56 built: a beat reshaped while it
  is thought through**, by Opus 5.5, as you asked. Tests written first.
  - **Typed**, while a beat is asked about: "delete this beat" (or
    "drop beat 5"; asked first: **Delete it · Keep it**), "rename this
    beat to …", "change this beat to: …".
  - **Any other answer** is read by the Plot model: only an answer, a
    small change to the plan (who, where, what is said, how it ends), a
    different event (a new title), or a deletion (asked first). A change
    goes in the Planner, the chat says "(as the model read your
    answer)", and the beat is written with your answer.
  - **A new length** after a deletion or a new event: **Make it about
    1,800 words · Keep about 2,400 words**, or type one.
  - **The Planner's outline** keeps in step: a deleted beat's card goes,
    a renamed one shows once (it used to show twice when the chat
    renamed a beat).
  - Measured with 12 made-up replies (not yours): Gemma 4 and the
    server's `critic` each read 12 of 12 right, and neither changed the
    plan for a reply that was only an answer. Gemma twice left the change
    out when it rewrote a beat's description; then the plan keeps its
    description and adds your words as a "Change:" line.
- **6 Dec, your second report: "given the chapter outline, please
  write the chapter" wrote into the chat.** Only "Given the outline…"
  had been taught; "the chapter outline" was not read as a request to
  write, so the general chat answered it, in the chat. Now "the chapter
  outline / plan / beats", "the chapter's outline", "the outline for
  this chapter", "according to the outline" and "…please write it"
  after such an opening all offer the beat-by-beat writing. Words no
  route knows still go to the general chat (question in section 3).
- **6 Dec, your report: after beat 1 the beats never wrote, and the
  answers drew passage notes.** The chat sent your answer to the
  passage route (the passage you mean) before the drafting chat. An
  answer that describes people or a place read to it as a passage: with
  the chapter empty it only said "I could not tell which passage you
  mean", so beat 1 wrote; once beat 1 was in, it took a paragraph to work
  on, or asked which one and kept your answer, so beat 2 never had it.
  Now, while a chapter is being written beat by beat in that chat, your
  answer (or a length, "stop", "go on") goes to the beat first; anything
  else goes where it did. Brief 225's Review notes have the detail.
- **Round 160** (6 December): **A.55 built: each beat asked about, a
  length offered, and the joins**, by Opus 5.5, from your answers to
  A.54 (a) to (e). The tests were written first.
  - **The offer** now recommends a length from your other chapters:
    **Write about 2,400 words · Another length · Talk it through first ·
    Not now**, or type your own ("3000", "about 4k words").
  - **Before each beat** the chat asks one or two questions about what
    the plan leaves open (the Plot model's, or set ones without it).
    Type an answer, or **Write it**, or **Write the rest without
    asking**. One version a beat.
  - **Endings**: each beat is told to begin where the last left off and
    end where its moment ends, the last beat ending the chapter; an
    opening that repeats the last line is dropped, and an ending that
    sums up ("And so, he knew…") is written again or cut.
  - **"improve the transitions"** after a chapter written this way
    rewrites where each two beats meet, keeping every name and line of
    dialogue; **Undo the transitions**.
  - Measured on the made-up chapter 7 (not your text): Gemma 4 wrote
    2,436 words and the server's `critic` 2,660, against 2,400
    recommended; every beat ended on a whole sentence, none summed up,
    your made-up answers showed in their beats (2 of 2 on each), and
    all 3 joins were smoothed with nothing lost on both. Gemma took 2
    minutes 19 seconds, the server 4 minutes 4 seconds.
  - No new question in section 3; A.54 (c) (the drafting session's own
    requests) is still open.
- **Round 159** (6 December): **A.54 built: a chapter written beat by
  beat, into the chapter**, by Opus 5.5, as you asked. Your "Given the
  outline please write the chapter." was not read as a request to write
  the chapter, so the general chat wrote it into the chat as one long
  reply, which was cut off twice.
  - **Now** "write the chapter" (and "Given the outline please write
    the chapter.", "Write the full chapter.") for a chapter whose plan
    has beats offers **Write beat by beat · Talk it through first · Not
    now**. Talk it through first is the drafting session you had before.
  - **Long beats** are named first, with why and what each would split
    into: **Split them · Write as they are**. "split beat 3" and "which
    beats are too long?" work any time.
  - **Each beat is one request**, in the plan's order, given the
    outline, the chapter summaries, the plot, the people in it, the
    world's and the encyclopedia's entries it names, how the chapter
    before ends and the last words of the beat before. **Each goes into
    the chapter as it is done**; the chat says one line a beat. "stop"
    and "go on" work; **Undo all** at the end.
  - **The pop-up**: at three fifths of the model's room the chat offers
    **Compact now · Not now** (it still compacts by itself at three
    quarters).
  - Measured on Gemma 4 with the made-up chapter 7 (four beats; not
    your text): every beat came back whole (690, 551, 988 and 742
    words; 2,971 against 2,950 asked for), none cut short, in 11
    requests and 3 minutes 19 seconds.
  - Five questions are in section 3 (A.54 (a) to (e)).
- **6 Dec, your report: a told plan came into the Planner out of order,
  every beat as rising action.** Your "Lets plan this chapter. …"
  message (A.37's) had three faults.
  - **The order.** The Planner's cards are drawn from the chapter's
    saved outline first, then any beat the outline lacks. A told plan
    replaced the beats but left the old outline, so the old beats came
    back first and the new ones after them. Now **Replace them**
    rewrites the outline from the new beats (and **Undo** puts the old
    one back). The beats are also put in the order of the sentences
    they come from, whatever order the model gives them in.
  - **Every beat rising.** The model was never asked for a stage, and a
    beat with none became "rising", at the same place on the arc. Now
    the model is asked to go through your words sentence by sentence
    and give each beat its stage, with what each stage means. The app
    then makes sure the stages run in order and never go back:
    exposition at most for the opening beat, rising, **one** climax,
    falling, and the last beat the resolution. Where the model gives
    no climax, or two, plain rules choose it: the beat where the
    pressure peaks (an attack, a fall, a reveal), above all one
    followed by "he wakes", "later" or "back at". Each beat's
    **Position on arc** follows the order inside its stage, so the arc
    drawing and **Auto-Order** keep your order. The reply says it: "On
    the arc: Exposition 1 · rising 2 to 6 · climax 7 · falling 8 ·
    resolution 9." The chat's own outline (**Use this outline**) gets
    the same single climax and places in order.
  - **Add to them replaced.** With a chapter that had beats but no
    description, **Add to them** replaced the beats. It adds now.
  - With no model, "He wakes up in Katherines trailer" is now a beat of
    its own instead of the end of the climax's beat.
  - Measured on Gemma 4 with your sample, twice: six beats in your
    order both times, the model's stages already in order (exposition,
    two rising, the mine as the climax, waking as falling, whether to
    trust Katherine as the resolution); the app changed none. It joined
    some events into one beat (the purchase order, the text to
    Katherine). The server was not used: your plan is the project's
    text.
- **Round 158** (6 December): **A.48 to A.53 built and measured**, by
  Opus 5.5. A genre now has a card (eleven of them, in
  `src/data/genre_cards/`): what it promises its reader, what it
  usually owes, its faults, and for each convention a known book that
  broke it, with sources.
  - **On Prose Profile:** under Genre, "Read as Gothic and Romance."
    with **What these expect…**, which shows the cards in the chat.
    Under **Do not write**, **On purpose** (the second **+ Add**, as you
    agreed), for what you break deliberately; it is hidden for kinds
    that read no card.
  - **The critique** gets the card's questions; a note drawn from a
    convention is marked as the model's reading, and a revision acts
    on it only when you name it.
  - **Outlines, ideas and drafts** were given the card too, but are
    **turned off**, as the measurement said: on Gemma 4 the outlines
    came out more alike with the card (0.354 against 0.308) and the
    drafts a little further from your voice (4.749 against 4.583). On
    the server the drafts came much nearer your voice (2.323 against
    4.688). Two questions in section 3 (A.53 (b), (c)).
  - **Said plainly:** the card made no difference to the critique:
    neither model named a planted fault, with it or without. Three
    made-up chapters and one run per model cannot show the spread.
  - The ask about a moment the genre usually owes, after an outline is
    agreed, works by rule and stays on. A worker crash in the
    timeline's test was fixed (a test fault, not the app's).
- **Round 157** (6 December): **A.48 to A.53 planned, nothing built.**
  You asked to bolster the prompts for specific genres in the critique,
  in drafts and in outlines, from literature and scholarship, without
  costing creativity. A survey of the code found that the critique
  knows a genre only as sentence figures and one line, that it reads
  only the first genre of two, and that drafting and outlining are
  not told the genre at all. The plan is six pieces for Opus 5.5
  (briefs 218 to 223, the design in
  [217](pieces/217-A.48-what-a-genre-promises-in-the-prompts.md)): a
  card for each of the eleven genres with its sources; **On purpose**
  on Prose Profile for what you break deliberately; the critique, the
  outline and the draft each given the card in its own way, always as
  questions; and each measured with and without the card, and turned
  off where it does worse. No code was changed and no test or model
  was run for the plan. Seven questions are in section 3, each built
  the recommended way unless you say otherwise. A.49 (a), one more
  button on Prose Profile, you agreed the same day.
- **Round 156** (5 December): **A.41 to A.46 built and measured**, by
  Opus 5.5. The chat now works on a piece of the chapter that is open.
  - **It knows what you mean.** Your selection, a quote, "paragraph 3",
    "the ending", or a description ("the part where…"). It says which
    passage it took, marks it in soft blue and keeps it for your next
    messages. When it is not sure it asks, with up to three places.
    On forty test requests it was never wrong while sure; it asked twice.
  - **Rephrase, revise, or suggest.** Up to three versions, each
    checked before you see it, under the reply with what changed. Or
    suggestions, with nothing changed until you **Try** one.
  - **Into the open draft.** **Use 1** puts the version into the
    chapter in one Undo step, highlighted until you **Accept**, **Put
    back** or **Rewrite…** (under the reply, or on a right-click). No
    new draft and no new button. The chat's own proposed change does
    the same when the chapter is open.
  - **Kept and measured.** With data collection on, what you use and
    don't use is kept as training data. Measured on Gemma 4 and the
    server's model: no version touched words outside its passage.
  - **Found on the way: Gemma 4 ignored every temperature** and wrote
    each request at temperature 0, all through the app. Fixed (section
    3, A.46 (a)). A rephrasing is no longer dropped for its passage's
    own tense.
  - Three new questions are in section 3 (A.46 (a) to (c)); A.45 (b)
    is there from earlier in the round. All four answered the same day.
  - **After your answers:** the temperature fix kept; a revision stops
    asking once two versions give the same words; the publishing tab's
    test crash fixed (a test fault, not the app's); and **A.47 planned
    and built**: when the chat asks which passage you mean, the chat's
    model's pick is listed first, marked "(the model's pick)". On Gemma
    4 it put the right place first in both cases the rules asked about
    (before, the right place was not among the three offered). On the
    server's model it did not at first; asking the model to quote the
    sentence it means, instead of a paragraph's first words, brought it
    from 7 of 10 to **10 of 10** (Gemma too: 10 of 10).
- **Round 155** (5 December): **A.41 to A.46 planned, nothing built.**
  You asked for the chat to work on pieces of a chapter in the
  existing draft: to know what to work on, and to make revisions,
  suggestions and rephrasings. A survey of the code found that the
  chat is never sent what you have selected, that a long chapter's
  middle is left out of what the model reads, that nothing turns "where
  Mara meets Tobin" into a place, and that the chat's one change tool
  makes a whole new AI draft for one sentence. The plan is six pieces
  for Opus 5.5 (briefs 210 to 215, the design in
  [209](pieces/209-A.41-working-on-a-piece-of-a-chapter.md)): finding
  the passage, keeping it in hand, the three kinds of work, the change
  into the open draft with its highlight, the model's tools, and the
  data kept and measured. No code was changed and no test or model
  was run for the plan. Five questions are in section 3, each built
  the recommended way unless you say otherwise.
- **Round 154** (4 December): **A.27 to A.36 and A.40 built and
  measured**, by Opus 5.5.
  - **A chapter revised from its critique.** **Revise from this
    critique…** on Revise ▸ Critique (one more button, as you agreed),
    or "go over the critique with me" in the chat: the notes a few at a
    time, what is about to change, then **Revise it**. The revision is
    a new AI draft beside your main one (your answer of 4 Dec), every
    change highlighted, decided one at a time; **Make it the main
    draft** keeps the old one, which you may delete. The chat's model
    can read the notes and propose a change, asked under the reply and
    only into the AI draft. Decided changes are kept as training data
    while collection is on.
  - **Measured** on the made-up chapter with eight planted faults, on
    Gemma 4 and the server's model. The paragraph alone is the right
    passage. A check failed revisions that did what a note about a
    whole paragraph asked; corrected, then run again on the server:
    changes outside a note 44% → 8%. The whole chapter did not move
    away from its writer in either model's A.32 run. The whole path
    first seemed to move it on Gemma (2.83 → 3.56); on 5 Dec that
    proved to be the measure, not the model (see below). A model's
    critique finds about half the planted faults.
  - **A.40, the way to draft.** "Continue" (your last pages given to
    carry on) won clearly on the server; nothing beat the noise on
    Gemma, on the made-up chapter or on your chapters 3 and 7 (local
    only). Both are the mid tier, so nothing changed: section 3 asks.
  - **Two slips of mine.** Tests ran twice while the server was
    drafting for A.40 (the rule is never alongside the tests). The tests
    use fake models and the server's figures are whole, but it should
    not have happened; the second time a wrong check that the run had
    ended let the tests start.
  - **5 Dec, the optional items.** (1) The revision prompts corrected
    once (no stock gestures such as a sigh or a cough; cut the
    writer's words before adding any), and the whole path run again on
    Gemma and the server. Neither moves the voice (0.55 → 0.545 and
    0.55 → 0.552; the noise is 0.14). The earlier "Gemma moved it away"
    was the voice measure counting each line break of the hard-wrapped
    made-up chapter as a sentence end; the revision report's warning
    now reads a single line break as a space. Your manuscript is not
    hard-wrapped (2 single line breaks in 12 chapters). (2) A.9 (d):
    the reports with and without the house rules, three runs each on
    both models. Neither way wins beyond the spread, so the reports stay
    as they are (section 3). (3) The three tests that failed only in
    parallel. The two Tests-row failures were mine: round 154's
    test_revise_review.py set the app-wide style sheet and never put it
    back, so a later file in the same worker laid the row out with
    buttons of different heights. Found by replaying one worker's order
    and halving it; that file now restores the sheet, and both row
    tests pass after it. The publishing tab's crash (a segmentation
    fault, three times now, always that test) is still not found: it
    did not come back in three replays of a worker's order or with the
    style sheet left set, and it was seen before round 154.
    *5 Dec, the writer: "please fix the publishing tab crash." Fixed in
    round 156: the faulthandler stack (kept from two full runs) put the
    crash on the test's own line that reads the form's labels, right
    after an app-wide flush of deferred deletes. That flush also deleted
    widgets earlier tests on the same worker had left, and Python's
    collector then freed one of them a second time (the kind of crash
    conftest's D.19 note describes). The test now reads the form's
    rows from its own grid and flushes nothing. Not reproduced alone
    in 30 runs or in a 300-round stress, so it cannot be shown fixed by
    a run; it did not come back in the two full runs since.*
  - Not done: twenty revised passages read by hand (section 3, A.32
    (a); you will read them later).
  - **5 Dec, your report: a beat the chat added had no slider.** When
    the chat wrote a beat as "Beat 4: The storm — climax", that whole
    text became the beat's name; its card then showed "Beat 4: The
    storm — climax — rising", matched none of the Planner's events, and
    was drawn without the stage box and the **Position on arc** slider.
    Now a beat the chat adds is named "The storm", and "climax" becomes
    its stage unless the chat gave one. A card whose beat was already
    saved that way matches again, so its slider comes back. Nothing is
    rewritten in the project until you edit that plan. Still as before:
    a beat the Planner has but the outline doesn't yet shows its stage
    after its name ("The ledger — rising") until the plan is next
    edited. That is how those cards have always been drawn.

Tests: 9,059 after round 225, your recommendations (4 new in test_ai_fill_reading.py, 1 in test_studio_follow.py; test_studio_context.py's two tests of the table now set AI fill's entry for the test; test_phase_b_sweep.py's notice test now expects one box). Checked 18 Dec on 4 workers, after every model run was over: 8,939 passed, 120 skipped and none failed in 45 min 59 s; no worker crashed. No screen changed beyond a notice's words, so the harness was not run again. Before: Tests: 9,054 after round 224, B.11 (b) fixed (6 new in test_studio_load.py, 1 in test_phase_b_sweep.py). Checked 17 Dec on 4 workers, no model running: 8,934 passed, 120 skipped and none failed in 1 h 9 min 56 s. No screen changed beyond the status line's words, so the harness was not run again. Before: Tests: 9,047 after round 223, B.11 (11 new in test_phase_b_sweep.py; two tests of test_phase_j_sweep.py mended, test-only: B.10's two flaky ones). Checked 16 Dec on 4 workers, no model running: 8,927 passed, 120 skipped and none failed in 49 min 15 s. The harness: the brief's Studio screens (both orders of tabs, the offer, an own Studio, a sharing one, a linked group, the three boxes, the grouped picker; three new screens) with video_studio, main_tabs and write, then the four kinds' Studios, vs_chapter_deck and vs_text_picker, at the four sizes in both themes: RESULT: no problems; no count rose. Before: Tests: 9,036 after round 222, B.10 (6 new in test_studio_context.py; three of B.9's tests there now start from every use off, since B.10 turned uses on). Checked 16 Dec on 4 workers, after every model run was over: 8,915 passed, 120 skipped and 1 failed in 54 min 50 s. The failure was test_phase_j_sweep.py's test_a_project_from_before_opens_looks_and_saves_as_it_did[novel_plain]: a readiness file's temporary copy (`.Harbour Light.readiness.json.….tmp`, written in the background) was in the folder at the moment the test listed it; a Novel, nothing B.10 touches; it passed when the file ran alone. Run alone, that file has another test fail: test_the_model_wait_line_lets_go_of_a_window_without_a_slot_on_it (a window's destroyed signal still has one receiver), the same with every Studio use off, so not this piece's; it passes alone and passed in the full suite. The harness: video_studio, vs_scene_editor, vs_ai_scenes, vs_slide_editor, hybrid_reads_from, hybrid_studio_own and hybrid_linked_strip at the four sizes in both themes, RESULT: no problems; no count rose. fits_baseline.json unchanged; the search's code not touched. Before: Tests: 9,030 after round 221, B.9 (15 new in test_studio_context.py, with tests/b9_prompts.py and tests/data/b9_studio_before.json; one line of test_prompt_size_by_model.py: the new caller, as it asks). Checked 16 Dec on 4 workers, no model running: 8,910 passed, 120 skipped and none failed in 55 min 17 s. The harness: video_studio, vs_scene_editor, vs_ai_scenes, vs_slide_editor, hybrid_reads_from, hybrid_studio_own and hybrid_linked_strip at the four sizes in both themes, RESULT: no problems (no screen changed). fits_baseline.json unchanged; the search's code not touched. Before: Tests: 9,015 after round 220, B.8 (34 new: 17 in test_studio_links.py, 17 in test_linked_cards_ui.py; no older test changed; no count rose). Checked 16 Dec on 4 workers, no model running: 8,895 passed, 120 skipped and none failed in 64 min 12 s. The harness: hybrid_linked_strip, hybrid_linked_board, hybrid_link_box (new), hybrid_bring_in_box, video_studio, hybrid_studio_own, hybrid_studio_shares, studio_offer, studio_offer_board and vs_chapter_deck at the four sizes in both themes, RESULT: no problems. Before: Tests: 8,981 after round 219, B.7 (40 new: 18 in test_studio_cards.py, 22 in test_bring_in_ui.py; no older test changed; screens_baseline.json: four hybrid video_studio entries 13 → 14 buttons, agreed by decision 39). Checked 16 Dec on 4 workers, no model running: 8,860 passed, 120 skipped and none failed in 50 min 24 s (one test of the piece added after that run; the piece's 40 pass). The harness: hybrid_bring_in_box (new), hybrid_studio_own, hybrid_studio_shares, hybrid_tabs_series, video_studio, studio_offer, studio_offer_board, studio_offer_box and main_tabs at the four sizes in both themes, RESULT: no problems. Before: Tests: 8,941 after round 218, B.6 (19 new in test_studio_series_ui.py; two older tests changed on purpose: test_studio_own_ui.py's line test clicks Not now first, since the offer now takes the line; test_kind_sweep.py's recorded-kinds test names the new "novel_offer" entry). Checked 16 Dec on 4 workers, no model running: 8,820 passed, 120 skipped and 1 failed in 51 min 21 s; the failure was test_kind_sweep.py not yet naming "novel_offer", mended, and that file then passed alone (27 of 27); the full suite was not run again. The harness: studio_offer, studio_offer_board, studio_offer_box (new), video_studio, hybrid_studio_shares, hybrid_studio_own and hybrid_tabs_series at the four sizes in both themes, RESULT: no problems; no count rose. Before: Tests: 8,802 after round 217, B.5 (28 new in test_studio_series.py; no older test changed). Checked 16 Dec on 4 workers, no model running: 8,802 passed, 120 skipped and none failed in 44 min 2 s. The harness: video_studio at the four sizes, RESULT: no problems (no screen changed). Before: Tests: 8,774 after round 216, B.4 (22 new: 13 in test_studio_sources.py, 9 in test_part_choices.py; no older test changed). Checked 16 Dec on 4 workers, no model running: 8,774 passed, 120 skipped and none failed in 44 min 31 s. The harness: hybrid_pull_grouped (new), vs_text_picker, video_studio, hybrid_studio_own, hybrid_studio_shares and write at the four sizes in both themes, RESULT: no problems (the first run found the picker's sentences in a Novel's words with a video series open; mended). Before: Tests: 8,752 after round 215, B.3 (25 new: 12 in test_studio_place.py, 13 in test_studio_own_ui.py; one older test changed on purpose: test_subproject_switch.py's "builds nothing" test compares the same pages, not their order, since in a Video series the Studio's tab now moves second). Checked 16 Dec on 4 workers, no model running: 8,752 passed, 120 skipped and none failed in 50 min 30 s. The harness: four new hybrid screens (hybrid_tabs_series, hybrid_tabs_novel, hybrid_studio_shares, hybrid_studio_own), video_studio, main_tabs, write and four hybrid screens at the four sizes in both themes, RESULT: no problems; no count rose. Before: Tests: 8,727 after round 214, B.2 (18 new: 12 in test_studio_follow.py, 6 in test_subproject_studios.py; two older test files changed on purpose: test_chapter_move_studio.py reads every card of every Studio, since a card now follows its chapter into an own Studio at once; test_phase_j_sweep.py compares chapter backups by their text, which mends B.1 (h)). Checked 16 Dec on 4 workers, no model running: 8,727 passed, 120 skipped and none failed in 51 min 27 s. The harness: video_studio, write and three hybrid screens at the four sizes in both themes, RESULT: no problems. Before: Tests: 8,709 after round 213, B.1 (31 new in test_subproject_studios.py, with the fixtures in tests/fixtures/before_phase_b/; two older tests changed on purpose: test_chapter_move_studio.py reads the project file's merge after a reopen, test_project_add.py leaves studios.json out of its other-files comparison beside plots.json). Checked 16 Dec on 4 workers, no model running: 8,708 passed, 120 skipped and 1 failed in 47 min 34 s; the failure, test_phase_j_sweep.py's byte-for-byte test against the older code, passed alone twice (a chapter backup's name holds the second of its save, and the two saves fell in different seconds; question B.1 (h)). The harness: video_studio, write and three hybrid screens at the four sizes in both themes, RESULT: no problems. Before: Tests: 8,678 after round 212, J.14 (22 new in test_phase_j_sweep.py, with tests/folder_compare.py; no older test changed). Checked 16 Dec on 4 workers, no model running: 8,678 passed, 120 skipped, none failed, in 49 min 11 s (the first run, before the model-wait change, had the gw2 worker crash in test_review_cards.py, whose trace led to that change; its file passed alone, 35). The harness for every screen at the four sizes in both themes: Light RESULT: no problems; Nocturne only the nine narrow chat-head buttons known since round 174 (📌 Keep, 📌 Remember; E.5's), none on a phase J screen, no count above its baseline. Before: Tests: 8,656 after round 211, J.13 (22 new in test_project_add_world.py; one line of test_project_add.py changed: the first page's people line in place of J.12's "not brought" line). Checked 16 Dec on 4 workers, no model running: 8,655 passed, 120 skipped and 1 failed in 27 min 2 s. The one was a worker crash (gw2, a segmentation fault in src/ui/model_wait_notice.py's gone, from test_review_cards.py's _window fixture, test_every_review_entry_has_its_answer), not this piece's: the file passed alone (35), and after this piece's two files in one process (80 passed). The harness for hybrid_add_project, hybrid_add_people (new), write, hybrid_groups and hybrid_write_novel at the four sizes, Light and Nocturne: RESULT: no problems, no count above its baseline. Before: Tests: 8,634 after round 210, J.12 (23 new in test_project_add.py). Checked 16 Dec on 4 workers, no model running: 8,632 passed, 120 skipped and 2 failed in 25 min 55 s. One was this piece's: test_manuscript_kinds.py's test_only_project_kind_reads_the_stored_key (the new module named the manuscripts' kinds key; it now goes through project_kind.set_manuscript_kind; the two files passed, 65). The other was the worker crash (gw2) in test_script_columns.py's test_the_menu_offers_two_columns_and_the_new_cues_for_a_video (the crash of A.53 (e)); its file passed alone. The harness for hybrid_add_project, write, hybrid_groups and hybrid_write_novel at the four sizes, Light and Nocturne: RESULT: no problems, no count above its baseline. Before: Tests: 8,611 after round 209, J.11 (16 new in test_subproject_context_uses.py; one line of test_subproject_context.py changed: the table of uses as measured; test_safe_changes.py's test_a_rounds_results_are_kept_to_the_room now sets the default part size itself). Checked 16 Dec on 4 workers, no model running: 8,607 passed, 120 skipped and 4 failed in 35 min 51 s. Two failures were this piece's, both from running after other tests on the same worker, both mended and proved by running the piece's file between its neighbours (329 passed, 72 skipped): its capture of the prompts left the main window's Nocturne look on the app, which made test_tests_tab.py's fit test measure with it (the capture now puts the look back); and its byte-for-byte test met a Plot AI roster that comes from the project's summary when the window has made one in time (it is set aside on both sides; everything else is still compared byte for byte). The third was test_safe_changes.py's room test: a chat run earlier on the worker (ChatWorker.run) leaves its part size on the thread, and the test assumed the default (passes alone; now sets it). The fourth was the worker crash (gw2) in test_compilation_export.py's test_the_publishing_tab_sets_the_word (the crash of A.53 (e), as in round 206). The harness for Write, Plot, Critique, critique_window and hybrid_reads_preview at the four sizes, Light and Nocturne: RESULT: no problems, no count above its baseline. fits_baseline.json unchanged. Before: Tests: 8,595 after round 208, J.10 (15 new in test_subproject_context.py; test_prompt_size_by_model.py lists the new caller of is_local_llm, as it asks). Checked 16 Dec on 4 workers, no model running: 8,593 passed, 120 skipped and 2 failed in 39 min 19 s. One failure was this piece's: that list, now mended (its file passed, 102). The other was test_review_cards.py's test_every_review_entry_has_its_answer, the same test that crashed a worker in rounds 199 and 201 (A.53 (e)); its file passed alone (35). The harness for the new hybrid_reads_from and hybrid_reads_preview, hybrid_write_novel, hybrid_kind_menu and Write at the four sizes, Light and Nocturne: RESULT: no problems, no count above its baseline. fits_baseline.json unchanged. Before: Tests: 8,580 after round 207, J.9 (14 new in test_beside_window.py; one line of test_plot_links_ui.py changed: Show beside is now live). Checked 16 Dec on 4 workers, no model running: 8,579 passed, 120 skipped and 1 failed in 42 min 43 s. The failure was a worker crash (gw2) in test_script_columns.py's test_the_menu_offers_two_columns_and_the_new_cues_for_a_video (the crash of A.53 (e), which moves between heavy window tests); its file passed alone (17). The harness for beside_part and beside_plot (new), hybrid_plot_linked, Write and Plot at the four sizes, Light and Nocturne: RESULT: no problems, no count above its baseline (Beside measured 2 buttons and 1 section for a part, 1 button for a plot, recorded). Before: Tests: 8,566 after round 206, J.8 (17 new in test_timeline_links.py; no older test changed). Checked 16 Dec on 4 workers, no model running: 8,565 passed, 120 skipped and 1 failed in 50 min 52 s (slower than the last rounds; nothing else was running). The failure was a worker crash (gw2) in test_compilation_export.py's test_the_publishing_tab_sets_the_word (the crash of A.53 (e), which moves between heavy window tests); its file passed alone (27). The harness for Write, Plot, World, Characters, hybrid_groups, hybrid_plot_shares, hybrid_plot_own, hybrid_plot_linked and the new hybrid_timeline, hybrid_timeline_box and hybrid_plot_on_timeline at the four sizes, Light and Nocturne: RESULT: no problems, no count above its baseline (a Novel's World 6 buttons, Plot 7; the hybrid World still 6, as History & Timeline is not its first section). Before: Tests: 8,549 after round 205, J.7 (28 new: 17 in test_plot_links.py, 11 in test_plot_links_ui.py; two tests in test_subproject_plot_ui.py changed: the Give sentence's linked part, and the counts test now holds its QApplication, which alone had aborted). Checked 16 Dec on 4 workers, no model running: 8,548 passed, 120 skipped and 1 failed in 20 min 45 s. The failure was a worker crash (gw2) in test_sources_list.py's test_link_follows_edits_and_goes_quietly_when_its_words_are_deleted (the crash of A.53 (e)); its file passed alone (19). The harness for Write, Plot, hybrid_plot_shares, hybrid_plot_own, hybrid_groups and the new hybrid_plot_linked at the four sizes, Light and Nocturne: RESULT: no problems, no count above its baseline (the hybrid Plot entries now record 8, with Bring in ▸). Before: Tests: 8,521 after round 204, J.6 (21 new in test_subproject_plot_ui.py; test_subproject_switch.py's follower list gains "plot" and "picture_plot"). Checked 15 Dec on 4 workers, no model running: 8,520 passed, 120 skipped and 1 failed in 19 min 24 s. The failure was a worker crash (gw2) in test_subproject_groups.py's test_no_group_no_heading_and_no_file (the crash of A.53 (e), which moves between window tests); its file passed alone (16). The harness for Plot, Write and the new hybrid_plot_shares and hybrid_plot_own at the four sizes, Light and Nocturne: RESULT: no problems, no count above its baseline. Before: Tests: 8,500 after round 202, J.5 (19 new in test_subproject_plots.py; no older test changed). Checked 15 Dec on 4 workers, no model running: 8,499 passed, 120 skipped and 1 failed in 16 min 23 s. The failure was a worker crash (gw2) in test_script_columns.py's test_the_menu_offers_two_columns_and_the_new_cues_for_a_video; its file passed alone (17). No screen changed: the harness for Plot, Write and three hybrid screens at the four sizes: RESULT: no problems. Before: Tests: 8,481 after round 201, X.7b (26 new in test_embedding_models_x7b.py; two older tests in test_retrieval_meaning.py changed, as the row is now always shown). Checked 15 Dec on 4 workers, no model running: 8,480 passed, 120 skipped and 1 failed in 17 min 6 s. The failure was a worker crash in test_review_cards.py's test_every_review_entry_has_its_answer, the same test as in round 199; its file passed alone (35). Nothing X.7b changed is on that screen. The harness for Settings, Settings on Models, Settings on Task Routing, the launcher's Settings and the Local Models Hub at the four sizes, Light and Nocturne: RESULT: no problems, with creativeos_settings buttons 15 → 16 written into the baseline (decision 40). The search's score with meaning Off is 0.802. Before: 8,455 after round 199, X.14 (365 new in test_phase_x.py; no older test changed). Checked 14 Dec on 4 workers, no model running: 8,454 passed, 120 skipped and 1 failed in 14 min 14 s. The failure was a worker crash (gw2) in test_review_cards.py's test_every_review_entry_has_its_answer; its file passed alone (35). The run before it crashed the same way in test_sources_list.py's test_link_follows_edits_and_goes_quietly_when_its_words_are_deleted (alone, 19 passed). That run also failed 28 of X.14's own tests, which measured without the project open; that is mended. So the A.53 (e) crash moves between heavy window tests rather than staying with one. The harness at the four sizes (Light, 517 screens, 2,028 images): RESULT: no problems, no count above its baseline. fits_baseline.json is still empty; the search's score is 0.802. Before: 8,090 after round 198, T.6 (15 new in test_sampling_voice.py; no older test changed). Checked 14 Dec on 4 workers, after every model run was over: 8,089 passed, 120 skipped and 1 failed in 18 min 58 s. The failure was a crash: test_panel_every_screen.py's test_plot_characters_world_and_revise_show_the_whole_panel had its worker stop, the same test as in rounds 186, 196 and 197; its file passed alone (23). Nothing this piece changed is on that screen. The harness at the four sizes (Light, 517 screens, 2,028 images): RESULT: no problems, no count above its baseline; T.6's two screens (interview_question, look_over_interview) are drawn, not counted. The sweep and the search were not touched (fits_baseline.json unchanged). Before: 8,075 after round 197, T.4 (25 new in test_sampling_seq.py; no older test changed). Checked 13 Dec on 4 workers, after every model run was over: 8,074 passed, 120 skipped and 1 failed in 22 min 17 s. The failure was test_panel_every_screen.py's test_plot_characters_world_and_revise_show_the_whole_panel, the same test as in rounds 186 and 196 (only the summary line was kept, so whether its worker crashed again is not known); its file passed alone (23). Nothing this piece changed is on that screen. No screen changed, so the harness was not run. Before: 8,050 after round 196, T.5 (39 new in test_sampling_controller.py; test_sampling_offline.py's gate-reader test now allows the controller and model_setup and checks that neither imports offline or env; conftest.py now resets the controller before and after each test). Checked 13 Dec on 4 workers: 8,049 passed, 120 skipped and 1 failed in 22 min 38 s. The failure was a crash: test_panel_every_screen.py's test_plot_characters_world_and_revise_show_the_whole_panel had its worker stop (the kind of crash in A.53 (e), the same test as in round 186); its file passed alone (23). Nothing this piece changed is on that screen. The harness at the four sizes (Light, 515 screens): RESULT: no problems, no count above its baseline; T.5's three screens (tuned_server_row, tuned_server_off, tuned_models_row) in both themes: no problems. The sweep and the search were not touched (fits_baseline.json unchanged). Before: 8,011 after round 195, T.3 (24 new in test_sampling_offline.py, 10 of them skipped when Gymnasium or scikit-learn is missing; T.2b's size test changed for features version 2). Checked 13 Dec on 4 workers, after every model run was over: all 8,011 passed, 120 skipped, with no crash, in 14 min 2 s. No screen changed, so the harness was not run. Before: 7,987 after round 194, T.2b (26 new in test_sampling_posterior.py, 3 of them skipped when Gymnasium is missing; no older test changed). Checked 12 Dec on 4 workers: all 7,987 passed, 120 skipped, with no crash, in 13 min 10 s (the count rose by 24, not 26, against round 193's figure: other work in the tree between the two runs). No screen changed, so the harness was not run. Before: 7,963 after round 193, T.2 (38 new in test_sampling_env.py, 17 of them skipped when Gymnasium is missing; no older test changed). Checked 12 Dec on 4 workers: all 7,963 passed, 120 skipped, with no crash, in 20 min 30 s. No screen changed, so the harness was not run. Before: 7,925 after round 192, T.1c (31 new in test_look_over.py; no older test changed). Checked 12 Dec on 4 workers: all 7,925 passed, 120 skipped, with no crash, in 19 min 4 s. The harness at the four sizes (Light, 512 screens): RESULT: no problems, no count above its baseline; T.1c's two screens (look_over, look_over_link) in both themes: Light no problems, Nocturne only the chat panel's “📌 Remember” at 150%, there before this piece. Before: 7,894 after round 191, T.1b (33 new in test_reply_feedback.py; no older test changed; conftest.py now keeps T.1b's two ticks in a throwaway store (off) and the question's state in a scratch file, a fresh session per test). Checked 12 Dec on 4 workers: all 7,894 passed, 120 skipped, with no crash, in 21 min 38 s. The harness at the four sizes (Light, 510 screens): RESULT: no problems, no count above its baseline (Settings still 15 buttons); T.1b's three screens in both themes: Light no problems, Nocturne only the chat panel's “📌 Remember” at 150%, there before this piece. Before: 7,861 after round 190, T.1 (37 new in test_sampling_gauges.py; no older test changed; conftest.py now sends the sampling log to a scratch file and keeps it off for every test). Checked 12 Dec on 4 workers: all 7,861 passed, 120 skipped, with no crash, in 12 min 8 s. The harness at the four sizes: RESULT: no problems, no count above its baseline. Before: 7,824 after round 189, X.13b (37 new: 11 in test_voice_fit.py, 26 in test_voice_block.py; test_x13_prompts.py compares X.13's changes with X.13b's switches off; 120 skipped. The full suite ran once on 4 workers in 13 minutes: 7,824 passed, none failed. While working, three UI tests failed once each in parallel runs of a subset and passed alone: test_character_analysis.py's section and arc-link tests and test_passage_capture.py's collection-off test; one cause was found and mended (character_analysis._scan's cache was not keyed by the names), the others not explained). Before: 7,790 after round 188, X.13 (269 new in test_x13_prompts.py; nine older test files follow the change on purpose: tests/fits/tasks.py's small marks for three chat modes and the Plot tab, tests/fits/sweep.py reads a refused request's marks under 8,192, test_chat_fitted.py, test_critique_fitted.py, test_prompt_bank.py, test_every_request_fits.py, test_server_prompts.py, test_request_budget.py and test_drafting_fitted.py, each old assertion kept with its switch off or listed as changed; 117 skipped. The full suite ran once on 4 workers in 19 minutes: 7,786 passed and 4 failed, those four being the last two files, mended and passing since. Earlier, test_one_look.py's one-coloured-button test failed once in a parallel run of a subset and passed alone twice and in the full suite: not explained).
Tests: 7,637 after round 187, X.12 (194 new in test_x12_prompts.py; seven older test files follow the new wording on purpose: tests/fits/tasks.py's marks for the beat, Sharpen, write again and a passage's rephrase; test_drafting_fitted.py's X12_CHANGED; test_genre_draft.py compares with the old way, its stored copy being from before; test_genre_outline.py's podcast prompts in the podcast's words; test_change_reason.py finds the WHY ask last in the request; test_prompt_bank.py's kind line; test_beat_by_beat_talk.py's stand-in model answers Sharpen's own request). Checked 12 Dec on 4 workers: 7,525 passed, 111 skipped and 1 failed in 18 min 45 s. The failure was a crash: test_subproject_groups.py's test_no_group_no_heading_and_no_file had its worker stop (the kind of crash in A.53 (e)); its file passed alone (16). Nothing this piece changed is on that screen. The sweep passes at every size with its baseline still empty; the search's score is unchanged (0.802). No screen changed (the Rephrase window's request is put together differently, its window not), so the harness was not run. Tests: 7,443 after round 186, X.11 (53 new in test_chat_fitted.py, 34 of them the roomy comparison, one a task and case, none skipped: the six tasks changed on purpose skip only the part that changed; older test files changed: test_critique_fitted.py's LEFT_FOR_X11 is empty and the reader pass is among its tasks changed on purpose; tests/fits/tasks.py gives a Large model on 4,096 and 8,192 the shorter wording's marks and names compact_fit.py; tests/fits/chat_stand.py returns the lines the chat shows). Checked 12 Dec on 4 workers: 7,370 passed, 72 skipped and 1 failed in 13 min 10 s. The failure was a crash: test_panel_every_screen.py's test_plot_characters_world_and_revise_show_the_whole_panel had its worker stop with a segmentation fault in model_wait_notice.gone while its window was set up (the kind of crash in A.53 (e)); its file passed alone (23). Nothing this piece changed is on that screen. X.10's three mended tests (the digest, the caller list, the one-kind draft) passed in this run, and test_compilation_export.py's publishing-tab test did not crash. The sweep's baseline went from 191 entries to none (all removed, none added): all 118 tasks pass at every size. The search's score is unchanged (0.802). The harness for the chat screens (assistant, chat_panel, plot, planner, w_world_word, w_flag_chat, beat_window): Light, no problems; Nocturne, one problem that was there before this piece (chat_panel at 1440×900 at 150%: “📌 Remember” 76 px for a 91 px label, also in a run earlier on 12 Dec); no count changed. Tests: 7,390 after round 185, X.10 (224 new in test_critique_fitted.py, 207 of them the roomy comparison, one a task and case, 63 of which skip: the 21 tasks changed on purpose; four older tests changed: test_request_budget.py's critique-report test compares only the instructions, since the prompt now holds the whole chapter; test_every_request_fits.py's digest test now expects the digest's own starting cut to be said; test_prompt_size_by_model.py's list of callers names report_fit.py; test_drafting_fitted.py's LEFT_FOR_X10 is empty; tests/fits/tasks.py names the new files). Checked 12 Dec on 4 workers: 7,316 passed, 69 skipped and 5 failed in 19 min 8 s. Three were real and are mended: the digest and the caller list (the two older tests above) and test_voice_per_format.py's one-kind draft, which found a new "room" key on a model whose limits are not known (the note is now given only when the model's longest reply is below what is asked); their files pass (390 with test_critique_fitted.py, test_submission_package.py and test_runtime_targets.py). Two crashed their worker and pass alone: test_compilation_export.py's test_the_publishing_tab_sets_the_word (the segmentation fault seen since round 154, A.53 (e)) and test_runtime_targets.py's test_the_length_row_sets_pace_and_targets. The full run was not repeated after the mends. The sweep's baseline went from 686 entries to 191 (495 removed, none added); the search's score is unchanged (0.802). Tests: 7,166 after round 184, X.9 (102 new in test_drafting_fitted.py, 87 of them the roomy comparison, one a task and case, 6 of which skip: the two tasks changed on purpose; one older test changed: test_passage_pick.py's "a chapter beyond the model's room is not sent" is now "… is read in pieces", as the brief asks; tests/fits/tasks.py names rephrase_fit.py under the Rephrase window). Checked 12 Dec on 4 workers: all 7,160 passed and 6 skipped, with no crash, in 11 min 12 s (7,064 before: 7,063 and the no-Qt test of the mend after round 183). test_editor_flags.py's test_no_qt_and_any_thread and test_checkers_standalone.py's plain-script test passed. The sweep's baseline went from 808 entries to 686 (122 removed, none added); the search's score is unchanged (0.802). 7,063 after round 183, X.8 (41 new: 30 in test_retrieval_tune.py, 11 in test_sampling_posterior.py; no older test changed; conftest.py now forgets what X.8 learned between tests). Checked 12 Dec on 4 workers: 7,061 passed and 2 failed (7,017 + 41, and 5 more that another session added since round 182), both failing alone too and not from this piece: test_editor_flags.py's test_no_qt_and_any_thread and test_checkers_standalone.py's plain-script test, whose child processes must load no Qt; since the 12 Dec settings fix, `import src` loads PyQt6.QtCore in any child that has WRITINGAID_SCRATCH_SETTINGS set (section 3, X.8 (f)). 12 min 13 s. The search's score is unchanged (0.802) and the sweep is unchanged. 7,017 after round 182, X.7 (22 new in test_retrieval_meaning.py; no older test changed; conftest.py now keeps finding by meaning Off, with its store and the model folder it looks in under a scratch folder, for every test). Checked 12 Dec on 4 workers twice. The first run found a real fault in the new file: its Settings-row tests made their own application and let it go, so on a worker with none left their widgets were deleted and one test crashed its worker (2 failed, 7,015 passed, 11 min 24 s); the file now keeps its application. The second: 7,016 passed; test_compilation_export.py's test_the_publishing_tab_sets_the_word crashed its worker (the segmentation fault seen since round 154, A.53 (e)) and its file passed alone (27); the run took 18 minutes. The search's score with meaning Off is 0.802, the baseline, and the sweep is unchanged. 6,995 after round 181, X.6 (20 new in test_retrieval_rank.py; one older test changed: test_retrieval_way_in.py's critique test checks the chapters' kinds with the new scoring off, since with it on the chapter's eight characters fill the report's places, as its Outcome explains). Checked 12 Dec on 4 workers: all 6,995 passed, with no crash, in 12 min 31 s. The search's score rose from 0.635 to 0.802 and its baseline was written again; the sweep is unchanged. 6,975 after round 180, X.5 (18 new in test_retrieval_marks.py; no older test changed; conftest.py now sends X.5's note and tick to a scratch store for every test). Checked 12 Dec on 4 workers: all 6,975 passed, with no crash, in 10 min 50 s. The search's score is unchanged (0.635) and the sweep is unchanged. 6,957 after round 179, X.4 (37 new in test_retrieval_way_in.py; no older test changed; the search's runners in tests/retrieval/runners.py now search through the one way in, and its baseline was written again with the higher score, 0.635). Checked 12 Dec on 4 workers: all 6,957 passed, with no crash, in 11 min 12 s. The sweep is unchanged (no builder drives a moved search). 6,920 after round 178, X.3 (29 new in test_request_budget.py; four older files changed, each because of what the brief asked: test_server_prompts.py (four tests) and test_reader_eye.py (one) give their large model a known context, since a context not known is now sized by the careful figure; test_genre_draft.py leaves a cut "How the chapter before ends" out of its comparison, since it now keeps its end; test_draft_whole.py's fake keeps the old count of characters ÷ 4, since model_room now counts more carefully). Checked 12 Dec on 4 workers: all 6,920 passed, with no crash, in 9 min 46 s. The sweep's baseline was written again: 162 entries removed, none added. 6,891 after round 177, X.2 (26 new: 18 in test_search_mends.py, 8 in test_retrieval_score.py; no older test changed). Checked 12 Dec on 4 workers: all 6,891 passed, with no crash, in 9 min 50 s. The sweep (`scripts/fits_baseline.py`) was run again too: no difference from its baseline. 6,865 after round 176, X.1 (719 new in test_every_task_fits.py: 708 are the sweep, one per task and context, and they take 54 s on 4 workers; no older test changed). Checked 12 Dec on 4 workers twice. The first run found a real fault in the sweep: it put the readiness scanner's static method back as a plain method, so the 12 tests that ran after it on the same worker failed (11 in test_scorecard.py, 1 in test_spelling_varieties.py). The sweep now puts back exactly what it patched, and a new test checks it. The second run: all 6,865 passed, with no crash, in 11 min 37 s. 6,146 after round 175, Y.1 (32 new in test_dataset_curation.py; 25 went with the code they tested: test_model_drift.py 15, test_preference_optim.py 10; test_training_insights.py lost the regularization and assessment tests; the harness has five windows fewer; six older files follow the new name; the full run passed in full on 4 workers in 10 minutes, and the 1,165 tests of the files whose texts changed during it passed again after). 6,154 after round 174, J.4b (30 new in test_screen_lines.py, 29 written before the code; five older files now expect the two lines: test_fewer_top_level_tabs.py (the nine tabs; its group tests use Revise; it waits for the Critique's background reading before deleting its folder, which it had started to race), test_retire_old_screens.py (the nine), test_people_timeline.py (People read on both lines), test_story_look.py (the breadcrumbs), test_checks_by_kind.py (the hint)). Checked 11 Dec on 4 workers twice. The first run found a real fault: a true story's People renamed the Characters tab only inside the old Story group; fixed (`screen_lines.retitle`). It also had test_review_cards.py's test_every_review_entry_has_its_answer crash its worker; its file passed alone. The second: 6,152 passed; test_book_model_run.py's scorecard test and test_character_interview.py's points test each crashed their worker (A.53 (e)), and the run took 20 minutes, twice the usual. Both files passed alone (37), and with the five changed files and test_screen_lines.py on 4 workers twice (167). 6,123 after round 173, J.4 (29 new: 13 in test_subproject_store.py, 16 in test_subproject_groups.py, written before the code; no older test changed). Checked 11 Dec on 4 workers twice. The first run found a real fault: test_small_changes_s1.py's test_8 expects ▶ Add a video… right after Kind ▸, and Move to group ▸ had been put there; it now sits near the menu's end. The second: 6,122 passed; test_show_less.py's test_the_write_screen_shows_11_buttons_not_24 found 11 buttons, not 12, as once in round 145 (cause not found), and its file passed alone twice (12). 6,094 after round 172, J.3 (8 new in test_subproject_switch.py, written before the code; no older test changed). Checked 11 Dec on 4 workers: 6,093 passed; test_kind_sweep.py's test_a_long_label_marked_as_the_apps_follows_the_kind_and_goes_back failed once (the Prose Profile tab read "Manuscript Analysis", not "Season Analysis"), the same failure as in round 137, cause still not found; its file passed alone (27), and with the kind and phase J files on 4 workers three times running (114). 6,086 after round 171, J.2 (24 new in test_subproject_words.py, written before the code; eight older files now expect "subproject": test_manuscript_tree.py, test_manuscript_kinds.py, test_project_kind.py, test_unreachable_windows_novella_backups.py, test_retire_old_screens.py, test_manuscript_continuity.py, test_project_title.py, and test_compilation_export.py, whose podcast compilation now calls its subprojects "Podcast"). Checked 11 Dec on 4 workers: 6,085 passed; test_compilation_export.py's test_the_publishing_tab_sets_the_word crashed its worker (the segmentation fault seen since round 154, A.53 (e)) and its file passed alone (27). 6,062 after round 170, J.1 (18 new in test_project_title.py, written before the code; test_project_kind.py's three "＋ New novella…" expectations now read "＋ New subproject…", and test_write_frame.py's Light test expects the title card in Light too). Checked 11 Dec on 4 workers: all 6,062 passed, with no crash, in 8 min 20 s. 6,044 after round 169, A.59 (19 new in test_passage_talk.py, written before the code; no older test changed). Checked 11 Dec on 4 workers: all 6,044 passed, with no crash. 6,025 after round 168, A.58 (22 new in test_revise_note_talk.py, written before the code; test_revise_talk.py and test_revise_chat.py unchanged: their stand-in model answers in plain words, so they now run A.33's rounds as the fallback). Checked 11 Dec on 4 workers: all 6,025 passed, with no crash. 6,003 after the 9 Dec reasons (21 new: 20 in test_change_reason.py, written before the code, 1 in test_passage_changes.py). Checked 9 Dec on 4 workers: 6,002 passed; test_character_analysis.py's prompt test crashed its worker, as in every full run since 8 Dec (A.53 (e)). 5,982 after the 9 Dec wording fix (10 new in test_left_out_words.py; test_passage_changes.py's first-line test now expects "Here are three ways to say…"). Checked 9 Dec on 4 workers: 5,981 passed, the same crash. 5,972 after the 9 Dec retelling fix (3 new in test_rewrite_quality.py, written to fail first: the short line before the passage, a real retelling still caught, the note's quotation marks). Checked 9 Dec on 4 workers: 5,971 passed; test_character_analysis.py's prompt test crashed its worker again (the segmentation fault while freeing objects, A.53 (e)), as in every full run since 8 Dec. 5,969 after the 8 Dec answers to A.61 (11 new: in test_draft_choice.py and test_beat_draft.py, for Start a new draft or Wipe it, Write after it, a chapter with no beats planned in the chat first, the button beside Analyze ▾, and the draft saved without writing over the one before). Checked 8 Dec on 4 workers: 5,968 passed; test_character_analysis.py's test_the_character_check_with_a_model_keeps_its_prompt_and_adds_the_scan crashed its worker again, the same segmentation fault while freeing objects, and its file passed alone (15) and with test_draft_choice.py (75). It crashed in all three full runs this round, so it is now the test that most often meets A.53 (e); nothing this round touches it. 5,958 after round 164, A.61 (49 new in test_draft_choice.py, written before the code; test_beat_draft.py's two tests of the old question and test_draft_whole.py's _to_the_draft now answer the new question first). Checked 8 Dec on 4 workers: 5,957 passed; test_character_analysis.py's test_the_character_check_with_a_model_keeps_its_prompt_and_adds_the_scan crashed its worker (a segmentation fault while Python was freeing objects, inside a lambda of src/ui/background.py, as _book() built its project) and its file passed alone (15). It is not the test's own fault: objects another test on that worker left behind were being freed when the crash came, the cause named in section 3, A.53 (e). The run took 15 minutes, twice the usual. 5,909 after round 163, A.60 (27 new in test_beat_talk_story.py, written before the code). Checked 7 Dec on 4 workers: 5,908 passed; test_readers_comments.py's test_cancel_changes_nothing_byte_for_byte failed once and passed alone (its file, 25, and the test five times on its own). Nothing this round touches it; it compares every file in its folder before and after, so something written there while it ran would fail it; what that was is not found. 5,882 after round 162, A.57 (27 new in test_beat_talk.py, written before the code). Checked 7 Dec on 4 workers: 5,881 passed; test_unsourced_claims.py's test_the_editor_draws_a_dotted_line_with_style_off_and_a_link_removes_it crashed its worker (a segmentation fault) and its file passed alone (51). That file flushes every deferred delete in the app, the cause named in section 3, A.53 (e). 5,855 after round 161, A.56 (34 new in test_beat_reshape.py, written before the code). Checked 7 Dec on 4 workers: 5,854 passed; test_pacing_tension.py's test_the_links_say_where_without_a_main_window failed once (it found a main window another test on its worker had left open; its file passed alone, 27). The test now says there is no main window itself; which test leaves the window open is not found. 5,821 after the second 6 Dec fix to A.55 (18 new: 15 phrasings in test_beat_draft.py, 3 in test_beat_by_beat_talk.py). Checked 6 Dec on 4 workers: all passed. 5,803 after the 6 Dec fix to A.55 (10 new in test_beat_by_beat_talk.py: the answers reach the beat, through the window's own order of routes). Checked 6 Dec on 4 workers: 5,802 passed; test_compilation_export.py's test_the_publishing_tab_sets_the_word crashed its worker (a segmentation fault, seen before since round 154; the cause is not found) and its file passed alone (27). 5,793 after round 160, A.55 (35 new: 34 in test_beat_by_beat_talk.py, written before the code, 1 in test_beat_draft.py; test_beat_draft.py's A.54 tests now take the recommended length and Write the rest without asking). Checked 6 Dec on 4 workers: all passed. 5,758 after round 159, A.54 (37 new: 34 in test_beat_draft.py, 3 in test_compact_ask.py; test_draft_chat.py's three sessions that typed "draft chapter 7" now choose Talk it through first). Checked 6 Dec on 4 workers: all passed. 5,721 after the 6 Dec told-plan fix (9 new in test_beat_arc.py; checked 6 Dec on 4 workers, all passed). 5,712 after round 158, A.48 to A.53 (118 new: 51 in test_genre_cards.py, 18 in test_genre_line.py, 15 in test_genre_prompt.py, 19 in test_genre_outline.py, 10 in test_genre_draft.py, 5 in test_genre_measure.py; test_project_kind.py's kind-row test now counts Prose Profile's 2 buttons, as agreed). Checked 6 Dec on 4 workers: all passed. In the three runs before, a worker crashed (a segmentation fault) in test_people_timeline.py and then in test_project_kind.py: both flushed every deferred delete in the app and reached another test's half-gone widget; both now flush only their own widgets, deepest first. When the first crashed, test_manuscript_tree.py's old-row test found 11 buttons, not 12, on the worker that took over; it passed alone and in the later runs. About twenty other test files still flush the whole app the same way (section 3, A.53 (e)). Before: 5,594 after A.47 and the 5 Dec answers (27 new: 25 in test_passage_pick.py, 2 in test_revise_engine.py; test_revise_engine.py's every-version-fails test now counts three requests, not four; test_compilation_export.py's publishing-tab test reads the form's own rows; test_passage_hand.py runs with no chat model). Checked 5 Dec on 4 workers: all passed, as did the run before it (5,569). 5,567 after round 156 (157 new: 28 in test_passage_ref.py, 16 in test_passage_hand.py, 55 in test_passage_work.py, 21 in test_passage_changes.py, 21 in test_passage_tools.py, 13 in test_passage_capture.py, 3 in test_model_layer.py; test_revise_tools.py's documentation test now expects seven tools). Checked 5 Dec on 4 workers: all passed. 5,410 after the 5 Dec slider fix (2 new in test_outline_in_planner.py; checked 5 Dec on 4 workers, all passed). 5,408 after the 5 Dec optional items (1 new in test_revise_engine.py; test_revise_review.py now restores the app's style sheet). Checked 5 Dec on 4 workers: all passed. In the two runs before, test_whose_head.py's six-buttons test failed once (the style sheet, now fixed) and test_compilation_export.py's publishing-tab test crashed its worker once (the cause is not found). 5,407 after round 154 (138 new: 8 in test_faulted_chapter.py, 13 in test_revise_notes.py, 16 in test_revise_changes.py, 17 in test_revise_review.py, 23 in test_revise_engine.py, 13 in test_revise_talk.py, 13 in test_revise_chat.py, 16 in test_revise_tools.py, 10 in test_revise_capture.py, 9 in test_draft_way.py; test_revise_changes.py's cut and insert test now expects the space before the sentence to go with it). Checked 4 Dec on 4 workers: 5,404 passed and 3 failed, all three passing alone: test_compilation_export.py's test_the_publishing_tab_sets_the_word crashed its worker (a segmentation fault, seen once before this round); test_whose_head.py's six-buttons test and test_hook_opening.py's row test found the row's buttons not on one line (tops 2, 4 and 5 px) under load. Nothing this round touched those screens; the cause is not found. 5,269 after round 153. Before: 5,211 after the 4 Dec subproject mend (2 new in test_plan_changes_subproject.py); 5,209 after round 151 (252 new: 35 in test_write_mode_safe.py, 11 in test_drafting_project.py, 18 in test_draft_brief.py, 10 in test_draft_blocks.py, 18 in test_chat_saves_answers.py, 10 in test_drafted_text.py, 19 in test_draft_voice.py, 23 in test_draft_checks.py, 10 in test_draft_session.py, 24 in test_draft_interview.py, 21 in test_draft_outline.py, 22 in test_draft_engine.py, 9 in test_beat_window.py, 12 in test_draft_chat.py, 9 in test_draft_capture.py, 1 in test_measure_drafting.py; checked 4 Dec on 4 workers, all passed. In the run before, 4 failed and were fixed: the beat window's tint was a colour written by hand (2 guard tests), and two Write-mode tests found “write this chapter” taken by the drafting session). Before: 4,957 after round 149 (2 new in test_chat_sessions.py; checked 3 Dec on 4 workers, all passed). Before: 4,955 after round 148 (15 new in test_chat_sessions.py; test_chat_reach.py's pop-up test replaced by one for the question in the chat; test_chat_side_panel.py and test_panel_every_screen.py now expect the chat panel's 11 buttons, as agreed; checked 3 Dec on 4 workers, all passed). Before: 4,940 after round 147 (1 new in test_prompt_bank.py; checked 3 Dec on 4 workers, all passed). Before: 4,939 after round 146 (1 new in test_prompt_bank.py, 1 in test_safe_changes.py; test_adapter_tiers.py's prompt test now expects a small model's prompt without tags for a message that asks to add nothing; checked 3 Dec on 4 workers, all passed). Before: 4,937 after round 145 (14 new in test_no_model.py; test_any_task_on_any_model.py's no-key chat and Rephrase tests now expect the plain answer and the Python or local fallback; checked 3 Dec on 4 workers, all passed. In the run before, test_show_less.py's test_the_write_screen_shows_11_buttons_not_24 failed once on 4 workers (11 buttons, not 12) and passed alone and in the next full run; A.8 changed nothing on the Write screen; the cause is not found). Before: 4,923 after round 144 (8 new in test_context_plan.py; checked 3 Dec on 4 workers, all passed). Before: 4,915 after round 143 (8 new in test_prompt_bank.py; test_adapter_tiers.py's prompt test now checks the prompt by tier; checked 3 Dec on 4 workers, all passed). Before: 4,907 after round 142 (22 new in test_safe_changes.py; test_readers_comments.py allows src/data/private_terms.py to read the readers' names, which it only takes out of what is sent; checked 3 Dec on 4 workers, all passed). Before: 4,885 after round 141 (11 new in test_adapter_tiers.py, 2 in test_local_models_page.py; test_any_task_on_any_model.py's silent-server chat test now expects the plain failure, not the failure shown as an answer; checked 2 Dec on 4 workers, all passed). Before: 4,872 after round 140 (4 new in test_save_guard.py; checked 2 Dec on 4 workers, all passed). Before: 4,868 after round 139 (8 new in test_web_research.py, 4 in test_change_review.py; checked 2 Dec on 4 workers, all passed). Before: 4,856 after round 137 (10 new in test_chat_room.py; checked 2 Dec on 4 workers, all passed; in the run before, test_kind_sweep.py's test_a_long_label_marked_as_the_apps_follows_the_kind_and_goes_back failed once on 4 workers (a tab not relabelled for a podcast) and passed alone, in the next full run, and after the files its worker had run before it in one process; kind_words was not changed this round; the cause is not found, see section 3). Before: 4,846 after round 136 (5 new in test_window_start.py; checked 2 Dec on 4 workers, all passed). Before: 4,841 after round 135 (8 new in test_shared_settings.py; test_keys_in_keychain.py's no-keychain test now expects the key in the launcher's file too; checked 2 Dec on 4 workers, all passed). Before: 4,833 after round 134 (4 new in test_local_models_page.py; checked 2 Dec on 4 workers, all passed). Before: 4,829 after round 133 (3 new in test_local_models_page.py; five older tests now find a not-downloaded model, or the model server with no address, behind More models…; checked 2 Dec on 4 workers, all passed). Before: 4,826 after round 132 (N.18 replaced round 131's six tests in test_local_models_page.py with six of its own, the launcher's window among them; checked 2 Dec on 4 workers, all passed). Before: 4,826 after rounds 130 and 131 (15 new: 9 in test_settings_look.py, 6 in test_local_models_page.py; test_write_frame.py now expects the daily target card with no target and in Light; checked 2 Dec on 4 workers, all passed, after fixing test_the_route_s_format_comes_first, which crashed its worker when run after the checkpoint tests). Before: 4,811 after round 129 (7 new in test_local_models_page.py; checked 2 Dec on 4 workers, all passed). Before: 4,804 after round 128 (11 new, all in test_local_models_page.py; test_every_request_fits.py now expects a model on this computer to start at 32,768; checked 2 Dec on 4 workers, all passed). Before: 4,793 after round 127 (8 new: 5 in test_strip_lanes_and_gallery.py, 3 in test_prose_profile_chapter.py; test_studio_look.py's Visuals test now checks the grid; checked 2 Dec on 4 workers, all passed). Before: 4,785 after round 126 (6 new: 2 in test_hand_colours.py, 2 in test_one_look_last.py, 1 in test_story_pages.py, 1 in test_chat_reaches_the_screens.py; checked 2 Dec on 4 workers, all passed). Before: 4,779 after round 125 (50 new since round 121: 7 N.15, 9 N.16, 26 A.1 part 2, 8 A.1 part 1; checked 2 Dec on 4 workers, all passed; two older Video Studio fit tests now look at the Board view, whose row N.15 keeps). Before: 4,729 after round 121 (44 new since round 115: 5 N.10, 2 N.8c, 2 N.11, 8 N.14, 3 N.13, 20 W.1, 4 from the guard). Before: 4,685 after round 115 (6 new: 5 in test_story_look.py, 1 from the guard test). Before: 4,679 after round 114 (2 new in test_revise_look.py). Before: 4,677 after round 113 (no new; round 112: 25 new, all in test_local_models_l8.py). Before: 4,652 after round 111 (9 new: 6 in test_revise_look.py, 3 from the guard test checking three more files). Before: 4,643 after round 110 (2 new). Before: 4,641 after round 109 (12 new; checked 1 Dec on 4 workers: the
first run had two failures in `tests/test_quote_ledger.py`, passing alone,
in six group runs and in the second full run, which passed in full; see
N.7's Outcome). Before: 4,629 after round 108.


## The four phases

Each phase ends with something you can look at and a point to commit. A
phase does not start until the one before it has passed its gate in
section 2.

| Phase | Pieces | What it does | What you see at the end |
|---|---|---|---|
| **1. Foundation** | N.1 to N.4 | The two themes and the switch between them; the fonts and the two sets of sizes; the shared parts (buttons, fields, tabs, cards); every hand-written colour moved onto the theme | Choose Nocturne and every screen is dark and readable, though not yet arranged like the mocks. Light is unchanged |
| **2. The writing desk** | N.5, N.6, N.12, N.7 | The window's frame and the chapters list, on every screen where there is room; the page, the ribbon, the flags and the hover card; the line icons, in both themes (N.12); the side panel's four tabs and the Improve window | Write looks like the mock and is arranged like it, with everything it has today |
| **3. The other screens** | N.8 to N.11 | Revise, Story, Publish and Studio, then Settings and every remaining window, each laid out as its mock with the project's pictures in place | Every screen and box in the app is in the new look and arrangement |
| **4. Finish** | N.13 | The last sweep; a side-by-side comparison with the mocks; Nocturne becomes what the app opens in | A fresh start of the app is Nocturne; Light is one menu entry away |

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

**Icons (N.12, moved here on 1 Dec)**
- [ ] Every button that had an emoji has an icon and the same words, in
      both themes.
- [ ] The icons are the mocks' own (the same glyph for the same job) and
      look the same weight as the text beside them.
- [ ] In Light too: the same icons, in Light's text colours; nothing
      else in Light changed.
- [ ] Type an emoji in a chapter: it still shows in colour on the page.

**The side panel and Improve (N.7)**
- [ ] Planner, Feedback, Companion, Chat: all four tabs, on every screen.
- [ ] Companion: This chapter / Whole book / Results as one segmented
      control; each section a card that opens and shuts and remembers;
      "Find the next fixes" the one violet button.
- [ ] A Next fix card shows the before and after with added text on green
      and removed text struck through on rose.
- [ ] Chat: your messages and the assistant's are separate blocks (square
      corners: Qt's text cannot round them); the Mode box and the prompt
      box are dark; the box grows as you type; Send works.
- [ ] Planner: the outline box has no orange edge; the Chapter Arc is
      violet.
- [ ] Planner: the Chapter Arc's labels (Expo, Rise, Climax, Fall, End)
      can be read whole under the arc, in both themes (round 110).
- [ ] The icons are larger (1.4 times the text, round 110) and no row or
      button looks taller or cut because of them.
- [ ] Feedback: each note is a card.
- [ ] Improve: the four tabs, the versions with their voice match, "Your
      version", the rating row, Close and ✔ Accept.

### Phase 3. The other screens

**Revise (N.8)**
- [ ] The scorecard reads at a glance: over each column its stage in
      small capitals in the stage's colour (as the mock; see N.8 (a)),
      cells as small coloured chips with the figure, a dash where nothing
      was checked.
- [ ] Under it, a thin bar of ready / needs work / problem, then the
      legend with dots.
- [ ] Top to bottom the Critique reads: the large title, a card with
      "Path to publish", Check readiness and the verdict, the stage
      ribbon in a card (the stages shown are coloured chips), the
      scorecard's card, the hint, "Detailed critique" (scope, reports and
      writing context side by side on a window 1200 wide or more), Run
      Critique, then the report.
- [ ] Prose Profile: "REVISE / PROSE PROFILE" over the large title; the
      targets at the left; at the right a card of Kind, Checks, Length and
      Voice, and "This chapter" under it with a chapter open (round 114).
- [ ] The Critique (round 114): the two Check buttons at the title's
      right; the verdict on one line; "Detailed critique" opens as one
      card with "1. SCOPE", "2. REPORTS TO RUN", "3. WRITING CONTEXT";
      before any run, "No critique run yet" sits as a centred card; in a
      podcast project nothing runs off the right edge.
- [ ] Attributions: the large title, and the list and the preview right
      under the filter, with no gaps (they were spread down the screen).
- [ ] Click a stage on the ribbon: its checks show or hide as before.
      Click a chapter or a cell: what the checks found opens as before.
- [ ] Run a critique: each chapter's report is a card, the narrative an
      inset with a violet bar, the issue headings in their colours; the
      links (ratings, 👍 👎, ＋ Add to World…) work (round 117).
- [ ] Prose Profile and Attributions show everything they showed.

**Story (N.9)**
- [ ] Plot: "STORY / PLOT" over the title; Main Plot Summary and
      Freytag's Pyramid as cards; the arc on dark with each act in its
      colour and its points labelled; the six tabs as pills; events as
      cards two across under "● ACT I" (one across in a narrow window).
- [ ] Characters: "Characters" as the title over the list, each name
      with its role under it; the cards at the right with their titles
      inside them. Every field is there. In a true story the words say
      People.
- [ ] A character with a picture shows it; one without shows "No
      picture yet". Nothing was generated that you did not ask for.
- [ ] World: "STORY / WORLD" over the title, Strengthen World at the
      right; the list of factions (and every other section) on dark, not
      white. The map, the faction graph and the timeline are drawn on
      dark and their labels are readable. (No chips or detail panel: the
      app has a Section choice and opens an element in its editor.)
- [ ] Narrow the window to 1024 wide: the right-hand cards drop under
      the list in one column and nothing is cut.

**Publish and Studio (N.10)**
- [ ] Publishing: the list of agents and packages as cards; Publish to
      Kindle and to Barnes & Noble side by side. Make the window narrow
      (or tiled): "Your details for the title page" moves under the route
      and Name and Pen name can be read. Every button is there.
- [ ] Visuals: the settings at the left with Generate Image at their
      foot; at the right the picture large, its prompt and Save Image As…,
      then the list of pictures.
- [ ] Visuals' gallery: choose a picture in the list and it shows large
      above it with its prompt. (A grid of thumbnails was not built.)
- [ ] Video Studio: the tools on one card at the top; the board's grid
      as faint dots; drag a card; open each editor box. (The mock's
      preview, inspector and timeline: question N.10 (a).)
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

**The last look (N.13)**
- [ ] Look through N.13's side-by-side pictures (each screen at 1440 wide
      beside its mock). For each difference it lists, the reason given is
      one you accept.
- [ ] A fresh start of the app opens in Nocturne without choosing it.
- [ ] Open both of your projects: nothing is missing, and saving changes
      nothing but what you changed.
- [ ] One project of each other kind looks right.

### The new look by default and the world check (rounds 120, 121)
- [ ] Open the app as usual: it opens in the theme you chose. (On a new
      computer it would open in Nocturne and say so once.)
- [ ] In the chat, type "check the story against the worldbuilding" with
      a chapter open: cards for what it finds; with a Worldbuilding model
      chosen, the model's notes follow, one at a time.
- [ ] On a card: Fix the record, then Undo; Fix the text opens the
      passage; It's intended (ask again: it is gone); Talk it through
      puts it in the conversation.
- [ ] Ask about "the whole book": records the book never names are
      listed too.

### Video Studio, Characters, World and the chat (rounds 122 to 124)
- [ ] Studio ▸ Video Studio opens in Studio: choose a scene in the strip,
      it is chosen on the Board too; Play its clip; type in its prompt,
      switch scenes and back: the prompt is kept.
- [ ] Drag a scene card in the strip to a new place: the Board shows the
      new order. On a board that branches it asks first; No changes
      nothing.
- [ ] More ▾ (top) holds Install…, Save, Load, Arrange, Clear, Fit,
      Backend status… and Hints…; in Board the row is as it was.
- [ ] Story ▸ Characters: type in the search; open a character with
      Across the book open: the header says "in N of M chapters". The
      jump row goes to each card.
- [ ] Story ▸ World: the Section list shows counts; choose a faction:
      it is shown at the right with its facts and relations; click a
      relation; Edit… opens the editor.
- [ ] In the chat: "add 'suddenly' to my do-not-write list", then Undo;
      "add a scene called The lantern" with a chapter open: it is last
      in the strip; "move the lantern scene before the …"; "add a to-do:
      check the tides" (the Planner shows it); "delete the faction …"
      (it asks; Cancel keeps it); "what can you change?".
- [ ] Ask the chat to rename a faction or a character while it is open:
      the card changes while you watch and it stays chosen.

### One look finished (round 126)
- [ ] In Light, open Find & Replace, Plot's chat, the Outline panel and
      World's builders: they look as they did. In Nocturne the same
      places show no white or red written by hand.
- [ ] Video Studio in the Studio view: only Generate video clip is
      coloured; ➕ Add is plain there, coloured again in Board. The clip
      timeline (a group's editor) is dark in both themes, as before.
- [ ] Training Studio ▸ Modal cost: only 💾 Save prices is coloured.
      Model drift: only the recommended button is. Add a name from a
      chapter to the canon: only Add character is.
- [ ] Story ▸ Characters and World: the lists have no scroll bar at
      the bottom.
- [ ] Type in Story ▸ Plot's main plot, then ask the chat to change a
      plot event: your typing is still there.

### The open items (round 127)
- [ ] Studio ▸ Video Studio in the Studio view: above the scene cards,
      each scene's start time; under them, a bar for each scene with
      narration or voiceover (click it: the scene's editor opens) and its
      actions as chips (click: the scene is chosen). At 1024 × 600 the
      strip scrolls to show them.
- [ ] Studio ▸ Visuals with some pictures: the gallery is a grid of
      picture cards; choose one: it is large at the right with its kind
      and date; Rename, Delete, Save Image As… and right-click work as
      before. In Light the gallery is the list it was.
- [ ] In the chat, with a model: "Could you make my prose profile's tone
      a little more wry?" changes the tone (it no longer just measures
      the chapter).

### Local Models set up as Cline (L.9, round 128)
- [ ] Settings ▸ 🤗 Local Models: the list shows the models on this
      computer (✓, first), Gemma 4, Cydonia and Skyfall, each with what
      it is good for under its name. Tick **Show every model in the
      catalog**: the rest come back.
- [ ] Choose Gemma 4 31B: what it is, Good for, and Context window
      32,768, Max input tokens Automatic, Max output tokens 8,192, with
      "This model can take up to 256K tokens". Change one, Save, reopen
      Settings: it is kept. **Starting figures** puts it back.
- [ ] **Add a model…** ▸ OpenAI-compatible server: the box's address
      (`http://10.0.0.50:4000/v1`) and its key; **List models** lists
      critic, coder and fast; choose one, add Good for, Add. It is in
      the list as a server, and Per-Task Models offers it under Saved
      servers.
- [ ] **Add a model…** ▸ Hugging Face: paste a huggingface.co link; Add
      and download asks before downloading. **Remove** asks first and
      leaves the files on disk.
- [ ] Set a model's Max output tokens to 500 and ask the chat for a long
      answer with that model: the reply stops near 500 tokens.
- [ ] (Round 129) Choose Gemma 4 31B: its context starts at about
      100,000 and the line under it says "Fitted to this computer (32 GB
      of memory)". Set 262,144: an amber warning gives the memory needed;
      Save still keeps your figure.
- [ ] (Round 129) Choose Gemma 4 31B 8-bit and Download: it asks first,
      saying it may not fit in memory.
- [ ] (Round 129) A server model you added: no fitting and no warning;
      the figures are what you typed.
- [ ] (Round 129) Settings ▸ Per-Task Models: each task's list is short;
      "More models… (n more in the catalog)" fills that list with the
      rest, your choice kept.

### Settings as the mocks, and the daily target (N.17, round 130)
(From round 130, Local Models is called Local Setup and Per-Task Models
Task Routing; the items above still hold.)
- [ ] Open Settings: "Settings" with a line under it; on the left, AI &
      MODELS over four rows (Models, Local Setup, Task Routing, Your
      Data) and WRITING & STUDIO over four. The chosen row has a violet
      edge, in Light and in Nocturne. (Round 131 changed the first group.)
- [ ] Type "per-task", then "daily target", then "spelling" in Filter
      settings…: each shows the one row that holds it. Clear it: all
      nine come back.
- [ ] Your Data shows Training Data and then Your Details; Writing Tools
      shows Daily target, AI Features, then Language. Change something on
      each, Save & Apply, reopen: kept.
- [ ] Models ▸ More model settings starts with the line on where the
      keys are kept (round 131: Connections & Keys is now inside Models).
- [ ] Local Setup starts with Your computer's readiness: Memory 32 GB,
      Storage with the disk's free room, Processor Apple Silicon.
- [ ] Discard Changes closes without saving; Test Connection still tests.
- [ ] Writing Tools ▸ Daily target: set Each day to 2,000 and Save &
      Apply. Under the chapters list: DAILY TARGET, the share in green,
      the bar and "… / 2,000 words". Write and save a paragraph: the
      figure follows (at once on a chapter switch, else within a minute).
- [ ] Set the daily target to 0: the card says where to set one. Click
      it: the goals box opens.
- [ ] Switch to the Light look: the card is there too.

### Settings ▸ Models and Local Setup as the mocks (round 131)
- [ ] Settings ▸ Local Setup: readiness, then a card for each of Gemma 4
      (six), Cydonia and Skyfall, plus your downloaded models (marked On
      this computer). Download on a card asks first and shows the bar
      under the cards. The Hugging Face key is under the list.
- [ ] Add a Hugging Face model… with a huggingface.co link: it joins the
      cards (Added), asks before downloading; its Remove asks first.
- [ ] Settings ▸ Models: the cards under On this computer, Your servers
      and Online; the one with **Main** is the one the app uses.
- [ ] Add OpenAI-compatible… with the box's address and key, List
      models, choose one, Add: it is under Your servers. Use as main
      model: it becomes your model server (asks if another is set) and
      Primary AI says Server; Save & Apply, reopen: kept.
- [ ] Add online model… ▸ Claude with its key: Claude under Online, key
      given. Choose a model on this computer and Use as main model: Main
      moves to it. Remove Claude: asks, and its key is gone after Save &
      Apply.
- [ ] More model settings and More local model settings open to the old
      pages: every setting is still there (Primary AI, temperature,
      quantization, critique model…).

### One Models page in both Settings windows (N.18, round 132)
(Restart the app first. Round 131's items above about Local Setup and
the two lists now happen on the one Models page.)
- [ ] The launcher ▸ Settings: the tabs are Models, Per-Task Models,
      Data Collection. Write ▸ Settings: AI & models holds Models, Task
      Routing, Your Data.
- [ ] On Models: the readiness card, then one list. The main model is
      first with **Main** and a violet edge, then Claude, ChatGPT and
      Gemini, then Gemma 4 (six), Cydonia and Skyfall marked Not
      downloaded, each with **Download**.
- [ ] Download a small one (Gemma 4 E2B): it asks first, the bar runs
      under the list, and the card moves up marked On this computer
      with **Use as main model**.
- [ ] **Add its key…** on ChatGPT: its settings open under it; type the
      key; Save; reopen: ChatGPT has its key and **Use as main model**.
- [ ] **Add a model…** ▸ OpenAI-compatible server (the box's address
      and key, List models): it joins the list as Server, Added. **Use
      as main model**: it becomes your model server.
- [ ] **Add a model…** ▸ Online ▸ Gemini with a key; then **Clear its
      key** on its card asks first.
- [ ] The Hugging Face key is under the list; **More model settings**
      holds every older setting in both windows.
- [ ] (Round 133) Task Routing: a task's list shows only the models on
      this computer, your servers, and the online ones with a key, then
      More models… (n more). Type a Gemini key on Models, open Task
      Routing: Gemini is in each list.
- [ ] (Round 133) A task already set to a model that is not downloaded
      keeps it, shown in its list.
- [ ] (Round 133) The launcher ▸ Settings ▸ Per-Task Models: the same.
- [ ] (Round 134) Add a model… ▸ Online ▸ Claude, model claude-opus-4-7,
      Name "Night editor", a key; Save & Apply; reopen Settings: the
      card says Night editor, its model is claude-opus-4-7, and Task
      Routing lists "Night editor — Claude (Anthropic)".
- [ ] (Round 134) Add a model… ▸ OpenAI-compatible server with a Name;
      reopen: listed under that name; Use as main model: the one card
      keeps the name.
- [ ] (Round 134) Add a model… ▸ Hugging Face with a Name: listed under
      it after reopening.
- [ ] (Round 135) Open Write ▸ Settings ▸ Models: the main model is
      critic on your server, as the launcher has it. The Hugging Face
      key shows in both windows.
- [ ] (Round 135) Make another model the main one in the launcher and
      save; open Write's Settings: it is the main one there too. Then
      the other way round.
- [ ] (Round 136) On the Mac, open Write from the launcher: a normal
      window (the green button not in its zoomed state) filling the
      screen inside the menu bar and the Dock, no blank screen. With two
      screens, it opens on the launcher's.
- [ ] (Round 137) With the 200K model chosen for general chat, ask in
      Chat: "Check the continuity of <a detail> across the book." It
      should map the book, read the chapters it needs in rounds, write
      notes between them, then answer citing chapters (the rounds show
      as it works).
- [ ] (Round 137) With a small model, the same question: the same
      tools, smaller parts; the reply says which chapters it did not
      read.
- [ ] (Round 137) Write mode, "write the next scene": no reading tools
      (the prose is not interrupted).
- [ ] (Round 138) In Chat: "Research Victorian lighthouse keepers for
      the world." It searches, reads a page, and answers with SUMMARY
      (with addresses) and HOW TO USE IT. Then "add the keepers' duties
      to the encyclopedia": World ▸ Encyclopedia has the entry with its
      source; Undo takes it away.
- [ ] (Round 138) Paste a public page's address and ask what fits the
      story: it reads that page. Paste http://localhost:8000: refused.
- [ ] (Round 138) Tick Keep this project on my own machines and ask for
      research: it says web research is off for this project.
- [ ] (Round 139) Ask the chat to create a character and change a
      faction: "Changes made (2)" under the reply, one line each.
- [ ] (Round 144) Add "suddenly" to Prose Profile ▸ Do not write; ask
      the chat for a sentence with it: the note under the reply names it.
- [ ] (Round 144) With your server's 120B model for Critique, run a
      critique on a long chapter: the report speaks to its end, not only
      its first 2,500 words.
- [ ] (Round 146) With a small local model for general chat, ask it to
      "write two lines where the lamp fails": it writes them, and
      nothing is added to the project. Then "add a character: Ilse, a
      pilot": it is added, with Undo.
- [ ] (Round 149) Ask the chat what is missing from a character's page,
      then give it one more detail and ask it to update the page: the
      update uses the earlier answer too, and says what it took from it.
- [ ] (Round 148) Ask the chat to merge two characters: the question
      appears under the reply with "Make the changes · Leave them", and
      nothing changes until you follow one. Then ask it to delete a
      faction: "Delete · Keep it".
- [ ] (Round 148) Chat a little, press New, chat again, then choose the
      first chat in the list: its messages come back. Close and reopen
      the project: both chats are there. Delete one: the chat asks first.
- [ ] (Round 148) Watch the small green figure in the chat's header after
      each reply (for example 3,200 / 32,768). On a long chat press
      Compact: a grey line says how many messages were summarised and
      the figure drops; every message is still on screen.
- [ ] (Round 147) With British spelling and a do-not-write list set,
      open Improve on a selected passage: the critique quotes the passage word
      for word, and its rewrites keep your spelling and avoid the list.
- [ ] (Round 145) Tick Disable all AI in Settings, then ask the chat
      "chapter 2", a character's name, and find "a phrase you used":
      each answer comes from the project and says no model is answering.
- [ ] (Round 145) Still with AI off: Characters ▸ Assess from Writing on
      a chapter. A snapshot appears, marked made without a model, with
      the traits you listed that the text names near the character.
- [ ] (Round 145) Still with AI off: the long-form writer on a planned
      chapter shows the plan in the chat and the chapter is unchanged.
- [ ] (Round 143) With a small local model chosen for general chat, ask
      it to add a place: it still uses the tag (the shorter prompt keeps
      the tags), and the reply keeps to your spelling.
- [ ] (Round 143) The chat's context preview in Write mode shows the
      Write prompt that is sent (JSON beats), not the old one.
- [ ] (Round 142) Ask the chat to add a character: it is added and
      "Undo: all of this reply's changes" is under the reply; Undo takes
      it away.
- [ ] (Round 142) Ask the chat to merge two characters, or delete a plot
      event: a question lists it first; Cancel leaves it, and the list
      under the reply says "you said no".
- [ ] (Round 142) Ask for research on a public page, then for a change:
      every change is asked first.
- [ ] (Round 141) Settings ▸ Models: choose a model; under its limits,
      Tier: Automatic. Set Large, Save, reopen: Large. Set Automatic
      again: gone. An online model shows Tier under its key.
- [ ] (Round 141) Tick Disable all AI, Save, ask the chat something:
      no model is called (Write's chat says there is no model).
- [ ] (Round 141) With your server off and General chat set to it, ask
      the chat: "The model did not answer: …", and the notice says why
      no other model stood in (or the local model answers, if local
      models are on).
- [ ] (Round 140) Edit a character, remove another, Save: it saves, and
      reopening the project shows the edit and not the removed one. If
      the status line says "Kept the last state of …", note the file and
      line it names.

### Prose Profile (N.14)
- [ ] Revise ▸ Prose Profile: four figures across the top; with a chapter
      open in Write they show its words and "n of m" measures on target.
- [ ] Click a suggestion under Tone: the word is added once.
- [ ] Type a Point of view, Comparable authors, and a Do not write rule
      (e.g. "suddenly"); save, close, reopen: they are there. With the
      chapter open, Notes on this chapter says where "suddenly" appears.
- [ ] Remove a rule with ✕, then "Put it back".
- [ ] This chapter shows the radar over its table; Against your voice
      shows the chapter beside the whole manuscript.
- [ ] A project where you never typed in the new fields saves exactly as
      before.

### The tabs' grey band (round 113)
- [ ] In Nocturne, the row Write · Story · Revise · Publish · Studio sits
      on the dark window with no grey band; so do the rows inside (Plot ·
      Characters · World, Write's ribbon, the side panel's tabs).

### Local models (L.8, asked for 1 Dec)
- [ ] Open the Local Models Hub from the launcher. Paste a huggingface.co
      link (or type org/name) and click ➕ Add: it is in the list, On disk
      "No".
- [ ] Select it and click ⬇ Download: the bar fills with the size beside
      it; ⏹ Stop stops it (On disk "Part"); Download again carries on;
      at the end On disk says "Yes". (Mind the room on the disk: it asks
      first when there is too little.)
- [ ] Type a server's address (e.g. http://localhost:11434/v1, or the
      box) and click ➕ Add, or click Add a server…: the server box opens
      with Test; name it; it is under Servers. Remove asks first.
- [ ] Write ▸ Settings ▸ Per-Task Models: Every task is the first row;
      choose a model there and leave the others on (default): every task
      uses it. Choose another for one task: that task uses its own.
- [ ] The lists show "Saved servers (Local Models Hub)" and "(not
      downloaded)" after a model not on this computer yet.

### Drafting a chapter through the chat (A.11 to A.26, round 151)
Use a copy of a project, or a new one, the first time. Set a Writing
model in Settings first; the Book check & long reads model is used for
the continuity read if set.
- [ ] Type "outline chapter N with me" (a chapter with a plan and some
      chapters before it). The chat offers **Start · Not now**; Not now
      changes nothing and makes no file.
- [ ] Start: it says what it knows of the chapter and anything to fix
      first (**Fix it first · Not a problem · Go on anyway**). Then
      questions, a few at a time, the payoff first. Answer them in your
      own words, numbered or not; "not sure" gets choices; "go on" moves
      on once nothing essential is left.
- [ ] It shows the payoff (**Keep it · Change it**) and offers **Save to
      the project · Not now**. Save: the chapter's plan holds your
      answers, and Undo takes them back.
- [ ] It asks whether you want ideas (**Yes · No**). Yes: a numbered list,
      each saying what it rests on; "use 2 but make it the mate" works.
      **None of these** is remembered.
- [ ] It shows the outline (**Use this outline · Change it · Stop
      here**). "Swap 2 and 3", "cut 4" work. Use this outline: the
      Planner's beats are these, ticks kept. An outline-only session ends
      here.
- [ ] Type "draft chapter N with me" for the next chapter and go through
      to "What I am about to write": it lists the beats, the payoff, the
      voice (and how many of your words it is measured from), the models
      and where it lands. Nothing is written before **Write it**.
- [ ] **I'll choose each beat**, then **Write it**: a window opens for
      each beat with a version on the left and your beat on the right.
      Try **Use this ¶**, **Add what I selected**, **More versions**,
      typing in your beat (the bar's figures update), and **Accept this
      beat**. Make the window narrow: the two sides become two tabs.
- [ ] At the end the chat reports what was written and what still fails.
      **Put it in the chapter**: your text before is kept as a revision
      ("Your text before the draft"); the draft is "Drafted in the chat".
      It is not counted as your voice until you rewrite it.
- [ ] After it lands, the chat offers what could go back to the project
      (ticks, a description, pages, facts): nothing is made until you
      tick and click, and one Undo takes it all back.
- [ ] Close the app halfway through a session, open it again and type
      "go on": it says where you were and carries on. "stop" ends it.
- [ ] With data collection on (Training window), the chat asks "How is
      this draft?" after it lands; "what have you kept from my drafts"
      says what was kept. With it off, nothing is kept.

### Plans, whole chapters and the story so far in the chat (A.37 to A.39, round 153)
- [ ] With a chapter open, type "Lets plan this chapter." and then the
      plan in your own words (the message that went wrong on 4 Dec is a
      good one). The chat answers in one line, "Updated chapter 8's
      plan: the description and N beats.", lists the beats, and offers
      **Undo**. The Planner shows them. Nothing comes back as JSON.
- [ ] Do it again on the same chapter: it asks first, **Replace them ·
      Add to them · Leave the plan**, and says how many beats are there
      and how many are ticked. A ticked beat stays ticked either way.
- [ ] Under the reply, at most three questions: on your 4 Dec message,
      "You wrote both Samuel and Danny for what reads as one person. The
      same person?" Nothing is changed by them.
- [ ] "Here is the plan for chapter 9: …" and "Update the outline and
      description of chapter 9: …" do the same for chapter 9.
- [ ] Ask the general chat about this chapter so that it answers with a
      new chapter's JSON (or a plan in a code block): it asks **Update
      chapter N's plan · Make a new chapter · Neither** instead.
- [ ] Type "draft chaoter 8" (the slip on purpose): the drafting offer
      comes up for chapter 8.
- [ ] In a drafting session, type the words of a link instead of
      clicking ("start", "go on anyway", "no", "use this outline", or
      "2"): it does what the link does. Type something else: it says
      what it is waiting on, in words, and the general chat does not
      answer as well.
- [ ] Draft a chapter that is open and empty: when the draft is whole it
      goes straight into the chapter, with Undo. If a beat is missing,
      the report says "Not finished: beat N not written yet." with **Go
      on writing**.
- [ ] Ask the general chat for a long scene: if the model stops at its
      limit, the reply says "This reply was cut off at the model's
      limit." with **Go on**. A reply that is a passage of the story has
      **Put it in chapter N…** under it (At the cursor · At the end · In
      place of the text); nothing goes in until you choose.
- [ ] Type "show me the story so far". With a Book check model set, it
      asks before reading every chapter (**Read them · Go on without**);
      then each chapter's summary is listed with where it came from.
      "chapter 5's summary is wrong: …" keeps your words; "read chapter
      5 again" makes it afresh. A file `<project>.story.json` appears
      beside the project only after a summary is made.

### A chapter revised from its critique (A.27 to A.36, round 154)
- [ ] Run Revise ▸ Critique on one chapter. Beside **Export to File**
      there is now **Revise from this critique…** (shorter words when
      the window is narrow; the full words in its tooltip). It is greyed
      with no report, or with a report on several chapters.
- [ ] Click it: the side panel's chat opens on "Revise chapter N from
      its critique with you…" with **Start · Not now**. **Not now**
      changes nothing and leaves no file beside the project.
- [ ] **Start**: the critique's notes come a few at a time, the major
      ones first. Answer by number ("1 yes, 2 no, 3 but keep the
      lantern"), or "do all the major ones", "leave 2 for me", "skip
      the rest", "go on", "also cut “…”" (a note of your own), or ask
      "1 why?". A note whose passage can no longer be found is said once
      and cannot be taken.
- [ ] After the notes, "What I am about to change" lists each passage
      and note. Nothing changes until **Revise it**.
- [ ] **Revise it**: the revision runs passage by passage. Then "N
      changes to decide" with **Go through them · Accept all · Put all
      back**. Your main draft is exactly as it was; a new AI draft sits
      beside it.
- [ ] **Go through them**: the AI draft opens beside your main draft,
      each change highlighted. Under its heading: **Accept** (the
      highlight goes), **Put back** (your words return; Undo brings the
      change back), **Rewrite…** (the Improve window on that change),
      **Next**, **More ▾** (Accept all, Put all back, Delete the old
      draft…) and **Make it the main draft** (says first how many are
      still highlighted). Typing inside a highlight turns it violet.
- [ ] Make it the main draft: the old main draft is kept, named "Main
      draft before the revision of <date>". **More ▾ ▸ Delete the old
      draft…** asks first and says it cannot be undone.
- [ ] Type "go over the critique with me" or "revise chapter 5 from
      the critique" in the chat: the same offer. "what is left to
      accept?" says how many changes are still to decide. "stop" stops;
      "go on" in a later chat says where it was.
- [ ] Ask the chat about a chapter's critique ("what did the critique
      say about chapter 5? change the line about his age"). The model
      may read the notes and propose a change: it is listed under the
      reply with **Make the change · Leave it**, and goes into the AI
      draft only on your yes. A proposal quoting words not in the
      chapter, or changing a name, is listed with the reason instead.
- [ ] With data collection on, decide a few changes, then look in the
      Training window: rows marked as a revision change (accepted, put
      back, rewritten), all neutral until you rate them.
- [ ] A.40, which way the drafts are written: open
      `docs/publishing/tier_runs/2026-12-04-ways-box-pairs.md` and say
      which of each pair sounds more like the sample (the key is at the
      bottom). The pairs from your own manuscript are outside the
      repository (the Outcome names the file).

### The slider on a beat the chat adds (5 Dec, your report)
- [ ] Ask the chat to add beats to the open chapter's plan ("add a
      beat after Arrival: the storm, at the climax"). In Write ▸ Planner
      ▸ Events every new card has its stage box and its **Position on
      arc** slider, and the card's title is the beat's name alone, not
      "Beat 4: The storm — climax".
- [ ] A chapter where a card already had lost its slider: open it. The
      slider is back.

### A chapter written beat by beat (A.54, round 159)
Open a Novel chapter whose Planner has beats, with a Writing model set.
- [ ] Type "Given the outline please write the chapter." The chat offers
      a recommended length: **Write about N words · Another length ·
      Talk it through first · Not now** (A.55; "Write beat by beat" is
      now the recommended length).
- [ ] If a beat holds several things that happen (or "On his way home…"
      inside it), the chat names it and shows the beats it would split
      into: **Split them** changes the Planner (Undo under the reply);
      **Write as they are** goes on.
- [ ] Choose the recommended length, then **Write the rest without
      asking**. Each beat appears in the chapter's editor as it is done,
      at the end of the text; the chat says "Beat 2 of 7 is in the
      chapter: …" and never shows the prose.
- [ ] Type "stop" while it writes: it stops after that beat. "go on"
      asks about the next beat.
- [ ] At the end, **Undo all** takes every beat out (Ctrl+Z works too).
- [ ] A chapter with text: the chat asks **Write after it · Start fresh ·
      Not now**; Start fresh keeps your text as a revision.
- [ ] "draft chapter 8 with me" still starts the drafting session
      (**Start · Not now**), as before.
- [ ] "split beat 3" and "which beats are too long?" in the chat.
- [ ] A long chat: at three fifths of the green figure's total a pop-up
      offers **Compact now · Not now**, once.

### Each beat asked about, and the joins (A.55, round 160)
Open a Novel chapter whose Planner has beats, with a Writing model set.
- [ ] "write the chapter": the offer says "Recommended: about N words"
      and why (your other chapters' lengths). **Another length**, or
      type "3500 words": the beats are spread over that length.
- [ ] Before each beat: "Beat 1 of 4: “…”" with one or two questions.
      Type an answer: the beat is written with it, into the chapter.
      **Write it** writes it as the plan has it.
- [ ] **Write the rest without asking** writes the remaining beats with
      no more questions.
- [ ] "stop" while a question waits: "Stopped before beat N". "go on"
      asks it again.
- [ ] Read where the beats meet: no beat repeats the last line, none
      ends "And so, he knew…"; the last beat ends the chapter.
- [ ] Type "given the chapter outline, please write the chapter": the
      length offer comes, not prose in the chat (your second 6 Dec
      report).
- [ ] After beat 1 is in, answer beat 2's question with a sentence about
      people and a place ("The woman mentions… Samuel says…"): beat 2
      is written with it, and no note about a passage appears (your
      6 Dec report).
- [ ] Type "improve the transitions": "Smoothed 3 of 3 transitions…";
      the names and dialogue are unchanged. **Undo the transitions**
      puts them back (Ctrl+Z too).

### A draft button, and a draft already there (A.61, round 164)
Open a Novel chapter whose Planner has beats, with a Writing model set.
- [ ] With the chat closed, Write ▸ **Review** ▸ **✍ Write a draft** (right
      after 🔍 Analyze ▾): the
      side panel opens at Chat, "Write a draft of chapter N." is there as
      yours, and the length is offered (an empty chapter).
- [ ] On a chapter with text, the button (or typing "write this chapter")
      asks **Revise it · Redo it · New draft · Write after it** first.
- [ ] **New draft** ▸ **Start a new draft**: written fresh; 📄 Chapter ▾ ▸
      View drafts… has both, the new one in use. Save, close, open the
      project again: both are there.
- [ ] **New draft** ▸ **Wipe it**: written over the one there, no new
      draft; **Undo all** under the finished draft brings it back.
- [ ] **Redo it**: highlight a paragraph, type "keep this": "Keeping the
      highlighted passage…". Name another ("keep the last paragraph").
      **That's all**, take the length: both pieces are in the new draft,
      word for word, and the end says so.
- [ ] **Write after it**: the beats go after your text, as before.
- [ ] **Revise it**: highlight a passage and type "make it tenser" (or
      type "the paragraph about …" with nothing highlighted): it is
      revised at once, with no "Rephrase / Revise / Suggestions" question.
- [ ] Type "rewrite this chapter" or "write a new draft": the pieces to
      keep, or **Start a new draft · Wipe it**, at once.
- [ ] A chapter whose Planner has no beats: **✍ Write a draft** starts the
      planning in the chat; agree the outline, and the length is offered
      and the beats are written into the chapter.

### The revision chat and a short line before the passage (9 Dec fix)

- [ ] Highlight a passage and ask the chat to revise it ("cut the
      adverbs"). Under each version: "The model's reason: …", saying
      what it changed and why. Use one: the reason is not in your text.
      Ask it to rephrase: each of the three has its own reason.
- [ ] Highlight a passage and ask the chat to revise it. The reply begins
      "Here is one revision…" or "Here are three revisions…"; if versions
      were left out, the line reads as a sentence, with a reason given
      for several versions said once ("both were the passage unchanged").
- [ ] Where a short line comes just before a passage ("I put in a work
      order."), highlight the passage after it, which mentions the same
      thing, and ask the chat to revise it. Versions come back; none is
      turned down for retelling the short line.

### A conversation before a passage is revised (A.59, round 169)
Open a Novel chapter with a Critique and a Writing model set; highlight
a paragraph.
- [ ] "revise this": "The model's read: …" when it has one, then one
      question with **Write the versions · Not now**. Nothing is written
      yet.
- [ ] Answer it: another question, or the versions. The versions follow
      what you said.
- [ ] "just do it" (or **Write the versions**) at any question: the
      versions at once. "just revise this" as the first message: no
      questions at all.
- [ ] **Not now** (or "leave it"): nothing changes.
- [ ] Answer with "the problem is the paragraph before": the talk goes
      on about that; the passage in hand stays the same one.
- [ ] "help me with this": "The model suggests: …" with **Use it · Not
      this**. **Use it** writes the versions with that change.
- [ ] If it says "The model's reading: this passage could be left as it
      is", say to revise it anyway: it does.
- [ ] "suggest changes to this" asks first too; "rephrase this" does not.
- [ ] With no Critique model set: the versions at once, as before.

### A conversation before the chapter is revised (A.58, round 168)
Open a Novel chapter with a Critique and a Writing model set; say "go
over the critique with me", **Start**, **Run it**.
- [ ] "Note 1 of N (major): …", then "The model's read: …" when it has
      one, then one question. Only one note is shown, not a numbered list.
- [ ] Answer in your own words ("show him on the step, lying"): it says
      "Taken" and goes on to the next note. Answer another with a
      different change ("rather than that, give him one line at the
      door"): "Taken, your way".
- [ ] Turn down a major note with a reason: the editor may push back
      once. Say no again: "Not this one, then", and it moves on.
- [ ] "help me with this one": "My version of the change (the model's):
      …" with **Use it · Not this**. **Use it** takes it; **Not this**
      asks on.
- [ ] "next" moves on and leaves the note open; "also, the dream in the
      middle should go" adds your own note and the talk goes on;
      "do all the major ones" takes them and goes on to the minor ones.
- [ ] "go on": "What I am about to change", then **Revise it**. The
      revision follows what you said about each note.
- [ ] With no Critique model set: the numbered rounds of before.

### The beat talk knows the story (A.60, round 163)
Open a Novel chapter whose Planner has beats, with a Writing and a Plot
model set; "write the chapter", take the length.
- [ ] Beat 1's first message starts with "The model's read: …" (when it
      sees a problem) and then a question. The read names something from
      the story, a person's page or the chapter before, not only the plan.
- [ ] Plan a beat that repeats the chapter before, or has someone act
      against their page: the read says so. "You're right, cut it" asks
      **Delete it · Keep it**.
- [ ] Type "help me develop this beat": "The model suggests for beat N:
      …", a plan in a few sentences, with **Use it · Not this**. **Use
      it**: the Planner shows it (Undo under it puts the plan back).
      **Not this**: the plan is unchanged and the talk goes on.
- [ ] Reply to a suggestion with your own words instead ("closer, but
      he would never bargain"): the talk goes on with them.
- [ ] With a genre card set for the project, the talk's questions or
      read sometimes come from the genre.

### A conversation before each beat (A.57, round 162)
Open a Novel chapter whose Planner has beats, with a Writing and a Plot
model set; "write the chapter", take the length.
- [ ] "Beat 1 of N: …" and one question. Answer it: another question
      comes, about what you said, not the plan's words.
- [ ] Some questions push back (does the beat earn its place, what
      changes). Answer one by changing what happens: the Planner shows
      the change "(as the model read your answer)".
- [ ] Answer with only a feeling or a motive: the Planner is not changed.
- [ ] After a few answers (or "write it", or **Write it**): "Writing beat
      1: …" with what was settled, and the beat appears in the chapter
      with your answers in it.
- [ ] **Write the rest without asking** in the middle of a talk.
- [ ] With no Plot model set: the one or two questions of before.

### A beat reshaped while it is thought through (A.56, round 161)
Open a Novel chapter whose Planner has beats, with a Writing model set;
"write the chapter", take the length.
- [ ] At a beat's question type "delete this beat": **Delete it · Keep
      it**. Delete it: the beat leaves the Planner (its card too), and
      the chat offers **Make it about M words · Keep about N words**.
- [ ] "rename this beat to …": the Planner shows the new title once, and
      the chat asks about the beat again under its new title.
- [ ] "change this beat to: …" with a new event: a new title, the new
      description in the Planner, and a new length offered.
- [ ] Answer with a small change ("It isn't Riach but the cabin boy who
      tends him"): "Beat 2's plan now reads (as the model read your
      answer): …", and the beat is written with it.
- [ ] Answer with only how to write it ("he should be wary"): the plan is
      not changed.
- [ ] "delete beat 1" after beat 1 is written: "already in the chapter",
      nothing changed.
- [ ] Undo under a change in the chat puts the plan back.

### A told plan's order and stages (6 Dec, your report)
- [ ] With a chapter that already has beats, send your "Lets plan this
      chapter. …" message and choose **Replace them**. Write ▸ Planner
      ▸ Events shows only the new beats, in the order you told them.
      **Undo** under the reply brings the old beats back.
- [ ] The same beats' stage boxes run in order and never go back, with
      one Climax. With Gemma 4 they were: Expo for the older woman, Rise
      for the maintenance call and the people going into the woods,
      Climax for the mine, Fall for waking in Katherine's trailer, Resol
      for whether to trust her (another model may split the beats
      differently). The sliders step left to right in order, and
      **Auto-Order** leaves the beats as they are.
- [ ] The reply ends "On the arc: …" with the stages by beat number.
- [ ] On a chapter with beats but no description, send the message and
      choose **Add to them**: the old beats stay, the new ones follow.

### Working on a piece of a chapter (A.41 to A.46, round 156)
Set a model for Writing & rephrasing and one for Critique (Settings ▸
AI models). Open a chapter in Write, with the chat open beside it.
- [ ] Select a sentence or two and type "rephrase this" in the chat.
      The chat says "Working on your selection of …" with a ↗ link, the
      words get a soft blue mark, and "Rephrasing your selection…"
      follows. Up to three versions come back under the reply, each with
      its words struck through in red and the new ones in green, and
      **Use 1 · Use 2 · Use 3 · None · Open in Improve…**. Your text has
      not changed yet.
- [ ] Click **Use 2**. The passage changes in the chapter and the new
      words are highlighted. **Accept · Put back · Rewrite…** appear
      under the reply. Press Ctrl+Z: your words come back and the
      highlight goes. Ctrl+Shift+Z brings both back.
- [ ] **Accept** keeps the words and the highlight goes. Do it again
      and choose **Put back**: your words return in one step.
- [ ] Right-click a highlighted change: **Accept**, **Put back** and
      **Rewrite…** head the menu. Right-click anywhere else: they are not
      there. **Rewrite…** opens the Improve window on the change, with
      what you asked as its focus.
- [ ] With nothing selected, put the cursor in a paragraph and type
      "make this paragraph angrier". It takes that paragraph and runs a
      revision (up to three versions, each checked). Then type
      "shorter, please": the same paragraph, even if you typed above it
      meanwhile.
- [ ] Type "this paragraph" alone: the chat asks **Rephrase it · Revise
      it · Suggestions**.
- [ ] Type "what would you change here?". Nothing changes: you get what
      works and the issues (marked as the model's reading) and **Try
      1 · Try 2 · Try 3 · None**. **Try 1** shows that rewrite with **Make
      the change · Leave it**.
- [ ] Name a passage without selecting: "tighten paragraph 3", "rework
      the ending", "tighten “some exact words”", "the part where … " (a
      description). When the chat is not sure it asks with up to three
      places and **None of these**; it never picks one by itself.
- [ ] While it is working, type "stop": it stops after the request in
      hand. "done" lets the passage go (the blue mark goes).
- [ ] Ask for a rephrasing, type in the middle of that passage, then
      click **Use 1**: "That passage has changed since; ask again", and
      nothing changes.
- [ ] Save, close the project and open it again: a change you have not
      decided is still highlighted.
- [ ] With an AI draft open beside the main one (a critique revision),
      select words in the AI draft's pane and ask to rephrase them: the
      change goes into that pane, the main draft untouched.
- [ ] With no model set for Writing & rephrasing, "rephrase this" says
      it needs one; "what would you change here?" with no Critique model
      gives the app's own reading (the word scan and your sentence
      length beside your own).
- [ ] In the chat, ask the model to change a sentence of the open
      chapter. It may propose it; **Make the change** puts it into the
      open draft, highlighted, without making a new draft.
- [ ] With data collection on (Training), rephrase a passage and click
      **Use 1**, then **Accept**. The Training window's list has a row
      for the version used, one for each version not used, and one for
      the change accepted, all neutral. With collection off, none.
- [ ] With Gemma 4 as a model, ask for the same rephrasing twice: the
      versions differ between the two asks (before this round Gemma
      gave the same words every time, whatever the temperature).
- [ ] With a model set for the chat (Settings ▸ AI models, General),
      type a description the chat is not sure of, such as "tighten the
      part where my uncle gives me the letter". The chat says "Looking
      for it…", then asks with up to three places, the first ending
      "(the model's pick)". Nothing is taken until you click one. With no
      chat model it asks at once, as before, with no model's pick.
- [ ] Ask for a revision of a passage with a clear note: it may now send
      two requests, not three, when the first two give the same words
      (A.46 (b)); you still see every different version.

### What a genre promises (A.48 to A.53, round 158)
Open a Novel's Prose Profile.
- [ ] Read each genre card once before you trust it (A.48 (c)): they
      are the eleven files in `src/data/genre_cards/`, and brief 218's
      Outcome lists every line the session was not sure of. The quickest
      way to read one: type its genre under Genre and click **What
      these expect…**.
- [ ] Type "gothic romance" under Genre. Under the field: "Read as
      Gothic and Romance." with **What these expect…**. Clear it: "No
      genre card is read for this." Type "thriller": "Read as
      Thriller."
- [ ] Under **Do not write** there is **On purpose**, the same chips,
      field and **+ Add**. Add "no happy ending" with a romance genre.
      Click **What these expect…**: the cards' words appear in the chat,
      and "The hopeful ending (you break this on purpose)". Remove the
      line with ✕; **Put it back** brings it back.
- [ ] Set the project's kind to Podcast: **On purpose** is hidden (its
      lines are kept) and the line says no card is read.
- [ ] With a Critique model, run the Critique on a chapter of a project
      whose genre is set. Any note the model draws from a convention
      ends "(The model's reading, from the genre's convention: …)". In
      Revise, "do all the major ones" or "do them all" passes such a
      note over; it is acted on only when you name it.
- [ ] Draft or outline a chapter with the chat. After you choose **Use
      this outline**, if a moment the genre usually owes is in no beat,
      the chat asks once, "No beat seems to hold the hopeful ending. On
      purpose?", with **Yes, on purpose · Add a beat · Leave it**. It
      asks about two at most and never the same moment again.
- [ ] With no model, ask the chat "what does the genre usually owe?":
      each owed moment, and whether your plan seems to hold it.
- [ ] Ask for ideas for a chapter, or for an outline, and draft a
      beat: they read exactly as before the genre cards. The outline's
      and the draft's use of the card is off, as measured (section 3,
      A.53 (b) and (c)); the ask above about an owed moment still
      comes, as it works by rule, not by model.
- [ ] Read brief 223's Outcome for the figures on Gemma 4 and the
      server's model, and which uses are on: the critique's is on, the
      outline's and the draft's are off.

### One project, its subprojects (phase J, planned in round 165)

Nothing is built yet. Each list is what to try once its piece is done.
Use a copy of a project for J.5, J.12 and J.13 first, or take a
checkpoint (untick "Include Video Studio": it takes seconds).

**J.1 The project as the title** (built 11 Dec, round 170)
- [ ] The card at the top of the left list reads PROJECT, your project's
      name, its size, and four links: Characters, World, Timeline,
      Encyclopedia. Each link goes to the screen it names. It is there in
      Light too.
- [ ] Click into the card and press Enter: it does what a click does.
      Right-click it: New subproject…, and in a project with novellas the
      project critique and the continuity check.
- [ ] A click on the card itself goes to Story ▸ World (or Characters,
      if you used it last). The card is marked as chosen there.
- [ ] Everything the list did before still works: open a chapter under
      another row, drag a chapter, rename with F2, every right-click
      entry, Undo.
- [ ] In a project with a novel and a podcast, each row shows its kind.
      In a project of one kind, none does.
- [ ] The row of the subproject you have open has a thin violet bar at
      its left; it goes while the card is chosen.
- [ ] The last row reads "＋ New subproject…" whichever subproject is
      open.
- [ ] Narrow the list: names shorten first, the links wrap, nothing is
      cut off; very narrow, the links become one button, Project ▾. Try
      1024 × 600.

**J.2 "Subproject"** (built 11 Dec, round 171)
- [ ] The list's menus and boxes say "subproject" ("Drop subproject",
      "＋ New subproject…", "Turn main manuscript into a subproject…"),
      in a podcast too (never "Season"). A name you gave ("Novella 1") is
      unchanged.
- [ ] ＋ New subproject… asks the kind first, then the name. Change the
      kind: the name offered changes with it ("Podcast 1") until you type
      your own. One violet button, Create.
- [ ] A Podcast subproject's publishing goal shows a podcast's lengths
      (Publish ▸ Publishing: its line is in minutes), even with the novel
      open; a novella's line is as it was.
- [ ] Review ▸ "Critique Subproject" and the continuity entries say
      "subprojects".

**J.3 Everything follows the subproject** (built 11 Dec, round 172)
- [ ] On Revise ▸ Critique, click another subproject in the list: you
      stay on Critique and it shows that subproject.
- [ ] On Publish, the same: its package, without visiting Write.
- [ ] On Story ▸ World with an element chosen, switch subproject: the
      element is still chosen and the screen did not flicker or reload.
- [ ] On Revise ▸ Prose Profile, switch subproject: "This chapter" shows
      the new one's open chapter.

**J.4 Groups** (built 11 Dec, round 173)
- [ ] Right-click the title ▸ New group…; right-click a subproject ▸
      Move to group ▸. The heading shows over its members, in small
      capitals with their count.
- [ ] Click the heading: its members fold away; reopen the project and
      it is still folded. Double-click it to rename it in place.
- [ ] Drag a subproject's row onto a heading: it joins the group. Each
      change has Undo on the status bar.
- [ ] Remove the group: it asks first and the subprojects stay.
- [ ] A file `<project>.subprojects.json` appears beside the project
      only after the first group is made.

**J.4b The main tabs on two lines** (built 11 Dec, round 174)
- [ ] Open a project with several subprojects: the top line is the
      project's name, then Characters · World · Prose Profile · Visuals;
      the line under it is the open subproject's name, then Write ·
      Plot · Revise · Publish · Studio.
- [ ] Choose World, then Write: only one line shows a chosen tab at a
      time.
- [ ] Open another subproject from the chapters list: the name before
      Write changes with it. Plot still shows the same plot for now.
- [ ] Open a project with one manuscript: the second line has no name,
      and its tabs start under the first line's.
- [ ] Right-click World on the top line ▸ Open "World" in Its Own
      Window; close the window: it comes back.
- [ ] Review ▸ Open Critique Tab, the title card's links, and the
      Characters and World entries in the menus still land on their
      screens.
- [ ] At 1024 × 600 the Write screen still fits.

**J.5 and J.6 A plot for each subproject** (J.5 built 15 Dec, round 202:
the model and the files only; J.6 built 15 Dec, round 204: the screen
and every reader. Try J.6 on a copy first)
- [ ] J.5, on a **copy** of a project with novellas: open it, save,
      close. No `<project>.plots.json` appears, and
      `scripts/check_project_safety.py` on the copy passes.
- [ ] Open a project you had before: each novella's Plot shows
      the plot it showed, and one line says it shares it.
- [ ] Make a new subproject: its Plot is empty and its own.
- [ ] Add an event in one subproject, switch without saving, switch
      back: the event is where you put it and nowhere else.
- [ ] **Give it a plot of its own…** on a sharing novella, then
      **Share … again…**, then give it its own again: the events you
      added in between are back.
- [ ] Run `scripts/check_project_safety.py` on the project: it lists
      the plots file and passes.
- [ ] J.6 (built 15 Dec): on Plot in a project with several
      subprojects, one line under the heading says whose plot it is
      ("Night Shift's plot", "The Fall shares Night Shift's plot. Give it
      a plot of its own…", "The Fall's own plot. Share Night Shift's
      again…"). Each link asks first in a sentence and puts Undo on the
      status bar. A project with one subproject shows no line.
- [ ] Type the Main Plot Summary on Plot, then on Revise click another
      subproject in the list: back on Plot it shows that one's plot; go
      back: your typing is there.
- [ ] Ask the chat (or the Plot AI) for a plot event, switch subproject
      before the answer comes: the event is in the plot you asked in, and
      the status bar says "Added to …'s plot."
- [ ] On Visuals, "+ Lookup plot beat…" lists the open subproject's
      events after a switch.
- [ ] Revise ▸ Critique of a subproject that is not open (the plot
      report): it reads that subproject's plot.

**J.7 Linked plots** (built 16 Dec, round 205; try on a copy first)
- [ ] On Plot, **Bring in ▸** (beside "+ Add Event") ▸ another
      subproject ▸ **The whole plot** ▸ **Bring in**: below the tabs a
      group "From …" shows its events, subplots and promises, each with
      its owner's chip and no Edit, Delete or ↑ ↓. The pyramid draws them
      grey.
- [ ] Change one of them in its owner and come back: it has changed
      here too. Add an event there: a whole-plot link shows it.
- [ ] Bring in **Chosen parts** only. **Remove the link** on one card,
      then Undo on the status bar: nothing is deleted in the owner.
- [ ] **Open in …** on a linked card: the owner opens on Plot with that
      item chosen.
- [ ] Delete a linked event in its owner: here one line says "1 linked
      event is no longer in …".
- [ ] On a sharing novella, **Give it a plot of its own…**: everything
      it showed is still there, under "From …". Undo: it shares again.
- [ ] Drop a subproject another brings in from: the box says so first.
- [ ] Ask the chat (plot mode) about a linked event: it knows it, as
      "(from …)".
- [ ] A project with one subproject: no Bring in ▸.

**J.8 The project's timeline** (built 16 Dec, round 206; try on a copy first)
- [ ] World ▸ History & Timeline: open an event. Under Location there is
      **Appears in:** with **Change… ▾**. Tick a subproject and one of
      its plot events, then **Save**: the list shows the subproject's
      name as a chip on the event's row.
- [ ] Open the same event again: the chips are there. Untick one and
      press **Cancel**: nothing changed.
- [ ] With more than one subproject, the filter row has **Subproject:
      All ▾**; pick one: the list and the drawn timeline show only its
      events.
- [ ] On Plot, open the plot event you ticked: **On the project's
      timeline:** names the timeline event and its date. Click the name:
      the box is saved and World ▸ History & Timeline opens with the event
      chosen.
- [ ] In a plot event's box ▸ **Connect… ▾**: the timeline's events by
      date; tick one, Save, and see its chip in World.
- [ ] In a plot event's box press **Add to the project's timeline**,
      then **Save**: the event is on the timeline with the plot event's
      title, description, outcome (as its consequences) and characters,
      and no date. The status bar says so with **Undo**: Undo takes it off.
      Do it again, give it a date in World, then Undo: it stays, and the
      status bar says why.
- [ ] Remove a timeline event that has connections: the question says
      how many, and that they are not deleted.
- [ ] A subplot's box has the same row.
- [ ] Use none of it: nothing else has changed, and no
      `….subprojects.json` appears for a project that had none.

**J.9 Beside** (built 16 Dec, round 207; it writes nothing)
- [ ] In a project with more than one subproject, right-click a part of
      another subproject: a short menu, **Show beside** and **Open it and
      show every entry…**. Show beside: a window, "Beside: The Fall ▸
      1. Low Tide", with its text on the page, which you can select and
      copy but not type, paste or drop into. The subproject you are
      writing is still open, at the same chapter.
- [ ] The other entry, **Open it and show every entry…**, opens that part
      and shows its usual menu (Rename, Drafts…, Move to ▸ and the rest).
- [ ] Right-click a part of the open subproject: **Show beside** is the
      first entry. Show the chapter you are writing, type in the editor,
      then click the Beside window: your unsaved words are there.
- [ ] **Plan** above the text opens the outline and beats; your chapter
      notes are not shown.
- [ ] In the window's top row, pick another subproject and another part,
      or **Plot**: the plot as an outline, with "From …" for what it
      brings in. A podcast's parts read "Episode 1: …" in their tooltip.
- [ ] Right-click a subproject ▸ **Show its plot beside**; on Plot, a
      linked card's **Show beside** opens the window at that item.
- [ ] **Open in The Fall** goes there in the main window, to change it.
- [ ] Rename or delete the part shown: the window says so; nothing
      closes and nothing breaks. Esc closes it. Opening another project
      closes it.
- [ ] On a wide screen it opens beside the main window; move and resize
      it, close it, open it again: it comes back where you left it. At
      1024 × 600 it opens within the screen.
- [ ] A Novel with no subprojects shows none of this.

**J.10 and J.11 What a model reads** (J.10 built 16 Dec, round 208; it
writes `"reads"` beside the project only when you change a tick)
- [ ] Right-click a subproject ▸ **Reads from ▸**: every other
      subproject with a tick; the ones it brings a plot in from say
      "(linked)", the ones a part of it is adapted from "(adapted from)",
      and are ticked to start. Hover for what is given.
- [ ] Tick another: the status bar says "… now read …" with **Undo**;
      Undo puts it back. Untick a "(linked)" one: it stays unticked.
- [ ] Ask the chat something only a ticked subproject's plot or a
      summary of one of its parts knows (a summary from the story so
      far, the book check's digest, or the part's plan). The chat's
      **Preview** shows the block, "From other subprojects of this
      project …", in the system prompt, and the RAG tab lists "From other
      subprojects" with each one's size (and what was left out for room).
- [ ] Ask about something said in a ticked subproject's text: a passage
      of it can be found, named "The Fall › …".
- [ ] Untick it and ask again: the chat no longer knows, and its
      Preview has no such block.
- [ ] A Novel with no subprojects, and a project where nothing is
      ticked: no Reads from ▸ (one subproject) or no block, and the chat
      is as before.
- [ ] J.11's figures are in its Round bullet: which uses are on, and
      why. (Built 16 Dec, round 209: the chat, the Critique and the Plot
      AI read the block; drafting does not.)
- [ ] In a project where a subproject reads another: run the Critique
      on one of its chapters where you have changed a fact the other
      subproject fixes (a name, who is alive). A note says so and names
      the other subproject ("contradicts The Fall, …"); it is listed
      under **Across subprojects**, with the chapter's title before it.
- [ ] The same chapter as you wrote it: no such note.
- [ ] Story ▸ Plot ▸ ask the Plot AI for a next event: its answer can
      use what the other subproject's plot and summaries hold.
- [ ] A Novel with one subproject, and a project where nothing is
      ticked: the Critique and the Plot AI are as before.

**J.12 and J.13 Add a project as a subproject** (J.12 built 16 Dec,
round 210)
- [ ] First a writing-only checkpoint of the project you add **to**, and
      `scripts/check_project_safety.py` on both projects and
      `--stores-record`; both again after. Better still, try it first on
      copies of both.
- [ ] File ▸ **Add a Project as a Subproject…** (under Save Project
      As…), or right-click the project's title card ▸ **Add a project as
      a subproject…**; choose another project. The preview lists each
      subproject it would make with its kind, its parts (words, outline,
      beats, notes, saved drafts and backups), its plot, and what is not
      brought. Cancel: nothing changed.
- [ ] Untick one to leave it out, and change a name. A name the project
      already has stops Add until you change it; one it already had when
      the preview opened is offered as "The Fall (Harbour Light)".
- [ ] Add: the first new subproject opens; the status bar says "Added
      “…” as 3 subprojects" with Undo. They are under a group named
      after the project (only when there is more than one), and their
      parts, plans, drafts and plot are there. A podcast project comes
      in as a Podcast. A novella that shared the other project's plot
      shows it under "From …" (it brings in the whole of it).
- [ ] The other project's folder is as it was (its files' dates and
      sizes); open it on its own and it is unchanged.
- [ ] Undo (the status bar, or the title card's right-click ▸ **Undo
      adding “…”**) before you save takes it all away again. Type
      something in an added part first, and Undo keeps it and says why.
      After File ▸ Save Project, Undo is no longer offered.
- [ ] Add the same project a second time: it asks first, with the day
      it was added.
- [ ] (J.13) When the other project has characters or world entries,
      the preview's coloured button reads **Next**: the second page,
      **People and world**, lists each of them under Characters (People
      in a true story), then World's sections in the World screen's
      order, the Encyclopedia and "Older world notes", each ticked, with
      a line of what it is. Back returns to the first page; Cancel still
      changes nothing.
- [ ] (J.13) A character both projects have (the same name, whatever
      the capitals or spaces) is shown in a card, yours and theirs on a
      line each: **Keep mine** (the default) adds nothing; **Keep both**
      adds theirs as "Mara Voss (Harrow Road)"; **Fill in what mine
      lacks** says which fields it would fill and fills only those that
      are empty in yours (a list gains what it lacks). "For all … with
      the same name" sets every one at once, and each can still be
      changed.
- [ ] (J.13) After Add, Characters and World show what came (the status
      bar says "… with 2 characters and 7 world entries"). A faction an
      added event names points at the added faction, or at yours when you
      kept yours; one you left out is named by its name. A character's
      picture is copied into the project's `images/characters` folder (a
      picture that cannot be found is left out and the status bar says
      so). A timeline event that came is connected to the new subprojects
      on World ▸ History & Timeline.
- [ ] (J.13) In a true story, a person who came keeps their role, "on
      the record", how to say the name and Asked for comment (not their
      linked source). Their secret still reaches no model.
- [ ] (J.13) Undo before you save takes the added characters and entries
      away and empties what was filled in, except what you have changed
      since: that is kept and the status bar names it.

**J.14 The sweep** (16 Dec, round 212)

- [ ] On a copy of a project made by an older version of the app that
      still has text under World's older sections (or after adding a
      project that brought "Older world notes", J.13): save, close and
      open it again. The text is still there in the project file (World
      does not show those sections; they are kept, no longer emptied).
- [ ] Both of your projects: open, look at each screen, save, and run
      `scripts/check_project_safety.py`: it passes, and its
      subprojects.json line now says "Reads from changed in N
      subproject(s)" when you have changed a Reads from tick.
- [ ] In the hybrid kind of project, Beside's second list's tooltip says
      "episodes" for a podcast and "videos" for a video series.

### Settings tuned as it writes (phase T, planned in round 166)

Nothing is built yet. T.1 to T.4 change nothing you can see; what they
give you is figures. Each list is what to look at once its piece is done.

**T.1 The gauges and the log** (built in round 190)
- [ ] Its Outcome says, for the box and for Gemma 4, whether each of the
      four settings acts, and whether the box can carry a reply on
      (all four act on both; the box can, by its completions route).
- [ ] Chat, write a beat and a rephrasing as usual: nothing is different.
- [ ] Nothing is logged yet, whatever you tick: `~/.creativeos/` has no
      `sampling_log.jsonl`. The log starts with T.1b's tick, and then
      holds numbers and names of tasks only.

**T.1b The switch, and feedback questions in the chat** (built in round 191)
- [ ] Settings ▸ Data Collection has two more ticks, just above **Tune
      what the app finds from my use**, both unticked: **Tune the
      model's settings from my use** (with **Delete what was learned…**
      under it) and **Ask me about replies in the chat**, greyed until
      the first is ticked. With both unticked the chat is exactly as
      before, and `~/.creativeos/` gets no `sampling_log.jsonl`.
- [ ] Tick only the first and chat: nothing looks different, and
      `~/.creativeos/sampling_log.jsonl` gains a line a reply, with no
      word of your chat in it (open it and look).
- [ ] Tick both and chat on a project that shares its ratings: after
      the session's fifth reply, a longer prose reply may have "How was
      this reply? Good · Flat · Rambling · Repeats itself · Off the
      point   Not now" under it, at most once a day and ten replies
      apart. Hover a word: a sentence says what it means.
- [ ] Click one: the line says "Thanks: noted." and goes when you send
      the next message. **Not now** says "No questions about replies
      for a week."
- [ ] A reply that ends with a question, or one cut off with **Go on**
      under it, never has the line.
- [ ] Leave three questions in a row unanswered (or Not now): Settings
      then says "Paused until …· Ask again" under the second tick;
      **Ask again** lifts it.
- [ ] **Delete what was learned…** (the upper one) asks first, then
      removes the log; it says "Nothing has been learned yet." when
      there is nothing.

**T.1c Look over replies** (built in round 192)
- [ ] Tick only **Tune the model's settings from my use** and chat on a
      project that shares its ratings. After a few longer replies, the
      chat panel's row of chats (the list, New, Delete, Compact) ends in
      a quiet link, **Look over replies (3)**. With the tick off, or
      nothing waiting, it is not there at all. A short reply, or one
      that ends with a question, is not counted.
- [ ] Nothing under any reply says that replies are waiting.
- [ ] Click the link: a small box, "Answer the ones you want to. The
      rest count for nothing.", with up to ten cards. Each card shows
      what you asked, the reply's first three lines (the third ends in
      "…"), **Show all**, and Good · Flat · Rambling · Repeats itself ·
      Off the point.
- [ ] Click a word: it gets a ✓. Click it again: the ✓ goes. **Show
      all** opens the whole reply in place.
- [ ] Answer two, leave the rest, press **Done**: the link's count
      falls by every card shown, and
      `~/.creativeos/sampling_log.jsonl` gains two answer lines, each
      with `"where": "looked_over"`.
- [ ] Open it again with some waiting, answer one, then press **These
      were all fine**: the cards you had not answered become Good. They
      are recorded at half weight (0.5) when you press Done.
- [ ] Delete a chat that had replies waiting: the count falls.
- [ ] Open `~/.creativeos/asking_waiting.json`: ids and numbers only,
      with no word of your replies and no chat titles.
- [ ] **Delete what was learned…** (the upper one) empties it too.

**T.2 The environment** (built in round 193)
- [ ] Nothing to try in the app: chat, write a beat and a rephrasing as
      usual, and nothing is different.
- [ ] Its Outcome lists the spaces (61 gauges, a level for each of the
      four settings), every weight of the reward, what the fake engine
      stands for, and what a simple learner gained on it (0.21 and 0.18
      over today's settings on two of its three themes, with opposite
      settings: a sign the environment carries something to learn, not
      a result for your writing).
- [ ] Its two live checks, one invented prompt each: on the box one
      reply was written in four pieces with the settings changed
      part-way, and still read as one reply; on Gemma 4 the same in
      three pieces.

**T.2b The per-reply model** (built in round 194)
- [ ] Nothing to try in the app: chat and write as usual, and nothing
      is different.
- [ ] Its Outcome gives the number of features (14 about the request,
      356 about the settings), how long a choice and an update take
      (0.5 ms and 1.6 ms), and how often its interval held on the fake
      engine (94%, 85 of 90), with the table of what it chose for each
      theme and what that gained (+0.27, +0.16, +0.02 over today).

**T.3 Explored offline, and the per-reply policy** (round 195)
- [ ] Read the tables in `docs/publishing/sampling_runs.md`: the chat on
      the box first (policy, today and A.40's "sampling" way, each check
      one by one, with intervals), then the other five kinds and Gemma 4.
- [ ] Its Outcome says in its first lines what beat today's settings:
      the chat on the box only, by the rules (+0.046 live), and that the
      rules see little in a chat reply. Decide whether T.5 and T.4 go
      ahead (section 3, T (e) 1).
- [ ] If you like, read a few of the invented chat replies beside their
      settings: `runs/sampling/chat-fast/ab.jsonl` (one line a reply,
      `arm` is policy, today or sampling). They are invented prompts on
      this computer only, kept out of git.
- [ ] Nothing in the app is different: the chat writes as before (the
      gate's entries are in shadow and nothing reads them until T.5).

**T.4 The per-segment policy** (round 197)
- [ ] Its Outcome's table gives settings moved while it writes against
      T.3's choice held and against today: moving added nothing
      (−0.007 [−0.019, +0.002]). It moved 0.32 times a reply and turned
      back 0.24 times; the loop guard never fired.
- [ ] Nothing in the app is different: no new entry in `gate.ON`, and
      the chat on Gemma 4 and on the box writes exactly as after T.5.
- [ ] Answer T (f) in section 3: whether to try Gemma 4 by segment at all.

**T.6 Voice as a goal** (round 198; nothing turned on)
- [ ] Its Outcome says in its first lines whether choosing settings by
      the voice beat today's, per task and model: it did not (interview
      answers on the box and Gemma 4; writing in your voice on the box).
- [ ] With **Tune the model's settings from my use** unticked, an
      interview, a beat, Revise and a rephrasing write exactly as
      before, with nothing new under an answer.
- [ ] Tick it and the questions tick. Interview a character (Write ▸
      Tests ▸ 🎤 Interview ▾) with a few questions that take a long
      answer: now and then (no more than one question a day, counting
      the chat's) an answer of 40 words or more has "Did that sound
      like {name}? Like them · Not like them · Not now" under it, with
      the character's name. Click one: it says thanks in place. Not now
      quiets it for a week. An OOC question never has it.
- [ ] **Look over replies** (the link in the chat's row of chats) now
      shows interview answers among the chat's replies, each with
      "You asked:", the answer, and Like them · Not like them. Delete an
      interview from 🎤 ▸ Kept: its answers leave the list.
- [ ] After some answers, run
      `venv/bin/python scripts/sampling_voice_agreement.py`: how often the
      voice measure agrees with you (it is switched off under 4 in 5,
      from 20 answers).
- [ ] Set the model's row to Fixed: the interview answers exactly as
      before.
- [ ] Answer T (p), T (s) and T (t) in section 3.

**T.5 In the app** (round 196; the chat only)
- [ ] With **Tune the model's settings from my use** unticked (as it
      starts), the chat, the beat, the rephrasings and revise write
      exactly as before.
- [ ] Tick it. **A server… ▸ Models on this server**, with `fast` (or
      `critic`) chosen, has one row under Speed, **Settings while it
      writes: Fixed · Tuned**, saying "Chat replies: in shadow" with
      what has been measured, and a **Turn on** link. Settings ▸ Models
      with Gemma 4 26B-A4B chosen has the same row under its limits. A
      model with no tuned kind says "Nothing measured yet". Untick the
      tick: the row greys, with a tooltip saying why.
- [ ] In shadow, chat as usual for a few days (the chat writes exactly
      as before), answering the question under a reply when it comes;
      then run `venv/bin/python scripts/sampling_shadow_report.py`: how
      often the tuned choice differed from today's, why it fell back,
      and how your answers compare. **On the box expect "out of range"
      for nearly every chat reply** (the chat asks for 2,000 tokens; the
      policy learned at 450 to 750: section 3, T.5 (a)); Gemma 4's chat
      is in range.
- [ ] Click **Turn on** for Gemma 4's chat replies and press Save &
      Apply. Replies should be no worse; the row then says "on".
- [ ] Choose **Fixed** on the row and save: the app writes exactly as
      before for that model, whatever the tick says.
- [ ] **Delete what was learned…** (beside the tick) also removes the
      tuned settings learned here; the shipped starting policy stays.
- [ ] If a tuned kind does worse, it goes back to shadow by itself and
      the status bar says so once ("Settings while it writes: back to
      fixed for chat replies (it was doing worse).").

### The right context (phase X, planned in round 167)

Nothing is built yet. Each list is what to look at once its piece is
done. X.1 gives you figures, not changes; X.2 gives figures and four
small mends; X.3 the budget, with three tasks moved onto it and a line
in Task Routing.

**X.1 The sweep** (round 176)
- [ ] Read `docs/publishing/task_table.md`: every task, the model
      setting it uses, and how many of the eighteen size cases fail
      today (the last column; 56 tasks fail at least one).
- [ ] Read the Outcome of X.1 for the ten worst tasks and the 17 files
      not swept, with their reasons.
- [ ] Nothing in the app looks or works differently: X.1 only measures.

**X.2 The search's test set, and its plain faults** (round 177)
- [ ] Read `docs/publishing/retrieval_scores.md`: two rows, before and
      after (overall 0.306, then 0.539).
- [ ] In the chat's Plot or Write mode, ask something that needs a
      faction's or a place's entry, by its name (with a model that uses
      the lookups). Open Preview: the lookup results hold that entry, not
      "no matches".
- [ ] Ask the chat about something in an earlier chapter. Open Preview:
      each item under RELEVANT PROJECT ELEMENTS ends at the end of a
      sentence, and there are more of them than before.
- [ ] With a reference library installed (Settings ▸ Knowledge Bases), ask
      the chat or World word a question written as a sentence, with a
      question mark: the article comes back under its own heading.
- [ ] Asking about something by another form of the word, or in one
      word after a question, still finds little: that is X.4 and X.6.

**X.3 One budget for every request** (round 178)
- [ ] In Settings ▸ Task Routing give Critique & analysis a small model
      (one whose context is 4,096 in Settings ▸ Models): a line under
      the row says "Too small for the critique reports: it needs about
      6,230 tokens at the least…". Give it a large one, or put it back
      to (default): no line. Nothing is saved until you press Save &
      Apply, as before.
- [ ] Run a critique report (Pacing, say) with a model: its last
      section, NEXT REVISION PASS, is whole. On a model whose longest
      reply is short (Settings ▸ Models, Longest reply 512), the report
      is carried on and, if still unfinished, ends with a line saying
      the model stopped at its longest reply.
- [ ] Ask the chat for a world check with a model chosen for
      Worldbuilding: if an answer cannot be read, the last line says
      "could not be read, so … not checked (not taken as agreeing)"
      instead of counting it as no conflict.
- [ ] Draft a chapter with a small model on Writing: "How the chapter
      before ends" in the brief (Preview) is the end of the chapter
      before, not its beginning.

**X.4 One way in to the search** (round 179)
- [ ] Open World word twice: the second time it opens at once (the
      project's index is built once and shared; before, each opening
      built its own).
- [ ] Ask the chat about a character while their chapter is open, then
      open Preview: nothing is there twice (no piece of the open
      chapter among the found items).
- [ ] In the chat, ask about a guild, then answer the next reply with
      one word ("Yes." or "proceed"), and open Preview: what was found
      is still about that guild, and each item says what it is ("FROM
      YOUR WORLD · faction", "FROM YOUR CHARACTERS · character").
- [ ] Use World word, Rephrase, Strengthen and a critique report as
      usual: they work as before. What they are given can't be seen on
      screen; the tests check that it never includes the passage's own
      chapter, a later chapter, or the element's own card.

**X.5 Your word on what was found** (round 180)
- [ ] Settings (the CreativeOS settings) ▸ Data Collection has one more
      tick, **Tune what the app finds from my use**, unticked. Unticked,
      the chat's Preview is as before and nothing is written.
- [ ] Tick it, ask the chat something, open Preview ▸ 🔍 RAG breakdown:
      under "What the last reply was given" each item has its kind,
      name and first line, and **Useful · Not for this** on the right;
      under them **Something missing? Find it…**; below, what your
      message now would be given, as before.
- [ ] Mark one item **Useful** and another **Not for this**: each shows
      a ✓. A file `<project>.found.json` appears beside the project
      only after **Not for this**. Click **Not for this** again: the ✓
      goes, and so does the entry in the file.
- [ ] Click **Something missing? Find it…**, type a name, press Enter,
      and click what should have been found: it gets a ✓ and is added
      to the file.
- [ ] Untick the tick and open Preview again: the links are gone and
      the tab reads as before.
- [ ] **Delete what was learned…** asks first; No keeps everything; Yes
      deletes the app's note, and `<project>.found.json` stays.

**X.6 Better finding with no model** (round 181)
- [ ] The new scoring is switched on (the test set's score rose from
      0.635 to 0.802; the brief's Outcome has the figures by task). Ask
      the chat about a character by their other name (a name in an "Also
      called:" line of their notes): their card is in the Preview's 🔍
      tab, near the top.
- [ ] Ask about something using another form of the word its entry uses
      (its entry says "rules", you ask about "ruling"; it says "the
      Pilot", you ask about "the pilots"): the entry is found.
- [ ] Ask about a thing by its exact name ("What happened in the Chart
      Flood?"): its own entry comes before the other entries that share
      a word of its name (the other floods).
- [ ] Rephrase or World word on a word from your world: the world's own
      entry comes before chapter plans and plot lines that only share
      the word.
- [ ] Strengthen an element: what it is given is more often scenes and
      cards that name it, and less often its siblings ("Guild" in every
      faction).

**X.7 Finding by meaning** (round 182; measured in round 201 with your
`bge-small-en-v1.5`: the gate fails, 0.802 with words alone and 0.700
with meaning, so it stays Off until you choose it)
- [ ] With **Search by meaning** Off, the chat finds what it found
      before.
- [ ] Settings ▸ Task Routing: **Search by meaning** is the last row of
      Task → model, set to Off, offering only models on this computer
      and on your server (since X.7b it is always shown). Choose one,
      open a project, wait a moment, and ask the chat something that
      shares no word with its answer: the answer's entry is in the
      Preview's 🔍 tab.
- [ ] Set it back to Off: the search is by words again, and the vectors
      kept for that model are deleted (`~/.creativeos/meaning/`).

**X.7b An embedding model, added, downloaded and chosen** (round 201)
- [ ] Settings ▸ Models, at the end of the list: **bge-small-en-v1.5**
      has a card of its own, marked ≈. Its chip reads *On this
      computer*, the line under its name starts *Search by meaning*, and
      its one button is **Use for search**. It never offers **Use as
      main model**. Click the card: it says what it is, that it reads
      the first 512 tokens, and what the measure found; no token boxes.
- [ ] Press **Use for search**, then Save. Settings ▸ Task Routing:
      **Search by meaning** is the last row of Task → model and shows
      the same model. The line under it reads "On the app's test set it
      found less than words alone: 0.80 to 0.70." The launcher's
      Settings ▸ Per-Task Models has the same row.
- [ ] Open a project, wait a moment, and ask the chat something that
      shares no word with its answer: the answer's entry is in the
      Preview's 🔍 tab.
- [ ] Task Routing, any task's list and **Every task**; the Active
      Local Model list: the embedding model is in none of them.
- [ ] Models ▸ **Add a model…** ▸ Hugging Face (download): type
      `BAAI/bge-base-en-v1.5`. The tick **For Search by meaning (an
      embedding model)** sets itself and the three token boxes go.
      (Cancel unless you want it: about 440 MB.)
- [ ] The launcher ▸ Local Models Hub: the model is listed (with *All
      kinds*), its kind *🔎 Search by meaning*, On disk *Yes*. **Load**
      and **Unload** are off. **▶ Run on selected model** is its Test:
      "Each text became 384 numbers. The two sentences that mean the
      same came out nearer each other (0.74) than the third (0.38)."
      (about 2 seconds).
- [ ] In the Hub, ➕ Add `sentence-transformers/all-MiniLM-L6-v2`: it is
      listed as *Search by meaning*, On disk *No*, and not pinned. (Leave
      it, or 🗑 Delete… it: that asks first.)
- [ ] On its card, **Stop using it**, then Save: Search by meaning
      reads Off and the search is by words again.
- [ ] Settings at 1024 × 600 and at 150%: the row and the cards fit.

**X.8 The search tuned from your word** (round 183)
- [ ] With **Tune what the app finds from my use** ticked, ask the chat
      something, open Preview ▸ 🔍 and mark an item **Not for this**.
      Ask a similar question: the item is gone, and the 🔍 tab's last
      line reads "At your word: left out … (Put back)".
- [ ] Click **Put back**: it says "put back", and the next question
      finds the item again.
- [ ] Under **Something missing? Find it…** pick an item for a question
      that names a character; ask again naming that character: the item
      comes first, listed as "put first" with **Put back**.
- [ ] Ask the same question for another task (World word, Rephrase): your
      chat marks change nothing there.
- [ ] Open the CreativeOS settings ▸ Data Collection: under the tick,
      **What the app finds: As built**, and a line counting your marks
      ("… marks so far. Tuned can be chosen once there are 100 marks.").
      **Tuned from my use** is greyed; picking it says why not.
- [ ] (Later, with 100 marks or more) the line gives the check's figures
      and, if they pass, Tuned can be chosen. `scripts/retrieval_tune_report.py`
      prints the same check from your log (read only).
- [ ] **Delete what was learned…**: the line goes back to 0 marks and the
      choice to As built; your projects' marks (Not for this) still work.

**X.9 Drafting and revising, fitted** (round 184)
- [ ] Give Writing a small model in Settings ▸ Task Routing (8,192
      tokens or less). Draft a beat of a chapter with a long outline
      (twenty beats or more): the beat is written whole, and the run's
      notes say what was left out to fit the model.
- [ ] Ask for an outline of a long chapter on that model: it comes back
      whole (asked in rounds), or the chat says the model's reply stopped
      before it was finished.
- [ ] Select a long passage (three hundred words or more) and open
      Rephrase with four options: four whole options come back, or a
      plain sentence saying the request is too long, naming Settings ▸
      Task Routing.
- [ ] In the Rephrase chat after several rounds of versions, ask for
      another: the newest versions are still referred to by their numbers.
- [ ] Adapt a long scene (four thousand words) into a podcast episode on
      that model: all of it is adapted, or what could not be is named.
- [ ] Revise a chapter from a long critique report on that model: the
      notes cover the whole report.
- [ ] With a roomy model, do the same: nothing looks different from
      before.

**X.10 Critique and checks, fitted** (round 185)
- [ ] On a long book run the book check and read Loose threads: a
      setup paid off late is not reported, and one never paid off is.
      With a small model for the book check, its line under the check
      says how the outline was read.
- [ ] Run Open promises on a series: a promise made in a part's last
      lines is found. With a small model, the line under the list says
      it read the opening and close of each part.
- [ ] Give Critique a small model (8,192 tokens or less) and run a report
      on a long chapter: the report ends with a line saying what it read
      ("To fit the model, it read the first … and last … words"), naming
      Settings ▸ Task Routing.
- [ ] With a roomy model, run the same report: no such line, and the
      report speaks of the chapter's end too.
- [ ] Critique this passage on a long passage with that small model: the
      rewrites come whole, and a line under the discussion says they
      were asked one at a time.
- [ ] Analyze ▾ › Claims on a long chapter: the line at the end says how
      many sentences the model read.
- [ ] Overly descriptive on a long chapter with that small model: the
      line beside the result says how much of the text it looked through.

**X.11 The chat, the plot, the world and the characters, fitted** (round 186)
- [ ] With a small model as General chat (8,192 tokens or less), open a
      long chapter and ask about a minor character by name: their card is
      in Preview, and a line under the answer says what was shortened.
- [ ] In a project with a summary, ask about the same minor character on
      a roomy model: their card is in Preview beside the summary.
- [ ] In Write mode on that small model ask for a long passage (2,000
      words): it writes what the model can, says how many words it can
      write at a time, and carries on when you ask.
- [ ] Give General chat a model set to Large but with a small window: a
      line under the first answer says it was given the shorter
      instructions.
- [ ] On the small model, ask the chat to rename a faction: it offers
      the change. Ask a plain question: the answer comes with no change
      offered.
- [ ] Plot tab ▸ Discuss on a 16,384 model with a long chapter open: it
      answers (before, it was refused), and says what was shortened.
- [ ] Strengthen a place: what it reads is not the place's own card.
- [ ] With a roomy model, use the chat in each mode: nothing looks
      different from before, but for the named cards beside a summary.

**X.12 Prompts and rules: drafting and revising**
- [ ] Draft a beat in a podcast and in an article: the podcast's comes
      back as a script (speakers' labels), the article's as an article.
- [ ] Sharpen a sentence: one sentence comes back.
- [ ] In a Novel, draft a beat and revise a passage: nothing reads
      differently from before but the reply's wording (no heading or
      note before the prose).
- [ ] Its Outcome lists each change with its measure before and after,
      and the one put back (reshape).

**X.13 Prompts and rules: critique, checks and the chat**
- [ ] With a small model as the General chat's, use Write mode and Plot
      mode in the chat: Write still comes back as a beat, Plot answers
      with the chapters' and events' names.
- [ ] Plot tab ▸ Discuss with a small model: ask "what are my themes?"
      with none set; it says there are none rather than inventing them.
- [ ] Open a podcast and ask the chat about "this episode": its answer
      and the checks say "episode", never "chapter".
- [ ] Set a model for Worldbuilding in Settings ▸ Task Routing: the
      Worldbuilding chat uses it; with none set, it uses the General one.
- [ ] Its Outcome lists each change with its measure before and after,
      and the two put back (story check apart, the judges' answer line).

**X.13b Prompts that carry a personality and a voice** (round 189)
- [ ] Interview a character at the end of an early chapter: nothing
      from later is in their answers, and 👁 Preview shows only lines
      from up to that chapter.
- [ ] Ask two characters the same question: two manners.
- [ ] Ask one character about two different things and look at
      👁 Preview each time: the first lines shown change with the
      question (at most two on its subject), the rest are their most
      typical.
- [ ] A character whose page lists traits (say "guarded"): Preview shows
      HOW IT SHOWS WHEN YOU SPEAK, your own "speaks:" words first and
      unchanged, then a line for each trait.
- [ ] A character with no lines yet: Preview has no "not read yet"; it
      says to build the voice from the notes.
- [ ] Type OOC: after an answer: it lists the lines it was shown, the
      same ones the answer was given.
- [ ] Its Outcome gives, for each prompt, how often answers were
      nearest their own character before and after, and the four
      changes put back.

**X.14 The phase's sweep** (round 199)
- [ ] Its Outcome answers your four questions, each with a figure.
- [ ] Read [task_table.md](task_table.md): four new columns (Bank, House
      rules, Kind, Ends) and, under the table, every task that does not
      meet the standard for prompts, with why.
- [ ] Read the table at the end of [right_context.md](right_context.md):
      each finding of 11 December, mended (by which piece) or not (why).
- [ ] In a true-story project (Journalism, or one ticked a true
      story): Critique ▸ Analyze ▸ the character check. The request as
      sent (in the AI debug panel) lists each person without a
      **Notes:** line. In a Novel the notes are there as before.
- [ ] Nothing else should look or read differently: the search's score
      is still 0.802 and the sweep's baseline still empty.

### Dataset Curation (Y.1, round 175)

- [ ] On the launcher, the 🎓 tile says Dataset Curation. It opens one
      page; there are no Back and Next buttons.
- [ ] Section 7 shows the readiness box, then the rating floor, Expand
      corpus windows, Purpose fit and **Hold out a validation set**
      (on, 15%).
- [ ] 📤 Export Dataset with the hold-out on: two files appear,
      `name.jsonl` and `name.val.jsonl`, and the message gives both
      counts. With it off, there is one file, as before.
- [ ] Load a preset you saved in the old Training Studio, then save it
      again under a new name. The training tool still finds its base
      model and epochs.
- [ ] 🗑 Manage trained models… opens the Local Models Hub. A second
      click brings the same window forward.
- [ ] Corpus Library ▸ ➕ Add custom…: the Format list ends with Hugging
      Face dataset, File or folder on this computer, Rows file at a URL,
      DVC repository, Git repository and Cloud bucket. Each changes the
      hint in the box below it. The file choice shows Browse….
- [ ] Add one of your own JSONL or CSV files that way, tick it and press
      ⬇ Download checked. Its rows appear in 🔎 Browse rows… as one
      collection.
- [ ] In the Local Models Hub, 🗑 Delete… a built-in model (it hides it),
      then 👁 Hidden models…: tick it and Save, and it is back in the list.

### A Studio for each subproject (phase B, planned in round 177)

Nothing is built yet. Each list is what to try once its piece is done.
For B.1, B.5 and B.6 use a copy of a project first, or take a
checkpoint **with** "Include Video Studio" ticked, this once.

**B.1 How the Studios are held** (built 16 Dec, round 213; no screen
changes. Its warning, not to try a new subproject's Studio on a real
project, is lifted by B.2, round 214)
- [ ] Both of your projects open and their Studio shows what it showed,
      in every subproject.
- [ ] Save, and look beside the project file: there is no
      `studios.json`, and no subproject's `subproject.json` gained a
      `"studio"` part.
- [ ] `scripts/check_project_safety.py` passes on both, and prints
      "Studios: 1 (0 of their own); every card in one Studio" for a
      project whose Studio has been opened. (If your part last worked on
      in the Studio is in a novella, its screen step may say
      `video_studio` changed after the window saved: the Studio forgets
      that part on a switch, as it did before B.1; B.2 mends it.)

**B.2 Every reader, the right Studio** (built 16 Dec, round 214)
- [ ] On a copy: ＋ New subproject…, open its Studio: it is empty and
      the status line reads "…'s Studio: 0 scene(s), 0 hop(s)". Add a
      card. Open another subproject: its Studio shows its own cards and
      not the new one. Come back: the new card is there.
- [ ] Switch between two of your older subprojects: the Studio does not
      flicker, the title bar's "unsaved" mark does not appear, and the
      chapter you were last working on is chosen again when you come
      back (in between it shows "All chapters").
- [ ] Add a card in one subproject and open another at once: reopen the
      project; the card is in the first subproject's Studio.
- [ ] A chapter marked ▶ in the list (a video you added) is still
      marked after you work in another subproject and save.
- [ ] Delete a card: it asks as before and its clip files go. (A file
      another Studio's card uses is kept; that can happen once B.7
      copies cards.)
- [ ] Move a chapter with cards (drag it) into the new subproject: its
      cards go with it to that Studio; Undo brings them back.
- [ ] Open the slide editor, then open another subproject: the slide
      editor's chapter window still shows and saves the chapters it
      opened on.
- [ ] Every tool of the Studio's two views, each editor, Save and Load
      of a storyboard and the chat's "add a scene" work as before. With
      a Studio of its own open, the chat's note ends "It is in …'s
      Studio."
- [ ] Restore a checkpoint while a subproject with its own Studio is
      open: the Studio shows that subproject's cards.

**B.3 The tabs, and a Studio of its own** (built 16 Dec, round 215)
- [ ] Open a Video series subproject: the line reads Write · Studio ·
      Plot · Revise · Publish. Open a novel: Studio is last, as before.
      The screen in front does not change when the tab moves.
- [ ] Change the open subproject's kind (right-click ▸ Kind ▸) to Video
      series and back: the Studio tab moves each time.
- [ ] Right-click the Studio tab ▸ Open in Its Own Window, switch
      subprojects, bring it back: it lands in the right place.
- [ ] Drag Plot after Publish, then switch subprojects: your order is
      left alone (until the app is next started, as before).
- [ ] In an older novella's Studio: "… shares …'s Studio. Give it a
      Studio of its own…" at the top, in both Studio and Board. The box
      says how many scene cards and decks go with it, how many stay, and
      how many lines will no longer be drawn. Cancel: nothing changes.
      Give it its own: only the cards of its own chapters are left, and
      the status line reads "…'s Studio: …". Undo on the status bar puts
      it back.
- [ ] A new subproject's Studio, empty: "…'s Studio. Its cards are its
      own." Add a card: the line goes.
- [ ] A project with one subproject shows nothing new.

**B.4 A card's text from any subproject** (built 16 Dec, round 216)
- [ ] In a card's editor, Pull from chapter: the list shows this
      subproject's parts, then **Adapted from** (when the card's part is
      adapted from another), then each other subproject under its name,
      its parts in its own words ("Episode 1: …"). The headings cannot be
      chosen. Choose a chapter of another one and pull a passage: the
      card stays where it is on the board.
- [ ] In a project with one subproject the list is exactly as before.
- [ ] AI fill from chapter offers this subproject's parts and each other
      subproject's. Fill from another one's chapter: the new cards are in
      the Studio you are in, and Ask AI to improve on one of them knows
      that chapter.
- [ ] Open the slide or video editor, then its chapter window: a part of
      another subproject that a card reads is listed after yours, named
      "The Storm › Chapter 3: …". It is read-only, Save is greyed, a line
      says "This text is The Storm's.", and **Open in The Storm** opens
      that subproject with the part open. Your own parts save as before.

**B.5 and B.6 A video series from today's cards** (built 16 Dec, rounds
217 and 218; a copy or a checkpoint first)
- [ ] In a Studio with cards (the first subproject's, or one that
      shares it): "These cards can become a video series of their own.
      Make a video series… · Not now", in both Studio and Board. Make the
      window narrow: the sentence goes and the two links stay. In an
      older novella that shares the Studio, this line shows instead of
      "… shares …'s Studio" until you take it or say Not now.
- [ ] Not now: the line goes, and stays gone after you reopen the
      project. More ▾ (Board: the +) still has "Make a video series
      from these cards…".
- [ ] The box lists each subproject with the chapters that have cards,
      ticked ("1. Cold Case · 2 cards, 1 deck"), then "Cards tied to no
      chapter", and says what will be made. A video you added to its own
      chapter or episode is listed under the list as staying (hover it
      for which). Untick a chapter: the counts change; untick a
      subproject's heading: its chapters untick. Untick everything, or
      type a name already in the project: the button greys. Cancel:
      nothing changed.
- [ ] Make the video series: a new subproject appears in the list with
      a video for each ticked chapter, each empty, and the subproject you
      were in stays open. The status bar says "Made “…”: N videos, N
      cards" with Undo and Open it. Open one video's right-click ▸
      Adapted from ▸: its chapter is ticked.
- [ ] Click Open it, then Undo: a box says the series is open; open
      another subproject and Undo works (until you save with File ▸
      Save, which ends the Undo).
- [ ] Open the new subproject's Studio: the cards are there, under
      their videos, with their clips, pictures and sound playing as
      before. The old Studio no longer shows them.
- [ ] Ask the AI director to rewrite one of those cards: it still knows
      the chapter the card came from.
- [ ] Two chapters with the same title in two subprojects: their videos
      are "Low Tide (The Fall)" and "Low Tide (The Return)".
- [ ] Undo on the status bar puts everything back.
- [ ] Make another, type a line in one of its videos, then Undo: it is
      refused, naming that video ("“Low Water” has a script now"), and
      nothing changes.
- [ ] The folder `<project>_video_studio` has the same files as before.
- [ ] `scripts/check_project_safety.py` passes.

**B.7 Cards as a copy** (built in round 219; on a copy of a project)
- [ ] In a Novel with no novella: no Bring in… anywhere in the Studio.
- [ ] In a project with two subprojects, one with a Studio of its own:
      Bring in… is on the Studio's second row after More ▾ (the Board
      view; the Studio view when the window is wide; narrow, it is under
      More ▾, above "Make a video series…").
- [ ] Bring in…: From lists the other Studios that have cards; the cards
      are under their chapters with their picture, name and length. Tick
      two (or All), choose Put them under, Copy: they appear here, chosen,
      and the status bar says "Copied 2 cards from …" with Undo. The
      other Studio still has its own, unchanged.
- [ ] Hover a copy in the strip, or on the board: its tooltip ends
      "Copied from …". No other card says anything new.
- [ ] Undo on the status bar: the copies go; the folder
      `<project>_video_studio` still has every file.
- [ ] In the original's Studio, make its narration again (the scene
      editor's TTS) or generate a clip after removing one: the copy's
      sound and clip still play as they did (the new file is made beside
      the old one).
- [ ] Delete the original: the copy still plays. Delete the copy: now
      the files go.
- [ ] Save, close and reopen: the copies are where you put them.
- [ ] `scripts/check_project_safety.py` passes.

**B.8 Cards linked** (built in round 220; on a copy of a project)
- [ ] Bring in… ▸ Link (above Copy), tick two cards, Link: they show at
      the end of the strip after the "+", under "From …", with a dashed
      edge and a chip naming their subproject; the status bar says
      "Linked 2 cards from …" with Undo (until your save).
- [ ] Tick "All of its cards, and new ones as they are made" instead:
      Put them under and the list go grey; a card made later in its own
      Studio shows here too.
- [ ] Click a linked card: the preview shows it; the prompt cannot be
      typed in; Generate and Edit scene… are off; the inspector says
      "From … · read-only here." Dragging it does nothing; the running
      time counts this Studio's own cards only.
- [ ] Rename one in its own Studio, come back: it is renamed here.
- [ ] Right-click it: Open in … goes there with the card chosen; Copy it
      here makes a copy (B.7); Remove the link asks first (this card only,
      or the whole link for "all") and deletes nothing.
- [ ] The Board view: no linked card on the grid; open the side panel
      (▶◀): "Linked cards", "From … · 2 cards"; click it and choose one:
      the Studio view shows it.
- [ ] Delete a linked card in its own Studio, come back: one quiet line,
      "1 linked card is no longer in … · Remove the link".
- [ ] ▶ Video ▸ Arrange… on a chapter: ＋ Card… adds a linked card as a
      segment; Export MP4 plays its clip.
- [ ] Save, close and reopen: the links are there.
- [ ] `scripts/check_project_safety.py` passes.

**B.9 and B.10 What the Studio's models read** (B.9 built in round 221;
B.10 in round 222: the rewrite, actions and the slide assistant on for
every model, AI fill only for a model on this computer)
- [ ] In a subproject whose Studio links or copied another's cards (or
      reads a card's text from it), right-click it ▸ Reads from ▸: that
      subproject is ticked, "(cards linked)", "(cards copied)" or
      "(cards' text)". Untick it: the status bar says so, with Undo.
- [ ] In a Novel (one subproject): AI fill, Ask AI to improve, AI:
      extract from prose and the slide assistant behave exactly as
      before; no new line on their buttons or status.
- [ ] Read the table of figures in B.10's Outcome
      (`tier_runs/2026-12-16-studio-context.md`): which uses are on.
- [ ] In a video series that links a plot from your novel, open a card
      and hover Ask AI to improve: its tooltip ends "From other
      subprojects: …" naming what is read. Ask it to "Name the
      lighthouse": it uses the name your other subproject gives.
- [ ] Open a deck's slide assistant there and ask for a caption: while
      it works, "Thinking…" names what it reads.
- [ ] AI fill a video there with your server model: as before, with no
      line (AI fill is off on a server). With a model on this computer
      the status line names what it reads.
- [ ] Untick the novel under Reads from ▸ and ask again: it is no
      longer drawn on.

**B.11 The sweep** (swept in round 223)
- [ ] Open one project in the version of the app from before phase B:
      every card is on its one board.
- [ ] Run the safety check on both projects (`scripts/check_project_safety.py
      "<project file>"`). The session ran it on both, read-only, on 16
      Dec: each "safe", one Studio, no `studios.json` yet. Once you use
      phase B, its `studios.json` line also counts card links, copied
      cards, cards reading another part and a hidden offer (counts only).
- [ ] ~~Until question B.11 (b) is decided, **Load** a storyboard only
      into the Studio it was saved from.~~ Fixed in round 224 (below).
- [ ] Glance at *As built (B.11)* in `subproject_studios.md`: where the
      built Studio differs from the design.
- [ ] On a copy: right-click a chapter that has cards, in a subproject
      with a Studio of its own, and try its video entries (▶ Video ▸):
      the one capability line tried by hand rather than in a test.

**Your recommendations taken** (round 225)
- [ ] On a copy: make a checkpoint, change a chapter, restore the
      checkpoint. Write shows the chapter as it was, straight away (no
      reopening needed).
- [ ] With your server model chosen for the Studio, in a subproject that
      reads another: AI fill a chapter. The status line names what it
      reads, and the cards may use the other book's names.
- [ ] With Gemma 4 chosen: AI fill a chapter. The cards come back as the
      model wrote them, without dropping to plain cards, and it reads
      nothing from the other subprojects (off there now).

**B.11 (b) fixed: a storyboard loaded across Studios** (round 224)
- [ ] On a copy with two subprojects that each have a Studio of their
      own: **Save board** in one, switch, **Load** it in the other. The
      cards come in, and the status line ends "… card(s) were already in
      another Studio, so they came in as copies with new ids" (and how
      many are tied to no part). The first Studio still has its own.
- [ ] Select one of the loaded cards: it says where it was copied from,
      as a card from **Bring in… ▸ Copy** does.
- [ ] Save, close and reopen: each Studio has the cards it had; run the
      safety check: "safe", and no "card(s) are in two Studios".
- [ ] Load a board back into the Studio it was saved from: it replaces
      the board as before, and the status line says nothing new.

### One list, one page, one panel (phase E, planned in round 203)

Nothing is built yet. Phase E starts after J.14, on a branch you make;
say its name when you start ("Do E.1 on branch …"). There is one
layout: on the branch the app changes piece by piece, and the main
line keeps today's until you merge. Nothing here stores anything in a
project, so your real projects are safe to open on the branch.

**E.1 Today written down** (nothing looks different)
- [ ] The app looks exactly as it did.
- [ ] Glance at `tests/data/layout_capabilities.json`: it is the list
      of everything you can do from the tabs, the ribbon, the panel
      and the list today. Say if something you use is missing.

**E.2 The list beside every screen**
- [ ] The list is at the left of every screen, in Light as well as
      Nocturne, and in a narrow window.
- [ ] ‹ List closes it to a strip; **List ›** brings it back, on every
      screen.
- [ ] At your smallest window, on Plot: opening the side panel closes
      the list, and opening the list closes the panel. On Write both
      stay.
- [ ] The tabs above the screens are still there and work as before.

**E.2b The screens are rows of the list**
- [ ] The first start says once: "The tabs are now in the list at the
      left."
- [ ] There are no tabs above the screens. Under the title card:
      Characters, World (Timeline and Encyclopedia under it), Prose
      Profile, Visuals. Under the open subproject: Plot, Revise,
      Publish, Studio, then its chapters.
- [ ] Click each row: its screen shows, and the row is the one drawn
      as chosen. Click a chapter: you are back on Write, on it.
- [ ] On Plot, the chapter you were in still has its dot, and nothing
      asks to be saved.
- [ ] The ▾ on the title card closes the project's rows and opens
      them; it is remembered.
- [ ] Right-click a row ▸ Open in Its Own Window; click the row to
      bring that window forward; bring it back.
- [ ] Prev, Next, the move buttons, dragging a chapter and every
      right-click of the list work as before.
- [ ] Switch subproject: the four rows move under the one you opened.

**E.3 One line of tools**
- [ ] On Write the font, size, B, I, U, the style and Improve are
      always there.
- [ ] Review ▾, Insert ▾, Draft ▾ and Tests ▾ each hold what the tab
      of that name held, in the same order. Try one thing from each.
- [ ] "✓ Checks" in Review ▾ shows its count, as the button did.
- [ ] Narrow the window: the four fold into More ▾ before anything is
      cut.

**E.4 Feedback holds the Companion**
- [ ] The panel reads Planner · Feedback · Chat. Feedback shows This
      chapter · Whole book · Results, the Companion's sections, then
      From the Critique and From the Improve window, then ＋ Feedback
      and Analysis.
- [ ] Everything that used to open the Companion opens Feedback at
      the right section: Find the next fixes, a fix's "why", Reader's
      eye, a Tests result, the final sweep's link.
- [ ] Away from Write (on Plot, say) the panel has the same tabs.

**E.4b Empty sections shut**
- [ ] In Feedback, a section with nothing in it is shut. Write a
      paragraph: Notes as you write opens when something arrives.
- [ ] A section you shut stays shut when more arrives; one you opened
      stays open when it is empty.
- [ ] Open a project, look at Feedback, close without clicking a
      heading: `companion_state.json` beside the project has not
      changed (its date is what it was).

**E.5 The chat's head**
- [ ] The chat shows the chooser, Mode, the box, Send, 🎤 and More ▾.
- [ ] More ▾ holds New chat, Clear, Delete, Compact, ＋ Arc event,
      📌 Remember, 👁 Preview what is sent and Prompt height ▸. Try
      each.

**E.6 The preview's pages** (no screen)
- [ ] Export ▸ Publisher Ready and Export for Kindle on a chapter you
      know: the files are what they were.

**E.7 The Preview tab**
- [ ] The panel reads Preview · Planner · Feedback · Chat. Preview
      shows the chapter you are in as a manuscript page: Times, double
      spaced, your surname and the title at the top.
- [ ] Open another chapter: the preview shows it. (It does not follow
      your typing until E.7b: click another tab and back to see a
      change.)
- [ ] Show as ▾: E-book and Printed page. Each says in its tooltip how
      close it is to the real thing.
- [ ] Export… opens the export for the look showing; Print… for
      Printed page.
- [ ] A note, an annotation or a comment in the chapter is not in the
      preview.

**E.7b The preview follows the typing**
- [ ] Type: about a second after you stop, the preview follows, and
      keeps the paragraph you are in in view.
- [ ] Scroll the preview yourself: it stays there until you move to
      another paragraph.
- [ ] Typing in your longest chapter with Preview showing feels as it
      does with the panel closed.

**E.8 The preview for the other kinds**
- [ ] Open a podcast or video series subproject: Show as ▾ offers its
      script, two columns and teleprompter. Open an article: Article.

**E.9 Fewer standing words**
- [ ] The line under the list is gone; hover over the list for it.
- [ ] The status line reads "… words · … in all". Click it: the
      reading figures and the grammar line show; click again: they go.
- [ ] With no daily target: one link, "Set a daily target…". With one:
      the box as before.
- [ ] Read the Outcome's list of other standing texts and say which
      you want gone.

**E.10 Find anything** (only if you said yes to E (c))
- [ ] Ctrl+K, type "export": the Export menu's entries, each with
      where it lives. Choose one: it runs.
- [ ] Type the name of something in a menu you rarely open: it is
      found, with its place.
- [ ] Nothing you wrote (a chapter's title, a character) is listed.

**E.11 The sweep**
- [ ] Read the Outcome: the table of counts beside the ones from
      before, the number of clicks for the first five minutes, and the
      list of tests that changed with what each proves now.
- [ ] Both projects: every screen opens;
      `scripts/check_project_safety.py` passes on both.
- [ ] Open a project with the main line's app after using the branch's
      on it: it opens as it always did.

**E.12 The old drawing taken out** (start it only when you are sure of
the new frame)
- [ ] Nothing looks different from before this piece.

### Articles, op-eds and papers (phase Z, planned in round 225)

Nothing is built yet. Phase Z starts after E.8, in the new frame, on
the branch that holds phase E. Try each piece on an invented project
first; your real projects gain nothing until you use the new thing.

**Z.1 A form for each part** (no screen)
- [ ] Open and save each of your projects: nothing looks different,
      and `scripts/check_project_safety.py` passes.

**Z.2 The form on screen**
- [ ] In a Journalism subproject, right-click an article ▸ Form ▸
      News story. Its tooltip in the list says so.
- [ ] Planner ▸ Events: "Start from the News story outline" adds
      Lede, Nut graf, The key quote, The details, Background, Kicker,
      each empty with a grey line saying what goes there.
- [ ] The count under the page reads against 400 to 800 words. Form ▸
      Set this article's length… changes it for this article only.
- [ ] A Novel's chapter has no Form ▸.

**Z.3 Every model is told the form**
- [ ] Ask the chat about an article you have made an Op-ed: it does
      not object to "I" or to the piece taking a side.

**Z.4 The reporting**
- [ ] On an outline card: Add from a source ▸ lists only sources that
      are on the record, and puts the name and who they are into the
      card. A source off the record is not in the menu.

**Z.5 An article drafted from the reporting**
- [ ] Fill a News story's cards with invented facts and one quote.
      Draft ▾ ▸ ✍ Write a draft. Above the control that takes the
      draft, "Not in your reporting" lists anything the draft states
      that your cards do not. A quote that was changed shows your
      card's words under it.
- [ ] Leave a fact out of the cards on purpose: the draft writes TK
      there.
- [ ] Read the figures in the Outcome: made-up things per draft, with
      the old wording and the new, for each model.

**Z.6 Each form's measures**
- [ ] Revise ▸ Critique ▸ Lede & Kicker on a News story: the lede's
      words, whether the first quote names who said it, any "I".

**Z.7 A reader who disagrees**
- [ ] On an Op-ed: Tests ▾ ▸ 👁 Reader ▾ ▸ A reader who disagrees.
      Three objections, each Answered, Partly answered or Not
      answered, headed with the model's name. Nothing is underlined
      in the page.
- [ ] It is not offered on a News story.

**Z.8 Headlines suggested, and a pitch**
- [ ] Publish ▸ 📦 Article package ▸ Headline ▸ Suggest: up to five
      under your own, yours untouched.
- [ ] Pitch ▸ Draft fills the story, why now and the length, and
      leaves "what I have" and "why me" for you.

**Z.9 An interview brought in**
- [ ] On a source's page: More ▾ ▸ Bring in the interview… Read…,
      select words, Pick as a quote.
- [ ] The picked quote is under that source in a card's Add from a
      source ▸, if the source is on the record.
- [ ] Export the article and look in the file: nothing of the
      interview is there but what you put in the article.
- [ ] Save As: the copy has the interview too.

**Z.10 House style**
- [ ] Revise ▸ Prose Profile ▸ House style: AP. "5 million dollars",
      "March 3rd" and a comma before "and" in a list are marked, each
      with a fix. Nothing inside a quotation is marked.
- [ ] A Novel has no House style.

**Z.11 The kind: Academic writing**
- [ ] New subproject ▸ Kind: Academic writing. The list, the Planner
      and the menus say Section and Paper.
- [ ] Open one of your projects, save it, and open it in the main
      line's app: it is as it was.

**Z.11b "Reference", and a paper's sections**
- [ ] New subproject, Academic writing, Start with: Research paper.
      It has Introduction, Methods, Results, Discussion.
- [ ] Revise ▸ Attributions reads References; a Journalism subproject
      still reads Sources.

**Z.12 References**
- [ ] ＋ New reference: ▸ Details has authors, year, title, journal,
      pages, DOI.
- [ ] More ▾ ▸ Bring in references… with a `.bib` file from Zotero:
      it lists what will be added and what it could not read. Bring
      the same file in again: nothing is added.

**Z.13 Citations and the reference list**
- [ ] Insert ▾ ▸ Citation…: find a reference, Enter. "(Shaw, 2025)"
      is in the page. Add "p. 14" inside it: it still belongs to its
      reference after a save.
- [ ] Prose Profile ▸ the citation style: IEEE. Export: the marks are
      numbers and the list is in order of first use. The page still
      reads author and year.

**Z.14 The paper's package and its export**
- [ ] Publish ▸ Paper package ▸ Abstract ▸ Draft. A figure the paper
      does not hold is listed under "Not in the paper".
- [ ] Export ▸ Export Paper, Word: a title page with the abstract,
      double spaced, the references on their own page.

**Z.15 A section drafted from its notes and references**
- [ ] On a card: Add a reference ▸. Draft the section. A citation
      that is not in your cards is under "Not in your references".
      Take the draft: your reference list has not grown.
- [ ] Read the figures in the Outcome: invented citations per draft,
      for each model.

**Z.16 Checks for a paper**
- [ ] Revise ▸ Critique ▸ Form: a citation with no reference, a
      reference never cited, the abstract against its limit.
- [ ] "Proves" and "clearly" are marked as Claims too much.

**Z.17 The looks in the Preview**
- [ ] The panel's Preview ▸ Show as ▾ ▸ Paper, on a paper's first
      section: the title, the authors and the abstract above it.

**Z.18 Sweep for phase Z**
- [ ] Read the Outcome: what was built, the two tables of figures,
      and the list of what was left out.

### Speed (phase SP, planned in round 226)

Nothing is built yet. Each piece changes how long something takes
and nothing else: if anything looks or reads differently after one,
that is a fault. The figures are from an invented project of 200,000
words; yours will differ in size, not in kind.

**SP.1 The measuring script** (no screen)
- [ ] Read the table in the Outcome: today's figures, each the middle
      of five runs.

**SP.2 Nothing heavy loaded at start**
- [ ] Start the app: the window comes about a second sooner.
- [ ] Open Studio: the backend it shows, and the ticks beside the
      backends in its list, are what they were.
- [ ] In Activity Monitor, WritingAid uses about half the memory it
      did just after starting (near 230 MB, from near 480 MB), until
      you ask for a picture, a video or an on-device model.

**SP.3 The results file read once**
- [ ] Open a chapter, then another: quicker, and each chapter's stage
      and results are what they were.
- [ ] Mark a chapter's stage in the list: the Companion's heading
      shows it at once.
- [ ] Go to Revise, away and back; the same for Publish: the second
      visit is immediate, and shows what the first did.

**SP.4 No pause after typing**
- [ ] In a long chapter, type a sentence, stop for a second, type
      again: no hitch as you start again.
- [ ] Repeated words are still underlined a moment after you stop,
      and the readability figure still follows what you wrote.

**SP.5 A chapter opens at once**
- [ ] Click through several chapters: each page is there at once,
      with its underlines where you are looking.
- [ ] Open a long chapter and go straight to its end: the end is
      underlined when you get there, or a moment after.
- [ ] Open a chapter and press Fix all at once: it fixes what it
      fixed before.

**SP.6 The search's index built after the window answers**
- [ ] Open your largest project: the window answers sooner.
- [ ] Straight after opening, search for a name, and ask the chat a
      question about the story: both answer as they did.

**SP.7 Plot shown again without being built again**
- [ ] Go to Plot, away and back: immediate the second time.
- [ ] Change an event somewhere else (the chat adds a beat; another
      subproject's linked plot changes), go back to Plot: it shows
      the change.
- [ ] Switch the theme with Plot open: the cards follow.

**SP.8 The sweep**
- [ ] Read its table; then the gate in section 2.
**When you are happy**
- [ ] Commit round 100: the design pass, planned (`docs/design/DESIGN.md`
      (new), with the mocks and the two older design files beside it;
      thirteen briefs in `docs/publishing/pieces/`; this file started
      afresh; the plan's README, `look-and-feel.md`, `CLAUDE.md` and the
      app's README). No code.
- [ ] Commit round 101: N.1 (`src/ui/theme.py`, `src/ui/theme_menu.py`,
      `scripts/harness_theme.py`, `tests/test_theme_tokens.py` and
      `tests/data/theme_light_before_n1.json` (new); `src/ui/styles.py`,
      `src/ui/ui_kit.py`, `src/utils/style_checks.py`,
      `src/ui/main_window.py`, `scripts/screen_harness.py`,
      `tests/conftest.py`, `tests/test_one_look.py`; the brief's Outcome,
      the notes in N.2, N.3, N.4, N.6 and N.13, DESIGN.md, this file and
      the README).
- [ ] Commit round 102: N.2 (`src/ui/fonts.py`, `assets/fonts/`,
      `tests/test_fonts.py` (new); `src/ui/styles.py`, `src/ui/ui_kit.py`,
      `src/ui/theme.py`, `src/ui/main_window.py`,
      `src/ui/export_summary_dialog.py`, `src/ui/import_guide_dialog.py`,
      `src/ui/video_studio/group_preview_window.py`,
      `scripts/screen_harness.py`, `scripts/harness_theme.py`,
      `tests/test_one_look.py`, `tests/test_setups_payoffs.py`,
      `tests/test_title_variants.py`; the brief's Outcome, the notes in
      N.3 to N.6, DESIGN.md, this file and the README).
- [ ] Commit round 103: N.3 (`src/ui/ui_parts.py`, `assets/ui/`,
      `tests/test_shared_parts.py` (new); `src/ui/styles.py`,
      `src/ui/ui_kit.py`, `src/ui/theme.py`, `src/ui/fonts.py`,
      `scripts/harness_theme.py`, `tests/test_fonts.py`,
      `tests/test_theme_tokens.py`, `tests/test_one_look.py`; the brief's
      Outcome, the notes in N.4 to N.10, DESIGN.md, CLAUDE.md, this file
      and the README).
- [ ] Commit round 104: N.4's first session (`tests/test_hand_colours.py`
      (new); `src/ui/theme.py`, `src/ui/ui_kit.py`, `main.py`,
      `src/ui/manuscript_editor.py`, `src/ui/manuscript_tree.py`,
      `src/ui/outline_panel.py`, `src/ui/creative_os_launcher.py`,
      `src/ui/enhanced_text_editor.py` and 33 more files under `src/ui`
      whose colours went onto tokens; `scripts/harness_theme.py`,
      `tests/test_one_look.py`, `tests/test_shared_parts.py`; the brief's
      Outcome, this file and the README).
- [ ] Commit round 105: N.4 finished (the files listed in N.4's Outcome,
      session 2; `tests/test_hand_colours.py`, `tests/test_one_look.py`,
      `tests/test_shared_parts.py`; DESIGN.md, the briefs of N.6 and N.12,
      this file and the README).
- [ ] Commit round 106: N.5 (`src/ui/write_frame.py`,
      `src/ui/chapters_away.py`, `scripts/harness_chapters_away.py`,
      `tests/test_write_frame.py` (new); `src/ui/manuscript_editor.py`,
      `src/ui/chat_side.py`, `scripts/screen_harness.py`; the brief's
      Outcome, this file and the README).
- [ ] Commit round 107: N.6 (`src/ui/page_sheet.py`,
      `tests/test_page_sheet.py` (new); `src/ui/theme.py`,
      `src/ui/styles.py`, `src/ui/manuscript_editor.py`,
      `src/ui/enhanced_text_editor.py`, `src/ui/write_ribbon.py`,
      `src/ui/main_window.py`, `src/ui/overdescription_panel.py`,
      `src/ui/listen_mark.py`, `src/ui/source_links_ui.py`,
      `src/ui/script_marks_ui.py`, `tests/test_theme_tokens.py`,
      `tests/test_hand_colours.py`, `tests/test_one_look.py`; the brief's
      Outcome, this file and the README).
- [ ] Commit round 108: N.12 (`src/ui/icons.py`,
      `scripts/build_icon_font.py`, `assets/icons/WritingAidIcons.ttf`,
      `assets/icons/LICENSE-MaterialSymbols.txt`, `tests/test_icons.py`
      (new); `src/ui/styles.py`, `src/ui/fonts.py`, `main.py`,
      `scripts/screen_harness.py`, `tests/conftest.py`,
      `tests/test_theme_tokens.py`; the brief's Outcome, DESIGN.md, the
      briefs of N.7 to N.11 and N.13, this file and the README).
- [ ] Commit round 109: N.7 (`src/ui/side_look.py`,
      `tests/test_side_look.py` (new); `src/ui/chat_widget.py`,
      `src/ui/companion_views.py`, `src/ui/feedback_sources.py`,
      `src/ui/next_fixes.py`, `src/ui/outline_panel.py`,
      `src/ui/chapter_planner_widget.py`, `src/ui/improve_window.py`,
      `src/ui/revision_dialog.py`, `src/ai/rewrite_quality.py`,
      `src/ui/theme.py`, `tests/test_one_look.py`; the brief's Outcome,
      this file and the README).
- [ ] Commit round 110: your answers (`scripts/build_icon_font.py`,
      `assets/icons/WritingAidIcons.ttf`, `src/ui/chapter_planner_widget.py`,
      `tests/test_chapter_arc_labels.py` (new); `src/ui/quote_ledger_ui.py`,
      `tests/test_quote_ledger.py`; DESIGN.md, the N.12 brief and this
      file).
- [ ] Commit round 111: N.8 (`src/ui/revise_look.py`,
      `tests/test_revise_look.py` (new); `src/ui/scorecard_widget.py`,
      `src/ui/grader_widget.py`, `src/ui/prose_profile_widget.py`,
      `src/ui/prose_profile_chapter.py`, `src/ui/attributions_tab.py`,
      `src/ui/series_columns.py`, `tests/test_one_look.py`; the brief's
      Outcome, the briefs of N.9 to N.11 and N.13, this file and the
      README).
- [ ] Commit round 112: L.8 (`src/data/model_sources.py`,
      `src/data/model_download.py`, `src/ui/model_hub_sources.py`,
      `src/ui/every_task_row.py`, `tests/test_local_models_l8.py`, the
      brief `163-L.8-…` (new); `src/ui/model_hub_window.py`,
      `src/ui/settings_dialog.py`, `src/ui/per_task_model_picker.py`,
      `src/config/creativeos_config.py`, `src/ai/task_llm.py`; this file
      and the README).
- [ ] Commit round 113: no grey band behind the tabs in Nocturne
      (`src/ui/styles.py`; this file).
- [ ] Commit round 114: N.8b (`src/ui/revise_look.py`,
      `src/ui/grader_widget.py`, `src/ui/scorecard_widget.py`,
      `src/ui/prose_profile_widget.py`, `tests/test_revise_look.py`; the
      N.8 brief's Outcome, the N.9 brief, this file and the README).
- [ ] Commit the L.8 (a) line (`src/ui/settings_dialog.py`; this file and
      the L.8 brief).
- [ ] Commit round 115: N.9 (`src/ui/story_look.py`,
      `tests/test_story_look.py` (new); `src/ui/styles.py`,
      `src/ui/revise_look.py`, `src/ui/story_planning_widget.py`,
      `src/ui/characters_widget.py`,
      `src/ui/comprehensive_worldbuilding_widget.py`,
      `src/ui/plot/freytag_pyramid_visual.py`, `src/ui/plot/plot_timeline.py`,
      `src/ui/plot/plot_manager.py`, five files in `src/ui/worldbuilding/`,
      `src/ui/characters/character_timeline.py`, `tests/test_one_look.py`;
      the brief's Outcome, the briefs of N.10, N.11 and N.13, this file
      and the README).
- [ ] Commit round 116: N.10 (`src/ui/studio_look.py`,
      `tests/test_studio_look.py` (new); `src/ui/revise_look.py`,
      `src/ui/agent_manager_widget.py`, `src/ui/image_generator_widget.py`,
      `src/ui/video_studio/studio_widget.py`,
      `src/ui/video_studio/scene_canvas.py`,
      `src/ui/video_studio/conversation_panel.py`, `tests/test_one_look.py`;
      the brief's Outcome, this file and the README).
- [ ] Commit round 117: N.8c (`src/ui/revise_look.py`,
      `src/ui/grader_widget.py`, `tests/test_revise_look.py`; the N.8
      brief, this file and the README).
- [ ] Commit round 118: N.11 (`src/ui/window_look.py`,
      `tests/test_window_look.py` (new); `src/ui/settings_dialog.py`,
      `src/ui/creative_os_launcher.py`, `src/ui/interview_chat.py`,
      `tests/test_one_look.py`; the brief's Outcome, this file and the
      README).
- [ ] Commit round 119: N.14 (`src/data/prose_extras.py`,
      `src/ui/prose_profile_page.py`, `src/ui/prose_radar.py`,
      `tests/test_prose_profile_page.py` (new); `src/models/project.py`,
      `src/ui/prose_profile_widget.py`, `src/ui/prose_profile_chapter.py`,
      `src/ai/analysis_prompts.py`, `src/ui/rephrase_dialog.py`,
      `src/ai/long_form_writer_agent.py`, `src/ui/main_window.py`,
      `docs/publishing/screens_baseline.json`, `tests/test_one_look.py`;
      the brief, this file and the README).
- [ ] Commit round 120: N.13 (`src/ui/theme_notice.py`,
      `scripts/mock_pairs.py` (new); `src/ui/theme.py`,
      `src/ui/main_window.py`, `tests/test_theme_tokens.py`,
      `tests/test_one_look.py`, `docs/design/screens/`; the brief, DESIGN.md,
      this file and the README).
- [ ] Commit round 121: W.1 (`src/ai/world_check.py`,
      `src/ui/world_check_chat.py`, `tests/test_world_check.py` (new);
      `src/ai/chat_actions.py`, `src/ui/main_window.py`,
      `src/ui/chat_widget.py`; the brief, this file and the README).
- [ ] Commit round 122: N.15 (`src/ui/video_studio/studio_view.py`,
      `scene_strip.py`, `scene_preview.py`, `scene_inspector.py`,
      `tests/test_video_studio_view.py` (new);
      `src/ui/video_studio/scene_canvas.py`,
      `src/ui/video_studio/studio_widget.py`,
      `docs/publishing/screens_baseline.json`, `tests/test_fit_sweep_u3b.py`;
      the brief, DESIGN.md, this
      file and the README).
- [ ] Commit round 123: N.16 (`src/ui/characters_page.py`,
      `src/ui/world_page.py`, `tests/test_story_pages.py` (new);
      `src/ui/characters_widget.py`, `src/ui/character_book_section.py`,
      `src/ui/comprehensive_worldbuilding_widget.py`,
      `tests/test_relations.py`, `tests/test_story_look.py`; the brief,
      DESIGN.md, this file and the README).
- [ ] Commit round 124: A.1 (`src/ai/chat_reach.py`,
      `src/ui/chat_reach_ui.py`, `tests/chat_stand.py`,
      `tests/test_chat_reach.py`, `tests/test_chat_reaches_the_screens.py`
      (new); `src/ai/chat_actions.py`, `src/ui/main_window.py`,
      `src/ui/chat_widget.py`; the brief, this file and the README).
- [ ] Commit round 125: N.13 finished (`docs/design/screens/`,
      `scripts/mock_pairs.py`; the brief, DESIGN.md, this file and the
      README).
- [ ] Commit round 126: D.8 finished and what was left
      (`scripts/harness_main_buttons.py`, `tests/test_one_look_last.py`
      (new); `src/ui/theme.py`, the 23 recoloured files under `src/ui`,
      `src/ui/video_studio/group_timeline_widget.py`,
      `src/ui/video_studio/studio_view.py`, `src/ui/canon_add_dialog.py`,
      `src/ui/model_drift_dialog.py`, `src/ui/training_tool_window.py`,
      `src/ui/characters_page.py`, `src/ui/world_page.py`,
      `src/ui/chat_reach_ui.py`, `scripts/screen_harness.py`,
      `tests/test_hand_colours.py`, `tests/test_story_pages.py`,
      `tests/test_chat_reaches_the_screens.py`; N.13's and A.1's briefs,
      this file and the README).
- [ ] Commit round 127: the open items
      (`src/ui/video_studio/scene_lanes.py`, `src/ui/visuals_gallery.py`,
      `tests/test_strip_lanes_and_gallery.py` (new);
      `src/ui/video_studio/scene_strip.py`, `src/ui/studio_look.py`,
      `src/ai/prose_chat.py`, `tests/test_studio_look.py`,
      `tests/test_prose_profile_chapter.py`; the N.10, N.15 and A.1
      briefs, this file and the README).
- [ ] Commit round 128: L.9, Local Models set up as Cline
      (`src/ai/model_limits.py`, `src/ui/local_models_page.py`,
      `src/ui/add_model_dialog.py`, `tests/test_local_models_page.py`,
      the brief `169-L.9-local-models-set-up-as-cline.md` (new);
      `src/ai/context_budget.py`, `src/ui/settings_dialog.py` (call
      lines), `tests/test_every_request_fits.py`; this file and the
      README).
- [ ] Commit round 129: L.9 with your answers (`src/ai/model_limits.py`,
      `src/ui/local_models_page.py`, `src/ui/add_model_dialog.py`,
      `src/ui/per_task_model_picker.py`, `src/ui/settings_dialog.py`
      (one call line), `tests/test_local_models_page.py`; the L.9 brief,
      this file and the README).
- [ ] Commit round 130: N.17, Settings as the mocks and the daily target
      (`src/ui/settings_look.py`, `tests/test_settings_look.py`, the
      brief `170-N.17-settings-simplified-and-the-daily-target.md`
      (new); `src/ui/settings_dialog.py` (two call lines and words),
      `src/ui/habit_view.py`, `src/ui/write_frame.py`,
      `scripts/screen_harness.py`, `tests/test_write_frame.py`, and the
      page names in the words of 21 files under `src/`; the L.9 brief,
      this file and the README).
- [ ] Commit round 131: Settings ▸ Models and Local Setup as the mocks
      (`src/ui/model_pages.py` (new); `src/ui/settings_look.py`,
      `scripts/screen_harness.py`, `tests/test_local_models_page.py`,
      `tests/test_export_import.py`, `tests/test_overdescription.py`; the
      N.17 brief, this file and the README). With round 130 if you
      commit both together.
- [ ] Commit round 132: N.18, one Models page in both Settings windows
      (`src/ui/model_controls.py` (new); `src/ui/model_pages.py`,
      `src/ui/add_model_dialog.py`, `src/ui/settings_look.py`,
      `src/ui/creativeos_settings_dialog.py` (one call line),
      `src/ui/settings_dialog.py` (two sentences),
      `src/ui/local_models_page.py`, `src/ai/model_limits.py`,
      `src/ai/context_budget.py` (comments),
      `scripts/screen_harness.py`, `docs/publishing/screens_baseline.json`,
      `tests/test_local_models_page.py`; the N.18 brief, this file and the
      README).
- [ ] Commit round 133: each task's list follows the Models list
      (`src/ui/per_task_model_picker.py`, `src/ui/model_pages.py`,
      `src/ui/settings_look.py`, `tests/test_local_models_page.py`,
      `tests/test_model_layer.py`, `tests/test_local_models_l8.py`,
      `tests/test_voice_profiling_model.py`; the N.18 brief, this file and
      the README).
- [ ] Commit round 134: added models saved under their names
      (`src/ai/model_limits.py`, `src/ui/model_controls.py`,
      `src/ui/add_model_dialog.py`, `src/ui/model_pages.py`,
      `src/ui/per_task_model_picker.py`, `tests/test_local_models_page.py`;
      the N.18 brief, this file and the README).
- [ ] Commit round 135: the two Settings are one
      (`src/config/shared_settings.py`, `tests/test_shared_settings.py`
      (new); `src/config/ai_config.py`, `src/config/creativeos_config.py`,
      `src/ui/creativeos_settings_dialog.py`, `src/ui/settings_dialog.py`
      (the token's fallback), `src/ui/main_window.py` (one call line),
      `tests/test_keys_in_keychain.py`; the N.18 brief, this file and the
      README).
- [ ] Commit round 136: windowed on a Mac at the screen's size
      (`src/ui/window_start.py`, `tests/test_window_start.py` (new);
      `main.py`; this file and the README).
- [ ] Commit round 137: A.2, large models read the whole manuscript
      (`src/ai/chat_room.py`, `src/ai/manuscript_tools.py`,
      `tests/test_chat_room.py`, the brief
      `172-A.2-large-models-read-the-whole-manuscript.md` (new);
      `src/ai/project_lookup.py`, `src/ui/main_window.py` (call lines);
      this file and the README).
- [ ] Commit rounds 138 and 139: web research and the list of changes
      (`src/ai/web_research.py`, `src/ai/change_review.py`,
      `tests/test_web_research.py`, `tests/test_change_review.py`, the
      brief `173-A.3-web-research-from-the-chat.md` (new);
      `src/ai/project_lookup.py`, `src/ai/chat_reach.py`,
      `src/ui/chat_reach_ui.py`, `src/ui/main_window.py` (call lines);
      this file and the README).
- [ ] Commit round 140: saving never stops on a closed box
      (`src/ui/save_guard.py`, `tests/test_save_guard.py` (new);
      `src/ui/main_window.py` (call lines), `src/ui/characters_widget.py`;
      this file and the README).
- [ ] Commit round 141: A.4, the tiers and the adapter's frame
      (`src/ai/model_tier.py`, `src/ai/adapter.py`,
      `tests/test_adapter_tiers.py` (new); `src/ai/task_model.py`,
      `src/ai/task_llm.py`, `src/ai/default_models.py`,
      `src/ai/llm_client.py`, `src/ai/task_server.py`,
      `src/ai/output_sanitizer.py`, `src/ai/own_machines.py`,
      `src/ai/project_lookup.py`, `src/ai/mlx_utils.py`,
      `src/ai/model_limits.py`, `src/ui/local_models_page.py`,
      `src/ui/model_pages.py`, `src/ui/main_window.py` (call lines),
      `tests/test_local_models_page.py`,
      `tests/test_any_task_on_any_model.py`; the A.4 brief, this file and
      the README).
- [ ] Commit round 142: A.5, safe changes and the tool registry
      (`src/ai/tool_registry.py`, `src/ai/privacy.py`,
      `src/data/private_terms.py`, `src/ui/reply_changes.py`,
      `tests/test_safe_changes.py` (new); `src/ai/project_lookup.py`,
      `src/ai/web_research.py`, `src/ai/change_review.py`,
      `src/ui/main_window.py` (call lines and two prompt sentences),
      `tests/test_readers_comments.py`; the A.4 brief, this file and the
      README).
- [ ] Commit round 143: A.6, the prompt bank and house rules
      (`src/ai/prompt_bank.py`, `src/ai/house_rules.py`,
      `src/ai/chat_preview.py`, `tests/test_prompt_bank.py` (new);
      `src/ui/main_window.py` (call lines), `src/ai/rephrasing_agent.py`
      (one call line), `tests/test_adapter_tiers.py`,
      `tests/test_chat_room.py`, `tests/test_shared_settings.py`; the A.4
      brief, this file and the README).
- [ ] Commit round 144: A.7, the context plan (`src/ai/context_plan.py`,
      `src/ai/reply_checks.py`, `tests/test_context_plan.py` (new);
      `src/ui/main_window.py` (call lines), `src/ai/chat_room.py`,
      `src/ai/chapter_analysis_agent.py` (one call line); the A.4 brief,
      this file and the README).
- [ ] Commit round 145: A.8, with no model (`src/ai/plain_chat.py`,
      `src/ai/plain_results.py`, `tests/test_no_model.py` (new);
      `src/ui/main_window.py` (call lines), `src/ui/characters_widget.py`,
      `src/ui/chapter_planner_widget.py` (call lines),
      `src/ui/export_summary_dialog.py`, `src/ui/rephrase_dialog.py`,
      `src/ai/default_models.py`,
      `tests/test_any_task_on_any_model.py`; the A.4 brief, this file and
      the README).
- [ ] Commit round 146: A.9, measured (`scripts/measure_tiers.py`,
      `docs/publishing/tier_runs/` (new); `src/ai/prompt_bank.py`,
      `src/ai/house_rules.py`, `src/ui/reply_changes.py`,
      `src/ui/main_window.py` (one call line), `tests/test_prompt_bank.py`,
      `tests/test_safe_changes.py`, `tests/test_adapter_tiers.py`; the A.4
      brief, this file and the README).
- [ ] Commit round 147: A.9 (b), measured (`scripts/measure_tasks.py`
      and its runs in `docs/publishing/tier_runs/` (new);
      `src/ai/passage_critique.py` (one call line),
      `tests/test_prompt_bank.py`; the A.4 brief, this file and the
      README).
- [ ] Commit round 148: A.10, chats kept, sized and asked in the chat
      (`src/ai/chat_sessions.py`, `src/ui/chat_sessions_ui.py`,
      `src/ui/chat_confirm.py`, `tests/test_chat_sessions.py`, the A.10
      brief (new); `src/ui/reply_changes.py`, `src/ui/chat_reach_ui.py`,
      `src/ui/chat_widget.py`, `src/ui/main_window.py` (call lines),
      `tests/test_chat_reach.py`; this file and the README).
- [ ] Commit round 149: a follow-up builds on the conversation
      (`scripts/measure_followup.py` and its run (new);
      `src/ai/house_rules.py`, `src/ui/chat_sessions_ui.py`,
      `src/ui/chat_widget.py`, `tests/test_chat_sessions.py`; the A.10
      brief and this file).
- [ ] Commit round 151: drafting through the chat, A.11 to A.26
      (new: `src/ai/writer_json.py`, `go_ahead.py`,
      `research_once.py`, `draft_brief.py`, `draft_gaps.py`,
      `draft_blocks.py`, `plan_changes.py`, `drafted_text.py` (in
      `src/data/`), `draft_voice.py`, `ai_tells.py`, `draft_checks.py`,
      `draft_session.py`, `draft_interview.py`, `draft_payoff.py`,
      `draft_prompts.py`, `draft_ideas.py`, `draft_engine.py`,
      `draft_running.py`, `draft_habits.py`, `draft_carry.py`,
      `beat_choice.py`, `draft_intent.py`, `draft_capture.py`;
      `src/ui/writer_insert.py`, `writer_state.py`, `draft_chat.py`,
      `draft_worker.py`,
      `beat_window.py`; `scripts/measure_voice_revise.py`,
      `scripts/measure_drafting.py`; `benchmark/drafting/`;
      `tests/drafting_project.py` and the `tests/test_draft_*.py`,
      `test_beat_window.py`, `test_measure_drafting.py`,
      `test_drafted_text.py`, `test_drafting_project.py`,
      `test_write_mode_safe.py`, `test_chat_saves_answers.py` files; the runs
      in `docs/publishing/tier_runs/`; briefs 176 to 193. Changed:
      `src/ui/main_window.py` (call lines), `src/ai/house_rules.py`,
      `prompt_bank.py`, `chat_reach.py`, `project_lookup.py`,
      `long_form_writer_agent.py`, `model_builder_agent.py`,
      `src/data/rephrase_database.py`, `prose_extras.py`,
      `src/ui/chat_confirm.py`, `chat_reach_ui.py`, `reply_changes.py`,
      `training_tool_window.py`, `scripts/harness_windows.py`,
      `docs/publishing/screens_baseline.json` (the beat window added),
      this file and the README). Check `git status` for the full list.
- [ ] Commit round 153: A.37 to A.39, and the subproject mend of 4 Dec
      (new: `src/ai/plan_told.py`, `model_room.py`, `story_so_far.py`;
      `src/ui/plan_told_ui.py`, `draft_replies.py`, `reply_room.py`,
      `story_so_far_ui.py`; `scripts/measure_room.py`;
      `tests/test_plan_told.py`, `test_draft_whole.py`,
      `test_story_so_far.py`, `test_plan_changes_subproject.py`; briefs
      194 to 208. Changed: `src/ui/main_window.py` (call lines),
      `src/ai/plan_changes.py`, `chat_reach.py`, `prompt_bank.py`,
      `draft_prompts.py`, `draft_intent.py`, `draft_engine.py`,
      `draft_brief.py`, `task_server.py`; `src/ui/draft_chat.py`,
      `reply_changes.py`; this file and the README). Check `git status`
      for the full list.
- [ ] Commit round 154: A.27 to A.36 and A.40 (new: `src/ai/revise_notes.py`,
      `revise_prompts.py`, `revise_changes.py`, `revise_session.py`,
      `revise_draft.py`, `revise_engine.py`, `revise_talk.py`,
      `revise_intent.py`, `revise_tools.py`, `revise_capture.py`,
      `draft_way.py`; `src/ui/revise_marks.py`, `revise_review.py`,
      `revise_chat.py`, `revise_tools_ui.py`, `revise_entry.py`;
      `scripts/measure_ways.py`, `measure_revise.py`; the tests
      `test_faulted_chapter.py`, `test_revise_*.py` (nine files),
      `test_draft_way.py`; the figures in `docs/publishing/tier_runs/`
      dated 2026-12-04 (ways, revise). Changed: call lines in
      `main_window.py`, `manuscript_editor.py`, `enhanced_text_editor.py`,
      `grader_widget.py`, `reply_changes.py`, `project_lookup.py`;
      `house_rules.py`, `chat_actions.py` (the digest's line),
      `draft_chat.py`, `draft_engine.py`, `draft_ask.py`, `model_room.py`,
      `task_server.py`; `tests/drafting_project.py`;
      `screens_baseline.json` (critique 6 → 7); this file and the
      README). Check `git status` for the full list.
- [ ] Commit the 5 Dec optional items with it, or after it: the revision
      prompts (`revise_prompts.py`), the voice warning read flat
      (`revise_engine.flat`), `measure_revise.py --rules-ab`; the tests
      `test_revise_engine.py` (one new), `test_revise_review.py` (its
      style sheet put back); the figures dated 2026-12-05 in `tier_runs/`; the
      Outcomes of A.32, A.36 and A.40.
- [ ] Commit the 5 Dec slider fix: `src/ai/plan_changes.py`
      (`bare_beat`), `src/ui/planner_outline.py` (`bare_title`), two new
      tests in `tests/test_outline_in_planner.py`.
- [ ] Commit round 155, the plan for A.41 to A.46: seven new files in
      `docs/publishing/pieces/` (209 to 215), this file and the README.
- [ ] Commit round 156, A.41 to A.46 built: new `src/ai/passage_ref.py`,
      `passage_work.py`, `passage_tools.py`, `passage_capture.py`,
      `src/ui/passage_hand.py`, `passage_chat.py`, `passage_changes.py`,
      `scripts/measure_passage.py`, and tests `test_passage_ref.py`,
      `test_passage_hand.py`, `test_passage_work.py`,
      `test_passage_changes.py`, `test_passage_tools.py`,
      `test_passage_capture.py`; changed `main_window.py` (call lines),
      `write_menu.py` (one call line), `revise_session.py` (`in_place`),
      `revise_tools.py`, `revise_tools_ui.py`, `revise_capture.py` (the
      row's source), `project_lookup.py` (two tags),
      `tests/drafting_project.py` (the forty requests),
      `tests/test_revise_tools.py` (seven tools documented); the Gemma 4
      temperature fix in `src/ai/llm_client.py`, `model_cache.py`,
      `rephrasing_agent.py` and `field_synthesizer.py`, with three new
      tests in `tests/test_model_layer.py`; after your answers the same
      day, `src/ai/revise_engine.py` (`_twice`, A.46 (b)) with
      `tests/test_revise_engine.py`, the publishing-tab crash
      (`tests/test_compilation_export.py`), and A.47: new
      `src/ai/passage_pick.py`, `tests/test_passage_pick.py`, brief 216,
      `passage_hand.py`, `tests/test_passage_hand.py`; the figures
      dated 2026-12-05 `passage-*` in `tier_runs/`; the Outcomes of 210
      to 215, the design's *What has changed*, this file and the README.
- [ ] Commit round 157, the plan for A.48 to A.53: seven new files in
      `docs/publishing/pieces/` (217 to 223), this file and the README.
- [ ] Commit round 158, A.48 to A.53 built: new `src/data/genre_cards.py`
      with the eleven cards in `src/data/genre_cards/`,
      `src/ai/genre_prompt.py`, `src/ui/genre_line.py`,
      `src/ui/genre_ask.py`, `scripts/measure_genre.py`, the tests
      `test_genre_cards.py`, `test_genre_line.py`,
      `test_genre_prompt.py`, `test_genre_outline.py`,
      `test_genre_draft.py`, `test_genre_measure.py` with
      `tests/genre_project.py`, `genre_prompt_cases.py`,
      `genre_draft_cases.py` and `tests/fixtures/`; changed
      `src/data/prose_extras.py`, `src/ui/prose_profile_page.py`,
      `prose_profile_widget.py`, `prose_profile_chapter.py`,
      `draft_chat.py`, `src/ai/chapter_analysis_agent.py` (call lines),
      `passage_critique.py`, `editorial_letter.py`, `revise_notes.py`,
      `revise_talk.py`, `draft_prompts.py`, `house_rules.py`,
      `draft_session.py`, `draft_brief.py`, `draft_engine.py`,
      `long_form_writer_agent.py`, `prose_chat.py`,
      `screens_baseline.json` (Prose Profile's buttons 1 → 2, as
      agreed), `tests/test_project_kind.py`,
      `tests/test_people_timeline.py` (its worker crash); the figures
      dated 2026-12-06 `genre-*` in `tier_runs/`; the Outcomes of 218
      to 223, the design's *What has changed*, this file and the README.
- [ ] Commit round 159, A.54: new `src/ai/beat_draft.py`,
      `src/ai/beat_split.py`, `src/ui/beat_draft_ui.py`, brief 224,
      `tests/test_beat_draft.py`, `tests/test_compact_ask.py`; changed
      `src/ai/draft_intent.py`, `draft_engine.py` (`brief_parts`,
      `extra`), `chat_sessions.py` (`ASK_AT`, `wants_asking`),
      `src/ui/draft_chat.py` (call lines, `on_ui`, `lander`),
      `draft_worker.py` (a close stops it), `chat_sessions_ui.py` (the
      pop-up), `tests/test_draft_chat.py` (Talk it through first), the
      README and this file.
- [ ] Commit round 160, A.55: new `src/ai/beat_questions.py`,
      `src/ai/beat_seams.py`, `scripts/measure_beats.py`, brief 225,
      `tests/test_beat_by_beat_talk.py`, the figures
      `tier_runs/2026-12-06-beats-gemma.json` and `-beats-box.json`;
      changed `src/ai/beat_draft.py` (length, endings, `Run.write`,
      `Lander.text/replace`), `src/ui/beat_draft_ui.py` (the flow redone,
      transitions), `tests/test_beat_draft.py` (the new links), brief
      224's *What has changed*, the README and this file.
- [ ] Commit the 6 Dec fix to A.55 (answers reach the beat): changed
      `src/ui/beat_draft_ui.py` (`holds`, `Writing.takes`),
      `passage_hand.py`, `plan_told_ui.py`, `story_so_far_ui.py` (a call
      line each), `tests/test_beat_by_beat_talk.py`, brief 225's Review
      notes and this file.
- [ ] Commit the 9 Dec reasons: new `src/ai/change_reason.py`,
      `tests/test_change_reason.py`, the figures
      `tier_runs/2026-12-09-passage-why-box.json`, `-why-gemma-1.json`
      and `-why-gemma-2.json`; changed
      `src/ai/revise_engine.py`, `src/ai/passage_work.py`,
      `src/ui/passage_changes.py`, `scripts/measure_passage.py`,
      `tests/test_passage_changes.py` and this file.
- [ ] Commit the 9 Dec wording fix: new `src/ui/left_out_words.py`,
      `tests/test_left_out_words.py`; changed `src/ui/passage_changes.py`
      (call lines), `tests/test_passage_changes.py` (the new first line)
      and this file.
- [ ] Commit the 9 Dec retelling fix: changed `src/ai/rewrite_quality.py`
      (`restated_sentences`, the note's quotation marks),
      `tests/test_rewrite_quality.py` and this file.
- [ ] Commit round 184, X.9: new `src/ai/request_fit.py`,
      `src/ai/draft_fit.py`, `src/ai/lf_fit.py`, `src/ai/rephrase_fit.py`,
      `src/services/speech_pieces.py`, `tests/test_drafting_fitted.py`,
      `tests/data/x9_requests_before.json`; changed
      `src/ai/draft_brief.py`, `draft_engine.py`, `draft_ideas.py`,
      `draft_interview.py`, `talk.py`, `beat_talk.py`,
      `revise_note_talk.py`, `passage_talk.py`, `plan_told.py`,
      `revise_engine.py`, `revise_notes.py`, `passage_work.py`,
      `passage_pick.py`, `adaptation.py`, `long_form_writer_agent.py`,
      `rewrite_chat.py`, `beat_context.py`, call lines in
      `rephrasing_agent.py`, `src/ai/retrieval/gather.py` and `sites.py`
      (the room from the budget), `src/services/tts_service.py`,
      `src/ui/beat_draft_ui.py`, `src/ui/passage_changes.py`, one call
      line in `src/ui/main_window.py`, `tests/fits/tasks.py`,
      `tests/test_passage_pick.py`, `docs/publishing/fits_baseline.json`
      (122 entries removed); the brief's Outcome, the notes in X.10, X.12
      and X.14, the README and this file.
- [ ] Commit round 185, X.10: new `src/ai/check_room.py`,
      `report_fit.py`, `promise_fit.py`, `analysis_fit.py`,
      `passage_fit.py`, `threads_fit.py`, `promises_fit.py`,
      `overdesc_fit.py`, `tests/test_critique_fitted.py`,
      `tests/data/x10_requests_before.json`; changed `src/ai/report_room.py`,
      call lines in `chapter_analysis_agent.py`, `analysis_prompts.py`,
      `analysis_reports.py`, `claims_report.py`, `passage_critique.py`,
      `overdescription.py`, `readiness_judge.py`, `editorial_letter.py`,
      `submission_package.py`, `series_recap.py`, `voice_profile.py`,
      `voice_naming.py`, `scene_tension.py`, `chapter_digest.py`,
      `reader_eye.py`, `relations.py`, `emotion_report.py`,
      `story_so_far.py`, `callbacks.py`, `continuity_analysis.py`,
      `readiness_checks/editor.py`; `src/ui/passage_critique_dialog.py`,
      `overdescription_panel.py`, `companion_panel.py`, `grader_widget.py`,
      `submission_package_view.py`, `callbacks_ui.py` (each shows the
      line about what was read); `tests/fits/tasks.py`,
      `tests/test_request_budget.py`, `tests/test_drafting_fitted.py`,
      `docs/publishing/fits_baseline.json` (495 entries removed),
      `docs/publishing/task_table.md`; the brief's Outcome, the notes in
      X.11, X.13 and X.14, the README and this file.
- [ ] Commit round 186, X.11: new `src/ai/chat_parts.py`,
      `character_fit.py`, `companion_fit.py`, `research_fit.py`,
      `compact_fit.py`, `tests/test_chat_fitted.py`,
      `tests/data/x11_requests_before.json`; changed
      `src/ai/context_budget.py` (two word parts share the room),
      `personality_assessor.py`, `field_synthesizer.py`, `companion.py`,
      `research_agent.py`, `character_analysis.py` (the arc's reply),
      `src/ai/retrieval/sites.py` (`room_for`, `join_found`),
      `src/ui/chat_sessions_ui.py`, `world_word_dialog.py`,
      `worldbuilding/strengthen_element.py`, call lines in
      `main_window.py`, `plot/plot_manager.py`,
      `chapter_planner_widget.py` and `manuscript_editor.py`;
      `tests/fits/tasks.py`, `tests/fits/chat_stand.py`,
      `tests/test_critique_fitted.py`, `docs/publishing/fits_baseline.json`
      (all 191 entries removed); the brief's Outcome, the notes in X.12,
      X.13, X.13b and X.14, the README and this file.
- [ ] Commit round 187, X.12: new `src/ai/prompt_mends.py`,
      `src/ai/beat_prompts.py`, `scripts/measure_x12.py`,
      `measure_beat_questions.py`, `measure_seams.py`, `measure_lf.py`,
      `measure_kind_form.py`, `tests/test_x12_prompts.py`,
      `docs/publishing/tier_runs/2026-12-12-x12-box.md`; changed
      `src/ai/house_rules.py`, `draft_prompts.py`, `draft_engine.py`,
      `beat_draft.py`, `revise_prompts.py`, `revise_engine.py`,
      `passage_work.py`, `beat_talk.py`, `beat_questions.py`,
      `beat_reshape.py`, `beat_seams.py`, `draft_voice.py`,
      `draft_brief.py`, `beat_context.py`, `lf_fit.py`, `rephrase_fit.py`,
      `src/ui/rephrase_dialog.py`, call lines in
      `long_form_writer_agent.py` and `rephrasing_agent.py`,
      `scripts/measure_talk.py`; tests `tests/fits/tasks.py`,
      `test_drafting_fitted.py`, `test_genre_draft.py`,
      `test_genre_outline.py`, `test_change_reason.py`,
      `test_prompt_bank.py`, `test_beat_by_beat_talk.py`; the brief's
      Outcome, the notes in X.13, X.13b, X.14 and T.3, the README and
      this file.
- [ ] Commit round 188, X.13: new `src/ai/chat_prompts.py`,
      `src/ai/chat_short.py`, `src/ai/check_prompts.py`,
      `scripts/measure_x13.py`, `tests/test_x13_prompts.py`,
      `tests/data/x13_requests_before.json`,
      `docs/publishing/tier_runs/2026-12-12-x13-box.md` and the nine
      `2026-12-12-x13-box-*.json` beside it (two of them `-control`);
      changed `src/ai/prompt_mends.py`, `report_fit.py`, `hook_report.py`,
      `flag_judge.py`, `repetition_judge.py`, `passage_critique.py`,
      `passage_fit.py`, `overdescription.py`, `proofread.py`,
      `chapter_digest.py`, `scene_tension.py`, `world_check.py`,
      `editorial_letter.py`, `submission_package.py`, `prompts_setups.py`,
      `series_recap.py`, `continuity_analysis.py`, `story_read.py`,
      `chat_room.py`, `chat_preview.py`, `src/ui/chat_sessions_ui.py`,
      call lines in `main_window.py`, `plot/plot_manager.py` and
      `chapter_analysis_agent.py`; tests `tests/fits/tasks.py`,
      `tests/fits/sweep.py`, `test_chat_fitted.py`,
      `test_critique_fitted.py`, `test_prompt_bank.py`,
      `test_every_request_fits.py`, `test_server_prompts.py`,
      `test_request_budget.py`, `test_drafting_fitted.py`; the brief's
      Outcome, the notes in X.13b, X.14, T.3 and T.6, the README and this
      file.
- [ ] Commit the 12 Dec settings fix: new `src/utils/scratch_settings.py`,
      `tests/test_scratch_settings.py`; changed `src/__init__.py`,
      `tests/conftest.py`, `scripts/screen_harness.py`,
      `scripts/measure_retrieval.py`, `scripts/fits_baseline.py`,
      `scripts/task_table.py` and this file (with its
      no-Qt mend after round 183).
- [ ] Commit round 183, X.8: new `src/ai/retrieval/tune.py`,
      `src/ai/sampling/__init__.py`, `src/ai/sampling/posterior.py`,
      `scripts/retrieval_tune_report.py`, `tests/retrieval/writer_marks.py`,
      `tests/test_retrieval_tune.py`, `tests/test_sampling_posterior.py`;
      changed `src/ai/retrieval/gather.py` (the plan in `_find`, `_pinned`),
      `src/ai/retrieval/found.py` (`Item.built`, `tune`, `pinned`;
      `Found.at_your_word`, `tuning`), `src/ai/retrieval/marks.py` (the
      log line's optional keys; the tick's tip), `src/ui/found_rows.py`
      (the Put back line; the links' tip), `src/ui/found_settings.py`
      (What the app finds), `scripts/harness_found.py` (the sample's
      line), `tests/conftest.py`; the brief's Outcome, the notes in X.14,
      T.1b and T.2b, the README and this file.
- [ ] Commit round 182, X.7 (part-built): new
      `src/ai/retrieval/meaning.py`, `src/ui/meaning_row.py`,
      `tests/test_retrieval_meaning.py`; changed
      `src/ai/retrieval/gather.py` (`_by_meaning` in `_pool`),
      `src/ai/retrieval/index.py` (`adopt` starts the embedding when a
      model is chosen), `src/ai/retrieval/__init__.py` (its docstring),
      two call lines in `src/ui/settings_dialog.py`,
      `scripts/measure_retrieval.py` (`--meaning`), `tests/conftest.py`
      (meaning Off and its store in a scratch folder); the brief's
      Outcome, the note in X.8, the README and this file.
- [ ] Commit round 181, X.6: new `src/ai/retrieval/rank.py` and
      `tests/test_retrieval_rank.py`; changed `src/ai/retrieval/gather.py`
      (the order chosen in `_pool`; X.6's parts on every item; the
      neighbours on the new scale), `src/ai/retrieval/__init__.py` (its
      docstring), `src/ai/enhanced_rag.py` (`search_with_neighbors` takes
      an optional `searcher`), `scripts/measure_retrieval.py`
      (`--rank on|off`), `tests/test_retrieval_way_in.py` (the critique's
      test, explained in the Outcome),
      `docs/publishing/retrieval_baseline.json` (0.802) and
      `retrieval_scores.md` (two rows); the brief's Outcome, the notes in
      X.7, X.8 and X.14, the README and this file.
- [ ] Commit round 180, X.5: new `src/ai/retrieval/marks.py`,
      `src/ui/found_rows.py`, `src/ui/found_settings.py`,
      `scripts/harness_found.py`, `tests/test_retrieval_marks.py`;
      changed `src/ai/retrieval/found.py` and `gather.py` (the query's
      names and count kept on `Found`), `src/ai/conversation_store.py`
      (`found_record`), `src/ui/context_preview_dialog.py`
      (`build_context_preview`, `found_view`, fits the screen),
      `src/ui/chat_widget.py` (the rating's model and record),
      `src/ui/creativeos_settings_dialog.py`, call lines in
      `src/ui/main_window.py` and `src/ui/manuscript_editor.py`,
      `scripts/screen_harness.py`, `scripts/check_project_safety.py`
      (reads `found.json`), `tests/conftest.py` (the note and the tick in
      a scratch store); the brief's Outcome, the notes in X.6, X.8 and
      T.1b, the README and this file.
- [ ] Commit round 179, X.4: new `src/ai/retrieval/` (`__init__.py`,
      `index.py`, `query.py`, `tasks.py`, `found.py`, `gather.py`,
      `sites.py`), `tests/test_retrieval_way_in.py`,
      `tests/data/x4_found_before.json`; changed `src/ai/enhanced_rag.py`
      (`refresh_index`; `rebuild_index` split into `_run_indexers` and
      `_build_graph`, same behaviour), call lines in
      `src/ui/main_window.py`, `src/ui/manuscript_editor.py`,
      `src/ui/grader_widget.py`, `src/ui/rephrase_dialog.py`,
      `src/ui/world_word_dialog.py`, `src/ui/passage_critique_dialog.py`,
      `src/ui/comprehensive_worldbuilding_widget.py`,
      `src/ui/worldbuilding/strengthen_element.py` and
      `src/video_studio/ai_director.py`; `tests/retrieval/runners.py`
      (the runners through the one way in), `scripts/measure_retrieval.py`
      (`--old-way`), `docs/publishing/retrieval_baseline.json` and
      `retrieval_scores.md` (X.4's row); the brief's Outcome, the notes in
      X.5, X.6, X.9, X.10, X.11 and J.10, the README and this file.
- [ ] Commit round 178, X.3: new `src/ai/request_budget.py`,
      `src/ai/report_room.py`, `src/ui/task_room_line.py`,
      `tests/test_request_budget.py`, `tests/data/x3_requests_before.json`;
      changed `src/ai/context_budget.py` (`Part.keep`, `keep_within`,
      `fit`, `fit_numbered`, `shrink_size`), `src/ai/model_room.py`
      (`tokens`), `src/ai/context_plan.py` (`ceiling`),
      `src/ai/draft_brief.py` (`as_parts`, `facts_by_relevance`,
      `as_prompt`), `src/ai/world_check.py` (`reply_tokens`, `readable`,
      `ask`), `src/ui/world_check_chat.py` (the worker and its last
      line), `src/ai/chapter_analysis_agent.py` and
      `src/ui/settings_dialog.py` (a call line each),
      `scripts/screen_harness.py` (`settings_task_room`),
      `tests/fits/tasks.py` (world check's builder),
      `docs/publishing/fits_baseline.json` (162 entries removed, none
      added), `docs/publishing/task_table.md`, four older tests
      (`test_server_prompts.py`, `test_reader_eye.py`,
      `test_genre_draft.py`, `test_draft_whole.py`; why, in the
      Outcome); the brief's Outcome, the notes in X.4, X.9, X.10 and
      X.11, the README and this file.
- [ ] Commit round 177, X.2: new `src/ai/search_kinds.py`,
      `src/ai/found_cut.py`, `tests/retrieval/__init__.py`,
      `tests/retrieval/project.py`, `tests/retrieval/library.py`,
      `tests/retrieval/cases.py`, `tests/retrieval/runners.py`,
      `tests/retrieval/score.py`, `tests/test_retrieval_score.py`,
      `tests/test_search_mends.py`, `scripts/measure_retrieval.py`,
      `docs/publishing/retrieval_scores.md`,
      `docs/publishing/retrieval_baseline.json`; changed
      `src/ai/project_lookup.py` (`_handle_search_project`),
      `src/knowledge/knowledge_store.py` (`search`,
      `distinctive_words`), `src/ai/enhanced_rag.py`
      (`get_context_for_ai`, `_search_knowledge_store`),
      `src/ui/main_window.py` (call lines: `PROJECT_SOURCE_TYPES`, the
      chat's found-context cut, the per-item cut),
      `tests/fits/chat_stand.py` (one name borrowed); the brief's
      Outcome, the notes in X.4, X.6, X.7 and X.11, the README and this
      file.
- [ ] Commit round 176, X.1: new `tests/fits/__init__.py`,
      `tests/fits/big_project.py`, `tests/fits/recorder.py`,
      `tests/fits/env.py`, `tests/fits/tasks.py`, `tests/fits/sweep.py`,
      `tests/fits/chat_stand.py`, `tests/fits/run_all.py`,
      `tests/test_every_task_fits.py`, `scripts/fits_baseline.py`,
      `scripts/task_table.py`, `docs/publishing/fits_baseline.json`,
      `docs/publishing/task_table.md`; the brief's Outcome, the notes in
      X.3, X.9, X.10 and X.11, the README and this file. No `src` file.
- [ ] Commit round 175, Y.1: new `src/ui/dataset_curation_window.py`,
      `src/data/dataset_split.py`, `src/data/dataset_sources.py`,
      `tests/test_dataset_curation.py`, brief 271; `src/ui/training_tool_window.py`
      now the old name of the new module; deleted `src/ai/mlx_conversion.py`,
      `src/ai/model_drift.py`, `src/ai/drift_eval.py`,
      `src/ai/preference_optim.py`, `src/ai/sft_format.py`,
      `src/ui/model_drift_dialog.py`, `src/cloud/` (all five files),
      `tests/test_model_drift.py`, `tests/test_preference_optim.py`;
      changed `main.py`, `src/config/creativeos_config.py` (the tile),
      `src/ai/training_insights.py`, `src/ui/training_insights_widgets.py`,
      `src/ai/model_builder_agent.py`, `src/ai/llm_client.py`,
      `src/ai/genre_baseline.py`, `src/ui/model_picker_widget.py`,
      `src/ui/model_hub_window.py` (👁 Hidden models…),
      `src/data/corpus_downloader.py`, `src/data/corpus_registry.py`,
      `src/ui/creativeos_settings_dialog.py`, `src/ui/per_task_model_picker.py`,
      `src/ui/grader_widget.py`, `src/ui/settings_dialog.py` (one text),
      `src/ui/prose_profile_page.py`, `scripts/harness_windows.py`,
      `scripts/screen_harness.py`, `docs/publishing/screens_baseline.json`,
      `tests/test_training_insights.py`, `tests/test_one_look.py`,
      `tests/test_one_look_third.py`, `tests/test_small_changes_s1.py`,
      `tests/test_any_task_on_any_model.py`, `tests/test_fit_sweep_u3b.py`,
      `tests/test_dataset_curation.py`; `docs/publishing/inventory.md`
      (one line), the README and this file.
- [ ] Commit round 174, J.4b: new `src/ui/screen_lines.py`,
      `tests/test_screen_lines.py`, brief 270; changed
      `src/ui/screen_groups.py` (the groups), `src/ui/main_window.py`
      (one call line), `src/ui/subproject_switch.py` (a follower),
      `src/ui/project_title.py`, `src/ui/story_look.py`,
      `src/ui/studio_look.py`, `src/ui/revise_look.py`,
      `src/ui/prose_profile_page.py`, `src/ui/styles.py` (a comment),
      `src/ui/kind_checks_ui.py`, `src/ui/check_outcomes_ui.py`,
      `src/ui/manuscript_kind_ui.py`, `src/ui/interview_chat.py`,
      `src/ui/guest_sheet_ui.py` (words that named a group),
      `src/ui/people_timeline_ui.py` (People on the project's line),
      `scripts/screen_harness.py`, `docs/publishing/screens_baseline.json`,
      `tests/test_fewer_top_level_tabs.py`, `tests/test_story_look.py`,
      `tests/test_checks_by_kind.py`, `tests/test_people_timeline.py`,
      `tests/test_retire_old_screens.py`; DESIGN.md, subprojects.md, lines in
      briefs 237 to 240, the README and this file.
- [ ] Commit round 173, J.4: new `src/data/subproject_store.py`,
      `src/ui/subproject_groups_ui.py`, `tests/test_subproject_store.py`,
      `tests/test_subproject_groups.py`; changed `src/ui/manuscript_tree.py`
      (call lines), `src/ui/project_title.py` (New group… and the J.2 fix),
      `scripts/check_project_safety.py`, `scripts/harness_hybrid.py`;
      brief 235's Outcome, lines in briefs 236, 238, 239 and 241, the
      README and this file.
- [ ] Commit round 172, J.3: new `src/ui/subproject_switch.py`,
      `tests/test_subproject_switch.py`; changed `src/ui/main_window.py`
      (the three handlers are call lines), `src/data/chapter_move.py`
      (its note); brief 234's Outcome, the README and this file.
- [ ] Commit round 171, J.2: new `src/ui/subproject_words.py`,
      `tests/test_subproject_words.py`; changed `src/ui/manuscript_tree.py`,
      `src/ui/manuscript_editor.py` and `src/ui/main_window.py` (call
      lines), `src/ui/manuscript_kind_ui.py` (the new-subproject box),
      `src/ui/kind_words.py`, `src/ui/project_title.py`,
      `src/ui/grader_widget.py`, `src/ui/consistency_dialog.py`,
      `src/ui/scorecard_widget.py`, `src/ui/habit_view.py`,
      `src/data/publishing_goal.py`, `src/data/runtime.py`,
      `src/data/export_choices.py`, `src/ui/export_route.py`; the
      expectations in eight older test files (brief 233's Outcome); brief
      233's Outcome, lines in briefs 234 and 235, the README and this file.
- [ ] Commit round 170, J.1: new `src/ui/project_title.py`,
      `tests/test_project_title.py`, `scripts/make_before_phase_j.py` and
      the folder `tests/fixtures/before_phase_j/` (four projects and
      `made.json`); changed `src/ui/write_frame.py` and
      `src/ui/manuscript_tree.py` (call lines), `tests/test_project_kind.py`
      and `tests/test_write_frame.py` (expectations); `docs/design/DESIGN.md`;
      brief 232's Outcome, lines in briefs 233, 234 and 235, the README and
      this file.
- [ ] Commit round 169, A.59: new `src/ai/passage_talk.py`,
      `src/ui/passage_talk_ui.py`, `tests/test_passage_talk.py`,
      `scripts/measure_passage_talk.py` and the two run files
      `docs/publishing/tier_runs/2026-12-11-passage-talk-*.json`; changed
      `src/ui/passage_chat.py` (`_talk_llm`, `start`), `src/ui/passage_hand.py`
      (a call line); brief 229's Outcome, the README and this file.
- [ ] Commit round 168, A.58: new `src/ai/revise_note_talk.py`,
      `src/ui/revise_note_chat.py`, `tests/test_revise_note_talk.py`,
      `scripts/measure_note_talk.py` and the three run files
      `docs/publishing/tier_runs/2026-12-11-note-talk-*.json`; changed
      `src/ai/beat_context.py` (`for_revision`), `src/ui/revise_chat.py`
      (the note talk first, A.33's rounds as the fallback); brief 228's
      Outcome, lines in briefs 229 and 261, the README and this file.
- [ ] Commit round 177, the plan for phase B (no code): new
      `docs/publishing/subproject_studios.md`; briefs 272 to 282 in
      `docs/publishing/pieces/`; a line in *What has changed* of briefs
      236, 240, 241, 243 and 245; changed `subprojects.md` (one note),
      the README, this file and `CLAUDE.md`.
- [ ] Commit rounds 165 to 167, the plans for phases J, T and X (no
      code): new `docs/publishing/subprojects.md`,
      `sampling_controller.md`, `right_context.md`; briefs 232 to 269
      in `docs/publishing/pieces/`; changed the README, this file and
      `CLAUDE.md`.
- [ ] Commit round 164, A.61: new `src/ui/draft_choice.py`,
      `src/ui/draft_button.py`, brief 231, `tests/test_draft_choice.py`;
      changed `src/ai/beat_draft.py` (kept pieces), `src/ai/draft_intent.py`,
      `src/ui/draft_chat.py`, `src/ui/beat_draft_ui.py`,
      `src/ui/passage_hand.py`, `src/ui/passage_chat.py`,
      `src/ui/write_ribbon.py` (a call line), `tests/test_beat_draft.py` and
      `tests/test_draft_whole.py` (the new question first), the README and
      this file. With your 8 Dec answers: `src/models/project.py` (a
      draft with no file yet is written at the save), `beat_draft.prepare`
      (new, wipe, redo), the planning for a chapter with no beats
      (`draft_chat`), the button beside Analyze ▾.
- [ ] Commit round 163, A.60: new `src/ai/beat_context.py`,
      `scripts/measure_talk_story.py`, brief 230,
      `tests/test_beat_talk_story.py`, the figures
      `tier_runs/2026-12-07-talk-story-gemma.json`, `-talk-story-box.json`
      and `-talk-story-box-2.json`; changed `src/ai/beat_talk.py` (the
      read, the suggestion), `src/ui/beat_draft_ui.py`, briefs 227, 228
      and 229, the README and this file.
- [ ] Commit round 162, A.57: new `src/ai/talk.py`, `src/ai/beat_talk.py`,
      `scripts/measure_talk.py`, briefs 227, 228 and 229,
      `tests/test_beat_talk.py`, the figures
      `tier_runs/2026-12-07-talk-gemma.json` and `-talk-box.json`;
      changed `src/ui/beat_draft_ui.py` (the talk), briefs 225 and 226's
      *What has changed*, the README and this file.
- [ ] Commit round 161, A.56: new `src/ai/beat_reshape.py`,
      `scripts/measure_reshape.py`, brief 226,
      `tests/test_beat_reshape.py`, the figures
      `tier_runs/2026-12-07-reshape-gemma.json` and `-reshape-box.json`;
      changed `src/ai/plan_changes.py` (`remove_events`, the outline kept
      in step), `src/ai/beat_draft.py` (`relength`, `Run.reshape`),
      `src/ui/beat_draft_ui.py`, `tests/test_pacing_tension.py` (no main
      window, said by the test), brief 225's *What has changed*, the
      README and this file.
- [ ] Commit the second 6 Dec fix to A.55 ("given the chapter
      outline"): changed `src/ai/draft_intent.py` (`_PREFACE`, "write
      it"), `tests/test_beat_draft.py`, `tests/test_beat_by_beat_talk.py`,
      brief 225's Review notes and this file.
- [ ] Commit the 6 Dec told-plan fix: new `src/ai/beat_arc.py` and
      `tests/test_beat_arc.py`; changed `src/ai/plan_told.py` (the
      prompt, the order, `arranged`, `data_for`), `plan_changes.py`
      (`outline_markdown`, the outline rewritten on replace, kept for
      **Undo**), `draft_engine.py` (`plan_data`), `src/ui/plan_told_ui.py`
      and `planner_outline.py` (`events_markdown` calls
      `outline_markdown`); brief 205's *What has changed* and this file.
- [ ] Commit X.13b (round 189): new `src/ai/voice_fit.py`,
      `src/ai/voice_block.py`, `scripts/measure_voice_fit.py`,
      `scripts/measure_x13b.py`, `tests/voices/` (`__init__.py`,
      `cast.py`, `requests.py`), `tests/data/x13b_requests_before.json`,
      `tests/test_voice_fit.py`, `tests/test_voice_block.py`,
      `docs/publishing/voice_fit_scores.md`,
      `docs/publishing/tier_runs/2026-12-12-x13b-box*.{md,json}`; changed
      `src/ai/prompt_mends.py`, `character_interview.py`,
      `character_tests.py`, `draft_voice.py`, `passage_critique.py`,
      `dialogue_craft.py`, `character_analysis.py`,
      `src/ui/interview_chat.py`, `tests/test_x13_prompts.py`; the
      Outcome, the notes in X.14 and T.6, the README and this file.
- [ ] Commit T.1 (round 190): new `src/ai/sampling/knobs.py`,
      `telemetry.py`, `verify.py`, `log.py`, `capture.py`, `baseline.py`,
      `scripts/sampling_baseline.py`, `tests/test_sampling_gauges.py`,
      `tests/fixtures/sampling_requests_before.json`,
      `docs/publishing/tier_runs/2026-12-12-sampling-probes.json`;
      changed `src/ai/llm_client.py`, `src/ai/task_server.py`,
      `src/ui/main_window.py` (two call lines), `tests/conftest.py`; the
      Outcome, the notes in T.1b, T.1c, T.2, T.2b, T.3, T.4, T.5 and T.6,
      the README and this file.
- [ ] Commit T.1b (round 191): new `src/ai/sampling/switches.py`,
      `src/ai/asking.py`, `src/ui/reply_feedback.py`,
      `src/ui/tuning_settings.py`, `scripts/harness_feedback.py`,
      `tests/test_reply_feedback.py`; changed `src/ai/sampling/log.py`,
      `src/ui/creativeos_settings_dialog.py`, `src/ui/main_window.py`
      (two call lines), `src/ui/chat_widget.py`, `src/ui/reply_room.py`,
      `src/ui/found_settings.py` (its docstring),
      `scripts/screen_harness.py` (three call lines), `tests/conftest.py`;
      the Outcome, the notes in T.1c, T.2, T.2b, T.3, T.5 and T.6, the
      README and this file.
- [ ] Commit T.1c (round 192): new `src/ui/look_over.py`,
      `tests/test_look_over.py`; changed `src/ai/asking.py`,
      `src/ai/sampling/log.py`, `src/ai/sampling/switches.py`,
      `src/ui/reply_feedback.py`, `src/ui/chat_sessions_ui.py` (two call
      lines), `scripts/harness_feedback.py`; the Outcome, the notes in
      T.2, T.2b, T.3, T.5 and T.6, the README and this file.
- [ ] Commit T.2 (round 193): new `src/ai/sampling/reward.py`,
      `engines.py`, `env.py`, `requirements-dev.txt`,
      `tests/test_sampling_env.py`; changed `src/ai/sampling/knobs.py`
      (`Limiter.override`) and `src/ai/sampling/log.py` (`write`'s
      `path`); the Outcome, the notes in T.2b, T.3, T.4, T.5 and T.6, the
      README and this file. Gymnasium 1.4.0 is in the project's `venv`
      only.
- [ ] Commit T.2b (round 194): new `src/ai/sampling/features.py`,
      `src/ai/sampling/policy.py`; changed `src/ai/sampling/posterior.py`
      (`A⁻¹` worked out only when a spread is asked for),
      `src/ai/sampling/__init__.py` (its docstring),
      `tests/test_sampling_posterior.py` (26 new tests); the Outcome,
      the notes in T.3, T.4, T.5 and T.6, the README and this file.
- [ ] Commit T.3 (round 195): new `src/ai/sampling/offline.py`,
      `src/ai/sampling/gate.py`, `scripts/sampling_prompts.py`,
      `scripts/sampling_explore.py`, `scripts/sampling_learn.py`,
      `scripts/sampling_ab.py`, `tests/test_sampling_offline.py` (24
      tests), `docs/publishing/sampling_runs.md` and eight
      `docs/publishing/tier_runs/2026-12-13-sampling-*.json` (figures
      only); changed `src/ai/sampling/features.py` (version 2),
      `tests/test_sampling_posterior.py` (its size test),
      `.gitignore` (`runs/`, the runs and their invented text, 124 MB,
      stay on this computer); the Outcome, the notes in T.4, T.5, T.6
      and X.14, the README and this file.
- [ ] Commit T.4 (round 197): new `src/ai/sampling/seq.py`,
      `src/ai/sampling/offline_seq.py`, `src/ai/sampling/segments.py`,
      `tests/test_sampling_seq.py` (25 tests),
      `docs/publishing/tier_runs/2026-12-13-sampling-learn-seg-chat-fast.json`
      (figures only); changed `src/ai/sampling/controller.py`,
      `gate.py` (`segments`, `seq_run`, off), `reward.py`
      (`latency_prompt`), `env.py`, `src/ai/llm_client.py` and
      `src/ui/main_window.py` (one call line each),
      `scripts/sampling_explore.py`, `scripts/sampling_learn.py`,
      `scripts/sampling_ab.py`, `docs/publishing/sampling_runs.md`; the
      Outcome, the notes in T.6 and X.14, the README and this file. The
      run (`runs/sampling/seg-chat-fast/`) stays on this computer.
- [ ] Commit T.5 (round 196): new `src/ai/sampling/controller.py`,
      `src/ai/sampling/monitor.py`, `src/ai/sampling/model_setup.py`,
      `src/ai/sampling/policies/chat-fast.npz` and `chat-gemma-4.npz`
      (the starting policies, 34 KB each: commit them),
      `src/ui/tuned_row.py`, `scripts/sampling_refit.py`,
      `scripts/sampling_shadow_report.py`, `scripts/harness_tuned.py`,
      `tests/test_sampling_controller.py`; changed
      `src/ai/model_limits.py` (`set_fields`),
      `src/ai/sampling/capture.py`, `log.py`, `switches.py`,
      `src/ai/draft_engine.py`, `src/ai/revise_engine.py`,
      `src/ai/passage_work.py`, `src/ui/main_window.py` (call lines in
      `ChatWorker.run`), `src/ui/reply_feedback.py`,
      `src/ui/task_server_dialog.py`, `src/ui/local_models_page.py`,
      `scripts/screen_harness.py` (three call lines),
      `tests/conftest.py`, `tests/test_sampling_offline.py`; the
      Outcome, the notes in T.4, T.6 and X.14, the README and this file.
- [ ] Commit T.6 (round 198): new `src/ai/sampling/voice_features.py`,
      `src/ai/sampling/voice_goal.py`, `src/ui/interview_voice.py`,
      `scripts/sampling_voice.py`, `scripts/sampling_voice_agreement.py`,
      `tests/test_sampling_voice.py`, the figures
      `docs/publishing/tier_runs/2026-12-14-sampling-voice-learn-*.json`
      (three); changed `src/ai/sampling/knobs.py`, `policy.py`,
      `controller.py`, `capture.py`, `verify.py`, `reward.py`, `log.py`,
      `model_setup.py`, `src/ai/asking.py`,
      `src/ai/character_interview.py`, `src/ai/draft_engine.py`,
      `src/ai/revise_engine.py`, `src/ai/passage_work.py` (call lines),
      `src/ui/interview_chat.py` (four call lines), `src/ui/look_over.py`,
      `scripts/harness_feedback.py` (two screens); the Outcome,
      `sampling_runs.md`, the notes in T.4 and X.14, the README and this
      file. (The runs' logs and invented text stay in `runs/`, not
      committed.)
- [ ] Commit X.14 (round 199): new `tests/test_phase_x.py`,
      `tests/fits/standard.py`, `tests/x14_switches.py`,
      `tests/data/x14_standard.json`; changed `tests/fits/recorder.py`,
      `tests/fits/tasks.py`, `tests/fits/sweep.py`,
      `tests/fits/run_all.py`, `scripts/task_table.py`,
      `src/ai/privacy.py`, `src/ai/analysis_prompts.py`,
      `src/ai/retrieval/__init__.py`, `rank.py`, `tune.py` (comments
      only); `task_table.md`, the closing table in `right_context.md`,
      the Outcome, the notes in J.10, J.11, J.14, B.9, B.10 and B.11,
      the README and this file.
- [ ] Commit round 200, the plan for X.7b (no code): new brief 283 in
      `docs/publishing/pieces/`; a line in *What has changed* of brief
      259 (X.7); changed `right_context.md`, the README (decision 40,
      the tracker) and this file.
- [ ] Commit X.7b and X.7's measure (round 201): new
      `src/ai/retrieval/embedding_models.py`, `src/ui/embedding_cards.py`,
      `src/ui/embedding_hub.py`, `tests/test_embedding_models_x7b.py`;
      changed `src/ai/retrieval/meaning.py`, `src/ui/meaning_row.py`,
      `src/ui/model_pages.py`, `src/ui/add_model_dialog.py`,
      `src/ui/model_picker_widget.py`, `src/ui/local_models_page.py`,
      `src/ui/model_hub_sources.py`, `src/ui/model_hub_window.py` (call
      lines), `src/ui/settings_dialog.py` (a comment),
      `src/ui/creativeos_settings_dialog.py` (two call lines),
      `src/ai/model_limits.py`, `src/data/model_download.py`,
      `src/data/model_sources.py`, `src/data/model_registry.py`,
      `tests/conftest.py`, `tests/test_retrieval_meaning.py` (two tests);
      `screens_baseline.json`, `retrieval_scores.md`,
      `right_context.md`, the Outcomes of briefs 259 and 283, the README
      and this file.
- [ ] Commit J.5 (round 202): new `src/models/subproject_plots.py`,
      `src/data/plot_store.py`, `tests/test_subproject_plots.py`; changed
      `src/models/project.py` (call lines and five private attributes),
      `src/data/safe_store.py` (`tell`), `scripts/check_project_safety.py`
      (the plots file); the Outcome of brief 236, a line in *What has
      changed* of briefs 237 (J.6), 238 (J.7), 243 (J.12) and 272 (B.1),
      the README and this file.
- [ ] Commit J.6 (round 204): new `src/ui/subproject_plot_ui.py`,
      `src/models/plot_reading.py`, `tests/test_subproject_plot_ui.py`;
      changed (call lines) `src/ui/main_window.py`, `save_guard.py`,
      `chat_reach_ui.py`, `reply_changes.py`, `subproject_switch.py`,
      `subproject_words.py` (the words), `story_planning_widget.py`,
      `plot/plot_manager.py`, `plot/timeline_fields.py`,
      `grader_widget.py`, `src/ai/readiness.py`,
      `src/ai/readiness_checks/opening.py`, `src/ai/media_package.py`,
      `src/ai/chapter_analysis_agent.py`, `src/data/people_timeline.py`,
      `scripts/harness_hybrid.py` (two screens),
      `tests/test_subproject_switch.py` (two names in its list); the
      Outcome of brief 237, a line in *What has changed* of briefs 238
      (J.7) and 241 (J.10), the README and this file.
- [ ] Commit J.7 (round 205): new `src/data/plot_links.py`,
      `src/ui/plot_links_ui.py`, `tests/test_plot_links.py`,
      `tests/test_plot_links_ui.py`; changed `src/models/plot_reading.py`,
      `src/ui/subproject_plot_ui.py`, `src/ui/subproject_words.py`, and
      call lines in `src/ui/plot/plot_manager.py`,
      `src/ui/plot/plot_timeline.py`,
      `src/ui/plot/freytag_pyramid_visual.py`, `src/ui/main_window.py`,
      `src/ui/grader_widget.py`, `src/ui/manuscript_editor.py`,
      `src/ai/draft_carry.py`, `scripts/check_project_safety.py`,
      `scripts/screen_harness.py`, `scripts/harness_hybrid.py` (a new
      screen); `tests/test_subproject_plot_ui.py` (two tests);
      `screens_baseline.json` (three hybrid Plot entries); the Outcome of
      brief 238, a line in *What has changed* of briefs 239 (J.8), 240
      (J.9), 241 (J.10) and 280 (B.9), the README and this file.
- [ ] Commit J.8 (round 206): new `src/data/timeline_links.py`,
      `src/ui/timeline_links_ui.py`, `tests/test_timeline_links.py`;
      changed `src/ui/subproject_words.py` (the words) and call lines in
      `src/ui/worldbuilding/timeline_builder.py` (with `add_event` split
      out of Add Event), `src/ui/plot/plot_event_editor.py` (and its
      least height 500 → 360), `src/ui/plot/plot_manager.py` (two, in the
      subplot box), `scripts/check_project_safety.py`,
      `scripts/harness_hybrid.py` (three screens); the Outcome of brief
      239, a line in *What has changed* of briefs 241 (J.10), 244 (J.13)
      and 245 (J.14), the README and this file.
- [ ] Commit J.9 (round 207): new `src/ui/beside_window.py`,
      `tests/test_beside_window.py`; changed `src/ui/subproject_words.py`
      (the words), call lines in `src/ui/manuscript_tree.py`
      (`chapter_menu` gains `full=False`), `src/ui/plot_links_ui.py` (Show
      beside live), `src/ui/main_window.py` (three),
      `scripts/screen_harness.py`, `scripts/harness_hybrid.py` (two
      screens); `tests/test_plot_links_ui.py` (one line);
      `screens_baseline.json` (`beside_part`, `beside_plot`); the Outcome
      of brief 240, a line in *What has changed* of briefs 245 (J.14), 279
      (B.8) and 285 (E.2), the README and this file.
- [ ] Commit round 225 (your recommendations): `src/ui/main_window.py`
      (one call line: a restore reloads every screen);
      `src/data/safe_store.py` (`hold`, `release`),
      `src/data/studio_store.py`; `src/video_studio/ai_director.py` (the
      JSON reader); `src/ai/studio_context.py` (AI fill on for a server,
      off on this computer); `scripts/measure_studio_context.py`
      (`--thinking`); new `tests/test_ai_fill_reading.py`;
      `tests/test_studio_follow.py`, `tests/test_phase_b_sweep.py`,
      `tests/test_studio_context.py`; three new runs in
      `docs/publishing/tier_runs/` (2026-12-17 critic-as-app, 2026-12-18
      gemma-4-reader and box-fast-beat-confirm); the Outcomes of briefs
      242, 273, 281 and 282, the README and this file.
- [ ] Commit B.11 (b) fixed (round 224): new `src/data/studio_load.py`,
      `tests/test_studio_load.py`; `src/ui/video_studio/studio_widget.py`
      (three call lines in Load storyboard); `tests/test_phase_b_sweep.py`
      (one test added, one docstring); `subproject_studios.md` (*As
      built*), the Outcome of brief 282, the README and this file.
- [ ] Commit B.11 (round 223): new `tests/test_phase_b_sweep.py`;
      `tests/test_phase_j_sweep.py` (two flaky tests mended, test-only);
      `scripts/check_project_safety.py` (the `studios.json` line counts
      links, copies, sources and a hidden offer);
      `scripts/harness_hybrid.py` (three screens:
      `hybrid_studio_give_box`, `hybrid_studio_shares_board`,
      `hybrid_studio_own_board`); `docs/publishing/subproject_studios.md`
      (*As built*), `subprojects.md`, `inventory.md`, `screens.md`,
      `docs/design/DESIGN.md`, `docs/multi_window_architecture.md`, the
      app's `README.md`; the Outcome of brief 282, the README and this
      file.
- [ ] Commit B.10 (round 222): new `scripts/measure_studio_context.py`,
      `docs/publishing/tier_runs/2026-12-16-studio-context-box-critic.json`,
      `…-box-fast.json`, `…-gemma-4.json` and `…-studio-context.md`;
      `src/ai/studio_context.py` (`ON` by tier, `DECIDED`);
      `tests/test_studio_context.py` (six new tests, three start from
      every use off); the Outcome of brief 281, a line in *What has
      changed* of brief 282 (B.11), the README and this file.
- [ ] Commit B.9 (round 221): new `src/ai/studio_context.py`,
      `tests/test_studio_context.py`, `tests/b9_prompts.py`,
      `tests/data/b9_studio_before.json`; call lines in
      `src/video_studio/ai_director.py` (AI fill's two requests, the
      rewrite, the actions), `src/video_studio/slide_agent.py`
      (`with_background`), `src/ui/video_studio/slide_agent_panel.py`
      (`set_background`), `src/ui/video_studio/studio_widget.py` (two),
      `src/ui/video_studio/scene_editor.py` (two),
      `src/ai/subproject_context.py` (one import at its end),
      `src/ui/reads_from_ui.py` (the three reasons' words, the tooltip),
      `src/data/studio_links.py` (`owners`);
      `tests/test_prompt_size_by_model.py` (one line); the Outcome of
      brief 280, a line in *What has changed* of briefs 241 (J.10), 281
      (B.10) and 282 (B.11), the README and this file.
- [ ] Commit B.8 (round 220): new `src/data/studio_links.py`,
      `src/ui/video_studio/linked_cards_ui.py`, `tests/test_studio_links.py`,
      `tests/test_linked_cards_ui.py`; `src/ui/studio_words.py` (the
      link's texts); `src/ui/video_studio/bring_in_ui.py` (Link or Copy in
      the box, the tooltip, install, forget); `scene_strip.py` (the edge,
      the linked group's hook, the lanes own only); `studio_view.py` (a
      linked card looked up); call lines in `src/ui/studio_own_ui.py`
      (two) and `src/ui/video_studio/chapter_video_ui.py` (two);
      `scripts/harness_hybrid.py` (three screens); the Outcome of brief
      279, a line in *What has changed* of briefs 240 (J.9), 280 (B.9) and
      282 (B.11), the README and this file.
- [ ] Commit B.7 (round 219): new `src/data/studio_cards.py`,
      `src/ui/video_studio/bring_in_ui.py`, `tests/test_studio_cards.py`,
      `tests/test_bring_in_ui.py`; `src/ui/studio_words.py` (Bring in…'s
      texts); call lines in `src/ui/studio_own_ui.py` (two),
      `src/ui/manuscript_tree.py` (one, in `forget_last`),
      `src/ui/video_studio/studio_widget.py` (four) and
      `src/ui/video_studio/scene_editor.py` (two); a card's tooltip in
      `src/ui/video_studio/scene_strip.py` and `scene_canvas.py`;
      `scripts/harness_hybrid.py` (`hybrid_bring_in_box`);
      `screens_baseline.json` (four `video_studio` entries under `kinds`
      13 → 14, `_about`); the Outcome of brief 278, a line in *What has
      changed* of briefs 279 (B.8), 280 (B.9) and 282 (B.11), the README
      and this file.
- [ ] Commit B.6 (round 218): new `src/ui/studio_series_ui.py`,
      `tests/test_studio_series_ui.py`; `src/ui/studio_words.py` (the
      offer's texts); call lines in `src/ui/studio_own_ui.py` (three),
      `src/ui/manuscript_tree.py` (one, in `forget_last`) and
      `scripts/screen_harness.py` (one, in `_kind_counts`);
      `scripts/harness_hybrid.py` (`studio_offer`, `studio_offer_board`,
      `studio_offer_box`, `offer_sample`, `offer_counts`);
      `tests/test_studio_own_ui.py` (one test clicks Not now first),
      `tests/test_kind_sweep.py` (names `novel_offer`);
      `screens_baseline.json` (`novel_offer video_studio` under `kinds`,
      `_about`; no figure changed); the Outcome of brief 277, a line in
      *What has changed* of briefs 278 (B.7), 279 (B.8) and 282 (B.11),
      the README and this file.
- [ ] Commit B.5 (round 217): new `src/data/studio_series.py`,
      `tests/test_studio_series.py`; the Outcome of brief 276, a line in
      *What has changed* of brief 277 (B.6), the README and this file.
- [ ] Commit B.4 (round 216): new `src/data/studio_sources.py`,
      `src/ui/video_studio/part_choices.py`, `tests/test_studio_sources.py`,
      `tests/test_part_choices.py`; `src/data/studio_store.py` (`change`,
      `_fill`); `src/data/chapter_move.py` (`_move_sources`);
      `src/video_studio/ai_director.py` (two lookups and the text);
      `src/ui/video_studio/chapter_text_picker.py` (the grouped list, its
      words in the kind's), `chapter_prose_window.py` (read-only rows),
      `scene_editor.py` (Pull from chapter, AI extract, the AI fill box);
      call lines in `src/ui/video_studio/studio_widget.py` (three),
      `src/ui/studio_follow.py` (one), `src/ui/studio_own_ui.py` (one);
      `src/ui/studio_words.py` (five texts); `scripts/harness_hybrid.py`
      (`hybrid_pull_grouped`); the Outcome of brief 275, a line in *What
      has changed* of briefs 276 (B.5), 278 (B.7) and 280 (B.9), the README
      and this file.
- [ ] Commit B.3 (round 215): new `src/ui/studio_place.py`,
      `src/ui/studio_own_ui.py`, `src/ui/studio_words.py`,
      `tests/test_studio_place.py`, `tests/test_studio_own_ui.py`; call
      lines in `src/ui/main_window.py` (one), `src/ui/subproject_switch.py`
      (a follower and one line in `changed`), `src/ui/screen_groups.py`
      (one line in `bring_back`), `src/ui/studio_follow.py` (`status`);
      `scripts/harness_hybrid.py` (four screens) and
      `scripts/screen_harness.py` (`_page("video_studio")` shows the line);
      `tests/test_subproject_switch.py` (pages, not their order);
      `screens_baseline.json` (`_about`, no count changed); the Outcome of
      brief 274, a line in *What has changed* of briefs 245 (J.14), 277
      (B.6) and 278 (B.7), the README and this file.
- [ ] Commit B.2 (round 214): new `src/ui/studio_follow.py`,
      `tests/test_studio_follow.py`; added to
      `src/models/subproject_studios.py` and
      `tests/test_subproject_studios.py`; changed
      `src/video_studio/chapter_video.py`, `src/video_studio/pending_removals.py`,
      `src/data/chapter_move.py`, `src/ai/chat_reach.py`,
      `src/ui/subproject_switch.py`, `src/ui/video_studio/chapter_video_ui.py`,
      `src/ui/video_studio/studio_view.py` (one line),
      `src/ui/video_studio/scene_editor.py` and `scene_action_dialog.py`
      (one argument each); call lines in `src/ui/video_studio/studio_widget.py`
      and `src/ui/main_window.py` (one); `tests/test_chapter_move_studio.py`
      (reads every Studio) and `tests/test_phase_j_sweep.py` (backups by
      their text); the Outcome of brief 273, a line in *What has changed*
      of briefs 274 (B.3), 275 (B.4) and 278 (B.7), the README and this
      file.
- [ ] Commit B.1 (round 213): new `src/models/subproject_studios.py`,
      `src/data/studio_store.py`, `scripts/make_before_phase_b.py`,
      `tests/fixtures/before_phase_b/` (three projects, `expected/`,
      `made.json`), `tests/test_subproject_studios.py`; call lines in
      `src/models/project.py` (beside J.5's), `src/data/project_add.py`
      (the side file, the rollback, Undo, `_take_out`);
      `scripts/check_project_safety.py` (studios.json and the Studios
      line); `tests/test_chapter_move_studio.py` and
      `tests/test_project_add.py` (one check each); the Outcome of brief
      272, a line in *What has changed* of briefs 273 (B.2), 274 (B.3),
      276 (B.5) and 282 (B.11), the README and this file.
- [ ] Commit J.14 (round 212): new `tests/test_phase_j_sweep.py`,
      `tests/folder_compare.py`; changed `src/ui/save_guard.py` (World
      keeps what it does not show), `src/ui/beside_window.py` (a
      tooltip's words), `src/ui/manuscript_editor.py` (two call lines:
      the Turn main box's title), `src/ui/write_frame.py`
      (`ChaptersHead` taken out), `src/ui/model_wait_notice.py` (no slot
      on the window's `destroyed`), `scripts/check_project_safety.py`
      (Reads from counted); `docs/publishing/inventory.md`,
      `docs/design/DESIGN.md`, `docs/publishing/subprojects.md`,
      `README.md`, `docs/AI_AGENTS_GUIDE.md`; the Outcome of brief 245, a
      line in *What has changed* of briefs 272 (B.1) and 282 (B.11), the
      README and this file.
- [ ] Commit J.13 (round 211): new `src/data/project_add_world.py`,
      `tests/test_project_add_world.py`; call lines in
      `src/data/project_add.py` (the plan's and the add's `world`, in
      `plan`, `_make`, `_roll_back` and `undo`; `PEOPLE_AND_WORLD`
      replaced, `people_and_world_line`), `src/ui/project_add_ui.py` (the
      second page, `WorldPage`; Next and Back; gathering and reloading
      Characters and World around the add and its Undo),
      `tests/test_project_add.py` (one line: the people line),
      `scripts/harness_hybrid.py` (one screen, `hybrid_add_people`); the
      Outcome of brief 244, a line in *What has changed* of brief 245
      (J.14), the README and this file.
- [ ] Commit J.12 (round 210): new `src/data/project_add.py`,
      `src/ui/project_add_ui.py`, `tests/test_project_add.py`; call lines
      in `src/ui/main_window.py` (one, File menu), `src/ui/project_title.py`
      (one), `src/ui/manuscript_tree.py` (one, in `forget_last`);
      `scripts/check_project_safety.py` (the record counted),
      `scripts/harness_hybrid.py` (one screen); the Outcome of brief 243,
      a line in *What has changed* of briefs 244 (J.13), 245 (J.14) and
      272 (B.1), the README and this file.
- [ ] Commit J.11 (round 209): new `src/ai/subproject_uses.py`,
      `scripts/measure_subproject_context.py`,
      `tests/test_subproject_context_uses.py`, `tests/j11_prompts.py`,
      `tests/data/j11_uses_before.json`, the six result files
      `docs/publishing/tier_runs/2026-12-16-subproject-context-*.json`;
      the table in `src/ai/subproject_context.py` (`ON`); call lines in
      `src/ai/beat_context.py` (two), `src/ai/beat_draft.py`,
      `src/ai/draft_fit.py` (a heading), `src/ai/report_fit.py`,
      `src/ai/chat_parts.py` (a heading), `src/ui/grader_widget.py` (two),
      `src/ui/main_window.py` (one), `src/ui/plot/plot_manager.py` (one);
      one line of `tests/test_subproject_context.py` (the table), one of
      `tests/test_safe_changes.py` (the default part size);
      section 6 of `docs/publishing/server_prompts.md`; the Outcome of
      brief 242, a line in *What has changed* of briefs 245 (J.14), 280
      (B.9) and 281 (B.10), the README and this file.
- [ ] Commit J.10 (round 208): new `src/ai/subproject_context.py`,
      `src/ui/reads_from_ui.py`, `tests/test_subproject_context.py`,
      `tests/j10_prompts.py`, `tests/data/j10_chat_before.json`; call
      lines in `src/ui/main_window.py` (three), `src/ui/manuscript_tree.py`
      (one), `src/ai/retrieval/sites.py` (the chat's searches),
      `src/ai/chat_parts.py` (the block's heading),
      `src/ui/context_preview_dialog.py` (its lines),
      `scripts/harness_hybrid.py` (two screens); the Outcome of brief 241,
      a line in *What has changed* of briefs 242 (J.11), 245 (J.14) and
      280 (B.9), the README and this file.
- [ ] Commit round 203, the plan for phase E (no code): new
      `docs/publishing/simple_layout.md`; briefs 284 to 298 in
      `docs/publishing/pieces/`; changed the README, this file and
      `CLAUDE.md`.
- [ ] Commit round 225, the plan for phase Z (no code): new
      `docs/publishing/articles_and_papers.md`; briefs 299 to 317 in
      `docs/publishing/pieces/`; changed the README, this file and
      `CLAUDE.md`.
- [ ] Commit round 226, the plan for phase SP (no code): new
      `docs/publishing/speed.md`; briefs 318 to 325 in
      `docs/publishing/pieces/`; a line in *What has changed* of
      briefs 294 (E.11), 298 (E.7b) and 316 (Z.18); changed the
      README, this file and `CLAUDE.md`.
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

**Phase J: one project, its subprojects** (four gates)

- [ ] **Part 1 passed (J.1 to J.4).** Both of your projects open as
      they did, apart from the title card, "subproject" in the list's
      menus and the links; every action of the list still works; the
      safety check passes on both. Committed.
- [ ] **Part 2 passed (J.5 to J.8).** After a checkpoint: each of your
      novellas shows the plot it showed; a plot of its own survived
      switching, saving and reopening; a linked plot followed its
      owner; a timeline event connected from World showed on its plot
      event's box, and one from Plot on World's list (J.8); the safety
      check passes on both. Committed.
- [ ] **Part 3 passed (J.9 to J.11).** You wrote for a session with
      another subproject beside you, and the chat answered from a
      subproject you ticked and not from one you did not. Committed.
- [ ] **Part 4 passed (J.12 to J.14).** On a copy first: a project
      added as subprojects, its own file untouched; then both real
      projects pass the safety check and open in the version of the
      app from before phase J. Committed.

**Phase X: the right context** (three gates)

- [ ] **Part 1 passed (X.1 to X.3).** You read the two tables (the
      tasks, the search's score), and a critique report's last section
      came back whole. Committed.
- [ ] **Part 2 passed (X.4 to X.8).** You wrote for a session with the
      tick on, marked a few found items, and nothing of yours was in
      the app's log. Both projects pass the safety check. Committed.
- [ ] **Part 3 passed (X.9 to X.14).** With a small model set for
      Writing, Critique and General chat, a session's work finished
      whole or said why not; with your usual models nothing read
      differently. Committed.

**Phase B: a Studio for each subproject** (four gates)

- [ ] **Part 1 passed (B.1 to B.3).** After a checkpoint with the Video
      Studio included: both of your projects' Studios show what they
      showed; a new subproject's Studio kept its own cards through
      switching, saving and reopening; every chapter video is still
      marked; the safety check passes on both. Committed.
- [ ] **Part 2 passed (B.4 to B.6).** On a copy first: a video series
      made from your cards, each card playing as before, the Studio's
      folder unchanged, Undo tried once; then the safety check on both
      real projects. Committed.
- [ ] **Part 3 passed (B.7 to B.10).** You copied and linked cards
      between two subprojects, changed a copy without changing its
      original, and read B.10's figures. Committed.
- [ ] **Part 4 passed (B.11).** Both real projects pass the safety
      check and open in the version of the app from before phase B with
      every card on its board. Committed.

**Phase E: one list, one page, one panel** (four gates; on the branch)

- [ ] **Part 1 passed (E.1 to E.3).** You reached every screen from
      the list and every tool from the line, on both of your projects,
      and found nothing missing against E.1's list. You agreed the
      counts that changed. Committed on the branch.
- [ ] **Part 2 passed (E.4, E.4b, E.5).** You wrote for a session: the
      Companion's notes, Next fixes and the chat all worked from the
      panel's tabs. Committed on the branch.
- [ ] **Part 3 passed (E.6 to E.8, with E.7b).** You wrote with Preview showing,
      in your longest chapter, and it kept up; an export is what it
      was. Committed on the branch.
- [ ] **Part 4 passed (E.9 to E.11).** You read the sweep's Outcome,
      used the branch on both projects at your usual window size and
      once at the smallest, both pass the safety check, and the main
      line's app still opens them. Committed on the branch. (E.12, and
      merging the branch, are yours to start.)

**Phase Z: articles, op-eds and papers** (four gates; in the new frame)

- [ ] **Part 1 passed (Z.1 to Z.3).** You gave an article a form,
      started from its outline, and your Novel project showed no
      change at all. Committed.
- [ ] **Part 2 passed (Z.4 to Z.10).** You drafted an invented news
      story from its cards and read what "Not in your reporting"
      listed; you read Z.5's figures and agreed where the new wording
      is on; an export held nothing of a source's notes or an
      interview. Committed.
- [ ] **Part 3 passed (Z.11 to Z.16).** You made an invented paper,
      brought references in, cited them, exported it in two styles
      and checked the list against a paper of your own; you read
      Z.15's figures; your projects still open in the main line's
      app. Committed.
- [ ] **Part 4 passed (Z.17, Z.18).** You read the sweep's Outcome;
      both real projects pass the safety check. Committed.

**Phase SP: speed** (one gate)

- [ ] **Passed (SP.1 to SP.8).** You read the sweep's table (each
      figure before, now, and its target). You started the app on
      your own largest project, clicked through a few chapters, typed
      and paused in a long one, and went to Plot, Revise and Publish
      and back: each felt quicker or no different, and nothing looked
      or read differently. Both real projects pass the safety check.
      Committed.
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
      *Changed 1 Dec, the writer: "for write. i am liking a white page with
      black text now. can we round the pages borders?"* So in Nocturne the
      page is **white with black text**, a sheet on the dark desk, with
      **rounded corners** (12 px); everything drawn on it (flags and their
      washes, the long-sentence washes, highlights, the annotation margin)
      takes its paper colours, as in Light. The window around it stays
      dark. Built in N.6.
      *1 Dec, the writer: "lights pages should be rounded as well".* So
      Light's page gets the same 12 px rounded corners: the one change to
      Light this pass makes on purpose (N.6 lists it as such).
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
      *Changed 1 Dec, the writer: "the icons should carry across both
      styles".* So the line icons replace the emoji in **Light too**: the
      same icons in both themes, Light's drawn in its own text colours. A
      deliberate change to Light, listed as such by N.12. The set is the
      mocks' own, Material Symbols Outlined (regular weight, unfilled).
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

- [ ] **N.1 (a): one new menu entry.** View had 4 entries (Toggle Chat,
      Voice Input, Multi-Window Mode, AI Debug Panel) and now has 5:
      Theme ▸ Nocturne / Light, after Multi-Window Mode (6 counted item
      by item). The harness does not count the menu bar, so no baseline
      changes. This is the one menu entry the pass adds (question a).
      Recommended: keep it where it is.
      *Answered 2 Dec: the recommendation.*
- [ ] **N.1 (b): the old tooltip colours.** In Light the tooltip stays
      as it was (near-black with white words). In Nocturne it is the
      raised slate (#334155) with near-white words, as DESIGN.md says.
      Nothing to decide unless you want Nocturne's tooltip darker than
      the menus. Recommended: as built.
      *Answered 2 Dec: the recommendation.*

- [ ] **N.2 (a): the large size set on this Mac.** Your main screen reads
      as 1512 × 982, so Nocturne opens with the mocks' sizes (14 px text,
      30 px titles). Recommended: as built. If it feels too large, say so
      and the threshold can rise, or a View ▸ Theme entry can choose.
      *Answered 2 Dec: the recommendation.*
- [ ] **N.2 (b): the page's font.** Your text keeps the font it shows
      today (the system font at 13 px where your text sets none), in both
      themes; only the interface around it changes. Recommended: as built
      (question d). Say if you would rather the page used Inter too.
      *Answered 2 Dec: the recommendation.*

- [ ] **N.3 (a): the count on a section bar.** DESIGN.md puts it at the
      right of the bar in the colour of what it counts; it stays after the
      title ("NEXT FIXES  (3)"), because it is part of the bar's words.
      Recommended: leave it until N.7 rebuilds the Companion, and decide
      there.
      *Answered 2 Dec: the recommendation.*
- [ ] **N.12 (a): the icons' size.** They are 1.15 times the text; the
      mocks draw theirs at about 1.4 times. Larger icons would make some
      rows taller and some buttons wider. Recommended: as built. Say if
      you want them larger, and the font is rebuilt (one figure in
      `scripts/build_icon_font.py`).
      *Answered 1 Dec: 1.4 times, as the mocks. Done in round 110.*
- [ ] **N.12 (b): emoji you type in a chapter.** They stay in colour, as
      the writer's own text. Recommended: as built.
      *Answered 1 Dec: keep them in colour.*
- [ ] **N.7 (a): the count on a section bar** ("OVERLY DESCRIPTIVE  (2)")
      stays after the title, not at the bar's right in a colour as the
      mock has it: moving it means drawing the bar differently, and six
      tests read its words. Recommended: leave it.
      *Answered 1 Dec: leave it after the title (this answers N.3 (a)
      too).*
- [ ] **N.7 (b): the Chapter Arc's labels** (Expo, Rise, Climax, Fall,
      End) are drawn half below the box's edge, in both themes, so they
      can hardly be read. Fixing it moves them up a few pixels in Light
      too. Recommended: fix it (say yes and the next session does).
      *Answered 1 Dec: fix it. Done in round 110.*

- [ ] **N.8 (a): the stage over the scorecard's columns.** The brief
      asked for one coloured band per stage across its columns; the mock
      itself writes the stage over each column in small capitals in its
      colour, and that is what was built (a band means a second header
      row drawn by hand). Neither stops the table scrolling sideways at
      1440 wide (26 checks). Recommended: as built.
      *1 Dec: the writer asked for Revise as close to the mocks as can be,
      labels allowed (decision 27); built in N.8b as the mock has it.*
- [ ] **N.8 (b): stat tiles on Prose Profile and Attributions.** Not
      built: Attributions has no figure but its count, and Prose
      Profile's figures are in "This chapter", shown only with a chapter
      open, so tiles would repeat them. Recommended: leave them out.
      *Answered 2 Dec: the recommendation.*

- [ ] **L.8 (a): the line at the top of Per-Task Models** still says a
      row on (default) falls back to the global model; with Every task it
      falls back to Every task first. Changing it means one line of words
      in `settings_dialog.py`, a file that gets call lines only.
      Recommended: allow that one line to change.
      *Answered 1 Dec: yes. Changed: "A row left on (default) uses Every
      task's model, else the global Local Model ID or your cloud
      default."*

- [ ] **W.1 (a): where the world check starts.** A typed request in the
      chat (any mode: "check the story against the worldbuilding") and a
      suggestion in Worldbuilding mode's empty chat. Recommended: so.
- [ ] **W.1 (b): which model reads.** The Worldbuilding task's model in
      Settings ▸ Per-Task Models, else Every task. Recommended: so; say
      if it should be the chat's own choice instead.
- [ ] **W.1 (c): fixing the text.** The model suggests a rewrite of the
      sentence and you accept it (as Improve does), or the chat only
      points to the passage. Recommended: suggest, never apply without
      your click.
      *Answered 1 Dec (W.1 (a) to (c)): build as recommended.*

- [ ] **N.10 (a): the Video Studio's arrangement.** The mock shows a
      preview monitor, an inspector and a timeline across the foot. The
      app's Video Studio is a board of scene cards you place and drag,
      each card's editor in its own window. Arranging it as the mock
      would make it a different tool (a new feature). Recommended: keep
      the board, with the new look; say if you want the timeline
      arrangement as a later piece.
      *Answered 1 Dec: keep the board. Changed 2 Dec: the board is kept as
      a second view and the mock's layout is added in front of it (N.15).*

- [ ] **N.14 (a): the rebuilt Prose Profile in Light too?** Recommended:
      yes, both themes (its new fields and figures must exist in both).
      *Answered 2 Dec: the recommendation.*
- [ ] **N.14 (b): "On target: 5 of 7 measures"** in place of the mock's
      "Adherence score 94.2%". Recommended: the count; a percentage reads
      as a grade the app cannot stand behind.
      *Answered 2 Dec: the recommendation.*
- [ ] **N.14 (c): named authors** are compared only where you have that
      author's corpus in the Training Studio; never a model's guess at a
      match. Recommended: so.
      *Answered 2 Dec: the recommendation.*
- [ ] **N.14 (d): the suggestion chips' words** (Tone: foreboding,
      melancholic, tense…): the first list will be in the piece's Outcome
      for you to edit.
      *Answered 2 Dec: the recommendations are fine; the list stays as built.*

- [ ] **N.15 (a): which Video Studio view opens first** the first time:
      Studio (the mock's layout; recommended) or Board.
      *Answered 2 Dec: as recommended.*
- [ ] **N.15 (b): the second row of tools** (Backends, Install…, Save,
      Load, +) folded into one line with "More ▾" in the Studio view, to
      save height. Recommended: yes; the Board view keeps the row.
      *Answered 2 Dec: as recommended.*
- [ ] **N.15 (c): dragging scenes in the strip** rewires the board's hops
      into one line (it asks first when they branch). Recommended: yes.
      *Answered 2 Dec: as recommended.*

- [ ] **N.16 (a): World's twenty sections as chips with counts**, the
      Section list kept at the row's end. Recommended: yes.
      *Answered 2 Dec: no chips. The dropdown stays the way to switch
      sections; its entries gain their counts ("Factions (5)").*
- [ ] **N.16 (b): the chosen world element shown beside the list to
      read, with Edit opening today's editor** (recommended), or every
      field editable in place (a larger rebuild of the editors).
      *Answered 2 Dec: read, with Edit opening today's editor.*
- [ ] **N.16 (c): a character's header strip** shows "in 7 of 12
      chapters" only once Across the book has counted it. Recommended:
      so.
      *Answered 2 Dec: as recommended.*
- [ ] **N.16 (d): the small tags on a character's cards** (PORTRAIT,
      IDENTITY, PSYCHOLOGY…). Recommended: as listed in the brief.
      *Answered 2 Dec: as recommended.*

- [ ] **A.1 (a): generating a clip or a picture from the chat.** Not
      offered (it is slow and may cost; the chat says where the button
      is). Recommended: so; say if you want it, with a confirm first.
      *Answered 2 Dec: no; the chat points to the button.*
- [ ] **A.1 (b): removing a character or world element from the chat**
      asks the app's own "Delete …?" first, Cancel the default.
      Recommended: so.
      *Answered 2 Dec: as recommended.*

- [ ] **N.15 (d): the time ruler and the audio and beat lanes** under the
      Video Studio's strip (the brief's second session) are not built.
      Recommended: build them as a small piece of their own if the strip
      feels bare once you have used it; nothing is lost without them.
      *Answered 2 Dec: leave for later. Then, the same day: finish it.
      Built in round 127.*
- [ ] **A.1 (c): typing in Story Planning's own fields** (main plot and
      the stages) is not written to the project before the chat changes
      the outline, as it now is for characters, the Prose Profile and
      the Planner. Recommended: do the same there in a small piece.
      *Answered 2 Dec: build it. Built in round 126.*

- [ ] **L.9 (a): the Per-Task Models lists** still offer every catalog
      model (MLX, PyTorch and the training bases), with the same long
      list you found too long on Local Models. Recommended: give them the
      same short list, with a "More models…" row that shows the rest, so
      nothing is lost.
      *Answered 2 Dec: yes. Built in round 129.*
- [ ] **L.9 (b): the starting context for a model on this computer** is
      32,768 tokens, not the model's full window (Gemma 4 31B can take
      256K, which would not fit in 32 GB beside the model). Recommended:
      keep it; raise it per model on the page when you want longer reads.
      *Answered 2 Dec: fit the context to the computer; warn when there
      may be too little room; leave models outside the computer alone (a
      server may be on your own network or online but not a big
      provider); you can still change every figure. Built in round 129.*

- [ ] **N.17 (a): three page names differ from the mock.** The mock says
      Data & Security, Writing Rules and Story Bible. Built: **Your
      Data** (Training Data and Your Details; nothing there is about
      security), **Writing Tools** (the daily target, the AI features
      and spelling data, which are tools more than rules) and
      **Knowledge Bases** (reference datasets; "Story Bible" would be
      mistaken for the project's own bible). Recommended: keep these.
      Say the word and the mock's names go in; it is one table.
- [ ] **N.17 (b): the mock's AI & Privacy page** has three cards (Cloud,
      your own server, On-device), an air-gapped switch and a grid of
      features with Select All. Built: the page as it was, renamed. The
      cards would need Primary AI to gain an On-device choice, and the
      switch would be a new, app-wide "nothing online" setting (today
      that is per project, in Prose Profile). Recommended: leave them,
      or ask for that switch as its own piece if you want it.
- [ ] **N.17 (c): the daily target card with no target set** says where
      to set one, so the card is always under the chapters list.
      Recommended: keep it, so the target can be found. The other way:
      hide the card until a target is set, as the Nocturne bar did.

- [ ] **N.18 (a): which Settings looked the same to you?** There are
      two windows: the launcher's (CreativeOS Settings, with the tabs
      Cloud Models and Local Models), which no round has changed, and
      Write's (the gear in the main window), rebuilt in rounds 128 to
      131. Restart the app and open Write's: Models and Local Setup
      should be the new pages. Recommended: build N.18, which gives the
      launcher's window the same two pages, so it no longer matters.
      *Answered 2 Dec: both, the launcher's and Write's. N.18 now starts
      by finding out why Write's did not change for you (Part 0), then
      rebuilds the launcher's.*
      *Also 2 Dec: cloud models and local models become one tab, called
      Models, laid out as the mock settings_local_model, in both
      windows. The N.18 brief is written to that.*
      *Also 2 Dec: one list of models, with local models downloaded
      from it.*
      *Built in round 132.*

- [ ] **A.2 (a): native tool calling.** The chat's tools are tags the
      model writes and the app runs: every model here (MLX, your server,
      Claude, ChatGPT) can follow them. OpenAI-style `tools` and Claude's
      `tool_use` would be more reliable for the online models and some
      servers, but need a path per provider. Recommended: try the tags
      with the 200K model first; add native calls only if it misses them.
- [ ] **Finding, round 137: one intermittent test.**
      `test_kind_sweep.py::test_a_long_label_marked_as_the_apps_follows_the_kind_and_goes_back`
      failed once in a 4-worker run (a tab name stayed "Manuscript
      Analysis" for a podcast while the list beside it changed) and has
      passed every time since. Nothing it uses changed this round.
      Recommended: a later session runs it a few times under -n 4 and
      looks at the tab bar's window check in `kind_words.relabel`.

- [ ] **A.4 (a): five tiers of model** (none, small, mid, large,
      frontier), worked out from what the app knows, with your own
      choice per model in Settings ▸ Models. Recommended: yes. The other
      way: keep today's three sizes and treat frontier as large.
      *Answered 2 Dec: yes, five tiers with your own choice per model.*
- [ ] **A.5 (a): changes the chat makes.** A survey of the code found
      that most are made at once with no Undo (creating, updating and
      merging elements, plot events, the story outline). Recommended:
      Undo for every one, and a question first only for delete, merge,
      an overwrite of more than one field, and any change after a web
      page was read. The other way: ask before every change.
      *Answered 2 Dec: as recommended. Undo for every change; a question
      first for delete, merge, an overwrite of more than one field, and
      any change after a web page was read.*
- [ ] **A.6 (a): the prompts most models get today** stay as they are
      until the new ones have been measured (A.9). Recommended: yes.
      *Answered 2 Dec: yes.*
- [ ] **A.9 (a): a frontier model in the measurements** costs money for
      each run. Recommended: one run of the fixed set, with the cost said
      first.
      *Answered 2 Dec: yes, one run, the cost said first.*

- [ ] **A.5 (b): the Video Studio's slide agent** changes a slide deck
      (adds, removes, moves slides and cards) with no Undo, and removing
      does not ask. It is outside the chat, so A.5 left it. Recommended:
      give it the same one Undo per reply, and a question before removing
      a slide, in a small piece.

- [ ] **A.6 (b): the drifted prompt copies.** The Plot tab's own chat
      prompt (13,800 characters) and the chat's plot mode (6,500) were
      written separately; so were four rephrase prompts. A.6 registered
      them, not merged them, because merging changes what those screens
      do. Recommended: merge each pair after A.9 has measured both on
      your server.

- [ ] **A.9 (b): measure Rephrase, critique and Write mode the same
      way.** Their house rules went live in A.6 unmeasured. A run is
      about 30 requests a model, one model at a time, on the made-up
      project. Recommended: yes, on the same three models, before the
      next change to those prompts.
      *Answered 3 Dec: yes, as recommended.*
- [ ] **A.9 (c): a small model's tags only when asked.** A message
      giving a name and details without a word like "add" or "keep"
      ("Ilse is the pilot, she distrusts Penhale") now gets no tags on
      a small model, so nothing is added. Recommended: keep it. The 7B
      model added unasked entries otherwise, and "add Ilse" still
      works.
      *Answered 3 Dec: keep it, as recommended.*
- [ ] **A.9 (d): the chapter Critique reports and the house rules.**
      The reports (Revise ▸ Critique) get the editing standards but not
      the house rules. A.9 (b) found that the passage critique was in
      the same state: its rules were written but never sent. Measured,
      sending them cost nothing on any model, so they are sent now.
      Recommended: send the reports the same rules after one
      measurement on a long made-up chapter. That run would also check
      A.7's whole-chapter reading on your server.
      **Measured 5 Dec** (A.36's Outcome): the five reports on the
      made-up chapter, three runs each way on each model. Planted faults
      found, of 8: Gemma 5.7 without, 6.0 with; the server 4.7 without,
      4.0 with. Each run varies by 1 to 3, so neither way wins.
      Recommended now: leave the reports as they are, with no house
      rules.
      *5 Dec, the writer: "the recommendations are correct." Built as recommended.*
- [ ] **A.11 (a): how it is reached.** Typed in the chat only ("draft
      chapter 7", "outline the next chapter with me"), confirmed with
      "Start · Not now". No button, and nothing on screen mentions it.
      Recommended: yes.
- [ ] **A.11 (b): where the draft lands.** As a new revision of the
      chapter, with your text kept as the revision before it. Nothing is
      typed into the page while it runs. Recommended: yes.
- [ ] **A.11 (c): a promise's place in the story.** To record "this
      chapter pays the promise made in chapter 2", a promise needs two
      new optional fields (where it was opened, where it was paid). The
      project file changes only for a project that uses them.
      Recommended: yes, written only when set. Until you answer, this is
      kept in the chapter's subplot notes and the file's format is not
      touched.
- [ ] **A.11 (d): what stops a draft.** A plan that contradicts
      something the earlier chapters established, and a major continuity
      finding in an earlier chapter that you have not dismissed. The
      chat stops and offers Fix it first, Not a problem, or Go on anyway
      (which is printed in the draft's report). Recommended: yes, with
      all three.
- [ ] **A.11 (e): earlier chapters never checked.** The book check can
      take a long time on a local model. Recommended: the chat says
      which chapters are unchecked and offers the check; it does not
      force it.
- [ ] **A.11 (f): the session's file.** Where a drafting session's
      answers, outline and beats are kept so it can be picked up after
      the app closes: `<project>.drafting.json` beside the project, as
      the chats are. Recommended: yes.
- [ ] **A.11 (g): the long-form tags on the new engine.** Today the
      chat's "write the full chapter" tags ask questions that lead
      nowhere and check nothing. Recommended: run them on the new engine
      in A.23, so they gain the voice, the checks and the revision.
- [ ] **A.11 (h): Write mode on the new engine.** Write mode keeps its
      own flow, repaired by A.11. Recommended: decide after A.25's
      figures.
- [ ] **A.11 (i): how many rewrites a beat gets.** Each rewrite is one
      more request to the writing model. Recommended: two, then the
      report says what is still wrong.
- [ ] **A.11 (j): too little of your own text to measure a voice.** With
      only a page or two written, the match cannot be trusted. A.17
      measures how much is enough. Recommended: the chat says so, asks
      for a sample or the Prose Profile, and drafts only if you say to,
      with the report saying the voice was not measured.
- [ ] **A.11 (k): when a drafted paragraph becomes yours.** Your voice
      is measured only from words you wrote; a paragraph the chat
      drafted is left out until you have rewritten it. Recommended: it
      counts as yours once more than a third of its words are changed.
- [ ] **A.11 (l): chapters a model wrote before today.** The app has no
      record of them, and they would be measured as your voice.
      Recommended: the chat asks once per project which chapters are not
      your own writing; you can change the answer by telling it.
- [ ] **A.11 (m): drafts kept as training data.** Each beat's request
      and prose, the versions the checks rejected, and your own revised
      version of the beat can go into the ratings store the Training
      window already reads. Recommended: kept only while data collection
      is on in Settings, on this computer only, private terms taken out;
      a model's unedited prose never counted as your voice.
- [ ] **A.11 (n): rating a draft.** Today a rating window opens after
      long-form writing. Recommended: one line of links in the chat
      under the report (Excellent · Good · Poor · Bad) instead.
- [ ] **A.11 (o): your revision picked up when you save.** When you edit
      a drafted beat, your version is the best training example there
      is. Recommended: yes, kept at save without asking each time, while
      collection is on.
- [ ] **A.11 (p): the payoff's rules.** Before outlining, the chat finds
      what the chapter gives the reader, and holds the payoff and
      outline to nine rules (something turns; shown in a scene; in the
      last third; earned; every beat does work; not a repeat; does not
      spend what the plot keeps for later; what it opens stays open; the
      draft delivers it). A failing rule is a question to you, never a
      silent change. Recommended: all nine, each able to be passed with
      "leave it".
- [ ] **A.11 (q): ideas from the chat.** Ideas for the chapter after its
      payoff is known, and up to three for the story from what the app
      has found (a quiet thread, a person who dropped out, an unpaid
      setup). Each must rest on the project and not repeat what the
      story has done. Recommended: the chat asks before offering; none
      is used unless you take it; a "no" is remembered for the session.
- [ ] **A.11 (r): an outline and your approval, always.** Even a chapter
      with beats in the Planner is shown, checked and agreed first, and
      then one message says what is about to be written. Recommended:
      nothing is written before you follow Write it, with no way round.
- [ ] **A.11 (s): choosing each beat, or reviewing after.** Choosing
      each beat in the window gives the most of your voice and takes
      your time at every beat; letting the app choose drafts the chapter
      unattended. Recommended: asked at approval each time, with "I'll
      choose each beat" first.
- [ ] **A.11 (t): how many versions of a beat.** Each version is one
      more request to the writing model. Recommended: three on a
      server's model, two on this computer's, changed to what A.19
      measures.
- [ ] **A.11 (u): a version you accept unchanged.** It is the model's
      text. Recommended: it stays out of your voice measure and is not
      counted as your voice in training; a beat you edit or write is.
- [ ] **A.11 (v): the beat window's shape.** A window the chat opens,
      with the figures in a thin bar across the top (a side bar costs
      more width on a small screen) and two tabs in place of two panes
      when narrow. Recommended: yes.
- [ ] **A.11 (w): habits noticed in what you change.** After five beats
      changed the same way the app notices ("you cut the last sentence
      of a paragraph"). Recommended: it asks once after a chapter and
      makes a rule only when you say.
- [ ] **Round 151 (a): the Planner's Tone, Voice, Style, Pacing and
      Themes boxes.** Found in A.15: what you type in those five boxes
      is never saved (it was so before this round). An answer the chat
      saves to them is kept. Recommended: a small fix in the Planner so
      the boxes save, in its own piece.
- [ ] **Round 151 (b): rewriting toward your voice.** A.19 found that
      a rewrite told how the draft differs from your voice moved it
      further away more often than nearer (on the server's model, with
      the instructions only, 3.75 before and 5.56 after). So the
      drafting never rewrites for the voice alone; it writes three
      versions, each shown different passages of yours, and keeps the
      best. Recommended: keep it so; measure again when you have a
      model trained on your writing.
- [ ] **Round 151 (c): three versions of a beat on this computer.**
      Question (t) recommended two. A.19 measured three halving the
      faults left (Gemma 4: 2.2 to 1.0) at 13 seconds a version.
      Recommended: three, as built.
- [ ] **Round 151 (d): the long-form tags (question (g)).** Not
      answered, so the tags keep their own writer. Moving them onto
      the new engine means they too need an agreed outline, payoff and
      your approval before writing. Recommended: yes, as a small piece
      after you have tried the drafting session.
- [ ] **Round 151 (e): "outline the rest of the story".** The chat
      recognises it and says it is not built. Recommended: build it as
      its own piece once a chapter's session has been tried.
- [ ] **Round 151 (f): the training export's two new filters.** A.26
      gives the export "only beats you revised" and "only drafts near
      your voice", in code only: a control in the Training window would
      raise its count of buttons. Your revisions of drafted beats are
      counted under the existing "Chat — writing assistance" box.
      Recommended: add the two filters as one small menu on the export
      button, when you next export.
- [ ] **A.27 (a): "accept the highlighted changes … or color them
      entirely".** I read this as: accept one at a time, or accept
      every change at once (and likewise put every one back). If you
      meant something else (a switch that shows the whole revised
      text in one colour, or hides the highlights), say so.
      Recommended: one at a time, **Accept all**, **Put all back**,
      and the existing hide-marks switch.
      *4 Dec, the writer: "yes, readers would go to each highlighted
      change and accept one at a time." Built that way; Accept all and
      Put all back stay as quiet shortcuts.*
- [ ] **A.27 (b): the revised text goes into the chapter, highlighted.**
      Your text before is kept as a draft and **Put back** restores a
      passage. The other way is to leave the chapter untouched and
      show proposals beside it. Recommended: into the chapter, as you
      described.
      *4 Dec, the writer: "the revised text goes into the new draft
      from the AI highlighted. unchanged text is not highlighted. the
      finished draft can be made the main draft through the tool. we
      save the old draft once it is no longer main and allow the user
      to delete it through the tool." So: a new draft that is not the
      main one until you make it so; the plan's briefs are corrected
      (brief 194, What has changed).*
- [ ] **A.27 (c): one new button on Revise ▸ Critique**, "Revise from
      this critique…" (6 buttons become 7). Recommended: yes; nothing
      is added to Write, its ribbon or the right-click menu.
- [ ] **A.27 (d): where you act on one change.** A small strip under a
      highlight you click (**Accept · Put back · Rewrite…**), and the
      Next fixes card to step through them. Recommended: both.
- [ ] **A.27 (e): a cut has nothing to highlight.** Recommended: a mark
      on the join where the words were, and the strip shows what was
      cut.
- [ ] **A.27 (f): saving with changes not yet accepted.** The chapter
      saves as it stands, with the new words; the highlights are kept
      beside the project and come back when you open it. Exporting
      says how many chapters hold changes you have not accepted and
      does not stop you. Recommended: yes.
- [ ] **A.27 (g): a change you accept without touching it** is the
      model's text: it stays out of your voice measure until you
      rewrite it, as with a draft. Recommended: yes.
- [ ] **A.27 (h): notes it will not act on by itself.** A note about
      the whole chapter ("the middle drags") or one that needs a new
      scene is listed as "left for you" unless you say where and what.
      Recommended: yes; it never restructures a chapter unasked.
- [ ] **A.27 (i): how much may change.** When the plan would change
      more than two fifths of the chapter, the approval says so before
      you agree. Recommended: warn, do not stop.
- [ ] **A.27 (j): the critique on a small or mid model reads only the
      start of a long chapter** (1,200 or 2,500 words). The chat will
      say how far it read. Recommended: also run the reports in parts
      over the whole chapter when revising from them; decided after
      A.36 measures it, with question A.9 (d).

- [ ] **A.39 (a): "a summary of the story available".** I read this
  as: the model should know what has happened up to the chapter it is
  working on (for the drafting questions, a told plan, a revision, the
  chat), from a summary of each chapter kept beside the project that
  you can see and correct in the chat. If you meant a summary for
  readers or for you (a synopsis to export), say so. Recommended: as
  read; planned as A.39.
- [ ] **A.40 (a): may a local model be measured on your own
  chapters?** A.40 measures on made-up text with a public-domain
  "writer", because nothing of yours goes to the box. A local model
  never leaves this computer, so it could also be measured on your
  own manuscript, which would say more about your voice. Recommended:
  yes for local models only, read-only, nothing written to your
  project; A.40 does not do it until you say so.
  *4 Dec, the writer: "yes please measure on my manuscript." A.40
  measures the local models on your manuscript as well, read-only;
  the box still gets made-up text only.*
- [ ] **A.38 (a): when a draft finishes, into the chapter at once or
  ask first?** Recommended, and how A.38 is written: at once when the
  chapter is empty (with Undo), ask when it already holds text.

- [ ] **A.40 (b): which way should the mid tier draft with?** On the
  server's model, "continue" (your last pages given to the model as text
  it carries on, the beat's plan as a note) was clearly closer to the
  sample: 2.07 against today's 3.05 and 3.51. On Gemma 4 it was not
  (3.88 against today's 3.26 and 5.53), and on your own chapters 3 and 7
  it was about the same as today. Both models are the mid tier, so
  nothing was changed. Read `docs/publishing/tier_runs/2026-12-04-ways-box-pairs.md`
  (today against continue on the server; the key is at the bottom) and
  the pairs from your own chapters (the A.40 Outcome names the file).
  Recommended: if you pick continue on most pairs, take continue for
  the mid tier (one line in `draft_way.py`); otherwise keep today's way.
  *5 Dec, the writer, on the server's pairs: A, A, A, A, B, B: today's
  way four times, continue twice. The mid tier keeps today's way;
  `draft_way.CHOSEN` stays empty.*
- [ ] **A.35 (a): should the chat's model be able to propose changes to
  a chapter at all?** Built as the brief says: up to three a reply,
  each checked first, each asked under the reply, and only into the AI
  draft (never the main one). Recommended: keep it; it is only offered
  when a message is about a critique, a revision or a draft.

  *5 Dec, the writer: "A chat model can propose changes." Kept as built.*
- [ ] **A.32 (a): twenty revised passages to read by hand.** The flow
  checks were judged by figures only; the brief asks for twenty
  passages read in place ("reads on" or "shows its seam") to learn how
  often a check is wrong. They are in `tier_runs/2026-12-04-revise-gemma.json`
  and `-revise-box.json` under "chosen" (made-up text only).
  Recommended: read ten from each model when you have half an hour; a
  check wrong more than one time in five becomes a note, not a fix.
  *5 Dec, the writer: "We will read A.32 after things are done."*
- [ ] **A.36 (a): Gemma's revision moved the chapter away from its
  writer** (2.83 → 3.56, every note met; the server's did not). The
  report says so first and every change is only a proposal. Recommended:
  leave it so, and revise with the server's model when it is on; ask
  for a piece that keeps the voice as a check on each passage if you
  see it in your own chapters.
  **Corrected 5 Dec:** it did not. The voice measure counted every line
  break of the hard-wrapped made-up chapter as a sentence end, and the
  models give passages back unwrapped. Measured with line breaks read
  as spaces, no run moves the voice beyond the noise, on either model.
  Nothing to decide here any more.
- [ ] **A.36 (b): the voice measure and line breaks.** `writer_voice`
  ends a sentence at every line break, so hard-wrapped text (pasted
  from a book or an email, imported from a plain-text file) reads as
  very short sentences. Revision now measures around it. Mending it in
  the measure itself changes the stored voice fingerprints (they would
  be recomputed once, as their version says) and could move figures
  calibrated on them. Your own manuscript is not hard-wrapped, so it
  makes no difference to you today. Recommended: mend it in its own
  small piece, with the fingerprints recomputed and the calibrations
  checked, if you ever import hard-wrapped text.
  *5 Dec, the writer: "the recommendations are correct." Built as recommended.*
- [ ] **A.41 (a): a description that is not clear.** "Where Mara
  meets Tobin" may fit two places. Recommended: the chat asks, with up
  to three places to choose from, and never picks one by itself.
  *5 Dec, the writer: "the recommendations are correct." Built as recommended.*
- [ ] **A.42 (a): Write mode sees the words it replaces.** Today,
  with words selected, Write mode replaces them with the reply, but
  the model is never shown them. Recommended: show it the selected
  words. Nothing else in Write mode changes.
  *5 Dec, the writer: "the recommendations are correct." Built as recommended.*
- [ ] **A.44 (a): where a passage's change goes.** Your words were
  "within the existing draft". Recommended: into the draft that is
  open, only after **Make the change**, in one Undo step, highlighted
  until you accept it. A critique's whole-chapter revision still makes
  a new AI draft (your answer of 4 Dec).
  *5 Dec, the writer: "the recommendations are correct." Built as recommended.*
- [ ] **A.44 (b): how a highlighted change is decided.** Recommended:
  **Accept · Put back · Rewrite…** under the reply and on a
  right-click of the highlight; no new button on the Write screen. A
  revision you made the main draft gains the same right-click (today
  its highlights in the main editor have no Accept).
  *5 Dec, the writer: "the recommendations are correct." Built as recommended.*
- [ ] **A.45 (a): the chat's own proposed change.** Since A.35 it
  lands in an AI draft, making a new one for a single sentence.
  Recommended: with no AI draft under review, it lands in the open
  draft like any other passage change.
  *5 Dec, the writer: "the recommendations are correct." Built as recommended.*
- [ ] **A.45 (b): the chat's proposed change for a chapter that is not
  open.** The plan said such a change should do nothing and ask you to
  open the chapter. That would have taken away what A.35 did (a new AI
  draft beside the main one, the main draft untouched), so it was kept:
  for the chapter that is open, the change goes into the open draft;
  for any other chapter, a new AI draft as before. Recommended: keep it
  so. The other way is one line to change.
  *5 Dec, the writer: "keep the recommendation for A.45 (b)." Kept as built.*
- [ ] **A.46 (a): Gemma 4's temperature (fixed, please check).** Gemma
  4 is loaded through mlx_vlm, which never read the temperature the app
  passed, so every Gemma request in the app was written at temperature
  0: the same words each time. Fixed this round; this changes every
  task you run on Gemma (chat, drafting, revising, rephrasing), not only
  passages. The earlier tier measurements on Gemma were all made at
  temperature 0. Recommended: keep the fix, and remeasure a task on
  Gemma only if one now seems worse to you.
  *5 Dec, the writer: "please keep the temperature fix for gemma." Kept.*
- [ ] **A.46 (b): a revision asks three times for one answer.** On a
  passage with a clear note, Gemma gave word for word the same revision
  to all three requests in six of eight cases, the server's model in
  four. The app shows the one. Recommended: stop asking after two
  requests give the same words (saves a request, never loses a
  version); this changes A.31's engine, so it waits for your yes.
  *5 Dec, the writer: "The A.46(b) recommendation is fine." Built the
  same day: `revise_engine.Engine._twice`; the engine stops asking when
  a version gives the same words as an earlier one (chapter revisions
  too). Two new tests in test_revise_engine.py; the every-version-fails
  test now counts three requests, not four.*
- [ ] **A.46 (c): the model finding the passage you describe.** The
  rules find a described passage in 8 of 10 while sure, and ask for the
  other 2. Asked to find it, Gemma 4 was right in 10 of 10; the server's
  model in 7, and quoted the paragraph next to the right one, sure of
  itself, in 3. Recommended: keep the rules as the finder; when they
  ask, a later piece could put the model's pick first among the places
  offered, never take it by itself.
  *5 Dec, the writer: "Why keep the app rules, I need more explanation?"
  Explained in the chat the same day (a wrong pick changes words you
  never meant, and a model is as sure when wrong; the rules work with no
  model and give the same answer every time; ten requests are too few to
  trust Gemma's 10 of 10). Then: "the recommendation is good there."
  The rules stay the finder. Then: "plan and build it": A.47, built
  the same day (brief 216).*
- [ ] **A.48 (a): which genres get a card.** Recommended: all eleven
  the app already knows (horror, gothic, romance, mystery, thriller,
  science fiction, western, frontier, fantasy, adventure, literary).
- [ ] **A.48 (b): your own cards.** Recommended: a file you put in
  `~/.creativeos/genre_cards/` replaces a card or adds a genre; no
  editor for cards on screen in this plan.
- [ ] **A.48 (c): who checks the scholarship.** The cards are written
  by the building session from named works (listed in the design).
  A model can attribute an idea to the wrong author. Recommended: the
  session lists every line it was not sure of, and you read each card
  once before trusting it.
- [ ] **A.49 (a): where "On purpose" lives, and one more button.**
  Recommended: on Prose Profile under **Do not write**, the same chips
  and field. That adds one **+ Add** button to the page, so its count
  of buttons rises by one: **A.49 waits for your yes** (rule 13). If
  no: **On purpose** lines are typed into the **Do not write** field
  after the words "on purpose:", with no second button.
  *6 Dec, the writer: "ill take the recommendation and tweak with
  opus." Agreed: a second box under **Do not write** with its own
  **+ Add**; Prose Profile's count of buttons may rise by one for it.*
- [ ] **A.50 (a): projects you already have.** A project with a genre
  set gets a critique that reads against the card from the day A.50
  is built. Recommended: yes; each such note says which convention it
  comes from, and the figures and bands do not change.
- [ ] **A.51 (a): asking about a moment the genre usually owes.**
  Recommended: once, when an outline is agreed, at most two, with
  **Yes, on purpose · Add a beat · Leave it**.
- [ ] **A.53 (a): other kinds.** Recommended: Novels only for now; a
  podcast, a video series or a nonfiction piece gets no card.
- [ ] **A.53 (b): the outline's card is off.** Measured on three
  made-up chapters: with the card, Gemma 4's three outlines of a plan
  were more alike (0.354 against 0.308), and the server's were nearer
  the genre's usual shape (0.047 against 0.01), though less alike to
  each other (0.08 against 0.182). One outline more or less moves these
  by about a tenth. Recommended: keep it off; turn it on only after a
  larger set (more chapters, several runs) shows it does no worse. It
  is one line to turn on (`genre_cards.OFF`).
- [ ] **A.53 (c): the draft's card is off.** With the card the server's
  drafts came much nearer your voice (2.323 against 4.688) and left the
  on-purpose break alone (it "rescued" one without the card); Gemma 4's
  came a little further from it (4.749 against 4.583). The brief's rule
  says off unless both do no worse. Recommended: on for a draft model
  on the server (rated large or set as such) and off for Gemma 4; that
  is a small change by tier, built only if you say yes.
- [ ] **A.53 (d): two hybrid entries counted on the Novel's page.**
  The screen harness counts a Hybrid project's Write screen first, and
  opening its chapter makes the Novel the open manuscript again, so its
  podcast's and video series' Prose Profile entries are in fact the
  Novel's page. They rose by one with **On purpose**, as the Novel's
  did (noted in `screens_baseline.json`, the harness not changed).
  Recommended: correct the harness so each part's page is counted as
  its own kind, in a small piece of its own; their real pages hide
  **On purpose** and keep their count.
- [ ] **A.53 (e): tests that flush every deferred delete in the app.**
  Two such tests crashed a worker this round (a test fault, not the
  app's) and were changed to flush only their own widgets. About twenty
  other test files (`grep -l "sendPostedEvents(None" tests`) still do
  it, and the occasional crash noted on the Tests line since round 154
  is likely the same cause. Recommended: a small piece that gives the
  tests one shared helper and changes them all; no app code changes.
- [ ] **A.54 (a): one version a beat.** Beat by beat writes one
  version of each beat, so each answer is short and lands at once; the
  drafting session (Talk it through first) still writes three and lets
  you choose. Recommended: keep one.
  *6 Dec, the writer: "we would keep one final version per beat. the
  chat should ask questions on each beat to help it write instead of
  offering three versions in chat." Built in round 160: one version a
  beat, and the chat asks about each beat before writing it.*
- [ ] **A.54 (b): how long a chapter is.** Beat by beat asks for about
  3,000 words, spread over the beats by how much each holds (250 to
  1,200 a beat). Recommended: the offer asks the length once ("about
  3,000 words?"), a small change built if you say yes.
  *6 Dec, the writer: "the offer should suggest a chapter length with a
  recommendation. the user can accept the length or provide their own."
  Built in round 160.*
- [ ] **A.54 (c): the drafting session's own requests.** Talk it
  through first does not yet give its requests the chapter summaries,
  the plot and the world's entries that beat by beat gives. Recommended:
  give them the same, measured on Gemma 4 first.
  *6 Dec, the writer: "please test first. gemma isn't always the chosen
  model there." Round 160 writes the tests first and measures on Gemma 4
  and on the server's model.*
- [ ] **A.54 (d): when the pop-up comes.** At three fifths of the
  model's room, once per compaction. Recommended: keep.
  *6 Dec, the writer: "pop up number is fine."*
- [ ] **A.54 (e): what makes a beat long.** More than three sentences of
  what happens, a move in time or place inside it, more than 70 words,
  or more than 900 words planned. Recommended: keep, and tell me of a
  beat it gets wrong.
  *6 Dec, the writer: "keep the rules and we will work on beats that are
  wrong."*

- [ ] **A.55 (a): prose asked for in words no route knows.** Your
  "given the chapter outline, please write the chapter" went to the
  general chat, which wrote the chapter into the chat; that phrasing is
  now known, but another one could slip past the same way. Recommended:
  when the general chat's answer would be prose of a chapter (a request
  to write with the open chapter's plan having beats), it offers the
  beat-by-beat writing instead of writing in the chat: a small piece,
  built if you say yes.

- [ ] **A.57 (a): how many questions before a beat.** At most four on a
  mid model (two small, six large); the model may stop sooner, and you
  can say "write it" any time. Recommended: keep, and tell me if the
  talks feel long or short.
- [ ] **A.57 (b): Rephrase in A.59.** The passage's talk is planned for
  Revise and Suggestions only; Rephrase stays immediate, as it changes
  the words, not what they do. Recommended: keep it so.
- [ ] **A.60 (a): the model's read on every beat.** The server's model
  wrote a read of every beat, the sound ones too ("risks being a mere
  relocation"); Gemma left the sound ones without one. Recommended: keep
  it, as the critical editor you asked for; if it nags, I would show it
  only when it names something from the story (a page, the chapter
  before, the world, the genre).
- [ ] **A.60 (b): critique of the writing.** The beat talk reads each
  beat's plan, and sees how the chapter so far ends; a beat already
  written is critiqued and revised as a passage (A.59, which now asks for
  the same story and genre). Recommended: build A.59 next, then A.58.
- [ ] **A.60 (c): the suggestion is a plan, not prose.** "Help me
  develop this beat" gives what happens, who, where and how it ends; the
  prose is written after, from the talk. Recommended: keep it so.
- [ ] **A.61 (a): what "New draft" means.** Built as: a fresh draft from
  the plan in the chapter, the old one saved under 📄 Chapter ▾ ▸ View
  drafts (as "start fresh" did). Not a second draft kept beside the first
  to compare side by side. Recommended: keep; View drafts… brings the old
  one back.
  *Your answer, 8 Dec: "new draft, if one exists, creates a new draft. the
  user is asked if they want to wipe the existing draft or create a new
  one if a draft exists." Done: **New draft** asks **Start a new draft ·
  Wipe it**; a new draft is its own draft, the old one stays as its own.*
- [ ] **A.61 (b): Write after it as a fourth choice.** You named three;
  the old question's "write after it" is kept as the fourth (rule 11).
  Recommended: keep.
  *Your answer, 8 Dec: "Write after as the fourth choice is fine."*
- [ ] **A.61 (c): a chapter with no beats in its plan.** New draft and
  Redo go to the talk-it-through session as before, and kept pieces
  cannot be placed (the chat says so). Recommended: plan the beats first
  (the Planner, or "plan chapter 7 with me"); placing kept pieces without
  beats would be a small piece if you want it.
  *Your answer, 8 Dec: "a chapter without beats triggers the planning in
  chat." Done: the planning starts at once, and once the outline is agreed
  the beats are written into the chapter, with any pieces kept.*
- [ ] **A.61 (d): where the button is.** On the Draft tab, so the Home tab
  and Write's count (12) are unchanged. Recommended: keep it there; on
  Home it would be one more button on the first thing you see.
  *Your answer, 8 Dec: "the buttons place should be next to the analyze
  button on the write's writing tab." Done: right after 🔍 Analyze ▾, which
  is on the ribbon's **Review** tab (there is no tab named Writing; say if
  you meant another place).*
- [ ] **A.61 (e): where a kept piece lands.** The model marks the place
  and the code puts your words there; with no mark, the piece goes at the
  end of its beat and the chat says so. Not yet measured on Gemma or the
  server. Recommended: try it; I can measure how often the mark is placed
  if it lands badly.
  *You asked, 8 Dec: "what do you mean by kept peice?" A passage of your
  draft you want in the redone draft exactly as you wrote it: on **Redo
  it**, highlight it and say "keep this", or name it ("keep the first
  paragraph"). The new draft is written around it; the model only chooses
  where it sits.*

### Phase J: one project, its subprojects (asked 10 Dec, round 165)

Your eight answers of 10 Dec are recorded at the top of
[subprojects.md](subprojects.md) and in README decision 34. These are
what they left open. The briefs are written to the recommendations.

- [ ] **J (a): how I read "title layer".** You said: "lets have the main
  project be a title layer in the sidebar since sub-projects live
  underneath. users click the title to get to the main project elements
  like the overall timeline, worldbuilding, and characters." The plan:
  the project's name is the title; **what is today the main manuscript
  is the first subproject row under it**, under its own name, like the
  others; on disk it stays exactly where it is. Recommended. The other
  reading (the title *is* the main manuscript, and a click opens its
  chapters) would leave the title unable to go to the timeline and the
  world.
- [ ] **J (b): the order of work.** A.58 and A.59 are unticked above
  phase J and no J piece needs them. Recommended: start the phase with
  "Do J.1"; do A.58 and A.59 whenever you like.
- [ ] **J.1 (a): the card on every project.** A project with one
  manuscript also gets the title card: its small label changes from
  "CHAPTERS" to "PROJECT" and it gains the four links. No count rises.
  Recommended: yes, so every project looks the same.
- [ ] **J.1 (b): the kind on a row** only when the project mixes kinds
  (a novel beside a podcast). In a project of one kind it would say
  NOVEL on every row. Recommended.
- [ ] **J.1 (c): the Encyclopedia as a fourth link** beside Characters,
  World and Timeline. You named it in your request. Recommended.
- [ ] **J.1 (d): a click on the title goes to Story ▸ World** (or
  Characters, if used last). A page of the project's own would be a new
  screen, which rule 13 forbids and nothing here needs. Recommended.
  (J.1, built 11 Dec, round 170: J (a) and J.1 (a) to (d) are built the
  recommended way, the card in Light as well as Nocturne. Say if any
  should differ.)
- [ ] **J.2 (a): "subproject" for every kind** in the list's menus and
  boxes; a kind's own word ("Season", "Series") stays inside its own
  screens and exports. Recommended.
- [ ] **J.2 (b): the name offered for a new one:** "Novella 1" for a
  Novel, as today; "Podcast 1", "Video series 1" for the others.
  Recommended.
  (J.2, built 11 Dec, round 171: (a) and (b) built the recommended way.)
- [ ] **J.2 (c): the title page's word for a subproject of another
  kind.** A podcast subproject's export now says "A Podcast by …", not
  "A Novella by …"; in a Podcast project its subprojects too, while its
  main manuscript still says "A Novel by …" as F.1 left it (you can set
  any of them on Publish ▸ Publishing). Recommended: keep it; say if a
  Podcast project's main manuscript should say "A Podcast" too.
- [ ] **J.3 (a): the Prose Profile stays the project's.** A novel and a
  podcast in one project share a genre and a tone (the voice is already
  read per format). A genre for each subproject would be one more
  piece. Recommended: try a mixed project first; say if you want it.
- [ ] **J.3 (b): pace, targets and talk-time share are kept per kind,**
  so two podcasts in one project share a pace. Recommended: leave until
  two of one kind need different figures.
- [ ] **J.3 (c): chat sessions are the project's:** a session started
  in one subproject is listed in every other. Recommended: leave.
  (J.3, built 11 Dec, round 172: (a) to (c) left as they are, as
  recommended; the Prose Profile, pace and targets, and chat sessions do
  not change on a switch.)
- [ ] **J.4 (b): a heading has no fold arrow.** Qt draws the arrow only
  for a row with rows inside it, and the members are kept as rows of
  their own so that every row action works as before. A click folds it,
  and its tooltip says so. Recommended: leave it; say if you want an
  arrow drawn.
- [ ] **J.4 (a): subprojects and groups cannot be reordered by hand**
  (rows do not move today either). Recommended: later, if wanted.
- [ ] **J.4b (a): the project's line cannot be reordered** by dragging
  its tabs (the subproject's line can, as the main tabs always could).
  Recommended: leave it; four tabs in a fixed order.
- [ ] **J.4b (b): a click on a line's name does nothing.** It could go
  to World (the project's name) or Write (the subproject's).
  Recommended: leave it; the title card in the chapters list already
  does the first, and the names stay plain labels.
- [ ] **J.5 (a): which subprojects get a plot of their own.** A new one
  starts with its own, empty. One you have today keeps sharing the plot
  it shares, and Plot offers it its own in one line.
  Recommended: your work does not change until you say.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.5 (b): a second copy of each plot** in the subproject's own
  folder, used only if the plots file is lost or damaged. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.6 (a): the offer is one quiet line** on Plot, never a
  box that opens by itself. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.6 (b): an answer asked in a subproject you have since
  dropped.** Built: the box (Add to the open plot · Discard) is about
  the answer's plot changes only; its characters and world entries are
  made as before. With no answer nothing goes into a plot. Recommended:
  keep it so.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.6 (c): a late answer that makes a chapter** still puts it in
  the subproject open when it lands, as before J.6, with its plot beat
  in that subproject's plot. Recommended: leave as built; moving a
  chapter is one Move to ▸ away.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.7 (a): no copy of a linked plot item.** You chose linking and
  not copying, so there is no "Make it mine". Recommended: leave out;
  it would be a small piece if you miss it.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.7 (b): linked items sit in a group of their own** ("From The
  Storm") after the subproject's own, and are drawn more quietly on the
  pyramid. Recommended: you can always see what is yours here.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.7 (c): no chains.** If A links B's plot and B links C's, A
  does not get C's. Recommended: link C directly if wanted.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.8 (a): the timeline is connected by hand.** Nothing is put on
  it unasked. Recommended (you said "this is not required").
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.8 (b): a timeline event made from a plot event is not kept in
  step with it afterwards;** the link joins them. Recommended: the
  timeline is the project's, the plot the subproject's.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.8 (c): the drawn timeline stays one line,** with the
  subproject's name on each event and a filter. A lane for each
  subproject would be one more piece. Recommended: try it first.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.9 (a): Beside is a window, not a third column in Write.**
  There is no room for a third column at 1024 wide. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.9 (b): one Beside window, showing one thing.** Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.10 (a): the model is given summaries the app already holds**
  (the story so far, chapter digests, plans). A subproject with none
  gives only its plot and plans. Recommended: run the book check's read
  on it, not a new kind of read.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.10 (b): the chat first;** drafting, the critique and the Plot
  AI only after J.11's figures. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.12 (a): what is not brought with an added project:** critique
  history and readiness results, ratings, packages, readers' comments,
  the Video Studio, generated pictures, chat sessions. They stay in the
  other project, untouched. Recommended; say which you would miss.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.12 (b): an added project's subprojects go in a group named
  after it.** Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.13 (a): a name both projects have: "Keep mine" unless you
  choose otherwise;** "Keep both" adds the other with the added
  project's name in brackets; story memory, the style sheet and the
  dictionary are not brought. Recommended.
  *17 Dec, you: "I'll take the recommendations."*

**Found while planning, not in the fourteen pieces**

- [ ] **`critique_history.json` and `critique_resume.json` are named by
  folder,** so two projects saved in one folder share them (R.7 moved
  the other files). Recommended: a small piece in R.7's way, after
  phase J.
- [ ] **Dropping a subproject leaves its entries in the side files,**
  unread. Nothing is lost. Recommended: leave.

### Phase T: settings tuned as it writes (asked 11 Dec, round 166)

- [ ] **T (a): on the box, settings can change only between replies.**
  A reply begun for the model was not carried on through the chat route
  (10 Dec). To tune "during generation" on the Qwen model, your server
  needs a way to carry a reply on (a plain completions route through
  the proxy, or its server's own option for continuing the last
  message). T.1 looks for one that is already there and changes nothing
  on the box. Recommended: let T.1 look; if there is none, decide after
  T.3's figures whether adding one is worth it. On this computer the
  settings can change every segment from the start.
  T.1 found (12 Dec): **there is one.** `/v1/completions` through the
  proxy carries a reply on when the app writes the model's own template
  and sends `drop_params: true`; the next piece read 67 of its 68
  prompt tokens from the cache. See T.1 (a) below.
- [ ] **T (b): surprisal in place of entropy on the box.** The box
  gives the probability of each token it wrote but not of the ones it
  did not, so entropy cannot be computed there over a reply. The
  average surprisal of the written tokens estimates it. Recommended:
  use it; exact entropy is used on this computer.
  T.1 found (12 Dec): the box's figures are after the temperature, so
  the surprisal is kept for each temperature apart. And **nothing has to
  stand in for a setting**: `min_p`, `top_p` and `repetition_penalty`
  all act on the box by those names.
- [ ] **T (c): where the one switch is.** A row in the setup each model
  already has ("Settings while it writes: Fixed · Tuned"), not a new
  page. Recommended (rule 2).
- [ ] **T (d): trying something new on a chat reply.** To keep
  learning, the controller sometimes tries one setting one step from
  its choice. Since the chat is the priority, it has to try on chat
  replies too. Recommended: only while **Ask me about replies** is
  ticked, on at most one reply in ten, one step only; with that tick
  off the chat always gets the policy's own choice.
- [ ] **T (g): each task goes from shadow to on by your word,** after
  you have seen its figures, never by itself; and it goes back to
  shadow by itself if it does worse. Recommended.
- [ ] **T (h): Gymnasium is added for development only** (the
  environment, its tests, the training scripts). The app itself does
  not need it, PyTorch or scikit-learn to run. Recommended.
- [ ] **T (i): the order.** Phase T does not depend on phase J. If the
  chat's output is the more pressing, T.1 to T.3 can come first; T.3
  needs the box for several hours, in parts. Recommended: T.1 to T.3,
  then decide from the figures; "Do T.1" starts it.

- [ ] **T (j): the five answers' words:** Good · Flat · Rambling ·
  Repeats itself · Off the point. Four complaints, because they point
  different ways for the settings; "Off the point" is mostly not a
  settings fault and is there so it is not blamed on them.
  Recommended; say if you want other words or fewer.
- [ ] **T (k): "Show another way".** Beside the question, a link that
  answers the same message again with one setting one step away, and
  you keep one. Two replies to one message compared is the most telling
  answer you can give, for one extra reply's wait. Recommended: yes,
  only when you click it. Built switched off until you say.
- [ ] **T (l): how often it asks** (changed 11 Dec): one question a
  day at most, of any kind; the rest gathered for **Look over
  replies**.
  *11 Dec, the writer: "We should avoid in our tuning and collection attempts from inundating users with prompts regarding the quality of output. we could do it in bulk and pick and choose appropriate responses." Built so (T.1b's gate, T.1c's box).*
- [ ] **T (m): the app learns from each answer itself** (one small
  calculation, never during a reply), within a bound from the last
  policy that passed its gate; past the bound it stops and says a
  refit is due. Without this, nothing improves until a script is run.
  Recommended.
- [ ] **T (n): both ticks start unticked** on every installation, so
  nothing changes until you choose. Recommended.

- [ ] **T (o): under an interview answer the chat's question reads
  "Did that sound like {name}?"** in place of "How was this reply?",
  with the same limits (T.6). It is what keeps the measured voice
  honest. Recommended: yes.
  *11 Dec, the writer: "T(o) recommenation works as well." Asked
  seldom, and mostly in Look over replies.*
- [ ] **T (q): where Look over replies opens from** (T.1c).
  *11 Dec, the writer: "Look over replies should open from chat." So:
  a link in the chat panel with the count waiting, and nowhere else.*
  *The same day, on **These were all fine** (one click for the rest,
  at half the worth of a single answer): "the one click at half weight
  is fine."*

*T (e) and T (f) are added by T.3 and T.4, with their figures; T (p) by
T.6.*

### Phase X: the right context (asked 11 Dec, round 167)

- [ ] **X (a): a line in Settings ▸ Task Routing when a model is too
  small for its task** (X.3). Shown only then, under that task.
  Recommended: yes.
  *Built the recommended way in round 178 (X.3); undo by taking out the
  one call line in `settings_dialog.py`. See X.3 (a) below.*
- [ ] **X (b): finding by meaning** (X.7). The search is by words only
  today. A model for it would start Off, and only one on this computer
  or your own server would be offered, so your text stays on your
  machines. It finds an answer that shares no word with its question;
  it holds a model in memory while it runs, and if no model for it is
  on this computer or your server yet, it needs a download that only
  you start. Recommended: build it, Off until you choose.
  *Built the recommended way in round 182 (X.7), Off, but not measured:
  no embedding model is on this computer or the box yet. See X.7 (a).*
- [ ] **X (c): two text links beside each found item** (**Useful**,
  **Not for this**) and one line under them, in the chat's Preview
  (X.5). Shown only with the tick on. Recommended: yes. The world and
  passage screens show nothing of what they send today and get
  nothing here; say if you want that.
  *Built the recommended way in round 180 (X.5).*
- [ ] **X (d): its own tick,** "Tune what the app finds from my use",
  beside phase T's, rather than one tick for both (X.5). Recommended:
  its own: what the model is sent and how the model is set are two
  things to agree to.
  *Built the recommended way in round 180 (X.5): its own tick, under the
  data-collection ticks, since phase T's are not built yet.*
- [ ] **X (e): a new file beside a project,** `<project>.found.json`,
  holding your marks, written only when you mark something (X.5). **To
  answer before X.5 is built.** Recommended: yes; the marks belong to
  the project and travel with it. The other choice is the app's own
  folder, where they would not follow a project to another computer.
  *11 Dec, the writer: "the new file is fine."*
- [ ] **X (f): the Worldbuilding chat uses the model set for
  Worldbuilding** (X.13). Today it uses the General chat's.
  Recommended: yes; with none set, nothing changes.
- [ ] **X (g): the flag judges stay on the Writing model** (X.13).
  They judge, but are measured there, and a setting of their own would
  be one more thing to choose. Recommended: leave them.
- [ ] **X (h): the chat sends the cards of the people and places your
  message names even when a project summary exists** (X.11). Today the
  summary replaces them, and it covers the first ten characters only.
  Recommended: yes.
- [ ] **X (i): the older long-form writer in the chat is kept,** and
  given the house rules (X.12). Recommended: yes.
- [ ] **X (j): each trait on a character's card is also given to the
  model as one line about how it shows in speech,** from a fixed table
  in the app (X.13b). Your own words about how they speak come first
  and are never changed. Recommended: yes. The other choice is to send
  your notes as they are.
  *11 Dec, the writer: "ill take the X (j) recommendation."*

### A.58 (round 168)
- [ ] **A.58 (a): a side question during a note's talk.** While a note
  is being talked through, everything you type goes to the editor, so
  "what is the capital of Scotland?" gets an answer about the note, not
  the chat's. In the rounds of before, a question like that was handed
  to the chat. Recommended: keep it so, since most questions in that talk
  are about the note ("is the pacing really slow here?"), and the plain
  rule that sent them to the chat would send those away too. Say "stop"
  to leave the talk.

### A.59 (round 169)
- [ ] **A.59 (a): which model talks about a passage.** The talk before
  Revise and Suggestions is held by the Critique model, since it is a
  critique; the versions are still written by Writing & rephrasing. So
  with a Writing model and no Critique model, "revise this" writes at
  once with no questions, as before this piece. Recommended: keep it so;
  the other way is for the Writing model to hold the talk when no
  Critique model is set.
- [ ] **A.59 (b): "that's all" during the talk.** "That's all", "done"
  and "never mind" already meant "done with this passage" (A.42), and
  still do: they end the talk and let the passage go, and no versions
  are written. "Write them" or "just do it" writes. Recommended: keep it
  so.

### Y.1 (round 175)

- [ ] **Y.1 (a): ➕ Add custom…'s Browse… picks a file, not a folder.** A
  folder can be typed, and ➕ Add local… still picks folders and zips.
  Recommended: leave it; say if you want a second button for a folder.

### X.1 (round 176)

- [ ] **X.1 (a): the Video Studio is not in the sweep.** Its director,
  slide helper, conversation panel and chapter picker send requests of
  their own (five files). The plan's three areas (drafting, critique,
  chat) do not name them, so they are on the sweep's list of files left
  out, with that reason.
  Recommended: add their builders in a small piece after X.3, so the
  studio's requests get the same budget. The other way is to leave the
  studio out of phase X.
- [ ] **X.1 (b): the audio export's "reformat for speech" never runs.**
  Export Audio's `_format_for_speech` imports
  `src.services.ai_config_service`, which does not exist, so it always
  reads the text as it is. The Read Aloud button's own reformat (when
  "improve read-aloud" is on) does run.
  Recommended: mend the one import in a small fix, together with Read
  Aloud asking for as many tokens as the chapter has characters (X.3's
  budget would size both).

### X.2 (round 177)

- [ ] **X.2 (a): the chat now gets the found context it fetched.** The
  chat fetched about 1,500 tokens of found context (General mode; 1,000
  in the others; more for a larger model). It then kept only the first
  1,500 *characters* (3,000 in Write mode), about a quarter of it, cut
  mid-item. Now that figure is counted in tokens, as the fetch counts
  it, and the cut falls at the end of an item. So up to about four
  times more found context reaches the chat, never more than was
  fetched. Keeping the old amount, counted in tokens, lowered the
  chat's score (0.562 to 0.542); the new way raised it (to 0.590).
  Recommended: keep it. X.4 then gives found context its share of the
  model's room. The other way is to keep the old amount, counted in
  tokens.
- [ ] **X.2 (b): the reference library now answers more.** It finds
  an article that shares any of a question's distinctive words, best
  match first, where before every word had to be in the article. So a
  passage sent to it (Rephrase's and World word's context, passage
  critique) now brings back up to five articles where it brought none.
  They go after your project's own items, only into room that is left,
  and under their own heading. Recommended: keep it. X.4 decides, task
  by task, whether the library is used at all.

### Phase B: a Studio for each subproject (asked 12 Dec, round 177)

Your four answers of 12 Dec are recorded at the top of
[subproject_studios.md](subproject_studios.md) and in README decision
39. These are what they left open. The briefs are written to the
recommendations.

- [ ] **B (a): how I read "move the Video studio into the
  subprojects".** Every subproject, of any kind, can have a Studio of
  its own, and the Studio tab stays in every kind. A subproject you
  have today keeps sharing the one Studio until you say otherwise; a
  subproject made after B.1 has its own from the start. Recommended.
  The other reading (the Studio only inside Video series subprojects)
  would take it away from a novella, which you asked to allow.
- [ ] **B (b): every card stays in the project file.** The new file
  says only which Studio a card is in. So an older version of the app
  shows every card, and losing the new file loses no work. The other
  way (each Studio's cards in a file of its own, as phase J plans for
  plots) would hide a subproject's cards from an older version.
  Recommended: in the project file.
- [ ] **B (c): the order of work.** B.1 to B.8 can be built now, before
  or after J.5; B.9 and B.10 wait for J.7 and J.10. Recommended: start
  with "Do B.1" whenever you like, and do B.2 straight after it.
- [ ] **B (d): adding a project as a subproject (J.12) still does not
  bring its Studio.** Its clips would have to be copied between
  folders. Recommended: leave it; say if you want it as a piece.
- [ ] **B (e): Visuals stays on the project's line.** Generated
  pictures are the project's, as characters are. Recommended.
- [ ] **B (f): the Studio's requests stay outside phase X's sweep**
  (X.1 lists them as left for later). B.9 fits its own block to the
  model. Recommended: a piece for the Studio's requests after phase X,
  if you want one.
- [ ] **B.1 (a): a new subproject starts with an empty Studio of its
  own.** Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.1 (b): character references and video editor sessions stay
  the project's,** the same in every Studio. A Studio's style, default
  length and grid are its own. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.1 (c): a second copy of each Studio's entry** (which cards,
  its look; never the cards) in the subproject's own folder, used if
  the new file cannot be read. Recommended.
  *B.1 (a) to (c) built in B.1 (round 213), the recommended way. The
  copy is also used when `studios.json` is missing (the brief's step 6),
  and the writer is told which subprojects it came from.*
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.1 (d): in an older version of the app, cards of two Studios
  can sit on one square of the board,** since each Studio has its own
  grid. Arrange there spreads them out; nothing is lost. Recommended:
  leave it.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.1 (e): a Studio's look includes the backend last picked.** An
  own Studio keeps every setting of the Studio that is not a list: the
  style and its description, the default length, the grid, the
  refinement switch, the part last worked on, and the backend last
  picked (the design file left the backend out, as the app's). Keeping
  it means nothing a Studio holds goes unsaved; the backends and their
  set-up stay in Settings. Recommended: keep it as built.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.1 (f): a subproject made since J.5 but before B.1 shares the
  Studio.** Only subprojects made from B.1 on start with a Studio of
  their own; any you made before (including with ＋ New subproject…
  during phase J) keep sharing, and B.3's "Give it a Studio of its
  own…" is the way to give one. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.1 (g): a project added as a subproject (J.12) now writes
  `studios.json`,** since each added subproject is new and so has an
  own, empty Studio (its cards are still not brought, B (d)). Undo of
  the add takes that file back to what it was. Recommended: keep it.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.1 (h): a byte-for-byte test can fail on a busy machine.**
  `test_phase_j_sweep.py` compares the file names in two folders saved
  by the older and the new code, and a chapter backup's name holds the
  second of its save; in round 213's full run the two saves fell in
  different seconds and it failed once (passed alone, twice).
  Recommended: in the sweep (B.11 or a small fix), compare backup files
  by their text, not their names.
  *17 Dec, you: "I'll take the recommendations." Already built in B.2: the test compares chapter backups by their text.*
- [ ] **B.2 (a): the part you were last working on is kept across a
  switch.** Today it is forgotten when you open another subproject.
  Recommended: mend it.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.3 (a): one quiet line gives an older subproject a Studio of
  its own** ("The Fall shares The Storm's Studio. Give it a Studio of
  its own…"), as phase J plans for a plot. Recommended. Say if only
  new subprojects and the video series should have their own.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.3 (b): a tab order you dragged wins** over the series'
  order. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.3 (c): no control to make a Studio share again,** only the
  Undo. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.4 (a): another subproject's text is read-only inside the
  Studio's editors,** with "Open in The Storm". Text is changed in its
  own subproject. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.5 (a): the new series' videos are in reading order,** the
  first subproject's chapters first, then each other's. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.5 (b): two chapters with one title** get their subproject's
  name after the video's title. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.5 (c): Undo is refused once a new video has a script,** so
  nothing you typed is taken away. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.6 (a): "Not now" hides the offer for that project,** and
  More ▾ keeps "Make a video series from these cards…". Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.6 (b): one quiet line at a time** in a Studio: the offer
  first, B.3's line after it is taken or hidden. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.7 (a): a copy shares its files until you change it,** then
  that one file is copied. Copying every file at once would double the
  Studio's size on disk. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.7 (b): decks are not copied** with cards. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.8 (a): linked cards show in the strip and the side panel,
  not on the Board's grid.** Their places on a grid are their owner's.
  Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.8 (b): a linked card cannot be placed in this Studio's own
  running order;** it can be used in a deck. To reorder it, copy it.
  Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.8 (c): "Show beside" for a linked card is not built.** J.9's
  window shows a part or a plot. Recommended: leave it.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.9 (a): no second set of ticks.** What the Studio's models
  read from other subprojects is what Reads from ▸ (J.10) has ticked,
  with the subprojects this Studio takes cards or text from ticked by
  default. Recommended.
  *17 Dec, you: "I'll take the recommendations."*

### X.3 (round 178)

- [ ] **X.3 (a): no line under a row left on (default), or under Every
  task.** The line under a Task Routing row speaks of the model chosen
  on that row. A row on (default) uses another row's model, and Every
  task is not one task. Recommended: leave it so; a small model chosen
  for Every task shows nothing until a row of its own is set. The other
  way is to judge each (default) row by the model it falls back to,
  which could put a line under most rows at once.
- [ ] **X.3 (b): a model whose context is not known is now sized by the
  careful figure** in the readings that shrink to fit (the digest,
  tension by scene, the story read, the reader's eye, relationships,
  the editorial letter's outline, the Tests tab's readings). That figure is 8,192,
  16,384 or 32,768 tokens by the model's prompt size. Before, such a
  model was sent the whole text and the server cut it, unseen. So a long
  chapter may now be read in part, and the result says so. Recommended:
  keep it; to send more, give the model its context in Settings ▸
  Models. The other way is to keep sending such a model everything.
- [ ] **X.3 (c): a critique report now asks for about twice the reply**
  (1,720 tokens for "under 700 words" by the careful count, about 1,270
  with a model on this computer whose tokenizer is loaded; it was 900).
  On a slow model a report can take up to twice as long, but its last
  section, the revision pass, is no longer the part cut. Recommended:
  keep it.

### X.4 (round 179)

- [ ] **X.4 (a): found context does not grow on a large model.** Each
  search's amount is today's figure, held down to a quarter of the
  room when the model is small. It is never raised above today's
  figure on a large model. A floor of a twentieth of the room would
  have given World word about 5,850 tokens on a 131,072-token model,
  four times today's 1,500. Recommended: keep today's amounts until
  X.8 learns each task's share from your marks. The other way is a
  floor that grows with the window.
- [ ] **X.4 (b): the critique reports now read earlier chapters.** Their
  search asked for "chapter", a kind nothing carried, so it found no
  chapter text. It now finds passages from earlier chapters, never the
  report's own chapter and never a later one. Recommended: keep it. The
  other way is to drop chapter text from the reports' search.
- [ ] **X.4 (c): the chapter planner's search no longer asks for
  "theme" and "tension".** Nothing carried either name (the themes are
  "themes"; tensions are not in the index), so nothing is lost.
  Recommended: leave it; indexing tensions is a later piece's.

### X.5 (round 180)

- [ ] **X.5 (a): where the tick is.** It is in the CreativeOS settings
  (the window the launcher opens) ▸ Data Collection, under the five
  data-collection ticks, as the brief placed it. The main Settings
  window's Training tab has no copy. Recommended: keep it there, and move
  it beside phase T's ticks when T.1b builds them.
- [ ] **X.5 (b): Useful is kept only in the app's note,** not in
  `<project>.found.json`, whose layout (Not for this, Something missing)
  the brief set. Useful changes nothing in a project; it is evidence for
  X.8's learning. Recommended: keep it so.
- [ ] **X.5 (c): the 🔍 tab keeps its old text below the rows,** under
  "What your message now would be given", so the preview of what the
  message being typed would be given is not lost when the tick is on.
  Recommended: keep it.
- [ ] **X.5 (d): a project never saved keeps its marks only until the
  app closes** (there is nowhere beside it to keep them). Recommended:
  keep it.
- [ ] **X.5 (e): the app's note grows by about 1 KB a reply** while the
  tick is on, and is never trimmed. **Delete what was learned…** empties
  it. Recommended: keep it until X.8 shows how much it needs.
- [ ] **X.5 (f): in Plot mode the reply's record is the chat's found
  context only;** the Plot chat's own four searches cannot be marked.
  Recommended: join them when X.11 fits the chat.

### X.6 (round 181)

- [ ] **X.6 (a): the new scoring is on.** Its gate passed by a wide
  margin: the score rose 0.167 (0.03 was needed), and no task fell.
  The app now finds things by word stems, other names, a name's weight,
  each task's kinds and variety. Recommended: keep it on, and say if
  something you used to be given no longer comes up. To go back, one
  line: `ON = False` in `src/ai/retrieval/rank.py` gives today's order
  exactly.
- [ ] **X.6 (b): names weigh heavily.** An item named by a name in the
  question or passage scores high whatever else it says. So a passage
  that names three characters is given their cards first. A critique
  report for a chapter that names eight characters is given their cards
  rather than chapter plans. Recommended: keep it; X.8 can lower the
  weight from your *Not for this* marks if it is too much.

### X.7 (round 182)

- [ ] **X.7 (a): an embedding model, to finish finding by meaning.**
  Nothing can measure it today: the box's proxy has no embedding model
  (its three models answer "Not Found" for embeddings) and this
  computer has none. Either add one to the box (one LiteLLM entry with
  `mode: embedding`, for example `bge-m3` or `Qwen3-Embedding-0.6B`, if
  the box's server can run it), or download a small one to this
  computer yourself (for example `BAAI/bge-small-en-v1.5`, about
  130 MB, or `sentence-transformers/all-MiniLM-L6-v2`, about 90 MB).
  Recommended: the box, so this computer's memory stays free for the
  writing model; then a session runs the measure alone and switches it
  on only if the score rises by 0.03 with no task falling by more than
  0.02. Until then nothing changes for you.
  *15 Dec, the writer: "downloaded BAAI/bge-small-en-v1.5." It is on
  this computer (392 MB in the Hugging Face cache) and the app's search
  by meaning lists it. Not measured yet: X.7b's first step runs the
  measure.*
- [ ] **X.7 (b): the Search by meaning row is hidden until the gate
  passes.** The brief says the row is shown only if the test set says
  meaning helps, or if you ask for it. Recommended: keep it hidden until
  then. To show it now (to choose a model before it is measured), one
  line: `SHOW_ROW = True` in `src/ai/retrieval/meaning.py`.
  *15 Dec, the writer: "same as with local models we should allow it
  to be chosen and installed via settings and local models." So the row
  is to be shown always, and a model installed from the app: planned as
  X.7b (README decision 40).*
- [ ] **X.7 (c): no Delete button for the vectors kept.** They are
  deleted when you set the row back to Off or choose another model, and
  they hold no text (only numbers, by a hash of each item's text, in
  `~/.creativeos/meaning/`). Recommended: no button; say if you want
  one beside **Delete what was learned…**.

### X.8 (round 183)

- [ ] **X.8 (f): two "no Qt" tests fail since the 12 Dec settings fix**
  (not this piece). `src/__init__.py` applies the scratch settings in any
  process that has `WRITINGAID_SCRATCH_SETTINGS` set, and that imports
  PyQt6, so test_editor_flags.py's test_no_qt_and_any_thread and
  test_checkers_standalone.py's plain-script test, whose child processes
  must load no Qt, now fail. Recommended: apply the redirect only when
  PyQt6 is imported anyway (for example, patch `QSettings` from a light
  import hook, or have those two tests drop the variable from their
  child's environment), in a small mend of its own.
  *Mended 12 Dec, after round 183, the first way:
  `scratch_settings.from_env` now waits for `PyQt6.QtCore` to be
  imported (an import hook) and never imports Qt itself. A new test,
  `test_importing_src_alone_loads_no_qt`, checks it, and the two tests
  pass again. Nothing for you to decide.*

- [ ] **X.8 (a): your marks act at once even with the tick off.** A
  project's *Not for this* and *Something missing* marks (in
  `<project>.found.json`) shape that project's searches whether or not
  the tick is on, as the brief says ("the writer said it about this
  project"); only the learning (levels 2 and 3) needs the tick.
  Recommended: keep it so; Put back, or deleting the file, undoes them.
- [ ] **X.8 (b): how much is found also turns neighbours on or off.**
  The brief says level 3 moves "whether neighbours are followed" but not
  when. Built: a task narrowed to 0.7 of its room or less stops following
  the knowledge graph's neighbours; one widened to 1.3 or more follows
  them (one hop), even the chat, which does not today. Only when Tuned.
  Recommended: keep it; the other way is to leave neighbours as built.
- [ ] **X.8 (c): the check scores an unmarked item at half a Useful.**
  On the held-out replies, Useful counts 2, named by the reply 1,
  unmarked 0.5, Not for this 0. Recommended: keep it; it is only the
  check's yardstick, and the test set must not fall either way.
- [ ] **X.8 (d): on a made-up writer who agrees with the test set, the
  check allows Tuned, but only just** (the interval's low end a little
  above 0) while the test set rises. Recommended: keep the brief's
  thresholds (100 marks, the low end above 0); expect to need a few
  hundred real marks before Tuned can be chosen.
- [ ] **X.8 (e): "Put back" undoes the learning only for a mark made
  this session.** The app's note keeps no item's identity, so a mark
  made in an earlier session stays in what was learned (level 2) after
  Put back; the project's mark itself is removed. Recommended: keep it;
  **Delete what was learned…** starts the learning afresh.

### X.9 (round 184)

- [ ] **X.9 (a): *passage: suggest* is left to X.10.** Its six failures
  (refused on a model set to Large with 8,192 tokens) stay in the sweep's
  list: its request is the passage critique's, which X.10 fits (its item
  6). Fitting it here would have changed the critique's own request
  before X.10. Recommended: leave it to X.10, which now says so.
- [ ] **X.9 (b): the Rephrase window is still refused on a 4,096-token
  model.** Its prompt, with the scene around the passage and what was
  found, is about 4,100 tokens; the window says plainly it is too long
  and names Settings ▸ Task Routing. Fitting the prompt itself means
  building it as parts inside `rephrasing_agent.py`, a file over 3,000
  lines where a piece adds call lines only. Recommended: do it with X.12
  (which reworks the drafting prompts' words), moving the prompt into a
  small module of its own.
- [ ] **X.9 (c): some replies asked for are a little longer than
  before**, even on a roomy model, where a task's need is larger than the
  old figure: the talks 700 → 771 tokens, a passage's three rephrasings
  2,148 → 2,209, revise notes 1,600 → 2,200 for a long report, the
  Rephrase window 800 → 2,541 for four options of a 220-word passage.
  The text sent is the same. Recommended: keep it; a reply asked for is a
  ceiling, and the old figures cut long answers.
- [ ] **X.9 (d): read aloud now prepares a long chapter in pieces even on
  a roomy model**, when the chapter's reply is longer than the model's
  longest reply; before, the reply was cut and the rest of the chapter was
  never read aloud. Recommended: keep it.

### X.10 (round 185)

- [ ] **X.10 (a): 21 tasks read more on a roomy model too.** The ten
  Critique reports, the six Analyze reports, the promise check, Open
  promises, overly descriptive (chapter), the recap and continuity now
  send the whole chapter (or part, or every sentence) where before they
  sent a fixed first stretch. On a large model a report now costs more
  tokens (about 21,000 for a 12,000-word chapter, was about 5,000), and
  Claims sends up to 12 requests where it sent one. Recommended: keep it:
  the brief asks for the whole chapter when the room allows, and the old
  stretch missed every chapter's end.
- [ ] **X.10 (b): Open promises does not use the chapters' outlines.**
  The brief says "by its outline or digest where one exists"; but the
  answer quotes the part's exact words, which an outline does not hold,
  so each part is sent whole or by its opening and close instead.
  Recommended: keep it so.
- [ ] **X.10 (c): the scene tension chart does not show what was read.**
  A rating made from part of a chapter keeps the sentence (`read`) with
  the rating, but the chart (Outline) has no place for words. Recommended:
  show it in the chart's tooltip in a later piece (X.14's sweep), not
  here: it would add text to a screen.
- [ ] **X.10 (d): the Character and Worldbuilding reports on a cloud model
  are not asked one character at a time.** The brief offers that when the
  reply is not enough; built that way, the sweep found the prompt lost the
  instructions it checks for. Instead the reply is sized by the number of
  characters, a cut report is carried on, and the repair pass recovers the
  tags. Recommended: keep it.
- [ ] **X.10 (e): Who knows what is not moved to `fit_numbered`, and the
  emotional arc keeps each scene's opening and close instead.** Who knows
  what passes every size already; `fit_numbered` drops whole scenes from
  the middle, and the arc needs a beat in every scene. Recommended: keep
  it.

### X.11 (round 186)

- [ ] **X.11 (a): the chat sends the cards of the people and places
  your message names beside a project summary** (X (h), built the
  recommended way). On a roomy model General chat's request is longer by
  those cards. Recommended: keep it.
- [ ] **X.11 (b): a model set to Large on a small window is given the
  shorter instructions.** When Large's instructions would take more than
  60% of the window (about 9,200 tokens for General chat, plus 2,600 for
  the actions), the next shorter wording is used and the chat says so
  once. Without it, the chat on an 8,192 model could not be sent at all.
  Recommended: keep it.
- [ ] **X.11 (c): a small model is given the project actions only when
  your message asks to add, keep or change something,** as it already
  was for the create tags (A.9). On 8,192 tokens the actions' 2,600
  tokens left no room for the chapter. A plain question to a small model
  can no longer end in an offered change. Recommended: keep it.
- [ ] **X.11 (d): Write mode's reply is what your words need, not 6,000
  tokens.** On a roomy model a passage with no length named asks for
  about 3,300 tokens (1,000 words), where it asked for 6,000; your own
  setting, set higher, still raises it. Recommended: keep it (the
  brief's B8); if passages come back shorter than you like, set the
  reply in Settings ▸ AI.
- [ ] **X.11 (e): no copies of the requests were stored before the
  piece**, as the brief asked; each new file's `OLD_WAY` switch stood for
  the old way. A change made outside those switches (the research
  brief's assembly, the planner's call lines) is checked by the sweep,
  not by a stored copy. Recommended: accept it.
- [ ] **X.11 (f): Plot mode's own search now joins the reply's record**
  (X.5 (f)), so its finds can be marked too. Nothing sent changes.
  Recommended: keep it.
- [ ] **X.11 (g): `agent_suite.py` and `worldbuilding_agent.py` are
  unreachable** (confirmed: the app never builds an `AgentSuite`). Left
  in place (rule 11). Recommended: leave them until a clean-up piece.
- [ ] **X.11 (h): in Nocturne the chat panel's "📌 Remember" is cut at
  1440×900 and 150%** (76 px for a 91 px label). It was so before this
  piece (a harness run earlier on 12 Dec shows it); this piece changes
  no screen. Recommended: give the button the width its words need in
  the next design piece (rule: shorter words before wrapping).

### X.12 (round 187)

- [ ] **X.12 (a): the older long-form writer in the chat is kept and
  given the house rules** (X (i), built the recommended way), with the
  short lookup instructions for a small or mid model. Its names were
  kept 3 of 3 times on the box (2 of 3 before). Recommended: yes.
- [ ] **X.12 (b): reshape keeps its own line, without the house rules.**
  With them it read 11 of 12 replies right in two runs of three (12 of
  12 every time before) and twice read a wish ("Riach should smell of
  brandy") as a change to the beat. Recommended: leave it so.
- [ ] **X.12 (c): two lower readings were kept as the model's
  sampling, not as falls.** One beat in three beat-by-beat runs was cut
  at its reply's end; the control run with today's prompts wrote beats
  as long and was further off its length. The drafting session kept 3
  ideas of 4 in two runs, on requests that are the same as before. By
  the brief's strict rule these "fall"; the evidence says noise.
  Recommended: keep the changes; if you see a beat end mid-sentence,
  turn `format_last` off in `src/ai/prompt_mends.py` (`OFF`).
- [ ] **X.12 (d): a podcast's or video series' beat is asked for as a
  script** (speakers' labels; for video, the cues); an article's or an
  editorial's as an article. A Novel's is unchanged. Recommended: keep
  it.
- [ ] **X.12 (e): the Rephrase window on a 4,096-token model is still
  refused** with its plain sentence (X.9 (b)). Moving its prompt into
  parts in a small module was not done in this piece, which changed
  words, not sizes. Recommended: do it in X.14's sweep or a small piece
  of its own.
- [ ] **X.12 (f): only the mid wording was measured** (the box is read
  as mid); the large wording of the same changes, and Gemma 4, were not
  run. Recommended: accept it; X.14 can run Gemma 4 once.

### X.13 (round 188)

- [ ] **X (f): the Worldbuilding chat uses the model set for
  Worldbuilding** (built the recommended way). With none set, it uses
  the General chat's model, as before. Recommended: yes.
- [ ] **X (g): the flag judges keep running on the Writing model.**
  Nothing was changed. Recommended: leave it so; they are measured
  there, and another setting would be one more thing to choose.
- [ ] **X.13 (a): the judges' new answer line was put back.** It was
  not a fall by the brief's rule, but the style judge's verdicts were
  lower in five rounds of six (49 of 71 right on average against 53),
  and the box never copied the old example line, so nothing was gained.
  Recommended: leave it put back; try it again on Gemma 4 or a smaller
  model, where copying the example is likelier (remove `judge_example`
  from `OFF` in `src/ai/prompt_mends.py`).
- [ ] **X.13 (b): story check stays one request on a small model.** Asked
  apart, it caught the same but made false findings (1 and 2 in three
  runs, none before). Recommended: leave it put back.
- [ ] **X.13 (c): a name in capitals keeps its words.** In a podcast,
  "the CURRENT CHAPTER CONTENT block" still says CHAPTER, because the
  block is named that way; quoted keys the app reads ("chapter" as a
  scope) stay too. Renaming the blocks themselves would change the
  Novel's prompts. Recommended: leave them.
- [ ] **X.13 (d): the Plot tab's Preview shows the full prompt**, while
  a small model is sent the short one. Recommended: leave it (the
  Preview is a call line in `plot_manager.py`, a file over 3,000
  lines); X.14 can show the one that is sent.
- [ ] **X.13 (e): only a small model's chat and a mid model's checks
  were measured**, both on the box; Gemma 4 was not run. Recommended:
  accept it; X.14 can run Gemma 4 once.

### X.13b (round 189)

- [ ] **X.13b (a): the Tests tab's "three lines in their voice" on the
  voice block was put back.** The lines were no nearer their character
  (nearest 1.0, 0.92, 0.79 before; 1.0, 0.88, 0.96 after), but the share
  copied from their own lines fell from 0.16–0.21 to 0.02–0.07. The
  brief keeps a change only if nearness rises. Recommended: turn it on
  (remove `voice_tests` from `OFF` in `src/ai/prompt_mends.py`): the same
  nearness with a third of the copying is a better test of a voice.
- [ ] **X.13b (b): the passage critique's speech part still shows each
  speaker's last three lines in the whole book**, so a passage in an
  early chapter is shown lines from later ones. The mend (lines from
  before the passage, nearest it) was measured inside the noise (nearest
  0.89, 0.78, 1.0 → 1.0, 1.0, 1.0) and put back. Recommended: turn it on
  for the leak alone (`voice_critique`), as was done for the interview.
- [ ] **X.13b (c): drafting's lines by speaker now come from the right
  speaker** (`speech_names`): before, a scene's people were matched
  against only their two names, so one could be shown another's line.
  Kept as a fault mended; measured inside the noise, not as a rise.
  Recommended: keep it.
- [ ] **X.13b (d): a question's own words count in choosing the lines
  near it**, so "Tell me about…" can bring "Tell no one." first. Seen
  after the runs; left as measured. Recommended: leave it for T.6 or a
  later measure, with the question's filler words left out.
- [ ] **X.13b (e): only the box was run**, read as mid; the short form a
  small model gets (four lines, your "speaks:" words, two instructions)
  is tested for size only. Recommended: accept it; X.14 or T.6 can run
  Gemma 4 once.

### T.1 (round 190)

- [ ] **T.1 (a): use the box's carry-on route for settings that change
  within a reply.** It needs the app to write the Qwen model's template
  itself (ChatML, with an empty thinking block) instead of the chat
  route; the reply so far is read again from the server's cache, so
  each piece costs little. Recommended: T.2 builds it into its box
  engine for the box's Qwen models only; T.3 and T.5 stay one choice a
  reply (the chat first), and T.4 may then use the box as well as
  Gemma 4.
- [ ] **T.1 (b): a seed does not repeat a reply on the box** (its
  speculative drafting, most likely). So T.3's comparison has to rely
  on many replies to the same prompts, not on the same seed. Turning
  the drafting off on the server would make seeds repeat but slow it.
  Recommended: leave the server as it is and compare by draws.
- [ ] **T.1 (c): only the chat's reply is captured.** A beat, a
  rephrasing and a revision are not, because where they are written the
  app does not yet know the project, and a private project must never
  be logged. Recommended: T.5 adds them, passing the project through.
- [ ] **T.1 (d): `critic` and `fast` shared one cache on the box**, so
  they may be one model behind the proxy. Recommended: T.3 checks that
  first, and if so explores the chat once instead of twice (half the
  hours).

### T.1b (round 191)

- [ ] **T.1b (a): two buttons called "Delete what was learned…"** now
  sit one above the other in Settings ▸ Data Collection: T.1b's (the
  model's settings) and X.5's (what the app finds). Their tooltips say
  which is which. Recommended: give each its subject, "Delete what was
  learned about settings…" and "Delete what was learned about finding…",
  in a small later step; left as the briefs named them for now.
- [ ] **T.1b (b): "the general chat" is read as every chat mode but
  Write mode** (Chapter focus included), as A.38's line under a reply
  is. Drafting and revising sessions never reach it (they have their
  own links). Recommended.
- [ ] **T.1b (c): until T.5 says which replies teach most, a reply that
  passes every limit gets the question one time in four** (`CHANCE`
  0.25), so with one a day at most you will see it on some days, not
  every day. Recommended.
- [ ] **T.1b (d): an unanswered question counts towards the thirty-day
  pause when you send the next message** (the line goes then). Three
  in a row unanswered or Not now pause it. Recommended.

### T.1c (round 192)

- [ ] **T.1c (a): three of one task at most, but topped up.** Look over
  replies holds each task (the chat's mode: General, Plot, Chapter
  focus…) to three cards only while replies of another task wait.
  When only one task waits, as when you use only the General chat, it
  still shows ten, not three. Recommended: keep it so. The rule's aim,
  variety, cannot be met when only one kind waits.
- [ ] **T.1c (b): These were all fine marks the cards and leaves the box
  open.** You can take a slip back card by card, then press Done. That
  is two clicks, not one. Recommended: keep it so. The alternative is
  to close the box on the same click.
- [ ] **T.1c (c): closing the box (or Escape) counts as Done.** Answers
  given are kept and every card shown leaves the list. Recommended.
- [ ] **T.1c (d): a reply asked about under itself ("How was this
  reply?") is not also put on the list**, so one reply is never asked
  about twice. Recommended.

### T.2 (round 193)

- [ ] **T.2 (a): what the chat's quiet signals are worth.** None was
  set before. Built with: put in the chapter +0.5, **Go on** +0.2;
  the same message asked again, "again" or "no" −0.3 each; "shorter"
  or "longer" −0.2 each. An answer to "How was this reply?" stays
  worth more (Good +1, a complaint −0.5). Recommended: keep these until
  T.3 can see how often each signal agrees with your answers, and let
  T.3 report it.
- [ ] **T.2 (b): only `fast` and `critic` are carried on in pieces on
  the box** (T.1 found both are Qwen and share a cache), and any model
  whose name says Qwen. `coder` is written one reply at a time until it
  is known to be a Qwen model. Recommended: keep it so; T.3 checks
  `coder` when it checks whether `critic` and `fast` are one model.
- [ ] **T.2 (c): the shield acts at once.** When a reply starts to loop
  it raises the temperature and the repetition penalty one level even
  if one of them moved in the piece before (the controller itself must
  wait a piece). No setting ever moves more than one level a piece.
  And a setting that turns back counts as a reversal only within two
  pieces, as the design says, so a controller that flips a setting
  every piece pays for each move but not for reversals (it still
  scored below holding in the test). Recommended: keep both as built.

### T.2b (round 194)

- [ ] **T.2b (a): the temperature's pairings are learned per kind of
  task.** The brief had the temperature paired with each other setting
  once, shared by every kind of task (about 140 numbers a choice). On
  the stand-in model that left the model too sure of itself: its range
  held 80% of the time against the 85% to 99% asked for, and less as
  data grew. Learning the pairings per kind of task (356 numbers) made
  it hold 92 to 94% and chose better (the forest +0.15 against +0.08 to
  +0.10). It needs a little more data before it moves from today's
  settings. Recommended: keep it; T.3's comparison with trees checks it
  on real replies.
- [ ] **T.2b (b): your answers count for a kind of task once there are
  20 of them.** Before that, the choice rests on the rules' checks
  alone. Counted from the first answer, the model's doubt about your
  taste would hold every reply at today's settings until hundreds of
  answers came in. Recommended: 20, as for the checks' own minimum.

### T.3 (round 195)

- [ ] **T (e) 1: go on to T.5, and then T.4?** The chat on the box beat
  today's settings by the rules, offline and live (+0.046 [+0.025,
  +0.066]: fewer stock phrases, lengths nearer what was asked, no check
  worse, 13% slower). Nothing else did. But the rules see little in a
  chat reply (81% pass every check), so whether the chat's replies read
  better is yours to say, and only shadow can ask you. Recommended: **go
  on to T.5 for the chat only** (the box's `fast` and `critic`, and Gemma
  4's chat in shadow), keep it in shadow until your answers say it
  helps, and leave the other five kinds at today's settings. T.4 (moving
  settings within a reply) after T.5, on this computer first, as
  planned; nothing here says it will gain more.
- [ ] **T (e) 2: the offline gate reads a sharper estimate than the
  brief named.** With 320 combinations each tried 1 time in 320, the
  three estimates the brief named (IPS, WIS, plain DR) leave a range so
  wide (about ±0.5) that nothing could ever pass. Because the exploring
  picks each of the four settings on its own, a standard estimator for
  that case applies (the pseudo-inverse, with T.2b's model as its
  correction: DR-PI), with ranges about a tenth as wide. Its weakness:
  where the settings act together it runs high (0.045 on the stand-in),
  and two kinds passed it and failed live. All five are reported.
  Recommended: keep DR-PI as the offline gate, and the live A/B as the
  real one, as built.
- [ ] **T (e) 3: a gain that trades one check for another is refused.**
  The beat wrote in your voice more often and used fewer barred words,
  but kept to its plan less, so it stays at today's settings.
  Recommended: keep the rule (a missed plan is what you would notice).
- [ ] **T (e) 4: three sets of prompts, not two.** The brief asked both
  that held-out prompts are never explored and that the offline figures
  are on held-out prompts. Both cannot hold for one set, so each kind's
  prompts are split three ways: learned from, explored but only judged
  on, and never explored (the live A/B's). Recommended: keep it.
- [ ] **T (e) 5: the runs stay on this computer.** The logs and the
  invented replies (124 MB, `runs/sampling/`) are in `.gitignore`; the
  figures are in `tier_runs/` and `sampling_runs.md`. T.4 and T.5 can
  replay them from here. Recommended: keep them out of git.

### T.5 (round 196)

- [ ] **T.5 (a): the box's chat is out of the policy's range.** T.3
  learned from chat replies of 450 to 750 tokens; the app's chat on the
  box asks for up to 2,000, about seven spreads further than anything it
  saw, so the controller keeps today's settings there ("out of range"),
  in shadow and even when turned on. Gemma 4's chat (1,024) is in range.
  Recommended: a short exploration on the box at the app's own lengths
  (about an hour, invented prompts), then `scripts/sampling_refit.py
  refit chat-fast` and `ship`; until then the box's chat stays at
  today's settings.
- [ ] **T.5 (b): a kept or copied reply counts half an answer** in what
  the app learns (an answer counts whole). The monitor that sends a kind
  back to shadow uses only your answers and the checks. Recommended:
  keep it.
- [ ] **T.5 (c): a private project is never tuned.** It gets today's
  settings, as nothing about it is logged. Recommended: keep it.
- [ ] **T.5 (d): turning on again after a send-back.** The brief says
  "turned on again only after a refit"; built: the row shows "sent back
  <date>" and still offers Turn on. Recommended: keep it, since you
  decide; say if you want it blocked until a refit.
- [ ] **T.5 (e): speed is not in the monitor.** T.3's chat policy is
  13% slower on the box (inside the 25% allowance); the monitor looks
  at the checks and your answers only. Recommended: leave it out
  until the box's chat is in range (T.5 (a)), then add a speed line.
- [ ] **T.5 (f): the starting policy ships with the app**, in
  `src/ai/sampling/policies/`, and is never copied to your settings
  folder; what the app learns is saved beside the log and *Delete what
  was learned…* removes it. Recommended: keep it.
- [ ] **T.5 (g): the per-model choice is kept in the model's limits
  entry** (`sampling`, `sampling_on`, `sampling_back`), the same place
  as its context and tier, for the box's models and this computer's
  alike; nothing is written for a model you never touch.
  Recommended: keep it.
- [ ] **T.5 (h): the question under a reply also comes for the quarter
  of replies the policy is least sure of** (still through the one gate,
  one a day at most). Recommended: keep it.
- [ ] **T.5 (i): "Show another way" stays off** until T (k) is
  answered. Recommended: answer T (k).
- [ ] **T (f): what moving settings while it writes added** (T.4). On
  the box's chat, nothing: −0.007 [−0.019, +0.002] against T.3's choice
  held for the reply, judged offline on 773 replies it had not learned
  from; the gate asks for better than holding beyond doubt, so there
  was no live test. Gemma 4 was not tried by segment (it was Sunday;
  hours of this computer's model), nor the other five kinds.
  Recommended: **keep choosing once a reply**, and leave Gemma 4 and the
  other kinds untried by segment unless your answers in shadow show
  replies going stale part-way. The code stays, switched on by nothing.

  *Answered 13 Dec: keep the whole-reply choice, since moving settings
  part-way did not pay off. Settings are chosen once a reply; the
  per-segment code stays switched off, and T.4's run data in
  `runs/sampling/seg-chat-fast/` is kept.*
- [ ] **T (p): whether the voice goal beat today's settings, and
  whether to turn it on** (T.6). It did not, anywhere it was tried
  (offline, policy − today):
  - interview answers on the box, +0.000 [+0.000, +0.000];
  - interview answers on Gemma 4, +0.000 [+0.000, +0.000];
  - writing in your voice on the box, +0.000 [−0.013, +0.013].

  The interview's voice barely moves with the settings. Writing in your
  voice does move: a cooler temperature and a repetition penalty of
  1.10 came nearer the writer's voice, but on 270 beats, too few to
  pass. Recommended: **nothing turned on**. The interview question and
  Look over replies gather your answers while tuning is ticked. If you
  want writing in your voice settled, let a session run its remaining
  630 beats on the box (about 8 more hours, one at a time, invented
  writers) and judge it again. Otherwise leave it.
- [ ] **T (s): the interview in Write's own side panel is too tall for
  1024 × 600** (found by T.6's harness screen, there before T.6). In
  Interview mode the side panel needs 635 px high. With a two-word name
  ("Mara Venn") the row 🎤 name ▾ · At the end of · the point ·
  Model · Change… wraps to three lines at its narrowest (300 px), 7 px
  too tall even beside Write ▸ Tests. Recommended: a small piece that
  shows the first name on the 🎤 button when the row is narrow (the
  full name in its tooltip) and lets the panel's lower buttons
  shorten, as the narrow-rows rule says. T.6 drew its screen on C.2's
  sample ("Mara") and changed nothing there.
- [ ] **T (t): the voice families have a features set of their own**
  (T.6, different from the brief). The brief asked for a new
  `FEATURES_VERSION`. That would have made every logged line and both
  shipped chat policies unreadable, back to Fixed until refitted. So
  the two voice families have their own (`voice_features.py`); the
  chat's are unchanged and still load. Recommended: keep it.

### X.14 (round 199)

- [ ] **X.14 (a): keep the old ways as switches?** `retrieval.OLD_WAY`,
  `rank.ON` and `tune.BYPASS` are now marked "for comparison only". The
  measure uses them to show what each part of phase X added: 0.539 under
  the old way, 0.635 with the scoring off, 0.802 now. Under either
  switch the app still works. Of the 39 test files that touch the
  search, only 2 tests fail under each, and those test the new way
  itself. Recommended: **keep them**, off as now. They cost nothing,
  and the next change to the search can be measured against them.
- [ ] **X.14 (b): the standard for prompts, 11 of 118 tasks meet it
  whole.** Most of the rest are the Critique tab's eleven reports, the
  Analyze tab's seven, the Tests tab's seventeen, the companion's four
  and the submission package's three. They were written in their own
  modules with their own rules (editorial_standards' "how to put a
  finding" for the reports). Moving each into the prompt bank with the
  house rules changes its words, which the phase's rules say must be
  measured on a model. Recommended: **a piece per group** (Critique
  and Analyze first, as they are used most), each measured on the box
  as X.12 and X.13 were. Until then nothing is worse, and a test stops
  any task getting worse.
- [ ] **X.14 (c): 73 tasks still say a Novel's word to a Podcast** (or
  another kind): mostly "You are an experienced fiction editor" and
  "chapter" in the reports above, and the app's own labels ("Position:
  chapter 7 of 30"). [task_table.md](task_table.md) quotes each.
  Recommended: fold it into the pieces of (b), as `project_kind.say`
  was used in X.13; a Novel's words would not change.
- [ ] **X.14 (d): a private value is now hidden even when it runs over
  a line break.** Before, a true-story person's notes written on two
  lines reached the search's index. Now any spacing between its words
  is matched. A Novel sends what it sent. Recommended: keep it.
- [ ] **X.14 (e): the Analyze character check leaves out a true-story
  person's notes.** In fiction a character's notes and secret are story
  material and are still sent, as before. Recommended: keep it.
- [ ] **X.14 (f): with no project open, a secret is not hidden** from
  the Critique tab's character report and the story check: the private
  terms come from the open project. In the app a project is always
  open when these run, so it was left. Recommended: leave it; mend it
  if a piece ever runs these without a project.
- [ ] **X.14 (g): what earlier items left "for X.14".** X.14 ran no
  model (its brief), so Gemma 4 was not run (X.12 (f), X.13 (e),
  X.13b (e)). The scene tension chart's tooltip (X.10 (c)), the
  Rephrase window in parts (X.12 (e)) and the Plot tab's Preview
  showing what is sent (X.13 (d)) are each more than a small mend.
  Recommended: three small pieces, with one Gemma 4 run, when you want
  them.

### X.7b (round 200, planned 15 Dec; built round 201)

Your request of 15 Dec is in README decision 40. These are what it left
open. Each was built the recommended way.

- [ ] **X.7b (a): Search by meaning is always shown** in Task Routing,
  Off until you choose. That is one more row there than today.
  Recommended: it is what you asked for.
- [ ] **X.7b (b): two places choose it:** the model's card on Models
  (**Use for search**) and the Task Routing row. They set the same
  thing. Recommended.
- [ ] **X.7b (c): nothing switches it on for you** after a download.
  Recommended: which model is used is your choice.
- [ ] **X.7b (d): only the files the app reads are downloaded:** about
  130 MB for `bge-small-en-v1.5`, where the whole repository is 392 MB.
  The copy you fetched in Terminal stays as it is and works.
  Recommended.
- [ ] **X.7b (e): a model the app cannot run right on this computer**
  (nomic, Qwen3-Embedding, EmbeddingGemma) is listed as "Cannot be used
  yet", with the reason, and is not offered. Run as the app loads
  models today, each would give wrong numbers with no error.
  Recommended: leave it so; say if you want one of them, and it becomes
  a piece of its own. They can be used from the box.
- [ ] **X.7b (f): one embedding model is offered to download** on
  Models when none is on the computer (`bge-small-en-v1.5`), as Gemma 4
  and Cydonia are offered. Recommended.
- [ ] **X.7b (g): a model that was not measured says so** ("Not
  measured on the app's test set") and can still be chosen.
  Recommended; a session can measure any model in about ten minutes.
- [ ] **X.7b (h): a server's embedding model** is still chosen only in
  the Task Routing row: no card, no Add and no Test of its own.
  Recommended: wait until the box has one.
- [ ] **X.7b (i): "Search by meaning" leads the card's line, not a
  chip.** The brief put it in a chip beside the state; with both, the
  card was 521 px at its narrowest against 428 for the widest writing
  model's card, too wide at 150%. So the chip says only the state (*On
  this computer*, *In use*…) and the line under the name starts
  "Search by meaning · Small and quick, for English. · about 128 MB".
  Recommended: leave it so.

### J.5 (round 202)

- [ ] **J.5 (c): a plots file that is missing.** If
  `<project>.plots.json` is gone (deleted, or not in a copy) while each
  subproject's own folder still holds its copy of its plot, the
  subprojects share the first plot, as an older version shows them; the
  copies are kept and the file can be put back. subprojects.md said the
  copies would be used then too, as they are when the file cannot be
  read. Recommended: leave it so; a missing file is most often a copy
  made without it, and taking the copies then could bring back a plot
  you had set to share.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.5 (d): until J.6, a new subproject's plot is not on screen.**
  Plot keeps showing the plot it opened with, and a save puts what it
  shows into the open subproject's plot. Recommended: build J.6 next and
  make no new subproject in a real project until then (a subproject you
  already have is not affected: it shares, as today).
  *17 Dec, you: "I'll take the recommendations." J.6 was built next (round 203).*

### Phase E: one list, one page, one panel (asked 15 Dec, round 203)

Your messages of 15 Dec are at the top of
[simple_layout.md](simple_layout.md) and in README decision 41. These
are what they left open. The briefs are written to the recommendations.
**E (c) needs your answer before its piece.**

- [ ] **E (a): how I read "something like vellum".** Vellum's frame:
  one list at the left, the page, a preview at the right, almost no
  toolbar, no tabs. Not its look, and not its book styles.
  Recommended.
  *15 Dec: "we don't need a classic view." There is one layout. The
  branch is the trial; the main line keeps today's layout until it is
  merged.*
- [ ] **E (b): the nine tabs become rows of the list.** This is not
  what you asked for on 11 Dec (the tabs on two lines, decision 37).
  The rows cost height: with everything open there are ten rows above
  the first chapter, so the project's rows close under the title
  card's ▾. The other way keeps one line of five tabs (Write · Plot ·
  Revise · Publish · Studio) and puts only the project's four on the
  list. Recommended: rows, as drawn in simple_layout.md; it is the one
  that gives Vellum's shape.
  *15 Dec: "as this will be a new feature branch we will build it …
  make suggestions and move on." I have taken that as a go-ahead for
  the plan as recommended, the rows included. Write here if you meant
  the other way: E.2b reads this before it starts.*
- [ ] **E (c): Find anything (Ctrl+K).** A new control: one box that
  finds every action by its words, says where it lives and runs it.
  With no old layout to go back to, it is the answer to "where did …
  go?", and it teaches where things are. Recommended: yes. Without a
  yes E.10 is not built and the phase is complete without it.
- [ ] **E (d): Preview is a tab of the side panel,** not a third pane
  that is always open. It fits 1024 × 600 and you choose between
  Preview and the chat. A third pane is closer to Vellum and needs a
  wide window. Recommended: the tab, first on the panel.
- [ ] **E (e): what the preview does not do.** The whole subproject
  from its start; a click in the preview moving the cursor in the
  page; the preview in a window of its own (for a second screen).
  Each would be one piece. Recommended: try the tab first, then say.
- [ ] **E (f): the main toolbar** (the project's name, Save, Export,
  Chat, Settings) is left as it is. Each of the four has a menu entry
  and a key, and the name is on the list's title card, so the band
  could go. Recommended: decide after you have used the new frame; it
  would be one small piece.
- [ ] **E (g): the branch.** Suggested name: `simple-layout`. While it
  is open, work on the main line changes the files both share (the
  README, this file, CLAUDE.md, later briefs). Recommended: build
  nothing else until the branch is merged, or merge the main line
  into the branch before each E piece. Rounds on the branch are
  headed "Round E-1", "Round E-2".
- [ ] **E (h): the old drawing stays built, hidden, until E.12.** With
  no second layout, this is the fallback: if the rows cannot be built
  the tab lines show for that run. It costs a little code that draws
  nothing, for the length of the phase. The other way tears each part
  out in the piece that replaces it, which is tidier and leaves
  nothing to fall back on. Recommended: hidden until E.12.
- [ ] **E (i): the one tab is called Feedback,** the word you chose on
  27 Nov for what was said about a chapter; "Companion" is then the
  name of nothing on the panel (its sections keep their names). The
  other word was "Notes". Recommended: Feedback.
- [ ] **E (j): Revise opens on a grid of ten columns.** It could open
  on its one line of verdict and the next three fixes, the grid a
  click away. Not in the phase. Recommended: say if you want it; one
  piece.
- [ ] **E (k): a row's name and its screen's title differ:** Plot
  opens "Story Planning", Revise opens "Writing Critique & Reports",
  Publish opens "Agent Management & Publishing". Recommended: leave
  them in this phase; a later small piece could make each title the
  row's word, if the mocks' titles matter less to you than one name
  for each thing.
- [ ] **E (l): Focus, the page alone,** is not built. The list and the
  panel are each one click from closed, which leaves the line, the
  page and a word count. Recommended: leave it; say if you want one
  key that does both.
- [ ] **E (m): Vellum's book styles** (a look for the finished book
  chosen from pictures) are a new feature and are not planned.
  Recommended: leave it unless you ask.
- [ ] **E (n): one count reads higher on paper.** Write's `menu_items`
  is 0 today because the ribbon's other tabs are out of view when it
  is counted; their entries will be behind four buttons that are in
  view, so the figure will be about 35. Nothing is added. Recommended:
  agree it at the part 1 gate, with the figure E.3 finds.
- [ ] **E (o): two menus called Review.** The menu bar has Review (the
  critiques and the consistency check), and the line will have
  Review ▾ (Checks, Read Aloud, Analyze, Write a draft), where today
  it is a ribbon tab of that name. Recommended: keep the tabs' names
  for now, since you know them; if the two get mixed up, the line's
  could be renamed "Check ▾" in one line of `layout_words.py`.
- [ ] **E (p): dragging the subproject's tabs into another order goes.**
  It is the one thing you can do today that the plan does not keep.
  The order was never stored, so it lasted only until the app closed,
  and the rows have one order (Studio first in a Video series, once
  B.3 is built). Recommended: let it go.
- [ ] **E (q): the preview first?** E.6 needs no other piece.
  Recommended: build in order, but say "Do E.6" early if you want to
  see pages sooner; its tab (E.7) still needs E.4.
- [ ] **E (r): an empty section shuts again when it empties.** In
  Feedback, a section you have never opened or shut yourself is shut
  whenever it has nothing in it and opens when it has something
  (E.4b). One you have clicked is left as you put it, even when empty.
  Recommended: keep it so; the other way would shut a section under
  your hand.
- [ ] **E (s): the preview waits 800 ms after you stop typing**
  (E.7b). Shorter feels more live and does more work while you write.
  Recommended: 800 ms, and change it after you have written with it
  for a session.
- [ ] **J.7 (d): themes and tensions are not linked.** Bring in ▸
  links a plot's events, subplots and promises, as planned; "The whole
  plot" means those three. Recommended: leave it; a theme is the story's
  meaning, which each subproject says for itself. Linking them would be
  a small addition if you want it.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.7 (e): Bring in ▸ sits beside "+ Add Event"** on the Plot
  Events tab, and the groups "From …" under the tabs, whichever tab is
  open. Recommended: keep it so; the heading's line is J.6's and the
  pyramid's row folds away.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.7 (f): Give it a plot of its own… links the shared plot only
  the first time.** A novella that had its own plot before, was set to
  share and is given its own again gets its old plot back, with no link
  added. An unsaved project cannot keep links, so there it starts empty
  as before. Recommended: keep it so.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.8 (d): what you tick is kept when you save the box.** In
  both boxes (Appears in, and On the project's timeline with Connect…
  and Add to the project's timeline) nothing is stored until Save, and
  Cancel changes nothing. Recommended: keep it so; it is how every other
  field in those boxes behaves.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.8 (e): the drawn timeline follows the Subproject filter only.**
  The search box and the type filter never changed the drawn timeline
  and still do not. Recommended: keep it so; making all three move it
  would be a one-line change if you want it.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.9 (c): a part of another subproject gets a short menu first.**
  Its right-click used to switch to that subproject and show the part's
  menu. Now it shows **Show beside** and **Open it and show every
  entry…** first, so you can read a part without leaving the one you are
  writing; the second entry switches and shows the old menu, every entry
  as before (one click more). A part of the open subproject's menu is as
  before, with Show beside at its top. Recommended: keep it so. The
  other way would be to leave the old right-click as it was and reach
  another subproject's part only from the window's own lists.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.9 (d): a part is shown as plain text,** in your editor's face
  on the white page; bold and italics are not shown. Recommended: keep
  it so (nothing can be pasted in as formatting either); showing them is
  a small change if you miss them.
  *17 Dec, you: "I'll take the recommendations."*

- [ ] **J.10 (c): only the chat's own searches read the other
  subprojects.** The chat's found context, the Plot chat's searches and
  the chat's lookup tool now also look in what the open subproject Reads
  from; the window's shared search filter does not change, so drafting's
  beat search, the chapter planner's and the critique's still look only
  in the open subproject (J.11 turns those on with their block, if its
  figures say so). Recommended: keep it so.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.10 (d): the chat's scope line** says "(a subproject of this
  project)" for a subproject that reads another, and "(the first
  subproject of this project)" for the first one when it reads another;
  every other project keeps "(a novella in this universe)" / "(main
  manuscript)" word for word. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.10 (e): what the spoiler guard holds back.** The guard notes
  spoilers; it held nothing back before. Read as: when the part you are
  working on has a publish date, a part of a read subproject with a
  *later* date is left out of the block (its plot is still given).
  Parts without a date are given. Recommended; the other way would be to
  hold back a read subproject's plot too when any of its parts is later.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.10 (f): an old summary is not given.** A part's story-so-far
  summary is used only while the part is as it was when the summary was
  made (or when you wrote it yourself); otherwise the digest, then the
  plan, as the story so far does. Recommended.
  *17 Dec, you: "I'll take the recommendations."*

- [ ] **J.11 (a): what the figures say, and the uses that were close.**
  With the other subprojects' block, on the box (critic, fast) and Gemma
  4: the chat answered 12 of 12 questions only another subproject knows
  (against 0 or 1); the Critique caught 3 of 3 planted contradictions
  (against 0) with no false alarm once its ask was mended; the Plot AI
  used more of their facts and never clashed. Those three are on.
  Drafting and the talk about a beat kept 4 to 6 facts of 12 (against
  none) and contradicted none, but drafted a little further from your
  voice on the box's fast role (1.23 against 1.19) and on Gemma 4 (3.18
  against 3.11; lower is nearer), so by the rule they are off. Those two
  differences are smaller than a second run could reverse, and the
  critic role was nearer your voice with it (1.99 against 2.36).
  Recommended: turn drafting on for the server only
  (`ON["beat"] = {"local": False, "server": True}`) after one more run on
  the fast role confirms the voice, or on now if keeping the other books'
  facts matters more to you than a hair of voice; leave it off on this
  computer, where Gemma 4 was further from the voice in A.53 too. Also
  close: Gemma 4's critique noticed "Saltmere" but called it a local name
  (2 of 3 by reading): recommended to keep the critique on for both,
  since it raised no false alarm.
  *17 Dec, you: "I'll take the recommendations." The one more run on the server's fast role (18 Dec, `tier_runs/2026-12-18-subproject-context-box-fast-beat-confirm.json`) did **not** confirm the voice: drafts with the other subprojects' block were further from your voice (2.02 against 1.91; lower is nearer), though they kept 3 facts of 6 against none and contradicted none. The scorer counted one contradiction in the talk about a beat, but on reading it was right ("lost his left hand to the rope"; the rule's pattern miscounts that wording). Over the fast role's three runs the voice was nearer with the block once and further twice. So **drafting stays off** on the server, as on this computer; nothing changed in `subproject_context.ON`.*

### J.12 (round 210)

Built the recommended way; each can be changed.

- [ ] **J.12 (c): a name the project already has.** An added subproject
  whose name is taken (your "The Fall" and the other project's "The
  Fall") is offered as "The Fall (Harbour Light)"; when the name is the
  added project's own ("Night Shift" into Night Shift) it becomes
  "Night Shift 2". You can change either in the preview. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.12 (d): Undo is all or nothing.** If anything in any of the
  added subprojects has changed since (a part's text, a plan, a plot
  item, a draft, its kind, a file in its folder, a publishing route or a
  submission draft made for it), Undo keeps all of them and says which
  changed and how. Recommended; the other way would take away the
  unchanged ones and keep the rest.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.12 (e): Undo removes the copied folders** (`subprojects/<id>/`)
  rather than archiving them as dropping a subproject does. They are
  copies of the other project, which is untouched, and Undo runs only
  when nothing in them has changed. Recommended.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.12 (f): what else is not brought.** Besides J.12 (a)'s list:
  the Prose Profile, the other project's release dates and series
  status, its pace and length targets, its timeline connections (J.8)
  and its Reads from ticks (J.10). Its own plot links between its
  subprojects (J.7) and its Adapted from links between its parts (G.2)
  are brought, renumbered. Recommended; the timeline connections could
  come with its world entries in J.13.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.12 (g): a project with an unusual chapter folder.** The copy
  takes the other project's `chapters/` and `subprojects/` folders and
  any other file its parts name inside its folder. A part whose file
  lies outside its folder would come in empty, and the preview would
  show it at 0 words before you add it. Recommended: leave; no project
  made by this app keeps a part outside its folder.
  *17 Dec, you: "I'll take the recommendations."*

### J.13 (round 211)

Built the recommended way (J.13 (a) above); each can be changed.

- [ ] **J.13 (b): a real person's secret, into a project that is not a
  true story.** When the other project's people are real (Journalism, an
  Editorial series, or ticked "A true story") and this project, with what
  is being added, would not be one, an added person's secret is left
  behind and the preview says so, because here a model would read it.
  Recommended; the other way is to bring it and tick this project "A
  true story".
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.13 (c): a person's linked source and the sources list are not
  brought.** Their other private fields come with them (role, on the
  record, how to say the name, Asked for comment). Recommended; bringing
  the sources list would be a piece of its own.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.13 (d): the World screen drops the older text sections when it
  saves.** Found while building: World's sections `mythology`,
  `history` … (with their items), the custom sections and the stars
  outside a star system are not shown on World, and every save,
  autosave or search refresh puts back only what World shows, so they
  are emptied. This is so today for any project that still has them;
  J.13 brings and fills them (its text after yours, under "From …") but
  the next save would empty them again. Recommended: the sweep (J.14)
  keeps what World does not show when it gathers (one line in
  `save_guard`, through J.13's `keep_unshown`); it changes how World
  saves, which J.13 was told to leave alone.
  *Built in J.14 (round 212), the recommended way, as you asked for
  every piece to be built: a test showed the loss on an invented
  project; `save_guard`'s World step now keeps what World does not
  show, and a Novel without those sections saves byte for byte as
  before. Not ticked: yours to confirm.*
  *17 Dec, you: "I'll take the recommendations." Confirmed: built in J.14 as recommended.*
- [ ] **J.13 (e): names inside entries are not renamed.** "Keep both"
  renames the added entry ("Mara Voss (Harrow Road)") and every reference
  to it by id follows; a reference by name (an event's key figures, a
  chapter's characters featured) still says "Mara Voss", which is your
  own Mara. Recommended: leave; the names are what the writer typed.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.13 (f): pictures go to `images/characters` and `images/world`**
  in the project's folder (characters' generated pictures are already in
  `images/characters`). Recommended.
  *17 Dec, you: "I'll take the recommendations."*

### J.14 (round 212)

- [ ] **J.14 (a): World's older sections stay hidden.** They are now
  kept through every save, but World still does not show them, so they
  can be read only in the project file (and are offered as "Older world
  notes" when the project is added to another, J.13). Recommended: leave
  them hidden and kept (showing them would be a new feature); if you
  want them seen, a later piece could list them read-only in World's
  Encyclopedia.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **J.14 (b): the test worker crash (A.53 (e)).** The trace pointed
  at the one slot connected to a closing window (the model-wait line);
  it is gone, replaced by a check. Recommended: count the full runs of
  the next sessions; if no worker crashes in three, close A.53 (e); if
  one does, the next sweep looks for the windows earlier test files
  leave behind.
  *17 Dec, you: "I'll take the recommendations." Counting: the full runs of 17 Dec (round 224) and 18 Dec (round 225) had no worker crash: two of three.*
- [ ] **J.14 (c): a project's first save in the window.** A project
  from before phase J, saved for the first time by the main window,
  gains its summary's figures and the Video Studio's empty defaults in
  the project file, and looking at Revise ▸ Critique may write
  `<project>.readiness.json` beside it. These come from code older than
  phase J (the project summary, the Video Studio, readiness), not from
  phase J; the older app's window was not run to compare. From then on
  each save is byte for byte the same.
  Recommended: leave; at the part 4 gate, expect those on the first save
  of a copy, and nothing else.
  *17 Dec, you: "I'll take the recommendations."*

### B.2 (round 214)

B.2 built B.1 (h)'s recommendation (the test compares backups by their
text) and B.2 (a)'s (the part last worked on is kept), as recommended.

- [ ] **B.2 (a): after a checkpoint is restored, only the Studio follows
  the restored project.** The window reads the restored project again,
  but the hook that should refresh the other screens
  (`_refresh_after_project_load`) does not exist, so Write, Plot and the
  rest keep showing the project as it was before the restore until you
  reopen it. This is older than phase B. B.2 points the Studio at the
  restored project so it cannot edit the old one. Recommended: a small
  fix that reloads the whole window after a restore, the way opening a
  project does (`_load_project_into_ui`); until then, reopen the project
  after a restore.
  *17 Dec, you: "I'll take the recommendations." Mended in round 225: a restore now reloads every screen, as opening the project does.*
- [ ] **B.2 (b): a video added to the project itself (not to a chapter)
  goes into the Studio that is open,** as before, even when that
  subproject has a Studio of its own. Recommended: keep it (you added it
  there and see it there).
  *17 Dec, you: "I'll take the recommendations."*

### B.3 (round 215)

B.3 built B.3 (a) to (c) the recommended way: the line for an older
subproject, a dragged order wins, no control to share again beyond the
Undo.

- [ ] **B.3 (d): whose Studio is named on the Studio's status line, not
  in a breadcrumb.** The brief asked for the breadcrumb in Nocturne, but
  the Video Studio has none today (Publishing and Visuals do); adding one
  would be a new label on the screen. The status line ("The Fall's
  Studio: 2 scene(s)…", "Shared with Night Shift: …") says it in both
  themes, until another message replaces it. Recommended: keep the
  status line.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.3 (e): Undo after a save keeps an entry that says it
  shares.** Undo before any save leaves nothing behind (no
  `studios.json`). After a save the file already names the subproject,
  and B.1's store keeps entries it is not given, so the Undo leaves
  `"own": false` there; the project file is byte for byte as before
  either way. Recommended: keep (it is how "share again" is stored).
  *17 Dec, you: "I'll take the recommendations."*

### B.4 (round 216)

B.4 built B.4 (a) the recommended way: another subproject's text is
read-only in the Studio's chapter window, with Open in The Storm.

- [ ] **B.4 (b): a card's note of where its text is is written the moment
  you choose,** not at the next save, as the card's tie to its chapter
  was changed at once before. If you then close without saving, the note
  stays in `studios.json` for a card that may not exist; it is kept and
  ignored. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.4 (c): AI fill from another subproject's chapter ties the new
  cards to no part here.** Tying them to the part chosen in the Studio's
  chapter filter was the other way; then that part's own script, once
  written, would be read instead of the chapter they were made from.
  Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*

### B.5 (round 217)

B.5 built B.5 (a), (b) and (c) the recommended way.

- [ ] **B.5 (d): a chapter whose only cards are its own video (▶ Add a
  video…) is not offered,** and its decks stay with it: a chapter is
  offered for the cards that can move. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.5 (e): the decks that move are noted with the chapter they
  came from too,** as the cards are, so a deck reads its chapter even
  where a video could not be marked Adapted from it. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.5 (f): making the series does not save the project file by
  itself;** the window's normal save follows it in B.6, so the editors'
  unsaved words go in with it. The two small files beside the project
  (`kind.json`, `studios.json`) are written at once, as they always are,
  and Undo or a failure puts their bytes back. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*

### B.6 (round 218)

B.6 built B.6 (a) and (b) the recommended way: Not now hides the offer
for the project and More ▾ keeps the way back; one quiet line at a time,
the offer first.

- [ ] **B.6 (c): the line's words** are "These cards can become a video
  series of their own. Make a video series… · Not now", and the entry is
  "Make a video series from these cards…". Narrow, the first sentence
  goes. Recommended: keep (the words you planned on 12 Dec).
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.6 (d): chapters you leave unticked are offered again.** After
  a series is made from some chapters, the others' cards could still
  move, so the line comes back for them (Not now hides it). Recommended:
  keep; say if a made series should end the offer for good.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.6 (e): Undo lasts until your own save** (File ▸ Save), as a
  move's and an added project's do. The saves the app makes by itself
  (the one right after the making, a switch, the Studio's autosave) do
  not end it; B.5's Undo handles a save in between. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.6 (f): the line and the entry show only where the shared
  Studio is showing** (the first subproject, or one that shares its
  Studio). In a subproject with a Studio of its own, "these cards" would
  not be the ones on screen. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.6 (g): Not now in a project never saved** hides the line only
  until the app closes (there is no file beside it yet). Recommended:
  keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.7 (c): where Bring in… sits.** A button after More ▾ in the
  Board view, and in the Studio view when the row has room; in a narrow
  Studio view it is the entry "Bring in…" under More ▾ instead. It counts
  as one more button in a project with more than one subproject (13 →
  14 in the hybrid samples' Studio, recorded). Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.7 (d): six places, not four.** The brief said to guard the
  first four places that write over a card's file and leave Copy hidden
  until the rest were done. Six were found (generate a clip, a still, an
  action's picture, stitch a slide deck, the scene editor's narration
  made and imported); each is one call line, so all six were done and
  Copy is shown. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.7 (e): a new file the original makes goes beside the copy's.**
  When the original makes a file at a name its copy still names (a clip
  made again after one was removed, a narration made again), the new file
  is "…_2" beside it instead of over it. No editor changes a card's file
  in place today, so "copied once, then changed" has nothing to do yet;
  it is built for the first editor that will. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.7 (f): the box starts with nothing ticked,** and Put them under
  starts on the Studio's chapter filter (or none). Undo lasts until your
  own save, as B.6's. In a project never saved the copies are made but
  "Copied from" is not kept (there is no file beside it yet).
  Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*

### B.8 (round 220)

B.8 built B.8 (a), (b) and (c) the recommended way: linked cards in the
strip and the side panel, not on the Board's grid; not in this Studio's
own running order (copy one to place it); no Show beside for a card.

- [ ] **B.8 (d): the gone line's place.** The Studio shows one quiet line
  at a time: B.6's offer first, then "1 linked card is no longer in The
  Storm · Remove the link", then B.3's "… shares …'s Studio" line. The
  gone line comes before B.3's because it asks you to act and goes once
  you do, while B.3's stays until you give the subproject its own Studio.
  Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.8 (e): Bring in…'s box opens on Copy,** as it did in B.7; Link
  is one click above it. Recommended: keep (nothing you learned in B.7
  changes); say if you would rather it opened on Link.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.8 (f): the deck editor had no list of cards to add a segment
  from** (it starts from the chapter's cards and has 📥 Add file…). So
  where the deck's Studio links cards, the segment row gains one button,
  **＋ Card…**: this Studio's cards, then each owner's under "From …".
  Where nothing is linked the editor is as before. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.8 (g): linked cards stay in the strip whatever chapter the
  Studio's filter shows,** since their chapter is their owner's, which
  the filter does not list. Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.8 (h): a link is keyed by Studio, not by subproject.** A
  subproject that shares the first one's Studio links into that shared
  Studio, so the link shows in every subproject that shares it (as J.7's
  plot links do for a shared plot). Recommended: keep.
  *17 Dec, you: "I'll take the recommendations."*

### B.9 (round 221)

B.9 (a) was built the recommended way: no second set of ticks.

- [ ] **B.9 (b): the Studio's defaults reach the chat, the Critique and
  the Plot AI now.** The brief gives J.10's one default rule three more
  sources (cards linked, cards copied, a card's text). J.10's rule is
  also what the chat, the Critique and the Plot AI read, and those are
  on, so a subproject whose Studio takes cards or a card's text from
  another now reads that one there too, before B.10 measures anything.
  It shows ticked in Reads from ▸ and can be unticked. A project that
  uses none of B.4, B.7 or B.8 reads what it read. Recommended: keep (one
  rule, one place to untick); the other way is a Studio-only default,
  which would be a second set of ticks.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.9 (c): a card's own text from a later part is held back while
  a use is on.** B.4 asked that the spoiler guard apply where a card's
  text feeds a model. While a use is on, a card whose text is another
  subproject's part dated after the card's own part is sent without it
  (the rewrite and the actions); with every use off it is sent as today.
  Your own pulled excerpt (Pull from chapter) is always sent.
  Recommended: keep, and let B.10 plant a fact this way.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.9 (d): where "From other subprojects" is shown.** The brief
  named the scene editor's prompt preview and the AI Chat panel, but
  the first is the picture and video prompt and the second sends none of
  the four requests. The line goes on the tooltips of "AI: extract from
  prose" and "Ask AI to improve", on AI fill's status line and on the
  slide assistant's "Thinking…", only once a use is on. Recommended:
  keep.
  *17 Dec, you: "I'll take the recommendations."*

### B.10 (round 222)

- [ ] **B.10 (a): AI fill on a server is off by one reply.** The box's
  critic, a reasoning role, ran out of reply room in two of six AI
  fills with the block and one without (each cut off mid-JSON; its two
  cut-off replies had used the planted facts correctly). The fast role
  was better with the block on every count. Recommended: keep it off
  for now, and let a later piece give AI fill's request more reply room
  for a reasoning model (a prompt change this piece was told to leave
  alone), then measure again with `scripts/measure_studio_context.py
  --uses ai_fill`.
  *17 Dec, you: "I'll take the recommendations." Measured again in round 225, as the app asks the server (with the thinking room it adds for a model Test saw thinking; B.10 had asked the bare model): the critic's 6 AI fills each way, none cut off, 5 facts kept with the block against 2, none contradicted. So **AI fill is now on for a server** (`studio_context.ON`). No prompt change was needed. On this computer it is now off: see B.10 (e), below.*
- [ ] **B.10 (b): Gemma 4's AI fill JSON breaks either way.** In three of
  six AI fills, with the block and without, Gemma 4 wrote `- "name"` in
  its JSON, so the director fell back to plain cards. Not this piece's
  (it is the same on both sides). Recommended: a small piece to read
  that slip or ask for a plainer shape, then measure again.
  *17 Dec, you: "I'll take the recommendations." Built in round 225: AI fill's reader now reads Gemma 4's three slips (a dash or a stray letter before a key, and a second, fuller block after the first). Its 12 stored AI fills from B.10, read again: none fails, where 6 did; with the block 2 facts kept, without 1, none contradicted. The server's stored replies read exactly as before. Measured again live: see B.10 (a)'s line.*
- [ ] **B.10 (c): a tie counts as no worse.** The brief's rule (A.53's)
  puts a use on where it is no worse; J.11 also asked for one count
  better. By ties: AI fill on Gemma 4 (nothing kept either way) and
  actions on the box (they keep to the card's prose). The block only
  takes room the reply does not need. Recommended: keep them on; if you
  prefer J.11's stricter rule, set those two entries off in
  `studio_context.ON`.
  *17 Dec, you: "I'll take the recommendations."*
- [ ] **B.10 (d): the last subproject read is left out first.** On the
  box (mid tier, 1,500 tokens), The Ebb, read third, fitted only once in
  28 requests, so its blue door never reached them; Gemma 4's compact
  block held all three. Recommended: keep (Reads from ▸ decides what is
  read; untick what a series does not need).
  *17 Dec, you: "I'll take the recommendations."*

- [ ] **B.10 (e): AI fill on this computer is now off.** It was on by a
  tie on 16 Dec, when half of Gemma 4's replies could not be read. With
  the reader mended (B.10 (b)), measured again on 18 Dec: all 12 read;
  the block kept 0 facts of 11 against 1 without, none contradicted
  either way, so by the rule it is off. Over both runs it is a tie (2
  kept each way). Recommended: leave it off (the rule you agreed); a
  later run can put it back on if the block is no worse.

### B.11 (round 223)

- [ ] **B.11 (b): a storyboard saved from one Studio and loaded into
  another subproject's own Studio puts the same cards in two Studios.**
  Before phase B there was one Studio, so Load always replaced it. Now
  the loaded cards keep their ids while the Studio they came from still
  has them: the project file holds each twice, and at the next open both
  land in the shared Studio under one id. Nothing is deleted, and the
  safety check says "… card(s) are in two Studios". Recommended: a small
  piece (B.1's) so that Load brings a card whose id another Studio holds
  as a copy with new ids (B.7's `fresh_copy`), said on the status line;
  until then, load a board only into the Studio it was saved from.
  *17 Dec, you: "for the B.11 (b) fix, please implement the copy." Built
  in round 224 (`src/data/studio_load.py`); what to try is under B.11 in
  section 1.*
- [ ] **B.11 (a): an unreadable `studios.json` is told in two boxes.**
  One says the file was set aside, the next that the Studios of their
  own were taken from the recovery copies. While the file is missing,
  the second is said at every open until a save writes the file again.
  Nothing is lost either way. Recommended: one box (the second sentence
  added to the first), and the missing file said once.
  *17 Dec, you: "I'll take the recommendations." Mended in round 225: one box, and a missing file's recovery said once a session.*
- [ ] **B.11 (c): the video series' Undo after a save leaves `"cards":
  {}` in `studios.json`** where there was none. It is read as no pins;
  nothing else differs. Recommended: leave it.
  *17 Dec, you: "I'll take the recommendations."*

### Phase Z: articles, op-eds and papers (asked 17 Dec, round 225)

Your message of 17 Dec is at the top of
[articles_and_papers.md](articles_and_papers.md) and in README decision
42. These are what it left open. The briefs are written to the
recommendations. None blocks the start.

- [ ] **Z (a): how I read it.** Journalism is deepened, not rebuilt
  (the kind is there). An op-ed is a form of article, not a kind.
  Academic writing is a sixth kind. "Worked into the new look and
  feel" means no new tab, screen or row: each thing goes where phase
  E's frame has a place. Recommended.
- [ ] **Z (b): built after E.8, on the branch that holds phase E.**
  Some of it draws nothing (Z.1, Z.3, and the stores inside Z.12 and
  Z.13) and could be built on the main line before phase E.
  Recommended: all after E.8, so nothing is drawn twice and there is
  one order to follow. Say so if you want Journalism sooner than the
  new frame.
- [ ] **Z (c): the forms.** Journalism: News story, Feature,
  Explainer, Op-ed. Editorial series: Column, Essay, Op-ed. A paper's
  sections: Introduction, Literature review, Methods, Results,
  Discussion, Conclusion, and Essay. Lengths: a news story 400 to
  800 words, an op-ed 650 to 800, a feature 1,200 to 3,000.
  Recommended as listed. Tell me a form you write that is missing (a
  profile, a review, an obituary, a grant proposal): a form is one
  row of a table.
- [ ] **Z (d): the check is always shown.** "Not in your reporting"
  and "Not in your references" have no setting to turn them off and
  are not a model's opinion. They will sometimes list a thing that is
  in your cards in other words; Z.4 scores how often. Recommended:
  always shown.
- [ ] **Z (e): only what is in a card is sent.** The sources file is
  still never put in a prompt. To give a model a quote you put it in
  a card (Add from a source ▸), where you can see it. It is one more
  click than having the app gather your sources by itself.
  Recommended: keep the click; it is the promise the sources list
  was built on.
- [ ] **Z (f): the words.** An Academic part is a Section, a
  subproject is a Paper, a source is a Reference. For a thesis you
  rename Section to Chapter and Paper to Thesis in the Kind row.
  Recommended.
- [ ] **Z (g): citation styles in the app's own code.** APA 7, MLA 9,
  Chicago author-date and IEEE, for five kinds of source, each tested
  against written-out examples, with what it does not cover listed
  on screen. The other way is a library that reads the thousands of
  style files Zotero uses; it is a new thing for the app to depend
  on. Recommended: the four, and a `.bib` file written out for anyone
  who wants Zotero to do the list.
- [ ] **Z (h): not in this phase:** footnotes and endnotes (so no
  Chicago notes style), figures, tables, equations, LaTeX and PDF
  export, reading PDFs. The page is plain text with headings, bold
  and italic today, so each is real work in the editor.
  Recommended: footnotes first, as the next phase's first piece, if
  you write in a field that uses them.
- [ ] **Z (i): a DOI is not looked up.** It would fill a reference in
  from the network, and would tell a service what you are reading.
  Recommended: not now; a `.bib` file brings the same details in.
- [ ] **Z (j): a record of what the models wrote.** Journals,
  universities and newsrooms ask a writer to say how a model was
  used. The app could keep, for each subproject, which drafts were
  taken, and write the statement. It can only report on drafts made
  after it starts recording, so it is worth deciding before Z.5.
  Recommended: yes, as one small piece before Z.5 (it would store a
  short list beside the project, and nothing of the text).
- [ ] **Z (k): Publish has no route for an article or a paper.**
  Agent or self-publishing is a Novel's. "Pitched, filed, published"
  and "submitted, in review, accepted" are the series page's
  statuses with other words. Recommended: a later piece.
- [ ] **Z (l): an academic voice.** The app keeps a voice for what is
  written, what is spoken and for articles. A paper uses the article
  voice in this plan. Recommended: keep it so unless one project of
  yours holds both journalism and papers; then a fourth voice is one
  piece.
- [ ] **Z (m): House style is not offered for a Novel.** Chicago is
  used for fiction too. Recommended: leave a Novel's screens alone;
  say if you want it there.
- [ ] **Z (n): one citation style for a project,** not one for each
  paper in it. Recommended for now; one for each paper is a small
  piece later.
- [ ] **Z (o): a new file beside a project,**
  `<project>.interviews.json`, made only when you bring an interview
  in. It is kept apart from the sources file because that file is
  read whole whenever a source is looked up, and an interview is
  long. Save As, checkpoints and the safety check are taught to
  carry it. Recommended.
- [ ] **Z (p): a model drafting academic text at all.** The plan lets
  ✍ Write a draft work on a section, from your notes and the
  references you chose, with the check above, and shows one line the
  first time: "Check what your journal or university says about text
  written by a model." Recommended: build it, measured (Z.15), since
  you choose when to press the button; the other way is to leave
  drafting off for this kind and keep only the outline, the checks
  and the citations.

### Phase SP: speed (asked 18 Dec, round 226)

Six questions. None blocks the start: each piece is written the
recommended way.

- **SP (a) The phase's name.** Every single letter but I and O is
  taken, and those read as 1 and 0 beside pieces such as 0.2. The
  phase is named SP, so you would say "Do SP.1". Recommended: keep
  SP. Another name is a find-and-replace in nine files.
- **SP (b) Where it is built.** Recommended: on the main line, before
  you make the branch for phase E. No SP piece draws anything
  differently, so phases E and Z then start from the faster app, and
  their sweeps check it stays fast. The other way is on phase E's
  branch, once it exists; then the main line stays as slow as it is
  until the branch is merged.
- **SP (c) Building each screen only when it is first shown.** After
  SP.2 the window still takes about one second to build, nearly all
  of it making every screen's parts before any is shown. Building a
  screen on its first showing would cut most of that. It is not
  planned: much of the code expects every screen to exist, and phase
  E is about to redraw the frame. Recommended: leave it, and look
  again after E.12 with the figures SP.8 gives.
- **SP (d) The size measured at.** 200,000 words in 40 chapters of
  5,000, with 60 people and 80 plot events, and one chapter of 20,000
  words beside it. If your longest project or your longest chapter is
  larger, say how large and SP.1 measures at that size too.
  Recommended: as planned.
- **SP (e) Underlines a moment late, out of view (SP.5).** To show a
  long chapter at once, the part on screen is checked first and the
  rest straight after. For a moment the part you cannot see has no
  underlines yet; anything that needs them (Fix all, Review's counts)
  waits for the check. Recommended: yes. The other way is today's
  wait of a third of a second on every chapter.
- **SP (f) Anything else that feels slow.** The plan covers what the
  measurements found: the start, opening a chapter, the pause after
  typing, opening a project, Plot, Revise and Publish. If something
  else feels slow to you (a particular window, an export, a switch
  between subprojects), name it and SP.1 times it. How fast a model
  answers is not in this phase. Recommended: tell me before SP.1 if
  there is one.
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
- [x] [N.1](pieces/150-N.1-the-themes-tokens-with-light-kept.md) The theme's tokens, with Light kept (M) — built 30 Nov (round 101), for review
- [x] [N.2](pieces/151-N.2-fonts-and-the-type-scale.md) Fonts and the type scale (S–M; needs N.1) — built 30 Nov (round 102), for review
- [x] [N.3](pieces/152-N.3-the-shared-parts-in-nocturne.md) The shared parts in Nocturne (M; needs N.1, N.2) — built 30 Nov (round 103), for review
- [x] [N.4](pieces/153-N.4-colours-that-bypass-the-tokens.md) Colours that bypass the tokens (M, repeatable; needs N.1, N.3) — built 1 Dec (rounds 104, 105), for review

**Phase 2. The writing desk** (N.5, N.6, N.12, then N.7)
- [x] [N.5](pieces/154-N.5-the-window.md) The window: main tabs, menus, the status line, the chapters list (M) — built 1 Dec (round 106), for review
- [x] [N.6](pieces/155-N.6-write-the-page-the-ribbon-flags.md) Write: the page, the ribbon, flags, the hover card (M; needs N.5) — built 1 Dec (round 107), for review
- [x] [N.12](pieces/161-N.12-icons-in-place-of-emoji.md) Icons in place of emoji (M, repeatable; both themes; after N.6) — built 1 Dec (round 108), for review
- [x] [N.7](pieces/156-N.7-the-side-panel-and-the-improve-window.md) The side panel's four tabs and the Improve window (M; needs N.5) — built 1 Dec (round 109), for review

**Phase 3. The other screens** (in any order)
- [x] [N.8](pieces/157-N.8-revise.md) Revise: Critique and the scorecard, Prose Profile, Attributions (M) — built 1 Dec (round 111), for review
- [x] [N.9](pieces/158-N.9-story.md) Story: Plot, Characters, World (M) — built 1 Dec (round 115), for review
- [x] [N.10](pieces/159-N.10-publish-and-studio.md) Publish and Studio (M) — built 1 Dec (round 116), for review
- [x] [N.11](pieces/160-N.11-settings-and-the-remaining-windows.md) Settings and the remaining windows (M, repeatable) — built 1 Dec (round 118), for review
- [x] [N.14](pieces/165-N.14-prose-profile-as-the-mock.md) Prose Profile, rebuilt as the mock (L; asked for 2 Dec; before N.13) — built 2 Dec (round 119), for review

**Phase 4. Finish**
- [x] [N.13](pieces/162-N.13-the-sweep-and-nocturne-becomes-the-look.md) The sweep, and Nocturne becomes the look (M, repeatable; last) — built 2 Dec (rounds 120 and 125), for review

**After the design pass** (asked for 1 Dec)
- [x] [W.1](pieces/164-W.1-world-check-in-the-chat.md) World check in the chat (L) — built 2 Dec (round 121), for review
- [x] [N.15](pieces/166-N.15-video-studio-as-the-mock.md) Video Studio, arranged as the mock (L; asked for 2 Dec) — built 2 Dec (round 122), for review
- [x] [N.16](pieces/167-N.16-characters-and-world-as-the-mocks.md) Characters and World, rebuilt as the mocks (L, repeatable; asked for 2 Dec) — built 2 Dec (round 123), for review
- [x] [A.1](pieces/168-A.1-the-chat-can-change-what-the-screens-can.md) The chat's agents and the rebuilt screens (asked for 2 Dec) — built 2 Dec (round 124), for review
- [x] [L.9](pieces/169-L.9-local-models-set-up-as-cline.md) Settings ▸ Local Models set up as Cline (asked for 2 Dec) — built 2 Dec (round 128), for review
- [x] [N.17](pieces/170-N.17-settings-simplified-and-the-daily-target.md) Settings simplified as the mocks, and the daily target (asked for 2 Dec) — built 2 Dec (round 130), for review
- [x] [N.18](pieces/171-N.18-one-models-page-in-both-settings-windows.md) One Models page, in both Settings windows (asked for 2 Dec) — built 2 Dec (round 132), for review
- [x] [A.2](pieces/172-A.2-large-models-read-the-whole-manuscript.md) Large models read the whole manuscript (asked for 2 Dec) — built 2 Dec (round 137), for review
- [x] [A.3](pieces/173-A.3-web-research-from-the-chat.md) Web research from the chat, and the list of changes (asked for 2 Dec) — built 2 Dec (rounds 138, 139), for review
- [x] [A.4](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) Tiers and the adapter's frame — built 2 Dec (round 141), for review
- [x] [A.5](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) The tool registry and safe changes — built 3 Dec (round 142), for review
- [x] [A.6](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) The prompt bank and house rules — built 3 Dec (round 143), for review
- [x] [A.7](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) The context plan — built 3 Dec (round 144), for review
- [x] [A.8](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) With no model — built 3 Dec (round 145), for review
- [x] [A.9](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) Measured on each tier — the general chat measured 3 Dec (round 146); Rephrase, Write mode and the passage critique 3 Dec (round 147), for review
- [x] [A.10](pieces/175-A.10-chats-kept-sized-and-asked-in-the-chat.md) Chats kept, sized and asked in the chat (asked for 3 Dec) — built 3 Dec (round 148), for review

**Drafting through the chat** (asked for 4 Dec; in this order; the design they share is [176](pieces/176-A.11-outlines-and-chapters-drafted-through-the-chat.md); A.19 and A.25 run a real model, the others do not)
- [x] [A.11](pieces/177-A.11-write-mode-and-the-long-form-writer-made-safe.md) Write mode and the long-form writer made safe, with tests (M) — built 4 Dec (round 151), for review
- [x] [A.12](pieces/178-A.12-the-made-up-project-for-drafting.md) The made-up project every drafting piece tests on (S–M) — built 4 Dec (round 151), for review
- [x] [A.13](pieces/179-A.13-what-is-known-and-what-is-missing.md) What is known about a chapter and what is missing (M–L; needs A.12) — built 4 Dec (round 151), for review
- [x] [A.14](pieces/180-A.14-what-must-be-fixed-first.md) What must be fixed first (M; needs A.13) — built 4 Dec (round 151), for review
- [x] [A.15](pieces/181-A.15-the-chat-can-save-what-it-learns.md) The chat can save what it learns (M) — built 4 Dec (round 151), for review
- [x] [A.16](pieces/182-A.16-the-writers-own-words.md) The writer's own words (M; needs A.12) — built 4 Dec (round 151), for review
- [x] [A.17](pieces/183-A.17-voice-for-a-draft.md) Voice for a draft, and machine-prose habits (M–L; needs A.16) — built 4 Dec (round 151), for review
- [x] [A.18](pieces/184-A.18-checks-for-a-fresh-draft.md) Checks for a fresh draft (M; needs A.13, A.17) — built 4 Dec (round 151), for review
- [x] [A.19](pieces/185-A.19-measured-early-does-a-rewrite-move-the-voice.md) Measured early: does a rewrite move the voice, and how much to write at once (S–M; needs A.17, A.18) — measured 4 Dec (round 151)
- [x] [A.20](pieces/186-A.20-the-drafting-session.md) The drafting session kept beside the project (S–M) — built 4 Dec (round 151), for review
- [x] [A.21](pieces/187-A.21-the-questions-and-the-payoff.md) The questions and the payoff (L; needs A.13 to A.15, A.20) — built 4 Dec (round 151), for review
- [x] [A.22](pieces/188-A.22-ideas-the-outline-and-the-approval.md) Ideas, the outline and the approval (L; needs A.21) — built 4 Dec (round 151), for review
- [x] [A.23](pieces/189-A.23-the-draft.md) The draft: write, check, revise, read, carry back (L; needs A.16 to A.22) — built 4 Dec (round 151), for review
- [x] [A.23b](pieces/193-A.23b-the-beat-window.md) The beat window: versions side by side, chosen and shaped (L; needs A.23) — built 4 Dec (round 151), for review
- [x] [A.24](pieces/190-A.24-the-chat-ties-it-together.md) The chat ties it together (L; needs all above) — built 4 Dec (round 151), for review
- [x] [A.25](pieces/191-A.25-measured-on-each-tier.md) Measured on each tier, and the prompts corrected (M; needs A.24) — measured 4 Dec (round 151)
- [x] [A.26](pieces/192-A.26-drafts-kept-as-training-data.md) Drafts kept as training data (M; needs A.23, A.24) — built 4 Dec (round 151), for review

**A fault to mend first** (4 Dec)
- [x] [A.37](pieces/205-A.37-a-plan-told-in-the-chat-updates-the-chapters-plan.md) A plan told in the chat updates the chapter's plan (M; build before A.27) — built 4 Dec (round 153), for review
- [x] [A.38](pieces/206-A.38-a-chapter-asked-for-in-the-chat-is-written-whole-into-the-chapter.md) A chapter asked for in the chat is written whole, into the chapter (L; after A.37, before A.27) — built 4 Dec (round 153), for review
- [x] [A.39](pieces/207-A.39-the-story-so-far-kept-and-given-to-the-model.md) The story so far, kept and given to the model (M; after A.38, before A.27) — built 4 Dec (round 153), for review
- [x] [A.40](pieces/208-A.40-the-best-way-to-write-a-beat-measured-then-used.md) The best way to write a beat, measured and then used (L; after A.39, before A.27) — built and measured 4 Dec (round 154), for review; no way chosen yet

**A chapter revised from its critique** (asked for 4 Dec; in this order; the design they share is [194](pieces/194-A.27-a-chapter-revised-from-its-critique.md); A.32 and A.36 run a real model, the others do not)
- [x] [A.27](pieces/195-A.27-the-made-up-chapter-with-planted-faults.md) The made-up chapter with planted faults (S; needs A.12) — built 4 Dec (round 154), for review
- [x] [A.28](pieces/196-A.28-the-critique-as-notes.md) The critique as notes: each with its passage found in the chapter (M–L; needs A.27) — built 4 Dec (round 154), for review
- [x] [A.29](pieces/197-A.29-changes-and-the-session-kept-beside-the-project.md) Changes and the session kept beside the project (M; needs A.28) — built 4 Dec (round 154), for review
- [x] [A.30](pieces/198-A.30-changes-highlighted-accepted-put-back-rewritten.md) Changes highlighted in the chapter: accepted, put back, rewritten (L; needs A.29) — built 4 Dec (round 154), for review
- [x] [A.31](pieces/199-A.31-the-revision-rules-and-the-engine.md) The revision rules and the engine (L; needs A.28 to A.30) — built 4 Dec (round 154), for review
- [x] [A.32](pieces/200-A.32-measured-early-does-it-leave-the-rest-alone.md) Measured early: does it leave the rest alone (S–M; needs A.31) — measured 4 Dec (round 154), for review
- [x] [A.33](pieces/201-A.33-going-over-the-critique.md) Going over the critique (M–L; needs A.28, A.29) — built 4 Dec (round 154), for review
- [x] [A.34](pieces/202-A.34-the-chat-ties-it-together.md) The chat ties it together (L; needs A.28 to A.33) — built 4 Dec (round 154), for review
- [x] [A.35](pieces/203-A.35-the-tools-and-the-critiques-button.md) The tools and the Critique's button (M; needs A.34) — built 4 Dec (round 154), for review
- [x] [A.36](pieces/204-A.36-kept-as-training-data-and-measured-on-each-tier.md) Kept as training data, and measured on each tier (M; needs A.34, A.35) — built and measured 4 Dec (round 154), for review

**Working on a piece of a chapter** (asked for 5 Dec; in this order; the design they share is [209](pieces/209-A.41-working-on-a-piece-of-a-chapter.md)):
- [x] [A.41](pieces/210-A.41-the-passage-the-writer-means.md) The passage the writer means (M; needs A.27, A.31)
- [x] [A.42](pieces/211-A.42-the-passage-in-hand.md) The passage in hand: shown, kept, and given to the model (M; needs A.41)
- [x] [A.43](pieces/212-A.43-rephrasings-revisions-and-suggestions-of-a-passage.md) Rephrasings, revisions and suggestions of a passage (L; needs A.41, A.42, A.31)
- [x] [A.44](pieces/213-A.44-offered-under-the-reply-changed-in-the-open-draft.md) Offered under the reply, changed in the open draft (L; needs A.42, A.43, A.30)
- [x] [A.45](pieces/214-A.45-the-models-tools-for-a-passage.md) The model's tools for a passage (S–M; needs A.44, A.35)
- [x] [A.46](pieces/215-A.46-kept-as-training-data-and-measured-on-each-tier.md) Passage work kept as training data, and measured on each tier (M; needs A.43 to A.45, A.36)
- [x] [A.47](pieces/216-A.47-the-models-pick-first-when-the-chat-asks.md) The model's pick first when the chat asks which passage (S; needs A.41, A.42, A.46)
- [x] [A.48](pieces/218-A.48-the-genre-cards.md) The genre cards (L; needs nothing)
- [x] [A.49](pieces/219-A.49-what-the-writer-does-on-purpose.md) What the writer does on purpose (M; needs A.48)
- [x] [A.50](pieces/220-A.50-the-critique-reads-against-the-card.md) The critique reads against the card (M; needs A.48, A.49)
- [x] [A.51](pieces/221-A.51-outlines-and-ideas-with-the-genres-shapes.md) Outlines and ideas, with the genre's shapes (M; needs A.48, A.49)
- [x] [A.52](pieces/222-A.52-drafting-with-a-light-touch-of-genre.md) Drafting, with a light touch of genre (S; needs A.48, A.49)
- [x] [A.53](pieces/223-A.53-measured-and-what-is-on.md) The genre cards measured, and what is on (M; needs A.50 to A.52)
- [x] [A.54](pieces/224-A.54-a-chapter-written-beat-by-beat-into-the-chapter.md) A chapter written beat by beat, into the chapter (L; needs A.24, A.37, A.40)
- [x] [A.55](pieces/225-A.55-each-beat-asked-about-a-length-offered-and-the-joins.md) Each beat asked about, a length offered, and the joins (M; needs A.54)
- [x] [A.56](pieces/226-A.56-a-beat-reshaped-while-it-is-thought-through.md) A beat reshaped while it is thought through (M; needs A.55, A.15)
- [x] [A.57](pieces/227-A.57-a-conversation-before-each-beat.md) A conversation before each beat (M; needs A.55, A.56)
- [x] [A.58](pieces/228-A.58-a-conversation-before-the-chapter-is-revised.md) A conversation before the chapter is revised (L; needs A.57, A.33, A.34) — built 11 Dec (round 168), for review
- [x] [A.59](pieces/229-A.59-a-conversation-before-a-passage-is-revised.md) A conversation before a passage is revised (M; needs A.57, A.44) — built 11 Dec (round 169), for review
- [x] [A.60](pieces/230-A.60-the-beat-talk-knows-the-story-and-critiques-the-beat.md) The beat talk knows the story and critiques the beat (M; needs A.57)
- [x] [A.61](pieces/231-A.61-a-draft-button-and-a-draft-already-there.md) A draft button, and a draft already there (M; needs A.54, A.55, A.44)

**Phase J. One project, its subprojects** (planned 10 Dec, round 165; [subprojects.md](subprojects.md); in this order; J.11 needs the box and Gemma 4, the rest no model)

*Part 1. The sidebar*
- [x] [J.1](pieces/232-J.1-the-project-as-the-title-its-subprojects-under-it.md) The project as the title, its subprojects under it (M; needs D.10, N.5, G.1) — built 11 Dec (round 170)
- [x] [J.2](pieces/233-J.2-subproject-the-words-the-new-subproject-box-the-right-length.md) "Subproject": the words, the new-subproject box, the right length (M; needs J.1) — built 11 Dec (round 171)
- [x] [J.3](pieces/234-J.3-everything-follows-the-subproject.md) Everything follows the subproject (M; needs J.1) — built 11 Dec (round 172)
- [x] [J.4](pieces/235-J.4-groups-in-the-sidebar.md) Groups in the sidebar (S; needs J.1) — built 11 Dec (round 173)
- [x] [J.4b](pieces/270-J.4b-the-main-tabs-on-two-lines.md) The main tabs on two lines (S; needs J.1, J.3; asked for 11 Dec, decision 37) — built 11 Dec (round 174)

*Part 2. Plots*
- [x] [J.5](pieces/236-J.5-a-plot-for-each-subproject-how-it-is-held-and-stored.md) A plot for each subproject: how it is held and stored (M; needs J.4; stored data) — built 15 Dec (round 202)
- [x] [J.6](pieces/237-J.6-a-plot-for-each-subproject-on-screen-and-for-every-reader.md) A plot for each subproject: on screen and for every reader (M; needs J.5, J.3) — built 15 Dec (round 204)
- [x] [J.7](pieces/238-J.7-linked-plots.md) Linked plots (M; needs J.6, J.4) — built 16 Dec (round 205)
- [x] [J.8](pieces/239-J.8-the-projects-timeline-ties-them-together.md) The project's timeline ties them together (M; needs J.7) — built 16 Dec (round 206)

*Part 3. Across subprojects*
- [x] [J.9](pieces/240-J.9-beside-read-only.md) Beside, read-only (M; needs J.7) — built 16 Dec (round 207)
- [x] [J.10](pieces/241-J.10-what-a-model-reads-from-the-other-subprojects.md) What a model reads from the other subprojects (M; needs J.7, J.8) — built 16 Dec (round 208)
- [x] [J.11](pieces/242-J.11-measured-then-drafting-and-the-critique.md) Measured, then drafting and the critique (M; needs J.10) — built 16 Dec (round 209)

*Part 4. Bring in a project, and the sweep*
- [x] [J.12](pieces/243-J.12-add-a-project-as-a-subproject-the-writing-the-plans-the-plot.md) Add a project as a subproject: the writing, the plans, the plot (M; needs J.5, J.4; stored data) — built 16 Dec (round 210)
- [x] [J.13](pieces/244-J.13-add-a-project-as-a-subproject-its-people-and-its-world.md) Add a project as a subproject: its people and its world (M; needs J.12; stored data) — built 16 Dec (round 211)
- [x] [J.14](pieces/245-J.14-sweep-for-phase-j.md) Sweep for phase J (M, repeatable; last) — swept 16 Dec (round 212)

**Phase T. Settings tuned as it writes** (planned 11 Dec, round 166; [sampling_controller.md](sampling_controller.md); in this order; the chat's reply first; independent of phase J; T.1, T.3 and T.4 run real models, alone)
- [x] [T.1](pieces/246-T.1-the-gauges-the-four-settings-and-the-log.md) The gauges, the four settings and the log (M; needs A.40, L.2, M.1) — built 12 Dec (round 190)
- [x] [T.1b](pieces/251-T.1b-the-switch-and-feedback-questions-in-the-chat.md) The switch, and feedback questions in the chat (M; needs T.1) — built 12 Dec (round 191)
- [x] [T.1c](pieces/269-T.1c-asked-seldom-answered-together-look-over-replies.md) Asked seldom, answered together: Look over replies (M; needs T.1b) — built 12 Dec
- [x] [T.2](pieces/247-T.2-the-environment.md) The environment (M; needs T.1) — built 12 Dec (round 193)
- [x] [T.2b](pieces/252-T.2b-the-per-reply-model-a-bayesian-linear-model-on-structured-features.md) The per-reply model: a Bayesian linear model on structured features (M; needs T.2) — built 12 Dec (round 194)
- [x] [T.3](pieces/248-T.3-explored-offline-and-the-per-reply-policy.md) Explored offline, and the per-reply policy (M; needs T.2b) — built 13 Dec (round 195)
- [x] [T.5](pieces/250-T.5-in-the-app-shadow-then-on-where-it-won.md) In the app: shadow, then on where it won (M; needs T.1b, T.2b, T.3)
- [x] [T.4](pieces/249-T.4-the-per-segment-policy.md) The per-segment policy (M; needs T.3, T.5) — built 13 Dec (round 197): not passed
- [x] [T.6](pieces/268-T.6-voice-as-a-goal-the-interview-and-voice-matched-writing.md) Voice as a goal: the interview and voice-matched writing (M; needs T.5, T.2b, T.1c, X.13b) — round 198: not passed; built, tested, turned on by nothing

**Phase X. The right context, for whatever model is picked** (planned 11 Dec, round 167; [right_context.md](right_context.md); in this order; independent of phases J and T; X.7, X.12 and X.13 run a model, alone)
- [x] [X.1](pieces/253-X.1-the-sweep-every-tasks-request-at-every-size-of-model.md) The sweep: every task's request, at every size of model (M; needs nothing unbuilt)
- [x] [X.2](pieces/254-X.2-the-searchs-test-set-and-its-plain-faults-mended.md) The search's test set, and its plain faults mended (M; needs X.1)
- [x] [X.3](pieces/255-X.3-one-budget-for-every-request-the-reply-first.md) One budget for every request: the reply first (M; needs X.1)
- [x] [X.4](pieces/256-X.4-one-way-in-to-the-search.md) One way in to the search (M; needs X.2, X.3)
- [x] [X.5](pieces/257-X.5-the-writers-word-on-what-was-found.md) The writer's word on what was found (M; needs X.4; **stored data**)
- [x] [X.6](pieces/258-X.6-better-finding-with-no-model.md) Better finding with no model (M; needs X.2, X.4)
- [x] [X.7](pieces/259-X.7-finding-by-meaning-the-writers-choice.md) Finding by meaning, the writer's choice (M; needs X.6; a small embedding model; may be left out) — round 182: built Off and tested with a stand-in; round 201: measured with `bge-small-en-v1.5`, the gate fails (0.802 → 0.700), Off until chosen
- [x] [X.7b](pieces/283-X.7b-an-embedding-model-added-downloaded-and-chosen.md) An embedding model: added, downloaded and chosen, as a local model is (M; needs X.7, L.8, L.9, N.18; a small embedding model) — planned 15 Dec (round 200); built 15 Dec (round 201)
- [x] [X.8](pieces/260-X.8-the-search-tuned-from-the-writers-word.md) The search tuned from the writer's word (M; needs X.5, X.6, T.2b's model) — round 183; T.2b's `posterior.py` built with it
- [x] [X.9](pieces/261-X.9-drafting-and-revising-fitted.md) Drafting and revising, fitted (M; needs X.3, X.4)
- [x] [X.10](pieces/262-X.10-critique-and-checks-fitted.md) Critique and checks, fitted (M; needs X.3, X.4)
- [x] [X.11](pieces/263-X.11-the-chat-the-plot-the-world-and-the-characters-fitted.md) The chat, the plot, the world and the characters, fitted (M; needs X.3, X.4)
- [x] [X.12](pieces/264-X.12-prompts-and-rules-drafting-and-revising.md) Prompts and rules: drafting and revising (M; needs X.9; the box or Gemma 4) — built 12 Dec (round 187)
- [x] [X.13](pieces/265-X.13-prompts-and-rules-critique-checks-and-the-chat.md) Prompts and rules: critique, checks and the chat (M; needs X.10, X.11; the box or Gemma 4) — built 12 Dec (round 188)
- [x] [X.13b](pieces/267-X.13b-prompts-that-carry-a-personality-and-a-voice.md) Prompts that carry a personality and a voice (M; needs X.11, X.12, X.13; the box or Gemma 4) — built 12 Dec (round 189)
- [x] [X.14](pieces/266-X.14-the-phases-sweep.md) The phase's sweep (S; needs all of X; last) — built 14 Dec (round 199)

*Dataset Curation (decision 38)*
- [x] [Y.1](pieces/271-Y.1-dataset-curation.md) Dataset Curation: model training moves to its own tool (M; asked for 12 Dec, decision 38) — built 12 Dec (round 175)

**Phase B. A Studio for each subproject** (planned 12 Dec, round 177; [subproject_studios.md](subproject_studios.md); in this order; B.1 to B.8 need only phase J's first part; B.9 after J.7 and J.10; B.10 needs the box and Gemma 4, the rest no model)

*Part 1. A Studio each*
- [x] [B.1](pieces/272-B.1-a-studio-for-each-subproject-how-it-is-held-and-stored.md) A Studio for each subproject: how it is held and stored (M; needs J.4; stored data) — built 16 Dec (round 213), for review; safe to try since B.2 (round 214)
- [x] [B.2](pieces/273-B.2-every-reader-the-right-studio.md) Every reader, the right Studio (M; needs B.1) — built 16 Dec (round 214), for review
- [x] [B.3](pieces/274-B.3-on-screen-studio-second-in-a-series-a-studio-of-its-own.md) On screen: Studio second in a series, a Studio of its own (M; needs B.2) — built 16 Dec (round 215), for review

*Part 2. A video series from today's Studio*
- [x] [B.4](pieces/275-B.4-a-cards-text-from-any-subproject.md) A card's text from any subproject (M; needs B.2) — built 16 Dec (round 216), for review
- [x] [B.5](pieces/276-B.5-a-video-series-from-the-cards-how-it-is-made.md) A video series from the cards: how it is made (M; needs B.4; stored data) — built 16 Dec (round 217), for review
- [x] [B.6](pieces/277-B.6-the-offer-and-its-preview.md) The offer and its preview (M; needs B.5, B.3; stored data) — built 16 Dec (round 218), for review; gate: part 2

*Part 3. Bring in*
- [x] [B.7](pieces/278-B.7-cards-brought-in-as-a-copy.md) Cards brought in as a copy (M; needs B.3) — built 16 Dec (round 219), for review
- [x] [B.8](pieces/279-B.8-cards-linked.md) Cards linked (M; needs B.7) — built 16 Dec (round 220), for review
- [x] [B.9](pieces/280-B.9-what-the-studios-models-read-from-the-plot-and-the-other-subprojects.md) What the Studio's models read from the plot and the other subprojects (M; needs B.4, J.7, J.10)
- [x] [B.10](pieces/281-B.10-measured-then-on.md) Measured, then on (M; needs B.9; the box and Gemma 4) — built 16 Dec (round 222), for review

*Part 4. The sweep*
- [x] [B.11](pieces/282-B.11-sweep-for-phase-b.md) Sweep for phase B (M, repeatable; last) — swept 16 Dec (round 223), for review

**Phase E. One list, one page, one panel** (planned 15 Dec, round 203; [simple_layout.md](simple_layout.md); after J.14, on the branch you make; in this order; one layout, no second one; no model)

*Part 1. The frame*
- [ ] [E.1](pieces/284-E.1-the-ground-today-written-down.md) The ground: today written down (S–M; needs J.14)
- [ ] [E.2](pieces/285-E.2-the-list-beside-every-screen.md) The list beside every screen (M; needs E.1)
- [ ] [E.2b](pieces/296-E.2b-the-screens-are-rows-of-the-list.md) The screens are rows of the list (M; needs E.2)
- [ ] [E.3](pieces/286-E.3-one-line-of-tools.md) One line of tools (M; needs E.1)

*Part 2. The panel*
- [ ] [E.4](pieces/287-E.4-feedback-holds-the-companion.md) Feedback holds the Companion (M; needs E.1)
- [ ] [E.4b](pieces/297-E.4b-empty-sections-shut.md) Empty sections shut (S; needs E.4)
- [ ] [E.5](pieces/288-E.5-the-chats-head-three-buttons-and-more.md) The chat's head: three buttons and More (S; needs E.1)

*Part 3. The preview*
- [ ] [E.6](pieces/289-E.6-the-preview-what-a-page-will-look-like.md) The preview: what a page will look like (M; can be built at any time)
- [ ] [E.7](pieces/290-E.7-the-preview-tab.md) The Preview tab (M; needs E.4, E.6)
- [ ] [E.7b](pieces/298-E.7b-the-preview-follows-the-typing.md) The preview follows the typing (S–M; needs E.7)
- [ ] [E.8](pieces/291-E.8-the-preview-for-the-other-kinds.md) The preview for the other kinds (M; needs E.7)

*Part 4. Quiet, and done*
- [ ] [E.9](pieces/292-E.9-fewer-standing-words.md) Fewer standing words (S–M, repeatable; needs E.2b, E.4b)
- [ ] [E.10](pieces/293-E.10-find-anything.md) Find anything (M; needs E.2b, E.3; only on your yes to E (c))
- [ ] [E.11](pieces/294-E.11-sweep-for-phase-e.md) Sweep for phase E (M, repeatable; needs all)
- [ ] [E.12](pieces/295-E.12-the-old-drawing-taken-out.md) The old drawing taken out (S–M; a refactor; needs E.11; only after the part 4 gate)

**Phase Z. Articles, op-eds and papers** (planned 17 Dec, round 225; [articles_and_papers.md](articles_and_papers.md); after E.8, in the new frame; one piece a session)

*Part 1. The form of a piece*
- [ ] [Z.1](pieces/299-Z.1-a-form-for-each-part-how-it-is-held.md) A form for each part: how it is held (S–M; needs E.8; touches stored data)
- [ ] [Z.2](pieces/300-Z.2-the-form-on-screen.md) The form on screen (M; needs Z.1)
- [ ] [Z.3](pieces/301-Z.3-every-model-is-told-the-form.md) Every model is told the form (M; needs Z.1)

*Part 2. Journalism*
- [ ] [Z.4](pieces/302-Z.4-the-reporting-and-what-is-not-in-it.md) The reporting, and what is not in it (M; needs Z.2)
- [ ] [Z.5](pieces/303-Z.5-an-article-drafted-from-the-reporting-measured-then-on.md) An article drafted from the reporting: measured, then on (M; needs Z.3, Z.4; the box and Gemma 4)
- [ ] [Z.6](pieces/304-Z.6-each-forms-measures.md) Each form's measures (S–M; needs Z.2)
- [ ] [Z.7](pieces/305-Z.7-the-op-ed-a-reader-who-disagrees.md) The op-ed: a reader who disagrees (M; needs Z.6)
- [ ] [Z.8](pieces/306-Z.8-headlines-suggested-and-a-pitch.md) Headlines suggested, and a pitch (S–M; needs Z.1)
- [ ] [Z.9](pieces/307-Z.9-an-interview-brought-in.md) An interview brought in (M; needs Z.4; a new file beside a project)
- [ ] [Z.10](pieces/308-Z.10-house-style.md) House style (S–M)

*Part 3. Academic writing*
- [ ] [Z.11](pieces/309-Z.11-the-kind-academic-writing.md) The kind: Academic writing (M; needs Z.3; touches stored data)
- [ ] [Z.11b](pieces/317-Z.11b-source-reads-reference-and-a-papers-starting-set.md) "Source" reads "Reference", and a paper's starting set (S–M; needs Z.11)
- [ ] [Z.12](pieces/310-Z.12-references.md) References (M; needs Z.11b; touches stored data)
- [ ] [Z.13](pieces/311-Z.13-citations-and-the-reference-list.md) Citations and the reference list (M; needs Z.12)
- [ ] [Z.14](pieces/312-Z.14-the-papers-package-and-its-export.md) The paper's package and its export (M; needs Z.13)
- [ ] [Z.15](pieces/313-Z.15-a-section-drafted-from-its-notes-and-references-measured-then-on.md) A section drafted from its notes and references: measured, then on (M; needs Z.5, Z.13; the box and Gemma 4)
- [ ] [Z.16](pieces/314-Z.16-checks-for-a-paper.md) Checks for a paper (S–M; needs Z.7, Z.14)

*Part 4. In the frame, and done*
- [ ] [Z.17](pieces/315-Z.17-the-looks-in-the-preview.md) The looks in the Preview (S–M; needs Z.14)
- [ ] [Z.18](pieces/316-Z.18-sweep-for-phase-z.md) Sweep for phase Z (M, repeatable; needs all)

**Phase SP. Speed** (planned 18 Dec, round 226; [speed.md](speed.md); on the main line before phase E's branch, or where you say; one piece a session; no model)
- [ ] [SP.1](pieces/318-SP.1-the-measuring-script-and-todays-figures.md) The measuring script and today's figures (S–M)
- [ ] [SP.2](pieces/319-SP.2-nothing-heavy-loaded-at-start.md) Nothing heavy loaded at start (S; needs SP.1)
- [ ] [SP.3](pieces/320-SP.3-the-results-file-read-once.md) The results file read once (M; needs SP.1)
- [ ] [SP.4](pieces/321-SP.4-no-pause-after-typing.md) No pause after typing (M; needs SP.3)
- [ ] [SP.5](pieces/322-SP.5-a-chapter-opens-at-once.md) A chapter opens at once (M; needs SP.3)
- [ ] [SP.6](pieces/323-SP.6-the-searchs-index-built-after-the-window-answers.md) The search's index built after the window answers (M; needs SP.1)
- [ ] [SP.7](pieces/324-SP.7-plot-shown-again-without-being-built-again.md) Plot shown again without being built again (S–M; needs SP.1)
- [ ] [SP.8](pieces/325-SP.8-sweep-for-phase-sp.md) Sweep for phase SP (M, repeatable; needs all)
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
