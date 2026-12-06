"""A.32 (4 Dec): the revision measured early, on A.27's chapter.

The made-up project's chapter 5 (Stevenson's, public domain) with its
eight planted faults is revised, fault by fault, from its note, at three
passage sizes (the paragraph alone, with its neighbours, a scene around
it: about 150, 450 and 900 words), three versions each. For every
version: hands off (the share of untouched sentences back word for word,
and whether anything no note named changed), the note met, how near the
revision is to Stevenson's own paragraph against the faulted one, the
flow findings by kind. Then the best of one, two and three versions; the
two seam faults by themselves; the whole chapter's distance to its
writer before and after (at 450 words, with the join requests), and the
measure's own noise on the unchanged chapter.

One model at a time, never with the tests, never a frontier model:

    HOME=$(mktemp -d) venv/bin/python scripts/measure_revise.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label revise-gemma
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_revise.py --box critic --key-stdin --label revise-box
    venv/bin/python scripts/measure_revise.py --fake          # no model: the figures' shape

Nothing from the writer's projects is read or sent. The figures go in
``docs/publishing/tier_runs/<date>-<label>.json``.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure_tiers as mt  # noqa: E402

SIZES = (150, 450, 900)
FLOW = ("dangling", "pronoun", "connective", "restated", "echo", "rhythm", "time")


def widen(text: str, start: int, end: int, words: int):
    """The paragraphs from ``start`` to ``end`` grown a neighbour at a time,
    alternately after and before, until about ``words``."""
    from src.ai import revise_engine as re_
    paras = re_.paragraph_spans(text)
    a = next(k for k, (s, e) in enumerate(paras) if s <= start < e or start == e)
    b = next(k for k, (s, e) in enumerate(paras) if s <= max(start, end - 1) < e
             or max(start, end - 1) == e)
    size = lambda: len(text[paras[a][0]:paras[b][1]].split())
    turn = 0
    while size() < words * 0.8 and (a > 0 or b < len(paras) - 1):
        if turn % 2 == 0 and b < len(paras) - 1:
            b += 1
        elif a > 0:
            a -= 1
        else:
            b += 1
        turn += 1
        if size() > words * 1.25:
            break
    return paras[a][0], paras[b][1]


def _original_passage(passage_text: str, faulted: str, original: str) -> str:
    return passage_text.replace(faulted, original) if faulted in passage_text else original


def measure_version(v, note, old: str, orig: str) -> Dict[str, Any]:
    from src.ai import revise_engine as re_
    from src.ai.rewrite_quality import similarity
    met, why = re_.note_met(note, old, v.text)
    kinds = Counter(f.kind for f in v.findings)
    return {"untouched": round(v.untouched, 3), "outside": v.untouched < 1.0,
            "met": met, "met_why": why,
            "toward": round(similarity(v.text, orig) - similarity(old, orig), 3),
            "fixes": len(v.fixes), "cannot": bool(v.cannot),
            "flow": {k: kinds[k] for k in FLOW if kinds[k]},
            "words": len(v.text.split())}


def best_of(versions, k: int):
    vs = [v for v in versions[:k]]
    return min(vs, key=lambda v: v.rank()) if vs else None


def one_fault(eng, text: str, fault: Dict[str, Any], note, size: int) -> Dict[str, Any]:
    from src.ai import revise_engine as re_
    import drafting_project as dp
    s, e = widen(text, note.start, note.end, size)
    passage = re_.Passage(s, e, [note], text[s:e])
    t0, r0 = time.time(), eng.requests
    done = eng.one(passage)
    orig = _original_passage(passage.text, fault["faulted"], dp.original_paragraph(fault))
    rows = [measure_version(v, note, passage.text, orig) for v in done.versions]
    best = {}
    for k in (1, 2, 3):
        b = best_of(done.versions, k)
        if b is not None:
            best[str(k)] = {"fixes": len(b.fixes), "untouched": round(b.untouched, 3),
                            "toward": measure_version(b, note, passage.text, orig)["toward"]}
    return {"kind": fault["kind"], "seam": bool(fault.get("seam")), "size": size,
            "passage_words": passage.words, "versions": rows, "best": best,
            "kept": done.kept, "why": done.why, "requests": eng.requests - r0,
            "seconds": round(time.time() - t0, 1), "chosen": done.new if not done.kept else ""}


def summary(rows: List[Dict[str, Any]], size: int) -> Dict[str, Any]:
    rs_ = [r for r in rows if r["size"] == size]
    vs = [v for r in rs_ for v in r["versions"]]
    n = max(1, len(vs))
    met = [v["met"] for v in vs if v["met"] is not None]
    flows = Counter()
    for v in vs:
        flows.update(v["flow"])
    return {"size": size, "versions": len(vs),
            "untouched_mean": round(sum(v["untouched"] for v in vs) / n, 3),
            "share_changed_outside": round(sum(1 for v in vs if v["outside"]) / n, 3),
            "share_note_met": round(sum(1 for m in met if m) / max(1, len(met)), 3),
            "toward_original_mean": round(sum(v["toward"] for v in vs) / n, 3),
            "fixes_per_version": round(sum(v["fixes"] for v in vs) / n, 2),
            "best_fixes": {k: round(sum(r["best"].get(k, {}).get("fixes", 0) for r in rs_)
                                    / max(1, len(rs_)), 2) for k in ("1", "2", "3")},
            "flow": dict(flows),
            "seams": [{"kind": r["kind"], "flow": [v["flow"] for v in r["versions"]]}
                      for r in rs_ if r["seam"]],
            "requests": sum(r["requests"] for r in rs_),
            "seconds": round(sum(r["seconds"] for r in rs_), 1)}


def _flat(text: str) -> str:
    """Single line breaks read as spaces, as the app's own voice warning
    measures (``revise_engine.flat``, 5 Dec)."""
    from src.ai.revise_engine import flat
    return flat(text)


def whole_chapter(eng, text: str, notes, own: str) -> Dict[str, Any]:
    """All the located notes at 450 words through ``Engine.run`` (the
    joins included); the chapter's distance before and after; the
    measure's noise on the unchanged chapter (its two halves)."""
    from src.ai import draft_voice as dv, revise_engine as re_
    p = re_.plan(notes, text, taken=[n.id for n in notes if n.located])
    rep = eng.run(p)
    own = _flat(own)
    before, after = dv.measure(_flat(text), own), dv.measure(_flat(rep.text), own)
    half = len(text) // 2
    cut = text.rfind("\n\n", 0, half) or half
    a, b = dv.measure(_flat(text[:cut]), own), dv.measure(_flat(text[cut:]), own)
    return {"passages": len(p.passages), "changed": len(rep.changed),
            "distance_before": round(before.distance, 3),
            "distance_after": round(after.distance, 3),
            "noise_halves": round(abs(a.distance - b.distance), 3),
            "joins_still_failing": [d.join for d in rep.changed if d.join],
            "requests": rep.requests}


