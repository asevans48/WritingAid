# Plan: getting a manuscript to a publishable state

The app already has most of the detectors and rewriting tools a revision needs.
What it lacks is one place that answers two questions: **how close is this book,
and what should I do next?** It also lacks any measure of how good its own
checks are. This plan fixes both, and leaves the app with fewer screens and less
duplicated code than it has now.

It is 67 pieces (D.5 was added in 0.2). Each is one file in [pieces/](pieces/), sized for one
coding session, reviewed before it is coded, and leaves the app working when it
is finished.

**After this plan: other formats (phase F, added 26 November 2026).** Sixteen
more pieces make the app work for video story scripts, podcasts, editorial
series and journalism as well as novels, keeping every story feature
(decision 18). They start after the final sweep (9.1).

**After that: the design pass (phase N, added 30 November 2026).** Thirteen
pieces rebuild the app's look as **Nocturne**, a dark theme drawn from the
writer's mocks, with today's look kept as the Light theme. Nothing is
added, removed or renamed; only how it is drawn changes. It is built in
**four phases** (Foundation, The writing desk, The other screens, Finish).
The look is in [docs/design/DESIGN.md](../design/DESIGN.md) and the order
of work in [checklist.md](checklist.md) (decision 26).

**The checklist was started afresh for phase N** on 30 November 2026.
Where this file says "checklist section 1" or "section 3" about a piece
before phase N, it means the earlier checklist, which is in git:
`git show ac3b35b:docs/publishing/checklist.md`.

**After that: one project, its subprojects (phase J, added 10 December
2026).** Fourteen pieces organise the app around the project: its name
is the title of the left sidebar, its subprojects (today's main
manuscript and novellas, each of any kind) sit under it in groups, each
has a plot of its own that other subprojects can link, the project's
timeline ties them together, and another project file can be added as a
subproject. Nothing stored is renamed, a project from before opens and
saves unchanged, and nothing is copied over anything. The design is in
[subprojects.md](subprojects.md) (decision 34).

**Beside it: settings tuned as it writes (phase T, added 11 December
2026).** Seven pieces build a controller that chooses a model's sampling
settings (temperature, top_p, min_p, repetition penalty) from what the
text is doing, learned offline from logged runs on invented prompts and
turned on only where it is measured better than today's fixed settings.
It does not depend on phase J. The design is in
[sampling_controller.md](sampling_controller.md) (decision 35).

**Beside it: the right context, for whatever model is picked (phase X,
added 11 December 2026).** Every task's prompt, rules and context were
read on 11 December. Fourteen pieces (and one added the same day) make each request fit the model
the writer gives its task (the reply decided first), give the search
one way in and a measured score, mend the prompts the reading found
wanting, and let the search be tuned from what the writer says about
what it found. A fifteenth (X.13b) mends the prompts that carry a
character's or the writer's voice. It does not depend on phases J or T. The findings and
the design are in [right_context.md](right_context.md) (decision 36).

**After phase J's first part: a Studio for each subproject (phase B,
added 12 December 2026).** Eleven pieces move the Video Studio into
the subprojects: each subproject, of any kind, can have a Studio of its
own; a project whose Studio already has cards is offered a Video series
subproject made from them, a video for each chapter; a Studio can bring
in another subproject's text, its cards (linked or as a copy), its plot
and what else helps a model; and in a Video series the Studio tab comes
second. Every card stays in the project file, so an older version of
the app still shows them all, and no file of the Studio's is moved. The
design is in [subproject_studios.md](subproject_studios.md) (decision
39).

**After phase J, on a branch of its own: one list, one page, one panel
(phase E, added 15 December 2026).** Fifteen pieces give the app a
new frame, shaped like Vellum: the list at the left is the way to
every screen (no tabs above them), Write has one line of tools, and
the side panel is Preview · Planner · Feedback · Chat, where Preview
shows the open part as its export will look. Every feature and every
screen is kept. There is no second layout: the branch is the trial,
the old drawing stays built and hidden until the last piece, and a
list of everything a writer can do today, made from the running app,
has a test for every line. Nothing is stored in a project. The design
is in [simple_layout.md](simple_layout.md) (decision 41).

**After phase E's preview, in the new frame: articles, op-eds and
papers (phase Z, added 17 December 2026).** Nineteen pieces deepen
Journalism and add a sixth kind, Academic writing. A part gains a
**form** under its kind (News story, Feature, Explainer, Op-ed,
Column, Essay; Introduction, Methods, Results, Discussion…), which
gives its outline, its usual length, its line for a model and its
measures. A model drafts an article or a section **only from what the
writer has put in the part's outline cards,** and the app then lists,
with no model, every figure, name, date and quotation in the draft
that is not in them, and every citation that matches no reference.
Journalism also gains a reader who disagrees for an op-ed, headlines
suggested, a pitch, an interview brought in to pick quotes from, and
a house style (AP or Chicago). Academic writing gains references
(with `.bib` and `.ris` files in), citations in four styles, a
reference list, a paper's package and Export Paper. No new tab,
screen or row: each thing goes where the new frame already has a
place. A Novel is untouched. The design is in
[articles_and_papers.md](articles_and_papers.md) (decision 42).

**On the main line, before phase E's branch: speed (phase SP, added
18 December 2026).** The app was timed on invented projects and each
wait traced to its code. Eight pieces (and two added after the
sweep, SP.9 and SP.10): a measuring script and its
baseline; the window built in about one second instead of two, by not
loading the video libraries until they are wanted; the stored results
of the checks read once instead of six times for each chapter opened;
no pause just after typing stops; a chapter that opens at once, the
part in view checked first; a project that opens without waiting for
the search's index; Plot shown again without being built again; and a
sweep that can be run after any later phase. Nothing looks, reads or
is stored differently, no feature is turned off, and no piece runs a
model. Each piece gives its figure before and after, and says so if
it misses its target. The design and the figures are in
[speed.md](speed.md) (decision 43).

**Work kept from one time to the next (SP.13 to SP.16, added 20
December 2026; not built).** The writer asked whether a chapter's
checks could be stored so that only what changed is looked at, and
whether the search's index could be saved where a computer has room.
Much of it was already so by then (the stored results are read once,
Revise checks only the chapters that changed, the vectors of Search by
meaning are kept). What is left is worked out again each time a
chapter or a project opens, in the background: the marks under the
words, a chapter's figures, the index. Four pieces keep that work in
the app's own folder, found by a hash of the text and of the code
that made it, within a budget the machine's free space sets. Nothing
is written in or beside a project, so a project from before, and an
older version of the app, are untouched; with the folder deleted the
app does everything it did, once more. The design is the section of
that name in [speed.md](speed.md) (decision 45).
The wait that is felt when a chapter opens is planned beside it
(SP.17, decision 46): the next chapter's editor is built ahead, in
quiet moments.

| File | What it is | Who reads it |
|---|---|---|
| This file | How to work, the rules, the tracker, the decisions | Every session |
| [pieces/](pieces/) | One brief per piece | The session doing that piece |
| [inventory.md](inventory.md) | What the app already has | Every session |
| [look-and-feel.md](look-and-feel.md) | How screens should look and behave | Sessions that touch a screen |
| [background.md](background.md) | The critical review, what "publishable" means, sources | You, when reviewing |
| [cut.md](cut.md) | Pieces cut from the plan | Nobody, unless one is restored |
| [../design/DESIGN.md](../design/DESIGN.md) | The look: colours, type, shapes, parts, and what each screen takes from the mocks | Phase N sessions, and any session that touches a screen |
| [subprojects.md](subprojects.md) | Phase J's design: the sidebar, what is stored, a plot for each subproject, links, the timeline, what a model reads | Phase J sessions |
| [sampling_controller.md](sampling_controller.md) | Phase T's design: the environment, the gauges, the action, the reward, offline to online | Phase T sessions |
| [right_context.md](right_context.md) | Phase X: what the 11 Dec reading of every prompt found; the budget, the search, the writer's word and tuning from it | Phase X sessions |
| [subproject_studios.md](subproject_studios.md) | Phase B's design: a Studio for each subproject, what is stored, the video series offered from today's cards, bring in, the tabs | Phase B sessions |
| [simple_layout.md](simple_layout.md) | Phase E's design: the new frame (the list as the way round, one line of tools, one panel), the preview, how every feature is kept with no second layout, the capability list, the branch | Phase E sessions |
| [articles_and_papers.md](articles_and_papers.md) | Phase Z's design: a form for each part, the rule that a draft is made only from the writer's cards and checked against them, what Journalism gains, the sixth kind (Academic writing) with references and citations, where each thing goes in the new frame, what is stored, the dangers and the thirteen rules | Every session doing a Z piece, whole, before its brief |
| [speed.md](speed.md) | Phase SP's design: what was measured on 18 December and how, where each wait goes in the code, the target for each figure, the thirteen dangers and the twelve rules, what was looked at and left alone | Every session doing an SP piece, whole, before its brief |
| [checklist.md](checklist.md) | The design pass, in four phases: what to try, each phase's gate, what to decide, what every piece proves, the order | Every session, and you |

**The briefs of the built pieces.** On 30 November 2026 `pieces/` no longer
held the briefs of the pieces built so far, so their links below lead
nowhere in the working tree. They are in git
(`git show HEAD:docs/publishing/pieces/<name>`). The folder now holds
phase N's thirteen.

## How to work through this plan

For each piece, in tracker order:

1. **Review the piece.** Open its file. Change anything you disagree with and
   write your changes under *Review notes*. The file is the brief, so what is
   written there is what gets built.
2. **Start a fresh session** and say: *"Do the piece in
   docs/publishing/pieces/NN-….md. Read docs/publishing/README.md first."*
   (Or: *"Do the next piece."* The next one is the first unticked line in
   [What is left to build](#what-is-left-to-build-no-server-needed).)
3. **The session ends with** the tests passing, screenshots for any piece with a
   screen, and the piece's *Outcome* section filled in: what was built, the
   names of new files and functions, and what was left out. Nothing is
   committed. **It also updates three things before it stops:**
   - the [tracker](#tracker) below (tick the piece, with a short note if it
     is on trial or part-built);
   - [checklist.md](checklist.md): tick the piece in its section 5, add what
     the writer should try to section 1 as tick boxes, add any decision it
     needs to section 3, and correct the test totals and counts at the top;
   - the *What has changed since this brief was written* section of every
     later brief whose assumptions this piece changed.
   A session that cannot finish says so in *Outcome* (what is done, what is
   not, and why) and leaves the tracker box as `[~]`.
4. **Try it, then commit** if you are happy. The tracker is ticked by the
   session; untick it if you reject the work.

### Keeping usage low

- **One piece per session.** A fresh session carries no earlier conversation.
  Clear the session between pieces.
- **A session reads five short files,** not the whole plan: this one, the
  piece (with its *What has changed* and *Build notes* sections),
  [checklist.md](checklist.md), the inventory, and (for screens) look and
  feel. It learns what earlier
  pieces built from their *Outcome* sections, not by searching the code.
- **The piece names the code to read first.**
- **Run only the piece's own tests while working,** and the full suite when it is
  due: every third piece, stored data, a phase's end, before a gate (18 Dec;
  CLAUDE.md, *Tests*).
- **No sub-agents or multi-agent workflows.** No piece here needs them.
- **Sizes** are S or M. Nothing is larger: the three pieces that were large are
  each split into a design session and one or two build sessions. If a piece
  starts to sprawl, the session stops and says how to split it.

### Who does what

- **Opus 5.5 implements** (the writer's choice, 28 November 2026): one piece per fresh
  session, with no sub-agents. The pieces are specified closely enough for it.
  The session's standing instructions are in [CLAUDE.md](../../CLAUDE.md) at
  the top of the repository, which a session loads by itself: what never to
  do, the commands, the traps already met, and what to update when a piece
  is finished.
- **Three design sessions carry the most risk:** [1.2a](pieces/13-1.2a-readiness-engine-design.md) (the engine every
  later piece builds on), [D.2a](pieces/45-D.2a-one-improve-window-design.md) (one window replacing three) and
  [8.1a](pieces/63-8.1a-job-queue-design.md) (the job queue). They write a design and no code. Review each
  design before its build piece starts; use the stronger model for the design
  session if you can.

## Rules every piece follows

These are the specs agreed earlier. A piece is not done unless it meets all of them.

1. **Three tiers, always.** Every feature works with no AI, with a local model,
   and with a general model (cloud or your own server). Without a model the
   feature gives a plainer result; it never shows an empty screen or an error.
2. **No new configuration.** Models are resolved the way each tool already
   resolves them: `task_llm.build_critique_llm()` for critique-style work,
   `word_suggest.get_llm()` for rewriting, both falling back to the default
   model. Local models get compact prompts (`is_local_llm`). No new settings
   pages, model pickers or API keys.
3. **The writer's voice.** Any rewrite is written in the passage's voice
   (`writer_voice.project_voice`), checked with `rewrite_quality.check_rewrite`,
   and shown with its voice fit. Accepted and rejected changes are logged as
   ratings (`log_rated_rewrite`) when data collection is on.
4. **Clues, not proof.** Word scans and counts nominate candidates. With a model
   set up, the model decides which ones are real problems. Without one, the UI
   says the result is a scan.
5. **The writer accepts every prose change.** Nothing rewrites text on its own.
   Every change shows its reason and a diff, and can be undone.
6. **Intuitive UI.** One main action per screen. Sections open and close and
   remember their state. Panels can always be closed and reopened. Content
   scrolls instead of being squeezed. Everything shown relates to the chapter
   or book in front of the writer.
7. **Nothing crashes the app.** Model work runs in background threads that are
   kept alive until they finish; exceptions never escape a Qt slot.
8. **Tested.** Each piece adds tests (a fake model for the AI tier, none for the
   no-AI tier). Any screen is checked in offscreen renders at the three sizes
   in rule 12, with `HOME` set to a scratch folder. The full suite stays green.
9. **Server prompts wait.** Prompts tuned for the 120B server are written when
   the machine arrives (piece 8.3). Until then the server is treated as a
   general model.
10. **Stay inside the piece.** Do not start the next piece, refactor unrelated
    code, or commit.
11. **Backwards compatible.** Nothing a writer already has may break.
    - **Projects.** Every existing project opens and saves exactly as before.
      New data goes in its own per-project file (as `companion_state.py` does)
      or in optional fields with defaults. The project format version is raised
      only when unavoidable, and then through the existing backup-and-migrate
      path.
    - **Missing or damaged state.** A missing, empty or unreadable state file
      means defaults, never an error.
    - **Older versions of the app.** A project saved by the new version still
      opens in the old one. Do not rename or repurpose an existing field.
    - **Where new data goes.** Unknown fields are preserved only at the top
      level of the project file. A field added inside a chapter, a character,
      the prose profile or any other nested part would be dropped if an older
      version saved the project. So new data goes in a per-project file beside
      the project, or at the top level of the project file, never inside a
      nested part (unless piece 0.4 has made those parts keep unknown fields).
    - **Settings.** Existing settings keep their names and meanings. With no
      changes made by the writer, every existing tool behaves as it does today.
    - **Screens and shortcuts.** Existing menus, buttons, right-click items and
      shortcuts keep working, and tabs that can be detached into their own
      window can still be detached. Anything retired under 0.2 leaves a pointer to
      where it went for at least one release.
    - **Updating the app.** A piece that simplifies a screen changes what is
      shown, never what is stored. After an update, every project, settings
      file and saved window layout from the version before opens with
      nothing missing; settings no longer used are left in place and
      ignored, never deleted, so the older version still finds them. Each
      declutter piece proves it with a test that opens a project and settings
      saved before the piece and checks the chapter text is unchanged after
      open, save and reopen.
    - **Code.** Functions used elsewhere keep their signatures; new parameters
      are optional. Existing tests pass unchanged, or the piece explains why
      one had to change.
    - **Stored learning.** Ratings, style sheet rules, story memory, flag
      verdicts and critique history written before the change are still read.
    - **Test for it.** Each piece that touches stored data adds a test that
      loads a project saved before the change, saves it, and loads it again.
    - **Features stay.** Every feature in the app was added because it helped.
      No piece removes something a writer can do today. A piece that merges
      or moves a screen includes a **capability checklist**: each thing the
      old screen could do, and where it is now. The piece is not done until
      every line is ticked.
    - **Trial, then retire.** A replacement is built alongside what it replaces.
      The old screen or section stays, unchanged, until you have used the new
      one on both projects and agree to retire it. Retiring is then its own
      small step. This is the one exception to rule 13's "replace, do not
      stack", and it is temporary.
    - **Defaults do not flip under you.** A changed default applies to new
      projects. An existing project keeps its behaviour and is offered the
      change.
    - **Novellas stay.** A project can hold a main manuscript and novellas.
      Readiness, the scorecard, stages, the queue and the editorial letter all
      work per manuscript, and a chapter in a novella is treated exactly like
      one in the main manuscript. No piece may assume a single manuscript.
    - **Not only novels (from 26 November 2026, decision 18).** A project
      will have a kind (Novel, Video series, Podcast, Editorial series,
      Journalism), and the words "chapter", "novella" and "manuscript"
      will come from the kind. Until phase F builds that, a piece that adds
      or moves text shown to the writer keeps those words in one place per
      screen (a constant or a small function), not scattered through the
      code, so F.1 can replace them. A Novel project must never change
      because of another kind.
    - **Two live projects.** Two projects are in daily use. Anything learned or
      stored by a new feature is kept per project. Nothing a piece does in one
      project may change what the other shows. Before a piece that touches
      stored data is tried on a real project, the safety check from 0.3 is run
      and a checkpoint is taken.
12. **Fits any screen.** From a small laptop to several large monitors.
    - **Small.** The smallest supported screen is 1024 × 600 (confirmed). Every
      new or changed window is usable at that size. It opens
      no larger than the screen it is on, and its main buttons are always
      reachable without scrolling.
    - **Scrollbars.** Anything that can outgrow its space scrolls: long lists,
      long text, side panels, and any dialog taller than the screen. Nothing is
      squeezed below a readable height, and nothing is cut off.
    - **Large.** On a wide screen the layout uses the room (more columns, side
      panels open by default) and reading text keeps a comfortable line length
      and does not stretch edge to edge.
    - **Enlarged.** Layouts hold up at 150% and 200% text scaling. No fixed
      pixel heights on anything that contains text.
    - **Several screens.** Windows remember their size and which screen they
      were on, and reopen on a visible screen if that monitor is gone. Panels
      that can be popped out can be moved to another screen.
    - **Check it.** Render at 1024 × 600, 1440 × 900 and 2560 × 1440, and once
      at 150% scaling, using the harness from U.2. From phase N: in both
      themes, Nocturne and Light.
13. **Declutter. Never add without taking away.**
    - **No new top-level tabs and no new dialogs** where an existing screen can
      show the same thing. The scorecard lives inside the existing Critique
      tab. Fixes appear in the existing Companion.
    - **Replace, do not stack.** A piece that adds a visible button, tab, menu
      item or section names the one it replaces or folds in. If it replaces
      nothing, the piece says why the addition is worth the space. Replacing
      means the ability moves, never that it is lost (rule 11).
    - **Show less by default.** One primary action is visible. Secondary
      actions sit behind a single "More" control. Rarely used options stay in
      menus.
    - **Count it.** Piece 0.2 records how many tabs, panel sections, right-click
      items and visible buttons each main screen has today. No piece may raise
      a count, and the declutter pieces must lower them. The harness (U.2)
      reports the counts.
14. **Leave the code smaller.**
    - **New code goes in new, small modules.** Nothing is added to a file that is
      already over 3,000 lines beyond the few lines needed to call the new
      module. Six files are over that today; `main_window.py` is over 15,000.
    - **Use the shared parts.** No new copy of the provider list, the
      background-thread pattern, the screen-fit code or a colour value.
      From phase N a colour, a font and a corner come from the theme's
      tokens ([DESIGN.md](../design/DESIGN.md)); a screen never writes a
      colour value.
    - **Refactors change no behaviour.** A refactor piece moves or merges code,
      keeps the old import paths working, and passes the existing tests
      unchanged. It is never mixed with a feature in the same piece.
    - **Measured first where quality could shift.** A refactor that touches a
      check runs the benchmark (Q.2) before and after and shows the same
      numbers.

15. **Nothing is overwritten and nothing is lost.** This applies to every piece
    and most of all to refactors and format changes.
    - **One way to change the manuscript.** Text reaches a chapter only through
      the editor's existing path (`_replace_span` in the editor, then the
      normal save). No new code writes chapter files or the project file
      directly, and no piece changes `save_project`, `load_project` or the
      chapter save and load functions unless that is the piece's stated job.
    - **A refactor changes no stored name.** It may move and merge code. It may
      not change the name, place or layout of anything saved: the project
      file and its fields, chapter folders and their `revision_NNN.md`,
      `plan.md` and `backup_*.md` files, novella folders, the files beside a
      project (`companion_state.json`, `critique_history.json`), the settings
      files and their setting names, the ratings database and its columns, or
      the words stored inside them (provider names, the names of style checks,
      Companion section names, rating values).
    - **A format change is its own piece, never part of a refactor,** and
      follows five steps: it only adds; it stamps a version; it keeps reading
      the old format for good; before the first write in the new format it
      copies the old file aside, as the project file already does; and it is
      tried on a copy of each real project with the safety check before it is
      used on the real one.
    - **Unreadable is not empty.** If a stored file exists but cannot be read,
      the app must not treat it as empty and save over it. It keeps the file,
      sets it aside under a new name, and tells the writer. (Built in 0.4.)
    - **Safe writes.** Every stored file is written to a temporary file and
      swapped in, so an interrupted save leaves the old file whole. (Built in
      0.4; every new store uses it.)
    - **Late results are checked before they land.** Work that finishes in the
      background is applied only if the chapter is the one it was made for and
      the text it would replace is still there, unchanged. Otherwise it is
      offered to the writer or dropped. It never overwrites blind.
    - **Tests never touch real work.** Tests use temporary projects and
      temporary stores. A piece that adds a store adds it to the test set-up
      that redirects stores to a temporary folder.
    - **Checked before and after.** For any piece marked as touching stored
      data, the writer takes a checkpoint, then runs the safety check on both
      projects and records the app's stores before the session, and runs both
      again after:

          venv/bin/python scripts/check_project_safety.py "<project file>"
          venv/bin/python scripts/check_project_safety.py --stores-record before.json
          venv/bin/python scripts/check_project_safety.py --stores-compare before.json

      A writing-only checkpoint (untick "Include Video Studio" when creating
      it) is enough for this. It takes seconds instead of minutes, and
      restoring it leaves the Video Studio as it is.

16. **The writer's machine and their choice** (the writer, 20 Dec; checklist
    PC (f)). Writers may have no model, choose to work without one, use an
    online frontier model, have plenty of room, or have a Chromebook with
    very little. Every feature works with no model and on a small machine.
    Heavy work is put off until it is wanted, runs in the background, can be
    stopped, and is sized to the machine. Nothing large is loaded at start or
    kept in memory longer than it is needed. A picture is read at the size it
    is drawn. Where a step can be timed, `scripts/measure_speed.py` times it
    before and after. This tool is the free way in to a publishing
    ecosystem: it has to be good on the smallest machine first.

## Refactors

There is no separate refactor document. Refactoring is part of this plan in two
ways:

- **Rule 14** above applies to every piece: new code goes in small new modules,
  shared parts are reused, and nothing is added to the six files that are
  already over 3,000 lines.
- **Rule 15** governs what a refactor may not touch: no stored name, place or
  layout changes, and no change to how projects are saved or loaded.
- **Six refactor pieces** change no behaviour and are placed where they make
  the next features smaller. Each has a *Data safety* line saying what it
  must leave alone and how that is checked:
  - [R.1](pieces/06-R.1-one-list-of-model-providers.md) One list of model providers (today copied in 26 places)
  - [R.2](pieces/07-R.2-one-way-to-run-background-work.md) One way to run background work (today eight copies)
  - [R.3](pieces/08-R.3-move-the-checkers-out-of-the-editor-file.md) Move the checkers out of the 5,700-line editor file
  - [R.4](pieces/11-R.4-one-style-analyser-not-two.md) One style analyser, not two
  - [R.5](pieces/22-R.5-take-the-revision-wiring-out-of-the-main-window.md) Take the revision wiring out of the 15,000-line main window
  - [R.6](pieces/13b-R.6-one-function-for-the-editors-flags.md) One function for the editor's flags (added by 1.2a)
- **One more, which does change where state is stored,** and so needs your
  decision first: [R.7](pieces/22b-R.7-one-state-file-per-project.md) One
  state file per project, not per folder (found in 3.3).
- **The declutter pieces** (D.1 to D.9) are the equivalent for screens. That
  group, with the interface sweep (U.3a, U.3b), is where the interface gets
  simpler: see [Where the interface gets simpler](#where-the-interface-gets-simpler).

A general split of the main window and the settings dialog is not in the plan
(open decision 4).

## Other documents

**What to do next:** [checklist.md](checklist.md) has the order of work from
here: what to try, what to decide, and the remaining pieces in sequence.

This plan governs new work on the revision features. The other documents
describe the app as it is:

- [DESIGN_v1.md](../design/DESIGN_v1.md) (it was `DESIGN.md` at the top of
  the repository until 30 November 2026): architecture, the configuration
  model and the product principles. The plan's rules build on its
  principles and are stricter where they differ.
- [DESIGN.md](../design/DESIGN.md): the look being built (Nocturne).
  [DESIGN_v2.md](../design/DESIGN_v2.md): the look before it, kept as the
  Light theme.
- [README.md](../../README.md): what the app does and how to install it.
- [AI_AGENTS_GUIDE.md](../AI_AGENTS_GUIDE.md): the assistant's modes. Piece 3.1
  adds one action to the assistant and updates that guide.
- [multi_window_architecture.md](../multi_window_architecture.md): detachable
  tabs. D.4 must keep them working.
- [MAP_BUILDER_IMPROVEMENTS.md](../MAP_BUILDER_IMPROVEMENTS.md): a separate
  backlog for the map builder, outside this plan.

A piece that changes what one of these documents describes updates that
document in the same session.

## Shortest useful route

If usage is tight, these 22 pieces give a measured, decluttered app with a
working path. Everything else can wait or be dropped.

0.1, 0.2, 0.3 · U.1, U.2 · R.3 · Q.1, Q.2 · P.5 · 1.1, 1.2a, 1.2b, 2.1, 1.3,
1.4 · R.5 · 2.2 · 3.1, 3.2, 3.3 · D.1, D.3

If the two books' voices are bleeding into each other's suggestions now, add
V.1, V.2 and V.4.

## What is left to build (no server needed)

Written 28 November 2026. Everything here can be built without the remote
server. Build in this order, one piece per session; tick here and in the
[tracker](#tracker) as each is done.

**First**
1. [x] [G.1](pieces/90-G.1-a-kind-for-each-manuscript.md) A kind for each
   manuscript (M). Built 28 Nov (round 40): the stopped session's code
   reviewed and finished. Every later hybrid piece uses its lookup
   (`project_kind.kind_of`, `as_manuscript`).
2. [x] [S.1](pieces/109-S.1-small-changes-from-the-answers.md) Small changes
   from the answers (M: twelve small things, each with its own test). Built
   28 Nov (round 41): all twelve; comma and foreign-phrase figures in
   `check_scores.md` and `miss_rates.md`.
3. [x] [M.1](pieces/110-M.1-one-model-at-a-time.md) One model at a time (S).
   Built 28 Nov (round 42): one lock for the on-device model on this
   computer (`src/ai/device_lock.py`), shared by the app and the scripts.
   No model measurement needs the app closed: a run waits for the model
   (`--no-wait` stops instead); a model on a server never waits.
4. [x] **Two model reruns** (done 28 Nov, round 42b: P.5 16 of 21, clean 2.98 per 1,000 with the model against 0.99 without; claims model 26%) (no brief; a short session, after M.1. *The
   writer, 28 Nov: run the local models without asking, one at a time*;
   never alongside the tests): `venv/bin/python
   scripts/measure_misses.py --model --editor --limit 3 --cases 4` and
   `venv/bin/python scripts/score_claims.py --model`. Write the figures to
   `miss_rates.md` and the F.8 brief, and record them under P.5's and
   F.8's items in the checklist's section 3.
5. [x] [M.2](pieces/111-M.2-checks-scored-from-your-answers.md) Checks
   scored from your answers (M). Before the pieces below, so their checks
   and model notes are scored this way from the start. Built 28 Nov
   (round 43): every answer counted per kind (and per model) in 4.3's
   store; figures in Prose Profile ▸ Checks; Right · Not right on the
   Hook and Claims reports' scored lines; Hard to say and Could be
   misheard offered as trials in scripts.

**Hybrid projects** (each needs G.1)
6. [x] [G.2](pieces/91-G.2-adapted-from.md) Adapted from (M). Built 28 Nov
   (round 44): a part is marked Adapted from parts of another manuscript
   (the tree's chapter right-click ▸ Adapted from ▸, and the series page's
   Status menu); a quiet note when a source changes, with Show what
   changed and Mark as reviewed. Stored in `kind.json` (`"adapted_from"`).
7. [x] [G.15](pieces/104-G.15-one-release-calendar.md) One release calendar (S).
   Built 28 Nov (round 45): on the series page of a project with more
   than one manuscript, **Show: This manuscript · Everything, by date**;
   every part of every manuscript by publish date, What's next across
   them, exports to CSV and `.ics` (titles only). Nothing new stored
   (`src/data/release_calendar.py`, `src/ui/release_calendar_ui.py`).
8. [x] [G.13](pieces/102-G.13-a-voice-for-each-format.md) A voice for each format (M).
   Built 28 Nov (round 46): in a project whose manuscripts are of more
   than one kind, the voice is read per kind (written, spoken, article;
   `src/ai/format_voice.py`), and every "in my voice" action uses the
   one of the manuscript it works on, saying which; Prose Profile ▸ Your
   voice; a speaker's voice for scripts with two or more speakers
   (`"voice_speaker"` in `kind.json`, only when chosen). One-kind
   projects unchanged.
9. [x] [G.12](pieces/101-G.12-one-canon-across-formats-and-the-spoiler-guard.md)
   One canon across formats, and the spoiler guard (M; needs G.2).
   Built 28 Nov (round 47): in a hybrid project each part's story read
   also sees the other manuscripts' facts, and a contradiction with one
   is a note with both places (`src/ai/canon_across.py`); a part is read
   against the part it is adapted from without a model
   (`src/utils/pair_checks.py`); the spoiler guard notes a part that gives
   away what another manuscript tells later (`src/ai/spoiler_guard.py`).
   All notes, never counted; under Continuity in the Critique
   (`src/ui/canon_ui.py`). One-manuscript projects unchanged. Local model
   (Cydonia, cross-format cases): 8 of 11 differences, 0 on retellings;
   spoiler guard 0 of 2 (`miss_rates_cross_model_28nov.md`).
10. [x] [G.14](pieces/103-G.14-start-an-adaptation.md) Start an adaptation
    (M; needs G.2 and G.13). Built 28 Nov (round 48): a part's right-click
    in the tree ▸ **Adapt into ▸** (each other manuscript, or ＋ New
    manuscript… with a kind) makes a new, empty, planned part linked
    Adapted from it, its plan the source's scenes (people, key lines, the
    target length); **Draft it** asks the writer's model (Settings ▸
    Per-Task Models ▸ Adaptation drafts, else the Writing model) for a
    first draft in the new kind's form and voice, one section at a time,
    shown until Accept or Discard (`src/ai/adaptation.py`,
    `src/ui/adaptation_ui.py`). No new stored key: what is saved is the
    new part, its plan and G.2's link; one new setting, `model_for_adaptation`.

**Video and podcast**
11. [x] [G.3](pieces/92-G.3-the-two-column-script-and-the-shot-list.md) The two-column script and the shot list (M).
    Built 28 Nov (round 49): **Two columns…** in a Video series' 🎬 Cue
    or speaker menu (the Insert tab's 📝 arrow, right-click ▸ More,
    Ctrl+Shift+K) opens a read-only window, said beside shown with the
    time down the side, click a row to go there, Copy and Export (Word,
    HTML); two new cue words, `[TEXT: …]` and `[GFX: …]`; a **Shot list**
    in the Video package and in Export Script's save box ("Word, also the
    shot list"), a **Sound sheet** in the Podcast package. Nothing new
    stored (`src/data/script_columns.py`, `src/ui/script_columns_ui.py`,
    `src/export/two_column_export.py`).
12. [x] [G.6](pieces/95-G.6-talk-time-and-breaks.md) Talk time and breaks (S).
    Built 28 Nov (round 50): **Who speaks…** in a Podcast's 🎬 Cue or
    speaker menu (and a Video series' with two voices or more): each
    speaker's time and share in the part and across the season, Not
    labelled for the rest, a note (never a flag) over a share the writer
    sets (off to start; `"talk_share"` in `kind.json`, only when set);
    talk time in the Podcast package's Speakers. Breaks take a length
    (`[AD BREAK 60s]`, `[AD BREAK: sponsor, 1:30]`, a new `[BREAK: …]`),
    shown beside the minutes ("+ 2 min of breaks") and listed with their
    times in the Sound sheet and the show notes; a break with no length
    counts nothing, as before (`src/data/talk_time.py`,
    `src/ui/talk_time_ui.py`; the parser stays `script_marks`).
13. [x] [G.4](pieces/93-G.4-teleprompter-and-captions.md) Teleprompter and captions (S).
    Built 28 Nov (round 51): Export Script's and Export Transcript's save
    box gains five types after its old ones: **Teleprompter** (.txt),
    **Teleprompter, with [pause]** (.txt), **Teleprompter, full screen in
    a browser** (.html, large type on black, a Show [pause] tick on the
    page) and **Captions, estimated times** (.srt, .vtt; two lines of 42,
    timed from the pace and the timed breaks, `script_marks.seconds_at`'s
    figures). Only what is said, Say it as on the teleprompter, cues and
    headings left out. Nothing new stored; no screen changed
    (`src/data/prompter.py`, `src/export/prompter_export.py`). Not timed
    from a narration: the audio export keeps no timings.
14. [x] [G.5](pieces/94-G.5-the-pacing-map.md) The pacing map (S).
    Built 28 Nov (round 52): in the Critique's Hook & Retention report,
    each video's or episode's Pacing part gains **The pacing map**: a
    strip along its minutes (a mark at each visual cue, or each change of
    voice and music or sound cue, and each break; F.6's flat stretches
    shaded under it), each stretch over the limit with nothing new as a
    line with its ↗, one line for a script with no cues, and the marks as
    a list. A measure (6 of 8 on new marked scripts,
    `benchmark/spoken/pacing.json`), scored from your answers as
    `hook:still`. The limit (video 45 s, podcast 3 min) in Prose Profile ▸
    Length; stored only when changed (`"pacing_limit"` in `kind.json`)
    (`src/data/pacing_map.py`, `src/ai/pacing_report.py`,
    `src/ui/pacing_map_ui.py`).
15. [x] [G.7](pieces/96-G.7-the-guest-sheet.md) The guest sheet (S).
    Built 28 Nov (round 53): **Guest sheet** in a Podcast's or Video
    series' package (one more document in its list; no new screen): the
    guests from People / Characters (Guests ▾), for each an introduction
    to read out, the questions in order with follow-ups (tick as asked,
    drag or right-click to move) and Avoid; ✍ Fill in from their page and
    the plan (no model) or ✍ Draft questions with the writer's model,
    which is sent only the page and the plan (never notes, sources, F.9's
    fields, Avoid; a planted marker tested); **Insert into the script**
    puts `HOST: …` lines at the cursor in Write, replacing nothing; Copy,
    Word and Markdown. Stored as the part's document in `submission.json`
    (`podcast_guests` / `video_guests`, earlier versions kept)
    (`src/data/guest_sheet.py`, `src/ai/guest_questions.py`,
    `src/ui/guest_sheet_ui.py`).
16. [x] [G.8](pieces/97-G.8-bring-in-a-transcript.md) Bring in a transcript (M).
    Built 28 Nov (round 54): **＋ New episode from a transcript…** on a
    Podcast or Video series manuscript's right-click in the tree (and its
    parts'): an .srt, .vtt, text or Word file; a preview first (the
    speakers, each matched to a known person, a new person or left as
    written; the length; Times as a heading every 1 to 10 minutes or none;
    what will be made; Cancel changes nothing); then a new part at the
    end, its text put in through the editor, marked recorded, the ear
    checks off for it to start (Style checks ▸ Check this transcript for
    the ear too). A malformed file is refused in a sentence. Stored in
    `kind.json` (`"transcripts"`) only once used (`src/data/transcript_import.py`,
    `src/ui/transcript_ui.py`).

**Articles**
17. [x] [G.9](pieces/98-G.9-the-quote-ledger-and-the-fact-check-sheet.md) The quote ledger and the fact-check sheet (M).
    Built 28 Nov (round 55): in a true story the Critique's Claims tab
    gains **View: Claims · Quotes**; Quotes lists every quotation (curly,
    straight, single, `>` block) with who said it (matched to People), its
    source, the source's date, on the record or not, ↗ to it, and a state
    the writer sets (Unchecked · Checked against the recording or notes ·
    Approved by the speaker); no source, or a named person whose source is
    off the record, first; "also in Part 3, worded differently". Export
    the claims list… gains the **fact-check sheet** (Word, HTML, CSV;
    public source details only). No model. The finder: 35 of 36 right,
    the speaker 30 of 35 (`benchmark/nonfiction/quotes.json`). Stored in
    `kind.json` (`"quote_states"`) only once set (`src/utils/quote_finder.py`,
    `src/data/quote_ledger.py`, `src/ui/quote_ledger_ui.py`,
    `src/export/fact_check_export.py`).
18. [x] [G.10](pieces/99-G.10-right-of-reply-and-corrections.md) Right of reply and corrections (S).
    Built 28 Nov (round 56): in a true story, a person's People page gains
    **Asked for comment** (when, how (private), about what, the answer, a
    tick **Say so in the article**); the Claims tab's view line gains
    **Right of reply**, each allegation against a named person with "asked
    12 Nov, no reply" or "not asked" (not asked first; a note), and the
    ticked sentence offered with **Insert after this sentence** (through
    the editor, never by itself). A published article part's package gains
    **Corrections** (＋ Add a correction); Export Article prints them at the
    end, newest first; the series page marks the part "Published · ✎ 2".
    No model. Stored only once used: `kind.json` (`"people"` → `"asked"`)
    and `submission.json` (`"article_corrections"`)
    (`src/data/right_of_reply.py`, `src/data/corrections.py`,
    `src/ui/asked_for_comment_ui.py`, `src/ui/right_of_reply_ui.py`,
    `src/ui/corrections_ui.py`).
19. [x] [G.11](pieces/100-G.11-title-variants-and-fit-to-length.md) Title variants and fit to length (S).
    Built 28 Nov (round 57): the Article package's list starts with
    **Headline** (one a line; it follows the part's title until changed),
    the Standfirst gains **＋ Another standfirst**; under a Headline,
    Standfirst, Title options, Thumbnail text or Episode title, **Which to
    use**: each variant with ✓ on the one to use (**Use this**), its length
    ("40 of about 60 characters") and whether the piece delivers it, no
    model ("“Seven mistakes”: the text lists five"); **Use as the title**
    renames the part through the tree; Export Article prints the marked
    headline and standfirst; the Critique's model adds its view per
    variant, a note scored through M.2. A part over its target shows
    **Length: … over your target · Where to cut**: the sections, the
    longest marked, **Tighten in Improve ↗** on each (nothing cut for the
    writer). Stored only once a variant is marked: `"use"` in the
    document's entry in `submission.json` (`src/data/title_variants.py`,
    `src/data/fit_length.py`, `src/ui/title_variants_ui.py`).

**Novels and every kind**
20. [x] [G.16](pieces/105-G.16-series-tools-for-novels.md) Series tools for novels (M; needs G.12).
    Built 28 Nov (round 58): **Order in the series…** on the tree's
    right-click on a manuscript (two or more manuscripts) puts the books (or
    seasons) in reading order; then a later book's chapter shows **From the
    earlier books ▸** at the end of the Companion's Where you left off
    (where each person was left, open threads, facts fixed so far; no
    model), its package gains **Previously** (every earlier chapter's
    summary in order without a model; a page of prose in the book's voice
    with one, marked as a draft, kept with the package's drafts and their
    versions), and the story read takes it against the earlier books' facts
    (G.12's notes, **Across the books**, never counted). With no order
    nothing changes. Stored in `kind.json` (`"book_order"`) only once set
    (`src/data/book_order.py`, `src/ai/series_carry.py`,
    `src/ai/series_recap.py`, `src/ui/book_order_ui.py`,
    `src/ui/series_carry_ui.py`, `src/ui/series_recap_ui.py`).
21. [x] [G.17](pieces/106-G.17-readers-comments.md) Readers' comments (M)
    Built 28 Nov (round 59): **Import Readers' Comments…** (File, and a
    link at the foot of the side panel's Feedback tab) brings a Word file's
    comments and tracked changes, or a list of notes (.txt, .md, .csv),
    into the open manuscript, for every kind. A preview first (each
    reader, how many placed on their words, on their chapter, not placed,
    the suggestions, how many brought in before); Cancel changes nothing;
    the same file twice adds nothing. Feedback ▸ **Readers** (only once
    something is brought in): each note with the reader's name, Go to,
    Dismiss, a reader filter, Dismiss a reader's notes… (asks first, Undo,
    Bring them back). Tracked changes are suggestions on the Companion's
    Next fixes card, Accept or Decline one at a time; the import never
    changes the text. No model; readers' names stay in
    `<project>.readers.json`, only once something is brought in
    (`src/data/reader_import.py`, `src/data/reader_notes.py`,
    `src/ui/readers_ui.py`; `docx_import.review_marks`). No count rises.
22. [x] [G.18](pieces/107-G.18-callbacks.md) Callbacks (S)
    Built 28 Nov (round 60): **Said before ▸** at the end of the
    Companion's Where you left off, on a part with earlier parts (a
    Novel's only in a later book of a series): the earlier parts that
    mention the same people, places or topics (by order, and by date where
    set; never a later part), each with its date and sentence, **Open**
    and **Insert a callback** (a bracketed reminder at the cursor, through
    the editor, nothing replaced); the promises not yet returned to (the
    plain phrases, no model; with the writer's model, its notes with
    Right · Not right, scored as `model:promise|<model>`). A video's
    Description and an episode's Show notes gain **Mentioned** with the
    earlier parts' links. Nothing new stored (`src/ai/callbacks.py`, its
    `promise_phrases()` for C.18; `src/ui/callbacks_ui.py`). No count
    rises.

**Characters** (added 28 Nov at the writer's request; decision 21; before the sweep so it covers them)
22a. [x] [C.1](pieces/113-C.1-the-tests-tab-emotion-personality-and-voice.md) The Tests tab: emotion, personality and voice (M; a model adds to it). Adds Skyfall to the download list and the prompts module
    Built 28 Nov (round 61): Write ▸ **Tests**, a fifth ribbon tab after Draft
    (inner tabs 4 → 5, as agreed): 🎭 Emotion, 🧠 Personality, 🗣 Voice ▾ (Lines
    out of voice, Test an emotion ▸ a character ▸ an emotion or A situation…),
    🎤 Interview ▾ (greyed, C.2), and Model: <short name> ⇄ Change… (the
    downloaded models and task servers for this session; Use for Character
    tasks saves `model_for_character` only). Results under a **Tests** heading
    at the top of Details, newest first, with Go to, Right · Not right per model
    (the scan's under `scan`), Sounds like them · Doesn't, Copy and Keep (the
    character's notes only). Without a model: the emotion scan (20 of 34 right
    on `benchmark/characters/emotion.json`; Cydonia 24B 30 of 34), your notes and their lines'
    measures, the voice scan, "needs a model"; a failed or slow model gives
    the same with one sentence why (T1 to T11). Skyfall 31B v4.2 in the download
    list. A model's readings only in `<project>.readiness.json` ▸ `"tests"`
    (`src/ai/character_prompts.py`, `src/ai/character_tests.py`,
    `src/ui/tests_tab.py`, `src/ui/tests_cards.py`; `scripts/score_emotion.py`,
    `docs/publishing/emotion_scores.md`). No other count rises.
22b. [x] [C.2](pieces/114-C.2-character-interview.md) Character interview (M; needs a model for the answers; needs C.1)
    Built 28 Nov (round 62): the AI Assistant's **Interview** mode, opened
    from Write ▸ Tests ▸ 🎤 Interview ▾ (no longer greyed), 🎤 Interview… on a
    character's page, or the Mode list: 🎤 <name> ▾, As they are at the end
    of [the book ▾ / each part], Model ⇄ Change… (shared with the Tests tab),
    🗂 Kept ▾ (reopen, delete after asking). Prompt 5 in
    `character_prompts.PROMPTS` with its OOC form; only the style sheet's
    facts up to the chosen part reach the model (and a later book's earlier
    books). After each answer the no-model fact check ("this goes against:
    …"), Save to their page (the notes only) and Copy. Without a model or
    when it fails: the plain line, their notes and lines, nothing stored.
    Kept: `<project>.readiness.json` ▸ `"interviews"` ▸ character id, the
    newest 20 (asks once before dropping one). Hidden in a true story
    (`src/ai/character_interview.py`, `src/ui/interview_chat.py`). No count
    rises; Ask another the same left to section 3.
22c. [x] [C.3](pieces/115-C.3-emotional-state-in-the-critique-and-in-suggestions.md) Emotional state in the Critique and in Suggestions (M; needs C.1)
    Built 28 Nov (round 63): Revise ▸ Critique ▸ Reports to run gains
    **Emotion**, a tick box shown for every kind but a true story and
    unticked to start (All leaves it; the tick remembered per project in
    `readiness.json` ▸ `"emotion_report"`). Ticked: prompt 6 on each chapter
    by scene with the Character model (else the Critique's): per character
    a strip of the scenes and its list with Go to, and the model's notes
    (jump, no reaction, told, flat, against the notes) with Right · Not
    right, counted as `model:arc|<model>`, issues only at 20 answers, four in
    five; without a model or when it fails, the scan by scene and its told
    notes (`model:arc|scan`). The Whole manuscript row joins each
    character's arcs across the book (a model's arc kept with C.1's
    readings, kind `"arc"`). Suggestions: prompt 7 adds the passage's
    reading (the Tests tab's when current, else read first) with the rule
    to keep it, and **Suggestion 4 · show the feeling** where a feeling is
    told; the rewrite check notes "changes Mara's fear to calm". The prompt
    with no reading is byte for byte as before (`src/ai/emotion_report.py`,
    `src/ui/emotion_report_ui.py`, `src/ai/emotion_suggestions.py`). No
    count rises.

**More tests** (proposed 28 Nov, decision 22; [tests_tab.md](tests_tab.md) has the tests and the rules without a model; answered 28 Nov: the recommendations; each needs C.1)
22d. [x] [C.4](pieces/116-C.4-who-said-it.md) Who said it? (S; a model adds to it)
    Built 28 Nov (round 64): Write ▸ Tests ▸ 🗣 Voice ▾ ▸ **Who said it?** on
    the highlight or the scene at the cursor (the card says which scene).
    The answer key is each line's tag or beat; a line without one is shown,
    not scored. Without a model, the scan gives each line to the nearest
    speech profile from the speakers' lines elsewhere in the open
    manuscript (a speaker with fewer than five is left out and named); with
    one, prompt 8 on the same lines. The card: the figure beside chance,
    each line with chosen and tagged speaker and Go to, "mistaken for", and
    "Mara and Jonah sound alike here" with Right · Not right (per model, the
    scan's under `"scan"`); **Try it yourself** (names hidden, a menu per
    line) and **Show the answers** (your score beside the scan's and the
    model's); **Keep the score** keeps a scan's or your score in
    `readiness.json` ▸ `"tests"`, nothing before. The scan: 163 of 331 lines
    on 41 passages of published novels, chance 158 (shown: above two in
    five; section 3 asks); Cydonia 24B (compact) 67 of 154, chance 74. `src/ai/who_said_it.py`, `src/ui/who_card.py`,
    `scripts/score_character_tests.py`, `benchmark/characters/who.json`. No
    count rises (the Tests tab reports 2 menu items beside "write", was 1).
22e. [x] [C.5](pieces/117-C.5-whose-head.md) Whose head? (S; a model adds to it)
    Built 28 Nov (round 65): Write ▸ Tests gains **🎬 Scene ▾** (agreed)
    with **Whose head?** on the highlight or the scene at the cursor: a
    strip of each paragraph's point of view against the chapter plan's
    ("planned: Mara · this scene: Mara, then Jonah in paragraph 4"), each
    slip with its words, Go to and Right · Not right · **Meant** (counted as
    "intended"). Without a model the Companion's head-hop rule, moved (not
    copied) to `src/ai/pov_scan.py`, on every paragraph; first person told
    from one head; no plan: the plain line and the notes. With a model the
    book check's stored slips when current (no call, no model loaded),
    else prompt 9; all-knowing narration said. The scan: 7 of 13 planted
    slips, 2 false, on 20 marked passages (`benchmark/characters/pov.json`);
    Cydonia 24B (compact) 12 of 13, 13 false, all-knowing said 0 of 3. At 1024 × 600 with Details open and at 150% Emotion and
    Personality fold into 🎭 Character ▾. A model's reading kept as C.1's
    (kind `"pov"`); a scan never (`src/ai/whose_head.py`,
    `src/ui/pov_card.py`, `scripts/score_character_tests.py --test pov`).
    No count rises (the Tests tab reports 6 buttons, 3 menu items beside
    "write").
22f. [x] [C.6](pieces/118-C.6-cold-read.md) Cold read (M; a model adds to it)
    Built 29 Nov (round 66): Write ▸ Tests ▸ 🎬 Scene ▾ ▸ **Cold read**, after
    Whose head? (👁 Reader ▾ is not added for one test: the first of C.15 to
    C.18 adds it and moves Cold read there), for every kind: in a true story
    a new **📄 Passage ▾** holds it while the character buttons stay hidden.
    On the highlight or the scene at the cursor. Without a model the scan of
    what a first reader trips on, each with Go to and Right · Not right
    (`model:cold|scan`): a name the manuscript has not used before with
    nothing near it to say who they are, a "he", "she" or "they" before any
    name or a "he" or "she" with two of it just before, and an opening (a
    scene's or the chapter's) with no place or time word: 5 of 6, 6 of 6
    and 5 of 6 planted confusions, 2 false flags, on 18 passages written for
    it (`benchmark/characters/cold.json`); each part shown at two in five.
    With a model prompt 10 given nothing but the numbered paragraphs, each
    answer beside your notes, the plan's Locations and Timeline position
    (and a true story's timeline dates, on the card only), and the planned
    events after the passage ("a first reader sees this coming",
    `plan_match`); UNCLEAR with Go to. **Copy for a reader** (every tier):
    the words and six questions on the clipboard; nothing sent or stored.
    The words follow the kind ("a first listener"). A model's reading kept
    as C.1's (kind `"cold"`); a scan never (`src/ai/cold_read.py`,
    `src/ui/cold_card.py`, `scripts/score_character_tests.py --test cold`).
    Cydonia 24B (compact) found 9 of 18 (every placeless opening, by saying it couldn't tell where; 1 of 6 names, 2 of 6 pronouns). No count rises (the Tests tab reports 6 buttons, 4 menu
    items beside "write").
22g. [x] [C.7](pieces/119-C.7-wants-and-subtext.md) Wants and subtext (S; a model adds to it)
    Built 29 Nov (round 67): Write ▸ Tests ▸ 🎬 Scene ▾ ▸ **Wants and
    subtext**, between Whose head? and Cold read, on the highlight or the
    exchange at the cursor (the run of dialogue around it, a short beat
    kept in). Without a model, not a scan: each speaker's goal from their
    page (Want, Motivations), their share of the words, and what the text
    shows with Go to (questions left unanswered in the next line, changes
    of subject, lines that trail off); "a model reads what they want". With
    a model prompt 11: one line per speaker (wants · says · leaves unsaid ·
    tactic · gets it) with Right · Not right, WANTS beside their goal, the
    gap's words and the TURN with Go to, and "everyone says what they want
    here: no subtext" as a model's note. Hidden in a true story. A model's
    reading kept as C.1's (kind `"wants"`); nothing without one
    (`src/ai/wants_subtext.py`, `src/ui/wants_card.py`,
    `scripts/score_character_tests.py --test wants`). Cydonia 24B (compact)
    want right 21 of 30 on 15 exchanges written for it; its "no subtext"
    note appeared on none of the 6 plain ones. No count rises (the Tests
    tab reports 6 buttons, 5 menu items beside "write").
22h. [x] [C.8](pieces/120-C.8-tone.md) Tone (S; a model adds to it; asked for by the writer 28 Nov: tone is the passage's, emotion the character's)
    Built 29 Nov (round 68): Write ▸ Tests ▸ 🎬 Scene ▾ ▸ **Tone**, first
    (Tone, Whose head?, Wants and subtext, Cold read), on the highlight or
    the scene at the cursor, for every kind (a true story's 📄 Passage ▾:
    Tone, Cold read). Without a model the scan (named as one): tone words
    in the narration only and, for tense and urgent, the rhythm (short
    sentences in a row, dashes, ellipses); the likeliest tone and its words
    with Go to, no strength, and the Rhythm line; 22 of 25 passages written
    for it (`benchmark/characters/tone.json`), so it is shown. With a model
    prompt 12, blind to the plan: tone and strength, what sets it, a strip
    of the paragraphs where it turns, what pulls against it. Beside every
    card the chapter plan's Tone, read through the synonyms and families
    ("reads as eerie; your plan says lighthearted", a note with Right · Not
    right; an empty field links to the plan), and C.1's current Emotion
    reading of the same words as one line of information. A model's
    reading kept as C.1's (kind `"tone"`); a scan never
    (`src/ai/passage_tone.py`, `src/ui/tone_card.py`,
    `scripts/score_character_tests.py --test tone`). Cydonia 24B (compact) tone right 23 of 25, turns found 5 of 5 but a turn said in 16 of 20 passages with none. No
    count rises (the Tests tab reports 6 buttons, 6 menu items beside
    "write").
22i. [x] [C.9](pieces/121-C.9-who-knows-what.md) Who knows what, and what they assume (M; a model adds to it; asked for by the writer 28 Nov)
    Built 29 Nov (round 69): Write ▸ Tests ▸ 🎬 Scene ▾ ▸ **Who knows
    what**, below a line "this chapter" after Cold read, on the whole
    chapter whatever is highlighted (the card says so); also **🔎 Who knows
    what ▸** on a character's page (the open chapter, or another that names
    them). Hidden in a true story. The facts are the style sheet's for this
    chapter and those before it, never a later one, each with who was there
    (the characters named in its scene): `who_knows.facts_up_to`, the one
    function C.14 is to call. Without a model, per character: May know (was
    there), Told (your notes say), Wasn't there, your story-memory notes,
    and the scan's Speaks of it (a line of theirs that states a fact they
    weren't there for and weren't told: "Was Mara told?", Right · Not right
    · Meant): 3 of 6 planted lines found, none false, in three sample
    projects written for it (`benchmark/characters/knows/`), so it is shown;
    with no facts, "the facts come from the book check with a model; your
    notes are below". With a model prompt 13, **in its own module**
    (`src/ai/prompts_knows.py`, registered into `character_prompts.PROMPTS`
    through `PROMPT_MODULES`: the pattern for C.11 to C.18): Knows ·
    Doesn't know · Assumes with Go to, a false belief and an open one, those
    about another character grouped, Too soon as the model's note, IRONY.
    **＋ Note who knows…** keeps the line you type in story memory (nothing
    else is written). C.2's interview now gives a character only what they
    were there for or were told. A model's reading kept as C.1's (kind
    `"knows"`, with the facts' and notes' fingerprint, stale when they
    change); a scan never (`src/ai/who_knows.py`, `src/ui/knows_card.py`,
    `src/ui/knows_page.py`, `scripts/score_character_tests.py --test
    knows`). Cydonia 24B (compact) knows right 18 of 25, doesn't-know right 7 of 21, too soon found 1 of 6 (1 false). No count rises (the Tests tab reports 6 buttons, 7
    menu items beside "write").

**Eight more tests** (asked for by the writer 28 Nov: "i like the four, reader engagement, setups and payoffs, pacing and tension, hook and opening"; decision 22; each needs C.1. C.15 to C.18 are the passage-sized forms of what the book check already does: they call the existing modules and add no second copy)
22j. [x] [C.11](pieces/123-C.11-senses.md) Senses (S; a model adds a little)
    Built 29 Nov (round 71): Write ▸ Tests ▸ 🎬 Scene ▾ ▸ **Senses**, after
    Tone, on the highlight or the scene at the cursor (in a true story under
    📄 Passage ▾, after Tone). Every tier's result is the scan: P.2b's word
    lists (`style_reports_more.SENSES`, the Sensory detail check's; no second
    copy) counted in the narration only, sentence by sentence: a bar per
    sense (sentences that use it, of how many), "Never used here: smell,
    taste", a strip of the paragraphs, and the words with Go to. **Compare
    with the whole manuscript** (the kind's word; a novella's own) works out
    the same shares when asked, kept in memory only. With a model, prompt 21
    (in its own module, `src/ai/prompts_senses.py`) sorts the found words,
    the sentences only, one call: figures of speech are taken out of the
    counts and listed. Information, not a flag: no note, no Right · Not
    right, nothing toward readiness or in the Critique, and **nothing stored
    in any tier**, a model's reading included (`character_tests.NOT_STORED`)
    (`src/ai/senses.py`, `src/ui/senses_card.py`,
    `scripts/score_character_tests.py --test senses`). Of the words the scan
    counts on 15 passages written for it, 73 of 87 are the sense it says (it
    finds 73 of 80 marked); Cydonia 24B (compact) took out 6 of 13 figures and other meanings and kept 73 of 74 real sense words. No count rises (the Tests tab reports
    6 buttons, 9 menu items beside "write").
22k. [x] [C.12](pieces/124-C.12-whose-narration.md) Whose narration? (S; a model adds to it; needs C.4)
    Built 29 Nov (round 73): Write ▸ Tests ▸ 🗣 Voice ▾ ▸ **Whose
    narration?**, between Who said it? and Say it aloud; greyed, its tooltip
    saying what it needs, until two characters each have a chapter whose
    plan names them as its point of view with 1,500 words of narration
    between their chapters; hidden in a true story. One card, two questions:
    **This passage** (the highlight or the scene at the cursor, the dialogue
    and the narrators' names removed: whose telling is it nearest, beside the
    chapter's planned narrator) and **the manuscript** (eight passages of
    whole paragraphs, 120 words or more, spread evenly through the narrators'
    chapters, the same each time while the text is unchanged), with C.4's
    figure beside chance, who was taken for whom, "Mara's and Jonah's
    chapters read alike" (Right · Not right), Try it yourself and Keep the
    score; Go to opens a passage's own chapter. The scan gives each passage
    to the narrator whose measured telling (`voice_fingerprint`) is nearest,
    measured from their other chapters, never the passage's own: 20 of 48
    passages on two published novels told by several narrators (The Tenant
    of Wildfell Hall, The Moonstone; chance 17), so it is shown, just. With a
    model prompt 15 **in its own module** (`src/ai/prompts_narration.py`),
    each narrator's samples from chapters no passage came from. A model's
    reading kept as C.1's (kind `"narration"`); a scan's or your score only
    on Keep the score (`src/ai/whose_narration.py`,
    `src/ui/narration_card.py`, `scripts/score_character_tests.py --test
    narration`). Cydonia 24B (compact, after the full suite) gave the chapter's narrator for 31 of 36 passages (chance 18: the compact prompt asks three narrators, so on The Moonstone only the three with most chapters, 12 passages), 2 unsure, 2 naming someone not listed, no unreadable answer, 103 s; on The Tenant of Wildfell Hall 21 of 24 (chance 12). Its readings stay notes, scored from your answers (M.2). No count rises (the Tests tab reports 6 buttons,
    11 menu items beside "write").
22l. [x] [C.13](pieces/125-C.13-say-it-aloud.md) Say it aloud (S; no model)
    Built 29 Nov (round 70): Write ▸ Tests ▸ 🗣 Voice ▾ ▸ **Say it aloud**,
    last, on the highlight or the scene at the cursor (in a true story,
    where the other Voice tests are hidden, the button **🗣 Say it aloud**
    beside 📄 Passage ▾). No model in any tier: the tier is not even asked
    (`character_tests.NO_MODEL`); the card is headed Scan. It runs F.5's five
    checks for the ear, all of them, ticked or not, the page's way
    (`analyze_paragraph` on the paragraph with a script's marks blanked), so
    a script's card lists what the page's marks list. A Novel: the spoken
    lines only, grouped by speaker; the card's tick **☐ Read the narration
    too (for an audiobook)** adds every paragraph, remembered for the
    session. A Video series or Podcast: the words as heard (labels and cues
    left out); an article: every paragraph. Each line that trips, in the
    check's own words, with Go to and its time aloud at the project's
    speaking pace (150 a minute for a Novel); the longest stretch without a
    breath; per speaker, how many lines trip; 🔊 Read it aloud (the toolbar's
    Read Aloud on the same words). Right · Not right counts under the ear
    check's own name (`style:breath` …, the page's count, so a trial still
    counts). Nothing stored, no tick or mark changed (`src/ai/say_aloud.py`,
    `src/ui/aloud_card.py`). No count rises (the Tests tab reports 6
    buttons, 8 menu items beside "write").
22m. [x] [C.14](pieces/126-C.14-check-against-the-facts.md) Check against the facts (M; a model adds to it)
    Built 29 Nov (round 72): Write ▸ Tests ▸ 🎬 Scene ▾ ▸ **Check against
    the facts**, after Who knows what under the line "this chapter", on the
    highlight or the scene at the cursor; hidden in a true story (its facts
    are claims and sources, F.8). The facts: the style sheet's from the
    chapters **before** this one (C.9's `who_knows.facts_up_to` without this
    chapter's own; never a later one) and the pages of the people named
    (their Physical description; never the Backstory or the secret). When the book
    check has read the chapter as it is now with a model, its Continuity
    findings in these words are shown "from the book check", with no new
    reading. Without a model, two scans: **Differs from their page** (a
    colour of the eyes, hair, beard, brows or skin, or an age or height, not
    the one on the page: Right · Not right · Meant, under "scan"; 7 of 8
    planted found, 2 false) and **Touches a fact: check it** (a sentence set
    beside a fact it names and shares words with; 6 of 12 planted
    contradictions set beside their fact), on 29 passages
    (`benchmark/characters/facts.json`: the story cases and fourteen written
    for it), so both are shown; with no facts, the line saying where they
    come from and the pages only. With a model prompt 16 **in its own
    module** (`src/ai/prompts_facts.py`): Goes against, with the passage's
    words and the fact's own (Go to opens its chapter), Right · Not right ·
    Meant; This passage establishes, never written to the style sheet. A
    model's reading kept as C.1's (kind `"facts"`, with the facts'
    fingerprint); nothing else; the ledger is not written
    (`src/ai/facts_check.py`, `src/ui/facts_card.py`,
    `scripts/score_character_tests.py --test facts`). Cydonia 24B (compact, after the full suite) quoted all 20 planted places, but gave 25 notes elsewhere, 12 of them on the 10 passages with nothing wrong. No count
    rises (the Tests tab reports 6 buttons, 10 menu items beside "write").
22n. [x] [C.15](pieces/127-C.15-hook-and-opening.md) Hook and opening, on a passage (S; a model adds to it)
    Built 29 Nov (round 74): Write ▸ Tests gains **👁 Reader ▾** after 🎬
    Scene ▾ (the button the writer agreed, C.11–C.18 (a)), holding **Cold
    read** (moved from Scene ▾ and from a true story's 📄 Passage ▾, now Tone,
    Senses) and **Hook and opening**; shown in every project, after Passage ▾
    in a true story. Hook and opening reads the highlight or the open
    chapter's first 300 words (a script's first 30 seconds at the project's
    pace), any chapter, and its ending when the words reach it. Without a
    model: the first sentence and the Opening pages' own scans on these
    lines, made public rather than copied
    (`readiness_checks.opening.first_happening`, `looking_back`): 8 of 16
    openings placed right, 12 of 18 look-backs found with 4 false
    (`benchmark/characters/hook.json`), both shown; for a script F.6's first
    question, turn or reveal in seconds (`hook_retention.beat_of`). With a
    model prompt 17 **in its own module** (`src/ai/prompts_hook.py`): Hook,
    Promises, Pull on the Reader's pull scale (`chapter_digest.PULL_SCALE`),
    Waiting, Ending; HOOK: NONE and a pull of 2 or less are notes. The
    Opening pages' own model reading, when current
    (`readiness.stored_opening`, the run's own cache key), is shown with no
    call, with Ask … about these lines; Open Opening pages or Open the Hook
    report. Nothing counts toward readiness; a model's reading kept as C.1's
    (kind `"hook"`) (`src/ai/hook_opening.py`, `src/ui/hook_card.py`,
    `scripts/score_character_tests.py --test hook`). Cydonia 24B (compact, after the full suite) named a hook in all 16 openings, the 4 dull ones too, and never gave a pull below 3; every quote was in the text. No count
    rises (the Tests tab reports 7 buttons, 12 menu items beside "write"); at
    1024 × 600 with Details open a Novel's ⇄ Change… goes onto a second line
    (checklist section 3).
22o. [x] [C.16](pieces/128-C.16-pacing-and-tension.md) Pacing and tension, on a passage (S; a model adds the tension)
    Built 29 Nov (round 75): 👁 Reader ▾ gains **Pacing and tension** after
    Hook and opening (**Pacing** in an Editorial series or Journalism, which
    has no tension reading and asks no model: `character_tests.uses_model`),
    on the highlight or the scene at the cursor. In every tier the measures,
    `pacing_analyzer`'s and `dialogue_craft.dialogue_share`'s own counts:
    sentence length, paragraph length and dialogue here, beside the open
    chapter's and the manuscript's (`senses.book_of`, made public; kept in
    memory only) and the genre's published figures where set (P.3); a script
    in seconds at its pace; a strip per paragraph, the slowest and fastest
    with Go to. Tension on **the tension curve's own 1 to 5** (the brief's "0
    to 5" could not be the curve's; character_prompts.md says so): the
    curve's current reading of whole scenes shown with no call
    (`scene_tension.spans`, made public; its store never written), otherwise
    prompt 18 **in its own module** (`src/ai/prompts_pace.py`) per paragraph
    (groups of three over 12 on an on-device model), with Peak, each Lull and
    the Shape (a lull and flat-and-low are notes). Open the tension curve (the
    Critique's Scene outline on this chapter) and, for a script, the pacing
    map. Nothing counts toward readiness; a model's reading kept as C.1's
    (kind `"pace"`), its measures never (`src/ai/passage_pace.py`,
    `src/ui/pace_card.py`, `scripts/score_character_tests.py --test pace`).
    Cydonia 24B (compact, after the full suite), read twice on 25 passages (102 paragraphs): every paragraph rated, 87% the same both times, 99% within one point, weighted kappa 0.95 (it repeats, by 7.2's bar; that is not a proof it is right); 37 of 39 quotes in the text; no unreadable answer. No count rises (the Tests tab reports 7 buttons, 13 menu
    items beside "write").
22p. [x] [C.17](pieces/129-C.17-reader-engagement.md) Reader engagement, on a passage (S; a model adds to it)
    Built 29 Nov (round 76): 👁 Reader ▾ gains **Reader engagement** after
    Pacing and tension, on the highlight or the scene at the cursor, in every
    project. Without a model, where a reader may drift, each from the book
    check's own scan: a paragraph over 150 words with no dialogue or action
    (`opening.first_happening`), two or more sentences in a row that look back
    (`opening.looking_back`), two or more sentences the Overly descriptive scan
    nominates in a paragraph; on 16 passages written for it each part names 2
    paragraphs, 1, 2 and 1 of them marked drifts, so all are shown (together 4
    of 9 drifts). What the text shows (paragraph lengths, the longest, the
    share of dialogue) in every tier. Prompt 19 **in its own module**
    (`src/ai/prompts_engage.py`): held, drifted or skimmed per paragraph, the
    Best line, each Lost me (a note), the Pull on the Reader's pull scale. The
    book check's pull for the chapter beside, when the digest is current
    (read, never written). "One reader's view, never a prediction of where
    real readers stop" on every card; Copy for a reader (three questions);
    Open Reader's pull. Nothing counts toward readiness; a model's reading
    kept as C.1's (kind `"engage"`) (`src/ai/reader_engagement.py`,
    `src/ui/engage_card.py`, `scripts/score_character_tests.py --test
    engage`). Cydonia 24B (compact, after the full suite) marked every
    paragraph and quoted only words in the text, but called 1 of the 9 marked
    drifts drifted or skimmed and 5 of its 12 Lost me lines fell on a marked
    drift; pulls 3 to 5. No count rises (the Tests tab reports 7 buttons, 14
    menu items beside "write").
22q. [x] [C.18](pieces/130-C.18-setups-and-payoffs.md) Setups and payoffs, on a passage (M; a model adds to it)
    Built 29 Nov (round 77): 👁 Reader ▾ gains **Setups and payoffs** after
    Reader engagement, on the highlight or the scene at the cursor, in every
    project. Without a model, a scan of the names and things in the words
    followed through the other chapters (and a series' earlier and later
    books, by G.16's order and G.18's dates): Returns here ("first in chapter
    1") and Comes back later ("again in chapter 9") are shown (12 of 15 and 7
    of 7 right on 8 sample manuscripts written for it); Only here is not (3 of
    15: mostly scenery; section 3 asks). The chapter outline's setups and
    payoffs in these words are shown "from the book check" when current (with
    a model chosen, instead of a new reading; Ask … about these lines).
    Prompt 20 **in its own module** (`src/ai/prompts_setups.py`), given the
    earlier setups the book check recorded and has not seen paid off (never a
    later chapter's): Sets up and Pays off; a PAYOFF numbered outside the list
    is dropped and counted. The app then looks ahead in the later chapters'
    outlines and text: "returns in chapter 9" or "not returned to in what has
    been read" (a question with Right · Not right · Meant). In a series,
    G.18's promises (its scans made public in `callbacks`). Open Setups never
    paid off. Nothing counts toward readiness; a model's reading kept as C.1's
    (kind `"setups"`); the digests never written (`src/ai/setups_payoffs.py`,
    `src/ui/setups_card.py`, `scripts/score_character_tests.py --test
    setups`). Cydonia 24B (compact, after the full suite) found 7 of 11
    marked payoffs (3 false) and 10 of 13 marked setups; 26 of 33 quotes in
    the text; no unreadable answer. No count rises (the Tests tab reports 7
    buttons, 15 menu items beside "write").

**Last**
23. [x] [G.19](pieces/108-G.19-sweep-for-phase-g.md) Sweep for phase G (M)
    Built 29 Nov (round 78), for review: the 47 findings of the G and C
    pieces, worked through by harm. A character's secret no longer reaches
    a model or the AI-context export when the project's people may be real
    (`project_kind.real_people`); Cydonia and Skyfall load with the
    tokenizer fix transformers asked for (4 tokens in 106,834 differ);
    answers to the scorecard's list and the model's three are no longer
    counted as checks; the Claims report reads a one-word People name. At
    1024 × 600 with Details open and at 150% 🎤 Interview ▾ folds into
    🎭 Character ▾ (the writer's answer to C.15 (a)), so the Tests row is one
    line, and its Model line says "No model" rather than "Model: n…"; the
    package's manuscript picker elides; From the earlier books no longer
    squeezes its header. The breath check's seconds, Hook & Retention's
    times and the length checks count the project's pace and timed breaks as
    the pacing map does; Who speaks… names voices as the package does; a
    video's drafting prompt names [TEXT: …] and [GFX: …]; Write's empty
    placeholder follows the kind; Settings ▸ Per-Task Models shows "Writing &
    rephrasing"; Bulk Cut Chapters and Drop novella say so and drop Adapted
    from links; the hybrid sample's novel chapter has a novel's title. The
    proofreading model is no longer asked for tense slips or colon changes
    (the writer's answer to P.5). The harness reports a screen it could not
    count (F.6's four hook screens had been dropped in silence) and counts
    the hybrid sample (recorded under `"kinds"`, nothing above a Novel's):
    1,852 images of 466 screens, "RESULT: no problems". No count rises.
24. [x] [K.1](pieces/112-K.1-keys-in-the-keychain.md) Keys in the keychain (S)
    Built 29 Nov (round 79), for review: Claude's, OpenAI's, Gemini's, the
    model server's and each task server's keys move to the system keychain
    (through the `CredentialManager` the Hugging Face token used) the first
    time Settings saves: copied, read back, and only then left out of both
    settings files (the setting kept, empty), each file first copied beside
    itself (`…before-keychain-<date>.json`); one failed read-back leaves
    both files as they were. Read through one lookup, the keychain first
    and the file second, and only once moved (`src/config/key_store.py`).
    Settings ▸ API Keys says where the keys are, with Keep them in the file
    as well for an older version of the app (`src/ui/key_store_note.py`);
    the status bar says once "Keys now live in the keychain. An older
    version of the app will ask for them again." No keychain: as before.
    The real keychain is refused under pytest and under a scratch HOME
    unless a stand-in is handed over. The safety check counts keys per
    settings file (never a key). The harness: 1,856 images of 467 screens (one more, settings_keys, drawn, not counted), "RESULT: no problems". No count rises.

**The server and larger models** (asked for 29 Nov; decision 23, open;
[larger_models.md](larger_models.md)). These six need no real server:
each is built and tested with a fake one, as V.6 was. They wait for the
writer's answer to "L.1 to L.6" in checklist section 3.

25. [x] [L.1](pieces/131-L.1-any-task-on-any-model.md) Any task on any
    model (M): the ten features that ignore their task's model follow
    it; Use this server for…; a task for the book's long reads. Built 30
    Nov (round 86), for review.
26. [x] [L.2](pieces/132-L.2-the-server-as-a-connection.md) The server as
    a connection (S–M; needs L.1): Test says what the box can do; time
    limits by the size of the question; one request at a time. Built 30
    Nov (round 87), for review; checked once against the box (Test: 30
    tokens a second written, 421 read; thinking on and off; a /tasks round
    trip).
27. [x] [L.3](pieces/133-L.3-prompt-size-by-the-model.md) Prompt size by
    the model, not the place (M; needs L.2). Built 30 Nov (round 88), for
    review; the box was not called (nothing here needs it).
27a. [x] [L.7](pieces/137-L.7-every-request-fits-its-model.md) Every
    request fits its model (M; needs L.2 and L.3; asked for 29 Nov:
    "appropriately manage context (same for the local models)"). Built 30
    Nov (round 89), for review; checked once against the box (an invented
    28-turn chat to `fast` with a Context of 6,000: one summary, one answer).
28. [x] [L.4](pieces/134-L.4-a-second-reading.md) A second reading (S–M;
    needs L.1): Ask another model ▾ on a Tests-tab card. Built 30 Nov
    (round 90), for review; checked once against the box (an invented
    passage, Emotion by `fast` then `critic`: "two models say").
29. [x] [L.6](pieces/136-L.6-before-anything-goes-online.md) Before
    anything goes online (S; needs L.1). Built 30 Nov (round 91), for
    review; the box was not called (nothing here needs it).

**The Companion** (asked for 29 Nov; decision 24, settled the same
day). **Build this next, before the L pieces** (the writer's answer).

30. [x] [D.15](pieces/138-D.15-the-companion-tests-apart-from-details.md)
    The Companion: tests apart from the chapter's details (M; no model
    needed; can be built before the L pieces). Built 29 Nov (round 80),
    for review.
31. [x] [D.16](pieces/139-D.16-the-ai-sidebar-is-called-chat.md) The AI
    sidebar is called Chat (S). Built 29 Nov (round 81), for review.
32. [x] [D.17](pieces/140-D.17-the-chapter-outline-lives-in-the-planner.md)
    The chapter outline lives in the Planner (M; needs D.16). Built 29 Nov
    (round 82), for review.
33. [x] [D.18](pieces/141-D.18-chat-joins-the-side-panel.md) Chat joins
    the side panel, and the separate sidebar goes (M–L; needs D.15, D.16,
    D.17). Built 29 Nov (round 83), for review.
34. [x] [D.19](pieces/142-D.19-reviews-results-in-the-companion.md)
    Review's results in the Companion (M; needs D.15). Built 30 Nov
    (round 84), for review.
35. [x] [D.20](pieces/143-D.20-the-companion-beside-chat-on-every-screen.md)
    The whole side panel (Planner · Feedback · Companion · Chat) on every
    screen (M; needs D.18 and D.19; asked for 30 Nov: "open the companion
    with the chat window from outside the write module", meaning the whole
    side panel). Before the L pieces. Built 30 Nov (round 85), for review.

Items 30 to 35 come before the L pieces (25 to 29): they need no model
and no server (decisions 24 and 25).

**Then the server, this round** (the writer, 29 Nov: "lets ensure we build
the server components this round"; L.1 to L.6 answered "take the
recommendations"). After D.19: L.1, L.2, L.3, L.7, L.4, L.6 (built and
tested with a stand-in server), then with the box on: 8.1b, 8.3, L.5,
P.7, C.10 and V.6's try. The box's routes, models (`critic`, `coder`,
`fast`) and thinking switch are in the L.2 brief; its key is in
`~/.writingaid_box_auth` (CLAUDE.md says how to send it).

29a. [x] [S.2](pieces/144-S.2-before-the-box-pieces.md) Before the box pieces: three fixes (S–M; no model): an empty answer after thinking is asked again with thinking off; tests can never load a real model; no LanguageTool server outlives its test process. Before 8.1b. Built 30 Nov (round 92), for review.
29b. [x] [8.1b](pieces/64-8.1b-job-queue-build.md) Job queue: build (M; the first of the box pieces): the book check as a job that keeps going while you write, pauses and resumes, carries on after a restart, waits for a server that went away, and shows one status-bar line. Built 30 Nov (round 93), for review; checked once against the box (an invented three-chapter book on `fast`: quit after chapter 1, a fresh process carried on by itself and finished, chapter 1 not judged again).
29c. [x] [8.3](pieces/66-8.3-server-prompts.md) Server prompts, measured (M; with the box on): Gemma 4 and the box's three roles, thinking off and on, on the benchmark samples (`docs/publishing/server_prompts.md`). Thinking off is better for short answers and long reads alike; the box beside Gemma 4 is as good or better on every test but two single samples. Large prompts where measured: the story read, the chapter digest and tension by scene read the whole chapter (up to 12,000 words, through L.7's fit). The online model is not measured (section 3). Built 30 Nov (round 94), for review.
29d. [x] [L.5](pieces/135-L.5-read-once-used-by-all.md) Read once, used by all (M; with the box on): one more tick in the book check's box reads each chapter for the Tests tab as a job; every tier shows the stored reading (the box off, no model); a smaller model's reading sits beside the larger. The "From an earlier reading" block for compact prompts measured worse on the short samples and is off (section 3). Built 30 Nov (round 95), for review; measured once on the box (`fast`, 64 requests, 260 s) and on Gemma 4.
29e. [x] [P.7](pieces/37-P.7-reader-s-eye-for-the-whole-book.md) Reader's eye for the whole book (M; with the box on): one more tick in the book check's box reads each chapter with the Companion's Reader's eye as a job (where a reader is hooked, where they may stop, how the chapter leaves them); the scorecard gets a row of marks, **Hooks and drop-offs** (▲2 ▼1; information, never counted), and the editorial letter a section, "How a reader may feel, chapter by chapter", from the kept readings in every tier; the Companion shows a kept reading instead of asking again (Read again asks). Main manuscript and novellas. Built 30 Nov (round 96), for review; measured once on the box (`fast`, 4 invented chapters, 46 s) and on Gemma 4: a hook on the planted hook and a drop-off in the planted dull stretch 4 of 4 on both.
29f. [x] [C.10](pieces/122-C.10-relationships-across-the-book.md) Relationships across the book (M; with the box on): on a character's page, 🤝 How they see ▸ another character who shares a chapter; what the text shows in every tier (the chapters they share, the lines naming the other, the kept Who knows what lines about the other); Read how they see each other runs a job, one request a shared chapter (prompt 14), kept per pair and chapter; the card shows how each sees the other chapter by chapter, where it turns and notes against your notes. Built 30 Nov (round 97), for review; measured once on the box (`fast`, two invented four-chapter books, 53 s: the planted turn 2 of 2, the planted contradiction of the notes 2 of 2) and on Gemma 4.
29g. [x] The try of [V.6](pieces/57b-V.6-voice-profiling-model.md) and [L.1](pieces/131-L.1-any-task-on-any-model.md) to [L.3](pieces/133-L.3-prompt-size-by-the-model.md) against the box (with the box on; no new screen). Tried 30 Nov (round 98), for review: the three voice jobs on Voice profiling = the box's `fast` (names, profiles, the Critique's voice reading, "Dialogue fits the speaker" in its own request), the writer's question placed between background ones, at most one request in flight, the on-device lock never waited on; tasks through `task_model` to both box addresses; Test on both; a `/tasks` number fetched by a fresh process with no second send; Prompt size on the box's names. Three small fixes: a connection that never opens is "off" (asked once, 13.5 s, not three times and 77 s); a stand-in that is another server is named with its address; the `/tasks` address takes every name its machine lists (it refused `critic` after a Test with `fast`). The box cleared a planted dialogue misfit: section 3. Dates and figures in each brief's Outcome ("Tried against the box").

29h. [x] [L.8](pieces/163-L.8-local-models-added-downloaded-and-chosen-for-every-task.md) Local models: added, downloaded, and chosen for every task (M; asked for 1 Dec, built between N.8 and N.9): the Local Models Hub's Add takes a HuggingFace id or link or a server's address; Download and Stop with a bar and an On disk column; saved servers; Write's Settings ▸ Per-Task Models gains Every task first, and every list the saved servers. Built 1 Dec (round 112), for review.

**The design pass: Nocturne** (asked for 30 Nov; decision 26;
[DESIGN.md](../design/DESIGN.md); [checklist.md](checklist.md)). Four
phases. No model and no server needed. Appearance and arrangement only: each
screen takes its mock's placement of boxes and shows the project's own
pictures where the mock shows art; no control is added, removed, renamed
or moved to another screen, no word changes, no count rises, and Light
draws the app as it was. The sixteen questions in the checklist's
section 3 each have a recommendation and the briefs are written to them,
so N.1 can start before they are answered. Nocturne is not what the app
opens in until N.13.

*Phase 1. Foundation* (in order; after it every screen is dark and
readable in Nocturne, and Light is unchanged)

36. [x] [N.1](pieces/150-N.1-the-themes-tokens-with-light-kept.md) The theme's tokens, with Light kept (M): `src/ui/theme.py` holds two tables, Light (today's values exactly) and Nocturne; View ▸ Theme; the harness draws either theme and reports contrast. Built 30 Nov (round 101), for review: Light equal to before, character for character, and no Light picture changed (every difference is one two runs of the old code also show); Nocturne turns the shared parts dark, the screens' own colours wait for N.4; 4,522 tests pass.
37. [x] [N.2](pieces/151-N.2-fonts-and-the-type-scale.md) Fonts and the type scale (S–M; needs N.1): Plus Jakarta Sans, Inter and JetBrains Mono bundled for Nocturne; Light keeps the system font. Built 30 Nov (round 102), for review: two size sets (the mocks' on a 1440 × 900 screen or larger, the app's below and at 150%); the page's text keeps its font; three windows' fit fixed; 4,550 tests pass.
38. [x] [N.3](pieces/152-N.3-the-shared-parts-in-nocturne.md) The shared parts in Nocturne (M; needs N.1, N.2): buttons, fields, tabs, lists, menus, cards, sections and chips drawn from the tokens; four new parts built and not yet used. Built 30 Nov (round 103), for review: sizes held; Light unchanged; a menu shadow tried and not kept; 4,563 tests pass.
39. [x] [N.4](pieces/153-N.4-colours-that-bypass-the-tokens.md) Colours that bypass the tokens (M, repeatable; needs N.1, N.3): 378 colour values in 36 files, 196 inside rich text and about 275 painted colours become tokens, worst first, so every screen is legible in Nocturne. First session built 1 Dec (round 104), for review: the strip beside the page, the chapters tree, the Planner, the launcher, the hover card and the flags' washes; hard-to-read text in Nocturne 328 → 13; hand-written colours 378 → 168; second session (round 105) finished it: Nocturne's hard-to-read text 1 (an allowed colour swatch), and now a problem in the harness; colours by hand only in seven data files; tooltips as floating cards.

*Phase 2. The writing desk* (N.5, N.6, N.12, then N.7; after it Write matches its mock)

40. [x] [N.5](pieces/154-N.5-the-window.md) The window: main tabs, menus, the status line, the chapters list (M; needs N.3, N.4): the frame every screen sits in.
41. [x] [N.6](pieces/155-N.6-write-the-page-the-ribbon-flags.md) Write: the page, the ribbon, flags, the hover card (M; needs N.5): the dark page, thirteen flag colours and three washes, the hover card, the five ribbons.
41a. [x] [N.12](pieces/161-N.12-icons-in-place-of-emoji.md) Icons in place of emoji (M, repeatable; the writer said yes, 30 Nov; moved here 1 Dec: "icons should be sooner"; in both themes): one line icon before the same words. Built 1 Dec (round 108): a bundled icon font draws the emoji as Material glyphs; no word changed.
42. [x] [N.7](pieces/156-N.7-the-side-panel-and-the-improve-window.md) The side panel's four tabs and the Improve window (M; needs N.5): Planner, Feedback, Companion and Chat, and the Improve window. Built 1 Dec (round 109).

*Phase 3. The other screens* (any order; after it every screen and box
is in the new look)

43. [x] [N.8](pieces/157-N.8-revise.md) Revise: Critique and the scorecard, Prose Profile, Attributions (M; needs N.3, N.4): the scorecard with one band per stage and cells as chips; reports; stat tiles. Built 1 Dec (round 111): the stage over each column as the mock, not a band; no stat tiles (see its Outcome).
43a. [x] N.8b Revise, closer to the mocks (asked for 1 Dec; decision 27): the breadcrumb, the Critique's two buttons at the title's right, the verdict on one line, "Detailed critique" as a card with numbered groups, the empty report as a card, Prose Profile in two cards side by side, Attributions' filter in a card; and a fix: the set-up no longer runs the page off the screen. Built 1 Dec (round 114), for review.
43b. [x] N.8c The Critique's reports as cards (asked for 1 Dec): after Run Critique, each chapter's block is a card, the model's narrative an inset with a violet bar, headings in small capitals, strengths, major and minor issues in their colours; same words and links. Built 1 Dec (round 117), for review.
44. [x] [N.9](pieces/158-N.9-story.md) Story: Plot, Characters, World (M; needs N.3, N.4): the arc chart, list and detail, the map, graph and timeline on dark. Built 1 Dec (round 115), to decision 27.
45. [x] [N.10](pieces/159-N.10-publish-and-studio.md) Publish and Studio (M; needs N.3, N.4): Publishing, Visuals and the Video Studio. Built 1 Dec (round 116), to decision 27; the Video Studio keeps its board (question N.10 (a)).
46. [x] [N.11](pieces/160-N.11-settings-and-the-remaining-windows.md) Settings and the remaining windows (M, repeatable; needs N.3, N.4): Settings with its pages down the left, New Project, the Training Studio, the launcher, every import and export box. Built 1 Dec (round 118).
46a. [x] [N.14](pieces/165-N.14-prose-profile-as-the-mock.md) Prose Profile, rebuilt as the mock, with its missing features (L; asked for 2 Dec; before N.13): four figures, the project and scope card, voice and tone with suggestion chips, Point of view, Comparable authors and Do not write (new fields, written only when used), This chapter as a radar and meters, Against your voice, Notes on this chapter. "No new features" is lifted for this screen at the writer's request. Built 2 Dec (round 119), in both themes.

*Phase 4. Finish* (after it the app opens in Nocturne; N.12 moved to phase 2 on 1 Dec)

48. [x] [N.13](pieces/162-N.13-the-sweep-and-nocturne-becomes-the-look.md) The sweep, and Nocturne becomes the look (M, repeatable; last): every file under the guard, every screen clean in both themes, then Nocturne is what the app opens in. Built 2 Dec (rounds 120 and 125): Nocturne by default with the once-only line, the colour guard over every file, `scripts/mock_pairs.py`, the differences from each mock written in the Outcome, Nocturne pictures in `docs/design/screens/`, and the safety check on the writer's three projects on USB321FD (all safe). Still open: the guard does not see `QColor("white")`.

*After the design pass* (asked for 1 Dec: "add a feature to the end")

49. [x] [W.1](pieces/164-W.1-world-check-in-the-chat.md) World check in the chat (L; works with no model; a model for the readings): ask the chat to check the story and characters against the worldbuilding; the chosen model (Worldbuilding, else Every task) reads each record beside its passages; the conversation goes through each discrepancy: fix the record, fix the text, it's intended, or talk it through, nothing changed without a click. Built 2 Dec (round 121), as recommended; not yet measured on a real model.
50. [x] [N.15](pieces/166-N.15-video-studio-as-the-mock.md) Video Studio, arranged as the mock: compact, with the board kept (L; asked for 2 Dec): two views, Studio first (a preview, the scene's prompt, an inspector, the scenes as short cards in a strip across the foot) and Board (today's canvas, unchanged); nothing dropped. Built 2 Dec (round 122), in both themes; the time ruler and the audio and beat lanes are not built.
51. [x] [N.16](pieces/167-N.16-characters-and-world-as-the-mocks.md) Characters and World, rebuilt as the mocks, with their missing features (L, repeatable; asked for 2 Dec): Characters with a search, thumbnails, a header strip, a jump row and the page's cards two across; World keeping its Section dropdown (with counts), elements as cards and the chosen one shown beside the list; nothing dropped. Built 2 Dec (round 123), in both themes.
52. [x] [A.1](pieces/168-A.1-the-chat-can-change-what-the-screens-can.md) The chat's agents keep working with the rebuilt screens, and reach what they could not (M + M; asked for 2 Dec): part 1, a rule of N.15 and N.16 and a check on N.14 and W.1: every change the chat makes today shows at once on the rebuilt screens, the selection kept, one table of tests; part 2, new chat actions for the Prose Profile, Video Studio scenes, the chapter plan and removing an element (asks first), each with Undo. Built 2 Dec (round 124); not yet tried with a real model.
53. [x] [L.9](pieces/169-L.9-local-models-set-up-as-cline.md) Settings ▸ Local Models set up as Cline sets up its models (M; asked for 2 Dec): a short list (the models on this computer, Gemma 4, Cydonia, Skyfall, your own) with what each is good for; Add a model… from an OpenAI-compatible server or Hugging Face (then downloaded); each model's context window, max input and max output tokens, kept to on every request. Built 2 Dec (round 128).
54. [x] [N.17](pieces/170-N.17-settings-simplified-and-the-daily-target.md) Settings simplified as the two Settings mocks, and the daily target (M; asked for 2 Dec): nine pages under two headings with plainer names (two pairs shared, nothing removed), a filter by any word on a page or its old name, the title and the foot as the mock, this computer's readiness on Local Setup; the Daily target first on Writing Tools and its card under the chapters list in both themes. Built 2 Dec (round 130).
55. [x] [N.18](pieces/171-N.18-one-models-page-in-both-settings-windows.md) One Models page, in both Settings windows (M to L; asked for 2 Dec): the launcher's CreativeOS Settings (never changed; its Cloud Models and Local Models tabs) and Write's Settings each get one Models page in place of their separate cloud and local pages, laid out as the mock `settings_local_model` (readiness; one list of every model, local, server and online, with Download on a local model not yet here, Use as main model on the rest and one Add a model… for Hugging Face, an OpenAI-compatible server or an online model; the Hugging Face key underneath; the older settings folded); first, why Write's Settings did not change for the writer; round 131's weak spots closed (one card per server, online models always offered, the chosen model's settings under its card); the page compared with the mock side by side in each window, each difference closed or explained. Built 2 Dec (round 132).
56. [x] [A.2](pieces/172-A.2-large-models-read-the-whole-manuscript.md) Large models read the whole manuscript (M; asked for 2 Dec): the chat's context grows with the model's room (a 200K model about eleven times today's, the open chapter whole up to about 167,000 characters); tools to map, read in parts and search the manuscript; rules for chunked reading with notes; the reading tools sent with a message about the book (always for a large model); up to 12 rounds, compacted as they grow. Built 2 Dec (round 137).
57. [x] [A.3](pieces/173-A.3-web-research-from-the-chat.md) Web research from the chat, and the list of changes (S–M; asked for 2 Dec): `<web_search>` (Wikipedia) and `<fetch_page>` (a public page, in parts) with rules for a SUMMARY and HOW TO USE IT; a new `add_encyclopedia_entry` action with Undo; every change the chat makes listed under its reply. Built 2 Dec (rounds 138, 139).
58. [x] [A.4 to A.9](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) The AI adapter: prompts, tools, rules and context by model tier (L, six pieces; asked for 2 Dec): five tiers (none, small, mid, large, frontier) from what the app already knows; one `adapter.plan(task, model, message, project)` giving the prompt, rules, tools, context and reply format for the tier, or the task's deterministic result with no model; a prompt bank, house rules, a tool registry with Undo on every change, a context plan sized and ranked for the task; measured on each tier. A.4 built 2 Dec (round 141); A.5 built 3 Dec (round 142); A.6 built 3 Dec (round 143); A.7 built 3 Dec (round 144); A.8 built 3 Dec (round 145); A.9 measured 3 Dec (round 146, the general chat; round 147, Rephrase, Write mode and the passage critique, whose house rules are now sent). The chapter Critique reports are left for a question (checklist section 3).
59. [x] [A.10](pieces/175-A.10-chats-kept-sized-and-asked-in-the-chat.md) Chats kept, sized and asked in the chat (asked for 3 Dec): the chat's questions (make these changes, delete) asked under the reply instead of in a pop-up; several chats per project, kept beside it in `<project>.chats.json` (your answer, 3 Dec); New, Delete (asked in the chat), Compact; the active chat's context in small green text as a ratio; compacted by itself near three quarters of the model's context, continued in a new chat when compacting is not enough. Built 3 Dec (round 148).
60. [x] [A.11 to A.26](pieces/176-A.11-outlines-and-chapters-drafted-through-the-chat.md) Outlines and chapters drafted through the chat (L, seventeen pieces, each with its own brief in files 177 to 193, the shared design in 176; asked for 4 Dec; planned 4 Dec, round 150): typed in the chat only and offered nowhere on screen; the chat gathers what the project knows for the chapter, says what in the earlier chapters must be fixed first, asks for what is missing for as many rounds as it takes and offers to save each answer to its page, finds the chapter's payoff and holds it to rules, offers ideas that rest on the project and are new to it, always agrees an outline first, asks for approval before any prose, then drafts beat by beat with the whole outline and a running record of the chapter so far on the model set for writing, each beat measured against the writer's own chapters, checked and rewritten up to twice, the finished chapter read once for continuity, landing as a new revision with a report. Stages are decided by code; the model words questions and writes prose. Building blocks first (A.11 to A.20, with a made-up project to test on and an early measurement of the voice), the tie-together last (A.21 to A.26). The voice is measured only from words the writer wrote (drafted text is recorded and left out), with a warning when those are too few; drafts can be kept as training data in the existing ratings store while collection is on (A.26). No new setting: questions and outline on the Plot model, prose on Writing & rephrasing, the read on Book check.
61a. [x] [A.37](pieces/205-A.37-a-plan-told-in-the-chat-updates-the-chapters-plan.md) A plan told in the chat updates the chapter's plan (M; asked for 4 Dec, a fault the writer met; planned 4 Dec, round 152; **build this first**): "Lets plan this chapter." followed by the plan produced the plan as a chapter's JSON in the reply; a told plan is now seen in code whatever its length, turned into a description and beats holding only what the writer said, applied to the chapter's plan with Undo (asked first when it would write over what is there), and answered in one short line; a reply that tries to make a new chapter for one that exists, or shows a plan as bare JSON, asks instead Built 4 Dec (round 153).
61b. [x] [A.38](pieces/206-A.38-a-chapter-asked-for-in-the-chat-is-written-whole-into-the-chapter.md) A chapter asked for in the chat is written whole, into the chapter (L; asked for 4 Dec, faults the writer met; planned 4 Dec, round 152; **build after A.37**): "draft chaoter 8" was not seen as a request, so the general chat wrote 700 words into its reply, cut off mid-sentence, and nothing reached the chapter; one place now knows each model's room and sizes every request, a cut reply is continued or said, the finished draft goes into the chapter's editor, typed answers work wherever links are shown, and "follow a link above" goes Built 4 Dec (round 153).
61c. [x] [A.39](pieces/207-A.39-the-story-so-far-kept-and-given-to-the-model.md) The story so far, kept and given to the model (M; asked for 4 Dec: "we may need to make a summary of the story available"; planned 4 Dec, round 152; **build after A.38**): a summary of each chapter kept beside the project, made by the Book check model or by plain rules, stale when its chapter changes, the writer's corrections kept; the story up to a chapter, fitted to the model's room, given to the drafting questions, the told plan, the revision and the chat; seen and corrected in the chat; no new screen Built 4 Dec (round 153).
61d. [x] [A.40](pieces/208-A.40-the-best-way-to-write-a-beat-measured-then-used.md) The best way to write a beat, measured and then used (L; asked for 4 Dec: "the best current way to create the drafts", before any fine-tuning; planned 4 Dec, round 152; needs A.38; **build after A.39**): what each model can be asked is found first; then seven ways are tried against today's on the made-up project (continuing the writer's own pages, much more of the writer's text, the model's stock words barred, sampling settings, more versions, one sentence written again, the best together), each measured for distance from the writer, copied text, fixes and joins; the winner on each tier becomes how that tier writes, after a page of unlabelled pairs for the writer Built and measured 4 Dec (round 154): no way chosen yet.
61. [x] [A.27 to A.36](pieces/194-A.27-a-chapter-revised-from-its-critique.md) A chapter revised from its critique (L, ten pieces, each with its own brief in files 195 to 204, the shared design in 194; asked for 4 Dec; planned 4 Dec, round 152): from one button on Revise ▸ Critique or by typing in the chat (or the chat's own tool call), the critique becomes notes with their passages found in the chapter; the chat goes over them a few at a time and the writer says which to act on and how; one message says what is about to change and nothing changes before **Revise it**; the revision is written passage by passage, three versions each, held to the revision rules (mend what the note asks and nothing else, nothing invented, the writer's own lines kept), checked, made to flow naturally with what is before and after it (a rule, seven checks and a reading of every join), and left alone where it cannot be mended; the revised chapter lands with every change highlighted, the writer's text kept as a draft; each change is accepted (the highlight goes), put back or rewritten, one at a time or all at once; the highlights are drawn over the text, follow it, are kept beside the project and are never in the chapter's file; the voice is measured against the writer's own words with this chapter's first, and the chapter must not move away from its writer; two pieces measure it on Gemma 4 and the server's model Built and measured 4 Dec (round 154).
62. [x] [A.41 to A.46](pieces/209-A.41-working-on-a-piece-of-a-chapter.md) Working on a piece of a chapter, in the draft that is open (L, six pieces, each with its own brief in files 210 to 215, the shared design in 209; asked for 5 Dec: "work on pieces of a chapter within the existing draft… it should know what to work on and be able to create revisions, suggestions, and rephrasings"; planned 5 Dec, round 155): the chat knows which piece is meant (the selection, a quote, a place said plainly, a beat, or a description, found by rules; asked when not clear, never guessed), says which it took and marks it, and keeps it in hand for the next messages; the model is given the passage and what is around it; rephrasings (up to three versions), revisions (A.31's engine on one passage, the writer's words as the note) and suggestions (nothing changed; each with **Try it**), every version checked before it is shown; the one the writer picks goes into the open draft in one Undo step, highlighted until accepted, put back or rewritten, under the reply or by right-click; no new draft, button or screen; the model's own tools; kept as training data and measured on Gemma 4 and the server's model. Built 5 Dec (round 156), for review; see the six Outcomes
63. [x] [A.48 to A.53](pieces/217-A.48-what-a-genre-promises-in-the-prompts.md) What a genre promises, in the critique, the outline and the draft (L, six pieces, each with its own brief in files 218 to 223, the shared design in 217; asked for 6 Dec: "bolster the prompts for specific genres in critiquing and in writing drafts and helping with outlines… based on literature and academia leaving room for creativity that pushes the boundaries of genres"; planned 6 Dec, round 157): a card for each of the eleven genres (the promise, what the genre usually owes, its faults, and for every convention a well-known book that broke it, each line with its source); a convention is a question, never a rule; **On purpose** on Prose Profile for what the writer breaks deliberately; the critique reads against the card and marks a note that comes from a convention; outlines and ideas get the genre's shapes and always a departure beside the usual way; a draft gets one or two lines below the writer's voice; each use measured with and without the card on Gemma 4 and the server's model, and turned off where it does worse. Built 6 Dec (round 158), for review; the critique is on, the outline and the draft are off as measured; see the six Outcomes
64. [x] [A.54](pieces/224-A.54-a-chapter-written-beat-by-beat-into-the-chapter.md) A chapter written beat by beat, into the chapter (L; asked for 6 Dec: "the writing response keeps getting cut off. it also isn't being placed in the chapter but in the chat. we would go beat by beat through the outline…"): "write the chapter" and "Given the outline please write the chapter." are drafting requests; a chapter whose plan has beats is offered **Write beat by beat · Talk it through first · Not now**; long beats are named and offered split; each beat is one request with the outline, the summaries, the plot, the people and the world it names, and goes into the chapter as it is done, never the chat; **Undo all**; a pop-up offers to compact the chat at three fifths of the model's room. Built 6 Dec (round 159), for review; see the Outcome
65. [x] [A.55](pieces/225-A.55-each-beat-asked-about-a-length-offered-and-the-joins.md) Each beat asked about, a length offered, and the joins (M; the writer's answers to A.54, 6 Dec: "the chat should ask questions on each beat to help it write instead of offering three versions… the offer should suggest a chapter length with a recommendation… termination should be as natural as possible… users may ask the tool to improve transitions between beats"): the offer recommends a length from the writer's other chapters (**Write about N words · Another length**, or a length typed); before each beat one or two questions (**Write it · Write the rest without asking**), one version a beat; each beat told how to begin and end, repeated openings and summary endings mended; "improve the transitions" smooths the joins keeping every name and line, with **Undo the transitions**. Tests written first. Built 6 Dec (round 160), for review; measured on Gemma 4 and the server; see the Outcome
66. [x] [A.56](pieces/226-A.56-a-beat-reshaped-while-it-is-thought-through.md) A beat reshaped while it is thought through (M; asked for 7 Dec: "as users think through each beat, allow them to reshape it. recommend a new length if changes to the event are made. some events may be deleted. some may be completely changed including their title, some may just be minor changes. the chat should pick up on this."): "delete this beat" (asked first), "rename this beat to …", "change this beat to: …", for the beat asked about or a later one; any other reply read by the Plot model as only an answer, a minor change, a new event or a deletion, the change put in the plan and shown as the model's reading; a new length recommended after a deletion or a new event (**Make it about M words · Keep about N words**); the Planner's outline kept in step. Tests written first. Built 7 Dec (round 161), for review; see the Outcome
67. [x] [A.57](pieces/227-A.57-a-conversation-before-each-beat.md) A conversation before each beat (M; asked for 7 Dec: "the idea is to get to an organic conversation before the beat is written … the questions can be critical and force an event revision or make the user think more deeply about what they are doing."): the Plot model talks with the writer about each beat, one question at a time, critical where it helps, with the whole conversation each turn; a reply that changes what happens goes in the plan (A.56); the beat is written when the model has what it needs, the tier's most questions are asked, or the writer says so, given what was settled and the writer's words. The shared talk is `src/ai/talk.py`. Built 7 Dec (round 162), for review; see the Outcome
68. [x] [A.58](pieces/228-A.58-a-conversation-before-the-chapter-is-revised.md) A conversation before the chapter is revised (L; the same request): the critique's notes talked through one at a time, the editor asking and pushing back, instead of A.33's rounds; the revision written when the questions are answered. Planned 7 Dec (round 162). Built 11 Dec (round 168), for review: new `src/ai/revise_note_talk.py` and `src/ui/revise_note_chat.py`, `beat_context.for_revision`; A.33's rounds stay with no Critique model or an unreadable step; no new field in the session. On eight scripted replies the server's model read 8 of 8 states right, Gemma 4 7 of 8; neither read a refusal as taken. See the Outcome
69. [x] [A.59](pieces/229-A.59-a-conversation-before-a-passage-is-revised.md) A conversation before a passage is revised (M; the same request): **Revise** and **Suggestions** on the passage in hand talk first; **Rephrase** stays immediate. Planned 7 Dec (round 162). Built 11 Dec (round 169), for review: new `src/ai/passage_talk.py` and `src/ui/passage_talk_ui.py`; Revise and Suggestions are talked through first when a Critique model is set, Rephrase is not; the model's "leave it" or "the problem is elsewhere" is shown as its reading and never acted on. On five faulted passages neither Gemma 4 nor the server's model said "leave it". See the Outcome
70. [x] [A.60](pieces/230-A.60-the-beat-talk-knows-the-story-and-critiques-the-beat.md) The beat talk knows the story and critiques the beat (M; asked for 7 Dec: "help write beats on request as we go through them … bring in the context, worldbuilding, characters, manuscript, and chapter as relevant … We will want to critique the beats and writing here … The genre is also relevant"): the talk before each beat is given the drafting brief's parts, the world the beat names, the chapter so far and the genre card (`src/ai/beat_context.py`); its first step gives the model's read of the beat against them; "help me develop this beat" brings the model's own version with **Use it · Not this**. The revision half is added to A.58 and A.59's briefs. Built 7 Dec (round 163), for review; see the Outcome
71. [x] [A.61](pieces/231-A.61-a-draft-button-and-a-draft-already-there.md) A draft button, and a draft already there (M; asked for 8 Dec: "lets add a draft button to the write module … if the draft exists, it should ask whether the user wants to create a new draft, redo the current draft, or perform revision work … if redoing the draft, ask users if there are pieces to keep … if the user wants to revise, ask the user to highlight the passage or provide sections to revise"): **✍ Write a draft** on Write's Draft tab opens the chat and asks for the draft; a draft already there brings **Revise it · Redo it · New draft · Write after it**; Redo keeps the pieces the writer highlights or names, word for word; Revise revises the next passage highlighted or named. Built 8 Dec (round 164), for review; with the writer's answers the same day: New draft asks **Start a new draft · Wipe it**, a chapter with no beats is planned in the chat first, the button is beside Analyze ▾, and a way the old draft could be lost at a save (since A.54) is fixed. See the Outcome and Review notes

**One project, its subprojects: phase J** (asked for 10 Dec; decision 34;
[subprojects.md](subprojects.md), which every J session reads whole).
In this order, one piece a session. Four parts, each ending at a gate in
[checklist.md](checklist.md), section 2. J.5, J.12 and J.13 touch stored
data: the writer takes a checkpoint and runs the safety check before
trying them. J.11 runs real models, alone. A.58 and A.59 above were
built on 11 Dec (rounds 168 and 169).

72. [x] [J.1](pieces/232-J.1-the-project-as-the-title-its-subprojects-under-it.md) The project as the title, its subprojects under it (M; no model): the head card is the project's title, a click goes to its own screens (Characters, World, Timeline, Encyclopedia as links); subproject rows with a kind chip when the project mixes kinds; "＋ New subproject…"; saves four from-before projects first, for every later test. Nothing stored. Built 11 Dec (round 170), for review: new `src/ui/project_title.py`, `scripts/make_before_phase_j.py` and the four projects in `tests/fixtures/before_phase_j/` (saved at 9896d59 with uncommitted work); the card in both themes; Write still 12 / 0 / 0 / 5. See the Outcome
73. [x] [J.2](pieces/233-J.2-subproject-the-words-the-new-subproject-box-the-right-length.md) "Subproject": the words, the new-subproject box, the right length (M; no model): about 45 texts that say "novella" through one module; the box chooses a kind first; a Podcast subproject is measured as a podcast, not a novella. Nothing stored. Built 11 Dec (round 171), for review: new `src/ui/subproject_words.py`; the sidebar, its menus and boxes, Review ▸ and the Critique say "subproject" for every kind; the box asks Kind, then a name offered for it, with one Create button; a podcast subproject's length is in minutes and its title page says "A Podcast". Stored critique labels kept. See the Outcome
74. [x] [J.3](pieces/234-J.3-everything-follows-the-subproject.md) Everything follows the subproject (M; no model): one list of what redraws on a switch (Publish and the head card added), each once; Characters and World not touched; no screen built again; proved by a test. Nothing stored. Built 11 Dec (round 172), for review: new `src/ui/subproject_switch.py`; the three switch handlers are call lines to it; ten followers, each once a switch, Publish and the Prose Profile's "This chapter" redrawn when shown; Characters and World untouched; nothing built again. See the Outcome
75. [x] [J.4](pieces/235-J.4-groups-in-the-sidebar.md) Groups in the sidebar (S; no model): a named heading over subprojects, from the right-click; the new `<project>.subprojects.json`, written only once a group is made. **Gate: part 1.** Built 11 Dec (round 173), for review: new `src/data/subproject_store.py` and `src/ui/subproject_groups_ui.py`; headings in the list, made and changed from menus or by dragging a row onto one, each with Undo; the file written only once a group is made; the code from before phase J opens a project with groups. See the Outcome
75a. [x] [J.4b](pieces/270-J.4b-the-main-tabs-on-two-lines.md) The main tabs on two lines (S; no model; asked for 11 Dec; decision 37): the project's line (its name, Characters · World · Prose Profile · Visuals) over the open subproject's (its name, Write · Plot · Revise · Publish · Studio); Plot on the subproject's line, still the shared plot until J.5 and J.6. Nothing stored. Built 11 Dec (round 174), for review: new `src/ui/screen_lines.py`; `screen_groups.GROUPS` regrouped; one call line in `main_window.py`; `top_level_tabs` 5 → 9 as asked, the same ten screens. See the Outcome
75b. [x] [Y.1](pieces/271-Y.1-dataset-curation.md) Dataset Curation (M; no model; asked for 12 Dec; decision 38): model training leaves for its own tool; the Training Studio becomes Dataset Curation, one page that gathers, curates and exports a training set and, beside it, a validation set held out from it; the Corpus Library also takes a file or folder here, a rows file at a URL, DVC, git, a cloud bucket, and Hugging Face from ➕ Add custom…; 🗑 Manage trained models… opens the Local Models Hub, whose new 👁 Hidden models… brings a hidden built-in model back. Built 12 Dec (round 175), for review: new `src/ui/dataset_curation_window.py`, `src/data/dataset_split.py`, `src/data/dataset_sources.py`; `training_tool_window.py` kept as the old name of the same module; the training-only modules and `src/cloud/` removed. See the Outcome
76. [x] [J.5](pieces/236-J.5-a-plot-for-each-subproject-how-it-is-held-and-stored.md) A plot for each subproject: how it is held and stored (M; no model; **stored data**): `project.story_planning` is the open subproject's plot; the project file still holds the first one's; own plots in the new `<project>.plots.json`; an existing novella keeps sharing. No screen changes. Built 15 Dec (round 202), for review: new `src/models/subproject_plots.py` (`state`, `plot_of`, `sync`, `swap`, `give_own`, `share_again`) and `src/data/plot_store.py`; call lines in `project.py`; a new subproject starts with its own empty plot; the file written only once one has an entry; a recovery copy in each subproject's `subproject.json`; the safety check reads the file; the same edit in a novella writes the project file byte for byte as the code from before phase J does. Until J.6 the Plot screen does not follow a switch: make no new subproject in a real project until then. See the Outcome
77. [x] [J.6](pieces/237-J.6-a-plot-for-each-subproject-on-screen-and-for-every-reader.md) A plot for each subproject: on screen and for every reader (M; fake models): Story ▸ Plot follows the switch and is read back first; a late answer lands in the plot it was asked for; a check of a subproject that is not open reads its plot; "Give it a plot of its own…" offered in one line. Built 15 Dec (round 204), for review: new `src/ui/subproject_plot_ui.py` and `src/models/plot_reading.py`; call lines elsewhere; Plot follows a switch (lazy when not in front) and is read back only into the plot it shows; one line under Plot's heading with Give it a plot of its own… / Share … again… (asked first, Undo on the status bar); a chat reply or a Plot AI card lands in the plot of the subproject open when it was asked ("Added to …'s plot"), and for a dropped one asks Add to the open plot · Discard; readiness, the Critique, the timeline check and a package's tags read the plot of the subproject they work on; Visuals' plot beats follow. Nothing stored is new. See the Outcome
78. [x] [J.7](pieces/238-J.7-linked-plots.md) Linked plots (M; no model): **Bring in ▸** on Story ▸ Plot links another subproject's whole plot or chosen parts; read live from its owner, read-only where linked, never copied; "Remove the link" deletes nothing. Built 16 Dec (round 205), for review: new `src/data/plot_links.py` (`link_all`, `link_items`, `unlink`, `linked`, `gone`, `with_linked`) and `src/ui/plot_links_ui.py`; `"plot_links"` in `subprojects.json` only once a link is made; Bring in ▸ beside Add Event (more than one subproject, an own plot), a box with The whole plot or Chosen parts; linked items in a group "From …" after the subproject's own, read-only cards with Open in…, Show beside (greyed until J.9) and Remove the link (Undo); quiet on the pyramid; `plot_reading` gives every reader the whole plot (the Critique and the chat's plot mode marked "(from …)"; byte for byte with no links); Give it a plot of its own… links the plot it shared; the drop box names who brings in from it. Themes and tensions are not linked. See the Outcome
79. [x] [J.8](pieces/239-J.8-the-projects-timeline-ties-them-together.md) The project's timeline ties them together (M; no model): World ▸ History & Timeline events connect to subprojects and their plot events (Appears in; On the project's timeline; Add to the project's timeline). Optional. **Gate: part 2.** Built 16 Dec (round 206), for review: new `src/data/timeline_links.py` (`of_event`, `for_scope`, `for_plot_item`, `connect`, `disconnect`, `change_event`, `for_model` for J.10) and `src/ui/timeline_links_ui.py`; `"timeline"` in `subprojects.json` only once a connection is made, a connection to a linked item kept under its owner, one to what is gone kept and not drawn; the event's box gains **Appears in:** with Change… ▾ (a scrolling list of subprojects with their plot events and subplots), the list a chip per subproject ("+2" past three), the filter row **Subproject: All ▾** (more than one subproject; the drawn timeline follows it); a plot event's and a subplot's box gain **On the project's timeline:** (links that go to the event, Connect… ▾, Add to the project's timeline, made through World's own Add with Undo); all kept on the box's Save; removing a connected event says how many. Nothing inside `worldbuilding`; a Novel's counts unchanged. The part 2 gate is the writer's. See the Outcome
80. [x] [J.9](pieces/240-J.9-beside-read-only.md) Beside, read-only (M; no model): one window showing another subproject's part or plot while writing; never editable; never writes. Built 16 Dec (round 207), for review: new `src/ui/beside_window.py` (`BesideWindow`, `show_part`, `show_plot`, `window_of`); a window with the subproject and what to show (Plot, then each part in its kind's words), a plain Open in …; a part's text read only in the reading column (the open editor's text for the open chapter, else memory, else its file, never loaded into the project) with a Plan fold (outline and beats, no notes); a plot as an outline with "From …" for what it links; redrawn on activation, save, switch and list changes, a sentence when a part or subproject has gone; beside the main window when there is room, size and screen remembered, Esc closes, closes with the project. Ways in (more than one subproject only): a part's right-click ▸ Show beside, a subproject's ▸ Show its plot beside, a linked plot card's Show beside (now live). A part of another subproject now gets a short menu first (Show beside · Open it and show every entry…, the old menu as before): question J.9 (c). Stores nothing; a Novel's counts unchanged; the window's counts recorded (`beside_part`, `beside_plot`). See the Outcome
81. [x] [J.10](pieces/241-J.10-what-a-model-reads-from-the-other-subprojects.md) What a model reads from the other subprojects (M; fake models): **Reads from ▸** (linked and adapted-from ticked by default); one block of background built from stored summaries, fitted, with no private field; the chat uses it and the context preview shows it. Built 16 Dec (round 208), for review: new `src/ai/subproject_context.py` (`reads_from`, `defaults`, `set_reads`, `block`, `ON`, `add_default_source` for B.9) and `src/ui/reads_from_ui.py`; `"reads"` in `subprojects.json` only when a tick differs from the default; Reads from ▸ on a subproject's right-click (more than one subproject; "(linked)", "(adapted from)"; Undo); the block (name and kind, plot outline without what is already linked, the kept summaries of its parts, the connected timeline events; compact for a local model; whole subprojects dropped from the end; private values out; a later-dated part held back) goes into the chat after the project's own material, and the chat's own searches also read those subprojects; the preview lists "From other subprojects". Every chat prompt of a project that reads nothing is byte for byte as before (test). Questions J.10 (c) to (f). See the Outcome
82. [x] [J.11](pieces/242-J.11-measured-then-drafting-and-the-critique.md) Measured, then drafting and the critique (M; **the box and Gemma 4, alone**): with and without the block on an invented three-subproject project; each use on only where it is no worse. **Gate: part 3.** Built 16 Dec (round 209), for review: measured on the box (critic, fast) and Gemma 4 with `scripts/measure_subproject_context.py` (an invented project, *The Bay Light*: a novel, a novella that follows it, a podcast season adapted from it). With the block / without: the chat answered 12 of 12 questions only another subproject knows against 0 or 1, its own 5 of 6 either way (stays on); the Critique's Canon report caught 3 of 3 planted contradictions against 0, with no false alarm once its ask was mended (the first ask raised 2 on the box) (**on**); the Plot AI never clashed either way and used more of the other subprojects' facts (**on**); drafting and the beat talk kept 4 to 6 facts of 12 against none and contradicted none, but drafted a little further from the voice on the box's fast role (1.23 against 1.19) and Gemma 4 (3.18 against 3.11), so **off** (call lines in place). New `src/ai/subproject_uses.py` (`text_for`, `for_critique`, `split_critique`, `route_notes`, `mark_plot_ai`, `into_plot_ai`); a critique note naming a read subproject it contradicts goes to "Across subprojects" as a note. Every request of a project that reads nothing is byte for byte as before (test). Question J.11 (a). See the Outcome
83. [x] [J.12](pieces/243-J.12-add-a-project-as-a-subproject-the-writing-the-plans-the-plot.md) Add a project as a subproject: the writing, the plans, the plot (M; no model; **stored data**): File ▸ Add a project as a subproject…; read from a copy; a preview first; chapters, plans, drafts, kinds and the plot copied in as new subprojects in a group; Undo until the next save. Built 16 Dec (round 210), for review: new `src/data/project_add.py` (`read` from a scratch copy, `plan`, `apply`, `undo`, `changed_since`) and `src/ui/project_add_ui.py` (`PreviewDialog`, `start`, `run_undo`, `forget`); File ▸ Add a Project as a Subproject… and the title's right-click; refused in a sentence (unsaved, itself, unreadable, newer); new ids only where they clash, every reference inside the copy corrected; the other's main plot as the first new subproject's own, a novella that shared it linking the whole of it; a group with more than one; `"added"` in `subprojects.json`; any failure takes it all away; Undo (all or nothing, only while unchanged) until the writer's save. The other project's folder byte for byte the same (test). Characters and world: J.13. Questions J.12 (c) to (g). See the Outcome
84. [x] [J.13](pieces/244-J.13-add-a-project-as-a-subproject-its-people-and-its-world.md) Add a project as a subproject: its people and its world (M; no model; **stored data**): each offered one by one; a shared name asks Keep mine · Keep both · Fill in what mine lacks; nothing of the project's replaced. Built 16 Dec (round 211), for review: new `src/data/project_add_world.py` (`offer`, `apply` inside J.12's add, `roll_back`, `undo_entries`, `settle_sides`, `undo_done`, `keep_unshown`) and a second page in the preview, **People and world** (`project_add_ui.WorldPage`: Next, Back, a tick and a line for each, a card with yours and theirs and the three choices for a shared name, "For all … with the same name"); every list of World and of a character covered (a test walks the models); references by id follow (the added copy, yours, or the bare name); ids that clash renewed; pictures copied under a new name if taken, a missing one said; a person's private fields with them (not a linked source), a real person's secret left behind in a project that is not a true story; each added timeline event connected to the new subprojects (its own connections brought, renumbered); the older text after yours under "From …"; Undo takes out only what is unchanged since and lists the rest. The other project's folder byte for byte the same (test). Found: the World screen's save empties the older text sections (question J.13 (d), for J.14). Questions J.13 (b) to (f). See the Outcome
85. [x] [J.14](pieces/245-J.14-sweep-for-phase-j.md) Sweep for phase J (M, repeatable; last): from-before projects byte for byte; every J action against a folder comparison; both themes at the four sizes; the documents. **Gate: part 4.** Swept 16 Dec (round 212), for review: **fixed J.13 (d)**: every save, autosave and search refresh emptied World's older text sections, custom sections and loose stars (proved by a failing test); `save_guard._world` now keeps what the World screen does not show (`project_add_world.keep_unshown`), and a Novel saves byte for byte as before. Also: two texts that said "chapters"/"Manuscript" in another kind, the safety check counts Reads from, the unused `write_frame.ChaptersHead` taken out, and the model-wait line no longer puts a slot on the window's `destroyed` (the likeliest cause of A.53 (e)'s worker crash). Checked: the four from-before projects through the window, a Novel byte for byte against the code from before phase J, a project using every J feature in that older code, every J action against a folder comparison (new `tests/folder_compare.py`, for B.11), the colour guard, J.1's capability checklist, the words; inventory.md, DESIGN.md, subprojects.md (*As built*), the app's README and the AI guide brought up to date. 22 tests in `tests/test_phase_j_sweep.py`. Questions J.14 (a) to (c). See the Outcome

**Settings tuned as it writes: phase T** (asked for 11 Dec; decision 35;
[sampling_controller.md](sampling_controller.md), which every T session
reads whole). Independent of phase J: it can be built before it or
between its parts ("Do T.1"). **The chat's reply comes first in every
piece.** In this order: T.1, T.1b, T.1c, T.2, T.2b, T.3, T.5, then T.4,
and T.6 after T.5 and X.13b. T.1,
T.3 and T.4 run real models, alone, on invented prompts; T.3 and T.4 for
hours, in parts. **T.3 is the place to stop** if choosing settings by
task does not beat today's fixed ones.

86. [x] [T.1](pieces/246-T.1-the-gauges-the-four-settings-and-the-log.md) The gauges, the four settings and the log (M; small probes on the box and Gemma 4): surprisal, repetition, length, latency and the existing verifiers as numbers; `repetition_penalty` reaches both engines; a log with no text; the chat's reply captured first; every task still writes at today's settings. Built 12 Dec (round 190), for review. **Probes** (invented prompts, one request at a time, the key on stdin; `tier_runs/2026-12-12-sampling-probes.json`): on the box all four settings act by their own names (`min_p`, `top_p` after temperature; `repetition_penalty` 1.3 lowers a repeated word, 2.0 breaks a forced list), so nothing stands in; its log-probabilities are after temperature and before the cutting; `seed` does not repeat a reply; `logprobs` is refused at temperature 0 and costs nothing at 0.7 (62.9 ± 3.5 against 60.7 ± 2.1 tokens a second); **a route that carries a reply on exists** (`/v1/completions` through the proxy, the model's template written by the app, `drop_params`; the next segment read 67 of 68 prompt tokens from the cache). On Gemma 4 the four settings act through `make_sampler` and `make_logits_processors`, the log-probabilities are the model's own, true entropy is read at every token, and a sampler can change from any token on. **Built:** `src/ai/sampling/knobs.py` (`Settings`, `LEVELS`, `TASKS`, `today`, `settings_of`, `Limiter`), `telemetry.py` (`Segment`, `Telemetry`, `OBS_LAYOUT` of 61, `OBS_VERSION` 1; 0.23 ms a segment), `verify.py` (`verify`, `verify_set`: the existing checks only), `log.py` (`ENABLED` false outside tests until T.1b, `may_log`, `write`, `read`, `join_human`; `~/.creativeos/sampling_log.jsonl`, no text), `capture.py`, `baseline.py` and `scripts/sampling_baseline.py`; call lines in `llm_client.py`, `task_server.py` and two in `main_window.py` (the chat's reply). With nothing recording every request is byte for byte the one saved from before; recording on Gemma does not slow it (46.9 against 46.8 tokens a second). The beat, rephrase and revise are left for T.5 (their call sites lack the project the privacy switches need). 37 new tests. See the Outcome.
86b. [x] [T.1b](pieces/251-T.1b-the-switch-and-feedback-questions-in-the-chat.md) The switch, and feedback questions in the chat (M; no model): two ticks beside the data-collection ticks, off until ticked (**Tune the model's settings from my use**, the master, with Delete what was learned…; **Ask me about replies in the chat**); one quiet line under a chat reply (Good · Flat · Rambling · Repeats itself · Off the point · Not now), one a day at most through one gate for every such question, never a bad mark for no answer; what the writer does with a reply logged as a weak signal; no text stored. Built 12 Dec (round 191), for review: `src/ai/sampling/switches.py` (`tuning_on`, `questions_on`, `forget`), `src/ai/asking.py` (`may_ask`, the limits as constants; `~/.creativeos/asking.json`), `src/ui/reply_feedback.py` (`due`, `under`, `at_send`, `on_link`, `weak_signal`; `PAIRS = False`), `src/ui/tuning_settings.py`; `log.ENABLED` is now the tick and `log.signal` logs the weak signals by name; call lines in `creativeos_settings_dialog.py`, `main_window.py` (two), `chat_widget.py`, `reply_room.py`. The ticks sit just above X.5's. Good and Off the point also reach the search's learning. "Show another way" waits for T (k) and T.5. No model run. See the Outcome.
86c. [x] [T.1c](pieces/269-T.1c-asked-seldom-answered-together-look-over-replies.md) Asked seldom, answered together: Look over replies (M; no model): replies worth a word are noted quietly, with no text; the writer opens **Look over replies** when they choose and answers the ones they want, ten at a time; the app picks where an answer teaches most; **These were all fine** for the rest; opened from a link in the chat that shows how many wait, and never announced under a reply. Built 12 Dec (round 192), for review: `src/ai/asking.py` grows the waiting list (`offer`, `waiting`, `count`, `pick`, `read`, `done`, `answer_record`, `forget_waiting`; `~/.creativeos/asking_waiting.json`, ids only: the episode, the project's path, the chat's id, the turn and a 12-character check, never a word, title or name; forty at most, thirty days, a deleted chat's replies dropped) and the registry (`Kind`, `register`, `kinds`; the chat kind registered, T.6 adds the interview); new `src/ui/look_over.py` (`note`, `install_link`, `update_link`, `LookOver`, `Clamp`); `log.join_human` keeps `where: "looked_over"` and `all_fine`; Delete what was learned… empties the list. Call lines in `chat_sessions_ui.py` (two) and `reply_feedback.py` (one). The link **Look over replies (12)** (**Look over (12)** when narrow) ends the chat's row of chats only while tuning is ticked and a reply waits; it is a link, not a button. *These were all fine* is Good at half worth; Done (or closing) takes every row shown off the list. `pick` holds a task to three only while others wait (section 3, T.1c (a)). No model run. See the Outcome.
87. [x] [T.2](pieces/247-T.2-the-environment.md) The environment (M; no model): a Gymnasium environment over a fake, a replay, the box and an MLX engine; a target level for each setting, moved one level a segment; the reward, the limiter and the shield; proved on the fake engine. Gymnasium for development only. Built 12 Dec (round 193), for review: new `src/ai/sampling/reward.py` (`RewardConfig` with every weight of the design, `for_task` from T.1's baseline, `potential`, `step`, `end`, `human`, `signals_worth` with `SIGNAL_WORTH`, `set_term`, `episode_return`; `MoveHistory`; `Shield` with `due` and `recover`, importable by the app), `engines.py` (`Engine`; `FakeEngine`, a seeded Markov word maker with three themes that want different settings and its own verifier; `ReplayEngine`; `BoxEngine`, per segment for `fast` and `critic` by T.1's carry-on route, one request at a time; `MlxEngine`, holding M.1's lock from start to close, its sampler swapped each segment in one open generation), `env.py` (the only module importing Gymnasium: `SamplingEnv`, `Box(-5, 5, (61,))` and `MultiDiscrete([5, 4, 4, 4])`, `LoggingWrapper`, `Task`, `TaskSource`), `requirements-dev.txt` (Gymnasium 1.4.0 installed into the project's venv only); `Limiter.override` and `log.write(…, path=)` added. `OBS_VERSION` unchanged. On the fake engine a tabular bandit beat today by 0.21 and 0.18 on two themes with opposite settings. One short live check each, alone: the box carried one reply over four segments (98.6 to 99.4% from its cache), Gemma 4 over three. 38 new tests (17 skip without Gymnasium). Nothing in the app changed. See the Outcome.
87b. [x] [T.2b](pieces/252-T.2b-the-per-reply-model-a-bayesian-linear-model-on-structured-features.md) The per-reply model: a Bayesian linear model on structured features (M; no model): each setting's level coded against today's, crossed with the task and with temperature; a Gaussian posterior updated one episode at a time; two heads (the rules, the writer's answers); an action is used only if it beats today at the low end of its interval; NumPy only, importable by the app; proved on the fake engine. Built 12 Dec (round 194), for review: new `src/ai/sampling/features.py` (`context`: 14 numbers; `action_part`: 356, zero for today's settings, **with the temperature pairs also crossed with the task family** (216 more than the brief's 140: without them the interval held for 80% of held-out gains on the fake engine, with them 92 to 94%; section 3, T.2b (a)); `phi`, `ALL`, `action_matrix`, `NAMES`, `prior`, `FEATURES_VERSION` 1) and `policy.py` (`Model` with the verifier and human heads and report-only complaint heads sharing the human head's precision; `observe`, `fit`, `learn`, `gains`, `allowed`; `LinearPolicy.act` / `unsure`; `Fixed`; `Policy.load`; `save` through a temporary file; `episodes` from the log; `report`); `posterior.py` works out `A⁻¹` only when a spread is needed (X.8's tests unchanged). The human head counts for a family after 20 answers (section 3, T.2b (b)). On the fake engine (one theme a family), 3,000 episodes: chat +0.27 and beat +0.16 realised over today, opposite temperatures; the city +0.02. `act` 0.50 ms, an update 1.6 ms a head. 26 new tests. Nothing in the app calls it. See the Outcome.
88. [x] [T.3](pieces/248-T.3-explored-offline-and-the-per-reply-policy.md) Explored offline, and the per-reply policy (M; **the box and Gemma 4, hours**): the chat's reply first; every level tried with its probability logged; T.2b's model fitted; boosted trees as an offline comparison; its value estimated offline with an interval, then a live A/B. **The stop point.** Built 12 and 13 Dec (round 195), for review: **the chat on the box passed both gates** (`fast`, and `critic`, which is the same model behind the proxy: explored once): offline +0.063 [+0.030, +0.094] over today, live +0.046 [+0.025, +0.066] with fewer stock phrases (0.935 against 0.846 clear) and no check worse, 13% slower; in `gate.ON` in shadow. **But the rules see little in a chat reply** (81% score 1.0), so the chat needs the writer's answers; Gemma 4's chat did not pass offline (+0.031 [−0.017, +0.080]) and is in shadow to gather them. The beat and the rephrasing passed offline and failed live (the beat kept to its plan less; the rephrasing gave twins); the revision, script line and article stay at today. New `scripts/sampling_prompts.py` (120 chat requests and 75 to 80 of each other kind, invented, split train / eval / never explored), `sampling_explore.py`, `sampling_learn.py`, `sampling_ab.py`; `src/ai/sampling/offline.py` (IPS, WIS, DR and the pseudo-inverse DR-PI the gate reads, section 3 T (e) 2; the trees) and `gate.py`; `features.FEATURES_VERSION` 2 (each setting × the prompt's length, found by the trees). About 12 h 30 min on the box (12,934 requests) and 2 h 35 min on Gemma 4. Figures in `sampling_runs.md`. 24 new tests. See the Outcome.
89. [x] [T.5](pieces/250-T.5-in-the-app-shadow-then-on-where-it-won.md) In the app: shadow, then on where it won (M; fake models): the chat first; one way in for every prose task; shadow first; on by the writer's word per task and model; the app learns from each answer within a bound; a fallback to today's settings; back to shadow by itself if it does worse; one row in the per-model setup. Built 13 Dec (round 196), for review, **for the chat only** (T.3: only the chat passed): `src/ai/sampling/controller.py` is the one way in (`settings_for`, `run`, `writing`; every fallback to today logged with its reason), `monitor.py` (back to shadow by itself after 40 worse requests, said once), `model_setup.py` (Fixed · Tuned per model, in its `model_limits` entry); the starting policies ship in the repo (`src/ai/sampling/policies/chat-fast.npz`, `chat-gemma-4.npz`) and what the app learns is saved beside the log, removed by Delete what was learned…; learning in a background thread within a bound (a refit is due past 20% different). One row, **Settings while it writes: Fixed · Tuned**, in A server… and on Settings ▸ Models (`src/ui/tuned_row.py`). The question under a reply now knows a tried reply and the least sure quarter; `PAIRS` stays off. The beat, the rephrasings and revise are captured through `writing()` with their project (at today's settings). With the tick off every request is byte for byte as before (a test). **Found:** the box's chat asks for 2,000 tokens and T.3 trained at 450 to 750, so on the box it stays at today (`out_of_range`) until a top-up exploration and refit (section 3, T.5 (a)); Gemma 4's chat (1,024) is in range. New `scripts/sampling_refit.py`, `sampling_shadow_report.py`, `harness_tuned.py`. No model run. 39 new tests. See the Outcome.
90. [x] [T.4](pieces/249-T.4-the-per-segment-policy.md) The per-segment policy (M; **Gemma 4, hours**; the box only with a route that carries a reply on; after T.5): settings moved while it writes; linear fitted-Q first, a network only if it beats it; gated on reward, moves and reversals; wired through T.5's controller. Built 13 Dec (round 197), for review: **the gate was not passed**. The chat on the box was explored by segment at the app's 2,000 tokens (3,000 episodes, 19,281 requests, about 5 h 35 min). Moving settings mid-reply was no better than holding T.3's choice: FQE −0.007 [−0.019, +0.002], 0.24 reversals an episode, the shield never fired. Settings add up per segment. The network (IQL) was worse than linear fitted-Q on all three seeds (about −0.12). So no live A/B, no `"segments"` entry in `gate.ON`, nothing shipped. Built anyway, off: `seq.py`, `offline_seq.py`, `segments.py` (the MLX path in segments: limiter, shield, Cancel at a segment, the rest at today's settings after a failure), the controller's `Choice.segments`/`plan`, and `--segments` in the three scripts. Gemma 4 was not explored by segment (Sunday; see T (f)). 25 tests in `test_sampling_seq.py`.
90b. [x] [T.6](pieces/268-T.6-voice-as-a-goal-the-interview-and-voice-matched-writing.md) Voice as a goal: the interview and voice-matched writing (M; **the box and Gemma 4, hours**; after T.5 and X.13b): the voice asked for joins what the controller knows, and how close a reply came to it joins its goal (flat inside the voice's own spread; less anything copied); "Did that sound like {name}?" keeps the measure honest; shadow first. Built 14 Dec (round 198), for review: two families of their own, `knobs.VOICE_TASKS` ("spoken": the interview; "voiced": a beat, Revise or the rephrase sent with the voice brief, from 400 words of the writer's own), with their own features set (new `src/ai/sampling/voice_features.py`, 231 numbers; `policy.Model(feats=)`), so `features.FEATURES_VERSION` stays 2 and the shipped chat policies still load (different from the brief; section 3, T (t)); the goal in new `src/ai/sampling/voice_goal.py` (`term`, `verdict`, `spoken_target`, `voiced_target`, `voiced`, `agreement`, `voice_on`; flat inside the band, less the copied share, under 40 words at half weight, nothing for a pair too alike, off under 4 in 5 agreement) through `verify._voiced`; the interview through `controller.writing("spoken")`; "Did that sound like {name}? Like them · Not like them · Not now" under an interview answer (new `src/ui/interview_voice.py`, only through `asking.may_ask`) and the interview as a kind in **Look over replies** (`asking._read_interview`); new `scripts/sampling_voice.py` and `scripts/sampling_voice_agreement.py`. Measured, invented text only: the box 1,965 requests (about 5 h), Gemma 4 460 (17 min). Offline, policy − today: interview answers +0.000 on both models (today's for every voice); writing in your voice +0.000 [−0.013, +0.013] on the box (a cooler temperature and repetition 1.10 looked better, on too few beats). No gate entry, nothing turned on; with the tick off every request is as before. See the Outcome.

**The right context: phase X** (asked for 11 Dec; decision 36;
[right_context.md](right_context.md), which every X session reads whole).
Independent of phases J and T ("Do X.1"). X.1 to X.4 first; then the
search (X.5 to X.8) and the fitting (X.9 to X.11) may be interleaved;
the prompts (X.12, X.13) after the fitting of their area. Invented text
only; X.7, X.12 and X.13 run a model, alone. **X.5 writes a new file
beside a project** when the writer marks something (agreed 11 Dec,
question X (e)).

91. [x] [X.1](pieces/253-X.1-the-sweep-every-tasks-request-at-every-size-of-model.md) The sweep: every task's request, at every size of model (M; no model): every task's request built on a large invented project and checked against models of six sizes; what fails today written down as a baseline no later piece may add to; a table of every task. Mends nothing. Built 12 Dec (round 176), for review: new `tests/fits/` (`big_project.py`, `recorder.py`, `tasks.py` with 118 builders, `sweep.py`, `chat_stand.py`, `env.py`, `run_all.py`), `tests/test_every_task_fits.py` (719 tests, 54 s on 4 workers), `scripts/fits_baseline.py`, `scripts/task_table.py`, `docs/publishing/fits_baseline.json` (59 tasks fail somewhere; 624 of 2,124 matched cases) and `docs/publishing/task_table.md`; 65 of the 82 files that send a request are swept, 17 excluded with reasons; no `src` file changed. See the Outcome
92. [x] [X.2](pieces/254-X.2-the-searchs-test-set-and-its-plain-faults-mended.md) The search's test set, and its plain faults mended (M; no model): about eighty questions with the items that should be found, and today's score; then the plain faults mended (the search tool that looks under a name nothing carries; the reference library that cannot take a sentence; the gathering that stops at the first long item; a cut made in the wrong unit). Built 12 Dec (round 177), for review: new `tests/retrieval/` (`project.py`, X.1's project with facts planted; `library.py`; `cases.py`, 81 cases over seven tasks; `runners.py`; `score.py`), `scripts/measure_retrieval.py`, `docs/publishing/retrieval_scores.md` and `retrieval_baseline.json`; overall nDCG at 10 from 0.306 to 0.539 (the library 0.083 to 1.000, the search tool 0.197 to 0.827, the chat 0.562 to 0.590); new `src/ai/search_kinds.py` and `src/ai/found_cut.py`; `KnowledgeStore.search` by any distinctive word and BM25; the chat's found-context figure read as tokens, cut at an item's edge (question X.2 (a)); 26 new tests. Not mended here: the critique's and the planner's lists still name kinds nothing carries (X.4). See the Outcome
93. [x] [X.3](pieces/255-X.3-one-budget-for-every-request-the-reply-first.md) One budget for every request: the reply first (M; no model): the reply decided first, from what the task must produce; the prompt given what is left, part by part; each part says which end to keep; one counter; three tasks moved as the proof; a line in Task Routing when a model is too small for its task. Built 12 Dec (round 178), for review: new `src/ai/request_budget.py` (`Reply`, `need`, `plan` → `Budget`, `LEAST`, `too_small`), `src/ai/report_room.py`, `src/ui/task_room_line.py`; `Part.keep` and `keep_within` in `context_budget`, `[scene 1]` read by `fit_numbered`, the careful figure used by `fit_numbered` and `shrink_size` when a context is not known; `model_room.tokens` counts with `context_budget.count`; `context_plan.ceiling`. Moved: the critique reports ask for what 700 words need (1,720 tokens by the estimate, was 900) and carry on or say so when cut; the drafting brief's chapter before keeps its end, its facts the most relevant; world check's reply sized and an unreadable answer said, never taken as agreeing. Sweep: 624 to 582 matched cases failing, "reply below need" 270 to 150, nothing added; search score unchanged (0.539). 29 new tests; four older tests changed, each explained in the Outcome. See the Outcome
94. [x] [X.4](pieces/256-X.4-one-way-in-to-the-search.md) One way in to the search (M; no model): one index for the open project; a query made for the task; nothing found that the prompt already holds, nothing later in the story than the task may read, private details out; fourteen call sites moved. Built 12 Dec (round 179), for review: new `src/ai/retrieval/` (`index.py`: one index per project, shared with the main window's, refreshed without clearing, 0.004 s when nothing changed against 0.22 to 0.28 s for a rebuild; `query.py`: other names, a passage reduced to its names and twelve words, a word's own sentence, a one-word message's turn before; `tasks.py`: 13 rows with today's kinds, counts and figures; `found.py`: `Found` with labelled text and a record with no text; `gather.py`: `find` and `provider`; `sites.py`: the main window's searches by one call line each); `EnhancedRAGSystem.refresh_index`. Moved: the chat's found context, reference, Plot searches (four as one) and search tool, the beat, the critique reports (their "chapter" now real, their own chapter held), the planner (four as one), World word, Rephrase, passage critique, Strengthen, Analyze and enrich, the editor's two search windows and the director; each keeps its old way behind `retrieval.OLD_WAY`. Score: overall nDCG at 10 0.539 to 0.635 (World word 0 to 0.534, Rephrase 0 to 0.311, beat 0.611 to 0.698, chat 0.590 to 0.618), the `never` rate 0.762 to 0; baseline written again. Sweep unchanged. 37 new tests. See the Outcome
95. [x] [X.5](pieces/257-X.5-the-writers-word-on-what-was-found.md) The writer's word on what was found (M; no model; **stored data**: a file beside a project, written only on a mark): a tick, off until ticked; what was found for each reply kept with no text; **Useful** and **Not for this** beside each found item, and **Something missing? Find it…**. Built 12 Dec (round 180), for review: Settings ▸ Data Collection ▸ **Tune what the app finds from my use** (off) with **Delete what was learned…** (asks first; the log only); new `src/ai/retrieval/marks.py` (the log `~/.creativeos/found_log.jsonl`, one line a chat reply that searched: kinds, ranks, the parts of each score, tokens, no text, names or ids; never for a private or own-machines project; `project()` and `read_log()` for X.8) and `src/ui/found_rows.py` (the Preview's 🔍 tab as rows after a reply, with the tick on; the tab's old text kept below); `<project>.found.json` written only on *Not for this* or *Something missing*, through `safe_store`; quiet signals at 0.2 (the reply names the item, the model searched itself, the writer searched within two minutes, the chat's rating); the chat's rating keeps the reply's id and the task's model (P9). The order found is unchanged; score 0.635. 18 new tests. See the Outcome
96. [x] [X.6](pieces/258-X.6-better-finding-with-no-model.md) Better finding with no model (M; no model): BM25 over an item's name and text, word stems, other names, a prior by kind for each task, variety. Switched on only if the test set's score rises. Built 12 Dec (round 181), for review: new `src/ai/retrieval/rank.py` (`words` with NLTK's Snowball stems, offline, and a suffix stripper as the fallback; `index_of`: BM25 with k1 1.2 and b 0.75, the name counted three times, kept on the index and re-read only for changed items; `name_part`: 1 for the item a query name names by any of its names, 0.5 for a mention, possessives and plurals too; `PRIORS` by task, 0.6 to 1.3, set by hand from X.2's failures; `nearness` up to 1.1; `variety`, maximal marginal relevance at λ 0.7 over the first 30; `score`; `gate`). **The gate passed and `rank.ON` is True**: overall nDCG at 10 from 0.635 to 0.802 (the chat 0.618 to 0.799, the search tool 0.827 to 0.947, Rephrase 0.311 to 0.642, World word 0.534 to 0.706, a beat 0.698 to 0.852, Strengthen 0.044 to 0.398), no task down, the `never` rate 0; baseline written again. Every item carries the parts (`words`, `bm25`, `name`, `kind`, `near`, `variety_rank`, `score`) whichever order is in use. The neighbours are scored on the new scale (`search_with_neighbors`' new optional `searcher`) and pass at 0.15, the same share as 0.05 passed. A search takes 2.5 ms against 2.4 ms; building the index 0.19 s plus 0.04 s. 20 new tests; one older test changed (the critique's, explained). Questions X.6 (a) and (b). See the Outcome
97. [x] [X.7](pieces/259-X.7-finding-by-meaning-the-writers-choice.md) Finding by meaning, the writer's choice (M; **a small embedding model, alone**; may be left out): off until the writer picks a model on this computer or their own server; vectors kept in the app's own folder; joined with the word score. Kept only if the score rises. **Part-built 12 Dec (round 182), for review:** step 1 found no embedding route (the box's proxy lists only `critic`, `coder` and `fast`, and each answers 404 for `/v1/embeddings`; no embedding model is in this computer's Hugging Face cache; nothing fetched), so the path was built Off and tested with a fake embedder, and the gate was not run. New `src/ai/retrieval/meaning.py` (`ServerEmbedder` for the writer's server's `/v1/embeddings`, `LocalEmbedder` for a model already in the cache, `embed` in batches one request at a time, the store `~/.creativeos/meaning/<model hash>/<project hash>.npz` by text hash, `forget`, `build`/`start` in the background, `nearest` as one product, `fuse`, reciprocal rank fusion at k 60, `join`), one step in `gather._pool` (`_by_meaning`: with the setting Off only the setting is read), `index.adopt` starts the embedding when chosen, new `src/ui/meaning_row.py` (Search by meaning, two call lines in `settings_dialog.py`; **hidden** until `meaning.GATE_PASSED`), `scripts/measure_retrieval.py --meaning SPEC`. Score with meaning Off 0.802 (the baseline, unchanged); nothing measured on a model. 22 new tests. Questions X.7 (a) to (c): the writer adds an embedding model (the box recommended), then a session measures it. See the Outcome. **Measured 15 Dec (round 201, X.7b's step 0)** with the writer's `BAAI/bge-small-en-v1.5`, alone: 0.802 with words alone, 0.700 fused; **the gate fails** (the chat falls 0.127; World word and a beat rise, Rephrase and Strengthen fall most). The index embedded in 13.2 s (489 texts), a query 10 ms, the store 811 KB. `GATE_PASSED` stays False; kept in `meaning.MEASURED`; the baseline not written. It stays the writer's choice, Off until chosen
97b. [x] [X.7b](pieces/283-X.7b-an-embedding-model-added-downloaded-and-chosen.md) An embedding model: added, downloaded and chosen, as a local model is (M; **a small embedding model, alone**; asked for 15 Dec, decision 40): a card for it on Settings ▸ Models with **Download** and **Use for search**, a tick for it in **Add a model…**, the **Search by meaning** row always shown in Task Routing (Off until chosen), and Add, Download and Test for it in the Local Models Hub; only the files the app reads are downloaded; a model the app's loader cannot run right is said so and not offered; an embedding model is never offered for writing. Its step 0 finishes X.7 (the measure, with the writer's `BAAI/bge-small-en-v1.5`, on this computer since 15 Dec). One new file in the app's own folder, written only when a model is added; no project touched. **Built 15 Dec (round 201), for review:** step 0 finished X.7 (the gate fails: 0.802 → 0.700). New `src/ai/retrieval/embedding_models.py` (`is_embedding`, `can_run`, `KNOWN`, the writer's list `~/.creativeos/embedding_models.json`, `files_for`, `patterns_for`, `about_kind`, `not_embedding`, `try_model`), `src/ui/embedding_cards.py` (Models: a card for each, the state as its chip, **Download**, **Use for search**, **Stop using it**, Remove), `src/ui/embedding_hub.py` (the Hub: listed as 🔎 Search by meaning, Load and Unload off, Run is its Test, Delete removes its files after asking, Add puts a known id in its list); Add a model…'s tick **For Search by meaning**; the row always shown in both Settings windows, with its line; downloads fetch only the files read (`bge-small` about 128 MB); the writing lists drop embedding models at their sources. The real check on `bge-small`: 384 numbers a text, 0.74 against 0.38, 2.3 s to load. 26 new tests; two older ones changed (the row is always shown). `creativeos_settings` buttons 15 → 16 (decision 40). "Search by meaning" leads a card's line rather than being a chip, so the card fits at 150%. See the Outcome
98. [x] [X.8](pieces/260-X.8-the-search-tuned-from-the-writers-word.md) The search tuned from the writer's word (M; no model): a mark acts at once in its own project; corrections to the order learned across projects by phase T's Bayesian linear model, with the order as built as the reference; how much is found per task moved within bounds; shadow first, on by the writer's word, back by itself if it does worse. Built 12 Dec (round 183), for review: new `src/ai/retrieval/tune.py` (level 1 in `gather._find`: *Not for this* left out of that task in that project, *Something missing* put first when its names are in the query, both listed in the Preview with **Put back**; level 2: 65 features, `LinearPosterior` with prior 25, κ 1, cap 0.25, ρ 0.999, worked out from the log a mark at a time, the order as built put on 0 to 1 by rank over the first 20 plus the correction; level 3: each task's room ±0.1 per 20 marks within 0.5 to 2, neighbours off at 0.7 or less and on at 1.3 or more; shadow: "would" logged; the check: 100 marks, the held-out bootstrap interval above 0, X.2's test set not down by more than 0.01, run in a process of its own; back to As built by itself, said once; `BYPASS`), new `src/ai/sampling/posterior.py` (T.2b's step 2, as its brief specifies), Settings ▸ Data Collection ▸ **What the app finds: As built · Tuned from my use** with its line (`found_settings.py`), the Put back line (`found_rows.py`), `scripts/retrieval_tune_report.py`, `tests/retrieval/writer_marks.py`. With no marks, or As built, everything sent is as before (score 0.802). 41 new tests. See the Outcome
99. [x] [X.9](pieces/261-X.9-drafting-and-revising-fitted.md) Drafting and revising, fitted (M; no model): the beat, the outline, ideas, the talks, revise, rephrase, adaptation on the budget; a long scene adapted whole or said; the Rephrase window's reply by the passage and the options. Built 12 Dec (round 184), for review: new `src/ai/request_fit.py` (`shape`: the reply first, the prompt as ranked parts fitted to what it leaves, a request that fits sent as before) and `src/ai/draft_fit.py` (the drafting replies, the outline's rounds), `src/ai/lf_fit.py` (the older long-form writer), `src/ai/rephrase_fit.py` (the Rephrase window: the reply by the passage × the options, one option a request when one reply cannot hold them, the guard on device, the PyTorch cut at the model's own room; call lines only in `rephrasing_agent.py`) and `src/services/speech_pieces.py` (read aloud in pieces); the beat, the outline (in rounds, joined; a cut reply asked again, then said), ideas and the interview (the brief as parts), the three talks (`talk.ask_json` takes parts; beat talk's brief for the plot model's tier), a told plan, revise, revise notes (a long report in pieces), a passage's rephrase and revise, the passage pick (a long chapter in pieces), adaptation (a long scene in pieces) and the Rephrase chat (the newest versions kept) all fitted. On a roomy model every request is the same text as before but two, on purpose (ideas for the chapter; read aloud). The sweep's baseline 808 → 686 entries (122 removed, none added); of this area only *passage: suggest* is left, to X.10 (its request is the passage critique's). Search score unchanged (0.802). 102 new tests; one older test changed (`test_passage_pick.py`: a chapter beyond the room is now read in pieces). See the Outcome
100. [x] [X.10](pieces/262-X.10-critique-and-checks-fitted.md) Critique and checks, fitted (M; no model): the reports, the checks and the summaries on the budget; Loose threads keeps every setup and payoff; Open promises reads the ends; a cut reply never read as an answer. Built 12 Dec (round 185), for review: new `src/ai/check_room.py` (the shared helpers: a prompt the task builds cut into ranked parts that join back byte for byte, sent through `request_fit.shape`; the reply the model will give; the sentence for what was read; a cut reply flagged and, for prose, carried on), `report_fit.py` (the Critique tab's reports: the chapter whole when it fits, else its opening and close, and the prompt's label says which; the manuscript context as parts, characters and position lines first, promises once; the overall summary from every chapter), `promise_fit.py`, `analysis_fit.py` (Analyze: the whole chapter, the records most relevant first, the reply by the sections; Claims asks about every sentence), `passage_fit.py` (Critique this passage: the reply by the passage and the rewrites, one rewrite a request when one reply cannot hold them), `threads_fit.py` (Loose threads: every setup, the setup and payoff lines kept, the scene lines shortened first, the book in parts when even that does not fit, its end never dropped), `promises_fit.py` (Open promises: each part whole or by its opening and close, the oldest left out first) and `overdesc_fit.py`; call lines only in `chapter_analysis_agent.py`. Also fitted: the readiness judge (in rounds), the editorial letter, the submission drafts, voice reading, scene tension, the chapter digest, reader's eye, relationships, the emotional arc (each scene by its ends), story so far (parts sized to the room), the recap (the oldest books shortened first) and continuity across manuscripts (the digests where there is no plan line). Each says what was read. On a roomy model 21 tasks' requests differ on purpose (each a mended cut); the rest are the same text as before. The sweep's baseline 686 → 191 entries (495 removed, none added); of this area only *companion: reader pass* is left, to X.11. Search score unchanged (0.802); scored checks unchanged. 224 new tests; four older tests changed (`test_request_budget.py`, `test_every_request_fits.py`, `test_prompt_size_by_model.py`, `test_drafting_fitted.py`). See the Outcome
101. [x] [X.11](pieces/263-X.11-the-chat-the-plot-the-world-and-the-characters-fitted.md) The chat, the plot, the world and the characters, fitted (M; no model): every block of the chat as a ranked part; Write mode's reply by the words asked for; the Plot assistant fitted; a named person's card never replaced by the project summary; Strengthen never its own reference. Built 12 Dec (round 186), for review: new `src/ai/chat_parts.py` (the Assistant's system prompt cut at its blocks' headings into ranked parts that join back byte for byte, fitted after the reply; the Plot assistant's and the chapter planner's prompts the same way; Write mode's reply by the words asked for, not a floor of 6,000 tokens, and the chat says how many words it can write at once; a Large model on a small window given the shorter wording, said once; the actions block to a small model only when the message asks to change something; the named people and places' cards beside the project summary; the found context's room from the budget), `character_fit.py` (the personality snapshot reads the chapter whole and says what it read; the character profile; Strengthen's field), `companion_fit.py` (the reader pass and judge), `research_fit.py` (the research brief as parts, the short lookup instructions for a small or mid model, its reply what 600 words need) and `compact_fit.py` (Compact in rounds); call lines only in `main_window.py`, `plot_manager.py`, `chapter_planner_widget.py` and `manuscript_editor.py`. World word, Strengthen and Analyze and enrich take their found room from the budget; World word's and the arc's replies are held to the model. One change in `context_budget.fit`: two "words asked about" parts share what is left. On a roomy model every request is as before but six tasks' (on purpose; no copies were stored first, so the `OLD_WAY` switches stand for them). The sweep's baseline 191 → 0 entries: every task passes at every size. Search score unchanged (0.802). 53 new tests; older test files changed: `test_critique_fitted.py` (`LEFT_FOR_X11` empty; the reader pass changes on purpose) and the sweep's `tests/fits/tasks.py` and `chat_stand.py`. Plot mode's own search joins the reply's record (X.5 (f)). See the Outcome
102. [x] [X.12](pieces/264-X.12-prompts-and-rules-drafting-and-revising.md) Prompts and rules: drafting and revising (M; **the box or Gemma 4, the tasks' own measures**): the kind of writing in the beat prompt; rules that contradict their task; rules said twice; five prompts into the prompt bank. Each change kept only if no score falls. Built 12 Dec (round 187), for review, measured on the box (critic, read as mid; about 1,000 requests one at a time, invented text; every measure three times before): new `src/ai/prompt_mends.py` (each change by name with a switch, `OLD_WAY` and `OFF`; `say` puts the app's instructions in the kind's words) and `src/ai/beat_prompts.py` (beat talk, questions, reshape and seams in the bank); the beat's form follows the kind (a podcast's beats came back as a script 2 of 2, 0 before); prose-only tasks told "do not invent story facts" alone; Sharpen and Mend ending with system lines of their own; the mends without the outline's rules; the do-not-write list and "invent nothing" said once; the beat's description once; the format said last, once; the older long-form writer given the house rules and the short lookup instructions for a small or mid model; a small model's first beat-talk turn shorter; Rephrase's found context and thesaurus under their own headings. Revise left more of the passage untouched (0.43–0.47 → 0.65). One change put back: reshape with the house rules (11 of 12 right twice; 12 before). Four new measures (beat questions, seams, the long-form writer, the kind's form). A Novel's prompts unchanged but the listed rules; `OLD_WAY` is X.9's stored copies byte for byte. Sweep baseline still empty; search score unchanged (0.802). 194 new tests; seven older test files follow the new wording. See the Outcome
103. [x] [X.13](pieces/265-X.13-prompts-and-rules-critique-checks-and-the-chat.md) Prompts and rules: critique, checks and the chat (M; **the box or Gemma 4, the tasks' own measures**): short versions of the chat's mode prompts for small models; the kind of writing everywhere; a code comment out of a prompt; the Worldbuilding chat on the Worldbuilding model. Each change kept only if no score falls. Built 12 Dec (round 188), for review, measured on the box (critic; the chat read as small, the rest as mid; about 700 requests one at a time, invented text; each change off and on, three rounds, a control where an after round looked lower): the chat's prompts moved word for word to new `src/ai/chat_prompts.py`; new `src/ai/chat_short.py` gives a small model short versions of Write, Outline, Chapter focus, Plot and Worldbuilding mode, the actions and insertion blocks and the Plot assistant (a fifth to a seventh of the words; every rule traced to the full prompt), mid and above today's text; `chat_short.say` puts every prompt in this area in the kind's words (a Novel's unchanged); new `src/ai/check_prompts.py`: no code comment or emoji in the promise check, the reports' label says "all N words" when all was sent, the anchor rule once, no "one option" beside three rewrites, the overly descriptive verdict at 0.3; the Worldbuilding chat on the Worldbuilding model when one is set. Chat 74 → 75 of 78, Plot assistant 45 → 51 of 60 (no longer invents themes), the rest no worse. Two changes put back (`prompt_mends.OFF`): story check apart on a small model (false findings 1 and 2, none before) and the judges' placeholder answer line (49.2 of 71 right against 53.0, every reply read both ways). New `scripts/measure_x13.py`. Sweep baseline still empty; search score unchanged (0.802). 269 new tests; nine older test files follow the change. See the Outcome.
103b. [x] [X.13b](pieces/267-X.13b-prompts-that-carry-a-personality-and-a-voice.md) Prompts that carry a personality and a voice (M; **the box or Gemma 4, on invented characters**): a no-model measure of "does this sound like them", checked before it is trusted; one voice block for every prompt that asks for a character's voice (how each trait shows in speech, their own lines chosen for the request and never from later in the story); the writer's voice block in the same order. Each change kept only if the measure rises. Built 12 Dec (round 189), for review, measured on the box (critic, read as mid; about 2,000 requests one at a time, on an invented cast of six and three invented writers; each change off and on, three rounds): new `src/ai/voice_fit.py` (eight measures of a spoken voice, a sentence as the unit; `spoken`, `written`, `in_band`, `check`), right on held-out lines 36 of 36 (`scripts/measure_voice_fit.py`, [voice_fit_scores.md](voice_fit_scores.md)); new `src/ai/voice_block.py` (the writer's "speaks:" line first, a line per trait from a fixed table, the reading as instructions, lines chosen for the question and never from after the point). Kept: the interview on the block (nearest 0.72–0.75 → 0.77–0.80, copied and the fact check down) and nothing shown from after the point asked (answers naming a later event 45 → 1 in three rounds); drafting's lines by speaker attributed against every name (a fault: Marta was shown Pip's line). Put back (`prompt_mends.OFF`): the Tests tab's three lines (no rise, though copying fell 0.16–0.21 → 0.02–0.07), drafting's most characteristic lines, the passage critique's speech part, the writer's brief reordered. A first wording that let the model recite its lines was mended before it was kept. New `scripts/measure_x13b.py`; `character_analysis._scan`'s cache now keyed by the names too. Sweep baseline still empty; search score unchanged (0.802). 37 new tests. See the Outcome.
104. [x] [X.14](pieces/266-X.14-the-phases-sweep.md) The phase's sweep (S; no model; last): the baseline empty, the score against the first, every call through the one way in, the standard for prompts, nothing private in any request or log. Built 14 Dec (round 199), no model run. Room: a model no piece saw (6,000 tokens, a longest reply of 1,000, Frontier; `sweep.UNSEEN`) fails 0 of 118 tasks, and `fits_baseline.json` is still empty. Search: nDCG@10 0.802 against X.2's first row 0.306, every task above its first figure; never 0 (was 0.762); a test reads the code for any search outside `retrieval.find` (three named exceptions, a list that can only shrink). Old ways: `OLD_WAY`, `rank.ON` and `tune.BYPASS` each marked for comparison only. Under `OLD_WAY` the measure gives 0.539, and under `rank.ON` off 0.635. Run under each switch, the 39 test files that touch the search pass apart from 2 each that assert the new way (new `tests/x14_switches.py`). Prompts: 11 of 118 tasks meet all four parts of the standard. 27 are in the bank, 26 carry the house rules once, 45 say no Novel's word to a Podcast, and 113 end with their format. Each task is listed with why in [task_table.md](task_table.md) and held by `tests/data/x14_standard.json`, so no task can get worse (new `tests/fits/standard.py`). Feedback: a fresh project sends byte for byte what it sends with `tune.BYPASS`, for chat, beat and critique. Privacy: four planted details reach no request, printed line, log or embedding call. Two leaks were mended to get there: `privacy.redact` now matches across line breaks, and the Analyze character check leaves out a true-story person's notes. Closing table of every S, B and P finding at the end of [right_context.md](right_context.md). 365 new tests in `tests/test_phase_x.py`. See the Outcome for what phase X leaves for the writer.

**A Studio for each subproject: phase B** (asked for 12 Dec; decision
39; [subproject_studios.md](subproject_studios.md), which every B
session reads whole). In this order, one piece a session ("Do B.1").
Four parts, each ending at a gate in [checklist.md](checklist.md),
section 2. B.1 to B.8 need nothing of phase J beyond its first part,
which is built; B.9 waits for J.7 and J.10. B.1 and B.5 touch stored
data: the writer takes a checkpoint with the Video Studio included and
runs the safety check before trying them. (A new subproject's Studio
waited for B.2, built in round 214: it can be tried now.) B.10 runs real
models, alone.

105. [x] [B.1](pieces/272-B.1-a-studio-for-each-subproject-how-it-is-held-and-stored.md) A Studio for each subproject: how it is held and stored (M; no model; **stored data**): `project.video_studio` is the open subproject's Studio; the project file still holds every card of every subproject; which Studio a card is in, and each Studio's look, in the new `<project>.studios.json`; an existing subproject keeps sharing. Saves three from-before projects first. No screen changes. Built 16 Dec (round 213), for review: new `src/models/subproject_studios.py` (`state`, `of`, `every`, `all_cards`, `find_card`, `scope_of`, `sync`, `swap`, `give_own`, `share_again`, `resplit`, `merged`/`merge_into`) and `src/data/studio_store.py` (`load_into`, `save`, `recover_one`, `sidecar_part`, `summary`, `problems`); call lines in `project.py` beside J.5's; the dump is the merge of every Studio, byte for byte for a project with none of its own; `studios.json` written only once a subproject has its own, with a copy in `subproject.json`; J.12's add and Undo carry it; the safety check counts Studios. From-before projects in `tests/fixtures/before_phase_b/` byte for byte; the older code opens two own Studios with every card. **Not to be tried on a real project before B.2.** Questions B.1 (e) to (h). See the Outcome.
106. [x] [B.2](pieces/273-B.2-every-reader-the-right-studio.md) Every reader, the right Studio (M; fake models): the Studio's screen follows a switch; a late clip lands on its own card; a part's video note is never dropped for a card in another Studio; a file is deleted only when no Studio names it; a moved part takes its cards. Built 16 Dec (round 214), for review: new `src/ui/studio_follow.py` (`switched`/`follow`: the board loads the open Studio only when it is another object; `keeps_part`; `delete_card`; `kept_providers`; `after_restore`) and, in `subproject_studios.py`, `studio_for_part`, `part_elsewhere`, `still_used_anywhere`, `follow_parts`, `whose_note` and others. The audit found eleven readers to change (table in the Outcome): `chapter_video` looks in every Studio, the deck editor and a part's video use the part's Studio, `chapter_move` retargets every Studio and the cards follow a moved part (Undo puts pins back), the editors' file deletions and a card's delete keep a file any Studio names, the slide and video editors read the parts they opened on, the chat's reach says which Studio. The part last worked on is kept across a switch and nothing is marked changed; the Studio's waiting save is flushed before a switch. **B.1's caution is lifted.** 18 tests (12 in `tests/test_studio_follow.py`, 6 in `test_subproject_studios.py`); `test_chapter_move_studio.py` reads every Studio, and J.14's flaky byte-for-byte test compares backups by their text. Questions B.2 (a), (b). See the Outcome.
107. [x] [B.3](pieces/274-B.3-on-screen-studio-second-in-a-series-a-studio-of-its-own.md) On screen: Studio second in a series, a Studio of its own (M; no model): Write · Studio · Plot · Revise · Publish in a Video series, the tab moved and nothing built again; "Give it a Studio of its own…" in a from-before subproject's Studio, with Undo. **Gate: part 1.** Built 16 Dec (round 215), for review: new `src/ui/studio_place.py` (`apply`: the Studio's tab moved with `moveTab`, second in a Video series, last otherwise; on a switch, a kind change, a project opened and the Studio back from its window; a dragged order, the Studio out in its window, or one line of tabs: nothing moves), `src/ui/studio_own_ui.py` (the line above both views: "The Fall shares Night Shift's Studio. Give it a Studio of its own…", or "…'s Studio. Its cards are its own." in an empty own Studio; the box with what goes, what stays and the lines no longer drawn; **Give it its own**; Undo putting every list back in its order, byte for byte; whose Studio on the status line) and `src/ui/studio_words.py`. Call lines in `main_window.py` (one), `subproject_switch.py`, `screen_groups.py`, `studio_follow.status`. No count rose (`top_level_tabs` 9). 25 tests; one older test compares the pages, not their order. Questions B.3 (d) and (e). See the Outcome.
108. [x] [B.4](pieces/275-B.4-a-cards-text-from-any-subproject.md) A card's text from any subproject (M; fake models): Pull from chapter and AI fill list every subproject's parts, Adapted from first; one function says what a card's text is; another subproject's text is read-only in the Studio's editors. Built 16 Dec (round 216), for review: new `src/data/studio_sources.py` (`part_for`/`text_for`: own part with text, else the note, else the first Adapted from source, else its own part; `note`, `note_all`, `source_of`, `forget`, `chosen`, `follow_chapters`) keeping `"sources"` in `studios.json` through the new `studio_store.change`, and `src/ui/video_studio/part_choices.py` (the grouped list: this subproject's parts, Adapted from, each other subproject in its own words; one-subproject projects see today's list item for item; `after_fill`; the slim editor's read-only rows with "This text is …'s." and **Open in …**; `open_owner`). Call lines in `studio_widget.py` (`_find_chapter_for_scene`, AI fill, `_jump_to_writer`), `scene_editor.py`, `ai_director.py` (both lookups, and the text when none is given), `studio_follow.kept_providers`, `studio_own_ui.install`, `chapter_move` (notes follow a new id; Undo puts them back); the picker's own words follow the kind. The slide agent and the chat's reach read no card's text, so are unchanged. 22 tests; no older test changed. See the Outcome.
109. [x] [B.5](pieces/276-B.5-a-video-series-from-the-cards-how-it-is-made.md) A video series from the cards: how it is made (M; no model; **stored data**): a plan that changes nothing; a new Video series subproject with a video for each ticked chapter, empty scripts, Adapted from; cards and decks tied to their videos; a part's own video stays; Undo. No screen. Built 16 Dec (round 217), for review: new `src/data/studio_series.py` (no Qt): `candidates`/`anything` (the shared Studio's cards by subproject in the sidebar's order and by part, the loose cards, and what stays with its reason), `plan(project, ticked, name)` (changes nothing; a title used twice gets its subproject's name; the lines that will not be drawn), `make` (subproject, kind, empty Videos as the editor's ＋ adds them, Adapted from, ties of cards and decks, `"sources"` notes, loose cards, look, resplit; rolled back whole, side files' bytes put back) and `undo` (refused once a Video has text or while the series is open; a saved series' folder removed after the save). `make` does not save the project file (B.6 saves the normal way). 28 tests; no older test changed; `project.py` unchanged. See the Outcome.
110. [x] [B.6](pieces/277-B.6-the-offer-and-its-preview.md) The offer and its preview (M; no model; **stored data**): one quiet line in a Studio with cards that could move, "Make a video series… · Not now"; a preview with ticks; Undo until the next save. **Gate: part 2.** Built 16 Dec (round 218), for review: new `src/ui/studio_series_ui.py`: the line, first in B.3's quiet line (`studio_own_ui.show_on` asks `fill` first; narrow, the sentence goes before it wraps), shown where the shared Studio is showing and has cards that could move, unless hidden; Not now (`"offer": {"hidden": true}` through `studio_store.change`); "Make a video series from these cards…" at the end of More ▾ and the Board's +; `SeriesBox` (the name checked as J.2's, a tree of ticks by subproject and part, the loose cards, what stays, what will happen from the plan, one coloured button); Yes flushes the waiting save, builds the plan from the ticks at that moment, makes, refreshes the sidebar and the Studio, saves the normal way, and says "Made “…”: N videos, N cards" with Undo and Open it; Undo until the writer's save (`forget`, from `manuscript_tree.forget_last`), a refusal in a box. 19 tests; two older tests changed (B.3's line test clicks Not now first; the kind sweep names the new baseline entry); no count rose (`novel_offer video_studio` recorded under `kinds`). Part 2's gate is the writer's. See the Outcome.
111. [x] [B.7](pieces/278-B.7-cards-brought-in-as-a-copy.md) Cards brought in as a copy (M; no model): **Bring in…** in the Studio; new cards with new ids; files shared until a copy is changed, then copied once; the owner untouched. Built 16 Dec (round 219), for review: new `src/data/studio_cards.py` (`copy_in`: a deep copy with a new id at every depth and the ids inside it followed, paths kept, tied to a part of this subproject or none, first free squares, lines between copied cards copied, decks not; `"copied"` and the copies' `"sources"` in one write; `undo`, which deletes no file; `owners`, `groups`; `own_before_change(project, card, path, fresh=…)`: a file another card names is never written over: a new file goes beside it, a change is made on the card's own copy in its own folder, at a name that holds no file) and `src/ui/video_studio/bring_in_ui.py` (Bring in… after More ▾ on the second row in the Board view, and in the Studio view where there is room, else under More ▾ above B.6's entry; only with more than one subproject; the box: From, All, the cards by the owner's parts with picture, name and length, Put them under, one line, Copy; "Copied N cards from …" with Undo until the writer's save; a copy's tooltip ends "Copied from …"). Six places that write a card's file at a worked-out name call `own_before_change` (four in `studio_widget.py`, two in `scene_editor.py`): more than the brief's four, all built since each is one line. 40 tests; no older test changed; the hybrid Studios' buttons 13 → 14, recorded (decision 39). See the Outcome.
112. [x] [B.8](pieces/279-B.8-cards-linked.md) Cards linked (M; no model): another Studio's cards shown read-only in the strip, following their owner; usable in this subproject's decks; "Remove the link" deletes nothing. Built 16 Dec (round 220), for review: new `src/data/studio_links.py` (`"card_links"` in `studios.json`, keyed by Studio: `"main"` or an own Studio's subproject id; `link` (all, or ticked cards added), `unlink` (deletes nothing), `read`/`linked` from the owner each time as copies in its story order, its own cards only, `gone`, a dropped owner kept and shown gone; `stored`/`restore` for Undo) and `src/ui/video_studio/linked_cards_ui.py` (the strip's "From …" group after the "+", dashed, a chip naming the owner, never dragged, not in the running time; chosen: read-only, tools off; right-click Open in …, Copy it here (B.7), Remove the link; the Board's side panel "From … · N cards"; the quiet line "1 linked card is no longer in …", after B.6's offer and before B.3's line; Bring in… gains Link or Copy and the tick "All of its cards, and new ones…", with Undo until your save; the deck editor finds linked segments and, where a link exists, gains ＋ Card…). 34 tests; no older test changed; no count rose. Five questions, B.8 (d) to (h). See the Outcome.
113. [x] [B.9](pieces/280-B.9-what-the-studios-models-read-from-the-plot-and-the-other-subprojects.md) What the Studio's models read from the plot and the other subprojects (M; fake models; **after J.7 and J.10**): one block from the linked plots and Reads from ▸, fitted, with no private field; every use off until measured. Built 16 Dec (round 221), for review: new `src/ai/studio_context.py` (no Qt; `ON` with four uses, `ai_fill`, `rewrite`, `actions`, `slides`, all False; `build`: "Adapted from" (B.4's parts in outline), "The whole plot" (J.7's marked plot, tied events first), then J.10's block for Reads from ▸; fitted to J.11's room for the tier and never more than the request leaves after the reply; three new defaults for Reads from ▸, cards linked, cards copied, cards' text, read without a sync so a worker may ask; G.12 holds back what is not yet out; `into` adds the block and one line asking that it be kept to as background, and leaves the request unchanged when it would not fit) and `studio_links.owners`; call lines in `ai_director.py` (AI fill, Rewrite, Actions), `slide_agent.py`/`slide_agent_panel.py` (Slides), `studio_widget.py` and `scene_editor.py` ("From other subprojects: …" on a tooltip or the status line, only while a use is on). With every use off each request is byte for byte the one captured before the piece (`tests/data/b9_studio_before.json`). The chat, Critique and Plot AI now also offer the three new defaults in Reads from ▸. 15 tests; no older test changed but the caller list in `test_prompt_size_by_model.py`; no count rose. Three questions, B.9 (b) to (d). See the Outcome.
114. [x] [B.10](pieces/281-B.10-measured-then-on.md) Measured, then on (M; **the box and Gemma 4, alone**): AI fill, a card's rewrite, actions and the slide agent with and without the block on an invented project; each use on only where it is no worse. **Gate: part 3.** Built 16 Dec (round 222), for review: new `scripts/measure_studio_context.py` (J.11's *The Bay Light* with three more novel chapters and a Video series of six videos Adapted from them; facts planted only outside the text sent; a later-dated episode held back); run on the box's critic and fast and on Gemma 4, one request at a time, results in `tier_runs/2026-12-16-studio-context-*`. With / without the block: rewrite facts kept 5/0, 6/1, 3/0 and instructions followed 12/10, 11/9, 11/10; slides facts kept 3/0, 3/0, 1/0; AI fill facts kept 4/2, 7/1, 0/0, but the critic's AI fill replies were cut short 2 against 1; actions a tie on the box; nothing held back shown, nothing from another time. `studio_context.ON` by tier: AI fill on only for a model on this computer; the rewrite, actions and the slide agent on for both (`DECIDED` names the runs). A Novel sends what it sent. Questions B.10 (a) to (d). See the Outcome.
115. [x] [B.11](pieces/282-B.11-sweep-for-phase-b.md) Sweep for phase B (M, repeatable; last): from-before projects byte for byte; every B action against a folder comparison; the older code opens the result; both themes at the four sizes; the documents. **Gate: part 4.** Swept 16 Dec (round 223), for review: the three from-before projects through the window (both views, every subproject) byte for byte, and the two Novels byte for byte against the code from before; twenty B actions one after another on a copy of the hybrid, each against a folder comparison (the Studio's folder changes only where a changed copy gets its own file or a last card's clip is deleted), nothing lost and the safety check passing after each; a project using all of phase B opens in the older code with every card on its board and comes back with every card in its Studio; `studios.json` deleted and unreadable loses no card. **Fixed:** the two flaky tests of B.10's run (test-only: a readiness file's temporary copy listed mid-write; a receiver PyQt itself adds under an app-wide event filter); the safety check counts links, copies, sources and a hidden offer. **Found, not fixed:** a storyboard saved from one Studio and loaded into another's own Studio puts the same cards in two Studios (B.11 (b)); two notices for an unreadable `studios.json` (a); an empty `"cards"` left by the series' Undo (c). Three harness screens added (the Give it its own box, the sharing and own Studios' Board view); `RESULT: no problems` in both themes. Documents: *As built* in subproject_studios.md, subprojects.md, inventory.md, screens.md, DESIGN.md, multi_window_architecture.md, the app's README. 11 tests in `tests/test_phase_b_sweep.py`. See the Outcome.

**One list, one page, one panel: phase E** (asked for 15 Dec; decision
41; [simple_layout.md](simple_layout.md), which every E session reads
whole). **After J.14, on the branch the writer makes** ("Do E.1 on
branch …"); a session checks the branch before anything and never
changes git state. In this order, one piece a session. Four parts, each
ending at a gate in [checklist.md](checklist.md), section 2. No model,
no box, nothing stored in a project. There is no second layout (the
writer, 15 Dec: "we don't need a classic view"): what a piece stops
drawing stays built and hidden until E.12, and every piece leaves the
app whole.

116. [x] [E.1](pieces/284-E.1-the-ground-today-written-down.md) The ground: today written down (S–M; nothing on screen changes): the capability list made from the live widgets (`tests/data/layout_capabilities.json`), every caller of the ribbon's, the panel's and the list's ways in, the harness's counts and each screen's widgets as they are, a from-before settings file; `top_level_tabs` counted as tabs shown.
117. [x] [E.2](pieces/285-E.2-the-list-beside-every-screen.md) The list beside every screen (M): in both themes at every width (today: Nocturne, 1280 px or more); ‹ List closes it to a strip with **List ›** on every screen; the list and the side panel give way to each other when a screen would fall under 420 px. The tabs are still there.
117b. [x] [E.2b](pieces/296-E.2b-the-screens-are-rows-of-the-list.md) The screens are rows of the list (M; the trickiest): the nine tabs become rows (the project's four under the title card, Timeline and Encyclopedia under World, the subproject's four under the open subproject); the tab lines hidden, not removed; a click on a row never changes the open part; if the rows cannot be built the tab lines show; the app says once where the tabs went.
118. [x] [E.3](pieces/286-E.3-one-line-of-tools.md) One line of tools (M): Home's tools always on the line; Review ▾ · Insert ▾ · Draft ▾ · Tests ▾ read from the ribbon's own pages each time they open, so a later piece's button is there by itself. **Gate: part 1.**
119. [x] [E.4](pieces/287-E.4-feedback-holds-the-companion.md) Feedback holds the Companion (M; fake models): the Companion's widget moved, not rebuilt, into the Feedback tab; everything that opens "the Companion" lands (`panel_tabs.land`); the panel has three tabs until E.7.
119b. [x] [E.4b](pieces/297-E.4b-empty-sections-shut.md) Empty sections shut (S; fake models; split from E.4 when the plan was made ready, 15 Dec): a section of Feedback with nothing in it is shut until it has something; shown, never saved (a Companion section's open or shut is kept beside the project, and only the writer's click writes there); a section the writer opened or shut is as they left it.
120. [x] [E.5](pieces/288-E.5-the-chats-head-three-buttons-and-more.md) The chat's head: three buttons and More (S): Send, 🎤 and More ▾ in view; eleven buttons become three. **Gate: part 2.**
121. [x] [E.6](pieces/289-E.6-the-preview-what-a-page-will-look-like.md) The preview: what a page will look like (M; no screen; needs no other E piece, so it can be built first): a Novel's three looks (Manuscript page, E-book, Printed page), each made from its export's own figures and functions; copies only; nothing private; the exports proved unchanged.
122. [x] [E.7](pieces/290-E.7-the-preview-tab.md) The Preview tab (M): first on the panel; Show as ▾ and Export…; follows the part; made when the tab is shown and when the part changes; the cost of a 10,000-word part measured.
122b. [x] [E.7b](pieces/298-E.7b-the-preview-follows-the-typing.md) The preview follows the typing (S–M; split from E.7 when the plan was made ready, 15 Dec): made again 800 ms after typing stops, only while showing; keeps the cursor's paragraph in view; laid out in the idle loop if a 10,000-word part takes over 150 ms; typing measured with the tab showing and hidden.
123. [x] [E.8](pieces/291-E.8-the-preview-for-the-other-kinds.md) The preview for the other kinds (M): Script, Two columns, Teleprompter, Article, from each export's own function. **Gate: part 3.**
124. [x] [E.9](pieces/292-E.9-fewer-standing-words.md) Fewer standing words (S–M, repeatable): the list's hint to a tooltip; the status line one count that opens to the rest; the daily target's empty box a link; the Planner's and the chat's standing lines to tooltips; the rest listed, not changed.
125. [x] [E.10](pieces/293-E.10-find-anything.md) Find anything (M; the writer said yes to E (c), 18 Dec): Ctrl+K lists every action by its words with where it lives and runs it; made by walking the live menus; never the writer's text.
126. [x] [E.11](pieces/294-E.11-sweep-for-phase-e.md) Sweep for phase E (M, repeatable): every capability line; every control E.1 recorded still there; every changed test accounted for; from-before projects byte for byte; the code from the branch's first commit opens with the settings the branch wrote; both themes at the four sizes; the first five minutes walked and counted; the documents. **Gate: part 4.**
126b. [x] [E.13](pieces/328-E.13-the-project-at-the-top-of-the-list.md) The project at the top of the list (M; asked for 19 Dec; before the part 4 gate and E.12): one tree with the project its root, the project's screens and every subproject under it; an empty first manuscript has no row beside other subprojects, and its menu is in the project's; the chip says Novella; a chosen theme says it waits for the next start.
127. [ ] [E.12](pieces/295-E.12-the-old-drawing-taken-out.md) The old drawing taken out (S–M; a refactor; **only after the part 4 gate**): the hidden tab bars, the ribbon's tab bar and the Companion's entry on the ribbon removed from E.11's list; nothing on screen changes.

**Every level, and every point of change: phase PC** (asked for 20
Dec; decision 44; [points_of_change.md](points_of_change.md), which
every PC session reads whole). **After the follow-ups of 18 Dec (S.3 to
S.14) and before phase Z**, on the branch that holds phase E: these are
writing features, and the writer writes with the app from 21 Dec. Phase
Z goes first if the writer says so. **Built first, tested after** for
every piece (the writer, 20 Dec): its files compile and import, the
`ALWAYS` files and its own tests of what is stored or of the writer's
words; marked `[~]` "not tested: due in PC.14" until PC.14 runs
everything. PC.5, PC.7 and PC.10 touch stored data; PC.13 runs models,
alone, on invented text, and may be left out.

- [x] [PC.1](pieces/342-PC.1-every-part-read-and-measured-part-by-part.md) Every part read, and measured part by part (M; no screen): one reader for the project, a subproject or a part, unopened chapters loaded; figures combined from the parts'; a run in the background that can be stopped; "Your whole manuscript" mended (it read only the main manuscript and unopened chapters as empty). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.2](pieces/343-PC.2-measuring-the-whole-project-a-subproject-a-part.md) Measuring ▾: the whole project, a subproject, a part (M): the scope chooser, the breadcrumb, By subproject and By part to drill down; the part open in Write stays the first choice. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.3](pieces/344-PC.3-prose-profile-under-each-subproject-and-of-one-part.md) Prose Profile under each subproject, and of one part (S): the project's row opens the whole project, a new row under the open subproject that subproject, a part's right-click that part. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [~] [PC.4](pieces/345-PC.4-a-large-project-on-a-small-machine.md) A large project on a small machine (S–M): timed before and after; no pause over 50 ms, memory at most 30 MB over, sized to the machine. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run (stays `[~]` only for the measuring on a small machine, question PC.4 (a)).
- [x] [PC.5](pieces/346-PC.5-points-of-change-how-they-are-held.md) Points of change: how they are held (S–M; **stored: a new file beside a project, `<project>.changes.json`**): a plot event or a world event marked; placed in a part; every point in story order; no second timeline. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.6](pieces/347-PC.6-marking-a-point-on-the-two-timelines-and-in-a-part.md) Marking a point, on the two timelines and in a part (M): a tick in each event's box; Mark a point of change here… on a part; one chooser of points. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.7](pieces/348-PC.7-the-worlds-changes-how-they-are-held.md) The world's changes: how they are held (S–M; **stored: `"world"`**): a note, the fields that change, appears or gone, at a point; an element as of any point, never written into the world. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.8](pieces/349-PC.8-world-changes.md) World ▸ Changes (M): a row under World and a section, Over the story; the points and their changes; Record a change…. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.9](pieces/350-PC.9-as-of-a-point-on-each-element.md) As of a point, on each element (S–M): As of ▾ on an element's detail. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.10](pieces/351-PC.10-pictures-attached-and-variations-how-they-are-held.md) Pictures attached, and variations: how they are held (S–M; **stored: `"pictures"`, a pictures folder made at the first picture from a file**): a variation is a picture of its own with notes, attached to what it shows and to a point. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.11](pieces/352-PC.11-variations-on-visuals.md) Variations on Visuals (M; the writer's picture backend, fake in tests): Generate a variation…, From a file…, Shows ▸, At a point ▸, Notes…, Show ▾. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.11b](pieces/361-PC.11b-the-picture-generator-asks-first.md) The picture generator asks first (S; question PC (g)): a project kept on the writer's own machines sends no picture's prompt online, and no private value goes anywhere. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.11c](pieces/364-PC.11c-enhance-prompt-with-the-local-model-stays-on-this-computer.md) "Enhance prompt" with the local model stays on this computer (S; question PC.11b (a)): planned 21 Dec; built 21 Dec (round 285): Local SLM is a model on this computer, never downloaded, none under 8 GB or 2 GB free, let go after each enhance (`src/ai/prompt_model.py`). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.11d](pieces/378-PC.11d-a-local-model-on-disk-is-loaded-offline.md) A local model whose files are all here is loaded offline (S; question PC.11c (d)): planned and built 22 Dec (round 302): every local model loaded through transformers, diffusers, mlx_lm or mlx_vlm is loaded offline, for that load only, when its files are all on this computer (`src/ai/offline_load.py`). Not tested: due in the next test round. Tested 22 Dec in round 305 (the test round: 10,951 passed, 125 skipped, 1 failed, a test's, mended).
- [x] [PC.11e](pieces/379-PC.11e-the-picture-generator-reads-settings-again-after-a-save.md) The picture generator reads Settings again after a save (S; question PC.11c (e)): planned and built 22 Dec (round 303): a Provider, Local Model or any other value changed in Settings ▸ Image Generation is used from the next picture, with no restart; a picture being made finishes as it began (`image_generation_agent.settings_saved`). Not tested: due in the next test round. Tested 22 Dec in round 305 (the test round: 10,951 passed, 125 skipped, 1 failed, a test's, mended).
- [x] [PC.12](pieces/353-PC.12-over-the-story-the-change-seen.md) Over the story: the change seen (M): a strip of pictures and changes in story order on a character's page and a world element's detail. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.13](pieces/354-PC.13-the-world-as-of-the-part-for-a-model-measured-then-on.md) The world as of the part, for a model: measured, then on (M; **models, alone**): the chat, a draft and the critique given each world element as of the last point before the part; measured on the box, Gemma 4 and Qwen 2.5 7B, no worse on all three, on. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [~] [PC.14](pieces/355-PC.14-sweep-for-phase-pc.md) Sweep for phase PC (M, repeatable): every test run and mended, each danger, a Novel byte for byte, an older copy of the app, the harness, speed; the marks to `[x]`. **Gate.** Built 21 Dec (round 279), the test round with Z.18, limited to what changed: first run 10,922 passed, 122 skipped, 78 failed (three the app's, mended); after the mends 4,305 passed, 2 skipped, the 2 failed mended (73 passed); the harness no problems in both themes; both real projects pass the safety check; speed against SP.16: 32 figures more than a fifth worse, the window and its memory unchanged (question Z.18 (d)). Then the full suite run 21 Dec (round 281): 11,275 passed, 122 skipped, none failed, 19 min 50 s; *As built* written. `[~]` for speed only: those 32 figures (SP.18) and PC.4's figures not taken again.

**Articles, op-eds and papers: phase Z** (asked for 17 Dec; decision
42; [articles_and_papers.md](articles_and_papers.md), which every Z
session reads whole). **After E.8, on the branch that holds phase E**
(or the main line once it is merged); a session checks both before
anything and never changes git state. In this order, one piece a
session; part 3 may be asked for before the rest of part 2 once Z.5 is
in ("Do Z.11"). Four parts, each ending at a gate in
[checklist.md](checklist.md), section 2. Z.5 and Z.15 run real models,
alone, on invented text; Z.1, Z.9, Z.11 and Z.12 touch stored data.

128. [x] [Z.1](pieces/299-Z.1-a-form-for-each-part-how-it-is-held.md) A form for each part: how it is held (S–M; no model; **stored: two keys in the kind file, only when chosen**): one table of forms (News story, Feature, Explainer, Op-ed, Column, Essay, and a paper's sections), each with its outline, usual length and line for a model; a part's form and its own length read and written; Journalism and Editorial fixtures made first. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
129. [x] [Z.2](pieces/300-Z.2-the-form-on-screen.md) The form on screen (M): right-click a part ▸ Form ▸; Planner ▸ Events offers the form's outline as empty cards; the count reads against the form's length or the writer's own. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
130. [x] [Z.3](pieces/301-Z.3-every-model-is-told-the-form.md) Every model is told the form (M; no real model): the form's line takes the place of the one "article" line for a draft; one sentence in the kind's block for every other reader; no prompt longer, nothing added to `fits_baseline.json`. **Gate: part 1.**. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
131. [x] [Z.4](pieces/302-Z.4-the-reporting-and-what-is-not-in-it.md) The reporting, and what is not in it (M; no model): the outline cards are the reporting; "Add from a source ▸" on a card (on the record only); a check that lists every figure, date, name and quotation in a text that is not in the cards, a quotation word for word; scored on invented reporting. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
132. [x] [Z.5](pieces/303-Z.5-an-article-drafted-from-the-reporting-measured-then-on.md) An article drafted from the reporting: measured, then on (M; **the box and Gemma 4, alone**): the drafter told to use only the cards and to write TK; **Not in your reporting** above the control that takes a draft, always; the wording on only where a draft holds no more made-up things than today. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
133. [x] [Z.6](pieces/304-Z.6-each-forms-measures.md) Each form's measures (S–M; no model): the lede's length, the first quote's attribution, "I" in a news story, the length, an outline card left empty; in the Lede & Kicker report. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
134. [x] [Z.7](pieces/305-Z.7-the-op-ed-a-reader-who-disagrees.md) The op-ed: a reader who disagrees (M; fake models): a model's three strongest objections, each with whether the piece answers it; the model's notes, never flags; for forms that argue. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
135. [x] [Z.8](pieces/306-Z.8-headlines-suggested-and-a-pitch.md) Headlines suggested, and a pitch (S–M; fake models): Suggest adds headlines under the writer's own; Pitch, a new document of the Article package, drafted in part. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
136. [x] [Z.9](pieces/307-Z.9-an-interview-brought-in.md) An interview brought in (M; no model; **stored: a new file beside a project, `<project>.interviews.json`**): a transcript attached to a source, read, and quotes picked from it; private, never sent or exported; carried by Save As, checkpoints and bring-in. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
137. [x] [Z.10](pieces/308-Z.10-house-style.md) House style (S–M; no model): one style check with a chooser, AP or Chicago, about fifteen mechanical rules each; off until chosen; not for a Novel. **Gate: part 2.**. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
138. [x] [Z.11](pieces/309-Z.11-the-kind-academic-writing.md) The kind: Academic writing (M; no model; **stored: a sixth kind**): its words (Section, Paper), checks, line for a model, sample, sweeps and baseline block; every hard-coded list of kinds; an older copy of the app proved to lose nothing. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
138b. [x] [Z.11b](pieces/317-Z.11b-source-reads-reference-and-a-papers-starting-set.md) "Source" reads "Reference", and a paper's starting set (S–M): the word on a named list of screens, for this kind only; a new paper offered its sections (Research paper, Literature review, Essay). Built 21 Dec (round Z-13); Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
139. [x] [Z.12](pieces/310-Z.12-references.md) References (M; no model; **stored: new optional keys on a source**): authors, year, title, journal, pages, DOI; `.bib` and `.ris` files brought in (twice adds nothing; what cannot be read is listed); a `.bib` file written out. Built 21 Dec (round Z-14); Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
140. [x] [Z.13](pieces/311-Z.13-citations-and-the-reference-list.md) Citations and the reference list (M; no model): Insert ▾ ▸ Citation…; a mark is today's link; APA 7, MLA 9, Chicago author-date and IEEE in the app's own code, each tested against written-out examples; one function writes marks and the list for an export. Built 21 Dec (round Z-15); Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
141. [x] [Z.14](pieces/312-Z.14-the-papers-package-and-its-export.md) The paper's package and its export (M; fake models): title, authors, abstract (drafted, then checked against the paper), keywords; Export Paper in Word, HTML and Markdown. Built 21 Dec (round Z-16); Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
142. [x] [Z.15](pieces/313-Z.15-a-section-drafted-from-its-notes-and-references-measured-then-on.md) A section drafted from its notes and references: measured, then on (M; **the box and Gemma 4, alone**): cites only what is in the cards; **Not in your references**, always; a draft never adds a source; invented citations counted before it is on. Built 21 Dec (round Z-17); measured; on for the server, off on this computer. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
143. [x] [Z.16](pieces/314-Z.16-checks-for-a-paper.md) Checks for a paper (S–M): a citation with no reference, a reference never cited, the abstract against the paper, "Claims too much"; a reviewer's objections. **Gate: part 3.** Built 21 Dec (round Z-18); Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
144. [x] [Z.17](pieces/315-Z.17-the-looks-in-the-preview.md) The looks in the Preview (S–M): Paper, from Export Paper's own code; the new entries proved to sit in the list, the line and the panel by themselves. Built 21 Dec (round Z-19); Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
145. [x] [Z.18](pieces/316-Z.18-sweep-for-phase-z.md) Sweep for phase Z (M, repeatable): each danger's test; a Novel untouched; from-before projects; an older copy of the app; nothing private anywhere; sizes, the search and counts; the documents. **Gate: part 4.** Built 21 Dec (round 279), the test round with PC.14, limited to what changed: first run 10,922 passed, 122 skipped, 78 failed (three the app's, mended); after the mends 4,305 passed, 2 skipped, the 2 failed mended (73 passed); the harness no problems in both themes; both real projects pass the safety check; speed against SP.16: 32 figures more than a fifth worse, the window and its memory unchanged (question Z.18 (d)). Then the full suite run 21 Dec (round 281): 11,275 passed, 122 skipped, none failed, 19 min 50 s; *As built* written. The `.bib` file mended in round 283 (question Z.18 (e)). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): its sweep file run for the first time; every test passed after the mends in its Outcome (one fault the app's: a character's type kept); full suite not run.

**Speed: phase SP** (asked for 18 Dec; decision 43; [speed.md](speed.md),
which every SP session reads whole). Planned from measurements, not
guesses: each piece names a wait that was timed and the figure it has
to reach. **On the main line, before the branch for phase E is made**
(or where the writer says); a session runs `git branch --show-current`,
writes the answer in its Outcome and never changes git state. In this
order, one piece a session; no piece runs a model; times are taken with
no tests, harness or model running.

146. [x] [SP.1](pieces/318-SP.1-the-measuring-script-and-todays-figures.md) The measuring script and today's figures (S–M): `scripts/measure_speed.py` on invented samples (small, large, ordinary sentences, a 20,000-word chapter, a hybrid), each step timed over five runs and counted; `speed_baseline.json`; changes nothing the app does. Built 18 Dec (round 227). Planning's figures corrected, and three of its causes; the figures below are SP.1's.
147. [x] [SP.2](pieces/319-SP.2-nothing-heavy-loaded-at-start.md) Nothing heavy loaded at start (S): the Studio's default backend found without asking every backend, so `torch` and `diffusers` are not loaded until wanted. **Target:** the window in 1,100 ms or less (from 1,817) and 260 MB or less (from 473). Built 18 Dec (round 228): **890 ms, 224 MB, none of the four loaded.**
148. [~] [SP.3](pieces/320-SP.3-the-results-file-read-once.md) The results file read once (M): `<project>.readiness.json` kept in memory until it changes, for readers only; its bytes and the moments it is written unchanged. **Target:** one parse at most for a chapter opened (from 6); Revise and Publish shown again in 30 ms or less (from 488, only 82 of it the file, and 92). Built 18 Dec (round 229): **a chapter opened reads it 0 times, Revise's check 11 times for 11 writes (75);** Publish 37 ms and Revise 463 miss 30, what is left being word counts and drawing (SP.1 (b), SP.3 (a)). *SP.7: Publish 22, met; Revise 78.*
149. [x] [SP.4](pieces/321-SP.4-no-pause-after-typing.md) No pause after typing (M): the look over the chapter when typing stops done once, on what changed, in short steps; the same flags. **Target:** the longest pause 50 ms or less (from 128); 300 ms or less of work in the six seconds after (291 today). Built 18 Dec (round 230): **32 ms, and 116 of work;** a key 3.1 ms (4.4).
150. [~] [SP.5](pieces/322-SP.5-a-chapter-opens-at-once.md) A chapter opens at once (M): the page shown first and the part in view checked first, the rest straight after; everything that reads the flags waits for the check. **Target:** 150 ms or less at 5,000 words (from 329), 100 ms or less at 600 (from 195). Built 18 Dec (round 231): **212 ms and 166, both missed;** 278 at 20,000 words (484). What is left is building the editor, about 105 at any length (SP.5 (a)).
151. [x] [SP.6](pieces/323-SP.6-the-searchs-index-built-after-the-window-answers.md) The search's index built after the window answers (M): a project opens without waiting for the index; whoever asks first waits for the whole of it; the search's score not lower. **Target:** the project put into the window in 120 ms or less (from 471). Built 19 Dec (round 233): **108 ms,** the longest pause while the index is built 28, the index ready a third of a second after; the score the same (0.802).
152. [~] [SP.7](pieces/324-SP.7-plot-shown-again-without-being-built-again.md) Plot shown again without being built again (S–M): the cards built when the plot changes, not on every showing. **Target:** 30 ms or less shown again (from 96), 150 ms or less the first time (from 182). Built 19 Dec (round 234): **107 ms the first time; 31 shown again, missed by 0.7.** Revise's scorecard and Publish's word count were done here too (SP.1 (b), SP.3 (a)): **Publish 22 ms, met; Revise 78 (465), missed;** a switch of subproject 255 (649).
153. [x] [SP.8](pieces/325-SP.8-sweep-for-phase-sp.md) Sweep for phase SP (M, repeatable): every figure again beside its baseline and target; each danger's test; nothing stored or shown differently; what was found and left. Built 19 Dec (round 235): **eleven of fourteen figures met; Revise shown again 83 ms (30), another chapter 207 (150) and 163 (100) missed.** The whole way through the large project 2.8 seconds (5.9), with 0.35 more for the index just after it opens. **Gate: the writer tries their own project.** Asked for again after phases E and Z. **Asked for again 22 Dec (SP.8c, round 306):** every figure with `--kept-full`, five runs, every sample, record `SP.8c`: no slower than SP.18b; **23 of 28 targets met**; missed: the project put into the window 124.2 (120), Revise shown again 36.4 (30; 50 for one check a visit met), Feedback the first time 80.4 (80), Revise's first check one pause over 50, the longest 59.9 (50). SP.18's four rises traced: the opening is PC.6's card marks (6.4) and code of phases PC and Z loaded at first use (about 7), the rest not pinned; the window shown rose with the window's parts from PC and Z; the flags at a chapter's start are the measuring (typed in chapter 2 since SP.17); the repeated words reviewed are one or two full collections, not a slowdown. No app or script code changed; no test run. Questions SP.8c (a) and (b).
154. [~] [SP.9](pieces/326-SP.9-the-feedback-tab-shown-without-a-wait.md) The Feedback tab shown without a wait (S–M): the wait first put down to the Companion tab; the list built once, kept while it says the same, its cards remembering their height. **Target:** 30 ms or less shown again (from 427, and a second pause of 385), 80 or less the first time in a chapter (from 333). Built 19 Dec (round 236): 12 ms again, no pause over 10 after; **the first time 80.2, missed by 0.2.**
155. [x] [SP.10](pieces/327-SP.10-what-is-left-of-the-other-waits.md) What is left of the other waits (M): shorter turns for work in the background, Revise's grid, one dictionary, Prose Profile counting only what it shows. Then one check a visit to Revise (SP.7 (a)) and the first search (SP.6 (a)). **Target:** no pause over 50 ms while Revise first checks a large book (20 or more today). Built but for those two steps 19 Dec (round 237): **no pause over 50 ms, the longest 46 (185); Prose Profile 128 ms the first time (2,477) and 89 after a change (386).** Those two 20 Dec (round 240): **the first search 22 ms (it was 911), after an edit 57 (it was 447).**
156. [x] [SP.12](pieces/329-SP.12-changing-projects-without-a-wait.md) Changing projects without a wait (M; asked for 19 Dec; needs E.13): changing from one project to another timed first, on a large invented one; the text stays in memory; each screen filled when it is first shown, or before that in quiet turns; a screen not yet filled is never saved from. **Target:** the window answers within 150 ms of choosing the project. Built 20 Dec (round 238): **112 ms** (172). Filling the screens was not the wait, so none is put off; the last project's chapter, which stayed open in Write, was, and pictures read while painting.

**Speed: work kept from one time to the next** (asked for 20 Dec;
decision 45; [speed.md](speed.md), *Work kept from one time to the
next*, which every session doing one of these reads twice). SP.13 can
be built at any time: it keeps nothing. SP.14 to SP.16 are built
after the copy the writer writes with from 21 Dec has been made. Each
touches stored data (the app's own folder, never a project's). Built
first, tested after (the writer, 20 Dec): its own tests of what is
stored and the `ALWAYS` files only; "not tested: due in the test
round", marked `[~]` until that round has run everything.

156b. [x] [SP.13](pieces/356-SP.13-the-store-for-kept-work-and-what-it-would-save.md) The store for kept work, and what it would save (M): what is worked out again from text that has not changed, timed step by step, on this Mac and held to its slow cores; `src/data/kept_work.py` and `src/utils/room.py`, with no user yet. Corrects the targets of the three below. Built 20 Dec (round 257); tested in the test round (round 263): the full suite 10,313 passed, 120 skipped, none failed, 17 min 43 s (the full suite had also run once before the writer's "built first, tested after": 10,236 passed, 120 skipped, none failed, 17 min). `room.py`, `kept_work.py`, `src/ui/main_turn.py`; the script's splits, `--slow` and the sizes. An unchanged chapter's marks cost 8.4 + 26 ms at 5,000 words and 157 at 20,000 (SP.14 over its floor); the index's words and names about 386 of 486 ms (SP.16 over its floor); Prose Profile's work after showing is 139 ms, under SP.15's floor. The store has no user yet.
156c. [~] [SP.14](pieces/357-SP.14-a-chapter-that-has-not-changed-keeps-its-marks.md) A chapter that has not changed keeps its marks (M): no paragraph checked when a chapter opens as it was left; only the changed ones when some changed; nothing kept is used when a rule changed. **Target:** from the page shown to the last paragraph drawn, 15 ms or less at 5,000 words (from 46) and 60 or less at 20,000 (from 297); the same marks, every one. Built 20 Dec (round 258); tested in the test round (round 263): the full suite 10,313 passed, 120 skipped, none failed, 17 min 43 s; the harness no problems in either theme; `[~]` only because the targets are missed. `src/utils/kept_marks.py`; only the whole chapter is kept (its marks depend on the whole chapter). A chapter opened as it was left checks no paragraph (0 calls, from 1,023 at 20,000 words); the last paragraph is drawn 180 ms after the page (306 before; target 60 missed), 25 at 5,000 words (target 15 missed); the first time 7% over at 5,000 words (a twentieth asked); the slow run not made.
156d. [ ] [SP.15](pieces/358-SP.15-a-chapters-figures-kept.md) A chapter's figures kept (S–M; PC.1 first if it is built): Prose Profile's figures for each part, readability and the Companion's look, by a hash of the text. **Target:** the work after Prose Profile is first shown in a run 80 ms or less (from 394).
156e. [~] [SP.16](pieces/359-SP.16-the-searchs-index-kept-between-runs.md) The search's index kept between runs (M; the writer said yes to SP.13 (b), 20 Dec): each passage's counts kept by a hash of its text, private items never; what a search finds the same. **Target:** the index ready 150 ms or less after a large project is on screen (from 472). Built 20 Dec (round 259); tested in the test round (round 263): the full suite 10,313 passed, 120 skipped, none failed, 17 min 43 s; the harness no problems in either theme; `[~]` only because the target is missed (by half a ms). `src/ai/retrieval/kept_index.py`; each passage's counts kept by its hash, in 16 files, private passages never. The index is ready 150.5 ms after a start (486 before; target 150), the names' pairs 8 ms (324); 10 of 903 passages still counted each time (0 asked); the search's score the same (0.802); no pause over 24 ms; the slow run not made. SP.8 can be asked for again.
156f. [~] [SP.17](pieces/360-SP.17-the-chapters-editor-built-ahead.md) The chapter's editor built ahead (M–L; asked for 20 Dec; decision 46; the first piece after the copy for 21 Dec is made, before SP.13: the writer, 20 Dec): the next editor made in quiet moments, empty and hidden, in short steps; taken, given its chapter and loaded when the writer chooses one; each editor still used for one chapter, once. **Target:** another chapter opened in 120 ms or less at 5,000 words (from 202) and 80 or less at 600 (from 163); no pause over 50 ms. Built 20 Dec (round 260); tested in the test round (round 263): the full suite 10,313 passed, 120 skipped, none failed, 17 min 43 s; the harness no problems in either theme (two of its tests and one of the readers' mended, the app right in each: brief 360); `[~]` only because the targets are missed. `src/ui/chapter_parts.py` (the editor's building in twelve steps) and `src/ui/spare_editor.py` (the next editor built a step a turn after a chapter has opened and a second has passed with no key; let go when the project, subproject, kind, theme or a setting it read changes, or when under half a GB is free; none under 4 GB). Another chapter opens in 121.0 ms at 5,000 words (212.5 before; target 120 missed by 1) and 87.8 at 600 (178.9; target 80 missed); no pause over 43 ms; a chapter chosen before the next is ready, and a switch of subproject, 3 to 8 ms slower (target no more: missed); about 10 MB more. The slow run not made.

**What the writer's yes of 18 Dec asks for** (the first part, 20 Dec; one
session, no model):

157. [x] [S.3](pieces/330-S.3-small-changes-the-writer-said-yes-to.md) Small changes the writer said yes to (S–M): "Show another way" under a reply, on a click only (`src/ui/another_way.py`); the two "Delete what was learned…" buttons named apart; the voice lines on in the Tests tab and the passage critique (119 tasks measured, none over its room; `fits_baseline.json` still empty); Export Audio's reformat for speech works, with the text read as written when it fails.
158. [x] [S.4](pieces/331-S.4-the-critiques-files-named-by-project.md) The critique's files named by project (S–M): `<project>.critique_history.json` and `<project>.critique_resume.json`; the folder's old files read where they are and never changed; an old run taken only where it is clear whose it is (`src/data/critique_files.py`). First written at the next critique.
159. [x] [S.5](pieces/332-S.5-remember-the-interview-and-what-was-read.md) Remember, the interview, and what was read (S): Remember and the interview's height were already mended by phase E (501 px, from 635); what the model read of a chapter is in the tension chart's tooltip.
160. [x] [S.6](pieces/333-S.6-words-and-marks-that-went-astray.md) Words and marks that went astray (S): A draft in a window of its own closes with its project, its words saved first; a folded stage keeps the chosen chapter's mark; the Timeline follows the acts; "Not counted yet" keeps its order; every look through a window's parts is `kind_words.kids` (E.11 (c)), held by a test.

**The second part** (20 Dec; one session; the prompts, then the model runs):

161. [x] [S.7](pieces/334-S.7-the-rephrase-window-on-a-small-model.md) The Rephrase window on a small model (S–M): A model of 4,096 tokens rephrases a passage, and the window says what it left out; a model with room is sent what it was sent, letter for letter. Never left out: the passage, the styles and tones chosen, your notes, your voice, the rules (`src/ai/rephrase_prompt.py`).
162. [x] [S.8](pieces/335-S.8-plots-preview-shows-what-is-sent.md) Plot's Preview shows what is sent (S): The Preview is the request itself, made by the lines that send it, for the model that will answer; a long talk's summary is made only on sending, and the Preview says so (`src/ai/plot_ask.py`).
163. [x] [S.9](pieces/336-S.9-the-studios-requests-in-the-sweep.md) The Studio's requests fitted and in the sweep (M): Every request of the Video Studio is fitted to the model and says what was left out; a long chapter is read whole or in parts, a long storyboard made in rounds; 12 of its requests are in the sweep, none over its room (`src/video_studio/studio_requests.py`).
164. [x] [S.10](pieces/337-S.10-the-critique-prompts-to-the-standard.md) The Critique tab's prompts to the standard (M): All eleven meet it (none did): in the prompt bank, the house rules once, the kind's own words (`src/ai/critique_prompts.py`, `prompt_standard.py`). What is asked is the same, and answers are read as before.
165. [x] [S.11](pieces/338-S.11-the-analyze-prompts-to-the-standard.md) The Analyze reports' prompts to the standard (S–M): Six of the seven and the promise check meet it (none did); Claims was put back without the house rules by S.14 (`src/ai/analysis_words.py`). S.11 (a), mended 20 Dec (round 261): the promise check keeps the last item of each list (`PromiseChecker._parse_check_result`); its test failed before and passes; tested in the test round (round 263): the full suite, 10,313 passed, none failed.
166. [x] [S.12](pieces/339-S.12-the-tests-tabs-prompts-to-the-standard.md) The Tests tab's prompts to the standard (M): Twelve of the seventeen, the emotional arc and the relationships meet it (none did); Who knows what, Wants and subtext, Emotion, Hook and opening and Setups and payoffs were put back without the house rules by S.14 (`src/ai/tests_words.py`).
167. [x] [S.13](pieces/340-S.13-the-judges-prompts-to-the-standard.md) The judges' prompts to the standard (S–M): All eleven meet it (none did): the flag judges, the repetition and readiness judges, story check, the overly-descriptive check, the passage critique. **54 of 119 tasks meet the standard now (11 before);** the 65 left are in S.14's Outcome, with the Studio's 12.
168. [x] [S.14](pieces/341-S.14-the-model-runs.md) The model runs, and the two answers (M): The changed prompts measured on the box and on Gemma 4 (`scripts/measure_standard.py`): six that did worse went back to their old words (Claims, Who knows what, Wants and subtext, Emotion, Hook and opening, Setups and payoffs); the rest no worse. The box's chat explored at the app's lengths, 620 replies: the offline gate passed (+0.043 [+0.010, +0.086]), the policy refitted, still in shadow. X.13's short chat and X.13b's interview no worse on Gemma 4. And the two answers of 20 Dec (round 253): S.4 (a) as built, with a test; S.6 (a), the Timeline's "In an act you have taken out". S.14 (c), done 20 Dec (round 262): the settings learner's long test runs 20,000 updates (24.1 s alone, from 120.2; 24.2 s in the test round's full suite, round 263, none failed).

**What the writer's yes of 21 Dec asks for** (planned 21 Dec, from
questions Z.18 (d), Z.18 (a) and PC.11b (a), answered "ill take the
recommendations"; in this order, one piece a session; built first,
tested after: "not tested: due in the next test round", `[~]` until
then):

169. [~] [SP.18](pieces/362-SP.18-the-three-slowdowns-found-in-the-test-round.md) The three slowdowns found in the test round (S–M; no model; read speed.md whole): the search's first index, the style flags at a start and Prose Profile after a start measured again with `--kept-full` against SP.16 (the round's comparison was made without it, and planning found the first two match the record made before anything was kept); the cause of each named; one mend, one Scanner for a run of Prose Profile in place of one a part. A cause found in the index or the flags becomes SP.18b or SP.18c. **Target:** back to SP.16's figures within a fifth. — built 21 Dec (round 282): measured again with `--kept-full`; the index and the flags at a start were the measuring (228.0 ms, 10 counted; 0 flags), the five seconds after a chapter opens are SP.17's editor built ahead (198.5 → 51.7 ms with it off), Prose Profile after a start is PC.1 reading all 200,000 words (294.0 ms, no slower a word); the one Scanner a run measured at 5.5 ms of 975 and not built; `--compare` now says whether both records were made with `--kept-full`. `[~]`: Prose Profile's target missed (SP.18b). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
169b. [~] [SP.18b](pieces/365-SP.18b-prose-profile-counts-only-what-it-shows.md) Prose Profile counts only what it shows (S; no model; question SP.18 (b)): more than half of each part's measuring is writing statistics never shown (a run 975.8 → 432.7 ms with them left out, every figure the same). — built 22 Dec (round 301): `writing_stats.analyze(text, only=…)` and `FewStats` (a statistic left out is worked out when read, never a default); `CheckContext.stats()` counts only what Prose Profile shows for a context made for its few style kinds. Measured with `--kept-full`, five runs: Prose Profile after a start, large, 290.2 → **154.1 ms (target 167: met)**; the whole large project 1,077.7 → 539.4 ms; every figure and count of every part and whole the same (a test, on every sample). **Not tested: due in the next test round** (the `ALWAYS` files and `tests/test_waits_left.py`: 119 passed). SP.15 recommended left unbuilt (question SP.18b (a)).
169c. [x] [SP.19](pieces/380-SP.19-opening-a-large-project-back-under-120-ms.md) Opening a large project back under 120 ms (S; no model; question SP.8c (a)) — built 22 Dec (round 308): on Plot, PC.6's mark for a point of change asks for the changes file once a drawing, not once a card (`change_points_ui.Drawing`); the Companion with no chapter open (Feedback ▸ Whole book) is built the first time its page shows, not as every project opens (`panel_away._BookWhenShown`). **The large project put into the window 124.9 → 102.4 ms (target 120: met)**, small 62.0 → 51.6; nothing shown or stored differently. Feedback the first time in a chapter 82.5 (80) still missed, as before. Python's own full collection now falls in the first chapter's opening (+10.9 there; the two steps together 10.8 less). Two new tests (81 passed with the `ALWAYS` files). **Tested in round 310 (the test round: the picker's choice, 7,194 passed, 4 skipped, none failed; the harness and the safety check clean).**
169d. [x] [SP.20](pieces/381-SP.20-the-spelling-setting-worked-out-once-a-check.md) The spelling setting worked out once a check (S; no model; question SP.8c (b)) — built 22 Dec (round 309): the British-spelling setting (`spelling_auto.mode`) is worked out once for each check of the flags (a paragraph, the first screenful, a turn of 8 ms: `spelling_auto.one_check`), not looked up on disk for every unknown word; a change in Settings, the Critique's choice, another project or a write of the results file is still seen at once. The flags of 60 keys typed, small, 78.0 → 73.2 ms, of 200 keys 262.6 → 252.2; the large sample unchanged. **SP.17's target for another chapter at 600 words still missed: 90.4 ms (80; 85.8 before, within the spread):** the opening asks the setting only 17 times. Nothing marked or stored differently. Three new tests (79 passed with the `ALWAYS` files). **Tested in round 310 (the test round: the picker's choice, 7,194 passed, 4 skipped, none failed; the harness and the safety check clean); [~] only because the target is missed.** The writer, 23 Dec: "the tests are close enough to be accurate and say they are roughly what is expected": the near misses (90.4 of 80, Feedback 82 of 80, Revise shown again 32 to 37 of 30) are accepted as they are; `[x]`.
170. [x] [Z.19](pieces/363-Z.19-house-rules-for-suggest-headlines-pitch-and-the-abstract.md) House rules for Suggest headlines, Pitch and the paper's abstract (S–M; **the box and Gemma 4, alone, on invented text**): `rules_package` split in three; a small measure for each built in `measure_standard.py`; each switch on only where neither model's answers fall; nothing added to `fits_baseline.json`. (Not Z.10's AP or Chicago house style, which no request is given.) — built 21 Dec (round 284): measured off and on (`measure_standard.py --parts package`, eight invented articles and two invented papers; the box's `fast` seven rounds, Gemma 4 two): **Suggest headlines and Pitch carry the house rules now** (no fall on either model); **the abstract's stay off** (inside the noise, but lower on both models, and with them the box worked out a figure the paper does not state in 4 abstracts of 14: question Z.19 (a)). The standard 57 of 135 (55); nothing added to `fits_baseline.json`; the private value planted in no request. Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
171. [~] [PC.11c](pieces/364-PC.11c-enhance-prompt-with-the-local-model-stays-on-this-computer.md) "Enhance prompt" with the local model stays on this computer (S; no model run): Local SLM built as a model on this computer (the Local Model row's when downloaded, else AI Settings' local model), never Hugging Face's online service; never downloaded by this; none under 8 GB; let go after each picture. Until it is built, leave "Use LLM to enhance image prompts" unticked if it matters. — built 21 Dec (round 285), the recommended way to (a) to (c): `src/ai/prompt_model.py` (`local`, `choose`, `room_words`, `let_go`), one call line in `_get_prompt_llm`, the enhance let go after; Local SLM's tooltip says it is on this computer. 13 new tests in `test_picture_sends.py` with a fake network, 10 failing before. `[~]`: not tested: due in the next test round.

**The remaining prompts** (planned 21 Dec, round 286: the requests S.14
left short of the standard, the Studio's 12 and the world check of PC.13
(a); 70 tasks in eight groups, then the model runs. Each group's changes
reach a model only through its switches in `prompt_mends`, left off until
S.23 measures them. One piece a session; built first, tested after: "not
tested: due in the next test round", `[~]` until then. The batch's rules are
in S.15's brief. The eight already measured worse with the house rules stay
as they are: question S.15 (a)):

172. [x] [S.15](pieces/366-S.15-drafting-says-the-kinds-words.md) Drafting says the kind's words (S–M; 6 tasks): drafting's own lines (the brief's voice line, the ideas' kinds, the payoff question, the told plan) in the kind's words, behind `kind_drafting`, off; a Novel byte for byte. — built 21 Dec (round 286): `prompt_standard.words(…, switch=)`, call lines in `draft_brief`, `draft_ideas`, `draft_gaps`, `plan_told`; two of the sweep's findings were the writer's words (the agreed payoff, the plan's label), mended in the measure, so draft: beat meets the standard (58 of 135). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
173. [x] [S.16](pieces/367-S.16-the-chats-and-the-plots-talk-to-the-standard.md) The chats, the Plot tab's talk and the older long-form writer (M–L; 11 tasks): the app's own lines and the tools' notes in the kind's words behind `kind_chats`, the house rules on the research brief, the Plot tab, the planner and the running synopsis behind `rules_chats`, both off; a Novel byte for byte. — built 21 Dec (round 287): `src/ai/chat_kind.py` (new); call lines in `main_window`, `manuscript_editor`, `chapter_planner_widget` (the planner's instructions moved to the bank word for word), `plot_ask`, `research_agent`, `lf_fit`, `long_form_writer_agent`; the writer's questions, the genre's name and the search's categories mended in the measure. With both switches on all eleven meet the standard (69 of 135; 58 off). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
174. [x] [S.17](pieces/368-S.17-the-book-check-and-the-editors-readings-to-the-standard.md) The book check's and the editor's readings (M; 11 tasks): each reading's system prompt in the bank (registered where it is written) with the house rules once behind `rules_readings` ("lines" where the app parses the answer, else "critique"), the app's own lines in the kind's words behind `kind_readings`, both off; a Novel byte for byte. — built 21 Dec (round 288): `src/ai/reading_kind.py` (new); call lines in `chapter_digest`, `editorial_letter`, `readiness_checks/editor`, `threads_fit`, `callbacks`, `promises_fit`, `readiness_checks/opening`, `companion` (the reader's system registered), `reader_eye`, `scene_tension`, `series_recap`, `story_so_far`, `scene_brief`, `continuity_analysis`; every parser untouched; a kept digest is found by its text's hash and version, not the prompt, so none is made again (question S.17 (a)). With both switches on all eleven meet the standard (69 of 135; 58 off). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
175. [x] [S.18](pieces/369-S.18-the-character-voice-and-proofreading-prompts-to-the-standard.md) Characters, voice and proofreading (S–M; 6 tasks): the character arc, the personality snapshot, the interview, voice naming, the voice reading and proofreading from the bank with the house rules once, the snapshot's and proofreading's formats after the text, behind `rules_people`; the arc's and the snapshot's own lines in the kind's words behind `kind_people`; both off; a Novel byte for byte. — built 21 Dec (round 289): `src/ai/people_kind.py` (new); call lines in `character_analysis`, `personality_assessor` (its prompt moved to `SYSTEM` word for word), `character_fit` (the format as a part never cut), `character_interview` (the chat's rules less three that speak against answering in character: question S.18 (a)), `voice_naming`, `voice_profile`, `proofread` (it answers in lines, not the corrected text, so its format goes last: question S.18 (b)); nothing stored is made again. With both switches on all six meet the standard (64 of 135; 58 off). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
176. [x] [S.19](pieces/370-S.19-the-companion-and-the-submission-package-to-the-standard.md) The companion and the submission package (M; 7 tasks): the companion's reader pass, judge notes, three fixes and fix options from the bank with the house rules once ("lines"; the judge's with "your judgement is a note") behind `rules_companion`, the package's synopsis, query and blurb the same behind `rules_package_book`, the app's own lines of both in the kind's words ("THE SHOW: … a literary fiction podcast of 30 episodes") behind `kind_companion`; all off; a Novel byte for byte. — built 21 Dec (round 290): `src/ai/companion_kind.py` (new); call lines in `companion` (the judge's and the three fixes' systems registered) and `submission_package` (its system registered; the screen's template and exports untouched); the genre in lower case mended in the measure. With the three switches on all seven meet the standard (65 of 135; 58 off). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
177. [x] [S.20](pieces/371-S.20-the-world-the-cards-and-the-world-check-as-of-the-part.md) The world, the cards and the chat's helpers (8 tasks); the world check told the world as of the part, PC.13 (a) (M): canon fill, the world check, the character profile, Strengthen a field, story memory's decisions, Compact, the older search's summary and the export's summary from the bank with the house rules once ("lines" but the search summary's) and the two field prompts' formats after the evidence behind `rules_world`, their own lines in the kind's words ("a writer", "season", "episode") behind `kind_world`; the world check of one part given each element's "As of …" lines in the element's own room, private values out, behind `world_check_as_of` and `world_as_of_context.ON["world_check"]`; all off; a Novel byte for byte. — built 21 Dec (round 291): `src/ai/world_kind.py` and `src/ai/world_check_as_of.py` (new); call lines in the eight modules, `canon_add_dialog` and `chat_sessions_ui`; a `world_check` case in `scripts/measure_world_as_of.py` for S.23. With the two switches of part 1 on all eight meet the standard (66 of 135; 58 off). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
178. [x] [S.21](pieces/372-S.21-rewording-and-speech-to-the-standard.md) Rewording, word suggestions and speech (M; 9 tasks): the Rephrase window, its who-speaks requests and chat turn, passage pick, word suggestions, world words, adaptation, Read Aloud's and the audio export's speech passes from the bank with the house rules once (the rewrite set for the window, its chat turn and adaptation; "lines" for the rest, speech among them) and speech's format after the text, a line of the prompt given back never read aloud, behind `rules_rewording`; passage pick's and word suggestions' own lines in the kind's words behind `kind_rewording`; both off; a Novel byte for byte. — built 21 Dec (round 292): `src/ai/rewording_kind.py` (new); call lines in the nine's modules (two in `rephrasing_agent.py`), `speech_pieces.enhance` takes the format after the text. With both on all nine meet the standard (67 of 135; 58 off). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
179. [x] [S.22](pieces/373-S.22-the-studios-requests-to-the-standard.md) The Studio's 12 requests (M): the two fills, the rewrite, the actions, the enriched action, the two refined prompts, find the passage, its summary, the card's chat, the slide assistant and the export tip from the bank with the house rules once ("lines" for what the Studio reads or keeps; the chat's, less two and without the genre part, for the card's chat and the slide assistant; every task's for the tip) behind `rules_studio`; their own lines in the kind's words ("Given an episode", "Episode title:", "Episode intent:", the found "Episode Planning — …", "a narrated-video and audio tool") behind `kind_studio`; both off; a Novel byte for byte; no Studio model, file or setting touched. — built 21 Dec (round 293): `src/ai/studio_kind.py` (new); the prompts registered where they are written (`ai_director`, `chapter_text_picker`, `conversation_panel`, `slide_agent`), the export tip moved from `slide_editor_dialog` (one call line). With both on all twelve meet the standard (70 of 135; 58 off). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
180. [x] [S.23](pieces/374-S.23-the-model-runs-for-the-last-batch.md) The model runs for the last batch (L; **the box and Gemma 4, alone, on invented text**; after the test round of S.15 to S.22): each switch measured off and on, kept only where neither model's answers fall; split at a group's end (S.23b). — measured 21 Dec (round 295), five groups of eight: a case for every group in `scripts/measure_standard.py` (`--parts drafting`, `readings`, `people`, `companion`, `world`, …: the sweep's own builders sending to the model; the replies read, less what they state that no request held) and `measure_world_as_of.py --uses world_check`. **On:** `kind_drafting`, `kind_readings`, `kind_world`, `rules_world`, `world_check_as_of` (with `world_as_of_context.ON["world_check"]`; right verdicts of 4: the box 0 → 2, Gemma 0 → 4), `rules_companion`, `rules_package_book`. **Kept off** (lower in most rounds on one model): `rules_readings`, `rules_people`, `kind_people`, `kind_companion` (questions S.23 (a) to (e)). The standard 72 of 135 (58); nothing added to `fits_baseline.json`. The chats, rewording and the Studio were S.23b's (done). Tested 22 Dec (round 297, the test round for rounds 295 and 296, limited to what changed): every test passed after the mends in brief 375's Outcome (two Task Routing rows of the app's mended); full suite not run.
181. [x] [S.23b](pieces/375-S.23b-the-model-runs-for-the-chats-rewording-and-the-studio.md) The model runs for the chats, rewording and the Studio (L; **the box and Gemma 4, alone, on invented text**): `kind_chats`, `rules_chats`, `kind_rewording`, `rules_rewording`, `kind_studio`, `rules_studio` measured as S.23 measured the rest; if the writer says yes to S.23 (e), the four kept off measured again with the mended count. — measured 21 and 22 Dec (round 296): the measure mended first (a single plain English word with a capital is not counted as made up, S.23 (e) the recommended way; the Studio's replies read by its own parser; two sweep builders mended); the three groups and the four S.23 kept off, measured again. **On:** `kind_chats`, `rules_chats`, `kind_rewording`, `rules_rewording`, `kind_studio`, `rules_studio`, `rules_readings`, `rules_people`, `kind_people`. **Kept off:** `kind_companion` (Gemma lower in three rounds of five, question S.23b (a)). The standard 121 of 135 (72); nothing added to `fits_baseline.json`. Tested 22 Dec (round 297, the test round for rounds 295 and 296, limited to what changed): every test passed after the mends in brief 375's Outcome (two Task Routing rows of the app's mended); full suite not run.
182. [x] [S.24](pieces/376-S.24-told-of-a-windows-going-through-a-method.md) Told of a window's going through a method, never a loose function (S; needs round 294's mend of `background.py`): the seven places seen with round 294's shape looked at; nothing on screen or stored changes. — built 22 Dec (round 299): eight places really had it and are mended with a method or `kept()` (World's As of, Listen, the window beside, a draft in its own window, the relationships page following its runner, and the three notices, which ended the process in a test before the mend); three only looked like it (`answer_scores_ui`, `kept.let_go`, `model_pages`: each part is held by its module until it has gone). A guard in `tests/test_kept.py` and a test in `tests/test_store_notice.py`. **Not tested: due in the next test round** (compiled and imported; the `ALWAYS` files and its own tests: 80 passed). Question S.24 (a). Tested 22 Dec in round 305 (the test round: 10,951 passed, 125 skipped, 1 failed, a test's, mended).
183. [x] [S.24b](pieces/377-S.24b-a-windows-keeper-looks-first-that-it-is-whole.md) A window's keeper looks first that it is whole (S; question S.24 (a), the recommended way): an event filter thrown away by Python with its window, emptied while Qt still sent it the window's Hide event, ended the process (`'_GeometryKeeper' object has no attribute 'window'`); nothing on screen or stored changes, a window's size and place saved and brought back as before. — built 22 Dec (round 300): `ui_kit.filter_parts` (new: a filter's parts, or None, letting go when emptied), used by `ui_kit._GeometryKeeper`, `ui_kit._StackWhenNarrow` and `page_sheet.Column`, each shown to end the process in a separate-process test before the mend (`tests/test_ui_kit.py::test_a_window_thrown_away_in_a_ring_does_not_end_the_app`, in Nocturne; and `test_an_emptied_keeper_does_nothing_and_lets_go`); every `eventFilter` in `src/` read: four more of the shape not shown and left (question S.24b (a)), given the same look first in round 305 at the writer's yes, 22 safe. **Not tested: due in the next test round** (compiled and imported; the `ALWAYS` files and `tests/test_ui_kit.py`: 74 passed). Tested 22 Dec in round 305 (the test round: 10,951 passed, 125 skipped, 1 failed, a test's, mended).
184. [x] [PC.11d](pieces/378-PC.11d-a-local-model-on-disk-is-loaded-offline.md) A local model whose files are all here is loaded offline (S; question PC.11c (d), the recommended way; no model run): `transformers`, `diffusers`, `mlx_lm` and `mlx_vlm` no longer ask Hugging Face whether a model's files are current when every file is already on this computer; a model not all here loads exactly as before; nothing on screen, stored or set changes. — built 22 Dec (round 302): `src/ai/offline_load.py` (new: `where`, `pretrained`, `mlx`), `local_files_only=True` or the snapshot's folder for that load only, no environment variable set; call lines in `mlx_utils._load_with_fallback`, `llm_client`, `model_cache`, `rephrasing_agent`, `image_generation_agent` and the Studio's `flux_schnell`, `sdxl`, `flux2`. Left out: the MFLUX program and the Chatterbox voice (question PC.11d (a)). 26 tests in `tests/test_offline_load.py`. **Not tested: due in the next test round** (compiled and imported; the `ALWAYS` files, its own tests and the four that fake these loaders: 201 passed). Tested 22 Dec in round 305 (the test round: 10,951 passed, 125 skipped, 1 failed, a test's, mended).
185. [x] [PC.11e](pieces/379-PC.11e-the-picture-generator-reads-settings-again-after-a-save.md) The picture generator reads Settings again after a save (S; question PC.11c (e), the recommended way; no model run): the kept picture generator read Settings ▸ Image Generation once, so a changed Provider or Local Model waited for a restart; now it is used from the next picture; nothing on screen, stored or set changes. — built 22 Dec (round 303): `settings_saved()` (new) in `src/ai/image_generation_agent.py` drops the kept generator when the saved values differ from its own; one call line in `SettingsDialog._save_genai_settings`; a picture being made keeps its own generator and its prompt model is let go after its enhance as PC.11c does. 7 tests in `tests/test_image_settings_read_again.py`. **Not tested: due in the next test round** (compiled and imported; the `ALWAYS` files, its own tests and `test_picture_sends.py`: 81 passed). Tested 22 Dec in round 305 (the test round: 10,951 passed, 125 skipped, 1 failed, a test's, mended).
186. [x] [S.25](pieces/382-S.25-quitting-from-the-tray-asks-once.md) Quitting from the tray asks once (S; the fault S.6 left, mended at the writer's word of 23 Dec): the tray's Exit asked Save, Discard or Cancel and then Qt's quit closed the window, whose close asked again; with the window hidden to the tray the window's close never ran. Nothing on screen or stored changes; no way to quit removed. — built 23 Dec (round 311): `leaving.quit_app` (new) closes the window first, shown or hidden, so its close asks once and does all a close does, and the app quits only when it closed; `MainWindow._quit_application` a call line. `tests/test_leaving.py::test_the_trays_exit_asks_once_and_quits_only_when_kept` (8 cases; 4 failed with the old code put back). Compiled and imported; the `ALWAYS` files, `test_leaving.py` and `test_changing_projects.py`: 129 passed. Tested in round 313: the picker’s choice 3,195 passed, 3 skipped, none failed; full suite not run (325 files left for a full run). Question S.25 (a).
187. [x] [S.25b](pieces/383-S.25b-a-quit-from-outside-the-app-asks-once.md) A quit from outside the app asks once (S; question S.25 (a), built at the writer's word of 23 Dec): the Dock's Quit on a Mac, a logout or a shutdown closed only the windows shown, so with the window hidden to the tray the app quit without asking about saving and without the window's close. Nothing on screen or stored changes; no way to quit removed. — built 23 Dec (round 312): `src/ui/outside_quit.py` (new, `OutsideQuit`: an application event filter for `QEvent.Quit` and `commitDataRequest`, the window's child, let go when the window goes); in `leaving.py` `ask_on_outside_quit`, `on_outside_quit` (the hidden window closed first; the quit refused if it stayed), `on_session_end` (Windows and Linux: asked while the session manager allows, `cancel()` if the window stayed), `_closed`; one call line in `MainWindow.__init__`. A window shown is still asked once, by Qt's own close. 18 new cases in `tests/test_leaving.py`; 11 failed with the call line taken out. Not covered: a shutdown that does not let the app ask, a forced end. Compiled and imported; the `ALWAYS` files, `test_leaving.py` and `test_changing_projects.py`: 147 passed. Tested in round 313: the picker’s choice 3,195 passed, 3 skipped, none failed; full suite not run (325 files left for a full run).
188. [x] [S.26](pieces/384-S.26-the-write-lines-tools-spaced-for-the-window.md) The Write line's tools spaced for the window (S; the writer's word of 23 Dec: the tools above the page crowded together): the gaps were a fixed 2 px between Home's tools and 3 px on the line at every size. Only spacing changes; nothing removed, moved, renamed or added; nothing stored. — built 23 Dec (round 314): in `src/ui/write_line.py` `gaps` (the gap grows with the line's width and the body text, 4 px at least, 6 px at a middling window, 10 to 11 px on a large screen), `divider_width` (a group's divider as wide as a gap), `Line._space`; `Line.fit` decides the fold at the least gap, then uses the widest gap that fits, so nothing goes into More ▾ sooner. Measured gaps: 5 px at 1024 × 600, 6 to 7 at 1440 × 900, 10 to 11 at 2560 × 1440 (2 to 3 before at each). Three new tests in `tests/test_write_line.py`. Compiled and imported; `test_write_line.py` and the `ALWAYS` files: 84 passed; the harness for Write at four sizes, both themes: no problems; `layout_capabilities.py --check` passed. Tested 24 Dec, in rounds 14 and 20 of pass 5 (the second the full suite).
189. [x] [S.26b](pieces/385-S.26b-the-size-box-with-room-on-its-right.md) The size box with room on its right (S; the writer's word of 23 Dec after S.26: "the font size picker needs better spacing on the right"): the box's arrows were drawn flush against its right edge. Only the size box changes; nothing removed, moved or added; nothing stored. — built 23 Dec (round 315): `src/ui/size_box.py` (new): `SizeBox`, its own sheet with the arrows 3 px inside the right edge and 4 px after the number, drawn from `assets/ui/arrow-down.svg` and a new `arrow-up.svg`; as wide as "72" needs (50 px Light, 54 Nocturne; 56 before). Other number boxes unchanged. One new test in `tests/test_write_line.py` (both themes, at 1024 × 600 and at 150%). Compiled and imported; `test_write_line.py` and the `ALWAYS` files: 88 passed; the harness for Write at four sizes, both themes: no problems; `layout_capabilities.py --check` passed. Tested 24 Dec, in rounds 14 and 20 of pass 5 (the second the full suite).
190. [x] [S.27](pieces/386-S.27-the-panel-opens-at-a-fifth-of-the-window.md) The side panel opens at a fifth of the window (S; the writer's word of 23 Dec: "lets start with 20% of the screen on the right. the placement is perfect"): the panel opened at 40 % of Write every time it was shown, a drag lost each time. Placement unchanged; nothing stored. — built 23 Dec (round 316): `src/ui/panel_width.py` (new): the panel opens at 20 % of the window's width, never under its 300 px minimum (300 px at 1024 and 1440 wide, 384 at 1920, 512 at 2560; 408, 574, 766 and 1022 before); a width the writer drags is kept for the session, and showing a tab while it is open no longer resets it. Call lines in `ChapterEditor._show_right_panel` and `_on_splitter_moved`, and `panel_away.give_back`. New `tests/test_panel_width.py`. Compiled and imported; it, three panel test files and the `ALWAYS` files: 143 passed; the harness for `chat_panel` and `planner` at four sizes, both themes: no problems; `layout_capabilities.py --check` passed. Tested 24 Dec, in rounds 14 and 20 of pass 5 (the second the full suite).
191. [x] [S.27b](pieces/387-S.27b-the-panel-keeps-its-width-from-chapter-to-chapter.md) The side panel keeps its width from chapter to chapter (S; the writer's word of 23 Dec: "hitting next or previous causes the chat to enlarge"). Nothing stored. — built 23 Dec (round 317), on `main`: the next chapter's editor was given the panel's width before it was laid out, and its splitter then shared the room in proportion (384 px became 1,002 at 1920 wide; a dragged 600 became 1,285). `panel_width.frame` (new) gives a resize to the page, the panel keeping its px; one call line in `chapter_parts._frame`. New test in `tests/test_panel_width.py` (Next, Prev, another chapter, another project), failed before. It, five chapter and panel test files and the `ALWAYS` files: 222 passed. Tested 24 Dec, in rounds 14 and 20 of pass 5 (the second the full suite).

A phase starts when the writer has passed the one before (the gates are
in [checklist.md](checklist.md), section 2). N.13 is last.

**Pieces that add to a model's work** (G.12, G.14, G.16, G.18, G.7, G.11)
are built and tested with a fake model; the writer tries them in the app
with their own model afterwards. None needs the remote server.

**After these, only the work that needs the real server is left:** [8.1b](pieces/64-8.1b-job-queue-build.md),
[P.7](pieces/37-P.7-reader-s-eye-for-the-whole-book.md),
[8.3](pieces/66-8.3-server-prompts.md),
[C.10](pieces/122-C.10-relationships-across-the-book.md) (relationships
across the book, after 8.1b and 8.3; the writer: "the remote server is
fine for analyzing a relationship"),
[L.5](pieces/135-L.5-read-once-used-by-all.md) (read once on the server,
used by every tier; after 8.1b), and the try of V.6 and L.1 to L.3
against the writer's own server. The order when the box is on: the try,
8.1b, 8.3, L.5, P.7, C.10 ([larger_models.md](larger_models.md)).

**Left with the writer, blocking nothing:** trying what is built
(checklist section 1), the model tries in the app (8.2, 9.3's model tier,
V.3's names, "Draft in my voice"), and the commits (the commit lines at
the end of section 1; a commit before G.1 is finished would make any
later mistake easier to take back).

## Tracker

Work top to bottom within a group. A piece's file lists what it depends on.

**Foundations, in order**
- [x] [0.1](pieces/01-0.1-confirm-the-inventory.md) Confirm the inventory (S, no code)
- [x] [0.2](pieces/02-0.2-map-the-screens-count-the-clutter-decide-what-me.md) Map the screens, count the clutter, decide what merges (S, no code)
- [x] [0.3](pieces/03-0.3-safety-net-for-your-two-projects.md) Safety net for your two projects (S) — check built, both projects pass; screen check built 25 Nov (your run on both projects to follow)
- [x] [0.4](pieces/03b-0.4-harden-saving.md) Harden saving (M, before any piece that stores data)
- [x] [0.5](pieces/03c-0.5-crash-log-and-safe-clicks.md) Crash log and safe clicks (S, added 24 Nov) — built; the scorecard crash is gone (you confirmed 2 Dec)
- [x] [U.1](pieces/04-U.1-shared-interface-parts.md) Shared interface parts (M)
- [x] [U.2](pieces/05-U.2-screenshot-and-clutter-count-harness.md) Screenshot and clutter-count harness (S)
- [x] [R.1](pieces/06-R.1-one-list-of-model-providers.md) One list of model providers (S)
- [x] [R.2](pieces/07-R.2-one-way-to-run-background-work.md) One way to run background work (M)
- [x] [R.3](pieces/08-R.3-move-the-checkers-out-of-the-editor-file.md) Move the checkers out of the editor file (M)
- [x] [Q.1](pieces/09-Q.1-benchmark-set.md) Benchmark set (M)
- [x] [Q.2](pieces/10-Q.2-scoring-the-checks.md) Scoring the checks (M)
- [x] [R.4](pieces/11-R.4-one-style-analyser-not-two.md) One style analyser, not two (M)

**The path, in order**
- [x] [1.1](pieces/12-1.1-publishing-goal.md) Publishing goal (S)
- [x] [1.2a](pieces/13-1.2a-readiness-engine-design.md) Readiness engine: design (S, design, no code)
- [x] [R.6](pieces/13b-R.6-one-function-for-the-editors-flags.md) One function for the editor's flags (S, added in 1.2a)
- [x] [1.2b](pieces/14-1.2b-readiness-engine-build-with-its-first-two-checks.md) Readiness engine: build, with its first two checks (M)
- [x] [2.1](pieces/15-2.1-scorecard-screen.md) Scorecard screen (M)
- [x] [1.3](pieces/16-1.3-line-checks.md) Line checks (S)
- [x] [1.4](pieces/17-1.4-copyedit-checks.md) Copyedit checks (S)
- [x] [1.5](pieces/18-1.5-structure-checks.md) Structure checks (M)
- [x] [1.6](pieces/19-1.6-scene-checks.md) Scene checks (M)
- [x] [1.7](pieces/20-1.7-model-judging-for-the-checks.md) Model judging for the checks (M)
- [x] [1.8](pieces/21-1.8-opening-pages.md) Opening pages (S)
- [x] [R.5](pieces/22-R.5-take-the-revision-wiring-out-of-the-main-window.md) Take the revision wiring out of the main window (M)
- [x] [R.7](pieces/22b-R.7-one-state-file-per-project.md) One state file per project, not per folder (S, added 24 Nov) — built, for review
- [x] [2.2](pieces/23-2.2-from-a-cell-to-the-fix.md) From a cell to the fix (S)
- [x] [2.3](pieces/24-2.3-check-the-book-in-the-background.md) Check the book in the background (M)
- [x] [2.4](pieces/25-2.4-progress-over-time.md) Progress over time (S)
- [x] [2.5](pieces/25b-2.5-critique-beside-write.md) Critique beside Write: links and its own window (S, added 24 Nov) — built, for review
- [x] [3.1](pieces/26-3.1-chapter-stages.md) Chapter stages (S) — built, for review
- [x] [3.2](pieces/27-3.2-the-next-fix-queue.md) The next-fix queue (M) — built, on trial
- [x] [3.3](pieces/28-3.3-skip-and-not-a-problem.md) Skip and Not a problem (M) — built, for review
- [x] [3.4](pieces/29-3.4-accept-all-like-this.md) Accept all like this (S) — changed after review: a "Fix all N" tick box, for every kind of flag

**Parity with ProWritingAid (after the foundations; alongside the path)**
- [x] [P.5](pieces/30-P.5-fix-or-hide-the-worst-checks.md) Fix or hide the worst checks (M, repeatable) — built 27 Nov, round 22, for review: Spelling reads the book's own spelling (new projects; existing ones offered once), the model's comma and already-there punctuation dropped, the measurement uses LanguageTool; nothing hidden; a model rerun to confirm
- [x] [P.2a](pieces/31-P.2a-missing-reports-transitions-pronouns-alliteratio.md) Missing reports: transitions, pronouns, alliteration, acronyms (M) — built, for review; all four off until ticked
- [x] [P.2b](pieces/32-P.2b-missing-reports-homonyms-sensory-detail-sentence.md) Missing reports: homonyms, sensory detail, sentence structure, diction (M) — built, for review; off in existing projects, Homonyms ticked for new ones
- [x] [P.3](pieces/33-P.3-every-measure-compared-with-the-genre.md) Every measure compared with the genre (M) — built, for review; figures need `scripts/genre_baseline.py` run once, and a genre needs five downloaded books
- [x] [P.4](pieces/34-P.4-deeper-proofreading-with-a-model.md) Deeper proofreading with a model (M)
- [x] [P.6](pieces/35-P.6-languagetool-in-full-with-its-larger-data-as-a-d.md) LanguageTool in full, with its larger data as a download (S)
- [x] [P.8](pieces/36-P.8-character-analysis.md) Character analysis (M)
- [x] [P.7](pieces/37-P.7-reader-s-eye-for-the-whole-book.md) Reader's eye for the whole book (M, best after 8.1) — built 30 Nov, round 96, for review: one more tick in the book check's box ("And read it with a reader's eye") reads each chapter as a job; Hooks and drop-offs row (information) and a letter section from the kept readings; the Companion reuses them
- ~~[P.1](pieces/38-P.1-side-by-side-comparison.md) Side-by-side comparison~~ Dropped 24 Nov 2026 (decision 6: the writer said it can go)

**Ratings grouped by voice (after 0.3; in order)**
- [x] [V.1](pieces/39-V.1-a-voice-fingerprint-on-every-rating.md) A voice fingerprint on every rating (S)
- [x] [V.2](pieces/40-V.2-voice-groups-without-a-model.md) Voice groups without a model (M)
- [x] [V.3](pieces/41-V.3-a-model-names-and-refines-the-groups.md) A model names and refines the groups (S)
- [x] [V.4](pieces/42-V.4-suggestions-learn-from-the-same-voice.md) Suggestions learn from the same voice (M)
- [x] [V.5](pieces/43-V.5-manage-ratings-by-voice.md) Manage ratings by voice (M)
- [x] [V.6](pieces/57b-V.6-voice-profiling-model.md) Voice profiling's own model: a Voice profiling task in Settings, any task on its own server, model-made voice profiles (M) — built 28 Nov, for review; tried against the box 30 Nov (round 98): the three voice jobs on `fast`, see its Outcome

**The writing habit (added 24 Nov 2026, open decision 2)**
- [x] [H.1](pieces/67-H.1-the-writing-habit.md) The writing habit: daily and weekly goals, a shared streak, a gentle nudge to move on (M; brief reviewed with the writer, no model needed) — built, for review; nothing changes until you set a goal, apart from one "Set a daily goal…" link

**Declutter**
- [x] [D.1](pieces/44-D.1-tidy-the-right-click-menu.md) Tidy the right-click menu (S) — built, for review
- [x] [D.2a](pieces/45-D.2a-one-improve-window-design.md) One Improve window: design (S, design, no code) — written and reviewed 25 Nov; the seven questions are answered (open decision 16)
- [x] [D.2b](pieces/46-D.2b-one-improve-window-build-with-suggestions-and-ex.md) One Improve window: build, with Suggestions and Expand (M) — built 25 Nov, for review: one window with 💡 Suggestions · 📝 Critique · 🔍 Expand (Rephrase's place kept for D.2c); the old windows one tick away (Settings ▸ Features ▸ Improve window); right-click 7 / 11
- [x] [D.2c](pieces/47-D.2c-one-improve-window-rephrase-joins.md) One Improve window: Rephrase joins (M) — built 26 Nov, for review: ✨ Rephrase is the third tab (Ctrl+3); Ctrl+R, ✨, the right-click, a style flag's ✨ Rewrite with AI and the draft window's Rephrase open the window on it; its 25 options behind ▸ Change options; no "Discard your edit?"; rating rows the same as the old window's (tested); the old window one tick away
- [x] [D.3](pieces/48-D.3-one-issues-list-in-the-side-panel.md) One issues list in the side panel (M, after 3.2) — built; the Style tab retired in D.6
- [x] [D.6](pieces/48b-D.6-retire-the-trial-screens.md) Retire the trial screens, and bring the counts back down (S, added 24 Nov; after you have used 3.2, D.3 and 2.5) — built, for review: the Style tab and Today's three fixes are gone (their actions are on the Companion card and in ✓ Checks ▾); menus counted by decision 11; every count at or under the baseline
- [x] [D.7](pieces/48c-D.7-show-less-at-once.md) Show less at once: toolbar, hover card, Companion sections, Drafts into File (M, added 24 Nov) — built, for review
- [x] [D.8](pieces/48d-D.8-one-look.md) One look: the same buttons, colours and spacing everywhere (M, repeatable, added 24 Nov) — first session done (24 Nov): Write and its side panel, the Companion, the Critique and Settings take their colours and button styles from `ui_kit`; second session (25 Nov): Plot, Characters, World, Visuals, Video Studio, Publishing, Drafts, Print; left: Training Studio, the assistant, Video Studio's editors; third session 27 Nov, round 20, for review; finished 2 Dec, round 126, for review: every colour on every screen from the theme (the colour test now catches colours written by name, as rgba() or as Qt's own; only maps, slides and title cards keep their own), the clip timeline dark in both themes from named colours, and the harness counts the coloured buttons a screen shows (four screens fixed to one; the side panel beside a screen allowed); the brief was retired from `pieces/` with the plan (in git at `ac3b35b`), so this note is its Outcome
- [x] [D.9](pieces/48e-D.9-fewer-interruptions.md) Fewer interruptions: messages that do not need a click (M, repeatable, added 24 Nov) — first session done (24 Nov): 49 of the 68 boxes in Write, the Companion, the Critique and the main window are quiet; second session (25 Nov): 67 more on the other screens in the main window; boxes in separate windows stay as boxes (answered 26 Nov); closed 2 Dec (you: there are fewer interruptions)
- [x] [D.4](pieces/49-D.4-fewer-top-level-tabs.md) Fewer top-level tabs (M, after 0.2) — built, for review: five groups (Write · Story · Revise · Publish · Studio); right-click any tab to open it in its own window (one mover, the Critique menu and Multi-Window Mode included; "⧉ Own window" retired); the old ten tabs one switch away in Settings during the trial
- [x] [D.5](pieces/49b-D.5-analyses-run-as-critique-reports.md) Analyses run as Critique reports (M, after 2.1; added in 0.2) — built, for review: the six Analyze ▾ entries run in Revise ▸ Critique (rated, saved, in history); Writing hints is a real report; the old windows one link away ("Show in a window (old)") during the trial

**Small pieces from the 26 November answers** (no brief; described in checklist section 5)
- [x] Two small fixes: the grammar check's results handler that aborts in tests; the two old Rephrase slips (S) — built 26 Nov (round 6)
- [x] Shared-folder warning when saving a project beside another (S, touches saving) — built 26 Nov (round 6)
- [x] [D.10](pieces/48f-D.10-manuscript-tree.md) One manuscript tree on the left: manuscripts, novellas and chapters in the left panel; drag-and-drop and right-click moves (M, added 26 Nov) — built 26 Nov, for review; the old tab row one switch away (Settings ▸ Features ▸ Manuscript tree)
- [x] [D.11](pieces/48g-D.11-retire-the-old-screens.md) Retire the old screens — built 26 Nov, reviewed 27 Nov: the ten-tab mode, the two old analysis windows, the old Improve paths and the manuscript tab row are gone with their three switches (stored settings left, unread); "Move main chapters into this novella" goes through D.10's undoable move; no count rose
- [x] [D.12](pieces/48h-D.12-unreachable-windows-the-novella-move-and-backups.md) Unreachable windows, the novella move and backups — built 27 Nov, round 14, for review: the old Suggestions and Overly descriptive? windows deleted with their tests moved onto the Improve window (the never-reachable chapter-deck editor kept for the writer); "Turn main manuscript into a novella…" through D.10's undoable move, both whole-manuscript questions saying what Undo covers; two saves in one second keep two saved copies
- [x] [D.13](pieces/48i-D.13-write-ribbon.md) Write's ribbon — built 27 Nov, round 15, for review: Home · Review · Insert · Draft over one row; the top row and the Chapter Title row gone (Total beside Words, the draft controls on Draft, Analyze ▾ on Review), 95 px more text at 1024 × 600; chapters renamed in the tree (double-click, F2, Rename…, with Undo); every shortcut on any tab; visible buttons 18 → 11, inner tabs 0 → 4 as agreed
- [x] [9.3 addendum](pieces/62-9.3-submission-package-and-marketability.md) The query addressed to your agent — built 27 Nov, for review: a To list on the Query letter; "Dear <name>," and one line from the agent list; Compose Email opens a draft (never sends); edited letters are asked about first; no model
- [x] [D.14](pieces/48j-D.14-undo-and-warnings.md) Undo and warnings — built 27 Nov, round 16, for review: Undo after "Turn main manuscript into a novella…" also removes the novella while still empty; the last move stays on the tree's right-click until the writer's next save (autosaves don't count); Studio image files deleted only on close and never when used elsewhere; a checkpoint restore unpacks beside, then swaps (a failure leaves the project unchanged); three wordings made true; one shared "can't be undone" question (Cancel the default) before every delete D.12 listed; counts unchanged
- [x] [D.13b](pieces/48k-D.13b-ribbon-polish.md) The ribbon, polished — built 27 Nov, round 16b, for review: legible tab names (13 px, the chosen one bold and underlined, hover and focus states, wrapping under "◂ Chapters" when narrow); an icon and words on every control (✨ Improve, 🎬 Scene break here, ◂ Chapters), hover text "Name (shortcut): what it does" and the same accessible name and description; "📄 Draft ▾" → 📄 Chapter ▾ and "Drafts ▾" → 📚 Manuscript ▾ (same menus); Publisher Ready always marks scene breaks; the export's "Mark scene breaks" tick remembered per project; text 461 px at 1024 × 600 (D.13: 466); counts unchanged
- [x] [D.13c](pieces/48l-D.13c-left-off-feedback-and-panel-tabs.md) "Where you left off" on the ribbon, one Feedback tab, whole tab names — built 27 Nov, round 17, for review: the line moved to the right end of the ribbon's tab-names row on every tab (+36 px of text when it shows); Details opens the whole side panel on "Where you left off", open and at the top (a closed section used to show as its one header row); the Feedback tab also lists, read-only, the Companion's notes and Reader's eye, the Critique's findings and reports, and the Improve window's words for the open chapter, under three folding headings with Go to and Open in …; tab names measured with the font they are drawn in (the Mac cut them short), whole unless too narrow; Feedback sections 0 → 3 and buttons 3 → 6 as asked, nothing else rose
- [x] [D.14b](pieces/48m-D.14b-novella-undo-and-improve-notes.md) Novella Undo and Improve notes kept — built 27 Nov, round 18, for review: Undo removes a novella it made only when it holds nothing of its own (no chapters, drafts, files, nothing saved for it beside the project, no name or description changed since; `src/data/novella_content.py`), else keeps it and says why; the Improve window's critiques and versions kept per project in `<project>.improve_notes.json` (newest 200 windows per chapter), shown in the Feedback tab while their passage is there, each with Dismiss (kept in the file), following moved chapters and Undo; no count rose
- [x] Order-dependent test failures fixed (S, test-only) — built 27 Nov, round 21, for review: "wrapped C/C++ object of type Task has been deleted" came from test files that drop the QApplication after each test, destroying a finished background task still listed; `tests/conftest.py` forgets such tasks (not an app bug: the app keeps one QApplication). The Read Aloud pause test waits on conditions instead of racing the playback thread. Two type checks on objects Qt may make itself ask Qt (`inherits`), as the ribbon's fix did; behaviour unchanged

**Interface sweep (after U.2)**
- [x] [U.3a](pieces/50-U.3a-fit-and-scroll-sweep-the-screens-used-most.md) Fit-and-scroll sweep: the screens used most (M) — built 26 Nov, for review: Write, the side panel, the Critique window, the stage chooser, the tree and Settings fit at 1024 × 600 and 150%; Video Studio and World left for U.3b
- [x] Studio cards follow a moved chapter (S, small fix; answered 26 Nov) — built 26 Nov, for review: on an id clash, D.10's move points the Studio's cards, chapter decks, slide decks and chosen chapter at the new id when the chapter leaves the main manuscript (the Studio lists only main's chapters); Undo and a failed move restore them; no folder is renamed
- [x] [U.3b](pieces/51-U.3b-fit-and-scroll-sweep-the-remaining-screens.md) Fit-and-scroll sweep: the remaining screens (M, repeatable) — built 26 Nov, reviewed 27 Nov: the main window fits 1024 × 600 again (Video Studio 1,407 → 216 px, World 545 → 170 px high); all 58 harness screens pass at all four sizes; narrow rows shorten, then wrap (U.3a's included); about 80 windows the harness cannot open yet are left for an optional second session; second session 27 Nov, round 19, for review: the harness opens 112 more windows on samples (the Studio's editors, the Training Studio's dialogs, Write's, Plot's and World's editors); every one opens within 1024 × 600 and 150 % with its buttons visible, rows wrapping and hints wrapping; counts unchanged, 112 baseline entries added as found

**After the path, in any order**
- [x] [4.1](pieces/52-4.1-mark-as-intentional.md) Mark as intentional (S)
- ~~[4.2](pieces/53-4.2-voice-drift.md) Voice drift (M, experimental)~~ Dropped 26 Nov 2026 at its gate: the voice measure cannot tell a model's rewrites from the writer's own prose (a model's rewrites move it about 0.25, the writer's own chapters differ by up to 0.6; 0 of 14 model sets caught). Proof in `scripts/voice_drift_gate.py`; nothing built
- [x] [4.3](pieces/54-4.3-checks-earn-their-place.md) Checks earn their place (S) — built, for review: accepts, skips and dismissals counted per check in the readiness file; a check mostly turned down is toned down (lower, fainter), never switched off without your click
- [x] [6.1](pieces/55-6.1-listen-and-mark.md) Listen and mark (M)
- [x] [6.2](pieces/56-6.2-marks-become-notes.md) Marks become notes (S)
- [x] [7.1](pieces/57-7.1-reverse-outline-without-a-model.md) Reverse outline without a model (M) — built, for review
- [x] [7.4](pieces/59b-7.4-scene-markers.md) Scene markers kept beside the text (S–M; the writer's answer, 27 Nov) — built 27 Nov, reviewed 27 Nov: stored beside the chapter, never in the text; right-click, margin line, "Use the model's scenes", Undo; feeds the outline, tension and chart; export unchanged unless ticked
- [x] [7.2](pieces/58-7.2-reverse-outline-with-a-model.md) Reverse outline with a model (M, experimental) — built 26–27 Nov, for review: tension proven stable on the on-device model (25 of 25 repeat ratings identical); the model's scenes and tension in the Critique's outline and chart
- [x] [7.3](pieces/59-7.3-draft-beside-plan-and-the-tension-curve.md) Draft beside plan, and the tension curve (M) — built, for review: no-model tier; tension waits for 7.2
- [x] [9.1](pieces/60-9.1-final-sweep.md) Final sweep (M) — built 27 Nov (round 23), for review: one copyedit pass over the book, chapter by chapter in the Companion's Next fixes (✓ Checks ▾ ▸ 🧹 Final sweep of the book…, or the scorecard's Whole manuscript row), Fix all carried to the next chapter one confirmation at a time, a record with Go to and Put back. Last piece for novels; phase F (F.1) next
- [x] [9.2](pieces/61-9.2-export-and-import-check.md) Export and import check (M) — built, for review
- [x] [9.3](pieces/62-9.3-submission-package-and-marketability.md) Submission package and marketability (M) — built, for review (model tier untried)

**When the server is connected**
- [x] [8.1a](pieces/63-8.1a-job-queue-design.md) Job queue: design (S, design, no code) — written and reviewed 26 Nov; the eight questions answered as recommended (decision 17). 8.1b can start once the server is connected
- [x] [8.1b](pieces/64-8.1b-job-queue-build.md) Job queue: build (M) — built 30 Nov (round 93), for review: `job_store`, `book_check_job`, `job_queue`; the job file `<project>.jobs.json`; Pause / Resume / Cancel on the scorecard; a status-bar line; checked once on the box
- [x] [8.2](pieces/65-8.2-editorial-letter.md) Editorial letter (M) — built; not yet tried with a real model
- [x] [8.3](pieces/66-8.3-server-prompts.md) Server prompts (M) — built 30 Nov (round 94), for review: measured on the benchmark samples (`server_prompts.md`; runs in `server_prompts_runs/`, `scripts/measure_server_prompts.py`): the box has 49,152 tokens of context and writes about 29 tokens a second; thinking off is better for every question measured; the box with the standard prompt as good as or better than Gemma 4; large prompts (`model_profile.is_large`, `chapter_words`, `WHOLE_CHAPTER`) for the story read (contradictions past 3,500 words: 0 of 4 → 4 of 4), the chapter digest (last scene reached: 0 of 6 → 5 of 6; 1,800 tokens to answer) and tension by scene; proofreading pieces and the Tests tab left standard (measured); no threshold moved; the online model not measured (section 3)

**Phase F. Other formats** (after 9.1; added 26 Nov; decision 18; complete 28 Nov, round 39)
- [x] [F.0](pieces/70-F.0-project-kinds-design.md) Project kinds: design (S, design, no code) — written and reviewed 26 Nov; the seven questions answered as recommended (decision 18). F.1 can start after 9.1
- [x] [F.1](pieces/71-F.1-project-kind-and-its-words.md) Project kind and its words (M) — built 27 Nov (round 24), for review: a kind per project (New Project's box; Revise ▸ Prose Profile's Kind row, with A true story and the words, renamed per project), the kind's words on the tree, menus, tooltips, boxes, the status bar, the Companion's card, the scorecard and the exports; a Novel unchanged, its file byte for byte. Next in phase F: F.14
- [x] [F.2](pieces/72-F.2-checks-by-kind.md) Checks by kind (M) — built 27 Nov (round 26), for review: each kind starts with the checks that fit it (one table, `project_kind.CHECKS`): Video series and Podcast keep the story checks, with Pacing for the genre off until F.6; Editorial series and Journalism start with the fiction-only checks off (show don't tell, dialogue, point of view, scenes, the opening's fiction tests) and the fiction Critique reports unticked; no new kind is compared with published novels. Every readiness check can be switched per project in Revise ▸ Prose Profile ▸ Checks; a kind change keeps what the writer set. A Novel unchanged (same checks, cache keys and history; nothing written). Next in phase F: F.3
- [x] [F.3](pieces/73-F.3-runtime-and-targets.md) Runtime estimate and targets by length (S) — built 27 Nov (round 27), for review: Video series and Podcast show minutes beside the words where the count is (Write's bottom bar, the tree's hovers), from the spoken words (headings, cues, speaker labels left out) at the writer's pace (150 to start); Editorial series and Journalism keep words with the reading time (230 a minute). Revise ▸ Prose Profile ▸ Length (other kinds only): the pace and a target for each chapter and each manuscript, from … to …; the Critique's two length checks, This chapter and the Publishing tab show the length beside the target (information only) instead of the novel figures. Stored in `<project>.kind.json` once set. A Novel unchanged (no row, no minutes, same notes and cache keys, nothing written). Next in phase F: F.4
- [x] [F.4](pieces/74-F.4-speakers-and-cues.md) Speakers and cues in a script (M) — built 27 Nov (round 28), for review: in a Video series or Podcast, cues (`[B-ROLL: …]`, `[MUSIC: …]`, `[AD BREAK]`, any case) and speaker labels (`HOST:`, a character's name; known names only) are drawn in a quiet colour, added from right-click ▸ More ▸ 🎬 Cue or speaker ▸, Ctrl+Shift+K or the Insert tab's 📝 arrow (cues, Speaker ▸ from the characters, Cue list with times and Copy), and left out of Read Aloud, Listen and mark, the audio export, the minutes, the shown word counts and the prose checks (one parser, `src/data/script_marks.py`, shared with F.3's minutes). Plain text in the chapter, kept by save, export and import. A Novel unchanged (a bracket is a bracket; files byte for byte). Next in phase F: F.10
- [x] [F.5](pieces/75-F.5-written-for-the-ear.md) Checks for the ear (M) — built 27 Nov (round 30), for review: five ✓ Checks style kinds (`src/utils/ear_checks.py`): Too long for one breath, Hard to say, Reads badly aloud (with the words to say), Could be misheard, Losing the thread; they read a script with its cues, labels and headings blanked. Measured on 25 marked script passages (`benchmark/spoken/marked.json`, `scripts/score_ear_checks.py`): breath 4 of 5, reads badly aloud 11 of 12 and losing the thread 3 of 3 met four in five and start ticked for Video series and Podcast (`project_kind.CHECKS[…]["style_on"]`); hard to say (3 of 5) and could be misheard (7 of 11) start off for every kind. The Companion's Next fixes card offers "Listen first: Read it aloud · Listen and mark" for those two kinds. Off and listed in a Novel; a Novel unchanged. No count rises. Next in phase F: F.6
- [x] [F.6](pieces/76-F.6-hook-and-retention.md) Hook and retention checks (M; a model adds to it) — built 27 Nov (round 31), for review: a **Hook & Retention** report in the Critique for Video series and Podcast (a tick box in Reports to run, ticked for those kinds, hidden for others; `src/ai/hook_retention.py`, `src/ai/hook_report.py`): the first 30 seconds (hook and promise), the promise kept, flat stretches in minutes (with the tension ratings where stored), between episodes (pointing on, a way in) and the ending (close, call to action). No model needed; a model adds its judgement of the hook and the promise, marked as the model's. Measured on 15 marked scripts (`benchmark/spoken/hooks.json`, `scripts/score_hook_checks.py`): no hook 4 of 5, no promise 3 of 3, flat stretch 4 of 5, no way in 2 of 2 show as issues; promise kept 1 of 6, nothing pointing on 2 of 3, no close 2 of 4 show as measures. The scene outline shows minutes for those kinds. Pacing for the genre stays off for them (the report is the pacing in minutes). The model's judgement is to be measured with `--model` (since M.1 it waits for the model; no need to close the app). A Novel unchanged. No count rises. Next in phase F: F.11
- [x] [F.7](pieces/77-F.7-sources-list.md) Sources list (M) — built 27 Nov (round 33), for review: for a true story (Journalism, Editorial series, or a project ticked "A true story") Revise ▸ Attributions gains **Sources** in its Filter by list (the screen extended, no new screen): each source with every place it is used, and its page (name, kind, who or what, date, how to reach it, on the record, notes; kept as typed); ＋ New source, More ▾ (Delete source… asking first, D.14; Copy and Export the list without private details). On Write, highlight a quote or claim, right-click ▸ 🔗 Source ▸ a source or ＋ New source…; linked words are drawn quietly and open their source (right-click or the margin mark). Sources in `<project>.sources.json` (created on the first source); a link is the chapter's existing annotation (`referenced_type="source"`) anchored by its words, which follow edits (a text cursor while open, settled on save; deleted words take the link, the source stays). How to reach it and the notes never leave the computer or reach a model; off the record the name is withheld. A Novel unchanged (byte for byte); no Novel count rises. Next in phase F: F.8
- [x] [F.8](pieces/78-F.8-unsourced-claims.md) Unsourced-claim check and the claims report (M; a model adds to it) — built 27 Nov (round 34), for review: for a true story, a sentence stating a figure, a date, a quote, a claim credited in the text ("according to", "studies show"), a superlative with a scope or an allegation against a named person, with no source linked to it (F.7), gets a dotted line on Write (✓ Checks ▾ ▸ Style checks ▸ "For a true story:" ▸ Unsourced claims: ticked for Journalism and Editorial series, offered unticked for a true-story video, podcast or novel; drawn with Style off). Its hover card: Link a source… (the 🔗 Source list for the claim's words), Not a claim, Common knowledge (remembered like Not a problem), More ▾; linked words show their source's name. Revise ▸ Critique gains a **Claims** report (every claim: still open, sourced with the source's name, answered; Copy / Export the claims list; "the app never says whether a claim is true"); with a model it adds claims in plain sentences, marked as the model's (sentences only, never a source). Measured on 28 marked passages (`benchmark/nonfiction/claims.json`, `scripts/score_claims.py`): 20 of 22 flags right (91%), none on clean passages. A Novel unchanged (byte for byte); no count rises. Next in phase F: F.9
- [x] [F.9](pieces/79-F.9-people-and-timeline.md) Real people and the timeline (M) — built 28 Nov (round 35), for review: for a true story, Story ▸ Characters reads **People** (each person's page gains Role in the story, On the record, Source from the sources list, and Say it as for video and podcast; the Story Arc Engine and Backstory are hidden, not deleted) and Story ▸ Plot's events read **Timeline** (By date: each event's date, the chapters that tell it, its sources, and where a chapter tells it differently; By act as before; the event editor gains Date, Told in and Sources). The Critique's Continuity reads each chapter against the dated timeline, no model (a different date, or a stated order the dates contradict). Stored in `kind.json` by id (a source by its id only); nothing reaches a model or an export. Measured on 36 marked passages (`benchmark/nonfiction/timeline.json`, `scripts/score_timeline.py`): 12 of 12 flags right, none on clean passages (first run 9 of 12; 8 held out, 3 of 3). People's one-word names now count in F.8's allegations (re-scored 22 of 24). A Novel unchanged (byte for byte); no count rises. Next in phase F: F.12, F.13, F.15
- [x] [F.10](pieces/80-F.10-a-chapters-video-in-the-studio.md) A chapter's video in the Studio (M) — built 27 Nov (round 29), for review: the tree's chapter right-click ▸ ▶ Add a video… copies the file into the project (the Studio's rule, `<project>_video_studio/scenes/<card id>/`) and makes a Studio card for that chapter, then opens the Studio on it; ▶ marks the chapter in the tree and its right-click becomes ▶ Video ▸ (open each, add another, 🎞 Arrange, transitions and voice-over…); the kept chapter-deck editor now has its way in there and on a card's right-click, fitted to a small screen, with its MP4 rendered through `chapter_video.render_deck` (never harming a file already there). Which cards are a chapter's video is in `kind.json` (`chapter_videos`, `project_videos`); no model field added; a missing file is looked for in the project's own Studio folder, else "⚠ file missing" on the card, nothing lost. Every kind, Novel included; a Novel from before unchanged. No count rises. Next in phase F: F.5
- [x] [F.11](pieces/81-F.11-video-and-podcast-packages.md) Video and podcast packages (M; a model adds to it) — built 27 Nov (round 32), for review: in Publish ▸ Publishing, where the submission package is, a **Video series** sees 📦 **Video package** (title options, description, tags, timestamps, thumbnail text, pinned comment, cue list) and a **Podcast** 📦 **Podcast package** (episode title, summary, show notes with timestamps, speakers, transcript), per video or episode and for a whole series or season (a For list in the manuscript list's place). Filled in from the script and plan without a model (timestamps from the `##` headings at the pace, F.3; cues and speakers, F.4; the opening's promise and call to action, F.6), bracketed where something is missing; "Draft in my voice" with the app's model for the prose ones, the facts (timestamps, cues, speakers, transcript) always the app's. Stored in `<project>.submission.json` (a new `"chapters"` key per video or episode; earlier versions kept; an untouched fact follows the script, an edited one is never refilled without asking); timestamps corrected by hand reach the description. **Export Script** (video) and **Export Transcript** (podcast; cues left out) take Publisher Ready's place. Fixed in 9.3's view: opening the package no longer empties a stored draft. A Novel's package and its file unchanged; no count rises. Next in phase F: F.7
- [x] [F.12](pieces/82-F.12-article-export.md) Article export (S) — built 28 Nov (round 36), for review: for Editorial series and Journalism, **Export Article** takes Publisher Ready's place (the same entry): one part, the whole series, or (with more than one series) another series or a compilation, in Markdown, HTML or Word; the headline (the part's title), standfirst, byline and date, the text with its headings, links, quotations and lists, the writer's pull quotes after the paragraph that holds them, and the sources as links on their words and a list at the end with only their public details (the export is handed F.7's public fields and never reads the sources list, the claims or `kind.json`); no manuscript formatting. Publish ▸ Publishing's first entry is **📦 Article package** (Standfirst, Byline, Date, Pull quotes, per part and per series, in `submission.json`; the standfirst can be drafted with the model, fakes only). A Novel unchanged (its exports untouched); no count rises. Next in phase F: F.13, F.15
- [x] [F.13](pieces/83-F.13-series-page.md) The series page (M) — built 28 Nov (round 37), for review: Revise ▸ Critique's scorecard gains four **Progress** columns first, one row per part: **Status** (planned, drafted, revised, recorded (filed for articles), published; only planned, recorded and published are stored, drafted and revised follow the chapter's stage: Copyedit or Proof is revised), **Length** (minutes for Video series and Podcast, words otherwise, the F.3 target in the hover), **Video or link** (the chapter's Studio videos, F.10, and a link the writer types) and **Publish date** (typed; an article's is its Article package Date, F.12), with a "What's next" line (the first part not yet at the next status) and the series' totals on the Whole row. Click a cell to change it (a short menu, or the date asked for). On for every kind but a Novel, where a link under the table offers it. Stored in `kind.json` under `"series"` by chapter id (a moved part keeps it; an id clash copies it). Nothing fetched from any site, no model. A Novel unchanged (byte for byte); no count rises. Next in phase F: F.15 (the sweep), last
- [x] [F.14](pieces/84-F.14-export-a-compilation-or-one-novella.md) Export a compilation, or one novella on its own (S) — built 27 Nov (round 25), for review: in a project with novellas the Export menu's whole-book exports (and File ▸ Export Chapter / Book) ask what to export: the open manuscript (as before), another on its own, or the whole project as a compilation (ticked and ordered, one title page, contents and a page per part, in every format); what the title page calls it (Novel, Novella, Story, Short Story, Collection or your own word, suggested from the length) per manuscript, also in the Publishing tab beside the route. Existing exports byte for byte the same. Next in phase F: F.2
- [x] [F.15](pieces/85-F.15-sweep-for-the-new-kinds.md) Sweep for the new kinds (M, repeatable; last) — built 28 Nov (round 39), for review: the harness draws every main screen for a sample of each kind (`scripts/kind_samples.py`: long words, a script with cues and speakers, sources, a chapter's video, a published part; 87 screens `kinds_*`, four sizes) and flags any "Chapter", "Novella", "Manuscript" or "Book" left on screen in a project of another kind; those it found now follow the kind (`kind_words.app_text` for the app's long labels, `kind_html` keeping the writer's words in the Critique's long texts). Each kind's counts are recorded under `"kinds"` in `screens_baseline.json` and compared; the safety check covers `kind.json`, `sources.json`, `submission.json`, `final_sweep.json`, `improve_notes.json` and `readiness.json` (keys and counts only, nothing private printed) and the Studio folder. What F.1–F.14 left for it: the route hidden for the new kinds, the voice read from what is said, "Say it as" read aloud and in the Speakers document, headings spell-checked in a script, book-wide scans without cues, Link a source… on the next-fix card, the models' scores stated in the Claims and Hook reports (a model "no hook" is a note), an article's Prose Profile without the novel guide, the package beside a part's status, "(min)" on the spoken kinds' length columns; the test that failed once (a timestamp held "555") fixed. A Novel unchanged. **Phase F is complete.**

**Phase G. Each kind, and hybrid projects** (added 28 Nov at the writer's request; decision 19; in this order)
- [x] [G.1](pieces/90-G.1-a-kind-for-each-manuscript.md) A kind for each manuscript (M) — built 28 Nov (round 40), for review: each manuscript (the main one and every novella) can have a kind of its own, set from the tree's manuscript right-click ▸ Kind ▸ ("Same as the project" first, Undo on the status bar) or chosen beside the name in ＋ New novella…; the project's kind stays the default and Prose Profile's Kind row stays the project's, saying when the open manuscript has its own. One lookup, `project_kind.kind_of(project)`, answers for the open manuscript (`kind_of(project, scope)` for another; `as_manuscript` where a screen shows one that is not open: the tree's rows, the Critique's scorecard and series page, a compilation's parts, readiness runs in a background thread), so words, checks, minutes, cues, reports, packages and exports follow it; switching manuscripts redraws once when the kinds differ. Stored in `kind.json` under `"manuscript_kinds"` (saved projects only; unknown kinds and an older app's keys kept); check switches kept per kind for a manuscript of another kind. The harness draws a hybrid sample (`hybrid_*`). A Novel unchanged; no count rises
- [x] [G.2](pieces/91-G.2-adapted-from.md) Adapted from (M) — built 28 Nov (round 44), for review: in a hybrid project a part's right-click in the tree ▸ **Adapted from ▸** lists each other manuscript and its parts, ticked where linked (a pick links or unlinks, Undo on the status bar); the same submenu is on the series page's Status menu. The source's hover and right-click (**Adapted as ▸**) say where it went and open it. When a source's text has changed since the link was made or last reviewed, a quiet note says so in the tree's hover, the series page's What's next line and the Companion's next-fix card ("“The Pier” (Night Shift) changed since this episode was written · Show what changed · Mark as reviewed"); Show what changed opens the chapter's Drafts window with the saved copy from then beside the text, what changed marked. Links follow renames, reorders and moves (an id clash too); deleting either end says so in the Delete question and drops only the link. Stored in `kind.json` under `"adapted_from"` (a fingerprint and a time per link; the saved copy it points at is never pruned). No model. A project of one kind sees nothing new; no count rises
- [x] [G.3](pieces/92-G.3-the-two-column-script-and-the-shot-list.md) The two-column script and the shot list (M) — built 28 Nov (round 49), for review: Two columns… (said beside shown, times, click to go there, Copy, Export Word/HTML) for a Video series; `[TEXT: …]` and `[GFX: …]` cues; the Shot list (Video package, Export Script) and the Sound sheet (Podcast package); nothing new stored
- [x] [G.4](pieces/93-G.4-teleprompter-and-captions.md) Teleprompter and captions (S) — built 28 Nov (round 51), for review: the teleprompter (.txt, .txt with [pause], a full-screen .html) and captions (.srt, .vtt, estimated times from the pace and the timed breaks) as five more types in Export Script / Export Transcript's save box; Say it as applied on the teleprompter; nothing stored
- [x] [G.5](pieces/94-G.5-the-pacing-map.md) The pacing map (S) — built 28 Nov (round 52), for review: a strip per video or episode in Hook & Retention's Pacing part (marks at visual cues, or changes of voice and sound, and breaks; F.6's flat stretches shaded), a measure for each stretch over the limit with nothing new (one for a script with no cues), the marks as a list; the limit in Prose Profile ▸ Length (`"pacing_limit"` in `kind.json`, only when changed); 6 of 8 on marked scripts, scored from your answers
- [x] [G.6](pieces/95-G.6-talk-time-and-breaks.md) Talk time and breaks (S) — built 28 Nov (round 50), for review: Who speaks… (each speaker's time and share in the part and the season; a note over a share the writer sets, off to start) for a Podcast and a two-voice Video series; talk time in the package's Speakers; breaks with a length beside the minutes and listed with their times; stored only when a share is set (`"talk_share"` in `kind.json`)
- [x] [G.7](pieces/96-G.7-the-guest-sheet.md) The guest sheet (S) — built 28 Nov (round 53), for review: Guest sheet in a Podcast's or Video series' package (guests from People / Characters; an introduction, questions in order with follow-ups, ticked as asked and moved, and Avoid); filled in from the page and the plan without a model, Draft questions with the writer's model (never sent a private field); Insert into the script adds `HOST: …` lines at the cursor and replaces nothing; Copy, Word, Markdown; stored in `submission.json` beside the part's package, earlier versions kept; nothing new until opened; no count rises
- [x] [G.8](pieces/97-G.8-bring-in-a-transcript.md) Bring in a transcript (M) — built 28 Nov (round 54), for review: ＋ New episode from a transcript… on a Podcast or Video series manuscript's right-click in the tree (and its parts'); .srt, .vtt, plain text or Word; a preview first (speakers matched to a known person, a new person or left as written; the length; times as headings or none; what will be made); Cancel changes nothing; a new part at the end through the editor, marked recorded, the ear checks off for it until turned on; a malformed file refused in a sentence; stored in `kind.json` (`"transcripts"`) only once used; no count rises
- [x] [G.9](pieces/98-G.9-the-quote-ledger-and-the-fact-check-sheet.md) The quote ledger and the fact-check sheet (M) — built 28 Nov (round 55), for review: the Claims report's second view, Quotes (every quotation, who said it from People, its source, date and record, a state the writer sets; no source or a named off-the-record person first; "worded differently" noted); the fact-check sheet (Word, HTML, CSV, public source details only) from the claims export; no model; stored in `kind.json` (`"quote_states"`) only once set; no count rises
- [x] [G.10](pieces/99-G.10-right-of-reply-and-corrections.md) Right of reply and corrections (S) — built 28 Nov (round 56), for review: People ▸ Asked for comment (how is private); the Claims tab's Right of reply view (allegations against named people, not asked first, a note; the "did not reply" sentence offered to insert, never inserted by itself); a published article's Corrections in its package, printed at the end of Export Article newest first, marked on the series page; no model; stored in `kind.json` (`"people"` → `"asked"`) and `submission.json` (`"article_corrections"`) only once used; no count rises
- [x] [G.11](pieces/100-G.11-title-variants-and-fit-to-length.md) Title variants and fit to length (S) — built 28 Nov (round 57), for review: Headline and Standfirst variants in the Article package, the ✓ one exported (the part's title unchanged unless Use as the title); every package's titles with their length and whether the piece delivers them (no model; the Critique's model adds a note, scored through M.2); a part over its target shows Where to cut, opening Improve on a chosen section; no count rises; stored only once a variant is marked (`"use"` in `submission.json`)
- [x] [G.12](pieces/101-G.12-one-canon-across-formats-and-the-spoiler-guard.md) One canon across formats, and the spoiler guard (M; a model adds to it) — built 28 Nov (round 47), for review: the other formats' facts in the story read (notes), a part against its source without a model, the spoiler guard on dated parts; one-manuscript projects unchanged
- [x] [G.13](pieces/102-G.13-a-voice-for-each-format.md) A voice for each format (M) — built 28 Nov (round 46), for review: the voice read per kind of manuscript (written, spoken, article) and used by every "in my voice" action, Prose Profile ▸ Your voice, a speaker's voice; a one-kind project unchanged
- [x] [G.14](pieces/103-G.14-start-an-adaptation.md) Start an adaptation (M; needs a model for the draft) — built 28 Nov (round 48), for review: Adapt into ▸ on a part's right-click makes a new planned part with the source's scenes as its outline, linked Adapted from; Draft it (fake models in the tests) shows a draft to accept or discard; the original never changes
- [x] [G.15](pieces/104-G.15-one-release-calendar.md) One release calendar (S) — built 28 Nov (round 45), for review: Everything, by date on the series page (a project with more than one manuscript), CSV and `.ics` export; nothing new stored
- [x] [G.16](pieces/105-G.16-series-tools-for-novels.md) Series tools for novels (M; a model adds to it) — built 28 Nov (round 58), for review: Order in the series… on a manuscript's right-click in the tree; From the earlier books in the Companion's Where you left off (people, open threads, facts fixed so far; no model); Previously in the package (every earlier chapter's summary in order; a page of prose with the writer's model, marked as a draft, versions kept); a later book read against the earlier books' facts (notes, Across the books); with no order nothing changes; stored in `kind.json` (`"book_order"`) only once set; no count rises
- [x] [G.17](pieces/106-G.17-readers-comments.md) Readers' comments (M) — built 28 Nov (round 59), for review: Import Readers' Comments… (File, and the Feedback tab's foot) for a Word file's comments and tracked changes or a list of notes (.txt, .md, .csv), every kind; a preview first (readers, placed on their words / on their chapter / not placed, suggestions, already brought in), Cancel changes nothing, the same file twice adds nothing; Feedback ▸ Readers (only once used: names, Go to, Dismiss, a reader filter, Dismiss a reader's notes… asked first); tracked changes as suggestions on the Next fixes card, Accept or Decline one at a time, the text never changed by the import; no model, readers' names never sent; stored in `readers.json` only once something is brought in; no count rises
- [x] [G.18](pieces/107-G.18-callbacks.md) Callbacks (S; a model adds to it) — built 28 Nov (round 60), for review: Said before ▸ in the Companion's Where you left off (earlier parts mentioning the same people, places or topics, by order and date, never later; Open, Insert a callback at the cursor; promises not yet returned to, by phrase without a model, the model's as scored notes); Mentioned with links in a video's Description and an episode's Show notes; a Novel only in a later book; nothing new stored; no count rises
- [x] [G.19](pieces/108-G.19-sweep-for-phase-g.md) Sweep for phase G (M, repeatable; last) — built 29 Nov (round 78), for review: the G and C pieces' findings fixed by harm (a real person's secret kept from every model prompt and the AI-context export, the Mistral tokenizer fix, answers counted only for real checks, People names in the Claims report; the Tests row on one line at 1024 × 600 and 150% with Interview folded into Character; times and lengths with timed breaks; words per kind); the proofreader no longer asked for tense slips or colons; the hybrid's counts recorded; the harness reports what it could not count; no count rises

**From the answers of 28 Nov** (decision 20; S.1, M.1 and M.2 are built after G.1 and before G.2; K.1 after G.19)
- [x] [S.1](pieces/109-S.1-small-changes-from-the-answers.md) Small changes from the answers (M: twelve small things) — built 28 Nov (round 41), for review: one 🎯 Smart Pick in the corpus library (tt_library 11 → 10); its log opens for a download; Enter's button plain in seven dialogs; LanguageTool's comma suggestions and three unknown words in a row (a foreign phrase) not flagged (spelling 68% → 79% right, grammar 85% → 91%, clean passages 3.56 → 2.14 flags per 1,000 words, catches unchanged); "Switch it off" on the card for every check but spelling and overused words; ▶ Add a video… on a manuscript's row (`kind.json` `"manuscript_videos"`, only when used); the deck editor's MP4 keeps each video's own sound under the voice-over (a tick, on); no AI Generate picture for a real person; 🎬 Cue or speaker ▸ and 🔗 Source ▸ grouped (kinds' right-click 8 / 12 and 7 / 12); Lede & Kicker for articles, unticked, measures only. A Novel unchanged
- [x] [M.1](pieces/110-M.1-one-model-at-a-time.md) One model at a time (S) — built 28 Nov (round 42), for review: a file lock for the on-device model, per user in the system's temporary folder (`/tmp/writingaid-<uid>/on-device-model.lock`, `src/ai/device_lock.py`), taken by the shared MLX loader and held while a model is loaded; freed when the process ends, however it ends. A script waits and prints once who holds it (`--no-wait` on `measure_misses.py`, `score_claims.py`, `score_hook_checks.py` stops with exit 3); in the app an action waits in its background thread with "The model is busy with a measurement. This will start when it ends." and Cancel in the status bar (`src/ui/model_wait_notice.py`); the app unloads its model after 60 s idle while another program waits. A server or cloud model never takes it. Nothing stored; no count rises
- [x] [M.2](pieces/111-M.2-checks-scored-from-your-answers.md) Checks scored from your answers (M) — built 28 Nov (round 43), for review: every answer to a flag counted per kind of manuscript (a Novel, a script, an article; G.1's lookup) in 4.3's `"outcomes"` (a Novel's counts where they were, a script's and an article's under `"kinds"`, the date of the last; counts only). Right: the card's fix, Fix all, the editor's Replace with, an edit by hand on the card's flagged words; Ctrl+Z on a counted fix takes it back. Not right: Not a problem, Not a claim, Common knowledge, Meant. Figures in Revise ▸ Prose Profile ▸ Checks under each answered check ("right 17 of 20 in your scripts · 8 of 9 on the samples", "too few answers yet (6)"). The Hook report's measures and issues and the model's notes (hook, kept promise, claims) have Right · Not right in the Critique; a measure becomes an issue at 20 answers four in five right; a model's note (per model, its name in the key) only then. Hard to say and Could be misheard offered as trials on a script's next-fix card; at 20 answers offered as a full check or switched off. A script's or article's check is toned down below four in five; a Novel's stays at 4.3's two in five. Nothing stored until answered; a Novel unchanged; no count rises (`src/data/answer_scores.py`, `src/ui/answer_scores_ui.py`)
- [x] [K.1](pieces/112-K.1-keys-in-the-keychain.md) Keys in the keychain (S) — built 29 Nov (round 79), for review: the five kinds of key in the system keychain once Settings saves (copied, read back, then left out of the files with a copy of each beside it; a failed read-back changes nothing); read keychain first, file second; Settings ▸ API Keys says where they are, with Keep them in the file as well; no keychain: as before; the real keychain refused in tests and the harness; no count rises

**Characters** (decision 21; built after G.18, before G.19)
- [x] [C.1](pieces/113-C.1-the-tests-tab-emotion-personality-and-voice.md) The Tests tab: emotion, personality and voice (M; a model adds to it) — built 28 Nov (round 61), for review: Write ▸ Tests, a fifth ribbon tab (inner tabs 4 → 5, agreed): 🎭 Emotion, 🧠 Personality, 🗣 Voice ▾ (Lines out of voice; Test an emotion), 🎤 Interview ▾ (greyed until C.2), Model: <name> ⇄ Change… (this session; Use for Character tasks); results under Tests at the top of Details with Go to, Right · Not right per model, Sounds like them · Doesn't, Copy, Keep (the character's notes only); a plain result in every tier (T1 to T11; the emotion scan 20 of 34 right); Skyfall 31B v4.2 in the download list; a model's readings only in `readiness.json` ▸ `"tests"`; no other count rises
- [x] [C.2](pieces/114-C.2-character-interview.md) Character interview (M; needs a model) — built 28 Nov (round 62), for review: the AI Assistant's Interview mode (from Tests ▸ 🎤 Interview ▾, a character's page, or the Mode list) with As they are at the end of …, Model ⇄ Change…, the fact check, Save to their page (notes only), Copy, Kept ▾ (20 per character in `readiness.json` ▸ `"interviews"`); the plain line without a model; hidden in a true story; no count rises
- [x] [C.3](pieces/115-C.3-emotional-state-in-the-critique-and-in-suggestions.md) Emotional state in the Critique and in Suggestions (M; a model adds to it) — built 28 Nov (round 63), for review
- [x] [C.4](pieces/116-C.4-who-said-it.md) Who said it? (S; a model adds to it) — built 28 Nov (round 64), for review: 🗣 Voice ▾ ▸ Who said it? on the highlight or the scene at the cursor; the tags as the answer key; the scan by the speakers' measures (163 of 331 on published novels, chance 158), prompt 8 with a model, the figure beside chance, mistaken for, sound alike (Right · Not right), Try it yourself and Keep the score (the only way a scan or your score is stored); no count rises
- [x] [C.5](pieces/117-C.5-whose-head.md) Whose head? (S; a model adds to it) — built 28 Nov (round 65), for review: 🎬 Scene ▾ ▸ Whose head? on the highlight or the scene at the cursor; the strip of each paragraph's point of view and its slips (Right · Not right · Meant); the Companion's rule moved to `pov_scan` (7 of 13 planted slips, 2 false); prompt 9, or the book check's stored slips with no call; Emotion and Personality fold into 🎭 Character ▾ when narrow; no count rises
- [x] [C.6](pieces/118-C.6-cold-read.md) Cold read (M; a model adds to it) — built 29 Nov (round 66), for review: 🎬 Scene ▾ ▸ Cold read (👁 Reader ▾ later; a true story's 📄 Passage ▾) on the highlight or the scene at the cursor, for every kind; the scan of what a first reader trips on (5, 6 and 5 of 6 planted, 2 false); prompt 10 given only the passage, beside your notes, plan and later planned events; Copy for a reader; no count rises
- [x] [C.7](pieces/119-C.7-wants-and-subtext.md) Wants and subtext (S; a model adds to it) — built 29 Nov (round 67), for review
- [x] [C.8](pieces/120-C.8-tone.md) Tone (S; a model adds to it) — built 29 Nov (round 68), for review
- [x] [C.9](pieces/121-C.9-who-knows-what.md) Who knows what, and what they assume (M; a model adds to it) — built 29 Nov (round 69), for review: 🎬 Scene ▾ ▸ Who knows what below a line "this chapter", on the whole chapter (and on a character's page); the facts up to this chapter with who was there; per character May know, Told, Wasn't there, your notes and the scan's Speaks of it; prompt 13 in its own module (`src/ai/prompts_knows.py`, registered into the one registry: the pattern for C.11 to C.18); ＋ Note who knows… into story memory; C.2's interview narrowed; no count rises
- [x] [C.10](pieces/122-C.10-relationships-across-the-book.md) Relationships across the book (M) — built 30 Nov (round 97), for review: a character's page in Story ▸ Characters gains 🤝 How they see ▸ (each other character who shares a chapter); the card shows, in every tier, the chapters both appear in, the lines where each names the other and the kept Who knows what lines where one assumes something about the other; Read how they see each other runs a job (a new kind on 8.1b's runner, one request a shared chapter, prompt 14 in its own module: only that chapter, the two cards and its C.9 lines) on the Book check & long reads model, offered with a rough time on a local or online model (online asks first); kept per pair, per chapter, per model in C.1's Tests key, kind "relation"; the card joins them into how each sees the other (trust, warmth, tension, with quotes and Go to), where it turns, and notes against your notes (Right · Not right); hidden in a true story; measured once on the box (`fast`, 8 invented chapters, 53 s) and on Gemma 4; no count rises

**The server and larger models** (asked for 29 Nov; decision 23, open; [larger_models.md](larger_models.md))
- [x] [L.1](pieces/131-L.1-any-task-on-any-model.md) Any task on any model (M) — built 30 Nov (round 86), for review: the ten features that ignored their task's model unless it was a trained one (the Assistant's chat by its mode, long-form writing and insert here, the project summary and chat shortening, the Rephrase window's agent and speaker detection, Personality and Strengthen profile, Worldbuilding's Strengthen and field suggestions, the world-word window, the planner, Export ▸ summary, Video Studio's text work) follow it, any kind, through `src/ai/task_model.py`; with every row on (default) each builds exactly today's model (`src/ai/default_models.py`, moved unchanged); a new row Book check & long reads (`model_for_book`, after Critique & analysis; (default) the Critique's model, then the default model) for the book check, its proofreading and the letter; A server… ▸ Also use for: (a tick per task, Every task, one question naming what it replaces); Settings and the box clear kept models (`task_model.forget`); the notice names the task whose setting holds the server; a stand-in's Tests card says "standing in for the server"; the planner's cloud path fixed (it called methods that never existed); a guard test fails when a feature builds its own `LLMClient`; no count rises
- [x] [L.2](pieces/132-L.2-the-server-as-a-connection.md) The server as a connection (S–M) — built 30 Nov (round 87), for review: the box's own `/tasks` route beside completions (`src/ai/box_route.py`: `find` from `/openapi.json`, `send` gives the task number, `fetch` the answer or "not yet"; short questions only, as the box takes them in the address; a model name checked against the box's list first; a task past its time limit failed), completions first; A server… ▸ Test finds the route, lists the models and says how fast the chosen one writes and reads, its context size or "not reported", and whether it thinks and can be told not to; **Models on this server** with each model's setup (thinking, prompt size, time limit, tries, waits, longer each try, speed) and **One question at a time**, kept in `task_server_profiles` only after a Test or a change (`src/ai/server_profiles.py`); one question at a time per server, the writer's ahead of background work, a wait over 5 s in the status bar with Cancel (`src/ui/server_notice.py`); the time limit from the question's size and the measured speeds (never under 2 min, not held to 15); tries and waits in one place (`task_server.ask_with_tries`); a refused key opens the box once and is not "down"; thinking off for short questions; carry on if cut off; an empty answer after thinking asked once more; a reply that can't be read goes to the stand-in. Checked once on the writer's box. A model with no setup is asked byte for byte as before; nothing in a project changes; no count rises
- [x] [L.3](pieces/133-L.3-prompt-size-by-the-model.md) Prompt size by the model, not the place (M) — built 30 Nov (round 88), for review: `src/ai/model_profile.py`, `size(llm)` compact · standard · large from the writer's Prompt size in the A server… box, then `compact_prompts`, then (for a server the writer has set up: Test pressed or its models set up) a context under 16,000 tokens and the billions in the name (under 40 compact, 100 and over large), then where it runs as before; `is_local_llm` answers `size == "compact"`, so all its callers (43 files) follow with no change, and large is standard until 8.3 writes large prompts; the on-device lock asks `on_device` (never a server); the box's Prompt size says what Automatic found ("Automatic: large, from 120b"; for a role name, "Automatic: standard" and "The name gives no size. Choose Large for a large model."); the book check's estimate says what will happen with its model (pieces of 350 words for a compact one, 1,200 otherwise; on this computer, your server or online); an online model's name is not read and a server never set up is sized as before, so with no setup changed every prompt is byte for byte what it was (32 features run end to end with a fake under the old and the new; every deciding function checked); nothing new stored; no count rises
- [x] [L.4](pieces/134-L.4-a-second-reading.md) A second reading (S–M) — built 30 Nov (round 90), for review: a model's Tests card ends with the link Ask another model ▾ when a second model is set up (as in Settings, the downloaded ones, each task's server, the online models with a key, without the one that made it); the same test on the same words with that model, at its own prompt size and context, the Tests tab's model unchanged, never a stand-in; the two readings on one card, the larger first (L.3's size, then the newer), the other under Also read by ‹model› ▾ (open the first time, folded when reopened); a line ends "· differs: critic says anger 2/5", "· differs: ‹model› did not note this" or "· two models say" (a reading that read less is not said to differ by what it did not read); Right · Not right on a shared note counts once for each model under its own name; a failed second model leaves the first card with one sentence; an on-device second model lets the first go (M.1) and the card says so; both stored as C.1 stores a reading, the second with `"second"` and `"size"` (`src/ai/second_reading.py`, `src/ui/second_reading_ui.py`); also fixed: a card that read less showed L.7's note in its chip; checked once on the box; no count rises
- [x] [L.7](pieces/137-L.7-every-request-fits-its-model.md) Every request fits its model (M) — built 30 Nov (round 89), for review: `src/ai/context_budget.py` counts every request against its model's known context (the writer's figure in the A server… box's new Context field, else what Test found, lowered after a server's "too long"; a model on this computer's own `config.json`, never loading it; a short table for online models) with an estimate that errs high (never under the real count of Gemma 4's, Mistral's or Qwen's tokenizer on fourteen test texts, about 1.3 times on prose); a last guard in both clients shortens the earlier turns, then the reply, else does not send and says so plainly; a server's "too long" gets one shrunk request more, not a try, and its context is lowered; the chats (`src/ai/chat_fit.py`) summarise their oldest turns with their own model once, only when the request does not fit, and say so once; Plot's chat now keeps every turn on screen; a Tests-tab passage too long keeps its opening and close and the card says "read the first … and last … of … words"; proofreading, the letter's outline, the digest and tension shrink only when they would not fit; a request that fits is sent byte for byte as before (32 features and the five above, with a fake of ample room); a model whose context is not known is sent as before; no count rises
- [x] [S.2](pieces/144-S.2-before-the-box-pieces.md) Before the box pieces: three fixes (S–M) — built 30 Nov (round 92), for review: an empty answer after thinking is asked once more with thinking off at the same allowance (not doubled), said only if that fails too; where Test saw the model think and thinking stays on, the allowance includes L.7's 2,048 for it; a model Test saw think whose "Thinking can be turned off" is clear is never asked with it off (read as Always on: section 3); Always off never thinks; with no setup the first request is byte for byte as before (`task_server.thinking_off_for`, `thinking_always_on`, `thinking_room`); `tests/run_guards.py`: under pytest every loader of model weights (MLX, transformers, diffusers, peft, the trained-model loader) raises and a test that reached one fails even if the error was caught; each LanguageTool server a test process starts is watched and stopped when that process ends, however it ends (0.4 s after a kill, checked with the real server), and swept at the end of the run by recorded id and start time, never one whose parent is `main.py`; checked once on the box (`fast`, 120 tokens all spent thinking, answered on the second ask with thinking off, 5.7 s); the two flaky tests and the worker abort not reproduced (what was tried in the Outcome); nothing stored; no screen changed
- [x] [L.5](pieces/135-L.5-read-once-used-by-all.md) Read once, used by all (M) — built 30 Nov (round 95), for review: "Check the book with the model…" has one more tick, And read it for the Tests tab, which queues a second job, Read for the Tests tab (`job_store.KIND_TESTS`, `src/ai/read_for_tests.py`), on the Book check & long reads model: Who knows what, Hook and opening, and each scene's Tone, Pacing and Setups, asked as the Tests tab asks them; a chapter read as it is now is skipped, a changed one read again alone; it pauses, waits for the box and carries on like the book check; kept in C.1's store with `"book"`, `"size"` and `"chapter_hash"`, never replacing another model's or the writer's readings; with no model or the box off, a test shows the stored reading first ("From an earlier reading · critic, 30 Nov"), one whose words changed "From before your changes" with Read again; a smaller model's reading shares the larger one's card, the larger first; the "From an earlier reading" block for compact prompts is built and measured (box 260 s for 32 samples; Gemma 4 with it: Who knows what 11 of 25 against 14, facts found 17 of 20 against 20) and so off (`character_prompts.EARLIER_FOR` empty; section 3); no count rises
- [x] [L.6](pieces/136-L.6-before-anything-goes-online.md) Before anything goes online (S) — built 30 Nov (round 91), for review: `src/ai/own_machines.py` says what is online (Claude, ChatGPT, Gemini, Hugging Face's servers, a server at any address but this computer or a private one: 10.x, 172.16 to 31.x, 192.168.x, `.local`, a bare host name); a server's stand-in is never an online model (the writer's answer (d)): the model at home or the plain result, said ("Claude (online) was not asked in its place"); **Keep this project on my own machines**, a tick under the Kind in Prose Profile ▸ Project Targets, stored only when ticked in `<project>.private.json`: every online model and outside server is passed over for the model at home (General's when at home, else AI Settings' local model; built on its first request), said once ("Claude is set for this task; this project stays on your machines, so Gemma 12B is used"), else the plain result; a last guard in `LLMClient.generate_text` and the server client catches a client built any other way; the Tests tab's Model line and Ask another model ▾ follow it; the book check's box on an online model adds "This sends all 31 chapters (about 92,000 words) to Claude, in about 217 requests."; the editorial letter on an online model asks once; unticked, every chosen model as before; the safety check lists the side file; no count rises

**The Companion** (asked for 29 Nov; decision 24, settled)
- [x] [D.15](pieces/138-D.15-the-companion-tests-apart-from-details.md) The Companion: tests apart from the chapter's details (M) — built 29 Nov (round 80), for review: the Companion's row of three views under its title line, This chapter · Whole book · Tests (4) (inner tabs 0 → 3, agreed; Tests greyed until a test is run; a run shows Tests; open_section and Open in the Companion go to the view that holds the section); each result a framed card (name and sign, a chip saying Scan, You or the model, ✕, what was read and when, a row per finding with Go to · Right · Not right at its end, a scan's "why ▸" foot holding its sentence and figure word for word); the newest open, two folded to a line, the rest behind Earlier ▸; Notes as you write and Reader's eye without an empty box or greyed buttons; the ribbon's Details reads Companion; nothing stored; sections 7, buttons 11 (15 with a note), write 12
- [x] [D.16](pieces/139-D.16-the-ai-sidebar-is-called-chat.md) The AI sidebar is called Chat (S) — built 29 Nov (round 81), for review: the toolbar's ✨ AI reads ✨ Chat ("Show or hide Chat (Ctrl+B)"), the folded strip ◀ A I + O reads ◀ C h a t ("Show Chat (Ctrl+\\)"), the tab and its title 💬 Chat; every sentence on screen that named the AI Assistant says Chat (the Interview's tips, a beat's ✨, Ask AI in the draft window, the empty outline, the outline-complete reply); words only: object names, settings, shortcuts and the harness's screen names unchanged; no count changed; the Planner's own 🤖 AI Assistant panel kept its name, and Ctrl+\\ was found never bound (both in section 3)
- [x] [D.17](pieces/140-D.17-the-chapter-outline-lives-in-the-planner.md) The chapter outline lives in the Planner (M) — built 29 Nov (round 82), for review: the sidebar's 📋 Chapter Outline tab went; its beats are Write ▸ Planner ▸ Events, shown once as cards (tick, edit title and text in place, ↑ ↓ and drag, × asked first, ✨ into Chat, select, 📝 Source), each with its event's arc stage and place; the Planner's rows stay hidden as its record and follow the cards (`src/ui/planner_outline.py`); the main window's `outline_panel` is the open chapter's cards, so the chat's outline and writer modes work as before; the chat's "outline tab" opens Planner ▸ Events; the Planner's conversation is 🤖 Ask about the plan ▶; nothing stored changed; Planner 8 / 0 / 2 / 5 unchanged, `outline` retired (questions in section 3)
- [x] [D.18](pieces/141-D.18-chat-joins-the-side-panel.md) Chat joins the side panel, and the separate sidebar goes (M–L) — built 29 Nov (round 83), for review: Write's side panel is Planner · Feedback · Companion · Chat; on every other screen (and on Write with no chapter open) the same panel shows Chat alone at the window's right edge; one chat, moved between them, never rebuilt, so its conversation, mode, typing and scroll stay; a reply while Chat is out of sight marks the tab "Chat •"; Ctrl+B and ✨ Chat show the panel at Chat or hide it, Ctrl+\\ (now bound) shows and hides the panel as ◧ Panel does, and every "open in Chat" (✨ on a beat, Ask About This, 🎤 Interview…, Ask AI in the draft window, a voice command, the Prose Profile's ask) opens the panel at Chat (`src/ui/chat_side.py`); the separate sidebar (its container, tab and folded strip) is gone; nothing stored (the old sidebar's width was never saved); the chat's focused-beat reply now reaches the Planner's row, so a save keeps it (it used to be undone); side panel tabs 3 → 4 (agreed), assistant 8 unchanged (questions in section 3)
- [x] [D.19](pieces/142-D.19-reviews-results-in-the-companion.md) Review's results in the Companion (M) — built 30 Nov (round 84), for review: the Companion's third view is called Results and holds Review's cards above the Tests cards; 🔍 Analyze ▾'s six reports still run and are kept and rated in the Critique, but you stay on Write with a card under way (Cancel is the Critique's Stop), then the report's first five findings with Go to, Right · Not right where the Critique has them (one count), "and N more ▸" and Open in the Critique ▸; a failure or a cancel leaves one sentence and Try again; no model: the scan's result or "needs a model" with Change…; a kept report current for the chapter comes back folded; Style issues panel… and Check consistency… show their first five findings as a card with Open the full list ▸ (the Next fixes stepper, the Consistency check box); Shift held on any of these entries does what it did before; Critique this chapter (all reports) unchanged (`src/ui/review_cards.py`); nothing stored; no count changed (Review 3 buttons, 22 menu items; questions in section 3)
- [x] [D.20](pieces/143-D.20-the-companion-beside-chat-on-every-screen.md) The whole side panel on every screen (M) — built 30 Nov (round 85), for review: beside Plot, Characters, World, Revise and the rest (and with Write in its own window) the side panel reads Planner · Feedback · Companion · Chat, on the tab last used; it is the open chapter's own panel, moved into the box at the window's right edge and back, never copied (one Planner, one Feedback, one Companion, one chat), so a Planner edit there is the chapter's and survives save and reopen, and Feedback's and the Companion's Dismiss, Right · Not right and Keep write the stores they always wrote; a line above the tabs names the chapter last open in Write in the kind's words with Change ▾ (the chapters; opens one without leaving the screen); with no chapter open, Planner and Feedback say "Open a chapter here, or in Write" and the Companion shows Whole book from the project; Go to, Read it aloud, Accept, Insert and Fix all open Write on that chapter first (or as Fix all's change lands) and act through the editor's one path, Ctrl+Z taking them back (`src/ui/panel_away.py`); another screen in its own window says where the panel is; the box is 340 px at its narrowest so the Planner no longer scrolls sideways; nothing stored; the panel away from Write 1 tab → 4 (asked for), no other count changed (questions in section 3)
- [x] [C.11](pieces/123-C.11-senses.md) Senses (S; a model adds a little) — built 29 Nov (round 71), for review: 🎬 Scene ▾ ▸ Senses (📄 Passage ▾ in a true story) on the highlight or the scene at the cursor; P.2b's word lists in the narration: a bar per sense, never used here, the paragraphs' strip, the words with Go to; Compare with the whole manuscript when asked, kept in memory only; prompt 21 in its own module takes figures of speech out of the counts; information, not a note; nothing stored in any tier; no count rises
- [x] [C.12](pieces/124-C.12-whose-narration.md) Whose narration? (S; a model adds to it; needs C.4) — built 29 Nov (round 73), for review: 🗣 Voice ▾ ▸ Whose narration? (greyed with what it needs until two narrators have planned chapters) on the highlight or the scene at the cursor and eight passages spread through the narrators' chapters, the dialogue and the names removed; the scan by the measured telling from each narrator's other chapters (20 of 48 on published novels, chance 17); C.4's card, figure, Try it yourself and Keep the score; prompt 15 in its own module; a model's reading kept, a scan's only on Keep the score; no count rises
- [x] [C.13](pieces/125-C.13-say-it-aloud.md) Say it aloud (S; no model) — built 29 Nov (round 70), for review: 🗣 Voice ▾ ▸ Say it aloud (🗣 Say it aloud in a true story) on the highlight or the scene at the cursor; F.5's five checks for the ear, ticked or not, on a Novel's spoken lines (☐ Read the narration too, for an audiobook) or a script as heard; each line that trips with Go to and its time aloud, the longest without a breath, per speaker; Right · Not right in the ear check's own counts; no model, nothing stored; no count rises
- [x] [C.14](pieces/126-C.14-check-against-the-facts.md) Check against the facts (M; a model adds to it) — built 29 Nov (round 72), for review: 🎬 Scene ▾ ▸ Check against the facts (after Who knows what) on the highlight or the scene at the cursor, against the earlier chapters' facts and the pages of those named; the book check's current Continuity shown with no call; the scans Differs from their page (7 of 8 planted, 2 false) and Touches a fact (6 of 12); prompt 16 in its own module: Goes against with the fact's own words, This passage establishes (never written to the style sheet); hidden in a true story; no count rises
- [x] [C.15](pieces/127-C.15-hook-and-opening.md) Hook and opening, on a passage (S; a model adds to it) — built 29 Nov (round 74), for review: 👁 Reader ▾ after 🎬 Scene ▾ (Cold read moved into it) ▸ Hook and opening on the highlight or the open chapter's first 300 words (a script's first 30 seconds); the first sentence and the Opening pages' own scans (8 of 16 placed, 12 of 18 look-backs, 4 false); prompt 17 in its own module; the Opening pages' current reading shown with no call; nothing toward readiness; no count rises (⇄ Change… wraps at 1024 × 600 with Details open: section 3)
- [x] [C.16](pieces/128-C.16-pacing-and-tension.md) Pacing and tension, on a passage (S; a model adds the tension) — built 29 Nov (round 75), for review: 👁 Reader ▾ ▸ Pacing and tension ("Pacing" in an article, no model asked) on the highlight or the scene at the cursor; the measures in every tier beside the chapter's, the manuscript's and the genre's (seconds for a script); the tension curve's current reading of whole scenes with no call, else prompt 18 in its own module per paragraph on the curve's 1 to 5 (not 0 to 5: section 3); Open the tension curve; nothing toward readiness; measures never stored; no count rises
- [x] [C.17](pieces/129-C.17-reader-engagement.md) Reader engagement, on a passage (S; a model adds to it) — built 29 Nov (round 76), for review: 👁 Reader ▾ ▸ Reader engagement on the highlight or the scene at the cursor; the scan of where a reader may drift (the Opening pages' and the Overly descriptive scans, each shown at two in five) and what the text shows; prompt 19 in its own module (held, drifted, skimmed; Best; Lost me; Pull); the book check's pull beside when its digest is current; one reader's view on every card; Copy for a reader; Open Reader's pull; nothing toward readiness; no count rises
- [x] [C.18](pieces/130-C.18-setups-and-payoffs.md) Setups and payoffs, on a passage (M; a model adds to it) — built 29 Nov (round 77), for review: 👁 Reader ▾ ▸ Setups and payoffs on the highlight or the scene at the cursor; the scan of names and things followed through the other chapters (Returns here and Comes back later shown; Only here below two in five, not shown); the chapter outline's setups and payoffs shown with no call when current; prompt 20 in its own module (Sets up, Pays off) given the earlier setups not yet paid off; the app looks ahead (returns in chapter N, or a question with Meant); G.18's promises in a series; Open Setups never paid off; nothing toward readiness; no count rises

**The design pass: Nocturne (phase N, added 30 Nov 2026; decision 26), in four phases**

*Phase 1. Foundation*
- [x] [N.1](pieces/150-N.1-the-themes-tokens-with-light-kept.md) The theme's tokens, with Light kept (M) — built 30 Nov (round 101), for review: `src/ui/theme.py` (two tables of 164 tokens), View ▸ Theme ▸ Nocturne / Light (next start), `harness --theme`, a contrast report (Light 2,419 texts under 4.5 : 1, Nocturne 357)
- [x] [N.2](pieces/151-N.2-fonts-and-the-type-scale.md) Fonts and the type scale (S–M; needs N.1) — built 30 Nov (round 102), for review: `src/ui/fonts.py`, `assets/fonts/` (1.7 MB, SIL OFL), large and compact size sets
- [x] [N.3](pieces/152-N.3-the-shared-parts-in-nocturne.md) The shared parts in Nocturne (M; needs N.1, N.2) — built 30 Nov (round 103), for review: `styles.NOCTURNE_PARTS`, the kit's parts, `src/ui/ui_parts.py`
- [x] [N.4](pieces/153-N.4-colours-that-bypass-the-tokens.md) Colours that bypass the tokens (M, repeatable; needs N.1, N.3) — built 1 Dec (rounds 104, 105), for review: Nocturne's hard-to-read text 357 → 1 (allowed), now a harness problem; colours by hand only in seven data files

*Phase 2. The writing desk*
- [x] [N.5](pieces/154-N.5-the-window.md) The window: main tabs, menus, the status line, the chapters list (M; needs N.3, N.4) — built 1 Dec (round 106), for review: the list's card and goal bar, figures in mono, the list beside every screen from 1280 px (Nocturne)
- [x] [N.6](pieces/155-N.6-write-the-page-the-ribbon-flags.md) Write: the page, the ribbon, flags, the hover card (M; needs N.5) — built 1 Dec (round 107), for review: the white sheet with rounded corners (corners in Light too), paper colours on the page, the centred column, the line above the page, the ribbon in one row
- [x] [N.12](pieces/161-N.12-icons-in-place-of-emoji.md) Icons in place of emoji (M, repeatable; both themes; after N.6, the writer, 1 Dec) — built 1 Dec (round 108), for review: "WritingAid Icons", a font of 136 Material Symbols glyphs listed after every text family, so every emoji on a button, label, tab, menu or tree row draws as a line icon in the text's colour, in both themes; no word, saved file or prompt changed; typographic signs, the coloured status circles and emoji on the page stay as they were
- [x] [N.7](pieces/156-N.7-the-side-panel-and-the-improve-window.md) The side panel's four tabs and the Improve window (M; needs N.5) — built 1 Dec (round 109), for review: the Companion's three views as a segmented control, Chat's messages as blocks and its fields dark, Feedback's notes as cards, the Planner's outline box without its orange edges, the Chapter Arc in violet, before-and-after on the diff washes; Light unchanged; the section count stays after the title (question in the checklist)

*Phase 3. The other screens*
- [x] [N.8](pieces/157-N.8-revise.md) Revise: Critique and the scorecard, Prose Profile, Attributions (M; needs N.3, N.4) — built 1 Dec (round 111), for review: in Nocturne the scorecard's cells are chips with a dash where nothing was checked, each column's stage in small capitals in its colour, the headline, ribbon and table in cards with a share bar over a legend of dots, "Detailed critique"'s groups side by side from 1200 px, large titles on the three screens, Prose Profile's targets and "This chapter" side by side, Attributions without its gaps; Light unchanged; no band and no stat tiles (questions in the checklist)
- [x] [N.9](pieces/158-N.9-story.md) Story: Plot, Characters, World (M; needs N.3, N.4) — built 1 Dec (round 115), for review: Plot's sections as cards, the chart in the acts' colours with its points and plates, the tabs as pills, the events under "● ACT I" two across; Characters with its title and each role under the name; World with its heading and no white box; every card's title inside it (the shared style); Light unchanged
- [x] [N.10](pieces/159-N.10-publish-and-studio.md) Publish and Studio (M; needs N.3, N.4) — built 1 Dec (round 116), for review: Publishing's list as cards and its title-page details under the route when narrow (a fix in both themes), Visuals' settings and gallery side by side with the picture first, the Video Studio's tools on one card; Light otherwise unchanged
- [x] [N.11](pieces/160-N.11-settings-and-the-remaining-windows.md) Settings and the remaining windows (M, repeatable; needs N.3, N.4) — built 1 Dec (round 118), for review: Settings' page list as the mock, the launcher's title, the interview's white bubble dark; every other window already in the look

*Phase 4. Finish*
- [x] [N.14](pieces/165-N.14-prose-profile-as-the-mock.md) Prose Profile, rebuilt as the mock, with its missing features (L; asked for 2 Dec; before N.13) — built 2 Dec (round 119), for review: four figures, Project and scope, Point of view, Comparable authors and Do not write (written only when used, passed to the prompts), the radar, Against your voice, Notes on this chapter; both themes
- [x] [N.13](pieces/162-N.13-the-sweep-and-nocturne-becomes-the-look.md) The sweep, and Nocturne becomes the look (M, repeatable; last) — built 2 Dec (rounds 120 and 125), for review: Nocturne by default, the guard over every file, the differences from each mock in the Outcome, Nocturne pictures in `docs/design/screens/`, the writer's three projects checked safe

*After the design pass*
- [x] [W.1](pieces/164-W.1-world-check-in-the-chat.md) World check in the chat (L; asked for 1 Dec) — built 2 Dec (round 121), for review: the request in the chat, the no-model findings, the chosen model's reading one record at a time, cards with Fix the record (Undo), Fix the text, It's intended, Talk it through
- [x] [N.15](pieces/166-N.15-video-studio-as-the-mock.md) Video Studio, arranged as the mock, with the board kept (L; asked for 2 Dec) — built 2 Dec (round 122), for review: Studio · Board, the preview played in place, the prompt edited in place, the inspector, the strip of short scene cards (drag to reorder, asks when the board branches), More ▾ holding the second row; not built: the time ruler and the audio and beat lanes; second session 2 Dec (round 127): the running-time ruler, the sound lane and the beat lane under the strip; Visuals' gallery as a grid of picture cards (question 3 (f), N.10); the chat's changes tried on the server, 7 of 7, one routing fault fixed
- [x] [N.16](pieces/167-N.16-characters-and-world-as-the-mocks.md) Characters and World, rebuilt as the mocks (L, repeatable; asked for 2 Dec) — built 2 Dec (round 123), for review: Characters with search, pictures, header strip, jump row and tagged cards; World's dropdown with counts, elements as cards, the chosen one read beside the list with Edit…; no count rose
- [x] [A.1](pieces/168-A.1-the-chat-can-change-what-the-screens-can.md) The chat's agents keep working with the rebuilt screens, and reach what they could not (asked for 2 Dec) — built 2 Dec (round 124), for review: one table of tests over the rebuilt screens (two faults fixed: a stale character page undoing a chat rename, World losing its choice); new chat changes for the Prose Profile, scenes, the chapter's plan and removing (asks first), each with Undo; "what can you change?"; round 126: typing in Story Planning kept when the chat changes the outline (A.1 (c))
- [x] [L.9](pieces/169-L.9-local-models-set-up-as-cline.md) Settings ▸ Local Models set up as Cline (asked for 2 Dec) — built 2 Dec (round 128), for review: the short list (13 rows here instead of 17; Show every model brings back the rest) with each model's uses; Add a model… (OpenAI-compatible server with List models, or Hugging Face then downloaded) and Remove (asks first); Context window, Max input tokens and Max output tokens per model, kept to by `context_budget` (a model on this computer starts at 32,768 and 8,192, so nothing sent today is cut); Per-Task Models' lists unchanged (question L.9 (a)); round 129, your answers: the context of a model on this computer fitted to its memory from the model's own shape, warnings when memory or disk may be too little (asks before such a download), servers' models not fitted and their figures yours, Per-Task Models' lists short with More models…
- [x] [N.17](pieces/170-N.17-settings-simplified-and-the-daily-target.md) Settings simplified as the mocks, and the daily target (asked for 2 Dec) — built 2 Dec (round 130), for review: AI & Privacy, Connections & Keys, Local Setup, Your Data, Task Routing; Images & Art, Voice & Audio, Writing Tools, Knowledge Bases (Training Data with Your Details, and AI Features with Language, share a page; every old name still found by "Filter settings…"); Test Connection left, Discard Changes and Save & Apply right; Your computer's readiness on Local Setup; the Daily target box first on Writing Tools and the DAILY TARGET card (71%, bar, 1,420 / 2,000 words) under the chapters list in Light and Nocturne; the mock's reasoning cards, air-gapped switch, Privacy Guard and status line not built (nothing in the app behind them); no count rises; round 131, as you asked: **Models** (one list of the models on this computer, your OpenAI-compatible servers and online models, with Add OpenAI-compatible…, Add online model…, Use as main model, Remove; Model Settings and API Keys folded inside) and **Local Setup** (readiness, a card per model with its own Download: Gemma 4, Cydonia, Skyfall by default; Add a Hugging Face model…; the Hugging Face key underneath; the old page folded inside), driving the dialog's own controls so Save is unchanged
- [x] [N.18](pieces/171-N.18-one-models-page-in-both-settings-windows.md) One Models page, in both Settings windows (asked for 2 Dec) — built 2 Dec (round 132), for review: Write's Settings had changed (the app needed a restart; a fallback now says so); in both windows one Models page as the mock settings_local_model: readiness, one list (main first, then here, servers, Claude · ChatGPT · Gemini always, then Gemma 4 · Cydonia · Skyfall to download) with Download, Use as main model or Add its key… on each card and its settings opening under it, Add a model… (Hugging Face, OpenAI-compatible, online), the Hugging Face key underneath, the old pages whole in More model settings; the launcher's tabs 4 → 3 and its buttons 2 → 15 (the list's own, as asked; screens_baseline.json noted); round 133: each task's list (Task Routing, the launcher's Per-Task Models, Every task) offers what Models has ready (downloaded models, servers, online models with a key; More models… for the rest; a task's own choice kept), from the open Models page or else the saved settings; round 134: added models saved under their names (online models gain Name, Description, Good for; a model name not in Write's fixed online list is no longer dropped on Save; the model server's card and the task lists use the names); round 135: the launcher's settings and Write's are one (`shared_settings`): the models, keys, server and local model live in the launcher's file, Write reads them from there and its Save writes them there, each window reads again on opening, the newer file wins the first time they meet, and one Hugging Face token (the keychain first) shows in both
- [x] Windowed on a Mac (asked for 2 Dec, round 136, no brief): `src/ui/window_start.show_windowed` opens Write, the Training Studio and the Model Hub (and `--writer`) on the launcher's screen at its free area less 8 points each side, never maximized or full screen, its frame checked once shown; other systems unchanged; `tests/test_window_start.py` (5)
- [x] [A.2](pieces/172-A.2-large-models-read-the-whole-manuscript.md) Large models read the whole manuscript (asked for 2 Dec) — built 2 Dec (round 137), for review: `chat_room` (the budgets times the model's room over 16,000 tokens, at most 12; the tools for the message; the rules with the model's figures; rounds 4 plus the multiplier, at most 12), `manuscript_tools` (`<manuscript_map>`, `<read_chapter>` in parts, `<find_in_manuscript>`), the lookup loop compacting each round through `chat_fit`; a model of 16K or less, or of unknown size, as before; not tried with a real model
- [x] [A.3](pieces/173-A.3-web-research-from-the-chat.md) Web research from the chat, and the list of changes (asked for 2 Dec) — built 2 Dec (rounds 138, 139), for review: public pages only (never this computer or the home network), text up to 2 MB, no web tools for a project kept on your own machines; World ▸ Encyclopedia entries with their source and Undo; "Changes made (n)" with "Not changed" apart, under every reply, Write mode's creations and typed requests; not tried with a real model
- [x] Saving never stops on a closed box (reported 2 Dec, round 140, no brief): "Failed to save project: wrapped C/C++ object of type QLineEdit has been deleted" after editing a character and removing another; not reproduced; `save_guard.collect` gathers each screen on its own (a screen whose box is gone keeps its last state, said in the status bar and the console with file and line), and removing a character lets its page go; `tests/test_save_guard.py` (4)
- [x] [A.4](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) Tiers and the adapter's frame (M) — built 2 Dec (round 141), for review: `model_tier` (none, small, mid, large, frontier; your own tier per model in Settings ▸ Models, kept with its limits), `adapter.plan` (the tier and the model; prompt, rules, tools and context still the feature's own: the prompts sent are byte for byte the same on every tier), Disable all AI on every route, a model's failure never shown as an answer, leaked tokens cleaned once in `generate_text`, one parameter parser; found: a server could stand in for itself (fixed), the launcher's Settings did not save a model's limits (fixed)
- [x] [A.5](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) The tool registry and safe changes (L) — built 3 Dec (round 142), for review: every change a chat reply makes undone by one Undo, asked first for merges, deletions, outline rebuilds, multi-field updates and after any web page; unreadable blocks said, not claimed; `tool_registry` (14 tools; one forgiving reading; empty and self-closing tags; documentation by tier: a small model gets about a fifth of the old block; caps on calls, repeats and result size; one repair round); private values kept out of lookups and web searches in code; every redirect hop checked; "Add or Skip" no longer promised
- [x] [A.6](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) The prompt bank and house rules (L) — built 3 Dec (round 143), for review: `prompt_bank` (a version per tier; the general chat prompt: small about 3,000 characters, mid about 6,000, large and frontier as before, 23,600), the preview showing the prompt that is sent (it showed an older Write prompt), `house_rules` (nine rules, short for small and mid, full for large and frontier, on every chat request and the Rephrase window: no inventing, private details, the kind's words, your spelling, your do-not-write list, quoting, notes not rulings, tags as shown, your voice)
- [x] [A.7](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) The context plan (M–L) — built 3 Dec (round 144), for review: the chat's gathered context by the model's tier (today's amounts are mid's; small half, large twice, frontier three times), read without building the model; what the message names comes first; the critique reads the whole chapter (up to 12,000 words) on large and frontier; the do-not-write list and chapters cited but not read checked after the reply, as notes
- [x] [A.8](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) With no model (M) — built 3 Dec (round 145), for review: the chat answers from the project (a chapter, an entry, a phrase found, the map); Rephrase uses the Python rewrite when no model is on this computer; the local model stands in when there is no key; the export summary exports in full; Personality is counted from the text and your notes; the planner's outline from the text marks where each part begins; the long-form writer shows the chapter's plan and writes nothing. Each says no model made it
- [x] [A.9](pieces/174-A.4-the-ai-adapter-prompts-tools-rules-context-by-tier.md) Measured on each tier (M) — measured 3 Dec (round 146): the general chat on a small (Qwen 2.5 7B) and a mid (Gemma 4 26B) model on this computer and your server's model (large); the new prompts kept on all three (small: rules 15 of 15 against 13, in a third of the time); a small model now gets the tags only when asked to add something, a tenth house rule, and a tag missing its ">" is mended; then 3 Dec (round 147) Rephrase, Write mode and the passage critique, with and without the house rules, on the same three models: kept on every one; the passage critique now sends its rules. No frontier model, as asked. The chapter Critique reports are not measured (section 3 asks)
- [x] [A.10](pieces/175-A.10-chats-kept-sized-and-asked-in-the-chat.md) Chats kept, sized and asked in the chat (asked for 3 Dec) — built 3 Dec (round 148), for review: `chat_confirm` (the questions in the chat), `chat_sessions` and `chat_sessions_ui` (the chats, New, Delete, Compact, the green figure, compacting and continuing); call lines in `main_window.py`
- [x] [A.11](pieces/177-A.11-write-mode-and-the-long-form-writer-made-safe.md) Write mode and the long-form writer made safe, with tests (M) — built 4 Dec (round 151), for review: `writer_json`, `go_ahead`, `writer_insert`, `writer_state`, `research_once`; call lines in `main_window.py`; 19 of its window tests fail on the old code
- [x] [A.12](pieces/178-A.12-the-made-up-project-for-drafting.md) The made-up project every drafting piece tests on (S–M) — built 4 Dec (round 151), for review: `benchmark/drafting/` (Kidnapped and Emma), `tests/drafting_project.py`
- [x] [A.13](pieces/179-A.13-what-is-known-and-what-is-missing.md) What is known about a chapter and what is missing (M–L; needs A.12) — built 4 Dec (round 151), for review: `draft_brief`, `draft_gaps`; `lookup_chapter` gives people, places and time
- [x] [A.14](pieces/180-A.14-what-must-be-fixed-first.md) What must be fixed first (M; needs A.13) — built 4 Dec (round 151), for review: `draft_blocks` (stops and notes, the stored book check read, never run)
- [x] [A.15](pieces/181-A.15-the-chat-can-save-what-it-learns.md) The chat can save what it learns (M) — built 4 Dec (round 151), for review: `plan_changes`; `update_chapter_plan` widened, `update_promise`, `update_tension`, `update_theme`; a new character keeps its story fields
- [x] [A.16](pieces/182-A.16-the-writers-own-words.md) The writer's own words (M; needs A.12) — built 4 Dec (round 151), for review: `drafted_text` (`<project>.drafted.json`, `own_words`, `voice_ready`); one call line records every Write-mode and long-form insertion
- [x] [A.17](pieces/183-A.17-voice-for-a-draft.md) Voice for a draft, and machine-prose habits (M–L; needs A.16) — built 4 Dec (round 151), for review: `draft_voice` (the match, the lexicon, the voice brief), `ai_tells`; a passage needs 400 words; the lines are 5,000 and 14,000 of the writer's own words
- [x] [A.18](pieces/184-A.18-checks-for-a-fresh-draft.md) Checks for a fresh draft (M; needs A.13, A.17) — built 4 Dec (round 151), for review: `draft_checks` (the design's table, the five chapter-so-far checks, own lines, favourite words leaned on, flat sentences)
- [x] [A.19](pieces/185-A.19-measured-early-does-a-rewrite-move-the-voice.md) Measured early: does a rewrite move the voice, and how much to write at once (S–M; needs A.17, A.18) — measured 4 Dec (round 151): a rewrite with the voice's named differences moved beats away more often than nearer (server, instructions only, 3.75 to 5.56), so the engine never revises for the voice alone; a beat at a time on every tier (two at once left the second thin, the whole chapter stopped after two beats); three versions on the server and this computer (fixes left 1.63, 0.95, 0.63 on the server). Gemma 4 26B and the server's model; no frontier model
- [x] [A.20](pieces/186-A.20-the-drafting-session.md) The drafting session kept beside the project (S–M) — built 4 Dec (round 151), for review: `draft_session` (`<project>.drafting.json`, made only when a session is saved; the gate `may_draft`; a changed plan sends the session back)
- [x] [A.21](pieces/187-A.21-the-questions-and-the-payoff.md) The questions and the payoff (L; needs A.13 to A.15, A.20) — built 4 Dec (round 151), for review: `draft_interview` (rounds of questions by tier, no cap, a third asking as choices, "go on" when nothing essential is open), `draft_payoff` (eight rules, each a question; up to three candidates)
- [x] [A.22](pieces/188-A.22-ideas-the-outline-and-the-approval.md) Ideas, the outline and the approval (L; needs A.21) — built 4 Dec (round 151), for review: `draft_ideas` (seven kinds; dropped when worn, repeated, resting on nothing or spending the plot), the outline and its checks in `draft_engine`, "What I am about to write"; `plan_changes` replaces the Planner's beats on agreement
- [x] [A.23](pieces/189-A.23-the-draft.md) The draft: write, check, revise, read, carry back (L; needs A.16 to A.22) — built 4 Dec (round 151), for review: `draft_engine` (the gate before every beat, versions, at most two revisions, the running record, the chapter pass and the report, `land` as a new revision), `draft_running`, `draft_carry`, `draft_habits`; the long-form tags are unchanged (question (g))
- [x] [A.23b](pieces/193-A.23b-the-beat-window.md) The beat window: versions side by side, chosen and shaped (L; needs A.23) — built 4 Dec (round 151), for review: `beat_choice`, `src/ui/beat_window.py` (two panes, two tabs under 900 points, the bar, "Use this ¶", Accept this beat); 14 buttons, added to the baseline
- [x] [A.24](pieces/190-A.24-the-chat-ties-it-together.md) The chat ties it together (L; needs all above) — built 4 Dec (round 151), for review: `draft_intent`, `src/ui/draft_chat.py`, `draft_worker`; three call lines in `main_window.py`; typed only, nothing new on screen; "outline the rest of the story" is said to be not built
- [x] [A.25](pieces/191-A.25-measured-on-each-tier.md) Measured on each tier, and the prompts corrected (M; needs A.24) — measured 4 Dec (round 151): three runs (the server's model twice, Gemma 4 26B once); every safeguard held on each (no prose before Write it, no draft with a must-have missing, every planted gap, clash and flat payoff raised); six corrections from the figures (long outcomes are notes, the voice not listed as failing, more room for a beat, the plan's titles kept, a part of a known place known, the ending at the payoff's beat); after them the server's outline passed first time and its draft was 2.70 from its writer against 3.75 from the other. The hand counts on twenty were not done
- [x] [A.26](pieces/192-A.26-drafts-kept-as-training-data.md) Drafts kept as training data (M; needs A.23, A.24) — built 4 Dec (round 151), for review: `draft_capture` (only while data collection is on; every row neutral; your revisions picked up at save; private terms taken out); `draft_revision` counts as your voice, `long_form` does not; the two export filters in code only (section 3 asks)
- [x] [A.37](pieces/205-A.37-a-plan-told-in-the-chat-updates-the-chapters-plan.md) A plan told in the chat updates the chapter's plan (M; a fault the writer met; **build before A.27**) — built 4 Dec (round 153), for review: `plan_told` (seen in code with no length cap; read on the Plot model, only the writer's words; the plain way with no model), `src/ui/plan_told_ui.py` (put in the chapter's plan with Undo; Replace them · Add to them · Leave the plan when it holds something; a new chapter's JSON for one that exists asked about instead); two call lines; `prompt_bank` gives small models the tags for "plan"
- [x] [A.38](pieces/206-A.38-a-chapter-asked-for-in-the-chat-is-written-whole-into-the-chapter.md) A chapter asked for in the chat is written whole, into the chapter (L; faults the writer met; **build after A.37, before A.27**) — built 4 Dec (round 153), for review: `model_room` (sized to the model, a cut reply carried on or ended at a whole sentence), the slip of "chapter" read, `draft_replies` (typed answers to every link; the choices said again in words), an unfinished chapter never called done, the finished draft put in an open empty chapter at once, `reply_room` (a cut general reply said with Go on; a story passage offered to the chapter)
- [x] [A.39](pieces/207-A.39-the-story-so-far-kept-and-given-to-the-model.md) The story so far, kept and given to the model (M; **build after A.38, before A.27**) — built 4 Dec (round 153), for review: `story_so_far` (`<project>.story.json`, made only when asked; the Book check model or plain rules; stale when the chapter changes; the writer's corrections kept), given to the drafting brief and the told plan; `src/ui/story_so_far_ui.py` (seen, corrected and read again in the chat; asks before reading every chapter)
- [x] [A.40](pieces/208-A.40-the-best-way-to-write-a-beat-measured-then-used.md) The best way to write a beat, measured and then used (L; needs A.38; **build after A.39, before A.27**) — built and measured 4 Dec (rounds 153, 154), for review: `draft_way` (the ways as data; the engine and `draft_ask` take one), `scripts/measure_ways.py`; continue won on the server's model, nothing beat the noise on Gemma 4, so the mid tier keeps today's way until you read the pairs (section 3)
- [x] [A.27](pieces/195-A.27-the-made-up-chapter-with-planted-faults.md) The made-up chapter with planted faults (S; needs A.12) — built 4 Dec (round 154), for review: `tests/drafting_project.py` gains chapter 5 with eight planted faults (`faulted_chapter`, `PLANTED`, `critique_report`); nothing in `src/`
- [x] [A.28](pieces/196-A.28-the-critique-as-notes.md) The critique as notes: each with its passage found in the chapter (M–L; needs A.27) — built 4 Dec (round 154), for review: `revise_notes` (the critique, readiness, promise check and Improve as notes, each passage found exactly, near, or said lost; kept per chapter when a critique finishes), `revise_prompts`; nothing on screen
- [x] [A.29](pieces/197-A.29-changes-and-the-session-kept-beside-the-project.md) Changes and the session kept beside the project (M; needs A.28) — built 4 Dec (round 154), for review: `revise_changes` (the changes between two texts, found again after edits), `revise_session` (`<project>.revising.json`, written only when a revision starts; an unreadable file never written over); nothing on screen
- [x] [A.30](pieces/198-A.30-changes-highlighted-accepted-put-back-rewritten.md) Changes highlighted in the chapter: accepted, put back, rewritten (L; needs A.29) — built 4 Dec (round 154), for review: the revised text is a new AI draft, not main (decision 30); `revise_draft`, `src/ui/revise_marks.py`, `revise_review.py` (the side-by-side view's AI pane with Accept · Put back · Rewrite… · Next · More ▾ · Make it the main draft); five call lines
- [x] [A.31](pieces/199-A.31-the-revision-rules-and-the-engine.md) The revision rules and the engine (L; needs A.28 to A.30) — built 4 Dec (round 154), for review: six revision rules in `house_rules`; `revise_engine` (the plan, three versions a passage, the checks, the seven flow checks, one join request, `land`)
- [x] [A.32](pieces/200-A.32-measured-early-does-it-leave-the-rest-alone.md) Measured early: does it leave the rest alone (S–M; needs A.31) — measured 4 Dec (round 154), for review: `scripts/measure_revise.py` on Gemma 4 and the server; the paragraph alone is the right passage; the hands-off check corrected for notes about a whole paragraph (changed outside a note 44% → 8% on the server)
- [x] [A.33](pieces/201-A.33-going-over-the-critique.md) Going over the critique (M–L; needs A.28, A.29) — built 4 Dec (round 154), for review: `revise_talk` (the notes a few at a time, the major ones first; every reply form; a note changes only by the writer's words)
- [x] [A.34](pieces/202-A.34-the-chat-ties-it-together.md) The chat ties it together (L; needs A.28 to A.33) — built 4 Dec (round 154), for review: `revise_intent`, `src/ui/revise_chat.py` (Start · Not now to the changes to decide; stop and go on; refuses beside an open drafting session); one call line
- [x] [A.35](pieces/203-A.35-the-tools-and-the-critiques-button.md) The tools and the Critique's button (M; needs A.34) — built 4 Dec (round 154), for review: `revise_tools` (five tags; the four that change something asked under the reply), `src/ui/revise_tools_ui.py`, `revise_entry.py` (**Revise from this critique…** beside Export to File; critique buttons 6 → 7, agreed in decision 30)
- [x] [A.36](pieces/204-A.36-kept-as-training-data-and-measured-on-each-tier.md) Kept as training data, and measured on each tier (M; needs A.34, A.35) — built and measured 4 Dec (round 154), for review: `revise_capture` (only while collection is on; neutral; private terms out; your rewrites as your voice); the whole path from the model's own critique: about half the planted faults found; Gemma's revision moved the chapter away from its writer (said first in the report)
- [x] [A.41](pieces/210-A.41-the-passage-the-writer-means.md) The passage the writer means (M; needs A.27, A.31) — built 5 Dec (round 156), for review: `passage_ref` (a selection widened to whole sentences, a quote, a place said plainly, a beat, or a description, sure or asked; never the whole chapter for a description that matches nothing); nothing on screen
- [x] [A.42](pieces/211-A.42-the-passage-in-hand.md) The passage in hand: shown, kept, and given to the model (M; needs A.41) — built 5 Dec (round 156), for review: `src/ui/passage_hand.py` ("Working on …" with its link, a soft blue mark, kept until "done" or another chapter; the passage first in the prompt and never cut from a long chapter; Write mode sees the words it replaces); three call lines
- [x] [A.43](pieces/212-A.43-rephrasings-revisions-and-suggestions-of-a-passage.md) Rephrasings, revisions and suggestions of a passage (L; needs A.41, A.42, A.31) — built 5 Dec (round 156), for review: `passage_work` (its own rephrase prompt; A.31's engine unchanged for a revision; the passage critique for suggestions; every version checked, the rest left out with why; private terms out; stops between requests)
- [x] [A.44](pieces/213-A.44-offered-under-the-reply-changed-in-the-open-draft.md) Offered under the reply, changed in the open draft (L; needs A.42, A.43, A.30) — built 5 Dec (round 156), for review: `src/ui/passage_chat.py` (the router, off the main thread, "stop"), `src/ui/passage_changes.py` (versions under the reply; Use · None · Open in Improve…; one Undo step; Accept · Put back · Rewrite… under the reply and on a right-click); `Session.in_place`; no new button
- [x] [A.45](pieces/214-A.45-the-models-tools-for-a-passage.md) The model's tools for a passage (S–M; needs A.44, A.35) — built 5 Dec (round 156), for review: `passage_tools` (`passage_in_hand`, `find_passage`, reads only); `propose_change` lands in the open draft when that chapter is open and no AI draft is under review (a chapter not open keeps A.35's new AI draft: see checklist section 3)
- [x] [A.46](pieces/215-A.46-kept-as-training-data-and-measured-on-each-tier.md) Passage work kept as training data, and measured on each tier (M; needs A.43 to A.45, A.36) — built 5 Dec (round 156), for review: `passage_capture` (used, not used, failed; a change's request kept for Accept, Put back, Rewrite…); `scripts/measure_passage.py`; the finder none wrong while sure in forty (constants unchanged); measured on Gemma 4 (three runs) and the server's model; Gemma 4 had ignored every temperature (mlx_vlm reads `temperature`, not `temp`), fixed app-wide; a rephrasing is no longer dropped for its passage's own tense
- [x] [A.47](pieces/216-A.47-the-models-pick-first-when-the-chat-asks.md) The model's pick first when the chat asks which passage (S; needs A.41, A.42, A.46) — planned and built 5 Dec (round 156, the writer's answer to A.46 (c)), for review: `passage_pick`; when the rules ask about a description, the chat's model is asked ("Looking for it…") and its pick listed first, marked "(the model's pick)", never taken without a click; asked for the sentence it means, Gemma 4 and the server's model each find 10 of 10 descriptions, and the right place is first in both asked cases on both (it was not offered before)
- [x] [A.48](pieces/218-A.48-the-genre-cards.md) The genre cards (L; needs nothing) — planned 6 Dec (round 157), built 6 Dec (round 158), for review: eleven cards (`src/data/genre_cards/*.json`), each with its promise, five conventions as questions with a known departure and a source, faults, three shapes, register lines, a short form and tension lines for a second genre; `src/data/genre_cards.py` reads the genres in the order typed (two at most), the writer's own cards from `~/.creativeos/genre_cards/` (never written); the lines the session was not sure of are listed in the Outcome; no model, nothing on screen
- [x] [A.49](pieces/219-A.49-what-the-writer-does-on-purpose.md) What the writer does on purpose (M; needs A.48) — planned 6 Dec (round 157), built 6 Dec (round 158), for review: **On purpose** under **Do not write** on Prose Profile (the same box; a Novel's buttons 1 → 2, as agreed; hidden for kinds that read no card); "Read as Gothic and Romance." under Genre with **What these expect…**, the cards' words in the chat, a break on purpose marked; matched by words, no model
- [x] [A.50](pieces/220-A.50-the-critique-reads-against-the-card.md) The critique reads against the card (M; needs A.48, A.49) — planned 6 Dec (round 157), built 6 Dec (round 158), for review: `src/ai/genre_prompt.py`; the four reports' `Genre:` lines (call lines), the passage and the editorial letter get the card's questions (the short card on a small model, none when the chapter needs the room); a note ending "(genre: Fair play)" is shown as the model's reading, made minor, and taken by a revision only when the writer names it (not "left", which the talk never offers: see the Outcome); byte for byte with no card
- [x] [A.51](pieces/221-A.51-outlines-and-ideas-with-the-genres-shapes.md) Outlines and ideas, with the genre's shapes (M; needs A.48, A.49) — planned 6 Dec (round 157), built 6 Dec (round 158), for review: payoff, ideas and outline prompts and the chat (through its house rules) get the promise, the owed moments and two shapes ("Often", "Also"); ideas ask for one "(a departure)"; an owed moment no beat holds is asked about once after an outline is agreed (**Yes, on purpose · Add a beat · Leave it**, at most two); "what does the genre usually owe?" answered with no model
- [x] [A.52](pieces/222-A.52-drafting-with-a-light-touch-of-genre.md) Drafting, with a light touch of genre (S; needs A.48, A.49) — planned 6 Dec (round 157), built 6 Dec (round 158), for review: at most 60 words (40 small) after the voice: the promise, the register line the beat matches, the **On purpose** lines, "The writer's voice, plan and rules come first."; the first part cut; Write mode and the long-form writer too; not rephrasing, revising or the passage's work
- [x] [A.53](pieces/223-A.53-measured-and-what-is-on.md) The genre cards measured, and what is on (M; needs A.50 to A.52) — planned 6 Dec (round 157), built 6 Dec (round 158), for review: three made-up chapters (`tests/genre_project.py`), `scripts/measure_genre.py`, run on Gemma 4 and the server (both mid); the critique stays on (no worse, no better: neither model named a planted fault either way); the outline and the draft are off (`genre_cards.OFF`): Gemma's outlines were more alike with the card (0.354 against 0.308) and its drafts a little further from the voice (4.749 against 4.583), though the server's drafts came much nearer (2.323 against 4.688); three chapters and one run cannot show the spread (checklist section 3)
- [x] [A.54](pieces/224-A.54-a-chapter-written-beat-by-beat-into-the-chapter.md) A chapter written beat by beat, into the chapter (L; needs A.24, A.37, A.40) — asked for and built 6 Dec (round 159), for review: `src/ai/beat_draft.py`, `beat_split.py`, `src/ui/beat_draft_ui.py`; one beat a request, one version, each into the chapter as it is done; long beats split first (by rule, no model); the chat's compaction offered by pop-up at three fifths; A.24's session unchanged ("Talk it through first", "with me")
- [x] [A.55](pieces/225-A.55-each-beat-asked-about-a-length-offered-and-the-joins.md) Each beat asked about, a length offered, and the joins (M; needs A.54) — asked for and built 6 Dec (round 160), for review: new `src/ai/beat_questions.py`, `beat_seams.py`, `scripts/measure_beats.py`; `beat_draft_ui.Writing` redone; on the made-up chapter 7, Gemma 4 wrote 2,436 and the server 2,660 words against 2,400 recommended, every beat ending whole, no summary endings, every join smoothed with nothing lost
- [x] [A.56](pieces/226-A.56-a-beat-reshaped-while-it-is-thought-through.md) A beat reshaped while it is thought through (M; needs A.55, A.15) — asked for and built 7 Dec (round 161), for review: new `src/ai/beat_reshape.py`, `scripts/measure_reshape.py`; `plan_changes` deletes beats and keeps the Planner's outline in step; Gemma 4 and the server each read 12 of 12 made-up replies right, neither changed the plan for a reply that was only an answer
- [x] [A.57](pieces/227-A.57-a-conversation-before-each-beat.md) A conversation before each beat (M; needs A.55, A.56) — asked for and built 7 Dec (round 162), for review: new `src/ai/talk.py` (shared), `src/ai/beat_talk.py`, `scripts/measure_talk.py`; on made-up replies Gemma 4 and the server each read 10 of 10 steps and caught 2 of 2 changes to the event; a change read where there was none: Gemma 0 of 6, the server 1 of 6
- [x] [A.58](pieces/228-A.58-a-conversation-before-the-chapter-is-revised.md) A conversation before the chapter is revised (L; needs A.57, A.33, A.34) — planned 7 Dec (round 162), built 11 Dec (round 168), for review: new `src/ai/revise_note_talk.py`, `src/ui/revise_note_chat.py`, `scripts/measure_note_talk.py`; state of the note read right 8 of 8 (server), 7 of 8 (Gemma 4), no refusal read as taken
- [x] [A.59](pieces/229-A.59-a-conversation-before-a-passage-is-revised.md) A conversation before a passage is revised (M; needs A.57, A.44) — planned 7 Dec (round 162), built 11 Dec (round 169), for review: new `src/ai/passage_talk.py`, `src/ui/passage_talk_ui.py`, `scripts/measure_passage_talk.py`; "leave it as it is" said of a faulted passage: 0 of 5 on both models
- [x] [A.60](pieces/230-A.60-the-beat-talk-knows-the-story-and-critiques-the-beat.md) The beat talk knows the story and critiques the beat (M; needs A.57) — asked for and built 7 Dec (round 163), for review: new `src/ai/beat_context.py`, `scripts/measure_talk_story.py`; on a made-up chapter with two planted faults (a beat repeating the chapter before, the sober captain drunk), read by hand: with the story the server caught 2, 1 and 2 of 2 over three runs, Gemma 4 1 of 2 (0 before the prompt named what to check); with the beat titles only, 0 or 1 of 2. Asked for help, both gave a plan of about 50 to 65 words, never prose
- [x] [A.61](pieces/231-A.61-a-draft-button-and-a-draft-already-there.md) A draft button, and a draft already there (M; needs A.54, A.55, A.44) — asked for and built 8 Dec (round 164), for review: new `src/ui/draft_choice.py`, `src/ui/draft_button.py`; kept pieces put back word for word by the code (`beat_draft.put_keeps`), not trusted to the model; Write's count unchanged (the button is beside Analyze ▾ on Review); 8 Dec answers: New draft or Wipe it, no beats planned in the chat first, a draft lost at a save fixed

**Phase J. One project, its subprojects** (asked for 10 Dec; decision 34; [subprojects.md](subprojects.md); in this order)
- [x] [J.1](pieces/232-J.1-the-project-as-the-title-its-subprojects-under-it.md) The project as the title, its subprojects under it (M; needs D.10, N.5, G.1) — planned 10 Dec (round 165), built 11 Dec (round 170), for review: new `src/ui/project_title.py`, `scripts/make_before_phase_j.py`, `tests/fixtures/before_phase_j/`; the title card on every project in both themes, a kind chip only where kinds mix, "＋ New subproject…"; nothing stored
- [x] [J.2](pieces/233-J.2-subproject-the-words-the-new-subproject-box-the-right-length.md) "Subproject": the words, the new-subproject box, the right length (M; needs J.1) — planned 10 Dec, built 11 Dec (round 171), for review: new `src/ui/subproject_words.py`; "subproject" in the sidebar's menus and boxes for every kind, names kept; the box asks the kind first; a subproject's length and title-page word follow its kind; nothing stored
- [x] [J.3](pieces/234-J.3-everything-follows-the-subproject.md) Everything follows the subproject (M; needs J.1) — planned 10 Dec, built 11 Dec (round 172), for review: new `src/ui/subproject_switch.py`; Publish follows a switch without a visit to Write; Characters and World are not touched; nothing stored
- [x] [J.4](pieces/235-J.4-groups-in-the-sidebar.md) Groups in the sidebar (S; needs J.1) — planned 10 Dec, built 11 Dec (round 173), for review: new `src/data/subproject_store.py` (the store later J pieces add to), `src/ui/subproject_groups_ui.py`; `<project>.subprojects.json` only once a group is made
- [x] [J.4b](pieces/270-J.4b-the-main-tabs-on-two-lines.md) The main tabs on two lines (S; needs J.1, J.3; the writer's request, decision 37) — asked for and built 11 Dec (round 174), for review: new `src/ui/screen_lines.py`; the project's four screens on a line of their own above the subproject's five; nothing stored
- [x] [J.5](pieces/236-J.5-a-plot-for-each-subproject-how-it-is-held-and-stored.md) A plot for each subproject: how it is held and stored (M; needs J.4; stored data) — planned 10 Dec, built 15 Dec (round 202), for review: new `src/models/subproject_plots.py`, `src/data/plot_store.py`; `<project>.plots.json` only once a subproject has its own plot
- [x] [J.6](pieces/237-J.6-a-plot-for-each-subproject-on-screen-and-for-every-reader.md) A plot for each subproject: on screen and for every reader (M; needs J.5, J.3) — planned 10 Dec, built 15 Dec (round 204), for review: new `src/ui/subproject_plot_ui.py`, `src/models/plot_reading.py`; nothing stored is new
- [x] [J.7](pieces/238-J.7-linked-plots.md) Linked plots (M; needs J.6, J.4) — planned 10 Dec, built 16 Dec (round 205), for review: new `src/data/plot_links.py`, `src/ui/plot_links_ui.py`; stores `"plot_links"` in `subprojects.json`
- [x] [J.8](pieces/239-J.8-the-projects-timeline-ties-them-together.md) The project's timeline ties them together (M; needs J.7) — planned 10 Dec, built 16 Dec (round 206), for review: new `src/data/timeline_links.py`, `src/ui/timeline_links_ui.py`; stores `"timeline"` in `subprojects.json`
- [x] [J.9](pieces/240-J.9-beside-read-only.md) Beside, read-only (M; needs J.7) — planned 10 Dec, built 16 Dec (round 207), for review: new `src/ui/beside_window.py`; stores nothing
- [x] [J.10](pieces/241-J.10-what-a-model-reads-from-the-other-subprojects.md) What a model reads from the other subprojects (M; needs J.7, J.8) — planned 10 Dec, built 16 Dec (round 208), for review: new `src/ai/subproject_context.py` and `src/ui/reads_from_ui.py`; stores `"reads"` only when a tick is changed
- [x] [J.11](pieces/242-J.11-measured-then-drafting-and-the-critique.md) Measured, then drafting and the critique (M; needs J.10; the box and Gemma 4) — planned 10 Dec, built 16 Dec (round 209), for review: new `src/ai/subproject_uses.py` and `scripts/measure_subproject_context.py`; the critique and the Plot AI read the other subprojects, drafting stays off; stores nothing
- [x] [J.12](pieces/243-J.12-add-a-project-as-a-subproject-the-writing-the-plans-the-plot.md) Add a project as a subproject: the writing, the plans, the plot (M; needs J.5, J.4; stored data) — planned 10 Dec, built 16 Dec (round 210), for review: new `src/data/project_add.py` and `src/ui/project_add_ui.py`; adds new subprojects, their folders, plots, kinds, links, a group and `"added"`; the other project never changed
- [x] [J.13](pieces/244-J.13-add-a-project-as-a-subproject-its-people-and-its-world.md) Add a project as a subproject: its people and its world (M; needs J.12; stored data) — planned 10 Dec, built 16 Dec (round 211), for review: new `src/data/project_add_world.py` and the preview's second page, People and world; adds characters, world entries, pictures, a person's private fields and timeline connections with J.12's add, under its all-or-nothing rule and its Undo; nothing of the project's replaced
- [x] [J.14](pieces/245-J.14-sweep-for-phase-j.md) Sweep for phase J (M, repeatable; last) — planned 10 Dec, swept 16 Dec (round 212), for review: World's older sections kept through every save (J.13 (d)); the phase checked against what was promised; the documents brought up to date; phase J is built, its part 4 gate is the writer's

**Phase T. Settings tuned as it writes** (asked for 11 Dec; decision 35; [sampling_controller.md](sampling_controller.md); in this order; the chat's reply first; independent of phase J)
- [x] [T.1](pieces/246-T.1-the-gauges-the-four-settings-and-the-log.md) The gauges, the four settings and the log (M; needs A.40, L.2, M.1) — planned 11 Dec (round 166); built 12 Dec (round 190)
- [x] [T.1b](pieces/251-T.1b-the-switch-and-feedback-questions-in-the-chat.md) The switch, and feedback questions in the chat (M; needs T.1) — planned 11 Dec; built 12 Dec (round 191)
- [x] [T.1c](pieces/269-T.1c-asked-seldom-answered-together-look-over-replies.md) Asked seldom, answered together: Look over replies (M; needs T.1b) — planned 11 Dec (round 167); built 12 Dec (round 192)
- [x] [T.2](pieces/247-T.2-the-environment.md) The environment (M; needs T.1) — planned 11 Dec; built 12 Dec (round 193)
- [x] [T.2b](pieces/252-T.2b-the-per-reply-model-a-bayesian-linear-model-on-structured-features.md) The per-reply model: a Bayesian linear model on structured features (M; needs T.2) — planned 11 Dec; built 12 Dec (round 194)
- [x] [T.3](pieces/248-T.3-explored-offline-and-the-per-reply-policy.md) Explored offline, and the per-reply policy (M; needs T.2b; the box and Gemma 4) — planned 11 Dec; built 13 Dec (round 195): the chat on the box passed both gates (in shadow); nothing else beat today
- [x] [T.5](pieces/250-T.5-in-the-app-shadow-then-on-where-it-won.md) In the app: shadow, then on where it won (M; needs T.1b, T.2b, T.3) — planned 11 Dec; built 13 Dec (round 196): the chat in shadow on the box and Gemma 4, one row per model, the app learns within a bound
- [x] [T.4](pieces/249-T.4-the-per-segment-policy.md) The per-segment policy (M; needs T.3, T.5) — planned 11 Dec; built 13 Dec (round 197): not passed (no better than holding T.3's choice on the box's chat); built and tested, switched on by nothing
- [x] [T.6](pieces/268-T.6-voice-as-a-goal-the-interview-and-voice-matched-writing.md) Voice as a goal: the interview and voice-matched writing (M; needs T.5, T.2b, T.1c, X.13b) — planned 11 Dec (round 167); built 14 Dec (round 198): not passed (no voice setting beat today offline, interview on the box and Gemma 4, writing in your voice on the box); built, tested and logged, turned on by nothing

**Phase X. The right context, for whatever model is picked** (asked for 11 Dec; decision 36; [right_context.md](right_context.md); in this order; independent of phases J and T)
- [x] [X.1](pieces/253-X.1-the-sweep-every-tasks-request-at-every-size-of-model.md) The sweep: every task's request, at every size of model (M; needs nothing unbuilt) — planned 11 Dec (round 167); built 12 Dec (round 176), for review: 118 tasks swept at 24 sizes on an invented project; the baseline of what fails today (worst: scene tension, the promise check, the personality snapshot, the reader pass, claims, open promises, the worldbuilding and character reports); the table of every task
- [x] [X.2](pieces/254-X.2-the-searchs-test-set-and-its-plain-faults-mended.md) The search's test set, and its plain faults mended (M; needs X.1) — planned 11 Dec (round 167); built 12 Dec (round 177), for review: 81 cases and today's score (nDCG at 10, 0.306); the search tool's kinds, the reference library by sentence, a gathering that goes on, the chat's cut at an item's edge; score after 0.539
- [x] [X.3](pieces/255-X.3-one-budget-for-every-request-the-reply-first.md) One budget for every request: the reply first (M; needs X.1) — planned 11 Dec (round 167); built 12 Dec (round 178), for review: the reply decided first (`request_budget`); parts keep their own end; one counter; the critique reports' reply sized by their words, the drafting brief's chapter before keeps its end, world check's unreadable answers said; a line under a Task Routing row whose model is too small
- [x] [X.4](pieces/256-X.4-one-way-in-to-the-search.md) One way in to the search (M; needs X.2, X.3) — planned 11 Dec (round 167); built 12 Dec (round 179), for review: one shared index per project, a query made for each task, nothing the prompt holds and nothing later in the story found, private details out, every block labelled; fifteen searches moved; score 0.539 to 0.635, the `never` rate 0.762 to 0
- [x] [X.5](pieces/257-X.5-the-writers-word-on-what-was-found.md) The writer's word on what was found (M; needs X.4; **stored data**) — planned 11 Dec (round 167); built 12 Dec (round 180), for review: the tick (off) in Settings ▸ Data Collection with Delete what was learned…; a log of what each chat reply was given with no text or names; Useful · Not for this and Something missing? Find it… in the chat's Preview; `<project>.found.json` only on a mark; the chat's rating tied to its search
- [x] [X.6](pieces/258-X.6-better-finding-with-no-model.md) Better finding with no model (M; needs X.2, X.4) — planned 11 Dec (round 167); built 12 Dec (round 181), for review: BM25 over each item's name and text, word stems, other names, an exact name first, a prior by kind for each task, nearness in the story, variety; the gate passed and it is on: score 0.635 to 0.802, no task down; every item's score recorded in parts
- [x] [X.7](pieces/259-X.7-finding-by-meaning-the-writers-choice.md) Finding by meaning, the writer's choice (M; needs X.6; a small embedding model; may be left out) — planned 11 Dec (round 167); part-built 12 Dec (round 182): built Off and tested with a stand-in; measured 15 Dec (round 201, X.7b's step 0) with `bge-small-en-v1.5`: the gate fails (0.802 → 0.700), so it stays Off until the writer chooses
- [x] [X.7b](pieces/283-X.7b-an-embedding-model-added-downloaded-and-chosen.md) An embedding model: added, downloaded and chosen, as a local model is (M; needs X.7, L.8, L.9, N.18; a small embedding model) — asked for and planned 15 Dec (round 200); built 15 Dec (round 201): a card on Models with Download and Use for search, the tick in Add a model…, the row always shown, Add, Download, Test and Delete in the Hub; only the files read are downloaded; never offered for writing
- [x] [X.8](pieces/260-X.8-the-search-tuned-from-the-writers-word.md) The search tuned from the writer's word (M; needs X.5, X.6, T.2b's model) — planned 11 Dec (round 167); built 12 Dec (round 183): the three levels, shadow first; T.2b's `posterior.py` built with it
- [x] [X.9](pieces/261-X.9-drafting-and-revising-fitted.md) Drafting and revising, fitted (M; needs X.3, X.4) — planned 11 Dec (round 167); built 12 Dec (round 184): every drafting task on the budget; baseline 808 → 686; *passage: suggest* left to X.10
- [x] [X.10](pieces/262-X.10-critique-and-checks-fitted.md) Critique and checks, fitted (M; needs X.3, X.4) — planned 11 Dec (round 167); built 12 Dec (round 185): every critique and check task on the budget, each saying what was read; baseline 686 → 191; *companion: reader pass* left to X.11
- [x] [X.11](pieces/263-X.11-the-chat-the-plot-the-world-and-the-characters-fitted.md) The chat, the plot, the world and the characters, fitted (M; needs X.3, X.4) — planned 11 Dec (round 167); built 12 Dec (round 186): the chat, the Plot assistant, the planner, the research brief, the world and character tasks on the budget; baseline 191 → 0
- [x] [X.12](pieces/264-X.12-prompts-and-rules-drafting-and-revising.md) Prompts and rules: drafting and revising (M; needs X.9; the box or Gemma 4) — planned 11 Dec (round 167); built 12 Dec (round 187): the drafting and revising prompts mended and measured on the box; every change kept but reshape's house rules (put back)
- [x] [X.13](pieces/265-X.13-prompts-and-rules-critique-checks-and-the-chat.md) Prompts and rules: critique, checks and the chat (M; needs X.10, X.11; the box or Gemma 4) — planned 11 Dec (round 167); built 12 Dec (round 188)
- [x] [X.13b](pieces/267-X.13b-prompts-that-carry-a-personality-and-a-voice.md) Prompts that carry a personality and a voice (M; needs X.11, X.12, X.13; the box or Gemma 4) — planned 11 Dec (round 167); built 12 Dec (round 189)
- [x] [X.14](pieces/266-X.14-the-phases-sweep.md) The phase's sweep (S; needs all of X; last) — planned 11 Dec (round 167); built 14 Dec (round 199)

**Dataset Curation** (asked for 12 Dec; decision 38)
- [x] [Y.1](pieces/271-Y.1-dataset-curation.md) Dataset Curation: model training moves to its own tool (M; the writer's request) — asked for and built 12 Dec (round 175), for review: one page of curation and export with a validation set held out; six more places a set can come from in the Corpus Library; the Hub's 👁 Hidden models…; dead training code removed, every old import kept

**Phase B. A Studio for each subproject** (asked for 12 Dec; decision 39; [subproject_studios.md](subproject_studios.md); in this order; B.1 to B.8 need only phase J's first part; B.9 after J.7 and J.10)
- [x] [B.1](pieces/272-B.1-a-studio-for-each-subproject-how-it-is-held-and-stored.md) A Studio for each subproject: how it is held and stored (M; needs J.4; stored data) — planned 12 Dec (round 177), built 16 Dec (round 213), for review; not to be tried on a real project before B.2
- [x] [B.2](pieces/273-B.2-every-reader-the-right-studio.md) Every reader, the right Studio (M; needs B.1) — planned 12 Dec, built 16 Dec (round 214), for review (this line ticked by B.11's sweep; the numbered list and the checklist were)
- [x] [B.3](pieces/274-B.3-on-screen-studio-second-in-a-series-a-studio-of-its-own.md) On screen: Studio second in a series, a Studio of its own (M; needs B.2) — planned 12 Dec, built 16 Dec (round 215), for review (this line ticked by B.11's sweep; the numbered list and the checklist were)
- [x] [B.4](pieces/275-B.4-a-cards-text-from-any-subproject.md) A card's text from any subproject (M; needs B.2) — planned 12 Dec, built 16 Dec (round 216), for review
- [x] [B.5](pieces/276-B.5-a-video-series-from-the-cards-how-it-is-made.md) A video series from the cards: how it is made (M; needs B.4; stored data) — planned 12 Dec, built 16 Dec (round 217), for review
- [x] [B.6](pieces/277-B.6-the-offer-and-its-preview.md) The offer and its preview (M; needs B.5, B.3; stored data) — planned 12 Dec, built 16 Dec (round 218), for review; gate: part 2
- [x] [B.7](pieces/278-B.7-cards-brought-in-as-a-copy.md) Cards brought in as a copy (M; needs B.3) — planned 12 Dec, built 16 Dec (round 219), for review
- [x] [B.8](pieces/279-B.8-cards-linked.md) Cards linked (M; needs B.7) — planned 12 Dec, built 16 Dec (round 220), for review
- [x] [B.9](pieces/280-B.9-what-the-studios-models-read-from-the-plot-and-the-other-subprojects.md) What the Studio's models read from the plot and the other subprojects (M; needs B.4, J.7, J.10) — planned 12 Dec, built 16 Dec (round 221), for review
- [x] [B.10](pieces/281-B.10-measured-then-on.md) Measured, then on (M; needs B.9; the box and Gemma 4) — planned 12 Dec; built 16 Dec (round 222), for review: the rewrite, actions and slides on for both tiers, AI fill on only for a model on this computer
- [x] [B.11](pieces/282-B.11-sweep-for-phase-b.md) Sweep for phase B (M, repeatable; last) — planned 12 Dec; swept 16 Dec (round 223), for review: every B action against a folder comparison, the older code, both themes; one fault found and left as question B.11 (b) (a storyboard loaded across Studios); B.11 (b) fixed 17 Dec (round 224) at your word: a card another Studio holds is loaded as a copy with new ids; 17–18 Dec (round 225) the recommendations taken: B.2 (a), B.11 (a) and B.10 (b) mended, AI fill measured again (on for a server, off on this computer), J.11's drafting measured again (stays off)

**Phase E. One list, one page, one panel** (asked for 15 Dec; decision 41; [simple_layout.md](simple_layout.md); after J.14, on the writer's branch; in this order; no second layout; E.10 only on a yes to E (c), E.12 only after the part 4 gate; planned in round 203)
- [x] [E.1](pieces/284-E.1-the-ground-today-written-down.md) The ground: today written down (S–M; needs J.14) — planned 15 Dec; built 19 Dec (round E-1) on `look_and_feel_v4`, for review: 259 things a writer can do, each with where it goes; every caller; the counts, the widgets and a settings file as they were. Nothing on screen changed. Tested in round E-14: the full suite and the harness passed
- [x] [E.2](pieces/285-E.2-the-list-beside-every-screen.md) The list beside every screen (M; needs E.1) — planned 15 Dec; built 19 Dec (round E-2), for review: the list at the window's left edge beside every screen, Write too, in both themes; ‹ List in the project's card, List › on the strip it leaves; where the list, a screen and the panel do not fit, the one opened last stays (`list_strip.py`, `list_room.py`). Tested in round E-14: the full suite and the harness passed
- [x] [E.2b](pieces/296-E.2b-the-screens-are-rows-of-the-list.md) The screens are rows of the list (M; needs E.2) — planned 15 Dec; built 19 Dec (round E-3), for review: the nine tabs are built and not drawn; the project's four, with Timeline and Encyclopedia, are rows under its card (Screens ▾ closes them), the subproject's four are rows above its parts, all read from the tabs; a part chosen is Write on it (`screen_rows.py`). Tested in round E-14: the full suite and the harness passed
- [x] [E.3](pieces/286-E.3-one-line-of-tools.md) One line of tools (M; needs E.1) — planned 15 Dec; built 19 Dec (round E-4), for review: font, size, B, I, U, the style and Improve always on the line; Review ▾, Insert ▾, Draft ▾ and Tests ▾ read from the ribbon's pages as they open, folding into More ▾ when narrow, in both themes (`write_line.py`); Write counts 15 buttons (12 before) and no inner tab (5). Tested in round E-14: the full suite and the harness passed
- [x] [E.4](pieces/287-E.4-feedback-holds-the-companion.md) Feedback holds the Companion (M; needs E.1) — planned 15 Dec; built 19 Dec (round E-5), for review: the panel is Planner · Feedback · Chat; the Companion's own widget is inside Feedback, in its one scroll (`feedback_whole.py`), and everything that opened it lands on it, its section open and in view (`panel_tabs.land`). Tested in round E-14: the full suite and the harness passed
- [x] [E.4b](pieces/297-E.4b-empty-sections-shut.md) Empty sections shut (S; needs E.4) — planned 15 Dec, split from E.4; built 19 Dec (round E-6), for review: a section of Feedback with nothing in it is shut until something arrives, shown and never saved (`empty_shut.py`); on first open 1 heading of 7 is open, 6 before. Tested in round E-14: the full suite and the harness passed
- [x] [E.5](pieces/288-E.5-the-chats-head-three-buttons-and-more.md) The chat's head: three buttons and More (S; needs E.1) — planned 15 Dec; built 19 Dec (round E-7), for review: Send, 🎤 and More ▾ in view, the other ten buttons entries of More ▾, read from the buttons as it opens (`chat_more.py`); 3 buttons, 11 before. Tested in round E-14: the full suite and the harness passed
- [x] [E.6](pieces/289-E.6-the-preview-what-a-page-will-look-like.md) The preview: what a page will look like (M) — planned 15 Dec; built 19 Dec (round E-8), for review: a Novel's three looks as pages, with no screen yet (`preview_pages.py`), each made from its export's own figures and functions; the Word file and the EPUB unchanged; a 10,000-word part made in about 1 ms. Found: Print can give an older draft (question E.6 (c)). Tested in round E-14: the full suite and the harness passed
- [x] [E.7](pieces/290-E.7-the-preview-tab.md) The Preview tab (M; needs E.4, E.6) — planned 15 Dec; built 19 Dec (round E-9), for review: the panel's first tab, the open part drawn on sheets as a Manuscript page, an E-book or a Printed page, with Export… (`preview_tab.py`, `preview_sheet.py`); a 10,000-word part in about 15 ms; the panel stays open from part to part while it shows. Tested in round E-14: the full suite and the harness passed
- [x] [E.7b](pieces/298-E.7b-the-preview-follows-the-typing.md) The preview follows the typing (S–M; needs E.7) — planned 15 Dec, split from E.7; built 19 Dec (round E-10), for review: made again 800 ms after typing stops, the cursor's paragraph in view, only while showing (`preview_live.py`); a 10,000-word part in about 15 ms, so no idle layout; no pause after typing over 37 ms. Tested in round E-14: the full suite and the harness passed
- [x] [E.8](pieces/291-E.8-the-preview-for-the-other-kinds.md) The preview for the other kinds (M; needs E.7) — planned 15 Dec; built 19 Dec (round E-11), for review: a video series shows Script, Two columns and Teleprompter, a podcast Transcript and Teleprompter, an article Article, each made by its export (`preview_kinds.py`); the exports' files unchanged. Tested in round E-14: the full suite and the harness passed
- [x] [E.9](pieces/292-E.9-fewer-standing-words.md) Fewer standing words (S–M, repeatable; needs E.2b, E.4b) — planned 15 Dec; built 19 Dec (round E-12), for review: the status line is one quiet text that opens at a click, the list's hint, the Planner's note and the chat's two lines are tooltips, and with no target there is one link (`quiet.py`); fourteen other standing texts listed, none changed. Tested in round E-14: the full suite and the harness passed
- [x] [E.10](pieces/293-E.10-find-anything.md) Find anything (M; needs E.2b, E.3; only on the writer's yes) — planned 15 Dec; built 19 Dec (round E-13), for review: Ctrl+K, Help ▸ Find anything… and a line under the list open one box that finds every menu entry, tool, screen, panel tab and Settings page by its words and runs it (`find_anything.py`); none of the writer's own words is listed. Tested in round E-14: the full suite and the harness passed
- [x] [E.11](pieces/294-E.11-sweep-for-phase-e.md) Sweep for phase E (M, repeatable; needs all) — planned 15 Dec; built 19 Dec (round E-14), with the test round of the phase: all 259 things a writer could do are reached as the design says, every control is there, projects from before save byte for byte, the older code opens on this one\'s settings (`tests/test_phase_e_sweep.py`); six faults found and mended; 9,723 passed, 120 skipped, none failed in 15 min 18 s on 4 workers (19 Dec, round E-14, E.11, the test round of phase E; the last of four full runs: the first three had 2, 2 and 1 failed, each traced in the Outcome of brief 294).. Next: your part 4 gate, then E.12
- [x] [E.13](pieces/328-E.13-the-project-at-the-top-of-the-list.md) The project at the top of the list (M; needs E.11; before E.12) — asked for and built 19 Dec (round E-15), for review: the project's row is the only root (`src/ui/project_root.py`), with Characters, World, Prose Profile and Visuals, then the subprojects, under it; the writer's empty first manuscript no longer stands beside its subprojects; Novella on every novella's chip; Prose Profile under the project only, having no choice of parts; 9,749 passed, 120 skipped, none failed, 15 min 40 s. Next: your part 4 gate, then E.12 *20 Dec (round E-16): a long name takes two lines, and Kind ▸ says Novella.*
- [ ] [E.12](pieces/295-E.12-the-old-drawing-taken-out.md) The old drawing taken out (S–M; a refactor; needs E.11, E.13 and the part 4 gate) — planned 15 Dec

**Phase PC. Every level, and every point of change** (asked for 20 Dec; decision 44; [points_of_change.md](points_of_change.md); after the follow-ups of 18 Dec and before phase Z, on the branch that holds phase E; Z first if the writer says so; built first, tested after, every piece `[~]` until PC.14; PC.5, PC.7 and PC.10 store; PC.13 runs models alone; planned 20 Dec)
- [x] [PC.1](pieces/342-PC.1-every-part-read-and-measured-part-by-part.md) Every part read, and measured part by part (M; needs E.13) — planned 20 Dec; built 21 Dec (round 265), for review: `prose_scope.py` (a scope, its parts in order, a part's text read from its file and never kept, each part measured in its own kind and kept as figures by a hash of its text, `combine`, `walk`/`run` in the background, stoppable); Against your voice is now the open subproject, every part counted, no cut, headed This subproject when there are several. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.2](pieces/343-PC.2-measuring-the-whole-project-a-subproject-a-part.md) Measuring ▾: the whole project, a subproject, a part (M; needs PC.1) — planned 20 Dec; built 21 Dec (round 266), for review: Measuring ▾ (the part open in Write first, the whole project, each subproject, each part), the breadcrumb, By subproject and By part, the page following the scope, Stop; `prose_levels.show(widget, scope)` the one way in; the scope last chosen in the app's settings. Question PC.2 (a). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.3](pieces/344-PC.3-prose-profile-under-each-subproject-and-of-one-part.md) Prose Profile under each subproject, and of one part (S; needs PC.2) — planned 20 Dec; built 21 Dec (round 267), for review: the project's row opens the whole project; a Prose Profile row under the open subproject (last of its screens) opens that subproject; a part's right-click ▸ Prose Profile of this part (in the short menu for another subproject's part: nothing switches); old ways in open where the writer last was; `list_rows` 10 → 11 (decision 44). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [~] [PC.4](pieces/345-PC.4-a-large-project-on-a-small-machine.md) A large project on a small machine (S–M; needs PC.2) — planned 20 Dec; built 21 Dec (round 268), for review: `measure_speed.py --prose` times Prose Profile's whole project (41 parts of the large sample) and the same stopped halfway; on this Mac, before → after: longest pause 35.4 → 33.2 ms, memory at the peak 0.2 → 0.1 MB over, Stop to the run's end 23.6 → 23.0 ms (targets 50, 30 MB, 100: met; already met before); under `--slow` the pause (455) and Stop (118) miss, mostly the stand-in's own waits (speed.md); a real two-core machine not measured. `prose_scope.sizing` (ten showings and 1,000 parts kept on two cores or under 8 GB); another project opened or the screen hidden 30 s stops the run. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run (stays `[~]` only for the measuring on a small machine, question PC.4 (a))
- [x] [PC.5](pieces/346-PC.5-points-of-change-how-they-are-held.md) Points of change: how they are held (S–M; stores; needs E.13) — planned 20 Dec; built 21 Dec (round 269), for review: `<project>.changes.json` (`change_store.py`, made at the first mark, version 1, unknown keys kept, unreadable set aside and said, newer read only); `change_points.py` (ids by the event's owner, mark, unmark keeping the entry, a part, `in_order` by act, slot and part with world events at their plot event, taken-out acts and not-placed by date, `up_to`, `gone`); carried by Save As, a first save, checkpoints and Add a project as a subproject; the safety check lists it. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.6](pieces/347-PC.6-marking-a-point-on-the-two-timelines-and-in-a-part.md) Marking a point, on the two timelines and in a part (M; needs PC.5) — planned 20 Dec; built 21 Dec (round 270), for review: `change_points_ui.py`: A point of change (a tick) in a plot event's box with In which chapter, and in a world event's box; a chip on a marked plot card and "◆" on a marked world row, each with a right-click to mark (and Place it… for a world event placed nowhere); a part's right-click ▸ Mark a point of change here… (the plot's own Add, act and part filled in; Cancel adds nothing); the chooser (`entries`, `fill_menu`, `Chooser`). Not in J.9's short menu (question PC.6 (a)). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.7](pieces/348-PC.7-the-worlds-changes-how-they-are-held.md) The world's changes: how they are held (S–M; stores; needs PC.5) — planned 20 Dec; built 21 Dec (round 271), for review: `world_changes.py`: the sections and each one's plain fields; `record` (a note, fields, appears, gone; unknown keys kept), `remove`, `at`; `state_as_of` / `as_of` (the base, the world at the start, with the changes up to a point applied on a copy: here, not yet or gone); `changes_of` in story order; carried by Add a project as a subproject. The world is the same bytes after all of it (a test). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.8](pieces/349-PC.8-world-changes.md) World ▸ Changes (M; needs PC.6, PC.7) — planned 20 Dec; built 21 Dec (round 272), for review: `world_changes_page.py`: a row Changes under World and the section Over the story open one page; the points in story order, the changes at the chosen one as cards ("(was: …)", Appears here, Gone from here; Change…, Remove… asking first, Show the element); Record a change… (a box no taller than the screen; Cancel writes nothing); empty, two links to the two timelines; folds below 720 px. `list_rows` 11 → 12 (question PC (i)). Nothing new stored. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.9](pieces/350-PC.9-as-of-a-point-on-each-element.md) As of a point, on each element (S–M; needs PC.8) — planned 20 Dec; built 21 Dec (round 273), for review: `world_as_of.py`: As of ▾ at the head of an element's detail (the ten card sections), only for an element with a change; at a point the element as it is there (a copy), or Not yet / Gone, and a "Changed at …" line for each change so far, each a link to World ▸ Changes; an edit while on a point still edits the World entry, and its box says so in one line at the top. Nothing stored; the world and the changes file the same bytes after choosing every point (a test). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.10](pieces/351-PC.10-pictures-attached-and-variations-how-they-are-held.md) Pictures attached, and variations: how they are held (S–M; stores; needs PC.5) — planned 20 Dec; built 21 Dec (round 274), for review: `picture_changes.py`: `link` (variant of, notes, what it shows, the point, the seed), `variations_of` and `showing` in story order, `bring_in` (a picture from a file copied into `<project stem>_pictures/` under a free name, the writer's file only read; an unsaved project asked to save first), `resolve` (the project's own copy first, so a moved or Save As'd project finds it), `forget` and `may_delete_file` (Delete deletes a file only when no other entry names it), the seed read from the generator's file name and kept only in a changes file already there; Save As carries the folder, checkpoints have it. A project from before byte for byte, no folder, no file (a test). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.11](pieces/352-PC.11-variations-on-visuals.md) Variations on Visuals (M; needs PC.6, PC.10) — planned 20 Dec; built 21 Dec (round 275), for review: `picture_variations.py`: a picture's right-click on Visuals gains Variations ▸ (Generate a variation…: the original's prompt and What changes only, its seed, not enhanced, through today's worker; From a file…: copied, PC.10), Shows ▸ (the project, each character, World ▸ section ▸ element), At a point ▸, Notes…, each kept at once; the gallery draws each picture's variations after it in story order, smaller, with their point's name; Show ▾ (All pictures · By what they show); the large picture read at its drawn size; no backend, or an online one for a project kept on its own machines: nothing sent, From a file… offered (`picture_sends.py`). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.11b](pieces/361-PC.11b-the-picture-generator-asks-first.md) The picture generator asks first (S; needs PC.11; question PC (g), answered yes 20 Dec) — planned and built 21 Dec (round 276), for review: in `ImageGenerationAgent`, the one place every picture send passes (Visuals, a portrait on Characters, the Studio's configured picture), a kept project never reaches an online backend (OpenAI's image models, Stability AI, Replicate: nothing sent, the reason shown) or an online "enhance prompt" model (the prompt drawn as written); the guard's "Error generating text" is never drawn; private values are taken out of every picture prompt. Five tests, four failing before. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.11c](pieces/364-PC.11c-enhance-prompt-with-the-local-model-stays-on-this-computer.md) "Enhance prompt" with the local model stays on this computer (S; needs PC.11b; question PC.11b (a)) — planned 21 Dec: Local SLM built as a model on this computer, never Hugging Face's online service; never downloaded by this; none under 8 GB; let go after each picture. Third of the three of 21 Dec, after Z.19. Built 21 Dec (round 285). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [PC.12](pieces/353-PC.12-over-the-story-the-change-seen.md) Over the story: the change seen (M; needs PC.9, PC.11) — planned 20 Dec; built 21 Dec (round 277), for review: `over_the_story.py`: a strip Over the story on a character's page (after Personality Arc) and a world element's detail (the ten card sections), only when it has a picture attached at a point or a change: The start then each such point in story order, a card each picture (its notes; the point's changes in a line; a character's arc state at the point's part); a click opens the picture on Visuals, the point's name World ▸ Changes there; cards made when shown, pictures asked for only in view, one a turn, at their drawn size. Nothing stored. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [PC.13](pieces/354-PC.13-the-world-as-of-the-part-for-a-model-measured-then-on.md) The world as of the part, for a model: measured, then on (M; runs models; needs PC.7) — planned 20 Dec; built 21 Dec (round 278), for review: `world_as_of_context.py`, through the search (the one way in): a world element with a change recorded up to the last point before the part is sent with a line "As of <point>: what changed" for each, inside the item's own room (no item longer, nothing added to `fits_baseline.json`), private values taken out as before; nothing read when a task is off or no part is named, so with no record every request is byte for byte today's. Measured (`scripts/measure_world_as_of.py`, invented project, two rounds each): chat right minus wrong of 10, with 8 to 10, without −4 to +2; critique 2 of 2 with, 0 without; drafts no worse; on the box `fast`, Gemma 4 and Qwen 2.5 7B. On for `chat`, `beat`, `critique` (`ON`); the world check not given it (question PC.13 (a)). Ten tests. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [~] [PC.14](pieces/355-PC.14-sweep-for-phase-pc.md) Sweep for phase PC (M, repeatable; needs all) — planned 20 Dec Built 21 Dec (round 279), the test round with Z.18, limited to what changed: first run 10,922 passed, 122 skipped, 78 failed (three the app's, mended); after the mends 4,305 passed, 2 skipped, the 2 failed mended (73 passed); the harness no problems in both themes; both real projects pass the safety check; speed against SP.16: 32 figures more than a fifth worse, the window and its memory unchanged (question Z.18 (d)). Then the full suite run 21 Dec (round 281): 11,275 passed, 122 skipped, none failed, 19 min 50 s; *As built* written. `[~]` for speed only: those 32 figures (SP.18) and PC.4's figures not taken again.

**Phase Z. Articles, op-eds and papers** (asked for 17 Dec; decision 42; [articles_and_papers.md](articles_and_papers.md); after E.8, in the new frame, on the branch that holds phase E; in this order; Z.5 and Z.15 run models alone; planned in round 225)
- [x] [Z.1](pieces/299-Z.1-a-form-for-each-part-how-it-is-held.md) A form for each part: how it is held (S–M; needs E.8) — planned 17 Dec; built 20 Dec (round Z-1), for review: one table of twelve forms and three starting sets (`part_forms.py`), a part's form and its own length kept in `kind.json` only when set, the safety check reads them; fixtures `before_phase_z/` (Journalism, Editorial series). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.2](pieces/300-Z.2-the-form-on-screen.md) The form on screen (M; needs Z.1) — planned 17 Dec; built 20 Dec (round Z-2), for review: right-click a part ▸ Form ▸ (its kind's forms, No form, Set this article's length…), the form in the row's tooltip, Planner ▸ Events' link to the form's outline as empty cards with grey hints, the count against the part's own length or its form's (`part_form_ui.py`); the samples hold forms. Rule 13 figures not recorded. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.3](pieces/301-Z.3-every-model-is-told-the-form.md) Every model is told the form (M; needs Z.1) — planned 17 Dec; built 20 Dec (round Z-3), for review: the mend `form`; a part with a form gives the beat its form's line in place of the article line (shorter), and the kind's block one sentence ("This article is an op-ed: …") for the callers that name the part (the chat, the Companion, passage critique, the reader's eye, the standfirst); no form: every prompt as before; `fits_baseline.json` untouched. No model run. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.4](pieces/302-Z.4-the-reporting-and-what-is-not-in-it.md) The reporting, and what is not in it (M; needs Z.2) — planned 17 Dec; built 20 Dec (round Z-4), for review: the check "Not in your reporting" (`not_in_reporting.py`, no model): every figure, date, name and quotation in a text not in the part's cards, a quotation word for word; scored 55 of 55 found and none wrong on twelve invented pieces, 13 of 15 and 2 wrong in 322 words on four written afterwards before mends (16 of 16 after); Add from a source ▸ in an outline card's text menu, on-the-record sources only (`card_sources.py`). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.5](pieces/303-Z.5-an-article-drafted-from-the-reporting-measured-then-on.md) An article drafted from the reporting: measured, then on (M; runs models; needs Z.3, Z.4) — planned 17 Dec; built 20 and 21 Dec (round Z-5), for review: **Not in your reporting** under every draft of a true story's part with a form, in the chat and above the beat window's buttons, for every model, no setting (`reporting_check.py`, `reporting_view.py`); TK found by the claims check as "to come". Measured on twelve invented pieces with two facts left out, two rounds each (`scripts/measure_reporting_drafts.py`): the new sentence cut made-up things (box `fast` 64 → 60 in 24 drafts, `critic` 5 → 2, Gemma 4 13 → 5) and wrote a TK for most gaps, but made drafts shorter against the form's length (box: 15 of 24 short against 8 and 9; Gemma median 334 → 138 words); the one mend no better; the form's line alone raised made-up things everywhere. **So both are off in the beat's prompt, server and local** (`prompt_mends.BEAT_OFF`); question Z.5 in section 3. Mended: the beat's request now gets the part's form where it is on. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run. **Your answers, 21 Dec (round Z-6):** the wording on for the server, off on this computer, the form's line only with the sentence; the check's two wrong-row patterns mended. Tested 21 Dec (round 279, the test round with PC.14 and Z.18): passed after the mends in its Outcome
- [x] [Z.6](pieces/304-Z.6-each-forms-measures.md) Each form's measures (S–M; needs Z.2) — planned 17 Dec; built 20 and 21 Dec (round Z-7), for review: `form_measures.py`, in the Lede & Kicker report under a heading "The form: …": the length against the form's or the writer's own, the outline cards left empty; for a News story and an Explainer the first paragraph's words (a note over 40), paragraphs before the first quotation, whether it names who said it, "I"/"we" outside quotations; a Feature's subheads; an argued form's position and other-side cards. Sentences, never flags. The critique reports are told the part's form (Z.3 (b)). Question Z.6 (a). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.7](pieces/305-Z.7-the-op-ed-a-reader-who-disagrees.md) The op-ed: a reader who disagrees (M; needs Z.6) — planned 17 Dec; built 20 and 21 Dec (round Z-8), for review: Tests ▾ ▸ 👁 Reader ▾ ▸ A reader who disagrees, for an Op-ed, a Column or an Essay only (`objections.py`, `objections_ui.py`): at most three objections, each Answered, Partly or Not, with the piece's own sentence (a quoted sentence not in the text dropped); the model's notes, never flags, scored only; the Tests tab's model; kept per model with the Tests tab's readings. Questions Z.7 (a) to (c). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.8](pieces/306-Z.8-headlines-suggested-and-a-pitch.md) Headlines suggested, and a pitch (S–M; needs Z.1) — planned 17 Dec; built 20 and 21 Dec (round Z-9), for review: Suggest headlines (a link in the Headline's lines; `article_drafts.py`, `article_drafts_ui.py`): five from the opening, the standfirst and the form, under the writer's lines (never changed), "suggested" until used or edited (in memory), "Not in the article" under any headline holding what the article does not; Pitch, a document for one article (five prompts; Draft fills three; never exported); the standfirst's model; private values taken out of both requests. Questions Z.8 (a) to (d). Rule 13 figures not counted (the harness). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.9](pieces/307-Z.9-an-interview-brought-in.md) An interview brought in (M; needs Z.4) — planned 17 Dec; built 21 Dec (round Z-10), for review: **stored: `<project>.interviews.json`, only when an interview is brought in** (`interviews.py`, `interview_ui.py`): More ▾ ▸ Bring in the interview… for a person or recording (the podcast's reader, a box first, 400,000 characters at most); "Interview: … · Read…" on the source's page; Pick as a quote; picked quotes in a card's Add from a source ▸ (on the record only) and "Matches the interview" in the Quotes view (one click, nothing set by itself); never sent or exported (turns are private values); carried by Save As, a first save and checkpoints; stays behind when added as a subproject. Mended: Save As now carries the sources list. Questions Z.9 (a) to (e). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.10](pieces/308-Z.10-house-style.md) House style (S–M) — planned 17 Dec; built 21 Dec (round Z-11), for review: **stored: `"house_style"` in `<project>.kind.json`, only when a style is chosen** (None takes it away, the file as before); `house_style.py` (AP 14 rules, Chicago 11; never inside a quotation; the fix is the suggestion), `house_style_ui.py` (House style [None ▾] on Prose Profile's Checks row, ticks the check; hidden for a Novel, and the menu switch too); new style kind `house_style`, off by default, a colour in both themes. Scored on the benchmark's invented articles (3,361 words): 29 flags, none wrong after 5 mends; none dropped. Book and film titles left out. Questions Z.10 (a) to (c). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run; rule 13's figures not counted
- [x] [Z.11](pieces/309-Z.11-the-kind-academic-writing.md) The kind: Academic writing (M; needs Z.3) — planned 17 Dec; built 21 Dec (round Z-12), for review: **stored: a sixth kind, `"academic"`, where every kind is, only when picked**; `project_kind` (words Section, Paper, Main paper, Subsection, and `source` → Reference, Source for the others; last in `ORDER`; in `ALWAYS_TRUE`; its line for a model; checks as Journalism's plus passive off); every list of kinds listed in the Outcome (article voice, scoring family, Export Article and the Preview's Article look for now; no package, Lede & Kicker or "filed"); the invented paper in `kind_samples`; the harness's kind lists. **The older copy of the app (863faac) lost nothing** (kind, forms, sources, link; side files byte for byte). Questions Z.11 (a) to (c). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run; the kind sweep and the `academic …` baseline block not done
- [x] [Z.11b](pieces/317-Z.11b-source-reads-reference-and-a-papers-starting-set.md) "Source" reads "Reference", and a paper's starting set (S–M; needs Z.11) — planned 17 Dec; built 21 Dec (round Z-13), for review: `source_words.say` ("Source" in the kind's word on six named screens: References, ＋ New reference, 🔗 Cite ▸, Add a citation…, Uncited claims; every other kind's text unchanged; the kind sweep looks for "source" on a paper's screens); **Start with:** in the new-subproject box for Academic writing only, and a main paper's right-click ▸ Start from a set of sections ▸ (asks first when there are sections), each section named and with its form (`paper_sets.py`); a new paper is offered "Paper 1" (Z.11 (c)). Questions Z.11b (a), (b). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.12](pieces/310-Z.12-references.md) References (M; needs Z.11b) — planned 17 Dec; built 21 Dec (round Z-14), for review: **stored: new optional keys on a source in `<project>.sources.json`, only when a detail is filled in or a file brought in** (`references.py`: sixteen details, `short`/`short_all`, `same`, public details without `extra`, a file's notes private values); six kinds of a reference after the four (Article, Book, Book section, Report, Thesis, Web page); `bib_files.py` (`.bib` and `.ris` read with their problems' lines, `plan`, `write_bib`); ▸ Details on a reference's page, More ▾ ▸ Bring in references… (twice adds nothing) and Write the references to a file… (`reference_details.py`). **The older copy of the app (863faac) renamed a reference and lost no detail.** Questions Z.12 (a), (b). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.13](pieces/311-Z.13-citations-and-the-reference-list.md) Citations and the reference list (M; needs Z.12) — planned 17 Dec; built 21 Dec (round Z-15), for review: **stored: only `"citation_style"` in `<project>.kind.json`, when the writer chooses one**; a citation is today's link (`citations.py`: `mark_for`, `mark_of` with a locator and the year alone, `loose`, `render(project, scope, chapters, style) -> Rendered`, `Citer`, on copies); APA 7, MLA 9, Chicago author-date and IEEE (`citation_styles.py`, 48 written-out cases, four UNSURE, `NOT_COVERED`); 📎 Citation… on the Insert page and in 🔗 Cite ▸, a paper only; Citation style under Kind on Prose Profile (`citation_ui.py`); Export Article for a paper writes the marks in the style and its list in place of Sources. Questions Z.13 (a), (b), (c). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.14](pieces/312-Z.14-the-papers-package-and-its-export.md) The paper's package and its export (M; needs Z.13) — planned 17 Dec; built 21 Dec (round Z-16), for review: **stored: the Paper package's five documents in `<project>.submission.json`, the Article package's place, only when opened or changed**; 📦 Paper package in Publish ▸ Publishing for a paper (`paper_package.py`, registered in `media_package`): Title (follows the paper's name), Authors, Abstract (a length line the writer changes, five prompts by the paper's sections; Draft with the standfirst's model, then **Not in the paper** with no model; a typed abstract is replaced only after asking, `paper_package_ui.py`), Keywords, Acknowledgements; **Export Paper** in Export Article's place for this kind (`script_export.PAPER`; `paper_export.py`: `build(..., numbered)`, Markdown, HTML, Word as a manuscript page from `standard_manuscript`'s figures, references on their own page with a hanging indent; `paper_export_ui.py`: the Article's box with Number the headings). One test of Z.11 changed (its kind's entry is now the Paper's). Questions Z.14 (a), (b). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.15](pieces/313-Z.15-a-section-drafted-from-its-notes-and-references-measured-then-on.md) A section drafted from its notes and references: measured, then on (M; runs models; needs Z.5, Z.13) — planned 17 Dec; built 21 Dec (round Z-17), for review: a paper's section drafted from its cards: **Not in your references** (a citation that matches no reference in the cards) and **Not in your notes** under every draft, with any model and no setting (`references_check.py`); a taken draft links its marks to the cards' references and **never adds a source**; [citation needed] underlined as TK; Add a reference ▸ on a card (`card_references.py`); the once-only line about a journal's rules (`section_drafts_ui.py`, the app's settings). **Measured** (`scripts/measure_section_drafts.py`, eight invented sections, 16 drafts a wording): invented citations `fast` 4 → 2 (drafts 4 → 1 of 16), `critic` 1 → 0, Gemma 4 none either way (its drafts 20 to 240 words). **Set:** the sentence on for the server, off on this computer (`prompt_mends.BEAT_OFF`). On `fast` one draft in 16 still held invented citations: more than one in twenty. Question Z.15. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.16](pieces/314-Z.16-checks-for-a-paper.md) Checks for a paper (S–M; needs Z.7, Z.14) — planned 17 Dec; built 21 Dec (round Z-18), for review: the Critique's **Form** report for a paper, with no model (`paper_checks.py`: citations with no reference, references not cited in the paper, the abstract against its length line and what in it the paper does not hold, each section's length and empty cards; each row goes to its place, `paper_checks_ui.py`); **Not cited** in the References list; the style check **Claims too much** (`overclaim.py`, seven patterns, scored on 2,058 words of invented academic text in `benchmark/nonfiction/overclaim.json`: no wrong flag, none dropped), on to start for Academic writing only, offered unticked where a true story is, hidden for a Novel; **A reviewer's objections** (Z.7's reading with one line changed) for an Introduction, Discussion, Conclusion or Essay. Stores nothing new. Questions Z.16 (a), (b). Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.17](pieces/315-Z.17-the-looks-in-the-preview.md) The looks in the Preview (S–M; needs Z.14) — planned 17 Dec; built 21 Dec (round Z-19), for review: the panel's Preview has the look **Paper** for a paper, first in Show as ▾ (then Article, Printed page), made by Export Paper's own parts (`preview_kinds._paper`, `paper_export.title_of`, `Paper.titled`): the title, authors, abstract and keywords on the first section's page, the references in the chosen style after the last, double spaced on Letter with one-inch margins; Export… opens Export Paper; nothing private drawn. The new kind's entries in the new frame written as `tests/data/layout_capabilities_z.json` (ten lines) with `tests/test_phase_z_frame.py`; the other kinds' looks pinned in `tests/data/preview_looks_before_z17.json`. Stores nothing. Question Z.17. Tested 21 Dec (round 279, the test round with PC.14 and Z.18, limited to what changed): every test passed after the mends in its Outcome; full suite not run
- [x] [Z.18](pieces/316-Z.18-sweep-for-phase-z.md) Sweep for phase Z (M, repeatable; needs all) — planned 17 Dec Built 21 Dec (round 279), the test round with PC.14, limited to what changed: first run 10,922 passed, 122 skipped, 78 failed (three the app's, mended); after the mends 4,305 passed, 2 skipped, the 2 failed mended (73 passed); the harness no problems in both themes; both real projects pass the safety check; speed against SP.16: 32 figures more than a fifth worse, the window and its memory unchanged (question Z.18 (d)). Then the full suite run 21 Dec (round 281): 11,275 passed, 122 skipped, none failed, 19 min 50 s; *As built* written. The `.bib` file mended in round 283 (question Z.18 (e)). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): its sweep file run for the first time; every test passed after the mends in its Outcome (one fault the app's: a character's type kept); full suite not run.
- [x] [Z.19](pieces/363-Z.19-house-rules-for-suggest-headlines-pitch-and-the-abstract.md) House rules for Suggest headlines, Pitch and the paper's abstract (S–M; needs Z.8, Z.14, Z.18; question Z.18 (a); **the box and Gemma 4, alone**) — planned 21 Dec: `rules_package` split in three, each measured off and on with a small measure of its own, on only where neither model falls; nothing added to `fits_baseline.json`. Second of the three of 21 Dec, after SP.18. Built 21 Dec (round 284): `rules_headlines` and `rules_pitch` on, `rules_abstract` kept off (question Z.19 (a)); the standard 57 of 135; Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.

**Phase SP. Speed: quick to open, quiet while typing** (asked for 18 Dec; decision 43; [speed.md](speed.md); on the main line before the branch for phase E is made, or where the writer says; in this order; no model; planned in round 226)
- [x] [SP.1](pieces/318-SP.1-the-measuring-script-and-todays-figures.md) The measuring script and today's figures (S–M) — built 18 Dec (round 227), for review: `scripts/measure_speed.py` and `scripts/speed_samples.py`, five samples, nearly 70 steps each timed five times and counted, `count_calls` for the later pieces' tests; `speed_baseline.json`. Large sample: the window 1,817 ms and 473 MB; a chapter 329; the project 471; the longest pause after typing 128; Plot shown again 96, Revise 488, Publish 92. Planning's three pauses after typing were mostly its script's own; nine waits found and left (speed.md, *Found while building*). Nothing in `src/` changed
- [x] [SP.2](pieces/319-SP.2-nothing-heavy-loaded-at-start.md) Nothing heavy loaded at start (S; needs SP.1) — built 18 Dec (round 228), for review: the window 890 ms (1,817) and 224 MB (473), `torch`, `diffusers`, `transformers` and `sympy` not loaded until wanted; `main.py` looks for its libraries without loading them (542 ms to 1 ms); a video renderer chosen in Settings (the writer's is WAN 2.1) is asked when Studio is first shown, not at every start; Python's collector waits while a worker loads a big library. The first Studio, Rephrase window or on-device model of a run pays for the loading
- [~] [SP.3](pieces/320-SP.3-the-results-file-read-once.md) The results file read once (M; needs SP.1) — built 18 Dec (round 229), for review; `[~]` because two of its four targets are missed: Publish shown again 37 ms (91; target 30) and Revise 463 (496; target 30), where what is left is every manuscript's words counted twice and the scorecard drawn again, not the file. The file is read 0 times for a chapter opened (6) and once for each write while Revise checks the book (6.8): new `src/data/read_cache.py`, `readiness_state.view` (a shared copy nobody can change) and `part`; `load` still gives the caller its own, made from the bytes on disk at that moment. `companion_state.json` the same way. Another chapter 264 ms (304), a switch 718 (762). Every file beside the project byte for byte as before
- [x] [SP.4](pieces/321-SP.4-no-pause-after-typing.md) No pause after typing (M; needs SP.3) — built 18 Dec (round 230), for review. Both targets met: the longest pause after typing 32 ms (83; target 50), the work in the six seconds after 116 (254; target 300); a key 3.1 ms, worst 8.1 (4.4, 10.4). New `src/utils/after_typing.py`: a sentence looked for near its place, the list of repeated words and readability kept while the text is the same, the paragraph drawn twice a key and not 2.6 times, the endless checking after a stop in the middle of a word ended, the review in two steps. The same marks after everything a writer does (the old editor kept in the test). Left: the whole chapter drawn again when a model marks a repeated word, 62 to 71 ms, for SP.5 (question SP.4 (a))
- [~] [SP.5](pieces/322-SP.5-a-chapter-opens-at-once.md) A chapter opens at once (M; needs SP.3) — built 18 Dec (round 231), for review; `[~]` because both targets are missed: another chapter 212 ms at 5,000 words (254; target 150) and 166 at 600 (157; target 100), where about 105 is building the editor, left alone by the brief (question SP.5 (a)). 20,000 words: 278 (484). New `src/ui/first_check.py`: the first screenful checked as the chapter opens, the rest in slices of 8 ms, in view first; every paragraph checked by 267 ms at 5,000 words (254) and 591 at 20,000 (484). Whoever reads the flags finishes the check first (`WritingHighlighter._errors` does it). A model's marks are drawn the same way (SP.4 (a)). The same marks in the end
- [x] [SP.6](pieces/323-SP.6-the-searchs-index-built-after-the-window-answers.md) The search's index built after the window answers (M; needs SP.1) — built 19 Dec (round 233), for review. Both targets met: the large project put into the window in 108 ms (457; target 120), the longest pause afterwards 28 (target 50), the index ready 351 ms after the project is on screen. New `src/ai/retrieval/later.py` (the build in steps; `MainWindow._rag_system` is a `Door` that finishes it for whoever reads it) and `src/ui/index_turns.py` (8 ms at a time, after the window is drawn and after a chapter's page is checked). On a background thread the pause was 104, so that was not kept. The search's score is the same (0.802), and what is asked straight after opening gets what it got. Left: the search's own tables, about 860 ms at the first search, as before (question SP.6 (a)). Full suite not run: due after SP.8.
- [~] [SP.7](pieces/324-SP.7-plot-shown-again-without-being-built-again.md) Plot shown again without being built again (S–M; needs SP.1) — built 19 Dec (round 234), for review; `[~]` because Plot shown again is 30.7 ms (87; target 30) and Revise shown again 78 (465; target 30). Plot the first time 107 (180; target 150) and Publish shown again 22 (40; target 30) are met, and a switch of subproject went from 649 to 255. New `src/ui/plot/plot_stamp.py` and `src/ui/scorecard_stamp.py` (everything the cards and the scorecard's grid are drawn from; drawn again only when it differs, and always for a true story's Timeline and while the status columns are shown), `src/ui/plot/kept_words.py` (a label that remembers how tall it is); `publishing_goal` counts a chapter's words again only when its text is another. What is left of Revise is its check of the book, started twice at each showing (question SP.7 (a)). Full suite not run: due after SP.8.
- [x] [SP.8](pieces/325-SP.8-sweep-for-phase-sp.md) Sweep for phase SP (M, repeatable; needs all) — built 19 Dec (round 235), for review. No fault found in SP.1 to SP.7, and no file in `src/` changed. Eleven of the fourteen figures meet their target; Revise shown again (83 of 30) and another chapter (207 of 150, 163 of 100) do not. Against the first baseline 21 figures are more than a fifth higher: 15 are work put off on purpose, 4 are Revise and Prose Profile after a chapter was typed in (SP.10), 2 are small. Mended in the script: the panel's tabs were asked for by old numbers, so the "Companion" wait is Feedback's. New `tests/test_phase_sp_sweep.py`. **Full suite run 19 Dec after the last change, on 4 workers: 9,244 passed, 120 skipped, none failed, 15 min.**
- [~] [SP.9](pieces/326-SP.9-the-feedback-tab-shown-without-a-wait.md) The Feedback tab shown without a wait (S–M; needs SP.8) — built 19 Dec (round 236), for review; `[~]` because the first showing in a chapter is 80.2 ms (334; target 80). Shown again 12 (427; target 30) and the longest pause in the second after 10 (385; target 16) are met. New `src/ui/feedback_stamp.py` (everything the cards are drawn from; built again only when it differs, the items behind the links always new); the cards are `KeptWords`, which moved to `src/ui/kept_words.py`. Readers' notes under them, which took nearly a second the first time with 60 shown, have the same. Pictures the same, dot for dot. Full suite not run: due after the third piece from here (the one after SP.10).
- [x] [SP.10](pieces/327-SP.10-what-is-left-of-the-other-waits.md) What is left of the other waits (M; needs SP.8, best after SP.9) — **finished 20 Dec** (round 240), for review: the writer said yes to SP.7 (a) and SP.6 (a). All four of their targets are met. One check for each visit to Revise, made last, with the last words typed in it (`src/ui/scorecard_visit.py`); the first search after a project opens 22 ms (it was 911), after an edit 57 (it was 447), the same answers to the last place (`src/ai/retrieval/stemmer.py`, `later._tables`, what each passage holds kept by its text). Full suite: 9,868 passed, 120 skipped, none failed, 16 min 20 s. Steps 1 to 4 built 19 Dec (round 237). All six targets of steps 1 to 4 are met: Revise's first check of the large book has no pause over 50 ms (20), the longest 46 (185); 56 with a 20,000-word chapter (530); Prose Profile the first time in a run 128 (2,477), after a change 89 (386) and 154 at 20,000 words (1,482). New `src/utils/fair_turns.py` (threads take turns of 0.5 ms in place of 5, the whole app; the tests too); Revise's row names told once; one dictionary (`spell_checker.shared_pyspell`); Prose Profile looks only for the kinds it counts. Revise after typing, hybrid, 53 (154). Pictures the same. Full suite: 9,333 passed, 120 skipped, none failed, 16 min.
- [x] [SP.12](pieces/329-SP.12-changing-projects-without-a-wait.md) Changing projects without a wait (M; needs E.13) — built 20 Dec (round 238), for review. Both targets met: the window answers in 112 ms (172; target 150), the longest pause after 11 (target 50). All screens are still filled at once (about 45 ms together). Found and mended: the last project's chapter stayed open in Write, and words typed there were lost; one screen that could not be filled left the last project's data on the others. New `src/ui/project_screens.py` (which screens hold the open project; nothing is read back from one that does not) and `src/ui/quiet_pictures.py`. Full suite: 9,820 passed, 120 skipped, none failed, 15 min 36 s.
- [x] [SP.13](pieces/356-SP.13-the-store-for-kept-work-and-what-it-would-save.md) The store for kept work, and what it would save (M; needs SP.10) — planned 20 Dec (round 255); built 20 Dec (round 257), tested in the test round (round 263)
- [~] [SP.14](pieces/357-SP.14-a-chapter-that-has-not-changed-keeps-its-marks.md) A chapter that has not changed keeps its marks (M; needs SP.13; after the copy for 21 Dec is made) — planned 20 Dec; built 20 Dec (round 258), tested in the test round (round 263); targets missed
- [ ] [SP.15](pieces/358-SP.15-a-chapters-figures-kept.md) A chapter's figures kept (S–M; needs SP.13; PC.1 first if it is built) — planned 20 Dec
- [~] [SP.16](pieces/359-SP.16-the-searchs-index-kept-between-runs.md) The search's index kept between runs (M; needs SP.13; the writer said yes to SP.13 (b), 20 Dec) — planned 20 Dec; built 20 Dec (round 259), tested in the test round (round 263); the target missed by half a ms
- [~] [SP.17](pieces/360-SP.17-the-chapters-editor-built-ahead.md) The chapter's editor built ahead (M–L; needs SP.5, SP.12, E.4; after the copy for 21 Dec is made) — planned 20 Dec (round 256), built 20 Dec (round 260), tested in the test round (round 263); two targets missed
- [~] [SP.18](pieces/362-SP.18-the-three-slowdowns-found-in-the-test-round.md) The three slowdowns found in the test round (S–M; needs PC.14, Z.18, SP.16, SP.17; question Z.18 (d)) — planned 21 Dec: measured again with `--kept-full`, each cause named, one mend (one Scanner for a run of Prose Profile); SP.18b and SP.18c only if a cause is found in the index or the flags. First of the three of 21 Dec.; built 21 Dec (round 282): the index and the flags at a start were the measuring, the work after a chapter opens is SP.17's, Prose Profile after a start PC.1's whole subproject; nothing in the app mended (the one Scanner a run was under its floor); one target missed (stays `[~]`). Tested 21 Dec (round 294, the test round for rounds 282 to 293, limited to what changed): every test passed after the mends in its Outcome; full suite not run.
- [x] [SP.18b](pieces/365-SP.18b-prose-profile-counts-only-what-it-shows.md) Prose Profile counts only what it shows (S; needs SP.18; question SP.18 (b)) — planned 21 Dec (round 282): only the statistics Prose Profile shows are counted; a run 975.8 → 432.7 ms in a trial, every figure the same; built 22 Dec (round 301): Prose Profile after a start 290.2 → 154.1 ms (target met), the whole large project 1,077.7 → 539.4 ms, every figure the same. Not tested: due in the next test round. Tested 22 Dec in round 305 (the test round: 10,951 passed, 125 skipped, 1 failed, a test's, mended).
- [x] [SP.19](pieces/380-SP.19-opening-a-large-project-back-under-120-ms.md) Opening a large project back under 120 ms (S; needs SP.8c; question SP.8c (a)) — built 22 Dec (round 308): Plot's marks read once a drawing, the Companion with no chapter built when first shown; the large project into the window 124.9 → 102.4 ms (120). Tested in round 310.
- [x] [SP.20](pieces/381-SP.20-the-spelling-setting-worked-out-once-a-check.md) The spelling setting worked out once a check (S; needs SP.8c; question SP.8c (b)) — built 22 Dec (round 309): the setting worked out once a check, not once an unknown word; typing's flags a little less (small, 60 keys 78.0 → 73.2 ms); another chapter at 600 words 90.4 ms, SP.17's 80 missed. Tested in round 310; [~] only because the target is missed. The writer, 23 Dec: "the tests are close enough to be accurate and say they are roughly what is expected": the near misses (90.4 of 80, Feedback 82 of 80, Revise shown again 32 to 37 of 30) are accepted as they are; `[x]`.
- [x] [S.3](pieces/330-S.3-small-changes-the-writer-said-yes-to.md) Small changes the writer said yes to (S–M) — built 20 Dec (round 241), for review. "Show another way" under a reply, on a click only (`src/ui/another_way.py`); the two "Delete what was learned…" buttons named apart; the voice lines on in the Tests tab and the passage critique (119 tasks measured, none over its room; `fits_baseline.json` still empty); Export Audio's reformat for speech works, with the text read as written when it fails.
- [x] [S.4](pieces/331-S.4-the-critiques-files-named-by-project.md) The critique's files named by project (S–M; needs R.7) — built 20 Dec (round 242), for review. `<project>.critique_history.json` and `<project>.critique_resume.json`; the folder's old files read where they are and never changed; an old run taken only where it is clear whose it is (`src/data/critique_files.py`). First written at the next critique.
- [x] [S.5](pieces/332-S.5-remember-the-interview-and-what-was-read.md) Remember, the interview, and what was read (S) — built 20 Dec (round 243), for review. Remember and the interview's height were already mended by phase E (501 px, from 635); what the model read of a chapter is in the tension chart's tooltip.
- [x] [S.6](pieces/333-S.6-words-and-marks-that-went-astray.md) Words and marks that went astray (S; needs SP.12) — built 20 Dec (round 244), for review. A draft in a window of its own closes with its project, its words saved first; a folded stage keeps the chosen chapter's mark; the Timeline follows the acts; "Not counted yet" keeps its order; every look through a window's parts is `kind_words.kids` (E.11 (c)), held by a test.
- [x] [S.7](pieces/334-S.7-the-rephrase-window-on-a-small-model.md) The Rephrase window on a small model (S–M; needs X.12) — built 20 Dec (round 245), for review. A model of 4,096 tokens rephrases a passage, and the window says what it left out; a model with room is sent what it was sent, letter for letter. Never left out: the passage, the styles and tones chosen, your notes, your voice, the rules (`src/ai/rephrase_prompt.py`).
- [x] [S.8](pieces/335-S.8-plots-preview-shows-what-is-sent.md) Plot's Preview shows what is sent (S; needs X.13) — built 20 Dec (round 246), for review. The Preview is the request itself, made by the lines that send it, for the model that will answer; a long talk's summary is made only on sending, and the Preview says so (`src/ai/plot_ask.py`).
- [x] [S.9](pieces/336-S.9-the-studios-requests-in-the-sweep.md) The Studio's requests fitted and in the sweep (M; needs X.1, B.9) — built 20 Dec (round 247), for review. Every request of the Video Studio is fitted to the model and says what was left out; a long chapter is read whole or in parts, a long storyboard made in rounds; 12 of its requests are in the sweep, none over its room (`src/video_studio/studio_requests.py`).
- [x] [S.10](pieces/337-S.10-the-critique-prompts-to-the-standard.md) The Critique tab's prompts to the standard (M; needs X.14) — built 20 Dec (round 248), for review. All eleven meet it (none did): in the prompt bank, the house rules once, the kind's own words (`src/ai/critique_prompts.py`, `prompt_standard.py`). What is asked is the same, and answers are read as before.
- [x] [S.11](pieces/338-S.11-the-analyze-prompts-to-the-standard.md) The Analyze reports' prompts to the standard (S–M; needs S.10) — built 20 Dec (round 249), for review. Six of the seven and the promise check meet it (none did); Claims was put back without the house rules by S.14 (`src/ai/analysis_words.py`). S.11 (a), mended 20 Dec (round 261): the promise check keeps the last item of each list (`PromiseChecker._parse_check_result`); its test failed before and passes; tested in the test round (round 263): the full suite, 10,313 passed, none failed.
- [x] [S.12](pieces/339-S.12-the-tests-tabs-prompts-to-the-standard.md) The Tests tab's prompts to the standard (M; needs S.10) — built 20 Dec (round 250), for review. Twelve of the seventeen, the emotional arc and the relationships meet it (none did); Who knows what, Wants and subtext, Emotion, Hook and opening and Setups and payoffs were put back without the house rules by S.14 (`src/ai/tests_words.py`).
- [x] [S.13](pieces/340-S.13-the-judges-prompts-to-the-standard.md) The judges' prompts to the standard (S–M; needs S.12) — built 20 Dec (round 251), for review. All eleven meet it (none did): the flag judges, the repetition and readiness judges, story check, the overly-descriptive check, the passage critique. **54 of 119 tasks meet the standard now (11 before);** the 65 left are in S.14's Outcome, with the Studio's 12.
- [x] [S.14](pieces/341-S.14-the-model-runs.md) The model runs, and the two answers (M; needs S.13) — built 20 Dec (rounds 252 and 253), for review. Full suite: 10,176 passed, 120 skipped, none failed, 17 min 57 s. The changed prompts measured on the box and on Gemma 4 (`scripts/measure_standard.py`): six that did worse went back to their old words (Claims, Who knows what, Wants and subtext, Emotion, Hook and opening, Setups and payoffs); the rest no worse. The box's chat explored at the app's lengths, 620 replies: the offline gate passed (+0.043 [+0.010, +0.086]), the policy refitted, still in shadow. X.13's short chat and X.13b's interview no worse on Gemma 4. And the two answers of 20 Dec (round 253): S.4 (a) as built, with a test; S.6 (a), the Timeline's "In an act you have taken out". S.14 (c), done 20 Dec (round 262): the settings learner's long test runs 20,000 updates (24.1 s alone, from 120.2; 24.2 s in the test round's full suite, round 263, none failed).

**Cut** (see [cut.md](cut.md)): 5.1, 5.2, U.4, U.5, 9.4, 10.1

**Briefs brought up to date.** On 24 November 2026 every remaining brief that
phase 3, D.3 or 2.5 affects gained a section, *What has changed since this
brief was written*, above its *Review notes*. A session reads it with the
brief. When a later piece changes what a remaining brief assumes, add to that
section in the same session.

### Where the interface gets simpler

Simplifying the interface is not one piece. It is rule 13 on every piece,
plus these:

| Piece | What it simplifies | State |
|---|---|---|
| [0.2](pieces/02-0.2-map-the-screens-count-the-clutter-decide-what-me.md) | Counted every screen's clutter and agreed what merges ([screens.md](screens.md)) | Done |
| [U.1](pieces/04-U.1-shared-interface-parts.md), [U.2](pieces/05-U.2-screenshot-and-clutter-count-harness.md) | Shared parts, and the harness that counts buttons, menu items and sections | Done |
| [D.3](pieces/48-D.3-one-issues-list-in-the-side-panel.md) | One issues list in the side panel | Built; old Style tab retired in D.6 |
| [D.6](pieces/48b-D.6-retire-the-trial-screens.md) | Removes the old screens kept on trial; brings the counts under the baseline | Built, for review: every count at or under the baseline |
| [D.1](pieces/44-D.1-tidy-the-right-click-menu.md) | A short right-click menu (11 → 9 with a selection); flag fixes back in the Write tab | Built, for review |
| [D.7](pieces/48c-D.7-show-less-at-once.md) | Write screen 24 buttons to 19, grouped by row; a shorter hover card; the Companion opens what fits the stage; Drafts into File | Built, for review |
| [D.8](pieces/48d-D.8-one-look.md) | One main button a screen, one set of colours, one spacing (1,014 inline styles today) | First session done: 10 files clean |
| [D.9](pieces/48e-D.9-fewer-interruptions.md) | Messages that need no answer stop opening a box (329 today) | First session done: 49 quiet |
| [D.2a–c](pieces/45-D.2a-one-improve-window-design.md) | Three help windows become one | Built, for review (D.2b, D.2c): Rephrase, Suggestions and Overly descriptive? open one Improve window (tabs Suggestions · Critique · Rephrase · Expand), from every place that opened them, the draft window too; right-click counted 7 / 11 (was 9 / 13); the old three windows behind one switch until you retire them |
| [D.4](pieces/49-D.4-fewer-top-level-tabs.md) | Ten top-level tabs become five; one way to detach a screen, and the "⧉ Own window" button goes | Built, for review: 5 top-level tabs (baseline 10); the old ten one switch away in Settings |
| [D.5](pieces/49b-D.5-analyses-run-as-critique-reports.md) | Six analysis windows become Critique reports | Built, for review: no count rises (Analyze ▾ keeps its eight entries; the links are inside the report); old windows retired after the trial |
| [U.3a](pieces/50-U.3a-fit-and-scroll-sweep-the-screens-used-most.md), [U.3b](pieces/51-U.3b-fit-and-scroll-sweep-the-remaining-screens.md) | Every screen fits and scrolls | U.3a and U.3b done (26 Nov); a second U.3b session optional |

**Suggested order:** D.6, D.1, D.7, D.9, D.8, D.4, D.2, D.5, then U.3. The
first five change only what is shown. D.4 also reads saved window layouts and
D.5 adds kinds to critique history; their briefs say how older files and
older versions of the app stay safe.

**No piece here removes a feature.** Each starts with a capability checklist
and is not done until every action has a home (rule 11, decision 10). Each
follows rule 11's *Updating the app*.

**Where the counts stand** (the harness, against `screens_baseline.json`,
after D.6, menus counted by decision 11): every count is at or under the
baseline. Companion 15 buttons (baseline 18) and 7 sections (7); the Style
tab's 15 buttons are gone (side panel 3 tabs, was 4); Write 19 buttons (24)
and 29 menu items (29; 53 counting every item); right-click 9 entries
without a selection (12) and 13 with one (22); Critique 6 buttons (11).
After D.4: 5 top-level tabs (baseline 10), now counted by the harness.
After D.2b: right-click 7 and 11 (✨ Improve this ▸ counted as one group,
decision 16; the baseline was lowered to match). The Improve window is
counted (Suggestions tab 10 buttons, 1 section, 3 tabs) but not yet in the
baseline. After D.2c: 4 tabs; the Rephrase tab 12 buttons and 2 sections
(▸ Change options and Talk it through), its 25 options out of view until
opened (the old Rephrase window had 9 buttons and the 25 options in view).
New baselines wait for the writer's agreement.

## Decisions

### Settled

0. **Cuts.** Six pieces are cut to keep the app uncluttered: 5.1, 5.2, U.4,
   U.5, 9.4 and 10.1.

1. **Publishing goal.** The goal is a publishable manuscript. The writer sets
   the route (agent submission or self-publishing). Length is information,
   never a target. (1.1)
2. **Where the scorecard lives.** The front page of the existing Critique tab.
   (2.1)
3. **Who moves a chapter's stage.** The writer, by hand or by telling the
   assistant, and can always move it again by hand. The app only suggests.
   Novellas are kept and treated like the main manuscript. (3.1)
4. **Smallest screen.** 1024 × 600 and up, using whatever room the screen has,
   with scrollbars and nothing squeezed. (Rule 12)
5. **What merges.** Merges are fine: one Improve window, the Style tab into the
   Companion, fewer top-level tabs. Each is still built alongside the old
   screen and retired after you have used it. (D.2, D.3, D.4)
6. **LanguageTool.** Used whenever available, with its larger data offered among
   the downloads in configuration. (P.6)
7. **ProWritingAid.** Feature parity is the aim for writing reports and story
   analysis, and the writing habit. Out of scope: plagiarism checking.
   After the first working product: integrations (YouTube, KDP, Barnes &
   Noble) and community (on its own web page). (Open decision 2.) (Phase P, 7.3, 8.2, 9.3)
8. **Ratings.** Shared across projects and grouped by voice. (Phase V)
9. **What publishable means.** The professional editing stages, in order, as
   defined by the Editorial Freelancers Association and Editors Canada.
10. **The simplest interface, nothing cut.** Agreed in 0.2: the simplest
    interface that is still intuitive and easy to understand, **without
    cutting any feature**, and backwards compatible (rule 11). Menu entries
    that open a merged screen stay as shortcuts.
11. **Tab grouping.** Ten top-level tabs become five: Write · Story (Plot,
    Characters, World) · Revise (Critique, Prose Profile, Attributions) ·
    Publish (Publishing) · Studio (Visuals, Video Studio). Every screen can
    still be detached on its own. (D.4)
12. **Side panel and Improve window.** The Style tab folds into the Companion,
    and its switches for each check go into the ✓ Checks ▾ menu (D.3). Feedback
    stays its own tab. Rephrase, Suggestions and Overly descriptive? become one
    Improve window, while AI Thesaurus and Ask stay separate (D.2). The six
    Analyze ▾ analyses run as Critique reports (D.5).
13. **Look and feel.** The points in [look-and-feel.md](look-and-feel.md)
    stand as written, with the changes agreed in 0.2. Settled when the writer
    asked for U.1 to be built.

27. **The design pass may add labels (1 Dec).** To come as close to the Stitch mocks as the app can, a screen may move its own buttons within it, show an empty-state card, and carry small labels made from names the app already has (a breadcrumb such as "Revise / Critique", numbered set-up headings, a count badge). Still no new feature, button or box of figures. N.8b and N.9 onward are built to this.
28. **Drafting through the chat is not promoted (4 Dec).** The writer: "this is more of a hidden feature buried in chat. we really don't want to promote it." It is reached by typing in the chat only. No button, mode, menu, placeholder, suggestion or help text names it; the chat says it can only when asked. The chat asks for what is missing before it writes, with no cap on rounds, and will not draft while a must-have is unknown. (A.11 to A.26)
29. **The beat window (4 Dec).** The writer asked for "a side by side comparison tool where users can also pick parts they like and craft their own in a beat", with "a fairly small side or top bar" of the voice, continuity and plot figures, working "on smaller laptop screens". It is a new window, agreed under rule 13, opened only by the chat (decision 28 stands: nothing on screen offers it). What the writer accepts in it is the beat's prose and its training pair. (A.23b)
30. **A chapter revised from its critique (4 Dec).** The writer asked for "a feature in the critique and via chat that takes the critique and allows users to create a revised draft of an existing chapter, highlighting the changes for acceptance or rewriting". Unlike drafting (decision 28) this one is offered on screen: one button, **Revise from this critique…**, on Revise ▸ Critique, agreed under rule 13 by the request. Changes are highlighted in the chapter itself; a highlight means "not yet yours" and is cleared only by the writer (accept, put back, rewrite, or all at once). The highlights are drawn over the text and kept beside the project; a chapter's file never holds one. Nothing is changed before the writer says **Revise it**. (A.27 to A.36) *4 Dec, the writer's answers: the revised text goes into a **new draft made by the AI**, highlighted where it changed and nowhere else; the writer goes to each highlight and accepts one at a time; the finished draft is made the main draft through the tool; the draft that was main is kept, and the writer may delete it through the tool. This replaces "highlighted in the chapter itself" above.*
31. **A piece of a chapter is changed in the draft that is open (5 Dec).** The writer asked to "work on pieces of a chapter within the existing draft" through the chat. A change to a passage goes into the open draft, only after **Make the change**, in one Undo step, highlighted until the writer accepts it, puts it back or rewrites it; no new draft is made for it. A critique's whole-chapter revision still makes a new AI draft (decision 30). The chat never guesses which passage is meant: it is sure, or it asks. No button is added: the answers are under the reply and on a right-click of the highlight. (A.41 to A.46) *5 Dec, the writer, on section 3's A.41 (a), A.42 (a), A.44 (a) and (b) and A.45 (a): "the recommendations are correct." Settled as written above; Write mode is also shown the words it replaces.*
32. **A genre's conventions are questions, never rules (6 Dec).** The writer asked to "bolster the prompts for specific genres" from "literature and academia", "without sacrificing creativity" and "leaving room for creativity that pushes the boundaries of genres". So: what a genre usually does is given to a model as what its readers expect, with a known book that did otherwise beside it, and is asked about, never enforced; no check fails and no outline or draft is refused because of a genre; what the writer breaks on purpose (**On purpose**, Prose Profile) is not asked about again and is read for whether it lands; the writer's voice, plan and rules outrank every card; a note that comes from a convention is the model's reading (decision 3) and a revision never acts on it without the writer's tick; sources are named, never quoted; each use is kept on only while it does no worse with the card than without it. (A.48 to A.53)
33. **A chapter is written one beat at a time, into the chapter (6 Dec).** The writer asked that a full chapter be written "beat by beat through the outline", each beat "into the chapter window and not into the chat window", with "enough context" for continuity and long beats split. So: a request to write a chapter whose plan has beats writes one beat per request in the plan's order, each with the story around it, and puts each in the chapter as it is done; the chat only says where it is; the writer's text is never written over (asked first, kept as a revision, **Undo all**); A.24's talk-it-through session stays a choice. The chat asks about each beat before writing it, one version a beat, and the length is the writer's, recommended from their own chapters (A.55). Before each beat the editor talks it through, knowing the story (the people's pages, the world, the chapter before and so far, the genre), gives its read of the beat first, and on request its own version of the beat, which goes in the plan only when the writer says so (A.57, A.60). When the chapter already has a draft, the writer is asked first: revise it, redo it (keeping the pieces they choose, word for word), a new draft, or write after it; the old draft is saved among the chapter's drafts (A.61). (A.54, A.55, A.57, A.60, A.61)

34. **One project, its subprojects (10 Dec).** The writer asked to "organize around projects in the left sidebar", with subprojects of any type ("novellas would become a subproject"), the interface changing to match the one clicked "instead of completely changing everything", the project's world, characters and encyclopedia shared by all, and a way to "bring in plots, writing, and information from each of the other sub-projects"; with backwards compatibility, nothing overwritten and the style kept, each in capitals. Their answers the same day settle it: the sidebar lists the **open project**; the **project is the title layer** and a click on it goes to its own screens (the timeline, the world, the characters); **each subproject has a plot of its own**, and an existing novella keeps sharing the plot it shares until the writer gives it one; a plot is **brought in as a link** (the whole plot or chosen parts), read from its owner so it changes as its owner changes it, read-only where linked, **never a copy**; the project's **timeline in World** connects to subprojects and their plots, and is optional; another subproject's part or plot can be **shown beside, read-only**; a model is given the subprojects this one links or is adapted from, **others a tick away**, each use measured and on only where it is no worse; **one level** of subprojects, with **groups** that are only headings; another project file can be **added as a copy**, a preview first, its own file never changed. **What this allows under rule 13:** the Beside window, Bring in ▸ on Story ▸ Plot, Reads from ▸, the connections on the timeline, and the title card's four links; each is shown only in a project with more than one subproject except the title card, and a Novel with one subproject has no count above the baseline. **What stays as it is:** nothing stored is renamed (`manuscript`, `story_planning`, `subprojects`, `"main"`, `Subproject.kind`); the project file's format does not change; two new files beside the project (`subprojects.json`, `plots.json`) are written only once used; an older version of the app opens a project that uses all of it. The design is [subprojects.md](subprojects.md). (J.1 to J.14)

35. **Settings tuned as it writes (11 Dec).** The writer, with too little data yet to fine-tune on, asked for "a reinforcement learning controller that dynamically tunes inference parameters (temperature, top_p, min_p, repetition_penalty) for a Qwen model during generation", the engine as the environment and "logprob entropy, n-gram repetition, generation length, latency, and task verifier feedback" as the gauges, with a Gymnasium environment, "reward shaping to prevent mode collapse or oscillation, and an offline-to-online training pipeline". Settled in the design: an episode is one generated text and a step one segment of it (the whole reply where an engine cannot change settings part-way, as the box cannot today); the action is a target level for each setting on a small grid, moved one level a segment; the reward is the existing verifiers at the end, the writer's answer when it comes, and shaping from a potential that cannot be farmed, with costs for moves, reversals and the shield; data is collected offline on **invented prompts only**, with every action's probability logged; a policy is learned cautiously (pessimistic per reply, implicit Q-learning per segment) and judged offline with an interval and then live; in the app it runs in shadow first and acts only where it was measured no worse than today's fixed settings on every check and better on one (the rule of A.53), by the writer's word, and goes back to shadow by itself if it does worse. **What it may not do:** change a prompt, a task's model or what is done with a version; act on a task whose answer is parsed; store text in its log; train inside the app; add a settings page (one row in the per-model setup, rule 2). **Known before building:** A.40's fixed "sampling" way did not win, so the controller is not assumed to; T.3 is the place to stop. The box gives each written token's probability but not the distribution, so the gauge is surprisal, and it does not carry a reply on, so on the box the controller acts once a reply until a route that does is found or added. Gymnasium is a development dependency only. *11 Dec, later, the writer: "chat output is the priority of this feature. can we also make sure we include feedback questions in the chat if enabled. users should be able to enable or disable the RL process".* So: the chat's prose reply is the first task logged, learned, shadowed and turned on; two ticks beside the data-collection ticks, both off until ticked, turn the whole process and the chat's questions on (off: every request is byte for byte today's, with **Delete what was learned…**); a quiet line under some chat replies asks how the reply was, seldom, and no answer is never a bad mark (T.1b). The per-reply model is a Bayesian linear model on structured features (its own piece, T.2b, at the writer's word: "please include the function approximation function, a bayesian linear model on structured featurs, in the plan"): each setting coded against today's, so with no data the choice is today's and an action is used only when it beats today at the low end of its interval; the app updates it from each answer within a bound; trees are an offline comparison and a network is used per segment only if it beats a linear fitted-Q. Build order: T.1, T.1b, T.1c, T.2, T.2b, T.3, T.5, T.4, T.6. The writer, 11 Dec: "We should avoid in our tuning and collection attempts from inundating users with prompts regarding the quality of output. we could do it in bulk and pick and choose appropriate responses." So every question about a reply's quality, in any feature, passes one gate (one a day in all, quiet for a week after Not now, for a month after three are ignored), and the main way of answering is in bulk: the app notes the replies that would teach most, with no text, and the writer looks over ten at a time when they choose (T.1c). The design is [sampling_controller.md](sampling_controller.md). (T.1 to T.5, T.1b, T.2b)
36. **The right context, for whatever model is picked (11 Dec).** The writer asked to "look at the prompts for each task and make sure the ruls, prompts, and context are appropriate for the tasks, that our RAG finds the best context, and that the context leaves enough room for input and output tokes in the models the user configures for a task. the models are not set in stone and can be changed. lets ensure we can tune the RAG retrieval based on user feedback." Every module that sends a model a request was read (82 files; findings in [right_context.md](right_context.md)). Decided: the model's window decides how much is sent and its tier only how it is said; the reply is sized first, from what the task must produce, and a reply is never cut unseen or read as an answer when cut; one budget and one way in to the search for every task, proved by a sweep over models of six sizes and by a test set with a score; better scoring and finding by meaning are kept only if that score rises; a prompt's wording changes only with its measure before and after; the writer's marks on what was found act at once in their project, and the order is corrected across projects by the same Bayesian linear model as phase T, in shadow until the writer turns it on. Private details reach no model and no log. Asked the same day whether reinforcement learning would help the character interviews and voice matching: the prompt is the larger lever, so it is mended and measured first (X.13b: a no-model measure of a voice; one voice block; nothing shown from later in the story than the point asked about); the settings controller then takes the voice as part of its goal (T.6), flat inside the voice's own spread so parody is never rewarded, and checked against the writer's own ear. (X.1 to X.14, X.13b, T.6)
37. **The main tabs on two lines (11 Dec).** The writer: "Lets change the main area tabs a bit. Anything attached to the product [project] should be on its own line followed by subproject specific tabs. Plt [Plot] should be attached to the subproject". Their answers the same day: the project's line first (its name, then Characters · World · Prose Profile · Visuals), then the open subproject's (its name, then Write · Plot · Revise · Publish · Studio); Prose Profile and Visuals on the project's line; Plot on the subproject's line now, still showing the project's one plot until J.5 and J.6. **What this allows under rule 13:** `top_level_tabs` 5 → 9, the same ten screens; the Story group is gone as a group, Prose Profile leaves Revise and Visuals leaves Studio; nothing is removed, every old way in still lands. The breadcrumbs and hints that named Story follow the lines. (J.4b)
38. **Dataset Curation (12 Dec).** The writer: "In the model tools. We are moving model training to its own tool. We want to leave the training and validation set curation, export, deletion, and aditions from other sources. We only want to drop the model training. Leave the import from the model training library, rename the module Dataset Curation, and ensure we can import models from a file system, hugging face, dvc, or other common tools. When complete, remove dead code. DO NOT delete directories unless all files are removed. ENSURE removed code is not referenced by anything used in the exsiting tool. ENSURE backwards compatibility". Their answers the same day: what is imported is datasets (a file or folder, Hugging Face, DVC, a git or http URL, S3 and the like, in the Corpus Library); "the import" that stays is the Corpus Library; testing a trained model in the studio and converting it to MLX go with training, and 🗑 Manage trained models… becomes a shortcut to the Local Models Hub. **What this allows under rule 11:** Train, Test and Model management leave this tool (training is the new tool's), with Train on Modal, the training report, the drift check and the preference stage; every old import of `training_tool_window` still works and the launcher's tool id stays `"training"`. The one feature that would have been stranded, bringing back a built-in model the Hub hid, moved to the Hub. **Rule 13:** tt_window sections 0 → 1 (the readiness box, from the Train page). (Y.1)
39. **A Studio for each subproject (12 Dec).** The writer: "We need to move the Video studio into the subprojects. This would mean allow it in a novella, as a video series, as part of a podcast, or pretty much anything. ENSURE backwards compatibility. Ensur we can bring in subproject data into the video series and create video series if the video studio for a project is currently populated. Update the tabs accordingly." Their answers the same day: a project whose Studio already has cards is **offered** one Video series (a quiet line and a preview; until yes the project is exactly as today; an episode's own video stays with its episode); the series holds **a video for each chapter** that has cards, with an empty script, named after it and marked Adapted from it, each card under its video; a Studio can bring in **a part's text, its plot, its cards linked, its cards as a copy**, and "manuscript and other information that could be useful context"; and in a Video series the line reads **Write · Studio · Plot · Revise · Publish**. **How it is kept backwards compatible:** every card of every subproject stays in the project file's `video_studio`, in today's shape, so an older version shows them all; the new `<project>.studios.json` holds only which Studio a card is in and each Studio's look; a subproject from before keeps sharing the one Studio until the writer gives it its own; no file under `<project>_video_studio` is moved. **Rule 13:** what is added (the offer line, the line that gives a from-before subproject its own Studio, **Bring in…**) is agreed by this request and shown only where it applies; `top_level_tabs` stays 9. The design is in [subproject_studios.md](subproject_studios.md). (Phase B: B.1 to B.11)

40. **An embedding model is installed and chosen as a local model is (15 Dec).** After downloading `BAAI/bge-small-en-v1.5` in Terminal, the writer: "same as with local models we should allow it to be chosen and installed via settings and local models." So an embedding model has a card on Settings ▸ Models (Download, **Use for search**), a tick in **Add a model…**, and Add, Download and Test in the Local Models Hub; and **Search by meaning** is always shown in Task Routing, which answers question X.7 (b). It stays Off until the writer chooses (rule 2), is never offered for writing, and never an online provider. **What rises, agreed by this request:** one row on Task Routing and the embedding models' cards on Models. Piece X.7b.
41. **A new frame: one list, one page, one panel (15 Dec).** The writer: "We need to further simplify the UI … Most writing tools are much simpler", then "Something like vellum is extremely simple. I also like the preview view.", then "this will all be post J in its own feature branch as it is tricky. we still need all the features and views but a simpler and easily understandable UI with an easy learning curve", and, on reading a first plan that kept today's layout behind a switch: "as this will be a new feature branch we will build it. look at the new pieces, make suggestions and move on. we don't need a classic view". **What is planned:** the list at the left is the way to every screen (the nine tabs become its rows), Write has one line of tools (the ribbon's Review, Insert, Draft and Tests become menus of those names), the side panel is Preview · Planner · Feedback · Chat (the Companion inside Feedback), and **Preview**, new, shows the open part as its export will look. **How every feature is kept with no second layout:** the branch is the trial and the main line keeps today's layout until it is merged; a capability list written from the running app before anything changes (`tests/data/layout_capabilities.json`) has a test for every line; the new frame is a different drawing of the same parts, never a second set; what a piece stops drawing stays built and hidden, and shows again if the new drawing cannot be built, until E.12 takes it out after the last gate; a test that pinned the old drawing is changed to prove the same capability in its new place, and listed. **What this allows:** under rule 13, `top_level_tabs` 9 → 0 shown with the screens as rows of the list, Write's `inner_tabs` 5 → 0, the Preview tab in the place the Companion's tab leaves (`side_panel_tabs` stays 4), each figure agreed at a part's gate; under rule 11, "trial, then retire" is done by the branch in place of a second layout, and existing tests of the old drawing may change. The two lines of decision 37 are no longer drawn. **The one thing that goes:** dragging the subproject's tabs into another order, which was never stored. **Not agreed yet:** Find anything (E.10), a new control, waits for a yes to question E (c). Nothing is stored in a project. After J.14, on a branch the writer makes. The design is in [simple_layout.md](simple_layout.md). (Phase E: E.1 to E.12, with E.2b)
42. **Articles, op-eds and papers, in the new frame (17 Dec).** The writer: "we need to work in is academic writing and journalism as well. journalism is fairly ripe for AI as it is formulaic but could also include op-eds. These should be worked into the tool with the new look and feel phases". **What is planned (phase Z):** a part gains a *form* under its kind, kept in one table, which gives its outline, its usual length, its line for a model and its measures; Journalism's forms are News story, Feature, Explainer and Op-ed, an Editorial series' are Column, Essay and Op-ed; a sixth kind, **Academic writing**, whose parts are a paper's sections, with references, citations in four styles, a reference list, a package and an export of its own. **The rule the phase is built round:** a model drafts only from what the writer put in the part's outline cards, and the app lists, with no model and with no setting to turn it off, every figure, name, date and quotation in a draft that is not in them and every citation that matches no reference; a draft never adds a source; both are measured on invented text before the wording is on. **Private stays private:** the sources file is still never put in a prompt; a name or a quote reaches a model only when the writer puts it in a card; an interview brought in is kept in a file of its own and is never sent or exported. **In the new frame:** no new tab, screen or row; each thing goes where phase E's frame has a place for it, so the phase is built after E.8 on the branch that holds phase E. **Agreed by this decision for rule 13:** the new kind's screens are new figures in the baseline; Journalism and Editorial series gain the entries the design file's table names; nothing rises for a Novel. **Not in the phase:** footnotes, figures, tables, equations, LaTeX and PDF, reading PDFs, a DOI looked up on the network, a plagiarism check, and a record of what the models wrote. Decision 18's list of kinds becomes six. *Built 21 Dec, Z.1 to Z.17; the rule "only from the cards" is on for the server and off for a model on this computer, and the list of what is not in them always runs.* The design, and what was built, are in [articles_and_papers.md](articles_and_papers.md).
43. **Speed, from what was measured (18 Dec).** The writer: "can we look for and plan out some speed improvements as well?" **What was done first:** the app was timed on invented projects (3 chapters of 600 words; 40 chapters of 5,000 words with 60 people and 80 plot events), with no screen, no model and nothing of the writer's, and each wait was traced to its code with Python's profiler. **What was found:** the window takes about 1.9 seconds and 477 MB to build, about one second and 248 MB of it loading `torch` and `diffusers` for the Studio screen to answer a question whose answer is always the built-in backend (974 ms and 229 MB without it); the stored results of the checks are read from disk and parsed 6 times for each chapter opened, 154 times in the seconds after a large project's first chapter opens, and again each time Revise and Publish are shown; there are pauses of 210 to 255 ms just after typing stops in a 5,000-word chapter; a chapter takes 317 to 343 ms to open at 5,000 words; a large project holds the window for 346 to 365 ms, most of it the search's index; Plot builds all its cards again on every showing (169 to 174 ms with 80 events). Typing a key (7 to 10 ms), saving (12 to 18 ms) and the other screens are fast enough. **What is planned (phase SP, eight pieces):** a kept measuring script and baseline; then one cause a piece; then a sweep that can be run again after phases E and Z. **The rules it is built round:** measured before and after, on the same sample; nothing looks, reads or is stored differently; no write is dropped, put off or moved; work put off is finished before anything needs it; a remembered answer is tested by changing what it was made from; no `gc.collect()` is removed; tests count and never time; a target missed is said. **Left alone, with the reasons:** building each screen when it is first shown, and keeping one chapter editor instead of a new one for each chapter (both cross what phase E is about to redraw). The design and every figure are in [speed.md](speed.md). The phase is named SP because the only single letters left, I and O, read as the digits 1 and 0.
44. **Every level, and every point of change (20 Dec).** The writer: "prose profile is at the project level. at the project level, we should analyze prose for the project. these should also be per subproject … We should be able to drill down into the subproject and chapter/document/etc. … Visuals should let us create variations of visuals and attach them to projects. This way, we can visualize how characters, worlds, and other elements change. In each project, we should have a worldbuilding element that allows us to capture worldbuilding components at each point of change." Their answers the same day: every piece built first and tested after, the sweep running everything; "a point of change might be anywhere on a timeline, within an act, or in a chapter. it is based more on defining events", so a point of change is a plot event or a world event the writer marks, on the timelines the app has (no second timeline); "a variation is a separate picture with notes and an attachment to the timeline"; a large project's analysis runs in the background; and "be mindful of users resources … a chromebook with few resources. This tool is the free hook into what we hope is a publishing ecosystem", a standing rule of the phase (R1), offered for the rules above (checklist section 3, PC (f)). **What is planned (phase PC):** Prose Profile measures the whole project, a subproject or a part, drilled down from the project or started at a subproject, in the background, part by part; points of change marked on the plot's and the world's timelines; a record of what changes in the world at each point, with any element shown as of a point; pictures attached to what they show and to a point, and variations made from them. **Stored:** one new file beside a project, `<project>.changes.json`, and a pictures folder for pictures brought in from files, each made only when used; a generated variation is a `generated_images` entry as today; nothing added inside the project file's models; a Novel's file byte for byte. **Agreed by this request for rule 13:** a Prose Profile row under the open subproject, a Changes row under World with its section, Measuring ▾ and Show ▾, and the menu entries the design names; nothing else rises for a Novel. The design is in [points_of_change.md](points_of_change.md).
45. **Work is kept in the app's own folder, never in a project (20 Dec).** The writer: "is there a way to store chapter metadata moving forward to avoid looking at every paragraph and only look at changes? … What about saving the index and cache things if a user's resources allow? Ensure backwards compatibility." **Decided:** what the app works out from text that has not changed (the marks under the words, a chapter's figures, each passage's counts for the search) may be kept from one time to the next, through one module (`src/data/kept_work.py`), in `~/.creativeos/kept/`, as the vectors of Search by meaning already are. **Never in or beside a project,** so rule 11 holds without a new format: a project from before opens, looks and saves unchanged, and an older version of the app sees nothing new. A kept thing is found by a hash of the text, of every setting it depends on and of the code that made it; one that is not understood is treated as not there; no sentence of the writer's, nothing private and no model's answer is kept; it is never the only copy, and deleting the folder loses nothing. How much is kept follows the machine: nothing on disk under 2 GB free, 200 MB at most. **Measured first** (SP.13), and a kind that does not earn its place is left out. On this Mac the gain is work in the background, not a wait: the plan says so. Design: [speed.md](speed.md), *Work kept from one time to the next*; pieces SP.13 to SP.16.
46. **A chapter's editor is built ahead, and never used twice (20 Dec).** The writer, of the wait when a chapter opens (202 ms at 5,000 words, about 105 of it the editor built from nothing): "please plan the wait." **Decided:** the next editor is built in quiet moments, empty and hidden, in short steps, and is given its chapter when the writer chooses one (SP.17). **Not decided for:** one editor kept and given each chapter's text. It saves the same time, but an editor that has held a chapter carries that chapter's undo history, marks, notes and work in hand, and one thing missed puts part of one chapter in another. So an editor still has one chapter, once, and is deleted, as today. A spare does nothing while it waits, is thrown away when the project, subproject, kind or theme changes, and is not kept on a machine with under 4 GB. Design: [speed.md](speed.md), *The chapter's editor built ahead*.

### Open

1. ~~**Look and feel.**~~ Settled: see settled decision 13.
2. **Parity scope.** Confirm the three things left out of parity in settled
   decision 7.
   *24 Nov 2026, the writer: "we want parity to place our app on par with
   others." Parity stays the aim, measured against other writing apps as
   well as ProWritingAid.*
   *Settled 24 Nov 2026 for two of the three: plagiarism checking stays
   out. Integrations come in and will be a major part of the app (publish
   videos to YouTube, push to KDP and Barnes & Noble), but **later: after
   the first working product**, so no piece in this plan builds them yet.
   **The writing habit is in scope and important** (goals, streaks and
   the like, as ProWritingAid offers); it needs a brief of its own.
   **Community** comes after the first working product, on a web page of
   its own rather than in the app.*
3. ~~**Quality target.**~~ Settled 24 November 2026 by the writer: **style
   checks must meet four in five** to be on by default; **spelling and
   overused words stay on.** Built: a new project ticks only the style
   checks that meet it (`check_switches.MEETS_TARGET`: weak intensifiers,
   wordy phrases, hard-to-read sentences, pronouns, acronyms, and the
   writer's own style sheet); P.2b added homonyms (5 of 5 right on its
   marked passages). Existing projects keep their ticks. Was: A
   check is on by default only if four in five of its
   flags are right. Confirm or change after the first numbers from Q.2.
   **The first numbers are in** ([check_scores.md](check_scores.md)); see
   the Q.2 *Outcome* for a suggestion.
   **How much the checks miss** is measured separately
   ([miss_rates.md](miss_rates.md), `scripts/measure_misses.py`): known
   mistakes and contradictions inserted, counted as caught or missed, with
   the rules alone and with a model.
4. **How far to refactor.** R.1 to R.5 are limited to what the plan needs. A
   general split of the 15,000-line main window and the 4,000-line settings
   dialog is left out. Say so if you want it added.
5. ~~**Voice groups.**~~ Settled 25 November 2026:
   - **Broad** means shared across projects; **manageable** means the writer
     can manage the groups (see, rename, move, merge, remove). The reading at
     the top of phase V stands.
   - **How many groups: never chosen; it is how many strong, distinct
     voices there is evidence for** (25 Nov; the writer asked for a way
     that is dynamic, strong and manageable and left the method to the
     session; "square root of n" was an example only). The unit is the
     **voice source**: one project with one narrator (`project_path` +
     `character_name`; no narrator: the project alone), with its ratings
     averaged into one fingerprint. Every source starts alone; the two most
     alike merge, again and again, while the merged group stays strong; it
     stops when the next merge would be loose. What is left is the groups.
     Two books in a similar voice: one group. Three in three different
     voices: three. Twelve projects in four real voices: four. The full
     method is in V.2's *Review notes*.
   - **A project can keep its ratings to itself:** a per-project switch,
     off by default. Its ratings teach only that project and are never used
     for another; the store and its groups still hold them.
   - **Groups grow and shrink with the data** (25 Nov, agreed): a source
     counts once it has enough ratings (about 30, set from the writer's
     data); until then it is **Unsorted** and its ratings are used as
     today. At a check (start-up, when a source became ready or the ratings
     grew by about a fifth; or on request) a newly ready source joins the
     group it is alike or starts its own, groups that have drifted together
     merge, and a source that has drifted away leaves. "Alike" and
     "different" are two thresholds with a gap between them, so nothing
     flips back and forth. Groups the app made change by themselves; a
     change touching a group the writer made, named or placed a source in
     is proposed and waits for them.
   - **The writer can set starting groups** (agreed): name a group and
     define it by a project, a narrator or example passages. Their groups
     anchor the sorting, are never merged or removed by the app (a split is
     only suggested), and ratings placed by hand stay put.
   - **Names** (25 Nov): when a group is created (split, new, the writer's
     own without a name) or two are merged, the model gives it a short name
     and a one-line description (V.3); without a model, the plain-words
     description from the measures stands until one is set up. A name the
     writer gave is never changed.
   - **The writer can combine groups:** select two or more and merge them
     (V.5); the result keeps the writer's name if one had it, else is named
     afresh. Undo restores them.
   - **A manageable number** (25 Nov): the writer manages projects and
     narrators inside groups, not single ratings. The app makes at most
     **8** groups (about the most a person can keep apart at a glance);
     beyond that the smallest wait in Unsorted and V.5 suggests merging the
     closest pair; nothing merges without the writer. The 8 is one
     constant, easy to change.
   - **Groups stay strong** (25 Nov: "we still want the groups to be fairly
     strong when grouped together"). No two sources in a group may be
     clearly different voices, measured against how much each source varies
     within itself, so the bar scales with the data. Strength comes before
     the count:
     - the app never makes a loose group to reach a number;
     - a source that fits no group is its own group, or Unsorted while it
       has too few ratings;
     - a source that clearly holds two voices is treated as two;
     - the writer may still merge any groups; if the result would be loose,
       the app says so first ("these voices differ; rewrites will learn
       less precisely from the merged group") and lets them go ahead;
     - rewrites (V.4) learn first from the closest ratings within the
       group.
   Was: my reading of "broad, manageable", a fixed cap of about eight groups,
   and whether a project's ratings could be kept to itself.
6. ~~**Side-by-side comparison.**~~ Settled 24 November 2026: P.1 is
   dropped. (It was optional and needed access to ProWritingAid.)
7. ~~**Readiness engine design (1.2a).**~~ Settled 23 November 2026 with the
   suggestions in its §10: R.6 first; "needs work" counts as half; overly
   descriptive is shown but left out of the figure until a model judges it.
   Built in R.6, 1.2b and 2.1.
8. ~~**Shared state files.**~~ Settled 24 November 2026: each project gets
   its own state files; the old shared file is read once and never changed.
   ([R.7](pieces/22b-R.7-one-state-file-per-project.md))
9. ~~**Fix all, for every kind of flag.**~~ Settled 24 November 2026:
   every kind with a short fix, **except confused words** (their/there,
   its/it's, then/than, a/an and the like), whose right form depends on the
   sentence: "focus on things that produce value". Built: `fix_all.is_confusable`.
   Was: 3.4's brief said mechanical fixes
   only. At your request the "Fix all N like this" box now covers every flag
   with a short fix, including words that are right in one sentence and
   wrong in the next (their/there). Confirm, or name the kinds to leave out.
10. ~~**Two ways to detach the Critique.**~~ Settled 24 November 2026:
    merge them in D.4: "⧉ Own window" (2.5) and Multi-Window Mode become
    one mechanism, and both entries keep working. Built in D.4
    (`screen_groups`): right-click any tab, the Critique menu and
    Multi-Window Mode use one mover; the ⧉ button went.
11. ~~**What to retire, and the counts.**~~ Settled 24 November 2026: the
    old three-fixes list and the Style tab may go (D.6). A submenu counts
    as one entry when its items are one closely related group (a list of
    synonyms, Novellas ▾, 📚 Manuscript ▾ (was Drafts ▾)); items that are different actions count
    separately even inside one submenu (Rephrase, Suggestions and Critique
    under Improve). Was: Which trial screens may go, and
    whether a submenu counts as one menu entry.
    ([D.6](pieces/48b-D.6-retire-the-trial-screens.md))
12. ~~**The on-device model cannot be shared.**~~ Settled 24 November 2026:
    accepted. A model job started while the
    app was using the on-device model crashed the app. Until 8.1 gives jobs
    and the app one queue, model measurements were run with the app closed;
    since M.1 (28 November) a run waits for the model instead (one model at
    a time, enforced by the app and the scripts).
13. ~~**How far to group the Write screen's buttons.**~~ Settled 24 November
    2026: by row, 24 to 18, nothing hidden more than one click away. (D.7)
14. ~~**How a book-wide fix is made safe.**~~ Settled 24 November 2026:
    chapter by chapter through the editor, each chapter with its own undo.
    No one-click change to chapters that are not open. (9.1)
15. ~~**Where the reverse outline shows.**~~ Settled 24 November 2026: in
    the Critique, so it moves with the Critique into its own window. (7.1,
    7.3)
16. ~~**The One Improve window's details.**~~ Settled 25 November 2026:
    - Tabs: Suggestions · Critique · Rephrase · Expand, with Critique
      second.
    - The right-click ✨ Improve this ▸ counts as one group.
    - The tab is named "Expand".
    - The trial switch starts on.
    - An Expand version can be rated.
    - There is no "Discard your edit?" question: selecting the rephrased
      text replaces the highlighted text.
    - The draft window's Rephrase opens the whole window.

    (D.2a, D.2b, D.2c)
17. ~~**How the book check runs as a job.**~~ Settled 26 November 2026:
    - The job carries on by itself two minutes after the project opens.
    - If the server is gone, it retries every 5 minutes for up to 12 hours.
    - The Mac is kept awake while a check runs.
    - Jobs may run on the on-device model, taking turns with the writer.
    - Stop becomes Pause / Resume.
    - A status-bar line shows on every screen while a job exists.
    - Measurement scripts refuse to start while the app holds the model (a
      later small piece).
    - Switching project pauses the job.

    (8.1a, 8.1b)
18. ~~**Other formats.**~~ Settled 26 November 2026 (the writer's request):
    the app also serves stories that are not novels, keeping every story
    feature.
    - A project has a **kind**: Novel (novels and novellas as today, and
      every existing project), Video series, Podcast, Editorial series,
      Journalism. Chosen per project, changeable later.
    - The shape is the same for every kind (main manuscript, novellas,
      chapters). A chapter is one video, episode or part; a novella is a
      story told over several. A video stands for a chapter in a novel,
      novella or story, and for an episode in a video series or podcast
      (confirmed 26 November).
    - The words on screen are set by the kind and editable per project.
    - An uploaded video goes to the Studio for the selected chapter and
      becomes a card that is refined there.
    - Spoken kinds gain a runtime estimate, hook and retention checks,
      checks for the ear, and speakers and cues.
    - Nonfiction gains a sources list, an unsourced-claim check, real
      people and a timeline; fiction-only checks start off there.
    - Publishing prepares a video package, a podcast package, an article
      export and a series page, as well as the novel and novella export:
      a compilation of a project with its novellas, or one novella on its
      own as a novel, story or short story.
    - It is a new phase after the final sweep. Sending to sites stays a
      later integration (settled decision 7).
    - F.0's design reviewed 26 November (its seven questions, as
      recommended): the default words as in F.0 §1; a true story is a
      tick (not for Editorial series or Journalism, which are always true;
      offered for Novel); a chapter's video is copied into the project;
      the Kind row is the one visible change in a Novel project; script
      marks `## Heading`, `[B-ROLL: …]`, `[MUSIC: …]`, `[AD BREAK]`,
      `HOST: …`; each kind's export takes Publisher Ready's place; series
      status stores only planned, recorded (filed) and published.

    (Phase F)

19. ~~**Each kind, and hybrid projects.**~~ Settled 28 November 2026 (the
    writer's request: "work these features into each project, ensuring
    backwards compatibility"):
    - The project's kind stays; **each manuscript can have a kind of its
      own**, so a novel, its podcast and its video series share one
      project and one world, characters, plot, story memory, style sheet
      and sources.
    - Video gains the two-column script, shot list, teleprompter text,
      captions and the pacing map; podcasts gain talk time, timed breaks,
      the guest sheet and transcript import; articles gain the quote
      ledger, the fact-check sheet, right of reply, corrections and
      headline variants; novels gain series tools and readers' comments.
    - Hybrid projects gain "Adapted from" links, one canon across formats,
      a spoiler guard, a voice for each format, "Start an adaptation" and
      one release calendar.
    - A project from before the phase is unchanged (a Novel byte for
      byte); nothing new is stored until used; no new screens; a model's
      judgement is a note until scored.

    (Phase G)

20. ~~**The open questions of 28 November, and what replaced three
    requests.**~~ Settled 28 November 2026: the writer accepted every open
    recommendation in the checklist's section 3 (recorded there in
    italics). Where a question asked the writer to do work the app should
    do, a feature replaces it:
    - **One model at a time** is enforced by the app (M.1): a lock shared
      by the app and the measurement scripts for the on-device model; a
      model on a server needs none. "Close the app first" is retired: M.1
      is built (round 42), and a run waits for the model instead.
    - **Checks are scored from the writer's own answers** to their flags,
      per kind of manuscript (M.2, building on 4.3), so no passages need
      marking or handing over; the sample scorers stay as a guard.
    - **A model's notes are scored the same way, per model** (M.2): a
      note becomes an issue only after 20 answers at four in five.
    - The small changes the answers asked for are one piece (S.1); the
      keys move to the keychain after phase G (K.1).

    (S.1, M.1, M.2, K.1)

21. ~~**Characters: voice, emotion and an interview.**~~ Asked for 28
    November 2026: "character emotion testing/voice and a character
    interview … with the ability to choose the model to use. Cydonia and
    Skyfall should work." Then: "a tab in the write module called Tests
    where we can highlight a section and determine a character's
    emotional state and personality … add character emotional state to
    the critique and suggestions. Prompts need to be fleshed out."
    - **Write ▸ Tests** (C.1), a fifth ribbon tab, asked for by the
      writer (Write's inner tabs 4 → 5): Emotion, Personality, Voice ▾
      (lines out of voice, test an emotion), Interview ▾; results in
      the Details panel. Skyfall is added to the download list.
    - **The interview** (C.2): the app's chat as the character, knowing
      only what they know by a chosen point.
    - **Emotion in the Critique** (a report, unticked to start) **and in
      Suggestions** (the reading kept by every suggestion; a new Show the
      feeling kind) (C.3).
    - The prompts are written in [character_prompts.md](character_prompts.md).
    - The model is the existing Character task model (`model_for_character`,
      unused on screen until now), with Change… for the session. A model's
      reading is a note until scored (M.2); nothing changes a chapter by
      itself; nothing speaks as a real person.

    (C.1, C.2, C.3)

22. **More tests, and the Tests tab without a model.** Proposed 28
    November 2026, after the writer asked: "are there other tests an AI
    model like Skyfall or Cydonia can help with? Can we build some rules
    so these work if no AI (local, remote server, or online) is
    configured?" Waiting for the writer's answers (checklist section 3,
    "C.4 to C.7"). The detail is in [tests_tab.md](tests_tab.md); the
    prompts are 8 to 11 in [character_prompts.md](character_prompts.md).
    - **Four more tests**, in menus so the tab gains only one button
      (🎬 Scene ▾): **Who said it?** (C.4, under Voice ▾: the speaker
      tags hidden, can the voices be told apart; a figure beside chance),
      **Whose head?** (C.5: each paragraph's point of view and its slips),
      **Cold read** (C.6: what a first reader understands from the page
      alone, for every kind), **Wants and subtext** (C.7: what each
      speaker wants, says and leaves unsaid).
    - **The rules without a model (T1 to T11)** apply to every test on
      the tab, C.1's included: a plain result always (a scan, the
      writer's own material, or a test the writer answers), never an
      empty card or an error box; the tier found once, when the button
      is pressed; a failed model gives the plain result with one
      sentence why; one card whoever made it; a scan shown only when it
      measures at two in five or better, its notes scored under "scan";
      nothing sent, downloaded or stored by the plain tier.
    - Considered and left out at first: a relationship across the
      book, tone, who knows what, and rewriting in a character's voice.
      *28 Nov, the writer: "the remote server is fine for analyzing a
      relationship. can we show assumptions for the given chapter
      though? include who knows what. rewriting a passage does belong
      in the improve window. tone is separate from emotion. tone is
      more about a passage and emotion is about character emotional
      state."* So: **Tone** (C.8, the passage's mood, beside the
      chapter plan's Tone; Scene ▾), **Who knows what** (C.9, on the
      chapter: what each character knows, doesn't know and assumes,
      from the story ledger's facts up to this chapter and who was in
      the scene; Scene ▾), **Relationships across the book** (C.10, on
      a character's page, a job on the remote server, built with the
      server pieces); rewriting stays in the Improve window. For
      Editorial series, Journalism and a true story the menu is
      📄 Passage ▾ (Tone, Cold read).

    - *28 Nov, the writer, to seven more offered and four left out
      because the book check has them: "i like the four, reader
      engagement, setups and payoffs, pacing and tension, hook and
      opening."* So eight more: **Senses** (C.11), **Whose narration?**
      (C.12), **Say it aloud** (C.13, the checks for the ear on a
      novel's spoken lines; no model), **Check against the facts**
      (C.14), and on a passage **Hook and opening** (C.15), **Pacing
      and tension** (C.16), **Reader engagement** (C.17), **Setups and
      payoffs** (C.18). The last four are the book check's own tools
      asked about a highlight: the same modules and scales, a current
      stored reading shown instead of a new call, a link to the full
      report, nothing counted toward readiness, nothing taken out of the
      Critique.
    - **The tab's layout:** six buttons and the Model line: Emotion ·
      Personality · Voice ▾ (how people and narrators sound) · Scene ▾
      (what is on the page) · **Reader ▾** (how it lands on a reader:
      Cold read and C.15 to C.18) · Interview ▾. A second new button,
      put to the writer in checklist section 3.
    - Offered and not taken up: Blocking, the Listener test, "Read
      as…" on Cold read (kept at the end of tests_tab.md).

    (C.4 to C.18; the rules also bind C.1 to C.3)
23. **The server and larger models.** Asked for 29 November 2026 (the
    writer: "lets embellish the remote server component and make sure it
    can be used for any task we tell it to be used for. the model is a
    120b parameter Qwen-3.8 flash next model. is there anything that can
    be done ot leverage this and more powerful frontier models online as
    well without compromising features using smaller models like gemma 4
    locally?"). Proposed, not yet agreed; the questions are in checklist
    section 3, "L.1 to L.6". The plan is
    [larger_models.md](larger_models.md).
    - **Found by reading the code:** a task's server (V.6) reaches the
      Critique, the book check, the Companion, the Tests tab and most
      other work, but ten features ignore their task's model unless it
      is a trained one (the Assistant's chat among them), and prompt
      size follows where a model runs, not what it is.
    - **Nine rules, L1 to L9**, the chief of them: one feature, one
      card, three prompt sizes (a larger model gets more to read, never
      a screen a small one lacks); the size comes from the model; every
      model call names a task; a reading is stored once and shown by
      every tier; nothing goes online by itself.
    - **Six pieces:** L.1 any task on any model; L.2 the server as a
      connection; L.3 prompt size by the model; L.4 a second reading;
      L.5 read once on the server, used by all (needs the server and
      8.1b); L.6 before anything goes online.
    - Not taken up: training the small model on the large model's
      answers; waking the box from the app (asked); asking two models
      every time; streaming.

    - *Later on 29 Nov, the writer: the box is at `10.0.0.50`, built
      with FastAPI, llama.cpp and a web UI; its own route is `POST
      /tasks` (port 8000; it gives a task id, fetched with `GET
      /tasks/<job_id>`), and it has a completions route (port 4000),
      which the writer prefers; both want a key, which the app asks
      for; a task is dropped only on success, failure or its time
      limit; each model has its own setup (name, thinking, time limit,
      tries, waits); about 30 tokens a second written.* All in
      larger_models.md and L.2.
    - *And: "please make sure the requests that will be sent
      appropriately manage context (same for the local models).
      compacting and other things are probably required."* Rule L9
      and piece L.7.

    (L.1 to L.7; 8.1b, 8.3, P.7 and C.10 follow the same rules)
24. ~~**The Companion's clutter.**~~ Settled 29 November 2026 ("i'll take
    the recommendations"). Asked for 29 November 2026 (the writer:
    "the companion sidebar (not the planner or feedback), is pretty
    cluttered. Tests and details run together and are not well
    delineated. Lets plan to fix this"). Proposed; the questions are in
    checklist section 3, "D.15".
    - **Found on the screen:** every test result is one block of text in
      a single label, with nothing between results but a blank line; the
      Tests heading sits on top of the chapter's own sections; each
      result repeats its own explanation; empty sections keep a large
      empty box and greyed buttons.
    - **Planned:** each result a framed card (name, who made it, what
      was read, the findings as rows with their actions, one folded line
      of explanation); older results fold; empty sections give their
      room back; Tests set apart from the chapter's details, by a row of
      three views (recommended; raises inner tabs 0 to 3) or by a
      "TESTS" line below Whole book (no count changes). Nothing removed,
      nothing new stored.

    - **Settled as recommended:** the Companion shows one of three
      views, This chapter · Whole book · Tests (its inner tabs 0 → 3,
      agreed; no button or section added); the newest result open, two
      folded, the rest behind Earlier ▸; a ✕ on each card, a stored
      reading staying stored; the ribbon's Details button renamed
      Companion; built before the L pieces.

    (D.15)
25. **One side panel: Chat joins it, and Review's results show in the
    Companion.** Asked for 29 November 2026 (the writer: "for things like
    tests and the items in the review tab of the write module, lets make
    those element appear in the companion sidebar. Also, lets change the
    reference to the AI sidebar in the top to Chat and the label of the
    sidebars expand button from AI + O to Chat. Finally, have the chat
    roll into the companion sidebar with its elements. Once that is done,
    we can remove the separate sidebar ... The chapter outline tab in the
    AI + O sidebar can be removed and rolled into planner as they do the
    same thing"). The Critique stays as the deep dive ("I think critique
    is great for a deep dive").
    - **Four pieces, in this order:** D.16 the names (AI → Chat); D.17
      the chapter outline into the Planner's Events tab, and the
      sidebar's outline tab removed once nothing it does is lost; D.18
      Chat as the fourth tab of the side panel (Planner · Feedback ·
      Companion · Chat), then the separate sidebar removed; D.19 the
      Review tab's results as cards in the Companion.
    - **One thing the request did not say, and the plan adds:** the side
      panel exists only on Write, and the chat is used beside every
      screen. So on Plot, Characters, World and the rest the same panel
      shows Chat alone; otherwise the chat would be lost there. Put to
      the writer in section 3.
    - **Agreed by the request:** the side panel's tabs 3 → 4. Every
      older way in (Ctrl+B, Ctrl+\\, the toolbar's button, links that
      opened the chat or the outline) stays as a shortcut to the new
      place.
    - *30 Nov, the writer: "we need to make sure we can open the companion
      with the chat window from outside the write module", meaning the
      whole side panel.* So beside every screen the panel is the whole
      panel, Planner · Feedback · Companion · Chat, not Chat alone (D.20,
      built round 85).

    (D.16 to D.20)

26. **The design pass: a dark look, Nocturne.** Asked for 30 November 2026
    (the writer: "docs/design/stitch_modern_dark_ui_redesign contains some
    redesigned tabs. we need to redo the design.md and create a checklist
    and update plan to match this style").
    - **What this reverses.** Look and feel left a dark theme out "to
      avoid clutter", and the design notes of 30 November said "one light
      theme". The writer's request settles the direction: the app is
      rebuilt dark.
    - **What it does not reverse.** Decision 10 (the simplest interface,
      nothing cut), rule 11 (nothing a writer has breaks), rule 12
      (1024 × 600 and 150%) and rule 13 (no count rises, no new screens).
      The mocks give the look, not the feature list: a control, a screen
      or a sentence the app does not have today is not built because a
      mock shows it. [DESIGN.md](../design/DESIGN.md), *Screens*, lists
      what is taken from each mock and what is not.
    - **Light stays.** Today's look becomes the Light theme, unchanged,
      one menu entry away (View ▸ Theme). It is also the proof: after
      every piece, Light must draw the pictures it drew before.
    - **Corrections to the mocks' own figures.** Their grey for small
      text (#64748b) is under 4.5 : 1 on every surface, and white on
      their violet (#8b5cf6) is 4.2 : 1; DESIGN.md uses #94a3b8 for the
      first and fills buttons with #7c3aed. Their sizes (14 px text,
      30 px titles) are a web page's; the app keeps 13 px and 22 px so
      screens still fit 1024 × 600. (Changed later the same day: the
      mocks' sizes are used on a large screen; see below.)
    - **Thirteen pieces, N.1 to N.13, in four phases:** 1 Foundation
      (N.1 to N.4: the themes, the fonts, the shared parts, every
      hand-written colour onto the theme); 2 The writing desk (N.5 to
      N.7: the window, Write, the side panel and Improve); 3 The other
      screens (N.8 to N.11: Revise, Story, Publish and Studio, Settings
      and the rest); 4 Finish (N.13 the sweep and the change of
      default). N.12, the icons, moved into phase 2 after N.6 on 1 Dec. Each phase ends with a gate the writer passes
      before the next starts.
    - *30 Nov, later, the writer: "can we add some of the placement of
      boxes, generated art; etc. the look and feel is dramatically
      improved from Stitch."* So the pass takes three things from the
      mocks, not one: the look, **where each box sits on its screen**,
      and **pictures where the mocks show art**. A box may move on its
      own screen; nothing moves to another screen. The pictures are the
      project's own (a character's image, a world element's, the
      generated images, a video's slides); nothing is generated unless
      the writer presses Generate, and the mocks' sample pictures are
      not shipped. Still not taken: a control, a screen or a sentence
      the app does not have. (DESIGN.md, *Screen layouts* and *Art*;
      built by N.5 to N.11.)
    - *30 Nov, later again, the writer: "the closer we get the better. i'll take recommendations that get there."*
      *And then: "we don't need to build any new features. we want to get close to the look and feel".*
      Together these settle the sixteen questions. The aim is the mocks'
      look and feel, as close as the app can get, with nothing new
      built:
      - **No new features and no new boxes of figures** come from the
        mocks. (A phase that would have added the boxes the app could
        fill, N.14 to N.17, was planned between the two replies and
        taken out again.)
      - **Rule 13 is relaxed in one place, by the writer's agreement:**
        the chapters list is shown beside every screen with room for it
        (1280 px wide or more), because every mock has it there, and
        those screens' counts rise by the list's. It is the same
        widget, moved, as D.20 moves the side panel. Recorded in
        `screens_baseline.json` with this date by N.5. Nothing else in
        rule 13 changes.
      - **Two small things on Write show what the app already has, in
        the mock's place:** the daily goal's bar under the chapters
        list, and one line above the page naming the part and chapter.
        Neither is a control.
      - **Line icons replace emoji,** in both themes (N.12; both
        themes and earlier, after N.6, at the writer's word on 1 Dec).
      - **The mocks' sizes on a large screen** (1440 × 900 or more);
        the app's own sizes below that and at 150% scaling, so rule 12
        holds.
      - **Out, because the cost is real:** a hand-drawn title bar (it
        loses window snapping and full screen), glow and blur (Qt
        cannot draw them cheaply); and the writer's own font for the
        text is left as it is.
      - **How close is checked:** N.13 draws each screen beside its mock
        and gives a reason for every difference.
    - **Sixteen questions for the writer,** each with a recommendation,
      in [checklist.md](checklist.md), section 3. **Answered 30 November**
      from the writer's reply above; each answer is written under its
      question.
    - **The checklist was started afresh** for this pass, at the
      writer's request; the earlier one is in git at `ac3b35b`.

    (N.1 to N.13)
