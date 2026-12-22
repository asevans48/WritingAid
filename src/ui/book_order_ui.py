"""Order in the series… (piece G.16): the books in reading order.

The tree's right-click on a manuscript gains **Order in the series…**, in a
project of two or more manuscripts (after Kind ▸ and ▶ Add a video…). It opens a small box:
the project's manuscripts as a list with ticks (ticked: a book of the
series), in reading order, changed by dragging or with **Move up** /
**Move down**; **Save** (the one main button) stores it, **Cancel** changes
nothing, and **No order** (shown once an order is set) takes it away.

The list starts in the stored order; with none, in the order last used for
a compilation export (F.14), else the tree's. Every manuscript is ticked
the first time. Nothing is stored until Save (``book_order.set_order``),
and fewer than two ticked is no order. Greyed in an unsaved project, the
hover saying why. The words are the manuscript's kind's ("seasons" for a
Podcast).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QPushButton, QVBoxLayout, QWidget,
)

from src.data import book_order
from src.ui.soon import soon
from src.ui.ui_kit import PALETTE

ENTRY = "Order in the series…"
UNSAVED_TIP = "Save the project first: the order is kept in the file beside it."


def _books(project: Any, scope: Any = None, plural: bool = True) -> str:
    return book_order.word(project, scope, plural=plural)


def tip(project: Any) -> str:
    books = _books(project)
    return (f"Order in the series: put the {books} in reading order. A later one is then "
            f"read against the earlier {books} (Continuity), the Companion shows "
            f"what it carries over, and its package can recap them (Previously).")


def add_to_manuscript_menu(tree: Any, menu: Any, scope: Optional[str],
                           actions: Dict[Any, Any]) -> Optional[Any]:
    """The call line in ``ManuscriptTree._manuscript_menu``."""
    try:
        project = tree._project()
        if not book_order.offered(project):
            return None
        a = menu.addAction(ENTRY)
        a.setToolTip(tip(project))
        a.setData("own words")
        if not book_order.saved(project):
            a.setEnabled(False)
            a.setToolTip(UNSAVED_TIP)
        # Not in ``actions`` (the menu's old entries, compared one for one by
        # the tree's tests): opened once the menu has closed.
        a.triggered.connect(lambda _=False, t=tree: soon(lambda: open_box(t), t))
        return a
    except Exception as e:                       # the menu still opens
        print(f"[book order] no entry: {e}")
        return None


def start_order(project: Any) -> List[Optional[str]]:
    """The list's first order: the stored one (the others after it), else
    a compilation's, else the tree's."""
    scopes = [s or None for s, _ms in project.iter_manuscripts()]
    stored = book_order.order(project)
    if stored:
        return stored + [s for s in scopes if s not in stored]
    try:
        from src.data import export_choices as ec
        return list(ec.compilation(project, scopes)["order"])
    except Exception:
        return scopes


class BookOrderBox(QDialog):
    def __init__(self, project: Any, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.project = project
        self.cleared = False
        books = _books(project)
        self.setWindowTitle("Order in the series")
        lay = QVBoxLayout(self)
        about = QLabel(f"Put the {books} in reading order and tick the ones in the series. "
                       f"Each later one is read against the earlier {books}' facts "
                       f"(Continuity), the Companion shows what it carries over, and its package "
                       f"can recap them (Previously).")
        about.setWordWrap(True)
        about.setStyleSheet(f"color: {PALETTE['ink_soft']};")
        lay.addWidget(about)
        row = QHBoxLayout()
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.list.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setToolTip(f"Tick the {books} in the series. Drag, or use Move up and "
                             "Move down, to change the order.")
        stored = book_order.order(project)
        for s in start_order(project):
            name = project.scope_label(s)
            item = QListWidgetItem(name)
            item.setToolTip(name)
            item.setData(Qt.ItemDataRole.UserRole, s)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            on = s in stored if stored else True
            item.setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
            self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)
        row_h = max(20, self.list.sizeHintForRow(0))
        self.list.setMinimumHeight(min(6, max(2, self.list.count())) * row_h
                                   + 2 * self.list.frameWidth() + 4)
        row.addWidget(self.list, 1)
        moves = QVBoxLayout()
        self.up_btn = QPushButton("Move up")
        self.down_btn = QPushButton("Move down")
        self.up_btn.clicked.connect(lambda: self.move(-1))
        self.down_btn.clicked.connect(lambda: self.move(1))
        moves.addWidget(self.up_btn)
        moves.addWidget(self.down_btn)
        moves.addStretch(1)
        row.addLayout(moves)
        lay.addLayout(row)
        self.hint = QLabel("")
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet(f"color: {PALETTE['ink_faint']};")
        lay.addWidget(self.hint)
        buttons = QDialogButtonBox()
        self.clear_btn = None
        if stored:
            self.clear_btn = buttons.addButton("No order", QDialogButtonBox.ButtonRole.ResetRole)
            self.clear_btn.setToolTip(f"No order: the {books} are no longer read as a series "
                                      "(nothing else changes)")
            self.clear_btn.clicked.connect(self.clear)
        buttons.addButton("Cancel", QDialogButtonBox.ButtonRole.RejectRole)
        self.save_btn = buttons.addButton("Save", QDialogButtonBox.ButtonRole.AcceptRole)
        self.save_btn.setDefault(True)
        from src.ui import ui_kit
        ui_kit.make_main(self.save_btn)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        from src.ui.ui_kit import scroll_dialog
        want = self.sizeHint()
        scroll_dialog(self, max(460, want.width()), want.height() + 20)

    def move(self, step: int) -> None:
        row = self.list.currentRow()
        to = row + step
        if row < 0 or not 0 <= to < self.list.count():
            return
        item = self.list.takeItem(row)
        self.list.insertItem(to, item)
        self.list.setCurrentRow(to)

    def chosen(self) -> List[Optional[str]]:
        out = []
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                out.append(item.data(Qt.ItemDataRole.UserRole))
        return out

    def clear(self) -> None:
        self.cleared = True
        book_order.set_order(self.project, None)
        super().accept()

    def accept(self) -> None:
        if len(self.chosen()) < 2:
            self.hint.setText(f"Tick at least two {_books(self.project)} for a series, or "
                              "Cancel.")
            return
        if not book_order.set_order(self.project, self.chosen()):
            self.hint.setText("The order could not be saved (the file beside the project may "
                              "be from a newer version of the app).")
            return
        super().accept()


def said(project: Any, cleared: bool = False) -> str:
    """The status-bar line after Save."""
    books = _books(project)
    if cleared:
        return f"No series order: the {books} are read on their own again."
    names = " → ".join(project.scope_label(s) for s in book_order.order(project))
    return f"Series order saved: {names}."


def open_box(tree: Any) -> bool:
    """Open the box from the tree; True when something was stored."""
    try:
        project = tree._project()
        if project is None:
            return False
        box = BookOrderBox(project, tree)
        if box.exec() != QDialog.DialogCode.Accepted:
            return False
        try:
            tree.announce(said(project, box.cleared), undo=False)
        except Exception:
            pass
        refresh(tree)
        return True
    except Exception as e:                       # never escape a slot
        print(f"[book order] {e}")
        return False


def refresh(tree: Any) -> None:
    """The open chapter's Details shows the new order's carry-over."""
    try:
        ce = getattr(getattr(tree, "me", None), "current_chapter_editor", None)
        companion = getattr(ce, "companion", None)
        if companion is not None:
            companion.refresh_left_off()
    except Exception as e:
        print(f"[book order] {e}")
