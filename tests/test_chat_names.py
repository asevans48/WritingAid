"""D.16: the AI sidebar is called Chat.

Only names change: the toolbar's AI says Chat, the folded strip's
"A I + O" says Chat (down the strip), the tab and the title say Chat, and
every sentence on screen that names the sidebar says Chat. Object names,
settings keys and shortcuts stay. No model is run; nothing is stored.
"""

import ast
import os
import pwd
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))                          # test_project_compat
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtWidgets import QMessageBox  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OLD_NAMES = ("AI Assistant", "AI + O", "A\nI\n+\nO", "Assistant + Outline")
# The Planner's own folded panel was "🤖 AI Assistant ▶" until D.17 named it
# "🤖 Ask about the plan ▶" (checklist section 3, D.16 (b)): no exception is
# left. Import guide: other apps.
NOT_THE_SIDEBAR = set()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


@pytest.fixture(autouse=True)
def _no_boxes(monkeypatch):
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: pytest.fail("a message box was shown")))


def _real_home() -> Path:
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


@pytest.fixture
def main_window(app, monkeypatch):
    if Path.home() == _real_home():
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    import src.utils.proofing as pf
    monkeypatch.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QToolTip
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win.resize(1024, 600)
    win.show()
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    try:
        win._video_studio_autosave_timer.stop()
    except Exception:
        pass
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def _toolbar_chat(win):
    from PyQt6.QtWidgets import QToolBar
    for bar in win.findChildren(QToolBar):
        for act in bar.actions():
            if act.text().endswith(" Chat"):
                return bar, act
    return None, None


def _menu_actions(win):
    """Every action reachable from the menu bar and the toolbars (not
    ``findChildren(QAction)``: an action Qt owns may already be gone)."""
    from PyQt6.QtWidgets import QToolBar
    out, todo = [], list(win.menuBar().actions())
    for bar in win.findChildren(QToolBar):
        todo += bar.actions()
    while todo:
        act = todo.pop()
        out.append(act)
        menu = act.menu()
        if menu is not None:
            todo += menu.actions()
    return out


def _press(win, app, keys):
    from PyQt6.QtGui import QKeySequence
    for act in _menu_actions(win):
        if act.shortcut().matches(QKeySequence(keys)) == QKeySequence.SequenceMatch.ExactMatch:
            act.trigger()
            app.processEvents()
            return True
    return False


# ── The names ───────────────────────────────────────────────────────────

def test_the_toolbar_strip_tab_and_title_say_chat(app, main_window):
    from PyQt6.QtWidgets import QLabel
    win = main_window
    bar, act = _toolbar_chat(win)
    assert act is not None, "the toolbar has no Chat"
    assert act.toolTip() == "Show or hide Chat (Ctrl+Shift+C)"
    assert bar.widgetForAction(act).inherits("QToolButton")
    # D.18: the folded strip went with the separate sidebar; the side
    # panel's tab (Chat alone here, the fourth tab on Write) says Chat.
    tabs = win.chat_side.holder
    assert tabs.tabText(tabs.indexOf(tabs.page)) == "Chat"
    titles = [lab for lab in win.chat_widget.findChildren(QLabel) if lab.text() == "💬 Chat"]
    assert len(titles) == 1
    # Unchanged: the object names, the View menu's entry, and the modes keep
    # their names but for LF.8's, whose old ones head the tooltips. Its shortcut is Ctrl+Shift+C since SP.17 (e) (the writer,
    # 20 Dec): Ctrl+B is Bold, and two actions on one key fired neither.
    assert tabs.objectName() == "chatSidePanel"
    view = [a for a in win.menuBar().actions() if "View" in a.text()][0].menu()
    entry = [a for a in view.actions() if a.text() == "Toggle &Chat"][0]
    assert entry.shortcut().toString() == "Ctrl+Shift+C"
    combo = win.chat_widget.mode_combo
    assert combo.itemText(combo.findData("general")) == "Anything"
    assert combo.itemData(combo.findData("general"), Qt.ItemDataRole.ToolTipRole).startswith(
        "Was “General Assistant”")


def test_the_chat_key_and_the_toolbar_do_what_they_did(app, main_window):
    # D.18: the strip went with the separate sidebar; the chat's key
    # (Ctrl+Shift+C since SP.17 (e); it was Ctrl+B) and the
    # toolbar's Chat show and hide the side panel at Chat (no chapter is
    # open here, so the panel is Chat alone).
    win = main_window
    box = win.chat_side.holder
    assert box.isVisible()
    assert _press(win, app, "Ctrl+Shift+C")
    assert not box.isVisible()
    assert _press(win, app, "Ctrl+Shift+C")
    assert box.isVisible()
    _bar, act = _toolbar_chat(win)
    act.trigger()                                                      # the toolbar's Chat
    app.processEvents()
    assert not box.isVisible()
    act.trigger()
    app.processEvents()
    assert box.isVisible()


