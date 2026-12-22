"""C.17: Reader engagement, on a passage. The scan (where a reader may drift:
a long paragraph with no dialogue or action, a run of sentences that look
back, a stretch the Overly descriptive scan nominates; each from its own
module, each shown at two in five); prompt 19 with a fake model (in its own
module, registered in the one registry; one mark per paragraph; a LOST ME not
in the text dropped); the book check's pull for the chapter beside, when its
digest is current, never made or written; "one reader's view" on every card;
Copy for a reader; every tier (T1 to T11); 👁 Reader ▾'s order; a project from
before. Fake models only: no model is loaded.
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
from src.ai import prompts_engage as pe
from src.ai import reader_engagement as re_
from src.data import readiness_state as rs
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

LONG = ("The lighthouse stood at the end of the spit, a white tower banded in red, with a "
        "gallery around the lamp room and a weathervane above it in the shape of a fish. Its "
        "base was a ring of grey stone, older than the tower, and around that ring the keepers "
        "of a hundred years had planted thrift and sea campion, which grew pink and white in "
        "the cracks. The door was painted green. There were eleven windows on the seaward side "
        "and four on the landward side, each with a deep sill, and each sill held a jar of sea "
        "glass, sorted by colour: brown, green, white, and a single jar of blue that was only a "
        "quarter full. The path to the door was laid with flat stones from the beach, and the "
        "stones were worn smooth in the middle where the boots of the keepers had gone back and "
        "forth. A bench of silvered driftwood sat beside the door, facing the harbour, and a "
        "rusted bell hung from a bracket over the bench. Above the bell a gull's nest of weed "
        "and rope was wedged into the bracket, empty now, its owners long gone south for the "
        "winter months ahead.")
PIER = (LONG + "\n\"Anyone here?\" Tom called.\n"
        "The green door swung open on its own, and a dog the size of a calf came out growling.\n")
LOW = "Mara mended the nets on the pier.\n\"You'll freeze,\" said Jonah.\n"
BRISK = ("\"Where's the key?\"\n\"I gave it to you.\"\n\"You gave me the car key.\"\n"
         "Sam opened his hand. It was empty. \"Then somebody took it,\" he said.\n")
BACK = ("Ella pushed the gate open.\n"
        "Her father had built the gate the summer she turned nine. He had always said it would "
        "outlast the house. Years ago he had painted it blue.\n"
        "\"You're late,\" said a voice.\n")
REPLY = ("[THINK]a lighthouse[/THINK]\n"
         "P: 1 | SKIMMED\nP: 2 | HELD\nP: 3 | HELD\n"
         "BEST: \"a dog the size of a calf came out growling\" [3] | a shock\n"
         "LOST ME: \"There were eleven windows on the seaward side\" [1] | a list of windows\n"
         "LOST ME: \"the keeper played the violin every night\" [1] | invented\n"
         "PULL: 4\n")
DIGEST = ("SCENE | Tom | Tom finds the lighthouse | a dog guards it | \"The lighthouse stood\"\n"
          "READER | 2 | a long look before anything happens | \"The door was painted green.\"\n")
ONE_VIEW = "One reader's view, never a prediction of where real readers stop."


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


def _project(tmp_path, kind="novel", pier=PIER, low=LOW):
    p = WriterProject(name="The Light", manuscript=Manuscript(title="The Light"))
    p.project_path = str(tmp_path / "The Light.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=low),
                             Chapter(id="c2", number=2, title="The Light", content=pier)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="a harbour pilot", secret="she sank the boat herself"),
                    Character(id="t", name="Tom", character_type="major")]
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


def _digest(p, text=PIER):
    """The book check's digest of chapter 2, made as the book check makes it."""
    from src.ai import chapter_digest
    entry = chapter_digest.for_project(p, None, texts={"c2": text}).ensure(
        FakeLLM(DIGEST), p.manuscript.chapters[1], text)
    assert entry["reader"]["pull"] == 2
    return entry


def _passage(text=PIER):
    return cp.Passage(text.strip(), 0, True, "The Light")


# ── The module pattern ─────────────────────────────────────────────────

