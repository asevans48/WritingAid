"""C.2: the character interview (prompt 5), the AI Assistant's Interview
mode, its ways in, the fact check, Save to their page, the kept interviews
and the rules without a model (T1 to T11). Fake models only."""

import json
import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import character_interview as ci
from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.data import readiness_state as rs
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

EARLIER = ("\"I'll take the tide at six,\" Mara said. \"Don't wait up.\"\n"
           "\"You always say that,\" Jonah said. \"And I always wait.\"\n"
           "\"Then stop,\" Mara said. \"It's a waste of good lamp oil.\"\n"
           "\"I'm not cold,\" Mara said. \"I'm never cold.\"\n"
           "\"Fine,\" Mara said. \"Give it here, then.\"\n"
           "\"There's bread in the tin,\" Mara said. \"Eat it before the mice do.\"\n"
           "Mara was twelve when her brother Ewan drowned off the point.\n")
PIER = ("Mara's hands would not stop shaking. She pressed them flat against the rail.\n"
        "\"Don't,\" Mara said when Jonah touched her shoulder. \"Not now.\"\n")
FIRE = "Mara set the pier alight before dawn and walked home along the shingle.\n"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    monkeypatch.setattr(ct, "downloaded_models", lambda: [])
    monkeypatch.setattr(ct, "choice", lambda: None)          # no model unless a test gives one
    ct.set_session(None)
    pk.set_current(None)
    yield
    ct.set_session(None)
    pk.set_current(None)
    pk.forget()
    cbk.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel", true_story=False, facts=True):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    if true_story:
        pk.set_true_story(p, True)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=EARLIER),
                             Chapter(id="c2", number=2, title="The Pier", content=PIER),
                             Chapter(id="c3", number=3, title="The Fire", content=FIRE)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              personality="guarded, quick to anger", notes="a harbour pilot",
                              physical_description="Mara has grey eyes and a scar on her chin.",
                              secret="she sank the boat herself"),
                    Character(id="j", name="Jonah", character_type="major",
                              notes="gentle, talks too much when nervous")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    if facts:
        def change(data):
            data["ledger"] = {"main": {
                "c1": {"facts": [{"subject": "Mara", "fact": "was twelve when her brother Ewan "
                                  "drowned", "quote": "Mara was twelve when her brother Ewan "
                                  "drowned"}]},
                "c3": {"facts": [{"subject": "Mara", "fact": "set the pier alight",
                                  "quote": "Mara set the pier alight before dawn"}]}}}
        rs.update(p, change)
    pk.set_current(p)
    return p


class FakeLLM:
    model = "mlx-community/Cydonia-24B-v3.1-4bit"
    compact_prompts = False

    def __init__(self, reply="", raises=None, wait=0.0):
        self.reply, self.raises, self.wait = reply, raises, wait
        self.calls = []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.calls.append({"prompt": prompt, "system": system_prompt, **kw})
        if self.wait:
            time.sleep(self.wait)
        if self.raises:
            raise self.raises
        return self.reply(prompt) if callable(self.reply) else self.reply


def _with_model(monkeypatch, llm):
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice(FakeLLM.model, "mlx:" + FakeLLM.model,
                                                        "session"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: llm)


def _chat(app):
    from src.ui.chat_widget import ChatWidget
    chat = ChatWidget()
    chat.resize(420, 760)
    chat.show()
    app.processEvents()
    return chat


def _settle(app, chat, timeout=8.0):
    from src.ui import background
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        background.wait_all(200)
        app.processEvents()
        if chat._interview.get("task") is None:
            break
    for _ in range(3):
        app.processEvents()


def _ask(app, chat, question):
    chat.input_field.setText(question)
    chat._send_message()
    _settle(app, chat)


def _turns(chat):
    return chat._interview["interview"]["turns"]


# ── The prompt ─────────────────────────────────────────────────────────

