"""C.6: Cold read. The scan (a new name, a pronoun a first reader can't
place, an opening with no place or time), prompt 10 with a fake model (the
passage and nothing else), NEXT beside the planned events, Copy for a
reader, every tier (T1 to T11), 🎬 Scene ▾ and a true story's 📄 Passage ▾,
the scorer, and a project from before. Fake models only: no model is loaded.
"""

import os
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import cold_read as cr
from src.data import check_outcomes as co
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import (Chapter, Character, Manuscript, StoryEvent,
                                WriterProject)

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

LOW_TIDE = ("Ewan, the harbourmaster, locked the office at six.\n"
            "Mara said she was tired, and went home along the sea wall.\n")
STORM = "The storm came in on Tuesday night and Mara stayed indoors.\n"
FERRY = ("The ferry was late that evening, and the pier was empty.\n"
         "Mara waited at the end of the pier for the ferry, the letter in her pocket.\n"
         "Ewan came down the steps from the harbour office. \"Nadia's gone,\" he said.\n"
         "Mara did not turn round.\n")
NEW_NAME = "Nadia"
REPLY = ("[THINK]who is Nadia?[/THINK]\n"
         "WHO: Mara | a woman waiting for a ferry\n"
         "WHO: Ewan | a man from the harbour office\n"
         "WHO: Nadia | someone who has left\n"
         "WHERE: a pier, in the evening | \"the pier was empty\"\n"
         "WHEN: evening | \"that evening\"\n"
         "WHAT HAPPENED: Mara waits for a late ferry and a man tells her Nadia has gone.\n"
         "NEXT: Jonah will burn the letter in the stove\n"
         "UNCLEAR: 3 | \"Nadia's gone\" | who Nadia is\n"
         "UNCLEAR: 2 | \"words that are nowhere in it\" | x\n"
         "READ ON: What is in the letter?\n")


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


def _project(tmp_path, kind="novel", ferry=FERRY):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    c3 = Chapter(id="c3", number=3, title="The Ferry", content=ferry)
    c3.planning.locations = ["the harbour"]
    c3.planning.timeline_position = "the night of the storm"
    c3.planning.events = [StoryEvent(id="e1", text="Mara waits at the pier for the ferry",
                                     order=0),
                          StoryEvent(id="e2", text="Jonah burns the letter in the stove",
                                     order=1)]
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=LOW_TIDE),
                             Chapter(id="c2", number=2, title="Storm", content=STORM), c3]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="a harbour pilot; lost her brother at sea",
                              secret="she sank the boat"),
                    Character(id="j", name="Jonah", character_type="major",
                              notes="her brother, back from the dead")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    return p


def _passage(text=FERRY, scene=0):
    return cp.Passage(text.strip(), 0, title="The Ferry", scene=scene, scenes=1 if scene else 0)


def _editor(app, p, chapter=2):
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(p.manuscript.chapters[chapter], project=p)
    ed.resize(1440, 900)
    ed.show()
    app.processEvents()
    return ed


def _cursor(ed, at=30):
    from PyQt6.QtGui import QTextCursor
    c = QTextCursor(ed.editor.document())
    c.setPosition(at)
    ed.editor.setTextCursor(c)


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


# ── The scan ───────────────────────────────────────────────────────────

def test_the_scan_finds_a_new_name_a_pronoun_before_any_name_and_a_placeless_opening():
    text = ("She had read the letter three times.\n"
            "Jonah, her brother, came down at last. Mara put it under the clock.\n"
            "Priya came in with the milk. Nobody spoke.\n")
    found = cr.scan(cp.Passage(text), ["Mara", "Jonah"], before="Mara said she was tired.")
    got = {(f["field"], f["quote"]) for f in found}
    assert ("pronoun", "She") in got
    assert ("name", "Priya") in got                    # no role, relation or description
    assert ("opening", "She had read the letter three times.") in got
    assert not any(f["quote"] in ("Mara", "Jonah") for f in found)   # known; "her brother"
    assert all(text[f["start"]:f["end"]] == f["quote"] for f in found)
    # Two men named in the sentence before: whose "He"?
    two = ("At dawn the camp was quiet.\nTom and Jonah argued over the map. He threw it "
           "on the floor.\n")
    (f,) = cr.scan(cp.Passage(two), ["Tom", "Jonah"],
                   before="Tom said he would lead. Jonah laughed at his brother.")
    assert f["field"] == "pronoun" and f["quote"] == "He" and "Tom or Jonah" in f["why"]


