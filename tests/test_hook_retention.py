"""F.6: the Hook & retention report for Video series and Podcast; the scan
without a model, the model's judgement with a fake one; a Novel untouched."""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from src.ai import hook_report as hrep
from src.ai import hook_retention as hr
from src.ai.analysis_reports import AnalysisKind
from src.ai.chapter_analysis_agent import ReportSection, ReportType
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

FLAT = ("HOST: The pier is long, about three hundred yards, with a café at the land end and a "
        "lifeboat station halfway along. In winter the café shuts at six. The crew go home at "
        "eight. He had a flask of tea, a radio tuned to the shipping forecast, and a lamp "
        "clipped to his bucket. The forecast said wind from the west, force four, rain later. "
        "He wrote it in the notebook he keeps for the tides, as he does every night. He wrote "
        "the time of high water, a quarter to eleven, and the boats that had come in: the Mary "
        "Ellen, the Kestrel and the pilot launch. He wrote the wind again at half past ten, "
        "still from the west. He poured a second cup of tea. He changed the bait on the "
        "left-hand line, a strip of mackerel, and cast it out past the lifeboat ramp, where "
        "the bass come in on a rising tide. The lamp on the bucket hissed. The radio said "
        "the same forecast again, in the same voice, for the same sea areas.\n")
HOOKED = ("[MUSIC: low drone]\n"
          "NARRATOR: On the night of March the ninth, every light on Harbour Road went out at "
          "once. By morning a man was missing.\n"
          "HOST: Over the next four episodes we'll find out who cut the power on Harbour "
          "Road.\n")
PLAIN = ("HOST: The carburettor is the small metal box on the side of the engine, between "
         "the air filter and the cylinder. It mixes air and fuel for the engine.\n")
CLIFF = "HOST: Next week: the truck that drove past Walt in the dark.\n"
SIGN_OFF = "HOST: That's all for this week. Thanks for listening, and subscribe to the show.\n"
RECAP = "HOST: Last week, Walt told us the lights went out. This week we'll hear from the driver.\n"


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


