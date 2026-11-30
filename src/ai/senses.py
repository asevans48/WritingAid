"""Senses (piece C.11; tests_tab.md T1 to T11; prompt 21).

Which of the five senses a passage uses, and which it never does: sight,
sound, smell, taste and touch, counted **in the narration** (the dialogue
blanked, ``character_prompts.narration_spans``), sentence by sentence.

* **The word lists are P.2b's** (``style_reports_more.SENSES``, the lists
  behind the Sensory detail check and the Style checks summary's mix of
  senses): there is one copy of them, kept there.
* **The scan** (every tier's main result): for each sense, how many of the
  narration's sentences use it; which senses each paragraph uses (the
  strip); the senses never used here; the words themselves, each with its
  place in the chapter for Go to.
* **Across the manuscript** (``across``): the same shares for the whole
  open manuscript (the one that holds this chapter, a novella's own), worked
  out when the writer asks, kept in memory only (``_ACROSS``), never stored.
* **With a model** (``model_senses``): prompt 21 (``prompts_senses``) is
  given the sentences that hold a sense word, and nothing else, and sorts
  each word into a real sense or a figure of speech ("a cold stare"); a
  figure is taken out of the counts and listed under "figures of speech,
  not counted". One call. A word beyond the prompt's limit keeps the scan's
  sense (the card says how many).
* **Information, not a flag.** A scene with one sense is not a mistake:
  nothing here is a note, counts toward readiness or appears in the
  Critique. Nothing is stored in any tier (T9): the result lives on the
  card for the session. Nothing changes the text (T10).

Every result has ``character_tests.result``'s shape, kind ``"senses"``; its
``items`` are the words (``field`` "word", or "figure" once a model has
said so; ``sense``; ``quote``; ``start``/``end`` in the chapter; ``para``;
``sentence``, the narration sentence's number in the passage). No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

SENSES = "senses"
FIGURE = "figure"
SHOWN_WORDS = 4                  # each sense's words with Go to; the rest are listed
SHOWN_PARAS = 40                 # the strip's paragraphs
NO_SENSE_WORD = "No word of sight, sound, smell, taste or touch in the narration here."
NO_NARRATION = "No narration here: the dialogue is left out, so there is nothing to count."
NOT_A_FLAG = "Information, not a flag: a scene that uses one sense is not a mistake."
SCAN_CANNOT = ("Which of these words are figures of speech (“a cold stare”), not senses: a "
               "model reads this.")


def order() -> Tuple[str, ...]:
    """The senses in the order the Style checks summary gives them."""
    from src.utils.style_reports_more import SENSE_ORDER
    return tuple(SENSE_ORDER)


def _sense_of() -> Dict[str, str]:
    from src.utils.style_reports_more import _SENSE_OF
    return _SENSE_OF


@dataclass
class Hit:
    word: str
    sense: str
    start: int                   # in the text read
    end: int
    sentence: int                # the narration sentence's number (0-based)
    para: int                    # 1-based


# ── The scan (no model) ────────────────────────────────────────────────

def sentences(text: str) -> List[Tuple[int, int, int]]:
    """The narration's sentences: (start, end, paragraph) for each sentence
    that has a word outside the dialogue."""
    from src.utils.style_checks import _WORD_RX
    prose = cp.narration_spans(text or "")
    out: List[Tuple[int, int, int]] = []
    for n, (offset, para) in enumerate(cp.split_paragraphs(text or ""), 1):
        for s, e in cp._sentences(para):
            a, b = offset + s, offset + e
            if _WORD_RX.search(prose[a:b]):
                out.append((a, b, n))
    return out


def find(text: str, sents: Optional[Sequence[Tuple[int, int, int]]] = None) -> List[Hit]:
    """Every sense word in the narration of ``text``, in order."""
    from src.utils.style_checks import _WORD_RX
    sense_of = _sense_of()
    prose = cp.narration_spans(text or "")
    sents = sentences(text) if sents is None else sents
    hits: List[Hit] = []
    for i, (a, b, para) in enumerate(sents):
        for m in _WORD_RX.finditer(prose, a, b):
            sense = sense_of.get(m.group(0).lower())
            if sense:
                hits.append(Hit(text[m.start():m.end()], sense, m.start(), m.end(), i, para))
    return hits


def tally(sents: Sequence[Tuple[int, int, int]], hits: Sequence[Any],
          paras: int) -> Dict[str, Any]:
    """{counts: sentences using each sense, sentences, paras: [[n, senses]],
    never: the senses not used}. ``hits``: Hit objects or item dicts (a
    figure of speech is left out)."""
    used: Dict[str, set] = {s: set() for s in order()}
    by_para: Dict[int, set] = {}
    for h in hits:
        sense = h.sense if isinstance(h, Hit) else h.get("sense", "")
        if isinstance(h, dict) and h.get("field") == FIGURE:
            continue
        if sense not in used:
            continue
        sentence = h.sentence if isinstance(h, Hit) else h.get("sentence", -1)
        para = h.para if isinstance(h, Hit) else h.get("para", 0)
        used[sense].add(sentence)
        by_para.setdefault(int(para or 0), set()).add(sense)
    strip = [[n, [s for s in order() if s in by_para.get(n, set())]]
             for n in range(1, paras + 1)]
    counts = {s: len(used[s]) for s in order()}
    return {"counts": counts, "sentences": len(sents), "strip": strip,
            "never": [s for s in order() if not counts[s]]}


def scan(text: str) -> Dict[str, Any]:
    """The scan of ``text``: its tally and the words found (offsets in
    ``text``)."""
    sents = sentences(text)
    hits = find(text, sents)
    out = tally(sents, hits, len(cp.split_paragraphs(text)))
    out["hits"] = hits
    out["sents"] = sents
    out["spans"] = [(a, b) for a, b, _p in sents]
    return out


def one_in(n: int, total: int) -> str:
    """"1 sentence in 30", "every sentence", "none"."""
    if not total or not n:
        return "none"
    if n >= total:
        return "every sentence"
    every = max(1, round(total / n))
    return "every sentence" if every == 1 else f"1 sentence in {every}"


def never_line(never: Sequence[str]) -> str:
    """"Never used here: smell, taste." (or that every sense is used)."""
    if not never:
        return "Every sense is used here."
    if len(never) == len(order()):
        return "No sense is used here."
    return "Never used here: " + ", ".join(never) + "."


def _items(passage: cp.Passage, hits: Sequence[Hit]) -> List[Dict[str, Any]]:
    return [{"field": "word", "sense": h.sense, "quote": h.word, "start": passage.start + h.start,
             "end": passage.start + h.end, "para": h.para, "sentence": h.sentence}
            for h in hits]


def figure() -> str:
    from src.ai import prompts_senses as ps
    return ps.senses_scan_figure()


def plain_senses(project: Any, passage: cp.Passage, chapter: Any = None,
                 notice: str = "") -> Dict[str, Any]:
    """The scan (named as one) when it has earned its place (T6), else the
    sentences and paragraphs counted ("Your notes"); never empty."""
    from src.ai import prompts_senses as ps
    got = scan(passage.text)
    if not ps.senses_scan_meets():
        return ct.result(SENSES, ct.NOTES_BY, passage, chapter, notice=notice, scan="off",
                         sentences=got["sentences"], paras=len(passage.paragraphs),
                         figure=figure())
    more = {} if got["hits"] else {"none": NO_SENSE_WORD if got["sentences"] else NO_NARRATION}
    return ct.result(SENSES, ct.SCAN, passage, chapter, notice=notice,
                     items=_items(passage, got["hits"]), counts=got["counts"],
                     sentences=got["sentences"], strip=got["strip"], never=got["never"],
                     paras=len(passage.paragraphs), figure=figure(), **more)


# ── With a model ───────────────────────────────────────────────────────

def phrases(text: str, hits: Sequence[Hit], spans: Sequence[Tuple[int, int]],
            limit: int) -> List[str]:
    """The sentences sent to prompt 21, one per word found (the word in
    capitals), at most ``limit``."""
    out = []
    for h in hits[:limit]:
        a, b = spans[h.sentence]
        out.append(" ".join((text[a:h.start] + h.word.upper() + text[h.end:b]).split()))
    return out


def read(llm: Any, text: str, compact: bool) -> Dict[str, Any]:
    """Prompt 21 on a passage's text (the app's and the scorer's): the scan
    with each word sent given the model's sense or FIGURE. Raises
    ``cp.Unreadable``."""
    from src.ai import prompts_senses as ps
    got = scan(text)
    hits: List[Hit] = got["hits"]
    limit = ps.PHRASES_COMPACT if compact else ps.PHRASES_FULL
    sent = phrases(text, hits, got["spans"], limit)
    sorts: Dict[int, str] = {}
    if sent:
        system, user = ps.senses_prompt(sent)
        sorts = ps.parse_senses(ct._ask(llm, SENSES, system, user), len(sent))
    got["sorts"] = sorts
    got["sent"], got["unsent"] = len(sent), max(0, len(hits) - len(sent))
    return got


def model_senses(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                 text: str = "") -> Dict[str, Any]:
    """Prompt 21: the scan's words sorted into real senses and figures of
    speech. Raises ``cp.Unreadable`` (and whatever the model raises)."""
    compact = ct.is_compact(llm)
    got = read(llm, passage.text, compact)
    items = _items(passage, got["hits"])
    for n, said in got["sorts"].items():
        if 0 <= n < len(items):
            if said == FIGURE:
                items[n]["field"] = FIGURE
            else:
                items[n]["sense"] = said
    t = tally(got["sents"], items, len(passage.paragraphs))
    more = {} if any(i["field"] != FIGURE for i in items) else {
        "none": NO_SENSE_WORD if t["sentences"] else NO_NARRATION}
    return ct.result(SENSES, ct.MODEL, passage, chapter, model=ct.model_name(llm),
                     items=items, compact=compact, counts=t["counts"], sentences=t["sentences"],
                     strip=t["strip"], never=t["never"], paras=len(passage.paragraphs),
                     sent=got["sent"], unsent=got["unsent"], **more)


# ── Across the manuscript (when asked; in memory only) ─────────────────

_ACROSS: Dict[Tuple[str, str, str], Dict[str, Any]] = {}


def book_of(project: Any, chapter_id: str, live: str):
    """(scope, chapters as (chapter, text)) of the manuscript holding the
    chapter, the open chapter's words as the editor has them (public for
    C.16's averages; ``_book_of`` is the same)."""
    from src.ai.character_analysis import _texts
    books = _texts(project, overrides={chapter_id: live} if chapter_id and live else None)
    for scope, _name, chapters in books:
        if any(getattr(ch, "id", None) == chapter_id for ch, _t in chapters):
            return scope, chapters
    return (books[0][0], books[0][2]) if books else (None, [])


