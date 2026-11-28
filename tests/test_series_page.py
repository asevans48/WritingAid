"""F.13: the series page, status columns on the Critique's scorecard."""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import series_status as ss
from src.models import project_kind as pk
from src.models.project import Chapter, Manuscript, WriterProject

sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat

SAY = "The tide came in over the pier and nobody saw it. " * 40


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Cancel))
    from src.ui import series_columns as sc_mod
    monkeypatch.setattr(sc_mod, "open_url", lambda address: None)   # never a browser


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app
    from src.ui import kind_words                    # F.9's fix: the filter goes with us
    f = kind_words._STATE.get("filter")
    if f is not None:
        try:
            app.removeEventFilter(f)
        except RuntimeError:
            pass
        kind_words._STATE["filter"] = None


def _project(tmp_path, kind="podcast", name="night"):
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / f"{name}.writerproj")
    for n, title, text in ((1, "Cold Case", SAY), (2, "The Pier", SAY), (3, "Ash Road", "")):
        ch = Chapter(id=f"c{n}", number=n, title=title, folder_root=p.manuscript.folder_root)
        ch.content = text
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


def _kind_file(p):
    path = pk.kind_path(p)
    return json.loads(path.read_text()) if path.exists() else None


def _scorecard(app, p):
    from src.ai import readiness as rd
    from src.ui.scorecard_widget import ScorecardWidget
    pk.set_current(p)
    sc = ScorecardWidget()
    sc.resize(1200, 800)
    sc.set_project(p)
    sc.show()
    sc._render(rd.book_report(p))
    app.processEvents()
    return sc


def _heads(sc):
    t = sc.table
    return [" ".join(t.horizontalHeaderItem(c).text().split()) for c in range(t.columnCount())]


def _cells(sc, cid):
    r = sc._row_of(cid)
    return [sc.table.item(r, c).text() for c in range(4)]


# ── The statuses ───────────────────────────────────────────────────────

def test_statuses_save_and_reopen_and_drafted_and_revised_follow_the_stage(tmp_path):
    from src.ai import chapter_stages as cst
    p = _project(tmp_path)
    c1, c2, c3 = p.manuscript.chapters
    assert [ss.status(p, None, c) for c in (c1, c2, c3)] == ["drafted", "drafted", "planned"]
    assert not pk.kind_path(p).exists()                    # reading writes nothing
    cst.set_stage(p, None, ["c2"], "copyedit")
    assert ss.status(p, None, c2) == "revised"             # from its stage
    cst.set_stage(p, None, ["c2"], "line")
    assert ss.status(p, None, c2) == "drafted"
    assert ss.set_status(p, "c1", "published") and ss.set_status(p, "c2", "recorded")
    assert ss.set_status(p, "c3", "planned")
    assert ss.set_link(p, "c1", " https://example.com/1 ") and ss.set_date(p, "c1", "1 Dec 2026")
    # drafted and revised are never stored: they follow the stage
    assert ss.set_status(p, "c2", "revised")
    assert ss.entry(p, "c2")["status"] == ""
    ss.set_status(p, "c2", "recorded")
    # reopened: a new project object on the same file
    q = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    q.project_path = p.project_path
    pk.set_kind(q, "podcast")
    q.manuscript.chapters = [Chapter(id=c.id, number=c.number, title=c.title, content=c.content)
                             for c in p.manuscript.chapters]
    assert [ss.status(q, None, c) for c in q.manuscript.chapters] == \
        ["published", "recorded", "planned"]
    assert ss.link(q, "c1") == "https://example.com/1"
    assert ss.publish_date(q, "c1") == "2026-12-01"
    assert _kind_file(p)["series"]["chapters"]["c1"] == {
        "status": "published", "link": "https://example.com/1", "date": "2026-12-01"}
    assert ss.set_date(p, "c1", "not a date") is False      # refused, nothing changed
    assert ss.publish_date(p, "c1") == "2026-12-01"
    # back to following: entries left with nothing are removed
    ss.set_status(p, "c3", "")
    assert "c3" not in _kind_file(p)["series"]["chapters"]


