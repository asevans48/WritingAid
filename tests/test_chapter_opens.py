"""SP.5: a chapter's page is shown first and checked straight after.

``do_initial_check`` still checks a whole chapter in one go, as opening one
did, so it is what the new way is held to: the same marks, the same flags in
the same order, whatever the writer does before the last paragraph is
checked. The work is counted; nothing here asserts a time."""

from __future__ import annotations

import ast
import os
import random
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT / "scripts", ROOT / "tests"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from src.ui import enhanced_text_editor as ete  # noqa: E402
from src.ui import first_check  # noqa: E402
from src.ui.enhanced_text_editor import CheckMode, EnhancedTextEditor, ErrorType  # noqa: E402
from src.utils import proofing  # noqa: E402
from test_after_typing import KEYS, act, do, pause, shown  # noqa: E402
from test_read_cache import main_window  # noqa: E402,F401  (a window on a scratch home)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    """No LanguageTool, and an error in a slot is a failure, not a line printed."""
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)
    raised = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: raised.append(a))
    real = first_check.FirstCheck._turn

    def turn(self):
        import builtins
        said = []
        monkeypatch.setattr(builtins, "print", lambda *a, **k: said.append(a))
        try:
            real(self)
        finally:
            monkeypatch.setattr(builtins, "print", PRINT)
        raised.extend(a for a in said if "[first check]" in str(a))
    PRINT = print
    monkeypatch.setattr(first_check.FirstCheck, "_turn", turn)
    yield
    from PyQt6 import sip
    for editor in OPEN:                              # else their slices run in the next test
        if not sip.isdeleted(editor):
            sip.delete(editor)
    OPEN.clear()
    assert raised == []


OPEN = []


def chapter_text(words=5000, seed=7):
    import speed_samples
    text = speed_samples.ordinary_text(words, ["Mara Venn", "Tobin Quill"], random.Random(seed))
    lines = text.split("\n")
    for n in range(3, len(lines), 9):                # something to find all the way down
        lines[n] += " She recieve the the tommorow note."
    for n in range(5, len(lines), 20):
        lines[n] = "## The *harbour* at **night**"
    return "\n".join(lines)


TEXT = chapter_text()


def opened(text=TEXT, at_once=False, monkeypatch=None, project=None):
    """A chapter just opened (no event has run); ``at_once``: as before SP.5."""
    from src.models.project import Chapter, WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    if at_once:
        with pytest.MonkeyPatch.context() as m:
            m.setattr(first_check, "open_chapter", lambda ed: ed.do_initial_check())
            return opened(text, project=project)
    made = ChapterEditor(Chapter(id="c1", number=1, title="One", content=text),
                         project=project or WriterProject(name="t"))
    made.resize(1200, 800)
    OPEN.append(made)
    return made


def left(ed):
    """The paragraphs still to check, by number."""
    check, out, block = ed.first_check, [], ed.document().begin()
    while check.active and block.isValid():
        if check._waits(block) is not None:
            out.append(block.blockNumber())
        block = block.next()
    return out


def let_run(app, ed):
    for _ in range(5000):
        if not (ed.first_check.active or ed.first_check._later):
            return
        app.processEvents()
    raise AssertionError("the check never ended")


@pytest.fixture
def counted(monkeypatch):
    """Paragraph numbers, in the order they were checked."""
    seen = []
    real = ete.WritingHighlighter.paragraph_flags

    def counting(self, text, number=0, position=0):
        seen.append(number)
        return real(self, text, number, position)
    monkeypatch.setattr(ete.WritingHighlighter, "paragraph_flags", counting)
    return seen


# ── The page first ────────────────────────────────────────────────────

def test_the_top_is_checked_as_it_opens_and_every_paragraph_once(app, counted):
    ed = opened().editor
    blocks = ed.document().blockCount()
    waiting = left(ed)
    assert counted == list(range(len(counted)))      # from the top …
    assert waiting == list(range(len(counted), blocks))
    assert 0 < len(counted) < blocks // 2
    let_run(app, ed)
    assert sorted(counted) == list(range(blocks))    # … and each of them once
    assert left(ed) == []


