"""Linked plots on the Plot screen (piece J.7; subprojects.md, *Linked plots*).

The data is ``src/data/plot_links.py``; this module draws it. The Plot
screen's ``PlotManagerWidget`` keeps its own lists (what a save reads
back), so linked items are never put in them: they are drawn in groups of
their own after the screen's tabs, one per owner, and on the pyramid.

* **Bring in ▸** (``attach_button``): one plain button beside "Add Event",
  shown only in a project with more than one subproject, and only while
  the open subproject has a plot of its own. Its menu lists the other
  subprojects with a plot of their own; choosing one opens the box
  (``BringInBox``): **The whole plot** or **Chosen parts** (events by
  act, subplots, promises, each ticked; a Find box past twenty), the
  sentence saying what a link is, and one coloured button, **Bring in**.
  Cancel changes nothing.
* **Drawn** (``draw``): for each link a folding group "From The Storm ·
  3" after the subproject's own items (folded state remembered). Each
  item is the screen's own card, read only, with a chip naming its
  owner and **Open in The Storm**, **Show beside** (J.9: the Beside window) and
  **Remove the link** (Undo on the status bar). No Edit, no Delete, no
  ↑ ↓. A link whose items the owner deleted says "1 linked event is no
  longer in The Storm · Remove the link"; a dropped owner "The Storm is
  no longer here · Remove the link". On the pyramid, linked events are
  drawn in the quiet tone.
* **Dropping an owner** asks first already; ``drop_note`` adds who brings
  in from it.

Every slot catches its own errors (rule 7).
"""

from __future__ import annotations

import html as _html
from typing import Any, Callable, Dict, List, Optional

from src.data import plot_links
from src.ui import subproject_words as sw
from src.ui.kind_words import kids
from src.ui.seen import word_ink

BUTTON_NAME = "plotBringIn"
HOST_NAME = "plotLinkedGroups"
GROUP_NAME = "plotLinkedGroup"
CARD_NAME = "plotEventCard"            # the screen's own card sheet
FIND_PAST = 20
_FOLD_KEY = "linkedCollapsed/{owner}"


def _esc(text: str) -> str:
    return _html.escape(text or "", quote=False)


def _project(mw: Any) -> Any:
    return getattr(mw, "current_project", None)


def _widget(mw: Any) -> Any:
    from src.ui import subproject_plot_ui as spu
    return spu._widget(mw)


def _open_scope(project: Any) -> Optional[str]:
    from src.ui import subproject_plot_ui as spu
    return spu.open_scope(project)


def _shown_scope(widget: Any, project: Any) -> Optional[str]:
    """Whose plot the screen shows (J.6 notes it when it loads)."""
    from src.ui import subproject_plot_ui as spu
    s = getattr(widget, "_plot_scope", spu.UNSET)
    return _open_scope(project) if s is spu.UNSET else s


def name_of(project: Any, scope: Any) -> str:
    return plot_links.name_of(project, scope)


def _settings():
    from PyQt6.QtCore import QSettings
    return QSettings("WritingAid", "StoryPlanningWidget")


