"""What a writer can do from the tabs, the ribbon, the side panel, the chat,
the list and the status line, written down from the running app (piece E.1),
and the one check that each is still within reach.

    venv/bin/python scripts/layout_capabilities.py --write [FILE]
    venv/bin/python scripts/layout_capabilities.py --widgets [FILE]
    venv/bin/python scripts/layout_capabilities.py --settings [FILE]
    venv/bin/python scripts/layout_capabilities.py --check      # each line, now

``walk(win)`` makes the lines from a main window with the hybrid sample open.
``reachable(win, line)`` says where a line's thing is now: ``"in view"``,
``"in a menu"``, ``"hidden"`` (alive, drawn nowhere) or ``"gone"``. Later
pieces and E.11 use these two and write no walker of their own.

**"In view" means a click away as drawn:** the panel closed, a ribbon tab not
in front or a screen not in front still counts, because what opens it is
drawn. Menus are opened by sending ``aboutToShow``, never by showing one.

**How a later piece keeps its lines true.** Nothing here names a place, only
the thing (``find``). A thing that moves is found where it now is. A button
that is hidden and has become a menu's entry counts as ``"in a menu"`` when a
drawn button of the ribbon, chat, list or panel has, at any depth, an entry

* whose submenu *is* the button's own menu, or
* whose property ``standsFor`` is the button
  (``action.setProperty("standsFor", button)``), or
* with the button's own words (an icon, a ▾ and a count left out).

A container that is shut and opened by something else says what opens it:
``container.setProperty("openedBy", button)``. The side panel and the list
need not: ◧ Panel and the list's own button are known here. A screen's row in
the list is an item with ``KIND`` "screen" and the tab's key in ``SCOPE``.

Lines already in the file are kept as they are (their ``test`` too); a second
``--write`` only adds. It reads no project of the writer's, runs no model and
keeps every setting in a scratch folder.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, NamedTuple, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT), str(ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

LINES = ROOT / "tests" / "data" / "layout_capabilities.json"
WIDGETS = ROOT / "tests" / "data" / "before_phase_e" / "widgets.json"
SETTINGS = ROOT / "tests" / "fixtures" / "before_phase_e" / "WindowGeometry.ini"

IN_VIEW, IN_A_MENU, HIDDEN, GONE = "in view", "in a menu", "hidden", "gone"
#: The ``after`` of a thing that stops being drawn (simple_layout.md, rule 3).
NOT_DRAWN = "built, not drawn, until E.12"
UNCHANGED = "unchanged"

ABOUT = ("What a writer can do from the tabs, the ribbon, the side panel, the chat, the list and "
         "the status line, made from the running app by scripts/layout_capabilities.py on 19 Dec "
         "2026, before phase E changed any of it (piece E.1; docs/publishing/simple_layout.md). "
         "'today' is where it is, 'after' where the design puts it, 'piece' the piece that moves "
         "it, 'find' how a program finds the thing itself wherever it is drawn, 'test' the test "
         "that proves it in its new place (filled by that piece), 'open' the subproject's kind it "
         "was read with, 'when' a thing shown only at times, 'was' how it was found and named before "
         "LF.6 or LF.8 gave it another home (for the older code). 'goes' is the one thing the design "
         "lets go. 'callers' is every place in src/ that uses a way in which phase E changes, as "
         "it was on 19 Dec.")
GOES = ["Dragging the subproject's tabs into another order: never stored, so it lasted until the "
        "app closed. The rows have one order (E.2b; section 3, E (p))."]


# ── Small things ───────────────────────────────────────────────────────

def _addr(obj: Any) -> int:
    """The Qt object behind a wrapper (never compared by ``is``), 0 when gone."""
    from PyQt6 import sip
    try:
        return 0 if obj is None or sip.isdeleted(obj) else int(sip.unwrapinstance(obj))
    except TypeError:
        return 0


def words(text: Any) -> str:
    """Words as a writer would say them: no markup, &&, ▾, key or count."""
    t = re.sub(r"<[^>]+>", "", str(text or "")).split("\t")[0]
    t = t.replace("&&", "&").replace("▾", "").replace("▸", "")
    t = re.sub(r"\s*\(\d[\d,]*\)\s*$", "", t)
    t = re.sub(r"\s*·\s*\d[\d,]*\s*$", "", t)
    t = re.sub(r"[A-Z][a-z]{2}\s+\d{1,2},\s+\d{4},?\s+\d.*$", "(a date and time)", t)
    if t[:1].isdigit():
        t = re.sub(r"\d[\d,.]*", "#", t)
    return " ".join(t.split())


def _plain(text: Any) -> str:
    """``words`` without a leading icon, in small letters."""
    return re.sub(r"^[^\w]+", "", words(text)).casefold()


def _said(w: Any) -> str:
    """A widget's words: its text, else its accessible name, else the start of
    its tooltip. Never what a writer typed in it."""
    typed = any(w.inherits(c) for c in ("QLineEdit", "QTextEdit", "QPlainTextEdit",
                                        "QAbstractSpinBox", "QComboBox"))
    t = "" if typed else words(w.text() if callable(getattr(w, "text", None)) else w.property("text"))
    return t or words(w.accessibleName()) or words((w.toolTip() or "").split("\n")[0].split(":")[0])


def entries(menu: Any, before: Tuple[str, ...] = (), depth: int = 0) -> List[Tuple[Tuple[str, ...], Any]]:
    """(path, action) for each entry of ``menu`` and its submenus, as they
    would open; lines and entries not shown left out."""
    out: List[Tuple[Tuple[str, ...], Any]] = []
    if menu is None or depth > 6:
        return out
    menu.aboutToShow.emit()
    for a in menu.actions():
        if a.isSeparator() or not a.isVisible() or not words(a.text()):
            continue
        path = before + (words(a.text()),)
        out.append((path, a))
        if a.menu() is not None:
            out += entries(a.menu(), path, depth + 1)
    return out


def found(root: Any, kind: type) -> List[Any]:
    """``findChildren``, less any handed back as an older object of another
    type: asking that for what it has not got ends the process (E.11). Such an
    older object is let go first and the children asked for again, so the
    control that has its address now is not missed (E.13)."""
    from PyQt6 import sip
    older = [w for w in root.findChildren(kind) if not _its_own(w, kind)]
    for w in older:
        print(f"[found] an older {type(w).__name__} stood for a {w.metaObject().className()}")
        sip.setdeleted(w)                          # what it was is gone
    return [w for w in root.findChildren(kind) if w.inherits(kind.__name__)]


def _its_own(w: Any, kind: type) -> bool:
    """Whether the Python object is of the type Qt says the widget is."""
    known = next((c.__name__ for c in type(w).__mro__ if c.__module__.startswith("PyQt6.")), "")
    return w.inherits(kind.__name__) and (not known or w.inherits(known))


def _menu_of(w: Any) -> Any:
    m = getattr(w, "menu", None)
    try:
        return m() if callable(m) else None
    except TypeError:
        return None


# ── The places things are held ─────────────────────────────────────────

def _holders(win: Any) -> Dict[str, Any]:
    """What ``find``'s "on" names."""
    me = win.manuscript_editor
    ce = getattr(me, "current_chapter_editor", None)
    side = getattr(win, "chat_side", None)
    return {"editor": ce, "tests": getattr(ce, "tests_row", None),
            "ribbon": getattr(ce, "write_ribbon", None), "write": me,
            "chat": getattr(win, "chat_widget", None), "card": getattr(me, "chapters_head", None),
            "panel away": getattr(side, "box", None), "holder": getattr(side, "holder", None),
            "lines": getattr(win, "screen_lines", None), "window": win}


