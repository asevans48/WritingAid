"""G.2: the harness's screens for Adapted from.

The hybrid sample (``kind_samples.build_hybrid``: a Novel with "The Fall"
as a podcast season and a video series), with the season's first episode
adapted from the novel's second chapter, and that chapter changed since.
Drawn, not counted (rule 13: a Novel's Write and Critique are counted as
"write" and "critique"; the tree's chapter menu and the What's next line
are not counted screens, and nothing is added to a Novel of one kind):

* ``adapted_menu_podcast``: the episode's right-click ▸ Adapted from ▸,
  the novel's chapters, the linked one ticked, Show what changed and Mark
  as reviewed;
* ``adapted_card_podcast``: Write with the episode open, the Companion's
  next-fix card saying "“The Pier” (Night Shift) changed since this episode
  was written";
* ``adapted_series_podcast``: the Critique's series page for the season,
  the What's next line with the same note;
* ``adapted_compare``: Show what changed: the chapter's Drafts window with
  the saved copy from then beside the text, what changed marked.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kind_samples  # noqa: E402

SCREENS: Dict[str, Tuple[str, str]] = {
    "adapted_menu_podcast": ("page", "The tree's right-click on an episode ▸ Adapted from ▸, "
                                     "the novel's chapter ticked, Show what changed (G.2)"),
    "adapted_card_podcast": ("page", "Write, the episode open: the Companion's card says its "
                                     "source chapter changed (G.2)"),
    "adapted_series_podcast": ("page", "The Critique's series page for the season: What's "
                                       "next with the changed source's note (G.2)"),
    "adapted_compare": ("dialog", "Show what changed: the Drafts window with the saved copy "
                                  "beside the chapter, what changed marked (G.2)"),
}


def _sample():
    from src.data import adapted_from as af
    folder = Path(tempfile.mkdtemp(prefix="adapted_", dir=os.environ.get("HOME")))
    p = kind_samples.build_hybrid(folder)
    season = p.subprojects[0]
    source = p.get_main_manuscript().chapters[1]
    af.link(p, season.manuscript.chapters[0].id, source.id)
    source.content = (source.content or "") + (
        "\nAt the end of the pier Mara found the second lantern, still warm, and knew "
        "Dr. Voss had lied about the hour.\n")
    p.save_project(p.project_path)               # the copy from then is kept as a saved copy
    return p, season.id, season.manuscript.chapters[0].id, source.id


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from src.models import project_kind as pk
    from src.ui import adapted_from_ui as ui
    from src.ui import kind_words
    p, season, episode, source = _sample()
    pk.set_current(p)
    kind_words.install_filter()
    if name == "adapted_compare":
        from src.data import adapted_from as af
        link = af.sources(p, episode)[0]
        copy = af.saved_copy(p, link)
        from src.ui.revision_dialog import RevisionDialog
        ch = p.find_chapter_with_scope(source)[1]
        dlg = RevisionDialog(chapter=ch, project_dir=Path(p.project_path).parent,
                             current_content=ch.content, saved_copy=copy)
        dlg.setWindowTitle(f"What changed - {ch.title}")
        dlg.show()
        return dlg, dlg
    if name == "adapted_series_podcast":
        from src.ai import readiness as rd
        from src.ui.grader_widget import GraderWidget
        p.activate_subproject(season)
        g = GraderWidget()
        g.set_project(p)
        sc = g.scorecard
        sc.manuscript_combo.setCurrentIndex(max(0, sc.manuscript_combo.findData(season)))
        sc._render(rd.book_report(p, scope=season))
        h._show_full(g)
        kind_words._STATE["active"] = True
        kind_words.relabel(g)
        return g, g
    w = h._page("write", p)
    h._show_full(w)
    from PyQt6.QtCore import QEvent
    from PyQt6.QtWidgets import QApplication
    QApplication.processEvents()
    w.switch_subproject(season)
    QApplication.processEvents()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    w.open_chapter(episode)
    QApplication.processEvents()
    kind_words._STATE["active"] = True
    kind_words.relabel(w)
    w.setProperty("kinds_project", p)
    tree = w.manuscript_tree
    tree.rebuild()
    if name == "adapted_card_podcast":
        ce = w.current_chapter_editor
        ce._show_right_panel(ce.companion.panel)
        ce.companion.panel.open_section("fixes")
        ce.companion.queue.chapter_loaded()
        from PyQt6.QtCore import QTimer
        panel = ce.companion.panel
        QTimer.singleShot(0, lambda: panel.scroll.ensureWidgetVisible(panel.queue, 0, 160))
        return w, w
    from PyQt6.QtWidgets import QMenu
    item = tree.chapter_item(season, episode)
    at = tree.viewport().mapToGlobal(tree.visualItemRect(item).center())
    menu = QMenu(w)
    menu.addMenu(QMenu("Move to", menu))
    tree._menu_target = (season, episode)
    ui.add_to_chapter_menu(tree, menu)
    tree._menu_target = None
    sub = next(a.menu() for a in menu.actions() if a.menu() is not None
               and a.text() == ui.MENU)
    novel = next(a.menu() for a in sub.actions() if a.menu() is not None)
    w._harness_menu = (menu, sub, novel)
    sub.popup(at)
    sub.adjustSize()
    sub.aboutToHide.connect(w.close)
    return sub, sub
