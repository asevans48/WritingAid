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
**Built first, tested after** (the writer, 19 Dec: "build everything up
to phase z and then run tests unless there is some critical unit test we
cannot progress without"; for phase E and the follow-ups *What the yes of
18 Dec asks for*, this stands over *When the full suite runs* and each
brief's *When you finish*): a piece writes its tests and runs only the
critical ones: its files compile and import, the `ALWAYS` files of
`scripts/tests_for.py`, and its own tests of what is stored or of the
writer's words being kept. No `--run`, harness or full suite. Its Outcome
and Round bullet say **"not tested: due before Monday's version"** and
its mark is `[~]` until the test round has run everything. The writer
writes with the app from Monday 21 December: building stops on Sunday
evening, whatever is left, and the test round follows.

**Phase PC (planned 20 Dec): every level, and every point of change.**
After the follow-ups of 18 Dec (S.3 to S.14) and before phase Z (Z
first if the writer says so), on the branch that holds phase E. A
session doing a PC piece first runs `git branch --show-current`, stops
if it is not that branch, then reads
[docs/publishing/points_of_change.md](docs/publishing/points_of_change.md)
whole: Prose Profile for the whole project, a subproject or a part, in
the background; a point of change is a plot event or a world event the
writer marks (**no second timeline**); the world's changes at each point;
a variation is a picture of its own with notes, attached to what it
shows and to a point; the sixteen dangers and thirteen rules. **Mind the
writer's machine** (R1): everything works with no model and on a
Chromebook; heavy work put off, in the background, stoppable, sized to
the machine; pictures read at the size drawn. **One new file beside a
project, `<project>.changes.json`,** and a pictures folder, each only when
used; nothing added inside the project file's models; a Novel byte for
byte. PC.5, PC.7 and PC.10 touch stored data; PC.13 runs models, alone,
on invented text, and may be left out. Start with "Do PC.1".
**Built first, tested after** (the writer, 20 Dec, for every PC piece):
its files compile and import, the `ALWAYS` files of
`scripts/tests_for.py`, and its own tests of what is stored or of the
writer's words being kept; no `--run`, harness or full suite. Its Outcome
and Round bullet say **"not tested: due in PC.14"** and its mark is `[~]`
until PC.14 runs everything, mends what fails and turns the marks to
`[x]`.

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
**Built first, tested after** (the writer, 19 Dec: "build everything and
then test", "that includes unit tests"; for phase Z this stands over
*When the full suite runs* and each brief's *When you finish*): a piece
writes its tests and does not run them, nor `tests_for.py --run`, the
harness or the full suite; it checks only that its files compile and
import. Its Outcome and Round bullet say **"not tested: due in Z.18"**,
and its tracker mark is `[~]` until then. Z.18 runs everything, mends
what fails, and turns the marks to `[x]`. Z.5's and Z.15's model runs are
measurements, not tests, and are still made in their place.

**Phase SP (planned 18 Dec): speed.** On the main line before phase
E's branch is made, or where the writer says. A session doing an SP
piece first runs `git branch --show-current` (the answer goes in its
Outcome), then reads
[docs/publishing/speed.md](docs/publishing/speed.md) whole: what was
measured on 18 Dec and how, where each wait goes in the code, the
target for each figure, the thirteen dangers and the twelve rules
every SP piece follows. **Measured before and after** with
`scripts/measure_speed.py` (built in SP.1), the median of five runs
on the same invented sample, with no tests, harness or model running;
both figures go in the Outcome and `speed_baseline.json`. **Nothing
looks, reads or is stored differently;** no write is dropped, put off
or moved; work put off is finished before anything needs it; no
`gc.collect()` is removed; tests count and never time; a target
missed is said and the piece is `[~]`. One cause a piece: anything
else found is written under *Found while building* in speed.md and
left. No model. Start with "Do SP.1"; the order is SP.1, SP.2, SP.3,
SP.4, SP.5, SP.6, SP.7, SP.8 (the sweep, which can be asked for again
after phases E and Z), SP.9, SP.10, SP.12. All are built: compare a
later piece with `--compare --against SP.10b`.
**Work kept from one time to the next (planned 20 Dec): SP.13 to
SP.16.** A session doing one reads that section of speed.md twice.
Kept work goes through `src/data/kept_work.py` only, into
`~/.creativeos/kept/`: **never in or beside a project,** never the
only copy, found by a hash of the text, the settings and the code
that made it. The same answer with the store on and off (a test); no
sentence of the writer's, nothing private, no model's answer. Start
with "Do SP.13" (it keeps nothing); SP.14 to SP.16 come after the
copy for 21 Dec is made, SP.16 last (the writer said yes to SP.13 (b), 20 Dec).
**SP.17 (planned 20 Dec): the chapter's editor built ahead,** in
quiet moments, empty and hidden. An editor has **one chapter, once**:
none is ever given a second, and a spare does nothing while it waits.
It is the first piece after the copy for 21 Dec is made, before
SP.13 (the writer, 20 Dec).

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

- **Tests:** see *Tests* below.
- **Screens:** `venv/bin/python scripts/screen_harness.py --out DIR [screens]`
  must end `RESULT: no problems`. Kinds: `scripts/kind_samples.py`,
  `scripts/harness_kind_sweep.py`. Counts are compared with
  `docs/publishing/screens_baseline.json`.
- **Project safety:** `scripts/check_project_safety.py`.
- **Before stopping:** no `pytest`, harness or LanguageTool process is
  left running (`ps aux | grep -E "pytest|screen_harness|languagetool"`).
  A LanguageTool server whose parent is the writer's own `main.py` is
  theirs: leave it.

## Tests

**Which tests, and when.** The first line that fits stands:

| The work | What is run |
|---|---|
| A phase Z piece before Z.18 | Nothing: its files compile and import |
| A phase E piece, a follow-up or a speed piece (SP.13 on) before the test round, or a phase PC piece before PC.14 (the writer, 20 Dec: "stick to the new testing strategy"; this stands even when the piece changes stored data) | Its files compile and import, the `ALWAYS` files of `scripts/tests_for.py`, its own tests of what is stored or of the writer's words being kept |
| A test round (a phase's sweep: PC.14, Z.18; or a round the writer asks for after a batch) (the writer, 21 Dec: "build what we can before testing and limit testing to what changed") | `venv/bin/python scripts/tests_for.py --run --most 400 $(find src scripts tests -newer docs/publishing/last_test_round.txt -type f -name '*.py')`: the tests for every file changed since the last clean round, with the `ALWAYS` files; then the harness; mend, rerun what failed and what the picker names for the mended files; when clean, `touch docs/publishing/last_test_round.txt`. No full suite: what the picker leaves for it is named in the Outcome as "left for a full run" |
| Every third piece, any piece that changes stored data, the end of a phase, before a gate, outside the built-first phases above | Its own tests, then the full suite once |
| Any other piece | Its own tests, then `scripts/tests_for.py --run` |
| Only documents changed | Nothing |

- **Build first, test what changed** (the writer, 19 to 21 Dec): go through a
  phase building what can be built, then test once, limited to what changed.
  The test-round line stands over every brief's "the full suite once" and
  over a sweep's "every test run". The full suite runs only when the writer
  asks or before the branch is merged.
- **When the full suite runs** otherwise (the writer, 18 Dec) is the fourth
  line. It stands over a brief's "the full suite once".
- **The picker:** `venv/bin/python scripts/tests_for.py --start` before the
  first change of a piece, `--run` at the end. It names what it leaves for
  the full suite. The Outcome and Round bullet then say **"full suite not
  run: due after …"**, so a commit in between is known for what it is.
- **Full suite:**
  `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest -q -p no:cacheprovider -n 4`
  About 15 minutes: run it in the background, with its output in a file in
  the scratch folder. If the time climbs, count `QApplication.allWidgets()`
  first (`tests/conftest.py` deletes each test's windows).

**Running them**

- **One test run at a time on this Mac, 4 workers at most in all,** and no
  harness, model or speed measurement beside it. Look first:
  `ps aux | grep -E "pytest|screen_harness"`.
- **No file in `src/`, `tests/` or `scripts/` is changed while the full
  suite runs.** If one was, the run does not count.
- **Read the failures from the saved output;** never run the suite again to
  see them. Run a failed test again by its name: there is no `--lf`, since
  the cache is off.
- **After a fix,** run the failed tests and what `tests_for.py` picks for the
  files changed. The full suite runs again once, when everything is mended,
  not after each fix.

**When one fails**

- **Say which it is before changing anything:** the app is wrong (mend the
  app); the test expects something the writer agreed to change (change the
  test, and list it in the Outcome with what it now proves); or the tests
  share state (it fails only with `-n 4`: run it alone, then end the
  sharing).
- **Never make a test pass by** loosening it, skipping it, deleting it,
  catching the error, or adding a wait or a retry.
- **A test that fails once and passes alone is still a finding:** say so and
  find out why. If the cause is not found, write down the test, the time and
  how many clean runs followed. One about saving or the writer's words holds
  back any copy offered to the writer.

**Writing them**

- **Look for one that already proves it** (`grep -rn` in `tests/`), and add to
  that file. Never prove the same thing twice.
- **A mended fault gets a test that failed before the mend.**
- **Test the smallest part that shows it:** a function before a widget, a
  widget before the main window. Build the main window only when the test is
  about the window. Many cases of one thing are one parametrized test.
- **Count, never time,** and never sleep: wait for a signal or a state.
- Fake models, a stand-in server, invented text, `tmp_path`. *Never* and
  *PyQt traps* hold here too.

**Saying it.** Give the figures: passed, skipped, failed, minutes. "Not run"
is written as "not run", never as passed. The last full run goes on the
Tests line near the top of [checklist.md](docs/publishing/checklist.md).

## The rules that are broken most easily

The README has all sixteen. These are the ones to keep in mind:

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
- **16. The writer's machine and their choice.** Every feature works with
  no model and on a small machine (a Chromebook with very little); heavy
  work is put off, runs in the background, can be stopped and is sized to
  the machine.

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
- **The frame (phase E): one list, one line of tools, one panel.** The list
  at the left is the way to every screen; no tabs are drawn above them. It
  is one tree with the project's row at its top: code asks it for the
  subprojects with `tree.rows()`, never for its top level (E.13). A
  new tool on Write is added to a ribbon page (`Ribbon.add`) and shows in
  that page's menu (Review ▾, Insert ▾, Draft ▾, Tests ▾) by itself; a new
  screen's row comes from its tab. The panel is Preview · Planner · Feedback
  · Chat, and the Companion is in Feedback. To show a thing in the panel,
  `ce._show_right_panel(widget)`. `scripts/layout_capabilities.py --check`
  says whether anything has gone out of reach.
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
  Use `.inherits("QToolButton")` or `toolbar.widgetForAction(act)`. Nor
  compare two by `is` or `in`: compare `sip.unwrapinstance(x)`. Look through a
  screen's labels with `kind_words.kids(root, QLabel)`, never `findChildren(QLabel)`:
  that can hand back something else as a label, and reading its words ends the app.
- **`sip.isdeleted` cannot tell about a widget Qt made itself** (a list's
  `viewport()`, a box's line edit): it says "still there" after it has gone,
  and a call then crashes the app (SP.12). Keep the list, or what our code
  made, and ask it for its viewport at the moment of use.
- **Looking through a window's parts:** `kind_words.kids(root, kind)` (or
  `kid`, the first), never `findChildren`: Qt can hand back an older Python
  object for a newer part, and reading it ends the app. A test refuses it.
- **A lambda on a part Qt made** (`header()`, `document()`, `model()`,
  `tabBar()`, `lineEdit()`): connect `kept(owner, work)` from
  `src/ui/kept.py`. Python can empty the lambda while Qt still calls it,
  and the app ends ("line ???" in the crash). A test refuses it.
- **A timer's lambda outlives its window,** and an error in it closes the
  app (PyQt aborts; a test fails with "an error inside Qt"). Never
  `QTimer.singleShot(n, lambda: …)` on a widget: use
  `soon(work, widget, ms=n)` from `src/ui/soon.py`, which looks first.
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
- **A screen's data is read back into the project only when it holds that
  project** (SP.12): ask `project_screens.filled(window, name)` before
  `get_data()`, or use `project_screens.characters`.
- **Going on from a project** (another one, a new one, closing) is asked through
  `_confirm_unsaved_changes`, which goes on only when the save really happened
  (`src/ui/leaving.py`). A new way to save returns True only when it saved.
- **LanguageTool** starts a Java server: stop it when the test or script
  ends.
- **A font set in code loses to the style sheet** (found in N.3): the
  app-wide sheet sets every widget's family and size, so `setFont` keeps
  only what sheets cannot say (capitals, letter spacing). Put a role's
  family and size in the widget's own sheet: `fonts.give(widget, role)`
  or `fonts.css(role)`. Test a part's font with the app's sheet applied.

## When a piece is finished

All in the same session (each brief's *When you finish* has the list):

- the piece's tests, then the full suite when it is due (*Tests*); the harness screenshots at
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
