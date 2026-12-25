"""E.10: Find anything (``find_anything``). What is listed is walked here as
the writer would open it and compared, so no list of actions is kept in a test
either. Invented text."""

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

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtGui import QAction  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QMenu, QWidget  # noqa: E402

from test_panel_every_screen import (_ce, _close_chapter, _gone, _no_boxes, _settle, _window, app,  # noqa: E402,F401
                                     window)
from src.ui import find_anything as fa, layout_words as words, panel_tabs, settings_look  # noqa: E402


@pytest.fixture(autouse=True)
def _part(app, window):  # noqa: F811
    window.manuscript_editor.open_chapter("c2")
    _settle(app)
    yield
    box = getattr(window, "find_box", None)
    if not fa._gone(box):
        box.close()
    _gone(app)


def _leaves(menu, path, depth=0):
    """(path, words, on) of every entry that does something, walked here."""
    menu.aboutToShow.emit()
    for a in menu.actions():
        if a.isSeparator() or not a.isVisible() or not any(c.isalnum() for c in a.text()):
            continue
        sub = a.menu()
        if sub is not None:
            sub.aboutToShow.emit()
        if a.property(words.WRITERS_WORDS):
            continue                             # a draft's name (LF.6): the writer's, not the app's
        if a.property(words.A_FIGURE):
            continue                             # Chat's "Room used" (LF.8): read, not done
        if sub is None or sub.property(words.WRITERS_WORDS):
            yield path, a.text(), a.isEnabled()
        else:
            yield from _leaves(sub, path + (fa.plain(a.text()),), depth + 1)


def _finds(entries, path, text):
    name = fa.plain(text).rstrip("…")
    found = fa.match(entries, " ".join(path + (name,)))
    return any(e.name.rstrip("…") == name and e.path == path for e in found)


def _missing(window, entries, menus):  # noqa: F811
    lost, seen = [], 0
    for path, menu in menus:
        for where, text, on in _leaves(menu, path):
            if not on and (text.rstrip().endswith(":") or text.strip()[0].isdigit()):
                continue                         # a heading, or a figure
            seen += 1
            if not _finds(entries, where, text):
                lost.append((where, text))
    return lost, seen


def _open(app, window, typed=""):  # noqa: F811
    box = fa.show(window)
    box.line.setText(typed)
    _settle(app)
    return box


# ── What is listed ─────────────────────────────────────────────────────

def test_every_entry_of_the_menu_bar_is_found_by_its_own_words(window):  # noqa: F811
    menus = [((fa.plain(a.text()),), a.menu()) for a in window.menuBar().actions()]
    lost, seen = _missing(window, fa.gather(window), menus)
    assert not lost and seen > 35


def test_every_entry_of_the_lines_menus_and_of_more_reports_is_found(window):  # noqa: F811
    line = _ce(window).write_ribbon.line
    entries = fa.gather(window)
    menus = []
    for name, menu in line.menus.items():
        line.fill(name)
        menus.append(((name,), menu))
    more = _ce(window).feedback_one_way.head.more_btn.menu()     # LF.6: was Review ▾ and Tests ▾
    more.aboutToShow.emit()
    menus.append((("Feedback", "More reports"), more))
    lost, seen = _missing(window, entries, menus)
    assert len(menus) == 5 and not lost and seen > 60


def test_every_screen_tab_settings_page_and_the_chats_more_is_found(window):  # noqa: F811
    entries = fa.gather(window)
    rows = [r for part in window.screen_rows.read() for r in part]
    assert len(rows) >= 10
    for row in rows:
        assert _finds(entries, ("List",), f"Go to {fa.plain(row.text)}"), row.text
    for name in panel_tabs.names():
        assert _finds(entries, ("Side panel",), f"Show {name}")
    for name in settings_look.page_names():
        assert _finds(entries, ("Settings",), name)
    lost, seen = _missing(window, entries, [(("Chat", "More"), window.chat_side.chat.more_btn.menu())])
    assert not lost and seen >= 8


