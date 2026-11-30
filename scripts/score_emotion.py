"""Score the emotion readings (piece C.1) on the marked passages.

    venv/bin/python scripts/score_emotion.py              # the scan: prints the table
    venv/bin/python scripts/score_emotion.py --json       # the numbers
    venv/bin/python scripts/score_emotion.py --model      # also the Character model
    venv/bin/python scripts/score_emotion.py --model mlx:mlx-community/Cydonia-24B-v3.1-4bit
    venv/bin/python scripts/score_emotion.py --write      # and update emotion_scores.md

Reads ``benchmark/characters/emotion.json`` (30 short passages written for
it, each character's emotion, its strength, whether it is told and what is
held back marked by hand) and reports, for the scan and with ``--model`` for
a model (prompt 1 of ``docs/publishing/character_prompts.md``, the compact
form for an on-device model, as the app asks it):

* **the emotion right**: the marked emotion, or the marked second one;
* **strength within one** (a model only: the scan gives no strength);
* **told found**: of the characters marked as told, how many the reading
  says are told;
* **quotes kept**: the share of the model's quotes found in the text (a
  quote not there is dropped, as the app drops it).

The target is four in five for "emotion right" before a model's note
counts toward anything (M.2 then scores it from the writer's answers); a
scan is shown only at two in five or better (tests_tab.md, T6).

``--model`` with no value uses the writer's Character task model, as the
Tests tab does (``task_llm.build_task_llm_override("character")``, then the
default model); with a spec (``mlx:<id>``, ``cloud:<provider>``,
``server:<address>|<model>``) that model. It loads a model: run by the
writer (allowed without asking, 28 Nov), never from a test, never
alongside the tests, one model at a time (M.1: an on-device run waits for
the model; ``--no-wait`` stops instead). ``--write`` keeps each model's last
figures in ``docs/publishing/emotion_scores.json`` and rewrites
``docs/publishing/emotion_scores.md``. Nothing else is written; no project
or store is touched.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

BENCH = ROOT / "benchmark" / "characters" / "emotion.json"
SCORES_JSON = ROOT / "docs" / "publishing" / "emotion_scores.json"
SCORES_MD = ROOT / "docs" / "publishing" / "emotion_scores.md"
TARGET = 0.8
SCAN_BAR = 0.4


def load(path: Path = BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _right(got: str, also: str, mark: Dict[str, Any]) -> bool:
    from src.ai import character_prompts as cp
    marked = {cp.emotion_of(mark["emotion"])}
    if mark.get("also"):
        marked.add(cp.emotion_of(mark["also"]))
    return bool(got) and cp.emotion_of(got) in marked


def score_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The scan's figures on the marked passages."""
    from src.ai import character_prompts as cp
    data = data or load()
    names = list(data["cards"])
    rows = {"marked": 0, "right": 0, "named": 0, "told_marked": 0, "told_found": 0,
            "told_wrongly": 0, "wrong_examples": []}
    for p in data["passages"]:
        readings = {r.name: r for r in cp.scan_emotion(p["text"], names)}
        for name, mark in p["characters"].items():
            rows["marked"] += 1
            r = readings.get(name)
            got = r.emotion if r else ""
            if got:
                rows["named"] += 1
            if _right(got, "", mark):
                rows["right"] += 1
            elif len(rows["wrong_examples"]) < 12:
                rows["wrong_examples"].append(f"{p['id']} {name}: marked {mark['emotion']}"
                                              f"{'/' + mark['also'] if mark.get('also') else ''}"
                                              f", scan {got or 'nothing'}")
            if mark.get("told"):
                rows["told_marked"] += 1
                rows["told_found"] += 1 if r and r.told else 0
            elif r and r.told:
                rows["told_wrongly"] += 1
    return rows


