"""A project put into the window, one screen at a time (SP.12).

Opening a project fills every screen at once: measured on a project of the
writer's shape that is about 45 ms in all, so none is put off. What this
keeps is which screens really hold the open project:

* Each screen is filled **on its own**. One that cannot be filled is said and
  shut, the others are filled as always, and the window goes on.
* Until a screen is filled (while a project opens, or after such an error) it
  holds the last project's data, or half of this one's. **Nothing is ever
  gathered from it**: ``filled`` is asked by every place that reads a screen
  back into the project (``save_guard.parts``, ``subproject_plot_ui.read_back``,
  ``project_add_ui``, ``transcript_ui``, ``chat_reach_ui``, the window's own
  two), and the project keeps what it holds.
* The last project's chapter leaves Write (``leave_page``). Before, its page
  stayed on the screen over the new project: words typed there were in neither.

The names are ``save_guard``'s.
"""

from __future__ import annotations

import traceback
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

WORLD, CHARACTERS, PLOT, WRITE = "World", "Characters", "Plot", "the manuscript"
VISUALS, PUBLISHING, PROSE = "Visuals", "Publishing", "Prose Profile"

SCREENS: Dict[str, str] = {          # what is gathered from → the screen that holds it
    WORLD: "worldbuilding_widget", CHARACTERS: "characters_widget",
    PLOT: "story_planning_widget", WRITE: "manuscript_editor",
    VISUALS: "image_generator", PUBLISHING: "agent_manager",
    PROSE: "prose_profile_widget",
}
_SHOWN_ONLY = {"the Studio": "video_studio_widget", "Revise": "grader_widget",
               "Attributions": "attributions_tab"}        # nothing is gathered; shut the same


class _Held:
    """Whose data the screens hold: the project, and the screens filled."""

    def __init__(self, project: Any) -> None:
        self.project = project
        self.filled: set = set()
        self.failed: List[str] = []


def filled(mw: Any, name: str) -> bool:
    """Whether that screen holds the open project's data, so that it may be
    read back. A window that never opened one through here (a stand-in) is
    taken at its word."""
    held = getattr(mw, "_screens_held", None)
    if not isinstance(held, _Held):
        return True
    return held.project is getattr(mw, "current_project", None) and name in held.filled


def characters(mw: Any) -> List[Any]:
    """The people as the Characters screen holds them, or the project's own
    while it is not filled."""
    if filled(mw, CHARACTERS):
        return mw.characters_widget.get_data() or []
    return list(getattr(getattr(mw, "current_project", None), "characters", None) or [])


# ── Leaving the last project ───────────────────────────────────────────

def finish(mw: Any) -> List[str]:
    """The writer chose Save before another project: what is still waiting in
    the page beside the chapter, and in each draft open in a window of its
    own, goes into its draft, and the outline's last words into their chapter,
    before the save gathers the rest. Returns what could not be taken."""
    missed: List[str] = []
    for panel in _drafts(mw):
        try:
            if panel.is_dirty():
                panel._save_current()
                if panel.is_dirty():
                    raise RuntimeError("it has no draft to go into")
        except Exception as e:                    # the save itself goes on
            print(f"[open] the draft beside: {e}")
            missed.append("the draft beside")
    outline = getattr(getattr(mw, "chat_widget", None), "outline_panel", None)
    timer = getattr(outline, "_autosave_timer", None)
    if timer is not None and timer.isActive():
        timer.stop()
        try:
            outline._emit_outline_changed()
        except Exception as e:
            print(f"[open] the outline: {e}")
            missed.append("the outline")
    return missed


def _drafts(mw: Any) -> List[Any]:
    """The pages of drafts that are this project's: beside the chapter, and in
    windows of their own (one left from an earlier project is not)."""
    from PyQt6 import sip
    me = getattr(mw, "manuscript_editor", None)
    found = [getattr(me, "_split_draft_panel", None)]
    for holder in (me, mw):
        for win in list(getattr(holder, "_draft_windows", None) or []):
            if not sip.isdeleted(win):             # hidden to the tray, too; one closed has nothing waiting
                found.append(win.panel)
    project = getattr(mw, "current_project", None)
    return [p for p in found if p is not None and getattr(p, "project", project) is project]


