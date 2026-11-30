"""G.7: the harness's screens for the guest sheet.

On a Podcast sample (and a Video series) whose first part has a host and a
guest who is on Story ▸ Characters. Drawn, not counted (rule 13: the sheet
is one more document in the package's list; the package's own counts are
unchanged, and the sheet's figures are put to the writer):

* ``package_guest_podcast``: Podcast package ▸ Guest sheet, filled in
  without a model: Guests ▾, Insert into script, the guest's introduction,
  questions (one ticked, a follow-up), Avoid;
* ``package_guest_video_series``: the same in a Video package;
* ``package_guest_menu``: the Guests ▾ menu, one person ticked.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "package_guest_podcast": ("page", "Publishing tab, Podcast package: the Guest sheet "
                                      "(guests, introduction, questions, avoid) (G.7)"),
    "package_guest_video_series": ("page", "Publishing tab, Video package: the Guest sheet "
                                           "(G.7)"),
    "package_guest_menu": ("page", "The Guest sheet's Guests ▾ menu (G.7)"),
}

SCRIPT = ("## Cold open\n"
          "HOST: Welcome back to Night Shift. Tonight, the man who was on the gate.\n"
          "## The call\n"
          "WALT: I told them twice. Nobody wrote it down. I was on the gate from ten.\n"
          "HOST: Why did nobody listen?\n"
          "WALT: They moved me to days the week after.\n")


def _project(h: Any, kind: str):
    from src.models.project import Character
    p = h._kind_project(kind)
    p.characters = [
        Character(id="w", name="Walt Hensley", character_type="major",
                  personality="A night watchman on the pier for thirty years, who saw the "
                              "truck leave and told the police twice."),
        Character(id="m", name="Maria Ortiz", character_type="minor",
                  personality="The council clerk who kept the call log."),
    ]
    for ch in p.manuscript.chapters:
        ch.content = SCRIPT
        ch.word_count = len(SCRIPT.split())
    first = p.manuscript.chapters[0]
    first.planning.description = "Walt remembers the night the truck left the pier"
    first.planning.scene_list = ["The gate at ten", "The call nobody logged"]
    return p


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from src.models import project_kind as pk
    from src.ui import kind_words
    from src.ui.agent_manager_widget import AgentManagerWidget
    kind = "video_series" if name.endswith("video_series") else "podcast"
    p = _project(h, kind)
    pk.set_current(p)
    kind_words.install_filter()
    w = AgentManagerWidget()
    w.set_project(p)
    w.load_data(p.agent_contacts)
    w.agent_list.setCurrentRow(0)
    view = w.package_view
    view.part_pick.setCurrentIndex(view.part_pick.findData("chapter:c1"))
    doc = "video_guests" if kind == "video_series" else "podcast_guests"
    view.doc_pick.setCurrentIndex(view.doc_pick.findData(doc))
    from PyQt6.QtWidgets import QApplication
    from src.ui import background
    background.wait_all(10000)                   # the sheet is filled in (no model)
    QApplication.processEvents()
    part = view.guest_part
    if part.boxes:                               # as the writer would leave it mid-recording
        from PyQt6.QtCore import Qt
        box = part.boxes[0]
        items = [box.tree.topLevelItem(i) for i in range(box.tree.topLevelItemCount())]
        asked = next((i for i in items if not i.text(0).startswith("[")), None)
        if asked is not None:
            asked.setCheckState(0, Qt.CheckState.Checked)
        box.avoid.setPlainText("His health")
        part.push()
    h._show_full(w)
    kind_words.relabel(w)
    if name == "package_guest_menu":
        part._fill_guests()
        menu = part.guests_menu
        menu.adjustSize()
        menu.popup(part.guests_btn.mapToGlobal(part.guests_btn.rect().bottomLeft()))
        w._harness_menu = menu
        menu.aboutToHide.connect(w.close)
        return menu, menu
    return w, w
