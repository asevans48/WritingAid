"""Write's one line of tools (E.3; docs/publishing/simple_layout.md, dangers
6, 7 and 16), and one home for each thing on it (LF.6; write_made_plain.md)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from test_layout_capabilities import (BEFORE_J, _unstamped, app, lc, main_window)  # noqa: E402,F401
from test_windows_let_go import _said, voice  # noqa: E402,F401

from PyQt6 import sip  # noqa: E402
from PyQt6.QtWidgets import QComboBox, QDial, QLabel, QMenu, QSpinBox, QToolButton  # noqa: E402

from src.ui import layout_words as words, write_line as wl, write_ribbon as wr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LINE = ("Checks", "Read aloud", "Insert", "Draft", "Feedback")          # after Improve
MENUS = LINE[:4]
PAGES = ("Insert", "Draft")                                             # read from the ribbon's


def _settle(app, n=5):
    for _ in range(n):
        app.processEvents()


@pytest.fixture
def win(main_window, tmp_path, app):
    lc.open_sample(main_window, tmp_path / "hybrid")
    _settle(app)
    _ce(main_window)._hide_right_panel()          # LF.12: it opens as it was left; here the line has the page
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
    return [a for a in menu.actions() if not a.isSeparator() and a.isVisible()]


def _entry(win, name, text):
    return next(a for a in _read(win, name) if text in a.text())


def _reports(win):
    """(path, entry) of Feedback's More reports ▾, as it opens now."""
    return lc.entries(_ce(win).feedback_one_way.head.more_btn.menu())


def _everything(win):
    """(path, entry) of every menu of the line, each path headed by its button."""
    return [((name, *path), act) for name in MENUS
            for path, act in lc.entries(_line(win).menus[name])]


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

def test_the_line_is_font_to_feedback_in_order(app, win):
    ce, line = _ce(win), _line(win)
    ribbon = ce.write_ribbon
    assert tuple(line.buttons) == LINE and tuple(line.menus) == MENUS and tuple(line.pages) == PAGES
    assert [lc.words(b.text()) for b in line.buttons.values()] == list(LINE)
    assert not ribbon.bar.isVisible() and not ribbon.strip.isVisible()
    for w in (ce.font_combo, ce.font_size_spin, ce.heading_combo, *line.buttons.values()):
        assert w.isVisible(), w
    assert [lc.words(b.text()) for b in _one_row(line) if b.inherits("QToolButton")] == \
        ["B", "I", "U", wr.IMPROVE, *LINE]
    assert not line.more.isVisible() and line.level == 0
    for name, btn in line.buttons.items():
        assert btn.toolTip().startswith(f"{name}:") and btn.accessibleDescription()
        assert btn.accessibleName() == name
    assert _same(line.buttons["Checks"], ce.checks_btn)       # the very buttons, borrowed
    assert _same(line.buttons["Read aloud"], ce.tts_speak_btn)
    # They stay while a menu is used: nothing of Home's goes away any more.
    wr.show_tab(win.manuscript_editor, "Insert")
    _settle(app)
    assert ce.font_combo.isVisible() and ribbon.current() == "Home"


def test_each_thing_has_one_entry(app, win):
    """LF.6: no two entries of the line do the same thing, and nothing on it is
    called Review, Analyze or Tests."""
    every = _everything(win)
    said = [lc._plain(path[-1]) for path, _a in every]
    for once in ("check consistency (names, spellings)…", "view annotations", "write a draft…",
                 "stop reading", "save a version"):
        assert said.count(once) == 1, once
    acts = [lc._addr(a) for _p, a in every]
    assert len(set(acts)) == len(acts)                          # and none is there twice
    names = {x for path, _a in every for x in map(lc._plain, path)} | \
        {lc._plain(b.text()) for b in _line(win).buttons.values()}
    assert not names & {"review", "analyze", "tests"}


def _walk(win, name):
    """(widget, its entry) for a page, by the page itself."""
    row = _ce(win).write_ribbon.rows[name]
    acts = _read(win, name)
    want = [w for w in wl._widgets(row) if not wl._put_away(w) and not wl._is_divider(w)
            and not (w.inherits("QLabel") and w.buddy() is not None)]
    return want, acts


