"""Z.5: an article drafted from its reporting: the one sentence the drafter is
told, and **Not in your reporting** on every draft (``reporting_check``,
``reporting_view``, the engine, the beat-by-beat chat and the beat window).

Written first; run in Z.18 (phase Z: built first, tested after). The part is
one of ``benchmark/nonfiction/reporting.json``'s invented pieces put in a copy
of the Journalism project saved before phase Z (``measure_reporting_drafts.
build``); fake models; no real model."""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import measure_reporting_drafts as mrd  # noqa: E402
from src.ai import prompt_mends as pm  # noqa: E402
from src.ai import reporting_check as rc  # noqa: E402
from src.data import part_forms as pf  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.utils import not_in_reporting as nir  # noqa: E402

PIECES = json.loads(mrd.BENCH.read_text(encoding="utf-8"))["pieces"]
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
    yield
    pm.OFF, pm.OLD_WAY = off, old
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _part(tmp_path, k=0):
    p, ch, cards, _taken = mrd.build(PIECES[k], k, tmp_path)
    return p, ch, cards


class Adds:
    """A drafter that writes each beat from its line and adds a figure, a
    name and a quotation of its own, and changes the card's quotation."""

    def __init__(self, extra=True):
        self.extra = extra
        self.prompts, self.systems = [], []
        self.model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        self.systems.append(system_prompt)
        if not self.extra:
            return "Harlow Bay council voted 6-3 on Monday to close the Elm Street library."
        return ("Harlow Bay council voted 6-3 on Monday to close the Elm Street library. "
                "Some 47,500 people signed a petition, said Dana Frost. "
                "“We found out from a newspaper,” said Rosa Lindqvist. "
                "“This is a sad day for readers,” said Frost.")


# ── The check on every draft ──────────────────────────────────────────

def test_a_draft_that_adds_and_changes_is_listed_each_with_its_kind(tmp_path):
    from src.ai import beat_draft as bd
    p, ch, _cards = _part(tmp_path)
    run = bd.Run(p, ch, Adds(), tier="mid", beats=bd.plan_beats(ch, 600))
    run.write(0)
    rows = run.not_in_reporting(0)
    got = {(m.item.kind, m.item.words, m.how) for m in rows}
    assert ("figure", "47,500 people", "new") in got or any(
        k == "figure" and "47,500" in w for k, w, _h in got)
    assert any(k == "name" and "Dana Frost" in w for k, w, _h in got)
    assert any(k == "quote" and "sad day" in w and h == "new" for k, w, h in got)
    changed = [m for m in rows if m.item.kind == "quote" and m.how == "changed"]
    assert changed and "press release" in changed[0].theirs        # the card's words beside it
    text = rc.section(rows)
    assert text.startswith(rc.HEADING) and rc.NOT_TRUE in text
    assert "Your cards: “" in text


def test_the_section_comes_before_the_links_that_take_the_draft():
    from src.ai import draft_engine as de
    miss = nir.missing("They spent $5 million.", "They spent money.")
    rep = de.Report(beats=1, not_in_reporting=miss,
                    done=[de.Done(0, "Lede", "They spent $5 million.", "app")])
    words = rep.words()
    assert rc.HEADING in words
    assert words.index(rc.HEADING) < words.index("This is a draft for you to revise.")
    rep.not_in_reporting = []
    assert rc.HEADING not in rep.words()                           # drawn only with a row


def test_the_beat_window_shows_the_rows_above_accept_and_none_when_clean(app, tmp_path):
    from src.ai import beat_choice as bc
    from src.ai import draft_engine as de
    from src.ui.beat_window import BeatWindow
    report = "Harlow Bay council voted 6-3 on Monday."
    w = BeatWindow()
    w.resize(1000, 640)
    w.show_beat(0, 5, "Lede", [de.Version("Harlow Bay council voted 6-3 on Monday.", [])],
                measure=lambda t: bc.Bar(words=len(t.split())),
                reporting=lambda t: rc.found(t, report))
    assert w.reporting_box.isHidden() and w.reporting_box.count == 0
    w.editor.setPlainText("Harlow Bay council voted 7-2 on Monday, said Dana Frost.")
    w.recount()
    assert not w.reporting_box.isHidden() and w.reporting_box.count == 2
    lay = w.layout()
    at_box = lay.indexOf(w.reporting_box)
    at_accept = next(i for i in range(lay.count()) if lay.itemAt(i).widget() is not None
                     and lay.itemAt(i).widget().isAncestorOf(w.accept_btn))
    assert 0 <= at_box < at_accept
    w.close()