def _attr(obj: Any, dotted: str) -> Any:
    for name in dotted.split("."):
        obj = getattr(obj, name.removesuffix("()"), None)
        if name.endswith("()") and obj is not None:
            obj = obj()
        if obj is None:
            return None
    return obj


def _held(win: Any, w: Any) -> Tuple[str, str]:
    """(holder, attribute) of a widget, ("", "") when nothing holds it."""
    want = _addr(w)
    for on, holder in _holders(win).items():
        for name, value in list(vars(holder).items()) if hasattr(holder, "__dict__") else []:
            if value is w or (hasattr(value, "metaObject") and _addr(value) == want):
                return on, name
    return "", ""


def _inside(win: Any, on: str) -> Any:
    """The widget to look inside for a thing no attribute holds."""
    h = _holders(win)
    return win.manuscript_editor.left_panel if on == "list" else h.get(on)


def find_widget(win: Any, find: Dict[str, Any]) -> Any:
    """The widget ``find`` names, wherever it is now, or None."""
    on, attr = find.get("on", "window"), find.get("attr", "")
    if attr:
        w = _attr(_holders(win).get(on), attr)
        return w if _addr(w) else None
    from PyQt6.QtWidgets import QWidget
    where = _inside(win, on)
    if where is None:
        return None
    for w in found(where, QWidget):
        if w.metaObject().className() == find.get("class") and \
                find.get("name") in (w.objectName(), words(w.accessibleName()), _said(w)):
            return w
    return None


# ── Is it drawn? ───────────────────────────────────────────────────────

class Entry(NamedTuple):
    """One entry behind a drawn button, as it was when the menu was read: an
    entry itself is gone once its menu is filled again (E.3)."""
    path: Tuple[str, ...]
    menu: int                                 # its submenu's address, 0 for none
    stands: int                               # the button it stands for (``standsFor``), 0 for none
    text: str


class Look:
    """One look at a window: what is drawn, and the menus within reach. Made
    anew by ``reachable`` unless one is passed (many lines, nothing changed
    between them)."""

    def __init__(self, win: Any):
        self.win = win
        self.me = win.manuscript_editor
        self.ce = getattr(self.me, "current_chapter_editor", None)
        self._menus: Optional[List[Entry]] = None
        self._busy: set = set()

    # what is shut and can be opened
    def _opens(self, box: Any) -> bool:
        a = _addr(box)
        if a in self._busy:
            return False
        self._busy.add(a)
        try:
            by = box.property("openedBy")
            if by is not None:
                return self.widget(by) in (IN_VIEW, IN_A_MENU)
            side = getattr(self.win, "chat_side", None)
            panel = [getattr(self.ce, "right_panel", None), getattr(side, "box", None),
                     getattr(side, "holder", None)]
            if a in [_addr(p) for p in panel if p is not None]:
                return self.widget(getattr(self.ce, "toggle_planner_btn", None)) == IN_VIEW
            if a == _addr(self.me.left_panel):
                btn = self.me.sidebar_toggle_btn
                return not box.isAncestorOf(btn) and self.drawn(btn)
            return False
        finally:
            self._busy.discard(a)

    def drawn(self, w: Any, when: bool = False) -> bool:
        """Is ``w`` drawn, or a tab or a ◧ away? ``when``: it is shown only at
        times, so the first thing that hides it is passed over."""
        from PyQt6.QtWidgets import QStackedWidget
        ribbon = getattr(self.ce, "write_ribbon", None)
        while w is not None and _addr(w) != _addr(self.win):
            up = w.parentWidget()
            if up is None and w.isWindow() and _addr(w) != _addr(self.win):
                return not w.isHidden()                   # a screen in its own window
            if w.isHidden():
                page = up is not None and up.inherits("QStackedWidget")
                if page and ribbon is not None and _addr(up) == _addr(ribbon.stack):
                    if not self.drawn(ribbon.bar):        # its tab is the way to it
                        return False
                elif not page and not self._opens(w):
                    if not when:
                        return False
                    when = False
            elif up is not None and up.inherits("QStackedWidget") and ribbon is not None \
                    and _addr(up) == _addr(ribbon.stack):
                pass                                      # the page in front
            w = up
        return w is not None

    def menus(self) -> List[Entry]:
        """Every entry behind a drawn button of the ribbon, the chat, the list,
        the panel (LF.5: Feedback's More reports ▾ and Add ▾) and its head."""
        if self._menus is None:
            self._menus = []
            side = getattr(self.win, "chat_side", None)
            roots = [getattr(self.ce, "write_ribbon", None), getattr(self.win, "chat_widget", None),
                     self.me.left_panel, getattr(self.ce, "feedback_widget", None),
                     getattr(getattr(side, "box", None), "head", None)]
            from PyQt6.QtWidgets import QAbstractButton
            for root in roots:
                for b in found(root, QAbstractButton) if root is not None else []:
                    m = _menu_of(b)
                    if m is not None and self.drawn(b):
                        self._menus += [
                            Entry(p, _addr(a.menu()), _addr(a.property("standsFor")), a.text())
                            for p, a in entries(m, (words(b.text()) or _said(b),))]
        return self._menus

    def stands(self, w: Any) -> bool:
        """Is there an entry, behind a drawn button, for ``w``?"""
        own, me = _addr(_menu_of(w)), _addr(w)
        said = {_plain(w.text() if callable(getattr(w, "text", None)) else ""),
                _plain(w.accessibleName())} - {""}
        for e in self.menus():
            if own and e.menu == own:
                return True
            if e.stands:
                if e.stands == me:
                    return True
                continue
            if _plain(e.text) in said:
                return True
        return False

    def widget(self, w: Any, when: bool = False) -> str:
        if not _addr(w):
            return GONE
        if self.drawn(w, when):
            return IN_VIEW
        return IN_A_MENU if self.stands(w) else HIDDEN

    # the list's rows
    def rows(self, kind: str, key: str = "") -> List[Any]:
        from PyQt6.QtWidgets import QTreeWidget, QTreeWidgetItemIterator
        from src.ui import manuscript_tree as mt
        out = []
        screens = getattr(self.win, "screen_rows", None)
        away = screens is not None and not screens.is_open() and self.drawn(screens.button)
        for tree in found(self.me.left_panel, QTreeWidget):
            if not self.drawn(tree):
                continue
            it = QTreeWidgetItemIterator(tree)
            while it.value() is not None:
                row = it.value()
                put_away = away and screens.is_projects(row)      # Screens ▾ opens them (E.13)
                if row.data(0, mt.KIND) == kind and (put_away or not row.isHidden()) and \
                        (not key or row.data(0, mt.SCOPE) == key):
                    out.append(row)
                it += 1
        return out


