"""Pacing and tension, on a passage (piece C.16; tests_tab.md T1 to T11; prompt
18 in ``prompts_pace``).

Asked for by the writer (28 Nov 2026), one of the eight. The book check
measures pacing chapter by chapter (``readiness_checks.structure.pacing``,
the Critique's Pacing measures) and the tension curve rates each scene
(7.2's ``scene_tension``); this asks the same of the highlight or the scene
at the cursor. It is the book check's own tools asked about a passage
(tests_tab.md, *The four the book check already does*): no second copy of a
measure or a scale, nothing counted toward readiness.

* **The measures, every tier** (``measures``, ``strip``): sentence length
  and paragraph length (``pacing_analyzer.analyze_text``), the share of
  dialogue (``dialogue_craft.dialogue_share``), for the passage, the open
  chapter and the manuscript that holds it (``senses.book_of``, the live
  chapter's words; worked out when asked and kept in memory only), and the
  genre's published figures where a baseline is set (P.3,
  ``genre_baseline.line``). A Video series or Podcast: the words as heard
  (``script_marks.mask``), in seconds at the project's pace. Measures, not a
  judgement.
* **Tension** (a model): when the tension curve's stored reading for the
  chapter is current and the passage is one or more whole scenes
  (``curve``), it is shown "from the tension curve", with no call
  (``from_curve``). Otherwise prompt 18 (``model_pace``): a tension per
  paragraph on the curve's 1 to 5, the peak, each lull, the shape.
* **An article** (Editorial series, Journalism) has no tension reading: the
  test is "Pacing", and no model is asked (``reads_tension``).
* **Stored**: a model's reading as C.1's (kind ``"pace"``: the tensions, the
  peak, the lulls, the shape); the measures nothing (their keys start with
  ``_``, so ``character_tests.store`` leaves them out; the card works them
  out again from the words). The tension curve's own store is never written.

Nothing here changes the text (rule 5) or counts toward readiness. No Qt.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import prompts_pace as pp

PACE = "pace"
TITLE, ARTICLE_TITLE = "Pacing and tension", "Pacing"
CELLS = 30                       # the strip's most marks; more paragraphs share a mark
SCAN_CANNOT = ("Where the tension rises and lets go, paragraph by paragraph: a model reads the "
               "tension.")
MEASURES_LINE = "Measures, not a judgement: shorter sentences and paragraphs read faster."
_HEADING = re.compile(r"^[ \t]*#{1,6}[ \t][^\n]*", re.M)     # a Markdown heading line


# ── The kind ───────────────────────────────────────────────────────────

def article(project: Any) -> bool:
    """Editorial series and Journalism: an article, which has no tension
    reading (tests_tab.md, *Kinds*)."""
    try:
        from src.models import project_kind as pk
        return pk.kind_of(project) in pk.ALWAYS_TRUE
    except Exception:
        return False


def reads_tension(project: Any) -> bool:
    return not article(project)


def title(project: Any) -> str:
    return ARTICLE_TITLE if article(project) else TITLE


def spoken(project: Any) -> bool:
    """A Video series or a Podcast: shown in seconds at the project's pace."""
    try:
        from src.data import script_marks
        return script_marks.applies(project)
    except Exception:
        return False


def chapter_word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter")
    except Exception:
        return "chapter"


def pace_of(project: Any) -> int:
    """Spoken words a minute (F.3's pace, as F.6 reads it)."""
    from src.ai import hook_retention as hr
    return hr.pace(project) or 150


# ── The measures ───────────────────────────────────────────────────────

def _heard(project: Any, text: str) -> str:
    """The words as heard (cues, labels and headings blanked, offsets kept);
    any other kind's text as it is."""
    try:
        from src.data import script_marks
        text = script_marks.mask(project, text or "")
    except Exception:
        text = text or ""
    # A heading line ("## What the contract says") is not prose: not measured.
    return _HEADING.sub(lambda m: " " * len(m.group(0)), text)



def _paragraphs(text: str) -> List[Tuple[int, str]]:
    return cp.split_paragraphs(text)


