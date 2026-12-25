"""C.1: the Tests tab (emotion, personality and voice), the prompts module
and its parsers, the plain tier (T1 to T11), the stored readings, Skyfall
in the download list, and the scorer. Fake models only: no model is loaded.
"""

import json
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
from src.data import check_outcomes as co
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

PIER = ("Mara's hands would not stop shaking. She pressed them flat against the rail and "
        "watched the black water.\n"
        "\"Don't,\" Mara said when Jonah touched her shoulder. \"Not now.\"\n"
        "Jonah stepped back. \"I only meant to help,\" he said quietly.\n")
EARLIER = ("\"I'll take the tide at six,\" Mara said. \"Don't wait up.\"\n"
           "\"You always say that,\" Jonah said. \"And I always wait.\"\n"
           "\"Then stop,\" Mara said. \"It's a waste of good lamp oil.\"\n"
           "\"Mara, it's raining,\" Jonah said. \"Take the coat.\"\n"
           "\"I'm not cold,\" Mara said. \"I'm never cold.\"\n"
           "\"Fine,\" Mara said. \"Give it here, then.\"\n"
           "\"There's bread in the tin,\" Mara said. \"Eat it before the mice do.\"\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    monkeypatch.setattr(ct, "downloaded_models", lambda: [])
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
    return QApplication.instance()


def _project(tmp_path, kind="novel", true_story=False):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    if true_story:
        pk.set_true_story(p, True)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=EARLIER),
                             Chapter(id="c2", number=2, title="The Pier", content=PIER)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              personality="guarded, quick to anger", notes="lost her brother at sea",
                              secret="she sank the boat herself"),
                    Character(id="j", name="Jonah", character_type="major",
                              notes="gentle, talks too much when nervous")]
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


EMOTION_REPLY = ("[THINK]Mara is afraid; let me quote.[/THINK]\n"
                 "CHARACTER: Mara\nFELT: fear | 4\nALSO: anger\n"
                 "SHOWN BY: \"hands would not stop shaking\" [1]\n"
                 "SHIFT: from fear to anger\nHELD BACK: grief | \"watched the black water\"\n"
                 "TOLD OR SHOWN: SHOWN\nEND\n"
                 "CHARACTER: Jonah\nFELT: tenderness | 2\nALSO: NONE\n"
                 "SHOWN BY: \"I only meant to help you all\" [3]\n"
                 "SHIFT: NONE\nHELD BACK: NONE\nTOLD OR SHOWN: SHOWN\nEND\n")


# ── The prompts module ─────────────────────────────────────────────────

def test_each_prompt_built_full_and_compact():
    chars = [Character(id="m", name="Mara", character_type="protagonist",
                       personality="x" * 600, secret="never sent")]
    passage = cp.Passage("Mara wept.\nShe left.")
    full = cp.emotion_prompt(cp.cards(chars), "Mara: lost her brother (Chapter 1)",
                             passage.numbered())
    small = cp.emotion_prompt(cp.cards(chars, True), "x", passage.numbered(), compact=True)
    assert "WHAT IS KNOWN" in full[1] and "ALSO:" in full[1] and "HELD BACK" in full[1]
    assert "SHIFT" in full[1] and "strength 0-5" in full[1] and "[2] She left." in full[1]
    assert "WHAT IS KNOWN" not in small[1] and "ALSO:" not in small[1]
    assert "HELD BACK" not in small[1] and "strength 0-3" in small[1]
    assert "never sent" not in full[1]                          # the secret stays private
    assert len(cp.card_text(chars[0])) <= 400 and len(cp.card_text(chars[0], True)) <= 200
    p_full = cp.personality_prompt(cp.cards(chars), passage.numbered())[1]
    p_small = cp.personality_prompt(cp.cards(chars, True), passage.numbered(), True)[1]
    assert "up to three traits" in p_full and "up to two traits" in p_small
    t_full = cp.test_prompt("Mara", cp.card(chars[0]), ["Go."], "short lines.", "(nothing)",
                            "They feel fear.")
    t_small = cp.test_prompt("Mara", cp.card(chars[0], True), ["Go."], "", "", "x", True)
    assert "AS Mara" in t_full[0] and "HOW THEY SOUND" in t_full[1] and "WHAT THEY KNOW" in t_full[1]
    assert "HOW THEY SOUND" not in t_small[1] and "WHAT THEY KNOW" not in t_small[1]
    v = cp.voice_prompt("Mara", ["Go.", "Now."], ["Indeed, I shall."])
    assert "MARA'S USUAL LINES" in v[1] and '[1] "Indeed, I shall."' in v[1]
    assert cp.PROMPTS["emotion"].temperature == 0.2 and cp.PROMPTS["test"].temperature == 0.8
    assert cp.PROMPTS["emotion"].max_tokens == 700 and cp.PROMPTS["test"].max_tokens == 250
    many = [Character(id=str(i), name=f"N{i}", character_type="minor") for i in range(10)]
    assert cp.cards(many).count("\n") == 7 and cp.cards(many, True).count("\n") == 3


