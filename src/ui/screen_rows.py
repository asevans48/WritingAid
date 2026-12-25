"""The screens as rows of the list at the left (piece E.2b;
docs/publishing/simple_layout.md, *The list is the way round*).

The two lines of tabs above the screens are built and no longer drawn. Each
screen is a row of the list instead:

* **the project's** (Characters, World with Timeline, Encyclopedia and Changes under
  it, Prose Profile, Visuals) under the project's row (E.13,
  ``project_root``), above its subprojects, opened and closed by
  **Screens ▾** on the card (``layout/project_rows_open``);
* **the open subproject's** (Plot, Revise, Publish, Studio, in the tabs' own
  order) under its row and above its parts. Write is the subproject's row
  and its parts. Where the open one is an empty first manuscript, which has
  no row, they are under the project's, with a row for Write.

Prose Profile is the project's and is there once: its targets are the
project's, what it measures is the part open in Write, and it has no choice
of parts to open it with.

**A row is its tab, drawn elsewhere.** Its words, icon and place are read
from the main window's tabs each time (:meth:`ScreenRows.refresh`), never
typed here: so a kind's words, "People" for a true story, the Studio second
in a series and a tab a later piece adds are all followed. Right-click gives
the tab's own menu.

**A row is not a part.** Its ``KIND`` is "screen". It cannot be dragged or
dropped on, and a click on it shows the screen and puts the tree's current
item back on the open part. The row of the screen in front is drawn as
chosen by the delegate (:func:`paint`), which is not the selection; the open
part then has a dot only.

**If any of this raises**, the tabs are drawn again for that run
(:func:`fall_back`) and the status bar says so once.
"""

from __future__ import annotations

from typing import Any, Dict, List, NamedTuple, Optional, Tuple

from PyQt6.QtCore import QEvent, QObject, QPoint, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (QAbstractItemView, QFrame, QMenu, QSizePolicy, QStackedWidget, QStyle,
                             QStyledItemDelegate, QStyleOptionViewItem, QTabWidget, QToolButton,
                             QTreeWidget, QTreeWidgetItem)

from src.ui import layout_words as words
from src.ui.soon import soon
from src.ui.kind_words import kids

SCREEN = "screen"                                  # the KIND of a screen's row
OUT = Qt.ItemDataRole.UserRole + 15                # the screen is in its own window
OPEN_KEY = "layout/project_rows_open"
TOLD_KEY = "layout/told"
SHORT = 700                                        # a window under this starts with them closed
#: A screen's key where ``GROUPS`` and the unit call it differently.
_KEYS = {"publishing": "publish", "video_studio": "studio"}
WRITE, WORLD = "write", "world"
UNDER_WORLD = ("timeline", "encyclopedia", "changes")      # PC.8: World ▸ Changes


class Row(NamedTuple):
    key: str
    text: str
    icon: Any
    tip: str
    out: bool

    @property
    def said(self) -> Tuple[Any, ...]:
        return self.key, self.text, self.icon.cacheKey(), self.tip, self.out


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:                              # noqa: BLE001
        return obj is None


def _roles():
    from src.ui import manuscript_tree as mt
    return mt.KIND, mt.SCOPE, mt.CHAPTER


def _item(row: Row) -> QTreeWidgetItem:
    kind, scope, _cid = _roles()
    item = QTreeWidgetItem([row.text])
    item.setData(0, kind, SCREEN)
    item.setData(0, scope, row.key)
    item.setData(0, OUT, row.out)
    if not row.icon.isNull():
        item.setIcon(0, row.icon)
    item.setToolTip(0, row.tip)
    if row.out:
        item.setData(0, Qt.ItemDataRole.AccessibleTextRole, f"{row.text}, {words.ROW_OUT}")
    item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
    return item


def _put(parent: Any, at: int, row: Row) -> QTreeWidgetItem:
    parent.insertChild(at, _item(row))
    item = parent.child(at)
    item.setFirstColumnSpanned(True)
    return item


# ── The project's rows, as they were drawn before E.13 ─────────────────

