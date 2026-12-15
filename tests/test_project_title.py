"""J.1 (10 Dec, the writer): "lets organize around projects in the left
sidebar … lets have the main project be a title layer in the sidebar since
sub-projects live underneath. users click the title to get to the main
project elements like the overall timeline, worldbuilding, and characters."

Written before the code. Projects are copies of
tests/fixtures/before_phase_j/ (saved by the code before phase J) or built
in ``tmp_path``; no model runs."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPoint, Qt

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"
sys.path.insert(0, str(ROOT / "scripts"))

from src.models.project import WriterProject  # noqa: E402
from src.ui import manuscript_tree as mt, project_title as pt  # noqa: E402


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
    """The file's bytes but for the stamp every save writes last
    (``updated_at``; earlier pieces' tests leave it out the same way)."""
    import re
    return re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", path.read_bytes())


class _Win:
    """A stand-in main window: Write and the three Story screens, in the
    app's five groups (``screen_groups``), World the real screen."""

    def __init__(self, app, project):
        from PyQt6.QtWidgets import QMainWindow, QTabWidget, QWidget
        from src.ui import screen_groups
        from src.ui.comprehensive_worldbuilding_widget import ComprehensiveWorldBuildingWidget
        from src.ui.manuscript_editor import ManuscriptEditor
        self.mw = mw = QMainWindow()
        mw.tab_widget = QTabWidget()
        mw.manuscript_editor = me = ManuscriptEditor()
        mw.story_planning_widget = QWidget()
        mw.characters_widget = QWidget()
        mw.worldbuilding_widget = ComprehensiveWorldBuildingWidget()
        for attr in ("manuscript_editor", "story_planning_widget", "characters_widget",
                     "worldbuilding_widget"):
            mw.tab_widget.addTab(getattr(mw, attr), attr)
        mw.setCentralWidget(mw.tab_widget)
        screen_groups.install(mw)
        me.set_project(project)
        me.load_manuscript(project.manuscript)
        if project.manuscript.chapters:
            me.open_chapter(project.manuscript.chapters[0].id)
        mw.resize(1440, 900)
        mw.show()
        app.processEvents()
        me.manuscript_tree.rebuild()
        pt.follow_screens(me)
        app.processEvents()
        self.me, self.app = me, app
        self.head = me.chapters_head

    def current(self):
        from src.ui import screen_groups
        return screen_groups.current_screen(self.mw)

    def close(self):
        self.mw.close()
        self.mw.deleteLater()
        self.app.processEvents()


@pytest.fixture
def last(monkeypatch):
    """The last of World and Characters, kept here, not in the settings."""
    seen = {"v": ""}
    monkeypatch.setattr(pt, "last_used", lambda: seen["v"] or "world")
    monkeypatch.setattr(pt, "remember", lambda w: seen.__setitem__("v", w))
    return seen


# ── A project from before ────────────────────────────────────────────────

@pytest.mark.parametrize("name", ["novel_plain", "novel_novellas"])
def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, tmp_path, name):
    path = _copy(tmp_path, name)
    first = _Win(app, _load(path))                # settled as the app settles it on a first
    try:                                          # open (the word counts filled in)
        first.me.project.save_project(str(path))
    finally:
        first.close()
    settled = _unstamped(path)
    files = sorted(x.name for x in path.parent.iterdir())
    win = _Win(app, _load(path))
    try:
        assert isinstance(win.head, pt.ProjectTitle)
        win.me.project.save_project(str(path))
    finally:
        win.close()
    again = _load(path)
    again.save_project(str(path))
    assert _unstamped(path) == settled
    assert sorted(x.name for x in path.parent.iterdir()) == files     # no new file beside it


# ── The card ─────────────────────────────────────────────────────────────

def test_the_card_shows_project_the_name_the_size_and_four_links(app, tmp_path):
    win = _Win(app, _load(_copy(tmp_path, "novel_plain")))
    try:
        h = win.head
        assert h.eyebrow.text() == "Project"
        assert h.eyebrow.font().capitalization() == h.eyebrow.font().Capitalization.AllUppercase
        assert h.name.text() == "Harbour Light"
        assert h.size.text() == "3 chapters · 75 words"
        links = h.links.text()
        for word in ("Characters", "World", "Timeline", "Encyclopedia"):
            assert f">{word}</a>" in links
        assert not h.label.isVisible() and h.label.text() == "Chapters"     # kept, hidden
        assert "what every subproject shares" in h.toolTip()
    finally:
        win.close()