def close_drafts(mw: Any) -> None:
    """The last project's drafts in windows of their own close with it (round
    244). What was typed in them was saved, or let go, when the writer was
    asked; left open, whatever was typed next was in no project, and their Save
    said "Saved" while this project was what it wrote."""
    from PyQt6 import sip
    project = getattr(mw, "current_project", None)
    for holder in (getattr(mw, "manuscript_editor", None), mw):
        for win in list(getattr(holder, "_draft_windows", None) or []):
            if sip.isdeleted(win):
                holder._draft_windows.remove(win)
            elif win.panel.project is not project:
                holder._draft_windows.remove(win)
                win.panel._set_dirty(False)       # it would ask, and then save nothing
                win.close()


def leave_page(mw: Any) -> None:
    """The last project's chapter, and the draft beside it, leave Write. What
    was to be kept of them was saved when the writer was asked; nothing is
    written here, into that project's files or this one's."""
    me = mw.manuscript_editor
    outline = getattr(getattr(mw, "chat_widget", None), "outline_panel", None)
    if outline is not None:
        outline._autosave_timer.stop()            # it would look its chapter up in this project
        outline.load_chapter(None, None, None)
    panel = getattr(me, "_split_draft_panel", None)
    if panel is not None:
        panel._set_dirty(False)                   # hiding it would save that project
        me.compare_drafts_btn.blockSignals(True)
        me.compare_drafts_btn.setChecked(False)
        me.compare_drafts_btn.blockSignals(False)
        me._hide_split_panel()
    if me.current_chapter_editor is None:
        return
    me.current_chapter_editor = None
    me._current_chapter_id = None
    me._clear_editor()
    me._show_placeholder()
    measures = getattr(getattr(mw, "prose_profile_widget", None), "chapter_panel", None)
    if measures is not None and measures.isVisible():
        measures._timer.start()                   # "This chapter", if it is being looked at


# ── Opening ────────────────────────────────────────────────────────────

def opening(mw: Any, path: Any) -> None:
    """Say which project is opening, before anything is read."""
    bar = mw.statusBar()
    bar.showMessage(f"Opening {Path(str(path)).stem}…")
    bar.repaint()


def not_opened(mw: Any) -> None:
    mw.statusBar().clearMessage()


def load(mw: Any) -> None:
    """``MainWindow._load_project_into_ui``: the open project into every
    screen."""
    if not mw.current_project:
        return
    mw._loading_project = True                    # no autosave while the screens are filled
    held = mw._screens_held = _Held(mw.current_project)
    try:
        for name, fill in _steps(mw):
            _fill(mw, held, name, fill)
    finally:
        mw._loading_project = False
    mw.project_changed.emit()
    if held.failed:
        _say(mw, held.failed)


def _fill(mw: Any, held: _Held, name: str, fill: Callable[[], Any]) -> None:
    screen = getattr(mw, SCREENS.get(name) or _SHOWN_ONLY.get(name, ""), None)
    try:
        fill()
    except Exception as e:
        print(f"[open] {name}: {e}\n{traceback.format_exc()}")
        held.failed.append(name)
        if screen is not None:
            screen.setEnabled(False)              # it does not show this project: nothing typed there
            screen._shut_unfilled = True
        return
    held.filled.add(name)
    if screen is not None and getattr(screen, "_shut_unfilled", False):
        screen._shut_unfilled = False
        screen.setEnabled(True)


def _say(mw: Any, names: List[str]) -> None:
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return
    QMessageBox.warning(
        mw, "Not everything could be shown",
        "The project is open, but these could not be shown: " + ", ".join(names) + ".\n\n"
        "Nothing is saved from them: the project keeps what it holds there. "
        "The rest can be used and saved as always.")


