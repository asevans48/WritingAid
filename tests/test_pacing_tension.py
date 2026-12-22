"""C.16: Pacing and tension, on a passage. The measures are ``pacing_analyzer``'s
(and ``dialogue_craft``'s) on the highlight or the scene at the cursor, beside
the open chapter's and the manuscript's own; prompt 18 with a fake model (in
its own module, registered in the one registry; one tension per paragraph on
the tension curve's 1 to 5; groups of three over 12 paragraphs in the compact
form); the tension curve's current stored reading shown with no call when the
words are whole scenes, its store never written; an article's Pacing (no
model asked); a script in seconds; every tier (T1 to T11); 👁 Reader ▾'s
order; a project from before. Fake models only: no model is loaded.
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
from src.ai import passage_pace as pp
from src.ai import prompts_pace as ppr
from src.data import readiness_state as rs
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

LOW = ("The tide went out at noon. Mara mended the nets on the pier. The gulls sat on the "
       "wall and the boats lay on their sides in the mud.\n"
       "\"You'll freeze,\" said Jonah.\n")
SCENE_1 = ("Mara waited on the pier. The ferry was late.\n"
           "\"Is it coming?\" Jonah asked.\n"
           "She did not answer him, because she was watching the line of the water where the "
           "boat should have been an hour ago, and the fog was coming in over the harbour wall.\n")
SCENE_2 = ("A light swung in the fog. Then another.\n"
           "\"Run,\" she said.\n"
           "They ran.\n")
PIER = SCENE_1 + "***\n" + SCENE_2
SCRIPT = ("## Cold open\n"
          "[MUSIC: low strings]\n"
          "HOST: On the ninth of March every light on Harbour Road went out at once. "
          "The street was dark for an hour.\n"
          "HOST: Nobody saw the van. Nobody heard it go.\n")
REPLY = ("[THINK]the fog[/THINK]\n"
         "P: 1 | 2 | HOLDS\nP: 2 | 3 | RISES\nP: 3 | 2 | EASES\n"
         "PEAK: 2 | \"Is it coming?\"\n"
         "LULL: 3 | \"the fog was coming in over the harbour wall\" | a long look at the water\n"
         "SHAPE: WAVES\n")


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
    pp._BOOK.clear()
    yield
    ct.set_session(None)
    pk.set_current(None)
    pk.forget()
    cbk.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel", pier=PIER, low=LOW):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=low),
                             Chapter(id="c2", number=2, title="The Pier", content=pier)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="a harbour pilot", secret="she sank the boat herself"),
                    Character(id="j", name="Jonah", character_type="major")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    return p


def _editor(app, p, chapter=1):
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(p.manuscript.chapters[chapter], project=p)
    ed.resize(1440, 900)
    ed.show()
    app.processEvents()
    return ed


def _select(ed, start, end):
    from PyQt6.QtGui import QTextCursor
    c = QTextCursor(ed.editor.document())
    c.setPosition(start)
    c.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
    ed.editor.setTextCursor(c)


def _cursor(ed, at=0):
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

    def __init__(self, reply="", raises=None, wait=0.0, compact=False):
        self.reply, self.raises, self.wait = reply, raises, wait
        self.compact_prompts = compact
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


def _readiness_bytes(p):
    path = rs.readiness_path(p)
    return path.read_bytes() if path.exists() else b""


def _curve(p, text=PIER, reply="TENSION | 1 | 3 | waiting for the ferry\n"
                               "TENSION | 2 | 5 | lights in the fog, they run\n"):
    """The tension curve's own reading of chapter 2, made as 7.2 makes it."""
    from src.ai import scene_tension

    class Curve:
        model = "mlx-community/Cydonia-24B-v3.1-4bit"

        def generate_text(self, prompt, system_prompt="", **kw):
            return reply
    entry = scene_tension.ensure(Curve(), p, None, p.manuscript.chapters[1], text)
    assert entry["values"] == [3, 5]
    return entry