def _safe(fn: Callable, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot
        print(f"[plot links] {getattr(fn, '__name__', 'slot')}: {e}")
        return None


# ── Bring in ▸ ─────────────────────────────────────────────────────────

def attach_button(pm: Any) -> Any:
    """The plain Bring in ▸ button beside Add Event (made once, hidden)."""
    btn = getattr(pm, "_bring_in_btn", None)
    if btn is not None:
        return btn
    from PyQt6.QtWidgets import QMenu, QPushButton
    btn = QPushButton(sw.LINK_BRING_IN)
    btn.setObjectName(BUTTON_NAME)
    btn.setToolTip(sw.LINK_BRING_IN_TIP)
    sw.mark(btn)
    btn.setMenu(QMenu(btn))
    btn.setStyleSheet("QPushButton::menu-indicator { image: none; width: 0px; }")   # "▸" says it
    btn.setVisible(False)
    bar = getattr(pm, "_events_toolbar", None)
    if bar is not None:
        at = next((i for i in range(bar.count())
                   if bar.itemAt(i).spacerItem() is not None), bar.count())
        bar.insertWidget(at, btn)
    pm._bring_in_btn = btn
    return btn


def _fill_menu(mw: Any, menu: Any) -> None:
    menu.clear()
    project = _project(mw)
    if project is None:
        return
    scope = _open_scope(project)
    owners = plot_links.owners(project, scope)
    if not owners:
        act = menu.addAction(sw.LINK_NONE)
        act.setEnabled(False)
        return
    for owner in owners:
        act = menu.addAction(name_of(project, owner))
        act.triggered.connect(lambda _c=False, o=owner: _safe(bring_in, mw, o))


def show_button(widget: Any, project: Any, mw: Any = None) -> None:
    pm = getattr(widget, "plot_manager", None)
    if pm is None:
        return
    btn = attach_button(pm)
    scope = _open_scope(project) if project is not None else None
    why = plot_links.why_not(project, scope) if project is not None else "one"
    btn.setVisible(why in ("", "unsaved"))
    btn.setEnabled(why == "")
    btn.setToolTip(sw.LINK_UNSAVED if why == "unsaved" else sw.LINK_BRING_IN_TIP)
    if mw is not None and not getattr(btn, "_wired", False):
        btn.menu().aboutToShow.connect(lambda: _safe(_fill_menu, mw, btn.menu()))
        btn._wired = True


def bring_in(mw: Any, owner: Any, box: Any = None) -> bool:
    """Open the box for ``owner`` and make the link the writer chose.
    ``box``: a stand-in for tests (``choose()`` → (whole, {kind: ids}) or None)."""
    project = _project(mw)
    if project is None:
        return False
    scope = _open_scope(project)
    why = plot_links.why_not(project, scope, owner)
    if why:
        if why == "shares":
            from src.ui import subproject_plot_ui as spu
            _status(mw, sw.LINK_SHARES.format(name=spu.name_of(project, scope),
                                              first=spu.name_of(project, None)))
        elif why == "unsaved":
            _status(mw, sw.LINK_UNSAVED)
        return False
    if box is None:
        box = BringInBox(project, scope, owner, parent=mw if hasattr(mw, "isWindow") else None)
    answer = box.choose()
    if answer is None:
        return False
    whole, chosen = answer
    before = plot_links.stored(project)
    if whole:
        ok = plot_links.link_all(project, scope, owner)
        said = sw.LINK_BROUGHT_ALL.format(name=name_of(project, scope),
                                          owner=name_of(project, owner))
    else:
        ok = plot_links.link_items(project, scope, owner, **chosen)
        n = sum(len(v) for v in chosen.values())
        said = sw.LINK_BROUGHT_SOME.format(name=name_of(project, scope), count=sw.items_word(n),
                                           owner=name_of(project, owner))
    if not ok:
        return False
    refresh(mw)
    _announce(mw, said, lambda: _undo(mw, before))
    return True


def _undo(mw: Any, before: Any) -> None:
    project = _project(mw)
    if project is not None:
        plot_links.restore(project, before)
        refresh(mw)


def _status(mw: Any, text: str) -> None:
    try:
        mw.statusBar().showMessage(text, 8000)
    except Exception:
        pass


def _announce(mw: Any, text: str, undo_fn: Any) -> None:
    from src.ui import subproject_plot_ui as spu
    spu._announce(mw, text, undo_fn)


# ── The box ────────────────────────────────────────────────────────────

def _act_name(plot: Any, act: int) -> str:
    names = list(getattr(getattr(plot, "freytag_pyramid", None), "act_names", None) or [])
    return names[act - 1] if 0 < act <= len(names) else f"Act {act}"


class BringInBox:
    """Built lazily so that importing this module needs no Qt."""

    def __new__(cls, project: Any, scope: Any, owner: Any, parent: Any = None):
        return _make_box(project, scope, owner, parent)


def _make_box(project: Any, scope: Any, owner: Any, parent: Any = None) -> Any:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QDialog, QHBoxLayout, QLabel,
                                 QLineEdit, QPushButton, QRadioButton, QVBoxLayout, QWidget)
    from src.ui import fonts, ui_kit
    from src.models import plot_reading

    class _Box(QDialog):
        def __init__(self):
            super().__init__(parent)
            self.owner = owner
            owner_name, name = name_of(project, owner), name_of(project, scope)
            self.setWindowTitle(sw.LINK_BOX_TITLE.format(owner=owner_name))
            plot = plot_reading.own_plot(project, owner)      # its own items only, never its links
            lay = QVBoxLayout(self)
            self.whole = QRadioButton(sw.LINK_WHOLE)
            self.parts = QRadioButton(sw.LINK_CHOSEN)
            group = QButtonGroup(self)
            group.addButton(self.whole)
            group.addButton(self.parts)
            self.whole.setChecked(True)
            lay.addWidget(self.whole)
            lay.addWidget(self.parts)
            self.ticks: Dict[str, List[Any]] = {k: [] for k in plot_links.KINDS}
            had = next((e for e in plot_links.links(project, scope)
                        if e.get("from") == plot_links._key(owner)), None)
            ticked = {k: set(had.get(k) or []) for k in plot_links.KINDS} \
                if had and not had.get("all") else {}
            if had and not had.get("all"):
                self.parts.setChecked(True)
            self.list = QWidget()
            col = QVBoxLayout(self.list)
            col.setContentsMargins(18, 0, 0, 0)
            events = sorted(plot_links._items(plot, "events"),
                            key=lambda e: (getattr(e, "act", 1) or 1, getattr(e, "sort_order", 0)))
            total = len(events) + len(plot_links._items(plot, "subplots")) \
                + len(plot_links._items(plot, "promises"))
            self.find = QLineEdit()
            self.find.setPlaceholderText(sw.LINK_FIND)
            self.find.setClearButtonEnabled(True)
            self.find.textChanged.connect(self._filter)
            self.find.setVisible(total > FIND_PAST)
            col.addWidget(self.find)
            self.heads: List[Any] = []

            def head(text: str) -> None:
                label = QLabel(text)
                fonts.give(label, "group-title")
                col.addWidget(label)
                self.heads.append(label)

            def tick(kind: str, item: Any, text: str) -> None:
                box = QCheckBox(text)
                box.setChecked(item.id in ticked.get(kind, set()))
                box.setProperty("item_id", item.id)
                box.setToolTip(text)
                box.toggled.connect(self._enable)
                col.addWidget(box)
                self.ticks[kind].append(box)

            if events:
                head(sw.LINK_EVENTS)
                act = None
                for ev in events:
                    a = getattr(ev, "act", 1) or 1
                    if a != act:
                        act = a
                        sub = QLabel(_act_name(plot, a))
                        sub.setStyleSheet("padding-top: 4px;")
                        col.addWidget(sub)
                        self.heads.append(sub)
                    tick("events", ev, ev.title or "(untitled event)")
            if plot_links._items(plot, "subplots"):
                head(sw.LINK_SUBPLOTS)
                for sp in plot_links._items(plot, "subplots"):
                    tick("subplots", sp, sp.title or "(untitled subplot)")
            if plot_links._items(plot, "promises"):
                head(sw.LINK_PROMISES)
                for pr in plot_links._items(plot, "promises"):
                    tick("promises", pr, pr.title or "(untitled promise)")
            if not total:
                empty = QLabel(sw.LINK_EMPTY.format(owner=owner_name))
                empty.setWordWrap(True)
                col.addWidget(empty)
            col.addStretch()
            lay.addWidget(self.list, 1)
            say = QLabel(sw.LINK_SAY.format(owner=owner_name, name=name))
            say.setWordWrap(True)
            self.say = say
            lay.addWidget(say)
            row = QHBoxLayout()
            row.addStretch()
            cancel = QPushButton("Cancel")
            cancel.clicked.connect(self.reject)
            self.go = ui_kit.main_button(sw.LINK_YES)
            self.go.setDefault(True)
            self.go.clicked.connect(self.accept)
            row.addWidget(cancel)
            row.addWidget(self.go)
            lay.addLayout(row)
            for w in (self, self.whole, self.parts, say, self.go, cancel):
                sw.mark(w)
            self.whole.toggled.connect(self._enable)
            self._enable()
            self.area = ui_kit.scroll_dialog(self, 520, 560)

        def _enable(self, *_a) -> None:
            on = self.parts.isChecked()
            self.list.setEnabled(on)
            self.go.setEnabled(not on or any(b.isChecked() for v in self.ticks.values()
                                              for b in v))

        def _filter(self, text: str) -> None:
            text = (text or "").strip().lower()
            for boxes in self.ticks.values():
                for b in boxes:
                    b.setVisible(not text or text in b.text().lower())
            for h in self.heads:
                h.setVisible(not text)

        def chosen(self) -> Dict[str, List[str]]:
            return {k: [str(b.property("item_id")) for b in boxes if b.isChecked()]
                    for k, boxes in self.ticks.items()}

        def choose(self) -> Any:
            """(whole, {kind: ids}) when Bring in is pressed, else None."""
            from PyQt6.QtWidgets import QApplication
            if QApplication.instance() is None:
                return None
            if self.exec() != QDialog.DialogCode.Accepted:
                return None
            return self.answer()

        def answer(self) -> Any:
            if self.whole.isChecked():
                return True, {}
            return False, self.chosen()

    box = _Box()
    box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
    return box


