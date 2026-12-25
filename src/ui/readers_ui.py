"""Readers' comments, on screen (piece G.17).

The reading and placing are ``src/data/reader_import.py`` and the store
``src/data/reader_notes.py`` (no Qt). This module puts them where the
writer works:

* **Import readers' comments…** in File (beside Export Chapter / Book…)
  and in Feedback ▸ From readers ▸ Add ▾. A Word file (its
  comments and tracked changes) or a list of notes (.txt, .md, .csv),
  brought into the open manuscript.
* **A preview first** ("Import readers' comments"): the file, each reader
  and how many notes, how many were placed on their words, on their
  chapter only, or could not be placed (listed for the whole manuscript),
  how many tracked changes (and the suggestions they make), how many were
  brought in before (left out), and the first notes as they will show.
  For a list, **Whose notes** (the name for notes the file does not
  name). **Cancel changes nothing.**
* **Readers** in the Feedback tab (only once something is brought in):
  the open chapter's notes, each with the reader's name, **Go to** where it
  was placed and **Dismiss**; the notes for the whole manuscript under
  them; a reader filter; **Dismiss <reader>'s notes…** (asks first; Undo
  after); and the tracked changes as suggestions, **Go through them on the
  fix card**: the Companion's Next fixes card, one at a time, **✓ Accept**
  (through the editor, one undo step) or **Decline** (the card's "Not a
  problem" button, renamed for them), each remembered. The text changes
  only on Accept.

Readers' names reach no model: nothing here asks one, the card's model
rewrites are not asked for a reader's suggestion, and the Feedback tab's
"Which of these have I dealt with?" reads only the writer's own entries.
"""

from __future__ import annotations

import html
import weakref
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel,
                             QLineEdit, QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout,
                             QWidget)

from src.data import reader_import as ri
from src.data import reader_notes as rn
from src.models import project_kind as pk
from src.ui.kept_words import KeptWords         # SP.9: a card's height worked out once

TITLE = "Import readers' comments"
ENTRY = "Import Readers' Comments…"
ENTRY_TIP = ("Bring in what beta readers or an editor sent back: a Word file's comments and "
             "tracked changes, or a list of notes (.txt, .md, .csv). A preview first; the "
             "text is never changed by it (tracked changes become suggestions to accept or "
             "decline one at a time).")
UNSAVED = "Save the project first: readers' comments are kept with the project."
HEADING = "Readers"
CARD_LABEL = "Suggested changes from readers"
DECLINE = "Decline"
NOT_A_PROBLEM = "Not a problem"
MAX_SHOWN = 30
PREVIEW_NOTES = 12
CLOSED_KEY = "feedback/readers_closed"
EVERYONE = ""
_VIEWS: "weakref.WeakSet" = weakref.WeakSet()


def _say(project: Any, scope: Optional[str], text: str) -> str:
    """The manuscript's own words ("chapter", "manuscript")."""
    with pk.as_manuscript(project, scope):
        return pk.say(project, text)


def _esc(text: str) -> str:
    return html.escape(text or "")


def _plain(text: str) -> str:
    """Quoted words without the editor's Markdown marks."""
    return (text or "").replace("*", "")


def _short(text: str, n: int = 160) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1] + "…"


# ── Patched in tests ───────────────────────────────────────────────────

def pick_file(parent: Any) -> str:
    path, _ = QFileDialog.getOpenFileName(parent, TITLE, "", ri.OPEN_FILTER)
    return path or ""


def tell(parent: Any, text: str) -> None:
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return
    QMessageBox.warning(parent, TITLE, text)


def run_dialog(dlg: "PreviewDialog") -> bool:
    return dlg.exec() == QDialog.DialogCode.Accepted


def ask(parent: Any, title: str, text: str) -> bool:
    """A question with Cancel the default (D.14)."""
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return False
    reply = QMessageBox.question(parent, title, text,
                                 QMessageBox.StandardButton.Yes
                                 | QMessageBox.StandardButton.Cancel,
                                 QMessageBox.StandardButton.Cancel)
    return reply == QMessageBox.StandardButton.Yes


# ── Where the open manuscript is ───────────────────────────────────────

