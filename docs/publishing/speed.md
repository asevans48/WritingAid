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

Eight pieces. The first builds the measuring script and records the
figures. Six each remove one cause of a wait. The last measures
everything again.

- The app's window is built in about **1.9 seconds**; about one second
  of that is the Studio screen loading the video libraries to answer a
  question whose answer is always the same. (SP.2)
- One stored file, the results of the checks, is read from disk and
  taken apart again **6 times** each time a chapter is opened, **154
  times** in the seconds after the first chapter of a large project is
  opened, and again on every visit to Revise and to Publish. (SP.3)
- When typing stops there are **three pauses of about a fifth to a
  quarter of a second** in a 5,000-word chapter. (SP.4)
- Opening a chapter takes **a third of a second** at 5,000 words, the
  same every time, because the whole chapter is checked before any of
  it is shown. (SP.5)
- Opening a large project takes **a third of a second** before the
  window answers, most of it building the search's index. (SP.6)
- Plot draws all of its cards again on every visit: **0.17 seconds**
  each time with 80 events. (SP.7)

**Nothing looks different, reads differently or is stored differently
when the phase is done.** No feature is turned off, no check is
dropped, and no model is run by any piece.

## What was measured, and how

On 18 December 2026, on this Mac, with a script kept outside the
project while planning. SP.1 builds the kept script from the method
below.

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
- **Each figure is one run.** The large run was made four times; the
  runs agree within a few per cent, and both ends are given where they
  differ.
- **Where the time goes** was found with Python's profiler, one step
  at a time. The profiler slows the code it watches, so its totals are
  larger than the timed figures; it is used for the shares, not the
  sizes.

### The figures (milliseconds unless said)

| Step | Small | Large |
|---|---|---|
| The app's code loaded (`import src.ui.main_window`) | 340 (1,050 the first time after a restart) | the same |
| **The window built** (`MainWindow()`) | 2,004 | **1,928 to 1,949** (4,071 on the day's first run) |
| Memory in use when the window is built | 477 MB | 477 MB |
| Python modules loaded by then | 3,328 | 3,328 |
| The project read from disk (`WriterProject.load_project`) | 1 | 7 |
| **The project put into the window** (`_load_project_into_ui`) | 43 to 46 | **346 to 365** |
| The first chapter opened | 194 | 401 |
| **Another chapter opened** | 177 | **317 to 343** |
| The first chapter opened again | 176 | 321 to 346 |
| The results file read, in the seconds after the first chapter opens | 66 times, 30 | **154 times, 1,186** |
| The results file written, in the same seconds | 5 times, 5 | 12 times, 171 |
| The results file read, opening another chapter | 6 times, 3 | 6 times, 54 |
| A key typed in the middle of a chapter: median, nine in ten, worst | 10.0, 11.7, 13.1 | 6.8, 12.7, 18.6 |
| **Work in the six seconds after typing stops** | 450 | **830 to 980**, with pauses of 210, 229 and 255 at 0.05, 0.5 and 1.0 seconds |
| **Plot** shown: first time, second time | 86, 35 | **281 to 289, 169 to 174** |
| **Revise** shown: first, second | 76, 11 | 76 to 80, **100 to 123** |
| **Publish** shown: first, second | 16, 10 | 84, **75 to 77** |
| Studio, Characters, World, Prose Profile, Visuals shown | under 16 each | under 16 each |
| The project saved (`save_project`); from the window (`_save_project`) | not timed | 12; 18 |
| One full `gc.collect()` with the window built | 40 | 36 to 39 |

### The same steps with one thing changed, to see what it is worth

| Changed | The window built | Memory | Modules | `gc.collect()` |
|---|---|---|---|---|
| As it is | 1,928 to 1,949 | 477 MB | 3,328 | 36 to 39 |
| The Studio's first backend found without asking every backend | **974** | 229 MB | 1,351 | 10 to 12 |

With that one change `torch`, `diffusers`, `numpy` and `sympy` are not
loaded at all when the window is built. Nothing else was changed for
this run.

## Where the time goes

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

**2. The results file (SP.3).** The results of the checks are kept
beside the project in `<project>.readiness.json`.
`readiness_state.load(project)` reads and parses the whole file on
every call, and it is called from 37 modules. Opening a chapter calls
it 6 times (`chapter_stages.stages` four times, through
`companion_panel.refresh_stage`, `companion_stage_sections.closed`
and `chapter_stage_ui.header_html`). Revise's second showing is almost
all of it (11 parses, 86 of 138 under the profiler, through
`publishing_goal.publishing_goal`, `readiness.lazy`,
`spelling_auto.signature`). Publish's is too (6 parses, 57 of 78,
through `publishing_route.RouteForm.refresh`). The editor asks
`spelling_auto.mode(project)` for every word it does not know, and
each asking looks the file up on disk (9,948 times in 200 keys).

In the large sample the file is 3.5 MB, because invented nonsense text
raises a great many flags (85 to 94 KB a chapter). A real book's file
will be smaller and the waits shorter in proportion; the count of
reads is the same whatever its size. SP.1 measures with a sample of
ordinary sentences as well.

**3. After typing stops (SP.4).** In the six seconds after 200 keys,
under the profiler: `_start_repetition_review` four times (683), of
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
when the cursor moves); SP.4 looks at that, as a small thing.

## The targets

On the large sample, on this Mac, the median of five runs of SP.1's
script with nothing else running. SP.1 records the baseline this way;
the figures above are single runs and may move a little.

| What | Today | Target | Piece |
|---|---|---|---|
| The window built | 1,928 to 1,949 | **1,100 or less** | SP.2 |
| Memory when the window is built | 477 MB | **260 MB or less** | SP.2 |
| `torch`, `diffusers`, `transformers`, `sympy` loaded before the writer asks for a picture, a video or an on-device model | yes | **no** | SP.2 |
| The results file parsed, opening another chapter | 6 times | **once at most, and not at all if it has not changed** | SP.3 |
| The results file parsed, after the first chapter opens | 154 times | **once for each time it is written** | SP.3 |
| Revise shown again | 100 to 123 | **30 or less** | SP.3 |
| Publish shown again | 75 to 77 | **30 or less** | SP.3 |
| The longest pause after typing stops | 255 | **50 or less** | SP.4 |
| Work in the six seconds after typing stops | 830 to 980 | **300 or less** | SP.4 |
| A key typed: median, worst | 6.8, 18.6 | **no worse** | every piece |
| Another chapter opened, 5,000 words | 317 to 343 | **150 or less** | SP.5 |
| Another chapter opened, 600 words | 177 | **100 or less** | SP.5 |
| The project put into the window | 346 to 365 | **120 or less** | SP.6 |
| Plot shown again | 169 to 174 | **30 or less** | SP.7 |
| Plot shown the first time | 281 to 289 | **150 or less** | SP.7 |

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

## Looked at and left alone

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
- **Typing a key** (7 to 10 ms), **saving** (12 to 18 ms), **reading
  a project from disk** (7 ms), **the five quick screens**, and
  **loading the app's code** (0.34 seconds; `src.models.project` is
  123 of it, `networkx` 38). Fast enough.
- **A model's own speed.** How fast a model answers belongs to the
  model and to phases L, T and X.
- **How long the tests take.**

## Not measured yet (SP.1 does)

A switch between subprojects; a hybrid project; a chapter of 20,000
words; the panel's tabs; Find; an export; the start as `main.py`
makes it, with the last project loading; a sample of ordinary
sentences, and the size of its results file.

## Found while building

(Each SP session adds what it found and did not fix: what, where, the
figure.)
