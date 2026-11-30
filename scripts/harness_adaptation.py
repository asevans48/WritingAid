"""G.14: the harness's screens for Start an adaptation.

On the hybrid sample (``kind_samples.build_hybrid``: a Novel with "The
Fall" as a podcast season and a video series). Drawn, not counted (rule
13: the tree's chapter menu is not a counted screen; the adaptation's
window is new and is put to the writer with its figures):

* ``adapt_menu_novel``: a novel chapter's right-click ▸ Adapt into ▸, the
  season and the video series, ＋ New manuscript…;
* ``adapt_menu_single``: the same in a Novel of one kind (the sample's
  novella is a Novel too): its novella and ＋ New manuscript…;
* ``adapt_window_podcast``: the window after Adapt into ▸ The Fall: the new
  episode's outline (the novel chapter's scenes, people, key lines, the
  target length), Draft it;
* ``adapt_draft_podcast``: the same window after a stand-in model's draft:
  the script, what it could not place, Accept and Discard;
* ``adapt_write_podcast``: Write with the new episode open, empty and
  planned (its outline is in the main window's side panel, which this
  page does not draw).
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
    "adapt_menu_novel": ("page", "The tree's right-click on a novel chapter ▸ Adapt into ▸, "
                                 "the season, the video series and ＋ New manuscript… (G.14)"),
    "adapt_menu_single": ("page", "Adapt into ▸ in a Novel of one kind: its novella and "
                                  "＋ New manuscript… (G.14)"),
    "adapt_window_podcast": ("dialog", "Start an adaptation: the new episode's outline from "
                                       "the chapter's scenes, Draft it (G.14)"),
    "adapt_draft_podcast": ("dialog", "Start an adaptation after a draft: the script, what was "
                                      "not placed, Accept and Discard (G.14)"),
    "adapt_write_podcast": ("page", "Write with the new episode open, empty and planned "
                                    "(G.14)"),
}

DRAFT = ("## The pier at dusk\nHOST: Nobody saw the truck leave the pier that night.\n"
         "[B-ROLL: the pier at night, rain]\nMARA: I ran. The storm broke at dusk, and the "
         "truck was gone.\n\nNOT PLACED: the colour of the lantern")


class _StandIn:
    """A stand-in model: the same short script for each section."""
    model = "stand-in model"

    def generate_text(self, prompt, system="", max_tokens=0, temperature=0.0):
        return DRAFT


def _sample(single: bool = False):
    folder = Path(tempfile.mkdtemp(prefix="adaptation_", dir=os.environ.get("HOME")))
    if single:
        return kind_samples.build("novel", folder), None
    p = kind_samples.build_hybrid(folder)
    return p, p.subprojects[0].id


def _write(h: Any, p: Any):
    w = h._page("write", p)
    h._show_full(w)
    from PyQt6.QtWidgets import QApplication
    QApplication.processEvents()
    return w


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication, QMenu
    from src.models import project_kind as pk
    from src.ui import adaptation_ui as ui
    from src.ui import kind_words
    p, season = _sample(single=name == "adapt_menu_single")
    pk.set_current(p)
    kind_words.install_filter()
    w = _write(h, p)
    tree = w.manuscript_tree
    tree.announce = lambda *a, **k: None
    source = p.get_main_manuscript().chapters[1].id
    if name.startswith("adapt_menu"):
        menu = QMenu(w)
        menu.addMenu(QMenu("Move to", menu))
        tree._menu_target = (None, source)
        from src.ui import adapted_from_ui
        adapted_from_ui.add_to_chapter_menu(tree, menu)
        sub = ui.add_to_chapter_menu(tree, menu)
        tree._menu_target = None
        w._harness_menu = (menu, sub)
        item = tree.chapter_item(None, source)
        at = tree.viewport().mapToGlobal(tree.visualItemRect(item).center())
        sub.popup(at)
        sub.adjustSize()
        sub.aboutToHide.connect(w.close)
        return sub, sub
    real_ready = ui.model_ready
    ui.model_ready = lambda: True
    try:
        dlg = ui.start(tree, [source], season)
    finally:
        ui.model_ready = real_ready
    from PyQt6.QtCore import QEvent
    QApplication.processEvents()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)   # the novel's editor
    QApplication.processEvents()
    kind_words._STATE["active"] = True
    kind_words.relabel(w)
    if name == "adapt_write_podcast":
        dlg.close()
        return w, w
    if name == "adapt_draft_podcast":
        from src.ai import adaptation as ad
        llm = _StandIn()
        sections = ad.draft(llm, p, season, [source])
        dlg.voice = ad.voice_for(p, season)
        dlg.model_name = llm.model
        dlg._finished(sections, "")
    dlg.raise_()
    return dlg, dlg
