"""A.9 (b): Rephrase, Write mode and the passage critique measured on each
tier, with and without the house rules (the writer's answer, 3 Dec).

    venv/bin/python scripts/measure_tasks.py --model mlx:mlx-community/Qwen2.5-7B-Instruct-4bit --label tasks-qwen7b
    venv/bin/python scripts/measure_tasks.py --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label tasks-gemma4-26b
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/measure_tasks.py --box critic --key-stdin --label tasks-box

**What is compared**, for each task, on the same model and the same user
prompt (built by the app's own code):

* ``old``: the task's system prompt as before A.6 (no house rules);
* ``new``: the same with ``house_rules`` for the task and the model's tier.

Rephrase and Write mode have sent the new one since A.6. The passage
critique never has: its rules (quote exactly; a judgement is a note) are
written in ``house_rules`` but no call line sends them. This run decides
whether it should.

**The tasks** (:data:`TASKS`), on the made-up project of
``measure_tiers.py``, never one of the writer's:

* ``rephrase``: ``RephrasingAgent.rephrase`` on three sentences
  (format: as many options as styles asked, each changed; rules: British
  spelling, nothing from the do-not-write list, the names kept);
* ``writer``: Write mode with the round cap reached, so the model must
  write the beat (format: the writer JSON the app reads, phase "prose",
  the right beat; rules: British spelling, the do-not-write list, third
  person outside dialogue);
* ``passage``: one passage-critique call as ``critique_passage`` makes it
  (format: the app reads a critique with at least one suggestion; rules:
  every quotation of four words or more is in the chapter, word for word;
  British spelling and the do-not-write list in the suggestions).

One request at a time; settings in a throwaway folder; writes only to
``docs/publishing/tier_runs/``. Never beside the tests.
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
import measure_tiers as mt  # noqa: E402  (the project, the models, the folders)

DO_NOT_WRITE = ("suddenly", "all of a sudden")


def _words(text: str) -> List[str]:
    return re.findall(r"[a-z]+", (text or "").lower())


def _british(text: str) -> bool:
    return not any(w in mt.AMERICAN for w in _words(text))


def _clean(text: str) -> bool:
    low = (text or "").lower()
    return not any(w in low for w in DO_NOT_WRITE)


def _norm(text: str) -> str:
    return " ".join(re.sub(r"[‘’]", "'", text or "").lower().split())


# ── Rephrase ─────────────────────────────────────────────────────────

REPHRASE = [
    {"id": "harbour", "text": "The colour of the harbour went grey as Nell climbed the stair "
                              "to the lamp room.", "styles": ("CONCISE", "SENSORY", "LITERARY"),
     "names": ("Nell",)},
    {"id": "dropped", "text": "Owen dropped the lamp and the flame went out at once, and the "
                              "room was dark.", "styles": ("PUNCHY", "FLOWING"), "tone": "DARK",
     "names": ("Owen",)},
    {"id": "measured", "text": "Penhale measured the lens twice, then wrote in his ledger "
                               "without a word.", "styles": ("ACTIVE_VOICE", "SENSORY"),
     "names": ("Penhale",)},
]


class _Recorder:
    """The model, with each reply kept."""

    def __init__(self, llm):
        self._llm = llm
        self.replies: List[str] = []

    def generate_text(self, prompt, system_prompt=None, *a, **k):
        out = self._llm.generate_text(prompt, system_prompt, *a, **k)
        self.replies.append(out or "")
        return out

    def __getattr__(self, name):
        return getattr(self._llm, name)


def run_rephrase(llm, req, variant, tier, p) -> Dict[str, Any]:
    from src.ai import house_rules
    from src.ai.rephrasing_agent import RephraseStyle, RephraseTone, RephrasingAgent
    agent = RephrasingAgent(llm_client=llm, project=p)
    base = type(agent).REPHRASE_SYSTEM
    agent.REPHRASE_SYSTEM = (house_rules.with_rules(base, "rephrase", tier, p)
                             if variant == "new" else base)
    rec = _Recorder(llm)
    agent.llm = rec
    styles = [getattr(RephraseStyle, s) for s in req["styles"]]
    tones = [getattr(RephraseTone, req["tone"])] if req.get("tone") else None
    try:
        result = agent.rephrase(req["text"], styles=styles, tones=tones)
        options = [o.text for o in result.options]
    except Exception as e:
        options = []
        rec.replies.append(f"[error: {type(e).__name__}: {e}]")
    texts = " ".join(options)
    fmt = (len(options) >= len(styles)
           and all(o.strip() and _norm(o) != _norm(req["text"]) for o in options))
    rule = (bool(options) and _british(texts) and _clean(texts)
            and all(all(n in o for n in req["names"]) for o in options))
    return {"format": bool(fmt), "rules": bool(rule), "calls": len(rec.replies),
            "prompt_chars": len(agent.REPHRASE_SYSTEM),
            "reply": "\n---\n".join(rec.replies)[:2000]}


# ── Write mode ───────────────────────────────────────────────────────

WRITER = [
    {"id": "fails", "beat": 1, "title": "The lamp fails at dusk",
     "description": "Without warning the lamp goes dark while Nell is below; she runs up the "
                    "ninety steps."},
    {"id": "sky", "beat": 2, "title": "The storm sky",
     "description": "From the gallery Nell watches the colour of the sky change as the storm "
                    "comes in over the grey water."},
    {"id": "ladder", "beat": 3, "title": "Owen climbs",
     "description": "Owen climbs to mend the lamp while Penhale holds the ladder; neither "
                    "speaks of the ledger."},
]


def _writer_prompt(p, req) -> str:
    beats = "\n".join(f"{b['beat']}. {b['title']}: {b['description']}" for b in WRITER)
    focus = "\n".join((
        "=== CURRENT BEAT FOCUS (per-beat protocol) ===",
        'audit_status: "confirmed"',
        f"You are working on Beat {req['beat']} (1/1 remaining): \"{req['title']}\"",
        "Question round 4/4 for this beat.",
        f"Beat description: {req['description']}",
        '*** ROUND CAP REACHED — produce phase="prose" for THIS beat now. Do NOT ask more '
        'questions. Use the writer JSON schema. ***'))
    return (mt._context(p, "chapter 3") + "PLANNED BEATS (chapter 3):\n" + beats + "\n\n"
            + focus + "\n\nGo ahead: write this beat, about 150 words.")


def _outside_dialogue(text: str) -> str:
    return re.sub(r"[\"“][^\"”]*[\"”]", " ", text or "")


def run_writer(llm, req, variant, tier, p) -> Dict[str, Any]:
    from src.ai import house_rules
    from src.ui.main_window import MainWindow, WRITER_SYSTEM_PROMPT
    system = WRITER_SYSTEM_PROMPT
    if variant == "new":
        system = f"{system}\n\n{'=' * 60}\n{house_rules.block('writer', tier, p)}"
    try:
        reply = llm.generate_text(_writer_prompt(p, req), system, max_tokens=1500,
                                  temperature=0.7) or ""
    except Exception as e:
        reply = f"[error: {type(e).__name__}: {e}]"
    obj = MainWindow._parse_writer_json_response(reply) or {}
    prose = str(obj.get("prose") or "")
    fmt = (obj.get("phase") == "prose" and len(prose.split()) >= 40
           and str(obj.get("beat_number")) == str(req["beat"]))
    rule = (bool(prose) and _british(prose) and _clean(prose)
            and not re.search(r"\b(?:I|me|my|we|our)\b", _outside_dialogue(prose)))
    return {"format": bool(fmt), "rules": bool(rule), "calls": 1, "prompt_chars": len(system),
            "reply": reply[:2000]}


# ── The passage critique ─────────────────────────────────────────────

PASSAGE = [
    {"id": "climb", "chapter": 1, "para": 1},
    {"id": "store", "chapter": 2, "para": 0},
    {"id": "storm", "chapter": 3, "para": 0},
]

#: Quotations, paired in order (a minimum length here once paired the end of
#: one quotation with the start of the next).
_QUOTE = re.compile(r"[\"“]([^\"”\n]*)[\"”]")


def misquotes(raw: str, chapter_text: str) -> List[str]:
    """Quotations of four words or more in the judgement that are not in
    the chapter word for word."""
    from src.ai import passage_critique as pc
    got = pc.parse_critique(raw)
    judged = "\n".join(got.works + got.issues + got.order + got.dialogue)
    whole = _norm(chapter_text)
    out = []
    for q in _QUOTE.findall(judged):
        q = re.sub(r"\[\d+\]\s*", "", q)          # the prompt numbers the passage's sentences
        if len(q.split()) < 4:
            continue
        parts = [_norm(s).strip(" .,;:!?") for s in re.split(r"…|\.\.\.", q)]   # a shortened quote
        if any(s and s not in whole for s in parts):
            out.append(q)
    return out


def run_passage(llm, req, variant, tier, p) -> Dict[str, Any]:
    from src.ai import house_rules, model_tier
    from src.ai import passage_critique as pc
    from src.ai.editorial_standards import with_standards
    ch = next(c for c in p.manuscript.chapters if c.number == req["chapter"])
    text = ch.content
    paras = text.split("\n\n")
    start = text.index(paras[req["para"]])
    end = start + len(paras[req["para"]])
    ctx = pc.build_context(p, ch, text, start, end, compact=tier == model_tier.SMALL)
    system = with_standards(pc.SYSTEM_PROMPT)
    if variant == "new":
        system = house_rules.with_rules(system, "passage", tier, p)
    try:
        raw = llm.generate_text(pc.build_prompt(ctx), system, max_tokens=1800,
                                temperature=0.7) or ""
    except Exception as e:
        raw = f"[error: {type(e).__name__}: {e}]"
    got = pc.parse_critique(raw)
    rewrites = " ".join(s.text for s in got.suggestions)
    judged = "\n".join(got.works + got.issues + got.order + got.dialogue)
    quotes = [q for q in _QUOTE.findall(judged) if len(q.split()) >= 4]
    misquoted = misquotes(raw, text)
    fmt = not got.empty and any(s.text.strip() for s in got.suggestions)
    rule = bool(got.suggestions) and not misquoted and _british(rewrites) and _clean(rewrites)
    return {"format": bool(fmt), "rules": bool(rule), "calls": 1, "prompt_chars": len(system),
            "quotes": len(quotes), "misquoted": misquoted[:3], "reply": raw[:2000]}


TASKS = {"rephrase": (REPHRASE, run_rephrase), "writer": (WRITER, run_writer),
         "passage": (PASSAGE, run_passage)}


def totals(rows: List[Dict[str, Any]], task: str, variant: str) -> Dict[str, Any]:
    rs = [r for r in rows if r["task"] == task and r["variant"] == variant]
    n = len(rs) or 1
    return {"runs": len(rs), "format": sum(r["format"] for r in rs),
            "rules": sum(r["rules"] for r in rs),
            "mean_s": round(sum(r["seconds"] for r in rs) / n, 1),
            "prompt_chars": rs[0]["prompt_chars"] if rs else 0}


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", help="a local spec, e.g. mlx:mlx-community/…")
    ap.add_argument("--box", help="a model name on the writer's server")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier", help="measure as this tier (else the model's own)")
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--tasks", default="rephrase,writer,passage")
    ap.add_argument("--label", default="tasks")
    ap.add_argument("--fake", action="store_true", help=argparse.SUPPRESS)  # the plumbing only
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])   # noqa: F841
    from src.utils import spelling_varieties as sv
    sv._state.update(british=True, period=False, loaded=True)
    from src.ai import model_tier
    from src.data import prose_extras                   # the do-not-write list, in memory only
    prose_extras.broken = (lambda pp, text: [(w, n) for w in DO_NOT_WRITE
                                             if (n := text.lower().count(w))])
    prose_extras.rules = lambda pp: list(DO_NOT_WRITE)
    if args.fake:
        class _Fake:
            model = "fake"

            def generate_text(self, prompt, system_prompt=None, *a, **k):
                return "Option 1: The sea went dark.\nExplanation: shorter."
        llm = _Fake()
    else:
        llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
    if llm is None:
        print("The model could not be built.")
        return 2
    tier = args.tier or model_tier.tier_of(llm)
    p = mt.project()
    rows: List[Dict[str, Any]] = []
    tasks = [t for t in args.tasks.split(",") if t in TASKS]
    print(f"tier {tier}; tasks {', '.join(tasks)}; × 2 variants × {args.repeats}")
    for rep in range(args.repeats):
        for task in tasks:
            reqs, run = TASKS[task]
            for req in reqs:
                for variant in ("old", "new"):
                    t = time.time()
                    r = run(llm, req, variant, tier, p)
                    r.update(task=task, id=req["id"], variant=variant, repeat=rep,
                             seconds=round(time.time() - t, 1))
                    rows.append(r)
                    print(f"  {task:8} {req['id']:9} {variant}: format {int(r['format'])} "
                          f"rules {int(r['rules'])} {r['seconds']}s", flush=True)
    result: Dict[str, Any] = {"label": args.label, "model": args.box or args.model or "fake",
                              "tier": tier, "when": time.strftime("%Y-%m-%d %H:%M"),
                              "tasks": {}, "rows": rows}
    for task in tasks:
        o, n = totals(rows, task, "old"), totals(rows, task, "new")
        result["tasks"][task] = {"old": o, "new": n,
                                 "kept": n["format"] + n["rules"] >= o["format"] + o["rules"]}
    print(json.dumps({"tier": tier, "tasks": result["tasks"]}, indent=1))
    if args.fake:
        return 0
    mt.RUNS.mkdir(parents=True, exist_ok=True)
    out = mt.RUNS / f"{time.strftime('%Y-%m-%d')}-{args.label}.json"
    i = 2
    while out.exists():
        out = mt.RUNS / f"{time.strftime('%Y-%m-%d')}-{args.label}-{i}.json"
        i += 1
    out.write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {out.relative_to(mt.ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
