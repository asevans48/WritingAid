"""E.4: the side panel's tabs (``panel_tabs``), and landing. Every place in the
app that opens the panel is run, in a real main window, and must end on a
widget that can be seen (simple_layout.md, danger 8). No model; invented text."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
for folder in ("tests", "scripts"):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / folder))

import layout_capabilities as lc  # noqa: E402
from test_panel_every_screen import (_away, _ce, _close_chapter, _no_boxes, _settle,  # noqa: E402,F401
                                     _tabs, _window, app, window)
from src.ui import panel_tabs as pt  # noqa: E402

TABS = ["Preview", "Planner", "Feedback", "Chat"]


def _seen(widget) -> bool:
    """Its top can be seen: not only shown, but scrolled to."""
    region = widget.visibleRegion().boundingRect()
    return widget.isVisible() and not region.isEmpty() and region.top() <= 1


def _bottom(ce) -> None:
    bar = ce.feedback_widget.scroll.verticalScrollBar()
    bar.setValue(bar.maximum())


def test_the_tabs_are_four_in_the_editor_and_with_no_part_open(app, window):  # noqa: F811
    assert list(pt.names()) == TABS
    ce = _ce(window)
    assert _tabs(ce.right_panel) == TABS == _tabs(window.chat_side.holder)
    for tabs in (ce.right_panel, window.chat_side.holder):
        assert [pt.name_at(tabs, i) for i in range(tabs.count())] == TABS
        assert tabs.tabBar().toolTip() == ""


@pytest.mark.parametrize("number, what", [(0, "planner_widget"), (1, "companion.panel"),
                                          (2, "feedback_widget"), (3, "companion.panel")])
def test_each_old_number_lands(app, window, number, what):  # noqa: F811
    ce = _ce(window)
    ce._show_right_panel(ce.chat_page)
    ce._show_right_panel(number)
    _settle(app)
    want = lc._attr(ce, what)
    assert pt.in_front(ce, want) and _seen(want)


def test_a_section_shut_in_another_view_is_opened_for_now_and_shown(app, window):  # noqa: F811
    from src.data import companion_state as cs
    from src.ui import companion_views as cv
    ce = _ce(window)
    panel = ce.companion.panel
    before = cs.collapsed_sections(window.current_project)
    touched = cs.touched_sections(window.current_project)
    for key, view in (("style_sheet", cv.BOOK), ("overdescribed", cv.CHAPTER),
                      ("memory", cv.BOOK), ("left_off", cv.CHAPTER)):
        section = panel.sections[key]
        section.set_open(False)
        ce._show_right_panel(section)
        _settle(app)
        assert panel.views.current() == view and section.is_open() and _seen(section.header), key
    ce._show_right_panel(panel.sheet_list)                  # a thing deep inside a section
    _settle(app)
    assert _seen(panel.sheet_list)
    improve = ce.feedback_sources.sections["improve"]
    improve.set_open(False)
    ce._show_right_panel(improve)
    _settle(app)
    assert improve.is_open() and improve.header.visibleRegion().boundingRect().height() > 5
    assert cs.collapsed_sections(window.current_project) == before      # the writer's choice
    assert cs.touched_sections(window.current_project) == touched


def test_a_note_that_comes_or_goes_does_not_move_what_is_read(app, window):  # noqa: F811
    """E.11: a section over the one in view opens or shuts by itself when
    something arrives in it (E.4b). The one landed on stays where it was: its
    top went out of sight once in a full run."""
    from src.ai import companion as comp
    ce = _ce(window)
    panel, scroll = ce.companion.panel, ce.feedback_widget.scroll
    window.resize(1024, 600)
    try:
        for before, after in (([comp.Note("pov", "He knows it.", "x")], []),
                              ([], [comp.Note("pov", "He knows it.", "x")])):
            panel.set_notes(before)
            ce._show_right_panel(panel)
            for key, section in panel.sections.items():      # enough under it to scroll
                section.set_open(key != "notes" or bool(before))
            fixes = panel.sections["fixes"]
            panel.open_section("fixes")                      # its view of the three
            pt.scroll_to(scroll, fixes, top=True)
            _settle(app)
            assert _seen(fixes) and scroll.verticalScrollBar().value() > 0
            was = fixes.mapTo(scroll.viewport(), fixes.rect().topLeft()).y()
            panel.set_notes(after)
            _settle(app)
            assert panel.sections["notes"].is_open() == bool(after)
            assert fixes.mapTo(scroll.viewport(), fixes.rect().topLeft()).y() == was
    finally:
        panel.set_notes([])
        panel._apply_collapsed()
        window.resize(1440, 900)


def test_every_caller_ends_on_something_that_can_be_seen(app, window, monkeypatch):  # noqa: F811
    from src.ai import companion as comp, readiness as rd
    from src.ui import (feedback_sources as fs, final_sweep, find_anything, planner_outline, readers_ui,
                        retired_screens, review_cards, tests_cards, tone_card)
    ce = _ce(window)
    panel = ce.companion.panel
    fixes = panel.sections["fixes"]

    def start(*_a):
        return 1
    monkeypatch.setattr(readers_ui, "start", start)
    item = rd.Item(0, 4, ce.editor.toPlainText()[:12], "Twice.", key="k")

    def a_readers_change(*_a):
        from src.ai import fix_queue
        entry = fix_queue.Entry("reader", "A reader's suggestion", "", "", item)
        fix = comp.Fix(text="Shorter", excerpt=item.text, paragraph=0, sentence=item.text)
        fix._asked = True
        return [entry], {entry.key: fix}
    monkeypatch.setattr(readers_ui, "_card_list", a_readers_change)
    note = fs.Item(fs.COMPANION, "Notes as you write", "x", ref=("notes", None))
    reader = fs.Item(fs.COMPANION, "Reader's eye", "x", ref=("reader", None))
    ways = {
        "ChatSide.place": (lambda: (setattr(window.chat_side, "_carry", "Chat"),
                                    window.chat_side.place()), lambda: ce.chat_page),
        "ChatSide.show_chat": (window.chat_side.show_chat, lambda: window.chat_widget),
        "CompanionController.open_panel": (ce.companion.open_panel,
                                           lambda: panel.sections["left_off"]),
        "open_source": (lambda: (fs.open_source(ce, reader), fs.open_source(ce, note)),
                        lambda: panel.sections["notes"]),
        "go_to": (lambda: final_sweep.go_to(NS(current=""), "c2", window.manuscript_editor),
                  lambda: fixes),
        "ChapterEditor._toggle_side_panel": (ce._toggle_side_panel, ce.right_panel.currentWidget),
        "ChapterEditor._toggle_feedback": (ce._toggle_feedback, lambda: ce.feedback_widget),
        "show_events": (lambda: planner_outline.show_events(window), lambda: ce.planner_widget),
        "start_from_window": (lambda: readers_ui.start_from_window(window),
                              lambda: ce.readers_view),
        "go_through": (lambda: readers_ui.go_through(ce), lambda: fixes),
        "open_style_issues": (lambda: retired_screens.open_style_issues(ce), lambda: fixes),
        "review_cards.reveal": (lambda: review_cards.reveal(ce), lambda: panel.views.bar),
        "RevisionController.open_fixes": (lambda: window.revision.open_fixes("c2", "Repeated", [item]),
                                          lambda: fixes),
        "tests_cards.reveal": (lambda: tests_cards.reveal(ce), lambda: panel.views.bar),
        "show_tab": (lambda: find_anything.show_tab(window, "Planner"), lambda: ce.planner_widget),
        "open_plan": (lambda: tone_card.open_plan(ce), lambda: ce.planner_widget.tone_edit),
    }
    found = set()
    for where in lc.callers()["_show_right_panel"]:         # a new caller has to be run here too
        file, _, name = where.partition(" in ")
        found.add(f"{Path(file.split(':')[0]).stem}.reveal" if name == "reveal" else name)
    assert found == set(ways)
    for name, (go, what) in ways.items():
        # From another tab, shut, and from the bottom of Feedback: each lands.
        for start_at in (ce.planner_widget, ce.feedback_widget):
            if name == "ChapterEditor._toggle_side_panel" and start_at is ce.planner_widget:
                continue
            ce._show_right_panel(start_at)
            _settle(app)
            _bottom(ce)
            ce._hide_right_panel()
            _settle(app)
            go()
            _settle(app)
            target = what()
            assert ce.side_panel_open() and pt.in_front(ce, target), name
            if name not in ("ChapterEditor._toggle_side_panel", "ChapterEditor._toggle_feedback"):
                assert _seen(target), (name, start_at)
    # The banner's signal is the one caller of ``open_panel``; pressed again it shuts.
    assert len(lc.callers()["CompanionController.open_panel"]) == 1
    ce._hide_right_panel()
    ce.companion_banner.open_requested.emit()
    assert ce.side_panel_open()
    ce.companion_banner.open_requested.emit()
    assert not ce.side_panel_open()


def test_the_last_thing_asked_for_wins(app, window):  # noqa: F811
    ce = _ce(window)
    panel = ce.companion.panel
    ce._show_right_panel(panel)
    ce._show_right_panel(panel.sections["reader"])
    panel.open_section("fixes")
    _settle(app)
    assert _seen(panel.sections["fixes"])


def test_the_tab_last_used_is_kept_by_name(app, window):  # noqa: F811
    from src.ui import ui_kit
    from src.ui.chat_side import Holder
    ce = _ce(window)
    ce._show_right_panel(ce.planner_widget)
    ce._show_right_panel(ce.feedback_widget)
    assert ui_kit._settings().value(pt.KEY) == "Feedback"
    window.manuscript_editor.open_chapter("c1")
    _settle(app)
    other = _ce(window)
    assert other is not ce and not other.side_panel_open()
    other._toggle_side_panel()
    assert pt.current(other.right_panel) == "Feedback"
    holder = Holder()
    assert pt.current(holder) == "Feedback"
    holder.deleteLater()
    ui_kit._settings().setValue(pt.KEY, "2")                 # not a name: as on the first day
    assert pt.last_used() == ""
    fresh = Holder()
    assert pt.current(fresh) == "Chat"
    fresh.deleteLater()


def test_with_no_part_open_feedback_is_the_whole_book(app, window):  # noqa: F811
    from src.ui import companion_views as cv
    side = window.chat_side
    _close_chapter(app, window)
    _away(app, window)
    pt.show(side.holder, "Feedback")
    _settle(app)
    book = side.book_panel
    assert side.holder.feedback_page.isAncestorOf(side.holder.companion_page)
    assert _seen(book) and book.views.current() == cv.BOOK
    side.box.change.menu().aboutToShow.emit()
    side.box.change.menu().actions()[1].trigger()
    _settle(app)
    ce = _ce(window)
    assert pt.current(ce.right_panel) == "Feedback" and side.box.isVisible()
    assert _seen(ce.companion.panel) and side.book_panel is None


def _book_look(side) -> dict:
    """What the Companion with no part open shows, word for word."""
    from src.ui import companion_views as cv
    book = side.book_panel
    bar = book.views.bar
    return {"view": book.views.current(), "label": book.chapter_label.text(),
            "tabs": [(bar.tabText(i), bar.isTabEnabled(i), bar.tabToolTip(i))
                     for i in range(bar.count())],
            "project": book.project is side.mw.current_project,
            "placeholder shown": not side.holder.companion_page.label.isHidden(),
            "book": cv.BOOK}


def test_with_no_part_open_the_whole_book_is_built_when_feedback_first_shows(app, window):  # noqa: F811
    """SP.19: the Companion with no part open is not built while Feedback is
    not showing (as a project opens, on Chat); the first time Feedback shows it
    is built, and it looks and reads as one built at once with Feedback
    showing. Failed before SP.19 (it was built in ``panel_away.book`` at once)."""
    from src.ui import panel_away
    from src.ui.kind_words import kids
    from PyQt6.QtWidgets import QWidget
    side = window.chat_side
    pt.show(side.holder, "Chat")
    _close_chapter(app, window)
    _away(app, window)
    assert side.holder.isVisible() and pt.current(side.holder) == "Chat"
    panel_away.book(side)                                   # as a project opens (``no_chapter``)
    _settle(app)
    page = side.holder.companion_page
    assert side.book_panel is None and not kids(page, QWidget, "bookCompanion")
    pt.show(side.holder, "Feedback")                       # the first time it is shown
    _settle(app)
    assert side.book_panel is not None and _seen(side.book_panel)
    assert len(kids(page, QWidget, "bookCompanion")) == 1
    later = _book_look(side)
    panel_away.drop_book(side)                             # the same, built with Feedback showing
    _settle(app)
    panel_away.book(side)
    _settle(app)
    assert side.book_panel is not None and _seen(side.book_panel)
    assert _book_look(side) == later and not later["placeholder shown"]
    pt.show(side.holder, "Chat")
    panel_away.book(side)                                   # built already: kept, not built again
    assert len(kids(page, QWidget, "bookCompanion")) == 1
    side.box.change.menu().aboutToShow.emit()
    side.box.change.menu().actions()[1].trigger()          # a part opens: its Companion is the one
    _settle(app)
    assert side.book_panel is None