def test_the_emotion_parser_on_good_partial_and_broken_replies():
    passage = cp.Passage(PIER)
    got = cp.parse_emotion(EMOTION_REPLY, passage, ["Mara", "Jonah"])
    mara, jonah = got["characters"]
    assert (mara["emotion"], mara["strength"], mara["also"]) == ("fear", 4, "anger")
    assert passage.text[mara["start"]:mara["end"]] == "hands would not stop shaking"
    assert mara["paragraph"] == 1 and mara["held_back"] == "sadness"   # grief → sadness
    assert jonah["quote"] == "" and got["dropped"] == 1               # not in the text: dropped
    # Partial: cut before END, compact strength scaled ×5/3, an unknown key ignored.
    partial = "CHARACTER: Mara\nFELT: furious | 3\nMOOD: stormy\nSHOWN BY: NONE"
    one = cp.parse_emotion(partial, passage, ["Mara", "Jonah"], compact=True)
    assert one["characters"][0]["emotion"] == "anger" and one["characters"][0]["strength"] == 5
    assert one["not_read"] == ["Jonah"]
    with pytest.raises(cp.Unreadable) as e:
        cp.parse_emotion("I think Mara is sad.", passage, ["Mara"])
    assert str(e.value).startswith("the model's answer couldn't be read")


def test_the_other_parsers_on_good_partial_and_broken_replies():
    passage = cp.Passage(PIER)
    reply = ("CHARACTER: Mara\nTRAITS: guarded, curt\n"
             "- guarded: \"Not now.\" [2]\n- curt: \"a line she never said\" [2]\n"
             "FITS THE NOTES: PARTLY | guarded as noted\n"
             "OUT OF CHARACTER: \"pressed them flat against the rail\" [1] | too still\nEND")
    got = cp.parse_personality(reply, passage, ["Mara"])
    m = got["characters"][0]
    assert [t["trait"] for t in m["traits"]] == ["guarded"] and got["dropped"] == 1
    assert m["fits"] == "PARTLY" and m["out"]["why"] == "too still"
    with pytest.raises(cp.Unreadable):
        cp.parse_personality("Mara is guarded.", passage, ["Mara"])
    lines = cp.parse_test("LINE: Not now.\nLINE: \"Leave it.\"\nLINE: I said no.\nLINE: extra\n"
                          "WHY: short, curt")
    assert lines["lines"] == ["Not now.", "Leave it.", "I said no."] and lines["why"]
    assert cp.parse_test("LINE: Only one")["lines"] == ["Only one"]
    with pytest.raises(cp.Unreadable):
        cp.parse_test("Here are three lines in her voice.")
    usual = ["I'm never cold.", "Then stop."]
    v = cp.parse_voice("OUT: 1 | too formal | like: \"I'm never cold.\"\nOUT: 7 | no such line",
                       ["Indeed, I shall depart."], usual)
    assert v["out"][0]["number"] == 1 and v["out"][0]["like"] == "I'm never cold."
    assert v["dropped"] == 1
    assert cp.parse_voice("OUT: NONE", ["a"], usual)["none"]
    with pytest.raises(cp.Unreadable):
        cp.parse_voice("They all sound fine.", ["a"], usual)


def test_quotes_are_checked_with_one_small_difference():
    text = "Mara's hands would not stop shaking. She pressed them flat."
    assert cp.find_quote(text, "“hands would not stop shaking”") == (7, 35)
    assert cp.find_quote(text, "HANDS WOULD NOT STOP SHAKING") is not None
    assert cp.find_quote(text, "hands would never stop shaking") is not None   # one changed
    assert cp.find_quote(text, "hands would not stop") is not None
    assert cp.find_quote(text, "her hands would not stop shaking") is not None  # one added
    assert cp.find_quote(text, "feet would never stop running") is None
    assert cp.find_quote(text, "shaking") is not None and cp.find_quote(text, "trembling") is None


