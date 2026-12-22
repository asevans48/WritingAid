"""C.9: Who knows what, and what they assume. The facts up to this chapter
(never a later one) and who was there; the scan's Speaks of it (a note, none
after the writer's note that they were told, none for a speaker who was
there or was told on the page); ＋ Note who knows… (one story-memory entry,
nothing else); prompt 13 with a fake model (in its own module, registered in
the one registry; the cards, the facts with who was there, the notes and the
chapter by scene, nothing private; parsed; a fact with no list match and no
quote dropped and counted); every tier (T1 to T11); 🎬 Scene ▾ below its
line; a character's page; C.2's interview narrowed; the scorer; a project
from before. Fake models only: no model is loaded.
"""

import os
import shutil
import sys
import time
from datetime import datetime
from html import unescape
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import prompts_knows as pk13
from src.ai import who_knows as wk
from src.data import check_outcomes as co
from src.data import readiness_state as rs
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

LOW = ("Mara mended the nets on the pier while Jonah watched the boats.\n"
       "\"The tide turns at six,\" Mara said.\n"
       "***\n"
       "Jonah climbed to the attic alone. He found the letter in the bottom drawer of the "
       "captain's desk, and read it twice.\n")
PIER = ("Mara met Jonah at the end of the pier.\n"
        "\"The letter was hidden in the bottom drawer of the captain's desk,\" Mara said.\n"
        "\"Who told you?\" Jonah asked. \"The letter was in the bottom drawer of the "
        "captain's desk, yes.\"\n")
FIRE = "Mara set the pier alight before dawn and walked home along the shingle.\n"
FACTS = {"main": {
    "c1": {"facts": [{"subject": "letter",
                      "fact": "was hidden in the bottom drawer of the captain's desk",
                      "quote": "He found the letter in the bottom drawer of the captain's desk"},
                     {"subject": "Mara", "fact": "mends the nets on the pier",
                      "quote": "Mara mended the nets on the pier"}]},
    "c3": {"facts": [{"subject": "Mara", "fact": "set the pier alight",
                      "quote": "Mara set the pier alight before dawn"}]}}}
REPLY = ("[THINK]letter[/THINK]\n"
         "CHARACTER: Mara\n"
         "KNOWS: the letter was hidden in the bottom drawer of the captain's desk | \"The letter "
         "was hidden in the bottom drawer\" [1]\n"
         "KNOWS: Mara mends the nets on the pier | FROM BEFORE\n"
         "KNOWS: the moon is made of cheese | FROM BEFORE\n"
         "DOESN’T KNOW: who sold the boat to the hotel | not told\n"
         "ASSUMES: the letter is still in the captain's desk | \"Mara met Jonah\" [1] | FALSE\n"
         "ASSUMES: Jonah blames her for the storm | \"Who told you?\" [1] | OPEN\n"
         "ASSUMES: the tide will turn | \"words that are nowhere\" [1] | TRUE\n"
         "TOO SOON: \"The letter was hidden in the bottom drawer of the captain's desk\" [1] | "
         "she was not in the attic\n"
         "END\n"
         "CHARACTER: Jonah\n"
         "KNOWS: the letter in the bottom drawer of the captain's desk | FROM BEFORE\n"
         "TOO SOON: NONE\n"
         "END\n"
         "IRONY: Mara | the reader knows Jonah read the letter twice\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    monkeypatch.setattr(ct, "downloaded_models", lambda: [])
    monkeypatch.setattr(ct, "choice", lambda: None)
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


def _project(tmp_path, kind="novel", facts=True, pier=PIER):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=LOW),
                             Chapter(id="c2", number=2, title="The Pier", content=pier),
                             Chapter(id="c3", number=3, title="The Fire", content=FIRE)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="a harbour pilot", secret="she sank the boat herself"),
                    Character(id="j", name="Jonah", character_type="major", notes="her brother")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    if facts:
        rs.update(p, lambda data: data.update(ledger=FACTS))
    pk.set_current(p)
    return p


def _chapter(p):
    return p.manuscript.chapters[1]


