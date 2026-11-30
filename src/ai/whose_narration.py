"""Whose narration? (piece C.12; tests_tab.md T1 to T11; prompt 15).

Who said it? for narrators: in a manuscript told by more than one
point-of-view character, can a reader tell whose chapter they are in from
the telling alone?

* **The answer key:** each chapter's planned point of view
  (``ChapterPlanning.pov_character``), matched to a character's page.
* **Two questions on one card.** *This passage:* the highlight (or the
  scene at the cursor), the dialogue and the narrators' names removed:
  whose telling is it nearest? *The manuscript:* up to eight passages of
  about 120 words, taken evenly from the narrators' chapters (the same ones
  each time while the text is unchanged), each given to a narrator, with
  the figure beside chance (C.4's ``who_said_it.score`` and ``figure``).
* **The scan (no model):** each passage goes to the narrator whose measured
  telling it is nearest (``voice_fingerprint``), that narrator's measures
  taken from their other chapters, never the one the passage came from.
* **With a model:** prompt 15 (``prompts_narration``) on the same passages.
* **Try it yourself** (T8) is C.4's (``who_said_it.self_test``).

Every result has ``character_tests.result``'s shape, kind ``"narration"``;
its ``items`` are the passages (``n``, ``line``: the passage as sent, names
hidden, ``tagged``: the chapter's narrator, ``chosen``, ``why``,
``scored``, ``chapter_id``, ``title``, ``quote``, ``start``, ``end`` in that
chapter), with ``speakers`` (the narrators), ``measured``, ``left_out``,
``here`` (this passage), ``score``, ``mistaken`` and ``alike``.

Nothing changes the text; nothing is stored but a model's reading, and a
scan's or the writer's score only on Keep the score (T9). Measures are kept
in memory while the text is unchanged (``_FP``), never on disk. No Qt.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import prompts_narration as pn

NARRATION = "narration"
MIN_NARRATORS = 2
MIN_WORDS = 1500                 # narration across a narrator's chapters (the brief)
PASSAGES = 8                     # the manuscript question
PASSAGE_WORDS = 120              # about 120 words
PASSAGE_SENTENCES = 5            # the fingerprint's own bar
SENT_WORDS = 160                 # a passage as sent: whole sentences, about this many words
CHUNK_WORDS = 250                # a narrator's measures: pieces of their other chapters
CHUNKS_PER_CHAPTER = 4
CHAPTERS_PER_NARRATOR = 12
ALIKE_DISTANCE = 0.15            # two narrators whose chapters measure the same
_FLOOR = 0.1                     # a measure's spread is never taken below a tenth of its range

_QUOTE_RX = re.compile(r'"[^"\n]*"|“[^”\n]*”')
_SENT_SPLIT = re.compile(r'(?<=[.!?…])["”’\')\]]*\s+(?=["“‘\'(\[]?[A-Z\[])')
_FP: Dict[str, Optional[List[float]]] = {}        # text hash → measures (memory only)


# ── Words for the kind ─────────────────────────────────────────────────

def chapter_word(project: Any, plural: bool = False) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter", plural=plural)
    except Exception:
        return "chapters" if plural else "chapter"


def manuscript_word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "manuscript")
    except Exception:
        return "manuscript"


def needs_words(project: Any = None) -> str:
    """The greyed menu line's tooltip (the brief's words, the kind's word)."""
    ch = chapter_word(project)
    return (f"Whose narration? needs two narrators, each with a {ch} whose plan names its "
            f"point of view, and {MIN_WORDS:,} words of narration or more between that "
            f"narrator's {chapter_word(project, plural=True)}.")


# ── The narrators and their chapters ───────────────────────────────────

def _same(a: str, b: str) -> bool:
    a, b = a.lower().strip(), b.lower().strip()
    if not a or not b:
        return False
    if a == b:
        return True
    pa = {p for p in re.findall(r"[\w'’]+", a) if len(p) > 2}
    pb = {p for p in re.findall(r"[\w'’]+", b) if len(p) > 2}
    return bool(pa & pb) and (pa <= pb or pb <= pa)


