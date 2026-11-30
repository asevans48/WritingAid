"""G.12: one canon across formats, and the spoiler guard.

A hybrid project (a novel and its podcast season) reads each part against
the other formats' facts (the model's notes, ``canon_across``), a part
against the part it is adapted from (no model, ``pair_checks``), and notes
what a part gives away before its time (``spoiler_guard``). A project of one
manuscript reads exactly as before. Fake models only.
"""

import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import canon_across, spoiler_guard, story_ledger, story_read
from src.ai import readiness as rd
from src.data import adapted_from as af
from src.data import readiness_state as rs
from src.data import series_status as ss
from src.models import chapter_backups as cb
from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject
from src.utils import pair_checks as pc

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

STORM = "The storm came in off the sea. Tobias tied the boats down and went home.\n"
PIER = ("Mara stood on the pier. Her eyes were grey as slate. Three ships sailed out of "
        "Greywater at dawn, and she watched them go.\n")
REVEAL = "That night Tobias told her the truth. Mara was the captain's daughter all along.\n"
LOW_TIDE = ("## Cold open\nHOST: Mara stood on the pier, her blue eyes on the water. Four "
            "ships sailed out of Greywater at dawn.\n[MUSIC: sting]\n")
SAME = ("## Cold open\nHOST: At dawn three ships sailed out of Greywater. Mara stood on the "
        "pier and watched them go.\n")
CALL_LOG = ("HOST: Mara, the captain's daughter, picked up the phone. Nobody else was "
            "awake.\n")


class FakeLLM:
    model = "fake-reader"

    def __init__(self):
        self.prompts = []

    def generate_text(self, prompt, system="", **kw):
        self.prompts.append(prompt)
        if "Outline this chapter" in prompt:                     # the chapter digest
            return "SCENE | She | they wait | she decides to go | NONE\nREADER | 3 | fine | NONE"
        if "Look for three kinds of problem" not in prompt:
            n = len(re.findall(r"^\d+\. \[", prompt, re.M))
            return "\n".join(f"{i + 1}. REAL — weak" for i in range(n)) or "NONE"
        if "CHAPTER (The Pier)" in prompt:
            return ('NONE\nFACT | Mara | grey eyes | "Her eyes were grey as slate"\n'
                    'FACT | Greywater | three ships sailed at dawn | '
                    '"Three ships sailed out of Greywater at dawn"\n')
        if "CHAPTER (The Reveal)" in prompt:
            return 'NONE\nFACT | Mara | is the captain\'s daughter | "Mara was the captain\'s daughter"\n'
        if "CHAPTER (Low Tide)" in prompt and "her blue eyes" in prompt \
                and "FACTS FROM THE PROJECT'S OTHER FORMATS" in prompt:
            return ('CONTINUITY | "her blue eyes on the water" | "Her eyes were grey as slate" '
                    '| Her eyes were grey in the novel\n'
                    'FACT | Mara | stands on the pier | "Mara stood on the pier"\n')
        return "NONE"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    pk.set_current(None)
    yield
    pk.set_current(None)
    pk.forget()
    cb.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, episode=LOW_TIDE, season="podcast", link=True):
    """A saved Novel "Night Shift" (c1–c3) with a season "The Fall" (f1, f2)."""
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / "Night Shift.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=t, content=x)
                             for n, t, x in ((1, "The Storm", STORM), (2, "The Pier", PIER),
                                             (3, "The Reveal", REVEAL))]
    sp = p.create_subproject("The Fall")
    sp.manuscript.chapters = [Chapter(id="f1", number=1, title="Low Tide", content=episode),
                              Chapter(id="f2", number=2, title="The Call Log",
                                      content=CALL_LOG)]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    if season:
        assert pk.set_manuscript_kind(p, sp.id, season)
    if link:
        assert af.link(p, "f1", "c2")
    return p, sp.id


def _read_all(p, season, llm=None):
    llm = llm or FakeLLM()
    rd.book_report(p, llm=llm)                     # the novel first: its facts are recorded
    return rd.book_report(p, scope=season, llm=llm), llm


def _issues(app, p):
    from src.ui.readiness_issues import ChapterIssues
    view = ChapterIssues()
    view.outline_project = lambda: p
    view.resize(900, 700)
    return view


