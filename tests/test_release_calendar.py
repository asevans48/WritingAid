"""G.15: one release calendar on the series page."""

import csv
import io
import json
import os
import shutil
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import release_calendar as rc
from src.data import series_status as ss
from src.models import chapter_backups as cb
from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat

PIER = "The tide came in over the pier and nobody saw it. " * 30
SCRIPT = "HOST: Welcome back. The tide came in over the pier and nobody saw it. " * 20


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import series_columns as sc_mod
    monkeypatch.setattr(sc_mod, "open_url", lambda address: None)   # never a browser
    monkeypatch.setattr(sc_mod, "exec_menu", lambda menu: None)     # no menu waits
    from src.ui import release_calendar_ui as ui
    monkeypatch.setattr(ui, "ask_save", lambda *a: pytest.fail("a save box opened unasked"))
    from src.ui import notify
    monkeypatch.setattr(notify, "_notify", lambda *a, **k: None)
    pk.set_current(None)
    yield
    pk.set_current(None)
    pk.forget()
    cb.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel", season="podcast", name="Night Shift"):
    """A saved project: a novel (c1–c3) and a season "The Fall" (f1, f2)."""
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.project_path = str(tmp_path / f"{name}.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=t, content=PIER)
                             for n, t in ((1, "The Storm"), (2, "The Pier"), (3, "Ash Road"))]
    if season is not False:
        sp = p.create_subproject("The Fall")
        sp.manuscript.chapters = [Chapter(id=f"f{n}", number=n, title=t, content=SCRIPT)
                                  for n, t in ((1, "Low Tide"), (2, "The Call Log"))]
    p._normalize_manuscript_roots()
    pk.set_kind(p, kind)
    p.save_project(p.project_path)
    if season:
        assert pk.set_manuscript_kind(p, p.subprojects[0].id, season)
    return p


def _kind_json(p):
    path = pk.kind_path(p)
    return json.loads(path.read_text()) if path.exists() else None


def _scorecard(app, p, scope=None):
    from src.ai import readiness as rd
    from src.ui.scorecard_widget import ScorecardWidget
    pk.set_current(p)
    sc = ScorecardWidget()
    sc.resize(1200, 800)
    sc.set_project(p)
    sc.show()
    if scope:
        sc.manuscript_combo.setCurrentIndex(sc.manuscript_combo.findData(scope))
    sc._render(rd.book_report(p, scope=scope))
    app.processEvents()
    return sc


def _calendar_cells(sc):
    t = sc.calendar_table
    heads = [t.horizontalHeaderItem(c).text() for c in range(t.columnCount())]
    return heads, [[t.item(r, c).text() for c in range(t.columnCount())]
                   for r in range(t.rowCount())]


def _col(sc, key):
    t = sc.calendar_table
    return next(c for c in range(t.columnCount())
                if t.horizontalHeaderItem(c).data(256 + 1) == key)


# ── The order ──────────────────────────────────────────────────────────

def test_the_order_follows_the_dates_undated_after_in_their_own_order(tmp_path):
    from src.data import adapted_from as af
    p = _project(tmp_path)
    season = p.subprojects[0].id
    assert ss.set_date(p, "c2", "2026-12-08")
    with pk.as_manuscript(p, season):
        assert ss.set_date(p, "f1", "1 December 2026")
        assert ss.set_date(p, "f2", "2026-12-08")          # the same day as c2: project order
    assert af.link(p, "f1", "c2")
    rows = rc.rows(p)
    assert [r.chapter_id for r in rows] == ["f1", "c2", "f2", "c1", "c3"]
    assert [r.word for r in rows] == ["Episode", "Chapter", "Episode", "Chapter", "Chapter"]
    assert rows[0].name == "Episode 1 “Low Tide”" and rows[0].manuscript == "The Fall"
    assert rows[0].when == date(2026, 12, 1) and rows[3].when is None
    assert rc.pair_text(rows, rows[0]) == "from “The Pier” (Night Shift)"
    assert rc.pair_text(rows, rows[1]) == "as “Low Tide” (The Fall)"
    # What's next reads across all of them, in the calendar's order
    ss.set_status(p, "f1", ss.PUBLISHED)
    row, now, to = rc.next_row(rc.rows(p))
    assert (row.chapter_id, now, to) == ("c2", "drafted", "revised")
    for cid in ("c1", "c2", "c3", "f2"):
        ss.set_status(p, cid, ss.PUBLISHED)
    assert rc.next_row(rc.rows(p)) is None
    assert rc.offered(p)