def test_a_window_given_no_check_shows_no_section(app):
    from src.ai import beat_choice as bc
    from src.ai import draft_engine as de
    from src.ui.beat_window import BeatWindow
    w = BeatWindow()
    w.show_beat(0, 1, "x", [de.Version("They spent $5 million.", [])],
                measure=lambda t: bc.Bar(words=len(t.split())))
    assert w.reporting_box.isHidden()
    w.close()


@pytest.mark.parametrize("off", [True, False])
def test_the_check_runs_with_the_sentence_on_and_off(tmp_path, off):
    from src.ai import beat_draft as bd
    if off:
        pm.OFF.add("reporting")
    p, ch, _cards = _part(tmp_path)
    run = bd.Run(p, ch, Adds(), tier="mid", beats=bd.plan_beats(ch, 600))
    run.write(0)
    assert run.not_in_reporting(0)


def test_a_part_with_no_form_and_a_novel_are_not_checked(tmp_path):
    p, ch, _cards = _part(tmp_path)
    assert rc.applies(p, ch)
    pf.set_form(p, ch.id, None)
    assert not rc.applies(p, ch) and rc.source(p, ch) is None
    assert rc.found("They spent $5 million.", None) == []
    pk.set_kind(p, "novel")
    pf.set_form(p, ch.id, "news")
    assert not rc.applies(p, ch)


def test_the_reporting_is_the_cards_before_the_draft_not_the_draft(tmp_path):
    from src.ai import beat_draft as bd
    p, ch, _cards = _part(tmp_path)
    run = bd.Run(p, ch, Adds(), tier="mid", beats=bd.plan_beats(ch, 600))
    run.write(0)
    ch.content = run.texts[0]                         # landed in the part, as the chat does
    run.write(1) if len(run.beats) > 1 else None
    assert any("Dana Frost" in m.item.words for m in run.not_in_reporting())


def test_a_card_held_only_as_an_event_is_reporting(tmp_path):
    p, ch, _cards = _part(tmp_path)
    ch.planning.outline = ""
    assert "$1.2 million" in nir.reporting(p, ch) or "(not known yet)" in nir.reporting(p, ch)
    assert ch.planning.events[1].description in nir.reporting(p, ch)


# ── The sentence ──────────────────────────────────────────────────────

def _beat(p, ch, tier="mid"):
    from src.ai import draft_prompts
    return draft_prompts.system("draft.beat", tier, p, task="long_form", chapter=ch)


@pytest.mark.parametrize("tier", ["small", "mid", "large"])
def test_a_part_with_a_form_gains_the_sentence_once_after_the_forms_line(tmp_path, tier):
    p, ch, _cards = _part(tmp_path)
    text = _beat(p, ch, tier)
    assert text.count(rc.SENTENCE) == 1
    line = pm.say(p, pf.FORMS["news"].form_line)
    assert text.index(line) < text.index(rc.SENTENCE)
    assert len(rc.SENTENCE.split()) <= 30
    pm.OFF.add("reporting")
    assert rc.SENTENCE not in _beat(p, ch, tier)


def test_a_novel_and_an_article_with_no_form_are_byte_for_byte_as_before(tmp_path):
    import drafting_project as dp
    novel = dp.build(tmp_path / "novel")
    nch = novel.manuscript.chapters[6]
    p, ch, _cards = _part(tmp_path / "j")
    pf.set_form(p, ch.id, None)
    on = (_beat(novel, nch), _beat(p, ch))
    pm.OFF.add("reporting")
    assert (_beat(novel, nch), _beat(p, ch)) == on
    assert rc.SENTENCE not in on[0] and rc.SENTENCE not in on[1]


def test_the_engine_sends_the_beat_its_form_and_the_sentence_on_the_server_only(tmp_path):
    """Z.5's setting (``BEAT_OFF``), as the writer set it on 21 Dec (Z.5 (a)
    to (c)): on the server the beat's prompt holds the form's line with the
    sentence after it; on this computer neither (the family's line as before
    Z.3); the check runs in both places. (Before 21 Dec this test proved
    both places off.)"""
    from src.ai import beat_draft as bd
    p, ch, _cards = _part(tmp_path)
    line = pm.say(p, pf.FORMS["news"].form_line)
    assert pm.BEAT_OFF.get("server") == set()
    assert pm.BEAT_OFF.get("local") == {"form", "reporting", "references"}   # Z.15 added its own
    server = Adds()
    run = bd.Run(p, ch, server, tier="mid", local=False, beats=bd.plan_beats(ch, 600))
    run.write(0)
    assert any(rc.SENTENCE in s and line in s for s in server.systems)
    assert all(s.count(rc.SENTENCE) <= 1 for s in server.systems)
    assert run.engine().reporting is not None
    local = Adds()
    run = bd.Run(p, ch, local, tier="mid", local=True, beats=bd.plan_beats(ch, 600))
    run.write(0)
    assert local.systems and not any(rc.SENTENCE in s or line in s for s in local.systems)
    assert run.engine().reporting is not None


