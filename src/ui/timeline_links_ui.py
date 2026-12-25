"""The project's timeline ties the subprojects together, on screen (piece
J.8; subprojects.md, *The project's timeline*).

The data is ``src/data/timeline_links.py``; this module draws it, from
both sides. It is optional: a writer who never connects anything sees one
more row in each box and nothing else.

* **World ▸ History & Timeline** (``timeline_builder.py`` calls in):
  - the event's box gains one row, **Appears in**: the connections as
    chips, and a plain **Change… ▾** whose list (it scrolls) names each
    subproject (tick: the whole subproject) with its plot's events and
    subplots under it. A linked plot item is listed under its owner only.
    What is ticked is kept when the box is saved; Cancel changes nothing.
  - the list shows a chip for each subproject an event appears in (its
    name, elided; over three, "+2"); the filter row gains **Subproject:
    All ▾** in a project with more than one, and the drawn timeline shows
    what that filter leaves.
  - removing an event that has connections says how many; they are kept.
* **Plot** (``plot_event_editor.py`` and the subplot box call in): the
  box gains **On the project's timeline**: the connected events' names and
  dates as links (each saves the box and goes to World ▸ History &
  Timeline with the event chosen), **Connect… ▾** (the timeline's events,
  by date) and **Add to the project's timeline** (made when the box is
  saved, through the World screen's own way of adding an event; the
  status bar says so, with Undo).

Every slot catches its own errors (rule 7).
"""

from __future__ import annotations

import html as _html
import uuid
from typing import Any, Callable, Dict, List, Optional, Set

from src.data import timeline_links as tl
from src.ui import subproject_words as sw
from src.ui.seen import word_ink

CHIPS = 0x0100 + 81                 # Qt.UserRole + 81: an event row's chips
FILTER_NAME = "timelineSubprojectFilter"
ROW_NAME = "timelineAppearsIn"
PLOT_ROW_NAME = "plotOnTimeline"
CHIP_NAME_MAX = 16
SHOWN_CHIPS = 3


def _esc(text: str) -> str:
    return _html.escape(text or "", quote=False)


