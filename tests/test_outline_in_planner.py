"""D.17: the chapter outline lives in the Planner.

The sidebar's 📋 Chapter Outline tab went; its beats are Write ▸ Planner ▸
Events. Everything the tab did works from there (tick, edit the title and
the text in place, move, drag, remove, ✨ help into Chat, select, the
cards and as text), with the event's stage and place on the arc on
each card. The chat's outline and writer modes reach the same cards through
``outline_panel``. What is stored is unchanged. No model is run.
"""

import os
import pwd
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))                          # test_project_compat
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from PyQt6.QtWidgets import QMessageBox  # noqa: E402

OUTLINE = ("## [ ] Beat 1: Arrival\n\nMara counts the boats.\n\n"
           "## [x] Beat 2: Warning\n\nThe tide won't wait.\n")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


@pytest.fixture
def boxes(monkeypatch):
    """Every question box answered Yes and recorded; nothing else may show."""
    asked = []

    def question(parent, title, text, *a, **k):
        asked.append((title, text))
        return boxes.answer
    boxes = type("Boxes", (), {"answer": QMessageBox.StandardButton.Yes, "asked": asked})
    monkeypatch.setattr(QMessageBox, "question", staticmethod(question))
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: pytest.fail("a message box was shown")))
    return boxes


def _chapter(outline=OUTLINE, events=True):
    from src.models.project import Chapter, StoryEvent
    ch = Chapter(id="c1", number=1, title="The Pier", content="Mara walked the pier.")
    ch.planning.outline = outline
    if events:
        ch.planning.events = [
            StoryEvent(id="e1", text="Arrival", description="Mara counts.", stage="exposition",
                       arc_position=10),
            StoryEvent(id="e2", text="Warning", completed=True, stage="climax", arc_position=55)]
    return ch


def _editor(app, ch=None):
    from src.models.project import WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    ed = ChapterEditor(ch or _chapter(), project=WriterProject(name="t"))
    ed.resize(1440, 900)
    ed.show()
    ed._show_right_panel(ed.planner_widget)
    app.processEvents()
    return ed


def _rows(planner):
    return [(w.get_data()["id"], w.get_data()["text"], w.get_data()["completed"],
             w.get_data()["stage"]) for w in planner._event_widgets]


# ── One list: the Events tab shows the beats once ──────────────────────

def test_the_events_tab_shows_the_beats_once_as_cards(app):
    ed = _editor(app)
    pl = ed.planner_widget
    panel = pl.outline_panel
    assert pl.tab_widget.tabText(0) == "Events"
    assert panel.isVisibleTo(pl) and panel.isEnabled()
    assert panel.beats() == [(False, "Beat 1: Arrival"), (True, "Beat 2: Warning")]
    cards = panel.cards()
    assert [c.title_input.text() for c in cards] == ["Arrival", "Warning"]
    assert [c.stage_combo.currentData() for c in cards] == ["exposition", "climax"]
    assert [c.arc_slider.value() for c in cards] == [10, 55]
    # The old rows are kept (hidden) as the Planner's record of the events.
    assert not any(w.isVisibleTo(pl) for w in pl._event_widgets)
    assert _rows(pl) == [("e1", "Arrival", False, "exposition"), ("e2", "Warning", True, "climax")]
    # The panel's own header and + Add Beat give way to the Planner's.
    assert not panel.header_frame.isVisibleTo(pl)
    assert pl.add_event_btn.isVisibleTo(pl) and not panel.mode_btn.isVisibleTo(pl)   # LF.7: in More ▾
    from PyQt6.QtWidgets import QPushButton
    assert not [b for b in panel.findChildren(QPushButton) if b.text() == "+ Add Beat"]
    ed.close()


def test_an_event_the_outline_lacks_is_shown_as_a_beat_not_saved(app):
    from src.models.project import StoryEvent
    ch = _chapter()
    ch.planning.events.append(StoryEvent(id="e3", text="Dive", stage="climax"))
    ed = _editor(app, ch)
    beats = ed.planner_widget.outline_panel.beats()
    assert [t for _c, t in beats] == ["Beat 1: Arrival", "Beat 2: Warning", "Beat 3: Dive — climax"]
    assert ch.planning.outline == OUTLINE                              # nothing written
    ed.close()


