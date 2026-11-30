"""G.3: the harness's screens for the two-column script and the shot list.

On a Video series (and a Podcast) sample whose first script has every kind
of cue, the two new ones (``[TEXT: …]``, ``[GFX: …]``) among them. Drawn,
not counted (rule 13: the cue menu is counted as one group on the
right-click, unchanged; the window is new and its figures are put to the
writer):

* ``columns_video_series``: Two columns, said beside shown, the time down
  the side;
* ``columns_no_cues``: the same for a script with no cues: one column's
  worth, and the line saying so;
* ``cues_menu_video_series``: the 🎬 Cue or speaker menu at the cursor
  (Ctrl+Shift+K) for a video: On-screen text, Graphic and Two columns…;
* ``package_video_shots``: Publish ▸ Publishing ▸ Video package ▸ Shot list;
* ``package_podcast_sounds``: Podcast package ▸ Sound sheet.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "columns_video_series": ("dialog", "Two columns: a video script said beside shown, with "
                                       "the time down the side (G.3)"),
    "columns_no_cues": ("dialog", "Two columns for a script with no cues: one column's worth "
                                  "and a line saying so (G.3)"),
    "cues_menu_video_series": ("page", "The 🎬 Cue or speaker menu at the cursor for a video: "
                                       "On-screen text, Graphic, Two columns… (G.3)"),
    "package_video_shots": ("page", "Publishing tab, Video package: the Shot list (G.3)"),
    "package_podcast_sounds": ("page", "Publishing tab, Podcast package: the Sound sheet "
                                       "(G.3)"),
}

SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw the truck leave the pier that night. By the end of this "
          "video you will know who drove it, and why the night watch never wrote it down.\n"
          "[B-ROLL: the pier at night, rain on the boards, one lamp still lit]\n"
          "[TEXT: Pier 9, 14 March, 2:14 a.m.]\n"
          "WALT: I told them twice. [MUSIC: low drone fades in] Nobody wrote it down.\n"
          "## The call\n"
          "HOST: Welcome back. The call log tells a different story. [GFX: the call log, "
          "2:14 a.m. circled in red]\n"
          "[SOUND: a phone rings, twice]\n"
          "HOST: Here is what it says, line by line, and who was on shift when it came in.\n"
          "[AD BREAK]\n"
          "## What happened next\n"
          "WALT: They moved me to days the week after. Nobody asked me again.\n"
          "[VISUAL: Walt's old timecard, the night shift crossed out]\n")
PLAIN = ("## Cold open\n"
         "NARRATOR: Nobody saw the truck leave the pier that night.\n"
         "WALT: I told them twice. Nobody wrote it down.\n"
         "HOST: Welcome back. The call log tells a different story.\n")


def _project(h: Any, kind: str, text: str = SCRIPT):
    from src.models.project import Character
    p = h._kind_project(kind)
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major",
                              personality="A night watchman on the pier for thirty years.")]
    for ch in p.manuscript.chapters:
        ch.content = text
        ch.word_count = len(text.split())
    return p


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication
    from src.models import project_kind as pk
    from src.ui import kind_words
    kind = "podcast" if name == "package_podcast_sounds" else "video_series"
    p = _project(h, kind, PLAIN if name == "columns_no_cues" else SCRIPT)
    pk.set_current(p)
    kind_words.install_filter()
    if name.startswith("package_"):
        from src.ui.agent_manager_widget import AgentManagerWidget
        w = AgentManagerWidget()
        w.set_project(p)
        w.load_data(p.agent_contacts)
        w.agent_list.setCurrentRow(0)
        view = w.package_view
        view.part_pick.setCurrentIndex(view.part_pick.findData("chapter:c1"))
        doc = "podcast_sounds" if kind == "podcast" else "video_shots"
        view.doc_pick.setCurrentIndex(view.doc_pick.findData(doc))
        h._show_full(w)
        kind_words.relabel(w)
        return w, w
    w = h._page("write", p)
    h._show_full(w)
    w.manuscript_tree.rebuild()
    kind_words.relabel(w)
    ce = w.current_chapter_editor
    QApplication.processEvents()
    if name == "cues_menu_video_series":
        from src.ui import script_marks_ui
        cur = ce.editor.textCursor()
        cur.setPosition(SCRIPT.index("Welcome"))
        ce.editor.setTextCursor(cur)
        menu = script_marks_ui.popup(ce)
        menu.adjustSize()
        w._harness_menu = menu
        menu.aboutToHide.connect(w.close)
        return menu, menu
    from src.ui import script_columns_ui
    dlg = script_columns_ui.show(ce)
    w._harness_dialog = dlg
    dlg.finished.connect(lambda _r: w.close())
    kind_words.relabel(dlg)
    dlg.raise_()
    return dlg, dlg