def _safe(fn: Callable, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot
        print(f"[timeline links] {getattr(fn, '__name__', 'slot')}: {e}")
        return None


def _alive(w: Any) -> bool:
    if w is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(w)
    except Exception:
        return True


# ── Finding the project and the screens ────────────────────────────────

def host_of(widget: Any) -> Any:
    """The window that holds ``current_project`` (the main window), up the
    parents of ``widget``; None when there is none."""
    w = widget
    while w is not None and _alive(w):
        if hasattr(w, "current_project"):
            return w
        try:
            w = w.parentWidget()
        except Exception:
            return None
    return None


def project_of(widget: Any) -> Any:
    """The open project, from the main window above ``widget``, else from
    the World screen's own reference (``set_project``)."""
    host = host_of(widget)
    if host is not None:
        return getattr(host, "current_project", None)
    w = widget
    while w is not None and _alive(w):
        p = getattr(w, "_project", None)
        if p is not None:
            return p
        try:
            w = w.parentWidget()
        except Exception:
            return None
    return None


def builder_of(mw: Any) -> Any:
    """World ▸ History & Timeline's widget, if built."""
    world = getattr(mw, "worldbuilding_widget", None)
    b = getattr(world, "history_widget", None)
    return b if _alive(b) else None


def world_events(mw: Any, project: Any) -> List[Any]:
    """The timeline's events as the World screen holds them (its unsaved
    edits included), else as the project holds them."""
    b = builder_of(mw)
    if b is not None:
        return list(b.events)
    wb = getattr(project, "worldbuilding", None)
    return list(getattr(wb, "historical_events", None) or [])


def _plot_widget(mw: Any) -> Any:
    w = getattr(mw, "story_planning_widget", None)
    return w if _alive(w) else None


def shown_key(mw: Any, project: Any) -> str:
    """The scope key owning the plot the Plot screen shows (the first's
    when the open subproject shares it)."""
    from src.data import plot_links
    from src.ui import subproject_plot_ui as spu
    w = _plot_widget(mw)
    scope = getattr(w, "_plot_scope", spu.UNSET) if w is not None else spu.UNSET
    if scope is spu.UNSET:
        scope = spu.open_scope(project)
    return plot_links._reading_key(project, scope)


def live_extra(mw: Any, project: Any) -> Dict[str, Set[str]]:
    """The Plot screen's items not yet read back into the plot, counted as
    here (a plot event added a moment ago)."""
    w = _plot_widget(mw)
    pm = getattr(w, "plot_manager", None)
    if pm is None or project is None:
        return {}
    try:
        key = shown_key(mw, project)
        return {f"{key}/{tl.EVENT}": {e.id for e in pm.freytag_pyramid.events if e.id},
                f"{key}/{tl.SUBPLOT}": {s.id for s in pm.subplots if s.id}}
    except Exception:
        return {}


def _items(mw: Any, project: Any, key: str, kind: str) -> List[Any]:
    """A scope's own plot events or subplots: the Plot screen's when it
    shows that plot, else the plot's."""
    w = _plot_widget(mw)
    pm = getattr(w, "plot_manager", None)
    if pm is not None and project is not None:
        try:
            if shown_key(mw, project) == key:
                return list(pm.freytag_pyramid.events if kind == tl.EVENT else pm.subplots)
        except Exception:
            pass
    return tl.items_of(tl.own_plot(project, key), kind)


def name_of(project: Any, scope: Any) -> str:
    from src.data import plot_links
    return plot_links.name_of(project, scope)


def _elide(text: str, limit: int = CHIP_NAME_MAX) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def _several(project: Any) -> bool:
    return bool(project is not None and getattr(project, "subprojects", None))


# ── The list: chips, the Subproject filter, the drawn timeline ─────────

def chips_for(names: List[str]) -> List[str]:
    """Up to three names, elided; over three, the rest as "+2"."""
    if len(names) <= SHOWN_CHIPS:
        return [_elide(n) for n in names]
    return [_elide(n) for n in names[:SHOWN_CHIPS]] + [f"+{len(names) - SHOWN_CHIPS}"]


def attach_list(builder: Any) -> None:
    """The chips' painter on the list and Subproject: All ▾ in the filter
    row (hidden with one subproject). Made once."""
    if getattr(builder, "_tl_attached", False):
        return
    builder._tl_attached = True
    from PyQt6.QtWidgets import QComboBox, QLabel
    _paint_chips(builder)
    fs = getattr(builder, "filter_sort", None)
    if fs is None:
        return
    label = QLabel(sw.TL_FILTER)
    from src.ui.ui_kit import PALETTE
    label.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 11px;")
    combo = QComboBox()
    combo.setObjectName(FILTER_NAME)
    combo.setMinimumWidth(100)
    combo.addItem(sw.TL_ALL, "")
    sw.mark(label)
    sw.mark(combo)
    lay = fs.layout()
    at = 3 if hasattr(fs, "type_filter_combo") else 1
    lay.insertWidget(at, label)
    lay.insertWidget(at + 1, combo)
    label.setVisible(False)
    combo.setVisible(False)
    builder._tl_filter = combo
    builder._tl_filter_label = label

    def changed(_i):
        builder._update_list()
        builder._update_timeline()
    combo.currentIndexChanged.connect(lambda i: _safe(changed, i))


def _paint_chips(builder: Any) -> None:
    """The chips' painter on the list (once the list is made)."""
    lst = getattr(builder, "event_list", None)
    if lst is None or getattr(builder, "_tl_delegate", None) is not None:
        return
    builder._tl_delegate = _delegate(lst)         # held: Qt would drop the Python side
    lst.setItemDelegate(builder._tl_delegate)


def _refill_filter(builder: Any, project: Any) -> None:
    combo = getattr(builder, "_tl_filter", None)
    if combo is None:
        return
    several = _several(project)
    want = [(sw.TL_ALL, "")]
    if several:
        want += [(name_of(project, s), tl._key(s)) for s in tl.scopes(project)]
    have = [(combo.itemText(i), combo.itemData(i)) for i in range(combo.count())]
    if have != want:
        keep = combo.currentData() or ""
        combo.blockSignals(True)
        combo.clear()
        for text, key in want:
            combo.addItem(text, key)
        at = max(0, combo.findData(keep)) if keep else 0
        combo.setCurrentIndex(at)
        combo.blockSignals(False)
    combo.setVisible(several)
    builder._tl_filter_label.setVisible(several)


def _chosen_key(builder: Any) -> str:
    combo = getattr(builder, "_tl_filter", None)
    if combo is None or combo.isHidden():
        return ""
    return combo.currentData() or ""


def filtered(builder: Any, events: List[Any]) -> List[Any]:
    """``events`` with the Subproject filter applied."""
    key = _safe(_chosen_key, builder) or ""
    if not key:
        return events
    project = project_of(builder)
    if project is None:
        return events
    extra = live_extra(host_of(builder), project)
    return [ev for ev in events
            if key in {tl._key(s) for s in tl.scopes_of(project, ev.id, extra)}]


def drawn(builder: Any, events: List[Any]) -> List[Any]:
    """What the drawn timeline shows: every event, or those the Subproject
    filter leaves."""
    out = _safe(filtered, builder, events)
    return events if out is None else out


def mark_list(builder: Any) -> None:
    """Put each row's chips on it and refill the Subproject filter."""
    project = project_of(builder)
    _refill_filter(builder, project)
    _paint_chips(builder)
    lst = getattr(builder, "event_list", None)
    if lst is None or project is None:
        return
    from PyQt6.QtCore import Qt
    if not tl.has_any(project):
        return
    extra = live_extra(host_of(builder), project)
    for i in range(lst.count()):
        item = lst.item(i)
        eid = item.data(Qt.ItemDataRole.UserRole)
        names = [name_of(project, s) for s in tl.scopes_of(project, eid, extra)]
        if names:
            item.setData(CHIPS, chips_for(names))
            item.setToolTip(sw.TL_LIST_TIP.format(names=", ".join(names)))


def _delegate(parent: Any) -> Any:
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QColor, QFontMetrics, QPainter, QPen
    from PyQt6.QtWidgets import QStyle, QStyleOptionViewItem, QStyledItemDelegate

    class _Chips(QStyledItemDelegate):
        """A row drawn as before, with its subprojects' chips at the right."""

        def paint(self, painter, option, index):         # noqa: N802 (Qt)
            chips = index.data(CHIPS) or []
            if not chips:
                super().paint(painter, option, index)
                return
            try:
                self._paint(painter, option, index, chips)
            except Exception as e:                       # a paint never raises
                print(f"[timeline links] paint: {e}")
                super().paint(painter, option, index)

        def _paint(self, painter, option, index, chips):
            from src.ui.styles import T
            from src.ui.project_title import _chip_font
            opt = QStyleOptionViewItem(option)
            self.initStyleOption(opt, index)
            widget = opt.widget
            style = widget.style() if widget is not None else None
            name = opt.text
            opt.text = ""
            painter.save()
            try:
                if style is not None:
                    style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)
                rect = (style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, widget)
                        if style is not None else opt.rect)
                selected = bool(opt.state & QStyle.StateFlag.State_Selected)
                cf = _chip_font()
                cfm = QFontMetrics(cf)
                fm = QFontMetrics(opt.font)
                widths = [cfm.horizontalAdvance(c) + 14 for c in chips]
                room = rect.width() - min(rect.width() // 2, 80)
                shown = list(chips)
                while shown and sum(widths[:len(shown)]) + 4 * len(shown) > room:
                    shown.pop()                          # narrow: fewer chips, the rest "+n"
                if len(shown) < len(chips):
                    more = len(chips) - len(shown)
                    if chips[-1].startswith("+"):
                        more += int(chips[-1][1:] or 0) - 1
                    tail = f"+{more}"
                    while shown and sum(cfm.horizontalAdvance(c) + 14 for c in shown) \
                            + cfm.horizontalAdvance(tail) + 14 + 4 * (len(shown) + 1) > room:
                        shown.pop()
                        more += 1
                        tail = f"+{more}"
                    shown.append(tail)
                used = sum(cfm.horizontalAdvance(c) + 14 + 4 for c in shown)
                text_room = max(0, rect.width() - used - 6)
                painter.setFont(opt.font)
                painter.setPen(QColor(T["on-primary"]) if selected
                               else opt.palette.color(opt.palette.ColorRole.Text))
                pad = (style.pixelMetric(QStyle.PixelMetric.PM_FocusFrameHMargin, None, widget) + 1
                       if style is not None else 0)          # where the style puts a row's words
                text_room = max(0, text_room - pad)
                painter.drawText(QRectF(rect.x() + pad, rect.y(), text_room, rect.height()),
                                 int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                                 fm.elidedText(name, Qt.TextElideMode.ElideRight, text_room))
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setFont(cf)
                x = rect.right() - used + 4
                h = min(rect.height() - 4, cfm.height() + 4)
                for c in shown:
                    w = cfm.horizontalAdvance(c) + 14
                    r = QRectF(x + 0.5, rect.center().y() - h / 2 + 0.5, w - 1, h)
                    painter.setPen(QPen(QColor(T["on-primary"] if selected else T["primary"]), 1))
                    painter.setBrush(QColor(word_ink("primary-fill", "on-primary") if selected else T["primary-tint"]))
                    painter.drawRoundedRect(r, T["radius-sm"], T["radius-sm"])
                    painter.setPen(QColor(T["on-primary"] if selected else T["primary-text"]))
                    painter.drawText(r, int(Qt.AlignmentFlag.AlignCenter), c)
                    x += w + 4
            finally:
                painter.restore()

    return _Chips(parent)


def remove_note(builder: Any, event_id: str) -> str:
    """For the remove question: "\\n\\nConnected to 3 plot events in 2
    subprojects. They are not deleted." ("" with no connection). The
    connections are kept in the file."""
    project = project_of(builder)
    if project is None:
        return ""
    n = tl.counts(project, event_id, live_extra(host_of(builder), project))
    note = sw.tl_remove_note(n["events"], n["subplots"], n["subprojects"])
    return f"\n\n{note}" if note else ""


# ── The timeline event's box: Appears in ───────────────────────────────

def _conn_text(mw: Any, project: Any, c: tl.Conn) -> str:
    name = name_of(project, tl._scope(c.scope))
    if c.kind == tl.WHOLE:
        return name
    title = next((getattr(x, "title", "") for x in _items(mw, project, c.scope, c.kind)
                  if getattr(x, "id", None) == c.item), "") or "(untitled)"
    if c.kind == tl.SUBPLOT:
        title = sw.TL_SUBPLOT.format(title=title)
    return f"{name} · {title}"


class _Appears:
    """The Appears in row's state: what was stored, what is ticked now."""

    def __init__(self, dialog: Any, project: Any, mw: Any, event_id: str):
        self.dialog, self.project, self.mw, self.event_id = dialog, project, mw, event_id
        extra = live_extra(mw, project)
        self.before: List[tl.Conn] = [tl.Conn(c.scope, c.kind, c.item)
                                      for c in tl.of_event(project, event_id, extra)] \
            if event_id else []
        self.now: List[tl.Conn] = list(self.before)
        self.boxes: List[Any] = []
        self.chips_host: Any = None
        self.button: Any = None
        self.menu: Any = None

    def has(self, c: tl.Conn) -> bool:
        return any(c.same(x) for x in self.now)

    def set(self, c: tl.Conn, on: bool) -> None:
        if on and not self.has(c):
            self.now.append(c)
        elif not on:
            self.now = [x for x in self.now if not x.same(c)]
        self.draw()

    def draw(self) -> None:
        host = self.chips_host
        if host is None:
            return
        lay = host.layout()
        while lay.count() > 1:                    # the button stays last
            item = lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()
        from PyQt6.QtWidgets import QLabel
        from src.ui import ui_kit
        texts = [_conn_text(self.mw, self.project, c) for c in self.now]
        made = []
        for text in texts:
            chip = ui_kit.status_chip(_elide(text, 40))
            chip.setToolTip(text)
            sw.mark(chip)
            made.append(chip)
        if not made:
            none = QLabel(sw.TL_APPEARS_NONE)
            from src.ui.ui_kit import PALETTE
            none.setStyleSheet(f"color: {PALETTE['ink_soft']};")
            sw.mark(none)
            made.append(none)
        for i, w in enumerate(made):
            lay.insertWidget(i, w)
        self.chips = made if texts else []

    def changes(self):
        add = [c for c in self.now if not any(c.same(b) for b in self.before)]
        remove = [b for b in self.before if not any(b.same(c) for c in self.now)]
        return add, remove


def appears_row(dialog: Any, form: Any) -> Any:
    """The Appears in row in the timeline event's box (``form`` is its
    form). None, and no row, when no project is open."""
    project = project_of(dialog)
    if project is None:
        return None
    from PyQt6.QtWidgets import QLabel, QMenu, QPushButton, QWidget
    from src.ui import ui_kit
    mw = host_of(dialog)
    event = getattr(dialog, "event", None)
    if getattr(dialog, "_tl_new_id", None) is None:
        dialog._tl_new_id = str(uuid.uuid4())
    event_id = event.id if event is not None else dialog._tl_new_id
    state = _Appears(dialog, project, mw, event_id)
    host = QWidget()
    host.setObjectName(ROW_NAME)
    flow = ui_kit.FlowLayout(host)
    btn = QPushButton(sw.TL_CHANGE)
    btn.setObjectName("timelineChange")
    sw.mark(btn)
    menu = QMenu(btn)
    btn.setMenu(menu)
    btn.setStyleSheet("QPushButton::menu-indicator { image: none; width: 0px; }")   # "▾" says it
    if tl.can_connect(project):
        btn.setToolTip(sw.TL_CHANGE_TIP)
    else:
        btn.setEnabled(False)
        btn.setToolTip(sw.TL_UNSAVED)
    flow.addWidget(btn)
    state.chips_host, state.button, state.menu = host, btn, menu
    menu.aboutToShow.connect(lambda: _safe(fill_change_menu, state))
    label = QLabel(sw.TL_APPEARS)
    sw.mark(label)
    form.addRow(label, host)
    dialog._tl_appears = state
    state.draw()
    return state


def change_list(state: _Appears) -> Any:
    """The list under Change… ▾: each subproject (tick: the whole of it)
    with its own plot's events and subplots under it. It scrolls."""
    from PyQt6.QtWidgets import QCheckBox, QLabel, QScrollArea, QVBoxLayout, QWidget
    from src.ui import fonts
    from src.ui.ui_kit import PALETTE
    project, mw = state.project, state.mw
    inner = QWidget()
    col = QVBoxLayout(inner)
    col.setContentsMargins(8, 6, 8, 6)
    col.setSpacing(2)
    state.boxes = []

    def tick(c: tl.Conn, text: str, indent: int) -> None:
        box = QCheckBox(text)
        box.setChecked(state.has(c))
        box.setToolTip(text)
        box.setStyleSheet(f"QCheckBox {{ margin-left: {indent}px; }}")
        box.toggled.connect(lambda on, cc=c: _safe(state.set, cc, on))
        box.conn = c
        sw.mark(box)
        col.addWidget(box)
        state.boxes.append(box)

    def quiet(text: str) -> None:
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet(f"color: {PALETTE['ink_soft']}; margin-left: 22px;")
        sw.mark(label)
        col.addWidget(label)

    first = name_of(project, None)
    for scope in tl.scopes(project):
        key = tl._key(scope)
        tick(tl.Conn(key, tl.WHOLE), name_of(project, scope), 0)
        fonts.give(state.boxes[-1], "group-title")
        from src.data import plot_links
        if not plot_links.has_own_plot(project, key):
            quiet(sw.TL_SHARES.format(first=first))
            continue
        events = sorted(_items(mw, project, key, tl.EVENT),
                        key=lambda e: (getattr(e, "act", 1) or 1, getattr(e, "sort_order", 0)))
        subplots = _items(mw, project, key, tl.SUBPLOT)
        for ev in events:
            tick(tl.Conn(key, tl.EVENT, ev.id), ev.title or "(untitled event)", 22)
        for sp in subplots:
            tick(tl.Conn(key, tl.SUBPLOT, sp.id),
                 sw.TL_SUBPLOT.format(title=sp.title or "(untitled)"), 22)
        if not events and not subplots:
            quiet(sw.TL_NO_PLOT)
    col.addStretch()
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(inner)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    inner.adjustSize()
    want = inner.sizeHint()
    room = 400
    try:
        screen = (state.button.screen() if state.button is not None else None)
        if screen is not None:
            room = max(160, int(screen.availableGeometry().height() * 0.6))
    except Exception:
        pass
    area.setMinimumWidth(min(max(want.width() + 24, 240), 520))
    area.setFixedHeight(min(want.height() + 4, room))
    return area


def fill_change_menu(state: _Appears) -> None:
    from PyQt6.QtWidgets import QWidgetAction
    menu = state.menu
    menu.clear()
    act = QWidgetAction(menu)
    act.setDefaultWidget(change_list(state))
    menu.addAction(act)


def commit_event(dialog: Any) -> bool:
    """On Save of the timeline event's box: what was ticked is stored.
    True when anything changed."""
    state = getattr(dialog, "_tl_appears", None)
    if state is None:
        return False
    add, remove = state.changes()
    if not add and not remove:
        return False
    ok = tl.change_event(state.project, state.event_id, add=add, remove=remove)
    if ok:
        state.before = list(state.now)
    return ok


def new_id(dialog: Any) -> str:
    """The id a new timeline event gets (the one its connections were
    made under)."""
    if getattr(dialog, "_tl_new_id", None) is None:
        dialog._tl_new_id = str(uuid.uuid4())
    return dialog._tl_new_id


# ── The plot event's (or subplot's) box: On the project's timeline ─────

class _OnTimeline:
    def __init__(self, dialog: Any, project: Any, mw: Any, kind: str):
        self.dialog, self.project, self.mw, self.kind = dialog, project, mw, kind
        self.key = shown_key(mw, project)
        item = self.item()
        self.item_id = getattr(item, "id", "") or ""
        self.events = world_events(mw, project)
        self.before: List[str] = [ev.id for ev in tl.for_plot_item(
            project, tl._scope(self.key), self.item_id, kind, events=self.events,
            extra=live_extra(mw, project))] if self.item_id else []
        self.now: List[str] = list(self.before)
        self.adding = False
        self.label: Any = None
        self.connect_btn: Any = None
        self.add_btn: Any = None

    def item(self) -> Any:
        return getattr(self.dialog, "event" if self.kind == tl.EVENT else "subplot", None)

    def event_by_id(self, eid: str) -> Any:
        return next((e for e in self.events if e.id == eid), None)

    def toggle(self, eid: str, on: bool) -> None:
        if on and eid not in self.now:
            self.now.append(eid)
        elif not on:
            self.now = [x for x in self.now if x != eid]
        self.draw()

    def set_adding(self, on: bool) -> None:
        self.adding = bool(on)
        if self.add_btn is not None and self.add_btn.isChecked() != self.adding:
            self.add_btn.setChecked(self.adding)
        self.draw()

    def html(self) -> str:
        parts = []
        for eid in self.now:
            ev = self.event_by_id(eid)
            if ev is None:
                continue
            text = ev.name + (f" · {ev.date}" if getattr(ev, "date", "") else "")
            parts.append(f"<a href='{_esc(eid)}'>{_esc(text)}</a>")
        out = " · ".join(parts)
        if self.adding:
            title = _title_now(self.dialog, self.kind) or "(untitled)"
            note = _esc(sw.TL_WILL_ADD.format(title=title))
            out = f"{out}<br>{note}" if out else note
        return out or _esc(sw.TL_ON_NONE)

    def draw(self) -> None:
        if self.label is not None:
            self.label.setText(self.html())

    def changes(self):
        add = [e for e in self.now if e not in self.before]
        remove = [e for e in self.before if e not in self.now]
        return add, remove


def _title_now(dialog: Any, kind: str) -> str:
    edit = getattr(dialog, "title_edit", None)
    try:
        return edit.text().strip() if edit is not None else ""
    except Exception:
        return ""


def _date_sorted(events: List[Any]) -> List[Any]:
    return tl._date_order(list(events))


def plot_row(dialog: Any, form: Any, kind: str = tl.EVENT) -> Any:
    """The On the project's timeline row in a plot event's box (``kind``
    "event") or a subplot's ("subplot"). ``form`` is a ``QFormLayout``.
    None, and no row, when no project is open."""
    project = project_of(dialog)
    if project is None:
        return None
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel, QMenu, QPushButton, QVBoxLayout, QWidget
    from src.ui import ui_kit
    mw = host_of(dialog)
    state = _OnTimeline(dialog, project, mw, kind)
    host = QWidget()
    host.setObjectName(PLOT_ROW_NAME)
    col = QVBoxLayout(host)
    col.setContentsMargins(0, 0, 0, 0)
    col.setSpacing(4)
    label = QLabel()
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.RichText)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                  | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
    label.setToolTip(sw.TL_GO_TIP)
    label.linkActivated.connect(lambda href: _safe(go_from_box, state, href))
    sw.mark(label)
    col.addWidget(label)
    buttons = QWidget()
    flow = ui_kit.FlowLayout(buttons)
    connect_btn = QPushButton(sw.TL_CONNECT)
    connect_btn.setObjectName("timelineConnect")
    menu = QMenu(connect_btn)
    connect_btn.setMenu(menu)
    connect_btn.setStyleSheet("QPushButton::menu-indicator { image: none; width: 0px; }")
    menu.aboutToShow.connect(lambda: _safe(fill_connect_menu, state, menu))
    add_btn = QPushButton(sw.TL_ADD)
    add_btn.setObjectName("timelineAdd")
    add_btn.setCheckable(True)
    add_btn.toggled.connect(lambda on: _safe(state.set_adding, on))
    for b in (connect_btn, add_btn):
        sw.mark(b)
        flow.addWidget(b)
    if tl.can_connect(project):
        connect_btn.setToolTip(sw.TL_CONNECT_TIP)
        add_btn.setToolTip(sw.TL_ADD_TIP)
    else:
        for b in (connect_btn, add_btn):
            b.setEnabled(False)
            b.setToolTip(sw.TL_UNSAVED)
    col.addWidget(buttons)
    state.label, state.connect_btn, state.add_btn, state.menu = label, connect_btn, add_btn, menu
    head = QLabel(sw.TL_ON)
    head.setWordWrap(True)
    sw.mark(head)
    form.addRow(head, host)
    dialog._tl_on = state
    state.draw()
    return state


