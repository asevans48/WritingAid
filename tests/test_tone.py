"""C.8: Tone. The list of tones and the synonyms (a plan's free text read
onto them, families alike), prompt 12 with a fake model (blind to the plan;
TONE, SET BY, SHIFT and AGAINST parsed; quotes checked; compact scaled),
your plan beside the reading, the characters' line, every tier (T1 to T11),
🎬 Scene ▾ and 📄 Passage ▾, the scorer, and a project from before. Fake
models only: no model is loaded.
"""

import os
import shutil
from html import unescape
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import passage_tone as pt
from src.data import check_outcomes as co
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

BEFORE = "The boats came in late.\n"
PIER = ("The fog came in after supper and did not lift.\n"
        "Mara waited at the end of the pier. The beam of the lighthouse passed over the "
        "water, a faint glimmer in the mist, and no one had lit the lamp in eleven years.\n"
        "\"Jonah?\" Mara called. \"Are you there?\"\n"
        "Somewhere below the pier a bell was ringing, though the harbour had no bell.\n"
        "Then Jonah came up the steps with two cups of tea, laughing, and the fog seemed "
        "to thin around the warm kitchen light behind him.\n")
REPLY = ("[THINK]fog, bell[/THINK]\n"
         "TONE: eerie | 4\n"
         "ALSO: ominous\n"
         "SET BY: \"a faint glimmer in the mist\" [2] | IMAGE\n"
         "SET BY: \"words that are nowhere in it\" [3] | WORDS\n"
         "SET BY: \"though the harbour had no bell\" [4] | WORDS\n"
         "SHIFT: 5 | eerie -> cosy | \"Then Jonah came up the steps\"\n"
         "AGAINST: \"two cups of tea, laughing\" [5] | the warmth breaks the spell\n")
PLAIN_REPLY = "TONE: eerie | 3\nSET BY: \"a faint glimmer in the mist\" | IMAGE\nSHIFT: NONE\n" \
              "AGAINST: NONE\n"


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


def _project(tmp_path, kind="novel", plan="lighthearted", pier=PIER):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=BEFORE),
                             Chapter(id="c2", number=2, title="The Pier", content=pier)]
    p.manuscript.chapters[1].planning.tone = plan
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


# ── The list, the synonyms and the families ────────────────────────────

def test_a_plan_in_its_own_words_reads_onto_the_list_and_families_are_alike():
    assert cp.plan_tones("dark and brooding") == ["bleak", "ominous"]
    assert cp.plan_tones("Lighthearted") == ["playful"]
    assert cp.plan_tones("dark, hopeful, tense") == ["bleak", "hopeful", "tense"]
    assert cp.plan_tones("a slow build") == ["other: a slow build"]
    assert cp.plan_tones("") == []
    for word, tone in (("creepy", "eerie"), ("funny", "comic"), ("sardonic", "wry"),
                       ("cosy", "warm"), ("sad", "melancholy"), ("nostalgic", "wistful"),
                       ("suspenseful", "tense"), ("clinical", "detached"), ("dark", "bleak"),
                       ("brooding", "ominous"), ("Ominous.", "ominous")):
        assert cp.tone_of(word) == tone
    assert cp.tone_of("hushed") == "other: hushed"
    assert cp.alike("tense", "eerie") and cp.alike("wistful", "bleak")
    assert cp.alike("warm", "tender") and cp.alike("comic", "wry")
    assert not cp.alike("calm", "tense") and not cp.alike("urgent", "tense")
    assert pt.matches_plan("eerie", "dark and brooding") is True       # ominous's family
    assert pt.matches_plan("playful", "dark and brooding") is False
    assert pt.matches_plan("eerie", "") is None
    assert pt.matches_plan("eerie", "a slow build") is None            # not on the list
    assert pt.plan_note("eerie", "a slow build") == ""
    assert set(cp.TONE_WORDS) == set(cp.TONES)


