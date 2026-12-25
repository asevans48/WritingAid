"""The side panel's tabs, and landing on a thing inside one (piece E.4).

docs/publishing/simple_layout.md, *One panel*. The panel beside Write
(``ChapterEditor.right_panel``) and the one shown with no part open
(``chat_side.Holder``) have the same tabs, in this order: ``names()``.
Preview is first (E.7, ``preview_tab``). The Companion is inside Feedback
(``feedback_whole``).

* ``land(ce, target)`` is what ``_show_right_panel`` calls. ``target`` is a
  tab's page, a widget inside one (the Companion, a section, a card), an old
  tab number or None. Whatever it is, it ends in view: its tab in front, the
  Companion's view that holds it, its section open, scrolled to. A section
  opened so is opened for now: the writer's own choice is not written over.
* ``scroll_to(scroll, widget)`` scrolls at once and again in a moment, when
  what was just opened has its height. The last one asked for wins.
* The tab last used is kept by name, never by number (``KEY``), in the app's
  settings: the next part opened, and the next start, have the same one.
"""

from __future__ import annotations

import weakref
from contextlib import contextmanager
from typing import Any, Iterator, Optional, Tuple

from src.ui.layout_words import CHAT, FEEDBACK, PLANNER, PREVIEW
from src.ui.kind_words import kids

KEY = "layout/panel_tab"
MARGIN = 2


def names() -> Tuple[str, ...]:
    """The panel's tabs, in order."""
    return (PREVIEW, PLANNER, FEEDBACK, CHAT)


def _gone(obj: Any) -> bool:
    if obj is None:
        return True
    try:
        from PyQt6 import sip
        return sip.isdeleted(obj)
    except Exception:
        return True


def _addr(obj: Any) -> int:
    from PyQt6 import sip
    try:
        return 0 if _gone(obj) else int(sip.unwrapinstance(obj))
    except TypeError:
        return 0


# ── Which tab, by name ─────────────────────────────────────────────────

def name_at(tabs: Any, index: int) -> str:
    """The tab's own name, whatever count or mark its words carry now."""
    return str(tabs.tabBar().tabData(index) or "")


def current(tabs: Any) -> str:
    return name_at(tabs, tabs.currentIndex())


def named(tabs: Any, name: str) -> Optional[Any]:
    """The page of the tab of that name, or None."""
    return next((tabs.widget(i) for i in range(tabs.count()) if name and name_at(tabs, i) == name), None)


def show(tabs: Any, name: str) -> bool:
    """The tab of that name in front. False when the panel has none."""
    for i in range(tabs.count()):
        if name and name_at(tabs, i) == name:
            tabs.setCurrentIndex(i)
            return True
    return False


def last_used() -> str:
    try:
        from src.ui import ui_kit
        name = str(ui_kit._settings().value(KEY) or "")
        return name if name in names() else ""
    except Exception:                            # unreadable: as on the first day
        return ""


def _keep(ref: Any, _index: int = 0) -> None:
    tabs = ref()
    try:
        if _gone(tabs) or tabs.isHidden():       # put in front out of sight: not used yet
            return
        name = current(tabs)
        if name in names() and name != last_used():
            from src.ui import ui_kit
            ui_kit._settings().setValue(KEY, name)
    except Exception as e:                       # never escape a slot
        print(f"[panel] tab not remembered: {e}")


def follow(tabs: Any, first: str = "") -> None:
    """Once, when a panel's tabs are all there: each is given its name, the
    one last used comes to the front (the first, Preview, until one has been
    used: E.7), and the next one used is remembered."""
    try:
        for i in range(tabs.count()):
            words = tabs.tabText(i).replace("•", "").split("(")[0].strip()
            tabs.tabBar().setTabData(i, words)
        tabs.blockSignals(True)
        try:
            show(tabs, last_used() or first or names()[0])
        finally:
            tabs.blockSignals(False)
        ref = weakref.ref(tabs)
        tabs.currentChanged.connect(lambda i: _keep(ref, i))
    except Exception as e:                       # the panel opens on its first tab
        print(f"[panel] {e}")


# ── Where a widget is ──────────────────────────────────────────────────

def page_of(tabs: Any, widget: Any) -> Optional[Any]:
    """The tab's page that is ``widget`` or has it inside, or None."""
    if _gone(tabs) or _gone(widget):
        return None
    want = _addr(widget)
    for i in range(tabs.count()):
        page = tabs.widget(i)
        if _addr(page) == want or page.isAncestorOf(widget):
            return page
    return None


def in_front(ce: Any, widget: Any) -> bool:
    """Is the tab that holds ``widget`` the one in front?"""
    page = page_of(ce.right_panel, widget)
    return page is not None and _addr(page) == _addr(ce.right_panel.currentWidget())


def count(ce: Any, widget: Any, n: int) -> None:
    """The count beside the name of the tab that holds ``widget`` (the
    Companion's notes: "Feedback (3)")."""
    tabs = ce.right_panel
    page = page_of(tabs, widget)
    if page is not None:
        i = tabs.indexOf(page)
        name = name_at(tabs, i) or "Companion"   # its own tab, if it could not be moved
        tabs.setTabText(i, f"{name} ({n})" if n else name)


# ── Landing ────────────────────────────────────────────────────────────