def test_every_widget_of_a_page_is_one_entry_in_its_order(app, win):
    ce, me = _ce(win), win.manuscript_editor
    for name in PAGES:
        want, acts = _walk(win, name)
        want = [w for w in want if not _same(w, me.draft_selector)]   # it heads Manuscript ▸ (below)
        assert want and len(want) == len(acts), (name, [a.text() for a in acts])
        for w, a in zip(want, acts):
            assert a.text().split("\t")[0] == wl.full_text(w).replace("▾", "").strip()
            assert a.isEnabled() == w.isEnabled()
            menu = w.menu() if w.inherits("QToolButton") else None
            if menu is None or _same(w, me.drafts_menu_btn):
                assert _same(a.property("standsFor"), w)
            else:
                assert _same(a.menu(), menu), w.text()           # its own menu, not a copy


def test_checks_is_the_same_button_with_the_same_menu(app, win):
    ce = _ce(win)
    assert _same(_line(win).menus["Checks"], ce.checks_btn.menu())
    said = [lc.words(a.text()) for a in _read(win, "Checks")]
    assert said[:5] == ["Show highlights", "Spelling", "Grammar", "Overused words", "Style"]
    assert said[-2].startswith("Check consistency") and "Final sweep" in said[-1]
    assert ce.checks_btn.text() == "Checks · 3 ▾"                # which are on, kept by its own code
    _entry(win, "Checks", "Grammar").trigger()
    assert ce.checks_btn.text() == "Checks · 2 ▾"


def test_read_aloud_is_the_same_split_button(app, win):
    ce, said = _ce(win), []
    btn = ce.tts_speak_btn
    assert btn.popupMode() == QToolButton.ToolButtonPopupMode.MenuButtonPopup
    assert [lc.words(a.text()) for a in _read(win, "Read aloud")] == \
        ["⏹ Stop reading", "👂 Listen and mark", "Read chapters…", "🎙 Export text for a speech program…"]
    btn.clicked.disconnect()
    btn.clicked.connect(lambda: said.append(1))
    btn.click()
    assert said == [1]


def test_insert_is_flat(app, win, monkeypatch):
    ce, called = _ce(win), []
    ce.editor.append("Another paragraph.")
    at = ce.editor.textCursor()
    at.movePosition(at.MoveOperation.End)                        # not the first paragraph
    ce.editor.setTextCursor(at)
    acts = _read(win, "Insert")
    assert [lc._plain(a.text()) for a in acts] == ["annotation here", "view annotations",
                                                   "scene break here"]
    assert not any(a.menu() for a in acts)
    for btn in (ce.view_annotations_btn, ce.scene_break_btn):
        btn.clicked.disconnect()
        btn.clicked.connect(lambda _=False, b=btn: called.append(b))
    acts[1].trigger()
    acts[2].trigger()
    assert len(called) == 2 and _same(called[0], ce.view_annotations_btn)
    note = acts[0].property("standsFor").defaultAction()         # Ctrl+Shift+N's own action
    assert note.shortcut().toString() == "Ctrl+Shift+N"
    note.triggered.disconnect()
    note.triggered.connect(lambda _=False: called.append("note"))
    acts[0].trigger()
    assert called[-1] == "note"


def test_draft_is_grouped_under_plain_names(app, win):
    ce, me = _ce(win), win.manuscript_editor
    said = [lc._plain(a.text()) for a in _read(win, "Draft")]
    assert said == ["write a draft…", "manuscript", "split view", "chapter"]
    book = _entry(win, "Draft", "Manuscript").menu()
    book.aboutToShow.emit()
    acts = [a for a in book.actions() if not a.isSeparator()]
    box = me.draft_selector
    drafts = acts[1:1 + box.count()]
    assert acts[0].text() == words.EDITING and not acts[0].isEnabled()
    assert [a.text() for a in drafts] == [box.itemText(i).replace("&", "&&") for i in range(box.count())]
    assert [a.isChecked() for a in drafts].index(True) == box.currentIndex()
    assert [_same(a, b) for a, b in zip(acts[1 + box.count():], me.drafts_menu_btn.menu().actions())] == \
        [True] * 3
    chapter = _entry(win, "Draft", "Chapter").menu()
    assert _same(chapter, ce.draft_btn.menu())
    assert [a.text() for a in chapter.actions() if not a.isSeparator()] == \
        ["Save a version", "Earlier versions…", "Import from Word…", "Export to Word…",
         "Clean up formatting"]


