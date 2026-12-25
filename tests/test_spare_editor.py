"""SP.17: the next chapter's editor built ahead (``src/ui/spare_editor.py``).

One test for each danger of the brief, the off switch, the small machine,
and rule 11. The spare is started by hand (``Spare.start``) and the loop is
turned until it is ready: a state, never a wait. Counted, never timed;
LanguageTool is off and no model is asked."""

from __future__ import annotations

import ast
import json
import os
import re
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from test_read_cache import main_window  # noqa: E402,F401  (a window on a scratch home)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


@pytest.fixture
def spare_on(monkeypatch):
    """The spare as on a machine with room (conftest turns it off)."""
    from src.utils import room
    from src.utils import proofing
    monkeypatch.delenv("WRITINGAID_SPARE_EDITOR", raising=False)
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)
    room.set_for_tests(memory=16.0, free=8.0)
    yield
    room.reset()


def project(tmp_path, n=3, name="Harbour"):
    from src.models.project import Chapter, Manuscript, WriterProject
    folder = tmp_path / name
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.manuscript.chapters = [
        Chapter(id=f"c{k}", number=k, title=f"Chapter {k}",
                content=f"Chapter {k} begins. Mara Venn walked to the harbour {k} times. "
                        f"The rain came in slow.") for k in range(1, n + 1)]
    path = folder / f"{name}.writerproj"
    p.save_project(str(path))
    return path


def opened(app, win, path):
    from src.models.project import WriterProject
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    settle(app)
    return win.manuscript_editor


def settle(app, n=20):
    from src.ui import background
    background.wait_all(10000)
    for _ in range(n):
        app.processEvents()
        app.sendPostedEvents(None, 52)               # DeferredDelete: as the app's own loop


def ready(app, me):
    """The spare started now (not after a quiet second) and built."""
    from src.ui import spare_editor
    sp = spare_editor.of(me)
    ce = me.current_chapter_editor
    if ce is not None:
        ce.editor.first_check.finish()
    sp.last_input = 0.0
    sp.start()
    for _ in range(2000):
        if sp.ready():
            return sp
        app.processEvents()
    raise AssertionError("the spare was never built")


def text_of(me):
    return me.current_chapter_editor.editor.toPlainText()


# ── Danger 1: one chapter, once ────────────────────────────────────────

def test_thirty_chapters_thirty_editors_each_its_own_words_and_no_undo(app, main_window,
                                                                       tmp_path, spare_on):
    me = opened(app, main_window, project(tmp_path, 30))
    editors = []                                     # held, so no two can share an id
    for k in range(1, 31):
        if k > 1:
            ready(app, me)
        assert me.open_chapter(f"c{k}")
        ce = me.current_chapter_editor
        assert ce.chapter.id == f"c{k}" and text_of(me).startswith(f"Chapter {k} begins.")
        before = text_of(me)
        ce.editor.undo()                                             # Ctrl+Z changes nothing
        assert text_of(me) == before
        editors.append(ce)
        settle(app, 3)
    from src.ui import spare_editor
    assert len({id(e) for e in editors}) == 30 and spare_editor.of(me).taken == 29
    assert [e.chapter.id for e in editors] == [f"c{k}" for k in range(1, 31)]   # each kept its own


def test_an_editor_that_has_a_chapter_is_refused_another(app, main_window, tmp_path, spare_on):
    from src.ui import spare_editor
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    with pytest.raises(spare_editor.SecondChapter):
        spare_editor.give(me.current_chapter_editor, me.manuscript.chapters[1])
    sp = ready(app, me)
    ed = sp.editor
    assert me.open_chapter("c2") and me.current_chapter_editor is ed
    with pytest.raises(spare_editor.SecondChapter):
        spare_editor.give(ed, me.manuscript.chapters[2])
    assert ed.chapter.id == "c2"


# ── Danger 2: a hidden editor that works ───────────────────────────────