def test_the_emotion_list_and_its_synonyms():
    assert len(cp.EMOTIONS) == 12 and "longing" in cp.EMOTIONS and "flat" in cp.EMOTIONS
    for word, emotion in (("furious", "anger"), ("scared", "fear"), ("content", "calm"),
                          ("grief", "sadness"), ("love", "tenderness"), ("guilt", "shame"),
                          ("yearning", "longing"), ("Joy", "joy")):
        assert cp.emotion_of(word) == emotion
    assert cp.emotion_of("wistfulness") == "other: wistfulness"


def test_thinking_blocks_are_removed():
    assert cp.strip_thinking("[THINK]hm[/THINK]\nFELT: joy") == "FELT: joy"
    assert cp.strip_thinking("<think>a\nb</think>LINE: x") == "LINE: x"
    assert cp.strip_thinking("planning…</think>\nLINE: y") == "LINE: y"   # opened by the template
    assert cp.strip_thinking("[THINK]never closed") == ""


def test_the_scan_names_feelings_told_and_dialogue_marks():
    readings = {r.name: r for r in cp.scan_emotion(PIER, ["Mara", "Jonah"])}
    assert readings["Mara"].emotion == "fear" and "shaking" in readings["Mara"].words()
    told = {r.name: r for r in cp.scan_emotion("Jonah was terrified of the water.", ["Jonah"])}
    assert told["Jonah"].emotion == "fear" and told["Jonah"].told
    marks = cp.scan_emotion("\"Stop!\" Ada shouted. \"Now! Stop it!\"", ["Ada"])[0]
    assert marks.exclaims >= 2 and "exclamation" in marks.marks()


# ── Skyfall, the model's name, the tier ────────────────────────────────

def test_skyfall_is_in_the_download_list():
    from src.ai.chat_template_fallbacks import _detect_family
    from src.ui.model_picker_widget import MLX_MODELS
    sky = next(m for m in MLX_MODELS if m.model_id == "darthcrawl/skyfall-31b-v4.2-mlx-4bit")
    assert sky.display_name == "Skyfall 31B v4.2 - MLX [Creative]" and sky.size_gb == 18.0
    assert "Character voice" in sky.best_for and "Cydonia" not in sky.display_name
    assert _detect_family(sky.model_id) == "mistral"
    assert ct.short_name(sky.model_id) == "Skyfall 31B"
    assert ct.short_name("mlx-community/Cydonia-24B-v3.1-4bit") == "Cydonia 24B"


def test_the_tier_is_found_without_building_a_model(monkeypatch):
    from src.ai import llm_client, task_llm
    built = []
    monkeypatch.setattr(llm_client.LLMClient, "__init__",
                        lambda self, *a, **k: built.append(1) or (_ for _ in ()).throw(
                            AssertionError("built")))
    assert ct.choice() is None                                # nothing set up: the plain tier
    ct.set_session("mlx:mlx-community/Cydonia-24B-v3.1-4bit")
    c = ct.choice()
    assert c.short == "Cydonia 24B" and c.source == "session" and not built
    assert task_llm  # imported only, never called


def test_use_for_character_saves_only_the_character_setting(tmp_path, monkeypatch):
    from src.config import creativeos_config as cc
    cfg = cc.get_creativeos_config()
    before = dict(cfg.settings)
    monkeypatch.setattr(cfg, "save", lambda: True)
    try:
        assert ct.use_for_character("mlx:darthcrawl/skyfall-31b-v4.2-mlx-4bit")
        changed = {k for k in set(before) | set(cfg.settings) if before.get(k) != cfg.settings.get(k)}
        assert changed == {"model_for_character"}
        assert ct.choice().short == "Skyfall 31B" and ct.choice().source == "Character"
    finally:
        cfg.settings.clear()
        cfg.settings.update(before)


# ── The tab ────────────────────────────────────────────────────────────

