"""A.19 (4 Dec): measured early, with real models, before the pieces that
rely on the answers are built.

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/measure_voice_revise.py --box critic --key-stdin --label voice-box
    venv/bin/python scripts/measure_voice_revise.py \\
        --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label voice-gemma4-26b
    venv/bin/python scripts/measure_voice_revise.py --fake          # the plumbing only

On A.12's made-up project (Stevenson's *Kidnapped*, chapters 1-6, as the
writer's own; never one of the writer's projects), one request at a time,
never beside the tests, no frontier model. Settings live in a throwaway
home folder. Writes only to ``docs/publishing/tier_runs/``.

1. **Does a rewrite move the voice?** :data:`BEATS` beats, each drafted
   four ways (no voice brief; the brief's instructions only; the writer's
   passages only; both), then each rewritten once with the differences
   ``draft_voice.measure`` names. The distance before and after, and how
   many crossed the "yours" line.
2. **How much to write at once.** The first eight beats as one outline,
   written by the beat, by the scene (two beats a request) and in one
   pass, ``--repeats`` times each: the distance by beat, each beat's words
   against its plan, beats missed, joins flagged, requests and minutes.
3. **Is more than one version worth it?** Each beat's "both" draft and two
   more versions (other passages, a little hotter): the one kept by fewest
   ``fix`` findings then closest voice, for one, two and three versions.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure_tiers as mt  # noqa: E402

WORDS = 450
SYSTEM = ("You draft fiction for a writer, in the writer's voice. Write prose only: no title, "
          "no heading, no notes, no summary before or after.")

#: Beats for a chapter 7 and 8 of the made-up project (the first four are
#: chapter 7's plan). Made up for this measurement; nothing is the writer's.
BEATS = [
    ("He wakes bound in the hold", "Dark, pain, the noise of the sea; he understands he is at sea."),
    ("Mr. Riach tends him", "The second officer dresses his head and speaks kindly."),
    ("Bound for the Carolinas", "Riach tells him the brig's course and the fate of boys sold there."),
    ("Moved to the forecastle", "Riach makes the captain move him forward; he meets the crew and Ransome."),
    ("Ransome's arm", "The cabin-boy shows the scars Mr. Shuan gave him and boasts of them."),
    ("The crew's kindness", "Rough men share their biscuit with him and tell him of their homes."),
    ("Hoseason at prayer", "He sees the captain reading the Bible, sober and grave, and cannot square it with what he knows."),
    ("Shuan in drink", "The first officer, drunk at night, curses the boy and the brig."),
    ("The fog off Mull", "A thick fog comes down; the brig creeps along with the lead going."),
    ("David is made cabin-boy", "He is sent aft to the round-house to wait on the officers in Ransome's place."),
    ("The round-house", "He learns the small cabin: the arms on the wall, the brandy, the two berths."),
    ("Riach's story", "In drink the second officer tells of his ruined life ashore."),
    ("A boat in the fog", "The brig runs down a small boat; one man is caught up on board."),
    ("The stranger's belt", "The rescued man wears a belt of gold and a fine French coat; he is a Jacobite."),
    ("The captain's offer", "Hoseason bargains with the stranger to set him ashore for money."),
    ("Overheard", "David hears the officers plan to kill the stranger for his gold."),
    ("David's choice", "He must decide whether to warn the stranger or keep quiet and be safe."),
    ("The warning", "He tells the stranger; they count the pistols and the swords."),
    ("Barring the door", "They make the round-house ready: one door, the skylight, the windows."),
    ("Waiting for the rush", "Night; the two wait, listening for feet on the deck."),
]


def _count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9’']+", text or ""))


class Fake:
    model = "fake"

    def __init__(self, text: str):
        self.text = text
        self.i = 0

    def generate_text(self, prompt, system_prompt=None, *a, **k):
        from src.ai.draft_voice import passages
        ps = passages(self.text, WORDS)
        self.i += 1
        if "[[beat" in prompt:
            n = len(re.findall(r"^\d+\. ", prompt, re.M)) or 2
            return "\n\n".join(f"[[beat {j + 1}]]\n{ps[(self.i + j) % len(ps)]}" for j in range(n))
        return ps[self.i % len(ps)]


class Run:
    def __init__(self, llm, project, tier: str):
        from src.ai import draft_voice as dv
        self.llm, self.p, self.tier = llm, project, tier
        self.ch = project.manuscript.chapters[6]
        self.own = dv.own_before(project, self.ch)
        self.lex = dv.lexicon(self.own, project)
        self.requests = 0
        self.seconds = 0.0
        self.story = "\n".join(f"{c.number}. {c.title}: {c.planning.description}"
                               for c in project.manuscript.chapters[:6])

    def ask(self, prompt: str, temperature: float = 0.7, max_tokens: int = 1400) -> str:
        t = time.time()
        try:
            out = self.llm.generate_text(prompt, system_prompt=SYSTEM, temperature=temperature,
                                         max_tokens=max_tokens) or ""
        except Exception as e:                      # noqa: BLE001
            print(f"    request failed: {e}", flush=True)
            out = ""
        self.requests += 1
        self.seconds += time.time() - t
        from src.ai.output_sanitizer import strip_meta_tokens
        return strip_meta_tokens(out).strip()

    def voice(self, way: str, skip: int = 0) -> str:
        from src.ai import draft_voice as dv
        parts = []
        if way in ("instructions", "both"):
            parts.append("THE WRITER'S VOICE (measured from their own chapters):\n- "
                         + "\n- ".join(dv._instructions(self.own.text)))
            parts.append("WHAT IS DISTINCTIVE:\n" + self.lex.short())
        if way in ("passages", "both"):
            n = {"small": 2, "mid": 4}.get(self.tier, 6)
            ex = dv.choose_examples(self.p, self.ch, self.own, n=n + skip,
                                    pov="David Balfour")[skip:]
            parts.append("PASSAGES THE WRITER WROTE (for the voice only; never copy a line or "
                         "an event):\n" + "\n\n---\n\n".join(ex))
        return "\n\n".join(parts)

    def beat_prompt(self, title: str, desc: str, way: str, before: str = "", skip: int = 0) -> str:
        return (f"THE STORY SO FAR (a line a chapter):\n{self.story}\n\n"
                + (f"THE LAST WORDS WRITTEN:\n…{before[-1500:]}\n\n" if before else "")
                + f"THE BEAT TO WRITE: {title}. {desc}\n"
                f"About {WORDS} words. First person, past tense: David Balfour, a grown man "
                "telling of his youth, in 1751.\n\n" + self.voice(way, skip)
                + "\n\nWrite this beat now, and stop where it ends.")

    def measure(self, text: str):
        from src.ai import draft_voice as dv
        return dv.measure(text, self.own.text)

    def rewrite(self, text: str, m) -> str:
        diffs = "\n".join("- " + d.words for d in m.differences) or "- (none named)"
        return self.ask("Rewrite this passage so it reads like the writer. Keep every event, "
                        "person and line of speech; change only how it is written.\n\n"
                        f"WHAT TO CHANGE:\n{diffs}\n\nTHE PASSAGE:\n{text}\n\n"
                        "Write the passage again, prose only.")

    def fixes(self, text: str, title: str, desc: str) -> int:
        from src.ai import draft_brief, draft_checks as dc
        brief = draft_brief.brief_for(self.p, self.ch)
        found = dc.check(text, brief=brief, beat=dc.Beat(title=title, description=desc,
                                                         words=WORDS),
                         own=self.own, lex=self.lex)
        return len(dc.fixes(found))


def _d(m) -> Optional[float]:
    return None if m.distance != m.distance else round(m.distance, 3)


def part1(run: Run, beats) -> Dict[str, Any]:
    from src.ai import draft_voice as dv
    rows = []
    for i, (title, desc) in enumerate(beats):
        for way in ("none", "instructions", "passages", "both"):
            text = run.ask(run.beat_prompt(title, desc, way))
            m = run.measure(text)
            again = run.rewrite(text, m) if m.verdict != dv.TOO_SHORT else ""
            m2 = run.measure(again) if again else m
            rows.append({"beat": i, "way": way, "words": _count(text), "before": _d(m),
                         "after": _d(m2), "verdict_before": m.verdict, "verdict_after": m2.verdict,
                         "text": text, "rewrite": again})
            print(f"  1 beat {i:2} {way:12} {_d(m)} -> {_d(m2)} ({_count(text)} words)", flush=True)
    out: Dict[str, Any] = {"rows": rows, "by_way": {}}
    for way in ("none", "instructions", "passages", "both"):
        rs = [r for r in rows if r["way"] == way and r["before"] is not None and r["after"] is not None]
        if not rs:
            continue
        out["by_way"][way] = {
            "n": len(rs),
            "before_mean": round(statistics.mean(r["before"] for r in rs), 3),
            "after_mean": round(statistics.mean(r["after"] for r in rs), 3),
            "moved_closer": sum(1 for r in rs if r["after"] < r["before"]),
            "yours_before": sum(1 for r in rs if r["before"] < dv.YOURS_BELOW),
            "yours_after": sum(1 for r in rs if r["after"] < dv.YOURS_BELOW),
            "crossed": sum(1 for r in rs if r["before"] >= dv.YOURS_BELOW > r["after"]),
        }
    return out


def _split_beats(text: str, n: int) -> List[str]:
    parts = re.split(r"^\s*\[\[\s*beat\s+(\d+)\s*\]\]\s*$", text, flags=re.M | re.I)
    got = {}
    for k in range(1, len(parts) - 1, 2):
        got[int(parts[k])] = parts[k + 1].strip()
    return [got.get(j + 1, "") for j in range(n)]


def part2(run: Run, beats, repeats: int) -> Dict[str, Any]:
    from src.ai.rewrite_quality import restated_sentences
    outline = beats[:8]
    listing = "\n".join(f"{j + 1}. {t}. {d}" for j, (t, d) in enumerate(outline))
    rows = []
    for rep in range(repeats):
        for mode in ("beat", "scene", "chapter"):
            r0, s0 = run.requests, run.seconds
            texts: List[str] = []
            if mode == "beat":
                for t, d in outline:
                    texts.append(run.ask(run.beat_prompt(t, d, "both", "\n\n".join(texts))))
            else:
                size = 2 if mode == "scene" else len(outline)
                for a in range(0, len(outline), size):
                    group = outline[a:a + size]
                    sub = "\n".join(f"{a + j + 1}. {t}. {d}" for j, (t, d) in enumerate(group))
                    prompt = (f"THE STORY SO FAR (a line a chapter):\n{run.story}\n\n"
                              f"THE WHOLE CHAPTER'S OUTLINE:\n{listing}\n\n"
                              + (f"THE LAST WORDS WRITTEN:\n…{texts[-1][-1500:]}\n\n"
                                 if texts else "")
                              + f"WRITE THESE BEATS:\n{sub}\n\nAbout {WORDS} words each. First "
                              "person, past tense: David Balfour, in 1751. Start each beat with "
                              "its marker on a line of its own, [[beat N]], then the prose.\n\n"
                              + run.voice("both") + "\n\nWrite them now.")
                    out = run.ask(prompt, max_tokens=900 * len(group) + 400)
                    texts += _split_beats(out, len(outline))[a:a + size]
            dists = [_d(run.measure(t)) if t else None for t in texts]
            words = [_count(t) for t in texts]
            joins = sum(1 for x, y in zip(texts, texts[1:]) if x and y and restated_sentences(y, x))
            row = {"repeat": rep, "mode": mode, "distances": dists, "words": words,
                   "missed": sum(1 for t in texts if _count(t) < 60), "joins_flagged": joins,
                   "requests": run.requests - r0, "minutes": round((run.seconds - s0) / 60, 2)}
            rows.append(row)
            print(f"  2 {mode:8} rep {rep}: words {words} dist {dists} joins {joins} "
                  f"{row['minutes']} min", flush=True)
    summary = {}
    for mode in ("beat", "scene", "chapter"):
        rs = [r for r in rows if r["mode"] == mode]
        ds = [d for r in rs for d in r["distances"] if d is not None]
        first = [w for r in rs for w in r["words"][:4]]
        last = [w for r in rs for w in r["words"][4:]]
        summary[mode] = {
            "distance_mean": round(statistics.mean(ds), 3) if ds else None,
            "distance_first_half": round(statistics.mean(
                [d for r in rs for d in r["distances"][:4] if d is not None] or [0]), 3),
            "distance_second_half": round(statistics.mean(
                [d for r in rs for d in r["distances"][4:] if d is not None] or [0]), 3),
            "words_first_half": round(statistics.mean(first), 1) if first else 0,
            "words_second_half": round(statistics.mean(last), 1) if last else 0,
            "missed": sum(r["missed"] for r in rs), "joins_flagged": sum(r["joins_flagged"] for r in rs),
            "requests": sum(r["requests"] for r in rs),
            "minutes": round(sum(r["minutes"] for r in rs), 2)}
    return {"rows": rows, "summary": summary}


def part3(run: Run, beats, part1_rows) -> Dict[str, Any]:
    rows = []
    for i, (title, desc) in enumerate(beats):
        first = next((r["text"] for r in part1_rows if r["beat"] == i and r["way"] == "both"), "")
        r0, s0 = run.requests, run.seconds
        versions = [first]
        for k in (1, 2):
            versions.append(run.ask(run.beat_prompt(title, desc, "both", skip=2 * k),
                                    temperature=0.7 + 0.15 * k))
        scored = []
        for v in versions:
            m = run.measure(v)
            d = m.distance if m.distance == m.distance else 9.0
            scored.append((run.fixes(v, title, desc), d))
        best = {n: min(scored[:n]) for n in (1, 2, 3)}
        rows.append({"beat": i, "scored": scored, "best": best,
                     "extra_requests": run.requests - r0,
                     "extra_minutes": round((run.seconds - s0) / 60, 2)})
        print(f"  3 beat {i:2}: {scored}", flush=True)
    summary = {}
    for n in (1, 2, 3):
        summary[f"best_of_{n}"] = {
            "fixes_mean": round(statistics.mean(r["best"][n][0] for r in rows), 2),
            "distance_mean": round(statistics.mean(r["best"][n][1] for r in rows), 3)}
    summary["minutes_per_extra_version"] = round(
        sum(r["extra_minutes"] for r in rows) / max(1, 2 * len(rows)), 2)
    return {"rows": rows, "summary": summary}


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", help="a local spec, e.g. mlx:mlx-community/…")
    ap.add_argument("--box", help="a model name on the writer's server")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--tier", help="measure as this tier (else the model's own)")
    ap.add_argument("--beats", type=int, default=len(BEATS))
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--parts", default="1,2,3")
    ap.add_argument("--label", default="voice")
    ap.add_argument("--fake", action="store_true")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mt._scratch_home()
    sys.path.insert(0, str(mt.ROOT))
    sys.path.insert(0, str(mt.ROOT / "tests"))
    import tempfile
    import drafting_project as dp
    from src.ai import model_tier
    p = dp.build(Path(tempfile.mkdtemp(prefix="a19-")))
    if args.fake:
        llm = Fake(dp.real_chapter_7() + "\n\n" + dp.chapter_text(6))
    else:
        llm = mt.box_model(args.box, key) if args.box else mt.local_model(args.model)
    if llm is None:
        print("The model could not be built.")
        return 2
    tier = args.tier or ("large" if args.fake else model_tier.tier_of(llm))
    run = Run(llm, p, tier)
    beats = BEATS[:args.beats]
    parts = set(args.parts.split(","))
    started = time.time()
    result: Dict[str, Any] = {"label": args.label, "model": args.box or args.model or "fake",
                              "tier": tier, "when": time.strftime("%Y-%m-%d %H:%M"),
                              "own_words": run.own.words, "beats": len(beats)}
    print(f"tier {tier}; {len(beats)} beats; the writer's own words {run.own.words:,}", flush=True)
    p1 = part1(run, beats) if "1" in parts else {"rows": []}
    if "1" in parts:
        result["part1"] = p1
        print(json.dumps(p1["by_way"], indent=1), flush=True)
    if "2" in parts:
        result["part2"] = part2(run, beats, args.repeats)
        print(json.dumps(result["part2"]["summary"], indent=1), flush=True)
    if "3" in parts and p1["rows"]:
        result["part3"] = part3(run, beats, p1["rows"])
        print(json.dumps(result["part3"]["summary"], indent=1), flush=True)
    result["requests"] = run.requests
    result["minutes"] = round((time.time() - started) / 60, 1)
    print(f"{run.requests} requests, {result['minutes']} minutes", flush=True)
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
