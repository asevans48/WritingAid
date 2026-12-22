"""C.18: Setups and payoffs, on a passage. The scan (each named thing: only
here, first in an earlier chapter, again in a later one; each part shown at two
in five); prompt 20 with a fake model (in its own module, registered in the one
registry; the earlier setups the book check recorded and has not seen paid
off, never a later chapter's; SETUP and PAYOFF read; a PAYOFF with a number not
in the list dropped and counted); the app looking ahead with no second call;
the book check's own reading shown with no call; G.18's promises for a series;
the digests never written; every tier (T1 to T11); 👁 Reader ▾'s order; a
project from before. Fake models only: no model is loaded.
"""

import json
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
from src.ai import prompts_setups as ps
from src.ai import setups_payoffs as sp
from src.data import readiness_state as rs
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

TEXTS = [
    ("The Inn", "Mara found a brass key under the floorboards of the inn. She hid the key in "
                "her coat. Her father's letter lay on the table, and she would not open it.\n"),
    ("The Warning", "Jonah came in from the rain. \"The Harbour Master wants you,\" he said. "
                    "That night Mara read her father's letter at last.\n"),
    ("The Quay", "Mara walked the quay at dawn. The gulls were loud.\n"),
    ("The Chest", "Mara turned the brass key in the lock of the sea chest, and the key stuck. "
                  "The chest opened. Inside lay a pistol wrapped in oilcloth, and the pistol was "
                  "loaded.\n\"The Harbour Master left this,\" said Jonah. Old Briggs from "
                  "Saltmarsh watched from the door.\n"),
    ("Rain", "The rain kept on.\n"),
    ("Sleep", "Mara slept badly.\n"),
    ("The Reef", "The old man told her what he saw on the reef.\n"),
    ("Nets", "Jonah mended the nets.\n"),
    ("The Shot", "The pistol went off in the dark. A stranger with a red umbrella stood on the "
                 "quay.\n"),
]
PASSAGE = TEXTS[3][1]
DIGESTS = {
    "c1": ("SCENE | Mara | Mara finds a key | she has a secret | \"Mara found a brass key\"\n"
           "SETUP | Mara hides a brass key | \"Mara found a brass key\"\n"
           "SETUP | her father's letter lies unopened | \"Her father's letter lay on the table\"\n"),
    "c2": ("SCENE | Mara | Jonah warns her | a summons | \"Jonah came in from the rain\"\n"
           "SETUP | the Harbour Master summons Mara | \"The Harbour Master wants you\"\n"
           "PAYOFF | Mara reads her father's letter | \"Mara read her father's letter at last\"\n"),
    "c7": ("SCENE | Mara | Briggs talks | a confession | \"The old man told her\"\n"
           "PAYOFF | Briggs confesses what he saw | \"The old man told her what he saw\"\n"),
    "c9": ("SCENE | Mara | the shot | a stranger | \"The pistol went off\"\n"
           "SETUP | a stranger with a red umbrella watches | \"A stranger with a red umbrella\"\n"),
}
OWN_DIGEST = ("SCENE | Mara | the chest is opened | a weapon | \"Mara turned the brass key\"\n"
              "SETUP | a loaded pistol in the chest | \"Inside lay a pistol wrapped in oilcloth\"\n"
              "PAYOFF | the brass key opens the chest | \"Mara turned the brass key\"\n")
REPLY = ("[THINK]a chest[/THINK]\n"
         "SETUP: \"Inside lay a pistol wrapped in oilcloth\" [1] | THREAT | someone will fire it\n"
         "SETUP: \"Old Briggs from Saltmarsh watched from the door\" [2] | SECRET | Briggs knows "
         "something\n"
         "SETUP: \"The chest opened.\" [1] | QUESTION | what else the chest holds\n"
         "SETUP: \"the lighthouse burned at midnight\" [1] | THREAT | invented\n"
         "PAYOFF: 1 | \"Mara turned the brass key in the lock\" [1] | FULLY\n"
         "PAYOFF: 2 | \"The Harbour Master left this\" [2] | PARTLY\n"
         "PAYOFF: 7 | \"the key stuck\" [1] | FULLY\n")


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


