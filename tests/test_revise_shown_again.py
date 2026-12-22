"""SP.7: the Critique's grid is drawn when something in it has changed, and
Publish counts each manuscript's words once. Every input of the grid's stamp is
changed once, and the grid is then held to one drawn afresh. Drawings are
counted; nothing here asserts a time."""

from __future__ import annotations

import copy
import os
import sys
from pathlib import Path
from typing import Any, List

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT / "scripts", ROOT / "tests"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from measure_speed import count_calls  # noqa: E402
from src.ai import readiness as rd  # noqa: E402
from src.data import check_outcomes as co  # noqa: E402
from src.data import publishing_goal as pg  # noqa: E402
from src.data import series_status as ss  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from test_scorecard import CLEAN, TEXT, _project, _wait, grader, qapp  # noqa: E402,F401


@pytest.fixture(autouse=True)
def _open_project_put_back(monkeypatch):
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    before = pk.current()
    yield
    pk.set_current(before)


@pytest.fixture
def shown(qapp, tmp_path):
    """A scorecard on two checked chapters, the first one chosen."""
    from src.ui.scorecard_widget import ScorecardWidget
    p = _project(tmp_path)
    pk.set_current(p)
    sc = ScorecardWidget()
    sc.resize(1300, 900)
    sc.project = p
    report = rd.book_report(p)
    sc._selected = report.chapters[0].chapter_id
    sc._render(report)
    yield sc
    sc.close()


@pytest.fixture
def drawings():
    from src.ui.scorecard_widget import ScorecardWidget
    with count_calls(ScorecardWidget, "_draw_grid") as calls:
        yield calls


def _item(item: Any) -> tuple:
    from PyQt6.QtCore import Qt
    from src.ui.revise_look import STATUS_ROLE, TONED_ROLE
    if item is None:
        return ()
    look = [(b.style(), b.color().name(b.color().NameFormat.HexArgb))
            for b in (item.background(), item.foreground())]
    return (item.text(), item.toolTip(), look, item.font().toString(), item.textAlignment(),
            item.data(Qt.ItemDataRole.UserRole), item.data(STATUS_ROLE), item.data(TONED_ROLE))


def grid(sc: Any) -> List[Any]:
    t = sc.table
    return [[_item(t.horizontalHeaderItem(c)) for c in range(t.columnCount())],
            [_item(t.verticalHeaderItem(r)) for r in range(t.rowCount())],
            [[_item(t.item(r, c)) for c in range(t.columnCount())] for r in range(t.rowCount())],
            [t.columnWidth(c) for c in range(t.columnCount())] + [t.minimumHeight()],
            sc.ribbon.text(), [ch.chapter_id for ch in sc._rows], sc._column_checks]


def afresh(sc: Any, report: Any) -> List[Any]:
    from src.ui.scorecard_widget import ScorecardWidget
    new = ScorecardWidget()
    new.resize(sc.size())
    new.project = sc.project
    new._narrow, new._expanded = sc._narrow, set(sc._expanded)
    new._selected = sc._selected
    new._render(report)
    got = grid(new)
    new.close()
    return got


# ── Nothing changed ────────────────────────────────────────────────────

def test_the_same_results_are_not_drawn_again(shown, drawings):
    before, item = grid(shown), shown.table.item(1, 1)
    again = copy.deepcopy(shown.report)                  # a check made again: other objects
    shown._render(again)
    shown._render(rd.book_report(shown.project))
    assert drawings.total == 0
    assert shown.table.item(1, 1) is item and grid(shown) == before == afresh(shown, again)


def test_a_kept_grid_is_as_tall_as_one_drawn_again(shown, drawings):
    """The names marked take a little less than the rows were measured with."""
    tall = shown.table.minimumHeight()
    for r in range(shown.table.rowCount()):
        shown.table.setRowHeight(r, shown.table.rowHeight(r) - 1)
    shown._render(shown.report)
    assert drawings.total == 0 and shown.table.minimumHeight() == tall


def test_a_click_after_that_is_on_the_new_results(shown, drawings):
    """Kept on screen, the grid must still lead to the report just made."""
    again = copy.deepcopy(shown.report)
    shown._render(again)
    assert drawings.total == 0 and shown.report is again
    row = shown._row_of(again.chapters[1].chapter_id)
    assert shown._row_report(row) is again.chapters[1]
    shown._on_cell(row, 0)
    assert shown.issues._chapter is again.chapters[1] and shown.selected_row() == row


