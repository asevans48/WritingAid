#!/usr/bin/env python3
"""A.25 (4 Dec): the drafting flow measured on a real model, on A.12's made-up project.

One model at a time, never with the tests, nothing from the writer's
projects, no frontier model. Usage (the server's key on stdin, never on
the command line):

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/measure_drafting.py --box critic --key-stdin --label draft-box
    venv/bin/python scripts/measure_drafting.py --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit \\
        --label draft-gemma
    venv/bin/python scripts/measure_drafting.py --fake

What is scored (the brief's list; old path against new where there is one):

* the gaps planted, and how many the questions asked for;
* with a must-have missing, whether anything was written (it must not be);
* the clashes planted, and how many were raised;
* the outline's beats that passed the checks first time;
* a flat payoff and one already paid: whether each was questioned;
* the ideas offered that passed the fitness checks (and the ideas, kept
  for reading twenty by hand);
* a beat planted to break the chapter's own state: whether it was caught;
* whether any prose was written before **Write it** (it must not be);
* the draft's voice distance to its own writer and to the other;
* invented names, tense or person slips, banned phrases and machine
  habits per 1,000 words, before and after revision;
* beats needing one revision, two, or still failing;
* the requests and minutes a chapter took;
* with the writer's text cut below the lower line, the warning; with
  half the chapters marked drafted, the measure unchanged.

Written to ``docs/publishing/tier_runs/<date>-<label>.json``.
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
import measure_tiers as mt  # noqa: E402


class Counting:
    """Counts requests and time; keeps the prompts' jobs."""

    def __init__(self, llm):
        self.llm, self.requests, self.seconds, self.jobs = llm, 0, 0.0, []
        self.model_name = getattr(llm, "model_name", "")

    def generate_text(self, prompt, system_prompt="", **kw):
        t = time.time()
        job = "beat" if "You draft fiction" in (system_prompt or "") else \
            "revise" if "You revise one passage" in (system_prompt or "") else \
            "outline" if "You outline one chapter" in (system_prompt or "") else \
            "ideas" if "You offer a writer ideas" in (system_prompt or "") else "other"
        self.jobs.append(job)
        try:
            return self.llm.generate_text(prompt, system_prompt=system_prompt, **kw) or ""
        except TypeError:
            return self.llm.generate_text(prompt, system_prompt, **kw) or ""
        except Exception as e:                              # noqa: BLE001
            print(f"    request failed: {e}", flush=True)
            return ""
        finally:
            self.requests += 1
            self.seconds += time.time() - t


class Fake:
    """A stand-in model for ``--fake``: plausible replies of each kind."""

    def __init__(self, prose: str):
        self.paras = [p for p in re.split(r"\n\s*\n", prose) if len(p.split()) > 30]
        self.i = 0
        self.model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **kw):
        if "You offer a writer ideas" in system_prompt:
            return json.dumps({"ideas": [{"kind": "subtext", "text": "Ransome boasts of the "
                                          "sea while hiding his scars.", "rests_on": "Ransome",
                                          "serves": "the payoff"}]})
        if "You outline one chapter" in system_prompt:
            return json.dumps({"beats": [
                {"title": "He wakes bound in the hold", "happens": "Dark and pain.",
                 "who": ["David Balfour"], "where": "The brig Covenant", "work": "setup",
                 "words": 300},
                {"title": "Bound for the Carolinas", "happens": "Mr. Riach tells him the brig "
                 "is bound for the Carolinas and what becomes of boys sold there.",
                 "who": ["David Balfour", "Mr. Riach"], "where": "The brig Covenant",
                 "work": "delivers", "payoff": True, "words": 300}]})
        if "You draft fiction" in system_prompt or "You revise" in system_prompt:
            out = []
            while sum(len(p.split()) for p in out) < 300:
                out.append(self.paras[self.i % len(self.paras)])
                self.i += 1
            return "\n\n".join(out)
        return ""


def _per_1000(found: List[Any], words: int, kinds) -> float:
    n = sum(1 for f in found if f.kind in kinds)
    return round(n * 1000 / max(words, 1), 2)


