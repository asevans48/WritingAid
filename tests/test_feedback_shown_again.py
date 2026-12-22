"""SP.9: the Feedback tab's cards are built when what they say has changed, and
kept when it has not. Every input of the stamp is changed once, and the list
is then held to one built from nothing. Cards are counted; nothing here asserts
a time."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT / "scripts", ROOT / "tests"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from measure_speed import count_calls  # noqa: E402
from src.ai.companion import Note  # noqa: E402
from src.data import readiness_state as rs  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.ui import feedback_sources as fs  # noqa: E402
from test_left_off_feedback import (  # noqa: E402,F401  (a real chapter editor, invented text)
    TEXT, _Version, _Window, _done, _editor, _project, _settle, _store_history, _store_readiness,
    app, fresh_session, no_languagetool)

Item = fs.Item
CO, CR, IM = fs.SOURCES


# ── The list by itself ─────────────────────────────────────────────────

def _found() -> Dict[str, List[Item]]:
    return {CO: [Item(CO, "Notes as you write", "• The point of view slips.", "Mara watched", 3)],
            CR: [Item(CR, "Repeated words", f"“very {n}” — twice.", f"very {n}", n * 10,
                      "2026-11-26T18:20:00") for n in range(fs.MAX_SHOWN + 5)],
            IM: []}


class _Alone:
    """A shown list whose items are ``given``, as ``collect`` would find them."""

    def __init__(self, given: Dict[str, List[Item]], width: int = 420):
        self.ce = SimpleNamespace(given=given)
        self.view = fs.SourcesView(self.ce)
        self.view.resize(width, 900)
        self.view.show()


@pytest.fixture
def alone(app, monkeypatch):  # noqa: F811
    before = pk.current()
    pk.set_current(None)
    real = fs.collect
    monkeypatch.setattr(fs, "collect",
                        lambda ce: ce.given if hasattr(ce, "given") else real(ce))
    made = _Alone(_found())
    app.processEvents()
    yield made
    made.view.hide()
    made.view.deleteLater()
    pk.set_current(before)


@pytest.fixture
def built():
    with count_calls(fs, "KeptWords") as calls:
        yield calls


def labels(view: Any) -> List[Any]:
    return [view.bodies[s].itemAt(i).widget() for s in fs.SOURCES
            for i in range(view.bodies[s].count())]


def same_ones(widgets: List[Any]) -> List[int]:
    """Which Qt objects these are (two Python wrappers may stand for one)."""
    from PyQt6 import sip
    return [sip.unwrapinstance(w) for w in widgets]


def cards(view: Any) -> List[Any]:
    return [w for w in labels(view) if w.accessibleName()]


def drawn(view: Any) -> List[Any]:
    """What the list shows, in order: each heading, then its cards' words and
    looks, what they say to a screen reader and when pointed at."""
    from PyQt6.QtWidgets import QApplication
    QApplication.processEvents()
    out: List[Any] = []
    for source in fs.SOURCES:
        body = view.bodies[source]
        out.append((source, view.sections[source].header.text()))
        for i in range(body.count()):
            w = body.itemAt(i).widget()
            out.append((w.text(), w.toolTip(), w.accessibleName(), w.accessibleDescription(),
                        w.styleSheet(), w.font().toString(), w.isHidden()))
    return out


def afresh(view: Any) -> List[Any]:
    """The same in a list built from nothing."""
    new = fs.SourcesView(view.ce)
    new.resize(view.size())
    new.show()
    got = drawn(new)
    new.hide()
    new.deleteLater()
    return got


def _wait(app, seconds: float) -> None:  # noqa: F811
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        app.processEvents()
        time.sleep(0.005)


def test_the_same_again_builds_nothing(alone, built):
    before, words = same_ones(labels(alone.view)), drawn(alone.view)
    alone.ce.given = _found()                            # equal, not the same objects
    alone.view.refresh()
    assert built.total == 0 and same_ones(labels(alone.view)) == before
    assert drawn(alone.view) == words == afresh(alone.view)


def _kind(g):
    g[CR][0].kind = "Passive voice"


def _words(g):
    g[CR][0].text = "“very 0” — three times."


def _words_past_those_shown(g):
    g[CR][0].text += " and" * 200                        # cut on the card, whole to a screen reader


def _passage(g):
    g[CR][0].passage = "very cold"


def _no_passage(g):
    g[CR][0].passage = ""


def _time(g):
    g[CR][0].when = "2026-11-25T18:20:00"


def _can_be_dismissed(g):
    g[CR][0].dismiss = ("session", {}, "c:issues:0")


def _source(g):
    g[CR][0].source = IM


def _order(g):
    g[CR][0], g[CR][1] = g[CR][1], g[CR][0]


def _one_gone(g):
    del g[CR][0]


def _one_more_out_of_sight(g):
    g[CR].append(Item(CR, "Repeated words", "One more."))


def _last_gone(g):
    g[CO].clear()


def _first_under_a_heading(g):
    g[IM].append(Item(IM, "📝 Critique: What works", "The image is clear."))


def _another_heading(g):
    g[IM].append(g[CO].pop())


CHANGES = [_kind, _words, _words_past_those_shown, _passage, _no_passage, _time,
           _can_be_dismissed, _source, _order, _one_gone, _one_more_out_of_sight, _last_gone,
           _first_under_a_heading, _another_heading]


@pytest.mark.parametrize("change", CHANGES, ids=lambda c: c.__name__[1:])
def test_each_input_changed_draws_the_list_again_once(alone, built, change):
    before = drawn(alone.view)
    change(alone.ce.given)
    if change is _words_past_those_shown:                # only its end is another
        alone.view.refresh()
        before = drawn(alone.view)
        alone.ce.given[CR][0].text += " more"
        built.clear()
    alone.view.refresh()
    assert built.total == len(labels(alone.view))
    now = drawn(alone.view)
    assert now != before and now == afresh(alone.view)
    built.clear()
    alone.view.refresh()
    assert built.total == 0 and drawn(alone.view) == now


def test_the_theme_the_font_and_the_kinds_words_are_inputs(app, alone, built,  # noqa: F811
                                                           monkeypatch):
    from PyQt6.QtGui import QFont
    from src.ui import theme
    view, light = alone.view, drawn(alone.view)
    monkeypatch.setattr(theme, "_active_name", theme.NOCTURNE_NAME)
    view.refresh()
    assert built.total and drawn(view) != light and drawn(view) == afresh(view)
    monkeypatch.setattr(theme, "_active_name", theme.LIGHT_NAME)
    view.refresh()
    assert drawn(view) == light
    built.clear()
    font = app.font()
    try:
        app.setFont(QFont(font.family(), font.pointSize() + 3))
        view.refresh()
        assert built.total
    finally:
        app.setFont(font)
    view.refresh()
    built.clear()
    alone.ce.given[CO].clear()                           # an empty heading has words of the kind's
    view.refresh()
    built.clear()
    p = WriterProject(name="Night Shift")
    pk.set_current(p)
    view.refresh()
    assert built.total == 0                              # a Novel, as with nothing open
    pk.set_kind(p, "podcast")
    view.refresh()
    assert built.total and drawn(view) == afresh(view)
    assert any("on this episode" in w.text() for w in labels(view))


def test_midnight_is_an_input(alone, built, monkeypatch):
    noon = datetime.now().replace(hour=14, minute=5, second=0, microsecond=0)

    class Clock(datetime):
        at = noon

        @classmethod
        def now(cls, tz=None):
            return cls.at
    monkeypatch.setattr(fs, "datetime", Clock)
    alone.ce.given[CR][0].when = noon.isoformat()
    alone.view.refresh()
    assert "today 14:05" in cards(alone.view)[1].text()
    built.clear()
    Clock.at = noon + timedelta(hours=3)
    alone.view.refresh()
    assert built.total == 0                              # the same day
    Clock.at = noon + timedelta(hours=12)
    alone.view.refresh()
    text = cards(alone.view)[1].text()
    assert built.total and "today" not in text and f"{noon.day} {noon:%b}" in text


def test_not_sure_means_built(alone, built, monkeypatch):
    from src.ui import feedback_stamp
    monkeypatch.setattr(feedback_stamp, "of", lambda found: None)
    for _ in range(2):
        built.clear()
        alone.view.refresh()
        assert built.total == len(labels(alone.view))


def test_a_list_left_half_built_is_built_again(alone, monkeypatch):
    real, left = fs.SourcesView._label, [3]

    def fails(self, item, n):
        left[0] -= 1
        if left[0] == 0:
            raise RuntimeError("half way")
        return real(self, item, n)
    monkeypatch.setattr(fs.SourcesView, "_label", fails)
    was, alone.ce.given[CR][0].text = alone.ce.given[CR][0].text, "Another."
    alone.view.refresh()
    assert len(cards(alone.view)) < fs.MAX_SHOWN
    alone.ce.given[CR][0].text = was                     # as it last stood whole
    alone.view.refresh()
    assert drawn(alone.view) == afresh(alone.view)


# ── What a click on a kept card does ───────────────────────────────────

def test_a_kept_cards_links_act_on_the_new_items(alone, built, monkeypatch):
    """The cards stay; the items behind them are the ones read last."""
    went, opened, gone = [], [], []
    monkeypatch.setattr(fs, "go_to", lambda ce, passage, offset=-1:
                        went.append((passage, offset)) or True)
    monkeypatch.setattr(fs, "open_source", lambda ce, item: opened.append(item) or "")
    monkeypatch.setattr(fs, "dismiss_item", lambda item, key="": gone.append(item) or False)
    for g in (alone.ce.given, new := _found()):
        g[CR][4].dismiss = ("session", {"id": id(g)}, "c:issues:0")
    alone.view.refresh()
    built.clear()
    for n, item in enumerate(new[CR]):
        item.offset, item.ref = 1000 + n, ("check", f"new {n}")      # neither is on the card
    alone.ce.given = new
    alone.view.refresh()
    assert built.total == 0
    card = next(w for w in cards(alone.view) if "“very 4”" in w.text())
    n = fs.SOURCES.index(CR) and 1 + 4                   # one card of the Companion's before it
    for what in ("go", "open", "dismiss"):
        assert f"href='{what}:{n}'" in card.text()
        card.linkActivated.emit(f"{what}:{n}")
    assert went == [("very 4", 1004)]
    assert opened[0] is new[CR][4] and gone[0] is new[CR][4]
    more = labels(alone.view)[-2]
    assert "5 more" in more.text()
    more.linkActivated.emit(f"more:{CR}")
    assert opened[1] is new[CR][0]


def test_every_card_names_its_own_item(alone):
    for _ in range(2):
        for n, (card, item) in enumerate(zip(cards(alone.view), alone.view.items, strict=True)):
            assert card.accessibleDescription() == item.text and f"open:{n}'" in card.text()
        del alone.ce.given[CR][2]
        alone.view.refresh()


def test_the_line_of_words_goes_at_each_reading(alone, built):
    alone.view._say("That passage is no longer in the chapter.")
    alone.view.refresh()
    assert built.total == 0 and alone.view.status.isHidden()


def test_a_kept_cards_links_answer_the_keyboard(app, alone, built, monkeypatch):  # noqa: F811
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    opened = []
    monkeypatch.setattr(fs, "go_to", lambda ce, passage, offset=-1: opened.append("go") or True)
    monkeypatch.setattr(fs, "open_source", lambda ce, item: opened.append(item) or "")
    alone.view.refresh()
    assert built.total == 0
    alone.view.activateWindow()
    for n, tabs in ((1, 1), (2, 2)):                     # a card's first link, another's second
        card = cards(alone.view)[n]
        card.setFocus(Qt.FocusReason.TabFocusReason)
        app.processEvents()
        for _ in range(tabs):
            QTest.keyClick(card, Qt.Key.Key_Tab)
        QTest.keyClick(card, Qt.Key.Key_Return)
    assert opened == ["go", alone.view.items[2]]


# ── Heights ────────────────────────────────────────────────────────────

def test_a_cards_height_is_forgotten_when_its_words_or_looks_change(app):  # noqa: F811
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel
    item = Item(CR, "Repeated words", "She counted the boats twice. " * 4, "boats")
    view = fs.SourcesView(SimpleNamespace())
    kept, plain = view._label(item, 0), QLabel()
    plain.setWordWrap(True)
    plain.setTextFormat(Qt.TextFormat.RichText)
    plain.setTextInteractionFlags(kept.textInteractionFlags())
    plain.setText(kept.text())
    plain.setStyleSheet(kept.styleSheet())

    def same():
        for width in (200, 420, 600, 200):
            assert kept.heightForWidth(width) == plain.heightForWidth(width)
        return kept.heightForWidth(420)
    for w in (plain, kept):
        w.ensurePolished()                               # so that no event of its own comes later
    heights = [same()]
    for change in (lambda w: w.setText(w.text() + "<div>One more line.</div>"),
                   lambda w: w.setStyleSheet("QLabel { font-size: 19px; }"),
                   lambda w: w.setStyleSheet("QLabel { font-size: 19px; padding: 30px; }"),
                   lambda w: w.setTextFormat(Qt.TextFormat.PlainText),
                   lambda w: w.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)):
        for w in (plain, kept):
            change(w)
            w.ensurePolished()
        heights.append(same())
    assert len(set(heights)) >= 5
    view.deleteLater()


def test_qt_is_asked_once_for_each_card_and_width(app, tmp_path):  # noqa: F811
    from PyQt6.QtWidgets import QLabel
    p = _project(tmp_path)
    w = _editor(app, p)
    ce = w.current_chapter_editor
    given = _found()
    ce.feedback_sources.show_items(given)
    mine = set(same_ones(labels(ce.feedback_sources)))
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(fs, "collect", lambda _ce: given)
        with count_calls(QLabel, "heightForWidth",
                         key=lambda label, width: f"{same_ones([label])[0]} {width}") as asked:
            for _ in range(3):
                ce._show_right_panel(ce.feedback_widget)
                _settle(app)
                ce._show_right_panel(ce.planner_widget)
                _settle(app)
    ours = {k: n for k, n in asked.by_key.items() if int(k.split()[0]) in mine}
    assert ours and max(ours.values()) == 1
    _done(app, w)


GEOMETRY = """
import json, os, sys
sys.path[:0] = [sys.argv[1], sys.argv[1] + "/tests"]
from PyQt6.QtWidgets import QApplication, QLabel, QScrollArea
app = QApplication([])
from src.ui import feedback_sources as fs
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
from test_feedback_shown_again import _found, labels, same_ones
fs.collect = lambda ce: given
given = _found()
for n, item in enumerate(given[fs.CRITIQUE]):
    item.text += " The boats came in one by one and nobody counted them." * (n % 9)
    if n % 4 == 0:
        item.dismiss = ("session", {}, "v:0")