# ── Drawn ──────────────────────────────────────────────────────────────

def attach_host(pm: Any) -> Any:
    """The column the linked groups are drawn in, after the screen's tabs."""
    host = getattr(pm, "_links_host", None)
    if host is not None:
        return host
    from PyQt6.QtWidgets import QVBoxLayout, QWidget
    host = QWidget()
    host.setObjectName(HOST_NAME)
    col = QVBoxLayout(host)
    col.setContentsMargins(0, 0, 0, 0)
    col.setSpacing(10)
    host.setVisible(False)
    lay = getattr(pm, "_links_layout", None)
    if lay is not None:
        lay.addWidget(host)
    pm._links_host = host
    return host


def _clear(host: Any) -> None:
    lay = host.layout()
    while lay.count():
        item = lay.takeAt(0)
        w = item.widget()
        if w is not None:
            w.hide()
            w.deleteLater()


def _chip(text: str, tip: str) -> Any:
    from src.ui import ui_kit
    chip = ui_kit.status_chip(text)
    chip.setToolTip(tip)
    sw.mark(chip)
    return chip


def _actions_row(mw: Any, project: Any, scope: Any, link: Any, kind: str, item: Any) -> Any:
    """The chip naming the owner, then Open in…, Show beside, Remove the link."""
    from PyQt6.QtWidgets import QHBoxLayout, QPushButton
    from src.ui import ui_kit
    owner = name_of(project, link.owner)
    row = QHBoxLayout()
    row.setSpacing(6)
    row.addWidget(_chip(owner, sw.LINK_CHIP_TIP.format(owner=owner)))
    open_btn = QPushButton(sw.LINK_OPEN.format(owner=owner))
    open_btn.setObjectName("linkedOpen")
    open_btn.setToolTip(sw.LINK_OPEN_TIP.format(owner=owner))
    ui_kit.short_label(open_btn, "Open")
    open_btn.clicked.connect(lambda _c=False: _safe(open_in, mw, link.owner, kind, item.id))
    row.addWidget(open_btn)
    beside = QPushButton(sw.LINK_BESIDE)
    beside.setObjectName("linkedBeside")
    beside.setToolTip(sw.LINK_BESIDE_TIP.format(owner=owner))
    from src.ui import beside_window; beside.clicked.connect(lambda _c=False: _safe(beside_window.show_plot, mw, link.owner, (kind, item.id)))  # J.9
    ui_kit.short_label(beside, "Beside")
    row.addWidget(beside)
    remove = QPushButton(sw.LINK_REMOVE)
    remove.setObjectName("linkedRemove")
    remove.setToolTip((sw.LINK_REMOVE_ALL_TIP if link.all else sw.LINK_REMOVE_ONE_TIP)
                      .format(owner=owner))
    ui_kit.short_label(remove, "Unlink")
    remove.clicked.connect(lambda _c=False: _safe(remove_link, mw, link.owner, kind, item.id))
    row.addWidget(remove)
    for b in (open_btn, beside, remove):
        sw.mark(b)
    row.addStretch()
    ui_kit.flow_row(row)
    return row