def _planted_spans(text: str):
    """(kind, start, end) of each planted paragraph in the faulted chapter."""
    import drafting_project as dp
    out = []
    for f in dp.PLANTED:
        i = text.find(f["faulted"])
        if i >= 0:
            out.append((f["kind"], i, i + len(f["faulted"])))
    return out


def critique_found(llm, p, ch, tier: str, fake: bool, rules: bool = False):
    """The chapter's critique by ``llm`` (pacing, style, dialog, voice,
    canon), read into notes, and the notes against the eight planted
    faults. ``rules``: the reports' system prompt also gets the house
    rules for "critique" (question A.9 (d); the app does not send them)."""
    import drafting_project as dp
    from src.ai import revise_notes as rn
    text, title = ch.content, ch.title
    if fake:
        report = dp.critique_report()
    else:
        from src.ai import chapter_analysis_agent as caa, house_rules
        from src.ai.chapter_analysis_agent import CritiqueOrchestrator, ReportType
        plain = caa.with_standards
        if rules:
            caa.with_standards = lambda sp, *a, **k: house_rules.with_rules(
                plain(sp, *a, **k), "critique", tier, p)
        try:
            orch = CritiqueOrchestrator(primary_llm=llm, project=p)
            kinds = [ReportType.PACING, ReportType.STYLE, ReportType.DIALOG, ReportType.VOICE,
                     ReportType.CANON]
            report = orch.run([{"title": title, "text": text, "index": 4}], kinds, "literary", "")
        finally:
            caa.with_standards = plain
    notes = rn.read_report(report, title, text, llm=None if fake else llm, tier=tier, project=p)
    located = [n for n in notes if n.located]
    spans = _planted_spans(text)
    hit = {k for k, s, e in spans for n in located if n.start < e and n.end > s}
    unplanted = [n for n in located if not any(n.start < e and n.end > s for _k, s, e in spans)]
    found = {"notes": len(notes), "located": len(located), "planted_found": len(hit),
             "planted_missed": sorted({k for k, _s, _e in spans} - hit),
             "not_planted": len(unplanted)}
    print("   notes:", json.dumps(found), flush=True)
    return notes, found


