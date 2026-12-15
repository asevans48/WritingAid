"""F.9: real people and the timeline of a true story."""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import people_timeline as pt
from src.data import sources_store as store
from src.models import project_kind as pk
from src.models.project import (
    Chapter, Character, Manuscript, PlotEvent, WriterProject,
)
from src.utils import timeline_checks as tc

sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat
ROOT = Path(__file__).resolve().parent.parent

TEXT = ("When the dam failed in 1963, the water reached the church steps.\n"
        "The valley has not been farmed since.\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch, tmp_path):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QInputDialog, QMessageBox
    monkeypatch.setattr(QMessageBox, "question",
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Cancel))
    from PyQt6.QtCore import QSettings
    QSettings("WritingAid", "Timeline").remove("timeline/order")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app
    # kind_words' filter is a child of this application, which may go with
    # this file: let the next file's application get one of its own.
    from src.ui import kind_words
    f = kind_words._STATE.get("filter")
    if f is not None:
        try:
            app.removeEventFilter(f)
        except RuntimeError:
            pass
        kind_words._STATE["filter"] = None


def _project(tmp_path, kind="journalism", true=False):
    p = WriterProject(name="Valley Water", manuscript=Manuscript(title="Valley Water"))
    p.project_path = str(tmp_path / "valley.writerproj")
    for n, title in ((1, "The Flood"), (2, "After")):
        ch = Chapter(id=f"c{n}", number=n, title=title, folder_root=p.manuscript.folder_root)
        ch.content = TEXT if n == 1 else "Nothing happened that week.\n"
        p.manuscript.chapters.append(ch)
    p.characters = [Character(id="dana", name="Dana Shaw", character_type="major",
                              backstory="Grew up by the river.", want="The truth",
                              character_arc="Positive change")]
    p.story_planning.freytag_pyramid.events = [
        PlotEvent(id="e1", title="The dam fails", act=1, stage="climax"),
        PlotEvent(id="e2", title="The mill closes", act=2),
        PlotEvent(id="e3", title="Council meets", act=1, stage="exposition")]
    pk.set_kind(p, kind)
    if true:
        pk.set_true_story(p, True)
    return p


def _kind_file(p):
    path = pk.kind_path(p)
    return json.loads(path.read_text()) if path.exists() else None


# ── The date check ─────────────────────────────────────────────────────

def test_dates_are_read_as_typed():
    assert tc.parse_date("1962-03-04").label() == "4 March 1962"
    assert tc.parse_date("March 4, 1962").label() == "4 March 1962"
    assert tc.parse_date("4 March 1962").label() == "4 March 1962"
    assert tc.parse_date("March 1962").label() == "March 1962"
    assert tc.parse_date("c. 1962").label() == "1962"
    assert tc.parse_date("the 1960s").label() == "the 1960s"
    assert tc.parse_date("3/4/1962").label() == "4 March 1962"
    assert tc.parse_date("someday") is None and tc.parse_date("") is None


def test_a_made_up_contradiction_of_date_and_of_order_is_found():
    events = [tc.Event("a", "The dam fails", tc.parse_date("1962-03-04")),
              tc.Event("v", "Council votes to sell the reservoir", tc.parse_date("2025-05-03")),
              tc.Event("u", "The audit comes out", tc.parse_date("2025-06-01"))]
    text = ("When the dam failed in 1963, the valley flooded.\n"
            "Two weeks after the audit came out, the council voted to sell the reservoir.\n")
    found = tc.find(text, events)
    assert [c.what for c in found] == ["date", "order"]
    assert found[0].quote == "dam failed in 1963"
    assert "4 March 1962" in found[0].message and "1963" in found[0].message
    assert "3 May 2025" in found[1].message and found[1].other_id == "v"


def test_what_agrees_or_is_about_something_else_is_not_flagged():
    events = [tc.Event("a", "The dam fails", tc.parse_date("1962-03-04")),
              tc.Event("m", "The mill closes", tc.parse_date("1974"))]
    clean = ("In 1962 the dam failed.\n"
             "The dam failed on March 4, 1962, a Sunday.\n"
             "The dam, built in 1931, failed after three days of rain.\n"
             "Three days after the dam failed, on March 7, 1962, the governor came.\n"
             "The mill closed in 1974, twelve years after the dam failed in 1962.\n"
             "By the late 1970s the mill had closed.\n"
             "The county was founded in 1851.\n"
             "The mill closed in the 1970s.\n")
    assert tc.find(clean, events) == []
    assert tc.find("The mill closed before the dam failed.", events)[0].what == "order"