def test_prompt_five_is_in_the_one_registry_and_built_as_written(tmp_path):
    p5 = cp.PROMPTS["interview"]
    assert (p5.number, p5.piece, p5.temperature, p5.max_tokens, p5.reading) == \
        (5, "C.2", 0.8, 250, False)
    system = cp.interview_system("Mara", "chapter 2, “The Pier”", "guarded", ["Not now."],
                                 "short lines", "Mara: was twelve (Low Tide)")
    assert system.startswith("You are Mara, a character in the writer's story")
    assert "at the end of chapter 2, “The Pier”" in system and "Under 120 words" in system
    for part in ("WHO YOU ARE (the writer's notes): guarded", '- "Not now."',
                 "HOW YOU SOUND (the app's reading, if made): short lines",
                 "WHAT YOU KNOW BY NOW:\nMara: was twelve (Low Tide)"):
        assert part in system
    ooc = cp.interview_ooc_system("Mara", "the book", "guarded", [], "", "(nothing recorded)")
    assert ooc.startswith("Step out of the character. Answer as yourself, briefly")
    assert "Say plainly where you guessed." in ooc and "not read yet" in ooc
    assert cp.is_ooc("ooc: why?") and cp.ooc_question("OOC: why so curt?") == "why so curt?"
    facts = [{"subject": "Mara", "fact": f"fact {i}", "chapter": "c"} for i in range(30)]
    assert len(cp.interview_known(facts, "Mara").splitlines()) == 20
    compact = cp.interview_known(facts, "Mara", compact=True).splitlines()
    assert len(compact) == 10 and compact[-1].startswith("Mara: fact 29")    # the latest
    assert cp.interview_known([], "Mara") == "(nothing recorded)"
    assert cp.starters("Jonah", "The Pier")[2:4] == [
        "What do you think of Jonah?", "Tell me what happened in “The Pier”, as you saw it."]
    assert len(cp.starters()) == 5                                  # blanks it can't fill


def test_the_answer_parser():
    assert cp.parse_interview("[THINK]she'd be curt[/THINK]Mara: \"Not now. Not ever.\"",
                              "Mara") == "Not now. Not ever."
    cut = cp.parse_interview("I want the tide to stop. I want my brother back. And I", "Mara")
    assert cut == "I want the tide to stop. I want my brother back."
    with pytest.raises(cp.Unreadable):
        cp.parse_interview("<think>thinking until the end", "Mara")


def test_the_points_and_what_is_known_by_each(tmp_path):
    p = _project(tmp_path)
    assert ci.points(p, None) == [("end", "the book"), ("c1", "1. Low Tide"),
                                  ("c2", "2. The Pier"), ("c3", "3. The Fire")]
    assert ci.point_words(p, None, "c2") == "chapter 2, “The Pier”"
    assert ci.point_words(p, None, "end") == "the book “The Pier”"
    at_two = [f["fact"] for f in ci.known_facts(p, None, "c2")]
    assert at_two == ["was twelve when her brother Ewan drowned"]
    assert "set the pier alight" in [f["fact"] for f in ci.known_facts(p, None, "end")]


def test_a_later_book_knows_the_earlier_books(tmp_path):
    from src.data import book_order
    from src.models.project import Subproject
    p = _project(tmp_path)
    sp = Subproject(id="b2", name="Ash Road", manuscript=Manuscript(title="Ash Road"))
    sp.manuscript.chapters = [Chapter(id="d1", number=1, title="Road", content="Mara walked.\n")]
    p.subprojects.append(sp)
    p.save_project(p.project_path)
    assert book_order.set_order(p, [None, "b2"])
    facts = [f["fact"] for f in ci.known_facts(p, "b2", "d1")]
    assert "was twelve when her brother Ewan drowned" in facts
    assert "set the pier alight" in facts                 # the whole earlier book
    assert ci.known_facts(p, None, "c2")[-1]["fact"] != "set the pier alight"


# ── With a fake model ──────────────────────────────────────────────────

