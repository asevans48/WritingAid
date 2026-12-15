#!/usr/bin/env python3
"""Measure the search on the test set (piece X.2).

    HOME=$(mktemp -d) QT_QPA_PLATFORM=offscreen venv/bin/python scripts/measure_retrieval.py
    ... scripts/measure_retrieval.py --cases            # each case's figures too
    ... scripts/measure_retrieval.py --record "label"   # add a dated row to retrieval_scores.md
    ... scripts/measure_retrieval.py --write-baseline   # write retrieval_baseline.json
    ... scripts/measure_retrieval.py --old-way          # the way before X.4's one way in
    ... scripts/measure_retrieval.py --rank on|off      # X.6's scoring on or off, whatever its gate says
    ... scripts/measure_retrieval.py --meaning SPEC     # X.7: words alone, then fused with meaning, and the gate
        SPEC: server:<url>|<model> (the writer's server), hf:<model id> (a model
        already on this computer; nothing is fetched), or fake (a stand-in with
        no model: proves the path, says nothing of meaning). Run it alone.

Runs the test set (``tests/retrieval/cases.py``) on the invented project
and the invented library, in a scratch folder, and prints recall at 5,
the mean reciprocal rank, nDCG at 10 and the rate of ``never`` items, per
task and overall. Sends nothing to any model and reads nothing of the
writer's. The baseline is what ``tests/test_retrieval_score.py`` holds a
later change to: overall nDCG at 10 may not fall more than 0.01 below it.
A piece writes the baseline only when its change raised the score (or
held it), never to make a fall pass.
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.utils.scratch_settings import for_script as _scratch  # noqa: E402
_scratch()   # never the writer's own preferences (12 Dec)
os.chdir(ROOT)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["WRITINGAID_NO_KEYCHAIN"] = "1"          # never the real keychain
if Path.home().resolve() == Path(os.path.expanduser("~" + os.environ.get("USER", ""))).resolve():
    os.environ["HOME"] = tempfile.mkdtemp(prefix="retrieval_home_")   # never the writer's own

SCORES = ROOT / "docs" / "publishing" / "retrieval_scores.md"
BASELINE = ROOT / "docs" / "publishing" / "retrieval_baseline.json"
HEAD = """# The search's score

