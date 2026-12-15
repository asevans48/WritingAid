"""The search tuned from the writer's word (piece X.8): ``retrieval.tune``,
the Preview's *Put back* line and Settings' *What the app finds*.

Made-up logs and invented projects only; no model. ``conftest`` sends the
log to a temporary file, the tick and the choice to a throwaway store, and
forgets whatever was learned between tests.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

from src.ai import retrieval
from src.ai.retrieval import index, marks, tune
from tests.test_retrieval_marks import _project

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs" / "publishing" / "retrieval_baseline.json"


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def proj(tmp_path):
    p = _project(tmp_path / "proj")
    yield p
    index.forget(p)


def _find(p, task="chat", text="Wenna and the Oyster Guild at the copper ledger"):
    return retrieval.find(p, task, retrieval.build(task, message=text, project=p))


def _snap(f):
    return ([(i.id, i.text, round(i.score, 9), {k: round(v, 9) for k, v in i.parts.items()},
              i.why, i.group, i.rank) for i in f.items], dict(f.left_out), f.used, f.room)


# ── made-up logs ───────────────────────────────────────────────────────

KINDS = ["character", "place", "chapter_content", "plot_event", "faction"]


def _reply(i, task="chat", n=6, rng=None, tuned=False):
    rng = rng or random.Random(i)
    items = []
    for r in range(1, n + 1):
        k = KINDS[(i + r) % len(KINDS)]
        items.append({"kind": k, "rank": r,
                      "parts": {"words": round(rng.random() * 0.3, 4), "bm25": round(rng.random(), 4),
                                "name": rng.choice([0, 0, 0.5, 1]), "kind": 1.0, "near": 1.0,
                                "variety_rank": r, "score": 0.5},
                      "tokens": rng.choice([60, 150, 300, 600]), "neighbour": ""})
    line = {"v": 1, "reply": f"r{i}", "when": i, "task": task, "tier": "large",
            "scope_kind": "novel", "query": {"names": 1, "terms": 3}, "items": items, "marks": []}
    if tuned:
        line["tuning"] = {"on": True}
    return line


def _mark(i, rank, kind, what, **extra):
    return {"v": 1, "reply": f"r{i}", "when": i, "mark": what, "rank": rank, "kind": kind,
            "weight": 1.0, **extra}


def sensible(n_marks=300, task="chat", start=0, tuned=False, useful=("character",),
             not_for=("chapter_content",)):
    """A writer who finds characters useful in the chat and chapter pieces
    not for it, consistently."""
    lines, c, i = [], 0, start
    while c < n_marks:
        rp = _reply(i, task, tuned=tuned)
        lines.append(rp)
        for it in rp["items"]:
            if c >= n_marks:
                break
            if it["kind"] in useful:
                lines.append(_mark(i, it["rank"], it["kind"], marks.USEFUL))
                c += 1
            elif it["kind"] in not_for:
                lines.append(_mark(i, it["rank"], it["kind"], marks.NOT_FOR))
                c += 1
        i += 1
    return lines


def noise(n_marks=150, task="chat", seed=7):
    """Marks with nothing to learn: Useful or Not for this at random."""
    rng = random.Random(seed)
    lines, c, i = [], 0, 0
    while c < n_marks:
        rp = _reply(i, task)
        lines.append(rp)
        for it in rp["items"][:3]:
            lines.append(_mark(i, it["rank"], it["kind"],
                               rng.choice([marks.USEFUL, marks.NOT_FOR])))
            c += 1
        i += 1
    return lines


def _write(lines):
    p = marks.log_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        for row in lines:
            f.write(json.dumps(row) + "\n")


# ── no marks: exactly as built ─────────────────────────────────────────

def test_no_marks_every_task_is_identical_to_x6_item_for_item(proj):
    from src.ai.retrieval import tasks as tk
    queries = {"strengthen": None}
    for task in tk.ROWS:
        def run():
            if task in queries:
                q = retrieval.build(task, kind="faction", name="The Oyster Guild", project=proj)
            else:
                q = retrieval.build(task, message="Wenna and the Oyster Guild at the copper "
                                                  "ledger by the beacon", project=proj)
            return _snap(retrieval.find(proj, task, q))
        tune.BYPASS = True
        try:
            built = run()
        finally:
            tune.BYPASS = False
        assert run() == built, task                    # tick off
        marks.set_on(True)
        assert run() == built, task                    # tick on, As built, no log
        tune.set_state(tune.TUNED)
        assert run() == built, task                    # Tuned with nothing learned
        tune.FORCE = tune.Model(post=tune.new_posterior())
        assert run() == built, task
        tune.FORCE = None
        tune.set_state(tune.AS_BUILT)
        marks.set_on(False)


def test_no_marks_the_test_set_is_identical_case_for_case(tmp_path):
    from tests.fits.env import isolated
    from tests.retrieval.runners import measure

    def ranked(folder):
        with isolated(folder / "settings"):
            return [r.ranked for r in measure(folder / "bench").rows]
    tune.BYPASS = True
    try:
        built = ranked(tmp_path / "a")
    finally:
        tune.BYPASS = False
    tune.FORCE = tune.Model(post=tune.new_posterior())
    assert ranked(tmp_path / "b") == built


# ── level 1: at once, in this project ──────────────────────────────────

def _project_marks(p, not_for=(), should_find=()):
    data = {"v": 1, "not_for": [{"item": i, "task": t} for i, t in not_for],
            "should_find": [{"item": i, "names": list(n), "task": t} for i, n, t in should_find]}
    assert marks._save(p, data)


def test_not_for_this_leaves_the_item_out_of_that_task_only_and_put_back_restores_it(proj):
    before = _find(proj)
    gone = next(i for i in before.items if i.kind == "faction")
    _project_marks(proj, not_for=[(gone.id, "chat")])
    after = _find(proj)
    assert gone.id not in after.ids
    assert after.at_your_word == [{"item": gone.id, "kind": "faction", "name": gone.name,
                                   "what": "left out"}]
    assert after.left_out.get("not for this, at your word") == 1
    assert gone.id in _find(proj, "lookup").ids          # still found for another task
    assert tune.put_back(proj, "chat", gone.id, "left out")
    back = _find(proj)
    assert gone.id in back.ids and not back.at_your_word
    assert marks.project(proj)["not_for"] == []


def test_a_missing_item_is_first_only_when_its_names_are_in_the_query(proj):
    _project_marks(proj, should_find=[("plot_event:e1", ["Wenna Tregear"], "chat")])
    named = _find(proj, text="What does Wenna Tregear keep from the guild?")
    assert named.items[0].id == "plot_event:e1" and named.items[0].pinned
    assert {"item": "plot_event:e1", "kind": "plot_event", "name": "The beacon is lit",
            "what": "first"} in named.at_your_word
    other = _find(proj, text="Who rows past the drowned chapel with cockles?")
    assert not other.items or other.items[0].id != "plot_event:e1"
    assert not any(e["what"] == "first" for e in other.at_your_word)
    assert not any(i.pinned for i in _find(proj, "lookup", "Wenna Tregear and the guild").items)
    assert tune.put_back(proj, "chat", "plot_event:e1", "first")
    again = _find(proj, text="What does Wenna Tregear keep from the guild?")
    assert not again.items or not again.items[0].pinned


def test_a_project_without_marks_is_untouched_and_gets_no_file(proj):
    tune.BYPASS = True
    try:
        built = _snap(_find(proj))
    finally:
        tune.BYPASS = False
    assert _snap(_find(proj)) == built
    assert tune.plan(proj, "chat") is None
    assert not Path(proj.project_path).with_name("Invented.found.json").exists()


def test_level_one_works_with_the_tick_off(proj):
    assert not marks.on()
    gone = next(i for i in _find(proj).items if i.kind == "faction")
    _project_marks(proj, not_for=[(gone.id, "chat")])
    assert gone.id not in _find(proj).ids


def test_put_back_takes_the_mark_back_on_the_reply_it_was_made_on(proj):
    marks.set_on(True)
    f = _find(proj)
    r = marks.new_reply(proj, f)
    item = next(i for i in f.items if i.kind == "faction")
    assert marks.mark(r, item, marks.NOT_FOR) == marks.NOT_FOR
    assert tune.put_back(proj, "chat", item.id, "left out")
    assert not marks.not_for(proj, item.id, "chat")
    rows = [x for x in marks.read_log() if x.get("mark") == marks.NOT_FOR]
    assert rows[-1].get("taken_back") is True
    assert tune.model().marks == 0                       # nothing learned from a mark taken back


# ── level 2: learned corrections ───────────────────────────────────────

CHAR = {"kind": "character", "parts": {"bm25": 0.5, "words": 0.1}, "tokens": 150, "built": 3}
SCENE = {"kind": "chapter_content", "parts": {"bm25": 0.5, "words": 0.1}, "tokens": 150,
         "built": 3}


def test_three_marks_move_nothing():
    m = tune.model_from(sensible(3))
    assert m.marks == 3
    assert m.corrections("chat", [CHAR, SCENE]) == [0.0, 0.0]


def test_three_hundred_consistent_marks_move_the_marked_kind_up_and_never_past_the_cap():
    m = tune.model_from(sensible(300))
    up, down = m.corrections("chat", [CHAR, SCENE])
    assert up > 0 > down
    assert abs(up) <= tune.CAP and abs(down) <= tune.CAP
    rng = np.random.default_rng(0)
    for _ in range(200):
        it = {"kind": rng.choice(KINDS), "tokens": int(rng.integers(0, 900)),
              "built": int(rng.integers(1, 20)), "neighbour": rng.choice(["", "hop1", "hop2"]),
              "parts": {"bm25": float(rng.random()), "name": float(rng.choice([0, 0.5, 1]))}}
        assert abs(m.correction("chat", it)) <= tune.CAP


def test_through_the_search_the_marked_kind_rises_when_tuned(proj):
    text = "oyster beacon ledger river"
    tune.BYPASS = True
    try:
        built = _find(proj, text=text)
    finally:
        tune.BYPASS = False
    tune.FORCE = tune.model_from(sensible(300))         # characters Useful, chapter pieces not
    tuned = _find(proj, text=text)
    first = lambda f, kind: next(n for n, i in enumerate(f.items) if i.kind == kind)
    assert first(tuned, "character") < first(built, "character")
    assert first(tuned, "chapter_content") > first(built, "chapter_content")
    assert sorted(tuned.ids) == sorted(built.ids)       # the same items, another order
    assert tuned.tuning.get("on") is True


def test_a_meaning_part_that_is_missing_is_absent_not_zero():
    with_meaning = tune.features("chat", {"kind": "place", "parts": {"meaning": 0.0}})
    without = tune.features("chat", {"kind": "place", "parts": {}})
    at = tune.NAMES.index("meaning_present")
    assert with_meaning[at] == 1.0 and without[at] == 0.0


def test_another_features_version_means_no_corrections(tmp_path, monkeypatch):
    m = tune.model_from(sensible(300))
    path = tmp_path / "m.npz"
    m.save(path)
    assert tune.Model.load(path) is not None
    assert tune.Model.load(path).corrections("chat", [CHAR]) == m.corrections("chat", [CHAR])
    monkeypatch.setattr(tune, "FEATURES_VERSION", tune.FEATURES_VERSION + 1)
    assert tune.Model.load(path) is None


def test_about_sixty_features_each_named():
    assert 50 <= tune.D <= 70 and len(set(tune.NAMES)) == tune.D
    assert tune.features("chat", CHAR).shape == (tune.D,)


def test_the_model_is_brought_up_to_date_a_line_at_a_time():
    marks.set_on(True)
    lines = sensible(120)
    _write(lines[:60])
    first = tune.model()
    _write(lines[60:])
    second = tune.model()
    whole = tune.model_from(lines)
    assert second.marks == whole.marks > first.marks
    assert np.allclose(second.post.mean(), whole.post.mean())
    marks.forget_log()
    assert tune.model().marks == 0


# ── level 3: how much is found ─────────────────────────────────────────

def _events(seq, task="chat"):
    return [tune.Event(reply="r", task=task, what=w, rank=1, phi=np.zeros(tune.D), target=1.0,
                       weight=1.0, held=False, tuned=False) for w in seq]


def test_level_three_one_step_per_twenty_marks_never_outside_half_to_twice():
    wide = [marks.SHOULD_FIND] * 15 + [marks.NOT_FOR] * 5
    assert tune.room_factors(_events(wide[:19])) == {}
    assert tune.room_factors(_events(wide)) == {"chat": 1.1}
    assert tune.room_factors(_events(wide * 2)) == {"chat": 1.2}
    assert tune.room_factors(_events(wide * 40)) == {"chat": 2.0}
    narrow = [marks.NOT_FOR] * 15 + [marks.USEFUL] * 5
    assert tune.room_factors(_events(narrow * 40)) == {"chat": 0.5}
    even = [marks.SHOULD_FIND] * 9 + [marks.NOT_FOR] * 11
    assert tune.room_factors(_events(even * 5)) == {}
    m = tune.Model(post=None, factors={"chat": 0.6, "beat": 1.4})
    assert m.neighbours("chat") is False and m.neighbours("beat") is True
    assert m.neighbours("lookup") is None


def test_level_three_applies_to_the_room_only_when_tuned(proj):
    built = _find(proj)
    tune.FORCE = tune.Model(post=tune.new_posterior(), factors={"chat": 2.0})
    wide = _find(proj)
    assert wide.room == 2 * built.room
    assert wide.tuning == {"room": 2.0, "neighbours": True, "on": True}
    tune.FORCE = None
    marks.set_on(True)
    lines = []
    for b in range(5):
        lines += [_reply(b)] + [_mark(b, 0, "place", marks.SHOULD_FIND)] * 15 + \
            [_mark(b, 1, "x", marks.NOT_FOR)] * 5
    _write(lines)
    shadow = _find(proj)                                 # As built: nothing sent changes
    assert shadow.room == built.room and shadow.tuning == {"room": 1.5, "neighbours": True, "on": False}


# ── shadow ─────────────────────────────────────────────────────────────

def test_shadow_nothing_sent_changes_and_the_would_have_is_logged(proj):
    tune.BYPASS = True
    try:
        built = _snap(_find(proj))
    finally:
        tune.BYPASS = False
    marks.set_on(True)
    _write(sensible(300, useful=("chapter_content",), not_for=("faction", "character")))
    f = _find(proj)
    assert _snap(f) == built
    assert any(i.tune != 0 for i in f.items)
    marks.new_reply(proj, f)
    line = [x for x in marks.read_log() if x.get("reply") and isinstance(x.get("items"), list)][-1]
    assert any("would" in it for it in line["items"])
    assert "tuning" not in line or line["tuning"].get("on") is False


# ── the check ──────────────────────────────────────────────────────────

def test_the_check_refuses_under_a_hundred_marks():
    c = tune.check(sensible(90), testset=lambda m: (0.8, 0.8))
    assert c.marks == 90 and not c.allowed and "100 marks" in c.why


def test_the_check_refuses_when_the_interval_touches_zero():
    c = tune.check(noise(200), testset=lambda m: (0.8, 0.8))
    assert c.marks >= 100 and not c.allowed
    assert c.low <= 0


def test_the_check_refuses_when_the_test_set_falls_and_allows_otherwise():
    lines = sensible(300)
    c = tune.check(lines, testset=lambda m: (0.80, 0.78))
    assert c.low > 0 and not c.allowed and "test set" in c.why
    c = tune.check(lines, testset=lambda m: (0.80, 0.795))
    assert c.allowed and c.testset == (0.80, 0.795)
    assert not tune.check(lines).allowed                 # the test set not run yet


# ── back to As built by itself ─────────────────────────────────────────

def test_back_to_as_built_by_itself_on_a_run_of_bad_marks_said_once():
    marks.set_on(True)
    tune.set_state(tune.TUNED)
    built = sensible(200, not_for=())                     # as built: Useful only
    bad = sensible(60, start=1000, tuned=True, useful=(), not_for=KINDS)
    _write(built)
    tune.model()
    assert tune.state() == tune.TUNED
    _write(bad)
    tune.model()
    assert tune.state() == tune.AS_BUILT
    note = tune.note_once()
    assert "As built by itself" in note
    assert tune.note_once() == ""


# ── X.2's test set, tuned from a sensible log ──────────────────────────

def test_the_test_set_tuned_from_a_sensible_log_is_not_below_the_baseline(tmp_path):
    from tests.retrieval.writer_marks import log_from_test_set
    base = json.loads(BASELINE.read_text(encoding="utf-8"))["overall"]["ndcg@10"]
    lines = log_from_test_set(tmp_path)                  # a writer who agrees with the test set
    c = tune.check(lines, testset=tune.testset_in_process)
    before, after = c.testset
    assert before >= base - 0.01
    assert after >= base - 0.01, (before, after)
    assert c.marks >= tune.LEAST_MARKS and c.low > 0 and c.allowed, c


# ── the Preview's last line ────────────────────────────────────────────

def test_the_preview_lists_what_was_left_out_with_put_back(qapp, proj):
    from src.ui.found_rows import FoundView, PUT_BACK, WORD_HEAD
    marks.set_on(True)
    gone = next(i for i in _find(proj).items if i.kind == "faction")
    _project_marks(proj, not_for=[(gone.id, "chat")])
    f = _find(proj)
    r = marks.new_reply(proj, f)
    view = FoundView(r, proj)
    line = view.word_line
    assert line is not None and line.text().startswith(WORD_HEAD)
    assert "left out" in line.text() and PUT_BACK in line.text() and gone.name in line.text()
    line.linkActivated.emit("0")
    assert "put back" in line.text() and not marks.not_for(proj, gone.id, "chat")
    assert gone.id in _find(proj).ids
    assert FoundView(marks.new_reply(proj, _find(proj)), proj).word_line is None


# ── Settings: What the app finds ───────────────────────────────────────

def _settings_host(qapp, width=560):
    from PyQt6.QtWidgets import QFormLayout, QWidget
    from src.ui import found_settings
    host = QWidget()
    form = QFormLayout(host)
    dlg = NS(config={})
    found_settings.add(dlg, form)
    dlg.host = host
    host.resize(width, 400)
    return dlg


def test_settings_row_counts_the_marks_and_refuses_tuned_until_the_check_allows(qapp):
    from src.ui import found_settings
    marks.set_on(True)
    _write(sensible(40))
    dlg = _settings_host(qapp)
    combo = dlg.found_tuning_combo
    assert [combo.itemText(i) for i in range(combo.count())] == ["As built", "Tuned from my use"]
    assert combo.currentIndex() == 0
    assert "40 marks so far" in dlg.found_tuning_line.text()
    assert not combo.model().item(1).isEnabled()
    combo.setCurrentIndex(1)
    assert combo.currentIndex() == 0 and "cannot be chosen" in dlg.found_tuning_line.text()
    updates = {}
    found_settings.save(dlg, updates)
    assert tune.SETTING not in updates                    # written only when changed


def test_settings_row_allows_tuned_once_the_check_passes_and_saves_it(qapp, monkeypatch):
    from src.ui import found_settings
    marks.set_on(True)
    _write(sensible(300))
    monkeypatch.setattr(found_settings, "_testset_in_background", lambda dlg, lines: None)
    dlg = _settings_host(qapp)
    c = tune.check(marks.read_log(), testset=lambda m: (0.8, 0.8))
    dlg.found_tuning_check = c
    found_settings._allow_tuned(dlg, c.allowed)
    dlg.found_tuning_combo.setCurrentIndex(1)
    assert dlg.found_tuning_combo.currentIndex() == 1
    updates = {}
    found_settings.save(dlg, updates)
    assert updates[tune.SETTING] == tune.TUNED


def test_delete_what_was_learned_also_resets_levels_two_and_three(qapp, monkeypatch):
    from src.ui import found_settings
    marks.set_on(True)
    _write(sensible(300))
    tune.set_state(tune.TUNED)
    monkeypatch.setattr(found_settings, "ask", lambda parent: True)
    dlg = _settings_host(qapp)
    assert tune.model().marks == 300
    assert found_settings.forget(dlg)
    assert tune.state() == tune.AS_BUILT and tune.model().marks == 0
    assert dlg.found_tuning_combo.currentIndex() == 0


@pytest.mark.parametrize("width,scale", [(1024, 1.0), (1440, 1.0), (2560, 1.0), (1024, 1.5)])
def test_the_settings_row_fits_at_the_four_sizes(qapp, width, scale):
    from PyQt6.QtGui import QFont
    marks.set_on(True)
    _write(sensible(40))
    # Settings' content is about half the screen wide at 1024; at 150% text everything is larger.
    dlg = _settings_host(qapp, width=int(width * 0.5))
    host = dlg.host
    if scale != 1.0:
        f = QFont(host.font())
        f.setPointSizeF(f.pointSizeF() * scale)
        host.setFont(f)
    host.show()
    qapp.processEvents()
    combo, line = dlg.found_tuning_combo, dlg.found_tuning_line
    assert combo.geometry().right() <= host.width()
    assert combo.width() >= combo.minimumSizeHint().width()
    assert line.geometry().right() <= host.width()
    assert line.height() >= line.heightForWidth(line.width()) - 1
    host.close()
