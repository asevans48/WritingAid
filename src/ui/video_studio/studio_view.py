"""The Video Studio's two views (piece N.15): Studio, as the mock, first;
Board, today's canvas, one click away.

The writer, 2 Dec: "can we make the video studio match more closely with
the stitch docs video studio? the features are nice. we don't want to drop
features though and still want to retain the soundbyte style. I like the
compactness of the stitch version though." Answers: the short scene cards
are the style to keep; two views, the mock's first; the recommendations
for which view opens, the tools' second row and reordering.

* A **Studio | Board** switch at the start of the tool card; the choice is
  remembered (``video_studio/view``).
* **Studio**: the preview and the scene's prompt at the left, the scene
  inspector at the right (stacked under 1200 px), the strip of short
  scene cards across the foot. The tools' second row folds into
  **More ▾** (Install…, Save, Load, Arrange, Clear, Fit, Backend status…,
  Hints…); the backends line and the status stay.
* **Board**: the canvas and its side panel exactly as before, with the
  second row as before.
* One chosen scene for both: choosing in the strip chooses the card on the
  board, and a card chosen on the board is chosen in the strip.
* Everything is drawn from the project's own ``VideoStudio`` and redrawn
  whenever the board is (``refresh_all``), so a change made elsewhere
  (the board, an editor, the chat) shows here at once.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QPointF, QTimer, Qt
from PyQt6.QtWidgets import (
    QBoxLayout, QMenu, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

KEY = "video_studio/view"
STUDIO, BOARD = 0, 1


def _settings():
    from src.ui import ui_kit
    return ui_kit._settings()


def remembered() -> int:
    try:
        v = str(_settings().value(KEY, "studio")).lower()
    except Exception:
        v = "studio"
    return BOARD if v == "board" else STUDIO


def _remember(index: int) -> None:
    try:
        s = _settings()
        s.setValue(KEY, "board" if index == BOARD else "studio")
        s.sync()
    except Exception:
        pass


class StudioView(QWidget):
    """The Studio page; ``sw`` is the VideoStudioWidget."""

    def __init__(self, sw: Any, parent=None):
        super().__init__(parent)
        from src.ui.revise_look import _columns
        from src.ui.video_studio.scene_inspector import SceneInspector
        from src.ui.video_studio.scene_preview import PromptCard, ScenePreview
        from src.ui.video_studio.scene_strip import SceneStrip
        self.sw = sw
        self.chosen = ""
        self._syncing = False
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(10)
        self.preview = ScenePreview()
        self.prompt = PromptCard()
        ll.addWidget(self.preview, 1)
        ll.addWidget(self.prompt)
        self.inspector = SceneInspector()
        from PyQt6.QtWidgets import QFrame, QScrollArea
        upper = QWidget()
        top = QBoxLayout(QBoxLayout.Direction.LeftToRight, upper)
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(12)
        top.addWidget(left, 62)
        top.addWidget(self.inspector, 38, Qt.AlignmentFlag.AlignTop)
        scroll = QScrollArea()                  # 1024 × 600: the upper part scrolls,
        scroll.setWidgetResizable(True)         # the strip keeps its place
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(upper)
        outer.addWidget(scroll, 1)
        self.strip = SceneStrip()
        outer.addWidget(self.strip)
        _columns(upper, top, [62, 38])
        # What the parts ask
        c = sw._canvas
        self.strip.chosen.connect(self.choose)
        self.strip.editRequested.connect(sw._open_editor)
        self.strip.menuRequested.connect(self._menu)
        self.strip.addRequested.connect(self._add)
        self.strip.reorderRequested.connect(self._reorder)
        self.inspector.generateClip.connect(sw._generate_clip_for_scene)
        self.inspector.generateImage.connect(sw._generate_image_for_scene)
        self.inspector.editRequested.connect(sw._open_editor)
        self.inspector.menuRequested.connect(self._menu)
        self.inspector.clipChosen.connect(self._show_clip)
        self.preview.generateClip.connect(sw._generate_clip_for_scene)
        self.preview.generateImage.connect(sw._generate_image_for_scene)
        self.prompt.editRequested.connect(sw._open_editor)
        self.prompt.changed.connect(sw.contentChanged.emit)
        try:
            c.scene().selectionChanged.connect(self._from_board)
        except Exception:
            pass

    # ── Data ───────────────────────────────────────────────────────────
    def studio(self):
        return self.sw._studio()

    def _chapter_title(self, scene: Any) -> str:
        project = getattr(self.sw, "_project", None)
        cid = getattr(scene, "chapter_id", "") or ""
        ms = getattr(project, "manuscript", None)
        for ch in (getattr(ms, "chapters", None) or []):
            if getattr(ch, "id", "") == cid:
                return ch.title or ""
        return ""

    def refresh(self) -> None:
        st = self.studio()
        chapter = self.sw._active_chapter_id() if st is not None else ""   # B.2: as the list shows
        self.strip.chosen_id = self.chosen
        self.strip.refresh(st, chapter or "")
        ids = [s.id for s in self.strip.scenes] + list(getattr(self.strip, "linked", None) or {})
        if self.chosen not in ids:
            self.chosen = ids[0] if ids else ""
        self._show(self.chosen, force=True)

    def _show(self, scene_id: str, force: bool = False, clip: Any = None) -> None:
        st = self.studio()
        scene = st.get_scene(scene_id) if (st is not None and scene_id) else None
        title = self._chapter_title(scene) if scene is not None else ""
        from src.ui.video_studio import linked_cards_ui
        owner = None
        if scene is None and scene_id:                           # B.8: a linked card
            owner, scene, title = linked_cards_ui.lookup(self, scene_id)
        self.preview.show_scene(scene, title, clip)
        if force or self.prompt.scene is not scene:
            self.prompt.show_scene(scene)
        self.inspector.show_scene(scene, title, getattr(self.sw, "_project", None))
        linked_cards_ui.read_only(self, scene, owner)            # B.8: read-only, tools off
        for i in range(self.strip.row.lay.count()):
            w = self.strip.row.lay.itemAt(i).widget()
            if hasattr(w, "chosen") and hasattr(w, "scene_id"):
                w.chosen = w.scene_id == scene_id
                w.update()

    def choose(self, scene_id: str) -> None:
        self.chosen = scene_id
        self.strip.chosen_id = scene_id
        self._show(scene_id)
        if not self._syncing:
            self._syncing = True
            try:
                self.sw._canvas.select_scene(scene_id)
            finally:
                self._syncing = False

    def _from_board(self) -> None:
        """The board's selection changed: looked at once the board has
        finished (a rebuild clears every card first)."""
        if not self._syncing:
            QTimer.singleShot(0, self._from_board_now)

    def _from_board_now(self) -> None:
        try:
            from PyQt6 import sip
            if sip.isdeleted(self) or sip.isdeleted(self.sw._canvas):
                return
        except Exception:
            pass
        if self._syncing:
            return
        sid = self.sw._canvas.chosen_scene_id()
        if sid and sid != self.chosen:
            self._syncing = True
            try:
                self.strip.choose(sid)
            finally:
                self._syncing = False

    def _show_clip(self, scene_id: str, clip_id: str) -> None:
        st = self.studio()
        scene = st.get_scene(scene_id) if st is not None else None
        if scene is None:                                        # B.8: a linked card
            from src.ui.video_studio import linked_cards_ui
            scene = linked_cards_ui.lookup(self, scene_id)[1]
        clip = next((c for c in (getattr(scene, "clips", None) or []) if c.id == clip_id), None)
        self.preview.show_scene(scene, self._chapter_title(scene), clip)

    # ── Actions ────────────────────────────────────────────────────────
    def _menu(self, scene_id: str, pos) -> None:
        from src.ui.video_studio import linked_cards_ui
        if linked_cards_ui.menu(self, scene_id, pos):            # B.8: a linked card's own
            return
        menu = self.sw._canvas.card_menu(scene_id, self)
        if menu is not None:
            menu.exec(pos)

    def _add(self) -> None:
        """➕ Add, at the board's next free cell."""
        st = self.studio()
        if st is None:
            self.sw._add_scene_btn.click()
            return
        taken = {(s.grid_col, s.grid_row) for s in st.scenes}
        cols = max(1, st.grid_cols)
        i = 0
        while (i % cols, i // cols) in taken:
            i += 1
        pos = self.sw._canvas._cell_to_pixel(i % cols, i // cols)
        self.sw._add_scene_at_pos(QPointF(pos.x() + 5, pos.y() + 5))

    def ask(self, words: str) -> bool:
        from PyQt6.QtWidgets import QApplication, QMessageBox
        if QApplication.instance() is None:
            return False
        return QMessageBox.question(self, "Put the scenes in this order?", words) \
            == QMessageBox.StandardButton.Yes

    def _reorder(self, ids: List[str]) -> None:
        from src.ui.video_studio.scene_strip import branches, put_in_order
        st = self.studio()
        if st is None:
            return
        if branches(st, ids) and not self.ask(
                "On the board some of these scenes branch (a scene with two ways out or in). "
                "Putting them in this order joins them in one line and the branches go. "
                "Go on?"):
            return
        put_in_order(st, ids)
        self.sw._canvas.refresh_all()
        self.sw.contentChanged.emit()


def install(sw: Any, row1: Any, row2: Any, root: Any) -> Optional[StudioView]:
    """Add the two views to the Video Studio (one call line in
    ``VideoStudioWidget._build_ui``, after the board is built)."""
    try:
        from src.ui import ui_kit, ui_parts
        splitter = sw._splitter
        stack = QStackedWidget()
        view = StudioView(sw)
        stack.addWidget(view)
        at = root.indexOf(splitter)
        root.removeWidget(splitter)
        stack.addWidget(splitter)
        root.insertWidget(at if at >= 0 else root.count(), stack, 1)
        sw.views = stack
        sw.studio_view = view
        switch = ui_parts.segmented(["Studio", "Board"], remembered())
        switch.setToolTip("Studio: the chosen scene with its preview, and the scenes in a "
                          "strip. Board: every scene card on the canvas, with its hops.")
        row1.insertWidget(0, switch)
        sw.view_switch = switch
        # The second row, folded into More ▾ in the Studio view.
        folded = [w for w in (sw._install_help_btn, sw._save_board_btn, sw._load_board_btn)
                  if w is not None]
        plus = None
        for i in range(row2.count()):
            w = row2.itemAt(i).widget()
            if w is not None and w.inherits("QAbstractButton") and w.text().strip() == "+":
                plus = w
        if plus is not None:
            folded.append(plus)
        more = QPushButton("More ▾")
        more.setToolTip("More: Install…, Save, Load, Arrange, Clear, Fit, Backend status…, "
                        "Hints… (the Board view shows them in a row).")
        menu = QMenu(more)
        for label, fn in (("Install…", sw._install_help_btn.click),
                          ("Save", sw._save_board_btn.click),
                          ("Load", sw._load_board_btn.click), (None, None),
                          ("Arrange", sw._arrange_btn.click),
                          ("Clear", sw._clear_board_btn.click),
                          ("Fit", sw._fit_view_btn.click), (None, None),
                          ("Backend status…", lambda: _panel(sw, "Backend status")),
                          ("Hints…", lambda: _panel(sw, "Hints"))):
            if label is None:
                menu.addSeparator()
            else:
                menu.addAction(label, fn)
        more.setMenu(menu)
        row2.insertWidget(1, more)
        sw.more_btn = more

        add_btn = sw._add_scene_btn
        add_main = add_btn.styleSheet()

        def show(index: int) -> None:
            stack.setCurrentIndex(index)
            studio = index == STUDIO
            for w in folded:
                w.setVisible(not studio)
            more.setVisible(studio)
            # D.8: one coloured button. In the Studio view that is the chosen
            # scene's Generate video clip, so ➕ Add is plain there; the
            # Board keeps it coloured.
            if studio:
                ui_kit.stay_plain(add_btn)
            else:
                add_btn.setStyleSheet(add_main)
            _remember(index)
            if studio:
                view.refresh()
        switch.changed.connect(show)
        # Redrawn with the board (a change from anywhere shows here).
        canvas = sw._canvas
        original = canvas._rebuild_all

        def rebuild_too() -> None:
            original()
            from src.ui.soon import soon
            soon(lambda: stack.currentIndex() == STUDIO and view.refresh(), stack, view)
        canvas._rebuild_all = rebuild_too
        sw.contentChanged.connect(lambda: stack.currentIndex() == STUDIO and
                                  QTimer.singleShot(0, view.refresh))
        show(remembered())
        return view
    except Exception as e:                       # the Board stays as it was
        print(f"[studio view] {e}")
        return None


def _panel(sw: Any, title: str) -> None:
    try:
        from src.ui.video_studio import studio_side_panel
        studio_side_panel.show(sw, title)          # it shows itself
    except Exception as e:
        print(f"[studio view] {title}: {e}")