class ProjectRows(QTreeWidget):
    """The project's screens in a list of their own, between its card and the
    tree (E.2b). Built and not drawn since E.13, whose one tree has them;
    E.12 takes it out."""

    def __init__(self, rows: "ScreenRows"):
        super().__init__(rows.me.left_panel)
        self._screen_rows = rows
        self.setObjectName("projectRows")
        self.setAccessibleName("The project's screens")
        self.setHeaderHidden(True)
        self.setIndentation(14)
        self.setItemsExpandable(False)
        self.setExpandsOnDoubleClick(False)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.setItemDelegate(_Delegate(self))
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._menu)
        self.itemClicked.connect(lambda item, _c: rows.open_item(item))
        from src.ui import seen
        from src.ui.styles import T
        from src.ui.ui_kit import PALETTE
        self.setStyleSheet(
            "QTreeWidget#projectRows { background: transparent; border: none; outline: none;"
            " padding: 0 5px; }"
            " QTreeWidget#projectRows::item { padding: 5px 4px; border: none;"
            f" color: {PALETTE['text_dark']}; }}"
            " QTreeWidget#projectRows::item:selected { background: "
            f"{T[seen.FILL]}; color: {T['on-primary']}; }}"
            f" QTreeWidget#projectRows::item:hover:!selected {{ background: {T['hover-wash']}; }}")

    def fill(self, tops: List[Row], under: List[Row]) -> None:
        self.clear()
        _kind, scope, _cid = _roles()
        for row in tops:
            item = _item(row)
            self.addTopLevelItem(item)
            if row.key == WORLD:
                for sub in under:
                    item.addChild(_item(sub))
                item.setExpanded(True)
        self.updateGeometry()

    def _rows_height(self) -> int:
        total, index = 0, self.model().index(0, 0)
        while index.isValid():
            total += self.rowHeight(index)
            index = self.indexBelow(index)
        return total

    def sizeHint(self) -> QSize:                   # noqa: N802 (Qt)
        return QSize(super().sizeHint().width(), self._rows_height() + 2)

    def minimumSizeHint(self) -> QSize:            # noqa: N802 (Qt): then it scrolls
        return QSize(super().minimumSizeHint().width(), min(self._rows_height() + 2, 84))

    def drawBranches(self, painter, rect, index) -> None:   # noqa: N802 (Qt): always open, no ▸
        pass

    def showEvent(self, event) -> None:            # noqa: N802 (Qt): the app's font may have come
        super().showEvent(event)
        self.updateGeometry()

    def keyPressEvent(self, event) -> None:        # noqa: N802 (Qt)
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space) \
                and self.currentItem() is not None:
            self._screen_rows.open_item(self.currentItem())
            event.accept()
            return
        super().keyPressEvent(event)

    def _menu(self, pos: QPoint) -> None:
        item = self.itemAt(pos)
        if item is not None:
            self._screen_rows.menu_exec(item, self.viewport().mapToGlobal(pos))


class _Delegate(QStyledItemDelegate):
    def paint(self, painter, option, index) -> None:
        if not paint(self, painter, option, index):
            super().paint(painter, option, index)


# ── Drawn ──────────────────────────────────────────────────────────────

def paint(delegate: Any, painter: QPainter, option: Any, index: Any) -> bool:
    """A screen's row, as chosen when its screen is in front; the dot of the
    open part while another screen is. False when the row is drawn as before.
    Never raises (a paint is a slot)."""
    try:
        return _paint(delegate, painter, option, index)
    except Exception as e:                         # noqa: BLE001
        print(f"[screen rows] paint: {e}")
        return False


