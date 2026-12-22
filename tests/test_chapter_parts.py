"""SP.17: a chapter's editor built as named steps (``src/ui/chapter_parts.py``).

``ChapterEditor._init_ui`` was moved, as it was, into ``STEPS``. An editor
made through the steps has the parts it had before the move (written down
then, in ``tests/data/chapter_editor_parts.json``); an editor built a step a
turn with no chapter and given one afterwards (``spare_editor.give``) is the
same as one made at once; one given its chapter after any number of steps is
finished first; and none is a window at any step. Counted, never timed."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

DATA = Path(__file__).resolve().parent / "data" / "chapter_editor_parts.json"
RECORD = "WRITINGAID_RECORD_CHAPTER_PARTS"       # set once, before the move, to write DATA
TEXT = ("## The harbour\n\nMara Venn walked to the the harbour tommorow. She recieve a note.\n\n"
        "The rain came in slow and grey across the water, and the boats knocked together. "
        "It was very really quite late.\n\nTobin Quill waited by the old bridge.")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.utils import proofing
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)
    yield
    from PyQt6 import sip
    for w in MADE:
        if not sip.isdeleted(w):
            sip.delete(w)
    MADE.clear()


MADE = []


def chapter(n=1, text=TEXT):
    from src.models.project import Chapter
    return Chapter(id=f"c{n}", number=n, title=f"Chapter {n}", content=text)


def project():
    from src.models.project import WriterProject
    return WriterProject(name="Harbour")


def holder():
    """A visible parent, as the editors' container is in the window."""
    from PyQt6.QtWidgets import QWidget
    w = QWidget()
    w.resize(1200, 800)
    w.show()
    MADE.append(w)
    return w


def parts(ce):
    """Every part's kind and name, in Qt's order; every action's words and
    keys; the panel's tabs."""
    from PyQt6.QtGui import QAction
    from PyQt6.QtWidgets import QWidget
    from src.ui.kind_words import kids
    widgets = [[w.metaObject().className(), w.objectName()] for w in kids(ce, QWidget)]
    actions = [[a.text(), a.shortcut().toString()] for a in kids(ce, QAction)]
    tabs = [ce.right_panel.tabText(i) for i in range(ce.right_panel.count())]
    return {"widgets": widgets, "actions": actions, "tabs": tabs}


def at_once(par=None, ch=None, pr=None):
    from src.ui.manuscript_editor import ChapterEditor
    ce = ChapterEditor(ch or chapter(), project=pr or project(), parent=par)
    MADE.append(ce)
    return ce


def in_steps(app, par, ch=None, pr=None, steps=None):
    """An editor with no chapter, ``steps`` of its parts built a turn at a
    time (all when None), then given ``ch``."""
    from src.ui import chapter_parts, spare_editor
    from src.ui.manuscript_editor import ChapterEditor
    ce = ChapterEditor(None, project=pr or project(), parent=par)
    MADE.append(ce)
    for _ in range(len(chapter_parts.STEPS) if steps is None else steps):
        chapter_parts.step(ce)
        app.processEvents()
    spare_editor.give(ce, ch or chapter())
    return ce


def finished(app, ce):
    for _ in range(5000):
        check = ce.editor.first_check
        if not (check.active or check._later):
            return
        app.processEvents()
    raise AssertionError("the check never ended")


def marks(ce):
    errors = ce.editor.writing_highlighter._errors       # finishes the check first (SP.5)
    found = [(n, e) for n, kept in errors.items() for e in kept] if isinstance(errors, dict) \
        else [(0, e) for e in errors]
    return sorted((n, e.error_type.value, e.start, e.end) for n, e in found)


# ── Step 3: the move changes nothing ───────────────────────────────────

def test_the_steps_are_todays_seams_in_todays_order():
    from src.ui import chapter_parts
    assert chapter_parts.NAMES == ("tools", "page", "status", "panel", "planner", "style_menu",
                                   "feedback", "companion", "tabs", "frame", "in_editor",
                                   "ribbon")


def test_an_editor_made_through_the_steps_has_the_parts_it_had_before_the_move(app):
    got = parts(at_once(holder()))
    if os.environ.get(RECORD):
        DATA.write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    assert got == json.loads(DATA.read_text(encoding="utf-8"))


def test_no_chapter_builds_nothing_and_loads_nothing(app):
    from src.ui import chapter_parts
    from src.ui.manuscript_editor import ChapterEditor
    ce = ChapterEditor(None, project=project(), parent=holder())
    MADE.append(ce)
    assert chapter_parts.done(ce) == 0 and ce.chapter is None
    assert not hasattr(ce, "editor") and not ce.isWindow() and not ce.isVisible()


# ── Danger 6: built in steps is built the same ──────────────────────────

def test_built_in_steps_and_given_a_chapter_is_the_same_as_made_at_once(app):
    par = holder()
    old, new = at_once(par), in_steps(app, par)
    assert parts(new) == parts(old)
    finished(app, old)
    finished(app, new)
    assert new.title_edit.toPlainText() == old.title_edit.toPlainText() == "Chapter 1"
    assert new.editor.toPlainText() == old.editor.toPlainText() == TEXT
    assert new.word_count_label.text() == old.word_count_label.text()
    assert marks(new) == marks(old) and marks(old)
    assert new.chapter.id == "c1"


# ── Danger 7: taken half built ─────────────────────────────────────────

def test_taken_after_any_number_of_steps_is_finished_first(app):
    from src.ui import chapter_parts
    par = holder()
    whole = parts(at_once(par))
    for n in range(len(chapter_parts.STEPS) + 1):
        ce = in_steps(app, par, steps=n)
        assert chapter_parts.built(ce)
        assert parts(ce) == whole, n
        assert ce.editor.toPlainText() == TEXT


# ── Danger 10: never a window ──────────────────────────────────────────

def test_never_a_window_at_any_step(app):
    from src.ui import chapter_parts
    from src.ui.manuscript_editor import ChapterEditor
    ce = ChapterEditor(None, project=project(), parent=holder())
    MADE.append(ce)
    seen = [ce.isWindow()]
    while not chapter_parts.built(ce):
        chapter_parts.step(ce)
        app.processEvents()
        seen.append(ce.isWindow() or ce.isVisible())
    assert seen == [False] * (len(chapter_parts.STEPS) + 1)
