"""Studio second in a series (piece B.3; subproject_studios.md, *The tabs*).

The writer, 12 Dec: in a Video series subproject the open subproject's
line reads Write · Studio · Plot · Revise · Publish; every other kind keeps
today's order, Write · Plot · Revise · Publish · Studio.

``apply(main_window)`` puts the Studio's tab in its place for the open
subproject's kind. It runs as a follower of a switch
(``subproject_switch.FOLLOWERS``), when the open subproject's kind changes
(the Prose Profile's ``kind_changed``, which every Kind ▸ change and its
Undo send), when a project opens (``project_changed``) and when the Studio
comes back from its own window.

* The tab is **moved** (``tabBar().moveTab``), never removed and added
  again: the same page, the same screen, the one in front stays in front,
  and nothing is built. ``screen_groups.show``, the old tab numbers, the
  mover to a window and Multi-Window Mode find a screen by its page, not
  by its place, so they land the same in both orders.
* **The writer's own order wins.** The main tabs can be dragged
  (``tab_widget.setMovable(True)``); a dragged order is kept nowhere (no
  setting, no saved layout: the tabs are laid out from ``GROUPS`` at each
  start). The tab is moved only when the line is in one of the two orders
  this piece knows; a line dragged into any other order is left alone.
* With the Studio out in its own window nothing moves; nor when the two
  lines could not be built (J.4b's fallback of one line).

Nothing is stored.
"""

from __future__ import annotations

from typing import Any, List, Optional

SERIES_KIND = "video_series"
STUDIO = "video_studio"
#: The subproject's line by ``screen_groups`` unit keys: today's, and a series'.
TODAY = ("write", "plot", "revise", "publishing", STUDIO)
SERIES = ("write", STUDIO, "plot", "revise", "publishing")

calls = {"moved": 0}                  # the tests count the moves


def wants_series(project: Any) -> bool:
    """Whether the open subproject is a Video series."""
    if project is None:
        return False
    try:
        from src.models import project_kind as pk
        scope = getattr(project, "active_subproject_id", None) or None
        return pk.kind_of(project, scope) == SERIES_KIND
    except Exception:                            # noqa: BLE001 — today's order then
        return False


def _page(tabs: Any, index: int) -> Any:
    from PyQt6.QtWidgets import QTabWidget
    return QTabWidget.widget(tabs, index)


def _keys(groups: Any) -> List[Optional[str]]:
    """Each tab's unit key, in the tab bar's order (None for a page that is
    no unit's)."""
    tabs = groups.tabs
    out = []
    for i in range(tabs.count()):
        unit = groups._unit_for_page(_page(tabs, i))
        out.append(unit.key if unit is not None else None)
    return out


def line(groups: Any) -> List[str]:
    """The subproject's line, as unit keys in their order (the project's
    four and any page that is no unit's left out)."""
    from src.ui.screen_lines import PROJECT_LINE
    return [k for k in _keys(groups) if k is not None and k not in PROJECT_LINE]


def apply(main_window: Any) -> bool:
    """Put the Studio's tab second for a Video series, last otherwise. True
    when it moved."""
    try:
        return _apply(main_window)
    except Exception as e:                       # never breaks a switch or an open
        print(f"[studio place] {e}")
        return False


def _apply(mw: Any) -> bool:
    groups = getattr(mw, "screen_groups", None)
    if groups is None or getattr(mw, "screen_lines", None) is None:
        return False                             # one line (J.4b's fallback): nothing moves
    try:
        from PyQt6 import sip
        if sip.isdeleted(groups.tabs):
            return False
    except Exception:                            # noqa: BLE001
        pass
    unit = groups.screens.get(STUDIO)
    if unit is None or unit.is_out:
        return False                             # out in its own window: nothing moves
    now = tuple(line(groups))
    if now not in (TODAY, SERIES):
        return False                             # the writer's own order
    want = SERIES if wants_series(getattr(mw, "current_project", None)) else TODAY
    if now == want:
        return False
    keys = _keys(groups)
    src = keys.index(STUDIO)
    if want == SERIES:
        dst = keys.index("write") + 1
    else:
        dst = keys.index("publishing")           # after it, once the Studio has left its place
    if src == dst:
        return False
    groups.tabs.tabBar().moveTab(src, dst)
    calls["moved"] += 1
    lines = getattr(mw, "screen_lines", None)
    if lines is not None:
        lines.follow()
    return True


# ── Call lines (rule 14) ───────────────────────────────────────────────

def install(main_window: Any) -> None:
    """One call line in ``MainWindow.__init__``: the place follows a kind
    change and a project opened."""
    try:
        changed = getattr(main_window, "project_changed", None)
        if changed is not None:
            changed.connect(lambda: apply(main_window))
        ppw = getattr(main_window, "prose_profile_widget", None)
        if ppw is not None and hasattr(ppw, "kind_changed"):
            ppw.kind_changed.connect(lambda: apply(main_window))
    except Exception as e:                       # noqa: BLE001
        print(f"[studio place] not installed: {e}")
