"""M.2: checks scored from your answers — every answer counted per kind of
manuscript (and, for a model's note, per model) in 4.3's store; the figures
(20 answers, four in five) decide what is an issue, what a note, which
trial check is offered as a full one and which turns itself off."""

import json
import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from src.ai import intentional
from src.ai import readiness as rd
from src.data import answer_scores as sc
from src.data import check_outcomes as co
from src.data import readiness_state as rs
from src.models import project_kind as pk
from tests.test_intentional import _close, _editor, _project, wait_tasks


@pytest.fixture(autouse=True)
def _no_languagetool(monkeypatch):
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _fresh():
    co._cache.clear()
    intentional._forget()


def _raw(p):
    path = rs.readiness_path(p)
    return json.loads(path.read_text()) if path.exists() else {}


def _podcast(tmp_path, name="Pod"):
    p = _project(tmp_path, name)
    pk.set_kind(p, "podcast")
    return p


# ── The store ───────────────────────────────────────────────────────

def test_answers_are_counted_per_kind_beside_the_novels(tmp_path):
    p = _project(tmp_path)
    co.record(p, "filler", co.ACCEPTED, 2)
    pod = _podcast(tmp_path)
    co.record(pod, "filler", co.ACCEPTED, 3)
    co.record(pod, "filler", co.NOT_A_PROBLEM)
    _fresh()
    novel = _raw(p)["outcomes"]["filler"]
    assert novel["accepted"] == 2 and "kinds" not in novel and len(novel["last"]) == 10
    script = _raw(pod)["outcomes"]["filler"]
    assert "accepted" not in script                       # a script's are its own
    assert script["kinds"]["script"]["accepted"] == 3
    assert script["kinds"]["script"]["not_a_problem"] == 1
    assert co.outcome(pod, "filler").answers == 4
    assert co.outcome(pod, "filler", co.NOVEL).answers == 0
    assert co.outcome(p, "filler").answers == 2
    assert not any(k in json.dumps(script) for k in ("very", "Teh"))   # counts only, no text


def test_a_hybrid_season_is_scored_as_a_script(tmp_path):
    p = _project(tmp_path)
    Path(p.project_path).write_text("{}")                  # saved: it can have kinds of its own
    from src.models.project import Subproject
    sub = Subproject(id="s1", name="The Fall")
    p.subprojects.append(sub)
    assert pk.set_manuscript_kind(p, "s1", "podcast")
    assert co.kind_now(p) == co.NOVEL
    assert co.kind_now(p, "s1") == co.SCRIPT
    with pk.as_manuscript(p, "s1"):
        co.record(p, "filler", co.ACCEPTED)
    assert co.outcome(p, "filler", co.SCRIPT).accepted == 1
    assert co.outcome(p, "filler").accepted == 0           # the novel's untouched


def test_a_store_from_before_reads_and_tones_as_it_did(tmp_path):
    p = _project(tmp_path)
    old = {"outcomes": {
        "filler": {"accepted": 3, "not_a_problem": 15, "intended": 2, "skipped": 4},
        "adverbs": {"accepted": 12, "not_a_problem": 10},
        "passive": {"accepted": 1, "not_a_problem": 30,
                    "restored": {"accepted": 1, "rejected": 25}},
        "style:vague": {"accepted": 0, "not_a_problem": 21}},
        "dismissed": {"x": {"as": "not a problem"}}, "kept": [1, 2]}
    path = rs.readiness_path(p)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(old))
    _fresh()
    assert co.toned_down(p) == {"filler", "style:vague"}   # as 4.3 judged them
    o = co.outcome(p, "filler")
    assert (o.accepted, o.rejected, o.skipped, o.kind) == (3, 17, 4, co.NOVEL)
    assert "17 of its last 20" in o.toned_line()
    assert sc.figure(p, "filler") == ("right 3 of 20 in your novels, below four in five, "
                                      "toned down · 8 of 9 on the samples")
    assert json.loads(path.read_text()) == old             # reading wrote nothing
    co.record(p, "adverbs", co.ACCEPTED)                   # an answer keeps every other key
    after = json.loads(path.read_text())
    assert after["kept"] == [1, 2] and after["outcomes"]["filler"] == old["outcomes"]["filler"]


