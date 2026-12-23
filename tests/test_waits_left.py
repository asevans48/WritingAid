"""SP.10: shorter turns for work in the background, Revise's row names told to
the table once, one English dictionary, and Prose Profile looking only for what
it counts. Things are counted and compared with the older way; nothing here
asserts a time."""

from __future__ import annotations

import ast
import os
import sys
import threading
from pathlib import Path
from typing import Any, Callable, Iterator, List

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT / "scripts", ROOT / "tests"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import kind_samples  # noqa: E402
import speed_samples  # noqa: E402
from src.ai import prose_snapshot, readiness as rd, style_sheet  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.utils import fair_turns, spell_checker, style_checks  # noqa: E402
from src.utils.consistency_checks import ConsistencyChecker  # noqa: E402
from src.utils.editor_flags import FlagState  # noqa: E402
from test_read_cache import app, main_window  # noqa: E402,F401  (a window on a scratch home)
from test_revise_shown_again import grid  # noqa: E402
from test_scorecard import CLEAN, TEXT, _project  # noqa: E402

# Every adverb and passive here is counted; "really" and "totally" are weak
# intensifiers, so they are not adverbs too.
PROSE = ("She walked slowly to the pier and the boat was taken by the storm. He was really "
         "cold and totally alone. “It was stolen quickly,” said Walt softly. The letters had "
         "been burnt. The harbour extremely quietly emptied, and the rain terribly fell.\n") * 12


@pytest.fixture(autouse=True)
def _nothing_remembered(monkeypatch) -> Iterator[None]:
    from src.models import project_kind as pk
    monkeypatch.setattr(prose_snapshot, "_CACHE", {})
    before = pk.current()
    yield
    pk.set_current(before)


# ── 1. Shorter turns ──────────────────────────────────────────────────

def _calls_in(path: str, function: str) -> List[tuple]:
    """(line, what is called) in one function of a file, read from the source:
    ``main.py`` is never run here."""
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    body = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == function)
    return sorted((n.lineno, ast.unparse(n.func)) for n in ast.walk(body)
                  if isinstance(n, ast.Call))


@pytest.mark.parametrize("path,function", [("main.py", "main"),
                                           ("scripts/measure_speed.py", "_application")])
def test_the_turns_are_shortened_before_a_window_is_made(path, function):
    calls = _calls_in(path, function)
    begun = [line for line, name in calls if name == "fair_turns.begin"]
    made = [line for line, name in calls if name in ("QApplication", "MainWindow",
                                                     "CreativeOSLauncher")]
    assert len(begun) == 1 and made and begun[0] < min(made)


def test_a_turn_is_half_a_millisecond_here_as_in_the_app():
    """Set for the whole process, by ``conftest.py`` too: the tests meet threads
    as the app does."""
    assert sys.getswitchinterval() == pytest.approx(fair_turns.TURN_S)
    kept = sys.getswitchinterval()
    try:
        sys.setswitchinterval(0.005)
        fair_turns.begin()
        assert sys.getswitchinterval() == pytest.approx(0.0005)
    finally:
        sys.setswitchinterval(kept)


# ── 2. The grid's names told once ─────────────────────────────────────

