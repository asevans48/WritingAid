"""C.14: Check against the facts. Only the chapters before this one (a planted
later fact, and this chapter's own, absent from the card and the prompt);
the character pages of the people named, never the secret; the scans
(touches a fact, set beside it; "grey eyes" against a page's "green eyes" a
note, the same colour not); prompt 16 with a fake model (in its own module,
registered in the one registry; AGAINST and NEW parsed, a fact number not
listed and a quote not in the passage dropped and counted; the ledger file
unchanged); the book check's current Continuity shown with no call; every
tier (T1 to T11); 🎬 Scene ▾ after Who knows what; hidden in a true story;
Go to a fact's own words in its chapter; the scorer; a project from before.
Fake models only: no model is loaded.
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
from src.ai import facts_check as fc
from src.ai import prompts_facts as pf
from src.data import readiness_state as rs
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

LOW = ("Mara mended the nets on the pier while Jonah watched the boats.\n"
       "They had sold the grey mare at the autumn fair to pay the rent.\n")
PIER = ("At dawn Mara went out to the stable and saddled the grey mare.\n"
        "Mara pushed the hair from her face. Her grey eyes went to the window.\n"
        "Jonah came up the steps, laughing.\n")
FIRE = "Mara set the pier alight before dawn and walked home along the shingle.\n"
FACTS = {"main": {
    "c1": {"facts": [{"subject": "Mara", "fact": "mends the nets on the pier",
                      "quote": "Mara mended the nets on the pier"},
                     {"subject": "grey mare", "fact": "was sold at the autumn fair",
                      "quote": "They had sold the grey mare at the autumn fair"}]},
    "c2": {"facts": [{"subject": "Jonah", "fact": "comes up the steps laughing",
                      "quote": "Jonah came up the steps, laughing"}]},
    "c3": {"facts": [{"subject": "Mara", "fact": "set the pier alight",
                      "quote": "Mara set the pier alight before dawn"}]}}}
REPLY = ("[THINK]the mare[/THINK]\n"
         "AGAINST: 2 | \"saddled the grey mare\" [1] | the mare was sold\n"
         "AGAINST: 3 | \"Her grey eyes went to the window\" [2] | grey, not green\n"
         "AGAINST: 9 | \"Jonah came up the steps\" [3] | not a fact listed\n"
         "AGAINST: 1 | \"words that are nowhere in it\" [1] | dropped\n"
         "NEW: Jonah | laughs on the steps | \"Jonah came up the steps, laughing\" [3]\n")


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
                              physical_description="Mara is tall, with green eyes and red hair.",
                              notes="a harbour pilot", secret="she sank the boat herself"),
                    Character(id="j", name="Jonah", character_type="major",
                              physical_description="Jonah has brown eyes.")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    if facts:
        rs.update(p, lambda data: data.update(ledger=FACTS))
    pk.set_current(p)
    return p


def _chapter(p):
    return p.manuscript.chapters[1]


def _passage(text=PIER):
    seg = text.strip()
    return cp.Passage(seg, text.index(seg), False, "The Pier")


def _editor(app, p, chapter=1):
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(p.manuscript.chapters[chapter], project=p)
    ed.resize(1440, 900)
    ed.show()
    app.processEvents()
    return ed


def _select_all(ed):
    from PyQt6.QtGui import QTextCursor
    c = QTextCursor(ed.editor.document())
    c.setPosition(0)
    c.setPosition(len(ed.editor.toPlainText().rstrip("\n")), QTextCursor.MoveMode.KeepAnchor)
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


# ── The module pattern: one registry ───────────────────────────────────

def test_prompt_16_is_in_the_one_registry_from_its_own_module():
    from src.data import answer_scores
    p = cp.PROMPTS["facts"]
    assert (p.number, p.piece, p.temperature, p.max_tokens, p.reading) == (16, "C.14", 0.2, 700,
                                                                           True)
    assert "prompts_facts" in cp.PROMPT_MODULES and pf.cp is cp
    assert ct.RUNNERS[ct.FACTS] is ct.model_facts and ct.NOTES[ct.FACTS] == "facts"
    assert ct.TITLES[ct.FACTS] == "Check against the facts"
    assert ct.FACTS not in ct.PASSAGE_KINDS and ct.FACTS not in ct.NOT_STORED
    assert answer_scores.label("model:facts|scan") == "The scan's notes against the facts"


# ── The facts: only what came before ───────────────────────────────────

def test_only_earlier_chapters_facts_reach_the_card_and_the_prompt(tmp_path):
    p = _project(tmp_path)
    facts = fc.earlier_facts(p, _chapter(p), PIER)
    assert [f["fact"] for f in facts] == ["mends the nets on the pier",
                                          "was sold at the autumn fair"]
    assert all(f["label"] == "chapter 1" for f in facts)
    plain = fc.plain_facts(p, _passage(), _chapter(p), text=PIER)
    words = " ".join(f["text"] for f in plain["facts"])
    assert "set the pier alight" not in words                    # a later chapter's
    assert "comes up the steps" not in words                     # this chapter's own
    llm = FakeLLM("AGAINST: NONE")
    res = fc.model_facts(llm, p, _passage(), _chapter(p), text=PIER)
    prompt = llm.calls[0]["prompt"]
    assert "set the pier alight" not in prompt and "comes up the steps" not in prompt
    assert "[1] Mara: mends the nets on the pier (chapter 1) — \"Mara mended the nets on the " \
           "pier\"" in prompt
    assert "Mara is tall, with green eyes and red hair. (their page)" in prompt
    assert "she sank the boat" not in prompt and "a harbour pilot" not in prompt
    assert llm.calls[0]["system"].startswith(pf.FACTS_SYSTEM)
    assert res["none"] and not res["items"]


def test_the_limit_puts_facts_about_those_named_here_first(tmp_path):
    p = _project(tmp_path)
    many = [{"subject": f"thing{i}", "fact": f"is number {i}", "quote": "x"} for i in range(40)]
    about = [{"subject": "Mara", "fact": "mends nets", "quote": "x"}]
    keep = fc.chosen(many + about, "Mara walked.", ["Mara", "Jonah"], compact=True)
    assert len(keep) == pf.FACTS_COMPACT and 40 in keep
    assert keep == sorted(keep)


# ── The scans ──────────────────────────────────────────────────────────

def test_a_sentence_about_a_facts_subject_is_set_beside_it(tmp_path):
    p = _project(tmp_path)
    res = fc.plain_facts(p, _passage(), _chapter(p), text=PIER)
    assert res["by"] == ct.SCAN
    touch = [it for it in res["items"] if it["field"] == "touch"]
    assert touch and touch[0]["quote"] == "At dawn Mara went out to the stable and saddled the " \
                                          "grey mare."
    assert res["facts"][touch[0]["fi"]]["subject"] == "grey mare"
    assert PIER[touch[0]["start"]:touch[0]["end"]] == touch[0]["quote"]


def test_grey_eyes_beside_green_eyes_is_a_note_and_the_same_colour_is_not():
    mara = Character(id="m", name="Mara", character_type="major",
                     physical_description="Mara has green eyes, red hair, and is 34 years old.")
    got = fc.page_differs("Mara pushed the hair back. Her grey eyes went to the window.", [mara])
    assert [(d["name"], d["feature"], d["said"], d["page"]) for d in got] == \
        [("Mara", "eyes", "grey", ["green"])]
    assert fc.differs_line(got[0]) == "Mara's eyes: “grey” here; their page says green eyes."
    assert fc.page_differs("Mara turned, green eyes narrowed, her red hair loose.", [mara]) == []
    assert fc.page_differs("Mara's eyes were green as glass.", [mara]) == []
    assert fc.page_differs("Mara, thirty-four years old, laughed.", [mara]) == []
    got = fc.page_differs("Mara, thirty-five years old, laughed.", [mara])
    assert [(d["feature"], d["said"]) for d in got] == [("age", 35)]
    assert fc.page_differs("Jonah's grey eyes.", [mara]) == []          # not hers


def test_below_two_in_five_a_scan_is_not_shown(tmp_path, monkeypatch):
    p = _project(tmp_path)
    monkeypatch.setitem(pf.PAGE_SCAN_SCORE, "found", 1)
    monkeypatch.setitem(pf.TOUCH_SCAN_SCORE, "found", 1)
    res = fc.plain_facts(p, _passage(), _chapter(p), text=PIER)
    assert res["by"] == ct.NOTES_BY and res["items"] == []
    assert res["touch"] == res["page"] == "off" and res["facts"]


# ── With a model ───────────────────────────────────────────────────────

def test_against_and_new_parse_and_what_is_not_listed_or_not_there_is_dropped(tmp_path):
    p = _project(tmp_path)
    path = rs.readiness_path(p)
    before = path.read_bytes()
    res = fc.model_facts(FakeLLM(REPLY), p, _passage(), _chapter(p), text=PIER)
    assert path.read_bytes() == before                           # the ledger is not written
    against = [it for it in res["items"] if it["field"] == "against"]
    assert [res["facts"][a["fi"]]["subject"] for a in against] == ["grey mare", "Mara"]
    assert res["facts"][against[1]["fi"]].get("page")
    assert [PIER[a["start"]:a["end"]] for a in against] == ["saddled the grey mare",
                                                            "Her grey eyes went to the window"]
    assert res["unmatched"] == 1 and res["dropped"] == 1
    new = [it for it in res["items"] if it["field"] == "new"]
    assert new[0]["subject"] == "Jonah" and PIER[new[0]["start"]:new[0]["end"]] == \
        "Jonah came up the steps, laughing"
    assert res["facts_fp"] and not fc.is_stale(p, res, _chapter(p), PIER)


def test_the_compact_prompt_and_the_parser_on_partial_and_broken_replies():
    passage = _passage()
    system, user = pf.facts_prompt([{"subject": "Mara", "fact": "x", "quote": "y",
                                     "label": "chapter 1"}], passage.numbered(), compact=True)
    assert "NEW:" not in user and "AGAINST: NONE" in user
    got = pf.parse_facts("**AGAINST**: [1] | “saddled the grey mare” [paragraph 1] | sold\n"
                         "NEW: Jonah | laughs | \"Jonah came up\" [3]", passage, 1, compact=True)
    assert len(got["against"]) == 1 and got["new"] == []
    assert pf.parse_facts("AGAINST: NONE", passage, 3)["none"]
    with pytest.raises(cp.Unreadable):
        pf.parse_facts("Everything is consistent, I think.", passage, 3)
    with pytest.raises(cp.Unreadable):
        pf.parse_facts("", passage, 3)


# ── From the book check ────────────────────────────────────────────────

def _book_checked(p, text=PIER):
    from src.ai import story_ledger
    from src.ai.readiness import text_hash
    ch = _chapter(p)
    ledger = story_ledger.for_project(p, None)
    shown = ledger.shown_key(ch, text)
    start = text.index("saddled the grey mare")

    def change(data):
        data["ledger"]["main"]["c2"].update(text_hash=text_hash(text), shown=shown)
        entry = rs.chapter_entry(data, None, "c2")
        entry.update(text_hash=text_hash(text), results={"continuity": {
            "check": "continuity", "stage": "scene", "status": "needs_work", "count": 1,
            "tier": "model:mlx-community/Cydonia-24B-v3.1-4bit", "key": "k",
            "items": [{"start": start, "end": start + 21, "text": "saddled the grey mare",
                       "reason": "The mare was sold in chapter 1. Which is intended?",
                       "kind": "continuity", "key": "continuity:saddled the grey mare"}]}})
    rs.update(p, change)


def test_a_current_continuity_reading_is_shown_with_no_model_call(app, tmp_path, monkeypatch):
    from src.ui import tests_tab
    p = _project(tmp_path)
    _book_checked(p)
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _select_all(ed)
        tests_tab.run(ed, ct.FACTS)
        _settle(app, ed)
        assert llm.calls == [] and ed.tests_row.task is None
        res = ed.companion.panel._tests[0]
        assert res["from_book_check"] and res["by"] == ct.MODEL and res["short"] == "Cydonia 24B"
        html = unescape(ed.companion.panel.tests_label.text())
        assert "From the book check (Cydonia 24B), with no new reading:" in html
        assert "“saddled the grey mare” <a href='go:" in html
        assert "Go to</a> — The mare was sold in chapter 1." in html
        assert ct.stored(p, "c2") == []                       # the book check keeps its own
        ed.editor.setPlainText(PIER + "More.\n")              # no longer current: a new call
        _select_all(ed)
        tests_tab.run(ed, ct.FACTS)
        _settle(app, ed)
        assert len(llm.calls) == 1
    finally:
        ed.close()


def test_without_a_model_the_book_checks_findings_join_the_scan(tmp_path):
    p = _project(tmp_path)
    _book_checked(p)
    res = fc.plain_facts(p, _passage(), _chapter(p), text=PIER)
    book = [it for it in res["items"] if it["field"] == "book"]
    assert res["book"]["short"] == "Cydonia 24B" and book[0]["quote"] == "saddled the grey mare"
    assert fc.book_check(p, _passage(), _chapter(p), PIER + "x") is None


# ── On screen, in every tier ───────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout"])
def test_every_tier_without_a_working_model_gives_the_plain_card_and_stores_nothing(
        app, tmp_path, monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("It all fits, I think."),
               "timeout": FakeLLM(REPLY, wait=2.5)}[failure]
        _with_model(monkeypatch, llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _select_all(ed)
        tests_tab.run(ed, ct.FACTS)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["kind"] == "facts" and res["by"] == ct.SCAN
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time"}
        assert words[failure] in res["notice"]
        html = unescape(panel.tests_label.text())
        assert "<b>Check against the facts</b> · 3 paragraphs from “The Pier” · <b>Scan</b>" \
            in html
        assert "Against 2 facts from the chapters before this one and the pages of Mara, " \
               "Jonah." in html
        assert "Differs from their page:" in html
        assert "Mara's eyes: “grey” here; their page says green eyes." in html
        assert ":meant'" in html
        assert "Touches a fact: check it" in html and "beside: </span>grey mare was sold" in html
        assert fc.SCAN_CANNOT in html and pf.touch_scan_figure() in html
        assert "she sank the boat" not in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []      # T9
    finally:
        ed.close()


def test_with_no_facts_the_card_says_so_and_compares_with_the_pages(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path, facts=False)
    ed = _editor(app, p)
    try:
        _select_all(ed)
        res = tests_tab.run(ed, ct.FACTS)
        assert res["none_facts"] and [it["field"] for it in res["items"]] == ["page"]
        html = unescape(ed.companion.panel.tests_label.text())
        assert fc.NO_FACTS.format(chapter="chapter") in html
        assert "Mara's eyes: “grey” here" in html and "Touches a fact" not in html
    finally:
        ed.close()


def test_a_models_reading_is_drawn_kept_scored_once_and_goes_stale(app, tmp_path,
                                                                    monkeypatch):
    from src.data import check_outcomes as co
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _select_all(ed)
        tests_tab.run(ed, ct.FACTS)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and len(llm.calls) == 1
        html = unescape(panel.tests_label.text())
        assert "<b>Goes against</b>: “saddled the grey mare” <a href='go:" in html
        assert "Go to</a> — the mare was sold" in html
        assert "the fact: </span>grey mare was sold at the autumn fair" in html
        assert "factgo:" in html and "(the model's note)" in html
        assert "This passage establishes (not written to the style sheet" in html
        assert "1 dropped: not one of the facts listed" in html
        assert "1 dropped: quote not in the text" in html
        assert ct.stored(p, "c2")[0]["kind"] == "facts"
        assert rs.load(p)["ledger"] == FACTS                          # the ledger as it was
        assert tests_cards.score(panel, res, "a0", True, intended=True)
        assert not tests_cards.score(panel, res, "a0", False)         # once
        check = ct.check_for(res)
        assert check == "model:facts|mlx-community/Cydonia-24B-v3.1-4bit"
        out = co.outcome(p, check)
        assert out.intended == 1 and out.answers == 1
        ed.editor.setPlainText(PIER)
        rs.update(p, lambda d: d["ledger"]["main"]["c1"]["facts"].append(
            {"subject": "Mara", "fact": "hates the stable", "quote": "Mara mended the nets"}))
        assert fc.is_stale(p, res, ed.chapter, PIER)
        tests_cards.draw(panel)
        assert "The facts or the pages have changed since this was read." in \
            unescape(panel.tests_label.text())
        assert tests_cards.go_to(panel, res, "0:q")
        assert ed.editor.textCursor().selectedText() == "saddled the grey mare"
        assert ed.editor.toPlainText() == PIER                         # T10
    finally:
        ed.close()


def test_go_to_a_facts_own_words_opens_its_chapter(app, tmp_path):
    from PyQt6.QtWidgets import QMainWindow, QWidget
    from src.ui import facts_card, tests_cards
    from src.ui.manuscript_editor import ChapterEditor
    p = _project(tmp_path)
    ed = _editor(app, p)
    win = QMainWindow()
    first = ChapterEditor(p.manuscript.chapters[0], project=p)
    try:
        class _Tree:
            def __init__(self):
                self.asked = []

            def open_chapter(self, scope, cid):
                self.asked.append((scope, cid))
                me.current_chapter_editor = first
                return True

        class _Me(QWidget):
            pass
        me = _Me()
        me.manuscript_tree = _Tree()
        me.current_chapter_editor = ed
        win.manuscript_editor = me
        win.setCentralWidget(me)
        ed.setParent(me)
        res = tests_cards.add(ed, fc.plain_facts(p, _passage(), _chapter(p), text=PIER))
        fi = next(i for i, f in enumerate(res["facts"]) if f["subject"] == "grey mare")
        assert facts_card.open_fact(ed.companion.panel, res, fi)
        assert me.manuscript_tree.asked == [(None, "c1")]
        assert first.editor.textCursor().selectedText() == \
            "They had sold the grey mare at the autumn fair"
        assert first.editor.toPlainText() == LOW
    finally:
        first.close()
        win.close()


def test_check_against_the_facts_is_after_who_knows_what_and_reads_the_scene(app, tmp_path):
    from PyQt6.QtGui import QTextCursor
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        acts = row.scene.menu().actions()
        assert [a.text() for a in acts] == ["Tone", "Senses", "Whose head?", "Wants and subtext",
                                            "this chapter", "Who knows what",  # C.15
                                            "Check against the facts"]
        assert row.facts.toolTip().startswith("Check against the facts: does the highlight")
        assert pf.page_scan_figure() in row.facts.toolTip()
        assert "Check against the facts: whether the highlight" in row.scene.toolTip()
        c = QTextCursor(ed.editor.document())
        c.setPosition(PIER.index("Her grey"))
        ed.editor.setTextCursor(c)
        res = tests_tab.run(ed, ct.FACTS)
        assert res["what"] == "the scene at the cursor"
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
        assert "Check against the facts" not in [a.text() for a in row.passage.menu().actions()]
        assert tests_tab.run(ed, ct.FACTS) is None
        assert ct.TRUE_STORY in unescape(ed.companion.panel.tests_label.text())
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
        _select_all(ed)
        res = tests_tab.run(ed, ct.FACTS)
        if ct.offered(q):
            assert res is not None and res["kind"] == "facts"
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
            _select_all(ed)
            assert tests_tab.run(ed, ct.FACTS)["kind"] == "facts"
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

def test_the_scorers_figures_are_the_modules_and_a_fake_model_is_scored():
    import score_character_tests as sct
    data = sct.load_facts()
    assert len(data["passages"]) == 29
    rows = sct.score_facts_scan()
    assert {k: rows["touch"][k] for k in ("found", "planted", "touches", "passages")} == \
        pf.TOUCH_SCAN_SCORE
    assert {k: rows["page"][k] for k in ("found", "planted", "false", "passages")} == \
        pf.PAGE_SCAN_SCORE
    assert pf.touch_scan_meets() and pf.page_scan_meets()

    def reply(prompt):
        if "At dawn Ilse went out" in prompt:
            return "AGAINST: 1 | \"saddled the grey mare\" [1] | it was sold\n"
        return "AGAINST: NONE\n" if "Tobias" in prompt else "nonsense"
    got = sct.score_facts_model(FakeLLM(reply), compact=True)
    assert got["passages"] == 29 and got["found"] == 1 and got["false"] == 0
    assert got["unreadable"] > 0 and got["planted"] == 20
    assert "| Scan: differs from their page |" in sct.facts_table(rows, {"x": got})


def test_the_safety_check_reports_a_kept_reading(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    plain = fc.plain_facts(p, _passage(), _chapter(p), text=PIER)
    assert not ct.store(p, plain) and cps._tests_line(p) == ""        # never kept
    res = fc.model_facts(FakeLLM(REPLY), p, _passage(), _chapter(p), text=PIER)
    assert ct.store(p, res)
    assert "facts" in cps._tests_line(p)
