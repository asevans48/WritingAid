"""Score the Tests tab's tests C.4 to C.18 on the benchmark (tests_tab.md,
*Measuring C.4 to C.7*). Built so far: ``--test who`` (C.4, Who said it?),
``--test pov`` (C.5, Whose head?), ``--test cold`` (C.6, Cold read),
``--test wants`` (C.7, Wants and subtext), ``--test tone`` (C.8, Tone) and
``--test knows`` (C.9, Who knows what), ``--test senses`` (C.11, Senses),
``--test facts`` (C.14, Check against the facts), ``--test hook`` (C.15,
Hook and opening), ``--test pace`` (C.16, Pacing and tension: the measures
need no score; a model's tension is read twice for how well it repeats, as
7.2's tension curve was before it was shown), ``--test engage`` (C.17,
Reader engagement: the scan's three parts on marked passages), ``--test setups``
(C.18, Setups and payoffs: the scan's three parts on sample manuscripts) and
``--test narration``
(C.12, Whose narration?: ``--build`` remakes ``narration.json`` from the
Gutenberg downloads, chapters of novels told by more than one narrator).

    venv/bin/python scripts/score_character_tests.py --test who             # the scan
    venv/bin/python scripts/score_character_tests.py --test who --json
    venv/bin/python scripts/score_character_tests.py --test who --model     # and the Character model
    venv/bin/python scripts/score_character_tests.py --test who --model mlx:mlx-community/Cydonia-24B-v3.1-4bit
    venv/bin/python scripts/score_character_tests.py --test who --write     # update the report
    venv/bin/python scripts/score_character_tests.py --test who --build     # remake who.json
    venv/bin/python scripts/score_character_tests.py --test pov             # Whose head?'s scan
    venv/bin/python scripts/score_character_tests.py --test pov --model --write
    venv/bin/python scripts/score_character_tests.py --test cold            # Cold read's scan
    venv/bin/python scripts/score_character_tests.py --test cold --model --write
    venv/bin/python scripts/score_character_tests.py --test wants           # speakers found
    venv/bin/python scripts/score_character_tests.py --test wants --model --write
    venv/bin/python scripts/score_character_tests.py --test tone            # Tone's scan
    venv/bin/python scripts/score_character_tests.py --test tone --model --write
    venv/bin/python scripts/score_character_tests.py --test knows           # Speaks of it
    venv/bin/python scripts/score_character_tests.py --test knows --model --write
    venv/bin/python scripts/score_character_tests.py --test senses          # Senses' scan
    venv/bin/python scripts/score_character_tests.py --test senses --model --write
    venv/bin/python scripts/score_character_tests.py --test facts           # the two scans
    venv/bin/python scripts/score_character_tests.py --test facts --model --write
    venv/bin/python scripts/score_character_tests.py --test narration      # the scan
    venv/bin/python scripts/score_character_tests.py --test narration --model --write
    venv/bin/python scripts/score_character_tests.py --test hook           # the opening scans
    venv/bin/python scripts/score_character_tests.py --test hook --model --write
    venv/bin/python scripts/score_character_tests.py --test engage         # the drift scan
    venv/bin/python scripts/score_character_tests.py --test engage --model --write
    venv/bin/python scripts/score_character_tests.py --test setups         # names and things
    venv/bin/python scripts/score_character_tests.py --test setups --model --write

**Who said it?** needs no marking: tagged dialogue is its own answer key.
``benchmark/characters/who.json`` holds passages of published novels
(public domain, from the Project Gutenberg downloads the app keeps in
``~/.creativeos/corpus_downloads``; ``--build`` remakes it from them, the same
every time) with, for each book, its speakers and their lines from
elsewhere in the book (never from a passage). Each passage is read as the
app reads it: the answer key from the tags and beats
(``who_said_it.rows_for``), a speaker with fewer than five lines elsewhere
left out, the scan's nearest profile by the measures alone, and with
``--model`` prompt 8 (the compact form for an on-device model). The figure
is lines right of the lines scored, beside chance (one in the number of
speakers), and how many answers were unsure or named someone not listed.

**Whose head?** ``benchmark/characters/pov.json``: 20 short passages written
for it, each paragraph marked with whose head it is in, with planted slips
(third person close, first person and all-knowing). Each passage is read as
the app reads a highlight with the planned point of view given
(``whose_head.scan_paras``, and with ``--model`` prompt 9 through
``whose_head.read``). The figures: planted slips found, false slips (a slip
where none was planted), paragraphs marked right, and for a model whether
all-knowing narration was said.

**Cold read** ``benchmark/characters/cold.json``: 18 short passages written
for it, each with what a first reader should take away and one planted
confusion (six each: a name the manuscript has not used before with nothing
near it to say who they are, a pronoun a first reader cannot place, an
opening with no place or time), and the manuscript before each passage.
Each passage is read as the app reads the scene at the cursor
(``cold_read.scan``, and with ``--model`` prompt 10 through
``cold_read.read``, given nothing but the passage). The figures: for each
part of the scan, planted confusions found and false flags; for a model,
confusions found (an UNCLEAR line on the planted words' sentence, or for a
placeless opening WHERE answered UNSURE) and UNCLEAR lines elsewhere.

**Wants and subtext** ``benchmark/characters/wants.json``: 15 short
exchanges written for it, each speaker marked with what they want (key
words) and whether anyone leaves it unsaid. Without a model the test is not
a scan (it lays out the goals and the measures, judging nothing), so only
the speakers the app finds speaking are counted. With ``--model`` prompt 11
through ``wants_subtext.read``: **want right** when a reading's WANTS shares
a distinctive word with the marked key words; speakers read; quotes kept
and dropped; and the "no subtext" note, given or not, against the marks.

**Tone** ``benchmark/characters/tone.json``: 25 short passages written for
it, each marked with the tone a reader meets (and a second), five with a
planted turn. Each passage is read as the app reads a highlight
(``character_prompts.scan_tone`` with ``passage_tone.rhythm``, and with
``--model`` prompt 12 through ``passage_tone.read``, blind to any plan).
The figures: **tone right** (the marked tone, its second, or one of the
marked tone's family), and for a model the turns found (a SHIFT within one
paragraph of the planted turn) and turns said where none was planted.

**Who knows what** ``benchmark/characters/knows/``: three short sample
projects of four chapters written for it, each with the facts the style
sheet would hold (with their quotes), the writer's story-memory notes, each
character's knowledge at the last chapter marked (knows and doesn't know,
fact by fact), and two planted lines in the last chapter that speak of a
fact too soon (one in the fact's own words, one in other words). Each last
chapter is read as the app reads it (``who_knows.annotate``,
``people_lists`` and the scan ``speaks``; with ``--model`` prompt 13 through
``who_knows.read``). The figures: knows right and doesn't-know right (for
the plain tier, May know or Told, and Wasn't there), too-soon lines found,
and false ones.

The scan is shown in the app only at two in five or better (T6). A model
loads only with ``--model``: run by the writer (allowed without asking, 28
Nov), never from a test, never alongside the tests, one model at a time
(M.1: an on-device run waits for the model; ``--no-wait`` stops instead).
``--write`` keeps the figures in ``docs/publishing/character_tests_scores.json``
and rewrites ``docs/publishing/character_tests_scores.md``. Nothing else is
written; no project or store is touched.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

WHO_BENCH = ROOT / "benchmark" / "characters" / "who.json"
POV_BENCH = ROOT / "benchmark" / "characters" / "pov.json"
COLD_BENCH = ROOT / "benchmark" / "characters" / "cold.json"
WANTS_BENCH = ROOT / "benchmark" / "characters" / "wants.json"
TONE_BENCH = ROOT / "benchmark" / "characters" / "tone.json"
KNOWS_BENCH = ROOT / "benchmark" / "characters" / "knows"
SENSES_BENCH = ROOT / "benchmark" / "characters" / "senses.json"
FACTS_BENCH = ROOT / "benchmark" / "characters" / "facts.json"
NARRATION_BENCH = ROOT / "benchmark" / "characters" / "narration.json"
HOOK_BENCH = ROOT / "benchmark" / "characters" / "hook.json"
ENGAGE_BENCH = ROOT / "benchmark" / "characters" / "engage.json"
SETUPS_BENCH = ROOT / "benchmark" / "characters" / "setups.json"
SCORES_JSON = ROOT / "docs" / "publishing" / "character_tests_scores.json"
SCORES_MD = ROOT / "docs" / "publishing" / "character_tests_scores.md"
CORPUS = Path.home() / ".creativeos" / "corpus_downloads"
TESTS = ("who", "pov", "cold", "wants", "tone", "knows", "senses", "facts", "narration",
         "hook", "pace", "engage", "setups")

# The books and the speakers they are read for (each a published novel with
# much tagged dialogue among two to four people).
BOOKS = {"emma": ["Emma", "Mr. Knightley", "Harriet", "Mrs. Weston"],
         "pride-and-prejudice": ["Elizabeth", "Darcy", "Jane", "Mrs. Bennet"],
         "anne-green-gables": ["Anne", "Marilla", "Matthew", "Diana"],
         "virginian": ["Molly", "Scipio", "Balaam", "Shorty"],
         "man-who-was-thursday": ["Syme", "Dr. Bull", "Gregory"],
         "three-men-boat": ["George", "Harris"],
         "vanity-fair": ["Rebecca", "Amelia", "George", "Dobbin"],
         "sense-sensibility": ["Elinor", "Marianne", "Mrs. Jennings", "Lucy"],
         "wuthering-heights": ["Heathcliff", "Catherine"],
         "mysterious-affair-styles": ["Poirot", "John"],
         "father-brown": ["Father Brown", "Flambeau", "Valentin"]}
WINDOW = 20                       # paragraphs in a passage (about a scene)
PER_BOOK = 4                      # passages per book, spread through it
USUAL_MAX = 80                    # each speaker's lines from elsewhere, spread


# ── Building who.json ──────────────────────────────────────────────────

def _body(text: str) -> str:
    s = text.find("*** START")
    s = text.find("\n", s) + 1 if s >= 0 else 0
    e = text.find("*** END")
    return text[s:e if e > 0 else None]


def _paragraphs(text: str) -> List[str]:
    return [" ".join(p.split()) for p in re.split(r"\n\s*\n", text.replace("\r\n", "\n"))
            if p.strip()]


def build(corpus: Path = CORPUS) -> Dict[str, Any]:
    from src.ai import character_prompts as cp
    from src.ai import who_said_it as ws
    from src.ai.dialogue_speakers import attribute_lines
    books, passages = {}, []
    for book, names in BOOKS.items():
        path = corpus / f"gutenberg-{book}.txt"
        if not path.exists():
            print(f"  {book}: not downloaded, left out")
            continue
        paras = _paragraphs(_body(path.read_text(encoding="utf-8", errors="replace")))
        windows = []
        for s in range(0, len(paras), WINDOW):
            _rows, speakers, enough = ws.rows_for("\n".join(paras[s:s + WINDOW]), names)
            if enough:
                windows.append(s)
        step = max(1, len(windows) // PER_BOOK)
        windows = windows[::step][:PER_BOOK]
        inside = {i for s in windows for i in range(s, s + WINDOW)}
        rest = "\n".join(p if i not in inside else "" for i, p in enumerate(paras))
        here = {r["line"] for s in windows
                for r in ws.rows_for("\n".join(paras[s:s + WINDOW]), names)[0]}
        usual: Dict[str, List[str]] = {}
        for line in attribute_lines(rest, names):
            if line.quote.strip() in here:             # the same words said again: left out
                continue
            if line.speaker and line.certainty in ("tag", "beat", "likely"):
                usual.setdefault(line.speaker, []).append(line.quote.strip())
        books[book] = {"names": names, "usual": {n: cp.spread(ls, USUAL_MAX)
                                                 for n, ls in usual.items()}}
        for s in windows:
            passages.append({"id": f"{book}-{s}", "book": book,
                             "text": "\n".join(paras[s:s + WINDOW])})
    return {"about": ("Passages of published novels (public domain, Project Gutenberg) for "
                      "C.4's Who said it?: the tags and beats are the answer key; each "
                      "book's speakers' lines from elsewhere in it (never a passage) make "
                      "the profiles. Made by scripts/score_character_tests.py --build."),
            "books": books, "passages": passages}


def load(path: Path = WHO_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


# ── Scoring ────────────────────────────────────────────────────────────

def _material(data: Dict[str, Any], p: Dict[str, Any]) -> Dict[str, Any]:
    from src.ai import dialogue_craft as dc
    from src.ai import who_said_it as ws
    book = data["books"][p["book"]]
    rows, speakers, enough = ws.rows_for(p["text"], book["names"])
    profiles = {n: dc._measure(n, book["usual"].get(n, [])) for n in speakers}
    return ws.with_profiles(rows, speakers, enough, profiles)


def _rows() -> Dict[str, Any]:
    return {"passages": 0, "lines": 0, "right": 0, "chance": 0.0, "unsure": 0, "unknown": 0,
            "unreadable": 0, "left_out": 0, "seconds": 0.0, "by_book": {}}


def _add(rows: Dict[str, Any], book: str, mat: Dict[str, Any]) -> None:
    from src.ai import character_prompts as cp
    t = cp.tally(mat["rows"])
    k = max(1, len(mat["measured"]))
    rows["passages"] += 1
    rows["lines"] += t["scored"]
    rows["right"] += t["right"]
    rows["unsure"] += t["unsure"]
    rows["chance"] += t["scored"] / k
    b = rows["by_book"].setdefault(book, {"lines": 0, "right": 0, "chance": 0.0})
    b["lines"] += t["scored"]
    b["right"] += t["right"]
    b["chance"] += t["scored"] / k


def _usable(mat: Dict[str, Any]) -> bool:
    from src.ai import who_said_it as ws
    return mat["enough"] and len(mat["measured"]) >= ws.MIN_SPEAKERS


def score_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The scan's figures (as ``who_said_it.plain_who`` reads a passage)."""
    from src.ai import who_said_it as ws
    data = data or load()
    rows = _rows()
    for p in data["passages"]:
        mat = _material(data, p)
        rows["left_out"] += len(mat["left_out"])
        if not _usable(mat):
            continue
        ws.scan_rows(mat)
        _add(rows, p["book"], mat)
    rows["chance"] = round(rows["chance"], 2)
    return rows