def _project(tmp_path, kind="novel", texts=TEXTS, digests=True):
    p = WriterProject(name="The Light", manuscript=Manuscript(title="The Light"))
    p.project_path = str(tmp_path / "The Light.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id=f"c{i}", number=i, title=t, content=x)
                             for i, (t, x) in enumerate(texts, 1)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="a harbour pilot", secret="she sank the boat herself"),
                    Character(id="j", name="Jonah", character_type="major")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    if digests:
        _digests(p)
    return p


def _digests(p, which=DIGESTS):
    """The book check's digests, made as the book check makes them."""
    from src.ai import chapter_digest
    for cid, reply in which.items():
        ch = next(c for c in p.manuscript.chapters if c.id == cid)
        chapter_digest.for_project(p, None, texts={cid: ch.content}).ensure(
            FakeLLM(reply), ch, ch.content)


def _editor(app, p, chapter=3):
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(p.manuscript.chapters[chapter], project=p)
    ed.resize(1440, 900)
    ed.show()
    app.processEvents()
    return ed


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


def _with_model(monkeypatch, llm):
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice(llm.model, "mlx:" + llm.model, "session"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: llm)


def _readiness_bytes(p):
    path = rs.readiness_path(p)
    return path.read_bytes() if path.exists() else b""


def _passage(text=PASSAGE):
    return cp.Passage(text.strip(), 0, True, "The Chest")


def _chapter(p, n=4):
    return p.manuscript.chapters[n - 1]


# ── The module pattern ─────────────────────────────────────────────────

def test_prompt_20_is_in_the_one_registry_from_its_own_module():
    from src.data import answer_scores
    from src.ai import callbacks
    p = cp.PROMPTS["setups"]
    assert (p.number, p.piece, p.temperature, p.max_tokens, p.reading) == (20, "C.18", 0.2, 700,
                                                                           True)
    assert cp.PROMPT_MODULES[-1] == "prompts_setups" and ps.cp is cp
    assert ct.RUNNERS[ct.SETUPS] is ct.model_setups and ct.NOTES[ct.SETUPS] == "setups"
    assert ct.TITLES[ct.SETUPS] == "Setups and payoffs" and ct.SETUPS in ct.PASSAGE_KINDS
    assert ct.SETUPS not in ct.NOT_STORED and ct.SETUPS not in ct.NO_MODEL
    assert answer_scores.label("model:setups|scan") == "The scan's setup notes"
    # G.18's one list of promise phrases, and its scans, made public (no copy).
    assert callbacks.promise_phrases() is callbacks.PROMISE_PHRASES
    assert sp.cb.returns is callbacks._returns and sp.cb.names_in is callbacks._names_in


# ── The scan ───────────────────────────────────────────────────────────

def test_the_scan_names_only_here_returns_here_and_comes_back_later(tmp_path):
    p = _project(tmp_path, digests=False)
    got = {t["label"]: t for t in sp.scan(p, _passage(), _chapter(p))}
    assert got["Saltmarsh"]["part"] == "only" and sp.part_line(got["Saltmarsh"]) == "only here"
    assert got["Harbour Master"]["part"] == "returns"
    assert sp.part_line(got["Harbour Master"]) == "first in chapter 2"
    assert got["the brass key"]["part"] == "returns" and got["the brass key"]["first"] == "chapter 1"
    assert got["a pistol"]["part"] == "later" and sp.part_line(got["a pistol"]) == "again in chapter 9"
    assert got["the sea chest"]["part"] == "only" and got["the sea chest"]["count"] == 2
    # A character with a page is not a thing; a thing named once is not either.
    assert "Mara" not in got and "Jonah" not in got and "the lock" not in got
    assert not any(t["label"].endswith("oilcloth") for t in got.values())


def test_each_part_is_shown_only_at_two_in_five_and_the_figure_is_the_scorers():
    import score_character_tests as sct
    scan = sct.score_setups_scan()
    s = ps.SETUPS_SCAN_SCORE
    assert scan["manuscripts"] == s["manuscripts"] and scan["marked"] == s["marked"]
    assert scan["together"] == s["together"]
    for part in ps.PARTS:
        assert scan[part] == s[part]
        assert ps.part_meets(part) == (s[part]["right"] >= 0.4 * s[part]["named"] > 0)
    assert not ps.part_meets("only") and ps.part_meets("returns") and ps.part_meets("later")
    # G.19: names that open a sentence are read too (19 → 20).
    assert "together they find 20 of the 26" in ps.scan_figure()


# ── Prompt 20 ──────────────────────────────────────────────────────────