def _event_card(mw: Any, project: Any, scope: Any, link: Any, ev: Any, index: int) -> Any:
    from src.ui.plot.plot_timeline import _EventCard
    from src.ui.theme import color
    card = _EventCard(ev, index, False, False, actions=False)
    card.linked_from = link.owner
    card.badge.setStyleSheet(                    # the quiet tone: its own stand out
        f"background-color: {word_ink('text-faint', 'on-primary')}; color: {color('on-primary')}; "
        "border-radius: 14px; font-weight: 600;")
    card.body.addLayout(_actions_row(mw, project, scope, link, "events", ev))
    return card


def _item_card(mw: Any, project: Any, scope: Any, link: Any, kind: str, item: Any) -> Any:
    """A subplot or a promise, read only, on the screen's card."""
    from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout
    from src.ui import story_look
    from src.ui.ui_kit import PALETTE
    card = QFrame()
    card.setObjectName(CARD_NAME)
    card.setStyleSheet(story_look.card_sheet() or (
        f"QFrame#{CARD_NAME} {{ background-color: {PALETTE['surface']};"
        f" border: 1px solid {PALETTE['border_strong']}; border-radius: 6px; }}"))
    card.event_id = item.id
    card.linked_from = link.owner
    col = QVBoxLayout(card)
    col.setContentsMargins(10, 8, 10, 8)
    col.setSpacing(4)
    head = item.title or "(untitled)"
    if kind == "subplots":
        head = f"{head} · {getattr(item, 'status', 'active')}"
    elif getattr(item, "promise_type", ""):
        head = f"{head} · {item.promise_type}"
    title = QLabel(head)
    title.setWordWrap(True)
    title.setStyleSheet("font-weight: 600;")
    col.addWidget(title)
    desc = (getattr(item, "description", "") or "").strip()
    if desc:
        label = QLabel(desc[:160].rstrip() + ("…" if len(desc) > 160 else ""))
        label.setWordWrap(True)
        col.addWidget(label)
    col.addLayout(_actions_row(mw, project, scope, link, kind, item))
    return card