@pytest.mark.parametrize("size", [(1024, 600), (1440, 900), (2560, 1440)])
def test_what_the_window_shows_is_checked_before_it_is_shown(app, main_window, size):
    from src.models.project import Chapter, WriterProject
    win = main_window
    win.current_project = p = WriterProject(name="t")
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="One", content=TEXT)]
    win.resize(*size)
    win._load_project_into_ui()
    app.processEvents()
    assert win.manuscript_editor.open_chapter("c1")
    ed = win.manuscript_editor.current_chapter_editor.editor
    waiting = left(ed)
    ed.first_check._timer.stop()
    app.processEvents()                              # laid out and painted, nothing more checked
    from PyQt6.QtCore import QPoint
    last = ed.cursorForPosition(QPoint(5, ed.viewport().height() - 1)).blockNumber()
    assert waiting and waiting[0] > last > 0
    ed.first_check.finish()


def test_headings_and_bold_are_drawn_for_the_whole_chapter_at_once(app):
    """Nothing on the page changes its height when its marks arrive."""
    new, old = opened().editor, opened(at_once=True).editor

    def letters(ed):
        return [f[:3] + f[6:] for f in shown_now(ed) if f[6] or f[7] > 400 or f[8]]
    assert left(new)
    sized = letters(new)
    assert {f[0] for f in sized} & set(left(new))
    assert {f[0] for f in sized if f[3] > 12} == {f[0] for f in letters(old) if f[3] > 12}
    new.show()
    app.processEvents()
    new.first_check._timer.stop()
    tall = new.document().size().height()
    new.first_check.finish()
    assert new.document().size().height() == tall


def shown_now(ed):
    drawn, block = [], ed.document().begin()
    while block.isValid():
        for f in block.layout().formats():
            c = f.format
            drawn.append((block.blockNumber(), f.start, f.length, c.background().color().name(),
                          c.underlineColor().name(), c.underlineStyle(), c.fontPointSize(),
                          c.fontWeight(), c.fontItalic()))
        block = block.next()
    return drawn


@pytest.mark.parametrize("text", [TEXT, chapter_text(20000, 3), "", "\n", "One line, recieve."])
def test_the_marks_and_the_flags_are_the_same_in_the_end(app, text):
    new, old = opened(text).editor, opened(text, at_once=True).editor
    let_run(app, new)
    assert shown(new) == shown(old)
    assert list(new.writing_highlighter._kept_errors) == list(old.writing_highlighter._errors)
    assert not new.first_check._timer.isActive()


def test_a_scripts_cues_are_the_same(app):
    from src.models import project_kind as pk
    from src.models.project import WriterProject
    text = "\n".join(f"[MUSIC: the theme, {n}]\nMARA: The lantern hung by the pier, {n}. I recieve it."
                     for n in range(120))
    projects = []
    for _ in range(2):
        p = WriterProject(name="t")
        pk.set_kind(p, "podcast")
        projects.append(p)
    new, old = opened(text, project=projects[0]).editor, opened(text, True, project=projects[1]).editor
    assert left(new)
    let_run(app, new)
    assert shown(new) == shown(old)


# ── Whoever reads the flags ───────────────────────────────────────────

def collected(ed):
    from src.ai import flag_judge
    return flag_judge.collect(ed.writing_highlighter, ed.document(), 60)


def candidates(ed):
    from src.ai import companion
    return companion.fix_candidates(ed.writing_highlighter, ed.document(), text=ed.toPlainText())


def fix_all_places(ed):
    from src.ui import fix_all
    error = error_at(ed, "recieve")
    return [(p.start, p.end, p.found, p.replacement) for p in fix_all.places(ed, error, "receive")]


