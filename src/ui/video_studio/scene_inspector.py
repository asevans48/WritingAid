"""The Studio view's scene inspector (piece N.15).

At the right of the preview, the chosen scene in cards:

* **In this scene**: its characters and places (``character_refs``,
  ``location_refs``) and its chapter.
* **Sound**: its narration (words and length) and voiceover takes; they
  are edited in the scene editor, as today.
* **Clips and stills**: each clip with its kind, length and the favourite
  marked; a click shows it in the preview.
* **The actions**: Generate video clip (the view's one main button),
  Generate image still, Edit scene…, and More ▾ (the board card's own
  right-click menu: every other action, nothing dropped).
"""

from __future__ import annotations

import html
from typing import Any, Callable, Optional

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from src.ui import theme
from src.ui.video_studio.scene_strip import clock


def _c(token: str) -> str:
    return theme.color(token)


def _card(title: str):
    from src.ui.ui_kit import card
    c = card()
    head = QLabel(title)
    head.setProperty("subheading", True)
    c.layout().addWidget(head)
    body = QLabel("")
    body.setTextFormat(Qt.TextFormat.RichText)
    body.setWordWrap(True)
    c.layout().addWidget(body)
    c.body = body
    return c


class SceneInspector(QWidget):
    generateClip = pyqtSignal(str)
    generateImage = pyqtSignal(str)
    editRequested = pyqtSignal(str)
    menuRequested = pyqtSignal(str, QPoint)
    clipChosen = pyqtSignal(str, str)          # scene id, clip id

    def __init__(self, parent=None):
        super().__init__(parent)
        from src.ui.ui_kit import main_button
        self.scene = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.who = _card("In this scene")
        self.sound = _card("Sound")
        self.clips = _card("Clips and stills")
        self.clips.body.linkActivated.connect(self._clip_link)
        for c in (self.who, self.sound, self.clips):
            lay.addWidget(c)
        self.gen_clip = main_button("Generate video clip")
        self.gen_clip.setToolTip("Generate a video clip for this scene (as the card's Video).")
        self.gen_clip.clicked.connect(lambda: self.scene and self.generateClip.emit(self.scene.id))
        lay.addWidget(self.gen_clip)
        row = QHBoxLayout()
        self.gen_image = QPushButton("Generate image still")
        self.gen_image.clicked.connect(lambda: self.scene and self.generateImage.emit(self.scene.id))
        row.addWidget(self.gen_image)
        self.edit_btn = QPushButton("Edit scene…")
        self.edit_btn.clicked.connect(lambda: self.scene and self.editRequested.emit(self.scene.id))
        row.addWidget(self.edit_btn)
        self.more_btn = QPushButton("More ▾")
        self.more_btn.setToolTip("More: everything on the scene card's right-click menu.")
        self.more_btn.clicked.connect(self._more)
        row.addWidget(self.more_btn)
        lay.addLayout(row)
        lay.addStretch(1)
        self.show_scene(None)

    def _more(self) -> None:
        if self.scene is None:
            return
        self.menuRequested.emit(self.scene.id,
                                self.more_btn.mapToGlobal(QPoint(0, self.more_btn.height())))

    def show_scene(self, scene: Any, chapter_title: str = "", project: Any = None) -> None:
        self.scene = scene
        on = scene is not None
        for b in (self.gen_clip, self.gen_image, self.edit_btn, self.more_btn):
            b.setEnabled(on)
        soft = _c("text-soft")
        if not on:
            for c in (self.who, self.sound, self.clips):
                c.body.setText(f"<span style='color:{soft}'>Choose a scene.</span>")
            return
        chars = [html.escape(x) for x in (getattr(scene, "character_refs", None) or [])]
        places = [html.escape(x) for x in (getattr(scene, "location_refs", None) or [])]
        lines = []
        if chars:
            lines.append(f"<span style='color:{soft}'>Characters:</span> " + ", ".join(chars))
        if places:
            lines.append(f"<span style='color:{soft}'>Places:</span> " + ", ".join(places))
        if chapter_title:
            from src.models import project_kind as pk
            lines.append(f"<span style='color:{soft}'>{pk.say(project, 'Chapter')}:</span> "
                         f"{html.escape(chapter_title)}")
        self.who.body.setText("<br>".join(lines) or
                              f"<span style='color:{soft}'>No characters or places named; "
                              "add them in Edit scene….</span>")
        narr = getattr(scene, "narration", None)
        takes = getattr(scene, "voiceover_segments", None) or []
        sound = []
        if narr is not None and (narr.text or narr.audio_path):
            words = html.escape((narr.text or "")[:160])
            length = f" ({clock(narr.duration_seconds)})" if narr.duration_seconds else ""
            sound.append(f"<span style='color:{soft}'>Narration{length}:</span> “{words}”")
        if takes:
            sound.append(f"{len(takes)} voiceover take{'s' if len(takes) != 1 else ''}")
        sound.append(f"<span style='color:{soft}'>Narration and voiceover are edited in "
                     "Edit scene….</span>")
        self.sound.body.setText("<br>".join(sound))
        clips = getattr(scene, "clips", None) or []
        fav = getattr(scene, "favorite_clip_id", None)
        rows = []
        for c in clips[-8:]:
            kind = getattr(c, "clip_type", "") or "video"
            mark = "★ " if c.id == fav else ""
            length = f" · {clock(c.duration_seconds)}" if c.duration_seconds else ""
            rows.append(f"{mark}<a href='{c.id}' style='color:{_c('link-ink')}'>{kind}"
                        f"{length}</a>" + (" (placeholder)" if c.is_placeholder else ""))
        self.clips.body.setText("<br>".join(rows) if rows else
                                f"<span style='color:{soft}'>None yet.</span>")

    def _clip_link(self, clip_id: str) -> None:
        if self.scene is not None:
            self.clipChosen.emit(self.scene.id, clip_id)
