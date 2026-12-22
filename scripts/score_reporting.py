#!/usr/bin/env python3
"""Score the check "Not in your reporting" (piece Z.4) on invented reporting.

    venv/bin/python scripts/score_reporting.py            # the table
    venv/bin/python scripts/score_reporting.py --json     # the numbers
    venv/bin/python scripts/score_reporting.py --show     # every miss and wrong listing

Reads ``benchmark/nonfiction/reporting.json``: twelve invented pieces, each
with its outline cards, a text written from them, and what the author
planted in the text that is not in the cards (figures, names, dates,
quotations new or changed). Runs ``not_in_reporting.missing(text, cards)``.

* A planted item is **found** when a listed item's words and its words
  overlap (one holds the other, compared without case or quote marks).
* A listed item that overlaps nothing planted is **wrong**.

The target (Z.4): at least nine in ten of what was planted found, and at most
one listed wrongly per 500 words of text. The figures go in
``not_in_reporting.SCORES``. No model; nothing is written.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DATA = ROOT / "benchmark" / "nonfiction" / "reporting.json"


def _norm(t: str) -> str:
    from src.utils import quote_finder as qf
    return qf.normal(t)


def _overlap(a: str, b: str) -> bool:
    a, b = _norm(a), _norm(b)
    return bool(a) and bool(b) and (a in b or b in a)


def score(data: Dict[str, Any] = None) -> Dict[str, Any]:
    from src.utils import not_in_reporting as nr
    data = data or json.loads(DATA.read_text(encoding="utf-8"))
    found = planted = wrong = words = 0
    misses: List[str] = []
    wrongs: List[str] = []
    for i, piece in enumerate(data["pieces"], 1):
        listed = nr.missing(piece["text"], piece["cards"])
        words += len(piece["text"].split())
        marks = piece["planted"]
        planted += len(marks)
        for m in marks:
            if any(_overlap(x.item.words, m["words"]) for x in listed):
                found += 1
            else:
                misses.append(f"{i} {piece['form']}: missed {m['kind']} “{m['words']}”")
        for x in listed:
            if not any(_overlap(x.item.words, m["words"]) for m in marks):
                wrong += 1
                wrongs.append(f"{i} {piece['form']}: wrongly listed {x.item.kind} “{x.item.words}”")
    return {"found": found, "planted": planted, "wrong": wrong, "words": words,
            "wrong_per_500": round(wrong * 500.0 / max(1, words), 2),
            "misses": misses, "wrongs": wrongs}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    s = score()
    if a.json:
        print(json.dumps({k: v for k, v in s.items() if k not in ("misses", "wrongs")}))
        return 0
    print(f"found {s['found']} of {s['planted']} planted "
          f"({100.0 * s['found'] / max(1, s['planted']):.0f}%); "
          f"{s['wrong']} listed wrongly in {s['words']} words ({s['wrong_per_500']} per 500)")
    ok = s["found"] >= 0.9 * s["planted"] and s["wrong_per_500"] <= 1.0
    print("meets the target (9 in 10 found, at most 1 wrong per 500 words): "
          + ("yes" if ok else "no"))
    if a.show:
        for line in s["misses"] + s["wrongs"]:
            print("  " + line)
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if data.get("held_out"):
        h = score({"pieces": data["held_out"]})
        print(f"held out ({len(data['held_out'])} pieces): found {h['found']} of {h['planted']}; "
              f"{h['wrong']} listed wrongly in {h['words']} words ({h['wrong_per_500']} per 500)")
        if a.show:
            for line in h["misses"] + h["wrongs"]:
                print("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