_book_of = book_of


def across(project: Any, chapter_id: str, live: str = "") -> Optional[Dict[str, Any]]:
    """The whole manuscript's shares: {counts, sentences, chapters, word}
    ("manuscript", or the kind's and a novella's own word); None when there
    is nothing to read. Kept in memory only, for as long as the words are
    the same."""
    if project is None:
        return None
    try:
        scope, chapters = _book_of(project, chapter_id, live)
    except Exception as e:
        print(f"[tests] {e}")
        return None
    texts = [t for _c, t in chapters if (t or "").strip()]
    if not texts:
        return None
    key = (str(getattr(project, "project_path", "") or id(project)), str(scope or ""),
           cp.fingerprint("\x00".join(texts)))
    if key in _ACROSS:
        return _ACROSS[key]
    counts = {s: 0 for s in order()}
    total = 0
    for text in texts:
        got = scan(text)
        total += got["sentences"]
        for s in order():
            counts[s] += got["counts"][s]
    out = {"counts": counts, "sentences": total, "chapters": len(texts),
           "word": manuscript_word(project, scope)}
    _ACROSS.clear()                              # one manuscript at a time is enough
    _ACROSS[key] = out
    return out


def manuscript_word(project: Any, scope: Any = None) -> str:
    """"manuscript" in the kind's word ("season", "series"), or "novella"
    for a novella's own chapters."""
    try:
        from src.models import project_kind as pk
        return pk.word(project, "novella" if scope else "manuscript")
    except Exception:
        return "novella" if scope else "manuscript"


def across_line(here: Dict[str, Any], whole: Dict[str, Any], sense: str) -> str:
    """"1 sentence in 9 across the manuscript"."""
    n, total = whole["counts"].get(sense, 0), whole["sentences"]
    return f"{one_in(n, total)} across the {whole['word']}"
