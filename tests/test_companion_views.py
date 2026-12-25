"""D.15: the Companion, tests apart from the chapter's details.

Each Tests result a card (head, chip, rows with their actions, a folded
foot); older results fold; Notes as you write and Reader's eye give their
room back; the three views (This chapter · Whole book · Tests); the ribbon's
button called Companion. Fake models only, no model is run; nothing is
stored.
"""

import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from test_tests_tab import (EMOTION_REPLY, PIER, FakeLLM, _editor, _project, _quiet,  # noqa: F401,E402
                            _select, _settle, _with_model, app)

from PyQt6.QtWidgets import QLabel  # noqa: E402
from src.ai import character_tests as ct  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh():
    from src.ui import companion_views, test_result_card
    test_result_card.forget()
    companion_views.forget()
    yield
    test_result_card.forget()
    companion_views.forget()


def _plain_four(ed, p):
    """Lines out of voice, Personality, Emotion (the scan) and Test an
    emotion ("needs a model"), newest last."""
    from src.ui import tests_tab
    _select(ed, 0, len(PIER) - 1)
    for kind in (ct.VOICE, ct.PERSONALITY, ct.EMOTION):
        tests_tab.run(ed, kind)
    tests_tab.run(ed, ct.TEST, character=p.characters[0], emotion="fear")


def _cards(panel):
    from src.ui import test_result_card
    return test_result_card.cards_of(panel)


def _scan_card(panel):
    return next(c for c in _cards(panel)
                if c.res.get("kind") == ct.EMOTION and c.res.get("by") == ct.SCAN)


# ── 1. A result is a card ───────────────────────────────────────────────

def test_a_scan_result_is_one_card_with_its_head_rows_and_folded_foot(app, tmp_path):
    from src.ui import tests_tab, test_result_card as trc
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        res = tests_tab.run(ed, ct.EMOTION)
        _settle(app, ed)
        panel = ed.companion.panel
        card = _cards(panel)[0]
        assert card.res is res and card.body is not None                 # the newest: open
        assert card.head.text() == "▾ 🎭 Emotion"
        from PyQt6.QtWidgets import QLabel
        chip = card.findChild(QLabel, "testCardChip")
        assert chip is not None and chip.text() == "Scan"
        now = datetime.now().strftime("%H:%M")
        assert card.sub.text() == trc._e(f"3 paragraphs from “The Pier” · {now}")
        names = [r.words_html for r in card.rows]
        assert any("<b>Mara</b>" in n for n in names)                    # one row per character
        mara = next(r for r in card.rows if "<b>Mara</b>" in r.words_html)
        assert "Go to" in mara.acts_html and "Right" in mara.acts_html \
            and "Not right" in mara.acts_html
        assert "Go to" not in mara.words_html and "font-size:10px" not in mara.acts_html
        # The foot: one line; why ▸ holds today's sentence and figure word for word.
        assert card.foot.text().startswith(trc.FOOT) and "why ▸" in card.foot.text()
        assert card.why is None
        assert not any(ct.SCAN_LINE in r.words_html for r in card.rows)
        card.link("why")
        card = _cards(panel)[0]
        want = ct.SCAN_LINE + f" ({res['figure']})"
        assert trc._e(want) in card.why.text() and "why ▾" in card.foot.text()
        # C.1's words are all still in the (hidden) label, word for word.
        html = panel.tests_label.text()
        assert ct.SCAN_LINE in html and not panel.tests_label.isVisible()
    finally:
        ed.close()


def test_a_model_card_names_the_model_and_its_links_do_what_they_did(app, tmp_path,
                                                                     monkeypatch):
    from src.ui import tests_tab
    p = _project(tmp_path)
    _with_model(monkeypatch, FakeLLM(EMOTION_REPLY))
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.EMOTION)
        _settle(app, ed)
        panel = ed.companion.panel
        card = _cards(panel)[0]
        assert card.findChild(QLabel, "testCardChip").text() == "Cydonia 24B"
        mara = next(r for r in card.rows if "<b>Mara</b>" in r.words_html)
        rid = card.res["_id"]
        # Go to, from the row's actions: selects the words; the text is unchanged.
        text = ed.editor.toPlainText()
        card.link(f"go:{rid}:0:q")
        assert ed.editor.textCursor().selectedText() == "hands would not stop shaking"
        assert ed.editor.toPlainText() == text
        # Right: counted once for this model, as before.
        assert f"score:{rid}:0:right" in mara.acts_html
        card.link(f"score:{rid}:0:right")
        assert panel._tests_said[(rid, "0")] == "right"
        card = _cards(panel)[0]
        mara = next(r for r in card.rows if "<b>Mara</b>" in r.words_html)
        assert "you said right" in mara.acts_html                        # at the row's end
    finally:
        ed.close()