def test_prompt_12_is_in_the_registry():
    p = cp.PROMPTS["tone"]
    assert (p.number, p.piece, p.temperature, p.max_tokens, p.reading) == (12, "C.8", 0.2, 700,
                                                                           True)
    assert ct.RUNNERS[ct.TONE] is ct.model_tone and ct.NOTES[ct.TONE] == "tone"
    assert ct.TONE in ct.PASSAGE_KINDS


# ── Prompt 12 with a fake model ────────────────────────────────────────

def test_prompt_12_holds_the_passage_and_not_the_plan_and_its_lines_parse(tmp_path):
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    chapter = p.manuscript.chapters[1]
    res = pt.model_tone(llm, p, _passage(), chapter)
    call = llm.calls[0]
    assert call["system"].startswith(cp.TONE_SYSTEM) and call["temperature"] == 0.2
    assert call["max_tokens"] == 700 and call["task_type"] == "character_tone"
    prompt = call["prompt"]
    assert "[1] The fog came in after supper and did not lift." in prompt
    assert "lighthearted" not in prompt                         # blind to the plan
    for private in ("she sank the boat", "a harbour pilot", "The Pier", "Low Tide"):
        assert private not in prompt
    assert "ALSO:" in prompt and "(up to three SET BY lines)" in prompt
    assert "The list: tense, ominous, eerie," in prompt
    assert res["tone"] == "eerie" and res["strength"] == 4 and res["also"] == "ominous"
    sets = [i for i in res["items"] if i["field"] == "set"]
    assert [PIER[i["start"]:i["end"]] for i in sets] == ["a faint glimmer in the mist",
                                                         "though the harbour had no bell"]
    assert [i["how"] for i in sets] == ["IMAGE", "WORDS"] and sets[1]["para"] == 4
    assert res["dropped"] == 1                                  # a quote not in the text
    (shift,) = res["shifts"]
    assert shift == {"para": 5, "before": "eerie", "after": "warm", "item": 2}
    against = [i for i in res["items"] if i["field"] == "against"][0]
    assert PIER[against["start"]:against["end"]] == "two cups of tea, laughing"
    assert against["why"] == "the warmth breaks the spell"
    assert cp.tone_strip("eerie", res["shifts"], 5) == ["eerie"] * 4 + ["warm"]


def test_the_compact_prompt_scales_its_strength_and_the_parser_on_partial_and_broken_replies():
    passage = _passage()
    system, user = cp.tone_prompt(passage.numbered(), compact=True)
    assert "ALSO" not in user and "<strength 0-3>" in user and "(one SET BY line)" in user
    got = cp.parse_tone("TONE: Creepy | 2\nALSO: tense\nSET BY: \"a faint glimmer in the mist\" "
                        "| IMAGE\nSET BY: \"though the harbour had no bell\" | WORDS\n"
                        "SHIFT: 2 | eerie -> eerie | \"no one had lit the lamp\"\n"
                        "SHIFT: 4 | eerie -> eerie | \"a bell was ringing\"\n"
                        "SHIFT: 5 | eerie -> warm | \"Then Jonah came up\"\n", passage,
                        compact=True)
    assert got["tone"] == "eerie" and got["strength"] == 3        # 2 of 3, ×5/3
    assert got["also"] == "" and len(got["set_by"]) == 1 and len(got["shifts"]) == 2
    loose = cp.parse_tone("**TONE:** sardonic\nSHIFT: NONE\nAGAINST: NONE", passage)
    assert loose["tone"] == "wry" and loose["strength"] is None and loose["shifts"] == []
    assert cp.parse_tone("TONE: hushed | 3", passage)["tone"] == "other: hushed"
    for broken in ("The passage is creepy.", "SET BY: \"the mist\" | IMAGE", "", "TONE: NONE"):
        with pytest.raises(cp.Unreadable):
            cp.parse_tone(broken, passage)


# ── The scan and the rhythm ────────────────────────────────────────────