def test_the_prompt_holds_earlier_setups_only_less_those_paid(tmp_path):
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    res = sp.model_setups(llm, p, _passage(), _chapter(p), text=PASSAGE)
    assert len(llm.calls) == 1                                  # looking ahead asks nothing
    system, user = llm.calls[0]["system"], llm.calls[0]["prompt"]
    assert system.startswith(ps.SETUPS_SYSTEM) and "only the earlier setups you are given" in system
    assert "[1] Mara hides a brass key (chapter 1) — \"Mara found a brass key\"" in user
    assert "[2] the Harbour Master summons Mara (chapter 2)" in user
    assert "[3]" not in user
    assert "letter" not in user.split("THE PASSAGE")[0]          # paid off in chapter 2
    assert "umbrella" not in user and "Briggs confesses" not in user   # never a later chapter
    assert "sank the boat" not in user and "harbour pilot" not in user  # nothing private
    assert "(up to 6)" in user and "Quote only words that are in the passage." in user
    assert res["given"] == 2


def test_setup_and_payoff_parse_and_a_number_not_in_the_list_is_dropped(tmp_path):
    p = _project(tmp_path)
    res = sp.model_setups(FakeLLM(REPLY), p, _passage(), _chapter(p), text=PASSAGE)
    setups = [i for i in res["items"] if i["field"] == "setup"]
    payoffs = [i for i in res["items"] if i["field"] == "payoff"]
    assert [s["type"] for s in setups] == ["THREAT", "SECRET", "QUESTION"]
    assert setups[0]["quote"] == "Inside lay a pistol wrapped in oilcloth"
    assert PASSAGE[setups[0]["start"]:setups[0]["end"]] == setups[0]["quote"]
    assert [(x["number"], x["how"]) for x in payoffs] == [(1, "FULLY"), (2, "PARTLY")]
    assert payoffs[0]["earlier"]["what"] == "Mara hides a brass key"
    assert payoffs[0]["earlier"]["label"] == "chapter 1" and payoffs[0]["earlier"]["id"] == "c1"
    assert res["bad_number"] == 1 and res["dropped"] == 2     # 7 is not in the list; the lighthouse
    # The app looks ahead: in a later chapter's text, in a later digest, or not at all.
    ahead = {s["quote"][:12]: s["ahead"] for s in setups}
    assert ahead["Inside lay a"] == {"in": "chapter 9", "id": "c9", "by": "text",
                                     "quote": "The pistol went off in the dark."}
    assert ahead["Old Briggs f"]["in"] == "chapter 7" and ahead["Old Briggs f"]["by"] == "outline"
    assert sp.ahead_words(ahead["Old Briggs f"]) == "returns in chapter 7 (the book check's outline)"
    assert ahead["The chest op"] == {"none": True} and sp.open_question(ahead["The chest op"])
    assert sp.ahead_words(ahead["The chest op"]) == "not returned to in what has been read"


def test_compact_and_bad_replies():
    many = [{"what": f"setup {n}", "quote": "", "label": f"chapter {n}"} for n in range(1, 13)]
    assert len(sp.for_prompt(many, True)) == 8 and sp.for_prompt(many, True)[0]["what"] == "setup 5"
    system, user = ps.setups_prompt(sp.for_prompt(many, True), _passage().numbered(), True)
    assert "(up to 3)" in user and "[8] setup 12 (chapter 12)" in user and "[9]" not in user
    _s, none = ps.setups_prompt([], _passage().numbered())
    assert "(none recorded)" in none
    got = ps.parse_setups("SETUP: NONE\nPAYOFF: NONE\n", _passage(), 0)
    assert got["setup_none"] and got["payoff_none"] and not got["setups"]
    three = ps.parse_setups("\n".join(f"SETUP: \"{q}\" [1] | OBJECT | x" for q in
                                      ("The chest opened.", "the key stuck", "Inside lay a pistol",
                                       "the pistol was loaded")), _passage(), 0, compact=True)
    assert len(three["setups"]) == 3
    for bad in ("", "It sets up a lot.", "BEST: \"The chest\" [1]"):
        with pytest.raises(cp.Unreadable):
            ps.parse_setups(bad, _passage(), 2)


# ── The book check's reading of these words ────────────────────────────

