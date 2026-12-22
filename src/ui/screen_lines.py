"""The main tabs on two lines: the project's, then the open subproject's
(the writer's request of 11 Dec, README decision 37).

    [Project name]      Characters · World · Prose Profile · Visuals
    [Subproject name]   Write · Plot · Revise · Publish · Studio

**Line 1, the project:** what every subproject shares. Characters and World
(its History & Timeline and Encyclopedia inside), Prose Profile and
Visuals. It is a small tab bar of its own above the screens, after the
project's name.

**Line 2, the subproject:** the main window's own tab bar, after the open
subproject's name (shown only when the project has more than one). Write,
Plot (today's shared plot; J.5 and J.6 give each subproject its own),
Revise (Critique, Attributions), Publish and Studio (Video Studio).

**Since E.2b both lines are built and not drawn** (``set_drawn``): each
screen is a row of the list at the left (``screen_rows``), read from these
tabs. They are drawn again when the rows cannot be made.

Only one line shows a chosen tab: choosing a screen on one line leaves the
other with none chosen. The screens are the same widgets in the same
``tab_widget`` (``screen_groups`` still owns them): the project's four are
pages of it whose tabs are hidden on line 2 and shown on line 1, so
``screen_groups.show``, the old tab numbers, right-click → its own window,
Multi-Window Mode and every "open X" call land as before.

**Nothing is removed.** The Story group is gone as a group: Plot is on
line 2, Characters and World on line 1, each a tab of its own. Prose Profile
left Revise and Visuals left Studio for line 1. A screen last used inside
the old Story or Studio group is simply chosen by its own tab now.
"""

from __future__ import annotations

from typing import Any, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QMenu, QTabBar, QVBoxLayout, QWidget

#: The project's screens (line 1), in their order: screen keys of ``screen_groups``.
PROJECT_LINE = ("characters", "world", "prose_profile", "visuals")
#: The holder's object name, and the project line's.
HOLDER = "screenLines"
PROJECT_BAR = "projectLine"
NAME_W = 220                         # a long name is elided past this width
PROJECT_TIP = ("{name}: what every {one} shares. Characters, World, Prose Profile, "
               "Visuals.")
SUBPROJECT_TIP = "The open {one}: Write, Plot, Revise, Publish and Studio follow it."


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:                                   # noqa: BLE001
        return obj is None


def _name_label():
    from PyQt6.QtCore import QSize
    from src.ui.ui_kit import ElidedLabel

    class _Name(ElidedLabel):
        """A name that asks for the width both lines share (a tab widget
        sizes its corner from the hint, not from a fixed width)."""
        shared = 0

        def sizeHint(self):                              # noqa: N802 (Qt)
            hint = super().sizeHint()
            return QSize(self.shared, hint.height()) if self.shared else hint

        def minimumSizeHint(self):                       # noqa: N802 (Qt)
            hint = super().minimumSizeHint()
            return QSize(self.shared, hint.height()) if self.shared else hint

    label = _Name(least_chars=4)
    label.setProperty("kind_words_skip", True)          # a name, never relabelled
    label.setMaximumWidth(NAME_W)
    label.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
    try:
        from src.ui import fonts, theme
        from src.ui.styles import T
        if theme.is_nocturne():
            fonts.give(label, "group-title", f"color: {T['text']}; background: transparent;"
                                             " padding: 0 14px 0 12px;")
        else:
            from src.ui.ui_kit import text_style
            label.setStyleSheet(text_style("ink", 13, extra="font-weight: 600;"
                                                            " padding: 0 14px 0 12px;"))
    except Exception as e:                              # noqa: BLE001: a plain label then
        print(f"[screen lines] name style: {e}")
    return label


