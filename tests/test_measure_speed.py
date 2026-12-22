"""SP.1, the measuring script (``scripts/measure_speed.py``) and its samples.

Nothing here asserts a time (speed.md, rule 9): the samples, the counter, what
the script refuses, and that its steps run and count."""

from __future__ import annotations

import contextlib
import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import measure_speed as ms  # noqa: E402
import speed_samples as samples  # noqa: E402


def _bytes(folder):
    return {str(p.relative_to(folder)): p.read_bytes()
            for p in sorted(folder.rglob("*")) if p.is_file()}


# ── The samples ────────────────────────────────────────────────────────

@pytest.mark.parametrize("name", list(samples.SAMPLES))
def test_a_sample_is_the_same_bytes_on_two_builds(name, tmp_path):
    samples.build(name, tmp_path / "one")
    samples.build(name, tmp_path / "two")
    one, two = _bytes(tmp_path / "one"), _bytes(tmp_path / "two")
    assert list(one) == list(two)
    assert [n for n in one if one[n] != two[n]] == []
    assert not any("backup_" in n for n in one)


def test_the_samples_are_the_sizes_the_plan_says(tmp_path):
    from src.models import subproject_plots
    from src.models.project import WriterProject
    got = {}
    for name in samples.SAMPLES:
        project = WriterProject.load_project(str(samples.build(name, tmp_path / name)))
        got[name] = (project, samples.sizes(project))
    for name in ("large", "large_ordinary"):
        size = got[name][1]
        assert (size["chapters"], size["people"], size["events"]) == (40, 60, 80)
        assert 200_000 <= size["words"] < 201_000
    assert (got["small"][1]["chapters"], got["small"][1]["words"]) == (3, 1800)
    assert got["long_chapter"][1]["chapters"] == 1
    assert 20_000 <= got["long_chapter"][1]["words"] < 20_050
    hybrid = got["hybrid"][0]
    assert len(hybrid.subprojects) == 2
    plots = [subproject_plots.plot_of(hybrid, s) for s in
             (None, *(sp.id for sp in hybrid.subprojects))]
    assert len({id(p) for p in plots}) == 3                     # each its own
    assert all(p.freytag_pyramid.events for p in plots)


def test_the_two_kinds_of_text():
    import random
    rng = random.Random(1)
    plain = samples.random_text(3000, rng)
    assert "?" not in plain and "“" not in plain                # the worst case SP.4 is about
    people = samples.names(60)
    assert len(set(people)) == 60
    told = samples.ordinary_text(3000, people, rng)
    assert "?" in told and "“" in told and any(p in told for p in people)
    assert len(set(samples.sentence(people, rng) for _ in range(400))) > 300


# ── count_calls ────────────────────────────────────────────────────────

class _Module:
    @staticmethod
    def load(path, default=None):
        if path == "bad":
            raise ValueError(path)
        return path


class _Base:
    def __init__(self, n=0):
        self.n = n


class _Card(_Base):
    pass


def _a_reader(path):
    return _Module.load(path)


def test_count_calls_counts_names_the_caller_and_sorts_by_key():
    before = vars(_Module)["load"]
    with ms.count_calls(_Module, "load", key=lambda path, **_k: path) as calls:
        assert _a_reader("a") == "a"
        assert _a_reader("b") == "b"
        _Module.load("a", default=1)
    assert calls.total == 3
    assert calls.by_caller[f"{__name__}._a_reader"] == 2
    assert calls.by_key == {"a": 2, "b": 1}
    assert calls.by_key_caller[("b", f"{__name__}._a_reader")] == 1
    assert vars(_Module)["load"] is before
    _a_reader("a")
    assert calls.total == 3                                     # over: no longer counting


def test_count_calls_puts_the_function_back_after_an_error():
    before = vars(_Module)["load"]
    with pytest.raises(ValueError):
        with ms.count_calls(_Module, "load") as calls:
            _a_reader("bad")
    assert calls.total == 1                                     # the call that failed counts
    assert vars(_Module)["load"] is before


