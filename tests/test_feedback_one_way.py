"""LF.5: Feedback, one way in (``feedback_one_way``): one coloured button,
More reports ▾, a section only when it holds something, and From readers.
Fake models only; invented text."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6 import sip  # noqa: E402
from PyQt6.QtWidgets import QPushButton  # noqa: E402

from src.ai.companion import Note, ReaderReport  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.ui import feedback_one_way as fow, feedback_sources as fs, ui_kit  # noqa: E402
from test_left_off_feedback import (  # noqa: E402,F401
    _done, _editor, _project, _settle, app, fresh_session, no_languagetool)


@pytest.fixture
def opened(app, tmp_path):  # noqa: F811
    windows = []

    def make(kind="novel", cards=()):
        p = _project(tmp_path)
        p.project_kind = kind
        p.manuscript.chapters[0].feedback = [dict(c) for c in cards]
        pk.set_current(p)
        w = _editor(app, p)
        windows.append(w)
        ce = w.current_chapter_editor
        ce._show_right_panel(ce.feedback_widget)
        _settle(app, 6)
        return ce
    yield make
    for w in windows:
        _done(app, w)
    pk.set_current(None)


def _filled(menu):
    menu.aboutToShow.emit()
    return menu


def _words(menu):
    return [a.text() for a in menu.actions() if not a.isSeparator()]


def _entry(menu, words):
    return next(a for a in menu.actions() if words in a.text())


def _addr(obj):
    return int(sip.unwrapinstance(obj))


def _leaves(menu):
    """Every action under ``menu``, by its C++ address."""
    out = {_addr(menu)}
    for a in _filled(menu).actions():
        out |= _leaves(a.menu()) if a.menu() is not None else {_addr(a)}
    return out


def _held(menu, held):
    """``menu`` is in ``held``, or everything in it is."""
    return _addr(menu) in held or _leaves(menu) - {_addr(menu)} <= held


# ── The one button ─────────────────────────────────────────────────────

def test_the_one_coloured_button_runs_the_next_fixes_search(app, opened):  # noqa: F811
    ce = opened()
    fw, card = ce.feedback_widget, ce.companion.panel.queue
    coloured = [b for b in fw.findChildren(QPushButton)
                if b.isVisible() and ui_kit.PRIMARY_BUTTON in b.styleSheet()]
    assert [b.text() for b in coloured] == ["Get feedback on this chapter"]
    asked = []
    card.find_requested.connect(lambda: asked.append(1))
    ce.companion.panel.views.show(1, remember=False)
    coloured[0].click()
    assert asked == [1]
    from src.ui import background
    background.wait_all(10000)
    _settle(app, 8)
    assert ce.companion.queue.entries and card.fix is not None      # the list, filled
    assert ce.companion.panel.views.current() == 0                  # and in view
    assert not card.what.visibleRegion().isEmpty()
    assert coloured[0].isVisible()                                  # still there to press again


@pytest.mark.parametrize("width", [300, 700])
def test_the_top_wraps_before_a_button_is_cut(app, opened, width):  # noqa: F811
    ce = opened()
    head = ce.feedback_one_way.head
    head.setParent(None)
    head.resize(width, 200)
    head.show()
    _settle(app, 6)
    find, more = ce.companion.panel.queue.find_btn, head.more_btn
    for b in (find, more):
        assert b.width() >= b.sizeHint().width() and b.geometry().right() < head.width()
    if width == 300:
        assert more.y() > find.y() and find.width() > width * 0.9
    else:
        assert more.y() < find.geometry().bottom() and more.x() > find.x()
    head.deleteLater()


# ── More reports ▾ ─────────────────────────────────────────────────────

@pytest.mark.parametrize("kind", ["novel", "journalism"])
def test_more_reports_holds_every_analyze_and_tests_entry(app, opened, kind):  # noqa: F811
    from src.ui import write_line as wl
    ce = opened(kind)
    held = _leaves(ce.feedback_one_way.head.more_btn.menu())
    analyze = [a for a in ce.analyze_btn.menu().actions() if not a.isSeparator()]
    left = [a.text() for a in analyze if _addr(a) not in held]
    assert left == []                                  # Check consistency… is in Checks ▾ alone (LF.6)
    row = ce.tests_row
    top = ce.feedback_one_way.head.more_btn.menu()
    stands = {_addr(a.property("standsFor")) for a in top.actions()
              if a.property("standsFor") is not None}
    seen = 0
    for w in wl._widgets(row.flow):
        if wl._put_away(w) or w.inherits("QLabel"):
            continue
        seen += 1
        own = w.menu() if w.inherits("QToolButton") else None
        # Its own menu's entries, the same ones, or an entry that is its click.
        assert (own is not None and own.actions() and _held(own, held)) or _addr(w) in stands, \
            w.text()
    assert seen >= 3
    from src.ui import kind_words
    kind_words.relabel_menu(top)                             # as the app does when a menu shows
    words = _words(top)
    assert "Overly descriptive" in words and any(t.startswith("Model") for t in words)
    assert not any("consistency (" in t or "all reports" in t for t in words)
    if kind == "novel":
        assert any("Emotion" in t for t in words) and any("Interview" in t for t in words)
    else:
        assert not any("Emotion" in t or "Interview" in t for t in words)
        assert any("article" in t.lower() for t in words)                 # the kind's words


def test_choosing_an_entry_calls_what_the_old_one_called(app, opened, monkeypatch):  # noqa: F811
    from src.ui import review_cards
    ce, ran = opened(), []
    monkeypatch.setattr(review_cards, "analyze", lambda _ce, key: ran.append(key))
    ce.chapter_critique_requested.disconnect()
    ce.chapter_critique_requested.connect(lambda: ran.append("critique"))
    menu = _filled(ce.feedback_one_way.head.more_btn.menu())
    _entry(menu, "Critique this chapter").trigger()
    for act in _entry(menu, "Reports").menu().actions():
        act.trigger()
    assert ran == ["critique", "promises", "prose", "characters", "world", "plot", "hints"]
    pressed = []
    panel, row = ce.companion.panel, ce.tests_row
    for name, b in (("emotion", row.emotion), ("reader", panel.reader_btn), ("over", panel.over_btn)):
        b.clicked.disconnect()
        b.clicked.connect(lambda _=False, n=name: pressed.append(n))
    _entry(menu, "Emotion").trigger()
    _entry(_entry(menu, "As a reader").menu(), "Read as a reader").trigger()
    _entry(menu, "Overly descriptive").trigger()
    assert pressed == ["emotion", "reader", "over"]


# ── A section only when it holds something ─────────────────────────────

def test_an_empty_section_is_not_drawn_and_is_when_it_gains_something(app, opened):  # noqa: F811
    ce = opened()
    panel, view = ce.companion.panel, ce.feedback_sources
    s = panel.sections
    panel.set_overdescribed([])
    assert [k for k in ("fixes", "notes", "left_off", "overdescribed", "reader")
            if s[k].isVisible()] == ["fixes", "left_off"]
    panel.set_notes([Note("pov", "The point of view slips.", 2, "very cold")])
    panel.set_reader_report(ReaderReport(dips=[("burned the letter", "Rushed.")]))
    assert s["notes"].isVisible() and s["reader"].isVisible()
    panel.set_notes([])
    assert not s["notes"].isVisible() and s["reader"].isVisible()
    for source in (fs.CRITIQUE, fs.IMPROVE):
        assert not view.sections[source].isVisible()
        view.show_items({source: [fs.Item(source, "Check", f"a finding of {source}")]})
        assert view.sections[source].isVisible()


def test_an_answer_of_nothing_is_seen_and_goes_with_the_chapter(app, opened):  # noqa: F811
    ce = opened()
    panel, way = ce.companion.panel, ce.feedback_one_way
    panel.over_btn.clicked.disconnect()
    panel.over_btn.clicked.connect(lambda: panel.set_overdescribed([]))
    panel.set_overdescribed([])
    assert not panel.sections["overdescribed"].isVisible()
    way.ask("overdescribed", panel.over_btn)
    _settle(app)
    assert not panel.over_status.visibleRegion().isEmpty()
    assert panel.over_status.text() == "Nothing reads as overly descriptive."
    way.fresh()
    panel._apply_collapsed()
    assert not panel.sections["overdescribed"].isVisible()


# ── From readers ───────────────────────────────────────────────────────

def test_type_a_note_and_which_have_i_dealt_with(app, opened, monkeypatch):  # noqa: F811
    from src.ui import planner_empty
    ce = opened()
    fw, readers = ce.feedback_widget, ce.feedback_one_way.readers
    assert not fw.analyze_btn.isVisible() and not fw.analysis_frame.isVisible()
    menu = _filled(readers.add_btn.menu())
    assert _words(menu) == ["Type a note…", "Import readers' comments…"]
    _entry(menu, "Type a note").trigger()
    _settle(app)
    assert len(fw._entry_widgets) == 1 and fw.analyze_btn.isVisible()
    assert fw.analyze_btn.text() == "Which of these have I dealt with?"
    # No model: it says so, and asks nothing.
    ran = []
    monkeypatch.setattr(fw, "_run_analysis", lambda: ran.append(1))
    monkeypatch.setattr(planner_empty, "model_set", lambda _w: False)
    fw.analyze_btn.click()
    assert not ran and fw.analysis_display.isVisible()
    assert "needs a model" in fw.analysis_display.toPlainText()
    monkeypatch.setattr(planner_empty, "model_set", lambda _w: True)
    fw.analyze_btn.click()
    assert ran == [1]


def test_who_a_card_came_from_is_never_sent(app, opened, monkeypatch):  # noqa: F811
    """LF.8c: a source can be a reader's name. The model gets the number, the
    title and the words; the card keeps its source."""
    from src.ui import feedback_widget as fwm, planner_empty
    monkeypatch.setattr(planner_empty, "model_set", lambda _w: True)
    ce, sent = opened(), []
    fw, readers = ce.feedback_widget, ce.feedback_one_way.readers
    assert not readers.sent.isVisible()                              # no card: nothing to send
    cards = [{"title": "Pacing in the middle", "content": "The pier drags.",
              "source": "Wilhelmina Oakes", "collapsed": False},
             {"title": "", "content": "I lost Tobin.", "source": "Ansel Birk", "collapsed": True}]
    fw.set_feedback_data([dict(c) for c in cards])
    fw.set_ai_handler(lambda prompt, model: sent.append((prompt, model)) or "1 is dealt with.")
    monkeypatch.setattr(fwm.threading, "Thread", lambda target, **_k: type(
        "Now", (), {"start": lambda self: target()})())              # asked at once, in this thread
    fw.analyze_btn.click()
    _settle(app)
    assert len(sent) == 1
    said = repr(sent)
    for name in ("Wilhelmina", "Oakes", "Ansel", "Birk"):
        assert name not in said
    assert "1. Pacing in the middle: The pier drags." in sent[0][0]
    assert "2. Untitled: I lost Tobin." in sent[0][0]
    assert "dealt with" in fw.analysis_display.toPlainText()
    assert [c["source"] for c in fw.get_feedback_data()] == ["Wilhelmina Oakes", "Ansel Birk"]
    # The line under the question says so, and only while a model would be asked.
    assert readers.sent.isVisible() and "who they came from is not" in readers.sent.text()
    monkeypatch.setattr(planner_empty, "model_set", lambda _w: False)
    readers.look()
    assert not readers.sent.isVisible()


def test_import_is_the_same_import(app, opened, monkeypatch):  # noqa: F811
    from src.ui import readers_ui
    ce, ran = opened(), []
    monkeypatch.setattr(readers_ui, "start", lambda *a, **k: ran.append(1))
    assert not ce.readers_view.import_link.isVisible()
    _entry(_filled(ce.feedback_one_way.readers.add_btn.menu()), "Import").trigger()
    assert ran == [1]


def test_a_card_typed_before_is_read_and_shown(app, opened):  # noqa: F811
    old = {"title": "Pace", "content": "The middle drags.", "source": "Editor", "collapsed": False}
    ce = opened()
    fw = ce.feedback_widget
    fw.set_feedback_data([dict(old)])
    _settle(app)
    assert fw._entry_widgets[0]["frame"].isVisible() and fw.analyze_btn.isVisible()
    assert fw._entry_widgets[0]["editor"].toPlainText() == "The middle drags."
    kept = fw.get_feedback_data()
    assert len(kept) == 1 and {k: kept[0][k] for k in ("title", "content", "collapsed")} == {
        k: old[k] for k in ("title", "content", "collapsed")}


def test_if_it_fails_the_tab_is_as_it_was(app, opened, monkeypatch):  # noqa: F811
    def no(_self):
        raise RuntimeError("x")
    monkeypatch.setattr(fow.OneWay, "look", no)                     # the last thing ``place`` does
    ce = opened()
    fw, panel = ce.feedback_widget, ce.companion.panel
    assert not hasattr(ce, "feedback_one_way") and panel.one_way is None
    for w in (panel.queue.find_btn, fw.add_feedback_btn, fw.analyze_btn, panel.sections["notes"],
              ce.readers_view.import_link, ce.feedback_sources.sections[fs.CRITIQUE]):
        assert w.isVisible(), (w.text() if hasattr(w, "text") else w.title)
    assert not panel.over_btn.isHidden() and not panel.reader_btn.isHidden()
