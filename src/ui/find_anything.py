"""Find anything (piece E.10; docs/publishing/simple_layout.md, *Find
anything*): one box, opened with Ctrl+K, that answers "where is…?".

``gather(main_window)`` walks what is live each time the box opens: the menu
bar, the line of tools and Feedback's More reports ▾, the list's screens, the
side panel's tabs, the chat's More ▾ and Settings' pages. No list of actions is kept here.

**Never the writer's text.** A menu whose entries are the writer's own words
(characters, drafts, cues) carries the property ``layout_words.WRITERS_WORDS``:
the menu is listed, and choosing it opens it. A name in “quotes” is taken out
of an entry's words. Nothing is stored, no model is asked.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, List, Optional, Sequence, Tuple

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QPoint, QRect, QSize, Qt
from PyQt6.QtGui import QAction, QColor, QFontMetrics, QKeySequence
from PyQt6.QtWidgets import (QApplication, QDialog, QFrame, QLabel, QLineEdit, QListWidget,
                             QListWidgetItem, QStyle, QStyledItemDelegate, QStyleOptionViewItem,
                             QVBoxLayout, QWidget)

from src.ui import fonts, layout_words as words, theme
from src.ui.soon import soon
from src.ui.styles import T

KEYS = "Ctrl+K"
SHOWN = 8
WIDE = 620
ENTRY = Qt.ItemDataRole.UserRole + 1
_QUOTED = re.compile(r"\s*“[^”]*”")
_COUNT = re.compile(r"\s*(?:·\s*[\d,]+(?: lines?)?|\(\d+\))$")


def _gone(obj: Any) -> bool:
    return obj is None or (isinstance(obj, sip.simplewrapper) and sip.isdeleted(obj))


@dataclass
class Entry:
    """One thing that can be run, and where it lives."""
    name: str
    path: Tuple[str, ...]
    run: Callable[[], Any]
    keys: str = ""
    tip: str = ""
    off: bool = False
    on: bool = False

    @property
    def where(self) -> str:
        return " ▸ ".join(self.path)


# ── What is listed ─────────────────────────────────────────────────────

def plain(text: str) -> str:
    """The words on screen without a key mark, a picture, a count or a name."""
    text = text.split("\t")[0].replace("&&", "\0")
    text = re.sub(r"&(?=\S)", "", text).replace("\0", "&")
    text = _QUOTED.sub("", text).replace("▾", "").replace("...", "…").strip()
    text = _COUNT.sub("", text)
    while text and not text[0].isalnum():
        text = text[1:]
    return text if any(c.isalnum() for c in text) else ""


def _said(act: Any) -> Tuple[str, str]:
    """An entry's words and tooltip in the open kind's words, as its menu
    says them once it opens (``kind_words``)."""
    from src.models import project_kind as pk
    from src.ui import kind_words
    text, tip = act.text(), act.toolTip()
    own = act.data() is not None and not isinstance(act.data(), bool)
    if kind_words.active() and not own:
        text, tip = pk.say(None, text), pk.say(None, tip)
    same = re.sub(r"\W", "", tip.split("\t")[0]) == re.sub(r"\W", "", text.split("\t")[0])
    return text, "" if same else tip


def _keys(act: Any, text: str) -> str:
    if not act.shortcut().isEmpty():
        keys = act.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
        return "" if keys == plain(text) else keys         # "Exit", where Exit has a key of its own
    shown = text.split("\t")[1] if "\t" in text else ""
    return QKeySequence(shown).toString(QKeySequence.SequenceFormat.NativeText) or shown


def _walk(menu: Any, path: Tuple[str, ...], out: List[Entry], win: Any,
          first: Optional[Callable[[], Any]], depth: int = 0) -> None:
    if _gone(menu) or depth > 6:
        return
    menu.aboutToShow.emit()                      # it brings itself up to date, as when it opens
    for act in menu.actions():
        if act.isSeparator() or not act.isVisible() or act.property(words.WRITERS_WORDS) \
                or act.property(words.A_FIGURE):
            continue
        text, tip = _said(act)
        name, sub = plain(text), act.menu()
        if not name or (not act.isEnabled() and sub is None
                        and (text.rstrip().endswith(":") or text.strip()[:1].isdigit())):
            continue                             # a heading or a figure, not something to do
        if sub is None:
            out.append(Entry(name, path, _then(first, act.trigger), _keys(act, text), tip,
                             not act.isEnabled(), act.isCheckable() and act.isChecked()))
            continue
        sub.aboutToShow.emit()
        theirs = [a for a in sub.actions() if a.property(words.WRITERS_WORDS)]
        if sub.property(words.WRITERS_WORDS) or theirs:
            out.append(Entry(name.rstrip("…") + "…", path, _then(first, lambda m=sub: _open(win, m)),
                             "", tip, not act.isEnabled()))
        if sub.property(words.WRITERS_WORDS):
            continue
        if act.isEnabled():
            _walk(sub, path + (name,), out, win, first, depth + 1)
        else:
            out.append(Entry(name, path, act.trigger, "", tip, True))


def _then(first: Optional[Callable[[], Any]], run: Callable[[], Any]) -> Callable[[], Any]:
    def both() -> None:
        if first is not None:
            first()
        run()
    return both


def _open(win: Any, menu: Any) -> None:
    """A menu of the writer's own words, opened where the box was."""
    menu.popup(_place(win, menu.sizeHint()).topLeft())


