#!/usr/bin/env python3
"""A.55: a chapter written beat by beat, as the chat does it, measured.

The made-up drafting project (``tests/drafting_project.py``), chapter 7,
its four beats: the recommended length taken; the questions asked about
each beat (the model's own, or the rules' when its reply could not be
read); beats 1 and 3 answered with a made-up answer holding a detail the
plan does not (is it in the beat?), beats 2 and 4 written without one;
then "improve the transitions".

Figures: each beat's words against those asked, whether it ends on a
whole sentence, a summary ending found and mended, an opening that repeats
the last beat's last sentence; the chapter's words against the length
taken; the joins found and smoothed (every name and line of dialogue
kept); requests and seconds. The chapter itself goes in the file too, to
be read.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) WRITINGAID_NO_KEYCHAIN=1 HF_HOME=~/.cache/huggingface HF_HUB_OFFLINE=1 \\
        venv/bin/python scripts/measure_beats.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label beats-gemma
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_beats.py --box <model> --key-stdin --label beats-box
    venv/bin/python scripts/measure_beats.py --fake          # no model: the figures' shape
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

ANSWERS = {0: ("He should be terrified but too proud to cry out; he counts the rats he can hear "
               "to keep himself calm.", re.compile(r"\brats?\b", re.I)),
           2: ("Riach sounds tired rather than cruel, and he mentions the tobacco fields.",
               re.compile(r"\btobacco\b", re.I))}


def _last_sentence(text: str) -> str:
    from src.ai import beat_draft as bd
    s = bd._sentences(text)
    return s[-1] if s else ""


def _first_sentence(text: str) -> str:
    from src.ai import beat_draft as bd
    s = bd._sentences(text)
    return s[0] if s else ""


def measure(llm: Any, tier: str, work: Path) -> Dict[str, Any]:
    import drafting_project as dp
    from src.ai import beat_draft as bd, beat_questions as bq, beat_seams as seams
    p = dp.build(work)
    ch = p.manuscript.chapters[6]
    want, why = bd.suggest_length(p, ch, bd.plan_beats(ch))
    beats = bd.plan_beats(ch, want)
    run = bd.Run(p, ch, llm, tier=tier, beats=beats)
    mends = {"n": 0}
    plain_mend = run._mend_ending

    def mend(k, text):
        mends["n"] += 1
        return plain_mend(k, text)
    run._mend_ending = mend
    lander = bd.Lander(p, ch)
    out: Dict[str, Any] = {"length_recommended": want, "why": why, "beats": []}
    t0 = time.time()
    n = len(beats)
    asked = 0
    for k in range(n):
        context = "THE CHAPTER'S BEATS:\n" + "\n".join(
            f"{i + 1}. {b['text']}" for i, b in enumerate(beats))
        tail = " ".join(run.engine().running.text.split()[-80:])
        if tail:
            context += f"\n\nTHE CHAPTER SO FAR ENDS:\n…{tail}"
        tq = time.time()
        qs = bq.ask(llm, beats[k], k, n, context=context, private=run.private)
        asked += 1
        from_rules = qs == bq.rules(beats[k], k, n)
        answer, check = ANSWERS.get(k, ("", None))
        before_mends = mends["n"]
        tb = time.time()
        text = run.write(k, answer)
        row = {"beat": k + 1, "title": beats[k]["text"], "questions": qs,
               "questions_from_rules": from_rules,
               "questions_seconds": round(tb - tq, 1), "answer": answer,
               "words_asked": beats[k]["words"], "words": len(text.split()),
               "seconds": round(time.time() - tb, 1),
               "ends_whole": bool(re.search(r"[.!?…”\"’')\]]\s*$", text.strip())),
               "summary_mended": mends["n"] > before_mends,
               "summary_left": bd.summary_ending(text) if text else None,
               "last_sentence": _last_sentence(text)}
        if check is not None:
            row["answer_used"] = bool(check.search(text))
        if k > 0 and out["beats"]:
            prev = run.texts.get(k - 1, "")
            row["opens_with_a_repeat"] = bd._norm(_first_sentence(text)) == \
                bd._norm(_last_sentence(prev))
            row["first_sentence"] = _first_sentence(text)
        out["beats"].append(row)
        if not text:
            out["stopped_at"] = k + 1
            break
        lander.add(text)
    out["chapter_words"] = len((ch.content or "").split())
    out["length_off_by"] = round(out["chapter_words"] / want - 1, 3)
    out["requests_writing"] = run.engine().requests
    out["requests_questions"] = asked
    out["cut_back"] = run.engine().cut_back
    out["seconds_writing"] = round(time.time() - t0, 1)
    # transitions
    texts = [run.texts.get(k, "") for k in range(n)]
    found = seams.find(lander.text(), texts)
    ts = time.time()
    joins = []
    edits = []
    for s in found:
        new = seams.smooth(llm, s, f"From chapter 7, “{ch.title}”.", run.private)
        joins.append({"after_beat": s.index + 1, "before": s.text, "after": new,
                      "kept": new is not None})
        if new:
            edits.append((s.start, s.end, new))
    out["chapter_before_transitions"] = ch.content
    if edits:
        lander.replace(edits)
    out["transitions"] = {"found": len(found), "smoothed": len(edits),
                          "seconds": round(time.time() - ts, 1), "joins": joins}
    out["chapter"] = ch.content
    return out


class Fake:
    model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **kw):
        if "THE JOIN:" in prompt:
            return " ".join(prompt.split("THE JOIN:\n", 1)[1].split("\n\nWrite the join")[0]
                            .split())
        if '"questions"' in prompt:
            return json.dumps({"questions": ["What does he notice first?"]})
        if "<- WRITE THIS" in prompt:
            return ("He lay in the dark and listened. The ship moved under him.\n\n"
                    "Somewhere above, a man laughed. The hatch stayed shut.")
        return ""


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="beats")
    ap.add_argument("--out", help="write the figures here instead of tier_runs")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    sys.path.insert(0, str(mt.ROOT / "tests"))
    from src.ai import model_tier
    work = Path(tempfile.mkdtemp(prefix="beats-"))
    try:
        if args.fake:
            llm: Any = Fake()
        else:
            llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        tier = args.tier or ("mid" if args.fake else model_tier.tier_of(llm))
        out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"),
                               "model": "fake" if args.fake else (args.box or args.model),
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