class Lines:
    """The project's line above the screens; the subproject's name before
    the main window's tab bar."""

    def __init__(self, main_window: Any, groups: Any):
        self.mw = main_window
        self.groups = groups
        self.tabs = groups.tabs
        self._syncing = False
        self.drawn = True                  # E.2b: the list's rows stand in for the tabs
        self.keys: List[str] = []          # the project bar's tabs after the blank one
        self.holder = QWidget()
        self.holder.setObjectName(HOLDER)
        lay = QVBoxLayout(self.holder)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.row = QWidget()
        row = QHBoxLayout(self.row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.project_name = _name_label()
        self.project_name.setObjectName("projectLineName")
        self.bar = QTabBar()
        self.bar.setObjectName(PROJECT_BAR)
        self.bar.setDrawBase(False)
        self.bar.setExpanding(False)
        self.bar.setUsesScrollButtons(True)
        self.bar.setElideMode(Qt.TextElideMode.ElideRight)
        self.bar.setStyleSheet("QTabBar::tab { padding-top: 7px; padding-bottom: 8px; }")
        self.bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.bar.customContextMenuRequested.connect(self._menu)
        row.addWidget(self.project_name)
        row.addWidget(self.bar, 1)
        lay.addWidget(self.row)
        self.sub_name = _name_label()
        self.sub_name.setObjectName("subprojectLineName")
        self._lay = lay
        self.lay_out()
        self.bar.currentChanged.connect(self._chosen)
        self.tabs.currentChanged.connect(lambda *_: self.follow())
        self.refresh()

    # ── Building ─────────────────────────────────────────────────────

    def _page_key(self, index: int) -> Optional[str]:
        unit = self.groups._unit_for_page(_page(self.tabs, index))
        return unit.key if unit is not None else None

    def lay_out(self) -> None:
        """Hide the project's tabs on line 2 and give them line 1."""
        self._syncing = True
        try:
            while self.bar.count():
                self.bar.removeTab(0)
            self.bar.addTab("")                          # chosen while line 2 is
            self.bar.setTabVisible(0, False)
            found = {}
            tab_bar = self.tabs.tabBar()
            for i in range(self.tabs.count()):
                key = self._page_key(i)
                mine = key in PROJECT_LINE
                tab_bar.setTabVisible(i, not mine)
                if mine:
                    found[key] = (self.tabs.tabText(i), self.tabs.tabToolTip(i))
            self.keys = [k for k in PROJECT_LINE if k in found]
            for key in self.keys:
                text, tip = found[key]
                index = self.bar.addTab(text)
                self.bar.setTabToolTip(index, tip)
            self.tabs.setCornerWidget(self.sub_name, Qt.Corner.TopLeftCorner)
            self.sub_name.setVisible(self.drawn)
        finally:
            self._syncing = False
        self.follow()

    # ── Following ────────────────────────────────────────────────────

    def follow(self) -> None:
        """Line 1 shows the project's screen in front, or none chosen."""
        if _deleted(self.bar):
            return
        key = self._page_key(self.tabs.currentIndex())
        want = self.keys.index(key) + 1 if key in self.keys else 0
        if self.bar.currentIndex() != want:
            self._syncing = True
            try:
                self.bar.setCurrentIndex(want)
            finally:
                self._syncing = False
        self.refresh()

    def _unit(self, bar_index: int) -> Any:
        if not 1 <= bar_index <= len(self.keys):
            return None
        return self.groups.screens.get(self.keys[bar_index - 1])

    def _chosen(self, index: int) -> None:
        if self._syncing:
            return
        unit = self._unit(index)
        if unit is not None:
            self.groups.show(unit.content)

    def _menu(self, pos) -> None:
        unit = self._unit(self.bar.tabAt(pos))
        if unit is None:
            return
        menu = QMenu(self.bar)
        self.groups._menu_for(menu, unit)
        menu.exec(self.bar.mapToGlobal(pos))

    # ── The names ────────────────────────────────────────────────────

    def refresh(self) -> None:
        """The project's name on line 1; the open subproject's on line 2,
        when the project has more than one."""
        if _deleted(self.project_name) or _deleted(self.sub_name):
            return
        project = getattr(self.mw, "current_project", None)
        name, sub = names(project)
        from src.ui import subproject_words as sw
        one = sw.ONE
        self.project_name.setText(name)
        self.project_name.setToolTip(PROJECT_TIP.format(name=name or "This project", one=one)
                                     if name else "")
        self.project_name.setVisible(bool(name) and self.drawn)
        self.sub_name.setText(sub)
        self.sub_name.setToolTip(SUBPROJECT_TIP.format(one=one) if sub else "")
        # Both names take one width, so the two lines' tabs start in one
        # column; with no subproject's name, line 2 keeps the room blank.
        self.sub_name.setVisible(bool(sub or name) and self.drawn)
        for label in (self.project_name, self.sub_name):
            label.shared = 0                            # measured as it is
        width = min(NAME_W, max(_natural(self.project_name, name), _natural(self.sub_name, sub)))
        for label in (self.project_name, self.sub_name):
            label.shared = width
            label.setFixedWidth(width)
            label.updateGeometry()
        from PyQt6.QtCore import QEvent
        from PyQt6.QtWidgets import QApplication
        QApplication.sendEvent(self.tabs, QEvent(QEvent.Type.LayoutRequest))   # the corner again
        from src.ui import screen_rows; screen_rows.refresh(self.mw)   # E.2b: the rows are the tabs

    def set_drawn(self, drawn: bool) -> None:
        """Draw both lines, or leave them built and hidden (E.2b: each screen
        is a row of the list; the lines come back if the rows cannot be made)."""
        self.drawn = drawn
        self.row.setVisible(drawn)
        self.tabs.tabBar().setVisible(drawn)
        # Qt counts a hidden bar in the window's least height (50 px in Nocturne;
        # E.11: the Studio did not fit a screen 600 px tall).
        self.tabs.tabBar().setStyleSheet("" if drawn else _NO_ROOM)
        self.refresh()


_NO_ROOM = "QTabBar::tab { height: 0; min-height: 0; padding: 0; margin: 0; border: none; }"


def _natural(label: Any, text: str) -> int:
    """The width ``text`` wants in ``label``, its padding included."""
    if not text:
        return 0
    label.ensurePolished()
    m = label.contentsMargins()
    pad = label.sizeHint().width() - label.fontMetrics().horizontalAdvance(label.text() or "")
    return label.fontMetrics().horizontalAdvance(text) + max(pad, m.left() + m.right()) + 2


def _page(tabs: Any, index: int) -> Any:
    """The page at ``index`` (``tab_widget.widget`` itself, not a routed one)."""
    from PyQt6.QtWidgets import QTabWidget
    return QTabWidget.widget(tabs, index)


def names(project: Any) -> Tuple[str, str]:
    """(the project's name, the open subproject's name or "" when the
    project holds only one)."""
    if project is None:
        return "", ""
    name = str(getattr(project, "name", "") or "")
    if not getattr(project, "subprojects", None):
        return name, ""
    try:
        sp = project.get_active_subproject()
        if sp is not None:
            return name, str(sp.name or "")
        from src.ui import subproject_words as sw
        return name, str(project.get_main_manuscript().title or sw.say(sw.MAIN, project))
    except Exception:                                   # noqa: BLE001
        return name, ""


# ── Call lines (rule 14) ─────────────────────────────────────────────

def install(main_window: Any) -> Optional[QWidget]:
    """After ``screen_groups.install``: returns what goes in the main
    splitter (the two lines over the screens), or None to put the tab
    widget there as before."""
    existing = getattr(main_window, "screen_lines", None)
    if existing is not None:
        return existing.holder
    groups = getattr(main_window, "screen_groups", None)
    if groups is None:
        return None
    try:
        lines = Lines(main_window, groups)
        lines._lay.addWidget(groups.tabs, 1)
    except Exception as e:                              # never lose a tab
        print(f"[screen lines] not available: {e}")
        try:
            bar = groups.tabs.tabBar()
            for i in range(groups.tabs.count()):
                bar.setTabVisible(i, True)
            groups.tabs.setCornerWidget(None, Qt.Corner.TopLeftCorner)
        except Exception:                               # noqa: BLE001
            pass
        return None
    main_window.screen_lines = lines
    changed = getattr(main_window, "project_changed", None)
    if changed is not None:
        changed.connect(lambda: refresh(main_window))
    return lines.holder


def refresh(main_window: Any) -> None:
    """The names again: a project opened, a subproject opened or renamed."""
    lines = getattr(main_window, "screen_lines", None)
    if lines is not None:
        try:
            lines.refresh()
        except Exception as e:                          # noqa: BLE001
            print(f"[screen lines] {e}")


def retitle(main_window: Any, key: str, label: str, tip: str = "") -> None:
    """A project's screen renamed (a true story's People, F.9): its tab on
    line 1 too."""
    lines = getattr(main_window, "screen_lines", None)
    if lines is None or _deleted(lines.bar) or key not in lines.keys:
        return
    i = lines.keys.index(key) + 1
    if lines.bar.tabText(i) != label:
        lines.bar.setTabText(i, label)
    if tip:
        lines.bar.setTabToolTip(i, tip)
    from src.ui import screen_rows; screen_rows.refresh(main_window)   # E.2b


def project_screens(main_window: Any) -> List[Any]:
    """The project's screens (line 1), as widgets."""
    from src.ui import screen_groups as sg
    attrs = dict(sg.OLD_TABS)
    return [w for w in (getattr(main_window, attrs[k], None) for k in PROJECT_LINE)
            if w is not None]
