#!/usr/bin/env python3
"""A.57: the conversation before a beat, on a real model.

A scripted writer (made-up replies; nothing of the writer's) talks through
beats 2 and 4 of the made-up chapter 7 (``tests/drafting_project.py``).
Each beat has four replies; the third changes the event, the fourth says
to write it. The beats are not written: this measures the talk.

Figures: steps read (JSON that is a step) of steps asked; questions that
end in a question mark; questions that challenge (ask why, whether the
beat earns its place, a stronger choice, what changes) by a plain word
list; whether the changing reply was read as a change; the turn the
model said it was ready; seconds a step. The talk itself is in the file,
to be read.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) WRITINGAID_NO_KEYCHAIN=1 HF_HOME=~/.cache/huggingface HF_HUB_OFFLINE=1 \\
        venv/bin/python scripts/measure_talk.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label talk-gemma
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_talk.py --box critic --key-stdin --label talk-box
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

REPLIES = {
    1: ["He wants to know where he is and who did this to him.",
        "Riach is kind because he drinks and feels guilty about what was done; he won't say "
        "much.",
        "I think Riach shouldn't tend him at all. Instead it's Hoseason who comes down, amused, "
        "and lets slip that he was sold.",
        "That's enough, write it."],
    3: ["David is numb; the forecastle is worse than the hold, crowded and loud.",
        "Ransome is a boy who boasts; he shows David the brutality as if it were normal.",
        "Maybe the move should be David's own choice: he asks to go forward to be near the "
        "deck and a chance of escape.",
        "write it"],
}
CHALLENGE = re.compile(r"\b(why|earn\w*|instead|stronger|what changes|does (?:it|this|he|she) "
                       r"(?:need|matter)|is (?:it|this) needed|repeat\w*|what if|risk\w*|"
                       r"really|point of|purpose|at stake|cost)\b", re.I)


def measure(llm: Any, tier: str, work: Path) -> Dict[str, Any]:
    import drafting_project as dp
    from src.ai import beat_draft as bd, beat_talk as bt, talk
    p = dp.build(work)
    ch = p.manuscript.chapters[6]
    beats = bd.plan_beats(ch, 2400)
    most = talk.most(tier)
    context = "THE CHAPTER'S BEATS:\n" + "\n".join(f"{i + 1}. {b['text']}"
                                                   for i, b in enumerate(beats))
    out: Dict[str, Any] = {"most": most, "beats": []}
    steps = read = questions = marked = challenging = over_read = 0
    for k, replies in REPLIES.items():
        turns: List[Any] = []
        rows: List[Dict[str, Any]] = []
        ready_at = None
        change_read = None
        for i in range(len(replies) + 1):
            t = time.time()
            st = bt.step(llm, beats[k], k, len(beats), context, turns, most=most)
            steps += 1
            row: Dict[str, Any] = {"turn": i, "seconds": round(time.time() - t, 1),
                                   "read": st is not None}
            if st is None:
                rows.append(row)
                break
            read += 1
            row.update({"question": st.question, "ready": st.ready, "settled": st.settled,
                        "reading": None if st.reading is None else
                        {"kind": st.reading.kind, "title": st.reading.title,
                         "description": st.reading.description}})
            if i == 3:                                   # the reply that changes the event
                change_read = st.reading.kind if st.reading else "none"
            elif i > 0 and st.reading is not None:
                over_read += 1                           # a change read where there was none
            rows.append(row)
            if st.ready:
                ready_at = i
                break
            questions += 1
            marked += st.question.endswith("?")
            challenging += bool(CHALLENGE.search(st.question))
            turns.append(talk.Turn("model", st.question))
            if i >= len(replies):
                break
            turns.append(talk.Turn("writer", replies[i]))
        out["beats"].append({"beat": k + 1, "title": beats[k]["text"], "ready_at_turn": ready_at,
                             "change_read_as": change_read, "turns": rows})
    secs = [r["seconds"] for b in out["beats"] for r in b["turns"]]
    out.update({"steps": steps, "steps_read": read, "questions": questions,
                "ending_in_a_question_mark": marked, "challenging": challenging,
                "changes_read_where_there_were_none": over_read,
                "seconds_a_step": round(sum(secs) / max(1, len(secs)), 1)})
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="talk")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    from src.ai import model_tier
    work = Path(tempfile.mkdtemp(prefix="talk-"))
    try:
        llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        tier = args.tier or model_tier.tier_of(llm)
        if args.tier:                    # X.12: the model is that tier for the prompts too
            from src.ai import model_limits                 # (a choice kept in the scratch home)
            model_limits.set_tier(model_tier.key_of(llm), args.tier)
        out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"), "model": args.box or args.model,
                               "tier": tier}
        out.update(measure(llm, tier, work))
        path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"written {path}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