def test_prompt_19_is_in_the_one_registry_from_its_own_module():
    from src.ai import chapter_digest, cold_read
    from src.data import answer_scores
    p = cp.PROMPTS["engage"]
    assert (p.number, p.piece, p.temperature, p.max_tokens, p.reading) == (19, "C.17", 0.2, 700,
                                                                           True)
    assert "prompts_engage" in cp.PROMPT_MODULES and pe.cp is cp
    assert ct.RUNNERS[ct.ENGAGE] is ct.model_engage and ct.NOTES[ct.ENGAGE] == "engage"
    assert ct.TITLES[ct.ENGAGE] == "Reader engagement" and ct.ENGAGE in ct.PASSAGE_KINDS
    assert ct.ENGAGE not in ct.NOT_STORED and ct.ENGAGE not in ct.NO_MODEL
    assert answer_scores.label("model:engage|scan") == "The scan's engagement notes"
    # The pull is the Reader's pull scale; Copy for a reader is C.6's, with three questions.
    assert pe.pull_scale() == chapter_digest.PULL_SCALE
    copied = re_.reader_copy("Words.")
    assert copied.startswith("Words.\n\n---\n") and copied.count("\n1. ") == 1
    assert "3. Would you read on after the last line?" in copied
    assert "\n6. " in cold_read.reader_copy("Words.")          # Cold read's six, unchanged


# ── The scan ───────────────────────────────────────────────────────────

def test_the_scan_names_a_long_still_paragraph_and_not_a_brisk_exchange():
    assert len(LONG.split()) > 200
    got = re_.scan(None, _passage())
    assert [(d["reason"], d["para"]) for d in got] == [("long", 1)]
    assert re_.reason_words(got[0]) == "over 150 words with no dialogue and no action"
    assert re_.scan(None, cp.Passage(BRISK.strip())) == []
    # The same paragraph with a line of dialogue in it is not named.
    assert re_.scan(None, cp.Passage(LONG.replace("The door was painted green.",
                                                  "\"Green,\" he said.")))[:1] == []


def test_the_scan_names_a_run_of_looking_back_and_description_it_would_trim():
    from src.ai import overdescription
    from src.ai.readiness_checks import opening as op
    got = re_.scan(None, cp.Passage(BACK.strip()))
    assert [(d["reason"], d["para"], d["n"]) for d in got] == [("back", 2, 3)]
    assert len(op.looking_back(BACK)) == 3                       # the book check's own scan
    # One sentence that looks back is not a run.
    one = "Hal climbed the ladder. He had hidden the money there years ago. He knelt."
    assert re_.scan(None, cp.Passage(one)) == []
    told = ("The house was very old and almost too quiet. The hallway seemed impossibly long "
            "and somehow sad.\n\"Hello?\" Nell said.")
    assert len(overdescription.scan(told)) == 2
    got = re_.scan(None, cp.Passage(told))
    assert [(d["reason"], d["para"]) for d in got] == [("described", 1)]


def test_each_part_is_shown_only_at_two_in_five_and_the_figure_is_the_scorers():
    import score_character_tests as sct
    scan = sct.score_engage_scan()
    s = pe.ENGAGE_SCAN_SCORE
    assert scan["marked"] == s["marked"] and scan["paragraphs"] == s["paragraphs"]
    assert scan["together"] == s["together"]
    for part in pe.PARTS:
        assert scan[part] == s[part]
        assert pe.part_meets(part) == (s[part]["right"] >= 0.4 * s[part]["named"] > 0)
    assert "together they find 4 of the 9 marked drifts" in pe.scan_figure()


def test_a_part_below_two_in_five_is_not_shown(app, tmp_path, monkeypatch):
    from src.ui import tests_tab
    monkeypatch.setitem(pe.ENGAGE_SCAN_SCORE, "long", {"named": 10, "right": 1})
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.ENGAGE)
        assert res["by"] == ct.SCAN and not [i for i in res["items"] if i["reason"] == "long"]
        html = unescape(ed.companion.panel.tests_label.text())
        assert "Not shown: long paragraphs with no dialogue or action" in html
        assert "<b>What the text shows</b>: 3 paragraphs" in html
    finally:
        ed.close()


# ── Prompt 19 ──────────────────────────────────────────────────────────

