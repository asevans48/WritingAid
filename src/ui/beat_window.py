"""The beat window (piece A.23b, 4 Dec; README decision 29).

A small window the chat opens when a beat's versions are ready. Left: a
version, read only, with **Use this ¶** beside each paragraph, **Use all
of this version** and **Add what I selected**. Right: **Your beat**, a
plain editor that starts as the best-ranked version. Above both, one thin
bar that always describes the right-hand text (voice, continuity, plot,
the writer's lines, flat sentences, words), recounted with no model a
moment after typing stops. **Accept this beat** is the one coloured
button; **More versions** and **Choose for me** beside it.

Nothing on any screen opens it: only the chat's link. It is not modal,
never writes to the chapter, and keeps the right-hand text as it is typed
(``on_typing``) so closing it loses nothing. Under about 900 points wide
the two panes become two tabs, **Version** and **Your beat**.

The window knows nothing of models or the engine: the chat gives it the
versions, a ``measure(text) -> beat_choice.Bar`` and the callbacks, and
hears back through its signals.
"""

from __future__ import annotations

import html
import re
from typing import Any, Callable, List, Optional, Sequence

from PyQt6.QtCore import QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QSplitter,
                             QTabWidget, QTextBrowser, QTextEdit, QVBoxLayout, QWidget)

from src.ui import ui_kit

NARROW_BELOW = 900
RECOUNT_MS = 700
GEOMETRY_KEY = "beat_window"


def _paras(text: str) -> List[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]


