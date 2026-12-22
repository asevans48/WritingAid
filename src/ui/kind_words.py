"""The kind's words on every screen (piece F.1).

``src/models/project_kind.py`` holds the kinds and their words; screens
that build their own text call ``say``/``word`` there. This module carries
the words to the text the app's screens already show, without a copy of
any word:

* **Menus** (every menu, the menu bar's and every right-click): each entry
  is passed through ``say`` as the menu opens.
* **Tooltips**: passed through ``say`` as they are shown.
* **Message boxes, input boxes and other dialogs**: their title, text and
  buttons, as they open.
* **Buttons, group titles and short one-line labels** of the main window:
  when a project opens, when the kind or a word changes, and when a chapter
  opens (``apply``).
* **The status bar's messages.**

The text a screen gave is kept beside what is shown (a property), so
changing the kind back puts every original back. Text the writer typed is
never touched: the editor, lines being typed in, lists and trees are left
alone, and names the writer gave (titles, novellas, characters) and text in
quotation marks are shown as they are (``project_kind.say``).

**For a Novel with no renamed words nothing here does anything** (rule 11):
until a project of another kind (or with a renamed word) has been open,
the event filter is not even installed and nothing is relabelled.
"""

from __future__ import annotations

from typing import Any, Callable

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtWidgets import (
    QAbstractButton, QApplication, QComboBox, QDialog, QGroupBox, QLabel, QLineEdit, QMenu,
    QMessageBox, QPlainTextEdit, QStatusBar, QTabBar, QTextEdit, QToolTip, QWidget,
)

from src.models import project_kind as pk

SRC, SHOWN = "kind_words_src", "kind_words_shown"
SHORT = 90                       # a label longer than this may hold the writer's words
# F.15: a long or rich label (a help paragraph, a placeholder) that holds
# only the app's own words is marked with ``app_text(widget)``, and is then
# relabelled like a short one. Text in quotation marks, names and tags are
# still kept as they are (``say``).
LONG = "kind_words_long"


def app_text(widget: Any) -> Any:
    """Mark ``widget``'s long text (a label's, or a text box's placeholder)
    as the app's own words: shown with the kind's words. Returns it."""
    try:
        widget.setProperty(LONG, True)
    except Exception:
        pass
    return widget
_STATE = {"active": False, "filter": None}


def active() -> bool:
    """A project of another kind, or with renamed words, has been open (so
    there may be text to put back)."""
    return _STATE["active"] or not pk.unchanged()


def _swap(obj: Any, key: str, get: Callable[[], str], put: Callable[[str], None]) -> None:
    """Show ``say(original)``; remember the original beside it."""
    try:
        if obj.property("kind_words_skip") is True:   # J.2: words already said (``subproject_words.mark``)
            return
        now = get() or ""
        shown = obj.property(SHOWN + key)
        src = obj.property(SRC + key) if shown is not None and shown == now else now
        new = pk.say(None, src)
        obj.setProperty(SRC + key, src)
        obj.setProperty(SHOWN + key, new)
        if new != now:
            _STATE["active"] = True              # there is something to put back
            put(new)
    except Exception as e:                       # a label never breaks a screen
        print(f"[kind words] {e}")


def relabel_menu(menu: QMenu) -> None:
    for act in menu.actions():
        if act.isSeparator():
            continue
        if act.data() is not None and not isinstance(act.data(), bool):
            continue                             # an entry that stands for something (a file, a name)
        _swap(act, "t", act.text, act.setText)
        _swap(act, "p", act.toolTip, act.setToolTip)


def _label_ok(label: QLabel) -> bool:
    from PyQt6.QtCore import Qt
    text = label.text() if label.property(SRC + "t") is None else label.property(SRC + "t")
    if label.property(LONG):                     # the app's own words (F.15)
        return bool(text) and not label.property("kind_words_skip")
    if not text or len(text) > SHORT or "\n" in text:
        return False
    if label.textFormat() == Qt.TextFormat.RichText or (
            label.textFormat() == Qt.TextFormat.AutoText and Qt.mightBeRichText(text)):
        return False
    return not label.property("kind_words_skip")