def test_the_book_checks_reading_is_shown_with_no_call_and_ask_reads_afresh(
        app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    _digests(p, {"c4": OWN_DIGEST})
    before = _readiness_bytes(p)
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        tests_tab.run(ed, ct.SETUPS)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["from_book"] and llm.calls == []                # no call
        html = unescape(panel.tests_label.text())
        assert "From the book check: its outline of this chapter as it is now" in html
        assert "Sets up: a loaded pistol in the chest “Inside lay a pistol wrapped in oilcloth”" \
            in html and "returns in chapter 9" in html
        assert "Pays off: the brass key opens the chest" in html
        assert "Ask Cydonia 24B about these lines" in html
        tests_cards.on_link(panel, f"setupsbook:{res['_id']}:p0")
        assert ed.editor.textCursor().selectedText() == "Mara turned the brass key"
        assert ct.stored(p, "c4") == [] and _readiness_bytes(p) == before   # not kept again
        tests_cards.on_link(panel, f"setupsask:{res['_id']}")
        _settle(app, ed)
        assert len(llm.calls) == 1 and panel._tests[0]["by"] == ct.MODEL
        assert not panel._tests[0].get("from_book")
        html = unescape(panel.tests_label.text()).split("</div>")[0]
        assert "<b>The book check recorded here</b><span style='color:#6b7280'> (Cydonia " \
               "24B)</span>:" in html                                     # beside
    finally:
        ed.close()


def test_the_stored_digests_are_unchanged_byte_for_byte_after_a_run(tmp_path):
    p = _project(tmp_path)
    before = json.loads(_readiness_bytes(p))
    raw = _readiness_bytes(p)
    sp.plain_setups(p, _passage(), _chapter(p), text=PASSAGE)
    assert _readiness_bytes(p) == raw
    res = sp.model_setups(FakeLLM(REPLY), p, _passage(), _chapter(p), text=PASSAGE)
    assert ct.store(p, res)
    after = json.loads(_readiness_bytes(p))
    assert {k: v for k, v in after.items() if k != ct.KEY} == before and ct.KEY not in before


# ── Every tier ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout", "unbuilt"])
def test_every_tier_without_a_working_model_gives_the_scan_and_stores_nothing(
        app, tmp_path, monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    before = _readiness_bytes(p)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("It sets up a lot, really."),
               "timeout": FakeLLM(REPLY, wait=2.5), "unbuilt": FakeLLM(REPLY)}[failure]
        _with_model(monkeypatch, llm)
        if failure == "unbuilt":
            monkeypatch.setattr(ct, "build_llm", lambda chosen: None)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        tests_tab.run(ed, ct.SETUPS)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["kind"] == "setups" and res["by"] == ct.SCAN
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time",
                 "unbuilt": "Here is what the app can show without it."}
        assert words[failure] in res["notice"]
        html = unescape(panel.tests_label.text())
        assert "<b>Setups and payoffs</b> · the scene at the cursor from “The Chest” · " \
               "<b>Scan</b>" in html
        assert "<b>Returns here</b>" in html and "(first met in an earlier chapter; a scan):" in html
        assert "“the brass key” <a href='go:" in html and "first in chapter 1" in html
        assert "“Harbour Master”" in html and "first in chapter 2" in html
        assert "<b>Comes back later</b>" in html and "again in chapter 9" in html
        assert "Not shown: things named only here (below two in five" in html
        assert "Saltmarsh" not in html                      # only here: below the bar
        assert "a model reads this." in html and "Open Setups never paid off" in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c4") == []      # T9
        assert _readiness_bytes(p) == before                    # readiness and the digests
        assert ed.editor.toPlainText() == PASSAGE               # T10
    finally:
        ed.close()


def test_no_stored_readings_and_nothing_to_follow_is_never_empty(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path, texts=[("Alone", "The rain kept on. It was a quiet day.\n")],
                 digests=False)
    ed = _editor(app, p, 0)
    try:
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.SETUPS)
        assert res["kind"] == "setups" and res["items"] == [] and res["later_parts"] == 0
        html = unescape(ed.companion.panel.tests_label.text())
        assert "No name or thing here that the scan follows" in html
        assert "a model reads this." in html and "Open Setups never paid off" in html
    finally:
        ed.close()