def test_what_was_analyze_and_tests_is_in_more_reports(app, win):
    """Neither is drawn on the line; each of their entries is Feedback's."""
    ce = _ce(win)
    paths = [tuple(lc._plain(x) for x in p) for p, _a in _reports(win)]
    for path in lc.entries(ce.analyze_btn.menu()):
        assert any(p[-1] == lc._plain(path[0][-1]) for p in paths), path[0]
    for name in ("emotion", "personality", "voice", "scene", "interview"):
        assert (name,) in paths, name
    assert ("as a reader", "cold read") in paths
    assert any(p[0].startswith("change") for p in paths)
    assert not ce.analyze_btn.isVisible() and not ce.tests_row.voice.isVisible()


def test_feedback_opens_the_panel_there(app, win):
    from src.ui import panel_tabs
    ce, btn = _ce(win), _line(win).buttons["Feedback"]
    assert btn.toolTip() == words.FEEDBACK_TIP and btn.menu() is None

    def front():
        return panel_tabs.name_at(ce.right_panel, ce.right_panel.currentIndex())
    ce._hide_right_panel()
    btn.click()                                                  # from hidden
    _settle(app)
    assert ce.side_panel_open() and front() == "Feedback"
    assert ce.feedback_widget.isVisible()
    panel_tabs.show(ce.right_panel, "Planner")
    assert front() == "Planner"
    btn.click()                                                  # and from another tab
    _settle(app)
    assert front() == "Feedback"


def test_a_split_button_folded_is_its_click_then_its_menu(app, win):
    """Under More ▾, where there is no arrow to press."""
    ce, line, said = _ce(win), _line(win), []
    line.resize(500, line.height())
    ce.tts_speak_btn.clicked.disconnect()
    ce.tts_speak_btn.clicked.connect(lambda: said.append(1))
    more = line.more.menu()
    more.aboutToShow.emit()
    sub = next(a for a in more.actions() if a.text() == "Read aloud").menu()
    sub.aboutToShow.emit()
    acts = [a for a in sub.actions() if not a.isSeparator()]
    assert acts[0].text() == "Read aloud"
    assert [a.text() for a in acts[1:]] == \
        [a.text() for a in ce.tts_speak_btn.menu().actions() if not a.isSeparator()]
    acts[0].trigger()
    assert said == [1]


def test_a_scripts_marks_are_in_insert(app, win):
    from src.models import project_kind as pk
    from src.ui import script_marks_ui
    assert script_marks_ui.MENU not in [a.text() for a in _read(win, "Insert")]      # a novel has none
    p = win.current_project
    lc.open_part(win, next(s.id for s in p.subprojects if pk.kind_of(p, s.id) == "podcast"))
    _settle(app)
    cue = _read(win, "Insert")[-1]
    assert cue.text() == script_marks_ui.MENU and _same(cue.menu(), _ce(win).cue_btn.menu())
    said = [lc.words(a.text()) for _p, a in lc.entries(cue.menu())]
    assert {"Music", "Speaker", "Who speaks…", "Copy cue list"} <= set(said)