# ── The module pattern ─────────────────────────────────────────────────

def test_prompt_18_is_in_the_one_registry_from_its_own_module():
    from src.data import answer_scores
    p = cp.PROMPTS["pace"]
    assert (p.number, p.piece, p.temperature, p.max_tokens, p.reading) == (18, "C.16", 0.2, 700,
                                                                           True)
    assert "prompts_pace" in cp.PROMPT_MODULES and ppr.cp is cp
    assert ct.RUNNERS[ct.PACE] is ct.model_pace and ct.NOTES[ct.PACE] == "pace"
    assert ct.TITLES[ct.PACE] == "Pacing and tension" and ct.PACE in ct.PASSAGE_KINDS
    assert ct.PACE not in ct.NOT_STORED and ct.PACE not in ct.NO_MODEL
    assert answer_scores.label("model:pace|scan") == "The scan's tension notes"
    # The scale is the tension curve's own, word for word.
    from src.ai import hook_retention, scene_tension
    assert ppr.scale() == scene_tension.SCALE.rstrip("\n")
    assert ppr.low() == hook_retention.LOW_TENSION and ppr.scale_word(4) == "high"


# ── The measures ───────────────────────────────────────────────────────

def test_the_measures_are_pacing_analyzers_and_the_averages_are_right(tmp_path):
    from src.ai import dialogue_craft, pacing_analyzer
    p = _project(tmp_path)
    ch = p.manuscript.chapters[1]
    a = PIER.index("A light")
    passage = cp.Passage(SCENE_2.strip(), a, False, "The Pier")
    res = pp.plain_pace(p, passage, ch, text=PIER)
    m = res["_m"]
    stats = pacing_analyzer.analyze_text(passage.text)
    assert m["here"]["sentence"] == stats["avg_sentence_length"]
    assert m["here"]["words"] == stats["token_count"] and m["here"]["paragraphs"] == 3
    assert m["here"]["paragraph"] == pytest.approx(stats["token_count"] / 3)
    assert m["here"]["dialogue"] == dialogue_craft.dialogue_share(passage.text)
    chapter = pacing_analyzer.analyze_text(PIER)
    assert m["chapter"]["sentence"] == chapter["avg_sentence_length"]
    whole = pacing_analyzer.analyze_text(LOW + "\n\n" + PIER)
    assert m["book"]["sentence"] == whole["avg_sentence_length"]
    assert m["book"]["chapters"] == 2 and m["book"]["word"] == "manuscript"
    assert m["book"]["paragraph"] == pytest.approx(whole["token_count"] / 8)   # 2 + 6 with words (*** has none)
    # One row per paragraph, each pacing_analyzer's.
    assert [r["sentence"] for r in m["strip"]] == [
        pacing_analyzer.analyze_text(t)["avg_sentence_length"] for _o, t in passage.paragraphs]
    fields = [it["field"] for it in res["items"]]
    assert fields == ["slow", "fast"] and res["by"] == ct.SCAN
    assert ct.store(p, res) is False                          # T9: measures are never kept
    # A heading line is not prose: not measured, and no mark of its own.
    got = pp.measures(p, "## What the contract says\nThe sale is worth a lot. Nobody read it.")
    assert got["words"] == 9 and got["paragraphs"] == 1


def test_the_genres_published_figures_are_shown_where_set(tmp_path, monkeypatch):
    from src.ai import genre_baseline as gb
    p = _project(tmp_path)
    assert pp.genre_lines(p, p.manuscript.chapters[1]) == []          # no genre: none
    rng = gb.GenreRange("thriller", "sentence_length", 12.0, 15.0, 18.0, 12, 60)
    monkeypatch.setattr(gb, "usable", lambda genre, m: rng if genre == "thriller" else None)
    monkeypatch.setattr(gb, "line", lambda genre, m, v=None: f"{m}: published thrillers")
    from src.data import publishing_goal as pg
    real = pg.publishing_goal

    def goal(project, scope=None):
        g = real(project, scope)
        g.genre = "thriller"
        return g
    monkeypatch.setattr(pg, "publishing_goal", goal)
    assert pp.genre_lines(p, p.manuscript.chapters[1]) == [
        "sentence_length: published thrillers", "dialogue_share: published thrillers"]
    pk.set_kind(p, "podcast")                                   # not compared with novels
    assert pp.genre_lines(p, p.manuscript.chapters[1]) == []


