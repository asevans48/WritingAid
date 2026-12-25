"""LF.7: the Planner made plain. The Events tab's order, its one coloured
button, the one outlining button, More ▾, the two sections, and an answer
that is seen; with no model every button still does something a writer can
see. The host's own answer for "no model" is used, with nothing chosen; no
model is run. What is stored is what it was."""

import json
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

SCENES = ("Mara walked the length of the pier at Greywater and counted the boats twice.\n"
          "***\n"
          "Tobin told her that the tide would not wait and the Gull had gone before dawn.\n"
          "***\n"
          "She opened the letter by the lamp, and it was not from Voss after all.")


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance()


@pytest.fixture
def boxes(monkeypatch):
    """Every question answered, and recorded; no other box may show."""
    from PyQt6.QtWidgets import QMessageBox
    box = type("Boxes", (), {"yes": True, "asked": []})
    box.asked = []

    def question(_parent, title, text, *_a, **_k):
        box.asked.append(title)
        return QMessageBox.StandardButton.Yes if box.yes else QMessageBox.StandardButton.No
    monkeypatch.setattr(QMessageBox, "question", staticmethod(question))
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: pytest.fail(f"a message box was shown: {a[1:]}")))
    return box


@pytest.fixture
def editor(app, monkeypatch):
    """``make(text, events, reply)``: a chapter's editor with its Planner open.
    ``reply`` None: the app's own handler with no model chosen anywhere."""
    from types import SimpleNamespace as NS
    from src.ai import task_model
    from src.config import ai_config
    from src.models.project import Chapter, WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    from src.utils import proofing
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)
    monkeypatch.setattr(task_model, "chosen", lambda *a, **k: None)
    monkeypatch.setattr(task_model, "is_set", lambda *a, **k: False)
    monkeypatch.setattr(ai_config, "get_ai_config", lambda: NS(get_settings=lambda: {}))
    made = []

    def make(text=SCENES, events=(), reply=None):
        chapter = Chapter(id="c1", number=1, title="The Pier", content=text)
        chapter.planning.outline = "".join(
            f"## [ ] Beat {i}: {name}\n\n" for i, (name, _at) in enumerate(events, 1))
        from src.models.project import StoryEvent
        chapter.planning.events = [StoryEvent(id=f"e{i}", text=name, stage="rising", arc_position=at)
                                   for i, (name, at) in enumerate(events)]
        ed = ChapterEditor(chapter, project=WriterProject(name="t"))
        made.append(ed)
        ed.asked = []
        if reply is None:
            ed._llm_client = None
            ed.planner_widget.set_ai_handler(ed._handle_planner_ai_request)
        else:
            ed.planner_widget.set_ai_handler(lambda prompt, _m: ed.asked.append(prompt) or reply)
        ed.resize(1024, 900)
        ed.show()
        ed._show_right_panel(ed.planner_widget)
        app.processEvents()
        return ed
    yield make
    for ed in made:
        ed.close()
        ed.deleteLater()
    app.processEvents()


def _answered(planner, press):
    """``press()``, and Qt's turns until its answer has been put on screen."""
    from PyQt6.QtCore import QEventLoop, Qt, QTimer
    loop, late = QEventLoop(), QTimer()
    planner._ai_response_ready.connect(loop.quit, Qt.ConnectionType.QueuedConnection)
    late.setSingleShot(True)
    late.timeout.connect(loop.quit)
    late.start(20000)
    press()
    loop.exec()
    assert late.isActive(), "no answer came"
    late.stop()


def _titles(planner):
    return [w.text_edit.text() for w in planner._event_widgets]


def _said(planner):
    return planner.chat_history.toPlainText()


def _more(planner):
    menu = planner.plan_more_btn.menu()
    menu.aboutToShow.emit()
    return {a.text(): a for a in menu.actions() if not a.isSeparator()}


THREE = (("Arrival", 10), ("Warning", 90), ("Dive", 55))


