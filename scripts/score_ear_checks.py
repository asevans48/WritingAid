"""Score the checks for the ear (piece F.5) on the marked scripts.

    venv/bin/python scripts/score_ear_checks.py           # prints the table
    venv/bin/python scripts/score_ear_checks.py --json    # the numbers

Reads ``benchmark/spoken/marked.json`` (spoken-script passages marked by
hand) and, for the rate on fiction, ``benchmark/clean/`` (published prose).
Each passage is read as a Podcast's editor reads it: cues, speaker labels
and headings blanked (``script_marks.mask``), then the five ear checks.
Scored as Q.2 scores the style checks (``score_checks._judge_against_marks``):
a flag over a right mark is right; any other flag of that kind is wrong.

The target (decision 3): at least 4 in 5 flags right and at most 3 flags
per 1,000 words on the clean scripts (the passages with no mark of that
kind). A check that meets both starts on for Video series and Podcast
(``project_kind.CHECKS``). Nothing is written; no project or store is
touched; no model.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

BENCH = ROOT / "benchmark"
TARGET_PRECISION = 0.8
TARGET_CLEAN_RATE = 3.0


def podcast(speakers: List[str]) -> Any:
    """A stand-in Podcast project: its kind and its characters (speakers)."""
    return SimpleNamespace(project_kind="podcast",
                           characters=[SimpleNamespace(name=n) for n in speakers])


def flags(project: Any, text: str) -> List[Dict[str, Any]]:
    """The ear checks' flags on ``text``, as the editor finds them."""
    from src.data import script_marks
    from src.utils.ear_checks import EAR_KINDS
    from src.utils.style_checks import analyze_document
    spoken = script_marks.mask(project, text)
    return [{"family": "style", "kind": i.kind, "start": i.start, "end": i.end,
             "text": text[i.start:i.end], "message": i.message}
            for i in analyze_document(spoken, EAR_KINDS)]


def spoken_words(project: Any, text: str) -> int:
    from src.data import script_marks
    return len(script_marks.mask(project, text).split())


def score() -> Dict[str, Any]:
    from score_checks import _add, _judge_against_marks
    from src.utils.ear_checks import EAR_KINDS
    data = json.loads((BENCH / "spoken" / "marked.json").read_text(encoding="utf-8"))
    project = podcast(data.get("speakers", []))
    total: Dict[str, Dict[str, int]] = {k: {} for k in EAR_KINDS}
    clean_words = {k: 0 for k in EAR_KINDS}
    clean_flags = {k: 0 for k in EAR_KINDS}
    wrong_examples: Dict[str, List[str]] = {k: [] for k in EAR_KINDS}
    words = 0
    for p in data["passages"]:
        found = flags(project, p["text"])
        part = _judge_against_marks(p["text"], p["marks"], found, EAR_KINDS)
        _add(total, part)
        n = spoken_words(project, p["text"])
        words += n
        for k in EAR_KINDS:
            if not any(m["kind"] == k for m in p["marks"]):
                clean_words[k] += n
                clean_flags[k] += sum(1 for f in found if f["kind"] == k)
            for f in found:
                if f["kind"] == k and not _judge_against_marks(
                        p["text"], p["marks"], [f], [k])[k]["right"]:
                    wrong_examples[k].append(f"{p['id']}: {f['text'][:50]}")
    fiction_words, fiction = 0, {k: 0 for k in EAR_KINDS}
    novel = SimpleNamespace()
    for path in sorted((BENCH / "clean").glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        fiction_words += len(text.split())
        for f in flags(novel, text):
            fiction[f["kind"]] += 1
    rows = {}
    for k in EAR_KINDS:
        t = total[k]
        right, wrong = t.get("right", 0), t.get("wrong", 0)
        marked, missed = t.get("marked_right", 0), t.get("missed", 0)
        precision = right / (right + wrong) if right + wrong else None
        rate = 1000 * clean_flags[k] / clean_words[k] if clean_words[k] else 0.0
        rows[k] = {"right": right, "wrong": wrong, "on_deliberate": t.get("on_deliberate", 0),
                   "marked_right": marked, "missed": missed,
                   "precision": precision,
                   "recall": (marked - missed) / marked if marked else None,
                   "clean_rate": round(rate, 1), "clean_words": clean_words[k],
                   "fiction_per_1000": round(1000 * fiction[k] / fiction_words, 1)
                   if fiction_words else 0.0,
                   "meets": precision is not None and precision >= TARGET_PRECISION
                   and rate <= TARGET_CLEAN_RATE,
                   "wrong_examples": wrong_examples[k]}
    return {"passages": len(data["passages"]), "spoken_words": words,
            "fiction_words": fiction_words, "checks": rows}


def table(res: Dict[str, Any]) -> str:
    from src.utils.style_checks import KINDS

    def pct(x):
        return "—" if x is None else f"{x:.0%}"
    lines = [f"{res['passages']} marked script passages, {res['spoken_words']} spoken words; "
             f"fiction rate on {res['fiction_words']} words of benchmark/clean.", "",
             "| Check | Flags right | Found | Clean scripts, per 1,000 | Fiction, per 1,000 | Target |",
             "|---|---|---|---|---|---|"]
    for k, r in res["checks"].items():
        found = r["marked_right"] - r["missed"]
        lines.append(f"| {KINDS[k][0]} | {pct(r['precision'])} ({r['right']} of "
                     f"{r['right'] + r['wrong']}) | {pct(r['recall'])} ({found} of "
                     f"{r['marked_right']}) | {r['clean_rate']} | {r['fiction_per_1000']} | "
                     f"{'meets' if r['meets'] else 'below'} |")
    return "\n".join(lines)


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", action="store_true", help="print the numbers as JSON")
    args = ap.parse_args(argv)
    res = score()
    print(json.dumps(res, indent=1) if args.json else table(res))
    if not args.json:
        for k, r in res["checks"].items():
            if r["wrong_examples"]:
                print(f"  wrong {k}: " + "; ".join(r["wrong_examples"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