def test_write_has_five_pages_and_the_tests_menu(app, tmp_path):
    from src.ui import write_ribbon
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        assert write_ribbon.TABS == ("Home", "Review", "Insert", "Draft", "Tests")
        assert ed.write_ribbon.bar.count() == 5
        more = ed.feedback_one_way.head.more_btn.menu()      # LF.6: Feedback's, read from the page
        more.aboutToShow.emit()
        shown = [a.text() for a in more.actions()]
        app.processEvents()
        row = ed.tests_row
        texts = [w.text() for w in (row.emotion, row.personality, row.voice, row.interview,
                                    row.change)]
        assert texts == ["🎭 Emotion", "🧠 Personality", "🗣 Voice ▾", "🎤 Interview ▾",
                         "⇄ Change…"]
        said = [t for t in shown if t]
        at = said.index("🎭 Emotion")
        assert said[at:at + 5] == ["🎭 Emotion", "🧠 Personality", "🗣 Voice", "🎬 Scene", "🎤 Interview"]
        assert said[-2:] == ["Model: none", "⇄ Change…"] and "As a reader" in said[:at]   # 👁 Reader's
        # C.2 built the interview: the button is no longer greyed.
        assert row.interview.isEnabled() and "Built in C.2" not in row.interview.toolTip()
        assert row.model.text() == "Model: none"
        for w in (row.emotion, row.personality, row.voice, row.change):
            assert w.toolTip().split(":")[0] in ("Emotion", "Personality", "Voice", "Change")
        menu = [a.text() for a in row.voice.menu().actions()]
        assert menu == ["Lines out of voice", "Test an emotion", "Who said it?",   # C.4
                        "Whose narration?", "Say it aloud"]                     # C.12, C.13
        row._fill_test_menu()
        people = [a.text() for a in row.test_menu.actions()]
        assert people[:2] == ["Mara", "Jonah"]
        row._fill_change_menu()
        items = [a.text() for a in row.change_menu.actions() if a.text()]
        assert items[0].startswith("As in Settings") and "Use for Character tasks" in items
        assert "Get a model…" in items
        # Home's buttons are as before: nothing added to the other tabs.
        assert ed.write_ribbon.rows["Home"].count() and ed.tests_row.emotion.parent() is \
            ed.write_ribbon.stack.widget(4)
    finally:
        ed.close()


def test_without_a_model_every_button_gives_its_plain_result_and_nothing_is_stored(app, tmp_path):
    from src.data import readiness_state as rs
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        before = ed.editor.toPlainText()
        _select(ed, 0, len(PIER) - 1)
        emo = tests_tab.run(ed, ct.EMOTION)
        assert emo["by"] == "scan" and emo["what"] == "3 paragraphs"
        assert emo["items"][0]["name"] == "Mara" and emo["items"][0]["emotion"] == "fear"
        per = tests_tab.run(ed, ct.PERSONALITY)
        assert per["by"] == "notes" and "guarded" in per["items"][0]["notes"]
        assert "she sank the boat" not in json.dumps(
            {k: v for k, v in per.items() if not k.startswith("_")})  # never the secret
        assert "line" in per["items"][0]["measures"]
        voice = tests_tab.run(ed, ct.VOICE)
        assert voice["by"] == "scan" and {i["name"] for i in voice["items"]} >= {"Mara"}
        test = tests_tab.run(ed, ct.TEST, character=p.characters[0], emotion="fear")
        assert test["by"] == "needs" and test["items"][0]["lines"]
        panel = ed.companion.panel
        html = panel.tests_label.text()
        assert panel.tests_section.isVisible() and ed.side_panel_open()
        assert "needs a model" in html and "Change…" in html
        assert "A scan: a model reads this better." in html and "a model reads this" in html
        assert "Your notes" in html and "Scan" in html
        assert ed.editor.toPlainText() == before                    # nothing changed (T10)
        assert ct.KEY not in rs.load(p)                              # nothing stored (T9)
        # The paragraph at the cursor, saying so.
        _select(ed, 3, 3)
        at = tests_tab.run(ed, ct.EMOTION)
        assert at["what"] == "the paragraph at the cursor" and at["at_cursor"]
    finally:
        ed.close()