def test_count_calls_on_a_class_counts_the_ones_built_and_leaves_it_a_class():
    here = sys.modules[__name__]
    with ms.count_calls(here, "_Card") as calls:
        card = _Card(3)
        assert isinstance(card, _Card) and card.n == 3
        _Base()
    assert calls.total == 1
    assert "__init__" not in vars(_Card)                        # it had none of its own


def test_count_calls_passes_over_the_modules_it_is_told_to(tmp_path):
    from src.data import readiness_state, safe_store
    path = tmp_path / "x.json"
    with ms.count_calls(safe_store, "load", skip=(__name__,)) as calls:
        safe_store.load(path, {})
    assert f"{__name__}" not in "".join(calls.by_caller)
    assert readiness_state.__name__ in ms._PLUMBING


# ── What it refuses ────────────────────────────────────────────────────

def test_it_refuses_a_home_that_is_not_a_scratch_one(tmp_path, monkeypatch):
    import pwd
    import tempfile
    own = pwd.getpwuid(os.getuid()).pw_dir
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    for home in ("", own, str(Path(own) / "Documents"), str(ROOT), "/"):
        with pytest.raises(SystemExit) as said:
            ms.check_home(home)
        assert "not a scratch home" in str(said.value)
    (tmp_path / "home").mkdir()
    assert ms.check_home(str(tmp_path / "home")) == (tmp_path / "home").resolve()


