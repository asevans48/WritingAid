"""N.14 Prose Profile rebuilt as its mock, with its missing features.

The new fields (point of view, comparable authors, do-not-write rules)
are written only when used; the figures are counts and measures; the
radar and meters come from the chapter snapshot with no model."""

import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent

from src.data import prose_extras as px
from src.models.project import Manuscript, ProseProfile, WriterProject


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


# ── Stored format ───────────────────────────────────────────────────────

def test_an_unused_profile_saves_exactly_as_before():
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.prose_profile = ProseProfile(tone="dark", genre="noir")
    before = p.model_dump_json()
    pp = p.prose_profile
    px.set_(pp, "point_of_view", "close third")
    px.set_rules(pp, ["suddenly"])
    assert "point_of_view" in p.model_dump_json()
    px.set_(pp, "point_of_view", "")
    px.set_rules(pp, [])
    assert p.model_dump_json() == before


def test_a_profile_with_the_new_fields_round_trips_and_an_older_reader_keeps_them():
    data = {"tone": "dark", "point_of_view": "first person",
            "comparable_authors": "Chandler", "avoid": ["very", "very", " ", "suddenly"]}
    pp = ProseProfile.model_validate(data)
    assert px.get(pp, "point_of_view") == "first person"
    assert px.rules(pp) == ["very", "very", "suddenly"]          # as stored
    px.set_rules(pp, px.rules(pp))
    assert px.rules(pp) == ["very", "suddenly"]                  # no duplicates once set
    again = ProseProfile.model_validate(json.loads(pp.model_dump_json()))
    assert px.get(again, "comparable_authors") == "Chandler"


def test_lines_notes_and_the_plain_scan():
    pp = ProseProfile(notes="Keep it lean.")
    px.set_(pp, "point_of_view", "close third")
    px.set_rules(pp, ["suddenly", "no weather openings at the start of a chapter please"])
    assert px.lines(pp) == [("Point of view", "close third"),
                            ("Do not write", "suddenly; no weather openings at the start of "
                                             "a chapter please")]
    assert px.notes_with(pp).startswith("Keep it lean.\nPoint of view: close third")
    assert px.broken(pp, "Suddenly, suddenly. Unsuddenly.") == [("suddenly", 2)]


def test_every_prompt_builder_that_takes_the_profile_takes_the_new_fields():
    for f in ("src/ai/analysis_prompts.py", "src/ui/rephrase_dialog.py",
              "src/ai/long_form_writer_agent.py", "src/ui/main_window.py"):
        assert "prose_extras" in (ROOT / f).read_text(encoding="utf-8"), f


# ── The screen ──────────────────────────────────────────────────────────

def test_the_new_fields_load_and_save_through_the_screen(app):
    from src.ui.prose_profile_widget import ProseProfileWidget
    w = ProseProfileWidget()
    pp = ProseProfile(tone="dark")
    px.set_(pp, "comparable_authors", "Shirley Jackson")
    px.set_rules(pp, ["suddenly"])
    w.load_data(pp)
    assert w.authors_edit.text() == "Shirley Jackson" and w.rules_box.rules == ["suddenly"]
    w.pov_edit.setText("first person")
    out = w.get_data()
    assert px.get(out, "point_of_view") == "first person" and px.rules(out) == ["suddenly"]
    plain = ProseProfileWidget()
    plain.load_data(ProseProfile(tone="x"))
    assert plain.get_data().model_dump() == ProseProfile(tone="x").model_dump()


def test_a_chip_adds_its_word_once_and_a_removed_rule_can_be_put_back(app):
    from src.ui.prose_profile_widget import ProseProfileWidget
    from src.ui.prose_profile_page import ChipRow
    w = ProseProfileWidget()
    chips = [c for c in w.findChildren(ChipRow) if c.edit is w.tone_edit][0]
    w.tone_edit.setText("dark")
    chips._add("add:0")
    chips._add("add:0")
    assert w.tone_edit.text() == "dark, foreboding"
    box = w.rules_box
    box.field.setText("suddenly"); box._add()
    box.field.setText("Suddenly"); box._add()                    # not twice
    assert box.rules == ["suddenly"]
    box._remove("del:0")
    assert box.rules == [] and box.undo_link.isVisibleTo(box)
    box._undo()
    assert box.rules == ["suddenly"]


def test_the_radar_reads_each_kind_of_target():
    from types import SimpleNamespace as R
    from src.ui import prose_radar
    rows = [R(label="Sentence length", value="12.4 words", target="10–18 words",
              verdict="on target"),
            R(label="Variety", value="40 of 100", target="50 or more", verdict="below"),
            R(label="Adverbs", value="9 per 1,000 words", target="6 or less", verdict="above"),
            R(label="Length", value="1,204 words", target="", verdict="")]
    ms = prose_radar.measures(R(rows=rows))
    assert [m.label for m in ms] == ["Sentence length", "Variety", "Adverbs"]
    a, b, c = ms
    assert 0.38 <= a.reach() <= 0.82 and b.reach() < 0.6 and c.reach() > 0.6   # inside the band


def test_the_figures_and_this_chapter_follow_the_snapshot(app):
    from types import SimpleNamespace as R
    from src.ui.prose_profile_widget import ProseProfileWidget
    from src.ui import prose_profile_page
    w = ProseProfileWidget()
    w.genre_edit.setText("gothic")
    snap = R(words=1204, chapter_title="The Pier", rows=[
        R(label="Sentence length", value="12 words", target="10–18 words", verdict="on target"),
        R(label="Dialogue", value="20%", target="25–40%", verdict="below"),
        R(label="Adverbs", value="3 per 1,000 words", target="6 or less", verdict="on target")])
    snap.headline = lambda: "2 of 3 on target"
    prose_profile_page.on_snapshot(w, snap, "Suddenly she ran.")
    page = w.page
    assert page.t_target.figure.text() == "gothic"
    assert page.t_measured.figure.text() == "1,204 words"
    assert page.t_ontarget.figure.text() == "2 of 3"
    assert len(page.radar.items) == 3 and len(page.meters.items) == 3
    w.rules_box.set_rules(["suddenly"])
    prose_profile_page.on_snapshot(w, snap, "Suddenly she ran.")
    assert "suddenly" in page.notes.text().lower()
    prose_profile_page.on_snapshot(w, None)
    assert page.t_measured.figure.text() == "No chapter open"
