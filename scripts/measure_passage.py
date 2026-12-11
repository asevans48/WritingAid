"""A.46 (5 Dec): working on a piece of a chapter, measured.

On the made-up project's chapter 5 (Stevenson's, public domain) with its
eight planted faults (A.27):

1. **Finding** (no model): the forty requests in
   ``tests/drafting_project.FINDING``, ten of each way of naming a passage
   (a selection, a quote, a place, a description), through
   ``passage_ref.resolve``: right (sure, and the passage meant), asked
   (places offered; the one meant among them or not), wrong (sure of
   another passage: must be nil), none.
2. **Finding by the model** on the ten descriptions: the model reads the
   chapter and copies the first words of the paragraph meant; right when
   those words open a paragraph holding the words wanted.
3. **The three kinds** (``passage_work.run``) on the eight planted
   faults' paragraphs and a few clean ones: versions offered of three;
   versions left out, by why; hands off (a version holding eight words in
   a row from outside the passage: must be nil); the chapter's distance
   from its writer before and after with the first version in (flat);
   for a planted fault, how near the revision comes to Stevenson's own
   paragraph against the faulted one; seconds. Suggestions: whether the
   critique names the planted fault.

One model at a time, never with the tests, never a frontier model:

    HOME=$(mktemp -d) HF_HOME=~/.cache/huggingface HF_HUB_OFFLINE=1 venv/bin/python \\
        scripts/measure_passage.py --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit \\
        --label passage-gemma
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_passage.py --box critic --key-stdin --label passage-box
    venv/bin/python scripts/measure_passage.py --fake          # no model: the figures' shape
    venv/bin/python scripts/measure_passage.py --finding       # the finder alone, no model

Nothing from the writer's projects is read or sent. The figures go in
``docs/publishing/tier_runs/<date>-<label>.json``.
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
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure_tiers as mt  # noqa: E402

KINDS = ("rephrase", "revise", "suggest")
CLEAN = (0, 2, 5, 14, 27, 38, 39, 21)          # paragraphs with no planted fault (40+ words)
WORDS = {"rephrase": "tighten it", "suggest": "what would you change here?"}
NAMED = {"restates": r"repeat|restat|again|already|said before",
         "adverbs": r"adverb|\bvery\b|-ly\b",
         "summary": r"\btell|\bshow|summar|abstract|telling",
         "dialogue_tags": r"\btag|adverb|attribution",
         "stock_phrase": r"wave of dread|stock|clich|suddenly|familiar phrase",
         "tense": r"\btense|present|past",
         "repeated_word": r"\bgreat\b|repeat|repetition",
         "fact": r"\bage\b|fourteen|seventeen|continuity|contradict"}
WHY = (("names", r"introduces|spells|name"), ("invented", r"\badds\b"),
       ("tense or person", r"tense|person"), ("length", r"much shorter|much longer"),
       ("untouched", r"word for word"), ("note not met", r"Not met"),
       ("copied or retold", r"repeats text|retells"), ("stock phrasing", r"stock"),
       ("same", r"unchanged|re-wrapped|same as another"), ("could not", r"could not"),
       ("order", r"order"), ("do-not-write", r"do-not-write"))


def _paras(text: str):
    out, pos = [], 0
    for m in re.finditer(r"\n\s*\n", text):
        out.append((pos, m.start()))
        pos = m.end()
    out.append((pos, len(text)))
    return out


def _flat(text: str) -> str:
    return re.sub(r"(?<!\n)\n(?!\n)", " ", text or "")


def _k(s: str) -> str:
    return " ".join((s or "").split()).lower()


# ── 1. Finding, no model ───────────────────────────────────────────────

def finding(p, ch, requests) -> Dict[str, Any]:
    from src.ai import passage_ref as pr
    t = ch.content
    rows = []
    for r in requests:
        sel = cur = None
        if "sel" in r:
            a = t.index(r["sel"])
            sel = (a, a + len(r["sel"]))
        if "at" in r:
            cur = t.index(r["at"]) + 3
        ref = pr.resolve(r["message"], t, selection=sel, cursor=cur, project=p, chapter=ch)
        if ref.found and ref.sure:
            out = "right" if r["want"] in ref.text else "wrong"
        elif ref.choices:
            out = "asked_right" if any(r["want"] in c.text for c in ref.choices) else \
                "asked_wrong"
        else:
            out = "none"
        rows.append({"id": r["id"], "kind": r["kind"], "message": r["message"], "out": out,
                     "how": ref.how, "label": ref.label, "why": ref.why,
                     "choices": [c.label for c in ref.choices]})
    by = {}
    for kind in ("selection", "quote", "place", "description"):
        c = Counter(x["out"] for x in rows if x["kind"] == kind)
        by[kind] = dict(c)
    return {"constants": {"MARGIN": pr.MARGIN, "LEAST_SCORE": pr.LEAST_SCORE,
                          "LEAST_TERMS": pr.LEAST_TERMS},
            "by_kind": by, "wrong": [x for x in rows if x["out"] == "wrong"],
            "not_right": [x for x in rows if x["out"] != "right"], "rows": rows}


# ── 2. Finding by the model ────────────────────────────────────────────



def _where(words: str, t: str, paras) -> Optional[Tuple[int, int]]:
    """The paragraph holding the model's words, wherever in it they are
    (a model often quotes from inside the paragraph, or keeps its opening
    quotation mark). Compared without quotation marks or case."""
    def bare(x: str) -> str:
        return _k(re.sub(r"[“”‘’\"']", "", x))
    if not words or words.strip().upper() == "NONE":
        return None
    key = bare(words)
    key = key[:max(12, len(key) - 4)]
    if len(key) < 12:
        return None
    for s, e in paras:
        if key in bare(t[s:e]):
            return (s, e)
    return None


def model_find(llm, p, ch, requests) -> Dict[str, Any]:
    """The app's own ``passage_pick.ask`` on each description (A.47), and
    for those the rules ask about, whether the right place is now first."""
    from src.ai import passage_pick as pp, passage_ref as pr
    t = ch.content
    rows = []
    for r in requests:
        if r["kind"] != "description":
            continue
        seen: List[str] = []

        class Keep:                                   # the reply, for the record
            def generate_text(self, *a, **k):
                out = llm.generate_text(*a, **k)
                seen.append(out or "")
                return out
        t0 = time.time()
        try:
            got = pp.ask(Keep(), t, r["message"], p)
        except Exception as e:                              # noqa: BLE001
            got, seen = None, [f"(error {e})"]
        secs = round(time.time() - t0, 1)
        out = "none" if got is None else "right" if r["want"] in got.text else "wrong"
        row = {"id": r["id"], "out": out, "reply": (seen[0] if seen else "").strip()[:120],
               "seconds": secs}
        ref = pr.resolve(r["message"], t, project=p, chapter=ch)
        if pp.wanted(ref):
            ordered, model_s = pp.first(ref, got)
            row["asked_first_right"] = r["want"] in ordered.choices[0].text
            row["asked_first_is_models"] = model_s
        rows.append(row)
        print(f"  find {r['id']}: {out} ({secs}s)"
              + (f", asked: first {'right' if row['asked_first_right'] else 'wrong'}"
                 if "asked_first_right" in row else ""), flush=True)
    return {"tally": dict(Counter(x["out"] for x in rows)), "rows": rows}


def rescore(path: Path, ch, requests) -> int:
    """Score the model's saved replies again with today's scorer; the old
    tally is kept as ``tally_before_rescore``."""
    run = json.loads(path.read_text(encoding="utf-8"))
    mf = run.get("model_find") or {}
    want = {r["id"]: r["want"] for r in requests}
    t, paras = ch.content, _paras(ch.content)
    for row in mf.get("rows", []):
        words = " ".join(row["reply"].strip().split()[:8])
        hit = _where(words, t, paras)
        row["out"] = ("none" if hit is None else
                      "right" if want[row["id"]] in t[hit[0]:hit[1]] else "wrong")
    mf.setdefault("tally_before_rescore", mf.get("tally"))
    mf["tally"] = dict(Counter(x["out"] for x in mf.get("rows", [])))
    path.write_text(json.dumps(run, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(mf["tally"]))
    return 0


# ── 3. The three kinds ─────────────────────────────────────────────────

def _why_kind(reason: str) -> str:
    for name, rx in WHY:
        if re.search(rx, reason or "", re.I):
            return name
    return "flow or other"


def _outside(version: str, text: str, s: int, e: int) -> bool:
    """Eight words in a row from outside the passage (before or after it)."""
    out = _k(text[max(0, s - 3000):s] + " \n " + text[e:e + 3000]).split()
    grams = {" ".join(out[i:i + 8]) for i in range(len(out) - 7)}
    passage = _k(text[s:e]).split()
    inside = {" ".join(passage[i:i + 8]) for i in range(len(passage) - 7)}
    v = _k(version).split()
    return any(" ".join(v[i:i + 8]) in grams and " ".join(v[i:i + 8]) not in inside
               for i in range(len(v) - 7))


def _near(a: str, b: str) -> float:
    return round(difflib.SequenceMatcher(None, _k(a).split(), _k(b).split(),
                                         autojunk=False).ratio(), 3)


def kinds(llm, p, ch, tier: str, kinds_wanted, clean: int) -> Dict[str, Any]:
    import drafting_project as dp
    from src.ai import draft_voice as dv, passage_ref as pr, passage_work as pw
    text = ch.content
    original = dp.chapter_text(5)
    paras = _paras(text)
    o_paras = re.split(r"\n\s*\n", original)
    own = dv.own_before(p, ch).text
    before_d = dv.measure(_flat(text), _flat(own)).distance
    jobs = [("planted", f["paragraph"], f) for f in dp.PLANTED] + \
           [("clean", i, None) for i in CLEAN[:clean]]
    rows = []
    for what, i, fault in jobs:
        s, e = paras[i]
        ref = pr.at(text, s, e, "place")
        for kind in kinds_wanted:
            words = WORDS.get(kind) or (f"{fault['problem']} {fault['fix']}" if fault else
                                        "make it plainer")
            t0 = time.time()
            res = pw.run(p, ch, ref, kind, words, llm=llm, tier=tier, text=text)
            secs = round(time.time() - t0, 1)
            row = {"what": what, "paragraph": i, "fault": fault["kind"] if fault else "",
                   "kind": kind, "offered": len(res.versions), "requests": res.requests,
                   "left_out": dict(Counter(_why_kind(w) for w in res.left_out)),
                   "left_reasons": res.left_out[:6], "why": res.why, "refused": res.refused,
                   "seconds": secs,
                   "hands_off_broken": sum(1 for v in res.versions
                                           if _outside(v.text, text, s, e)),
                   # 9 Dec: the model's reason for each version offered, and any
                   # "WHY:" line that got into a version's text (must be nil).
                   "with_reason": sum(1 for v in res.versions if getattr(v, "reason", "")),
                   "reasons": [getattr(v, "reason", "") for v in res.versions],
                   "why_left_in": sum(1 for v in res.versions
                                      if re.search(r"^\W*(why|reason)\W*:", v.text, re.I | re.M)),
                   "leaked": [v.text[-400:] for v in res.versions
                              if re.search(r"^\W*(why|reason)\W*:", v.text, re.I | re.M)]}
            if res.versions:
                first = res.versions[0].text
                after = text[:s] + first + text[e:]
                row["distance"] = [round(before_d, 3),
                                   round(dv.measure(_flat(after), _flat(own)).distance, 3)]
                if fault:
                    row["near_original"] = [_near(ref.text, o_paras[i]), _near(first, o_paras[i])]
                row["first"] = first[:600]
            if kind == "suggest" and res.said is not None:
                said = " ".join((res.said.works or []) + (res.said.issues or []) +
                                (res.said.order or []) + (res.said.dialogue or []))
                row["named"] = bool(fault and re.search(NAMED[fault["kind"]], said, re.I))
                row["issues"] = (res.said.issues or [])[:4]
            rows.append(row)
            print(f"  {what} {i} {kind}: offered {row['offered']}, left "
                  f"{row['left_out']}, {secs}s", flush=True)
    table = {}
    for kind in kinds_wanted:
        mine = [r for r in rows if r["kind"] == kind]
        if not mine:
            continue
        left = Counter()
        for r in mine:
            left.update(r["left_out"])
        d = [r["distance"] for r in mine if "distance" in r]
        near = [r["near_original"] for r in mine if "near_original" in r]
        table[kind] = {
            "passages": len(mine), "offered": sum(r["offered"] for r in mine),
            "with_none": sum(1 for r in mine if not r["offered"]),
            "left_out": dict(left), "hands_off_broken": sum(r["hands_off_broken"] for r in mine),
            "with_reason": sum(r.get("with_reason", 0) for r in mine),
            "why_left_in": sum(r.get("why_left_in", 0) for r in mine),
            "distance_before": d[0][0] if d else None,
            "distance_after_mean": round(sum(x[1] for x in d) / len(d), 3) if d else None,
            "near_original": ([round(sum(x[0] for x in near) / len(near), 3),
                               round(sum(x[1] for x in near) / len(near), 3)] if near else None),
            "named": (sum(1 for r in mine if r.get("named")) if kind == "suggest" else None),
            "seconds_mean": round(sum(r["seconds"] for r in mine) / len(mine), 1)}
    return {"table": table, "rows": rows}


# ── A fake model: the figures' shape ───────────────────────────────────

class Fake:
    model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **k):
        sys_ = system_prompt or ""
        if "first eight words" in sys_:
            return "NONE"
        m = re.search(r"=== THE PASSAGE \((?:rephrase|revise) this\) ===\n(.*?)\n\n=== THE "
                      r"TEXT AFTER", prompt or "", re.S)
        passage = m.group(1) if m else ""
        plain = re.sub(r"\bvery ", "", passage).replace("quickly ", "")
        why = "\nWHY: cut the adverbs, as asked." if "WHY:" in sys_ else ""
        if "VERSION 1" in sys_:
            return "\n\n".join(f"=== VERSION {i} ===\n{x}{why}" for i, x in
                               enumerate([plain, plain.replace(";", ","), passage], 1))
        if m:
            return plain + why
        return ("WHAT WORKS\n- The voice holds.\n\nISSUES\n- Some adverbs.\n\n"
                "Suggestion 1 (tightened):\nShort words here.\nWhy: fewer words.\n")


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--finding", action="store_true", help="the finder alone (no model)")
    ap.add_argument("--tier")
    ap.add_argument("--label", default="passage")
    ap.add_argument("--kinds", default=",".join(KINDS))
    ap.add_argument("--clean", type=int, default=4, help="clean paragraphs besides the eight")
    ap.add_argument("--no-find", action="store_true", help="skip the model's finding")
    ap.add_argument("--out", help="write the figures here instead of tier_runs")
    ap.add_argument("--rescore", help="score a saved run's finding replies again (no model)")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    sys.path.insert(0, str(mt.ROOT / "tests"))
    import drafting_project as dp
    from src.ai import model_tier
    work = Path(tempfile.mkdtemp(prefix="passage-"))
    try:
        p = dp.build(work, faulted=True)
        ch = p.manuscript.chapters[4]
        if args.rescore:
            return rescore(Path(args.rescore), ch, dp.FINDING)
        out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d")}
        print("finding, no model …", flush=True)
        out["finding"] = finding(p, ch, dp.FINDING)
        print(json.dumps(out["finding"]["by_kind"]), flush=True)
        if not args.finding:
            if args.fake:
                llm: Any = Fake()
            else:
                llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
            if llm is None:
                print("The model could not be built.")
                return 2
            tier = args.tier or ("mid" if args.fake else model_tier.tier_of(llm))
            out.update(model="fake" if args.fake else (args.box or args.model), tier=tier)
            if not args.no_find:
                print("finding by the model …", flush=True)
                out["model_find"] = model_find(llm, p, ch, dp.FINDING)
                print(json.dumps(out["model_find"]["tally"]), flush=True)
            wanted = [k.strip() for k in args.kinds.split(",") if k.strip() in KINDS]
            print("the three kinds …", flush=True)
            out["kinds"] = kinds(llm, p, ch, tier, wanted, args.clean)
            for k, v in out["kinds"]["table"].items():
                print(k, json.dumps(v), flush=True)
        path = Path(args.out) if args.out else mt.RUNS / f"{out['date']}-{args.label}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"written {path}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
