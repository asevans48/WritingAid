"""LF.9: a first-time walk (docs/publishing/write_made_plain.md).

It stands for a writer on the first day. Ten first things are each found in
one place on Write, under a plain name, at most three presses from the line or
from the panel's tab; and no two entries drawn on Write are the same thing.
**A new entry on Write has to pass this file.** When it fails, take the second
way in off the screen or give the entry its own words. A pair goes in ``MEANT``
only when the two really are different things, with the reason.

Two entries are the same when they have the same words, are the same action,
open the same menu or press the same button; and an entry must not press a
button that is drawn as well. Read as drawn: menus are filled as they open
(``aboutToShow``), and a button that is built and hidden is not there. The
right-click menu and the menu bar are not counted. Entries with other words
that call one function with other arguments are other things (the six reports).
"""

from __future__ import annotations

import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, NamedTuple, Tuple

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_layout_capabilities as tlc  # noqa: E402
from test_layout_capabilities import app, lc  # noqa: E402,F401

from PyQt6.QtCore import QEvent  # noqa: E402
from PyQt6.QtWidgets import (  # noqa: E402
    QAbstractButton, QComboBox, QInputDialog, QLabel, QTabBar, QTabWidget)

import harness_main_buttons  # noqa: E402  (scripts/, on the path since test_layout_capabilities)

from src.models import project_kind as pk  # noqa: E402
from src.ui import background, kind_words, panel_tabs  # noqa: E402
from src.ui.chat_widget import ChatWidget  # noqa: E402
from src.ui.kind_words import kid, kids  # noqa: E402

KINDS = ("novel", "podcast")
TEXT = "\n".join(["Mara ran to the pier. She did not answer. It was cold. " * 3] * 3)
LINE, PREVIEW, PLANNER, FEEDBACK, CHAT = "the line", "Preview", "Planner", "Feedback", "Chat"
PANEL = (PREVIEW, PLANNER, FEEDBACK, CHAT)


# ── One window, with a novel and a podcast in it ───────────────────────

@pytest.fixture(scope="module")
def window(app):  # noqa: F811
    """The main window the other window tests use, once for the file."""
    patch = pytest.MonkeyPatch()
    made = tlc.main_window.__wrapped__(app, patch)
    win = next(made)
    win.chat_widget.message_sent.disconnect()              # nothing is answered here
    yield win
    next(made, None)
    patch.undo()


@pytest.fixture(scope="module", params=KINDS)
def kind(request):
    return request.param


@pytest.fixture
def write(app, window, kind, tmp_path):  # noqa: F811
    """Write with a part of that kind open in a project made for the test,
    some words in it, nothing planned and nothing asked."""
    p = lc.open_sample(window, tmp_path / "hybrid")
    pk.set_current(p)                                      # (each test starts with none)
    scope = None if kind == "novel" else next(
        s.id for s in p.subprojects if pk.kind_of(p, s.id) == kind)
    lc.open_part(window, scope)
    kind_words.refresh(window)
    ce = window.manuscript_editor.current_chapter_editor
    ce.editor.setPlainText(TEXT)
    at = ce.editor.textCursor()
    at.movePosition(at.MoveOperation.End)                  # not the first paragraph: no scene starts there
    ce.editor.setTextCursor(at)
    _settle(app)
    return ce


def _settle(app, n=6):  # noqa: F811
    for _ in range(n):
        app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)  # what the running app would have let go
    app.processEvents()


# ── Reading Write as it is drawn ───────────────────────────────────────

class Entry(NamedTuple):
    place: str
    path: Tuple[str, ...]          # the words of each press, from the line or the panel's tab
    can: bool                      # it can be chosen
    act: int = 0                   # the action's address, 0 for a button, a link or a choice
    menu: int = 0                  # the menu it opens
    stands: int = 0                # the button it presses
    button: int = 0                # the button it is, or what holds the link, tab or choice