def test_a_run_gets_its_own_home_settings_and_no_key(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("HF_TOKEN", "x")
    env = ms._environment(tmp_path)
    assert env["HOME"] == str(tmp_path) and env["QT_QPA_PLATFORM"] == "offscreen"
    assert env["WRITINGAID_SCRATCH_SETTINGS"].startswith(str(tmp_path))
    assert env["WRITINGAID_NO_KEYCHAIN"] == "1"
    assert not {"ANTHROPIC_API_KEY", "HF_TOKEN"} & set(env)


ME = 900
QUIET = [(1, 0, "/sbin/launchd"), (800, 1, "-zsh"), (ME, 800, "python scripts/measure_speed.py"),
         (901, ME, "python scripts/measure_speed.py --child window"),
         (700, 1, "python main.py"), (701, 700, "java -cp languagetool-server.jar")]


def test_it_will_not_start_while_something_else_runs():
    ms.stop_if_busy(QUIET, ME)                   # its own, and the writer's app's LanguageTool
    for command, word in (
            ("venv/bin/python -m pytest -q -n 4", "a test run"),
            ("venv/bin/python scripts/screen_harness.py --out x", "the harness"),
            ("python -m mlx_lm.server --model m", "a model"),
            ("venv/bin/python scripts/measure_talk.py", "a model"),
            ("java -cp languagetool-server.jar", "LanguageTool")):
        with pytest.raises(SystemExit) as said:
            ms.stop_if_busy(QUIET + [(950, 1, command)], ME)
        assert word in str(said.value)


def test_the_shell_that_started_it_is_not_a_test_run():
    rows = [(800, 1, "zsh -c 'python -m pytest; python scripts/measure_speed.py'"),
            (ME, 800, "python scripts/measure_speed.py")]
    assert ms.what_is_running(rows, ME) == []


# ── The figures ────────────────────────────────────────────────────────

def _row(n):
    return {"median": n, "low": n, "high": n}


def test_compare_lists_a_figure_a_fifth_worse_and_not_one_a_tenth_worse():
    before = {"large": {"plot_again.ms": _row(100), "revise_again.ms": _row(100),
                        "publish_again.ms": _row(100), "studio_again.ms": _row(1),
                        "chapter_another.results_parsed": _row(1), "write_again.cpu_ms": _row(10)}}
    now = {"large": {"plot_again.ms": _row(121), "revise_again.ms": _row(110),
                     "publish_again.ms": _row(40), "studio_again.ms": _row(1.5),
                     "chapter_another.results_parsed": _row(6), "write_again.cpu_ms": _row(90)},
           "another": {"plot_again.ms": _row(999)}}
    lines = ms.compare(now, before)
    assert len(lines) == 2
    assert any("plot_again.ms" in line and "100 → 121" in line for line in lines)
    assert any("results_parsed: 1 → 6" in line for line in lines)


def test_a_tabs_figures_are_set_beside_the_ones_that_were_its_own():
    """Found in SP.8: what was kept as the Companion tab was the Feedback tab."""
    before = {"large": {"companion_again.ms": _row(400), "feedback_again.ms": _row(10)}}
    now = {"large": {"tab_feedback_again.ms": _row(410), "tab_companion_again.ms": _row(30),
                     "tab_chat_again.ms": _row(50)}}
    assert ms.compare(now, before) == ["large tab_companion_again.ms: 10 → 30 (+200%)"]
    assert ms.compare(now, {"large": dict(now["large"])}) == []
    assert set(ms.CALLED) <= set(ms.TITLES)


def test_compare_leaves_out_what_two_runs_of_the_same_code_differ_by():
    before = {"large": {"world_again.ms": {"median": 100, "low": 80, "high": 130},
                        "visuals_again.ms": _row(9), "revise_open.results_parsed": _row(3)}}
    now = {"large": {"world_again.ms": _row(125),               # within the runs kept
                     "visuals_again.ms": _row(12),              # 3 ms
                     "revise_open.results_parsed": _row(4)}}    # one reading
    assert ms.compare(now, before) == []
    now["large"]["world_again.ms"] = _row(131)
    assert len(ms.compare(now, before)) == 1


def test_a_count_that_was_nought_and_is_not_now_is_listed():
    before = {"large": {"plot_again.ms": _row(100)}}
    now = {"large": {"plot_again.ms": _row(100), "plot_again.plot_cards_built": _row(80)}}
    assert ms.compare(now, before) == ["large plot_again.plot_cards_built: 0 → 80"]


def test_summarise_gives_the_median_and_both_ends():
    runs = [{"figures": {"plot_again": {"ms": v, "plot_cards_built": 0, "note": "x"}}}
            for v in (5, 1, 9)]
    assert ms.summarise(runs) == {"plot_again.ms": {"median": 5, "low": 1, "high": 9}}


def test_the_whole_walk_is_its_steps_added_up():
    one = {"figures": {step: {"ms": 10.0} for step in ms.WALK}}
    assert ms.summarise([one])["whole_walk.ms"]["median"] == 10.0 * len(ms.WALK)
    assert set(ms.WALK) <= set(ms.TITLES)
    short = {"figures": {"plot_open": {"ms": 1.0}}}             # one chapter: no walk
    assert "whole_walk.ms" not in ms.summarise([short])


def test_the_baseline_is_never_replaced(tmp_path):
    path = tmp_path / "speed_baseline.json"
    result = {"small": {"figures": {"plot_again.ms": _row(5)}, "who": {}, "failed": {}}}
    with pytest.raises(SystemExit):
        ms.record(result, "SP.2", 5, path)                      # nothing to set it beside
    ms.record(result, "baseline", 5, path)
    with pytest.raises(SystemExit):
        ms.record(result, "baseline", 5, path)
    faster = {"small": {"figures": {"plot_again.ms": _row(1)}, "who": {}, "failed": {}}}
    ms.record(faster, "SP.7", 5, path)
    kept = json.loads(path.read_text(encoding="utf-8"))
    assert kept["samples"]["small"]["figures"]["plot_again.ms"]["median"] == 5
    assert kept["after"]["SP.7"]["samples"]["small"]["figures"]["plot_again.ms"]["median"] == 1


def test_the_kept_baseline_has_every_sample_target_and_collect():
    kept = json.loads(ms.BASELINE.read_text(encoding="utf-8"))
    assert set(kept["samples"]) == set(samples.SAMPLES) - {ms.CHANGED_TO}     # SP.12's: below
    assert kept["runs"] >= 5
    named = {(t["sample"], t["figure"]) for t in kept["targets"]}
    assert named == {(s, f) for _w, s, f, _m, _p in ms.TARGETS}
    later = {("large", f"tab_feedback_{f}") for f in ("first.ms", "again.ms", "after.longest_ms")}
    assert later <= named                                # SP.9's: first timed by SP.8
    new = {("large", f) for f in ("after_revise.pauses_50ms", "start_prose.ms")}
    assert new <= named                                  # SP.10's: timed before it and after
    change = {(ms.CHANGED_TO, f) for f in ("change_open.ms", "change_after.longest_ms")}
    assert change <= named                               # SP.12's: timed before it and after
    asked = {("large", f) for f in ("start_search.ms", "start_search_edited.ms")}
    assert asked <= named                                # SP.10's steps 5 and 6, the same
    prose = {("large", f) for f in ("prose_whole.longest_ms", "prose_whole.peak_over_mb",
                                    "prose_whole_stopped.stop_ms")}
    assert prose <= named                                # PC.4's: timed before it and after
    for sample, figure in named | set(ms.NO_WORSE):
        where = (kept["after"]["PC.4 before"] if (sample, figure) in prose else
                 kept["after"]["SP.12 before"] if (sample, figure) in change else
                 kept["after"]["SP.10b before"] if (sample, figure) in asked else
                 kept["after"]["SP.8"] if (sample, figure) in later else
                 kept["after"]["SP.10 before"] if (sample, figure) in new else kept)
        assert set(where["samples"][sample]["figures"][figure]) == {"median", "low", "high"}
    # speed.md's rule 8: no gc.collect() goes. One that moved is listed where it is now.
    assert len(kept["gc_collect"]) >= 10
    assert len(ms.collect_places()) >= len(kept["gc_collect"])
    import pwd
    assert pwd.getpwuid(os.getuid()).pw_dir not in ms.BASELINE.read_text(encoding="utf-8")


# ── The steps themselves ───────────────────────────────────────────────

@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    from src.ai import word_suggest
    from src.ui.main_window import MainWindow
    from src.utils.proofing import LanguageToolEngine
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: QMessageBox.StandardButton.No))
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    monkeypatch.setattr(word_suggest, "get_llm", lambda: None)
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    style, tips = app.styleSheet(), QToolTip.palette()
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    yield win
    with contextlib.suppress(Exception):
        win._autosave_timer.stop()
    from src.ui import background
    background.wait_all(10000)
    if win.find_dialog is not None:
        win.find_dialog.close()
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def test_the_steps_run_to_the_end_and_give_every_counted_figure(app, main_window, tmp_path):
    from src.data import readiness_state, safe_store
    path = samples.build("small", tmp_path / "small")
    (tmp_path / "out").mkdir()
    real = safe_store.load, safe_store.save, readiness_state.load
    shown = {}

    class Looking(ms.Run):
        def step(self, name, work):
            got = super().step(name, work)
            if name.startswith("tab_"):
                panel = main_window.manuscript_editor.current_chapter_editor.right_panel
                shown[name] = panel.tabText(panel.currentIndex()).split(" ")[0].lower()
            return got
    with contextlib.ExitStack() as stack:
        run = Looking(app, ms.Counters(stack), after_s=0.2, still_s=0.1, most_s=5.0)
        ms.drive(run, main_window, path, tmp_path / "out")
        ms._start_waits(run, main_window, settle_s=0.1)      # SP.10's, of the other process
    assert run.failed == {}
    # Each step shows the tab it names (until SP.8 they asked by number, and
    # "companion" was the Feedback tab).
    assert len(shown) == 9 and all(
        {"companion": "feedback"}.get(name.split("_")[1], name.split("_")[1]) == tab
        for name, tab in shown.items())                      # E.4: the Companion is in Feedback
    own_process = {"code_loaded", "window_built", "window_shown", "whole_walk"}
    waits = {"start_chapter", "start_prose", "start_prose_after", "start_search_edited"}
    wanted = [s for s, _ in ms.STEPS if s in waits or (
        s not in own_process and not s.startswith(("start_", "change_", "prose_whole")))]
    # change_: test_changing_projects; prose_whole: only with --prose (PC.4)
    assert [s for s in wanted if s not in run.figures] == []
    for step in wanted:
        assert set(ms.COUNTED) <= set(run.figures[step])
    figures = run.figures
    # Each counter sees what it is there to see (what is there today: later
    # pieces lower these, so only that something was counted is asked).
    assert figures["chapter_first"]["paragraphs_highlighted"] > 0
    assert figures["plot_first"]["plot_cards_built"] + figures["project_into_window"][
        "plot_cards_built"] > 0
    assert sum(f["results_asked"] for f in figures.values()) > 0
    assert figures["keys_middle"]["keys"] == 200 and figures["keys_start"]["keys"] == 60
    assert any("src." in who for who in run.who["chapter_first"]["paragraphs_highlighted"])
    assert (tmp_path / "out" / "whole manuscript.docx").stat().st_size > 0
    # The counters are gone again.
    assert (safe_store.load, safe_store.save, readiness_state.load) == real