# ── Prompt 18 with a fake model ────────────────────────────────────────

def test_prompt_18_parses_one_tension_per_paragraph(tmp_path):
    p = _project(tmp_path)
    passage = cp.Passage(SCENE_1.strip(), 0, True, "The Pier", scene=1, scenes=2)
    llm = FakeLLM(REPLY)
    res = pp.model_pace(llm, p, passage, p.manuscript.chapters[1], text=PIER)
    user = llm.calls[0]["prompt"]
    assert "THE PASSAGE (paragraphs numbered):\n[1] Mara waited on the pier." in user
    assert "First, one line per paragraph:" in user and ppr.scale() in user
    assert llm.calls[0]["system"].startswith(ppr.PACE_SYSTEM)
    assert llm.calls[0]["temperature"] == 0.2 and llm.calls[0]["max_tokens"] == 700
    assert "harbour pilot" not in user and "sank the boat" not in user
    assert res["tension"] == [2, 3, 2] and len(res["tension"]) == len(passage.paragraphs)
    assert res["moves"] == ["holds", "rises", "eases"] and res["shape"] == "waves"
    peak = next(it for it in res["items"] if it["field"] == "peak")
    assert PIER[peak["start"]:peak["end"]] == "Is it coming?" and peak["para"] == 2
    lull = next(it for it in res["items"] if it["field"] == "lull")
    assert lull["why"] == "a long look at the water" and lull["para"] == 3
    assert not res["flat"] and not res["grouped"]


def test_compact_reads_groups_of_three_over_12_paragraphs_and_bad_replies(tmp_path):
    text = "\n".join(f"Line {n} of the long walk home, and the rain." for n in range(1, 15))
    passage = cp.Passage(text, 0, False, "")
    system, user = ppr.pace_prompt(passage.numbered(), 14, compact=True)
    assert "one line for each group of 3 paragraphs (1 to 3, 4 to 6" in user
    assert "one line per paragraph" in ppr.pace_prompt(passage.numbered(), 12, True)[1]
    reply = "".join(f"P: {n} | {1 + (n // 3) % 5} | HOLDS\n" for n in (1, 4, 7, 10, 13))
    got = ppr.parse_pace(reply + "SHAPE: BUILDS", passage, compact=True)
    assert got["grouped"] and len(got["tension"]) == 14
    assert got["tension"] == [1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5]
    # Not compact: one line per paragraph, the groups not guessed at.
    got = ppr.parse_pace(reply, passage, compact=False)
    assert got["tension"][:4] == [1, None, None, 2]
    # FLAT and calm or low everywhere is the model's note; a 0 reads as 1.
    short = cp.Passage("One.\nTwo.\nThree.", 0, False, "")
    got = ppr.parse_pace("P: 1 | 0 | HOLDS\nP: 2 | 2\nP: 3 | 1 | EASES\nSHAPE: flat\n"
                         "LULL: NONE\nPEAK: 2 | \"words that are nowhere\"", short)
    assert got["tension"] == [1, 2, 1] and ppr.flat_and_low(got) and got["lull_none"]
    assert got["peak"] is None and got["dropped"] == 1
    with pytest.raises(cp.Unreadable):
        ppr.parse_pace("It moves along nicely, I think.", short)
    with pytest.raises(cp.Unreadable):
        ppr.parse_pace("SHAPE: BUILDS\nPEAK: 1 | \"One\"", short)


