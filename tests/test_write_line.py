"""Write's one line of tools (E.3; docs/publishing/simple_layout.md, dangers
6, 7 and 16)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from test_layout_capabilities import (BEFORE_J, _unstamped, app, lc, main_window)  # noqa: E402,F401

from PyQt6 import sip  # noqa: E402
from PyQt6.QtWidgets import QComboBox, QDial, QLabel, QMenu, QSpinBox, QToolButton  # noqa: E402

from src.ui import layout_words as words, write_line as wl, write_ribbon as wr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MENUS = ("Review", "Insert", "Draft", "Tests")


def _settle(app, n=5):
    for _ in range(n):
        app.processEvents()


@pytest.fixture
def win(main_window, tmp_path, app):
    lc.open_sample(main_window, tmp_path / "hybrid")
    _settle(app)
    yield main_window
    pop = app.activePopupWidget()
    while pop is not None:
        pop.close()
        now = app.activePopupWidget()
        pop = None if now is pop else now


def _ce(win):
    return win.manuscript_editor.current_chapter_editor


def _line(win):
    return _ce(win).write_ribbon.line


def _read(win, name):
    """The entries of a menu as it opens now, its lines left out."""
    menu = _line(win).menus[name]
    menu.aboutToShow.emit()
    return [a for a in menu.actions() if not a.isSeparator()]


def _entry(win, name, text):
    return next(a for a in _read(win, name) if text in a.text())


def _same(a, b):
    return sip.unwrapinstance(a) == sip.unwrapinstance(b)


def _one_row(line):
    """Every part drawn on the line, left to right, none over another or cut."""
    parts = [w for w in wl._widgets(line.ribbon.rows["Home"]) if w.isVisible()]
    parts += [b for b in (*line.buttons.values(), line.more) if b.isVisible()]
    at = [(w.mapTo(line, w.rect().topLeft()).x(), w) for w in parts]
    for (x, w), (after, _next) in zip(at, at[1:]):
        assert x + w.width() <= after, (w, x, w.width(), after)
    assert at[-1][0] + at[-1][1].width() <= line.width()
    middles = {w.mapTo(line, w.rect().center()).y() // 8 for _x, w in at}
    assert max(middles) - min(middles) <= 1                   # one row
    return parts


# ── What is on the line ────────────────────────────────────────────────

def test_homes_tools_and_four_menus_and_no_tabs(app, win):
    ce, line = _ce(win), _line(win)
    ribbon = ce.write_ribbon
    assert tuple(line.menus) == MENUS == wr.TABS[1:]
    assert [b.text() for b in line.buttons.values()] == [f"{n} ▾" for n in MENUS]
    assert not ribbon.bar.isVisible() and not ribbon.strip.isVisible()
    for w in (ce.font_combo, ce.font_size_spin, ce.heading_combo, *line.buttons.values()):
        assert w.isVisible(), w
    assert [b.text() for b in _one_row(line) if b.inherits("QToolButton")][:4] == \
        ["B", "I", "U", wr.IMPROVE]
    assert not line.more.isVisible()
    for btn in line.buttons.values():
        assert btn.toolTip().startswith(btn.accessibleName() + ":") and btn.accessibleDescription()
    # They stay while a menu is used: nothing of Home's goes away any more.
    wr.show_tab(win.manuscript_editor, "Review")
    _settle(app)
    assert ce.font_combo.isVisible() and ribbon.current() == "Home"


def _walk(win, name):
    """(widget, its entry) for a page, by the page itself."""
    row = _ce(win).write_ribbon.rows[name]
    acts = _read(win, name)
    want = [w for w in wl._widgets(row) if not wl._put_away(w) and not wl._is_divider(w)
            and not (w.inherits("QLabel") and w.buddy() is not None)]
    return want, acts


def test_every_widget_of_a_page_is_one_entry_in_its_order(app, win):
    for name in MENUS:
        want, acts = _walk(win, name)
        assert want and len(want) == len(acts), (name, [a.text() for a in acts])
        for w, a in zip(want, acts):
            if w.inherits("QAbstractButton"):
                assert a.text().split("\t")[0] == w.text().replace("▾", "").strip()
                assert a.isEnabled() == w.isEnabled()
                menu = w.menu() if w.inherits("QToolButton") else None
                if menu is None:
                    assert _same(a.property("standsFor"), w)
                elif w is _ce(win).tts_speak_btn:
                    assert _same(a.property("standsFor"), w) and a.menu() is not None
                else:
                    assert _same(a.menu(), menu), w.text()       # its own menu, not a copy
            elif w.inherits("QComboBox"):
                assert a.text() == w.accessibleName()
                assert [x.text() for x in a.menu().actions()] == \
                    [w.itemText(i) for i in range(w.count())]
                assert [x.isChecked() for x in a.menu().actions()].index(True) == w.currentIndex()
            else:
                assert a.text() == w.text() and not a.isEnabled()      # the Model line
    assert "Editing" in [a.text() for a in _read(win, "Draft")]


def test_a_split_button_is_its_click_then_its_menu(app, win):
    ce = _ce(win)
    said = []
    ce.tts_speak_btn.clicked.disconnect()
    ce.tts_speak_btn.clicked.connect(lambda: said.append(1))
    ce.tts_speak_btn.setText("⏸ Pause")                         # while it reads
    sub = _entry(win, "Review", "Pause").menu()
    sub.aboutToShow.emit()
    acts = [a for a in sub.actions() if not a.isSeparator()]
    assert acts[0].text() == "⏸ Pause"
    assert [a.text() for a in acts[1:]] == \
        [a.text() for a in ce.tts_speak_btn.menu().actions() if not a.isSeparator()]
    acts[0].trigger()
    assert said == [1]
    # 📝 Annotation's own menu already starts with its click: that menu as it is
    note = _entry(win, "Insert", "Annotation")
    assert note.menu().actions()[0].text().startswith("📝 Add annotation here")


def test_a_scripts_marks_are_in_insert(app, win):
    from src.models import project_kind as pk
    p = win.current_project
    lc.open_part(win, next(s.id for s in p.subprojects if pk.kind_of(p, s.id) == "podcast"))
    _settle(app)
    from src.ui import script_marks_ui
    note = next(a for a in _read(win, "Insert") if "Annotation" in a.text()).menu()
    note.aboutToShow.emit()
    assert script_marks_ui.MENU in [a.text() for a in note.actions() if a.isVisible()]


# ── Danger 6: nothing goes stale ───────────────────────────────────────

def test_a_menu_is_read_again_each_time_it_opens(app, win):
    ce, me = _ce(win), win.manuscript_editor
    ce.checks_btn.setText("✓ Checks · 9 ▾")
    ce.analyze_btn.setEnabled(False)
    assert _entry(win, "Review", "Checks").text() == "✓ Checks · 9"
    assert not _entry(win, "Review", "Analyze").isEnabled()
    ce.checks_btn.setText("✓ Checks · off ▾")
    ce.analyze_btn.setEnabled(True)
    assert _entry(win, "Review", "Checks").text() == "✓ Checks · off"
    assert _entry(win, "Review", "Analyze").isEnabled()
    split = _entry(win, "Draft", "Split View")
    assert split.isCheckable() and not split.isChecked()
    me.compare_drafts_btn.blockSignals(True)
    me.compare_drafts_btn.setChecked(True)
    assert _entry(win, "Draft", "Split View").isChecked()
    me.compare_drafts_btn.setChecked(False)
    me.compare_drafts_btn.blockSignals(False)
    assert not _entry(win, "Draft", "Split View").isChecked()
    # the scene's entry says what it would do at the cursor, as the button does
    assert _entry(win, "Insert", "cene break").text() == ce.scene_break_btn.text()


def test_a_choice_in_editing_sets_the_chooser(app, win):
    box = win.manuscript_editor.draft_selector
    box.blockSignals(True)                                     # no draft is switched here
    box.addItem("📝 R&D", "none")
    chosen = []
    box.blockSignals(False)
    box.currentIndexChanged.disconnect()
    box.currentIndexChanged.connect(chosen.append)
    acts = _entry(win, "Draft", "Editing").menu().actions()
    assert acts[-1].text() == "📝 R&&D" and acts[0].isChecked()
    acts[-1].trigger()
    assert chosen == [box.count() - 1] and box.currentIndex() == chosen[0]


# ── Danger 7: a tool added later is there ──────────────────────────────

def test_a_tool_added_to_a_page_is_in_its_menu_and_clicks_once(app, win):
    ribbon, pressed = _ce(win).write_ribbon, []
    for n, name in enumerate(MENUS):
        btn = QToolButton()
        btn.setText(f"🧪 New {name}")
        btn.clicked.connect(lambda _=False, x=name: pressed.append(x))
        if n % 2:
            ribbon.add(name, btn)
        else:
            ribbon.rows[name].insertWidget(0, btn)             # as draft_button does
    for name in MENUS:
        act = _entry(win, name, "🧪 New")
        assert act.text() == f"🧪 New {name}"
        act.trigger()
    assert pressed == list(MENUS)
    # one for Home is on the line itself
    home = QToolButton()
    home.setText("🧪 New Home")
    ribbon.add("Home", home)
    _settle(app)
    assert home.isVisible() and home in _one_row(_line(win))


def test_anything_else_comes_up_in_a_box_and_goes_back(app, win):
    ribbon, line = _ce(win).write_ribbon, _line(win)
    dial = QDial()
    dial.setAccessibleName("A dial")
    ribbon.add("Review", dial)
    row = ribbon.rows["Review"]
    at = row.indexOf(dial)
    _entry(win, "Review", "A dial…").trigger()
    _settle(app)
    box = dial.parentWidget()
    assert box.objectName() == "writeLineBox" and dial.isVisible()
    box.close()
    _settle(app)
    assert row.indexOf(dial) == at and line.ribbon.stack.isAncestorOf(dial)
    assert _entry(win, "Review", "A dial…") is not None


# ── show_tab, and who calls it ─────────────────────────────────────────

def test_show_tab_opens_the_menu_of_that_name(app, win):
    line = _line(win)
    for name in MENUS:
        assert wr.show_tab(win.manuscript_editor, name)
        _settle(app)
        menu = line.menus[name]
        assert menu.isVisible() and menu.actions()
        under = line.buttons[name].mapToGlobal(line.buttons[name].rect().bottomLeft())
        assert abs(menu.pos().y() - under.y()) <= 2             # the test's screen is 800 px wide
        menu.close()
    for name in ("Home", "No such tab"):
        assert wr.show_tab(win.manuscript_editor, name)
        assert app.activePopupWidget() is None


def test_a_cards_change_opens_changes_own_menu(app, win, monkeypatch):
    from src.ui import tests_tab
    row = _ce(win).tests_row
    tests_tab.open_change(_ce(win))
    _settle(app)
    assert row.change_menu.isVisible() and row.change_menu.actions()
    row.change_menu.close()


def test_the_callers_of_show_tab_are_the_ones_read():
    """Each was read in E.3: the Tests card's Change… (above) and, gone,
    Characters' Who knows what (its card comes up by itself:
    test_who_knows.py). A new caller needs the same thought."""
    found = {c.split(" in ")[1] for c in lc.callers()["write_ribbon.show_tab"]}
    assert found == {"open_change", "dress", "fall_back", "Ribbon.__init__", "show_tab"}


# ── Narrow: one line, whatever the width ───────────────────────────────

def test_it_folds_and_never_wraps(app, win):
    ce, line = _ce(win), _line(win)
    seen = {}
    for width in range(1100, line.minimumSizeHint().width() - 1, -20):
        line.resize(width, line.height())
        _one_row(line)
        seen.setdefault(line.level, width)
    assert list(seen) == [0, 1, 2, 3, 4]
    ce.write_ribbon.line.resize(seen[2], line.height())
    assert line.more.isVisibleTo(line) and not line.buttons["Review"].isVisibleTo(line)
    more = line.more.menu()
    more.aboutToShow.emit()
    texts = [a.text() for a in more.actions() if not a.isSeparator()]
    assert texts == ["Font", "Font size…", *MENUS]
    font = more.actions()[0].menu().actions()
    assert [a.text() for a in font] == [ce.font_combo.itemText(i)
                                        for i in range(ce.font_combo.count())]
    font[3].trigger()
    assert ce.font_combo.currentText() == "Georgia"
    review = next(a for a in more.actions() if a.text() == "Review").menu()
    assert review is line.menus["Review"]
    review.aboutToShow.emit()
    assert any("Checks" in a.text() for a in review.actions())
    # the size: its box, then back on the line when there is room
    next(a for a in more.actions() if a.text() == "Font size…").trigger()
    _settle(app)
    assert ce.font_size_spin.isVisible() and ce.font_size_spin.parentWidget().isWindow()
    ce.font_size_spin.setValue(18)
    ce.font_size_spin.parentWidget().close()
    _settle(app)
    line.resize(1100, line.height())
    assert line.level == 0 and not ce.font_size_spin.isHidden()
    assert ce.font_size_spin.value() == 18 and not line.more.isVisibleTo(line)
    _one_row(line)


def test_show_tab_with_the_menus_folded_opens_it_under_more(app, win):
    line = _line(win)
    line.resize(500, line.height())
    assert line.level >= 1 and line.more.isVisible()
    wr.show_tab(win.manuscript_editor, "Draft")
    _settle(app)
    assert line.menus["Draft"].isVisible()
    assert abs(line.menus["Draft"].pos().y()
               - line.more.mapToGlobal(line.more.rect().bottomLeft()).y()) <= 2


FITS = """
import sys, os
sys.path[:0] = [{root!r}, {root!r} + "/tests"]
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import styles, fonts
try:
    fonts.apply(app)