def score_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures (``llm``: anything with ``generate_text``; a fake
    one in the tests), each passage asked as the Tests tab asks it."""
    from src.ai import character_prompts as cp
    from src.ai import who_said_it as ws
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load()
    compact = is_local_llm(llm) if compact is None else compact
    rows = _rows()
    rows["compact"] = compact
    started = time.monotonic()
    for i, p in enumerate(data["passages"], 1):
        mat = _material(data, p)
        if not _usable(mat):
            continue
        if progress:
            progress(f"{i}/{len(data['passages'])} {p['id']}")
        try:
            more = ws.ask(llm, mat, compact)
        except cp.Unreadable:
            rows["unreadable"] += 1
            for r in mat["rows"]:
                r["chosen"] = ""                    # counted as wrong
            more = {}
        except Exception as e:                      # one failure is counted, not fatal
            print(f"  {p['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            more = {}
        rows["unknown"] += more.get("unknown", 0)
        _add(rows, p["book"], mat)
    rows["chance"] = round(rows["chance"], 2)
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def _share(a: float, b: float) -> str:
    return f"{a:g} of {b:g} ({a / b:.0%})" if b else "—"


def table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = ["| Reading | Lines right | Chance | Unsure | Names not listed | Unreadable |",
             "|---|---|---|---|---|---|",
             f"| Scan (no model) | {_share(scan['right'], scan['lines'])} | "
             f"{_share(round(scan['chance']), scan['lines'])} | {scan['unsure']} | — | — |"]
    for name, m in models.items():
        lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                     f"{_share(m['right'], m['lines'])} | "
                     f"{_share(round(m['chance']), m['lines'])} | {m['unsure']} | "
                     f"{m['unknown']} | {m['unreadable']} of {m['passages']} |")
    return "\n".join(lines)


def _stored() -> Dict[str, Any]:
    if SCORES_JSON.exists():
        try:
            return json.loads(SCORES_JSON.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def write(scan: Dict[str, Any], model_name: str = "", model_rows: Optional[Dict] = None,
          test: str = "who") -> None:
    """Keep the figures of one test (the scan's, and a model's when given)
    and rewrite the report with every test's section."""
    stored = _stored()
    part = stored.setdefault(test, {})
    part["scan"] = dict(scan, date=str(date.today()))
    models = part.setdefault("models", {})
    if model_name and model_rows is not None:
        models[model_name] = dict(model_rows, date=str(date.today()))
    SCORES_JSON.write_text(json.dumps(stored, indent=1, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    md = ["# The Tests tab's tests: how often they are right",
          "",
          "Written by `scripts/score_character_tests.py --write` (C.4 onwards; C.1's emotion",
          "readings are in `emotion_scores.md`).",
          ""]
    if "who" in stored:
        md += _who_md(stored["who"])
    if "pov" in stored:
        md += _pov_md(stored["pov"])
    if "cold" in stored:
        md += _cold_md(stored["cold"])
    if "wants" in stored:
        md += _wants_md(stored["wants"])
    if "tone" in stored:
        md += _tone_md(stored["tone"])
    if "knows" in stored:
        md += _knows_md(stored["knows"])
    if "senses" in stored:
        md += _senses_md(stored["senses"])
    if "facts" in stored:
        md += _facts_md(stored["facts"])
    if "narration" in stored:
        md += _narration_md(stored["narration"])
    if "hook" in stored:
        md += _hook_md(stored["hook"])
    if "pace" in stored:
        md += _pace_md(stored["pace"])
    if "engage" in stored:
        md += _engage_md(stored["engage"])
    if "setups" in stored:
        md += _setups_md(stored["setups"])
    md += read_once_md()                            # L.5: kept across a rewrite
    SCORES_MD.write_text("\n".join(md) + "\n", encoding="utf-8")


def read_once_md() -> List[str]:
    """L.5: the small model with and without a larger model's reading
    ("From an earlier reading"), from ``measure_read_once.py``'s latest run."""
    runs = sorted((ROOT / "docs" / "publishing" / "server_prompts_runs").glob(
        "*-read-once-gemma*.json"))
    if not runs:
        return []
    r = json.loads(runs[-1].read_text(encoding="utf-8"))

    def k(row):
        return (f"{_share(row['knows_right'], row['knows'])} | "
                f"{_share(row['doesnt_right'], row['doesnt'])} | {row['found']} of "
                f"{row['planted']}")

    def f(row):
        return (f"{row['found']} of {row['planted']} | {row['false']} "
                f"({row['clean_false']} on clean passages)")
    kw, kb, fw, fb = (r["knows_without"], r["knows_with"], r["facts_without"], r["facts_with"])
    return ["## From an earlier reading (L.5)", "",
            "Gemma 4's compact prompts given a larger model's reading of the chapter (the box's "
            "outline and facts, made by `scripts/measure_read_once.py --read`) or not, on the "
            "same samples (`measure_read_once.py --score`). The block stays for a test only "
            "where it scores at least as well (`character_prompts.EARLIER_FOR`).", "",
            "| Who knows what | Knows right | Doesn't know right | Too soon found |",
            "|---|---|---|---|",
            f"| Without the block | {k(kw)} |", f"| With it | {k(kb)} |", "",
            "| Check against the facts | Found | False notes |", "|---|---|---|",
            f"| Without the block | {f(fw)} |", f"| With it | {f(fb)} |", "",
            f"- {r.get('model', '')}, run {r.get('date', '')} (readings from "
            f"{r.get('readings_from', '')}). The samples are short (one scene each), so the "
            "block only repeats what the prompt already holds; it never stands in for a cut "
            "part here.", ""]


def _who_md(who: Dict[str, Any]) -> List[str]:
    s, models = who["scan"], who.get("models", {})
    md = ["## Who said it? (C.4)",
          "",
          f"`benchmark/characters/who.json`: {s['passages']} passages of about 20 paragraphs from",
          f"{len(s.get('by_book', {}))} published novels (public domain), each read as the app reads a",
          "highlight: the tags and beats are the answer key, each speaker's profile comes",
          "from their lines elsewhere in the book (never the passage), and a speaker with",
          "fewer than five lines elsewhere is left out. **Lines right** is the lines given",
          "to the tagged speaker, of the lines scored; **chance** is one in the number of",
          "speakers, line by line; an **unsure** answer counts as wrong; a name not",
          "listed is dropped (and so wrong).",
          "",
          "The scan reads only the measures (sentence length, contractions, questions,",
          "formal words), so its figure says how far the voices differ in those. It is",
          "shown at two in five or better (T6); its card always says chance beside it.",
          "",
          table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['passages']} passages"
                  f"{', the compact prompt (an on-device model)' if m.get('compact') else ''}.")
    md.append(f"- Scan: scored {s.get('date', '')}. By book (right, lines, chance): "
              + "; ".join(f"{b} {v['right']}/{v['lines']} ({v['chance']:.0f})"
                          for b, v in s.get("by_book", {}).items()) + ".")
    md.append("")
    return md


# ── Whose head? (C.5) ──────────────────────────────────────────────────

def load_pov(path: Path = POV_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


class _Named:
    def __init__(self, name: str):
        self.name = name


def _pov_passage(p: Dict[str, Any]):
    from src.ai import character_prompts as cp
    return cp.Passage("\n".join(x["text"] for x in p["paragraphs"]), 0, title=p["id"])


def _pov_rows() -> Dict[str, Any]:
    return {"passages": 0, "planted": 0, "found": 0, "false": 0, "paras": 0,
            "paras_right": 0, "all_knowing": 0, "all_knowing_said": 0, "all_knowing_wrongly": 0,
            "dropped": 0, "unreadable": 0, "seconds": 0.0, "by_person": {}}


def _match(rows: Dict[str, Any], p: Dict[str, Any], slips: List[Dict[str, Any]],
           heads: Optional[List[str]] = None) -> None:
    """Planted slips found (same paragraph, the same character or none
    named), false slips, and the paragraphs marked right."""
    planted = [dict(s, hit=False) for s in p.get("slips", [])]
    false = 0
    for s in slips:
        hit = next((t for t in planted if t["para"] == s.get("para") and not t["hit"]
                    and (not s.get("who") or s.get("who") == t["who"])), None)
        if hit is None:
            false += 1
        else:
            hit["hit"] = True
    found = sum(1 for t in planted if t["hit"])
    rows["passages"] += 1
    rows["planted"] += len(planted)
    rows["found"] += found
    rows["false"] += false
    person = rows["by_person"].setdefault(p["person"], {"passages": 0, "planted": 0,
                                                        "found": 0, "false": 0})
    person["passages"] += 1
    person["planted"] += len(planted)
    person["found"] += found
    person["false"] += false
    if heads is not None and p["person"] != "omniscient":
        for want, got in zip([x["head"] for x in p["paragraphs"]], heads):
            rows["paras"] += 1
            rows["paras_right"] += int(got == want)


def score_pov_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The scan's figures (as ``whose_head.plain_pov`` reads a passage, its
    bar left out: the figure is what decides the bar)."""
    from src.ai import whose_head as wh
    data = data or load_pov()
    rows = _pov_rows()
    for p in data["passages"]:
        passage = _pov_passage(p)
        chars = [_Named(n) for n in p["characters"]]
        if wh.person_of(passage) == "first":          # told from inside one head: no slips
            _match(rows, p, [], [p["pov"] or "I"] * len(p["paragraphs"]))
            continue
        if not p["pov"]:                              # no plan: notes, not slips
            _match(rows, p, [], None)
            continue
        paras, found = wh.scan_paras(chars, p["pov"], passage)
        _match(rows, p, [f for f in found if f["slip"]], [x["head"] for x in paras])
    return rows


def score_pov_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                    compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures, each passage asked as the Tests tab asks it."""
    from src.ai import character_prompts as cp
    from src.ai import whose_head as wh
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_pov()
    compact = is_local_llm(llm) if compact is None else compact
    rows = _pov_rows()
    rows["compact"] = compact
    started = time.monotonic()
    for i, p in enumerate(data["passages"], 1):
        if progress:
            progress(f"{i}/{len(data['passages'])} {p['id']}")
        passage = _pov_passage(p)
        omni = p["person"] == "omniscient"
        rows["all_knowing"] += int(omni)
        try:
            got = wh.read(llm, p["characters"], p["pov"], passage, compact)
        except Exception as e:                      # one failure is counted, not fatal
            if not isinstance(e, cp.Unreadable):
                print(f"  {p['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            _match(rows, p, [], [wh.UNSURE] * len(p["paragraphs"]))
            continue
        rows["dropped"] += got["dropped"]
        if omni:
            rows["all_knowing_said"] += int(got["omniscient"])
        else:
            rows["all_knowing_wrongly"] += int(got["omniscient"])
        _match(rows, p, [s for s in got["slips"] if s["slip"]],
               [x["head"] for x in got["paras"]])
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def pov_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = ["| Reading | Slips found | False slips | Paragraphs right | All-knowing said | "
             "Quotes dropped | Unreadable |",
             "|---|---|---|---|---|---|---|",
             f"| Scan (no model) | {_share(scan['found'], scan['planted'])} | "
             f"{scan['false']} in {scan['passages']} passages | "
             f"{_share(scan['paras_right'], scan['paras'])} | — | — | — |"]
    for name, m in models.items():
        lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                     f"{_share(m['found'], m['planted'])} | "
                     f"{m['false']} in {m['passages']} passages | "
                     f"{_share(m['paras_right'], m['paras'])} | "
                     f"{m['all_knowing_said']} of {m['all_knowing']} "
                     f"(said wrongly {m['all_knowing_wrongly']}) | {m['dropped']} | "
                     f"{m['unreadable']} of {m['passages']} |")
    return "\n".join(lines)


def _pov_md(pov: Dict[str, Any]) -> List[str]:
    s, models = pov["scan"], pov.get("models", {})
    md = ["## Whose head? (C.5)",
          "",
          f"`benchmark/characters/pov.json`: {s['passages']} short passages written for the test",
          "(third person close, first person and all-knowing), each paragraph marked with",
          "whose head it is in, with slips planted. Each passage is read as the app reads",
          "a highlight, with the planned point of view given. A **slip found** is a slip",
          "reported in the paragraph of a planted one (into the same head, or none named);",
          "a **false slip** is any other. **Paragraphs right** counts the strip's marks",
          "on the third- and first-person passages (\"?\" is not right).",
          "",
          "The scan is the Companion's rule (a name, then within two words a verb of",
          "thought or feeling), so it finds only slips that name the character, counts",
          "nothing in the first person and cannot tell all-knowing narration. It is shown",
          "at two in five or better (T6). The passages were written by the build session",
          "knowing that rule, so the scan's figure is likely generous.",
          "",
          pov_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['passages']} passages"
                  f"{', the compact prompt (an on-device model)' if m.get('compact') else ''}.")
    md.append(f"- Scan: scored {s.get('date', '')}. By person (found of planted, false): "
              + "; ".join(f"{k} {v['found']}/{v['planted']}, {v['false']} false"
                          for k, v in s.get("by_person", {}).items()) + ".")
    md.append("")
    return md