def test_next_follows_the_statuses(tmp_path):
    p = _project(tmp_path)
    chs = p.manuscript.chapters
    ch, now, to = ss.next_part(p, None, chs)
    assert (ch.id, now, to) == ("c3", "planned", "drafted")      # the one not yet drafted
    chs[2].content = SAY
    ch, now, to = ss.next_part(p, None, chs)
    assert (ch.id, now, to) == ("c1", "drafted", "revised")      # first in order
    ss.set_status(p, "c1", "recorded")
    assert ss.next_part(p, None, chs)[0].id == "c2"
    for c in ("c1", "c2", "c3"):
        ss.set_status(p, c, "published")
    assert ss.next_part(p, None, chs) is None
    assert ss.next_part(p, None, []) is None
    from src.ui import series_columns
    assert "Every episode is published" in series_columns.next_line(p, None, chs)


def test_filed_for_an_article_and_recorded_for_the_others(tmp_path):
    assert ss.label(_project(tmp_path, "journalism"), "recorded") == "Filed"
    assert ss.label(_project(tmp_path, "editorial_series", "e"), "recorded") == "Filed"
    assert ss.label(_project(tmp_path, "video_series", "v"), "recorded") == "Recorded"


def test_the_kind_file_keeps_its_other_keys_and_a_newer_file_is_never_written(tmp_path):
    from src.data import runtime
    p = _project(tmp_path)
    runtime.set_pace(p, 160)
    path = pk.kind_path(p)
    data = json.loads(path.read_text())
    data["people"] = {"x": {"role": "Clerk"}}
    data["chapter_videos"] = {"c1": ["card"]}
    path.write_text(json.dumps(data))
    ss.set_status(p, "c1", "recorded")
    after = json.loads(path.read_text())
    assert after["pace"] == 160 and after["people"] == {"x": {"role": "Clerk"}}
    assert after["chapter_videos"] == {"c1": ["card"]}
    assert after["series"]["chapters"]["c1"]["status"] == "recorded"
    after["format_version"] = 99
    path.write_text(json.dumps(after))
    before = path.read_bytes()
    assert ss.set_status(p, "c1", "published") is False
    assert path.read_bytes() == before


def test_a_moved_or_reordered_part_keeps_its_status_and_an_id_clash_copies_it(tmp_path, app):
    from src.data import chapter_move as cm
    path = tmp_path / "Saga.writerproj"
    p = WriterProject(name="Saga", manuscript=Manuscript(title="Main"))
    p.manuscript.chapters = [Chapter(id=f"m{i}", number=i, title=f"Video {i}", content=SAY)
                             for i in (1, 2, 3)]
    fall = p.create_subproject("The Fall")
    fall.manuscript.chapters = [Chapter(id="m2", number=1, title="Clash", content="Text.")]
    p._normalize_manuscript_roots()
    pk.set_kind(p, "video_series")
    p.save_project(str(path))
    ss.set_status(p, "m1", "published")
    ss.set_status(p, "m2", "recorded")
    ss.set_link(p, "m2", "https://example.com/2")
    # a move with no clash: the id stays, so the status stays
    r1 = cm.move_chapters(p, [(None, "m1")], fall.id, project_file=str(path))
    assert r1.moved[0].chapter_id == "m1"
    scope, ch = p.find_chapter_with_scope("m1")
    assert scope == fall.id and ss.status(p, scope, ch) == "published"
    # an id clash: copied to the new id, the one that stays keeps its own
    before = pk.kind_path(p).read_bytes()
    r2 = cm.move_chapters(p, [(None, "m2")], fall.id, project_file=str(path))
    new = r2.moved[0].chapter_id
    assert new != "m2"
    assert ss.entry(p, new) == {"status": "recorded", "link": "https://example.com/2", "date": ""}
    cm.undo(p, r2, project_file=str(path))
    assert pk.kind_path(p).read_bytes() == before
    # reordering (the tree's ↑ / ↓ renumber; the ids stay)
    ms = p.manuscript
    ms.chapters.reverse()
    for n, c in enumerate(ms.chapters, 1):
        c.number = n
    assert {c.id: ss.status(p, None, c) for c in ms.chapters}["m2"] == "recorded"
    assert ss.copy_chapters(p, [("zz", "yy")]) is None


