"""The sources list on Revise ▸ Attributions (piece F.7).

The Attributions screen already listed every attribution in the text, so
the sources list extends it rather than adding a screen (rule 13). For a
true story (``source_links.applies``) its **Filter by** list gains
**Sources**, first and chosen at the start:

* the list shows each source (its name, kind, how many places use it, on
  or off the record), and under it every place it is used;
* a source's **page** (right) has its details, edited in place and kept as
  typed: name, kind, who or what it is, the date, how to reach it, on the
  record, and notes; a line saying which of them stay on this computer;
  **Used in**, each place a link that goes to the words on Write;
* **＋ New source** under the list, and **More ▾**: Delete source…
  (asks first, D.14: its links go, the text stays), Bring in the
  interview… (Z.9, ``interview_ui``), Copy the list and
  Export the list… (both without private details, ``sources_store.public``).

A Novel (or any project that is not a true story) never builds any of
this: the screen is exactly as before.

No new dialog; the page is drawn in the screen's preview place.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QMenu, QPlainTextEdit,
                             QToolButton, QVBoxLayout, QWidget)

from src.data import source_links as sl
from src.data import sources_store as store

FILTER = "Sources"
NEW = "＋ New source"
MORE = "More ▾"
DELETE = "Delete source…"
COPY = "Copy the list"
EXPORT = "Export the list…"
FILTER_KEY = "sources"          # Z.11b: the entry is found by this, as its words follow the kind


def filter_at(combo: Any) -> int:
    """Where "Sources" (a paper's "References") is in the Filter by list, or -1."""
    at = combo.findData(FILTER_KEY)
    return at if at >= 0 else combo.findText(FILTER)


PRIVATE_NOTE = ("🔒 How to reach it and the notes stay on this computer: never in an export, "
                "never sent to a model. Off the record, the name stays here too.")
NOTES_WAIT_MS = 700


def _say(project: Any, text: str) -> str:
    try:
        from src.models import project_kind as pk
        return pk.say(project, text)
    except Exception:
        return text


def _cite(project: Any, text: str) -> str:
    """Z.11b: "source" in the kind's word (a paper's "reference")."""
    try:
        from src.ui import source_words
        return source_words.say(project, text)
    except Exception:
        return text


def _short(text: str, n: int = 70) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def _where(project: Any, scope, chapter) -> str:
    try:
        return project.chapter_label(scope, chapter)
    except Exception:
        return getattr(chapter, "title", "") or f"Chapter {getattr(chapter, 'number', '')}"


def opens(address: str) -> Optional[QUrl]:
    """A web address or a file on this computer to open (nothing is
    fetched by the app: the browser or the file's own program opens it)."""
    a = (address or "").strip()
    if not a:
        return None
    if store.is_web(a):
        return QUrl(a if "://" in a else "https://" + a)
    from pathlib import Path
    try:
        p = Path(a).expanduser()
        if p.is_absolute() and p.exists():
            return QUrl.fromLocalFile(str(p))
    except Exception:
        pass
    return None


class SourcePage(QWidget):
    """One source's page: its details (kept as typed) and where it is used."""

    changed = pyqtSignal(str)              # source id: a field that shows in the list changed
    go_to = pyqtSignal(str, str)           # chapter id, link id

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project = None
        self.sid = ""
        self._loading = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        from src.ui.ui_kit import ElidedLabel, section_header, text_style
        self.title = ElidedLabel("")
        self.title.setStyleSheet("font-weight: bold; font-size: 15px;")
        lay.addWidget(self.title)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Maria Ortiz; or the report's title")
        self.kind_combo = QComboBox()
        for t in store.TYPES:
            self.kind_combo.addItem(store.TYPE_WORDS[t], t)
        self.about_edit = QLineEdit()
        self.about_edit.setPlaceholderText("Clerk to the council; the 2025 audit")
        self.date_edit = QLineEdit()
        self.date_edit.setPlaceholderText("12 Nov 2026")
        self.reach_edit = QLineEdit()
        self.reach_edit.setPlaceholderText("Phone, email, address, web link or file")
        self.open_link = QLabel()
        self.open_link.setTextFormat(Qt.TextFormat.RichText)
        self.open_link.setOpenExternalLinks(False)
        self.open_link.linkActivated.connect(self._open_address)
        reach_row = QHBoxLayout()
        reach_row.setContentsMargins(0, 0, 0, 0)
        reach_row.addWidget(self.reach_edit, 1)
        reach_row.addWidget(self.open_link)
        self.record_box = QCheckBox("On the record")
        self.record_box.setToolTip("Off the record, the name is left out of every export "
                                   "(it reads “Unnamed source”).")
        self.notes_edit = QPlainTextEdit()
        self.notes_edit.setPlaceholderText("What they said off the page; when to check back")
        line = self.notes_edit.fontMetrics().lineSpacing()   # three lines, then it scrolls
        self.notes_edit.setMinimumHeight(line * 3 + 14)
        self.notes_edit.setMaximumHeight(line * 6 + 14)
        form.addRow("Name", self.name_edit)
        form.addRow("Kind", self.kind_combo)
        form.addRow("Who or what", self.about_edit)
        form.addRow("Date", self.date_edit)
        form.addRow("How to reach it", reach_row)
        form.addRow("", self.record_box)
        form.addRow("Notes", self.notes_edit)
        lay.addLayout(form)
        self.private = QLabel(PRIVATE_NOTE)
        self.private.setWordWrap(True)
        self.private.setStyleSheet(text_style("ink_faint", 11))
        lay.addWidget(self.private)
        self.read_only = QLabel("This list was saved by a newer version of the app: shown, "
                                "not changed.")
        self.read_only.setWordWrap(True)
        self.read_only.setVisible(False)
        lay.addWidget(self.read_only)
        self.used_head = section_header("USED IN")
        lay.addWidget(self.used_head)
        self.used = QLabel()
        self.used.setWordWrap(True)
        self.used.setTextFormat(Qt.TextFormat.RichText)
        self.used.setOpenExternalLinks(False)
        self.used.linkActivated.connect(self._use_clicked)
        self.used.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(self.used)
        lay.addStretch(1)
        from src.ui import interview_ui
        interview_ui.attach(self)              # Z.9: the interview's line, above Used in
        from src.ui import reference_details
        reference_details.attach(self)         # Z.12: ▸ Details, for a reference's kind
        self.kind_combo.setProperty("kind_words_meant", True)   # "Book" is a kind of source here

        self._notes_timer = QTimer(self)
        self._notes_timer.setSingleShot(True)
        self._notes_timer.setInterval(NOTES_WAIT_MS)
        self._notes_timer.timeout.connect(lambda: self._save("notes"))
        for name, edit in (("name", self.name_edit), ("about", self.about_edit),
                           ("date", self.date_edit), ("reach", self.reach_edit)):
            edit.editingFinished.connect(lambda n=name: self._save(n))
        self.reach_edit.textChanged.connect(lambda _t: self._show_open())
        self.kind_combo.currentIndexChanged.connect(lambda _i: self._save("type"))
        self.record_box.toggled.connect(lambda _on: self._save("on_record"))
        self.notes_edit.textChanged.connect(self._notes_typed)

    # ── loading ──

    def load(self, project: Any, sid: str) -> None:
        if self.sid and (project is not self.project or sid != self.sid):
            self.flush()
        self.project, self.sid = project, sid
        s = store.get(project, sid) or {}
        self._loading = True
        try:
            self.title.setText(store.shown_name(s) if s else "")
            self.name_edit.setText(s.get("name", ""))
            i = self.kind_combo.findData(s.get("type", "person"))
            self.kind_combo.setCurrentIndex(max(0, i))
            self.about_edit.setText(s.get("about", ""))
            self.date_edit.setText(s.get("date", ""))
            self.reach_edit.setText(s.get("reach", ""))
            self.record_box.setChecked(s.get("on_record", True) is not False)
            self.notes_edit.setPlainText(s.get("notes", ""))
            for edit in (self.name_edit, self.about_edit, self.date_edit, self.reach_edit):
                edit.setCursorPosition(0)        # a long entry shows its start
        finally:
            self._loading = False
        ro = store.read_only(project)
        self.read_only.setVisible(ro)
        for w in (self.name_edit, self.kind_combo, self.about_edit, self.date_edit,
                  self.reach_edit, self.record_box, self.notes_edit):
            w.setEnabled(not ro)
        self._show_open()
        self.refresh_uses()
        from src.ui import interview_ui
        interview_ui.load(self)                # Z.9
        from src.ui import reference_details
        reference_details.load(self)           # Z.12

    def refresh_uses(self) -> None:
        project, sid = self.project, self.sid
        uses = sl.uses(project, sid) if project is not None and sid else []
        self.used_head.setText(f"USED IN ({len(uses)})" if uses else "USED IN")
        if not uses:
            self.used.setText(_cite(project, _say(project, "Not used yet. On Write, highlight a "
                                                  "quote or a claim, right-click ▸ 🔗 Source ▸ "
                                                  "and choose it.")))
            return
        import html
        rows = []
        for scope, ch, link in uses:
            where = html.escape(_short(_where(project, scope, ch), 48))
            quote = html.escape(_short(link.content, 90))
            rows.append(f"<a href='use:{ch.id}:{link.id}'>{where}</a>: “{quote}”")
        self.used.setText("<br>".join(rows))

    def _show_open(self) -> None:
        url = opens(self.reach_edit.text())
        self.open_link.setText("<a href='open'>Open</a>" if url is not None else "")
        self.open_link.setToolTip("Opens in your browser or the file's own program "
                                  "(the app fetches nothing)." if url is not None else "")
        self.open_link.setVisible(url is not None)

    # ── saving, as typed ──

    def _notes_typed(self) -> None:
        if not self._loading:
            self._notes_timer.start()

    def flush(self) -> None:
        if self._notes_timer.isActive():
            self._notes_timer.stop()
            self._save("notes")
        from src.ui import reference_details
        reference_details.flush(self)          # Z.12: authors typed and not yet kept

    def _value(self, field: str):
        return {"name": lambda: self.name_edit.text().strip(),
                "about": lambda: self.about_edit.text().strip(),
                "date": lambda: self.date_edit.text().strip(),
                "reach": lambda: self.reach_edit.text().strip(),
                "notes": lambda: self.notes_edit.toPlainText(),
                "type": lambda: self.kind_combo.currentData() or "person",
                "on_record": lambda: self.record_box.isChecked()}[field]()

    def _save(self, field: str) -> None:
        if self._loading or not self.sid or self.project is None:
            return
        try:
            if store.update(self.project, self.sid, **{field: self._value(field)}):
                if field in ("name", "type", "on_record"):
                    s = store.get(self.project, self.sid)
                    if s is not None:
                        self.title.setText(store.shown_name(s))
                        sl.rename(self.project, s)
                    self.changed.emit(self.sid)
        except Exception as e:                   # never escape a slot (rule 7)
            print(f"[sources] not saved: {e}")

    def hideEvent(self, event) -> None:
        self.flush()
        super().hideEvent(event)

    # ── links ──

    def _open_address(self, _href: str) -> None:
        url = opens(self.reach_edit.text())
        if url is not None:
            QDesktopServices.openUrl(url)

    def _use_clicked(self, href: str) -> None:
        parts = (href or "").split(":")
        if len(parts) == 3 and parts[0] == "use":
            self.go_to.emit(parts[1], parts[2])


# ── The screen's part (built only for a true story) ───────────────────

class SourcesPart:
    """What the Attributions screen gains: the page and the row under the list."""

    def __init__(self, tab: Any, tree_layout, preview_layout):
        self.tab = tab
        self.page = SourcePage()
        self.page.changed.connect(tab.source_edited)
        self.page.go_to.connect(tab.go_to_use)
        from src.ui.ui_kit import scrollable, primary_button, plain
        self.scroll = scrollable(self.page)
        preview_layout.addWidget(self.scroll)
        self.scroll.setVisible(False)
        self.row_host = QWidget()
        row = QHBoxLayout(self.row_host)
        row.setContentsMargins(0, 4, 0, 0)
        self.new_btn = primary_button(NEW)
        self.new_btn.setToolTip("Add a person, a document, a link or a recording.")
        self.new_btn.clicked.connect(tab.new_source)
        row.addWidget(self.new_btn)
        self.more_btn = QToolButton()
        self.more_btn.setText(MORE)
        self.more_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.more_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        plain(self.more_btn, 12, "3px 9px")
        menu = QMenu(self.more_btn)
        menu.setToolTipsVisible(True)
        self.delete_act = menu.addAction(DELETE)
        self.delete_act.setToolTip("Take the source off the list. Its links go; your text "
                                   "stays as it is.")
        self.delete_act.triggered.connect(lambda: tab.delete_source())
        from src.ui import interview_ui
        interview_ui.add_entry(menu, tab)      # Z.9: Bring in the interview…
        from src.ui import reference_details
        reference_details.add_entries(menu, tab)   # Z.12: Bring in references…, Write … to a file…
        menu.addSeparator()
        c = menu.addAction(COPY)
        c.setToolTip("Every source as a line (name, kind, who or what, date), without how "
                     "to reach it or the notes; an off-the-record name is left out.")
        c.triggered.connect(lambda: tab.copy_sources())
        e = menu.addAction(EXPORT)
        e.setToolTip("The same list as a Markdown file.")
        e.triggered.connect(lambda: tab.export_sources())
        menu.aboutToShow.connect(lambda: self.delete_act.setEnabled(bool(tab.selected_source())))
        self.more_btn.setMenu(menu)
        self._copy_act, self._export_act = c, e
        self._words_for = None
        row.addWidget(self.more_btn)
        row.addStretch(1)
        tree_layout.addWidget(self.row_host)
        self.row_host.setVisible(False)

    def words(self, project: Any) -> None:
        """Z.11b: the part's own texts in the kind's word ("＋ New reference"
        for a paper); for any other kind exactly as built."""
        key = (id(project), _cite(project, "Source"))
        if key == self._words_for:
            return
        self._words_for = key
        for widget, text in (
                (self.new_btn, NEW),
                (self.delete_act, DELETE),
                (self._copy_act, COPY), (self._export_act, EXPORT)):
            widget.setText(_cite(project, text))
        self.new_btn.setToolTip(_cite(project, "Add a person, a document, a link or a recording."))
        self.delete_act.setToolTip(_cite(project, "Take the source off the list. Its links go; "
                                                  "your text stays as it is."))
        self._copy_act.setToolTip(_cite(project, "Every source as a line (name, kind, who or "
                                                 "what, date), without how to reach it or the "
                                                 "notes; an off-the-record name is left out."))


def copy_text(text: str) -> None:
    try:
        QApplication.clipboard().setText(text)
    except Exception as e:
        print(f"[sources] not copied: {e}")


def export_to(project: Any, path: str, title: str = "") -> bool:
    from src.data import safe_store
    try:
        safe_store.write_text(path, store.public_list(project, title))
        return True
    except Exception as e:
        print(f"[sources] not exported: {e}")
        return False


def ask_export_path(parent: Any, project: Any) -> str:
    import re
    name = re.sub(r"[^\w -]+", "", getattr(project, "name", "") or "Sources").strip() or "Sources"
    path, _ = QFileDialog.getSaveFileName(parent, "Export the sources list",
                                          f"{name} sources.md", "Markdown (*.md);;Text (*.txt)")
    return path or ""