def test_the_prompt_holds_the_card_the_lines_and_only_facts_up_to_the_point(app, tmp_path,
                                                                           monkeypatch):
    from src.ui import interview_chat
    p = _project(tmp_path)
    llm = FakeLLM("I keep the tide in my head. Always have.")
    _with_model(monkeypatch, llm)
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0], None, "c2")
        assert chat.get_current_mode() == "interview"
        assert chat._interview_panel.widget.isVisible()
        assert chat._interview_panel.point.currentText() == "2. The Pier"
        assert "Answers are the model's guess" in chat.mode_description.text()
        _ask(app, chat, "What do you want most?")
        call = llm.calls[-1]
        assert call["prompt"] == "What do you want most?" and call["temperature"] == 0.8
        assert call["max_tokens"] == 250 and call["task_type"] == "character_interview"
        system = call["system"]
        assert system.startswith("You are Mara")
        assert "at the end of chapter 2, “The Pier”" in system
        assert "guarded, quick to anger" in system and "a harbour pilot" in system
        assert "sank the boat" not in system                        # never the secret
        assert '"Then stop,"' in system or '- "Then stop,' in system or "Then stop" in system
        assert "was twelve when her brother Ewan drowned (Low Tide)" in system
        assert "set the pier alight" not in system                  # the planted later fact
        turn = _turns(chat)[0]
        assert turn["answer"] == "I keep the tide in my head. Always have."
        assert turn["short"] == "Cydonia 24B" and not turn["against"]
        html = interview_chat.html(chat)
        assert "Save to their page" in html and "Copy" in html and "Cydonia 24B's guess" in html
        # The next question carries the conversation; OOC uses the other prompt.
        _ask(app, chat, "OOC: why so short?")
        call = llm.calls[-1]
        assert call["prompt"] == "why so short?"
        assert call["system"].startswith("Step out of the character")
        assert "was twelve when her brother Ewan drowned" in call["system"]
        assert call["conversation_history"] == [
            {"role": "user", "content": "What do you want most?"},
            {"role": "assistant", "content": "I keep the tide in my head. Always have."}]
        assert "out of character" in interview_chat.html(chat)
        _ask(app, chat, "And Jonah?")
        assert all(m["content"] != "why so short?" for m in llm.calls[-1]["conversation_history"])
        kept = ci.stored(p, "m")
        assert len(kept) == 1 and len(kept[0]["turns"]) == 3 and kept[0]["point"] == "c2"
    finally:
        chat.close()


def test_a_contradiction_with_a_stored_fact_is_marked_and_an_answer_with_none_is_not(
        app, tmp_path, monkeypatch):
    from src.ui import interview_chat
    p = _project(tmp_path)
    replies = iter(["I was nine when my brother drowned. I don't speak of it.",
                    "I was twelve. Ewan went under by the point and my brother never came up.",
                    "My eyes are green, like the harbour.",
                    "I set nothing alight. Not yet."])
    _with_model(monkeypatch, FakeLLM(lambda _p: next(replies)))
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0], None, "c2")
        _ask(app, chat, "How old were you when he drowned?")
        hit = _turns(chat)[0]["against"]
        assert len(hit) == 1 and hit[0]["differs"] == ["number"]
        assert cp.against_line(hit[0]) == ("this goes against: Mara: was twelve when her "
                                           "brother Ewan drowned (Low Tide)")
        assert "⚠ this goes against: Mara: was twelve" in interview_chat.html(chat)
        _ask(app, chat, "Tell me again.")
        assert _turns(chat)[1]["against"] == []
        _ask(app, chat, "Your eyes?")
        assert _turns(chat)[2]["against"] == []          # a colour is not a name or a number
        _ask(app, chat, "The pier?")
        assert _turns(chat)[3]["against"] == []          # a later fact is not checked against
    finally:
        chat.close()
    assert cp.fact_check("I grew up in Harrowgate, by the docks.",
                         [{"subject": "Mara", "fact": "grew up in Saltmarsh"}], "Mara")
    assert not cp.fact_check("Saltmarsh was home. I grew up there.",
                             [{"subject": "Mara", "fact": "grew up in Saltmarsh"}], "Mara")


def _project_json(p):
    data = json.loads(Path(p.project_path).read_text(encoding="utf-8"))
    return data


class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 28, 9, 0, 0)


