# Speed: quick to open, quiet while typing (phase SP)

Planned 18 December 2026. Every session doing an SP piece reads this
file whole before its brief.

## What was asked

The writer, 18 December: "can we look for and plan out some speed
improvements as well?"

So the app was measured first, and the plan is made from what was
found. Nothing here is a guess about where time might go: each piece
names a wait that was timed, the code it was traced to, and the figure
it has to reach.

## What the phase does, in short

Eight pieces, all built by 19 December, and two more that the writer
asked for on 18 December (SP.9 and SP.10; SP.10's last two steps were built
on 20 December). The first builds the measuring script and records the
figures. Six each remove one cause of a wait. The last measures
everything again.

- The app's window is built in about **1.8 seconds**; about one second
  of that is the Studio screen loading the video libraries to answer a
  question whose answer is always the same. (SP.2)
- One stored file, the results of the checks, is read from disk and
  taken apart again **6 times** each time a chapter is opened, **75
  times** while Revise first checks a large project, and again on every
  visit to Revise and to Publish. (SP.3)
- When typing stops there is **a pause of about an eighth of a second**
  in a 5,000-word chapter and of **0.6 seconds** in a 20,000-word one;
  and if the writer stops in the middle of a word, the editor goes on
  checking every second or so for as long as the chapter is open. (SP.4)
- Opening a chapter takes **a third of a second** at 5,000 words, the
  same every time, because the whole chapter is checked before any of
  it is shown. (SP.5)
- Opening a large project takes **nearly half a second** before the
  window answers, most of it building the search's index. (SP.6)
- Plot draws all of its cards again on every visit: **0.1 seconds**
  each time with 80 events, 0.17 with a chapter open. (SP.7)

(Figures corrected by SP.1 on 18 December: the medians of five runs.)

**Nothing looks different, reads differently or is stored differently
when the phase is done.** No feature is turned off, no check is
dropped, and no model is run by any piece.

**Planned 20 December, not built: work kept from one time to the next**
(SP.13 to SP.16). What the app works out from a chapter is kept, in the
app's own folder and never in or beside a project, so that a chapter
that has not changed is not looked at again. See *Work kept from one
time to the next*, after the table of pieces.

## What was measured, and how

On 18 December 2026, on this Mac, first with a script kept outside the
project while planning, then with the script SP.1 built from the method
below, `scripts/measure_speed.py`. Its samples are in
`scripts/speed_samples.py`, its first figures in
[speed_baseline.json](speed_baseline.json).

- **The sample is invented.** The Novel sample from
  `scripts/kind_samples.py` ("Night Shift"), made larger with words
  drawn at random from a fixed list (seed 7). **Small:** 3 chapters of
  600 words, 2 people, 2 events. **Large:** 40 chapters of 5,000 words
  (200,000 words), 60 people, 80 events on the plot.
- **Nothing of the writer's is touched.** A scratch home folder, the
  scratch settings (`WRITINGAID_SCRATCH_SETTINGS`), no model, and the
  harness's `_isolate` (LanguageTool off, no model, no key).
- **No screen.** Qt's offscreen platform. Drawing costs less there
  than on a real screen, so every figure for something that draws is a
  floor, not a ceiling.
- **The window is built as `main.py` builds it,** except that
  `MainWindow._startup_load_project` does nothing, so the project is
  loaded by the script and timed apart.
- **Each figure is the median of five runs,** each in a new process on
  its own copy of the sample, the five samples taking turns.
- **Four things the kept script does that planning's did not,** each
  because it changed a figure:
  - A chapter that was left is really gone. Planning's script never let
    Qt delete the old chapter's editor, so editors already closed went
    on working: that was most of the three pauses it saw after typing.
  - Typing is measured with a stand-in answering for the model that
    judges the flags (it finds nothing). With no model at all the editor
    stops asking after the first try, and most of what a writer with a
    model waits for would be missed. The same with no model is the
    second typing step (`after_start`).
  - The chapters are opened with the results file already full, as a
    book in use has it; and the start (`start_window`) opens the
    project as the first process left it.
  - Each screen is shown three times: twice before any chapter is open
    (planning's way, and what the targets are judged on), and once with
    a chapter open, when its side panel moves there too.
- **Where the time goes** was found with Python's profiler, one step
  at a time. The profiler slows the code it watches, so its totals are
  larger than the timed figures; it is used for the shares, not the
  sizes.

### The figures (milliseconds unless said)

| Step | Small | Large | Large, ordinary sentences |
|---|---|---|---|
| The app's code loaded (`import src.ui.main_window`) | 285 | 281 | 287 |
| **The window built** (`MainWindow()`) | 1,826 | **1,817** (1,781 to 1,894) | 1,856 |
| Memory in use when the window is built | 473 MB | 473 MB | 473 MB |
| Python modules loaded by then | 3,285 | 3,285 | 3,285 |
| The project read from disk (`WriterProject.load_project`) | 10 | 24 | 26 |
| **The project put into the window** (`_load_project_into_ui`) | 68 | **471** (468 to 482) | 484 |
| The results file, when Revise has checked the book | 69 KB | 2.0 MB | 2.8 MB |
| The first chapter opened | 212 | 375 | 377 |
| **Another chapter opened** | 195 | **329** (319 to 331) | 331 |
| The first chapter opened again | 194 | 325 | 327 |
| The results file read, opening another chapter | 6 times, 1.5 | 6 times, 38 | 6 times, 44 |
| The longest pause in the four seconds after a chapter opens | 97 | 129 | 175 |
| A key typed in the middle of a chapter: median, nine in ten, worst | 6.5, 7.7, 17 | 4.4, 6.9, 11 | 2.7, 4.8, 6.7 |
| **Work in the six seconds after typing stops**; its longest pause | 193; 97 | **291; 128** | 261; 120 |
| The same with no model set up | 83; 12 | 165; 26 | 145; 32 |
| Work in the ten seconds after those, nothing typed | 175 | 240 | 178 |
| **Plot** shown: first, second; with a chapter open | 109, 54; 119 | **182, 96; 165** | 184, 95; 170 |
| **Revise** shown: first, second; with a chapter open | 103, 44; 90 | 104, **488; 473** | 105, 529; 522 |
| Revise's first check of the book: how long it goes on; the window busy; longest pause | 0.3 s; 166; 30 | **17 s; 8,223; 448** | 30 s; 14,604; 488 |
| The results file in that time: read, written | 26 times, 5 times | **75 times (225), 11 times** | 81 times (300), 10 times |
| **Publish** shown: first, second; with a chapter open | 35, 26; 25 | 87, **92; 84** | 101, 95; 94 |
| Studio, Characters, World, Visuals, Attributions shown again | 11 to 17 | 10 to 19 | 11 to 18 |
| Prose Profile shown again; with a chapter open | 13; 156 | 12; **366** | 11; 359 |
| The project saved (`save_project`); from the window (`_save_project`) | 8; 10 | 32; 24 | 32; 25 |
| One full `gc.collect()` with everything open | 47 | 35 | 37 |

These are SP.1's medians of five runs, in place of planning's single
runs; every figure with its lowest and highest is in
`speed_baseline.json`. Where they moved by more than a tenth: opening
the large project (from 346 to 365 up to 471), Plot (from 281 to 289
and 169 to 174 down to 182 and 96), Revise shown again (from 100 to 123
up to 488, because planning showed it before its check had finished),
Publish shown again (from 75 to 77 up to 92), a key typed (from 6.8 down
to 4.4) and what follows typing (from 830 to 980 down to 291, and the
longest pause from 255 down to 128, for the reasons above). Planning's
"154 times in the seconds after the first chapter opens" was Revise's
check of the whole book still going on: a chapter opened on its own is
followed by 3 readings.

### The same steps with one thing changed, to see what it is worth

| Changed | The window built | Memory | Modules | `gc.collect()` |
|---|---|---|---|---|
| As it is | 1,928 to 1,949 | 477 MB | 3,328 | 36 to 39 |
| The Studio's first backend found without asking every backend | **974** | 229 MB | 1,351 | 10 to 12 |

With that one change `torch`, `diffusers`, `numpy` and `sympy` are not
loaded at all when the window is built. Nothing else was changed for
this run. (Planning's single runs, not measured again by SP.1.)

## Where the time goes

(Planning's account, its figures under the profiler. SP.1's corrections
are marked; the medians are in the table above.)

**1. The window (SP.2).** `VideoStudioWidget.__init__`
(`src/ui/video_studio/studio_widget.py`) sets
`self._current_backend = default_backend()`.
`registry.default_backend()` calls `available_backends()`, which asks
**every** video backend `is_installed()`. `LtxVideoBackend._has_diffusers`
answers by importing `diffusers`, which imports `torch` (1,048
modules) and `sympy` (419). The answer is then thrown away:
`default_backend()` returns the first installed backend, and the first
in `_BACKENDS` is `PlaceholderBackend`, which is always installed.
`default_image_backend()` can do the same through
`available_image_backends()`. About one second and 248 MB, on every
start, for a writer who may never open Studio.

The 0.97 seconds that remain build the window's widgets (930
`addWidget` calls). That is left alone: see *Looked at and left
alone*.

**Before the window (SP.1 found).** `main.py`'s `check_required_packages`
imports `huggingface_hub` and `transformers` to see that they are
installed: **530 to 540 ms** on every start, before anything else is
loaded. So `transformers` is loaded at the start whatever the Studio
does. `importlib.util.find_spec` would answer without loading. The
whole start with the large project: 542 (that check), 272 (the code),
30 (the application), 2,230 (the window with the project in it) and 42
until it answers: 3.1 seconds.

**2. The results file (SP.3).** The results of the checks are kept
beside the project in `<project>.readiness.json`.
`readiness_state.load(project)` reads and parses the whole file on
every call, and it is called from 37 modules. Opening a chapter calls
it 6 times (`chapter_stages.stages` four times, through
`companion_panel.refresh_stage`, `companion_stage_sections.closed`
and `chapter_stage_ui.header_html`). Revise's second showing has some of it
(6 parses, 82 of 488); **the rest is the scorecard drawn again**
(`ScorecardWidget.set_project` → `_render_report`): under the profiler
314 of 425 is `_mark_row`, which sets the font and colours of every
chapter's heading in the grid one by one, and 102 is `_fill_grid`.
Publish's is most of it (6 parses, 58 of 92, through
`publishing_route.RouteForm.refresh`). The editor asks
`spelling_auto.mode(project)` for every word it does not know, and
each asking looks the file up on disk (9,948 times in 200 keys).

