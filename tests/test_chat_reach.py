"""A.1 part 2: the chat reaches the Prose Profile, the Video Studio's
scenes, the open chapter's plan, and removing (after the app's question).
Each from a typed request and from a tag; refused with words when the
target is not found; undone by its link. No model is used."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import chat_actions as ca
from src.ai import chat_reach as cr
from src.data import prose_extras as px
from tests.chat_stand import project, stand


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


# ── Typed requests ───────────────────────────────────────────────────────

@pytest.mark.parametrize("text,tag", [
    ("add 'suddenly' to my do-not-write list", "update_prose_profile"),
    ("remove “very” from the do not write list", "update_prose_profile"),
    ("set the tone to wry and melancholic", "update_prose_profile"),
    ("Set my point of view to close third, past tense.", "update_prose_profile"),
    ("add a scene called The lantern to the video", "create_scene"),
    ("move the pier scene after the tide scene", "order_scenes"),
    ("add a to-do: check the tide times", "update_chapter_plan"),
    ("set the chapter description to Mara finds the ledger", "update_chapter_plan"),
    ("delete the faction Salt Court", "delete_element"),
])
def test_typed_requests_are_recognised(text, tag):
    intent = ca.detect_intent(text)
    assert intent is not None and intent["kind"] == "reach", text
    assert intent["actions"][0][0] == tag


def test_ordinary_talk_is_not_an_action():
    for text in ("what do you think of the tone here?", "the pier scene feels slow",
                 "should I delete this paragraph?", "set the main plot to a long heist story"):
        intent = ca.detect_intent(text)
        assert intent is None or intent.get("kind") != "reach", text


def test_tags_are_read_from_a_reply():
    reply = ("Done.\n<update_prose_profile>{\"add_rules\": [\"suddenly\"]}</update_prose_profile>"
             "\n<create_scene>{\"name\": \"The lantern\"}</create_scene>")
    actions, cleaned = ca.extract_actions(reply)
    assert [t for t, _ in actions] == ["update_prose_profile", "create_scene"]
    assert cleaned == "Done."
    assert "<update_prose_profile>" in ca.ACTIONS_PROMPT_BLOCK


# ── The Prose Profile ────────────────────────────────────────────────────

def test_prose_profile_changes_and_undo(app):
    p = project()
    p.prose_profile.tone = "dry"
    px.set_rules(p.prose_profile, ["very"])
    s = stand(p)
    notes, _ = s._apply_chat_actions([("update_prose_profile", {
        "set": {"tone": "wry", "point_of_view": "close third"},
        "add_rules": ["suddenly"], "remove_rules": ["very"]})])
    pp = p.prose_profile
    assert pp.tone == "wry" and px.get(pp, "point_of_view") == "close third"
    assert px.rules(pp) == ["suddenly"] and "suddenly" in notes[0]
    said = _undo_last(app, s)
    assert pp.tone == "dry" and px.rules(pp) == ["very"] and not px.get(pp, "point_of_view")
    assert "as it was" in said


def test_a_new_project_keeps_no_extras_after_undo(app):
    p = project()
    s = stand(p)
    s._apply_chat_actions([("update_prose_profile", {"add_rules": ["suddenly"]})])
    _undo_last(app, s)
    assert p.prose_profile.model_dump() == {"tone": "", "style": "", "voice": "", "genre": "",
                                            "notes": ""}              # rule 11: nothing new stored


def test_the_prose_profile_screen_keeps_typing_and_shows_the_change(app):
    from src.ui.prose_profile_widget import ProseProfileWidget
    p = project()
    w = ProseProfileWidget()
    w.load_data(p.prose_profile)
    w.voice_edit.setText("sardonic")                     # typed, not saved yet
    s = stand(p, prose_profile_widget=w)
    s._apply_chat_actions([("update_prose_profile", {"set": {"genre": "noir"}})])
    assert w.genre_edit.text() == "noir" and w.voice_edit.text() == "sardonic"
    assert p.prose_profile.voice == "sardonic"
    assert w.page.t_target.figure.text() == "noir"      # the tile follows


# ── The Video Studio ─────────────────────────────────────────────────────

def test_a_scene_is_added_last_in_the_chapter_and_undone(app):
    from src.ui.video_studio.scene_strip import ordered
    p = project()
    s = stand(p)
    s._apply_chat_actions([("create_scene", {"name": "The lantern", "prompt": "fog",
                                             "characters": ["Mara Venn"]})])
    names = [x.name for x in ordered(p.video_studio, "c1")]
    assert names == ["The pier", "The fire", "The tide", "The lantern"]
    new = p.video_studio.scenes[-1]
    assert new.prompt == "fog" and new.character_refs == ["Mara Venn"] and not new.clips
    _undo_last(app, s)
    assert [x.name for x in p.video_studio.scenes] == ["The pier", "The fire", "The tide"]
    assert len(p.video_studio.hops) == 2


def test_a_scene_is_changed_renamed_and_undone(app):
    p = project()
    s = stand(p)
    notes, _ = s._apply_chat_actions([("update_scene", {
        "name": "the fire", "set": {"prompt": "embers", "seconds": 8}, "rename": "The blaze"})])
    sc = p.video_studio.scenes[1]
    assert (sc.name, sc.prompt, sc.target_duration_seconds) == ("The blaze", "embers", 8.0)
    _undo_last(app, s)
    assert (sc.name, sc.prompt, sc.target_duration_seconds) == ("The fire", "", None)


def test_scenes_are_put_in_order_unless_the_board_branches(app):
    from src.ui.video_studio.scene_strip import ordered
    p = project()
    s = stand(p)
    s._apply_chat_actions([("order_scenes", {"move": "pier", "after": "tide"})])
    assert [x.name for x in ordered(p.video_studio, "c1")] == ["The fire", "The tide", "The pier"]
    _undo_last(app, s)
    assert [x.name for x in ordered(p.video_studio, "c1")] == ["The pier", "The fire", "The tide"]
    st = p.video_studio
    st.add_hop(st.scenes[0].id, st.scenes[2].id)          # now it branches
    before = [(h.from_scene_id, h.to_scene_id) for h in st.hops]
    notes, _ = s._apply_chat_actions([("order_scenes", {"move": "tide", "before": "pier"})])
    assert "Nothing was changed" in notes[0] and "asks first" in notes[0]
    assert [(h.from_scene_id, h.to_scene_id) for h in st.hops] == before


def test_generating_is_never_started_from_the_chat(app):
    p = project()
    s = stand(p)
    intent = ca.detect_intent("generate a video clip for the pier scene")
    assert intent == {"kind": "reach_generate"}
    assert s._run_chat_intent(intent, "generate a video clip for the pier scene")
    assert "Generate video clip" in s.chat_widget.said[-1]
    assert all(not x.clips for x in p.video_studio.scenes)


# ── The chapter's plan ───────────────────────────────────────────────────

def test_the_plan_takes_a_description_todos_and_a_note(app):
    p = project()
    ch = p.manuscript.chapters[0]
    ch.planning.description = "Old."
    s = stand(p)
    s._apply_chat_actions([("update_chapter_plan", {
        "append_description": "Mara finds the ledger.", "add_todos": ["check tides"],
        "note": "The ledger is red."})])
    assert ch.planning.description == "Old.\nMara finds the ledger."
    assert [t.text for t in ch.planning.todos] == ["check tides"]
    assert ch.planning.notes[0].name == "General"
    assert ch.planning.notes[0].entries[0].content == "The ledger is red."
    s._apply_chat_actions([("update_chapter_plan", {"done_todos": ["check tides"]})])
    assert ch.planning.todos[0].completed
    _undo_last(app, s)
    assert not ch.planning.todos[0].completed


# ── Removing ─────────────────────────────────────────────────────────────

def test_a_delete_asks_first_and_no_keeps_it(app, monkeypatch):
    from src.ui import chat_reach_ui
    p = project()
    s = stand(p)
    asked = []
    monkeypatch.setattr(chat_reach_ui, "ask", lambda mw, words: asked.append(words) or False)
    notes, _ = s._apply_chat_actions([("delete_element", {"element_type": "faction",
                                                          "name": "Salt Court"})])
    assert asked == ["Delete the faction “Salt Court”?"]
    assert [f.name for f in p.worldbuilding.factions] == ["Harbour Guild", "Salt Court"]
    assert "kept" in notes[0]
    monkeypatch.setattr(chat_reach_ui, "ask", lambda mw, words: True)
    s._apply_chat_actions([("delete_element", {"element_type": "faction",
                                               "name": "Salt Court"})])
    assert [f.name for f in p.worldbuilding.factions] == ["Harbour Guild"]
    _undo_last(app, s)
    assert [f.name for f in p.worldbuilding.factions] == ["Harbour Guild", "Salt Court"]


def test_the_question_is_asked_in_the_chat_and_nothing_goes_until_delete(app, monkeypatch):
    # 3 Dec: the question is under the reply, not in a pop-up
    from src.ui import chat_confirm, chat_reach_ui
    p = project()
    s = stand(p)
    monkeypatch.setattr(chat_confirm, "can_ask", lambda chat: True)
    notes, _ = s._apply_chat_actions([("delete_element", {"element_type": "faction",
                                                          "name": "Salt Court"})])
    assert "waiting for your answer" in notes[0]
    _settle(app)
    question = s.chat_widget.links[-1]
    assert "Delete the faction “Salt Court”?" in question and "Keep it" in question
    assert [f.name for f in p.worldbuilding.factions] == ["Harbour Guild", "Salt Court"]
    yes = question.split("href='")[1].split("'")[0]
    assert yes.endswith(":yes") and chat_confirm.on_link(s.chat_widget, yes)
    assert [f.name for f in p.worldbuilding.factions] == ["Harbour Guild"]
    assert chat_confirm.on_link(s.chat_widget, yes)            # a second click does nothing more
    assert s.chat_widget.said[-1] == "That has been answered already."
    _undo_last(app, s)
    assert [f.name for f in p.worldbuilding.factions] == ["Harbour Guild", "Salt Court"]
    s._apply_chat_actions([("delete_element", {"element_type": "faction", "name": "Salt Court"})])
    _settle(app)
    no = s.chat_widget.links[-1].split("href='")[2].split("'")[0]
    assert no.endswith(":no") and chat_confirm.on_link(s.chat_widget, no)
    assert [f.name for f in p.worldbuilding.factions] == ["Harbour Guild", "Salt Court"]
    assert "kept" in s.chat_widget.said[-1]


# ── Not found ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("tag,data", [
    ("update_scene", {"name": "The lighthouse", "set": {"prompt": "x"}}),
    ("order_scenes", {"move": "lighthouse", "before": "pier"}),
    ("delete_element", {"element_type": "faction", "name": "Nobody Here"}),
    ("update_prose_profile", {"set": {"colour": "blue"}}),
])
def test_not_found_says_so_and_changes_nothing(app, tag, data):
    p = project()
    before = p.model_dump(mode="json")
    s = stand(p)
    notes, _ = s._apply_chat_actions([(tag, data)])
    assert "Nothing was changed" in notes[0]
    assert p.model_dump(mode="json") == before
    _settle(app)
    assert not s.chat_widget.links


# ── What the chat can change ─────────────────────────────────────────────

def test_the_list_is_built_from_the_table_and_covers_every_tag(app):
    words = cr.what_i_can_change()
    for _tag, what, example in cr.TABLE:
        assert what[1:] in words and example in words
    listed = {t for t, _w, _e in cr.TABLE}
    changing = set(ca.ACTION_TAGS) - {"run_critique", "regenerate_chapter_outline",
                                       "prose_profile"}
    assert changing <= listed
    s = stand(project())
    intent = ca.detect_intent("What can you change?")
    assert s._run_chat_intent(intent, "What can you change?")
    assert "Prose Profile" in s.chat_widget.said[-1]
