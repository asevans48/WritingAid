"""F.1: a project's kind and the words it shows (decision 18, F.0)."""

import ast
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat
KEYS = (pk.KIND_KEY, pk.WORDS_KEY, pk.TRUE_KEY)
WORDS = {"novel": "Chapter", "video_series": "Video", "podcast": "Episode",
         "editorial_series": "Part", "journalism": "Article",
         "academic": "Section"}                                   # Z.11


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path=None, kind="novel"):
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    if tmp_path is not None:
        p.project_path = str(tmp_path / "night.writerproj")
    for n in (1, 2):
        ch = Chapter(id=f"c{n}", number=n, title=f"Cold Case {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = "Nobody saw the truck leave the pier that night.\n"
        p.manuscript.chapters.append(ch)
    p.create_subproject("The Fall")
    pk.set_kind(p, kind)
    return p


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter(p.manuscript.chapters[0].id)
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent, QObject
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    # Only this editor's deletes, deepest first: an app-wide flush reached
    # another test's half-gone widget and crashed a worker (6 Dec).
    for obj in reversed([me] + me.findChildren(QObject)):
        app.sendPostedEvents(obj, QEvent.Type.DeferredDelete.value)


def _shown(root):
    """Every button, group title and short label under ``root``, and in
    Write's list, which is in the window's own box since E.2."""
    from PyQt6.QtWidgets import QAbstractButton, QGroupBox, QLabel
    return ([b.text() for b in root.findChildren(QAbstractButton)]
            + [g.title() for g in root.findChildren(QGroupBox)]
            + [lab.text() for lab in root.findChildren(QLabel)]
            + (_shown(root.left_panel) if hasattr(root, "left_panel")
               and not root.isAncestorOf(root.left_panel) else []))


# ── The file ──────────────────────────────────────────────────────────

class _Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 27, 9, 0, 0)