def test_save_to_their_page_writes_only_the_notes_field(app, tmp_path, monkeypatch):
    import src.models.project as model
    from src.ai import story_memory
    from src.ui import interview_chat
    monkeypatch.setattr(model, "datetime", Frozen)
    p = _project(tmp_path)
    story_memory.add(p, "Tobin doesn't know about the schedule.")
    p.save_project(p.project_path)
    q = WriterProject.load_project(p.project_path)          # one open-and-save first
    q.save_project(p.project_path)
    q = WriterProject.load_project(p.project_path)
    folder = Path(p.project_path).parent
    chapters_before = {f.name: f.read_bytes() for f in folder.rglob("*.md")}
    before = _project_json(q)
    ledger_before = rs.load(q).get("ledger")
    _with_model(monkeypatch, FakeLLM("I want the tide to stop. I want my brother back."))
    chat = _chat(app)
    try:
        interview_chat.start(chat, q, q.characters[0])
        _ask(app, chat, "What do you want most?")
        assert interview_chat.on_link(chat, "iv:save:0")
        assert not interview_chat.save(chat, 0)                      # once
        mara = q.characters[0]
        assert mara.notes.startswith("a harbour pilot\n\n[From an interview, ")
        assert "Cydonia 24B: “What do you want most?”]\nI want the tide to stop." in mara.notes
        assert "Saved to their page" in interview_chat.html(chat)
        q.save_project(p.project_path)
        after = _project_json(q)
        notes_before = before["characters"][0].pop("notes")
        notes_after = after["characters"][0].pop("notes")
        assert notes_after.startswith(notes_before) and notes_after != notes_before
        assert after == before                                       # nothing else in the file
        assert {f.name: f.read_bytes() for f in folder.rglob("*.md")} == chapters_before
        assert rs.load(q).get("ledger") == ledger_before
        assert [e.text for e in q.story_memory] == ["Tobin doesn't know about the schedule."]
        # Copy puts the answer on the clipboard.
        assert interview_chat.on_link(chat, "iv:copy:0")
        assert app.clipboard().text() == "I want the tide to stop. I want my brother back."
    finally:
        chat.close()


def test_saving_shows_on_the_characters_page_and_marks_the_project_changed(app, tmp_path,
                                                                          monkeypatch):
    from PyQt6.QtWidgets import QMainWindow, QSplitter
    from src.ui import interview_chat
    from src.ui.characters_widget import CharactersWidget
    from src.ui.chat_widget import ChatWidget
    p = _project(tmp_path)
    llm = FakeLLM("Not now.")
    _with_model(monkeypatch, llm)
    win = QMainWindow()
    split = QSplitter()
    win.characters_widget = CharactersWidget()
    win.characters_widget.set_project(p)
    win.characters_widget.load_data(p.characters)
    win.chat_widget = ChatWidget()
    win.current_project = p
    split.addWidget(win.characters_widget)
    split.addWidget(win.chat_widget)
    win.setCentralWidget(split)
    win.resize(1440, 900)
    win.show()
    changed = []
    win.characters_widget.content_changed.connect(lambda: changed.append(1))
    try:
        win.characters_widget.character_list.setCurrentRow(0)
        page = win.characters_widget.current_character_widget
        assert page.interview_btn.text() == "🎤 Interview…" and page.interview_btn.isVisible()
        page.notes_edit.setPlainText("a harbour pilot; typed just now")
        page.interview_btn.click()                                    # a way in
        app.processEvents()
        chat = win.chat_widget
        assert chat.get_current_mode() == "interview"
        assert chat._interview_panel.who.text() == "🎤 Mara ▾"
        _ask(app, chat, "Well?")
        assert "typed just now" in llm.calls[-1]["system"]           # the notes as typed
        interview_chat.save(chat, 0)
        assert "[From an interview" in page.notes_edit.toPlainText()
        assert changed
        page.save_to_model()                                         # the box keeps it
        assert "[From an interview" in p.characters[0].notes
    finally:
        win.close()


# ── Without a model, and when the model fails ──────────────────────────

def test_without_a_model_the_plain_line_and_their_notes_and_nothing_is_stored(app, tmp_path):
    from src.ui import interview_chat
    p = _project(tmp_path)
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0])
        html = interview_chat.html(chat)
        assert ("An interview needs a model: choose one in Settings ▸ Character, or Change… "
                "here.") in html
        assert "Your notes on Mara:" in html and "a harbour pilot" in html
        assert "Their lines:" in html and "sank the boat" not in html
        assert chat._interview_panel.model.text() == "Model: none"
        _ask(app, chat, "What do you want most?")
        assert _turns(chat)[0]["plain"] and "needs a model" in interview_chat.html(chat)
        assert ci.KEY not in rs.load(p)
        assert p.characters[0].notes == "a harbour pilot"
    finally:
        chat.close()