# ── The two faults: these four fail on the code before LF.7 ────────────

def test_comparing_shows_its_answer_and_stays_on_the_tab(app, editor, boxes):
    pl = editor(events=THREE, reply="Arrival is there; the dive is missing.").planner_widget
    assert not pl.ai_content.isVisible()
    _answered(pl, pl.check_plan_btn.click)
    assert pl.tab_widget.currentIndex() == 0                # it went to Subplots
    assert pl.ai_content.isVisible() and pl.chat_history.isVisible()
    assert "the dive is missing" in _said(pl)


def test_the_outlining_buttons_answer_is_seen(app, editor, boxes):
    pl = editor(reply="1. [rising] Arrival\n  Mara counts the boats.").planner_widget
    _answered(pl, pl.outline_from_text_btn.click)
    assert _titles(pl) == ["Arrival"] and pl.chat_history.isVisible()
    assert "Outline built from" in _said(pl)


def test_with_no_model_the_text_is_outlined_by_its_scenes(app, editor, boxes):
    pl = editor().planner_widget
    _answered(pl, pl.outline_from_text_btn.click)
    assert [t.split()[0] for t in _titles(pl)] == ["Mara", "Tobin", "She"]
    assert "No model answered" in _said(pl) and "No local model configured" not in _said(pl)


def test_the_chapter_can_shut_right_after_edit_as_text_is_pressed(app):
    from PyQt6 import sip
    from src.ui.outline_panel import OutlinePanel
    for presses in (1, 2):
        panel = OutlinePanel()
        panel.load_chapter("c1", "The Pier", "## [ ] Beat 1: Arrival\n")
        for _ in range(presses):
            panel.mode_btn.click()
        sip.delete(panel)
        app.processEvents()                                 # an error inside Qt, before


# ── The tab, top to bottom ─────────────────────────────────────────────

def _y(planner, part):
    from PyQt6.QtCore import QPoint
    return part.mapTo(planner, QPoint(0, 0)).y()


def test_the_events_tab_top_to_bottom(app, editor):
    from PyQt6.QtWidgets import QGroupBox, QLabel
    from src.ui.kind_words import kids
    pl = editor(events=THREE).planner_widget
    row = (pl.add_event_btn, pl.outline_from_text_btn, pl.plan_more_btn)
    parts = [pl.events_line, pl.outline_panel, row[0], pl.arc_section, pl.ai_panel]
    assert all(p.isVisible() for p in (*parts, *row))
    assert [_y(pl, p) for p in parts] == sorted(_y(pl, p) for p in parts)
    assert row[0].x() < row[1].x() < row[2].x()
    tabs = pl.tab_widget
    assert [tabs.tabText(i) for i in range(tabs.count())] == ["Events", "About", "To do", "Notes", "Subplots"]
    said = [w.text() for w in kids(pl, QLabel)] + [g.title() for g in kids(pl, QGroupBox)]
    assert not {"Chapter Planning", "Chapter Arc", "Story Events (in order)", "Chapter events:"} & set(said)


def test_the_arc_is_open_while_there_are_events_and_as_the_writer_left_it(app, editor, boxes):
    pl = editor().planner_widget
    assert not pl.arc_section.is_open() and not pl.arc_widget.isVisible()
    pl.update_events([{"text": "Arrival"}])
    assert pl.arc_section.is_open() and pl.arc_widget.isVisible()
    pl.arc_section.header.click()                           # shut by the writer
    pl.add_event_from_external("Warning")
    assert not pl.arc_section.is_open()
    pl._erase_outline()
    pl.update_events([{"text": "Dive"}])
    assert pl.arc_section.is_open()


# ── One outlining button ───────────────────────────────────────────────

