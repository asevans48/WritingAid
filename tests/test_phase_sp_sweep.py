"""SP.8, the sweep for phase SP: each danger of speed.md has its test, each of
its rules was kept, and what the phase puts off or keeps in memory leaves the
files beside a project as they were without it.

Nothing here asserts a time (rule 9). No model; invented projects only."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"
BEFORE = TESTS / "fixtures" / "before_phase_j"
for _p in (str(ROOT / "scripts"), str(TESTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import measure_speed as ms  # noqa: E402
# The window of SP.3's test, and its reading of every file beside a project.
from test_read_cache import _beside, app, main_window  # noqa: E402,F401

SP_TESTS = ("test_measure_speed.py", "test_start_is_light.py", "test_read_cache.py",
            "test_after_typing.py", "test_chapter_opens.py", "test_index_after_open.py",
            "test_plot_shown_again.py", "test_revise_shown_again.py", "test_phase_sp_sweep.py",
            "test_waits_left.py")

# speed.md's dangers, and the tests that cover each.
DANGERS = {
    1: ("test_read_cache.py::test_a_save_is_seen_and_read_once",
        "test_read_cache.py::test_a_write_by_other_code_is_seen",
        "test_read_cache.py::test_a_write_the_files_time_does_not_show_is_seen",
        "test_read_cache.py::test_load_for_changing_never_trusts_the_time",
        "test_read_cache.py::test_another_process_is_seen",
        "test_read_cache.py::test_a_second_windows_stage_is_not_lost"),
    2: ("test_read_cache.py::test_a_view_cannot_be_changed",
        "test_read_cache.py::test_what_a_caller_is_given_to_change_is_its_own"),
    3: ("test_chapter_opens.py::test_a_reader_that_comes_early_sees_every_flag",
        "test_chapter_opens.py::test_every_reader_of_the_flags_is_known",
        "test_chapter_opens.py::test_the_marks_and_the_flags_are_the_same_in_the_end",
        "test_after_typing.py::test_words_typed_between_the_two_steps_of_a_review_start_it_again"),
    4: ("test_index_after_open.py::test_asked_at_once_it_gets_what_it_got",
        "test_index_after_open.py::test_the_index_built_later_is_the_one_a_rebuild_gives",
        "test_index_after_open.py::test_every_reader_goes_through_the_door"),
    5: ("test_index_after_open.py::test_another_project_opened_while_it_is_built",
        "test_index_after_open.py::test_another_subproject_opened_while_it_is_built",
        "test_index_after_open.py::test_the_window_closed_while_it_is_built",
        "test_chapter_opens.py::test_leaving_a_chapter_and_closing_with_paragraphs_left",
        "test_after_typing.py::test_a_chapter_left_or_closed_by_the_window_between_the_steps",
        "test_waits_left.py::test_another_project_opened_before_the_book_is_measured",
        "test_waits_left.py::test_prose_profile_gone_before_the_book_is_measured"),
    6: ("test_phase_sp_sweep.py::test_every_gc_collect_is_where_it_was",
        "test_phase_sp_sweep.py::test_the_phase_started_no_thread",
        "test_start_is_light.py::test_no_collection_while_a_library_is_read_on_a_worker"),
    7: ("test_start_is_light.py::test_a_library_that_is_not_there_is_not_loaded",
        "test_start_is_light.py::test_one_that_is_there_and_will_not_load_says_what_it_did",
        "test_start_is_light.py::test_main_looks_for_its_libraries_without_loading_them"),
    8: ("test_plot_shown_again.py::test_each_input_changed_draws_the_list_again_once",
        "test_plot_shown_again.py::test_the_theme_the_font_and_the_kind_are_inputs",
        "test_plot_shown_again.py::test_another_subproject_and_the_first_again",
        "test_plot_shown_again.py::test_a_link_made_and_a_linked_plot_changed_show",
        "test_revise_shown_again.py::test_each_result_changed_draws_the_grid_again_once"),
    9: ("test_phase_sp_sweep.py::test_no_test_of_the_phase_asserts_a_time",),
    10: ("test_measure_speed.py::test_the_two_kinds_of_text",
         "test_measure_speed.py::test_the_samples_are_the_sizes_the_plan_says"),
    11: ("test_phase_sp_sweep.py::test_the_script_sees_each_pause_and_not_only_the_total",
         "test_waits_left.py::test_the_turns_are_shortened_before_a_window_is_made"),
    12: ("test_phase_sp_sweep.py::test_the_later_sweeps_are_told_to_compare",),
    13: ("test_read_cache.py::test_every_file_beside_the_project_is_what_it_was_byte_for_byte",
         "test_phase_sp_sweep.py::test_the_files_are_the_same_with_nothing_kept_or_put_off"),
}


# ── Step 3: each danger has a test ────────────────────────────────────

def test_every_danger_is_covered_by_a_test_that_is_there():
    speed = (ROOT / "docs/publishing/speed.md").read_text(encoding="utf-8")
    listed = speed.split("## The dangers")[1].split("\n## ")[0]
    assert {int(n) for n in re.findall(r"^(\d+)\. \*\*", listed, re.M)} == set(DANGERS)
    there = {name: {n.name for n in ast.parse((TESTS / name).read_text(encoding="utf-8")).body
                    if isinstance(n, ast.FunctionDef)} for name in SP_TESTS}
    gone = [t for tests in DANGERS.values() for t in tests
            if t.split("::")[1] not in there[t.split("::")[0]]]
    assert gone == []


# ── Step 4: each rule was kept ────────────────────────────────────────

def test_every_gc_collect_is_where_it_was():
    """Rule 8, against the list SP.1 took before the phase changed anything."""
    kept = json.loads(ms.BASELINE.read_text(encoding="utf-8"))["gc_collect"]
    now = ms.collect_places()
    assert [p for p in kept if p not in now] == []
    assert len(now) >= len(kept)


# What the phase added to src/ (SP.2 to SP.10).
MODULES = ("src/utils/heavy_imports.py", "src/video_studio/backends/installed.py",
           "src/ui/video_studio/backend_answer.py", "src/data/read_cache.py",
           "src/utils/after_typing.py", "src/ui/first_check.py", "src/ai/retrieval/later.py",
           "src/ui/index_turns.py", "src/ui/plot/plot_stamp.py", "src/ui/plot/kept_words.py",
           "src/ui/scorecard_stamp.py", "src/ui/kept_words.py", "src/ui/feedback_stamp.py",
           "src/utils/fair_turns.py")


def test_the_phase_started_no_thread():
    """Danger 6: work put off is done on the window's own loop."""
    for name in MODULES:
        for node in ast.walk(ast.parse((ROOT / name).read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                called = ast.unparse(node.func).split(".")[-1]
                assert called not in ("Thread", "QThread", "ThreadPoolExecutor", "Timer",
                                      "run_background", "run_in_background"), (name, called)


def test_the_long_files_hold_call_lines_only():
    """Rule 11: none of the five long files gained a function or a class of
    the phase's but the two one-line ones SP.2 needed there."""
    added = {"src/ui/video_studio/studio_widget.py": ["showEvent"]}
    marks = re.compile(r"# .*\bSP\.\d")
    for name in ("src/ui/main_window.py", "src/ui/manuscript_editor.py",
                 "src/ui/enhanced_text_editor.py", "src/ui/video_studio/studio_widget.py",
                 "src/ui/plot/plot_manager.py"):
        text = (ROOT / name).read_text(encoding="utf-8")
        lines = text.splitlines()
        for node in ast.walk(ast.parse(text)):
            if not isinstance(node, ast.FunctionDef):
                continue
            own = [ln for ln in lines[node.lineno - 1:node.end_lineno] if marks.search(ln)]
            new = (marks.search(lines[node.lineno - 1]) or
                   (own and node.name in added.get(name, ())))
            if new:
                assert node.end_lineno - node.lineno <= 6, (name, node.name)


_TIMED = re.compile(r"perf_counter|monotonic|process_time|time\.time\(|elapsed|\btook\b"
                    r"|[\"'.]ms\b|_ms\b|\bseconds\b")


def test_no_test_of_the_phase_asserts_a_time():
    """Rule 9. (A wait that gives up at last, so that a fault does not hang the
    run, is not one.)"""
    gives_up = "time.monotonic() < end"
    found = []
    for name in SP_TESTS:
        for node in ast.walk(ast.parse((TESTS / name).read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Assert):
                continue
            said = ast.unparse(node.test)
            ordered = any(isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE))
                          for c in ast.walk(node.test) if isinstance(c, ast.Compare)
                          for op in c.ops)
            if ordered and said != gives_up and _TIMED.search(said):
                found.append(f"{name}:{node.lineno} {said}")
    assert found == []


# ── Dangers 11 and 12 ─────────────────────────────────────────────────

def test_the_script_sees_each_pause_and_not_only_the_total(app, monkeypatch):  # noqa: F811
    """Two long turns of the window among many short ones are two pauses."""
    from src.ui import background
    monkeypatch.setattr(background, "_RUNNING", set())
    now = [0.0]
    turns = iter([0.001, 0.030, 0.001, 0.012] + [0.0] * 2000)

    class Clock:
        perf_counter = staticmethod(lambda: now[0])

        @staticmethod
        def sleep(s):
            now[0] += s

    def turn(_app):
        now[0] += next(turns, 0.0)
    monkeypatch.setattr(ms, "time", Clock)
    monkeypatch.setattr(ms, "let_events_run", turn)
    got = ms.Run(app).watch(0.0, 1.0, False)
    assert got["pauses_8ms"] == 2 and len(got["pauses"]) == 2
    assert got["longest_ms"] == max(p[1] for p in got["pauses"])


def test_the_later_sweeps_are_told_to_compare():
    pieces = ROOT / "docs" / "publishing" / "pieces"
    for start in ("294-E.11-", "316-Z.18-"):
        brief = next(pieces.glob(start + "*.md")).read_text(encoding="utf-8")
        assert "scripts/measure_speed.py --compare" in brief
        assert "speed_baseline.json" in brief


# ── Step 5: nothing is stored differently ─────────────────────────────

def _nothing_kept_or_put_off(monkeypatch):
    """The app as it would be without what SP.3 to SP.9 keep in memory or do
    later: every file read again each time, a chapter checked before it is
    shown, the index built as the project opens, every card and grid drawn at
    each showing, every list worked out again."""
    from src.data import publishing_goal, read_cache
    from src.ui import feedback_stamp, first_check, index_turns, scorecard_stamp
    from src.ui.plot import plot_stamp
    from src.utils import after_typing, proofing
    monkeypatch.setattr(read_cache, "get", lambda path, read: read())
    monkeypatch.setattr(read_cache, "own", lambda path, read: read())
    monkeypatch.setattr(read_cache, "kept", lambda path: None)
    monkeypatch.setattr(after_typing.Kept, "get", lambda self, made_from, work: work())
    monkeypatch.setattr(proofing, "_readability", proofing._readability.__wrapped__)
    monkeypatch.setattr(publishing_goal, "_words_in", lambda text: len(text.split()))
    monkeypatch.setattr(plot_stamp, "of", lambda *a, **k: None)
    monkeypatch.setattr(scorecard_stamp, "of", lambda *a, **k: None)
    monkeypatch.setattr(feedback_stamp, "of", lambda *a, **k: None)
    monkeypatch.setattr(first_check, "redraw",
                        lambda editor: editor.writing_highlighter.rehighlight())
    ran = []

    def open_chapter(editor):
        ran.append("a chapter checked at once")
        editor.do_initial_check()
    monkeypatch.setattr(first_check, "open_chapter", open_chapter)
    start = index_turns.start

    def at_once(window, rag):
        start(window, rag)
        ran.append("an index built at once")
        assert window._rag_system is not None            # through the door: it is finished
    monkeypatch.setattr(index_turns, "start", at_once)
    return ran


def _walk(app, win, path, monkeypatch):  # noqa: F811
    """Open, three chapters, type, pause, every screen the phase touched,
    another subproject and back, save, close; every file beside the project
    after each."""
    from PyQt6.QtGui import QCloseEvent
    from src.models.project import WriterProject
    from src.ui import background, screen_groups

    def quiet():
        for _ in range(3):
            app.processEvents()
            background.wait_all(10000)
        app.processEvents()
    after = {}

    def look(when):
        quiet()
        after[when] = _beside(path)
    win.current_project = p = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    look("opened")
    ids = [c.id for c in p.manuscript.chapters][:3]
    for n, cid in enumerate(ids):
        win.manuscript_editor.open_chapter(cid)
        quiet()
        if n == 1:
            editor = win.manuscript_editor.current_chapter_editor.editor
            editor.textCursor().insertText("The lamp was out again. ")
            quiet()
    look("three chapters, typed")
    for widget in (win.story_planning_widget, win.grader_widget, win.agent_manager,
                   win.grader_widget, win.story_planning_widget, win.manuscript_editor):
        screen_groups.show(win, widget)
        quiet()
    look("Plot, Revise and Publish shown")
    other = ms._another_subproject(p)
    if other is not None:
        win.manuscript_editor.switch_subproject(other)
        quiet()
        win.manuscript_editor.switch_subproject(None)
        look("another subproject and back")
    win._save_project()
    look("saved")
    monkeypatch.setattr(win.window_manager, "get_secondary_windows", lambda: [])
    win.closeEvent(QCloseEvent())
    look("closed")
    return after


def _copy(name, folder):
    if name in ("small", "hybrid sample"):
        import speed_samples
        return speed_samples.build("hybrid" if name != "small" else name, folder)
    shutil.copytree(BEFORE / name, folder)
    return next(folder.glob("*.writerproj"))


def _another_window(app):  # noqa: F811
    from src.ui.main_window import MainWindow
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    return win


@pytest.mark.parametrize("name", ["small", "hybrid sample", "novel_plain", "novel_novellas",
                                  "podcast", "hybrid"])
def test_the_files_are_the_same_with_nothing_kept_or_put_off(app, main_window, tmp_path,  # noqa: F811
                                                             monkeypatch, name):
    """Danger 13. (The small sample is held to the code before SP.3 as well,
    in ``test_read_cache.py``.)"""
    with monkeypatch.context() as m:
        now = _walk(app, main_window, _copy(name, tmp_path / "now"), m)
    with monkeypatch.context() as m:
        ran = _nothing_kept_or_put_off(m)
        other = _another_window(app)
        then = _walk(app, other, _copy(name, tmp_path / "then"), m)
        other.hide()
        other.deleteLater()
    assert {"a chapter checked at once", "an index built at once"} <= set(ran)
    assert list(now) == list(then)
    # Not two empty folders: Revise checked the book, and what was typed is saved.
    assert any(file.endswith(".readiness.json") for file in now["closed"])
    assert any("The lamp was out again." in text for text in now["closed"].values())
    for when in then:
        assert sorted(now[when]) == sorted(then[when]), when
        for file in then[when]:
            assert now[when][file] == then[when][file], (when, file)
