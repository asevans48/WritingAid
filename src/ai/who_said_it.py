"""Who said it? (piece C.4; tests_tab.md T1 to T11; prompt 8).

The test a writing group does by hand: cover the speaker tags and see
whether the voices can still be told apart.

* **The answer key:** each line's speaker from its tag or beat
  (``dialogue_speakers.attribute_lines``). A line the text does not settle
  is shown but not scored ("no answer key").
* **The scan (no model):** each line given to the nearest speech profile
  (``dialogue_craft.speech_profiles``), built from the speakers' lines
  elsewhere in the open manuscript, never this passage. A speaker with
  fewer than five lines elsewhere is left out and named.
* **With a model:** prompt 8, the same lines, the same figure.
* **The self-test** (T8): the writer picks a speaker for each line; their
  score is shown beside the scan's and the model's (``self_test``).

Every result has ``character_tests.result``'s shape, kind ``"who"``; its
``items`` are the lines (``n``, ``line``, ``tagged``, ``chosen``, ``why``,
``scored``, ``start``, ``end`` in the chapter), with ``speakers``,
``left_out``, ``score`` ({right, scored, unsure, chance}), ``mistaken`` and
``alike``. The tally (``character_prompts.tally``) takes any rows of
(tagged, chosen), so C.12 can use it for narrators.

Nothing changes the text; scans and self-tests are not stored unless the
writer presses Keep the score (T9). No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

WHO = "who"
MIN_SPEAKERS, MIN_LINES = 2, 5                  # in the passage, with an answer key
NEEDS_LINES = "Who said it? needs two speakers with tagged lines here."
LEFT_OUT = "fewer than five lines elsewhere"
SCAN_WORDS = ("By their measures alone (sentence length, contractions, questions, formal "
              "words)")


# ── The material ───────────────────────────────────────────────────────

def _elsewhere(project: Any, chapter: Any, passage: cp.Passage, text: str = "") -> List[str]:
    """The open manuscript's chapters, the passage taken out of its own
    chapter (``text``: that chapter as the editor has it now)."""
    scope = None
    cid = getattr(chapter, "id", "") or ""
    try:
        if cid:
            scope, _ch = project.find_chapter_with_scope(cid)
    except Exception:
        scope = None
    out: List[str] = []
    for s, _book, chapters in ct._texts(project):
        if s != scope:
            continue
        for ch, t in chapters:
            if cid and getattr(ch, "id", "") == cid:
                t = (text or t or "")
                a, b = passage.start, passage.end
                if 0 <= a <= b <= len(t) and t[a:b] == passage.text:
                    t = t[:a] + "\n" + t[b:]
                else:                                   # not where it was: drop it by its words
                    t = t.replace(passage.text, "\n")
            out.append(t)
    return out


def rows_for(text: str, names: Sequence[str], start: int = 0) -> Tuple[List[Dict[str, Any]],
                                                                         List[str], bool]:
    """(rows, speakers, enough): every quoted line of ``text`` with its
    answer key (the speaker from a tag or a beat, else ""), the speakers
    with an answer key in order of their first line, and whether there are
    two of them with five keyed lines between them."""
    from src.ai.dialogue_speakers import attribute_lines
    rows: List[Dict[str, Any]] = []
    for line in attribute_lines(text, names):
        quote = (line.quote or "").strip()
        if not quote:
            continue
        keyed = bool(line.speaker) and line.certainty in ("tag", "beat")
        lead = len(line.quote) - len(line.quote.lstrip())
        at = start + line.start + 1 + lead if line.start >= 0 else -1
        rows.append({"n": len(rows) + 1, "line": quote, "tagged": line.speaker if keyed else "",
                     "chosen": "", "why": "", "scored": False,
                     "start": at, "end": at + len(quote) if at >= 0 else -1})
    keyed = [r for r in rows if r["tagged"]]
    speakers: List[str] = []
    for r in keyed:
        if r["tagged"] not in speakers:
            speakers.append(r["tagged"])
    return rows, speakers, len(speakers) >= MIN_SPEAKERS and len(keyed) >= MIN_LINES


def with_profiles(rows: List[Dict[str, Any]], speakers: Sequence[str], enough: bool,
                  profiles: Dict[str, Any]) -> Dict[str, Any]:
    """The material once the profiles from elsewhere are known: who is
    measured (five lines or more), who is left out, which rows are scored."""
    measured = [s for s in speakers if getattr(profiles.get(s), "measured", False)]
    left_out = [s for s in speakers if s not in measured]
    for r in rows:
        r["scored"] = bool(r["tagged"]) and r["tagged"] in measured
    return {"rows": rows, "speakers": list(speakers), "measured": measured,
            "left_out": left_out, "profiles": profiles, "enough": enough}


def material(project: Any, passage: cp.Passage, chapter: Any = None,
             text: str = "") -> Dict[str, Any]:
    """The lines, their answer key, the profiles from elsewhere and who is
    left out. ``enough`` is False when the passage has fewer than two
    speakers or five tagged lines between them."""
    from src.ai import dialogue_craft as dc
    names = [c.name for c in ct.characters(project)]
    rows, speakers, enough = rows_for(passage.text, names, passage.start)
    profiles: Dict[str, Any] = {}
    if enough:
        try:
            profiles = dc.speech_profiles(project, texts=_elsewhere(project, chapter, passage,
                                                                     text), only=speakers)
        except Exception as e:
            print(f"[tests] who said it: no profiles: {e}")
            profiles = {}
    return with_profiles(rows, speakers, enough, profiles)


def usual_lines(profile: Any, passage_lines: Sequence[str], n: int) -> List[str]:
    """Up to ``n`` of a speaker's lines from elsewhere, spread across the
    manuscript, none of them one of the passage's lines."""
    here = {" ".join(l.split()).lower() for l in passage_lines}
    lines = [l for l in (getattr(profile, "lines", None) or [])
             if " ".join(l.split()).lower() not in here]
    return cp.spread(lines, n)