def test_the_keys_work_from_the_text(app, win):
    """Each key an entry that moved had is one action of the chapter's editor,
    so it works from the text whatever the line shows, and it calls its handler."""
    from PyQt6.QtTest import QTest
    from src.models import project_kind as pk
    p = win.current_project
    lc.open_part(win, next(s.id for s in p.subprojects if pk.kind_of(p, s.id) == "podcast"))
    from PyQt6.QtCore import QEvent
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)       # the novel's editor goes, as when it runs
    _settle(app)
    ce, pressed = _ce(win), []
    ce.editor.setFocus()
    win.activateWindow()
    _settle(app)
    for keys in ("Ctrl+Shift+H", "Ctrl+R", "Ctrl+Shift+N", "Ctrl+Shift+K", "Ctrl+B", "Ctrl+I", "Ctrl+U"):
        acts = {lc._addr(a): a for a in ce.actions() if a.shortcut().toString() == keys}
        assert len(acts) == 1, keys
        act = next(iter(acts.values()))
        assert act.isEnabled()
        (act.toggled if keys == "Ctrl+Shift+H" else act.triggered).disconnect()
        # (raises if its handler was not there; and no real box is opened)
        act.triggered.connect(lambda _=False, k=keys: pressed.append(k))
        if win.isActiveWindow():                                  # offscreen may not make it so
            QTest.keySequence(ce.editor, act.shortcut())
        else:
            act.trigger()
        assert pressed[-1:] == [keys], keys


def test_save_a_version_stores_what_save_draft_did(app, win, monkeypatch):
    """The words changed, the data did not: a version saved from the menu is kept
    as a draft was, field for field, and is read back as the text it was."""
    from PyQt6.QtWidgets import QInputDialog
    asked = []
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(
        lambda parent, title, label, *a: (asked.append((title, label)), ("before the storm", True))[1]))
    ce = _ce(win)
    chapter = ce.chapter
    before = len(chapter.revisions)
    ce.editor.setPlainText("The gulls had gone by four.")
    _entry(win, "Draft", "Chapter").menu().actions()[0].trigger()
    _settle(app)
    assert asked and asked[0][0] == "Save a version" and "draft" not in " ".join(asked[0]).lower()
    assert len(chapter.revisions) == before + 1
    kept = chapter.revisions[-1]
    assert kept.notes == "before the storm" and kept.revision_number == before + 1
    assert kept.content == "The gulls had gone by four." and kept.word_count == 6
    folder = ce._get_project_dir()
    if kept.file_path:
        assert chapter.load_revision_content(folder, kept.revision_number) == kept.content


# ── Danger 6: nothing goes stale ───────────────────────────────────────

def test_a_menu_is_read_again_each_time_it_opens(app, win):
    ce, me = _ce(win), win.manuscript_editor
    ce.view_annotations_btn.setEnabled(False)
    assert not _entry(win, "Insert", "View annotations").isEnabled()
    ce.view_annotations_btn.setEnabled(True)
    assert _entry(win, "Insert", "View annotations").isEnabled()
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
    menu = _entry(win, "Draft", "Manuscript").menu()
    menu.aboutToShow.emit()
    acts = menu.actions()[1:1 + box.count()]
    assert acts[-1].text() == "📝 R&&D" and acts[0].isChecked()
    acts[-1].trigger()
    assert chosen == [box.count() - 1] and box.currentIndex() == chosen[0]


# ── Danger 7: a tool added later is there ──────────────────────────────

def test_a_tool_added_to_a_page_is_in_its_menu_and_clicks_once(app, win):
    """Review's and Tests' tools are in Feedback's More reports ▾ (LF.6)."""
    ribbon, pressed = _ce(win).write_ribbon, []
    for n, name in enumerate(wr.TABS[1:]):
        btn = QToolButton()
        btn.setText(f"🧪 New {name}")
        btn.clicked.connect(lambda _=False, x=name: pressed.append(x))
        if n % 2:
            ribbon.add(name, btn)
        else:
            ribbon.rows[name].insertWidget(0, btn)             # as draft_button does
    for name in wr.TABS[1:]:
        act = _entry(win, name, "🧪 New") if name in PAGES else next(
            a for _p, a in _reports(win) if a.text() == f"🧪 New {name}")
        assert act.text() == f"🧪 New {name}"
        act.trigger()
    assert pressed == list(wr.TABS[1:])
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
    ribbon.add("Insert", dial)
    row = ribbon.rows["Insert"]
    at = row.indexOf(dial)
    _entry(win, "Insert", "A dial…").trigger()
    _settle(app)
    box = dial.parentWidget()
    assert box.objectName() == "writeLineBox" and dial.isVisible()
    box.close()
    _settle(app)
    assert row.indexOf(dial) == at and line.ribbon.stack.isAncestorOf(dial)
    assert _entry(win, "Insert", "A dial…") is not None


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


