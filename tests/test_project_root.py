"""The project at the top of the list (E.13). The project is the only root,
its screens and its subprojects are under it, and an empty first manuscript
has no row of its own. Invented projects only, one shaped like the writer's:
an empty first manuscript with the project's own name, a novella and a video
series."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from test_layout_capabilities import app, lc, main_window  # noqa: E402,F401

from src.data import subproject_store as store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, ManuscriptDraft, WriterProject  # noqa: E402
from src.ui import manuscript_kind_ui as mku, manuscript_tree as mt, project_root as pr  # noqa: E402
from src.ui import project_title as pt, screen_groups as sg, screen_rows as sr  # noqa: E402
from src.ui import subproject_groups_ui as gu, subproject_words as sw  # noqa: E402

NAME = "Harrow County"
SUB = ["plot", "revise", "publish", "studio"]


def _project(tmp_path):
    p = WriterProject(name=NAME, manuscript=Manuscript(title=NAME))
    novella, series = p.create_subproject("The Mill Road"), p.create_subproject("The Mill Films")
    for sp, n in ((novella, 3), (series, 2)):
        sp.manuscript.chapters = [Chapter(id=f"{sp.name[-5:]}{i}", number=i, title=f"Part {i}",
                                          content="The storm broke at dusk.") for i in range(1, n + 1)]
    p._normalize_manuscript_roots()
    path = str(tmp_path / f"{NAME}.writerproj")
    p.save_project(path)
    pk.set_manuscript_kind(p, series.id, "video_series")
    p.save_project(path)
    return p


def _settle(app, n=5):  # noqa: F811
    for _ in range(n):
        app.processEvents()


@pytest.fixture
def win(main_window, tmp_path, app):  # noqa: F811
    from src.ui import background
    main_window.current_project = _project(tmp_path)
    main_window._load_project_into_ui()
    background.wait_all(10000)                     # its summary is made
    _settle(app)
    return main_window


def _tree(win):
    return win.manuscript_editor.manuscript_tree


def _under(item):
    """[(kind, the screen's key or the row's words)] of what is under a row."""
    out = []
    for i in range(item.childCount()):
        c = item.child(i)
        kind = c.data(0, mt.KIND)
        out.append((kind, c.data(0, mt.SCOPE) if kind == "screen" else c.text(0)))
    return out


PROJECTS = [("screen", k) for k in ("characters", "world", "prose_profile", "visuals")]


def _entries(menu):
    return [a.text() for a in menu.actions() if not a.isSeparator()]


# ── The project is the top ─────────────────────────────────────────────

def test_the_project_is_the_only_root_and_all_the_rest_is_under_it(app, win):  # noqa: F811
    tree, p = _tree(win), win.current_project
    novella, series = p.subprojects
    assert tree.topLevelItemCount() == 1
    root = tree.topLevelItem(0)
    assert root.data(0, mt.KIND) == pr.PROJECT and root.text(0) == NAME
    assert not win.manuscript_editor.chapters_head.name.isVisible()      # on screen once
    win.manuscript_editor.switch_subproject(novella.id)
    _settle(app)
    assert _under(tree.home()) == PROJECTS + [(mt.MS, "📘 The Mill Road"), (mt.MS, "📘 The Mill Films"),
                                              (mt.NEW, sw.NEW)]
    assert _under(tree.rows()[1]) == [("screen", "timeline"), ("screen", "encyclopedia"),
                                           ("screen", "changes")]                # PC.8: World ▸ Changes
    assert _under(tree.manuscript_item(novella.id))[:6] == [("screen", k) for k in SUB] + [
        ("screen", "prose_profile_sub"), (mt.CH, "1. Part 1")]                # PC.3: last of its rows
    g = store.new_group(p, "Mill")
    store.put(p, series.id, g)
    tree.rebuild()
    assert tree.topLevelItemCount() == 1
    assert _under(tree.home()) == PROJECTS + [(mt.MS, "📘 The Mill Road"), (gu.GROUP, "Mill"),
                                              (mt.MS, "📘 The Mill Films"), (mt.NEW, sw.NEW)]


def test_the_root_is_never_folded_and_a_click_goes_to_the_projects_screen(app, win, monkeypatch):  # noqa: F811
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    monkeypatch.setattr(pt, "last_used", lambda: "characters")
    tree = _tree(win)
    root = tree.home()
    tree.setCurrentItem(root)
    QTest.keyClick(tree, Qt.Key.Key_Left)
    _settle(app)
    assert root.isExpanded()
    sg.show(win, win.manuscript_editor)
    tree.activate(tree.home())
    _settle(app)
    assert sg.current_screen(win) is win.characters_widget
    assert win.current_project.active_subproject_id is None              # nothing switched
    tree.itemDoubleClicked.emit(tree.home(), 0)
    assert sg.current_screen(win) is win.characters_widget


def test_worlds_two_rows_stay_folded_until_opened(win):
    tree = _tree(win)
    tree.rows()[1].setExpanded(False)
    tree.rebuild()
    assert not tree.rows()[1].isExpanded()
    tree.rows()[1].setExpanded(True)
    tree.rebuild()
    assert tree.rows()[1].isExpanded()


# ── An empty first manuscript has no row ───────────────────────────────

def test_the_empty_first_manuscript_open_is_the_projects_row_and_write_a_row(app, win):  # noqa: F811
    tree = _tree(win)
    assert tree.manuscript_item(None) is None and tree.home().data(0, pt.ACTIVE)
    assert _under(tree.home())[:9] == PROJECTS + [("screen", k) for k in ["write"] + SUB]
    for key, attr in (("plot", "story_planning_widget"), ("write", "manuscript_editor")):
        row = next(r for r in tree.rows() if r.data(0, mt.SCOPE) == key)
        tree.activate(row)
        _settle(app)
        assert sg.current_screen(win) is getattr(win, attr)
        assert win.screen_rows.front == key and not tree.selectedItems()  # one row drawn as chosen
        assert tree.currentItem().data(0, mt.KIND) == pr.PROJECT
    assert "3 subprojects" not in win.manuscript_editor.chapters_head.size.text()
    assert win.manuscript_editor.chapters_head.size.text().startswith("2 subprojects · ")
    win.manuscript_editor.switch_subproject(win.current_project.subprojects[0].id)
    _settle(app)
    assert not tree.home().data(0, pt.ACTIVE)
    assert _under(tree.home())[4][0] == mt.MS


def test_it_has_a_row_again_with_its_first_part(app, win, monkeypatch):  # noqa: F811
    from PyQt6.QtWidgets import QInputDialog
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("The Ford", True)))
    tree = _tree(win)
    win.manuscript_editor._add_chapter()
    _settle(app)
    home = tree.manuscript_item(None)
    assert home is not None and (mt.CH, "1. The Ford") in _under(home)
    assert not tree.home().data(0, pt.ACTIVE)
    assert [k for k, _t in _under(tree.home())].count("screen") == 4
    assert win.manuscript_editor.chapters_head.size.text().startswith("3 subprojects · ")


def test_a_part_moved_into_it_by_a_drop_on_the_projects_row(app, win):  # noqa: F811
    from PyQt6.QtWidgets import QAbstractItemView
    P = QAbstractItemView.DropIndicatorPosition
    tree, p = _tree(win), win.current_project
    root, novella = tree.home(), p.subprojects[0]
    assert tree.drop_target(root, P.OnItem) == ("into", None, None)
    assert tree.drop_target(root, P.BelowItem) is None
    for row in (r for r in tree.rows() if r.data(0, mt.KIND) == "screen"):
        assert all(tree.drop_target(row, at) is None for at in (P.AboveItem, P.OnItem, P.BelowItem))
    assert tree.drop_target(tree.manuscript_item(novella.id), P.AboveItem) is None
    tree.handle_drop([(novella.id, novella.manuscript.chapters[0].id)], "into", None, None)
    _settle(app)
    assert len(p.get_main_manuscript().chapters) == 1 and len(novella.manuscript.chapters) == 2
    assert tree.manuscript_item(None) is not None
    assert tree.drop_target(tree.home(), P.OnItem) is None               # it has its own row now
    assert tree.drop_target(tree.manuscript_item(novella.id), P.AboveItem) == ("into", None, None)


@pytest.mark.parametrize("holds", ["a part", "a draft", "nothing else in the project"])
def test_anything_written_in_it_keeps_its_row(tmp_path, holds):
    p = _project(tmp_path)
    assert pr.stands_for_first(p)
    if holds == "a part":
        p.get_main_manuscript().chapters.append(Chapter(id="m", number=1, title="", content=""))
    elif holds == "a draft":
        p.drafts.append(ManuscriptDraft(id="d", draft_number=1, name="Old", chapters=[]))
    else:
        p.subprojects = []
    assert not pr.stands_for_first(p)


def test_every_entry_of_its_old_menu_is_on_the_projects(app, win):  # noqa: F811
    tree, me, p = _tree(win), win.manuscript_editor, win.current_project
    old, old_runs = tree.manuscript_menu(None)
    seen = []
    from PyQt6.QtWidgets import QMenu
    real, QMenu.exec = QMenu.exec, lambda self, *a: seen.append(self)
    try:
        tree.customContextMenuRequested.emit(tree.visualItemRect(tree.home()).center())
    finally:
        QMenu.exec = real
    menu, = seen
    assert "New group…" in _entries(menu) and sw.NEW in _entries(menu)
    menu, actions = me.chapters_head.context_menu()
    sub = next(a.menu() for a in menu.actions() if a.text() == sw.FIRST_EMPTY)
    assert _entries(sub) == [sw.FIRST_OPEN] + _entries(old)
    assert [a.text() for a in sub.actions() if a in actions] == \
        [sw.FIRST_OPEN] + [a.text() for a in old.actions() if a in old_runs]
    # its plot is the shared one: reached from any subproject, by way of Open it
    me.switch_subproject(p.subprojects[1].id)
    sg.show(win, win.story_planning_widget)
    menu, actions = me.chapters_head.context_menu()
    sub = next(a.menu() for a in menu.actions() if a.text() == sw.FIRST_EMPTY)
    actions[sub.actions()[0]]()
    _settle(app)
    assert p.active_subproject_id is None and sg.current_screen(win) is win.story_planning_widget
    pr.open_first(tree)                                                   # open already: Write
    assert sg.current_screen(win) is win.manuscript_editor


def test_a_first_manuscript_with_a_part_adds_nothing_to_the_projects_menu(win):
    p = win.current_project
    p.get_main_manuscript().chapters.append(Chapter(id="m", number=1, title="One", content=""))
    menu, _a = win.manuscript_editor.chapters_head.context_menu()
    assert sw.FIRST_EMPTY not in _entries(menu)


def test_a_drop_above_a_subproject_lands_in_the_one_above_it_or_nowhere(app, win):  # noqa: F811
    from PyQt6.QtWidgets import QAbstractItemView
    above = QAbstractItemView.DropIndicatorPosition.AboveItem
    tree, p = _tree(win), win.current_project
    novella, series = p.subprojects
    assert tree.drop_target(tree.manuscript_item(series.id), above) == ("into", novella.id, None)
    store.put(p, series.id, store.new_group(p, "Mill"))
    tree.rebuild()
    assert tree.drop_target(tree.manuscript_item(series.id), above) is None       # under a heading


# ── Novella is back ────────────────────────────────────────────────────

def test_a_novella_says_so_and_nothing_stored_changes(tmp_path, win):
    tree, p = _tree(win), win.current_project
    novella, series = p.subprojects
    path = Path(p.project_path)
    kept = {f.name: f.read_bytes() for f in path.parent.iterdir() if f.is_file()}
    assert tree.manuscript_item(novella.id).data(0, pt.CHIP) == "Novella"
    assert tree.manuscript_item(series.id).data(0, pt.CHIP) == "Video series"
    tree.rebuild()
    assert {n: (path.parent / n).read_bytes() for n in kept} == kept
    assert novella.kind == "novella" and pk.kind_of(p, novella.id) == pk.NOVEL
    novella.kind = "novel"                                                # one that says it is not
    assert pt.chip_text(p, novella.id) == "Novel" and pt.chip_text(p, None) == "Novel"


def test_kind_menu_says_novella_for_a_novella_and_stores_what_it_did(win):
    tree, p = _tree(win), win.current_project
    novella, series = p.subprojects

    def kinds(scope):
        menu, _ = tree.manuscript_menu(scope)
        kind = next(a.menu() for a in menu.actions() if a.text() == "Kind")
        return {a.text(): a.data() for a in kind.actions() if not a.isSeparator()}
    assert kinds(novella.id)["Novella"] == pk.NOVEL and "Novel" not in kinds(novella.id)
    assert "Same as the project (Novel)" in kinds(novella.id)              # the project is a Novel
    assert kinds(None)["Novel"] == pk.NOVEL and "Novella" not in kinds(None)
    mku.choose(tree, novella.id, pk.NOVEL)                                # stored as before: the project's
    assert pk.own_kind(p, novella.id) is None and novella.kind == "novella"
    assert pk.kind_of(p, novella.id) == pk.NOVEL


# ── A long name: two lines, and its end always read ────────────────────

LONG = ("Riverbend: The Harlan Incident", "Riverbend: The Harlan Videos")


@pytest.mark.parametrize("room", range(70, 420, 10))
def test_two_names_that_differ_in_the_last_word_never_look_the_same(app, room):  # noqa: F811
    from PyQt6.QtGui import QFont, QFontMetrics
    from src.ui import long_names
    font = QFont()
    font.setBold(True)
    drawn = []
    for name, chip in zip(LONG, ("Novella", "Video series")):
        said, show = long_names.lines(font, "📘 " + name, chip, room)
        drawn.append(" ".join(said).strip())
        assert len(said) <= 2
        left = pt.row_layout(font, chip, room)[2] if show else room
        assert QFontMetrics(font).horizontalAdvance(said[-1]) <= left      # never under the chip
        assert all(QFontMetrics(font).horizontalAdvance(w) <= room for w in said)
        if room >= 100:
            assert drawn[-1].endswith(name.split()[-1])                    # the last word whole
    assert drawn[0] != drawn[1]


def test_a_short_name_is_one_line_and_a_long_one_is_measured_again_with_the_width(app, win):  # noqa: F811
    tree, p = _tree(win), win.current_project
    novella, series = p.subprojects
    novella.name, series.name = "Mill", "Films"
    tree.window().show()
    tree.rebuild()
    _settle(app)
    height = lambda sp: tree.visualItemRect(tree.manuscript_item(sp.id)).height()  # noqa: E731
    one = height(novella)
    assert height(series) == one
    novella.name, series.name = LONG
    tree.setFixedWidth(250)
    tree.rebuild()
    _settle(app)
    assert height(novella) > one and height(series) == height(novella)
    item = tree.manuscript_item(series.id)
    assert item.text(0).endswith(LONG[1]) and LONG[1] in item.toolTip(0)
    assert tree.itemAt(tree.visualItemRect(item).center()) is item        # a click or a drop, anywhere on it
    tree.setFixedWidth(700)
    _settle(app)
    assert height(novella) == one                                         # room for it: one line again


def test_new_subproject_offers_novella_first(app, tmp_path):  # noqa: F811
    p = _project(tmp_path)
    box = mku.NameAndKind(None, sw.NEW_TITLE, "", p.next_subproject_name(), p)
    combo = box.kind_combo
    assert [combo.itemText(i) for i in range(combo.count())][:2] == ["Novella", "Video series"]
    assert combo.currentIndex() == 0 and box.kind() == pk.NOVEL
    box.deleteLater()


def test_the_list_drawn_the_new_way_saves_the_same_bytes(app, win):  # noqa: F811
    """Opened, every row clicked, saved: what a save with no click writes."""
    from test_screen_rows import _unstamped
    p, tree = win.current_project, _tree(win)
    path = Path(p.project_path)
    win.manuscript_editor._flush_current_chapter()
    p.save_project(str(path))
    kept = _unstamped(path)
    for i in range(len(tree.rows())):
        row = tree.rows()[i]
        if row.data(0, mt.KIND) in ("screen", pr.PROJECT):
            tree.activate(row)
            _settle(app)
    win.screen_rows.set_open(False)
    win.screen_rows.set_open(True)
    win.manuscript_editor._flush_current_chapter()
    p.save_project(str(path))
    assert _unstamped(path) == kept
    assert p.active_subproject_id is None and p.get_main_manuscript().title == NAME


# ── A video series with nothing written opens on the Studio (step 6) ───

def _front(win):
    return sg.current_screen(win)


def _written(win, text):
    """The video series' parts hold ``text``."""
    sp = win.current_project.subprojects[1]
    for c in sp.manuscript.chapters:
        c.content, c.word_count = text, len(text.split())
    return sp


