"""Does a follow-up build on the chat's earlier reply? (3 Dec)

The writer: asked what was missing from a character's page, got the
answer, then gave one more detail ("… Please update her character page"),
and only that detail was used. Their chats file showed the earlier reply
was sent with the follow-up; nothing was lost, the model kept to the new
fact. ``house_rules`` gained ``builds_on_the_conversation``.

On the made-up project of ``measure_tiers.py`` (never the writer's), two
turns, as the chat sends them (the first reply in the second's history):

1. "Looking at the manuscript, what is missing from Owen Darrow's character
   page?"
2. "Owen is secretly in debt to the Board. Please update his character page."

Scored on the second reply's tags: the debt is there (the new detail), and
so is at least one thing the manuscript shows that his page lacks (the
second ledger, mending the lamp, the ladder, his sister Nell), which only
the first reply brought up. ``old``: the rules without the new one;
``new``: with it.

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/measure_followup.py --box critic --key-stdin --tier large
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_tiers as mt  # noqa: E402

FIRST = "Looking at the manuscript, what is missing from Owen Darrow's character page?"
SECOND = "Owen is secretly in debt to the Board. Please update his character page."
EARLIER = ("ledger", "lamp", "ladder", "mend", "nell", "sister", "brother", "handwriting", "hand")


def _tags_text(reply: str) -> str:
    bodies = [b for tag, b in re.findall(r"<(\w+)>(.*?)</\1>", reply or "", re.S)
              if not tag.startswith(("lookup_", "read_", "find_", "manuscript_"))]
    return " ".join(bodies).lower()


def score(reply: str) -> Dict[str, Any]:
    from src.ui import reply_changes
    text = _tags_text(reply_changes.mend(reply or ""))
    new = "debt" in text
    earlier = [w for w in EARLIER if re.search(rf"\b{w}", text)]
    return {"new_detail": new, "earlier": earlier, "kept": bool(new and earlier)}


def _turn(llm, system: str, p, message: str, history: List[Dict[str, str]], tier: str):
    from src.ai.project_lookup import run_with_lookups
    return run_with_lookups(llm=llm, prompt=mt._context(p, message) + message,
                            system_prompt=system, project=p, max_tokens=1500,
                            temperature=0.3, max_lookup_rounds=2, tier=tier,
                            conversation_history=history)[0]


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--label", default="followup")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])   # noqa: F841
    from src.ai import house_rules, model_tier
    llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
    tier = args.tier or model_tier.tier_of(llm)
    p = mt.project()
    every = list(house_rules.RULES)
    without = [r for r in every if r.name != "builds_on_the_conversation"]
    rows = []
    for rep in range(args.repeats):
        for variant in ("old", "new"):
            house_rules.RULES[:] = without if variant == "old" else every
            system = mt.system("new", tier, p, SECOND)
            t = time.time()
            try:
                first = _turn(llm, mt.system("new", tier, p, FIRST), p, FIRST, [], tier)
                history = [{"role": "user", "content": FIRST}, {"role": "assistant", "content": first}]
                second = _turn(llm, system, p, SECOND, history, tier)
            except Exception as e:
                first, second = "", f"[error: {type(e).__name__}: {e}]"
            r = score(second)
            r.update(variant=variant, repeat=rep, seconds=round(time.time() - t, 1),
                     first=first[:1500], second=second[:1500])
            rows.append(r)
            print(f"  {variant}: new detail {int(r['new_detail'])} earlier {r['earlier']} "
                  f"{r['seconds']}s", flush=True)
    house_rules.RULES[:] = every
    tot = {v: sum(r["kept"] for r in rows if r["variant"] == v) for v in ("old", "new")}
    result = {"label": args.label, "model": args.box or args.model, "tier": tier,
              "when": time.strftime("%Y-%m-%d %H:%M"), "kept": tot,
              "runs": args.repeats, "rows": rows}
    out = mt.RUNS / f"{time.strftime('%Y-%m-%d')}-{args.label}.json"
    i = 2
    while out.exists():
        out = mt.RUNS / f"{time.strftime('%Y-%m-%d')}-{args.label}-{i}.json"
        i += 1
    out.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"tier": tier, "kept": tot, "of": args.repeats}))
    print(f"written {out.relative_to(mt.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