def narrator_of(chapter: Any, characters: Sequence[Any] = ()) -> str:
    """The chapter's planned point of view, as the character's page names
    them when one matches ("Mara" planned, "Mara Quell" on her page)."""
    plan = getattr(chapter, "planning", None)
    pov = (getattr(plan, "pov_character", "") or "").strip() if plan is not None else ""
    if not pov:
        return ""
    for c in characters or []:
        name = getattr(c, "name", "") or ""
        if name and name.lower() == pov.lower():
            return name
    for c in characters or []:
        name = getattr(c, "name", "") or ""
        if _same(name, pov):
            return name
    return pov


def _scope_of(project: Any, chapter: Any) -> Any:
    cid = getattr(chapter, "id", "") or ""
    if cid:
        try:
            scope, ch = project.find_chapter_with_scope(cid)
            if ch is not None:
                return scope
        except Exception:
            pass
    try:
        from src.models import project_kind as pk
        return pk.open_manuscript(project)
    except Exception:
        return None


def chapters(project: Any, chapter: Any = None, text: str = "") -> List[Dict[str, Any]]:
    """The open manuscript's chapters whose plan names a point of view, in
    order: {id, title, narrator, text}. ``text``: the open chapter as the
    editor has it now."""
    if project is None:
        return []
    scope = _scope_of(project, chapter)
    cid = getattr(chapter, "id", "") or ""
    people = ct.characters(project)
    try:
        from src.ai.character_analysis import _texts
        books = _texts(project, {cid: text} if cid and text else None)
    except Exception:
        return []
    out: List[Dict[str, Any]] = []
    for s, _name, chs in books:
        if s != scope:
            continue
        for ch, t in chs:
            who = narrator_of(ch, people)
            if who:
                out.append({"id": getattr(ch, "id", "") or "", "title": getattr(ch, "title", "")
                            or "", "narrator": who, "text": t or ""})
    return out


def narrators(chs: Sequence[Dict[str, Any]]) -> List[str]:
    """The narrators in order of their first chapter."""
    out: List[str] = []
    for c in chs:
        if c["narrator"] not in out:
            out.append(c["narrator"])
    return out


def _hider(names: Sequence[str]):
    parts = sorted({p for n in names for p in re.findall(r"[\w'’-]+", n or "") if len(p) > 2},
                   key=len, reverse=True)
    if not parts:
        return None
    return re.compile(r"\b(" + "|".join(re.escape(p) for p in parts) + r")\b")


def hide(text: str, names: Sequence[str]) -> str:
    """The narration with the dialogue taken out and the narrators' names
    replaced by ``[N]``."""
    rx = _hider(names)
    narration = _QUOTE_RX.sub(" ", text or "")
    if rx is not None:
        narration = rx.sub(pn.HIDDEN, narration)
    return " ".join(narration.split())


def _words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9'’]+", text or ""))


def _sentences(text: str) -> List[str]:
    return [s for s in _SENT_SPLIT.split(text or "") if s.strip()]


def narration_words(text: str) -> int:
    return _words(_QUOTE_RX.sub(" ", text or ""))


def why_not(project: Any, chs: Optional[Sequence[Dict[str, Any]]] = None) -> str:
    """"" when the test can run, else the tooltip saying what it needs:
    two narrators, each with a planned chapter and 1,500 words of narration
    or more across their chapters."""
    if project is None and chs is None:
        return needs_words(project)
    if chs is None:
        people = ct.characters(project)
        planned = set()
        try:
            from src.data.publishing_goal import manuscripts
            scope = _scope_of(project, None)
            for s, _n, ms in manuscripts(project):
                if s == scope:
                    planned = {narrator_of(ch, people) for ch in getattr(ms, "chapters", []) or []}
        except Exception:
            planned = set()
        planned.discard("")
        if len(planned) < MIN_NARRATORS:
            return needs_words(project)
        chs = chapters(project)
    words: Dict[str, int] = {}
    for c in chs:
        words[c["narrator"]] = words.get(c["narrator"], 0) + narration_words(c["text"])
    if sum(1 for n in words.values() if n >= MIN_WORDS) < MIN_NARRATORS:
        return needs_words(project)
    return ""