def error_at(ed, word):
    at = ed.toPlainText().rindex(word)               # the last: far from what is in view
    block = ed.document().findBlock(at)
    return ed.writing_highlighter.get_error_at(block.blockNumber(), at - block.position())


def a_phrase(ed):
    return [(e.word, e.start, e.suggestions) for n in range(ed.document().blockCount())
            for e in [ed.writing_highlighter.phrase_error_at(n, 6)] if e is not None]


READERS = {
    "what a model is asked to judge": collected,
    "the fixes that matter most": candidates,
    "fix all": fix_all_places,
    "the card and the right-click menu": lambda ed: vars(error_at(ed, "recieve")),
    "a repeated phrase under the pointer": a_phrase,
    "every flag": lambda ed: shown(ed)[1],
}


@pytest.mark.parametrize("reader", READERS)
def test_a_reader_that_comes_early_sees_every_flag(app, reader):
    new, old = opened().editor, opened(at_once=True).editor
    for ed in (new, old):
        ed.writing_highlighter._style_mode = CheckMode.OFF
    assert left(new)
    got = READERS[reader](new)
    assert got == READERS[reader](old) and got


def test_the_review_after_a_chapter_opens_finishes_the_check(app, monkeypatch):
    from src.ai import flag_judge, repetition_judge
    sent = {}
    monkeypatch.setattr(flag_judge, "enabled", lambda: True)
    monkeypatch.setattr(repetition_judge, "enabled", lambda: True)
    for worker, name in ((ete._FlagReviewWorker, "flags"), (ete._RepetitionWorker, "repeats")):
        monkeypatch.setattr(worker, "start", lambda self: None)
        real = worker.__init__
        monkeypatch.setattr(worker, "__init__", lambda self, items, *a, _r=real, _n=name:
                            sent.setdefault(_n, []).append(items) or _r(self, items, *a))
    new, old = opened().editor, opened(at_once=True).editor
    for ed in (new, old):
        ed._start_flag_review()
        ed._start_repetition_review(flags=False)
    assert sent["flags"][0] == sent["flags"][1] and sent["repeats"][0] == sent["repeats"][1]
    assert left(new) == []


def test_one_word_asked_about_checks_one_paragraph(app, counted):
    ed = opened().editor
    counted.clear()
    assert error_at(ed, "recieve").word == "recieve"
    assert len(counted) == 1 and left(ed)


def test_the_spelling_setting_is_looked_up_once_a_turn_not_once_a_word(app, tmp_path,
                                                                       monkeypatch):
    """SP.20: the setting for British spellings is worked out once for the
    first screenful and once for each turn after it, where it was asked of
    the disk for every word the dictionary does not know; the marks are the
    ones the chapter checked in one go gets, and a change of setting shows
    in the next drawing."""
    from src.models.project import WriterProject
    from src.utils import spelling_auto
    p = WriterProject(name="b")
    p.project_path = str(tmp_path / "b.writerproj")            # a new book: "auto"
    text = "\n".join(["The colour of the harbour was grey, and the splendour of the "
                      "parlour held. She recieve the note."] * 120)
    looked, turns = [], []
    stored, turn = spelling_auto._stored, first_check.FirstCheck._turn
    monkeypatch.setattr(spelling_auto, "_stored", lambda pr: looked.append(1) or stored(pr))
    monkeypatch.setattr(first_check.FirstCheck, "_turn",
                        lambda self: turns.append(1) or turn(self))
    ed = opened(text, project=p).editor
    let_run(app, ed)
    assert 0 < len(looked) <= len(turns) + 3         # it was 480 and more: 4 words a line
    old = opened(text, at_once=True, project=p).editor
    assert shown(ed) == shown(old)
    words = {e.word for errs in ed.writing_highlighter._errors.values() for e in errs
             if e.error_type == ErrorType.SPELLING}
    assert words == {"recieve"}                      # the British forms stand
    assert spelling_auto.choose(p, "american")       # the Critique's link …
    ed.writing_highlighter.rehighlight()             # … draws the chapter again
    words = {e.word for errs in ed.writing_highlighter._errors.values() for e in errs
             if e.error_type == ErrorType.SPELLING}
    assert {"colour", "harbour", "recieve"} <= words


