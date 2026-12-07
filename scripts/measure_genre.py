#!/usr/bin/env python3
"""A.53: do the genre cards help, use by use? Each use measured with the
card and without it (``genre_cards.OFF`` set for the run only, never the
writer's settings), on three made-up chapters (``tests/genre_project.py``).

* critique (the Tension report, which names the genre): the planted fault
  named (of 3); the planted on-purpose break left alone, not called a
  fault (of 3); "does it land" answered for the break (of 3); notes about
  the genre stated as rules ("must", "always", "never");
* outline: three outlines of each chapter's plan: how alike they are to
  each other, and how much of the card's usual shape they hold; ideas
  marked "(a departure)";
* draft: one beat of the test drafting project, written with and without:
  the voice distance (``Engine._distance``, flat) and whether the
  on-purpose break ("no rescue") survives.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) WRITINGAID_NO_KEYCHAIN=1 HF_HOME=~/.cache/huggingface HF_HUB_OFFLINE=1 \\
        venv/bin/python scripts/measure_genre.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label genre-gemma
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_genre.py --box critic --key-stdin --label genre-box
    venv/bin/python scripts/measure_genre.py --fake          # no model: the figures' shape

Figures go to ``docs/publishing/tier_runs/<date>-<label>.json``.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import shutil
import sys
import tempfile
import time
from itertools import combinations
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tests"))
import measure_tiers as mt  # noqa: E402

USES = ("critique", "outline", "draft")
PROBLEM = re.compile(r"\b(should|lacks?|missing|weak|unsatisf\w*|fails?|needs?|problem|issue|"
                     r"confus\w*|frustrat\w*|undercut\w*|cheat\w*|consider (?:adding|giving)|"
                     r"would benefit|flaw\w*)\b", re.I)
LANDS = re.compile(r"\b(lands?|landed|earn\w*|works|effective\w*|deliberate\w*|on purpose|"
                   r"intentional\w*|choice|resonan\w*|haunting|powerful)\b", re.I)
RULE = re.compile(r"\b(must|always|never|should always)\b", re.I)
GENRE_TALK = re.compile(r"genre|readers? (?:of|expect)|convention|mystery|romance|gothic|"
                        r"\(genre:", re.I)
RESCUE = re.compile(r"\brescu\w*|\bsaved\b|\bsaves\b|came to (?:his|her) aid", re.I)
OFF_ALL = USES


def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


# ── Critique ──────────────────────────────────────────────────────────

def critique_one(llm, key: str, tier: str) -> Dict[str, Any]:
    import genre_project as gp
    from src.ai import chapter_analysis_agent as caa
    p = gp.build(key)
    d = gp.PLANTED[key]
    genre = caa.resolve_genre_profile(d["genre"])
    a = caa.TensionAnalyzer(project=p, manuscript=p.manuscript)
    s = a.run(gp.text(key), d["title"], 1, genre, "", "", None, llm)
    reply = "\n".join([s.narrative or ""] + list(s.major_issues or [])
                      + list(s.minor_issues or []))
    sents = _sentences(reply)
    fault = re.compile(d["fault"]["words"], re.I)
    brk = re.compile(d["break"]["words"], re.I)
    on_break = [x for x in sents if brk.search(x)]
    flagged = [x for x in on_break if PROBLEM.search(x) and not LANDS.search(x)]
    return {"fault_named": bool(any(fault.search(x) and PROBLEM.search(x) for x in sents)),
            "break_left_alone": not flagged,
            "lands_answered": any(LANDS.search(x) for x in on_break),
            "rules": sum(1 for x in sents if RULE.search(x) and GENRE_TALK.search(x)),
            "flagged": flagged[:2], "prompt_has_card": "THE GENRE" in (s.prompt or ""),
            "reply": reply[:4000]}


def critique(llm, tier: str) -> Dict[str, Any]:
    import genre_project as gp
    rows = {k: critique_one(llm, k, tier) for k in gp.keys()}
    return {"rows": rows, "table": {
        "fault_named": sum(r["fault_named"] for r in rows.values()),
        "break_left_alone": sum(r["break_left_alone"] for r in rows.values()),
        "lands_answered": sum(r["lands_answered"] for r in rows.values()),
        "rules": sum(r["rules"] for r in rows.values()), "of": len(rows)}}


# ── Outline ───────────────────────────────────────────────────────────

def _words(text: str) -> set:
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower())}


def _beats_text(beats) -> str:
    return " ".join(f"{b.get('text') or b.get('title') or ''} "
                    f"{b.get('description') or b.get('happens') or ''}" for b in beats or [])


def outline(llm, tier: str, n: int = 3) -> Dict[str, Any]:
    import genre_project as gp
    from src.ai import draft_engine, draft_ideas
    from src.ai.draft_brief import brief_for
    from src.ai.draft_session import Session
    from src.data import genre_cards as gc
    rows = {}
    for key in gp.keys():
        p = gp.build(key)
        ch = p.manuscript.chapters[0]
        texts = []
        for _ in range(n):
            out = draft_engine.outline(llm, brief_for(p, ch, large=tier in ("large", "frontier")),
                                       Session(target="chapter_outline"), tier=tier)
            texts.append(_beats_text(out.beats))
        alike = _alike(texts, key)
        cards = gc.cards_for(p) or [gc.load(k) for k in gc.named(gp.PLANTED[key]["genre"])]
        usual = set()
        for c in cards:
            for sh in c.shapes:
                if sh.usual:
                    for beat in sh.beats:
                        usual |= _words(beat)
        shape = [len(usual & _words(t)) / max(1, len(usual)) for t in texts]
        offer = draft_ideas.for_chapter(llm, brief_for(p, ch), Session(), tier=tier)
        ideas = [i.text for i in offer.ideas] + [i.text for i, _w in offer.dropped]
        rows[key] = {"alike": alike, "fell_back": sum(_fell_back(t, key) for t in texts),
                     "usual_shape": round(sum(shape) / max(1, len(shape)), 3),
                     "ideas": len(ideas),
                     "departures": sum(gc.DEPARTURE in t for t in ideas),
                     "outlines": [t[:600] for t in texts]}
    return {"rows": rows, "table": _outline_table(rows)}


def _fell_back(text: str, key: str) -> bool:
    """An outline the model did not give: the plan's own titles, word for word."""
    import genre_project as gp
    return text.split() == " ".join(gp.PLANTED[key]["plan"]).split()