def _menu_bar(win: Any, out: List[Entry]) -> None:
    for act in win.menuBar().actions():
        if act.menu() is not None and act.isVisible():
            _walk(act.menu(), (plain(_said(act)[0]),), out, win, None)


def _editor(win: Any) -> Any:
    side = getattr(win, "chat_side", None)
    return side.current_editor() if side is not None else None


def _tools(win: Any, out: List[Entry]) -> None:
    ce = _editor(win)
    line = getattr(getattr(ce, "write_ribbon", None), "line", None)
    if _gone(line):
        return

    def to_write() -> None:
        from src.ui import screen_groups
        if not ce.isVisible():
            screen_groups.show(win, win.manuscript_editor)
    for name, menu in line.menus.items():
        line.fill(name)
        if name == words.READ_ALOUD:             # LF.6: its button's click, beside its menu
            btn = line.buttons[name]
            out.append(Entry(plain(btn.text()), (name,), _then(to_write, btn.click), "",
                             btn.toolTip(), not btn.isEnabled()))
        _walk(menu, (name,), out, win, to_write)
    way = getattr(ce, "feedback_one_way", None)
    if way is not None:                          # LF.6: the reports and the tests
        _walk(way.head.more_btn.menu(), (words.FEEDBACK, plain(way.head.more_btn.text())), out, win,
              to_write)


def _screens(win: Any, out: List[Entry]) -> None:
    rows = getattr(win, "screen_rows", None)
    if rows is None:
        return
    for part in rows.read():
        for row in part:
            name = plain(row.text)
            tip = "" if row.tip.split("\n")[0] == name else row.tip
            out.append(Entry(words.FIND_GO.format(name=name), (words.FIND_LIST,),
                             lambda key=row.key: rows.open(key), "", tip))


def _panel(win: Any, out: List[Entry]) -> None:
    from src.ui import panel_tabs
    side = getattr(win, "chat_side", None)
    if side is None:
        return
    for name in panel_tabs.names():
        out.append(Entry(words.FIND_SHOW.format(name=name), (words.FIND_PANEL,),
                         lambda n=name: show_tab(win, n)))
    more = getattr(side.chat, "more_btn", None)
    if not _gone(more):
        _walk(more.menu(), (words.CHAT, words.MORE), out, win, side.show_chat)


