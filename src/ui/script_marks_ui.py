"""Speakers and cues on the Write screen (piece F.4).

For a **Video series** or a **Podcast** (``script_marks.applies``):

* **Drawn quietly.** Cues (``[B-ROLL: …]``) and speaker labels (``HOST:``)
  are drawn in the app's muted text colour, cues in italics, by the
  editor's highlighter (``draw``, one call line in ``enhanced_text_editor``).
  No check underlines them (``script_marks.drop_inside`` in the flag rules).
* **Added from the right-click and a key**, never a new button (rule 13):
  right-click ▸ More ▸ **🎬 Cue or speaker** ▸, the same menu at the text
  cursor with **Ctrl+Shift+K**, and in Insert ▾ (its own
  button, ``cue_btn``; LF.6). The menu has:

  - a cue at the cursor (Visual, B-roll, Music, Sound, Ad break, Note; a
    Video series also On-screen text and Graphic, G.3); with a few words
    highlighted on one line, they become the cue's text;
  - **Speaker ▸** for the paragraph at the cursor: Narrator, Host, Co-host,
    Guest and each character (People or Characters, so nothing is entered
    twice); **No speaker** takes the label off;
  - **Cue list (N) ▸**: each cue with its time and section (click goes to
    it), and **Copy cue list** (plain lines for the crew, the Studio or a
    spreadsheet);
  - **Who speaks…** (a Podcast, or a Video series with two or more
    speakers, G.6): each speaker's minutes and share (``talk_time_ui``);
  - **Two columns…** (a Video series, G.3): said beside shown
    (``script_columns_ui``).

  Every change is an ordinary edit at the cursor, so it is undone with
  Ctrl+Z and saved the normal way (rule 15).

**A Novel** sees none of this: ``draw`` returns at once, the menu entries
are not added (or hidden), and the key does nothing, as before.
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QAction, QColor, QFont, QKeySequence, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import QApplication, QMenu

from src.data import script_marks as sm
from src.ui.layout_words import WRITERS_WORDS

MENU = "🎬 Cue or speaker"
KEYS = "Ctrl+Shift+K"
SPEAKER_MENU = "Speaker"
NO_SPEAKER = "No speaker"
COPY = "Copy cue list"
WHAT = ("Mark what is not spoken (a cue: visual, B-roll, music, sound, ad break, note) "
        "or whose line it is. Read aloud, the minutes and the checks skip both.")


def _project(ce: Any) -> Any:
    return getattr(ce, "project", None)


def _say(project: Any, text: str) -> str:
    try:
        from src.models import project_kind as pk
        return pk.say(project, text)
    except Exception:
        return text


# ── Drawing (the highlighter's call line) ──────────────────────────────

def _formats():
    from src.ui.ui_kit import PALETTE
    colour = QColor(__import__("src.ui.theme", fromlist=["x"]).paper("text_muted"))   # on the page (N.6)
    cue = QTextCharFormat()
    cue.setForeground(colour)
    cue.setFontItalic(True)
    label = QTextCharFormat()
    label.setForeground(colour)
    label.setFontWeight(QFont.Weight.DemiBold)
    return cue, label


_FORMATS: list = []


def draw(highlighter: Any, text: str) -> None:
    """Draw ``text``'s cues and speaker labels in the quiet colour (a
    script only; a Novel's paragraph is left exactly as drawn)."""
    project = getattr(highlighter, "project", None)
    if not text or not sm.applies(project):
        return
    try:
        if not _FORMATS:
            _FORMATS.extend(_formats())
        cue_fmt, label_fmt = _FORMATS
        for k in sm.marks(project, text):
            if k.what == sm.HEADING:
                continue
            add = cue_fmt if k.what == sm.CUE else label_fmt
            for pos in range(k.start, k.end):
                f = highlighter.format(pos)
                f.merge(add)
                highlighter.setFormat(pos, 1, f)
    except Exception as e:                       # drawing never breaks typing
        print(f"[script marks] not drawn: {e}")


def redraw(main_window_or_me: Any) -> None:
    """The kind changed: draw the open chapter again."""
    try:
        me = getattr(main_window_or_me, "manuscript_editor", main_window_or_me)
        ce = getattr(me, "current_chapter_editor", None)
        hl = getattr(getattr(ce, "editor", None), "writing_highlighter", None)
        if hl is not None:
            hl.rehighlight()
    except Exception as e:
        print(f"[script marks] not redrawn: {e}")


# ── Editing at the cursor (the editor's own path: undoable, saved as usual) ──

def _cursor(ce: Any, position: Optional[QPoint] = None) -> QTextCursor:
    """The text cursor (its selection), or, for a right-click with no
    selection, the place that was clicked."""
    editor = ce.editor
    cur = editor.textCursor()
    if position is not None and not cur.hasSelection():
        cur = editor.cursorForPosition(position)
    return cur


