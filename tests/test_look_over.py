"""Asked seldom, answered together: Look over replies (piece T.1c).

``asking`` (the waiting list: ``offer``, ``waiting``, ``pick``, ``kinds``),
``look_over`` (the link in the chat's row of chats and the box) and the
note taken in ``reply_feedback.under``.

Invented text only; no model. ``conftest`` keeps the ticks in a throwaway
store (off), the sampling log, the question's state and the waiting list
in temporary files.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from src.ai import asking, chat_sessions as cs
from src.ai.sampling import log, switches

ROOT = Path(__file__).resolve().parents[1]
DAY = 24 * 60 * 60

PLANTED = "The lighthouse keeper hid the brass key under the third step of the tower"
PROSE = (PLANTED + ". Nobody in the village knew, and the gulls kept the secret better than "
         "the harbourmaster ever could. When the storm came in from the west she climbed "
         "the stairs with a lantern and found the door already open, the key gone, and wet "
         "footprints leading down towards the rocks below the cliff.")
TITLE = "Quillon Marsh and the drowned bell"
NAME = "Ysolde Penhallow"


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


def _on(tuning=True, questions=False):
    switches._config().set(switches.TUNING, tuning)
    switches._config().set(switches.QUESTIONS, questions)


def _project(folder: Path, name="Invented"):
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    p = WriterProject(name=name, manuscript=Manuscript(title=name))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="One",
                                     content="Rain on the quay. Wenna counted lanterns.")]
    p.characters = [Character(id="ch1", name=NAME, character_type="minor")]
    folder.mkdir(parents=True, exist_ok=True)
    p.save_project(str(folder / f"{name}.writerproj"))
    return p


def _chats(project, n=3, words=PROSE, title=TITLE):
    """A saved chat with ``n`` replies; returns (Chats, chat)."""
    all_ = cs.Chats(project.project_path)
    c = all_.active
    c.title = title
    for k in range(n):
        c.shown.append({"sender": "You", "text": f"Question {k} about the tower?"})
        c.shown.append({"sender": "Assistant", "text": f"Reply {k}. {words}"})
    all_.save()
    return all_, c


def _offer(project, c, turn, gen, worth=None, today=True, task="general", now=None):
    text = c.shown[turn]["text"]
    return asking.offer("chat", gen, project,
                        {"chat": c.id, "turn": turn, "check": asking.check_of(text)},
                        words=len(text.split()), worth=worth, today=today, task=task, now=now)


def _fill(project, c, k=3):
    for i in range(k):
        assert _offer(project, c, 2 * i + 1, f"g{i}")


# ── 1. noting, and the link ───────────────────────────────────────────

def _mw(qapp, project, gen="g1"):
    from src.ui.chat_widget import ChatWidget
    chat = ChatWidget()
    chat.resize(420, 560)
    mw = NS(chat_widget=chat, _pending_mode="general", current_project=project,
            _chat_worker=NS(generation_id=gen, last_finish="stop"), _chat_history=[])
    chat._sessions_host = mw
    return mw


def _reply(qapp, mw, text=PROSE, gen="g1"):
    from src.ui import reply_feedback as rf
    mw._chat_worker.generation_id = gen
    mw.chat_widget.add_message("You", "Where is the key?")
    mw.chat_widget.add_message("Assistant", text)
    rf.under(mw, text, "Where is the key?")
    from src.ui import chat_sessions_ui
    chat_sessions_ui.after_reply(mw, text)
    for _ in range(3):
        qapp.processEvents()


def test_tuning_off_notes_nothing_and_the_chat_has_no_link(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    mw = _mw(qapp, proj)
    _reply(qapp, mw)
    assert not asking.waiting_path().exists()
    assert mw.chat_widget.look_over_link.isVisibleTo(mw.chat_widget) is False


def test_tuning_on_with_nothing_waiting_has_no_link_then_the_count(qapp, tmp_path):
    from src.ui import look_over
    proj = _project(tmp_path / "p")
    _on()
    mw = _mw(qapp, proj)
    assert look_over.update_link(mw) == 0
    assert not mw.chat_widget.look_over_link.isVisibleTo(mw.chat_widget)
    _reply(qapp, mw, gen="g1")
    _reply(qapp, mw, gen="g2")
    link = mw.chat_widget.look_over_link
    assert link.isVisibleTo(mw.chat_widget)
    assert "Look over replies (2)" in link.text() or "Look over (2)" in link.text()
    other = _project(tmp_path / "q", "Other")                # another project's count is its own
    mw.current_project = other
    mw._chats = None
    assert look_over.update_link(mw) == 0


def test_a_short_reply_or_one_with_its_own_answers_is_never_noted(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    mw = _mw(qapp, proj)
    _reply(qapp, mw, text="Under the third step.", gen="g1")
    _reply(qapp, mw, text=PROSE + " Shall I write the scene where she finds it?", gen="g2")
    assert asking.count(proj) == 0


def test_a_private_project_is_never_noted(qapp, tmp_path):
    from src.data import ratings_privacy
    proj = _project(tmp_path / "p")
    assert ratings_privacy.set_private(proj.project_path, True)
    _on()
    mw = _mw(qapp, proj, gen="g1")
    _reply(qapp, mw, gen="g1")                               # even were it given an id
    _all, c = _chats(proj, 1)
    assert not _offer(proj, c, 1, "g9")
    assert not asking.waiting_path().exists()


def test_nothing_is_put_under_a_reply_about_replies_waiting(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    mw = _mw(qapp, proj)
    for g in ("g1", "g2", "g3"):
        _reply(qapp, mw, gen=g)
    words = mw.chat_widget.chat_history.toPlainText()
    for w in ("Look over", "waiting", "How was this reply?"):
        assert w not in words


def test_the_list_holds_no_word_of_a_reply_no_title_and_no_name(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    _all, c = _chats(proj, 3)
    _fill(proj, c)
    raw = asking.waiting_path().read_text(encoding="utf-8")
    for w in ("lighthouse", "brass", "Quillon", "drowned", "Ysolde", "Penhallow", "Question",
              "Reply"):
        assert w not in raw
    rows = json.loads(raw)["waiting"]
    assert len(rows) == 3 and rows[0]["kind"] == "chat" and rows[0]["chat"] == c.id
    # a value with a space in it (words) is refused
    assert not asking.offer("chat", "g9", proj, {"chat": "a b", "turn": 1, "check": "x"},
                            words=60)


def test_forty_at_most_the_least_teaching_fall_off_and_thirty_days(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    _all, c = _chats(proj, 1)
    t = 1_000_000_000.0
    assert _offer(proj, c, 1, "low", worth=0.01, now=t)
    for i in range(asking.MOST_WAITING):
        assert _offer(proj, c, 1, f"g{i}", worth=0.5, now=t + i)
    ids = {r["id"] for r in asking.waiting(proj, now=t + 50, source=_all)}
    assert len(ids) == asking.MOST_WAITING and "low" not in ids
    later = t + (asking.KEEP_DAYS + 1) * DAY
    assert _offer(proj, c, 1, "new", now=later)
    assert {r["id"] for r in asking.waiting(proj, now=later, source=_all)} == {"new"}


def test_a_deleted_chats_replies_are_dropped_without_a_word(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 3)
    _fill(proj, c)
    assert asking.count(proj) == 3                           # read from the file
    all_.delete(c.id)
    all_.save()
    assert asking.count(proj) == 0
    assert json.loads(asking.waiting_path().read_text())["waiting"] == []


def test_an_unreadable_chats_file_drops_nothing(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 2)
    _fill(proj, c, 2)
    all_.path.write_text("{not json", encoding="utf-8")
    assert asking.count(proj) == 2


def test_pick_the_open_projects_only_three_of_a_kind_and_one_in_ten(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    other = _project(tmp_path / "q", "Other")
    _on()
    all_, c = _chats(proj, 12)
    _o, oc = _chats(other, 2)
    _offer(other, oc, 1, "elsewhere", worth=5.0)
    for i in range(5):                                       # five of one task, most teaching
        _offer(proj, c, 2 * i + 1, f"plot{i}", worth=1.0, today=False, task="plot")
    for i in range(5, 12):
        _offer(proj, c, 2 * i + 1, f"gen{i}", worth=0.3, task="general")
    got = asking.pick(proj, 6, source=all_)
    ids = [r["id"] for r in got]
    assert "elsewhere" not in ids
    assert sum(1 for i in ids if i.startswith("plot")) == 3
    # one in ten written with today's settings, even when trying ones teach more
    all_t, ct = _chats(_project(tmp_path / "r", "Third"), 12)
    proj3 = _project(tmp_path / "r", "Third")
    for i in range(11):
        _offer(proj3, ct, 2 * i + 1, f"try{i}", worth=1.0, today=False, task=f"t{i % 4}")
    _offer(proj3, ct, 23, "plain", worth=0.3, today=True, task="t9")
    got = asking.pick(proj3, 10, source=all_t)
    assert len(got) == 10 and "plain" in [r["id"] for r in got]


def test_pick_tops_up_when_only_one_kind_waits(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 6)
    for i in range(6):
        _offer(proj, c, 2 * i + 1, f"g{i}")
    assert len(asking.pick(proj, 10, source=all_)) == 6


def test_the_registry_holds_the_chat_kind_and_takes_another():
    k = asking.kinds()["chat"]
    assert [a[1] for a in k.answers] == ["Good", "Flat", "Rambling", "Repeats itself",
                                         "Off the point"]
    assert k.worth("good") == 1.0 and k.worth("flat") == -0.5
    asking.register(asking.Kind("test_kind", "Did that sound like them?",
                                (("like", "Like them", 1.0), ("unlike", "Not like them", -0.5)),
                                read=lambda e, s: asking.Text("q", "r")))
    try:
        assert asking.kinds()["test_kind"].label("unlike") == "Not like them"
    finally:
        asking.KINDS.pop("test_kind", None)


# ── 2. the box ────────────────────────────────────────────────────────

def _box(qapp, proj, all_):
    from src.ui import look_over
    box = look_over.LookOver(None, project=proj, source=all_)
    box.show()
    for _ in range(3):
        qapp.processEvents()
    return box


def _answers_in_log():
    if not log.log_path().exists():
        return []
    return [json.loads(ln) for ln in log.log_path().read_text().splitlines() if ln.strip()]


def test_an_answer_joins_its_episode_with_worth_label_and_looked_over(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 3)
    _fill(proj, c)
    box = _box(qapp, proj, all_)
    assert len(box.rows) == 3
    rows = {r.entry["id"]: r for r in box.rows}
    rows["g0"].choose("rambling")
    rows["g1"].choose("good")
    rows["g1"].choose("good")                                # a second click takes it back
    assert rows["g1"].answer == ""
    box.on_done()
    lines = _answers_in_log()
    assert len(lines) == 1
    assert lines[0]["generation"] == "g0"
    assert lines[0]["human"] == {"label": "rambling", "worth": -0.5, "where": "looked_over"}
    assert asking.count(proj) == 0                           # every row shown left the list


def test_these_were_all_fine_marks_only_the_unanswered_at_half_worth(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 3)
    _fill(proj, c)
    box = _box(qapp, proj, all_)
    rows = {r.entry["id"]: r for r in box.rows}
    rows["g2"].choose("flat")
    assert box.all_fine() == 2
    box.on_done()
    got = {ln["generation"]: ln["human"] for ln in _answers_in_log()}
    assert got["g2"] == {"label": "flat", "worth": -0.5, "where": "looked_over"}
    assert got["g0"] == {"label": "good", "worth": 0.5, "where": "looked_over",
                         "all_fine": True}
    assert got["g1"]["worth"] == 0.5


def test_done_with_nothing_answered_leaves_no_mark_anywhere(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 3)
    _fill(proj, c)
    before_state = asking.state_path().exists()
    box = _box(qapp, proj, all_)
    box.on_done()
    assert not log.log_path().exists()
    assert asking.state_path().exists() == before_state      # no question was asked
    assert asking.count(proj) == 0


def test_closing_the_box_is_done(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 2)
    _fill(proj, c, 2)
    box = _box(qapp, proj, all_)
    box.rows[0].choose("repeats")
    box.close()
    assert [ln["human"]["label"] for ln in _answers_in_log()] == ["repeats"]
    assert asking.count(proj) == 0


def test_ten_at_a_time_and_show_ten_more(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 14)
    for i in range(14):
        _offer(proj, c, 2 * i + 1, f"g{i}", task=f"t{i % 5}")
    box = _box(qapp, proj, all_)
    assert len(box.rows) == 10 and box.more_btn.isVisibleTo(box)
    assert box.show_more() == 4
    assert len(box.rows) == 14 and not box.more_btn.isVisibleTo(box)
    box.on_done()
    assert asking.count(proj) == 0


def test_the_search_hears_good_and_off_the_point_this_session(qapp, tmp_path, monkeypatch):
    from src.ai.retrieval import marks
    heard = []
    monkeypatch.setattr(marks, "reply", lambda rid: NS(id=rid) if rid == "found1" else None)
    monkeypatch.setattr(marks, "signal", lambda r, what, *a, **k: heard.append((r.id, what)))
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 1)
    text = c.shown[1]["text"]
    asking.offer("chat", "g0", proj, {"chat": c.id, "turn": 1, "check": asking.check_of(text)},
                 words=60, found="found1")
    box = _box(qapp, proj, all_)
    box.rows[0].choose("off_point")
    box.on_done()
    assert heard == [("found1", "question:off_the_point")]


def test_a_long_reply_is_elided_not_cut_and_show_all_opens_it(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    all_, c = _chats(proj, 1, words=PROSE * 4)
    _fill(proj, c, 1)
    box = _box(qapp, proj, all_)
    box.resize(500, 500)
    for _ in range(3):
        qapp.processEvents()
    row = box.rows[0]
    assert row.reply.is_cut()
    assert row.reply.text().endswith("…")
    assert len(row.reply.text().splitlines()) == 3
    assert row.show_all.isVisibleTo(box)
    row._toggle_all()
    qapp.processEvents()
    assert row.reply.text() == row.reply.full and "Show less" in row.show_all.text()
    box.on_done()


def test_delete_what_was_learned_empties_the_waiting_list(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    _on()
    _all, c = _chats(proj, 1)
    _fill(proj, c, 1)
    assert switches.has_learned()
    assert switches.forget()
    assert not asking.waiting_path().exists()


def test_a_novel_projects_file_is_unchanged_byte_for_byte(qapp, tmp_path):
    proj = _project(tmp_path / "p")
    before = Path(proj.project_path).read_bytes()
    _on()
    all_, c = _chats(proj, 3)
    side = sorted(p.name for p in Path(proj.project_path).parent.iterdir())
    chats_before = all_.path.read_bytes()
    _fill(proj, c)
    box = _box(qapp, proj, all_)
    box.rows[0].choose("good")
    box.on_done()
    assert Path(proj.project_path).read_bytes() == before
    assert all_.path.read_bytes() == chats_before
    assert sorted(p.name for p in Path(proj.project_path).parent.iterdir()) == side


def test_the_chat_panels_buttons_are_as_they_were(qapp, tmp_path):
    from PyQt6.QtWidgets import QAbstractButton

    def buttons(mw):
        return sorted(b.text() for b in mw.chat_widget.findChildren(QAbstractButton)
                      if b.isVisibleTo(mw.chat_widget))

    proj = _project(tmp_path / "p")
    off = _mw(qapp, proj)
    _reply(qapp, off, gen="g0")                              # tuning off: today's chat
    _on()
    on = _mw(qapp, proj)
    _reply(qapp, on, gen="g1")
    assert on.chat_widget.look_over_link.isVisibleTo(on.chat_widget)
    assert buttons(on) == buttons(off)                       # the link is a link, not a button


def test_no_new_module_imports_gymnasium():
    for name in ("src/ai/asking.py", "src/ui/look_over.py"):
        assert "gymnasium" not in (ROOT / name).read_text(encoding="utf-8")


# ── 3. fits ───────────────────────────────────────────────────────────

FIT = """
import json, os, sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import fonts, theme
fonts.apply(app)
theme.apply_palette(app)
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
from src.ai import asking
from src.ui import look_over
LONG = ("The keeper climbed the tower stairs with a lantern and found the door already open, "
        "the key gone, and wet footprints leading down towards the rocks. ") * 5
