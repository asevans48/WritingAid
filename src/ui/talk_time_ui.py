"""Who speaks… on the Write screen (piece G.6).

For a **Podcast** script (and a **Video series** script with two or more
speakers) the 🎬 Cue or speaker menu (the Insert tab's 📝 arrow,
right-click ▸ More, Ctrl+Shift+K) has **Who speaks…** under Speaker: a
read-only window beside Write, the same kind as G.3's Two columns, with
each speaker's minutes and share of the talk in the open part and across
its manuscript (the season, the series), the part's breaks with their
times, and a quiet note when one voice has over the share the writer sets
(off to start; ``talk_time.set_share``, the one thing stored, and only when
set). **Copy** puts the figures on the clipboard.

It reads the script as it is and follows it as it is typed; it never
changes it. A Novel never sees the entry. The counting is
``src/data/talk_time.py``.
"""

from __future__ import annotations

from typing import Any, List, Optional, Tuple

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel,
    QMenu, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from src.data import talk_time as tt

ENTRY = "Who speaks…"
OFF = "Off"


def _say(project: Any, text: str) -> str:
    try:
        from src.models import project_kind as pk
        return pk.say(project, text)
    except Exception:
        return text


def _word(project: Any, key: str, capital: bool = False) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, key, capital=capital)
    except Exception:
        return key


def tip(project: Any) -> str:
    return _say(project, "Who speaks…: each speaker's minutes and share of the talk, in this "
                         "chapter and across the manuscript, and the breaks with their times. "
                         "Read only.")


