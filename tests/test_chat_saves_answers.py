"""A.15 (4 Dec): the chat can keep an answer where it belongs.

A chapter's point of view, time, people, places, themes, tone, voice,
style, pacing, subplot notes and beats; a chapter other than the open one;
a promise, tension or theme changed; a new character's story fields kept.
Each change is listed, undone in one step, and asked first when it writes
over more than one field. No model is used.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.models.project import Chapter, StoryEvent  # noqa: E402
from tests.chat_stand import project, stand  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _settle(app):
    for _ in range(3):
        app.processEvents()


def _undo_last(app, s):
    from src.ui import chat_reach_ui
    _settle(app)
    assert s.chat_widget.links, "no Undo link was offered"
    href = s.chat_widget.links[-1].split("href='")[1].split("'")[0]
    assert chat_reach_ui.on_link(s.chat_widget, href)
    return s.chat_widget.said[-1]


def _two_chapters():
    p = project()
    p.manuscript.chapters.append(Chapter(id="c2", number=2, title="The Ledger",
                                         folder_root=p.manuscript.folder_root))
    pl = p.manuscript.chapters[0].planning
    pl.events = [StoryEvent(id="e1", text="Arrival", order=0),
                 StoryEvent(id="e2", text="The warning", order=1)]
    return p


def _plan(p, n=0):
    return p.manuscript.chapters[n].planning


# ── The chapter's plan ──────────────────────────────────────────────────

def test_each_new_field_is_set_listed_and_undone_in_one_step(app):
    p = _two_chapters()
    s = stand(p)
    import copy
    before = copy.deepcopy(_plan(p).model_dump())
    notes, _ = s._apply_chat_actions([("update_chapter_plan", {
        "pov_character": "Mara Venn", "timeline_position": "Winter 1951", "tone": "cold",
        "voice": "wry", "style": "short sentences", "pacing": "slow build",
        "characters_featured": ["Mara Venn", "Tobin"], "locations": "The pier, The fire station",
        "themes": ["debt"]})])
    pl = _plan(p)
    assert (pl.pov_character, pl.timeline_position, pl.tone, pl.voice, pl.style, pl.pacing) == (
        "Mara Venn", "Winter 1951", "cold", "wry", "short sentences", "slow build")
    assert pl.characters_featured == ["Mara Venn", "Tobin"]
    assert pl.locations == ["The pier", "The fire station"] and pl.themes == ["debt"]
    for words in ("point of view set to “Mara Venn”", "time set to", "people: Mara Venn, Tobin",
                  "places: The pier", "themes: debt", "pacing set to"):
        assert words in notes[0], words
    _undo_last(app, s)
    assert _plan(p).model_dump() == before


def test_add_to_adds_without_taking_away(app):
    p = _two_chapters()
    _plan(p).locations = ["The pier"]
    s = stand(p)
    s._apply_chat_actions([("update_chapter_plan", {"add_to": {"places": ["the pier", "Dock 4"]}})])
    assert _plan(p).locations == ["The pier", "Dock 4"]


def test_beats_are_added_with_their_detail_changed_ordered_and_ticked(app):
    p = _two_chapters()
    s = stand(p)
    notes, _ = s._apply_chat_actions([("update_chapter_plan", {
        "add_events": [{"text": "The ledger", "description": "She finds it.",
                        "who": "Mara, Tobin", "where": "the pier", "senses": "tar, gulls",
                        "unsaid": "that she owes the Guild", "after": "Arrival"}]})])
    pl = _plan(p)
    assert [e.text for e in sorted(pl.events, key=lambda e: e.order)] == [
        "Arrival", "The ledger", "The warning"]
    new = next(e for e in pl.events if e.text == "The ledger")
    assert new.description.splitlines() == ["She finds it.", "Who: Mara, Tobin",
                                            "Where: the pier", "Senses: tar, gulls",
                                            "Left unsaid: that she owes the Guild"]
    assert "beat “The ledger” added" in notes[0]
    s._apply_chat_actions([("update_chapter_plan", {
        "update_event": {"title": "The warning", "set": {"description": "Tobin says too much."},
                         "rename": "Tobin's warning"},
        "order_events": ["Tobin's warning", "e1"], "complete_events": ["beat 1"]})])
    order = [e.text for e in sorted(pl.events, key=lambda e: e.order)]
    assert order == ["Tobin's warning", "Arrival", "The ledger"]
    warn = next(e for e in pl.events if e.id == "e2")
    assert warn.description == "Tobin says too much." and warn.completed
    assert [e.order for e in sorted(pl.events, key=lambda e: e.order)] == [0, 1, 2]
    _undo_last(app, s)
    assert [e.text for e in sorted(pl.events, key=lambda e: e.order)] == [
        "Arrival", "The ledger", "The warning"]
    assert not next(e for e in pl.events if e.id == "e2").completed


def test_a_beat_that_is_not_there_is_said(app):
    p = _two_chapters()
    s = stand(p)
    notes, _ = s._apply_chat_actions([("update_chapter_plan", {"complete_events": ["The storm"]})])
    assert "nothing to change" in notes[0] and "no beat “The storm” found" in notes[0]


def test_subplot_notes_are_added_and_their_status_set(app):
    p = _two_chapters()
    s = stand(p)
    s._apply_chat_actions([("update_chapter_plan", {
        "subplot_notes": [{"title": "The debt", "content": "Opened here."}]})])
    s._apply_chat_actions([("update_chapter_plan", {
        "subplot_notes": {"title": "the debt", "content": "Paid in ch 9.", "status": "resolved"}})])
    sn = _plan(p).subplot_notes
    assert len(sn) == 1 and sn[0].status == "resolved"
    assert sn[0].content == "Opened here.\nPaid in ch 9."


def test_another_chapter_than_the_open_one_can_be_changed(app):
    p = _two_chapters()
    s = stand(p)                                     # chapter 1 is open
    notes, _ = s._apply_chat_actions([("update_chapter_plan", {
        "chapter": 2, "pov_character": "Tobin", "add_todos": ["check the date"]})])
    assert _plan(p, 1).pov_character == "Tobin" and not _plan(p, 0).pov_character
    assert "The Ledger" in notes[0]
    s._apply_chat_actions([("update_chapter_plan", {"chapter": "The Ledger", "tone": "grey"})])
    assert _plan(p, 1).tone == "grey"
    notes, _ = s._apply_chat_actions([("update_chapter_plan", {"chapter": 9, "tone": "x"})])
    assert "could not find the chapter “9”" in notes[0] and "Nothing was changed" in notes[0]
    _undo_last(app, s)
    assert _plan(p, 1).tone == ""                     # the last made change undone


def test_the_planner_shows_the_style_fields_after_a_redraw():
    from src.ui import chat_reach_ui
    p = _two_chapters()
    _plan(p).tone, _plan(p).themes = "cold", ["debt"]
    d = chat_reach_ui.planner_dict(p.manuscript.chapters[0])
    assert d["tone"] == "cold" and d["themes"] == ["debt"]


# ── Asked first when more than one field is written over ────────────────

def test_writing_over_two_fields_is_asked_first_and_filling_empty_ones_is_not():
    from src.ui import reply_changes as rc
    p = _two_chapters()
    s = stand(p)
    fill = ("update_chapter_plan", {"pov_character": "Mara Venn", "tone": "cold",
                                    "locations": ["The pier"]})
    assert rc.needs_asking([], [fill], False, s)[1] == []
    _plan(p).pov_character, _plan(p).tone = "Tobin", "warm"
    _b, ask, words = rc.needs_asking([], [fill], False, s)
    assert ask == [0] and words == ["write over 2 things in the plan"]
    one = ("update_chapter_plan", {"pov_character": "Mara Venn"})
    assert rc.needs_asking([], [one], False, s)[1] == []
    other = ("update_chapter_plan", {"chapter": 2, "pov_character": "A", "tone": "B"})
    _plan(p, 1).pov_character, _plan(p, 1).tone = "x", "y"
    assert rc.needs_asking([], [other], False, s)[2] == ["write over 2 things in the plan of "
                                                         "chapter 2"]


def test_after_a_web_page_a_plan_change_is_asked():
    from src.ui import reply_changes as rc
    s = stand(_two_chapters())
    assert rc.needs_asking([], [("update_chapter_plan", {"tone": "cold"})], True, s)[1] == [0]


# ── Promises, tensions, themes ──────────────────────────────────────────

def _story(p):
    from src.models.project import CharacterTension, StoryPromise, Theme
    sp = p.story_planning
    sp.promises = [StoryPromise(id="p1", promise_type="plot", title="The heir",
                                description="Someone inherits.")]
    sp.tensions = [CharacterTension(id="t1", title="The feud", tension_type="interpersonal",
                                    current_state="rising", intensity=40)]
    sp.theme_details = [Theme(id="th1", title="Cost of loyalty", motifs=["frost"])]
    return sp


@pytest.mark.parametrize("tag,data,check", [
    ("update_promise", {"title": "the heir", "set": {"description": "David inherits."}},
     lambda sp: sp.promises[0].description == "David inherits."),
    ("update_tension", {"title": "The feud", "set": {"current_state": "escalating",
                                                    "intensity": "70"}},
     lambda sp: (sp.tensions[0].current_state, sp.tensions[0].intensity) == ("escalating", 70)),
    ("update_theme", {"title": "Cost of loyalty", "statement": "Loyalty costs.",
                      "motifs": ["frost", "salt"]},
     lambda sp: sp.theme_details[0].motifs == ["frost", "salt"]),
])
def test_a_promise_tension_or_theme_is_changed_and_undone(app, tag, data, check):
    import copy
    p = project()
    sp = _story(p)
    before = copy.deepcopy(sp.model_dump())
    s = stand(p)
    notes, _ = s._apply_chat_actions([(tag, data)])
    assert check(sp), notes
    assert notes[0].startswith("The " + tag[len("update_"):])
    _undo_last(app, s)
    assert sp.model_dump() == before


def test_a_story_item_not_found_or_a_bad_value_changes_nothing(app):
    p = project()
    sp = _story(p)
    s = stand(p)
    notes, _ = s._apply_chat_actions([("update_promise", {"title": "Nope", "description": "x"}),
                                      ("update_tension", {"title": "The feud",
                                                          "current_state": "sideways"})])
    assert "could not find the promise “Nope”" in notes[0]
    assert "nothing to change" in notes[1] and sp.tensions[0].current_state == "rising"


def test_a_story_change_writing_over_two_details_is_asked():
    from src.ui import reply_changes as rc
    p = project()
    _story(p)
    s = stand(p)
    two = ("update_promise", {"title": "The heir", "set": {"description": "x",
                                                         "promise_type": "character"}})
    _b, ask, words = rc.needs_asking([], [two], False, s)
    assert ask == [0] and words == ["change 2 details of the promise “The heir”"]
    rename = ("update_theme", {"title": "Cost of loyalty", "set": {"statement": "new"}})
    assert rc.needs_asking([], [rename], False, s)[1] == []      # filling an empty one


def test_the_tags_are_read_and_listed():
    from src.ai import chat_actions as ca, chat_reach as cr
    for tag in ("update_promise", "update_tension", "update_theme"):
        assert tag in ca.ACTION_TAGS and f"<{tag}>" in ca.ACTIONS_PROMPT_BLOCK
        assert tag in {t for t, _w, _e in cr.TABLE}
    assert '"pov_character"' in ca.ACTIONS_PROMPT_BLOCK and '"add_events"' in ca.ACTIONS_PROMPT_BLOCK
    actions, _ = ca.extract_actions('<update_tension>{"title": "The feud", "set": '
                                    '{"intensity": 80}}</update_tension>')
    assert actions == [("update_tension", {"title": "The feud", "set": {"intensity": 80}})]


# ── A new character's story fields ──────────────────────────────────────

def test_create_character_keeps_the_story_fields():
    from src.ui.main_window import MainWindow
    p = project()
    s = stand(p)
    MainWindow._create_character_from_json(s, {
        "name": "Ivo", "character_type": "minor", "want": "the money", "need": "to be forgiven",
        "lie": "No one stays.", "ghost": "His father left.", "arc": "positive change",
        "speaking_style": "short, sly", "personality_traits": "sly, warm"})
    ivo = p.characters[-1]
    assert (ivo.want, ivo.need, ivo.lie_they_believe, ivo.ghost, ivo.character_arc,
            ivo.speaking_style) == ("the money", "to be forgiven", "No one stays.",
                                    "His father left.", "positive change", "short, sly")
    assert ivo.personality_traits == ["sly", "warm"]


def test_a_character_with_no_story_fields_is_made_as_before():
    from src.models.project import Character
    from src.ui.main_window import MainWindow
    p = project()
    s = stand(p)
    MainWindow._create_character_from_json(s, {"name": "Ivo"})
    ivo = p.characters[-1]
    blank = Character(id=ivo.id, name="Ivo", character_type="minor")
    assert ivo.model_dump(exclude={"created_at", "updated_at"}) == blank.model_dump(
        exclude={"created_at", "updated_at"})


# ── Rule 11 ─────────────────────────────────────────────────────────────

def test_a_saved_project_is_unchanged_until_the_chat_changes_something(tmp_path, app):
    from src.models.project import WriterProject
    p = _two_chapters()
    p.project_path = str(tmp_path / "h.writerproj")
    s = stand(p)
    dumped = p.model_dump(mode="json")
    s._apply_chat_actions([("update_chapter_plan", {"pov_character": ""})])     # same as now
    assert p.model_dump(mode="json") == dumped
    assert set(WriterProject.model_fields) == set(type(p).model_fields)