def test_no_text_on_screen_still_says_ai_assistant(app, main_window):
    from PyQt6.QtWidgets import QAbstractButton, QLabel, QTabWidget
    win = main_window
    win.chat_side.hide_holder()
    app.processEvents()
    seen = []
    for w in win.findChildren(QAbstractButton) + win.findChildren(QLabel):
        seen += [w.text(), w.toolTip()]
    for a in _menu_actions(win):
        seen += [a.text(), a.toolTip()]
    for t in win.findChildren(QTabWidget):
        for i in range(t.count()):
            seen += [t.tabText(i), t.tabToolTip(i)]
    found = [s for s in seen if s and s not in NOT_THE_SIDEBAR
             and any(old in s for old in OLD_NAMES)]
    assert found == []
    win.chat_side.show_chat()


def _strings(path):
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return []
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(
                    getattr(body[0], "value", None), ast.Constant):
                docs.add(id(body[0].value))
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


def test_no_sentence_in_the_code_names_the_ai_assistant(app):
    # The tooltips and sentences built outside the main window (the Tests
    # tab's Interview, a character's 🎤 Interview…, a beat's ✨, the draft
    # window's Ask AI, the outline's empty text) say Chat too.
    allowed = {("chapter_planner_widget.py", s) for s in NOT_THE_SIDEBAR}
    hits = []
    for path in sorted((ROOT / "src" / "ui").rglob("*.py")):
        if path.name == "import_guide_dialog.py":                      # other apps' assistants
            continue
        for s in _strings(path):
            if any(old in s for old in OLD_NAMES) and (path.name, s) not in allowed:
                hits.append((path.name, s[:60]))
    assert hits == []
    from src.ui import interview_chat, tests_tab
    assert "in Chat" in interview_chat.PAGE_TIP
    assert "in Chat" in tests_tab.TIPS["interview"][1]


# ── It fits ─────────────────────────────────────────────────────────────

def _needs(btn):
    from PyQt6.QtGui import QFontMetrics
    btn.ensurePolished()
    fm = QFontMetrics(btn.font())
    lines = btn.text().split("\n")
    return max(fm.horizontalAdvance(x) for x in lines), fm.height() * len(lines)


@pytest.mark.parametrize("size,scale", [((1024, 600), 1.0), ((960, 600), 1.5)])
def test_the_side_panels_chat_tab_and_hide_show_whole(app, main_window, size, scale):
    # D.18: the strip this test measured went with the separate sidebar;
    # the side panel's Chat tab and its Hide ✕ are measured instead.
    from PyQt6.QtGui import QFont
    win = main_window
    font = QFont(app.font())
    old = QFont(app.font())
    try:
        font.setPointSizeF(app.font().pointSizeF() * scale)
        win.setFont(font)
        win.resize(*size)
        box = win.chat_side.holder
        win.chat_side.show_chat()
        for _ in range(4):
            app.processEvents()
        bar = box.tabBar()
        bar.ensurePolished()
        assert bar.fontMetrics().horizontalAdvance(bar.tabText(0)) <= bar.tabRect(0).width()
        btn = box.close_btn
        w, h = _needs(btn)
        assert btn.isVisible() and btn.width() >= w and btn.height() >= h   # nothing cut
        assert btn.mapTo(box, btn.rect().topRight()).x() <= box.width()
    finally:
        win.setFont(old)
        app.processEvents()


# ── Nothing changes for a project from before ──────────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 29, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


def _chat_round_trip(app, path, kind_module=None):
    from src.models.project import WriterProject
    from src.ui.chat_widget import ChatWidget
    q = WriterProject.load_project(str(path))
    if kind_module is not None:
        kind_module.set_current(q)
    chat = ChatWidget()
    chat.show()
    app.processEvents()
    q.save_project(str(path))
    chat.close()
    chat.deleteLater()
    if kind_module is not None:
        kind_module.set_current(None)


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        _chat_round_trip(app, path)
        first = path.read_bytes()
        state = sorted(Path(path).parent.glob("*"))
        _chat_round_trip(app, path)
        assert path.read_bytes() == first
        assert sorted(Path(path).parent.glob("*")) == state            # no new side file
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _kinds():
    from src.models import project_kind as pk
    return list(pk.ORDER)


@pytest.mark.parametrize("kind", _kinds())
def test_a_project_of_each_kind_opens_and_saves_unchanged(app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.models import project_kind as pk
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def files():
        return {k: v for k, v in _files(folder).items() if "backup_" not in k}
    _chat_round_trip(app, path, pk)
    before = files()
    _chat_round_trip(app, path, pk)
    assert files() == before