def fill_connect_menu(state: _OnTimeline, menu: Any) -> None:
    """The timeline's events, by date, ticked where connected."""
    menu.clear()
    state.events = world_events(state.mw, state.project)
    if not state.events:
        act = menu.addAction(sw.TL_CONNECT_NONE)
        act.setEnabled(False)
        return
    for ev in _date_sorted(state.events):
        text = ev.name + (f" · {ev.date}" if getattr(ev, "date", "") else "")
        act = menu.addAction(text)
        act.setCheckable(True)
        act.setChecked(ev.id in state.now)
        act.toggled.connect(lambda on, eid=ev.id: _safe(state.toggle, eid, on))


def go_from_box(state: _OnTimeline, href: str) -> bool:
    """A connected event's link: the box is saved as by its Save, then World
    ▸ History & Timeline shows with the event chosen."""
    dialog = state.dialog
    save = getattr(dialog, "_save", None)
    if callable(save):
        save()
    from PyQt6.QtWidgets import QDialog
    if dialog.result() != QDialog.DialogCode.Accepted:
        return False
    mw = state.mw
    from PyQt6.QtCore import QTimer
    QTimer.singleShot(0, lambda: _safe(go_to, mw, href))
    return True


def commit_plot(dialog: Any) -> bool:
    """On Save of a plot event's (or subplot's) box, after its fields are
    kept: the connections ticked under Connect… are stored, and Add to the
    project's timeline makes its event. True when anything changed."""
    state = getattr(dialog, "_tl_on", None)
    if state is None:
        return False
    item = state.item()
    item_id = getattr(item, "id", "") or ""
    if not item_id:
        return False
    state.item_id = item_id
    project, mw = state.project, state.mw
    changed = False
    add, remove = state.changes()
    me = tl.Conn(state.key, state.kind, item_id)
    for eid in add:
        changed |= tl.change_event(project, eid, add=[me])
    for eid in remove:
        changed |= tl.change_event(project, eid, remove=[me])
    state.before = list(state.now)
    if state.adding:
        made = add_to_timeline(mw, project, item, state.kind, state.key)
        changed |= made is not None
        state.adding = False
    if changed:
        refresh_world(mw)
        from PyQt6.QtCore import QTimer             # again once the Plot screen holds a new item
        QTimer.singleShot(0, lambda: _safe(refresh_world, mw))
    return changed