# ── The tension curve's stored reading ─────────────────────────────────

def test_the_tension_curves_reading_of_whole_scenes_is_shown_with_no_call(
        app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    _curve(p)
    stored_before = rs.load(p).get("tension")
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _cursor(ed, PIER.index("A light"))                     # the scene at the cursor: scene 2
        tests_tab.run(ed, ct.PACE)
        _settle(app, ed)
        assert llm.calls == [] and ed.tests_row.task is None
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["from_curve"] and res["by"] == ct.MODEL and res["short"] == "Cydonia 24B"
        html = unescape(panel.tests_label.text())
        assert "From the tension curve (Cydonia 24B): its reading of the whole scene" in html
        assert "<b>Tension</b> 5 of 5 (peak): lights in the fog, they run — scene 2:" in html
        assert "Ask Cydonia 24B about each paragraph" in html
        assert ct.stored(p, "c2") == []                       # the curve keeps its own
        # Ask the model about each paragraph: a fresh reading, kept as C.1's.
        tests_cards.on_link(panel, f"paceask:{res['_id']}")
        _settle(app, ed)
        assert len(llm.calls) == 1 and panel._tests[0]["by"] == ct.MODEL
        assert not panel._tests[0].get("from_curve")
        assert ct.stored(p, "c2")[0]["kind"] == "pace"
        # Part of a scene is not the curve's: the model reads it.
        a = PIER.index("She did not")
        _select(ed, a, a + 40)
        tests_tab.run(ed, ct.PACE)
        _settle(app, ed)
        assert len(llm.calls) == 2
        # Both scenes, highlighted whole: the curve's two ratings.
        _select(ed, 0, len(PIER.rstrip("\n")))
        found = pp.curve(p, tests_tab.scene_of(ed), ed.chapter, PIER)
        assert [s["value"] for s in found["scenes"]] == [3, 5]
        # Not current once the words change.
        assert pp.curve(p, cp.Passage(SCENE_1.strip(), 0, True, ""), ed.chapter,
                        PIER + "More.\n") is None
    finally:
        ed.close()
    assert rs.load(p).get("tension") == stored_before          # its store is never written


def test_without_a_model_the_curves_reading_joins_the_measures(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    _curve(p)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.PACE)
        assert res["by"] == ct.SCAN and res["curve"]["short"] == "Cydonia 24B"
        html = unescape(ed.companion.panel.tests_label.text())
        assert "<b>Tension</b> 3 of 5 (live): waiting for the ferry — scene 1:" in html
        assert "a model reads the tension." in html
        assert "Tension\xa0" in html                       # drawn on the same strip
    finally:
        ed.close()


# ── On screen, in every tier ───────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout", "unbuilt"])
def test_every_tier_without_a_working_model_gives_the_measures_and_stores_nothing(
        app, tmp_path, monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    before = _readiness_bytes(p)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("It all moves along, I think."),
               "timeout": FakeLLM(REPLY, wait=2.5), "unbuilt": FakeLLM(REPLY)}[failure]
        _with_model(monkeypatch, llm)
        if failure == "unbuilt":
            monkeypatch.setattr(ct, "build_llm", lambda chosen: None)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        tests_tab.run(ed, ct.PACE)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["kind"] == "pace" and res["by"] == ct.SCAN
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time",
                 "unbuilt": "Here is what the app can show without it."}
        assert words[failure] in res["notice"]
        html = unescape(panel.tests_label.text())
        assert "<b>Pacing and tension</b> · scene 1 from “The Pier” · <b>Scan</b>" in html
        assert "<b>Sentences</b> here average" in html and "; this chapter " in html
        assert "; the manuscript " in html and "<b>Dialogue</b>:" in html
        assert "Sentence length\xa0" in html and "<b>Slowest</b>: paragraph 3" in html
        assert "a model reads the tension." in html and "Open the tension curve" in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []      # T9
        assert _readiness_bytes(p) == before                             # readiness unchanged
        assert ed.editor.toPlainText() == PIER                            # T10
    finally:
        ed.close()