# ── Pieces of narration ────────────────────────────────────────────────

def _paragraphs(text: str, names: Sequence[str]) -> List[Tuple[int, int, str]]:
    """(start, end, narration with names hidden) for each paragraph with
    four words of narration or more."""
    out, offset = [], 0
    for line in (text or "").split("\n"):
        stripped = line.strip()
        if stripped:
            hidden = hide(stripped, names)
            if _words(hidden) >= 4:
                a = offset + line.index(stripped[0])
                out.append((a, a + len(stripped), hidden))
        offset += len(line) + 1
    return out


def pieces(text: str, names: Sequence[str], size: int,
           sentences: int = 0) -> List[Dict[str, Any]]:
    """Runs of whole paragraphs of narration, each ``size`` words or more
    (and ``sentences`` or more), in order: {start, end, text, quote}."""
    out: List[Dict[str, Any]] = []
    run: List[Tuple[int, int, str]] = []
    for para in _paragraphs(text, names):
        run.append(para)
        joined = " ".join(p[2] for p in run)
        if _words(joined) >= size and len(_sentences(joined)) >= sentences:
            out.append({"start": run[0][0], "end": run[-1][1], "text": joined,
                        "quote": (text or "")[run[0][0]:run[0][1]]})
            run = []
    return out


def trim(text: str, words: int = SENT_WORDS) -> str:
    """Whole sentences up to about ``words`` words (at least one)."""
    out: List[str] = []
    n = 0
    for s in _sentences(text):
        w = _words(s)
        if out and n + w > words:
            break
        out.append(s.strip())
        n += w
    return " ".join(out) if out else " ".join((text or "").split()[:words])


def _spread_idx(m: int, k: int) -> List[int]:
    """``k`` indices spread evenly through ``m`` (the middle of each share)."""
    if k <= 0 or m <= 0:
        return []
    k = min(k, m)
    return sorted({min(m - 1, int((i + 0.5) * m / k)) for i in range(k)})


def take(chs: Sequence[Dict[str, Any]], n: int = PASSAGES) -> Tuple[List[Dict[str, Any]],
                                                                    List[str]]:
    """(passages, left out): up to ``n`` passages of about 120 words, shared
    evenly among the narrators who have another chapter to be measured
    from, spread evenly through each one's chapters (the same each time for
    the same text). Left out: narrators with one chapter only."""
    names = narrators(chs)
    by: Dict[str, List[Dict[str, Any]]] = {}
    count: Dict[str, int] = {}
    for c in chs:
        count[c["narrator"]] = count.get(c["narrator"], 0) + 1
    for c in chs:
        if count[c["narrator"]] < 2:
            continue
        for p in pieces(c["text"], names, PASSAGE_WORDS, PASSAGE_SENTENCES):
            p.update(chapter_id=c["id"], title=c["title"], tagged=c["narrator"])
            by.setdefault(c["narrator"], []).append(p)
    asked = [nm for nm in names if by.get(nm)]
    share = {nm: 0 for nm in asked}
    left = n
    while left > 0 and any(share[nm] < len(by[nm]) for nm in asked):
        for nm in asked:
            if left > 0 and share[nm] < len(by[nm]):
                share[nm] += 1
                left -= 1
    chosen: List[Dict[str, Any]] = []
    for nm in asked:
        chosen += [by[nm][i] for i in _spread_idx(len(by[nm]), share[nm])]
    order = {c["id"]: i for i, c in enumerate(chs)}
    chosen.sort(key=lambda p: (order.get(p["chapter_id"], 0), p["start"]))
    left_out = [nm for nm in names if count.get(nm, 0) < 2]
    return chosen, left_out


# ── Measures ───────────────────────────────────────────────────────────

