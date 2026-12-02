"""The Studio view's preview and the chosen scene's prompt (piece N.15).

* ``ScenePreview``: one line with the scene's name, its mode and its
  chapter; under it the favourite clip played in place (the app's own
  player, as the preview windows use; made only when a clip is played),
  or the favourite still, or the empty place with Generate video clip and
  Generate image still (the card's own actions). Play and pause, a
  position bar with times in the figures face, and mute. A missing file
  shows the empty place and says so; the stored path is left alone.
* ``PromptCard``: the scene's prompt, edited in place (saved as the scene
  editor saves it: ``scene.prompt`` and ``updated_at``), the description
  under it, and Edit scene….
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from PyQt6.QtCore import QTimer, QUrl, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QSizePolicy, QSlider, QStackedWidget,
    QVBoxLayout, QWidget,
)

from src.ui import theme
from src.ui.video_studio.scene_strip import IMAGE_SUFFIXES, clock, favourite, still_path, thumb


def _c(token: str) -> str:
    return theme.color(token)


class ScenePreview(QWidget):
    generateClip = pyqtSignal(str)
    generateImage = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        from src.ui import fonts
        from src.ui.ui_kit import card
        self.scene = None
        self._player = None
        self._audio = None
        self._video = None
        box = card()
        self.box = box
        lay = box.layout()
        self.head = QLabel("")
        self.head.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(self.head)
        self.stack = QStackedWidget()
        self.stack.setMinimumHeight(220)
        self.stack.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.picture.setStyleSheet(f"background: {_c('canvas')}; border-radius: 6px;")
        self.empty = QLabel()
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setWordWrap(True)
        self.empty.setTextFormat(Qt.TextFormat.RichText)
        self.empty.setStyleSheet(f"background: {_c('canvas')}; border-radius: 6px;"
                                 f" color: {_c('text-soft')};")
        self.empty.linkActivated.connect(self._on_empty_link)
        self.video_slot = QWidget()
        QVBoxLayout(self.video_slot).setContentsMargins(0, 0, 0, 0)
        for w in (self.empty, self.picture, self.video_slot):
            self.stack.addWidget(w)
        lay.addWidget(self.stack, 1)
        row = QHBoxLayout()
        self.play_btn = QPushButton("▶ Play")
        self.play_btn.setToolTip("Play or pause the scene's favourite clip here.")
        self.play_btn.clicked.connect(self.toggle)
        row.addWidget(self.play_btn)
        self.position = QSlider(Qt.Orientation.Horizontal)
        self.position.sliderMoved.connect(self._seek)
        row.addWidget(self.position, 1)
        self.times = QLabel("0:00 / 0:00")
        fonts.give(self.times, "metric", f"color: {_c('text-soft')};")
        row.addWidget(self.times)
        self.mute_btn = QPushButton("Mute")
        self.mute_btn.setCheckable(True)
        self.mute_btn.setToolTip("Mute: play without sound.")
        self.mute_btn.toggled.connect(self._mute)
        row.addWidget(self.mute_btn)
        self.controls = QWidget()
        self.controls.setLayout(row)
        row.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.controls)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(box)
        self.show_scene(None)

    # ── What it shows ─────────────────────────────────────────────────
    def show_scene(self, scene: Any, chapter_title: str = "", clip: Any = None) -> None:
        self.stop()
        self.scene = scene
        if scene is None:
            self.head.setText(f"<span style='color:{_c('text-soft')}'>No scene chosen</span>")
            self.empty.setText("Choose a scene in the strip below, or add one with +.")
            self.stack.setCurrentWidget(self.empty)
            self.controls.setVisible(False)
            return
        mode = "slides" if (getattr(scene, "mode", "") or "") in ("slideshow", "slides") else "video"
        bits = [f"<b style='color:{_c('text')}'>{_esc(scene.name or '(unnamed)')}</b>",
                f"<span style='color:{_c('text-soft')}'>· {mode}</span>"]
        if chapter_title:
            bits.append(f"<span style='color:{_c('text-soft')}'>· {_esc(chapter_title)}</span>")
        self.head.setText(" ".join(bits))
        clip = clip or favourite(scene)
        path = (clip.file_path if clip is not None else "") or ""
        if path and Path(path).exists() and not path.lower().endswith(IMAGE_SUFFIXES) \
                and not getattr(clip, "is_placeholder", False):
            self.stack.setCurrentWidget(self.video_slot)
            self.controls.setVisible(True)
            self.times.setText(f"0:00 / {clock(getattr(clip, 'duration_seconds', 0) or 0)}")
            self._clip_path = path
            return
        still = path if path.lower().endswith(IMAGE_SUFFIXES) else still_path(scene)
        pm = thumb(still, 960, 540) if still else None
        if pm is not None:
            self.picture.setPixmap(pm.scaled(self.stack.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation)
                                   if self.stack.width() > 50 else pm)
            self.stack.setCurrentWidget(self.picture)
            self.controls.setVisible(False)
            return
        missing = path and not Path(path).exists() and not getattr(clip, "is_placeholder", False)
        lead = ("Its clip's file is not where it was saved (the path is kept).<br>" if missing
                else "Nothing made for this scene yet.<br>")
        self.empty.setText(lead + f"<a href='clip' style='color:{_c('link-ink')}'>Generate video "
                           f"clip</a> · <a href='image' style='color:{_c('link-ink')}'>Generate "
                           "image still</a>")
        self.stack.setCurrentWidget(self.empty)
        self.controls.setVisible(False)

    def _on_empty_link(self, href: str) -> None:
        if self.scene is None:
            return
        (self.generateClip if href == "clip" else self.generateImage).emit(self.scene.id)

    # ── The player ────────────────────────────────────────────────────
    def _make_player(self) -> bool:
        if self._player is not None:
            return True
        try:
            from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
            from PyQt6.QtMultimediaWidgets import QVideoWidget
        except Exception as e:
            print(f"[scene preview] no player: {e}")
            return False
        self._player = QMediaPlayer(self)
        self._audio = QAudioOutput(self)
        self._player.setAudioOutput(self._audio)
        self._video = QVideoWidget()
        self.video_slot.layout().addWidget(self._video)
        self._player.setVideoOutput(self._video)
        self._player.positionChanged.connect(self._moved)
        self._player.durationChanged.connect(lambda d: self.position.setRange(0, int(d)))
        self._audio.setMuted(self.mute_btn.isChecked())
        return True

    def toggle(self) -> None:
        if self.scene is None or not getattr(self, "_clip_path", ""):
            return
        if not self._make_player():
            return
        from PyQt6.QtMultimedia import QMediaPlayer
        if self._player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self._player.pause()
            self.play_btn.setText("▶ Play")
            return
        if self._player.source().toLocalFile() != self._clip_path:
            self._player.setSource(QUrl.fromLocalFile(self._clip_path))
        self._player.play()
        self.play_btn.setText("⏸ Pause")

    def stop(self) -> None:
        if self._player is not None:
            self._player.stop()
        self.play_btn.setText("▶ Play")
        self.position.setValue(0)

    def _seek(self, ms: int) -> None:
        if self._player is not None:
            self._player.setPosition(ms)

    def _moved(self, ms: int) -> None:
        if not self.position.isSliderDown():
            self.position.setValue(int(ms))
        dur = self._player.duration() if self._player is not None else 0
        self.times.setText(f"{clock(ms / 1000)} / {clock(dur / 1000)}")

    def _mute(self, on: bool) -> None:
        if self._audio is not None:
            self._audio.setMuted(on)

    def hideEvent(self, e):                                   # noqa: N802 (Qt)
        self.stop()                          # never plays on where it cannot be seen
        super().hideEvent(e)


class PromptCard(QWidget):
    changed = pyqtSignal()
    editRequested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        from src.ui.ui_kit import card
        self.scene = None
        box = card()
        lay = box.layout()
        head = QHBoxLayout()
        title = QLabel("Prompt")
        title.setProperty("subheading", True)
        head.addWidget(title)
        head.addStretch(1)
        self.edit_link = QLabel(f"<a href='edit' style='color:{_c('link-ink')}'>Edit scene…</a>")
        self.edit_link.linkActivated.connect(
            lambda _h: self.scene is not None and self.editRequested.emit(self.scene.id))
        head.addWidget(self.edit_link)
        lay.addLayout(head)
        self.prompt = QPlainTextEdit()
        self.prompt.setPlaceholderText("What the video model is asked to make for this scene.")
        self.prompt.setMaximumHeight(96)
        self.prompt.textChanged.connect(self._typed)
        lay.addWidget(self.prompt)
        self.description = QLabel("")
        self.description.setWordWrap(True)
        self.description.setStyleSheet(f"color: {_c('text-soft')};")
        lay.addWidget(self.description)
        self._save = QTimer(self)
        self._save.setSingleShot(True)
        self._save.setInterval(600)
        self._save.timeout.connect(self._store)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(box)

    def show_scene(self, scene: Any) -> None:
        if self._save.isActive():              # typing for the last scene is kept first
            self._save.stop()
            self._store()
        self.scene = scene
        self.prompt.blockSignals(True)
        self.prompt.setPlainText((getattr(scene, "prompt", "") or "") if scene else "")
        self.prompt.blockSignals(False)
        self.prompt.setEnabled(scene is not None)
        self.description.setText((getattr(scene, "description", "") or "") if scene else "")

    def _typed(self) -> None:
        self._save.start()

    def _store(self) -> None:
        if self.scene is None:
            return
        text = self.prompt.toPlainText()
        if text != (self.scene.prompt or ""):
            self.scene.prompt = text
            try:
                self.scene.updated_at = datetime.now()
            except Exception:
                pass
            self.changed.emit()


def _esc(text: str) -> str:
    import html
    return html.escape(text or "")