# ── One canon: the model's notes ───────────────────────────────────────

def test_a_contradiction_with_another_format_is_a_note_with_both_places(app, tmp_path):
    p, season = _project(tmp_path)
    report, llm = _read_all(p, season)
    low = next(c for c in report.chapters if c.chapter_id == "f1")
    r = low.results["continuity"]
    assert r.items == [] and r.count == 0                 # not counted against readiness
    assert len(r.notes) == 1
    note = r.notes[0]
    assert note.text == "her blue eyes on the water"
    assert note.reason == ("In “The Pier” (Night Shift): “Her eyes were grey as slate”. Her "
                           "eyes were grey in the novel. Which is intended?")
    assert note.other["chapter"] == "c2" and note.other["model"] == "fake-reader"
    assert "1 noted below, not counted" in r.message
    # The episode's prompt named where each fact came from.
    read = next(x for x in llm.prompts if "CHAPTER (Low Tide)" in x
                and "Look for three kinds of problem" in x)
    assert "[“The Pier” (Night Shift)] Mara: grey eyes" in read
    # Stored with the result, and read back from the cache.
    again = rd.book_report(p, scope=season)
    assert next(c for c in again.chapters if c.chapter_id == "f1").results[
        "continuity"].notes[0].text == "her blue eyes on the water"
    # On screen: under Continuity, with both places to go to.
    view = _issues(app, p)
    shown = []
    view.show_requested.connect(lambda cid, q, at: shown.append((cid, q)))
    view.show_chapter(low, text=LOW_TIDE)
    html = view.toHtml()
    assert "Across formats" in html and "Open “The Pier” (Night Shift)" in html
    assert "Right" in html and "Not right" in html
    i = next(n for n, (k, it) in enumerate(view._links)
             if k == "canon-open" and it[1] == "c2")
    from PyQt6.QtCore import QUrl
    view._on_link(QUrl(f"issue:{i}"))
    assert shown[-1] == ("c2", "Her eyes were grey as slate")
    j = next(n for n, (k, it) in enumerate(view._links) if k == "canon-show")
    view._on_link(QUrl(f"issue:{j}"))
    assert shown[-1][0] == "f1"


def test_an_identical_retelling_raises_nothing(tmp_path):
    p, season = _project(tmp_path, episode=SAME)
    report, _llm = _read_all(p, season)
    low = next(c for c in report.chapters if c.chapter_id == "f1")
    assert low.results["continuity"].notes == []
    assert canon_across.pair_notes(p, "f1") == []


# ── A part and its source, without a model ─────────────────────────────

def test_what_differs_from_the_source_is_found_without_a_model(tmp_path):
    p, _season = _project(tmp_path)
    notes = canon_across.pair_notes(p, "f1")
    assert [(n.what, n.quote, n.other) for n in notes] == [("number", "Four ships",
                                                             "Three ships")]
    assert notes[0].message == ("“The Pier” (Night Shift) says “Three ships”; this episode "
                                "says “Four ships” (a number). Which is right?")
    assert LOW_TIDE[notes[0].start:notes[0].end] == "Four ships"
    # Only parts joined by Adapted from are read against each other.
    assert canon_across.pair_notes(p, "f2") == []


def test_the_pair_check_reads_dates_seasons_times_and_names():
    there = ("Mara watched from the pier in the spring of 1962. It was a Tuesday. The storm "
             "broke at dusk over Greywater.")
    here = ("Marra watched from the pier in the autumn of 1963. It was a Tuesday. The storm "
            "broke at dawn over Greywater.")
    got = [(d.what, d.quote, d.other) for d in pc.find(here, there, ["Mara"])]
    assert got == [("name", "Marra", "Mara"), ("season", "autumn", "spring"),
                   ("date", "1963", "1962"), ("time of day", "dawn", "dusk")]
    # Told in other words and another order, with the same facts: nothing.
    other_words = ("At dusk the storm broke over Greywater. Mara, on the pier, watched; it was "
                   "spring, 1962, a Tuesday.")
    assert pc.find(other_words, there, ["Mara"]) == []
    # Night and dusk agree; two names on record are never one name spelt twice.
    assert pc.find("The storm broke that night over Greywater.", there) == []
    assert pc.find("Mark watched from the pier.", "Mara watched from the pier.",
                   ["Mark", "Mara"]) == []


