"""Z.15: a paper's section drafted from its notes and references: the one
sentence the drafter is told, **Not in your references** and **Not in your
notes** on every draft (``references_check``, ``reporting_check``,
``reporting_view``, the engine), Add a reference ▸ on a card
(``card_references``), a taken draft's marks linked (``section_drafts_ui``),
"[citation needed]" underlined, and the measuring script.

Written first; run in the test round (phase Z: built first, tested after).
The section is one of ``benchmark/academic/sections.json``'s invented pieces
put in a copy of the Journalism project saved before phase Z
(``measure_section_drafts.build``); fake models; no real model."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import measure_section_drafts as msd  # noqa: E402
from src.ai import prompt_mends as pm  # noqa: E402
from src.ai import references_check as rf  # noqa: E402
from src.ai import reporting_check as rc  # noqa: E402
from src.data import citations  # noqa: E402
from src.data import part_forms as pf  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402

PIECES = json.loads(msd.BENCH.read_text(encoding="utf-8"))["pieces"]
BASELINE = ROOT / "docs" / "publishing" / "fits_baseline.json"


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    off, old = set(pm.OFF), pm.OLD_WAY
    beat_off = {k: set(v) for k, v in pm.BEAT_OFF.items()}
    yield
    pm.OFF, pm.OLD_WAY, pm.BEAT_OFF = off, old, beat_off
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _part(tmp_path, k=0):
    p, ch, cards, ids = msd.build(PIECES[k], k, tmp_path)
    return p, ch, cards, ids


def _mark(p, sid):
    refs = citations.references(p)
    return citations.mark_for(next(r for r in refs if r["id"] == sid), refs)


class Says:
    """A drafter that answers with the given text, every time."""

    def __init__(self, reply):
        self.reply = reply
        self.prompts, self.systems = [], []
        self.model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        self.systems.append(system_prompt)
        return self.reply


# ── The check ─────────────────────────────────────────────────────────

def test_a_citation_not_in_the_cards_is_listed(tmp_path):
    p, ch, _cards, ids = _part(tmp_path)
    good, stray = _mark(p, ids["shaw"]), _mark(p, ids["distractor"])
    draft = (f"Levels fell in three of five summers {good}. Groundwater fell too {stray}. "
             "Most towns agree (Nobody, 2011).")
    cards = rf.source(p, ch)
    rows = rf.found(draft, cards)
    assert [r.item.words for r in rows] == [stray, "(Nobody, 2011)"]
    assert rows[0].note and not rows[1].note            # in the list, not in the cards; none
    said = rc.section(rows)
    assert said.startswith(rf.HEADING + ":") and good not in said


def test_numbered_and_year_only_citations_are_read_as_citations(tmp_path):
    p, ch, _cards, ids = _part(tmp_path)
    cards = rf.source(p, ch)
    draft = "As shown [3], and Pell (2019) disagreed; later (2031) it changed."
    words = [r.item.words for r in rf.found(draft, cards)]
    assert words == ["[3]", "Pell (2019)", "(2031)"]
    assert not rf.found("Shaw (2025) measured it [citation needed].", cards)


def test_a_paper_has_two_sections_and_an_article_one_as_before(tmp_path):
    from src.utils import not_in_reporting as nir
    p, ch, _cards, _ids = _part(tmp_path)
    cited = rf.found("It is known (Nobody, 2011).", rf.source(p, ch))
    notes = rf.as_notes(nir.missing("47 towns said so.", "Nothing."))
    said = rc.section(cited + notes)
    assert said.index(rf.HEADING) < said.index(rf.NOTES_HEADING)
    plain = nir.missing("47 towns said so.", "Nothing.")
    assert rc.section(plain).startswith(rc.HEADING + ":")      # Journalism: as before
    assert rf.HEADING not in rc.section(plain)


def test_the_engine_lists_both_on_every_draft(tmp_path):
    from src.ai import beat_draft as bd
    p, ch, _cards, ids = _part(tmp_path)
    run = bd.Run(p, ch, Says(f"Councils act late {_mark(p, ids['okafor'])}. "
                             "Some 47 towns agree (Nobody, 2011)."),
                 tier="mid", beats=bd.plan_beats(ch, 600))
    run.write(0)
    rows = run.not_in_reporting(0)
    assert any(isinstance(r, rf.Cited) for r in rows)
    assert any(isinstance(r, rf.Noted) and r.item.words == "47" for r in rows)
    assert not any(r.item.words in ("Nobody", "2011") for r in rows
                   if isinstance(r, rf.Noted))                  # a citation is listed once


def test_the_beat_window_shows_both_above_accept(app, tmp_path):
    from src.ai import beat_choice as bc
    from src.ai import draft_engine as de
    from src.ui.beat_window import BeatWindow
    p, ch, _cards, _ids = _part(tmp_path)
    eng = de.Engine.__new__(de.Engine)
    eng.reporting = rc.source(p, ch)
    eng.cited = rf.source(p, ch)
    w = BeatWindow()
    w.resize(1000, 640)
    w.show_beat(0, 4, "What is known", [de.Version("Small reservoirs fell.", [])],
                measure=lambda t: bc.Bar(words=len(t.split())), reporting=eng.not_in_reporting)
    assert w.reporting_box.isHidden()
    w.editor.setPlainText("Small reservoirs fell in 97 towns (Nobody, 2011).")
    w.recount()
    assert not w.reporting_box.isHidden()
    shown = w.reporting_box.label.text()
    assert rf.HEADING in shown and rf.NOTES_HEADING in shown
    w.close()


# ── The wording ───────────────────────────────────────────────────────

def test_a_section_gains_the_sentence_once_after_the_forms_line(tmp_path):
    """On for the server, off on this computer, as measured (Z.15's Outcome)."""
    p, ch, _cards, _ids = _part(tmp_path)
    text = pm.beat_system("You draft fiction for a writer.\nRest.", p, ch, where="server")
    assert text.count(rf.SENTENCE) == 1
    assert text.index(rf.SENTENCE) < text.index("Rest.")
    assert rf.SENTENCE not in pm.beat_system("You draft fiction for a writer.\nRest.", p, ch,
                                             where="local")
    assert pm.BEAT_OFF["local"] >= {"references"} and "references" not in pm.BEAT_OFF["server"]
    assert len(rf.SENTENCE.split()) <= 35
    pm.OFF.add("references")
    assert rf.SENTENCE not in pm.beat_system("You draft fiction for a writer.\nRest.", p, ch,
                                             where="server")


def test_every_other_kind_and_a_section_with_no_form_are_byte_for_byte(tmp_path):
    import drafting_project as dp
    import measure_reporting_drafts as mrd
    novel = dp.build(tmp_path / "novel")
    nch = novel.manuscript.chapters[6]
    pieces = json.loads(mrd.BENCH.read_text(encoding="utf-8"))["pieces"]
    j, jch, _c, _t = mrd.build(pieces[0], 0, tmp_path / "j")
    p, ch, _cards, _ids = _part(tmp_path / "a")
    pf.set_form(p, ch.id, None)
    base = "You draft fiction for a writer.\nRest."
    cases = [(novel, nch), (j, jch), (p, ch)]
    on = [pm.beat_system(base, x, c, where=w) for x, c in cases for w in ("server", "local")]
    pm.OFF.add("references")
    off = [pm.beat_system(base, x, c, where=w) for x, c in cases for w in ("server", "local")]
    assert on == off and not any(rf.SENTENCE in t for t in on)


def test_nothing_is_added_to_the_fits_baseline():
    assert json.loads(BASELINE.read_text(encoding="utf-8")) == {}


# ── [citation needed] ─────────────────────────────────────────────────

def test_citation_needed_is_underlined_as_tk_is():
    from src.utils import claim_checks as cc
    from src.utils import not_in_reporting as nir
    found = cc.find("Most towns face the same problem [citation needed].")
    assert found and cc.NEEDED in found[0].what
    assert found[0].message.startswith("Citation needed")
    assert not nir.items("Most towns face it [citation needed].")


# ── Taking a draft ────────────────────────────────────────────────────

def test_a_taken_draft_links_the_matching_mark_and_adds_no_source(tmp_path):
    from src.data import source_links as sl
    from src.data import sources_store as store
    p, ch, _cards, ids = _part(tmp_path)
    good, stray = _mark(p, ids["shaw"]), _mark(p, ids["distractor"])
    text = f"Levels fell {good}. Groundwater fell {stray}. Others agree (Nobody, 2011)."
    sources = Path(store.path_for(p)).read_bytes()
    before = len(store.sources(p))
    ch.content = text
    had = [a.id for a in sl.links_in(ch)]             # the sample's own link, from before
    got = rf.link_taken(p, ch, text)
    assert got == {"linked": 1, "plain": 2}
    links = [a for a in sl.links_in(ch) if a.id not in had]
    assert [(a.content, a.referenced_id) for a in links] == [(good, ids["shaw"])]
    assert Path(store.path_for(p)).read_bytes() == sources and len(store.sources(p)) == before


def test_a_taken_draft_in_the_editor_links_through_the_page(app, tmp_path):
    from PyQt6.QtWidgets import QTextEdit, QWidget
    from src.data import source_links as sl
    from src.ui import section_drafts_ui as sdu
    p, ch, _cards, ids = _part(tmp_path)
    good = _mark(p, ids["okafor"])
    text = f"Councils act late {good}."

    class CE(QWidget):                          # the chapter editor is a widget
        def __init__(self):
            super().__init__()
            self.editor = QTextEdit()
            self.chapter = ch
            self.project = p

    ce = CE()
    ce.editor.setPlainText("Before.\n\n" + text)
    had = [a.id for a in sl.links_in(ch)]             # the sample's own link, from before
    got = sdu.link_taken(ce, p, ch, text)
    assert got["linked"] == 1
    assert [a.referenced_id for a in sl.links_in(ch) if a.id not in had] == [ids["okafor"]]
    ce.editor.close()


# ── Add a reference ▸ ─────────────────────────────────────────────────

def test_add_a_reference_puts_the_mark_and_the_title_and_nothing_private(app, tmp_path):
    from PyQt6.QtWidgets import QMenu, QTextEdit
    from src.data import references as refs
    from src.ui import card_references as cr
    from src.ui import card_sources
    p, ch, _cards, ids = _part(tmp_path)
    refs.set_details(p, ids["shaw"], extra={"note": "PRIVATE-EXTRA", "file": "/x/shaw.pdf"})
    from src.data import sources_store as store
    store.update(p, ids["shaw"], notes="PRIVATE-NOTE", reach="shaw@x.test")
    body = QTextEdit()
    menu = QMenu()
    card_sources.add_entry(menu, p, body)
    sub = next(a.menu() for a in menu.actions() if a.menu() is not None)
    assert sub.title() == cr.ENTRY
    shaw = next(a for a in sub.actions() if a.text().startswith("Shaw, 2025"))
    shaw.trigger()
    typed = body.toPlainText()
    assert typed == f"{_mark(p, ids['shaw'])}: Reservoir levels after the 2024 drought"
    for secret in ("PRIVATE-EXTRA", "shaw.pdf", "PRIVATE-NOTE", "shaw@x.test"):
        assert secret not in typed
    body.close()


def test_a_journalism_card_still_offers_add_from_a_source(app, tmp_path):
    import measure_reporting_drafts as mrd
    from PyQt6.QtWidgets import QMenu, QTextEdit
    from src.data import sources_store as store
    from src.ui import card_sources
    pieces = json.loads(mrd.BENCH.read_text(encoding="utf-8"))["pieces"]
    j, _ch, _c, _t = mrd.build(pieces[0], 0, tmp_path)
    store.add(j, "Ana Shaw", "person", about="council member")
    menu = QMenu()
    card_sources.add_entry(menu, j, QTextEdit())
    titles = [a.menu().title() for a in menu.actions() if a.menu() is not None]
    assert titles == [card_sources.ENTRY]


# ── Once ──────────────────────────────────────────────────────────────

def test_the_once_only_line_is_said_once_and_writes_nothing_to_a_project(tmp_path):
    from src.ui import section_drafts_ui as sdu
    p, ch, _cards, _ids = _part(tmp_path)
    sdu._settings().remove(sdu.ONCE_KEY)
    files = {f.name: f.read_bytes() for f in tmp_path.rglob("*") if f.is_file()}
    assert sdu.first_line(p, ch) == sdu.ONCE_LINE
    assert sdu.first_line(p, ch) == ""
    assert {f.name: f.read_bytes() for f in tmp_path.rglob("*") if f.is_file()} == files
    pk.set_kind(p, "journalism")
    sdu._settings().remove(sdu.ONCE_KEY)
    assert sdu.first_line(p, ch) == ""                   # another kind: never


# ── The measuring script ──────────────────────────────────────────────

def test_the_script_writes_a_table_with_every_column(tmp_path, monkeypatch):
    from tests.test_server_as_connection import Box
    box = Box(reply="[[beat 1]]\nSmall reservoirs fell (Nobody, 2011) [citation needed].")
    try:
        monkeypatch.setattr(msd, "pytest_running", lambda: False)
        for name in ("HOME", "HF_HOME", "HF_HUB_OFFLINE"):     # the script moves HOME
            monkeypatch.setenv(name, os.environ.get(name, ""))
        out = tmp_path / "run.json"
        assert msd.main(["--server", box.url + "/v1", "--box", "fast", "--only", "1",
                         "--rounds", "1", "--out", str(out)]) == 0
        got = json.loads(out.read_text(encoding="utf-8"))
        assert {r["variant"] for r in got["rows"]} == {"old", "new"}
        for r in got["rows"]:
            assert all(c in r for c in msd.COLUMNS)
        assert got["judged"]["new"]["invented"]["mean"] >= 1
        assert [r["told"] for r in got["rows"]] == [0, 1]
        assert box.requests
    finally:
        box.close()


def test_the_script_refuses_while_pytest_runs():
    assert msd.pytest_running()
    assert msd.main(["--fake", "--only", "1", "--rounds", "1"]) == 3


# ── Sizes ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("width", [420, 1024])
def test_both_sections_wrap_inside_a_narrow_window(app, width):
    from src.ui.reporting_view import ReportingBox
    from src.utils import not_in_reporting as nir
    rows = [rf.Cited(nir.Item(rf.CITATION, "(Someone Withaverylongname et al., 2011, pp. 3–5)",
                              0, 10), note="in your list, not in these cards")]
    rows += rf.as_notes(nir.missing("Officials said 47 people came on 3 May 2025.", "None."))
    box = ReportingBox()
    box.show_rows(rows)
    box.ensurePolished()
    assert box.label.wordWrap()
    assert box.label.minimumSizeHint().width() <= width
    assert box.label.heightForWidth(width) > 0