def _click(app, win, scope, monkeypatch, double=False):  # noqa: F811
    tree = _tree(win)
    if not double:                                 # its own click, not the second half of one
        kept = getattr(win, "_studio_first", None)
        if kept:
            win._studio_first = (kept[0], 0.0)
    tree.activate(tree.manuscript_item(scope))
    _settle(app)


def test_an_empty_series_opens_on_the_studio_and_a_second_click_is_write(app, win, monkeypatch):  # noqa: F811
    sp = _written(win, "")
    sp.manuscript.chapters[0].planning.outline = "A plan is not writing."
    _tree(win).rebuild()
    assert "Studio" in _tree(win).manuscript_item(sp.id).toolTip(0)
    assert "again for Write" in _tree(win).manuscript_item(sp.id).toolTip(0)
    _click(app, win, sp.id, monkeypatch)
    assert _front(win) is win.video_studio_widget
    assert win.current_project.active_subproject_id == sp.id
    _click(app, win, sp.id, monkeypatch, double=True)     # a double click is one choice
    assert _front(win) is win.video_studio_widget
    _click(app, win, sp.id, monkeypatch)
    assert _front(win) is win.manuscript_editor
    _click(app, win, sp.id, monkeypatch)                  # and it stays on Write
    assert _front(win) is win.manuscript_editor


