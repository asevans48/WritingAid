# WritingAid: instructions for a build session

WritingAid is a PyQt6 writing app. It is built piece by piece from the plan
in [docs/publishing/](docs/publishing/). This file is what every session
needs before it starts; the plan's own files hold the detail.

## What to do

1. Read [docs/publishing/README.md](docs/publishing/README.md): *How to
   work through this plan* and *Rules every piece follows*.
2. Do **one piece**: the one the writer names, or the next unticked one in
   [What is left to build](docs/publishing/README.md#what-is-left-to-build-no-server-needed).
   Its brief is in `docs/publishing/pieces/`. Read the brief, its *Code to
   read first*, and the *Outcome* of each piece it depends on.
3. Finish as the brief's *When you finish* says, then stop. Do not start
   the next piece.

**Phase J (planned 10 Dec): one project, its subprojects.** A session
doing a J piece first reads
[docs/publishing/subprojects.md](docs/publishing/subprojects.md) whole:
the sidebar, the two new files beside a project, how a plot follows the
open subproject, and the eleven rules every J piece follows. Start the
phase with "Do J.1"; J.5, J.12 and J.13 touch stored data.

**Phase T (planned 11 Dec): settings tuned as it writes.** A session
doing a T piece first reads
[docs/publishing/sampling_controller.md](docs/publishing/sampling_controller.md)
whole. Its runs use invented prompts only, one request at a time, never
alongside the tests; `gymnasium` goes in `requirements-dev.txt`, and
nothing the app imports may import it. Start with "Do T.1"; the order
is T.1, T.1b, T.1c, T.2, T.2b, T.3, T.5, T.4, the chat's reply first in
each; a question about a reply's quality is only ever asked through
`asking.may_ask`;
T.6 (voice as a goal) after T.5 and X.13b.

**Phase X (planned 11 Dec): the right context, for whatever model is
picked.** A session doing an X piece first reads
[docs/publishing/right_context.md](docs/publishing/right_context.md)
whole: what the 11 Dec reading of every prompt found, the budget (the
reply first), the one way in to the search, and the twelve rules every
X piece follows. Invented text only. No piece may add to
`fits_baseline.json` or lower the search's score. Start with "Do X.1";
X.5 writes a new file beside a project.

**Phase B (planned 12 Dec): a Studio for each subproject.** A session
doing a B piece first reads
[docs/publishing/subproject_studios.md](docs/publishing/subproject_studios.md)
whole: every card stays in the project file, which Studio a card is in,
the one new file beside a project, the twelve dangers and the thirteen
rules every B piece follows. No piece adds a field inside a Studio
model, and none moves, copies over or renames a file under
`<project>_video_studio`. No test runs ffmpeg or a video backend. Start
with "Do B.1"; B.1 and B.5 touch stored data, and a new subproject's
Studio is not tried on a real project until B.2 is built. B.9 waits for
J.7 and J.10; B.10 runs models, alone, on invented text.

**Phase E (planned 15 Dec): one list, one page, one panel.** After
J.14, on a branch the writer makes. A session doing an E piece first
runs `git branch --show-current` and stops if it is not the branch
named in
[docs/publishing/simple_layout.md](docs/publishing/simple_layout.md),
then reads that file whole: the list as the way to every screen, one
line of tools, the panel with Preview, the seventeen dangers and the
twelve rules every E piece follows. **There is no second layout** (the
writer: "we don't need a classic view"): a piece draws the same parts
differently and never builds a second set; what it stops drawing stays
built and hidden until E.12; every line of
`tests/data/layout_capabilities.json` keeps a passing test; a test of
the old drawing that has to change is listed in the Outcome with what
it now proves. Nothing is stored in a project; no model. Start with
"Do E.1 on branch …"; E.10 waits for a yes to E (c), E.12 for the
part 4 gate. Rounds on the branch are headed "Round E-1", "Round E-2".

**Phase Z (planned 17 Dec): articles, op-eds and papers.** After E.8,
in the new frame, on the branch that holds phase E (or the main line
once it is merged). A session doing a Z piece first checks E.8 is
ticked and runs `git branch --show-current`, stops if either is
wrong, then reads
[docs/publishing/articles_and_papers.md](docs/publishing/articles_and_papers.md)
whole: a form for each part, what Journalism gains, the sixth kind
(Academic writing), where each thing goes in the new frame, the
sixteen dangers and the thirteen rules every Z piece follows. **Never
made up:** a model drafts only from the writer's outline cards, and
the app lists, with no model and no setting to turn it off, what in a
draft is not in them; a draft never adds a source. **The sources file
is never put in a prompt,** and an interview is never sent or
exported. No new tab, screen or row; a Novel is untouched. Z.5 and
Z.15 run models, alone, on invented text; a prompt changed follows
`right_context.md` (nothing added to `fits_baseline.json`). Z.1, Z.9,
Z.11 and Z.12 touch stored data; Z.9 adds a file beside a project.
Start with "Do Z.1". Rounds are headed "Round Z-1", "Round Z-2" while
the branch is open.

**Phase SP (planned 18 Dec): speed.** On the main line before phase
E's branch is made, or where the writer says. A session doing an SP
piece first runs `git branch --show-current` (the answer goes in its
Outcome), then reads
[docs/publishing/speed.md](docs/publishing/speed.md) whole: what was
measured on 18 Dec and how, where each wait goes in the code, the
target for each figure, the thirteen dangers and the twelve rules
every SP piece follows. **Measured before and after** with
`scripts/measure_speed.py` (SP.1 builds it), the median of five runs
on the same invented sample, with no tests, harness or model running;
both figures go in the Outcome and `speed_baseline.json`. **Nothing
looks, reads or is stored differently;** no write is dropped, put off
or moved; work put off is finished before anything needs it; no
`gc.collect()` is removed; tests count and never time; a target
missed is said and the piece is `[~]`. One cause a piece: anything
else found is written under *Found while building* in speed.md and
left. No model. Start with "Do SP.1"; the order is SP.1, SP.2, SP.3,
SP.4, SP.5, SP.6, SP.7, SP.8 (the sweep, which can be asked for again
after phases E and Z).

**The server is in this round** (29 Nov). The writer's box is on at
`10.0.0.50` (or `acemagic-ai.local`): port 8000 `/tasks`, no key; port
4000 a LiteLLM proxy (`/v1/chat/completions`, `/v1/models`), with the key
in `~/.writingaid_box_auth`. A session may send small requests and
benchmark runs to the box, **one request at a time**, never alongside the
tests, and never anything from the writer's projects. Tests use a stand-in
server.

## Never

- **Never commit, stage, stash, reset or otherwise change git state.** The
  writer commits. `git diff --cached` is empty when a session ends. The
  working tree holds many rounds of uncommitted work: never use git to
  undo an edit; change the file back by hand.
- **Never start the app** (`main.py`). Screens are checked with the
  harness and the tests.
- **Never write to the writer's projects, `~/.creativeos` or
  `~/.writer_platform`.** Reading them is fine. Never change the writer's
  model settings file. Never touch the real keychain.
- **Never run a real model alongside the tests, or two at once.** The
  writer allows local-model measurement runs without asking (28 Nov), one
  at a time; since M.1 a run waits for the on-device model's lock, so the
  app need not be closed. Tests use fake models.
- **Never read, print, copy or search `~/.writingaid_box_auth`** (the
  writer's server key, outside the project, mode 600). To call the box,
  send it on stdin, never on a command line: `{ printf 'Authorization:
  Bearer '; tr -d '\r\n' < ~/.writingaid_box_auth; printf '\n'; } | curl
  -H @- …`. The box's routes and models are in the L.2 brief.
- **Never build a full `SettingsDialog` in a test.**
- **Never remove a feature** (rule 11). An older way in stays as a
  shortcut.
- **Never tick a box in sections 1 to 3 of the checklist.** Those are the
  writer's. Record an answer the writer gives in italics under its item.

## Commands

- **Full suite** (once at the end; only the piece's own tests while
  working):
  `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest -q -p no:cacheprovider -n 4`
  (parallel on 4 workers since 30 Nov: about 4 minutes instead of 12. If a
  test fails only in parallel, it shares state between processes: run it
  alone, then fix the sharing. Drop `-n 4` to run serially.)
  The total is on the Tests line near the top of
  [checklist.md](docs/publishing/checklist.md) (4,439 before phase N). A
  test that fails once and passes alone is still a finding: say so and
  find out why.
- **Screens:** `venv/bin/python scripts/screen_harness.py --out DIR [screens]`
  must end `RESULT: no problems`. Kinds: `scripts/kind_samples.py`,
  `scripts/harness_kind_sweep.py`. Counts are compared with
  `docs/publishing/screens_baseline.json`.
- **Project safety:** `scripts/check_project_safety.py`.
- **Before stopping:** no `pytest`, harness or LanguageTool process is
  left running (`ps aux | grep -E "pytest|screen_harness|languagetool"`).
  A LanguageTool server whose parent is the writer's own `main.py` is
  theirs: leave it.

## The rules that are broken most easily

The README has all fifteen. These are the ones to keep in mind:

- **2. Models are the writer's choice** in Settings, per task
  (`model_for_*`, `src/ai/task_llm.py`; a task may use its own server).
  Nothing is hard-wired. Every feature works with no model first.
- **11. Backwards compatible.** A project from before the piece opens,
  looks and saves unchanged; a Novel project's file byte for byte. New
  data is written only when the writer uses the new thing. A test proves
  it.
- **12. Fits at 1024 × 600 and at 150% scaling.**
- **13. No count rises** above `screens_baseline.json` for a Novel
  without the writer's agreement. No new top-level tabs or screens.
  (Agreed for phase N, 30 Nov: the chapters list beside every screen.
  README decision 26.)
- **14. Files over 3,000 lines get call lines only**
  (`manuscript_editor.py`, `main_window.py` among them). New code goes in
  new, small modules.
- **15. Nothing is overwritten or lost.** An unreadable file is not an
  empty one. Deleting asks first.

## The interface

- **The look is in [docs/design/DESIGN.md](docs/design/DESIGN.md)**
  (Nocturne, a dark theme; phase N builds it; today's look stays as the
  Light theme). A phase N session reads it whole, and
  [checklist.md](docs/publishing/checklist.md) section 4 says what its
  piece must prove. The mocks give the look, the placement of
  boxes on each screen and the places for the project's pictures, not
  the feature list. The writer wants the app as close to the mocks' look
  and feel as it can get, **with no new features** (30 Nov): match a
  mock's placement, proportions and spacing for what the app has, and
  never build a control, a screen, a box of figures or a sentence
  because a mock shows one. Never generate a picture the writer did not
  ask for, and never move a control to another screen.
- The simplest thing that is clear. One coloured main button per screen.
- **Narrow rows:** details wrap, titles elide, buttons get shorter words
  before they wrap. No icon-only buttons; the full words head the
  tooltip.
- Words on screen follow the manuscript's kind (`project_kind.say`,
  `word`; `src/ui/kind_words.py`). Never write "chapter", "novella",
  "manuscript" or "book" straight into text another kind will see.
- A model's judgement is shown as the model's, and is a note, not a flag,
  until it is scored at four in five (decision 3; piece M.2).
- Private details (how to reach a source, notes, anything off the record,
  readers' names) never reach a model or an export.

## PyQt traps already met here

- **Stale wrappers:** do not use `isinstance` on an object Qt hands back.
  Use `.inherits("QToolButton")` or `toolbar.widgetForAction(act)`.
- **Tests drop the `QApplication`:** guard any message box or app-wide
  event filter with `QApplication.instance()` and `sip.isdeleted(widget)`;
  release filters when their owner goes.
- **Background work** finishes after its window may have closed: check
  before it lands (rule 15), and never let a test leave a worker running.
- **Measuring a widget early:** `sizeHint()` before the widget is styled
  caches a stale size (C.5 found button words cut this way); call
  `ensurePolished()` first.
- **Waiting on a background run:** never loop on `pgrep -f "<text>"` when
  the loop's own command holds that text: it matches itself and never
  ends. Wait on the task's notification or a PID.
- **Settings in tests:** on macOS a `QSettings("WritingAid", …)` would
  write the writer's real `~/Library/Preferences` whatever HOME says;
  `tests/conftest.py` sends every QSettings to a scratch folder per test
  process. Never bypass it (no `CFPreferences`, no explicit native path).
- **LanguageTool** starts a Java server: stop it when the test or script
  ends.
- **A font set in code loses to the style sheet** (found in N.3): the
  app-wide sheet sets every widget's family and size, so `setFont` keeps
  only what sheets cannot say (capitals, letter spacing). Put a role's
  family and size in the widget's own sheet: `fonts.give(widget, role)`
  or `fonts.css(role)`. Test a part's font with the app's sheet applied.

## When a piece is finished

All in the same session (each brief's *When you finish* has the list):

- the piece's tests, then the full suite once; the harness screenshots at
  the four sizes;
- the brief's **Outcome**: what was built, the names of new files and
  functions, what was left out and why;
- the **README tracker** ticked, with a note in the style of the entries
  above it (`[~]` and why, if it could not finish);
- **checklist.md** (started afresh for phase N on 30 Nov; the earlier
  one is in git at `ac3b35b`): a Round bullet in "Where things stand";
  the Tests line; the things to try in section 1, as tick boxes under the
  piece's phase (already listed for phase N: correct them if what was
  built differs); a commit line under "When you are happy" at the end of
  section 1; the tick in section 5; any question for the writer at the
  end of section 3 (before "## 4."), each with a recommendation;
- a line in *What has changed since this brief was written* of every
  later brief whose assumptions the piece changed.

**Questions for the writer.** Do not stop to ask about a small choice:
build the recommended way, and put the question with its recommendation
in section 3. Stop and ask only when a choice would remove a feature,
raise a Novel's counts, change a stored format, or cannot be taken back.

## Writing for the writer

The writer reads the checklist and the Outcomes. Write plain sentences,
name things as they appear on screen, give the figure when something was
measured, and say plainly what was not done.
