# WritingAid: instructions for a build session

WritingAid is a PyQt6 writing app. It is built piece by piece from the plan
in [docs/publishing/](docs/publishing/). This file is what every session
needs before it starts; the plan's own files hold the detail.

## What to do

The plan was started afresh on 23 December 2026 (the writer: "clear out
the existing plan and checklists"). Everything before it is built; its
plan and checklist are kept as
[README-to-23-dec.md](docs/publishing/README-to-23-dec.md) and
[checklist-to-23-dec.md](docs/publishing/checklist-to-23-dec.md), and its
phase documents (`simple_layout.md`, `speed.md`, `right_context.md` and
the rest) stay as the record of why things are as they are. A session
reads one of those only when its brief says so.

1. Run `git branch --show-current`. It must answer **`look_and_feel_v5`**
   (the writer, 23 Dec: "we will stick to this branch when working"). Stop
   if it does not, and never change branch yourself.
2. Read [docs/publishing/README.md](docs/publishing/README.md) (short):
   *How to work through this plan* and *Rules every piece follows*. Then
   [docs/publishing/write_made_plain.md](docs/publishing/write_made_plain.md)
   whole: what was found on 23 Dec, where each thing on Write goes, the
   ten dangers and the eleven rules every LF piece follows.
3. Do **one piece**: the one the writer names, or the next unticked one in
   the README's tracker. Its brief is in `docs/publishing/pieces/` (388
   on). Read the brief and its *Code to read first*.
4. Finish as the brief's *When you finish* says, then stop. Do not start
   the next piece.

