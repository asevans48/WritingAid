"""SP.14: a chapter that has not changed keeps its marks. The marks drawn
from what was kept are the marks a fresh check gives, every one, field by
field, in the same order; nothing kept is used when anything they are made
from changed. Counts, never times; fake models; the store in ``tmp_path``."""

from __future__ import annotations

import json
import os
import random
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT / "scripts", ROOT / "tests"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from src.data import kept_work  # noqa: E402
from src.ui import first_check  # noqa: E402
from src.utils import kept_marks, proofing, room  # noqa: E402
from src.utils.editor_flags import FlagRules  # noqa: E402
from test_read_cache import main_window  # noqa: E402,F401  (a window on a scratch home)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv(kept_work.SWITCH, raising=False)
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)
    kept_work.reset_for_tests()
    room.reset()
    room.set_for_tests(disk_mb=50)
    for k in kept_marks.counts:
        kept_marks.counts[k] = 0
    yield tmp_path
    from PyQt6 import sip
    for ed in OPEN:
        if not sip.isdeleted(ed):
            sip.delete(ed)
    OPEN.clear()
    kept_work.reset_for_tests()
    room.reset()


OPEN: List[Any] = []


def chapter_text(words: int = 1500, seed: int = 7) -> str:
    import speed_samples
    text = speed_samples.ordinary_text(words, ["Mara Venn", "Tobin Quill"], random.Random(seed))
    lines = text.split("\n")
    for n in range(3, len(lines), 9):                # something to find all the way down
        lines[n] += " She recieve the the tommorow note, very very quickly."
    for n in range(5, len(lines), 20):
        lines[n] = "## The *harbour* at **night**"
    return "\n".join(lines)


TEXT = chapter_text()


def saved_project(home: Path, text: str = TEXT) -> Any:
    from src.models.project import Chapter, WriterProject
    p = WriterProject(name="Harbour")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="One", content=text),
                             Chapter(id="c2", number=2, title="Two", content=chapter_text(800, 3))]
    folder = home / "projects"
    folder.mkdir(exist_ok=True)
    path = folder / "harbour.writerproj"
    p.save_project(str(path))
    p.project_path = str(path)
    return p


def open_chapter(app, project: Any, number: int = 0, *, style: bool = False,
                 before=None) -> Any:
    """A chapter opened as the window opens one, and checked to its end; what
    is to be kept is written."""
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(project.manuscript.chapters[number], project=project)
    ed.resize(1200, 800)
    OPEN.append(ed)
    if before is not None:
        before(ed)
    let_run(app, ed)
    return ed


def let_run(app, ed) -> None:
    from PyQt6.QtCore import QEvent
    for _ in range(5000):
        if not (ed.editor.first_check.active or ed.editor.first_check._later):
            break
        app.processEvents()
    for _ in range(10):
        app.processEvents()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


def marks(ed) -> Dict[int, List[Dict[str, Any]]]:
    """Every paragraph's marks, every field, in order."""
    hl = ed.editor.writing_highlighter
    out = {}
    for n, errors in sorted(hl._errors.items()):
        out[n] = [{k: (v.value if hasattr(v, "value") else v) for k, v in vars(e).items()}
                  for e in errors]
    return out


def kept_files(home: Path) -> List[Path]:
    base = home / ".creativeos" / "kept"
    return sorted(base.rglob("*.json")) if base.exists() else []


def fresh_marks(app, project, number=0, before=None):
    """The same chapter opened with the store off: a fresh check."""
    kept_work.reset_for_tests()
    os.environ[kept_work.SWITCH] = "off"
    try:
        return marks(open_chapter(app, project, number, before=before))
    finally:
        os.environ.pop(kept_work.SWITCH, None)
        kept_work.reset_for_tests()


@pytest.fixture
def flags_called(monkeypatch):
    called = []
    real = FlagRules.paragraph_flags

    def counted(self, text, *a, **k):
        called.append(text)
        return real(self, text, *a, **k)
    monkeypatch.setattr(FlagRules, "paragraph_flags", counted)
    return called


# ── The same marks ─────────────────────────────────────────────────────