def test_needs_a_model_is_a_short_card_with_your_notes_folded(app, tmp_path):
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        tests_tab.run(ed, ct.TEST, character=p.characters[0], emotion="fear")
        panel = ed.companion.panel
        card = _cards(panel)[0]
        assert card.findChild(QLabel, "testCardChip").text() == "Needs a model"
        assert len(card.rows) == 1 and "Change…" in card.rows[0].acts_html
        assert "your notes" not in card.rows[0].words_html
        card.link("notes")
        card = _cards(panel)[0]
        assert any("your notes" in r.words_html for r in card.rows)       # Your notes ▾
        assert "lost her brother at sea" in panel.tests_label.text()
    finally:
        ed.close()


def test_a_running_test_is_a_card_replaced_by_its_result(app, tmp_path, monkeypatch):
    from src.ui import tests_tab
    p = _project(tmp_path)
    _with_model(monkeypatch, FakeLLM(EMOTION_REPLY, wait=0.3))
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.EMOTION)
        panel = ed.companion.panel
        box = panel.tests_cards_box
        lay = box.layout()
        kinds = [lay.itemAt(i).widget() for i in range(lay.count())]
        running = [w for w in kinds if w is not None and hasattr(w, "progress")]
        assert running and "Cancel" in running[0].progress.acts_html
        assert running[0].head.text() == "🎭 Emotion"
        assert panel.views.current() == 2                                 # Tests shows it
        _settle(app, ed)
        lay = panel.tests_cards_box.layout()
        assert not any(hasattr(lay.itemAt(i).widget(), "progress") for i in range(lay.count()))
        assert _cards(panel)[0].res["by"] == "model"
    finally:
        ed.close()


# ── 2. Older results fold ───────────────────────────────────────────────

def test_six_results_newest_open_two_folded_three_behind_earlier(app, tmp_path):
    from src.data import readiness_state as rs
    from src.ui import test_result_card as trc, tests_cards
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _plain_four(ed, p)
        chapter = p.manuscript.chapters[1]
        for about in ("Mara: anger", "Mara: grief"):
            tests_cards.add(ed, ct.result(ct.TEST, ct.MODEL, None, chapter, model="m",
                                          items=[{"name": "Mara", "emotion": about[6:],
                                                  "situation": "s", "lines": ["a", "b", "c"]}],
                                          about=about), show=False)
        panel = ed.companion.panel
        assert len(panel._tests) == 6
        cards = _cards(panel)
        assert len(cards) == 3
        assert cards[0].body is not None and cards[0].summary is None
        assert all(c.body is None and c.summary is not None for c in cards[1:])
        assert cards[1].summary.text() == "Mara: anger"
        earlier = panel.tests_cards_box.findChild(QLabel, "testsEarlier")
        assert earlier is not None and "Earlier (3) ▸" in earlier.text()
        assert panel.views.bar.tabText(2) == "Reports (6)"  # LF.5: the view is called Reports
        # A click opens an older one; Earlier opens the rest (folded).
        cards[1]._toggle()
        cards = _cards(panel)
        assert cards[1].body is not None and cards[0].body is not None
        trc.toggle_earlier(panel)
        cards = _cards(panel)
        assert len(cards) == 6 and all(c.body is None for c in cards[3:])
        # ✕ takes one card off; nothing stored is touched.
        stored = rs.load(p).get(ct.KEY)
        cards[0].link("dismiss")
        assert len(panel._tests) == 5 and len(_cards(panel)) == 5
        assert rs.load(p).get(ct.KEY) == stored
        assert panel.views.bar.tabText(2) == "Reports (5)"  # LF.5
    finally:
        ed.close()


def test_a_kept_reading_dismissed_comes_back_with_the_chapter(app, tmp_path, monkeypatch):
    from src.ui import tests_cards
    p = _project(tmp_path)
    _with_model(monkeypatch, FakeLLM(EMOTION_REPLY))
    ed = _editor(app, p)
    try:
        from src.ui import tests_tab
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.EMOTION)
        _settle(app, ed)
        panel = ed.companion.panel
        _cards(panel)[0].link("dismiss")
        assert panel._tests == [] and _cards(panel) == []
        assert panel.views.bar.isTabEnabled(2) is False                  # greyed again
        assert panel.views.current() == 0
        tests_cards.chapter_loaded(ed)
        assert len(_cards(panel)) == 1                                   # it was kept
    finally:
        ed.close()


# ── 3. Empty sections give their room back ──────────────────────────────