def measures(text: str) -> Optional[List[float]]:
    """``voice_fingerprint.vector_of`` on the text, kept in memory by its hash."""
    key = hashlib.sha1((text or "").encode("utf-8", "replace")).hexdigest()
    if key not in _FP:
        from src.ai import voice_fingerprint as vf
        if len(_FP) > 4000:
            _FP.clear()
        _FP[key] = vf.vector_of(text)
    return _FP[key]


def profiles(chs: Sequence[Dict[str, Any]], skip: Sequence[str] = (),
             names: Optional[Sequence[str]] = None) -> Dict[str, List[List[float]]]:
    """Each narrator's measures from their chapters, never those in ``skip``
    (a passage's own chapter): pieces of about 250 words, spread through up
    to twelve chapters."""
    names = list(names or narrators(chs))
    out: Dict[str, List[List[float]]] = {}
    for nm in names:
        mine = [c for c in chs if c["narrator"] == nm and c["id"] not in skip]
        for i in _spread_idx(len(mine), CHAPTERS_PER_NARRATOR):
            ps = pieces(mine[i]["text"], names, CHUNK_WORDS)
            for j in _spread_idx(len(ps), CHUNKS_PER_CHAPTER):
                v = measures(ps[j]["text"])
                if v:
                    out.setdefault(nm, []).append(v)
    return out


def _scale(profs: Dict[str, List[List[float]]]) -> Tuple[List[float], List[bool]]:
    """Each measure's spread within a narrator (pooled), never below a tenth
    of its spread across them all; and which measures vary at all."""
    allv = [v for vs in profs.values() for v in vs]
    if not allv:
        return [], []
    m = len(allv[0])
    mean_all = [sum(v[k] for v in allv) / len(allv) for k in range(m)]
    total = [sum((v[k] - mean_all[k]) ** 2 for v in allv) / max(1, len(allv) - 1)
             for k in range(m)]
    ss = [0.0] * m
    dof = 0
    for vs in profs.values():
        c = [sum(v[k] for v in vs) / len(vs) for k in range(m)]
        for v in vs:
            for k in range(m):
                ss[k] += (v[k] - c[k]) ** 2
        dof += len(vs) - 1
    within = [ss[k] / dof if dof > 0 else total[k] for k in range(m)]
    keep = [total[k] > 1e-9 for k in range(m)]
    scale = [math.sqrt(max(within[k], (_FLOOR ** 2) * total[k], 1e-9)) for k in range(m)]
    return scale, keep


def _centre(vs: Sequence[Sequence[float]]) -> List[float]:
    return [sum(v[k] for v in vs) / len(vs) for k in range(len(vs[0]))]


def distances(vec: Sequence[float], profs: Dict[str, List[List[float]]]) -> Dict[str, float]:
    """How far the passage's measures are from each narrator's, in their
    within-narrator spreads (0: the same)."""
    scale, keep = _scale(profs)
    if not scale or not any(keep):
        return {}
    out = {}
    for nm, vs in profs.items():
        c = _centre(vs)
        d = [((vec[k] - c[k]) / scale[k]) ** 2 for k in range(len(c)) if keep[k]]
        out[nm] = math.sqrt(sum(d) / len(d))
    return out


def nearest(vec: Optional[Sequence[float]], profs: Dict[str, List[List[float]]]) -> str:
    """The narrator whose telling the measures are nearest; "" when there is
    no measure, fewer than two narrators, or two are equally near."""
    if not vec or len(profs) < 2:
        return ""
    ranked = sorted((d, nm) for nm, d in distances(vec, profs).items())
    if len(ranked) < 2 or abs(ranked[0][0] - ranked[1][0]) < 1e-9:
        return ""
    return ranked[0][1]


