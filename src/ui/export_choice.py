"""What to export, and what to call it (piece F.14).

In a project with novellas, the Export menu's whole-book exports (Kindle,
Barnes & Noble, Publisher Ready, Word Document, and the toolbar's Export)
open this box first, and File ▸ Export Chapter / Book shows the same choice
inside its own box:

    ┌ Export ───────────────────────────────────────────┐
    │ Export  (•) The open manuscript   Night Shift      │
    │         ( ) Another on its own    [ The Fall  ▾ ]  │
    │         ( ) The whole project, as a compilation    │
    │             [x] Night Shift          [ Move up  ]  │
    │             [x] The Fall             [ Move down]  │
    │             Title [ Night Shift ]                  │
    │ Call it [ Novel ▾ ]   (its title page: "A Novel by …") │
    │         23,400 words: usually called a Novella.    │
    │                               [ Cancel ] [ Export… ] │
    └───────────────────────────────────────────────────┘

The open manuscript is chosen at the start, so Export… goes on exactly as
before. A project without novellas sees no box: the export is as it was
(what its title page says is set in the Publishing tab, beside the route).
The words follow the project's kind (``say``): a Podcast's box offers
"The open season" and "Season", "Show", "Collection".

Nothing is stored until the export goes ahead, and then only what differs
from today's defaults (``export_choices``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QRadioButton,
    QVBoxLayout, QWidget,
)

from src.data import export_choices as ec
from src.ui.ui_kit import ElidedLabel, PALETTE

OPEN, ONE, ALL = "open", "one", "all"
PART = "part"                            # F.12: the open part on its own (the Article)


def _say(project: Any, text: str) -> str:
    from src.models.project_kind import say
    return say(project, text)


@dataclass
class Choice:
    """What the export writes: ``manuscript`` (a real manuscript, or a
    ``Compilation``), the word on its title page, its default file name."""
    manuscript: Any
    call: str
    title: str
    scope: Optional[str] = None
    compiled: bool = False
    chapter: Any = None                  # F.12: one part on its own (the Article)


def has_novellas(project: Any) -> bool:
    return bool(getattr(project, "subprojects", None))


def has_content(project: Any) -> bool:
    """Something to export: the open manuscript's chapters (as before), or,
    with novellas, any manuscript's."""
    if project is None:
        return False
    if not has_novellas(project):
        return bool(project.manuscript.chapters)
    return any(ms.chapters for _s, ms in project.iter_manuscripts())


def open_choice(project: Any) -> Choice:
    """The export as it was before F.14: the open manuscript, its word."""
    ms = project.manuscript
    scope = getattr(project, "active_subproject_id", None)
    return Choice(ms, ec.call_for(project, scope), ms.title, scope)


def chapter_count(chapters: List[Any]) -> int:
    from src.export.compilation import is_part
    return sum(1 for c in chapters if not is_part(c))


