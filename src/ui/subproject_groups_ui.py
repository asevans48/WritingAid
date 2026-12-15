"""Groups in the sidebar (piece J.4).

The writer chose "One level, with groups": a subproject holds parts and
nothing else, and subprojects can sit under a named heading in the list
("Night Shift" ▸ Season 1, Season 2). The heading is only a label: it
holds no writing, has no kind and is never "open". The groups are kept in
``<project>.subprojects.json`` (``src/data/subproject_store.py``), written
only once the writer makes one.

* **Drawn** (``arrange``, a call line at the end of the tree's rebuild):
  the rows stay in the project's own order. Where a row's subproject
  belongs to a group not yet drawn, the group's heading is drawn there
  with all its members after it; an empty group is drawn at the end, so
  it can be filled. A heading is a top-level row of its own kind
  (``GROUP``) in small capitals with the count of its members; its
  members stay top-level rows below it (so every row action is as it
  was), and collapsing the heading hides them. Collapsed is remembered per
  project in the app's settings, not in the file.
* **Made and changed from menus**, no new button: the title's right-click ▸
  **New group…**; a subproject's right-click ▸ **Move to group ▸** (each
  group, ticked for its own; **No group**; **A new group…**); a heading's
  right-click ▸ **Rename…** (in place), **Remove the group** (asks first),
  **New subproject in this group…**; a subproject row dragged onto a
  heading joins it. Each change says so on the status bar with **Undo**.
* **An unsaved project** keeps no groups: the entries are greyed with the
  reason in their tooltip.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QInputDialog, QMenu, QMessageBox, QTreeWidgetItem

from src.data import subproject_store as store

GROUP = "group"                                    # the tree's KIND for a heading
GROUP_ID = Qt.ItemDataRole.UserRole + 12           # the heading's group id
MEMBER_OF = Qt.ItemDataRole.UserRole + 13          # a subproject row's group id

NEW_GROUP = "New group…"
MOVE_TO_GROUP = "Move to group"
NO_GROUP = "No group"
A_NEW_GROUP = "A new group…"
RENAME = "Rename…"
REMOVE = "Remove the group"
NEW_IN_GROUP = "New subproject in this group…"
NAME_TITLE = "New group"
NAME_LABEL = ("Name the group. It is a heading in the list over the subprojects you "
              "put in it; it holds no writing.")
UNSAVED = ("Save the project first: groups are kept in the file beside the project "
           "(<project>.subprojects.json).")
SETTINGS_KEY = "subproject_groups/collapsed"


# ── The settings: which headings are collapsed ─────────────────────────

def _settings_key(project: Any) -> str:
    return f"{SETTINGS_KEY}/{getattr(project, 'project_path', '') or 'unsaved'}"


def collapsed(project: Any) -> List[str]:
    try:
        raw = QSettings("WritingAid", "WritingAid").value(_settings_key(project), [])
    except Exception:
        return []
    if isinstance(raw, str):
        raw = [raw] if raw else []
    return [g for g in (raw or []) if isinstance(g, str)]


def set_collapsed(project: Any, group_id: str, closed: bool) -> None:
    now = [g for g in collapsed(project) if g != group_id] + ([group_id] if closed else [])
    try:
        QSettings("WritingAid", "WritingAid").setValue(_settings_key(project), now)
    except Exception as e:
        print(f"[subproject groups] {e}")


# ── Drawn ──────────────────────────────────────────────────────────────

def _kind_role():
    from src.ui import manuscript_tree as mt
    return mt.KIND, mt.SCOPE, mt.MS


def _heading(tree: Any, group: Dict[str, Any], count: int) -> QTreeWidgetItem:
    kind, _scope, _ms = _kind_role()
    item = QTreeWidgetItem([group.get("name") or "", str(count)])
    item.setData(0, kind, GROUP)
    item.setData(0, GROUP_ID, group["id"])
    item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                  | Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsDropEnabled)
    item.setChildIndicatorPolicy(QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator)
    item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    f = QFont(item.font(0))
    f.setCapitalization(QFont.Capitalization.AllUppercase)
    f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 108)
    f.setBold(True)
    item.setFont(0, f)
    try:
        from src.ui.ui_kit import PALETTE
        from PyQt6.QtGui import QBrush, QColor
        item.setForeground(0, QBrush(QColor(PALETTE["ink_faint"])))
    except Exception:
        pass
    n = "1 subproject" if count == 1 else f"{count} subprojects"
    item.setToolTip(0, f"{group.get('name') or ''}: a group of {n}. A heading only: it holds "
                       "no writing.\n\nClick to fold · double-click or F2 to rename · drop a "
                       "subproject here to put it in · right-click for more")
    return item


def arrange(tree: Any, project: Any) -> None:
    """Put each group's heading over its members (the tree's call line,
    after its rows are built and before ＋ New subproject…)."""
    if project is None or not store.can_keep(project):
        return
    try:
        groups = store.groups(project)
    except Exception as e:
        print(f"[subproject groups] {e}")
        return
    if not groups:
        return
    kind, scope_role, ms = _kind_role()
    rows = []
    while tree.topLevelItemCount():
        rows.append(tree.takeTopLevelItem(0))
    by_scope = {(r.data(0, scope_role) or None): r for r in rows if r.data(0, kind) == ms}
    shut = set(collapsed(project))
    drawn: set = set()
    placed: set = set()
    out: List[QTreeWidgetItem] = []

    def draw(group):
        wanted = set(store.members(project, group["id"]))
        members = [s for s in by_scope if s in wanted]      # in the project's own order
        head = _heading(tree, group, len(members))
        out.append(head)
        for m in members:
            row = by_scope[m]
            row.setData(0, MEMBER_OF, group["id"])
            out.append(row)
            placed.add(id(row))
        drawn.add(group["id"])
    group_of = {}
    for g in groups:
        for m in store.members(project, g["id"]):
            group_of.setdefault(m, g)
    for r in rows:
        if id(r) in placed:
            continue
        s = r.data(0, scope_role) or None
        g = group_of.get(s) if r.data(0, kind) == ms else None
        if g is not None and g["id"] not in drawn:
            draw(g)
            continue
        out.append(r)
    for g in groups:                              # an empty group, at the end: to be filled
        if g["id"] not in drawn:
            draw(g)
    for r in out:
        tree.addTopLevelItem(r)
    for r in out:                                 # Qt forgets expansion when items move
        if r.data(0, kind) == GROUP:
            r.setExpanded(r.data(0, GROUP_ID) not in shut)
        elif r.data(0, kind) == ms:
            s = r.data(0, scope_role) or None
            r.setExpanded(s == tree._active() or s in tree._expanded)
    _hide_folded(tree)
    try:                                          # a subproject row can be dragged onto a heading
        for r in out:
            if r.data(0, kind) == ms:
                r.setFlags(r.flags() | Qt.ItemFlag.ItemIsDragEnabled)
    except Exception:
        pass


def _hide_folded(tree: Any) -> None:
    """A member row is hidden while its group's heading is folded."""
    kind = _kind_role()[0]
    items = [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]
    open_ = {it.data(0, GROUP_ID): it.isExpanded() for it in items if it.data(0, kind) == GROUP}
    for it in items:
        gid = it.data(0, MEMBER_OF)
        if gid is not None:
            it.setHidden(not open_.get(gid, True))


