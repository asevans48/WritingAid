"""G.8: the harness's screens for bringing in a transcript.

On a Podcast sample (and a Video series) with a caption file of two
speakers, one of them a character. Drawn, not counted (rule 13: one entry
on a spoken manuscript's right-click in the tree, which is not counted; the
preview is new and its figures are put to the writer):

* ``transcript_preview_podcast``: the preview, "Bring in a transcript":
  the file and its length, the title, each speaker matched (Speaker 1 left
  as written, WALT HENSLEY matched to Walt), the times, what will be made
  and the first lines;
* ``transcript_preview_video_series``: the same for a video, a long file
  name (it wraps), one speaker made a new person;
* ``transcript_menu_podcast``: the tree's right-click on the season, with
  ＋ New episode from a transcript….

Nothing is brought in: the sample is drawn, never saved.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

SCREENS: Dict[str, Tuple[str, str]] = {
    "transcript_preview_podcast": ("dialog", "Bring in a transcript: the preview, speakers "
                                             "matched, the times and what will be made (G.8)"),
    "transcript_preview_video_series": ("dialog", "Bring in a transcript for a video, a "
                                                  "speaker made a new person (G.8)"),
    "transcript_menu_podcast": ("page", "The tree's right-click on a season: ＋ New episode "
                                        "from a transcript… (G.8)"),
}

SRT = ("1\n00:00:01,000 --> 00:00:04,000\nSpeaker 1: Welcome back to Night Shift. Tonight, "
       "the man who was on the gate.\n\n"
       "2\n00:00:04,500 --> 00:00:07,000\nWALT HENSLEY: I told them twice. Nobody wrote it "
       "down.\n\n"
       "3\n00:00:07,200 --> 00:00:09,000\n[MUSIC]\n\n"
       "4\n00:05:10,000 --> 00:05:12,500\nSpeaker 1: Why did nobody listen?\n\n"
       "5\n00:05:13,000 --> 00:05:15,000\nWALT HENSLEY: They moved me to days the week "
       "after.\n\n"
       "6\n00:05:16,000 --> 00:05:18,000\nMARIA ORTIZ: I kept the call log. It was logged "
       "at three.\n")


def _project(h: Any, kind: str):
    from src.models.project import Character
    p = h._kind_project(kind)
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    return p


def build(h: Any, name: str):
    """(window, focus) for one screen; ``h`` is the harness module."""
    from PyQt6.QtWidgets import QApplication
    from src.data import transcript_import as ti
    from src.models import project_kind as pk
    from src.ui import kind_words
    from src.ui import transcript_ui as ui
    kind = "video_series" if name.endswith("video_series") else "podcast"
    p = _project(h, kind)
    pk.set_current(p)
    kind_words.install_filter()
    if name == "transcript_menu_podcast":
        p.project_path = p.project_path or "/nonexistent/Night Shift.writerproj"
        w = h._page("write", p)
        h._show_full(w)
        tree = w.manuscript_tree
        tree.rebuild()
        kind_words.relabel(w)
        item = tree.manuscript_item(None)
        at = tree.viewport().mapToGlobal(tree.visualItemRect(item).center())
        menu, _actions = tree.manuscript_menu(None)
        w._harness_menu = menu
        menu.popup(at)
        menu.adjustSize()
        menu.aboutToHide.connect(w.close)
        return menu, menu
    stem = ("Night Shift ep 4 the gate, the call log and the week after (full interview)"
            if kind == "video_series" else "Night Shift ep 4")
    t = ti.read_text(SRT, "srt", stem, p)
    dlg = ui.PreviewDialog(None, p, None, t)
    if kind == "video_series":
        orig = ui.ask_name
        ui.ask_name = lambda parent, suggested: suggested
        try:
            box = dlg.combos["MARIA ORTIZ"]
            box.setCurrentIndex(box.findData(ui.NEW))
        finally:
            ui.ask_name = orig
    dlg.show()
    kind_words.relabel(dlg)
    QApplication.processEvents()
    dlg.raise_()
    return dlg, dlg