def _said(text: Any) -> str:
    """Words without an icon, for comparing; a mark with no words, as it is."""
    return lc._plain(text) or lc.words(text)


def _opened(menu):
    """A menu's entries as the writer sees it open."""
    menu.aboutToShow.emit()
    if kind_words.active():
        kind_words.relabel_menu(menu)                      # done as it is shown, in the app
    return [a for a in menu.actions() if not a.isSeparator() and a.isVisible() and lc.words(a.text())]


def _behind(place, menu, before):
    out = []
    for a in _opened(menu):
        path = (*before, lc.words(a.text()))
        out.append(Entry(place, path, a.isEnabled(), lc._addr(a), lc._addr(a.menu()),
                         lc._addr(a.property("standsFor"))))
        if a.menu() is not None:
            out += _behind(place, a.menu(), path)
    return out


def _drawn(place, root):
    """Every entry drawn on ``root``: buttons and their menus, links in the
    app's sentences, rows of tabs, and the choices of a chooser."""
    out = []
    for b in kids(root, QAbstractButton):
        if b.isVisible() and lc._said(b):
            menu = lc._menu_of(b)
            out.append(Entry(place, (lc._said(b),), b.isEnabled(), 0, lc._addr(menu), 0, lc._addr(b)))
            if menu is not None:
                out += _behind(place, menu, (lc._said(b),))
    for label in kids(root, QLabel):
        if label.isVisible():
            out += [Entry(place, (lc.words(x),), True, button=lc._addr(label))
                    for x in re.findall(r"<a [^>]*>(.*?)</a>", label.text())]
    for bar in kids(root, QTabBar):
        if bar.isVisible():
            out += [Entry(place, (bar.tabText(i),), bar.isTabEnabled(i), button=lc._addr(bar))
                    for i in range(bar.count())]
    for box in kids(root, QComboBox):
        if box.isVisible() and place != LINE:              # the line's are fonts and styles
            out += [Entry(place, (box.itemText(i),), True, button=lc._addr(box)) for i in range(box.count())]
    return out


def _page(ce, place):
    return {LINE: ce.write_ribbon, PREVIEW: ce.preview_tab, PLANNER: ce.planner_widget,
            FEEDBACK: ce.feedback_widget, CHAT: ce.chat_page}[place]


def _go(app, ce, place):  # noqa: F811
    """Put a place in front as the writer would: the line is there; Feedback by
    the line's button; the rest by the panel's tab."""
    if place == FEEDBACK:
        ce.write_ribbon.line.buttons["Feedback"].click()
    elif place != LINE:
        if not ce.side_panel_open():
            ce.toggle_planner_btn.click()
        assert panel_tabs.show(ce.right_panel, place)
    _settle(app)
    assert _page(ce, place).isVisible(), place
    return _page(ce, place)


def _once(entries, now):
    """What is drawn on every view of a tab, once: as it is ``now``. A menu read
    again is filled again, and Qt may give an older entry's address away."""
    known = {(e.path, e.button) for e in now}
    return now + [e for e in entries if (e.path, e.button) not in known]


def _everything(app, ce):  # noqa: F811
    """Every entry on Write: the line, the panel's tabs and all four of them,
    with the Planner's five tabs and Feedback's three views each in front."""
    out = _drawn(LINE, _go(app, ce, LINE))
    for place in PANEL:
        page, mine = _go(app, ce, place), []
        if place == PLANNER:
            tabs = kid(page, QTabWidget)
            for i in reversed(range(tabs.count())):        # ends on Events
                tabs.setCurrentIndex(i)
                _settle(app)
                mine = _once(mine, _drawn(place, page))
        elif place == FEEDBACK:
            views = ce.companion.panel.views
            for i in (2, 1, 0):
                views.show(i, remember=False)
                _settle(app)
                mine = _once(mine, _drawn(place, page))
        else:
            mine = _drawn(place, page)
        out += mine
    bar = ce.right_panel.tabBar()
    out += [Entry("the panel's tabs", (bar.tabText(i),), True) for i in range(bar.count())]
    return out