# ── Each kind of ``find`` ──────────────────────────────────────────────

def _bar_shows(look: Look, bar: Any, i: int) -> bool:
    return i >= 0 and bar.isTabVisible(i) and look.drawn(bar)


def _tab(look: Look, find: Dict[str, Any]) -> str:
    from PyQt6.QtWidgets import QTabWidget
    win, of, key = look.win, find["of"], find["key"]
    groups = getattr(win, "screen_groups", None)
    if of == "main":
        unit = groups.groups.get(key) or groups.screens.get(
            {"publish": "publishing", "studio": "video_studio"}.get(key, key))
        if unit is None:
            return GONE
        lines = getattr(win, "screen_lines", None)
        if lines is not None and key in lines.keys and \
                _bar_shows(look, lines.bar, lines.keys.index(key) + 1):
            return IN_VIEW
        i = next((n for n in range(win.tab_widget.count())
                  if _addr(QTabWidget.widget(win.tab_widget, n)) == _addr(unit.slot)), -1)
        if _bar_shows(look, win.tab_widget.tabBar(), i):
            return IN_VIEW
        if look.rows("screen", key) or (key == "write" and look.rows("chapter")):
            return IN_VIEW
        return HIDDEN
    if of == "revise":
        unit, group = groups.screens.get(key), groups.groups.get("revise")
        if unit is None or group is None:
            return GONE
        i = group.inner.indexOf(unit.slot)
        return IN_VIEW if i >= 0 and group.inner.tabBar().isTabVisible(i) else HIDDEN
    if of == "ribbon":
        ribbon = getattr(look.ce, "write_ribbon", None)
        own = getattr(getattr(ribbon, "line", None), "buttons", {}).get(key)
        if own is not None:                              # LF.6: Checks and Read aloud are buttons
            return look.widget(own)
        row = getattr(ribbon, "rows", {}).get(key)
        if row is None:
            return GONE
        names = [ribbon.bar.tabText(i) for i in range(ribbon.bar.count())]
        if _bar_shows(look, ribbon.bar, names.index(key) if key in names else -1) \
                or look.drawn(row.parentWidget()):
            return IN_VIEW
        from PyQt6.QtWidgets import QToolButton
        if any(_plain(b.text()) == _plain(key) and _menu_of(b) is not None and look.drawn(b)
               for b in found(ribbon, QToolButton)):
            return IN_VIEW
        return IN_A_MENU if any(_plain(e.path[-1]) == _plain(key) and e.menu
                                for e in look.menus()) else HIDDEN
    if of in ("panel", "panel away"):
        holder = look.ce if of == "panel" else win.chat_side.holder
        tabs = look.ce.right_panel if of == "panel" else holder
        page = _attr(holder, key)
        if not _addr(page):
            return GONE
        i = tabs.indexOf(page)
        if i >= 0:
            return IN_VIEW if _bar_shows(look, tabs.tabBar(), i) else HIDDEN
        return look.widget(page)                         # moved inside another tab
    if of == "card":
        head = _holders(win)["card"]
        if head is not None and look.drawn(head.links) and f"'{key}'" in head.links.text():
            return IN_VIEW
        return IN_VIEW if look.rows("screen", key) else HIDDEN
    if of == "list":
        return IN_VIEW if look.rows(key) else GONE
    return GONE


def _right_clicks(win: Any) -> Dict[str, Any]:
    """Each right-click menu of the tabs and the list, as a function that
    makes it. Nothing is shown."""
    from PyQt6.QtCore import QPoint
    from PyQt6.QtWidgets import QMenu
    from src.ui import manuscript_tree as mt, subproject_groups_ui as sgu
    me, groups = win.manuscript_editor, win.screen_groups
    tree, project = me.manuscript_tree, win.current_project

    def unit_menu(unit):
        menu = QMenu(win.tab_widget)
        groups._menu_for(menu, unit)
        return menu

    @contextmanager
    def caught():
        seen: List[Any] = []
        real = QMenu.exec
        QMenu.exec = lambda self, *a, **k: seen.append(self)
        try:
            yield seen
        finally:
            QMenu.exec = real

    def part(scope, cid):
        with caught() as seen:
            tree.chapter_menu(scope, cid, QPoint(0, 0))
        return seen[0] if seen else None

    def other():
        from src.ui import beside_window
        got: List[Any] = []

        def choose(menu):
            got.extend(words(a.text()) for a in menu.actions() if not a.isSeparator())
        sp = next(s for s in project.subprojects if s.id != project.active_subproject_id)
        beside_window.other_part_menu(tree, sp.id, sp.manuscript.chapters[0].id, QPoint(0, 0), choose)
        return got

    scope = project.active_subproject_id
    out = {f"tab {u.key}": (lambda u=u: unit_menu(u))
           for u in [*groups.screens.values(), *groups.groups.values()]}
    out["the project's card"] = lambda: _holders(win)["card"].context_menu()[0]
    out["the first subproject's row"] = lambda: tree.manuscript_menu(None)[0]
    second = next(iter(project.subprojects), None)
    if second is not None:
        out["another subproject's row"] = lambda: tree.manuscript_menu(second.id)[0]
        out["a part of a subproject that is not open"] = other
    out["a part"] = lambda: part(scope, me.current_chapter_editor.chapter.id)
    heading = next((r for r in Look(win).rows(sgu.GROUP)), None)
    if heading is not None:
        out["a group's heading"] = lambda: sgu.group_menu(tree, heading)[0]
    return out


