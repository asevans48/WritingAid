"""The baseline ``b`` and the surprisal band, from the log (piece T.1).

For each task family, engine and model, from the steps written at
today's settings (``policy`` "today"):

* ``b``: the mean verifier score (the reward scores ``V − b``, so an easy
  task does not look like a good action);
* ``band``: the 10th to 90th percentile of the mean surprisal of the
  replies that passed their checks (no hard failure, score at least
  :data:`PASSED`) and carried log-probabilities. On the box the
  surprisal is of the distribution after temperature (T.1's probe), so a
  band holds for the temperature it was measured at, which is kept.

:func:`compute` works it out; :func:`save` writes the small file the
reward reads (:func:`path`, beside the log in the app's own folder);
:func:`load` reads it (missing or unreadable: no baseline, never an
error). ``scripts/sampling_baseline.py`` runs it.

No Qt.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

V = 1
PASSED = 0.8
FEW = 20               # under this many replies a figure is marked "few"


def path() -> Path:
    from src.ai.sampling import log
    return log.log_path().with_name("sampling_baseline.json")


def _pct(xs: List[float], q: float) -> float:
    xs = sorted(xs)
    if not xs:
        return 0.0
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def compute(steps: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    groups: Dict[str, Dict[str, Any]] = {}
    for s in steps:
        if s.get("policy") != "today" or not isinstance(s.get("verdict"), dict):
            continue
        key = f"{s.get('task')}|{s.get('engine')}|{s.get('model')}"
        g = groups.setdefault(key, {"task": s.get("task"), "engine": s.get("engine"),
                                    "model": s.get("model"), "scores": [], "surprisal": [],
                                    "temperatures": set(), "hard": 0})
        v = s["verdict"]
        score = v.get("score")
        if isinstance(score, (int, float)):
            g["scores"].append(float(score))
        if v.get("hard_failure"):
            g["hard"] += 1
        gauges = s.get("gauges") or {}
        if (not v.get("hard_failure") and isinstance(score, (int, float)) and score >= PASSED
                and gauges.get("has_logprobs")):
            g["surprisal"].append(float(gauges.get("surp_mean") or 0.0))
        if isinstance(s.get("temperature"), (int, float)):
            g["temperatures"].add(round(float(s["temperature"]), 3))
    out: Dict[str, Any] = {"v": V, "groups": {}}
    for key, g in sorted(groups.items()):
        n = len(g["scores"])
        row: Dict[str, Any] = {"task": g["task"], "engine": g["engine"], "model": g["model"],
                               "n": n, "hard_failures": g["hard"],
                               "b": round(sum(g["scores"]) / n, 4) if n else None,
                               "few": n < FEW, "temperatures": sorted(g["temperatures"])}
        if g["surprisal"]:
            row["band"] = [round(_pct(g["surprisal"], 0.1), 4), round(_pct(g["surprisal"], 0.9), 4)]
            row["band_n"] = len(g["surprisal"])
        else:
            row["band"] = None
            row["band_n"] = 0
        out["groups"][key] = row
    return out


def save(result: Dict[str, Any], to: Optional[Path] = None) -> bool:
    from src.data import safe_store
    target = Path(to) if to else path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        return bool(safe_store.save(target, result))
    except Exception as e:                                   # noqa: BLE001
        print(f"[sampling] the baseline was not saved ({type(e).__name__})")
        return False


def load(source: Optional[Path] = None) -> Dict[str, Any]:
    try:
        data = json.loads((Path(source) if source else path()).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) and data.get("v") == V else {}
    except Exception:                                        # noqa: BLE001
        return {}


def for_task(task: str, engine: str, model: str, data: Optional[Dict[str, Any]] = None
             ) -> Optional[Dict[str, Any]]:
    return ((data if data is not None else load()).get("groups") or {}).get(
        f"{task}|{engine}|{model}")
