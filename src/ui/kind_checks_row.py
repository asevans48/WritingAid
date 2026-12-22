"""The Checks row under the Kind row in Revise ▸ Prose Profile (piece F.2).

    Checks   18 of 32 on, as Journalism starts                 Change…

**Change…** (a link) opens, in place, one tick box per readiness check,
grouped by stage (Structure, Scene, Line, Copyedit), with **Reset** (a
link: back to the kind's own starting switches). A tick box's tooltip says
what the check does, and whether this kind starts with it off.

A ticked check runs in the Critique, the next fixes and the final sweep;
an unticked one is not run, and its stored results are kept. The switches
are stored per project (``src/data/kind_checks.py``); nothing is written
until the writer changes one. The ✓ Checks ▾ menu keeps its own switches
for the editor's highlights, as before.

No button is added (links and tick boxes, like the Kind row's words).
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.data import kind_checks
from src.models import project_kind as pk
from src.ui.styles import T  # the theme's tokens (N.4)


def _link(text: str, href: str) -> QLabel:
    lab = QLabel(f"<a href='{href}'>{text}</a>")
    lab.setTextFormat(Qt.TextFormat.RichText)
    lab.setProperty("kind_words_skip", True)
    return lab


def summary(project: Any) -> str:
    """"18 of 32 on, as Journalism starts" (or ", set by you")."""
    from src.ai import readiness as rd
    total = len(rd.checks_for())
    off = kind_checks.readiness_off(project) & {s.name for s in rd.checks_for()}
    on = total - len(off)
    label = pk.label(pk.kind_of(project))
    art = "" if pk.kind_of(project) in ("journalism", "academic") \
        else ("an " if label[0] in "AEIOU" else "a ")          # Z.11: "as Academic writing starts"
    how = ("set by you" if kind_checks.stored_off(project) is not None
           else f"as {art}{label} starts")
    return f"{on} of {total} on, {how}"


class ChecksRow(QWidget):
    """Which readiness checks the project runs."""

    changed = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.project: Any = None
        self._filling = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        head = QLabel("Checks")
        head.setStyleSheet("font-weight: bold;")
        lay.addWidget(head)
        row = QHBoxLayout()
        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        self.summary_label.setProperty("kind_words_skip", True)
        row.addWidget(self.summary_label, 1)
        self.change_link = _link("Change…", "change")
        self.change_link.setToolTip("Choose which checks the Critique and the next fixes "
                                    "use in this project.")
        self.change_link.linkActivated.connect(lambda _h: self.toggle())
        row.addWidget(self.change_link)
        lay.addLayout(row)

        self.panel = QWidget()
        plain = QVBoxLayout(self.panel)
        plain.setContentsMargins(12, 0, 0, 0)
        plain.setSpacing(2)
        note = QLabel("A ticked check runs in the Critique and the next fixes. Unticking "
                      "one keeps its results; tick it again to see them.")
        note.setWordWrap(True)
        note.setStyleSheet(f"color: {T['note-text']};")
        note.setProperty("kind_words_skip", True)
        plain.addWidget(note)
        from src.ai import readiness as rd
        self.boxes: Dict[str, QCheckBox] = {}
        self.figures: Dict[str, QLabel] = {}
        stage = None
        for spec in rd.checks_for():
            if spec.stage != stage:
                stage = spec.stage
                lab = QLabel(rd.STAGE_LABELS.get(stage, stage.title()))
                lab.setStyleSheet(f"color: {T['note-text']}; font-weight: bold; padding-top: 4px;")
                lab.setProperty("kind_words_skip", True)
                plain.addWidget(lab)
            box = QCheckBox(spec.label)
            box.setProperty("check_name", spec.name)
            box.toggled.connect(lambda on, n=spec.name: self._toggled(n, on))
            plain.addWidget(box)
            self.boxes[spec.name] = box
            self.figures[spec.name] = self._figure(plain)        # M.2: its figure
        self.others_head = QLabel("Also scored from your answers")      # M.2
        from src.ui.ui_kit import PALETTE
        self.others_head.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-weight: bold; "
                                       "padding-top: 4px;")
        self.others_head.setProperty("kind_words_skip", True)
        plain.addWidget(self.others_head)
        self.others = self._figure(plain)
        self.others.setTextFormat(Qt.TextFormat.RichText)
        self.reset_link = _link("Reset", "reset")
        self.reset_link.setToolTip("Every check back to how this kind starts.")
        self.reset_link.linkActivated.connect(lambda _h: self.reset())
        plain.addWidget(self.reset_link)
        self.panel.setVisible(False)
        lay.addWidget(self.panel)
        from src.ui import house_style_ui; house_style_ui.attach(self)   # Z.10
        self._fill()

    @staticmethod
    def _figure(lay: QVBoxLayout) -> QLabel:
        """A small line under a tick box: how often the check was right
        (M.2); hidden until it has an answer."""
        from src.ui.ui_kit import PALETTE
        lab = QLabel("")
        lab.setWordWrap(True)
        lab.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 11px; margin-left: 22px;")
        lab.setProperty("kind_words_skip", True)
        lab.setVisible(False)
        lay.addWidget(lab)
        return lab

    def set_project(self, project: Any) -> None:
        self.project = project
        self._fill()

    def _fill(self) -> None:
        from src.ai import readiness as rd
        self._filling = True
        try:
            p = self.project
            self.change_link.setVisible(p is not None)
            if p is None:
                self.summary_label.setText("")
                self.panel.setVisible(False)
                from src.ui import answer_scores_ui
                answer_scores_ui.fill_figures(self)
                return
            self.summary_label.setText(summary(p))
            off = kind_checks.readiness_off(p)
            starts = kind_checks.starting_off(p)
            kind = pk.label(pk.kind_of(p))
            for name, box in self.boxes.items():
                spec = rd.REGISTRY.get(name)
                tip = spec.description if spec is not None else ""
                if name in starts:
                    tip = (tip + "\n\n" if tip else "") + f"{kind} starts with this off."
                box.setToolTip(tip)
                box.setChecked(name not in off)
            from src.ui import answer_scores_ui
            answer_scores_ui.fill_figures(self)                      # M.2
        finally:
            self._filling = False
            from src.ui import house_style_ui; house_style_ui.load(self)  # Z.10: a kind change too

    def toggle(self) -> None:
        self.panel.setVisible(not self.panel.isVisible())

    def _toggled(self, name: str, on: bool) -> None:
        if self._filling or self.project is None:
            return
        kind_checks.set_on(self.project, name, on)
        self.summary_label.setText(summary(self.project))
        self.changed.emit()

    def reset(self) -> None:
        if self.project is None:
            return
        kind_checks.reset(self.project)
        self._fill()
        self.changed.emit()