def test_no_outline_shows_the_events_as_beats(app):
    ed = _editor(app, _chapter(outline=""))
    assert [t for _c, t in ed.planner_widget.outline_panel.beats()] == [
        "Beat 1: Arrival — exposition", "Beat 2: Warning — climax"]
    ed.close()


# ── Every row of the table works from the Planner ──────────────────────

def test_tick_reaches_the_events(app):
    ed = _editor(app)
    pl = ed.planner_widget
    pl.outline_panel.cards()[0].checkbox.setChecked(True)
    assert pl.outline_panel.beats()[0] == (True, "Beat 1: Arrival")
    assert _rows(pl)[0] == ("e1", "Arrival", True, "exposition")
    assert ed.chapter.planning.events[0].completed is True
    ed.save_to_model()
    assert ed.chapter.planning.events[0].completed is True            # the save keeps it
    ed.close()


def test_editing_a_title_in_place_keeps_its_event(app):
    ed = _editor(app)
    pl = ed.planner_widget
    card = pl.outline_panel.cards()[1]
    card.title_input.setReadOnly(False)
    card.title_input.setText("The warning")
    pl.outline_panel._autosave_timer.stop()
    pl.outline_panel._emit_outline_changed()
    assert pl.outline_panel.beats()[1] == (True, "Beat 2: The warning")
    assert _rows(pl)[1] == ("e2", "The warning", True, "climax")      # same event, same stage
    ed.save_to_model()
    ev = ed.chapter.planning.events[1]
    assert (ev.id, ev.text, ev.stage, ev.arc_position) == ("e2", "The warning", "climax", 55)
    ed.close()


def test_editing_a_beats_text_in_place(app):
    ed = _editor(app)
    pl = ed.planner_widget
    card = pl.outline_panel.cards()[0]
    card.body.setReadOnly(False)
    card.body.setPlainText("Mara counts nine boats.")
    assert "Mara counts nine boats." in pl.outline_panel.get_outline_text()
    assert pl._event_widgets[0].get_data()["description"] == "Mara counts nine boats."
    ed.close()


def test_stage_and_place_on_the_arc_from_the_card(app):
    ed = _editor(app)
    pl = ed.planner_widget
    card = pl.outline_panel.cards()[0]
    card.stage_combo.setCurrentIndex(2)                                # climax
    assert pl._event_widgets[0].get_data()["stage"] == "climax"
    assert card.arc_slider.value() == pl._event_widgets[0].arc_slider.value()
    card.arc_slider.setValue(42)
    assert pl._event_widgets[0].get_data()["arc_position"] == 42
    assert ed.chapter.planning.events[0].arc_position == 42
    ed.close()


