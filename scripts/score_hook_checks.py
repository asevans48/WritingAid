"""Score the hook and retention scan (piece F.6) on the marked scripts.

    venv/bin/python scripts/score_hook_checks.py           # prints the table
    venv/bin/python scripts/score_hook_checks.py --json    # the numbers

Reads ``benchmark/spoken/hooks.json`` (spoken scripts marked by hand, part
by part) and runs ``hook_retention.analyze`` on each, read as a Podcast's
script is heard (cues, speaker labels and headings left out) at the set's
pace. A flag is **right** when the script's mark says the problem is there
(``no_hook`` on a script marked ``hook: false``; ``flat`` on a stretch that
holds one of the marked flat snippets), **wrong** otherwise. A part marked
``null`` (no promise to keep, no next or previous part) is not scored.

The target (decision 3): at least 4 in 5 flags right. A flag that meets it
is shown as a problem in the report (``hook_retention.SCORES``); the others
as a measure only. Nothing is written; no project or store is touched.

**The model's judgement** of the hook and the promise (``--model``) asks the
Critique's model (``task_llm.build_critique_llm``) once per script and
scores its HOOK and KEPT answers against the same marks. It loads a model:
**to run with the app closed**, by the writer, never from a test.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

BENCH = ROOT / "benchmark" / "spoken" / "hooks.json"
TARGET = 0.8

# flag → (the mark it is judged by, the mark's value that makes the flag right)
JUDGED_BY = {"no_hook": "hook", "no_promise": "promise", "not_kept": "kept",
             "no_forward": "forward", "no_way_in": "way_in", "no_close": "close"}


def podcast(speakers: List[str]) -> Any:
    """A stand-in Podcast project (nothing stored, so the pace is 150 words a
    minute, the set's pace)."""
    return SimpleNamespace(project_kind="podcast",
                           characters=[SimpleNamespace(name=n) for n in speakers])


def _spoken_words_range(spoken: str, first: int, last: int) -> str:
    return " ".join(spoken.split()[first:last])


def score(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    from src.ai import hook_retention as hr
    data = data or json.loads(BENCH.read_text(encoding="utf-8"))
    p = podcast(data.get("speakers", []))
    assert hr.pace(p) == int(data.get("pace") or 150), "the set is timed at its own pace"
    rows = {n: {"right": 0, "wrong": 0, "marked": 0, "found": 0, "wrong_examples": []}
            for n in hr.FLAGS}
    for sc in data["scripts"]:
        marks = sc["marks"]
        res = hr.analyze(p, sc["text"], has_previous=sc["index"] > 0,
                         has_next=sc["index"] < sc["count"] - 1)
        for flag, mark in JUDGED_BY.items():
            value = marks.get(mark)
            if value is None:                         # nothing to judge
                continue
            problem = value is False
            rows[flag]["marked"] += int(problem)
            if flag in res.flags:
                if problem:
                    rows[flag]["right"] += 1
                    rows[flag]["found"] += 1
                else:
                    rows[flag]["wrong"] += 1
                    rows[flag]["wrong_examples"].append(sc["id"])
        spoken = hr.heard(p, sc["text"])
        snippets = [" ".join(s.split()) for s in marks.get("flat") or []]
        rows["flat"]["marked"] += len(snippets)
        hit = set()
        for st in res.flat:
            if st.tension:
                continue
            inside = _spoken_words_range(spoken, st.first_word, st.last_word)
            which = [s for s in snippets if s in inside]
            if which:
                rows["flat"]["right"] += 1
                hit.update(which)
            else:
                rows["flat"]["wrong"] += 1
                rows["flat"]["wrong_examples"].append(f"{sc['id']} at {hr.fmt(st.start)}")
        rows["flat"]["found"] += len(hit)
    for r in rows.values():
        made = r["right"] + r["wrong"]
        r["precision"] = r["right"] / made if made else None
        r["recall"] = r["found"] / r["marked"] if r["marked"] else None
        r["meets"] = r["precision"] is not None and r["precision"] >= TARGET
    words = sum(len(hr.heard(p, s["text"]).split()) for s in data["scripts"])
    return {"scripts": len(data["scripts"]), "spoken_words": words, "flags": rows}


def table(res: Dict[str, Any]) -> str:
    from src.ai.hook_retention import FLAG_LABELS

    def pct(x):
        return "—" if x is None else f"{x:.0%}"
    lines = [f"{res['scripts']} marked scripts, {res['spoken_words']} spoken words.", "",
             "| Flag | Flags right | Found | Target |", "|---|---|---|---|"]
    for k, r in res["flags"].items():
        lines.append(f"| {FLAG_LABELS[k]} | {pct(r['precision'])} ({r['right']} of "
                     f"{r['right'] + r['wrong']}) | {pct(r['recall'])} ({r['found']} of "
                     f"{r['marked']}) | {'meets' if r['meets'] else 'below'} |")
    return "\n".join(lines)


def score_model(llm: Any, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The model's HOOK and KEPT answers against the marks (``llm``: any
    object with ``generate_text``; a fake one in the tests)."""
    from src.ai import hook_report
    data = data or json.loads(BENCH.read_text(encoding="utf-8"))
    p = podcast(data.get("speakers", []))
    out = {"hook": {"right": 0, "wrong": 0}, "kept": {"right": 0, "wrong": 0}, "unread": 0}
    for sc in data["scripts"]:
        try:
            verdict = hook_report.ask_model(llm, p, sc["text"], [])
        except Exception:
            out["unread"] += 1
            continue
        for key in ("hook", "kept"):
            mark = sc["marks"].get(key)
            said = verdict.get(key)
            if mark is None or said is None:
                continue
            out[key]["right" if bool(said) == bool(mark) else "wrong"] += 1
    return out


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", action="store_true", help="print the numbers as JSON")
    ap.add_argument("--model", action="store_true",
                    help="also score the model's judgement (loads a model: run with the app closed)")
    args = ap.parse_args(argv)
    res = score()
    print(json.dumps(res, indent=1) if args.json else table(res))
    if not args.json:
        for k, r in res["flags"].items():
            if r["wrong_examples"]:
                print(f"  wrong {k}: " + "; ".join(r["wrong_examples"]))
    if args.model:
        from src.ai import task_llm
        llm = task_llm.build_critique_llm()
        if llm is None:
            print("No model is set up (Settings › AI Configuration or Local Models).")
            return 1
        print(json.dumps(score_model(llm), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
