"""G.18: the harness's screens for callbacks (Said before).

A Podcast sample of four episodes (a guest named in the first, a promise
"we'll come back to the lighthouse in a later episode" not yet returned
to, a "next week" promise kept by the second, dates and a link on the
series page), and the G.16 Novel sample of two books in reading order.
Drawn, not counted (rule 13: Said before is a link in the Companion's
Where you left off section, which is already there; Mentioned is a
paragraph of the package's Show notes or Description):

* ``callbacks_podcast``: Write, episode 3: Details ▸ Where you left off ▸
  Said before open: an earlier episode's sentence with Open and Insert a
  callback, the promise left open, and a model's note with Right · Not
  right (a stand-in's reading, no model is run);
* ``callbacks_novel``: Write, the sequel's first chapter: Said before
  beside From the earlier books;
* ``callbacks_package_podcast``: Publish ▸ Publishing ▸ the Podcast
  package, episode 3's Show notes with Mentioned.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCREENS: Dict[str, Tuple[str, str]] = {
    "callbacks_podcast": ("page", "Write, an episode: Details ▸ Where you left off ▸ Said "
                                  "before, with a model's note (G.18)"),
    "callbacks_novel": ("page", "Write, a sequel's chapter: Said before beside From the "
                                "earlier books (G.18)"),
    "callbacks_package_podcast": ("page", "Publishing ▸ an episode's Show notes: Mentioned, "
                                          "the earlier episodes with their links (G.18)"),
}

E1 = ("HOST: Welcome to the show. Tonight I met Walt Hensley at the harbour, the man who kept "
      "the Gull Point light for thirty-one years before the council switched it off. He told "
      "me about the lighthouse on Gull Point. We'll come back to the lighthouse in a later "
      "episode.\nHOST: Next week, the ferry timetable and why it changed.\n")
E2 = "HOST: This week, the ferry timetable. The ferry timetable changed in March.\n"
E3 = ("HOST: Today the harbour council met in the back room of the Anchor. Walt was there, "
      "angry as ever.\n")
E4 = "HOST: Walt took us up the lighthouse at last.\n"


def _podcast():
    from src.data import series_status as ss
    from src.models import project_kind as pk
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    folder = Path(tempfile.mkdtemp(prefix="callbacks_", dir=os.environ.get("HOME")))
    p = WriterProject(name="The Fall", manuscript=Manuscript(title="The Fall"))
    p.project_path = str(folder / "The Fall.writerproj")
    pk.set_kind(p, "podcast")
    titles = ("Low Tide: the Keeper of the Gull Point Light", "The Ferry", "Council",
              "The Light")
    p.manuscript.chapters = [Chapter(id=f"e{i}", number=i, title=titles[i - 1], content=x)
                             for i, x in enumerate((E1, E2, E3, E4), 1)]
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    for cid, when in (("e1", "2026-11-03"), ("e2", "2026-11-10"), ("e3", "2026-11-17")):
        ss.set_date(p, cid, when)
    ss.set_link(p, "e1", "https://example.org/the-fall/1")
    return p


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication
    from src.models import project_kind as pk
    from src.ui import callbacks_ui, kind_words
    kind_words.install_filter()
    if name == "callbacks_novel":
        import harness_series
        from src.ui import series_carry_ui
        p, book2 = harness_series._sample("novel")
        pk.set_current(p)
        p.activate_subproject(book2)
        from src.ui.manuscript_editor import ChapterEditor
        ed = ChapterEditor(p.get_subproject(book2).manuscript.chapters[0], project=p)
        h._show_full(ed)
        panel = ed.companion.panel
        ed._show_right_panel(panel)
        panel.show_left_off()
        callbacks_ui._OPEN["open"] = True
        callbacks_ui.draw(panel)
        series_carry_ui.draw(panel)
        QApplication.processEvents()
        panel.scroll.ensureWidgetVisible(panel.said_before_label, 0, 0)
        callbacks_ui._OPEN["open"] = False        # every other screen as it was
        return ed, panel
    p = _podcast()
    if name == "callbacks_package_podcast":
        from src.data import submission_store as store
        from src.ui.agent_manager_widget import AgentManagerWidget
        w = AgentManagerWidget()
        w.set_project(p)
        w.load_data(p.agent_contacts)
        w.agent_list.setCurrentRow(0)
        view = w.package_view
        h._settle(QApplication.instance())
        view.part_pick.setCurrentIndex(view.part_pick.findData(store.chapter_scope("e3")))
        h._settle(QApplication.instance())
        view.show_document("podcast_notes")
        h._settle(QApplication.instance())
        h._show_full(w)
        kind_words._STATE["active"] = True
        kind_words.relabel(w)
        return w, w
    # callbacks_podcast
    from src.ai import callbacks
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(p.manuscript.chapters[2], project=p)
    h._show_full(ed)
    panel = ed.companion.panel
    ed._show_right_panel(panel)
    panel.show_left_off()
    callbacks_ui._OPEN["open"] = True
    callbacks_ui.draw(panel)
    said = panel._said_shown
    if said is not None and said.parts:                    # a stand-in's reading
        part = next(x for x in said.parts if x.chapter_id == "e1")
        note = callbacks.Promise(part, "He told me about the lighthouse on Gull Point.",
                                 about="the lighthouse story", model="stand-in")
        callbacks_ui._MODEL[callbacks_ui._key(panel._said)] = {"model": "stand-in",
                                                               "promises": [note]}
        callbacks_ui.draw(panel)
    kind_words._STATE["active"] = True
    kind_words.relabel(ed)
    h._settle(QApplication.instance())
    panel.scroll.ensureWidgetVisible(panel.said_before_label, 0, 0)
    callbacks_ui._OPEN["open"] = False
    callbacks_ui._MODEL.clear()
    return ed, panel
