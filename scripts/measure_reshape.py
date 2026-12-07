#!/usr/bin/env python3
"""A.56: does the Plot model read a reply to a beat's question right?

Twelve made-up replies about the made-up chapter 7 of
``tests/drafting_project.py`` (none of the writer's text), each with the
reading it should get: only an answer (none), a fact of the plan changed
(minor), a different event (major), or the beat not wanted (delete).
Figures: right of 12, by kind; a change read where there was none (the
costly mistake: the plan changed unasked) counted apart; for minor and
major, whether the new description keeps the plan's names.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) WRITINGAID_NO_KEYCHAIN=1 HF_HOME=~/.cache/huggingface HF_HUB_OFFLINE=1 \\
        venv/bin/python scripts/measure_reshape.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label reshape-gemma
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_reshape.py --box critic --key-stdin --label reshape-box
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tests"))
import measure_tiers as mt  # noqa: E402

# (beat index, the reply, the reading it should get)
CASES = [
    (0, "He should be terrified but too proud to cry out.", "none"),
    (0, "Make the dark feel endless; he counts the rats he hears.", "none"),
    (1, "Riach should smell of brandy but be gentle with him.", "none"),
    (2, "Let Riach sound tired rather than cruel.", "none"),
    (1, "It isn't Riach who tends him but the cabin boy, Ransome.", "minor"),
    (0, "He wakes on deck in the rain, not in the hold.", "minor"),
    (2, "Riach says they're bound for Virginia, not the Carolinas.", "minor"),
    (1, "Riach shouldn't come at all. Instead Hoseason comes down, cold and amused, and "
        "tells him he was sold.", "major"),
    (3, "Scrap the move to the forecastle; instead David tries to escape over the side and is "
        "dragged back.", "major"),
    (2, "We don't need this beat; Riach has already told him where they are going.", "delete"),
    (3, "Cut this one, the chapter should end on the Carolinas.", "delete"),
    (1, "Keep it short and plain, with no description of the wound.", "none"),
]


def measure(llm: Any, work: Path) -> Dict[str, Any]:
    import drafting_project as dp
    from src.ai import beat_draft as bd, beat_reshape as br
    p = dp.build(work)
    ch = p.manuscript.chapters[6]
    beats = bd.plan_beats(ch, 2400)
    rows: List[Dict[str, Any]] = []
    for k, reply, want in CASES:
        t = time.time()
        r = br.read(llm, beats[k], k, reply)
        got = "none" if r is None else r.kind
        from src.ai.beat_reshape import _new_names
        names = _new_names(f"{beats[k].get('text')}\n{beats[k].get('description') or ''}", reply)
        rows.append({"beat": k + 1, "reply": reply, "want": want, "got": got,
                     "unreadable": r is None, "title": getattr(r, "title", ""),
                     "description": getattr(r, "description", ""),
                     "change_kept": all(n.lower() in (getattr(r, "description", "") or "").lower()
                                        for n in names) if got in ("minor", "major") else None,
                     "kept_as_change_line": "Change: " in (getattr(r, "description", "") or ""),
                     "seconds": round(time.time() - t, 1)})
    right = sum(r["got"] == r["want"] for r in rows)
    by: Dict[str, List[int]] = {}
    for r in rows:
        by.setdefault(r["want"], [0, 0])
        by[r["want"]][1] += 1
        by[r["want"]][0] += r["got"] == r["want"]
    return {"right": right, "of": len(rows),
            "by_kind": {k: f"{a} of {b}" for k, (a, b) in by.items()},
            "changed_unasked": sum(r["want"] == "none" and r["got"] != "none" for r in rows),
            "missed_changes": sum(r["want"] != "none" and r["got"] == "none" for r in rows),
            "unreadable": sum(r["unreadable"] for r in rows),
            "rows": rows}


class Fake:
    def generate_text(self, prompt, system_prompt="", **kw):
        return json.dumps({"change": "none"})


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--label", default="reshape")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    work = Path(tempfile.mkdtemp(prefix="reshape-"))
    try:
        llm: Any = Fake() if args.fake else (mt.box_model(args.box, key) if args.box
                                             else mt.local_model(args.model))
        if llm is None:
            print("The model could not be built.")
            return 2
        out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"),
                               "model": "fake" if args.fake else (args.box or args.model)}
        out.update(measure(llm, work))
        path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"written {path}: {out['right']} of {out['of']}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