def test_go_to_selects_the_quoted_words_and_changes_nothing(app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    llm = FakeLLM(EMOTION_REPLY)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        path = Path(p.project_path)
        files_before = {f: f.read_bytes() for f in path.parent.rglob("*.md")}
        text = ed.editor.toPlainText()
        _select(ed, 0, len(PIER) - 1)
        assert tests_tab.run(ed, ct.EMOTION) is None                 # the model's comes later
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == "model" and res["short"] == "Cydonia 24B"
        assert "Cydonia 24B" in panel.tests_label.text() and "Go to" in panel.tests_label.text()
        assert llm.calls[0]["temperature"] == 0.2 and llm.calls[0]["max_tokens"] == 700
        assert "WHAT IS KNOWN" in llm.calls[0]["prompt"]                     # full form
        tests_cards.on_link(panel, f"go:{res['_id']}:0:q")
        cursor = ed.editor.textCursor()
        assert cursor.selectedText() == "hands would not stop shaking"
        tests_cards.on_link(panel, f"go:{res['_id']}:0:h")
        assert ed.editor.textCursor().selectedText() == "watched the black water"
        assert ed.editor.toPlainText() == text
        assert {f: f.read_bytes() for f in path.parent.rglob("*.md")} == files_before
        assert "1 dropped: quote not in the text" in panel.tests_label.text()
    finally:
        ed.close()


def test_a_model_reading_is_stored_and_comes_back_and_says_when_the_text_changed(
        app, tmp_path, monkeypatch):
    from src.data import readiness_state as rs
    from src.ui import tests_tab
    p = _project(tmp_path)
    _with_model(monkeypatch, FakeLLM(EMOTION_REPLY))
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.EMOTION)
        _settle(app, ed)
        kept = rs.load(p)[ct.KEY]["c2"]
        assert len(kept) == 1 and kept[0]["kind"] == "emotion"
        assert kept[0]["model"] == FakeLLM.model and kept[0]["fingerprint"]
        assert set(kept[0]) >= {"kind", "by", "model", "start", "end", "fingerprint", "items",
                                "date"} and "_request" not in kept[0]
        assert PIER[:30] not in json.dumps(kept)                     # no copy of the words
        tests_tab.run(ed, ct.EMOTION)                                # again: replaces, not adds
        _settle(app, ed)
        assert len(rs.load(p)[ct.KEY]["c2"]) == 1
    finally:
        ed.close()
    ed = _editor(app, p)
    try:
        panel = ed.companion.panel
        assert not panel.tests_section.isHidden() and panel._tests[0]["kind"] == "emotion"
        assert "has changed since" not in panel.tests_label.text()
        c = ed.editor.textCursor()
        c.setPosition(5)
        c.insertText("X")
        from src.ui import tests_cards
        tests_cards.draw(panel)
        assert "The text has changed since this was read." in panel.tests_label.text()
    finally:
        ed.close()


def test_twenty_at_most_and_the_last_of_each_kind_per_model(tmp_path):
    from src.data import readiness_state as rs
    p = _project(tmp_path)
    for i in range(25):
        res = ct.result(ct.EMOTION, ct.MODEL, cp.Passage("x"), p.manuscript.chapters[1],
                        model=f"m{i}")
        assert ct.store(p, res)
    kept = rs.load(p)[ct.KEY]["c2"]
    assert len(kept) == 20 and kept[0]["model"] == "m24"
    assert not ct.store(p, ct.result(ct.EMOTION, ct.SCAN, cp.Passage("x"),
                                     p.manuscript.chapters[1]))       # a scan: never
    ct.store(p, ct.result(ct.PERSONALITY, ct.MODEL, cp.Passage("x"), p.manuscript.chapters[1],
                          model="m24"))
    ct.store(p, ct.result(ct.EMOTION, ct.MODEL, cp.Passage("y"), p.manuscript.chapters[1],
                          model="m24"))
    kept = rs.load(p)[ct.KEY]["c2"]
    assert [(r["kind"], r["model"]) for r in kept[:2]] == [("emotion", "m24"),
                                                           ("personality", "m24")]
    assert sum(1 for r in kept if r["model"] == "m24" and r["kind"] == "emotion") == 1


