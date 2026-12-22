"""C.7: Wants and subtext. The exchange's measures (a question left
unanswered, a change of subject, a line that trails off), the exchange at the
cursor, prompt 11 with a fake model (the goals first, nothing private), the
"no subtext" note, every tier (T1 to T11), 🎬 Scene ▾, a true story, the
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
from src.ai import wants_subtext as ws
from src.data import check_outcomes as co
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

BEFORE = "The boats came in late.\n"
PIER = ("Mara stood at the end of the pier with the letter in her pocket.\n"
        "\"Will you stay for the winter?\" Mara asked.\n"
        "\"The nets want mending before the frost,\" Jonah said.\n"
        "\"I could help with the nets,\" Mara said. \"If you stayed.\"\n"
        "\"Did you sell the boat?\" Mara asked.\n"
        "\"No,\" Jonah said. \"Not yet, and I thought—\"\n"
        "Mara looked at the nets. \"Friday,\" she said.\n")
REPLY = ("[THINK]they circle it[/THINK]\n"
         "CHARACTER: Mara\nWANTS: Him to stay through the winter\n"
         "SAYS: she could help with the nets\n"
         "UNSAID: she is afraid of being alone | \"If you stayed.\" [4]\n"
         "TACTIC: begs\nGETS IT: NO\nEND\n"
         "CHARACTER: Jonah\nWANTS: to leave without a quarrel\n"
         "SAYS: the nets need mending\n"
         "UNSAID: he has signed on already | \"words that are nowhere in it\" [3]\n"
         "TACTIC: stonewalls\nGETS IT: PARTLY\nEND\n"
         "CHARACTER: Nadia\nWANTS: nothing\nEND\n"
         "TURN: 6 | \"Not yet\" | Jonah takes the ground\n")
PLAIN_REPLY = ("CHARACTER: Mara\nWANTS: Jonah to stay for the winter\n"
               "SAYS: asks Jonah to stay for the winter\nUNSAID: NONE\nTACTIC: ASK\n"
               "GETS IT: NO\nEND\n"
               "CHARACTER: Jonah\nWANTS: to mend the nets before the frost\n"
               "SAYS: the nets need mending before the frost\nUNSAID: NONE\nTACTIC: NONE\n"
               "GETS IT: YES\nEND\nTURN: NONE\n")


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


def _project(tmp_path, kind="novel", pier=PIER):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=BEFORE),
                             Chapter(id="c2", number=2, title="The Pier", content=pier)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              want="to keep her brother home",
                              motivations="fear of being alone",
                              notes="a harbour pilot", secret="she sank the boat"),
                    Character(id="j", name="Jonah", character_type="major",
                              want="to get away from the island",
                              notes="her brother; talks too much when nervous")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_current(p)
    return p


def _exchange(text=PIER):
    a, b = ws.exchange_in(text, text.index("The nets"))
    return cp.Passage(text[a:b], a, True, "The Pier", exchange=True)


def _editor(app, p, chapter=1):
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(p.manuscript.chapters[chapter], project=p)
    ed.resize(1440, 900)
    ed.show()
    app.processEvents()
    return ed


def _cursor(ed, at=None):
    from PyQt6.QtGui import QTextCursor
    c = QTextCursor(ed.editor.document())
    c.setPosition(PIER.index("The nets") if at is None else at)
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


# ── The measures and the exchange ──────────────────────────────────────

def test_an_unanswered_question_and_a_change_of_subject_are_found_and_an_answered_one_is_not():
    got = ws.measure(cp.Passage(PIER), ["Mara", "Jonah"])
    found = {(f["field"], f["who"], f["quote"]) for f in got["findings"]}
    assert ("unanswered", "Mara", "Will you stay for the winter?") in found
    assert ("change", "Jonah", "The nets want mending before the frost,") in found
    assert ("trail", "Jonah", "Not yet, and I thought—") in found
    # "Did you sell the boat?" is answered ("No"), and "No" changes nothing.
    assert not any(q == "Did you sell the boat?" for _f, _w, q in found)
    assert not any(f == "change" and q == "No," for f, _w, q in found)
    for f in got["findings"]:                          # each quote is where it says
        assert PIER[f["start"]:f["end"]] == f["quote"]
    assert got["speakers"]["Mara"]["lines"] == 5 and got["speakers"]["Jonah"]["lines"] == 3
    assert got["speakers"]["Mara"]["asked"] == 2


def test_an_answer_that_takes_up_the_question_is_not_unanswered():
    text = ("\"Where did you leave the boat?\" Mara asked.\n"
            "\"The boat is tied up below the harbour wall,\" Jonah said.\n"
            "\"Below the wall?\" Mara asked.\n\"Since dawn,\" Jonah said.\n")
    got = ws.measure(cp.Passage(text), ["Mara", "Jonah"])
    assert got["findings"] == []


def test_the_exchange_at_the_cursor_is_the_run_of_dialogue_with_its_beats():
    text = ("The tide was out and the pier was empty for the first time in a week.\n"
            "\"You came,\" Mara said.\n"
            "Jonah set down the bag.\n"
            "\"I said I would,\" Jonah said.\n"
            + "The wind rose over the harbour and the gulls went quiet. " * 12 + "\n"
            "\"Later,\" Mara said.\n")
    a, b = ws.exchange_in(text, text.index("set down"))
    assert text[a:b].startswith("\"You came,\"") and text[a:b].endswith("Jonah said.")
    assert ws.exchange_in(text, 5) is None                    # narration: no exchange


# ── Prompt 11 with a fake model ────────────────────────────────────────

def test_prompt_11_holds_the_goals_first_and_nothing_private_and_its_blocks_parse(tmp_path):
    p = _project(tmp_path)
    llm = FakeLLM(REPLY)
    res = ws.model_wants(llm, p, _exchange(), p.manuscript.chapters[1])
    call = llm.calls[0]
    assert call["system"].startswith(cp.WANTS_SYSTEM) and call["temperature"] == 0.2
    assert call["max_tokens"] == 700 and call["task_type"] == "character_wants"
    prompt = call["prompt"]
    assert "- Mara (protagonist): wants: to keep her brother home; drives: fear of being " \
           "alone; a harbour pilot" in prompt
    assert "she sank the boat" not in prompt                  # never the secret (F.7)
    assert "[1] \"Will you stay for the winter?\" Mara asked." in prompt
    assert "Mara stood at the end of the pier" not in prompt   # the exchange only
    assert "TURN:" in prompt and "TACTIC: <one of ASK, PRESS, DEFLECT" in prompt
    mara, jonah = res["speakers"]
    assert mara["wants"] == "Him to stay through the winter" and mara["tactic"] == "PLEAD"
    assert mara["gets"] == "NO" and mara["unsaid"] == "she is afraid of being alone"
    assert jonah["tactic"] == "other: stonewalls"              # outside the list
    assert jonah["unsaid"] == "" and res["dropped"] == 1       # its quote is not there
    assert res["unknown"] == 1                                 # Nadia is not listed
    gap = res["items"][mara["item"]]
    assert PIER[gap["start"]:gap["end"]] == "If you stayed" and gap["para"] == 3
    turn = res["items"][res["turn"]["item"]]
    assert PIER[turn["start"]:turn["end"]] == "Not yet" and res["turn"]["who"]
    assert not res["no_subtext"]
    assert ws.speaker_line(mara) == ("Mara wants him to stay through the winter · says she could "
                                     "help with the nets · leaves unsaid she is afraid of being "
                                     "alone · pleads · doesn't get it")
    assert ws.beside_goal(mara["wants"], ws.goal_of(p, "Mara")).startswith(
        "this goes beside their goal: to keep her brother home")


def test_the_compact_prompt_and_the_parser_on_partial_and_broken_replies(tmp_path):
    p = _project(tmp_path)
    passage = _exchange()
    system, user = cp.wants_prompt(p.characters, passage.numbered(), compact=True)
    assert "- Mara (protagonist): wants: to keep her brother home; drives: fear of being " \
           "alone" in user
    assert "a harbour pilot" not in user and "TURN" not in user
    assert "UNSAID: <what they leave unsaid, under 15 words, or NONE>\n" in user
    got = cp.parse_wants("CHARACTER: Mara\nWANTS: him to stay\nUNSAID: fear | \"If you "
                         "stayed.\"\nTACTIC: ASK\nEND\nTURN: 4 | \"If you stayed.\" | x",
                         passage, ["Mara", "Jonah"], compact=True)
    assert got["speakers"][0]["quote"] == "" and got["speakers"][0]["unsaid"] == "fear"
    assert got["turn"] is None and got["speakers"][0]["gets"] == "UNCLEAR"
    cut = cp.parse_wants("CHARACTER: Mara\nWANTS: him to stay\nSAYS: help", passage, ["Mara"])
    assert cut["speakers"][0]["says"] == "help"                # cut off before END: kept
    for broken in ("I think they both want something.", "CHARACTER: Mara\nSAYS: x\nEND",
                   "CHARACTER: Nobody\nWANTS: x\nEND", ""):
        with pytest.raises(cp.Unreadable):
            cp.parse_wants(broken, passage, ["Mara", "Jonah"])


def test_everyone_says_what_they_want_is_the_models_note(tmp_path):
    p = _project(tmp_path)
    res = ws.model_wants(FakeLLM(PLAIN_REPLY), p, _exchange(), p.manuscript.chapters[1])
    assert res["no_subtext"] and res["turn"] is None
    assert not ws.no_subtext([dict(res["speakers"][0], unsaid="that she is afraid")])


# ── On screen, in every tier ───────────────────────────────────────────

@pytest.mark.parametrize("failure", ["none", "raises", "nonsense", "timeout"])
def test_every_tier_gives_the_goals_and_the_measures_and_stores_nothing(app, tmp_path,
                                                                     monkeypatch, failure):
    from src.ui import tests_tab
    p = _project(tmp_path)
    if failure != "none":
        llm = {"raises": FakeLLM(raises=RuntimeError("the server refused the key")),
               "nonsense": FakeLLM("They both want something, I think."),
               "timeout": FakeLLM(REPLY, wait=2.5)}[failure]
        _with_model(monkeypatch, llm)
    if failure == "timeout":
        monkeypatch.setattr(ct, "READING_LIMIT_S", 1)
    ed = _editor(app, p)
    try:
        _cursor(ed)
        tests_tab.run(ed, ct.WANTS)
        if failure == "timeout":
            end = time.monotonic() + 8
            while time.monotonic() < end and ed.tests_row.task is not None:
                app.processEvents()
                time.sleep(0.05)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.NOTES_BY and res["what"] == "the exchange at the cursor"
        assert [s["name"] for s in res["speakers"]] == ["Mara", "Jonah"]
        assert {i["field"] for i in res["items"]} == {"unanswered", "change", "trail"}
        words = {"none": "", "raises": "couldn't answer (the server refused the key)",
                 "nonsense": "answer couldn't be read", "timeout": "didn't answer in time"}
        assert words[failure] in res["notice"]
        html = panel.tests_label.text()
        assert "Wants and subtext" in html and "<b>Your notes</b>" in html
        assert "their goal: to keep her brother home; drives: fear of being alone" in html
        assert "Asks, and gets no answer in the next line" in html and "Trails off" in html
        assert "What the text shows; a model reads what they want." in html
        assert "she sank the boat" not in html and "Not right" not in html
        if failure != "none":
            assert "Try again" in html
        from src.ui import background
        background.wait_all(5000)
        app.processEvents()
        assert len(panel._tests) == 1 and ct.stored(p, "c2") == []      # T9
    finally:
        ed.close()


def test_not_an_exchange_says_so_and_is_never_empty(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path, pier="Mara walked the length of the pier and back again.\n")
    ed = _editor(app, p)
    try:
        _cursor(ed, 5)
        res = tests_tab.run(ed, ct.WANTS)
        assert res["empty"] == ws.NOT_AN_EXCHANGE and res["silent"] == ["Mara"]
        assert ws.NOT_AN_EXCHANGE in ed.companion.panel.tests_label.text()
    finally:
        ed.close()


def test_a_models_reading_is_drawn_beside_the_goals_kept_and_scored(app, tmp_path,
                                                                     monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _with_model(monkeypatch, FakeLLM(REPLY))
        before = ed.editor.toPlainText()
        _cursor(ed)
        tests_tab.run(ed, ct.WANTS)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        assert res["by"] == ct.MODEL and ct.check_for(res) == f"model:wants|{FakeLLM.model}"
        html = panel.tests_label.text()
        assert "<b>Mara</b> wants him to stay through the winter" in html
        assert "this goes beside their goal: to keep her brother home" in html
        assert "<b>The turn</b>" in html and "Jonah takes the ground" in html
        assert "named someone not listed" in html and "she sank the boat" not in html
        tests_cards.on_link(panel, f"score:{res['_id']}:s0:right")
        tests_cards.on_link(panel, f"score:{res['_id']}:s0:wrong")      # once per note
        tests_cards.on_link(panel, f"score:{res['_id']}:turn:wrong")
        out = co.outcome(p, f"model:wants|{FakeLLM.model}")
        assert out.accepted == 1 and out.not_a_problem == 1
        i = res["speakers"][0]["item"]
        tests_cards.on_link(panel, f"go:{res['_id']}:{i}:q")
        assert ed.editor.textCursor().selectedText() == "If you stayed"
        assert ed.editor.toPlainText() == before                  # nothing changed (T10)
        kept = ct.stored(p, "c2")
        assert kept[0]["kind"] == "wants" and kept[0]["by"] == ct.MODEL
        assert "to keep her brother home" not in str(kept[0])     # goals read when drawn
        from src.data import answer_scores
        assert answer_scores.label(f"model:wants|{FakeLLM.model}").startswith(
            "The model's wants-and-subtext readings")
    finally:
        ed.close()


def test_no_subtext_is_a_note_with_right_and_not_right(app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _with_model(monkeypatch, FakeLLM(PLAIN_REPLY))
        _cursor(ed)
        tests_tab.run(ed, ct.WANTS)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        html = panel.tests_label.text()
        assert "Everyone says what they want here: no subtext" in html
        assert f"score:{res['_id']}:plain:right" in html
        tests_cards.on_link(panel, f"score:{res['_id']}:plain:wrong")
        assert co.outcome(p, f"model:wants|{FakeLLM.model}").not_a_problem == 1
    finally:
        ed.close()


def test_wants_sits_in_scene_after_whose_head_and_reads_the_highlight_or_the_exchange(app,
                                                                                     tmp_path):
    from PyQt6.QtGui import QTextCursor
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert [a.text() for a in row.scene.menu().actions()] == [
            "Tone", "Senses", "Whose head?", "Wants and subtext", "this chapter", "Who knows what",
            "Check against the facts"]  # C.9, C.11, C.14; C.15: Cold read is in 👁 Reader ▾
        assert row.wants.toolTip().startswith("Wants and subtext:")
        assert "Wants and subtext" in row.scene.toolTip()
        _cursor(ed)
        res = tests_tab.run(ed, ct.WANTS)
        assert res["start"] == PIER.index("\"Will") and res["what"] == "the exchange at the cursor"
        c = QTextCursor(ed.editor.document())
        a = PIER.index("\"I could")
        c.setPosition(a)
        c.setPosition(PIER.index("\"Friday"), QTextCursor.MoveMode.KeepAnchor)
        ed.editor.setTextCursor(c)
        res = tests_tab.run(ed, ct.WANTS)
        assert res["start"] == a and res["what"] == "4 paragraphs"
        _cursor(ed, 3)                                   # in narration: the scene
        assert tests_tab.run(ed, ct.WANTS)["what"] == "the scene at the cursor"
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
        assert row.scene.isHidden() and not row.passage.isHidden()
        assert "Wants and subtext" not in [a.text() for a in row.passage.menu().actions()]
        _cursor(ed)
        assert tests_tab.run(ed, ct.WANTS) is None
        assert "true story" in ed.companion.panel.tests_label.text()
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
        res = tests_tab.run(ed, ct.WANTS)
        if ct.offered(q):
            assert res is not None and res["kind"] == "wants" and res["by"] == ct.NOTES_BY
        else:
            assert res is None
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
            assert tests_tab.run(ed, ct.WANTS)["kind"] == "wants"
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

def test_the_scorer_counts_the_speakers_and_scores_a_fake_model():
    import score_character_tests as sct
    data = sct.load_wants()
    assert len(data["passages"]) == 15
    assert sum(1 for p in data["passages"] if not p["subtext"]) == 6
    rows = sct.score_wants_plain()
    assert rows["passages"] == 15 and rows["dialogue"] == 15 and rows["found"] == rows["speakers"]

    def reply(prompt):
        names = [l[2:].split(" (")[0] for l in prompt.split("\n") if l.startswith("- ")]
        return "".join(f"CHARACTER: {n}\nWANTS: to stay at home\nSAYS: to stay at home\n"
                       "UNSAID: NONE\nTACTIC: ASK\nGETS IT: YES\nEND\n" for n in names)
    got = sct.score_wants_model(FakeLLM(reply), compact=True)
    assert got["passages"] == 15 and got["unreadable"] == 0 and got["read"] == 30
    assert got["plain_said"] == 6 and got["plain_false"] == 9
    assert 0 < got["right"] < 30                       # "stay" and "home" are some wants
    assert "| No model (the goals and the measures) |" in sct.wants_table(rows, {"x": got})


def test_the_safety_check_reports_a_kept_reading(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    c2 = p.manuscript.chapters[1]
    plain = ws.plain_wants(p, _exchange(), c2)
    assert not ct.store(p, plain) and cps._tests_line(p) == ""      # never kept
    res = ws.model_wants(FakeLLM(REPLY), p, _exchange(), c2)
    assert ct.store(p, res)
    assert cps._tests_line(p) == "Tests tab: 1 reading kept for 1 chapter(s) (wants; 1 model(s))"