def _press(app, ce, place, path):  # noqa: F811
    """Go there and press each of ``path``, as the writer would."""
    page = _go(app, ce, place)
    b = next(b for b in kids(page, QAbstractButton)
             if b.isVisible() and _said(lc._said(b)) == _said(path[0]))
    if len(path) == 1:
        assert b.isEnabled()
        return b.click()
    menu = lc._menu_of(b)
    for n, words in enumerate(path[1:], 2):
        act = next(a for a in _opened(menu) if _said(a.text()) == _said(words))
        assert act.isEnabled(), words
        if n == len(path):
            return act.trigger()
        menu = act.menu()


# ── Ten first things ───────────────────────────────────────────────────

def _count(monkeypatch, owner, name, answer=None):
    calls = []
    monkeypatch.setattr(owner, name, lambda *a, **k: (calls.append(a), answer)[1])
    return calls


def _bold(ce, mp):
    at = ce.editor.textCursor()
    at.select(at.SelectionType.BlockUnderCursor)
    ce.editor.setTextCursor(at)
    marks = ce.editor.toPlainText().count("**")            # bold is written as **words** in the text
    return lambda: ce.editor.toPlainText().count("**") == marks + 2


def _improve(ce, mp):
    from src.ui import improve
    calls = _count(mp, improve, "rephrase")
    ce.editor.selectAll()
    return lambda: len(calls) == 1


def _spelling(ce, mp):
    calls = _count(mp, ce, "_set_check_enabled")
    return lambda: [c[0] for c in calls] == ["spell"]


def _hear(ce, mp):
    from src.ui import listen_mark
    calls = _count(mp, listen_mark, "on_read_aloud_click", True)
    return lambda: len(calls) == 1


def _scene(ce, mp):
    from src.ui import write_ribbon
    calls = _count(mp, write_ribbon, "_toggle_scene")
    return lambda: len(calls) == 1


def _version(ce, mp):
    calls = _count(mp, QInputDialog, "getText", ("", False))
    return lambda: [c[1] for c in calls] == ["Save a version"]


def _feedback(ce, mp):
    calls, card = [], ce.companion.panel.queue
    card.find_requested.connect(lambda: calls.append(1))
    return lambda: calls == [1]


def _plot(ce, mp):
    from src.ui import review_cards
    calls = _count(mp, review_cards, "analyze")
    return lambda: [c[1] for c in calls] == ["plot"]


def _plan(ce, mp):
    from src.ui import planner_outline
    calls = _count(mp, planner_outline, "add_clicked")
    return lambda: len(calls) == 1


def _ask(ce, mp):
    chat, calls = kid(ce.chat_page, ChatWidget), []
    chat.message_sent.connect(lambda words, *_rest: calls.append(words))
    assert chat.input_field.isVisibleTo(ce.chat_page)
    chat.input_field.setText("Why did she not answer?")
    return lambda: calls == ["Why did she not answer?"]


#: The thing, where it is, the words of each press there (a podcast's where
#: they differ), and what shows that it was done once.
THINGS = {
    "make this bold": (LINE, ("B",), None, _bold),
    "mend this sentence": (LINE, ("Improve",), None, _improve),
    "check my spelling": (LINE, ("Checks", "Spelling"), None, _spelling),
    "hear it": (LINE, ("Read aloud",), None, _hear),
    "put in a scene break": (LINE, ("Insert", "Scene break here"), None, _scene),
    "save a version": (LINE, ("Draft", "Chapter", "Save a version"),
                       ("Draft", "Episode", "Save a version"), _version),
    "get feedback": (FEEDBACK, ("Get feedback on this chapter",), ("Get feedback on this episode",),
                     _feedback),
    "get one report": (FEEDBACK, ("More reports", "Reports", "Plot & pacing"), None, _plot),
    "plan the chapter": (PLANNER, ("+ Add an event",), None, _plan),
    "ask a question": (CHAT, ("Send",), None, _ask),
}
MOST = 3


