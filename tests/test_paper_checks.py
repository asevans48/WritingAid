"""Z.16: checks for a paper (``src/utils/paper_checks.py``, the Form report
in ``hook_report``, ``src/ui/paper_checks_ui.py``; "Claims too much",
``src/utils/overclaim.py``; A reviewer's objections in ``objections``).

Written first; run in the test round (phase Z: built first, tested after).
Invented text and references; ``tmp_path``; no model (a fake one for the
reviewer's request)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from src.ai import objections as ob  # noqa: E402
from src.ai import paper_package as pp  # noqa: E402
from src.data import citations as cit  # noqa: E402
from src.data import part_forms  # noqa: E402
from src.data import references as refs  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import source_links as sl  # noqa: E402
from src.data import sources_store  # noqa: E402
from src.data import submission_store as store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402
from src.utils import overclaim as oc  # noqa: E402
from src.utils import paper_checks as pc  # noqa: E402

INTRO = ("Levels fell in three summers.\n\nEarlier surveys disagree (Brandt, 2019).\n")
METHODS = "We read the weekly records for six years.\n"
DISCUSSION = "The council acted late in each dry year.\n"
MAIN = store.scope_key(None)


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _ref(p, family, year, title):
    s = sources_store.add(p, f"{family} {year}", kind="article")
    refs.set_details(p, s["id"], authors=[{"family": family, "given": "A."}], year=year,
                     title=title, container="Water Journal")
    return sources_store.get(p, s["id"])


def _paper(tmp_path, kind="academic"):
    """Three sections (Introduction, Methods, Discussion); Shaw 2025 cited
    in the introduction, Marr 2024 never; "(Brandt, 2019)" typed with no
    reference; an abstract of 9 words that says 40 percent, which the paper
    does not."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name="Reservoir Study", manuscript=Manuscript(title="Reservoir Study"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Introduction", content=INTRO),
                             Chapter(id="c2", number=2, title="Methods", content=METHODS),
                             Chapter(id="c3", number=3, title="Discussion", content=DISCUSSION)]
    p.save_project(p.project_path)
    pk.set_kind(p, kind)
    for cid, form in (("c1", "introduction"), ("c2", "methods"), ("c3", "discussion")):
        part_forms.set_form(p, cid, form)
    cited = _ref(p, "Shaw", "2025", "Levels")
    _ref(p, "Marr", "2024", "Never cited")
    ch = p.manuscript.chapters[0]
    rs = cit.references(p)
    mark = cit.mark_for(next(r for r in rs if r["id"] == cited["id"]), rs)
    i = ch.content.index("three summers") + len("three summers")
    ch.content = ch.content[:i] + " " + mark + ch.content[i:]
    sl.make(ch, cited, mark, sl.line_of(ch.content, i))
    store.set_text(p, MAIN, pp.ABSTRACT,
                   "[Length: 150 to 250 words]\n\nLevels fell 40 percent in three summers.")
    return p


def _ids(p):
    by = {s["name"]: s["id"] for s in sources_store.sources(p)}
    return by["Shaw 2025"], by["Marr 2024"]


# ── The Form report's rows ─────────────────────────────────────────────

def test_each_row_of_the_report_with_its_answer(tmp_path):
    p = _paper(tmp_path)
    rows = pc.measures(p, None, p.manuscript)
    by = {g: [r for r in rows if r.group == g] for g in pc.GROUPS}
    # the loose citation, with its section
    assert [r.text for r in by[pc.LOOSE]] == ["“(Brandt, 2019)” in Introduction"]
    # the reference never cited, by its short form; the cited one not listed
    assert [r.text for r in by[pc.UNCITED]] == ["Marr, 2024"]
    # the abstract: 7 words against 150 to 250; "40 percent" not in the paper
    assert by[pc.ABSTRACT][0].text == "7 words, against 150 to 250"
    assert by[pc.ABSTRACT][0].note == "143 under the length."
    assert by[pc.ABSTRACT][1].text.startswith("1 thing in it the paper does not hold")
    assert "40 percent" in by[pc.ABSTRACT][1].note
    # each section: its length against its form's, and its empty cards
    texts = [r.text for r in by[pc.SECTIONS]]
    assert any(t.startswith("Introduction: length,") and "500 to 1,000" in t for t in texts)
    assert any(t.startswith("Methods: outline cards left empty,") for t in texts)
    assert len(by[pc.SECTIONS]) == 6
    # sentences only: the report adds nothing to findings, metrics or the scorecard
    from src.ai.chapter_analysis_agent import ReportSection
    from src.ai import hook_report as hr
    sec = ReportSection(report_type=hr.KIND, chapter_title="Introduction", chapter_index=0)
    pc.fill(sec, p, p.manuscript.chapters[0], p.manuscript)
    assert not sec.findings and not sec.major_issues and not sec.minor_issues
    assert "### " + pc.LOOSE in sec.narrative and "Lede" not in sec.narrative
    assert sec.summary == ("The paper's form: 1 citation with no reference; 1 reference "
                           "not cited.")