def test_the_score_matches_the_scorer_and_decides_whether_it_runs():
    sys.path.insert(0, str(ROOT / "scripts"))
    import score_timeline
    res = score_timeline.score()
    assert res["right"] == tc.SCORES["right"]
    assert res["right"] + res["wrong"] == tc.SCORES["flags"]
    assert res["clean_rate"] == tc.SCORES["clean_per_1000"]
    assert res["meets"] == tc.meets() is True


def test_the_continuity_check_reads_a_true_story_against_its_timeline(tmp_path):
    from src.ai import readiness as rd
    p = _project(tmp_path)
    pt.set_event(p, "e1", date="1962-03-04", chapters=["c1"])
    ch = p.manuscript.chapters[0]
    r = rd.chapter_report(p, ch, checks=["continuity"], save=False, use_cache=False)
    res = r.results["continuity"]
    assert res.status == rd.Status.NEEDS_MODEL                  # the model reads the rest
    assert [i.text for i in res.items] == ["dam failed in 1963"]
    assert "Read against your timeline (1 dated event): 1 told differently." in res.message
    assert res.items[0].key.startswith("timeline:")
    # A fake model's findings and the timeline's together; nothing private asked.
    from src.ai import story_read
    seen = []

    def fake(llm, project, chapter, text, book, compact, ledger=None):
        seen.append(text)
        return {"continuity": [], "character": [], "jump": [], "facts": []}
    import src.ai.story_read as srd
    orig = srd.read_chapter
    srd.read_chapter = fake
    try:
        class LLM:
            model = "fake"
        r = rd.chapter_report(p, ch, checks=["continuity"], save=False, use_cache=False, llm=LLM())
    finally:
        srd.read_chapter = orig
    assert [i.text for i in r.results["continuity"].items] == ["dam failed in 1963"]
    assert seen and "1962-03-04" not in seen[0]


def test_a_novel_and_a_fictional_podcast_keep_continuity_as_before(tmp_path):
    from src.ai.readiness_checks import story
    for kind in ("novel", "podcast"):
        p = _project(tmp_path, kind)
        pt.set_event(p, "e1", date="1962-03-04")       # even with a date stored by a newer app
        assert pt.dated_events(p) == [] and pt.fingerprint(p) == ""

        class Ctx:
            project, chapter, text, book = p, p.manuscript.chapters[0], TEXT, None
        assert story._continuity_key(Ctx) == story._sheet_key(Ctx)


# ── Stored beside the project, never on the models ─────────────────────

def test_people_and_dates_go_in_the_kind_file_keyed_by_id(tmp_path):
    p = _project(tmp_path)
    s = store.add(p, "Dana Shaw", "person", reach="555-0100", notes="Met at the diner")
    assert pt.set_person(p, "dana", role="Council clerk", on_record="Spoke on 3 May",
                         source=s["id"], say_as="")
    assert pt.set_event(p, "e1", date="1962-03-04", chapters=["c1"], sources=[s["id"]])
    data = _kind_file(p)
    assert data["people"] == {"dana": {"role": "Council clerk", "on_record": "Spoke on 3 May",
                                       "source": s["id"]}}
    assert data["events"] == {"e1": {"date": "1962-03-04", "chapters": ["c1"],
                                     "sources": [s["id"]]}}
    raw = pk.kind_path(p).read_text()
    assert "555-0100" not in raw and "diner" not in raw            # only the id
    p.save_project(p.project_path)
    saved = Path(p.project_path).read_text()
    assert "Council clerk" not in saved and "1962-03-04" not in saved and "people" not in \
        json.loads(saved)
    assert not hasattr(p.characters[0], "role")
    # Emptied: the entry goes; nothing else changes.
    pt.set_person(p, "dana", role="", on_record="", source="")
    assert "people" not in _kind_file(p)
    # A deleted source is shown as such, not an error.
    store.remove(p, s["id"])
    assert pt.source_label(p, s["id"]) == pt.DELETED_SOURCE