def test_a_name_used_in_chapter_1_is_not_new_in_chapter_3_and_a_clean_passage_gives_none(
        tmp_path):
    p = _project(tmp_path)
    c3 = p.manuscript.chapters[2]
    res = cr.plain_cold(p, _passage(scene=1), c3, text=FERRY)
    assert res["by"] == ct.SCAN and res["kind"] == "cold"
    names = [i for i in res["items"] if i["field"] == "name"]
    assert [i["quote"] for i in names] == [NEW_NAME]            # Ewan was in chapter 1
    assert "for the first time in the manuscript" in names[0]["why"]
    assert FERRY[names[0]["start"]:names[0]["end"]] == NEW_NAME
    clean = ("At dawn the harbour was quiet.\n"
             "Mara walked to the end of the pier. Jonah, her brother, followed her.\n")
    assert cr.scan(cp.Passage(clean), ["Mara", "Jonah"], before=LOW_TIDE) == []


def test_a_scan_part_below_two_in_five_is_not_shown(tmp_path, monkeypatch):
    p = _project(tmp_path)
    low = {"passages": 18, "name": {"found": 1, "planted": 6, "false": 0},
           "pronoun": {"found": 6, "planted": 6, "false": 2},
           "opening": {"found": 5, "planted": 6, "false": 0}}
    monkeypatch.setattr(cp, "COLD_SCAN_SCORE", low)
    res = cr.plain_cold(p, _passage(scene=1), p.manuscript.chapters[2], text=FERRY)
    assert "name" not in res["parts"] and not any(i["field"] == "name" for i in res["items"])
    assert "not shown (below two in five): 1 of 6 unintroduced names" in cp.cold_scan_figure()
    for part in ("pronoun", "opening"):
        low[part]["found"] = 0
    res = cr.plain_cold(p, _passage(scene=1), p.manuscript.chapters[2], text=FERRY)
    assert res["by"] == ct.NOTES_BY and res["scan"] == "off" and res["items"] == []
    assert res["plan"] == {"where": "the harbour", "when": "the night of the storm"}


# ── Prompt 10, the passage and nothing else ────────────────────────────

def test_prompt_10_holds_the_passage_and_nothing_else_and_the_answers_parse(tmp_path):
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    c3 = p.manuscript.chapters[2]
    res = cr.model_cold(llm, p, _passage(scene=1), c3, text=FERRY)
    (call,) = llm.calls
    assert call["system"].startswith(cp.COLD_SYSTEM) and call["temperature"] == 0.2
    assert call["max_tokens"] == 700 and call["task_type"] == "character_cold"
    prompt = call["prompt"] + call["system"]
    assert "[3] Ewan came down the steps" in prompt
    for private in ("Jonah", "harbour pilot", "she sank the boat", "The Ferry", "Low Tide",
                    "the night of the storm", "burns the letter", "locked the office"):
        assert private not in prompt                       # no card, note, fact, title, plan
    assert "READ ON:" in prompt and "WHEN:" in prompt
    who = {w["name"]: w for w in res["who"]}
    assert who["Mara"]["card"] == "Mara" and who["Ewan"]["card"] == ""
    assert res["where"] == {"answer": "a pier, in the evening", "unsure": False}
    assert res["happened"].startswith("Mara waits") and res["read_on"] == "What is in the letter?"
    unclear = [i for i in res["items"] if i["field"] == "unclear"]
    assert len(unclear) == 1 and unclear[0]["quote"] == "Nadia's gone" and unclear[0]["para"] == 3
    assert FERRY[unclear[0]["start"]:unclear[0]["end"]] == "Nadia's gone"
    assert res["dropped"] == 1                              # a quote not in the text
    assert res["next"]["coming"] == "Jonah burns the letter in the stove"
    assert cp.PROMPTS["cold"].number == 10 and cp.PROMPTS["cold"].piece == "C.6"


def test_next_beside_an_earlier_planned_event_gives_no_note(tmp_path):
    p = _project(tmp_path)
    c3 = p.manuscript.chapters[2]
    later = cr.later_events(p, c3, _passage(scene=1), FERRY)
    assert [e.id for e in later] == ["e2"]                  # e1 is this scene's
    assert cr.seen_coming("Mara waits at the pier for the ferry", later) is None
    assert cr.seen_coming("Jonah will burn the letter in the stove", later).id == "e2"
    reply = REPLY.replace("NEXT: Jonah will burn the letter in the stove",
                          "NEXT: Mara waits at the pier for the ferry")
    res = cr.model_cold(FakeLLM(reply), p, _passage(scene=1), c3, text=FERRY)
    assert res["next"] == {"text": "Mara waits at the pier for the ferry", "coming": "",
                           "later": 1}