def test_a_newer_shape_under_kinds_is_never_written_over(tmp_path):
    pod = _podcast(tmp_path)
    path = rs.readiness_path(pod)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"outcomes": {"filler": {"kinds": ["newer"]}}}))
    _fresh()
    co.record(pod, "filler", co.ACCEPTED)
    assert json.loads(path.read_text())["outcomes"]["filler"]["kinds"] == ["newer"]
    assert co.outcome(pod, "filler").answers == 0


# ── Each kind of answer ─────────────────────────────────────────────

def test_each_leave_it_answer_counts_as_not_right_for_the_kind(tmp_path):
    from src.ai import claims_answers
    pod = _podcast(tmp_path)
    intentional.store(pod, "intensifier:very", {"as": "not a problem", "label": "x"})
    claims_answers.answer(pod, "In 1945 the war ended", claims_answers.NOT_A_CLAIM)
    claims_answers.answer(pod, "Water boils at 100 C", claims_answers.COMMON_KNOWLEDGE)
    intentional.mark(pod, "adverb:quickly", "quickly", check="adverbs")     # Meant
    _fresh()
    assert co.outcome(pod, "filler").not_a_problem == 1
    assert co.outcome(pod, "style:claim").not_a_problem == 2
    assert co.outcome(pod, "adverbs").intended == 1
    assert co.outcome(pod, "adverbs").answers == 1 and co.outcome(pod, "adverbs").right == 0
    assert co.counts(pod)["filler"].get("accepted") == 0    # the Novel's own: untouched


def test_the_card_editor_and_hand_edits_count_right_and_undo_takes_it_back(app, tmp_path):
    from PyQt6.QtGui import QTextCursor
    p = _project(tmp_path)
    ed = _editor(app, p)
    queue, card = ed.companion.queue, ed.companion.panel.queue
    queue.find()
    wait_tasks(app)
    assert "outcomes" not in _raw(p)                       # shown, not answered: nothing
    # The card's fix, then Ctrl+Z.
    queue.index = next(n for n, e in enumerate(queue.entries) if e.item.key == "spelling:teh")
    queue.show()
    card._accept()
    app.processEvents()
    wait_tasks(app)
    assert co.outcome(p, "spelling_grammar").accepted == 1     # once, not twice (no hand edit)
    ed.editor.undo()
    app.processEvents()
    app.processEvents()
    assert co.outcome(p, "spelling_grammar").accepted == 0
    # An edit by hand on the flagged words the card shows.
    queue.find()
    wait_tasks(app)
    queue.index = next(n for n, e in enumerate(queue.entries) if e.item.key == "intensifier:very")
    queue.show()
    entry = queue.entries[queue.index]
    cur = QTextCursor(ed.editor.document())
    cur.setPosition(entry.item.start)
    cur.setPosition(entry.item.end, QTextCursor.MoveMode.KeepAnchor)
    cur.insertText("rather")
    app.processEvents()
    cur.insertText(" much")                                # still once
    app.processEvents()
    assert co.outcome(p, entry.check).accepted == 1
    # The editor's own Replace with (hover card, right-click).
    text = ed.editor.toPlainText()
    from src.utils.editor_flags import ErrorType
    error = SimpleNamespace(error_type=ErrorType.SPELLING, word="Teh")
    at = text.index("Teh")
    cur = QTextCursor(ed.editor.document())
    cur.setPosition(at)
    cur.setPosition(at + 3, QTextCursor.MoveMode.KeepAnchor)
    before = co.outcome(p, "spelling_grammar").accepted
    ed.editor._apply_fix(cur, "The", error)
    app.processEvents()
    assert "The lamp" in ed.editor.toPlainText()
    assert co.outcome(p, "spelling_grammar").accepted == before + 1
    ed.editor.undo()
    app.processEvents()
    app.processEvents()
    assert co.outcome(p, "spelling_grammar").accepted == before
    _close(app, ed)


