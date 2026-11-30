"""Tone (piece C.8; tests_tab.md T1 to T11; prompt 12).

The passage's mood as a reader meets it, from the narration's words, its
rhythm and its images. Asked for by the writer (28 Nov 2026): "tone is
separate from emotion. tone is more about a passage and emotion is about
character emotional state." So this reads the passage, never a person:
C.1's Emotion stays the characters'. Offered for every kind (in a true
story under 📄 Passage ▾).

* **With a model:** prompt 12, given the numbered paragraphs and nothing
  else (never the planned tone, so its reading is blind): the tone and its
  strength, what sets it (words, rhythm or image) with Go to, where it
  turns (a strip of the paragraphs), and what pulls against it.
* **Your plan:** the chapter plan's Tone field (``planning.tone``, free
  text), read through prompt 12's synonyms and families
  (``character_prompts.plan_tones``). When the reading is not the planned
  tone or one of its family, "reads as ominous; your plan says
  lighthearted", a note with Right · Not right (``plan_note``). An empty
  field: nothing compared, and one line that opens the plan. The plan is
  read when the card is drawn, never copied into a reading; nothing is
  written to it (the Tone field is the writer's).
* **The characters:** when C.1 has a current Emotion reading of these words
  (``character_tests.latest``), one line, "Mara feels calm; the passage
  reads ominous". Information, never a note (``feelings_line``).
* **Without a model:** the scan (``character_prompts.scan_tone``): the tone
  words of a short list per tone, in the narration only, and for tense and
  urgent the rhythm; it names the likeliest tone and the words that suggest
  it, with no strength. Shown only at two in five on
  ``benchmark/characters/tone.json`` (T6); below that the card shows the
  plan's tone and the rhythm figures as "what the text shows" (by "Your
  notes").
* **The rhythm** (``rhythm``): measured as the voice fingerprint (V.1)
  measures it, with ``writer_voice``'s sentences of the narration: the
  average sentence length, the longest run of short sentences, the dashes
  and the ellipses. Shown in every tier without a model.

Every result has ``character_tests.result``'s shape, kind ``"tone"``; its
``items`` are the quotes (``field`` "word", "set", "shift" or "against",
``quote``, ``start``/``end`` in the chapter, ``para``). Nothing changes the
text; a scan is never stored (T9); a model's reading is kept as C.1's.
No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

TONE = "tone"
SCAN_CANNOT = "How strong it is, where it turns and what pulls against it: a model reads this."
TEXT_SHOWS = "What the text shows; a model reads the tone."
UNKNOWN_PLAN = "not one of the tones the app knows, so nothing is compared"
NO_TONE = "The scan finds no word or rhythm here that suggests a tone."
WORDS_SHOWN = 4                  # the scan's words with Go to; the rest are listed
HOW_WORDS = {"WORDS": "words", "RHYTHM": "rhythm", "IMAGE": "image"}


def _chapter_word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter")
    except Exception:
        return "chapter"


def no_plan_line(project: Any) -> str:
    """"Set a tone in the chapter's plan to compare" (the kind's word)."""
    return f"Set a tone in the {_chapter_word(project)}'s plan to compare."


# ── The rhythm (no model) ──────────────────────────────────────────────

def rhythm(text: str) -> Dict[str, Any]:
    """The narration's rhythm, as V.1's fingerprint measures it (dialogue
    left out; ``writer_voice``'s sentences of two words or more): {sentences,
    mean (words a sentence), short (under 8 words), longest_run (short
    sentences in a row), run_para (the paragraph where that run starts, or
    0), dashes, ellipses}."""
    from src.ai import writer_voice as wv
    paras = cp.split_paragraphs(text)
    sentences: List[Tuple[int, int]] = []            # (words, paragraph)
    dashes = ellipses = 0
    for n, (_o, para) in enumerate(paras, 1):
        prose = wv._narration_only(para)
        dashes += len(wv._PUNCT_PATTERNS["em-dashes"].findall(prose))
        ellipses += len(wv._PUNCT_PATTERNS["ellipses"].findall(prose))
        for s in wv._sentences(prose):
            words = len(wv._words(s))
            if words >= 2:
                sentences.append((words, n))
    run = best = best_para = 0
    start_para = 0
    for words, para in sentences:
        if words < cp.SHORT_WORDS:
            if run == 0:
                start_para = para
            run += 1
            if run > best:
                best, best_para = run, start_para
        else:
            run = 0
    count = len(sentences)
    mean = round(sum(w for w, _p in sentences) / count, 1) if count else 0.0
    return {"sentences": count, "mean": mean,
            "short": sum(1 for w, _p in sentences if w < cp.SHORT_WORDS),
            "longest_run": best, "run_para": best_para if best >= cp.SHORT_RUN else 0,
            "dashes": dashes, "ellipses": ellipses}


def rhythm_line(r: Dict[str, Any]) -> str:
    """"Sentences average 9 words (12 sentences of narration); 4 short ones in
    a row from paragraph 3; 2 dashes, 1 ellipsis"."""
    if not r or r.get("sentences", 0) < 2:
        return "Too little narration here to measure its rhythm."
    n = r["sentences"]
    bits = [f"sentences average {r['mean']:g} words ({n} sentence{'s' if n != 1 else ''} "
            "of narration)"]
    if r.get("run_para"):
        bits.append(f"{r['longest_run']} short ones in a row from paragraph {r['run_para']}")
    elif r.get("short"):
        bits.append(f"{r['short']} short (under {cp.SHORT_WORDS} words)")
    marks = []
    for key, one, many in (("dashes", "dash", "dashes"), ("ellipses", "ellipsis", "ellipses")):
        k = int(r.get(key, 0) or 0)
        if k:
            marks.append(f"{k} {one if k == 1 else many}")
    if marks:
        bits.append(", ".join(marks))
    line = "; ".join(bits)
    return line[0].upper() + line[1:] + "."


# ── Your plan, and the characters ──────────────────────────────────────

def planned_of(chapter: Any) -> str:
    """The chapter plan's Tone field, as the writer wrote it."""
    plan = getattr(chapter, "planning", None)
    return (getattr(plan, "tone", "") or "").strip() if plan is not None else ""


def matches_plan(tone: str, planned: str) -> Optional[bool]:
    """True when ``tone`` is a planned tone or one of its family; None when
    the plan has no tone, or none the app knows ("a slow build"): nothing is
    compared."""
    tones = [t for t in cp.plan_tones(planned) if not t.startswith(cp.OTHER)]
    if not tones or not tone:
        return None
    return any(cp.alike(tone, t) for t in tones)


def tone_words(tone: str) -> str:
    """A tone as the card says it ("other: hushed" → "hushed")."""
    return tone[len(cp.OTHER):] if tone.startswith(cp.OTHER) else tone


def plan_note(tone: str, planned: str) -> str:
    """"reads as ominous; your plan says lighthearted", or "" when they
    agree or the plan has no tone."""
    if matches_plan(tone, planned) is not False:
        return ""
    return f"reads as {tone_words(tone)}; your plan says {planned}"


def feelings_line(project: Any, res: Dict[str, Any], text: str) -> str:
    """"Mara feels calm; the passage reads ominous", from C.1's current
    Emotion reading of these words ("" when there is none). Information,
    never a note."""
    tone = res.get("tone") or ""
    if not tone or project is None:
        return ""
    emo = ct.latest(project, res.get("chapter_id", ""), ct.EMOTION, text,
                    res.get("start", -1), res.get("end", -1))
    if emo is None:
        return ""
    felt = [(i.get("name", ""), cp.emotion_of(i.get("emotion", "")))
            for i in emo.get("items") or [] if i.get("name") and i.get("emotion")]
    felt = [(n, e[len(cp.OTHER):] if e.startswith(cp.OTHER) else e) for n, e in felt if e]
    if not felt:
        return ""
    said = f"{felt[0][0]} feels {felt[0][1]}"
    if len(felt) > 1:
        said += "".join(f", {n} {e}" for n, e in felt[1:-1]) + f" and {felt[-1][0]} " \
                                                               f"{felt[-1][1]}"
    who = emo.get("short") or emo.get("model") or "the model"
    return f"{said}; the passage reads {tone_words(tone)} ({who}'s emotion reading)"


# ── Without a model (T1) ───────────────────────────────────────────────

def _to_chapter(items: List[Dict[str, Any]], start: int) -> List[Dict[str, Any]]:
    out = []
    for i in items:
        i = dict(i)
        if i.get("start", -1) is not None and i.get("start", -1) >= 0:
            i["start"] += start
            i["end"] += start
        out.append(i)
    return out


def plain_tone(project: Any, passage: cp.Passage, chapter: Any = None,
               notice: str = "") -> Dict[str, Any]:
    """The scan (named as one) when it has earned its place (T6), else the
    plan and the rhythm figures ("Your notes"); never empty."""
    r = rhythm(passage.text)
    if not cp.tone_scan_meets():
        return ct.result(TONE, ct.NOTES_BY, passage, chapter, notice=notice, rhythm=r,
                         scan="off", figure=cp.tone_scan_figure())
    tone, hits = cp.scan_tone(passage.text, r)
    items = [{"field": "word", "quote": h.word, "start": h.start, "end": h.end,
              "para": passage.paragraph_at(h.start)} for h in hits]
    more = {} if tone else {"none": NO_TONE}
    return ct.result(TONE, ct.SCAN, passage, chapter, notice=notice, tone=tone,
                     items=_to_chapter(items, passage.start), rhythm=r,
                     paras=len(passage.paragraphs), figure=cp.tone_scan_figure(), **more)


# ── With a model ───────────────────────────────────────────────────────

def sent(passage: cp.Passage, compact: bool) -> Tuple[str, int, int]:
    """(numbered paragraphs sent, how many, how many left out)."""
    limit = cp.TONE_PARAS_COMPACT if compact else cp.TONE_PARAS_FULL
    paras = passage.paragraphs[:limit]
    numbered = "\n".join(f"[{n}] {p}" for n, (_o, p) in enumerate(paras, 1))
    return numbered, len(paras), len(passage.paragraphs) - len(paras)


def read(llm: Any, passage: cp.Passage, compact: bool) -> Dict[str, Any]:
    """Prompt 12 on a passage (the app's and the scorer's): the parsed
    reading (offsets in the passage) and ``count``/``cut``. Raises
    ``cp.Unreadable``."""
    numbered, count, cut = sent(passage, compact)
    system, user = cp.tone_prompt(numbered, compact)
    got = cp.parse_tone(ct._ask(llm, TONE, system, user), passage, compact, count=count)
    got["count"], got["cut"] = count, cut
    return got


def model_tone(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
               text: str = "") -> Dict[str, Any]:
    """Prompt 12, blind to the planned tone. Raises ``cp.Unreadable`` (and
    whatever the model raises)."""
    compact = ct.is_compact(llm)
    got = read(llm, passage, compact)
    items: List[Dict[str, Any]] = []
    for s in got["set_by"]:
        items.append({"field": "set", "quote": s["quote"], "start": s["start"], "end": s["end"],
                      "para": s["para"], "how": s["how"]})
    shifts = []
    for s in got["shifts"]:
        shifts.append({"para": s["para"], "before": s["before"], "after": s["after"],
                       "item": len(items)})
        items.append({"field": "shift", "quote": s["quote"], "start": s["start"],
                      "end": s["end"], "para": s["para"]})
    for a in got["against"]:
        items.append({"field": "against", "quote": a["quote"], "start": a["start"],
                      "end": a["end"], "para": a["para"], "why": a["why"]})
    return ct.result(TONE, ct.MODEL, passage, chapter, model=ct.model_name(llm),
                     items=_to_chapter(items, passage.start), compact=compact,
                     tone=got["tone"], strength=got["strength"], also=got["also"],
                     shifts=shifts, paras=got["count"], cut=got["cut"],
                     dropped=got["dropped"])