class ExportChoice(QWidget):
    """The choice itself: used by ``ExportChoiceBox`` and by File ▸ Export
    Chapter / Book's box."""

    def __init__(self, project: Any, parent: Optional[QWidget] = None, *,
                 show_call: bool = True, part: Any = False):
        super().__init__(parent)
        self.project = project
        self._show_call = show_call
        # F.12: ``part`` (the open chapter, or None when none is open) adds
        # "The open part" first; the Article never asks what to call it.
        self._offer_part = part is not False
        self._part = part if self._offer_part else None
        self._never_call = self._offer_part
        self._open_scope = getattr(project, "active_subproject_id", None)
        self._scopes = [s for s, _ms in project.iter_manuscripts()]
        self._calls = {s: ec.call_for(project, s) for s in self._scopes}
        saved = ec.compilation(project, self._scopes)
        self._comp_call = saved["call"]
        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)

        self._group = QButtonGroup(self)
        what = QVBoxLayout()
        self.part_radio = None
        if self._offer_part:
            self.part_radio = QRadioButton(_say(project, "The open chapter"))
            row = QHBoxLayout()
            row.addWidget(self.part_radio)
            pname = ElidedLabel(self._part_title() if self._part is not None
                                else _say(project, "(no chapter open)"))
            pname.setStyleSheet(f"color: {PALETTE['ink_soft']};")
            row.addWidget(pname, 1)
            what.addLayout(row)
            self.part_radio.setEnabled(self._part is not None)
        self.open_radio = QRadioButton(_say(project, "The open manuscript"))
        row = QHBoxLayout()
        row.addWidget(self.open_radio)
        name = ElidedLabel(project.scope_label(self._open_scope))
        name.setStyleSheet(f"color: {PALETTE['ink_soft']};")
        row.addWidget(name, 1)
        what.addLayout(row)
        self.one_radio = QRadioButton("Another on its own")
        self.one_combo = QComboBox()
        self.one_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.one_combo.setMinimumContentsLength(10)
        for s in self._scopes:
            if s != self._open_scope:
                self.one_combo.addItem(project.scope_label(s), s)
        row = QHBoxLayout()
        row.addWidget(self.one_radio)
        row.addWidget(self.one_combo, 1)
        what.addLayout(row)
        self.all_radio = QRadioButton("The whole project, as a compilation")
        what.addWidget(self.all_radio)
        for r in (self.open_radio, self.one_radio, self.all_radio):
            self._group.addButton(r)
        self.open_radio.setChecked(True)
        if self._offer_part:
            self._group.addButton(self.part_radio)
            if self._part is not None:
                self.part_radio.setChecked(True)
            if not has_novellas(project):         # one series: no other, no compilation
                self.one_radio.setVisible(False)
                self.one_combo.setVisible(False)
                self.all_radio.setVisible(False)

        # The compilation: which manuscripts, in what order, and its title.
        self.comp = QWidget()
        cl = QVBoxLayout(self.comp)
        cl.setContentsMargins(20, 0, 0, 0)
        lr = QHBoxLayout()
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.list.setToolTip(_say(project, "Tick the manuscripts to include. Drag, or use "
                                           "Move up and Move down, to change the order."))
        ticked = set(saved["ticked"])
        for s in saved["order"]:
            item = QListWidgetItem(project.scope_label(s))
            item.setData(Qt.ItemDataRole.UserRole, s)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if s in ticked else Qt.CheckState.Unchecked)
            self.list.addItem(item)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        row_h = max(20, self.list.sizeHintForRow(0))
        rows = min(4, max(2, self.list.count()))
        self.list.setFixedHeight(rows * row_h + 2 * self.list.frameWidth() + 4)
        lr.addWidget(self.list, 1)
        moves = QVBoxLayout()
        self.up_btn = QPushButton("Move up")
        self.down_btn = QPushButton("Move down")
        self.up_btn.clicked.connect(lambda: self._move(-1))
        self.down_btn.clicked.connect(lambda: self._move(1))
        moves.addWidget(self.up_btn)
        moves.addWidget(self.down_btn)
        moves.addStretch(1)
        lr.addLayout(moves)
        cl.addLayout(lr)
        tr = QHBoxLayout()
        tr.addWidget(QLabel("Title"))
        self.title_edit = QLineEdit(saved["title"])
        tr.addWidget(self.title_edit, 1)
        cl.addLayout(tr)
        what.addWidget(self.comp)
        form.addRow("Export", what)

        self.call_combo = QComboBox()
        self.call_combo.setEditable(True)
        self.call_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.call_combo.addItems(ec.options(project))
        self.call_combo.setToolTip("What the title page calls it: “A Novel by …”. Pick one or "
                                   "type your own word. Remembered for each manuscript.")
        self.hint = QLabel("")
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet(f"color: {PALETTE['ink_faint']};")
        form.addRow("Call it", self.call_combo)
        form.addRow("", self.hint)
        self._call_label = form.labelForField(self.call_combo)

        self._showing: Any = None
        self.call_combo.currentTextChanged.connect(self._call_typed)
        self.one_combo.currentIndexChanged.connect(lambda _i: self._update())
        self.list.itemChanged.connect(lambda _i: self._update())
        self.list.currentRowChanged.connect(lambda _r: self._update())
        from src.ui.kept import kept
        self.list.model().rowsMoved.connect(kept(self, lambda *_a: self._update()))
        self._group.buttonToggled.connect(lambda *_a: self._update())
        self.list.setCurrentRow(0)
        if not self.one_combo.count():
            self.one_radio.setEnabled(False)
        self._update()

    # ── what is chosen ─────────────────────────────────────────────────

    def what(self) -> str:
        if self._offer_part and self.part_radio.isChecked() and self._part is not None:
            return PART
        if self.all_radio.isChecked():
            return ALL
        if self.one_radio.isChecked() and self.one_combo.count():
            return ONE
        return OPEN

    def scope(self) -> Optional[str]:
        """The one manuscript chosen (OPEN or ONE)."""
        return self.one_combo.currentData() if self.what() == ONE else self._open_scope

    def order(self) -> List[Optional[str]]:
        return [self.list.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(self.list.count())]

    def ticked(self) -> List[Optional[str]]:
        return [self.list.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(self.list.count())
                if self.list.item(i).checkState() == Qt.CheckState.Checked]

    def call(self) -> str:
        return self.call_combo.currentText().strip()

    def _part_title(self) -> str:
        from src.ai.media_package import chapter_title
        ms = self.project.get_manuscript_for(self._open_scope)
        number = next((i for i, c in enumerate(getattr(ms, "chapters", None) or [], 1)
                       if c.id == getattr(self._part, "id", None)), 1)
        return chapter_title(self.project, self._part, number)

    def words(self) -> int:
        from src.export.compilation import words_in
        if self.what() == PART:
            return words_in([self._part])
        scopes = self.ticked() if self.what() == ALL else [self.scope()]
        return sum(words_in(list(self.project.get_manuscript_for(s).chapters or []))
                   for s in scopes if self.project.get_manuscript_for(s) is not None)

    def empty(self) -> bool:
        """Nothing to export in what is chosen."""
        if self.what() == PART:
            return False
        scopes = self.ticked() if self.what() == ALL else [self.scope()]
        return not any(getattr(self.project.get_manuscript_for(s), "chapters", None)
                       for s in scopes)

    def choice(self) -> Choice:
        """What the export writes (nothing stored: see ``remember``)."""
        p = self.project
        if self.what() == PART:                   # F.12: the open part, in its manuscript
            ms = p.manuscript
            return Choice(ms, "", self._part_title(), self._open_scope, chapter=self._part)
        if self.what() == ALL:
            from src.export.compilation import build
            title = self.title_edit.text().strip() or getattr(p, "name", "") or "Untitled"
            comp = build(p, self.ticked(), title, self.call() or self._comp_call, self._calls)
            return Choice(comp, comp.call, comp.title, None, True)
        scope = self.scope()
        if scope == self._open_scope:
            ms = p.manuscript
        else:
            ms = p.get_manuscript_for(scope)
        return Choice(ms, self._calls.get(scope) or ec.call_for(p, scope), ms.title, scope)

    def remember(self) -> None:
        """Keep what the writer chose, for next time (only what differs)."""
        try:
            for s, call in self._calls.items():
                ec.set_call(self.project, s, call)
            if self.what() == ALL:
                ec.remember_compilation(self.project, self.order(), self.ticked(),
                                        self.title_edit.text(), self.call() or self._comp_call)
        except Exception as e:                    # never block the export
            print(f"[export] choice not remembered: {e}")

    # ── keeping the screen in step ─────────────────────────────────────

    def _move(self, step: int) -> None:
        row = self.list.currentRow()
        to = row + step
        if row < 0 or not 0 <= to < self.list.count():
            return
        item = self.list.takeItem(row)
        self.list.insertItem(to, item)
        self.list.setCurrentRow(to)
        self._update()

    def _call_typed(self, text: str) -> None:
        if self._showing is None:                 # set by _update, not typed
            return
        text = (text or "").strip()
        if self._showing == ALL:
            self._comp_call = text
        else:
            self._calls[self._showing[1]] = text
        self._hint()

    def _update(self) -> None:
        what = self.what()
        self.comp.setVisible(what == ALL)
        self.one_combo.setEnabled(what == ONE)
        current = self._comp_call if what == ALL else self._calls.get(self.scope(), "")
        self._showing = None                      # no write-back while it is set
        self.call_combo.setCurrentText(current)
        self._showing = ALL if what == ALL else ("one", self.scope())
        asks = (self._show_call or what == ALL) and not self._never_call
        self.call_combo.setVisible(asks)
        if self._call_label is not None:
            self._call_label.setVisible(asks)
        has = bool(self.list.currentRow() >= 0)
        self.up_btn.setEnabled(has)
        self.down_btn.setEnabled(has)
        self._hint()

    def _hint(self) -> None:
        words = self.words()
        if not words:
            self.hint.setText(_say(self.project, "No chapters to export.")
                              if self.empty() else "")
            return
        line = f"{words:,} words."
        if (self._show_call or self.what() == ALL) and not self._never_call:
            line += f" The title page says “{ec.byline(self.call(), '…')}”."
        suggestion = ec.suggest(self.project, words)
        if suggestion and suggestion != self.call() and self.what() != ALL and self._show_call \
                and not self._never_call:
            line += f" At this length it is usually called a {suggestion}."
        self.hint.setText(line)