def _steps(mw: Any) -> List[Tuple[str, Callable[[], Any]]]:
    """Each part of the window and how it is given the project, in the order
    it has always been done."""
    p = mw.current_project

    def before() -> None:
        from src.ai.retrieval import later
        from src.ui import beside_window, chat_sessions_ui, writer_state
        later.let_go(mw)                          # SP.6: the last project's index
        from src.ui import spare_editor; spare_editor.let_go_of(mw)   # SP.17: the editor built ahead
        import sys; kept = sys.modules.get("src.data.kept_work")
        if kept is not None: kept.only(p)         # SP.13: the last project's kept work let go
        from src.ai import prose_scope; prose_scope.let_go(p)   # PC.4: the last project's run and figures
        beside_window.close_for(mw)             # J.9: Beside closes with the project
        chat_sessions_ui.attach(mw)               # 3 Dec: the project's chats
        writer_state.reset(mw)                    # A.11: no Write mode progress carried over

    def page() -> None:
        if mw.manuscript_editor.project is not p:     # an import fills the same project again
            leave_page(mw)
        mw.manuscript_editor.set_project(p)

    def world() -> None:
        mw.worldbuilding_widget.set_project(p)
        mw.worldbuilding_widget.load_data(p.worldbuilding)

    def people() -> None:
        mw.characters_widget.set_project(p)
        mw.characters_widget.load_data(p.characters)

    def plot() -> None:
        from src.ui import subproject_plot_ui
        subproject_plot_ui.load(mw)               # J.6: the open subproject's plot, noted

    def manuscript() -> None:
        if mw.manuscript_editor.project is not p:
            raise RuntimeError("Write still has the last project")
        mw.manuscript_editor.load_manuscript(p.manuscript)

    def visuals() -> None:
        gen = mw.image_generator
        gen.project = p                           # PC.10: the pictures' links are the project's
        gen.load_data(p.generated_images)
        gen.set_characters(p.characters)
        gen.set_places(getattr(p.worldbuilding, "places", None) or [])
        pyramid = getattr(p.story_planning, "freytag_pyramid", None)
        gen.set_plot_events(getattr(pyramid, "events", None) or [])

    def publishing() -> None:
        mw.agent_manager.load_data(p.agent_contacts)
        mw.agent_manager.set_project(p)           # publishing route (1.1)

    def prose() -> None:
        mw.prose_profile_widget.set_project(p)    # F.1: Kind row
        mw.prose_profile_widget.load_data(p.prose_profile)

    def revise() -> None:
        mw.grader_widget.set_project(p)
        mw.grader_widget.set_content_provider(mw.manuscript_editor.get_current_chapter_info)
        scorecard = mw.grader_widget.scorecard    # 2.1
        scorecard.set_live_source(mw.manuscript_editor)
        if not getattr(mw, "_issues_connected", False):       # once: a click did its work once a project opened
            mw._issues_connected = True
            scorecard.issues.show_requested.connect(mw.revision.show_passage)
            scorecard.issues.companion_requested.connect(mw.revision.open_fixes)

    def chat() -> None:
        mw.chat_widget.set_characters(p.characters or [])     # the points of view to choose
        mw.chat_widget.set_project_name(p.name)

    return [
        ("the last project's draft windows", lambda: close_drafts(mw)),
        ("the chats", before),
        ("Write", page),
        (WORLD, world),
        (CHARACTERS, people),
        (PLOT, plot),
        ("the plot's people", mw._push_characters_to_plot_widget),
        (WRITE, manuscript),
        (VISUALS, visuals),
        (PUBLISHING, publishing),
        (PROSE, prose),
        ("Attributions", lambda: mw.attributions_tab.set_manuscript(p.manuscript)),
        ("Revise", revise),
        ("the Studio", lambda: mw.video_studio_widget.set_project(p)),
        ("the chat", chat),
        ("the plot's AI line", mw.story_planning_widget.refresh_ai_status),
        ("the search", mw._init_rag_system),
        ("the summary", mw._update_project_summary),
    ]
