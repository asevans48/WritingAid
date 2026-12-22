"""Pointing text at a source, on the Write screen (piece F.7).

For a true story (``source_links.applies``: Journalism, Editorial series,
or a project ticked "A true story"):

* **Link:** highlight a quote or a claim, right-click ▸ **🔗 Source** ▸ and
  choose the source, or **＋ New source…** (its name and kind; the rest is
  filled in on Revise ▸ Attributions). The link is one of the chapter's
  annotations (``source_links``), so it shows on the Attributions screen
  as before, with a mark in the margin.
* **Drawn quietly:** the linked words get a faint tint and a thin line
  under them (``draw``, one call line in the editor's highlighter).
* **Opened:** right-click inside the linked words ▸ 🔗 Source ▸ **Open
  “Maria Ortiz”** (or click the mark in the margin) shows the source's
  page on Revise ▸ Attributions; **Unlink** takes the link off, the words
  stay.
* **Follows the text:** while the chapter is open each link holds a text
  cursor over its words (``attach``), which Qt moves as the writer types
  around and inside them. On save (``settle``) each link takes the words
  it now covers; deleted words take their link with them, quietly.

**Any other project** sees none of this: ``attach`` keeps nothing, ``draw``
returns at once, the right-click gains nothing and ``settle`` does not
touch the chapter.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtGui import QColor, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel,
                             QLineEdit, QMenu, QVBoxLayout)

from src.data import source_links as sl
from src.data import sources_store as store
from src.ui.theme import paper as _paper  # colours on the page (N.6)

MENU = "🔗 Source"
POINT_AT = "Point the highlight at:"
NEW = "＋ New source…"
OPEN = "Open"
UNLINK = "Unlink"
WHAT = ("Point a quote or a claim at where it came from. The link is kept with the "
        "text; the source's details stay on this computer.")
_ATTR = "_source_anchors"


def _project(ce: Any) -> Any:
    return getattr(ce, "project", None)


def _say(project: Any, text: str) -> str:
    try:
        from src.models import project_kind as pk
        return _cite(project, pk.say(project, text))
    except Exception:
        return text


def _cite(project: Any, text: str) -> str:
    """Z.11b: "source" in the kind's word ("🔗 Cite", "＋ New reference…" for a paper)."""
    try:
        from src.ui import source_words
        return source_words.say(project, text)
    except Exception:
        return text