def test_the_scan_counts_the_narration_only_and_names_its_words():
    text = ("\"I love this, I love you, darling,\" she said.\n"
            "The fog came in. Mist hung over the abandoned pier and a bell whispered.")
    tone, hits = cp.scan_tone(text, pt.rhythm(text))
    assert tone == "eerie"
    assert {h.word.lower() for h in hits} == {"fog", "mist", "abandoned", "whispered"}
    assert all(not text[h.start:h.end].lower().startswith("love") for h in cp.tone_hits(text))
    assert cp.scan_tone("He went to the shop and bought bread and milk for the week.") == ("", [])


def test_the_rhythm_is_measured_as_the_fingerprint_measures_it():
    text = ("Mara stopped on the third step and listened for a long time.\n"
            "Nothing moved. She waited. Then a click. Then another — closer...\n"
            "\"Who is it?\" she whispered, though she knew there would be no answer at all.")
    r = pt.rhythm(text)
    assert r["sentences"] == 6 and r["longest_run"] == 4 and r["run_para"] == 2
    assert r["dashes"] == 1 and r["ellipses"] == 1
    assert pt.rhythm_line(r) == ("Sentences average 5.7 words (6 sentences of narration); 4 "
                                 "short ones in a row from paragraph 2; 1 dash, 1 ellipsis.")
    assert cp.scan_tone(text, r)[0] == "tense"                   # the rhythm, for tense
    assert pt.rhythm_line(pt.rhythm("\"Hello,\" she said.")).startswith("Too little narration")


