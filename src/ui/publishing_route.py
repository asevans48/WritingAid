"""The publishing route, asked once per manuscript (piece 1.1).

Shown at the top of the Publishing tab's "Publishing Actions": for the main
manuscript and each novella, how it will be published (agent submission or
self-publishing), with its length beside what is typical for its genre and
route. Length is information, never a pass or fail.

Beside the route (F.14): what the manuscript's title page calls it ("A Novel
by …"): Novel, Novella, Story, Short Story, Collection or the writer's own
word, with the usual word for its length when that differs. Kept in the same
file (``export_choices``); nothing is written until the writer changes it.
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import QStringListModel
from PyQt6.QtWidgets import (QComboBox, QCompleter, QHBoxLayout, QLabel, QLineEdit,
                             QVBoxLayout, QWidget)

from src.data import export_choices as ec
from src.data import publishing_goal as pg
from src.ui.ui_kit import ElidedLabel, PALETTE


class CallEdit(QLineEdit):
    """What the title page calls a manuscript (F.14): type a word, or click
    to pick from the list (Novel, Novella, Story, Short Story, Collection)."""

    def __init__(self, words: List[str], parent=None):
        super().__init__(parent)
        done = QCompleter(QStringListModel(words, self), self)
        done.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        self.setCompleter(done)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        try:
            self.completer().complete()
        except Exception:
            pass


INTRO = ("How will you publish each manuscript? The app tailors its checks and exports to "
         "the route.")
# F.15: the route (agent / self) is a Novel's (F.0 §3: off for every other
# kind); their length beside the target and the title-page word stay.
OTHER_INTRO = "Each manuscript's length beside your target, and what its title page calls it."


def shows_route(project: Any) -> bool:
    try:
        from src.models import project_kind as pk
        return pk.kind_of(project) == pk.NOVEL
    except Exception:
        return True


class RouteForm(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.project: Any = None
        self._combos: List[QComboBox] = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        intro = QLabel(INTRO)
        self._intro = intro
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']};")
        outer.addWidget(intro)
        # One block per manuscript: its name, route and word on a line, the
        # length note wrapping under it (F.14: boxes, so the notes wrap).
        self._grid = QVBoxLayout()
        self._calls: List[CallEdit] = []
        outer.addLayout(self._grid)

    def set_project(self, project: Any) -> None:
        self.project = project
        self.refresh()

    def showEvent(self, event):
        self.refresh()                       # new novellas, words, genre
        super().showEvent(event)

    def resizeEvent(self, event):
        """The tab's page asks only for its minimum height (``_FitLayout``),
        which would squeeze the wrapped length notes: keep the height they
        need at this width (F.14)."""
        super().resizeEvent(event)
        try:
            lay = self.layout()
            if lay is not None and lay.hasHeightForWidth():
                need = lay.heightForWidth(self.width())
                if need > 0 and need != self.minimumHeight():
                    self.setMinimumHeight(need)
        except Exception:
            pass

    def refresh(self) -> None:
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self._combos = []
        self._calls = []
        if self.project is None:
            return
        route = shows_route(self.project)
        if not route:                            # F.15: the kind's words (a Novel: as before)
            from src.models import project_kind as pk
            self._intro.setText(pk.say(self.project, OTHER_INTRO))
        elif self._intro.text() != INTRO:
            self._intro.setText(INTRO)
        try:
            rows = pg.manuscripts(self.project)
        except Exception as e:               # never break the tab
            print(f"[publishing-route] {e}")
            return
        for scope, name, _ms in rows:
            goal = pg.publishing_goal(self.project, scope)
            label = ElidedLabel(f"{name}:")
            combo = QComboBox()
            for key, text in pg.ROUTES.items():
                combo.addItem(text + (" (default)" if key == pg.DEFAULT_ROUTE else ""), key)
            combo.setCurrentIndex(max(0, combo.findData(goal.route)))
            combo.currentIndexChanged.connect(
                lambda _i, s=scope, c=combo: self._changed(s, c))
            call = self._call_combo(scope)
            from src.data import runtime         # F.3: beside the target (a Novel: as before)
            note = runtime.length_note(self.project, scope, goal)
            usual = ec.suggest(self.project, goal.words)
            if usual and usual != call.text():
                note += f" At this length it is usually called a {usual}."
            info = QLabel(note)
            info.setWordWrap(True)
            info.setStyleSheet(f"color: {PALETTE['ink_faint']};")
            block = QWidget()
            lay = QVBoxLayout(block)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(2)
            line = QHBoxLayout()
            line.addWidget(label, 1)
            line.addWidget(combo)
            combo.setVisible(route)              # kept (and stored) for a change back to Novel
            line.addLayout(self._called(call))
            lay.addLayout(line)
            lay.addWidget(info)
            self._grid.addWidget(block)
            self._combos.append(combo)
            self._calls.append(call)

    def _call_combo(self, scope: Optional[str]) -> CallEdit:
        """What the title page calls it (F.14): pick or type a word."""
        edit = CallEdit(ec.options(self.project))
        edit.setText(ec.call_for(self.project, scope))
        edit.setMinimumWidth(edit.fontMetrics().horizontalAdvance("Short Story") + 24)
        edit.setMaximumWidth(edit.fontMetrics().horizontalAdvance("Short Story") * 2)
        edit.setToolTip("What its title page calls it in Export Publisher Ready: “A Novel "
                        "by …”. Click to pick one, or type your own word.")
        edit.completer().activated.connect(
            lambda t, s=scope, c=edit: (c.setText(t), self._call_changed(s, c)))
        edit.editingFinished.connect(lambda s=scope, c=edit: self._call_changed(s, c))
        return edit

    @staticmethod
    def _called(combo: QWidget) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(4)
        row.addWidget(QLabel("called"))
        row.addWidget(combo, 1)
        return row

    def _call_changed(self, scope: Optional[str], edit: QLineEdit) -> None:
        try:
            if self.project is not None and ec.set_call(self.project, scope, edit.text()):
                self.refresh()
        except Exception as e:               # an exception escaping a slot aborts PyQt6
            print(f"[publishing-route] could not save the word: {e}")

    def _changed(self, scope: Optional[str], combo: QComboBox) -> None:
        try:
            if self.project is not None:
                pg.set_route(self.project, scope, combo.currentData())
                self.refresh()
        except Exception as e:               # an exception escaping a slot aborts PyQt6
            print(f"[publishing-route] could not save: {e}")