def _menu_words(made: Any) -> List[str]:
    if isinstance(made, list):
        return made
    return [" ▸ ".join(p) for p, _a in entries(made)]


def _action(look: Look, line: Dict[str, Any]) -> str:
    find = line["find"]
    path = tuple(find["path"])
    if path[0] == "right-click":
        make = _right_clicks(look.win).get(path[1])
        if make is None:
            return GONE
        if path[1].startswith("tab "):                   # its tab, or its row, is what is clicked
            key = path[1][4:]
            of = "revise" if key in ("critique", "attributions") else "main"
            key = {"publishing": "publish", "video_studio": "studio"}.get(key, key)
            if _tab(look, {"of": of, "key": key}) != IN_VIEW:
                return HIDDEN
        made = make()
        now = _menu_words(made)
        if hasattr(made, "deleteLater"):
            made.deleteLater()
        return IN_A_MENU if now and set(line.get("entries", [])) <= set(now) else GONE
    if "button" in find:
        btn = find_widget(look.win, find["button"])
        if btn is None:
            return GONE
        here = look.widget(btn, bool(line.get("when")))
        paths = [p for p, _a in entries(_menu_of(btn))]
        if path[1:] not in paths:
            return GONE
        return IN_A_MENU if here in (IN_VIEW, IN_A_MENU) else HIDDEN
    for a in look.win.menuBar().actions():               # the menu bar's
        if words(a.text()) == path[0] and path[1:] in [p for p, _a in entries(a.menu())]:
            return IN_A_MENU
    return GONE


def reachable(win: Any, line: Dict[str, Any], look: Optional[Look] = None) -> str:
    """Where the line's thing is now: "in view", "in a menu", "hidden" or
    "gone". ``look``: one look for many lines, while nothing changes."""
    look = look or Look(win)
    find = line.get("find") or {}
    what = find.get("what")
    if what == "tab":
        return _tab(look, find)
    if what == "action":
        return _action(look, line)
    if what in ("widget", "text"):
        w = find_widget(win, find)
        if what == "text" and not find.get("attr") and (w is None or w.isHidden()):
            from PyQt6.QtWidgets import QWidget          # E.9: a sentence moved to a tooltip
            where = _inside(win, find.get("on", "window"))
            return IN_VIEW if where is not None and any(
                find["name"] in words(t.toolTip()) and look.drawn(t)
                for t in found(where, QWidget)) else GONE
        return look.widget(w, bool(line.get("when")))
    return GONE


# ── The walk ───────────────────────────────────────────────────────────

def _id(find: Dict[str, Any]) -> str:
    what = find["what"]
    if what == "tab":
        return f"tab:{find['of']}:{find['key']}"
    if what == "action":
        return "action:" + " > ".join(find["path"])
    return f"{what}:{find.get('on', '')}:{find.get('attr') or find.get('name')}"


def _find_for(win: Any, w: Any, what: str = "widget", on: str = "window") -> Dict[str, Any]:
    cls = w.metaObject().className()
    holder, attr = _held(win, w)
    if attr:
        return {"what": what, "class": cls, "on": holder, "attr": attr,
                "name": words(w.accessibleName()) or _said(w)}
    return {"what": what, "class": cls, "on": on, "name": words(w.accessibleName()) or _said(w)}


#: Where each part of today's layout goes: (after, piece), from the tables of
#: simple_layout.md. ``{n}`` is the thing's own words.
AFTER = {
    "project tab": ("A row of the list, under the project's card: {n}", "E.2b"),
    "write tab": ("The open subproject's row and its parts, in the list: a part chosen is Write on it",
                  "E.2b"),
    "subproject tab": ("A row of the list, under the open subproject: {n}", "E.2b"),
    "tab menu": ("Right-click its row in the list", "E.2b"),
    "revise tab": ("Unchanged, inside Revise", UNCHANGED),
    "link": ("A row of the list, under the project's card: {n}", "E.2b"),
    "home": ("On the one line of tools, always", "E.3"),
    "tool": ("{t} ▾, above the page: {n}", "E.3"),
    "on the line": ("On the line above the page: {n}", "LF.6"),
    "report": ("Feedback ▸ More reports ▾: {n}", "LF.6"),
    "panel tab": ("The side panel's tab of the same name", UNCHANGED),
    "feedback tab": ("The side panel's Feedback tab, with the Companion inside it", "E.4"),
    "companion tab": ("Inside the side panel's Feedback tab", "E.4"),
    "chat more": ("The chat's More ▾", "E.5"),
    "chat room": ("The chat's More ▾", "LF.8"),
    "list button": ("‹ List, at the list's head on every screen; List › on the strip while it is shut",
                    "E.2"),
    "hint": ("The list's tooltip", "E.9"),
    "goal": ("Set a daily target…, one quiet link, until a target is set; then the box as today", "E.9"),
    "status": ("The status line: the words and the total always, the rest at a click on it", "E.9"),
    "bar": (NOT_DRAWN, "E.2b"),
    "ribbon bar": (NOT_DRAWN, "E.3"),
    "same": ("Where it is today", UNCHANGED),
}


def _line(find: Dict[str, Any], area: str, today: str, rule: str, n: str = "", t: str = "",
          **more: Any) -> Dict[str, Any]:
    after, piece = AFTER[rule]
    return {"id": _id(find), "area": area, "today": today, "after": after.format(n=n, t=t),
            "piece": piece, "test": "", "find": find, **more}


