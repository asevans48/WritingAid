"""C.15: Hook and opening, on a passage. The Opening pages helpers made public
(the checks unchanged); the open chapter's first 300 words (a script's first
30 seconds) with nothing highlighted, the highlight when there is one, in any
chapter; the scans (the first sentence, words before something happens, the
sentences that look back, a script's first question or turn); prompt 17 with a
fake model (in its own module, registered in the one registry; ENDING asked
only when the words end the chapter; a quote not in the text dropped); the
Opening pages' current hook reading shown with no call; every tier (T1 to
T11); 👁 Reader ▾ (Cold read moved into it) in every project, a true story's
after 📄 Passage ▾; readiness unchanged by a run; the scorer; a project from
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
from src.ai import hook_opening as ho
from src.ai import prompts_hook as ph
from src.data import readiness_state as rs
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

LOW = ("The tide went out at noon. Mara mended the nets on the pier.\n"
       "\"You'll freeze,\" said Jonah.\n")
FILLER = " ".join(f"The gulls wheeled over the harbour wall number {n} and the water rose." for n
                  in range(30))
PIER = ("The ferry was late, and the pier was empty except for Mara.\n"
        "She had waited here every Thursday for eleven years. Years ago her brother had taken "
        "this same boat and not come back.\n"
        "\"You'll freeze,\" said a voice behind her.\n"
        f"{FILLER}\n"
        "Then the lamp on the pier went out.\n")
SCRIPT = ("## Cold open\n"
          "[MUSIC: low strings]\n"
          "HOST: On the ninth of March every light on Harbour Road went out at once. "
          "The street was dark for an hour. The bins were out. A dog barked twice. "
          "Nobody saw the van.\n"
          "HOST: " + " ".join(["The shop was shut and the rain came down on the road."] * 8) + "\n"
          "HOST: Who cut the power on Harbour Road?\n")
REPLY = ("[THINK]the ferry[/THINK]\n"
         "HOOK: \"the pier was empty except for Mara\" [1] | IMAGE\n"
         "PROMISES: a quiet story of grief by the sea\n"
         "PULL: 2\n"
         "WAITING: \"The gulls wheeled over the harbour wall\" [4] | the gulls go on and on\n"
         "ENDING: \"Then the lamp on the pier went out\" | TURN\n")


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


def _readiness_bytes(p):
    path = rs.readiness_path(p)
    return path.read_bytes() if path.exists() else b""


# ── The module pattern and the helpers made public ─────────────────────

def test_prompt_17_is_in_the_one_registry_from_its_own_module():
    from src.data import answer_scores
    p = cp.PROMPTS["hook"]
    assert (p.number, p.piece, p.temperature, p.max_tokens, p.reading) == (17, "C.15", 0.2, 700,
                                                                           True)
    assert "prompts_hook" in cp.PROMPT_MODULES and ph.cp is cp
    assert ct.RUNNERS[ct.HOOK] is ct.model_hook and ct.NOTES[ct.HOOK] == "opening"
    assert ct.TITLES[ct.HOOK] == "Hook and opening" and ct.HOOK in ct.PASSAGE_KINDS
    assert ct.HOOK not in ct.NOT_STORED and ct.HOOK not in ct.NO_MODEL
    assert answer_scores.label("model:opening|scan") == "The scan's hook-and-opening notes"
    assert answer_scores.label("model:hook|scan") == "The scan's hook reading"     # F.6's, apart


def test_the_opening_pages_helpers_give_what_the_checks_read():
    from src.ai.readiness_checks import opening as op
    text = PIER
    assert op.first_happening(text) == op._first_happening(text)
    back = op.looking_back(text)
    assert [t.strip()[:20] for _a, _b, t in back][:2] == ["She had waited here ", "Years ago her brothe"]
    assert all(op._LOOKING_BACK.search(t) for _a, _b, t in back)
    # The pull scale is the book check's own, not a second copy.
    from src.ai import chapter_digest
    assert ph.pull_scale() == chapter_digest.PULL_SCALE
    assert f"({chapter_digest.PULL_SCALE}):\n" in chapter_digest.ASK


# ── What it reads ──────────────────────────────────────────────────────

def test_with_nothing_highlighted_the_opening_is_its_first_300_words(tmp_path):
    p = _project(tmp_path)
    o = ho.opening_of(p, PIER, "The Pier")
    assert 300 <= len(o.text.split()) <= 320 and o.text.endswith(".")
    assert o.start == 0 and o.at_cursor and o.what() == "the opening (the first 300 words)"
    assert not ho.asks_ending(o, PIER)
    short = ho.opening_of(p, LOW, "Low Tide")
    assert short.what() == "the whole chapter" and ho.asks_ending(short, LOW)
    assert ho.opening_of(p, "   \n", "") is None


def test_a_chapter_other_than_the_first_and_the_highlight_wins(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)                                       # chapter 2
    try:
        _cursor(ed, PIER.index("Years ago"))
        res = tests_tab.run(ed, ct.HOOK)
        assert res["kind"] == "hook" and res["by"] == ct.SCAN
        assert res["what"] == "the opening (the first 300 words)" and res["start"] == 0
        fields = [it["field"] for it in res["items"]]
        assert fields[:2] == ["first", "happens"] and fields.count("back") == 2
        first = res["items"][0]
        assert first["quote"] == "The ferry was late, and the pier was empty except for Mara."
        happens = res["items"][1]
        assert happens["quote"].startswith("\"You'll freeze,\"") and happens["words"] == 34
        assert not res["ending_asked"]
        html = unescape(ed.companion.panel.tests_label.text())
        assert "<b>Hook and opening</b> · the opening (the first 300 words) from “The Pier” · " \
               "<b>Scan</b>" in html
        assert "<b>First sentence</b>: “The ferry was late" in html
        assert "<b>Something happens</b> (the first line of dialogue) 34 words in:" in html
        assert "Looks back before anything happens (the Opening pages' Backstory up front):" in html
        assert ":b2:right'" in html                            # Right · Not right on a look back
        assert "a first reader waits: a model reads this." in html
        assert ph.scan_figure() in html and "Open Opening pages" in html
        assert "she sank the boat" not in html
        # The highlight wins: the last paragraph, which ends the chapter.
        at = PIER.index("Then the lamp")
        _select(ed, at, len(PIER.rstrip("\n")))
        res = tests_tab.run(ed, ct.HOOK)
        assert res["what"] == "1 paragraph" and res["start"] == at and res["ending_asked"]
        assert res["items"][0]["quote"] == "Then the lamp on the pier went out."
        assert ed.editor.toPlainText() == PIER                  # T10
    finally:
        ed.close()


def test_a_script_reads_its_first_30_seconds_in_the_kinds_words(app, tmp_path):
    from src.ai import hook_retention as hr
    from src.ui import tests_tab
    p = _project(tmp_path, kind="podcast", pier=SCRIPT)
    o = ho.opening_of(p, SCRIPT, "The Pier")
    heard = hr.heard(p, o.text)
    assert o.what() == "the opening (the first 30 seconds)"
    assert hr.pace(p) * 30 // 60 <= len(heard.split()) <= hr.pace(p) * 30 // 60 + 15
    assert "## Cold open" in o.text                              # the words as written
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert "its first 30 seconds" in row.hook.toolTip() and "a first listener" in \
            row.hook.toolTip()
        _cursor(ed)
        res = tests_tab.run(ed, ct.HOOK)
        happens = next(it for it in res["items"] if it["field"] == "happens")
        assert happens["why"] == "turn" and happens["quote"] == "Nobody saw the van."  # F.6's
        assert happens["words"] == 29 and happens["seconds"] == hr.secs(p, 29)
        html = unescape(ed.companion.panel.tests_label.text())
        assert "the opening (the first 30 seconds) from “The Pier”" in html
        assert f"<b>The first hook</b>: a turn at {hr.fmt(hr.secs(p, 29))}, 29 spoken words " \
               "in:" in html
        assert "a first listener waits" in html and "Open the Hook report" in html
        assert "chapter" not in html.split("Hook and opening</b>")[1].split("</div>")[0]
        assert "4 of 5 flags right on the marked scripts" in html
    finally:
        ed.close()


# ── Prompt 17 with a fake model ────────────────────────────────────────

def test_prompt_17_parses_and_ending_is_asked_only_at_the_chapters_end(tmp_path):
    p = _project(tmp_path)
    o = ho.opening_of(p, PIER, "The Pier")
    llm = FakeLLM(REPLY)
    res = ho.model_hook(llm, p, o, p.manuscript.chapters[1], text=PIER)
    user = llm.calls[0]["prompt"]
    assert "ENDING" not in user and "PROMISES:" in user
    assert "THE LINES (paragraphs numbered):\n[1] The ferry was late" in user
    assert ph.pull_scale() in user and llm.calls[0]["system"].startswith(ph.HOOK_SYSTEM)
    assert "harbour pilot" not in user and "sank the boat" not in user   # the lines only
    assert llm.calls[0]["temperature"] == 0.2 and llm.calls[0]["max_tokens"] == 700
    hook = next(it for it in res["items"] if it["field"] == "hook")
    assert hook["quote"] == "the pier was empty except for Mara" and hook["kind"] == "image"
    assert res["pull"] == 2 and ho.low_pull(res) and res["promises"].startswith("a quiet story")
    waiting = next(it for it in res["items"] if it["field"] == "waiting")
    assert waiting["why"] == "the gulls go on and on"
    assert not any(it["field"] == "ending" for it in res["items"])  # not asked, not read
    # The last paragraph ends the chapter: ENDING is asked for and read.
    at = PIER.index("Then the lamp")
    tail = cp.Passage(PIER[at:].strip(), at, False, "The Pier")
    llm = FakeLLM("HOOK: \"Then the lamp\" [1] | ACTION\nPULL: 4\nWAITING: NONE\n"
                  "ENDING: \"the pier went out\" | TURN\n")
    res = ho.model_hook(llm, p, tail, p.manuscript.chapters[1], text=PIER)
    assert "ENDING:" in llm.calls[0]["prompt"]
    ending = next(it for it in res["items"] if it["field"] == "ending")
    assert ending["kind"] == "turn" and PIER[ending["start"]:ending["end"]] == "the pier went out"
    assert res["waiting_none"] and not ho.low_pull(res)


def test_a_quote_not_in_the_text_is_dropped_and_the_compact_prompt(tmp_path):
    p = _project(tmp_path)
    o = ho.opening_of(p, PIER, "The Pier")
    got = ph.parse_hook("HOOK: \"words that are nowhere in it\" [1] | THREAT\nPULL: 3\n"
                        "WAITING: \"nor these\" [2] | slow\n", o)
    assert got["hook"] is None and got["waiting"] is None and got["dropped"] == 2
    assert not got["hook_none"]
    system, user = ph.hook_prompt(o.numbered(), compact=True)
    assert "PROMISES" not in user and "HOOK:" in user and "PULL:" in user
    got = ph.parse_hook("HOOK: NONE\nPROMISES: a ghost story\nPULL: 1", o, compact=True)
    assert got["hook_none"] and got["promises"] == "" and got["pull"] == 1
    with pytest.raises(cp.Unreadable):
        ph.parse_hook("It is a fine opening, I think.", o)
    with pytest.raises(cp.Unreadable):
        ph.parse_hook("HOOK: NONE\nPULL: lots", o)
    got = ph.parse_hook("**HOOK**: \"pier was empty except for Mara\" [para 1] | question\n"
                        "PULL: 5 of 5", o)
    assert got["hook"]["kind"] == "question" and got["pull"] == 5


# ── The book check's stored reading ────────────────────────────────────

HOOK_LINES = ("HOOK: YES — a woman waits for a ferry\nINCIDENT: NO — nothing starts yet\n"
              "QUOTE: \"You'll freeze,\" said Jonah.")


def _book_checked(p):
    from src.ai import readiness as rd

    class Book:
        model = "mlx-community/Cydonia-24B-v3.1-4bit"

        def generate_text(self, prompt, system_prompt="", **kw):
            return HOOK_LINES
    rd.book_report(p, None, llm=Book())
    got = rd.stored_opening(p, None, "hook")
    assert got is not None and got[0]["tier"].startswith("model:")


def test_the_opening_pages_hook_reading_is_shown_with_no_model_call(app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    _book_checked(p)
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p, chapter=0)                            # the first chapter's opening
    try:
        _cursor(ed)
        tests_tab.run(ed, ct.HOOK)
        _settle(app, ed)
        assert llm.calls == [] and ed.tests_row.task is None
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["from_book_check"] and res["by"] == ct.MODEL and res["short"] == "Cydonia 24B"
        html = unescape(panel.tests_label.text())
        assert "From the book check (Cydonia 24B): its reading of the opening pages" in html
        assert "Hook: YES — a woman waits for a ferry. Inciting incident: NO" in html
        assert "<b>Where the story turns</b>: “You'll freeze,&quot; said Jonah.”" in html or \
            "<b>Where the story turns</b>: “You'll freeze,\" said Jonah.”" in html
        assert ct.stored(p, "c1") == []                       # the book check keeps its own
        # Ask the model about these lines: a fresh reading.
        tests_cards.on_link(panel, f"hookask:{res['_id']}")
        _settle(app, ed)
        assert len(llm.calls) == 1 and panel._tests[0]["by"] == ct.MODEL
        assert not panel._tests[0].get("from_book_check")
        # Not current once the words change, nor for another chapter.
        assert ho.book_check(p, tests_tab.hook_of(ed), ed.chapter, LOW + "More.\n") is None
    finally:
        ed.close()
    # The first chapter is short, so the opening pages run on into the second.
    o = ho.opening_of(p, PIER, "The Pier")
    assert ho.book_check(p, o, p.manuscript.chapters[1], PIER) is not None


def test_without_a_model_the_book_checks_reading_joins_the_scan(tmp_path):
    p = _project(tmp_path)
    _book_checked(p)
    o = ho.opening_of(p, LOW, "Low Tide")
    res = ho.plain_hook(p, o, p.manuscript.chapters[0], text=LOW)
    assert res["book"]["short"] == "Cydonia 24B" and res["book"]["message"].startswith("Hook: YES")
    assert [it["field"] for it in res["items"]][-1] == "book"


# ── On screen, in every tier ───────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout", "unbuilt"])
def test_every_tier_without_a_working_model_gives_the_plain_card_and_stores_nothing(
        app, tmp_path, monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    before = _readiness_bytes(p)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("It all fits, I think."),
               "timeout": FakeLLM(REPLY, wait=2.5), "unbuilt": FakeLLM(REPLY)}[failure]
        _with_model(monkeypatch, llm)
        if failure == "unbuilt":
            monkeypatch.setattr(ct, "build_llm", lambda chosen: None)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _cursor(ed)
        tests_tab.run(ed, ct.HOOK)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["kind"] == "hook" and res["by"] == ct.SCAN
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time",
                 "unbuilt": "Here is what the app can show without it."}
        assert words[failure] in res["notice"]
        html = unescape(panel.tests_label.text())
        assert "<b>First sentence</b>" in html and "<b>Something happens</b>" in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []      # T9
        assert _readiness_bytes(p) == before                             # readiness unchanged
    finally:
        ed.close()


def test_a_models_reading_is_drawn_kept_and_scored_once(app, tmp_path, monkeypatch):
    from src.data import check_outcomes as co
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _cursor(ed)
        tests_tab.run(ed, ct.HOOK)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and len(llm.calls) == 1
        html = unescape(panel.tests_label.text())
        assert "<b>Hook</b>: “the pier was empty except for Mara” <a href='go:" in html
        assert "Go to</a> — an image" in html
        assert "<b>Promises</b>: a quiet story of grief by the sea" in html
        assert "<b>Pull</b>: 2 of 5" in html and "the model's note, one reader's view" in html
        assert "<b>Waiting</b>: “The gulls wheeled over the harbour wall”" in html
        assert "<b>Ending</b>" not in html
        kept = ct.stored(p, "c2")[0]
        assert kept["kind"] == "hook" and kept["pull"] == 2
        assert "results" not in rs.stored_chapter(p, None, "c2")         # nothing toward readiness
        assert tests_cards.score(panel, res, "pull", False)
        assert not tests_cards.score(panel, res, "pull", True)           # once
        check = ct.check_for(res)
        assert check == "model:opening|mlx-community/Cydonia-24B-v3.1-4bit"
        assert co.outcome(p, check).answers == 1
        hook = next(i for i, it in enumerate(res["items"]) if it["field"] == "hook")
        assert tests_cards.go_to(panel, res, f"{hook}:q")
        assert ed.editor.textCursor().selectedText() == "the pier was empty except for Mara"
        assert ed.editor.toPlainText() == PIER                         # T10
    finally:
        ed.close()


def test_the_scans_notes_are_counted_under_scan_and_the_link_says_where(app, tmp_path, monkeypatch):
    from src.data import check_outcomes as co
    from src.ui import analysis_menu, hook_card, tests_cards, tests_tab
    # No main window here: another test's window left alive on the same
    # worker must not change the sentence (flaked in parallel, 30 Nov).
    monkeypatch.setattr(analysis_menu, "main_window_of", lambda w: None)
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _cursor(ed)
        res = tests_tab.run(ed, ct.HOOK)
        panel = ed.companion.panel
        back = next(i for i, it in enumerate(res["items"]) if it["field"] == "back")
        assert tests_cards.score(panel, res, f"b{back}", True)
        assert co.outcome(p, "model:opening|scan").answers == 1
        tests_cards.on_link(panel, f"hookopen:{res['_id']}")             # no main window here
        assert "Revise ▸ Critique" in unescape(panel.tests_label.text())
        assert hook_card.open_words(p) == "Open Opening pages"
    finally:
        ed.close()


def test_reader_menu_holds_cold_read_and_hook_after_scene(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        layout = ed.write_ribbon.rows[tests_tab.TAB]
        order = [layout.itemAt(i).widget() for i in range(layout.count())]
        assert order.index(row.scene) + 1 == order.index(row.reader)
        assert order.index(row.reader) + 1 == order.index(row.interview)
        assert row.reader.text() == "👁 Reader ▾" and row.reader.toolTip().startswith("Reader:")
        assert not row.objections.isVisible()            # Z.7: an argued form's only, hidden here
        assert [a.text() for a in row.reader.menu().actions() if a.isVisible()] == ["Cold read", "Hook and opening",
                                                                   "Pacing and tension",   # C.16
                                                                   "Reader engagement",    # C.17
                                                                   "Setups and payoffs"]   # C.18
        assert "Cold read" not in [a.text() for a in row.scene.menu().actions()]
        assert row.passage_cold is row.cold_read
        assert row.hook.toolTip().startswith("Hook and opening: what catches a first reader")
        assert "its first 300 words" in row.hook.toolTip()
        assert ph.scan_figure() in row.hook.toolTip()
    finally:
        ed.close()


@pytest.mark.parametrize("kind", ["journalism", "editorial_series", "true_novel"])
def test_a_true_story_shows_reader_after_passage(app, tmp_path, kind):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="novel" if kind == "true_novel" else kind)
    if kind == "true_novel":
        pk.set_true_story(p, True)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        row.sync()
        layout = ed.write_ribbon.rows[tests_tab.TAB]
        order = [layout.itemAt(i).widget() for i in range(layout.count())]
        assert not row.reader.isHidden() and not row.passage.isHidden()
        assert row.scene.isHidden() and row.voice.isHidden()
        assert order.index(row.passage) + 1 == order.index(row.reader)
        assert [a.text() for a in row.passage.menu().actions()] == ["Tone", "Senses"]
        _cursor(ed)
        res = tests_tab.run(ed, ct.HOOK)
        assert res is not None and res["kind"] == "hook"
        assert tests_tab.run(ed, ct.COLD)["kind"] == "cold"
        if kind != "true_novel":
            assert "Open the Hook report" in unescape(ed.companion.panel.tests_label.text())
    finally:
        ed.close()


def test_the_row_fits_with_reader_at_1024_by_600_and_at_150_percent(app, tmp_path):
    from PyQt6.QtGui import QFont
    from src.ui import write_ribbon
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        from src.ui import write_line
        write_line.fall_back(ed.write_ribbon)     # E.3: the row as drawn when the line cannot be
        write_ribbon.show_tab(ed, "Tests", remember=False)
        row = ed.tests_row
        ws = (row.emotion, row.personality, row.voice, row.scene, row.reader, row.interview,
              row.change)
        full = {w: w.text() for w in ws}
        folded = []
        for width, scale in ((1440, 1.0), (1024, 1.0), (680, 1.5)):
            font = QFont(app.font())
            if scale != 1.0:
                font.setPointSizeF(app.font().pointSizeF() * scale)
            ed.setFont(font)
            ed.resize(width, 600)
            for _ in range(4):
                app.processEvents()
            page = ed.write_ribbon.stack.widget(4)
            folded.append(row.folded)
            # G.19 (C.15 (a), the writer's answer): folded, 🎤 Interview ▾ is
            # inside 🎭 Character ▾ too, and the row is one line.
            shown = ((row.character, row.voice, row.scene, row.reader, row.change)
                     if row.folded else ws)
            assert row.interview.isVisible() == (not row.folded)
            for w in shown:
                assert w.isVisible() and w.geometry().right() <= page.width() + 1, w.text()
                assert w.text() == full.get(w, "🎭 Character ▾")
            assert len({w.geometry().top() for w in shown}) == 1
            assert ed.write_ribbon.height() < 200
        assert folded[-1]                                          # 150%: folded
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
        res = tests_tab.run(ed, ct.HOOK)
        assert res is not None and res["kind"] == "hook"          # every kind, true stories too
        assert res["by"] in (ct.SCAN, ct.NOTES_BY)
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
            assert tests_tab.run(ed, ct.HOOK)["kind"] == "hook"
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
    data = sct.load_hook()
    assert len(data["openings"]) == 16
    rows = sct.score_hook_scan()
    assert {k: rows[k] for k in ("first", "openings", "back", "marked", "false")} == \
        ph.HOOK_SCAN_SCORE
    assert ph.first_meets() and ph.back_meets()

    def reply(prompt):
        if "Ellen was forty-two" in prompt:
            return "HOOK: NONE\nPULL: 1\nWAITING: NONE\n"
        if "the corridor never ended" in prompt:
            return "nonsense"
        return "HOOK: \"The\" [1] | IMAGE\nPULL: 4\nWAITING: NONE\n"
    got = sct.score_hook_model(FakeLLM(reply), compact=True)
    assert got["openings"] == 16 and got["unreadable"] == 1
    assert got["low"] == 1 and got["low_right"] == 1
    assert got["hook_right"] == sum(1 for o in data["openings"] if o["hook"]) - 1 + 1
    assert "| Scan (no model) |" in sct.hook_table(rows, {"x": got})


def test_the_safety_check_reports_a_kept_reading(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    o = ho.opening_of(p, PIER, "The Pier")
    plain = ho.plain_hook(p, o, p.manuscript.chapters[1], text=PIER)
    assert not ct.store(p, plain) and cps._tests_line(p) == ""        # never kept
    res = ho.model_hook(FakeLLM(REPLY), p, o, p.manuscript.chapters[1], text=PIER)
    assert ct.store(p, res)
    assert "hook" in cps._tests_line(p)