def insert_cue(ce: Any, kind: str, cursor: Optional[QTextCursor] = None) -> bool:
    """A cue at the cursor. A highlight of a few words on one line becomes
    the cue's text; otherwise an empty cue is put in and the cursor left
    inside it, ready to type."""
    editor = ce.editor
    cur = QTextCursor(cursor) if cursor is not None else editor.textCursor()
    selected = cur.selectedText() if cur.hasSelection() else ""
    wrap = bool(selected.strip()) and not any(c in selected for c in " \n[]")
    kind = sm.canonical_kind(kind)
    takes_text = kind != "AD BREAK"
    cur.beginEditBlock()
    try:
        if wrap:
            text = sm.cue_text(kind, selected)
            cur.insertText(text)
            editor.setTextCursor(cur)
            return True
        if cur.hasSelection():
            cur.clearSelection()
        block = cur.block().text()
        at = cur.positionInBlock()
        before = block[:at]
        lead = "" if not before or before[-1].isspace() else " "
        text = f"{lead}[{kind}: ]" if takes_text else f"{lead}[{kind}]"
        tail = cur.block().text()[at:at + 1]
        trail = "" if not tail or tail.isspace() else " "
        cur.insertText(text + trail)
        if takes_text:
            cur.movePosition(QTextCursor.MoveOperation.Left, n=1 + len(trail))
        editor.setTextCursor(cur)
        return True
    finally:
        cur.endEditBlock()


def set_speaker(ce: Any, label: Optional[str], cursor: Optional[QTextCursor] = None) -> bool:
    """Give the paragraph at the cursor the speaker ``label`` ("HOST"), or
    take its label off (None). Only the label is changed."""
    from src.ai.passage_critique import py_to_qt_index
    project = _project(ce)
    editor = ce.editor
    cur = QTextCursor(cursor) if cursor is not None else editor.textCursor()
    block = cur.block()
    line = block.text()
    mark = sm.speaker_of(project, line)
    if mark is not None:
        start, end = mark.start, mark.end
        while end < len(line) and line[end] in " \t":
            end += 1
    else:
        start = end = len(line) - len(line.lstrip(" \t"))
    new = f"{label}: " if label else ""
    if line[start:end] == new:
        return False
    edit = QTextCursor(block)
    edit.setPosition(block.position() + py_to_qt_index(line, start))
    edit.setPosition(block.position() + py_to_qt_index(line, end),
                     QTextCursor.MoveMode.KeepAnchor)
    edit.insertText(new)
    return True


def go_to(ce: Any, cue: sm.Cue) -> None:
    """Select the cue in the text and bring it into view."""
    from src.ai.passage_critique import py_to_qt_index
    editor = ce.editor
    text = editor.toPlainText()
    end = text.find("]", cue.start)
    end = len(text) if end < 0 else end + 1
    cur = editor.textCursor()
    cur.setPosition(py_to_qt_index(text, cue.start))
    cur.setPosition(py_to_qt_index(text, end), QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cur)
    editor.ensureCursorVisible()
    editor.setFocus()


def copy_list(ce: Any) -> str:
    """The cue list on the clipboard (and returned)."""
    project = _project(ce)
    title = getattr(getattr(ce, "chapter", None), "title", "") or ""
    text = sm.cue_list_text(project, ce.editor.toPlainText(), title)
    try:
        QApplication.clipboard().setText(text)
    except Exception as e:
        print(f"[script marks] not copied: {e}")
    return text


# ── The menu ───────────────────────────────────────────────────────────