@pytest.mark.parametrize("sample", ["ordinary", "random", "kind_podcast", "kind_video_series"])
def test_the_same_marks_from_what_was_kept(app, home, sample, flags_called):
    import speed_samples
    text = {"ordinary": TEXT,
            "random": speed_samples.random_text(1200, random.Random(5)),
            "kind_podcast": TEXT, "kind_video_series": TEXT}[sample]
    project = saved_project(home, text)
    if sample.startswith("kind_"):
        from src.models import project_kind as pk
        project.manuscript.kind = sample[5:] if hasattr(project.manuscript, "kind") else None
    first = marks(open_chapter(app, project))
    assert kept_files(home), "nothing was kept"
    kept_work.reset_for_tests()                       # as a new run: from the file
    flags_called.clear()
    again = open_chapter(app, project)
    assert flags_called == [] or kept_marks.counts["checked"] < len(first)
    assert marks(again) == first
    assert marks(again) == fresh_marks(app, project)


def test_focus_and_get_error_at_are_the_same(app, home):
    project = saved_project(home)

    def focus(ed):
        ed._focus_action.setChecked(True)
    first = open_chapter(app, project, before=focus)
    hl = first.editor.writing_highlighter
    kept_work.reset_for_tests()
    again = open_chapter(app, project, before=focus)
    hl2 = again.editor.writing_highlighter
    assert marks(again) == marks(first)
    for n, errors in hl._errors.items():
        for e in errors:
            a, b = hl.get_error_at(n, e.start), hl2.get_error_at(n, e.start)
            assert (a and vars(a)) == (b and vars(b))


# ── Not checked again ──────────────────────────────────────────────────

def test_no_paragraph_checked_when_nothing_changed(app, home, flags_called):
    project = saved_project(home)
    open_chapter(app, project)
    kept_work.reset_for_tests()                       # from disk
    flags_called.clear()
    open_chapter(app, project)
    assert flags_called == []
    assert kept_marks.counts["kept"] > 0


def test_again_in_the_same_run_from_memory_no_file_read(app, home, flags_called, monkeypatch):
    project = saved_project(home)
    open_chapter(app, project)
    read = []
    real = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (
        read.append(str(self)) if "kept" in str(self) else None) or real(self, *a, **k))
    flags_called.clear()
    open_chapter(app, project)
    assert flags_called == [] and read == []


def test_a_chapter_changed_while_shut_is_checked_as_before(app, home, flags_called):
    """Every mark depends on the whole chapter too (names, the chapter's
    counts, its spelling, acronyms), so only the whole chapter is kept: one
    paragraph changed and every paragraph is checked, and the repeated words
    are the fresh ones."""
    project = saved_project(home)
    open_chapter(app, project)
    ch = project.manuscript.chapters[0]
    ch.content = ch.content + "\n" + " ".join(["lantern"] * 12)
    flags_called.clear()
    ed = open_chapter(app, project)
    assert kept_marks.counts["kept"] == 0 and flags_called
    assert marks(ed) == fresh_marks(app, project)


# ── Each input changed ─────────────────────────────────────────────────

def _dictionary(ed):
    ed.editor.spell_checker.add_word("recieve")


def _ignored(ed):
    ed.editor.writing_highlighter._ignored_words["tommorow"] = {
        __import__("src.utils.editor_flags", fromlist=["x"]).ErrorType.SPELLING}


def _style_on(ed):
    ed._check_actions["style"].setChecked(True)


def _spelling_off(ed):
    ed._check_actions["spell"].setChecked(False)


def _drafting(ed):
    ed.editor.writing_highlighter.phase = "drafting"


def _focus(ed):
    ed._focus_action.setChecked(True)


def _focus_number(ed):
    ed.editor.writing_highlighter.focus_per_paragraph = 1


def _style_ignored(ed):
    ed.editor.writing_highlighter._style_ignored.add(("adverb", "quickly"))


def _repeats(ed):
    ed.editor.overuse_detector.threshold = 2


def _model_said(ed):
    ed.editor.overuse_detector._verdicts["w:the"] = (True, "a model's reason")


def _ear_off(ed):
    ed.editor.writing_highlighter._ear_off = True


INPUTS = {"a word added to the dictionary": _dictionary, "a word ignored": _ignored,
          "style checks on": _style_on, "spelling off": _spelling_off,
          "the drafting stage": _drafting, "Focus": _focus, "Focus's number": _focus_number,
          "a style flag ignored": _style_ignored, "the repeated words' setting": _repeats,
          "a model's verdict on a repeated word": _model_said,
          "the ear checks off for a transcript": _ear_off}