def _scope_of(project: Any, ce: Any = None) -> Optional[str]:
    chapter = getattr(ce, "chapter", None)
    if chapter is not None and getattr(chapter, "id", ""):
        try:
            from src.data import scene_marks
            return scene_marks.scope_of(project, chapter.id, chapter)
        except Exception:
            try:
                return project.find_chapter_with_scope(chapter.id)[0]
            except Exception:
                pass
    return getattr(project, "active_subproject_id", None) or None


def _texts(ce: Any) -> Dict[str, str]:
    """The open chapter's words as they are in the editor (maybe unsaved)."""
    chapter, editor = getattr(ce, "chapter", None), getattr(ce, "editor", None)
    if chapter is None or editor is None:
        return {}
    return {chapter.id: editor.toPlainText()}


def _manuscript_name(project: Any, scope: Optional[str]) -> str:
    try:
        ms = project.get_manuscript_for(scope)
        return getattr(ms, "title", "") or project.scope_label(scope)
    except Exception:
        return ""


# ── The preview ────────────────────────────────────────────────────────

class PreviewDialog(QDialog):
    """What will be brought in, before anything is. Accept to bring it in."""

    def __init__(self, parent: Any, project: Any, scope: Optional[str], src: ri.Source,
                 texts: Optional[Dict[str, str]] = None):
        super().__init__(parent)
        self.project, self.scope, self.src, self.texts = project, scope, src, texts or {}
        self.setWindowTitle(TITLE)
        from src.ui.ui_kit import DIALOG_MARGIN, GAP, main_button, section_header, text_style
        lay = QVBoxLayout(self)
        lay.setContentsMargins(DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN)
        lay.setSpacing(GAP)
        self.about = QLabel()
        self.about.setWordWrap(True)
        lay.addWidget(self.about)
        self.reader = QLineEdit(src.reader)
        row = QHBoxLayout()
        self.reader_label = QLabel("Whose notes:")
        row.addWidget(self.reader_label)
        self.reader.setPlaceholderText(ri.SOMEONE)
        self.reader.setToolTip("The reader's name, for the notes this file does not name. "
                               "Kept with the project only; it reaches no model.")
        row.addWidget(self.reader, 1)
        lay.addLayout(row)
        is_list = src.fmt != "docx"
        self.reader_label.setVisible(is_list)
        self.reader.setVisible(is_list)
        lay.addWidget(section_header("What will be brought in"))
        self.made = QLabel()
        self.made.setWordWrap(True)
        self.made.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(self.made)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setToolTip("The first notes, as the Feedback tab will show them")
        self.preview.setMinimumHeight(self.fontMetrics().lineSpacing() * 5)
        lay.addWidget(self.preview, 1)
        self.note = QLabel(_say(project, scope, "Nothing in the chapter's text changes: a "
                                "tracked change comes in as a suggestion you accept or decline "
                                "on the fix card."))
        self.note.setWordWrap(True)
        self.note.setStyleSheet(text_style("ink_soft"))
        lay.addWidget(self.note)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(self.cancel_btn)
        self.ok_btn = main_button("Import")
        self.ok_btn.setDefault(True)
        self.ok_btn.clicked.connect(self.accept)
        buttons.addWidget(self.ok_btn)
        lay.addLayout(buttons)
        self.plan: Optional[ri.Plan] = None
        self.reader.textChanged.connect(lambda _t: self.refresh())
        self.refresh()
        from src.ui.ui_kit import scroll_dialog
        scroll_dialog(self, 640, 600)

    def refresh(self) -> None:
        project, scope = self.project, self.scope
        self.plan = p = ri.plan(project, scope, self.src, self.texts, self.reader.text())
        what = {"docx": "Word file", "csv": "CSV list", "md": "Markdown list",
                "txt": "list of notes"}.get(self.src.fmt, "file")
        where = _manuscript_name(project, scope)
        self.about.setText(_say(project, scope, f"“{self.src.name}”, a {what}, into "
                                f"{where or 'the open manuscript'}."))
        readers = p.readers()
        lines: List[str] = []
        if readers:
            lines.append("<b>" + _esc(", ".join(f"{name} ({n})" for name, n in readers.items()))
                         + "</b>")
        placed = [(p.count("words"), "placed on their words"),
                  (p.count("chapter"), _say(project, scope, "on their chapter only")),
                  (p.count("page"), _say(project, scope, "on the chapter of their page (about "
                                         f"{ri.WORDS_A_PAGE} words a page)")),
                  (p.count("unplaced"), _say(project, scope, "not placed: listed for the whole "
                                             "manuscript"))]
        lines.append(" · ".join(f"{n} {words}" for n, words in placed if n) or "Nothing new.")
        changes, suggestions = p.count("changes"), p.count("suggestions")
        if changes:
            lines.append(f"{changes} tracked change{'s' if changes != 1 else ''}: "
                         f"{suggestions} suggestion{'s' if suggestions != 1 else ''} for the "
                         "fix card, one at a time"
                         + (" (the others' words are no longer in the text; kept as notes)"
                            if any(n["kind"] == rn.CHANGE and not n.get("before")
                                   for _c, n in p.notes) else "") + ".")
        if p.repeated:
            lines.append(f"{p.repeated} already brought in before: left out.")
        if p.before is not None and not p.notes:
            from src.ui.feedback_sources import when_words
            lines.append(f"This file was brought in {when_words(p.before.get('when', ''))}; "
                         "there is nothing new in it.")
        self.made.setText("<br>".join(lines))
        self.preview.setPlainText("\n".join(_preview_line(project, scope, c, n)
                                            for c, n in p.notes[:PREVIEW_NOTES])
                                  + (f"\n… and {len(p.notes) - PREVIEW_NOTES} more"
                                     if len(p.notes) > PREVIEW_NOTES else ""))
        self.ok_btn.setEnabled(bool(p.notes))
        self.ok_btn.setToolTip(f"Bring in {len(p.notes)} note{'s' if len(p.notes) != 1 else ''}"
                               " (the text is not changed)" if p.notes
                               else "Nothing new to bring in")