def measures(project: Any, text: str) -> Optional[Dict[str, Any]]:
    """{words, sentences, sentence (average words), paragraphs, paragraph
    (average words), dialogue (0 to 1)} for ``text``, counted as the
    Critique's pacing measures count them (``pacing_analyzer``); None when
    there are no words."""
    from src.ai import dialogue_craft, pacing_analyzer
    heard = _heard(project, text)
    stats = pacing_analyzer.analyze_text(heard)
    if not stats:
        return None
    paras = [p for _o, p in _paragraphs(heard) if pacing_analyzer.analyze_text(p)]
    words = int(stats["token_count"])
    return {"words": words, "sentences": int(stats["sentence_count"]),
            "sentence": float(stats["avg_sentence_length"]),
            "paragraphs": len(paras), "paragraph": words / len(paras) if paras else float(words),
            "dialogue": float(dialogue_craft.dialogue_share(heard))}


def strip(project: Any, passage: cp.Passage) -> List[Dict[str, Any]]:
    """One row per paragraph of the passage: {n, start, end (in the passage),
    words, sentence (average words; 0 for a paragraph with none, a cue)}."""
    from src.ai import pacing_analyzer
    heard = _heard(project, passage.text)
    out = []
    for n, (off, words) in enumerate(passage.paragraphs, 1):
        stats = pacing_analyzer.analyze_text(heard[off:off + len(words)])
        out.append({"n": n, "start": off, "end": off + len(words),
                    "words": int(stats.get("token_count", 0)) if stats else 0,
                    "sentence": float(stats.get("avg_sentence_length", 0.0)) if stats else 0.0})
    return out


_BOOK: Dict[Tuple[str, str, str], Optional[Dict[str, Any]]] = {}


def manuscript(project: Any, chapter_id: str, live: str = "") -> Optional[Dict[str, Any]]:
    """The measures of the whole manuscript holding the chapter (a novella's
    own), the open chapter's words as the editor has them, with
    ``chapters`` and ``word`` ("manuscript", or the kind's or a novella's
    own word); None when it has one chapter with words or none. Kept in
    memory only, for as long as the words are the same."""
    if project is None:
        return None
    try:
        from src.ai import senses
        scope, chapters = senses.book_of(project, chapter_id, live)
    except Exception as e:
        print(f"[tests] {e}")
        return None
    texts = [t for _c, t in chapters if (t or "").strip()]
    if len(texts) < 2:
        return None
    key = (str(getattr(project, "project_path", "") or id(project)), str(scope or ""),
           cp.fingerprint("\x00".join(texts)))
    if key in _BOOK:
        return _BOOK[key]
    from src.ai import senses
    got = measures(project, "\n\n".join(texts))
    if got is not None:
        got = dict(got, chapters=len(texts), word=senses.manuscript_word(project, scope))
    _BOOK.clear()                                # one manuscript at a time is enough
    _BOOK[key] = got
    return got


def genre_lines(project: Any, chapter: Any) -> List[str]:
    """The genre's published figures for sentence length and dialogue,
    where a baseline is set (P.3); [] for a kind not compared with novels."""
    if project is None:
        return []
    try:
        from src.ai import genre_baseline as gb
        from src.data import kind_checks
        from src.data.publishing_goal import publishing_goal
        scope = None
        cid = getattr(chapter, "id", "") or ""
        if cid:
            try:
                scope, _ch = project.find_chapter_with_scope(cid)
            except Exception:
                scope = None
        genre = kind_checks.genre_for(project, publishing_goal(project, scope).genre)
        if not genre:
            return []
        return [gb.line(genre, m) for m in ("sentence_length", "dialogue_share")
                if gb.usable(genre, m) is not None and gb.line(genre, m)]
    except Exception as e:
        print(f"[tests] {e}")
        return []


def all_measures(project: Any, passage: cp.Passage, chapter: Any,
                 text: str) -> Dict[str, Any]:
    """Everything the card draws, worked out now (never stored): {here,
    chapter, book, strip, genre, spoken, pace}."""
    text = text or passage.text
    cid = getattr(chapter, "id", "") or ""
    return {"here": measures(project, passage.text), "chapter": measures(project, text),
            "book": manuscript(project, cid, text) if cid else None,
            "strip": strip(project, passage), "genre": genre_lines(project, chapter),
            "spoken": spoken(project), "pace": pace_of(project) if spoken(project) else 0,
            "chapter_word": chapter_word(project)}


