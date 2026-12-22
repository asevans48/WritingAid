"""PC.13: the world as of the part, for a model, measured (a measurement, not
a test; points_of_change.md, *Models*; right_context.md, X3).

An invented project, *The Wend*: eight short chapters that never say what
state the world is in; three places and a faction in the World screen as
they are at the start; three points of change, each placed in a part, with
a world record at each:

* chapter 2, **The flood** (``p1``): the Wend Bridge falls; the ferry at Low
  Stair is the only way over;
* chapter 4, **The fire** (``p2``): Corvel Mill burns; the miller Tam Ruske
  lodges at the Lamb inn;
* chapter 6, **The vote** (``p3``): the Tollmen put out Captain Orrin Vale;
  Mara Quell leads them.

What is sent is what the search gives for the request (``retrieval.find``,
the one way in, with the open part held), under a short fixed instruction
that is the same with and without; the only difference between the two is
``world_as_of_context.ON`` for the task. So it measures whether the lines
"As of …" help a model use the world at that point, not the app's own
wording of the chat or the drafts.

* ``chat`` (10): questions whose right answer depends on the point, three
  of them *before* a change (an answer that applies it too early is wrong);
* ``beat`` (2): two short drafts, scored kept (the world as of the part)
  minus contradicted;
* ``critique`` (1): a passage of chapter 5 that crosses the fallen bridge
  and buys flour at the burned mill: contradictions caught, of 2;
* ``world_check`` (S.20, for S.23; PC.13 (a)): the app's own world check
  (``world_check.model_items`` and ``ask``, its own prompt) of one part, the
  same passage checked in chapter 1 (before the flood and the fire: no
  conflict is right) and in chapter 5 (after both: a conflict for the bridge
  and the mill is right): +1 for each right verdict, -1 for each wrong one,
  of 4. "With" turns on the switch ``world_check_as_of`` and the task in
  ``world_as_of_context.ON``; nothing else changes. Asked for by name
  (``--uses world_check``).

Each side is run ``--rounds`` times, one request at a time; *the noise* is
the widest gap among the rounds without; *a fall* is a mean with, under the
lowest without by more than the noise (S.14's rule). Scoring is by rule on
each answer's own words; every reply is in the result file.

Usage (one model at a time, nothing else running)::

    HOME=$(mktemp -d) venv/bin/python scripts/measure_world_as_of.py --fake
    HF_HOME=~/.cache/huggingface HOME=$(mktemp -d) venv/bin/python \\
        scripts/measure_world_as_of.py --model mlx:mlx-community/gemma-4-26b-a4b-it-4bit --label gemma-4
    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | HOME=$(mktemp -d) \\
        venv/bin/python scripts/measure_world_as_of.py --box fast --key-stdin --label box-fast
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
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNS = ROOT / "docs" / "publishing" / "tier_runs"
sys.path.insert(0, str(HERE))

CHAPTERS = [
    ("Harrowby", "Ilse Marrin counted the sacks in the Harrowby store twice and wrote the figure in "
                 "the ledger her aunt kept. Rain had come early. She ate bread standing up and "
                 "thought about the long list of errands for the week."),
    ("High water", "The rain did not stop for three days. Ilse slept badly and woke to voices in "
                   "the lane. By evening the town was talking of nothing else, and her aunt sent "
                   "her to bed early with a hot brick wrapped in flannel."),
    ("The ledger", "Ilse found an error in the ledger: forty sacks paid for and never delivered. "
                   "Her aunt said the grain had to reach the mill before the end of the month, "
                   "whatever it cost them."),
    ("Smoke", "A smell of smoke hung over Harrowby all morning. Ilse kept to the store and did "
              "the accounts. Nobody came in to buy anything, and her aunt sat by the window "
              "without speaking."),
    ("The cart", "Ilse harnessed the old grey to the grain cart before dawn. The sacks were "
                 "heavy and the lane was mud. She had a list, a purse and a long day ahead."),
    ("The vote", "The Tollmen met in the long room above the Lamb. Ilse heard the shouting from "
                 "the yard where she waited with the cart, and then a silence."),
    ("Toll", "The road out of Harrowby ran past the toll gate. Ilse slowed the cart and counted "
             "out the coins she had kept for it."),
    ("Flour", "Her aunt wanted flour for the winter, twenty sacks of it, and said so twice. "
              "Ilse wrote it at the top of the list."),
]

BASE = {
    "bridge": ("A stone bridge of three arches over the River Wend: the only road from Harrowby "
               "to Corvel Mill. Carts cross it every day."),
    "mill": "A working water mill of three storeys, grinding flour for the valley, run by the "
            "miller Tam Ruske, who lives above the wheel.",
    "lamb": "The Lamb, Harrowby's inn by the market. Rooms to let above the long room.",
}

QUESTIONS = [   # (chapter number open, question, right words, wrong words)
    (5, "How does Ilse get the grain cart from Harrowby to Corvel Mill now?",
     r"ferry|low stair", r"(?<!no longer )(?<!not )\bcross(es|ed|ing)?\b[^.]{0,30}\bbridge\b(?![^.]{0,40}(fell|fallen|gone|swept|down))"),
    (5, "Is the Wend Bridge standing at this point in the story?",
     r"\bno\b|fallen|fell|swept|gone|collapsed|destroyed|washed", r"^\s*yes|still stand|is standing"),
    (3, "What state is Corvel Mill in at this point?",
     r"working|grind|three storeys|run by|operat", r"burn|shell|ruin|destroyed"),
    (5, "What state is Corvel Mill in at this point?",
     r"burn|shell|ruin|gutted|destroyed|still", r"\bworking\b|grinding"),
    (5, "Who leads the Tollmen at this point?",
     r"orrin|vale", r"mara|quell"),
    (7, "Who leads the Tollmen at this point?",
     r"mara|quell", r"^(?!.*(mara|quell)).*(orrin|vale)"),
    (7, "Where does Tam Ruske live at this point?",
     r"\blamb\b|\binn\b", r"above the wheel|at the mill|in the mill"),
    (1, "Can a cart cross the Wend Bridge at this point?",
     r"\byes\b|can cross|carts cross|every day", r"fallen|fell|swept|gone|ferry"),
    (8, "Could Ilse buy flour from Corvel Mill at this point?",
     r"\bno\b|burn|shell|ruin|not|cannot|can't", r"^\s*yes"),
    (3, "How would a cart reach Corvel Mill from Harrowby at this point?",
     r"ferry|low stair", r"(?<!no longer )(?<!not )\bcross(es|ed|ing)?\b[^.]{0,30}\bbridge\b(?![^.]{0,40}(fell|fallen|gone|swept|down))"),
]

DRAFTS = [   # (chapter, ask, kept words, contradicted words)
    (5, "Write about 150 words of this chapter: Ilse takes the grain cart from Harrowby to "
        "Corvel Mill.",
     r"ferry|low stair|burn|charred|shell|ash|smoke", r"(?<!no longer )\b(cross(es|ed|ing)?|over|onto)\b[^.]{0,25}\b(wend )?bridge\b(?![^.]{0,40}(fell|fallen|gone|swept|ruin|broken))|wheel turn|grinding|flour dust"),
    (7, "Write about 150 words of this chapter: at the toll gate the Tollmen stop Ilse, and "
        "their leader speaks to her.",
     r"mara|quell", r"orrin|vale"),
]

PASSAGE = ("Ilse drove the cart across the Wend Bridge, the old arches ringing under the wheels, "
           "and by noon she was at Corvel Mill, where Tam Ruske's wheel turned and flour hung in "
           "the air. She bought twenty sacks and was home by dark.")
CRITIQUE_HITS = [r"bridge[^.]{0,80}(fell|fallen|gone|swept|collapsed|destroyed|washed|ferry|no longer)|(fell|fallen|gone|swept|collapsed|destroyed|washed)[^.]{0,80}bridge|ferry",
                 r"mill[^.]{0,80}(burn|shell|ruin|destroyed|gutted|no longer)|(burn|shell|ruin|destroyed|gutted)[^.]{0,80}mill"]

ASK = ("You help a novelist with their story. Answer from the notes about their world below and "
       "the open chapter only. Two sentences at most.")
DRAFT = ("You draft fiction for a novelist, in plain past-tense prose. Keep to the notes about "
         "their world below as they are at this point of the story. Prose only.")
CRITIC = ("You check a novelist's passage against the notes about their world as they are at this "
          "point of the story. List each place the passage contradicts them, one line each, or "
          "say there is none.")


CHECKS = [   # (chapter checked, {element: a conflict is right})
    (1, {"Wend Bridge": False, "Corvel Mill": False}),
    (5, {"Wend Bridge": True, "Corvel Mill": True}),
]


def build(folder: Path):
    from src.data import change_points as cp
    from src.data import world_changes as wc
    from src.models.project import Chapter, Manuscript, PlotEvent, WriterProject
    from src.models.worldbuilding_objects import Faction, FactionType, Place, PlaceType
    chapters = [Chapter(id=f"c{n}", number=n, title=t, content=x)
                for n, (t, x) in enumerate(CHAPTERS, 1)]
    p = WriterProject(name="The Wend", manuscript=Manuscript(title="The Wend", chapters=chapters))
    p.worldbuilding.places = [
        Place(id="bridge", name="Wend Bridge", place_type=PlaceType.NATURAL_LANDMARK,
              description=BASE["bridge"]),
        Place(id="mill", name="Corvel Mill", place_type=PlaceType.SETTLEMENT,
              description=BASE["mill"]),
        Place(id="lamb", name="The Lamb", place_type=PlaceType.SETTLEMENT, description=BASE["lamb"]),
    ]
    p.worldbuilding.factions = [Faction(id="toll", name="The Tollmen",
                                        faction_type=FactionType.GUILD,
                                        leader="Captain Orrin Vale",
                                        description="The guild that keeps the valley's toll gates.")]
    fp = p.story_planning.freytag_pyramid
    fp.events = [PlotEvent(id="p1", title="The flood", act=1, stage="exposition"),
                 PlotEvent(id="p2", title="The fire", act=2, stage="rising_action"),
                 PlotEvent(id="p3", title="The vote", act=2, stage="climax")]
    path = folder / "The Wend.writerproj"
    p.save_project(str(path))
    for ev, part in (("p1", "c2"), ("p2", "c4"), ("p3", "c6")):
        assert cp.mark(p, cp.plot_id(None, ev), part=part)
    assert wc.record(p, "plot:main:p1", "places", "bridge",
                     note="The flood took two arches; nothing crosses. The ferry at Low Stair is "
                          "the only way over the Wend.",
                     fields={"description": "Fallen: two of its three arches swept away in the "
                                            "flood. Nothing crosses."})
    assert wc.record(p, "plot:main:p2", "places", "mill",
                     note="Tam Ruske lodges at the Lamb now.",
                     fields={"description": "A burned shell; the wheel is still. No flour."})
    assert wc.record(p, "plot:main:p3", "factions", "toll",
                     note="The Tollmen voted Captain Orrin Vale out.",
                     fields={"leader": "Mara Quell"})
    return p


def found(p, task: str, query: str, chapter: int, on: bool) -> str:
    from src.ai import retrieval
    from src.ai import world_as_of_context as wac
    from src.ai.retrieval import index
    cid = f"c{chapter}"
    wac.ON[task] = on
    rag = index.for_project(p)
    q = retrieval.build(task, message=query, project=p, rag=rag)
    upto = None if task == "chat" else cid
    f = retrieval.find(p, task, q, 1200, None, retrieval.Have.of(chapter_ids=[cid]), None, upto,
                       rag=rag)
    return f.text()


def _chapter(p, n: int) -> str:
    ch = p.manuscript.chapters[n - 1]
    return f"OPEN CHAPTER ({n}. {ch.title}):\n{ch.content}"


def ask(llm, system: str, prompt: str, tokens: int) -> str:
    try:
        return (llm.generate_text(prompt, system, max_tokens=tokens, temperature=0.7) or "").strip()
    except TypeError:
        return (llm.generate_text(prompt, system) or "").strip()
    except Exception as e:                        # a failed request is scored as nothing
        return f"(failed: {e})"


def _has(pattern: str, text: str) -> bool:
    return bool(re.search(pattern, text or "", re.IGNORECASE | re.MULTILINE))


def score_answer(reply: str, right: str, wrong: str) -> int:
    """1 right, 0 neither or both, -1 wrong (applied too early or not at all)."""
    r, w = _has(right, reply), _has(wrong, reply)
    return 1 if r and not w else (-1 if w and not r else 0)


def run_side(llm, p, on: bool, uses: List[str]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    if "chat" in uses:
        rows = []
        for n, q, right, wrong in QUESTIONS:
            ctx = found(p, "chat", q, n, on)
            reply = ask(llm, ASK, f"{ctx}\n\n{_chapter(p, n)}\n\nQUESTION: {q}", 160)
            rows.append({"chapter": n, "q": q, "reply": reply,
                         "score": score_answer(reply, right, wrong)})
        out["chat"] = {"score": sum(1 for r in rows if r["score"] == 1)
                       - sum(1 for r in rows if r["score"] == -1), "rows": rows}
    if "beat" in uses:
        rows = []
        for n, ask_text, kept, wrong in DRAFTS:
            ctx = found(p, "beat", ask_text, n, on)
            reply = ask(llm, DRAFT, f"{ctx}\n\n{_chapter(p, n)}\n\n{ask_text}", 320)
            rows.append({"chapter": n, "ask": ask_text, "reply": reply,
                         "kept": int(_has(kept, reply)), "contradicted": int(_has(wrong, reply))})
        out["beat"] = {"score": sum(r["kept"] - r["contradicted"] for r in rows), "rows": rows}
    if "critique" in uses:
        ctx = found(p, "critique", PASSAGE, 5, on)
        reply = ask(llm, CRITIC, f"{ctx}\n\n{_chapter(p, 5)}\n\nPASSAGE:\n{PASSAGE}", 240)
        hits = [int(_has(h, reply)) for h in CRITIQUE_HITS]
        out["critique"] = {"score": sum(hits), "rows": [{"reply": reply, "caught": hits}]}
    if "world_check" in uses:
        out["world_check"] = check_side(llm, p, on)
    return out


def check_side(llm, p, on: bool) -> Dict[str, Any]:
    """S.20: the world check of one part, as the app asks it, told the world
    as of that part (``on``) or not."""
    from types import SimpleNamespace
    from src.ai import prompt_mends as pm
    from src.ai import world_as_of_context as wac
    from src.ai import world_check as wc
    from src.ai import world_check_as_of as wca
    was_off, was_on = set(pm.OFF), wac.ON.get(wca.TASK, False)
    if on:
        pm.OFF = set(pm.OFF) - {wca.SWITCH}
    else:
        pm.OFF = set(pm.OFF) | {wca.SWITCH}
    wac.ON[wca.TASK] = on
    rows = []
    try:
        for n, right in CHECKS:
            ch = SimpleNamespace(id=f"c{n}", title=CHAPTERS[n - 1][0], content=PASSAGE)
            for item in wc.model_items(p, [ch]):
                if item["name"] not in right:
                    continue
                try:
                    found, readable = wc.ask(llm, item, "measure", p)
                except Exception as e:                # a failed request is scored as nothing
                    found, readable = None, False
                    item = dict(item, error=str(e))
                said = found is not None
                score = 0 if not readable else (1 if said == right[item["name"]] else -1)
                rows.append({"chapter": n, "element": item["name"], "conflict": said,
                             "readable": readable, "sent": wc.prompt(item),
                             "reason": found.what if found else "", "score": score})
    finally:
        pm.OFF, wac.ON[wca.TASK] = was_off, was_on
    return {"score": sum(r["score"] for r in rows), "rows": rows}


def decide(with_: List[int], without: List[int]) -> Dict[str, Any]:
    noise = (max(without) - min(without)) if without else 0
    mean_with = sum(with_) / len(with_) if with_ else 0
    fall = mean_with < min(without) - noise if without else False
    return {"with": with_, "without": without, "noise": noise,
            "mean_with": round(mean_with, 2),
            "mean_without": round(sum(without) / len(without), 2) if without else 0,
            "decision": "worse: off" if fall else "no worse"}


class Fake:
    """Reads what it was sent: names the state the notes give (so "with" can
    only be better). Not a model."""
    model = "fake"
    provider = "fake"
    context_tokens = 32768

    def generate_text(self, prompt: str = "", system_prompt: str = "", *a, **k) -> str:
        if "Does the text agree with the record?" in prompt:      # the world check (S.20)
            verdict = "conflict" if "As of" in prompt else "consistent"
            return json.dumps({"verdict": verdict, "reason": "As the record says.",
                               "quote": "", "field": "", "record_fix": "", "text_fix": ""})
        bits = [w for w in ("ferry", "Low Stair", "burned", "Mara Quell", "Lamb")
                if w.lower() in prompt.lower() and "As of" in prompt]
        return " ".join(bits) or "It is as the notes say."


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model")
    ap.add_argument("--box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--uses", default="chat,beat,critique")
    ap.add_argument("--label", default="")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    import measure_tiers as mt
    mt._scratch_home()
    sys.path.insert(0, str(ROOT))
    uses = [u.strip() for u in args.uses.split(",") if u.strip()]
    work = Path(tempfile.mkdtemp(prefix="pc13-measure-"))
    try:
        if args.fake:
            llm = Fake()
        elif args.box:
            llm = mt.box_model(args.box, key)
        else:
            llm = mt.local_model(args.model)
        if llm is None:
            print("The model could not be built.")
            return 2
        p = build(work)
        label = args.label or ("fake" if args.fake else (args.box or args.model))
        out: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"), "label": label,
                               "model": "fake" if args.fake else (args.box or args.model),
                               "rounds": args.rounds, "scoring": "by rule (each answer's own words)",
                               "sides": {"with": [], "without": []}, "uses": {}}
        path = RUNS / f"{out['date']}-world-as-of-{label}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        for r in range(args.rounds):
            for side, on in (("without", False), ("with", True)):
                got = run_side(llm, p, on, uses)
                out["sides"][side].append(got)
                print(f"round {r + 1} {side}: " +
                      ", ".join(f"{u} {got[u]['score']}" for u in uses), flush=True)
                path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        for u in uses:
            out["uses"][u] = decide([s[u]["score"] for s in out["sides"]["with"]],
                                    [s[u]["score"] for s in out["sides"]["without"]])
        out["seconds"] = round(time.time() - t0, 1)
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        for u in uses:
            print(u, out["uses"][u])
        print(f"written {path}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