def _chapter_name(project: Any, scope: Optional[str], cid: Optional[str]) -> str:
    if not cid:
        return _say(project, scope, "Whole manuscript")
    ms = project.get_manuscript_for(scope)
    for n, ch in enumerate(getattr(ms, "chapters", None) or [], 1):
        if ch.id == cid:
            word = _say(project, scope, "Chapter")
            return f"{word} {getattr(ch, 'number', 0) or n}" + (
                f" “{ch.title}”" if getattr(ch, "title", "") else "")
    return ""


def _preview_line(project: Any, scope: Optional[str], cid: Optional[str],
                  n: Dict[str, Any]) -> str:
    where = _chapter_name(project, scope, cid)
    on = f" on “{_short(_plain(n.get('quote', '')), 50)}”" if n.get("place") == "words" \
        and n["kind"] != rn.CHANGE else ""
    what = ("suggests a change: " if n["kind"] == rn.CHANGE else "") + _short(n.get("text", ""),
                                                                              120)
    return f"{where} · {n['reader']}{on}: {what}"


def start(parent: Any, project: Any, scope: Optional[str] = None, ce: Any = None,
          path: str = "") -> Optional[int]:
    """Choose a file, show the preview, and on Import keep its notes.
    How many were brought in, or None when nothing was."""
    if project is None:
        return None
    if not getattr(project, "project_path", None):
        tell(parent, UNSAVED)
        return None
    scope = scope if scope is not None or ce is None else _scope_of(project, ce)
    if project.get_manuscript_for(scope) is None:
        return None
    path = path or pick_file(parent)
    if not path:
        return None
    with pk.as_manuscript(project, scope):
        words = [pk.word(project, "chapter")]
    try:
        src = ri.read_file(path, words)
    except ri.ReaderFileError as e:
        tell(parent, str(e))
        return None
    dlg = PreviewDialog(parent, project, scope, src, _texts(ce))
    try:
        if not run_dialog(dlg):
            return None                          # Cancel: nothing has changed
        dlg.refresh()
        plan = dlg.plan
    finally:
        dlg.deleteLater()
    if plan is None or not plan.notes:
        return None
    added = ri.bring_in(project, scope, plan)
    if added is None:
        tell(parent, "The readers' comments could not be saved beside the project, so "
                     "nothing was brought in.")
        return None
    refresh_all()
    readers = plan.readers()
    suggestions = plan.count("suggestions")
    from src.ui import notify
    notify.done(parent, TITLE, _say(project, scope, (
        f"Brought in {added} note{'s' if added != 1 else ''} from "
        + ", ".join(readers) + ": in the side panel's Feedback tab, under From readers."
        + (f" {suggestions} suggested change{'s' if suggestions != 1 else ''} wait on the "
           "fix card (Feedback ▸ From readers ▸ Go through them); the text has not changed."
           if suggestions else " The text has not changed."))))
    return added


