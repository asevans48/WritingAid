"""C.13: Say it aloud. The checks for the ear (F.5) on a Novel's spoken lines
(the narration with the session's tick), on a script as it is heard (the
same findings as the page's marks), timed at the project's pace; the card;
Right · Not right in the ear check's own counts; no model in any tier; no
tick changed, no mark added, nothing stored; 🗣 Voice ▾ and a true story's
🗣 Say it aloud; a project from before. No model is loaded.
"""

import os
import shutil
import sys
import time
from datetime import datetime
from html import unescape
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import character_tests as ct
from src.ai import say_aloud as sa
from src.data import check_outcomes as co
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

# Forty words with no pause in them: a breath in a mouth, fine on a page.
FORTY = ("we walked down past the boats and the nets and the stone wall and the "
         "harbour office and the bait shop and the school and the long "
         "row of houses to the end of the pier where the light was")
assert len(FORTY.split()) == 40
NOVEL = ("The fog came in after supper.\n"
         f"\"{FORTY},\" Mara said.\n"
         "\"Fine,\" Jonah said. \"Bring the lamp.\"\n"
         f"Then {FORTY}.\n")
SCRIPT = ("## Cold open\n"
          "[MUSIC: low strings]\n"
          "HOST: Last week the council voted to sell the pier for $40m and nobody came.\n"
          "GUEST: We had fifteen people at the meeting (most of them from the boat club) "
          "and fifteen percent of the town signed.\n"
          f"HOST: And then {FORTY}.\n"
          "[AD BREAK]\n"
          "GUEST: Six slick ships slipped out before dawn.\n")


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
    sa.set_narration(False)
    pk.set_current(None)
    yield
    sa.set_narration(False)
    ct.set_session(None)
    pk.set_current(None)
    pk.forget()
    cbk.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel", text=NOVEL):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / "The Pier.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content="Calm.\n"),
                             Chapter(id="c2", number=2, title="The Pier", content=text)]
    p.characters = [Character(id="m", name="Mara", character_type="protagonist"),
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


def _select_all(ed):
    from PyQt6.QtGui import QTextCursor
    c = QTextCursor(ed.editor.document())
    c.setPosition(0)
    c.setPosition(len(ed.editor.toPlainText().rstrip("\n")), QTextCursor.MoveMode.KeepAnchor)
    ed.editor.setTextCursor(c)


def _trips(res):
    return [(t["check"], t["words"], t["quote"]) for it in res["items"] for t in it["trips"]]


# ── What it reads ──────────────────────────────────────────────────────

def test_a_forty_word_spoken_line_is_out_of_breath_and_the_narration_waits_for_the_tick(
        tmp_path):
    p = _project(tmp_path)
    got = sa.scan(p, NOVEL)
    assert got["reads"] == sa.SPOKEN and not got["narration"]
    assert [(it["speaker"], it["words"]) for it in got["items"]] == [("Mara", 40)]
    trip = got["items"][0]["trips"][0]
    assert trip["check"] == "breath" and trip["words"] == "Out of breath"
    assert "40 words" in trip["message"]
    assert NOVEL[got["items"][0]["start"]:got["items"][0]["end"]] == FORTY + ","
    assert not any(FORTY + "." in q for _c, _w, q in _trips(got))       # not the narration
    assert {s["name"]: (s["lines"], s["trip"]) for s in got["speakers"]} == {
        "Mara": (1, 1), "Jonah": (2, 0)}
    assert got["lines"] == 3 and got["words"] == 40 + 1 + 3
    assert got["longest"]["words"] == 40 and got["longest"]["speaker"] == "Mara"
    # The tick: the narration is read too, and the spoken line keeps its speaker.
    on = sa.scan(p, NOVEL, with_narration=True)
    assert on["narration"]
    who = [(it["speaker"], it["trips"][0]["check"]) for it in on["items"]]
    assert who == [("Mara", "breath"), (sa.NARRATION, "breath")]
    assert NOVEL[on["items"][1]["start"]:on["items"][1]["end"]] == f"Then {FORTY}."
    assert {s["name"] for s in on["speakers"]} == {"Mara", "Jonah", sa.NARRATION}


def test_the_seconds_are_at_the_projects_speaking_pace(tmp_path):
    from src.data import runtime
    p = _project(tmp_path)
    assert sa.pace(p) == runtime.DEFAULT_PACE == 150        # a Novel's pace is a reading one
    assert sa.scan(p, NOVEL)["items"][0]["seconds"] == 16   # 40 words at 150 a minute
    q = _project(tmp_path / "pod", kind="podcast", text=SCRIPT)
    assert runtime.set_pace(q, 120)
    assert sa.pace(q) == 120
    got = sa.scan(q, SCRIPT)
    line = next(it for it in got["items"] if FORTY in it["line"])
    assert line["words"] == 42 and line["seconds"] == round(42 * 60 / 120)
    assert sa.fmt(75) == "1 min 15 s"


def test_a_script_lists_what_the_pages_marks_list_for_the_same_passage(tmp_path):
    from src.data import script_marks
    from src.utils import ear_flags
    from src.utils.ear_checks import EAR_KIND_SET
    p = _project(tmp_path, kind="podcast", text=SCRIPT)
    assert sa.reads(p) == sa.HEARD
    got = sa.scan(p, SCRIPT, offset=100)
    card = sorted((t["check"], t["start"] - 100, t["end"] - 100)
                  for it in got["items"] for t in it["trips"])
    rules = SimpleNamespace(project=p, _style_cache={})         # the page's way (F.5)
    page, offset = [], 0
    for block in SCRIPT.split("\n"):
        for i in ear_flags.issues(rules, block, set(EAR_KIND_SET)):
            page.append((i.kind, offset + i.start, offset + i.end))
        offset += len(block) + 1
    assert card == sorted(page) and len(card) >= 5
    kinds = {c for c, _a, _b in card}
    assert {"breath", "say_aloud", "misheard", "lost_thread", "hard_to_say"} <= kinds
    assert not any("MUSIC" in SCRIPT[a:b] or "HOST:" in SCRIPT[a:b] for _c, a, b in card)
    assert not any(it["line"].startswith(("HOST", "GUEST")) for it in got["items"])
    names = {s["name"]: (s["lines"], s["trip"]) for s in got["speakers"]}
    assert names["HOST"] == (2, 2) and names["GUEST"] == (2, 2)
    assert sum(n for n, _t in names.values()) == got["lines"]
    # Its words are timed as Read Aloud says them: cues and labels left out.
    assert got["words"] == len(script_marks.aloud(p, SCRIPT).split())


def test_an_article_reads_every_paragraph_with_no_tick(tmp_path):
    p = _project(tmp_path, kind="journalism", text=f"The council met.\n{FORTY}.\n")
    got = sa.scan(p, f"The council met.\n{FORTY}.\n", with_narration=False)
    assert got["reads"] == sa.ALL and not got["narration"]
    assert [it["trips"][0]["check"] for it in got["items"]] == ["breath"]
    assert got["speakers"] == []


def test_every_shown_check_clears_two_in_five_and_the_figure_is_f5s():
    from src.utils import ear_checks
    assert sa.shown_checks() == ear_checks.EAR_KINDS
    for kind, (right, of) in ear_checks.SCORES.items():
        assert f"{sa._label(kind)} {right} of {of}" in sa.figure()


# ── On the Tests tab ───────────────────────────────────────────────────

def test_say_it_aloud_is_last_in_voice_and_runs_with_no_model_in_any_tier(app, tmp_path,
                                                                         monkeypatch):
    from src.data import readiness_state as rs
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        assert [a.text() for a in row.voice.menu().actions()][-1] == "Say it aloud"
        assert row.aloud.toolTip().startswith("Say it aloud: which lines trip the tongue")
        assert "No model is needed" in row.aloud.toolTip()
        assert "Say it aloud" in row.voice.toolTip()
        assert row.aloud_button.isHidden()
        # A model is set up, fails, raises: never asked, never built (T2, T11).
        built = []
        monkeypatch.setattr(ct, "choice", lambda: ct.Choice("Cydonia-24B", "mlx:x", "session"))
        monkeypatch.setattr(ct, "build_llm", lambda chosen: built.append(chosen) or 1 / 0)
        _select_all(ed)
        res = tests_tab.run(ed, ct.ALOUD)
        assert res is not None and res["kind"] == "aloud" and res["by"] == ct.SCAN
        assert ct.heading(res).endswith(" · Scan") and not res["notice"]
        assert row.task is None and built == []
        assert ct.KEY not in rs.load(p)                            # nothing kept (T9)
        assert ct.store(p, res) is False
        html = unescape(ed.companion.panel.tests_label.text())
        assert "Say it aloud" in html and "Out of breath" in html
        assert "Reads the spoken lines only" in html
        assert "☐ " + sa.NARRATION_TICK in html
        assert "The longest stretch without a breath: 40 words" in html
        assert "Lines that trip, per speaker: Mara 1 of 1 line · Jonah 0 of 2 lines" in html
        assert "🔊 Read it aloud" in html
        # The cursor in the scene, nothing highlighted: the scene at the cursor.
        from PyQt6.QtGui import QTextCursor
        c = QTextCursor(ed.editor.document())
        c.setPosition(3)
        ed.editor.setTextCursor(c)
        assert tests_tab.run(ed, ct.ALOUD)["what"] == "the scene at the cursor"
    finally:
        ed.close()


def test_the_tick_reads_the_card_again_and_is_remembered_for_the_session(app, tmp_path):
    from src.ui import tests_cards
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        from src.ui import tests_tab
        _select_all(ed)
        res = tests_tab.run(ed, ct.ALOUD)
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"aloudnarr:{res['_id']}")
        top = panel._tests[0]
        assert top["narration"] and sa.narration()
        assert len([r for r in panel._tests if r["kind"] == "aloud"]) == 1   # replaced
        assert sa.NARRATION in [it["speaker"] for it in top["items"]]
        assert "☑ " + sa.NARRATION_TICK in unescape(panel.tests_label.text())
        again = tests_tab.run(ed, ct.ALOUD)                         # remembered
        assert again["narration"]
        tests_cards.on_link(panel, f"aloudnarr:{again['_id']}")
        assert not sa.narration() and not panel._tests[0]["narration"]
    finally:
        ed.close()