def _passage(p):
    return wk.chapter_passage(p, PIER, "The Pier")


def _editor(app, p, chapter=1):
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(p.manuscript.chapters[chapter], project=p)
    ed.resize(1440, 900)
    ed.show()
    app.processEvents()
    return ed


def _settle(app, ed=None, timeout=10.0):
    from src.ui import background
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        background.wait_all(200)
        app.processEvents()
        row = getattr(ed, "tests_row", None) if ed is not None else None
        if row is None or row.task is None:
            break
    for _ in range(3):
        app.processEvents()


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
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice(llm.model, "mlx:" + llm.model, "session"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: llm)


# ── The module pattern: one registry ───────────────────────────────────

def test_prompt_13_is_in_the_one_registry_from_its_own_module():
    p = cp.PROMPTS["knows"]
    assert (p.number, p.piece, p.temperature, p.max_tokens, p.reading) == (13, "C.9", 0.2, 700,
                                                                           True)
    assert "prompts_knows" in cp.PROMPT_MODULES and pk13.cp is cp
    assert ct.RUNNERS[ct.KNOWS] is ct.model_knows and ct.NOTES[ct.KNOWS] == "knows"
    assert ct.KNOWS not in ct.PASSAGE_KINDS                         # it reads people
    assert ct.TITLES[ct.KNOWS] == "Who knows what"
    from src.data import answer_scores
    assert answer_scores.label(f"model:knows|{FakeLLM.model}").startswith(
        "The model's “too soon” notes")
    assert answer_scores.label("model:knows|scan").startswith("The scan's “too soon” notes")


# ── The facts, and who was there ───────────────────────────────────────

def test_only_this_chapters_facts_and_earlier_ones_and_who_was_there(tmp_path):
    p = _project(tmp_path)
    facts = wk.facts_up_to(p, _chapter(p), PIER)
    assert [f["fact"] for f in facts] == ["was hidden in the bottom drawer of the captain's desk",
                                          "mends the nets on the pier"]
    assert all("alight" not in f["fact"] for f in facts)            # the later chapter's
    letter, nets = facts
    assert letter["there"] == ["Jonah"] and letter["scene"] == 2     # the attic, alone
    assert nets["there"] == ["Mara", "Jonah"] and nets["scene"] == 1
    assert letter["label"] == "chapter 1" and not letter["here"]
    assert letter["text"] == "letter was hidden in the bottom drawer of the captain's desk"
    # The interview's narrowing (C.2): Mara was not there for the letter.
    from src.ai import character_interview as ci
    known = ci.known_facts(p, None, "c2")
    assert [f["fact"] for f in wk.known_to(p, "Mara", known)] == ["mends the nets on the pier"]
    assert len(wk.known_to(p, "Jonah", known)) == 2


def test_the_card_and_the_prompt_never_hold_a_later_fact(tmp_path):
    p = _project(tmp_path)
    res = wk.plain_knows(p, _passage(p), _chapter(p), text=PIER)
    assert "alight" not in str(res)
    llm = FakeLLM(REPLY)
    wk.model_knows(llm, p, _passage(p), _chapter(p), text=PIER)
    assert "alight" not in llm.calls[0]["prompt"]


# ── The scan: Speaks of it ─────────────────────────────────────────────

def test_a_line_stating_a_fact_its_speaker_was_not_there_for_gives_the_note(tmp_path):
    p = _project(tmp_path)
    res = wk.plain_knows(p, _passage(p), _chapter(p), text=PIER)
    assert res["by"] == ct.SCAN and res["kind"] == "knows" and res["what"] == "the whole chapter"
    mara, jonah = res["people"]
    assert mara["name"] == "Mara" and mara["may"] == [1] and mara["wasnt"] == [0]
    assert jonah["may"] == [0, 1] and jonah["wasnt"] == []
    (note,) = res["items"]                                            # Jonah was there: none
    assert note["name"] == "Mara" and note["field"] == "speaks" and note["fi"] == 0
    assert PIER[note["start"]:note["end"]].startswith("The letter was hidden in the bottom")
    assert mara["speaks"] == [0] and jonah["speaks"] == []
    assert wk.speaks_line("Mara", res["facts"][0]) == (
        "Mara speaks of “letter was hidden in the bottom drawer of the captain's desk” but "
        "wasn't in the scene where it came out (chapter 1). Was Mara told?")