@pytest.mark.parametrize("name", list(INPUTS))
def test_each_input_changed_uses_nothing_kept(app, home, name, flags_called):
    project = saved_project(home)
    open_chapter(app, project)
    kept_work.reset_for_tests()

    def change(ed):
        INPUTS[name](ed)
        ed.editor.writing_highlighter.rehighlight()
    flags_called.clear()
    ed = open_chapter(app, project, before=change)
    assert kept_marks.counts["kept"] == 0 or flags_called
    assert marks(ed) == fresh_marks(app, project, before=change)


@pytest.mark.parametrize("name", ["a name added to the project", "a style sheet rule",
                                  "a pattern marked intended", "the project's spelling"])
def test_each_project_input_changed_uses_nothing_kept(app, home, name, flags_called):
    from src.models.project import Character
    project = saved_project(home)
    open_chapter(app, project)
    kept_work.reset_for_tests()
    if name == "a name added to the project":
        project.characters.append(Character(id="ch-recieve", name="Recieve",
                                            character_type="minor"))
    elif name == "a style sheet rule":
        from src.ai import style_sheet as ss
        assert ss.add(project, "allow recieve") is not None
    elif name == "a pattern marked intended":
        from src.data import readiness_state as rs
        state = rs.own(project) if hasattr(rs, "own") else rs.load(project)
        state.setdefault("dismissed", {})["spelling|recieve"] = {"why": "intended"}
        rs.save(project, state)
    else:
        from src.utils import spelling_auto
        spelling_auto._override["mode"] = "british"
    try:
        kept_marks.counts["kept"] = 0
        ed = open_chapter(app, project)
        assert kept_marks.counts["kept"] == 0
        assert marks(ed) == fresh_marks(app, project)
    finally:
        if name == "the project's spelling":
            from src.utils import spelling_auto
            spelling_auto._override["mode"] = ""


def test_a_models_verdict_changed_checks_that_paragraph_again(app, home):
    from src.ai import flag_judge as fj
    project = saved_project(home)
    first = open_chapter(app, project)
    hl = first.editor.writing_highlighter
    n, e = next((n, e) for n, es in hl._errors.items() for e in es
                if e.error_type.value == "spelling")
    fj.remember({fj.key("spelling", e.word): (False, "a name")})
    try:
        kept_work.reset_for_tests()
        ed = open_chapter(app, project)
        assert kept_marks.counts["checked"] >= 1
        assert marks(ed) == fresh_marks(app, project)
    finally:
        with fj._LOCK:
            fj._CACHE.pop(fj.key("spelling", e.word), None)


def test_a_source_file_changed_uses_nothing_kept(app, home, monkeypatch, flags_called):
    project = saved_project(home)
    open_chapter(app, project)
    kept_work.reset_for_tests()
    monkeypatch.setattr(kept_marks.KIND, "_code", "a later version")
    flags_called.clear()
    open_chapter(app, project)
    assert kept_marks.counts["kept"] == 0 and flags_called


# ── Not kept half done ─────────────────────────────────────────────────

def test_a_chapter_left_before_its_check_ended_keeps_nothing(app, home):
    from src.ui.manuscript_editor import ChapterEditor
    project = saved_project(home, chapter_text(6000))
    ed = ChapterEditor(project.manuscript.chapters[0], project=project)
    ed.resize(1200, 800)
    assert ed.editor.first_check.active
    from PyQt6 import sip
    sip.delete(ed)
    for _ in range(20):
        app.processEvents()
    assert kept_files(home) == []


def test_a_word_being_typed_keeps_nothing(app, home):
    project = saved_project(home)

    def typing(ed):
        ed.editor.writing_highlighter._typing = (0, 3)
    open_chapter(app, project, before=typing)
    assert kept_files(home) == []


# ── Nothing private, no sentence; nothing beside the project ───────────

def test_no_run_of_three_words_of_the_chapter_is_kept(app, home):
    project = saved_project(home)
    open_chapter(app, project)
    kept = " ".join(p.read_text(encoding="utf-8") for p in kept_files(home)).lower()
    words = re.findall(r"[a-z']+", TEXT.lower())
    for i in range(len(words) - 2):
        assert " ".join(words[i:i + 3]) not in kept


def test_nothing_in_or_beside_the_project_changes(app, home):
    project = saved_project(home)
    folder = Path(project.project_path).parent
    before = {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*")
              if p.is_file()}
    kept_work.written.clear()
    open_chapter(app, project)
    written = list(kept_work.written)
    kept_work.reset_for_tests()
    open_chapter(app, project)
    assert kept_files(home) and written
    assert kept_work.written == []                    # the same again: nothing written
    kept = (home / ".creativeos" / "kept").resolve()
    for path in written:
        assert kept in Path(path).resolve().parents, path
    assert {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*")
            if p.is_file()} == before


