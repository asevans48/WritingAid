"""The Length row in Revise ▸ Prose Profile (piece F.3).

Shown for every kind but Novel (a Novel's Prose Profile is as before)::

    Length   Pace 150 words a minute · Each episode 18–25 min ·
             Each season no target                                Change…
             This show: 4 episodes, 5,210 words, about 35 min (…).

**Change…** (a link) opens, in place: the speaking pace (Video series,
Podcast), the target for each chapter (video, episode, part, article) and
for each manuscript (series, season), from and to, in minutes or words,
and **Reset** (a link). A target is information beside the length (the
Write screen's bottom bar, the Critique's length columns, the Publishing
tab), never a pass or fail. Stored in ``<project>.kind.json``
(``src/data/runtime.py``); nothing is written until the writer changes
something.

G.5: for a Video series or a Podcast the panel also has the **pacing map**'s
limit (``pacing_map_ui.LimitRow``): a stretch longer than it with nothing
new is listed in the Hook & Retention report. Stored only when changed
(``"pacing_limit"`` in ``kind.json``, per kind); Reset puts it back.

No button is added (links and number boxes, like the Kind and Checks rows).
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QSpinBox, QVBoxLayout, QWidget

from src.data import runtime
from src.models import project_kind as pk
from src.ui.ui_kit import PALETTE


def _link(text: str, href: str) -> QLabel:
    lab = QLabel(f"<a href='{href}'>{text}</a>")
    lab.setTextFormat(Qt.TextFormat.RichText)
    lab.setProperty("kind_words_skip", True)
    return lab


def _plain(text: str = "", *, soft: bool = False) -> QLabel:
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setProperty("kind_words_skip", True)         # built with the kind's words already
    if soft:
        lab.setStyleSheet(f"color: {PALETTE['ink_soft']};")
    return lab


class _Number(QSpinBox):
    """A number box where 0 reads "none" (no target)."""

    def __init__(self, high: int, step: int, parent=None):
        super().__init__(parent)
        self.setRange(0, high)
        self.setSingleStep(step)
        self.setSpecialValueText("none")
        self.setGroupSeparatorShown(True)
        self.setKeyboardTracking(False)
        self.setMinimumWidth(self.fontMetrics().horizontalAdvance("100,000") + 36)


class LengthRow(QWidget):
    """Pace and length targets for a project of any kind but Novel."""

    changed = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.project: Any = None
        self._filling = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        head = QLabel("Length")
        head.setStyleSheet("font-weight: bold;")
        lay.addWidget(head)
        row = QHBoxLayout()
        self.summary_label = _plain()
        row.addWidget(self.summary_label, 1)
        self.change_link = _link("Change…", "change")
        self.change_link.setToolTip("Set the speaking pace and a target length for each "
                                    "chapter and each manuscript.")
        self.change_link.linkActivated.connect(lambda _h: self.toggle())
        row.addWidget(self.change_link, 0, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(row)
        self.project_label = _plain(soft=True)
        lay.addWidget(self.project_label)

        self.panel = QWidget()
        plain = QVBoxLayout(self.panel)
        plain.setContentsMargins(12, 0, 0, 0)
        plain.setSpacing(4)
        self.note = _plain(soft=True)
        plain.addWidget(self.note)
        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(4)
        self.pace_label = _plain("Speaking pace")
        self.pace_box = QSpinBox()
        self.pace_box.setRange(*runtime.PACE_RANGE)
        self.pace_box.setSingleStep(5)
        self.pace_box.setKeyboardTracking(False)
        self.pace_box.setSuffix(" words a minute")
        self.pace_box.setToolTip("How fast the script is read aloud. 150 is a common pace; "
                                 "a calm narrator may be nearer 130, a quick host 170.")
        self.pace_box.valueChanged.connect(self._pace_changed)
        grid.addWidget(self.pace_label, 0, 0)
        grid.addWidget(self.pace_box, 0, 1, 1, 4)
        self.rows: Dict[str, Tuple[QLabel, _Number, _Number, QLabel]] = {}
        for r, what in enumerate((runtime.CHAPTER, runtime.MANUSCRIPT), start=1):
            name = _plain()
            low, high = _Number(100_000, 1), _Number(100_000, 1)
            unit = _plain()
            for box in (low, high):
                box.valueChanged.connect(lambda _v, w=what: self._target_changed(w))
            grid.addWidget(name, r, 0)
            grid.addWidget(low, r, 1)
            grid.addWidget(_plain("to"), r, 2)
            grid.addWidget(high, r, 3)
            grid.addWidget(unit, r, 4)
            self.rows[what] = (name, low, high, unit)
        from src.ui.pacing_map_ui import LimitRow          # G.5: the pacing map's limit
        self.limit_row = LimitRow(grid, 3, _plain)
        grid.setColumnStretch(5, 1)
        plain.addLayout(grid)
        self.reset_link = _link("Reset", "reset")
        self.reset_link.setToolTip("Back to 150 words a minute and no targets (and, for a "
                                   "script, the pacing map's limit the kind starts with).")
        self.reset_link.linkActivated.connect(lambda _h: self.reset())
        plain.addWidget(self.reset_link)
        self.panel.setVisible(False)
        lay.addWidget(self.panel)
        self._fill()

    def set_project(self, project: Any) -> None:
        self.project = project
        self._fill()

    def _fill(self) -> None:
        self._filling = True
        try:
            p = self.project
            show = runtime.applies(p)
            self.setVisible(show)                    # a Novel: no Length row, as before
            if not show:
                self.panel.setVisible(False)
                return
            timed = runtime.timed(p)
            self.summary_label.setText(runtime.summary(p))
            self.project_label.setText(runtime.project_line(p))
            self.note.setText(
                ("Minutes are worked out from the spoken words at your pace: headings, "
                 "cues and speaker labels are left out. " if timed else
                 f"Reading time is worked out at {runtime.READING_PACE} words a minute. ")
                + "A target is shown beside the length; it is never a pass or a fail.")
            self.pace_label.setVisible(timed)
            self.pace_box.setVisible(timed)
            self.pace_box.setValue(runtime.pace(p) if timed else runtime.DEFAULT_PACE)
            self.limit_row.fill(p)
            unit = "min" if timed else "words"
            step = 1 if timed else 100
            for what, (name, low, high, unit_label) in self.rows.items():
                key = "chapter" if what == runtime.CHAPTER else "manuscript"
                name.setText(f"Each {pk.word(p, key)}")
                unit_label.setText(unit)
                t = runtime.target(p, what) or (None, None)
                for box, v in ((low, t[0]), (high, t[1])):
                    box.setSingleStep(step)
                    box.setValue(int(v or 0))
                    box.setToolTip(f"In {'minutes' if timed else 'words'}; none for no "
                                   "target at this end.")
        finally:
            self._filling = False

    def showEvent(self, event):                      # the project's length, as it is now
        super().showEvent(event)
        try:
            if runtime.applies(self.project):
                self.summary_label.setText(runtime.summary(self.project))
                self.project_label.setText(runtime.project_line(self.project))
        except Exception as e:
            print(f"[length row] {e}")

    def toggle(self) -> None:
        if self.isVisible() or runtime.applies(self.project):
            self.panel.setVisible(not self.panel.isVisible())

    def _done(self) -> None:
        self.summary_label.setText(runtime.summary(self.project))
        self.changed.emit()

    def _pace_changed(self, value: int) -> None:
        if self._filling or self.project is None:
            return
        try:
            if runtime.set_pace(self.project, value):
                self._done()
        except Exception as e:                       # never escape a slot
            print(f"[length row] could not save the pace: {e}")

    def _target_changed(self, what: str) -> None:
        if self._filling or self.project is None:
            return
        _name, low, high, _u = self.rows[what]
        try:
            if runtime.set_target(self.project, what, low.value() or None, high.value() or None):
                self._done()
        except Exception as e:
            print(f"[length row] could not save the target: {e}")

    def reset(self) -> None:
        if self.project is None:
            return
        try:
            runtime.reset(self.project)
            from src.data import pacing_map
            pacing_map.set_limit(self.project, None)    # G.5: the kind's own limit
        except Exception as e:
            print(f"[length row] could not reset: {e}")
        self._fill()
        self.changed.emit()
