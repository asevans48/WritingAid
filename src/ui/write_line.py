"""Write's one line of tools (E.3; docs/publishing/simple_layout.md, *One
line of tools*)::

    [Arial] [12] │ B I U │ [Normal] │ ✨ Improve │ Checks ▾ Read aloud ▾ Insert ▾ Draft ▾ Feedback

The ribbon (``write_ribbon``) is built as it always was, so every button is
alive under the name the code knows and its pages stay the place a tool is
added (``Ribbon.rows``, ``Ribbon.add``). ``dress`` then draws it differently:
the tab names are hidden and Home's page stays in front. **One home each
(LF.6):** Checks and Read aloud are the ribbon's own two buttons, taken from
its Review page; Insert and Draft are menus of those pages; Feedback opens the
panel at that tab, whose More reports ▾ holds what the Review and Tests pages
have left (``feedback_one_way``). Without that menu the two pages are drawn as
menus here, as before, so nothing is out of reach.

* **A menu is read from its page each time it opens** (``Line.fill``): each
  shown widget is one entry, in the page's order, so it reads as
  the button does and a button added later is there by itself. A button with
  a menu is a submenu that is the button's own ``QMenu``; a split button's
  submenu starts with the button's click, then holds its own menu's entries;
  a chooser is its choices, or heads the menu of the button it leads
  (``leadsWith``: the drafts, over what is done with one); a label is an entry that is off, and one that
  names a chooser is said by the chooser's entry; anything else comes up in a
  small box of its own (``_Box``), and goes back where it was.
* **Narrow:** the line never wraps. The menus and Feedback fold into More ▾, then the
  font and its size, then the heading style, then whatever is left but B, I, U.
* **Spacing (S.26):** the gap between tools grows with the line's width and
  the body text (``gaps``): DESIGN.md's 6 px at a middling window, tighter
  but never under ``low`` when narrow, wider on a large screen; a divider
  between groups is as wide as a gap (``divider_width``). The gap shrinks to
  ``low`` before anything folds, so nothing goes into More ▾ sooner.
* **Small (LF.6):** on a line under ``small_under`` px (a 1024 px window with
  the list open) the same tools are drawn a size smaller, so that all of them
  are on the line there; only narrower than that do they fold. While it
  reads, ⏸ stays on the line beside More ▾.
* **If it cannot be drawn** the tab names come back for that run
  (``fall_back``).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QObject, QPoint, QSize, Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QAbstractButton, QComboBox, QFrame, QHBoxLayout, QLabel, QMenu, QToolButton, QWidget,
)

from src.ui import layout_words as words
from src.ui import write_ribbon as wr
from src.ui.soon import soon
from src.ui.ui_kit import full_text, plain
from src.ui.kind_words import kids

#: ``QWIDGETSIZE_MAX``, which PyQt does not name.
NO_LIMIT = 16777215
#: Until S.26 the fixed gaps (``HOME_GAP`` between Home's tools); now the gaps
#: come from ``gaps`` and these are only the first ones, before ``fit`` runs.
GAP, HOME_GAP = 3, 2
#: S.26: the gap as a share of the body text's size, least and most, and the
#: line's widths over which it goes from the one to the other.
LOW_SHARE, HIGH_SHARE, LEAST_GAP = 0.3, 0.8, 4
NARROW, WIDE = 600, 2000
#: The room round the words of each button after Improve.
PAD = "3px 6px"
#: The same on a small line: DESIGN.md's size for small buttons, less room.
SMALL_PAD = "3px"
#: Under this width, for a body text of 13 px, the line is drawn small.
SMALL = 950
#: The font's box and the most it may be wide, on a wide line and a small one;
#: its list stays as wide as the longest font's name.
FONT_WIDE, FONT_SMALL, FONT_LIST = 100, 64, 150
SMALL_BOX = ("QComboBox { font-size: 12px; padding: 6px 4px 6px 5px; }"
             " QComboBox::drop-down { border: none; width: 16px; }")
#: How far the line can fold; see ``Line._stays``.
MOST = 4


# ── Small things ───────────────────────────────────────────────────────

def _gone(obj: Any) -> bool:
    return obj is None or sip.isdeleted(obj)


def _addr(obj: Any) -> int:
    return 0 if _gone(obj) else int(sip.unwrapinstance(obj))


def _as(widget: Any, cls: type) -> Any:
    """``widget`` as the class Qt says it is. PyQt can hand back an older
    Python object of another type for it (``write_ribbon._placed_widget``)."""
    return widget if isinstance(widget, cls) else sip.wrapinstance(sip.unwrapinstance(widget), cls)


def _put_away(widget: QWidget) -> bool:
    """Hidden by the code that owns it, not merely on a page not shown yet."""
    return (widget.testAttribute(Qt.WidgetAttribute.WA_WState_Hidden)
            and widget.testAttribute(Qt.WidgetAttribute.WA_WState_ExplicitShowHide))


def _is_divider(widget: QWidget) -> bool:
    return widget.metaObject().className() == "QFrame"


def _widgets(row: Any) -> List[QWidget]:
    return [w for w in (row.itemAt(i).widget() for i in range(row.count())) if w is not None]


def _wide(widget: QWidget) -> int:
    """Its width on the line, shown or not (a hidden item's hint is 0)."""
    widget.ensurePolished()                        # a hint asked before the style is stale
    hint = max(widget.sizeHint().width(), widget.minimumSizeHint().width())
    return max(widget.minimumWidth(), min(hint, widget.maximumWidth()))


def _body_px() -> int:
    """The body text's size in the active theme and size set."""
    from src.ui import fonts
    return fonts.px("body") if fonts.theme.is_nocturne() else fonts.LIGHT_ROLES["body"][0]


def gaps(room: int, body: int = 13) -> Tuple[int, int]:
    """(the gap between tools, the least it may be) for a line ``room`` px
    wide and body text of ``body`` px (S.26). Both grow with the text, so
    larger text spaces in step; the gap grows with the width, from the least
    at ``NARROW`` to the most at ``WIDE``."""
    low = max(LEAST_GAP, round(body * LOW_SHARE))
    high = max(low, round(body * HIGH_SHARE))
    t = min(1.0, max(0.0, (room - NARROW) / (WIDE - NARROW)))
    return round(low + (high - low) * t), low


def small_under(body: int = 13) -> int:
    """The line's width under which its tools are drawn small (LF.6). By the
    width alone, never by what the tools need: drawing them small changes
    what they need, and the line would go back and forth."""
    return round(SMALL * body / 13)


def divider_width(gap: int) -> int:
    """A group's divider: as wide as a gap (odd, so its line is centred), so
    that between two groups there is three gaps' room and a line."""
    return gap if gap % 2 else gap + 1


def _tip(text: str) -> str:
    """A tooltip in the open kind's words, as hovering the button says it."""
    from src.models import project_kind as pk
    from src.ui import kind_words
    return pk.say(None, text) if text and kind_words.active() else text


def _without_arrow(text: str) -> str:
    return text.replace("▾", "").strip()


# ── One widget, one entry ──────────────────────────────────────────────

def _entry(line: "Line", menu: QMenu, widget: QWidget, row: Any) -> Optional[QAction]:
    """``widget``'s one entry in ``menu``, as it is now; None when it has
    nothing to say."""
    if widget.inherits("QAbstractButton"):
        act = _button_entry(line, menu, _as(widget, QAbstractButton))
    elif widget.inherits("QComboBox"):
        act = _chooser_entry(line, menu, _as(widget, QComboBox))
    elif widget.inherits("QLabel"):
        act = _label_entry(menu, _as(widget, QLabel))
    else:
        act = _other_entry(line, menu, widget, row)
    if act is not None:
        act.setData("line")                        # its words are the kind's already (kind_words)
    return act


def _button_entry(line: "Line", menu: QMenu, btn: Any) -> QAction:
    text = _without_arrow(full_text(btn)) or btn.accessibleName()
    own = None
    if btn.inherits("QToolButton"):
        btn = _as(btn, QToolButton)
        own = btn.menu()
    if own is None:
        act = menu.addAction(text)
        _click_for(act, btn)
    elif btn.property("leadsWith") is not None:
        sub = line.new_menu(menu)
        sub.aboutToShow.connect(lambda: _quiet(_fill_led, sub, btn))
        act = menu.addMenu(sub)
        act.setProperty("standsFor", btn)
    elif btn.popupMode() == QToolButton.ToolButtonPopupMode.MenuButtonPopup:
        sub = line.new_menu(menu)
        sub.aboutToShow.connect(lambda: _quiet(_fill_split, sub, btn))
        act = menu.addMenu(sub)
        act.setProperty("standsFor", btn)
    else:
        act = menu.addMenu(own)                    # the button's own menu, not a copy
    act.setText(text)
    if not btn.icon().isNull():
        act.setIcon(btn.icon())
    act.setEnabled(btn.isEnabled())
    act.setToolTip(_tip(btn.toolTip()))
    return act


def _click_for(act: QAction, btn: Any) -> None:
    """``act`` is ``btn``'s click: its tick, its keys, whether it is on."""
    act.setProperty("standsFor", btn)
    if btn.isCheckable():
        act.setCheckable(True)
        act.setChecked(btn.isChecked())
    default = btn.defaultAction() if btn.inherits("QToolButton") else None
    keys = wr.keys_of(default) if default is not None else ""
    if keys:
        act.setText(f"{act.text()}\t{keys}")       # shown only: the keys stay the button's
    act.triggered.connect(lambda _=False: None if _gone(btn) else btn.click())


def _fill_split(sub: QMenu, btn: Any) -> None:
    """The button's click, then its own menu's entries (the same actions)."""
    sub.clear()
    if _gone(btn) or _gone(btn.menu()):
        return
    act = sub.addAction(_without_arrow(full_text(btn)))
    _click_for(act, btn)
    act.setEnabled(btn.isEnabled())
    act.setToolTip(_tip(btn.toolTip()))
    act.setData("line")
    sub.addSeparator()
    btn.menu().aboutToShow.emit()                  # it brings itself up to date
    sub.addActions(btn.menu().actions())


def _fill_led(sub: QMenu, btn: Any) -> None:
    """The choices of the chooser that leads ``btn``, then its own menu."""
    sub.clear()
    if _gone(btn) or _gone(btn.menu()):
        return
    box = btn.property("leadsWith")
    if not _gone(box):
        box = _as(box, QComboBox)
        head = sub.addAction(words.EDITING)
        head.setEnabled(False)
        head.setToolTip(_tip(box.toolTip()))
        _choices(sub, box)
        sub.addSeparator()
    btn.menu().aboutToShow.emit()                  # it brings itself up to date
    sub.addActions(btn.menu().actions())


def _chooser_entry(line: "Line", menu: QMenu, box: Any) -> Optional[QAction]:
    by = box.property("ledBy")
    if not _gone(by) and not _put_away(by):
        return None                                # it is in that button's menu
    sub = line.new_menu(menu)
    act = menu.addMenu(sub)
    sub.setProperty(words.WRITERS_WORDS, True)
    act.setText(box.accessibleName() or words.CHOOSE)
    act.setEnabled(box.isEnabled())
    act.setToolTip(_tip(box.toolTip()))
    _choices(sub, box)
    return act


def _choices(sub: QMenu, box: Any) -> None:
    """One entry for each of ``box``'s choices, the one in use ticked."""
    def choose(i: int) -> None:
        if not _gone(box) and i < box.count():
            box.setCurrentIndex(i)
            box.activated.emit(i)                  # as a choice made in the box itself
    for i in range(box.count()):
        one = sub.addAction(box.itemIcon(i), box.itemText(i).replace("&", "&&"))
        one.setData("line")                        # may be the writer's own words
        one.setProperty(words.WRITERS_WORDS, True)
        one.setProperty("standsFor", box)
        one.setEnabled(box.isEnabled())
        one.setCheckable(True)
        one.setChecked(i == box.currentIndex())
        one.triggered.connect(lambda _=False, n=i: _quiet(choose, n))


def _label_entry(menu: QMenu, label: Any) -> Optional[QAction]:
    buddy = label.buddy()
    if buddy is not None and not _put_away(buddy):
        return None                                # its chooser's entry says it
    said = getattr(label, "plain_text", None)
    text = (said() if callable(said) else label.text()).strip()
    if not text:
        return None
    act = menu.addAction(text.replace("&", "&&"))
    act.setEnabled(False)
    act.setToolTip(_tip(label.toolTip()))
    return act


def _other_entry(line: "Line", menu: QMenu, widget: QWidget, row: Any) -> Optional[QAction]:
    name = widget.accessibleName() or widget.toolTip().split(":")[0]
    if not name:
        return None
    act = menu.addAction(f"{name}…")
    act.setProperty("standsFor", widget)
    act.setEnabled(widget.isEnabled())
    act.setToolTip(_tip(widget.toolTip()))
    act.triggered.connect(lambda _=False: soon(
        lambda: _quiet(line.bring_up, widget, row, name), line, widget))
    return act


def _quiet(work: Any, *args: Any) -> Any:
    try:
        return work(*args)
    except Exception as e:                         # noqa: BLE001 never escape a slot
        print(f"[write line] {e}")
        return None


class _Box(QFrame):
    """A widget that cannot be a menu's entry (the font's size), brought up
    under the line; when the box closes it goes back to its place."""

    def __init__(self, line: "Line", widget: QWidget, row: Any, name: str):
        super().__init__(line, Qt.WindowType.Popup)
        self.setObjectName("writeLineBox")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.line, self.widget, self.row = line, widget, row
        self.at, self.was_away = row.indexOf(widget), _put_away(widget)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.addWidget(QLabel(name))
        row.takeAt(self.at)
        lay.addWidget(widget)
        widget.show()

    def hideEvent(self, event) -> None:            # noqa: N802
        super().hideEvent(event)
        _quiet(self.put_back)
        self.deleteLater()

    def put_back(self) -> None:
        w, self.widget = self.widget, None
        if _gone(w) or _addr(w.parentWidget()) != _addr(self):
            return                                 # its owner took it meanwhile
        self.layout().removeWidget(w)
        self.row.insertWidget(self.at, w)
        w.setVisible(not self.was_away)
        self.line.fit()


def menu_button(parent: QWidget, name: str, tip: str) -> QToolButton:
    """"Name ▾" with an empty menu of its own (the line's, and the chat's
    More ▾ of E.5)."""
    btn = QToolButton(parent)
    btn.setObjectName(f"writeLine{name}")
    btn.setText(f"{name} ▾")
    btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    plain(btn, 12, PAD)
    wr.focus_ring(btn)
    btn.setToolTip(tip)
    btn.setAccessibleName(name)
    btn.setAccessibleDescription(tip.split(": ", 1)[-1])
    menu = QMenu(btn)
    menu.setToolTipsVisible(True)
    btn.setMenu(menu)
    return btn


# ── The line ───────────────────────────────────────────────────────────

class Line(QWidget):
    """Home's page, then Checks ▾, Read aloud ▾, Insert ▾, Draft ▾ and
    Feedback, or More ▾ where there is no room. ``buttons`` has them in order
    by name; ``menus`` those with a menu; ``pages`` those read from a page."""

    def __init__(self, ribbon: Any, ce: Any):
        super().__init__(ribbon)
        self.setObjectName("writeLine")
        self.ribbon = ribbon
        self.level = 0
        self.gap = HOME_GAP                        # S.26: set by ``fit`` from the width
        self._font = {_addr(ce.font_combo), _addr(ce.font_size_spin)}
        self._style = _addr(ce.heading_combo)
        self._away: set = set()                    # what ``fit`` has hidden of Home's
        self._made: Dict[int, List[QMenu]] = {}    # submenus made for a menu, till it is read again
        self._busy = self.put_by = self.small = False
        self._shortened = False                    # Checks' words, on a small line
        self.menus: Dict[str, QMenu] = {}
        self.buttons: Dict[str, QToolButton] = {}
        self.pages: List[str] = []
        self.lent: List[QToolButton] = []          # the Review page's two, given back by ``fall_back``
        self.ce = ce
        self.way = getattr(ce, "feedback_one_way", None)   # LF.5: Feedback's More reports ▾
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 3, 0, 0)
        row.setSpacing(GAP)
        row.addWidget(ribbon.stack)
        self.divider = wr._separator()
        row.addWidget(self.divider)
        for i, name in enumerate(wr.TABS):
            if name == wr.HOME or (name in (wr.REVIEW, wr.TESTS) and self.way is not None):
                continue
            self.buttons[name] = btn = self._menu_button(name, ribbon.bar.tabToolTip(i))
            self.menus[name] = menu = btn.menu()
            self.pages.append(name)
            menu.aboutToShow.connect(lambda n=name: _quiet(self.fill, n))
        self.more = self._menu_button(words.MORE, words.MORE_TIP)
        self.buttons[words.FEEDBACK] = self._feedback_button()
        self._borrow()
        for btn in self.buttons.values():
            row.addWidget(btn)
            btn.show()
        self.more.menu().aboutToShow.connect(lambda: _quiet(self._fill_more))
        self.more.hide()
        row.addWidget(self.more)
        row.addStretch(1)
        self.page = ribbon.stack.widget(wr.TABS.index(wr.HOME))
        self.page.installEventFilter(self)
        ribbon.rows[wr.HOME].setSpacing(HOME_GAP)
        ce.font_combo.view().setMinimumWidth(FONT_LIST)
        self.fit()

    def _menu_button(self, name: str, tip: str) -> QToolButton:
        return menu_button(self, name, tip)

    def _feedback_button(self) -> QToolButton:
        btn = QToolButton(self)
        btn.setObjectName("writeLineFeedback")
        btn.setText(words.FEEDBACK)
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        btn.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        plain(btn, 12, PAD)
        wr.focus_ring(btn)
        btn.setToolTip(words.FEEDBACK_TIP)
        btn.setAccessibleName(words.FEEDBACK)
        btn.setAccessibleDescription(words.FEEDBACK_TIP.split(": ", 1)[-1])
        btn.clicked.connect(lambda _=False: _quiet(self.show_feedback))
        return btn

    def _borrow(self) -> None:
        """Checks and Read aloud, the very buttons, from the Review page:
        their words, their count and their menus are kept by their own code."""
        mine = {}
        for name, attr in ((words.CHECKS, "checks_btn"), (words.READ_ALOUD, "tts_speak_btn")):
            btn = getattr(self.ce, attr, None)
            if btn is None:
                continue
            self.ribbon.rows[wr.REVIEW].removeWidget(btn)
            self.lent.append(btn)
            self._dress(btn, False)
            mine[name] = btn
            self.menus[name] = btn.menu()
        order = [*mine, *self.pages]
        self.buttons = {**mine, **self.buttons}
        self.menus = {name: self.menus[name] for name in order}

    def _dress(self, btn: QToolButton, small: bool) -> None:
        plain(btn, 11 if small else 12, SMALL_PAD if small else PAD)
        if btn.popupMode() == QToolButton.ToolButtonPopupMode.MenuButtonPopup:
            wr._split_button(btn, 13 if small else 15)
        wr.focus_ring(btn)

    def draw_small(self, small: bool) -> None:
        """The line's tools a size smaller, or as they were."""
        if small == self.small:
            return
        self.small = small
        improve = [w for w in _widgets(self.ribbon.rows[wr.HOME])
                   if w.inherits("QToolButton") and w.property("text") == wr.IMPROVE]
        for btn in (*self.buttons.values(), self.more, *improve):
            self._dress(_as(btn, QToolButton), small)
        for box in (self.ce.font_combo, self.ce.heading_combo):
            sheet = (box.styleSheet() or "").replace(SMALL_BOX, "")
            box.setStyleSheet(sheet + SMALL_BOX if small else sheet)
        self.ce.font_combo.setMaximumWidth(FONT_SMALL if small else FONT_WIDE)

    def _say_checks(self) -> None:
        """Checks' words on a small line: its count, or off. What else it says
        (drafting, highlights hidden) is in its tooltip and its menu, and is
        on the button again where there is room."""
        btn = self.buttons.get(words.CHECKS)
        if btn is None:
            return
        if self.small:
            short = btn.text().replace(words.DRAFTING_MARK, "").replace(words.HIDDEN, words.OFF)
            if short != btn.text():
                btn.setText(short)
                self._shortened = True
        elif self._shortened:
            self._shortened = False
            self.ce._update_checks_button()

    def give_back(self) -> None:
        self.draw_small(False)
        for n, btn in enumerate(self.lent):
            self.ribbon.rows[wr.REVIEW].insertWidget(n, btn)
            btn.show()
        self.lent = []

    # ── The menus, read from the pages ──────────────────────────────

    def new_menu(self, menu: QMenu) -> QMenu:
        sub = QMenu(menu)
        sub.setToolTipsVisible(True)
        self._made.setdefault(_addr(menu), []).append(sub)
        return sub

    def _empty(self, menu: QMenu) -> None:
        menu.clear()
        for sub in self._made.pop(_addr(menu), []):
            if not _gone(sub):
                sub.deleteLater()

    def fill(self, name: str) -> None:
        """The menu of ``name`` as its page is now; Checks' and Read aloud's
        bring themselves up to date."""
        if name not in self.pages:
            self.menus[name].aboutToShow.emit()
            return
        self.ribbon.tab_shown.emit(name)           # the page brings itself up to date, as ever
        menu, row = self.menus[name], self.ribbon.rows[name]
        self._empty(menu)
        for w in _widgets(row):
            if _put_away(w):
                continue
            if _is_divider(w):
                menu.addSeparator()
            else:
                _quiet(_entry, self, menu, w, row)

    def _fill_more(self) -> None:
        menu = self.more.menu()
        self._empty(menu)
        row = self.ribbon.rows[wr.HOME]
        for w in _widgets(row):
            if _addr(w) in self._away and not _is_divider(w):
                _quiet(_entry, self, menu, w, row)
        menu.addSeparator()
        for name, btn in self.buttons.items():
            if btn in self._reading():
                continue                           # it is on the line
            if name in self.pages:
                act = menu.addMenu(self.menus[name])
                act.setText(name)
                act.setToolTip(btn.toolTip())
            else:
                act = _button_entry(self, menu, btn)
            act.setData("line")

    # ── What the code asks to see ───────────────────────────────────

    def _under(self, name: str) -> QPoint:
        btn = self.buttons[name]
        btn = self.more if btn.isHidden() else btn
        return btn.mapToGlobal(btn.rect().bottomLeft())

    def show_feedback(self) -> None:
        """The panel open at Feedback, where it was left."""
        self.ce._show_right_panel(self.ce.feedback_widget)

    def open(self, name: str) -> Optional[QMenu]:
        """The menu ``name`` under its button, and that menu; Home is always
        in view. A page whose tools have a home elsewhere opens that: Review
        is Checks ▾, Tests is Feedback's More reports ▾."""
        if not self.isVisible():
            return None
        if name == wr.TESTS and name not in self.menus:
            return self.way.open_menu()
        if name == words.FEEDBACK:
            self.show_feedback()
            return None
        name = words.CHECKS if name == wr.REVIEW and name not in self.pages else name
        menu = self.menus.get(name)
        if menu is not None:
            menu.popup(self._under(name))
        return menu

    def bring_up(self, widget: QWidget, row: Any, name: str) -> Optional[_Box]:
        if row.indexOf(widget) < 0:
            return None
        box = _Box(self, widget, row, name)
        box.adjustSize()
        btn = next((b for b in (*self.buttons.values(), self.more) if b.isVisible()), self)
        for n, r in self.ribbon.rows.items():
            if r is row and n in self.buttons:
                btn = self.more if self.buttons[n].isHidden() else self.buttons[n]
            elif r is row:
                btn = self.more
        box.move(btn.mapToGlobal(btn.rect().bottomLeft()))
        box.show()
        widget.setFocus()
        return box

    # ── One line, whatever the width ────────────────────────────────

    def _stays(self, widget: QWidget, level: int) -> bool:
        """Is ``widget`` of Home's on the line at ``level``? 0: all, with the
        menus and Feedback; 1: all, with More ▾; 2: not the font and its size;
        3: nor the heading style; 4: only B, I and U."""
        if level >= 2 and _addr(widget) in self._font:
            return False
        if level >= 3 and _addr(widget) == self._style:
            return False
        return level < 4 or (widget.inherits("QToolButton")
                             and widget.property("text") in ("B", "I", "U"))

    def _plan(self, level: int) -> List[Tuple[QWidget, bool]]:
        """Each widget of Home's, and whether it is on the line; a divider
        only between two that are, and none on a small line. What its own code hid is left out."""
        out: List[Tuple[QWidget, bool]] = []
        divider: Optional[QWidget] = None
        for w in _widgets(self.ribbon.rows[wr.HOME]):
            if _put_away(w) and _addr(w) not in self._away:
                continue
            if _is_divider(w):
                out.append((w, False))
                divider = w if not self.small and any(on for _w, on in out) else None
                continue
            on = self._stays(w, level)
            if on and divider is not None:
                out = [(x, y or _addr(x) == _addr(divider)) for x, y in out]
                divider = None
            out.append((w, on))
        return out

    def _home_wide(self, level: int, gap: Optional[int] = None) -> int:
        gap = self.gap if gap is None else gap
        shown = [divider_width(gap) if _is_divider(w) else _wide(w)
                 for w, on in self._plan(level) if on]
        return sum(shown) + gap * max(0, len(shown) - 1)

    def _need(self, level: int, gap: Optional[int] = None) -> int:
        gap = self.gap if gap is None else gap
        tail = ([] if self.small else [divider_width(gap)]) + [_wide(b) for b in (
            [*self._reading(), self.more] if level else self.buttons.values())]
        return self._home_wide(level, gap) + sum(tail) + gap * len(tail)

    def _reading(self) -> List[QToolButton]:
        """⏸ or ▶ while it reads: on the line however narrow, but not at the
        cost of B, I and U's line being cut."""
        btn = self.buttons.get(words.READ_ALOUD)
        return [btn] if btn is not None and btn.text()[:1] in ("⏸", "▶") else []

    def _space(self, gap: int) -> None:
        """The gaps on the line and Home's page, and the dividers' widths
        (S.26). Only what changed is set, so ``fit`` does not call itself."""
        self.gap = gap
        if self.layout().spacing() != gap:
            self.layout().setSpacing(gap)
        home = self.ribbon.rows[wr.HOME]
        if home.spacing() != gap:
            home.setSpacing(gap)
        wide = divider_width(gap)
        for w in [self.divider] + [w for w in _widgets(home) if _is_divider(w)]:
            if w.minimumWidth() != wide or w.maximumWidth() != wide:
                w.setFixedWidth(wide)

    def fit(self) -> None:
        if self._busy or self.put_by or _gone(self.ribbon) or _gone(self.ribbon.stack):
            return
        self._busy = True
        try:
            room = self.width()
            body = _body_px()
            want, low = gaps(room, body)
            self.draw_small(room < small_under(body))
            low -= self.small                      # a last px each before anything folds
            self._say_checks()
            # The least gap decides what folds; then the widest gap that fits.
            level = next((n for n in range(MOST) if self._need(n, low) <= room), MOST)
            self._space(next((g for g in range(want, low - 1, -1)
                              if self._need(level, g) <= room), low))
            self.level = level
            plan = self._plan(level)
            for w, on in plan:
                (self._away.discard if on else self._away.add)(_addr(w))
                if _put_away(w) == on:
                    w.setVisible(on)
            here = self._reading() if level else list(self.buttons.values())
            for btn in self.buttons.values():
                btn.setVisible(btn in here)
            self.more.setVisible(level > 0)
            self.divider.setVisible(not self.small)
            top = self.ribbon.rows[wr.HOME].contentsMargins().top()
            tall = max((w.sizeHint().height() for w, on in plan if on and not _is_divider(w)),
                       default=0)
            size = QSize(self._home_wide(level), tall + top)
            if self.ribbon.stack.size() != size or self.ribbon.stack.maximumSize() != size:
                self.ribbon.stack.setFixedSize(size)
                self.updateGeometry()
            self.layout().activate()               # placed now, not a moment later
        except Exception as e:                     # noqa: BLE001 never escape an event
            print(f"[write line] {e}")
        finally:
            self._busy = False

    def resizeEvent(self, event) -> None:          # noqa: N802
        super().resizeEvent(event)
        self.fit()

    def event(self, event) -> bool:
        if event.type() == QEvent.Type.LayoutRequest and not self._busy:
            soon(self.fit, self)                   # LF.6: Checks' count or Pause changed its words
        return super().event(event)

    def showEvent(self, event) -> None:            # noqa: N802
        super().showEvent(event)
        self.fit()                                 # styled now: the widths are the real ones

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:   # noqa: N802
        if event.type() == QEvent.Type.LayoutRequest and not self._busy:
            soon(self.fit, self)                   # a tool of Home's came, went or changed
        return False

    def sizeHint(self) -> QSize:                   # noqa: N802
        return QSize(self._need(0), super().sizeHint().height())

    def minimumSizeHint(self) -> QSize:            # noqa: N802
        """As narrow as it can fold, so it never makes the page wider."""
        return QSize(self._need(MOST, gaps(0, _body_px())[1]),
                     super().minimumSizeHint().height())