def test_which_outlining_button_is_there_and_what_it_calls(app, editor, monkeypatch):
    from src.ui import planner_empty, ui_kit
    calls = []
    for text, words, name in ((SCENES, "Outline from the text", "_populate_outline_from_text"),
                              ("", "Suggest an outline", "_generate_events")):
        pl = editor(text=text).planner_widget
        monkeypatch.setattr(planner_empty, "model_set", lambda _planner: True)
        monkeypatch.setattr(pl, name, lambda n=name: calls.append(n))
        there = [b for b in (pl.outline_from_text_btn, pl.generate_events_btn) if b.isVisible()]
        assert [ui_kit.full_text(b) for b in there] == [words]
        there[0].click()
    assert calls == ["_populate_outline_from_text", "_generate_events"]


def test_replacing_a_list_asks_first(app, editor, boxes):
    boxes.yes = False
    for text, name in ((SCENES, "outline_from_text_btn"), ("", "generate_events_btn")):
        ed = editor(text=text, events=THREE, reply="1. [rising] New")
        pl = ed.planner_widget
        if not text:                                        # a model is there to ask
            ed.planner_widget._ai_handler = type("H", (), {"_llm_client": object(),
                                                           "ask": lambda self, p, m: ""})().ask
        getattr(pl, name).click()
        assert _titles(pl) == ["Arrival", "Warning", "Dive"] and ed.asked == []
    assert boxes.asked == ["Replace the outline?"] * 2


def test_a_suggestion_with_no_model_says_so_and_touches_nothing(app, editor, boxes):
    pl = editor(text="", events=THREE).planner_widget
    pl.generate_events_btn.click()
    assert pl.chat_history.isVisible() and boxes.asked == []
    assert _said(pl).strip() == "“Suggest an outline” needs a model: choose one in Settings."
    assert _titles(pl) == ["Arrival", "Warning", "Dive"]


@pytest.mark.parametrize("ask", ["compare", "question"])
def test_the_other_two_say_they_need_a_model(app, editor, boxes, ask):
    pl = editor(events=THREE).planner_widget
    pl.chat_input.setPlainText("Is the middle slow?")
    _answered(pl, pl.check_plan_btn.click if ask == "compare" else pl.send_btn.click)
    assert "This needs a model: choose one in Settings." in _said(pl)
    assert "No local model configured" not in _said(pl) and pl.chat_history.isVisible()


def test_the_apps_words_for_no_model_are_known_and_a_real_reply_is_kept(editor):
    from src.ui import planner_plain
    host = editor()
    assert planner_plain.answer(host._handle_planner_ai_request("Find the events.", "Auto")) == ""
    assert planner_plain.answer("1. [rising] A model town", whole=True) == "1. [rising] A model town"
    failed = "Local model error: it stopped"
    assert planner_plain.answer(failed) == failed and planner_plain.answer(failed, whole=True) == ""


# ── More ▾ ─────────────────────────────────────────────────────────────

def test_each_entry_of_more_calls_what_its_button_called(app, editor, monkeypatch):
    pl = editor(events=THREE).planner_widget
    assert list(_more(pl)) == ["Put in order", "Edit as text", "Compare with the chapter", "Clear all events…"]
    calls = []
    for words, owner, name in (("Put in order", pl, "_reorder_events_by_arc"),
                               ("Compare with the chapter", pl, "_check_plan_consistency"),
                               ("Clear all events…", pl, "_on_clear_events_clicked")):
        from src.ui import planner_plain
        monkeypatch.setattr(planner_plain.notify, "empty", lambda *a, **k: None)
        monkeypatch.setattr(owner, name, lambda n=name: calls.append(n))
        _more(pl)[words].trigger()
    assert calls == ["_reorder_events_by_arc", "_check_plan_consistency", "_on_clear_events_clicked"]
    _more(pl)["Edit as text"].trigger()
    assert pl.outline_panel.editor.isVisible()
    _more(pl)["Back to the list"].trigger()
    assert not pl.outline_panel.editor.isVisible() and "Edit as text" in _more(pl)
    for b in (pl.reorder_events_btn, pl.check_plan_btn, pl.clear_events_btn, pl.outline_panel.mode_btn):
        assert not b.isVisible()                            # each is in More ▾ only