In SP.1's large sample the file is 2.0 MB, and in the same sizes of
ordinary sentences 2.8 MB (50 and 70 KB a chapter; planning's nonsense
text made 3.5 MB). So ordinary sentences do not make it smaller, as
planning supposed; these are put together from a few dozen patterns, and
a real book repeats itself less. The count of reads is the same whatever
its size.

**3. After typing stops (SP.4).** *Corrected by SP.1:* one review
runs, about four seconds after the last key (128 at 5,000 words, 611 at
20,000); the small pauses about every 0.8 seconds (14 to 30 each) are
the loop described under *Found while building*. Planning's account,
which had the reviews of chapters already closed in it: in the six
seconds after 200 keys, under the profiler: `_start_repetition_review` four times (683), of
which `gc.collect()` six times (328) and
`OveruseDetector.review_items` three times (316);
`_start_flag_review` (199); `ManuscriptEditor._update_readability`
four times (165: `proofing.readability` counts the syllables of the
whole chapter each time); the Companion's `scan_paragraphs` and
`set_chapter` (99); the results file (86, SP.3's).

`review_items` runs one regular-expression search of the whole chapter
for each repeated word, and `overuse._sentence_at` runs eight
`find`/`rfind` searches for each place, with no limit on how far they
look (5,210 calls, 300). The sample has no "?" or "!", so each search
for one runs to the end of the chapter: the worst case, and a real one
for a chapter that has none.

The `gc.collect()` calls are there for a reason (they stop Python
clearing Qt objects on a worker's thread, which crashed). They stay.
They cost 36 to 39 each today and 10 to 12 once SP.2 is built, because
the collector no longer has `torch`'s objects to walk.

**4. Opening a chapter (SP.5).** `ManuscriptEditor._on_chapter_selected`
builds a new `ChapterEditor` each time (397 under the profiler): its
`_init_ui` (96), then `_load_chapter` (300), of which
`EnhancedTextEditor.do_initial_check` (180: every paragraph is
checked before the page is shown; `editor_flags.paragraph_flags` is
110 of it), `companion_panel.chapter_loaded` (77), a `gc.collect()`
(48), readability worked out twice (43), and the results file six
times (52). The project is also saved (`_auto_save_project`, 29),
which is right and stays.

**5. Opening a project (SP.6).** Of `_load_project_into_ui`'s 360,
`_init_rag_system` is 265: `EnhancedRAGSystem.rebuild_index` →
`_build_graph` → `KnowledgeGraph.score_cooccurrences` (253), which
searches every chapter for every name. Nothing on screen needs the
index when a project opens.

**6. Plot (SP.7).** `PlotTimelineWidget._render` builds every
`_EventCard` again each time Plot is shown (160 cards for two
showings of 80 events; 1,648 style sheets set), whether or not
anything changed.

**Typing itself is not slow.** A key costs 7 to 10 ms, under one
frame of the screen (16 ms). It highlights 2.7 paragraphs a key (532
`highlightBlock` calls for 200 keys: the paragraph is checked again
when the cursor moves); SP.4 looks at that, as a small thing. (SP.1: 2.7
to 6.5 ms a key, and 2.6 paragraphs, 518 for 200 keys.)

## The targets

On the large sample, on this Mac, the median of five runs of SP.1's
script with nothing else running. *Today* is SP.1's baseline of 18
December. The script prints this table at the end of every run.
**The last column is SP.8's sweep, 19 December, with everything built:**
eleven met, three missed. Then come SP.9's three rows, with SP.8's figure
under *Today*, and SP.10's six, with the figure just before it.

| What | Today | Target | Piece | Now (SP.8) |
|---|---|---|---|---|
| The window built | 1,817 | **1,100 or less** (SP.2: 890) | SP.2 | 817 |
| Memory when the window is built | 473 MB | **260 MB or less** (SP.2: 224) | SP.2 | 224 MB |
| `torch`, `diffusers`, `transformers`, `sympy` loaded before the writer asks for a picture, a video or an on-device model | yes (`transformers` by `main.py`'s own check) | **no** (SP.2: none) | SP.2 | none |
| The results file parsed, opening another chapter | 6 times | **once at most, and not at all if it has not changed** (SP.3: 0) | SP.3 | 0 times |
| The results file parsed, while Revise first checks the book | 75 times for 11 writes (6.8 a write) | **once for each time it is written** (SP.3: 11 for 11) | SP.3 | once a write |
| Revise shown again | 488 (the file is 82 of it) | **30 or less** (more than the file: SP.1 (b), checklist section 3) (SP.3: 463; SP.7: **78, missed**; the rest is the check it starts) | SP.3 | **83, missed** (40 to 87) |
| Publish shown again | 92 (the file is 58 of it) | **30 or less** (SP.3: 37; SP.7: 22) | SP.3 | 27 |
| The longest pause after typing stops | 128 | **50 or less** (SP.4: 32) | SP.4 | 32 |
| Work in the six seconds after typing stops | 291 | **300 or less** (met already: it must not rise) (SP.4: 116) | SP.4 | 113 |
| A key typed: median, worst | 4.4, 11 | **no worse** (SP.4: 3.1, 8.1) | every piece | 3.0, 7.9 |
| Another chapter opened, 5,000 words | 329 | **150 or less** (SP.5: **212, missed**; about 105 is building the editor) | SP.5 | **207, missed** |
| Another chapter opened, 600 words | 195 | **100 or less** (SP.5: **166, missed**; the same 105) | SP.5 | **163, missed** |
| The project put into the window | 471 | **120 or less** (SP.6: 108; longest pause after, 28) | SP.6 | 98; the index, 352, comes after |
| Plot shown again | 96 | **30 or less** (SP.7: **30.7, missed**) | SP.7 | 28 (27 to 36): at its target, not under it |
| Plot shown the first time | 182 | **150 or less** (SP.7: 107) | SP.7 | 100 |
| Feedback shown the first time in a chapter | 334 | **80 or less** | SP.9 | (SP.9) **80.2, missed** (67 to 87) |
| Feedback shown again | 427 | **30 or less** | SP.9 | (SP.9) 12 |
| The longest pause in the second after that | 385 | **16 or less** | SP.9 | (SP.9) 10 |
| Pauses over 50 ms while Revise first checks the book | 20 (19 to 22) | **none** | SP.10 | (SP.10) none |
| The longest pause in that check | 185 | **50 or less** | SP.10 | (SP.10) 46 |
| The same, one chapter of 20,000 words | 530 (129 to 530) | **60 or less** | SP.10 | (SP.10) 56 |
| Prose Profile the first time in a run, a chapter open | 2,477 | **200 or less** | SP.10 | (SP.10) 128 |
| Prose Profile after the chapter changed | 386 | **120 or less** | SP.10 | (SP.10) 89 |
| The same, 20,000 words | 1,482 (1,013 to 1,493) | **300 or less** | SP.10 | (SP.10) 154 |

| Another project chosen, until the window answers (the sample `big_world`) | 172 | **150 or less** | SP.12 | (SP.12) 112 |
| The longest pause in the ten seconds after that | 11 | **50 or less** | SP.12 | (SP.12) 11 |

**SP.17's** (20 December; before is `SP.17 before`, the same day, with
`--chapters`; the figure after is the record `SP.17`, and in brackets an
earlier measuring of the same code but one line):

| What | Before | Target | Now |
|---|---|---|---|
| Another chapter opened, 5,000 words | 212.5 | 120 | **121.0, missed** (110.0) |
| Another chapter opened, 600 words | 178.9 | 80 | **87.8, missed** (84.3) |
| A chapter chosen before the next editor is ready, 5,000 words | 176.2 | no more | **180.4, missed** (177.1) |
| The longest pause after a chapter opens | 38.9 | 50 | 43.4 (40.4) |
| A key typed: median, worst | 2.4, 6.4 | no worse | 2.4, 6.7 (2.4, 5.6) |
| A switch of subproject | 253.7 | no more | **261.6, missed** (256.3) |
| Memory with an editor waiting | 423.9 MB | said | 434.5 MB: about 10 MB |

**SP.10's steps 5 and 6** (20 December; both figures from the same day):

| What | Before | Target | Now |
|---|---|---|---|
| The first search after opening | 911 | 200 | **22** (14 to 23) |
| The first search after an edit | 447 | 120 | **57** (53 to 60) |
| Revise shown again | 66 (47 to 69) | 50 | **33** (30 to 40) |
| Revise shown after typing, hybrid | 74 | 120 | **43** (43 to 48) |

**PC.4's** (21 December; `--prose`, the large sample's 41 parts measured
afresh with its first chapter open; before is `PC.4 before`, after `PC.4`,
both the same day; `--slow` under `PC.4 before slow` and `PC.4 slow`):

| What | Before | Target | Now | Now, `--slow` |
|---|---|---|---|---|
| The whole project, from the choice to the last part in | 1,072 | said | 1,062 | 7,129 |
| The longest pause on the window's thread meanwhile | 35.4 | 50 | 33.2 | **455, missed** (306 before; see *Found while building*) |
| Memory at the peak over before | 0.2 MB | 30 MB | 0.1 MB | 0.2 MB |
| Stopped halfway: from Stop to the run's end | 23.6 | 100 | 23.0 | **118, missed** (131 before) |
| Parts measured after Stop | 1 (the one under way) | none begun | 1 | 1 |

**SP.18's** (21 December; `--kept-full`, five runs, every sample; before
is `SP.16`; now is `SP.18 before`, no app code having changed):

| What | SP.16 | Target | Now |
|---|---|---|---|
| The search's first index at a start, large | 219.6; 10 counted | 263; 10 | 228.0; 10 |
| Flags worked out when a chapter opens at a start | 0 | 0 | 0 |
| The five seconds after that, small | 47.8 | 57, or SP.17's share said | **198.5**; 51.7 with SP.17's editor off |
| Prose Profile after a start, large | 139.4 | 167 | **294.0, missed** (PC.1's whole subproject; SP.18b) |

**SP.18b's** (22 December; Prose Profile counts only what it shows; five runs;
before is `SP.18b before` with `--kept-full` and `SP.18b before prose` with
`--prose`, the same day; after, `SP.18b` and `SP.18b prose`):

