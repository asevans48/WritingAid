"""C.5: Whose head? The scan moved out of the Companion, the strip and its
slips, prompt 9 with a fake model, the book check's stored slips used with
no call, every tier (T1 to T11), the card and 🎬 Scene ▾, the scorer, and a
project from before. Fake models only: no model is loaded.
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
from src.ai import companion
from src.ai import pov_scan
from src.ai import whose_head as wh
from src.data import check_outcomes as co
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

EARLIER = "The tide went out at six and Mara rowed the boat home alone.\n"
# Close third, planned Mara; paragraph 4 plants "Jonah wondered".
PIER = ("Mara stood at the end of the pier and watched the water go black.\n"
        "Jonah came up behind her with the lantern. \"You'll freeze out here,\" he said.\n"
        "She thought of the boat, of the rope she had left loose, and said nothing.\n"
        "Jonah wondered whether she had seen the letter he had hidden in the tackle box.\n"
        "\"Come inside,\" he said again, softer now.\n")
# The same, told by Mara in the first person.
FIRST = ("I stood at the end of the pier and watched the water go black.\n"
         "Jonah came up behind me with the lantern. \"You'll freeze out here,\" he said.\n"
         "I thought of the boat, of the rope I had left loose, and said nothing.\n"
         "Jonah wondered whether I had seen the letter he had hidden in my tackle box.\n"
         "\"Come inside,\" he said again, softer now.\n")
SLIP_WORDS = "Jonah wondered whether she had seen the letter"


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


def _project(tmp_path, pier=PIER, pov="Mara", kind="novel"):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    c2 = Chapter(id="c2", number=2, title="The Pier", content=pier)
    c2.planning.pov_character = pov
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=EARLIER), c2]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="lost her brother at sea", secret="she sank the boat"),
                    Character(id="j", name="Jonah", character_type="major")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    return p


def _passage(text=PIER):
    return cp.Passage(text.strip(), 0, title="The Pier")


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


REPLY = ("[THINK]paragraph 4 is his[/THINK]\n"
         "PARA: 1 | Mara\nPARA: 2 | Mara\nPARA: 3 | Mara\nPARA: 4 | Jonah\nPARA: 5 | NONE\n"
         f"SLIP: 4 | Jonah | \"{SLIP_WORDS}\" | she cannot know what he wonders\n"
         "SLIP: 2 | Jonah | \"Jonah felt the cold in his bones\" | not in the text\n")


# ── The scan, moved ────────────────────────────────────────────────────

def test_the_moved_scan_gives_the_companions_notes_unchanged(tmp_path):
    p = _project(tmp_path)
    chapter = p.manuscript.chapters[1]
    paras = PIER.strip().split("\n")
    notes = companion.paragraph_notes(p, chapter, paras, range(len(paras)))
    pov = [n for n in notes if n.kind == "pov"]
    assert [(n.text, n.paragraph, n.excerpt) for n in pov] == [
        ("Head-hop? This chapter is in Mara's point of view, but the narration tells us what "
         "Jonah wondered.", 3, "Jonah wondered")]
    assert companion._pov_notes(p, chapter, FIRST.split("\n")[3], 3) == []    # first person
    chapter.planning.pov_character = ""
    assert companion._pov_notes(p, chapter, paras[3], 3) == []               # no plan
    # The old names still import (rule 11) and are the scan's own.
    assert companion._THOUGHT_VERBS == pov_scan.THOUGHT_VERBS
    assert companion._narration is pov_scan.narration and companion._name_rx is pov_scan.name_rx


def test_a_planted_slip_in_close_third_is_a_slip_and_not_in_the_first_person(tmp_path):
    p = _project(tmp_path)
    res = wh.plain_pov(p, _passage(), p.manuscript.chapters[1])
    assert res["by"] == ct.SCAN and res["kind"] == "pov" and res["planned"] == "Mara"
    assert [x["head"] for x in res["paras"]] == ["Mara", "?", "Mara", "Jonah", "Mara"]
    assert [x["slip"] for x in res["paras"]] == [False, False, False, True, False]
    (slip,) = res["items"]
    assert slip["slip"] and slip["who"] == "Jonah" and slip["para"] == 4
    assert PIER[slip["start"]:slip["end"]] == "Jonah wondered"
    assert res["line"] == "planned: Mara · here: Mara, then Jonah in paragraph 4, " \
                          "then Mara in paragraph 5"
    first = wh.plain_pov(p, _passage(FIRST), p.manuscript.chapters[1])
    assert first["person"] == "first" and first["items"] == []
    assert first["line"] == "planned: Mara · first person: told from inside one head"


def test_all_knowing_narration_is_said_and_its_slips_are_notes(tmp_path):
    p = _project(tmp_path, pov="")
    reply = ("PARA: 1 | NARRATOR\nPARA: 2 | NARRATOR\nPARA: 3 | Mara\nPARA: 4 | NARRATOR\n"
             "PARA: 5 | narrator\n"
             f"SLIP: 4 | Jonah | \"{SLIP_WORDS}\" | his thoughts\n")
    res = wh.model_pov(FakeLLM(reply), p, _passage(), p.manuscript.chapters[1])
    assert res["omniscient"] and res["line"] == wh.ALL_KNOWING
    assert res["items"][0]["slip"] is False and not any(x["slip"] for x in res["paras"])


# ── Prompt 9 and its parser ────────────────────────────────────────────

def test_prompt_9_holds_the_planned_point_of_view_and_para_and_slip_parse(tmp_path):
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    res = wh.model_pov(llm, p, _passage(), p.manuscript.chapters[1])
    call = llm.calls[0]
    assert call["system"].startswith(cp.POV_SYSTEM) and call["temperature"] == 0.2
    assert call["max_tokens"] == 700 and call["task_type"] == "character_pov"
    assert "THE POINT OF VIEW, AS THE WRITER PLANNED IT: Mara" in call["prompt"]
    assert "THE CHARACTERS: Mara, Jonah" in call["prompt"]
    assert "[4] Jonah wondered" in call["prompt"] and "she sank the boat" not in call["prompt"]
    assert "what it tells us that the point-of-view character could not know" in call["prompt"]
    assert [x["head"] for x in res["paras"]] == ["Mara", "Mara", "Mara", "Jonah", "NONE"]
    assert len(res["items"]) == 1 and res["dropped"] == 1          # a quote not in the text
    slip = res["items"][0]
    assert slip["quote"] == SLIP_WORDS and slip["why"] == "she cannot know what he wonders"
    assert res["line"] == "planned: Mara · here: Mara, then Jonah in paragraph 4"
    assert cp.PROMPTS["pov"].number == 9 and cp.PROMPTS["pov"].piece == "C.5"


def test_the_compact_prompt_and_the_parser_on_partial_and_broken_replies():
    _s, user = cp.pov_prompt(["Mara"], "not set", "[1] x", compact=True)
    assert "could not know" not in user and 'SLIP: <paragraph> | <whose head it enters> |' in user
    assert "THE POINT OF VIEW, AS THE WRITER PLANNED IT: not set" in user
    passage = _passage()
    with pytest.raises(cp.Unreadable):
        cp.parse_pov("I think it is all Mara.", passage, ["Mara", "Jonah"])
    got = cp.parse_pov("PARA: 1 | Mara\nPARA: 1 | Jonah\nPARA: 9 | Jonah\nPARA: 2 | the "
                       "narrator\nSLIP: NONE", passage, ["Mara", "Jonah"])
    assert got == {"paras": {1: "Mara", 2: "NARRATOR"}, "slips": [], "dropped": 0}
    # The paragraph is where the quote was found, not the model's number.
    got = cp.parse_pov(f"PARA: 1 | Mara\nSLIP: 1 | Jonah | \"{SLIP_WORDS}\"", passage,
                       ["Mara", "Jonah"], compact=True)
    assert got["slips"][0]["para"] == 4 and got["slips"][0]["why"] == ""


def test_the_digests_stored_slips_are_used_with_no_call(app, tmp_path, monkeypatch):
    from src.ai import chapter_digest as cd
    from src.ai.readiness import text_hash
    from src.data import readiness_state as rs
    from src.ui import tests_tab
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    built = []
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice(llm.model, "mlx:" + llm.model, "session"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: built.append(1) or llm)
    ed = _editor(app, p)
    try:
        text = ed.editor.toPlainText()
        at = text.index(SLIP_WORDS)
        entry = {"scenes": [{"quote": "Mara stood", "start": 0, "end": 10, "pov": "Mara",
                             "what": "she waits", "purpose": ""}],
                 "slips": [{"quote": SLIP_WORDS, "start": at, "end": at + len(SLIP_WORDS),
                            "why": "Mara's head, then Jonah's"}],
                 "model": "Skyfall-31B", "text_hash": text_hash(text), "v": cd.VERSION}
        rs.update(p, lambda d: d.update(digest={"main": {"c2": entry}}))
        tests_tab.run(ed, ct.POV)
        _settle(app, ed)
        res = ed.companion.panel._tests[0]
        assert res["from_book_check"] and res["by"] == ct.MODEL and res["model"] == "Skyfall-31B"
        assert llm.calls == [] and built == []                    # no call, no model loaded
        assert [x["slip"] for x in res["paras"]] == [False, False, False, True, False]
        assert "From the book check" in ed.companion.panel.tests_label.text()
        assert ct.stored(p, "c2")[0]["from_book_check"]
        # Changed words: the digest is not current, so prompt 9 is asked.
        ed.editor.setPlainText(text.replace("pier", "jetty"))
        tests_tab.run(ed, ct.POV)
        _settle(app, ed)
        assert len(llm.calls) == 1 and not ed.companion.panel._tests[0].get("from_book_check")
    finally:
        ed.close()


# ── No model, and the plain line ───────────────────────────────────────

def test_no_model_and_no_planned_point_of_view_gives_the_plain_line_and_the_notes(tmp_path):
    two = PIER.replace("She thought of the boat", "Mara feared the boat")
    p = _project(tmp_path, pier=two, pov="")
    res = wh.plain_pov(p, _passage(two), p.manuscript.chapters[1])
    assert res["empty"] == "Set this chapter's point of view in its plan, or use a model."
    assert {i["who"] for i in res["items"]} == {"Mara", "Jonah"}
    assert not any(i["slip"] for i in res["items"])
    p2 = _project(tmp_path / "one", pov="")                      # thought verbs on one only
    res = wh.plain_pov(p2, _passage(), p2.manuscript.chapters[1])
    assert res["empty"] and res["items"] == [] and res["paras"]
    pk.set_kind(p2, "podcast")
    assert "episode's point of view" in wh.plain_pov(p2, _passage(),
                                                     p2.manuscript.chapters[1])["empty"]


def test_a_scan_below_two_in_five_is_not_shown(tmp_path, monkeypatch):
    monkeypatch.setattr(cp, "POV_SCAN_SCORE", {"found": 1, "planted": 13, "false": 0,
                                               "passages": 20})
    p = _project(tmp_path)
    res = wh.plain_pov(p, _passage(), p.manuscript.chapters[1])
    assert res["scan"] == "off" and res["items"] == [] and "not shown" in res["empty"]
    assert res["line"] == "planned: Mara"


@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout"])
def test_every_tier_gives_the_scans_card_and_stores_nothing(app, tmp_path, monkeypatch,
                                                           failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("It is all in Mara's head, I think."),
               "timeout": FakeLLM(REPLY, wait=2.5)}[failure]
        _with_model(monkeypatch, llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        tests_tab.run(ed, ct.POV)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.SCAN and len(res["items"]) == 1 and res["paras"]
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time"}
        assert words[failure] in res["notice"]
        html = panel.tests_label.text()
        assert "Whose head?" in html and "<b>Scan</b>" in html and "Paragraphs: 1 Mara" in html
        assert "A scan: a model reads this better" in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []
    finally:
        ed.close()


# ── On screen ──────────────────────────────────────────────────────────

def test_scene_menu_sits_after_voice_and_reads_the_scene_at_the_cursor(app, tmp_path):
    from PyQt6.QtGui import QTextCursor
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        layout = ed.write_ribbon.rows[tests_tab.TAB]
        order = [layout.itemAt(i).widget() for i in range(layout.count())]
        assert order.index(row.voice) + 1 == order.index(row.scene)
        assert order.index(row.scene) + 2 == order.index(row.interview)   # C.15: 👁 Reader ▾ between
        assert row.scene.text() == "🎬 Scene ▾" and row.scene.toolTip().startswith("Scene:")
        assert [a.text() for a in row.scene.menu().actions()] == [
            "Tone", "Senses", "Whose head?", "Wants and subtext", "this chapter", "Who knows what",
            "Check against the facts"]  # C.9, C.11, C.14; C.15: Cold read is in 👁 Reader ▾
        assert row.whose_head.toolTip().startswith("Whose head?")
        assert "7 of 13 slips" in row.whose_head.toolTip()
        c = QTextCursor(ed.editor.document())
        c.setPosition(30)
        ed.editor.setTextCursor(c)
        before = ed.editor.toPlainText()
        res = tests_tab.run(ed, ct.POV)
        assert res["what"] == "the scene at the cursor" and res["start"] == 0
        panel = ed.companion.panel
        html = panel.tests_label.text()
        assert "planned: Mara · this scene: Mara, then Jonah in paragraph 4" in html
        assert "4 Jonah, slip" in html and "into Jonah&#x27;s head" in html
        assert "Meant" in html and "Go to" in html
        from src.ui import tests_cards
        tests_cards.on_link(panel, f"go:{res['_id']}:0:q")
        assert ed.editor.textCursor().selectedText() == "Jonah wondered"
        assert ed.editor.toPlainText() == before                     # nothing changed (T10)
    finally:
        ed.close()


def test_right_not_right_and_meant_count_per_model_and_the_scan_apart(app, tmp_path,
                                                                     monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        scan = tests_tab.run(ed, ct.POV)
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"score:{scan['_id']}:0:wrong")
        assert co.outcome(p, "model:pov|scan").not_a_problem == 1
        _with_model(monkeypatch, FakeLLM(REPLY))
        tests_tab.run(ed, ct.POV)
        _settle(app, ed)
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and ct.check_for(res) == f"model:pov|{FakeLLM.model}"
        tests_cards.on_link(panel, f"score:{res['_id']}:0:meant")
        tests_cards.on_link(panel, f"score:{res['_id']}:0:right")          # once per note
        o = co.outcome(p, f"model:pov|{FakeLLM.model}")
        assert (o.intended, o.accepted) == (1, 0)
        assert "you said meant" in panel.tests_label.text()
        kept = ct.stored(p, "c2")
        assert kept[0]["kind"] == "pov" and kept[0]["by"] == ct.MODEL
        from src.data import answer_scores
        assert answer_scores.label(f"model:pov|scan") == "The scan's point-of-view slips"
    finally:
        ed.close()


def test_hidden_in_a_true_story(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="journalism")
    ed = _editor(app, p)
    try:
        assert not ed.tests_row.scene.isVisible()
        assert tests_tab.run(ed, ct.POV) is None
        assert "true story" in ed.companion.panel.tests_label.text()
    finally:
        ed.close()


def test_six_buttons_fit_at_1024_by_600_and_at_150_percent_and_the_card_wraps(app, tmp_path):
    from PyQt6.QtGui import QFont
    from src.ui import tests_tab, write_ribbon
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        from src.ui import write_line
        write_line.fall_back(ed.write_ribbon)     # E.3: the row as drawn when the line cannot be
        write_ribbon.show_tab(ed, "Tests", remember=False)
        row = ed.tests_row
        ws = (row.emotion, row.personality, row.voice, row.scene, row.interview, row.change)
        full = {w: w.text() for w in ws}
        assert not row.folded and not row.character.isVisible()        # 1440: room for six
        folded = []
        for width, scale in ((1024, 1.0), (680, 1.5)):
            font = QFont(app.font())
            if scale != 1.0:
                font.setPointSizeF(app.font().pointSizeF() * scale)
            ed.setFont(font)
            ed.resize(width, 600)
            for _ in range(4):
                app.processEvents()
            page = ed.write_ribbon.stack.widget(4)
            folded.append(row.folded)
            # G.19 (C.15 (a), the writer's answer): 🎤 Interview ▾ folds into
            # 🎭 Character ▾ too, so the narrow row is one line.
            shown = ((row.character, row.voice, row.scene, row.change) if row.folded
                     else ws)
            assert row.character.isVisible() == row.folded
            assert row.emotion.isVisible() == (not row.folded)
            assert row.interview.isVisible() == (not row.folded)
            for w in shown:
                assert w.isVisible() and w.geometry().right() <= page.width() + 1, w.text()
                assert w.text() == full.get(w, "🎭 Character ▾")
            assert len({w.geometry().top() for w in shown + (row.reader,)}) == 1  # one line
            assert ed.write_ribbon.height() < 200
        assert folded[-1]                                          # 150%: folded
        assert [a.text() for a in row.character.menu().actions()] == ["🎭 Emotion",
                                                                      "🧠 Personality",
                                                                      "🎤 Interview"]
        ed.setFont(QFont(app.font()))
        ed.resize(1440, 900)
        for _ in range(4):
            app.processEvents()
        assert not row.folded and row.emotion.isVisible()           # back at full width
        tests_tab.run(ed, ct.POV)
        app.processEvents()
        panel = ed.companion.panel
        from src.ui import test_result_card                     # D.15: the cards, not one label
        assert test_result_card.cards_of(panel)
        for card in test_result_card.cards_of(panel):
            assert card.width() <= panel.width()
            assert all(r.words.wordWrap() for r in card.rows)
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
        tests_tab.run(ed, ct.POV)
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
            tests_tab.run(ed, ct.POV)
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

def test_the_scan_figure_is_the_scorers_and_meets_two_in_five():
    import score_character_tests as sct
    rows = sct.score_pov_scan()
    s = cp.POV_SCAN_SCORE
    assert (rows["found"], rows["planted"], rows["false"], rows["passages"]) == \
        (s["found"], s["planted"], s["false"], s["passages"])
    assert cp.pov_scan_meets() and rows["found"] >= 0.4 * rows["planted"]
    data = sct.load_pov()
    assert len(data["passages"]) == 20
    for p in data["passages"]:                           # every planted slip is in its paragraph
        for slip in p["slips"]:
            assert slip["quote"] in p["paragraphs"][slip["para"] - 1]["text"]


def test_the_scorer_scores_a_fake_model():
    import score_character_tests as sct

    def reply(prompt):
        n = prompt.split("THE PASSAGE (paragraphs numbered):")[1].split("First, one line")[0]
        count = n.count("\n[")
        planned = prompt.split("AS THE WRITER PLANNED IT: ")[1].split("\n")[0]
        head = "NARRATOR" if planned == "not set" else planned
        return "\n".join(f"PARA: {i} | {head}" for i in range(1, count + 1)) + "\nSLIP: NONE"
    rows = sct.score_pov_model(FakeLLM(reply), compact=True)
    assert rows["passages"] == 20 and rows["unreadable"] == 0
    assert rows["found"] == 0 and rows["false"] == 0
    assert rows["all_knowing_said"] == rows["all_knowing"] == 3
    assert 0 < rows["paras_right"] < rows["paras"]


def test_the_safety_check_reports_a_kept_reading(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    plain = wh.plain_pov(p, _passage(), p.manuscript.chapters[1])
    assert not ct.store(p, plain) and cps._tests_line(p) == ""      # a scan is not kept
    res = wh.model_pov(FakeLLM(REPLY), p, _passage(), p.manuscript.chapters[1])
    assert ct.store(p, res)
    assert cps._tests_line(p) == "Tests tab: 1 reading kept for 1 chapter(s) (pov; 1 model(s))"