def test_a_spare_does_nothing_while_it_waits(app, main_window, tmp_path, spare_on, monkeypatch):
    from PyQt6.QtCore import QTimer
    from src.ai import project_summarizer
    from src.data import safe_store
    from src.ui import enhanced_text_editor as ete
    from src.ui.kind_words import kids
    from src.utils import editor_flags
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    open_one = me.current_chapter_editor
    counts = {"handler": 0, "saved": 0, "grammar": 0, "flags": 0}

    def counting(name, real):
        def wrapped(*a, **k):
            counts[name] += 1
            return real(*a, **k)
        return wrapped
    summarizer = project_summarizer.get_project_summarizer()
    monkeypatch.setattr(type(summarizer), "set_ai_handler",
                        counting("handler", type(summarizer).set_ai_handler))
    monkeypatch.setattr(safe_store, "save", counting("saved", safe_store.save))
    monkeypatch.setattr(ete.WritingHighlighter, "request_grammar_check",
                        counting("grammar", ete.WritingHighlighter.request_grammar_check))
    monkeypatch.setattr(editor_flags.FlagRules, "paragraph_flags",
                        counting("flags", editor_flags.FlagRules.paragraph_flags))
    sp = ready(app, me)
    for _ in range(300):
        app.processEvents()
    assert counts == {"handler": 0, "saved": 0, "grammar": 0, "flags": 0}
    assert [t for t in kids(sp.editor, QTimer) if t.isActive()] == []
    assert summarizer._ai_handler == open_one._handle_summarization_request
    assert not sp.editor.isVisible() and sp.editor.chapter is None


# ── Danger 3: seen twice ───────────────────────────────────────────────

def test_find_anything_and_the_keys_with_a_spare_waiting(app, main_window, tmp_path, spare_on):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from src.ui import find_anything
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    settle(app)
    ce = me.current_chapter_editor
    # The keys act as they did with no spare: pressed before the spare is
    # built and again with it waiting, on the same chapter, the same actions
    # fire and the words change the same. (Ctrl+B was also View > Toggle
    # Chat, so it fired neither, spare or not: found in the test round,
    # 20 Dec; since SP.17 (e) Toggle Chat is Ctrl+Shift+C and Ctrl+B is
    # Bold alone. Ctrl+R is not pressed: with words chosen it opens its
    # window and waits.)
    keys = (("Ctrl+B", Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier),
            ("Ctrl+I", Qt.Key.Key_I, Qt.KeyboardModifier.ControlModifier),
            ("Ctrl+Shift+H", Qt.Key.Key_H, Qt.KeyboardModifier.ControlModifier
             | Qt.KeyboardModifier.ShiftModifier))
    fired = {}

    def listen(who, ed):
        for a in set(ed.actions() + ed.findChildren(type(ed.actions()[0]))):
            for key, _k, _m in keys:
                if a.shortcut().toString() == key:
                    a.triggered.connect(lambda *_, w=who, k=key: fired.setdefault(k, []).append(w))

    def press():
        fired.clear()
        main_window.activateWindow()
        ce.editor.setFocus()
        app.processEvents()
        changed = {}
        for key, k, mods in keys:
            ce.editor.setPlainText("Chapter one. The rain came in slow.")
            cursor = ce.editor.textCursor()
            cursor.setPosition(0)
            cursor.setPosition(7, cursor.MoveMode.KeepAnchor)        # "Chapter"
            ce.editor.setTextCursor(cursor)
            before = ce.editor.toPlainText()
            QTest.keyClick(ce.editor, k, mods)
            app.processEvents()
            changed[key] = ce.editor.toPlainText() != before
        return {k: list(v) for k, v in fired.items()}, changed

    listen("open", ce)
    alone_keys = press()
    ce.editor.setPlainText("Chapter 1 begins. Mara Venn walked to the harbour 1 times. "
                           "The rain came in slow.")
    settle(app)
    alone = [(e.name, e.where, e.keys) for e in find_anything.gather(main_window)]
    sp = ready(app, me)
    with_spare = [(e.name, e.where, e.keys) for e in find_anything.gather(main_window)]
    assert with_spare == alone
    listen("spare", sp.editor)
    active = main_window.isActiveWindow()          # offscreen may not activate a window
    spare_keys = press()
    if active:
        assert spare_keys == alone_keys
        assert "spare" not in sum(spare_keys[0].values(), [])
        assert all(spare_keys[0].get(k) for k in ("Ctrl+B", "Ctrl+I", "Ctrl+Shift+H"))
        assert spare_keys[1]["Ctrl+I"]
    assert sp.editor.chapter is None