@pytest.mark.parametrize("thing", THINGS)
def test_a_first_thing_is_in_one_place_and_works(app, write, kind, thing, monkeypatch):  # noqa: F811
    place, path, podcasts, ready = THINGS[thing]
    path = podcasts if kind == "podcast" and podcasts else path
    want = tuple(_said(x) for x in path)
    there = [(e.place, tuple(_said(x) for x in e.path)) for e in _everything(app, write)
             if e.can and _said(e.path[-1]) == want[-1]]
    assert there == [(place, want)]
    assert len(path) <= MOST
    done = ready(write, monkeypatch)
    _press(app, write, place, path)
    _settle(app)
    assert done()
    background.wait_all(20000)
    _settle(app)


# ── No two entries are the same ────────────────────────────────────────

#: Lists of the writer's own people and marks: an entry is called by its list
#: as well ("Interview ▸ Host"), since the same person is rightly in each.
LISTS = ("test an emotion", "interview", "speaker", "cue list")

#: On each finding of a list, for that finding: compared once.
EACH = ("go to", "open in the critique")

BOTH = KINDS
#: Entries that have the same words and are meant to: the words, the kinds they
#: are met in, each place, and why they are not one thing.
MEANT = (
    ("more", BOTH, [(CHAT, "more"), (PLANNER, "more")],
     "each tab's own menu for the rest of its tools; only one of the two is in view at a time"),
    ("add", BOTH, [(FEEDBACK, "add")] * 3 + [(PLANNER, "+ add")],
     "From readers' adds a note, Story memory's a fact, Your style sheet's a rule, each beside its own "
     "list; To do's adds a thing to do"),
    ("all", BOTH, [(FEEDBACK, "all"), (FEEDBACK, "all")],
     "▾ all opens every section and ▸ all shuts them"),
    ("feedback", BOTH, [(LINE, "feedback"), ("the panel's tabs", "feedback")],
     "the line's button opens the panel at that tab: the plan's one way in, and the tab it leads to"),
    ("reports", BOTH, [(FEEDBACK, "more reports ▸ reports"), (FEEDBACK, "reports")],
     "the menu asks for a report; the view of that name is where its answer is read"),
    ("this chapter", ("novel",), [(CHAT, "this chapter"), (FEEDBACK, "this chapter")],
     "a view of Feedback, and what Chat is asked to help with"),
    ("this episode", ("podcast",), [(CHAT, "this episode"), (FEEDBACK, "this episode")],
     "the same two, in a podcast's words"),
    ("your style sheet", BOTH, [(FEEDBACK, "your style sheet"),
                                (LINE, "checks ▸ style checks ▸ your style sheet")],
     "the list itself, and whether the page is checked against it"),
    ("outline from the text", BOTH, [(PLANNER, "outline from the text")] * 2,
     "the empty list's sentence names the button under it, and the name presses it; it goes with "
     "the first event (question LF.9 (a))"),
    ("listen and mark", ("podcast",), [(FEEDBACK, "listen and mark"), (LINE, "read aloud ▸ listen and mark")],
     "a script is reviewed by ear, so its Feedback says to listen first, with links that do it, until "
     "feedback is asked for (F.5; question LF.9 (b))"),
    ("note", ("podcast",), [(LINE, "insert ▸ cue or speaker ▸ note"), (PLANNER, "+ note")],
     "a cue in the script, and a note in the Planner"),
    ("delete", BOTH, [(CHAT, "more ▸ delete")] + [(FEEDBACK, "delete")] * 2,
     "this chat; the line chosen in Story memory; the line chosen in Your style sheet"),
    ("keep suggestion", BOTH, [(FEEDBACK, "keep suggestion")] * 2,
     "the line chosen in Story memory, and in Your style sheet"),
    ("×", BOTH, [(FEEDBACK, "×"), (PLANNER, "×")], "on a reader's note and on an event: takes that one off"),
)