def show_tab(win: Any, name: str) -> None:
    """The side panel open at that tab: on Write, beside another screen, or
    with no part open."""
    from src.ui import list_room, panel_tabs
    side = win.chat_side
    if name == words.CHAT:
        side.show_chat()
        return
    side.wish(True)
    list_room.opening(win, list_room.PANEL)
    side.place()
    ce = side.current_editor()
    tabs = ce.right_panel if ce is not None else side.holder
    panel_tabs.show(tabs, name)
    if ce is not None and side.away_ce is not ce:
        ce._show_right_panel(tabs.currentWidget())
    else:
        tabs.setVisible(True)
        side.box.setVisible(True)
    list_room.settle(win)


def _settings(win: Any, out: List[Entry]) -> None:
    from src.ui import settings_look
    for name in settings_look.page_names():
        out.append(Entry(name, (words.FIND_SETTINGS,),
                         lambda n=name: settings_look.open_on(win, n)))


def gather(win: Any) -> List[Entry]:
    """Everything that can be run now. A part that cannot be read is left
    out, and the rest is listed."""
    out: List[Entry] = []
    for part in (_menu_bar, _tools, _screens, _panel, _settings):
        try:
            part(win, out)
        except Exception as e:                   # noqa: BLE001
            print(f"[find anything] {part.__name__}: {e}")
    return out


# ── Matching ───────────────────────────────────────────────────────────

def _split(text: str) -> List[str]:
    return re.findall(r"\w+", text.casefold().replace("’", "'"))


def match(entries: Sequence[Entry], typed: str) -> List[Entry]:
    """Every word typed is in the name or the path, in any order. First the
    words that start a name, then the shortest path."""
    asked = _split(typed)
    if not asked:
        return []
    found = []
    for n, e in enumerate(entries):
        name, path = _split(e.name), " ".join(_split(e.where))
        whole = " ".join(name)
        if not all(w in whole or w in path for w in asked):
            continue
        if whole.startswith(" ".join(asked)):
            rank = 0
        elif all(any(x.startswith(w) for x in name) for w in asked):
            rank = 1
        else:
            rank = 2 if all(w in whole for w in asked) else 3
        found.append(((rank, len(e.path), len(e.where), n), e))
    return [e for _key, e in sorted(found, key=lambda x: x[0])]


# ── The box ────────────────────────────────────────────────────────────

class _Rows(QStyledItemDelegate):
    """The name, its path in grey, and its keys at the right."""

    def sizeHint(self, option, index):                       # noqa: N802
        return QSize(80, QFontMetrics(option.font).height() + 10)

    def paint(self, painter, option, index):                 # noqa: N802
        e: Entry = index.data(ENTRY)
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.text = ""
        if opt.widget is not None:               # the chosen row's tint
            opt.widget.style().drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        painter.save()
        fm = QFontMetrics(option.font)
        painter.setFont(option.font)
        r = option.rect.adjusted(10, 0, -10, 0)
        middle = int(Qt.AlignmentFlag.AlignVCenter)

        def draw(rect: QRect, text: str, colour: str, side: Any) -> None:
            painter.setPen(QColor(T[colour]))
            painter.drawText(rect, middle | int(side), text)
        if e.keys:
            draw(r, e.keys, "ink_soft", Qt.AlignmentFlag.AlignRight)
            r.setRight(r.right() - fm.horizontalAdvance(e.keys) - 12)
        name = fm.elidedText(e.name, Qt.TextElideMode.ElideRight, r.width())
        draw(r, name, "text-faint" if e.off else "text", Qt.AlignmentFlag.AlignLeft)
        r.setLeft(r.left() + fm.horizontalAdvance(name) + 12)
        if r.width() > 40:
            draw(r, fm.elidedText(e.where, Qt.TextElideMode.ElideMiddle, r.width()),
                 "text-faint" if e.off else "ink_soft", Qt.AlignmentFlag.AlignLeft)
        painter.restore()