def score_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures (``llm``: anything with ``generate_text``; a fake one
    in the tests). Each passage is asked as the Tests tab asks it."""
    from src.ai import character_prompts as cp
    from src.ai.chapter_analysis_agent import is_local_llm
    from types import SimpleNamespace
    data = data or load()
    compact = is_local_llm(llm) if compact is None else compact
    prompt = cp.PROMPTS["emotion"]
    rows = {"marked": 0, "right": 0, "strength_marked": 0, "strength_within_one": 0,
            "told_marked": 0, "told_found": 0, "told_wrongly": 0, "quotes": 0,
            "quotes_kept": 0, "unreadable": 0, "not_read": 0, "seconds": 0.0,
            "compact": compact, "wrong_examples": []}
    started = time.monotonic()
    for i, p in enumerate(data["passages"], 1):
        if progress:
            progress(f"{i}/{len(data['passages'])} {p['id']}")
        passage = cp.Passage(p["text"])
        names = list(p["characters"])
        chars = [SimpleNamespace(name=n, character_type="major",
                                 notes=data["cards"].get(n, "")) for n in names]
        system, user = cp.emotion_prompt(cp.cards(chars, compact), "(nothing recorded)",
                                         passage.numbered(), compact=compact)
        try:
            reply = llm.generate_text(prompt=user, system_prompt=system,
                                      max_tokens=prompt.max_tokens,
                                      temperature=prompt.temperature,
                                      task_type="character_emotion")
        except Exception as e:                       # one failure is counted, not fatal
            print(f"  {p['id']}: the model failed: {e}")
            reply = ""
        try:
            got = cp.parse_emotion(reply or "", passage, names, compact=compact)
        except cp.Unreadable:
            rows["unreadable"] += 1
            rows["marked"] += len(names)
            rows["told_marked"] += sum(1 for m in p["characters"].values() if m.get("told"))
            rows["strength_marked"] += len(names)
            continue
        by_name = {c["name"]: c for c in got["characters"]}
        kept = sum(1 for c in got["characters"] if c["quote"])
        rows["quotes"] += kept + got["dropped"]
        rows["quotes_kept"] += kept
        for name, mark in p["characters"].items():
            rows["marked"] += 1
            c = by_name.get(name)
            if c is None:
                rows["not_read"] += 1
            emotion = c["emotion"] if c else ""
            if c and _right(emotion, "", mark):
                rows["right"] += 1
            elif len(rows["wrong_examples"]) < 12:
                rows["wrong_examples"].append(
                    f"{p['id']} {name}: marked {mark['emotion']}"
                    f"{'/' + mark['also'] if mark.get('also') else ''}, model "
                    f"{emotion or 'nothing'}")
            rows["strength_marked"] += 1
            if c and c.get("strength") is not None and \
                    abs(int(c["strength"]) - int(mark.get("strength", 0))) <= 1:
                rows["strength_within_one"] += 1
            if mark.get("told"):
                rows["told_marked"] += 1
                rows["told_found"] += 1 if c and c.get("told") else 0
            elif c and c.get("told"):
                rows["told_wrongly"] += 1
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def _share(a: int, b: int) -> str:
    return f"{a} of {b} ({a / b:.0%})" if b else "—"


def table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = ["| Reading | Emotion right | Strength within one | Told found | Told wrongly | "
             "Quotes kept | Unreadable |",
             "|---|---|---|---|---|---|---|",
             f"| Scan (no model) | {_share(scan['right'], scan['marked'])} | (no strength) | "
             f"{_share(scan['told_found'], scan['told_marked'])} | {scan['told_wrongly']} | "
             "(its own words) | — |"]
    for name, m in models.items():
        lines.append(
            f"| {name}{' (compact)' if m.get('compact') else ''} | "
            f"{_share(m['right'], m['marked'])} | "
            f"{_share(m['strength_within_one'], m['strength_marked'])} | "
            f"{_share(m['told_found'], m['told_marked'])} | {m['told_wrongly']} | "
            f"{_share(m['quotes_kept'], m['quotes'])} | {m['unreadable']} of 30 |")
    return "\n".join(lines)


def write(scan: Dict[str, Any], model_name: str = "", model_rows: Optional[Dict] = None) -> None:
    stored: Dict[str, Any] = {}
    if SCORES_JSON.exists():
        try:
            stored = json.loads(SCORES_JSON.read_text(encoding="utf-8"))
        except Exception:
            stored = {}
    stored["scan"] = dict(scan, date=str(date.today()))
    models = stored.setdefault("models", {})
    if model_name and model_rows is not None:
        models[model_name] = dict(model_rows, date=str(date.today()))
    SCORES_JSON.write_text(json.dumps(stored, indent=1, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    md = ["# Emotion readings: how often they are right",
          "",
          "Written by `scripts/score_emotion.py --write` (piece C.1). The marked passages are",
          "`benchmark/characters/emotion.json`: 30 short passages written for the benchmark,",
          f"{stored['scan']['marked']} characters, each with its emotion (and a second where the passage carries two),",
          "its strength 0 to 5, whether the feeling is told and what is held back, marked by",
          "hand before anything was run. One editor's marks: change one there and score again.",
          "",
          "**Emotion right** is the marked emotion or the marked second one. **Strength within",
          "one** is a model's 0 to 5 against the mark (the compact prompt's 0 to 3 is scaled",
          "×5/3, as the app shows it). **Told found** is, of the characters whose feeling the",
          "passage names, how many the reading calls told; **told wrongly** counts the others",
          "it calls told. **Quotes kept** is the share of the model's quotes found in the",
          "passage (the rest are dropped, as the app drops them). **Unreadable** is the",
          "passages whose answer could not be read (the app then shows the scan).",
          "",
          "The bar: a model's reading counts toward nothing until it is right four in five",
          "(and then M.2 scores it from your own answers, per model); the scan is shown only",
          "at two in five or better (tests_tab.md, T6), and its figure is in the Emotion",
          "button's tooltip and at the foot of its card.",
          "",
          table(stored["scan"], models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for the 30 "
                  f"passages{', the compact prompt (an on-device model)' if m.get('compact') else ''}"
                  f"; characters not read: {m.get('not_read', 0)}.")
    md.append(f"- Scan: scored {stored['scan'].get('date', '')}.")
    SCORES_MD.write_text("\n".join(md) + "\n", encoding="utf-8")


def _build(spec: str):
    from src.ai import task_llm
    if spec and spec != "character":
        return task_llm.build_llm_from_spec(spec)
    return (task_llm.build_task_llm_override("character")
            or task_llm._default_chain("character")())


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", action="store_true", help="print the numbers")
    ap.add_argument("--model", nargs="?", const="character", default="",
                    help="also score a model: the Character task model, or a spec "
                         "(loads a model; waits for the on-device model, M.1)")
    ap.add_argument("--no-wait", action="store_true",
                    help="with --model: stop instead of waiting when another program is "
                         "using the on-device model")
    ap.add_argument("--write", action="store_true",
                    help="keep the figures in emotion_scores.json and rewrite emotion_scores.md")
    args = ap.parse_args(argv)
    if args.model:
        from src.ai import device_lock
        busy = device_lock.script_setup(args.no_wait)
        if busy:
            print(busy)
            return device_lock.NO_WAIT_EXIT
    scan = score_scan()
    models: Dict[str, Dict[str, Any]] = {}
    name = ""
    if args.model:
        llm = _build(args.model)
        if llm is None:
            print("No model is set up (Settings › AI Configuration or Local Models).")
            return 2
        from src.data import answer_scores
        from src.ai import character_tests
        name = character_tests.short_name(answer_scores.model_name(llm))
        print(f"Scoring {name} on {BENCH.name} …", flush=True)
        models[name] = score_model(llm, progress=lambda m: print("  " + m, flush=True))
    if args.json:
        print(json.dumps({"scan": scan, "models": models}, indent=1))
    else:
        print(table(scan, models))
        for row in [scan] + list(models.values()):
            for ex in row.get("wrong_examples", []):
                print("  ", ex)
    if args.write:
        write(scan, name, models.get(name))
        print(f"Wrote {SCORES_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