def test_the_compact_prompt_and_the_parser_on_partial_and_broken_replies():
    _s, user = cp.cold_prompt("[1] x", compact=True)
    assert "WHEN:" not in user and "READ ON:" not in user and "at most three" in user
    passage = _passage()
    with pytest.raises(cp.Unreadable):
        cp.parse_cold("I liked it very much.", passage)
    got = cp.parse_cold("WHERE: UNSURE | NONE\nNEXT: UNSURE\nUNCLEAR: NONE", passage)
    assert got["where"]["unsure"] and got["next"] == "" and got["unclear"] == []
    many = "WHAT HAPPENED: a wait\n" + "".join(
        f"UNCLEAR: 1 | \"{q}\" | ?\n" for q in ("The ferry was late", "the pier was empty",
                                                 "Mara waited at the end", "Mara did not turn"))
    assert len(cp.parse_cold(many, passage, compact=True)["unclear"]) == 3
    # The paragraph is where the quote was found, not the model's number.
    got = cp.parse_cold("WHAT HAPPENED: x\nUNCLEAR: 1 | \"Mara did not turn round\" | ?", passage)
    assert got["unclear"][0]["para"] == 4


# ── Copy for a reader ──────────────────────────────────────────────────

def test_copy_for_a_reader_holds_the_passage_and_six_questions_and_stores_nothing(app,
                                                                                   tmp_path):
    from PyQt6.QtWidgets import QApplication
    from src.data import readiness_state as rs
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path, kind="podcast",
                 ferry="[MUSIC: theme up]\nHOST: The ferry was late that evening.\n"
                       "HOST: Nadia's gone, someone said.\n")
    ed = _editor(app, p)
    try:
        _cursor(ed, 25)
        res = tests_tab.run(ed, ct.COLD)
        panel = ed.companion.panel
        assert "Copy for a reader" in panel.tests_label.text()
        tests_cards.on_link(panel, f"coldcopy:{res['_id']}")
        got = QApplication.clipboard().text()
        assert got.startswith("[MUSIC: theme up]\nHOST: The ferry was late")   # cues kept
        for n, q in enumerate(cr.QUESTIONS, 1):
            assert f"{n}. {q}" in got
        assert "Nothing was sent" in panel.tests_label.text()
        assert ct.KEY not in rs.load(p)
        # A podcast's words: a first listener.
        assert "a first listener" in panel.tests_label.text()
    finally:
        ed.close()