def rules_ab(llm, p, ch, tier: str, fake: bool, n: int) -> Dict[str, Any]:
    """A.9 (d): the critique without and with the house rules, taking
    turns, ``n`` times each, by planted faults found."""
    runs = []
    for i in range(n):
        for rules in (False, True):
            t0 = time.time()
            _notes, found = critique_found(llm, p, ch, tier, fake, rules=rules)
            runs.append({"rules": rules, **found, "seconds": round(time.time() - t0, 1)})

    def mean(rules, k):
        xs = [r[k] for r in runs if r["rules"] == rules]
        return round(sum(xs) / max(1, len(xs)), 2)
    keys = ("notes", "located", "planted_found", "not_planted", "seconds")
    return {"runs": runs, "without": {k: mean(False, k) for k in keys},
            "with": {k: mean(True, k) for k in keys}}


def whole_path(llm, p, ch, tier: str, fake: bool) -> Dict[str, Any]:
    """A.36: the critique by the model itself, the notes against the eight
    planted faults, the talk driven by a script of replies, the revision,
    and its figures."""
    import drafting_project as dp
    from src.ai import (draft_voice as dv, revise_changes as rc, revise_engine as re_,
                        revise_notes as rn, revise_session as rs, revise_talk as rt_)
    from src.ai.rewrite_quality import similarity
    t0 = time.time()
    text = ch.content
    title = ch.title
    notes, found = critique_found(llm, p, ch, tier, fake)
    located = [n for n in notes if n.located]
    # the talk: take every major note, then the rest, then go on
    store = rs.Sessions(p.project_path)
    s = store.start(ch)
    s.set_notes(notes, rn.text_hash(text))
    talk = rt_.Talk(s.note_list(), s, tier=tier, text=text, project=p)
    replies = ["do all the major ones", "yes to all", "yes to all"]
    rounds = 0
    while not talk.done() and rounds < 12:   # majors, then every round taken
        r = talk.next_round(None)
        if r is None:
            break
        talk.read(replies[min(rounds, len(replies) - 1)])
        rounds += 1
    s.set_plan([n.id for n in talk.plan_notes()])
    s.approve("Revise it")
    eng = re_.Engine(p, ch, s, llm=llm, tier=tier, versions=3)
    rep = eng.run()
    own = eng.own().text
    changes = rc.between(rep.old, rep.text, [(n.start, n.end, n.id) for n in talk.plan_notes()])
    met = []
    for d in rep.changed:
        for n in d.passage.notes:
            met.append(re_.note_met(n, d.passage.text, d.new)[0])
    chosen = [d.chosen for d in rep.changed if d.chosen is not None]
    flows = Counter(f.kind for v in chosen for f in v.findings if f.kind in FLOW)
    original = dp.chapter_text(5)
    return {
        "found": found, "talk_rounds": rounds, "planned": len(talk.plan_notes()),
        "passages": len(rep.done), "changed": len(rep.changed),
        "left": [{"note": n.problem[:80], "why": why} for n, why in rep.left],
        "notes_met": round(sum(1 for m in met if m) / max(1, len([m for m in met
                                                                   if m is not None])), 3),
        "hands_off": round(sum(v.untouched for v in chosen) / max(1, len(chosen)), 3),
        "flow_per_revision": round(sum(flows.values()) / max(1, len(chosen)), 2),
        "flow": dict(flows),
        "joins_named": sum(1 for d in rep.changed if d.join),
        "toward_original": round(similarity(rep.text, original) - similarity(text, original), 4),
        "voice_before": round(dv.measure(_flat(text), _flat(own)).distance, 3),
        "voice_after": round(dv.measure(_flat(rep.text), _flat(own)).distance, 3),
        "share_changed": round(rc.share(changes, rep.text), 3),
        "requests": rep.requests, "minutes": round((time.time() - t0) / 60, 1),
        "changes": [{"notes": [n.problem[:100] for n in d.passage.notes],
                     "old": d.passage.text, "new": d.new} for d in rep.changed],
    }