def _with_menu(win: Any, w: Any, find: Dict[str, Any], area: str, today: str, rule: str, t: str,
               **more: Any) -> List[Dict[str, Any]]:
    """The lines for each entry of a button's menu, by path."""
    menu = _menu_of(w)
    if menu is None:
        return []
    name = find["name"]
    button = {k: v for k, v in find.items() if k != "what"}
    out = []
    for path, _a in entries(menu):
        if any(p.startswith("#") for p in path):
            continue                                   # a count or a line of the text, not a thing to do
        full = " ▸ ".join((name, *path))
        out.append(_line({"what": "action", "path": [name, *path], "button": button}, area,
                         f"{today} ▸ {' ▸ '.join(path)}", rule, full, t, **more))
    return out


def _walk_tabs(win: Any) -> List[Dict[str, Any]]:
    out, lines = [], win.screen_lines
    groups, tabs = win.screen_groups, win.tab_widget
    from PyQt6.QtWidgets import QTabWidget
    from src.ui import screen_groups as sg
    for i, key in enumerate(lines.keys, 1):
        n = words(lines.bar.tabText(i))
        out.append(_line({"what": "tab", "of": "main", "key": key}, "tabs",
                         f"The project's line of tabs ▸ {n}", "project tab", n))
    slots = {_addr(u.slot): u for u in groups.all_units()}
    keys = {members[0] if len(members) == 1 else key: key for key, _l, members in sg.GROUPS}
    for i in range(tabs.count()):
        if not tabs.tabBar().isTabVisible(i):
            continue
        unit = slots.get(_addr(QTabWidget.widget(tabs, i)))
        key = keys.get(unit.key, unit.key) if unit is not None else tabs.tabText(i)
        n = words(tabs.tabText(i))
        out.append(_line({"what": "tab", "of": "main", "key": key}, "tabs",
                         f"The subproject's line of tabs ▸ {n}",
                         "write tab" if key == "write" else "subproject tab", n))
    for key in ("critique", "attributions"):
        out.append(_line({"what": "tab", "of": "revise", "key": key}, "tabs",
                         f"Revise ▸ {words(groups.screens[key].label)}", "revise tab"))
    out.append(_line({"what": "widget", "class": "QTabBar", "on": "lines", "attr": "bar",
                      "name": "projectLine"}, "tabs", "The project's line of tabs itself", "bar"))
    out.append(_line({"what": "widget", "class": "QTabBar", "on": "window", "attr": "tab_widget.tabBar()",
                      "name": ""}, "tabs", "The subproject's line of tabs itself", "bar"))
    out.append(_line({"what": "text", "on": "lines", "attr": "project_name", "name": "projectLineName"},
                     "tabs", "The project's name, at the head of its line", "bar"))
    out.append(_line({"what": "text", "on": "lines", "attr": "sub_name", "name": "subprojectLineName"},
                     "tabs", "The open subproject's name, at the head of its line", "bar"))
    return out


def _walk_ribbon(win: Any) -> List[Dict[str, Any]]:
    from src.ui import write_ribbon as wr
    ce = win.manuscript_editor.current_chapter_editor
    out, ribbon = [], ce.write_ribbon
    way = getattr(ce, "feedback_one_way", None)
    for name, w in ribbon.line.buttons.items():          # LF.6: the line's own buttons
        if name in ribbon.line.pages:
            continue
        out.append(_line({"what": "tab", "of": "ribbon", "key": name}, "ribbon",
                         f"Write's line ▸ {name}", "on the line", name))
        find = _find_for(win, w, "widget", "ribbon")
        out.append(_line(find, "ribbon", f"Write's line ▸ {name}", "on the line", name))
        out += _with_menu(win, w, find, "ribbon", f"Write's line ▸ {name}", "on the line", name)
    if way is not None:
        more = way.head.more_btn
        find = {"what": "widget", "class": "QToolButton", "on": "editor",
                "attr": "feedback_one_way.head.more_btn", "name": words(more.accessibleName())}
        out.append(_line(find, "ribbon", "Feedback ▸ More reports", "report", find["name"]))
    for name in wr.TABS:
        if way is not None and name in (wr.REVIEW, wr.TESTS):
            if name == wr.TESTS:
                out += _walk_reports(win, more, find)
            continue
        out.append(_line({"what": "tab", "of": "ribbon", "key": name}, "ribbon",
                         f"Write's ribbon ▸ {name}", "home" if name == wr.HOME else "tool", name, name))
        row = ribbon.rows[name]
        for i in range(row.count()):
            w = row.itemAt(i).widget()
            if w is None or w.isHidden() or w.metaObject().className() == "QFrame":
                continue                               # a line between, or another kind's button
            find = _find_for(win, w, "text" if w.inherits("QLabel") else "widget", "ribbon")
            today = f"Write's ribbon ▸ {name} ▸ {words(getattr(w, 'text', str)()) or find['name']}"
            if w.inherits("QSpinBox"):
                today = f"Write's ribbon ▸ {name} ▸ {find['name']}"
            rule = "home" if name == wr.HOME else "tool"
            out.append(_line(find, "ribbon", today, rule, find["name"], name))
            out += _with_menu(win, w, find, "ribbon", today, rule, name)
    side = win.manuscript_editor.sidebar_toggle_btn
    out.append(_line(_find_for(win, side), "ribbon", "Before the ribbon's tabs ▸ ◂ " + words(side.text()),
                     "list button"))
    out.append(_line({"what": "widget", "class": "QTabBar", "on": "ribbon", "attr": "bar",
                      "name": "writeRibbonTabs"}, "ribbon", "The ribbon's line of tabs itself",
                     "ribbon bar"))
    out.append(_line(_find_for(win, ribbon.details_btn), "ribbon",
                     "After the ribbon's tabs ▸ Companion (◧ Panel opens the same panel)", "ribbon bar"))
    return out