class Plain(QLabel):                              # as every card was before
    def __init__(self, text):
        super().__init__(text)
        self.setWordWrap(True)

def shown(width):
    area = QScrollArea()
    area.setWidgetResizable(True)
    view = fs.SourcesView(None)
    area.setWidget(view)
    area.resize(width, 700)
    area.show()
    settle()
    return area, view

def settle():
    for _ in range(6):
        app.processEvents()

def places(view):
    return [[w.mapTo(view, w.rect().topLeft()).y(), w.width(), w.height()] for w in labels(view)]

out = {}
area, kept = shown(420)
first = same_ones(labels(kept))
real = fs.KeptWords
for width in (420, 600, 420, 600):                # narrower and wider, hidden and shown
    area.hide(); area.resize(width, 700); area.show(); settle()
    fs.KeptWords = Plain
    other, fresh = shown(width)
    fs.KeptWords = real
    assert type(labels(fresh)[0]) is Plain
    out.setdefault(str(width), []).append(places(kept) == places(fresh) and len(places(kept)))
    other.hide()
out["kept"] = same_ones(labels(kept)) == first
out["tall"] = len({h for _y, _w, h in places(kept)})
out["ratio"] = area.devicePixelRatioF()
print(json.dumps(out), flush=True)
os._exit(0)
"""


@pytest.mark.parametrize("scale", ["1", "1.5"])
@pytest.mark.parametrize("name", ["light", "nocturne"])
def test_each_card_is_where_and_as_tall_as_in_a_list_of_plain_labels(tmp_path, name, scale):
    (tmp_path / "settings").mkdir()
    env = dict(os.environ, WRITINGAID_THEME=name, QT_SCALE_FACTOR=scale, HOME=str(tmp_path),
               WRITINGAID_SCRATCH_SETTINGS=str(tmp_path / "settings"))
    out = subprocess.run([sys.executable, "-c", GEOMETRY, str(ROOT)], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=240)
    assert out.returncode == 0, out.stderr[-2500:]
    got = json.loads(out.stdout.strip().splitlines()[-1])
    many = 1 + fs.MAX_SHOWN + 1 + 1                      # a note, the checks', "more", an empty one
    assert got["420"] == got["600"] == [many, many]
    assert got["kept"] and got["tall"] > 4 and got["ratio"] == float(scale)


# ── In the panel ───────────────────────────────────────────────────────

@pytest.fixture
def panel(app, tmp_path, built):  # noqa: F811
    """A chapter with something under each heading, Feedback not shown yet."""
    p = _project(tmp_path)
    _store_readiness(p, "m1", TEXT)
    _store_history(p, "The Storm")
    w = _editor(app, p)
    ce = w.current_chapter_editor
    ce._show_right_panel(ce.planner_widget)
    ce.companion.panel.set_notes([Note("pov", "The point of view slips.", 2, "It was very, very"),
                                  Note("voice", "Formal for Mara.", 0, "Mara watched")])
    fs.remember_improve(_Window(p, ce.chapter, "Mara watched the boats.",
                                [_Version("Mara counted the boats.", why="Shows it.")]), 0)
    _settle(app)
    built.clear()
    yield SimpleNamespace(app=app, p=p, w=w, ce=ce, view=ce.feedback_sources, built=built,
                          notes=ce.companion.panel)
    _done(app, w)


def _show(panel) -> None:
    panel.ce._show_right_panel(panel.ce.feedback_widget)
    _settle(panel.app)


def _leave(panel) -> None:
    panel.ce._show_right_panel(panel.ce.planner_widget)      # E.4: the Companion is in this tab
    _settle(panel.app)


def _texts(panel) -> List[str]:
    return [w.accessibleDescription() for w in cards(panel.view)]


def test_first_each_card_once_and_again_none(panel):
    _show(panel)
    assert panel.built.total == len(labels(panel.view)) >= 6
    _wait(panel.app, 0.4)                                # the second reading comes after 150 ms
    assert panel.built.total == len(labels(panel.view))
    _leave(panel)
    panel.built.clear()
    with count_calls(fs, "collect") as read:
        _show(panel)
        _wait(panel.app, 1.0)
    assert read.total >= 1 and panel.built.total == 0     # read afresh, and nothing to build
    assert drawn(panel.view) == afresh(panel.view)


def test_a_note_dismissed_in_the_companion_goes(panel):
    """E.4: the note is in the Companion's own section, above the cards, and
    not listed again among them."""
    _show(panel)
    said = lambda: [panel.notes.notes_list.item(i).text()
                    for i in range(panel.notes.notes_list.count())]
    assert panel.notes.notes_list.isVisible() and any("point of view slips" in t for t in said())
    assert not any("point of view slips" in t for t in _texts(panel))
    panel.notes.notes_list.setCurrentRow(0)
    panel.notes._dismiss_note()
    assert not any("point of view slips" in t for t in said())
    assert drawn(panel.view) == afresh(panel.view)


def test_a_note_that_comes_while_the_tab_is_in_view_shows(panel):
    _show(panel)
    _wait(panel.app, 0.3)
    panel.built.clear()
    with count_calls(fs, "collect") as read:
        panel.notes.set_notes([Note("plot", "Where is Tobin?", 1, "")])
        _wait(panel.app, 0.3)
    assert "Where is Tobin?" in panel.notes.notes_list.item(0).text()
    assert panel.notes.notes_list.isVisible()            # E.4: in the same tab, above the cards,
    assert panel.built.total == read.total == 0          # which are neither read nor drawn again
    assert drawn(panel.view) == afresh(panel.view)


def test_an_item_dismissed_here_goes_at_once(panel):
    _show(panel)
    n = next(i for i, x in enumerate(panel.view.items) if x.text == "It tells the cold.")
    cards(panel.view)[n].linkActivated.emit(f"dismiss:{n}")
    assert "It tells the cold." not in _texts(panel)
    assert drawn(panel.view) == afresh(panel.view)


def test_an_edit_that_takes_the_passage_away_shows(panel):
    _show(panel)
    assert "It tells the cold." in _texts(panel)
    _leave(panel)
    ed = panel.ce.editor
    at = ed.toPlainText().index("Mara watched the boats.")
    cursor = ed.textCursor()
    cursor.setPosition(at)
    cursor.setPosition(at + 4, cursor.MoveMode.KeepAnchor)
    cursor.insertText("Nobody")
    _show(panel)
    assert "It tells the cold." not in _texts(panel)      # its passage is gone
    assert any("text has changed since" in w.text() for w in cards(panel.view))
    assert drawn(panel.view) == afresh(panel.view)


def test_a_new_report_and_a_check_run_again_show(panel):
    from src.data import critique_history as chist
    _show(panel)
    _leave(panel)
    chist.history_path(panel.p).write_text(json.dumps({"k": [
        {"timestamp": "2026-11-28T09:00:00", "chapters": {"The Storm": {"reports": {
            "pacing": {"major": ["The ending hurries."], "minor": []}}}}}]}))
    _show(panel)
    assert "The ending hurries." in _texts(panel) and "The middle stalls." not in _texts(panel)
    _leave(panel)
    rs.update(panel.p, lambda d: d.setdefault("dismissed", {}).update({"rep:very": 1}))
    _show(panel)
    assert not any(t.startswith("“very, very”") for t in _texts(panel))
    assert drawn(panel.view) == afresh(panel.view)


def test_go_to_after_the_words_moved_goes_to_where_they_are(panel):
    """A check run again finds the same words in another place: the cards say
    the same and stay, and Go to must not use the old place."""
    text = "Nothing was very, very cold. " + TEXT
    panel.ce.editor.setPlainText(text)
    _store_readiness(panel.p, "m1", text)                # the first "very, very"
    _show(panel)
    _leave(panel)
    panel.built.clear()
    second = text.index("very, very", text.index("very, very") + 5)

    def moved(data):
        for ms in data["manuscripts"].values():
            item = ms["chapters"]["m1"]["results"]["repetition"]["items"][0]
            item["start"], item["end"] = second, second + 10
    rs.update(panel.p, moved)
    _show(panel)
    assert panel.built.total == 0
    n = next(i for i, x in enumerate(panel.view.items) if x.text.startswith("“very, very”"))
    cards(panel.view)[n].linkActivated.emit(f"go:{n}")
    assert panel.ce.editor.textCursor().selectionStart() == second


def test_another_chapter_has_its_own_list(panel):
    _show(panel)
    first = _texts(panel)
    panel.w.open_chapter("m2")
    _settle(panel.app)
    ce = panel.w.current_chapter_editor
    ce._show_right_panel(ce.feedback_widget)
    _settle(panel.app)
    other = ce.feedback_sources
    assert other is not panel.view
    now = [w.accessibleDescription() for w in cards(other)]
    assert now != first and not any(t.startswith("“very, very”") for t in now)
    assert drawn(other) == afresh(other)


def test_an_unreadable_results_file_shows_what_is_left(panel):
    _show(panel)
    assert any(t.startswith("“very, very”") for t in _texts(panel))
    _leave(panel)
    rs.readiness_path(panel.p).write_text("{not json")
    _show(panel)
    assert not any(t.startswith("“very, very”") for t in _texts(panel))
    assert "The middle stalls." in _texts(panel)           # the reports have a file of their own
    assert drawn(panel.view) == afresh(panel.view)
    assert rs.readiness_path(panel.p).read_text() == "{not json"


# ── The Readers heading under them ─────────────────────────────────────

def _reader_notes() -> Dict[str, Any]:
    def note(i, **more):
        return dict({"id": f"n{i}", "kind": "comment", "reader": ("Ana", "Ben")[i % 2],
                     "text": f"Note {i}: nobody counts the boats.", "when": "2026-11-20T10:00:00",
                     "dismissed": False, "state": "", "place": "words", "quote": "Mara watched",
                     "offset": TEXT.index("Mara watched")}, **more)
    change = note(1, kind="change", before="very, very cold", after="cold", quote="")
    return {"format_version": 1, "imports": [], "manuscripts": {"main": {
        "chapters": {"m1": {"notes": [note(0), change, note(2, place="page", page=4)]}},
        "notes": [note(9, place="", kind="note", page=7)]}}}


@pytest.fixture
def readers(app, tmp_path, monkeypatch):  # noqa: F811
    """The Readers heading with three notes on the chapter and one on none."""
    from src.ui import readers_ui as ru
    before = pk.current()
    p = _project(tmp_path)
    data = _reader_notes()
    monkeypatch.setattr(ru.rn, "read", lambda project: data)
    ce = SimpleNamespace(project=p, chapter=p.manuscript.chapters[0], editor=SimpleNamespace(
        toPlainText=lambda: TEXT))
    view = ru.ReadersView(ce)
    view.resize(420, 900)
    view.show()
    app.processEvents()
    part = data["manuscripts"]["main"]
    with count_calls(ru, "KeptWords") as built:
        yield SimpleNamespace(view=view, p=p, data=data, here=part["chapters"]["m1"]["notes"],
                              whole=part["notes"], built=built, ru=ru, ce=ce)
    view.hide()
    view.deleteLater()
    pk.set_current(before)


def _readers_drawn(view) -> List[Any]:
    return [(w.text(), w.toolTip(), w.accessibleName(), w.accessibleDescription(),
             w.styleSheet(), w.font().toString()) for w in view._items]


def _readers_afresh(readers) -> List[Any]:
    new = readers.ru.ReadersView(readers.ce)
    new.refresh()
    got = _readers_drawn(new)
    new.deleteLater()
    return got


def test_readers_notes_are_kept_while_they_say_the_same(readers):
    first = same_ones(readers.view._items)
    assert len(first) == 5                               # three, a heading, one
    readers.here[0]["offset"] = 99                       # where its words were: not on the card
    readers.view.refresh()
    assert readers.built.total == 0 and same_ones(readers.view._items) == first
    assert readers.view.shown[0]["offset"] == 99          # a click reads the new one
    assert _readers_drawn(readers.view) == _readers_afresh(readers)


@pytest.mark.parametrize("field, value, which", [
    ("reader", "Dee", 0), ("kind", "note", 0), ("text", "Another.", 0), ("quote", "the boats", 0),
    ("state", "accepted", 0), ("when", "2026-11-19T10:00:00", 0), ("place", "chapter", 0),
    ("before", "very cold", 1), ("after", "freezing", 1), ("page", 5, 2), ("dismissed", True, 0)])
def test_each_input_of_a_readers_note_draws_them_again(readers, field, value, which):
    before = _readers_drawn(readers.view)
    readers.here[which][field] = value
    readers.view.refresh()
    assert readers.built.total
    now = _readers_drawn(readers.view)
    assert now != before and now == _readers_afresh(readers)


def test_readers_kind_theme_font_midnight_and_many(app, readers, monkeypatch):  # noqa: F811
    from PyQt6.QtGui import QFont
    from src.ui import theme
    view, built = readers.view, readers.built
    readers.here.extend(dict(readers.here[0], id=f"m{i}") for i in range(readers.ru.MAX_SHOWN))
    view.refresh()
    assert any("and 3 more" in row[0] for row in _readers_drawn(view))
    assert len(view.shown) == readers.ru.MAX_SHOWN + 1
    assert view.shown[-1] is readers.whole[0] and f"dismiss:{readers.ru.MAX_SHOWN}'" in \
        view._items[-1].text()                           # its link is its own place
    readers.here.append(dict(readers.here[0], id="last"))
    view.refresh()
    assert _readers_drawn(view) == _readers_afresh(readers)        # "and 4 more"
    built.clear()
    monkeypatch.setattr(theme, "_active_name", theme.NOCTURNE_NAME)
    view.refresh()
    assert built.total
    built.clear()
    font = app.font()
    try:
        app.setFont(QFont(font.family(), font.pointSize() + 3))
        view.refresh()
        assert built.total
    finally:
        app.setFont(font)
    view.refresh()
    built.clear()
    pk.set_kind(readers.p, "podcast")
    view.refresh()
    assert built.total and any("on this episode" in row[0] for row in _readers_drawn(view))
    assert _readers_drawn(view) == _readers_afresh(readers)
    built.clear()
    monkeypatch.setattr(fs, "when_words", lambda iso: "today 10:00")       # the day itself
    view.refresh()
    assert built.total and "today 10:00" in view._items[0].text()


def test_no_notes_and_then_the_same_notes_again(readers):
    """A heading hidden for want of notes must not come back with links that
    act on nothing."""
    kept = readers.data.pop("manuscripts")
    readers.view.refresh()
    assert readers.view.section.isHidden() and readers.view.shown == []
    readers.data["manuscripts"] = kept
    readers.view.refresh()
    assert not readers.view.section.isHidden() and len(readers.view.shown) == 4


def test_the_old_name_of_kept_words_is_the_same_class():
    from src.ui.kept_words import KeptWords
    from src.ui.plot.kept_words import KeptWords as old
    assert old is KeptWords is fs.KeptWords