def _paint(delegate: Any, painter: QPainter, option: Any, index: Any) -> bool:
    view = delegate.parent()
    rows = getattr(view, "_screen_rows", None)
    if rows is None:
        return False
    kind, scope, cid = _roles()
    what = index.data(kind)
    if what == "project":                          # E.13: its screens put away and one in front
        from src.ui.screen_lines import PROJECT_LINE
        if rows.is_open() or rows.front not in PROJECT_LINE:
            return False
        opt = QStyleOptionViewItem(option)
        opt.state |= QStyle.StateFlag.State_Selected
        QStyledItemDelegate.paint(delegate, painter, opt, index)
        return True
    if what != SCREEN:
        if rows.front != WRITE and index.data(cid) and index.data(cid) == rows.open_part() \
                and (index.data(scope) or None) == rows.tree._active():
            _dot(painter, option.rect)
        return False
    opt = QStyleOptionViewItem(option)
    chosen = index.data(scope) == rows.front
    if chosen:
        from src.ui import seen
        from src.ui.styles import T
        opt.state |= QStyle.StateFlag.State_Selected
        painter.fillRect(0, opt.rect.y(), opt.rect.x(), opt.rect.height(), QColor(T[seen.FILL]))
    QStyledItemDelegate.paint(delegate, painter, opt, index)
    chosen = bool(opt.state & QStyle.StateFlag.State_Selected)
    if index.data(OUT):
        _note(delegate, painter, opt, index, chosen)
    if view.hasFocus() and view.currentIndex() == index and not chosen:
        from src.ui.styles import T                # the keyboard is here
        painter.save()
        painter.setPen(QPen(QColor(T["primary"]), 1))
        painter.drawRect(opt.rect.adjusted(0, 0, -1, -1))
        painter.restore()
    return True


def _dot(painter: QPainter, rect: Any) -> None:
    from src.ui.styles import T
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(T["primary"]))
    painter.drawEllipse(QRectF(rect.x() - 9, rect.center().y() - 2.5, 6, 6))
    painter.restore()


def _note(delegate: Any, painter: QPainter, option: Any, index: Any, chosen: bool) -> None:
    """"in its own window", small, after the name, as much as fits."""
    from src.ui.styles import T
    from src.ui.ui_kit import PALETTE
    opt = QStyleOptionViewItem(option)
    delegate.initStyleOption(opt, index)
    widget = opt.widget
    room = widget.style().subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, widget)
    left = room.x() + QFontMetrics(opt.font).horizontalAdvance(opt.text) + 12
    font = QFont(opt.font)
    font.setPixelSize(11)
    width = room.right() - left
    if width < 24:
        return
    painter.save()
    painter.setFont(font)
    painter.setPen(QColor(T["on-primary"] if chosen else PALETTE["ink_soft"]))
    painter.drawText(QRectF(left, room.y(), width, room.height()),
                     int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                     QFontMetrics(font).elidedText(words.ROW_OUT, Qt.TextElideMode.ElideRight, width))
    painter.restore()


# ── The rows and the tabs they are read from ───────────────────────────