def test_prompt_19_parses_one_mark_per_paragraph_and_drops_quotes_not_in_the_text(tmp_path):
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    res = re_.model_engage(llm, p, _passage(), p.manuscript.chapters[1], text=PIER)
    system, user = llm.calls[0]["system"], llm.calls[0]["prompt"]
    assert system.startswith(pe.ENGAGE_SYSTEM) and "ordinary reader" in system
    assert "P: <number> | HELD, DRIFTED or SKIMMED" in user and "up to 3" in user
    assert pe.pull_scale() in user and "Quote only words that are in the passage." in user
    assert "sank the boat" not in user and "harbour pilot" not in user        # nothing private
    assert res["marks"] == ["skimmed", "held", "held"] and res["pull"] == 4
    assert res["dropped"] == 1                                    # the violin is not in the text
    best = next(i for i in res["items"] if i["field"] == "best")
    lost = [i for i in res["items"] if i["field"] == "lost"]
    assert best["para"] == 3 and PIER[best["start"]:best["end"]] == best["quote"]
    assert len(lost) == 1 and lost[0]["quote"] == "There were eleven windows on the seaward side"
    assert lost[0]["why"] == "a list of windows" and lost[0]["para"] == 1


def test_compact_reads_one_lost_me_groups_over_12_and_bad_replies():
    many = cp.Passage("\n".join(f"Line {n} of the long scene went by." for n in range(1, 15)))
    system, user = pe.engage_prompt(many.numbered(), 14, compact=True)
    assert "one line for each group of 3 paragraphs" in user and "one LOST ME line" in user
    got = pe.parse_engage("P: 1 | HELD\nP: 4 | DRIFTED\nP: 7 | skimmed\n"
                          "LOST ME: \"Line 5 of the long scene\" [5] | slow\n"
                          "LOST ME: \"Line 8 of the long scene\" [8] | slower\nPULL: 2",
                          many, compact=True)
    assert got["grouped"] and got["marks"][:9] == ["held"] * 3 + ["drifted"] * 3 + ["skimmed"] * 3
    assert got["marks"][9:] == [None] * 5 and len(got["lost"]) == 1 and got["pull"] == 2
    none = pe.parse_engage("P: 1 | HELD\nLOST ME: NONE\n", _passage())
    assert none["lost_none"] and none["pull"] is None and none["marks"][1] is None
    for bad in ("", "I liked it a lot.", "BEST: \"The door\" [1] | x\nPULL: 3"):
        with pytest.raises(cp.Unreadable):
            pe.parse_engage(bad, _passage())


# ── The book check's pull, beside ──────────────────────────────────────

def test_the_book_checks_pull_is_shown_beside_when_current_and_left_out_when_stale(
        app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    _digest(p)
    before = _readiness_bytes(p)
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        tests_tab.run(ed, ct.ENGAGE)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and len(llm.calls) == 1      # the digest is not the answer
        html = unescape(panel.tests_label.text())
        assert "<b>Pull</b> after the last line: 4 of 5" in html
        assert ("<b>The book check's pull</b> for this chapter: 2 of 5 (Cydonia 24B): a long "
                "look before anything happens") in html
        assert "“The door was painted green.” <a href='engagebook:" in html
        tests_cards.on_link(panel, f"engagebook:{res['_id']}:book")
        assert ed.editor.textCursor().selectedText() == "The door was painted green."
        kept = ct.stored(p, "c2")[0]
        assert kept["kind"] == "engage" and "_book" not in kept   # read again, never kept
        # The words change: the digest is stale, and its pull is left out.
        ed.editor.setPlainText(PIER.replace("Tom called", "Tom shouted"))
        app.processEvents()
        assert re_.book_pull(p, ed.chapter, ed.editor.toPlainText()) is None
        _cursor(ed, 3)
        ct.set_session(None)
        monkeypatch.setattr(ct, "choice", lambda: None)
        tests_tab.run(ed, ct.ENGAGE)
        html = unescape(panel.tests_label.text())
        first = html.split("</div>")[0]
        assert "The book check's pull" not in first and ONE_VIEW in first
    finally:
        ed.close()
    after = rs.load(p)
    assert "results" not in rs.stored_chapter(p, None, "c2")     # nothing toward readiness
    # The digest itself was never written by a run.
    assert {k: v for k, v in after.items() if k != ct.KEY} == \
        {k: v for k, v in __import__("json").loads(before or b"{}").items() if k != ct.KEY}


# ── Every tier ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout", "unbuilt"])
def test_every_tier_without_a_working_model_gives_the_scan_and_stores_nothing(
        app, tmp_path, monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    _digest(p)
    before = _readiness_bytes(p)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("I enjoyed it, mostly."),
               "timeout": FakeLLM(REPLY, wait=2.5), "unbuilt": FakeLLM(REPLY)}[failure]
        _with_model(monkeypatch, llm)
        if failure == "unbuilt":
            monkeypatch.setattr(ct, "build_llm", lambda chosen: None)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        tests_tab.run(ed, ct.ENGAGE)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["kind"] == "engage" and res["by"] == ct.SCAN
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time",
                 "unbuilt": "Here is what the app can show without it."}
        assert words[failure] in res["notice"]
        html = unescape(panel.tests_label.text())
        assert "<b>Reader engagement</b> · the scene at the cursor from “The Light” · " \
               "<b>Scan</b>" in html
        assert "Where a reader may drift (a scan):" in html
        assert "Paragraph 1, over 150 words with no dialogue and no action: " in html
        assert "<b>What the text shows</b>: 3 paragraphs, 4 to 203 words" in html
        assert "dialogue 1% of the words" in html
        assert "<b>The book check's pull</b> for this chapter: 2 of 5" in html
        assert "a model reads this." in html and ONE_VIEW in html
        assert "Copy for a reader" in html and "Open Reader's pull" in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []      # T9
        assert _readiness_bytes(p) == before                    # readiness and the digest
        assert ed.editor.toPlainText() == PIER                  # T10
    finally:
        ed.close()