def test_notes_and_readers_eye_show_no_empty_box_and_no_greyed_buttons(app):
    from src.ai.companion import Note
    from src.ui.companion_panel import CompanionPanel
    panel = CompanionPanel()
    panel.resize(500, 800)
    panel.show()
    try:
        app.processEvents()
        assert not panel.notes_status.isVisible()                        # E.4b: shut while empty
        panel.set_all_open(True)
        app.processEvents()
        assert panel.notes_status.isVisible() and not panel.notes_list.isVisible()
        for b in (panel.go_btn, panel.fix_note_btn, panel.ask_btn, panel.dismiss_btn,
                  panel.act_btn):
            assert not b.isVisible()
        assert panel.reader_btn.isVisible() and not panel.reader_view.isVisible()
        assert panel.reader_about.isVisible()
        assert panel.reader_about.text() == panel.reader_view.placeholderText()
        panel.set_notes([Note("pov", "A slip", 0, "words")])
        app.processEvents()
        assert panel.notes_list.isVisible()
        for b in (panel.go_btn, panel.fix_note_btn, panel.ask_btn, panel.dismiss_btn):
            assert b.isVisible() and not b.isEnabled()                   # as before: none chosen
        panel.notes_list.setCurrentRow(0)
        assert panel.go_btn.isEnabled()
        panel.set_reader_busy(True)
        assert panel.reader_view.isVisible() and not panel.reader_about.isVisible()
        panel.set_notes([])
        assert not panel.notes_list.isVisible() and not panel.go_btn.isVisible()
    finally:
        panel.close()


# ── 4. The three views ──────────────────────────────────────────────────

def test_the_three_views_hold_the_sections_of_their_group(app, tmp_path):
    from src.ui import companion_views as cv
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        panel = ed.companion.panel
        views = panel.views
        bar = views.bar
        assert [bar.tabText(i) for i in range(3)] == ["This chapter", "Whole book", "Reports"]  # LF.5
        assert not bar.isTabEnabled(2) and "More reports ▾" in bar.tabToolTip(2)
        assert views.current() == cv.CHAPTER
        chapter, book, tests = views.pages
        for key in ("left_off", "notes", "fixes", "overdescribed", "reader"):
            assert panel.sections[key].parentWidget() is chapter
        for key in ("memory", "style_sheet"):
            assert panel.sections[key].parentWidget() is book
        assert panel.tests_section.parentWidget() is tests
        shown = lambda w: w.isVisibleTo(panel)                       # noqa: E731
        assert shown(chapter) and not shown(book) and not shown(tests)
        # open_section switches to the view that holds the section.
        panel.open_section("memory")
        assert views.current() == cv.BOOK and shown(panel.sections["memory"])
        panel.open_section("fixes")
        assert views.current() == cv.CHAPTER and shown(panel.sections["fixes"])
        # The writer's click is remembered for the session; Companion opens This chapter.
        bar.setCurrentIndex(cv.BOOK)
        assert views.current() == cv.BOOK and cv._LAST["view"] == cv.BOOK
        ed.companion.open_panel()                     # the ribbon's Companion
        if not ed.side_panel_open():
            ed.companion.open_panel()
        assert views.current() == cv.CHAPTER and shown(panel.sections["left_off"])
        assert cv._LAST["view"] == cv.BOOK            # the writer's own choice is kept
    finally:
        ed.close()


def test_running_a_test_shows_tests_and_typing_does_not_switch(app, tmp_path):
    from src.ui import companion_views as cv
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        panel = ed.companion.panel
        _plain_four(ed, p)
        assert panel.views.current() == cv.TESTS and panel.tests_section.isVisible()
        assert panel.views.bar.isTabEnabled(cv.TESTS)
        c = ed.editor.textCursor()
        c.setPosition(5)
        c.insertText("X")
        app.processEvents()
        assert panel.views.current() == cv.TESTS
        # A chapter opened later in the session starts on Tests once it has results.
        ed2 = _editor(app, p, 1)
        try:
            assert ed2.companion.panel.views.current() in (cv.CHAPTER, cv.TESTS)
            assert ed2.companion.panel.views.waiting_for_tests or \
                ed2.companion.panel.views.current() == cv.TESTS
        finally:
            ed2.close()
    finally:
        ed.close()


def test_feedbacks_open_in_the_companion_goes_to_this_chapter(app, tmp_path):
    from src.ui import companion_views as cv
    from src.ui import feedback_sources as fs
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        panel = ed.companion.panel
        panel.open_section("memory")
        assert panel.views.current() == cv.BOOK
        item = fs.Item(source=fs.COMPANION, kind="Reader's eye", text="x", ref=("reader", None))
        assert fs.open_source(ed, item) == ""
        assert panel.views.current() == cv.CHAPTER
        assert panel.sections["reader"].isVisibleTo(panel)
    finally:
        ed.close()


