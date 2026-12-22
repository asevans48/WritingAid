"""B.6: the offer of a video series and its preview (subproject_studios.md,
*A video series from today's Studio*). Written before the code.

On copies of B.1's from-before projects (tests/fixtures/before_phase_b):
``novel_studio`` (a Novel whose Studio has cards tied to three chapters, one
tied to none and a chapter's own video), ``hybrid_studio`` (a Novel with two
novellas and a podcast, cards tied to parts of each) and
``novel_no_studio`` (no Studio). No model, no ffmpeg, no video backend; no
full SettingsDialog; the app is never started."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import safe_store, studio_series as ss  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models import subproject_studios as sps  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.ui import studio_own_ui as own  # noqa: E402
from src.ui import studio_series_ui as series  # noqa: E402
from src.ui import studio_words as words  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
FALL = "c813eea4"          # f1, f2: cards b2, b3; a deck on f1
RETURN = "8f435532"        # r1: card b4
TALK = "de8f27d6"          # e1: card b5 and its own video


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    series._HIDDEN.clear()
    yield
    safe_store._reset_for_tests()
    series._HIDDEN.clear()


def _copy(tmp_path, name="novel_studio"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _saved_once(tmp_path, name="novel_studio"):
    path = _copy(tmp_path, name)
    p = _load(path)
    p.save_project(str(path))
    return path, _load(path)


def _tree(folder, skip=()):
    folder = Path(folder)
    return {str(f.relative_to(folder)): hashlib.sha1(f.read_bytes()).hexdigest()
            for f in sorted(folder.rglob("*")) if f.is_file() and f.name not in skip}


def _unstamped(path):
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())
    data = re.sub(rb'\n  "project_path": "[^"]*",', b"", data)
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


class _Win:
    """A stand-in window for the parts that need none of the real one."""

    def __init__(self, project, sw=None):
        self.current_project = project
        self.video_studio_widget = sw


def _studio(app, p):
    from src.ui.video_studio.studio_widget import VideoStudioWidget
    w = VideoStudioWidget()
    w.set_project(p)
    own.show_on(w, p)
    w.resize(1200, 700)
    w.show()
    app.processEvents()
    return w


def _entries_on(sw):
    return [a.isVisible() for a in series.entries(sw)]


# ── The line ───────────────────────────────────────────────────────────

def test_the_line_shows_in_the_full_novel_and_the_hybrid_not_in_the_empty_novel(app, tmp_path):
    full = _load(_copy(tmp_path, "novel_studio"))
    hybrid = _load(_copy(tmp_path, "hybrid_studio"))
    empty = _load(_copy(tmp_path, "novel_no_studio"))
    assert series.line_on(full) and series.line_on(hybrid)
    assert not series.line_on(empty) and not series.offered(empty)
    for p, shown in ((full, True), (hybrid, True), (empty, False)):
        sw = _studio(app, p)
        try:
            line = sw.own_line
            assert line.isVisibleTo(sw) is shown
            if shown:
                assert words.OFFER in line.text() and "href='make'" in line.text()
                assert "href='not_now'" in line.text()
            assert _entries_on(sw) == [shown, shown]          # More ▾ and the Board's +
            assert len(series.entries(sw)) == 2
        finally:
            sw.close()


def test_one_quiet_line_at_a_time_the_offer_first_then_b3s(app, tmp_path):
    p = _load(_copy(tmp_path, "hybrid_studio"))
    p.activate_subproject(FALL)                             # a sharing subproject
    assert own.line_words(p).startswith("The Fall shares Night Shift's Studio.")
    sw = _studio(app, p)
    try:
        assert words.OFFER in sw.own_line.text()                # the offer first
        assert "shares" not in sw.own_line.text()
        series.not_now(_Win(p, sw))
        own.show_on(sw, p)
        assert sw.own_line.text().startswith("The Fall shares Night Shift's Studio.")
        assert _entries_on(sw) == [True, True]                  # the way back stays
    finally:
        sw.close()


def test_no_line_nor_entry_in_an_own_studio(app, tmp_path):
    p = _load(_copy(tmp_path, "hybrid_studio"))
    sps.give_own(p, FALL)
    p.activate_subproject(FALL)
    assert sps.state(p, FALL) == sps.OWN
    assert ss.anything(p)                                     # the shared one still has cards
    assert not series.offered(p) and not series.line_on(p)
    sw = _studio(app, p)
    try:
        assert words.OFFER not in sw.own_line.text()
        assert _entries_on(sw) == [False, False]
    finally:
        sw.close()


def test_not_now_hides_it_for_the_project_and_after_a_reopen(app, tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    sw = _studio(app, p)
    try:
        assert series.not_now(_Win(p, sw)) is True
        own.show_on(sw, p)
        assert not sw.own_line.isVisibleTo(sw)
        assert _entries_on(sw) == [True, True]                  # More ▾ keeps it
    finally:
        sw.close()
    series._HIDDEN.clear()                                    # the app closed
    again = _load(path)
    assert series.hidden(again) and not series.line_on(again) and series.offered(again)


def test_not_now_writes_only_the_offers_key_and_nothing_else_changes(tmp_path):
    path, p = _saved_once(tmp_path)
    folder = path.parent
    before = _tree(folder)
    dump = p.model_dump(mode="json")
    assert not list(folder.glob("*.studios.json"))
    assert series.not_now(_Win(p)) is True
    stored = json.loads(next(folder.glob("*.studios.json")).read_text(encoding="utf-8"))
    assert {k: v for k, v in stored.items() if k != "version"} == {"offer": {"hidden": True}}
    after = _tree(folder)
    assert {k: v for k, v in after.items() if not k.endswith(".studios.json")} == before
    assert p.model_dump(mode="json") == dump
    p.save_project(str(path))                                 # a save keeps the key
    stored = json.loads(next(folder.glob("*.studios.json")).read_text(encoding="utf-8"))
    assert stored["offer"] == {"hidden": True}


def test_not_now_in_an_unsaved_project_hides_it_until_the_app_closes(tmp_path):
    p = _load(_copy(tmp_path))
    p.project_path = ""
    assert series.not_now(_Win(p)) is False
    assert series.hidden(p) and not series.line_on(p)


def test_narrow_the_sentence_goes_before_the_line_wraps(app, tmp_path):
    p = _load(_copy(tmp_path))
    sw = _studio(app, p)
    try:
        line = sw.own_line
        full, short = series.line_texts()
        line.resize(2000, line.height())                        # (the layout puts it back later)
        assert line.text() == full
        line.resize(320, line.height())
        assert line.text() == short                             # Make a video series… stays whole
        assert words.OFFER_MAKE in line.text() and words.OFFER not in line.text()
        assert line.fontMetrics().horizontalAdvance(series._plain(short)) < 320
    finally:
        sw.close()


# ── The box ────────────────────────────────────────────────────────────

def _texts(box):
    from PyQt6.QtWidgets import QLabel
    return " ".join(w.text() for w in box.findChildren(QLabel))


def _rows(box):
    out = []
    for i in range(box.tree.topLevelItemCount()):
        it = box.tree.topLevelItem(i)
        out.append((it.text(0), [it.child(j).text(0) for j in range(it.childCount())]))
    return out


def test_the_box_lists_what_candidates_gives(app, tmp_path):
    p = _load(_copy(tmp_path, "hybrid_studio"))
    c = ss.candidates(p)
    box = series.SeriesBox(None, p)
    try:
        rows = _rows(box)
        assert [r[0] for r in rows[:-1]] == [s.name for s in c.scopes]
        assert [len(r[1]) for r in rows[:-1]] == [len(s.parts) for s in c.scopes]
        assert rows[1][1] == ["1. Low Tide · 1 card, 1 deck", "2. The Call · 1 card"]
        assert rows[-1] == ("Cards tied to no chapter · 1", [])
        assert box.ticked() == {x.chapter_id for x in c.parts()} | {ss.LOOSE}
        assert box.name() == ss.offered_name(p) == "Video series 1"
        assert box.stays.text() == "1 video added to its own chapter stays where it is."
        assert "Harbour Talk › 1. Low Tide" in box.stays.toolTip()
        assert box.make_btn.isEnabled()
    finally:
        box.deleteLater()


def test_unticking_changes_the_paragraph_and_nothing_ticked_turns_the_button_off(app, tmp_path):
    from PyQt6.QtCore import Qt
    p = _load(_copy(tmp_path))
    box = series.SeriesBox(None, p)
    try:
        will = box.will.text()
        assert "A new Video series, <i>Video series 1</i>, with 3 videos." in will
        assert "4 cards and 2 decks move under their videos." in will
        assert "1 card tied to no chapter goes into its Studio." in will
        assert "No script is written. No file is moved or copied." in will
        box.parts["c1"].setCheckState(0, Qt.CheckState.Unchecked)
        will = box.will.text()
        assert "with 2 videos." in will and "2 cards and 1 deck move" in will
        assert box.plan.videos and "c1" not in {v.source_id for v in box.plan.videos}
        head = box.tree.topLevelItem(0)                       # a heading's tick sets its parts'
        head.setCheckState(0, Qt.CheckState.Unchecked)
        assert all(i.checkState(0) == Qt.CheckState.Unchecked for i in box.parts.values())
        assert box.make_btn.isEnabled()                       # the loose cards still ticked
        box.loose.setCheckState(0, Qt.CheckState.Unchecked)
        assert not box.make_btn.isEnabled()
        assert "Nothing is ticked" in box.will.text()
        head.setCheckState(0, Qt.CheckState.Checked)
        assert box.make_btn.isEnabled()
        box.name_edit.setText("harbour light")                # the novel's name, case ignored
        assert not box.make_btn.isEnabled() and "already used" in box.problem.text()
        box.name_edit.setText("  ")
        assert not box.make_btn.isEnabled()
        box.name_edit.setText("Teller County videos")
        assert box.make_btn.isEnabled() and "<i>Teller County videos</i>" in box.will.text()
    finally:
        box.deleteLater()


def test_lines_that_will_not_be_drawn_are_said(app, tmp_path):
    from PyQt6.QtCore import Qt
    p = _load(_copy(tmp_path, "hybrid_studio"))
    box = series.SeriesBox(None, p)
    try:
        assert "will not be drawn" not in box.will.text()
        box.parts["f1"].setCheckState(0, Qt.CheckState.Unchecked)
        lost = ss.summary(box.plan)["lines_lost"]
        if lost:
            assert f"{words.lines_word(lost).capitalize()} between cards will not be drawn " \
                   "afterwards;" in box.will.text()
        for cid in list(box.parts):
            box.parts[cid].setCheckState(0, Qt.CheckState.Unchecked)
        box.parts["c1"].setCheckState(0, Qt.CheckState.Checked)
        lost = ss.summary(box.plan)["lines_lost"]
        kept = "it is kept." if lost == 1 else "they are kept."
        assert lost >= 1 and f"will not be drawn afterwards; {kept}" in box.will.text()
    finally:
        box.deleteLater()


def test_cancel_changes_nothing(app, tmp_path, monkeypatch):
    path, p = _saved_once(tmp_path)
    before, dump = _tree(path.parent), p.model_dump(mode="json")
    shown = []
    monkeypatch.setattr(series, "run_box", lambda box: shown.append(_rows(box)) or False)
    assert series.offer(_Win(p)) is False
    assert shown                                              # the box was shown
    assert p.model_dump(mode="json") == dump
    assert _tree(path.parent) == before


def test_the_box_fits_1024_by_600_and_150_percent_in_both_themes(app, tmp_path, monkeypatch):
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication, QLabel
    from src.ui import theme
    p = _load(_copy(tmp_path, "hybrid_studio"))
    base = QFont(app.font())
    try:
        for nocturne in (False, True):
            monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
            for scale in (1.0, 1.5):
                font = QFont(base)
                font.setPointSizeF(base.pointSizeF() * scale)
                app.setFont(font)
                box = series.SeriesBox(None, p)
                box.resize(min(box.width(), 1024), min(box.height(), int(600 / scale)))
                box.show()
                QApplication.processEvents()
                assert box.width() <= 1024 and box.height() <= int(600 / scale)
                # the buttons are below the scrolled part: reachable without scrolling
                for b in (box.make_btn, box.cancel_btn):
                    assert b.isVisible() and not box.area.isAncestorOf(b)
                    assert b.geometry().bottom() <= box.height()
                    assert b.width() >= b.fontMetrics().horizontalAdvance(b.text())
                for lab in box.findChildren(QLabel):          # no text cut: long ones wrap
                    if lab.isVisible() and len(lab.text()) > 48:
                        assert lab.wordWrap(), lab.text()
                box.close()
                box.deleteLater()
    finally:
        app.setFont(base)


def test_the_line_fits_at_150_percent_in_both_themes(app, tmp_path, monkeypatch):
    from PyQt6.QtGui import QFont
    from src.ui import theme
    p = _load(_copy(tmp_path))
    base = QFont(app.font())
    try:
        for nocturne in (False, True):
            monkeypatch.setattr(theme, "is_nocturne", lambda n=nocturne: n)
            for width, scale in ((1024, 1.0), (680, 1.5)):
                font = QFont(base)
                font.setPointSizeF(base.pointSizeF() * scale)
                app.setFont(font)
                sw = _studio(app, p)
                sw.resize(width, 600)
                app.processEvents()
                line = sw.own_line
                assert line.isVisibleTo(sw) and words.OFFER_MAKE in line.text()
                assert line.wordWrap() and line.minimumSizeHint().width() <= width
                assert line.heightForWidth(line.width()) <= line.height() + 1   # nothing cut
                sw.close()
    finally:
        app.setFont(base)


# ── On screen: yes, Undo, the waiting save ─────────────────────────────

@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    told = []
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: told.append(a) or QMessageBox.StandardButton.No))
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win._told = told
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    for timer in ("_autosave_timer", "_video_studio_autosave_timer"):
        try:
            getattr(win, timer).stop()
        except Exception:
            pass
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)                     # the app's look put back
    QToolTip.setPalette(tips)


def _open(app, win, path):
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    return win.current_project


def test_yes_makes_what_the_plan_said_and_the_status_bars_undo_puts_it_back(
        app, main_window, tmp_path, monkeypatch):
    win = main_window
    path = _copy(tmp_path)
    p = _open(app, win, path)
    win._auto_save_project()
    app.processEvents()
    want = _unstamped(path)
    kind_before = path.with_name(path.stem + ".kind.json").read_bytes()
    sw = win.video_studio_widget
    assert sw.own_line.isVisibleTo(sw) and words.OFFER in sw.own_line.text()
    planned = ss.plan(p, None, "Teller County videos")

    def yes(box):
        box.name_edit.setText("Teller County videos")
        return True
    monkeypatch.setattr(series, "run_box", yes)
    sw.own_line.linkActivated.emit("make")
    app.processEvents()
    made = [sp for sp in p.subprojects if sp.name == "Teller County videos"]
    assert len(made) == 1 and pk.kind_of(p, made[0].id) == "video_series"
    sid = made[0].id
    assert [ch.title for ch in made[0].manuscript.chapters] == [v.title for v in planned.videos]
    assert all(not (ch.content or "").strip() for ch in made[0].manuscript.chapters)
    own_ids = {c.id for c in sps.of(p, sid).scenes}
    assert own_ids == set(planned.cards())
    assert p.active_subproject_id is None                    # the open one does not change
    msg = win.statusBar().currentMessage()
    assert msg.startswith("Made “Teller County videos”: 3 videos, 5 cards")
    assert win._series_open_btn.isVisible()
    assert not sw.own_line.isVisibleTo(sw)                    # nothing left to offer
    assert _entries_on(sw) == [False, False]
    tree = win.manuscript_editor.manuscript_tree
    assert tree.manuscript_item(sid) is not None               # the sidebar shows it
    assert series.undo_available(win)
    tree.run_undo()                                           # Undo on the status bar
    app.processEvents()
    assert p.get_subproject(sid) is None
    assert {c.id for c in sps.of(p, None).scenes} >= set(planned.cards())
    assert sw.own_line.isVisibleTo(sw) and words.OFFER in sw.own_line.text()
    assert "taken away again" in win.statusBar().currentMessage()
    win._auto_save_project()
    app.processEvents()
    assert _unstamped(path) == want
    assert path.with_name(path.stem + ".kind.json").read_bytes() == kind_before
    assert not win._told


def test_the_writers_save_ends_the_undo_and_a_refused_undo_says_why(app, main_window, tmp_path,
                                                                   monkeypatch):
    win = main_window
    path = _copy(tmp_path)
    p = _open(app, win, path)
    monkeypatch.setattr(series, "run_box", lambda box: True)
    series.offer(win)
    app.processEvents()
    sid = p.subprojects[-1].id
    series.open_it(win, sid)                                  # Open it: the series is open
    app.processEvents()
    assert p.active_subproject_id == sid
    assert series.run_undo(win) is False                      # refused while open, in a box
    assert win._told and "is open" in str(win._told[-1])
    assert p.get_subproject(sid) is not None and series.undo_available(win)
    win._save_project()                                       # the writer's save
    app.processEvents()
    assert not series.undo_available(win)
    assert series.run_undo(win) is False and p.get_subproject(sid) is not None


def test_the_waiting_save_is_flushed_before_the_making(app, main_window, tmp_path, monkeypatch):
    win = main_window
    path = _copy(tmp_path, "hybrid_studio")
    p = _open(app, win, path)
    win.manuscript_editor.switch_subproject(FALL)            # the box open on a sharing one
    app.processEvents()
    order = []
    real_flush, real_make = win._flush_video_studio_autosave, ss.make

    def flush():
        order.append("flush")
        real_flush()

    def make(project, plan):
        order.append(("make", win._video_studio_autosave_timer.isActive()))
        return real_make(project, plan)

    def yes(box):
        win.video_studio_widget.contentChanged.emit()         # a change waiting to be saved
        assert win._video_studio_autosave_timer.isActive()
        return True
    win._flush_video_studio_autosave = flush
    monkeypatch.setattr(ss, "make", make)
    monkeypatch.setattr(series, "run_box", yes)
    win.video_studio_widget.own_line.linkActivated.emit("make")
    app.processEvents()
    assert order[:2] == ["flush", ("make", False)]
    assert p.active_subproject_id == FALL                     # still the one that was open
    assert any(pk.kind_of(p, sp.id) == "video_series" and sp.name == "Video series 1"
               for sp in p.subprojects)


def test_a_failure_changes_nothing_and_says_why(app, main_window, tmp_path, monkeypatch):
    win = main_window
    path = _copy(tmp_path)
    p = _open(app, win, path)
    win._auto_save_project()

    def unstamped():
        d = p.model_dump(mode="json")
        d.pop("updated_at", None)
        return d
    dump = unstamped()

    def broken(project, plan):
        raise ss.SeriesError("its kind could not be saved")
    monkeypatch.setattr(ss, "make", broken)
    monkeypatch.setattr(series, "run_box", lambda box: True)
    assert series.offer(win) is False
    assert "Nothing was made: Its kind could not be saved." in str(win._told[-1])
    assert unstamped() == dump


def test_the_entry_under_more_opens_the_box_after_not_now(app, main_window, tmp_path,
                                                          monkeypatch):
    win = main_window
    p = _open(app, win, _copy(tmp_path))
    sw = win.video_studio_widget
    sw.own_line.linkActivated.emit("not_now")
    app.processEvents()
    assert not sw.own_line.isVisibleTo(sw)
    seen = []
    monkeypatch.setattr(series, "run_box", lambda box: seen.append(box.name()) or False)
    more = series.entries(sw)[0]
    assert more.isVisible() and more.text() == words.OFFER_ENTRY
    more.trigger()
    assert seen == ["Video series 1"]
    assert p is win.current_project


# ── A project from before ──────────────────────────────────────────────

def test_a_novel_from_before_opens_and_saves_byte_for_byte_with_the_offer_shown(app, tmp_path):
    path, p = _saved_once(tmp_path)
    want = path.read_bytes()
    sw = _studio(app, p)
    try:
        assert sw.own_line.isVisibleTo(sw)                    # shown, nothing written
    finally:
        sw.close()
    p.save_project(str(path))
    assert _unstamped(path) == re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""',
                                      _unstamped_bytes(want))
    assert not list(path.parent.glob("*.studios.json"))


def _unstamped_bytes(data):
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", data)
    return re.sub(rb'\n  "project_path": "[^"]*",', b"", data)
