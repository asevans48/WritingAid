"""G.6: the harness's screens for talk time and breaks.

On a Podcast sample whose first episode has three speakers, unlabelled
words and breaks with lengths (and a Video series with two voices). Drawn,
not counted (rule 13: the cue menu is counted as one group on the
right-click, unchanged; the window is new and its figures are put to the
writer):

* ``talk_podcast``: Who speaks…, each voice's time and share in the
  episode and across the season, the breaks, the share note set at 50%;
* ``talk_video_series``: the same for a video with two voices, no note;
* ``cues_menu_talk_podcast``: the 🎬 Cue or speaker menu at the cursor for a
  podcast: Break and Who speaks…;
* ``talk_write_podcast``: Write's bar with "+ 2 min 30 s of breaks";
* ``package_podcast_speakers``: Podcast package ▸ Speakers, with each
  voice's talk time.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "talk_podcast": ("dialog", "Who speaks…: each voice's time and share in the episode and "
                               "the season, the breaks and the share note (G.6)"),
    "talk_video_series": ("dialog", "Who speaks… for a video with two voices (G.6)"),
    "cues_menu_talk_podcast": ("page", "The 🎬 Cue or speaker menu for a podcast: Break and "
                                       "Who speaks… (G.6)"),
    "talk_write_podcast": ("page", "Write's bar: the minutes and the breaks' length (G.6)"),
    "package_podcast_speakers": ("page", "Publishing tab, Podcast package: Speakers with "
                                         "each voice's talk time (G.6)"),
}

SCRIPT = ("A cold night on the pier, and a truck nobody saw leave.\n"
          "## Cold open\n"
          "HOST: Welcome back to Night Shift. Tonight we go back to the pier, to the night "
          "the truck left and nobody wrote it down. By the end of this episode you will "
          "know who drove it.\n"
          "[MUSIC: low drone fades in]\n"
          "WALT: I told them twice. Nobody wrote it down. I was on the gate from ten.\n"
          "[AD BREAK: sponsor, 1:30]\n"
          "## The call\n"
          "HOST: The call log tells a different story. Here is what it says, line by line, "
          "and who was on shift when it came in.\n"
          "GUEST: I read the log myself. The call came in at two fourteen, and it was "
          "logged at three.\n"
          "[BREAK: music bed, 60s]\n"
          "WALT: They moved me to days the week after. Nobody asked me again.\n"
          "HOST: Nobody asked him again. Next time: the driver.\n")
VIDEO = ("## Cold open\n"
         "NARRATOR: Nobody saw the truck leave the pier that night.\n"
         "[B-ROLL: the pier at night]\n"
         "WALT: I told them twice. Nobody wrote it down.\n"
         "NARRATOR: The call log tells a different story.\n")


def _project(h: Any, kind: str, text: str):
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
    kind = "video_series" if name == "talk_video_series" else "podcast"
    p = _project(h, kind, VIDEO if kind == "video_series" else SCRIPT)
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
        view.doc_pick.setCurrentIndex(view.doc_pick.findData("podcast_speakers"))
        h._show_full(w)
        kind_words.relabel(w)
        return w, w
    w = h._page("write", p)
    h._show_full(w)
    w.manuscript_tree.rebuild()
    kind_words.relabel(w)
    ce = w.current_chapter_editor
    QApplication.processEvents()
    if name == "talk_write_podcast":
        return w, w
    if name == "cues_menu_talk_podcast":
        from src.ui import script_marks_ui
        cur = ce.editor.textCursor()
        cur.setPosition(SCRIPT.index("Welcome"))
        ce.editor.setTextCursor(cur)
        menu = script_marks_ui.popup(ce)
        menu.adjustSize()
        w._harness_menu = menu
        menu.aboutToHide.connect(w.close)
        return menu, menu
    from src.ui import talk_time_ui
    from src.data import talk_time as tt
    if name == "talk_podcast":
        # The note shown as the writer would see it: in memory only (the
        # harness's sample is a scratch project, never the writer's).
        orig = getattr(tt, "_harness_share", None) or tt.share
        tt._harness_share = orig
        tt.share = lambda project: 50 if project is p else orig(project)
    dlg = talk_time_ui.show(ce)
    w._harness_dialog = dlg
    dlg.finished.connect(lambda _r: w.close())
    kind_words.relabel(dlg)
    dlg.raise_()
    return dlg, dlg
