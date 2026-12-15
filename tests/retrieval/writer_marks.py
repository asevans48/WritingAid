"""A made-up writer's marks on X.2's test set (piece X.8).

:func:`log_from_test_set` runs the test set's cases as built and writes,
as X.5's log would hold them, one line a case and the marks of a writer
who agrees with the test set: most items that hold the answer or help are
marked *Useful*, every ``never`` item and a few others *Not for this*, and
about half of the answers that were not found are picked under *Something
missing*. Seeded, so the same log every time. Invented text only.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any, Dict, List


class _Record:
    """Stands in for ``gather._last``: keeps every search made."""

    def __init__(self, into: List[Any]):
        object.__setattr__(self, "into", into)

    def __setattr__(self, key: str, value: Any) -> None:
        if key == "found":
            self.into.append(value)


def log_from_test_set(folder: Path, rounds: int = 3, seed: int = 0) -> List[Dict[str, Any]]:
    from src.ai.retrieval import gather, marks
    from tests.fits.env import isolated
    from tests.retrieval import cases as cs
    from tests.retrieval.runners import Bench
    rng = random.Random(seed)
    lines: List[Dict[str, Any]] = []
    made: List[Any] = []
    kept = gather._last
    gather._last = _Record(made)
    n = 0
    try:
        with isolated(Path(folder) / "settings"):
            bench = Bench(Path(folder) / "bench")
            for _round in range(rounds):
                for case in cs.CASES:
                    if case.task == "library":
                        continue
                    made.clear()
                    bench.run(case)
                    found = [f for f in made if f.task == case.task and f.items]
                    if not found:
                        continue
                    f = found[-1]
                    right = set(bench.resolve(case.right)) | set(bench.resolve(case.also))
                    never = set(bench.resolve(case.never))
                    rid = f"t{n}"
                    n += 1
                    lines.append(marks.reply_line(f, rid, when=float(n)))

                    def mark(what: str, rank: int, kind: str) -> None:
                        lines.append({"v": 1, "reply": rid, "when": float(n), "mark": what,
                                      "rank": rank, "kind": kind, "weight": 1.0})
                    for it in f.items:
                        if it.id in right:
                            if rng.random() < 0.7:
                                mark(marks.USEFUL, it.rank, it.kind)
                        elif it.id in never or rng.random() < 0.15:
                            mark(marks.NOT_FOR, it.rank, it.kind)
                    for missing in sorted(set(bench.resolve(case.right)) - set(f.ids)):
                        if rng.random() < 0.5:
                            mark(marks.SHOULD_FIND, 0, missing.split(":", 1)[0])
    finally:
        gather._last = kept
    return lines