def test_nothing_from_people_or_the_timeline_reaches_a_model_or_an_export():
    for folder in ("src/ai", "src/export"):
        for f in (ROOT / folder).rglob("*.py"):
            text = f.read_text(encoding="utf-8")
            assert "people_timeline" not in text or f.name in ("story.py",), f
    story = (ROOT / "src/ai/readiness_checks/story.py").read_text()
    assert "people_timeline.dated_events" in story and "sources" not in \
        story.split("_against_timeline", 1)[1]


def test_a_moved_chapter_keeps_its_place_in_the_timeline(tmp_path):
    p = _project(tmp_path)
    pt.set_event(p, "e1", date="1962", chapters=["c1", "c2"])
    assert pt.follow_chapters(p, [("c1", "c9")]) is True
    assert pt.event(p, "e1")["chapters"] == ["c9", "c2"]
    assert pt.follow_chapters(p, [("zz", "c8")]) is None


# ── The screens ────────────────────────────────────────────────────────

def _chars(app, p):
    from src.ui.characters_widget import CharactersWidget
    pk.set_current(p)
    w = CharactersWidget()
    w.set_project(p)
    w.load_data(p.characters)
    w.resize(1100, 800)
    w.show()
    w.character_list.setCurrentRow(0)
    app.processEvents()
    return w


def _groups(page):
    from PyQt6.QtWidgets import QGroupBox
    return {g.title(): g for g in page.findChildren(QGroupBox)}


def _list_label(w):
    from PyQt6.QtWidgets import QLabel
    return next(l.text() for l in w.findChildren(QLabel) if l.text() in ("Characters", "People"))


@pytest.mark.parametrize("kind,true", [("journalism", False), ("editorial_series", False),
                                       ("podcast", True), ("video_series", True),
                                       ("novel", True)])
def test_a_true_story_shows_people_with_a_real_persons_fields(app, tmp_path, kind, true):
    p = _project(tmp_path, kind, true)
    w = _chars(app, p)
    try:
        page = w.current_character_widget
        assert _list_label(w) == "People"
        groups = _groups(page)
        part = page.person_part
        assert part.isVisible() and "Real person" in groups
        assert groups["Backstory"].isHidden()
        assert next(g for t, g in groups.items() if t.startswith("Story Arc Engine")).isHidden()
        assert (part.say_edit is not None) == (kind in ("podcast", "video_series"))
        part.role_edit.setText("Council clerk")
        part.role_edit.editingFinished.emit()
        assert pt.person(p, "dana")["role"] == "Council clerk"
        part.record_edit.setPlainText("Spoke at the 3 May meeting")
        w.get_data()                                    # the page is kept when the project saves
        assert pt.person(p, "dana")["on_record"] == "Spoke at the 3 May meeting"
        assert p.characters[0].backstory == "Grew up by the river."      # hidden, kept
        # ＋ New source with this name: added to the sources list and linked.
        c = part.source_combo
        c.setCurrentIndex(c.findData("new"))
        c.activated.emit(c.currentIndex())
        sid = pt.person(p, "dana")["source"]
        assert store.get(p, sid)["name"] == "Dana Shaw" and store.get(p, sid)["type"] == "person"
    finally:
        w.close()


@pytest.mark.parametrize("kind", ["novel", "podcast", "video_series"])
def test_a_novel_and_a_fictional_story_keep_todays_characters(app, tmp_path, kind):
    p = _project(tmp_path, kind)
    w = _chars(app, p)
    try:
        page = w.current_character_widget
        assert _list_label(w) == "Characters"
        assert getattr(page, "person_part", None) is None
        groups = _groups(page)
        assert "Real person" not in groups and not groups["Backstory"].isHidden()
        assert pk.kind_path(p).exists() is False
    finally:
        w.close()