def folded(tree: Any, item: QTreeWidgetItem, expanded: bool) -> None:
    """A heading folded or opened: its members hide or show, remembered."""
    try:
        if item.data(0, _kind_role()[0]) != GROUP:
            return
        project = tree.me.project
        set_collapsed(project, item.data(0, GROUP_ID), not expanded)
        _hide_folded(tree)
    except Exception as e:                        # never escape a slot
        print(f"[subproject groups] {e}")


def toggle(tree: Any, item: QTreeWidgetItem) -> None:
    item.setExpanded(not item.isExpanded())


# ── Changes, each with Undo ────────────────────────────────────────────

def _changed(tree: Any, text: str, before: Optional[List[Dict[str, Any]]]) -> None:
    project = tree.me.project

    def undo():
        if store.restore_groups(project, before):
            tree.rebuild()
            tree.announce("Put the groups back as they were.", undo=False)
    tree.rebuild()
    tree.announce(text, undo=True, undo_fn=undo)


def _ask_name(tree: Any, title: str, text: str = "") -> Optional[str]:
    name, ok = QInputDialog.getText(tree, title, NAME_LABEL, text=text)
    name = (name or "").strip()
    return name if ok and name else None


def new_group(tree: Any, scope: Any = "none") -> Optional[str]:
    """New group… (and, with ``scope``, put that subproject in it)."""
    project = tree.me.project
    if not store.can_keep(project):
        return None
    name = _ask_name(tree, NAME_TITLE)
    if name is None:
        return None
    before = store.stored_groups(project)
    gid = store.new_group(project, name)
    if gid is None:
        tree.announce("The group could not be kept (the file beside the project could not be "
                      "written). Nothing was changed.", undo=False)
        return None
    if scope != "none":
        store.put(project, scope, gid)
    _changed(tree, f"Made the group “{name}”.", before)
    return gid


def move_to(tree: Any, scope: Optional[str], group_id: Optional[str]) -> bool:
    project = tree.me.project
    before = store.stored_groups(project)
    if store.group_of(project, scope) == group_id:
        return False
    if not store.put(project, scope, group_id):
        return False
    name = project.scope_label(scope)
    if group_id is None:
        text = f"“{name}” is in no group now."
    else:
        g = next((g for g in store.groups(project) if g["id"] == group_id), {})
        text = f"Put “{name}” in “{g.get('name', '')}”."
    _changed(tree, text, before)
    return True


def rename(tree: Any, group_id: str, name: str) -> bool:
    project = tree.me.project
    name = " ".join((name or "").split())
    old = next((g.get("name", "") for g in store.groups(project) if g["id"] == group_id), "")
    if not name or name == old:
        if not name:
            tree.announce(f"A group needs a name, so “{old}” was kept.", undo=False)
        tree.schedule()
        return False
    before = store.stored_groups(project)
    if not store.rename_group(project, group_id, name):
        return False
    _changed(tree, f"Renamed the group “{old}” to “{name}”.", before)
    return True