def _line(text_html: str, on_link: Callable) -> Any:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel
    label = QLabel(text_html)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.RichText)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                  | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
    label.linkActivated.connect(lambda _h: _safe(on_link))
    sw.mark(label)
    return label


def _group(mw: Any, project: Any, scope: Any, link: Any) -> Any:
    from src.ui.plot.plot_manager import CollapsibleSection
    from src.ui import story_look
    owner = name_of(project, link.owner)
    title = sw.LINK_FROM.format(owner=owner) + (f" · {link.count()}" if link.here else "")
    section = CollapsibleSection(title)
    section.setProperty("linked_owner", plot_links._key(link.owner))
    section.setObjectName(GROUP_NAME)
    sw.mark(section.title_label)
    if not link.here:
        section.add_widget(_line(
            f"{_esc(sw.LINK_NOT_HERE.format(owner=owner))} · "
            f"<a href='remove'>{_esc(sw.LINK_REMOVE)}</a>",
            lambda: remove_link(mw, link.owner)))
    if link.gone_count():
        gone = dict(link.gone)
        section.add_widget(_line(
            f"{_esc(sw.LINK_GONE.format(count=sw.gone_words(gone), owner=owner))} · "
            f"<a href='remove'>{_esc(sw.LINK_REMOVE)}</a>",
            lambda: remove_gone(mw, link.owner, gone)))
    for i, ev in enumerate(sorted(link.events, key=lambda e: (getattr(e, "act", 1) or 1,
                                                                getattr(e, "sort_order", 0))), 1):
        section.add_widget(_event_card(mw, project, scope, link, ev, i))
    for sp in link.subplots:
        section.add_widget(_item_card(mw, project, scope, link, "subplots", sp))
    for pr in link.promises:
        section.add_widget(_item_card(mw, project, scope, link, "promises", pr))
    if link.here and not link.count() and not link.gone_count():
        from PyQt6.QtWidgets import QLabel
        empty = QLabel(sw.LINK_EMPTY.format(owner=owner))
        empty.setWordWrap(True)
        section.add_widget(empty)
    if story_look.on():
        story_look._section_card(section)
    key = _FOLD_KEY.format(owner=plot_links._key(link.owner))
    if _settings().value(key, False, type=bool):
        section.toggle()
    section.toggle_btn.clicked.connect(
        lambda _c=False: _settings().setValue(key, section.is_collapsed))
    return section


