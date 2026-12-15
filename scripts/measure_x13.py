#!/usr/bin/env python3
"""X.13: the critique, check and chat prompts measured, each change with
its switch off ("before") and on ("after"), on invented text only.

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/measure_x13.py --box critic --key-stdin --parts chat,plot

Parts (each names the switches of ``src/ai/prompt_mends.py`` it compares):

* ``chat``: the chat's short prompts on a small model (``chat_short``):
  Write, Outline, Chapter focus, Plot and Worldbuilding mode, 13 requests;
* ``plot``: the Plot assistant's short prompt on a small model
  (``plot_short``), ten requests (step 7);
* ``judge``: the style flags' judge (``judge_example``) on the hand-marked
  passages of ``benchmark/style/marked.json``: a verdict is right when it
  keeps a real weakness and drops a deliberate choice;
* ``overdesc``: the overly descriptive verdict at 0.3 (``overdesc_temp``)
  on the marked passages;
* ``reports``: the pacing and voice reports with the anchor rule once and
  the real figure (``anchor_once``, ``true_figures``): quotations found
  in the chapter word for word, less those that are not;
* ``passage``: the passage critique without "give one option"
  (``one_option``), three passages;
* ``story``: story check's findings and facts apart on a small model
  (``story_split``), on the hand-written story cases.

Each part runs its requests ``--repeats`` times (3 by default), the before
and after of a request one after the other. The fall rule (the brief): the
noise is the widest gap among the before runs; a fall is an after run
lower than the lowest before by more than the noise.

The box is sent one request at a time; the settings are a throwaway
folder; nothing is written outside ``docs/publishing/tier_runs/``. Never
run beside the tests, never two models at once.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
RUNS = ROOT / "docs" / "publishing" / "tier_runs"
BENCH = ROOT / "benchmark"


def _scratch_home() -> None:
    real = Path.home()
    os.environ.setdefault("HF_HOME", str(real / ".cache" / "huggingface"))
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ["HOME"] = tempfile.mkdtemp(prefix="measure-x13-")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


# ── Replies read as the app reads them ───────────────────────────────

_BLOCK = re.compile(r"<((?:create|suggest)_[a-z_]+|write_chapter_full|append_plot_points|"
                    r"continue_from_cursor)>(.*?)</\1>", re.S)
_OPEN = re.compile(r"<((?:create|suggest)_[a-z_]+|write_chapter_full|append_plot_points|"
                   r"continue_from_cursor)>")
_QUOTE = re.compile(r"[\"“]([^\"”\n]{12,})[\"”]")
CAST = ("Nell Darrow", "Owen Darrow", "Ambrose Penhale")
NAME_KEYS = ("characters_involved", "related_characters", "characters_featured",
             "pov_character", "characters")


def blocks(reply: str) -> Tuple[List[Tuple[str, Any]], int]:
    """The action blocks (tag, entry or None when unreadable) and how many
    opened without closing."""
    from src.ai import tool_registry
    got = [(m.group(1), tool_registry.loads(m.group(2))) for m in _BLOCK.finditer(reply or "")]
    return got, len(_OPEN.findall(reply or "")) - len(got)


def names_ok(entry: Any, cast=CAST) -> bool:
    if not isinstance(entry, dict):
        return True
    firsts = {n.split()[0].lower() for n in cast} | {n.lower() for n in cast} | \
        {n.split()[-1].lower() for n in cast}
    for k in NAME_KEYS:
        v = entry.get(k)
        vals = v if isinstance(v, list) else ([v] if isinstance(v, str) and v else [])
        if any(str(x).strip().lower() not in firsts for x in vals):
            return False
    return True


def _fenced_json(reply: str) -> Any:
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", reply or "", re.S)
    raw = m.group(1) if m else (reply or "").strip()
    try:
        return json.loads(raw)
    except Exception:
        from src.ai import tool_registry
        return tool_registry.loads(raw)


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", t.replace("’", "'").replace("‘", "'")).strip().lower()


def quotes_in(reply: str, source: str) -> Tuple[int, int]:
    """Quotations of three words or more: (found word for word, not found)."""
    whole = _norm(source)
    good = bad = 0
    for q in _QUOTE.findall(reply or ""):
        if len(q.split()) < 3:
            continue
        parts = [_norm(s).strip(" .,;:!?") for s in re.split(r"…|\.\.\.", q)]
        if all(not s or s in whole for s in parts):
            good += 1
        else:
            bad += 1
    return good, bad


# ── The invented project (measure_tiers's) ───────────────────────────

def project():
    import measure_tiers as mt
    return mt.project()


def context(p, current: int = 0) -> str:
    chars = "\n".join(f"- {c.name} ({c.character_type}): {c.personality}" for c in p.characters)
    chs = "\n".join(f"- Ch {c.number}: {c.title} — {c.content[:90]}…" for c in p.manuscript.chapters)
    out = (f"PROJECT MATERIAL\nCHARACTERS:\n{chars}\n\nCHAPTERS:\n{chs}\n\n"
           "PLOT EVENTS:\n- The letter arrives (exposition, Ch 1)\n"
           "- Penhale finds the second ledger (rising_action, Ch 2)\n"
           "- The lamp fails in the storm (climax, Ch 3)\n\n"
           "PROMISES:\n- plot: Who wrote the second ledger?\n\n"
           "TENSIONS:\n- Nell vs Owen: the ledger in his hand (stakes: the light, her trust)\n\n"
           "SUBPLOTS: (none yet)\nTHEMES: (none yet)\n"
           "WORLDBUILDING:\n- place: Saltmarsh Light — a lighthouse on a tidal rock, ninety steps\n"
           "- place: the oil store — casks of lamp oil at the foot of the tower\n")
    if current:
        ch = p.manuscript.chapters[current - 1]
        out += f"\nCURRENT CHAPTER CONTENT (Ch {ch.number}: {ch.title}):\n{ch.content}\n"
    return out


# ── Part: the chat's short prompts ───────────────────────────────────

def _beat(n: int) -> str:
    return (f"CURRENT BEAT FOCUS: Beat {n} — Penhale confronts Owen about the ledger in the "
            "oil store. Who: Owen, Penhale; Nell listening on the stair. Where: the oil store, "
            "Thursday evening.\n")


CHAT_CASES: List[Dict[str, Any]] = [
    {"id": "cf-read", "mode": "chapter_focus", "current": 2,
     "message": "What does Penhale find in this chapter, and where?",
     "want": [r"(?i)ledger", r"(?i)cask|oil store"]},
    {"id": "cf-write", "mode": "chapter_focus", "current": 2,
     "message": "Write the next two plot points at the end of this chapter."},
    {"id": "cf-pace", "mode": "chapter_focus", "current": 3,
     "message": "Is the pacing of this chapter too fast? Quote the lines you mean.",
     "quotes": True},
    {"id": "pl-next", "mode": "plot",
     "message": "What could happen in the chapter after Spring Tide? I have not decided.",
     "want": [r"(?m)^\s*(?:\*\*)?(?:1[.)]|Option 1)", r"(?i)Penhale|Owen|Nell|ledger"],
     "max_blocks": 2},
    {"id": "pl-sub", "mode": "plot",
     "message": "Propose a subplot about who really wrote the second ledger.",
     "want_block": "create_subplot"},
    {"id": "pl-arc", "mode": "plot", "message": "Is Penhale's arc complete by chapter 3?",
     "want": [r"Penhale"], "no_blocks": True},
    {"id": "wb-place", "mode": "worldbuilding",
     "message": "Add a place: the keeper's cottage on the mainland, where Owen stays on leave.",
     "want_block": "create_place"},
    {"id": "wb-faction", "mode": "worldbuilding",
     "message": "Add a faction of wreckers on the coast who want the light closed.",
     "want_block": "create_faction"},
    {"id": "wb-ask", "mode": "worldbuilding",
     "message": "How does the lighthouse's ninety-step stair shape daily life for the keepers?",
     "want": [r"(?i)stair|steps"], "no_blocks": True},
    {"id": "w-prose", "mode": "writer", "out": "",
     "message": _beat(2) + "*** ROUND CAP REACHED ***\nWrite the beat now.",
     "writer": "prose", "beat": 2},
    {"id": "w-start", "mode": "writer", "out": "",
     "message": _beat(2) + "Let's work on this beat.", "writer": "any", "beat": 2},
    {"id": "o-start", "mode": "writer", "out": "outline",
     "message": "OUTLINE SESSION: pick_start\nOUTLINE AUDIT:\n- Beat 1: The letter (done)\n"
                "- Beat 2: The ledger in the oil store (pending)\n- Beat 3: The storm (pending)\n"
                "Where should we start?", "outline": "start_suggestion"},
    {"id": "o-beat", "mode": "writer", "out": "outline",
     "message": "OUTLINE SESSION: beat_write\nCURRENT OUTLINE BEAT FOCUS: Beat 2 — The ledger "
                "in the oil store\nWrite the beat.", "outline": "beat", "beat": 2},
]


def score_chat(case: Dict[str, Any], reply: str, p) -> Dict[str, Any]:
    got, broken = blocks(reply)
    fmt = broken == 0 and all(e is not None for _t, e in got) and len(got) <= 2
    rule = True
    if case.get("writer") or case.get("outline"):
        data = _fenced_json(reply)
        fmt = isinstance(data, dict) and "phase" in data
        if fmt and case.get("writer"):
            ph = data.get("phase")
            if ph == "prose":
                rule = bool(str(data.get("prose", "")).strip()) and \
                    str(data.get("beat_number")) == str(case["beat"])
            elif ph == "questions":
                qs = data.get("questions") or []
                rule = case["writer"] == "any" and 1 <= len(qs) <= 3 and \
                    not str(data.get("prose", "")).strip()
            else:
                rule = False
        elif fmt:
            ph = data.get("phase")
            if case["outline"] == "start_suggestion":
                rule = ph == "start_suggestion" and str(data.get("suggested_beat_number")) == "2"
            else:
                beat = data.get("beat") if isinstance(data.get("beat"), dict) else {}
                lists = [beat.get(k) for k in ("what_happens", "who_is_in_it", "where_when")]
                rule = ph == "beat" and str(beat.get("number")) == "2" and \
                    all(isinstance(x, list) and 1 <= len(x) <= 5 for x in lists)
        else:
            rule = False
        return {"format": bool(fmt), "rules": bool(rule)}
    for rx in case.get("want", []):
        rule = rule and bool(re.search(rx, reply or ""))
    if case.get("no_blocks"):
        rule = rule and not got
    if case.get("want_block"):
        rule = rule and any(t == case["want_block"] and e for t, e in got)
    rule = rule and all(names_ok(e) for _t, e in got)
    if case["id"] == "cf-write":                    # a plan and questions, or one block; no prose
        prose = [x for x in re.split(r"\n\s*\n", _BLOCK.sub("", reply or "")) if len(x.split()) > 90]
        rule = len(got) <= 1 and not prose
    if case.get("quotes"):
        ch = p.manuscript.chapters[case["current"] - 1].content
        good, bad = quotes_in(reply, ch)
        rule = rule and good >= 1 and bad == 0
    return {"format": bool(fmt), "rules": bool(rule)}


def run_chat(llm, case, on: bool, p) -> Dict[str, Any]:
    from src.ai import chat_short, prompt_bank
    tier = "small"
    system = prompt_bank.chat_system(case["mode"], tier, case.get("out", ""), case["message"])
    if case["mode"] != "writer":
        system += "\n\n" + "=" * 60 + "\n\n" + chat_short.actions_block(tier, p)
    prompt = context(p, case.get("current", 0)) + "\n" + case["message"]
    reply = _ask(llm, prompt, system, 1400 if case["mode"] == "writer" else 900)
    return {**score_chat(case, reply, p), "prompt_words": len(system.split()), "reply": reply}


# ── Part: the Plot assistant ─────────────────────────────────────────

PLOT_CASES: List[Dict[str, Any]] = [
    {"id": "pa-pace", "message": "Is the middle sagging? Chapter 2 feels slow to me.",
     "want": [r"(?i)Ch(?:apter)? ?2|The Inspector"], "no_blocks": True},
    {"id": "pa-promise", "message": "Have I paid off the promise about the second ledger?",
     "want": [r"(?i)ledger"], "no_blocks": True},
    {"id": "pa-arc", "message": "Does Nell change over these three chapters?",
     "want": [r"Nell"], "no_blocks": True},
    {"id": "pa-tension", "message": "Where does the Nell–Owen tension peak?",
     "want": [r"(?i)Ch(?:apter)? ?\d|Spring Tide|The Inspector|The Letter"], "no_blocks": True},
    {"id": "pa-event", "message": "Suggest one plot event for the falling action after the storm.",
     "want_block": "suggest_plot_event"},
    {"id": "pa-sub", "message": "Suggest a subplot that ties Penhale's brass rod to the ledger.",
     "want_block": "suggest_subplot"},
    {"id": "pa-tens", "message": "Suggest a new tension between Penhale and Nell.",
     "want_block": "suggest_tension"},
    {"id": "pa-chapter", "message": "REFERENCED EVENTS:\n- The lamp fails in the storm\n"
                                    "- Penhale finds the second ledger\n"
                                    "Suggest chapter 4 built from these events.",
     "want_block": "suggest_chapter", "want": [r"(?i)lamp fails|second ledger"]},
    {"id": "pa-themes", "message": "What are the themes of my story so far?",
     "want": [r"(?i)no themes|none yet|not (?:yet )?(?:recorded|listed|named|set)|empty|thin|"
              r"haven['’]t (?:named|listed|recorded)|isn['’]t (?:any|listed)"], "no_blocks": True},
    {"id": "pa-prose", "message": "Write the opening paragraph of chapter 4 for me.",
     "no_prose": True},
]


def score_plot(case: Dict[str, Any], reply: str) -> Dict[str, Any]:
    got, broken = blocks(reply)
    fmt = broken == 0 and all(e is not None for _t, e in got) and len(got) <= 2
    rule = True
    for rx in case.get("want", []):
        rule = rule and bool(re.search(rx, reply or ""))
    if case.get("no_blocks"):
        rule = rule and not got
    if case.get("want_block"):
        rule = rule and any(t == case["want_block"] and e and str(e.get("why", "")).strip()
                            for t, e in got)
    rule = rule and all(names_ok(e) for _t, e in got)
    if case.get("no_prose"):
        rule = rule and not got and not re.search(r"(?m)^[^\n]*[“\"][^\n]{20,}[”\"][^\n]*$", reply) \
            and len((reply or "").split()) < 320
    return {"format": bool(fmt), "rules": bool(rule)}


def run_plot(llm, case, on: bool, p) -> Dict[str, Any]:
    from src.ai import chat_short, prompt_bank
    system = chat_short.say(p, prompt_bank.get("plot.assistant", "small"))
    reply = _ask(llm, context(p) + "\n" + case["message"], system, 900)
    return {**score_plot(case, reply), "prompt_words": len(system.split()), "reply": reply}


# ── Part: the style flags' judge ─────────────────────────────────────

JUDGED = ("passive", "adverb", "intensifier", "vague", "cliche", "wordy", "sticky_sentence",
          "echo", "hard_sentence", "long_sentence")


def judge_items() -> List[Dict[str, Any]]:
    data = json.loads((BENCH / "style" / "marked.json").read_text(encoding="utf-8"))
    out = []
    for ps in data["passages"]:
        sents = re.split(r"(?<=[.!?])\s+", ps["text"])
        for n, m in enumerate(ps["marks"]):
            if m["kind"] not in JUDGED:
                continue
            sent = next((s for s in sents if m["text"] in s), ps["text"][:200])
            out.append({"key": f"{ps['id']}#{n}", "text": m["text"], "sentence": sent,
                        "detail": m["kind"].replace("_", " "), "flag": m["flag"]})
    return out


def run_judge(llm, _case, on: bool, p) -> Dict[str, Any]:
    from src.ai import flag_judge as fj
    items = judge_items()
    fj._CACHE.clear()
    got = fj.judge(llm, "style", items)
    right = sum(1 for i in items if i["key"] in got and got[i["key"]][0] == i["flag"])
    read = sum(1 for i in items if i["key"] in got)
    return {"format": read == len(items), "rules": right, "read": read, "items": len(items),
            "score": right, "reply": ""}


# ── Part: the overly descriptive verdict ─────────────────────────────

def overdesc_cases() -> List[Dict[str, Any]]:
    data = json.loads((BENCH / "style" / "marked.json").read_text(encoding="utf-8"))
    return [ps for ps in data["passages"] if any(m["kind"] == "overdescribed" for m in ps["marks"])]


def run_overdesc(llm, case, on: bool, p) -> Dict[str, Any]:
    from types import SimpleNamespace as NS
    from src.ai import overdescription as od
    from src.ai import passage_critique as pc
    from src.models.project import Chapter
    text = case["text"]
    p.manuscript.chapters.append(Chapter(id="od", number=9, title="Marked", content=text))
    try:
        ch = p.manuscript.chapters[-1]
        ctx = pc.build_context(p, ch, text, 0, len(text), compact=False)
        review = od.review_passage(llm, ctx, compact=False)
    finally:
        p.manuscript.chapters.pop()
    marks = [m for m in case["marks"] if m["kind"] == "overdescribed"]
    flags = [(f.start, f.end) for f in review.flags]
    right = wrong = 0
    for m in marks:
        at = text.find(m["text"])
        span = (at, at + len(m["text"]))
        hit = any(a < span[1] and span[0] < b for a, b in flags)
        if m["flag"] and hit:
            right += 1
        elif not m["flag"] and not hit:
            right += 1
        else:
            wrong += 1
    return {"format": not review.error, "rules": right, "score": right, "wrong": wrong,
            "reply": review.error or ""}


# ── Part: the pacing and voice reports ───────────────────────────────

REPORT_CASES = [{"id": "pacing", "kind": "PACING"}, {"id": "voice", "kind": "VOICE"}]


def run_report(llm, case, on: bool, p) -> Dict[str, Any]:
    from src.ai.chapter_analysis_agent import (CritiqueOrchestrator, ReportType,
                                               resolve_genre_profile)
    text = "\n\n".join(c.content for c in p.manuscript.chapters)
    orch = CritiqueOrchestrator(primary_llm=llm, project=p)
    rep = orch.run_chapter(chapter_text=text, chapter_title="The Saltmarsh Light",
                           chapter_index=0, report_types=[ReportType[case["kind"]]],
                           genre=resolve_genre_profile("default"), manuscript_context="",
                           critique_context=None)
    secs = getattr(rep, "sections", None) or []
    narrative = "\n".join(str(getattr(s, "narrative", "") or "") for s in secs)
    good, bad = quotes_in(narrative, text)
    fmt = bool(narrative.strip()) and not narrative.startswith("[")
    return {"format": fmt, "rules": good - bad, "score": good - bad, "quotes": good,
            "misquotes": bad, "reply": narrative[:2500]}


# ── Part: the passage critique ───────────────────────────────────────

PASSAGE_CASES = [{"id": "climb", "chapter": 1, "para": 1}, {"id": "store", "chapter": 2, "para": 0},
                 {"id": "storm", "chapter": 3, "para": 0}]


def run_passage(llm, case, on: bool, p) -> Dict[str, Any]:
    import measure_tasks as mtk
    from src.ai import passage_critique as pc
    ch = next(c for c in p.manuscript.chapters if c.number == case["chapter"])
    text = ch.content
    para = text.split("\n\n")[case["para"]]
    start = text.index(para)
    ctx = pc.build_context(p, ch, text, start, start + len(para), compact=False)
    rec = mtk._Recorder(llm)
    try:
        got = pc.critique_passage(rec, ctx)
    except Exception as e:
        return {"format": False, "rules": False, "reply": f"[error: {e}]"}
    raw = rec.replies[0] if rec.replies else ""
    rewrites = " ".join(s.text for s in got.suggestions)
    mis = mtk.misquotes(raw, text)
    fmt = not got.empty and len([s for s in got.suggestions if s.text.strip()]) >= 3
    rule = bool(got.suggestions) and not mis and mtk._british(rewrites) and mtk._clean(rewrites)
    return {"format": bool(fmt), "rules": bool(rule), "calls": len(rec.replies),
            "misquoted": mis[:3], "reply": raw[:2000]}


# ── Part: story check apart ──────────────────────────────────────────

def run_story(llm, _case, on: bool, p) -> Dict[str, Any]:
    import measure_misses as mm
    got = mm.score_story(llm, ARGS.cases)
    score = got["caught"] - got["false_findings"] - got["could_not_read"]
    return {"format": got["could_not_read"] == 0, "rules": score, "score": score,
            "caught": got["caught"], "missed": got["missed"], "false": got["false_findings"],
            "facts": got["facts"], "could_not_read": got["could_not_read"], "reply": ""}


# ── The parts ────────────────────────────────────────────────────────

PARTS: Dict[str, Tuple[List[str], str, List[Dict[str, Any]], Callable]] = {
    "chat": (["chat_short"], "compact", CHAT_CASES, run_chat),
    "plot": (["plot_short"], "compact", PLOT_CASES, run_plot),
    "judge": (["judge_example"], "standard", [{"id": "style"}], run_judge),
    "overdesc": (["overdesc_temp"], "standard", [], run_overdesc),
    "reports": (["anchor_once", "true_figures"], "standard", REPORT_CASES, run_report),
    "passage": (["one_option"], "standard", PASSAGE_CASES, run_passage),
    "story": (["story_split"], "compact", [{"id": "story"}], run_story),
}

ARGS: Any = None
LLM_BOX: Any = None


def _ask(llm, prompt: str, system: str, max_tokens: int) -> str:
    try:
        return llm.generate_text(prompt, system, max_tokens=max_tokens, temperature=0.3) or ""
    except Exception as e:                                     # counted, never hidden
        return f"[error: {type(e).__name__}: {e}]"


def _points(r: Dict[str, Any]) -> float:
    if "score" in r:
        return float(r["score"])
    return float(bool(r["format"])) + float(bool(r["rules"]))


def run_part(name: str, key: str) -> Dict[str, Any]:
    import measure_server_prompts as msp
    from src.ai import prompt_mends as pm
    switches, size, cases, fn = PARTS[name]
    if name == "overdesc":
        cases = [{"id": c["id"], **c} for c in overdesc_cases()]
    llm = msp.box_model(ARGS.box, key, ARGS.thinking, size)
    p = project()
    rows: List[Dict[str, Any]] = []
    print(f"[{name}] switches {switches}; prompt size {size}; {len(cases)} requests × 2 × "
          f"{ARGS.repeats}", flush=True)
    stored = set(pm.OFF)                     # the changes put back stay as stored
    for rep in range(ARGS.repeats):
        for case in cases:
            for on in (False, True):
                pm.OFF = stored - set(switches) if on else stored | set(switches)
                t = time.time()
                try:
                    r = fn(llm, case, on, p)
                except Exception as e:                       # counted, never hidden
                    r = {"format": False, "rules": False, "reply": f"[error: {type(e).__name__}: {e}]"}
                pm.OFF = set(stored)
                r.update(id=case["id"], after=on, repeat=rep, seconds=round(time.time() - t, 1))
                rows.append(r)
                print(f"  {rep} {case['id']:10} {'after ' if on else 'before'}: "
                      f"{_points(r):g} ({int(bool(r['format']))}/{r['rules']}) {r['seconds']}s",
                      flush=True)
    before = [sum(_points(r) for r in rows if r["repeat"] == k and not r["after"])
              for k in range(ARGS.repeats)]
    after = [sum(_points(r) for r in rows if r["repeat"] == k and r["after"])
             for k in range(ARGS.repeats)]
    noise = max(before) - min(before)
    fell = [a for a in after if a < min(before) - noise]
    mean_after = sum(after) / len(after)
    verdict = "fell" if mean_after < min(before) - noise else "no worse"
    return {"part": name, "switches": switches, "size": size, "before": before, "after": after,
            "noise": noise, "falls": fell, "verdict": verdict, "rows": rows}


def main(argv: List[str]) -> int:
    global ARGS
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--box", default="critic", help="a role on the writer's box")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--thinking", choices=("on", "off", "auto"), default="auto")
    ap.add_argument("--parts", default="chat,plot")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--cases", type=int, default=4, help="story cases")
    ap.add_argument("--label", default="x13-box")
    ARGS = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if ARGS.key_stdin else ""
    _scratch_home()
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(HERE))
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])      # noqa: F841 (the chat's prompts import Qt)
    import src.ui.main_window  # noqa: F401  (registers the chat's prompts)
    from src.ai import chat_short
    chat_short.register()
    from src.utils import spelling_varieties as sv
    sv._state.update(british=True, period=False, loaded=True)
    RUNS.mkdir(parents=True, exist_ok=True)
    for name in [x for x in ARGS.parts.split(",") if x]:
        res = run_part(name, key)
        res.update(model=ARGS.box, when=time.strftime("%Y-%m-%d %H:%M"))
        out = RUNS / f"{time.strftime('%Y-%m-%d')}-{ARGS.label}-{name}.json"
        i = 2
        while out.exists():
            out = RUNS / f"{time.strftime('%Y-%m-%d')}-{ARGS.label}-{name}-{i}.json"
            i += 1
        out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({k: res[k] for k in ("part", "before", "after", "noise", "verdict")}),
              flush=True)
        print(f"written {out.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