def test_the_event_editor_gains_a_date_its_chapters_and_sources(app, tmp_path):
    from src.ui.plot.plot_event_editor import PlotEventEditor
    p = _project(tmp_path)
    s = store.add(p, "County archive", "document")
    pk.set_current(p)
    ev = p.story_planning.freytag_pyramid.events[0]
    ed = PlotEventEditor(event=ev)
    part = ed.timeline_fields
    assert part is not None and ed.windowTitle() == "Timeline Event"
    part.date_edit.setText("March 4, 1962")
    assert part.read_as.text() == "Read as 4 March 1962."
    part.date_edit.setText("someday")
    assert part.read_as.text().startswith("Not read as a date yet")
    part.date_edit.setText("1962-03-04")
    from PyQt6.QtCore import Qt
    part.chapters_list.item(0).setCheckState(Qt.CheckState.Checked)
    part.sources_list.item(0).setCheckState(Qt.CheckState.Checked)
    assert "Article 1" in part.chapters_list.item(0).text()        # the kind's words
    ed._save()
    assert pt.event(p, "e1") == {"date": "1962-03-04", "chapters": ["c1"], "sources": [s["id"]]}
    # A Novel's editor is as before.
    novel = _project(tmp_path / "n", "novel")
    pk.set_current(novel)
    ed2 = PlotEventEditor(event=novel.story_planning.freytag_pyramid.events[0])
    assert ed2.timeline_fields is None and ed2.windowTitle() == "Plot Event Editor"
    ed.close(), ed2.close()


def _timeline(app, p):
    from src.ui.plot.plot_timeline import PlotTimelineWidget
    pk.set_current(p)
    tl = PlotTimelineWidget()
    tl.resize(900, 900)
    tl.show()
    pyr = p.story_planning.freytag_pyramid
    tl.set_events(pyr.events, pyr.num_acts, pyr.act_names)
    _flush(app, tl)
    return tl


def _flush(app, widget):
    """Deferred deletes of this widget and its children only: an app-wide
    flush reaches other tests' half-gone widgets and crashed a worker
    (6 Dec, as the publishing tab's did on 5 Dec)."""
    from PyQt6.QtCore import QEvent, QObject
    app.processEvents()
    # Deepest first: findChildren lists a parent before its children, and a
    # parent's delete takes its children, so going forwards would touch a
    # child already gone (sip cannot tell for wrappers Qt made).
    for obj in reversed([widget] + widget.findChildren(QObject)):
        app.sendPostedEvents(obj, QEvent.Type.DeferredDelete.value)


def _texts(w):
    from PyQt6.QtWidgets import QLabel
    return [l.text() for l in w.findChildren(QLabel) if not l.isHidden()]


def test_the_timeline_shows_events_by_date_with_their_chapters_and_what_disagrees(app, tmp_path):
    from PyQt6.QtWidgets import QPushButton
    p = _project(tmp_path)
    s = store.add(p, "County archive", "document")
    pt.set_event(p, "e1", date="1962-03-04", chapters=["c1"], sources=[s["id"], "sGone"])
    pt.set_event(p, "e2", date="1974")
    pt.set_event(p, "e3", date="1950-06")
    tl = _timeline(app, p)
    try:
        texts = _texts(tl)
        dates = [t for t in texts if t.startswith("📅")]
        assert dates == ["📅 June 1950", "📅 4 March 1962", "📅 1974"]
        assert any("Told in: Article 1 · The Flood" in t and "County archive" in t
                   and pt.DELETED_SOURCE in t for t in texts)
        assert any(t.startswith("⚠ Article 1 · The Flood: “dam failed in 1963”") for t in texts)
        visible = [b.text() for b in tl.findChildren(QPushButton) if not b.isHidden()]
        assert "↑" not in visible and "Edit" in visible and "Delete" in visible
        assert not any(t.startswith("+ Add event to") for t in visible)
        # By act: today's view, with the dates on the cards.
        from PyQt6.QtWidgets import QLabel
        from src.ui.plot import timeline_by_date as tb
        lab = tl.findChild(QLabel, "timelineOrder")
        lab.linkActivated.emit("act")
        _flush(app, tl)
        assert tb.order() == "act"
        visible = [b.text() for b in tl.findChildren(QPushButton) if not b.isHidden()]
        assert "↑" in visible and any(t.startswith("+ Add event to") for t in visible)
        assert "📅 4 March 1962" in _texts(tl)
    finally:
        tl.close()


def test_events_with_no_date_are_listed_after(app, tmp_path):
    p = _project(tmp_path)
    pt.set_event(p, "e2", date="1974")
    pt.set_event(p, "e3", date="when the rain came")
    tl = _timeline(app, p)
    try:
        texts = _texts(tl)
        assert "━━ No date yet ━━" in texts
        assert any("is not read as a date yet" in t for t in texts)
    finally:
        tl.close()