def test_the_size_line_for_several_subprojects_and_a_timed_kind(tmp_path):
    p = _load(_copy(tmp_path, "novel_novellas"))
    words = sum(len(c.content.split()) for _s, ms in p.iter_manuscripts() for c in ms.chapters)
    assert pt.size_line(p) == f"3 subprojects · {words:,} words"
    h = _load(_copy(tmp_path, "hybrid"))
    line = h and pt.size_line(h)
    assert line.startswith("3 subprojects · ") and line.endswith(" min")
    import kind_samples as ks
    podcast = ks.build("podcast", tmp_path / "one")
    podcast.subprojects = []
    podcast._normalize_manuscript_roots()
    one = pt.size_line(podcast)
    assert one.startswith("3 episodes · ") and one.endswith(" min") and "words" not in one


def test_a_true_story_reads_people(tmp_path):
    import kind_samples as ks
    p = ks.build("video_series", tmp_path / "v")        # a true story (kind_samples)
    assert pt.link_words(p)["characters"] == "People"


def test_a_click_goes_to_world_first_then_the_last_used(app, tmp_path, last):
    win = _Win(app, _load(_copy(tmp_path, "novel_plain")))
    try:
        built = (win.mw.characters_widget, win.mw.worldbuilding_widget)
        assert win.head.open_project()
        assert win.current() is win.mw.worldbuilding_widget
        pt.go(win.mw, "characters")
        assert win.current() is win.mw.characters_widget
        from src.ui import screen_groups
        screen_groups.show(win.mw, win.me)
        win.head.open_project()
        assert win.current() is win.mw.characters_widget                  # the last used
        assert (win.mw.characters_widget, win.mw.worldbuilding_widget) == built   # none built
    finally:
        win.close()


def test_enter_on_the_card_does_what_a_click_does(app, tmp_path, last):
    from PyQt6.QtGui import QKeyEvent
    from PyQt6.QtCore import QEvent
    win = _Win(app, _load(_copy(tmp_path, "novel_plain")))
    try:
        win.head.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return,
                                         Qt.KeyboardModifier.NoModifier))
        assert win.current() is win.mw.worldbuilding_widget
        assert win.head.focusPolicy() == Qt.FocusPolicy.TabFocus
        assert win.head.links.focusPolicy() == Qt.FocusPolicy.TabFocus
    finally:
        win.close()


@pytest.mark.parametrize("where,attr", [("timeline", "history_widget"),
                                        ("encyclopedia", "encyclopedia_widget")])
def test_timeline_and_encyclopedia_open_their_section(app, tmp_path, last, where, attr):
    win = _Win(app, _load(_copy(tmp_path, "novel_plain")))
    try:
        world = win.mw.worldbuilding_widget
        win.head._link(where)
        assert win.current() is world
        page = world.stack.currentWidget()
        assert page is getattr(world, attr) or page.isAncestorOf(getattr(world, attr))
    finally:
        win.close()


def test_the_card_is_chosen_on_story_world_and_not_on_write(app, tmp_path, last):
    from src.ui import screen_groups
    win = _Win(app, _load(_copy(tmp_path, "novel_novellas")))
    try:
        assert not win.head.chosen
        assert not win.me.manuscript_tree._title_chosen if hasattr(
            win.me.manuscript_tree, "_title_chosen") else True
        screen_groups.show(win.mw, win.mw.worldbuilding_widget)
        app.processEvents()
        assert win.head.chosen and win.me.manuscript_tree._title_chosen
        assert "border-left: 3px" in win.head.styleSheet()
        screen_groups.show(win.mw, win.me)
        app.processEvents()
        assert not win.head.chosen and not win.me.manuscript_tree._title_chosen
    finally:
        win.close()


def test_the_title_s_right_click_has_new_subproject_and_the_project_checks(app, tmp_path):
    win = _Win(app, _load(_copy(tmp_path, "novel_novellas")))
    try:
        menu, actions = win.head.context_menu()
        texts = [a.text() for a in menu.actions() if not a.isSeparator()]
        assert texts[0] == "＋ New subproject…"
        assert any("continuity" in t for t in texts)
        row_menu, _ = win.me.manuscript_tree.manuscript_menu(None)       # still on the row too
        row = [a.text() for a in row_menu.actions()]
        assert any("continuity" in t for t in row)
    finally:
        win.close()


# ── The rows ─────────────────────────────────────────────────────────────

def _chips(tree):
    return [tree.topLevelItem(i).data(0, pt.CHIP) for i in range(tree.topLevelItemCount())
            if tree.topLevelItem(i).data(0, mt.KIND) == mt.MS]


def test_a_chip_on_each_row_of_the_hybrid_sample_only(app, tmp_path):
    for name, want in (("hybrid", ["Novel", "Podcast", "Video series"]),
                       ("novel_novellas", ["", "", ""]), ("novel_plain", [""])):
        win = _Win(app, _load(_copy(tmp_path, name)))
        try:
            assert _chips(win.me.manuscript_tree) == want, name
        finally:
            win.close()


