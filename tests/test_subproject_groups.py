"""J.4: groups in the sidebar. The writer chose "One level, with groups": a
named heading over some subprojects, the heading only a label.

Written before the code. Projects are copies of
tests/fixtures/before_phase_j/ (saved before phase J); no model runs."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import subproject_store as store  # noqa: E402
from src.models.project import Manuscript, WriterProject  # noqa: E402
from src.ui import manuscript_tree as mt, subproject_groups_ui as gu  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _copy(tmp_path, name):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _unstamped(path):
    return re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", path.read_bytes())


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    if p.manuscript.chapters:
        me.open_chapter(p.manuscript.chapters[0].id)
    me.show()
    app.processEvents()
    me.manuscript_tree.rebuild()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def _rows(tree):
    """[(kind, text, hidden)] of the top-level rows."""
    out = []
    for i in range(tree.topLevelItemCount()):
        it = tree.topLevelItem(i)
        out.append((it.data(0, mt.KIND), it.text(0), it.isHidden()))
    return out


@pytest.fixture
def asked(monkeypatch):
    """Answers for the name box and the question."""
    from PyQt6.QtWidgets import QInputDialog, QMessageBox
    answers = {"name": "Night Shift", "yes": True, "asked": []}
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(
        lambda *a, **k: (answers["name"], answers["name"] is not None)))

    def question(_w, title, text, *a, **k):
        answers["asked"].append(text)
        return QMessageBox.StandardButton.Yes if answers["yes"] else QMessageBox.StandardButton.No
    monkeypatch.setattr(QMessageBox, "question", staticmethod(question))
    monkeypatch.setattr(gu, "collapsed", lambda project: answers.get("shut", []))
    monkeypatch.setattr(gu, "set_collapsed", lambda p, g, c: answers.__setitem__(
        "shut", [x for x in answers.get("shut", []) if x != g] + ([g] if c else [])))
    return answers


# ── Drawn ──────────────────────────────────────────────────────────────────

def test_no_group_no_heading_and_no_file(app, tmp_path):
    p = _load(_copy(tmp_path, "hybrid"))
    me = _editor(app, p)
    try:
        kinds = [k for k, _t, _h in _rows(me.manuscript_tree)]
        assert gu.GROUP not in kinds and not store.path(p).exists()
    finally:
        _close(app, me)


def test_a_heading_is_drawn_over_its_members_in_the_projects_order(app, tmp_path):
    p = _load(_copy(tmp_path, "hybrid"))
    fall, series = (sp.id for sp in p.subprojects)
    g = store.new_group(p, "Night Shift")
    store.put(p, series, g)
    store.put(p, fall, g)
    me = _editor(app, p)
    try:
        rows = _rows(me.manuscript_tree)
        assert [k for k, _t, _h in rows] == [mt.MS, gu.GROUP, mt.MS, mt.MS, mt.NEW]
        assert rows[1][1] == "Night Shift"
        assert me.manuscript_tree.topLevelItem(1).text(1) == "2"
        # members in the project's order, not the group's
        assert [me.manuscript_tree.topLevelItem(i).data(0, mt.SCOPE) for i in (2, 3)] == \
            [fall, series]
    finally:
        _close(app, me)


def test_the_first_subproject_in_a_group(app, tmp_path):
    p = _load(_copy(tmp_path, "hybrid"))
    series = p.subprojects[1].id
    g = store.new_group(p, "Books")
    store.put(p, None, g)
    store.put(p, series, g)
    me = _editor(app, p)
    try:
        rows = _rows(me.manuscript_tree)
        assert [k for k, _t, _h in rows] == [gu.GROUP, mt.MS, mt.MS, mt.MS, mt.NEW]
        tree = me.manuscript_tree
        assert [tree.topLevelItem(i).data(0, mt.SCOPE) or None for i in (1, 2, 3)] == \
            [None, series, p.subprojects[0].id]
    finally:
        _close(app, me)


def test_an_empty_group_is_drawn_at_the_end(app, tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    store.new_group(p, "Later")
    me = _editor(app, p)
    try:
        rows = _rows(me.manuscript_tree)
        assert rows[-2][0] == gu.GROUP and rows[-2][1] == "Later" and rows[-1][0] == mt.NEW
    finally:
        _close(app, me)


def test_a_member_that_is_gone_is_not_drawn(app, tmp_path):
    import json
    p = _load(_copy(tmp_path, "novel_novellas"))
    fall = p.subprojects[0].id
    store.path(p).write_text(json.dumps({"version": 1, "groups": [
        {"id": "g1", "name": "A", "members": ["gone1", fall]}]}))
    me = _editor(app, p)
    try:
        assert me.manuscript_tree.topLevelItem(1).text(1) == "1"
        assert "gone1" in store.path(p).read_text()
    finally:
        _close(app, me)


def test_an_unreadable_file_draws_no_groups(app, tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    store.path(p).write_text("{ broken")
    me = _editor(app, p)
    try:
        assert gu.GROUP not in [k for k, _t, _h in _rows(me.manuscript_tree)]
        assert any(".unreadable-" in f.name for f in store.path(p).parent.iterdir())
    finally:
        _close(app, me)


def test_a_folded_heading_hides_its_members_and_is_remembered(app, tmp_path, asked):
    p = _load(_copy(tmp_path, "hybrid"))
    g = store.new_group(p, "Night Shift")
    store.put(p, p.subprojects[0].id, g)
    me = _editor(app, p)
    try:
        tree = me.manuscript_tree
        head = tree.topLevelItem(1)
        assert head.data(0, mt.KIND) == gu.GROUP and head.isExpanded()
        head.setExpanded(False)
        app.processEvents()
        assert tree.topLevelItem(2).isHidden() and asked["shut"] == [g]
        tree.rebuild()
        assert not tree.topLevelItem(1).isExpanded() and tree.topLevelItem(2).isHidden()
        assert not tree.topLevelItem(3).isHidden()               # not a member
        tree.activate(tree.topLevelItem(1))                      # a click opens it again
        app.processEvents()
        assert not tree.topLevelItem(2).isHidden() and asked["shut"] == []
    finally:
        _close(app, me)


# ── Made and changed, each with Undo ───────────────────────────────────────

def test_new_group_from_the_title_card(app, tmp_path, asked):
    p = _load(_copy(tmp_path, "novel_novellas"))
    me = _editor(app, p)
    try:
        menu, actions = me.chapters_head.context_menu()
        act = next(a for a in actions if a.text() == gu.NEW_GROUP)
        assert act.isEnabled()
        actions[act]()
        assert [g["name"] for g in store.groups(p)] == ["Night Shift"]
        assert gu.GROUP in [k for k, _t, _h in _rows(me.manuscript_tree)]
        me.manuscript_tree.run_undo()
        assert store.groups(p) == []
        asked["name"] = "   "
        actions[act]()
        assert store.groups(p) == []                            # an empty name is refused
    finally:
        _close(app, me)


def test_move_to_group_in_and_out_with_undo(app, tmp_path, asked):
    p = _load(_copy(tmp_path, "novel_novellas"))
    fall = p.subprojects[0].id
    a = store.new_group(p, "A")
    me = _editor(app, p)
    try:
        tree = me.manuscript_tree
        menu, _actions = tree.manuscript_menu(fall)
        sub = next(x.menu() for x in menu.actions() if x.menu() is not None
                   and x.text() == gu.MOVE_TO_GROUP)
        texts = [x.text() for x in sub.actions() if not x.isSeparator()]
        assert texts == ["A", gu.NO_GROUP, gu.A_NEW_GROUP]
        next(x for x in sub.actions() if x.text() == "A").trigger()
        assert store.group_of(p, fall) == a
        tree.run_undo()
        assert store.group_of(p, fall) is None
        assert gu.move_to(tree, fall, a) and gu.move_to(tree, fall, None)
        assert store.group_of(p, fall) is None
        asked["name"] = "B"
        menu, _actions = tree.manuscript_menu(fall)
        sub = next(x.menu() for x in menu.actions() if x.text() == gu.MOVE_TO_GROUP)
        next(x for x in sub.actions() if x.text() == gu.A_NEW_GROUP).trigger()
        b = next(g["id"] for g in store.groups(p) if g["name"] == "B")
        assert store.group_of(p, fall) == b
    finally:
        _close(app, me)


def test_rename_in_place_and_remove_asked_first_with_undo(app, tmp_path, asked):
    p = _load(_copy(tmp_path, "novel_novellas"))
    fall, ret = (sp.id for sp in p.subprojects)
    g = store.new_group(p, "A")
    store.put(p, fall, g)
    store.put(p, ret, g)
    me = _editor(app, p)
    try:
        tree = me.manuscript_tree
        head = next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
                    if tree.topLevelItem(i).data(0, mt.KIND) == gu.GROUP)
        menu, actions = gu.group_menu(tree, head)
        assert [a.text() for a in menu.actions() if not a.isSeparator()] == \
            [gu.RENAME, gu.NEW_IN_GROUP, gu.REMOVE + "…"]
        assert head.flags() & head.flags().__class__.ItemIsEditable
        assert gu.rename(tree, g, "Harbour")
        assert store.groups(p)[0]["name"] == "Harbour"
        tree.run_undo()
        assert store.groups(p)[0]["name"] == "A"
        asked["yes"] = False
        assert not gu.remove(tree, g)
        assert "The 2 subprojects in it stay." in asked["asked"][-1]
        asked["yes"] = True
        assert gu.remove(tree, g)
        assert store.groups(p) == [] and len(p.subprojects) == 2
        tree.run_undo()
        assert store.members(p, g) == [fall, ret]
    finally:
        _close(app, me)


def test_new_subproject_in_this_group(app, tmp_path, asked, monkeypatch):
    from PyQt6.QtWidgets import QDialog, QInputDialog
    from src.ui import manuscript_kind_ui as mku
    p = _load(_copy(tmp_path, "novel_novellas"))
    g = store.new_group(p, "A")
    me = _editor(app, p)
    try:
        monkeypatch.setattr(mku.NameAndKind, "exec", lambda dlg: QDialog.DialogCode.Accepted)
        monkeypatch.setattr(QInputDialog, "getMultiLineText",
                            staticmethod(lambda *a, **k: ("", True)))
        assert gu.new_in_group(me.manuscript_tree, g)
        assert store.members(p, g) == [p.subprojects[-1].id]
    finally:
        _close(app, me)


def test_a_row_dropped_on_a_heading_joins_it(app, tmp_path):
    from PyQt6.QtCore import QMimeData, QPointF, Qt
    from PyQt6.QtGui import QDropEvent
    p = _load(_copy(tmp_path, "novel_novellas"))
    ret = p.subprojects[1].id
    g = store.new_group(p, "A")
    me = _editor(app, p)
    try:
        tree = me.manuscript_tree
        row = tree.manuscript_item(ret)
        assert row.flags() & Qt.ItemFlag.ItemIsDragEnabled
        tree.clearSelection()
        row.setSelected(True)
        head = next(tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
                    if tree.topLevelItem(i).data(0, mt.KIND) == gu.GROUP)
        pos = QPointF(tree.visualItemRect(head).center())
        ev = QDropEvent(pos, Qt.DropAction.MoveAction, QMimeData(), Qt.MouseButton.LeftButton,
                        Qt.KeyboardModifier.NoModifier)
        tree.dropEvent(ev)
        app.processEvents()
        assert store.group_of(p, ret) == g
        assert len(p.subprojects) == 2 and [sp.id for sp in p.subprojects][1] == ret
    finally:
        _close(app, me)


def test_dropping_a_subproject_leaves_its_group_entry(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QDialog
    p = _load(_copy(tmp_path, "novel_novellas"))
    fall = p.subprojects[0].id
    g = store.new_group(p, "A")
    store.put(p, fall, g)
    me = _editor(app, p)
    try:
        monkeypatch.setattr(QDialog, "exec", lambda dlg: QDialog.DialogCode.Accepted)
        me._delete_subproject(fall)
        assert len(p.subprojects) == 1
        assert [g2["members"] for g2 in store.groups(p)] == [[fall]]
        me.manuscript_tree.rebuild()
        rows = _rows(me.manuscript_tree)
        assert (gu.GROUP, "A", False) in rows                   # the empty group stays
    finally:
        _close(app, me)


# ── Nothing else changes ───────────────────────────────────────────────────

def test_a_novel_file_is_byte_for_byte_after_a_group(app, tmp_path, asked):
    path = _copy(tmp_path, "novel_novellas")
    p = _load(path)
    me = _editor(app, p)
    me._flush_current_chapter()
    p.save_project(str(path))
    settled = _unstamped(path)
    try:
        gid = gu.new_group(me.manuscript_tree)
        gu.move_to(me.manuscript_tree, p.subprojects[0].id, gid)
        gu.remove(me.manuscript_tree, gid)
        me._flush_current_chapter()
        p.save_project(str(path))
    finally:
        _close(app, me)
    assert _unstamped(path) == settled
    p = _load(path)
    me = _editor(app, p)
    me._flush_current_chapter()
    p.save_project(str(path))
    _close(app, me)
    assert _unstamped(path) == settled


def test_j1s_checklist_still_holds_with_groups(app, tmp_path):
    from PyQt6.QtCore import Qt
    p = _load(_copy(tmp_path, "novel_novellas"))
    fall = p.subprojects[0].id
    g = store.new_group(p, "A")
    store.put(p, fall, g)
    me = _editor(app, p)
    try:
        tree = me.manuscript_tree
        main = " | ".join(a.text() for a in tree.manuscript_menu(None)[0].actions())
        for words in ("Critique main manuscript", "continuity", "Rename…", "Kind",
                      "Order in the series", "Turn main manuscript into a subproject…",
                      gu.MOVE_TO_GROUP, "＋ New subproject…"):
            assert words in main, words
        nov = " | ".join(a.text() for a in tree.manuscript_menu(fall)[0].actions())
        for words in ("Critique this subproject", "Edit description…", "Move main chapters",
                      "Drop subproject", gu.MOVE_TO_GROUP):
            assert words in nov, words
        assert tree.open_chapter(fall, p.subprojects[0].manuscript.chapters[0].id)
        assert p.active_subproject_id == fall
        assert tree.dragEnabled() and tree.acceptDrops()
        assert tree.editTriggers() & tree.EditTrigger.DoubleClicked
        item = tree.manuscript_item(fall)
        assert item is not None and item.flags() & Qt.ItemFlag.ItemIsSelectable
    finally:
        _close(app, me)


def test_an_unsaved_project_greys_the_entries(app):
    from src.models.project import Chapter
    p = WriterProject(name="Loose", manuscript=Manuscript(title="Loose"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="One", content="One.\n")]
    me = _editor(app, p)
    try:
        menu, actions = me.chapters_head.context_menu()
        act = next(a for a in actions if a.text() == gu.NEW_GROUP)
        assert not act.isEnabled() and "Save the project first" in act.toolTip()
        menu, _a = me.manuscript_tree.manuscript_menu(None)
        sub = next(x for x in menu.actions() if x.text() == gu.MOVE_TO_GROUP)
        assert not sub.isEnabled() and "Save the project first" in sub.toolTip()
    finally:
        _close(app, me)
