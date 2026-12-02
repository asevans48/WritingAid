"""W.1 World check in the chat: the story and characters against the
worldbuilding. No real model: the model is a stand-in."""

import json
import os
import time
import uuid

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import world_check as wc
from src.models.project import Chapter, Character, Manuscript, WriterProject


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path):
    from src.models.worldbuilding_objects import Faction, FactionType
    p = WriterProject(name="Harbour", manuscript=Manuscript(title="Harbour"))
    p.project_path = str(tmp_path / "harbour.writerproj")
    texts = [
        "Mara walked to the Saltmarket. Mara said the Ash Wardens would come. "
        "The Ferryman of Greywater waited. The Ferryman of Greywater laughed. "
        "The Ferryman of Greywater left. Old Tobin died in the fire that night.",
        "Mara rowed out at dawn. Tobin waved from the pier and shouted her name.",
    ]
    for i, t in enumerate(texts, 1):
        ch = Chapter(id=f"c{i}", number=i, title=f"Chapter {i}",
                     folder_root=p.manuscript.folder_root)
        ch.content = t
        p.manuscript.chapters.append(ch)
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="PRIVATE-NOTE-KEEP-OUT"),
                    Character(id="t", name="Tobin", character_type="minor")]
    p.worldbuilding.factions = [
        Faction(id=str(uuid.uuid4()), name="Ash Wardens", faction_type=FactionType.ORGANIZATION
                if hasattr(FactionType, "ORGANIZATION") else list(FactionType)[0],
                description="Lantern keepers of the harbour.", capital="Saltmarket",
                leader="Captain Voss")]
    from src.models.worldbuilding_objects import Place, PlaceType
    p.worldbuilding.places = [Place(id="g", name="Greywater", place_type=list(PlaceType)[0])]
    return p


# ── Asking ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text, scope", [
    ("check the story against the worldbuilding", "chapter"),
    ("are my characters consistent with the world?", "chapter"),
    ("world check", "chapter"),
    ("Check my chapter for issues with worldbuilding", "chapter"),
    ("compare the whole book with the lore", "manuscript"),
    ("check the manuscript against my world", "manuscript"),
])
def test_the_request_is_recognised(text, scope):
    assert wc.detect(text) == {"kind": "world_check", "scope": scope}


@pytest.mark.parametrize("text", ["check the weather", "world war two", "tell me about the world",
                                  "check the chapter", "build a world for me", ""])
def test_near_misses_are_not(text):
    assert wc.detect(text) is None


def test_the_chat_routes_it():
    from src.ai.chat_actions import detect_intent
    assert detect_intent("check the story against the worldbuilding")["kind"] == "world_check"


# ── Without a model ─────────────────────────────────────────────────────

def test_the_scan_finds_each_planted_discrepancy(tmp_path):
    p = _project(tmp_path)
    found = wc.scan(p, p.manuscript.chapters, whole=True)
    whats = " | ".join(f.what for f in found)
    assert "Ferryman of Greywater" in whats and "has no record" in whats
    assert "Tobin is described as dead" in whats
    assert "Ash Wardens’ capital, “Saltmarket”, is not a place" in whats
    assert "leader, “Captain Voss”, is not one of your characters" in whats
    assert "1 times" not in whats
    dead = next(f for f in found if f.key.startswith("dead:"))
    assert dead.weight == 3 and dead.chapter_id == "c2" and "waved" in dead.text


# ── The model ───────────────────────────────────────────────────────────

def test_a_conflict_is_read_and_others_are_not(tmp_path):
    p = _project(tmp_path)
    items = wc.model_items(p, p.manuscript.chapters)
    assert items and all("PRIVATE-NOTE-KEEP-OUT" not in wc.prompt(i) for i in items)
    item = items[0]
    reply = ('Sure. {"verdict": "conflict", "reason": "The record says lantern keepers; the text '
             'has them as soldiers.", "quote": "Mara said the Ash Wardens would come.", '
             '"field": "description", "record_fix": "Soldiers of the harbour.", "text_fix": ""}')
    f = wc.read_reply(item, reply, "Gemma")
    assert f is not None and f.by_model == "Gemma" and f.field == "description"
    assert wc.read_reply(item, '{"verdict": "consistent", "reason": "fine"}') is None
    assert wc.read_reply(item, "no json here") is None
    assert wc.read_reply(item, '{"verdict": "conflict"') is None


# ── It's intended ───────────────────────────────────────────────────────

def test_marks_are_written_only_when_used_and_an_unreadable_file_is_left_alone(tmp_path):
    p = _project(tmp_path)
    path = wc.marks_path(p)
    assert wc.load_marks(p) == [] and not path.exists()
    assert wc.mark_intended(p, "dead:tobin:c2")
    assert wc.load_marks(p) == ["dead:tobin:c2"]
    path.write_text("{broken")
    assert wc.load_marks(p) == [] and not wc.mark_intended(p, "x")
    assert path.read_text() == "{broken"