def test_the_harness_counts_the_sections_that_hold_something_and_no_more_buttons(app, tmp_path):
    import json
    import screen_harness as h
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        panel = ed.companion.panel
        ed._show_right_panel(panel)
        app.processEvents()
        base = json.loads((Path(__file__).resolve().parent.parent / "docs" / "publishing"
                           / "screens_baseline.json").read_text())["screens"]["companion"]
        c = h.count_widget(panel)
        assert c["inner_tabs"] == 3 == base["inner_tabs"]
        # LF.5: all seven are built; one with nothing in it is not drawn.
        assert len(panel.sections) == 7 and base["sections"] == 5       # LF.10: the drawn ones
        empty = {k for k in ("notes", "overdescribed", "reader") if panel.sections[k].isHidden()}
        assert {"notes", "reader"} <= empty and c["sections"] == 7 - len(empty)
        assert c["buttons"] <= base["buttons"] == 9
        assert c["sections"] <= base["sections"] and c["menu_items"] == base["menu_items"] == 27
        from src.ai.companion import Note
        panel.set_notes([Note("pov", "A slip", 0, "w")])
        panel.notes_list.setCurrentRow(0)
        now = h.count_widget(panel)
        assert now["sections"] == c["sections"] + 1                     # the notes are drawn
        assert c["buttons"] < now["buttons"] < 15                       # with their own buttons, and
        #                                                                 fewer than before LF.5
        assert panel.views.current() == 0                               # counting put it back
    finally:
        ed.close()


# ── 5. One name: Companion ──────────────────────────────────────────────

def test_the_ribbon_button_is_called_feedback_and_nothing_says_details(app, tmp_path):
    from PyQt6.QtWidgets import QAbstractButton, QLabel
    from src.ui import tests_tab
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        btn = ed.write_ribbon.details_btn
        assert btn.text() == "Feedback" and btn.objectName() == "writeRibbonDetails"
        assert ed.findChild(type(btn), "writeRibbonDetails") is btn       # its old name
        assert tests_tab.TIPS["emotion"][1].endswith("in Feedback, under Reports; your "
                                                     "text is not changed.")
        for w in ed.findChildren((QAbstractButton, QLabel)):
            if not w.isVisibleTo(ed):
                continue
            assert "Details" not in (w.text() or "") and "Details" not in (w.toolTip() or ""), \
                w.text()
    finally:
        ed.close()


# ── Safety ──────────────────────────────────────────────────────────────

def test_a_result_landing_on_a_closed_panel_does_nothing(app, tmp_path):
    from PyQt6.QtCore import QCoreApplication, QEvent
    from src.ui import companion_views as cv, test_result_card as trc, tests_cards
    p = _project(tmp_path)
    ed = _editor(app, p)
    panel = ed.companion.panel
    box = panel.tests_cards_box
    ed.close()
    ed.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    from PyQt6 import sip
    assert sip.isdeleted(box)
    trc.draw(panel, "")                                          # nothing, no error
    cv.show_tests(panel)
    cv.sync_tests(panel, 3)
    cv.show_for(panel, "memory")
    tests_cards.draw(panel)


def test_cards_fit_a_narrow_panel_actions_under_their_row(app, tmp_path, monkeypatch):
    p = _project(tmp_path)
    _with_model(monkeypatch, FakeLLM(EMOTION_REPLY))
    ed = _editor(app, p)
    try:
        from src.ui import tests_tab
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.EMOTION)
        _settle(app, ed)
        panel = ed.companion.panel
        narrowed = []
        for width in (300, 900):
            ed.right_panel.setFixedWidth(width)           # E.4: the panel scrolls as one tab
            for _ in range(6):
                app.processEvents()
            card = _cards(panel)[0]
            area = panel.scroll
            assert area.widget().width() <= area.viewport().width()        # nothing sideways
            for row in card.rows:
                assert row.width() <= card.width()
                if row.acts is not None:
                    assert row.acts.geometry().right() <= row.width() + 1     # never cut
                    assert row._narrow == (row.width() < row._acts_w + row.LEAST_WORDS)
                    narrowed.append((width, row._narrow))
        assert (300, True) in narrowed and (900, False) in narrowed
    finally:
        ed.close()


# ── Nothing changes for a project from before ──────────────────────────

class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 29, 9, 0, 0)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


def _use_views(ed):
    panel = ed.companion.panel
    for view in (1, 0, 2, 0):
        panel.views.bar.setCurrentIndex(view)
    panel.open_section("style_sheet")
    panel.show_left_off()


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_opens_and_saves_unchanged(app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
        _use_views(ed)
        q.save_project(path)
        ed.close()
        pk.set_current(None)

    def files():
        return {k: v for k, v in _files(folder).items()
                if "backup_" not in k and "companion_state" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
            _use_views(ed)
            q.save_project(str(path))
            ed.close()
        round_trip()
        first = path.read_bytes()
        state = sorted(Path(path).parent.glob("*"))
        round_trip()
        assert path.read_bytes() == first
        assert sorted(Path(path).parent.glob("*")) == state            # no new side file
    finally:
        shutil.rmtree(d, ignore_errors=True)
