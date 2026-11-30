"""Score the unsourced-claim check (piece F.8) on the marked nonfiction passages.

    venv/bin/python scripts/score_claims.py            # prints the table
    venv/bin/python scripts/score_claims.py --json     # the numbers
    venv/bin/python scripts/score_claims.py --model    # also the model's claims
                                                       # (loads the Critique's model;
                                                       # waits for the model if busy)
    venv/bin/python scripts/score_claims.py --model --no-wait   # stop if it is busy

Reads ``benchmark/nonfiction/claims.json``. Each passage is read as the
editor reads it for its kind (a podcast's cues and speaker labels blanked,
``script_marks.mask``), with its ``links`` as the source links (F.7), then
the claim check (``claim_flags.claims_in``). Scored as Q.2 scores the style
checks (``score_checks._judge_against_marks``): a flag over a right mark is
right; any other flag is wrong.

The target (decision 3): at least 4 in 5 flags right and at most 3 flags per
1,000 words on the clean passages (those with no right mark). A check that
meets both starts ticked for Editorial series and Journalism
(``project_kind.CHECKS[kind]["style_on"]``). The rate on published fiction
(``benchmark/clean/``) is shown for a Novel writer who ticks it.

**Quotes (G.9)**: the quote finder (``quote_finder.find``) on
``benchmark/nonfiction/quotes.json``, each quotation and its speaker
marked by hand; four in five right, and the speaker four in five, lists
the quotes with no source first, as issues (``quote_finder.SCORES``).

``--model`` asks the model which of the sentences the scan did not flag
state a fact to source (``claims_report.ask_model``, the report's own
request) and scores its picks against the same marks. Nothing is written;
no project or store is touched.

One model at a time (M.1): an on-device model is used by one program
at a time, so with the app (or another script) using it the run waits for
the model, saying once who has it; ``--no-wait`` stops instead. A model on
a server or in the cloud never waits. Never alongside the tests.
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
sys.path.insert(0, str(ROOT / "scripts"))

BENCH = ROOT / "benchmark"
DATA = BENCH / "nonfiction" / "claims.json"
QUOTES = BENCH / "nonfiction" / "quotes.json"          # G.9: the quote finder
TARGET_PRECISION = 0.8
TARGET_CLEAN_RATE = 3.0


def stand_in(kind: str, people: Optional[List[str]] = None) -> Any:
    """A stand-in project of ``kind`` (a true story), with its People (F.9)."""
    return SimpleNamespace(project_kind=kind, true_story=True,
                           characters=[SimpleNamespace(name=n) for n in people or []])


def flags(project: Any, text: str, links: List[str]) -> List[Dict[str, Any]]:
    """The claim flags on ``text`` (offsets in ``text``), as the editor finds them."""
    from src.utils.claim_flags import claims_in
    out, pos = [], 0
    for line in text.split("\n"):
        for c in claims_in(project, line, links):
            out.append({"family": "style", "kind": "claim", "start": pos + c.start,
                        "end": pos + c.end, "text": line[c.start:c.end], "what": c.what})
        pos += len(line) + 1
    return out


def _words(project: Any, text: str) -> int:
    from src.data import script_marks
    return len(script_marks.mask(project, text).split())


def score(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    from score_checks import _add, _judge_against_marks
    data = data or json.loads(DATA.read_text(encoding="utf-8"))
    total: Dict[str, Dict[str, int]] = {"claim": {}}
    plain_marked = plain_found = pattern_marked = pattern_found = 0
    clean_words = clean_flags = words = 0
    wrong: List[str] = []
    missed: List[str] = []
    for p in data["passages"]:
        project = stand_in(p.get("kind", "journalism"), p.get("people"))
        found = flags(project, p["text"], p.get("links", []))
        _add(total, _judge_against_marks(p["text"], p["marks"], found, ["claim"]))
        n = _words(project, p["text"])
        words += n
        if not any(m["flag"] for m in p["marks"]):
            clean_words += n
            clean_flags += len(found)
        for f in found:
            if not _judge_against_marks(p["text"], p["marks"], [f], ["claim"])["claim"]["right"]:
                wrong.append(f"{p['id']}: {f['text'][:50]}")
        for m in p["marks"]:
            if not m["flag"]:
                continue
            hit = _judge_against_marks(p["text"], [m], found, ["claim"])["claim"]["missed"] == 0
            if m.get("plain"):
                plain_marked += 1
                plain_found += int(hit)
            else:
                pattern_marked += 1
                pattern_found += int(hit)
            if not hit:
                missed.append(f"{p['id']}: {m['text'][:50]}" + (" (plain)" if m.get("plain") else ""))
    fiction_words = fiction_flags = 0
    for path in sorted((BENCH / "clean").glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        fiction_words += len(text.split())
        fiction_flags += len(flags(SimpleNamespace(), text, []))
    t = total["claim"]
    right, wrong_n = t.get("right", 0), t.get("wrong", 0)
    marked, miss = t.get("marked_right", 0), t.get("missed", 0)
    precision = right / (right + wrong_n) if right + wrong_n else None
    rate = 1000 * clean_flags / clean_words if clean_words else 0.0
    return {"passages": len(data["passages"]), "words": words,
            "right": right, "wrong": wrong_n, "on_deliberate": t.get("on_deliberate", 0),
            "marked_right": marked, "missed": miss,
            "pattern_marked": pattern_marked, "pattern_found": pattern_found,
            "plain_marked": plain_marked, "plain_found": plain_found,
            "precision": precision, "recall": (marked - miss) / marked if marked else None,
            "clean_rate": round(rate, 1), "clean_words": clean_words,
            "fiction_words": fiction_words,
            "fiction_per_1000": round(1000 * fiction_flags / fiction_words, 1)
            if fiction_words else 0.0,
            "meets": precision is not None and precision >= TARGET_PRECISION
            and rate <= TARGET_CLEAN_RATE,
            "wrong_examples": wrong, "missed_examples": missed}


def score_model(llm: Any, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The model's claims (on the sentences the scan left) against the marks."""
    from score_checks import _judge_against_marks
    from src.ai import claims_report
    data = data or json.loads(DATA.read_text(encoding="utf-8"))
    right = wrong = plain_marked = plain_found = 0
    for p in data["passages"]:
        project = stand_in(p.get("kind", "journalism"), p.get("people"))
        text = p["text"]
        scanned = flags(project, text, p.get("links", []))
        pieces = claims_report.plain_pieces(project, text, p.get("links", []))
        picks = claims_report.ask_model(llm, [s for _a, _b, s in pieces])["picks"] if pieces else []
        found = [{"kind": "claim", "start": pieces[i][0], "end": pieces[i][1]} for i in picks
                 if 0 <= i < len(pieces)]
        for f in found:
            if _judge_against_marks(text, p["marks"], [f], ["claim"])["claim"]["right"]:
                right += 1
            else:
                wrong += 1
        for m in p["marks"]:
            if m["flag"] and m.get("plain"):
                plain_marked += 1
                if _judge_against_marks(text, [m], scanned + found, ["claim"])["claim"]["missed"] == 0:
                    plain_found += 1
    precision = right / (right + wrong) if right + wrong else None
    return {"right": right, "wrong": wrong, "precision": precision,
            "plain_marked": plain_marked, "plain_found": plain_found,
            "meets": precision is not None and precision >= TARGET_PRECISION}


