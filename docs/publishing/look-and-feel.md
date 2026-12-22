# Look and feel

The aim is a calmer app than today's: fewer places to look, one obvious next
step, and nothing on screen that the writer does not need at that moment.
Every point below either replaces something or removes something.

**From 30 November 2026 the look itself is Nocturne,** a dark theme
(README decision 26). Colours, type, shapes and the parts are in
[docs/design/DESIGN.md](../design/DESIGN.md); this file is still the
agreement about where things live and how little is shown. Where the two
differ on a colour, a size or where a box sits on its screen, DESIGN.md
is right. Where a mock shows
something this file rules out (a new screen, a second coloured button, a
control the app does not have), this file is right.

**Agreed with the writer in 0.2:** the simplest interface possible that is
still intuitive, **without cutting any feature.** Every merge keeps every
ability, and its piece carries a capability checklist. Menu entries that open
a merged screen stay as shortcuts. Backwards compatibility (rule 11) comes
first. The measured baseline is in [screens.md](screens.md).

**Fewer places**

1. **Three roles, three places.** The scorecard says *where* the work is, the
   Companion says *what next*, and one Improve window says *how*. Every other
   list of problems is folded into one of these (pieces D.1 to D.4).
2. **One Improve window instead of three.** Suggestions, Rephrase and "Overly
   descriptive?" are separate windows with the same layout: options, an
   editable preview, the changes, a rating. They become one window with the
   kinds of help as tabs (D.2).
3. **One issues list instead of two.** The Style tab and the Companion both list
   problems in the chapter. The list moves into the Companion's queue, and the
   side panel goes from four tabs to three (Planner, Companion, Feedback). The
   Style tab's switches for each check move into the existing **✓ Checks ▾**
   menu on the editor toolbar as a submenu; no new control is added (D.3).
4. **A shorter right-click menu.** Today: 12 items, or 22 with a selection. One
   "Improve this…" entry replaces the three entries that open Rephrase,
   Suggestions and Overly descriptive?. A flagged word's fixes show at the top,
   as the hover card shows them. Cut and Copy, which never appear today,
   are fixed (D.1).
5. **Fewer top-level tabs: ten into five.** **Write** · **Story** (Plot,
   Characters, World) · **Revise** (Critique with the scorecard, Prose Profile,
   Attributions) · **Publish** (Publishing) · **Studio** (Visuals, Video
   Studio). A group holding one screen shows no inner tab bar. Every screen
   can still be detached on its own (D.4). *(19 Dec, phase E: no tabs are
   drawn at all. Each screen is a row of the list at the left, under the
   project or under the open subproject; right-click the row for its own
   window. The side panel's four tabs are Preview, Planner, Feedback, with
   the Companion in it, and Chat; the ribbon is one line of tools with four
   menus. [simple_layout.md](simple_layout.md), decision 41.)*
5a. **Analyses live in one place.** The six items in the editor's 🔍 Analyze ▾
   menu run as Critique reports, so their results are saved, rated and kept in
   history. The menu items stay as shortcuts (D.5).

**One obvious next step**

6. **A single primary button per screen,** in the app's accent colour. The rest
   is quiet.
7. **A Next fix card** in the Companion: the sentence, what is wrong, a coloured
   before-and-after, Accept. It replaces the list of three fixes and the
   separate overly descriptive section, taking the Companion from seven
   sections to five.
8. **A stage ribbon.** Structure › Scene › Line › Copyedit › Proof. It shows
   where the chapter is and filters what is shown. It is the only new control
   in the plan, and it stands in for a stage picker and a filter menu.
9. **Keys for the queue.** Accept, skip, "not a problem" and move, without the
   mouse. Nothing on screen is added for this.

**Calm and consistent**

10. **One colour per kind of problem, everywhere,** reusing the colours the
    style checks already have.
11. **Shared parts and one palette.** Cards, chips, headers and buttons come from
    one kit, with colours from `src/ui/styles.py`. Newer panels currently set
    their own greys and oranges by hand.
12. **Results arrive as they are ready,** with progress shown in place. No extra
    progress windows.
13. **Empty states that say what to do next,** in one line.
14. **Layouts that respond.** On a narrow screen the side panel is a drawer over
    the text. On a wide screen the text and the Companion sit side by side.

**What makes it pop** is mostly the removal: a heat-map scorecard that reads at
a glance, cells turning green as work is done, and far less around them.

**Left out to avoid clutter:** a progress ring (a plain figure does the job), an
issue strip beside the text and a new pop-out mechanism for side panels (pieces
U.4 and U.5, now cut), a command palette, streaks and badges. (Find
anything, Ctrl+K, was built in E.10 on the writer's yes of 18 December: the
command palette this list left out, as the answer to "where did … go?".) (A dark
theme was on this list until 30 November 2026; it is now the look, with
the light one kept as a choice.)

**Already in the app, and kept:** a screen can be detached into their own
windows and moved to another screen (see
[multi_window_architecture.md](../multi_window_architecture.md)). The scorecard
lives in the Critique tab, so it detaches with it. Grouping tabs (D.4) must
keep every screen detachable. Until phase N is built the app has one light
theme; the dark colours in `src/ui/styles.py` are not used as a theme.