def test_a_name_from_before_opens_where_its_tools_are_now(app, win):
    """Review's Checks is a button of the line; Tests is Feedback's More reports ▾."""
    line, ce = _line(win), _ce(win)
    wr.show_tab(win.manuscript_editor, "Review")
    _settle(app)
    assert line.menus["Checks"].isVisible()
    line.menus["Checks"].close()
    ce._hide_right_panel()
    wr.show_tab(win.manuscript_editor, "Tests")
    _settle(app)
    more = ce.feedback_one_way.head.more_btn.menu()
    assert more.isVisible() and more.actions() and ce.side_panel_open()
    more.close()


@pytest.mark.parametrize("last", ["Review", "Tests", "Analyze"])
def test_an_old_page_remembered_starts_cleanly(app, last):
    from src.models.project import Chapter
    from src.ui import ui_kit
    from src.ui.manuscript_editor import ChapterEditor
    s = ui_kit._settings()
    kept = s.value(wr.TAB_KEY)
    try:
        s.setValue(wr.TAB_KEY, last)
        ce = ChapterEditor(Chapter(id="c", number=1, title="One", content="Rain."))
        ce.resize(1200, 700)
        ce.show()
        _settle(app)
        assert ce.write_ribbon.current() == "Home" and tuple(ce.write_ribbon.line.buttons) == LINE
        assert s.value(wr.TAB_KEY) == last
        ce.close()
    finally:
        s.setValue(wr.TAB_KEY, kept) if kept is not None else s.remove(wr.TAB_KEY)


def test_a_cards_change_opens_changes_own_menu(app, win, monkeypatch):
    from src.ui import tests_tab
    row = _ce(win).tests_row
    tests_tab.open_change(_ce(win))
    _settle(app)
    assert row.change.menu().isVisible() and row.change.menu().actions()
    row.change.menu().close()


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
    assert line.more.isVisibleTo(line) and not line.buttons["Checks"].isVisibleTo(line)
    more = line.more.menu()
    more.aboutToShow.emit()
    texts = [a.text() for a in more.actions() if not a.isSeparator()]
    assert texts[:2] == ["Font", "Font size…"]
    assert [lc.words(t) for t in texts[2:]] == list(LINE)
    font = more.actions()[0].menu().actions()
    assert [a.text() for a in font] == [ce.font_combo.itemText(i)
                                        for i in range(ce.font_combo.count())]
    font[3].trigger()
    assert ce.font_combo.currentText() == "Georgia"
    checks = next(a for a in more.actions() if a.text().startswith("Checks")).menu()
    assert _same(checks, line.menus["Checks"])
    checks.aboutToShow.emit()
    assert any("Spelling" in a.text() for a in checks.actions())
    insert = next(a for a in more.actions() if a.text() == "Insert").menu()
    assert _same(insert, line.menus["Insert"])
    ce._hide_right_panel()
    next(a for a in more.actions() if a.text() == "Feedback").trigger()
    assert ce.side_panel_open()
    ce._hide_right_panel()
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
    if ({w}, panel) in ((1440, False), (1024, False)):       # LF.6: all five and Improve
        for state in ("Checks · 3 ▾", "Checks · off ▾", "Checks · hidden ▾", "Checks · 2 · ✍ drafting ▾"):
            ce.checks_btn.setText(state)
            t._settle(app, 8)
            t._one_row(line)
            assert line.level == 0 and not line.more.isVisible(), (state, line.width())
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
    assert ribbon.current() == "Review" and ce.checks_btn.isVisible() and ce.tts_speak_btn.isVisible()
    ce.close()


def test_the_borrowed_buttons_go_back_if_the_line_is_given_up(app, win):
    ce = _ce(win)
    wl.fall_back(ce.write_ribbon)
    wr.show_tab(win.manuscript_editor, "Review")
    _settle(app)
    row = ce.write_ribbon.rows["Review"]
    assert [row.indexOf(b) for b in (ce.checks_btn, ce.tts_speak_btn)] == [0, 1]
    assert ce.checks_btn.isVisible() and ce.tts_speak_btn.isVisible()