def test_a_models_reading_is_drawn_kept_without_measures_and_scored_once(
        app, tmp_path, monkeypatch):
    from src.data import check_outcomes as co
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        tests_tab.run(ed, ct.PACE)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and len(llm.calls) == 1
        html = unescape(panel.tests_label.text())
        assert "<b>Peak</b>: paragraph 2: “Is it coming?” <a href='go:" in html
        assert "<b>Lull</b>: paragraph 3:" in html and "a long look at the water" in html
        assert "(the model's note)" in html and "<b>Shape</b>: waves" in html
        assert "Tension\xa0" in html and "<b>Sentences</b> here average" in html
        kept = ct.stored(p, "c2")[0]
        assert kept["kind"] == "pace" and kept["tension"] == [2, 3, 2]
        assert "_m" not in kept and "here" not in kept                 # the measures: nothing
        assert "results" not in rs.stored_chapter(p, None, "c2")       # nothing toward readiness
        lull = next(i for i, it in enumerate(res["items"]) if it["field"] == "lull")
        assert tests_cards.score(panel, res, f"l{lull}", False)
        assert not tests_cards.score(panel, res, f"l{lull}", True)     # once
        check = ct.check_for(res)
        assert check == "model:pace|mlx-community/Cydonia-24B-v3.1-4bit"
        assert co.outcome(p, check).answers == 1
        peak = next(i for i, it in enumerate(res["items"]) if it["field"] == "peak")
        assert tests_cards.go_to(panel, res, f"{peak}:q")
        assert ed.editor.textCursor().selectedText() == "Is it coming?"
        assert ed.editor.toPlainText() == PIER                         # T10
        # A kept reading drawn again works its measures out from the words.
        again = dict(kept, _id=999)
        lines = __import__("src.ui.pace_card", fromlist=["lines"]).lines(panel, again, PIER)
        assert any("<b>Sentences</b> here average" in l for l in lines)
        assert "_m" not in ct.stored(p, "c2")[0]
    finally:
        ed.close()


def test_an_article_is_pacing_only_and_asks_no_model(app, tmp_path, monkeypatch):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="journalism")
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    built = []
    monkeypatch.setattr(ct, "build_llm", lambda chosen: built.append(chosen) or llm)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        row.sync()
        assert row.pace.text() == "Pacing" and "An article has no tension reading" in \
            row.pace.toolTip()
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.PACE)
        _settle(app, ed)
        assert res is not None and res["by"] == ct.SCAN and built == [] and llm.calls == []
        assert ed.tests_row.task is None                       # T2: no model asked at all
        html = unescape(ed.companion.panel.tests_label.text())
        assert "<b>Pacing</b> · " in html and "Pacing and tension" not in html
        assert "a model reads the tension" not in html and "Open the tension curve" not in html
        assert "<b>Quoted words</b>:" in html
        assert pp.model_pace(llm, p, tests_tab.scene_of(ed), ed.chapter)["by"] == ct.SCAN
        assert llm.calls == []
    finally:
        ed.close()


def test_a_script_is_shown_in_seconds(app, tmp_path):
    from src.ai import hook_retention as hr
    from src.ui import tests_tab
    p = _project(tmp_path, kind="podcast", pier=SCRIPT)
    ed = _editor(app, p)
    try:
        assert "in seconds at your speaking pace" in ed.tests_row.pace.toolTip()
        _cursor(ed, SCRIPT.index("Nobody"))
        res = tests_tab.run(ed, ct.PACE)
        here = res["_m"]["here"]
        assert here["words"] == 29 and res["spoken"]               # labels and cues not heard
        html = unescape(ed.companion.panel.tests_label.text())
        assert "<b>Sentences</b> here take " in html and " s on average to say" in html
        assert f"(at {hr.pace(p)} words a minute)" in html
        assert "<b>Dialogue</b>" not in html and "Open the pacing map" in html
        assert "chapter" not in html.split("Pacing and tension</b>")[1].split("</div>")[0]
    finally:
        ed.close()