# ── Every tier ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout"])
def test_every_tier_gives_the_scans_card_and_stores_nothing(app, tmp_path, monkeypatch,
                                                           failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("It was a lovely evening, I think."),
               "timeout": FakeLLM(REPLY, wait=2.5)}[failure]
        _with_model(monkeypatch, llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _cursor(ed)
        tests_tab.run(ed, ct.COLD)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.SCAN and [i["quote"] for i in res["items"]] == [NEW_NAME]
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time"}
        assert words[failure] in res["notice"]
        html = panel.tests_label.text()
        assert "Cold read" in html and "<b>Scan</b>" in html and "New name" in html
        assert "A scan: a model reads this better" in html and "a model reads this." in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c3") == []
    finally:
        ed.close()


def test_a_models_reading_is_drawn_beside_your_material_kept_and_scored(app, tmp_path,
                                                                       monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _cursor(ed)
        scan = tests_tab.run(ed, ct.COLD)
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"score:{scan['_id']}:0:wrong")
        assert co.outcome(p, "model:cold|scan").not_a_problem == 1
        _with_model(monkeypatch, FakeLLM(REPLY))
        before = ed.editor.toPlainText()
        tests_tab.run(ed, ct.COLD)
        _settle(app, ed)
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and ct.check_for(res) == f"model:cold|{FakeLLM.model}"
        html = panel.tests_label.text()
        assert "a first reader takes them as “a woman waiting for a ferry”" in html
        assert "your notes: a harbour pilot" in html and "she sank the boat" not in html
        assert "not in your characters" in html                   # Ewan has no page
        assert "your plan: the harbour" in html and "your plan: the night of the storm" in html
        assert "a first reader sees this coming" in html and "What is in the letter?" in html
        tests_cards.on_link(panel, f"score:{res['_id']}:next:right")
        tests_cards.on_link(panel, f"score:{res['_id']}:next:wrong")      # once per note
        assert co.outcome(p, f"model:cold|{FakeLLM.model}").accepted == 1
        i = next(n for n, it in enumerate(res["items"]) if it["field"] == "unclear")
        tests_cards.on_link(panel, f"go:{res['_id']}:{i}:q")
        assert ed.editor.textCursor().selectedText() == "Nadia's gone"
        assert ed.editor.toPlainText() == before                  # nothing changed (T10)
        kept = ct.stored(p, "c3")
        assert kept[0]["kind"] == "cold" and kept[0]["by"] == ct.MODEL
        assert "Nadia" not in str(kept[0].get("plan"))
        from src.data import answer_scores
        assert answer_scores.label("model:cold|scan") == "The scan's cold-read notes"
    finally:
        ed.close()


# ── On screen ──────────────────────────────────────────────────────────

def test_cold_read_sits_in_scene_after_whose_head_and_reads_the_scene_at_the_cursor(app,
                                                                                   tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert [a.text() for a in row.scene.menu().actions()] == [
            "Tone", "Senses", "Whose head?", "Wants and subtext", "this chapter", "Who knows what",
            "Check against the facts"]  # C.9, C.11, C.14; C.15: Cold read is in 👁 Reader ▾
        assert row.cold_read.toolTip().startswith("Cold read:")
        assert "5 of 6 unintroduced names" in row.cold_read.toolTip()
        assert row.passage.isHidden() and not row.scene.isHidden()
        _cursor(ed)
        res = tests_tab.run(ed, ct.COLD)
        assert res["what"] == "the scene at the cursor" and res["start"] == 0
    finally:
        ed.close()


@pytest.mark.parametrize("kind", ["journalism", "editorial_series"])
def test_an_article_offers_cold_read_in_passage_and_hides_the_character_tests(app, tmp_path,
                                                                             kind):
    from src.ui import tests_tab
    p = _project(tmp_path, kind=kind)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert not row.passage.isHidden() and row.passage.text() == "📄 Passage ▾"
        assert row.scene.isHidden() and row.emotion.isHidden()
        assert [a.text() for a in row.passage.menu().actions()] == ["Tone", "Senses"]  # C.8  # C.15: Cold read in 👁 Reader ▾
        assert tests_tab.run(ed, ct.POV) is None                    # still hidden
        assert "true story" in ed.companion.panel.tests_label.text()
        _cursor(ed)
        res = tests_tab.run(ed, ct.COLD)
        assert res["by"] == ct.SCAN and res["kind"] == "cold"
        name = next(i for i in res["items"] if i["field"] == "name")
        assert "in the series" in name["why"] and "manuscript" not in name["why"]
    finally:
        ed.close()


def test_a_true_story_novel_offers_cold_read_too(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    pk.set_true_story(p, True)
    ed = _editor(app, p)
    try:
        ed.tests_row.sync()
        assert not ed.tests_row.passage.isHidden() and ed.tests_row.voice.isHidden()
        _cursor(ed)
        assert tests_tab.run(ed, ct.COLD)["kind"] == "cold"
    finally:
        ed.close()


# ── Nothing changes for a project from before ──────────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 28, 9, 0, 0)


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
        res = tests_tab.run(ed, ct.COLD)
        assert res is not None and res["kind"] == "cold"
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
    from src.data import readiness_state as rs
    from src.ui import tests_tab
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
            tests_tab.run(ed, ct.COLD)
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

def test_the_scan_figure_is_the_scorers_and_each_part_meets_two_in_five():
    import score_character_tests as sct
    rows = sct.score_cold_scan()
    s = cp.COLD_SCAN_SCORE
    assert rows["passages"] == s["passages"] == 18
    for part in cp.COLD_SCANS:
        assert rows[part] == s[part], part
        assert cp.cold_scan_meets(part)
    for p in sct.load_cold()["passages"]:                  # each planted confusion is there
        assert p["confusion"]["quote"] in p["text"]
        assert p["confusion"]["kind"] in cp.COLD_SCANS


def test_the_scorer_scores_a_fake_model():
    import score_character_tests as sct

    def reply(prompt):
        body = prompt.split("THE PASSAGE (paragraphs numbered):\n")[1].split("\n\nAnswer")[0]
        first = body.split("\n")[0][4:]
        return (f"WHERE: UNSURE | NONE\nWHAT HAPPENED: something\nNEXT: more\n"
                f"UNCLEAR: 1 | \"{' '.join(first.split()[:4])}\" | ?\n")
    rows = sct.score_cold_model(FakeLLM(reply), compact=True)
    assert rows["passages"] == 18 and rows["unreadable"] == 0
    assert rows["by_kind"]["opening"]["found"] == 6           # WHERE unsure on every opening
    assert rows["unclear"] == 18 and rows["found"] + rows["false"] >= 18


def test_the_safety_check_reports_a_kept_reading(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    c3 = p.manuscript.chapters[2]
    plain = cr.plain_cold(p, _passage(scene=1), c3, text=FERRY)
    assert not ct.store(p, plain) and cps._tests_line(p) == ""      # a scan is not kept
    res = cr.model_cold(FakeLLM(REPLY), p, _passage(scene=1), c3, text=FERRY)
    assert ct.store(p, res)
    assert cps._tests_line(p) == "Tests tab: 1 reading kept for 1 chapter(s) (cold; 1 model(s))"