def test_an_articles_date_is_its_packages_date_and_it_reads_filed(tmp_path):
    p = _project(tmp_path, season="journalism")
    season = p.subprojects[0].id
    with pk.as_manuscript(p, season):
        assert ss.set_date(p, "f2", "2026-11-30")
        assert ss.set_status(p, "f2", ss.RECORDED)
    rows = rc.rows(p)
    assert rows[0].chapter_id == "f2" and rows[0].when == date(2026, 11, 30)
    assert rows[0].status_label == "Filed" and rows[0].word == "Article"
    assert _kind_json(p)["series"]["chapters"]["f2"] == {"status": "recorded"}   # the date
    assert ss.publish_date(p, "f2") == ""                  # is the package's, read in its kind


# ── On screen ──────────────────────────────────────────────────────────

def test_the_choice_shows_everything_and_a_date_changed_in_either_view_shows_in_the_other(
        app, tmp_path, monkeypatch):
    from src.ui import release_calendar_ui as ui
    from src.ui import series_columns
    p = _project(tmp_path)
    season = p.subprojects[0].id
    sc = _scorecard(app, p, season)                        # a podcast: the columns are on
    assert sc.calendar_view.isVisible() and not sc.calendar_table.isVisible()
    text = sc.calendar_view.text()
    assert "<b>This season</b>" in text and "Everything, by date" in text
    assert "manuscript" not in text.lower()                # the season's own words
    grid_cols = sc.table.columnCount()
    ui.on_view_link(sc, "this-all")
    app.processEvents()
    assert sc.calendar_table.isVisible() and not sc.table.isVisible()
    assert not sc.ribbon.isVisible() and not sc.legend.isVisible()
    assert sc.table.columnCount() == grid_cols             # hidden, not changed
    heads, cells = _calendar_cells(sc)
    assert heads == ["Publish date", "Title", "In", "Status", "Length", "Link"]
    assert [c[1] for c in cells] == ["Chapter 1 “The Storm”", "Chapter 2 “The Pier”",
                                     "Chapter 3 “Ash Road”", "Episode 1 “Low Tide”",
                                     "Episode 2 “The Call Log”"]
    assert cells[3][2] == "The Fall · Podcast" and cells[3][4].endswith("min")
    assert cells[0][4] == f"{len(PIER.split()):,}"         # a novel's length in words
    assert "What's next" in sc.series_next.text() and "across the project" in \
        sc.series_next.text()
    assert "CSV…" in sc.calendar_view.text() and "(.ics)" in sc.calendar_view.text()
    # a date typed in the calendar …
    monkeypatch.setattr(series_columns, "ask_text", lambda *a: ("3 Dec 2026", True))
    ui.on_cell(sc, 3, _col(sc, ui.DATE))                   # Episode 1
    app.processEvents()
    _heads, cells = _calendar_cells(sc)
    assert cells[0][:2] == ["3 Dec 2026", "Episode 1 “Low Tide”"]   # first now: dated
    # … shows on the season's series page
    ui.on_view_link(sc, "this-one")
    app.processEvents()
    assert sc.table.isVisible() and not sc.calendar_table.isVisible()
    assert sc.ribbon.isVisible() and sc.legend.isVisible()
    r = sc._row_of("f1")
    assert sc.table.item(r, 3).text() == "3 Dec 2026"
    # a date typed on the series page shows in the calendar
    monkeypatch.setattr(series_columns, "ask_text", lambda *a: ("2026-11-29", True))
    series_columns.on_click(sc, sc._row_of("f2"), 3)
    ui.on_view_link(sc, "this-all")
    app.processEvents()
    _heads, cells = _calendar_cells(sc)
    assert [c[1] for c in cells[:2]] == ["Episode 2 “The Call Log”", "Episode 1 “Low Tide”"]
    assert ss.publish_date(p, "f2") == "2026-11-29"
    # the status menu, in the row's own kind; a bad date changes nothing
    menus = []
    monkeypatch.setattr(series_columns, "exec_menu", lambda m: menus.append(
        [a.text() for a in m.actions()]))
    ui.on_cell(sc, 2, _col(sc, ui.STATUS))                 # Chapter 1 (undated, first)
    assert menus and "Recorded" in menus[0]
    monkeypatch.setattr(series_columns, "ask_text", lambda *a: ("soon", True))
    ui.on_cell(sc, 2, _col(sc, ui.DATE))
    assert "isn't a date" in sc.status_label.text() and ss.publish_date(p, "c1") == ""
    sc.close()