class ScreenRows(QObject):

    def __init__(self, main_window: Any):
        super().__init__(main_window)
        self.mw = main_window
        self.me = main_window.manuscript_editor
        self.tree = self.me.manuscript_tree
        self.groups = main_window.screen_groups
        self.lines = main_window.screen_lines
        self.head = self.me.chapters_head
        self.tabs: QTabWidget = self.groups.tabs
        self.front = WRITE
        room = QPixmap(16, 2)                      # the two under World start where its name does
        room.fill(Qt.GlobalColor.transparent)
        self._blank = QIcon(room)
        self._pages: Dict[str, Any] = {}
        self._drawn: Tuple[Any, ...] = ()
        self._open = self._world_open = True
        self.list = ProjectRows(self)              # not drawn (E.13); E.12 takes it out
        lay = self.me.left_panel.layout()
        lay.insertWidget(lay.indexOf(self.head) + 1, self.list)
        self.list.hide()
        self.button = self._button()
        self.tree._screen_rows = self
        self.head.rows = self
        self.set_open(stored_open() is not False)
        self.tabs.currentChanged.connect(self._changed)
        self._stack = self.tabs.findChild(QStackedWidget, "qt_tabwidget_stackedwidget",
                                          Qt.FindChildOption.FindDirectChildrenOnly)
        for watched in (main_window, self._stack):
            if watched is not None:
                watched.installEventFilter(self)

    def _button(self) -> QToolButton:
        from src.ui import list_strip
        btn = QToolButton(self.head)
        list_strip._look(btn)
        btn.setToolTip(words.ROWS_TIP)
        btn.setAccessibleName("Screens")
        btn.setProperty("kind_words_skip", True)
        btn.clicked.connect(self._toggle)
        line = self.head.first_line                # PROJECT … ‹ List
        line.insertWidget(line.count() - 1, btn)
        btn.show()
        return btn

    # ── Read from the tabs ─────────────────────────────────────────────

    def _row(self, index: int) -> Row:
        page = QTabWidget.widget(self.tabs, index)
        unit = self.groups._unit_for_page(page)
        text = self.tabs.tabText(index)
        key = _KEYS.get(unit.key, unit.key) if unit is not None else f"page:{text}"
        self._pages[key] = page
        from src.ui.screen_groups import _plain_name
        name, more = _plain_name(text), self.tabs.tabToolTip(index)
        out = bool(unit is not None and unit.is_out)
        if out:
            tip = words.ROW_TIP_OUT.format(name=name)
        else:
            tip = words.ROW_TIP.format(name=f"{name}: {more}" if more and more != name else name)
        return Row(key, text, self.tabs.tabIcon(index), tip, out)

    def read(self) -> Tuple[List[Row], List[Row], List[Row]]:
        """(the project's, the three under World, the subproject's), in order."""
        from src.ui import project_title
        from src.ui.screen_lines import PROJECT_LINE
        self._pages = {}
        found = {r.key: r for r in (self._row(i) for i in range(self.tabs.count()))}
        tops = [found[k] for k in PROJECT_LINE if k in found]
        links = project_title.link_words(getattr(self.mw, "current_project", None))
        under = [Row(k, links[k], self._blank, words.ROW_TIP.format(name=f"World: {links[k]}"), False)
                 for k in UNDER_WORLD]
        return tops, under, [r for k, r in found.items() if k not in PROJECT_LINE]

    def refresh(self) -> None:
        """Every row as its tab is now."""
        tops, under, subs = self.read()
        if tuple(r.said for r in tops + under + subs) != self._drawn:
            self._fill_tree(tops, under, subs)
            self._mark()
        front = self._front_key()
        if front != self.front:
            self.front = front
            self._mark()

    def drawn_in_tree(self) -> None:
        """The tree was built again: its rows are put back."""
        self._fill_tree(*self.read())

    def _fill_tree(self, tops: List[Row], under: List[Row], subs: List[Row]) -> None:
        kind, _scope, _cid = _roles()
        tree = self.tree
        project = tree.home()
        blocked = tree.blockSignals(True)
        try:
            for parent in [project, *tree.rows()]:
                for n in reversed(range(parent.childCount())):
                    if parent.child(n).data(0, kind) == SCREEN:
                        parent.takeChild(n)
            for n, row in enumerate(tops):         # E.13: the project's, under its row
                item = _put(project, n, row)
                if row.key == WORLD:
                    for m, sub in enumerate(under):
                        _put(item, m, sub)
                    item.setExpanded(self._world_open)
                item.setHidden(not self._open)
            home = tree.manuscript_item(tree._active())
            if home is None:                       # nothing open, or the empty first manuscript:
                for n, row in enumerate(subs):     # each screen is still a row, Write too
                    _put(project, len(tops) + n, row)
            else:
                shown = home.isExpanded() or not home.childCount()
                placed = [r for r in subs if r.key != WRITE]
                for n, row in enumerate(placed):
                    _put(home, n, row)
                from src.ui import prose_levels          # PC.3: Prose Profile of the subproject
                extra = prose_levels.sub_row(tops)
                if extra is not None:
                    _put(home, len(placed), extra)
                home.setExpanded(shown)
            self._drawn = tuple(r.said for r in tops + under + subs)
        finally:
            tree.blockSignals(blocked)

    def folded(self, item: Any, expanded: bool) -> None:
        """World's ▸: kept while the app is open."""
        if item.data(0, _roles()[1]) == WORLD:
            self._world_open = expanded

    # ── Which is in front ──────────────────────────────────────────────

    def _front_key(self) -> str:
        page = QTabWidget.widget(self.tabs, self.tabs.currentIndex())
        unit = self.groups._unit_for_page(page)
        if unit is not None:
            return _KEYS.get(unit.key, unit.key)
        return f"page:{self.tabs.tabText(self.tabs.currentIndex())}" if page is not None else WRITE

    def _changed(self, *_: Any) -> None:
        refresh(self.mw)

    def open_part(self) -> Optional[str]:
        return getattr(self.me, "_current_chapter_id", None)

    def _open_item(self) -> Optional[QTreeWidgetItem]:
        """The tree's row of the open part, else of the open subproject, else
        the project's (E.13: it stands for an empty first manuscript)."""
        from src.ui import project_root
        tree, cid = self.tree, self.open_part()
        item = tree.chapter_item(tree._active(), cid) if cid else None
        if item is None:
            item = tree.manuscript_item(tree._active())
        return item if item is not None else project_root.of(tree)

    def _mark(self) -> None:
        """The tree's current item is the open part; it is drawn as chosen
        only while Write is in front."""
        tree, item = self.tree, self._open_item()
        from PyQt6.QtCore import QItemSelectionModel
        flag = QItemSelectionModel.SelectionFlag
        blocked, scrolls = tree.blockSignals(True), tree.hasAutoScroll()
        tree.setAutoScroll(False)                  # a click on a row never moves the list
        try:
            current = tree.currentItem()
            on_row = current is not None and current.data(0, _roles()[0]) == SCREEN
            on_project = item is not None and item.data(0, _roles()[0]) == "project"
            if self.front != WRITE or on_project:  # (then Write is a row, drawn as chosen)
                if item is not None:
                    tree.setCurrentItem(item, 0, flag.NoUpdate)
                tree.clearSelection()
            elif item is not None and (on_row or not tree.selectedItems()):
                tree.setCurrentItem(item, 0, flag.ClearAndSelect | flag.Rows)
        finally:
            tree.setAutoScroll(scrolls)
            tree.blockSignals(blocked)
        tree.viewport().update()

    # ── A row chosen ───────────────────────────────────────────────────

    def open_item(self, item: Any) -> None:
        try:
            from src.ui import prose_levels          # PC.3: a Prose Profile row starts at its level
            if prose_levels.from_row(self.mw, item.data(0, _roles()[1])):
                self.refresh()
                self._mark()
                return
            self.open(item.data(0, _roles()[1]))
        except Exception as e:                     # noqa: BLE001 never escape a slot
            print(f"[screen rows] could not open: {e}")

    def open(self, key: str) -> None:
        """Show the screen; the open part, the hidden list and the project
        are as they were."""
        from src.ui import prose_levels
        if key in UNDER_WORLD:
            from src.ui import project_title
            project_title.go(self.mw, key)
        elif key == prose_levels.SUB_ROW:          # PC.3: the open subproject as a whole
            prose_levels.from_row(self.mw, key)
        else:
            page = self._pages.get(key)
            if not _deleted(page):
                self.groups.show(self.groups._screen_in(page))
        self.refresh()
        self._mark()

    def menu(self, key: str) -> Optional[QMenu]:
        """The menu its tab has."""
        from src.ui import prose_levels               # PC.3: the row under the subproject: its tab's
        key = prose_levels.PROSE_ROW if key == prose_levels.SUB_ROW else key
        page = self._pages.get(WORLD if key in UNDER_WORLD else key)
        unit = self.groups._unit_for_page(page) if not _deleted(page) else None
        if unit is None:
            return None
        menu = QMenu(self.list)
        self.groups._menu_for(menu, unit)
        return menu

    def menu_exec(self, item: Any, at: QPoint) -> None:
        try:
            menu = self.menu(item.data(0, _roles()[1]))
            self._mark()                           # the right click made the row current
            if menu is not None:
                menu.exec(at)
                menu.deleteLater()
        except Exception as e:                     # noqa: BLE001
            print(f"[screen rows] menu: {e}")

    # ── The project's rows, open and closed ────────────────────────────

    def is_open(self) -> bool:
        return self._open

    def is_projects(self, item: Any) -> bool:
        """One of the project's own screens, which Screens ▾ puts away."""
        from src.ui.screen_lines import PROJECT_LINE
        kind, scope, _cid = _roles()
        return item.data(0, kind) == SCREEN and item.data(0, scope) in (*PROJECT_LINE, *UNDER_WORLD)

    def set_open(self, shown: bool) -> None:
        self._open = shown
        for item in self.tree.rows():
            if self.is_projects(item):
                item.setHidden(not shown)
        self.button.setText(words.ROWS_OPEN if shown else words.ROWS_SHUT)
        self.head._fit()
        from src.ui import project_title
        project_title.screen_changed(self.me)      # closed, the project's row is drawn as chosen
        self.tree.viewport().update()

    def _room(self) -> None:
        """The list is never dragged so narrow that Screens ▾ and ‹ List are
        cut (once the window, and so its font, is there)."""
        box = getattr(self.mw, "chapters_away", None)
        if _deleted(box):
            return
        lay, edges = self.head.layout(), self.me.left_panel.layout().contentsMargins()
        least = sum(b.sizeHint().width() for b in (self.button, self.me.sidebar_toggle_btn))
        least += 2 * self.head.first_line.spacing() + edges.left() + edges.right() + 4
        least += lay.contentsMargins().left() + lay.contentsMargins().right()
        if box.minimumWidth() < least <= box.maximumWidth():
            box.setMinimumWidth(least)

    def _toggle(self, _checked: bool = False) -> None:
        shown = not self.is_open()
        self.set_open(shown)
        _set(OPEN_KEY, "true" if shown else "false")

    def eventFilter(self, obj, event) -> bool:     # noqa: N802 (Qt)
        t = event.type()
        if t not in (QEvent.Type.ChildAdded, QEvent.Type.ChildRemoved, QEvent.Type.Show):
            return False
        from src.ui.ui_kit import filter_parts           # looks first that it is whole (S.24b)
        if filter_parts(self, obj, "mw", "head") is None \
                and filter_parts(self, obj, "_stack", "mw", "head") is None:
            return False
        if t in (QEvent.Type.ChildAdded, QEvent.Type.ChildRemoved):
            soon(lambda: refresh(self.mw), self, self.mw)       # a tab added, or taken away
        elif t == QEvent.Type.Show and not getattr(self, "_seen", False):
            self._seen = True
            if stored_open() is None and self.mw.height() < SHORT:
                self.set_open(False)
            soon(self._room, self, self.head)
            soon(lambda: tell_where(self.mw), self, self.mw, ms=1500)
        return False