def kids(root: QWidget, kind: type, name: str = "") -> list:
    """``findChildren``, less any whose Python object is an older one of
    another type (a tooltip's label Qt made and deleted, its place taken by
    something else): asking that for its words ends the app (E.11; and in a
    full run on 20 Dec, as a project was opened). For every look through a
    window's parts (round 244); ``name``: only those called so."""
    found = root.findChildren(kind, name) if name else root.findChildren(kind)
    return [w for w in found if w.inherits(kind.__name__)]


def kid(root: QWidget, kind: type) -> Any:
    """The first of them, or None: ``findChild``, with the same care."""
    return next(iter(kids(root, kind)), None)


def relabel(root: QWidget) -> None:
    """Buttons, group titles and short labels under ``root``, and its title."""
    if root is None or not active():
        return
    try:
        win = root.window()
        if root.isWindow() and isinstance(root, QDialog):
            _swap(root, "w", root.windowTitle, root.setWindowTitle)

        def mine(w):                             # not a card or popup of its own
            return w.window() is win
        for b in kids(root, QAbstractButton):
            if mine(b):
                _swap(b, "t", b.text, b.setText)
                _short_words(b)                    # F.15: a narrow row's words too
        for g in kids(root, QGroupBox):
            if mine(g):
                _swap(g, "t", g.title, g.setTitle)
        for lab in kids(root, QLabel):
            if mine(lab) and _label_ok(lab):
                _swap(lab, "t", lab.text, lab.setText)
        for box in (w for kind in (QLineEdit, QTextEdit, QPlainTextEdit) for w in kids(root, kind)):   # F.15
            if mine(box) and box.property(LONG):
                _swap(box, "h", box.placeholderText, box.setPlaceholderText)
        for bar in kids(root, QTabBar):   # F.15: tab names are the app's
            if mine(bar) and not bar.property("kind_words_skip"):
                for i in range(bar.count()):
                    _swap(bar, f"tab{i}", lambda b=bar, n=i: b.tabText(n),
                          lambda t, b=bar, n=i: b.setTabText(n, t))
        for box in kids(root, QComboBox):          # F.15: a list of the app's own words
            if mine(box) and box.property(LONG):
                for i in range(box.count()):
                    _swap(box, f"i{i}", lambda c=box, n=i: c.itemText(n),
                          lambda t, c=box, n=i: c.setItemText(n, t))
        combo = getattr(root, "draft_selector", None)    # "Editing: Main Manuscript ▾"
        if combo is not None and combo.count() and not combo.itemData(0):
            _swap(combo, "0", lambda: combo.itemText(0), lambda t: combo.setItemText(0, t))
        panel = getattr(root, "left_panel", None)        # E.2: Write's list, in the window's own box
        if isinstance(panel, QWidget) and not root.isAncestorOf(panel):
            relabel(panel)
    except Exception as e:
        print(f"[kind words] relabel: {e}")


def _short_words(widget: QWidget) -> None:
    """A button given shorter words for a narrow row (``ui_kit.short_label``)
    keeps both its full and its short words in the kind's words, so the row
    never switches back to a novel word (U.3b's note for F.15)."""
    from src.ui.ui_kit import _FULL, _SHORT
    if widget.property(_FULL) is None:
        return
    for key, prop in (("f", _FULL), ("s", _SHORT)):
        _swap(widget, key, lambda w=widget, n=prop: w.property(n) or "",
              lambda t, w=widget, n=prop: w.setProperty(n, t))


def _message_box(box: QMessageBox) -> None:
    _swap(box, "w", box.windowTitle, box.setWindowTitle)
    _swap(box, "t", box.text, box.setText)
    _swap(box, "i", box.informativeText, box.setInformativeText)
    for b in box.buttons():
        _swap(b, "t", b.text, b.setText)