# ── On screen, in every tier ───────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout"])
def test_every_tier_without_a_working_model_gives_the_scan_and_stores_nothing(
        app, tmp_path, monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("It is a moody piece, I think."),
               "timeout": FakeLLM(REPLY, wait=2.5)}[failure]
        _with_model(monkeypatch, llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _select_all(ed)
        tests_tab.run(ed, ct.TONE)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["kind"] == "tone" and res["by"] == ct.SCAN and res["tone"] == "eerie"
        assert "strength" not in res                                # T5: no strength
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time"}
        assert words[failure] in res["notice"]
        html = unescape(panel.tests_label.text())
        assert "Tone" in html and "<b>Scan</b>" in html and "<b>Eerie</b>, from" in html
        assert "Rhythm: </span>Sentences average" in html
        assert "Reads as eerie; your plan says lighthearted" in html   # the scan's note
        assert "(the scan's note)" in html and pt.SCAN_CANNOT in html
        assert cp.tone_scan_figure() in html and "she sank the boat" not in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []      # T9
    finally:
        ed.close()


def test_below_two_in_five_the_card_shows_the_plan_and_the_rhythm(app, tmp_path, monkeypatch):
    from src.ui import tests_tab
    monkeypatch.setattr(cp, "TONE_SCAN_SCORE", {"right": 3, "marked": 25})
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _select_all(ed)
        res = tests_tab.run(ed, ct.TONE)
        assert res["by"] == ct.NOTES_BY and res["scan"] == "off" and not res.get("tone")
        html = unescape(ed.companion.panel.tests_label.text())
        assert "<b>Your notes</b>" in html and "Your plan's tone: lighthearted" in html
        assert "Rhythm: </span>Sentences average" in html and pt.TEXT_SHOWS in html
        assert "not shown (below two in five)" in html and "Not right" not in html
        assert ct.stored(p, "c2") == []
    finally:
        ed.close()


def test_a_models_reading_is_drawn_beside_your_plan_kept_and_scored(app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    plan_before = p.manuscript.chapters[1].planning.model_dump()
    ed = _editor(app, p)
    try:
        _with_model(monkeypatch, FakeLLM(REPLY))
        before = ed.editor.toPlainText()
        _select_all(ed)
        tests_tab.run(ed, ct.TONE)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and ct.check_for(res) == f"model:tone|{FakeLLM.model}"
        html = unescape(panel.tests_label.text())
        assert "<b>Eerie</b> 4/5" in html and "(and ominous)" in html
        assert "Set by: “a faint glimmer in the mist”" in html and "(image)" in html
        assert "Paragraphs: 1 eerie · 2 eerie · 3 eerie · 4 eerie · " in html
        assert "5 warm, turns" in html and "<b>¶5 turns</b> eerie → warm" in html
        assert "Pulls against it: “two cups of tea, laughing”" in html
        assert "Reads as eerie; your plan says lighthearted" in html
        assert "(the model's note)" in html and "1 dropped: quote not in the text" in html
        tests_cards.on_link(panel, f"score:{res['_id']}:plan:right")
        tests_cards.on_link(panel, f"score:{res['_id']}:plan:wrong")     # once per note
        tests_cards.on_link(panel, f"score:{res['_id']}:tone:wrong")
        out = co.outcome(p, f"model:tone|{FakeLLM.model}")
        assert out.accepted == 1 and out.not_a_problem == 1
        tests_cards.on_link(panel, f"go:{res['_id']}:0:q")
        assert ed.editor.textCursor().selectedText() == "a faint glimmer in the mist"
        assert ed.editor.toPlainText() == before                  # nothing changed (T10)
        kept = ct.stored(p, "c2")
        assert kept[0]["kind"] == "tone" and kept[0]["by"] == ct.MODEL
        assert "lighthearted" not in str(kept[0])                   # the plan read when drawn
        assert p.manuscript.chapters[1].planning.model_dump() == plan_before
        from src.data import answer_scores
        assert answer_scores.label(f"model:tone|{FakeLLM.model}").startswith(
            "The model's tone readings")
    finally:
        ed.close()


def test_a_plan_in_the_same_family_gives_no_note_and_an_empty_plan_gives_the_line(
        app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path, plan="dark and brooding")
    ed = _editor(app, p)
    try:
        _with_model(monkeypatch, FakeLLM(PLAIN_REPLY))
        _select_all(ed)
        tests_tab.run(ed, ct.TONE)
        _settle(app, ed)
        panel = ed.companion.panel
        html = unescape(panel.tests_label.text())
        assert "Your plan says dark and brooding: alike." in html
        assert "Reads as" not in html and ":plan:" not in html
        assert "The tone holds through the 5 paragraphs: no turn." in html
        ed.chapter.planning.tone = ""
        tests_cards.draw(panel)
        html = unescape(panel.tests_label.text())
        res = panel._tests[0]
        assert f"toneplan:{res['_id']}" in html and "Set a tone in the chapter's plan to " \
                                                   "compare." in html
        assert ":plan:" not in html
        tests_cards.on_link(panel, f"toneplan:{res['_id']}")
        app.processEvents()
        assert ed.right_panel.currentWidget() is ed.planner_widget
        assert ed.chapter.planning.tone == ""                      # nothing written to it
    finally:
        ed.close()


def test_the_characters_line_appears_only_with_a_current_emotion_reading(app, tmp_path,
                                                                          monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _with_model(monkeypatch, FakeLLM(REPLY))
        _select_all(ed)
        tests_tab.run(ed, ct.TONE)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert "feels" not in unescape(panel.tests_label.text())
        passage = tests_tab.passage_of(ed)
        emo = ct.result(ct.EMOTION, ct.MODEL, passage, ed.chapter, model=FakeLLM.model,
                        items=[{"name": "Mara", "emotion": "calm", "strength": 3},
                               {"name": "Jonah", "emotion": "joy", "strength": 2}])
        assert ct.store(p, emo)
        tests_cards.draw(panel)
        html = unescape(panel.tests_label.text())
        assert ("Mara feels calm and Jonah joy; the passage reads eerie (Cydonia 24B's emotion "
                "reading)") in html
        assert ":feel" not in html                                   # information, not a note
        ed.editor.setPlainText(PIER.replace("faint", "dim"))        # the words changed
        tests_cards.draw(panel)
        assert "feels calm" not in unescape(panel.tests_label.text())
        assert pt.feelings_line(p, res, PIER) != ""
    finally:
        ed.close()


def test_tone_is_first_in_scene_and_reads_the_highlight_or_the_scene(app, tmp_path):
    from PyQt6.QtGui import QTextCursor
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert [a.text() for a in row.scene.menu().actions()] == [
            "Tone", "Senses", "Whose head?", "Wants and subtext", "this chapter", "Who knows what",
            "Check against the facts"]  # C.9, C.11, C.14; C.15: Cold read is in 👁 Reader ▾
        assert row.tone.toolTip().startswith("Tone: the mood the passage puts a reader in")
        assert "what each character feels is Emotion's" in row.tone.toolTip()
        assert cp.tone_scan_figure() in row.tone.toolTip()
        assert "Tone:" in row.scene.toolTip()
        c = QTextCursor(ed.editor.document())
        c.setPosition(5)
        ed.editor.setTextCursor(c)
        assert tests_tab.run(ed, ct.TONE)["what"] == "the scene at the cursor"
        a = PIER.index("Somewhere")
        c.setPosition(a)
        c.setPosition(len(PIER) - 1, QTextCursor.MoveMode.KeepAnchor)
        ed.editor.setTextCursor(c)
        res = tests_tab.run(ed, ct.TONE)
        assert res["start"] == a and res["what"] == "2 paragraphs"
    finally:
        ed.close()


@pytest.mark.parametrize("kind", ["journalism", "editorial_series", "true_novel"])
def test_in_a_true_story_tone_is_in_passage(app, tmp_path, kind, monkeypatch):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="novel" if kind == "true_novel" else kind)
    if kind == "true_novel":
        pk.set_true_story(p, True)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        row.sync()
        assert row.scene.isHidden() and not row.passage.isHidden()
        assert [a.text() for a in row.passage.menu().actions()] == ["Tone", "Senses"]  # C.15: Cold read in 👁 Reader ▾
        assert "Tone:" in row.passage.toolTip()
        _select_all(ed)
        res = tests_tab.run(ed, ct.TONE)
        assert res is not None and res["kind"] == "tone" and res["by"] == ct.SCAN
        _with_model(monkeypatch, FakeLLM(REPLY))
        tests_tab.run(ed, ct.TONE)
        _settle(app, ed)
        assert ed.companion.panel._tests[0]["by"] == ct.MODEL
        word = pt._chapter_word(p)                                  # the kind's word
        assert f"the {word}'s plan" in row.passage_tone.toolTip()
        assert pt.no_plan_line(p) == f"Set a tone in the {word}'s plan to compare."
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
        res = tests_tab.run(ed, ct.TONE)
        assert res is not None and res["kind"] == "tone"            # every kind (the page)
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
    from src.data import readiness_state as rs
    from src.ui import tests_tab
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
            assert tests_tab.run(ed, ct.TONE)["kind"] == "tone"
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
    data = sct.load_tone()
    assert len(data["passages"]) == 25 and sum(1 for q in data["passages"] if q["turn"]) == 5
    assert all(q["tone"] in cp.TONES and (not q["also"] or q["also"] in cp.TONES)
               for q in data["passages"])
    rows = sct.score_tone_scan()
    assert {"right": rows["right"], "marked": rows["passages"]} == cp.TONE_SCAN_SCORE
    assert cp.tone_scan_meets()

    def reply(prompt):
        return "TONE: tense | 2\nSET BY: \"nowhere at all\" | WORDS\nSHIFT: 3 | tense -> calm | " \
               "\"nowhere either\"\nAGAINST: NONE\n"
    got = sct.score_tone_model(FakeLLM(reply), compact=True)
    assert got["passages"] == 25 and got["unreadable"] == 0
    assert 0 < got["right"] < 25 and got["turns_found"] == 0 and got["dropped"] == 50
    assert "| Scan (no model) |" in sct.tone_table(rows, {"x": got})


def test_the_safety_check_reports_a_kept_reading(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    c2 = p.manuscript.chapters[1]
    plain = pt.plain_tone(p, _passage(), c2)
    assert not ct.store(p, plain) and cps._tests_line(p) == ""      # never kept
    res = pt.model_tone(FakeLLM(REPLY), p, _passage(), c2)
    assert ct.store(p, res)
    assert "tone" in cps._tests_line(p)