def test_the_report_is_offered_as_form_for_a_paper_only(tmp_path):
    from src.ai import hook_report as hr
    p = _paper(tmp_path)
    assert hr.applies(p) and hr.for_paper(p) and not hr.for_article(p)
    for kind in ("novel", "journalism", "editorial_series", "podcast"):
        q = _paper(tmp_path / kind, kind)
        assert not hr.for_paper(q)
    assert not hr.applies(_paper(tmp_path / "n", "novel"))


def test_a_click_on_a_row_goes_to_its_place(tmp_path, monkeypatch):
    from src.ui import analysis_menu, paper_checks_ui, source_links_ui
    p = _paper(tmp_path)
    rows = pc.measures(p, None, p.manuscript)
    shown = []

    class Signal:
        def emit(self, *a):
            shown.append(a)

    class Issues:
        show_requested = Signal()

    class Grader:
        scorecard = type("S", (), {"issues": Issues()})()

    loose = next(r for r in rows if r.group == pc.LOOSE)
    analysis_menu.on_link(Grader(), loose.link)
    assert shown == [("c1", "(Brandt, 2019)", 0)]
    section = next(r for r in rows if r.group == pc.SECTIONS and r.text.startswith("Methods"))
    analysis_menu.on_link(Grader(), section.link)
    assert shown[-1] == ("c2", "We read the weekly records for", 0)
    window = object()
    monkeypatch.setattr(analysis_menu, "main_window_of", lambda _g: window)
    opened = []
    monkeypatch.setattr(source_links_ui, "open_source", lambda w, sid: opened.append((w, sid))
                        or True)
    uncited = next(r for r in rows if r.group == pc.UNCITED)
    analysis_menu.on_link(Grader(), uncited.link)
    assert opened == [(window, _ids(p)[1])]
    went = []
    monkeypatch.setattr(paper_checks_ui, "open_abstract", lambda w, s: went.append((w, s))
                        or True)
    abstract = next(r for r in rows if r.group == pc.ABSTRACT)
    analysis_menu.on_link(Grader(), abstract.link)
    assert went == [(window, MAIN)]


def test_reading_the_report_writes_nothing(tmp_path):
    p = _paper(tmp_path)
    p.save_project(p.project_path)
    folder = Path(p.project_path).parent
    before = {f.name: f.read_bytes() for f in folder.iterdir() if f.is_file()}
    pc.measures(p, None, p.manuscript)
    pc.not_cited(p)
    after = {f.name: f.read_bytes() for f in folder.iterdir() if f.is_file()}
    assert after == before


# ── "Not cited" in the References list ─────────────────────────────────

def test_not_cited_shows_for_the_uncited_reference_only(tmp_path):
    p = _paper(tmp_path)
    shaw, marr = _ids(p)
    uncited = pc.not_cited(p)
    assert uncited == {marr}
    assert pc.list_details("not used yet", marr, uncited) == "Not cited"
    assert pc.list_details("not used yet · off the record", marr, uncited) == \
        "Not cited · off the record"
    assert pc.list_details("1 place", shaw, uncited) == "1 place"
    q = _paper(tmp_path / "j", "journalism")
    assert pc.not_cited(q) == set()                    # every other kind: as before


# ── Claims too much ────────────────────────────────────────────────────

FLAGGED = {
    "proves": ["These results prove that tide governs sediment.",
               "The trial has proven beyond doubt that reading helps.",
               "This is now proven to work in every school."],
    "undoubtedly": ["Undoubtedly, the pack helps.", "The gap will without doubt widen.",
                    "It is unquestionably the best method."],
    "clearly": ["Figure 2 clearly shows the gap.", "Clearly, the north creek recovered first.",
                "Reading at home clearly matters to progress."],
    "obviously": ["Obviously, twelve stations cannot stand for the coast.",
                  "The effect is obviously larger in winter.",
                  "This is self-evidently true of every bridge."],
    "well_known": ["It is well known that marsh loss raises risk.",
                   "It is widely accepted that early reading predicts progress.",
                   "As is well known, salt corrodes steel."],
    "always_never": ["Rainfall always increases runoff.", "Salt never causes corrosion alone.",
                     "The pack invariably improves scores."],
    "stacked_hedge": ["This may possibly mean the walls are not needed.",
                      "A monthly reading could perhaps suggest a slower recovery.",
                      "It might potentially explain the gap."],
}
NOT_FLAGGED = {
    "proves": ["Recruitment proved difficult on spring tides.",
               "It has not been proven that the pack works.",
               "Access proved harder than planned."],
    "undoubtedly": ["The figures leave some doubt.", "We doubt the earlier count.",
                    "No doubt was raised by the assessors."],
    "clearly": ["Each station was clearly marked on the map.",
                "The height was stated clearly in the log.",
                "The appendix sets it out more clearly."],
    "obviously": ["The obvious answer is distance.", "It was not obvious at first.",
                  "The plates were plainly visible."],
    "well_known": ["The marsh is well studied.", "It is known to the council.",
                   "Little is known about the creek."],
    "always_never": ["The plates were never moved between readings.",
                     "Teachers were asked never to mention the pack.",
                     "Readings were always taken on Mondays."],
    "stacked_hedge": ["This may mean the walls are not needed.",
                      "Perhaps the drains run south.",
                      "It could explain the gap."],
}