# ── Cold read (C.6) ────────────────────────────────────────────────────

def load_cold(path: Path = COLD_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _cold_passage(p: Dict[str, Any]):
    from src.ai import character_prompts as cp
    return cp.Passage(p["text"], 0, title=p["id"])


def _planted(p: Dict[str, Any]):
    """(start, end) of the planted words, and of the sentence they are in."""
    from src.ai import cold_read as cr
    a = p["text"].index(p["confusion"]["quote"])
    b = a + len(p["confusion"]["quote"])
    lo, hi = a, b
    for s, e, _t in cr._sentences(p["text"]):
        if s <= a < e or (a <= s < b):
            lo, hi = min(lo, s), max(hi, e)
    return (a, b), (lo, hi)


def score_cold_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Each part of the scan's figures, as ``cold_read.plain_cold`` reads the
    scene at the cursor (its bar left out: the figure decides the bar)."""
    from src.ai import character_prompts as cp
    from src.ai import cold_read as cr
    data = data or load_cold()
    rows: Dict[str, Any] = {"passages": 0}
    for part in cp.COLD_SCANS:
        rows[part] = {"found": 0, "planted": 0, "false": 0}
    for p in data["passages"]:
        rows["passages"] += 1
        kind = p["confusion"]["kind"]
        rows[kind]["planted"] += 1
        (a, b), _sentence = _planted(p)
        flags = cr.scan(_cold_passage(p), p["names"], p.get("before", ""), p.get("setting", []),
                        p.get("opens", True))
        hit = False
        for f in flags:
            if f["field"] == kind and not hit and f["start"] < b and f["end"] > a:
                hit = True
            else:
                rows[f["field"]]["false"] += 1
        rows[kind]["found"] += int(hit)
    return rows


def score_cold_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                     compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures, each passage asked as the Tests tab asks it."""
    from src.ai import character_prompts as cp
    from src.ai import cold_read as cr
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_cold()
    compact = is_local_llm(llm) if compact is None else compact
    rows: Dict[str, Any] = {"passages": 0, "planted": 0, "found": 0, "false": 0, "unclear": 0,
                            "where_unsure": 0, "dropped": 0, "unreadable": 0,
                            "compact": compact, "by_kind": {}}
    started = time.monotonic()
    for i, p in enumerate(data["passages"], 1):
        if progress:
            progress(f"{i}/{len(data['passages'])} {p['id']}")
        kind = p["confusion"]["kind"]
        rows["passages"] += 1
        rows["planted"] += 1
        part = rows["by_kind"].setdefault(kind, {"planted": 0, "found": 0})
        part["planted"] += 1
        _words, (lo, hi) = _planted(p)
        try:
            got = cr.read(llm, _cold_passage(p), compact, p["names"])
        except Exception as e:                      # one failure is counted, not fatal
            if not isinstance(e, cp.Unreadable):
                print(f"  {p['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            continue
        rows["dropped"] += got["dropped"]
        unsure = bool(got["where"] and got["where"].get("unsure"))
        rows["where_unsure"] += int(unsure)
        hit = kind == "opening" and unsure
        for u in got["unclear"]:
            rows["unclear"] += 1
            if u["start"] < hi and u["end"] > lo:
                hit = True
            else:
                rows["false"] += 1
        rows["found"] += int(hit)
        part["found"] += int(hit)
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def cold_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    from src.ai import character_prompts as cp
    lines = ["| Reading | Names found | Pronouns found | Openings found | False flags | "
             "Quotes dropped | Unreadable |",
             "|---|---|---|---|---|---|---|"]
    parts = [scan[p] for p in cp.COLD_SCANS]
    each = ", ".join(f"{p} {scan[p]['false']}" for p in cp.COLD_SCANS)
    lines.append("| Scan (no model) | " + " | ".join(_share(x["found"], x["planted"])
                                                   for x in parts)
                 + f" | {sum(x['false'] for x in parts)} in {scan['passages']} passages "
                   f"({each}) | — | — |")
    for name, m in models.items():
        k = m.get("by_kind", {})
        cells = [_share(k.get(p, {}).get("found", 0), k.get(p, {}).get("planted", 0))
                 for p in cp.COLD_SCANS]
        lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                     + " | ".join(cells)
                     + f" | {m['false']} UNCLEAR lines elsewhere in {m['passages']} passages | "
                       f"{m['dropped']} | {m['unreadable']} of {m['passages']} |")
    return "\n".join(lines)


def _cold_md(cold: Dict[str, Any]) -> List[str]:
    s, models = cold["scan"], cold.get("models", {})
    md = ["## Cold read (C.6)",
          "",
          f"`benchmark/characters/cold.json`: {s['passages']} short passages written for the test,",
          "each with what a first reader should take away and one planted confusion (six",
          "of each kind: a name the manuscript has not used before with nothing near it to",
          "say who they are, a pronoun a first reader cannot place, an opening with no place",
          "or time), and the manuscript before it. Each passage is read as the app reads the",
          "scene at the cursor. A part of the scan **finds** a confusion when it flags the",
          "planted words; any other flag is **false**. A model finds it with an UNCLEAR line",
          "on the planted words' sentence (or, for an opening, WHERE answered UNSURE).",
          "",
          "Each part of the scan is shown at two in five or better (T6). The passages were",
          "written by the build session knowing the scan's rules, so its figure is likely",
          "generous.",
          "",
          cold_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['passages']} passages"
                  f"{', the compact prompt (an on-device model)' if m.get('compact') else ''}; "
                  f"{m['unclear']} UNCLEAR lines in all, WHERE unsure {m['where_unsure']} times.")
    md.append(f"- Scan: scored {s.get('date', '')}.")
    md.append("")
    return md


# ── Wants and subtext (C.7) ────────────────────────────────────────────