def _walk_reports(win: Any, more: Any, find: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The entries of Feedback's More reports ▾ (LF.6), the ones it makes and
    the ones the Tests page's own menus hold, each once."""
    return _with_menu(win, more, find, "ribbon", "Feedback ▸ More reports", "report",
                      find["name"])


def _walk_panel(win: Any) -> List[Dict[str, Any]]:
    ce, side, out = win.manuscript_editor.current_chapter_editor, win.chat_side, []
    rules = {"planner_widget": "panel tab", "feedback_widget": "feedback tab",
             "companion.panel": "companion tab", "chat_page": "panel tab",
             "planner_page": "panel tab", "feedback_page": "feedback tab",
             "companion_page": "companion tab", "page": "panel tab"}
    for of, holder, tabs, keys, place in (
            ("panel", ce, ce.right_panel, list(rules)[:4], "The side panel"),
            ("panel away", side.holder, side.holder, list(rules)[4:],
             "The side panel with no part open")):
        known = {_addr(_attr(holder, k)): k for k in keys}
        for i in range(tabs.count()):
            key = known.get(_addr(tabs.widget(i)), f"tab {i}")
            n = words(tabs.tabText(i))
            out.append(_line({"what": "tab", "of": of, "key": key}, "panel", f"{place} ▸ {n}",
                             rules.get(key, "same"), n))
    for w, today in ((ce.toggle_planner_btn, "The status line ▸ ◧ Panel (Ctrl+\\)"),
                     (ce.close_panel_btn, "The side panel's head ▸ Hide ✕"),
                     (side.box.change, "The side panel beside another screen, its head ▸ Change ▾"),
                     (side.holder.close_btn, "The side panel with no part open, its head ▸ Hide ✕")):
        out.append(_line(_find_for(win, w), "panel", today, "same"))
    out.append(_line(_find_for(win, side.box.name, "text"), "panel",
                     "The side panel beside another screen, its head: the part it shows", "same"))
    return out


#: The chat's parts that stay as they are, and those shown only at times.
_CHAT_MORE = ("add_event_btn", "remember_btn", "new_chat_btn", "delete_chat_btn",
              "compact_btn", "preview_btn", "input_shrink_btn", "input_grow_btn",
              "input_size_reset_btn")
_CHAT_WHEN = {"insert_combo": "Help with is Drafting", "output_combo": "Help with is Drafting",
              "char_pov_combo": "Help with is Drafting", "writing_pov_combo": "Help with is Drafting",
              "rating_excellent_btn": "a reply can be rated", "rating_good_btn": "a reply can be rated",
              "rating_skip_btn": "a reply can be rated"}


_CHOOSERS = {"chats_combo": "Your chats", "mode_combo": "Help with", "insert_combo": "Insert",
             "output_combo": "Output", "char_pov_combo": "Character", "writing_pov_combo": "Narrative"}


def _walk_chat(win: Any) -> List[Dict[str, Any]]:
    from PyQt6.QtWidgets import QAbstractButton, QComboBox
    chat, out = win.chat_widget, []
    shown = [w for w in found(chat, QAbstractButton)] + list(found(chat, QComboBox))
    for w in shown:
        on, attr = _held(win, w)
        if attr == "clear_btn":                    # LF.8: More ▾'s New chat does it
            continue
        find = _find_for(win, w, on="chat")
        if not find["name"] and attr not in _CHOOSERS:
            continue
        place = "head" if chat.header_frame.isAncestorOf(w) or attr in (
            "new_chat_btn", "delete_chat_btn", "compact_btn", "chats_combo") else "foot"
        if w.inherits("QComboBox"):
            find["name"] = _CHOOSERS.get(attr, find["name"])
        today = f"The chat's {place} ▸ {words(getattr(w, 'text', str)()) or find['name']}"
        more = {"when": _CHAT_WHEN[attr]} if attr in _CHAT_WHEN else {}
        out.append(_line(find, "chat", today, "chat more" if attr in _CHAT_MORE else "same", **more))
    out.append(_line({"what": "widget", "class": "_ChatInput", "on": "chat", "attr": "input_field",
                      "name": ""}, "chat", "The chat's foot ▸ the box to type in", "same"))
    out.append(_line({"what": "text", "class": "QLabel", "on": "chat", "attr": "usage_label",
                      "name": "chatUsage"}, "chat", "The chat's head: this chat's tokens", "chat room"))
    out.append(_line({"what": "widget", "class": "_ShortLink", "on": "chat", "attr": "look_over_link",
                      "name": "lookOverLink"}, "chat", "The chat's head ▸ Look over replies (n)", "same",
                     when="a reply waits to be looked over"))
    return out


def _walk_list(win: Any) -> List[Dict[str, Any]]:
    from PyQt6.QtWidgets import QAbstractButton, QLabel
    from src.ui import project_title as pt
    me, out = win.manuscript_editor, []
    head = _holders(win)["card"]
    out.append(_line({"what": "widget", "class": "ProjectTitle", "on": "write", "attr": "chapters_head",
                      "name": "projectTitle"}, "list",
                     "The list ▸ the project's card (a click: World or Characters, the last used)", "same"))
    link = pt.link_words(win.current_project)
    for key in pt.LINKS:
        out.append(_line({"what": "tab", "of": "card", "key": key}, "list",
                         f"The project's card ▸ {link[key]} (in Project ▾ while the list is narrow)",
                         "link", link[key]))
    kinds = {"manuscript": "a subproject's row", "chapter": "a part's row",
             "group": "a group's heading", "new": "＋ New subproject…"}
    for key, said in kinds.items():
        if Look(win).rows(key):
            out.append(_line({"what": "tab", "of": "list", "key": key}, "list", f"The list ▸ {said}",
                             "same"))
    for w in found(me.left_panel, QAbstractButton):
        if w.isHidden() or not _said(w) or _addr(w) == _addr(me.sidebar_toggle_btn):
            continue
        find = _find_for(win, w, on="list")
        out.append(_line(find, "list", f"The list ▸ {words(w.text())} ({words(w.toolTip())})", "same"))
    out.append(_line({"what": "widget", "class": me.goal_foot.metaObject().className(), "on": "write",
                      "attr": "goal_foot", "name": "goalFoot"}, "list",
                     "The list's foot ▸ the daily target", "goal"))
    skip = [me.goal_foot, head]
    for w in found(me.left_panel, QLabel):
        if not w.isHidden() and words(w.text()) and not any(s.isAncestorOf(w) for s in skip):
            out.append(_line(_find_for(win, w, "text", "list"), "list", f"The list: “{words(w.text())}”",
                             "hint"))
    return out


def _tab_words(win: Any, key: str) -> str:
    """The words on the tab of a screen (or a group), without its icon."""
    from src.ui import screen_groups as sg
    label = next((label for g, label, members in sg.GROUPS if members == (key,) or g == key), "")
    return sg._plain_name(label) or {**win.screen_groups.screens}[key].name


def _walk_right_clicks(win: Any) -> List[Dict[str, Any]]:
    out = []
    for name, make in _right_clicks(win).items():
        tab = name.startswith("tab ")
        key = name[4:]
        if tab and key in ("critique", "attributions"):
            rule = "revise tab"
        else:
            rule = "tab menu" if tab else "same"
        made = make()
        found = _menu_words(made)
        if hasattr(made, "deleteLater"):
            made.deleteLater()
        if found:
            today = f"Right-click {name}"
            if tab:
                today = (f"Right-click the {_tab_words(win, key)} tab ▸ {found[0]} "
                         "(Bring … Back, while it is there)")
            out.append(_line({"what": "action", "path": ["right-click", name]},
                             "tabs" if tab else "list", today, rule, entries=found))
    return out


def _walk_status(win: Any) -> List[Dict[str, Any]]:
    ce, out = win.manuscript_editor.current_chapter_editor, []
    bottom = ce.ribbon_bottom
    for i in range(bottom.count()):
        w = bottom.itemAt(i).widget()
        if w is None or not w.inherits("QLabel"):
            continue
        find = {k: v for k, v in _find_for(win, w, "text").items() if k != "name"}
        said = {"word_count_label": "the words in this part", "total_word_count_label": "the total",
                "readability_label": "FK grade and reading ease",
                "grammar_status_label": "the grammar checker"}.get(find.get("attr", ""), words(w.text()))
        out.append(_line(find, "status", f"The status line: {said}", "status"))
    return out


def walk(win: Any) -> List[Dict[str, Any]]:
    """One line for every thing, from a main window with the sample open."""
    out = []
    for part in (_walk_tabs, _walk_ribbon, _walk_panel, _walk_chat, _walk_list, _walk_right_clicks,
                 _walk_status):
        out += part(win)
    twice = sorted({x["id"] for x in out if sum(y["id"] == x["id"] for y in out) > 1})
    if twice:
        raise ValueError(f"two things with one id: {twice}")
    return out


# ── Who calls what phase E changes ─────────────────────────────────────

CALLS = {"write_ribbon.show_tab": ("show_tab", None), "Ribbon.add": ("add", "ribbon"),
         "ribbon.rows (a widget put on a page without add)": ("rows", "ribbon"),
         "_show_right_panel": ("_show_right_panel", None),
         "CompanionController.open_panel": ("open_panel", None),
         "screen_lines.retitle": ("retitle", None), "_toggle_sidebar": ("_toggle_sidebar", None)}


def callers() -> Dict[str, List[str]]:
    """Each place in ``src/``: "src/ui/x.py:12 in name". Read as Python, so a
    word in a comment is not a caller."""
    out: Dict[str, List[str]] = {k: [] for k in CALLS}
    for f in sorted((ROOT / "src").rglob("*.py")):
        text = f.read_text(encoding="utf-8", errors="replace")
        if not any(a in text for a, _b in CALLS.values()):
            continue
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
        name = f.relative_to(ROOT).as_posix()

        def visit(node: ast.AST, inside: str) -> None:
            for child in ast.iter_child_nodes(node):
                here = inside
                if isinstance(child, (ast.FunctionDef, ast.ClassDef)):
                    here = f"{inside}.{child.name}".lstrip(".")
                said = owner = ""
                if isinstance(child, ast.Attribute):
                    said, owner = child.attr, ast.unparse(child.value)
                elif isinstance(child, ast.Constant) and isinstance(child.value, str):
                    said = child.value
                for key, (attr, of) in CALLS.items():
                    if said == attr and (of is None or owner.split(".")[-1].endswith(of)):
                        out[key].append(f"{name}:{child.lineno} in {here or 'the module'}")
                visit(child, here)
        visit(tree, "")
    return out


# ── The app, with the sample open ──────────────────────────────────────

def open_sample(win: Any, folder: Path) -> Any:
    """The hybrid sample in ``win``, a group made, a part open, a reply in the
    chat. ``folder`` is a scratch folder."""
    import kind_samples
    from PyQt6.QtWidgets import QApplication
    from src.data import subproject_store as store
    project = kind_samples.build_hybrid(Path(folder))
    store.put(project, project.subprojects[-1].id, store.new_group(project, "Season one"))
    win.current_project = project
    win._load_project_into_ui()
    open_part(win, None)
    win.chat_widget.add_message("Assistant", "The pier could be sold in chapter two.")
    QApplication.processEvents()
    return project


def open_part(win: Any, scope: Optional[str]) -> None:
    """The first part of subproject ``scope``, on Write."""
    from PyQt6.QtWidgets import QApplication
    from src.ui import background, screen_groups
    me = win.manuscript_editor
    if (win.current_project.active_subproject_id or None) != (scope or None):
        me.switch_subproject(scope)
    screen_groups.show(win, me)
    me.chapter_list.setCurrentRow(0)
    for _ in range(3):
        background.wait_all(10000)
        QApplication.processEvents()


def record(win: Any) -> List[Dict[str, Any]]:
    """``walk`` with each subproject of the sample open in turn: a line is
    kept once, with the first kind it was found for (``open``)."""
    from src.models import project_kind as pk
    p, out, seen = win.current_project, [], set()
    for scope in [None] + [s.id for s in p.subprojects]:
        open_part(win, scope)
        for line in walk(win):
            if line["id"] not in seen:
                seen.add(line["id"])
                out.append({**line, "open": pk.kind_of(p, scope)})
    open_part(win, None)
    return out


@contextmanager
def main_window() -> Iterator[Any]:
    """The app's own main window for a script, as the tests' fixture makes it
    (tests/test_screen_lines.py): no project of the writer's, no model, every
    box answered No."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    import src.utils.proofing as pf
    app = QApplication.instance() or QApplication(sys.argv[:1])
    pf.LanguageToolEngine.ensure_started = lambda self: False
    for n in ("information", "warning", "critical", "question"):
        setattr(QMessageBox, n, staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    from src.ui.main_window import MainWindow
    MainWindow._startup_load_project = lambda self: None
    MainWindow._confirm_unsaved_changes = lambda self: True
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    yield win
    from src.ui import background
    background.wait_all(10000)


# ── The widget trees, for E.11 ─────────────────────────────────────────

_INSIDE_QT = ("QScrollBar", "QAbstractScrollAreaScrollBarContainer", "QHeaderView", "QTabBar",
              "QStackedWidget", "QComboBoxPrivateContainer", "QComboBoxListView", "QSplitterHandle",
              "QSizeGrip", "QMenu")


def widget_tree(top: Any, without: Tuple[Any, ...] = ()) -> Dict[str, int]:
    """Every control under ``top`` as "class | object name | words", with how
    many; menus' entries as "entry | button | path". Not what was typed."""
    from PyQt6.QtWidgets import QWidget
    out: Dict[str, int] = {}

    def add(key: str) -> None:
        out[key] = out.get(key, 0) + 1
    for w in found(top, QWidget):
        cls, name = w.metaObject().className(), w.objectName()
        if cls in _INSIDE_QT or name.startswith("qt_") or any(s.isAncestorOf(w) for s in without):
            continue
        up = w.parentWidget()
        if up is not None and any(up.inherits(c) for c in ("QComboBox", "QAbstractSpinBox")):
            continue
        said = _said(w)
        if w.inherits("QLabel"):
            said = said[:40]                           # enough to know it by
        if not (name or said):
            continue
        add(f"{cls} | {name} | {said}")
        if w.inherits("QAbstractButton") and _menu_of(w) is not None:
            for path, _a in entries(_menu_of(w)):
                add(f"entry | {said} | {' ▸ '.join(path)}")
    return dict(sorted(out.items()))


def widgets(win: Any) -> Dict[str, Any]:
    """The trees of the ten screens and of the frame round them, the menu
    bar's entries, and how many of each main part is built."""
    from PyQt6.QtWidgets import QWidget
    from src.ui import screen_groups
    groups = win.screen_groups
    screens = {k: u.content for k, u in groups.screens.items()}
    for w in screens.values():
        screen_groups.show(win, w)
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()
    open_part(win, None)
    from PyQt6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)   # the parts shut before
    built: Dict[str, int] = {}
    ce = win.manuscript_editor.current_chapter_editor
    parts = [type(w).__name__ for w in (*screens.values(), win.chat_widget, win.chat_side.holder,
                                        ce.write_ribbon, ce.companion.panel, ce.planner_widget,
                                        ce.feedback_widget, win.manuscript_editor.manuscript_tree)]
    for w in found(win, QWidget):
        if type(w).__name__ in parts:
            built[type(w).__name__] = built.get(type(w).__name__, 0) + 1
    bar = [" ▸ ".join((words(a.text()), *p)) for a in win.menuBar().actions() if a.menu() is not None
           for p, _x in entries(a.menu())]
    return {"screens": {k: widget_tree(w) for k, w in screens.items()},
            "frame": widget_tree(win, tuple(screens.values())),
            "menu bar": bar, "built": dict(sorted(built.items()))}


