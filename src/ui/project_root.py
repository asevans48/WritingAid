"""The project at the top of the list (piece E.13;
docs/publishing/simple_layout.md, *The list is the way round*).

The writer, 19 Dec: "I am seeing the project as a top level and subprojects
on par with the project. the project needs to be the top of the hierarchy."

The list is one tree and the project's row is its only root (``PROJECT``,
the row's ``KIND``). Under it, in this order: the project's screens
(``screen_rows``), its subprojects and their groups' headings, and ＋ New
subproject…. A click on it does what a click on the project's card did
before (J.1: World or Characters, the one used last), and its right-click is
the card's menu. It is always open: folded, the list would be one line, and
every way round would be gone. So it has no ▸, and the rows under it stand
where they stood.

**An empty first manuscript has no row of its own** while the project has
other subprojects (:func:`stands_for_first`): no part and no draft. The
project's row stands for it. Every entry its row had is in the project's
right-click, under **Main manuscript (empty) ▸**, with **Open it** first;
parts are dropped on the project's row to go into it. While it is the open
one, the project's row is marked open and Write, Plot, Revise, Publish and
Studio are rows there. With its first part, or a draft, it has its row again.

Nothing here is stored, renamed, switched to or deleted.

Code that looks for the subprojects' rows asks the tree for ``rows()``, never
for its top level.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMenu, QTreeWidgetItem

PROJECT = "project"                                # the KIND of the project's row


def stands_for_first(project: Any) -> bool:
    """Whether the project's row stands for its first manuscript: that has no
    part and no draft, and there are other subprojects. Any doubt is no, so
    its row is drawn."""
    try:
        return bool(project is not None and getattr(project, "subprojects", None)
                    and not project.get_main_manuscript().chapters
                    and not project.drafts_for_scope(None))
    except Exception as e:                         # noqa: BLE001
        print(f"[project row] {e}")
        return False


def drawn(manuscript_editor: Any) -> bool:
    """Whether the list has the project's row (so its name is on it)."""
    tree = getattr(manuscript_editor, "manuscript_tree", None)
    return tree is not None and tree._project() is not None


def of(tree: Any) -> Optional[QTreeWidgetItem]:
    """The project's row, None with no project open."""
    from src.ui.manuscript_tree import KIND
    top = tree.topLevelItem(0)
    return top if top is not None and top.data(0, KIND) == PROJECT else None


def build(tree: Any, project: Any, first_open: bool) -> QTreeWidgetItem:
    """Put the project's row in the (empty) tree. ``first_open``: the open
    manuscript is the empty first one, which has no row."""
    from src.ui import fonts, project_title, theme
    from src.ui.manuscript_tree import KIND, SCOPE
    name = getattr(project, "name", "") or "This project"
    item = QTreeWidgetItem([name, ""])
    item.setData(0, KIND, PROJECT)
    item.setData(0, SCOPE, "")
    item.setData(0, project_title.ACTIVE, first_open)
    flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
    if stands_for_first(project):                  # a part dropped on it goes into the first
        flags |= Qt.ItemFlag.ItemIsDropEnabled
    item.setFlags(flags)
    font = item.font(0)
    font.setBold(True)
    if theme.is_nocturne():
        font.setFamily(fonts.family("group-title"))
        font.setPixelSize(fonts.px("group-title"))
    item.setFont(0, font)
    item.setToolTip(0, tip(project))
    tree.addTopLevelItem(item)
    item.setFirstColumnSpanned(True)
    item.setExpanded(True)
    return item


def tip(project: Any) -> str:
    from src.ui import project_title, subproject_words as sw
    words = project_title.link_words(project)
    text = (f"{getattr(project, 'name', '') or 'This project'}: what every {sw.ONE} shares. "
            f"{words['characters']}, World, Timeline, Encyclopedia.")
    if stands_for_first(project):
        text += "\n\n" + sw.say(sw.FIRST_EMPTY_TIP, project)
    from src.ui import studio_first
    if project.active_subproject_id is None and studio_first.wanted(project, None):
        return text + "\n\nClick for the Studio: nothing is written yet · right-click for more"
    return text + "\n\nClick for World or Characters · right-click for more"


def opened(tree: Any) -> bool:
    """A click on the row: the project's screen used last (J.1), or the Studio
    while its own video series is open with nothing written."""
    from src.ui import project_title, studio_first
    if studio_first.project_clicked(tree):         # its own video series, empty and open
        return True
    return project_title.go(project_title.main_window_of(tree.me), "card")


# ── Its right-click ────────────────────────────────────────────────────

def add_first(manuscript_editor: Any, menu: QMenu, actions: Dict[Any, Any]) -> Optional[QMenu]:
    """The call line in the card's menu: the empty first manuscript's own
    entries, all of them, in a menu of their own (so "Rename…" and "Kind"
    say whose they are)."""
    me = manuscript_editor
    project, tree = getattr(me, "project", None), getattr(me, "manuscript_tree", None)
    if tree is None or not stands_for_first(project):
        return None
    from src.ui import subproject_words as sw
    from src.ui.manuscript_tree import _own_words
    sub, its_own = tree.manuscript_menu(None)
    with _own_words(project, None):                # the first's own kind, whichever is open
        sub.setTitle(sw.say(sw.FIRST_EMPTY, project))
    sub.menuAction().setData("own words")
    from PyQt6.QtGui import QAction
    go = QAction(sw.FIRST_OPEN, sub)
    with _own_words(project, None):
        go.setToolTip(sw.say(sw.FIRST_OPEN_TIP, project))
    first = sub.actions()[0] if sub.actions() else None
    sub.insertAction(first, go)
    if first is not None:
        sub.insertSeparator(first)
    actions[go] = lambda: open_first(tree)
    actions.update(its_own)
    menu.addSeparator()
    menu.addMenu(sub)
    return sub


def open_first(tree: Any) -> None:
    """What a click on its row did: switch to it; Write when it was open."""
    from src.ui import screen_rows, studio_first
    was_open, empty = tree._active() is None, studio_first.wanted(tree._project(), None)
    tree.open_manuscript(None)
    if not studio_first.clicked(tree, None, was_open, empty):
        screen_rows.opened(tree, was_open)


def menu_exec(tree: Any, global_pos: Any) -> None:
    head = getattr(tree.me, "chapters_head", None)
    if head is None or not hasattr(head, "context_menu"):
        return
    menu, actions = head.context_menu()
    chosen = menu.exec(global_pos)
    if chosen in actions:
        actions[chosen]()