def test_a_series_with_no_part_at_all_reaches_write_by_its_row(app, win, monkeypatch):  # noqa: F811
    sp = _written(win, "")
    sp.manuscript.chapters = []
    _tree(win).rebuild()
    _click(app, win, sp.id, monkeypatch)
    assert _front(win) is win.video_studio_widget
    _click(app, win, sp.id, monkeypatch)
    assert _front(win) is win.manuscript_editor


def test_a_part_of_it_clicked_or_added_is_write(app, win, monkeypatch):  # noqa: F811
    from PyQt6.QtWidgets import QInputDialog
    sp, tree = _written(win, ""), _tree(win)
    tree.activate(tree.chapter_item(sp.id, sp.manuscript.chapters[1].id)
                  or _part(tree, sp.id, 1))
    _settle(app)
    assert _front(win) is win.manuscript_editor
    _click(app, win, win.current_project.subprojects[0].id, monkeypatch)
    _click(app, win, sp.id, monkeypatch)
    assert _front(win) is win.video_studio_widget
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("Episode", True))
    win.manuscript_editor._add_chapter()
    _settle(app)
    assert _front(win) is win.manuscript_editor


def _part(tree, scope, n):
    top = tree.manuscript_item(scope)
    parts = [top.child(i) for i in range(top.childCount()) if top.child(i).data(0, mt.KIND) == mt.CH]
    return parts[n]


