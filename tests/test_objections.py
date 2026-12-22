"""Z.7: a reader who disagrees (``src/ai/objections.py``,
``src/ui/objections_ui.py``, the Tests tab's call lines).

Written first; run in Z.18 (phase Z: built first, tested after). Copies of
the projects saved before phase Z; invented text; fake models only."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BASELINE = ROOT / "docs" / "publishing" / "fits_baseline.json"

from src.ai import character_prompts as cp  # noqa: E402
from src.ai import character_tests as ct  # noqa: E402
from src.ai import objections as ob  # noqa: E402
from src.data import part_forms as pf  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402

TEXT = ("The town should keep its library open. It costs less than the new car park.\n\n"
        "Some say the internet has made libraries useless. But a third of the town has no "
        "broadband at home, and the library is where they go online.\n\n"
        "Close it and we lose the one warm public room in the high street.")

GOOD = """OBJECTION: The council cannot afford it this year.
ANSWERED: yes
WHERE: It costs less than the new car park.
OBJECTION: People read on their phones now.
ANSWERED: partly
WHERE: But a third of the town has no broadband at home, and the library is where they go online.
OBJECTION: Other towns closed theirs and nobody minded.
ANSWERED: no
WHERE: none
OBJECTION: A fourth one.
ANSWERED: no
WHERE: none"""


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _part(tmp_path, form="op_ed"):
    shutil.copytree(BEFORE_Z / "journalism", tmp_path / "journalism")
    p = WriterProject.load_project(str(next((tmp_path / "journalism").glob("*.writerproj"))))
    ch = p.find_chapter("c1")
    ch.content = TEXT
    pf.set_form(p, "c1", form)
    return p, ch


class Says:
    def __init__(self, reply):
        self.reply, self.prompts, self.systems = reply, [], []
        self.model_name = "fake-reader"

    def generate_text(self, prompt, system_prompt=None, **kw):
        self.prompts.append(prompt)
        self.systems.append(system_prompt or "")
        return self.reply


def _passage(text=TEXT):
    return cp.Passage(text, 0, False, "Keep it open")


# ── The reading ───────────────────────────────────────────────────────

def test_three_objections_with_their_answers_and_a_fourth_dropped():
    got = ob.parse(GOOD, TEXT)
    assert [i["answered"] for i in got["items"]] == ["yes", "partly", "no"]
    assert got["items"][0]["quote"] == "It costs less than the new car park."
    assert TEXT[got["items"][1]["start"]:got["items"][1]["end"]].startswith("But a third")
    assert got["extra"] == 1 and len(got["items"]) == ob.MOST


@pytest.mark.parametrize("reply", ["I think the piece is quite strong overall.", "",
                                   "OBJECTION: It costs too much.\nANSWE"])
def test_prose_an_empty_or_a_cut_reply_is_no_reading(tmp_path, reply):
    p, ch = _part(tmp_path)
    with pytest.raises(cp.Unreadable):
        ob.parse(reply, TEXT)
    with pytest.raises(cp.Unreadable):
        ob.model_objections(Says(reply), p, _passage(), ch)
    assert not [r for r in ct.stored(p, ch.id) if r.get("kind") == ob.KIND]


def test_a_quoted_sentence_not_in_the_text_is_dropped():
    reply = "OBJECTION: It costs too much.\nANSWERED: yes\nWHERE: The library pays for itself."
    got = ob.parse(reply, TEXT)
    item = got["items"][0]
    assert item["quote"] == "" and got["dropped"] == 1
    assert ob.words_for(item) == ob.NOT_IN_WORDS


def test_kept_per_model_the_second_run_takes_the_firsts_place_and_a_change_dates_it(tmp_path):
    p, ch = _part(tmp_path)
    first = ob.model_objections(Says(GOOD), p, _passage(), ch)
    assert ct.store(p, first)
    second = ob.model_objections(Says(GOOD), p, _passage(), ch)
    assert ct.store(p, second)
    mine = [r for r in ct.stored(p, ch.id) if r.get("kind") == ob.KIND]
    assert len(mine) == 1
    other = Says(GOOD)
    other.model_name = "another-reader"
    assert ct.store(p, ob.model_objections(other, p, _passage(), ch))
    assert len([r for r in ct.stored(p, ch.id) if r.get("kind") == ob.KIND]) == 2
    changed = TEXT.replace("library", "museum", 1)               # a word inside what it read
    assert ct.is_current(mine[0], TEXT) and not ct.is_current(mine[0], changed)


# ── Where it is offered ───────────────────────────────────────────────

@pytest.mark.parametrize("form,shown", [("op_ed", True), ("news", False), (None, False)])
def test_offered_for_the_forms_that_argue_only(tmp_path, form, shown):
    p, ch = _part(tmp_path, form)
    assert ob.offered(p, ch) is shown


@pytest.mark.parametrize("form", ["column", "essay"])
def test_offered_for_a_column_and_an_essay(tmp_path, form):
    shutil.copytree(BEFORE_Z / "editorial_series", tmp_path / "e")
    p = WriterProject.load_project(str(next((tmp_path / "e").glob("*.writerproj"))))
    ch = p.manuscript.chapters[0]
    pf.set_form(p, ch.id, form)
    assert ob.offered(p, ch)


def test_never_for_a_novel(tmp_path):
    p, ch = _part(tmp_path)
    pk.set_kind(p, "novel")
    assert not ob.offered(p, ch)


def test_the_entry_shows_and_hides_with_the_form(app, tmp_path):
    from PyQt6.QtWidgets import QMenu
    from src.ui import objections_ui
    p, ch = _part(tmp_path)
    menu = QMenu()
    ran = []
    act = objections_ui.add_entry(menu, lambda: ran.append(1))
    assert not act.isVisible()
    objections_ui.sync(act, p, ch)
    assert act.isVisible()
    pf.set_form(p, ch.id, "news")
    objections_ui.sync(act, p, ch)
    assert not act.isVisible()
    act.trigger()
    assert ran == [1]


def test_with_no_model_the_card_says_what_to_choose_and_sends_nothing(tmp_path):
    p, ch = _part(tmp_path)
    res = ct.plain_for(ct.OBJECTIONS, p, _passage(), ch)
    assert res["by"] == ct.NOTES_BY and "needs a model" in res["empty"]
    assert "Change…" in res["empty"]


# ── A note, never a flag ──────────────────────────────────────────────

def test_the_writers_answers_are_scored_only_and_never_a_flag_under_twenty(tmp_path):
    from src.data import answer_scores
    from src.data import check_outcomes as co
    p, ch = _part(tmp_path)
    res = ob.model_objections(Says(GOOD), p, _passage(), ch)
    check = ct.check_for(res)
    assert check == answer_scores.model_check("objections", res["model"])
    assert check.startswith(co.SCORED_ONLY)
    for _ in range(co.MIN_ANSWERS - 1):
        assert ct.answer(p, res, True)
    assert co.counts(p)[check]                                  # counted
    assert not answer_scores.model_is_issue(p, "objections", res["model"])   # still a note


def test_the_card_is_a_note_and_the_scorecard_is_not_touched(tmp_path):
    from src.data import readiness_state as rs
    p, ch = _part(tmp_path)
    before = {k: v for k, v in rs.view(p).items() if k != ct.KEY}
    res = ob.model_objections(Says(GOOD), p, _passage(), ch)
    ct.store(p, res)
    after = {k: v for k, v in rs.view(p).items() if k != ct.KEY}
    assert after == before                          # only the Tests tab's readings changed
    assert res["by"] == ct.MODEL and not res.get("issues")


# ── Private, and the size ─────────────────────────────────────────────

def test_nothing_private_is_in_the_request(tmp_path):
    from src.data import sources_store as store
    p, ch = _part(tmp_path)
    store.add(p, "Imogen Vale", "person", about="Councillor", on_record=False,
              reach="call 555-0199", notes="met at the Anchor bar")
    llm = Says(GOOD)
    ob.model_objections(llm, p, _passage(), ch)
    sent = "\n".join(llm.prompts + llm.systems)
    for word in ("555-0199", "Anchor bar", "Imogen Vale"):
        assert word not in sent
    assert llm.prompts[-1].rstrip().endswith(ob.FORMAT.splitlines()[-1])  # the format last,
    assert sent.count(ob.FORMAT.splitlines()[0]) == 1                        # once
    assert sent.count("OBJECTION: <") == 1


def test_the_kinds_block_carries_the_forms_sentence(tmp_path):
    p, ch = _part(tmp_path)
    llm = Says(GOOD)
    ob.model_objections(llm, p, _passage(), ch)
    assert pf.says(p, ch) in llm.prompts[0]


def test_the_sweep_has_the_request_and_nothing_is_added_to_the_baseline():
    from tests.fits import tasks
    assert "tests tab: objections" in tasks.TASKS
    assert json.loads(BASELINE.read_text(encoding="utf-8")) == {}


def test_a_late_reply_after_the_editor_closed_raises_nothing(app, tmp_path):
    from src.ui import tests_cards
    p, ch = _part(tmp_path)
    res = ob.model_objections(Says(GOOD), p, _passage(), ch)

    class Gone:
        project, chapter = p, ch

        def window(self):
            raise RuntimeError("wrapped C/C++ object has been deleted")
    tests_cards.add(Gone(), res)                    # the guard returns; nothing raised


@pytest.mark.parametrize("width", [420, 1024])
def test_the_card_wraps_at_narrow_widths(app, width):
    from PyQt6.QtWidgets import QLabel
    from src.ui import objections_ui

    class Panel:
        _tests_said = {}
    res = ob.parse(GOOD, TEXT)
    card = {"_id": "r1", "kind": ob.KIND, "by": ct.MODEL, "model": "m", "items": res["items"]}
    label = QLabel("<br>".join(objections_ui.lines(Panel(), card)))
    label.setWordWrap(True)
    assert label.minimumSizeHint().width() <= width