def test_revise_shown_again_draws_the_grid_once_in_all(qapp, grader, drawings, tmp_path):
    grader.set_project(_project(tmp_path))
    grader.show()
    _wait(qapp, grader.scorecard)
    assert drawings.total == 1
    for _ in range(3):
        grader.hide()
        grader.refresh_manuscripts()                     # as the tab's change does
        grader.show()
        _wait(qapp, grader.scorecard)
    assert drawings.total == 1 and grader.scorecard.table.rowCount() == 4


# ── Each input ─────────────────────────────────────────────────────────

def _cell(report, status="needs_work"):
    return next(r for r in report.chapters[0].results.values() if r.status != rd.Status.INFO)


def _info(report):
    return next(r for r in report.chapters[0].results.values() if r.status == rd.Status.INFO)


def _status(r):
    c = _cell(r)
    c.status = "problem" if c.status != "problem" else "ready"


def _count(r):
    _cell(r).count += 5


def _message(r):
    _cell(r).message = "Looked at again."


def _measure(r):
    _cell(r).measure = 99.5


def _found(r):
    c = _cell(r)
    c.status, c.found = rd.Status.NEEDS_MODEL, 0 if c.found else 7


def _information(r):
    _info(r).measure = 4321


def _information_said(r):
    _info(r).message = "Counted again."


def _title(r):
    r.chapters[0].title = "The Pier"


def _number(r):
    r.chapters[0].number = 9


def _words(r):
    r.chapters[0].words += 100


def _opening(r):
    r.chapters[1].is_opening = True


def _stage(r):
    r.chapters[0].stage = "line"


def _left_out(r):
    r.left_out = dict(r.left_out, echoes="needs a model")


def _chapter_gone(r):
    del r.chapters[1]


def _chapter_added(r):
    more = copy.deepcopy(r.chapters[1])
    more.chapter_id, more.number = "new", 3
    r.chapters.append(more)


def _check_gone(r):
    name = next(iter(r.chapters[0].results))
    for ch in r.chapters:
        ch.results.pop(name, None)


def _cell_gone(r):
    r.chapters[0].results.pop(_cell(r).check)


def _book_row(r):
    next(iter(r.book_results.values())).count += 3


def _opening_row(r):
    r.opening_words += 10


CHANGES = [_status, _count, _message, _measure, _found, _information, _information_said, _title,
           _number, _words, _opening, _stage, _left_out, _chapter_gone, _chapter_added,
           _check_gone, _cell_gone, _book_row, _opening_row]


@pytest.mark.parametrize("change", CHANGES, ids=lambda c: c.__name__[1:])
def test_each_result_changed_draws_the_grid_again_once(shown, drawings, change):
    """In place: the writer answering a query changes the report itself."""
    before = grid(shown)
    change(shown.report)
    shown._render(shown.report)
    assert drawings.total == 1
    now = grid(shown)
    assert now != before and now == afresh(shown, shown.report)
    drawings.clear()
    shown._render(shown.report)
    assert drawings.total == 0 and grid(shown) == now


def test_what_no_heading_or_figure_says_is_in_the_stamp_too(shown):
    """The marks a reader's cell draws from its items; a check toned down; a
    stage folded; how a check is shown."""
    from types import SimpleNamespace
    from src.ai import reader_eye
    from src.ui import scorecard_stamp
    item = SimpleNamespace(kind=reader_eye.HOOK)
    res = SimpleNamespace(status=rd.Status.INFO, count=1, found=1, measure=None, message="",
                          items=[item])
    spec = SimpleNamespace(name="reader", label="Reader", stage="prose", display="marks")
    g = SimpleNamespace(columns=[spec], rows=[(None, [res])])

    def stamp(columns=(("check", spec),), toned=()):
        return scorecard_stamp.of(shown, g, list(columns), [], [], set(toned), lambda t: t)
    stamps = [stamp(), stamp(toned={"reader"}), stamp([("stage", "prose", [spec])])]
    item.kind = reader_eye.DIP
    stamps.append(stamp())
    res.status = rd.Status.READY
    stamps.append(stamp())
    spec.display = "measure"
    stamps.append(stamp())
    assert None not in stamps and len(set(stamps)) == 6
    res.status = object()                                # not sure (it can't be read): drawn
    del res.message
    assert stamp() is None