| What | Before | Target | Now |
|---|---|---|---|
| Prose Profile after a start, large | 290.2 | 167 | **154.1** |
| The whole large project, to the last part in (`--prose`) | 1,077.7 | said | **539.4** |
| The open chapter's own figures at a start, large | 119.2 | no worse | 107.1 |

**SP.8c's sweep** (22 December; every figure again, `--kept-full`, five runs,
every sample; record `SP.8c`; *before* is `SP.18b`, or `SP.18 before` for the
rows of samples SP.18b did not measure). **23 of the script's 28 targets met,
5 missed;** `--compare --against SP.18b`: **no slower**.

| What | SP.8 (19 Dec) | Before | Target | Now (SP.8c) |
|---|---|---|---|---|
| The window built | 817 | 904.8 | 1,100 | 902.1 |
| Memory when the window is built | 224 MB | 233.6 MB | 260 MB | 233.6 MB |
| Heavy libraries loaded by then | none | none | none | none |
| The results file parsed, another chapter; while Revise checks, a write | 0; 1 | 0; 1 | 1; 1 | 0; 1 |
| Revise shown again | 83 | 35.8 | 30 (SP.10's one check a visit: 50) | **36.4, missed** (50: met) |
| Publish shown again | 27 | 24.7 | 30 | 25.5 |
| The longest pause after typing stops; the work in those six seconds | 32; 113 | 40.6; 119.5 | 50; 300 | 40.8; 120.8 |
| A key typed: median, worst | 3.0, 7.9 | 2.4, 7.1 | no worse | 2.4, 6.9 |
| Another chapter opened, 5,000 words | 207 | 118.8 | 150 (SP.17's 120) | 120.2: met (**SP.17's missed by 0.2**) |
| Another chapter opened, 600 words | 163 | 87.2 | 100 (SP.17's 80) | 88.4: met (**SP.17's missed**) |
| The project put into the window | 98 | 125.1 | 120 | **124.2, missed** |
| Plot shown again; the first time | 28; 100 | 27.0; 101.8 | 30; 150 | 27.5; 102.7 |
| Feedback shown the first time in a chapter | 333 (SP.9: 80.2) | 82.8 | 80 | **80.4, missed** |
| Feedback shown again; the longest pause after | 427; 385 | 15.4; 0 | 30; 16 | 14.2; 0 |
| Revise's first check of the large book: pauses over 50; the longest | | 1; 60.6 | none; 50 | **1; 59.9, missed** |
| The same, one chapter of 20,000 words | | 56.5 | 60 | 57.7 |
| Prose Profile the first time, a chapter open; after a change; 20,000 words | | 107.1; 73.4; 156.5 | 200; 120; 300 | 106.5; 73.8; 99.0 |
| Revise after typing, hybrid | 188 | 44.3 | 120 | 40.5 |
| The first search after opening; after an edit | 896 | 20.8; 57.4 | 200; 120 | 19.5; 56.8 |
| Another project chosen (`big_world`); the longest pause after | | 142.9; 14.4 | 150; 50 | 142.4; 12.4 |
| The search's first index at a start, large (SP.18) | | 228.0 | 263 | 226.6 |
| Prose Profile after a start, large (SP.18) | | 154.1 | 167 | 156.3 |
| The whole way through: large, small, hybrid (seconds) | 2.8, 2.9, 2.5 | 2.72, 2.68, 2.47 | said | 2.72, 2.65, 2.48 |

Against `SP.18 before`, one figure more than a fifth worse (Revise's check, its
longest pause, 49.9 → 59.9: SP.17's 3 and SP.18b's 1, the machine); against
`SP.16`, 23: what SP.17's editor built ahead adds after each chapter opens
(SP.18's 2), and SP.18's four, whose causes are under *Found while building*,
SP.8c. Against `SP.10b` 313 are listed, nearly all of them counts that record
did not yet have (SP.13's splits, counted from nought); not a comparison.

**SP.19's** (22 December; opening a large project back under 120 ms; five runs,
`--kept-full`, the samples large and small; before is `SP.19 before`, after
`SP.19`, the same day):

| What | SP.8c | Before | Target | Now |
|---|---|---|---|---|
| The project put into the window, large | 124.2 | 124.9 | 120 | **102.4: met** |
| The same, small | 70.5 | 62.0 | no worse | 51.6 |
| The window with the last project in it at a start, large | | 1,007.9 | no worse | 981.7 |
| Plot shown the first time; again | 102.7; 27.5 | 103.3; 27.0 | no worse | 103.0; 28.2 |
| Feedback shown the first time in a chapter | 80.4 | 80.2 | 80 | **82.5, missed** (as before) |

**SP.20's** (22 December; the spelling setting worked out once a check;
five runs, `--kept-full`, the samples large and small; before is `SP.20
before`, after `SP.20`, the same day):

| What | SP.19 | Before | Target | Now |
|---|---|---|---|---|
| Another chapter opened, 600 words | 84.6 | 85.8 | 80 (SP.17's) | **90.4, missed** (its flags 9.0 → 8.9; the spread) |
| Another chapter opened, 5,000 words | 118.4 | 119.0 | 120 (SP.17's) | 119.5 |
| 60 keys at a chapter's start, the flags: small; large | | 78.0; 56.4 | less | 73.2; 56.8 |
| 200 keys in the middle, the flags: small; large | | 262.6; 149.2 | less | 252.2; 151.0 |
| A key typed, large: median, worst | 2.4 | 2.4, 7.1 | no worse | 2.4, 7.4 |

In SP.10's first run Plot shown again was 34 (of 30) and Feedback the first time
84 (of 80); on 20 December they were 27 and 70.

A piece that misses its target says so, with its figure and the
reason, and is marked `[~]`. It does not reach the figure by turning
something off.

## The dangers

1. **A remembered answer that is out of date.** The results file is
   written by this window, by a second window (`main.py`'s
   `open_tool` builds another `MainWindow`), and by work in the
   background. A copy kept in memory that misses a write shows the
   wrong stage; worse, a caller that changes an old copy and saves it
   writes over newer results (rule 15). *SP.3: a copy is used only
   while the file's time and size are what they were when it was
   read; this process's own save drops the copy; a caller that will
   change and save gets a fresh read, never the shared copy.*
2. **A shared copy changed by a reader.** `load` hands back a
   dictionary, and some callers add to it. If two callers hold the
   same object, one's change shows up in the other's. *SP.3: the
   shared copy is for reading only, and the tests hand it out in a
   form that raises if anything writes to it.*
3. **Work put off that never happens.** A chapter highlighted a
   screenful at a time is half-checked if the writer acts before it
   is finished: Fix all, the counts in Review, the flag judge, a jump
   to a flag. *SP.5: every reader of the flags finishes the pass
   first; the piece lists them all.*
4. **An index not ready when it is asked.** A search, a chat or a
   draft asked for in the first second after a project opens must not
   be answered from an empty index, and no prompt may get less
   context than it does today (`right_context.md`; the search's score
   in `retrieval_baseline.json`). *SP.6: whoever asks before it is
   ready waits for it; nothing is answered from part of an index.*
5. **Background work landing where it no longer belongs.** The
   project was closed, another subproject was opened, the window is
   gone. *Every result is checked against what is open before it
   lands; a test closes the window first.*
6. **A crash brought back.** The `gc.collect()` before each worker
   starts stops Qt objects being cleared off the main thread. *No
   piece removes one, and no piece adds a thread that makes or frees
   Qt objects.*
7. **A library that is missing.** When `torch` or `diffusers` is
   loaded later, a missing or broken install is found later too.
   *SP.2: the same words, in the same place (the Studio's own notes
   and its Install box), as today; never an error box at some new
   moment.*
8. **A screen not drawn again when it should be.** Plot draws from
   the events, the acts, the subproject that is open (J.6), the
   plots it is linked to (J.7), the theme, the kind's words and its
   width. *SP.7: the stamp that says "nothing changed" is made from
   all of them, and a test changes each one.*
9. **A test that passes on a quiet machine and fails on a busy one.**
   *Tests count: calls, parses, cards built, modules loaded. Only the
   script measures time.*
10. **The wrong thing measured.** Offscreen drawing is cheap; the
    profiler distorts; nonsense text makes the results file large and
    has no question marks. *SP.1 adds a sample of ordinary sentences
    and a 20,000-word chapter; the last gate is the writer trying
    their own project.*
11. **A thread that does not help.** Python runs one thread at a
    time. Moving a search of the whole book to a thread can leave the
    window just as stuck. *Pauses are measured, not only totals.*
12. **Phase E and phase Z undo it.** They redraw the frame and add
    screens. *Their sweeps (E.11, Z.18) run the script and compare
    with `speed_baseline.json`; SP.8 can be run again at any time.*
13. **A stored file that changes.** *No piece changes what is
    written, when, or in what order. A test opens the sample, types,
    saves and closes, and compares every file beside the project,
    byte for byte, with the same steps before the piece.*

## The rules every SP piece follows

1. **Measured before and after,** with `scripts/measure_speed.py`, on
   the same sample, the median of five runs, with no tests, harness
   or model running. Both figures go in the Outcome and in
   `speed_baseline.json`.
2. **One cause a piece.** Something else found on the way is written
   under *Found while building* below, with its figure, and left.
3. **Nothing looks or reads differently.** The harness's counts are
   unchanged, and the flags the editor shows for the sample are the
   same set as before (a test compares them).
4. **Nothing is stored differently** (rule 11, danger 13).
5. **No write is dropped, put off or moved** (rule 15). Fewer writes
   of the same file are made only with proof that its final bytes are
   the same.
6. **What is put off is finished.** A piece that moves work later
   names everything that needs it and makes each one wait for it.
7. **A remembered answer is tested by changing what it was made
   from:** in this window, in a second one, and on disk.
8. **No `gc.collect()` is removed,** and nothing made or freed by Qt
   is touched off the main thread. Background work goes through
   `src/ui/background.py` and is checked before it lands.
9. **Tests count; they never time.**
10. **No model, invented projects only,** never the writer's
    projects, never alongside the tests.
11. **Call lines only** in `main_window.py`, `manuscript_editor.py`,
    `enhanced_text_editor.py`, `studio_widget.py` and
    `plot_manager.py` (each over 3,000 lines). New code goes in new,
    small modules.
12. **A target missed is said,** and the piece is `[~]`.

## Where it is built

On the main line, before the branch for phase E is made: none of the
seven building pieces draws anything differently, so phase E and
phase Z then start from the faster app and their sweeps keep it so.
If the branch already exists when the writer asks for a piece, it is
built where the writer says. A session runs
`git branch --show-current`, writes the answer in its Outcome and
never changes git state.

One piece a session, in the order below. SP.3 comes before SP.4 and
SP.5 because both are measured with the results file read once.

## The pieces

| Piece | What | Size | Needs |
|---|---|---|---|
| SP.1 | The measuring script and today's figures | S–M | — |
| SP.2 | Nothing heavy loaded at start | S | SP.1 |
| SP.3 | The results file read once | M | SP.1 |
| SP.4 | No pause after typing | M | SP.3 |
| SP.5 | A chapter opens at once | M | SP.3 |
| SP.6 | The search's index built after the window answers | M | SP.1 |
| SP.7 | Plot shown again without being built again | S–M | SP.1 |
| SP.8 | Sweep for phase SP | M, repeatable | all |
| [SP.9](pieces/326-SP.9-the-feedback-tab-shown-without-a-wait.md) | The Feedback tab shown without a wait (asked for as "the Companion tab": SP.8 found which tab it is) | S–M | SP.8 |
| [SP.10](pieces/327-SP.10-what-is-left-of-the-other-waits.md) | What is left of the other waits: Revise's first check of a large book, Prose Profile; with a yes, one check a visit (SP.7 (a)) and the first search (SP.6 (a)) | M | SP.8, best after SP.9 |
| [SP.12](pieces/329-SP.12-changing-projects-without-a-wait.md) | Changing projects without a wait: the last project's chapter let go, pictures read after the screen is there, a screen that is not filled never saved from | M | E.13 |
| [SP.13](pieces/356-SP.13-the-store-for-kept-work-and-what-it-would-save.md) | The store for kept work, and what it would save: what is worked out again timed step by step; the one way to keep work from one time to the next, with no user yet (*Work kept from one time to the next*, below) | M | SP.10 |
| [SP.14](pieces/357-SP.14-a-chapter-that-has-not-changed-keeps-its-marks.md) | A chapter that has not changed keeps its marks: only the paragraphs that changed are checked | M | SP.13 |
| [SP.15](pieces/358-SP.15-a-chapters-figures-kept.md) | A chapter's figures kept: the counts made after a chapter opens, and Prose Profile's | S–M | SP.13; PC.1 if it is built |
| [SP.16](pieces/359-SP.16-the-searchs-index-kept-between-runs.md) | The search's index kept between runs: only the passages that changed are counted | M | SP.13 (the writer said yes to SP.13 (b), 20 Dec) |
| [SP.17](pieces/360-SP.17-the-chapters-editor-built-ahead.md) | The chapter's editor built ahead: the next editor made in quiet moments, empty; each editor still used for one chapter, once (*The chapter's editor built ahead*, below) | M–L | SP.5, SP.12, E.4 |
| [SP.19](pieces/380-SP.19-opening-a-large-project-back-under-120-ms.md) | Opening a large project back under 120 ms: Plot's marks for a point of change read once a drawing, the Companion with no chapter built when first shown (question SP.8c (a)) | S | SP.8c |
| [SP.20](pieces/381-SP.20-the-spelling-setting-worked-out-once-a-check.md) | The spelling setting worked out once a check, not once for each unknown word (question SP.8c (b)) | S | SP.8c |

## Work kept from one time to the next (planned 20 December)

Every session doing SP.13 to SP.16 reads this section as well as the
rest of the file. Its rules stand beside the twelve above; where they
say more, they hold.

### What was asked

The writer, 20 December: "is there a way to store chapter metadata
moving forward to avoid looking at every paragraph and only look at
changes? Reading everything six times is crazy. What about saving the
index and cache things if a user's resources allow? Ensure backwards
compatibility."

### What is already so

So that no session builds one of these twice:

| What | Since | How |
|---|---|---|
| The results file is read 0 times when a chapter opens, and once for each time it is written | SP.3 | `read_cache`: kept in memory until the file changes |
| Only the first screenful of a chapter is checked before the page shows | SP.5 | `first_check`: the rest in turns of 8 ms |
| Typing checks only the paragraph typed in and the ones the cursor leaves (2.6 a key) | always; SP.4 | `highlightBlock`; `after_typing` |
| Revise checks a chapter again only when its text has changed, from one run of the app to the next | 1.2b | each chapter's results are stored with a hash of its text in `<project>.readiness.json` |
| Search by meaning embeds a text once | X.7 | vectors on disk in `~/.creativeos/meaning/`, by a hash of the text |
| After an edit the search counts only the passages that changed, within one run | SP.10 | each passage's words and names kept in memory by its text |
| Prose Profile measures a part once while its text is the same, within one run | planned, PC.1 | figures in memory by a hash of the text |

### What is still worked out again

From `speed_baseline.json`, the record `SP.10b` (20 December; medians of
five runs; the large sample unless said). No new timing was taken for
this plan: a model run of another session was going on, and the script
rightly refuses to measure beside one. SP.13 takes the splits that are
missing.

| What | When | How long | How it is felt |
|---|---|---|---|
| The marks under the words of a chapter | every time a chapter opens, the same one again in the same run too | 46 ms after the page is shown at 5,000 words (248 less 202); 297 at 20,000 (573 less 276) | not as a wait: in turns of 8 ms, the longest pause 41 |
| … the first screenful of them | before the page shows | 25 to 29 paragraphs, 8.9 ms of the 214 at 5,000 words; 40 paragraphs, 15 ms of 289 at 20,000 (SP.13); after a start, 13.5 and 45 ms (the first in a run) | part of the wait |
| The rest of what follows a chapter's opening (repeated words counted, readability, the Companion's look, the grammar request) | every time a chapter opens | SP.13, 5,000 words: the rest of the marks 26 ms (108 paragraphs), repeated words counted 6.3 (35 at 20,000), the Companion loaded 6 and its look 4.5, the grammar request 11.5, readability 1.9 (6 at 20,000). At 20,000 the rest of the marks is 142 ms (983 paragraphs). The same chapter again in one run costs the same: 8.4 + 26.0 ms of marks | not as a wait: longest pause 37 to 40 |
| The search's index | every time a project opens | ready 472 ms after the project is on screen; 62 to 69 in a small project. SP.13 (486 ms at a start): pairs of names scored 324, the tables' ranks 77, the tables' words 52, words counted 10 (903 passages), passages cut 5, the graph 0.4 | not as a wait unless a search is asked for in that half second: longest pause 26 |
| Prose Profile's figures for the whole book | its first showing in each run | 394 ms of work | not as a wait: longest pause 24 |
| The chapter's editor, built from nothing | every time a chapter opens | about 105 ms of the 202 | **the wait itself.** It is not work on the text, so there is nothing to keep: question SP.5 (a) |
| The window and the app's code | every start | 906 and 257 ms | the wait at start. Not work on the text: SP (c) |

**What this means.** On this Mac, kept work takes nothing from the
start and at most a few tens of milliseconds from the wait for a
chapter. What it takes away is work done in the background: about a
quarter of a second for each chapter opened, half a second for each
project opened, and 0.4 seconds for Prose Profile. On a slower computer
each of those is several times longer, and the pauses with them; that
has not been measured, because there is no slow computer to measure on.
SP.13 runs the script a second time held to the Mac's slow cores as a
rough stand-in.

### The store

One module, `src/data/kept_work.py`, with no Qt, is the only way work
is kept from one time to the next. No piece writes a kept file of its
own.

- **Where.** The app's own folder, `~/.creativeos/kept/<project
  key>/`, the key being `meaning.project_key` (a hash of the project's
  path), as the vectors of Search by meaning are kept (X.7). **Nothing
  is written in or beside a project.** A project not yet saved has no
  key: its work is kept in memory only. (Question SP.13 (a).)
- **What a kept thing is.** Plain JSON: numbers, places, kinds, short
  words of the app's own. Never a pickled object, and never a sentence
  of the writer's.
- **How it is found.** By what it was made from: `get(project, kind,
  made_from)` and `put(project, kind, made_from, value)`. `made_from`
  is every input of the work, as strings: the hash of the text
  (`readiness.text_hash`), and a stamp of everything else the answer
  depends on. The file's name is a hash of `kind` and `made_from`.
  Nothing is ever looked up by a file's time, a chapter's name or its
  number.
- **The code is part of what it was made from.** Each kind names the
  source files that work it out; a hash of those files' bytes, taken
  once in a run, goes into `made_from`. So a change to a check in a
  later version, or in the copy being built beside the tested copy,
  finds none of the older work, and nobody has to remember to raise a
  number. Where the source cannot be read (a packaged app), the app's
  version stands in.
- **In memory first.** `get` answers from memory when it can, so the
  same chapter opened again in one run costs no file at all. The disk
  is behind it, and only when the machine has room (below).
- **Written safely and never in the way.** A temporary file swapped
  in; one small file for each chapter and kind, so no two writers
  share a file and nothing needs a lock. `put` is asked for in a quiet
  turn after the work is done (`soon`, or `background`), never between
  the writer's click and a save, and never while a project closes.
- **Not understood is not there.** A file that is missing, cut short,
  not JSON, of another kind or made from something else is answered as
  "nothing kept", and the work is done as today. A damaged file is
  removed. A file this copy of the app did not make is left alone. No
  box is ever shown for the store, and `safe_store`'s "set aside" is
  not used: that is for the writer's files, and nothing here is the
  only copy of anything.
- **Kept within bounds.** At most once in a run, in a quiet turn, the
  folder is measured; past its budget the files longest unread are
  deleted, and any not read for 60 days.
- **Off.** `WRITINGAID_KEPT_WORK=off` in the environment, or
  `"kept_work": "off"` in `~/.creativeos/config.json` (read, never
  written by the app): nothing is read from disk or written to it, and
  the app does everything as today. Deleting the folder at any time,
  with the app open or shut, loses nothing. (Question SP.13 (c) asks
  about a row in Settings.)

### If the machine has room

`src/utils/room.py`, no Qt, asked once in a run and never at start
(`tests/test_start_is_light.py` stays as it is):

- **Disk.** Nothing is kept on disk when the drive of the app's folder
  has under 2 GB free or cannot be written. Otherwise the budget is 200
  MB or two hundredths of the free space, whichever is smaller. A large
  book is expected to need about 5 MB; SP.13 measures it.
- **Memory.** What is kept in memory is counted in chapters, not
  megabytes: the open project's chapters on a machine with 8 GB or
  more; the open chapter and the four before it on one with less.
  (`os.sysconf` first; `psutil`, which is already installed, only
  where that cannot say.)
- **A slow drive.** The store is on the drive of the app's folder, not
  the project's, so a project on a USB stick is no slower for it.
- Every failure, a full disk and a home folder that cannot be written
  among them, is "not kept", said once on the console.

### What may be kept

A kind of work may be kept only when all four hold, and a test shows
each:

1. It is worked out from the project and the app alone: no model's
   answer, no server's, nothing from the clock.
2. Everything it is worked out from is in `made_from`. The test
   changes each input in turn and the kept answer is not used.
3. Worked out again, it is the same: the test compares the answer
   from the store with a fresh one, field by field, on every sample.
4. It holds no sentence of the writer's and nothing private (how to
   reach a source, notes, anything off the record, readers' names).

### The dangers

K1. **Marks from an older text or older rules shown on the page.** The
    marks depend on the paragraph, the chapter's counts of repeated
    words, the dictionary and the project's own words and names, the
    words the writer allowed or ignored, which checks are on, the
    stage (Drafting shows spelling and grammar only), Focus, the kind
    of manuscript, and the code. *All of them are in `made_from`; a
    test changes each one.*
K2. **A check changed by a later version.** *The code's hash is in
    `made_from` (above).*
K3. **Two copies of the app at once:** the tested copy the writer
    writes with, and the one being built. *They share the folder and
    never each other's work: the code's hash differs. Files are
    swapped in whole and never changed in place.*
K4. **A damaged file.** *Not there; removed; no box.*
K5. **The writer's words outside the project.** *No sentence is kept.
    A mark is kept as its place, its kind and the app's own reason;
    the word under it is read from the chapter again. The index is the
    one hard case: question SP.13 (b).*
K6. **Something private kept.** *An item the app treats as private is
    never kept: it is worked out afresh each time.*
K7. **The store grows without end, or fills a small disk.** *The
    budget; the 60 days; nothing kept under 2 GB free.*
K8. **A save held up.** *`put` is never on the way to a save, a
    change of chapter or a close. A test counts the files written
    between the click and the save: none are the store's.*
K9. **A test or a session writing the writer's real folder.** *The
    root is `Path.home()` asked at the moment of use; tests, the
    harness and the measuring script have a scratch home. A test
    refuses a root outside it.*
K10. **Marks kept from a check not finished, or with a model's passes
    in them.** *Marks are kept only when `first_check` has finished
    the chapter, for the text as it is then, and only as
    `FlagRules.paragraph_flags` made them. What a model passed or
    marked is laid over them afterwards, as today.*
K11. **A project from before, or an older version of the app.**
    *Nothing in or beside a project is written, so an older version
    opens the project exactly as it did. A test opens the sample,
    types, saves and closes with the store on and with it off, and
    compares every file in and beside the project, byte for byte.*
K12. **A kept answer slower than the work.** *Each piece measures both
    ways. A kind that gains less than its floor is left out, and the
    Outcome says so.*

### The rules for kept work

Beside the twelve rules above:

1. **Never in or beside a project, and never the only copy.** With
   the folder emptied the app does everything it did, only once more.
   Rule 4 above now reads: nothing *in or beside a project* is stored
   differently.
2. **The same answer.** Marks, figures and what a search finds are
   compared with and without the store, by tests, on every sample.
3. **Found by what it was made from,** the code included.
4. **Not understood is not there.**
5. **No sentence, nothing private, no model's answer.**
6. **Within the machine's room,** and off when asked.
7. **Never on the way to a save.** On the window's own thread, at
   most one small file is read for a chapter opened; everything else
   is in a quiet turn or in the background.
8. **Measured both ways:** the store empty (the first time) and full
   (again), on this Mac and held to its slow cores. The first time
   must be no slower than today by more than a twentieth.
9. **A kind that does not earn its place is not kept.** Each brief
   gives a floor. Under it, the piece says so, leaves the kind out and
   is marked `[~]`.

### When

SP.13 keeps nothing, so nothing the writer sees or has changes with
it. SP.14 changes where the marks on the page come from, so it is
built after the copy the writer writes with from Monday 21 December
has been made, not before. Each of SP.14 to SP.16 is a piece that
touches stored data (the app's folder): its own tests, then the full
suite once. After the last, SP.8 is asked for again.

## The chapter's editor built ahead (planned 20 December)

The writer, 20 December, of the wait when a chapter opens: "please
plan the wait." It is [SP.17](pieces/360-SP.17-the-chapters-editor-built-ahead.md).

- **The wait.** Another chapter opens in 202 ms at 5,000 words and
  163 at 600. About 105 of either is the editor, its tools, its panel
  and the ribbon built from nothing (SP.5's figure, from before phase
  E; SP.17 takes it again first). It is not work on the text, so
  nothing kept (SP.13 to SP.16) touches it.
- **Three ways were weighed.**
  1. *One editor kept, and given each chapter's text.* Saves the
     most. An editor that has held a chapter has that chapter's undo
     history, marks, notes, timers and work in hand, in more than
     twenty modules; one of them missed puts something of one
     chapter in the next. Not planned (question SP.17 (c)).
  2. *The panel's tabs built when first shown.* Saves a third at
     best, and every place that reaches for a tab has to be found.
     Not planned.
  3. **The next editor built ahead, empty, in quiet moments.**
     Planned. Each chapter still gets an editor of its own that is
     used once and deleted, as today, so the first way's danger does
     not arise. What changes is when the parts are built.
- **How.** `_init_ui` is moved, as it is, into named steps (the
  pattern of SP.12's `project_screens._steps`). After a chapter has
  opened and been checked, and a second has passed with no key, the
  steps run one a turn on a hidden editor with no chapter. Choosing
  a chapter takes that editor, finishes any steps left, gives it the
  chapter and loads it as the constructor does today.
- **The rules it adds.** One chapter, once. A spare does nothing
  while it waits. It is thrown away when the project, the subproject,
  the kind or the theme changes, and on every way out. A chapter
  chosen before it is ready is no slower than today. None on a
  machine with under 4 GB of memory.
- **Targets:** another chapter in 120 ms or less at 5,000 words and
  80 or less at 600; no pause over 50 ms while the spare is built; a
  key typed no worse.
- **When.** After the copy the writer writes with from 21 December is
  made, and before SP.13 to SP.16 (the writer, 20 December, taking
  SP.17 (b)'s recommendation): it is the wait that is felt.

## Looked at and left alone

- **Filling each screen when it is first shown** (SP.12). All of them take
  about 45 ms together when a project opens, so they are filled at once: a
  screen that is always filled cannot be saved from empty.

- **The window's 930 widgets (0.97 seconds once SP.2 is built).**
  Building each screen the first time it is shown would cut this, and
  is not planned: much of the code reaches into screens it expects to
  exist, phase E is about to redraw the frame, and E.1's list of
  capabilities walks every screen. Section 3, SP (c), asks whether to
  look again after E.12, with figures.
- **A new chapter editor for each chapter** (96 of the opening).
  Keeping one editor and changing its text would save it, and risks
  one chapter's state showing in the next; E.2 and E.4 are about to
  rework the editor's panel. Left unless SP.5 misses its target.
  *(20 Dec: SP.5 missed it, and the writer asked for a plan. Not this
  way: SP.17 builds the next editor ahead instead, so that no editor
  is ever given a second chapter.)*
- **Typing a key** (3 to 7 ms), **saving** (8 to 32 ms), **reading
  a project from disk** (10 to 26 ms), **the five quick screens**, and
  **loading the app's code** (0.28 seconds; `src.models.project` is
  123 of it, `networkx` 38). Fast enough.
- **A model's own speed.** How fast a model answers belongs to the
  model and to phases L, T and X.
- **How long the tests take.**

## What planning had not measured (filled by SP.1)

Medians of five runs, in milliseconds. *Hybrid* is a novel, a podcast
season and a video series, 600 words a chapter, each with a plot of its
own. *Long* is one chapter of 20,000 words.

| Step | Small | Large | Long | Hybrid |
|---|---|---|---|---|
| **A switch to another subproject**; the switch back | 221; 224 | **781; 772** | 565; 559 | 303; 324 |
| The results file read in that switch | 7 times | 7 times | 7 times | 22 times |
| The panel: Planner, Feedback, Chat shown again | 9, 6, 6 | 8, 4, 5 | 9, 4, 5 | 8, 5, 6 |
| **The panel: Companion** shown first, again (*really Feedback's: see below*) | 345, 431 | **363, 438** | 532, 624 | 499, 618 |
| Find opened; a word searched for | 5; 3 | 6; 8 | 5; 9 | 4; 5 |
| The whole manuscript exported to Word | 30 | 211 | 41 | 30 |
| Write shown again, a chapter open (the panel comes back to it) | 136 | 158 | 169 | 146 |
| **The start as `main.py` makes it:** its check of the libraries | 529 | 542 | 533 | 525 |
| … the code loaded; the application made | 267; 30 | 272; 30 | 269; 29 | 267; 29 |
| … the window with the last project in it; until it answers | 1,749; 25 | **2,230**; 42 | 1,780; 26 | 1,760; 28 |
| Memory then | 495 MB | 522 MB | 496 MB | 496 MB |

*Corrected by SP.8:* the script asked for the panel's tabs by number, and
a number means a tab of the panel as it was before D.6. The row named
Companion is Feedback's; those named Feedback and Chat are the
Companion's. The Chat tab itself was not timed until SP.8.

**The same on 19 December (SP.8):**

| Step | Small | Large | Long | Hybrid |
|---|---|---|---|---|
| A switch to another subproject; the switch back | 184; 176 | **258; 254** | 308; 308 | 259; 284 |
| **Feedback** shown first, again; the pause after | 334, 425; 385 | **333, 427; 385** | 517, 613; 567 | 487, 600; 568 |
| … the same after SP.9 | 78, 13; 11 | **80, 12; 10** | 94, 13; 0 | 95, 11; 8 |
| Planner, Companion, Chat shown again | 10, 7, 7 | 11, 7, 7 | 10, 7, 7 | 9, 7, 7 |
| Prose Profile shown with a chapter open | 139 | 365 | **1,495** (904 to 1,498) | 147 |
| … the same after SP.10 | 64 | **89** | **154** | 65 |
| Revise shown after a chapter was typed in | 157 | 50 | **289** | **188** |
| … the same after SP.10 | 50 | 48 | **76** | **53** |
| The index built after a project opens | 28 | 352 | 32 | 30 |
| **The first search after opening;** the next | 750; 10 | **896; 15** | 774; 19 | 746; 10 |
| The start: the window with the last project in it | 848 | 912 (2,230) | 852 | 856 (1,760) |
| Memory then | 240 MB | 274 MB | 241 MB | 241 MB |
| **The whole way through** (the index is not in it) | 2.9 s (4.3) | **2.8 s (5.9)** | no walk | 2.5 s (3.6) |

In ordinary sentences the large walk is 2.6 seconds (5.7).

**The long chapter** (one of 20,000 words): opened in 525; after it
opens, and again after typing, a pause of **616 and 611**; a key 5.2;
Prose Profile shown with it open **932** (860 to 1,480); Plot, Revise and
Publish as in the small project.

**The hybrid's** chapters, screens and typing are within a few ms of the
small project's, except the switch (the results file read 22 times).

**The whole way through** (start with the last project, open a chapter,
type, pause, Plot, Revise, Publish, Write, search, another chapter,
switch subproject, save; the steps added up, for SP.8): small 4.3
seconds, large **5.9**, large in ordinary sentences 5.7, hybrid 3.6. The
long sample has one chapter, so no "another chapter" and no walk.

## Found while building

(Each SP session adds what it found and did not fix: what, where, the
figure.)

**SP.1 (18 December), nothing fixed:**

1. **The editor never stops checking after a writer stops in the middle
   of a word.** With the cursor just after a letter, checking the word
   again makes Qt say the text changed, which starts the 1.5-second wait
   again (`EnhancedTextEditor._on_text_changed` →
   `_update_realtime_analysis` → `set_typing_position(None)`,
   `rehighlightBlock`). It went on for as long as it was watched (90
   seconds): two pauses every 1.5 seconds, 14 to 30 ms each at 5,000
   words, up to 47 at 20,000. After a full stop and a space it stops
   after two pauses. Moving the cursor ends it. *(SP.4: it is step 5's
   "why four times".)*
2. **Revise's first check of a large project holds the window up for 17
   to 30 seconds:** it runs on another thread, but the window is busy
   for 8.2 of the 17 seconds (14.6 of 30 in ordinary sentences), in over
   a hundred pauses, the longest 448 and 488 at the end. Chapters
   already checked and not changed are not checked again, so a book in
   use meets it only after many chapters change. (Danger 11.)
3. **Revise's scorecard is drawn again at every visit:** about 400 of
   its 488, most of it `ScorecardWidget._mark_row` setting the font of
   every chapter's heading one by one. The results file is not the
   cause, so SP.3 cannot reach 30 by itself. *(Done in SP.7: drawn only
   when something in it changed.)*
4. **The panel's Companion tab** (*SP.8: it is the Feedback tab; the
   Companion takes 7 to 15*) **takes 345 to 624 to show, every time,**
   once Revise has checked the book; nearly all of it inside Qt, laying
   the panel out (Python's own part is under 40). The panel draws what
   the check found (`feedback_sources`), twice a showing. Before any check it took
   20 to 47.
5. **Prose Profile measures the open chapter each time it is shown:**
   366 at 5,000 words, 932 at 20,000 (`prose_snapshot.measure`, on the
   window's own thread).
6. **A switch to another subproject takes 781** in the large project.
   Under the profiler, about half is the scorecard drawn again (3,
   though Revise is not showing: `subproject_switch._critique`), and
   most of the rest is opening a chapter (SP.5) and three saves (109).
7. **`main.py` loads `transformers` and `huggingface_hub` to see
   whether they are installed:** 530 to 540 on every start. *(SP.2, its
   step 3.)*
8. **`companion_state.json` is read 10 times for each chapter opened
   and 13 for each switch** (small files; under a few ms in all).
   *(SP.3, step 7.)*
9. **Every screen is slower with a chapter open,** because the side
   panel moves to it: Plot 165 against 96, Write 158 against 20.

**SP.2 (18 December): the window is 890 ms, 224 MB, with none of
the four libraries loaded; left:**

1. **The first Rephrase window takes 1.9 seconds to load its code** (0.84
   before SP.2): `rephrasing_agent.py` loads `torch` and `transformers`
   as it is read, on the window's own thread, even when the rewriting is
   done by a server.
2. **Settings asks every video renderer whether it is installed** to draw
   the ticks in one list: up to a second the first time it is opened
   (0.38 once `transformers` is loaded).
3. **Studio's first showing takes 956 ms when a real video renderer is
   chosen** (25 without): its one line "Installed and ready" loads the
   libraries. Before SP.2 every start paid this.
4. **On Windows `main.py` loads `torch` before anything else** when
   `bitsandbytes` is installed, to choose its CUDA file.

**SP.3 (18 December): the results file is read once for each change;
left:**

1. **Publish counts every manuscript's words twice each time it is
   shown:** about two thirds of the 37 ms left in the large
   project (`publishing_goal.publishing_goal`, asked for
   each manuscript by `RouteForm.refresh` and by
   `export_choices.default_call`). This
   is what keeps it above 30. *(Done in SP.7: 22 ms.)*
2. **Revise's scorecard** (SP.1's 3) is now nearly all of Revise's
   463 ms. *(Done in SP.7.)*
3. **Revise checks again, and writes the results file, on the first one
   or two visits after a chapter was open,** though no word in it
   changed (seen in the small project, in a test). Not measured further.
4. **`jobs.json` is read 3 or 4 times each time Revise is shown** (a
   small file; well under a ms).

**SP.4 (18 December): the longest pause after typing is 32 ms, and the
editor is still a moment after the writer is (SP.1's 1 is fixed); left:**

1. **A model's marks draw the whole chapter again in one go:** 62 to 71
   ms at 5,000 words, when its answer about repeated words comes
   (`_apply_repetition_verdicts`), after every pause in a chapter where it
   has marked or passed anything. The script's stand-in marks nothing, so
   no figure shows it. *(Done in SP.5, with its slices.)*
2. **In a chapter of 20,000 words one pause of 75 is left:** every word
   and phrase counted afresh when typing stops
   (`OveruseDetector.update_cache`, about 25 at 5,000 words).
3. **The spelling setting is looked up on disk for every word not known**
   (`spelling_auto.mode`): about 0.01 ms each, too little to matter after
   SP.3.
4. **Each key empties the flags kept for every paragraph below it**
   (`_on_contents_change`), and they come back only when drawn again. So
   after typing near the top of a chapter, a model asked about the flags
   is sent few of them. As it has always been; not a matter of speed.

**SP.5 (18 December): a chapter's page is shown before the whole of it is
checked; left:**

1. **Building the editor takes about 105 ms for every chapter, whatever
   its length** (`ChapterEditor._init_ui`). Under the profiler the planner
   is about 22 of it, the Companion 16, adding the parts to the window 15,
   the ribbon 10 and the chat tab 9. This is what keeps another chapter
   above 150 and 100. (Question SP.5 (a).)
2. **The chapter being left is saved at every change of chapter:** about
   28 ms in the large project, whether or not a word changed. Left as it
   is: a write is not put off or dropped.
3. **A repeated phrase's mark drawn over a misspelt word hides the
   spelling's** (both are drawn; the later wins). As it has always been;
   not a matter of speed.
4. **Revise's first check can hold the window for up to 0.6 seconds** in
   the 20,000-word project, or for 60 ms, from one run to the next, with
   the same work done (SP.1: 91 to 410; SP.5's two measurings: 143 to 621, then 57 to 70). It is the check
   in the background and the window taking turns.
5. **Qt sets a long page a part at a time.** `rehighlightBlock` on a
   paragraph below the part it has set leaves some of those between with
   no lines, so not seen. `first_check` sets the page to its end first;
   any later piece that draws one paragraph far below the view must too.

**SP.6 (19 December): the search's index is built after the window
answers; left:**

1. **The first search after a project opens takes about 860 ms** in the
   large project, on the window's own thread, once the index is ready; the
   next takes 5. It is the search's own tables (every passage's words
   counted), made when first asked for, as it always was. *(SP.8: the
   tables are about 150 of it; about 710 is a library loaded for one small
   part, see there.)* Nothing in
   the script shows it. (Question SP.6 (a).)
2. **The first search after an edit builds the names' scores again,**
   about 300 ms in the large project (`score_cooccurrences`: every passage
   searched for every name, though one chapter changed). Keeping each
   passage's count by its text would save nearly all of it. As it has
   always been.
3. **Loading `numpy` is a pause of about 20 ms** while the index is
   built: the longest one left there.

**SP.7 (19 December): Plot's cards and Revise's grid are drawn only when
something in them has changed; left:**

1. **Revise starts its check of the book twice each time it is shown:**
   once as it appears (`ScorecardWidget.showEvent`) and once as the main
   window tells it of the project (`set_project`). The first is told to
   stop, but both go on for a while on their own threads, taking turns
   with the window. On the second visit after the book was first checked
   one was seen to take 240 ms. This is most of what is left of Revise's
   78. (Question SP.7 (a); SP.3's 3 is the same check.)
2. **Coming back to Revise when Attributions was the last of its two
   screens** draws what it has once while it is still hidden: about 10 ms.
   The script always comes that way.
3. **When the grid really is drawn again, each row's name costs about 2
   ms** (`setVerticalHeaderItem`: the table measures every row for each):
   about 80 in the large project, at a switch of subproject for one.
   `_mark_row` now tells it once for all; the drawing could too.
4. **Plot is given two widths each time it is shown in Nocturne,** the
   whole window's and then its own, because the chapters list is moved
   beside it after the screen has changed. Every screen pays for it (7 of
   Plot's 31). E.2 keeps the list beside every screen and may end it.
5. **The first showing of Plot in a run spends about 40 to 50 ms looking for a
   font called "monospace"**, which the Mac does not have (the bar of a
   card's intensity asks for it).
6. **Folding or unfolding a stage in Revise takes the mark off the chosen
   chapter's name,** until it is chosen again. As it has always been; not
   a matter of speed. *(Mended 20 Dec, round 244.)*
7. **Changing the number or names of the acts does not show in Plot's
   Timeline until the plot is loaded again.** As it has always been; not a
   matter of speed. *(Mended 20 Dec, round 244.)*

**SP.8 (19 December): the sweep; no fault in SP.1 to SP.7. Each wait left,
and where its time goes** (large sample unless said):

1. **The Feedback tab: 333 the first time, 427 again, and one more pause of
   385 a moment after.** The list is built twice for each showing, every
   card is thrown away each time, and Qt asks each wrapped card how tall it
   is about thirty times (3,217 askings for 103 answers). Cards that keep
   their height and a list kept while it says the same brought it to 10 to
   16 by hand. *(Done in SP.9: 80, 12 and 10.)*
2. **Most pauses while something works in the background are the window
   waiting for its turn, not for the work** (danger 11). Python gives a
   busy thread 5 ms at a time, and the window asks for its turn hundreds
   of times while it draws. With turns of 0.5 ms, Revise's first check had
   one pause over 50 ms (20 or more), held the window 4.9 seconds (6.1 to
   7.7) and took as long; the 20,000-word chapter's longest was 55 to 57 (85 to 452).
   It is also why that figure moved from run to run. *(Done in SP.10:
   turns of 0.5 ms for the whole app, `src/utils/fair_turns.py`.)*
3. **Revise's grid drawn when the check lands** is the pause left: about
   120. *(Done in SP.10: 47.)*
4. **The check reads a dictionary from disk each time it starts,** about 60,
   though the app has one in memory. *(Done in SP.10.)*
5. **Prose Profile runs every style check to count two things:** 185 for
   the open chapter, 25 with only the two, the same figures. The first time
   in a run it takes **2,377**, because the whole book is measured beside
   it. *(Done in SP.10. Three kinds are looked for, not two: an
   adverb that is an intensifier too is counted as that.)*
6. **The first search after opening, 896:** 700 to 720 is `nltk` and the
   libraries it brings (1,753 modules, 168 MB), loaded for a word-stemmer
   that takes 1 ms by itself. The first search after an edit: 435, of which
   320 is the names' scores for every passage. *(Done in SP.10, its step 6: 22 and
   57.)*
7. **A switch of subproject, 258:** the editor built 90 to 105, the page 32
   to 53, the project saved three times (41 in all), events 28. Left.
8. **Revise shown after a chapter was typed in** is slower than before the
   phase where the results file is small: 157 (90) in the small project,
   188 (53) in the hybrid, 289 (91) with the 20,000-word chapter; 50 (473)
   in the large. Its check starts twice and falls inside the showing.
   *(SP.10's steps 1 and 3 took the hybrid's to 53, the small
   project's to 50 and the 20,000 words' to 76. The second check went
   with its step 5.)*
9. **Exporting the 20,000-word chapter** took 57 (41). The large samples'
   exports are no slower. Not traced.

**SP.9 (19 December): the Feedback tab's cards are kept while they say the
same, and remember how tall they are; left:**

1. **The first showing of Feedback loads the library that reads the saved
   ratings** (`rephrase_database` brings `sqlite3`), about 5 ms once in a run,
   to learn where a file would be, even when there is none.
2. **Each card is asked its height at six or seven widths while the panel
   settles the first time,** because the panel is laid out at its old width,
   then without a scroll bar, then with one: about 20 of the 80 ms.
3. **In the hybrid and with a chapter of 20,000 words the first showing is 94
   to 95,** not 80. Not traced further.

**SP.10 (19 December): steps 1 to 4; left:**

1. **Five other parts read the dictionary from disk for themselves, once
   each in a run of the app:** `rewrite_quality`, `chapter_analysis_agent`,
   `draft_checks`, `cold_read` and `draft_voice` (each time it looks at a
   voice), about 60 ms each. They are
   around a model's work, which takes seconds. `shared_pyspell()` is there
   for them.
2. **The whole book's figures in Prose Profile have one pause of about 60 ms
   in some runs** (none in others), just after the page is on screen: one
   call that does not give its turn up, which shorter turns cannot help.
3. **"Not counted yet" in Revise lists its checks in another order at each
   start of the app.** As it has always been; not a matter of speed. Two
   pictures of Revise can be compared only with `PYTHONHASHSEED` set.
4. **The app is never quite quiet while the cursor blinks in a chapter,** so
   a step of the script that waits for quiet there waits its whole limit.
   Its new steps wait a fixed five seconds.
5. **One check for one visit to Revise, and the first search** (its steps 5
   and 6): not built, waiting for SP.7 (a) and SP.6 (a). *(Both answered yes
   and built 20 Dec, round 240.)*

**SP.12 (20 December): changing projects; left:**

1. **A project whose short summary is out of date has a new one made as it
   opens,** by a model, in the background. If a chapter has been opened since
   the app started, that is done by the rephrasing model's way in
   (`ManuscriptEditor._handle_summarization_request`), not the General model,
   and loads `torch` and `transformers` for it: opening back took 233 ms in
   place of 112 in one run (question SP.12 (b)).
2. **Save chosen, then the file box cancelled** (a project never saved yet):
   the change of project goes on and the work is lost.
   `_confirm_unsaved_changes` does not look at whether it was saved. As it has
   always been. *(Mended 20 Dec, round 239: `src/ui/leaving.py`. The window
   goes on only when the save really happened. The same for a save that failed
   or was refused, in every way out: a new project, another one opened, the
   window closed, the app quit. Found and mended with it: checkpoints opened
   after a save that had failed without a word, and one put back would have
   replaced those words; the launcher made a second Writing window when the
   first was only hidden, dropping its work; a draft open in a window of its
   own was not saved by Save.)*
3. **A draft open in a window of its own** stays open on the last project; what
   is typed there after the change is not kept. *(What was typed before it is,
   with Save, since round 239. Mended 20 Dec, round 244: it closes with its
   project.)*
4. **"Not counted yet" in the Critique window** names its checks in another order
   each time the app is started (found 20 Dec, comparing pictures). *(Mended
   the same day, round 244.)*
5. **What a slow drive adds** is not known: nothing is ever written to the
   writer's, and reading their files gave 21 ms for the largest.

**SP.13 (20 December): measured; left:**

1. **Five figures are more than a fifth slower than `SP.10b`**, measured
   before SP.13 changed any code (record `SP.13 before`, five runs). Each
   comes from work done between SP.10b and now, not from the store:
   the large sample's World tab shown the first time 19.2 → 24.6 ms; the
   small sample's Revise shown the first time 59.9 → 74.6, the Planner
   tab 25.1 → 30.2, Prose Profile opened 51.4 → 63.4; the 20,000-word
   chapter's longest pause after the preview 63.4 → 76.9. Not looked into:
   one cause a piece.
2. **The pairs of names scored take 321 of the index's 481 ms** in the
   large sample (`KnowledgeGraph.cooccurrence_steps`), two thirds of it,
   with only 0.3 ms for the graph itself. SP.16 keeps what it finds; the
   regular expression it runs over every passage for every name could
   also be made once for all names.

**SP.14 (20 December): left:**

1. **A project's spelling setting can change while it is open.**
   `spelling_auto.mode` gave "american" as the large sample's first
   chapter opened and "auto" by the time its check ended:
   `check_switches.is_new_project` compares the project's creation date
   with its file's time, and the answer changes during a session. The
   first chapter's marks are made under one setting and the rest under
   the other, and SP.14 rightly keeps nothing for that chapter in that
   run. Not looked into.
2. **What is left of a chapter's drawing after SP.14 is the drawing
   itself:** with every mark kept, the last paragraph of a 20,000-word
   chapter is drawn 180 ms after the page shows (306 before), all of it
   `first_check`'s turns formatting the paragraphs.

**SP.16 (20 December): left:**

1. **Ten of the large sample's 903 passages are counted afresh at every
   start** although nothing changed (`start_index.words_counted_calls`
   10). Which passages, and why their text differs from one run to the
   next (or why they are not kept), was not looked into.

**SP.17 (20 December): left:**

1. **The Planner's own widget takes about 17 ms to build** in the window
   (`ChapterPlannerWidget()`), one step of the editor built ahead that
   cannot be cut in two without changing that widget. It runs in a quiet
   turn, never while a key waits; the longest pause after a chapter opens
   stayed under 50.
2. **A switch of subproject deletes the editor built ahead** as well as the
   open one: 3 to 8 ms more in the large sample (253.7 → 256.3 and 261.6 in
   two measurings of five runs). Left: the editor is let go there so that
   none is kept for a manuscript that is no longer open. Deleting it a second
   later, in a quiet moment, would likely take it out of the switch; not
   measured.
4. **The same work inside a chapter's opening takes longer from one
   measuring to the next** with the editor built ahead: the first
   screenful's checks 4.8 → 10.1 ms and the grammar request 6.3 → 11.5 in
   the small sample, so another chapter at 5,000 words was 110 ms in one
   measuring and 121 in the next. Not traced; Python's collector, with about
   10 MB more to walk, is a guess.
3. **Revise's first check of the large book had a longest pause of 58 and 61
   ms** in two of SP.17's measurings (48 in `SP.17 before`), though no chapter
   had been opened and nothing of SP.17 had run. The machine, not traced.

**PC.4 (21 December): Prose Profile's whole project; left:**

1. **Under `--slow` (`taskpolicy -b`) the window waits 100 to 450 ms at a
   time while Prose Profile measures the large sample** (`prose_whole`,
   7.2 s: longest 306 and 40 pauses over 50 before PC.4, 455 and 23 after;
   the same code, so this is the stand-in's spread), and Stop takes 118 to
   131 ms to end the background run (one part's measuring). On this Mac without it: longest 33, none over 50, Stop 23.
   The stand-in itself is most of it: with `taskpolicy -b`, a loop that
   gives Python's turn up and takes it back 50 times waits a median of 71
   ms beside a thread doing nothing but counting (1.3 ms without it), and
   an idle one-millisecond sleep wakes up to 33 ms late. So `--slow` is no
   measure of pauses on a small machine; a real two-core machine was not
   measured. The part is measured wholly on the run's own thread; what
   holds the window is the time it waits for its turn back, many times a
   drawing, not anything the window does (all 22 drawings of the page took
   13 ms of Python in all).
2. **Each part builds its own `readiness.Scanner`** (a spell checker, a
   grammar checker, which prints "Grammar checker: LanguageTool available"
   each time, and the project's vocabulary): about 41 times in a run of the
   large sample. Not measured on its own; one Scanner for a run would need
   `prose_snapshot.measure` to take one, which changes its signature.
   *(SP.18 measured it: 40 Scanners take 8.9 ms of a 961 ms run; not
   built.)*

**SP.18 (21 December): the three slowdowns of the test round; nothing in the
app mended; left:**

1. **The test round's comparison mixed two ways of measuring.** It ran
   without `--kept-full` against `SP.16`, recorded with it. With it
   (`SP.18 before`), the search's first index is 228.0 ms (SP.16 219.6;
   10 passages counted, names scored in 8.4) and no flags are worked out at
   a start. `--compare` now says how both were made, and **NOT ALIKE** when
   they differ.
2. **The work after every chapter opens is SP.17's editor built ahead:**
   with it off and nothing else changed, the small sample's five seconds
   after a start fall from 198.5 to 51.7 ms, and `after_first`,
   `after_another`, `after_again` to SP.16's (small 37, 43, 41; large 114,
   163, 153). Quiet turns: longest pause 36 ms, none over 50.
3. **Prose Profile after a start, 294 ms (139.4), is PC.1 reading the
   whole subproject:** 200,000 words in 975 ms a run, where the old way
   read the first 400,000 letters, 56,070 words, in 299: no slower a word.
   **More than half of each part's measuring is statistics Prose Profile
   never shows** (`ProWritingAnalyzer.analyze` in whole: the editor's style
   checks, sticky sentences 89 ms, passive sentences 82, echoes 53): with
   only what is shown counted a run is 432.7 ms, every figure the same.
   Planned as SP.18b (brief 365).
4. **Four figures more than a fifth over SP.16, not looked into** (with
   both explanations above taken away, five runs, `--kept-full`, SP.17's
   editor off): the project put into the window, large, 101.4 → 124.5 ms
   (**SP.6's target of 120 now missed**); the window shown, 19.7 → 24.7;
   the flags' share of 60 keys typed at a chapter's start, small 48.4 →
   78.0, large 45.8 → 55.8; the repeated words reviewed after typing,
   large, 14.7 → 26.2. The window built is 925.5 ms (824.5 in SP.16; within
   a fifth). They came after SP.16; which piece made them is not known.

**SP.18b (22 December): Prose Profile counts only what it shows; left:**

1. **Revise's first check of the large book had a longest pause of 60.6 ms**
   (49.2 in `SP.18b before`, the same day). That check counts every statistic,
   as before: nothing of SP.18b's runs in it. With the old way put back in
   every child it was 60.3, so it is not SP.18b's; the same code gave 49.2 at
   14:00 and 60.5 to 60.7 from 14:30. The machine, not traced (as SP.17's 3).
2. **The rest of a part's measuring for Prose Profile** (about 13 ms a part of
   the large sample) is the two checks' adverbs and passive voice, the words and
   sentences counted and the readability. Kept from one run to the next it would
   be SP.15's (question SP.18b (a)).

**SP.8c (22 December): the sweep again, and SP.18's four rises looked into;
nothing in the app or the script mended** (large sample unless said; split by
scratch scripts that build the window as the script does and time each part,
five runs each, and by the profiler for shares; things taken out from outside,
the app unchanged):

1. **The project put into the window, 124.2 ms (101.4 in SP.16; target 120).**
   It is 80 ms filling the screens, 17 for the Companion with no chapter
   (Whole book, `panel_away.book`, built as the project opens: `CompanionPanel()`
   alone 13.6; in the small sample 19.3 of its 68), and 23 for what Qt does
   next (the list of parts rebuilt 8, the screen list 5, the rest inside Qt).
   Of the screens: Plot 39 (of which **PC.6's mark on each card, 6.4**:
   `change_points_ui.decorate_card` asks `change_store.read` once for each of
   the 80 cards), the Plot's AI line 10 (`refresh_ai_status` builds the whole
   chat context to say "ready"), Publishing 8.6, Characters 5.4, World 4.8.
   **About 9 ms is code loaded the first time it is used** (43 modules); those
   that came with phases PC and Z are about 7 of it (`prose_scope` 3.2,
   `media_package` 1.8, `paper_checks`, `source_words`, `genres`). So PC.6 and
   the new modules are about 13 of the 23 ms; the rest could not be pinned
   without the code of SP.16 to run. In the small sample the rise came with
   SP.17's record (54.3 → 68.1), but SP.17's own call there is 0.5 ms. *Not
   Python's collector:* 1.1 ms of collecting in the step. Recommended: one
   piece, the two named causes: PC.6's marks read once a drawing, not once a
   card (6 ms), and the Companion with no chapter built when it is first shown
   rather than as the project opens (17 ms, 23 in a small project). Together
   about 23 ms: back under 120 (question SP.8c (a)).
2. **The window shown, 24.7 ms (19.7 in SP.16), in every sample alike.** It
   moved in the same step as the window built (836.5 in SP.17 to 925.5 in SP.18
   before, now 902.1), its memory (227 → 234 MB) and the modules it loads
   (1,350 → 1,368): phases PC and Z, built between those two records, gave the
   window more parts (2,748 widgets now; those of modules new in PC alone,
   `change_points_ui`, `over_the_story`, `world_changes_page`, about 210). Of
   the 24.7: `show()` 4.2, then 18.3 of events, 15 of them inside Qt (laying
   out and drawing the 75 parts on screen) and about 3 the screen list
   refreshed 46 times, once for each part added to the window's frame while it
   was built (`screen_rows` queues one refresh each, and none is merged).
   *Not Python's collector* (0.06 ms). 1,000 more hidden parts added before the
   first showing cost 9 ms more, so the size of the window is felt there.
   Recommended: no piece of its own; the 46 refreshes could be merged into one
   by any later piece that touches `screen_rows`, and the rest belongs with
   building each screen when it is first shown (SP (c)).
3. **The flags' share of 60 keys typed at a chapter's start, small 48.4 → 78.3,
   large 45.8 → 56.9: the measuring, not the app.** The flags code is the same,
   and each step makes the same 107 calls. Since SP.17 the script's new step
   `chapter_at_once` leaves the second chapter open, so everything typed from
   there on is typed in chapter 2, not chapter 1. Chapter 2's first paragraph is
   longer (small 604 letters against 374, large 492 against 374) and its middle
   one shorter (620 against 868, 318 against 547): the flags at the start rose
   by 1.6 and 1.24 times and those in the middle fell (`keys_middle.flags_ms`
   small 397 → 263, large 228 → 149), by the same proportions. Typing as a
   whole is cheaper: the two steps' flags together, small 446 → 346. Found on
   the way: **the spelling setting is looked up on disk for every word the
   dictionary does not know** (`spelling_auto.mode`: the results file's time and
   the project file's time, 404 times in 60 keys). Holding it from outside took
   the 60 keys' flags 77.0 → 70 (small) and 56.5 → 53.5 (large), and another
   chapter opened 80.4 → 74–75.5 (small) and 111.7 → 110 (large), in the same
   scratch runner (three runs; that runner's figures run a few ms under the
   script's). Recommended: compare `keys_*` only with records from SP.17 on (the
   script stays as it is, so that SP.8c compares with them), and a small piece
   for the setting worked out once while neither file changes (question SP.8c
   (b)); it is the most likely way to bring another chapter at 600 words under
   SP.17's 80.
4. **The repeated words reviewed after typing, large 14.7 → 25.2: two ways the
   same code goes, not a slowdown.** The step is mostly **full collections**
   (`gc.collect()` before each reviewer starts, which stay: danger 6): one when
   only the repeated words are sent, two when the flags are sent too, each 13 to
   17 ms with the large sample's 128,000 objects. Which happens depends on
   whether the last review's thread has ended. The figure has run either way
   since SP.13: SP.13 21.0 (13.6 to 27.7), SP.14 24.3 (13.1 to 25.3), SP.16 14.7
   (13.5 to 15.4: all five runs one way), SP.18 before 23.5, SP.18b 27.7, now
   25.2 (23.1 to 31.6). Recommended: nothing.
5. **Not looked into (one cause a piece):** the `big_world` sample's change of
   project, World's part 6.9 → 23.8 ms against `SP.10b` (the whole still 142.4
   of its 150), and Revise's first check, its longest pause 59.9 of 50 and one
   pause over 50 (SP.17's 3, SP.18b's 1).

**SP.19 (22 December): opening a large project back under 120 ms; left:**

1. **Python's own full collection moved into the first chapter's opening.**
   With the Companion with no chapter no longer built as the project opens,
   the collector's next automatic full collection (10.9 ms with the large
   sample's objects) comes later, inside `OveruseDetector.update_cache` as
   the first chapter opens (`chapter_first.repeats_counted_ms` 6.6 → 17.5;
   seen with a `gc` callback in a scratch run). The project opened and the
   first chapter together are 10.8 ms less. Not more work; left (rule 8).
2. **What is left of the opening** (102.4 ms, large): SP.8c's other shares,
   the screens filled (Plot's cards 33 without the marks' asking, the Plot's
   AI line 10, Publishing 8.6), code of phases PC and Z loaded at first use
   (about 7) and Qt's own work after. None planned.

**SP.20 (22 December): the spelling setting worked out once a check; left:**

1. **Another chapter's opening never had much of this to lose.** `mode` is asked
   17 times as a small chapter opens (15 words, 2 by `kept_marks`' stamp), under
   a millisecond in all; SP.8c's 5 to 6 ms came from holding the setting for the
   whole session in a scratch runner. Another chapter at 600 words is 90.4 ms
   (85.8 before, the spread 73.1 to 92); SP.17's 80 is still missed. In that
   step the grammar request rose 11.6 → 14.5 and is the largest part that moved;
   not looked into (one cause a piece).