def fill(ce: Any, menu: QMenu, position: Optional[QPoint] = None) -> QMenu:
    """The Cue or speaker entries, in ``menu``."""
    menu.clear()
    menu.setToolTipsVisible(True)
    project = _project(ce)
    cur = _cursor(ce, position)
    selected = cur.selectedText() if cur.hasSelection() else ""
    wraps = bool(selected.strip()) and not any(c in selected for c in " \n[]")
    head = menu.addAction("Make the highlight a cue:" if wraps else "A cue at the cursor:")
    head.setEnabled(False)
    for kind in sm.menu_kinds(project):
        act = menu.addAction(f"  {sm.CUE_WORDS[kind]}")
        act.setToolTip(f"{sm.cue_text(kind, 'what' if kind != 'AD BREAK' else '')}: "
                       f"{sm.CUE_HINTS[kind]}. Not read aloud, not counted, not checked.")
        act.triggered.connect(lambda _=False, k=kind, c=QTextCursor(cur): _safe(insert_cue, ce, k, c))
    menu.addSeparator()

    speakers = menu.addMenu(SPEAKER_MENU)
    speakers.setToolTipsVisible(True)
    speakers.setProperty(WRITERS_WORDS, True)
    current = sm.speaker_of(project, cur.block().text())
    now = current.name.upper() if current is not None else ""
    for shown, label in sm.choices(project):
        act = speakers.addAction(shown)
        act.setCheckable(True)
        act.setChecked(now == label or (current is not None and current.name.lower()
                                        in (shown.lower(), label.lower())))
        act.setToolTip(f"Start this paragraph with “{label}:”.")
        act.triggered.connect(lambda _=False, l=label, c=QTextCursor(cur): _safe(set_speaker, ce, l, c))
    if current is not None:
        speakers.addSeparator()
        speakers.addAction(NO_SPEAKER).triggered.connect(
            lambda _=False, c=QTextCursor(cur): _safe(set_speaker, ce, None, c))

    from src.ui import talk_time_ui                   # G.6: who speaks, for how long
    talk_time_ui.add_to_menu(ce, menu)
    cues = sm.cue_list(project, ce.editor.toPlainText())
    listed = menu.addMenu(f"Cue list ({len(cues)})")
    listed.setToolTipsVisible(True)
    listed.setProperty(WRITERS_WORDS, True)
    if not cues:
        listed.addAction(_say(project, "No cues in this chapter yet")).setEnabled(False)
    for c in cues:
        words = c.body if len(c.body) <= 48 else c.body[:47].rstrip() + "…"
        act = listed.addAction(f"{c.time}  {c.label}" + (f": {words}" if words else ""))
        act.setToolTip((f"In “{c.section}”. " if c.section else "")
                       + f"Line {c.line}. Click to go to it.")
        act.triggered.connect(lambda _=False, cue=c: _safe(go_to, ce, cue))
    listed.addSeparator()
    copy = listed.addAction(COPY)
    copy.setToolTip("Put the list (time, kind, what, section) on the clipboard, to paste "
                    "anywhere.")
    copy.triggered.connect(lambda _=False: _safe(copy_list, ce))
    from src.ui import script_columns_ui              # G.3: said beside shown
    script_columns_ui.add_to_menu(ce, menu)
    return menu


def _safe(fn, *args) -> None:
    try:
        fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[script marks] {e}")


def add_to_menu(ce: Any, more: QMenu, position: Optional[QPoint] = None) -> Optional[QMenu]:
    """Right-click ▸ More ▸ 🎬 Cue or speaker ▸ (a script only)."""
    if not sm.applies(_project(ce)):
        return None
    sub = more.addMenu(MENU)
    sub.menuAction().setToolTip(f"{WHAT} ({KEYS})")
    fill(ce, sub, position)
    return sub


def add_to_insert(ce: Any, ribbon: Any) -> None:
    """The same menu on the ribbon's Insert page, hidden but in a script, so
    Insert ▾ has it only there (filled as it opens). It was under the 📝
    button's arrow until LF.6."""
    from PyQt6.QtWidgets import QToolButton
    from src.ui import write_ribbon as wr
    from src.ui.ui_kit import plain
    btn = QToolButton()
    btn.setText(f"{MENU} ▾")
    btn.setToolTip(f"{WHAT} ({KEYS})")
    btn.setAccessibleName("Cue or speaker")
    btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    plain(btn, 12, "3px 9px")
    sub = QMenu(MENU, btn)
    sub.setToolTipsVisible(True)
    sub.aboutToShow.connect(lambda: _safe(fill, ce, sub, None))
    btn.setMenu(sub)
    ribbon.add(wr.INSERT, btn)
    ce.cue_btn = btn

    def sync(_name: str = "") -> None:
        btn.setVisible(sm.applies(_project(ce)))
    ribbon.tab_shown.connect(lambda name: _safe(sync, name))
    _safe(sync)


def popup(ce: Any) -> Optional[QMenu]:
    """Ctrl+Shift+K: the menu at the text cursor (a script only)."""
    if not sm.applies(_project(ce)):
        return None
    editor = ce.editor
    menu = QMenu(editor)
    fill(ce, menu, None)
    rect = editor.cursorRect()
    ce._script_menu = menu                       # kept alive while it shows
    menu.popup(editor.viewport().mapToGlobal(rect.bottomLeft()))
    return menu


def install(ce: Any) -> None:
    """The key on the chapter editor (one call line in ``write_ribbon``)."""
    try:
        act = QAction(MENU, ce)
        act.setShortcut(QKeySequence(KEYS))
        act.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        act.triggered.connect(lambda _=False: _safe(popup, ce))
        ce.addAction(act)
        ce.script_marks_action = act
    except Exception as e:
        print(f"[script marks] key not installed: {e}")
