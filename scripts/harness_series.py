"""G.16: the harness's screens for the series tools.

A Novel sample of two books, "The Pier" (three chapters) and its sequel
"Ash Road" (a novella, two chapters), put in reading order; the first
book read by a stand-in that answers as a model would (no model is run),
so its style sheet holds facts and the sequel's first chapter has a note
against them. A long novella name shows how the box elides. Drawn, not
counted (rule 13: Order in the series… is a right-click entry, the box is
reached only from it; From the earlier books is a link in a Companion
section that is already there; Previously is one more entry in the
package's document list; Across the books is lines and links in the
Critique's list):

* ``series_order_novel``: the Order in the series box;
* ``series_carry_novel``: Write, the sequel's first chapter, the side
  panel's Where you left off with From the earlier books open;
* ``series_previously_novel``: Publish ▸ Publishing ▸ the package, the
  sequel, Previously filled in from the story (no model);
* ``series_continuity_novel``: the Critique, the sequel's first chapter:
  Across the books under Continuity;
* ``series_previously_podcast``: the same sample as a Podcast (seasons in
  order): the season's package, Previously, in a podcast's words.
"""

from __future__ import annotations

import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "series_order_novel": ("dialog", "The tree's right-click ▸ Order in the series…: the "
                                     "books in reading order (G.16)"),
    "series_carry_novel": ("page", "Write, a sequel's chapter: Details ▸ Where you left off "
                                   "▸ From the earlier books (G.16)"),
    "series_previously_novel": ("page", "Publishing ▸ the sequel's package: Previously, "
                                        "filled in from the story (G.16)"),
    "series_continuity_novel": ("page", "The Critique, a sequel's chapter: Across the books "
                                        "under Continuity (G.16)"),
    "series_previously_podcast": ("page", "A podcast's season package: Previously, the "
                                          "earlier season in its own words (G.16)"),
}

LONG = "Ash Road, or the Long Winter at the Lighthouse on the Northern Point"
STORM = ("The storm came in off the sea. Tobias tied the boats down and went home.\n\n"
         "Mara watched from the window until the lamps went out.\n")
PIER = ("Mara stood on the pier. Her eyes were grey as slate. Three ships sailed out of "
        "Greywater at dawn, and she watched them go.\n")
REVEAL = ("That night Tobias told her the truth. Mara was the captain's daughter all "
          "along.\n")
RETURN = ("A year later Mara came back to Greywater, her blue eyes on the harbour. The "
          "lighthouse was dark.\n")
ROAD = "Tobias met her on the road out of town and said nothing about the ships.\n"


class StandIn:
    """Answers the story read as a model would for this sample."""
    model = "stand-in"

    def generate_text(self, prompt, system="", **kw):
        if "Outline this chapter" in prompt:
            return "SCENE | She | they wait | she decides to go | NONE\nREADER | 3 | fine | NONE"
        if "Look for three kinds of problem" not in prompt:
            n = len(re.findall(r"^\d+\. \[", prompt, re.M))
            return "\n".join(f"{i + 1}. REAL — weak" for i in range(n)) or "NONE"
        if "CHAPTER (The Pier)" in prompt:
            return ('NONE\nFACT | Mara | grey eyes | "Her eyes were grey as slate"\n'
                    'FACT | Greywater | three ships sailed at dawn | '
                    '"Three ships sailed out of Greywater at dawn"\n')
        if "CHAPTER (The Reveal)" in prompt:
            return ('NONE\nFACT | Mara | is the captain\'s daughter | '
                    '"Mara was the captain\'s daughter"\n')
        if "CHAPTER (The Return)" in prompt and "FACTS FROM THE EARLIER BOOKS" in prompt:
            return ('CONTINUITY | "her blue eyes on the harbour" | "Her eyes were grey as slate" '
                    '| Her eyes were grey in the first book\n')
        return "NONE"


