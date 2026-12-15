"""The search's measures (piece X.2): recall at 5, the reciprocal rank,
nDCG at 10 and how often a ``never`` item is returned.

``ranked`` is the list of item ids a task delivered, best first (what
reached the task's prompt, in the order it stands there). A repeated id
counts once, at its first place.

* **recall at 5**: of the ``right`` items, the share in the first five;
* **reciprocal rank**: one over the place of the first ``right`` item
  (0 when none is delivered); its mean over cases is the MRR;
* **nDCG at 10**: ``right`` items gain 2, ``also`` items 1; each gain is
  divided by log2(place + 1); the sum is divided by the best possible sum
  for this case (every ``right``, then every ``also``, at the top);
* **never**: the ``never`` items delivered (anywhere in the list), over
  all ``never`` items named, per task and overall.

The figures for a task are the means over its cases; "overall" is the
mean over every case (so a task with more cases weighs more).

No Qt here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Sequence

RIGHT_GAIN = 2.0
ALSO_GAIN = 1.0


def _dedupe(ranked: Iterable[str]) -> List[str]:
    out: List[str] = []
    for r in ranked:
        if r not in out:
            out.append(r)
    return out


def recall_at(ranked: Sequence[str], right: Sequence[str], k: int = 5) -> float:
    if not right:
        return 0.0
    top = set(_dedupe(ranked)[:k])
    return sum(1 for r in set(right) if r in top) / len(set(right))


def reciprocal_rank(ranked: Sequence[str], right: Sequence[str]) -> float:
    want = set(right)
    for i, r in enumerate(_dedupe(ranked), 1):
        if r in want:
            return 1.0 / i
    return 0.0


def ndcg_at(ranked: Sequence[str], right: Sequence[str], also: Sequence[str] = (),
            k: int = 10) -> float:
    gains: Dict[str, float] = {a: ALSO_GAIN for a in also}
    gains.update({r: RIGHT_GAIN for r in right})
    dcg = sum(gains.get(r, 0.0) / math.log2(i + 1)
              for i, r in enumerate(_dedupe(ranked)[:k], 1))
    ideal = sorted(gains.values(), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 1) for i, g in enumerate(ideal, 1))
    return dcg / idcg if idcg else 0.0


def never_found(ranked: Sequence[str], never: Sequence[str]) -> int:
    got = set(ranked)
    return sum(1 for n in set(never) if n in got)


@dataclass
class One:
    """One case's figures."""
    name: str
    task: str
    ranked: List[str]
    recall5: float
    rr: float
    ndcg10: float
    never_hit: int
    never_named: int


@dataclass
class Figures:
    cases: int = 0
    recall5: float = 0.0
    mrr: float = 0.0
    ndcg10: float = 0.0
    never_hit: int = 0
    never_named: int = 0

    @property
    def never_rate(self) -> float:
        return self.never_hit / self.never_named if self.never_named else 0.0

    def as_dict(self) -> Dict[str, float]:
        return {"cases": self.cases, "recall@5": round(self.recall5, 4),
                "mrr": round(self.mrr, 4), "ndcg@10": round(self.ndcg10, 4),
                "never": round(self.never_rate, 4)}


def one(case, ranked: Sequence[str]) -> One:
    ranked = _dedupe(ranked)
    return One(case.name, case.task, list(ranked), recall_at(ranked, case.right),
               reciprocal_rank(ranked, case.right), ndcg_at(ranked, case.right, case.also),
               never_found(ranked, case.never), len(set(case.never)))


def _mean(rows: List[One]) -> Figures:
    n = len(rows)
    if not n:
        return Figures()
    return Figures(n, sum(r.recall5 for r in rows) / n, sum(r.rr for r in rows) / n,
                   sum(r.ndcg10 for r in rows) / n, sum(r.never_hit for r in rows),
                   sum(r.never_named for r in rows))


@dataclass
class Report:
    rows: List[One] = field(default_factory=list)

    def tasks(self) -> List[str]:
        seen: List[str] = []
        for r in self.rows:
            if r.task not in seen:
                seen.append(r.task)
        return seen

    def task(self, name: str) -> Figures:
        return _mean([r for r in self.rows if r.task == name])

    def overall(self) -> Figures:
        return _mean(self.rows)

    def as_dict(self) -> Dict[str, Dict[str, float]]:
        out = {t: self.task(t).as_dict() for t in self.tasks()}
        out["overall"] = self.overall().as_dict()
        return out