def test_a_novels_plot_events_are_drawn_as_before(app, tmp_path):
    from PyQt6.QtWidgets import QPushButton
    p = _project(tmp_path, "novel")
    pt.set_event(p, "e1", date="1962-03-04")      # stored by a newer app: not shown
    tl = _timeline(app, p)
    try:
        texts = _texts(tl)
        assert not any(t.startswith("📅") or t.startswith("Order:") for t in texts)
        assert tl._timeline_extra is None
        assert sum(1 for b in tl.findChildren(QPushButton) if b.text().startswith("+ Add event")) == 3
    finally:
        tl.close()


# ── The main window: the tick hides and brings back ───────────────────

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


def _story_names(win):
    """Plot's, Characters' and World's tab names (the old Story group's
    screens; each a tab of its own since decision 37), on both lines."""
    tabs, bar = win.tab_widget, win.screen_lines.bar
    return ([tabs.tabText(i) for i in range(tabs.count())]
            + [bar.tabText(i) for i in range(bar.count())])


def test_the_tick_hides_and_brings_back_the_fiction_only_fields(app, main_window, tmp_path):
    win = main_window
    p = _project(tmp_path, "podcast")
    p.save_project(p.project_path)
    win.current_project = WriterProject.load_project(p.project_path)
    win._load_project_into_ui()
    app.processEvents()
    names = _story_names(win)
    assert any("Characters" in n for n in names) and not any("People" in n for n in names)
    pm = win.story_planning_widget.plot_manager
    assert pm._ai_tabs_widget.tabText(0) == "📍 Plot Events"
    cw = win.characters_widget
    cw.character_list.setCurrentRow(0)
    app.processEvents()
    page = cw.current_character_widget
    assert page.want_edit.text() == "The truth" and not _groups(page)["Backstory"].isHidden()
    row = win.prose_profile_widget.kind_row
    row.true_box.setChecked(True)                       # ☐ A true story → ticked
    app.processEvents()
    assert any("People" in n for n in _story_names(win))
    assert pm._ai_tabs_widget.tabText(0) == "📍 Timeline"
    page = cw.current_character_widget
    assert page.person_part is not None and _groups(page)["Backstory"].isHidden()
    assert cw.current_character_widget.character.want == "The truth"     # kept
    row.true_box.setChecked(False)                      # back
    app.processEvents()
    assert _story_names(win) == names
    assert pm._ai_tabs_widget.tabText(0) == "📍 Plot Events"
    page = cw.current_character_widget
    assert getattr(page, "person_part", None) is None
    assert not _groups(page)["Backstory"].isHidden()
    assert page.want_edit.text() == "The truth" and page.backstory_edit.toPlainText() == \
        "Grew up by the river."


# ── A Novel from before: opens, shows and saves unchanged (rule 11) ────

def test_a_novel_from_before_opens_shows_and_saves_unchanged(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui.characters_widget import CharactersWidget
    from src.ui.story_planning_widget import StoryPlanningWidget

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
        pk.set_current(p)
        w = CharactersWidget()
        w.set_project(p)
        w.load_data(p.characters)
        if w.character_list.count():
            w.character_list.setCurrentRow(0)
            assert getattr(w.current_character_widget, "person_part", None) is None
        sp = StoryPlanningWidget()
        sp.load_data(p.story_planning)
        assert sp.plot_manager.event_timeline._timeline_extra is None
        p.characters = w.get_data()
        p.story_planning = sp.get_data()
        w.close(), sp.close()
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert sorted(f.name for f in d.iterdir()) == before
        assert not pk.kind_path(p).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ── Claims (F.8): a one-word name from People ──────────────────────────

def test_a_one_word_name_from_people_counts_in_an_allegation(tmp_path):
    from src.utils import claim_flags
    p = _project(tmp_path)
    found = claim_flags.claims_in(p, "Shaw accused the clerk of shredding the minutes.", [])
    assert found and "allegation" in found[0].what
    novelish = _project(tmp_path, "podcast")              # not a true story: no People
    assert claim_flags.people(novelish) == []
    from src.utils import claim_checks
    assert claim_checks.find("Shaw accused the clerk of shredding the minutes.") == []