def measure_alike(profs: Dict[str, List[List[float]]]) -> List[Tuple[str, str]]:
    """Pairs of narrators whose chapters measure the same (the scan cannot
    tell them apart whatever the passage)."""
    scale, keep = _scale(profs)
    names = list(profs)
    out = []
    if not scale or not any(keep):
        return [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]
    centres = {nm: _centre(vs) for nm, vs in profs.items()}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            d = [((centres[a][k] - centres[b][k]) / scale[k]) ** 2
                 for k in range(len(scale)) if keep[k]]
            if math.sqrt(sum(d) / len(d)) < ALIKE_DISTANCE:
                out.append((a, b))
    return out


# ── The material ───────────────────────────────────────────────────────

def material(project: Any, passage: Optional[cp.Passage], chapter: Any = None,
             text: str = "", chs: Optional[Sequence[Dict[str, Any]]] = None,
             n: int = PASSAGES) -> Dict[str, Any]:
    """The chapters, the narrators, the passages with their answer key, and
    this passage. ``enough`` is False when ``why_not`` says what is needed."""
    chs = list(chs if chs is not None else chapters(project, chapter, text))
    names = narrators(chs)
    why = why_not(project, chs)
    mat: Dict[str, Any] = {"chapters": chs, "names": names, "enough": not why, "why": why,
                           "rows": [], "left_out": [], "speakers": names, "measured": [],
                           "where": manuscript_word(project),
                           "chapter_word": chapter_word(project),
                           "chapters_word": chapter_word(project, plural=True)}
    if not mat["enough"]:
        return mat
    chosen, left_out = take(chs, n)
    rows = []
    for i, p in enumerate(chosen, 1):
        rows.append({"n": i, "line": p["text"], "tagged": p["tagged"], "chosen": "",
                     "why": "", "scored": True, "chapter_id": p["chapter_id"],
                     "title": p["title"], "quote": p["quote"], "start": p["start"],
                     "end": p["start"] + len(p["quote"])})
    mat.update(rows=rows, left_out=left_out, here=here(passage, chapter, chs, names))
    return mat


def here(passage: Optional[cp.Passage], chapter: Any, chs: Sequence[Dict[str, Any]],
         names: Sequence[str]) -> Dict[str, Any]:
    """This passage: its narration (names hidden), how many words, and its
    chapter's narrator (the answer key, "" when the plan names none)."""
    cid = getattr(chapter, "id", "") or ""
    planned = next((c["narrator"] for c in chs if c["id"] == cid), "")
    text = hide(passage.text, names) if passage is not None else ""
    return {"text": text, "words": _words(text), "planned": planned, "chosen": "", "why": "",
            "what": passage.what() if passage is not None else "",
            "measured": bool(measures(text)) if text else False}


def scan_here(mat: Dict[str, Any], chapter: Any = None) -> None:
    """The scan's answer to *This passage*: the narrators measured from every
    chapter but the open one."""
    h = mat.get("here")
    if not h or not h.get("measured"):
        return
    cid = getattr(chapter, "id", "") or ""
    profs = profiles(mat["chapters"], skip=(cid,) if cid else (), names=mat["names"])
    h["chosen"] = nearest(measures(h["text"]), profs) or cp.UNSURE
    h["compared"] = sorted(profs)


def scan_rows(mat: Dict[str, Any]) -> None:
    """The scan's pick for each passage (UNSURE where it can't tell), each
    against the narrators measured without the passage's own chapter."""
    measured = set()
    cache: Dict[str, Dict[str, List[List[float]]]] = {}
    for r in mat["rows"]:
        cid = r["chapter_id"]
        if cid not in cache:
            cache[cid] = profiles(mat["chapters"], skip=(cid,), names=mat["names"])
        profs = cache[cid]
        measured |= set(profs)
        r["scored"] = r["tagged"] in profs
        r["chosen"] = (nearest(measures(r["line"]), profs) or cp.UNSURE) if r["scored"] else ""
    mat["measured"] = [nm for nm in mat["names"] if nm in measured]