class BeatWindow(QWidget):
    accepted = pyqtSignal(int, str)          # beat, the accepted text
    more_wanted = pyqtSignal(int)
    choose_for_me = pyqtSignal(int)
    read_wanted = pyqtSignal(int, str)       # "Ask the model to read this beat"
    sharpen_wanted = pyqtSignal(int, str)    # the sentence

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent, Qt.WindowType.Window)
        self.setObjectName("beatWindow")
        self.setWindowTitle("Your beat")
        self.beat = -1
        self.of = 0
        self.versions: List[Any] = []
        self.shown = 0
        self.measure: Callable[[str], Any] = lambda _t: None
        self.reporting: Callable[[str], List[Any]] = lambda _t: []    # Z.5
        self.on_typing: Callable[[int, str], None] = lambda _b, _t: None
        self.own_lines: List[str] = []
        self._counting = False
        self._bar = None
        self._open_list = ""
        self._narrow: Optional[bool] = None

        root = QVBoxLayout(self)
        m = ui_kit.DIALOG_MARGIN
        root.setContentsMargins(m, m, m, m)
        root.setSpacing(ui_kit.GAP)
        self.title = ui_kit.ElidedLabel("")
        self.title.setObjectName("beatTitle")
        root.addWidget(self.title)

        # The bar: one link a figure, wrapping to two lines before anything is cut.
        self.bar_host = QWidget()
        self.bar_row = ui_kit.FlowLayout(self.bar_host)
        self.bar_row.setContentsMargins(0, 0, 0, 0)
        self.bar_buttons: dict = {}
        root.addWidget(self.bar_host)
        self.findings = QLabel("")
        self.findings.setWordWrap(True)
        self.findings.setTextFormat(Qt.TextFormat.RichText)
        self.findings.setOpenExternalLinks(False)
        self.findings.linkActivated.connect(self._finding_link)
        self.findings.hide()
        root.addWidget(self.findings)

        # Left: a version.
        self.left = QWidget()
        lv = QVBoxLayout(self.left)
        lv.setContentsMargins(0, 0, 0, 0)
        self.version_row_host = QWidget()
        self.version_row = ui_kit.FlowLayout(self.version_row_host)
        self.version_row.setContentsMargins(0, 0, 0, 0)
        lv.addWidget(self.version_row_host)
        self.version_view = QTextBrowser()
        self.version_view.setOpenLinks(False)
        self.version_view.anchorClicked.connect(self._para_link)
        lv.addWidget(self.version_view, 1)
        lrow_host = QWidget()
        lrow = ui_kit.FlowLayout(lrow_host)
        lrow.setContentsMargins(0, 0, 0, 0)
        self.use_all_btn = QPushButton("Use all of this version")
        ui_kit.short_label(self.use_all_btn, "Use all")
        self.use_all_btn.clicked.connect(self.use_all)
        self.add_sel_btn = QPushButton("Add what I selected")
        ui_kit.short_label(self.add_sel_btn, "Add selected")
        self.add_sel_btn.clicked.connect(self.add_selected)
        lrow.addWidget(self.use_all_btn)
        lrow.addWidget(self.add_sel_btn)
        lv.addWidget(lrow_host)

        # Right: your beat.
        self.right = QWidget()
        rv = QVBoxLayout(self.right)
        rv.setContentsMargins(0, 0, 0, 0)
        self.right_label = QLabel("Your beat (you can type here)")
        rv.addWidget(self.right_label)
        self.editor = QPlainTextEdit()
        self.editor.setObjectName("beatEditor")
        self.editor.textChanged.connect(self._typed)
        rv.addWidget(self.editor, 1)
        self.said = QLabel("")
        self.said.setWordWrap(True)
        self.said.hide()
        rv.addWidget(self.said)

        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.tabs = QTabWidget()
        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        root.addLayout(self.body, 1)

        # Z.5: Not in your reporting, above the button that takes the beat;
        # drawn only when it has a row (``reporting_view.ReportingBox``).
        from src.ui.reporting_view import ReportingBox
        self.reporting_box = ReportingBox()
        root.addWidget(self.reporting_box)

        # Buttons.
        brow_host = QWidget()
        brow = ui_kit.FlowLayout(brow_host)
        brow.setContentsMargins(0, 0, 0, 0)
        self.more_btn = QPushButton("More versions")
        ui_kit.short_label(self.more_btn, "More")
        self.more_btn.clicked.connect(lambda: self.more_wanted.emit(self.beat))
        self.choose_btn = QPushButton("Choose for me")
        self.choose_btn.clicked.connect(lambda: self.choose_for_me.emit(self.beat))
        self.accept_btn = ui_kit.main_button("Accept this beat")
        self.accept_btn.clicked.connect(self.accept)
        brow.addWidget(self.more_btn)
        brow.addWidget(self.choose_btn)
        brow.addWidget(self.accept_btn)
        root.addWidget(brow_host)

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(RECOUNT_MS)
        self.timer.timeout.connect(self.recount)
        self._place(narrow=False)
        ui_kit.remember_geometry(self, GEOMETRY_KEY, QSize(1000, 640))

    # ── Two panes or two tabs ──────────────────────────────────────

    def _place(self, narrow: bool) -> None:
        if narrow == self._narrow:
            return
        self._narrow = narrow
        for w in (self.left, self.right):
            w.setParent(None)
        if narrow:
            self.split.setParent(None)
            self.tabs.clear()
            self.tabs.addTab(self.left, "Version")
            self.tabs.addTab(self.right, "Your beat")
            self.body.addWidget(self.tabs)
            self.tabs.show()
        else:
            self.tabs.setParent(None)
            self.split.addWidget(self.left)
            self.split.addWidget(self.right)
            self.body.addWidget(self.split)
            self.split.show()
        self.left.show()
        self.right.show()
        self._draw_bar()

    def resizeEvent(self, ev) -> None:            # noqa: N802
        super().resizeEvent(ev)
        self._place(self.width() < NARROW_BELOW)

    @property
    def narrow(self) -> bool:
        return bool(self._narrow)

    # ── Filling it ─────────────────────────────────────────────────

    def show_beat(self, beat: int, of: int, title: str, versions: Sequence[Any], *,
                  start: str = "", measure: Optional[Callable[[str], Any]] = None,
                  on_typing: Optional[Callable[[int, str], None]] = None,
                  own_lines: Sequence[str] = (),
                  reporting: Optional[Callable[[str], List[Any]]] = None) -> None:
        """Show beat ``beat`` (0-based) of ``of``; ``start``: the right-hand
        text kept from before (else the best-ranked version)."""
        from src.ai import beat_choice
        self.beat, self.of = beat, of
        self.versions = beat_choice.rank(list(versions))
        if measure is not None:
            self.measure = measure
        if on_typing is not None:
            self.on_typing = on_typing
        self.reporting = reporting or (lambda _t: [])       # Z.5: none given, none shown
        self.own_lines = [l for l in own_lines if l.strip()]
        self.title.setText(f"Beat {beat + 1} of {of} · {title}")
        self.setWindowTitle(f"Beat {beat + 1} of {of}")
        self._draw_versions()
        self.show_version(0)
        self.editor.blockSignals(True)
        self.editor.setPlainText(start or (self.versions[0].text if self.versions else ""))
        self.editor.blockSignals(False)
        self.said.hide()
        self.setEnabled(True)
        self.recount()

    def waiting(self, words: str) -> None:
        """"Writing beat 4…" while the next beat's versions are written."""
        self.said.setText(words)
        self.said.show()
        self.accept_btn.setEnabled(False)
        self.more_btn.setEnabled(False)
        self.choose_btn.setEnabled(False)

    def _draw_versions(self) -> None:
        while self.version_row.count():
            item = self.version_row.takeAt(0)
            if item is not None and item.widget() is not None:
                item.widget().deleteLater()
        for i, v in enumerate(self.versions):
            d = getattr(v, "distance", float("nan"))
            words = f"{i + 1} · {d:.2f}" if d == d else f"{i + 1}"
            b = QPushButton(words)
            b.setCheckable(True)
            b.setToolTip(f"Version {i + 1}" + (f": voice {d:.2f}" if d == d else ""))
            b.clicked.connect(lambda _c=False, k=i: self.show_version(k))
            self.version_row.addWidget(b)
        for b in (self.accept_btn, self.more_btn, self.choose_btn):
            b.setEnabled(True)

    def show_version(self, k: int) -> None:
        if not self.versions:
            self.version_view.setHtml("")
            return
        self.shown = max(0, min(k, len(self.versions) - 1))
        for i in range(self.version_row.count()):
            w = self.version_row.itemAt(i).widget()
            if w is not None and w.inherits("QPushButton"):
                w.setChecked(i == self.shown)
        parts = []
        for n, p in enumerate(_paras(self.versions[self.shown].text)):
            parts.append(f"<p>{html.escape(p)} <a href='para:{n}'>Use this ¶</a></p>")
        self.version_view.setHtml("".join(parts))

    # ── Taking text ────────────────────────────────────────────────

    def _put(self, text: str, replace: bool = False) -> None:
        cur = self.editor.textCursor()
        cur.beginEditBlock()                   # one step for the editor's undo
        if replace:
            cur.select(QTextCursor.SelectionType.Document)
            cur.insertText(text)
        else:
            before = self.editor.toPlainText()[:cur.position()]
            sep = "" if not before.strip() or before.endswith("\n\n") else \
                ("\n" if before.endswith("\n") else "\n\n")
            cur.insertText(sep + text)
        cur.endEditBlock()
        self.editor.setTextCursor(cur)
        if self.narrow:
            self.said.setText("Added to your beat.")
            self.said.show()

    def use_all(self) -> None:
        if self.versions:
            self._put(self.versions[self.shown].text, replace=True)

    def use_paragraph(self, n: int) -> None:
        ps = _paras(self.versions[self.shown].text) if self.versions else []
        if 0 <= n < len(ps):
            self._put(ps[n])

    def add_selected(self) -> None:
        sel = self.version_view.textCursor().selectedText().replace(" ", "\n\n")
        sel = sel.replace("Use this ¶", "").strip()
        if sel:
            self._put(sel)

    def _para_link(self, url) -> None:
        s = url.toString()
        if s.startswith("para:"):
            self.use_paragraph(int(s.split(":", 1)[1]))

    # ── The bar ────────────────────────────────────────────────────

    def _typed(self) -> None:
        try:
            self.on_typing(self.beat, self.editor.toPlainText())
        except Exception as e:                          # noqa: BLE001
            print(f"[beat window] keeping the text: {e}")
        self.timer.start()

    def recount(self) -> None:
        """The bar for the right-hand text, with no model; never while one runs."""
        if self._counting:
            self.timer.start()
            return
        self._counting = True
        try:
            self._bar = self.measure(self.editor.toPlainText())
        except Exception as e:                          # noqa: BLE001
            print(f"[beat window] recount: {e}")
            self._bar = None
        finally:
            self._counting = False
        self._draw_bar()
        self._tint_lines()
        try:                                                # Z.5: the check, every recount
            self.reporting_box.show_rows(self.reporting(self.editor.toPlainText()))
        except Exception as e:                          # noqa: BLE001
            print(f"[beat window] reporting check: {e}")
            self.reporting_box.show_rows([])
        if self._open_list:
            self._show_list(self._open_list)

    def _draw_bar(self) -> None:
        while self.bar_row.count():
            item = self.bar_row.takeAt(0)
            if item is not None and item.widget() is not None:
                item.widget().deleteLater()
        self.bar_buttons = {}
        b = self._bar
        if b is None:
            return
        for key, words, quiet in b.parts(short=self.narrow):
            btn = QPushButton(words)
            btn.setFlat(True)
            btn.setProperty("quiet", quiet)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            ui_kit.plain(btn, size=11, pad="1px 4px")
            if quiet:
                from src.ui import theme                     # muted, still read (4.5:1 or more)
                btn.setStyleSheet(btn.styleSheet() + " QPushButton { color: %s; }"
                                  % theme.color("text_muted"))
            btn.clicked.connect(lambda _c=False, k=key: self._show_list(k))
            self.bar_row.addWidget(btn)
            self.bar_buttons[key] = btn
        tip = "Accept this beat"
        if b.fixes:
            tip += f" ({b.fixes} {'check still fails' if b.fixes == 1 else 'checks still fail'})"
        self.accept_btn.setToolTip(tip)

    def _show_list(self, key: str) -> None:
        self._open_list = key
        b = self._bar
        items = b.findings(key) if b is not None else []
        rows = []
        for i, f in enumerate(items):
            q = getattr(f, "quote", "")
            line = html.escape(getattr(f, "instruction", "") or str(f))
            if q:
                line += f" <a href='mark:{i}'>“{html.escape(q[:80])}”</a>"
            if key == "flat" and q:
                line += f" <a href='sharpen:{i}'>Sharpen this</a>"
            rows.append(line)
        if key == "continuity":
            rows.append("<a href='read'>Ask the model to read this beat</a>")
        if not rows:
            self.findings.hide()
            return
        self.findings.setText("<br>".join(rows))
        self.findings.show()

    def _finding_link(self, link: str) -> None:
        b = self._bar
        items = b.findings(self._open_list) if b is not None else []
        if link == "read":
            self.read_wanted.emit(self.beat, self.editor.toPlainText())
            return
        kind, _, n = link.partition(":")
        try:
            f = items[int(n)]
        except (ValueError, IndexError):
            return
        q = getattr(f, "quote", "")
        if kind == "sharpen":
            self.sharpen_wanted.emit(self.beat, q)
        elif kind == "mark" and q:
            doc = self.editor.document()
            found = doc.find(q[:60])
            if not found.isNull():
                self.editor.setTextCursor(found)

    def _tint_lines(self) -> None:
        """The writer's own lines, tinted so they are not lost by accident."""
        sel = []
        fmt = QTextCharFormat()
        from src.ui import theme                          # your own lines: the violet tint
        fmt.setBackground(QColor(theme.color("violet_tint")))
        doc = self.editor.document()
        for line in self.own_lines:
            c = doc.find(line)
            if not c.isNull():
                es = QTextEdit.ExtraSelection()
                es.cursor, es.format = c, fmt
                sel.append(es)
        self.editor.setExtraSelections(sel)

    # ── Done ───────────────────────────────────────────────────────

    def text(self) -> str:
        return self.editor.toPlainText()

    def accept(self) -> None:
        text = self.editor.toPlainText().strip()
        if not text or self.beat < 0:
            return
        self.waiting(f"Writing beat {self.beat + 2}…" if self.beat + 1 < self.of
                     else "Putting the beats together…")
        self.accepted.emit(self.beat, text)

    def closeEvent(self, ev) -> None:              # noqa: N802
        self.timer.stop()
        try:
            self.on_typing(self.beat, self.editor.toPlainText())
        except Exception:
            pass
        super().closeEvent(ev)