def test_a_note_that_they_were_told_answers_it_and_one_that_they_dont_know_does_not(tmp_path):
    from src.ai import story_memory
    p = _project(tmp_path)
    story_memory.add(p, "Mara doesn't know about the letter in the captain's desk")
    res = wk.plain_knows(p, _passage(p), _chapter(p), text=PIER)
    assert len(res["items"]) == 1                                     # a negative note: still asks
    story_memory.add(p, "Mara was told about the letter by Jonah, off the page")
    res = wk.plain_knows(p, _passage(p), _chapter(p), text=PIER)
    assert res["items"] == []
    assert res["people"][0]["told"] == [0] and res["people"][0]["wasnt"] == []
    from src.ai import character_interview as ci
    assert len(wk.known_to(p, "Mara", ci.known_facts(p, None, "c2"))) == 2


def test_told_on_the_page_in_a_scene_they_are_in_gives_no_note(tmp_path):
    told = ("Mara met Jonah at the end of the pier.\n"
            "\"The letter was in the bottom drawer of the captain's desk,\" Jonah said. "
            "\"I found it.\"\n"
            "\"The letter was hidden in the bottom drawer of the captain's desk,\" Mara said "
            "slowly.\n")
    p = _project(tmp_path, pier=told)
    res = wk.plain_knows(p, wk.chapter_passage(p, told, "The Pier"), _chapter(p), text=told)
    assert res["items"] == []


def test_below_two_in_five_the_card_lays_out_the_material_with_no_scan(tmp_path, monkeypatch):
    monkeypatch.setattr(pk13, "KNOWS_SCAN_SCORE", {"found": 1, "planted": 6, "false": 0,
                                                   "projects": 3})
    p = _project(tmp_path)
    res = wk.plain_knows(p, _passage(p), _chapter(p), text=PIER)
    assert res["by"] == ct.NOTES_BY and res["items"] == [] and res["scan"] == "off"
    assert res["people"][0]["wasnt"] == [0]
    assert "not shown (below two in five)" in pk13.knows_scan_figure()


# ── Prompt 13 with a fake model ────────────────────────────────────────

def test_prompt_13_holds_the_cards_facts_notes_and_scenes_and_nothing_private(tmp_path):
    from src.ai import story_memory
    p = _project(tmp_path)
    story_memory.add(p, "Jonah never told anyone about the attic")
    story_memory.add(p, "The pier burns in chapter 3")                # a later chapter: left out
    story_memory.add(p, "Tobin keeps the harbour accounts")            # names no carded one
    llm = FakeLLM(REPLY)
    res = wk.model_knows(llm, p, _passage(p), _chapter(p), text=PIER)
    call = llm.calls[0]
    assert call["system"].startswith(pk13.KNOWS_SYSTEM) and call["temperature"] == 0.2
    assert call["max_tokens"] == 700 and call["task_type"] == "character_knows"
    prompt = call["prompt"]
    assert "- Mara (protagonist): a harbour pilot" in prompt and "- Jonah (major)" in prompt
    assert ("- letter was hidden in the bottom drawer of the captain's desk (chapter 1; there: "
            "Jonah)") in prompt
    assert "- Mara: mends the nets on the pier (chapter 1; there: Mara, Jonah)" in prompt
    assert "- Jonah never told anyone about the attic" in prompt
    assert "pier burns" not in prompt and "Tobin" not in prompt
    assert "[scene 1] Mara met Jonah at the end of the pier." in prompt
    assert "IRONY:" in prompt and "up to 5 each" in prompt
    assert "she sank the boat" not in prompt and "alight" not in prompt
    # The answer, parsed and checked
    assert res["by"] == ct.MODEL and res["unmatched"] == 2 and res["dropped"] == 1
    mara, jonah = res["people"]
    assert [k["fi"] for k in mara["knows"]] == [0, 1] and mara["knows"][1]["before"]
    item = res["items"][mara["knows"][0]["item"]]
    assert PIER[item["start"]:item["end"]] == "The letter was hidden in the bottom drawer"
    assert mara["doesnt"] == []                                       # not one of the facts
    false, open_ = mara["assumes"]
    assert false["truth"] == "FALSE" and false["fi"] == 0 and false["about"] == ""
    assert open_["truth"] == "OPEN" and open_["about"] == "Jonah"
    (soon,) = mara["too_soon"]
    assert res["items"][soon["item"]]["field"] == "too_soon"
    assert soon["what"] == "she was not in the attic"
    assert jonah["too_soon"] == [] and jonah["knows"][0]["fi"] == 0
    assert res["irony"] == [{"name": "Mara", "what": "the reader knows Jonah read the letter "
                                                     "twice"}]