def test_ctrl_b_is_bold_alone_with_a_chapter_open(app, main_window, tmp_path):
    """SP.17 (e), the writer's yes of 20 Dec: Ctrl+B was both Bold and View >
    Toggle Chat, so with a chapter open Qt fired neither. Ctrl+B is Bold
    alone now, Toggle Chat is Ctrl+Shift+C, and that key is no one else's.
    Failed before the mend: two actions held Ctrl+B."""
    from PyQt6 import sip
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QAction, QKeySequence
    from PyQt6.QtTest import QTest
    from src.ui import kind_words
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    settle(app)
    ce = me.current_chapter_editor

    def holding(keys):
        found = {}
        for a in kind_words.kids(main_window, QAction):
            if a.isEnabled() and a.shortcut().matches(
                    QKeySequence(keys)) == QKeySequence.SequenceMatch.ExactMatch:
                found[sip.unwrapinstance(a)] = a
        return list(found.values())

    bold = holding("Ctrl+B")
    assert len(bold) == 1 and "Bold" in bold[0].toolTip()
    chat = holding("Ctrl+Shift+C")
    assert len(chat) == 1 and chat[0].text() == "Toggle &Chat"
    # Pressed in the text, Ctrl+B makes the chosen words bold.
    main_window.activateWindow()
    ce.editor.setFocus()
    ce.editor.setPlainText("Chapter one. The rain came in slow.")
    cursor = ce.editor.textCursor()
    cursor.setPosition(0)
    cursor.setPosition(7, cursor.MoveMode.KeepAnchor)                # "Chapter"
    ce.editor.setTextCursor(cursor)
    app.processEvents()
    active = main_window.isActiveWindow()          # offscreen may not activate a window
    QTest.keyClick(ce.editor, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
    app.processEvents()
    if active:
        # Bold is Markdown's: the chosen words get ** on each side (_toggle_bold).
        assert ce.editor.toPlainText().startswith("**Chapter** one.")


# ── Danger 4: a spare out of date ──────────────────────────────────────

@pytest.mark.parametrize("change", ["project", "subproject", "kind", "theme"])
def test_a_spare_made_for_something_else_is_not_used(app, main_window, tmp_path, spare_on,
                                                     monkeypatch, change):
    from src.ui import spare_editor
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    sp = ready(app, me)
    old = sp.editor
    if change == "project":
        me = opened(app, main_window, project(tmp_path, name="Other"))
    elif change == "subproject":
        monkeypatch.setattr(me.project, "active_subproject_id", "s1")
    elif change == "kind":
        from src.models import project_kind
        monkeypatch.setattr(project_kind, "kind_of", lambda *a, **k: "screenplay")
    else:
        from src.ui import theme
        was = theme.is_nocturne()
        monkeypatch.setattr(theme, "is_nocturne", lambda: not was)
    sp = spare_editor.of(me)
    assert not sp.ready()
    first = me.manuscript.chapters[1]
    ce = sp.take(first)
    assert ce is not old and ce.project is me.project and ce.chapter is first
    assert sp.taken == 0
    ce.deleteLater()
    settle(app, 3)


# ── Danger 5: no step while a key waits ────────────────────────────────

def test_no_step_while_a_key_was_just_pressed(app, main_window, tmp_path, spare_on):
    import time
    from src.ui import chapter_parts, spare_editor
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    sp = spare_editor.of(me)
    sp.last_input = 0.0
    sp.start()
    ed = sp.editor
    sp.last_input = time.monotonic() + 3600            # a key, as far as it knows, just now
    for _ in range(200):
        app.processEvents()
    assert chapter_parts.done(ed) == 0
    sp.last_input = 0.0
    sp._next(ed)
    assert chapter_parts.done(ed) == 1


def test_it_starts_only_when_the_check_is_done_and_no_key_for_a_second(app, main_window,
                                                                       tmp_path, spare_on,
                                                                       monkeypatch):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from src.ui import spare_editor
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    sp = spare_editor.of(me)
    ce = me.current_chapter_editor
    QTest.keyClick(ce.editor, Qt.Key.Key_A)
    assert sp.last_input > 0
    started = []
    monkeypatch.setattr(sp, "start", lambda: started.append(1))
    sp._look(ce)                                    # a key just now: not yet
    assert started == []
    sp.last_input = 0.0
    ce.editor.first_check.finish()
    sp._look(ce)
    assert started == [1]


# ── Danger 8: left behind ──────────────────────────────────────────────

@pytest.mark.parametrize("way", ["project", "subproject", "window"])
def test_let_go_on_every_way_out(app, main_window, tmp_path, spare_on, way):
    from PyQt6 import sip
    from PyQt6.QtWidgets import QApplication
    from src.ui import spare_editor
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    settle(app)
    before = len(QApplication.allWidgets())
    sp = ready(app, me)
    ed = sp.editor
    assert len(QApplication.allWidgets()) > before
    if way == "project":
        from src.ui import project_screens
        main_window.current_project = type(me.project)(name="Next")
        project_screens.load(main_window) if hasattr(project_screens, "load") else \
            main_window._load_project_into_ui()
    elif way == "subproject":
        me.load_manuscript(me.manuscript)
    else:
        spare_editor.let_go_of(main_window)          # the call line in closeEvent
    settle(app)
    assert sp.editor is None and sip.isdeleted(ed)


def test_the_window_closes_with_a_spare_built(app, main_window, tmp_path, spare_on, monkeypatch):
    """LF.15: the reading's voice speaks to the editor made last, the spare. The
    close lets the spare go and then stops the voice, which spoke to it after
    it had gone: the app ended with a crash as it was closed."""
    from PyQt6 import sip
    from src.services.tts_service import get_tts_service
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    settle(app)
    ed = ready(app, me).editor
    monkeypatch.setattr(main_window.window_manager, "close_all_secondary_windows", lambda: None)   # other tests'
    assert get_tts_service()._on_end.__self__ is ed.editor
    assert main_window.close()
    settle(app)
    assert sip.isdeleted(ed)


def test_a_spare_being_built_when_its_window_goes(app, tmp_path, spare_on):
    """``soon`` looks first: nothing is run on an editor that has gone."""
    from PyQt6 import sip
    from PyQt6.QtWidgets import QWidget
    from src.ui import chapter_parts, spare_editor

    class Me(QWidget):
        pass
    me = Me()
    me.project, me.manuscript = None, None
    me.editor_container = QWidget(me)
    me.current_chapter_editor = None
    sp = spare_editor.Spare(me)
    sp.start()
    ed = sp.editor
    chapter_parts.step(ed)
    sip.delete(me)
    for _ in range(50):
        app.processEvents()
    assert sip.isdeleted(ed)


# ── Danger 9: the moment of the switch ─────────────────────────────────

def test_only_the_making_changed_in_on_chapter_selected():
    source = (ROOT / "src/ui/manuscript_editor.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
              and n.name == "_on_chapter_selected")
    body = ast.get_source_segment(source, fn)
    assert "ChapterEditor(" not in body
    assert body.count("spare_editor.of(self).take(chapter)") == 1


# ── Danger 11 and rule 11: the words saved, the files the same ─────────

def _files(path):
    root = Path(path).parent
    """Every file of the project, but for the moments written in it (the
    project is made afresh for each way)."""
    return {str(f.relative_to(root)): re.sub(rb'\d{4}-\d\d-\d\dT[\d:.]+', b"(a moment)",
                                             f.read_bytes())
            for f in sorted(root.rglob("*")) if f.is_file() and not f.name.startswith("backup_")}


def _write_and_save(app, win, path, spare):
    from src.models.project import WriterProject
    me = opened(app, win, path)
    assert me.open_chapter("c1")
    if spare:
        ready(app, me)
    me.current_chapter_editor.editor.textCursor().insertText("The lamp was out again. ")
    settle(app, 3)
    assert me.open_chapter("c2")
    if spare:
        ready(app, me)
    me.current_chapter_editor.editor.textCursor().insertText("Tobin came back at dawn. ")
    settle(app, 3)
    assert me.open_chapter("c1")
    assert text_of(me).startswith("The lamp was out again. Chapter 1 begins.")
    win._save_project()
    settle(app)
    win.close()
    settle(app)
    back = WriterProject.load_project(str(path))
    words = {c.id: c.content for c in back.manuscript.chapters}
    assert words["c1"].startswith("The lamp was out again. Chapter 1 begins.")
    assert words["c2"].startswith("Tobin came back at dawn. Chapter 2 begins.")
    assert "Tobin" not in words["c1"] and "lamp" not in words["c2"]
    return _files(path)


def test_the_words_are_saved_in_the_right_chapter_with_a_spare_and_without(
        app, main_window, tmp_path, spare_on, monkeypatch):
    import shutil
    from src.ui import spare_editor
    from src.ui.window_manager import WindowManager
    monkeypatch.setattr(WindowManager(), "_windows", [])        # other tests' windows, deleted
    path = project(tmp_path)
    monkeypatch.setenv("WRITINGAID_SPARE_EDITOR", "off")
    without = _write_and_save(app, main_window, path, spare=False)
    shutil.rmtree(path.parent)
    path = project(tmp_path)
    monkeypatch.delenv("WRITINGAID_SPARE_EDITOR")
    main_window.show()
    with_spare = _write_and_save(app, main_window, path, spare=True)
    assert spare_editor.of(main_window.manuscript_editor).taken >= 1
    assert with_spare == without


# ── The off switch and the small machine ───────────────────────────────

@pytest.mark.parametrize("why", ["off", "small", "short"])
def test_no_spare_is_ever_made(app, main_window, tmp_path, spare_on, monkeypatch, why):
    from src.ui import spare_editor
    from src.utils import room
    if why == "off":
        monkeypatch.setenv("WRITINGAID_SPARE_EDITOR", "off")
    elif why == "small":
        room.set_for_tests(memory=3.5)
    else:
        room.set_for_tests(free=0.2)
    me = opened(app, main_window, project(tmp_path))
    for k in (1, 2, 3, 1):
        assert me.open_chapter(f"c{k}")
        sp = spare_editor.of(me)
        sp.last_input = 0.0
        me.current_chapter_editor.editor.first_check.finish()
        sp._look(me.current_chapter_editor)
        sp.start()
        settle(app)
    assert spare_editor.of(me).made == 0


def test_memory_running_short_lets_a_spare_being_built_go(app, main_window, tmp_path, spare_on):
    from PyQt6 import sip
    from src.ui import chapter_parts, spare_editor
    from src.utils import room
    me = opened(app, main_window, project(tmp_path))
    assert me.open_chapter("c1")
    sp = spare_editor.of(me)
    sp.last_input = 0.0
    sp.start()
    ed = sp.editor
    sp._next(ed)
    assert chapter_parts.done(ed) == 1
    room.set_for_tests(free=0.1)
    sp._next(ed)
    settle(app)
    assert sp.editor is None and sip.isdeleted(ed)


def test_the_harness_and_the_tests_turn_it_off():
    harness = (ROOT / "scripts/screen_harness.py").read_text(encoding="utf-8")
    assert '"WRITINGAID_SPARE_EDITOR"' in harness
    conftest = (ROOT / "tests/conftest.py").read_text(encoding="utf-8")
    assert "WRITINGAID_SPARE_EDITOR" in conftest
