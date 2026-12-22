"""The paper's Form report's links, on screen (piece Z.16).

``analysis_menu.on_link`` hands this module the ``analysis:paper-…`` links
of the Form report (``paper_checks.lines``); the ``wa-goto:`` ones (a loose
citation, a section) go where every report's quotes go.

* ``paper-ref:<id>``: the reference's page (Revise ▸ Attributions,
  ``source_links_ui.open_source``).
* ``paper-abstract:<scope>``: Publish's Paper package, the paper chosen,
  on its Abstract.

Nothing is stored; a link whose place has gone does nothing.
"""

from __future__ import annotations

from typing import Any

from src.utils import paper_checks as pc


def on_link(grader: Any, action: str, key: str) -> bool:
    try:
        from src.ui.analysis_menu import main_window_of
        mw = main_window_of(grader)
        if mw is None:
            return False
        if action == pc.REF_LINK:
            from src.ui import source_links_ui
            return source_links_ui.open_source(mw, key)
        if action == pc.ABSTRACT_LINK:
            return open_abstract(mw, key)
    except Exception as e:                                  # noqa: BLE001
        print(f"[paper checks] link {action}:{key}: {e}")
    return False


def open_abstract(mw: Any, scope: str) -> bool:
    """Publish ▸ the package (the list's first entry), the paper ``scope``,
    its Abstract."""
    from PyQt6.QtCore import Qt
    from src.ai import paper_package as pp
    from src.ui import screen_groups
    am = getattr(mw, "agent_manager", None)
    if am is None:
        return False
    screen_groups.show(mw, am)
    lst = am.agent_list
    for i in range(lst.count()):
        if lst.item(i).data(Qt.ItemDataRole.UserRole) == am.PACKAGE:
            lst.setCurrentRow(i)
            break
    view = getattr(am, "package_view", None)
    if view is None:
        return False
    view.flush()
    pick = view.part_pick if getattr(view, "_media", None) else view.scope_pick
    i = pick.findData(scope)                        # a paper is a part of the package (Z.14)
    if i >= 0 and i != pick.currentIndex():
        pick.setCurrentIndex(i)                     # its own handler loads the paper
    view.show_document(pp.ABSTRACT)
    return True