def land(ce: Any, target: Any = None) -> None:
    """The panel open with ``target`` in view (see the top)."""
    from src.ui import retired_screens
    tabs = ce.right_panel
    target = retired_screens.panel_tab(ce, target)   # D.6: an old number's widget
    tabs.setVisible(True)
    if target is None:
        return
    if isinstance(target, int):
        tabs.setCurrentIndex(target)
        return
    page = page_of(tabs, target)
    if page is None:
        return
    tabs.setCurrentWidget(page)
    if _addr(page) == _addr(target):
        return                                   # a tab's page: where it was left
    try:
        _reveal(ce, target)
    except Exception as e:                       # its tab is in front all the same
        print(f"[panel] {e}")


def _holds(outer: Any, widget: Any) -> bool:
    return not _gone(outer) and (_addr(outer) == _addr(widget) or outer.isAncestorOf(widget))


def _reveal(ce: Any, target: Any) -> None:
    planner = getattr(ce, "planner_widget", None)
    if _holds(planner, target):                  # one of the Planner's own five tabs
        from PyQt6.QtWidgets import QScrollArea
        inner = planner.tab_widget
        for i in range(inner.count()):
            if _holds(inner.widget(i), target):
                inner.setCurrentIndex(i)
        for scroll in kids(planner, QScrollArea):
            if _holds(scroll, target):
                scroll_to(scroll, target)
        return
    companion = getattr(getattr(ce, "companion", None), "panel", None)
    sections = []
    if _holds(companion, target):
        if _addr(companion) == _addr(target):
            companion.to_top(True)
            return
        views = getattr(companion, "views", None)
        for i, view in enumerate(getattr(views, "pages", None) or []):
            if _holds(view, target) and views.current() != i:
                views.show(i, remember=False)
        sections = list(companion.sections.values())
    else:
        for view in (getattr(ce, "feedback_sources", None), getattr(ce, "readers_view", None)):
            if not _gone(view):
                sections += list((getattr(view, "sections", None) or {}).values())
                sections += [s for s in (getattr(view, "section", None),) if s is not None]
    for section in sections:
        if _holds(section, target):
            if section.isHidden():               # LF.5: nothing in it, and asked for
                section.show()
            if not section.is_open():
                section.set_open(True)           # for now; nothing is saved
    fw = getattr(ce, "feedback_widget", None)
    for scroll in (getattr(fw, "scroll", None), getattr(companion, "scroll", None)):
        if not _gone(scroll) and _holds(scroll, target):
            scroll_to(scroll, target)
            return


def scroll_to(scroll: Any, widget: Any, top: bool = False) -> None:
    """``widget`` in view in ``scroll``: left where it is when all of it can
    be seen (unless ``top``), else its top at the top."""
    if _gone(scroll) or _gone(widget):
        return
    scroll._landing = weakref.ref(widget)
    _scroll(scroll, widget, top)
    from src.ui.soon import soon
    soon(lambda: _again(scroll, widget, top), scroll, widget)


@contextmanager
def held(scroll: Any, sections: Any) -> Iterator[None]:
    """What is being read stays where it is while one of ``sections`` opens or
    shuts by itself (E.11): a note that arrived, or the last that went, moved
    everything under it, and the section just landed on out of sight. At the
    top nothing is held: what arrives shows."""
    from PyQt6.QtCore import QPoint

    def y(section: Any) -> int:
        return section.mapTo(scroll.widget(), QPoint(0, 0)).y()
    kept = None
    if not _gone(scroll) and scroll.isVisible() and scroll.verticalScrollBar().value() > 0:
        top = scroll.verticalScrollBar().value()
        there = sorted((y(s), i) for i, s in enumerate(sections) if s.isVisible())
        below = [x for x in there if x[0] >= top]       # the first whose head is in view, or
        pick = (below or there[-1:])[:1]                 # the one the view is inside
        if below and below[0][0] >= top + scroll.viewport().height():
            pick = [x for x in there if x[0] < top][-1:] or pick
        kept = (list(sections)[pick[0][1]], pick[0][0] - top) if pick else None
    yield
    if kept is None or _gone(kept[0]):
        return
    from src.ui.soon import soon
    from src.ui.ui_kit import relayout
    bar, (section, at) = scroll.verticalScrollBar(), kept

    def back() -> int:
        relayout(section)
        bar.setValue(y(section) - at)
        return bar.value()
    put = back()
    # Words that wrap have their height at Qt's next turn. Not if the writer,
    # or something landed on, has moved it meanwhile.
    soon(lambda: back() if bar.value() == put else None, scroll, section)


def _again(scroll: Any, widget: Any, top: bool) -> None:
    wanted = getattr(scroll, "_landing", None)
    if wanted is None or wanted() is not widget:
        return                                   # something else was asked for since
    scroll._landing = None
    _scroll(scroll, widget, top)


def _scroll(scroll: Any, widget: Any, top: bool) -> None:
    try:
        if not scroll.isVisible() or not _holds(scroll.widget(), widget):
            return
        from PyQt6.QtCore import QPoint
        from src.ui.ui_kit import relayout
        relayout(widget)
        y = widget.mapTo(scroll.widget(), QPoint(0, 0)).y()
        bar, room = scroll.verticalScrollBar(), scroll.viewport().height()
        if not top and bar.value() <= y and y + widget.height() <= bar.value() + room:
            return
        bar.setValue(0 if y <= 12 else y - MARGIN)
    except Exception as e:                       # it is open, if not scrolled to
        print(f"[panel] {e}")