def test_clicking_a_title_opens_the_part_in_write(app, tmp_path):
    from src.ui import release_calendar_ui as ui
    p = _project(tmp_path)
    sc = _scorecard(app, p, p.subprojects[0].id)
    opened = []

    class Tree:
        def open_chapter(self, scope, cid):
            opened.append((scope, cid))
            return True

    class Editor:
        manuscript_tree = Tree()
    sc.set_live_source(Editor())
    ui.on_view_link(sc, "this-all")
    ui.on_cell(sc, 0, _col(sc, ui.NAME))
    assert opened == [(None, "c1")]
    ui.on_cell(sc, 4, _col(sc, ui.WHERE))
    assert opened[-1] == (p.subprojects[0].id, "f2")
    sc.set_live_source(None)
    assert not ui.open_part(sc, None, "c1")
    assert "Open the project" in sc.status_label.text()
    sc.close()


def test_adapted_pairs_show_in_their_own_column(app, tmp_path):
    from src.data import adapted_from as af
    from src.ui import release_calendar_ui as ui
    p = _project(tmp_path)
    assert af.link(p, "f1", "c2")
    sc = _scorecard(app, p, p.subprojects[0].id)
    ui.on_view_link(sc, "this-all")
    heads, cells = _calendar_cells(sc)
    assert heads[-1] == "Adapted"
    by_title = {c[1]: c[-1] for c in cells}
    assert by_title["Episode 1 “Low Tide”"] == "from “The Pier” (Night Shift)"
    assert by_title["Chapter 2 “The Pier”"] == "as “Low Tide” (The Fall)"
    assert by_title["Chapter 1 “The Storm”"] == ""
    sc.close()


# ── Exports ────────────────────────────────────────────────────────────

def _parse_ics(raw: bytes):
    """A strict reading of RFC 5545's shape: CRLF lines no longer than 75
    octets, folds unfolded, BEGIN/END nested, each event with its
    required properties. Returns the events as {name: value}."""
    assert raw.endswith(b"\r\n")
    lines = raw.split(b"\r\n")[:-1]
    assert all(b"\n" not in l and b"\r" not in l and len(l) <= 75 for l in lines)
    unfolded = []
    for l in lines:
        if l[:1] == b" ":
            unfolded[-1] += l[1:]
        else:
            unfolded.append(l)
    text = [l.decode("utf-8") for l in unfolded]
    assert text[0] == "BEGIN:VCALENDAR" and text[-1] == "END:VCALENDAR"
    head = dict(l.split(":", 1) for l in text[1:5])
    assert head["VERSION"] == "2.0" and head["PRODID"]
    events, cur, stack = [], None, []
    for l in text:
        name, _, value = l.partition(":")
        if name == "BEGIN":
            stack.append(value)
            if value == "VEVENT":
                cur = {}
        elif name == "END":
            assert stack.pop() == value
            if value == "VEVENT":
                events.append(cur)
                cur = None
        elif cur is not None:
            cur[name] = value
    assert not stack
    for e in events:
        assert {"UID", "DTSTAMP", "DTSTART;VALUE=DATE", "SUMMARY"} <= set(e)
        datetime.strptime(e["DTSTART;VALUE=DATE"], "%Y%m%d")
        datetime.strptime(e["DTSTAMP"], "%Y%m%dT%H%M%SZ")
    assert len({e["UID"] for e in events}) == len(events)
    return events


def test_the_ics_parses_and_holds_titles_only(app, tmp_path, monkeypatch):
    from src.ui import release_calendar_ui as ui
    p = _project(tmp_path)
    p.subprojects[0].manuscript.chapters[1].title = (
        "The Call Log, the Harbour; and a very long title that needs folding " * 2)
    ss.set_date(p, "c2", "2026-12-08")
    ss.set_link(p, "c2", "https://example.com/private-ish")
    with pk.as_manuscript(p, p.subprojects[0].id):
        ss.set_date(p, "f2", "2026-12-01")
    text = rc.to_ics(p, stamp=datetime(2026, 11, 28, 9, 0, tzinfo=timezone.utc))
    events = _parse_ics(text.encode("utf-8"))
    assert [e["DTSTART;VALUE=DATE"] for e in events] == ["20261201", "20261208"]
    assert events[1]["SUMMARY"] == "The Pier (Night Shift)"
    assert events[0]["SUMMARY"].startswith("The Call Log\\, the Harbour\\; and")
    assert "example.com" not in text and "tide came in" not in text   # titles only
    sc = _scorecard(app, p, p.subprojects[0].id)
    ui.on_view_link(sc, "this-all")
    out = tmp_path / "out" / "calendar.ics"
    assert ui.export(sc, "ics", str(out)) == str(out)
    assert len(_parse_ics(out.read_bytes())) == 2
    asked = []
    monkeypatch.setattr(ui, "ask_save", lambda parent, title, name, filters:
                        asked.append(name) or str(tmp_path / "out" / name))
    ui.on_view_link(sc, "export-csv")
    assert asked == ["Night Shift calendar.csv"]
    rows = list(csv.reader(io.StringIO((tmp_path / "out" / asked[0]).read_text("utf-8-sig"))))
    assert rows[0] == list(rc.CSV_HEADERS)
    assert rows[1][:5] == ["2026-12-01", "Episode 2", rows[1][2], "The Fall", "Podcast"]
    assert rows[2][:4] == ["2026-12-08", "Chapter 2", "The Pier", "Night Shift"]
    assert rows[2][7] == "https://example.com/private-ish"
    assert len(rows) == 6
    sc.close()