def test_no_tick_changes_no_mark_is_added_and_the_text_stays(app, tmp_path):
    from src.data import check_switches, companion_state
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path, kind="podcast", text=SCRIPT)
    ed = _editor(app, p)
    try:
        app.processEvents()
        ticks = check_switches.resolve(p)
        state = companion_state.load(p)
        marks = len(ed.editor.extraSelections())
        text = ed.editor.toPlainText()
        _select_all(ed)
        res = tests_tab.run(ed, ct.ALOUD)
        panel = ed.companion.panel
        tests_cards.on_link(panel, f"aloudgo:{res['_id']}:0:0")
        trip = res["items"][0]["trips"][0]
        assert ed.editor.textCursor().selectedText() == trip["quote"]
        tests_cards.on_link(panel, f"go:{res['_id']}:0:q")
        assert ed.editor.textCursor().selectedText() == res["items"][0]["line"]
        app.processEvents()
        assert check_switches.resolve(p) == ticks
        assert companion_state.load(p) == state
        assert len(ed.editor.extraSelections()) == marks
        assert ed.editor.toPlainText() == text
        assert not ed.editor.document().isModified() or ed.editor.toPlainText() == text
    finally:
        ed.close()


def test_right_and_not_right_land_in_the_ear_checks_own_counts(app, tmp_path):
    from src.data import answer_scores
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path, kind="podcast", text=SCRIPT)
    ed = _editor(app, p)
    try:
        assert answer_scores.start(p, "hard_to_say")              # the trial (M.2)
        _select_all(ed)
        res = tests_tab.run(ed, ct.ALOUD)
        panel = ed.companion.panel
        spots = {t["check"]: f"{i}.{j}" for i, it in enumerate(res["items"])
                 for j, t in enumerate(it["trips"])}
        html = unescape(panel.tests_label.text())
        assert "counted for the check “Too long for one breath”" in html
        tests_cards.on_link(panel, f"score:{res['_id']}:{spots['breath']}:right")
        tests_cards.on_link(panel, f"score:{res['_id']}:{spots['breath']}:right")   # once
        tests_cards.on_link(panel, f"score:{res['_id']}:{spots['hard_to_say']}:wrong")
        tests_cards.on_link(panel, f"score:{res['_id']}:{spots['say_aloud']}:right")
        breath = co.outcome(p, "style:breath", co.SCRIPT)
        assert (breath.accepted, breath.not_a_problem, breath.kind) == (1, 0, co.SCRIPT)
        assert co.outcome(p, "style:hard_to_say", co.SCRIPT).not_a_problem == 1
        assert co.outcome(p, "style:say_aloud", co.SCRIPT).accepted == 1
        assert co.outcome(p, "style:breath", co.NOVEL).answers == 0     # the script's only
        assert answer_scores.trial_counts(p, "hard_to_say") == (0, 1)
        assert not any(k.startswith("model:") for k in co.counts(p))   # not a model's note
        assert "you said right" in unescape(panel.tests_label.text())
    finally:
        ed.close()


