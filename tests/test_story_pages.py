"""N.16 Characters and World as the mocks: the search never reads what is
private; the jump row; World's Section dropdown with counts (still the way
to switch); the cards and the chosen element at the right; Edit opens
today's editor; nothing stored by looking."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.models.project import Character, WorldBuilding
from src.models.worldbuilding_objects import Faction, FactionType, Place, PlaceType


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _world():
    t = list(FactionType)[0]
    wb = WorldBuilding()
    wb.factions = [
        Faction(id="f1", name="Harbour Guild", faction_type=t, description="Dock traders.",
                leader="Mara", allies=["f2"], notes="off the record: a spy runs it"),
        Faction(id="f2", name="Salt Court", faction_type=t, description="Old law.",
                enemies=["f1"]),
    ]
    wb.places = [Place(id="p1", name="Lantern Quay", place_type=list(PlaceType)[0],
                       description="Fog.")]
    return wb


def _world_widget(app, wb):
    from src.ui.comprehensive_worldbuilding_widget import ComprehensiveWorldBuildingWidget
    w = ComprehensiveWorldBuildingWidget()
    w.load_data(wb)
    w.resize(1440, 900)
    w.show()
    app.processEvents()
    return w


# ── Characters ───────────────────────────────────────────────────────────

def test_the_character_search_never_reads_the_secret_or_the_notes():
    from src.ui.characters_page import matches
    c = Character(id="m", name="Mara Venn", character_type="protagonist",
                  personality="guarded", secret="she sank the ferry", notes="hidden plan")
    assert matches(c, "mara") and matches(c, "guarded protagonist")
    assert not matches(c, "ferry") and not matches(c, "hidden")
    assert matches(c, "")


def test_the_character_list_searches_and_counts(app):
    from PyQt6.QtWidgets import QLabel, QLineEdit
    from src.ui.characters_widget import CharactersWidget
    w = CharactersWidget()
    w.load_data([Character(id="m", name="Mara Venn", character_type="protagonist"),
                 Character(id="t", name="Tobin", character_type="minor", secret="Mara")])
    search = w.findChild(QLineEdit, "characterSearch")
    count = w.findChild(QLabel, "characterCount")
    assert search is not None and count is not None
    search.setText("mara")
    app.processEvents()
    shown = [w.character_list.item(i).text() for i in range(w.character_list.count())
             if not w.character_list.item(i).isHidden()]
    assert shown == ["Mara Venn"]                     # Tobin's secret names Mara: not found
    search.setText("")
    app.processEvents()
    assert all(not w.character_list.item(i).isHidden() for i in range(w.character_list.count()))
    assert [c.name for c in w.get_data()] == ["Mara Venn", "Tobin"]
    w.close()


def test_the_page_has_its_jump_row(app):
    from PyQt6.QtWidgets import QLabel
    from src.ui.characters_widget import CharactersWidget
    w = CharactersWidget()
    w.load_data([Character(id="m", name="Mara Venn", character_type="protagonist")])
    w.character_list.setCurrentRow(0)
    app.processEvents()
    jump = w.findChild(QLabel, "characterJump")
    assert jump is not None and "Basics" in jump.text() and "Notes" in jump.text()
    w.close()


# ── World ────────────────────────────────────────────────────────────────

def test_the_section_dropdown_stays_and_shows_counts(app):
    w = _world_widget(app, _world())
    texts = [w.section_combo.itemText(i) for i in range(w.section_combo.count())]
    assert texts[0] == "Factions (2)"
    assert "Places & Landmarks (1)" in texts and "Military (0)" in texts
    assert "Encyclopedia" in texts                    # gathers others: no count of its own
    w.section_combo.setCurrentIndex(texts.index("Places & Landmarks (1)"))
    assert w.stack.currentIndex() == texts.index("Places & Landmarks (1)")
    w.close()


def test_the_chosen_element_is_shown_at_the_right_without_its_notes(app):
    w = _world_widget(app, _world())
    fb = w.factions_widget
    fb.faction_list.setCurrentRow(0)
    app.processEvents()
    d = fb.element_detail
    assert d.name.text() == "Harbour Guild"
    assert "Mara" in d.facts.text() and "spy" not in d.facts.text()
    assert "spy" not in d.desc.text() and "Salt Court (ally)" in d.rel.text()
    d._go_relation("f2")                              # a relation chooses that element
    assert fb.faction_list.currentItem().data(256) == "f2" and d.name.text() == "Salt Court"
    w.close()


def test_edit_opens_the_builders_own_editor(app):
    w = _world_widget(app, _world())
    fb = w.factions_widget
    called = []
    fb.faction_list.setCurrentRow(0)
    app.processEvents()
    fb.element_detail.edit = lambda: called.append(fb.faction_list.currentItem().data(256))
    fb.element_detail.edit_btn.linkActivated.emit("edit")
    assert called == ["f1"]
    w.close()


def test_named_in_the_text_counts_whole_words():
    from types import SimpleNamespace as NS
    from src.ui.world_page import named_in_text
    chs = [NS(id="a", content="The Salt Court met. salt court again."),
           NS(id="b", content="Saltcourt is not it."), NS(id="c", content="Salt Court!")]
    assert named_in_text("Salt Court", chs) == (3, 2, "a")
    assert named_in_text("", chs) == (0, 0, "")


def test_looking_changes_nothing_stored(app):
    wb = _world()
    before = [f.model_dump() for f in wb.factions], [p.model_dump() for p in wb.places]
    w = _world_widget(app, wb)
    for lst in (w.factions_widget.faction_list, w.places_widget.list_widget):
        for i in range(lst.count()):
            lst.setCurrentRow(i)
            app.processEvents()
    data = w.get_data()
    after = ([f.model_dump() for f in data.factions], [p.model_dump() for p in data.places])
    assert after == before
    w.close()


def test_the_header_says_in_how_many_chapters_only_once_counted(app):
    from types import SimpleNamespace as NS
    from src.ui import characters_page
    from src.ui.characters_widget import CharactersWidget
    w = CharactersWidget()
    w.load_data([Character(id="m", name="Mara Venn", character_type="protagonist")])
    w.character_list.setCurrentRow(0)
    app.processEvents()
    page = w.current_character_widget
    assert "of" not in page.header_chips.text()          # not counted yet: nothing said
    book = NS(total=12, appearances=[object()] * 7)
    characters_page.counted(NS(owner=page, analysis=NS(books=[book])))
    assert "in 7 of 12 chapters" in page.header_chips.text()
    w.close()


def test_the_card_lists_never_scroll_sideways(app):
    """Found by the Light comparison (2 Dec): the cards were as wide as the
    rect they were first drawn in, so the list showed a sideways scroll
    bar. They are as wide as the list now."""
    from PyQt6.QtCore import Qt
    from src.ui.characters_widget import CharactersWidget
    cw = CharactersWidget()
    cw.load_data([Character(id="m", name="Mara Venn of the Long Harbour Road and Further",
                            character_type="protagonist")])
    cw.resize(1024, 600)
    cw.show()
    app.processEvents()
    w = _world_widget(app, _world())
    for lst in (cw.character_list, w.factions_widget.faction_list):
        assert lst.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        assert lst.visualItemRect(lst.item(0)).width() <= lst.viewport().width()
        assert not lst.horizontalScrollBar().isVisible()
    cw.close()
    w.close()