def test_the_open_subproject_s_row_is_marked(app, tmp_path):
    win = _Win(app, _load(_copy(tmp_path, "novel_novellas")))
    try:
        tree = win.me.manuscript_tree
        tops = [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())
                if tree.topLevelItem(i).data(0, mt.KIND) == mt.MS]
        assert [bool(t.data(0, pt.ACTIVE)) for t in tops] == [True, False, False]
    finally:
        win.close()


def test_the_add_row_does_not_follow_the_open_kind(app, tmp_path):
    win = _Win(app, _load(_copy(tmp_path, "hybrid")))
    try:
        tree = win.me.manuscript_tree
        assert tree.new_novella_item().text(0) == "＋ New subproject…"
        podcast = win.me.project.subprojects[0].id
        tree.open_manuscript(podcast)
        app.processEvents()
        tree.rebuild()
        assert tree.new_novella_item().text(0) == "＋ New subproject…"
    finally:
        win.close()


def test_a_row_paints_its_chip_and_drops_it_when_narrow(app, tmp_path):
    from PyQt6.QtGui import QFont, QImage, QPainter
    from PyQt6.QtWidgets import QStyleOptionViewItem
    f = QFont()
    show, chip_w, name_room = pt.row_layout(f, "Podcast", 220)
    assert show and chip_w > 0 and name_room == 220 - chip_w - 6
    show, chip_w, name_room = pt.row_layout(f, "Podcast", 70)
    assert not show and name_room == 70                       # the chip goes; the name elides
    assert pt.row_layout(f, "", 220)[0] is False
    win = _Win(app, _load(_copy(tmp_path, "hybrid")))
    try:
        tree = win.me.manuscript_tree
        delegate = tree.itemDelegateForColumn(0)
        index = tree.indexFromItem(tree.topLevelItem(1), 0)
        for width in (220, 70):
            img = QImage(width, 30, QImage.Format.Format_ARGB32)
            painter = QPainter(img)
            opt = QStyleOptionViewItem()
            opt.rect = img.rect()
            opt.widget = tree
            try:
                assert pt.paint_row(delegate, painter, opt, index)
            finally:
                painter.end()
    finally:
        win.close()


# ── Narrow ───────────────────────────────────────────────────────────────

@pytest.mark.parametrize("theme_name", ["light", "nocturne"])
def test_the_links_become_project_menu_under_200(app, tmp_path, theme_name, monkeypatch):
    from src.ui import theme
    monkeypatch.setattr(theme, "is_nocturne", lambda: theme_name == "nocturne")
    from src.ui.manuscript_editor import ManuscriptEditor
    p = _load(_copy(tmp_path, "novel_plain"))
    me = ManuscriptEditor()
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    head = me.chapters_head
    try:
        for width, links in ((240, True), (200, True), (180, False)):
            head.resize(width, 140)
            head._fit()
            assert head.links.isVisibleTo(head) is links, width
            assert head.menu_button.isVisibleTo(head) is (not links), width
        assert head.menu_button.text() == "Project ▾"
        assert [a.text() for a in head.link_menu().actions()] == [
            "Characters", "World", "Timeline", "Encyclopedia"]
        tree = me.manuscript_tree
        tree.resize(140, 300)
        pt.fit_tree(tree)
        assert tree.isColumnHidden(1)
        tree.resize(220, 300)
        pt.fit_tree(tree)
        assert not tree.isColumnHidden(1)
    finally:
        me.deleteLater()
        app.processEvents()


# ── Nothing lost (the capability checklist) ──────────────────────────────

def test_every_row_and_chapter_entry_is_still_there(app, tmp_path):
    win = _Win(app, _load(_copy(tmp_path, "novel_novellas")))
    try:
        tree = win.me.manuscript_tree
        main_menu, _ = tree.manuscript_menu(None)
        main = " | ".join(a.text() for a in main_menu.actions())
        for words in ("Critique main manuscript", "continuity", "Rename…", "Kind",
                      "Order in the series", "Turn main manuscript into a subproject…",
                      "＋ New subproject…"):
            assert words in main, words
        fall = win.me.project.subprojects[0].id
        nov_menu, _ = tree.manuscript_menu(fall)
        nov = " | ".join(a.text() for a in nov_menu.actions())
        for words in ("Critique this subproject", "Edit description…", "Move main chapters",
                      "Drop subproject"):
            assert words in nov, words
        assert not win.me.subproject_tabs.isVisible() and not win.me.chapter_list.isVisible()
        assert win.me.subproject_tabs is not None and win.me.chapter_list is not None
        assert tree.open_chapter(fall, win.me.project.subprojects[0].manuscript.chapters[0].id)
        assert win.me.project.active_subproject_id == fall
        assert tree.dragEnabled() and tree.acceptDrops()
        assert tree.editTriggers() & tree.EditTrigger.DoubleClicked
    finally:
        win.close()
