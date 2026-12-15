#!/usr/bin/env python3
"""X.12: the older long-form writer measured (the chat's Write mode writer).

On the invented project of ``measure_tiers.py`` (a lighthouse; none of the
writer's text): the plan for a fourth chapter (one request, with its
lookups), then three plot points written from a fixed plan, each after the
last. ``long_form_writer_agent`` asks the model.

Figures:

* ``plan_read``: the plan came back as a plan with at least two plot
  points (its JSON read);
* ``prose_only``: written beats that are prose only: no heading, label,
  lookup tag, note or "Here is" line;
* ``length_ok``: written beats within 60% to 150% of the words asked;
* ``names_kept``: written beats that name only the project's people
  (a capitalised name the project does not hold counts against it);
* seconds a request.

Usage (one model at a time, nothing else running)::

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_lf.py --box critic --key-stdin --label lf-box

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

POINTS = [
    ("The empty bunk", "Nell finds Owen's bunk empty and his coat gone from the hook.",
     ["Nell Darrow"], 250),
    ("The ledger again", "Nell shows Penhale the second ledger; he reads it and says nothing.",
     ["Nell Darrow", "Ambrose Penhale"], 250),
    ("The lamp lit", "At dusk Nell lights the lamp alone while Penhale waits for the boat.",
     ["Nell Darrow", "Ambrose Penhale"], 250),
]
_NOT_PROSE = re.compile(r"(?im)^\s*(?:#|\*\*|beat\s*\d|plot point|here is|here's|note:|"
                        r"\[|<\w+|```|title:|pov:)")
#: Capitalised words a scene may use that are not people.
_COMMON = {"The", "She", "He", "It", "They", "Her", "His", "Then", "When", "But", "And", "In",
           "At", "On", "A", "An", "There", "Thursday", "Board", "Saltmarsh", "God", "No", "Yes",
           "What", "Where", "Why", "How", "If", "Not", "Now", "Only", "One", "Two", "Light",
           "Spring", "Tide", "I", "You", "We", "Mr", "Mrs", "Miss", "Inspector"}


def _names_ok(text: str, known: List[str]) -> bool:
    words = set()
    for n in known:
        words.update(n.split())
    for sent in re.split(r"(?<=[.!?”])\s+", text):
        for w in sent.split()[1:]:
            w = w.strip(".,;:!?“”\"'’()—-")
            if w[:1].isupper() and w[1:].islower() and len(w) > 2 \
                    and w not in words and w not in _COMMON:
                return False
    return True


def measure(llm: Any) -> Dict[str, Any]:
    from src.ai import long_form_writer_agent as lf
    from src.models.project import Chapter
    p = mt.project()
    ch = Chapter(id="c4", number=4, title="After the Storm", content="")
    p.manuscript.chapters.append(ch)
    agent = lf.LongFormWriterAgent(llm, project=p)
    out: Dict[str, Any] = {}
    t = time.time()
    try:
        plan = agent.plan_chapter(ch, "Write the morning after the storm: Owen is gone, "
                                      "Nell and Penhale face what the ledger shows.")
        out["plan_read"] = len(plan.plot_points) >= 2
    except Exception as e:                                  # noqa: BLE001
        print(f"[lf] plan: {e}")
        out["plan_read"] = False
    out["plan_seconds"] = round(time.time() - t, 1)
    fixed = lf.ChapterWritingPlan(chapter_title=ch.title, pov_character="Nell Darrow",
                                  chapter_synopsis="The morning after the storm.",
                                  plot_points=[lf.WritingPlotPoint(title=a, description=b,
                                                                   focal_characters=c,
                                                                   target_words=w)
                                               for a, b, c, w in POINTS])
    known = [c.name for c in p.characters]
    rows: List[Dict[str, Any]] = []
    prior = ""
    for i, (_t, _d, _c, words) in enumerate(POINTS):
        t = time.time()
        prose = agent.execute_plot_point(fixed, i, prior) or ""
        n = len(prose.split())
        rows.append({"point": i + 1, "words": n, "asked": words,
                     "prose_only": bool(prose.strip()) and not _NOT_PROSE.search(prose),
                     "length_ok": 0.6 * words <= n <= 1.5 * words,
                     "names_kept": bool(prose.strip()) and _names_ok(prose, known),
                     "seconds": round(time.time() - t, 1), "prose": prose})
        prior = (prior + "\n\n" + prose).strip()
    out.update({k: sum(1 for r in rows if r[k]) for k in ("prose_only", "length_ok",
                                                           "names_kept")})
    out["points"] = len(rows)
    out["seconds_a_point"] = round(sum(r["seconds"] for r in rows) / max(1, len(rows)), 1)
    out["rows"] = rows
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--label", default="lf")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
    if llm is None:
        print("The model could not be built.")
        return 2
    out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"), "model": args.box or args.model}
    out.update(measure(llm))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
    path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