@pytest.mark.parametrize("name", [p.name for p in oc.PATTERNS])
def test_each_pattern_flags_three_and_not_three(name):
    for s in FLAGGED[name]:
        assert [f.pattern for f in oc.find(s)] == [name], s
    for s in NOT_FLAGGED[name]:
        assert oc.find(s) == [], s


def test_nothing_inside_a_quotation_and_no_automatic_fix():
    s = ("The district's report said “the pack clearly helps every family” and 'proves its "
         "worth within a term'; a parent wrote \"it is undoubtedly useful\".")
    assert oc.find(s) == []
    from src.utils.style_checks import analyze_paragraph
    found = analyze_paragraph("Figure 2 clearly shows the gap.", {"overclaim"})
    assert [(i.kind, i.text, i.suggestions) for i in found] == [("overclaim", "clearly", [])]


def test_the_score_is_recomputed_and_nothing_flags_wrongly():
    got = oc.score()
    assert got["words"] > 2000
    assert got["drop"] == sorted(oc.DROPPED) == []
    for name, row in got["patterns"].items():
        assert row["wrong"] == [] and row["right"] >= 1, name
    assert got["missed"] == []


def test_it_starts_on_for_academic_writing_and_as_before_for_the_rest():
    from src.utils.ear_checks import EAR_KINDS  # noqa: F401
    before = {"novel": set(), "video_series": {"breath", "say_aloud", "lost_thread"},
              "podcast": {"breath", "say_aloud", "lost_thread"},
              "editorial_series": {"claim"}, "journalism": {"claim"},
              "academic": {"claim"}}
    for kind in pk.ORDER:
        want = before[kind] | ({"overclaim"} if kind == "academic" else set())
        assert set(pk.starts_on(kind, "style")) == want, kind
    from src.utils import style_checks as sc
    assert "overclaim" not in sc.DEFAULT_KINDS


def test_offered_for_a_true_story_and_never_for_a_novel(tmp_path):
    novel = _paper(tmp_path / "n", "novel")
    assert not oc.offered(novel) and oc.offered(_paper(tmp_path / "j", "journalism"))

    class Rules:
        project = novel
    assert "overclaim" not in oc.split(Rules(), {"overclaim", "passive"})


# ── A reviewer's objections ────────────────────────────────────────────

def test_a_reviewers_objections_for_four_forms_not_methods_or_results(tmp_path):
    p = _paper(tmp_path)
    ch = p.manuscript.chapters
    for key, want in (("introduction", True), ("discussion", True), ("conclusion", True),
                      ("essay", True), ("methods", False), ("results", False),
                      ("literature", False)):
        part_forms.set_form(p, "c2", key)
        assert ob.offered(p, ch[1]) is want, key
    assert ob.title(p) == "A reviewer's objections"
    q = _paper(tmp_path / "e", "editorial_series")
    part_forms.set_form(q, "c1", "essay")
    assert ob.title(q) == ob.TITLE == "A reader who disagrees"


def test_its_request_holds_the_one_changed_line(tmp_path):
    class Fake:
        context_tokens = 32000
        name = "fake"

    p = _paper(tmp_path)
    q = _paper(tmp_path / "e", "editorial_series")
    mine, theirs = ob.system(Fake(), p), ob.system(Fake(), q)
    assert ob.REVIEWER_LINE in mine and ob.READER_LINE not in mine
    assert ob.READER_LINE in theirs and ob.REVIEWER_LINE not in theirs
    a, b = mine.splitlines(), theirs.splitlines()
    differ = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    assert len(a) == len(b) and differ[0] == 0 and a[0] == ob.REVIEWER_LINE
    # beyond the first line, only the house rule that names the kind's words
    assert all("This project calls each part" in a[i] for i in differ[1:])