def test_an_articles_date_is_its_packages_date(tmp_path):
    from src.ai import article_package as ap
    from src.data import submission_store as store
    p = _project(tmp_path, "journalism")
    assert ss.publish_date(p, "c1") == ""                   # the day of the export
    assert ss.set_date(p, "c1", "", ) is True and not store.path_for(p).exists()
    assert ss.set_date(p, "c1", "2026-12-03")
    assert store.text(p, store.chapter_scope("c1"), ap.DATE) == "3 December 2026"
    assert ap.value(p, store.chapter_scope("c1"), ap.DATE) == "3 December 2026"
    assert ss.publish_date(p, "c1") == "3 December 2026"
    assert ss.set_date(p, "c1", "4 December 2026")
    versions = store.document(p, store.chapter_scope("c1"), ap.DATE)["versions"]
    assert [v["text"] for v in versions] == ["3 December 2026"]     # kept, not lost
    assert not (_kind_file(p) or {}).get("series")             # not a second field


# ── The scorecard ──────────────────────────────────────────────────────

def test_a_novels_scorecard_is_unchanged_unless_the_columns_are_turned_on(app, tmp_path):
    from src.ai import readiness as rd
    from src.ui import series_columns
    p = _project(tmp_path, "novel")
    sc = _scorecard(app, p)
    g = rd.grid(sc.report)
    assert sc.table.columnCount() == len(g.columns)
    assert not any(h.startswith("Progress") for h in _heads(sc))
    assert not sc.series_next.isVisible()
    assert "Show status, length, video and date" in sc.series_link.text()
    assert not pk.kind_path(p).exists()                     # showing it wrote nothing
    series_columns.toggle(sc)                              # offered: the writer turns it on
    app.processEvents()
    assert sc.table.columnCount() == len(g.columns) + 4
    assert _heads(sc)[:4] == ["Progress Status", "Progress Length",
                              "Progress Video or link", "Progress Publish date"]
    assert _kind_file(p)["series"] == {"shown": True}
    assert sc.series_next.isVisible() and "What's next" in sc.series_next.text()
    assert "chapters published" in sc.series_next.text()     # a Novel's words
    series_columns.toggle(sc)
    assert sc.table.columnCount() == len(g.columns)
    assert "series" not in _kind_file(p)
    sc.close()


@pytest.mark.parametrize("kind", ["video_series", "podcast", "editorial_series", "journalism"])
def test_every_other_kind_shows_the_columns_first(app, tmp_path, kind):
    from src.ai import readiness as rd
    p = _project(tmp_path, kind)
    ss.set_status(p, "c1", "published")
    ss.set_link(p, "c1", "https://example.com/1")
    ss.set_date(p, "c1", "2026-12-01")
    sc = _scorecard(app, p)
    assert sc.table.columnCount() == len(rd.grid(sc.report).columns) + 4
    status, length, video, when = _cells(sc, "c1")
    assert status == "Published" and when == "1 Dec 2026"
    if kind in ("video_series", "podcast"):
        assert length.endswith("min") and video == "🔗"
        assert _heads(sc)[2] == "Progress Video or link"
    else:
        assert length == f"{len(SAY.split()):,}" and video == "🔗"
        assert _heads(sc)[2] == "Progress Link"
    assert _cells(sc, "c2")[0] == "Drafted" and _cells(sc, "c3")[:2] == ["Planned", "—"]
    book = sc._row_of(rd.BOOK_ROW)
    if book >= 0:
        assert sc.table.item(book, 0).text() == "1 of 3"
    nxt = sc.series_next.text()
    assert "“Ash Road”" in nxt and pk.word(p, "chapter", plural=True) in nxt
    sc.close()


def test_minutes_and_the_target_beside_them(app, tmp_path):
    from src.data import runtime
    p = _project(tmp_path, "podcast")
    runtime.set_target(p, runtime.CHAPTER, 18, 25)
    sc = _scorecard(app, p)
    item = sc.table.item(sc._row_of("c1"), 1)
    words = len(SAY.split())
    assert item.text() == f"{round(words / 150)} min"
    assert "short of your target of 18–25 min" in item.toolTip()
    sc.close()