def test_leaving_an_empty_series_puts_back_the_screen_that_was_there(app, win, monkeypatch):  # noqa: F811
    sp, novella = _written(win, ""), win.current_project.subprojects[0]
    sg.show(win, win.story_planning_widget)
    _click(app, win, sp.id, monkeypatch)
    assert _front(win) is win.video_studio_widget
    _click(app, win, novella.id, monkeypatch)
    assert _front(win) is win.story_planning_widget
    sg.show(win, win.video_studio_widget)                 # the writer's own choice is kept
    _click(app, win, sp.id, monkeypatch)
    _click(app, win, novella.id, monkeypatch)
    assert _front(win) is win.video_studio_widget


@pytest.mark.parametrize("why", ["text", "novel", "unread", "draft"])
def test_with_writing_another_kind_or_a_text_not_read_nothing_moves(app, win, monkeypatch, why):  # noqa: F811
    from src.ui import studio_first
    project = win.current_project
    sp = _written(win, "The storm broke." if why == "text" else "")
    scope = sp.id
    if why == "novel":
        pk.set_manuscript_kind(project, sp.id, "novel")
    if why == "unread":                                   # its file is not where it was
        c = sp.manuscript.chapters[0]
        folder = Path(project.project_path).parent
        c.load_content_from_file(folder)
        for r in c.revisions:
            (folder / r.file_path).unlink()
        c.content, c.word_count = "", 0
        assert c.revisions
    if why == "draft":
        project.drafts.append(ManuscriptDraft(id="d1", name="Draft 2", subproject_id=sp.id,
                                              chapters=[Chapter(id="x", number=1, title="P",
                                                                content="The storm.")]))
    assert not studio_first.wanted(project, scope)
    sg.show(win, win.manuscript_editor)
    _click(app, win, scope, monkeypatch)
    assert project.active_subproject_id == scope and _front(win) is win.manuscript_editor


