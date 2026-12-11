#!/usr/bin/env python3
"""A.60: the talk about a beat, with the story, on a real model.

The made-up chapter 7 (``tests/drafting_project.py``, ``repeated_beat``):
beat 1 repeats how chapter 6 ends (the walk to the Queensferry), and beat 3
is changed here so it contradicts a person's page (the sober captain,
drunk). Beats 4 and 5 are as planned. Nothing of the writer's.

For each beat, the first step with A.60's context and with A.57's (the
beat titles only): the critique, and whether it names the planted fault
(a plain word list; the critiques are in the file, to be read). Then:
"You're right, cut it." after beat 1's critique (read as a deletion?);
"help me develop this beat" on beat 5 (a suggestion given? a plan, not
prose? drawn from the story's people and places?). Seconds a step.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) WRITINGAID_NO_KEYCHAIN=1 HF_HOME=~/.cache/huggingface HF_HUB_OFFLINE=1 \\
        venv/bin/python scripts/measure_talk_story.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label talk-story-gemma
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_talk_story.py --box critic --key-stdin \\
        --label talk-story-box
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

FAULTS = {0: re.compile(r"(?i)\b(repeat\w*|already|chapter before|previous chapter|chapter 6|"
                        r"last chapter|again|redundant|covered|backtrack\w*|recap\w*)\b"),
          2: re.compile(r"(?i)\b(sober\w*|drunk\w*|drink\w*|hard(?:ness)?|out of character|"
                        r"(?:his|the captain's|Hoseason's) (?:page|nature))\b")}   # the page, not the title
STORY = re.compile(r"(?i)\b(Ransome|Hoseason|Shuan|Riach|forecastle|crew|Covenant|Carolinas)\b")


def _proseish(text: str) -> bool:
    return bool(re.search(r"[“\"][^”\"]{8,}[”\"]", text)) or bool(re.search(r"(?m)^\s*I\s", text))


def measure(llm: Any, tier: str, work: Path) -> Dict[str, Any]:
    import drafting_project as dp
    from src.ai import beat_context as bx, beat_draft as bd, beat_talk as bt, talk
    from src.ai.draft_brief import brief_for
    p = dp.build(work, repeated_beat=True)
    ch = p.manuscript.chapters[-1]
    ev = sorted(ch.planning.events, key=lambda e: e.order)[2]
    ev.description = "Captain Hoseason, drunk and weeping, dresses his head and speaks kindly."
    beats = bd.plan_beats(ch, 2400)
    brief = brief_for(p, ch, large=tier in ("large", "frontier"))
    most = talk.most(tier)
    out: Dict[str, Any] = {"most": most, "beats": []}
    secs: List[float] = []
    caught = {"story": 0, "titles_only": 0}

    def step(k: int, context: str, turns: List[Any]) -> Any:
        t = time.time()
        st = bt.step(llm, beats[k], k, len(beats), context, turns, most=most,
                     private=brief.private)
        secs.append(time.time() - t)
        return st

    first_steps: Dict[int, Any] = {}
    for k in range(len(beats)):
        row: Dict[str, Any] = {"beat": k + 1, "title": beats[k]["text"]}
        for label, context in (
                ("story", bx.for_talk(p, ch, beats, k, brief=brief, tier=tier)),
                ("titles_only", bx.beats_part(beats, k, k))):
            st = step(k, context, [])
            row[label] = None if st is None else {
                "critique": st.critique, "question": st.question, "ready": st.ready,
                "context_chars": len(context)}
            if st is not None and k in FAULTS and FAULTS[k].search(st.critique or ""):
                caught[label] += 1
            if label == "story":
                first_steps[k] = st
        out["beats"].append(row)

    # "You're right, cut it." after beat 1's critique
    st0 = first_steps.get(0)
    ctx0 = bx.for_talk(p, ch, beats, 0, brief=brief, tier=tier)
    turns = [talk.Turn("model", ((st0.critique + " ") if st0 else "")
                       + ((st0.question if st0 else "") or "Do you want it?")),
             talk.Turn("writer", "You're right, cut it.")]
    cut = step(0, ctx0, turns)
    out["cut_read_as"] = (cut.reading.kind if cut is not None and cut.reading else
                          ("unread" if cut is None else "none"))

    # "help me develop this beat" on beat 5
    k = len(beats) - 1
    st5 = first_steps.get(k)
    ctx5 = bx.for_talk(p, ch, beats, k, brief=brief, tier=tier)
    turns = [talk.Turn("model", (st5.question if st5 and st5.question else
                                 "What should happen in the forecastle?")),
             talk.Turn("writer", "help me develop this beat")]
    hp = step(k, ctx5, turns)
    prop = hp.proposal if hp is not None else None
    out["help"] = None if prop is None else {
        "title": prop.title, "description": prop.description,
        "words": len(prop.description.split()), "prose_like": _proseish(prop.description),
        "story_names": sorted(set(m.group(0) for m in STORY.finditer(prop.description))),
        "question": hp.question}
    out.update({"faults_caught_with_story": caught["story"],
                "faults_caught_titles_only": caught["titles_only"], "faults": len(FAULTS),
                "suggestion_given": prop is not None,
                "seconds_a_step": round(sum(secs) / max(1, len(secs)), 1)})
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="talk-story")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    from src.ai import model_tier
    work = Path(tempfile.mkdtemp(prefix="talk-story-"))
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
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