# ── Scoring ────────────────────────────────────────────────────────────

def score(rows: Sequence[Dict[str, Any]], speakers: Sequence[str]) -> Dict[str, Any]:
    """The figure and the tally of a reading's rows."""
    t = cp.tally(rows)
    k = max(1, len(speakers))
    return {"score": {"right": t["right"], "scored": t["scored"], "unsure": t["unsure"],
                      "chance": round(t["scored"] / k, 2) if t["scored"] else 0,
                      "choices": len(speakers)},
            "mistaken": t["mistaken"], "alike": t["alike"]}


def figure(res: Dict[str, Any]) -> str:
    """"9 of 12 right; chance is 4 in 12"."""
    s = res.get("score") or {}
    if not s.get("scored"):
        return ""
    chance = cp.chance_words(s["scored"], s.get("choices") or len(res.get("speakers") or []))
    return f"{s['right']} of {s['scored']} right" + (f"; {chance}" if chance else "")


def where(project: Any) -> str:
    """The project's word for the manuscript ("manuscript", "season"…)."""
    try:
        from src.models import project_kind as pk
        return pk.word(project, "manuscript")
    except Exception:
        return "manuscript"


def _result(by: str, passage: cp.Passage, chapter: Any, mat: Dict[str, Any], notice: str = "",
            model: str = "", **more: Any) -> Dict[str, Any]:
    rows = mat["rows"]
    res = ct.result(WHO, by, passage, chapter, model=model, items=rows, notice=notice,
                    speakers=list(mat["speakers"]), measured=list(mat["measured"]),
                    left_out=list(mat["left_out"]), where=mat.get("where", "manuscript"),
                    **more)
    res.update(score(rows, mat["measured"]))
    return res


# ── Without a model (T1) ───────────────────────────────────────────────

def plain_who(project: Any, passage: cp.Passage, chapter: Any = None, notice: str = "",
              text: str = "") -> Dict[str, Any]:
    """The scan, named as one; or, where it cannot run, the lines for the
    writer to try (T1.3), with why."""
    mat = material(project, passage, chapter, text)
    mat["where"] = where(project)
    if not mat["enough"]:
        return _result(ct.SCAN, passage, chapter, mat, notice=notice, empty=NEEDS_LINES,
                       scan="off")
    if len(mat["measured"]) < MIN_SPEAKERS:
        return _result(ct.SCAN, passage, chapter, mat, notice=notice, scan="off",
                       empty=("The scan needs two speakers with five lines or more elsewhere "
                              f"in the {mat['where']} to compare with. Try it yourself below."))
    if not cp.who_scan_meets():
        for r in mat["rows"]:
            r["scored"] = False
        return _result(ct.SCAN, passage, chapter, mat, notice=notice, scan="off",
                       empty=("The scan is right less than two in five on the marked passages, "
                              "so it is not shown. Try it yourself below."))
    _scan_rows(mat)
    res = _result(ct.SCAN, passage, chapter, mat, notice=notice, figure=cp.who_scan_figure())
    res["alike"] = _with_measured_alike(res["alike"], mat)
    return res


def scan_rows(mat: Dict[str, Any]) -> None:
    """The scan's pick for each scored row (UNSURE where it can't tell)."""
    _scan_rows(mat)


def _scan_rows(mat: Dict[str, Any]) -> None:
    measured = {n: mat["profiles"][n] for n in mat["measured"]}
    scored = [r for r in mat["rows"] if r["scored"]]
    for r, pick in zip(scored, cp.scan_who([r["line"] for r in scored], measured)):
        r["chosen"] = pick or cp.UNSURE


def _with_measured_alike(alike: List[List[Any]], mat: Dict[str, Any]) -> List[List[Any]]:
    """The scan: two speakers whose usual lines measure the same sound alike
    to it, even where it would not choose between them."""
    have = {tuple(sorted(p[:2])) for p in alike}
    measured = {n: mat["profiles"][n] for n in mat["measured"]}
    for a, b in cp.measure_alike(measured):
        if tuple(sorted((a, b))) not in have:
            alike.append([a, b, 0])
    return alike