def _safe(fn, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[source links] {e}")
        return None


def _q(text: str, i: int) -> int:
    from src.ai.passage_critique import py_to_qt_index
    return py_to_qt_index(text, i)


def _p(text: str, i: int) -> int:
    from src.ai.passage_critique import qt_to_py_index
    return qt_to_py_index(text, i)


# ── The live anchors ───────────────────────────────────────────────────

def anchors(ce: Any) -> Dict[str, QTextCursor]:
    a = getattr(ce, _ATTR, None)
    if a is None:
        a = {}
        setattr(ce, _ATTR, a)
    return a


def _highlighter(ce: Any):
    return getattr(getattr(ce, "editor", None), "writing_highlighter", None)


def attach(ce: Any) -> int:
    """After the chapter's text is put in the editor: a cursor over each
    link's words. Returns how many were found (0 for any other project)."""
    a = anchors(ce)
    a.clear()
    hl = _highlighter(ce)
    if hl is not None:
        setattr(hl, _ATTR, a)
    chapter = getattr(ce, "chapter", None)
    if not sl.applies(_project(ce)) or chapter is None:
        return 0
    editor = ce.editor
    doc = editor.document()
    text = editor.toPlainText()
    for link in sl.links_in(chapter):
        span = sl.find(text, link.content, link.line_number)
        if span is not None:
            a[link.id] = _cursor_over(doc, text, *span)
    _watch(ce)
    return len(a)


def _cursor_over(doc, text: str, start: int, end: int) -> QTextCursor:
    cur = QTextCursor(doc)
    cur.setPosition(_q(text, start))
    cur.setPosition(_q(text, end), QTextCursor.MoveMode.KeepAnchor)
    return cur


def _watch(ce: Any) -> None:
    """When the whole text is put in again (a restore, a rewrite of the
    chapter), the cursors collapse: find the words again."""
    doc = ce.editor.document()
    if doc.property("source_links_watched"):     # on the document itself: Python's object for it does not last
        return
    doc.setProperty("source_links_watched", True)

    def changed(position: int, removed: int, added: int) -> None:
        if position == 0 and removed > 0 and added >= ce.editor.document().characterCount() - 1:
            QTimer.singleShot(0, lambda: _safe(_reattach, ce))
    from src.ui.kept import kept
    doc.contentsChange.connect(kept(ce, changed))


def _alive(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is not None and not sip.isdeleted(obj)
    except Exception:
        return obj is not None


def _reattach(ce: Any) -> None:
    if not _alive(ce) or not sl.applies(_project(ce)):     # the window closed meanwhile
        return
    live = live_spans(ce)
    lost = [k for k, v in live.items() if v is None]
    if lost or (anchors(ce) == {} and sl.links_in(ce.chapter)):
        attach(ce)
        hl = _highlighter(ce)
        if hl is not None:
            hl.rehighlight()


def live_spans(ce: Any) -> Dict[str, Optional[Tuple[int, int]]]:
    """Link id → (start, end) in the editor's text (Python indexes), or
    None where its words are gone."""
    text = ce.editor.toPlainText()
    out: Dict[str, Optional[Tuple[int, int]]] = {}
    for lid, cur in anchors(ce).items():
        s, e = cur.selectionStart(), cur.selectionEnd()
        out[lid] = (_p(text, s), _p(text, e)) if e > s else None
    return out


def settle(ce: Any) -> Dict[str, int]:
    """The save's call line, after the chapter's content is taken from the
    editor: each link takes the words it now covers (``source_links.settle``)."""
    project, chapter = _project(ce), getattr(ce, "chapter", None)
    if not sl.applies(project) or chapter is None or not sl.links_in(chapter):
        return {"kept": 0, "moved": 0, "dropped": 0}
    text = getattr(chapter, "content", "") or ""
    spans = {k: v for k, v in live_spans(ce).items() if v is not None}
    counts = sl.settle(project, chapter, text, spans)
    a = anchors(ce)
    keep = {l.id for l in sl.links_in(chapter)}
    for lid in list(a):
        if lid not in keep:
            a.pop(lid, None)
    doc = ce.editor.document()
    for link in sl.links_in(chapter):            # found again by its words (a cut and paste)
        if link.id not in spans:
            span = sl.find(text, link.content, link.line_number)
            if span is not None:
                a[link.id] = _cursor_over(doc, text, *span)
    if counts["dropped"] or counts["moved"]:
        _safe(ce._update_margin_annotations)
    return counts


# ── Drawing (the highlighter's call line) ──────────────────────────────

_FORMAT: list = []


def _format() -> QTextCharFormat:
    if not _FORMAT:
        from src.ui.ui_kit import PALETTE
        f = QTextCharFormat()
        f.setBackground(QColor(_paper("info_tint")))      # on the page (N.6)
        f.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)
        f.setUnderlineColor(QColor(_paper("info_border")))
        _FORMAT.append(f)
    return _FORMAT[0]


def draw(highlighter: Any, text: str) -> None:
    """Draw the linked words in this paragraph quietly (a true story only;
    any other paragraph is left exactly as drawn)."""
    a = getattr(highlighter, _ATTR, None)
    if not a or not text:
        return
    try:
        block = highlighter.currentBlock()
        b0 = block.position()
        b1 = b0 + max(0, block.length() - 1)
        add = _format()
        for cur in a.values():
            s, e = max(cur.selectionStart(), b0), min(cur.selectionEnd(), b1)
            for pos in range(s - b0, e - b0):
                f = highlighter.format(pos)
                f.merge(add)
                highlighter.setFormat(pos, 1, f)
    except Exception as e:                       # drawing never breaks typing
        print(f"[source links] not drawn: {e}")


def _redraw_span(ce: Any, cur: QTextCursor) -> None:
    hl = _highlighter(ce)
    if hl is None:
        return
    doc = ce.editor.document()
    block = doc.findBlock(cur.selectionStart())
    last = doc.findBlock(cur.selectionEnd())
    while block.isValid():
        hl.rehighlightBlock(block)
        if block == last:
            break
        block = block.next()


def forget(main_window_or_me: Any, ids) -> None:
    """Links taken off elsewhere (a source deleted on Attributions): the
    open chapter stops drawing them. The other links keep their places."""
    try:
        me = getattr(main_window_or_me, "manuscript_editor", main_window_or_me)
        ce = getattr(me, "current_chapter_editor", None)
        if ce is None:
            return
        for lid in ids:
            cur = anchors(ce).pop(lid, None)
            if cur is not None:
                _redraw_span(ce, cur)
        _safe(getattr(ce, "_update_margin_annotations", lambda: None))
    except Exception as e:
        print(f"[source links] {e}")


def redraw(main_window_or_me: Any) -> None:
    """The kind (or the true-story tick) changed: the open chapter's links
    are drawn, or plain again."""
    try:
        me = getattr(main_window_or_me, "manuscript_editor", main_window_or_me)
        ce = getattr(me, "current_chapter_editor", None)
        if ce is None:
            return
        if anchors(ce) and getattr(ce, "chapter", None) is not None:
            spans = {k: v for k, v in live_spans(ce).items() if v is not None}
            if spans:                            # the places the writer gave them stay
                sl.settle(_project(ce), ce.chapter, ce.editor.toPlainText(), spans, force=True)
        attach(ce)
        hl = _highlighter(ce)
        if hl is not None:
            hl.rehighlight()
    except Exception as e:
        print(f"[source links] not redrawn: {e}")


# ── Linking and unlinking (annotations; the text is never changed) ─────

def _changed(ce: Any) -> None:
    for name in ("_update_margin_annotations",):
        _safe(getattr(ce, name, lambda: None))
    for sig in ("content_changed", "annotations_changed"):
        s = getattr(ce, sig, None)
        if s is not None:
            s.emit()


def selection_span(ce: Any, cursor: Optional[QTextCursor] = None) -> Optional[Tuple[int, int]]:
    """The highlight as (start, end) Python indexes, spaces at its ends left
    out; None when nothing (or only spaces) is highlighted."""
    cur = cursor if cursor is not None else ce.editor.textCursor()
    if not cur.hasSelection():
        return None
    text = ce.editor.toPlainText()
    s, e = _p(text, cur.selectionStart()), _p(text, cur.selectionEnd())
    while s < e and text[s].isspace():
        s += 1
    while e > s and text[e - 1].isspace():
        e -= 1
    return (s, e) if e > s else None


def link(ce: Any, sid: str, cursor: Optional[QTextCursor] = None) -> Optional[Any]:
    """Point the highlighted words at the source ``sid``."""
    project, chapter = _project(ce), getattr(ce, "chapter", None)
    source = store.get(project, sid) if sid else None
    span = selection_span(ce, cursor)
    if chapter is None or source is None or span is None:
        return None
    text = ce.editor.toPlainText()
    if span[1] - span[0] > sl.MAX_QUOTE:
        _status(ce, f"Highlight a quote or a claim (up to {sl.MAX_QUOTE:,} characters) "
                    "to point at a source.")
        return None
    for lid, (s, e) in ((k, v) for k, v in live_spans(ce).items() if v):
        other = next((l for l in sl.links_in(chapter) if l.id == lid), None)
        if other is not None and other.referenced_id == sid and (s, e) == span:
            return other                          # already pointed at it
    ann = sl.make(chapter, source, text[span[0]:span[1]], sl.line_of(text, span[0]))
    cur = _cursor_over(ce.editor.document(), text, *span)
    anchors(ce)[ann.id] = cur
    hl = _highlighter(ce)
    if hl is not None and getattr(hl, _ATTR, None) is not anchors(ce):
        setattr(hl, _ATTR, anchors(ce))
    _watch(ce)
    _redraw_span(ce, cur)
    _changed(ce)
    _status(ce, f"Linked to “{store.shown_name(source)}”.")
    return ann


def unlink(ce: Any, lid: str) -> bool:
    chapter = getattr(ce, "chapter", None)
    if chapter is None:
        return False
    cur = anchors(ce).pop(lid, None)
    n = sl.remove(chapter, [lid])
    if cur is not None:
        _redraw_span(ce, cur)
    if n:
        _changed(ce)
    return bool(n)


def links_at(ce: Any, position: Optional[QPoint] = None,
             cursor: Optional[QTextCursor] = None) -> list:
    """The links under the click (or overlapping the highlight)."""
    chapter = getattr(ce, "chapter", None)
    if chapter is None or not anchors(ce):
        return []
    cur = cursor if cursor is not None else ce.editor.textCursor()
    if cur.hasSelection():
        lo, hi = cur.selectionStart(), cur.selectionEnd()
    else:
        at = (ce.editor.cursorForPosition(position).position() if position is not None
              else cur.position())
        lo = hi = at
    by_id = {l.id: l for l in sl.links_in(chapter)}
    out = []
    for lid, c in anchors(ce).items():
        s, e = c.selectionStart(), c.selectionEnd()
        if e > s and (s <= lo < e or s < hi <= e or (lo <= s and e <= hi)) and lid in by_id:
            out.append(by_id[lid])
    return out


def new_source_and_link(ce: Any, name: str, kind: str = "person",
                        cursor: Optional[QTextCursor] = None) -> Optional[Any]:
    """＋ New source… once its box is answered."""
    project = _project(ce)
    if selection_span(ce, cursor) is None:
        return None
    source = store.add(project, name, kind)
    if source is None:
        _status(ce, "The sources list could not be saved (see the notice); nothing was linked.")
        return None
    return link(ce, source["id"], cursor)


class NewSourceBox(QDialog):
    """＋ New source…: its name and kind (the rest is on its page)."""

    def __init__(self, parent=None, quote: str = ""):
        super().__init__(parent)
        self.setWindowTitle(_cite(_project(parent), "New source"))   # Z.11b
        lay = QVBoxLayout(self)
        quote = quote.strip().strip("“”\"'‘’ ,")
        if quote:
            shown = quote if len(quote) <= 90 else quote[:89].rstrip() + "…"
            q = QLabel(f"For the highlight: “{shown}”")
            q.setWordWrap(True)
            lay.addWidget(q)
        form = QFormLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Maria Ortiz; or the report's title")
        form.addRow("Name", self.name_edit)
        self.kind_combo = QComboBox()
        for t in store.TYPES:
            self.kind_combo.addItem(store.TYPE_WORDS[t], t)
        self.kind_combo.setProperty("kind_words_meant", True)   # Z.12: "Book" is a kind of source
        form.addRow("Kind", self.kind_combo)
        lay.addLayout(form)
        more = QLabel("Who or what it is, the date, how to reach it, whether it is on the "
                      "record and notes: on its page, Revise ▸ Attributions.")
        more.setWordWrap(True)
        lay.addWidget(more)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.ok = buttons.addButton("Link", QDialogButtonBox.ButtonRole.AcceptRole)
        self.ok.setEnabled(False)
        self.name_edit.textChanged.connect(lambda t: self.ok.setEnabled(bool(t.strip())))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        try:
            from src.ui.ui_kit import scroll_dialog
            hint = self.sizeHint()
            scroll_dialog(self, max(460, hint.width()), hint.height() + 24)
        except Exception:
            pass

    def answer(self) -> Tuple[str, str]:
        return self.name_edit.text().strip(), self.kind_combo.currentData() or "person"


def ask_new(ce: Any, cursor: Optional[QTextCursor] = None) -> Optional[Any]:
    span = selection_span(ce, cursor)
    if span is None:
        return None
    text = ce.editor.toPlainText()
    box = NewSourceBox(ce, " ".join(text[span[0]:span[1]].split()))
    if box.exec() != QDialog.DialogCode.Accepted:
        return None
    name, kind = box.answer()
    if not name:
        return None
    return new_source_and_link(ce, name, kind, cursor)


# ── Opening a source; going to a use ───────────────────────────────────

def _main_window(widget: Any) -> Any:
    w = widget.window() if hasattr(widget, "window") else None
    return w if w is not None and hasattr(w, "attributions_tab") else None


def open_source(widget: Any, sid: str) -> bool:
    """Show the source's page (Revise ▸ Attributions)."""
    mw = _main_window(widget)
    if mw is None or not sid:
        return False
    try:
        from src.ui import screen_groups
        screen_groups.show(mw, mw.attributions_tab)
        return bool(mw.attributions_tab.show_source(sid))
    except Exception as e:
        print(f"[source links] could not open the source: {e}")
        return False


def open_link(ce: Any, annotation: Any) -> bool:
    """The margin mark of a link opens its source (call line in the
    editor's ``_edit_annotation``); False for any other annotation."""
    if not sl.is_link(annotation) or not sl.applies(_project(ce)):
        return False
    return open_source(ce, annotation.referenced_id or "") or True


def select(ce: Any, lid: str) -> bool:
    """Highlight a link's words in the open chapter and bring them into view."""
    cur = anchors(ce).get(lid)
    if cur is None or not cur.hasSelection():
        link_ = next((l for l in sl.links_in(getattr(ce, "chapter", None)) if l.id == lid), None)
        text = ce.editor.toPlainText()
        span = sl.find(text, link_.content, link_.line_number) if link_ else None
        if span is None:
            return False
        cur = _cursor_over(ce.editor.document(), text, *span)
    ce.editor.setTextCursor(QTextCursor(cur))
    ce.editor.ensureCursorVisible()
    ce.editor.setFocus()
    return True


def go_to_use(main_window: Any, chapter_id: str, lid: str) -> bool:
    """Write, the chapter (in any manuscript), the linked words highlighted."""
    me = getattr(main_window, "manuscript_editor", None)
    if me is None:
        return False
    try:
        from src.ui import screen_groups
        screen_groups.show(main_window, me)
        if not me.open_chapter(chapter_id):
            return False
        ce = me.current_chapter_editor
        return ce is not None and select(ce, lid)
    except Exception as e:
        print(f"[source links] could not go to the text: {e}")
        return False


def _status(ce: Any, text: str) -> None:
    try:
        w = ce.window()
        bar = w.statusBar() if hasattr(w, "statusBar") else None
        if bar is not None:
            bar.showMessage(_say(_project(ce), text), 6000)
    except Exception:
        pass


# ── The right-click ────────────────────────────────────────────────────

def _short(text: str, n: int = 40) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def fill(ce: Any, menu: QMenu, position: Optional[QPoint] = None) -> QMenu:
    """The 🔗 Source entries, in ``menu``."""
    menu.clear()
    menu.setToolTipsVisible(True)
    project = _project(ce)
    cur = QTextCursor(ce.editor.textCursor())
    here = links_at(ce, position, cur)
    from src.ui import citation_ui; citation_ui.add_to_menu(ce, menu, cur)   # Z.13: a paper only
    if selection_span(ce, cur) is not None:
        head = menu.addAction(POINT_AT)
        head.setEnabled(False)
        linked = {l.referenced_id for l in here}
        for s in store.sources(project):
            act = menu.addAction(f"  {_short(store.shown_name(s))}")
            act.setCheckable(True)
            act.setChecked(s["id"] in linked)
            tip = " · ".join(x for x in (store.type_word(s), s.get("about", "")) if x)
            act.setToolTip(tip)
            act.triggered.connect(lambda _=False, i=s["id"], c=QTextCursor(cur): _safe(link, ce, i, c))
        add = menu.addAction(_cite(project, NEW))
        add.setToolTip("Add a person, a document, a link or a recording, and point the "
                       "highlight at it.")
        add.triggered.connect(lambda _=False, c=QTextCursor(cur): _safe(ask_new, ce, c))
        if here:
            menu.addSeparator()
    names = {s["id"]: store.shown_name(s) for s in store.sources(project)}
    for l in here:
        name = _short(names.get(l.referenced_id, l.referenced_name or _cite(project, "source")), 32)
        o = menu.addAction(f"{OPEN} “{name}”")
        o.setToolTip("Its page on Revise ▸ Attributions: its details and every place it is used.")
        o.triggered.connect(lambda _=False, i=l.referenced_id: _safe(open_source, ce, i))
        u = menu.addAction(f"{UNLINK} “{name}”")
        u.setToolTip(_cite(project, "Take the link off. The words stay as they are, and so "
                                    "does the source."))
        u.triggered.connect(lambda _=False, i=l.id: _safe(unlink, ce, i))
    return menu


def add_to_menu(ce: Any, menu: QMenu, position: Optional[QPoint] = None) -> Optional[QMenu]:
    """Right-click ▸ 🔗 Source ▸, with a highlight or on linked words (a
    true story only; nothing for any other project)."""
    if not sl.applies(_project(ce)):
        return None
    cur = ce.editor.textCursor()
    if selection_span(ce, cur) is None and not links_at(ce, position, cur):
        return None
    sub = menu.addMenu(_cite(_project(ce), MENU))
    sub.menuAction().setToolTip(_cite(_project(ce), WHAT))
    fill(ce, sub, position)
    return sub
