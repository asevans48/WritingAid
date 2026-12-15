#!/usr/bin/env python3
"""X.12: a beat drafted for a podcast and for an article: is it in the form?

The made-up drafting project (``tests/drafting_project.py``; none of the
writer's text) with its kind set to Podcast, then to Journalism; the first
two beats of chapter 7 written as the chat writes them
(``beat_draft.Run.write``).

Figures, for each kind:

* ``in_form``: beats written in the kind's form: a podcast's with speaker
  labels (``HOST:``, ``NARRATOR:``, a name in capitals and a colon) on at
  least a third of its lines; an article's with none, and no cue in
  square brackets;
* ``words``: the words of each beat;
* seconds.

Usage (one model at a time, nothing else running)::

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_kind_form.py --box critic --key-stdin --label kind-box

The prompts as before X.12: run it through ``scripts/measure_x12.py --x12-old``.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tests"))
import measure_tiers as mt  # noqa: E402

KINDS = ("podcast", "journalism")
BEATS = 2
_LABEL = re.compile(r"^\s*[A-Z][A-Z .'’-]{1,30}:")
_CUE = re.compile(r"\[[A-Z-]+:")


def in_form(kind: str, text: str) -> bool:
    lines = [x for x in (text or "").split("\n") if x.strip()]
    if not lines:
        return False
    labelled = sum(1 for x in lines if _LABEL.match(x))
    if kind in ("podcast", "video_series"):
        return labelled >= max(1, len(lines) // 3)
    return labelled == 0 and not _CUE.search(text)


def measure(llm: Any, tier: str) -> Dict[str, Any]:
    import drafting_project as dp
    from src.ai import beat_draft as bd
    from src.models import project_kind as pk
    out: Dict[str, Any] = {}
    for kind in KINDS:
        work = Path(tempfile.mkdtemp(prefix=f"kind-{kind}-"))
        p = dp.build(work)
        pk.set_kind(p, kind)
        pk.set_current(p)
        ch = p.manuscript.chapters[6]
        beats = bd.plan_beats(ch, 900)
        run = bd.Run(p, ch, llm, tier=tier, beats=beats)
        rows: List[Dict[str, Any]] = []
        for k in range(min(BEATS, len(beats))):
            t = time.time()
            text = run.write(k)
            rows.append({"beat": k + 1, "in_form": in_form(kind, text),
                         "words": len(text.split()), "seconds": round(time.time() - t, 1),
                         "text": text})
        out[kind] = {"in_form": sum(r["in_form"] for r in rows), "of": len(rows),
                     "rows": rows}
        pk.set_current(None)
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="kind-form")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    from src.ai import model_tier
    llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
    if llm is None:
        print("The model could not be built.")
        return 2
    tier = args.tier or model_tier.tier_of(llm)
    out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"), "model": args.box or args.model,
                           "tier": tier}
    out.update(measure(llm, tier))
    print(json.dumps({k: ({kk: vv for kk, vv in v.items() if kk != "rows"}
                          if isinstance(v, dict) else v) for k, v in out.items()}, indent=1))
    path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
