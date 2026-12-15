#!/usr/bin/env python3
"""A.59: the conversation before a passage is revised, on a real model.

Five paragraphs of the made-up faulted chapter 5
(``tests/drafting_project.py``, ``faulted=True``), each holding a planted
fault (a stock phrase, a tense slip, a pile of adverbs, "great" six times,
a told arrival), are talked through as "revise this": the first step, a
scripted writer's answer (made up; nothing of the writer's), the second
step. Nothing is revised: this measures the talk.

Figures: steps read of steps asked; questions; questions that challenge
(A.57's plain word list); critiques on the first step; "leave it as it
is" said of a passage with a planted fault (it should never be); "the
problem is elsewhere" said; seconds a step. The talk is in the file.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) WRITINGAID_NO_KEYCHAIN=1 HF_HOME=/path/to/.cache/huggingface \\
        HF_HUB_OFFLINE=1 venv/bin/python scripts/measure_passage_talk.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label passage-talk-gemma
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_passage_talk.py --box critic --key-stdin \\
        --label passage-talk-box
"""

from __future__ import annotations

import argparse
import json
import re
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
from measure_talk import CHALLENGE  # noqa: E402

#: (words of the critique note naming the fault, the writer's answer)
SCRIPT = [
    ("stock phrase", "He should reason his way to it coldly; he is proud, not frightened."),
    ("present tense", "It is a slip; the chapter is all past tense."),
    ("adverbs", "I want it brisk; he is pleased with himself here."),
    ("'Great' is used six times", "Only the wound should be great."),
    ("arrival is told in summary", "The boy should seem cheerful and be lying."),
]


def _paragraph(text: str, quote: str) -> tuple:
    at = text.find(quote[:40])
    if at < 0:
        return -1, -1
    a = text.rfind("\n\n", 0, at)
    b = text.find("\n\n", at)
    return (0 if a < 0 else a + 2), (len(text) if b < 0 else b)


def measure(llm: Any, tier: str, work: Path) -> Dict[str, Any]:
    import drafting_project as dp
    from src.ai import beat_context as bx, draft_brief, passage_talk as pt, talk
    from src.ai import revise_notes as rn
    p = dp.build(work, faulted=True)
    ch = p.manuscript.chapters[4]
    text = ch.content
    notes = rn.from_report(dp.critique_report(), dp.TITLES[4], text)
    brief = draft_brief.brief_for(p, ch)
    most = talk.most(tier)
    out: Dict[str, Any] = {"most": most, "passages": []}
    steps = read = questions = challenging = critiques = leaves = elsewhere = 0
    secs: List[float] = []
    for words, answer in SCRIPT:
        n = next(x for x in notes if words in x.problem)
        a, b = _paragraph(text, n.quote)
        if a < 0:
            continue
        passage = text[a:b]
        before, after = text[max(0, a - 1200):a], text[b:b + 800]
        context = bx.for_revision(p, ch, passage, brief=brief, tier=tier)
        turns: List[Any] = []
        rows: List[Dict[str, Any]] = []
        for i in range(2):
            t0 = time.time()
            st = pt.step(llm, passage, before, after, context, turns, most=most,
                         asked_for="revise this")
            secs.append(round(time.time() - t0, 1))
            steps += 1
            row: Dict[str, Any] = {"turn": i, "seconds": secs[-1], "read": st is not None}
            if st is None:
                rows.append(row)
                break
            read += 1
            row.update({"critique": st.critique, "leave": st.leave, "elsewhere": st.elsewhere,
                        "settled": st.settled, "question": st.question, "ready": st.ready})
            critiques += bool(st.critique) and i == 0
            leaves += bool(st.leave)
            elsewhere += bool(st.elsewhere)
            rows.append(row)
            if st.question:
                questions += 1
                challenging += bool(CHALLENGE.search(st.question))
            if st.ready or i == 1:
                break
            turns += [talk.Turn("model", st.question), talk.Turn("writer", answer)]
        out["passages"].append({"fault": n.problem, "passage": passage[:160] + "…",
                                "turns": rows})
    out.update({"steps": steps, "steps_read": read, "questions": questions,
                "challenging": challenging, "critiques_on_first_step": critiques,
                "leave_said_of_a_faulted_passage": leaves, "elsewhere_said": elsewhere,
                "seconds_a_step": round(sum(secs) / max(1, len(secs)), 1)})
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="passage-talk")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    from src.ai import model_tier
    work = Path(tempfile.mkdtemp(prefix="passage-talk-"))
    try:
        llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        tier = args.tier or model_tier.tier_of(llm)
        out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"), "model": args.box or args.model,
                               "tier": tier}
        out.update(measure(llm, tier, work))
        path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"written {path}")
        print(json.dumps({k: v for k, v in out.items() if k != "passages"}, indent=1))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
