"""Better finding with no model (piece X.6): ``src/ai/retrieval/rank.py``.

BM25 checked by hand on three items; stems, other names and a name's
weight; the pass for variety; with ``rank.ON`` False the search is
exactly X.4's; the gate's arithmetic; scores and their parts; the score
recorded and the baseline raised only because the gate passed. Invented
text only; no model.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from src.ai.retrieval import rank
from src.ai.retrieval.query import Query
from src.ai.semantic_search import DocumentChunk, SemanticSearchEngine

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs" / "publishing" / "retrieval_baseline.json"
SCORES = ROOT / "docs" / "publishing" / "retrieval_scores.md"

#: X.4's figures (nDCG at 10 and the never rate), the reference X.6's gate was measured from.
X4 = {"chat": 0.6178, "lookup": 0.8271, "rephrase": 0.3108, "world_word": 0.5339,
      "beat": 0.6976, "strengthen": 0.044, "library": 1.0, "overall": 0.6352}


def _rag(items, project=None):
    """A stand-in for the index: ``items`` are (kind, id, name, text)."""
    eng = SemanticSearchEngine()
    for kind, sid, name, text in items:
        eng.index_document(DocumentChunk(id=f"{kind}_{sid}", content=text, source_type=kind,
                                         source_name=name, source_id=sid,
                                         metadata=({"chapter_id": sid.split("_")[0]}
                                                   if kind == "chapter_content" else {})))
    return NS(search_engine=eng, project=project, _indexed=True, chapter_scope_filter=None)


def _ids(scored):
    return [s.item_id for s in scored]


# ── BM25, by hand ─────────────────────────────────────────────────────

THREE = [("place", "a", "Alpha", "salt salt river"),
         ("place", "b", "Beta", "river"),
         ("place", "c", "Gamma", "boat")]


def test_bm25_on_three_items_equals_the_figures_worked_by_hand():
    rag = _rag(THREE)
    idx = rank.index_of(rag)
    # Each item: its name counted three times, then its text.
    # Alpha: alpha 3, salt 2, river 1: length 6. Beta and Gamma: length 4.
    # Average length 14 / 3.
    assert idx.docs["place_a"].length == 6 and idx.avg_len == pytest.approx(14 / 3)
    # idf(salt): one item of three holds it: ln(1 + (3 − 1 + 0.5) / (1 + 0.5)) = ln(8/3)
    idf_salt = math.log(8 / 3)
    assert idx.idf("salt") == pytest.approx(idf_salt)
    # Alpha for "salt": f = 2; norm = 1.2 · (0.25 + 0.75 · 6 / (14/3)) = 1.457143
    # idf · f · 2.2 / (f + norm) = 0.980829 · 4.4 / 3.457143 = 1.248328
    assert rank.bm25(idx, "place_a", {"salt": 1}) == pytest.approx(1.248328, abs=1e-5)
    # river: two of three hold it: idf = ln(1 + 1.5 / 2.5) = ln(1.6) = 0.470004.
    # Beta: f = 1, norm = 1.2 · (0.25 + 0.75 · 4 / (14/3)) = 1.071429
    # 0.470004 · 2.2 / 2.071429 = 0.499178
    assert rank.bm25(idx, "place_b", {"river": 1}) == pytest.approx(0.499178, abs=1e-5)
    # A word in the name counts three times: Alpha for "alpha", f = 3, idf = ln(8/3)
    # 0.980829 · 3 · 2.2 / (3 + 1.457143) = 6.473471 / 4.457143 = 1.452382
    assert rank.bm25(idx, "place_a", {"alpha": 1}) == pytest.approx(1.452382, abs=1e-5)
    assert rank.bm25(idx, "place_c", {"salt": 1}) == 0.0


# ── words, names ──────────────────────────────────────────────────────

def test_ruling_finds_rules():
    rag = _rag([("culture", "c1", "Quay custom", "The harbour rules forbid nets on feast days."),
                ("culture", "c2", "Market", "Fish is sold at dawn by the weighers.")])
    assert _ids(rank.score(rag, "chat", "Who is ruling on the nets?"))[0] == "culture:c1"
    assert rank.words("ruling Rules pilots 1847 of") == ["rule", "rule", "pilot", "1847"]


def test_the_stemmer_loads_without_a_download_and_the_fallback_strips_suffixes():
    assert rank._stem_fn is not rank.suffix_stem         # NLTK's Snowball, offline
    assert rank.suffix_stem("rules") == rank.suffix_stem("ruling") == "rul"
    assert rank.suffix_stem("pilots") == "pilot" and rank.suffix_stem("running") == "run"


def test_ruling_finds_rules_with_the_fallback_too(monkeypatch):
    monkeypatch.setattr(rank, "_stem_fn", rank.suffix_stem)
    monkeypatch.setattr(rank, "_stems", {})
    rag = _rag([("culture", "c1", "Quay custom", "The harbour rules forbid nets on feast days."),
                ("culture", "c2", "Market", "Fish is sold at dawn by the weighers.")])
    assert _ids(rank.score(rag, "chat", "Who is ruling on the nets?"))[0] == "culture:c1"


def _isolde_project():
    return NS(characters=[NS(name="Isolde Annear", notes="Also called: Iso, The Pilot")],
              worldbuilding=None)


def test_a_characters_other_name_finds_their_card():
    rag = _rag([("character", "ch4", "Isolde Annear", "Character: Isolde Annear\nA boat pilot."),
                ("character", "ch5", "Bram Bolitho", "Character: Bram Bolitho\nThe harbourmaster."),
                ("place", "p1", "Tidewell", "A village of gates and sluices.")],
               project=_isolde_project())
    out = rank.score(rag, "chat", Query(text="Tell me about Iso.", names=("Iso",)))
    assert _ids(out)[0] == "character:ch4" and out[0].parts["name"] == rank.NAME_EXACT


def test_a_name_match_outranks_a_passing_mention():
    rag = _rag([("place", "p2", "Harrow Point", "A headland with a lighthouse and caves."),
                ("chapter_content", "n1_0", "Chapter 1",
                 "From Chapter 1 (excerpt):\nThey sailed past Harrow Point at dusk, and the "
                 "lighthouse at Harrow Point was dark, and Harrow Point was behind them.")])
    out = rank.score(rag, "chat", Query(text="Harrow Point", names=("Harrow Point",)))
    assert _ids(out) == ["place:p2", "chapter_content:n1_0"]
    assert out[0].parts["name"] == rank.NAME_EXACT and out[1].parts["name"] == rank.NAME_MENTION


def test_a_possessive_or_plural_still_matches_a_name():
    rag = _rag([("chapter_content", "n2_0", "Chapter 2",
                 "From Chapter 2 (excerpt):\nIsolde's grandmother taught her the channels."),
                ("chapter_content", "n4_0", "Chapter 4",
                 "From Chapter 4 (excerpt):\nThe pilots waited for the tide."),
                ("chapter_content", "n5_0", "Chapter 5",
                 "From Chapter 5 (excerpt):\nNobody waited for the tide.")])
    out = rank.score(rag, "chat", Query(text="grandmother", names=("Isolde",)))
    assert out[0].item_id == "chapter_content:n2_0" and out[0].parts["name"] == rank.NAME_MENTION
    out = {s.item_id: s for s in rank.score(rag, "chat", Query(text="tide", names=("The Pilot",)))}
    assert out["chapter_content:n4_0"].parts["name"] == rank.NAME_MENTION
    assert out["chapter_content:n5_0"].parts["name"] == 0.0
    assert out["chapter_content:n4_0"].score > out["chapter_content:n5_0"].score


# ── variety ───────────────────────────────────────────────────────────

def _one_chapter_and_a_card():
    pieces = [("chapter_content", f"n3_{i}", "Chapter 3",
               f"From Chapter 3 (excerpt):\nThe bell rang over the harbour wall at night, "
               f"and the bell rang again for the boats{' and the nets' * i}.")
              for i in range(6)]
    card = ("myth", "m0", "The Drowned Bell",
            "A legend: a bell rings under the waves before a storm; sailors throw a coin.")
    return pieces + [card]


def test_variety_puts_the_card_among_the_first_five():
    rag = _rag(_one_chapter_and_a_card())
    q = Query(text="bell harbour night boats")
    assert "myth:m0" in _ids(rank.score(rag, "chat", q))[:5]


def test_without_the_pass_for_variety_the_chapter_crowds_the_card_out(monkeypatch):
    monkeypatch.setattr(rank, "LAMBDA", 1.0)
    rag = _rag(_one_chapter_and_a_card())
    q = Query(text="bell harbour night boats")
    assert "myth:m0" not in _ids(rank.score(rag, "chat", q))[:5]


# ── scores and parts ──────────────────────────────────────────────────

def test_scores_lie_in_0_to_1_and_the_parts_add_up_as_documented():
    rag = _rag(_one_chapter_and_a_card() + THREE, project=_isolde_project())
    out = rank.score(rag, "world_word", Query(text="bell salt river Iso", names=("Iso",)),
                     at=("", 2), pos={"n3": ("", 3), "n9": ("", 9)})
    assert out
    for n, s in enumerate(out, 1):
        assert 0.0 <= s.score <= 1.0
        assert set(s.parts) == set(rank.PART_KEYS)
        assert s.score == pytest.approx(rank.combine(s.parts["bm25"], s.parts["name"],
                                                     s.parts["kind"], s.parts["near"]), abs=1e-5)
        assert rank.KIND_MIN <= s.parts["kind"] <= rank.KIND_MAX
        assert 1.0 <= s.parts["near"] <= rank.NEAR_MAX
        assert s.parts["variety_rank"] == n
    assert max(s.parts["bm25"] for s in out) == pytest.approx(1.0)
    assert any(s.parts["near"] > 1.0 for s in out)        # chapter text near the task's place


def test_every_prior_is_between_half_and_one_and_a_half():
    for task, table in rank.PRIORS.items():
        for kind, v in table.items():
            assert rank.KIND_MIN <= v <= rank.KIND_MAX, (task, kind)


# ── the gate ──────────────────────────────────────────────────────────

def _table(overall, **tasks):
    out = {t: {"ndcg@10": v, "never": 0.0} for t, v in tasks.items()}
    out["overall"] = {"ndcg@10": overall, "never": 0.0}
    return out


def test_the_gate_passes_on_a_rise_with_no_task_falling():
    ok, why = rank.gate(_table(0.60, a=0.5, b=0.7), _table(0.64, a=0.49, b=0.78))
    assert ok, why


def test_the_gate_fails_when_one_task_falls_too_far():
    ok, why = rank.gate(_table(0.60, a=0.5, b=0.7), _table(0.70, a=0.47, b=0.9))
    assert not ok and "a falls" in why


def test_the_gate_fails_on_too_small_a_rise_overall():
    ok, why = rank.gate(_table(0.60, a=0.5, b=0.7), _table(0.62, a=0.52, b=0.72))
    assert not ok and "overall" in why


def test_the_gate_fails_when_a_never_item_is_given():
    after = _table(0.70, a=0.6, b=0.8)
    after["a"]["never"] = 0.1
    assert not rank.gate(_table(0.60, a=0.5, b=0.7), after)[0]


# ── the test set: today's order when off, the gate and the baseline ───

@pytest.fixture(scope="module")
def bench(tmp_path_factory):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])     # noqa: F841
    from tests.fits.env import isolated
    from tests.retrieval import runners
    folder = tmp_path_factory.mktemp("rank")
    with isolated(folder / "settings"):
        b = runners.Bench(folder / "bench")
        with b.library_on():
            yield b


def _searches(bench):
    from src.ai import retrieval
    from tests.retrieval.cases import CASES
    rag = bench.rag_window
    for c in CASES:
        if c.task in ("chat", "lookup") and c.query:
            yield c.name, lambda c=c: retrieval.find(
                bench.big.project, c.task, retrieval.build(c.task, message=c.query,
                                                           project=bench.big.project, rag=rag),
                rag=rag)


def test_with_rank_off_the_results_are_exactly_x4s(bench, monkeypatch):
    """X.4's search, with nothing of X.6 in it (its scoring returning
    nothing), against X.6's with the gate off: the same items, text and
    order; only the parts gain X.6's keys."""
    from src.ai.retrieval import gather
    monkeypatch.setattr(rank, "ON", False)
    real = rank.score
    for name, run in _searches(bench):
        monkeypatch.setattr(rank, "score", lambda *a, **k: [])
        before = run()
        monkeypatch.setattr(rank, "score", real)
        after = run()
        assert [(i.id, i.text, i.score) for i in after.items] == \
            [(i.id, i.text, i.score) for i in before.items], name
        for a, b in zip(after.items, before.items):
            assert a.parts["words"] == b.parts["words"]
            assert set(a.parts) == {"words", "score", *rank.PART_KEYS}
    assert gather._pool   # the one place the scoring is chosen