def test_no_dates_means_no_calendar_file(app, tmp_path):
    from src.ui import release_calendar_ui as ui
    p = _project(tmp_path)
    sc = _scorecard(app, p, p.subprojects[0].id)
    assert ui.export(sc, "ics", str(tmp_path / "x.ics")) == ""
    assert not (tmp_path / "x.ics").exists()
    sc.close()


# ── Nothing new for one manuscript ─────────────────────────────────────

@pytest.mark.parametrize("kind", ["novel", "podcast", "journalism"])
def test_a_one_manuscript_projects_scorecard_is_unchanged(app, tmp_path, kind):
    from src.ai import readiness as rd
    p = _project(tmp_path, kind, season=False)
    sc = _scorecard(app, p)
    g = rd.grid(sc.report)
    assert sc.table.columnCount() == len(g.columns) + (0 if kind == "novel" else 4)
    assert not sc.calendar_view.isVisible() and not sc.calendar_table.isVisible()
    assert sc.table.isVisible() and sc.legend.isVisible()
    assert not rc.offered(p)
    assert _kind_json(p) is None                           # nothing written
    sc.close()


def test_a_novel_with_novellas_and_the_columns_off_sees_nothing_new(app, tmp_path):
    p = _project(tmp_path, "novel", season=None)           # a novella of the novel's kind
    sc = _scorecard(app, p)
    assert not sc.calendar_view.isVisible()                # the columns are off
    from src.ui import series_columns
    series_columns.toggle(sc)
    app.processEvents()
    assert sc.calendar_view.isVisible()                    # offered once they are on
    assert "<b>This manuscript</b>" in sc.calendar_view.text()
    series_columns.toggle(sc)
    assert "series" not in (_kind_json(p) or {})
    sc.close()


def test_another_project_starts_on_this_manuscript(app, tmp_path):
    from src.ai import readiness as rd
    from src.ui import release_calendar_ui as ui
    (tmp_path / "a").mkdir()
    p = _project(tmp_path / "a")
    sc = _scorecard(app, p, p.subprojects[0].id)
    ui.on_view_link(sc, "this-all")
    assert sc.calendar_table.isVisible()
    (tmp_path / "b").mkdir()
    q = _project(tmp_path / "b", name="Other")
    pk.set_current(q)
    sc.set_project(q)
    sc.manuscript_combo.setCurrentIndex(sc.manuscript_combo.findData(q.subprojects[0].id))
    sc._render(rd.book_report(q, scope=q.subprojects[0].id))
    assert not sc.calendar_table.isVisible() and sc.table.isVisible()
    sc.close()


# ── Backwards compatible (rule 11) ─────────────────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_opens_shows_the_calendar_and_saves_unchanged(
        app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from src.ui import release_calendar_ui as ui

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    path = _project(tmp_path, kind, season=None).project_path   # one kind, two manuscripts

    def round_trip():
        p = WriterProject.load_project(path)
        sc = _scorecard(app, p)
        if ss.shown(p):
            ui.on_view_link(sc, "this-all")
            assert sc.calendar_table.rowCount() == 5
            ui.on_view_link(sc, "this-one")
        sc.close()
        p.save_project(path)
        pk.set_current(None)

    def files():                                         # each opening stamps "opened_at"
        return {k: v for k, v in _files(tmp_path).items()
                if "backup_" not in k and "companion_state" not in k}
    round_trip()                                         # the word counts, worked out once
    before = files()
    round_trip()
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            p = WriterProject.load_project(str(path))
            sc = _scorecard(app, p)
            assert not sc.calendar_view.isVisible()
            sc.close()
            p.save_project(str(path))
            return p
        round_trip()                                     # the word counts, worked out once
        first = path.read_bytes()
        names = sorted(f.name for f in d.iterdir())
        p = round_trip()
        assert path.read_bytes() == first
        assert not pk.kind_path(p).exists()
        assert [n for n in sorted(f.name for f in d.iterdir()) if n not in names
                and "readiness" not in n and "companion" not in n] == []
    finally:
        shutil.rmtree(d, ignore_errors=True)