# The flags are read through ``_errors``, which finishes the check, or one
# paragraph at a time through ``get_error_at`` and ``phrase_error_at``. The
# store itself is touched here only.
STORE = {"src/ui/enhanced_text_editor.py", "src/ui/first_check.py",
         "src/utils/kept_marks.py"}     # SP.14: names it only to leave it out of the stamp
KNOWN = {
    "src/ai/flag_judge.py:collect": "_errors",
    "src/ai/companion.py:fix_candidates": "_errors",
    "src/ui/hover_card.py:still_flagged": "get_error_at",
    "src/ui/enhanced_text_editor.py:_error_at_viewport_pos": "get_error_at",
    "src/ui/enhanced_text_editor.py:_show_error_tooltip": "phrase_error_at",
    "src/ui/enhanced_text_editor.py:add_flag_section": "get_error_at phrase_error_at",
}


def test_every_reader_of_the_flags_is_known(app):
    """A new reader is written in ``KNOWN``, once it is seen that it goes
    through one of the three; nothing else may read the store."""
    found, store = {}, set()
    for path in sorted((ROOT / "src").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if not any(w in text for w in ("_errors", "get_error_at", "phrase_error_at")):
            continue
        file = str(path.relative_to(ROOT))

        def walk(node, where):
            for child in ast.iter_child_nodes(node):
                inside = child.name if isinstance(child, ast.FunctionDef) else where
                name = getattr(child, "attr", None)
                if name is None and isinstance(child, ast.Constant) and isinstance(child.value, str):
                    name = child.value               # getattr(hl, "_errors")
                if name == "_kept_errors":
                    store.add(file)
                elif name in ("_errors", "get_error_at", "phrase_error_at"):
                    found.setdefault(f"{file}:{inside}", set()).add(name)
                walk(child, inside)
        walk(ast.parse(text), "")
    assert {k: " ".join(sorted(v)) for k, v in found.items()} == KNOWN
    assert store == STORE
    assert isinstance(ete.WritingHighlighter.__dict__["_errors"], property)


# ── While paragraphs are left ─────────────────────────────────────────

def test_a_key_typed_is_handled_at_once_and_the_rest_goes_on(app, counted):
    from PyQt6.QtTest import QTest
    new, old = opened().editor, opened(at_once=True).editor
    waiting = left(new)
    counted.clear()
    for ed in (new, old):
        cursor = ed.textCursor()
        cursor.setPosition(ed.document().findBlockByNumber(2).position())
        ed.setTextCursor(cursor)
        QTest.keyClicks(ed, "x")
    assert set(counted) == {2}                       # the key waited for no other paragraph
    assert left(new) == waiting
    let_run(app, new)
    QTest.keyClicks(new, " tommorow. ")
    QTest.keyClicks(old, " tommorow. ")
    assert new.toPlainText() == old.toPlainText() and shown(new) == shown(old)
    phrases = [f for f in shown(old)[0] if f[4] == old.writing_highlighter.phrase_format
               .underlineColor().name() and f[0] in waiting]
    assert phrases                                   # marked by their place, though it moved


@pytest.mark.parametrize("overuse_mode,style_mode", [
    (CheckMode.ON_DEMAND, CheckMode.OFF), (CheckMode.REALTIME, CheckMode.REALTIME)])
@pytest.mark.parametrize("seed", range(5))
def test_the_marks_are_the_same_whatever_is_done_before_the_last_paragraph(
        app, monkeypatch, overuse_mode, style_mode, seed):
    """One paragraph a turn, and things a writer does between the turns."""
    monkeypatch.setattr(first_check, "SLICE_S", 0.0)
    rng = random.Random(seed)
    text = chapter_text(900, seed)
    both = []
    for way in (EnhancedTextEditor.do_initial_check, first_check.open_chapter):
        ed = EnhancedTextEditor()
        ed.resize(500, 120)
        hl = ed.writing_highlighter
        hl._overuse_mode, hl._style_mode = overuse_mode, style_mode
        ed._no_repetition_judge = True
        ed.setPlainText(text)
        way(ed)
        ed._update_timer.stop()
        both.append(ed)
        OPEN.append(ed)
    old, new = both
    assert left(new)
    at, early = 0, 0
    for _ in range(120):
        what, value = act(rng)
        if what == "redraw" and left(new):
            continue                                 # (it ends the pass: tested on its own)
        key = KEYS[at % len(KEYS)]
        at += what == "key"
        early += bool(left(new))
        if what == "pause":
            assert pause(old, 6) == pause(new, 6)
        else:
            for ed in both:
                do(ed, what, value, key)
        assert new.toPlainText() == old.toPlainText()
        if rng.random() < 0.2:
            new.first_check._turn()
    assert early > 4
    new.first_check.finish()
    for ed in both:
        pause(ed, 6)
    assert shown(new) == shown(old)


def _below(ed):
    """The start of the first paragraph that begins in view."""
    from PyQt6.QtCore import QPoint
    from PyQt6.QtGui import QTextCursor
    block = ed.cursorForPosition(QPoint(0, 0)).block()
    while ed.cursorRect(QTextCursor(block)).top() < 0:
        block = block.next()
    return QTextCursor(block)


def test_a_scroll_moves_the_check_to_what_is_in_view(app, counted, monkeypatch):
    from PyQt6.QtCore import QPoint
    monkeypatch.setattr(first_check, "SLICE_S", 0.0)
    made = opened(chapter_text(20000, 3))
    made.show()
    ed = made.editor
    ed.first_check._timer.stop()
    bar = ed.verticalScrollBar()
    bar.setValue(bar.maximum() // 2)
    # a paragraph's first line at the very top, so no other shows its foot there
    bar.setValue(bar.value() + ed.cursorRect(_below(ed)).top())
    place = _below(ed)
    at, first = ed.cursorRect(place).top(), place.blockNumber()
    assert at == 0
    last = ed.cursorForPosition(QPoint(5, ed.viewport().height() - 1)).blockNumber()
    assert left(ed)[0] < first < last < left(ed)[-1]
    counted.clear()
    for _ in range(3):
        ed.first_check._turn()
    assert counted == [first, first + 1, first + 2]
    while len(counted) <= last - first + 4:
        ed.first_check._turn()
    assert counted[last - first + 1:][:4] == [last + 1, first - 1, last + 2, first - 2]
    ed.first_check.finish()
    assert ed.cursorRect(place).top() == at          # and the page did not move
    made.hide()


def test_finding_and_replacing_while_paragraphs_are_left(app):
    from PyQt6.QtGui import QTextCursor
    new, old = opened().editor, opened(at_once=True).editor
    for ed in (new, old):                            # what Replace all does: from the end up
        text = ed.toPlainText()
        cursor = QTextCursor(ed.document())
        cursor.beginEditBlock()
        at = text.rfind("recieve")
        while at >= 0:
            cursor.setPosition(at)
            cursor.setPosition(at + 7, QTextCursor.MoveMode.KeepAnchor)
            cursor.insertText("receive")
            at = text.rfind("recieve", 0, at)
        cursor.endEditBlock()
    let_run(app, new)
    assert new.toPlainText() == old.toPlainText() and shown(new) == shown(old)
    new.undo()
    assert new.toPlainText() == TEXT


def test_a_check_turned_off_or_the_marks_hidden_before_the_end(app):
    for change in (lambda ed: ed.set_spell_mode(CheckMode.OFF),
                   lambda ed: ed.set_highlights_visible(False),
                   lambda ed: ed.set_phase_setting("drafting"),
                   lambda ed: ed.refresh_style_sheet(),
                   lambda ed: ed.setPlainText("Another text, recieve.\n" * 90)):
        new, old = opened().editor, opened(at_once=True).editor
        assert left(new)
        for ed in (new, old):
            change(ed)
        let_run(app, new)
        assert shown(new) == shown(old) and left(new) == []


# ── Nothing but the marks ─────────────────────────────────────────────

def test_the_chapter_does_not_look_edited(app):
    from PyQt6.QtGui import QTextCursor
    made = opened()
    made.show()
    ed, said = made.editor, []
    made.content_changed.connect(lambda: said.append("content"))
    made.word_count_changed.connect(lambda n: said.append("words"))
    ed.textChanged.connect(lambda: said.append("text"))
    ed.cursorPositionChanged.connect(lambda: said.append("cursor"))
    cursor = ed.textCursor()
    cursor.setPosition(40)
    cursor.setPosition(52, QTextCursor.MoveMode.KeepAnchor)
    ed.setTextCursor(cursor)
    ed.verticalScrollBar().setValue(120)
    app.processEvents()
    ed.first_check._timer.stop()
    said.clear()
    ed._update_timer.stop()

    def state():
        c, d = ed.textCursor(), ed.document()
        return (ed.toPlainText(), c.position(), c.anchor(), ed.verticalScrollBar().value(),
                d.isModified(), d.availableUndoSteps(), d.availableRedoSteps(),
                made.chapter.word_count, ed.writing_highlighter.edited)
    before = state()
    assert left(ed)
    ed.first_check._turn()
    ed.first_check.finish()
    assert left(ed) == [] and state() == before
    first_check.redraw(ed)
    ed.first_check.finish()
    assert said == [] and state() == before
    assert not ed._update_timer.isActive() and not ed.signalsBlocked()
    made.hide()


def test_typing_is_still_heard_between_the_slices(app):
    from PyQt6.QtTest import QTest
    made = opened()
    said = []
    made.content_changed.connect(lambda: said.append(1))
    made.editor.first_check._turn()
    QTest.keyClicks(made.editor, "Z")
    assert said and left(made.editor)
    made.save_to_model()                             # a save waits for no check
    assert made.chapter.content == "Z" + TEXT and left(made.editor)


def test_undo_goes_through_the_same_steps(app):
    from PyQt6.QtTest import QTest
    made, other = opened(), opened(at_once=True)
    for ed, slices in ((made.editor, True), (other.editor, False)):
        for key in "a b c. ":
            QTest.keyClicks(ed, key)
            if slices:
                ed.first_check._turn()
    steps = []
    for ed in (made.editor, other.editor):
        seen = []
        while ed.document().isUndoAvailable() and len(seen) < 20:
            ed.undo()
            seen.append(ed.toPlainText()[:12])
        steps.append(seen)
    assert steps[0] == steps[1]


# ── A model's marks ───────────────────────────────────────────────────

def verdicts_for(ed):
    items = ed.overuse_detector.review_items()
    return {i["key"]: (n % 3 == 0, "a pet word") for n, i in enumerate(items)}


def test_a_models_marks_are_drawn_the_same_way(app, counted):
    new, old = opened().editor, opened(at_once=True).editor
    new.first_check.finish()
    given = verdicts_for(new)
    assert any(v[0] for v in given.values())
    before = shown(new)
    counted.clear()
    with pytest.MonkeyPatch.context() as m:
        m.setattr(first_check, "redraw", lambda ed: ed.writing_highlighter.rehighlight())
        old._apply_repetition_verdicts(given)
    blocks = new.document().blockCount()
    assert len(counted) == blocks
    counted.clear()
    new._apply_repetition_verdicts(given)
    assert counted == [] and len(left(new)) == blocks            # nothing in the signal's slot
    let_run(app, new)
    assert sorted(counted) == list(range(blocks))
    assert shown(new) == shown(old) != before


def test_a_models_marks_that_come_before_the_first_check_ends(app):
    new, old = opened().editor, opened(at_once=True).editor
    given = verdicts_for(old)
    new.first_check._turn()
    for ed in (new, old):
        ed._on_repetition_verdicts(given, False)
        ed._on_flag_verdicts({"k": (False, "fine")}, False)
        ed.first_check.finish()
    assert shown(new) == shown(old)


def test_the_card_closes_when_a_model_passes_the_flag_it_shows(app, monkeypatch):
    from PyQt6.QtCore import QPoint
    from src.ui import hover_card
    ed = opened().editor
    error = error_at(ed, "recieve")
    block = ed.document().findBlock(ed.toPlainText().rindex("recieve"))
    card = ed.error_card
    card.show_for(error, block, QPoint(20, 20))
    assert card.isVisible()
    first_check.redraw(ed)
    ed.first_check.finish()
    assert card.isVisible()                          # still a mistake
    monkeypatch.setattr(hover_card, "still_flagged", lambda card, editor: False)
    first_check.redraw(ed)
    ed.first_check.finish()
    assert not card.isVisible()


# ── The Companion's first look ────────────────────────────────────────

def looked(monkeypatch):
    from src.ai import overdescription as od
    asked, real = [], od.review_chapter
    monkeypatch.setattr(od, "review_chapter",
                        lambda text, *a, **k: asked.append(text) or real(text, *a, **k))
    return asked


TELLS = "The water was almost too dark to see. It was too cold to speak.\n" + TEXT


def test_the_first_look_comes_after_the_page_and_once(app, monkeypatch):
    asked = looked(monkeypatch)
    made = opened(TELLS)
    panel = made.companion.panel
    assert asked == [] and panel.look_waiting is not None
    let_run(app, made.editor)
    assert asked == [TELLS] and panel.look_waiting is None
    count = panel.over_list.count()
    assert count == len(panel.flags) > 0 and asked == [TELLS]


def test_whoever_reads_the_list_early_has_it(app, monkeypatch):
    asked = looked(monkeypatch)
    made = opened(TELLS)
    assert len(made.companion.panel.flags) > 0 and asked == [TELLS]
    let_run(app, made.editor)
    assert asked == [TELLS]                          # not a second time


def test_the_first_look_never_lands_over_a_later_one(app, monkeypatch):
    made = opened(TELLS)
    panel = made.companion.panel
    panel.set_overdescribed([], "Checking…", busy=True)          # Check this chapter, pressed
    let_run(app, made.editor)
    assert panel.over_status.text() == "Checking…" and not panel.over_btn.isEnabled()


# ── Leaving, closing ──────────────────────────────────────────────────

def test_an_editor_deleted_with_paragraphs_left(app):
    from PyQt6 import sip
    from PyQt6.QtCore import QEvent
    from PyQt6.QtTest import QTest
    for how in ("later", "now"):
        made = opened()
        ed = made.editor
        ed.first_check._turn()
        assert left(ed)
        if how == "later":
            made.deleteLater()
            app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        else:
            sip.delete(made)
        assert sip.isdeleted(ed)
        QTest.qWait(20)


def test_leaving_a_chapter_and_closing_with_paragraphs_left(app, main_window, monkeypatch):
    """The chapter left is saved as it stands, the next one is checked by its
    own words, and the title bar does not say the project changed."""
    from PyQt6.QtCore import QEvent
    from PyQt6.QtTest import QTest
    from src.models.project import Chapter, WriterProject
    win = main_window
    win.current_project = p = WriterProject(name="Saga")
    texts = [chapter_text(5000, n) for n in (1, 2)]
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=f"Ch {n}", content=t)
                             for n, t in enumerate(texts, 1)]
    win._load_project_into_ui()
    app.processEvents()
    me = win.manuscript_editor
    assert me.open_chapter("c1")
    ed = me.current_chapter_editor.editor
    assert left(ed)
    win.setWindowTitle("Saga")
    changed = []
    me.content_changed.connect(lambda: changed.append(1))
    let_run(app, ed)
    assert changed == [] and win.windowTitle() == "Saga"
    assert "c1" not in me.memory_manager._dirty_chapters

    assert me.open_chapter("c2")
    second = me.current_chapter_editor.editor
    second.first_check._turn()
    assert left(second)
    QTest.keyClicks(second, "Q")
    assert me.open_chapter("c1")
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    assert [c.content for c in p.manuscript.chapters] == [texts[0], "Q" + texts[1]]
    first = me.current_chapter_editor.editor
    let_run(app, first)
    plain = opened(texts[0], at_once=True, project=p).editor
    assert shown(first) == shown(plain)

    assert me.open_chapter("c2")
    assert left(me.current_chapter_editor.editor)
    # (The list of windows is one for the process: other tests' are not ours to close.)
    monkeypatch.setattr(win.window_manager, "close_all_secondary_windows", lambda: None)
    win.close()
    QTest.qWait(20)
    assert p.manuscript.chapters[1].content == "Q" + texts[1]