def test_a_novels_answer_counts_for_the_novel(app, tmp_path):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _select_all(ed)
        res = tests_tab.run(ed, ct.ALOUD)
        tests_cards.on_link(ed.companion.panel, f"score:{res['_id']}:0.0:wrong")
        assert co.outcome(p, "style:breath", co.NOVEL).not_a_problem == 1
    finally:
        ed.close()


def test_read_it_aloud_selects_the_words_and_starts_read_aloud(app, tmp_path, monkeypatch):
    from src.ui import tests_cards, tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        said = []
        monkeypatch.setattr(ed, "_tts_speak_chapter",
                            lambda: said.append(ed.editor.textCursor().selectedText()))
        _select_all(ed)
        res = tests_tab.run(ed, ct.ALOUD)
        c = ed.editor.textCursor()
        c.clearSelection()
        ed.editor.setTextCursor(c)
        tests_cards.on_link(ed.companion.panel, f"aloudread:{res['_id']}")
        assert said and said[0].replace(" ", "\n") == NOVEL.strip()
        ed.editor.insertPlainText("x")                             # the words change
        tests_cards.on_link(ed.companion.panel, f"aloudread:{res['_id']}")
        assert len(said) == 1
        assert "The text has changed" in unescape(ed.companion.panel.tests_label.text())
    finally:
        ed.close()


