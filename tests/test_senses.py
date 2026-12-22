"""C.11: Senses. The scan (P.2b's word lists, the narration only, sentence
by sentence and paragraph by paragraph, the senses never used), prompt 21
with a fake model (the sentences only; FIGURE out of the counts; an
unreadable answer leaves the scan with its sentence), the card (bars, the
strip, the words with Go to, across the manuscript when asked), every tier
(T1 to T11; nothing stored in any), 🎬 Scene ▾ and 📄 Passage ▾, the
scorer, and a project from before. Fake models only: no model is loaded.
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
from src.ai import prompts_senses as ps
from src.ai import senses as sn
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

BEFORE = ("The boats came in late. Mara heard the engines long before she saw them.\n"
          "The harbour smelled of tar. Gulls screamed over the nets. The sea was grey.\n"
          "She waited. She counted the boats. She went home.\n")
FIVE = ("The lamp glinted on the water.\n"
        "A bell rang below the pier.\n"
        "The kitchen reeked of fish.\n"
        "She sipped the bitter tea.\n"
        "The rope was rough in her hands.\n")
PIER = ("The fog came in after supper. Mara watched the water from the end of the pier.\n"
        "\"Can you smell the rain?\" Jonah asked. \"It tastes of salt.\"\n"
        "A bell rang somewhere below the boards. She gave him a cold stare.\n"
        "Then they walked home.\n")
REPLY = "[THINK]cold stare is a figure[/THINK]\n1 | SIGHT\n2 | SOUND\n3 | FIGURE\n"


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
    sn._ACROSS.clear()
    yield
    ct.set_session(None)
    pk.set_current(None)
    pk.forget()
    cbk.unpin_all()
    sn._ACROSS.clear()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel", pier=PIER):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=BEFORE),
                             Chapter(id="c2", number=2, title="The Pier", content=pier)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              notes="a harbour pilot", secret="she sank the boat"),
                    Character(id="j", name="Jonah", character_type="major", notes="her brother")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    return p


def _passage(text=PIER):
    return cp.Passage(text.strip(), 0, False, "The Pier")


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


# ── The lists ──────────────────────────────────────────────────────────

def test_one_sentence_per_sense_is_counted_right_with_p2bs_lists():
    from src.utils import style_reports_more as srm
    got = sn.scan(FIVE)
    assert got["sentences"] == 5
    assert got["counts"] == {"sight": 1, "sound": 1, "touch": 1, "smell": 1, "taste": 1}
    assert [(h.word, h.sense) for h in got["hits"]] == [
        ("glinted", "sight"), ("bell", "sound"), ("rang", "sound"), ("reeked", "smell"),
        ("sipped", "taste"), ("bitter", "taste"), ("rough", "touch")]
    assert got["strip"] == [[1, ["sight"]], [2, ["sound"]], [3, ["smell"]], [4, ["taste"]],
                            [5, ["touch"]]]
    assert got["never"] == [] and sn.never_line([]) == "Every sense is used here."
    assert sn.order() == srm.SENSE_ORDER and sn._sense_of() is srm._SENSE_OF   # one copy


def test_words_inside_dialogue_are_not_counted_and_a_passage_without_smell_or_taste_says_so():
    got = sn.scan(PIER)
    words = [h.word for h in got["hits"]]
    assert "smell" not in words and "tastes" not in words and "salt" not in words
    assert words == ["watched", "bell", "rang", "cold", "stare"]
    assert got["sentences"] == 6                     # "Jonah asked." is narration; the rest isn't
    assert got["counts"]["sight"] == 2 and got["counts"]["sound"] == 1
    assert got["never"] == ["smell", "taste"]
    assert sn.never_line(got["never"]) == "Never used here: smell, taste."
    assert got["strip"] == [[1, ["sight"]], [2, []], [3, ["sight", "sound", "touch"]], [4, []]]
    assert sn.one_in(1, 30) == "1 sentence in 30" and sn.one_in(0, 3) == "none"
    assert sn.one_in(3, 3) == "every sentence"


# ── Prompt 21 with a fake model ────────────────────────────────────────

def test_prompt_21_is_registered_from_its_own_module():
    p = cp.PROMPTS["senses"]
    assert (p.number, p.piece, p.temperature, p.max_tokens, p.reading) == (21, "C.11", 0.2, 700,
                                                                           True)
    assert "prompts_senses" in cp.PROMPT_MODULES and ps.cp is cp
    assert ct.RUNNERS[ct.SENSES] is ct.model_senses
    assert ct.SENSES in ct.PASSAGE_KINDS and ct.SENSES in ct.NOT_STORED
    assert ps.senses_scan_meets()                    # T6: shown


def test_prompt_21_holds_only_the_sentences_with_a_sense_word_and_a_figure_leaves_the_count(
        tmp_path):
    p = _project(tmp_path)
    llm = FakeLLM("1 | SIGHT\n2 | SOUND\n3 | SOUND\n4 | FIGURE\n5 | SIGHT\n")
    res = sn.model_senses(llm, p, _passage(), p.manuscript.chapters[1])
    call = llm.calls[0]
    assert call["system"].startswith(ps.SENSES_SYSTEM) and call["temperature"] == 0.2
    assert call["task_type"] == "character_senses" and len(llm.calls) == 1   # one call
    prompt = call["prompt"]
    assert prompt.splitlines()[:5] == [
        "[1] \"Mara WATCHED the water from the end of the pier.\"",
        "[2] \"A BELL rang somewhere below the boards.\"",
        "[3] \"A bell RANG somewhere below the boards.\"",
        "[4] \"She gave him a COLD stare.\"",
        "[5] \"She gave him a cold STARE.\""]
    assert "<number> | SIGHT, SOUND, SMELL, TASTE, TOUCH or FIGURE" in prompt
    for absent in ("The fog came in", "Then they walked home", "smell the rain", "she sank",
                   "a harbour pilot", "The Pier", "Low Tide"):
        assert absent not in prompt                  # the sentences only
    assert res["by"] == ct.MODEL and res["counts"]["touch"] == 0      # "cold" taken out
    (fig,) = [i for i in res["items"] if i["field"] == sn.FIGURE]
    assert PIER[fig["start"]:fig["end"]] == "cold"
    assert res["counts"]["sight"] == 2 and res["never"] == ["touch", "smell", "taste"]
    assert res["sent"] == 5 and res["unsent"] == 0


def test_the_model_can_move_a_word_to_another_sense_and_the_parser_reads_loose_lines():
    got = ps.parse_senses("**1** | sight\n[2]: Hearing\n3. figure of speech\n7 | TASTE\n"
                          "2 | TOUCH\nnonsense", 3)
    assert got == {0: "sight", 1: "sound", 2: "figure"}             # 7 is out of range
    with pytest.raises(cp.Unreadable):
        ps.parse_senses("They are all real senses, I think.", 3)
    assert ps.parse_senses("", 0) == {}
    passage = cp.Passage("The heater was hot and smelled of dust.", 0)
    res = sn.model_senses(FakeLLM("1 | SMELL\n2 | SMELL\n"), None, passage)
    assert [i["sense"] for i in res["items"]] == ["smell", "smell"]
    assert res["counts"]["touch"] == 0 and res["counts"]["smell"] == 1


def test_the_compact_prompt_sends_twenty_words_and_the_rest_keep_the_scans_sense():
    text = " ".join(["The bell rang and the light glinted."] * 8)
    llm = FakeLLM(lambda prompt: "\n".join(f"{n} | FIGURE" for n in range(1, 41)))
    got = sn.read(llm, text, compact=True)
    assert got["sent"] == ps.PHRASES_COMPACT == 20 and got["unsent"] == 12
    assert len(llm.calls[0]["prompt"].splitlines()) == 20 + 3
    assert sn.read(FakeLLM(REPLY), text, compact=False)["sent"] == 32


def test_a_passage_with_no_sense_word_asks_no_model():
    llm = FakeLLM(raises=RuntimeError("never asked"))
    res = sn.model_senses(llm, None, cp.Passage("He paid the bill and went to the bank.", 0))
    assert llm.calls == [] and res["none"] == sn.NO_SENSE_WORD and res["by"] == ct.MODEL


# ── On screen, in every tier ───────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout"])
def test_every_tier_without_a_working_model_gives_the_scan_and_stores_nothing(
        app, tmp_path, monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("They are all real."),
               "timeout": FakeLLM(REPLY, wait=2.5)}[failure]
        _with_model(monkeypatch, llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _select_all(ed)
        tests_tab.run(ed, ct.SENSES)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["kind"] == "senses" and res["by"] == ct.SCAN and res["counts"]["sight"] == 2
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time"}
        assert words[failure] in res["notice"]
        html = unescape(panel.tests_label.text())
        assert "Senses" in html and "<b>Scan</b>" in html
        assert "Counts the narration's sentences (6), the dialogue left out." in html
        assert "<b>Sight</b>" in html and "2 of 6 sentences" in html and "1 sentence in 3" in html
        assert "Never used here: smell, taste." in html
        assert "Paragraphs: 1 sight · " in html and "3 sight, sound, touch" in html
        assert "Sight: “watched”" in html and "Go to" in html
        assert sn.NOT_A_FLAG in html and sn.SCAN_CANNOT in html and ps.senses_scan_figure() in html
        assert "Compare with the whole manuscript" in html
        assert "Not right" not in html                      # information, not a note
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []      # T9
    finally:
        ed.close()


def test_a_models_card_lists_the_figures_and_is_never_stored(app, tmp_path, monkeypatch):
    from src.data import readiness_state as rs
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _with_model(monkeypatch, FakeLLM("1 | SIGHT\n2 | SOUND\n3 | SOUND\n4 | FIGURE\n"
                                         "5 | SIGHT\n"))
        before = ed.editor.toPlainText()
        _select_all(ed)
        tests_tab.run(ed, ct.SENSES)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.MODEL
        html = unescape(panel.tests_label.text())
        assert "<b>Cydonia 24B</b>" in html
        assert "Figures of speech, not counted: “cold”" in html
        assert "<b>Touch</b>" in html and "0 of 6 sentences" in html
        assert "Never used here: touch, smell, taste." in html
        assert "Not right" not in html and sn.SCAN_CANNOT not in html
        i = next(n for n, it in enumerate(res["items"]) if it["quote"] == "watched")
        tests_cards.on_link(panel, f"go:{res['_id']}:{i}:q")
        assert ed.editor.textCursor().selectedText() == "watched"
        assert ed.editor.toPlainText() == before                  # T10
        assert ct.stored(p, "c2") == [] and ct.KEY not in rs.load(p)   # T9, a model's too
        import check_project_safety as cps
        assert cps._tests_line(p) == ""
    finally:
        ed.close()


def test_across_the_manuscript_is_worked_out_when_asked_and_kept_in_memory_only(
        app, tmp_path):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    def beside():                                # the app's own settings are kept here too (E.4)
        return {f.name: f.read_bytes() for f in tmp_path.iterdir()
                if f.is_file() and f.name != "window_geometry.ini"}
    files = beside()
    try:
        _select_all(ed)
        res = tests_tab.run(ed, ct.SENSES)
        assert "across" not in res and sn._ACROSS == {}            # not until asked
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"sensesall:{res['_id']}")
        whole = res["across"]
        # BEFORE: 8 sentences (heard, saw; smelled; screamed; grey) + the open chapter's 6
        assert whole["sentences"] == 14 and whole["chapters"] == 2
        assert whole["counts"]["smell"] == 1 and whole["word"] == "manuscript"
        html = unescape(panel.tests_label.text())
        assert "· 1 sentence in 14 across the manuscript" in html      # smell
        assert "Across the manuscript: 14 sentences of narration in 2 chapters" in html
        assert "Compare with the whole manuscript" not in html
        assert len(sn._ACROSS) == 1
        assert sn.across(p, "c2", ed.editor.toPlainText()) is whole      # the same words
        assert ct.stored(p, "c2") == []
        assert beside() == files
        from src.ui import ui_kit
        assert ui_kit._settings().allKeys() == ["layout/panel_tab"]      # the tab shown, no more
    finally:
        ed.close()


def test_a_novellas_chapter_is_compared_with_its_own_novella(tmp_path):
    from src.models.project import Subproject
    p = _project(tmp_path)
    p.subprojects.append(Subproject(id="s2", name="Winter", manuscript=Manuscript(
        title="Winter", chapters=[Chapter(id="n1", number=1, title="Snow", content=FIVE)])))
    whole = sn.across(p, "n1", FIVE)
    assert whole["sentences"] == 5 and whole["chapters"] == 1
    assert whole["word"] == pk.word(p, "novella") == "novella"
    assert sn.across(p, "c2", PIER)["chapters"] == 2               # the main one's own


def test_below_two_in_five_the_card_counts_the_sentences_only(app, tmp_path, monkeypatch):
    from src.ui import tests_tab
    monkeypatch.setattr(ps, "SENSES_SCAN_SCORE", {"right": 3, "counted": 87, "found": 3,
                                                 "marked": 80, "passages": 15})
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _select_all(ed)
        res = tests_tab.run(ed, ct.SENSES)
        assert res["by"] == ct.NOTES_BY and res["scan"] == "off" and not res["items"]
        html = unescape(ed.companion.panel.tests_label.text())
        assert "<b>Your notes</b>" in html and "6 sentences of narration in 4 paragraphs" in html
        assert "not shown (below two in five)" in html and "<b>Sight</b>" not in html
    finally:
        ed.close()


def test_no_narration_and_no_sense_word_are_said_never_an_empty_card(tmp_path):
    p = _project(tmp_path)
    talk = sn.plain_senses(p, cp.Passage("\"Come here.\"\n\"No.\"", 0))
    assert talk["by"] == ct.SCAN and talk["none"] == sn.NO_NARRATION
    plain = sn.plain_senses(p, cp.Passage("He paid the bill. He went to the bank.", 0))
    assert plain["none"] == sn.NO_SENSE_WORD and plain["never"] == list(sn.order())
    assert sn.never_line(plain["never"]) == "No sense is used here."


def test_senses_is_second_in_scene_and_reads_the_highlight_or_the_scene(app, tmp_path):
    from PyQt6.QtGui import QTextCursor
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert [a.text() for a in row.scene.menu().actions()][:3] == ["Tone", "Senses",
                                                                       "Whose head?"]
        tip = row.senses.toolTip()
        assert tip.startswith("Senses: which of sight, sound, smell, taste and touch")
        assert "Information, not a flag" in tip and ps.senses_scan_figure() in tip
        assert "beside the whole manuscript when you ask" in tip
        assert "Senses:" in row.scene.toolTip()
        c = QTextCursor(ed.editor.document())
        c.setPosition(5)
        ed.editor.setTextCursor(c)
        assert tests_tab.run(ed, ct.SENSES)["what"] == "the scene at the cursor"
        a = PIER.index("A bell")
        c.setPosition(a)
        c.setPosition(len(PIER) - 1, QTextCursor.MoveMode.KeepAnchor)
        ed.editor.setTextCursor(c)
        res = tests_tab.run(ed, ct.SENSES)
        assert res["start"] == a and res["what"] == "2 paragraphs"
        assert [ed.editor.toPlainText()[i["start"]:i["end"]] for i in res["items"]] == [
            "bell", "rang", "cold", "stare"]
    finally:
        ed.close()


@pytest.mark.parametrize("kind", ["journalism", "editorial_series", "true_novel"])
def test_in_an_article_and_a_true_story_senses_is_in_passage(app, tmp_path, kind, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path, kind="novel" if kind == "true_novel" else kind)
    if kind == "true_novel":
        pk.set_true_story(p, True)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        row.sync()
        assert row.scene.isHidden() and not row.passage.isHidden()
        assert [a.text() for a in row.passage.menu().actions()] == ["Tone", "Senses"]  # C.15
        assert "Senses:" in row.passage.toolTip()
        _select_all(ed)
        res = tests_tab.run(ed, ct.SENSES)
        assert res is not None and res["kind"] == "senses" and res["by"] == ct.SCAN
        word = sn.manuscript_word(p)                               # the kind's word
        assert f"the whole {word}" in row.passage_senses.toolTip()
        html = unescape(ed.companion.panel.tests_label.text())
        assert f"Compare with the whole {word}" in html
        tests_cards.on_link(ed.companion.panel, f"sensesall:{res['_id']}")
        assert res["across"]["word"] == word
        _with_model(monkeypatch, FakeLLM(REPLY))
        tests_tab.run(ed, ct.SENSES)
        _settle(app, ed)
        assert ed.companion.panel._tests[0]["by"] == ct.MODEL
        assert ct.stored(p, "c2") == []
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
    from src.ui import tests_cards, tests_tab
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
        res = tests_tab.run(ed, ct.SENSES)
        assert res is not None and res["kind"] == "senses" and res["by"] == ct.SCAN
        tests_cards.on_link(ed.companion.panel, f"sensesall:{res['_id']}")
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
            assert tests_tab.run(ed, ct.SENSES)["kind"] == "senses"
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


# ── The scorer ─────────────────────────────────────────────────────────

def test_the_scorers_figure_is_the_modules_and_every_counted_word_is_marked():
    import score_character_tests as sct
    data = sct.load_senses()
    assert len(data["passages"]) == 15
    assert all(m["sense"] in sct.FIVE + ("figure", "none") for q in data["passages"]
               for m in q["marks"])
    rows = sct.score_senses_scan()
    assert rows["unmarked"] == 0
    assert {k: rows[k] for k in ("right", "counted", "found", "marked", "passages")} == \
        ps.SENSES_SCAN_SCORE
    assert rows["figures"] >= 10                        # figures of speech and other meanings


def test_the_scorer_with_a_fake_model():
    import score_character_tests as sct

    def reply(prompt):                                 # calls every word a figure
        return "\n".join(f"{n} | FIGURE" for n in range(1, len(prompt.splitlines()) - 2))
    got = sct.score_senses_model(FakeLLM(reply), compact=True)
    assert got["passages"] == 15 and got["unreadable"] == 0
    assert got["counted"] == 0 and got["figures_out"] == got["figures"] and got["real_kept"] == 0
    assert "| Scan (no model) |" in sct.senses_table(sct.score_senses_scan(), {"x": got})
