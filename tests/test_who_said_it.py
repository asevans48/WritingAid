"""C.4: Who said it? The answer key, the scan, prompt 8 with a fake model,
the self-test and Keep the score, every tier (T1 to T11), the card, the
scorer, and a project from before. Fake models only: no model is loaded.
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
from src.ai import who_said_it as ws
from src.data import check_outcomes as co
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

# Mara: short, contracted, many questions. Jonah: long, formal, none.
EARLIER = (
    "\"Can't you hear it?\" Mara said. \"It's the bell.\"\n"
    "\"I must confess that I hear nothing whatsoever, though I have certainly been listening "
    "with the greatest care,\" Jonah said.\n"
    "\"Where's the boat?\" Mara asked.\n"
    "\"It is moored, I believe, at the northern end of the harbour, where it shall remain "
    "until the morning,\" Jonah said.\n"
    "\"Who's there? Don't move,\" Mara said.\n"
    "\"Perhaps we ought to consider, with some patience, whether the tide will permit a "
    "crossing tonight,\" Jonah said.\n"
    "\"Isn't it late?\" Mara said.\n"
    "\"Indeed, it is considerably later than I had expected, and therefore I shall walk you "
    "home,\" Jonah said.\n"
    "\"What's wrong? Can't we go?\" Mara asked.\n"
    "\"However much I should wish otherwise, the road is certainly too dark for a lantern "
    "alone,\" Jonah said.\n"
    "\"Won't you come?\" Mara said.\n"
    "\"I shall accompany you, of course, as far as the gate, and then return directly to my "
    "lodgings,\" Jonah said.\n")
PIER = (
    "The fog came in low over the pier.\n"
    "\"Didn't you see it?\" Mara said.\n"
    "\"I am afraid that I saw nothing at all, though I was watching the water most "
    "attentively,\" Jonah said.\n"
    "\"Where'd it go?\" Mara asked.\n"
    "\"It must surely have drifted beyond the breakwater, where the current is considerably "
    "stronger,\" Jonah said.\n"
    "\"Can't we follow?\" Mara said.\n"
    "\"Then go.\"\n"
    "Jonah shook his head. \"I would advise, with the greatest respect, that we wait for the "
    "morning light.\"\n")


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


def _project(tmp_path, earlier=EARLIER, pier=PIER, kind="novel"):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=earlier),
                             Chapter(id="c2", number=2, title="The Pier", content=pier)]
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


REPLY = ("[THINK]short lines are hers[/THINK]\n"
         "LINE: 1 | Mara | a short question, contracted\n"
         "LINE: 2 | Jonah | long and formal\n"
         "LINE: 3 | UNSURE | could be either\n"
         "LINE: 4 | Ewan | the harbour\n"
         "LINE: 5 | Mara | short\n"
         "LINE: 6 | Jonah | an order\n"
         "LINE: 7 | Jonah | formal\n"
         "LINE: 9 | Mara | out of range\n")


# ── The answer key ─────────────────────────────────────────────────────

def test_the_answer_key_from_tags_and_beats_and_an_untagged_line_is_not_scored(tmp_path):
    p = _project(tmp_path)
    mat = ws.material(p, _passage(), p.manuscript.chapters[1], PIER)
    got = [(r["line"], r["tagged"]) for r in mat["rows"]]
    assert got[0] == ("Didn't you see it?", "Mara")
    assert got[1][1] == "Jonah" and got[3][1] == "Jonah"
    assert got[5] == ("Then go.", "")                           # no tag, no beat
    assert got[6][1] == "Jonah"                                 # the beat: Jonah shook his head
    untagged = mat["rows"][5]
    assert not untagged["scored"]
    assert mat["speakers"] == ["Mara", "Jonah"] and mat["measured"] == ["Mara", "Jonah"]
    for r in mat["rows"]:                                       # places in the chapter
        assert PIER.strip()[r["start"]:r["end"]] == r["line"]


def test_the_profiles_never_hold_the_passages_lines(tmp_path):
    whole = EARLIER + PIER                       # the passage's own chapter holds both
    p = _project(tmp_path, earlier="", pier=whole)
    passage = cp.Passage(PIER.strip(), len(EARLIER), title="The Pier")
    mat = ws.material(p, passage, p.manuscript.chapters[1], whole)
    here = {r["line"] for r in mat["rows"]}
    for prof in mat["profiles"].values():
        assert not here & set(prof.lines)
    assert [len(mat["profiles"][n].lines) for n in ("Mara", "Jonah")] == [7, 6]
    for r in mat["rows"]:
        assert whole[r["start"]:r["end"]] == r["line"]


def test_too_few_speakers_says_so(tmp_path):
    p = _project(tmp_path)
    one = "\"Can't you?\" Mara said.\n\"Won't you?\" Mara said."
    res = ws.plain_who(p, _passage(one), p.manuscript.chapters[1], text=one)
    assert res["empty"] == ws.NEEDS_LINES and res["by"] == ct.SCAN
    assert ct.heading(res).startswith("Who said it?")


def test_a_speaker_with_few_lines_elsewhere_is_left_out_and_named(tmp_path):
    p = _project(tmp_path, earlier=EARLIER.split("\"Who's there")[0])   # 2 lines each
    res = ws.plain_who(p, _passage(), p.manuscript.chapters[1], text=PIER)
    assert set(res["left_out"]) == {"Mara", "Jonah"} and res["scan"] == "off"
    assert "Try it yourself" in res["empty"]


# ── The scan ───────────────────────────────────────────────────────────

def test_the_scan_on_two_clearly_different_speakers_scores_above_chance(tmp_path):
    p = _project(tmp_path)
    res = ws.plain_who(p, _passage(), p.manuscript.chapters[1], text=PIER)
    s = res["score"]
    assert res["by"] == ct.SCAN and s["scored"] == 6 and s["choices"] == 2
    assert s["right"] > s["chance"] and s["right"] == 6
    assert ws.figure(res) == "6 of 6 right; chance is 3 in 6"
    assert res["alike"] == []


def test_the_scan_on_two_speakers_with_the_same_lines_says_they_sound_alike(tmp_path):
    same = "".join(f"\"I can't go, can I?\" {who} said.\n" for _ in range(6)
                   for who in ("Mara", "Jonah"))
    here = "".join(f"\"Can't we wait?\" {who} said.\n" for who in ("Mara", "Jonah", "Mara",
                                                                     "Jonah", "Mara", "Jonah"))
    p = _project(tmp_path, earlier=same, pier=here)
    res = ws.plain_who(p, _passage(here), p.manuscript.chapters[1], text=here)
    assert res["alike"] and res["alike"][0][:2] in (["Jonah", "Mara"], ["Mara", "Jonah"])
    assert res["score"]["right"] == 0 and res["score"]["unsure"] == 6


def test_the_tally_counts_who_is_mistaken_for_whom():
    rows = [{"tagged": "Mara", "chosen": "Jonah", "scored": True}] * 2 + \
           [{"tagged": "Jonah", "chosen": "Mara", "scored": True},
            {"tagged": "Jonah", "chosen": "Jonah", "scored": True},
            {"tagged": "", "chosen": "Mara", "scored": False}]
    t = cp.tally(rows)
    assert t["right"] == 1 and t["scored"] == 4 and t["mistaken"]["Mara"] == {"Jonah": 2}
    assert t["alike"] == [["Jonah", "Mara", 3]]
    assert cp.chance_words(12, 3) == "chance is 4 in 12"
    assert cp.chance_words(7, 2) == "chance is about 4 in 7"


# ── Prompt 8 with a fake model ─────────────────────────────────────────

def test_prompt_8_holds_only_spoken_words_and_its_answers_parse(tmp_path):
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    res = ct.model_who(llm, p, _passage(), p.manuscript.chapters[1], text=PIER)
    prompt, system = llm.calls[0]["prompt"], llm.calls[0]["system"]
    assert system.startswith(cp.WHO_SYSTEM) and llm.calls[0]["temperature"] == 0.2
    assert llm.calls[0]["max_tokens"] == 700
    sent = prompt.split("LINES WITH THE NAMES REMOVED (numbered):")[1].split("For each")[0]
    assert "Mara" not in sent and "Jonah" not in sent and "said" not in sent
    assert "fog" not in prompt and "shook his head" not in prompt        # no narration, no beat
    assert '[1] "Didn\'t you see it?"' in sent and '[6] "Then go."' in sent
    usual = prompt.split("LINES WITH THE NAMES REMOVED")[0]
    for r in res["items"]:
        assert f'"{r["line"]}"' not in usual                         # never the passage
    assert "Can't you hear it?" in usual and "she sank" not in prompt
    rows = res["items"]
    assert rows[0]["chosen"] == "Mara" and rows[0]["why"] == "a short question, contracted"
    assert rows[2]["chosen"] == cp.UNSURE                            # shown as unsure
    assert rows[3]["chosen"] == ""                                   # Ewan: dropped, counted
    assert res["unknown"] == 1 and res["dropped_lines"] == 1
    s = res["score"]
    assert (s["right"], s["scored"], s["unsure"]) == (4, 6, 2)       # UNSURE counts as wrong
    assert res["by"] == ct.MODEL and res["short"] == "Cydonia 24B"
    assert res["scan_score"]["right"] == 6


def test_the_compact_prompt_for_a_local_model():
    system, user = cp.who_prompt([("Mara", ["a"] * 9), ("Jonah", ["b"] * 9),
                                  ("Ewan", ["c"] * 9), ("Ada", ["d"] * 9)],
                                 [f"line {i}" for i in range(30)], compact=True)
    assert "- Ada:" not in user and user.count('  "a"') == 4
    assert "[12]" in user and "[13]" not in user
    assert user.rstrip().endswith("LINE: <number> | <name exactly as listed, or UNSURE>")
    _s, full = cp.who_prompt([("Mara", ["a"] * 9), ("Jonah", ["b"] * 9)],
                             [f"line {i}" for i in range(30)])
    assert full.count('  "a"') == 6 and "[20]" in full and "[21]" not in full
    assert "under 12 words" in full
    assert cp.PROMPTS["who"].number == 8 and cp.PROMPTS["who"].reading


def test_the_parser_on_partial_and_broken_replies():
    got = cp.parse_who("LINE: 2 | mara\nLINE: 2 | Jonah\nnoise\nLINE: x | Mara", 3,
                       ["Mara", "Jonah"])
    assert got["picks"] == {2: "Mara"} and got["dropped"] == 2
    with pytest.raises(cp.Unreadable):
        cp.parse_who("Mara says the first one, I think.", 3, ["Mara", "Jonah"])


# ── On screen ──────────────────────────────────────────────────────────

def test_voice_menu_has_who_said_it_and_the_scene_at_the_cursor_is_read(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        texts = [a.text() for a in row.voice.menu().actions()]
        assert texts[:3] == ["Lines out of voice", "Test an emotion", "Who said it?"]
        assert "163 of 331" in row.who.toolTip() and row.who.toolTip().startswith("Who said it?")
        _cursor(ed, 40)                                          # nothing highlighted
        res = tests_tab.run(ed, ct.WHO)
        assert res["what"] == "the scene at the cursor" and res["start"] == 0
        assert res["score"]["scored"] == 6
        panel = ed.companion.panel
        html = panel.tests_label.text()
        assert "Who said it?" in html and "<b>Scan</b>" in html
        assert "told who was speaking in 6 of 6 lines; chance is 3 in 6" in html
        assert "Try it yourself" in html and "Keep the score" in html
        assert "Didn&#x27;t you see it?" in html and "Mara ✓" in html
        assert "no answer key" in html
        assert ct.stored(p, "c2") == []                          # a scan is not stored
    finally:
        ed.close()


def test_go_to_selects_a_line_and_changes_nothing(app, tmp_path):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        before = ed.editor.toPlainText()
        res = tests_tab.run(ed, ct.WHO)
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"go:{res['_id']}:1:w")
        assert ed.editor.textCursor().selectedText() == res["items"][1]["line"]
        assert ed.editor.toPlainText() == before
    finally:
        ed.close()


def test_the_self_test_scores_the_writers_picks_and_keeps_nothing_until_asked(app, tmp_path):
    from src.ui import tests_cards, tests_tab, who_card
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        res = tests_tab.run(ed, ct.WHO)
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"try:{res['_id']}")
        html = panel.tests_label.text()
        assert "The names are hidden" in html and "Who? ▾" in html
        assert "Mara ✓" not in html                               # the answers are hidden
        keyed = ws.self_test_rows(res)
        for r in keyed:
            who_card.pick(panel, res, r["n"], r["tagged"])
        who_card.pick(panel, res, keyed[0]["n"], "Jonah")          # one wrong
        who_card.pick(panel, res, keyed[1]["n"], who_card.CANT_TELL)  # one unsure
        tests_cards.on_link(panel, f"answers:{res['_id']}")
        mine = panel._tests[0]
        assert mine["by"] == ct.YOU and ct.heading(mine).endswith("· You")
        assert (mine["score"]["right"], mine["score"]["scored"]) == (4, 6)
        assert mine["beside"]["scan"]["right"] == 6
        html = panel.tests_label.text()
        assert "You told who was speaking in 4 of 6 lines" in html
        assert "The scan: 6 of 6" in html
        assert ct.stored(p, "c2") == []                           # nothing until Keep the score
        tests_cards.on_link(panel, f"keepscore:{mine['_id']}")
        kept = ct.stored(p, "c2")
        assert len(kept) == 1 and kept[0]["by"] == ct.YOU and kept[0]["kept"]
        assert "score kept" in panel.tests_label.text()
        tests_cards.on_link(panel, f"keepscore:{res['_id']}")      # the scan's, on asking
        assert [r["by"] for r in ct.stored(p, "c2")] == [ct.SCAN, ct.YOU]
        tests_cards.chapter_loaded(ed)                             # they come back
        assert {r["by"] for r in panel._tests} == {ct.SCAN, ct.YOU}
    finally:
        ed.close()


def test_with_a_model_the_reading_is_stored_and_the_note_scored_per_model(app, tmp_path,
                                                                         monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    wrong = "\n".join(f"LINE: {n} | {'Jonah' if n in (1, 3, 5) else 'Mara'} | swapped"
                      for n in range(1, 8))
    _with_model(monkeypatch, FakeLLM(wrong))
    ed = _editor(app, p)
    try:
        tests_tab.run(ed, ct.WHO)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and res["score"]["right"] == 0
        assert res["alike"] == [["Jonah", "Mara", 6]]
        html = panel.tests_label.text()
        assert "Mara and Jonah sound alike here" in html or "Jonah and Mara sound alike here" in html
        assert "Cydonia 24B told who was speaking in 0 of 6 lines" in html
        assert "mistaken for Jonah 3 times" in html and "The scan: 6 of 6" in html
        kept = ct.stored(p, "c2")
        assert kept[0]["kind"] == "who" and kept[0]["by"] == ct.MODEL
        tests_cards.on_link(panel, f"score:{res['_id']}:a0:right")
        assert co.outcome(p, f"model:who|{FakeLLM.model}").accepted == 1
        assert ct.check_for(res) == f"model:who|{FakeLLM.model}"
        tests_tab.run(ed, ct.WHO)                                  # Try it yourself beside it
        _settle(app, ed)
    finally:
        ed.close()


def test_the_scans_note_is_scored_under_scan(app, tmp_path):
    from src.ui import tests_cards, tests_tab
    same = "".join(f"\"I can't go, can I?\" {who} said.\n" for _ in range(6)
                   for who in ("Mara", "Jonah"))
    here = "".join(f"\"Can't we wait?\" {who} said.\n" for who in ("Mara", "Jonah", "Mara",
                                                                     "Jonah", "Mara", "Jonah"))
    p = _project(tmp_path, earlier=same, pier=here)
    ed = _editor(app, p)
    try:
        res = tests_tab.run(ed, ct.WHO)
        panel = ed.companion.panel
        assert "sound alike here" in panel.tests_label.text()
        tests_cards.on_link(panel, f"score:{res['_id']}:a0:wrong")
        assert co.outcome(p, "model:who|scan").answers == 1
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
               "timeout": FakeLLM(REPLY, wait=2.5)}[failure]
        _with_model(monkeypatch, llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        tests_tab.run(ed, ct.WHO)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.SCAN and res["score"]["scored"] == 6
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time"}
        assert words[failure] in res["notice"]
        if failure != "none":
            assert "Try again" in panel.tests_label.text()
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []
    finally:
        ed.close()


def test_hidden_in_a_true_story(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="journalism")
    ed = _editor(app, p)
    try:
        assert tests_tab.run(ed, ct.WHO) is None
        assert "true story" in ed.companion.panel.tests_label.text()
    finally:
        ed.close()


def test_the_card_fits_a_narrow_panel(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        ed.resize(1024, 600)
        tests_tab.run(ed, ct.WHO)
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
        tests_tab.run(ed, ct.WHO)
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
            tests_tab.run(ed, ct.WHO)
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
    rows = sct.score_scan()
    assert (rows["right"], rows["lines"]) == (cp.WHO_SCAN_SCORE["right"],
                                              cp.WHO_SCAN_SCORE["lines"])
    assert abs(rows["chance"] - cp.WHO_SCAN_SCORE["chance"]) < 0.01
    assert cp.who_scan_meets() and rows["right"] >= 0.4 * rows["lines"]
    data = sct.load()
    assert len(data["passages"]) >= 30 and len(data["books"]) >= 8
    for p in data["passages"]:                              # never a passage's line as usual
        usual = {l for ls in data["books"][p["book"]]["usual"].values() for l in ls}
        here = {r["line"] for r in ws.rows_for(p["text"], data["books"][p["book"]]["names"])[0]}
        assert not here & usual


def test_the_scorer_scores_a_fake_model():
    import score_character_tests as sct

    def reply(prompt):
        first = prompt.split("- ", 1)[1].split(":", 1)[0]
        n = prompt.split("LINES WITH THE NAMES REMOVED")[1].count("\n[")
        return "\n".join(f"LINE: {i} | {first}" for i in range(1, n + 1))
    data = sct.load()
    data = dict(data, passages=data["passages"][:6])
    rows = sct.score_model(FakeLLM(reply), data, compact=True)
    assert rows["passages"] == 6 and rows["unreadable"] == 0
    assert 0 < rows["right"] < rows["lines"]


def test_the_safety_check_reports_a_kept_score(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    res = ws.plain_who(p, _passage(), p.manuscript.chapters[1], text=PIER)
    assert not ct.store(p, res)                              # not without Keep the score
    assert cps._tests_line(p) == ""
    assert ws.keep_score(p, res)
    assert cps._tests_line(p) == "Tests tab: 1 score kept for 1 chapter(s) (who)"