**Pass 5, phase LF (planned 23 Dec): Write made plain.** A new writer
should be able to use the Write screen without being told how. Part 1,
four small fixes (LF.1 to LF.4); a break while the writer reads Part 2 and
answers its questions; Part 2, the larger changes (LF.5 to LF.8, then LF.8b to LF.8e); a
first-time walk (LF.9); one test round and a copy to write with (LF.10).
**No feature is removed, but each has one home** (the writer, 23 Dec:
"lets also plan the removal of multiplicity"): a second menu entry or
button that does the same thing as another is taken off the screen;
shortcut keys stay; every line of `tests/data/layout_capabilities.json`
keeps a passing test; what was taken off, and where the thing now lives,
is listed in the Outcome. Nothing is stored in a project; no model is
needed or run. Setting up models and Export are not in this pass.
**Everything drawn can be seen** (the writer, 23 Dec: "stick to the color
scheme but make sure everything is visible"): words at 4.5 to 1 or better,
marks at 3 to 1, no words under the type scale's smallest size, and only
colours the theme already has; Light's pinned sheet is never edited (the
mend goes on the part's own rule).
**Built first, tested at the end** (the writer, 23 Dec: "lets test the
changes at the end"): a piece writes its tests and runs only that its
files compile and import, the `ALWAYS` files of `scripts/tests_for.py`,
its own tests, and the screen harness for the screens it touched, in both
themes. No `tests_for.py --run`, no full harness, no full suite. Its
Outcome and Round bullet say **"not tested: due in LF.10"** and its mark
is `[~]` until LF.10 has run everything, mended what fails and turned the
marks to `[x]`. Rounds in the new checklist are numbered from 1.
**LF.10 ran on 24 Dec as round 14** and turned LF.1 to LF.9 (with LF.8b to
LF.8e) to `[x]`. A piece built after it has no LF.10 to wait for: it runs
what this paragraph lists, says "not tested: due in the next test round",
and is `[~]` until a round the writer asks for.
**Part 3 (LF.11 to LF.15) ran its round on 24 Dec as LF.16, round 20,**
with the full suite (the writer took LF.10 (a)'s recommendation); all are
`[x]`. **Part 4 (LF.17 to LF.20; the writer, 24 Dec: "ill take all
recommendations") ran its round on 24 Dec as LF.21, round 25,** with the
picker; all are `[x]`. **Part 5 (planned 24 Dec; the writer: "ensure we
can recover from deleted … please empty _deleted after 14 days"):** LF.22 to
LF.29 (with LF.23b) **ran their round on 24 Dec as LF.30, round 35,** with
the picker, after everything was built (the writer, 24 Dec: "the testing
should use the picker. lets implement the work and then test"); all are
`[x]`. README decision 37 says what `_deleted` is for and the one case in
which the app erases without asking at that moment. **Part 6 (planned 25
Dec):** LF.31, speech with no engine (decision 38), then LF.32 to LF.34
(the writer: "ill take the recommendations. delete the old things in
_deleted. DO NOT touch the external usb stick when doing this"), **ran
its round on 25 Dec as LF.35, round 40,** with the picker; all are `[x]`.
In Part 6 no session read or wrote anything under `/Volumes/`: the round
checked the scratch copies round 35 left. Since LF.34 the app erases what
it deleted before LF.24 as well, 14 days after the stamp in the folder's
name (decision 37).
**Phase TK (planned 25 Dec; [talking.md](docs/publishing/talking.md);
decision 39): talk to it, and write by voice. A plan only** (the writer:
"plan this. DO NOT code it."). **No TK piece is built until the writer
says so**, though its boxes in the tracker are unticked: a session that is
not told to build one stops. When built, each follows talking.md's ten
rules, and no session starts dictation, opens a microphone, plays a sound
or asks macOS for a permission.
**Who builds:** pieces are built by Opus sessions; a Fable session plans
and writes the documents.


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
| Only documents changed | Nothing |
| A phase LF piece before LF.10 (the writer, 23 Dec: "lets test the changes at the end"; this stands over each brief's own list if they differ) | Its files compile and import, the `ALWAYS` files of `scripts/tests_for.py`, its own tests, the harness for the screens it touched with `--theme both` |
| A test round (LF.10, or a round the writer asks for after a batch) (the writer, 21 Dec: "build what we can before testing and limit testing to what changed") | `venv/bin/python scripts/tests_for.py --run --most 450 $(find src scripts tests -newer docs/publishing/last_test_round.txt -type f -name '*.py')`: the tests for every file changed since the last clean round, with the `ALWAYS` files; then the harness in both themes, `scripts/layout_capabilities.py --check`, and `scripts/check_project_safety.py` on **copies** of the writer's two projects, never on the real paths; mend, rerun what failed and what the picker names for the mended files; when clean, `touch docs/publishing/last_test_round.txt`. No full suite: what the picker leaves for it is named in the Outcome as "left for a full run" |
| The full suite | Only when the writer asks, or before a branch is merged |

- **Build first, test what changed** (the writer, 19 to 23 Dec): go through
  the pass building what can be built, then test once, limited to what
  changed. The table stands over every brief's "the full suite once".
- **The picker:** `venv/bin/python scripts/tests_for.py --run …` in a test
  round. It names what it leaves for the full suite. The Outcome and Round
  bullet then say **"left for a full run: N files"**, so a commit in
  between is known for what it is.

- **Full suite:**
  `HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest -q -p no:cacheprovider -n 4`
  About 22 minutes (LF.16, 24 Dec): run it in the background, with its output in a file in
  the scratch folder. If the time climbs, count `QApplication.allWidgets()`
  first (`tests/conftest.py` deletes each test's windows).

**Running them**

- **One test run at a time on this Mac, 4 workers at most in all,** and no
  harness, model or speed measurement beside it. Look first:
  `ps aux | grep -E "pytest|screen_harness"`.
- **A home for each test process** (LF.29): `tests/own_home.py`, called first
  in `tests/conftest.py`, gives each process a folder of its own inside the
  home the command gave, and never the real one; `tests/test_own_home.py`
  refuses sharing. Tests in one process still share its home: one that
  needs its own sets `HOME` with `monkeypatch` and `tmp_path`. Nothing of
  the app is imported in `conftest.py` above that call.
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
  the place that page has (since LF.6 the line is Checks ▾ · Read aloud ▾ ·
  Insert ▾ · Draft ▾ · Feedback: "Home" is on the line itself, "Insert" and
  "Draft" are the line's menus, "Review" and "Tests" show in Feedback ▸ More
  reports ▾; `write_made_plain.md` has the map) by itself, and must pass
  `tests/test_first_time_walk.py` (one home, plain words); a new
  screen's row comes from its tab. The panel is Preview · Planner · Feedback
  · Chat; what the code calls the Companion is part of Feedback and has no
  name on screen (LF.5). To show a thing in the panel,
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
- **Never give a timer a signal's `emit`** (`singleShot(0, self.changed.emit)`):
  PyQt does not hold the window, and the app ends if it has gone (LF.15: the
  writer's app closed this way six times on 23 Dec). Use
  `soon(lambda: self.changed.emit(), self)`. A test refuses it.
- **A timer started in a worker thread never rings** (LF.19: Read aloud's
  failures never arrived; LF.27: voice input never wrote what it heard).
  Never call `soon` or `QTimer` from a thread the app started; hand the
  work to the window's thread with `main_turn.in_turn(work)`
  (`src/ui/main_turn.py`). A test refuses it, within one file.
- **One application for a test process** (LF.15): `tests/one_app.py` makes it
  and nothing lets it go; a test takes `QApplication.instance()`, and
  `tests/test_one_app.py` refuses another. Still guard a message box or an
  app-wide event filter with `QApplication.instance()` and
  `sip.isdeleted(widget)`; release filters when their owner goes.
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

- what *Tests* says for the piece; the harness pictures for the screens it
  touched, at the four sizes, in both themes, read by the session itself;
- the brief's **Outcome**: what was built, the names of new files and
  functions, what was left out and why;
- the **README tracker** ticked, with a note in the style of the entries
  above it (`[~]` and why, if it could not finish);
- **checklist.md** (started afresh for pass 5 on 23 Dec; the earlier
  one is `checklist-to-23-dec.md`): a Round bullet in "Where things stand";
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