rows = []
class Src:
    unreadable = ""
src = Src()
entries = [{"id": f"g{i}", "kind": "chat", "worth": 1, "today": True, "task": "general"}
           for i in range(10)]
asking.pick = lambda project, n=10, exclude=(), source=None, now=None: [
    e for e in entries if e["id"] not in set(exclude)][:n]
asking.read = lambda e, s=None: asking.Text("Where does the Gull go at night when the tide "
                                             "turns and the lamps are doused?", LONG)
box = look_over.LookOver(None, project=None, source=src)
box.resize(min(box.width(), int(1024 / float(os.environ["QT_SCALE_FACTOR"]))),
           min(box.height(), int((600 - 60) / float(os.environ["QT_SCALE_FACTOR"]))))
box.show()
for _ in range(5):
    app.processEvents()
out = {"w": box.width(), "h": box.height(), "rows": len(box.rows),
       "hmax": box.area.horizontalScrollBar().maximum(), "buttons": [], "cut": []}
for b in (box.all_fine_btn, box.done_btn):
    r = b.mapTo(box, b.rect().bottomRight())
    out["buttons"].append([b.text(), r.x(), r.y(), b.width(), b.sizeHint().width()])
row = box.rows[0]
out["cut"] = [row.reply.is_cut(), row.reply.text().endswith("…"),
              row.links.width() <= box.area.viewport().width()]