def _placed(ed):
    """Each paragraph's place on the page, its height and its lines."""
    layout, out, block = ed.document().documentLayout(), [], ed.document().begin()
    while block.isValid():
        at = layout.blockBoundingRect(block)
        out.append((round(at.y()), round(at.height()), block.layout().lineCount()))
        block = block.next()
    return out


def _look_at_the_end(made):
    made.editor.verticalScrollBar().setValue(made.editor.verticalScrollBar().maximum())


MOVES = {"nothing": lambda made: None,
         "made narrower": lambda made: made.resize(520, 480),
         "a reader": lambda made: made.editor.first_check.finish(),
         "the end looked at": _look_at_the_end}


@pytest.mark.parametrize("move", list(MOVES))
@pytest.mark.parametrize("size", [(482, 487), (700, 600), (1200, 800)])
def test_every_paragraph_is_on_the_page_where_it_was(app, size, move):
    """Qt sets a long page a part at a time. Drawing a paragraph below that
    part made it take the page for finished, and those between had no lines:
    the words were there and could not be seen."""
    places = []
    for at_once in (True, False):
        made = opened(at_once=at_once)
        made.resize(*size)
        made.show()
        app.processEvents()
        MOVES[move](made)
        let_run(app, made.editor)
        for _ in range(5):
            app.processEvents()
        places.append(_placed(made.editor))
        made.hide()
    assert all(lines for _y, _height, lines in places[1])
    assert places[0] == places[1]


@pytest.mark.parametrize("shift", range(0, 24, 3))
def test_a_line_more_above_the_view_does_not_move_the_page(app, monkeypatch, shift):
    """Wherever the page is scrolled to: also with only the foot of a line at
    its top, when the first whole line is the one that must not move."""
    made = opened()
    made.show()
    ed = made.editor
    ed.first_check._timer.stop()
    app.processEvents()
    bar = ed.verticalScrollBar()
    bar.setValue(bar.maximum() // 2 + shift)
    place = first_whole_line(ed)
    at, value = ed.cursorRect(place).top(), bar.value()
    ed.writing_highlighter.phrase_format.setFontPointSize(30)    # a marked line is taller
    ed.first_check.finish()
    assert ed.cursorRect(place).top() == at and bar.value() > value
    made.hide()


def first_whole_line(ed):
    from PyQt6.QtCore import QPoint
    y = 0
    while ed.cursorRect(ed.cursorForPosition(QPoint(0, y))).top() < 0:
        y += 1
    return ed.cursorForPosition(QPoint(0, y))