def test_the_forms_line_never_goes_to_the_beat_without_the_sentence(tmp_path):
    """The writer, 21 Dec (Z.5 (c)): the form's line alone gave more made-up
    things on every model, so where the sentence is off the beat is told
    the family's line, as before Z.3."""
    p, ch, _cards = _part(tmp_path)
    line = pm.say(p, pf.FORMS["news"].form_line)
    on = pm.beat_system("You draft fiction for a writer.\nRest.", p, ch, where="server")
    assert line in on and rc.SENTENCE in on
    pm.OFF.add("reporting")
    off = pm.beat_system("You draft fiction for a writer.\nRest.", p, ch, where="server")
    assert line not in off and rc.SENTENCE not in off
    assert off == pm.beat_system("You draft fiction for a writer.\nRest.", p, None,
                                 where="server")


def test_nothing_is_added_to_the_fits_baseline():
    assert json.loads(BASELINE.read_text(encoding="utf-8")) == {}


# ── TK ────────────────────────────────────────────────────────────────

def test_a_tk_in_a_taken_draft_is_underlined_as_to_come():
    from src.utils import claim_checks as cc
    found = cc.find("The council voted TK to close the library.")
    assert found and cc.TO_COME in found[0].what
    assert "to come" in found[0].message
    assert not nir.items("The council voted TK to close it.")       # TK is never listed


# ── Private stays private ─────────────────────────────────────────────

def test_nothing_private_reaches_a_drafting_prompt(tmp_path):
    from src.ai import beat_draft as bd
    from src.data import sources_store as store
    p, ch, _cards = _part(tmp_path)
    planted = {"reach": "call 555-0199 after nine", "notes": "met her at the Anchor bar"}
    store.add(p, "Imogen Vale", "person", about="Councillor", on_record=False, **planted)
    store.add(p, "Rosa Lindqvist", "person", about="Library manager", on_record=True,
              reach="rosa.l@example.org", notes="nervous about her job")
    llm = Adds()
    run = bd.Run(p, ch, llm, tier="mid", beats=bd.plan_beats(ch, 600))
    run.write(0)
    sent = "\n".join(llm.prompts + llm.systems)
    for word in ("555-0199", "Anchor bar", "Imogen Vale", "rosa.l@example.org",
                 "nervous about her job"):
        assert word not in sent


# ── The measuring script ──────────────────────────────────────────────

def test_the_script_writes_a_table_with_every_column(tmp_path, monkeypatch):
    from tests.test_server_as_connection import Box
    box = Box(reply="[[beat 1]]\nHarlow Bay council voted 6-3 on Monday. TK.")
    try:
        monkeypatch.setattr(mrd, "pytest_running", lambda: False)
        for name in ("HOME", "HF_HOME", "HF_HUB_OFFLINE"):     # the script moves HOME
            monkeypatch.setenv(name, os.environ.get(name, ""))
        out = tmp_path / "run.json"
        assert mrd.main(["--server", box.url + "/v1", "--box", "fast", "--only", "1",
                         "--rounds", "1", "--out", str(out)]) == 0
        got = json.loads(out.read_text(encoding="utf-8"))
        assert {r["variant"] for r in got["rows"]} == {"today", "form", "new"}
        for r in got["rows"]:
            assert all(c in r for c in mrd.COLUMNS)
        assert got["judged"]["new"]["tk"]["mean"] >= 1
        assert box.requests                                        # one request a draft
    finally:
        box.close()


def test_the_script_refuses_while_pytest_runs():
    assert mrd.pytest_running()                     # this test is itself run by pytest
    assert mrd.main(["--fake", "--only", "1", "--rounds", "1"]) == 3


# ── Sizes ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("width", [420, 1024])
def test_the_section_wraps_inside_a_narrow_window(app, width):
    from src.ui.reporting_view import ReportingBox
    miss = nir.missing("Officials said 47 people came and Dana Frost spoke on 3 May 2025, "
                       "saying “it was the longest night of the whole winter”.", "Nothing.")
    box = ReportingBox()
    box.show_rows(miss)
    box.ensurePolished()
    assert box.label.wordWrap()
    assert box.label.minimumSizeHint().width() <= width
    assert box.label.heightForWidth(width) > 0