def test_a_models_reading_is_drawn_kept_and_scored_once(app, tmp_path, monkeypatch):
    from src.data import check_outcomes as co
    from src.ui import engage_card, tests_cards, tests_tab
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        tests_tab.run(ed, ct.ENGAGE)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        html = unescape(panel.tests_label.text())
        assert "<b>Reader engagement</b> · the scene at the cursor from “The Light” · " \
               "<b>Cydonia 24B</b>" in html
        assert "<b>Paragraph by paragraph</b> (2 held, 1 skimmed): " in html and "○●●" in html
        assert "<b>Best</b>: paragraph 3: “a dog the size of a calf came out growling”" in html
        assert "<b>Lost me</b>: paragraph 1: “There were eleven windows" in html
        assert "(the model's note)" in html and "1 dropped: quote not in the text" in html
        assert ONE_VIEW in html and "The book check's pull" not in html
        kept = ct.stored(p, "c2")[0]
        assert kept["kind"] == "engage" and kept["marks"] == ["skimmed", "held", "held"]
        assert kept["pull"] == 4 and not [k for k in kept if k.startswith("_")]
        lost = next(i for i, it in enumerate(res["items"]) if it["field"] == "lost")
        assert tests_cards.score(panel, res, f"l{lost}", False)
        assert not tests_cards.score(panel, res, f"l{lost}", True)     # once
        check = ct.check_for(res)
        assert check == "model:engage|mlx-community/Cydonia-24B-v3.1-4bit"
        assert co.outcome(p, check).answers == 1
        assert tests_cards.go_to(panel, res, f"{lost}:q")
        assert ed.editor.textCursor().selectedText() == \
            "There were eleven windows on the seaward side"
        assert ed.editor.toPlainText() == PIER                          # T10
        # A kept reading drawn again: the card reads the same, the line always there.
        again = dict(kept, _id=999)
        lines = engage_card.lines(panel, again, PIER)
        assert any(ONE_VIEW in unescape(l) for l in lines) and any("Lost me" in l for l in lines)
    finally:
        ed.close()