@pytest.mark.parametrize("failure", ["raises", "nonsense", "timeout", "unbuilt", "error_text"])
def test_a_failed_model_gives_the_plain_line_with_one_sentence_why(app, tmp_path, monkeypatch,
                                                                    failure):
    from src.ui import interview_chat
    p = _project(tmp_path)
    llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
           "nonsense": FakeLLM("<think>and then it never stopped thinking"),
           "timeout": FakeLLM("Not now.", wait=2.5),
           "unbuilt": None,
           "error_text": FakeLLM("Error generating text: connection reset")}[failure]
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice(FakeLLM.model, "mlx:x", "session"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "LINE_LIMIT_S", 1)
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0])
        chat.input_field.setText("What do you want most?")
        chat._send_message()
        end = time.monotonic() + 8
        while time.monotonic() < end and chat._interview.get("task") is not None:
            app.processEvents()
            time.sleep(0.05)
        _settle(app, chat)
        turn = _turns(chat)[0]
        assert turn["failed"]
        words = {"raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read",
                 "timeout": "didn't answer in time",
                 "unbuilt": "Here is what the app can show without it",
                 "error_text": "couldn't answer (connection reset)"}[failure]
        assert words in turn["notice"]
        html = interview_chat.html(chat)
        assert "Try again" in html and "Change…" in html and "Your notes on Mara" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(_turns(chat)) == 1 and not _turns(chat)[0].get("answer")   # late: dropped
        assert ci.KEY not in rs.load(p)
        if failure == "raises":                       # Try again asks the same question
            monkeypatch.setattr(ct, "build_llm", lambda chosen: FakeLLM("Not now."))
            interview_chat.on_link(chat, "iv:retry")
            _settle(app, chat)
            assert [t.get("answer") for t in _turns(chat)] == ["Not now."]
    finally:
        chat.close()


def test_one_answer_at_a_time_and_cancel(app, tmp_path, monkeypatch):
    from src.ui import background, interview_chat
    p = _project(tmp_path)
    _with_model(monkeypatch, FakeLLM("Not now.", wait=1.0))
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0])
        chat.input_field.setText("One?")
        chat._send_message()
        assert "Mara is answering (Cydonia 24B)" in interview_chat.html(chat)
        chat.input_field.setText("Two?")
        chat._send_message()
        assert "One answer at a time" in interview_chat.html(chat)
        interview_chat.on_link(chat, "iv:cancel")
        assert chat._interview["task"] is None and _turns(chat) == []
        assert "Cancelled." in interview_chat.html(chat)
        background.wait_all(5000)
        app.processEvents()
        assert _turns(chat) == [] and ci.KEY not in rs.load(p)
    finally:
        chat.close()


# ── Kept interviews ────────────────────────────────────────────────────

def _interview(p, n):
    iv = ci.new(p.characters[0], None, "end", "the book")
    iv["turns"] = [{"question": f"Question {n}?", "answer": "Not now.", "short": "Cydonia 24B"}]
    return iv


def test_twenty_one_interviews_keep_twenty_after_asking(app, tmp_path, monkeypatch):
    from src.ui import interview_chat
    p = _project(tmp_path)
    for n in range(20):
        assert ci.keep(p, _interview(p, n))
    assert len(ci.stored(p, "m")) == 20
    extra = _interview(p, 20)
    assert ci.would_drop(p, extra) == 1 and not ci.keep(p, extra, allow_drop=False)
    asked = []
    monkeypatch.setattr(interview_chat, "_ask_to_drop",
                        lambda chat, n, name: asked.append((n, name)) or True)
    _with_model(monkeypatch, FakeLLM("Not now."))
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0])
        _ask(app, chat, "The newest?")
        _ask(app, chat, "And again?")
        assert asked == [(1, "Mara")]                                 # asked once
        kept = ci.stored(p, "m")
        assert len(kept) == 20 and kept[0]["turns"][0]["question"] == "The newest?"
        assert len(kept[0]["turns"]) == 2
        assert all(k["turns"][0]["question"] != "Question 0?" for k in kept)   # the oldest went
        # Declining keeps the twenty as they are.
        monkeypatch.setattr(interview_chat, "_ask_to_drop", lambda chat, n, name: False)
        interview_chat.start(chat, p, p.characters[0])
        _ask(app, chat, "Declined?")
        assert [k["turns"][0]["question"] for k in ci.stored(p, "m")][0] == "The newest?"
        assert "Not kept" in interview_chat.html(chat)
    finally:
        chat.close()