# ── The spoiler guard ──────────────────────────────────────────────────

def test_a_spoiler_is_noted_only_when_the_dates_say_so(tmp_path):
    p, season = _project(tmp_path)
    _read_all(p, season)
    # No dates: the guard says what it needs and does nothing.
    assert "needs publish dates" in spoiler_guard.needs(p)
    assert spoiler_guard.notes_for(p, "f2") == []
    # The episode comes out before the novel's reveal: noted on the episode.
    ss.set_date(p, "c3", "2026-03-03")
    ss.set_date(p, "f2", "2026-01-12")
    assert spoiler_guard.needs(p) == ""
    got = spoiler_guard.notes_for(p, "f2")
    assert [s.message for s in got] == [
        "Gives away “Mara is the captain's daughter” (“The Reveal” (Night Shift), out "
        "3 March 2026) on 12 January 2026."]
    assert CALL_LOG[got[0].start:got[0].end].startswith("Mara, the captain's daughter")
    assert spoiler_guard.notes_for(p, "c3") == []       # never on the part that tells it
    # The episode comes out after: nothing.
    ss.set_date(p, "f2", "2026-04-01")
    assert spoiler_guard.notes_for(p, "f2") == []
    # Told earlier in the novel itself (an earlier chapter, dated before): nothing.
    ss.set_date(p, "f2", "2026-01-12")
    p.manuscript.chapters[0].content = STORM + "Everyone knew Mara was the captain's daughter.\n"
    ss.set_date(p, "c1", "2026-01-01")
    assert spoiler_guard.notes_for(p, "f2") == []


def test_answers_are_remembered_and_counted(app, tmp_path):
    from PyQt6.QtCore import QUrl
    from src.data import check_outcomes as co
    p, season = _project(tmp_path)
    report, _llm = _read_all(p, season)
    ss.set_date(p, "c3", "2026-03-03")
    ss.set_date(p, "f2", "2026-01-12")
    call = next(c for c in report.chapters if c.chapter_id == "f2")
    view = _issues(app, p)
    view.show_chapter(call, text=CALL_LOG)
    html = view.toHtml()
    assert "Gives away" in html and "Not a spoiler" in html and "Meant" in html
    i = next(n for n, (k, it) in enumerate(view._links)
             if k == "canon-answer" and it[0] == "notspoiler")
    view._on_link(QUrl(f"issue:{i}"))
    assert "Gives away" not in view.toPlainText().split("You answered")[0]
    assert "take that back" in view.toHtml()
    o = co.outcome(p, spoiler_guard.CHECK, co.SCRIPT)
    assert (o.accepted, o.not_a_problem) == (0, 1)
    # Remembered: a reopened project shows it answered, not as a note.
    q = WriterProject.load_project(p.project_path)
    pk.forget()
    view2 = _issues(app, q)
    view2.show_chapter(call, text=CALL_LOG)
    assert "Gives away" not in view2.toPlainText().split("You answered")[0]
    # Take it back: shown again.
    k = next(n for n, (kk, it) in enumerate(view2._links)
             if kk == "canon-answer" and it[0] == "unsay")
    view2._on_link(QUrl(f"issue:{k}"))
    assert "Gives away" in view2.toPlainText()
    # Meant counts as right; the model's Not right counts against that model.
    m = next(n for n, (kk, it) in enumerate(view2._links)
             if kk == "canon-answer" and it[0] == "meant")
    view2._on_link(QUrl(f"issue:{m}"))
    assert co.outcome(q, spoiler_guard.CHECK, co.SCRIPT).accepted == 1
    low = next(c for c in report.chapters if c.chapter_id == "f1")
    view2.show_chapter(low, text=LOW_TIDE)
    w = next(n for n, (kk, it) in enumerate(view2._links)
             if kk == "canon-answer" and it[0] == "wrong" and it[1]["kind"] == "model")
    view2._on_link(QUrl(f"issue:{w}"))
    check = "model:contradiction|fake-reader"
    assert co.outcome(q, check, co.SCRIPT).not_a_problem == 1
    from src.data import answer_scores as sc
    assert sc.label(check) == "The model's reading across formats (fake-reader)"
    assert sc.label(spoiler_guard.CHECK) == "The spoiler guard"
    # The pair note's Right is counted, and said.
    r = next(n for n, (kk, it) in enumerate(view2._links)
             if kk == "canon-answer" and it[0] == "right" and it[1]["kind"] == "pair")
    view2._on_link(QUrl(f"issue:{r}"))
    assert co.outcome(q, canon_across.PAIR_CHECK, co.SCRIPT).accepted == 1
    assert "you said right" in view2.toPlainText()


