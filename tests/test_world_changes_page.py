"""PC.8: World ▸ Changes (points_of_change.md, *What the writer sees*). The
page and its box on their own; the row under World is proved in
``test_screen_rows.py::test_timeline_and_encyclopedia_are_worlds_sections``.
PC.9's As of ▾ is proved at the end."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import change_points as cp  # noqa: E402
from src.data import change_store as store  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import world_changes as wc  # noqa: E402
from src.models.project import PlotEvent, WriterProject  # noqa: E402
from src.models.worldbuilding_objects import Place, PlaceType  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    store._reset_for_tests()
    yield
    safe_store._reset_for_tests()
    store._reset_for_tests()


def _copy(tmp_path, name="novel_novellas"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _unstamped(path):
    return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())


def _story(p, mark=True):
    fp = p.story_planning.freytag_pyramid
    fp.events = [PlotEvent(id="p1", title="The flood", act=1, stage="exposition"),
                 PlotEvent(id="p2", title="The fire", act=2, stage="rising_action")]
    p.worldbuilding.places = [
        Place(id="bridge", name="The bridge", place_type=PlaceType.NATURAL_LANDMARK,
              description="Stone, three arches.")]
    if mark:
        for e in ("p1", "p2"):
            assert cp.mark(p, cp.plot_id(None, e))


def _page(app, p):
    from src.ui.world_changes_page import WorldChangesPage
    page = WorldChangesPage()
    page.set_project(p)
    return page


def _box(p, point="plot:main:p2"):
    from src.ui.world_changes_page import RecordBox
    box = RecordBox(p, point, "places", "bridge")
    return box


# ── What is stored (run while the round is building) ───────────────────

def test_record_keeps_the_writers_words_as_typed(app, tmp_path):
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    _story(p)
    p.save_project(str(path))
    box = _box(p)
    words = "The bridge falls — “all three arches”, at dawn.\nIn the river."
    box.note.setPlainText(words)
    kind, ed = box.editors["description"]
    ed.setText("  Rubble in the river.  ")
    kind, pt = box.editors["place_type"]
    pt.setCurrentIndex(pt.findData("ruins"))
    box.accept_it()
    assert box.saved
    stored = json.loads(store.path(p).read_text())["world"]["plot:main:p2"]
    assert stored[0]["note"] == words
    assert stored[0]["fields"] == {"description": "Rubble in the river.", "place_type": "ruins"}
    assert p.worldbuilding.places[0].description == "Stone, three arches."   # never the base
    box.deleteLater()


def test_cancel_writes_nothing(app, tmp_path):
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    _story(p, mark=False)
    before = _unstamped(path)
    page = _page(app, p)
    assert not store.path(p).exists()
    from src.ui.world_changes_page import RecordBox
    box = RecordBox(p, "", "places", "bridge")
    box.note.setPlainText("Not kept.")
    box.reject()
    assert not box.saved and not store.path(p).exists()
    assert _unstamped(path) == before
    box.deleteLater()
    page.deleteLater()


def test_a_project_from_before_shows_the_empty_page_and_writes_nothing(app, tmp_path):
    path = _copy(tmp_path)
    before = path.read_bytes()
    p = WriterProject.load_project(str(path))
    page = _page(app, p)
    page.fill()
    assert not page.empty.isHidden() and page.body.isHidden()
    assert not page.record_btn.isEnabled()
    assert not store.path(p).exists()
    assert path.read_bytes() == before
    page.deleteLater()


def test_remove_asks_first_and_takes_only_that_change(app, tmp_path, monkeypatch):
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    _story(p)
    p.save_project(str(path))
    assert wc.record(p, "plot:main:p2", "places", "bridge", note="Gone.", gone=True)
    assert wc.record(p, "plot:main:p1", "places", "bridge", note="Flooded.")
    page = _page(app, p)
    assert page.choose("plot:main:p2")
    from src.ui import ui_kit
    monkeypatch.setattr(ui_kit, "confirm_delete", lambda *a, **k: False)
    assert not page.remove("places", "bridge")
    assert wc.change_of(p, "plot:main:p2", "places", "bridge") is not None
    monkeypatch.setattr(ui_kit, "confirm_delete", lambda *a, **k: True)
    assert page.remove("places", "bridge")
    assert wc.change_of(p, "plot:main:p2", "places", "bridge") is None
    assert wc.change_of(p, "plot:main:p1", "places", "bridge")["note"] == "Flooded."
    page.deleteLater()


# ── What is seen (due in the test round) ───────────────────────────────

def test_the_cards_say_what_changed_and_what_it_was(app, tmp_path):
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    _story(p)
    assert wc.record(p, "plot:main:p1", "places", "bridge", fields={"description": "Cracked."})
    assert wc.record(p, "plot:main:p2", "places", "bridge", fields={"description": "Rubble."},
                     gone=True)
    from src.ui import change_words as cw
    from src.ui.world_changes_page import field_lines
    entry = wc.change_of(p, "plot:main:p2", "places", "bridge")
    lines = field_lines(p, "plot:main:p2", dict(entry, section="places", id="bridge"))
    assert lines[0].endswith(cw.WAS.format(value="Rubble.", before="Cracked."))
    assert lines[-1] == cw.GONE_FROM_HERE
    page = _page(app, p)
    assert page.choose("plot:main:p2")
    page.draw_cards()
    assert [c.objectName() for c in page.cards] == ["worldChangeCard"]
    assert [a.text() for a in page.card_menu(page.cards[0]).actions()] == \
        [cw.CHANGE, cw.REMOVE, cw.SHOW_ELEMENT]
    page.choose(cp.START)
    page.draw_cards()
    assert len(page.cards) == 1 and page.cards[0].objectName() != "worldChangeCard"
    page.deleteLater()


def test_the_page_folds_to_one_column_when_narrow(app, tmp_path):
    from PyQt6.QtWidgets import QBoxLayout
    p = WriterProject.load_project(str(_copy(tmp_path)))
    _story(p)
    page = _page(app, p)
    page.resize(1000, 500)
    page.show()
    app.processEvents()
    assert page.row.direction() == QBoxLayout.Direction.LeftToRight
    page.resize(500, 500)
    app.processEvents()
    assert page.row.direction() == QBoxLayout.Direction.TopToBottom
    page.close()
    page.deleteLater()


def test_the_box_fits_the_screen_and_shows_the_value_as_of_the_point(app, tmp_path):
    p = WriterProject.load_project(str(_copy(tmp_path)))
    _story(p)
    assert wc.record(p, "plot:main:p1", "places", "bridge", fields={"description": "Cracked."})
    box = _box(p)
    from src.ui import change_words as cw
    assert box.editors["description"][1].placeholderText() == cw.BOX_NOW.format(value="Cracked.")
    screen = box.screen().availableGeometry()
    assert box.height() <= screen.height() and box.width() <= screen.width()
    box.deleteLater()


def test_empty_the_two_links_go_to_the_two_timelines(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QTabWidget, QWidget
    from src.ui import project_title, screen_groups
    from src.ui import world_changes_page as wcp
    went = []
    monkeypatch.setattr(project_title, "go", lambda mw, where: went.append(where) or True)
    monkeypatch.setattr(screen_groups, "show", lambda mw, w: went.append(w.objectName()))

    class Host(QWidget):
        current_project = None
    host = Host()
    sp = QWidget(host)
    sp.setObjectName("plot screen")
    tabs = QTabWidget(sp)
    tabs.addTab(QWidget(), "Overview")
    timeline = QWidget()
    tabs.addTab(timeline, "Timeline")
    sp.plot_manager = type("PM", (), {"event_timeline": timeline})()
    host.story_planning_widget = sp
    host.current_project = WriterProject.load_project(str(_copy(tmp_path)))
    page = wcp.WorldChangesPage(host)
    assert page.go("world") and page.go("plot")
    assert went == ["timeline", "plot screen"]
    assert tabs.currentWidget() is timeline
    host.deleteLater()


def test_the_pages_words_name_no_kind():
    from src.ui import change_words as cw
    said = " ".join(str(getattr(cw, n)) for n in (
        "CHANGES_ROW", "OVER_THE_STORY", "CHANGES_TIP", "RECORD", "RECORD_TIP", "EMPTY",
        "GO_PLOT", "GO_WORLD", "AT_START", "NOTHING_HERE", "BOX_FIELDS", "BOX_PICK_POINT"))
    for word in ("chapter", "novella", "manuscript", "book"):
        assert word not in said.lower()


# ── PC.9: As of ▾ on an element's detail ───────────────────────────────

def _detail(app, p):
    """World's Places section with its detail, in a stand-in window that
    holds the project; the bridge chosen."""
    from PyQt6.QtWidgets import QWidget
    from src.ui import world_page
    from src.ui.worldbuilding.place_builder import PlaceBuilderWidget

    class Host(QWidget):
        pass
    host = Host()
    host.current_project = p
    builder = PlaceBuilderWidget()
    builder.setParent(host)
    builder.load_places(p.worldbuilding.places)
    detail = world_page.dress_builder(builder, lambda: [])
    lst = builder.list_widget
    for i in range(lst.count()):
        if lst.item(i).data(256) == "bridge":
            lst.setCurrentRow(i)
    return host, builder, detail


def _three(p):
    _story(p)
    p.story_planning.freytag_pyramid.events.append(
        PlotEvent(id="p3", title="The return", act=3, stage="resolution"))
    assert cp.mark(p, cp.plot_id(None, "p3"))
    assert wc.record(p, "plot:main:p1", "places", "bridge", fields={"description": "Cracked."})
    assert wc.record(p, "plot:main:p2", "places", "bridge", gone=True)


def test_choosing_every_point_leaves_the_world_and_the_changes_the_same(app, tmp_path):
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    _three(p)
    p.save_project(str(path))
    world = json.dumps(p.worldbuilding.model_dump(mode="json"), sort_keys=True)
    changes = store.path(p).read_bytes()
    host, builder, detail = _detail(app, p)
    asof = detail.as_of
    assert asof.row.isVisibleTo(detail) and len(asof.chooser.points()) == 4
    for pid in asof.chooser.points() + [cp.START]:
        asof.chooser.set_point(pid)
    assert json.dumps(p.worldbuilding.model_dump(mode="json"), sort_keys=True) == world
    p.save_project(str(path))
    assert store.path(p).read_bytes() == changes
    host.deleteLater()


def test_an_edit_after_as_of_changes_the_start_only(app, tmp_path):
    from PyQt6.QtWidgets import QDialog, QLabel, QVBoxLayout
    from src.ui import kind_words
    path = _copy(tmp_path)
    p = WriterProject.load_project(str(path))
    _three(p)
    p.save_project(str(path))
    changes = store.path(p).read_bytes()
    host, builder, detail = _detail(app, p)
    detail.as_of.chooser.set_point("plot:main:p1")
    assert detail.as_of.on_point()
    seen = []

    def edit():                                   # the builder's own box, as it opens it
        box = QDialog(builder)
        QVBoxLayout(box).addWidget(QLabel("Name"))
        box.show()
        app.processEvents()
        seen.append([w.objectName() for w in kind_words.kids(box, QLabel)])
        p.worldbuilding.places[0].description = "Five arches, newly built."
        box.close()
        box.deleteLater()
    detail.edit = edit
    detail.edit()
    assert "asOfEditNote" in seen[0]
    assert p.worldbuilding.places[0].description == "Five arches, newly built."
    assert store.path(p).read_bytes() == changes
    host.deleteLater()


def test_the_detail_at_three_points(app, tmp_path):
    from src.ui import change_words as cw
    p = WriterProject.load_project(str(_copy(tmp_path)))
    _three(p)
    host, builder, detail = _detail(app, p)
    asof = detail.as_of
    assert asof.row.isVisibleTo(detail) and asof.chooser.point() == cp.START
    assert detail.desc.text() == "Stone, three arches."
    asof.chooser.set_point("plot:main:p1")
    assert detail.desc.text() == "Cracked."
    assert "Changed at The flood" in asof.lines.text()
    asof.chooser.set_point("plot:main:p2")
    assert asof.status.text() == cw.GONE and asof.status.isVisibleTo(detail)
    assert asof.lines.text().count("<a ") == 2
    asof.chooser.set_point("plot:main:p3")
    assert asof.status.text() == cw.GONE
    asof.chooser.set_point(cp.START)
    assert detail.desc.text() == "Stone, three arches." and not asof.status.isVisibleTo(detail)
    host.deleteLater()


def test_no_as_of_for_an_element_with_no_change(app, tmp_path):
    p = WriterProject.load_project(str(_copy(tmp_path)))
    _story(p)
    host, builder, detail = _detail(app, p)
    assert not detail.as_of.row.isVisibleTo(detail)
    host.deleteLater()