except Exception:
    pass
app.setStyleSheet(styles.get_modern_style())
import src.utils.proofing as pf
pf.LanguageToolEngine.ensure_started = lambda self: False
import test_write_line as t
from src.models.project import Chapter, WriterProject
from src.ui.manuscript_editor import ManuscriptEditor
p = WriterProject(name="S")
p.manuscript.chapters = [Chapter(id="c1", number=1, title="One", content="Rain fell. " * 40)]
w = ManuscriptEditor(); w.set_project(p); w.load_manuscript(p.manuscript); w.open_chapter("c1")
w.resize({w}, {h}); w.show()
for panel in (False, True):
    ce = w.current_chapter_editor
    ce._show_right_panel() if panel else ce._hide_right_panel()
    t._settle(app, 8)
    line = ce.write_ribbon.line
    t._one_row(line)
    assert not ce.write_ribbon.bar.isVisible()
    assert ce.write_ribbon.height() <= 60, ce.write_ribbon.height()
    assert w.minimumSizeHint().width() <= 1024 and w.width() == {w}
    print("level", line.level)
sys.stdout.flush(); os._exit(0)
"""


@pytest.mark.parametrize("theme", ["light", "nocturne"])
@pytest.mark.parametrize("size,scale", [((1440, 900), "1"), ((1024, 600), "1"), ((960, 600), "1.5")])
def test_one_row_at_every_size_in_both_themes(tmp_path, theme, size, scale):
    env = {**os.environ, "HOME": str(tmp_path), "QT_QPA_PLATFORM": "offscreen",
           "WRITINGAID_THEME": theme, "QT_SCALE_FACTOR": scale,
           "WRITINGAID_SCRATCH_SETTINGS": str(tmp_path / "s")}
    run = subprocess.run([sys.executable, "-c", FITS.format(root=str(ROOT), w=size[0], h=size[1])],
                         env=env, capture_output=True, text=True, timeout=110)
    assert run.returncode == 0 and run.stdout.count("level") == 2, run.stdout + run.stderr[-3000:]


# ── If it cannot be drawn; the panel's button; the notice ──────────────

def test_the_tabs_come_back_if_the_line_cannot_be_drawn(app, tmp_path, monkeypatch):
    from src.models.project import Chapter
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(wl.Line, "_menu_button", lambda self, *a: (_ for _ in ()).throw(RuntimeError("x")))
    ce = ChapterEditor(Chapter(id="c", number=1, title="One", content="Rain."))
    ce.resize(1200, 700)
    ce.show()
    _settle(app)
    ribbon = ce.write_ribbon
    assert ribbon.line is None and ribbon.bar.isVisible() and ce.font_combo.isVisible()
    assert not any(line.isVisible() for line in ribbon.findChildren(wl.Line))
    wr.show_tab(ce, "Review")
    _settle(app)
    assert ribbon.current() == "Review" and ce.checks_btn.isVisible()
    ce.close()


def test_the_panels_button_is_on_while_the_panel_is_open(app, win):
    ce = _ce(win)
    ce._hide_right_panel()
    assert not ce.details_tab.isVisible() and _same(ce.details_tab, ce.write_ribbon.details_btn)
    assert ce.toggle_planner_btn.isVisible() and not ce.toggle_planner_btn.isChecked()
    ce.toggle_planner_btn.click()
    assert ce.side_panel_open() and ce.toggle_planner_btn.isChecked()
    ce.toggle_planner_btn.click()
    assert not ce.side_panel_open() and not ce.toggle_planner_btn.isChecked()


def test_the_notice_says_only_the_half_not_said(app, win):
    from src.ui import screen_rows as sr, ui_kit
    s = ui_kit._settings()
    kept = s.value(sr.TOLD_KEY)
    try:
        for before, said in (("", f"{words.TOLD_TABS} {words.TOLD_TOOLS}"),
                             ("tabs", words.TOLD_TOOLS)):
            s.setValue(sr.TOLD_KEY, before)
            assert sr.tell_where(win) and win.statusBar().currentMessage() == said
            assert s.value(sr.TOLD_KEY) == "tabs tools" and not sr.tell_where(win)
    finally:
        s.setValue(sr.TOLD_KEY, kept) if kept is not None else s.remove(sr.TOLD_KEY)


# ── Nothing is stored ──────────────────────────────────────────────────

def test_the_tab_last_used_is_left_as_it_was(app, win):
    from src.ui import ui_kit
    s = ui_kit._settings()
    kept = s.value(wr.TAB_KEY)
    try:
        s.setValue(wr.TAB_KEY, "Draft")
        for name in (*MENUS, "Home"):
            wr.show_tab(win.manuscript_editor, name)
            _settle(app, 2)
        assert s.value(wr.TAB_KEY) == "Draft" and _ce(win).write_ribbon.current() == "Home"
    finally:
        s.setValue(wr.TAB_KEY, kept) if kept is not None else s.remove(wr.TAB_KEY)


@pytest.mark.parametrize("name", ["hybrid", "novel_plain"])
def test_a_project_from_before_is_saved_the_same_after_the_menus_are_used(app, main_window, tmp_path,
                                                                         name):
    import shutil
    from src.models.project import WriterProject
    win = main_window
    shutil.copytree(BEFORE_J / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))
    saved = []
    for use in (False, True):
        p = win.current_project = WriterProject.load_project(str(path))
        win._load_project_into_ui()
        from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
        lc.open_part(win, None)
        if use:
            for menu in MENUS:
                _read(win, menu)
            _line(win).resize(300, 50)
        win.manuscript_editor._flush_current_chapter()
        p.save_project(str(path))
        saved.append((_unstamped(path), sorted(f.name for f in path.parent.iterdir())))
    assert saved[0] == saved[1]


# ── Spacing that grows with the window and the text (S.26) ─────────────

def test_the_gap_grows_with_the_width_and_the_text_and_never_touches():
    narrow, low = wl.gaps(700)
    assert low >= wl.LEAST_GAP and narrow >= low
    assert wl.gaps(1100)[0] == 6                              # DESIGN.md's gap, mid-size
    widths = range(0, 3001, 50)
    seen = [wl.gaps(w)[0] for w in widths]
    assert seen == sorted(seen) and seen[-1] > seen[0]        # never shrinks as it widens
    for room in (700, 1100, 2000):                            # larger text, larger gaps
        assert wl.gaps(room, 20)[0] > wl.gaps(room, 13)[0]
        assert wl.gaps(room, 20)[1] >= wl.gaps(room, 13)[1]
    assert all(wl.divider_width(g) % 2 == 1 and wl.divider_width(g) >= g for g in range(1, 20))


def _gaps_between(line):
    parts = _one_row(line)
    at = sorted((w.mapTo(line, w.rect().topLeft()).x(), w) for w in parts)
    return [after - (x + w.width()) for (x, w), (after, _n) in zip(at, at[1:])]


def test_the_lines_parts_are_evenly_spaced_and_wider_apart_on_a_wide_window(app, win):
    ce, line = _ce(win), _line(win)
    found = {}
    win.show()
    for size in ((1024, 600), (1920, 1080)):
        win.resize(*size)
        _settle(app, 8)
        width = size[0]
        assert line.level == 0                                # nothing folded at either
        between = _gaps_between(line)
        assert min(between) >= line.gap >= wl.gaps(0)[1], (width, between, line.gap)
        for box in (ce.font_combo, ce.heading_combo):         # a chooser keeps its words
            box.ensurePolished()
            words = box.fontMetrics().horizontalAdvance(box.currentText())
            assert box.width() >= words + 16, (box.currentText(), box.width(), words)
        found[width] = (line.width(), line.gap)
    assert found[1920][0] > found[1024][0] and found[1920][1] > found[1024][1], found
    print("S.26 line width and gap:", found)


def test_the_gap_shrinks_before_anything_folds(app, win):
    line = _line(win)
    low = wl.gaps(0)[1]
    line.resize(line._need(0, low), line.height())             # just room at the least gap
    assert line.level == 0 and line.gap == low
    _gaps_between(line)


# ── The size box's room on its right (S.26b) ────────────────────────────

SIZE_BOX = """
import os, sys
sys.path[:0] = [{root!r}, {root!r} + "/tests"]
from PyQt6.QtWidgets import QApplication, QStyle, QStyleOptionSpinBox
app = QApplication([])
from src.ui import styles, fonts
try:
    fonts.apply(app)