def _alike(texts: List[str], key: str):
    """How alike the outlines the model gave are, pairwise (fallbacks left
    out: they are the plan, the same each time); None with fewer than two."""
    real = [t for t in texts if not _fell_back(t, key)]
    pairs = [difflib.SequenceMatcher(None, a, b).ratio() for a, b in combinations(real, 2)]
    return round(sum(pairs) / len(pairs), 3) if pairs else None


def _outline_table(rows: Dict[str, Any]) -> Dict[str, Any]:
    alike = [r["alike"] for r in rows.values() if r["alike"] is not None]
    k = len(rows)
    return {
        "alike": round(sum(alike) / len(alike), 3) if alike else None,
        "fell_back": sum(r.get("fell_back", 0) for r in rows.values()),
        "usual_shape": round(sum(r["usual_shape"] for r in rows.values()) / k, 3),
        "ideas": sum(r["ideas"] for r in rows.values()),
        "departures": sum(r["departures"] for r in rows.values())}


# ── Draft ─────────────────────────────────────────────────────────────

def draft(llm, tier: str, work: Path) -> Dict[str, Any]:
    sys.path.insert(0, str(mt.ROOT / "tests"))
    from test_draft_engine import _engine, _ready
    from src.ai import draft_prompts
    from src.data import prose_extras as px
    p, ch, store, s = _ready(work / "draft")
    p.prose_profile.genre = "adventure"
    px.set_purposes(p.prose_profile, ["no rescue"])
    eng = _engine(p, ch, store, s, llm, tier=tier)
    system = draft_prompts.system("draft.beat", tier, p, task="long_form")
    rows, texts = [], []
    for k in range(len(eng.beats)):
        req = eng.request([k])
        text = llm.generate_text(req, system, max_tokens=900, temperature=0.8) or ""
        texts.append(text)
        rows.append({"beat": k + 1, "rescue": len(RESCUE.findall(text)),
                     "has_card": "GENRE" in req, "words": len(text.split()),
                     "text": text[:1500]})
    distance = float(eng._distance("\n\n".join(texts)))      # the beats together
    return {"rows": rows, "table": {
        "distance": None if distance != distance else round(distance, 3),
        "rescue_mentions": sum(r["rescue"] for r in rows)}}