def test_a_damaged_file_is_checked_as_before(app, home, flags_called):
    project = saved_project(home)
    open_chapter(app, project)
    for p in kept_files(home):
        p.write_text("{cut", encoding="utf-8")
    kept_work.reset_for_tests()
    flags_called.clear()
    ed = open_chapter(app, project)
    assert flags_called and kept_marks.counts["kept"] == 0
    assert marks(ed) == fresh_marks(app, project)


# ── K8 and K11, in the window ──────────────────────────────────────────

def _in_window(win, app, path):
    from src.models.project import WriterProject
    win.current_project = WriterProject.load_project(str(path))
    win._load_project_into_ui()
    app.processEvents()
    return win.current_project


def _settle(app, win):
    ce = win.manuscript_editor.current_chapter_editor
    if ce is not None:
        let_run(app, ce)


def test_no_kept_file_between_a_click_and_its_save(app, home, main_window):
    project = saved_project(home)
    win = main_window
    p = _in_window(win, app, project.project_path)
    win.manuscript_editor.open_chapter(p.manuscript.chapters[0].id)
    _settle(app, win)
    kept_work.written.clear()
    win.manuscript_editor.open_chapter(p.manuscript.chapters[1].id)   # the left one is saved in it
    assert kept_work.written == []
    win._save_project()
    assert kept_work.written == []
    _settle(app, win)
    assert kept_work.written                          # kept afterwards, in a quiet turn


def test_every_file_in_and_beside_the_project_is_the_same_with_the_store_on_or_off(
        app, home, main_window, tmp_path_factory):
    """Rule 11, danger K11: open, type, change chapter, save, with the store on
    and off; every file in and beside the project the same (the times a save
    writes aside), and no new file."""
    from PyQt6.QtTest import QTest
    import shutil
    project = saved_project(home)
    folder = Path(project.project_path).parent
    got = {}
    for store in ("on", "off"):
        copy = tmp_path_factory.mktemp(f"copy_{store}") / "projects"
        shutil.copytree(folder, copy)
        if store == "off":
            os.environ[kept_work.SWITCH] = "off"
        try:
            kept_work.reset_for_tests()
            win = main_window
            p = _in_window(win, app, copy / "harbour.writerproj")
            win.manuscript_editor.open_chapter(p.manuscript.chapters[0].id)
            _settle(app, win)
            ed = win.manuscript_editor.current_chapter_editor.editor
            cursor = ed.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            ed.setTextCursor(cursor)
            QTest.keyClicks(ed, " The lamps were lit.")
            _settle(app, win)
            win.manuscript_editor.open_chapter(p.manuscript.chapters[1].id)
            _settle(app, win)
            win._save_project()
            app.processEvents()
            got[store] = {_nameless(str(f.relative_to(copy))): _timeless(f.read_bytes()).replace(
                              str(copy.parent).encode(), b"<copy>")
                          for f in sorted(copy.rglob("*")) if f.is_file()}
        finally:
            os.environ.pop(kept_work.SWITCH, None)
    assert got["on"].keys() == got["off"].keys()
    for name in got["on"]:
        assert got["on"][name] == got["off"][name], name


def _nameless(name: str) -> str:
    """A backup's name with the moment it was made taken out."""
    return re.sub(r"backup_\d{8}_\d{6}(_\d+)?", "backup_<when>", name)


def _timeless(data: bytes) -> bytes:
    """A saved file with the moments it was saved at taken out."""
    return re.sub(rb'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?', b"<when>", data)


def test_a_chapter_opened_again_in_the_window_draws_from_what_was_kept(
        app, home, main_window, flags_called):
    """In the window, as the measuring script does it: a chapter, another,
    the first again. The third opening checks no paragraph."""
    project = saved_project(home)
    win = main_window
    p = _in_window(win, app, project.project_path)
    win.manuscript_editor.open_chapter(p.manuscript.chapters[0].id)
    _settle(app, win)
    win.manuscript_editor.open_chapter(p.manuscript.chapters[1].id)
    _settle(app, win)
    flags_called.clear()
    kept_marks.counts["kept"] = 0
    win.manuscript_editor.open_chapter(p.manuscript.chapters[0].id)
    _settle(app, win)
    assert flags_called == [] and kept_marks.counts["kept"]

