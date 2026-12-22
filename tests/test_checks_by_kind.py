"""F.2: each kind starts with the checks that fit it; the writer stays in charge."""

import json
import os
import shutil
from datetime import datetime

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import kind_checks
from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject

TEXT = ('"I told them twice," Walt said quietly. Nobody wrote it down. The rain fell on '
        "the pier and the boats came in one by one. She was very tired and really cold.\n") * 12
FICTION_ONLY = {"pacing", "subplots", "first_plot_event", "hook", "first_action", "backstory",
                "scene_purpose", "plot_jumps", "pov_slips", "character_threads",
                "character_disconnects", "dialogue_fit", "dialogue_problems", "overdescribed"}


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel"):
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / "night.writerproj")
    for n in (1, 2):
        ch = Chapter(id=f"c{n}", number=n, title=f"Cold Case {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = TEXT
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


def _names(report):
    return ({n for ch in report.chapters for n in ch.results} | set(report.book_results)
            | set(report.opening_results))


def _state_file(tmp_path):
    return tmp_path / "companion_state.json"            # conftest's redirect


# ── A Novel stays exactly as it is ──────────────────────────────────────

def test_a_novel_runs_every_check_with_the_same_keys(tmp_path):
    from src.ai import readiness as rd
    p = _project(tmp_path)
    assert kind_checks.readiness_off(p) == set() and kind_checks.stored_off(p) is None
    assert [s.name for s in rd.checks_for(project=p)] == [s.name for s in rd.checks_for()]
    assert kind_checks.genre_for(p, "thriller") == "thriller"
    assert kind_checks.fingerprint(p) == "" and kind_checks.history_marks(p) == {}
    report = rd.book_report(p)
    # The cache key is the one the app wrote before F.2 (no kind in it).
    from src.data import readiness_state as rs
    scanner = rd.Scanner(p)
    old = rd._hash("|".join([report.info["length"].route, report.info["length"].genre,
                             "True", str(rd.THRESHOLDS_VERSION), scanner.vocabulary_hash,
                             f"lt={scanner.languagetool}"]))
    assert rs.stored_chapter(p, None, "c1")["context"] == old
    for entry in rs.history(p, None):
        assert "kind" not in entry and "checks_off" not in entry
    # Nothing F.2 stores was written for it.
    stored = json.loads(_state_file(tmp_path).read_text()) if _state_file(tmp_path).exists() else {}
    assert "readiness_off" not in (stored.get("checks") or {})


def test_a_novel_from_before_opens_shows_and_saves_unchanged(app, tmp_path, monkeypatch):
    """Rule 11: the format-1 project, opened, shown on every F.2 screen, saved."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 27, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))                      # the format upgrade, as before
        first = path.read_bytes()
        p = WriterProject.load_project(str(path))
        from src.ui.prose_profile_widget import ProseProfileWidget
        from src.ui import kind_checks_ui
        w = ProseProfileWidget()
        w.set_project(p)
        w.checks_row.toggle()
        assert w.checks_row.summary_label.text() == "33 of 33 on, as a Novel starts"   # P.7: +1 row
        assert all(b.isChecked() for b in w.checks_row.boxes.values())
        assert kind_checks_ui.off_note(p) == ""
        from src.data import check_switches
        from src.utils.style_checks import DEFAULT_KINDS
        assert check_switches.default_kinds(p) == set(DEFAULT_KINDS)
        w.close()
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert not _state_file(tmp_path).exists()         # opening and showing wrote nothing
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_a_novels_critique_reports_start_ticked_as_before(app, tmp_path):
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    try:
        g.set_project(_project(tmp_path))
        assert all(cb.isChecked() for cb in g.report_checkboxes.values())
    finally:
        g.close()


# ── Each kind starts with the table's switches ─────────────────────────

@pytest.mark.parametrize("kind", ["video_series", "podcast", "editorial_series", "journalism",
                                  "academic"])                    # Z.11
def test_each_kind_starts_with_the_tables_switches(tmp_path, kind):
    from src.ai import readiness as rd
    p = _project(tmp_path, kind)
    off = kind_checks.readiness_off(p)
    assert off == set(pk.CHECKS[kind]["readiness"])
    ran = _names(rd.book_report(p))
    assert not ran & off
    if kind in ("editorial_series", "journalism", "academic"):
        passive = {"passive"} if kind == "academic" else set()     # Z.11: a Methods section's
        assert off == FICTION_ONLY | passive
        # Clarity, grammar, spelling, repetition, readability and style stay on.
        assert {"spelling_grammar", "repetition", "passive", "adverbs", "echoes",
                "sentence_variety"} - passive <= ran
    else:
        assert off == {"pacing"}                    # the story checks stay
        assert {"dialogue_problems", "pov_slips", "scene_purpose"} <= ran
    assert kind_checks.genre_for(p, "thriller") == ""     # no novels' figures
    assert kind_checks.fingerprint(p) == f"kind={kind}"
    assert kind_checks.stored_off(p) is None              # nothing written to start


def test_a_true_story_video_keeps_the_story_checks(tmp_path):
    p = _project(tmp_path, "video_series")
    pk.set_true_story(p, True)
    assert kind_checks.readiness_off(p) == {"pacing"}


def test_journalism_starts_its_critique_reports_and_style_kinds_off(app, tmp_path):
    from src.data import check_switches
    from src.ui.grader_widget import GraderWidget
    p = _project(tmp_path, "journalism")
    assert "sensory" not in check_switches.default_kinds(p)
    g = GraderWidget()
    try:
        g.set_project(p)
        off = {rt.value for rt, cb in g.report_checkboxes.items() if not cb.isChecked()}
        # S.1: Lede & Kicker (the Hook report's key) is offered to an article, unticked.
        assert off == {"pacing", "tension", "plot", "dialog", "canon", "worldbuilding",
                       "hook_retention"}
        from src.ui import kind_checks_ui
        assert {rt.value for rt in kind_checks_ui.chat_reports(g)} == \
            {rt.value for rt in g.report_checkboxes} - off
        # The writer ticks Dialog; a Podcast opened next starts with every box
        # ticked, but Dialog stays as the writer set it (ticked, as Podcast starts).
        dialog = next(cb for rt, cb in g.report_checkboxes.items() if rt.value == "dialog")
        voice = next(cb for rt, cb in g.report_checkboxes.items() if rt.value == "voice")
        dialog.setChecked(True)
        voice.setChecked(False)                     # set by hand: stays unticked
        g.set_project(_project(tmp_path, "podcast"))
        assert all(cb.isChecked() for cb in g.report_checkboxes.values() if cb is not voice)
        assert not voice.isChecked()
    finally:
        g.close()


# ── The writer stays in charge ─────────────────────────────────────────

def test_a_switch_the_writer_changes_stays_changed(app, tmp_path):
    from src.ai import readiness as rd
    p = _project(tmp_path, "journalism")
    p.save_project(p.project_path)
    from src.ui.kind_checks_row import ChecksRow
    row = ChecksRow()
    row.set_project(p)
    row.boxes["dialogue_fit"].setChecked(True)         # back on, by hand
    row.boxes["cliches"].setChecked(False)              # off, by hand
    q = WriterProject.load_project(p.project_path)
    off = kind_checks.readiness_off(q)
    assert "dialogue_fit" not in off and "cliches" in off
    assert off == (FICTION_ONLY - {"dialogue_fit"}) | {"cliches"}
    assert "cliches" not in _names(rd.book_report(q))
    row2 = ChecksRow()
    row2.set_project(q)
    assert row2.boxes["dialogue_fit"].isChecked() and not row2.boxes["cliches"].isChecked()
    assert row2.summary_label.text().endswith("set by you")
    # Reset: back to the kind's own; the list is removed.
    row2.reset()
    assert kind_checks.stored_off(q) is None and kind_checks.readiness_off(q) == FICTION_ONLY


def test_a_novel_writer_can_switch_a_check_off_and_back(tmp_path):
    from src.ai import readiness as rd
    p = _project(tmp_path)
    rd.book_report(p)
    kind_checks.set_on(p, "pov_slips", False)
    report = rd.book_report(p)
    assert "pov_slips" not in _names(report)
    from src.ui import kind_checks_ui
    assert kind_checks_ui.off_note(p) == ("1 check is off for this project "
                                          "(Prose Profile ▸ Checks).")
    # Its stored results are kept, and back on it shows again.
    from src.data import readiness_state as rs
    assert "pov_slips" in rs.stored_chapter(p, None, "c1")["results"]
    kind_checks.set_on(p, "pov_slips", True)
    assert kind_checks.stored_off(p) is None                 # back as a Novel starts
    assert "pov_slips" in _names(rd.book_report(p))


def test_a_switched_off_check_leaves_the_next_fix_queue(tmp_path):
    from src.ai import fix_queue, readiness as rd
    p = _project(tmp_path)
    ch = p.manuscript.chapters[0]
    before = {e.check for e in fix_queue.entries(rd.chapter_report(p, ch))}
    assert "adverbs" in before or "filler" in before
    gone = "adverbs" if "adverbs" in before else "filler"
    kind_checks.set_on(p, gone, False)
    after = {e.check for e in fix_queue.entries(rd.chapter_report(p, ch))}
    assert gone not in after and after == before - {gone}


def test_names_from_a_newer_app_are_kept(tmp_path):
    p = _project(tmp_path)
    from src.data import companion_state
    companion_state.save(p, {"checks": {"readiness_off": ["radio_timing"], "x": 1}})
    assert kind_checks.readiness_off(p) == {"radio_timing"}
    kind_checks.set_on(p, "cliches", False)
    stored = companion_state.load(p)["checks"]
    assert set(stored["readiness_off"]) == {"radio_timing", "cliches"} and stored["x"] == 1


# ── Changing kind keeps what the writer set ────────────────────────────

def test_changing_kind_does_not_flip_a_switch_set_by_hand(app, tmp_path):
    p = _project(tmp_path)
    kind_checks.set_on(p, "cliches", False)             # a Novel writer's own switch
    from src.ui.prose_profile_widget import ProseProfileWidget
    w = ProseProfileWidget()
    w.set_project(p)
    i = w.kind_row.kind_combo.findData("journalism")
    w.kind_row.kind_combo.setCurrentIndex(i)
    assert pk.kind_of(p) == "journalism"
    off = kind_checks.readiness_off(p)
    assert off == FICTION_ONLY | {"cliches"}            # the table moved; cliches stayed
    kind_checks.set_on(p, "dialogue_fit", True)         # a Journalism writer's own switch
    w.kind_row.kind_combo.setCurrentIndex(w.kind_row.kind_combo.findData("novel"))
    assert kind_checks.readiness_off(p) == {"cliches"}  # dialogue_fit on in both
    w.kind_row.kind_combo.setCurrentIndex(w.kind_row.kind_combo.findData("podcast"))
    assert kind_checks.readiness_off(p) == {"cliches", "pacing"}
    w.kind_row.undo()                                   # Undo moves them back too
    assert pk.kind_of(p) == "novel" and kind_checks.readiness_off(p) == {"cliches"}
    assert w.checks_row.summary_label.text() == "32 of 33 on, set by you"   # P.7: +1 row
    w.close()


def test_changing_kind_with_nothing_set_follows_the_new_kind(tmp_path):
    p = _project(tmp_path)
    kind_checks.kind_moved(p, "novel", "journalism")
    pk.set_kind(p, "journalism")
    assert kind_checks.stored_off(p) is None and kind_checks.readiness_off(p) == FICTION_ONLY
    assert not _state_file(tmp_path).exists()            # nothing written


def test_style_ticks_move_with_the_kind_only_when_at_the_start(tmp_path):
    from src.data import check_switches, companion_state
    p = _project(tmp_path)
    p.created_at = datetime(2026, 3, 1)
    base = check_switches.default_kinds(p)
    # Stored ticks as a Novel starts, plus Sensory detail ticked by hand.
    check_switches.remember(p, base | {"sensory"}, dict(check_switches.DEFAULT_ON))
    kind_checks.kind_moved(p, "novel", "journalism")
    pk.set_kind(p, "journalism")
    kinds, _on = check_switches.resolve(p)
    # F.8: Unsourced claims was at the Novel's start (off), so it takes
    # Journalism's (on); the hand-set Sensory detail stays.
    assert "sensory" in kinds and kinds == base | {"sensory", "claim"}
    data = companion_state.load(p)
    assert data["checks"]["on"] == check_switches.DEFAULT_ON


def test_the_kind_changes_the_readiness_context_and_history(tmp_path):
    from src.ai import readiness as rd
    from src.data import readiness_state as rs
    p = _project(tmp_path, "podcast")
    rd.book_report(p)
    assert rs.history(p, None)[-1]["kind"] == "podcast"
    assert rs.history(p, None)[-1]["checks_off"] == ["pacing"]
    assert not rd._same_measure({"kind": "podcast"}, {})
    assert rd._same_measure({}, {})
