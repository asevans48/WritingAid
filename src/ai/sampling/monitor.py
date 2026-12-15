"""Back to shadow by itself (piece T.5, step 8).

Per task and model, the episodes written while the entry was **on**
are compared with today's: the verifier's score over the last
:data:`WINDOW` (40) of them against today's baseline (shadow's own
episodes, else T.1's baseline file, else what T.3 measured), and the
writer's answers (the share answered Good) against the share at today's
settings. Under the line on either, the controller sends the entry back
to shadow (``controller.back_to_shadow``); nothing here ever turns an
entry on.

**The line** allows for noise: a mean under today's by more than two
standard errors of the window's own mean (never less than
:data:`LEAST_SE`), and for answers, a Good share under today's by more
than two binomial standard errors, once each side has
:data:`LEAST_ANSWERS` answers.

An entry's records live in ``sampling_state.json`` beside the log (one
small dict per episode: its mode, its verifier score, its answer's worth
when one came; no text).

No Qt, no NumPy needed.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

WINDOW = 40
LEAST_ANSWERS = 10
LEAST_SE = 0.01
KEPT = 160


def _records(entry: Dict[str, Any]) -> List[Dict[str, Any]]:
    got = entry.get("recent")
    if not isinstance(got, list):
        got = []
        entry["recent"] = got
    return got


def record(entry: Dict[str, Any], item: Dict[str, Any]) -> None:
    """An episode (``kind`` "episode": its mode and verifier score) or an
    answer to one already recorded (its worth)."""
    recs = _records(entry)
    gen = str(item.get("generation") or "")
    if item.get("kind") == "answer":
        from src.ai.sampling.log import SIGNALS
        if str(item.get("label") or "") in SIGNALS:
            return                                          # a weak signal is not an answer
        for r in reversed(recs):
            if r.get("g") == gen:
                r["h"] = float(item.get("h") or 0.0)
                return
        return
    mode = "on" if item.get("mode") == "on" else "today"
    recs.append({"g": gen, "m": mode, "v": round(float(item.get("v") or 0.0), 4), "h": None})
    del recs[:-KEPT]


def _mean_se(xs: List[float]) -> Tuple[float, float]:
    n = len(xs)
    m = sum(xs) / n
    var = sum((x - m) ** 2 for x in xs) / (n - 1) if n > 1 else 0.0
    return m, max(math.sqrt(var / n), LEAST_SE)


def today_mean(entry: Dict[str, Any]) -> Optional[float]:
    """Today's verifier score from shadow's own episodes (None under 40)."""
    vs = [float(r["v"]) for r in _records(entry) if r.get("m") == "today"]
    return sum(vs) / len(vs) if len(vs) >= WINDOW else None


def _good(rs: List[Dict[str, Any]]) -> List[float]:
    return [1.0 if float(r["h"]) > 0 else 0.0 for r in rs if r.get("h") is not None]


def check(entry: Dict[str, Any], baseline: Optional[float] = None) -> Tuple[bool, str]:
    """(worse, why): "verifier" or "answers" when the last 40 episodes on
    are under the line; (False, "") otherwise, or with fewer than 40."""
    recs = _records(entry)
    on = [r for r in recs if r.get("m") == "on"][-WINDOW:]
    if len(on) < WINDOW:
        return False, ""
    if baseline is not None:
        m, se = _mean_se([float(r["v"]) for r in on])
        if m < float(baseline) - 2.0 * se:
            return True, "verifier"
    good_on = _good(on)
    good_today = _good([r for r in recs if r.get("m") == "today"])
    if len(good_on) >= LEAST_ANSWERS and len(good_today) >= LEAST_ANSWERS:
        p_on = sum(good_on) / len(good_on)
        p_today = sum(good_today) / len(good_today)
        se = max(math.sqrt(max(p_today * (1 - p_today), 0.05) / len(good_on)), LEAST_SE)
        if p_on < p_today - 2.0 * se:
            return True, "answers"
    return False, ""


def sent_back(entry: Dict[str, Any]) -> None:
    """After a return to shadow: the episodes on are dropped, so turning it
    on again starts a fresh window."""
    entry["recent"] = [r for r in _records(entry) if r.get("m") != "on"]
    entry["back"] = int(entry.get("back") or 0) + 1


def figures(entry: Dict[str, Any]) -> Dict[str, Any]:
    """For the per-model row: answers and the Good share, tuned and today."""
    recs = _records(entry)
    if not recs:
        return {}
    out: Dict[str, Any] = {"episodes": len(recs)}
    for mode in ("on", "today"):
        good = _good([r for r in recs if r.get("m") == mode])
        out[f"answers_{mode}"] = len(good)
        out[f"good_{mode}"] = (sum(good) / len(good)) if good else None
    return out


__all__ = ["record", "check", "today_mean", "sent_back", "figures", "WINDOW"]
