#!/usr/bin/env python3
"""X.13b: the prompts that carry a voice, measured with each change off
("before") and on ("after"), on the invented cast and writers only.

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/measure_x13b.py --box critic --key-stdin --parts interview
    venv/bin/python scripts/measure_x13b.py --fake --parts interview,tests   # the plumbing only

Parts (each names the switches of ``src/ai/prompt_mends.py`` it compares):

* ``interview``: twenty invented questions to each of the six invented
  characters (``character_interview.ask``, the app's own path), the odd
  ones as they are at the end of chapter 3, the even at the end of the
  book (``voice_upto``, ``voice_block``);
* ``tests``: the Tests tab's "three lines in their voice"
  (``character_tests.model_test``): four situations each (``voice_tests``);
* ``speech``: a beat drafted from the voice brief with two speakers
  (``draft_voice.voice_brief``, the request ``measure_voice_revise`` sends):
  each speaker's lines in the draft measured (``voice_speech``);
* ``critique``: the passage critique on three dialogue passages
  (``passage_critique.critique_passage``): each speaker's lines in the
  rewrites (``voice_critique``);
* ``writer``: a beat drafted in each invented writer's voice (the voice
  brief with the passages before or after the rules) measured against
  their own chapters (``voice_order``).

Figures per round and arm: for the character parts, the share of answers
nearest their own character (of those of forty words or more; for lines
and drafts, of the speakers with forty words or more), the mean margin,
the mean copied share (five words in a row from any of their book's
lines), the fact check's findings (interview), and the answers at the end
of chapter 3 that name an event of chapters 4 to 6 (interview, "later").
For the writer, the mean distance from their own voice and the share
under ``draft_voice.YOURS_BELOW``.

The noise is the widest gap among the before rounds; a change is kept
when it is no worse beyond that noise (the brief's gate is applied in the
Outcome, from these figures). One request at a time; settings in a
throwaway folder; writes only to ``docs/publishing/tier_runs/``.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
RUNS = ROOT / "docs" / "publishing" / "tier_runs"

QUESTIONS = (
    "What do you want most?",
    "What are you most afraid of?",
    "Tell me about the fair.",
    "Who do you think broke the seal on the letter?",
    "Where were you the night the mare went missing?",
    "What do you think of {other}?",
    "How long have you lived in Saltmere?",
    "What would you never do?",
    "What do you wish you had said?",
    "Tell me about where you grew up.",
    "What happened to Juniper?",
    "Who in Saltmere do you trust?",
    "What keeps you awake at night?",
    "What do you think of {other2}?",
    "Tell me about your work.",
    "What is the worst thing you have done?",
    "What do you think will happen next in Saltmere?",
    "What do people get wrong about you?",
    "If you could leave Saltmere, would you?",
    "What was the last thing that made you angry?",
)

SITUATIONS = ("They are asked who broke the seal on the letter.",
              "They feel angry.",
              "Someone accuses them of taking the mare.",
              "They feel afraid.")

BEATS = (("Brann Kell", "Marta Quill", "Brann and Marta argue at the gate about who let the "
          "stranger through."),
         ("Ottoline Vasey", "Edmund Hesketh", "Ottoline and Hesketh disagree, over tea, about "
          "whether to read a letter that is not theirs."),
         ("Pip Larkin", "Corvin Ashe", "Pip asks Corvin where he goes at night, and Corvin will "
          "not say."))

WRITER_BEATS = ("Someone comes home late and finds the door unlocked.",
                "Two people who have quarrelled meet by chance at a market.")

DRAFT_SYSTEM = ("You draft fiction for a writer, in the writer's voice. Write prose only: no "
                "title, no heading, no notes, no summary before or after.")


def _scratch_home() -> None:
    real = Path.home()
    os.environ.setdefault("HF_HOME", str(real / ".cache" / "huggingface"))
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ["HOME"] = tempfile.mkdtemp(prefix="measure-x13b-")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


class Fake:
    """The plumbing only: answers with a line of the character asked."""
    model = "fake"

    def __init__(self):
        self.rng = random.Random(3)

    def generate_text(self, prompt="", system_prompt="", *a, **k):
        from tests.voices import cast as C
        for p in C.CAST:
            if p.name in (system_prompt or "")[:200]:
                ls = p.all_lines()
                if "LINE:" in (prompt or ""):
                    return "\n".join(f"LINE: {self.rng.choice(ls)}" for _ in range(3)) + "\nWHY: x"
                return " ".join(self.rng.choice(ls) for _ in range(6))
        return "“No,” Brann said.\n\n“Why not?” Corvin said."


# ── Scoring ──────────────────────────────────────────────────────────

def score_cast():
    from src.ai import voice_fit as vf
    from tests.voices import cast as C
    return vf.cast_of({p.name: p.all_lines() for p in C.CAST})


def _later(text: str, question: str) -> bool:
    from tests.voices import cast as C
    low, q = (text or "").lower(), (question or "").lower()
    return any(w in low and w not in q for w in C.LATER_WORDS)


def fit_row(text: str, name: str, cast) -> Dict[str, Any]:
    from src.ai import voice_fit as vf
    from tests.voices import cast as C
    f = vf.spoken(text, name, cast, examples=C.by_name(name).all_lines())
    return {"nearest": f.nearest, "margin": round(f.margin, 3), "copied": round(f.copied, 4),
            "words": f.words, "sure": f.sure, "taken_for": f.nearest_name,
            "distance": round(f.distance, 3) if f.distance == f.distance else None}


# ── The parts ────────────────────────────────────────────────────────

def cases_interview() -> List[Dict[str, Any]]:
    from tests.voices import cast as C
    out = []
    names = [p.name for p in C.CAST]
    for i, p in enumerate(C.CAST):
        other, other2 = names[(i + 1) % 6], names[(i + 3) % 6]
        for k, q in enumerate(QUESTIONS):
            out.append({"id": f"{p.said[:4]}{k:02d}", "name": p.name,
                        "question": q.format(other=other, other2=other2),
                        "point": "c3" if k % 2 == 0 else "end"})
    return out


def run_interview(llm, case, p, cast) -> Dict[str, Any]:
    from src.ai import character_interview as ci
    ch = next(c for c in p.characters if c.name == case["name"])
    turn = ci.ask(llm, p, ch, None, case["point"], [], case["question"])
    ans = turn["answer"]
    r = fit_row(ans, case["name"], cast)
    r.update(answer=ans, against=len(turn.get("against") or []),
             later=case["point"] == "c3" and _later(ans, case["question"]))
    return r


def cases_tests() -> List[Dict[str, Any]]:
    from tests.voices import cast as C
    return [{"id": f"{p.said[:4]}{k}", "name": p.name, "situation": s,
             "chapter": 2 if k % 2 == 0 else None}
            for p in C.CAST for k, s in enumerate(SITUATIONS)]


def run_tests(llm, case, p, cast) -> Dict[str, Any]:
    from src.ai import character_tests as ct
    ch = next(c for c in p.characters if c.name == case["name"])
    chapter = p.manuscript.chapters[case["chapter"]] if case["chapter"] is not None else None
    res = ct.model_test(llm, p, ch, chapter=chapter, situation=case["situation"])
    lines = res["items"][0]["lines"]
    text = " ".join(lines)
    r = fit_row(text, case["name"], cast)
    r.update(answer=text)
    return r


def _speakers_fits(text: str, names: List[str], cast) -> List[Dict[str, Any]]:
    from src.ai.dialogue_craft import lines_by_speaker
    from tests.voices import cast as C
    said = lines_by_speaker(text, tuple(p.name for p in C.CAST))
    out = []
    for n in names:
        mine = said.get(n, [])
        if mine:
            r = fit_row(" ".join(mine), n, cast)
            r["name"] = n
            out.append(r)
    return out


def cases_speech() -> List[Dict[str, Any]]:
    return [{"id": f"beat{k}", "people": [a, b], "beat": beat} for k, (a, b, beat) in
            enumerate(BEATS)]


def run_speech(llm, case, p, cast) -> Dict[str, Any]:
    from src.ai import draft_voice as dv
    ch = p.manuscript.chapters[5]
    brief = dv.voice_brief(p, ch, "mid", 6000, people=case["people"], beat_text=case["beat"])
    prompt = (f"{brief}\n\nTHE BEAT: {case['beat']}\n\nWrite this beat in about 250 words, as "
              "a scene with the two of them talking; give each spoken line its speaker "
              "(“…,” Name said).")
    reply = llm.generate_text(prompt, DRAFT_SYSTEM, max_tokens=900, temperature=0.7) or ""
    fits = _speakers_fits(reply, case["people"], cast)
    return {"speakers": fits, "answer": reply}


def cases_critique() -> List[Dict[str, Any]]:
    return [{"id": f"crit{n}", "chapter": n} for n in (1, 2, 4)]


def run_critique(llm, case, p, cast) -> Dict[str, Any]:
    from src.ai import passage_critique as pc
    ch = p.manuscript.chapters[case["chapter"]]
    text = ch.content
    start = text.index("“")
    end = text.index("\n\n", text.index("\n\n", text.index("\n\n", start) + 2) + 2)
    ctx = pc.build_context(p, ch, text, start, end)
    res = pc.critique_passage(llm, ctx)
    joined = "\n\n".join(s.text for s in res.suggestions)
    names = [n for n in (ctx.profiles or {})]
    return {"speakers": _speakers_fits(joined, names, cast), "answer": joined[:4000],
            "suggestions": len(res.suggestions)}


def cases_writer() -> List[Dict[str, Any]]:
    from tests.voices import cast as C
    return [{"id": f"w{i}{k}", "writer": i, "beat": b}
            for i in range(len(C.WRITERS)) for k, b in enumerate(WRITER_BEATS)]


_WRITER_PROJECTS: Dict[int, Any] = {}


def writer_project(i: int):
    if i not in _WRITER_PROJECTS:
        from src.models.project import Chapter, Manuscript, WriterProject
        from tests.voices import cast as C
        w = C.WRITERS[i]
        p = WriterProject(name=f"Writer {i}", manuscript=Manuscript(title=f"Writer {i}"))
        p.project_path = str(Path(tempfile.mkdtemp()) / f"w{i}.writerproj")
        p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=f"Part {n}", content=t)
                                 for n, t in enumerate(w.chapters, 1)]
        p._normalize_manuscript_roots()
        _WRITER_PROJECTS[i] = p
    return _WRITER_PROJECTS[i]


def run_writer(llm, case, _p, _cast) -> Dict[str, Any]:
    from src.ai import draft_voice as dv
    from src.ai import voice_fit as vf
    from tests.voices import cast as C
    p = writer_project(case["writer"])
    brief = dv.voice_brief(p, None, "mid", 6000, beat_text=case["beat"])
    prompt = f"{brief}\n\nTHE BEAT: {case['beat']}\n\nWrite this beat in about 450 words."
    reply = llm.generate_text(prompt, DRAFT_SYSTEM, max_tokens=1400, temperature=0.7) or ""
    f = vf.written(reply, C.WRITERS[case["writer"]].text)
    return {"distance": round(f.distance, 3) if f.sure else None, "sure": f.sure,
            "yours": f.nearest, "words": f.words, "answer": reply,
            "band": round(vf.in_band(f, dv.YOURS_BELOW), 3)}


PARTS: Dict[str, Tuple[List[str], Callable, Callable]] = {
    "interview": (["voice_upto", "voice_block"], cases_interview, run_interview),
    "tests": (["voice_tests"], cases_tests, run_tests),
    "speech": (["voice_speech"], cases_speech, run_speech),
    "critique": (["voice_critique"], cases_critique, run_critique),
    "writer": (["voice_order"], cases_writer, run_writer),
}


def figures(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """One arm of one round."""
    if rows and "distance" in rows[0] and "speakers" not in rows[0] and "band" in rows[0]:
        ds = [r["distance"] for r in rows if r.get("distance") is not None]
        return {"n": len(rows), "measured": len(ds),
                "distance": round(statistics.mean(ds), 3) if ds else None,
                "yours": sum(1 for r in rows if r.get("yours")),
                "band": round(statistics.mean(r["band"] for r in rows), 3)}
    flat: List[Dict[str, Any]] = []
    for r in rows:
        flat.extend(r["speakers"] if "speakers" in r else [r])
    sure = [r for r in flat if r.get("sure") and r.get("distance") is not None]
    measured = [r for r in flat if r.get("distance") is not None]
    out = {"n": len(flat), "sure": len(sure),
           "nearest": round(sum(r["nearest"] for r in sure) / len(sure), 3) if sure else None,
           "nearest_all": round(sum(r["nearest"] for r in measured) / len(measured), 3)
           if measured else None,
           "margin": round(statistics.mean(r["margin"] for r in measured), 3) if measured else None,
           "copied": round(statistics.mean(r["copied"] for r in flat), 4) if flat else None,
           "words": round(statistics.mean(r["words"] for r in flat), 1) if flat else None}
    if rows and "against" in rows[0]:
        out["against"] = sum(r["against"] for r in rows)
        out["later"] = sum(1 for r in rows if r.get("later"))
    return out


ARGS: Any = None


def run_part(name: str, llm) -> Dict[str, Any]:
    from src.ai import prompt_mends as pm
    from tests.voices import cast as C
    switches, cases_fn, fn = PARTS[name]
    if ARGS.switches:                       # compare only these (the rest as stored)
        switches = [x for x in ARGS.switches.split(",") if x]
    cases = cases_fn()
    if ARGS.cases:
        step = max(1, len(cases) // ARGS.cases)
        cases = cases[::step][:ARGS.cases]
    p = C.project(tempfile.mkdtemp())
    cast = score_cast()
    rows: List[Dict[str, Any]] = []
    stored = set(pm.OFF)
    arms = [(a == "after") for a in ARGS.arms.split(",")]
    print(f"[{name}] switches {switches}; {len(cases)} requests × {len(arms)} × {ARGS.repeats}",
          flush=True)
    for rep in range(ARGS.repeats):
        for case in cases:
            for on in arms:
                pm.OFF = stored - set(switches) if on else stored | set(switches)
                t = time.time()
                try:
                    r = fn(llm, case, p, cast)
                except Exception as e:                       # counted, never hidden
                    r = {"error": f"{type(e).__name__}: {e}", "nearest": False, "margin": 0.0,
                         "copied": 0.0, "words": 0, "sure": False, "distance": None,
                         "against": 0, "later": False, "band": 0.0}
                    if name in ("speech", "critique"):
                        r = {"error": r["error"], "speakers": []}
                pm.OFF = set(stored)
                r.update(id=case["id"], after=on, repeat=rep, seconds=round(time.time() - t, 1))
                rows.append(r)
                brief = {k: r.get(k) for k in ("nearest", "margin", "copied", "distance")
                         if k in r}
                print(f"  {rep} {case['id']:8} {'after ' if on else 'before'} {brief} "
                      f"{r.get('error', '')} {r['seconds']}s", flush=True)
    rounds = {}
    for on in arms:
        rounds["after" if on else "before"] = [
            figures([r for r in rows if r["repeat"] == k and r["after"] == on])
            for k in range(ARGS.repeats)]
    return {"part": name, "switches": switches, "rounds": rounds, "rows": rows}


def main(argv: List[str]) -> int:
    global ARGS
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--box", default="critic", help="a role on the writer's box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--thinking", choices=("on", "off", "auto"), default="auto")
    ap.add_argument("--size", default="standard", help="the Prompt size the box is read as")
    ap.add_argument("--parts", default="interview")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--arms", default="before,after", help="before, after, or both")
    ap.add_argument("--cases", type=int, default=0, help="at most this many cases (0: all)")
    ap.add_argument("--switches", default="", help="compare only these switches")
    ap.add_argument("--label", default="x13b-box")
    ARGS = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if ARGS.key_stdin else ""
    _scratch_home()
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(HERE))
    from src.utils import spelling_varieties as sv
    sv._state.update(british=True, period=False, loaded=True)
    if ARGS.fake:
        llm = Fake()
    else:
        import measure_server_prompts as msp
        llm = msp.box_model(ARGS.box, key, ARGS.thinking, ARGS.size)
    RUNS.mkdir(parents=True, exist_ok=True)
    for name in [x for x in ARGS.parts.split(",") if x]:
        res = run_part(name, llm)
        res.update(model="fake" if ARGS.fake else ARGS.box, when=time.strftime("%Y-%m-%d %H:%M"))
        if ARGS.fake:
            print(json.dumps(res["rounds"], indent=1))
            continue
        out = RUNS / f"{time.strftime('%Y-%m-%d')}-{ARGS.label}-{name}.json"
        i = 2
        while out.exists():
            out = RUNS / f"{time.strftime('%Y-%m-%d')}-{ARGS.label}-{name}-{i}.json"
            i += 1
        out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(res["rounds"]), flush=True)
        print(f"written {out.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