# ── Remembered, and said once ──────────────────────────────────────────

def _get(key: str) -> Optional[str]:
    try:
        from src.ui import ui_kit
        value = ui_kit._settings().value(key)
        return None if value is None else str(value)
    except Exception:                              # noqa: BLE001
        return None


def _set(key: str, value: str) -> None:
    try:
        from src.ui import ui_kit
        s = ui_kit._settings()
        s.setValue(key, value)
        s.sync()
    except Exception as e:                         # noqa: BLE001
        print(f"[screen rows] not remembered: {e}")


def stored_open() -> Optional[bool]:
    """The writer's own choice, None before there is one."""
    value = _get(OPEN_KEY)
    return None if value is None else value.lower() != "false"


def _quietly(main_window: Any, text: str) -> None:
    from src.ui import notify
    if notify.boxes_wanted():                      # never a box to click
        main_window.statusBar().showMessage(text, notify.NOTICE_MS)
    else:
        notify.notice(main_window, "Where things are", text)


def tell(main_window: Any, part: str, text: str) -> bool:
    """Say ``text`` once, ever: ``layout/told`` keeps the parts already said
    ("tabs" and "tools")."""
    told = [p for p in (_get(TOLD_KEY) or "").split() if p]
    if part in told or getattr(main_window, "screen_rows", None) is None:
        return False
    _set(TOLD_KEY, " ".join([*told, part]))
    _quietly(main_window, text)
    return True