def start_from_window(mw: Any) -> Optional[int]:
    """File ▸ Import Readers' Comments…: into the manuscript open in Write."""
    try:
        project = getattr(mw, "current_project", None)
        me = getattr(mw, "manuscript_editor", None)
        ce = getattr(me, "current_chapter_editor", None) if me is not None else None
        added = start(mw, project, None if ce is not None else _scope_of(project), ce)
        if added and ce is not None and getattr(ce, "feedback_widget", None) is not None:
            ce._show_right_panel(getattr(ce, "readers_view", None) or ce.feedback_widget)   # E.4
        return added
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[readers] {e}")
        return None


def add_to_file_menu(mw: Any, menu: Any) -> Any:
    """The call line in ``MainWindow._create_menu_bar``: after Export
    Chapter / Book… (File had no Import group to join)."""
    from PyQt6.QtGui import QAction
    act = QAction(ENTRY, mw)
    act.setToolTip(ENTRY_TIP)
    act.triggered.connect(lambda _=False: start_from_window(mw))
    menu.addAction(act)
    mw._readers_import_action = act
    return act


# ── The fix card (3.2's Next fixes) ────────────────────────────────────

CHECK = "reader"                 # every reader's suggestion on the card: not a check, not counted
CARD_ITEM = "A reader's suggestion"   # the entry's label: no name (it reaches the sweep's record)


def is_reader(entry: Any) -> bool:
    return str(getattr(entry, "check", "") or "") == CHECK


def _card_list(project: Any, scope: Optional[str], cid: str, text: str):
    """(entries, fixes) for the chapter's suggested changes still to decide,
    in order; ones whose sentence is no longer in the text are left out."""
    from src.ai import fix_queue, readiness as rd
    from src.ai.companion import Fix, FixOption
    data = rn.read(project)
    entries, fixes = [], {}
    for n in rn.notes_for(data, scope, cid):
        before = str(n.get("before") or "")
        if n.get("kind") != rn.CHANGE or not before or n.get("dismissed") \
                or n.get("state") or before not in text:
            continue
        at = text.find(before, max(0, int(n.get("offset") or 0) - 200))
        at = at if at >= 0 else text.find(before)
        item = rd.Item(start=at, end=at + len(before), text=before[:200],
                       reason=str(n.get("text") or ""), kind="reader_change",
                       key=f"{CHECK}:{n.get('id')}")
        entry = fix_queue.Entry(CHECK, CARD_ITEM, "", "", item)
        fix = Fix(text=f"Suggested by {n.get('reader') or ri.SOMEONE} — {n.get('text', '')}",
                  excerpt=before[:80], paragraph=-1, sentence=before, kind="reader",
                  options=[FixOption(str(n.get("after") or ""), by_ai=False)])
        fix._asked = True                        # no model rewrites: a reader's own words
        entries.append(entry)
        fixes[entry.key] = fix
    entries.sort(key=lambda e: e.item.start)
    return entries, fixes


def go_through(ce: Any) -> int:
    """The open chapter's suggested changes on the Companion's card; how many."""
    companion = getattr(ce, "companion", None)
    project, chapter = getattr(ce, "project", None), getattr(ce, "chapter", None)
    if companion is None or project is None or chapter is None:
        return 0
    entries, fixes = _card_list(project, _scope_of(project, ce), chapter.id,
                                ce.editor.toPlainText())
    if not entries:
        return 0
    queue = companion.queue
    queue.show_list(entries, CARD_LABEL, fixes)
    ce._show_right_panel(companion.panel)
    companion.panel.open_section("fixes")
    return len(entries)