class Fake:
    """No model: Stevenson's paragraph for each faulted one (the tests' fake)."""

    def __init__(self):
        from test_revise_engine import Good
        self._g = Good()
        self.model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **kw):
        return self._g.generate_text(prompt, system_prompt, **kw)


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="revise")
    ap.add_argument("--sizes", default=",".join(str(s) for s in SIZES))
    ap.add_argument("--kinds", default="", help="planted kinds only (comma separated)")
    ap.add_argument("--no-whole", action="store_true")
    ap.add_argument("--out", help="write the figures here instead of tier_runs")
    ap.add_argument("--path", action="store_true",
                    help="A.36: the whole path, critique to revision")
    ap.add_argument("--rules-ab", type=int, default=0, metavar="N",
                    help="A.9 (d): the critique without and with the house rules, N times each")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    sys.path.insert(0, str(mt.ROOT / "tests"))
    import drafting_project as dp
    from src.ai import model_tier, revise_engine as re_, revise_notes as rn
    if args.fake:
        llm = Fake()
    else:
        llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
    if llm is None:
        print("The model could not be built.")
        return 2
    tier = args.tier or ("mid" if args.fake else model_tier.tier_of(llm))
    work = Path(tempfile.mkdtemp(prefix="revise-"))
    try:
        p = dp.build(work, faulted=True)
        ch = p.manuscript.chapters[4]
        text = ch.content
        notes = rn.from_report(dp.critique_report(), dp.TITLES[4], text)
        import measure_drafting as md
        counted = md.Counting(llm) if not args.fake else llm
        eng = re_.Engine(p, ch, None, llm=counted, tier=tier, versions=3)
        if args.fake:
            eng.requests = 0
        if args.rules_ab:
            print("the critique without and with the house rules …", flush=True)
            result = rules_ab(counted, p, ch, tier, args.fake, args.rules_ab)
            print(json.dumps({k: result[k] for k in ("without", "with")}), flush=True)
            out = {"date": time.strftime("%Y-%m-%d"),
                   "model": "fake" if args.fake else (args.box or args.model), "tier": tier,
                   "rules_ab": result}
            path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"written {path}")
            return 0
        if args.path:
            print("the whole path …", flush=True)
            result = whole_path(counted, p, ch, tier, args.fake)
            print(json.dumps(result), flush=True)
            out = {"date": time.strftime("%Y-%m-%d"),
                   "model": "fake" if args.fake else (args.box or args.model), "tier": tier,
                   "path": result}
            path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"written {path}")
            return 0
        kinds = {k.strip() for k in args.kinds.split(",") if k.strip()}
        rows = []
        for size in [int(s) for s in args.sizes.split(",") if s.strip()]:
            for fault in dp.PLANTED:
                if kinds and fault["kind"] not in kinds:
                    continue
                note = next((n for n in notes if n.located and n.quote
                             and rn._norm(n.quote)[:40] == rn._norm(fault["quote"])[:40]), None)
                if note is None:
                    print(f"  {fault['kind']}: its note was not located; skipped", flush=True)
                    continue
                print(f"{size} words: {fault['kind']} …", flush=True)
                r = one_fault(eng, text, fault, note, size)
                rows.append(r)
                print("   ", json.dumps({k: r[k] for k in ("passage_words", "requests",
                                                            "seconds", "best")}), flush=True)
        table = [summary(rows, s) for s in sorted({r["size"] for r in rows})]
        for t in table:
            print(json.dumps(t), flush=True)
        whole = None
        if not args.no_whole:
            print("the whole chapter at 450 words …", flush=True)
            eng2 = re_.Engine(p, ch, None, llm=counted, tier=tier, versions=3)
            whole = whole_chapter(eng2, text, [n for n in notes if n.found != "whole"],
                                  eng2.own().text)
            print(json.dumps(whole), flush=True)
        out = {"date": time.strftime("%Y-%m-%d"),
               "model": "fake" if args.fake else (args.box or args.model), "tier": tier,
               "table": table, "whole": whole,
               "rows": [{k: v for k, v in r.items() if k != "chosen"} for r in rows],
               "chosen": {f"{r['size']}-{r['kind']}": r["chosen"] for r in rows}}
        path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"written {path}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