def test_a_models_reading_is_drawn_kept_and_scored_once(app, tmp_path, monkeypatch):
    from src.data import check_outcomes as co
    from src.ui import setups_card, tests_cards, tests_tab
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        tests_tab.run(ed, ct.SETUPS)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert len(llm.calls) == 1
        html = unescape(panel.tests_label.text())
        assert "<b>Setups and payoffs</b> · the scene at the cursor from “The Chest” · " \
               "<b>Cydonia 24B</b>" in html
        assert "<b>Sets up</b>:" in html and "— threat: someone will fire it" in html
        assert "returns in chapter 9" in html
        assert ("not returned to in what has been read: is it paid off later, or left open on "
                "purpose?<span style='color:#6b7280'> (a question)") in html and ">Meant</a>" in html
        assert "<b>Pays off</b>:" in html
        assert "— fully: Mara hides a brass key<span style='color:#6b7280'> (chapter 1)" in html
        assert "— partly: the Harbour Master summons Mara<span style='color:#6b7280'> (chapter 2)" \
            in html
        assert "Asked against 2 earlier setups the book check recorded" in html
        assert "1 payoff named a setup not in the list (dropped)." in html
        assert "2 dropped: quote not in the text" in html
        kept = ct.stored(p, "c4")[0]
        assert kept["kind"] == "setups" and not [k for k in kept if k.startswith("_")]
        assert [i["field"] for i in kept["items"]] == ["setup"] * 3 + ["payoff"] * 2
        q = next(i for i, it in enumerate(res["items"]) if sp.open_question(it.get("ahead")))
        assert tests_cards.score(panel, res, f"s{q}", True, intended=True)
        assert not tests_cards.score(panel, res, f"s{q}", False)            # once
        check = ct.check_for(res)
        assert check == "model:setups|mlx-community/Cydonia-24B-v3.1-4bit"
        assert co.outcome(p, check).answers == 1
        assert tests_cards.go_to(panel, res, f"{q}:q")
        assert ed.editor.textCursor().selectedText() == "The chest opened"
        assert ed.editor.toPlainText() == PASSAGE                          # T10
        # Open another chapter without a window: the card says where.
        pay = next(i for i, it in enumerate(res["items"]) if it["field"] == "payoff")
        tests_cards.on_link(panel, f"setupsgo:{res['_id']}:{pay}:earlier")
        assert "Open that chapter in Write to see it: “Mara found a brass key”" in \
            unescape(panel.tests_label.text())
        # No main window here: the card's fallback would find one an earlier
        # test in the same worker left open (found by N.2's parallel run).
        from src.ui import analysis_menu
        monkeypatch.setattr(analysis_menu, "main_window_of", lambda _w: None)
        tests_cards.on_link(panel, f"setupsopen:{res['_id']}")
        assert "Setups never paid off is in Revise ▸ Critique: select the whole manuscript's" \
            in unescape(panel.tests_label.text())
        # A kept reading drawn again reads the same, the book check's beside read again.
        lines = setups_card.lines(panel, dict(kept, _id=999), PASSAGE)
        assert any("Pays off" in l for l in lines)
    finally:
        ed.close()


def test_the_scans_notes_count_under_scan(app, tmp_path, monkeypatch):
    from src.data import check_outcomes as co
    from src.ui import tests_cards, tests_tab
    monkeypatch.setitem(ps.SETUPS_SCAN_SCORE, "only", {"named": 10, "right": 5})
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.SETUPS)
        panel = ed.companion.panel
        html = unescape(panel.tests_label.text())
        assert "<b>Only here</b>" in html and "(named in no other chapter; a scan):" in html
        assert "“Saltmarsh”" in html and "— only here" in html
        only = next(i for i, it in enumerate(res["items"]) if it["field"] == "only")
        assert tests_cards.score(panel, res, f"o{only}", False)
        assert co.outcome(p, "model:setups|scan").answers == 1
        assert ct.stored(p, "c4") == []
    finally:
        ed.close()


# ── A series: G.18's promises ──────────────────────────────────────────