def test_an_action_added_later_is_listed_with_no_other_change(window):  # noqa: F811
    act = QAction("Weigh the &anchor…", window)
    act.setShortcut("Ctrl+Alt+Shift+J")
    menu = window.menuBar().actions()[0].menu()
    menu.addAction(act)
    try:
        e, = fa.match(fa.gather(window), "anchor")
        assert (e.name, e.path) == ("Weigh the anchor…", ("File",)) and e.keys
    finally:
        menu.removeAction(act)
        act.deleteLater()


def test_nothing_of_the_writers_is_listed(app, window, tmp_path):  # noqa: F811
    """Every name in the project is an odd one, in each kind, with a highlight."""
    import layout_capabilities as lc
    from src.models.project import ManuscriptDraft
    before = window.current_project
    try:
        p = lc.open_sample(window, tmp_path / "hybrid")
        p.name = "Zqproject"
        for c in p.characters:
            c.name = f"Zqperson {c.id}"
        for sp in p.subprojects:
            sp.name = f"Zqsub {sp.id}"
        for _scope, m in p.iter_manuscripts():
            m.title = "Zqbook"
            for c in m.chapters:
                c.title = f"Zqchapter {c.number}"
        p.drafts.append(ManuscriptDraft(id="d", name="Zqdraft"))
        window._load_project_into_ui()
        chat = window.chat_widget
        for scope, _m in p.iter_manuscripts():
            lc.open_part(window, scope)
            ce = _ce(window)
            ce.editor.setPlainText("ZQSPEAKER: The tide is out.\n[SFX: zqsound]\nZqword zqword zqword.")
            ce.editor.selectAll()
            for box in chat.findChildren(type(chat.mode_combo)):
                if box is not chat.mode_combo:
                    box.setItemText(0, "Zqchat")
            entries = fa.gather(window)
            assert len(entries) > 100
            said = [(e.where, e.name) for e in entries if "zq" in f"{e.where} {e.name}".casefold()]
            assert not said
        assert any(e.name == "Interview…" for e in entries)        # the menu itself is there
        assert any(e.name == "Critique Subproject…" for e in entries)
    finally:
        window.current_project = before
        window._load_project_into_ui()
        window.manuscript_editor.open_chapter("c2")
        _settle(app)


def test_the_words_are_the_kinds(app, window, tmp_path):  # noqa: F811
    import layout_capabilities as lc
    from src.models import project_kind as pk
    before = window.current_project
    try:
        p = lc.open_sample(window, tmp_path / "hybrid")
        lc.open_part(window, next(s.id for s in p.subprojects if pk.kind_of(p, s.id) == "podcast"))
        assert fa.match(fa.gather(window), "critique current episode")
        assert not fa.match(fa.gather(window), "critique current chapter")
    finally:
        window.current_project = before
        window._load_project_into_ui()
        window.manuscript_editor.open_chapter("c2")
        _settle(app)


# ── Matching ───────────────────────────────────────────────────────────

def test_export_lists_the_export_menu_and_the_order_of_words_is_free(window):  # noqa: F811
    entries = fa.gather(window)
    found = fa.match(entries, "EXPORT")
    menu = next(a.menu() for a in window.menuBar().actions() if fa.plain(a.text()) == "Export")
    names = [fa.plain(a.text()) for a in menu.actions() if not a.isSeparator()]
    assert names and set(names) <= {e.name for e in found}
    assert found[0].name.startswith("Export")
    assert fa.match(entries, "kindle export") == fa.match(entries, "export KINDLE") != []
    assert fa.match(entries, "") == fa.match(entries, "qqq") == []


def test_best_first(window):  # noqa: F811
    def e(name, *path):
        return fa.Entry(name, path, lambda: None)
    start, near, far, inside, path = (e("Plot pacing", "Tests"), e("The plot", "File"), e("A plot", "A", "B"),
                                      e("Subplots", "File"), e("Pacing", "Plot"))
    assert fa.match([path, inside, far, near, start], "plot") == [start, near, far, inside, path]


# ── Choosing ───────────────────────────────────────────────────────────

@pytest.fixture
def boat(app, window):  # noqa: F811
    """A menu of the test's own in the menu bar: (its action, what it did)."""
    ran = []
    menu = QMenu("Boat", window)
    act = menu.addAction("Weigh anchor")
    act.triggered.connect(lambda: ran.append(1))
    bar = window.menuBar().addMenu(menu)
    yield act, ran
    if not fa._gone(menu):
        window.menuBar().removeAction(bar)
        menu.deleteLater()