except Exception:
    pass
app.setStyleSheet(styles.get_modern_style())
import src.utils.proofing as pf
pf.LanguageToolEngine.ensure_started = lambda self: False
import test_write_line as t
from src.models.project import Chapter, WriterProject
from src.ui import size_box
from src.ui.manuscript_editor import ManuscriptEditor
p = WriterProject(name="S")
p.manuscript.chapters = [Chapter(id="c1", number=1, title="One", content="Rain fell. " * 40)]
w = ManuscriptEditor(); w.set_project(p); w.load_manuscript(p.manuscript); w.open_chapter("c1")
w.resize({w}, {h}); w.show()
t._settle(app, 8)
ce = w.current_chapter_editor
box, line = ce.font_size_spin, ce.write_ribbon.line
for value in (72, 12):
    box.setValue(value)
    t._settle(app, 3)
    edit = box.lineEdit()
    words = edit.fontMetrics().horizontalAdvance(str(value))
    assert edit.width() >= words + 4, (value, edit.width(), words)       # the number uncut
opt = QStyleOptionSpinBox()
box.initStyleOption(opt)
for part in (QStyle.SubControl.SC_SpinBoxUp, QStyle.SubControl.SC_SpinBoxDown):
    r = box.style().subControlRect(QStyle.ComplexControl.CC_SpinBox, opt, part, box)
    assert r.width() > 0 and box.width() - (r.x() + r.width()) >= size_box.INSET, (r, box.width())
    assert r.x() >= edit.geometry().right() + size_box.ROOM - 1, (r, edit.geometry())  # room before the arrows