class _Filter(QObject):
    def eventFilter(self, obj, ev):              # noqa: N802 (Qt's name)
        try:
            t = ev.type()
            if t not in (QEvent.Type.ToolTip, QEvent.Type.Show) or not active():
                return False
            if t == QEvent.Type.ToolTip and isinstance(obj, QWidget):
                tip = obj.toolTip()
                if tip:
                    new = pk.say(None, tip)
                    if new != tip:
                        QToolTip.showText(ev.globalPos(), new, obj)
                        return True
            elif t == QEvent.Type.Show:
                if isinstance(obj, QMenu):
                    relabel_menu(obj)
                elif isinstance(obj, QMessageBox):
                    _message_box(obj)
                elif isinstance(obj, QDialog):
                    relabel(obj)
        except Exception as e:                   # never escape the event loop
            print(f"[kind words] {e}")
        return False


def install_filter() -> None:
    app = QApplication.instance()
    if app is None:
        return
    old = _STATE["filter"]
    if old is not None:
        # G.19: a filter left from an application that has gone (tests make a
        # new QApplication per file) is installed again on this one.
        try:
            from PyQt6 import sip
            if not sip.isdeleted(old) and old.parent() is app:
                return
        except Exception:
            return
    _STATE["filter"] = _Filter(app)
    app.installEventFilter(_STATE["filter"])


def _status_bar(bar: QStatusBar) -> None:
    """The status bar's messages through ``say`` (once per bar)."""
    if bar is None or getattr(bar, "_kind_words", False):
        return
    plain = QStatusBar.showMessage

    def show(text, timeout=0, _bar=bar):
        plain(_bar, pk.say(None, text) if active() else text, timeout)
    bar.showMessage = show
    bar._kind_words = True


# ── The main window (one call line in ``MainWindow.__init__``) ─────────

def install(main_window: Any) -> None:
    """Follow the open project: its words on the main window, set again when
    a project opens, a chapter opens, or the kind or a word changes."""
    try:
        _status_bar(main_window.statusBar())
        main_window.project_changed.connect(lambda: refresh(main_window))
        me = getattr(main_window, "manuscript_editor", None)
        if me is not None:
            me.chapter_switched.connect(lambda: relabel(me))
        ppw = getattr(main_window, "prose_profile_widget", None)
        if ppw is not None and hasattr(ppw, "kind_changed"):
            ppw.kind_changed.connect(lambda: changed(main_window))
    except Exception as e:
        print(f"[kind words] not installed: {e}")


def refresh(main_window: Any) -> None:
    """A project opened: it is the current one; show its words."""
    project = getattr(main_window, "current_project", None)
    pk.set_current(project)
    try:                                     # L.6: models kept for the last project's tick
        from src.ai import own_machines
        own_machines.opened(project)
    except Exception as e:
        print(f"[own machines] {e}")
    if not pk.unchanged(project):
        _STATE["active"] = True
    if not active():
        return
    install_filter()                         # only once another kind (or a renamed word) is open
    relabel(main_window)
    try:
        tree = getattr(getattr(main_window, "manuscript_editor", None), "manuscript_tree", None)
        if tree is not None:
            tree.rebuild()
        _title(main_window)
    except Exception as e:
        print(f"[kind words] refresh: {e}")


def changed(main_window: Any) -> None:
    """The kind or a word changed in the Prose Profile: the open chapter is
    kept, and the screens show the new words (no reload)."""
    try:
        me = getattr(main_window, "manuscript_editor", None)
        if me is not None and hasattr(me, "_flush_current_chapter"):
            me._flush_current_chapter()
    except Exception as e:
        print(f"[kind words] could not keep the open chapter: {e}")
    _STATE["active"] = True
    refresh(main_window)


def _title(main_window: Any) -> None:
    project = getattr(main_window, "current_project", None)
    if project is None:
        return
    title = main_window.windowTitle()
    star = "*" if title.endswith("*") else ""
    main_window.setWindowTitle(f"Writer Platform - {pk.title_name(project)}{star}")
