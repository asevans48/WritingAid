"""Z.6: each form's measures (``src/utils/form_measures.py``) in the
Critique's Lede & Kicker report (``hook_report.add_form``).

Written first; run in Z.18 (phase Z: built first, tested after). Copies of
the projects saved before phase Z; invented text only; no model."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"

from src.data import part_forms as pf  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import StoryEvent, WriterProject  # noqa: E402
from src.utils import form_measures as fm  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _load(tmp_path, root, name):
    shutil.copytree(root / name, tmp_path / name)
    return WriterProject.load_project(str(next((tmp_path / name).glob("*.writerproj"))))


def _part(tmp_path, form, cards=()):
    p = _load(tmp_path, BEFORE_Z, "journalism")
    ch = p.find_chapter("c1")
    pf.set_form(p, "c1", form)
    ch.planning.outline = ""
    ch.planning.events = [StoryEvent(id=f"e{i}", text=t, description=d, order=i)
                          for i, (t, d) in enumerate(cards)]
    return p, ch


def _by(found):
    return {m.label: m for m in found}


NEWS = [   # (text, words in the first paragraph, paragraphs before the quote, named, first person)
    ("The council voted 6-3 on Monday to close the library.\n\n"
     "“We found out from a press release,” said Rosa Lindqvist.", 10, 1, True, 0),
    # No one beside it ("a spokesperson said" would be quote_finder's described speaker).
    (" ".join(["word"] * 45) + ".\n\nMore.\n\n“It is a sad day for us all.” Then the doors shut.",
     45, 2, False, 0),
    ("I went to the meeting on Monday.\n\nWe saw the vote. “My library is gone,” said Ana "
     "Shaw, and our town is poorer.", 7, 1, True, 3),
]


@pytest.mark.parametrize("text,lede,before,named,fp", NEWS)
def test_a_news_storys_measures(tmp_path, text, lede, before, named, fp):
    p, ch = _part(tmp_path, "news")
    got = _by(fm.measures(p, ch, text))
    assert got["Words in the first paragraph"].value == str(lede)
    assert bool(got["Words in the first paragraph"].note) == (lede > fm.LEDE_MOST)
    assert got["Paragraphs before the first quotation"].value == str(before)
    assert got["The first quotation says who said it"].value.startswith("yes" if named else "no")
    key = "“I”, “me”, “my”, “we”, “our” outside quotations"
    assert got[key].value == str(fp) and bool(got[key].note) == bool(fp)


@pytest.mark.parametrize("text,n", [
    ("“I think we should go,” she said.", 0),
    ("I said “we should go”, and my friend agreed.", 2),
    ("Our town; “our town”; OUR town.", 2),
])
def test_the_first_person_count_ignores_words_inside_quotations(text, n):
    assert fm.first_person(text) == n


@pytest.mark.parametrize("cards,empty", [
    ((("Beat 1: Lede", "What happened."), ("Beat 2: Nut graf", "")), 5),
    ((), 6),
    (tuple((f"Beat {i + 1}: {t}", "text") for i, (t, _w) in enumerate(pf.FORMS["news"].outline)),
     0),
])
def test_the_empty_cards_by_title(tmp_path, cards, empty):
    p, ch = _part(tmp_path, "news", cards)
    got = _by(fm.measures(p, ch, "Some words."))["Outline cards left empty"]
    assert (got.value == "none") == (empty == 0)
    if empty:
        assert len(got.value.split(", ")) == empty


@pytest.mark.parametrize("words,note", [(300, True), (600, False), (900, True)])
def test_the_length_against_the_forms(tmp_path, words, note):
    p, ch = _part(tmp_path, "news")
    got = _by(fm.measures(p, ch, " ".join(["word"] * words)))["Length"]
    assert f"{words:,} words" in got.value and "400 to 800" in got.value
    assert bool(got.note) == note


@pytest.mark.parametrize("form,position,other", [
    ("op_ed", "I argue the library should stay.", "They say it costs too much; it does not."),
    ("op_ed", "", ""),
    ("op_ed", "I argue the library should stay.", ""),
])
def test_an_argued_forms_position_and_other_side(tmp_path, form, position, other):
    cards = (("Beat 1: The hook", "x"), ("Beat 2: The position", position),
             ("Beat 6: The other side, and your answer", other))
    p, ch = _part(tmp_path, form, cards)
    got = _by(fm.measures(p, ch, "I think so. My view is plain."))
    assert got["The position card has text"].value == ("yes" if position else "no")
    assert got["The other side card has text"].value == ("yes" if other else "no")
    assert not any("first person" in m.note for m in got.values())


@pytest.mark.parametrize("text,subheads", [("Open.\n\n## Part one\n\nMore.", 1),
                                           ("Open.", 0), ("## A\n\nx\n\n## B\n\ny", 2)])
def test_a_features_subheads(tmp_path, text, subheads):
    p, ch = _part(tmp_path, "feature")
    assert _by(fm.measures(p, ch, text))["Subheads"].value == str(subheads)


def test_a_part_with_no_form_has_no_measures_and_the_report_is_as_before(tmp_path):
    from src.ai import hook_report as hrep
    from src.ai.chapter_analysis_agent import ReportSection
    p, ch = _part(tmp_path, None)
    assert fm.measures(p, ch, "Some words.") == [] and fm.lines(p, ch, "x") == []
    section = ReportSection(report_type=hrep.KIND, chapter_title="Cold Case", chapter_index=0)
    section.narrative = "Before."
    hrep.add_form(section, p, ch, "Some words.")
    assert section.narrative == "Before."


@pytest.mark.parametrize("kind", ["novel", "video_series", "podcast"])
def test_other_kinds_never_see_the_rows(tmp_path, kind):
    p, ch = _part(tmp_path, "news")
    pk.set_kind(p, kind)
    assert fm.measures(p, ch, "I said so.") == []


def test_the_rows_are_sentences_never_flags(tmp_path):
    from src.ai import hook_report as hrep
    from src.ai.chapter_analysis_agent import ReportSection
    p, ch = _part(tmp_path, "news")
    section = ReportSection(report_type=hrep.KIND, chapter_title="Cold Case", chapter_index=0)
    section.narrative = "### The lede\n- x"
    before = (list(section.findings), list(section.minor_issues), dict(section.metrics or {}))
    hrep.add_form(section, p, ch, " ".join(["word"] * 50) + "\n\nI said “yes”.")
    assert "### The form: News story" in section.narrative
    assert section.narrative.index("### The lede") < section.narrative.index("### The form")
    assert (section.findings, section.minor_issues, dict(section.metrics or {})) == before


def test_the_critique_reports_are_told_the_parts_form(tmp_path):
    """Z.3 (b), taken 20 Dec: the critique reports' shared context names the
    part, so an op-ed's critique hears it is an op-ed; with no form the
    context is as before."""
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator, ReportType
    p, ch = _part(tmp_path, None)
    def context():
        analyzer = CritiqueOrchestrator(project=p)._build_analyzer(ReportType.PACING, ch.title)
        return analyzer._format_context_block("", "", None, ch.title, 0)
    before = context()
    pf.set_form(p, ch.id, "op_ed")
    told = pf.says(p, ch)
    assert told and told not in before
    after = context()
    assert after.count(told) == 1
    pf.set_form(p, ch.id, None)
    assert context() == before