def test_reopen_and_delete_after_asking(app, tmp_path, monkeypatch):
    from src.ui import interview_chat
    p = _project(tmp_path)
    old = _interview(p, 1)
    ci.keep(p, old)
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0])
        panel = chat._interview_panel
        assert panel.kept.isVisible()
        panel._fill_kept()
        entry = panel.kept_menu.actions()[0]
        assert "the book" in entry.text() and "Question 1?" in entry.text()
        assert [a.text() for a in entry.menu().actions()] == ["Reopen", "Delete…"]
        interview_chat.reopen(chat, ci.stored(p, "m")[0])
        assert "Question 1?" in interview_chat.html(chat)
        monkeypatch.setattr(interview_chat, "_confirm", lambda *a: False)
        assert not interview_chat.delete(chat, ci.stored(p, "m")[0])
        assert len(ci.stored(p, "m")) == 1                            # asked, and kept
        monkeypatch.setattr(interview_chat, "_confirm", lambda *a: True)
        assert interview_chat.delete(chat, ci.stored(p, "m")[0])
        assert ci.stored(p, "m") == [] and "Question 1?" not in interview_chat.html(chat)
        assert not panel.kept.isVisible()
    finally:
        chat.close()


def test_changing_the_point_starts_a_new_interview(app, tmp_path, monkeypatch):
    from src.ui import interview_chat
    p = _project(tmp_path)
    _with_model(monkeypatch, FakeLLM("Not now."))
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0])
        _ask(app, chat, "First?")
        first = chat._interview["interview"]["id"]
        panel = chat._interview_panel
        panel.point.setCurrentIndex(panel.point.findData("c1"))
        app.processEvents()
        iv = chat._interview["interview"]
        assert iv["id"] != first and iv["point"] == "c1" and iv["turns"] == []
        assert len(ci.stored(p, "m")) == 1                            # the first stays kept
    finally:
        chat.close()


# ── Ways in, and a true story ──────────────────────────────────────────

def test_the_tests_tab_interview_menu_lists_the_characters_and_opens_the_chat(app, tmp_path):
    from PyQt6.QtWidgets import QMainWindow, QSplitter
    from src.ui.chat_widget import ChatWidget
    from src.ui.manuscript_editor import ChapterEditor
    p = _project(tmp_path)
    win = QMainWindow()
    split = QSplitter()
    ed = ChapterEditor(p.manuscript.chapters[1], project=p)
    win.chat_widget = ChatWidget()
    win.current_project = p
    split.addWidget(ed)
    split.addWidget(win.chat_widget)
    win.setCentralWidget(split)
    win.resize(1440, 900)
    win.show()
    try:
        line = ed.write_ribbon.line               # E.3: a menu, read from the page
        line.fill("Tests")
        shown = [a.text() for a in line.menus["Tests"].actions()]
        app.processEvents()
        row = ed.tests_row
        assert row.interview.isEnabled() and "🎤 Interview" in shown
        assert row.interview.toolTip().startswith("Interview:")
        row._fill_interview_menu()
        names = [a.text() for a in row.interview_menu.actions()]
        assert names == ["Mara", "Jonah"]
        row.interview_menu.actions()[1].trigger()
        app.processEvents()
        chat = win.chat_widget
        assert chat.get_current_mode() == "interview"
        assert chat._interview_panel.who.text() == "🎤 Jonah ▾"
        assert chat.mode_combo.currentText() == "Interview"
        chat.more_btn.menu().aboutToShow.emit()                       # E.5: its entry, in More ▾
        assert "📌 Remember" not in [a.text() for a in chat.more_btn.menu().actions()]
        chat.set_mode("general")                                      # nothing went to story memory
        chat.more_btn.menu().aboutToShow.emit()
        assert "📌 Remember" in [a.text() for a in chat.more_btn.menu().actions()] and not chat._interview_panel.widget.isVisible()
    finally:
        win.close()