def remove(tree: Any, group_id: str, ask: bool = True) -> bool:
    """Remove the group, after asking; its subprojects stay."""
    project = tree.me.project
    g = next((g for g in store.groups(project) if g["id"] == group_id), None)
    if g is None:
        return False
    n = len(store.members(project, group_id))
    stay = ("The subproject in it stays." if n == 1 else
            f"The {n} subprojects in it stay." if n else "It is empty.")
    if ask:
        reply = QMessageBox.question(
            tree, REMOVE, f"Remove the group “{g.get('name', '')}”? {stay} Only the heading goes.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return False
    before = store.stored_groups(project)
    if not store.remove_group(project, group_id):
        return False
    _changed(tree, f"Removed the group “{g.get('name', '')}”. {stay}", before)
    return True


def new_in_group(tree: Any, group_id: str) -> bool:
    """New subproject in this group…: the usual box, then put it in."""
    me = tree.me
    project = me.project
    had = {sp.id for sp in getattr(project, "subprojects", [])}
    me._create_subproject()
    made = [sp.id for sp in getattr(project, "subprojects", []) if sp.id not in had]
    if not made:
        return False
    store.put(project, made[0], group_id)
    tree.rebuild()
    return True


# ── Menus (call lines in the tree and the title card) ──────────────────

def _greyed(act: Any, project: Any) -> None:
    if not store.can_keep(project):
        act.setEnabled(False)
        act.setToolTip(UNSAVED)


def add_to_title_menu(me: Any, menu: QMenu, actions: Dict[Any, Any]) -> None:
    project = getattr(me, "project", None)
    tree = getattr(me, "manuscript_tree", None)
    if project is None or tree is None or not hasattr(project, "subprojects"):
        return
    a = menu.addAction(NEW_GROUP)
    a.setData("group")
    _greyed(a, project)
    actions[a] = lambda: new_group(tree)


def add_to_row_menu(tree: Any, menu: QMenu, scope: Optional[str]) -> None:
    """A subproject's right-click ▸ Move to group ▸."""
    project = tree.me.project
    sub = menu.addMenu(MOVE_TO_GROUP)
    sub.menuAction().setData("group")
    sub.setToolTipsVisible(True)
    if not store.can_keep(project):
        sub.setEnabled(False)
        sub.menuAction().setToolTip(UNSAVED)
        return
    mine = store.group_of(project, scope)
    for g in store.groups(project):
        act = sub.addAction(g.get("name") or "")
        act.setData("group")
        act.setCheckable(True)
        act.setChecked(g["id"] == mine)
        act.triggered.connect(lambda _c=False, gid=g["id"]: move_to(tree, scope, gid))
    if store.groups(project):
        sub.addSeparator()
    act = sub.addAction(NO_GROUP)
    act.setData("group")
    act.setCheckable(True)
    act.setChecked(mine is None)
    act.triggered.connect(lambda _c=False: move_to(tree, scope, None))
    act = sub.addAction(A_NEW_GROUP)
    act.setData("group")
    act.triggered.connect(lambda _c=False: new_group(tree, scope))


def group_menu(tree: Any, item: QTreeWidgetItem):
    """A heading's right-click: (menu, {action: what it does})."""
    gid = item.data(0, GROUP_ID)
    menu = QMenu(tree)
    actions: Dict[Any, Any] = {}
    a = menu.addAction(RENAME)
    a.setToolTip("Edit the group's name here in the list (or double-click it, or press F2)")
    actions[a] = lambda: tree.editItem(item, 0)
    a = menu.addAction(NEW_IN_GROUP)
    actions[a] = lambda: new_in_group(tree, gid)
    menu.addSeparator()
    a = menu.addAction(REMOVE + "…")
    a.setToolTip("The heading goes; the subprojects in it stay, with all their writing.")
    actions[a] = lambda: remove(tree, gid)
    for act in actions:
        act.setData("group")
    return menu, actions


def group_menu_exec(tree: Any, item: QTreeWidgetItem, global_pos: Any) -> None:
    menu, actions = group_menu(tree, item)
    chosen = menu.exec(global_pos)
    if chosen in actions:
        actions[chosen]()


# ── Renaming in place, and a row dropped on a heading ──────────────────

def editor_text(index: Any) -> str:
    return index.data(Qt.ItemDataRole.DisplayRole) or ""


def drop(tree: Any, event: Any) -> bool:
    """A subproject row dropped on a heading joins it. True when handled."""
    try:
        kind, scope_role, ms = _kind_role()
        item = tree.itemAt(event.position().toPoint())
        dragged = [it for it in tree.selectedItems() if it.data(0, kind) == ms]
        if not dragged:
            return False
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()
        if item is None or item.data(0, kind) != GROUP:
            return True                           # rows do not reorder: nothing moves
        gid = item.data(0, GROUP_ID)
        scope = dragged[0].data(0, scope_role) or None
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, lambda: move_to(tree, scope, gid))
        return True
    except Exception as e:                        # never escape a Qt event
        print(f"[subproject groups] drop: {e}")
        return False