class FindBox(QDialog):
    """One line to type in, the results, and what the chosen one does."""

    def __init__(self, win: Any):
        super().__init__(win, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.win, self.entries, self._chosen = win, gather(win), False
        self.before = QApplication.activeWindow() or win
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setObjectName("findAnything")
        self.setAccessibleName(words.FIND)
        self.setStyleSheet(f"QDialog#findAnything {{ background: {T['card']};"
                           f" border: 1px solid {T['border-strong']}; }}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 8)
        lay.setSpacing(6)
        self.line = QLineEdit()
        self.line.setPlaceholderText(words.FIND_TYPE)
        self.line.setAccessibleName(words.FIND)
        self.line.installEventFilter(self)
        self.line.textChanged.connect(self.look)
        lay.addWidget(self.line)
        self.list = QListWidget()
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setItemDelegate(_Rows(self.list))
        self.list.setStyleSheet(
            "QListWidget { border: none; background: transparent; outline: 0; padding: 0; }"
            f" QListWidget::item {{ border-radius: {T['radius-md']}px; }}"
            f" QListWidget::item:hover {{ background: {T['elevated']}; }}"
            f" QListWidget::item:selected {{ background: {T['primary-tint']}; }}")
        self.list.currentRowChanged.connect(lambda _r: self._say())
        self.list.itemClicked.connect(lambda _i: self.choose())
        lay.addWidget(self.list)
        self.foot = QLabel(words.FIND_FIRST)
        self.foot.setTextFormat(Qt.TextFormat.PlainText)
        self.foot.setWordWrap(True)
        self.foot.setProperty("kind_words_skip", True)
        fonts.give(self.foot, "hint", f"color: {T['ink_soft']}; background: transparent;")
        lay.addWidget(self.foot)
        self.look("")

    def look(self, typed: str) -> None:
        """The results again, the first of them chosen."""
        found = match(self.entries, typed)
        self.list.clear()
        for e in found:
            item = QListWidgetItem(e.name)
            item.setData(ENTRY, e)
            said = [e.name, e.where, e.keys] + ([words.FIND_OFF] if e.off else [])
            item.setData(Qt.ItemDataRole.AccessibleTextRole, ", ".join(x for x in said if x))
            item.setToolTip(" ▸ ".join(e.path + (e.name,)))
            self.list.addItem(item)
        self.list.setVisible(bool(found))
        if found:
            self.list.setCurrentRow(0)
        self._say()
        self._fit()

    def chosen(self) -> Optional[Entry]:
        item = self.list.currentItem()
        return item.data(ENTRY) if item is not None else None

    def _say(self) -> None:
        e = self.chosen()
        if e is None:
            self.foot.setText(words.FIND_NONE if self.line.text().strip() else words.FIND_FIRST)
            return
        first = next((x.strip() for x in e.tip.split("\n") if x.strip()), "")
        state = words.FIND_OFF if e.off else words.FIND_ON if e.on else ""
        text = " ".join(x for x in (state, first) if x) or " ▸ ".join(e.path + (e.name,))
        fm = self.foot.fontMetrics()             # two lines at the most
        self.foot.setText(fm.elidedText(text, Qt.TextElideMode.ElideRight,
                                        int(1.7 * (self.width() - 24))))

    def _fit(self) -> None:
        for part in (self, self.line, self.foot, self.list):
            part.ensurePolished()
        row = QFontMetrics(self.list.font()).height() + 10
        self.list.setFixedHeight(row * min(SHOWN, self.list.count()) + 2)
        self.foot.setFixedHeight(2 * self.foot.fontMetrics().lineSpacing() + 2)
        self.setFixedWidth(min(WIDE, self.win.width() - 24,
                               self.win.screen().availableGeometry().width() - 24))
        self.layout().activate()
        self.setFixedHeight(self.layout().totalSizeHint().height())
        self.move(_place(self.win, self.size()).topLeft())

    def choose(self) -> None:
        """Run the chosen entry, once, and close. One that is off stays."""
        e = self.chosen()
        if e is None or e.off or self._chosen:
            return
        self._chosen = True
        win = self.win
        self.close()
        soon(lambda: run(win, e), win)           # once the box is gone and the focus is back

    def hideEvent(self, event) -> None:          # noqa: N802
        """The window that was in front has the keys again, where they were."""
        super().hideEvent(event)
        if not _gone(self.before) and self.before.isVisible():
            self.before.activateWindow()

    def eventFilter(self, obj, event):           # noqa: N802
        if event.type() == QEvent.Type.KeyPress and not _gone(self.list):
            key = event.key()
            step = {Qt.Key.Key_Down: 1, Qt.Key.Key_Up: -1,
                    Qt.Key.Key_PageDown: SHOWN, Qt.Key.Key_PageUp: -SHOWN}.get(key)
            if step is not None:
                if self.list.count():
                    to = self.list.currentRow() + step
                    self.list.setCurrentRow(max(0, min(to, self.list.count() - 1)))
                return True
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.choose()
                return True
        return False


def run(win: Any, entry: Entry) -> bool:
    """What the entry names, looked up again and run. False when it has gone
    since or is off now. Never the action kept from the list: a menu makes its
    entries again as it opens, a window may have closed, and an action Qt made
    can be gone without ``sip.isdeleted`` knowing."""
    try:
        now = next((e for e in gather(win) if (e.path, e.name) == (entry.path, entry.name)), None)
        if now is None or now.off:
            said = words.FIND_GONE.format(name=entry.name) if now is None else words.FIND_OFF
            win.statusBar().showMessage(said, 5000)
            return False
        now.run()
        return True
    except Exception as e:                       # noqa: BLE001 never escape Qt's call
        print(f"[find anything] {entry.name}: {e}")
        return False


def _place(win: Any, size: QSize) -> QRect:
    """The window's top middle, on the screen."""
    at = win.mapToGlobal(QPoint((win.width() - size.width()) // 2, 48))
    rect = QRect(at, size)
    screen = win.screen()
    if screen is not None:
        room = screen.availableGeometry()
        rect.moveLeft(max(room.left(), min(rect.left(), room.right() - size.width())))
        rect.moveTop(max(room.top(), min(rect.top(), room.bottom() - size.height())))
    return rect


def show(win: Any) -> Optional[FindBox]:
    """The box, opened. One at a time."""
    try:
        if QApplication.instance() is None or _gone(win):
            return None
        old = getattr(win, "find_box", None)
        if not _gone(old):
            old.close()
        win.find_box = box = FindBox(win)
        box.show()
        box.line.setFocus()
        return box
    except Exception as e:                       # noqa: BLE001 never escape a slot
        print(f"[find anything] {e}")
        return None


# ── The ways in ────────────────────────────────────────────────────────

def install(help_menu: Any, win: Any) -> QAction:
    """Help ▸ Find anything… and its keys (a call line in ``MainWindow``)."""
    act = help_menu.addAction(words.FIND)
    act.setShortcut(QKeySequence(KEYS))
    act.setToolTip(words.FIND_TIP)
    act.triggered.connect(lambda _=False: show(win))
    win.find_action = act
    under_the_list(win)
    return act


def under_the_list(win: Any) -> Optional[QWidget]:
    """The quiet line under the list, where the hint was."""
    try:
        from src.ui.quiet import TextControl
        from src.ui.ui_kit import text_style
        me = win.manuscript_editor
        keys = win.find_action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
        line = TextControl("findLine", lambda: show(win), f"{words.FIND} {keys}")
        look = (f"color: {T['ink_soft']}; {fonts.css('hint')}" if theme.is_nocturne()
                else text_style("ink_soft", 11))
        line.setStyleSheet(f"{line.styleSheet()} QLabel {{ {look} }}")
        line.setToolTip(words.FIND_TIP)
        line.setAccessibleName(words.FIND)
        lay = me.left_panel.layout()
        lay.insertWidget(lay.indexOf(me.hint_label) + 1, line)
        me.find_line = line
        return line
    except Exception as e:                       # noqa: BLE001 Help ▸ and the keys still open it
        print(f"[find anything] under the list: {e}")
        return None
