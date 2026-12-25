"""E.9: fewer standing words (``quiet``, and ``write_frame.GoalFoot``'s link).
A sentence taken off the screen is the tooltip of the thing it explains, word
for word; what warns or says whose words these are stays. Invented text."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
for folder in ("tests", "scripts"):
    sys.path.insert(0, str(ROOT / folder))

from PyQt6.QtCore import QPoint, Qt  # noqa: E402
from PyQt6.QtGui import QTextCursor  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402

from test_panel_every_screen import (_ce, _close_chapter, _gone, _no_boxes, _settle, _window, app,  # noqa: E402,F401
                                     window)
from src.ui import layout_words as words, quiet, ui_kit, write_frame  # noqa: E402

NOTE = "Plan your chapter here. Planning data is NOT exported with your manuscript."


@pytest.fixture(autouse=True)
def _status_shut():
    ui_kit._settings().remove(quiet.KEY)
    yield
    ui_kit._settings().remove(quiet.KEY)


def _part(app, window):  # noqa: F811
    window.manuscript_editor.open_chapter("c2")
    _settle(app)
    return _ce(window)


# ── The list ───────────────────────────────────────────────────────────

def test_the_hint_heads_the_lists_tooltip(app, window):  # noqa: F811
    me = window.manuscript_editor
    assert not me.hint_label.isVisible()
    assert me.manuscript_tree.toolTip().split("\n")[0] == me.hint_label.text() == words.LIST_HINT
    assert "drag a chapter" in me.manuscript_tree.toolTip()          # what it said before is there


def test_the_hint_follows_the_kind(app, window, tmp_path):  # noqa: F811
    import layout_capabilities as lc
    from src.models import project_kind as pk
    before = window.current_project
    try:
        p = lc.open_sample(window, tmp_path / "hybrid")
        lc.open_part(window, next(s.id for s in p.subprojects if pk.kind_of(p, s.id) == "podcast"))
        assert window.manuscript_editor.manuscript_tree.toolTip().startswith("Right-click episode for")
    finally:
        window.current_project = before
        window._load_project_into_ui()
        _settle(app)


def test_the_daily_target_is_a_link_until_one_is_set(app, monkeypatch):  # noqa: F811
    from src.data import writing_habit as wh
    asked = []
    monkeypatch.setattr(wh, "goals", lambda: (0, 0))
    monkeypatch.setattr(write_frame.GoalFoot, "set_target", lambda self: asked.append(1))
    foot = write_frame.GoalFoot()
    foot.show()
    app.processEvents()
    assert foot.link.isVisible() and foot.link.text() == "Set a daily target…"
    assert not (foot.figure.isVisible() or foot.what.isVisible() or foot.bar.isVisible())
    assert "Set one in Settings ▸ Writing Tools, or click here." in foot.toolTip()
    assert "the new words you aim for each day" in foot.toolTip()
    link_high = foot.sizeHint().height()
    QTest.mouseClick(foot, Qt.MouseButton.LeftButton)
    QTest.keyClick(foot, Qt.Key.Key_Return)
    assert asked == [1, 1] and foot.focusPolicy() & Qt.FocusPolicy.TabFocus
    monkeypatch.setattr(wh, "goals", lambda: (1000, 0))
    foot.refresh()
    app.processEvents()
    assert not foot.link.isVisible() and foot.bar.isVisible() and foot.figure.text().endswith("/ 1,000 words")
    assert foot.sizeHint().height() > link_high
    foot.close()


# ── The status line ────────────────────────────────────────────────────

def test_one_text_says_the_count_and_the_total_and_follows_typing(app, window):  # noqa: F811
    ce = _part(app, window)
    me, line = window.manuscript_editor, ce.status_line
    ce.editor.setPlainText("One two three")
    _settle(app)
    total = me.total_word_count_label.text().removeprefix("Total: ")
    assert line.isVisible() and line.text() == f"3 words · {total} in all"
    assert not any(w.isVisible() for w in (ce.word_count_label, me.total_word_count_label,
                                           ce.readability_label, ce.grammar_status_label))
    ce.editor.setPlainText("One")
    assert line.text().startswith("1 word · ")
    ce.editor.moveCursor(QTextCursor.MoveOperation.End)
    QTest.keyClicks(ce.editor, " two")
    assert line.text().startswith("2 words · ")


def test_a_selection_is_counted_while_there_is_one(app, window):  # noqa: F811
    ce = _part(app, window)
    ce.editor.setPlainText("One two three four")
    cur = ce.editor.textCursor()
    cur.setPosition(0)
    cur.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
    ce.editor.setTextCursor(cur)
    assert ce.status_line.text().startswith("2 words selected · ")
    cur.clearSelection()
    ce.editor.setTextCursor(cur)
    assert ce.status_line.text().startswith("4 words · ")


def test_a_click_opens_the_rest_and_it_is_remembered(app, window):  # noqa: F811
    ce = _part(app, window)
    line, rest = ce.status_line, (ce.readability_label, ce.grammar_status_label)
    assert words.STATUS_SHOW in line.toolTip()
    QTest.mouseClick(line, Qt.MouseButton.LeftButton, pos=QPoint(4, 4))
    assert all(w.isVisible() for w in rest) and quiet.is_open() and line.isVisible()
    assert words.STATUS_HIDE in line.toolTip()
    window.manuscript_editor.open_chapter("c1")                     # the next part has it open
    _settle(app)
    ce = _ce(window)
    assert ce.readability_label.isVisible()
    assert ce.status_line.focusPolicy() & Qt.FocusPolicy.TabFocus and ce.status_line.accessibleName()
    QTest.keyClick(ce.status_line, Qt.Key.Key_Space)
    assert not ce.readability_label.isVisible() and not quiet.is_open()


def test_with_no_part_open_the_total_is_in_the_top_row(app, window):  # noqa: F811
    me = window.manuscript_editor
    _part(app, window)
    assert not me.total_word_count_label.isVisible()
    _close_chapter(app, window)
    assert me.total_word_count_label.isVisibleTo(me)
    _part(app, window)
    assert not me.total_word_count_label.isVisible() and "in all" in _ce(window).status_line.text()


def test_a_timed_kind_has_its_minutes(app):  # noqa: F811
    class Said:
        def __init__(self, t): self.t = t

        def text(self): return self.t

    class Ce:
        status_line, _total_said = ui_kit.ElidedLabel(), "Total: 3,000 · about 20 min"
        word_count_label = Said("Words: 1500 · about 10 min · target 18–25 min")

        class editor:
            @staticmethod
            def textCursor():
                return QTextCursor()
    quiet.count(Ce)
    assert Ce.status_line.text() == ("1,500 words · about 10 min · target 18–25 min · 3,000 in all · "
                                   "about 20 min")


def test_if_the_line_cannot_be_made_the_old_one_stays(app, window, monkeypatch, capsys):  # noqa: F811
    def fail(_ce):
        raise RuntimeError("no line")
    monkeypatch.setattr(quiet, "StatusLine", fail)
    window.manuscript_editor.open_chapter("c1")
    _settle(app)
    ce = _ce(window)
    assert ce.status_line is None and ce.word_count_label.isVisible() and ce.readability_label.isVisible()
    assert window.manuscript_editor.total_word_count_label.isVisible()
    ce.editor.insertPlainText("More. ")
    assert "[quiet] status line: no line" in capsys.readouterr().out
    monkeypatch.undo()


# ── The Planner and the chat ───────────────────────────────────────────

def test_the_planners_note_shows_for_an_empty_plan_only(app, window):  # noqa: F811
    ce = _part(app, window)
    planner, tabs = ce.planner_widget, ce.right_panel
    assert planner.info_label.text() == NOTE == tabs.tabToolTip(tabs.indexOf(planner))
    planner.set_planning_data({})
    assert quiet.plan_is_empty(planner) and not planner.info_label.isHidden()
    planner.description_editor.setPlainText("Mara finds the boat.")
    assert planner.info_label.isHidden()
    planner.description_editor.setPlainText("  ")
    assert not planner.info_label.isHidden()
    planner.set_planning_data({"events": [{"text": "The storm"}]})
    assert planner.info_label.isHidden()
    planner.set_planning_data({"notes": [{"id": "n", "name": "General", "entries": []}]})
    assert not planner.info_label.isHidden()
    planner.set_planning_data({})


def test_the_modes_two_lines_are_the_choosers_tooltip(app, window):  # noqa: F811
    from src.ui.chat_widget import CHAT_MODE_INFO, ChatMode
    chat = window.chat_widget
    first = chat.mode_combo.currentIndex()
    try:
        for i in range(chat.mode_combo.count()):
            chat.mode_combo.setCurrentIndex(i)
            info = CHAT_MODE_INFO[chat._current_mode]
            both = f"Was “{info['was']}”\n{info['subtitle']}\n{info['description']}"
            assert chat.mode_combo.toolTip() == both == chat.mode_combo.itemData(i, Qt.ItemDataRole.ToolTipRole)
            assert chat.subtitle.isHidden()
            # Whose words an interview's answers are is never put away.
            assert chat.mode_description.isHidden() == (chat._current_mode != ChatMode.INTERVIEW)
            assert chat.mode_description.text() == info["description"]
    finally:
        chat.mode_combo.setCurrentIndex(first)


# ── It fits ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("theme", ["light", "nocturne"])
@pytest.mark.parametrize("scale", ["1", "1.5"])
def test_the_line_is_elided_and_not_cut_at_the_small_size(theme, scale):
    """In a process of its own: the theme and the scale are the process's."""
    code = """
import json, sys, tempfile
sys.path[:0] = ['tests', 'scripts']
import conftest
from pathlib import Path
import layout_capabilities as lc
from PyQt6.QtWidgets import QApplication
from src.ui import quiet
with lc.main_window() as win:
    lc.open_sample(win, Path(tempfile.mkdtemp()) / 'h')
    win.resize(1024, 600)
    ce = win.manuscript_editor.current_chapter_editor
    out = []
    for panel in (False, True):
        if panel:
            ce._show_right_panel(ce.planner_widget)
        for _ in range(2):
            quiet.toggle(ce)
            for _ in range(4): QApplication.processEvents()
            parts = [w for w in (ce.status_line, ce.readability_label, ce.grammar_status_label) if w.isVisible()]
            boxes = [w.geometry() for w in parts + [ce.toggle_planner_btn]]
            out.append([len(parts), all(a.right() < b.left() for a, b in zip(boxes, boxes[1:])),
                        ce.status_line.height() >= ce.status_line.fontMetrics().height(),
                        (not ce.status_line.is_cut()) or ce.status_line.toolTip().startswith(ce.status_line.text())])
    print('GOT' + json.dumps(out))
    sys.stdout.flush()
    import os; os._exit(0)
"""
    env = {**os.environ, "WRITINGAID_THEME": theme, "QT_SCALE_FACTOR": scale, "PYTHONPATH": str(ROOT)}
    env.pop("WRITINGAID_SCRATCH_SETTINGS", None)
    run = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True,
                         timeout=180)
    line = next((x for x in run.stdout.splitlines() if x.startswith("GOT")), "")
    assert line, run.stderr[-2000:]
    assert json.loads(line[3:]) == [[3, True, True, True], [1, True, True, True]] * 2


# ── Every line of the list ─────────────────────────────────────────────

def test_every_capability_line_of_this_piece_names_a_test():
    data = json.loads((ROOT / "tests/data/layout_capabilities.json").read_text(encoding="utf-8"))
    lines = [x for x in data["lines"] if x["piece"] == "E.9"]
    assert len(lines) == 8
    for x in lines:
        name = x["test"].partition("::")[2]
        assert x["test"].startswith("tests/test_quiet.py::") and name in globals(), x["id"]
