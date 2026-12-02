"""A.1 part 1: what the chat changes shows at once on the rebuilt screens
(N.14 Prose Profile, N.15 Video Studio, N.16 Characters and World, W.1's
Fix the record), the chosen thing stays chosen, and nothing typed is lost.
Each row goes through the main window's own ``_apply_chat_actions`` and
refresh, on a small stand-in holding the real screens."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from tests.chat_stand import project, stand


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _settle(app):
    for _ in range(4):
        app.processEvents()


def _world(app, p):
    from src.ui.comprehensive_worldbuilding_widget import ComprehensiveWorldBuildingWidget
    w = ComprehensiveWorldBuildingWidget()
    w.load_data(p.worldbuilding)
    w.resize(1440, 900)
    w.show()
    _settle(app)
    return w


def _characters(app, p):
    from src.ui.characters_widget import CharactersWidget
    w = CharactersWidget()
    w.load_data(p.characters)
    w.resize(1200, 800)
    w.show()
    _settle(app)
    return w


# ── World (N.16) ─────────────────────────────────────────────────────────

def test_a_changed_leader_shows_on_the_card_and_in_the_detail_and_stays_chosen(app):
    p = project()
    w = _world(app, p)
    s = stand(p, worldbuilding_widget=w)
    fb = w.factions_widget
    fb.faction_list.setCurrentRow(1)                       # Salt Court
    _settle(app)
    notes, _ = s._apply_chat_actions([("update_element", {
        "element_type": "faction", "name": "Salt Court", "set": {"leader": "Judge Ines"},
        "rename": "Brine Court"})])
    _settle(app)
    assert "Brine Court" in notes[0]
    item = fb.faction_list.currentItem()
    assert item is not None and item.data(256) == "f2"     # still chosen, by id
    assert fb.element_detail.name.text() == "Brine Court"
    assert "Judge Ines" in fb.element_detail.facts.text()
    w.close()


def test_a_created_faction_is_a_card_and_the_count_rises(app):
    from src.models.worldbuilding_objects import Faction, FactionType
    p = project()
    w = _world(app, p)
    s = stand(p, worldbuilding_widget=w)
    assert w.section_combo.itemText(0) == "Factions (2)"
    p.worldbuilding.factions.append(Faction(id="f3", name="Lamplighters",
                                            faction_type=list(FactionType)[0]))
    s._refresh_project_widgets()                           # what the create pipeline calls
    _settle(app)
    assert w.section_combo.itemText(0) == "Factions (3)"
    ids = [w.factions_widget.faction_list.item(i).data(256)
           for i in range(w.factions_widget.faction_list.count())]
    assert "f3" in ids
    w.close()


def test_a_removed_faction_leaves_the_list_and_the_count(app, monkeypatch):
    from src.ui import chat_reach_ui
    monkeypatch.setattr(chat_reach_ui, "ask", lambda mw, words: True)
    p = project()
    w = _world(app, p)
    s = stand(p, worldbuilding_widget=w)
    s._apply_chat_actions([("delete_element", {"element_type": "faction",
                                               "name": "Salt Court"})])
    _settle(app)
    assert w.section_combo.itemText(0) == "Factions (1)"
    assert w.factions_widget.faction_list.count() == 1
    w.close()


# ── Characters (N.16) ────────────────────────────────────────────────────

def test_a_renamed_character_stays_chosen_and_typing_is_kept(app):
    p = project()
    cw = _characters(app, p)
    s = stand(p, characters_widget=cw)
    cw.character_list.setCurrentRow(1)                     # Tobin
    _settle(app)
    page = cw.current_character_widget
    page.personality_edit.setPlainText("restless")        # typed, not saved yet
    s._apply_chat_actions([("update_element", {"element_type": "character", "name": "Tobin",
                                               "rename": "Tobin Hale"})])
    _settle(app)
    item = cw.character_list.currentItem()
    assert item is not None and item.data(256) == "t" and item.text() == "Tobin Hale"
    tobin = p.characters[1]
    assert tobin.name == "Tobin Hale" and tobin.personality == "restless"
    page = cw.current_character_widget
    assert page is not None and page.name_edit.text() == "Tobin Hale"
    cw.character_list.setCurrentRow(0)                     # leaving does not undo the rename
    _settle(app)
    assert tobin.name == "Tobin Hale"
    cw.close()


# ── Story (plot events) ──────────────────────────────────────────────────

def test_a_changed_plot_event_is_on_the_story_screen(app):
    from src.models.project import PlotEvent
    from src.ui.story_planning_widget import StoryPlanningWidget
    p = project()
    p.story_planning.freytag_pyramid.events.append(PlotEvent(id="e1", title="The storm"))
    sp = StoryPlanningWidget()
    sp.load_data(p.story_planning)
    s = stand(p, story_planning_widget=sp)
    s._apply_chat_actions([("update_plot_event", {"title": "The storm",
                                                  "updates": {"title": "The flood", "act": 2}})])
    _settle(app)
    assert p.story_planning.freytag_pyramid.events[0].title == "The flood"
    shown = sp.get_data().freytag_pyramid.events      # what the screen holds (and saves)
    assert [e.title for e in shown] == ["The flood"] and shown[0].act == 2
    sp.close()


def test_typing_on_the_story_screen_is_kept_when_the_chat_changes_it(app):
    """A.1 (c): the main plot typed but not saved survives a chat change
    to a plot event, and the event typed on screen is the one changed."""
    from src.models.project import PlotEvent
    from src.ui.story_planning_widget import StoryPlanningWidget
    p = project()
    p.story_planning.main_plot = "Old plot."
    p.story_planning.freytag_pyramid.events.append(PlotEvent(id="e1", title="The storm"))
    sp = StoryPlanningWidget()
    sp.load_data(p.story_planning)
    sp.main_plot_edit.setPlainText("Mara hunts the ledger.")    # typed, not saved
    s = stand(p, story_planning_widget=sp)
    s._apply_chat_actions([("update_plot_event", {"title": "The storm",
                                                  "updates": {"title": "The flood"}})])
    _settle(app)
    assert p.story_planning.main_plot == "Mara hunts the ledger."
    assert sp.main_plot_edit.toPlainText() == "Mara hunts the ledger."
    assert [e.title for e in sp.get_data().freytag_pyramid.events] == ["The flood"]
    sp.close()


# ── Prose Profile (N.14) ─────────────────────────────────────────────────

def test_the_prose_profile_tiles_follow_a_changed_genre(app):
    from src.ui.prose_profile_widget import ProseProfileWidget
    p = project()
    w = ProseProfileWidget()
    w.load_data(p.prose_profile)
    s = stand(p, prose_profile_widget=w)
    s._apply_chat_actions([("update_prose_profile", {"set": {"genre": "harbour noir"},
                                                     "add_rules": ["suddenly"]})])
    assert w.page.t_target.figure.text() == "harbour noir"
    assert "suddenly" in w.rules_box.rules
    assert w.get_data().genre == "harbour noir"            # saving keeps the chat's change
    w.close()


# ── Video Studio (N.15) ──────────────────────────────────────────────────

def test_a_scene_from_the_chat_is_in_the_strip_and_the_choice_stays(app):
    from src.ui.video_studio.studio_widget import VideoStudioWidget
    p = project()
    from src.ui.video_studio import studio_view
    sw = VideoStudioWidget()
    sw.view_switch.setCurrentIndex(studio_view.STUDIO)   # whatever another test remembered
    sw.set_project(p)
    sw.resize(1440, 900)
    sw.show()
    _settle(app)
    view = sw.studio_view
    second = p.video_studio.scenes[1].id
    view.strip.choose(second)
    _settle(app)
    s = stand(p, video_studio_widget=sw)
    s._apply_chat_actions([("create_scene", {"name": "The lantern"})])
    _settle(app)
    assert "The lantern" in [x.name for x in view.strip.scenes]
    assert view.chosen == second                           # not stolen by the new one
    s._apply_chat_actions([("update_scene", {"name": "The fire",
                                             "set": {"prompt": "embers"}})])
    _settle(app)
    assert view.prompt.prompt.toPlainText() == "embers"
    sw.close()


# ── W.1's Fix the record ─────────────────────────────────────────────────

def test_the_world_checks_fix_reaches_the_world_card(app):
    """W.1's Fix the record goes through ``update_element``: the card and
    the detail show the new value."""
    p = project()
    w = _world(app, p)
    s = stand(p, worldbuilding_widget=w)
    fb = w.factions_widget
    fb.faction_list.setCurrentRow(0)
    _settle(app)
    s._apply_chat_actions([("update_element", {"element_type": "faction",
                                               "name": "Harbour Guild",
                                               "set": {"leader": "Mara Venn"}})])
    _settle(app)
    assert "Mara Venn" in fb.element_detail.facts.text()
    w.close()