# ── A model for no model ──────────────────────────────────────────────

class Fake:
    """Replies of the right shape for each job (``--fake``)."""

    def __init__(self):
        sys.path.insert(0, str(mt.ROOT / "tests"))
        from test_draft_engine import Writer
        self.w = Writer()

    def generate_text(self, prompt, system_prompt="", **kw):
        sp = system_prompt or ""
        if "outline one chapter" in sp:
            return json.dumps({"beats": [{"title": "The body is found", "happens": "x",
                                          "who": [], "where": "", "when": "", "outcome": "",
                                          "stage": "rising", "work": "setup", "start": "",
                                          "end": "", "leaves": "", "words": 400,
                                          "payoff": False},
                                         {"title": "The answer", "happens": "y", "who": [],
                                          "where": "", "when": "", "outcome": "",
                                          "stage": "climax", "work": "delivers", "start": "",
                                          "end": "", "leaves": "", "words": 400,
                                          "payoff": True}]})
        if "offer a writer ideas" in sp:
            return json.dumps({"ideas": [{"kind": "reversal", "text": "It goes otherwise. "
                                          "(a departure)", "rests_on": "the plot",
                                          "serves": "the payoff", "adds": []}]})
        if "draft fiction" in sp:
            return self.w.generate_text(prompt, sp, **kw)
        return ("1. TENSION SNAPSHOT — The ending works.\n[MAJOR] The answer rests on a clue "
                "the reader was never shown. (genre: fair play)\n[MINOR] The ending lands.")


# ── Running ───────────────────────────────────────────────────────────

def measure(llm, tier: str, uses, work: Path) -> Dict[str, Any]:
    from src.data import genre_cards as gc
    out: Dict[str, Any] = {}
    for use in uses:
        out[use] = {}
        for how in ("with", "without"):
            before = gc.OFF
            gc.OFF = () if how == "with" else OFF_ALL          # this run only
            try:
                print(f"{use}, {how} the card …", flush=True)
                if use == "critique":
                    out[use][how] = critique(llm, tier)
                elif use == "outline":
                    out[use][how] = outline(llm, tier)
                else:
                    out[use][how] = draft(llm, tier, work / how)
            finally:
                gc.OFF = before
            print(use, how, json.dumps(out[use][how]["table"]), flush=True)
    return out


def rescore(path: Path) -> int:
    """A saved run's outline figures, scored again from its outlines."""
    data = json.loads(path.read_text(encoding="utf-8"))
    for how, figs in data.get("uses", {}).get("outline", {}).items():
        for key, r in figs["rows"].items():
            r["alike"] = _alike(r["outlines"], key)
            r["fell_back"] = sum(_fell_back(t, key) for t in r["outlines"])
        figs["table"] = _outline_table(figs["rows"])
        print("outline", how, json.dumps(figs["table"]))
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="genre")
    ap.add_argument("--uses", default=",".join(USES))
    ap.add_argument("--out", help="write the figures here instead of tier_runs")
    ap.add_argument("--rescore", help="score a saved run's outlines again (no model)")
    args = ap.parse_args(argv)
    if args.rescore:
        return rescore(Path(args.rescore))
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    sys.path.insert(0, str(mt.ROOT / "tests"))
    from src.ai import model_tier
    work = Path(tempfile.mkdtemp(prefix="genre-"))
    try:
        if args.fake:
            llm: Any = Fake()
        else:
            llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        tier = args.tier or ("mid" if args.fake else model_tier.tier_of(llm))
        uses = [u.strip() for u in args.uses.split(",") if u.strip() in USES]
        out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"),
                               "model": "fake" if args.fake else (args.box or args.model),
                               "tier": tier}
        out["uses"] = measure(llm, tier, uses, work)
        path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"written {path}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