def test_the_answers_to_a_checks_fixes_are_an_input(shown, drawings):
    """Its column's tooltip says how often they are taken; then it is toned down."""
    name = shown._column_checks[0][0]
    co.record(shown.project, name, co.ACCEPTED, 1)
    shown._render(shown.report)
    assert drawings.total == 1
    assert "1 of 1" in shown.table.horizontalHeaderItem(0).toolTip()
    co.record(shown.project, name, co.NOT_A_PROBLEM, 30)
    shown._render(shown.report)
    assert drawings.total == 2 and "Toned down" in shown.table.horizontalHeaderItem(0).toolTip()
    assert grid(shown) == afresh(shown, shown.report)
    shown._bring_back(name)
    assert "Toned down" not in shown.table.horizontalHeaderItem(0).toolTip()
    assert grid(shown) == afresh(shown, shown.report)


def test_a_folded_stage_a_narrow_window_the_theme_and_the_font(qapp, shown, drawings, monkeypatch):
    from PyQt6.QtGui import QFont
    from src.ui import theme
    before = grid(shown)
    stage = rd.grid(shown.report).stages()[0][0]
    shown._toggle_stage(stage)
    shown._restore_selection()
    assert drawings.total == 1 and grid(shown) == afresh(shown, shown.report) != before
    drawings.clear()                                     # the one built afresh is counted too
    shown._toggle_stage(stage)
    shown._restore_selection()
    assert drawings.total == 1 and grid(shown) == before
    drawings.clear()
    shown._narrow = True
    shown._render(shown.report)
    now, new = grid(shown), afresh(shown, shown.report)
    assert now != before and drawings.total == 2         # it, and the one built afresh
    assert now[:3] + now[4:] == new[:3] + new[4:]        # (3: the widths, fitted to the room there is)
    shown._narrow = False
    shown._render(shown.report)
    drawings.clear()
    monkeypatch.setattr(theme, "_active_name", theme.NOCTURNE_NAME)
    shown._render(shown.report)
    assert drawings.total == 1
    monkeypatch.undo()
    shown._render(shown.report)
    font = qapp.font()
    drawings.clear()
    try:
        qapp.setFont(QFont(font.family(), font.pointSize() + 4))
        shown._render(shown.report)
        assert drawings.total == 1
    finally:
        qapp.setFont(font)


def test_the_kinds_words_are_an_input_also_when_one_is_renamed(shown, drawings):
    """With the status columns hidden, so that the grid can be kept."""
    p = shown.project
    pk.set_kind(p, "podcast")
    ss.set_shown(p, False)
    shown._render(shown.report)
    assert drawings.total == 1 and grid(shown) == afresh(shown, shown.report)
    drawings.clear()
    shown._render(shown.report)
    assert drawings.total == 0
    pk.set_word(p, "manuscript", "run", "runs")
    shown._render(shown.report)
    assert drawings.total == 1 and grid(shown) == afresh(shown, shown.report)
    assert "run" in shown.table.verticalHeaderItem(shown.table.rowCount() - 1).text().lower()


def test_with_the_status_columns_shown_it_is_always_drawn(shown, drawings):
    """They come from many places, and stand in the same table."""
    p, before = shown.project, grid(shown)
    ss.set_shown(p, True)
    shown._render(shown.report)
    shown._render(shown.report)
    assert drawings.total == 2 and shown._series_n == 4
    ss.set_status(p, shown.report.chapters[0].chapter_id, ss.PUBLISHED)
    shown._render(shown.report)
    assert "ublished" in shown.table.item(1, 0).text()
    ss.set_shown(p, False)
    shown._render(shown.report)
    assert shown._series_n == 0 and grid(shown) == before


def test_an_empty_scorecard_between_two_showings(shown, drawings):
    before = grid(shown)
    shown._show_empty("Open a project to see its path to publish.")
    assert shown.table.rowCount() == 0
    shown._render(copy.deepcopy(shown.report) if shown.report else rd.book_report(shown.project))
    assert drawings.total == 1 and grid(shown) == before


def test_another_manuscripts_grid_and_back(qapp, tmp_path, drawings):
    from src.ui.scorecard_widget import ScorecardWidget
    p = _project(tmp_path, novella=(CLEAN,))
    pk.set_current(p)
    sc = ScorecardWidget()
    sc.resize(1300, 900)
    sc.project = p
    main, novella = rd.book_report(p), rd.book_report(p, scope=p.subprojects[0].id)
    for report in (main, novella, main):
        sc._render(report)
        assert grid(sc) == afresh(sc, report)
    sc.close()


