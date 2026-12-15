"""X.5: the harness's screens for the writer's word on what was found.

No model is built, no search is run and nothing is written: the chat's
Preview is drawn with a sample of what a reply was given (invented items).
Drawn, not counted (the Preview is not a counted screen; the Data
Collection tab of ``creativeos_settings``, counted, is not its first tab;
rule 13):

* ``found_preview``: the chat's Preview with the tick on, after a reply:
  its 🔍 tab as rows with Useful · Not for this, one item marked, and
  "Something missing? Find it…" under them, the typed message's text below;
  since X.8 also the line of what was left out at the writer's word, with Put
  back;
* ``found_preview_off``: the same Preview with the tick off (as before X.5);
* ``found_settings``: Settings' Data Collection tab with the tick and
  *Delete what was learned…*, and since X.8 *What the app finds* and its line.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "found_preview": ("dialog", "The chat's Preview with Tune what the app finds on: what the "
                                "last reply was given, as rows to mark (X.5)"),
    "found_preview_off": ("dialog", "The chat's Preview with the tick off, as before (X.5)"),
    "found_settings": ("dialog", "Settings ▸ Data Collection with Tune what the app finds from "
                                 "my use (X.5)"),
}

_ITEMS = [
    ("character:k1", "character", "Wenna Tregear", "A ferry keeper who will not cross after dark."),
    ("faction:f1", "faction", "The Oyster Guild", "Dredgers who own the oyster beds of the creek "
                                                  "and the ledger of every catch."),
    ("chapter_content:c1:0", "chapter_content", "One",
     "From Ch. 1:\nAt the river ford the two sisters agreed to burn the copper ledger."),
    ("plot_event:e1", "plot_event", "The beacon is lit",
     "Somebody lights the beacon on the headland at midnight."),
]
_NOW = ("=== Mixed RAG (cross-type, encyclopedia included) ===\nRELEVANT CONTEXT:\n\n"
        "[FROM YOUR WORLD · FACTION: The Oyster Guild]\nDredgers who own the oyster beds.")


def _reply():
    from src.ai.retrieval import marks
    from src.ai.retrieval.found import Found, Item
    items = [Item(id=i, kind=k, name=n, text=t, rank=r, score=1.0 / r, parts={"words": 1.0 / r})
             for r, (i, k, n, t) in enumerate(_ITEMS, 1)]
    f = Found(task="chat", items=items)
    f.at_your_word = [{"item": "place:p9", "kind": "place", "name": "The drowned chapel",
                       "what": "left out"}]                      # X.8: the Put back line
    r = marks.Reply(id="sample", task="chat", project=None, found=f, when=0.0, tier="large")
    r.marks[items[1].key] = marks.USEFUL
    return r


def _preview(on: bool):
    from src.ui.context_preview_dialog import build_context_preview
    from src.ui.found_rows import FoundView
    view = FoundView(_reply(), None, _NOW) if on else None
    dlg = build_context_preview(None, title="Chat (general) — context preview",
                                intro="This is exactly what the AI will see when you click Send.",
                                system_prompt="You are a helpful creative writing assistant.",
                                user_block="Who keeps the ledger?", rag_summary=_NOW,
                                conversation_history=[{"role": "user", "content": "Hello"}],
                                found_view=view)
    tabs = dlg.tabs
    for i in range(tabs.count()):
        if tabs.tabText(i).startswith("🔍"):
            tabs.setCurrentIndex(i)
    return dlg


def _settings():
    from PyQt6.QtWidgets import QTabWidget
    from src.ui.creativeos_settings_dialog import CreativeOSSettingsDialog
    dlg = CreativeOSSettingsDialog()
    tabs = dlg.findChild(QTabWidget)
    for i in range(tabs.count()):
        if tabs.tabText(i) == "Data Collection":
            tabs.setCurrentIndex(i)
    return dlg


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    if name == "found_settings":
        dlg = _settings()
    else:
        dlg = _preview(name == "found_preview")
    dlg.show()
    return dlg, dlg


__all__ = ["SCREENS", "build"]