def _extremes(passage: cp.Passage, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The paragraphs with the longest and the shortest sentences (Go to),
    when the passage has two or more with words."""
    have = [r for r in rows if r["words"]]
    if len(have) < 2:
        return []
    slow = max(have, key=lambda r: r["sentence"])
    fast = min(have, key=lambda r: r["sentence"])
    if slow["sentence"] == fast["sentence"]:
        return []
    out = []
    for field, r in (("slow", slow), ("fast", fast)):
        out.append({"field": field, "para": r["n"], "sentence": round(r["sentence"], 1),
                    "quote": " ".join(passage.text[r["start"]:r["end"]].split()[:10])
                    .strip('"“”'),                # the card puts its own marks round it
                    "start": passage.start + r["start"], "end": passage.start + r["end"]})
    return out


# ── The tension curve's stored reading (no call) ───────────────────────

def curve(project: Any, passage: cp.Passage, chapter: Any,
          text: str) -> Optional[Dict[str, Any]]:
    """The tension curve's ratings of the scenes the passage is made of, when
    they were made from the chapter as it is now and the passage is one or
    more whole scenes: {model, short, scenes: [{n, value, why, start, end,
    quote}]} (offsets in the chapter). None otherwise."""
    cid = getattr(chapter, "id", "") or ""
    if project is None or not cid or not text or not reads_tension(project):
        return None
    a, b = passage.start, passage.end
    if not (0 <= a <= b <= len(text)) or text[a:b] != passage.text:
        return None
    try:
        from src.ai import scene_tension
        entry = scene_tension.stored(project, cid, text)
        if not entry:
            return None
        spans = scene_tension.spans(project, cid, text)
    except Exception as e:
        print(f"[tests] the tension curve not read: {e}")
        return None
    values = list(entry.get("values") or [])
    why = list(entry.get("why") or [])
    if len(values) != len(spans):
        return None
    scenes = []
    for n, (s, e) in enumerate(spans, 1):
        seg = text[s:e]
        lo, hi = s + len(seg) - len(seg.lstrip()), s + len(seg.rstrip())
        if hi <= lo or hi <= a or lo >= b:
            continue                              # outside the passage (or empty)
        if lo < a or hi > b or values[n - 1] is None:
            return None                           # a part of a scene: not the curve's
        first = " ".join(text[lo:hi].split()[:8])
        scenes.append({"n": n, "value": int(values[n - 1]),
                       "why": str(why[n - 1] if n - 1 < len(why) else "")[:120],
                       "start": lo, "end": hi, "quote": first})
    if not scenes:
        return None
    model = str(entry.get("model", "") or "the tension curve")
    return {"model": model, "short": ct.short_name(model), "scenes": scenes,
            "of": len(spans)}


def _curve_items(found: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [{"field": "curve", "quote": s["quote"], "start": s["start"],
             "end": s["end"], "value": s["value"],
             "why": s["why"], "scene": s["n"]} for s in found["scenes"]]


def from_curve(project: Any, passage: cp.Passage, chapter: Any,
               text: str) -> Optional[Dict[str, Any]]:
    """With a model chosen: the tension curve's current reading as the card,
    with no new call (not stored again). None when there is none to use."""
    found = curve(project, passage, chapter, text)
    if found is None:
        return None
    m = all_measures(project, passage, chapter, text)
    items = _extremes(passage, m["strip"]) + _curve_items(found)
    return ct.result(PACE, ct.MODEL, passage, chapter, model=found["model"], items=items,
                     from_curve=True, scenes_of=found["of"], test_title=title(project),
                     spoken=m["spoken"], _m=m)


# ── Without a model (T1) ───────────────────────────────────────────────

def plain_pace(project: Any, passage: cp.Passage, chapter: Any = None, notice: str = "",
               text: str = "") -> Dict[str, Any]:
    """The measures (never empty), and the tension curve's current reading
    when there is one."""
    text = text or passage.text
    m = all_measures(project, passage, chapter, text)
    more: Dict[str, Any] = {}
    if m["here"] is None:
        more["empty"] = "No words to measure here."
    items = _extremes(passage, m["strip"])
    found = curve(project, passage, chapter, text) if chapter is not None else None
    if found is not None:
        items += _curve_items(found)
        more["curve"] = {"model": found["model"], "short": found["short"], "of": found["of"]}
    return ct.result(PACE, ct.SCAN, passage, chapter, notice=notice, items=items,
                     test_title=title(project), article=article(project), spoken=m["spoken"],
                     _m=m, **more)


# ── With a model ───────────────────────────────────────────────────────

def read(llm: Any, passage: cp.Passage, compact: bool) -> Dict[str, Any]:
    """Prompt 18 on a passage (the app's and the scorer's): the parsed
    answer, offsets in the passage. Raises ``cp.Unreadable``."""
    system, user = pp.pace_prompt(passage.numbered(), len(passage.paragraphs), compact)
    return pp.parse_pace(ct._ask(llm, PACE, system, user), passage, compact)


def model_pace(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
               text: str = "") -> Dict[str, Any]:
    """Prompt 18 on the highlight or the scene at the cursor, with the
    measures. An article gets the measures only (no call). Raises
    ``cp.Unreadable`` (and whatever the model raises)."""
    text = text or passage.text
    if not reads_tension(project):
        return plain_pace(project, passage, chapter, text=text)
    compact = ct.is_compact(llm)
    got = read(llm, passage, compact)
    m = all_measures(project, passage, chapter, text)
    items = _extremes(passage, m["strip"])
    if got["peak"]:
        p = got["peak"]
        items.append(dict(p, field="peak", start=passage.start + p["start"],
                          end=passage.start + p["end"]))
    for lull in got["lulls"]:
        items.append(dict(lull, field="lull", start=passage.start + lull["start"],
                          end=passage.start + lull["end"]))
    return ct.result(PACE, ct.MODEL, passage, chapter, model=ct.model_name(llm), items=items,
                     tension=got["tension"], moves=got["moves"], shape=got["shape"],
                     grouped=got["grouped"], lull_none=got["lull_none"],
                     flat=pp.flat_and_low(got), compact=compact, dropped=got["dropped"],
                     test_title=title(project), spoken=m["spoken"], _m=m)


def measures_again(res: Dict[str, Any], project: Any, chapter: Any,
                   text: str) -> Optional[Dict[str, Any]]:
    """A kept reading's measures, worked out again from the words (they are
    never stored); None when the words have changed or are gone."""
    a, b = res.get("start", -1), res.get("end", -1)
    if not text or a is None or b is None or a < 0 or b <= a or b > len(text):
        return None
    if not ct.is_current(res, text):
        return None
    passage = cp.Passage(text[a:b], a, bool(res.get("at_cursor")), res.get("title", ""))
    return all_measures(project, passage, chapter, text)


# ── Drawing the strip (shared by the card) ─────────────────────────────

BLOCKS = "▁▂▃▄▅▆▇█"


def cells(values: List[Optional[float]]) -> Tuple[List[Optional[float]], int]:
    """At most ``CELLS`` marks: (the values, averaged where paragraphs share a
    mark, and how many paragraphs each mark is)."""
    n = len(values)
    per = max(1, math.ceil(n / CELLS))
    if per == 1:
        return list(values), 1
    out: List[Optional[float]] = []
    for i in range(0, n, per):
        got = [v for v in values[i:i + per] if v is not None]
        out.append(sum(got) / len(got) if got else None)
    return out, per


def sentence_block(avg: Optional[float]) -> str:
    """One mark for a paragraph's sentences: a step for every 5 words."""
    if not avg:
        return "·"
    return BLOCKS[max(0, min(len(BLOCKS) - 1, int(avg // 5)))]


def tension_block(value: Optional[float]) -> str:
    """One mark for a tension on the curve's 1 to 5."""
    if value is None:
        return "·"
    v = max(pp.LOWEST, min(pp.HIGHEST, float(value)))
    return BLOCKS[int(round((v - pp.LOWEST) * (len(BLOCKS) - 1) / (pp.HIGHEST - pp.LOWEST)))]
