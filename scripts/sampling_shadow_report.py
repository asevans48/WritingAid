"""What shadow saw (piece T.5, step 4): per task and model, from the app's
own log, read only.

    venv/bin/python scripts/sampling_shadow_report.py [--log PATH] [--json]

For each task and model the controller looked at: the episodes; the
writer's answers; how often the policy would have used other settings
than today's; the share of requests outside the range it was trained on
(then it keeps today's); the verifier's score, at today's settings and
with the policy's (when on); and the share of answers that were Good, at
today's settings and with the policy's. Also how many replies were
tried. No text is in the log, so none is printed. No model is run.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _mean(xs: List[float]) -> Optional[float]:
    return sum(xs) / len(xs) if xs else None


def report(path: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    from src.ai.sampling import knobs, log
    groups: Dict[str, Dict[str, Any]] = {}
    for row in log.read(path=path).steps:
        ctl = row.get("controller")
        if not isinstance(ctl, dict):
            continue
        key = f"{row.get('task')} · {row.get('model')} ({row.get('engine')})"
        g = groups.setdefault(key, {"episodes": 0, "answers": 0, "shadow": 0, "on": 0,
                                    "differs": 0, "out_of_range": 0, "tried": 0,
                                    "why": {}, "v_today": [], "v_on": [],
                                    "good_today": [], "good_on": []})
        g["episodes"] += 1
        mode = ctl.get("mode") or "today"
        why = ctl.get("why")
        if why:
            g["why"][why] = g["why"].get(why, 0) + 1
        if why == "out_of_range":
            g["out_of_range"] += 1
        if mode in ("shadow", "on"):
            g[mode] += 1
        would = ctl.get("would") if mode == "shadow" else row.get("applied")
        if mode in ("shadow", "on") and would and list(would) != list(knobs.TODAY_LEVELS):
            g["differs"] += 1
        if ctl.get("explored"):
            g["tried"] += 1
        score = (row.get("verdict") or {}).get("score")
        side = "on" if mode == "on" else "today"
        if isinstance(score, (int, float)):
            g[f"v_{side}"].append(float(score))
        h = row.get("human")
        if isinstance(h, dict) and isinstance(h.get("worth"), (int, float)):
            g["answers"] += 1
            g[f"good_{side}"].append(1.0 if float(h["worth"]) > 0 else 0.0)
    out: Dict[str, Dict[str, Any]] = {}
    for key, g in sorted(groups.items()):
        looked = g["shadow"] + g["on"] + g["out_of_range"]
        out[key] = {
            "episodes": g["episodes"], "answers": g["answers"],
            "in_shadow": g["shadow"], "on": g["on"], "tried": g["tried"],
            "differs_share": g["differs"] / (g["shadow"] + g["on"]) if g["shadow"] + g["on"]
            else None,
            "out_of_range_share": g["out_of_range"] / looked if looked else None,
            "verifier_today": _mean(g["v_today"]), "verifier_on": _mean(g["v_on"]),
            "good_today": _mean(g["good_today"]), "answers_today": len(g["good_today"]),
            "good_on": _mean(g["good_on"]), "answers_on": len(g["good_on"]),
            "today_because": g["why"],
        }
    return out


def _pct(x: Optional[float]) -> str:
    return "–" if x is None else f"{100 * x:.0f}%"


def _num(x: Optional[float]) -> str:
    return "–" if x is None else f"{x:.3f}"


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--log", type=Path, default=None)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    got = report(a.log)
    if a.json:
        print(json.dumps(got, indent=1))
        return 0
    if not got:
        print("Nothing in the log from the controller yet (tick Tune the model's settings "
              "from my use, and chat).")
        return 0
    for key, r in got.items():
        print(f"{key}: {r['episodes']} episodes ({r['in_shadow']} in shadow, {r['on']} on, "
              f"{r['tried']} tried), {r['answers']} answers")
        print(f"  the policy would differ from today's on {_pct(r['differs_share'])}; "
              f"outside its range {_pct(r['out_of_range_share'])}")
        print(f"  verifier: today's {_num(r['verifier_today'])}, the policy's "
              f"{_num(r['verifier_on'])}")
        print(f"  Good: {_pct(r['good_today'])} of {r['answers_today']} at today's settings, "
              f"{_pct(r['good_on'])} of {r['answers_on']} with the policy's")
        if r["today_because"]:
            print("  today's settings because: " + ", ".join(
                f"{k} {v}" for k, v in sorted(r["today_because"].items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