print(json.dumps(out))
"""


@pytest.mark.parametrize("theme_name", ["light", "nocturne"])
@pytest.mark.parametrize("scale", ["1", "1.5"])
def test_the_box_fits_1024_by_600_and_150_percent_in_both_themes(theme_name, scale, tmp_path):
    env = dict(os.environ, WRITINGAID_THEME=theme_name, WRITINGAID_SCALE="compact",
               QT_QPA_PLATFORM="offscreen", QT_SCALE_FACTOR=scale, HOME=str(tmp_path))
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + FIT],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout.strip().splitlines()[-1])
    s = float(scale)
    assert got["w"] <= 1024 / s and got["h"] <= 600 / s, got
    assert got["rows"] == 10 and got["hmax"] == 0, got
    for words, right, bottom, width, hint in got["buttons"]:
        assert right <= got["w"] and bottom <= got["h"], got     # always reachable
        assert width >= hint - 1, got                            # words not cut
    assert got["cut"] == [True, True, True], got


LINK = """
import json
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from src.ui import fonts, theme
fonts.apply(app)
theme.apply_palette(app)
from src.ui.styles import get_modern_style
app.setStyleSheet(get_modern_style())
from src.ui.chat_widget import ChatWidget
from src.ui import look_over
out = []
for width in (280, 360, 520):
    chat = ChatWidget()
    chat.resize(width, 520)
    link = chat.look_over_link
    link.set_words(look_over.LINK.format(n=12), look_over.LINK_SHORT.format(n=12))
    link.setVisible(True)
    chat.show()
    for _ in range(5):
        app.processEvents()
    right = link.mapTo(chat, link.rect().topRight()).x()
    out.append([width, link.words(), right, chat.width(), link.height(),
                link.fontMetrics().height()])