def _alive(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is not None and not sip.isdeleted(obj)
    except Exception:
        return obj is not None


def _safe(fn, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[who speaks] {e}")
        return None


def season(ce: Any) -> Tuple[str, List[Tuple[Any, str]]]:
    """(the manuscript's name, [(chapter, text)]) for the open part's
    manuscript, the open part's text as it is in the editor."""
    project = getattr(ce, "project", None)
    chapter = getattr(ce, "chapter", None)
    cid = getattr(chapter, "id", None)
    live = ce.editor.toPlainText() if _alive(ce) and getattr(ce, "editor", None) else ""
    try:
        from src.ai import media_package as mp
        for scope, ms in project.iter_manuscripts():
            chapters = list(getattr(ms, "chapters", None) or [])
            if any(getattr(c, "id", None) == cid for c in chapters):
                name = (getattr(ms, "title", "") or "").strip() if scope is None else \
                    project.scope_label(scope)
                return name, [(c, live if c.id == cid else mp.chapter_text(project, c))
                              for c in chapters]
    except Exception as e:
        print(f"[who speaks] season: {e}")
    return "", [(chapter, live)] if chapter is not None else []


def offered(ce: Any) -> bool:
    project = getattr(ce, "project", None)
    if project is None:
        return False
    from src.data import script_marks as sm
    if not sm.applies(project):
        return False
    from src.models import project_kind as pk
    if pk.kind_of(project) == "podcast":
        return True
    _name, items = season(ce)
    return tt.offered(project, [t for _c, t in items])


def add_to_menu(ce: Any, menu: QMenu) -> Optional[Any]:
    """**Who speaks…** in the 🎬 Cue or speaker menu (``script_marks_ui.fill``)."""
    if not offered(ce):
        return None
    act = menu.addAction(ENTRY)
    act.setToolTip(tip(ce.project))
    act.triggered.connect(lambda _=False: _safe(show, ce))
    return act


def show(ce: Any) -> "WhoSpeaksWindow":
    """Open (or bring forward) the window for the chapter editor ``ce``."""
    old = getattr(ce, "_who_speaks", None)
    if _alive(old):
        old.refresh()
        old.show()
        old.raise_()
        old.activateWindow()
        return old
    dlg = WhoSpeaksWindow(ce)
    ce._who_speaks = dlg                          # kept alive while it is open
    dlg.show()
    return dlg


def _table() -> QTableWidget:
    t = QTableWidget(0, 3)
    t.setHorizontalHeaderLabels(["Speaker", "Time", "Share"])
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
    t.verticalHeader().setVisible(False)
    t.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    head = t.horizontalHeader()
    head.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    head.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
    head.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
    return t


class WhoSpeaksWindow(QDialog):
    """Each speaker's minutes and share, in this part and its manuscript."""

    def __init__(self, ce: Any):
        parent = ce.window() if _alive(ce) else None
        super().__init__(parent)
        self.ce = ce
        self.project = getattr(ce, "project", None)
        self.part: List[tt.Talk] = []
        self.whole: List[tt.Talk] = []
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        from src.ui import ui_kit
        lay = QVBoxLayout(self)
        lay.setContentsMargins(*(ui_kit.DIALOG_MARGIN,) * 4)
        lay.setSpacing(ui_kit.GAP)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet(ui_kit.text_style("ink_soft"))
        lay.addWidget(self.status)
        self.part_head = QLabel("")
        self.part_head.setWordWrap(True)
        lay.addWidget(self.part_head)
        self.part_table = _table()
        lay.addWidget(self.part_table, 1)
        self.whole_head = QLabel("")
        self.whole_head.setWordWrap(True)
        lay.addWidget(self.whole_head)
        self.whole_table = _table()
        lay.addWidget(self.whole_table, 1)
        self.note = QLabel("")
        self.note.setWordWrap(True)
        self.note.setStyleSheet(ui_kit.text_style("ink_soft"))
        self.note.setVisible(False)
        lay.addWidget(self.note)
        row = QHBoxLayout()
        row.setSpacing(ui_kit.GAP)
        what = QLabel("Note when one voice has over")
        what.setWordWrap(True)
        self.share_pick = QComboBox()
        self.share_pick.addItem(OFF, 0)
        for pct in tt.SHARES:
            self.share_pick.addItem(f"{pct}%", pct)
        self.share_pick.setToolTip("Note when one voice has over a share of the talk: a quiet "
                                   "note here and in the package's Speakers, never a flag. "
                                   "Off to start.")
        now = tt.share(self.project)
        i = self.share_pick.findData(now or 0)
        if i < 0:                                     # a share set by hand: shown as it is
            self.share_pick.addItem(f"{now}%", now)
            i = self.share_pick.count() - 1
        self.share_pick.setCurrentIndex(i)
        self.share_pick.currentIndexChanged.connect(lambda _i: _safe(self._share_changed))
        row.addWidget(what, 1)
        row.addWidget(self.share_pick)
        lay.addLayout(row)
        buttons = QHBoxLayout()
        buttons.setSpacing(ui_kit.GAP)
        self.copy_btn = ui_kit.main_button("Copy")
        self.copy_btn.setToolTip("Copy: each speaker's time and share, for this part and the "
                                 "whole, on the clipboard.")
        self.copy_btn.clicked.connect(lambda: _safe(self.copy))
        self.close_btn = ui_kit.plain(QPushButton("Close"))
        self.close_btn.clicked.connect(self.close)
        buttons.addWidget(self.copy_btn)
        buttons.addStretch(1)
        buttons.addWidget(self.close_btn)
        lay.addLayout(buttons)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(600)
        self._timer.timeout.connect(lambda: _safe(self.refresh))
        editor = getattr(ce, "editor", None) if _alive(ce) else None
        if editor is not None:
            editor.textChanged.connect(self._timer.start)
        self.refresh()
        ui_kit.fit_to_screen(self, 560, 600)

    def title(self) -> str:
        ch = getattr(self.ce, "chapter", None) if _alive(self.ce) else None
        return (getattr(ch, "title", "") or "").strip()

    def refresh(self) -> None:
        if not _alive(self.ce) or getattr(self.ce, "editor", None) is None:
            self.status.setText(_say(self.project, "This chapter is no longer open in Write."))
            return
        p = self.project
        text = self.ce.editor.toPlainText()
        name, items = season(self.ce)
        texts = [t for _c, t in items]
        title = self.title()
        self.setWindowTitle(f"Who speaks: {title}" if title else "Who speaks")
        self.part = tt.talk(p, [text])
        self.whole = tt.talk(p, texts)
        line = f"{title or _word(p, 'chapter', True)}: {tt.length_line(p, [text])}."
        brk = tt.breaks_line(p, text)
        if brk:
            line += " " + brk
        if not self.part:
            line += " " + _say(p, "Nothing said in this chapter yet.")
        elif not any(t.label for t in self.part):
            line += " No speaker labels yet: start a line with a name and a colon (HOST: …), " \
                    "or use 🎬 Cue or speaker ▸ Speaker."
        self.status.setText(line)
        self.part_head.setText(f"<b>This {_word(p, 'chapter')}</b>")
        whole = _word(p, "manuscript")
        count = f"{len(texts)} " + (_word(p, "chapter") if len(texts) == 1
                                    else _say(p, "chapters"))
        self.whole_head.setText(f"<b>The whole {whole}</b>" + (f": {name}" if name else "")
                                + f" ({count}, {tt.length_line(p, texts)})")
        self._fill(self.part_table, self.part)
        self._fill(self.whole_table, self.whole)
        note = tt.share_notes(p, [(self.part, f"in this {_word(p, 'chapter')}"),
                                  (self.whole, f"across the {whole}")])
        self.note.setText(note)
        self.note.setVisible(bool(note))

    @staticmethod
    def _fill(table: QTableWidget, talks: List[tt.Talk]) -> None:
        table.setRowCount(len(talks))
        for i, t in enumerate(talks):
            for col, value in enumerate((t.name, t.time, f"{t.percent}%")):
                item = QTableWidgetItem(value)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                if col:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if col == 0:
                    item.setToolTip(f"{t.name}: {t.words:,} words said, {t.time} "
                                    f"({t.percent}% of the talk).")
                table.setItem(i, col, item)

    def _share_changed(self) -> None:
        tt.set_share(self.project, self.share_pick.currentData() or None)
        self.refresh()

    def copy(self) -> str:
        p = self.project
        head = self.title() or _word(p, "chapter", True)
        text = tt.as_text(p, [(f"{head}: who speaks", self.part),
                              (f"The whole {_word(p, 'manuscript')}", self.whole)])
        QApplication.clipboard().setText(text)
        self.status.setText("Copied: each speaker's time and share.")
        return text