def test_a_small_line_says_less_and_a_wide_one_says_it_again(app, win):
    """Drawn small by the width alone; what Checks leaves off is in its tooltip."""
    ce, line = _ce(win), _line(win)
    ce._show_highlights_action.setChecked(False)
    line.resize(1200, line.height())
    _settle(app)
    assert not line.small and ce.checks_btn.text() == "Checks · hidden ▾"
    line.resize(740, line.height())
    assert line.small and ce.checks_btn.text() == "Checks · off ▾"
    assert "Highlights are hidden" in ce.checks_btn.toolTip()
    line.resize(1200, line.height())
    assert not line.small and ce.checks_btn.text() == "Checks · hidden ▾"
    ce._show_highlights_action.setChecked(True)


def test_pause_stays_on_a_narrow_line_while_it_reads(app, win):
    ce, line = _ce(win), _line(win)
    line.setFixedWidth(500)
    assert not ce.tts_speak_btn.isVisibleTo(line)
    ce.tts_speak_btn.setText("⏸ Pause")
    line.fit()
    assert ce.tts_speak_btn.isVisibleTo(line) and line.more.isVisibleTo(line)
    _one_row(line)
    ce.tts_speak_btn.setText(words.READ_ALOUD)
    line.fit()
    assert not ce.tts_speak_btn.isVisibleTo(line)


def test_a_voice_that_fails_is_said_and_the_button_goes_back(app, win, monkeypatch, voice):
    """LF.19: the box the app always had for it, and what the button says on the way."""
    from PyQt6.QtWidgets import QMessageBox
    ce, boxes = _ce(win), []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, text, *a: boxes.append((parent, title, text)))
    monkeypatch.setattr(ce.editor, "_tts_service", voice)
    ce.tts_speak_btn.click()
    assert ce.tts_speak_btn.text() == "⏸ Pause" and ce.tts_stop_btn.isEnabled()
    _said(app, voice)
    assert [(p is ce, title) for p, title, _ in boxes] == [(True, "Read aloud")]
    assert "the voice failed (Edge TTS)" in boxes[0][2] and "no answer from the voice" in boxes[0][2]
    assert ce.tts_speak_btn.text() == words.READ_ALOUD and not ce.tts_stop_btn.isEnabled()
    assert not ce._tts_poll_timer.isActive()


def test_the_button_says_how_the_voice_gets_on_and_the_line_still_fits(app, win, monkeypatch):
    ce, line = _ce(win), _line(win)
    monkeypatch.setattr(ce.editor, "is_tts_speaking", lambda: True)
    line.setFixedWidth(500)
    ce.editor.tts_started.emit()
    said = []
    for step in ("Loading Kokoro...", "Downloading Kokoro model...", "Generating speech...",
                 "Playing audio...", "Loading Kokoro..."):              # the next paragraph
        ce.editor.tts_progress.emit(step)
        line.fit()
        _one_row(line)
        said.append(ce.tts_speak_btn.text())
    assert said == ["⏸ Getting ready…", "⏸ Downloading…", "⏸ Getting ready…", "⏸ Pause", "⏸ Pause"]
    ce.editor.tts_started.emit()                                       # the next reading
    ce.editor.tts_progress.emit("Loading Kokoro...")
    assert ce.tts_speak_btn.text() == "⏸ Getting ready…"
    ce._reset_tts_buttons()


def test_a_change_of_words_is_fitted_once_not_for_ever(app, win, monkeypatch):
    ce, line, fits = _ce(win), _line(win), []
    _settle(app, 10)
    fit = line.fit
    monkeypatch.setattr(line, "fit", lambda: (fits.append(1), fit()))
    ce.tts_speak_btn.setText("⏸ 12/340 · 3 marked")
    _settle(app, 40)
    assert 1 <= len(fits) <= 6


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
    line.resize(wl.small_under(wl._body_px()) - 1, line.height())    # drawn small (LF.6), and a px
    low -= 1                                                   # less between before anything folds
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