def test_with_no_spoken_lines_the_card_says_so_and_offers_the_tick(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path, text="The fog came in.\nNobody spoke.\n")
    ed = _editor(app, p)
    try:
        _select_all(ed)
        res = tests_tab.run(ed, ct.ALOUD)
        assert res["empty"].startswith("No spoken lines here.")
        html = unescape(ed.companion.panel.tests_label.text())
        assert "No spoken lines here" in html and sa.NARRATION_TICK in html
        sa.set_narration(True)
        res = tests_tab.run(ed, ct.ALOUD)
        assert not res["empty"] and res["lines"] == 2
        assert "Nothing trips" in unescape(ed.companion.panel.tests_label.text())
    finally:
        ed.close()


@pytest.mark.parametrize("kind", ["journalism", "editorial_series", "true_podcast"])
def test_in_a_true_story_the_button_is_say_it_aloud_itself(app, tmp_path, kind):
    from src.ui import tests_tab
    p = _project(tmp_path, kind="podcast" if kind == "true_podcast" else kind,
                 text=SCRIPT if kind == "true_podcast" else f"The council met.\n{FORTY}.\n")
    if kind == "true_podcast":
        pk.set_true_story(p, True)
    ed = _editor(app, p)
    try:
        row = ed.tests_row
        row.sync()
        assert row.voice.isHidden() and not row.aloud_button.isHidden()
        assert row.aloud_button.text() == "🗣 Say it aloud"
        assert row.aloud_button.toolTip().startswith("Say it aloud:")
        _select_all(ed)
        row.aloud_button.click()
        res = ed.companion.panel._tests[0]
        assert res["kind"] == "aloud" and res["by"] == ct.SCAN
        assert res["reads"] == (sa.HEARD if kind == "true_podcast" else sa.ALL)
        assert any(t["check"] == "breath" for it in res["items"] for t in it["trips"])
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
        res = tests_tab.run(ed, ct.ALOUD)
        assert res is not None and res["kind"] == "aloud" and res["by"] == ct.SCAN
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
            assert tests_tab.run(ed, ct.ALOUD)["kind"] == "aloud"
            q.save_project(str(path))
            ed.close()
            return q
        round_trip()
        first = path.read_bytes()
        q = round_trip()
        assert path.read_bytes() == first
        assert ct.KEY not in rs.load(q) and "outcomes" not in rs.load(q)
    finally:
        shutil.rmtree(d, ignore_errors=True)