def test_right_and_not_right_count_per_model_and_the_scan_apart(app, tmp_path, monkeypatch):
    from src.data import answer_scores as sc
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        scan = tests_tab.run(ed, ct.EMOTION)
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"score:{scan['_id']}:0:right")
        tests_cards.on_link(panel, f"score:{scan['_id']}:0:wrong")     # once only
        assert co.outcome(p, "model:emotion|scan").accepted == 1
        assert co.outcome(p, "model:emotion|scan").rejected == 0
        assert sc.label("model:emotion|scan") == "The scan's emotion readings"
        _with_model(monkeypatch, FakeLLM(EMOTION_REPLY))
        tests_tab.run(ed, ct.EMOTION)
        _settle(app, ed)
        res = panel._tests[0]
        tests_cards.on_link(panel, f"score:{res['_id']}:0:wrong")
        check = sc.model_check("emotion", FakeLLM.model)
        assert co.outcome(p, check).rejected == 1 and co.outcome(p, check).accepted == 0
        assert "you said not right" in panel.tests_label.text()
        assert sc.label(check) == f"The model's emotion readings ({FakeLLM.model})"
    finally:
        ed.close()


def test_a_test_of_an_emotion_keep_writes_only_the_characters_notes(app, tmp_path, monkeypatch):
    from src.data import readiness_state as rs
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    llm = FakeLLM("LINE: Not now.\nLINE: Leave it, Jonah.\nLINE: I said I'm fine.\n"
                  "WHY: short and curt, as she is")
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        text = ed.editor.toPlainText()
        tests_tab.run(ed, ct.TEST, character=p.characters[0], emotion="fear")
        _settle(app, ed)
        assert llm.calls[0]["temperature"] == 0.8 and llm.calls[0]["max_tokens"] == 250
        assert "They feel fear." in llm.calls[0]["prompt"] and "AS Mara" in llm.calls[0]["system"]
        assert "I'm never cold." in llm.calls[0]["prompt"]           # their lines from the book
        panel = ed.companion.panel
        res = panel._tests[0]
        html = panel.tests_label.text()
        assert "Sounds like them" in html and "Doesn&#x27;t" in html and "Keep" in html
        assert "lines, not yours" in html
        other = {c.id: c.model_dump() for c in p.characters if c.id != "m"}
        tests_cards.on_link(panel, f"keep:{res['_id']}")
        tests_cards.on_link(panel, f"keep:{res['_id']}")             # once
        notes = p.characters[0].notes
        assert notes.startswith("lost her brother at sea\n\n[Cydonia 24B's lines, not yours")
        assert notes.count("- Not now.") == 1 and "Leave it, Jonah." in notes
        assert {c.id: c.model_dump() for c in p.characters if c.id != "m"} == other
        assert ed.editor.toPlainText() == text and ct.KEY not in rs.load(p)
        tests_cards.on_link(panel, f"score:{res['_id']}:lines:right")
        assert co.outcome(p, ct.check_for(res)).accepted == 1
        assert ct.check_for(res) == f"model:test|{FakeLLM.model}"
    finally:
        ed.close()


@pytest.mark.parametrize("failure", ["raises", "nonsense", "timeout", "unbuilt"])
def test_a_failed_model_gives_the_plain_result_with_one_sentence_why(app, tmp_path,
                                                                     monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
           "nonsense": FakeLLM("I think everyone is quite sad, really."),
           "timeout": FakeLLM("CHARACTER: Mara\nFELT: fear | 3\nEND", wait=2.5),
           "unbuilt": None}[failure]
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice(FakeLLM.model, "mlx:x", "session"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.EMOTION)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == "scan" and res["items"][0]["emotion"] == "fear"
        words = {"raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read",
                 "timeout": "didn't answer in time",
                 "unbuilt": "Here is what the app can show without it"}[failure]
        assert words in res["notice"]
        html = panel.tests_label.text()
        assert "Try again" in html and "Change…" in html
        assert len([r for r in panel._tests]) == 1
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1                               # a late answer is dropped
    finally:
        ed.close()


def test_one_test_at_a_time_and_cancel(app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    _with_model(monkeypatch, FakeLLM(EMOTION_REPLY, wait=1.0))
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.EMOTION)
        panel = ed.companion.panel
        assert "Cancel" in panel.tests_label.text() and "with Cydonia 24B" in \
            panel.tests_label.text()
        tests_tab.run(ed, ct.PERSONALITY)
        assert "One test at a time" in panel.tests_label.text()
        tests_cards.on_link(panel, "cancel")
        assert ed.tests_row.task is None and "Cancelled." in panel.tests_label.text()
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert panel._tests == []                                    # its answer was dropped
    finally:
        ed.close()


