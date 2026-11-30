"""The two-column script on the Write screen (piece G.3).

For a **Video series** script, the 🎬 Cue or speaker menu (the Insert tab's
📝 arrow, right-click ▸ More, Ctrl+Shift+K) has **Two columns…** under
Cue list: a read-only window beside Write with what is said on the left
and what is shown on the right, each cue beside the words it sits in or
before, and the running time down the side (F.3). A click on a row goes to
that place in the script. **Copy** puts the columns on the clipboard (tab
separated); **Export…** writes Word or HTML (a two-column table).

The window reads the script as it is and follows it as it is typed; it
never changes it. A Novel never sees the entry.
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QTextCursor
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
    QMenu, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from src.data import script_columns as sc
from src.data import script_marks as sm

ENTRY = "Two columns…"
TIP = ("Two columns…: the script as said (left) beside what is shown (right), with the "
       "time down the side. Read only: a click goes to that place in the script.")


def offered(project: Any) -> bool:
    """The entry is for a Video series script."""
    from src.models import project_kind as pk
    return sm.applies(project) and pk.kind_of(project) == sc.VIDEO


def add_to_menu(ce: Any, menu: QMenu) -> Optional[Any]:
    """**Two columns…** in the 🎬 Cue or speaker menu (``script_marks_ui.fill``)."""
    if not offered(getattr(ce, "project", None)):
        return None
    act = menu.addAction(ENTRY)
    act.setToolTip(TIP)
    act.triggered.connect(lambda _=False: _safe(show, ce))
    return act


def _safe(fn, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[two columns] {e}")
        return None


def _alive(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is not None and not sip.isdeleted(obj)
    except Exception:
        return obj is not None


def show(ce: Any) -> "TwoColumnsWindow":
    """Open (or bring forward) the window for the chapter editor ``ce``."""
    old = getattr(ce, "_two_columns", None)
    if _alive(old):
        old.refresh()
        old.show()
        old.raise_()
        old.activateWindow()
        return old
    dlg = TwoColumnsWindow(ce)
    ce._two_columns = dlg                         # kept alive while it is open
    dlg.show()
    return dlg


class TwoColumnsWindow(QDialog):
    """Said · Shown, with the time down the side (read only)."""

    def __init__(self, ce: Any):
        parent = ce.window() if _alive(ce) else None
        super().__init__(parent)
        self.ce = ce
        self.project = getattr(ce, "project", None)
        self.rows: List[sc.Row] = []
        self._text = ""
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowFlag(Qt.WindowType.Tool, False)
        from src.ui import ui_kit
        lay = QVBoxLayout(self)
        lay.setContentsMargins(*(ui_kit.DIALOG_MARGIN,) * 4)
        lay.setSpacing(ui_kit.GAP)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet(ui_kit.text_style("ink_soft"))
        lay.addWidget(self.status)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Time", "Said", "Shown"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setWordWrap(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        head = self.table.horizontalHeader()
        head.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        head.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        head.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents)
        self.table.setToolTip("Click a row to go to that place in the script.")
        self.table.cellClicked.connect(lambda row, _col: _safe(self.go_to, row))
        lay.addWidget(self.table, 1)
        buttons = QHBoxLayout()
        buttons.setSpacing(ui_kit.GAP)
        self.copy_btn = ui_kit.plain(QPushButton("Copy"))
        self.copy_btn.setToolTip("Copy: the columns on the clipboard (time, said, shown; "
                                 "tab-separated, to paste into a spreadsheet or document).")
        self.copy_btn.clicked.connect(lambda: _safe(self.copy))
        self.export_btn = ui_kit.main_button("Export…")
        self.export_btn.setToolTip("Export…: the two columns as a table in Word or a web "
                                   "page (HTML).")
        self.export_btn.clicked.connect(lambda: _safe(self.export))
        self.close_btn = ui_kit.plain(QPushButton("Close"))
        self.close_btn.clicked.connect(self.close)
        buttons.addWidget(self.copy_btn)
        buttons.addWidget(self.export_btn)
        buttons.addStretch(1)
        buttons.addWidget(self.close_btn)
        lay.addLayout(buttons)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(600)
        self._timer.timeout.connect(lambda: _safe(self.refresh))
        editor = self._editor()
        if editor is not None:
            editor.textChanged.connect(self._timer.start)
        self.refresh()
        ui_kit.fit_to_screen(self, 860, 600)

    # ── reading the script ──

    def _editor(self) -> Any:
        return getattr(self.ce, "editor", None) if _alive(self.ce) else None

    def title(self) -> str:
        ch = getattr(self.ce, "chapter", None) if _alive(self.ce) else None
        return (getattr(ch, "title", "") or "").strip()

    def refresh(self) -> None:
        editor = self._editor()
        if editor is None:
            self.status.setText("This script is no longer open in Write.")
            return
        self._text = editor.toPlainText()
        self.rows = sc.rows(self.project, self._text)
        title = self.title()
        self.setWindowTitle(f"Two columns: {title}" if title else "Two columns")
        shown = sc.has_cues(self.rows)
        line = sc.summary(self.project, self.rows) if self.rows else "Nothing written yet."
        if not shown:
            line += " " + sc.no_cues_line(self.project)
        self.status.setText(line)
        self.table.setColumnHidden(2, not shown)
        self.table.clearSpans()
        self.table.setRowCount(len(self.rows))
        bold = QFont(self.table.font())
        bold.setBold(True)
        italic = QFont(self.table.font())
        italic.setItalic(True)
        for i, r in enumerate(self.rows):
            self.table.setItem(i, 0, self._cell(r.time))
            if r.is_heading:
                item = self._cell(r.heading)
                item.setFont(bold)
                self.table.setItem(i, 1, item)
                self.table.setItem(i, 2, self._cell(""))
                if shown:
                    self.table.setSpan(i, 1, 1, 2)
                continue
            self.table.setItem(i, 1, self._cell(sc.said_words(r)))
            cues = self._cell("\n".join(sc.cue_words(c) for c in r.shown))
            cues.setFont(italic)
            self.table.setItem(i, 2, cues)
        self.table.resizeRowsToContents()

    @staticmethod
    def _cell(text: str) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
        item.setToolTip(text if len(text) > 60 else "")
        return item

    def resizeEvent(self, event) -> None:            # wrapped rows grow with the width
        super().resizeEvent(event)
        try:
            self.table.resizeRowsToContents()
        except Exception:
            pass

    # ── doing ──

    def go_to(self, row: int) -> bool:
        """Select row ``row``'s words (and its cues) in the script."""
        editor = self._editor()
        if editor is None or not 0 <= row < len(self.rows):
            return False
        text = editor.toPlainText()
        if text != self._text:                       # typed since: bring it up to date
            self.refresh()
            self.status.setText("The script has changed since this was read: brought up to "
                                "date. Click the row again.")
            return False
        from src.ai.passage_critique import py_to_qt_index
        r = self.rows[row]
        cur = editor.textCursor()
        cur.setPosition(py_to_qt_index(text, r.start))
        cur.setPosition(py_to_qt_index(text, r.end), QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cur)
        editor.ensureCursorVisible()
        return True

    def copy(self) -> str:
        text = sc.as_text(self.project, self.rows, self.title())
        QApplication.clipboard().setText(text)
        self.status.setText("Copied: time, said and shown, one row a line.")
        return text

    def export(self, path: str = "", fmt: str = "") -> bool:
        from src.export import two_column_export as tce
        title = self.title() or "Two columns"
        if not path:
            path, chosen = QFileDialog.getSaveFileName(
                self, "Export the two columns", f"{title} - two columns.docx",
                ";;".join(tce.FORMATS.values()))
            if not path:
                return False
            fmt = next((k for k, v in tce.FORMATS.items() if v == chosen), "")
        fmt = fmt or (path.rsplit(".", 1)[-1].lower() if "." in path else "docx")
        if fmt not in tce.FORMATS:
            fmt = "docx"
        if not path.lower().endswith("." + fmt):
            path += "." + fmt
        self.refresh()
        ok = tce.export(self.project, title, self.rows, path, fmt)
        self.status.setText(f"Exported: {path}" if ok else
                            "Not exported (the file could not be written). Nothing was changed.")
        return ok