def test_choosing_runs_it_once_and_closes(app, window, boat):  # noqa: F811
    box = _open(app, window)
    QTest.keyClicks(box.line, "anchor")
    QTest.keyClick(box.line, Qt.Key.Key_Return)
    box.choose()                                 # a second press as it goes
    _settle(app)
    assert boat[1] == [1] and (fa._gone(window.find_box) or not window.find_box.isVisible())


def test_an_action_that_is_off_is_grey_says_why_and_is_not_run(app, window, boat):  # noqa: F811
    boat[0].setEnabled(False)
    boat[0].setToolTip("The boat has no anchor.")
    box = _open(app, window, "anchor")
    assert box.chosen().off and box.foot.text() == "Not available now. The boat has no anchor."
    QTest.keyClick(box.line, Qt.Key.Key_Return)
    QTest.mouseClick(box.list.viewport(), Qt.MouseButton.LeftButton,
                     pos=box.list.visualItemRect(box.list.item(0)).center())
    _settle(app)
    assert not boat[1] and box.isVisible()


def test_an_action_gone_or_off_since_is_not_run(app, window):  # noqa: F811
    """Danger 14: its window closed between the list and the press."""
    owner, ran = QWidget(), []
    menu = QMenu("Boat", owner)
    act = menu.addAction("Weigh anchor")
    act.triggered.connect(lambda: ran.append(1))
    window.menuBar().addMenu(menu)
    e, = fa.match(fa.gather(window), "weigh anchor")
    act.setEnabled(False)
    assert fa.run(window, e) is False and window.statusBar().currentMessage() == words.FIND_OFF
    owner.deleteLater()
    del act, menu, owner
    _gone(app)
    assert fa.run(window, e) is False and not ran
    assert "no longer there" in window.statusBar().currentMessage()


def test_a_tools_entry_brings_write_to_the_front_first(app, window):  # noqa: F811
    from src.ui import list_room, screen_groups
    screen_groups.show(window, window.characters_widget)
    _settle(app)
    act = fa.match(fa.gather(window), "checks spelling")[0]
    before = act.on
    assert fa.run(window, act) and list_room.on_write(window)
    again = fa.match(fa.gather(window), "checks spelling")[0]
    assert again.on != before
    fa.run(window, again)
    _settle(app)


def test_screens_tabs_and_settings_open(app, window, monkeypatch):  # noqa: F811
    from src.ui import screen_groups
    entries = fa.gather(window)
    fa.run(window, fa.match(entries, "go to plot")[0])
    assert screen_groups.current_screen(window) is window.story_planning_widget
    for name in panel_tabs.names():              # beside another screen, which stays
        fa.run(window, fa.match(entries, f"show {name}")[0])
        _settle(app)
        assert panel_tabs.current(_ce(window).right_panel) == name
        assert window.chat_side.box.isVisible() and _ce(window).right_panel.isVisible()
        assert screen_groups.current_screen(window) is window.story_planning_widget
    fa.run(window, fa.match(entries, "go to write")[0])
    _ce(window)._hide_right_panel()
    fa.run(window, fa.match(entries, "show planner")[0])
    _settle(app)
    assert _ce(window).right_panel.isVisible() and panel_tabs.current(_ce(window).right_panel) == words.PLANNER
    asked = []
    monkeypatch.setattr(type(window), "_show_settings", lambda self: asked.append(list(settings_look._wanted)))
    fa.run(window, next(e for e in entries if e.path == ("Settings",) and e.name == "Writing Tools"))
    assert asked == [["Writing Tools"]] and not settings_look._wanted