def test_lines_out_of_voice_and_personality_with_a_model(app, tmp_path, monkeypatch):
    from src.ui import tests_tab
    p = _project(tmp_path)

    def reply(prompt):
        if "USUAL LINES" in prompt:
            return "OUT: 1 | longer and gentler than she speaks | like: \"Then stop.\""
        return ("CHARACTER: Mara\nTRAITS: curt\n- curt: \"Not now.\" [2]\n"
                "FITS THE NOTES: YES | guarded\nOUT OF CHARACTER: NONE\nEND")
    llm = FakeLLM(reply)
    _with_model(monkeypatch, llm)
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.VOICE)
        _settle(app, ed)
        res = ed.companion.panel._tests[0]
        mara = next(i for i in res["items"] if i["name"] == "Mara")
        assert mara["out"][0]["line"] == "Don't," and mara["out"][0]["like"] == "Then stop,"
        assert "Don't," not in llm.calls[0]["prompt"].split("LINES TO CHECK")[0]   # never the passage
        tests_tab.run(ed, ct.PERSONALITY)
        _settle(app, ed)
        res = ed.companion.panel._tests[0]
        assert res["kind"] == "personality" and res["items"][0]["traits"][0]["trait"] == "curt"
        assert "fits your notes" in ed.companion.panel.tests_label.text()
    finally:
        ed.close()


def test_a_true_story_hides_the_character_tests_and_says_why(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="journalism")
    ed = _editor(app, p)
    try:
        more = ed.feedback_one_way.head.more_btn.menu()      # LF.6: Feedback's, read from the page
        more.aboutToShow.emit()
        shown = [a.text() for a in more.actions()]
        app.processEvents()
        row = ed.tests_row
        assert not row.emotion.isVisible() and not row.voice.isVisible()
        assert not any(x in " ".join(shown) for x in ("Emotion", "Personality", "Voice", "Interview"))
        assert row.hidden_why.text() in shown and "true story" in row.hidden_why.text()
        assert tests_tab.run(ed, ct.EMOTION) is None
        assert "true story" in ed.companion.panel.tests_label.text()
    finally:
        ed.close()