def test_the_compact_prompt_and_the_parser_on_partial_and_broken_replies(tmp_path):
    facts = [{"text": "letter was hidden in the desk", "label": "chapter 1", "there": [],
              "subject": "letter", "fact": "was hidden in the desk"}]
    system, user = pk13.knows_prompt("- Mara (protagonist): x", facts, [], ["word " * 700], True)
    assert "IRONY" not in user and "up to 3 each" in user
    assert "(chapter 1; there: no one named)" in user and "(none)" in user
    assert user.count("word") < 620                                   # cut to 600 words
    text = "Mara read it. \"Where is the letter?\" Mara asked."
    spans = [(0, len(text))]
    got = pk13.parse_knows("**CHARACTER:** Mara\nKNOWS: the letter in the desk | FROM BEFORE\n"
                           "KNOWS: a | FROM BEFORE\nKNOWS: b | FROM BEFORE\n"
                           "KNOWS: the letter hidden desk | FROM BEFORE\n"
                           "DOES NOT KNOW: the letter was hidden | not there\n",
                           text, spans, ["Mara"], facts, compact=True)
    (mara,) = got["characters"]
    assert len(mara["knows"]) == 2 and got["unmatched"] == 2           # at most 3 in all
    assert mara["doesnt"][0]["why"] == "not there"
    # Cydonia's way of writing it: "[scene 1]", "[chapter 1] FROM BEFORE".
    got = pk13.parse_knows("CHARACTER: Mara\nKNOWS: the letter hidden desk | \"Where is the "
                           "letter?\" [scene 1]\nKNOWS: the letter was hidden in the desk | "
                           "\"letter was hidden in the desk\" [chapter 1] FROM BEFORE\n"
                           "TOO SOON: \"Where is the letter?\" [scene 1] | too soon\nEND",
                           text, spans, ["Mara"], facts, compact=True)
    (mara,) = got["characters"]
    assert got["dropped"] == 0 and mara["knows"][0]["quote"] == "Where is the letter?"
    assert mara["knows"][1]["before"] and mara["knows"][1]["quote"] == ""
    assert mara["too_soon"][0]["quote"] == "Where is the letter?"
    for broken in ("Mara knows about the letter.", "KNOWS: the letter | FROM BEFORE", "",
                   "CHARACTER: Someone Else\nKNOWS: x\nEND"):
        with pytest.raises(cp.Unreadable):
            pk13.parse_knows(broken, text, spans, ["Mara"], facts)


