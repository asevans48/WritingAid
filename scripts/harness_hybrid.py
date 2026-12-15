"""G.1: the harness's hybrid project (a kind for each manuscript).

One sample (``kind_samples.build_hybrid``): a Novel project with a podcast
season ("The Fall") and a video series, sharing one world. Drawn, not
counted (rule 13: a Novel's Write and Prose Profile are counted as
"write" and "prose_profile", and nothing is added to them):

* ``hybrid_write_novel``: Write with the novel open (the tree shows every
  manuscript; a Novel's words);
* ``hybrid_write_podcast``: Write with the podcast season open (an
  Episode's words, minutes, cues), checked for novel words left;
* ``hybrid_kind_menu``: the season's right-click ▸ Kind ▸, Podcast ticked;
* ``hybrid_profile_podcast``: Revise ▸ Prose Profile with the season open:
  the project's Kind (Novel), the line saying the season is a Podcast, and
  its words;
* ``hybrid_new_novella``: ＋ New novella…'s name box with the kind beside
  the name;
* ``hybrid_profile_voice`` (G.13): the same Prose Profile scrolled to the
  Voice row: which voice (Written · Novel, Spoken · Podcast, Video series)
  and Read for (a speaker), with what the voice was read from.
* ``hybrid_groups`` (J.4): Write with the novel open and the podcast and
  the video series under one group's heading, "Night Shift".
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
    "hybrid_write_novel": ("page", "Write in a hybrid project, the novel open: the tree with "
                                   "a podcast season and a video series (G.1)"),
    "hybrid_write_podcast": ("page", "Write in a hybrid project, the podcast season open: "
                                     "its own words, minutes and cues (G.1)"),
    "hybrid_kind_menu": ("page", "The tree's right-click on the podcast season ▸ Kind ▸, "
                                 "Podcast ticked (G.1)"),
    "hybrid_profile_podcast": ("page", "Prose Profile with the podcast season open: the "
                                       "project's Kind and the season's own (G.1)"),
    "hybrid_new_novella": ("dialog", "＋ New novella…'s name box with the kind beside the "
                                     "name (G.1)"),
    "hybrid_profile_voice": ("page", "Prose Profile with the podcast season open, at the "
                                     "Voice row: which voice and whose lines (G.13)"),
    "hybrid_groups": ("page", "Write in a hybrid project with the podcast and the video "
                              "series under one group's heading (J.4)"),
}


def _sample():
    folder = Path(tempfile.mkdtemp(prefix="hybrid_", dir=os.environ.get("HOME")))
    return kind_samples.build_hybrid(folder)


def build(h: Any, name: str):
    """(window, focus) for one hybrid screen; ``h`` is the harness module."""
    from src.models import project_kind as pk
    from src.ui import kind_words
    p = _sample()
    season = p.subprojects[0].id
    pk.set_current(p)
    kind_words.install_filter()
    if name == "hybrid_new_novella":
        from src.ui import subproject_words as sw          # J.2: the box as the editor opens it
        from src.ui.manuscript_kind_ui import NameAndKind
        dlg = NameAndKind(None, sw.NEW_TITLE, sw.say(sw.NAME_LABEL, p),
                          p.next_subproject_name(), p)
        dlg.show()
        return dlg, dlg
    if name in ("hybrid_profile_podcast", "hybrid_profile_voice"):
        p.activate_subproject(season)
        w = h._page("prose_profile", p)
        h._show_full(w)
        kind_words._STATE["active"] = True
        kind_words.relabel(w)
        w.setProperty("kinds_project", p)
        if name == "hybrid_profile_voice":
            from PyQt6.QtWidgets import QApplication, QScrollArea
            QApplication.processEvents()
            for area in w.findChildren(QScrollArea):
                area.ensureWidgetVisible(w.voice_row)
        return w, w
    if name == "hybrid_groups":                    # J.4: one group over two subprojects
        from src.data import subproject_store
        gid = subproject_store.new_group(p, "Night Shift")
        for sp in p.subprojects:
            subproject_store.put(p, sp.id, gid)
    w = h._page("write", p)
    h._show_full(w)
    if name not in ("hybrid_write_novel", "hybrid_groups"):
        from PyQt6.QtCore import QEvent
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()              # the novel's chapter opened, as a writer sees it
        w.switch_subproject(season)
        QApplication.processEvents()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)   # its editor gone
        kind_words._STATE["active"] = True
        kind_words.relabel(w)
        w.setProperty("kinds_project", p)
    w.manuscript_tree.rebuild()
    if name == "hybrid_kind_menu":
        from src.ui import manuscript_kind_ui
        tree = w.manuscript_tree
        item = tree.manuscript_item(season)
        at = tree.viewport().mapToGlobal(tree.visualItemRect(item).center())
        menu, _actions = tree.manuscript_menu(season)
        kind = next(a.menu() for a in menu.actions()
                    if a.menu() is not None and a.text() == manuscript_kind_ui.KIND_MENU)
        w._harness_menu = (menu, kind)
        kind.popup(at)
        kind.adjustSize()
        kind.aboutToHide.connect(w.close)
        return kind, kind
    return w, w