def tell_where(main_window: Any) -> bool:
    """Where the tabs (E.2b) and the ribbon's tabs (E.3) went, in one notice:
    only the halves this writer has not been told."""
    told = (_get(TOLD_KEY) or "").split()
    new = [(part, text) for part, text in (("tabs", words.TOLD_TABS), ("tools", words.TOLD_TOOLS))
           if part not in told]
    if not new or getattr(main_window, "screen_rows", None) is None:
        return False
    _set(TOLD_KEY, " ".join([*told, *(part for part, _text in new)]))
    _quietly(main_window, " ".join(text for _part, text in new))
    return True


def first_line_fits(head: Any) -> None:
    """The card's call line: PROJECT gives way where the list is dragged so
    narrow that it, Screens ▾ and ‹ List do not fit on one line."""
    line = getattr(head, "first_line", None)
    if line is None:
        return
    parts = [line.itemAt(i).widget() for i in range(line.count())]
    need = sum(w.sizeHint().width() + line.spacing() for w in parts if w is not None)
    edges = head.layout().contentsMargins()
    head.eyebrow.setVisible(head.rows is None
                            or head.width() >= need + edges.left() + edges.right())


# ── Call lines (rule 14) ───────────────────────────────────────────────

def install(main_window: Any) -> Optional[ScreenRows]:
    """After the list is in its place (``chat_side.install``). With the tabs
    on one line (``screen_lines`` could not be built) the tabs stay."""
    if getattr(main_window, "screen_rows", None) is not None:
        return main_window.screen_rows
    if getattr(main_window, "screen_lines", None) is None:
        return None
    try:
        rows = ScreenRows(main_window)
        main_window.screen_rows = rows
        rows.refresh()
        rows.head._fit()                           # its links are the rows now
        rows.lines.set_drawn(False)
        from src.ui import studio_first; studio_first.install(main_window)   # E.13
        return rows
    except Exception as e:                         # noqa: BLE001 never lose a screen
        fall_back(main_window, e)
        return None


