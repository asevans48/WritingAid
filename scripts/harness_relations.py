"""C.10: the harness's screens for relationships across the book.

No model is built and nothing is sent: sample readings (as the job would
keep them) are written to the readiness file of the P.8 sample (twelve
chapters, Mara Venn and Tobin) under the harness's scratch HOME, then the
character's page is drawn with the card open. Drawn, not counted (the
Characters tab is counted as ``characters``, which shows no page; rule 13):

* ``relation_card``: Mara Venn's page, 🤝 How they see ▸ Tobin, with kept
  readings for four of the chapters they share: the two lines, where it
  turns, a note against the writer's notes;
* ``relation_plain``: the same with nothing kept and no model: what the
  text shows (the chapters they share, the lines naming the other).
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "relation_card": ("page", "Characters: a character's page with How they see ▸ another, "
                              "from kept readings (C.10)"),
    "relation_plain": ("page", "Characters: How they see ▸ another with nothing kept and no "
                               "model: what the text shows (C.10)"),
}

_SCORES = [(4, 3, 1), (4, 2, 2), (2, 1, 4), (1, 1, 5)]


def _sample(project: Any, chapter: Any, i: int) -> Dict[str, Any]:
    from src.ai import relations as rel
    text = chapter.content or ""
    a_quote = "I'll get the lamp"
    b_quote = "Go,\" Tobin said. \"Now."
    t, w, n = _SCORES[i]

    def m(score, quote):
        at = text.find(quote)
        return {"score": score, "quote": quote if at >= 0 else "", "start": at,
                "end": at + len(quote) if at >= 0 else -1}
    entry = {"kind": rel.KIND, "by": "model", "model": "critic", "short": "critic",
             "size": "large", "chapter_id": chapter.id, "title": chapter.title,
             "pair": rel.pair_of("Mara Venn", "Tobin"),
             "sees": {"Mara Venn": {"of": "Tobin", "trust": m(t, a_quote),
                                    "warmth": m(w, a_quote), "tension": m(n, a_quote),
                                    "short": ["she relies on him", "she keeps him close",
                                              "she starts to doubt him", "she fears him"][i]},
                      "Tobin": {"of": "Mara Venn", "trust": m(3, b_quote),
                                "warmth": m(2, b_quote), "tension": m(n, b_quote),
                                "short": "he gives orders and expects her to follow"}},
             "turn": ({"what": "she stops answering him", "quote": b_quote.split('"')[0],
                       "start": -1, "end": -1} if i == 2 else None),
             "against": ([{"name": "Mara Venn", "what": "she obeys him at once, against "
                                                       "“guarded”", "quote": "", "start": -1,
                           "end": -1}] if i == 1 else []),
             "dropped": 0, "compact": False, "assumes": 0, "date": "2026-11-30 14:05",
             "text_hash": rel.text_hash(text), "v": rel.VERSION}
    return entry


def _project(h: Any, keep: bool):
    from src.ai import relations as rel
    folder = Path(tempfile.mkdtemp(prefix="relations_", dir=os.environ["HOME"]))
    project = h._character_project()
    project.project_path = str(folder / "Sample.writerproj")    # never saved: only its side file
    if keep:
        shared = [t for t in rel.together(project, "Mara Venn", "Tobin")]
        for i, t in enumerate(shared[:4]):
            ch = next(c for c in project.manuscript.chapters if c.id == t.chapter_id)
            rel.keep(project, ch.id, _sample(project, ch, i))
    return project


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QScrollArea
    from src.ui import relation_page as rp
    from src.ui.characters_widget import CharactersWidget
    project = _project(h, keep=name == "relation_card")
    w = CharactersWidget()
    w.set_project(project)
    w.load_data(project.characters)
    w.character_list.setCurrentRow(0)
    page = w.current_character_widget
    rp._model = lambda: ("", "")                  # never a model here
    rp.show(page, "Tobin")
    h._show_full(w)
    rp.draw(page)
    scroll = page.findChild(QScrollArea)
    if scroll is not None:
        scroll.ensureWidgetVisible(page.relation_btn, 0, 0)
        scroll.verticalScrollBar().setValue(page.relation_btn.y() - 8)
    return w, w
