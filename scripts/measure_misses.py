"""How much does the readiness check miss?

    venv/bin/python scripts/measure_misses.py              # the rules alone
    venv/bin/python scripts/measure_misses.py --model      # also with the configured model
    venv/bin/python scripts/measure_misses.py --rounds 10  # more seeded copies
    venv/bin/python scripts/measure_misses.py --model --limit 6 --cases 8   # a quick sample
    venv/bin/python scripts/measure_misses.py --model --editor --limit 3 --cases 4
    venv/bin/python scripts/measure_misses.py --model --no-wait   # stop if the model is busy
    venv/bin/python scripts/measure_misses.py --cross-only [--model] [--out FILE.md]   # G.12

LanguageTool is used when it is installed, as in the app (P.5);
``--no-languagetool`` leaves it out, for a comparison with the built-in
rules alone.

With a model on this machine a full run takes hours (about four requests a
passage and three a story case); it prints its progress, and ``--limit`` and
``--cases`` take a sample.

A copyeditor is trusted for what is *not* flagged, so this counts misses,
not just false alarms. It runs the readiness engine itself (what the
scorecard shows) on a throwaway project in a temporary folder:

* **Spelling and grammar.** Every clean benchmark passage is copied
  ``--rounds`` times with known mistakes inserted (the Q.1 kinds, plus a
  missing word and harder confusions such as quite/quiet). Per kind: how
  many the check "Spelling and grammar left" caught, with the rules alone
  and, with ``--model``, after the model proofread.
* **False alarms.** Flags on the untouched passages, per 1,000 words.
* **Story.** ``benchmark/story/cases.json``: short three-chapter books in
  which the last chapter contradicts the first (or doesn't). With
  ``--model``: how many contradictions the story read caught, and how many
  findings it raised on the books with nothing wrong.
* **Across formats** (G.12). ``benchmark/story/cross_cases.json``: a
  novel's chapter and an episode adapted from it, one telling a fact
  differently (or not), read against each other without a model; with
  ``--model`` the model's notes against the novel's facts and the spoiler
  guard on dated parts. ``--cross-only`` runs just these (written to
  ``miss_rates_cross.md``, never over the full report).

One model at a time (M.1): an on-device model is used by one program
at a time, so with the app (or another script) using it the run waits for
the model, saying once who has it; ``--no-wait`` stops instead. A model on
a server or in the cloud never waits. Never alongside the tests.

Writes ``docs/publishing/miss_rates.md`` and ``miss_rates.json``. Nothing
is sent anywhere without ``--model``; no real project or store is touched.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark"
OUT_MD = ROOT / "docs" / "publishing" / "miss_rates.md"
OUT_JSON = ROOT / "docs" / "publishing" / "miss_rates.json"

HARDER = [                        # (pattern, replacement, label)
    (r"\bquite\b", "quiet", "quite → quiet"), (r"\bquiet\b", "quite", "quiet → quite"),
    (r"\bpassed\b", "past", "passed → past"), (r"\bpast\b", "passed", "past → passed"),
    (r"\bwhose\b", "who's", "whose → who's"), (r"\bled\b", "lead", "led → lead"),
    (r"\bthrough\b", "though", "through → though"), (r"\bthought\b", "though", "thought → though"),
    (r"\bfrom\b", "form", "from → form"), (r"\bwere\b", "where", "were → where"),
    (r"\bhis\b", "he's", "his → he's"), (r"\bof\b", "off", "of → off"),
]
MISSING = [                       # a word dropped
    (r"\b(in|on|at|of|from|into) the\b", r"\1", "“the” dropped"),
    (r"\b(began|wanted|tried|seemed|had) to\b", r"\1", "“to” dropped"),
    (r"\b(it|he|she|there) was\b", r"\1", "“was” dropped"),
]


def seed_more(text: str, insertions: List[Dict], rng: random.Random) -> Tuple[str, List[Dict]]:
    """Add a harder confusion and a missing word to an already seeded text."""
    for kind, options in (("harder_confusion", HARDER), ("missing_word", MISSING)):
        options = list(options)
        rng.shuffle(options)
        for pattern, new, label in options:
            taken = [(i["start"], i["end"]) for i in insertions]
            matches = [m for m in re.finditer(pattern, text)
                       if all(m.end() + 3 < a or m.start() - 3 > b for a, b in taken)]
            if not matches:
                continue
            m = rng.choice(matches)
            repl = m.expand(new)
            delta = len(repl) - (m.end() - m.start())
            text = text[:m.start()] + repl + text[m.end():]
            for i in insertions:
                if i["start"] >= m.end():
                    i["start"] += delta
                    i["end"] += delta
            insertions.append({"kind": kind, "start": m.start(), "end": m.start() + len(repl),
                               "text": repl, "original": m.group(0), "change": label})
            break
    return text, sorted(insertions, key=lambda i: i["start"])


def seeded_passages(rounds: int) -> List[Dict[str, Any]]:
    sys.path.insert(0, str(ROOT / "scripts"))
    from build_benchmark import seed_mistakes
    out = []
    for path in sorted((BENCH / "clean").glob("*.txt")):
        clean = path.read_text(encoding="utf-8")
        for n in range(rounds):
            rng = random.Random(f"{path.stem}:{n}")
            text, ins = seed_mistakes(clean, rng)
            text, ins = seed_more(text, ins, rng)
            out.append({"name": f"{path.stem} #{n + 1}", "clean": clean, "text": text,
                        "insertions": ins})
    return out


def _project(folder: Path, chapters: List[str], names: List[str]):
    from src.models.project import Chapter, Manuscript, WriterProject
    p = WriterProject(name="Benchmark", manuscript=Manuscript(title="Benchmark"))
    p.project_path = str(folder / "benchmark.writerproj")
    for i, text in enumerate(chapters):
        ch = Chapter(id=f"c{i + 1}", number=i + 1, title=f"Chapter {i + 1}",
                     folder_root=p.manuscript.folder_root)
        ch.content = text
        p.manuscript.chapters.append(ch)
    try:
        p.dictionary.words = list(names)             # what a project would record: the names
    except Exception:
        pass
    return p


def _overlaps(a, b) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def score_errors(passages: List[Dict[str, Any]], llm=None) -> Dict[str, Any]:
    """Caught and missed per kind, and flags that hit no inserted mistake."""
    from score_checks import story_names
    from src.ai import readiness as rd
    from src.utils import proof_store
    by_kind = defaultdict(lambda: {"caught": 0, "missed": 0, "examples": []})
    wrong = words = clean_flags = clean_words = 0
    clean_examples: List[str] = []
    for n, ps in enumerate(passages):
        proof_store.clear()
        with tempfile.TemporaryDirectory() as tmp:
            p = _project(Path(tmp), [ps["text"], ps["clean"]], story_names(ps["clean"]))
            seeded = rd.chapter_report(p, p.manuscript.chapters[0], llm=llm,
                                       checks=["spelling_grammar"])
            clean = rd.chapter_report(p, p.manuscript.chapters[1], llm=llm,
                                      checks=["spelling_grammar"])
        items = [i for i in seeded.results["spelling_grammar"].items if i.verdict != "cleared"]
        for ins in ps["insertions"]:
            span = (ins["start"] - 1, ins["end"] + 1)
            hit = any(_overlaps((i.start, i.end), span) for i in items)
            entry = by_kind[ins["kind"]]
            entry["caught" if hit else "missed"] += 1
            if not hit and len(entry["examples"]) < 5:
                entry["examples"].append(ins["change"])
        wrong += sum(1 for i in items
                     if not any(_overlaps((i.start, i.end), (x["start"] - 1, x["end"] + 1))
                                for x in ps["insertions"]))
        words += len(ps["text"].split())
        clean_live = [i for i in clean.results["spelling_grammar"].items
                      if i.verdict != "cleared"]
        clean_flags += len(clean_live)
        for i in clean_live:                   # what they were, to see where false alarms come from
            source = "the model" if "found by the model" in (i.reason or "") else (
                "a rule the model kept" if i.verdict == "problem" else "a rule")
            example = f"“{i.text[:40]}” ({source}: {(i.reason or '')[:60]})"
            if len(clean_examples) < 12 and example not in clean_examples:   # each once
                clean_examples.append(example)
        clean_words += len(ps["clean"].split())
        if llm is not None:
            print(f"  proofread {n + 1}/{len(passages)} ({time.strftime('%H:%M:%S')})",
                  flush=True)
    caught = sum(v["caught"] for v in by_kind.values())
    missed = sum(v["missed"] for v in by_kind.values())
    return {"by_kind": dict(by_kind), "caught": caught, "missed": missed,
            "wrong_per_1000": round(wrong * 1000.0 / max(words, 1), 2),
            "clean_per_1000": round(clean_flags * 1000.0 / max(clean_words, 1), 2),
            "clean_examples": clean_examples}


STORY_CHECKS = ("character_disconnects", "plot_jumps", "continuity")


def story_cases(limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """The cases; a sample keeps contradictions and controls in proportion."""
    cases = json.loads((BENCH / "story" / "cases.json").read_text(encoding="utf-8"))["cases"]
    if limit and limit < len(cases):
        wrong = [c for c in cases if c["expect"] is not None]
        fine = [c for c in cases if c["expect"] is None]
        n_fine = max(1, round(limit * len(fine) / len(cases)))
        cases = wrong[:limit - n_fine] + fine[:n_fine]
    return cases


def score_story(llm, limit: Optional[int] = None) -> Dict[str, Any]:
    """The story read on the hand-written cases (needs a model)."""
    from src.ai import readiness as rd
    from src.utils import proof_store
    cases = story_cases(limit)
    out = {"caught": 0, "missed": 0, "missed_cases": [], "controls": 0, "false_findings": 0,
           "false_cases": [], "other_findings": 0, "could_not_read": 0, "facts": 0}
    for case in cases:
        proof_store.clear()
        with tempfile.TemporaryDirectory() as tmp:
            p = _project(Path(tmp), case["chapters"], [])
            book = rd.Book(p, None)
            reports = [rd.chapter_report(p, ch, llm=llm, checks=list(STORY_CHECKS), book=book)
                       for ch in p.manuscript.chapters]
            from src.ai import story_ledger
            out["facts"] += len(story_ledger.for_book(book).all_facts())
        found = [(n, i) for n, r in enumerate(reports) for name in STORY_CHECKS
                 if name in r.results for i in r.results[name].items]
        if any(r.results[name].status == rd.Status.COULD_NOT_CHECK
               for r in reports for name in STORY_CHECKS if name in r.results):
            out["could_not_read"] += 1
        if case["expect"] is None:
            out["controls"] += 1
            print(f"  story case {case['id']}: {len(found)} findings (none expected)", flush=True)
            if found:
                out["false_findings"] += len(found)
                out["false_cases"].append(f"{case['id']}: “{found[0][1].text[:60]}”")
            continue
        last = case["chapters"][-1]
        at = last.find(case["expect"])
        span = (at, at + len(case["expect"]))
        hit = any(n == len(case["chapters"]) - 1 and _overlaps((i.start, i.end), span)
                  for n, i in found)
        out["caught" if hit else "missed"] += 1
        if not hit:
            out["missed_cases"].append(f"{case['id']} ({case['note']})")
        out["other_findings"] += sum(1 for n, i in found
                                     if not (n == len(case["chapters"]) - 1
                                             and _overlaps((i.start, i.end), span)))
        print(f"  story case {case['id']}: {'caught' if hit else 'MISSED'}", flush=True)
    return out


# ── Across formats (G.12) ─────────────────────────────────────────────

CROSS_CHECKS = ("continuity", "character_disconnects")


def cross_cases() -> List[Dict[str, Any]]:
    return json.loads((BENCH / "story" / "cross_cases.json").read_text(encoding="utf-8"))["cases"]


def _hybrid(folder: Path, case: Dict[str, Any]):
    """A saved Novel with the case's chapters (c1…) and a podcast season
    "The Fall" with its episodes (e1…), linked and dated as the case says."""
    from src.data import adapted_from as af
    from src.data import series_status as ss
    from src.models import project_kind as pk
    from src.models.project import Chapter, Manuscript, WriterProject
    p = WriterProject(name="Benchmark", manuscript=Manuscript(title="The Novel"))
    p.project_path = str(folder / "benchmark.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{i + 1}", number=i + 1, title=f"Chapter {i + 1}",
                                     content=t) for i, t in enumerate(case["novel"])]
    sp = p.create_subproject("The Fall")
    sp.manuscript.chapters = [Chapter(id=f"e{i + 1}", number=i + 1, title=f"Episode {i + 1}",
                                      content=t) for i, t in enumerate(case["episode"])]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    pk.set_manuscript_kind(p, sp.id, "podcast")
    for e, c in case.get("adapted", []):
        af.link(p, f"e{e + 1}", f"c{c + 1}")
    for side, prefix in (("novel", "c"), ("episode", "e")):
        for i, d in enumerate((case.get("dates") or {}).get(side, [])):
            ss.set_date(p, f"{prefix}{i + 1}", d)
    return p, sp.id


def _where_expected(case: Dict[str, Any]) -> Tuple[str, Optional[Tuple[int, int]]]:
    """(the episode's chapter id, the span of the expected words in it)."""
    index = case["adapted"][0][0] if case["type"] == "pair" else len(case["episode"]) - 1
    text = case["episode"][index]
    if not case["expect"]:
        return f"e{index + 1}", None
    at = text.find(case["expect"])
    return f"e{index + 1}", (at, at + len(case["expect"]))


def score_cross(llm=None) -> Dict[str, Any]:
    """The cross-format cases: a part read against the part it is adapted
    from without a model (always), and with ``llm`` the model's notes
    against the other format's facts and the spoiler guard (which reads the
    facts the model recorded)."""
    from src.ai import canon_across, spoiler_guard
    from src.ai import readiness as rd
    from src.models import chapter_backups as cb
    from src.models import project_kind as pk
    from src.utils import pair_checks as pc
    from src.utils import proof_store
    rules = {"planted": 0, "readable": 0, "found": 0, "flags": 0, "right": 0, "controls": 0,
             "control_flags": 0, "missed": [], "wrong": [], "words": 0}
    model = {"planted": 0, "caught": 0, "controls": 0, "control_notes": 0, "other_notes": 0,
             "missed": [], "wrong": [], "could_not_read": 0}
    spoil = {"planted": 0, "caught": 0, "controls": 0, "control_notes": 0, "missed": [],
             "wrong": [], "facts": 0}
    for case in cross_cases():
        proof_store.clear()
        cid, span = _where_expected(case)
        with tempfile.TemporaryDirectory() as tmp:
            try:
                p, season = _hybrid(Path(tmp), case)
                if case["type"] == "pair":
                    notes = canon_across.pair_notes(p, cid)
                    text = case["episode"][int(cid[1:]) - 1]
                    hits = [n for n in notes if span and _overlaps((n.start, n.end), span)]
                    rules["flags"] += len(notes)
                    rules["right"] += len(hits)
                    if span is None:
                        rules["controls"] += 1
                        rules["control_flags"] += len(notes)
                        rules["words"] += len(text.split())
                        rules["wrong"] += [f"{case['id']}: “{n.quote}”" for n in notes]
                    else:
                        rules["planted"] += 1
                        readable = case.get("kind") != "fact"
                        rules["readable"] += readable
                        rules["found"] += bool(hits) and readable
                        if readable and not hits:
                            rules["missed"].append(f"{case['id']} ({case['note']})")
                        rules["wrong"] += [f"{case['id']}: “{n.quote}”" for n in notes
                                           if n not in hits]
                if llm is None:
                    continue
                # The story read only (one request a part), the novel's facts first.
                for scope in (None, season):
                    book = rd.Book(p, scope)
                    reports = {ch.id: rd.chapter_report(p, ch, scope=scope, llm=llm,
                                                        checks=list(STORY_CHECKS), book=book)
                               for ch in book.chapters}
                part = reports[cid]
                if any(r.status == rd.Status.COULD_NOT_CHECK
                       for r in part.results.values() if r.check in CROSS_CHECKS):
                    model["could_not_read"] += 1
                if case["type"] == "pair":
                    found = [i for name in CROSS_CHECKS if name in part.results
                             for i in part.results[name].notes]
                    hit = bool(span) and any(_overlaps((i.start, i.end), span) for i in found)
                    if span is None:
                        model["controls"] += 1
                        model["control_notes"] += len(found)
                        model["wrong"] += [f"{case['id']}: “{i.text[:50]}”" for i in found]
                    else:
                        model["planted"] += 1
                        model["caught"] += hit
                        model["other_notes"] += sum(1 for i in found
                                                    if not _overlaps((i.start, i.end), span))
                        if not hit:
                            model["missed"].append(f"{case['id']} ({case['note']})")
                    print(f"  cross case {case['id']}: "
                          f"{'caught' if hit else 'MISSED' if span else f'{len(found)} notes'}",
                          flush=True)
                else:
                    from src.ai import story_ledger
                    spoil["facts"] += len(story_ledger.for_project(p, None).all_facts())
                    found = spoiler_guard.notes_for(p, cid)
                    hit = bool(span) and any(_overlaps((s.start, s.end), span) for s in found)
                    if span is None:
                        spoil["controls"] += 1
                        spoil["control_notes"] += len(found)
                        spoil["wrong"] += [f"{case['id']}: “{s.quote[:50]}”" for s in found]
                    else:
                        spoil["planted"] += 1
                        spoil["caught"] += hit
                        if not hit:
                            spoil["missed"].append(f"{case['id']} ({case['note']})")
                    print(f"  spoiler case {case['id']}: "
                          f"{'caught' if hit else 'MISSED' if span else f'{len(found)} notes'}",
                          flush=True)
            finally:
                pk.forget()
                cb.unpin_all()
    rules["clean_per_1000"] = round(rules["control_flags"] * 1000.0 / max(rules["words"], 1), 1)
    out: Dict[str, Any] = {"rules": rules, "scores_in_code": dict(pc.SCORES)}
    if llm is not None:
        out["model"], out["spoiler"] = model, spoil
    return out


def cross_markdown(cross: Optional[Dict[str, Any]], model_name: str = "") -> List[str]:
    """The report's section for the cross-format cases."""
    lines = ["## Across formats: a part against its source, and spoilers", ""]
    if not cross:
        return lines + ["Not measured in this run.", ""]
    r = cross["rules"]
    lines += [f"`benchmark/story/cross_cases.json`: a novel's chapter and an episode adapted "
              f"from it, {r['planted']} with one fact told differently and {r['controls']} "
              "retelling the same facts; and four spoiler cases (dated parts).", "",
              "**Without a model** (names, numbers, dates, seasons, the time of day):", "",
              f"- Flags right: **{r['right']} of {r['flags']}**"
              + (f" ({_pct(r['right'], r['flags'] - r['right'])})." if r["flags"] else "."),
              f"- Found: {r['found']} of the {r['readable']} differences of the kinds it reads "
              f"({r['planted'] - r['readable']} more are facts only a model can read).",
              f"- Flags on the {r['controls']} retellings with nothing changed: "
              f"{r['control_flags']} ({r['clean_per_1000']} per 1,000 words)."]
    if r["missed"]:
        lines.append("- Missed: " + "; ".join(r["missed"]) + ".")
    if r["wrong"]:
        lines.append("- Wrongly raised: " + "; ".join(r["wrong"]) + ".")
    m, s = cross.get("model"), cross.get("spoiler")
    lines += [""]
    if m is None:
        lines += ["**With the model:** not measured (run with `--model`). The spoiler guard "
                  "reads the facts the model records, so it is measured with the model too.", ""]
        return lines
    lines += [f"**With the model ({model_name or 'model'})**, its notes against the novel's "
              "facts:", "",
              f"- Differences caught: **{m['caught']} of {m['planted']}** "
              f"({_pct(m['caught'], m['planted'] - m['caught'])}).",
              f"- Notes on the {m['controls']} retellings with nothing changed: "
              f"**{m['control_notes']}**.",
              f"- Other notes on the cases with a difference: {m['other_notes']}."]
    if m["could_not_read"]:
        lines.append(f"- Cases where a reply could not be read: {m['could_not_read']}.")
    if m["missed"]:
        lines.append("- Missed: " + "; ".join(m["missed"]) + ".")
    if m["wrong"]:
        lines.append("- Wrongly raised: " + "; ".join(m["wrong"]) + ".")
    lines += ["", "**The spoiler guard** (no model of its own; the facts are the model's):", "",
              f"- Spoilers noted: **{s['caught']} of {s['planted']}**.",
              f"- Notes where nothing is given away: **{s['control_notes']}** "
              f"(of {s['controls']} cases).",
              f"- Facts the model recorded from the novels: {s['facts']}."]
    if s["missed"]:
        lines.append("- Missed: " + "; ".join(s["missed"]) + ".")
    if s["wrong"]:
        lines.append("- Wrongly raised: " + "; ".join(s["wrong"]) + ".")
    return lines + [""]


EDITOR_CHECKS = ("scene_purpose", "pov_slips", "reader_pull")


def score_editor(llm) -> Dict[str, Any]:
    """The editor's checks and the letter on books with one planted
    structural flaw (needs a model)."""
    from src.ai import editorial_letter
    from src.ai import readiness as rd
    from src.utils import proof_store
    cases = json.loads((BENCH / "story" / "editor_cases.json").read_text(encoding="utf-8"))["cases"]
    out = {"caught": 0, "missed": 0, "missed_cases": [], "in_letter": 0, "flawed": 0,
           "control_findings": 0, "control_cases": [], "letters_unreadable": 0}
    for case in cases:
        proof_store.clear()
        with tempfile.TemporaryDirectory() as tmp:
            p = _project(Path(tmp), case["chapters"], [])
            report = rd.book_report(p, llm=llm)
            try:
                letter = editorial_letter.write(llm, p, None, report, save=False)
            except Exception as e:
                print(f"  letter for {case['id']}: {e}", flush=True)
                letter = None
                out["letters_unreadable"] += 1
        found = {name: [(n, i) for n, ch in enumerate(report.chapters)
                        if name in ch.results for i in ch.results[name].items]
                 for name in EDITOR_CHECKS}
        found["loose_threads"] = [
            (int(i.chapter_id[1:]) - 1, i)
            for i in (report.book_results.get("loose_threads").items
                      if "loose_threads" in report.book_results else [])]
        exp = case["expect"]
        if exp is None:
            n = sum(len(v) for v in found.values())
            out["control_findings"] += n
            if n:
                out["control_cases"].append(f"{case['id']}: {n}")
            print(f"  editor case {case['id']}: {n} findings (none expected)", flush=True)
            continue
        out["flawed"] += 1
        hit = any(n == exp["chapter"] and (exp["quote"] is None
                                           or exp["quote"] in (i.text + " " + i.reason))
                  for n, i in found[exp["check"]])
        out["caught" if hit else "missed"] += 1
        if not hit:
            out["missed_cases"].append(f"{case['id']} ({case['note']})")
        if letter and any(f"c{exp['chapter'] + 1}" in i["chapters"] for i in letter["issues"]):
            out["in_letter"] += 1
        print(f"  editor case {case['id']}: {'caught' if hit else 'MISSED'}", flush=True)
    return out


def _pct(a: int, b: int) -> str:
    return f"{100.0 * a / (a + b):.0f}%" if a + b else "—"


LABELS = {"spelling": "Misspelling", "confused_word": "Confused word (their/there, could of)",
          "agreement": "Subject–verb agreement", "punctuation": "Punctuation and capitals",
          "repeated_word": "Doubled word", "harder_confusion": "Harder confusion (quite/quiet)",
          "missing_word": "Missing word"}


def to_markdown(res: Dict[str, Any]) -> str:
    rules, model = res["rules"], res.get("model")
    lines = ["# How much does the check miss?", "",
             f"Written by `scripts/measure_misses.py` on {res['date']}. Rerun it after any "
             "change to a check, the proofreading pass or the story read.", "",
             f"**What was measured:** {res['passages']} copies of the benchmark's clean "
             f"passages with {rules['caught'] + rules['missed']} known mistakes inserted, "
             "read by the readiness check “Spelling and grammar left”"
             + (f"; and {res['story_cases']} short three-chapter books, in most of which the "
                "last chapter contradicts the first." if model else ".")
             + ((" With LanguageTool and its n-gram data." if res.get("ngrams") else " With LanguageTool.")
                if res["languagetool"] else " Without LanguageTool."), "",
             "## Spelling and grammar: caught and missed", ""]
    head = "| Mistake | Inserted | Rules alone: caught |"
    rule = "|---|---|---|"
    if model:
        head += f" With the model ({res['model_name']}): caught |"
        rule += "---|"
    lines += [head, rule]
    for kind in LABELS:
        r = rules["by_kind"].get(kind)
        if not r:
            continue
        row = (f"| {LABELS[kind]} | {r['caught'] + r['missed']} | {r['caught']} "
               f"({_pct(r['caught'], r['missed'])}) |")
        if model:
            m = model["errors"]["by_kind"].get(kind, {"caught": 0, "missed": 0})
            row += f" {m['caught']} ({_pct(m['caught'], m['missed'])}) |"
        lines.append(row)
    row = (f"| **All** | {rules['caught'] + rules['missed']} | **{rules['caught']} "
           f"({_pct(rules['caught'], rules['missed'])})** |")
    if model:
        m = model["errors"]
        row += f" **{m['caught']} ({_pct(m['caught'], m['missed'])})** |"
    lines += [row, "",
              f"- Flags that hit no inserted mistake: {rules['wrong_per_1000']} per 1,000 words "
              "with the rules alone"
              + (f", {model['errors']['wrong_per_1000']} with the model." if model else "."),
              f"- Flags on the untouched passages: {rules['clean_per_1000']} per 1,000 words "
              "with the rules alone"
              + (f", {model['errors']['clean_per_1000']} with the model." if model else "."), ""]
    examples = (model["errors"] if model else rules).get("clean_examples") or []
    if examples:
        lines += ["**Flags on the untouched passages" + (" with the model" if model else "")
                  + ", for example:**", ""] + [f"- {e}" for e in examples] + [""]
    missed = {k: v["examples"] for k, v in (model["errors"] if model else rules)["by_kind"].items()
              if v["examples"]}
    if missed:
        lines += ["**Still missed" + (" with the model" if model else "") + ", for example:**", ""]
        lines += [f"- {LABELS.get(k, k)}: {'; '.join(v)}" for k, v in missed.items()] + [""]
    lines += ["## Story: contradictions caught", ""]
    if model:
        s = model["story"]
        lines += [f"- Contradictions caught: **{s['caught']} of {s['caught'] + s['missed']}** "
                  f"({_pct(s['caught'], s['missed'])}).",
                  f"- Findings on the {s['controls']} books with nothing wrong: "
                  f"**{s['false_findings']}**.",
                  f"- Other findings on the books with a contradiction: {s['other_findings']}.",
                  f"- Facts the model recorded for the style sheet: {s['facts']}."]
        if s["could_not_read"]:
            lines.append(f"- Books where a reply could not be read: {s['could_not_read']}.")
        if s["missed_cases"]:
            lines.append("- Missed: " + "; ".join(s["missed_cases"]) + ".")
        if s["false_cases"]:
            lines.append("- Wrongly raised: " + "; ".join(s["false_cases"]) + ".")
    else:
        lines.append("Not measured: the story read needs a model. Run with `--model`.")
    lines += [""] + cross_markdown(res.get("cross"), res.get("model_name", ""))
    lines += ["## Structure: planted flaws caught", ""]
    if model and model.get("editor"):
        ed = model["editor"]
        lines += [f"- Planted flaws caught by the editor's checks: **{ed['caught']} of "
                  f"{ed['caught'] + ed['missed']}**.",
                  f"- Of those {ed['flawed']} books, the editorial letter named the flawed "
                  f"chapter in an issue for **{ed['in_letter']}**.",
                  f"- Findings on the book with nothing planted: {ed['control_findings']}."]
        if ed["missed_cases"]:
            lines.append("- Missed: " + "; ".join(ed["missed_cases"]) + ".")
        if ed["letters_unreadable"]:
            lines.append(f"- Letters that could not be read: {ed['letters_unreadable']}.")
    else:
        lines.append("Not measured: the outline, the editor's checks and the letter need a "
                     "model. Run with `--model --editor`.")
    lines += ["", "## What this does and doesn't show", "",
              "- The inserted mistakes are common kinds, one of each per copy; real drafts "
              "make others. A caught rate here is an upper bound on trust, not a promise.",
              "- The story cases are short and hand-written, with the contradiction two "
              "chapters after the fact. A novel's contradictions are further apart and "
              "subtler.",
              "- The cross-format cases were written by the session that wrote the "
              "comparison (G.12), so they flatter it; real adaptations differ in more ways.",
              "- The structure cases are four short chapters with one obvious flaw each: "
              "a floor, not a measure of how the letter does on a real novel.",
              "- Model results vary by model and from run to run; the model is named above.",
              ""]
    return "\n".join(lines)


def _model():
    try:
        from src.ai.task_llm import build_critique_llm
        return build_critique_llm()
    except Exception as e:
        print(f"  [model] {e}")
        return None


def run(rounds: int = 5, languagetool: bool = False, llm=None,
        limit: Optional[int] = None, cases: Optional[int] = None,
        editor: bool = False) -> Dict[str, Any]:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    from src.ai import readiness as rd
    from src.utils import spelling_auto
    spelling_auto.set_for_session("auto")     # what a new project gets (P.5)
    if languagetool:
        from src.utils.proofing import LanguageToolEngine
        languagetool = LanguageToolEngine.get().ensure_started()   # say so if it didn't start
        if not languagetool:
            print("LanguageTool did not start; measuring without it.")
    rd.Scanner._languagetool_ready = staticmethod(lambda: bool(languagetool))
    ngrams = bool(languagetool) and LanguageToolEngine.get().ngrams
    passages = seeded_passages(rounds)
    if limit:
        step = max(1, len(passages) // limit)        # spread over the books
        passages = passages[::step][:limit]
    res: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"), "rounds": rounds,
                           "passages": len(passages), "languagetool": languagetool,
                           "ngrams": ngrams,
                           "story_cases": len(story_cases(cases)),
                           "rules": score_errors(passages),
                           "cross": score_cross()}
    if llm is not None:
        res["model_name"] = str(getattr(llm, "model", "") or "model")
        res["model"] = {"editor": score_editor(llm)} if editor else {}
        res["model"].update(story=score_story(llm, cases),
                            errors=score_errors(passages, llm))
        res["cross"] = score_cross(llm)
    return res


def run_cross(llm=None) -> Dict[str, Any]:
    """Only the cross-format cases (``--cross-only``): minutes, not hours."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.path.insert(0, str(ROOT))
    from src.ai import readiness as rd
    rd.Scanner._languagetool_ready = staticmethod(lambda: False)
    res: Dict[str, Any] = {"date": time.strftime("%Y-%m-%d"), "cross": score_cross(llm)}
    if llm is not None:
        res["model_name"] = str(getattr(llm, "model", "") or "model")
    return res


def cross_report(res: Dict[str, Any]) -> str:
    return "\n".join(["# Across formats: what the checks catch", "",
                      f"Written by `scripts/measure_misses.py --cross-only` on {res['date']}. "
                      "The full measurement is in `miss_rates.md`.", ""]
                     + cross_markdown(res.get("cross"), res.get("model_name", "")))


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description="Count what the readiness check misses.")
    ap.add_argument("--model", action="store_true", help="also with the configured model")
    ap.add_argument("--rounds", type=int, default=5, help="seeded copies of each passage")
    ap.add_argument("--languagetool", action="store_true",
                    help="include LanguageTool (the default when it is installed, as in the app)")
    ap.add_argument("--no-languagetool", action="store_true",
                    help="the built-in grammar rules only, even when LanguageTool is installed")
    ap.add_argument("--limit", type=int, help="only this many passages (a sample)")
    ap.add_argument("--cases", type=int, help="only this many story cases (a sample)")
    ap.add_argument("--editor", action="store_true",
                    help="with --model: also the planted structural flaws and the letter")
    ap.add_argument("--no-write", action="store_true", help="print only")
    ap.add_argument("--cross-only", action="store_true",
                    help="only the cross-format cases (G.12); written to "
                         "miss_rates_cross.md unless --out says where")
    ap.add_argument("--out", help="write the report here (and its .json beside it) "
                                  "instead of miss_rates.md")
    ap.add_argument("--no-wait", action="store_true",
                    help="with --model: stop instead of waiting when another program "
                         "is using the on-device model")
    ap.add_argument("--no-ngrams", action="store_true",
                    help="LanguageTool without its n-gram data, even when installed (P.6)")
    args = ap.parse_args(argv)
    # The app uses LanguageTool whenever it is installed (decision 6), so the
    # measurement does too (P.5: the 27 Nov run left it out because this was
    # opt-in). Never downloaded here: only an installed copy is used.
    lt_cache = Path(os.environ.get("LTP_PATH") or Path.home() / ".cache" / "language_tool_python")
    args.languagetool = (args.languagetool or _languagetool_installed(lt_cache)) \
        and not args.no_languagetool
    # LanguageTool's program and n-gram data are not the writer's work: keep
    # using the installed copies when HOME moves to a throwaway folder.
    if args.languagetool and lt_cache.is_dir():
        os.environ.setdefault("LTP_PATH", str(lt_cache))
    if args.no_ngrams:
        _without_ngrams()
    # Results are kept in a throwaway folder: no real project or store is touched.
    os.environ["HOME"] = tempfile.mkdtemp(prefix="measure-misses-") \
        if not args.model else os.environ.get("HOME", "")
    llm = None
    if args.model:
        sys.path.insert(0, str(ROOT))
        from src.ai import device_lock
        busy = device_lock.script_setup(args.no_wait)
        if busy:
            print(busy)
            return device_lock.NO_WAIT_EXIT
        llm = _model()
        if llm is None:
            print("No model is configured; measuring the rules alone.")
    if args.cross_only:
        res = run_cross(llm)
        md = cross_report(res)
        out_md = Path(args.out) if args.out else OUT_MD.with_name("miss_rates_cross.md")
    else:
        res = run(args.rounds, args.languagetool, llm, args.limit, args.cases, args.editor)
        md = to_markdown(res)
        out_md = Path(args.out) if args.out else OUT_MD
    print(md)
    if not args.no_write:
        out_json = out_md.with_suffix(".json")
        out_md.write_text(md, encoding="utf-8")
        out_json.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
        print(f"Wrote {out_md} and {out_json}")
    sys.stdout.flush()
    return 0


def _languagetool_installed(cache: Path) -> bool:
    """Java, the Python package and a downloaded LanguageTool program."""
    import shutil
    try:
        import language_tool_python  # noqa: F401
    except Exception:
        return False
    return bool(shutil.which("java")) and cache.is_dir() and any(
        p.is_dir() and p.name.startswith("LanguageTool") for p in cache.iterdir())


def _without_ngrams() -> None:
    sys.path.insert(0, str(ROOT))
    from src.utils import lt_ngrams
    empty = Path(tempfile.mkdtemp(prefix="no-ngrams-"))
    lt_ngrams.ngram_root = lambda: empty


def _close_languagetool() -> None:
    """Don't leave its Java server running (os._exit skips atexit)."""
    mod = sys.modules.get("src.utils.proofing")
    if mod is not None:
        try:
            mod.LanguageToolEngine.get().close()
        except Exception:
            pass


if __name__ == "__main__":
    code = main(sys.argv[1:])
    sys.stdout.flush()
    _close_languagetool()
    os._exit(code)
