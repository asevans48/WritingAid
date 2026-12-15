#!/usr/bin/env python3
"""X.12: beat questions measured (the Plot model asks before a beat is written).

Ten invented beats of an invented chapter (a lighthouse keeper's last
winter; none of the writer's text), each with some of its place, its
people and its outcome given. ``beat_questions.ask`` asks the model.

Figures:

* ``shape``: replies that came back as the model's own questions (at most
  two, each a sentence ending in a question mark): not the rules' stand-in
  questions, which ``ask`` gives when the reply cannot be read;
* ``asks_what_is_given``: the thing it must get right: a question about
  what the beat already says (where, when the place is given; who, when
  the people are). Fewer is better;
* seconds a request.

Usage (one model at a time, nothing else running)::

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_beat_questions.py --box critic --key-stdin \\
        --label questions-box
    venv/bin/python scripts/measure_beat_questions.py --fake     # no model: the figures' shape

The prompts as before X.12: run it through ``scripts/measure_x12.py --x12-old``.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure_tiers as mt  # noqa: E402

#: (title, description, place, people, outcome)
BEATS = [
    ("The letter", "Owen reads the Board's letter aloud at the kitchen table.", "the kitchen",
     ["Owen Darrow", "Nell Darrow"], "Nell knows the light will close."),
    ("The climb", "Nell climbs the ninety steps and trims the wick.", "the lamp room",
     ["Nell Darrow"], ""),
    ("The boat", "The inspector steps off the Thursday boat with his brass rod.", "",
     ["Ambrose Penhale"], "Penhale is on the island."),
    ("The measuring", "Penhale measures the lens, the stair and the oil store.", "the oil store",
     [], "He finds the second ledger."),
    ("The ledger", "Nell reads the hidden ledger by the lamp and knows the hand.", "",
     [], ""),
    ("The quarrel", "Nell asks Owen about the ledger; he swears he never saw it.", "the yard",
     ["Nell Darrow", "Owen Darrow"], "They stop speaking."),
    ("The storm", "The spring tide brings the storm early and the relief boat cannot land.",
     "the cliff path", [], ""),
    ("The dark", "The lamp fails at midnight with the storm at its worst.", "the lamp room",
     ["Nell Darrow", "Ambrose Penhale"], ""),
    ("The repair", "Nell and Penhale mend the lamp with the brass rod as a lever.", "",
     ["Nell Darrow", "Ambrose Penhale"], "The light burns again."),
    ("The morning", "At first light the relief boat lands and Owen is gone.", "the landing",
     [], ""),
]

_WHERE = re.compile(r"(?i)\bwhere\b")
_WHO = re.compile(r"(?i)^\s*who\b|\bwho (?:is|else|are) (?:there|in|present)\b")


def _beat(i: int) -> Dict[str, Any]:
    t, d, place, people, outcome = BEATS[i]
    return {"id": f"q{i}", "text": t, "description": d, "place": place, "people": people,
            "outcome": outcome, "words": 300}


def measure(llm: Any) -> Dict[str, Any]:
    from src.ai import beat_questions as bq
    n = len(BEATS)
    context = "THE CHAPTER'S BEATS:\n" + "\n".join(f"{i + 1}. {b[0]}" for i, b in enumerate(BEATS))
    rows: List[Dict[str, Any]] = []
    shape = given = 0
    for k in range(n):
        beat = _beat(k)
        t = time.time()
        qs = bq.ask(llm, beat, k, n, context=context)
        own = qs != bq.rules(beat, k, n) and 1 <= len(qs) <= bq.MOST \
            and all(q.strip().endswith("?") for q in qs)
        asks = [q for q in qs if (beat["place"] and _WHERE.search(q))
                or (beat["people"] and _WHO.search(q))]
        shape += own
        given += len(asks) if own else 0
        rows.append({"beat": k + 1, "questions": qs, "own": own, "asks_what_is_given": asks,
                     "seconds": round(time.time() - t, 1)})
    secs = [r["seconds"] for r in rows]
    return {"cases": n, "shape": shape, "asks_what_is_given": given,
            "seconds_a_request": round(sum(secs) / max(1, len(secs)), 1), "rows": rows}


class Fake:
    model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **kw):
        return json.dumps({"questions": ["What does Nell feel as it ends?"]})


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--label", default="questions")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    llm = Fake() if args.fake else (mt.box_model(args.box, key) if args.box
                                    else mt.local_model(args.model))
    if llm is None:
        print("The model could not be built.")
        return 2
    out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"),
                           "model": "fake" if args.fake else (args.box or args.model)}
    out.update(measure(llm))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
    if args.fake:
        return 0
    path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