def _sample(kind: str = "novel"):
    from src.ai import readiness as rd
    from src.data import book_order
    from src.models import project_kind as pk
    from src.models.project import (Chapter, Character, CharacterTension, Manuscript,
                                    StoryMemoryEntry, Subplot, SubplotNote, WriterProject)
    folder = Path(tempfile.mkdtemp(prefix="series_", dir=os.environ.get("HOME")))
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="The Pier",
                                                                author="Ann Writer"))
    p.project_path = str(folder / "Night Shift.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=t, content=x)
                             for n, t, x in ((1, "The Storm", STORM), (2, "The Pier", PIER),
                                             (3, "The Reveal", REVEAL))]
    p.manuscript.chapters[1].planning.description = ("Mara watches three ships leave "
                                                     "Greywater at dawn")
    p.manuscript.chapters[1].planning.subplot_notes = [
        SubplotNote(title="The ships", content="Three left; none came back.")]
    sp = p.create_subproject(LONG)
    sp.manuscript.chapters = [Chapter(id="a1", number=1, title="The Return", content=RETURN),
                              Chapter(id="a2", number=2, title="The Road", content=ROAD)]
    p.characters = [Character(id="m", name="Mara Venn", character_type="protagonist"),
                    Character(id="t", name="Tobias", character_type="major")]
    p.story_planning.subplots = [Subplot(id="s", title="The lighthouse",
                                         description="Who keeps the light dark?")]
    p.story_planning.tensions = [CharacterTension(id="t", title="Mara and Tobias",
                                                  stakes="Whether she can trust him again.",
                                                  current_state="unresolved")]
    p.story_memory.append(StoryMemoryEntry(text="Tobias never lies to Mara.", pinned=True))
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    book_order.set_order(p, [None, sp.id])
    llm = StandIn()
    rd.book_report(p, llm=llm)
    rd.book_report(p, scope=sp.id, llm=llm)
    return p, sp.id


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication
    from src.models import project_kind as pk
    from src.ui import kind_words
    kind = "podcast" if name.endswith("_podcast") else "novel"
    p, book2 = _sample(kind)
    pk.set_current(p)
    kind_words.install_filter()
    if name == "series_order_novel":
        from src.ui.book_order_ui import BookOrderBox
        box = BookOrderBox(p)
        box.show()
        return box, box
    if name == "series_carry_novel":
        from src.ui import series_carry_ui
        p.activate_subproject(book2)
        ed = h._chapter_editor(p)
        panel = ed.companion.panel
        ed._show_right_panel(panel)
        panel.show_left_off()
        series_carry_ui._OPEN["open"] = True
        series_carry_ui.draw(panel)
        QApplication.processEvents()
        panel.scroll.ensureWidgetVisible(panel.series_carry_label, 0, 0)
        series_carry_ui._OPEN["open"] = False      # every other screen as it was
        return ed, panel
    if name in ("series_previously_novel", "series_previously_podcast"):
        from src.ui.agent_manager_widget import AgentManagerWidget
        if kind != "novel":
            p.activate_subproject(book2)
        w = AgentManagerWidget()
        w.set_project(p)
        w.load_data(p.agent_contacts)
        w.agent_list.setCurrentRow(0)
        view = w.package_view
        h._settle(QApplication.instance())
        if kind == "novel":
            view.scope_pick.setCurrentIndex(view.scope_pick.findData(book2))
        else:
            view.part_pick.setCurrentIndex(view.part_pick.findData(book2))
        h._settle(QApplication.instance())
        view.show_document("previously")
        h._settle(QApplication.instance())
        h._show_full(w)
        kind_words._STATE["active"] = True
        kind_words.relabel(w)
        return w, w
    # series_continuity_novel
    from src.ai import readiness as rd
    from src.ui.grader_widget import GraderWidget
    p.activate_subproject(book2)
    g = GraderWidget()
    g.set_project(p)
    sc = g.scorecard
    sc.manuscript_combo.setCurrentIndex(max(0, sc.manuscript_combo.findData(book2)))
    sc._render(rd.book_report(p, scope=book2))
    sc._select_chapter("a1", None)
    h._show_full(g)
    kind_words._STATE["active"] = True
    kind_words.relabel(g)
    return g, g
