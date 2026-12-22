"""C.12: Whose narration? The answer key from the chapters' planned points
of view, the passages, the scan (never a passage's own chapter among its
narrator's measures), prompt 15 with a fake model, Try it yourself and Keep
the score, every tier (T1 to T11), the greyed menu line, the card, the
scorer, and projects from before. Fake models only: no model is loaded.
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
from src.ai import prompts_narration as pn
from src.ai import whose_narration as wn
from src.data import check_outcomes as co
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

_PLACES = ["pier", "harbour", "lane", "chapel", "market", "boathouse", "station", "orchard",
           "bridge", "quay", "mill", "lighthouse"]
_THINGS = ["rope", "lantern", "bell", "net", "letter", "key", "coat", "gate", "cup", "map",
           "oar", "candle"]


def mara(seed: int, paragraphs: int = 14) -> str:
    """Short sentences, present tense, first person, a question now and then."""
    out = []
    for i in range(paragraphs):
        p, t = _PLACES[(seed + i) % 12], _THINGS[(seed * 3 + i) % 12]
        q = _THINGS[(seed + 2 * i) % 12]
        out.append(f"I walk to the {p}. The fog is low. I can't see the {t}. "
                   f"Where is it? I wait. The water slaps the stones. I count to ten. "
                   f"Nothing moves. I don't like it. I hold the {q} tight.")
        if i % 4 == 3:
            out.append(f"\"Is anyone there?\" Mara says.")
    return "\n".join(out)


def jonah(seed: int, paragraphs: int = 10) -> str:
    """Long sentences, past tense, third person, no questions."""
    out = []
    for i in range(paragraphs):
        p, t = _PLACES[(seed + i) % 12], _THINGS[(seed * 5 + i) % 12]
        out.append(f"Jonah had walked along the {p} for the better part of an hour, and the "
                   f"fog, which had come in slowly over the water during the afternoon, had "
                   f"settled so thickly around the old {t} that he could scarcely make out "
                   f"the shape of it against the grey stones of the wall. He remembered, "
                   f"with a certain reluctance, that his father had warned him of such "
                   f"evenings when the tide turned early and the boats were drawn up beyond "
                   f"the reach of the lamps. He waited patiently, considering what ought to "
                   f"be done, and resolved at last that he would return before the light "
                   f"failed entirely.")
        if i % 4 == 3:
            out.append("\"I shall go back,\" Jonah said.")
    return "\n".join(out)


def _chapters(texts):
    out = []
    for i, (who, text) in enumerate(texts, 1):
        ch = Chapter(id=f"c{i}", number=i, title=f"Chapter {i}", content=text)
        ch.planning.pov_character = who
        out.append(ch)
    return out


def _project(tmp_path, texts=None, kind="novel"):
    texts = texts if texts is not None else [("Mara", mara(1)), ("Jonah", jonah(2)),
                                             ("Mara", mara(3)), ("Jonah", jonah(4)),
                                             ("Mara", mara(5))]
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = _chapters(texts)
    p.characters = [Character(id="m", name="Mara Quell", character_type="protagonist",
                              notes="lost her brother at sea", secret="she sank the boat"),
                    Character(id="j", name="Jonah", character_type="major")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    return p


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


def _editor(app, p, chapter=-1):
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


def _cursor(ed, at):
    from PyQt6.QtGui import QTextCursor
    c = QTextCursor(ed.editor.document())
    c.setPosition(at)
    ed.editor.setTextCursor(c)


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


def _answer_by_telling(prompt):
    """A fake reader who goes by the telling: "I" is Mara's, else Jonah's."""
    part = prompt.split("PASSAGES WITH THE NAMES REMOVED (numbered):")[1].split("\n\nFor each")[0]
    out = []
    for line in part.strip().splitlines():
        n = line.split("]", 1)[0].strip("[")
        out.append(f"PASSAGE: {n} | {'Mara Quell' if ' I ' in line else 'Jonah'} | the telling")
    return "\n".join(out)


# ── The answer key, the passages and the scan ──────────────────────────

def test_the_narrators_are_the_chapters_planned_points_of_view(tmp_path):
    p = _project(tmp_path)
    chs = wn.chapters(p)
    assert [c["narrator"] for c in chs] == ["Mara Quell", "Jonah", "Mara Quell", "Jonah",
                                            "Mara Quell"]          # "Mara" is her page's name
    assert wn.narrators(chs) == ["Mara Quell", "Jonah"]
    assert wn.why_not(p) == ""


def test_the_passages_are_spread_evenly_and_the_same_each_time(tmp_path):
    p = _project(tmp_path)
    mat = wn.material(p, None)
    rows = mat["rows"]
    assert len(rows) == 8
    assert [r["tagged"] for r in rows].count("Jonah") == 4
    assert {r["chapter_id"] for r in rows} == {"c1", "c2", "c3", "c4", "c5"}
    for r in rows:                                          # narration only, names hidden
        assert '"' not in r["line"] and "Jonah" not in r["line"] and "Mara" not in r["line"]
        assert wn._words(r["line"]) >= wn.PASSAGE_WORDS
        text = p.manuscript.chapters[int(r["chapter_id"][1:]) - 1].content
        assert text[r["start"]:r["end"]] == r["quote"]
    again = wn.material(p, None)["rows"]
    assert [(r["chapter_id"], r["start"]) for r in again] == [(r["chapter_id"], r["start"])
                                                              for r in rows]


def test_a_passages_own_chapter_is_never_in_its_narrators_measures(tmp_path, monkeypatch):
    p = _project(tmp_path)
    chs = wn.chapters(p)
    assert "Jonah" not in wn.profiles([c for c in chs if c["id"] in ("c1", "c2")],
                                      skip=("c2",))           # his one chapter is skipped
    mat = wn.material(p, None)
    seen = []
    real = wn.profiles

    def spy(chs, skip=(), names=None):
        seen.append(tuple(skip))
        return real(chs, skip, names)
    monkeypatch.setattr(wn, "profiles", spy)
    wn.scan_rows(mat)
    assert sorted(set(seen)) == [(c,) for c in ("c1", "c2", "c3", "c4", "c5")]
    for r in mat["rows"]:
        assert (r["chapter_id"],) in seen


def test_two_clearly_different_narrators_score_above_chance(tmp_path):
    p = _project(tmp_path)
    res = wn.plain_narration(p, None, None)
    s = res["score"]
    assert res["by"] == ct.SCAN and s["scored"] == 8 and s["chance"] == 4
    assert s["right"] > s["chance"] and s["right"] == 8
    assert res["alike"] == []


def test_the_same_text_under_two_names_reads_alike(tmp_path):
    same = [("Mara", mara(1, 30)), ("Jonah", mara(1, 30)), ("Mara", mara(1, 30)),
            ("Jonah", mara(1, 30))]
    p = _project(tmp_path, texts=same)
    res = wn.plain_narration(p, None, None)
    assert res["alike"] and set(res["alike"][0][:2]) == {"Mara Quell", "Jonah"}
    assert res["score"]["right"] <= res["score"]["chance"]


def test_this_passage_is_nearest_its_narrator(tmp_path):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[1]                            # Jonah's
    three = "\n".join(ch.content.split("\n")[:3])
    passage = cp.Passage(three, 0, True, ch.title, scene=1, scenes=1)
    res = wn.plain_narration(p, passage, ch, text=ch.content)
    h = res["here"]
    assert h["planned"] == "Jonah" and h["chosen"] == "Jonah" and "text" not in h


def test_one_narrator_only_or_too_little_says_what_is_needed(tmp_path):
    p = _project(tmp_path, texts=[("Mara", mara(1)), ("Mara", mara(2))])
    assert "needs two narrators" in wn.why_not(p)
    res = wn.plain_narration(p, None, None)
    assert "needs two narrators" in res["empty"] and res["items"] == []
    short = _project(tmp_path, texts=[("Mara", mara(1, 2)), ("Jonah", jonah(2, 1))])
    assert "1,500 words" in wn.why_not(short)


def test_a_narrator_with_one_chapter_is_compared_with_but_not_asked_about(tmp_path):
    texts = [("Mara", mara(1, 30)), ("Jonah", jonah(2, 20)), ("Mara", mara(3, 30))]
    p = _project(tmp_path, texts=texts)
    res = wn.plain_narration(p, None, None)
    assert res["left_out"] == ["Jonah"]
    assert {r["tagged"] for r in res["items"]} == {"Mara Quell"}
    assert res["score"]["right"] == res["score"]["scored"] > 0


# ── Prompt 15 with a fake model ────────────────────────────────────────

def test_prompt_15_holds_no_dialogue_and_no_name_and_its_answers_parse(tmp_path, monkeypatch):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[-1]
    passage = cp.Passage("\n".join(ch.content.split("\n")[:3]), 0, True, ch.title)
    llm = FakeLLM(_answer_by_telling)
    avoided = []
    real = wn.samples

    def spy(chs, narrator, avoid, names, compact):
        avoided.append(set(avoid))
        return real(chs, narrator, avoid, names, compact)
    monkeypatch.setattr(wn, "samples", spy)
    res = wn.model_narration(llm, p, passage, ch, text=ch.content)
    sent = llm.calls[0]
    assert sent["system"].startswith(pn.NARRATION_SYSTEM) and sent["temperature"] == 0.2
    part = sent["prompt"].split("PASSAGES WITH THE NAMES REMOVED (numbered):")[1]
    assert '"' not in part.split("For each")[0]               # no dialogue
    assert "Mara" not in part and "Jonah" not in part and "Quell" not in part
    assert "sank the boat" not in sent["prompt"] and "brother" not in sent["prompt"]
    head = sent["prompt"].split("PASSAGES WITH")[0]
    assert head.count("- Mara Quell:") == 2 and head.count("- Jonah:") == 2
    sent_rows = [r for r in res["items"] if r["scored"]]
    for seen in avoided:                                       # never a passage's chapter,
        assert {r["chapter_id"] for r in sent_rows} <= seen and "c5" in seen   # nor this one
    assert res["cut"] > 0 and all(r.get("cut") for r in res["items"] if not r["scored"])
    assert res["by"] == ct.MODEL and res["score"]["right"] == res["score"]["scored"] > 0
    assert res["here"]["chosen"] == "Mara Quell"               # this passage, asked last
    assert sent_rows[0]["why"] == "the telling"
    assert res["scan_score"]["right"] == 8


def test_unsure_counts_as_wrong_and_an_unknown_name_is_dropped():
    got = pn.parse_narration("PASSAGE: 1 | UNSURE | can't tell\nPASSAGE: 2 | Ewan | x\n"
                             "PASSAGE: 3 | jonah | long\nPASSAGE: 3 | Mara | twice\n"
                             "PASSAGE: 9 | Mara", 4, ["Mara", "Jonah"])
    assert got["picks"] == {1: cp.UNSURE, 3: "Jonah"}
    assert got["unknown"] == 1 and got["dropped"] == 2
    rows = [{"tagged": "Mara", "chosen": cp.UNSURE, "scored": True},
            {"tagged": "Jonah", "chosen": "Jonah", "scored": True}]
    t = cp.tally(rows)
    assert (t["right"], t["scored"], t["unsure"]) == (1, 2, 1)
    with pytest.raises(cp.Unreadable):
        pn.parse_narration("They all sound the same.", 3, ["Mara"])


def test_the_compact_prompt_for_a_local_model():
    narr = [("Mara", ["one sample", "two sample"]), ("Jonah", ["a", "b"]), ("Ewan", ["c"]),
            ("Ada", ["d"])]
    system, user = pn.narration_prompt(narr, [f"passage {i}" for i in range(9)], compact=True)
    assert "Ada" not in user and user.count("- Mara:") == 1
    assert "[5] passage 4" in user and "[6]" not in user
    assert "what in the telling" not in user
    _s, full = pn.narration_prompt(narr, [f"passage {i}" for i in range(9)])
    assert "[8]" in full and "[9]" not in full and full.count("- Mara:") == 2
    assert "what in the telling" in full
    assert cp.PROMPTS["narration"].number == 15 and "prompts_narration" in cp.PROMPT_MODULES


# ── On screen ──────────────────────────────────────────────────────────

def test_voice_menu_has_whose_narration_before_say_it_aloud(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        texts = [a.text() for a in row.voice.menu().actions()]
        assert texts == ["Lines out of voice", "Test an emotion", "Who said it?",
                         "Whose narration?", "Say it aloud"]
        assert row.narration.isEnabled()
        tip = row.narration.toolTip()
        assert tip.startswith("Whose narration?") and "20 of 48" in tip
        _cursor(ed, 10)
        res = tests_tab.run(ed, ct.NARRATION)
        assert res["what"] == "the scene at the cursor" and res["score"]["scored"] == 8
        html = ed.companion.panel.tests_label.text()
        assert "Whose narration?" in html and "<b>Scan</b>" in html
        assert "<b>This passage</b>" in html and "reads most like Mara Quell" in html
        assert "this is Mara Quell&#x27;s chapter ✓" in html
        assert "told who was telling it in 8 of 8 passages; chance is 4 in 8" in html
        assert "Try it yourself" in html and "Keep the score" in html
        assert ct.stored(p, "c5") == []                          # a scan is not stored
    finally:
        ed.close()


def test_one_narrator_greys_the_line_with_its_tooltip(app, tmp_path):
    p = _project(tmp_path, texts=[("Mara", mara(1)), ("", jonah(2)), ("Mara", mara(3))])
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        row.voice.menu().aboutToShow.emit()
        assert not row.narration.isEnabled()
        assert ("needs two narrators, each with a chapter whose plan names its point of view"
                in row.narration.toolTip())
        assert row.voice.menu().toolTipsVisible()
    finally:
        ed.close()


def test_go_to_opens_the_passage_and_changes_nothing(app, tmp_path):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        before = ed.editor.toPlainText()
        res = tests_tab.run(ed, ct.NARRATION)
        panel = ed.companion.panel
        i = next(i for i, r in enumerate(res["items"]) if r["chapter_id"] == "c5")
        tests_cards.on_link(panel, f"ngo:{res['_id']}:{i}")
        got = ed.editor.textCursor().selectedText()
        assert got and got.rstrip(".") == res["items"][i]["quote"].rstrip(".")
        assert ed.editor.toPlainText() == before
        j = next(i for i, r in enumerate(res["items"]) if r["chapter_id"] == "c2")
        tests_cards.on_link(panel, f"ngo:{res['_id']}:{j}")    # no window here to open it in
        assert "to see it" in panel.tests_label.text()
        assert ed.editor.toPlainText() == before
    finally:
        ed.close()


def test_try_it_yourself_scores_the_writer_and_keeps_nothing_until_asked(app, tmp_path):
    from src.ui import tests_cards, tests_tab, who_card
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        res = tests_tab.run(ed, ct.NARRATION)
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"try:{res['_id']}")
        html = panel.tests_label.text()
        assert "names are hidden. Pick whose telling" in html and "Who? ▾" in html
        assert "Mara Quell&#x27;s chapter ✓" not in html and "This passage" not in html
        rows = res["items"]
        for r in rows:
            who_card.pick(panel, res, r["n"], r["tagged"])
        who_card.pick(panel, res, rows[0]["n"], "Jonah")
        tests_cards.on_link(panel, f"answers:{res['_id']}")
        mine = panel._tests[0]
        assert mine["by"] == ct.YOU and mine["kind"] == ct.NARRATION
        assert (mine["score"]["right"], mine["score"]["scored"]) == (7, 8)
        assert mine["beside"]["scan"]["right"] == 8
        assert "You told who was telling it in 7 of 8 passages" in panel.tests_label.text()
        assert ct.stored(p, "c5") == []
        tests_cards.on_link(panel, f"keepscore:{mine['_id']}")
        kept = ct.stored(p, "c5")
        assert len(kept) == 1 and kept[0]["by"] == ct.YOU and kept[0]["kind"] == "narration"
    finally:
        ed.close()


def test_with_a_model_the_reading_is_stored_and_the_note_scored_per_model(app, tmp_path,
                                                                         monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)

    def swapped(prompt):
        return "\n".join(line.replace("Mara Quell", "X").replace("Jonah", "Mara Quell")
                         .replace("X", "Jonah")
                         for line in _answer_by_telling(prompt).splitlines())
    _with_model(monkeypatch, FakeLLM(swapped))
    ed = _editor(app, p)
    try:
        tests_tab.run(ed, ct.NARRATION)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        n = res["score"]["scored"]
        assert res["by"] == ct.MODEL and res["score"]["right"] == 0 and n >= 3
        assert res["alike"] and res["alike"][0][2] == n
        html = panel.tests_label.text()
        assert "chapters read alike" in html
        assert f"Cydonia 24B told who was telling it in 0 of {n} passages" in html
        assert "Mara Quell&#x27;s chapters taken for Jonah&#x27;s" in html
        assert "The scan: 8 of 8" in html
        kept = ct.stored(p, "c5")
        assert kept[0]["kind"] == "narration" and kept[0]["by"] == ct.MODEL
        tests_cards.on_link(panel, f"score:{res['_id']}:a0:right")
        assert co.outcome(p, f"model:narration|{FakeLLM.model}").accepted == 1
    finally:
        ed.close()


def test_the_scans_note_is_scored_under_scan(app, tmp_path):
    from src.ui import tests_cards, tests_tab
    same = [("Mara", mara(1, 30)), ("Jonah", mara(1, 30)), ("Mara", mara(1, 30)),
            ("Jonah", mara(1, 30))]
    p = _project(tmp_path, texts=same)
    ed = _editor(app, p)
    try:
        res = tests_tab.run(ed, ct.NARRATION)
        panel = ed.companion.panel
        assert "chapters read alike" in panel.tests_label.text()
        tests_cards.on_link(panel, f"score:{res['_id']}:a0:wrong")
        assert co.outcome(p, "model:narration|scan").answers == 1
    finally:
        ed.close()


@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout"])
def test_every_tier_gives_the_scans_card_and_stores_nothing(app, tmp_path, monkeypatch,
                                                           failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("They all sound the same to me."),
               "timeout": FakeLLM(_answer_by_telling, wait=2.5)}[failure]
        _with_model(monkeypatch, llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        tests_tab.run(ed, ct.NARRATION)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.SCAN and res["score"]["scored"] == 8
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time"}
        assert words[failure] in res["notice"]
        if failure != "none":
            assert "Try again" in panel.tests_label.text()
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c5") == []
    finally:
        ed.close()


def test_a_scan_below_two_in_five_is_not_shown(tmp_path, monkeypatch):
    monkeypatch.setitem(pn.NARRATION_SCAN_SCORE, "right", 1)
    p = _project(tmp_path)
    res = wn.plain_narration(p, None, None)
    assert res["scan"] == "off" and "less than two in five" in res["empty"]
    assert res["score"]["scored"] == 0 and all(not r["chosen"] for r in res["items"])
    assert "not shown" in pn.narration_scan_figure()


def test_hidden_in_a_true_story(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="journalism")
    ed = _editor(app, p)
    try:
        assert ed.tests_row.voice.isHidden()
        assert tests_tab.run(ed, ct.NARRATION) is None
        assert "true story" in ed.companion.panel.tests_label.text()
    finally:
        ed.close()


def test_the_card_fits_a_narrow_panel(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        ed.resize(1024, 600)
        tests_tab.run(ed, ct.NARRATION)
        app.processEvents()
        panel = ed.companion.panel
        from src.ui import test_result_card                     # D.15: the cards, not one label
        assert test_result_card.cards_of(panel)
        for card in test_result_card.cards_of(panel):
            assert card.width() <= panel.width()
            assert all(r.words.wordWrap() for r in card.rows)
    finally:
        ed.close()


def test_a_podcast_says_episodes(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="podcast")
    ed = _editor(app, p)
    try:
        tests_tab.run(ed, ct.NARRATION)
        html = ed.companion.panel.tests_label.text()
        word = pk.word(p, "chapter")
        assert word != "chapter" and f"&#x27;s {word}" in html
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
        ed.tests_row.sync_narration()
        tests_tab.run(ed, ct.NARRATION)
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
            tests_tab.run(ed, ct.NARRATION)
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
    rows = sct.score_narration_scan()
    s = pn.NARRATION_SCAN_SCORE
    assert (rows["right"], rows["passages"], rows["books"]) == (s["right"], s["passages"],
                                                                s["books"])
    assert abs(rows["chance"] - s["chance"]) < 0.01
    assert pn.narration_scan_meets() and rows["right"] >= 0.4 * rows["passages"]
    data = sct.load_narration()
    for name, book in data["books"].items():
        assert len(wn.narrators(book["chapters"])) >= 2
        assert all(c["narrator"] in book["names"] for c in book["chapters"])


def test_the_scorer_scores_a_fake_model():
    import score_character_tests as sct

    def reply(prompt):
        first = prompt.split("- ", 1)[1].split(":", 1)[0]
        part = prompt.split("PASSAGES WITH THE NAMES REMOVED (numbered):")[1].split("\n\nFor")[0]
        n = part.count("\n[") + 1
        return "\n".join(f"PASSAGE: {i} | {first}" for i in range(1, n + 1))
    rows = sct.score_narration_model(FakeLLM(reply), compact=True)
    assert rows["books"] == 2 and rows["unreadable"] == 0
    assert 0 < rows["right"] < rows["passages"]
    assert "Whose narration? (C.12)" in "\n".join(sct._narration_md({"scan": rows}))


def test_the_safety_check_reports_a_kept_score(tmp_path):
    import check_project_safety as cps
    from src.ai import who_said_it as ws
    p = _project(tmp_path)
    ch = p.manuscript.chapters[-1]
    res = wn.plain_narration(p, cp.Passage(ch.content[:400], 0, True, ch.title), ch,
                             text=ch.content)
    assert not ct.store(p, res)                              # not without Keep the score
    assert cps._tests_line(p) == ""
    assert ws.keep_score(p, res)
    assert cps._tests_line(p) == "Tests tab: 1 score kept for 1 chapter(s) (narration)"