def test_a_project_with_no_kind_opens_as_a_novel_and_saves_byte_for_byte(tmp_path, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    monkeypatch.setattr(model, "datetime", _Frozen)
    d, path = _v1_project_dir()
    try:
        chapters = sorted(d.glob("chapters/*/*.md"))
        texts = {f: f.read_bytes() for f in chapters}
        p = WriterProject.load_project(str(path))
        assert pk.kind_of(p) == "novel" and not pk.true_story(p) and pk.unchanged(p)
        p.save_project(str(path))                      # the format upgrade, as before
        first = path.read_bytes()
        # Opened, shown with every F.1 call a screen makes, saved: the same bytes.
        p = WriterProject.load_project(str(path))
        assert pk.say(p, "Delete Chapter") == "Delete Chapter"
        assert pk.word(p, "chapter") == "chapter" and pk.title_name(p) == p.name
        assert pk.prompt_line(p) == ""
        pk.set_kind(p, "novel")
        pk.set_true_story(p, False)
        pk.reset_words(p)
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert not set(KEYS) & set(json.loads(first))
        assert {f: f.read_bytes() for f in chapters} == texts
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_the_kind_words_and_tick_are_top_level_keys_kept_by_an_older_app(tmp_path):
    p = _project(tmp_path, "podcast")
    pk.set_word(p, "chapter", "Show", "Shows")
    pk.set_true_story(p, True)
    p.save_project(p.project_path)
    data = json.loads(Path(p.project_path).read_text())
    assert data["project_kind"] == "podcast" and data["true_story"] is True
    assert data["project_words"] == {"podcast": {"chapter": {"one": "Show", "many": "Shows"}}}
    assert "project_kind" not in data["manuscript"]            # nothing inside a nested part
    # An older app keeps unknown top-level keys: loading without the kinds
    # module's help (a plain model) and saving keeps all three.
    q = WriterProject.model_validate(data)
    assert {k: q.model_extra[k] for k in KEYS} == {k: data[k] for k in KEYS}
    # A kind from a newer app: shown as a Novel, kept as it is.
    data["project_kind"] = "radio_drama"
    r = WriterProject.model_validate(data)
    assert pk.kind_of(r) == "novel" and pk.stored_kind(r) == "radio_drama"


def test_changing_the_kind_and_back_loses_nothing(tmp_path):
    p = _project(tmp_path)
    p.save_project(p.project_path)
    before = json.loads(Path(p.project_path).read_text())
    pk.set_kind(p, "podcast")
    pk.set_word(p, "chapter", "Show")
    pk.set_kind(p, "journalism")
    assert pk.word(p, "chapter") == "article" and pk.true_story(p)
    pk.set_kind(p, "podcast")
    assert pk.words_for(p, "chapter") == ("Show", "Shows")       # its renamed word came back
    pk.set_kind(p, "novel")
    assert pk.kind_of(p) == "novel" and pk.unchanged(p)
    p.save_project(p.project_path)
    after = json.loads(Path(p.project_path).read_text())
    assert "project_kind" not in after
    assert after["project_words"] == {"podcast": {"chapter": {"one": "Show", "many": "Shows"}}}
    strip = lambda d: {k: v for k, v in d.items() if k not in ("updated_at", "project_words")}
    assert strip(after) == strip(before)
    pk.set_kind(p, "podcast")
    pk.reset_words(p)
    assert pk.WORDS_KEY not in p.model_extra                     # nothing left behind


# ── say ───────────────────────────────────────────────────────────────

SAMPLES = ["Delete Chapter", "Move to another manuscript", "Turn main manuscript into a novella…",
           "Main Manuscript", "Add a chapter", "A chapter of the book", "3 chapter(s)",
           "CHAPTERS", "<a href='chapter:c1'>Show in chapter</a>", "Open “Cold Case 1” chapter",
           "Cold Case 1 is chapter 1", "/x/My Chapters/chapter_001", "{chapter} chapter",
           "1,840 words", "the novella's chapters"]


def test_say_leaves_a_novel_exactly_as_it_is():
    p = _project()
    assert [pk.say(p, t) for t in SAMPLES] == SAMPLES
    assert pk.say(None, "Delete Chapter") == "Delete Chapter"          # nothing open


def test_say_swaps_whole_words_keeping_case_plural_and_the_article():
    p = _project(kind="journalism")
    got = {t: pk.say(p, t) for t in SAMPLES}
    assert got["Delete Chapter"] == "Delete Article"
    assert got["Add a chapter"] == "Add an article"
    assert got["A chapter of the book"] == "An article of the collection"
    assert got["Turn main manuscript into a novella…"] == "Turn main collection into a series…"
    assert got["Main Manuscript"] == "Main Collection"
    assert got["3 chapter(s)"] == "3 article(s)" and got["CHAPTERS"] == "ARTICLES"
    # Links, quotes, the writer's names, paths, placeholders and counts stay.
    assert got["<a href='chapter:c1'>Show in chapter</a>"] == "<a href='chapter:c1'>Show in article</a>"
    assert got["Open “Cold Case 1” chapter"] == "Open “Cold Case 1” article"
    assert got["/x/My Chapters/chapter_001"] == "/x/My Chapters/chapter_001"
    assert got["{chapter} chapter"] == "{chapter} article"
    assert got["1,840 words"] == "1,840 words"
    p.characters = []
    p.manuscript.chapters[0].title = "The Chapter House"
    assert pk.say(p, "Opened The Chapter House, a chapter") == \
        "Opened The Chapter House, an article"
    assert pk.say(p, "Turn it into a series", journalism="Make a series") == "Make a series"


def test_a_renamed_word_and_reset():
    p = _project(kind="podcast")
    assert pk.words_line(p) == "Episode · Season · Main feed"
    pk.set_word(p, "chapter", "Show", "")
    assert pk.words_for(p, "chapter") == ("Show", "Shows")
    assert pk.say(p, "Delete Chapter · 2 chapters") == "Delete Show · 2 shows"
    pk.set_word(p, "chapter", "Episode", "Episodes")                  # back to the default
    assert pk.WORDS_KEY not in p.model_extra
    # A Novel can rename its words too; then its screens show them.
    n = _project()
    pk.set_word(n, "chapter", "Part", "Parts")
    assert not pk.unchanged(n) and pk.say(n, "Delete Chapter") == "Delete Part"


def test_the_true_story_tick_and_the_prompt_line():
    p = _project()
    assert pk.offers_true_story("novel") and not pk.offers_true_story("journalism")
    assert pk.prompt_line(p) == ""
    pk.set_true_story(p, True)
    assert pk.true_story(p) and "true story" in pk.prompt_line(p)
    assert pk.word(p, "characters", capital=True) == "People"
    pk.set_true_story(p, False)
    pk.set_kind(p, "podcast")
    assert pk.prompt_line(p).startswith("This project is a podcast.")
    assert pk.title_name(p) == "Night Shift (Podcast)"
    # The kind's line goes in front of the story memory in every prompt
    # that uses it; a Novel's block is unchanged (empty with no memory).
    from src.ai import story_memory
    assert story_memory.prompt_block(p).startswith("This project is a podcast.")
    pk.set_kind(p, "novel")
    assert story_memory.prompt_block(p) == ""
    assert story_memory.prompt_block(None) == ""


# ── Screens ───────────────────────────────────────────────────────────

def test_a_widget_handed_back_as_a_label_is_passed_over(app, tmp_path):
    """E.11: PyQt can hand back an older Python object for a newer widget at
    the same address; asking a frame for a label's words ended the app."""
    from PyQt6 import sip
    from PyQt6.QtWidgets import QFrame, QLabel, QWidget
    from src.ui import kind_words

    class Root(QWidget):
        def findChildren(self, kind, *_a):                         # noqa: N802
            return [taken_for_a_label, label] if kind is QLabel else []
    root = Root()
    taken_for_a_label, label = sip.cast(QFrame(root), QLabel), QLabel("Chapters", root)
    pk.set_current(_project(tmp_path, "podcast"))
    try:
        assert kind_words.kids(root, QLabel) == [label]           # reading it may crash, or not
        kind_words.relabel(root)
        assert label.text() == "Episodes"
    finally:
        pk.set_current(None)


@pytest.mark.parametrize("kind", list(WORDS))
def test_each_kind_shows_its_words_on_write_the_tree_the_menus_and_an_export(app, tmp_path, kind):
    from PyQt6.QtWidgets import QMenu
    from src.export import standard_manuscript
    from src.export.manuscript_exporter import ManuscriptExporter
    from src.ui import kind_words
    p = _project(tmp_path, kind)
    pk.set_current(p)
    kind_words.install_filter()
    me = _editor(app, p)
    try:
        kind_words.relabel(me)
        one = WORDS[kind]
        many = pk.words_for(p, "chapter")[1]
        shown = _shown(me)
        assert many in shown                                   # the sidebar's "Chapters"
        if kind != "novel":
            assert "Chapters" not in shown
        tree = me.manuscript_tree
        tree.rebuild()
        texts = [r.text(0) for r in tree.rows()]
        # J.1 (10 Dec): the add row is in the project's words, whatever is open
        assert texts[-1] == "＋ New subproject…"
        assert f"chapter(s)" in tree.rows()[0].toolTip(0) if kind == "novel" else \
            f"{pk.word(p, 'chapter')}(s)" in tree.rows()[0].toolTip(0)
        menu, _acts = tree.manuscript_menu(None)
        entries = [a.text() for a in menu.actions() if not a.isSeparator()]
        assert pk.say(p, "Turn main manuscript into a subproject…") in entries   # J.2
        # The chapter's own menu (built in the editor) as it opens.
        m = QMenu()
        m.addAction("Delete Chapter")
        m.addAction("Insert Before")
        m.show()
        app.processEvents()
        assert [a.text() for a in m.actions()] == [f"Delete {one}", "Insert Before"]
        m.close()
        # An export: the heading of a chapter with no title.
        bare = Chapter(id="x", number=3, title="")
        assert standard_manuscript.chapter_heading_lines(bare, 3) == [f"{one} 3"]
        out = tmp_path / "out.txt"
        ms = Manuscript(title="Night Shift", chapters=[Chapter(id="y", number=1, title="",
                                                                content="Text.")])
        assert ManuscriptExporter(ms).export_document(str(out), "txt", title_page=False)
        assert out.read_text().startswith(f"{one} 1")
    finally:
        _close(app, me)


def test_a_novel_write_screen_is_untouched(app):
    from src.ui import kind_words
    p = _project()
    pk.set_current(p)
    me = _editor(app, p)
    try:
        before = _shown(me)
        kind_words.refresh(type("W", (), {"current_project": p})())
        kind_words.relabel(me)
        assert _shown(me) == before
        assert not kind_words.active()
        assert me.property(kind_words.SRC + "t") is None             # nothing even recorded
    finally:
        _close(app, me)


def test_a_renamed_word_shows_everywhere_and_survives_save_and_reopen(app, tmp_path):
    from src.ui import kind_words
    p = _project(tmp_path, "podcast")
    pk.set_word(p, "chapter", "Show")
    p.save_project(p.project_path)
    q = WriterProject.load_project(p.project_path)
    assert pk.words_for(q, "chapter") == ("Show", "Shows")
    pk.set_current(q)
    me = _editor(app, q)
    try:
        kind_words.relabel(me)
        assert "Shows" in _shown(me)
        me.manuscript_tree.rebuild()
        tip = me.manuscript_tree.rows()[0].toolTip(0)
        assert "show(s)" in tip and "chapter" not in tip
        # Back to a Novel: every original comes back.
        pk.set_kind(q, "novel")
        kind_words.relabel(me)
        assert "Chapters" in _shown(me) and "Shows" not in _shown(me)
    finally:
        _close(app, me)


def test_message_boxes_and_the_status_bar_use_the_words(app):
    from PyQt6.QtWidgets import QMainWindow, QMessageBox
    from src.ui import kind_words
    p = _project(kind="video_series")
    pk.set_current(p)
    kind_words.install_filter()
    box = QMessageBox(QMessageBox.Icon.Information, "Move Chapters",
                      "Moved 2 chapter(s) into “The Fall”.")
    box.show()
    app.processEvents()
    if box.windowTitle():                          # macOS leaves a box's title out
        assert box.windowTitle() == "Move Videos"
    assert box.text() == "Moved 2 video(s) into “The Fall”."
    box.close()
    win = QMainWindow()
    kind_words._status_bar(win.statusBar())
    win.statusBar().showMessage("Chapter saved")
    assert win.statusBar().currentMessage() == "Video saved"
    pk.set_current(None)
    win.statusBar().showMessage("Chapter saved")
    assert win.statusBar().currentMessage() == "Chapter saved"


def test_the_kind_row_in_the_prose_profile(app, tmp_path):
    from src.ui.prose_profile_widget import ProseProfileWidget
    sys.path.insert(0, str(ROOT / "scripts"))
    import screen_harness
    w = ProseProfileWidget()
    p = _project(tmp_path)
    w.set_project(p)
    w.load_data(p.prose_profile)
    w.resize(1024, 600)
    w.show()
    app.processEvents()
    row = w.kind_row
    counts = screen_harness.count_widget(w)
    assert counts["buttons"] == 2 and counts["sections"] == 1        # N.14: + Add (Do not write), asked for 2 Dec; A.49: + Add (On purpose), agreed 6 Dec
    assert row.kind_combo.currentData() == "novel" and row.true_box.isVisibleTo(w)
    assert row.words_label.text() == "Chapter · Novella · Main manuscript"
    seen = []
    w.kind_changed.connect(lambda: seen.append(pk.kind_of(p)))
    row.kind_combo.setCurrentIndex(row.kind_combo.findData("journalism"))
    assert pk.kind_of(p) == "journalism" and seen == ["journalism"]
    assert not row.true_box.isVisibleTo(w)                            # always a true story
    assert "Nothing is removed" in row.notice.text() and row.notice.isVisibleTo(w)
    assert row.words_label.text() == "Article · Series · Main collection"
    row.undo()
    assert pk.kind_of(p) == "novel" and pk.KIND_KEY not in p.model_extra
    row.kind_combo.setCurrentIndex(row.kind_combo.findData("podcast"))
    row.toggle_words()
    one, many = row.edits["chapter"]
    one.setText("Show")
    one.textEdited.emit("Show")
    assert many.text() == "Shows" and pk.words_for(p, "chapter") == ("Show", "Shows")
    assert row.words_label.text().startswith("Show ·")
    row.true_box.setChecked(True)
    assert p.model_extra.get("true_story") is True
    row.reset()
    assert pk.words_for(p, "chapter") == ("Episode", "Episodes") and one.text() == "Episode"
    assert screen_harness.count_widget(w)["buttons"] == 1   # N.14: + Add
    w.close()


def test_the_new_project_box_asks_the_name_and_the_kind(app, monkeypatch):
    from PyQt6.QtWidgets import QDialog
    from src.ui import new_project_box as npb
    box = npb.NewProjectBox()
    assert box.kind() == "novel" and not box.create_btn.isEnabled()
    box.name_edit.setText("Valley Water")
    box.kind_combo.setCurrentIndex(box.kind_combo.findData("journalism"))
    assert box.create_btn.isEnabled() and "Articles" in box.about.text()
    assert box.chosen() == ("Valley Water", "journalism")
    monkeypatch.setattr(npb.NewProjectBox, "exec", lambda self: QDialog.DialogCode.Rejected)
    assert npb.ask() == ("", "novel")
    p = WriterProject(name="A")
    npb.set_kind(p, "novel")
    assert pk.KIND_KEY not in p.model_extra                        # a Novel writes nothing
    npb.set_kind(p, "podcast")
    assert p.model_extra[pk.KIND_KEY] == "podcast"


def test_the_final_sweep_uses_the_words(app):
    from src.ui import final_sweep
    s = final_sweep.Sweep.__new__(final_sweep.Sweep)
    assert final_sweep._w("chapter") == "chapter" and final_sweep._w("book") == "book"
    p = _project(kind="podcast")
    pk.set_current(p)
    assert final_sweep._w("chapter") == "episode" and final_sweep._w("book") == "show"
    assert final_sweep._say(final_sweep.MENU_TEXT) == "🧹 Final sweep of the show…"
    del s


# ── No fixed word left in the screens F.1 lists (its Outcome) ─────────

LISTED = ["src/ui/manuscript_tree.py", "src/ui/final_sweep.py", "src/ui/next_fixes.py",
          "src/ui/scorecard_widget.py", "src/ui/companion_panel.py",
          "src/export/standard_manuscript.py", "src/export/manuscript_exporter.py",
          "src/ui/project_kind_row.py", "src/ui/new_project_box.py", "src/ui/kind_words.py"]
# Literals that are not shown as they are: a lookup of the editor's own
# entry, the ODS file's XML header, and the Kind row's "Stands for" column,
# which names each word by its Novel name on purpose.
ALLOWED = {("src/ui/manuscript_tree.py", "Delete Chapter"),
           ("src/export/manuscript_exporter.py", "<?xml"),
           *(("src/ui/project_kind_row.py", t) for t in
             ("Chapter", "Novella", "Main manuscript", "Manuscript (main", "Book (the"))}
FIXED = re.compile(r"\b(Chapter|Novella|Manuscript)s?\b")
CALLS = {"say", "_say", "word", "_w"}


def _fixed_words(path: Path):
    tree = ast.parse(path.read_text())
    parents = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    docs = {n.body[0].value for n in ast.walk(tree)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))
            and n.body and isinstance(n.body[0], ast.Expr)
            and isinstance(n.body[0].value, ast.Constant)}
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Constant) and isinstance(n.value, str)) or n in docs \
                or not FIXED.search(n.value):
            continue
        p, ok = n, False
        while p in parents and not ok:
            p = parents[p]
            if isinstance(p, ast.Call):
                f = p.func
                ok = (f.id if isinstance(f, ast.Name) else getattr(f, "attr", "")) in CALLS
        if not ok:
            yield n.lineno, n.value


