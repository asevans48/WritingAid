"""D.20: the harness's screens for the whole side panel beside every screen.

The Characters screen with the side panel beside it, as away from Write: the
chapter's own panel (Planner · Feedback · Companion · Chat) moved into the
box at the window's right edge (``panel_away.Box``), under the line naming
the chapter with Change ▾. For a Novel sample and a sample of each other
kind (its words on screen, no novel word left). Nothing is written.

* ``panel_away_planner``: on Planner;
* ``panel_away_companion``: on the Companion;
* ``panel_away_chat``: on Chat, with a sample conversation;
* ``panel_away_<tab>_<kind>``: the same for each other kind.

Drawn, not counted (rule 13): each tab's own counts are those of Write's
side panel ("planner", "feedback", "companion"; Chat as "assistant"),
counted as before; the panel beside the screens goes from 1 tab to 4, asked
for by the writer (30 Nov) and recorded in ``screens_baseline.json``'s
``_about``. The panel with no chapter open is "assistant".
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

import kind_samples

KINDS = kind_samples.NEW_KINDS
TABS = ("planner", "companion", "chat")
NAMES = {"planner": "Planner", "companion": "the Companion", "chat": "Chat"}

SCREENS: Dict[str, Tuple[str, str]] = {}
for _tab in TABS:
    SCREENS[f"panel_away_{_tab}"] = (
        "page", f"Characters beside the whole side panel (Planner · Feedback · Companion · "
                f"Chat), as away from Write, on {NAMES[_tab]} (D.20). Drawn, not counted")
    for _k in KINDS:
        SCREENS[f"panel_away_{_tab}_{_k}"] = (
            "page", f"The same on {NAMES[_tab]} for a {_k.replace('_', ' ')} sample, its words "
                    "on screen (D.20). Drawn, not counted")


def _parts(name: str) -> Tuple[str, str]:
    rest = name[len("panel_away_"):]
    tab, _, kind = rest.partition("_")
    return tab, kind


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QSplitter
    from src.models import project_kind as pk
    from src.ui import chat_side, kind_words, panel_away
    from src.ui.manuscript_editor import ChapterEditor
    tab, kind = _parts(name)
    if kind:
        folder = Path(tempfile.mkdtemp(prefix=f"away_{kind}_", dir=os.environ.get("HOME")))
        p = kind_samples.build(kind, folder)
        pk.set_current(p)
        kind_words.install_filter()
    else:
        p = h._sample_project()
    ed = ChapterEditor(p.manuscript.chapters[0], project=p)
    page = h._page("characters", p)
    top = QSplitter()
    top.addWidget(page)
    holder = chat_side.Holder()
    box = panel_away.Box(holder)
    top.addWidget(box)
    top.setStretchFactor(0, 3)
    top.setStretchFactor(1, 1)
    rp = ed.right_panel
    box.put(rp)
    holder.setVisible(False)
    rp.setVisible(True)
    box.name.setText(panel_away.chapter_name(ed.chapter, p))
    box.change.setToolTip(pk.say(p, panel_away.CHANGE_TIP))
    target = {"planner": ed.planner_widget, "companion": ed.companion.panel,
              "chat": ed.chat_page}[tab]
    if tab == "chat":
        chat = h._sample_chat()
        ed.chat_page.take(chat)
        chat_side._HeadFit(chat)             # as the app's one chat: shorter words when narrow
    rp.setCurrentWidget(target)
    top._keep = ed                       # the chapter editor stays while its panel is drawn
    h._show_full(top)
    if kind:
        kind_words.relabel(top)
        top.setProperty("kinds_project", p)
    return top, box
