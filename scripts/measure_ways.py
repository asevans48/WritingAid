#!/usr/bin/env python3
"""A.40 (4 Dec): the ways of writing a beat, measured against today's.

One model at a time, never with the tests, no frontier model.

    # the made-up project (A.12), on the box: the key on stdin
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/measure_ways.py --box critic --key-stdin --label ways-box
    # on a local model
    venv/bin/python scripts/measure_ways.py --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit \\
        --label ways-gemma
    # the writer's own manuscript, LOCAL ONLY, read-only (4 Dec: "yes please measure on my
    # manuscript"): figures only in the repository; the pairs page outside it
    venv/bin/python scripts/measure_ways.py --model mlx:… --project "/path/X.writerproj" \\
        --chapters 6,7 --label ways-own-gemma

For each way (``draft_way.WAYS``, and today's twice to know the spread
between two runs) the chapter's beats are drafted by the engine, and
each beat is scored: distance from the writer (``draft_voice.measure``
on the beat with the chapter so far, as the engine ranks), the verdict,
runs of eight words copied from the writer's text, fixes still failing,
a restated sentence at the join, words, requests and seconds.

``--pairs`` also writes the page of unlabelled pairs (today's beat and
the best way's, shuffled, the key at the bottom).
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure_tiers as mt  # noqa: E402


def _counting(llm):
    import measure_drafting as md
    return md.Counting(llm)


def _local(llm) -> bool:
    p = str(getattr(getattr(llm, "provider", None), "value", getattr(llm, "provider", ""))).lower()
    return "mlx" in p or "huggingface_local" in p or "local" in p


def _session(p, ch, folder: Path):
    from src.ai import draft_session as ds, draft_engine as de
    store = ds.Sessions(str(folder / "m.writerproj"))
    s = store.start(p, ch)
    beats = [de.beat_from({"id": e.id, "title": e.text, "happens": e.description,
                           "payoff": i == len(ch.planning.events) - 1}, i)
             for i, e in enumerate(sorted(ch.planning.events, key=lambda e: e.order))]
    if beats:
        beats[-1]["marks"] = ["delivers"]
    s.agree_payoff({"turns": "", "moment": beats[-1]["description"] if beats else "",
                    "agreed": True} if beats else {})
    s.agree_outline(beats)
    s.approve("Write it")
    return store, s, beats


def draft_one(llm, p, ch, way, tier: str, folder: Path) -> Dict[str, Any]:
    from src.ai import draft_engine as de, draft_voice as dv, draft_ask as da
    from src.ai.rewrite_quality import restated_sentences
    store, s, beats = _session(p, ch, folder)
    t0 = time.time()
    counted = _counting(llm)
    eng = de.Engine(p, ch, s, llm=counted, tier=tier, keep=lambda: None, versions=3, way=way)
    rep = eng.run()
    own = eng.own.text
    rows = []
    running = ""
    prev = ""
    for d in sorted(rep.done, key=lambda d: d.index):
        m = dv.measure((running + "\n\n" + d.text).strip()[-12000:], own)
        rows.append({"beat": d.index + 1, "words": len(d.text.split()),
                     "distance": round(m.distance, 3), "verdict": m.verdict,
                     "copied": len(da.copied(d.text, own)),
                     "fixes": sum(1 for f in d.notes if getattr(f, "weight", "") == "fix"
                                  and getattr(f, "kind", "") != "voice"),
                     "join": len(restated_sentences(d.text, prev)[:1]) if prev else 0})
        running += "\n\n" + d.text
        prev = d.text
    whole = dv.measure(rep.text, own) if rep.text.strip() else None
    return {"way": getattr(way, "name", "today"), "beats": rows,
            "whole_distance": round(whole.distance, 3) if whole else None,
            "whole_verdict": whole.verdict if whole else "",
            "done": len(rep.done), "of": len(beats), "requests": counted.requests,
            "seconds": round(time.time() - t0, 1), "text": rep.text}


def summary(run: Dict[str, Any]) -> Dict[str, Any]:
    rows = run["beats"] or [{}]
    n = max(1, len(run["beats"]))
    # a beat too short to measure has no distance (NaN): left out of the mean
    dist = [r["distance"] for r in rows if r.get("distance") == r.get("distance")
            and r.get("distance") is not None]
    return {"way": run["way"], "done": f"{run['done']}/{run['of']}",
            "mean_distance": round(sum(dist) / len(dist), 3) if dist else None,
            "measured_beats": len(dist),
            "whole_distance": run["whole_distance"],
            "yours_or_close": sum(1 for r in rows if r.get("verdict") in ("yours", "close")),
            "copied_runs": sum(r.get("copied", 0) for r in rows),
            "fixes_per_beat": round(sum(r.get("fixes", 0) for r in rows) / n, 2),
            "joins_restated": sum(r.get("join", 0) for r in rows),
            "words": sum(r.get("words", 0) for r in rows), "requests": run["requests"],
            "seconds": run["seconds"]}


def pairs_page(project_name: str, today: Dict[str, Any], best: Dict[str, Any], path: Path) -> None:
    import re
    a = [x for x in re.split(r"\n\s*\n", today["text"]) if x.strip()]
    b = [x for x in re.split(r"\n\s*\n", best["text"]) if x.strip()]
    lines = [f"# Which sounds more like the writer? ({project_name})", "",
             "Read each pair and note A or B. The key is at the bottom.", ""]
    key = []
    rnd = random.Random(7)
    for i in range(min(6, len(a), len(b))):
        first_is_today = rnd.random() < 0.5
        x, y = (a[i], b[i]) if first_is_today else (b[i], a[i])
        lines += [f"## Pair {i + 1}", "", "**A.** " + x, "", "**B.** " + y, ""]
        key.append(f"Pair {i + 1}: A is {'today' if first_is_today else best['way']}")
    lines += ["---", "Key:"] + [f"- {k}" for k in key]
    path.write_text("\n".join(lines), encoding="utf-8")


def _load_own(path: str, folder: Path):
    """The writer's project, loaded read-only from a copy in a scratch folder."""
    from src.models.project import WriterProject
    src = Path(path)
    dst = folder / src.name
    shutil.copy2(src, dst)
    sub = src.parent / "subprojects"
    if sub.exists():
        shutil.copytree(sub, folder / "subprojects")
    chapters_dir = src.parent / "chapters"
    if chapters_dir.exists():
        shutil.copytree(chapters_dir, folder / "chapters")
    p = WriterProject.load_project(str(dst))
    p.project_path = str(dst)
    return p


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="ways")
    ap.add_argument("--ways", default="today,today,continue,more_writer,barred,sampling,"
                                      "more_versions,again")
    ap.add_argument("--project", help="the writer's own project (local models only)")
    ap.add_argument("--chapters", default="", help="numbers of written chapters to redraft")
    ap.add_argument("--pairs", action="store_true")
    args = ap.parse_args(argv)
    if args.project and args.box:
        print("Refused: the writer's manuscript is measured on a local model only.")
        return 2
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    sys.path.insert(0, str(mt.ROOT / "tests"))
    from src.ai import draft_way, model_tier
    llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
    if llm is None:
        print("The model could not be built.")
        return 2
    if args.project and not _local(llm):
        print("Refused: the model is not on this computer.")
        return 2
    tier = args.tier or model_tier.tier_of(llm)
    work = Path(tempfile.mkdtemp(prefix="ways-"))
    if args.project:
        if Path(args.project).resolve().parent in work.parents:
            return 2
        p = _load_own(args.project, work)
        from src.ai import plan_changes
        chs = plan_changes._chapters(p)
        want = [int(x) for x in args.chapters.split(",") if x.strip()]
        targets = [c for c in chs if (not want or c.number in want) and c.planning.events
                   and (c.content or "").strip()]
        for c in targets:                      # the writer's own chapter is the yardstick
            c.real_text = c.content
            c.content = ""
    else:
        import drafting_project as dp
        p = dp.build(work)
        targets = [p.manuscript.chapters[6]]
    if not targets:
        print("No chapter with a plan's beats to draft.")
        return 2
    names = [n.strip() for n in args.ways.split(",") if n.strip()]
    runs: List[Dict[str, Any]] = []
    for ch in targets:
        for i, name in enumerate(names):
            way = draft_way.WAYS[name] if name in draft_way.WAYS else \
                draft_way.together(*name.split("+"))
            print(f"chapter {ch.number}: {name} …", flush=True)
            folder = work / f"run-{ch.number}-{i}"
            folder.mkdir()
            r = draft_one(llm, p, ch, way, tier, folder)
            r["chapter"] = ch.number
            runs.append(r)
            print("   ", json.dumps(summary(r)), flush=True)
    table = [dict(summary(r), chapter=r["chapter"]) for r in runs]
    out = {"date": time.strftime("%Y-%m-%d"), "model": args.box or args.model, "tier": tier,
           "own_manuscript": bool(args.project), "table": table,
           "per_beat": [{"way": r["way"], "chapter": r["chapter"], "beats": r["beats"]}
                        for r in runs]}
    if not args.project:
        out["texts"] = {f"{r['chapter']}-{r['way']}-{k}": r["text"] for k, r in enumerate(runs)}
    mt.RUNS.mkdir(parents=True, exist_ok=True)
    path = mt.RUNS / f"{out['date']}-{args.label}.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"written {path.relative_to(mt.ROOT)}")
    if args.pairs and runs:
        today = next(r for r in runs if r["way"] == "today")
        best = min((r for r in runs if r["way"] != "today" and r["beats"]),
                   key=lambda r: summary(r)["mean_distance"] or 99.0, default=None)
        if best is not None:
            where = (Path(tempfile.gettempdir()) / f"{args.label}-pairs.md" if args.project
                     else mt.RUNS / f"{out['date']}-{args.label}-pairs.md")
            pairs_page(p.name, today, best, where)
            print(f"pairs page: {where}")
    shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