def dress_card(queue: Any, entry: Any) -> None:
    """The call line in ``Queue.show``: "Not a problem" reads Decline for a
    reader's suggestion (and back again for anything else)."""
    try:
        from src.ui.next_fixes import DISMISS_SHORT
        from src.ui.ui_kit import full_text, short_label
        card = queue.card
        btn = card.dismiss_btn
        if not hasattr(card, "_not_a_problem_tip"):
            card._not_a_problem_tip = btn.toolTip()
        if is_reader(entry):
            card.more_btn.setVisible(False)       # Suggestions would send its words to a model
            btn.setText(DECLINE)
            short_label(btn, None)                # short enough as it is
            btn.setToolTip("Decline the reader's suggestion: the text stays as it is. It is "
                           "kept in the Feedback tab as declined (Bring back there).")
        elif full_text(btn) != NOT_A_PROBLEM:
            btn.setText(NOT_A_PROBLEM)
            short_label(btn, DISMISS_SHORT)       # LF.13: in a narrow panel
            btn.setToolTip(card._not_a_problem_tip)
    except Exception as e:                       # noqa: BLE001
        print(f"[readers] {e}")


def _note_id(entry: Any) -> str:
    return str(entry.item.key)[len(CHECK) + 1:]


def _queue_where(queue: Any):
    cc = queue.cc
    return cc.project, _scope_of(cc.project, cc.ce)


def entry_done(queue: Any, entry: Any) -> None:
    """A suggestion accepted on the card (or made with More options…)."""
    if entry is None or not is_reader(entry):
        return
    try:
        project, scope = _queue_where(queue)
        rn.set_state(project, scope, _note_id(entry), rn.ACCEPTED)
        refresh_all()
    except Exception as e:                       # noqa: BLE001
        print(f"[readers] {e}")


def queue_dismiss(queue: Any, entry: Any) -> bool:
    """Decline on the card: remembered; the text stays. True when handled."""
    if not is_reader(entry):
        return False
    try:
        project, scope = _queue_where(queue)
        rn.set_state(project, scope, _note_id(entry), rn.DECLINED)
        if entry in queue.entries:
            at = queue.entries.index(entry)
            queue.entries.pop(at)
            queue.fixes.pop(entry.key, None)
            if at < queue.index:
                queue.index -= 1
        queue.show()
        rest = queue.card.status.text() if queue.card.fix is not None else ""
        queue.card.status.setText("Declined: the text stays as it is (kept in the Feedback "
                                  "tab as declined)." + (" · " + rest if rest else ""))
        refresh_all()
    except Exception as e:                       # noqa: BLE001
        print(f"[readers] {e}")
    return True


# ── Readers, in the Feedback tab ───────────────────────────────────────

def _stamp(here: List[Dict[str, Any]], whole: List[Dict[str, Any]], say: Any) -> Any:
    """What the notes' cards are drawn from, by value (SP.9, as
    ``feedback_stamp`` is for the headings above): they are kept while this is
    the same. None: draw them whatever they were. A note's id and where its
    words were are not shown; a click reads them from ``ReadersView.shown``."""
    from PyQt6.QtWidgets import QApplication
    from src.ui import theme
    from src.ui.feedback_sources import when_words
    try:
        lists = tuple((len(notes), tuple(
            (*(str(n.get(k) or "") for k in ("reader", "kind", "place", "page", "state", "text",
                                             "quote", "before", "after")),
             when_words(str(n.get("when") or ""))) for n in notes[:MAX_SHOWN]))
            for notes in (here, whole))
        words = tuple(say(w) for w in ("Nothing from readers on this chapter.",
                                       "For the whole manuscript (not placed)"))
        return lists, words, theme.active_name(), QApplication.font().toString()
    except Exception as e:                       # not sure: draw them
        print(f"[readers] stamp: {e}")
        return None