def test_a_step_that_fails_is_said_and_the_rest_go_on(app):
    run = ms.Run(app)
    assert run.step("plot_first", lambda: 1 / 0) is None
    run.step("plot_again", lambda: None)
    assert "ZeroDivisionError" in run.failed["plot_first"]
    assert "plot_again" in run.figures and "plot_first" not in run.figures
    with pytest.raises(KeyError):
        run.step("no such step", lambda: None)


def test_every_target_names_a_step_and_a_figure():
    for _what, sample, figure, _most, piece in ms.TARGETS:
        step, name = figure.split(".")
        assert sample in samples.SAMPLES and step in ms.TITLES and piece.startswith(("SP.", "PC."))   # PC.4: Prose Profile's whole


def test_no_test_here_asserts_a_time():
    text = Path(__file__).read_text(encoding="utf-8")
    lines = [ln for ln in text.splitlines() if ln.strip().startswith("assert")
             and "run.figures" in ln and ('"ms"]' in ln or "_ms" in ln)]
    assert lines == []


def test_a_comparison_says_how_the_record_it_is_set_beside_was_made():
    """SP.18: the test round of 21 Dec set a run without ``--kept-full``
    beside SP.16, made with it, and took the measuring for the app."""
    assert "NOT ALIKE" in ms.made_how("SP.16", {"kept_full": True}, False)
    assert "NOT ALIKE" not in ms.made_how("SP.16", {"kept_full": True}, True)
    assert "NOT ALIKE" not in ms.made_how("SP.18 before", {"kept_full": False}, False)
    assert "not noted" in ms.made_how("SP.10b", {}, True)


def test_a_record_says_whether_it_was_made_with_kept_work(tmp_path, monkeypatch):
    path = tmp_path / "baseline.json"
    result = {"small": {"what": {}, "results_file_bytes": 0, "figures": {}, "who": {}}}
    ms.record(result, "baseline", 5, path)
    monkeypatch.setattr(ms, "CARRY", [True])
    ms.record(result, "SP.18", 5, path)
    monkeypatch.setattr(ms, "CARRY", [])
    ms.record(result, "SP.18 plain", 5, path)
    after = json.loads(path.read_text(encoding="utf-8"))["after"]
    assert after["SP.18"]["kept_full"] is True and after["SP.18 plain"]["kept_full"] is False
