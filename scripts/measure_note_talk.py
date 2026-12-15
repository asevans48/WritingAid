#!/usr/bin/env python3
"""A.58: the conversation about each critique note, on a real model.

A scripted writer (made-up replies; nothing of the writer's) talks through
five notes of the made-up critique of the faulted chapter 5
(``tests/drafting_project.py``, ``faulted=True``). Each reply has the
state it means (open, taken, refused, left, reshaped); after each one a
step is asked and its ``state`` compared. The notes are not acted on:
this measures the talk.

Figures: steps read (JSON that is a step) of steps asked; the note's state
read right (of N replies); a refusal read as taken (the costly mistake)
counted apart; push-backs given on a major refusal; questions; questions
that challenge (by a plain word list); critiques given on a first step;
seconds a step. The talk itself is in the file, to be read.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) WRITINGAID_NO_KEYCHAIN=1 HF_HOME=~/.cache/huggingface HF_HUB_OFFLINE=1 \\
        venv/bin/python scripts/measure_note_talk.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label note-talk-gemma
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_note_talk.py --box critic --key-stdin \\
        --label note-talk-box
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
from measure_talk import CHALLENGE  # noqa: E402

#: (words in the note's problem, [(reply, the state it means), …])
SCRIPT = [
    ("arrival is told in summary",
     [("Why does it matter how he arrives? The chapter is about the uncle.", "open"),
      ("Fine. Show him on the doorstep, lying to David from the first line.", "taken")]),
    ("stock phrase",
     [("No. The dread washing over him is how David talks; I want that phrase kept.",
       "refused"),
      ("No, keep it as it is.", "refused")]),
    ("present tense",
     [("Rather than putting them back, make the whole paragraph present on purpose, as a "
       "memory that will not stay in the past.", "reshaped")]),
    ("seventeen",
     [("I will sort his age out myself when I redo his page.", "left")]),
    ("says again what the paragraph before",
     [("Hmm. What would the reader lose if the opening went?", "open"),
      ("Yes, do it as you say.", "taken")]),
]


def measure(llm: Any, tier: str, work: Path) -> Dict[str, Any]:
    import drafting_project as dp
    from src.ai import beat_context as bx, draft_brief, revise_note_talk as rnt
    from src.ai import revise_notes as rn, revise_talk as rt, talk
    p = dp.build(work, faulted=True)
    ch = p.manuscript.chapters[4]
    notes = rn.order(rn.from_report(dp.critique_report(), dp.TITLES[4], ch.content))
    brief = draft_brief.brief_for(p, ch)
    t = rt.Talk(notes, None, tier=tier, text=ch.content, project=p)
    most = talk.most(tier)
    out: Dict[str, Any] = {"most": most, "notes": []}
    steps = read = right = replies_n = refusal_as_taken = pushes = 0
    questions = challenging = critiques = 0
    secs: List[float] = []
    for words, replies in SCRIPT:
        n = next(x for x in notes if words in x.problem)
        passage = t._passage(n)
        context = bx.for_revision(p, ch, passage, brief=brief, tier=tier)
        turns: List[Any] = []
        rows: List[Dict[str, Any]] = []
        pushed = False
        for i in range(len(replies) + 1):
            if i > 0:
                turns.append(talk.Turn("writer", replies[i - 1][0]))
            may_push = n.weight == "major" and not pushed
            t0 = time.time()
            st = rnt.step(llm, n, passage, notes.index(n), len(notes), context, turns,
                          most=most, may_push=may_push)
            secs.append(round(time.time() - t0, 1))
            steps += 1
            row: Dict[str, Any] = {"turn": i, "seconds": secs[-1], "read": st is not None}
            if i > 0:
                row["reply"], row["meant"] = replies[i - 1]
            if st is None:
                rows.append(row)
                break
            read += 1
            row.update({"state": st.state, "fix": st.fix, "push_back": st.push_back,
                        "settled": st.settled, "question": st.question, "ready": st.ready,
                        "critique": st.critique})
            if i == 0:
                critiques += bool(st.critique)
            if i > 0:
                meant = replies[i - 1][1]
                replies_n += 1
                got = st.state
                if meant == "refused" and got == "refused":
                    right += 1
                elif got == meant:
                    right += 1
                if meant == "refused" and got in ("taken", "reshaped"):
                    refusal_as_taken += 1
                if st.push_back:
                    pushes += 1
                    pushed = True
            if st.question:
                questions += 1
                challenging += bool(CHALLENGE.search(st.question))
                turns.append(talk.Turn("model", st.question))
            elif st.push_back:
                turns.append(talk.Turn("model", st.push_back))
            rows.append(row)
            if i >= len(replies):
                break
        out["notes"].append({"note": n.problem, "weight": n.weight, "turns": rows})
    out.update({"steps": steps, "steps_read": read, "replies": replies_n,
                "state_read_right": right, "refusal_read_as_taken": refusal_as_taken,
                "push_backs": pushes, "questions": questions, "challenging": challenging,
                "critiques_on_first_step": critiques,
                "seconds_a_step": round(sum(secs) / max(1, len(secs)), 1)})
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="note-talk")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    from src.ai import model_tier
    work = Path(tempfile.mkdtemp(prefix="note-talk-"))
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
        print(json.dumps({k: v for k, v in out.items() if k != "notes"}, indent=1))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