class ExportChoiceBox(QDialog):
    """The box the Export menu opens first in a project with novellas."""

    def __init__(self, project: Any, fmt_label: str = "", parent: Optional[QWidget] = None,
                 *, show_call: bool = True, part: Any = False):
        super().__init__(parent)
        self.setWindowTitle(f"Export — {fmt_label}" if fmt_label else "Export")
        lay = QVBoxLayout(self)
        self.choice_widget = ExportChoice(project, self, show_call=show_call, part=part)
        lay.addWidget(self.choice_widget)
        lay.addStretch(1)
        buttons = QDialogButtonBox()
        buttons.addButton("Cancel", QDialogButtonBox.ButtonRole.RejectRole)
        self.export_btn = buttons.addButton("Export…", QDialogButtonBox.ButtonRole.AcceptRole)
        self.export_btn.setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        # Sized for the compilation (the tallest choice), so choosing it does
        # not leave the box scrolling; on a small screen it scrolls.
        self.choice_widget.comp.setVisible(has_novellas(project))
        self.choice_widget.call_combo.setVisible(not self.choice_widget._never_call)
        want = self.sizeHint()
        self.choice_widget._update()
        from src.ui.ui_kit import scroll_dialog
        scroll_dialog(self, max(440, want.width()), want.height() + 30)

    def accept(self) -> None:
        if self.choice_widget.empty():
            self.choice_widget.hint.setText(_say(self.choice_widget.project,
                                                 "No chapters to export. Choose another "
                                                 "manuscript, or tick one with chapters."))
            return
        self.choice_widget.remember()
        super().accept()


FORMAT_LABELS = {"kindle": "Kindle", "barnes_noble": "Barnes & Noble",
                 "publisher": "Publisher Ready", "docx": "Word Document",
                 "script": "Script", "transcript": "Transcript",          # F.11
                 "article": "Article",                                    # F.12
                 "paper": "Paper"}                                        # Z.14


def choose(parent: Any, project: Any, format_type: str = "") -> Optional[Choice]:
    """What the Export menu's whole-book export writes: the open manuscript
    (no box) in a project without novellas; else what the writer picks in
    the box (None when cancelled). Only Publisher Ready's title page says
    what the manuscript is called, so the word is asked for there and for a
    compilation."""
    if not has_novellas(project):
        return open_choice(project)
    box = ExportChoiceBox(project, FORMAT_LABELS.get(format_type, ""), parent,
                          show_call=format_type == "publisher")
    if not box.exec():
        return None
    return box.choice_widget.choice()