# ── In the chat ─────────────────────────────────────────────────────────

class FakeModel:
    def __init__(self):
        self.calls = 0

    def generate_text(self, prompt, system, max_tokens=0, temperature=0.0):
        self.calls += 1
        if "Ash Wardens" in prompt.split("PASSAGES")[0]:
            return json.dumps({"verdict": "conflict", "reason": "Their leader differs.",
                               "quote": "Mara said the Ash Wardens would come.",
                               "field": "description", "record_fix": "Soldiers of the harbour.",
                               "text_fix": ""})
        return json.dumps({"verdict": "consistent", "reason": "fine"})


def _window(app, project, monkeypatch, model=None):
    from PyQt6.QtWidgets import QMainWindow
    from src.ai import chat_actions as ca
    from src.ui import world_check_chat as wcc
    from src.ui.chat_widget import ChatWidget
    monkeypatch.setattr(wcc, "_model", lambda: model)

    class W(QMainWindow):
        pass
    w = W()
    w.current_project = project
    w.manuscript_editor = None
    w.chat_widget = ChatWidget()
    w.setCentralWidget(w.chat_widget)
    w.turns = []
    w._record_chat_turn = lambda m, t: w.turns.append(t)
    w._navigate_to_passage = lambda cid, text: w.turns.append(f"goto {cid}")

    def apply(actions):
        notes = []
        for tag, data in actions:
            r = ca.update_element(project, data)
            notes.append(f"Updated: {r}" if r else "Couldn't find it")
        return notes, []
    w._apply_chat_actions = apply
    return w


def test_the_chat_check_without_a_model_shows_cards(app, tmp_path, monkeypatch):
    from src.ui import world_check_chat as wcc
    p = _project(tmp_path)
    w = _window(app, p, monkeypatch)
    assert wcc.run_chat(w, {"kind": "world_check", "scope": "manuscript"}, "check it")
    html = w.chat_widget.chat_history.toHtml()
    assert "World check" in w.turns[0] and "With a model chosen for Worldbuilding" in w.turns[0]
    assert "Fix the text" in html and "It's intended" in html and "Talk it through" in html
    assert len(w._world_check["findings"]) >= 4
    w.close()


def test_the_model_pass_fix_the_record_and_undo(app, tmp_path, monkeypatch):
    from PyQt6.QtCore import QUrl
    from src.ui import world_check_chat as wcc
    p = _project(tmp_path)
    model = FakeModel()
    w = _window(app, p, monkeypatch, model)
    monkeypatch.setattr("src.ai.task_model.short", lambda llm: "Stand-in")
    wcc.run_chat(w, {"kind": "world_check", "scope": "manuscript"}, "check it")
    end = time.time() + 15
    while w._world_check.get("job") is not None and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    assert w._world_check.get("job") is None and model.calls >= 1
    i = next(k for k, f in enumerate(w._world_check["findings"]) if f.by_model)
    f = w._world_check["findings"][i]
    assert "Stand-in's note" in w.chat_widget.chat_history.toHtml()
    wardens = p.worldbuilding.factions[0]
    before = wardens.description
    assert wardens.description == before                        # nothing until the click
    w.chat_widget._on_chat_link_clicked(QUrl(f"wcheck:record:{i}"))
    assert wardens.description == "Soldiers of the harbour."
    w.chat_widget._on_chat_link_clicked(QUrl(f"wcheck:undo:{i}"))
    assert wardens.description == before
    w.chat_widget._on_chat_link_clicked(QUrl(f"wcheck:intended:{i}"))
    assert f.key in wc.load_marks(p)
    w.close()


def test_talk_it_through_sends_the_item_into_the_conversation(app, tmp_path, monkeypatch):
    from PyQt6.QtCore import QUrl
    from src.ui import world_check_chat as wcc
    p = _project(tmp_path)
    w = _window(app, p, monkeypatch)
    sent = []
    w.chat_widget.message_sent.connect(lambda m, mode, ins: sent.append(m))
    wcc.run_chat(w, {"kind": "world_check", "scope": "manuscript"}, "check it")
    w.chat_widget._on_chat_link_clicked(QUrl("wcheck:talk:0"))
    assert sent and sent[0].startswith("Let's sort this out:") and "record or the text" in sent[0]
    assert "PRIVATE-NOTE-KEEP-OUT" not in sent[0]
    w.close()


def test_the_suggestion_shows_in_worldbuilding_mode_only(app):
    from src.ui.chat_widget import ChatMode, ChatWidget
    chat = ChatWidget()
    link = chat.world_check_suggestion
    assert not link.isVisibleTo(chat)
    i = next(k for k in range(chat.mode_combo.count())
             if chat.mode_combo.itemData(k) == ChatMode.WORLDBUILDING.value)
    chat.mode_combo.setCurrentIndex(i)
    assert link.isVisibleTo(chat)