# ── On screen, in every tier ───────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout"])
def test_every_tier_without_a_working_model_gives_the_plain_card_and_stores_nothing(
        app, tmp_path, monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("Mara knows a lot, I think."),
               "timeout": FakeLLM(REPLY, wait=2.5)}[failure]
        _with_model(monkeypatch, llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        tests_tab.run(ed, ct.KNOWS)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["kind"] == "knows" and res["by"] == ct.SCAN
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time"}
        assert words[failure] in res["notice"]
        html = unescape(panel.tests_label.text())
        assert "<b>Who knows what</b> · the whole chapter from “The Pier” · <b>Scan</b>" in html
        assert "Reads the whole chapter, whatever is highlighted." in html
        assert "May know (was there): </span>Mara: mends the nets on the pier" in html
        assert "Wasn't there: </span>letter was hidden" in html and "there: Jonah" in html
        assert "Speaks of it: “The letter was hidden" in html and "Was Mara told?" in html
        assert ":meant'" in html and "＋ Note who knows…" in html
        assert wk.SCAN_CANNOT in html and pk13.knows_scan_figure() in html
        assert "she sank the boat" not in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []      # T9
    finally:
        ed.close()


def test_with_no_facts_the_card_says_where_they_come_from_and_shows_notes_and_the_button(
        app, tmp_path):
    from src.ai import story_memory
    from src.ui import tests_tab
    p = _project(tmp_path, facts=False)
    story_memory.add(p, "Mara was told about the letter by Jonah")
    ed = _editor(app, p)
    try:
        res = tests_tab.run(ed, ct.KNOWS)
        assert res["by"] == ct.NOTES_BY and res["none_facts"] and res["items"] == []
        html = unescape(ed.companion.panel.tests_label.text())
        assert wk.NO_FACTS in html and "<b>Your notes</b>" in html
        assert "Your notes: </span>“Mara was told about the letter by Jonah”" in html
        assert "＋ Note who knows…" in html and "<b>Mara</b>" in html
    finally:
        ed.close()


def test_note_who_knows_writes_one_story_memory_entry_and_nothing_else(app, tmp_path,
                                                                       monkeypatch):
    from src.ui import knows_card, tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        res = tests_tab.run(ed, ct.KNOWS)
        panel = ed.companion.panel
        asked = []
        monkeypatch.setattr(knows_card, "ask_line",
                            lambda parent, prefill="": asked.append(prefill) or
                            "Mara was told about the letter by Jonah")
        ledger = rs.load(p).get("ledger")
        chapters = [c.content for c in p.manuscript.chapters]
        sheet = [c.model_dump() for c in p.characters]
        before = len(p.story_memory)
        changed = []
        ed.content_changed.connect(lambda: changed.append(1))
        tests_cards.on_link(panel, f"knowsnote:{res['_id']}:0:0")
        assert asked == ["Mara was told: letter was hidden in the bottom drawer of the "
                         "captain's desk"]
        assert len(p.story_memory) == before + 1
        entry = p.story_memory[-1]
        assert entry.text == "Mara was told about the letter by Jonah" and not entry.pinned
        assert entry.status == "active"
        assert rs.load(p).get("ledger") == ledger and ct.KEY not in rs.load(p)
        assert [c.content for c in p.manuscript.chapters] == chapters
        assert [c.model_dump() for c in p.characters] == sheet
        assert changed                                         # the project has unsaved changes
        html = unescape(panel.tests_label.text())
        assert "noted in story memory" in html and "Kept in story memory" in html
        # The same line again is not added twice.
        tests_cards.on_link(panel, f"knowsnote:{res['_id']}:-1:-1")
        assert len(p.story_memory) == before + 1
        assert "already has a line like that" in unescape(panel.tests_label.text())
        # Next time the scan does not ask.
        assert tests_tab.run(ed, ct.KNOWS)["items"] == []
    finally:
        ed.close()


def test_a_models_reading_is_drawn_kept_scored_and_goes_stale_when_the_facts_change(
        app, tmp_path, monkeypatch):
    from src.ai import story_memory
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _with_model(monkeypatch, FakeLLM(REPLY))
        before = ed.editor.toPlainText()
        tests_tab.run(ed, ct.KNOWS)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and ct.check_for(res) == f"model:knows|{FakeLLM.model}"
        html = unescape(panel.tests_label.text())
        assert "<b>Who knows what</b> · the whole chapter from “The Pier” · <b>Cydonia 24B</b>" in html
        assert "Knows: </span>letter was hidden in the bottom drawer" in html
        assert "(from before)" in html
        assert ("the letter is still in the captain's desk “Mara met Jonah”" in html
                and pk13.FALSE and "a false belief: the reader knows otherwise (chapter 1)" in html)
        assert "Assumes, about Jonah: </span>Jonah blames her for the storm" in html
        assert "the story hasn't settled this yet" in html
        assert "<b>Too soon</b>: “The letter was hidden" in html and "(the model's note)" in html
        assert "What the reader knows and they don't:" in html
        assert "the reader knows Jonah read the letter twice" in html
        assert "2 dropped: not one of the facts, and no words quoted" in html
        assert "1 dropped: quote not in the text" in html
        assert "changed since this was read" not in html
        soon = next(i for i, it in enumerate(res["items"]) if it["field"] == "too_soon")
        tests_cards.on_link(panel, f"score:{res['_id']}:t{soon}:meant")
        tests_cards.on_link(panel, f"score:{res['_id']}:t{soon}:wrong")      # once per note
        out = co.outcome(p, f"model:knows|{FakeLLM.model}")
        assert out.intended == 1 and out.answers == 1
        tests_cards.on_link(panel, f"go:{res['_id']}:{soon}:q")
        assert ed.editor.textCursor().selectedText().startswith("The letter was hidden")
        assert ed.editor.toPlainText() == before                   # nothing changed (T10)
        kept = ct.stored(p, "c2")
        assert kept[0]["kind"] == "knows" and kept[0]["by"] == ct.MODEL and kept[0]["facts_fp"]
        assert "she sank the boat" not in str(kept[0])
        # A new note (or a new fact) makes the reading stale.
        story_memory.add(p, "Jonah never told anyone about the attic")
        tests_cards.draw(panel)
        assert "The facts or your notes have changed since this was read." in unescape(
            panel.tests_label.text())
    finally:
        ed.close()


def test_who_knows_is_below_the_line_in_scene_and_reads_the_whole_chapter(app, tmp_path):
    from PyQt6.QtGui import QTextCursor
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        acts = row.scene.menu().actions()
        assert [a.text() for a in acts] == ["Tone", "Senses", "Whose head?", "Wants and subtext",
                                            "this chapter", "Who knows what",  # C.15
                                            "Check against the facts"]  # C.11, C.14
        assert acts[4].isSeparator()                    # C.15: Cold read moved out
        assert row.knows.toolTip().startswith("Who knows what: in this chapter")
        assert "whatever is highlighted" in row.knows.toolTip()
        assert pk13.knows_scan_figure() in row.knows.toolTip()
        assert "Who knows what reads all of it, not the highlight" in row.scene.toolTip()
        c = QTextCursor(ed.editor.document())
        c.setPosition(3)
        c.setPosition(10, QTextCursor.MoveMode.KeepAnchor)
        ed.editor.setTextCursor(c)
        res = tests_tab.run(ed, ct.KNOWS)
        assert res["what"] == "the whole chapter" and res["start"] == 0
        assert res["end"] == len(ed.editor.toPlainText())
    finally:
        ed.close()


@pytest.mark.parametrize("kind", ["journalism", "editorial_series", "true_novel"])
def test_hidden_in_a_true_story(app, tmp_path, kind):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="novel" if kind == "true_novel" else kind)
    if kind == "true_novel":
        pk.set_true_story(p, True)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        row.sync()
        assert row.scene.isHidden()
        assert "Who knows what" not in [a.text() for a in row.passage.menu().actions()]
        assert tests_tab.run(ed, ct.KNOWS) is None
        assert ct.TRUE_STORY in unescape(ed.companion.panel.tests_label.text())
    finally:
        ed.close()