def test_the_scans_notes_count_under_scan_and_copy_for_a_reader(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    from src.data import check_outcomes as co
    from src.ui import analysis_menu
    # This editor has no main window. An earlier test's main window waiting
    # to be deleted (deleteLater) is still a top-level window, and the link
    # would find it among them (8.1b: seen when the new test file changed
    # which tests share a worker; L.2 saw the same in test_hook_opening).
    monkeypatch.setattr(analysis_menu, "main_window_of", lambda w: None)
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.ENGAGE)
        panel = ed.companion.panel
        drift = next(i for i, it in enumerate(res["items"]) if it["field"] == "drift")
        assert tests_cards.score(panel, res, f"d{drift}", True)
        assert co.outcome(p, "model:engage|scan").answers == 1
        tests_cards.on_link(panel, f"engagecopy:{res['_id']}")
        copied = QApplication.clipboard().text()
        assert copied.startswith(LONG[:40]) and "1. Where were you held?" in copied
        assert "Nothing was sent." in unescape(panel.tests_label.text())
        tests_cards.on_link(panel, f"engageopen:{res['_id']}")
        assert "Reader's pull is in Revise ▸ Critique: select this chapter" in \
            unescape(panel.tests_label.text())
        tests_cards.on_link(panel, f"engagebook:{res['_id']}:long")
        assert ed.editor.textCursor().selectedText().startswith("The lighthouse stood")
        assert ct.stored(p, "c2") == []
    finally:
        ed.close()


def test_a_podcast_says_listener_and_has_no_dialogue_share(app, tmp_path):
    from src.ui import tests_tab
    script = ("HOST: On the ninth of March every light on Harbour Road went out at once.\n"
              "HOST: Nobody saw the van. Nobody heard it go.\n")
    p = _project(tmp_path, kind="podcast", pier=script)
    ed = _editor(app, p)
    try:
        ed.tests_row.sync()
        assert "where a listener is held" in ed.tests_row.engage.toolTip()
        _cursor(ed, 3)
        res = tests_tab.run(ed, ct.ENGAGE)
        assert res["kind"] == "engage"
        html = unescape(ed.companion.panel.tests_label.text())
        assert "One listener's view, never a prediction of where real listeners stop." in html
        assert "dialogue" not in html.split("What the text shows")[1].split("<br>")[0]
    finally:
        ed.close()


# ── The row ────────────────────────────────────────────────────────────

def test_reader_menu_holds_reader_engagement_after_pacing(app, tmp_path):
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert not row.objections.isVisible()            # Z.7: an argued form's only, hidden here
        assert [a.text() for a in row.reader.menu().actions() if a.isVisible()] == [
            "Cold read", "Hook and opening", "Pacing and tension", "Reader engagement",
            "Setups and payoffs"]                                                    # C.18
        assert row.engage.toolTip().startswith("Reader engagement: where a reader is held")
        assert "4 of the 9 marked drifts" in row.engage.toolTip()
        assert "Reader engagement" in row.reader.toolTip()
    finally:
        ed.close()


@pytest.mark.parametrize("kind", ["journalism", "true_novel"])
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
        res = tests_tab.run(ed, ct.ENGAGE)
        assert res is not None and res["kind"] == "engage"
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
        res = tests_tab.run(ed, ct.ENGAGE)
        assert res is not None and res["kind"] == "engage" and res["by"] == ct.SCAN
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
            assert tests_tab.run(ed, ct.ENGAGE)["kind"] == "engage"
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
    plain = re_.plain_engage(p, _passage(), p.manuscript.chapters[1], text=PIER)
    assert not ct.store(p, plain) and cps._tests_line(p) == ""        # never kept
    res = re_.model_engage(FakeLLM(REPLY), p, _passage(), p.manuscript.chapters[1], text=PIER)
    assert ct.store(p, res)
    assert "engage" in cps._tests_line(p)


def test_the_scorer_with_a_fake_model():
    import re
    import score_character_tests as sct

    def reply(prompt):
        if "Treaty of Varn" in prompt:
            return "nonsense"
        n = len(re.findall(r"^\[\d+\]", prompt, re.M))
        return "".join(f"P: {i} | {'DRIFTED' if i == 1 else 'HELD'}\n"
                       for i in range(1, n + 1)) + "LOST ME: NONE\nPULL: 3"
    got = sct.score_engage_model(FakeLLM(reply), compact=True)
    assert got["passages"] == 16 and got["unreadable"] == 1
    assert got["marked_read"] == got["drifts"] + got["helds"]
    assert got["drift_right"] >= 1 and got["held_right"] >= 1
    assert "| Drifts called drift or skim |" in sct.engage_table(sct.score_engage_scan(),
                                                                  {"x": got})