# ── A settings file as the app writes one ──────────────────────────────

def settings_file(win: Any, to: Path) -> None:
    """The window's settings after a writer chose a ribbon tab, used a screen
    of Revise, put a screen in its own window and shut a heading of Feedback:
    written by the app's own code, then copied from the scratch folder."""
    import shutil
    from PyQt6.QtWidgets import QApplication
    from src.ui import feedback_sources, screen_groups, ui_kit, write_ribbon
    groups = win.screen_groups
    write_ribbon.show_tab(win.manuscript_editor, "Review")
    screen_groups.show(win, win.attributions_tab)
    for key in ("critique", "characters"):
        unit = groups.screens[key]
        groups.detach(unit)
        QApplication.processEvents()
        groups.bring_back(unit)
    screen_groups.show(win, win.attributions_tab)
    open_part(win, None)
    s = ui_kit._settings()
    s.setValue(feedback_sources.CLOSED_KEY, "companion")
    s.sync()
    to.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(s.fileName(), to)


# ── The command ────────────────────────────────────────────────────────

def _scratch() -> Path:
    """This process on a scratch HOME, offscreen, in Light, its settings in a
    scratch folder. Before anything of the app is imported."""
    home = Path(tempfile.mkdtemp(prefix="layout_home_"))
    os.environ.update(HOME=str(home), QT_QPA_PLATFORM="offscreen", WRITINGAID_THEME="light",
                      QT_DISABLE_EMOJI_SEGMENTER="1",
                      WRITINGAID_SCRATCH_SETTINGS=str(home / "settings"),
                      WRITINGAID_MODEL_LOCK_DIR=str(home / "lock"))
    from src.utils.scratch_settings import for_script
    for_script()
    return home


