"""Score the timeline check (piece F.9) on the marked nonfiction passages.

    venv/bin/python scripts/score_timeline.py            # prints the table
    venv/bin/python scripts/score_timeline.py --json     # the numbers

Reads ``benchmark/nonfiction/timeline.json``. Each passage is read as the
Critique reads a chapter for its kind (a podcast's cues and speaker labels
blanked, ``script_marks.mask``), against its own dated ``events``, by
``timeline_checks.find``. Scored as Q.2 scores the style checks
(``score_checks._judge_against_marks``): a flag over a right mark is right;
any other flag is wrong.

The target (decision 3): at least 4 in 5 flags right and at most 3 flags per
1,000 words on the clean passages (those with no right mark). While the
check meets both it runs with the Critique's continuity check for a true
story with dated events (``timeline_checks.meets``, from ``SCORES``, which a
test keeps equal to this script's figures). No model; nothing is written.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

DATA = ROOT / "benchmark" / "nonfiction" / "timeline.json"
TARGET_PRECISION = 0.8
TARGET_CLEAN_RATE = 3.0


def stand_in(kind: str) -> Any:
    return SimpleNamespace(project_kind=kind, true_story=True, characters=[])


def events_of(passage: Dict[str, Any]) -> List[Any]:
    from src.utils import timeline_checks as tc
    out = []
    for i, e in enumerate(passage.get("events", [])):
        w = tc.parse_date(e.get("date", ""))
        if w is not None:
            out.append(tc.Event(f"e{i}", e["title"], w))
    return out


def flags(passage: Dict[str, Any]) -> List[Dict[str, Any]]:
    from src.data import script_marks
    from src.utils import timeline_checks as tc
    project = stand_in(passage.get("kind", "journalism"))
    text = script_marks.mask(project, passage["text"])
    return [{"kind": "timeline", "start": c.start, "end": c.end, "text": c.quote,
             "what": c.what} for c in tc.find(text, events_of(passage))]


def score(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    from score_checks import _add, _judge_against_marks
    data = data or json.loads(DATA.read_text(encoding="utf-8"))
    total: Dict[str, Dict[str, int]] = {"timeline": {}}
    words = clean_words = clean_flags = 0
    wrong: List[str] = []
    missed: List[str] = []
    for p in data["passages"]:
        found = flags(p)
        _add(total, _judge_against_marks(p["text"], p["marks"], found, ["timeline"]))
        n = len(p["text"].split())
        words += n
        if not any(m["flag"] for m in p["marks"]):
            clean_words += n
            clean_flags += len(found)
        for f in found:
            if not _judge_against_marks(p["text"], p["marks"], [f], ["timeline"])["timeline"]["right"]:
                wrong.append(f"{p['id']}: {f['text'][:60]}")
        for m in p["marks"]:
            if m["flag"] and _judge_against_marks(p["text"], [m], found,
                                                  ["timeline"])["timeline"]["missed"]:
                missed.append(f"{p['id']}: {m['text'][:60]}")
    t = total["timeline"]
    right, wrong_n = t.get("right", 0), t.get("wrong", 0)
    marked, miss = t.get("marked_right", 0), t.get("missed", 0)
    precision = right / (right + wrong_n) if right + wrong_n else None
    rate = 1000 * clean_flags / clean_words if clean_words else 0.0
    return {"passages": len(data["passages"]), "words": words, "right": right,
            "wrong": wrong_n, "marked_right": marked, "missed": miss,
            "precision": precision, "recall": (marked - miss) / marked if marked else None,
            "clean_rate": round(rate, 1), "clean_words": clean_words,
            "meets": precision is not None and precision >= TARGET_PRECISION
            and rate <= TARGET_CLEAN_RATE,
            "wrong_examples": wrong, "missed_examples": missed}


def table(res: Dict[str, Any]) -> str:
    def pct(x):
        return "—" if x is None else f"{x:.0%}"
    found = res["marked_right"] - res["missed"]
    return "\n".join([
        f"{res['passages']} marked nonfiction passages, {res['words']} words.", "",
        "| Check | Flags right | Found | Clean, per 1,000 | Target |",
        "|---|---|---|---|---|",
        f"| Told differently from the timeline | {pct(res['precision'])} ({res['right']} of "
        f"{res['right'] + res['wrong']}) | {pct(res['recall'])} ({found} of "
        f"{res['marked_right']}) | {res['clean_rate']} | "
        f"{'meets' if res['meets'] else 'below'} |"])


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", action="store_true", help="print the numbers as JSON")
    args = ap.parse_args(argv)
    res = score()
    if args.json:
        print(json.dumps(res, indent=1))
        return 0
    print(table(res))
    for w in res["wrong_examples"]:
        print(f"  wrong: {w}")
    for m in res["missed_examples"]:
        print(f"  missed: {m}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