def load_wants(path: Path = WANTS_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _wants_material(p: Dict[str, Any]):
    """(passage, characters, a stand-in project) as the app has them."""
    from types import SimpleNamespace
    from src.ai import character_prompts as cp
    from src.models.project import Character
    chars = [Character(id=f"c{i}", name=c["name"], character_type=c.get("role", "minor"),
                       want=c.get("want", ""), motivations=c.get("motivations", ""),
                       notes=c.get("notes", ""))
             for i, c in enumerate(p["characters"])]
    return cp.Passage(p["text"], 0, title=p["id"]), chars, SimpleNamespace(characters=chars)


def score_wants_plain(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The plain tier judges nothing; counted: the marked speakers the app
    finds speaking (from the tags and beats), and the exchanges it reads as
    dialogue."""
    from src.ai import wants_subtext as ws
    from src.ai.dialogue_craft import is_dialogue
    data = data or load_wants()
    rows = {"passages": 0, "dialogue": 0, "speakers": 0, "found": 0}
    for p in data["passages"]:
        passage, chars, _project = _wants_material(p)
        rows["passages"] += 1
        rows["dialogue"] += int(is_dialogue(passage.text))
        spoke = ws.measure(passage, [c.name for c in chars])["speakers"]
        for name in p["wants"]:
            rows["speakers"] += 1
            rows["found"] += int(name in spoke)
    return rows


def score_wants_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                      compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures, each exchange asked as the Tests tab asks it."""
    from src.ai import character_prompts as cp
    from src.ai import wants_subtext as ws
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_wants()
    compact = is_local_llm(llm) if compact is None else compact
    rows: Dict[str, Any] = {"passages": 0, "speakers": 0, "read": 0, "right": 0, "quotes": 0,
                            "dropped": 0, "unknown": 0, "plain_marked": 0, "plain_said": 0,
                            "plain_false": 0, "turns": 0, "unreadable": 0, "compact": compact}
    started = time.monotonic()
    for i, p in enumerate(data["passages"], 1):
        if progress:
            progress(f"{i}/{len(data['passages'])} {p['id']}")
        rows["passages"] += 1
        rows["speakers"] += len(p["wants"])
        rows["plain_marked"] += int(not p["subtext"])
        passage, _chars, project = _wants_material(p)
        try:
            got = ws.read(llm, ws.speaking_first(project, passage), passage, compact)
        except Exception as e:                      # one failure is counted, not fatal
            if not isinstance(e, cp.Unreadable):
                print(f"  {p['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            continue
        rows["dropped"] += got["dropped"]
        rows["unknown"] += got["unknown"]
        rows["turns"] += int(got["turn"] is not None)
        rows["quotes"] += sum(1 for s in got["speakers"] if s.get("quote")) \
            + int(got["turn"] is not None)
        by = {s["name"]: s for s in got["speakers"]}
        for name, keys in p["wants"].items():
            s = by.get(name)
            if s is None:
                continue
            rows["read"] += 1
            rows["right"] += int(bool(cp.distinctive(s["wants"]) & cp.distinctive(" ".join(keys))))
        said = ws.no_subtext(got["speakers"])
        if said and not p["subtext"]:
            rows["plain_said"] += 1
        elif said:
            rows["plain_false"] += 1
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def wants_table(plain: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = ["| Reading | Want right | Speakers read | Quotes kept | Quotes dropped | "
             "\"No subtext\" said | \"No subtext\" wrongly | Unreadable |",
             "|---|---|---|---|---|---|---|---|",
             f"| No model (the goals and the measures) | — | "
             f"{_share(plain['found'], plain['speakers'])} found speaking | — | — | — | — | — |"]
    for name, m in models.items():
        lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                     f"{_share(m['right'], m['speakers'])} | {_share(m['read'], m['speakers'])} | "
                     f"{m['quotes']} | {m['dropped']} | "
                     f"{_share(m['plain_said'], m['plain_marked'])} | "
                     f"{m['plain_false']} of {m['passages'] - m['plain_marked']} | "
                     f"{m['unreadable']} of {m['passages']} |")
    return "\n".join(lines)


def _wants_md(wants: Dict[str, Any]) -> List[str]:
    s, models = wants["scan"], wants.get("models", {})
    md = ["## Wants and subtext (C.7)",
          "",
          f"`benchmark/characters/wants.json`: {s['passages']} short exchanges written for the test,",
          "each speaker marked with what they want from it (key words) and whether anyone",
          "leaves what they want unsaid. A reading's **want right** when its WANTS shares a",
          "distinctive word with the marked key words (a lenient test: one word); **quotes",
          "kept** counts the UNSAID and TURN quotes found in the text, **dropped** those that",
          "were not. **\"No subtext\"** is the app's note when every speaker's SAYS shares a",
          "word with their WANTS and none leaves anything unsaid: said on the exchanges",
          "marked plain, and wrongly on the others.",
          "",
          "Without a model the test lays out the speakers' goals and the exchange's measures",
          "and judges nothing, so it is not a scan and has no bar (T6); the figure here is",
          "only the speakers the app finds speaking from the tags and beats.",
          "",
          wants_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['passages']} exchanges"
                  f"{', the compact prompt (an on-device model: no UNSAID quote, no TURN)' if m.get('compact') else ''}; "
                  f"{m['unknown']} blocks for a name not listed.")
    md.append(f"- No model: counted {s.get('date', '')}.")
    md.append("")
    return md


# ── Tone (C.8) ─────────────────────────────────────────────────────────

def load_tone(path: Path = TONE_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _tone_passage(p: Dict[str, Any]):
    from src.ai import character_prompts as cp
    return cp.Passage(p["text"], 0, title=p["id"])


def tone_right(reading: str, p: Dict[str, Any]) -> bool:
    """The marked tone, its second, or one of the marked tone's family."""
    from src.ai import character_prompts as cp
    return bool(reading) and (reading == p.get("also") or cp.alike(p["tone"], reading))


def score_tone_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The scan's figures, each passage read as the app reads a highlight."""
    from src.ai import character_prompts as cp
    from src.ai import passage_tone as pt
    data = data or load_tone()
    rows: Dict[str, Any] = {"passages": 0, "right": 0, "named": 0, "exact": 0, "misses": []}
    for p in data["passages"]:
        passage = _tone_passage(p)
        tone, _hits = cp.scan_tone(passage.text, pt.rhythm(passage.text))
        rows["passages"] += 1
        rows["named"] += int(bool(tone))
        rows["exact"] += int(tone == p["tone"])
        if tone_right(tone, p):
            rows["right"] += 1
        else:
            rows["misses"].append(f"{p['id']}: {tone or 'none'} (marked {p['tone']})")
    return rows


def score_tone_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                     compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures, each passage asked as the Tests tab asks it."""
    from src.ai import character_prompts as cp
    from src.ai import passage_tone as pt
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_tone()
    compact = is_local_llm(llm) if compact is None else compact
    rows: Dict[str, Any] = {"passages": 0, "right": 0, "exact": 0, "turns": 0, "turns_found": 0,
                            "turns_false": 0, "set_by": 0, "dropped": 0, "unreadable": 0,
                            "compact": compact, "misses": []}
    started = time.monotonic()
    for i, p in enumerate(data["passages"], 1):
        if progress:
            progress(f"{i}/{len(data['passages'])} {p['id']}")
        rows["passages"] += 1
        turn = p.get("turn")
        rows["turns"] += int(bool(turn))
        try:
            got = pt.read(llm, _tone_passage(p), compact)
        except Exception as e:                      # one failure is counted, not fatal
            if not isinstance(e, cp.Unreadable):
                print(f"  {p['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            continue
        rows["dropped"] += got["dropped"]
        rows["set_by"] += len(got["set_by"])
        rows["exact"] += int(got["tone"] == p["tone"])
        if tone_right(got["tone"], p):
            rows["right"] += 1
        else:
            rows["misses"].append(f"{p['id']}: {got['tone']} (marked {p['tone']})")
        paras = [s["para"] for s in got["shifts"]]
        if turn:
            rows["turns_found"] += int(any(abs(n - turn["para"]) <= 1 for n in paras))
        else:
            rows["turns_false"] += int(bool(paras))
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def tone_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = ["| Reading | Tone right | The same tone | Turns found | Turns where none | "
             "Quotes dropped | Unreadable |",
             "|---|---|---|---|---|---|---|",
             f"| Scan (no model) | {_share(scan['right'], scan['passages'])} | "
             f"{_share(scan['exact'], scan['passages'])} | — | — | — | — |"]
    for name, m in models.items():
        lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                     f"{_share(m['right'], m['passages'])} | {_share(m['exact'], m['passages'])} | "
                     f"{m['turns_found']} of {m['turns']} | "
                     f"{m['turns_false']} of {m['passages'] - m['turns']} | {m['dropped']} | "
                     f"{m['unreadable']} of {m['passages']} |")
    return "\n".join(lines)


def _tone_md(tone: Dict[str, Any]) -> List[str]:
    s, models = tone["scan"], tone.get("models", {})
    md = ["## Tone (C.8)",
          "",
          f"`benchmark/characters/tone.json`: {s['passages']} short passages written for the test,",
          "each marked with the tone a reader meets (and a second where there is one), five",
          "with a planted turn. **Tone right** is the marked tone, its second, or one of the",
          "marked tone's family (tense, ominous and eerie; melancholy, wistful and bleak; warm",
          "and tender; playful, wry and comic); **the same tone** is the marked one exactly.",
          "A turn is found when a SHIFT is within one paragraph of the planted one. The",
          "session wrote the passages knowing the scan's word lists, so its figure is likely",
          "generous. The scan is shown in the app at two in five or better (T6).",
          "",
          tone_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['passages']} passages"
                  f"{', the compact prompt (an on-device model: no ALSO, one SET BY)' if m.get('compact') else ''}; "
                  f"{m['set_by']} SET BY quotes kept. Missed: "
                  f"{'; '.join(m.get('misses') or []) or 'none'}.")
    md.append(f"- Scan: scored {s.get('date', '')}. Missed: "
              f"{'; '.join(s.get('misses') or []) or 'none'}.")
    md.append("")
    return md


# ── Who knows what (C.9) ───────────────────────────────────────────────

def load_knows(folder: Path = KNOWS_BENCH) -> Dict[str, Any]:
    return {"projects": [json.loads(f.read_text(encoding="utf-8"))
                         for f in sorted(folder.glob("*.json"))]}


def _knows_material(d: Dict[str, Any]):
    """(project, last chapter, its text, the facts annotated, the characters
    named in it), built in memory as the app would have them (nothing is
    saved anywhere)."""
    from src.ai import character_prompts as cp
    from src.ai import who_knows as wk
    from src.models.project import Chapter, Character, Manuscript, StoryMemoryEntry, WriterProject
    p = WriterProject(name=d["id"], manuscript=Manuscript(title=d["id"]))
    p.manuscript.chapters = [Chapter(id=f"k{n}", number=n, title=c["title"], content=c["text"])
                             for n, c in enumerate(d["chapters"], 1)]
    p.characters = [Character(id=f"p{i}", name=c["name"], character_type=c.get("type", "minor"),
                              notes=c.get("notes", "")) for i, c in enumerate(d["characters"])]
    p.story_memory = [StoryMemoryEntry(text=t) for t in d.get("notes", [])]
    chapter = p.manuscript.chapters[-1]
    raw = [{"subject": f["subject"], "fact": f["fact"], "quote": f["quote"],
            "chapter_id": f"k{f['chapter']}", "chapter": d["chapters"][f["chapter"] - 1]["title"]}
           for f in d["facts"]]
    facts = wk.annotate(p, raw, chapter, chapter.content)
    here = cp.named_in(chapter.content, p.characters)
    return p, chapter, chapter.content, facts, here


def _too_soon(rows: Dict[str, Any], d: Dict[str, Any], text: str, notes: List[Dict[str, Any]]):
    """Count the planted lines found and the notes where none was planted."""
    planted = []
    for t in d["too_soon"]:
        at = text.find(t["quote"])
        planted.append((t["speaker"], at, at + len(t["quote"])))
    rows["planted"] += len(planted)
    hit = set()
    for n in notes:
        match = next((i for i, (who, a, b) in enumerate(planted)
                      if n.get("start", -1) < b and a < n.get("end", -1)
                      and (not n.get("name") or n["name"] == who)), None)
        if match is None:
            rows["false"] += 1
            rows["misses"].append(f"{d['id']}: a note on “{n.get('quote', '')[:50]}”")
        else:
            hit.add(match)
    rows["found"] += len(hit)
    for i, (who, a, b) in enumerate(planted):
        if i not in hit:
            rows["misses"].append(f"{d['id']}: missed {who}'s “{text[a:b][:50]}”")


def score_knows_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The plain tier's lists and the scan's Speaks of it, each last chapter
    read as the app reads it."""
    from src.ai import who_knows as wk
    data = data or load_knows()
    rows: Dict[str, Any] = {"projects": 0, "knows": 0, "knows_right": 0, "doesnt": 0,
                            "doesnt_right": 0, "planted": 0, "found": 0, "false": 0,
                            "misses": []}
    for d in data["projects"]:
        p, chapter, text, facts, here = _knows_material(d)
        rows["projects"] += 1
        names = [c.name for c in here]
        people = {x["name"]: x for x in wk.people_lists(p, chapter, text, facts, names)}
        for name, mark in d["marks"].items():
            got = people.get(name) or {"may": [], "told": [], "wasnt": []}
            for fi in mark["knows"]:
                rows["knows"] += 1
                rows["knows_right"] += int(fi in got["may"] or fi in got["told"])
            for fi in mark["doesnt"]:
                rows["doesnt"] += 1
                rows["doesnt_right"] += int(fi not in got["may"] and fi not in got["told"])
        _too_soon(rows, d, text, wk.speaks(p, chapter, text, facts, names))
    return rows


def score_knows_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                      compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures, each last chapter asked as the Tests tab asks it."""
    from src.ai import character_prompts as cp
    from src.ai import who_knows as wk
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_knows()
    compact = is_local_llm(llm) if compact is None else compact
    rows: Dict[str, Any] = {"projects": 0, "knows": 0, "knows_right": 0, "doesnt": 0,
                            "doesnt_right": 0, "planted": 0, "found": 0, "false": 0,
                            "assumes": 0, "dropped": 0, "unmatched": 0, "unreadable": 0,
                            "compact": compact, "misses": []}
    started = time.monotonic()
    for i, d in enumerate(data["projects"], 1):
        if progress:
            progress(f"{i}/{len(data['projects'])} {d['id']}")
        p, chapter, text, facts, here = _knows_material(d)
        rows["projects"] += 1
        try:
            got = wk.read(llm, p, chapter, text, here, facts, compact)
        except Exception as e:                      # one failure is counted, not fatal
            if not isinstance(e, cp.Unreadable):
                print(f"  {d['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            for mark in d["marks"].values():
                rows["knows"] += len(mark["knows"])
                rows["doesnt"] += len(mark["doesnt"])
            rows["planted"] += len(d["too_soon"])
            continue
        rows["dropped"] += got["dropped"]
        rows["unmatched"] += got["unmatched"]
        people = {c["name"]: c for c in got["characters"]}
        for name, mark in d["marks"].items():
            c = people.get(name) or {"knows": [], "doesnt": [], "assumes": []}
            knows = {k["fi"] for k in c["knows"]}
            doesnt = {k["fi"] for k in c["doesnt"]}
            rows["assumes"] += len(c["assumes"])
            for fi in mark["knows"]:
                rows["knows"] += 1
                rows["knows_right"] += int(fi in knows)
            for fi in mark["doesnt"]:
                rows["doesnt"] += 1
                rows["doesnt_right"] += int(fi in doesnt)
        notes = [dict(t, name=c["name"]) for c in got["characters"] for t in c["too_soon"]]
        _too_soon(rows, d, text, notes)
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def knows_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = ["| Reading | Knows right | Doesn't know right | Too soon found | False too soon | "
             "Unreadable |",
             "|---|---|---|---|---|---|",
             f"| No model (May know · Wasn't there; the scan) | "
             f"{_share(scan['knows_right'], scan['knows'])} | "
             f"{_share(scan['doesnt_right'], scan['doesnt'])} | "
             f"{scan['found']} of {scan['planted']} | {scan['false']} | — |"]
    for name, m in models.items():
        lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                     f"{_share(m['knows_right'], m['knows'])} | "
                     f"{_share(m['doesnt_right'], m['doesnt'])} | "
                     f"{m['found']} of {m['planted']} | {m['false']} | "
                     f"{m['unreadable']} of {m['projects']} |")
    return "\n".join(lines)


def _knows_md(knows: Dict[str, Any]) -> List[str]:
    s, models = knows["scan"], knows.get("models", {})
    md = ["## Who knows what (C.9)",
          "",
          f"`benchmark/characters/knows/`: {s['projects']} short sample projects of four",
          "chapters written for the test, each with the facts the style sheet would hold, the",
          "writer's story-memory notes, each character's knowledge at the last chapter marked",
          "fact by fact, and two planted lines there that speak of a fact too soon (one in the",
          "fact's own words, one in other words). Without a model, **knows right** is a",
          "marked fact under May know (they were there) or Told (your notes say so), and",
          "**doesn't know right** a marked fact under neither; a model's are its KNOWS and",
          "DOESN'T KNOW lines naming the fact. The session wrote the projects knowing how the",
          "scan reads a line, so its figure is likely generous. Speaks of it is shown in the",
          "app at two in five or better (T6).",
          "",
          knows_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['projects']} chapters"
                  f"{', the compact prompt (an on-device model: 3 cards, 12 facts, no IRONY)' if m.get('compact') else ''}; "
                  f"{m['assumes']} assumptions, {m['dropped']} quotes dropped, "
                  f"{m['unmatched']} facts not in the list dropped. Missed: "
                  f"{'; '.join(m.get('misses') or []) or 'none'}.")
    md.append(f"- No model: counted {s.get('date', '')}. Missed: "
              f"{'; '.join(s.get('misses') or []) or 'none'}.")
    md.append("")
    return md


# ── Senses (C.11) ──────────────────────────────────────────────────────

FIVE = ("sight", "sound", "smell", "taste", "touch")


def load_senses(path: Path = SENSES_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def senses_marks(p: Dict[str, Any], hits: List[Any]) -> List[Optional[Dict[str, Any]]]:
    """Each scan word's mark (by the word and its occurrence), or None."""
    listed = [m for m in p["marks"] if m.get("listed", True)]
    seen: Dict[str, int] = {}
    out: List[Optional[Dict[str, Any]]] = []
    for h in hits:
        w = h.word.lower()
        seen[w] = seen.get(w, 0) + 1
        same = [m for m in listed if m["word"].lower() == w]
        pick = [m for m in same if m.get("n", 0) == seen[w]] or \
            ([same[seen[w] - 1]] if len(same) >= seen[w] and not any(m.get("n") for m in same)
             else [])
        out.append(pick[0] if pick else None)
    return out


def score_senses_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The scan's figures: of the words it counts, how many are the sense it
    says (**right**, of **counted**); of the sense words marked (listed or
    not), how many it counts as that sense (**found**, of **marked**)."""
    from src.ai import senses as sn
    data = data or load_senses()
    rows: Dict[str, Any] = {"passages": 0, "counted": 0, "right": 0, "marked": 0, "found": 0,
                            "figures": 0, "unmarked": 0, "misses": []}
    for p in data["passages"]:
        rows["passages"] += 1
        hits = sn.scan(p["text"])["hits"]
        marks = senses_marks(p, hits)
        rows["marked"] += sum(1 for m in p["marks"] if m["sense"] in FIVE)
        rows["figures"] += sum(1 for m in p["marks"] if m["sense"] not in FIVE)
        for h, m in zip(hits, marks):
            rows["counted"] += 1
            if m is None:
                rows["unmarked"] += 1
                rows["misses"].append(f"{p['id']}: {h.word} (not marked)")
            elif m["sense"] == h.sense:
                rows["right"] += 1
                rows["found"] += 1
            else:
                rows["misses"].append(f"{p['id']}: {h.word} as {h.sense} ({m['sense']})")
    return rows


def score_senses_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                       compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures, each passage asked as the Tests tab asks it: the
    figures of speech (and other meanings) it takes out, the real senses it
    keeps, and the words it counts that are the sense it gives."""
    from src.ai import character_prompts as cp
    from src.ai import senses as sn
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_senses()
    compact = is_local_llm(llm) if compact is None else compact
    rows: Dict[str, Any] = {"passages": 0, "counted": 0, "right": 0, "figures": 0,
                            "figures_out": 0, "real": 0, "real_kept": 0, "unsent": 0,
                            "unreadable": 0, "compact": compact, "misses": []}
    started = time.monotonic()
    for i, p in enumerate(data["passages"], 1):
        if progress:
            progress(f"{i}/{len(data['passages'])} {p['id']}")
        rows["passages"] += 1
        try:
            got = sn.read(llm, p["text"], compact)
        except Exception as e:                      # one failure is counted, not fatal
            if not isinstance(e, cp.Unreadable):
                print(f"  {p['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            continue
        rows["unsent"] += got["unsent"]
        marks = senses_marks(p, got["hits"])
        for n, (h, m) in enumerate(zip(got["hits"], marks)):
            said = got["sorts"].get(n, h.sense)
            real = m is not None and m["sense"] in FIVE
            if real:
                rows["real"] += 1
                rows["real_kept"] += int(said != sn.FIGURE)
            else:
                rows["figures"] += 1
                rows["figures_out"] += int(said == sn.FIGURE)
            if said != sn.FIGURE:
                rows["counted"] += 1
                if real and m["sense"] == said:
                    rows["right"] += 1
                else:
                    rows["misses"].append(f"{p['id']}: {h.word} as {said} "
                                          f"({m['sense'] if m else 'not marked'})")
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def senses_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = ["| Reading | Words counted that are that sense | Sense words found | "
             "Figures and other meanings taken out | Real senses kept | Unreadable |",
             "|---|---|---|---|---|---|",
             f"| Scan (no model) | {_share(scan['right'], scan['counted'])} | "
             f"{_share(scan['found'], scan['marked'])} | 0 of {scan['figures']} | — | — |"]
    for name, m in models.items():
        lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                     f"{_share(m['right'], m['counted'])} | — | "
                     f"{_share(m['figures_out'], m['figures'])} | "
                     f"{_share(m['real_kept'], m['real'])} | "
                     f"{m['unreadable']} of {m['passages']} |")
    return "\n".join(lines)


def _senses_md(senses: Dict[str, Any]) -> List[str]:
    s, models = senses["scan"], senses.get("models", {})
    md = ["## Senses (C.11)",
          "",
          f"`benchmark/characters/senses.json`: {s['passages']} short passages written for the",
          "test, every word the scan counts marked with the sense it really is, \"figure\" for a",
          "figure of speech (\"a cold stare\", \"saw his point\") or \"none\" for another meaning",
          "(\"heard the news\"), and sense words the lists do not hold marked too. The lists",
          "are P.2b's (the Sensory detail check's). **Words counted that are that sense** is",
          "the share of the counted words that are right; **sense words found** is the share",
          "of the marked sense words the scan counts as that sense. The session wrote the",
          "passages knowing the lists, so the scan's figures are likely generous. The scan is",
          "shown in the app at two in five or better (T6).",
          "",
          senses_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['passages']} passages"
                  f"{', the compact prompt (an on-device model: at most 20 words a passage)' if m.get('compact') else ''}; "
                  f"{m.get('unsent', 0)} words not sent. Wrong: "
                  f"{'; '.join(m.get('misses') or []) or 'none'}.")
    md.append(f"- Scan: scored {s.get('date', '')}. Wrong: "
              f"{'; '.join(s.get('misses') or []) or 'none'}.")
    md.append("")
    return md


# ── Check against the facts (C.14) ─────────────────────────────────────

def load_facts(path: Path = FACTS_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _facts_material(p: Dict[str, Any]):
    """(passage, the facts as the app gives them: the earlier chapters' and
    the pages', the characters, their names)."""
    from src.ai import character_prompts as cp
    from src.ai import facts_check as fc
    from src.models.project import Character
    chars = [Character(id=f"c{i}", name=c["name"], character_type="major",
                       physical_description=c.get("physical_description", ""),
                       backstory=c.get("backstory", ""))
             for i, c in enumerate(p["characters"])]
    named = cp.named_in(p["passage"], chars)
    facts = [dict(f, label=f"chapter {f.get('chapter', 1)}",
                  text=f"{f['subject']}: {f['fact']}", chapter_id=f"ch{f.get('chapter', 1)}",
                  timeline=f["subject"].lower() == "timeline")
             for f in p["facts"]]
    facts += fc.page_facts(named)
    return cp.Passage(p["passage"], 0, False, p["id"]), facts, named, [c.name for c in chars]


def _planted_spans(p: Dict[str, Any], kind: str = ""):
    out = []
    for m in p["planted"]:
        if kind and m["kind"] != kind:
            continue
        at = p["passage"].find(m["words"])
        if at >= 0:
            out.append((at, at + len(m["words"]), m))
    return out


def _hits(spans, a: int, b: int):
    return [m for s, e, m in spans if s < b and a < e]


def score_facts_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The two scans' figures. **Touches a fact**: planted contradictions of a
    recorded fact whose sentence the scan sets beside a fact (``found`` of
    ``planted``), and every touch it gives (``touches``). **Differs from their
    page**: planted page differences found with the right name (``found`` of
    ``planted``), and notes where none was planted or naming the wrong one
    (``false``)."""
    from src.ai import facts_check as fc
    data = data or load_facts()
    t = {"found": 0, "planted": 0, "touches": 0, "passages": 0, "misses": []}
    g = {"found": 0, "planted": 0, "false": 0, "passages": 0, "misses": []}
    for p in data["passages"]:
        t["passages"] += 1
        g["passages"] += 1
        passage, facts, named, names = _facts_material(p)
        touch = fc.touches(passage.text, facts, names)
        t["touches"] += len(touch)
        spans = _planted_spans(p, "touch")
        t["planted"] += len(spans)
        for s, e, m in spans:
            if any(x["start"] < e and s < x["end"] for x in touch):
                t["found"] += 1
            else:
                t["misses"].append(f"{p['id']}: missed “{m['words'][:50]}”")
        spans = _planted_spans(p, "page")
        g["planted"] += len(spans)
        got = fc.page_differs(passage.text, named)
        hit = set()
        for d in got:
            ms = [m for m in _hits(spans, d["start"], d["end"]) if m.get("name") == d["name"]]
            if ms:
                hit.update(id(m) for m in ms)
            else:
                g["false"] += 1
                g["misses"].append(f"{p['id']}: false “{fc.differs_line(d)}”")
        for s, e, m in spans:
            if id(m) in hit:
                g["found"] += 1
            else:
                g["misses"].append(f"{p['id']}: missed “{m['words']}” ({m.get('name')})")
    return {"touch": t, "page": g}


def score_facts_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                      compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures, each passage asked as the Tests tab asks it (prompt
    16 through ``facts_check.ask``): planted places an AGAINST quotes
    (``found`` of ``planted``), AGAINST lines elsewhere (``false``), those on
    the passages with nothing planted (``clean_false`` of ``clean``), NEW
    lines, quotes dropped, fact numbers not listed, unreadable answers."""
    from src.ai import character_prompts as cp
    from src.ai import facts_check as fc
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_facts()
    compact = is_local_llm(llm) if compact is None else compact
    rows: Dict[str, Any] = {"passages": 0, "planted": 0, "found": 0, "false": 0, "clean": 0,
                            "clean_false": 0, "new": 0, "dropped": 0, "unmatched": 0,
                            "unreadable": 0, "compact": compact, "misses": []}
    started = time.monotonic()
    for i, p in enumerate(data["passages"], 1):
        if progress:
            progress(f"{i}/{len(data['passages'])} {p['id']}")
        rows["passages"] += 1
        passage, facts, _named, names = _facts_material(p)
        spans = _planted_spans(p)
        rows["planted"] += len(spans)
        rows["clean"] += int(not spans)
        try:
            got = fc.ask(llm, passage, facts, names, compact)
        except Exception as e:                       # one failure is counted, not fatal
            if not isinstance(e, cp.Unreadable):
                print(f"  {p['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            continue
        rows["new"] += len(got["new"])
        rows["dropped"] += got["dropped"]
        rows["unmatched"] += got["unmatched"]
        hit = set()
        for a in got["against"]:
            ms = _hits(spans, a["start"], a["end"])
            if ms:
                hit.update(id(m) for m in ms)
            else:
                rows["false"] += 1
                rows["clean_false"] += int(not spans)
                rows["misses"].append(f"{p['id']}: false “{a['quote'][:50]}”")
        for s, e, m in spans:
            if id(m) in hit:
                rows["found"] += 1
            else:
                rows["misses"].append(f"{p['id']}: missed “{m['words'][:50]}”")
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def facts_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    t, g = scan["touch"], scan["page"]
    lines = ["| Reading | Planted found | Notes elsewhere | On clean passages | NEW lines | "
             "Dropped | Unreadable |",
             "|---|---|---|---|---|---|---|",
             f"| Scan: touches a fact | {_share(t['found'], t['planted'])} | "
             f"{t['touches']} touches in all (where to look, not a fault) | — | — | — | — |",
             f"| Scan: differs from their page | {_share(g['found'], g['planted'])} | "
             f"{g['false']} | — | — | — | — |"]
    for name, m in models.items():
        lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                     f"{_share(m['found'], m['planted'])} | {m['false']} | "
                     f"{m['clean_false']} on {m['clean']} | {m['new']} | "
                     f"{m['dropped']} (+{m['unmatched']} not listed) | "
                     f"{m['unreadable']} of {m['passages']} |")
    return "\n".join(lines)


def _facts_md(facts: Dict[str, Any]) -> List[str]:
    s, models = facts["scan"], facts.get("models", {})
    n = s["touch"]["passages"]
    md = ["## Check against the facts (C.14)",
          "",
          f"`benchmark/characters/facts.json`: {n} short passages. Fifteen are",
          "`benchmark/story/cases.json`'s (the last chapter as the passage), with the facts the",
          "style sheet would record from the chapters before it written by hand and some",
          "character pages; the rest were written for this test (colours, ages and heights",
          "that differ from a page, and facts told differently). **Planted found**: for the",
          "touch scan, a planted contradiction whose sentence it sets beside a fact; for the",
          "page scan, a planted difference noted with the right name; for a model, a planted",
          "place an AGAINST quotes. The session wrote the passages and the facts knowing how",
          "the scans read, so their figures are likely generous. Each scan is shown in the app",
          "at two in five or better (T6).",
          "",
          facts_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['passages']} passages"
                  f"{', the compact prompt (an on-device model: 12 facts, no NEW lines)' if m.get('compact') else ''}. "
                  f"{'; '.join(m.get('misses') or []) or 'Nothing missed or false'}.")
    for part in ("touch", "page"):
        md.append(f"- Scan ({'touches a fact' if part == 'touch' else 'differs from their page'}): "
                  f"scored {s.get('date', '')}. "
                  f"{'; '.join(s[part].get('misses') or []) or 'Nothing missed or false'}.")
    md.append("")
    return md


# ── Whose narration? (C.12) ────────────────────────────────────────────
#
# Published novels told by more than one narrator, split where the book
# itself says who tells each part (the answer key). Each chapter is kept to
# its first NARR_CHAPTER_WORDS words and each narrator to NARR_CHAPTERS
# chapters spread through the book, so the file stays small.

NARR_BOOKS = {
    # book: (narrators' names, [(narrator, first chapter heading's line pattern, how
    # many chapters)] in reading order); see _narration_parts.
    "tenant-wildfell-hall": ["Gilbert Markham", "Helen Huntingdon"],
    "moonstone": ["Gabriel Betteredge", "Drusilla Clack", "Mathew Bruff", "Franklin Blake",
                  "Ezra Jennings"],
}
NARR_CHAPTER_WORDS = 1200
NARR_CHAPTERS = 10
NARR_PER_BOOK = 24                 # passages scored per book (the app takes 8)
_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def _roman(s: str) -> int:
    n = 0
    for a, b in zip(s, s[1:] + " "):
        v = _ROMAN.get(a, 0)
        n += -v if _ROMAN.get(b, 0) > v else v
    return n


def _chapters_in(text: str) -> List[Tuple[int, str]]:
    """[(chapter number, its text)] split at "CHAPTER <roman>" lines."""
    parts = re.split(r"(?m)^\s*CHAPTER\s+([IVXLC]+)\.?\s*$", text)
    return [(_roman(parts[i]), parts[i + 1]) for i in range(1, len(parts) - 1, 2)]


def _narration_parts(book: str, body: str) -> List[Tuple[str, str]]:
    """[(narrator, chapter text)] in reading order, from the book's own
    headings."""
    names = NARR_BOOKS[book]
    out: List[Tuple[str, str]] = []
    if book == "tenant-wildfell-hall":
        for n, t in _chapters_in(body):
            out.append((names[1] if 16 <= n <= 44 else names[0], t))
    elif book == "moonstone":
        start = body.find("\nFIRST PERIOD", body.find("\nFIRST PERIOD") + 1)
        body = body[start if start > 0 else 0:]
        cuts = [(m.start(), m.group(1)) for m in
                re.finditer(r"(?m)^(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH) NARRATIVE\.\s*$", body)]
        who = {"": names[0], "FIRST": names[1], "SECOND": names[2], "THIRD": names[3],
               "FOURTH": names[4], "FIFTH": names[3]}
        bounds = [(0, "")] + cuts
        for i, (a, label) in enumerate(bounds):
            if label == "SIXTH":
                break
            b = bounds[i + 1][0] if i + 1 < len(bounds) else len(body)
            seg = body[a:b]
            chs = _chapters_in(seg)
            if chs:
                out += [(who[label], t) for _n, t in chs]
            else:                                   # a journal: one part
                out.append((who[label], seg.split("\n", 3)[-1]))
    return out


def _first_words(paras: List[str], n: int) -> List[str]:
    out, count = [], 0
    for p in paras:
        out.append(p)
        count += len(p.split())
        if count >= n:
            break
    return out


def build_narration(corpus: Path = CORPUS) -> Dict[str, Any]:
    books = {}
    for book, names in NARR_BOOKS.items():
        path = corpus / f"gutenberg-{book}.txt"
        if not path.exists():
            print(f"  {book}: not downloaded, left out")
            continue
        body = _body(path.read_text(encoding="utf-8", errors="replace")).replace("\r\n", "\n")
        parts = _narration_parts(book, body)
        keep: List[Dict[str, Any]] = []
        for nm in names:
            mine = [(i, t) for i, (who, t) in enumerate(parts) if who == nm]
            step = max(1, -(-len(mine) // NARR_CHAPTERS))
            for i, t in mine[::step][:NARR_CHAPTERS]:
                paras = [p for p in _paragraphs(t) if not p.startswith("_") and len(p.split()) > 2]
                keep.append({"id": f"{book}-{i + 1}", "title": f"Part {i + 1}", "narrator": nm,
                             "text": "\n".join(_first_words(paras, NARR_CHAPTER_WORDS))})
        keep.sort(key=lambda c: int(c["id"].rsplit("-", 1)[1]))
        books[book] = {"names": names, "chapters": keep}
    return {"about": ("Chapters of published novels told by more than one narrator (public "
                      "domain, Project Gutenberg), each marked with its narrator as the book "
                      "itself says (The Tenant of Wildfell Hall: Gilbert's letters and Helen's "
                      "diary; The Moonstone: the narratives of Betteredge, Miss Clack, Bruff, "
                      "Franklin Blake and Ezra Jennings), each kept to its first "
                      f"{NARR_CHAPTER_WORDS} words. Made by scripts/score_character_tests.py "
                      "--test narration --build."),
            "books": books}


def load_narration(path: Path = NARRATION_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _narr_material(book: Dict[str, Any]) -> Dict[str, Any]:
    from src.ai import whose_narration as wn
    return wn.material(None, None, None, chs=[dict(c) for c in book["chapters"]],
                       n=NARR_PER_BOOK)


def _narr_rows() -> Dict[str, Any]:
    return {"books": 0, "passages": 0, "right": 0, "chance": 0.0, "unsure": 0, "unknown": 0,
            "unreadable": 0, "seconds": 0.0, "alike": [], "by_book": {}}


def _narr_add(rows: Dict[str, Any], name: str, mat: Dict[str, Any]) -> None:
    from src.ai import character_prompts as cp
    t = cp.tally(mat["rows"])
    k = max(1, len(mat["measured"] or mat["names"]))
    rows["passages"] += t["scored"]
    rows["right"] += t["right"]
    rows["unsure"] += t["unsure"]
    rows["chance"] += t["scored"] / k
    rows["alike"] += [[name] + a for a in t["alike"]]
    b = rows["by_book"].setdefault(name, {"passages": 0, "right": 0, "chance": 0.0})
    b["passages"] += t["scored"]
    b["right"] += t["right"]
    b["chance"] += t["scored"] / k


def score_narration_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The scan's figures (as ``whose_narration.plain_narration`` reads the
    manuscript, with more passages per book)."""
    from src.ai import whose_narration as wn
    data = data or load_narration()
    rows = _narr_rows()
    for name, book in data["books"].items():
        mat = _narr_material(book)
        if not mat["enough"]:
            continue
        rows["books"] += 1
        wn.scan_rows(mat)
        _narr_add(rows, name, mat)
    rows["chance"] = round(rows["chance"], 2)
    return rows


def score_narration_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                          compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures: each book's passages asked as the Tests tab asks
    them, eight at a time (five compact), with prompt 15."""
    from src.ai import character_prompts as cp
    from src.ai import prompts_narration as pn
    from src.ai import whose_narration as wn
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_narration()
    compact = is_local_llm(llm) if compact is None else compact
    rows = _narr_rows()
    rows["compact"] = compact
    size = pn.PASSAGES_COMPACT if compact else pn.PASSAGES_FULL
    started = time.monotonic()
    for name, book in data["books"].items():
        full = _narr_material(book)
        if not full["enough"]:
            continue
        rows["books"] += 1
        groups = [full["rows"][i::max(1, -(-len(full["rows"]) // size))]
                  for i in range(max(1, -(-len(full["rows"]) // size)))]
        for gi, group in enumerate(groups, 1):
            if progress:
                progress(f"{name} {gi}/{len(groups)}")
            mat = dict(full, rows=[dict(r) for r in group], here={})
            try:
                more = wn.ask(llm, mat, compact)
            except cp.Unreadable:
                rows["unreadable"] += 1
                for r in mat["rows"]:
                    r["chosen"] = ""                # counted as wrong
                more = {}
            except Exception as e:                  # one failure is counted, not fatal
                print(f"  {name}: the model failed: {e}")
                rows["unreadable"] += 1
                for r in mat["rows"]:
                    r["chosen"] = ""
                more = {}
            rows["unknown"] += more.get("unknown", 0)
            _narr_add(rows, name, mat)
    rows["chance"] = round(rows["chance"], 2)
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def narration_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = ["| Reading | Passages right | Chance | Unsure | Names not listed | Unreadable |",
             "|---|---|---|---|---|---|",
             f"| Scan (no model) | {_share(scan['right'], scan['passages'])} | "
             f"{_share(round(scan['chance']), scan['passages'])} | {scan['unsure']} | — | — |"]
    for name, m in models.items():
        lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                     f"{_share(m['right'], m['passages'])} | "
                     f"{_share(round(m['chance']), m['passages'])} | {m['unsure']} | "
                     f"{m['unknown']} | {m['unreadable']} |")
    return "\n".join(lines)


def _narration_md(narr: Dict[str, Any]) -> List[str]:
    s, models = narr["scan"], narr.get("models", {})
    md = ["## Whose narration? (C.12)",
          "",
          f"`benchmark/characters/narration.json`: chapters of {s['books']} published novels told",
          "by more than one narrator (public domain), each marked with its narrator as the",
          "book says, each kept to its first 1,200 words. Each book is read as the app reads",
          f"a manuscript, with {NARR_PER_BOOK} passages of about 120 words of narration (the dialogue",
          "and the narrators' names taken out) spread evenly through the narrators' chapters",
          "instead of the app's eight; a narrator with one chapter only is compared with but",
          "not asked about. The scan gives each passage to the narrator whose measured",
          "telling (`voice_fingerprint`) is nearest, measured from their other chapters,",
          "never the passage's own. **Chance** is one in the number of narrators compared.",
          "A model is asked eight passages at a time (five compact), with two samples of",
          "each narrator's telling (one compact) from chapters no passage came from.",
          "",
          narration_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s"
                  f"{', the compact prompt (an on-device model: 3 narrators, 5 passages, one sample each)' if m.get('compact') else ''}. "
                  "By book (right, passages, chance): "
                  + "; ".join(f"{b} {v['right']}/{v['passages']} ({v['chance']:.0f})"
                              for b, v in m.get("by_book", {}).items()) + ".")
    md.append(f"- Scan: scored {s.get('date', '')}. By book (right, passages, chance): "
              + "; ".join(f"{b} {v['right']}/{v['passages']} ({v['chance']:.0f})"
                          for b, v in s.get("by_book", {}).items()) + ".")
    md.append("")
    return md


# ── Hook and opening (C.15) ────────────────────────────────────────────
#
# Short openings written for the test, each marked by hand: the sentence
# where something first happens (or none), the sentences before it that look
# back, and whether the lines catch a reader. The scans are the Opening
# pages' own (``readiness_checks.opening``), read as ``hook_opening.scan``
# reads a passage; a model is asked prompt 17 through ``hook_opening.read``.

def load_hook(path: Path = HOOK_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _hook_passage(o: Dict[str, Any]):
    from src.ai import character_prompts as cp
    return cp.Passage(o["text"], 0, False, o["id"])


def _starts(found: str, marked: str) -> bool:
    norm = lambda t: " ".join(t.replace("“", '"').replace("”", '"').split()).lower()
    return norm(found).startswith(norm(marked)[:40])


def score_hook_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The Opening pages scans' figures on the marked openings: the first
    thing that happens placed at the marked sentence (or none found where
    none is marked), and the marked look-backs found, with the false ones."""
    from src.ai import hook_opening as ho
    data = data or load_hook()
    rows = {"openings": 0, "first": 0, "back": 0, "marked": 0, "false": 0, "misses": []}
    for o in data["openings"]:
        p = _hook_passage(o)
        got = ho.scan(None, p)
        rows["openings"] += 1
        h = got["happens"]
        said = p.text[h["start"]:h["end"]] if h else ""
        if (o["first"] is None and h is None) or (o["first"] and h and _starts(said, o["first"])):
            rows["first"] += 1
        else:
            rows["misses"].append(f"{o['id']}: first happens at "
                                  f"“{(said or 'nothing')[:40]}”, marked "
                                  f"“{(o['first'] or 'nothing')[:40]}”")
        found = [p.text[a:b] for a, b in got["back"]]
        rows["marked"] += len(o["back"])
        for m in o["back"]:
            if any(_starts(f, m) for f in found):
                rows["back"] += 1
            else:
                rows["misses"].append(f"{o['id']}: missed “{m[:40]}”")
        for f in found:
            if not any(_starts(f, m) for m in o["back"]):
                rows["false"] += 1
                rows["misses"].append(f"{o['id']}: false “{f[:40]}”")
    return rows


def score_hook_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                     compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """A model's figures: the hook right (it names one where the opening is
    marked as catching a reader, HOOK: NONE where not), a low pull (2 or
    less) where no hook is marked, and quotes kept."""
    from src.ai import character_prompts as cp
    from src.ai import hook_opening as ho
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_hook()
    compact = is_local_llm(llm) if compact is None else compact
    rows = {"openings": 0, "hook_right": 0, "hooked": 0, "unhooked": 0, "low_right": 0,
            "low": 0, "pulls": [], "quotes": 0, "dropped": 0, "unreadable": 0,
            "compact": compact, "seconds": 0.0, "misses": []}
    started = time.monotonic()
    for o in data["openings"]:
        if progress:
            progress(o["id"])
        rows["openings"] += 1
        rows["hooked" if o["hook"] else "unhooked"] += 1
        p = _hook_passage(o)
        try:
            got = ho.read(llm, p, False, compact)
        except cp.Unreadable:
            rows["unreadable"] += 1
            rows["misses"].append(f"{o['id']}: unreadable")
            continue
        except Exception as e:                      # one failure is counted, not fatal
            print(f"  {o['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            continue
        catches = got["hook"] is not None and not got["hook_none"]
        if catches == bool(o["hook"]):
            rows["hook_right"] += 1
        else:
            rows["misses"].append(f"{o['id']}: hook {'found' if catches else 'NONE'}, marked "
                                  f"{'a hook' if o['hook'] else 'none'}")
        pull = got["pull"]
        rows["pulls"].append([o["id"], pull])
        if pull is not None and pull <= 2:
            rows["low"] += 1
            if not o["hook"]:
                rows["low_right"] += 1
        rows["quotes"] += sum(1 for k in ("hook", "waiting") if got.get(k))
        rows["dropped"] += got["dropped"]
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def hook_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = ["| Reading | First thing that happens placed | Look-backs found | False look-backs |",
             "|---|---|---|---|",
             f"| Scan (no model) | {_share(scan['first'], scan['openings'])} | "
             f"{_share(scan['back'], scan['marked'])} | {scan['false']} |"]
    if models:
        lines += ["", "| Model | Hook right | Low pull where no hook is marked | Low pulls | "
                      "Quotes kept | Unreadable |",
                  "|---|---|---|---|---|---|"]
        for name, m in models.items():
            kept = m["quotes"]
            lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                         f"{_share(m['hook_right'], m['openings'])} | "
                         f"{_share(m['low_right'], m['unhooked'])} | {m['low']} | "
                         f"{_share(kept, kept + m['dropped'])} | {m['unreadable']} |")
    return "\n".join(lines)


def _hook_md(hook: Dict[str, Any]) -> List[str]:
    s, models = hook["scan"], hook.get("models", {})
    md = ["## Hook and opening (C.15)",
          "",
          f"`benchmark/characters/hook.json`: {s['openings']} short openings written for this",
          "test (fourteen of fiction, two news stories), each marked by hand: the sentence",
          "where something first happens (a line of dialogue, or an action that moves the",
          "scene; none where nothing does), the sentences before it that look back, and",
          "whether the lines catch a reader. The scans are the Opening pages' own (Words",
          "before something happens, Backstory up front), read on each opening as the Tests",
          "tab reads a passage. The session knew their rules while writing the openings, so",
          "their figure is likely generous. A model is asked prompt 17 on each opening",
          "(no ENDING: none of them ends a chapter). **Hook right**: it quotes a hook where",
          "the opening is marked as catching a reader, and says HOOK: NONE where not. Each",
          "scan is shown in the app at two in five or better (T6).",
          "",
          hook_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['openings']} openings"
                  f"{', the compact prompt (an on-device model: no PROMISES)' if m.get('compact') else ''}. "
                  f"{'; '.join(m.get('misses') or []) or 'Nothing missed'}.")
    md.append(f"- Scan: scored {s.get('date', '')}. "
              f"{'; '.join(s.get('misses') or []) or 'Nothing missed or false'}.")
    md.append("")
    return md


# ── C.16: Pacing and tension ───────────────────────────────────────────
# The measures are counts (``pacing_analyzer``), not a judgement: nothing to
# score. A model's tension per paragraph is read twice on the same passages
# (the Tone benchmark's 25, whose moods run from calm to dread) and its two
# readings compared, as 7.2 proved the tension curve repeatable before it was
# drawn (``scene_tension.agreement``: 80% within one point and a weighted
# kappa of 0.6 or more).

def score_pace_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The measures on the passages (no figure to earn: T6 binds a scan that
    judges, and these only count)."""
    from src.ai import passage_pace as pp
    data = data or load_tone()
    rows = {"passages": 0, "paragraphs": 0, "words": 0}
    for p in data["passages"]:
        got = pp.measures(None, p["text"])
        rows["passages"] += 1
        rows["paragraphs"] += got["paragraphs"] if got else 0
        rows["words"] += got["words"] if got else 0
    return rows


def score_pace_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                     compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """Prompt 18 twice on each passage: readable answers, one tension per
    paragraph, how well the two readings agree, quotes kept, and how often
    each note (a lull, flat and low) is given."""
    from src.ai import character_prompts as cp
    from src.ai import passage_pace as pp
    from src.ai import prompts_pace as ppr
    from src.ai import scene_tension
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_tone()
    compact = is_local_llm(llm) if compact is None else compact
    rows = {"passages": 0, "paragraphs": 0, "rated": 0, "unreadable": 0, "quotes": 0,
            "dropped": 0, "lulls": 0, "flat": 0, "values": {}, "first": [], "second": [],
            "compact": compact, "seconds": 0.0, "misses": []}
    started = time.monotonic()
    for p in data["passages"]:
        if progress:
            progress(p["id"])
        rows["passages"] += 1
        passage = _tone_passage(p)
        rows["paragraphs"] += len(passage.paragraphs)
        runs = []
        for _ in range(2):
            try:
                runs.append(pp.read(llm, passage, compact))
            except cp.Unreadable:
                rows["unreadable"] += 1
                rows["misses"].append(f"{p['id']}: unreadable")
                runs.append(None)
            except Exception as e:                  # one failure is counted, not fatal
                print(f"  {p['id']}: the model failed: {e}")
                rows["unreadable"] += 1
                runs.append(None)
        got = runs[0]
        if got is not None:
            rows["rated"] += sum(1 for v in got["tension"] if v is not None)
            rows["quotes"] += (1 if got["peak"] else 0) + len(got["lulls"])
            rows["dropped"] += got["dropped"]
            rows["lulls"] += len(got["lulls"])
            rows["flat"] += 1 if ppr.flat_and_low(got) else 0
            for v in got["tension"]:
                if v is not None:
                    rows["values"][str(v)] = rows["values"].get(str(v), 0) + 1
        if runs[0] is not None and runs[1] is not None:
            rows["first"] += runs[0]["tension"]
            rows["second"] += runs[1]["tension"]
    agree = scene_tension.agreement(rows["first"], rows["second"])
    rows["agreement"] = {k: (round(v, 3) if isinstance(v, float) and v == v else v)
                         for k, v in agree.items()}
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def pace_meets(m: Dict[str, Any]) -> bool:
    """7.2's bar for the tension curve: 80% within one point, kappa 0.6."""
    a = m.get("agreement") or {}
    kappa = a.get("kappa")
    return bool(a.get("n")) and a.get("within_one", 0) >= 0.8 and \
        isinstance(kappa, float) and kappa == kappa and kappa >= 0.6


def pace_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    lines = [f"Measured, not scored: {scan['passages']} passages, {scan['paragraphs']} "
             f"paragraphs, {scan['words']:,} words."]
    if models:
        lines += ["", "| Model | Paragraphs rated | Two readings: exact | within one | "
                      "weighted kappa | Quotes kept | Lulls | Flat and low | Unreadable |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for name, m in models.items():
            a = m.get("agreement") or {}
            kappa = a.get("kappa")
            k = f"{kappa:.2f}" if isinstance(kappa, float) and kappa == kappa else "–"
            kept = m["quotes"]
            lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                         f"{_share(m['rated'], m['paragraphs'])} | "
                         f"{a.get('exact', 0) * 100:.0f}% of {a.get('n', 0)} | "
                         f"{a.get('within_one', 0) * 100:.0f}% | {k} | "
                         f"{_share(kept, kept + m['dropped'])} | {m['lulls']} | {m['flat']} | "
                         f"{m['unreadable']} |")
    return "\n".join(lines)


def _pace_md(pace: Dict[str, Any]) -> List[str]:
    s, models = pace["scan"], pace.get("models", {})
    md = ["## Pacing and tension (C.16)",
          "",
          "The measures (sentence and paragraph length, the share of dialogue) are the",
          "Critique's own counts (`pacing_analyzer`), shown beside the chapter's and the",
          "manuscript's: nothing to score. A model's tension per paragraph (prompt 18, on the",
          "tension curve's 1 to 5) has no marked answer here, so it is read **twice** on the",
          f"Tone benchmark's {s['passages']} passages (`benchmark/characters/tone.json`, moods",
          "from calm to dread) and the two readings compared, as 7.2 proved the tension",
          "curve repeatable before it was drawn: 80% of ratings within one point and a",
          "weighted kappa of 0.6 or more. Its notes (each lull, a flat and low passage) stay",
          "notes, scored from your answers (M.2).",
          "",
          pace_table(s, models),
          ""]
    for name, m in models.items():
        values = ", ".join(f"{k}: {v}" for k, v in sorted((m.get("values") or {}).items()))
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for two "
                  f"readings of {m['passages']} passages"
                  f"{', the compact prompt (an on-device model)' if m.get('compact') else ''}; "
                  f"its first reading's tensions {values or 'none'}; "
                  f"{'meets' if pace_meets(m) else 'does not meet'} 7.2's bar. "
                  f"{'; '.join(m.get('misses') or []) or 'Every answer read'}.")
    md.append("")
    return md

# ── C.17: Reader engagement ────────────────────────────────────────────
# ``benchmark/characters/engage.json``: short passages written for it, each
# paragraph marked as an ordinary reader reads it ("drift" where attention
# drifts or a reader would skim, "held" otherwise). The scan's three parts are
# scored on their own (T6: a part is shown at two in five): the paragraphs each
# names, how many of those are marked drifts, and the marked drifts it finds.

def load_engage(path: Path = ENGAGE_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _engage_passage(p: Dict[str, Any]):
    from src.ai import character_prompts as cp
    return cp.Passage("\n".join(q["text"] for q in p["paragraphs"]), 0, False, p["id"])


def score_engage_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Each part of the scan: paragraphs named, named right (marked drift),
    marked drifts found; and all the parts together (``together``: the drifts
    found by the parts that are shown)."""
    from src.ai import prompts_engage as pe
    from src.ai import reader_engagement as re_
    data = data or load_engage()
    rows: Dict[str, Any] = {"passages": 0, "paragraphs": 0, "marked": 0, "misses": []}
    named_by: Dict[str, set] = {part: set() for part in pe.PARTS}
    drifts = set()
    for p in data["passages"]:
        rows["passages"] += 1
        passage = _engage_passage(p)
        marks = [q["mark"] for q in p["paragraphs"]]
        rows["paragraphs"] += len(marks)
        for n, m in enumerate(marks, 1):
            if m == "drift":
                drifts.add((p["id"], n))
        for d in re_.scan(None, passage):
            named_by[d["reason"]].add((p["id"], d["para"]))
    rows["marked"] = len(drifts)
    for part in pe.PARTS:
        got = named_by[part]
        rows[part] = {"named": len(got), "right": len(got & drifts)}
        for pid, n in sorted(got - drifts):
            rows["misses"].append(f"{pid} paragraph {n}: {part} named, marked held")
    shown = {x for part in pe.PARTS if _part_ok(rows[part]) for x in named_by[part]}
    rows["together"] = len(shown & drifts)
    for pid, n in sorted(drifts - shown):
        rows["misses"].append(f"{pid} paragraph {n}: a marked drift not named")
    return rows


def _part_ok(part: Dict[str, int]) -> bool:
    from src.ai import character_prompts as cp
    return part["named"] > 0 and part["right"] >= cp.SHOW_AT * part["named"]


def score_engage_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                       compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """Prompt 19 on each passage: paragraphs marked; a marked drift called
    DRIFTED or SKIMMED, a held one HELD; each LOST ME on a marked drift or
    not; the pulls; quotes kept."""
    from src.ai import character_prompts as cp
    from src.ai import reader_engagement as re_
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_engage()
    compact = is_local_llm(llm) if compact is None else compact
    rows = {"passages": 0, "paragraphs": 0, "marked_read": 0, "drifts": 0, "drift_right": 0,
            "helds": 0, "held_right": 0, "lost": 0, "lost_right": 0, "pulls": [], "quotes": 0,
            "dropped": 0, "unreadable": 0, "compact": compact, "seconds": 0.0, "misses": []}
    started = time.monotonic()
    for p in data["passages"]:
        if progress:
            progress(p["id"])
        rows["passages"] += 1
        passage = _engage_passage(p)
        marks = [q["mark"] for q in p["paragraphs"]]
        rows["paragraphs"] += len(marks)
        try:
            got = re_.read(llm, passage, compact)
        except cp.Unreadable:
            rows["unreadable"] += 1
            rows["misses"].append(f"{p['id']}: unreadable")
            continue
        except Exception as e:                      # one failure is counted, not fatal
            print(f"  {p['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            continue
        for n, (want, said) in enumerate(zip(marks, got["marks"]), 1):
            if said is None:
                continue
            rows["marked_read"] += 1
            if want == "drift":
                rows["drifts"] += 1
                if said in ("drifted", "skimmed"):
                    rows["drift_right"] += 1
                else:
                    rows["misses"].append(f"{p['id']} paragraph {n}: held, marked drift")
            else:
                rows["helds"] += 1
                if said == "held":
                    rows["held_right"] += 1
                else:
                    rows["misses"].append(f"{p['id']} paragraph {n}: {said}, marked held")
        for lost in got["lost"]:
            rows["lost"] += 1
            if marks[lost["para"] - 1] == "drift":
                rows["lost_right"] += 1
        rows["pulls"].append([p["id"], got["pull"]])
        rows["quotes"] += (1 if got["best"] else 0) + len(got["lost"])
        rows["dropped"] += got["dropped"]
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def engage_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    from src.ai import prompts_engage as pe
    lines = ["| Scan part (no model) | Paragraphs named | Of those, marked drift | Shown (T6) |",
             "|---|---|---|---|"]
    for part in pe.PARTS:
        s = scan[part]
        lines.append(f"| {pe.PART_WORDS[part][:1].upper() + pe.PART_WORDS[part][1:]} | {s['named']} | "
                     f"{_share(s['right'], s['named']) if s['named'] else '–'} | "
                     f"{'yes' if _part_ok(s) else 'no'} |")
    lines.append(f"| Together (the parts shown) | | {scan['together']} of the {scan['marked']} "
                 f"marked drifts found | |")
    if models:
        lines += ["", "| Model | Paragraphs read | Drifts called drift or skim | Held called "
                      "held | LOST ME on a marked drift | Quotes kept | Unreadable |",
                  "|---|---|---|---|---|---|---|"]
        for name, m in models.items():
            kept = m["quotes"]
            lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                         f"{_share(m['marked_read'], m['paragraphs'])} | "
                         f"{_share(m['drift_right'], m['drifts'])} | "
                         f"{_share(m['held_right'], m['helds'])} | "
                         f"{_share(m['lost_right'], m['lost']) if m['lost'] else '0 given'} | "
                         f"{_share(kept, kept + m['dropped'])} | {m['unreadable']} |")
    return "\n".join(lines)


def _engage_md(engage: Dict[str, Any]) -> List[str]:
    s, models = engage["scan"], engage.get("models", {})
    md = ["## Reader engagement (C.17)",
          "",
          f"`benchmark/characters/engage.json`: {s['passages']} short passages written for this",
          f"test ({s['paragraphs']} paragraphs: fiction, and one news story), each paragraph",
          "marked by hand as an ordinary reader reads it: where attention drifts or a reader",
          f"would skim ({s['marked']} paragraphs), and where they are held. Some drifts are",
          "where no scan can see them (an explanation in a speech, a thought turned over in",
          "short sentences); some long, still paragraphs hold. The session knew the scan's",
          "rules while writing them, so its figure is likely generous. Each part of the scan",
          "is the book check's own (the Opening pages' first dialogue or action and its",
          "sentences that look back; the Overly descriptive scan), and each is shown in the",
          "app only when two in five of the paragraphs it names are marked drifts (T6). A",
          "model is asked prompt 19 on each passage.",
          "",
          engage_table(s, models),
          ""]
    for name, m in models.items():
        pulls = ", ".join(str(v) for _i, v in m.get("pulls") or [] if v is not None)
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['passages']} passages"
                  f"{', the compact prompt (an on-device model: one LOST ME)' if m.get('compact') else ''}; "
                  f"pulls {pulls or 'none'}. "
                  f"{'; '.join(m.get('misses') or []) or 'Nothing missed'}.")
    md.append(f"- Scan: scored {s.get('date', '')}. "
              f"{'; '.join(s.get('misses') or []) or 'Nothing missed or false'}.")
    md.append("")
    return md


# ── C.18: Setups and payoffs ───────────────────────────────────────────
# ``benchmark/characters/setups.json``: short sample manuscripts written for
# it, four chapters each, the passage the third. The things in it that matter
# are marked: "payoff" (returns to an earlier setup), "setup" (returned to
# later) or "loose" (given weight, never returned to). Each part of the scan
# is scored on its own (T6: shown at two in five): the things it names and how
# many are marked as that part's kind ("returns here" → payoff, "comes back
# later" → setup, "only here" → loose).

def load_setups(path: Path = SETUPS_BENCH) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _setups_material(m: Dict[str, Any]):
    """(passage, earlier parts, later parts, names to skip) as the app reads
    them, from a sample manuscript."""
    from src.ai import character_prompts as cp
    at = m["passage"]
    chs = m["chapters"]

    def part(n):
        return {"label": f"chapter {n + 1}", "heard": chs[n], "raw": chs[n],
                "id": f"{m['id']}-{n + 1}", "number": n + 1}
    skip = []
    for name in m.get("characters") or []:
        skip.append(name)
        skip += [w for w in re.findall(r"[A-Z][A-Za-z'’-]+", name) if len(w) > 2]
    return (cp.Passage(chs[at], 0, True, m["id"]), [part(n) for n in range(at)],
            [part(n) for n in range(at + 1, len(chs))], skip)


def _setups_ok(part: Dict[str, int]) -> bool:
    from src.ai import character_prompts as cp
    return part["named"] > 0 and part["right"] >= cp.SHOW_AT * part["named"]


def score_setups_scan(data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Each part of the scan: things named, named right (marked as the part's
    kind); ``together``: the marked things the parts shown name rightly."""
    from src.ai import prompts_setups as ps
    from src.ai import setups_payoffs as sp
    data = data or load_setups()
    rows: Dict[str, Any] = {"manuscripts": 0, "marked": 0, "misses": []}
    named: Dict[str, set] = {part: set() for part in ps.PARTS}
    right: Dict[str, set] = {part: set() for part in ps.PARTS}
    marked = set()
    for m in data["manuscripts"]:
        rows["manuscripts"] += 1
        passage, earlier, later, skip = _setups_material(m)
        marks = {k.lower(): v for k, v in m["marks"].items()}
        marked |= {(m["id"], k) for k in marks}
        for t in sp.scan_texts(passage.text, earlier, later, skip):
            key = (m["id"], t["word"].lower())
            named[t["part"]].add(key)
            if marks.get(key[1]) == ps.PART_MEANS[t["part"]]:
                right[t["part"]].add(key)
            else:
                rows["misses"].append(f"{m['id']}: {t['label']} named {t['part']}, marked "
                                      f"{marks.get(key[1]) or 'scenery'}")
    rows["marked"] = len(marked)
    for part in ps.PARTS:
        rows[part] = {"named": len(named[part]), "right": len(right[part])}
    shown = {x for part in ps.PARTS if _setups_ok(rows[part]) for x in right[part]}
    rows["together"] = len(shown)
    for mid, k in sorted(marked - shown):
        rows["misses"].append(f"{mid}: {k} marked, not named rightly")
    return rows


def score_setups_model(llm: Any, data: Optional[Dict[str, Any]] = None,
                       compact: Optional[bool] = None, progress=None) -> Dict[str, Any]:
    """Prompt 20 on each passage, given the earlier setups written for it:
    payoffs right (a number the passage pays off) and false; setups given,
    and those whose words hold one of the passage's own setups; quotes kept;
    unreadable answers."""
    from src.ai import character_prompts as cp
    from src.ai import setups_payoffs as sp
    from src.ai.chapter_analysis_agent import is_local_llm
    data = data or load_setups()
    compact = is_local_llm(llm) if compact is None else compact
    rows = {"manuscripts": 0, "paid": 0, "paid_right": 0, "paid_false": 0, "setups": 0,
            "setups_right": 0, "here": 0, "here_found": 0, "quotes": 0, "dropped": 0,
            "bad_number": 0, "unreadable": 0, "compact": compact, "seconds": 0.0, "misses": []}
    started = time.monotonic()
    for m in data["manuscripts"]:
        if progress:
            progress(m["id"])
        rows["manuscripts"] += 1
        passage, _e, _l, _s = _setups_material(m)
        earlier = [dict(e, label=f"chapter {e['chapter']}", number=e["chapter"])
                   for e in m["earlier_setups"]]
        paid = set(m["paid"])
        here = [w.lower() for w in m["set_up_here"]]
        rows["paid"] += len(paid)
        rows["here"] += len(here)
        try:
            got = sp.read(llm, passage, sp.for_prompt(earlier, compact), compact)
        except cp.Unreadable:
            rows["unreadable"] += 1
            rows["misses"].append(f"{m['id']}: unreadable")
            continue
        except Exception as e:                      # one failure is counted, not fatal
            print(f"  {m['id']}: the model failed: {e}")
            rows["unreadable"] += 1
            continue
        for p in got["payoffs"]:
            if p["number"] in paid:
                rows["paid_right"] += 1
            else:
                rows["paid_false"] += 1
                rows["misses"].append(f"{m['id']}: PAYOFF {p['number']}, not marked paid")
        for n in sorted(paid - {p["number"] for p in got["payoffs"]}):
            rows["misses"].append(f"{m['id']}: setup {n} paid here, not found")
        found = set()
        for st in got["setups"]:
            rows["setups"] += 1
            hit = [w for w in here if w in st["quote"].lower()]
            if hit:
                rows["setups_right"] += 1
                found |= set(hit)
        rows["here_found"] += len(found)
        rows["quotes"] += len(got["setups"]) + len(got["payoffs"])
        rows["dropped"] += got["dropped"]
        rows["bad_number"] += got["bad_number"]
    rows["seconds"] = round(time.monotonic() - started, 1)
    return rows


def setups_table(scan: Dict[str, Any], models: Dict[str, Dict[str, Any]]) -> str:
    from src.ai import prompts_setups as ps
    lines = ["| Scan part (no model) | Things named | Of those, marked so | Shown (T6) |",
             "|---|---|---|---|"]
    words = {"only": "Only here (marked: left hanging)",
             "returns": "Returns here (marked: a payoff)",
             "later": "Comes back later (marked: a setup)"}
    for part in ps.PARTS:
        s = scan[part]
        lines.append(f"| {words[part]} | {s['named']} | "
                     f"{_share(s['right'], s['named']) if s['named'] else '–'} | "
                     f"{'yes' if _setups_ok(s) else 'no'} |")
    lines.append(f"| Together (the parts shown) | | {scan['together']} of the {scan['marked']} "
                 "marked things named rightly | |")
    if models:
        lines += ["", "| Model | Payoffs right | False payoffs | Setups holding a marked one | "
                      "Marked setups found | Quotes kept | Unreadable |",
                  "|---|---|---|---|---|---|---|"]
        for name, m in models.items():
            kept = m["quotes"]
            lines.append(f"| {name}{' (compact)' if m.get('compact') else ''} | "
                         f"{_share(m['paid_right'], m['paid'])} | {m['paid_false']} | "
                         f"{_share(m['setups_right'], m['setups']) if m['setups'] else '0 given'} | "
                         f"{_share(m['here_found'], m['here'])} | "
                         f"{_share(kept, kept + m['dropped'])} | {m['unreadable']} |")
    return "\n".join(lines)


def _setups_md(setups: Dict[str, Any]) -> List[str]:
    s, models = setups["scan"], setups.get("models", {})
    md = ["## Setups and payoffs (C.18)",
          "",
          f"`benchmark/characters/setups.json`: {s['manuscripts']} short sample manuscripts",
          "written for this test (seven of fiction, one news series), four chapters each, the",
          "passage the third. In it the things that matter are marked by hand: a payoff of",
          "something an earlier chapter set up, a setup a later chapter returns to (sometimes",
          f"in other words), or a thread left hanging ({s['marked']} in all); anything else the",
          "scan names is scenery. The scan follows names and things (a name capitalised inside",
          "a sentence, or a thing named after \"the\", \"a\", \"her\" … twice or more) through",
          "the other chapters, and each of its three parts is shown in the app only when two in",
          "five of the things it names are marked as that part's kind (T6). The session knew",
          "the scan's rules while writing them, so its figure is likely generous. A model is",
          "asked prompt 20 on each passage with the earlier setups a chapter digest would hold",
          "(written by hand).",
          "",
          setups_table(s, models),
          ""]
    for name, m in models.items():
        md.append(f"- {name}: run {m.get('date', '')}, {m.get('seconds', 0):.0f} s for "
                  f"{m['manuscripts']} passages"
                  f"{', the compact prompt (an on-device model: up to 3 setups)' if m.get('compact') else ''}; "
                  f"{m.get('bad_number', 0)} payoff(s) with a number not in the list. "
                  f"{'; '.join(m.get('misses') or []) or 'Nothing missed'}.")
    md.append(f"- Scan: scored {s.get('date', '')}. "
              f"{'; '.join(s.get('misses') or []) or 'Nothing missed or false'}.")
    md.append("")
    return md


def _build_llm(spec: str):
    from src.ai import task_llm
    if spec and spec != "character":
        return task_llm.build_llm_from_spec(spec)
    return (task_llm.build_task_llm_override("character")
            or task_llm._default_chain("character")())


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--test", choices=TESTS, default="who")
    ap.add_argument("--json", action="store_true", help="print the numbers")
    ap.add_argument("--build", action="store_true",
                    help="remake the benchmark file from the Gutenberg downloads")
    ap.add_argument("--model", nargs="?", const="character", default="",
                    help="also score a model: the Character task model, or a spec "
                         "(loads a model; waits for the on-device model, M.1)")
    ap.add_argument("--no-wait", action="store_true",
                    help="with --model: stop instead of waiting for the on-device model")
    ap.add_argument("--write", action="store_true",
                    help="keep the figures and rewrite character_tests_scores.md")
    args = ap.parse_args(argv)
    narration = args.test == "narration"
    if args.build and narration:
        data = build_narration()
        NARRATION_BENCH.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n",
                                   encoding="utf-8")
        print(f"Wrote {NARRATION_BENCH.relative_to(ROOT)}: "
              f"{sum(len(b['chapters']) for b in data['books'].values())} chapters")
    elif args.build:
        data = build()
        WHO_BENCH.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n",
                             encoding="utf-8")
        print(f"Wrote {WHO_BENCH.relative_to(ROOT)}: {len(data['passages'])} passages")
    if args.model:
        from src.ai import device_lock
        busy = device_lock.script_setup(args.no_wait)
        if busy:
            print(busy)
            return device_lock.NO_WAIT_EXIT
    pov, cold, wants = args.test == "pov", args.test == "cold", args.test == "wants"
    tone, knows, senses = args.test == "tone", args.test == "knows", args.test == "senses"
    facts = args.test == "facts"
    hook = args.test == "hook"
    pace = args.test == "pace"
    engage = args.test == "engage"
    setups = args.test == "setups"
    scan = (score_setups_scan() if setups else score_engage_scan() if engage else score_pace_scan() if pace else score_hook_scan() if hook else score_narration_scan() if narration else score_facts_scan() if facts else score_senses_scan() if senses else score_knows_scan() if knows else score_tone_scan() if tone else score_wants_plain() if wants else
            score_cold_scan() if cold else score_pov_scan() if pov else score_scan())
    models: Dict[str, Dict[str, Any]] = {}
    name = ""
    if args.model:
        llm = _build_llm(args.model)
        if llm is None:
            print("No model is set up (Settings › AI Configuration or Local Models).")
            return 2
        from src.ai import character_tests
        from src.data import answer_scores
        name = character_tests.short_name(answer_scores.model_name(llm))
        bench = (SETUPS_BENCH if setups else ENGAGE_BENCH if engage else TONE_BENCH if pace else HOOK_BENCH if hook else NARRATION_BENCH if narration else FACTS_BENCH if facts else SENSES_BENCH if senses else KNOWS_BENCH if knows else TONE_BENCH if tone else WANTS_BENCH if wants else COLD_BENCH if cold else
                 POV_BENCH if pov else WHO_BENCH)
        print(f"Scoring {name} on {bench.name} …", flush=True)
        run = (score_setups_model if setups else score_engage_model if engage else score_pace_model if pace else score_hook_model if hook else score_narration_model if narration else score_facts_model if facts else score_senses_model if senses else score_knows_model if knows else score_tone_model if tone else score_wants_model if wants else
               score_cold_model if cold else
               score_pov_model if pov else score_model)
        models[name] = run(llm, progress=lambda m: print("  " + m, flush=True))
    if args.json:
        print(json.dumps({"scan": scan, "models": models}, indent=1))
    else:
        print(setups_table(scan, models) if setups else engage_table(scan, models) if engage else pace_table(scan, models) if pace else hook_table(scan, models) if hook else narration_table(scan, models) if narration else facts_table(scan, models) if facts else senses_table(scan, models) if senses else knows_table(scan, models) if knows else tone_table(scan, models) if tone else
              wants_table(scan, models) if wants else cold_table(scan, models) if cold else
              (pov_table(scan, models) if pov else table(scan, models)))
    if args.write:
        write(scan, name, models.get(name), test=args.test)
        print(f"Wrote {SCORES_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