def _speaker_right(found: str, expected: str) -> bool:
    from src.utils import quote_finder as qf
    fw, ew = qf._name_words(found), qf._name_words(expected)
    if not ew:
        return not fw
    return bool(fw) and (fw == ew or fw[-1] == ew[-1])


def score_quotes(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """G.9: the quote finder on the marked passages. A quote found is right
    when it holds a marked quotation's words, wrong otherwise (a title, a
    scare quote, or nothing marked); its speaker is right when it names the
    marked speaker (the same surname, or the same description)."""
    from src.data import script_marks
    from src.utils import quote_finder as qf
    data = data or json.loads(QUOTES.read_text(encoding="utf-8"))
    right = wrong = speaker_right = marked = covered = 0
    wrong_ex: List[str] = []
    missed_ex: List[str] = []
    speaker_ex: List[str] = []
    for p in data["passages"]:
        project = stand_in(p.get("kind", "journalism"), p.get("people"))
        found = qf.find(p["text"], lambda t, pr=project: script_marks.mask(pr, t))
        marks = p.get("quotes", [])
        marked += len(marks)
        hit = [False] * len(marks)
        for q in found:
            words = qf.normal(q.words)
            mine = [i for i, m in enumerate(marks) if qf.normal(m["text"]) in words]
            if not mine:
                wrong += 1
                wrong_ex.append(f"{p['id']}: {q.words[:50]}")
                continue
            right += 1
            for i in mine:
                hit[i] = True
            if _speaker_right(q.speaker, marks[mine[0]]["speaker"]):
                speaker_right += 1
            else:
                speaker_ex.append(f"{p['id']}: “{q.words[:30]}” said by “{q.speaker}”, "
                                  f"marked “{marks[mine[0]]['speaker']}”")
        covered += sum(hit)
        missed_ex += [f"{p['id']}: {m['text'][:50]}" for m, h in zip(marks, hit) if not h]
    precision = right / (right + wrong) if right + wrong else None
    speakers = speaker_right / right if right else None
    return {"passages": len(data["passages"]), "right": right, "wrong": wrong,
            "found": right + wrong, "marked": marked, "covered": covered,
            "speaker_right": speaker_right, "precision": precision,
            "recall": covered / marked if marked else None, "speakers": speakers,
            "meets": precision is not None and precision >= TARGET_PRECISION
            and speakers is not None and speakers >= TARGET_PRECISION,
            "wrong_examples": wrong_ex, "missed_examples": missed_ex,
            "speaker_examples": speaker_ex}


def quotes_table(res: Dict[str, Any]) -> str:
    def pct(x):
        return "—" if x is None else f"{x:.0%}"
    return "\n".join([
        f"Quotes (G.9): {res['passages']} marked passages, {res['marked']} quotations.", "",
        "| Check | Quotes right | Found | Speaker right | Target |",
        "|---|---|---|---|---|",
        f"| Quote finder | {pct(res['precision'])} ({res['right']} of {res['found']}) | "
        f"{pct(res['recall'])} ({res['covered']} of {res['marked']}) | "
        f"{pct(res['speakers'])} ({res['speaker_right']} of {res['right']}) | "
        f"{'meets: no-source quotes listed first, as issues' if res['meets'] else 'below: listed in order, as notes'} |"])


def table(res: Dict[str, Any]) -> str:
    def pct(x):
        return "—" if x is None else f"{x:.0%}"
    found = res["marked_right"] - res["missed"]
    return "\n".join([
        f"{res['passages']} marked nonfiction passages, {res['words']} words; fiction rate on "
        f"{res['fiction_words']} words of benchmark/clean.", "",
        "| Check | Flags right | Found (all) | Found (by pattern) | Clean, per 1,000 | Fiction, per 1,000 | Target |",
        "|---|---|---|---|---|---|---|",
        f"| Unsourced claims | {pct(res['precision'])} ({res['right']} of "
        f"{res['right'] + res['wrong']}) | {pct(res['recall'])} ({found} of "
        f"{res['marked_right']}) | {res['pattern_found']} of {res['pattern_marked']} | "
        f"{res['clean_rate']} | {res['fiction_per_1000']} | "
        f"{'meets' if res['meets'] else 'below'} |"])


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--json", action="store_true", help="print the numbers as JSON")
    ap.add_argument("--model", action="store_true",
                    help="also score the model's claims (the Critique's model)")
    ap.add_argument("--no-wait", action="store_true",
                    help="with --model: stop instead of waiting when another program "
                         "is using the on-device model")
    args = ap.parse_args(argv)
    if args.model:
        from src.ai import device_lock
        busy = device_lock.script_setup(args.no_wait)
        if busy:
            print(busy)
            return device_lock.NO_WAIT_EXIT
    res = score()
    res["quotes"] = score_quotes()
    if args.model:
        from src.ai import task_llm
        llm = task_llm.build_critique_llm()
        res["model"] = score_model(llm) if llm is not None else {"error": "no model set up"}
    if args.json:
        print(json.dumps(res, indent=1))
        return 0
    print(table(res))
    for w in res["wrong_examples"]:
        print(f"  wrong: {w}")
    for m in res["missed_examples"]:
        print(f"  missed: {m}")
    print()
    print(quotes_table(res["quotes"]))
    for key, word in (("wrong_examples", "wrong"), ("missed_examples", "missed"),
                      ("speaker_examples", "speaker")):
        for line in res["quotes"][key]:
            print(f"  {word}: {line}")
    if "model" in res:
        print("  model:", json.dumps(res["model"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