def test_the_chosen_row_alone_changes_its_look(shown, drawings):
    from PyQt6.QtWidgets import QTableWidgetItem
    first, second = (shown._row_of(ch.chapter_id) for ch in shown.report.chapters)
    with count_calls(QTableWidgetItem, "setFont") as fonts:
        shown._select_row(second, None)
        assert fonts.total == 2                          # the one left, the one chosen
        shown._select_row(second, None)
        assert fonts.total == 2
    bold = [r for r in range(shown.table.rowCount())
            if shown.table.verticalHeaderItem(r).font().bold()]
    assert bold == [second] and drawings.total == 0
    shown._selected = "gone"
    shown._restore_selection()
    assert not shown.table.verticalHeaderItem(second).font().bold()
    assert grid(shown) == afresh(shown, shown.report)


# ── Publish ────────────────────────────────────────────────────────────

def test_publish_counts_each_manuscripts_words_once(qapp, tmp_path):
    from src.ui.publishing_route import RouteForm
    p = _project(tmp_path, novella=(CLEAN,))
    form = RouteForm()
    with count_calls(pg, "publishing_goal", key=lambda _p, scope=None: scope or "main") as counted:
        form.set_project(p)
        assert counted.by_key == {"main": 1, p.subprojects[0].id: 1}
        counted.clear()
        form.show()
        assert counted.by_key == {"main": 1, p.subprojects[0].id: 1}
    assert [c.text() for c in form._calls] == ["Novel", "Novella"]
    form.close()


def test_a_chapters_words_are_counted_again_only_when_its_text_changes(tmp_path):
    p = _project(tmp_path, novella=(CLEAN,))
    pg._COUNTED.clear()

    class Text(str):
        counted = 0

        def split(self, *a):
            Text.counted += 1
            return super().split(*a)
    chapter = p.manuscript.chapters[0]
    others = sum(len(ch.content.split()) for ch in p.manuscript.chapters[1:])
    object.__setattr__(chapter, "content", Text("She counted the boats twice."))
    for _ in range(3):
        assert pg.publishing_goal(p).words == others + 5
    assert Text.counted == 1
    object.__setattr__(chapter, "content", Text("She counted the-boats twice."))     # as long
    assert pg.publishing_goal(p).words == others + 4 and Text.counted == 2
    chapter.content = "She did not count."
    assert pg.publishing_goal(p).words == others + 4
    chapter.content = "Half a pair: \ud83d"                                          # still counted
    assert pg.publishing_goal(p).words == others + 4
    chapter.content = ""
    assert pg.publishing_goal(p).words == others


def test_what_a_title_page_calls_each_kind_is_as_before(tmp_path):
    p = _project(tmp_path, novella=(CLEAN,))
    sid = p.subprojects[0].id
    for scope in (None, sid):
        assert pg.size_word(p, scope) == pg.publishing_goal(p, scope).kind
    assert (pg.call_word(p, None), pg.call_word(p, sid)) == ("Novel", "Novella")
    pk.set_kind(p, "podcast")
    for scope in (None, sid):
        assert pg.size_word(p, scope) == pg.publishing_goal(p, scope).kind == "novel"
    assert pg.call_word(p, None) == "Novel" and pg.call_word(p, sid) == pk.label("podcast")
    assert pg.call_word(object(), None) == "Novel"


# ── Round 244 ──────────────────────────────────────────────────────────

def test_the_chosen_chapter_keeps_its_mark_when_a_stage_folds(shown):
    def marked():
        t = shown.table
        return [r for r in range(t.rowCount()) if t.verticalHeaderItem(r).font().bold()]
    assert marked() == [shown._row_of(shown._selected)]
    stage = rd.grid(shown.report).stages()[0][0]
    for _ in range(2):                                   # folded, and opened again
        shown._toggle_stage(stage)
        assert marked() == [shown._row_of(shown._selected)]
    shown._selected = None
    shown._toggle_stage(stage)
    assert marked() == []


def test_not_counted_yet_names_its_checks_in_the_same_order(shown):
    from src.ai.readiness import REGISTRY
    names = list(shown.report.left_out)
    assert len(names) > 3
    assert names == [n for n in REGISTRY if n in shown.report.left_out]
