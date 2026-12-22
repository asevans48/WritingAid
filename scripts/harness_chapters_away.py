"""The harness's screens for the list beside every screen (N.5, E.2).

A screen with Write's list beside it, as the main window draws it in both
themes: the list (``manuscript_editor.left_panel``, dressed by
``write_frame``) in the box at the window's left edge
(``chapters_away.install``), in a stand-in main window.

* ``chapters_away``: Characters, a Novel;
* ``chapters_away_<kind>``: the same for each other kind (its words);
* ``list_beside_<screen>``: each other main screen;
* ``list_closed``: Characters with the list closed to its strip;
* ``list_rows_…``: the hybrid sample with the screens as rows (E.2b): a
  project's screen in front, Plot, the project's rows closed, and a screen
  out in its own window; and (E.13) the project at the top of it: an empty
  first manuscript with no row of its own, open and not, a group over two
  subprojects, two long names that differ in their last word, and a Novel with
  its one manuscript.

Drawn, not counted: each screen's own counts are counted as before; the
list's are Write's.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, Tuple

import kind_samples

KINDS = kind_samples.NEW_KINDS
SCREENS: Dict[str, Tuple[str, str]] = {
    "chapters_away": ("page", "Characters with the list beside it, as the main window draws it "
                              "(N.5, E.2). Drawn, not counted"),
    "list_closed": ("page", "Characters with the list closed: the strip with List › (E.2). "
                            "Drawn, not counted")}
#: Each other main screen, by the harness's name for its page.
BESIDE = ("plot", "world", "prose_profile", "visuals", "critique", "publishing", "video_studio")
for _b in BESIDE:
    SCREENS[f"list_beside_{_b}"] = ("page", f"{_b.replace('_', ' ').capitalize()} with the list "
                                            "beside it (E.2). Drawn, not counted")
#: E.2b, on the hybrid sample: (what is in front, the rows closed, what is out).
ROWS = {"list_rows_project": ("characters_widget", False, ""),
        "list_rows_plot": ("story_planning_widget", False, ""),
        "list_rows_shut": ("characters_widget", True, ""),
        "list_rows_out": ("grader_widget", False, "prose_profile")}
#: E.13: (which sample, the subproject open, what is in front).
TOP = {"list_rows_first_empty": ("empty", None, "manuscript_editor"),
       "list_rows_novella": ("empty", 0, "manuscript_editor"),
       "list_rows_long": ("long", 0, "manuscript_editor"),
       "list_rows_groups": ("groups", 0, "story_planning_widget"),
       "list_rows_novel": ("novel", None, "worldbuilding_widget")}
for _r in TOP:
    SCREENS[_r] = ("page", f"The project at the top of the list, {_r[10:]} (E.13). Drawn, not counted")
for _r in ROWS:
    SCREENS[_r] = ("page", f"The screens as rows of the list, {_r[10:]} (E.2b). Drawn, not counted")
for _k in KINDS:
    SCREENS[f"chapters_away_{_k}"] = (
        "page", f"The same for a {_k.replace('_', ' ')} sample, its words on screen (N.5). "
                "Drawn, not counted")


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QMainWindow, QSplitter, QStackedWidget
    from src.models import project_kind as pk
    from src.ui import chapters_away, kind_words
    if name in ROWS:
        return _rows(h, *ROWS[name])
    if name in TOP:
        return _top(h, *TOP[name])
    kind = name[len("chapters_away_"):] if name.startswith("chapters_away_") else ""
    if kind:
        folder = Path(tempfile.mkdtemp(prefix=f"chaps_{kind}_", dir=os.environ.get("HOME")))
        p = kind_samples.build(kind, folder)
        pk.set_current(p)
        kind_words.install_filter()
    else:
        p = h._sample_project()
    me = h._page("write", p)
    page = h._page(name[len("list_beside_"):] if name.startswith("list_beside_")
                   else "characters", p)
    win = QMainWindow()
    stack = QStackedWidget()
    stack.addWidget(me)
    stack.addWidget(page)
    stack.setCurrentWidget(page)
    win.main_splitter = QSplitter()
    win.main_splitter.addWidget(stack)
    win.setCentralWidget(win.main_splitter)
    win.manuscript_editor = me
    win.screen_groups = SimpleNamespace(current_screen=lambda: page)
    win.chat_side = SimpleNamespace(write_out=lambda: False)
    chapters_away.install(win)
    h._show_full(win)
    chapters_away.place(win)
    if name == "list_closed":
        from src.ui import list_strip
        list_strip.set_open(me, False)
    if kind:
        kind_words.relabel(win)
        win.setProperty("kinds_project", p)
    win._keep = (me, page)
    return win, page


def _rows(h: Any, front: str, shut: bool, out: str):
    from src.models import project_kind as pk
    from src.ui import kind_words
    p = kind_samples.build_hybrid(Path(tempfile.mkdtemp(prefix="rows_", dir=os.environ.get("HOME"))))
    pk.set_current(p)
    kind_words.install_filter()
    return _shown(h, p, front, shut, out)


def _top(h: Any, sample: str, open_: Any, front: str):
    """E.13: an invented project whose first manuscript is empty and has the
    project's own name, with a novella and a video series; or a Novel."""
    from src.data import subproject_store as store
    from src.models import project_kind as pk
    from src.models.project import Chapter, Manuscript, WriterProject
    from src.ui import kind_words

    def parts(tag, titles):
        return [Chapter(id=f"{tag}{i}", number=i, title=t, content=h.SAMPLE_TEXT)
                for i, t in enumerate(titles, 1)]
    folder = Path(tempfile.mkdtemp(prefix="top_", dir=os.environ.get("HOME")))
    p = WriterProject(name="Harrow County", manuscript=Manuscript(title="Harrow County"))
    path = str(folder / "Harrow County.writerproj")
    if sample == "novel":
        p.manuscript.chapters = parts("m", ("The Pier", "Low Water", "The Long Letter Home"))
        p.save_project(path)
    else:
        names = (("Riverbend: The Harlan Incident", "Riverbend: The Harlan Videos") if sample == "long"
                 else ("The Mill Road Fire", "The Mill Road Films"))
        novella, series = (p.create_subproject(n) for n in names)
        novella.manuscript.chapters = parts("a", ("The Pier", "Low Water", "The Letter"))
        series.manuscript.chapters = parts("b", ("The Gate", "The Call Log"))
        p._normalize_manuscript_roots()
        p.save_project(path)
        pk.set_manuscript_kind(p, series.id, "video_series")
        if sample == "groups":
            group = store.new_group(p, "Mill Road")
            for sp in (novella, series):
                store.put(p, sp.id, group)
        if open_ is not None:
            p.activate_subproject(p.subprojects[open_].id)
    pk.set_current(p)
    kind_words.install_filter()
    return _shown(h, p, front)


def _shown(h: Any, p: Any, front: str, shut: bool = False, out: str = ""):
    from src.ui import screen_groups
    win = h._main_tabs(p)
    h._show_full(win)
    if out:
        win.screen_groups.detach(win.screen_groups.screens[out])
    if shut:
        win.screen_rows.set_open(False)
    screen_groups.show(win, getattr(win, front))
    return win, win.main_splitter