def test_a_project_opens_on_the_studio_when_its_open_series_is_empty(app, win, tmp_path, monkeypatch):  # noqa: F811
    from src.ui import background
    def opened(name, content, kind):
        p = WriterProject(name=name, manuscript=Manuscript(title=name))
        p.manuscript.chapters = [Chapter(id=f"{name}1", number=1, title="One", content=content)]
        folder = tmp_path / name
        folder.mkdir()
        path = str(folder / f"{name}.writerproj")
        p.save_project(path)
        if kind:
            pk.set_kind(p, kind)
            p.save_project(path)
        win.current_project = WriterProject.load_project(path)
        before = sorted((f, (f.read_bytes() if f.is_file() else b"")) for f in folder.rglob("*"))
        sg.show(win, win.manuscript_editor)
        win._load_project_into_ui()
        background.wait_all(10000)
        _settle(app)
        assert sorted((f, (f.read_bytes() if f.is_file() else b""))
                      for f in folder.rglob("*")) == before       # looking makes no file
        return p

    opened("Ferry", "", "video_series")
    assert _front(win) is win.video_studio_widget
    tree = _tree(win)
    sg.show(win, win.characters_widget)                    # the project's own row, too
    tree.activate(tree.home())
    assert _front(win) is win.video_studio_widget
    win._studio_first = (None, 0.0)
    tree.activate(tree.manuscript_item(None))
    assert _front(win) is win.manuscript_editor
    opened("Quarry", "The storm broke at dusk.", "video_series")
    assert _front(win) is win.manuscript_editor
    opened("Orchard", "", "")
    assert _front(win) is win.manuscript_editor


def test_the_studios_data_is_as_it_was(app, win, monkeypatch):  # noqa: F811
    sp = _written(win, "")
    project = win.current_project
    for _ in range(2):                                    # the first saves are made
        _click(app, win, project.subprojects[0].id, monkeypatch)
        _click(app, win, sp.id, monkeypatch)
    once = project.model_dump_json(exclude={"updated_at"})
    _click(app, win, project.subprojects[0].id, monkeypatch)
    _click(app, win, sp.id, monkeypatch)
    assert project.model_dump_json(exclude={"updated_at"}) == once