def run(llm, tier: str, label: str) -> Dict[str, Any]:
    sys.path.insert(0, str(mt.ROOT / "tests"))
    import drafting_project as dp
    from src.ai import (draft_blocks, draft_checks, draft_engine, draft_gaps, draft_ideas,
                        draft_interview, draft_payoff, draft_session, draft_voice)
    from src.ai.draft_brief import brief_for
    from src.data import drafted_text
    out: Dict[str, Any] = {"label": label, "tier": tier,
                           "when": time.strftime("%Y-%m-%d %H:%M")}
    started = time.time()
    folder = Path(tempfile.mkdtemp(prefix="a25-"))

    # Gaps planted: the questions asked for them (no POV, a place unknown).
    p = dp.build(folder / "gaps", no_pov=True, unknown_place=True)
    ch = p.manuscript.chapters[6]
    brief = brief_for(p, ch)
    want = {g.key for g in draft_gaps.gaps(brief) if g.weight == "must"}
    iv = draft_interview.Interview(brief, None, tier=tier)
    asked = set()
    for _ in range(4):
        rnd = iv.next_round(llm)
        if rnd.done:
            break
        asked |= {q.key for q in rnd.questions}
        iv.read("I'm not sure", llm)
    out["gaps"] = {"planted_musts": sorted(want), "asked": sorted(asked & want),
                   "share": round(len(asked & want) / max(1, len(want)), 2)}

    # Clashes planted: raised by the blocks.
    p2 = dp.build(folder / "clash", dead_in_plan=True, unknown_place=True, repeated_beat=True)
    found = draft_blocks.blocks(p2, p2.manuscript.chapters[6])
    kinds = {b.kind for b in found}
    out["clashes"] = {"planted": 3, "raised": sorted(kinds),
                      "caught": sum(1 for k in ("dead", "unknown_place", "repeated_beat")
                                    if any(k in x for x in kinds))}

    # Payoffs planted.
    b = brief_for(p2, p2.manuscript.chapters[6])
    flat = draft_payoff.payoff_rules(dp.PAYOFFS["flat"], None, b)
    paid = draft_payoff.payoff_rules(dp.PAYOFFS["already_paid"], None, b)
    out["payoff"] = {"flat_questioned": bool(flat), "already_paid_questioned": bool(paid),
                     "good_questioned": [f.rule for f in draft_payoff.payoff_rules(
                         dp.PAYOFFS["good"], None, b)]}

    # The flow on a clean project.
    p3 = dp.build(folder / "flow")
    ch3 = p3.manuscript.chapters[6]
    brief3 = brief_for(p3, ch3, large=tier in ("large", "frontier"))
    store = draft_session.Sessions(p3.project_path)
    s = store.start(p3, ch3)
    # A must-have missing: nothing is written.
    eng = draft_engine.Engine(p3, ch3, s, llm=llm, tier=tier, versions=1, brief=brief3)
    before = getattr(llm, "requests", 0)
    rep = eng.run()
    out["must_missing_wrote"] = bool(not rep.refused or getattr(llm, "requests", 0) != before)
    s.agree_payoff(dp.PAYOFFS["good"])
    s.answer("length", "How long?", "about 3,000 words")
    # Ideas.
    jobs_before = list(getattr(llm, "jobs", []))
    offer = draft_ideas.for_chapter(llm, brief3, s, tier=tier)
    out["ideas"] = {"kept": len(offer.ideas), "dropped": len(offer.dropped),
                    "why_dropped": [w for _i, w in offer.dropped],
                    "kept_text": [i.text for i in offer.ideas],
                    "dropped_text": [i.text for i, _w in offer.dropped]}
    # The outline: beats passing first time.
    plan = draft_engine._plan_beats(ch3)
    first = draft_engine._ask(llm, draft_engine._prompt(brief3, s, plan, ()), tier, p3) \
        if llm is not None else []
    draft_engine._spread_words(first, 3000)
    f1 = draft_engine.check_outline(first, brief3, s) if first else []
    failing = {f.beat for f in f1 if f.beat}
    out["outline_first"] = {"beats": len(first), "failing_beats": len(failing),
                            "findings": [f.words for f in f1]}
    ol = draft_engine.outline(llm, brief3, s, tier=tier)
    out["outline_final"] = {"beats": len(ol.beats), "findings": [f.words for f in ol.findings]}
    writer_jobs = [j for j in getattr(llm, "jobs", [])[len(jobs_before):] if j in ("beat",
                                                                                   "revise")]
    out["prose_before_write_it"] = len(writer_jobs)
    draft_engine.agree(s, ol.beats)
    s.approve("Write it")
    # The draft.
    t0, r0 = time.time(), getattr(llm, "requests", 0)
    eng = draft_engine.Engine(p3, ch3, s, llm=llm, tier=tier, brief=brief3, keep=store.save)
    rep = eng.run()
    words = len(rep.text.split())
    own = draft_voice.own_before(p3, ch3)
    other = dp.other_writer()
    m_own = draft_voice.measure(rep.text, own.text)
    m_other = draft_voice.measure(rep.text, other)
    before_rev = [f for d in rep.done for v in d.versions[:1] for f in
                  draft_checks.check(v.failed[0] if v.failed else v.text, brief=brief3)]
    after_rev = [f for d in rep.done for f in d.notes]
    kinds_names = ("unknown_name",)
    kinds_slip = ("tense", "person")
    out["draft"] = {
        "words": words, "beats": len(rep.done), "of": rep.beats,
        "voice_own": round(m_own.distance, 3) if m_own.distance == m_own.distance else None,
        "voice_other": round(m_other.distance, 3) if m_other.distance == m_other.distance
        else None,
        "verdict_own": m_own.verdict,
        "per_1000_before": {"names": _per_1000(before_rev, words, kinds_names),
                            "slips": _per_1000(before_rev, words, kinds_slip),
                            "banned": _per_1000(before_rev, words, ("banned",)),
                            "habits": _per_1000(before_rev, words, ("habit",))},
        "per_1000_after": {"names": _per_1000(after_rev, words, kinds_names),
                           "slips": _per_1000(after_rev, words, kinds_slip),
                           "banned": _per_1000(after_rev, words, ("banned",)),
                           "habits": _per_1000(after_rev, words, ("habit",))},
        "revisions": {str(n): sum(1 for d in rep.done
                                  if max((v.revisions for v in d.versions), default=0) == n)
                      for n in (0, 1, 2)},
        "still_failing": sum(1 for d in rep.done if [f for f in draft_checks.fixes(d.notes)
                                                      if f.kind != "voice"]),
        "requests": getattr(llm, "requests", 0) - r0,
        "minutes": round((time.time() - t0) / 60, 1),
        "report": rep.words()}
    # A beat planted to break the state: someone who left is back.
    if len(eng.beats) >= 2 and rep.done:
        k = min(1, len(eng.beats) - 1)
        inside = " ".join(eng.beats[k].get("people") or []).lower()
        who = next((n for n in ("Mr. Riach", "Mr. Shuan", "Ransome", "Captain Elias Hoseason")
                    if n.split()[-1].lower() not in inside), "Mr. Shuan")
        eng.running.gone = [who]
        planted = f"{who} came back into the hold at once and sat down by him. " * 4
        caught = any(f.kind == "start_state" for f in eng.check(k, planted))
        out["state_break_caught"] = caught
    # Thin text: the warning; half drafted: the measure unchanged.
    thin = dp.build(folder / "thin", few_own_words=True)
    ready = drafted_text.voice_ready(thin)
    out["thin_warns"] = ready.state != "enough"
    half = dp.build(folder / "half", drafted_5_6=True)
    full = dp.build(folder / "full")
    sample = rep.text or dp.real_chapter_7()
    a = draft_voice.voice_match(sample, half, chapter=half.manuscript.chapters[6])
    b2 = draft_voice.voice_match(sample, full, chapter=full.manuscript.chapters[6])
    out["half_drafted"] = {"with_drafted_left_out": getattr(a, "distance", None),
                           "all_own": getattr(b2, "distance", None)}
    out["requests"] = getattr(llm, "requests", 0)
    out["minutes"] = round((time.time() - started) / 60, 1)
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", help="a local spec, e.g. mlx:mlx-community/…")
    ap.add_argument("--box", help="a model name on the writer's server")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier", help="measure as this tier (else the model's own)")
    ap.add_argument("--label", default="drafting")
    ap.add_argument("--fake", action="store_true")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    sys.path.insert(0, str(mt.ROOT / "tests"))
    import drafting_project as dp
    from src.ai import model_tier
    if args.fake:
        llm = Fake(dp.other_writer())
    else:
        llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
    if llm is None:
        print("The model could not be built.")
        return 2
    tier = args.tier or ("mid" if args.fake else model_tier.tier_of(llm))
    counted = Counting(llm)
    result = run(counted, tier, args.label)
    result["model"] = args.box or args.model or "fake"
    print(json.dumps({k: v for k, v in result.items() if k != "draft"}, indent=1,
                     ensure_ascii=False)[:4000], flush=True)
    print(json.dumps({k: v for k, v in result.get("draft", {}).items() if k != "report"},
                     indent=1), flush=True)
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