def test_an_unanswered_novel_shows_and_stores_nothing_new(app, tmp_path):
    from src.ui.kind_checks_row import ChecksRow
    p = _project(tmp_path)
    ed = _editor(app, p)
    ed.companion.queue.find()
    wait_tasks(app)
    _close(app, ed)
    row = ChecksRow()
    row.set_project(p)
    row.toggle()
    assert not any(lab.isVisibleTo(row) for lab in row.figures.values())
    assert not row.others.isVisibleTo(row) and not row.others_head.isVisibleTo(row)
    assert co.toned_down(p) == set() and sc.figure(p, "filler") == ""
    assert "outcomes" not in _raw(p)
    row.close()


def test_projects_of_each_kind_open_and_save_unchanged(app, tmp_path, monkeypatch):
    import sys
    from datetime import datetime
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)          # the save's own time
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import kind_samples as ks
    from src.models.project import WriterProject
    from src.ui.kind_checks_row import ChecksRow
    for kind in ("novel", "video_series", "podcast", "editorial_series", "journalism"):
        path = Path(ks.build(kind, tmp_path / kind).project_path)
        q = WriterProject.load_project(str(path))
        q.save_project(str(path))                        # as the app saves it
        folder = path.parent
        before = {f: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
        q = WriterProject.load_project(str(path))
        row = ChecksRow()
        row.set_project(q)
        row.toggle()
        assert not any(lab.isVisibleTo(row) for lab in row.figures.values()), kind
        sc.other_figures(q)
        co.toned_down(q)
        row.close()
        q.save_project(str(path))
        after = {f: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
        assert after == before, kind


# ── The thresholds ──────────────────────────────────────────────────

def test_a_check_in_scripts_is_toned_down_below_four_in_five(tmp_path):
    pod, novel = _podcast(tmp_path), _project(tmp_path, "Novel")
    for p in (pod, novel):
        co.record(p, "adverbs", co.ACCEPTED, 15)
        co.record(p, "adverbs", co.NOT_A_PROBLEM, 4)
    assert "adverbs" not in co.toned_down(pod)              # 19 answers: too few
    assert sc.figure(pod, "adverbs") == "too few answers yet (19) · 4 of 8 on the samples"
    for p in (pod, novel):
        co.record(p, "adverbs", co.NOT_A_PROBLEM)
    assert "adverbs" in co.toned_down(pod)                  # 15 of 20: below four in five
    assert "right 15 of its last 20" in co.outcome(pod, "adverbs").toned_line()
    assert sc.figure(pod, "adverbs").startswith(
        "right 15 of 20 in your scripts, below four in five, toned down")
    assert "adverbs" not in co.toned_down(novel)            # a Novel: 4.3's two in five
    co.record(pod, "adverbs", co.ACCEPTED, 20)
    assert "adverbs" not in co.toned_down(pod)              # 35 of 40: back above
    assert sc.figure(pod, "adverbs").startswith("right 35 of 40 in your scripts")


def test_a_trial_check_is_offered_then_kept_or_turned_off(tmp_path):
    from src.ui import answer_scores_ui as ui
    pod = _podcast(tmp_path)
    acts = {}

    class Act:
        def __init__(self):
            self.on = False

        def setChecked(self, on):
            self.on = on

    acts["misheard"], acts["hard_to_say"] = Act(), Act()
    ed = SimpleNamespace(_style_check_actions=acts,
                         editor=SimpleNamespace(writing_highlighter=SimpleNamespace(
                             _style_kinds=set())))
    queue = SimpleNamespace(cc=SimpleNamespace(project=pod, ce=ed), entries=[], index=0)
    assert not sc.could_try(_project(tmp_path, "Novel"), "misheard", set())   # scripts only
    line = ui.card_links(queue, None)
    assert "Try “Hard to say” on this episode?" in line and "try-on:hard_to_say" in line
    assert "outcomes" not in _raw(pod)                     # offered: nothing stored
    assert "Could be misheard" not in ui.card_links(queue, None)   # one offer at a time
    assert "is on as a trial" in ui.on_link(queue, "try-on:hard_to_say")
    assert acts["hard_to_say"].on and sc.trial_state(pod, "hard_to_say") == sc.ON
    check = sc.trial_check("hard_to_say")
    co.record(pod, check, co.ACCEPTED, 16)
    co.record(pod, check, co.NOT_A_PROBLEM, 3)
    entry = SimpleNamespace(check=check, key="k", item=SimpleNamespace(start=0, end=0))
    queue.entries = [entry]
    assert "on trial: right 16 of 19 so far" in ui.card_links(queue, entry)
    co.record(pod, check, co.NOT_A_PROBLEM)
    assert sc.trial_due(pod, "hard_to_say") == sc.FULL     # 16 of 20: four in five
    line = ui.card_links(queue, entry)
    assert "right 16 of 20 in your scripts" in line and "full-on:hard_to_say" in line
    assert "a full check now" in ui.on_link(queue, "full-on:hard_to_say")
    assert sc.trial_due(pod, "hard_to_say") == ""
    # Could be misheard: tried, and below four in five it turns itself off.
    ui.on_link(queue, "try-on:misheard")
    m = sc.trial_check("misheard")
    co.record(pod, m, co.ACCEPTED, 9)
    co.record(pod, m, co.NOT_A_PROBLEM, 11)
    line = ui.card_links(queue, None)
    assert "right 9 of 20 in your scripts, below four in five, so it is off again" in line
    assert not acts["misheard"].on and sc.trial_state(pod, "misheard") == sc.OFF
    assert "stays on" in ui.on_link(queue, "keep-on:misheard")      # the writer keeps it
    assert acts["misheard"].on and sc.trial_state(pod, "misheard") == sc.KEPT
    assert "off again" not in ui.card_links(queue, None)


def test_a_models_note_is_an_issue_only_at_twenty_answers_four_in_five(tmp_path):
    from src.ai import hook_report
    from src.ai.analysis_reports import AnalysisKind
    from src.ai.chapter_analysis_agent import ReportSection
    pod = _podcast(tmp_path)
    verdict = {"hook": False, "hook_why": "it opens on the weather", "promise": "",
               "kept": False, "kept_why": "tea", "partly": False}

    def section():
        s = ReportSection(report_type=AnalysisKind.HOOK, chapter_title="Episode 1")
        hook_report.add_model(s, pod, verdict, "Cydonia")
        return s

    hook = sc.model_check("hook", "Cydonia")
    s = section()
    assert "The model: no hook — it opens on the weather" in s.findings
    assert not s.major_issues and s.metrics["model"] == "Cydonia"
    assert "0 so far" in s.narrative
    co.record(pod, hook, co.ACCEPTED, 16)
    co.record(pod, hook, co.NOT_A_PROBLEM, 3)
    assert not section().major_issues                       # 19: too few
    co.record(pod, hook, co.NOT_A_PROBLEM)
    s = section()
    assert s.major_issues == ["The model: no hook — it opens on the weather"]
    assert "right 16 of 20 in your scripts: meets four in five" in s.narrative
    assert not any("keep" in i for i in s.major_issues)     # the kept note: its own count
    co.record(pod, hook, co.NOT_A_PROBLEM, 2)
    assert not section().major_issues                       # 16 of 22: a note again
    # A second model starts afresh; the first one's count is kept.
    s = ReportSection(report_type=AnalysisKind.HOOK, chapter_title="Episode 1")
    hook_report.add_model(s, pod, verdict, "Gemma")
    assert not s.major_issues
    assert co.outcome(pod, hook).answers == 22
    assert co.outcome(pod, sc.model_check("hook", "Gemma")).answers == 0


def test_the_models_claims_follow_their_own_count(tmp_path):
    from src.ai import claims_report
    from src.ai.analysis_reports import AnalysisKind
    from src.ai.chapter_analysis_agent import ReportSection
    p = _project(tmp_path)
    pk.set_kind(p, "journalism")
    found = {"open": [], "sourced": [], "answered": []}
    s = ReportSection(report_type=AnalysisKind.HOOK, chapter_title="Part 1")
    claims_report.fill(s, p, found, [("Crime fell last year", "a figure")], "Cydonia")
    assert s.findings == ["The model: may need a source: “Crime fell last year”"]
    assert s.metrics["model"] == "Cydonia"
    co.record(p, sc.model_check("claim", "Cydonia"), co.ACCEPTED, 20)
    s = ReportSection(report_type=AnalysisKind.HOOK, chapter_title="Part 1")
    claims_report.fill(s, p, found, [("Crime fell last year", "a figure")], "Cydonia")
    assert s.minor_issues == ["The model: may need a source: “Crime fell last year”"]


def test_a_hook_measure_earns_its_place_from_the_writers_answers(tmp_path):
    from tests.test_hook_retention import FLAT, PLAIN, _project as hook_project, _section
    p = hook_project(tmp_path, texts=(PLAIN + FLAT, PLAIN + FLAT))
    s = _section(p, chapter_index=1)
    measures = [f for f in s.findings if f.startswith("Measure:")]
    assert measures
    flags = {hook_report_flag(m) for m in measures}
    assert "" not in flags
    flag = sorted(flags)[0]
    co.record(p, f"hook:{flag}", co.ACCEPTED, 18)
    co.record(p, f"hook:{flag}", co.NOT_A_PROBLEM, 2)
    s = _section(p, chapter_index=1)
    assert not any(hook_report_flag(m) == flag for m in s.findings)    # an issue now
    assert any(hook_report_flag(i) == flag for i in s.major_issues + s.minor_issues)
    # and a sample issue the writer mostly turns down becomes a measure
    on = [n for n in ("no_hook", "flat") if n not in flags]
    for n in on:
        co.record(p, f"hook:{n}", co.NOT_A_PROBLEM, 20)
    s = _section(p, chapter_index=1)
    assert not any(hook_report_flag(i) in on for i in s.major_issues + s.minor_issues)


def hook_report_flag(text):
    from src.ai import hook_report
    return hook_report.flag_of(text)


def test_every_hook_line_is_known_by_its_flag(tmp_path):
    from src.ai import hook_report
    from tests.test_hook_retention import FLAT, PLAIN, _project as hook_project, _section
    lines = []
    for p in (hook_project(tmp_path / "a"), hook_project(tmp_path / "b",
                                                         texts=(PLAIN + FLAT, PLAIN + FLAT))):
        for i in (0, 1):
            s = _section(p, chapter_index=i)
            lines += s.major_issues + s.minor_issues + [f for f in s.findings
                                                        if f.startswith("Measure:")]
    assert lines and all(hook_report.flag_of(t) for t in lines)
    assert hook_report.flag_of("The model: no hook — x") == ""
    assert hook_report.flag_of("Nothing in the first 30 seconds gives a new listener a way in "
                               "(a line on where the story is).") == "no_way_in"


# ── The Critique's Right · Not right ────────────────────────────────

def test_right_and_not_right_in_the_critique_count_for_the_model(tmp_path):
    from src.ai.analysis_reports import AnalysisKind
    from src.ai.chapter_analysis_agent import ReportSection
    from src.ui import answer_scores_ui as ui
    pod = _podcast(tmp_path)
    s = ReportSection(report_type=AnalysisKind.HOOK, chapter_title="Episode 1")
    s.metrics = {"model": "Cydonia"}
    drawn = []

    class Bar:
        def set_status(self, text, ok=True):
            drawn.append(text)

    class Browser:
        def verticalScrollBar(self):
            return SimpleNamespace(value=lambda: 0, setValue=lambda v: None)

        def setHtml(self, html):
            drawn.append(html)

    widget = SimpleNamespace(project=pod, _report_tabs={AnalysisKind.HOOK: (
        Browser(), [s], None, Bar())}, _format_report_tab_html=lambda rt, ss, r: "redrawn")
    note = "The model: no hook — it opens on the weather"
    html = ui.links(widget, s, note)
    assert ">Right</a>" in html and ">Not right</a>" in html
    assert ui.links(widget, s, "Hook at 0:05, a question") == ""       # not scored
    assert ui.links(widget, s, "Measure: No question, turn or reveal in the first 30 "
                               "seconds: a listener decides.") != ""
    href = html.split("href='")[2].split("'")[0]                       # Not right
    ui.on_critique_link(widget, href)
    check = sc.model_check("hook", "Cydonia")
    assert co.outcome(pod, check).not_a_problem == 1
    assert "you said not right" in ui.links(widget, s, note)
    assert "redrawn" in drawn and "too few answers yet (1)" in drawn[-1]
    ui.on_critique_link(widget, href)                                   # once only
    assert co.outcome(pod, check).answers == 1
    s.metrics = {}                                                       # no model named
    assert ui.links(SimpleNamespace(), s, note) == ""


# ── Revise ▸ Prose Profile ▸ Checks ─────────────────────────────────

def test_the_checks_row_shows_each_figure_in_words(app, tmp_path):
    from src.ui.kind_checks_row import ChecksRow
    pod = _podcast(tmp_path)
    co.record(pod, "filler", co.ACCEPTED, 17)
    co.record(pod, "filler", co.NOT_A_PROBLEM, 3)
    co.record(pod, "adverbs", co.ACCEPTED, 6)
    co.record(pod, sc.trial_check("misheard"), co.ACCEPTED, 2)
    co.record(pod, sc.model_check("hook", "Cydonia"), co.NOT_A_PROBLEM)
    row = ChecksRow()
    row.set_project(pod)
    row.toggle()
    assert row.figures["filler"].text() == ("right 17 of 20 in your scripts · 8 of 9 on the "
                                            "samples")
    assert row.figures["filler"].isVisibleTo(row)
    assert row.figures["adverbs"].text().startswith("too few answers yet (6)")
    assert not row.figures["passive"].isVisibleTo(row)
    others = row.others.text()
    assert row.others.isVisibleTo(row)
    assert "Could be misheard: too few answers yet (2) · 7 of 11 on the samples" in others
    assert "The model's hook reading (Cydonia): too few answers yet (1)" in others
    row.close()


def test_the_safety_check_lists_the_answer_counts(tmp_path):
    import importlib.util
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("cps_m2", root / "scripts" /
                                                  "check_project_safety.py")
    cps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cps)
    pod = _podcast(tmp_path)
    co.record(pod, "filler", co.ACCEPTED)
    co.record(pod, sc.model_check("hook", "Cydonia"), co.ACCEPTED)
    sc.start(pod, "misheard")
    line = cps._side_summary("readiness", _raw(pod))
    assert "answers counted for 3 check(s) (script 3), 1 model(s), 1 on trial" in line


def test_a_queued_undo_check_after_the_document_is_gone_does_nothing():
    """28 Nov: the queued undo check held a Qt-owned document; deleted by
    Qt first, it was touched after it was freed (a segfault in the suite).
    Now ``destroyed`` drops it and the queued check finds nothing."""
    from PyQt6.QtWidgets import QApplication, QTextEdit
    from src.ui import answer_scores_ui as ui
    app = QApplication.instance() or QApplication([])
    ed = QTextEdit()
    ed.setPlainText("one")
    ui.after_fix(ed, object(), "spelling")
    token = int(ed.document().property("m2_undo_token"))
    assert token in ui._docs
    ed.deleteLater()
    del ed
    from PyQt6.QtCore import QCoreApplication, QEvent
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()
    assert token not in ui._docs and token not in ui._pending
    ui._check_undo(token)                        # a late queued check: no crash, nothing counted
