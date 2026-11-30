"""The Voice row in Revise ▸ Prose Profile (piece G.13).

Shown only where there is a choice, so a Novel's Prose Profile (and any
project with one voice) is as before::

    Your voice   [Spoken · Podcast, Video series ▾]   Read for [Every speaker ▾]
                 Used for “The Fall” and “Night Shift: the series”. Read from
                 412 words said: sentences of about 9 words (…).

* **Which voice** (a list): in a project whose manuscripts are of more than
  one kind, the written, spoken and article voices it has; the open
  manuscript's is chosen first. Only which one is looked at: nothing is
  stored.
* **Read for** (a list): for scripts with two or more speakers, the spoken
  voice read from one speaker's lines only. "Every speaker" is the start;
  a choice is kept in ``<project>.kind.json`` (``format_voice``).

No button is added (two lists and a line, like the Kind and Length rows).
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from src.ai import format_voice as fv
from src.models import project_kind as pk
from src.ui.ui_kit import PALETTE

EVERYONE = "Every speaker"
SPEAKER_TIP = ("Read your spoken voice from one speaker's lines only (the host), so a "
               "guest's lines do not colour it. “Every speaker” reads every line said.")
WHICH_TIP = ("Your voice is read for each kind: the written voice from the novels, the "
             "spoken voice from what is said in the scripts, the article voice from the "
             "nonfiction. Every “in my voice” action uses the one of the part it works on.")


def _plain(text: str = "", *, soft: bool = False) -> QLabel:
    lab = QLabel(text)
    lab.setWordWrap(True)
    lab.setProperty("kind_words_skip", True)         # built with the kind's words already
    if soft:
        lab.setStyleSheet(f"color: {PALETTE['ink_soft']};")
    return lab


class VoiceRow(QWidget):
    """Which of the writer's voices is looked at, and whose lines it reads."""

    changed = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.project: Any = None
        self._filling = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        head = QLabel("Your voice")
        head.setStyleSheet("font-weight: bold;")
        lay.addWidget(head)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.which = QComboBox()
        self.which.setToolTip(WHICH_TIP)
        self.which.currentIndexChanged.connect(self._which_changed)
        row.addWidget(self.which)
        self.speaker_label = _plain("Read for")
        self.speaker_label.setWordWrap(False)
        row.addWidget(self.speaker_label)
        self.speaker = QComboBox()
        self.speaker.setToolTip(SPEAKER_TIP)
        self.speaker.currentIndexChanged.connect(self._speaker_changed)
        row.addWidget(self.speaker)
        row.addStretch(1)
        lay.addLayout(row)
        self.summary_label = _plain(soft=True)
        lay.addWidget(self.summary_label)
        self.setVisible(False)

    # ── Filling ────────────────────────────────────────────────────────

    def set_project(self, project: Any) -> None:
        self.project = project
        self._filling = True
        self.which.clear()                           # the open manuscript's voice first
        self._filling = False
        self._fill()

    def shown(self) -> bool:
        p = self.project
        return p is not None and (fv.several(p) or fv.offered(p))

    def family(self) -> str:
        data = self.which.currentData()
        if data:
            return data
        fams = list(fv.families(self.project)) if self.project is not None else []
        return fams[0] if fams else fv.WRITTEN

    def _fill(self) -> None:
        self._filling = True
        try:
            show = self.shown()
            self.setVisible(show)                    # a Novel, one voice: no row, as before
            if not show:
                return
            p = self.project
            fams = fv.families(p)
            keep = self.which.currentData()
            self.which.clear()
            for fam, scopes in fams.items():
                kinds = []
                for s in scopes:
                    k = pk.label(pk.kind_of(p, s))
                    if k not in kinds:
                        kinds.append(k)
                self.which.addItem(f"{fv.SHORT[fam]} · {', '.join(kinds)}", fam)
            start = keep if keep in fams else fv.family_at(p, pk.open_manuscript(p))
            i = self.which.findData(start)
            self.which.setCurrentIndex(max(i, 0))
            self.which.setVisible(len(fams) > 1)
            self._fill_speaker()
        finally:
            self._filling = False
        self._show_summary()

    def _fill_speaker(self) -> None:
        p = self.project
        names = fv.speakers(p) if self.family() == fv.SPOKEN else []
        offer = len(names) >= 2
        self.speaker_label.setVisible(offer)
        self.speaker.setVisible(offer)
        self.speaker.clear()
        if not offer:
            return
        self.speaker.addItem(EVERYONE, "")
        for n in names:
            self.speaker.addItem(n.title(), n)
        chosen = fv.speaker(p) or ""
        i = self.speaker.findData(chosen)
        self.speaker.setCurrentIndex(max(i, 0))

    def _show_summary(self) -> None:
        try:
            self.summary_label.setText(fv.summary(self.project, self.family()))
        except Exception as e:                       # never break the tab
            print(f"[voice row] {e}")
            self.summary_label.setText("Your voice could not be read just now.")

    def showEvent(self, event):                      # the text as it is now
        super().showEvent(event)
        try:
            if self.project is not None and not self._filling:
                self._show_summary()
        except Exception as e:
            print(f"[voice row] {e}")

    # ── Changes ────────────────────────────────────────────────────────

    def _which_changed(self, _i: int) -> None:
        if self._filling:
            return
        try:
            self._filling = True
            self._fill_speaker()
        except Exception as e:                       # never escape a slot
            print(f"[voice row] {e}")
        finally:
            self._filling = False
        self._show_summary()

    def _speaker_changed(self, _i: int) -> None:
        if self._filling or self.project is None:
            return
        try:
            if fv.set_speaker(self.project, self.speaker.currentData() or None):
                self.changed.emit()
            self._show_summary()
        except Exception as e:                       # never escape a slot
            print(f"[voice row] could not keep the speaker: {e}")
