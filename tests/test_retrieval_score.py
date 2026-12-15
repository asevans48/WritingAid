"""The search's test set and its score (piece X.2).

The score may not fall: overall nDCG at 10 more than 0.01 below
``docs/publishing/retrieval_baseline.json`` fails. The measure's own
figures are checked by hand on three tiny cases, and it gives the same
figures twice. Invented text only; no model.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from tests.retrieval import cases as cs
from tests.retrieval import score

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs" / "publishing" / "retrieval_baseline.json"


# ── the measure, by hand ──────────────────────────────────────────────

def _case(right, also=(), never=()):
    return cs.Case(name="tiny", task="t", right=tuple(right), also=tuple(also),
                   never=tuple(never))


def test_a_perfect_list_scores_one():
    one = score.one(_case(["a", "b"]), ["a", "b", "x"])
    assert one.recall5 == 1.0 and one.rr == 1.0 and one.ndcg10 == pytest.approx(1.0)
    assert one.never_hit == 0 and one.never_named == 0


def test_figures_by_hand_for_a_right_item_second_and_an_also_item_fourth():
    # right a at place 2; also c at place 4; b never found; x and y miss.
    one = score.one(_case(["a", "b"], also=["c"]), ["x", "a", "y", "c"])
    assert one.recall5 == 0.5                     # a of a, b
    assert one.rr == 0.5                          # first right at place 2
    dcg = 2 / math.log2(3) + 1 / math.log2(5)     # 1.2619 + 0.4307
    idcg = 2 / math.log2(2) + 2 / math.log2(3) + 1 / math.log2(4)   # 2 + 1.2619 + 0.5
    assert one.ndcg10 == pytest.approx(dcg / idcg)
    assert one.ndcg10 == pytest.approx(0.4499, abs=1e-4)


def test_figures_by_hand_with_never_items_and_a_repeat():
    # a repeated counts once; the right item is sixth, past recall's five.
    one = score.one(_case(["r"], never=["n1", "n2"]), ["n1", "a", "a", "b", "c", "d", "r"])
    assert one.ranked == ["n1", "a", "b", "c", "d", "r"]
    assert one.recall5 == 0.0
    assert one.rr == pytest.approx(1 / 6)
    assert one.ndcg10 == pytest.approx((2 / math.log2(7)) / 2)
    assert (one.never_hit, one.never_named) == (1, 2)


def test_task_and_overall_figures_are_means_over_cases():
    rep = score.Report([score.one(cs.Case("a", "t1", right=("x",)), ["x"]),
                        score.one(cs.Case("b", "t1", right=("x",)), ["y"]),
                        score.one(cs.Case("c", "t2", right=("x",), never=("z",)), ["z", "x"])])
    assert rep.task("t1").ndcg10 == pytest.approx(0.5)
    assert rep.task("t2").mrr == pytest.approx(0.5)
    assert rep.overall().recall5 == pytest.approx(2 / 3)
    assert rep.overall().never_rate == 1.0
    assert set(rep.as_dict()) == {"t1", "t2", "overall"}


# ── the test set ──────────────────────────────────────────────────────

def test_the_set_has_about_eighty_cases_over_every_task():
    assert 75 <= len(cs.CASES) <= 100
    assert len({c.name for c in cs.CASES}) == len(cs.CASES)
    for t in cs.TASKS:
        assert cs.by_task(t), t
    for c in cs.CASES:
        assert c.right, c.name
        assert c.why, c.name
        assert not set(c.right) & set(c.never), c.name


@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from tests.fits.env import isolated
    from tests.retrieval import runners
    folder = tmp_path_factory.mktemp("retrieval")
    with isolated(folder / "settings"):
        bench = runners.Bench(folder / "bench")
        first = runners.measure(folder / "bench2")
        second = runners.measure(folder / "bench3")
    yield bench, first, second
    del app


def test_every_item_a_case_names_is_in_the_index(measured):
    bench, _first, _second = measured
    known = {iid for _sig, iid in bench.sigs}
    from tests.retrieval.library import ARTICLES, item_id
    known |= {item_id(t) for t, _c, _x in ARTICLES}
    from tests.retrieval.project import SCENES
    assert set(bench.scenes) == {f"scene:{c}" for c in SCENES}   # every scene found in one piece
    for c in cs.CASES:
        for iid in bench.resolve(c.right + c.also + c.never):
            assert iid in known, (c.name, iid)


def test_the_measure_is_the_same_twice(measured):
    _bench, first, second = measured
    assert first.as_dict() == second.as_dict()
    assert [r.ranked for r in first.rows] == [r.ranked for r in second.rows]


def test_the_score_does_not_fall_below_the_baseline(measured):
    _bench, first, _second = measured
    base = json.loads(BASELINE.read_text(encoding="utf-8"))
    got = first.as_dict()
    assert got["overall"]["cases"] == base["overall"]["cases"], \
        "the test set changed: measure again and write the baseline (scripts/measure_retrieval.py)"
    assert got["overall"]["ndcg@10"] >= base["overall"]["ndcg@10"] - 0.01, (got, base)