def test_each_items_parts_have_short_stable_keys_whichever_order(bench, monkeypatch):
    for on in (True, False):
        monkeypatch.setattr(rank, "ON", on)
        for name, run in _searches(bench):
            f = run()
            for it in f.items:
                assert set(it.parts) == {"words", "score", *rank.PART_KEYS}, name
                assert all(isinstance(v, (int, float)) for v in it.parts.values())
            if on and f.items:
                assert f.items[0].score == pytest.approx(f.items[0].parts["score"])


def test_with_rank_on_neighbours_are_scored_on_the_new_scale(bench, monkeypatch):
    from src.ai.retrieval import gather
    seen = {}
    real = bench.rag_window.search_with_neighbors

    def spy(*a, **k):
        seen.update(k)
        return real(*a, **k)
    monkeypatch.setattr(bench.rag_window, "search_with_neighbors", spy)
    monkeypatch.setattr(rank, "ON", True)
    gather._neighbours(bench.rag_window, Query(text="Oar Guild tithe"), 6, 1, "beat")
    assert seen["min_neighbor_score"] == rank.NEIGHBOUR_MIN and callable(seen["searcher"])
    seen.clear()
    monkeypatch.setattr(rank, "ON", False)
    gather._neighbours(bench.rag_window, Query(text="Oar Guild tithe"), 6, 1, "beat")
    assert "searcher" not in seen and "min_neighbor_score" not in seen   # today's 0.05


