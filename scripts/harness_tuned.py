"""T.5: the harness's screens for the per-model row, "Settings while it
writes: Fixed · Tuned". Drawn, not counted (the row is two radio choices
and text links, no button; the boxes are setup boxes, not main screens).

* ``tuned_server_row``: **A server… ▸ Models on this server** at the box,
  ``fast`` chosen, *Tune the model's settings from my use* ticked (in
  memory), the chat in shadow with sample figures, scrolled to the row;
* ``tuned_models_row``: Settings ▸ Models with Gemma 4 chosen, the row
  under its limits;
* ``tuned_server_off``: the same box with the tick off (the row greyed).

Nothing is written to the writer's settings: the ticks are read from a
store in memory (given back after each screen is built); the sample
figures go to the harness's scratch HOME.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "tuned_server_row": ("dialog", "A server… ▸ Models on this server: fast, with Settings "
                                   "while it writes: Fixed · Tuned (T.5)"),
    "tuned_server_off": ("dialog", "The same box with Tune the model's settings unticked: "
                                   "the row greyed (T.5)"),
    "tuned_models_row": ("dialog", "Settings ▸ Models: Gemma 4 chosen, with Settings while it "
                                   "writes under its limits (T.5)"),
}


class _Store(dict):
    def get(self, key, default=None):
        return dict.get(self, key, default)

    def set(self, key, value):
        self[key] = value


def _ticks(on: bool):
    """The two ticks from a store in memory (given back by :func:`build`);
    sample figures for the chat on ``fast`` in the scratch HOME."""
    from src.ai.sampling import controller, switches
    before = switches._config
    store = _Store({switches.TUNING: on, switches.QUESTIONS: on})
    switches._config = lambda: store
    st = {"v": 1, "entries": {"chat|box|fast": {"recent": (
        [{"g": f"s{i}", "m": "today", "v": 1.0, "h": (1.0 if i % 3 else -0.5) if i < 12
          else None} for i in range(40)])}}}
    controller._save_state(st)
    return before


def _server_box(h: Any, on: bool):
    from PyQt6.QtWidgets import QScrollArea
    from src.ui.task_server_dialog import TaskServerDialog
    dlg = TaskServerDialog("General chat", "server:http://10.0.0.50:4000/v1|fast")
    dlg.show_result({"ok": True, "message": (
        "Connected to 10.0.0.50:4000. Models: critic, coder, fast. “fast” answered "
        "(“Blue.”) in 0.9 s. It writes about 45 words a second. Context size: not reported."),
        "models": ["critic", "coder", "fast"],
        "profile": {"route": "completions", "listed": ["critic", "coder", "fast"],
                    "one_at_a_time": True,
                    "models": {"fast": {"thinking_off": True, "write_tps": 58.0}}}})
    dlg._show_setup("fast")
    dlg.show()
    area = dlg.findChild(QScrollArea)
    if area is not None:
        area.ensureWidgetVisible(dlg.tuned_row, 0, 40)
    return dlg, dlg


def _models_page(h: Any):
    from src.ai.sampling import gate
    from src.ui import local_models_page as lmp
    dlg = h._settings_dialog()
    from src.ui import settings_look
    row = settings_look.find_row(dlg, "Models")
    if row >= 0:
        dlg._category_list.setCurrentRow(row)
    page = getattr(dlg, "model_pages", None)                 # the one Models page (N.18)
    if page is not None:
        cards = [c.entry for c in page.cards if c.entry.get("kind") in ("local", "saved")]
        pick = next((e for e in cards if e["id"] == gate.GEMMA_4), cards[0] if cards else None)
        if pick is not None:
            page.pick(pick)
    from types import SimpleNamespace
    lmp.show_tuned(dlg, SimpleNamespace(model_id=gate.GEMMA_4))   # Gemma 4's row, listed or not
    dlg.show()
    row_w = getattr(dlg, "tuned_row", None)
    if row_w is not None:
        from PyQt6.QtWidgets import QApplication, QScrollArea
        QApplication.processEvents()
        for area in dlg.findChildren(QScrollArea):
            if area.isAncestorOf(row_w):
                area.ensureWidgetVisible(row_w, 0, 80)
    return dlg, dlg


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from src.ai.sampling import switches
    before = _ticks(name != "tuned_server_off")
    try:
        if name == "tuned_models_row":
            return _models_page(h)
        return _server_box(h, name != "tuned_server_off")
    finally:
        switches._config = before                  # the other screens as they were


__all__ = ["SCREENS", "build"]