def test_a_characters_page_runs_it_on_the_open_chapter(app, tmp_path):
    from PyQt6.QtWidgets import QMainWindow, QVBoxLayout, QWidget
    from src.ui import knows_page
    p = _project(tmp_path)
    ed = _editor(app, p)
    win = QMainWindow()
    try:
        class _Me(QWidget):
            pass
        me = _Me()
        me.current_chapter_editor = ed
        win.manuscript_editor = me
        win.setCentralWidget(me)
        page = QWidget()
        page._project = p
        page.character = p.characters[0]
        holder = QWidget(win)
        layout = QVBoxLayout(holder)
        layout.addWidget(page)
        lay = QVBoxLayout(page)
        btn = knows_page.attach_page(page, lay)
        assert btn.text() == "🔎 Who knows what ▸" and btn.isVisibleTo(page)
        knows_page.fill(page, page.knows_menu)
        texts = [a.text() for a in page.knows_menu.actions()]
        assert texts[0] == "In the open chapter: “The Pier”"
        assert "Another chapter that names them" in texts and "1. Low Tide" in texts
        assert "2. The Pier" not in texts
        assert knows_page.run_from_page(page, None)
        assert app.activePopupWidget() is None                    # E.3: no menu over its card
        assert ed.side_panel_open()
        assert ed.companion.panel._tests[0]["kind"] == "knows"
        assert not knows_page.run_from_page(page, "c1")           # not opened: says so
        pk.set_kind(p, "journalism")
        page2 = QWidget()
        page2._project = p
        page2.character = p.characters[0]
        assert not knows_page.attach_page(page2, QVBoxLayout(page2)).isVisibleTo(page2)
    finally:
        win.close()
        ed.close()