def groups(pm: Any) -> List[Any]:
    """The linked groups drawn now (each a ``CollapsibleSection``)."""
    host = getattr(pm, "_links_host", None)
    if host is None:
        return []
    lay = host.layout()
    out = [lay.itemAt(i).widget() for i in range(lay.count())]
    return [w for w in out if w is not None and w.property("linked_owner")]


def draw(widget: Any, project: Any, mw: Any = None) -> List[Any]:
    """Draw the open plot's links on the Plot screen: the button, the groups,
    the pyramid's quiet events. Returns the links drawn."""
    pm = getattr(widget, "plot_manager", None)
    if pm is None:
        return []
    show_button(widget, project, mw)
    host = attach_host(pm)
    _clear(host)
    found: List[Any] = []
    if project is not None and plot_links.several(project):
        scope = _shown_scope(widget, project)
        found = plot_links.linked(project, scope)
        for link in found:
            host.layout().addWidget(_group(mw, project, scope, link))
    host.setVisible(bool(found))
    quiet = []
    for link in found:
        for ev in link.events:
            quiet.append(plot_links._mark(ev, plot_links._key(link.owner)))
    pv = getattr(pm, "pyramid_visual", None)
    if pv is not None:
        pv.linked_events = quiet
        pv.update()
    return found


def refresh(mw: Any) -> None:
    w = _widget(mw)
    if w is None:
        return
    try:
        draw(w, _project(mw), mw)
    except Exception as e:
        print(f"[plot links] draw: {e}")


# ── A linked card's actions ────────────────────────────────────────────

_TABS = {"events": 0, "subplots": 1, "promises": 2}


def open_in(mw: Any, owner: Any, kind: str, item_id: str) -> bool:
    """Switch to the owner, show Plot, and choose the item there."""
    project = _project(mw)
    if project is None or not plot_links._present(project, plot_links._key(owner)):
        return False
    me = getattr(mw, "manuscript_editor", None)
    if me is not None and _open_scope(project) != plot_links._scope(plot_links._key(owner)):
        me.switch_subproject(plot_links._scope(plot_links._key(owner)))
    w = _widget(mw)
    if w is None:
        return False
    from src.ui import screen_groups
    screen_groups.show(mw, w)
    from src.ui import subproject_plot_ui as spu
    if getattr(w, "_plot_scope", spu.UNSET) != plot_links._scope(plot_links._key(owner)):
        spu.load(mw)                             # the lazy follow, now
    return choose(w.plot_manager, kind, item_id)