class ReadersView(QWidget):
    """Under the Feedback tab's other headings: what readers said about the
    open chapter and the whole manuscript, and the import link."""

    def __init__(self, ce: Any, parent: Optional[QWidget] = None):
        super().__init__(parent)
        from src.ui.ui_kit import CollapsibleSection, text_style
        self.ce = ce
        from PyQt6.QtWidgets import QSizePolicy        # never squeezed: the tab scrolls instead
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self.shown: List[Dict[str, Any]] = []
        self._drawn: Any = None                  # what the cards were built from (SP.9)
        self.reader = EVERYONE
        self._undo: List[str] = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 0)
        lay.setSpacing(2)
        self.section = CollapsibleSection(HEADING, "feedback_readers")
        self.section.header.setToolTip("Click to open or close. What readers sent back, "
                                       "brought in with Import readers' comments….")
        self.section.set_open(not _closed())
        self.section.toggled.connect(lambda _k, c: _remember(c))
        self.section.setVisible(False)
        body = self.section.body_layout
        body.setSpacing(4)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.filter = QComboBox()
        self.filter.setToolTip("Show every reader's notes, or one reader's")
        self.filter.currentIndexChanged.connect(self._filtered)
        row.addWidget(self.filter, 1)
        body.addLayout(row)
        self.actions = QLabel()
        self.actions.setWordWrap(True)
        self.actions.setTextFormat(Qt.TextFormat.RichText)
        self.actions.setStyleSheet("font-size: 11px;")
        self.actions.linkActivated.connect(self._link)
        body.addWidget(self.actions)
        self.items_layout = body                  # the notes go straight in (wrapping labels
        self._items: List[QWidget] = []           # keep their height in a nested widget's stead)
        lay.addWidget(self.section)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.RichText)
        self.status.setStyleSheet(text_style("accent_ink", 10, grey=True))
        self.status.setVisible(False)
        self.status.linkActivated.connect(self._link)
        lay.addWidget(self.status)
        self.import_link = QLabel(f"<a href='import'>{_esc(ENTRY)}</a>")
        self.import_link.setTextFormat(Qt.TextFormat.RichText)
        self.import_link.setToolTip(ENTRY_TIP)
        self.import_link.setStyleSheet(text_style("ink_soft", 10) + "padding-top: 4px;")
        self.import_link.linkActivated.connect(self._link)
        lay.addWidget(self.import_link)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self.refresh)
        _VIEWS.add(self)

    def showEvent(self, event) -> None:          # noqa: N802
        super().showEvent(event)
        self.refresh()

    def refresh_later(self) -> None:
        try:
            if self.isVisible():
                self._timer.start()
        except RuntimeError:                     # deleted meanwhile
            pass

    def _where(self):
        project = getattr(self.ce, "project", None)
        return project, _scope_of(project, self.ce) if project is not None else None

    def refresh(self) -> None:
        try:
            self._refresh()
        except Exception as e:                   # never escape a slot
            print(f"[readers] {e}")

    def _refresh(self) -> None:
        project, scope = self._where()
        data = rn.read(project) if project is not None else {}
        notes = rn.every_note(data, scope) if data else []
        self.section.setVisible(bool(notes))
        self.import_link.setEnabled(bool(getattr(project, "project_path", "")))
        if not notes:
            self.shown = []
            return
        readers = rn.readers(data, scope)
        self.filter.blockSignals(True)
        self.filter.clear()
        self.filter.addItem(f"Every reader ({sum(readers.values())})", EVERYONE)
        for name, n in readers.items():
            self.filter.addItem(f"{name} ({n})", name)
        at = self.filter.findData(self.reader)
        if at < 0:
            self.reader, at = EVERYONE, 0
        self.filter.setCurrentIndex(at)
        self.filter.blockSignals(False)
        self.filter.setVisible(len(readers) > 1)
        chapter = getattr(self.ce, "chapter", None)
        cid = getattr(chapter, "id", "") or ""
        text = self.ce.editor.toPlainText() if getattr(self.ce, "editor", None) else ""

        def mine(n):
            return self.reader == EVERYONE or str(n.get("reader") or "") == self.reader
        here = [n for n in rn.notes_for(data, scope, cid) if mine(n)]
        whole = [n for n in rn.unplaced(data, scope) if mine(n)]
        shown_here = [n for n in here if not n.get("dismissed")]
        shown_whole = [n for n in whole if not n.get("dismissed")]
        self.section.set_count(len(shown_here) + len(shown_whole))
        entries, _fixes = _card_list(project, scope, cid, text) if cid else ([], {})
        if self.reader != EVERYONE:
            ids = {f"{CHECK}:{n.get('id')}" for n in here}
            entries = [e for e in entries if e.item.key in ids]
        links = []
        if entries:
            links.append(f"{len(entries)} suggested change{'s' if len(entries) != 1 else ''} "
                         "here · <a href='card'>Go through them on the fix card</a>")
        gone = [n for _c, n in notes if n.get("dismissed") and mine(n)]
        if gone:
            links.append(f"{len(gone)} dismissed · <a href='back-all'>Bring them back</a>")
        if self.reader != EVERYONE or len(readers) == 1:
            name = self.reader if self.reader != EVERYONE else next(iter(readers), "")
            if name:
                links.append(f"<a href='dismiss-reader'>Dismiss {_esc(name)}'s notes…</a>")
        self.actions.setText(" · ".join(links))
        self.actions.setVisible(bool(links))
        self.shown = shown_here[:MAX_SHOWN] + shown_whole[:MAX_SHOWN]     # what a click reads
        same = _stamp(shown_here, shown_whole, lambda words: _say(project, scope, words))
        if same is not None and same == self._drawn:
            return                                # as drawn: the labels keep their places
        self._drawn = None                        # until every card is there
        for w in self._items:
            self.items_layout.removeWidget(w)
            w.deleteLater()
        self._items = []
        from src.ui.feedback_sources import _note
        if not shown_here:
            self._put(_note(_esc(_say(project, scope, "Nothing from readers on this chapter."))))
        self._add(shown_here, text, 0)
        if shown_whole:
            head = KeptWords(_say(project, scope, "For the whole manuscript (not placed)")
                             + f" ({len(shown_whole)})")
            head.setStyleSheet("font-weight: 600; font-size: 11px; padding-top: 4px;")
            self._put(head)
            self._add(shown_whole, text, len(shown_here[:MAX_SHOWN]), whole=True)
        self._drawn = same

    def _add(self, notes: List[Dict[str, Any]], text: str, first: int,
             whole: bool = False) -> None:
        """``first``: the first one's place in ``self.shown``."""
        from src.ui.feedback_sources import _note
        for i, n in enumerate(notes[:MAX_SHOWN], first):
            self._put(self._label(n, i, text, whole))
        if len(notes) > MAX_SHOWN:
            self._put(_note(f"… and {len(notes) - MAX_SHOWN} more (choose one reader above "
                            "to see fewer)."))

    def _put(self, w: QWidget) -> None:
        self._items.append(w)
        self.items_layout.addWidget(w)

    def _label(self, n: Dict[str, Any], i: int, text: str, whole: bool) -> QLabel:
        from src.ui.feedback_sources import when_words
        from src.ui.ui_kit import PALETTE as c
        project, scope = self._where()
        kind = n.get("kind")
        what = {rn.COMMENT: "a comment", rn.NOTE: "a note",
                rn.CHANGE: "a suggested change"}.get(kind, "a note")
        place = n.get("place")
        where = ("on the words" if place == "words" else
                 _say(project, scope, "on this chapter") if place == "chapter" else
                 _say(project, scope, f"p. {n.get('page')} (about; on this chapter)")
                 if place == "page" else "")
        if whole and kind == rn.NOTE and n.get("page"):
            where = f"p. {n.get('page')}"
        state = {rn.ACCEPTED: "accepted", rn.DECLINED: "declined"}.get(n.get("state", ""), "")
        head = " · ".join(x for x in (str(n.get("reader") or ri.SOMEONE), what, where, state,
                                      when_words(str(n.get("when") or ""))) if x)
        body = _esc(_short(str(n.get("text") or ""), 400))
        if kind == rn.CHANGE and n.get("before"):
            from src.ui.next_fixes import before_after
            body = (_esc(_short(str(n.get("text") or ""), 200)) + "<br>"
                    + before_after(str(n["before"]), str(n.get("after") or "")))
        elif n.get("quote") and place != "words":
            body += (f"<br><span style='color:{c['ink_soft']}'>“"
                     f"{_esc(_short(_plain(n['quote']), 120))}”</span>")
        links = []
        quote = str(n.get("quote") or n.get("before") or "")
        if place == "words" and quote:
            links.append(f"<a href='go:{i}'>Go to</a>")
        if state:
            links.append(f"<a href='back:{i}'>Bring back</a>")
        links.append(f"<a href='dismiss:{i}'>Dismiss</a>")
        label = KeptWords(
            f"<div style='color:{c['ink_soft']};font-size:10px'>{_esc(head)}</div>"
            f"<div style='color:{c['ink']}'>{body}</div>"
            f"<div style='font-size:11px'>{' · '.join(links)}</div>")
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                      | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
        label.setStyleSheet(f"QLabel {{ padding: 3px 2px 5px 2px; border-bottom: 1px solid "
                            f"{c['border']}; font-size: 11px; }}")
        label.setAccessibleName(f"{HEADING}: {n.get('reader') or ri.SOMEONE}, {what}")
        label.setAccessibleDescription(str(n.get("text") or ""))
        if quote:
            label.setToolTip(_short(quote, 300))
        label.linkActivated.connect(self._link)
        return label

    def _filtered(self, _i: int) -> None:
        self.reader = self.filter.currentData() or EVERYONE
        self.refresh()

    def _link(self, href: str) -> None:
        try:
            self._act(href)
        except Exception as e:                   # never escape a slot
            print(f"[readers] {e}")

    def _act(self, href: str) -> None:
        what, _, arg = href.partition(":")
        project, scope = self._where()
        if what == "import":
            win = self.window()
            start(win, project, scope, self.ce)
            return
        if what == "card":
            if not go_through(self.ce):
                self._say(_say(project, scope, "No suggested changes left in this chapter."))
            return
        if what == "back-all":
            data = rn.read(project)
            self._undo = []
            rn.dismiss(project, scope, [n.get("id") for _c, n in rn.every_note(data, scope)
                                        if self.reader == EVERYONE
                                        or n.get("reader") == self.reader], dismissed=False)
            self._say("Brought back.")
            refresh_all()
            return
        if what == "undo":
            if self._undo and rn.dismiss(project, scope, self._undo, dismissed=False):
                self._undo = []
                self._say("Brought back.")
            refresh_all()
            return
        if what == "dismiss-reader":
            name = self.reader if self.reader != EVERYONE else next(
                iter(rn.readers(rn.read(project), scope)), "")
            count = rn.readers(rn.read(project), scope).get(name, 0)
            if not name or not ask(self, "Dismiss notes?", _say(
                    project, scope, f"Dismiss {name}'s {count} note{'s' if count != 1 else ''} "
                    "in this manuscript?\n\nThey are hidden from the Feedback tab and the fix "
                    "card, and kept with the project: From readers ▸ Bring them back shows "
                    "them again.")):
                return
            self._undo = rn.dismiss_reader(project, scope, name)
            self.reader = EVERYONE
            refresh_all()
            self._say(f"Dismissed {len(self._undo)} of {_esc(name)}'s notes. "
                      "<a href='undo'>Undo</a>")
            return
        n = self.shown[int(arg)]
        if what == "go":
            from src.ui import feedback_sources as fs
            passage = str(n.get("before") or n.get("quote") or "")
            offset = n.get("offset")
            if not fs.go_to(self.ce, passage, int(offset) if isinstance(offset, int) else -1):
                self._say(_say(project, scope, "Those words are no longer in the chapter."))
        elif what == "dismiss":
            self._undo = rn.dismiss(project, scope, [n.get("id")])
            refresh_all()
            self._say("Dismissed. <a href='undo'>Undo</a>")
        elif what == "back":
            rn.set_state(project, scope, str(n.get("id")), "")
            refresh_all()

    def _say(self, message: str) -> None:
        self.status.setText(message or "")
        self.status.setVisible(bool(message))


def refresh_all() -> None:
    for view in list(_VIEWS):
        try:
            view.refresh()
        except RuntimeError:                     # deleted meanwhile
            pass


def _closed() -> bool:
    try:
        from src.ui.ui_kit import _settings
        return str(_settings().value(CLOSED_KEY) or "") == "1"
    except Exception:
        return False


def _remember(collapsed: bool) -> None:
    try:
        from src.ui.ui_kit import _settings
        s = _settings()
        s.setValue(CLOSED_KEY, "1" if collapsed else "")
        s.sync()
    except Exception as e:
        print(f"[readers] fold not remembered: {e}")


def install(ce: Any, fw: Any) -> Optional[ReadersView]:
    """The call line in ``feedback_sources.install``: under the other
    headings of the Feedback tab."""
    try:
        view = ReadersView(ce)
        fw.sources_layout.addWidget(view)
        ce.readers_view = view
        return view
    except Exception as e:                       # the Feedback tab stays as it was
        print(f"[readers] not added: {e}")
        return None