def test_move_with_the_arrows_and_by_dragging(app):
    from PyQt6.QtCore import QMimeData, QPointF, Qt
    from PyQt6.QtGui import QDropEvent
    from src.ui.outline_panel import BEAT_MIME
    ed = _editor(app)
    pl = ed.planner_widget
    panel = pl.outline_panel
    panel.cards()[1].up_btn.click()
    assert [t for _c, t in panel.beats()] == ["Beat 1: Warning", "Beat 2: Arrival"]
    assert [r[0] for r in _rows(pl)] == ["e2", "e1"]
    # A card dropped on another moves it (after the drag ends).
    mime = QMimeData()
    mime.setData(BEAT_MIME, b"1")
    target = panel.cards()[0]
    drop = QDropEvent(QPointF(5, 5), Qt.DropAction.MoveAction, mime,
                      Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    target.dropEvent(drop)
    app.processEvents()
    assert [t for _c, t in panel.beats()] == ["Beat 1: Arrival", "Beat 2: Warning"]
    assert [r[0] for r in _rows(pl)] == ["e1", "e2"]
    ed.close()


def test_remove_asks_first(app, boxes):
    ed = _editor(app)
    pl = ed.planner_widget
    panel = pl.outline_panel
    boxes.answer = QMessageBox.StandardButton.Cancel
    panel.cards()[0].delete_btn.click()
    assert boxes.asked[-1][0] == "Delete event?" and "Arrival" in boxes.asked[-1][1]
    assert len(panel.beats()) == 2 and len(pl._event_widgets) == 2   # kept
    boxes.answer = QMessageBox.StandardButton.Yes
    panel.cards()[0].delete_btn.click()
    assert [t for _c, t in panel.beats()] == ["Beat 1: Warning"]
    assert [r[0] for r in _rows(pl)] == ["e2"]
    panel.cards()[0].delete_btn.click()                                # the last one too
    assert panel.beats() == [] and pl._event_widgets == []
    ed.close()


def test_add_a_beat_with_the_planners_add(app):
    ed = _editor(app)
    pl = ed.planner_widget
    panel = pl.outline_panel
    pl.add_event_btn.click()
    assert len(panel.beats()) == 3 and len(pl._event_widgets) == 2    # no title yet
    card = panel.cards()[2]
    assert panel.selected_beat_index() == 2 and not card.title_input.isReadOnly()
    card.title_input.setText("Dive")
    panel._autosave_timer.stop()
    panel._emit_outline_changed()
    assert [r[1] for r in _rows(pl)] == ["Arrival", "Warning", "Dive"]
    ed.close()


def test_select_and_the_arc_drawing_selects_a_card(app):
    ed = _editor(app)
    pl = ed.planner_widget
    panel = pl.outline_panel
    panel.cards()[1].selected.emit(1)
    assert panel.selected_beat_index() == 1 and panel.cards()[1].is_selected()
    pl._on_arc_event_clicked("e1")
    assert panel.selected_beat_index() == 0
    ed.close()


def test_the_events_as_cards_and_as_text(app):
    ed = _editor(app)
    panel = ed.planner_widget.outline_panel
    assert panel.mode_btn.text() == "Edit as text"
    panel.mode_btn.click()
    assert panel.mode_btn.text() == "Back to the list" and panel._stack.currentIndex() == 1
    panel.editor.setPlainText(OUTLINE + "\n## [ ] Beat 3: Dive\n")
    panel.mode_btn.click()
    assert panel._stack.currentIndex() == 0
    assert [t for _c, t in panel.beats()][-1] == "Beat 3: Dive"
    assert [r[1] for r in _rows(ed.planner_widget)] == ["Arrival", "Warning", "Dive"]
    ed.close()


def test_what_the_planner_adds_itself_becomes_a_card(app):
    ed = _editor(app)
    pl = ed.planner_widget
    pl.add_event_from_external("Dive", description="Into the sea.", stage="climax")
    assert [t for _c, t in pl.outline_panel.beats()][-1] == "Beat 3: Dive"
    assert "Into the sea." in pl.outline_panel.get_outline_text()
    assert pl.outline_panel.cards()[2].stage_combo.currentData() == "climax"
    # Put in order puts the cards in the arc's order; each beat keeps its text.
    pl._event_widgets[0].arc_slider.setValue(95)
    pl._reorder_events_by_arc()
    assert [t for _c, t in pl.outline_panel.beats()] == [
        "Beat 1: Warning", "Beat 2: Dive", "Beat 3: Arrival"]
    assert "Mara counts the boats." in pl.outline_panel.get_outline_text()
    ed.close()


def test_the_companion_marking_a_beat_done_ticks_its_card(app):
    ed = _editor(app)
    ed.companion.mark_beat_done("e1")
    assert ed.planner_widget.outline_panel.beats()[0] == (True, "Beat 1: Arrival")
    ed.close()


def test_the_planners_conversation_is_called_ask_about_this_plan(app):
    from src.ui.chapter_planner_widget import ChapterPlannerWidget
    pl = ChapterPlannerWidget()
    assert pl.ai_toggle_btn.text() == "▸  Ask about this plan"
    assert not pl.clear_chat_btn.isVisibleTo(pl)                       # folded with it
    pl.ai_toggle_btn.click()
    assert pl.ai_toggle_btn.text() == "▾  Ask about this plan"
    assert pl.clear_chat_btn.isVisibleTo(pl) and pl._ai_expanded
    pl._toggle_ai_panel()
    assert not pl.chat_input.isVisibleTo(pl) and not pl._ai_expanded
    pl.deleteLater()


# ── The main window: the chat and the old ways in ──────────────────────

def _real_home() -> Path:
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


@pytest.fixture
def window(app, monkeypatch, tmp_path):
    if Path.home() == _real_home():
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    import src.utils.proofing as pf
    monkeypatch.setattr(pf.LanguageToolEngine, "ensure_started", lambda self: False)
    from PyQt6.QtWidgets import QToolTip
    from src.models.project import Manuscript, WriterProject
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    style, tips = app.styleSheet(), QToolTip.palette()
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    p = WriterProject(name="Pier", manuscript=Manuscript(title="Pier"))
    from src.models.project import Chapter
    p.manuscript.chapters = [_chapter(), Chapter(id="c2", number=2, title="Two", content="Two.")]
    p.save_project(str(tmp_path / "Pier.writerproj"))
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    win.current_project = WriterProject.load_project(str(tmp_path / "Pier.writerproj"))
    win._load_project_into_ui()
    win.manuscript_editor.open_chapter("c1")
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    try:
        win._video_studio_autosave_timer.stop()
    except Exception:
        pass
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(style)
    QToolTip.setPalette(tips)


def test_the_sidebar_has_no_outline_tab_and_outline_panel_is_the_planners(app, window):
    # D.18: the separate sidebar went; Chat is the side panel's fourth tab.
    ce = window.manuscript_editor.current_chapter_editor
    tabs = ce.right_panel
    assert [tabs.tabText(i) for i in range(tabs.count())] == [
        "Preview", "Planner", "Feedback", "Chat"]
    ce = window.manuscript_editor.current_chapter_editor
    cards = ce.planner_widget.outline_panel
    assert window.chat_widget.outline_panel is window.outline_panel
    assert window.outline_panel.target() is cards
    assert window.outline_panel.current_chapter_id() == "c1"
    assert window.outline_panel.beats() == cards.beats()


def test_a_beat_ticked_by_the_engine_shows_ticked_in_the_planner(app, window):
    ce = window.manuscript_editor.current_chapter_editor
    panel = window.chat_widget.outline_panel
    panel.set_outline_text(OUTLINE.replace("## [ ] Beat 1", "## [x] Beat 1"))   # the engine's write
    assert ce.planner_widget.outline_panel.beats()[0] == (True, "Beat 1: Arrival")
    assert ce.planner_widget._event_widgets[0].checkbox.isChecked()
    chapter = window.current_project.manuscript.chapters[0]
    assert chapter.planning.outline.startswith("## [x] Beat 1: Arrival")
    assert chapter.planning.events[0].completed is True
    # And the engine's audit reads the Planner's beats.
    audit = window._compute_beat_audit_deterministic(chapter, "outline", panel=panel)
    assert [a["status"] for a in audit] == ["outlined", "outlined"]


def test_help_on_a_beat_focuses_the_chat_on_it_and_its_answer_lands_there(app, window):
    ce = window.manuscript_editor.current_chapter_editor
    cards = ce.planner_widget.outline_panel
    cards.cards()[1].ai_btn.click()
    assert window.outline_panel.selected_beat_index() == 1
    assert window._focused_beat_ai["c1"]["beat_index"] == 1
    assert ce.right_panel.currentWidget() is ce.chat_page            # D.18: the panel at Chat
    assert window.chat_widget.isVisible()
    # The model's (a fake's) beat lands in that card.
    assert window._handle_focused_beat_response(
        "c1", {"phase": "beat", "beat": {"title": "Warning", "what_happens": ["Tobin shouts."]}})
    assert "Tobin shouts." in "\n".join(cards.all_beats()[1].body_lines)
    assert ce.planner_widget._event_widgets[1].get_data()["stage"] == "climax"   # kept


def test_every_old_way_to_the_outline_opens_planner_events(app, window):
    from src.ui import planner_outline, screen_groups
    ce = window.manuscript_editor.current_chapter_editor
    screen_groups.show(window, window.story_planning_widget)
    ce.planner_widget.tab_widget.setCurrentIndex(2)
    ce._show_right_panel(ce.feedback_widget)
    assert planner_outline.show_events(window)
    assert screen_groups.current_screen(window) is window.manuscript_editor
    assert ce.right_panel.currentWidget() is ce.planner_widget
    assert ce.planner_widget.tab_widget.currentIndex() == 0
    # The chat applying its drafted beats (where it switched to the outline tab).
    ce._show_right_panel(ce.feedback_widget)
    window._outline_session("c1")["staging"] = [
        {"beat_number": 1, "title": "Arrival", "stage": "exposition",
         "json": {"what_happens": ["Mara counts the boats."]}}]
    window._outline_apply_to_panel("c1", "apply_replace")
    assert ce.right_panel.currentWidget() is ce.planner_widget
    assert [t for _c, t in ce.planner_widget.outline_panel.beats()] == [
        "Beat 1: Arrival — exposition"]
    # No chapter open: a line in the status bar, nothing raised.
    window.manuscript_editor.current_chapter_editor = None
    try:
        assert planner_outline.show_events(window) is False
        assert "Open a chapter to see its outline" in window.statusBar().currentMessage()
    finally:
        window.manuscript_editor.current_chapter_editor = ce


def test_a_pending_edit_is_written_when_the_chapter_changes(app, window, tmp_path):
    ce = window.manuscript_editor.current_chapter_editor
    cards = ce.planner_widget.outline_panel
    card = cards.cards()[0]
    card.title_input.setReadOnly(False)
    card.title_input.setText("Arrival at dawn")
    assert cards._autosave_timer.isActive()                           # still waiting
    window.manuscript_editor.open_chapter("c2")
    app.processEvents()
    ch1 = window.current_project.manuscript.chapters[0]
    assert "Beat 1: Arrival at dawn" in ch1.planning.outline
    assert ch1.planning.events[0].id == "e1" and ch1.planning.events[0].text == "Arrival at dawn"
    assert window.outline_panel.current_chapter_id() == "c2"


# ── Nothing changes for a project from before ──────────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 29, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file() and "backup_" not in f.name}


def _open_in_planner_and_save(app, path, kind_module=None):
    from src.models.project import WriterProject
    q = WriterProject.load_project(str(path))
    if kind_module is not None:
        kind_module.set_current(q)
    for ch in q.manuscript.chapters:
        ed = _editor(app, ch)
        ed.planner_widget.outline_panel.cards()                       # drawn
        ed.save_to_model()
        ed.close()
        ed.deleteLater()
    app.processEvents()
    q.save_project(str(path))
    if kind_module is not None:
        kind_module.set_current(None)


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch, tmp_path):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.models.project import StoryEvent, WriterProject
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        # A plan whose outline and events differ (an event added in the
        # Planner before D.17): shown, never written by opening.
        q = WriterProject.load_project(str(path))
        ch = q.manuscript.chapters[0]
        ch.planning.outline = OUTLINE
        ch.planning.events = [StoryEvent(id="e1", text="Arrival", stage="exposition"),
                              StoryEvent(id="e9", text="Only in the Planner")]
        q.save_project(str(path))
        _open_in_planner_and_save(app, path)
        first = _files(Path(path).parent)
        _open_in_planner_and_save(app, path)
        assert _files(Path(path).parent) == first
        again = WriterProject.load_project(str(path)).manuscript.chapters[0]
        assert again.planning.outline == OUTLINE
        assert [e.id for e in again.planning.events] == ["e1", "e9"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _kinds():
    from src.models import project_kind as pk
    return list(pk.ORDER)


@pytest.mark.parametrize("kind", _kinds())
def test_a_project_of_each_kind_opens_and_saves_unchanged(app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.models import project_kind as pk
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path
    _open_in_planner_and_save(app, path, pk)
    before = _files(folder)
    _open_in_planner_and_save(app, path, pk)
    assert _files(folder) == before


def test_an_edited_plan_saves_the_same_fields(app):
    ed = _editor(app)
    pl = ed.planner_widget
    pl.outline_panel.cards()[0].checkbox.setChecked(True)
    ed.save_to_model()
    planning = ed.chapter.planning
    assert set(type(planning).model_fields) >= {"outline", "events"}
    dumped = planning.model_dump()
    assert set(dumped["events"][0]) == {"id", "text", "description", "completed", "stage",
                                        "arc_position", "order"}
    ed.close()


# ── The harness ────────────────────────────────────────────────────────

def test_the_harness_reports_outline_retired():
    import screen_harness as h
    import harness_kind_sweep as ks
    assert h.SCREENS["outline"][0] == "retired" and "D.17" in h.RETIRED["outline"]
    assert "outline" not in ks.PAGES and "outline" not in ks.MORE_COUNTED
    assert h.SCREENS["planner_beats"][0] == "panel" and "planner_beats" in h.SWEEP_SCREENS


# ── 5 Dec: a beat the chat adds keeps its stage and slider ─────────────

def test_a_beat_the_chat_adds_has_its_stage_and_slider(app):
    """The chat wrote "Beat 4: The storm — climax" as a beat's text; the
    card showed "… — climax — rising", matched no event, and had no stage
    box or slider. The text is now the title, the stage taken from it."""
    from src.ai import chat_reach as cr
    from src.ui import chat_reach_ui as cru, planner_outline
    ed = _editor(app)
    try:
        ch = cr.update_chapter_plan(ed.chapter, {"add_events": [
            {"text": "The ledger"}, {"text": "Beat 4: The storm — climax"},
            {"text": "Beat 5: The quiet", "stage": "falling"}]})
        assert ch.changed == "plan"
        pl = ed.planner_widget
        storm = next(e for e in ed.chapter.planning.events if e.text == "The storm")
        assert storm.stage == "climax"
        quiet = next(e for e in ed.chapter.planning.events if e.text == "The quiet")
        assert quiet.stage == "falling"                   # a stage given outright wins
        pl.set_planning_data(cru.planner_dict(ed.chapter))
        planner_outline.load(ed)
        app.processEvents()
        cards = pl.outline_panel.cards()
        assert len(cards) == 5
        assert all(getattr(c, "arc_slider", None) is not None for c in cards)
        assert cards[3].stage_combo.currentData() == "climax"
    finally:
        ed.close()


def test_a_beat_saved_with_its_number_and_stage_in_the_text_still_has_its_slider(app):
    from src.models.project import StoryEvent
    from src.ui.planner_outline import bare_title
    assert bare_title("Beat 4: Beat 4: The storm — climax — rising") == "The storm"
    assert bare_title("Beat poetry — a reading") == "Beat poetry — a reading"
    ch = _chapter()
    ch.planning.events.append(StoryEvent(id="e3", text="Beat 3: The storm — climax",
                                         stage="climax", arc_position=80))
    ed = _editor(app, ch)
    try:
        cards = ed.planner_widget.outline_panel.cards()
        assert len(cards) == 3
        assert cards[2].arc_slider.value() == 80
    finally:
        ed.close()


# ── LF.4: what the list says while there is nothing in it ──────────────

LONGER = "Mara walked the pier and counted the boats twice before the tide turned. " * 4


@pytest.fixture
def empty_editor(app, monkeypatch):
    """A chapter's editor with no events; ``make(text, model, project)``."""
    from src.models import project_kind as pk
    from src.models.project import Chapter, WriterProject
    from src.ui import planner_empty
    from src.ui.manuscript_editor import ChapterEditor
    made, before = [], pk.current()

    def make(text=LONGER, model=False, kind=None):
        monkeypatch.setattr(planner_empty, "model_set", lambda _planner: model)
        project = WriterProject(name="t")
        if kind:
            pk.set_kind(project, kind)
            pk.set_current(project)
        ed = ChapterEditor(Chapter(id="c1", number=1, title="The Pier", content=text), project=project)
        made.append(ed)
        ed.resize(1024, 600)
        ed.show()
        ed._show_right_panel(ed.planner_widget)
        app.processEvents()
        return ed
    yield make
    pk.set_current(before)
    for ed in made:
        ed.close()
        ed.deleteLater()


def _said(planner):
    """The words, and the second line ("" when not shown)."""
    import re
    from src.ui import planner_empty
    empty = planner_empty.shown(planner)
    other = empty.other.text() if empty.other.isVisibleTo(planner) else ""
    return empty.what.text(), re.sub("<[^>]+>", "", other)


def test_the_empty_list_says_what_to_do_and_the_button_under_it_adds_an_event(app, empty_editor):
    from src.ui import kind_words, planner_empty
    from PyQt6.QtWidgets import QPushButton
    ed = empty_editor(model=True)
    pl = ed.planner_widget
    panel = pl.outline_panel
    assert pl.events_line.text() == "What happens in this chapter, in order."
    what, other = _said(pl)
    assert what == "No events yet. Add one, and tick it off when you have written it."
    assert other == "Or press Outline from the text: it makes the list from what you have written."
    for words in (what, other, panel.editor.placeholderText(), panel._PLACEHOLDER_NO_CHAPTER):
        assert "Chat" not in words and "Writer mode" not in words and "Output" not in words
    assert [b.text() for b in kind_words.kids(pl, QPushButton)          # there once (LF.7)
            if b.isVisible() and planner_empty.ADD in b.text()] == [planner_empty.ADD]
    pl.add_event_btn.click()
    app.processEvents()
    assert len(panel.beats()) == 1 and planner_empty.shown(pl) is None
    card = panel.cards()[0]
    assert panel.selected_beat_index() == 0 and not card.title_input.isReadOnly()
    card.title_input.setText("Arrival")
    panel._autosave_timer.stop()
    panel._emit_outline_changed()
    assert [r[1] for r in _rows(pl)] == ["Arrival"]
    assert pl.add_event_btn.isVisible()


def test_the_words_come_back_when_the_last_event_goes(app, empty_editor, boxes):
    from src.ui import planner_empty
    pl = empty_editor().planner_widget
    pl.add_event_btn.click()
    pl.outline_panel.cards()[0].delete_btn.click()
    assert planner_empty.shown(pl) is not None and pl.add_event_btn.isVisible()
    pl.outline_panel.mode_btn.click()                       # as text
    assert planner_empty.shown(pl) is None and pl.add_event_btn.isVisible()


def test_the_second_line_presses_outline_from_the_text(app, empty_editor, monkeypatch):
    from src.ui import planner_empty
    pl = empty_editor(model=True).planner_widget
    asked = []
    monkeypatch.setattr(pl, "_run_ai_job", lambda job, callback: asked.append(callback))
    empty = planner_empty.shown(pl)
    assert "<a href" in empty.other.text()
    empty.other.linkActivated.emit("press")
    assert len(asked) == 1
    asked[0]("1. [rising] Arrival\n  Mara counts the boats.")
    assert [r[1] for r in _rows(pl)] == ["Arrival"]


def test_with_no_model_the_text_can_still_be_outlined_and_a_suggestion_says_it_needs_one(
        app, empty_editor):
    from src.ui import planner_empty
    pl = empty_editor(model=False).planner_widget
    assert _said(pl)[1].startswith("Or press Outline from the text")    # LF.7: the text's own parts
    assert "<a href" in planner_empty.shown(pl).other.text()
    pl = empty_editor(text="Mara walked the pier.", model=False).planner_widget
    assert _said(pl)[1] == ("“Suggest an outline” proposes events. It needs a model: "
                            "choose one in Settings.")
    assert "<a href" not in planner_empty.shown(pl).other.text()


def test_the_outlining_button_and_the_line_change_once_there_are_enough_words(app, empty_editor, monkeypatch):
    from src.ui import chapter_planner_widget as cpw, planner_empty
    ed = empty_editor(text="Mara walked the pier.", model=True)
    pl = ed.planner_widget
    assert _said(pl)[1].startswith("Or press Suggest an outline")
    told = []
    monkeypatch.setattr(cpw.notify, "empty", lambda *a, **k: told.append(a[1]))
    monkeypatch.setattr(pl, "_run_ai_job", lambda *a: None)
    ed.editor.setPlainText("word " * (planner_empty.ENOUGH - 1))
    assert not planner_empty.has_words(pl)
    pl.outline_from_text_btn.click()
    assert told == ["Not enough text"]                      # what it says itself
    ed.editor.setPlainText("word " * planner_empty.ENOUGH)
    watch = pl._empty_watch
    assert watch.timer.isActive()
    watch.timer.stop()
    watch.timer.timeout.emit()
    assert _said(pl)[1].startswith("Or press Outline from the text")
    assert pl.outline_from_text_btn.isVisible() and not pl.generate_events_btn.isVisible()
    pl.outline_from_text_btn.click()
    assert told == ["Not enough text"]


def test_the_line_is_looked_at_again_when_the_window_is_come_back_to(app, empty_editor, monkeypatch):
    from PyQt6.QtCore import QCoreApplication, QEvent
    from src.ui import planner_empty
    pl = empty_editor(text="", model=False).planner_widget
    monkeypatch.setattr(planner_empty, "model_set", lambda _planner: True)     # chosen in Settings
    QCoreApplication.sendEvent(planner_empty.shown(pl), QEvent(QEvent.Type.WindowActivate))
    assert _said(pl)[1].startswith("Or press Suggest an outline")


def test_a_podcasts_empty_list_says_episode(app, empty_editor):
    pl = empty_editor(kind="podcast").planner_widget
    assert pl.events_line.text() == "What happens in this episode, in order."
    assert "episode" in pl.outline_panel.editor.placeholderText()


def test_a_model_is_looked_for_the_way_the_planner_asks(monkeypatch):
    from types import SimpleNamespace as NS
    from src.ai import adapter, task_model
    from src.config import ai_config
    from src.ui import planner_empty

    class Host:
        _llm_client = None

        def ask(self, prompt, name):
            raise AssertionError("no model is asked")
    host, settings = Host(), {}
    planner = NS(_ai_handler=host.ask)
    monkeypatch.setattr(adapter, "ai_off", lambda: False)
    monkeypatch.setattr(task_model, "is_set", lambda task: False)
    monkeypatch.setattr(ai_config, "get_ai_config", lambda: NS(get_settings=lambda: settings))
    assert planner_empty.model_set(planner) is False
    settings.update(local_model_id="made/up")               # named, but local models are off
    assert planner_empty.model_set(planner) is False
    settings.update(enable_local_models=True)
    assert planner_empty.model_set(planner) is True
    settings.clear()
    host._llm_client = object()                             # an online model's key
    assert planner_empty.model_set(planner) is True
    host._llm_client = None
    monkeypatch.setattr(task_model, "is_set", lambda task: task == "plot")
    assert planner_empty.model_set(planner) is True
    monkeypatch.setattr(adapter, "ai_off", lambda: True)
    assert planner_empty.model_set(planner) is False


@pytest.mark.parametrize("name", ["LIGHT", "NOCTURNE"])
def test_the_empty_lists_words_can_be_read_in_both_themes(name):
    from src.ui import planner_empty, theme
    table = getattr(theme, name)
    for tone in (planner_empty.WORDS, planner_empty.SECOND, planner_empty.LINK):
        assert theme.contrast(table[tone], table["paper"]) >= 4.5, tone
    assert theme.contrast("#ffffff", table[planner_empty.FILL]) >= 4.5         # the button's own words