def test_clicking_a_cell_changes_it(app, tmp_path, monkeypatch):
    from src.ui import series_columns
    p = _project(tmp_path, "video_series")
    sc = _scorecard(app, p)
    menus = []

    def pick(menu, text):
        for a in menu.actions():
            if a.text().startswith(text):
                a.trigger()
                return
        raise AssertionError([a.text() for a in menu.actions()])
    monkeypatch.setattr(series_columns, "exec_menu", lambda m: menus.append(m))
    r = sc._row_of("c2")
    sc._on_cell(r, 0)                                     # Status
    assert [a.text() for a in menus[-1].actions() if a.text()][:4] == \
        ["Planned", "From its stage: Drafted", "Recorded", "Published"]
    pick(menus[-1], "Recorded")
    assert ss.entry(p, "c2")["status"] == "recorded"
    assert _cells(sc, "c2")[0] == "Recorded"
    sc._on_cell(sc._row_of("c2"), 0)
    pick(menus[-1], "From its stage")
    assert _cells(sc, "c2")[0] == "Drafted"
    # the link
    answers = iter([("https://example.com/pier", True), ("next Tuesday", True),
                    ("2 January 2027", True)])
    monkeypatch.setattr(series_columns, "ask_text", lambda *a: next(answers))
    sc._on_cell(sc._row_of("c2"), 2)
    pick(menus[-1], "Type the link")
    assert ss.link(p, "c2") == "https://example.com/pier" and _cells(sc, "c2")[2] == "🔗"
    opened = []
    monkeypatch.setattr(series_columns, "open_url", opened.append)
    sc._on_cell(sc._row_of("c2"), 2)
    pick(menus[-1], "🔗 Open the link")
    assert opened == ["https://example.com/pier"]
    # the date: not a date is refused and said; a date is saved
    sc._on_cell(sc._row_of("c2"), 3)
    assert "isn't a date" in sc.status_label.text() and ss.publish_date(p, "c2") == ""
    sc._on_cell(sc._row_of("c2"), 3)
    assert ss.publish_date(p, "c2") == "2027-01-02" and _cells(sc, "c2")[3] == "2 Jan 2027"
    # a double-click on these columns opens nothing else
    sc._fix_cell(sc._row_of("c2"), 3)
    sc.close()


def test_the_status_menu_also_moves_the_stage(app, tmp_path, monkeypatch):
    from src.ai import chapter_stages as cst
    from src.ui import series_columns
    p = _project(tmp_path, "podcast")
    sc = _scorecard(app, p)
    menus = []
    monkeypatch.setattr(series_columns, "exec_menu", lambda m: menus.append(m))
    sc._on_cell(sc._row_of("c1"), 0)
    sub = next(a.menu() for a in menus[-1].actions() if a.menu() is not None)
    assert sub.title() == "Stage (No stage)"
    next(a for a in sub.actions() if a.text() == "Proof").trigger()
    assert cst.stage_of(p, None, "c1") == "proof"
    assert _cells(sc, "c1")[0] == "Revised"
    sc.close()


def test_a_chapters_studio_video_shows_and_opens(app, tmp_path, monkeypatch):
    from src.ui import series_columns
    from src.video_studio import chapter_video
    p = _project(tmp_path, "video_series")

    class Card:
        id, name = "k1", "trailer"
    monkeypatch.setattr(chapter_video, "marks", lambda project: {"c1": 1})
    monkeypatch.setattr(chapter_video, "cards", lambda project, cid: [Card()] if cid == "c1" else [])
    sc = _scorecard(app, p)
    assert _cells(sc, "c1")[2] == "▶ 1"
    menus, opened = [], []
    monkeypatch.setattr(series_columns, "exec_menu", lambda m: menus.append(m))
    from src.ui.video_studio import chapter_video_ui
    monkeypatch.setattr(chapter_video_ui, "open_from_write",
                        lambda w, project, cid: opened.append(cid) or True)
    sc._on_cell(sc._row_of("c1"), 2)
    next(a for a in menus[-1].actions() if a.text() == "▶ Open “trailer” in the Studio").trigger()
    assert opened == ["k1"]
    sc.close()


def test_a_novel_from_before_opens_shows_and_saves_unchanged(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))
        first = path.read_bytes()
        before = sorted(f.name for f in d.iterdir())
        p = WriterProject.load_project(str(path))
        sc = _scorecard(app, p)
        assert not any(h.startswith("Progress") for h in _heads(sc))
        sc.close()
        p.save_project(str(path))
        assert path.read_bytes() == first
        after = sorted(f.name for f in d.iterdir())
        assert not pk.kind_path(p).exists()
        assert [n for n in after if n not in before and "readiness" not in n] == []
    finally:
        shutil.rmtree(d, ignore_errors=True)