parts = t._one_row(line)
at = sorted((x.mapTo(line, x.rect().topLeft()).x(), x) for x in parts)
spot = [i for i, (_x, x) in enumerate(at) if t._same(x, box)]
assert spot and spot[0] + 1 < len(at), "the size box is on the line, with something after it"
x, _b = at[spot[0]]
after = at[spot[0] + 1][0]
assert after - (x + box.width()) >= line.gap, (after, x, box.width(), line.gap)   # S.26's gap to B's group
print("size box", box.width(), line.gap)
sys.stdout.flush(); os._exit(0)
"""


@pytest.mark.parametrize("theme", ["light", "nocturne"])
@pytest.mark.parametrize("size,scale", [((1024, 600), "1"), ((960, 600), "1.5")])
def test_the_size_box_shows_72_whole_with_its_arrows_inset(tmp_path, theme, size, scale):
    env = {**os.environ, "HOME": str(tmp_path), "QT_QPA_PLATFORM": "offscreen",
           "WRITINGAID_THEME": theme, "QT_SCALE_FACTOR": scale,
           "WRITINGAID_SCRATCH_SETTINGS": str(tmp_path / "s")}
    run = subprocess.run([sys.executable, "-c", SIZE_BOX.format(root=str(ROOT), w=size[0], h=size[1])],
                         env=env, capture_output=True, text=True, timeout=110)
    assert run.returncode == 0 and "size box" in run.stdout, run.stdout + run.stderr[-3000:]