def _save(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {path}")


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--write", nargs="?", const=str(LINES), metavar="FILE")
    ap.add_argument("--widgets", nargs="?", const=str(WIDGETS), metavar="FILE")
    ap.add_argument("--settings", nargs="?", const=str(SETTINGS), metavar="FILE")
    ap.add_argument("--check", action="store_true", help="say where each line's thing is now")
    args = ap.parse_args(argv)
    home, code = _scratch(), 0
    with main_window() as win:
        open_sample(win, home / "hybrid")
        if args.write:
            path = Path(args.write)
            old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
            lines = list(old.get("lines", []))
            have = {x["id"] for x in lines}
            lines += [x for x in record(win) if x["id"] not in have]
            _save(path, {"_about": ABOUT, "goes": GOES, "lines": lines,
                         "callers": old.get("callers") or callers()})
            areas: Dict[str, int] = {}
            for x in lines:
                areas[x["area"]] = areas.get(x["area"], 0) + 1
            print(f"{len(lines)} lines: " + ", ".join(f"{k} {n}" for k, n in areas.items()))
        if args.check:
            data = json.loads(LINES.read_text(encoding="utf-8"))
            for line, answer in check(win, data["lines"]):
                if answer not in (IN_VIEW, IN_A_MENU):
                    print(f"  {answer}: {line['id']} ({line['after']})")
                    code = code or int(line["after"] != NOT_DRAWN)
        if args.widgets:
            _save(Path(args.widgets), widgets(win))
        if args.settings:
            settings_file(win, Path(args.settings))
            print(f"wrote {args.settings}")
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


def check(win: Any, lines: List[Dict[str, Any]]) -> List[Tuple[Dict[str, Any], str]]:
    """(line, where it is) for each line, with the subproject open that it
    was read with."""
    from src.models import project_kind as pk
    p, out = win.current_project, []
    for scope in [None] + [s.id for s in p.subprojects]:
        mine = [x for x in lines if x.get("open") == pk.kind_of(p, scope)]
        if not mine:
            continue
        open_part(win, scope)
        look = Look(win)
        out += [(x, reachable(win, x, look)) for x in mine]
    open_part(win, None)
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