def test_a_true_story_has_no_interview(app, tmp_path):
    from src.ui import interview_chat
    from src.ui.characters_widget import CharacterWidget
    from src.ui.manuscript_editor import ChapterEditor
    p = _project(tmp_path, kind="journalism")
    ed = ChapterEditor(p.manuscript.chapters[1], project=p)
    ed.show()
    try:
        line = ed.write_ribbon.line               # E.3: a menu, read from the page
        line.fill("Tests")
        shown = [a.text() for a in line.menus["Tests"].actions()]
        assert ed.tests_row.interview.isHidden() and "🎤 Interview" not in shown
        assert ed.tests_row.hidden_why.text() in shown
    finally:
        ed.close()
    page = CharacterWidget(p.characters[0], project=p)
    assert page.interview_btn.isHidden()
    page.close()
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0])
        assert ct.TRUE_STORY in interview_chat.html(chat)
        _ask(app, chat, "Who are you?")
        assert chat._interview["interview"]["turns"] == []
    finally:
        chat.close()


def test_choosing_interview_in_the_mode_list_asks_who(app, tmp_path):
    from src.ui import interview_chat
    p = _project(tmp_path)
    chat = _chat(app)
    chat.current_project = p                       # the window's project (a stand-in)
    try:
        chat.set_mode("interview")
        html = interview_chat.html(chat)
        assert "Choose who to interview" in html and "iv:who:m" in html
        assert chat._interview_panel.who.text() == "🎤 Choose a character ▾"
        interview_chat.on_link(chat, "iv:who:j")
        assert chat._interview_panel.who.text() == "🎤 Jonah ▾"
        assert "Start with" not in interview_chat.html(chat)          # no model: the plain line
    finally:
        chat.close()


def test_the_panel_fits_a_narrow_assistant_and_150_percent(app, tmp_path):
    from PyQt6.QtGui import QFont
    from src.ui import interview_chat
    p = _project(tmp_path)
    chat = _chat(app)
    try:
        interview_chat.start(chat, p, p.characters[0], None, "c2")
        panel = chat._interview_panel
        for width, scale in ((300, 1.0), (360, 1.5)):
            font = QFont(app.font())
            font.setPointSizeF(app.font().pointSizeF() * scale)
            chat.setFont(font)
            chat.resize(width, 600)
            for _ in range(4):
                app.processEvents()
            for w in (panel.who, panel.point, panel.change):
                assert w.isVisible() and w.geometry().right() <= panel.widget.width() + 1
            assert panel.widget.height() < 160
            assert chat.chat_history.height() > 120                  # the conversation keeps room
    finally:
        chat.close()


# ── Nothing changes for a project from before ──────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_opens_shows_the_interview_and_saves_unchanged(app, tmp_path,
                                                                             kind, monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.ui import interview_chat
    from src.ui.characters_widget import CharacterWidget
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path
    chat = _chat(app)

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        if q.characters:
            CharacterWidget(q.characters[0], project=q).close()
            interview_chat.start(chat, q, q.characters[0])
            chat.input_field.setText("Who are you?")
            chat._send_message()                                      # no model: plain
        q.save_project(path)
        pk.set_current(None)

    def files():
        return {k: v for k, v in _files(folder).items()
                if "backup_" not in k and "companion_state" not in k}
    try:
        round_trip()
        before = files()
        round_trip()
        assert files() == before
    finally:
        chat.close()


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui import interview_chat
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    chat = _chat(app)
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            if q.characters:
                interview_chat.start(chat, q, q.characters[0])
            q.save_project(str(path))
            return q
        round_trip()
        first = path.read_bytes()
        q = round_trip()
        assert path.read_bytes() == first
        assert ci.KEY not in rs.load(q)
    finally:
        chat.close()
        shutil.rmtree(d, ignore_errors=True)


def test_the_safety_check_reports_the_kept_interviews(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    assert cps._interviews_line(p) == ""
    ci.keep(p, _interview(p, 1))
    ci.keep(p, _interview(p, 2))
    assert cps._interviews_line(p) == "Interviews: 2 kept for 1 character(s), 2 answer(s)"
