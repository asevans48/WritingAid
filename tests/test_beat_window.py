"""A.23b (4 Dec): the beat window and choosing a beat. No model."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import beat_choice as bc  # noqa: E402
from src.ai import draft_engine as de  # noqa: E402
from src.ai.draft_checks import Finding  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def V(text, fixes=0, distance=float("nan"), flat=0):
    found = [Finding("x", "fix") for _ in range(fixes)] + [Finding("flat", "note", "s")
                                                         for _ in range(flat)]
    return de.Version(text, found, distance)


ONE = "First of one.\n\nSecond of one, a longer paragraph here."
TWO = "First of two.\n\nSecond of two, another paragraph of words."


def test_rank_by_fixes_then_voice_then_flat():
    a, b, c, d = V("a", 1, 0.5), V("b", 0, 1.3), V("c", 0, 0.9, flat=2), V("d", 0, 0.9)
    assert [v.text for v in bc.rank([a, b, c, d])] == ["d", "c", "b", "a"]
    assert bc.rank([V("x"), V("y", 0, 2.0)])[0].text == "y"     # unmeasured goes last


def _win(app, versions=(ONE, TWO), measure=None, typed=None):
    from src.ui.beat_window import BeatWindow
    w = BeatWindow()
    w.resize(1000, 640)
    w.show_beat(2, 7, "She finds the ledger", [V(t) for t in versions],
                measure=measure or (lambda t: bc.Bar(words=len(t.split()), planned=450)),
                on_typing=(lambda b, t: typed.append(t)) if typed is not None else None)
    return w


def test_taking_text_and_undo(app):
    w = _win(app)
    assert w.text() == ONE                                     # starts as the best
    w.editor.selectAll()
    w.editor.textCursor().removeSelectedText()
    w.editor.setPlainText("")
    w.show_version(1)
    w.use_all()
    assert w.text() == TWO
    w.use_paragraph(0)
    assert w.text() == TWO + "\n\nFirst of two."
    w.editor.undo()
    assert w.text() == TWO
    w.show_version(0)
    cur = w.version_view.textCursor()
    doc = w.version_view.document()
    found = doc.find("Second of one")
    cur.setPosition(found.selectionStart())
    cur.setPosition(found.selectionEnd(), cur.MoveMode.KeepAnchor)
    w.version_view.setTextCursor(cur)
    w.add_selected()
    assert w.text().endswith("Second of one")
    w.editor.undo()
    assert w.text() == TWO
    w.close()


def test_the_bar_follows_the_right_hand_text(app, tmp_path):
    from test_draft_engine import _ready, _engine, Writer
    p, ch, store, s = _ready(tmp_path)
    s.lines = {"b3": ["He was sold, and he knew it."]}
    eng = _engine(p, ch, store, s, Writer())
    eng.running.after(0, eng.beats, "David lay in the dark of the hold.", eng.names)
    eng.running.after(1, eng.beats, "Mr. Riach dressed his head and went away.", eng.names)

    def measure(text):
        return bc.bar(text, eng.check(2, text), beat=eng._beat(2))
    back = "Mr. Riach came back at once and sat by him in the brig Covenant. " * 3
    b = measure(back)
    assert len(b.continuity) >= 1 and b.lines_of == 1 and b.lines_in == 0
    assert "Continuity" in b.line() and "Your lines 0 of 1" in b.line()
    good = ("David lay alone in the brig Covenant and thought it over. He was sold, and he knew it. "
            * 3)
    b2 = measure(good)
    assert b2.lines_in == 1 and len(b2.continuity) < len(b.continuity)
    # The payoff delivered early: on beat 1 the payoff's words run ahead.
    eng.beats[2]["outcome"] = "David learns the brig is bound for the Carolinas"
    early = bc.bar("He learns the brig is bound for the Carolinas.", eng.check(0, "He learns "
                   "the brig is bound for the Carolinas."), beat=eng._beat(0))
    assert any(f.kind == "runs_ahead" for f in early.plot)
    # The window's bar is recounted from the right-hand text.
    w = _win(app, measure=measure)
    w.editor.setPlainText(back)
    w.recount()
    assert w.bar_buttons["continuity"].text().startswith("Continuity")
    assert not w.bar_buttons["continuity"].property("quiet")
    w.editor.setPlainText(good)
    w.recount()
    assert "Your lines 1 of 1" in w.bar_buttons["lines"].text()
    w.close()


def test_accept_records_the_prose_and_where_each_paragraph_came_from(tmp_path):
    from src.ai import draft_session as ds
    p = dp.build(tmp_path)
    s = ds.Sessions(p.project_path).start(p, p.manuscript.chapters[6])
    rec = bc.accept(s, 2, ONE, ONE, [ONE, TWO])
    assert rec["how"] == "chosen" and all(x["source"] == "model" for x in rec["provenance"])
    mixed = "First of one.\n\nSecond of two, another paragraph of words."
    rec = bc.accept(s, 2, mixed, ONE, [ONE, TWO])
    assert rec["how"] == "assembled" and [x["version"] for x in rec["provenance"]] == [0, 1]
    edited = ("First of one.\n\nSecond of one, a longer paragraph here and more.")
    rec = bc.accept(s, 2, edited, ONE, [ONE, TWO])
    assert rec["provenance"][1]["source"] == "changed" and rec["how"] == "edited"
    mine = "First of one.\n\nThe tide had turned before any of us spoke of it."
    rec = bc.accept(s, 2, mine, ONE, [ONE, TWO])
    assert rec["provenance"][1]["source"] == "writer" and rec["started_from"] == ONE
    assert [d["beat"] for d in s.drafts] == [2]


def test_closing_and_reopening_keeps_the_right_hand_text(app, tmp_path):
    from src.ai import draft_session as ds
    p = dp.build(tmp_path)
    s = ds.Sessions(p.project_path).start(p, p.manuscript.chapters[6])
    w = _win(app)
    w.on_typing = lambda b, t: bc.keep_typing(s, b, t)
    w.editor.setPlainText("My own start.")
    w.close()
    assert bc.typed(s, 2) == "My own start."
    w2 = _win(app)
    w2.show_beat(2, 7, "x", [V(ONE)], start=bc.typed(s, 2))
    assert w2.text() == "My own start."
    w2.close()


def test_with_no_window_nothing_is_chosen():
    shown = []
    waiter = bc.Waiter(lambda b, vs: shown.append(b), should_stop=lambda: True, poll=0.01)
    assert waiter.choose(0, [V(ONE)]) == ("", "")
    assert shown == [0]


def test_the_waiter_hands_over_what_is_accepted():
    import threading
    waiter = bc.Waiter(lambda b, vs: threading.Timer(0.05, waiter.accepted,
                                                     ("Mine.", "written")).start(), poll=0.01)
    assert waiter.choose(0, [V(ONE)]) == ("Mine.", "written")
    waiter.choose_for_me("Best.")
    assert waiter.choose(1, [V("b", 1), V("a")]) == ("a", "app")


def test_narrow_becomes_tabs_and_shorter_words(app):
    w = _win(app)
    w.show()
    w.resize(1000, 600)
    app.processEvents()
    assert not w.narrow and w.split.isVisibleTo(w)
    w.resize(760, 560)
    app.processEvents()
    assert w.narrow and w.tabs.count() == 2
    assert [w.tabs.tabText(i) for i in range(2)] == ["Version", "Your beat"]
    w.measure = lambda t: bc.Bar(words=3, planned=450, continuity=[Finding("fact", "fix")])
    w.recount()
    assert w.bar_buttons["continuity"].text() == "Facts 1"
    w.use_all()
    assert w.said.text() == "Added to your beat."
    w.resize(1000, 600)
    app.processEvents()
    assert not w.narrow
    w.close()


def test_accept_emits_and_waits(app):
    w = _win(app)
    got = []
    w.accepted.connect(lambda b, t: got.append((b, t)))
    w.accept()
    assert got == [(2, ONE)] and not w.accept_btn.isEnabled()
    assert "Writing beat 4" in w.said.text()
    w.close()