Written by `scripts/measure_retrieval.py` (piece X.2). The test set is
`tests/retrieval/cases.py`: questions and passages on the invented project
of `tests/retrieval/project.py` (X.1's project with facts planted in it)
and an invented reference library; nothing of the writer's. Each row is
one run: recall at 5, the mean reciprocal rank (MRR), nDCG at 10 (an
item that holds the answer worth 2, one that helps worth 1) and the share
of the items a task must never be given that it was given ("never"),
over every case; then nDCG at 10 for each task. A later change to the
search may not lower the overall nDCG by more than 0.01
(`tests/test_retrieval_score.py`, against `retrieval_baseline.json`).

| Date | Run | Cases | Recall@5 | MRR | nDCG@10 | Never | {tasks} |
|---|---|---|---|---|---|---|{bars}
"""


def run(folder: Path):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])     # noqa: F841 (the chat's worker)
    from tests.fits.env import isolated
    from tests.retrieval.runners import measure
    with isolated(folder / "settings"):
        return measure(folder / "bench")


def table(report) -> str:
    lines = [f"{'task':12s} {'cases':>5s} {'R@5':>6s} {'MRR':>6s} {'nDCG10':>7s} {'never':>6s}"]
    for t in report.tasks() + ["overall"]:
        f = report.overall() if t == "overall" else report.task(t)
        lines.append(f"{t:12s} {f.cases:5d} {f.recall5:6.3f} {f.mrr:6.3f} {f.ndcg10:7.3f} "
                     f"{f.never_rate:6.3f}")
    return "\n".join(lines)


def record(report, label: str) -> None:
    tasks = report.tasks()
    if not SCORES.exists():
        SCORES.write_text(HEAD.format(tasks=" | ".join(tasks),
                                      bars="---|" * len(tasks)), encoding="utf-8")
    o = report.overall()
    cells = [datetime.date.today().isoformat(), label, str(o.cases), f"{o.recall5:.3f}",
             f"{o.mrr:.3f}", f"{o.ndcg10:.3f}", f"{o.never_rate:.3f}"]
    cells += [f"{report.task(t).ndcg10:.3f}" for t in tasks]
    with SCORES.open("a", encoding="utf-8") as fh:
        fh.write("| " + " | ".join(cells) + " |\n")


class _Fake:
    """No model: each text's words hashed into 64 places (the path only)."""
    name = "fake"

    def embed(self, texts, query=False):
        import hashlib
        import numpy as np
        out = np.zeros((len(texts), 64), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in t.lower().split():
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1.0
        return out

    def close(self):
        pass


def meaning_run(spec: str) -> int:
    """X.7's gate: the test set with words alone, then fused with meaning."""
    import time
    from src.ai.retrieval import meaning, rank
    e = _Fake() if spec == "fake" else meaning.embedder_for(spec)
    if e is None:
        print(f"no embedder for {spec!r} (Off, an online provider, or not allowed)")
        return 2
    timed = {"index_s": 0.0, "query_s": [], "embedded": 0}
    real_build, real_query = meaning.build, meaning.query_vector

    def build(rag, project=None, embedder=None):
        t = time.perf_counter()
        ok = real_build(rag, project, embedder)
        timed["index_s"] += time.perf_counter() - t
        root = meaning.store_root()
        timed["size"] = sum(f.stat().st_size for f in root.rglob("*.npz")) if root.exists() else 0
        idx = getattr(rag, "_x7_meaning", None)
        timed["embedded"] += getattr(idx, "embedded", 0)
        if idx is not None:
            idx.embedded = 0
        return ok

    def query(text, emb=None):
        cached = (getattr(emb or meaning.current(), "name", ""), text) in meaning._queries
        t = time.perf_counter()
        v = real_query(text, emb)
        if not cached:
            timed["query_s"].append(time.perf_counter() - t)
        return v
    meaning.build, meaning.query_vector = build, query
    with tempfile.TemporaryDirectory(prefix="retrieval_") as tmp:
        words = run(Path(tmp) / "words")
        meaning.use(e)
        meaning.SYNC = True
        try:
            fused = run(Path(tmp) / "meaning")
        finally:
            meaning.use(None)
            meaning.SYNC = False
            try:
                e.close()
            except Exception:
                pass
        size = timed.get("size", 0)
    print("Words alone:")
    print(table(words))
    print(f"\nFused with meaning ({spec}):")
    print(table(fused))
    passes, why = rank.gate(words.as_dict(), fused.as_dict())
    qs = sorted(timed["query_s"])
    print(f"\nThe gate: {'passes' if passes else 'fails'} ({why})")
    print(f"Embedding the index: {timed['index_s']:.1f} s for {timed['embedded']} texts; "
          f"a query: median {qs[len(qs) // 2] * 1000 if qs else 0:.0f} ms over {len(qs)}; "
          f"the store: {size / 1024:.0f} KB")
    if spec == "fake":
        print("(fake: no model; these figures prove the path and say nothing of meaning)")
    return 0


def main(argv: list) -> int:
    if "--meaning" in argv:              # X.7: the gate for finding by meaning
        i = argv.index("--meaning")
        return meaning_run(argv[i + 1] if i + 1 < len(argv) else "fake")
    if "--old-way" in argv:              # X.4: every call site the way before its one way in
        from src.ai import retrieval
        retrieval.OLD_WAY = True
    if "--rank" in argv:                 # X.6: measure its scoring on or off
        from src.ai.retrieval import rank
        i = argv.index("--rank")
        rank.ON = (argv[i + 1] if i + 1 < len(argv) else "on") == "on"
    with tempfile.TemporaryDirectory(prefix="retrieval_") as tmp:
        report = run(Path(tmp))
    print(table(report))
    if "--cases" in argv:
        for r in report.rows:
            print(f"{r.ndcg10:5.2f} R{r.recall5:4.2f} never {r.never_hit}/{r.never_named}  "
                  f"{r.name}  -> {', '.join(r.ranked[:6])}")
    if "--record" in argv:
        i = argv.index("--record")
        label = argv[i + 1] if i + 1 < len(argv) else "run"
        record(report, label)
        print(f"recorded in {SCORES.relative_to(ROOT)}")
    if "--write-baseline" in argv:
        BASELINE.write_text(json.dumps(report.as_dict(), indent=2) + "\n", encoding="utf-8")
        print(f"wrote {BASELINE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