def test_put_in_order_orders_and_says_when_there_was_nothing_to_do(app, editor, monkeypatch):
    from src.ui import planner_plain
    told = []
    monkeypatch.setattr(planner_plain.notify, "empty", lambda _p, _t, text: told.append(text))
    pl = editor(events=THREE).planner_widget
    _more(pl)["Put in order"].trigger()
    assert _titles(pl) == ["Arrival", "Dive", "Warning"] and told == []
    _more(pl)["Put in order"].trigger()
    assert told == ["The events are already in the order of the arc."]


def test_clear_all_events_asks(app, editor, boxes):
    pl = editor(events=THREE).planner_widget
    boxes.yes = False
    _more(pl)["Clear all events…"].trigger()
    assert boxes.asked == ["Clear all events?"] and len(_titles(pl)) == 3
    boxes.yes = True
    _more(pl)["Clear all events…"].trigger()
    assert _titles(pl) == []


def test_an_entry_with_nothing_to_act_on_cannot_be_chosen(app, editor):
    pl = editor().planner_widget
    can = {words: act.isEnabled() for words, act in _more(pl).items()}
    assert can == {"Put in order": False, "Edit as text": True, "Compare with the chapter": True,
                   "Clear all events…": False}
    pl._set_processing(True)
    assert not _more(pl)["Compare with the chapter"].isEnabled()


def test_an_event_added_while_the_list_is_text_is_kept(app, editor):
    pl = editor(events=THREE).planner_widget
    panel = pl.outline_panel
    _more(pl)["Edit as text"].trigger()
    panel.editor.setPlainText(panel.editor.toPlainText() + "\n## [ ] Beat 4: The bell\n")
    pl.add_event_btn.click()
    app.processEvents()
    assert [t for _c, t in panel.beats()][3:] == ["Beat 4: The bell", "Beat 5:"]
    assert panel.cards()[4].title_input.isVisible()


# ── What the writer has planned ────────────────────────────────────────

def test_a_plan_from_before_is_shown_whole_and_saved_the_same(app, editor):
    import harness_planner
    from src.models.project import Chapter, WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    project = WriterProject(name="t")
    project.manuscript.chapters.append(Chapter(id="c1", number=1, title="The Pier", content=SCENES))
    editor()                                                # nothing is chosen in Settings
    chapter = harness_planner.chapter(project)
    for i, event in enumerate(chapter.planning.events):
        event.order = i                                     # as a save has always numbered them

    def stored():
        plan = json.loads(chapter.planning.model_dump_json())
        for task in plan["todos"]:
            task.pop("created_at")                          # a save has always written it anew
        return plan
    before = stored()
    ed = ChapterEditor(chapter, project=project)
    try:
        ed.show()
        ed._show_right_panel(ed.planner_widget)
        pl = ed.planner_widget
        for i in range(pl.tab_widget.count()):
            pl.tab_widget.setCurrentIndex(i)
        _more(pl)["Edit as text"].trigger()
        _more(pl)["Back to the list"].trigger()
        pl.arc_section.header.click()
        app.processEvents()
        assert _titles(pl) == ["Arrival at the pier", harness_planner.LONG, "The letter is not from Voss"]
        assert pl.description_editor.toPlainText() == before["description"]
        assert [t.text_edit.text() for t in pl._todo_widgets] == [t["text"] for t in before["todos"]]
        assert [e["title"] for e in pl._notes_data[0]["entries"]] == ["What the Gull carries, and for whom",
                                                                      "Tides"]
        assert pl._get_subplot_data()[0]["title"] == "Tobin and his brother's debt"
        ed.save_to_model()
        assert stored() == before
    finally:
        ed.close()
        ed.deleteLater()
        app.processEvents()