def _at(entry):
    return " ▸ ".join(lc.words(x).casefold() if not lc._plain(x) or x.startswith("+") else lc._plain(x)
                      for x in entry.path)


def _called(entry):
    said = [_said(x) for x in entry.path]
    for n, words in enumerate(said[:-1]):
        if words in LISTS:
            return " ▸ ".join(said[n:])
    return said[-1]


def _same_words(entries):
    met = defaultdict(list)
    for e in entries:
        words, at = _called(e), (e.place, _at(e))
        if words not in EACH or at not in met[words]:
            met[words].append(at)
    return {words: sorted(places) for words, places in met.items() if len(places) > 1}


def _in_use(app, ce):  # noqa: F811
    """Feedback asked for, an event, a reader's note, every section open."""
    _press(app, ce, FEEDBACK, (next(p for p in ("Get feedback on this chapter", "Get feedback on this episode")
                                    if ce.companion.panel.queue.find_btn.text() == p),))
    background.wait_all(20000)
    _press(app, ce, PLANNER, ("+ Add an event",))
    _press(app, ce, FEEDBACK, ("Add", "Type a note…"))
    for section in ce.companion.panel.sections.values():
        section.set_open(True)
    _settle(app)


def test_no_two_entries_have_the_same_words(app, write, kind):  # noqa: F811
    """As a part opens, and once it is in use. Equal, not only within: an
    exception that is no longer needed comes out of the list."""
    met = _same_words(_everything(app, write))
    _in_use(app, write)
    met.update(_same_words(_everything(app, write)))
    assert met == {words: sorted(places) for words, kinds, places, _why in MEANT if kind in kinds}


def test_no_two_entries_do_the_same_thing(app, write):  # noqa: F811
    """The same action, menu or button behind two entries, or an entry that
    presses a button drawn as well."""
    for ready in (lambda: None, lambda: _in_use(app, write)):
        ready()
        every = _everything(app, write)
        for of in ("act", "menu", "stands"):
            met = defaultdict(list)
            for e in every:
                if getattr(e, of) and e.can:
                    met[getattr(e, of)].append((e.place, e.path))
            assert not [x for x in met.values() if len(x) > 1], of
        drawn = {e.button for e in every if e.button}
        assert not [(e.place, e.path) for e in every if e.stands in drawn]


def test_a_second_way_in_is_seen(app, write):  # noqa: F811
    """The walk fails for what it is there to catch: a second entry with the
    same words, and one with other words that presses the same button."""
    menu = write.write_ribbon.line.menus["Checks"]
    again = menu.addAction("+ Add an event")
    try:
        assert "add an event" in _same_words(_everything(app, write))
        again.setProperty("standsFor", write.planner_widget.add_event_btn)
        again.setText("Something else")
        every = _everything(app, write)
        assert "add an event" not in _same_words(every)
        assert [e.path for e in every if e.stands in {x.button for x in every if x.button}] == \
            [("Checks", "Something else")]
    finally:
        menu.removeAction(again)
        again.deleteLater()


# ── One coloured button in each ────────────────────────────────────────

@pytest.mark.parametrize("place, words", [
    (LINE, "improve"), (PLANNER, "add an event"), (FEEDBACK, "get feedback on this"), (CHAT, "send")])
def test_no_more_than_one_coloured_button_in_each(app, write, place, words):  # noqa: F811
    """The line has none today (Improve is a plain button); if one, Improve."""
    page = _go(app, write, place)
    coloured = [_said(b.text()) for b in kids(page, QAbstractButton)
                if b.isVisible() and harness_main_buttons.is_coloured(b)]
    assert len(coloured) == 1 or (place == LINE and not coloured)
    assert all(c.startswith(words) for c in coloured)