# ── Call lines (rule 14) ───────────────────────────────────────────────

def dress(ce: Any) -> Optional[Line]:
    """The chapter editor's call line, after its ribbon and all that joins
    it are built."""
    ribbon = getattr(ce, "write_ribbon", None)
    if ribbon is None:
        return None
    try:
        ribbon.show_tab(wr.HOME)
        ribbon.line = line = Line(ribbon, ce)
        ribbon.strip.hide()                        # the tab names and Companion: kept, not drawn
        ribbon.layout().addWidget(line)
        return line
    except Exception as e:                         # noqa: BLE001 never lose a tool
        fall_back(ribbon, e)
        return None


def fall_back(ribbon: Any, why: Any = "asked for") -> None:
    """The tab names drawn again for this run, as before E.3."""
    print(f"[write line] not available: {why}")
    from src.ui import page_sheet
    line, ribbon.line = ribbon.line, None
    for made in kids(ribbon, Line):         # half made, too
        line = made
    ribbon.rows[wr.HOME].setSpacing(4)
    if line is not None:
        line.put_by = True                         # it fits nothing from here on
        line.hide()
        line.give_back()
        for w in _widgets(ribbon.rows[wr.HOME]):
            if _addr(w) in line._away:
                w.show()
    ribbon.stack.setMinimumSize(0, 0)
    ribbon.stack.setMaximumSize(NO_LIMIT, NO_LIMIT)
    ribbon.layout().addWidget(ribbon.stack)
    ribbon.strip.show()
    ribbon.stack.show()
    ribbon.show_tab(wr.HOME)
    page_sheet.one_row(ribbon)

    def say() -> None:
        bar = getattr(ribbon.window(), "statusBar", None)
        if callable(bar):
            bar().showMessage(words.TOOLS_FAILED, 10000)
    soon(lambda: _quiet(say), ribbon, ms=1500)