def test_the_style_sheet_lists_the_other_formats_facts(app, tmp_path):
    p, season = _project(tmp_path)
    _read_all(p, season)
    view = _issues(app, p)
    view.style_sheet = story_ledger.for_project(p, season).all_facts()
    view.show_style_sheet()
    text = view.toPlainText()
    assert "From the project's other formats" in text
    assert "Mara: grey eyes" in text and "“The Pier” (Night Shift)" in text
    view.style_sheet = story_ledger.for_project(p, None).all_facts()   # the novel's sheet
    view.show_style_sheet()
    text = view.toPlainText()
    assert "Mara: stands on the pier" in text and "“Low Tide” (The Fall)" in text
    assert "Mara: grey eyes · “The Pier”" not in text


# ── A project of one manuscript reads exactly as before ────────────────

def test_one_manuscript_reads_as_before(app, tmp_path):
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.project_path = str(tmp_path / "book.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=t, content=x)
                             for n, t, x in ((1, "The Storm", STORM), (2, "The Pier", PIER),
                                             (3, "The Reveal", REVEAL))]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    llm = FakeLLM()
    report = rd.book_report(p, llm=llm)
    assert not canon_across.applies(p)
    book = rd.Book(p, None)
    ledger = story_ledger.for_book(book)
    for ch in p.manuscript.chapters:
        assert ledger.shown_key(ch, ch.content) == ledger.shown_hash(ch, ch.content)
        assert canon_across.key(p, None, ch, ch.content) == ""
    # The same prompt as the builder before this piece, and no notes stored.
    read = [x for x in llm.prompts if "Look for three kinds of problem" in x]
    assert all("OTHER FORMATS" not in x for x in read)
    shown = ledger.shown(p.manuscript.chapters[2], REVEAL)
    assert story_read.build_prompt(p, p.manuscript.chapters[2], REVEAL, book, False, shown) \
        in read
    data = json.dumps(rs.load(p))
    assert '"notes"' not in data and '"other"' not in data
    assert all(not r.notes for c in report.chapters for r in c.results.values())
    view = _issues(app, p)
    view.show_chapter(report.chapters[1], text=PIER)
    assert "Across formats" not in view.toPlainText()


def test_a_novel_with_novellas_of_one_kind_and_no_links_is_unchanged(tmp_path):
    p, season = _project(tmp_path, season=None, link=False)
    assert not canon_across.applies(p)
    _read_all(p, season)
    ch = p.get_subproject(season).manuscript.chapters[0]
    assert canon_across.facts_for(p, season, ch, ch.content) == []
    assert canon_across.key(p, season, ch, ch.content) == ""


