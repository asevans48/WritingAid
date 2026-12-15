"""Tests for dataset readiness and the leak-free validation split (Dataset
Curation; the run-assessment tests went with model training, decision 38).

Run:
    python -m tests.test_training_insights
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.ai.training_insights import (  # noqa: E402
    TASKS, analyze_dataset, edit_similarity, grouped_split_indices,
    row_content_key,
)

WORDS = ("amber river lantern quiet storm harbor velvet ember ridge willow "
         "cinder meadow falcon granite hollow ivory juniper kestrel").split()


def _sentence(i: int, n: int = 30) -> str:
    return f"s{i} " + " ".join(WORDS[(i * 7 + j * 3) % len(WORDS)] + str((i + j) % 97)
                               for j in range(n)) + "."


def _row(source_type, inp, out, rating="good", instruction="Rewrite this."):
    return {"instruction": instruction, "input": f"Passage:\n{inp}",
            "output": out,
            "metadata": {"source_type": source_type, "rating": rating}}


def _write(rows):
    d = Path(tempfile.mkdtemp(prefix="wa_ti_"))
    p = d / "ds.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return d, p


# ── Dataset analysis ────────────────────────────────────────

def test_duplicates_counted_once_and_reported():
    rows = [_row("rephrase", _sentence(i), _sentence(i + 500)) for i in range(50)]
    rows = rows * 4  # oversampled ×4
    d, p = _write(rows)
    rep = analyze_dataset(p, ["rephrase"])
    assert rep.n_rows == 200 and rep.n_unique == 50
    assert abs(rep.duplicate_rate - 0.75) < 1e-9
    assert rep.coverage[0].rows == 50
    assert any("copies" in n for n in rep.quality_notes)
    shutil.rmtree(d)


def test_copyedit_rows_split_from_rephrase_by_edit_distance():
    light = []
    for i in range(40):
        s = _sentence(i)
        light.append(_row("rephrase", s, s.replace("amber", "ambre", 1) + " ok"))
    heavy = [_row("rephrase", _sentence(i), _sentence(i + 900)) for i in range(60)]
    d, p = _write(light + heavy)
    rep = analyze_dataset(p, ["rephrase", "copyedit"])
    cov = {c.task: c for c in rep.coverage}
    assert cov["copyedit"].rows == 40, cov["copyedit"].rows
    assert cov["rephrase"].rows == 60
    # Only rephrase chosen: every rewrite counts as rephrase.
    rep2 = analyze_dataset(p, ["rephrase"])
    assert rep2.coverage[0].rows == 100
    # Only copyedit chosen: heavy rewrites are off-task.
    rep3 = analyze_dataset(p, ["copyedit"])
    assert rep3.coverage[0].rows == 40 and rep3.n_off_task == 60
    shutil.rmtree(d)


def test_task_sources_and_off_task_rows():
    rows = ([_row("worldbuilding", f"q{i}", _sentence(i)) for i in range(30)]
            + [_row("critique", f"c{i}", _sentence(i + 50)) for i in range(20)]
            + [_row("plot", f"p{i}", _sentence(i + 90)) for i in range(10)])
    d, p = _write(rows)
    rep = analyze_dataset(p, ["worldbuilding", "critique"])
    cov = {c.task: c.rows for c in rep.coverage}
    assert cov == {"worldbuilding": 30, "critique": 20}
    assert rep.n_off_task == 10
    shutil.rmtree(d)


def test_defects_lower_quality_and_effective_count():
    good = [_row("worldbuilding", f"q{i}", _sentence(i), "excellent") for i in range(80)]
    bad = ([_row("worldbuilding", f"e{i}", "", "excellent") for i in range(10)]
           + [_row("worldbuilding", _sentence(i + 300), _sentence(i + 300), "excellent")
              for i in range(10)])
    d, p = _write(good + bad)
    rep = analyze_dataset(p, ["worldbuilding"])
    assert rep.n_empty == 10 and rep.n_identity == 10
    assert 0.75 < rep.quality_score < 0.85, rep.quality_score
    assert rep.coverage[0].rows == 80
    assert rep.coverage[0].effective < 80
    shutil.rmtree(d)


def test_truncation_detected():
    long_out = " ".join(_sentence(i) for i in range(20))
    rows = [_row("critique", f"c{i}", long_out + str(i)) for i in range(30)]
    d, p = _write(rows)
    rep = analyze_dataset(p, ["critique"], max_length_tokens=128)
    assert rep.n_truncated == 30
    assert any("cut off" in n for n in rep.quality_notes)
    shutil.rmtree(d)


def test_readiness_status_tiers_and_combo_total():
    spec = TASKS["worldbuilding"]
    rows = [_row("worldbuilding", f"q{i}", _sentence(i), "excellent")
            for i in range(spec.recommended + 10)]
    d, p = _write(rows)
    rep = analyze_dataset(p, ["worldbuilding"])
    assert rep.coverage[0].status == "good", rep.coverage[0]
    rep2 = analyze_dataset(p, ["worldbuilding", "critique"])
    assert rep2.readiness == "insufficient"  # no critique rows
    assert rep2.total_recommended == (TASKS["worldbuilding"].recommended
                                      + TASKS["critique"].recommended)
    crit = [c for c in rep2.coverage if c.task == "critique"][0]
    assert crit.shortfall == TASKS["critique"].recommended
    shutil.rmtree(d)


def test_missing_file_is_empty_report():
    rep = analyze_dataset(Path("/nonexistent/x.jsonl"), ["rephrase"])
    assert rep.n_rows == 0 and rep.readiness == "insufficient"


def test_edit_similarity_bounds():
    s = _sentence(1)
    assert edit_similarity(s, s) == 1.0
    assert edit_similarity(s, _sentence(400)) < 0.5
    assert edit_similarity("", s) == 0.0


# ── Split ───────────────────────────────────────────────────

def test_grouped_split_never_leaks_copies():
    keys = [f"k{i % 40}" for i in range(200)]  # 40 groups ×5 copies
    tr, ev = grouped_split_indices(keys, 0.2, seed=1)
    tr_keys = {keys[i] for i in tr}
    ev_keys = {keys[i] for i in ev}
    assert not (tr_keys & ev_keys)
    assert len(ev) == len(ev_keys) == 8  # one copy per eval group
    assert len(tr) == 32 * 5


def test_grouped_split_too_small_skips_eval():
    tr, ev = grouped_split_indices(["a", "a", "b"], 0.15, min_eval=1)
    assert ev == [] and tr == [0, 1, 2]


def test_row_content_key_ignores_whitespace_and_case():
    a = {"instruction": "Hi", "input": "x  y", "output": "Z"}
    b = {"instruction": "hi", "input": "x y", "output": "z"}
    assert row_content_key(a) == row_content_key(b)


# ── Regularization ─────────────────────────────────────────

def _run_all() -> int:
    tests = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"  ok   {t.__name__}")
        except Exception:
            failed += 1
            print(f"  FAIL {t.__name__}")
            traceback.print_exc()
    print()
    print(f"{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(_run_all())