# ── Nothing changes for a project from before ──────────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 29, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_runs_it_and_saves_unchanged(app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.ui import tests_tab
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
        res = tests_tab.run(ed, ct.KNOWS)
        if ct.offered(q):
            assert res is not None and res["kind"] == "knows"
            assert res["by"] in (ct.SCAN, ct.NOTES_BY)
        else:
            assert res is None                                     # hidden: a true story
        q.save_project(path)
        ed.close()
        pk.set_current(None)

    def files():
        return {k: v for k, v in _files(folder).items()
                if "backup_" not in k and "companion_state" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before


def test_a_novel_from_before_opens_runs_it_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui import tests_tab
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
            assert tests_tab.run(ed, ct.KNOWS)["kind"] == "knows"
            q.save_project(str(path))
            ed.close()
            return q
        round_trip()
        first = path.read_bytes()
        q = round_trip()
        assert path.read_bytes() == first
        assert ct.KEY not in rs.load(q)
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ── The scorer and the safety check ────────────────────────────────────

def test_the_scorers_figure_is_the_modules_and_a_fake_model_is_scored():
    import score_character_tests as sct
    data = sct.load_knows()
    assert len(data["projects"]) == 3
    assert all(len(d["chapters"]) >= 4 and len(d["too_soon"]) == 2 for d in data["projects"])
    rows = sct.score_knows_scan()
    assert {k: rows[k] for k in ("found", "planted", "false", "projects")} == \
        pk13.KNOWS_SCAN_SCORE
    assert pk13.knows_scan_meets()

    def reply(prompt):
        return ("CHARACTER: Mara\nKNOWS: nothing listed at all | FROM BEFORE\nTOO SOON: "
                "\"words nowhere\" [1] | x\nEND\n")
    got = sct.score_knows_model(FakeLLM(reply), compact=True)
    assert got["projects"] == 3 and got["unreadable"] == 2           # only the harbour has Mara
    assert got["found"] == 0 and got["false"] == 0 and got["dropped"] == 1
    assert got["unmatched"] == 1 and got["knows"] == 25 and got["planted"] == 6
    assert "| No model (May know · Wasn't there; the scan) |" in sct.knows_table(rows,
                                                                               {"x": got})


def test_the_safety_check_reports_a_kept_reading(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    plain = wk.plain_knows(p, _passage(p), _chapter(p), text=PIER)
    assert not ct.store(p, plain) and cps._tests_line(p) == ""        # never kept
    res = wk.model_knows(FakeLLM(REPLY), p, _passage(p), _chapter(p), text=PIER)
    assert ct.store(p, res)
    assert "knows" in cps._tests_line(p)