def test_no_fixed_chapter_or_novella_left_in_the_listed_screens():
    left = []
    for rel in LISTED:
        for line, text in _fixed_words(ROOT / rel):
            if not any(rel == f and text.startswith(t) for f, t in ALLOWED):
                left.append(f"{rel}:{line}: {text[:60]!r}")
    assert left == [], left


# ── The main window ───────────────────────────────────────────────────

@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: QMessageBox.StandardButton.No))
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win.resize(1280, 800)
    win.show()
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    try:
        win._autosave_timer.stop()
    except Exception:
        pass
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def test_the_main_window_follows_the_kind_and_changing_it_back(app, main_window, tmp_path, monkeypatch):
    win = main_window
    p = _project(tmp_path, "podcast")
    p.save_project(p.project_path)
    win.current_project = WriterProject.load_project(p.project_path)
    win._load_project_into_ui()
    app.processEvents()
    assert pk.current() is win.current_project
    assert "Night Shift (Podcast)" in win.windowTitle()
    me = win.manuscript_editor
    tree = me.manuscript_tree
    texts = [r.text(0) for r in tree.rows()]
    assert texts[-1] == "＋ New subproject…"                  # J.1: the project's words
    assert "Episodes" in _shown(me)
    # What is put in the list later is said in the kind's words when a part opens (E.2, E.11).
    from PyQt6.QtWidgets import QLabel
    late = QLabel("Chapters", me.left_panel)
    me.chapter_switched.emit()
    assert late.text() == "Episodes"
    late.setParent(None)
    row = win.prose_profile_widget.kind_row
    assert row.kind_combo.currentData() == "podcast"
    # Changed in the Prose Profile: the screens follow, nothing reloaded.
    row.kind_combo.setCurrentIndex(row.kind_combo.findData("novel"))
    app.processEvents()
    assert pk.kind_of(win.current_project) == "novel"
    assert "Chapters" in _shown(me) and "Episodes" not in _shown(me)
    assert "(Podcast)" not in win.windowTitle()
    texts = [r.text(0) for r in tree.rows()]
    assert texts[-1] == "＋ New subproject…"                    # J.1: the project's words
    # File ▸ New Project: the kind chosen in the box.
    from src.ui import new_project_box
    monkeypatch.setattr(new_project_box, "ask", lambda parent=None: ("Valley Water", "journalism"))
    win._new_project()
    app.processEvents()
    assert pk.kind_of(win.current_project) == "journalism"
    assert win.prose_profile_widget.kind_row.kind_combo.currentData() == "journalism"
