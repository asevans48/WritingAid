#!/usr/bin/env python3
"""X.12: seams measured (the join between two beats, written again).

Ten invented joins (a lighthouse keeper's last winter; none of the
writer's text): the last paragraph of one beat and the first of the next,
each first paragraph ending on a summing-up sentence (the fault seams
are asked to mend), most with a line of dialogue and a name to keep.
``beat_seams.smooth`` asks the model.

Figures:

* ``kept``: joins given back whole (every name and line of dialogue
  kept, about the same length: ``beat_seams.keeps``), of ten;
* ``summary_gone``: the thing it must get right: of those kept, the
  summing-up sentence no longer in the join;
* ``notes``: replies holding anything but the prose (a heading, "Here
  is", a note in brackets);
* seconds a request.

Usage (one model at a time, nothing else running)::

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_seams.py --box critic --key-stdin --label seams-box
    venv/bin/python scripts/measure_seams.py --fake     # no model: the figures' shape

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

#: (the end of one beat, its summing-up sentence, the start of the next)
JOINS = [
    ("Owen folded the letter twice and put it under the salt jar. “Spring tide,” he said.",
     "It had been a long evening of hard news.",
     "Nell climbed the ninety steps before the light went grey."),
    ("Nell trimmed the wick and set the glass back on its seat.",
     "In the end, she knew, the lamp was all she had left.",
     "The Thursday boat came round the point with a stranger standing in the bow."),
    ("Penhale tapped the brass rod against the lens. “Eleven inches,” he said. “Short.”",
     "Everything about the visit had made the island feel smaller.",
     "In the oil store he found the casks out of their row."),
    ("Behind the third cask lay a ledger wrapped in sailcloth.",
     "It was a discovery that would change everything.",
     "Nell carried it up to the lamp room and opened it under the light."),
    ("The hand was Owen's: the hooked g, the crossed sevens.",
     "She realised then that nothing between them would be the same.",
     "In the yard Owen was splitting kindling. “I never saw it,” he said before she asked."),
    ("Owen set down the axe and walked to the cliff path without his coat.",
     "The silence between them said more than any quarrel could.",
     "By noon the sky over the point had gone the colour of slate."),
    ("The relief boat stood off the landing, rolling, and could not come in.",
     "It was clear that they were on their own now.",
     "At midnight the lamp guttered and went out."),
    ("Penhale held the lantern while Nell felt for the cracked seat in the dark.",
     "Working together, they had found a kind of trust.",
     "“The rod,” Nell said. “Give me your rod.”"),
    ("The brass rod bent but held, and the lens turned on its bearings again.",
     "All their effort had finally paid off.",
     "At first light the relief boat came in on the slack water."),
    ("Nell walked down to the landing to meet it with the ledger under her arm.",
     "It had been the longest night of her life.",
     "Owen's bunk was empty and his coat was gone from the hook."),
]

_NOTE = re.compile(r"(?im)^\s*(?:#|\*\*|here is|here's|note:|\[|revised|rewritten|the join)")


def measure(llm: Any) -> Dict[str, Any]:
    from src.ai import beat_seams as seams
    rows: List[Dict[str, Any]] = []
    kept = gone = notes = 0
    for i, (end, summary, start) in enumerate(JOINS):
        text = f"{end} {summary}\n\n{start}"
        s = seams.Seam(i, 0, len(text), text)
        t = time.time()
        new = seams.smooth(llm, s, "From the invented chapter “The Last Winter”.")
        ok = new is not None
        kept += ok
        no_summary = ok and summary.rstrip(".") not in new
        gone += no_summary
        has_note = ok and bool(_NOTE.search(new))
        notes += has_note
        rows.append({"join": i + 1, "kept": ok, "summary_gone": no_summary,
                     "note": has_note, "after": new, "seconds": round(time.time() - t, 1)})
    secs = [r["seconds"] for r in rows]
    return {"cases": len(JOINS), "kept": kept, "summary_gone": gone, "notes": notes,
            "seconds_a_request": round(sum(secs) / max(1, len(secs)), 1), "rows": rows}


class Fake:
    model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **kw):
        join = prompt.split("THE JOIN:\n", 1)[1].split("\n\nWrite the join")[0]
        first, _, second = join.partition("\n\n")
        sents = re.split(r"(?<=[.!?”])\s+", first)
        return " ".join(sents[:-1]) + "\n\n" + second


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--label", default="seams")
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