def event_from(item: Any, kind: str) -> Any:
    """A timeline event made from a plot event (or a subplot): the name
    from its title, the description from its description, the
    consequences from its outcome, the key figures from its related
    characters; the date left for the writer."""
    from src.models.worldbuilding_objects import HistoricalEvent
    return HistoricalEvent(
        id=str(uuid.uuid4()),
        name=(getattr(item, "title", "") or "").strip() or "(untitled)",
        date="",
        description=getattr(item, "description", "") or "",
        consequences=(getattr(item, "outcome", "") or "") if kind == tl.EVENT else "",
        key_figures=[str(n) for n in (getattr(item, "related_characters", None) or [])])


def add_to_timeline(mw: Any, project: Any, item: Any, kind: str, key: str) -> Any:
    """Add the item to the project's timeline through the World screen's
    own way of adding an event, connect the two, and say so with Undo.
    The new event, or None."""
    b = builder_of(mw)
    if b is None or project is None or not tl.can_connect(project):
        return None
    ev = event_from(item, kind)
    b.add_event(ev)
    tl.change_event(project, ev.id, add=[tl.Conn(key, kind, item.id)])
    snapshot = ev.model_dump_json()
    from src.ui import subproject_plot_ui as spu
    spu._announce(mw, sw.TL_ADDED.format(title=ev.name),
                  lambda: _safe(undo_add, mw, ev.id, snapshot, tl.Conn(key, kind, item.id)))
    return ev


