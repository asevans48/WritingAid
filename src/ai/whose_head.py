"""Whose head? (piece C.5; tests_tab.md T1 to T11; prompt 9).

For the scene the writer is working on (the highlight, or the scene at the
cursor), whose head each paragraph is in, and where it slips.

* **The point of view:** the chapter plan's (``planning.pov_character``)
  where set, said on the card ("planned: Mara"); otherwise, with a model,
  the one most paragraphs give.
* **The scan (no model):** ``pov_scan.hops``, the Companion's rule, on
  every paragraph: a strip of paragraphs, each marked with the planned
  point of view, another character where the narration gives their
  thoughts, or "?" where the narration names only someone else; each
  likely slip with its words. First-person narration is told from inside
  one head: the scan counts nothing there (as the Companion). No planned
  point of view: the plain line and the scan's notes of thought verbs on
  more than one character.
* **With a model:** the chapter digest's stored slips (``pov_slips``, the
  book check) when they are current for these words, with no new call
  ("from the book check"); otherwise prompt 9. Every slip is a model's
  note with Right · Not right · Meant; all-knowing narration is said, and
  its slips are listed as notes, not slips.

Every result has ``character_tests.result``'s shape, kind ``"pov"``; its
``items`` are the slips (or notes) with ``para``, ``who``, ``quote``,
``start``/``end`` in the chapter, ``why`` and ``slip``; ``paras`` is the
strip ([{"n", "head", "slip"}]); ``planned``, ``pov``, ``pov_from``
("planned" or "most"), ``person`` ("first" or ""), ``omniscient`` and
``line`` ("planned: Mara · this scene: Mara, then Jonah in paragraph 6").

Nothing changes the text; a scan is never stored (T9); a model's reading
is kept as C.1's. No Qt.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Optional, Sequence

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import pov_scan

POV = "pov"
UNSURE = "?"
FIRST_PERSON = "first person: told from inside one head"
ALL_KNOWING = "told by an all-knowing narrator: slips are not counted"
FROM_BOOK = "from the book check"


def _chapter_word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter")
    except Exception:
        return "chapter"


def no_plan_line(project: Any) -> str:
    """"Set this chapter's point of view in its plan, or use a model." (the
    kind's word for the chapter)."""
    return f"Set this {_chapter_word(project)}'s point of view in its plan, or use a model."


def planned_of(chapter: Any) -> str:
    plan = getattr(chapter, "planning", None)
    return (getattr(plan, "pov_character", "") or "").strip() if plan is not None else ""


def person_of(passage: cp.Passage) -> str:
    """"first" when the passage is told in the first person, else ""."""
    try:
        from src.ai.rewrite_quality import person_and_tense
        person, _tense = person_and_tense(passage.text)
    except Exception:
        person = ""
    if person == "first":
        return "first"
    paras = [p for _o, p in passage.paragraphs]
    firsts = sum(1 for p in paras if pov_scan.first_person(p))
    return "first" if paras and firsts * 2 > len(paras) else ""


# ── The strip and its line ─────────────────────────────────────────────

def _is_name(head: str) -> bool:
    return bool(head) and head not in (UNSURE, cp.NARRATOR, cp.NO_ONE)


def summary(paras: Sequence[Dict[str, Any]], here: str = "this scene") -> str:
    """"this scene: Mara, then Jonah in paragraph 6, then Mara in paragraph 8"."""
    runs: List[tuple] = []
    for p in paras:
        head = p.get("head", "")
        if not _is_name(head):
            continue
        if not runs or runs[-1][1] != head:
            runs.append((p.get("n"), head))
    if not runs:
        return ""
    bits = [runs[0][1]] + [f"then {h} in paragraph {n}" for n, h in runs[1:5]]
    more = "…" if len(runs) > 5 else ""
    return f"{here}: " + ", ".join(bits) + more


def line_for(res: Dict[str, Any], passage: Optional[cp.Passage]) -> str:
    here = "this scene" if passage is not None and passage.scene else "here"
    if res.get("person") == "first":
        lead = FIRST_PERSON
        if res.get("planned"):
            lead = f"planned: {res['planned']} · {lead}"
        return lead
    if res.get("omniscient"):
        return ALL_KNOWING
    bits = []
    if res.get("planned"):
        bits.append(f"planned: {res['planned']}")
    elif res.get("pov"):
        bits.append(f"point of view: {res['pov']} (most paragraphs)")
    said = summary(res.get("paras") or [], here)
    if said:
        bits.append(said)
    return " · ".join(bits)


def _result(by: str, passage: cp.Passage, chapter: Any, paras: List[Dict[str, Any]],
            items: List[Dict[str, Any]], planned: str, notice: str = "", model: str = "",
            **more: Any) -> Dict[str, Any]:
    res = ct.result(POV, by, passage, chapter, model=model, items=items, notice=notice,
                    paras=paras, planned=planned, **more)
    res.setdefault("pov", planned)
    res.setdefault("pov_from", "planned" if planned else "")
    res.setdefault("person", "")
    res.setdefault("omniscient", False)
    res["line"] = line_for(res, passage)
    return res


# ── Without a model (T1) ───────────────────────────────────────────────

def scan_paras(characters: Sequence[Any], planned: str,
               passage: cp.Passage) -> tuple:
    """(paras, slips): the scan's strip and its likely slips (offsets in the
    passage). With no planned point of view each paragraph is marked with
    the one character whose thoughts it gives, else "?"; the "slips" are
    then every thought verb (notes, not slips)."""
    paras: List[Dict[str, Any]] = []
    found: List[Dict[str, Any]] = []
    others = [c for c in characters if getattr(c, "name", "")
              and not (planned and pov_scan._same_person(c.name, planned))]
    for n, (offset, para) in enumerate(passage.paragraphs, 1):
        if planned:
            hits = pov_scan.hops(characters, planned, para)
            if hits:
                head = hits[0].name
            elif any(pov_scan.mentions(c.name, para) for c in others) \
                    and not pov_scan.mentions(planned, para):
                head = UNSURE
            else:
                head = planned
        else:
            hits = pov_scan.thoughts(characters, para)
            names = {h.name for h in hits}
            head = hits[0].name if len(names) == 1 else UNSURE
        paras.append({"n": n, "head": head, "slip": bool(hits) and bool(planned)})
        for h in hits:
            a = offset + h.start if h.start >= 0 else -1
            found.append({"para": n, "who": h.name, "quote": h.words, "verb": h.verb,
                          "start": a, "end": a + len(h.words) if a >= 0 else -1,
                          "why": "", "slip": bool(planned)})
    return paras, found


def _to_chapter(items: List[Dict[str, Any]], start: int) -> List[Dict[str, Any]]:
    out = []
    for i in items:
        i = dict(i)
        if i.get("start", -1) is not None and i.get("start", -1) >= 0:
            i["start"] += start
            i["end"] += start
        out.append(i)
    return out


def plain_pov(project: Any, passage: cp.Passage, chapter: Any = None,
              notice: str = "") -> Dict[str, Any]:
    """The scan, named as one; first person said; with no planned point of
    view, the plain line and the thought verbs on more than one character."""
    planned = planned_of(chapter)
    chars = ct.characters(project)
    if not chars:
        return _result(ct.SCAN, passage, chapter, [], [], planned, notice=notice,
                       empty=ct.NO_CHARACTERS, scan="off")
    if person_of(passage) == "first":
        paras = [{"n": n, "head": planned or "I", "slip": False}
                 for n in range(1, len(passage.paragraphs) + 1)]
        return _result(ct.SCAN, passage, chapter, paras, [], planned, notice=notice,
                       person="first", figure=cp.pov_scan_figure())
    if not cp.pov_scan_meets():
        return _result(ct.SCAN, passage, chapter, [], [], planned, notice=notice, scan="off",
                       empty=("The scan finds fewer than two in five of the slips on the "
                              "marked passages, so it is not shown."
                              + ("" if planned else " " + no_plan_line(project))))
    paras, found = scan_paras(chars, planned, passage)
    items = _to_chapter(found, passage.start)
    if planned:
        return _result(ct.SCAN, passage, chapter, paras, items, planned, notice=notice,
                       figure=cp.pov_scan_figure())
    names = {i["who"] for i in items}
    return _result(ct.SCAN, passage, chapter, paras, items if len(names) > 1 else [], "",
                   notice=notice, empty=no_plan_line(project), figure=cp.pov_scan_figure(),
                   no_plan=True)


# ── From the book check (no new call) ──────────────────────────────────

def _at(found: Dict[str, Any]) -> int:
    v = found.get("start", -1)
    return v if isinstance(v, int) else -1


def from_book_check(project: Any, passage: cp.Passage, chapter: Any = None,
                    text: str = "") -> Optional[Dict[str, Any]]:
    """The chapter digest's slips and scenes, when the digest was made from
    the chapter as it is now (``text``, the editor's) and so covers these
    words; None otherwise."""
    cid = getattr(chapter, "id", "") or ""
    if project is None or not cid or not text:
        return None
    try:
        from src.ai import chapter_digest as cd
        from src.ai.readiness import text_hash
        from src.data import readiness_state as rs
        scope, _ch = project.find_chapter_with_scope(cid)
        stored = rs.load(project).get(cd.KEY, {})
        entry = (stored.get(rs.scope_key(scope), {}) if isinstance(stored, dict) else {}).get(cid)
    except Exception:
        return None
    if not isinstance(entry, dict) or entry.get("v") != cd.VERSION \
            or entry.get("text_hash") != text_hash(text):
        return None
    a, b = passage.start, passage.end
    if not (0 <= a <= b <= len(text)) or text[a:b] != passage.text:
        return None
    scenes = sorted((s for s in entry.get("scenes", []) if isinstance(s, dict)), key=_at)
    placed = [s for s in scenes if _at(s) >= 0]
    planned = planned_of(chapter)
    paras = []
    for n, (offset, _p) in enumerate(passage.paragraphs, 1):
        at = a + offset
        scene = None
        if len(scenes) == 1:
            scene = scenes[0]
        elif placed:
            before = [s for s in placed if s["start"] <= at]
            scene = before[-1] if before else placed[0]
        head = (scene.get("pov") or "").strip() if scene else ""
        paras.append({"n": n, "head": head[:40] or UNSURE, "slip": False})
    items = []
    for s in entry.get("slips", []):
        if not isinstance(s, dict) or not (a <= _at(s) < b):
            continue
        para = passage.paragraph_at(s["start"] - a)
        paras[para - 1]["slip"] = True
        items.append({"para": para, "who": "", "quote": s.get("quote", ""),
                      "start": s["start"], "end": s.get("end", s["start"]),
                      "why": s.get("why", ""), "slip": True})
    heads = Counter(p["head"] for p in paras if _is_name(p["head"]))
    pov = planned or (heads.most_common(1)[0][0] if heads else "")
    model = str(entry.get("model") or "") or "the book check"
    return _result(ct.MODEL, passage, chapter, paras, items, planned, model=model,
                   pov=pov, pov_from="planned" if planned else ("most" if pov else ""),
                   from_book_check=True)


# ── With a model ───────────────────────────────────────────────────────

def names_for(project: Any, passage: cp.Passage, planned: str) -> List[str]:
    names = [c.name for c in ct.in_passage(project, passage.text)]
    if planned and not any(pov_scan._same_person(n, planned) for n in names):
        names.insert(0, planned)
    return names[:cp.POV_NAMES]


def sent(passage: cp.Passage, compact: bool) -> tuple:
    """(numbered paragraphs sent, how many, how many left out)."""
    limit = cp.POV_PARAS_COMPACT if compact else cp.POV_PARAS_FULL
    paras = passage.paragraphs[:limit]
    numbered = "\n".join(f"[{n}] {p}" for n, (_o, p) in enumerate(paras, 1))
    return numbered, len(paras), len(passage.paragraphs) - len(paras)


def read(llm: Any, names: Sequence[str], planned: str, passage: cp.Passage,
         compact: bool) -> Dict[str, Any]:
    """Prompt 9 on a passage (the app's and the scorer's): the strip, the
    point of view, whether it is all-knowing, and the slips (offsets in the
    passage). Raises ``cp.Unreadable``."""
    numbered, count, cut = sent(passage, compact)
    system, user = cp.pov_prompt(names, planned, numbered, compact)
    got = cp.parse_pov(ct._ask(llm, POV, system, user), passage, names, compact, count=count)
    paras = [{"n": n, "head": got["paras"].get(n, UNSURE), "slip": False}
             for n in range(1, count + 1)]
    answered = [p["head"] for p in paras if p["head"] != UNSURE]
    omniscient = bool(answered) and sum(1 for h in answered if h == cp.NARRATOR) * 2 > len(answered)
    heads = Counter(h for h in answered if _is_name(h))
    pov = planned or (heads.most_common(1)[0][0] if heads else "")
    slips = []
    for s in got["slips"]:
        if s["para"] > count:
            continue
        head = paras[s["para"] - 1]["head"]
        whose = planned or (head if _is_name(head) else pov)
        if s["who"] and whose and pov_scan._same_person(s["who"], whose):
            continue                                # its own point of view: not a slip
        is_slip = not omniscient
        if is_slip:
            paras[s["para"] - 1]["slip"] = True
        slips.append(dict(s, slip=is_slip))
    return {"paras": paras, "slips": slips, "omniscient": omniscient, "pov": pov,
            "dropped": got["dropped"], "cut": cut}


def model_pov(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
              text: str = "") -> Dict[str, Any]:
    """Prompt 9. Raises ``cp.Unreadable`` (and whatever the model raises)."""
    planned = planned_of(chapter)
    names = names_for(project, passage, planned)
    if not names and person_of(passage) != "first":
        return plain_pov(project, passage, chapter)
    compact = ct.is_compact(llm)
    got = read(llm, names, planned, passage, compact)
    person = person_of(passage)
    return _result(ct.MODEL, passage, chapter, got["paras"],
                   _to_chapter(got["slips"], passage.start), planned,
                   model=ct.model_name(llm), compact=compact, dropped=got["dropped"],
                   cut=got["cut"], pov=got["pov"],
                   pov_from="planned" if planned else ("most" if got["pov"] else ""),
                   omniscient=got["omniscient"], person=person)