def test_results_without_notes_are_stored_as_before():
    r = rd.CheckResult(check="continuity", stage="scene", status="ready", count=0)
    assert "notes" not in r.to_dict()
    item = rd.Item(start=0, end=3, text="abc", reason="r")
    assert "other" not in item.to_dict()
    old = {"check": "continuity", "stage": "scene", "status": "ready", "count": 0,
           "items": [{"start": 0, "end": 3, "text": "abc", "reason": "r"}]}
    back = rd.CheckResult.from_dict(old)
    assert back.notes == [] and back.items[0].other is None
    assert rd.CheckResult.from_dict(dict(old, notes="newer shape")).notes == []


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_opens_reads_and_saves_unchanged(app, tmp_path, kind,
                                                                 monkeypatch):
    import src.models.project as model
    from kind_samples import build

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        assert not canon_across.applies(q)
        report = rd.book_report(q)
        view = _issues(app, q)
        view.show_chapter(report.chapters[0])
        assert "Across formats" not in view.toPlainText()
        q.save_project(path)
        pk.set_current(None)

    def files():
        return {k: v for k, v in _files(folder).items()
                if "backup_" not in k and "companion_state" not in k and "readiness" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            report = rd.book_report(q)
            view = _issues(app, q)
            view.show_chapter(report.chapters[0])
            assert "Across formats" not in view.toPlainText()
            q.save_project(str(path))
            return q
        round_trip()
        first = path.read_bytes()
        q = round_trip()
        assert path.read_bytes() == first
        assert not pk.kind_path(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ── The benchmark's cross-format cases (scripts/measure_misses.py) ─────

class CrossLLM:
    """Records a fact for every novel chapter (the reveal as itself) and,
    for an episode read against the novel's facts, one note on its first
    words: enough to see the counting, not a measure of anything."""
    model = "fake-cross"

    def generate_text(self, prompt, system="", **kw):
        if "Outline this chapter" in prompt:
            return "SCENE | She | they wait | she decides to go | NONE\nREADER | 3 | fine | NONE"
        if "Look for three kinds of problem" not in prompt:
            n = len(re.findall(r"^\d+\. \[", prompt, re.M))
            return "\n".join(f"{i + 1}. REAL — weak" for i in range(n)) or "NONE"
        m = re.search(r"CHAPTER \((.*?)\):\n(.*?)\n\n", prompt, re.S)
        title, body = m.group(1), m.group(2)
        if "Mara was the captain's daughter" in body:
            return ("NONE\nFACT | Mara | was the captain's daughter | "
                    "\"Mara was the captain's daughter\"")
        if title.startswith("Chapter"):
            first = re.split(r"(?<=[.!?])\s", body.strip())[0]
            return f'NONE\nFACT | Greywater | {first[:40]} | "{first}"'
        if "FACTS FROM THE PROJECT'S OTHER FORMATS" in prompt:
            facts = re.findall(r'^- \[.*?\] .*? — "(.*)"$', prompt, re.M)
            words = " ".join(body.split("HOST: ", 1)[-1].split()[:6])
            if facts:
                return f'CONTINUITY | "{words}" | "{facts[0]}" | told differently'
        return "NONE"


def test_the_cross_format_cases_are_scored_and_reported(tmp_path, monkeypatch):
    import measure_misses as mm
    got = mm.score_cross()
    r = got["rules"]
    # The figures in the code are the scorer's (pair_checks.SCORES).
    assert {k: r[k] for k in pc.SCORES} == pc.SCORES
    assert r["planted"] == 11 and r["controls"] == 4 and r["control_flags"] == 0
    assert "model" not in got
    lines = "\n".join(mm.cross_markdown(got))
    assert "Flags right: **8 of 8**" in lines and "not measured (run with `--model`)" in lines
    # With a (fake) model: the model's notes and the spoiler guard.
    got = mm.score_cross(CrossLLM())
    m, s = got["model"], got["spoiler"]
    assert m["planted"] == 11 and m["controls"] == 4
    assert m["caught"] + len(m["missed"]) == 11
    assert m["control_notes"] == 4                   # the fake notes everything
    assert (s["planted"], s["caught"], s["controls"], s["control_notes"]) == (2, 2, 2, 0)
    text = "\n".join(mm.cross_markdown(got, "fake-cross"))
    assert "With the model (fake-cross)" in text and "Spoilers noted: **2 of 2**" in text
    # --cross-only writes its own report, never over miss_rates.md.
    out = tmp_path / "cross.md"
    before = mm.OUT_MD.read_bytes()
    monkeypatch.setattr(mm, "run_cross", lambda llm=None: {"date": "2026-11-28",
                                                           "cross": got,
                                                           "model_name": "fake-cross"})
    assert mm.main(["--cross-only", "--out", str(out)]) == 0
    assert "Across formats" in out.read_text() and (tmp_path / "cross.json").exists()
    assert mm.OUT_MD.read_bytes() == before


def test_the_safety_check_reports_the_notes_and_answers(tmp_path):
    import check_project_safety as cps
    p, season = _project(tmp_path)
    assert cps._across_line(p) == ""
    _read_all(p, season)
    assert cps._across_line(p) == ("across formats: 1 model note(s) kept with the results, "
                                   "0 answer(s) remembered")