def choose(pm: Any, kind: str, item_id: str) -> bool:
    """Choose an item on the Plot screen: its tab, then the item."""
    from PyQt6.QtCore import Qt
    tabs = getattr(pm, "_ai_tabs_widget", None)
    if tabs is not None and kind in _TABS:
        tabs.setCurrentIndex(_TABS[kind])
    if kind == "events":
        pm.event_timeline.select_event(item_id)
        pm.event_timeline._selected_event_id = item_id
        from PyQt6.QtWidgets import QFrame
        for card in kids(pm.event_timeline, QFrame, CARD_NAME):
            if getattr(card, "event_id", None) == item_id:
                try:
                    pm.event_timeline._scroll.ensureWidgetVisible(card)
                except Exception:
                    pass
                break
        return True
    lst = pm.subplot_list if kind == "subplots" else pm.promise_list
    for i in range(lst.count()):
        it = lst.item(i)
        if it.data(Qt.ItemDataRole.UserRole) == item_id:
            lst.setCurrentItem(it)
            it.setSelected(True)
            lst.scrollToItem(it)
            return True
    return False


def remove_link(mw: Any, owner: Any, kind: Optional[str] = None,
                item_id: Optional[str] = None) -> bool:
    """Remove this item's link (or the whole link, for an all-link or with
    no item). Nothing is deleted; Undo on the status bar."""
    project = _project(mw)
    w = _widget(mw)
    if project is None:
        return False
    scope = _shown_scope(w, project) if w is not None else _open_scope(project)
    before = plot_links.stored(project)
    reading = plot_links._scope(plot_links._reading_key(project, scope))
    ids = {kind: [item_id]} if kind and item_id else {}
    if not plot_links.unlink(project, reading, owner, **ids):
        return False
    refresh(mw)
    _announce(mw, sw.LINK_REMOVED.format(owner=name_of(project, owner)),
              lambda: _undo(mw, before))
    return True


def remove_gone(mw: Any, owner: Any, gone: Dict[str, List[str]]) -> bool:
    """Take the ids the owner no longer has out of the link."""
    project = _project(mw)
    w = _widget(mw)
    if project is None:
        return False
    scope = _shown_scope(w, project) if w is not None else _open_scope(project)
    reading = plot_links._scope(plot_links._reading_key(project, scope))
    before = plot_links.stored(project)
    if not plot_links.unlink(project, reading, owner, **{k: v for k, v in gone.items() if v}):
        return False
    refresh(mw)
    _announce(mw, sw.LINK_REMOVED.format(owner=name_of(project, owner)),
              lambda: _undo(mw, before))
    return True


def _pyramid_clicked(mw: Any, event_id: str) -> None:
    """A linked event clicked on the pyramid: its card, in its group."""
    w = _widget(mw)
    pm = getattr(w, "plot_manager", None)
    host = getattr(pm, "_links_host", None)
    if host is None:
        return
    from PyQt6.QtWidgets import QFrame, QScrollArea
    for card in kids(host, QFrame, CARD_NAME):
        if getattr(card, "event_id", None) == event_id and getattr(card, "linked_from", 0) != 0:
            area = next(iter(kids(pm, QScrollArea)), None)
            if area is not None:
                area.ensureWidgetVisible(card)
            return


# ── Dropping an owner ──────────────────────────────────────────────────

def drop_note(project: Any, scope: Any) -> str:
    """For the drop box: "<br><br>The Fall brings in 12 items from this
    plot." for each subproject linking from ``scope``; "" when none. The
    links are kept."""
    try:
        found = plot_links.borrowers(project, scope)
    except Exception as e:
        print(f"[plot links] drop note: {e}")
        return ""
    lines = [_esc(sw.LINK_DROP_NOTE.format(name=name_of(project, s), count=sw.items_word(n)))
             for s, n in found]
    return "".join(f"<br><br>{line}" for line in lines)


# ── Install (from subproject_plot_ui.install) ──────────────────────────

def install(mw: Any) -> None:
    w = _widget(mw)
    pm = getattr(w, "plot_manager", None)
    if pm is None:
        return
    show_button(w, _project(mw), mw)
    attach_host(pm)
    pv = getattr(pm, "pyramid_visual", None)
    if pv is not None:
        pv.event_clicked.connect(lambda eid: _safe(_pyramid_clicked, mw, eid))