def scan_score(project: Any, passage: cp.Passage, chapter: Any = None,
               text: str = "") -> Optional[Dict[str, Any]]:
    """The scan's score on the same words (to set beside a model's or the
    writer's), or None when the scan cannot run."""
    if not cp.who_scan_meets():
        return None
    mat = material(project, passage, chapter, text)
    if not mat["enough"] or len(mat["measured"]) < MIN_SPEAKERS:
        return None
    _scan_rows(mat)
    return score(mat["rows"], mat["measured"])["score"]


# ── With a model ───────────────────────────────────────────────────────

def model_who(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
              text: str = "") -> Dict[str, Any]:
    """Prompt 8. Raises ``cp.Unreadable`` (and whatever the model raises)."""
    mat = material(project, passage, chapter, text)
    if not mat["enough"] or len(mat["measured"]) < MIN_SPEAKERS:
        return plain_who(project, passage, chapter, text=text)
    compact = ct.is_compact(llm)
    mat["where"] = where(project)
    more = ask(llm, mat, compact)
    res = _result(ct.MODEL, passage, chapter, mat, model=ct.model_name(llm), compact=compact,
                  **more)
    res["left_out"] = list(mat["left_out"])
    scan = scan_score(project, passage, chapter, text)
    if scan:
        res["scan_score"] = scan
    return res


def ask(llm: Any, mat: Dict[str, Any], compact: bool) -> Dict[str, Any]:
    """Prompt 8 on the material's lines (the app's and the scorer's): fills
    each sent row's ``chosen`` and ``why``; returns what the card counts
    (``unknown``, ``dropped_lines``, ``cut``, ``not_asked``). Raises
    ``cp.Unreadable``."""
    n_speakers = cp.WHO_SPEAKERS_COMPACT if compact else cp.WHO_SPEAKERS_FULL
    n_lines = cp.WHO_LINES_COMPACT if compact else cp.WHO_LINES_FULL
    n_usual = cp.WHO_USUAL_COMPACT if compact else cp.WHO_USUAL_FULL
    count = {s: sum(1 for r in mat["rows"] if r["tagged"] == s) for s in mat["measured"]}
    asked = sorted(mat["measured"], key=lambda s: -count[s])[:n_speakers]
    asked = [s for s in mat["measured"] if s in asked]          # in order of first line
    not_asked = [s for s in mat["measured"] if s not in asked]
    for r in mat["rows"]:
        if r["tagged"] in not_asked:
            r["scored"] = False
    sendable = [r for r in mat["rows"] if r["scored"] or not r["tagged"]]
    sent, cut = sendable[:n_lines], len(sendable) - min(len(sendable), n_lines)
    for r in sendable[n_lines:]:
        r["scored"] = False
        r["cut"] = True
    lines = [r["line"] for r in sent]
    speakers = [(s, usual_lines(mat["profiles"][s], [r["line"] for r in mat["rows"]], n_usual))
                for s in asked]
    system, user = cp.who_prompt(speakers, lines, compact)
    got = cp.parse_who(ct._ask(llm, WHO, system, user), len(sent), asked, compact)
    for i, r in enumerate(sent, 1):
        r["chosen"] = got["picks"].get(i, "")
        r["why"] = got["why"].get(i, "")
    mat["measured"] = asked
    return {"unknown": got["unknown"], "dropped_lines": got["dropped"], "cut": cut,
            "not_asked": not_asked}


# ── The self-test (T8) ─────────────────────────────────────────────────

def self_test_rows(res: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The lines the writer is asked about: every line with an answer key."""
    return [r for r in (res.get("items") or []) if r.get("tagged")]


def self_test(res: Dict[str, Any], picks: Dict[int, str]) -> Dict[str, Any]:
    """The writer's answers as a result of their own (by "you"): every line
    with an answer key is scored; a line left unpicked counts as unsure."""
    rows = []
    for r in self_test_rows(res):
        row = dict(r)
        row["chosen"] = picks.get(int(r["n"]), "") or cp.UNSURE
        row["scored"] = True
        row["why"] = ""
        rows.append(row)
    speakers = list(res.get("speakers") or [])
    out = {k: v for k, v in res.items() if not k.startswith("_")}
    out.update(by=ct.YOU, model="", short="", items=rows, notice="", empty="",
               measured=speakers, left_out=[], date=ct._now())
    for k in ("figure", "scan", "unknown", "dropped_lines", "cut", "not_asked", "compact"):
        out.pop(k, None)
    out.update(score(rows, speakers))
    beside = {}
    if res.get("by") == ct.SCAN and res.get("scan") != "off" and (res.get("score") or {}).get("scored"):
        beside["scan"] = res["score"]
    if res.get("scan_score"):
        beside["scan"] = res["scan_score"]
    if res.get("by") == ct.MODEL and (res.get("score") or {}).get("scored"):
        beside[res.get("short") or res.get("model") or "the model"] = res["score"]
    out["beside"] = beside
    return out


def keep_score(project: Any, res: Dict[str, Any]) -> bool:
    """Keep the score (T9): a scan's or the writer's result kept with the
    chapter's readings, only when the writer asks."""
    return ct.store(project, res, kept=True)