def test_a_podcast_reads_the_promises_made_here_and_returned_to(app, tmp_path):
    from src.ui import tests_tab
    eps = [("Low Tide", "HOST: Tonight, the ferry. And the lighthouse keeper's diary: more on "
                        "that later.\n"),
           ("The Diary", "HOST: We found the lighthouse keeper's diary in a box at the "
                         "museum. We'll come back to the harbour fire next week.\n"),
           ("Ash", "HOST: The ferry sank in 1952.\n")]
    p = _project(tmp_path, kind="podcast", texts=eps, digests=False)
    ed = _editor(app, p, 1)
    try:
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.SETUPS)
        back = [i for i in res["items"] if i["field"] == "back"]
        here = [i for i in res["items"] if i["field"] == "promise"]
        assert back and "diary" in back[0]["quote"] and back[0]["label"] == "episode 1"
        assert len(here) == 1 and "harbour fire" in here[0]["quote"]
        assert sp.ahead_words(here[0]["ahead"]) == "not returned to in what has been read"
        html = unescape(ed.companion.panel.tests_label.text())
        assert "<b>Promises</b>" in html and "Returns to a promise from episode 1" in html
        assert "Promised here: “We'll come back to the harbour fire next week.”" in html
        assert "In a series, the promises made here" in ed.tests_row.setups.toolTip()
        # The model is given the earlier promise as a setup it may pay off.
        earlier = sp.earlier_setups(p, p.manuscript.chapters[1], sp.parts(
            p, p.manuscript.chapters[1])[0], eps[1][1])
        assert earlier and earlier[0]["promise"] and earlier[0]["label"] == "episode 1"
    finally:
        ed.close()


def test_a_later_book_is_never_earlier_and_an_earlier_book_is(tmp_path):
    from src.data import book_order as bo
    p = _project(tmp_path, digests=False)
    two = p.create_subproject("The Fall")
    two.manuscript.chapters = [Chapter(id="f1", number=1, title="After",
                                       content="Mara kept the pistol under her pillow.\n")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    assert bo.set_order(p, [None, two.id])
    earlier, later = sp.parts(p, _chapter(p))
    assert [x["id"] for x in earlier] == ["c1", "c2", "c3"]
    assert [x["id"] for x in later][-1] == "f1" and later[-1]["label"] == "chapter 1 of The Fall"
    earlier2, later2 = sp.parts(p, two.manuscript.chapters[0])
    assert [x["id"] for x in earlier2][:2] == ["c1", "c2"] and later2 == []


# ── The row ────────────────────────────────────────────────────────────

def test_reader_menu_holds_setups_and_payoffs_after_reader_engagement(app, tmp_path):
    p = _project(tmp_path, digests=False)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert not row.objections.isVisible()            # Z.7: an argued form's only, hidden here
        assert [a.text() for a in row.reader.menu().actions() if a.isVisible()] == [
            "Cold read", "Hook and opening", "Pacing and tension", "Reader engagement",
            "Setups and payoffs"]
        assert row.setups.toolTip().startswith("Setups and payoffs: what the highlight")
        assert "together they find 20 of the 26" in row.setups.toolTip()   # G.19: 19 → 20
        assert "Setups and payoffs" in row.reader.toolTip()
    finally:
        ed.close()


@pytest.mark.parametrize("kind", ["journalism", "true_novel"])
def test_a_true_story_offers_it_in_reader(app, tmp_path, kind):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="novel" if kind == "true_novel" else kind, digests=False)
    if kind == "true_novel":
        pk.set_true_story(p, True)
    ed = _editor(app, p)
    try:
        ed.tests_row.sync()
        assert not ed.tests_row.reader.isHidden()
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.SETUPS)
        assert res is not None and res["kind"] == "setups"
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
        res = tests_tab.run(ed, ct.SETUPS)
        assert res is not None and res["kind"] == "setups" and res["by"] == ct.SCAN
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
            assert tests_tab.run(ed, ct.SETUPS)["kind"] == "setups"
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
    p = _project(tmp_path, digests=False)
    plain = sp.plain_setups(p, _passage(), _chapter(p), text=PASSAGE)
    assert not ct.store(p, plain) and cps._tests_line(p) == ""        # never kept
    res = sp.model_setups(FakeLLM(REPLY), p, _passage(), _chapter(p), text=PASSAGE)
    assert ct.store(p, res)
    assert "setups" in cps._tests_line(p)


def test_the_scorer_with_a_fake_model():
    import score_character_tests as sct

    def reply(prompt):
        if "Thornfield" in prompt or "east wing" in prompt:
            return "nonsense"
        return "SETUP: NONE\nPAYOFF: 1 | \"the\" [1] | FULLY\nPAYOFF: 9 | \"x\" [1] | FULLY"
    got = sct.score_setups_model(FakeLLM(reply), compact=True)
    assert got["manuscripts"] == 8 and got["unreadable"] == 1
    assert got["bad_number"] == 7 and got["paid"] >= got["paid_right"]
    assert "| Payoffs right |" in sct.setups_table(sct.score_setups_scan(), {"x": got})