def _scorecard(tmp_path: Path, chapters: int) -> Any:
    from src.models import project_kind as pk
    from src.ui.scorecard_widget import ScorecardWidget
    p = _project(tmp_path, texts=[TEXT, CLEAN] * (chapters // 2))
    pk.set_current(p)
    sc = ScorecardWidget()
    sc.resize(1300, 900)
    sc.project = p
    return sc


@pytest.mark.parametrize("chapters", [2, 12])
def test_the_rows_names_are_told_to_the_table_once(app, tmp_path, chapters):  # noqa: F811
    """Once for the names and once for their look, however many rows."""
    from PyQt6.QtCore import Qt
    sc = _scorecard(tmp_path, chapters)
    told: List[tuple] = []
    sc.table.model().headerDataChanged.connect(
        lambda way, first, last: way == Qt.Orientation.Vertical and told.append((first, last)))
    sc._render(rd.book_report(sc.project))
    rows = sc.table.rowCount()
    assert rows >= chapters and told == [(0, rows - 1)] * 2
    assert not sc.table.model().signalsBlocked()
    sc.close()


@pytest.mark.parametrize("way", ["names one by one", "rows measured every time"])
@pytest.mark.parametrize("size", [(1300, 900), (900, 560)])
def test_a_grid_filled_the_short_way_is_the_one_filled_the_long_way(app, tmp_path,  # noqa: F811
                                                                    monkeypatch, way, size):
    """The same words, look, widths and heights, as it is drawn, drawn again and
    made another size."""
    from PyQt6.QtWidgets import QTableWidgetItem
    from src.ui.scorecard_widget import ScorecardWidget

    def one_by_one(self: Any, sides: Any) -> None:
        for r, (words, tip, whole) in enumerate(sides):
            head = QTableWidgetItem(words)
            if whole:
                font = head.font()
                font.setItalic(True)
                head.setFont(font)
            head.setToolTip(tip)
            self.table.setVerticalHeaderItem(r, head)

    def drawn() -> List[Any]:
        sc = _scorecard(tmp_path, 6)
        sc.refresh = lambda *a, **k: None                # being shown would check it again
        sc.resize(*size)
        sc.show()
        report = rd.book_report(sc.project)
        out = []
        for title, wide in (("", 0), ("A chapter with a much longer name than it had", 0), ("", 300)):
            report.chapters[0].title = title or report.chapters[0].title
            sc.resize(sc.width() + wide, sc.height())
            sc._render(report)
            app.processEvents()
            t = sc.table
            out.append(grid(sc) + [[t.rowHeight(r) for r in range(t.rowCount())],
                                   t.verticalHeader().width(), t.height()])
            out[-1][5] = len(out[-1][5])               # each project's chapters have their own ids
        sc.close()
        return out
    now = drawn()
    if way == "names one by one":
        monkeypatch.setattr(ScorecardWidget, "_name_rows", one_by_one)
    else:
        monkeypatch.setattr(ScorecardWidget, "_measured",
                            property(lambda self: None, lambda self, value: None), raising=False)
    assert drawn() == now


def test_filling_the_grid_measures_the_rows_once_for_a_column_width(app, tmp_path):  # noqa: F811
    sc = _scorecard(tmp_path, 12)
    sc.refresh = lambda *a, **k: None
    sc.show()
    report = rd.book_report(sc.project)
    measured: List[int] = []
    real = sc.table.resizeRowsToContents
    sc.table.resizeRowsToContents = lambda: (measured.append(sc.table.columnWidth(0)), real())
    fitted: List[int] = []
    fit = sc._fit_height
    sc._fit_height = lambda: (fitted.append(1), fit())
    tall, again = sc.table.setMaximumHeight, []

    def made_another_size(height: int) -> None:              # the window's answer to it
        tall(height)
        if not again:
            again.append(height)
            sc.resize(sc.width(), sc.height() + 60)
    sc.table.setMaximumHeight = made_another_size
    sc._render(report)
    assert again and len(fitted) > len(measured) == 1
    assert sc._measured is None                              # and never kept for later
    measured.clear()
    sc._measured = {}                                        # as while it is being filled
    for wide in (150, 150, 220, 220):
        sc.table.setColumnWidth(0, wide)
        sc._fit_height()
    assert measured == [150, 220]
    sc.close()


def test_names_that_fail_leave_the_table_listening(app, tmp_path):  # noqa: F811
    sc = _scorecard(tmp_path, 2)
    sc.table.setRowCount(2)
    with pytest.raises(TypeError):
        sc._name_rows([("One", "tip", False), (object(), "tip", False)])
    assert not sc.table.model().signalsBlocked()
    sc.close()


# ── 3. One dictionary ─────────────────────────────────────────────────

CHAPTERS = [("a", "One", "The grey harbour. The gray Zorblat walked to the harbour. A Zorblat "
                         "again. The zorblat slept. The Council met; the council voted.\n" * 3)]


@pytest.fixture
def readings(monkeypatch) -> List[int]:
    """Every time the dictionary was read from disk."""
    import spellchecker
    read: List[int] = []
    real = spellchecker.SpellChecker.__init__

    def counted(self: Any, *a: Any, **k: Any) -> None:
        read.append(threading.get_ident())
        real(self, *a, **k)
    monkeypatch.setattr(spellchecker.SpellChecker, "__init__", counted)
    monkeypatch.setattr(spell_checker, "_SHARED_PYSPELL", None)
    return read


def test_one_dictionary_is_read_for_three_checks_and_an_editor(readings):
    found = [[g.key for g in ConsistencyChecker(CHAPTERS).run()] for _ in range(3)]
    spell_checker.SpellChecker()
    assert len(readings) == 1
    assert found[0] and found[0] == found[1] == found[2]


def test_two_asking_at_once_read_it_once(readings):
    start = threading.Barrier(4)
    got: List[Any] = []

    def ask() -> None:
        start.wait(10)
        got.append(spell_checker.shared_pyspell())
    threads = [threading.Thread(target=ask) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert len(readings) == 1 and len(got) == 4 and len({id(d) for d in got}) == 1


def test_the_check_finds_what_it_found_with_a_dictionary_of_its_own():
    import spellchecker
    own = spellchecker.SpellChecker()
    texts = CHAPTERS + [("b", "Two", PROSE + TEXT + CLEAN)]
    then = ConsistencyChecker(texts, ["Mara"], lambda w: bool(own.known([w.lower()]))).run()
    assert ConsistencyChecker(texts, ["Mara"]).run() == then


def test_one_projects_own_words_are_not_known_in_another():
    """Danger 3: an editor's words, a project's names and its style sheet's
    allowed words stay beside the dictionary, never in it."""
    from src.utils.editor_flags import state_for_project
    shared = spell_checker.shared_pyspell()
    size = (shared.word_frequency.unique_words, shared.word_frequency.total_words)
    mine = spell_checker.SpellChecker()
    mine.add_word("zorblat")
    mine.set_project_words(["Zorblat Quennel"])
    p = WriterProject(name="One")
    style_sheet.add(p, "", kind="allow", subject="zorblat")
    state_for_project(p).spell_checker.add_word("quennel")
    assert mine._is_known("zorblat") and mine._is_known("quennel")
    other = spell_checker.SpellChecker()
    assert not other._is_known("zorblat") and not other._is_known("quennel")
    known = ConsistencyChecker(CHAPTERS).is_known
    assert known("window") and not known("zorblat") and not known("quennel")
    assert (shared.word_frequency.unique_words, shared.word_frequency.total_words) == size


def test_nothing_in_the_app_adds_a_word_to_the_dictionary():
    changes = {"add", "load_words", "load_text", "load_text_file", "load_dictionary", "load_json",
               "remove", "remove_words", "remove_by_threshold", "pop"}
    found = []
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if "word_frequency" not in text:
            continue
        for node in ast.walk(ast.parse(text)):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in changes
                    and "word_frequency" in ast.unparse(node.func.value)):
                found.append(f"{path.name}:{node.lineno}")
    assert found == []


def test_with_no_dictionary_installed_the_check_still_runs(monkeypatch):
    monkeypatch.setitem(sys.modules, "spellchecker", None)
    monkeypatch.setattr(spell_checker, "_SHARED_PYSPELL", None)
    checker = ConsistencyChecker(CHAPTERS)
    assert checker.is_known("harbour") is False
    assert any(g.kind == "variant" for g in checker.run())


# ── 4. Only the kinds that are counted ────────────────────────────────

@pytest.fixture
def looked_for(monkeypatch) -> List[frozenset]:
    """The kinds looked for, a set for each paragraph read."""
    seen: List[frozenset] = []
    real = FlagState.style_issues_for

    def noted(self: Any, text: str) -> list:
        seen.append(frozenset(self._style_kinds))
        return real(self, text)
    monkeypatch.setattr(FlagState, "style_issues_for", noted)
    return seen


def _with_every_kind(monkeypatch, work: Callable[[], Any]) -> Any:
    """``work`` as it was before: every style check run to count two things."""
    real = rd.CheckContext.__init__

    def whole(self: Any, *a: Any, style_kinds: Any = None, **k: Any) -> None:
        real(self, *a, **k)
    with monkeypatch.context() as m:
        m.setattr(rd.CheckContext, "__init__", whole)
        m.setattr(prose_snapshot, "_CACHE", {})
        return work()


def _chapters(project: Any) -> List[tuple]:
    out = []
    for scope, ms in [(None, project.manuscript)] + [(s.id, s.manuscript)
                                                     for s in project.subprojects]:
        out += [(scope, ch) for ch in ms.chapters]
    return out


@pytest.mark.parametrize("name", ["small", "hybrid", "kinds_hybrid", *kind_samples.KINDS])
def test_every_sample_chapters_figures_are_the_same(name, tmp_path, monkeypatch, looked_for):
    if name in speed_samples.SAMPLES:
        p = WriterProject.load_project(str(speed_samples.build(name, tmp_path)))
    else:
        p = (kind_samples.build_hybrid(tmp_path) if name == "kinds_hybrid"
             else kind_samples.build(name, tmp_path))

    def measured() -> List[Any]:
        return [prose_snapshot.measure(p, (ch.content or "") + extra, ch.title, scope)
                for scope, ch in _chapters(p) for extra in ("", "\n" + PROSE)]
    now = measured()
    assert looked_for and set(looked_for) == {frozenset({"adverb", "passive", "intensifier"})}
    assert any(s.rows for s in now)
    assert now == _with_every_kind(monkeypatch, measured)


def test_what_the_writer_keeps_ignores_and_allows_counts_the_same(tmp_path, monkeypatch):
    """Danger 4: a kept kind, a pattern marked intentional, allowed words, an
    avoided word, and the flags an editor has been told to ignore."""
    from src.ai import intentional
    p = _project(tmp_path, texts=(PROSE,))

    def figures() -> List[str]:
        prose_snapshot._CACHE.clear()
        return [r.value for r in prose_snapshot.measure(p, PROSE, "One").rows
                if r.label in ("Adverbs", "Passive voice")]

    def same() -> List[str]:
        now = figures()
        assert now == _with_every_kind(monkeypatch, figures)
        return now
    plain = same()
    style_sheet.add(p, "", kind="allow", subject="slowly")
    style_sheet.add(p, "", kind="avoid", subject="softly")
    assert intentional.mark(p, "adverb:slowly", "slowly", rule=False, count=False)[0]
    assert same() == plain                               # none of those is about the two counts
    style_sheet.add(p, "", kind="keep", subject="passive")
    kept = same()
    assert kept[0] == plain[0] and kept[1] != plain[1]
    from src.utils import editor_flags
    real = editor_flags.state_for_project

    def ignoring(project: Any, base: Any = None) -> Any:
        state = real(project, base)
        state._style_ignored.add(("adverb", "softly"))
        return state
    monkeypatch.setattr(editor_flags, "state_for_project", ignoring)
    assert same()[0] != plain[0]


def test_a_kind_looked_for_with_what_is_marked_first_is_as_with_every_kind():
    """"really" is an intensifier, not an adverb: looked for alone, adverbs
    would be more."""
    words = "the of and to it that in is was for on as at by from this with "
    text = (PROSE + "She said it happily, and " + words * 3 + "he went.\n" + TEXT + CLEAN
            + "He ran. He ran. He ran. A NATO man was seen at the end of the day, at the end of "
              "the day. The wind whispered; the wet stones, the cold stones, the hard stones.\n")
    every = style_checks.analyze_document(text, set(style_checks.KINDS))
    alone = {"adverb": 0, "sticky_sentence": 0}
    for kind in style_checks.KINDS:
        want = [i for i in every if i.kind == kind]
        asked = style_checks.to_count({kind})
        got = [i for i in style_checks.analyze_document(text, asked) if i.kind == kind]
        assert got == want, kind
        if kind in alone:
            assert want
            alone[kind] = len([i for i in style_checks.analyze_document(text, {kind})
                               if i.kind == kind]) - len(want)
    assert set(style_checks.MARKED_FIRST) == set(alone) and min(alone.values()) > 0


def _context(p: Any, kinds: Any) -> Any:
    ch = p.manuscript.chapters[0]
    return rd.CheckContext(p, None, ch, ch.content, is_opening=False, route="agent", genre=None,
                           scanner=rd.Scanner(p, languagetool=False), style_kinds=kinds)


def test_a_context_for_two_kinds_asked_for_another_looks_for_every_kind(tmp_path, looked_for):
    """It never answers "none" for a kind it did not look for."""
    p = _project(tmp_path, texts=(PROSE + "It was as cold as ice, as cold as ice.\n" + TEXT,))
    rd._load_checks()
    two, whole = _context(p, ("adverb", "passive")), _context(p, None)
    names = [s.name for s in rd.REGISTRY.values()
             if s.name in ("adverbs", "passive", "echoes", "filler", "cliches", "sticky")]
    assert len(names) == 6
    for name in sorted(names):                           # adverbs, one of the two, first
        assert rd.REGISTRY[name].fn(two) == rd.REGISTRY[name].fn(whole), name
    assert two.style_flags() == whole.style_flags()
    looked_for.clear()
    rd.book_report(p, use_cache=False)                   # the scorecard's own use is whole
    assert set(looked_for) == {frozenset(set(style_checks.KINDS) - {"preference"})}


# ── SP.18b: Prose Profile counts only what it shows ───────────────────

# Sticky sentences, an echo, a cliché, passive voice and adverbs, so every
# part of the analysis left out finds something.
EVERY_PART = (PROSE + "It was as cold as ice, as cold as ice. The man was in the house and "
              "it was the case that he was there for the most part of the time of the day. "
              "The wind was cold and the cold wind blew.\n" + TEXT)

LEFT_OUT = ("_analyze_sticky_sentences", "_analyze_echoes", "_analyze_passive_voice",
            "_analyze_adverbs", "_detect_cliches", "_run_style_checks")


def _with_every_statistic(monkeypatch, work: Callable[[], Any]) -> Any:
    """``work`` as it was before SP.18b: the whole writing analysis for every
    part, whatever is shown."""
    from src.ai import prose_scope as ps
    from src.utils.writing_stats import ProWritingAnalyzer

    def whole(self: Any) -> Any:
        return self._lazy("stats", lambda: ProWritingAnalyzer().analyze(self.text))
    with monkeypatch.context() as m:
        m.setattr(rd.CheckContext, "stats", whole)
        m.setattr(prose_snapshot, "_CACHE", {})
        ps.forget()
        try:
            return work()
        finally:
            ps.forget()


def _shown(s: Any) -> Any:
    """Everything of a snapshot: what is shown and every count kept for a whole."""
    return None if s is None else (s, s.counts)


def _sample(name: str, tmp_path: Path) -> Any:
    if name in speed_samples.SAMPLES:
        return WriterProject.load_project(str(speed_samples.build(name, tmp_path)))
    return (kind_samples.build_hybrid(tmp_path) if name == "kinds_hybrid"
            else kind_samples.build(name, tmp_path))


@pytest.mark.parametrize("name", ["small", "hybrid", "kinds_hybrid", *kind_samples.KINDS])
def test_every_figure_and_count_of_every_part_and_whole_is_the_same(name, tmp_path,
                                                                    monkeypatch):
    """Danger 1 of SP.18b: each part of every sample, each with a passage that
    has every kind of finding added, and the whole project, its subprojects and
    its parts as a run of Prose Profile puts them together, field by field."""
    from src.ai import prose_scope as ps
    p = _sample(name, tmp_path)

    def figures() -> Any:
        ps.forget()
        prose_snapshot._CACHE.clear()
        res = ps.walk(p, ps.Scope.whole())
        assert res is not None and res.complete
        alone = [_shown(prose_snapshot.measure(p, (ch.content or "") + extra, ch.title, scope,
                                               remember=False))
                 for scope, ch in _chapters(p) for extra in ("", "\n" + EVERY_PART)]
        return (_shown(res.snapshot), {k: _shown(v) for k, v in res.parts.items()},
                {k: _shown(v) for k, v in res.subs.items()}, sorted(res.unread), alone)
    now = figures()
    assert any(s and s[0].rows for s in now[4]) and now[0] is not None
    assert now == _with_every_statistic(monkeypatch, figures)


def test_a_statistic_not_counted_is_worked_out_when_it_is_read(tmp_path):
    """Danger 2 of SP.18b: a context made for Prose Profile's few never answers a
    statistic it left out with its default."""
    from dataclasses import fields

    from src.utils.writing_stats import WritingStats
    p = _project(tmp_path, texts=(EVERY_PART,))
    few, whole = _context(p, ("adverb", "passive")), _context(p, None)
    got, want = few.stats(), whole.stats()
    assert want.sticky_sentence_count and want.echo_count and want.cliche_count
    assert want.passive_count and want.adverb_count
    for f in fields(WritingStats):
        assert getattr(got, f.name) == getattr(want, f.name), f.name
    with pytest.raises(AttributeError):
        got.word_count = 0                               # read only: one answer for every reader


def test_a_run_of_prose_profile_counts_nothing_it_does_not_show(tmp_path, monkeypatch):
    """SP.18b: the statistics Prose Profile never shows from the analysis are
    not counted in a run (they were, once a part, before)."""
    from src.ai import prose_scope as ps
    from src.utils import writing_stats as ws
    called: List[str] = []
    for name in LEFT_OUT:
        real = getattr(ws.ProWritingAnalyzer, name)

        def noted(self: Any, *a: Any, _name: str = name, _real: Any = real) -> Any:
            called.append(_name)
            return _real(self, *a)
        monkeypatch.setattr(ws.ProWritingAnalyzer, name, noted)
    p = _project(tmp_path, texts=(EVERY_PART, PROSE), novella=(EVERY_PART,))
    ps.forget()
    try:
        res = ps.walk(p, ps.Scope.whole())
    finally:
        ps.forget()
    assert res is not None and res.complete and len(res.parts) == 3
    assert any(r.label == "Adverbs" for r in res.snapshot.rows)
    assert called == []
    ws.ProWritingAnalyzer().analyze(EVERY_PART)          # the whole analysis still runs them all
    assert sorted(set(called)) == sorted(LEFT_OUT)


# ── The whole book, measured in the background ────────────────────────

class _Held:
    """The whole book's measuring kept until it is let go. Since PC.1 the book
    is measured part by part by ``prose_scope.walk`` (on the run's thread)."""

    def __init__(self, monkeypatch: Any) -> None:
        from src.ai import prose_scope
        self.go, self.asked = threading.Event(), []
        real = prose_scope.walk

        def walk(project: Any, scope: Any, **kw: Any) -> Any:
            self.asked.append((project, threading.current_thread()))
            self.go.wait(60)
            return real(project, scope, **kw)
        monkeypatch.setattr(prose_scope, "walk", walk)


@pytest.fixture
def held(monkeypatch) -> Iterator[_Held]:
    h = _Held(monkeypatch)
    yield h
    h.go.set()
    from src.ui import background
    background.wait_all(10000)


def _finish(app: Any, held: _Held) -> None:  # noqa: F811
    from src.ui import background
    held.go.set()
    for _ in range(3):
        background.wait_all(10000)
        app.processEvents()


def _open(win: Any, folder: Path, text: str) -> Any:
    from src.ui import screen_groups
    folder.mkdir(exist_ok=True)
    p = _project(folder, texts=(text, CLEAN))
    p.save_project(p.project_path)
    win.current_project = p
    win._load_project_into_ui()
    win.manuscript_editor.open_chapter(p.manuscript.chapters[0].id)
    screen_groups.show(win, win.prose_profile_widget)
    return p


def _until(app: Any, done: Callable[[], Any]) -> None:  # noqa: F811
    import time
    end = time.monotonic() + 30
    while not done():
        app.processEvents()
        assert time.monotonic() < end


def test_the_book_is_measured_beside_the_chapter(app, main_window, tmp_path, held):  # noqa: F811
    from src.ui import background
    p = _open(main_window, tmp_path / "one", PROSE)
    page = main_window.prose_profile_widget.page
    assert page.snapshot.rows and page._book_job is None         # drawn first, then the book
    _until(app, lambda: held.asked)
    assert page.book_rows == {}
    assert page._book_job in background._RUNNING                # kept until it ends
    assert held.asked[0][1] is not threading.main_thread()
    _finish(app, held)
    text = "\n\n".join(c.content for c in p.manuscript.chapters)
    book = prose_snapshot.measure(p, text, "the book", None)
    assert page.book_rows == {r.label: r.value for r in book.rows} != {}
    assert page._book_job is None
    for value in page.book_rows.values():
        assert value in page.voice_card_body.text()


def test_another_project_opened_before_the_book_is_measured(app, main_window, tmp_path,  # noqa: F811
                                                            held):
    """Danger 5: the first book's figures never stand beside the second's
    chapter, neither late nor while the second is being measured."""
    first = _open(main_window, tmp_path / "one", PROSE)
    page = main_window.prose_profile_widget.page
    _until(app, lambda: held.asked)
    task = page._book_job
    main_window.current_project = None                            # between the two
    from src.ui import screen_groups
    screen_groups.show(main_window, main_window.manuscript_editor)
    second = _open(main_window, tmp_path / "two", CLEAN + CLEAN)
    assert second is not first
    _until(app, lambda: len(held.asked) == 2)
    assert held.asked[1][0] is second and page.book_rows == {}
    assert task.stopping and page._book_job is not task
    _finish(app, held)
    text = "\n\n".join(c.content for c in second.manuscript.chapters)
    book = prose_snapshot.measure(second, text, "the book", None)
    assert page.book_rows == {r.label: r.value for r in book.rows}


def test_another_project_open_and_the_page_not_looked_at(app, main_window, tmp_path, held):  # noqa: F811
    _open(main_window, tmp_path / "one", PROSE)
    page = main_window.prose_profile_widget.page
    _until(app, lambda: held.asked)
    main_window.current_project = _project(tmp_path, texts=(CLEAN,))
    _finish(app, held)
    assert page.book_rows == {} and page._book_job is None


@pytest.mark.parametrize("then", ["closed", "another"])
def test_the_project_closed_before_the_book_is_begun(app, main_window, tmp_path, held,  # noqa: F811
                                                     then):
    _open(main_window, tmp_path / "one", PROSE)
    page = main_window.prose_profile_widget.page
    assert page._book_soon
    main_window.current_project = (None if then == "closed" else
                                   _project(tmp_path, texts=(CLEAN + CLEAN,)))
    _until(app, lambda: not page._book_soon)
    assert held.asked == [] and page._book_job is None and page.book_rows == {}


def test_figures_of_the_last_project_are_not_shown_while_the_next_is_measured(
        app, main_window, tmp_path, held):  # noqa: F811
    _open(main_window, tmp_path / "one", PROSE)
    page = main_window.prose_profile_widget.page
    _until(app, lambda: held.asked)
    _finish(app, held)
    old = page.book_rows
    assert old
    held.go.clear()
    from src.ui import screen_groups
    screen_groups.show(main_window, main_window.manuscript_editor)
    _open(main_window, tmp_path / "two", CLEAN + CLEAN)
    _until(app, lambda: len(held.asked) >= 2)
    assert page.book_rows == {}


def test_prose_profile_gone_before_the_book_is_measured(app, main_window, tmp_path, held,  # noqa: F811
                                                        capsys):
    from PyQt6 import sip
    from src.ui.prose_profile_page import Page
    _open(main_window, tmp_path / "one", PROSE)
    _until(app, lambda: held.asked)
    landed: List[Any] = []
    real = Page._show_voice
    Page._show_voice = lambda self: landed.append(self)
    try:
        main_window.hide()
        sip.delete(main_window.prose_profile_widget)
        _finish(app, held)
    finally:
        Page._show_voice = real
    assert landed == [] and "[prose page]" not in capsys.readouterr().out


def test_prose_profile_starts_no_thread_of_its_own():
    source = (ROOT / "src/ui/prose_profile_page.py").read_text(encoding="utf-8")
    levels = (ROOT / "src/ui/prose_levels.py").read_text(encoding="utf-8")
    scope = (ROOT / "src/ai/prose_scope.py").read_text(encoding="utf-8")
    assert "threading" not in source and "prose_levels.whole_beside" in source   # PC.1
    assert "threading" not in levels and "prose_scope.run(" in levels
    assert "import threading" not in scope and "run_background(work" in scope


# ── 5. One check for one visit to Revise ──────────────────────────────

class _Checks:
    """``readiness.book_report`` as each check asked for it: the project, the
    manuscript, the open chapters' words and every chapter's as it began, and
    each chapter really worked out (not found stored)."""

    def __init__(self, monkeypatch: Any) -> None:
        self.began: List[Any] = []
        self.worked: List[str] = []
        self.hold, self.go, self.at = "", threading.Event(), threading.Event()
        report, chapter = rd.book_report, rd.chapter_report

        def book(project: Any, scope: Any = None, **k: Any) -> Any:
            self.began.append((project, scope, dict(k.get("texts") or {}),
                               [c.content for c in project.manuscript.chapters]))
            return report(project, scope, **k)

        def one(project: Any, ch: Any, *a: Any, **k: Any) -> Any:
            if self.hold and ch.id == self.hold and not self.go.is_set():
                self.at.set()
                self.go.wait(60)
            made = chapter(project, ch, *a, **k)
            if made.pending:
                self.worked.append(ch.id)
            return made
        monkeypatch.setattr(rd, "book_report", book)
        monkeypatch.setattr(rd, "chapter_report", one)


@pytest.fixture
def checks(monkeypatch) -> Iterator[_Checks]:
    c = _Checks(monkeypatch)
    yield c
    c.go.set()


def _sample_open(win: Any, folder: Path, name: str = "small") -> Any:
    folder.mkdir(parents=True, exist_ok=True)
    p = WriterProject.load_project(str(speed_samples.build(name, folder)))
    win.current_project = p
    win._load_project_into_ui()
    return p


def _checked(app: Any, sc: Any) -> None:  # noqa: F811
    """Until the visit's check has been asked for, made and shown."""
    from src.ui import background
    for _ in range(400):
        app.processEvents()
        if sc._task is None and not sc._visit_asked:
            return
        background.wait_all(5000)
    raise AssertionError("the check never finished")


def _revise(win: Any) -> Any:
    from src.ui import screen_groups
    screen_groups.show(win, win.grader_widget)
    return win.grader_widget.scorecard


def _writing(win: Any) -> None:
    from src.ui import screen_groups
    screen_groups.show(win, win.manuscript_editor)


def test_a_visit_to_revise_makes_one_check_with_the_last_words_typed(app, main_window,  # noqa: F811
                                                                     tmp_path, checks):
    p = _sample_open(main_window, tmp_path / "one")
    cid = p.manuscript.chapters[0].id
    for words in ("Typed and then Revise at once. ", "And typed again. "):
        _writing(main_window)
        main_window.manuscript_editor.open_chapter(cid)
        app.processEvents()
        checks.began.clear()
        main_window.manuscript_editor.current_chapter_editor.editor.insertPlainText(words)
        sc = _revise(main_window)                      # nothing let run between the two
        _checked(app, sc)
        assert len(checks.began) == 1
        project, _scope, texts, _all = checks.began[0]
        assert project is p and words in texts[cid]
        row = next(c for c in sc.report.chapters if c.chapter_id == cid)
        assert row.words == len(texts[cid].split())    # and it is what the grid shows


def test_a_change_made_after_revise_is_shown_and_before_its_check_is_in_it(app, main_window,  # noqa: F811
                                                                           tmp_path, checks):
    """Typed in another window, or put in by another part of the app."""
    p = _sample_open(main_window, tmp_path / "one")
    cid = p.manuscript.chapters[0].id
    main_window.manuscript_editor.open_chapter(cid)
    app.processEvents()
    checks.began.clear()
    sc = _revise(main_window)
    main_window.manuscript_editor.current_chapter_editor.editor.insertPlainText("Late letter. ")
    p.manuscript.chapters[1].content = "Changed elsewhere. " + p.manuscript.chapters[1].content
    _checked(app, sc)
    (_p, _s, texts, every), = checks.began
    assert "Late letter. " in texts[cid] and every[1].startswith("Changed elsewhere. ")


def test_a_check_still_running_at_the_next_visit_is_not_done_twice(app, main_window,  # noqa: F811
                                                                   tmp_path, checks):
    """The chapters it has finished, and the one in hand, are found by the next."""
    p = _sample_open(main_window, tmp_path / "one")
    ids = [c.id for c in p.manuscript.chapters]
    checks.hold = ids[1]
    sc = _revise(main_window)
    for _ in range(2000):
        app.processEvents()
        if checks.at.wait(0.005):
            break
    assert checks.worked == ids[:1]                    # in the middle of the second chapter
    _writing(main_window)
    _revise(main_window)
    for _ in range(20):
        app.processEvents()
    checks.go.set()
    _checked(app, sc)
    assert len(checks.began) == 2 and sorted(checks.worked) == sorted(ids)
    assert sc.report.complete and len(sc.report.chapters) == len(ids)


def test_another_manuscript_opened_while_its_check_is_asked_for_or_running(app, main_window,  # noqa: F811
                                                                           tmp_path, checks):
    p = _sample_open(main_window, tmp_path / "one", "hybrid")
    _revise(main_window)
    other = _sample_open(main_window, tmp_path / "two")     # before the check was begun
    sc = main_window.grader_widget.scorecard
    _checked(app, sc)
    assert [b[0] for b in checks.began] == [other] and sc.project is other
    _writing(main_window)
    p = _sample_open(main_window, tmp_path / "three", "hybrid")
    checks.began.clear()
    checks.hold = p.manuscript.chapters[0].id
    _revise(main_window)
    for _ in range(2000):
        app.processEvents()
        if checks.at.wait(0.005):
            break
    i = next(i for i in range(sc.manuscript_combo.count()) if sc.manuscript_combo.itemData(i))
    sc.manuscript_combo.setCurrentIndex(i)                  # chosen while it runs
    checks.go.set()
    _checked(app, sc)
    assert sc.report.scope == sc.manuscript_combo.itemData(i) == checks.began[-1][1]


def test_a_check_asked_for_by_hand_is_the_visits_and_a_closed_window_makes_none(
        app, tmp_path, monkeypatch, checks):  # noqa: F811
    from PyQt6 import sip
    sc = _scorecard(tmp_path, 2)
    sc.show()
    sc.refresh(force=True)
    _checked(app, sc)
    assert len(checks.began) == 1
    sc.hide()
    sc.show()
    sip.delete(sc)
    for _ in range(5):
        app.processEvents()
    assert len(checks.began) == 1


def test_a_model_run_in_hand_is_not_waited_for(app, tmp_path, monkeypatch, checks):  # noqa: F811
    """It may be in the middle of a long answer: the check goes on, as before."""
    from src.ui import scorecard_visit
    waited: List[Any] = []
    monkeypatch.setattr(scorecard_visit, "after", waited.append)
    sc = _scorecard(tmp_path, 2)
    checks.hold = sc.project.manuscript.chapters[0].id
    sc.refresh(judge=True)
    assert checks.at.wait(10)
    sc.refresh()
    for _ in range(200):
        if len(waited) == 2:
            break
        checks.go.wait(0.02)
    assert waited == [None, None]
    checks.go.set()
    _checked(app, sc)
    sc.close()


# ── 6. The first search ───────────────────────────────────────────────

BIG = ("scipy", "sklearn", "pandas", "nltk")


def test_a_search_loads_none_of_the_library_and_leaves_nothing_half_loaded(tmp_path):
    """In a process of its own: what is loaded there is what a search loads."""
    import subprocess
    path = speed_samples.build("small", tmp_path)
    code = f"""
import sys
sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / 'scripts')!r}]
from src.models.project import WriterProject
from src.ai.retrieval import index, rank
p = WriterProject.load_project({str(path)!r})
found = rank.score(index.for_project(p), "chat", "Who was at the window when the letter came?")
assert found and rank._stem_fn is not rank.suffix_stem
loaded = [m for m in sys.modules if m.split(".")[0] in {BIG!r}]
assert loaded == [], loaded[:5]
from nltk.stem import SnowballStemmer, PorterStemmer          # the real one, whole, for who asks for it
import nltk
assert nltk.stem.snowball.SnowballStemmer is SnowballStemmer
assert SnowballStemmer("english").stem("rules") == rank.stem("rules") == "rule"
print("as it should be")
"""
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          env=dict(os.environ), timeout=120)
    assert done.stdout.strip().endswith("as it should be"), done.stderr[-2000:]


def _fresh_stemmer(monkeypatch: Any) -> Any:
    from src.ai.retrieval import stemmer
    monkeypatch.setattr(stemmer, "_tried", False)
    monkeypatch.setattr(stemmer, "_alone", None)
    return stemmer


def _without_nltk(monkeypatch: Any) -> None:
    for name in [m for m in sys.modules if m.split(".")[0] == "nltk"]:
        monkeypatch.delitem(sys.modules, name)


def test_every_words_stem_is_the_librarys(monkeypatch, tmp_path):
    import re

    from nltk.stem.snowball import SnowballStemmer
    whole = SnowballStemmer("english").stem
    with monkeypatch.context() as m:
        stemmer = _fresh_stemmer(m)
        _without_nltk(m)
        alone = stemmer.alone()
        assert alone is not None and alone.__self__.__class__ is not SnowballStemmer
    text = []
    for name in ("small", "large_ordinary", "hybrid"):
        p = WriterProject.load_project(str(speed_samples.build(name, tmp_path / name)))
        text += [c.content for _s, ms in p.iter_manuscripts() for c in ms.chapters]
    text += [f.read_text(encoding="utf-8") for f in (ROOT / "docs").rglob("*.md")]
    text += ["generously dying skies only innings 1984 don't o'clock y youth Ünter"]
    words = set(re.findall(r"[a-z0-9]+", " ".join(text).lower()))
    assert len(words) > 5000
    assert [w for w in words if alone(w) != whole(w)] == []


@pytest.mark.parametrize("gone", ["a file", "the library"])
def test_another_version_of_the_library_falls_back(monkeypatch, tmp_path, gone):
    import shutil

    import nltk
    from src.ai.retrieval import rank
    stemmer = _fresh_stemmer(monkeypatch)
    _without_nltk(monkeypatch)
    moved = tmp_path / "nltk" / "stem"
    moved.mkdir(parents=True)
    for name in ("api", "util", "snowball"):                  # porter.py is somewhere else now
        shutil.copy(Path(nltk.__file__).parent / "stem" / f"{name}.py", moved)
    from types import SimpleNamespace as NS
    monkeypatch.setattr(stemmer, "find_spec", lambda _n: NS(
        submodule_search_locations=[str(tmp_path / "nltk")]) if gone == "a file" else None)
    assert stemmer.alone() is None
    if gone == "a file":
        assert stemmer.load()("ruling") == "rule"             # the import as it always was
    else:
        for name in ("nltk", "nltk.stem", "nltk.stem.snowball"):
            monkeypatch.setitem(sys.modules, name, None)      # not installed
        assert stemmer.load() is None
        assert (stemmer.load() or rank.suffix_stem)("ruling") == "rul"


QUESTIONS = ("What does the keeper know about the storm on the pier?", "Who burned the ledger?",
             "the Oar Guild and its bell", "lanterns at Greywater", "ruling on the nets")


def _big(tmp_path: Path) -> Any:
    from tests.retrieval import project
    return project.build(tmp_path / "big").project


class _Window:
    from src.ai.retrieval import later as _later
    _rag_system = _later.Door()


def _built_in_turns(p: Any) -> Any:
    from src.ai.enhanced_rag import EnhancedRAGSystem
    from src.ai.retrieval import later
    win = _Window()
    win.current_project = p
    build = later.start(win, p, EnhancedRAGSystem(project=p))
    while not build.over:
        build.turn(0.0)
    return win._rag_system


def _answers(rag: Any) -> List[Any]:
    from src.ai.retrieval import rank
    from src.ai.retrieval.query import Query
    return [[(s.cid, s.score, s.parts) for s in rank.score(
        rag, task, Query(text=q, names=(rag.project.characters[0].name,) if "Greywater" in q else ()))]
        for q in QUESTIONS for task in ("chat", "strengthen", "world_word")]


def test_the_first_search_after_opening_makes_no_table_and_answers_the_same(tmp_path, monkeypatch):
    from src.ai.enhanced_rag import EnhancedRAGSystem
    from src.ai.retrieval import rank
    from src.ai.semantic_search import TFIDFIndex
    p = _big(tmp_path)
    plain = EnhancedRAGSystem(project=p)                      # asked at once: it makes them itself
    plain.rebuild_index()
    wanted = _answers(plain)
    assert all(wanted)
    rag = _built_in_turns(p)
    made: List[str] = []
    real_doc, real_count = rank._make_doc, TFIDFIndex._compute_tf
    monkeypatch.setattr(rank, "_make_doc", lambda *a: made.append("item") or real_doc(*a))
    monkeypatch.setattr(TFIDFIndex, "_compute_tf", lambda *a: made.append("weights") or real_count(*a))
    rag.search_engine.tfidf_index._rebuild_idf()
    assert _answers(rag) == wanted and made == []
    assert rag.search_engine.tfidf_index.idf_cache == _weights_of(plain)


def _weights_of(rag: Any) -> Any:
    idx = rag.search_engine.tfidf_index
    idx._rebuild_idf()
    return idx.idf_cache


def test_the_tables_wait_for_the_first_search_when_the_stemmer_is_heavy_or_they_fail(
        tmp_path, monkeypatch):
    from src.ai.retrieval import rank, stemmer
    p = _big(tmp_path)
    with monkeypatch.context() as m:
        m.setattr(stemmer, "alone", lambda: None)
        rag = _built_in_turns(p)
    assert rag is not None and not hasattr(rag, "_x6_rank_index")
    wanted = _answers(rag)
    with monkeypatch.context() as m:
        m.setattr(rank, "_make_doc", lambda *a: (_ for _ in ()).throw(ValueError("no")))
        rag = _built_in_turns(p)
    assert rag is not None and _answers(rag) == wanted


def test_another_name_given_before_the_first_search_is_known_to_it(tmp_path, monkeypatch):
    """The names are read when the search is asked, not when its tables were made."""
    from src.ai.retrieval import rank
    p = _big(tmp_path)
    rag = _built_in_turns(p)
    real, who = rank.name_table, p.characters[0].name.lower()
    monkeypatch.setattr(rank, "name_table", lambda project: {**real(project), who: [who, "nightjar"]})
    idx = rank.index_of(rag)
    assert idx.table[who] == [who, "nightjar"] and not idx.ahead
    assert any("nightjar" in d.names for d in idx.docs.values())


def _edges(graph: Any) -> Any:
    return list(graph.graph.edges(keys=True, data=True))


def test_after_an_edit_only_the_changed_passages_are_counted(tmp_path, monkeypatch):
    from src.ai.enhanced_rag import EnhancedRAGSystem
    from src.ai.semantic_search import TFIDFIndex
    from test_index_after_open import _score_before
    p = _big(tmp_path)
    rag = _built_in_turns(p)
    _answers(rag)
    docs = rag.search_engine.tfidf_index.documents
    before = {i: d.content for i, d in docs.items()}
    ch = p.manuscript.chapters[3]
    ch.content = ch.content.replace(".", f" where {p.characters[0].name} and {p.characters[1].name} stood.", 1)
    searched: List[int] = []
    graph = rag.knowledge_graph
    real = type(graph).cooccurrence_steps

    def steps(self: Any, documents: Any) -> Any:
        turn, n = real(self, documents), 0
        while True:
            try:
                next(turn)
                n += 1
                yield
            except StopIteration as end:
                searched.append(n)
                return end.value
    monkeypatch.setattr(type(graph), "cooccurrence_steps", steps)
    counted: List[str] = []
    count = TFIDFIndex._tokenize
    monkeypatch.setattr(TFIDFIndex, "_tokenize", lambda self, text: counted.append(text) or count(self, text))
    rag.refresh_index()
    changed = {d.content for i, d in docs.items() if before.get(i) != d.content}
    assert changed and len(changed) < 6 < len(docs) and searched == [len(changed)]
    rag.search_engine.tfidf_index._rebuild_idf()
    assert set(counted) == changed and len(counted) == len(changed)
    monkeypatch.setattr(TFIDFIndex, "_tokenize", count)
    _same_as_afresh(p, rag, _score_before, EnhancedRAGSystem)
    # A name added, or changed, and every passage is looked through again.
    p.characters[0].name = "Wilhelmina Sedge"
    searched.clear()
    rag.refresh_index()
    assert searched[0] > 6
    _same_as_afresh(p, rag, _score_before, EnhancedRAGSystem)


def _same_as_afresh(p: Any, rag: Any, score_before: Any, System: Any) -> None:
    """The graph's figures as the older way counted them, the weights and the
    answers as an index made from nothing has them."""
    whole = System(project=p)
    whole.rebuild_index()
    assert _edges(rag.knowledge_graph) == _edges(whole.knowledge_graph)
    score_before(whole.knowledge_graph, whole.search_engine.tfidf_index.documents.values())
    assert _edges(rag.knowledge_graph) == _edges(whole.knowledge_graph)
    assert any(d["cooccur_tier"] for _u, _v, _k, d in _edges(whole.knowledge_graph))
    assert _weights_of(rag) == _weights_of(whole)
    for i, d in whole.search_engine.tfidf_index.documents.items():
        assert rag.search_engine.tfidf_index.documents[i].tfidf_vector == d.tfidf_vector
    assert _answers(rag) == _answers(whole)


def test_a_thing_linked_to_itself_is_not_counted_as_two_together():
    """The older way counted pairs of two names only."""
    from types import SimpleNamespace as NS

    from src.ai.knowledge_graph import KnowledgeGraph
    graph = KnowledgeGraph()
    oar, quay = ("faction", "oar"), ("place", "quay")
    graph.graph.add_node(oar, name="Oar Guild")
    graph.graph.add_node(quay, name="Kestle Quay")
    graph.graph.add_edge(oar, oar, key="ally_of")
    graph.graph.add_edge(oar, quay, key="controls")
    graph.score_cooccurrences([NS(content="The Oar Guild holds Kestle Quay."), NS(content="oar guild")])
    figures = {v: (d["cooccur_count"], d["cooccur_score"]) for _u, v, _k, d in _edges(graph)}
    assert figures == {oar: (0, 0.0), quay: (1, 0.707)}