def fall_back(main_window: Any, why: Any) -> None:
    """The tabs drawn again for this run, the rows away, and said once."""
    print(f"[screen rows] not available: {why}")
    mw = main_window
    mw.screen_rows = None
    mw.screen_lines.set_drawn(True)
    try:
        me = mw.manuscript_editor
        tree, head = me.manuscript_tree, me.chapters_head
        tree._screen_rows = head.rows = None
        for rows in kids(mw, ScreenRows):
            for part in (getattr(rows, "list", None), getattr(rows, "button", None)):
                if not _deleted(part):
                    part.hide()
        for part in kids(me.left_panel, ProjectRows):
            part.hide()
        head._fit()
        tree.schedule()
    except Exception as e:                         # noqa: BLE001
        print(f"[screen rows] put away: {e}")
    soon(lambda: _quietly(mw, words.ROWS_FAILED), mw, ms=1500)


def _of(obj: Any) -> Optional[ScreenRows]:
    rows = getattr(obj, "_screen_rows", None)
    return None if rows is None or _deleted(rows) else rows


def refresh(main_window: Any) -> None:
    """The tabs may have changed: each row as its tab is now."""
    rows = getattr(main_window, "screen_rows", None)
    if rows is None or _deleted(rows) or _deleted(rows.tree) or _deleted(rows.tabs):
        return
    try:
        rows.refresh()
    except Exception as e:                         # noqa: BLE001
        fall_back(main_window, e)


def into(tree: Any) -> None:
    """The tree's call line at the end of its rebuild."""
    rows = _of(tree)
    if rows is not None:
        try:
            rows.drawn_in_tree()
        except Exception as e:                     # noqa: BLE001
            fall_back(rows.mw, e)


def mark(tree: Any) -> None:
    """The tree chose a row (a rebuild, Prev, Next): as chosen on Write, the
    dot elsewhere."""
    rows = _of(tree)
    if rows is not None:
        rows._mark()


def opened(tree: Any, was_open: bool) -> None:
    """A part, or the open subproject's row, was chosen: that is Write."""
    rows = _of(tree)
    if rows is None or not was_open:
        return
    from src.ui import list_room, screen_groups
    if not list_room.on_write(rows.mw):
        screen_groups.show(rows.mw, rows.me)
        rows._mark()


def parts_before(parent: Any) -> int:
    """How many of ``parent``'s rows are screens, before its parts."""
    kind = _roles()[0]
    return sum(parent.child(i).data(0, kind) == SCREEN for i in range(parent.childCount()))


def drop_between(tree: Any, item: Any, below: bool) -> Optional[Tuple[str, Optional[str], int]]:
    """A screen's row takes no drop; the gap under the last one is the place
    above the first part."""
    parent = item.parent()
    if below and parent is not None and tree.where(parent)[0] == "manuscript" \
            and parent.indexOfChild(item) == parts_before(parent) - 1:
        return ("into", tree.where(parent)[1], 0)
    return None