def _status(mw: Any, text: str) -> None:
    try:
        mw.statusBar().showMessage(text, 8000)
    except Exception:
        pass


def undo_add(mw: Any, event_id: str, snapshot: str, made: tl.Conn) -> bool:
    """Undo of Add: the timeline event goes only if the writer has not
    changed it since, and its connection with it."""
    import json
    b = builder_of(mw)
    if b is None:
        return False
    ev = next((e for e in b.events if e.id == event_id), None)
    title = json.loads(snapshot).get("name", "")
    if ev is None:
        _status(mw, sw.TL_UNDO_GONE.format(title=title))
        return False
    if ev.model_dump_json() != snapshot:
        _status(mw, sw.TL_UNDO_KEPT.format(title=ev.name))
        return False
    b.events = [e for e in b.events if e.id != event_id]
    b._update_list()
    b._update_timeline()
    b.content_changed.emit()
    project = getattr(mw, "current_project", None)
    if project is not None:
        tl.change_event(project, event_id, remove=[made])
    _status(mw, sw.TL_UNDONE.format(title=title))
    return True


def refresh_world(mw: Any) -> None:
    b = builder_of(mw)
    if b is None:
        return
    try:
        b._update_list()
        b._update_timeline()
    except Exception as e:
        print(f"[timeline links] refresh: {e}")


def go_to(mw: Any, event_id: str) -> bool:
    """World ▸ History & Timeline, with the event chosen."""
    from PyQt6.QtCore import Qt
    from src.ui import project_title
    if not project_title.go(mw, "timeline"):
        return False
    b = builder_of(mw)
    if b is None:
        return False

    def find():
        for i in range(b.event_list.count()):
            it = b.event_list.item(i)
            if it.data(Qt.ItemDataRole.UserRole) == event_id:
                return it
        return None
    it = find()
    if it is None:                                # filtered out: show every event
        fs = b.filter_sort
        fs.filter_edit.clear()
        if hasattr(fs, "type_filter_combo"):
            fs.type_filter_combo.setCurrentIndex(0)
        combo = getattr(b, "_tl_filter", None)
        if combo is not None:
            combo.setCurrentIndex(0)
        b._update_list()
        it = find()
    if it is None:
        return False
    b.event_list.setCurrentItem(it)
    it.setSelected(True)
    b.event_list.scrollToItem(it)
    return True