def test_settings_opens_on_the_page_asked_for(app):  # noqa: F811
    """On the harness's stand-in, never the whole dialog."""
    from PyQt6.QtWidgets import QDialog, QLineEdit, QListWidget, QStackedWidget
    for name in (None, *settings_look.page_names()):
        dlg = QDialog()
        dlg._category_list, dlg._category_stack = QListWidget(dlg), QStackedWidget(dlg)
        dlg._category_search = QLineEdit(dlg)
        for _heading, rows in settings_look.GROUPS:
            for _row, olds in rows:
                for old in olds:
                    dlg._category_list.addItem(old)
                    dlg._category_stack.addWidget(QWidget())
        settings_look._wanted[:] = [name] if name else []
        assert settings_look.arrange(dlg)
        shown = dlg._category_list.currentItem().text()
        listed = [dlg._category_list.item(i).text() for i in range(dlg._category_list.count())]
        assert shown == (name if name in listed else shown) and (name in listed or name in (None, "Models"))
        assert not settings_look._wanted
        dlg.deleteLater()


# ── The ways in ────────────────────────────────────────────────────────

def test_the_keys_open_it_from_every_screen_and_the_side_panel(app, window, monkeypatch):  # noqa: F811
    from src.ui import screen_groups
    shown, real = [], fa.show                    # told apart below: never opened, or shut again
    monkeypatch.setattr(fa, "show", lambda win: shown.append(real(win)) or shown[-1])
    def opens(widget):
        if app.activeWindow() is None:           # a menu closed offscreen leaves no window in front
            window.hide()
            window.show()
            window.activateWindow()
            _settle(app)
        widget.setFocus()
        _settle(app)
        QTest.keyClick(app.focusWidget() or widget, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
        _settle(app)
        box = getattr(window, "find_box", None)
        assert not fa._gone(box), (shown, app.focusWidget(), app.activeWindow(), app.activeModalWidget(),
                                   [w for w in app.topLevelWidgets() if w.isVisible()])
        assert box.isVisible() and box.line.hasFocus()
        QTest.keyClick(box.line, Qt.Key.Key_Escape)
        _settle(app)
        _gone(app)
        assert fa._gone(box)
    for part in window.screen_rows.read():
        for row in part:
            window.screen_rows.open(row.key)
            _settle(app)
            opens(screen_groups.current_screen(window))
    window.chat_side.show_chat()
    opens(window.chat_side.chat.input_field if hasattr(window.chat_side.chat, "input_field")
          else window.chat_side.chat)
    screen_groups.show(window, window.manuscript_editor)
    opens(_ce(window).editor)


def test_help_and_the_line_under_the_list_open_it(app, window):  # noqa: F811
    me = window.manuscript_editor
    assert window.find_action in window.menuBar().actions()[-1].menu().actions()
    line = me.find_line
    lay = me.left_panel.layout()
    assert line.isVisible() and line.text().startswith("Find anything… ") and "K" in line.text()
    assert lay.indexOf(me.hint_label) < lay.indexOf(line) < lay.indexOf(me.goal_foot)
    for press in (lambda: QTest.mouseClick(line, Qt.MouseButton.LeftButton),
                  lambda: QTest.keyClick(line, Qt.Key.Key_Return), window.find_action.trigger):
        press()
        _settle(app)
        assert window.find_box.isVisible()
        window.find_box.close()
        _gone(app)


# ── It fits ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("theme", ["light", "nocturne"])
@pytest.mark.parametrize("scale", ["1", "1.5"])
def test_it_fits_the_small_size(theme, scale):
    """In a process of its own: the theme and the scale are the process's."""
    code = """
import json, sys, tempfile
sys.path[:0] = ['tests', 'scripts']
import conftest
from pathlib import Path
import layout_capabilities as lc
from PyQt6.QtWidgets import QApplication
from src.ui import find_anything as fa
with lc.main_window() as win:
    lc.open_sample(win, Path(tempfile.mkdtemp()) / 'h')
    win.resize(1024, 600)
    out = []
    for typed in ('e', 'stop reading', 'qqq', ''):
        box = fa.show(win)
        box.line.setText(typed)
        for _ in range(4): QApplication.processEvents()
        g, room = box.geometry(), box.screen().availableGeometry()
        row = box.list.sizeHintForRow(0)
        out.append([g.width() <= win.width() and g.height() <= 360, room.contains(g),
                    box.list.isHidden() or box.list.height() >= row * min(8, box.list.count()),
                    box.foot.heightForWidth(box.foot.width()) <= box.foot.height() + 2])
        box.close()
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
    assert json.loads(line[3:]) == [[True] * 4] * 4