def test_the_score_is_recorded_and_the_baseline_raised_only_because_the_gate_passed():
    base = json.loads(BASELINE.read_text(encoding="utf-8"))
    rows = [ln for ln in SCORES.read_text(encoding="utf-8").splitlines() if "X.6" in ln]
    assert rows, "X.6's run is recorded in retrieval_scores.md"
    after = {t: {"ndcg@10": f["ndcg@10"], "never": f["never"]} for t, f in base.items()}
    before = {t: {"ndcg@10": v, "never": 0.0} for t, v in X4.items()}
    passed, why = rank.gate(before, after)
    if rank.ON:
        assert passed, why                       # on only because the gate passed
        assert re.search(r"X\.6, its scoring on .*\| 0\.80\d \|", "\n".join(rows))
    else:
        assert base["overall"]["ndcg@10"] == pytest.approx(X4["overall"])   # not raised


def test_the_index_is_rebuilt_only_when_the_text_changes():
    rag = _rag(THREE)
    first = rank.index_of(rag)
    assert rank.index_of(rag) is first
    rag.search_engine.index_document(DocumentChunk(id="place_d", content="salt pans",
                                                   source_type="place", source_name="Delta",
                                                   source_id="d"))
    second = rank.index_of(rag)
    assert second is not first and "place_d" in second.docs
    assert second.docs["place_a"] is first.docs["place_a"]     # unchanged items not re-read