def _result(by: str, passage: Optional[cp.Passage], chapter: Any, mat: Dict[str, Any],
            notice: str = "", model: str = "", **more: Any) -> Dict[str, Any]:
    from src.ai import who_said_it as ws
    rows = mat["rows"]
    more.setdefault("left_out_words", _left_out_words(mat))
    res = ct.result(NARRATION, by, passage, chapter, model=model, items=rows, notice=notice,
                    speakers=list(mat["names"]), measured=list(mat["measured"]),
                    left_out=list(mat["left_out"]), where=mat.get("where", "manuscript"),
                    chapter_word=mat.get("chapter_word", "chapter"),
                    chapters_word=mat.get("chapters_word", "chapters"),
                    here={k: v for k, v in (mat.get("here") or {}).items() if k != "text"},
                    **more)
    res.update(ws.score(rows, mat["measured"] or mat["names"]))
    return res


def _left_out_words(mat: Dict[str, Any]) -> str:
    ch = mat.get("chapter_word", "chapter")
    return f"Not asked about (only one {ch} to compare with)"


# ── Without a model (T1) ───────────────────────────────────────────────

def plain_narration(project: Any, passage: Optional[cp.Passage], chapter: Any = None,
                    notice: str = "", text: str = "",
                    chs: Optional[Sequence[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """The scan, named as one; or, where it cannot run or is below two in
    five, the passages for the writer to try (T1.3), with why."""
    mat = material(project, passage, chapter, text, chs)
    if not mat["enough"]:
        return _result(ct.SCAN, passage, chapter, mat, notice=notice, empty=mat["why"],
                       scan="off")
    if not pn.narration_scan_meets():
        for r in mat["rows"]:
            r["scored"] = False
        return _result(ct.SCAN, passage, chapter, mat, notice=notice, scan="off",
                       empty=("The scan is right less than two in five on the marked "
                              "passages, so it is not shown. Try it yourself below."))
    scan_rows(mat)
    scan_here(mat, chapter)
    res = _result(ct.SCAN, passage, chapter, mat, notice=notice,
                  figure=pn.narration_scan_figure())
    res["alike"] = _with_measured_alike(res["alike"], mat, chapter)
    return res


def _with_measured_alike(alike: List[List[Any]], mat: Dict[str, Any],
                         chapter: Any = None) -> List[List[Any]]:
    have = {tuple(sorted(p[:2])) for p in alike}
    profs = profiles(mat["chapters"], names=mat["names"])
    for a, b in measure_alike(profs):
        if tuple(sorted((a, b))) not in have:
            alike.append([a, b, 0])
    return alike


def scan_score(project: Any, passage: Optional[cp.Passage], chapter: Any = None,
               text: str = "") -> Optional[Dict[str, Any]]:
    """The scan's score on the same passages (to set beside a model's or the
    writer's), or None when the scan cannot run."""
    if not pn.narration_scan_meets():
        return None
    mat = material(project, passage, chapter, text)
    if not mat["enough"] or not mat["rows"]:
        return None
    scan_rows(mat)
    from src.ai import who_said_it as ws
    return ws.score(mat["rows"], mat["measured"] or mat["names"])["score"]


# ── With a model ───────────────────────────────────────────────────────

def samples(chs: Sequence[Dict[str, Any]], narrator: str, avoid: Sequence[str],
            names: Sequence[str], compact: bool) -> List[str]:
    """Two pieces of the narrator's telling (one compact) of about 120 words
    (80 compact), from chapters none of the passages came from."""
    k = pn.SAMPLES_COMPACT if compact else pn.SAMPLES_FULL
    size = pn.SAMPLE_WORDS_COMPACT if compact else pn.SAMPLE_WORDS_FULL
    mine = [c for c in chs if c["narrator"] == narrator and c["id"] not in avoid]
    if not mine:
        return []
    found: List[str] = []
    picks = _spread_idx(len(mine), k)
    for i in picks:
        ps = pieces(mine[i]["text"], names, size)
        if ps:
            found.append(trim(ps[len(ps) // 2]["text"], size))
    if len(found) < k:                          # one chapter: two pieces of it
        ps = pieces(mine[picks[0]]["text"], names, size)
        for j in _spread_idx(len(ps), k):
            t = trim(ps[j]["text"], size)
            if t not in found:
                found.append(t)
    return found[:k]


def ask(llm: Any, mat: Dict[str, Any], compact: bool, chapter: Any = None) -> Dict[str, Any]:
    """Prompt 15 on the material's passages (the app's and the scorer's),
    with *This passage* last when there is one: fills each sent row's
    ``chosen`` and ``why``; returns what the card counts. Raises
    ``cp.Unreadable``."""
    n_narr = pn.NARRATORS_COMPACT if compact else pn.NARRATORS_FULL
    n_pass = pn.PASSAGES_COMPACT if compact else pn.PASSAGES_FULL
    chs, names = mat["chapters"], mat["names"]
    count = {nm: sum(1 for c in chs if c["narrator"] == nm) for nm in names}
    asked = sorted(names, key=lambda nm: -count[nm])[:n_narr]
    asked = [nm for nm in names if nm in asked]
    not_asked = [nm for nm in names if nm not in asked]
    cid = getattr(chapter, "id", "") or ""
    rows = [r for r in mat["rows"] if r["tagged"] in asked]
    for r in mat["rows"]:
        if r["tagged"] not in asked:
            r["scored"] = False
    sent, cut = rows[:n_pass], max(0, len(rows) - n_pass)
    for r in rows[n_pass:]:
        r["scored"] = False
        r["cut"] = True
    # A narrator whose every other chapter holds a passage gives one back for
    # their samples: a passage's own chapter is never among them.
    for nm in asked:
        theirs = [c["id"] for c in chs if c["narrator"] == nm and c["id"] != cid]
        used = {r["chapter_id"] for r in sent if r["tagged"] == nm}
        if theirs and set(theirs) <= used:
            give = min(theirs, key=lambda i: (sum(1 for r in sent if r["chapter_id"] == i), i))
            for r in [r for r in sent if r["chapter_id"] == give]:
                r["scored"] = False
                r["cut"] = True
                cut += 1
            sent = [r for r in sent if r["chapter_id"] != give]
    avoid = {r["chapter_id"] for r in sent} | ({cid} if cid else set())
    narr = [(nm, samples(chs, nm, sorted(avoid), names, compact)) for nm in asked]
    narr = [(nm, s) for nm, s in narr if s]
    listed = [nm for nm, _s in narr]
    for r in sent:
        r["scored"] = r["tagged"] in listed
    texts = [r["line"] for r in sent]
    h = mat.get("here") or {}
    with_here = bool(h.get("text")) and h.get("words", 0) >= 20
    if with_here:
        texts.append(trim(h["text"]))
    system, user = pn.narration_prompt(narr, texts, compact)
    got = pn.parse_narration(ct._ask(llm, NARRATION, system, user), len(texts), listed, compact)
    for i, r in enumerate(sent, 1):
        r["chosen"] = got["picks"].get(i, "")
        r["why"] = got["why"].get(i, "")
    if with_here:
        h["chosen"] = got["picks"].get(len(texts), "") or cp.UNSURE
        h["why"] = got["why"].get(len(texts), "")
        h["compared"] = listed
    mat["measured"] = listed
    return {"unknown": got["unknown"], "dropped_lines": got["dropped"], "cut": cut,
            "not_asked": not_asked}


def model_narration(llm: Any, project: Any, passage: Optional[cp.Passage], chapter: Any = None,
                    text: str = "") -> Dict[str, Any]:
    """Prompt 15. Raises ``cp.Unreadable`` (and whatever the model raises)."""
    mat = material(project, passage, chapter, text)
    if not mat["enough"] or not mat["rows"]:
        return plain_narration(project, passage, chapter, text=text, chs=mat["chapters"])
    compact = ct.is_compact(llm)
    more = ask(llm, mat, compact, chapter)
    res = _result(ct.MODEL, passage, chapter, mat, model=ct.model_name(llm), compact=compact,
                  **more)
    scan = scan_score(project, passage, chapter, text)
    if scan:
        res["scan_score"] = scan
    return res