def _project(tmp_path, kind="podcast", texts=(HOOKED + FLAT + CLIFF, RECAP + SIGN_OFF)):
    p = WriterProject(name="Cold Case", manuscript=Manuscript(title="Cold Case"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    for n, text in enumerate(texts, 1):
        ch = Chapter(id=f"c{n}", number=n, title=f"Episode {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = text
        ch.word_count = len(text.split())
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


def _scan(p, text, **kw):
    return hr.analyze(p, text, **kw)


# ── The scan, without a model ──────────────────────────────────────────

def test_a_hook_and_a_promise_in_the_first_30_seconds(tmp_path):
    p = _project(tmp_path)
    res = _scan(p, HOOKED + FLAT)
    assert res.hook is not None and res.hook.what == "turn" and res.hook.seconds < 30
    assert "missing" in res.hook.quote
    assert res.promise is not None and "find out" in res.promise.quote
    assert not {"no_hook", "no_promise"} & set(res.flags)
    plain = _scan(p, PLAIN + FLAT)
    assert {"no_hook", "no_promise"} <= set(plain.flags)
    assert plain.hook is None and plain.promise is None


def test_a_question_and_a_payoff_promise_are_hooks(tmp_path):
    p = _project(tmp_path)
    assert _scan(p, "HOST: Why does every bus look the same?").hook.what == "question"
    res = _scan(p, "HOST: This engine has not started in six years. By the end of this video "
                   "it will run.")
    assert res.hook.what == "promise" and "no_hook" not in res.flags
    # "Today" says when, which is a promise but not a hook.
    res = _scan(p, "HOST: My guest today is a baker from Leeds.")
    assert res.promise is not None and res.hook is None


def test_cues_are_not_heard_so_a_cold_open_is_judged_on_its_first_words(tmp_path):
    p = _project(tmp_path)
    res = _scan(p, "[MUSIC: a long drone, rain, wind, gulls, a door, " + "rain " * 80 + "]\n"
                   "HOST: Who cut the power on Harbour Road?\n")
    assert res.hook is not None and res.hook.seconds == 0
    assert "MUSIC" not in res.hook.quote and "HOST" not in res.hook.quote


def test_the_first_30_seconds_follow_the_pace(tmp_path):
    from src.data import runtime
    p = _project(tmp_path)
    p.save_project(p.project_path)
    text = "HOST: " + "The pier is long and grey. " * 9 + "Who cut the power?\n"   # 54 words first
    assert _scan(p, text).hook is not None                       # 75 words at 150 a minute
    runtime.set_pace(p, 100)                                     # 50 words
    try:
        assert _scan(p, text).hook is None and hr.secs(p, 50) == 30
    finally:
        runtime.set_pace(p, 150)


def test_a_flat_middle_is_found_in_minutes(tmp_path):
    p = _project(tmp_path)
    res = _scan(p, HOOKED + FLAT + CLIFF)
    assert "flat" in res.flags
    st = [s for s in res.flat if not s.tension][0]
    assert st.end - st.start > hr.FLAT_SECONDS
    assert st.quote.startswith("Over the next")           # after the last turn
    assert st.start < hr.OPENING_SECONDS < hr.FLAT_SECONDS < st.end
    lively = _scan(p, HOOKED + "HOST: But who had a key? Nobody knew.\n" + CLIFF)
    assert "flat" not in lively.flags


def test_low_tension_ratings_in_a_row_are_shown_from_the_curve(tmp_path, monkeypatch):
    from src.ai import scene_tension
    p = _project(tmp_path)
    text = HOOKED + "\n***\n" + FLAT + "\n***\n" + FLAT + "\n***\n" + CLIFF
    monkeypatch.setattr(scene_tension, "stored",
                        lambda project, cid, t, scope=None: {"values": [4, 2, 1, 3]})
    res = _scan(p, text, chapter_id="c1")
    assert [s.tension for s in res.scenes] == [4, 2, 1, 3]
    low = [s for s in res.flat if s.tension]
    assert low and low[0].quote == "scenes 2–3"


def test_between_parts_a_cliffhanger_and_a_way_in(tmp_path):
    p = _project(tmp_path)
    ends = _scan(p, HOOKED + FLAT + CLIFF, has_next=True)
    assert ends.forward is not None and "no_forward" not in ends.flags
    stops = _scan(p, HOOKED + FLAT, has_next=True)
    assert "no_forward" in stops.flags
    assert "no_forward" not in _scan(p, HOOKED + FLAT, has_next=False).flags   # the last one
    assert _scan(p, RECAP + FLAT, has_previous=True).way_in is not None
    assert "no_way_in" in _scan(p, HOOKED + FLAT, has_previous=True).flags
    assert "no_way_in" not in _scan(p, HOOKED + FLAT, has_previous=False).flags


def test_the_ending_a_close_and_a_call_to_action(tmp_path):
    p = _project(tmp_path)
    res = _scan(p, HOOKED + FLAT + SIGN_OFF)
    assert res.close is not None and res.cta is not None and "subscribe" in res.cta.quote
    bare = _scan(p, HOOKED + FLAT + "HOST: She put the letter back in the drawer.\n")
    assert bare.close is None and bare.forward is None and "no_close" in bare.flags
    assert bare.cta is None                                  # information, never a flag


def test_the_promise_kept_is_a_measure_of_the_openings_words(tmp_path):
    p = _project(tmp_path)
    kept = _scan(p, HOOKED + FLAT + "HOST: So who cut the power on Harbour Road? Next week.\n")
    assert kept.returned and "not_kept" not in kept.flags
    lost = _scan(p, HOOKED + FLAT + "HOST: The tea went cold.\n")
    assert "not_kept" in lost.flags


# ── The report ─────────────────────────────────────────────────────────

def _section(p, chapter_index=0, llm=None):
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator
    orch = CritiqueOrchestrator(primary_llm=llm, project=p)
    analyzer = orch._build_analyzer(AnalysisKind.HOOK, f"Episode {chapter_index + 1}")
    ch = p.manuscript.chapters[chapter_index]
    return analyzer.run(ch.content, ch.title, chapter_index, None, "", "", None, llm)


def test_the_report_without_a_model_lists_flags_that_met_the_target_as_issues(tmp_path):
    p = _project(tmp_path, texts=(PLAIN + FLAT + "HOST: She put the letter back.\n",
                                  PLAIN + FLAT))
    s = _section(p)
    assert s.report_type is AnalysisKind.HOOK
    for heading in ("### The opening", "### The promise kept", "### Pacing, in minutes",
                    "### Between episodes", "### The ending"):
        assert heading in s.narrative
    issues = " ".join(s.major_issues + s.minor_issues)
    assert "No question, turn or reveal" in issues            # meets four in five
    assert "with no question, turn or reveal" in issues       # the flat stretch, in minutes
    assert "0:" in issues
    # Below the target: a measure, not an issue, and it says why.
    assert "No sign-off" not in issues
    assert "A measure, not an issue" in s.narrative and "below four in five" in s.narrative
    assert any(f.startswith("Measure: Nothing in the last 30 seconds") for f in s.findings)
    assert any("No model is set up" in f for f in s.findings)
    assert s.summary.startswith(f"{len(s.major_issues) + len(s.minor_issues)} things")
    second = _section(p, 1)
    assert any("way in" in i for i in second.minor_issues)


def test_the_report_uses_the_kinds_words(tmp_path):
    p = _project(tmp_path, "video_series")
    s = _section(p)
    assert "### Between videos" in s.narrative and "viewer" in s.narrative


def test_the_flags_shown_as_problems_are_the_measured_ones():
    import score_hook_checks
    res = score_hook_checks.score()
    for name, row in res["flags"].items():
        assert hr.SCORES[name][:2] == (row["right"], row["right"] + row["wrong"]), name
        assert hr.SCORES[name][2:] == (row["found"], row["marked"]), name
        assert hr.meets(name) == row["meets"]
    assert hr.flags_on() == {"no_hook", "no_promise", "flat", "no_way_in"}
    data = json.loads(score_hook_checks.BENCH.read_text(encoding="utf-8"))
    assert len(data["scripts"]) >= 12 and data["status"].startswith("draft")


class FakeModel:
    model = "fake"

    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        return self.reply


def test_with_a_model_the_hook_and_the_promise_are_judged_and_marked_as_the_models(tmp_path):
    p = _project(tmp_path)
    from src.models.project import StoryPromise
    p.story_planning.promises.append(StoryPromise(id="p1", promise_type="mystery",
                                                  title="Who cut the power",
                                                  description="Answered by the last episode"))
    llm = FakeModel("HOOK: NO — it opens on the weather\nPROMISE: who cut the power\n"
                    "KEPT: NO — the ending is about tea")
    s = _section(p, llm=llm)
    assert "### The model's reading (one reader's view)" in s.narrative
    # F.15: the model's hook answer was right 11 in 15 (73%, round 38b): below
    # four in five, its "no" is a note. M.2: the kept-promise answer (82% on
    # the samples) is a note too, until this model has 20 of the writer's
    # answers at four in five (tests/test_checks_scored_from_answers.py).
    assert "The model: no hook — it opens on the weather" in s.findings
    assert "The model: no hook — it opens on the weather" not in s.major_issues
    assert "right 11 times in 15" in s.narrative and "9 in 11" in s.narrative
    assert any(i.startswith("The model: the ending doesn't keep") for i in s.findings)
    assert not any(i.startswith("The model: the ending doesn't keep") for i in s.major_issues)
    assert "Who cut the power" in llm.prompts[0]              # the story's promises beside it
    assert "MUSIC" not in llm.prompts[0]                      # what is heard
    assert s.calls and s.calls[0]["label"] == "Hook and promise"
    assert "### The opening" in s.narrative                   # the scan is whole


def test_a_model_that_fails_leaves_the_scan_whole(tmp_path):
    p = _project(tmp_path)
    s = _section(p, llm=FakeModel("I liked it."))
    assert any("could not judge the hook" in f for f in s.findings)
    assert "### Pacing, in minutes" in s.narrative and "model's reading" not in s.narrative
    err = _section(p, llm=FakeModel("Error generating text: the server is down"))
    assert any("the server is down" in f for f in err.findings)


def test_the_model_tier_is_scored_with_a_fake_model():
    import score_hook_checks
    out = score_hook_checks.score_model(FakeModel("HOOK: YES — fine\nPROMISE: NONE\n"
                                                  "KEPT: YES — fine"))
    assert out["hook"]["right"] + out["hook"]["wrong"] > 0 and out["unread"] == 0


def test_a_saved_report_is_kept_apart_and_read_back(tmp_path):
    from src.ai import critique_parts
    s = _section(_project(tmp_path))
    stored = critique_parts.stored_sections([s])
    assert stored["sections"] == [] and stored["analysis_sections"][0]["report_type"] == \
        "hook_retention"
    back = critique_parts.section_from_dict(stored["analysis_sections"][0])
    assert back.report_type is AnalysisKind.HOOK and back.narrative == s.narrative


# ── On screen ──────────────────────────────────────────────────────────

def test_the_critique_offers_it_for_the_spoken_kinds_only(app, tmp_path):
    """And, since S.1, the lede and the kicker for an article."""
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    try:
        g.set_project(_project(tmp_path, "podcast"))
        assert AnalysisKind.HOOK in g.report_checkboxes
        assert g.hook_box.isChecked() and not g.hook_box.isHidden()
        assert "listener" in g.hook_box.toolTip() and g.hook_box.text() == "Hook && Retention"
        assert "Pacing in minutes" in g.report_checkboxes[ReportType.PACING].toolTip()
        g._select_no_reports()
        assert not g.hook_box.isChecked()
        g._select_all_reports()
        assert g.hook_box.isChecked()
        g.hook_box.setChecked(False)                         # set by hand: stays
        g.set_project(_project(tmp_path, "video_series"))
        assert not g.hook_box.isChecked() and AnalysisKind.HOOK in g.report_checkboxes
        # S.1 (the writer's answer to F.6 (b)): an article is offered the lede and the
        # kicker, unticked; was "hidden for Journalism" before.
        g.set_project(_project(tmp_path, "journalism"))
        assert AnalysisKind.HOOK in g.report_checkboxes and not g.hook_box.isHidden()
        assert not g.hook_box.isChecked() and g.hook_box.text() == "Lede && Kicker"
        assert "Genre-aware" in g.report_checkboxes[ReportType.PACING].toolTip()
        for kind in ("novel",):
            g.set_project(_project(tmp_path, kind))
            assert AnalysisKind.HOOK not in g.report_checkboxes and g.hook_box.isHidden()
            assert "Genre-aware" in g.report_checkboxes[ReportType.PACING].toolTip()
        g.set_project(_project(tmp_path, "podcast"))          # unticked at Novel's start: ticks
        assert g.hook_box.isChecked()
        from src.ui import kind_checks_ui
        assert AnalysisKind.HOOK in kind_checks_ui.chat_reports(g)
    finally:
        g.close()


def test_a_run_shows_its_tab(app, tmp_path):
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator
    from src.ai.critique_parts import run_in_parts
    from src.ui.grader_widget import GraderWidget
    p = _project(tmp_path)
    g = GraderWidget()
    try:
        g.set_project(p)
        ch = p.manuscript.chapters[0]
        report = run_in_parts(CritiqueOrchestrator(project=p),
                              [{"title": ch.title, "text": ch.content, "index": 0, "id": ch.id}],
                              [rt for rt, cb in g.report_checkboxes.items()
                               if rt is AnalysisKind.HOOK], "default", "")
        g._on_critique_finished(report)
        labels = [g.results_tabs.tabText(i) for i in range(g.results_tabs.count())]
        assert "Hook and retention" in labels
        html = g._report_tabs[AnalysisKind.HOOK][0].toHtml()
        assert "Pacing, in minutes" in html and "The opening" in html
    finally:
        g.close()


def test_the_outline_shows_each_scene_in_minutes_for_a_script_only(tmp_path):
    from src.ai import reverse_outline as ro
    from src.ui import hook_report_ui
    text = HOOKED + "\n***\n" + FLAT
    scenes = ro.outline(text)
    p = _project(tmp_path)
    assert hook_report_ui.scene_time(p, text, scenes[0]).startswith(" · 0:00–0:")
    assert "min" in hook_report_ui.scene_time(p, text, scenes[1])
    assert hook_report_ui.scene_time(_project(tmp_path, "novel"), text, scenes[0]) == ""
    assert hook_report_ui.scene_time(_project(tmp_path, "journalism"), text, scenes[0]) == ""


# ── Rule 11 ────────────────────────────────────────────────────────────

def test_a_novel_from_before_opens_shows_and_saves_unchanged(app, monkeypatch):
    """The format-1 project, opened in the Critique: the same ten report boxes,
    all ticked, no Hook box; saves byte for byte, nothing written beside it."""
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui.grader_widget import GraderWidget

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 27, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))
        first = path.read_bytes()
        before = sorted(f.name for f in d.iterdir())
        p = WriterProject.load_project(str(path))
        g = GraderWidget()
        g.set_project(p)
        assert list(g.report_checkboxes) == [
            ReportType.PACING, ReportType.VOICE, ReportType.TENSION, ReportType.PLOT,
            ReportType.DIALOG, ReportType.STYLE, ReportType.CANON, ReportType.GRAMMAR,
            ReportType.CHARACTER, ReportType.WORLDBUILDING]
        assert all(cb.isChecked() for cb in g.report_checkboxes.values())
        assert g.hook_box.isHidden() and not g.hook_box.isChecked()
        assert g.report_checkboxes[ReportType.PACING].toolTip() == \
            "Genre-aware sentence-rhythm analysis."
        g._select_all_reports()
        assert not g.hook_box.isChecked()
        g.close()
        text = p.manuscript.chapters[0].content or "One.\n\n\nTwo."
        assert hr.heard(p, text) == text                       # a bracket is a bracket
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert sorted(f.name for f in d.iterdir()) == before
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_the_kind_table_offers_it_to_the_spoken_kinds_only():
    assert pk.starts_on("podcast", "reports") == {"hook_retention"}
    assert pk.starts_on("video_series", "reports") == {"hook_retention"}
    for kind in ("novel", "editorial_series", "journalism"):
        assert pk.starts_on(kind, "reports") == frozenset()
    assert pk.CHECKS["novel"] == {"readiness": frozenset(), "style": frozenset(),
                                  "reports": frozenset(), "genre_figures": True,
                                  "style_on": frozenset()}