def test_the_tab_fits_at_1024_by_600_and_at_150_percent(app, tmp_path):
    from PyQt6.QtGui import QFont
    from src.ui import write_ribbon
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        from src.ui import write_line
        write_line.fall_back(ed.write_ribbon)     # E.3: the row as drawn when the line cannot be
        write_ribbon.show_tab(ed, "Tests", remember=False)
        full = {w: w.text() for w in (ed.tests_row.emotion, ed.tests_row.personality,
                                      ed.tests_row.voice, ed.tests_row.interview,
                                      ed.tests_row.change)}
        for width, scale in ((1024, 1.0), (680, 1.5)):
            font = QFont(app.font())
            if scale != 1.0:
                font.setPointSizeF(app.font().pointSizeF() * scale)
            ed.setFont(font)
            ed.resize(width, 600)
            for _ in range(4):
                app.processEvents()
            page = ed.write_ribbon.stack.widget(4)
            row = ed.tests_row
            # C.5: where six buttons do not fit, Emotion and Personality fold
            # into 🎭 Character ▾ (tests_tab.md, *Narrow rows*); G.19 (C.15 (a),
            # the writer's answer): 🎤 Interview ▾ folds in with them, so the
            # row is one line.
            first = ([row.character] if row.folded
                     else [row.emotion, row.personality, row.interview])
            assert row.interview.isVisible() == (not row.folded)
            for w in first + [row.voice, row.change]:
                geo = w.geometry()
                assert w.isVisible() and geo.right() <= page.width() + 1, w.text()
                assert w.text() == full.get(w, w.text())         # whole words, never cut
            assert len({w.geometry().top() for w in first + [row.voice, row.change]}) == 1
            assert row.model.isVisible()
            assert ed.write_ribbon.height() < 200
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
def test_a_project_of_each_kind_opens_shows_the_tab_and_saves_unchanged(app, tmp_path, kind,
                                                                       monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.ui import write_ribbon
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
        write_ribbon.show_tab(ed, "Tests", remember=False)
        ed.tests_row.sync()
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


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.data import readiness_state as rs
    from src.ui import write_ribbon
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
            write_ribbon.show_tab(ed, "Tests", remember=False)
            assert ed.companion.panel.tests_section.isHidden()       # nothing until a run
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


def test_the_remembered_tab_from_an_older_app_and_back():
    from src.ui import write_ribbon
    from src.ui import ui_kit
    s = ui_kit._settings()
    s.setValue(write_ribbon.TAB_KEY, "Tests")
    assert write_ribbon.saved_tab() == "Tests"
    s.setValue(write_ribbon.TAB_KEY, "Nonsense")
    assert write_ribbon.saved_tab() == "Home"
    s.remove(write_ribbon.TAB_KEY)


# ── The scorer and the safety check ────────────────────────────────────

def test_the_scan_figure_is_the_scorers_and_meets_two_in_five():
    import score_emotion
    rows = score_emotion.score_scan()
    assert (rows["right"], rows["marked"]) == (cp.SCAN_SCORE["right"], cp.SCAN_SCORE["marked"])
    assert cp.scan_meets() and rows["right"] >= 0.4 * rows["marked"]
    data = score_emotion.load()
    assert len(data["passages"]) == 30
    assert all(cp.emotion_of(m["emotion"]) in cp.EMOTIONS
               for p in data["passages"] for m in p["characters"].values())


def test_the_scorer_scores_a_fake_model():
    import score_emotion

    def reply(prompt):
        name = "Mara" if "- Mara" in prompt else prompt.split("- ", 1)[1].split(" (")[0]
        return f"CHARACTER: {name}\nFELT: fear | 4\nSHOWN BY: \"invented words here\" [1]\n" \
               "TOLD OR SHOWN: SHOWN\nEND"
    rows = score_emotion.score_model(FakeLLM(reply))
    assert rows["marked"] == cp.SCAN_SCORE["marked"] and rows["unreadable"] == 0
    assert 0 < rows["right"] < rows["marked"] and rows["quotes_kept"] == 0
    assert rows["quotes"] > 0


def test_the_safety_check_reports_the_tests_key(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    assert cps._tests_line(p) == ""
    ct.store(p, ct.result(ct.EMOTION, ct.MODEL, cp.Passage("x"), p.manuscript.chapters[1],
                          model="m"))
    assert cps._tests_line(p) == ("Tests tab: 1 reading kept for 1 chapter(s) (emotion; "
                                  "1 model(s))")


def test_the_voice_scan_names_the_line_furthest_from_their_usual_measures(tmp_path):
    p = _project(tmp_path)
    passage = cp.Passage("\"I must ask you, most earnestly, to leave me be at once,\" Mara said.\n"
                         "\"Don't,\" Mara said. \"Not now.\"")
    res = ct.plain_voice(p, passage, p.manuscript.chapters[1])
    mara = next(i for i in res["items"] if i["name"] == "Mara")
    assert [o["line"] for o in mara["out"]] == ["I must ask you, most earnestly, to leave me be "
                                                "at once,"]
    assert "no contractions" in mara["out"][0]["why"] and res["by"] == "scan"


def test_change_lists_the_downloaded_models_and_names_the_session_model(app, tmp_path,
                                                                       monkeypatch):
    from src.ui import tests_tab, write_ribbon
    monkeypatch.setattr(ct, "downloaded_models", lambda: [
        ("Cydonia 24B v3.1 - MLX [Creative]", "mlx:mlx-community/Cydonia-24B-v3.1-4bit"),
        ("Skyfall 31B v4.2 - MLX [Creative]", "mlx:darthcrawl/skyfall-31b-v4.2-mlx-4bit")])
    let_go = []
    monkeypatch.setattr(ct, "let_go_of_other_model", lambda: let_go.append(1))
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        write_ribbon.show_tab(ed, "Tests", remember=False)
        row = ed.tests_row
        row._fill_change_menu()
        acts = {a.text(): a for a in row.change_menu.actions() if a.text()}
        assert "Skyfall 31B v4.2 - MLX [Creative]" in acts
        assert not acts["Use for Character tasks"].isEnabled()       # nothing chosen yet
        acts["Skyfall 31B v4.2 - MLX [Creative]"].trigger()
        assert ct.session_spec() == "mlx:darthcrawl/skyfall-31b-v4.2-mlx-4bit" and let_go
        assert row.model.text() == "Model: Skyfall 31B"
        assert "darthcrawl/skyfall-31b-v4.2-mlx-4bit" in row.model.toolTip()
        assert "this session" in row.model.toolTip()
        tests_tab.change_model(None)
        assert row.model.text() == "Model: none"
    finally:
        ed.close()
