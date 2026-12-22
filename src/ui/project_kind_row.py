"""The Kind row at the top of Revise ▸ Prose Profile ▸ Project Targets (F.1).

    Kind     [ Podcast ▾ ]   ☐ A true story
             One script per episode, timed in minutes, with speakers and cues.
    Words    Episode · Season · Main feed     Change…

* **Kind** is a list. Changing it removes nothing: a line under the row says
  so, with an **Undo** link.
* **A true story** is a tick, shown for the kinds where it is a choice
  (Novel, Video series, Podcast); Editorial series and Journalism always
  are (F.0 §9, question 2).
* **Keep this project on my own machines** (L.6), a tick: no text of this
  project goes to an online model (``own_machines``); stored in the
  project's own side file only when ticked.
* **Words** shows the words in use. **Change…** (a link) opens the list in
  place: each word's singular and plural, saved as typed, and **Reset**.

No button is added (the Prose Profile has none): the list, the tick and the
links replace nothing, because the kind is new information that has no
home today (F.0 §6). The words are written through ``project_kind``.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget,
)

from src.models import project_kind as pk
from src.ui.styles import T  # the theme's tokens (N.4)

# The words the list offers, by their Novel name (what each one stands for).
EDITABLE = (("chapter", "Chapter"), ("novella", "Novella"),
            ("main manuscript", "Main manuscript"), ("manuscript", "Manuscript (main or a novella)"),
            ("book", "Book (the whole work)"))


def _link(text: str, href: str) -> QLabel:
    lab = QLabel(f"<a href='{href}'>{text}</a>")
    lab.setTextFormat(Qt.TextFormat.RichText)
    lab.setProperty("kind_words_skip", True)
    return lab


class KindRow(QWidget):
    """Kind, the true-story tick and the words, for one project."""

    changed = pyqtSignal()           # the kind, the tick or a word changed

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.project: Any = None
        self._undo: Optional[Tuple[str, Optional[bool]]] = None
        self._filling = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        bold = "font-weight: bold;"
        head = QLabel("Kind")
        head.setStyleSheet(bold)
        lay.addWidget(head)
        row = QHBoxLayout()
        self.kind_combo = QComboBox()
        for k in pk.ORDER:
            self.kind_combo.addItem(pk.label(k), k)
        self.kind_combo.setToolTip("What this project is. It sets the words used on screen; "
                                   "nothing is removed when it changes.")
        self.kind_combo.currentIndexChanged.connect(self._kind_chosen)
        row.addWidget(self.kind_combo)
        self.true_box = QCheckBox("A true story")
        self.true_box.setToolTip("The people and events are real (memoir, documentary, "
                                 "reporting).")
        self.true_box.toggled.connect(self._true_toggled)
        row.addWidget(self.true_box)
        row.addStretch()
        lay.addLayout(row)
        self.about = QLabel()
        self.about.setWordWrap(True)
        self.about.setStyleSheet(f"color: {T['note-text']};")
        self.about.setProperty("kind_words_skip", True)
        lay.addWidget(self.about)
        from src.ui import citation_ui; citation_ui.attach_style(self)   # Z.13: a paper's style
        self.notice = QLabel()
        self.notice.setWordWrap(True)
        self.notice.setTextFormat(Qt.TextFormat.RichText)
        self.notice.setProperty("kind_words_skip", True)
        self.notice.linkActivated.connect(lambda _h: self.undo())
        self.notice.setVisible(False)
        lay.addWidget(self.notice)
        # G.1: the open manuscript has a kind of its own (its words are below).
        self.own_line = QLabel()
        self.own_line.setWordWrap(True)
        self.own_line.setProperty("kind_words_skip", True)
        self.own_line.setStyleSheet(f"color: {T['note-text']};")
        self.own_line.setVisible(False)
        lay.addWidget(self.own_line)
        # L.6: never to an online model, whatever a task is set to (a side
        # file, <project>.private.json, written only when ticked).
        from src.ai import own_machines
        self.home_box = QCheckBox(own_machines.TICK)
        self.home_box.setToolTip(own_machines.TICK + ". " + own_machines.TIP)
        self.home_box.toggled.connect(self._home_toggled)
        lay.addWidget(self.home_box)

        words_head = self.words_head = QLabel("Words")
        words_head.setStyleSheet(bold)
        lay.addWidget(words_head)
        wrow = QHBoxLayout()
        self.words_label = QLabel()
        self.words_label.setWordWrap(True)
        self.words_label.setProperty("kind_words_skip", True)
        wrow.addWidget(self.words_label, 1)
        self.change_link = _link("Change…", "change")
        self.change_link.setToolTip("Rename the words this project uses on screen.")
        self.change_link.linkActivated.connect(lambda _h: self.toggle_words())
        wrow.addWidget(self.change_link)
        lay.addLayout(wrow)

        self.words_panel = QWidget()
        grid = QGridLayout(self.words_panel)
        grid.setContentsMargins(12, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        for col, text in enumerate(("Stands for", "One", "Several")):
            lab = QLabel(text)
            lab.setStyleSheet(f"color: {T['note-text']};")
            lab.setProperty("kind_words_skip", True)
            grid.addWidget(lab, 0, col)
        self.edits: Dict[str, Tuple[QLineEdit, QLineEdit]] = {}
        for r, (key, stands) in enumerate(EDITABLE, start=1):
            lab = QLabel(stands)
            lab.setWordWrap(True)
            lab.setProperty("kind_words_skip", True)
            grid.addWidget(lab, r, 0)
            one, many = QLineEdit(), QLineEdit()
            for e, which in ((one, "one"), (many, "many")):
                e.setMinimumWidth(60)
                e.textEdited.connect(lambda _t, k=key, w=which: self._word_typed(k, w))
            grid.addWidget(one, r, 1)
            grid.addWidget(many, r, 2)
            self.edits[key] = (one, many)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(2, 1)
        self.reset_link = _link("Reset", "reset")
        self.reset_link.setToolTip("Every word back to this kind's own.")
        self.reset_link.linkActivated.connect(lambda _h: self.reset())
        grid.addWidget(self.reset_link, len(EDITABLE) + 1, 0)
        self.words_panel.setVisible(False)
        lay.addWidget(self.words_panel)
        self._fill()

    # ── showing ──

    def set_project(self, project: Any) -> None:
        self.project = project
        self._undo = None
        self.notice.setVisible(False)
        self._fill()

    def _fill(self) -> None:
        self._filling = True
        try:
            with pk.as_manuscript(self.project, pk.PROJECT):   # G.1: the row is the project's
                self._fill_project()
            self._fill_words()                   # the open manuscript's words
            from src.ui import citation_ui; citation_ui.load_style(self)   # Z.13
        finally:
            self._filling = False

    def _fill_project(self) -> None:
        p = self.project
        kind = pk.kind_of(p) if p is not None else pk.NOVEL
        self.kind_combo.setCurrentIndex(max(0, self.kind_combo.findData(kind)))
        self.kind_combo.setEnabled(p is not None)
        self.true_box.setVisible(pk.offers_true_story(kind))
        self.true_box.setChecked(bool(p is not None and pk.true_story(p)))
        self.true_box.setEnabled(p is not None)
        from src.ai import own_machines
        self.home_box.setChecked(bool(p is not None and own_machines.kept(p)))
        self.home_box.setEnabled(p is not None)
        text = pk.about(kind)
        stored = pk.stored_kind(p) if p is not None else None
        if stored and stored not in pk.KINDS:        # from a newer app: kept as it is
            text += f" (This project was given the kind “{stored}” by a newer version; " \
                    "it is shown as a Novel here and kept.)"
        self.about.setText(text)

    def _fill_words(self) -> None:
        p = self.project
        kind = pk.kind_of(p) if p is not None else pk.NOVEL
        apart = pk.apart(p)
        self.own_line.setText(self.own_text(p) if apart else "")
        self.own_line.setVisible(bool(apart))
        self.words_head.setText(f"Words ({pk.label(apart)})" if apart else "Words")
        self.words_label.setText(pk.words_line(p) if p is not None
                                 else pk.words_line(None))
        self.change_link.setVisible(p is not None)
        for key, (one, many) in self.edits.items():
            w1, w2 = pk.words_for(p, key) if p is not None else pk.default_words(kind, key)
            d1, d2 = pk.default_words(kind, key)
            one.setText(w1)
            many.setText(w2)
            one.setPlaceholderText(d1)
            many.setPlaceholderText(d2)

    @staticmethod
    def own_text(p: Any) -> str:
        """The line under the Kind when the open manuscript has a kind of its own."""
        scope = pk.open_manuscript(p)
        try:
            name = p.scope_label(scope)
        except Exception:
            name = ""
        label = pk.label(pk.kind_of(p))
        art = "" if label == "Journalism" else ("an " if label[0] in "AEIOU" else "a ")
        text = (f"“{name}”, open in Write, is {art}{label}: a kind of its own. The Kind above "
                "is the project's, for every manuscript without one. Right-click it in the "
                "manuscript tree ▸ Kind to change it. The words below are its kind's.")
        with pk.as_manuscript(p, pk.PROJECT):    # in the project's words
            return pk.say(p, text)

    def toggle_words(self) -> None:
        self.words_panel.setVisible(not self.words_panel.isVisible())

    # ── changing ──

    def _kind_chosen(self, _i: int) -> None:
        if self._filling or self.project is None:
            return
        new = self.kind_combo.currentData()
        old = pk.kind_of(self.project, pk.PROJECT)
        if new == old:
            return
        self.set_kind(new, undo_to=old)

    def set_kind(self, kind: str, undo_to: Optional[str] = None) -> None:
        """The project's kind (G.1: a manuscript with its own keeps it)."""
        self._move_checks(pk.kind_of(self.project, pk.PROJECT), kind)
        pk.set_kind(self.project, kind)
        self._fill()
        if undo_to is not None:
            self._undo = (undo_to, None)
            from src.data import script_marks       # F.4: cues stay in the text
            note = script_marks.change_note(self.project, undo_to, kind)
            self.notice.setText(f"Kind changed to {pk.label(kind)}. Nothing is removed. "
                                + (note + " " if note else "") + "<a href='undo'>Undo</a>")
            self.notice.setVisible(True)
        self.changed.emit()

    def undo(self) -> None:
        if self._undo is None or self.project is None:
            return
        kind, _ = self._undo
        self._undo = None
        self._move_checks(pk.kind_of(self.project, pk.PROJECT), kind)
        pk.set_kind(self.project, kind)
        self.notice.setVisible(False)
        self._fill()
        self.changed.emit()

    def _move_checks(self, old: str, new: str) -> None:
        """F.2: switches still at the old kind's start move to the new kind's;
        the ones the writer set stay (F.0 §5)."""
        try:
            from src.data import kind_checks
            with pk.as_manuscript(self.project, pk.PROJECT):   # G.1: the project's switches
                kind_checks.kind_moved(self.project, old, new)
        except Exception as e:                      # a switch never blocks a kind change
            print(f"[kind] check switches not moved: {e}")

    def _true_toggled(self, on: bool) -> None:
        if self._filling or self.project is None:
            return
        pk.set_true_story(self.project, on)
        self.changed.emit()

    def _home_toggled(self, on: bool) -> None:
        if self._filling or self.project is None:
            return
        from src.ai import own_machines
        if not own_machines.set_kept(self.project, on):
            self._filling = True
            try:
                self.home_box.setChecked(own_machines.kept(self.project))
            finally:
                self._filling = False

    def _word_typed(self, key: str, which: str = "one") -> None:
        if self._filling or self.project is None:
            return
        one, many = self.edits[key]
        if which == "one":                       # the plural follows, unless typed by hand
            prev, prev_many = pk.words_for(self.project, key)
            if (not many.text() or prev_many in (prev, prev + "s")) and one.text().strip():
                w = one.text().strip()
                many.setText(w if w.endswith("s") else w + "s")
        pk.set_word(self.project, key, one.text(), many.text())
        self.words_label.setText(pk.words_line(self.project))
        self.changed.emit()

    def reset(self) -> None:
        if self.project is None:
            return
        pk.reset_words(self.project)
        self._fill()
        self.changed.emit()