from PyQt6.QtWidgets import QHBoxLayout, QWidget
host = QWidget()
row = QHBoxLayout(host)
row.setContentsMargins(0, 0, 0, 0)
link = look_over._ShortLink()
link.set_words(look_over.LINK.format(n=12), look_over.LINK_SHORT.format(n=12))
row.addWidget(link)
host.resize(link.minimumSizeHint().width() + 4, 40)
host.show()
for _ in range(5):
    app.processEvents()
out.append([0, link.words(), link.mapTo(host, link.rect().topRight()).x(), host.width(),
            link.height(), link.fontMetrics().height()])
print(json.dumps(out))
"""


@pytest.mark.parametrize("theme_name", ["light", "nocturne"])
@pytest.mark.parametrize("scale", ["1", "1.5"])
def test_the_link_shortens_before_it_wraps(theme_name, scale, tmp_path):
    env = dict(os.environ, WRITINGAID_THEME=theme_name, WRITINGAID_SCALE="compact",
               QT_QPA_PLATFORM="offscreen", QT_SCALE_FACTOR=scale, HOME=str(tmp_path))
    out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, '.')\n" + LINK],
                         cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout.strip().splitlines()[-1])
    for width, words, right, chat_w, h, line in got:
        assert right <= chat_w, got                              # never off the side
        assert h < 2 * line + 4, got                             # one line, not wrapped
    assert got[-1][1] == "Look over (12)", got                  # short before it wraps
    assert got[-2][1] == "Look over replies (12)", got