def test_the_links_say_where_without_a_main_window(app, tmp_path, monkeypatch):
    from src.ui import analysis_menu, pace_card, tests_cards, tests_tab
    # 7 Dec: on 4 workers a main window another test left open was found
    # (``main_window_of`` looks among the top-level windows); this test is
    # about none being there, so it says so
    monkeypatch.setattr(analysis_menu, "main_window_of", lambda widget: None)
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.PACE)
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"pacecurve:{res['_id']}")
        assert "Revise ▸ Critique: select this chapter and open its Scene outline" in \
            unescape(panel.tests_label.text())
        assert pace_card.open_map(ed).startswith("The full report is in Revise ▸ Critique")
    finally:
        ed.close()


def test_reader_menu_holds_pacing_and_tension_after_hook(app, tmp_path):
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert not row.objections.isVisible()            # Z.7: an argued form's only, hidden here
        assert [a.text() for a in row.reader.menu().actions() if a.isVisible()] == [
            "Cold read", "Hook and opening", "Pacing and tension", "Reader engagement",   # C.17
            "Setups and payoffs"]                                                          # C.18
        assert row.pace.toolTip().startswith("Pacing and tension: how fast the highlight")
        assert "Pacing and tension" in row.reader.toolTip()
    finally:
        ed.close()


@pytest.mark.parametrize("kind", ["editorial_series", "true_novel"])
def test_a_true_story_offers_it_in_reader(app, tmp_path, kind):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="novel" if kind == "true_novel" else kind)
    if kind == "true_novel":
        pk.set_true_story(p, True)
    ed = _editor(app, p)
    try:
        ed.tests_row.sync()
        assert not ed.tests_row.reader.isHidden()
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.PACE)
        assert res is not None and res["kind"] == "pace"
        assert ed.tests_row.pace.text() == ("Pacing and tension" if kind == "true_novel"
                                            else "Pacing")
    finally:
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
        _cursor(ed)
        res = tests_tab.run(ed, ct.PACE)
        assert res is not None and res["kind"] == "pace" and res["by"] == ct.SCAN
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
            _cursor(ed)
            assert tests_tab.run(ed, ct.PACE)["kind"] == "pace"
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


def test_the_safety_check_reports_a_kept_reading(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    passage = cp.Passage(SCENE_1.strip(), 0, True, "The Pier", scene=1, scenes=2)
    plain = pp.plain_pace(p, passage, p.manuscript.chapters[1], text=PIER)
    assert not ct.store(p, plain) and cps._tests_line(p) == ""        # never kept
    res = pp.model_pace(FakeLLM(REPLY), p, passage, p.manuscript.chapters[1], text=PIER)
    assert ct.store(p, res)
    assert "pace" in cps._tests_line(p)


def test_the_scorer_reads_twice_and_compares_with_a_fake_model():
    import re
    import score_character_tests as sct
    scan = sct.score_pace_scan()
    assert scan["passages"] == 25 and scan["paragraphs"] > 25

    def reply(prompt):
        if "the ninth of" in prompt:
            return "nonsense"
        n = len(re.findall(r"^\[\d+\]", prompt, re.M))
        return "".join(f"P: {i} | {1 + i % 5} | HOLDS\n" for i in range(1, n + 1)) + "SHAPE: WAVES"
    got = sct.score_pace_model(FakeLLM(reply), compact=True)
    assert got["passages"] == 25 and got["unreadable"] == 0
    assert got["rated"] == got["paragraphs"] == scan["paragraphs"]
    assert got["agreement"]["exact"] == 1.0 and sct.pace_meets(got)
    assert "| Paragraphs rated |" in sct.pace_table(scan, {"x": got})
