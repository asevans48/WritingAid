"""The habits of machine prose, measured against the writer's own rate
(piece A.17, 4 Dec; no model).

:func:`find` counts each habit per 1,000 words and flags it only when the
draft has it clearly more often than the writer does (``baseline``: the
writer's own text). With no baseline the limits are those measured on
human prose (twelve public-domain novels; see A.17's Outcome), so a
habit ordinary prose has is not flagged.

The habits, beyond ``rewrite_quality.STOCK_PHRASES`` (counted too):

* ``stock`` — the stock phrases, and more of their kind;
* ``not_but`` — "not X but Y" turns, and "It wasn't X. It was Y.";
* ``threes`` — lists of three short items ("cold, wet, and tired");
* ``sums_up`` — a paragraph that ends by saying what it meant;
* ``named_feeling`` — a feeling named, not shown ("a wave of grief");
* ``eyes_breath`` — eyes and breath doing the acting;
* ``stacked_similes`` — two comparisons in one sentence;
* ``even_paragraphs`` — every paragraph the same length;
* ``same_openings`` — three neighbouring sentences opening on one word.
"""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

EXTRA_PHRASES: List[Tuple[str, str]] = [
    ("a wave of …", r"\ba (?:wave|surge|rush|pang|jolt|stab) of\b"),
    ("in that moment", r"\b(?:in|at) that (?:moment|instant)\b"),
    ("the silence stretched", r"\bsilence (?:stretched|settled|hung|lingered)\b"),
    ("hung in the air", r"\bhung (?:heavy )?in the air\b"),
    ("delve / tapestry / testament", r"\b(?:delv(?:e|ed|ing)|intricate|unspoken (?:understanding|bond))\b"),
    ("a mix of …", r"\ba (?:mix|mixture|blend) of (?:\w+ )?(?:and|emotions?|feelings?)\b"),
    ("the world narrowed", r"\b(?:the )?world (?:narrowed|tilted|fell away)\b"),
    ("for the first time in …", r"\bfor the first time in (?:years|forever|a long time|what felt like)\b"),
    ("what felt like an eternity", r"\bwhat (?:felt|seemed) like (?:an eternity|hours|forever)\b"),
    ("a beat passed", r"\b(?:a beat|a moment) (?:passed|later)\b"),
    ("the ghost of …", r"\bthe ghost of (?:a|an|her|his|their)\b"),
    ("steeled herself", r"\bsteel(?:ed|ing) (?:herself|himself|themselves|myself)\b"),
    ("something like …", r"\bsomething (?:like|akin to) (?:hope|fear|grief|pride|relief|regret)\b"),
]

_NOT_BUT = re.compile(
    r"\bnot (?:just |only |merely |simply )?[\w'’-]+(?: [\w'’-]+){0,4},? but\b"
    r"|\b(?:it|this|that) (?:wasn['’]t|was not|isn['’]t|is not) [^.!?]{1,60}[.!?]\s+"
    r"(?:it|this|that) (?:was|is)\b", re.I)
_THREES = re.compile(r"\b[\w'’-]+, [\w'’-]+,? and [\w'’-]+\b[.!?,;]", re.I)
_SUMS_UP = re.compile(
    r"^(?:and )?(?:it was|that was|this was|somehow|in the end|for the first time|"
    r"maybe that was|perhaps that was|and (?:that|this) was)\b|"
    r"\b(?:realized|realised|understood|knew) (?:then|now|at last|in that moment)\b", re.I)
_FEELING = re.compile(
    r"\b(?:a|an) (?:wave|surge|rush|pang|flicker|flash|jolt|sense|knot|stab) of "
    r"(?:\w+ )?(?:grief|fear|guilt|relief|anger|sadness|joy|dread|panic|hope|longing|shame|"
    r"anxiety|unease|regret|warmth|pride|terror|despair|love|loneliness|excitement)\b"
    r"|\bcould(?:n['’]t| not) help but\b|\b(?:felt|feel|feeling) (?:a|an) (?:sense|wave|surge) of\b",
    re.I)
_EYES_BREATH = re.compile(
    r"\b(?:eyes|gaze) (?:widened|narrowed|darkened|softened|flickered|glinted|sparkled|"
    r"shimmered|bore|searched)\b|\bbreath (?:caught|hitched)\b|\b(?:let out|released) a "
    r"(?:\w+ )?breath\b|\bexhaled (?:slowly|shakily)\b|\bswallowed hard\b|"
    r"\bjaw (?:clenched|tightened|set)\b", re.I)
_SIMILE = re.compile(r"\b(?:like a|like an|like the|as if|as though)\b", re.I)
_SENT = re.compile(r"(?<=[.!?…])[\"”’)]*\s+(?=[\"“‘(]?[A-Z])")

KINDS = ("stock", "not_but", "threes", "sums_up", "named_feeling", "eyes_breath",
         "stacked_similes", "even_paragraphs", "same_openings")
WORDS = {
    "stock": "stock phrases", "not_but": "“not X but Y” turns", "threes": "lists of three",
    "sums_up": "paragraphs that end by saying what they meant",
    "named_feeling": "feelings named instead of shown",
    "eyes_breath": "eyes and breath doing the acting", "stacked_similes": "stacked comparisons",
    "even_paragraphs": "paragraphs all the same length",
    "same_openings": "neighbouring sentences opening on the same word",
}
#: Per 1,000 words, the most human prose has: measured on twelve
#: public-domain novels in 2,000-word passages (A.17's Outcome). A draft
#: is flagged over these when there is no baseline.
HUMAN_LIMIT: Dict[str, float] = {
    "stock": 1.0, "not_but": 1.2, "threes": 1.5, "sums_up": 1.2, "named_feeling": 0.5,
    "eyes_breath": 0.6, "stacked_similes": 0.6, "even_paragraphs": 0.5, "same_openings": 2.5,
}
#: At least this many before a habit is flagged at all.
MIN_COUNT: Dict[str, int] = {k: 2 for k in KINDS}
MIN_COUNT.update({"even_paragraphs": 1, "same_openings": 2})


@dataclass
class Tell:
    kind: str
    count: int
    rate: float                         # per 1,000 words in the draft
    writer_rate: Optional[float]        # per 1,000 in the writer's own text, if given
    examples: List[str] = field(default_factory=list)

    @property
    def words(self) -> str:
        base = (f"{WORDS[self.kind].capitalize()}: {self.count} here ({self.rate:.1f} per 1,000 "
                "words)")
        if self.writer_rate is not None:
            base += f"; you write {self.writer_rate:.1f} per 1,000"
        return base + "."


def _words(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9’']+", text or ""))


def _paragraphs(text: str) -> List[str]:
    text = (text or "").replace("\r\n", "\n").strip()
    parts = re.split(r"\n\s*\n", text) if re.search(r"\n\s*\n", text) else text.split("\n")
    return [p.strip() for p in parts if p.strip()]


def sentences(text: str) -> List[str]:
    out = []
    for p in _paragraphs(text):
        out += [s.strip() for s in _SENT.split(p) if s.strip()]
    return out


def _stock_patterns() -> List[Tuple[str, "re.Pattern"]]:
    from src.ai.rewrite_quality import STOCK_PHRASES
    return [(n, re.compile(rx, re.I)) for n, rx in list(STOCK_PHRASES) + EXTRA_PHRASES]


def counts(text: str) -> Dict[str, Tuple[int, List[str]]]:
    """Each habit: (how many, up to three examples)."""
    text = text or ""
    out: Dict[str, Tuple[int, List[str]]] = {}

    def put(kind: str, hits: Sequence[str]) -> None:
        out[kind] = (len(hits), [h.strip()[:120] for h in hits[:3]])

    stock = []
    for _name, rx in _stock_patterns():
        stock += [m.group(0) for m in rx.finditer(text)]
    put("stock", stock)
    put("not_but", [m.group(0) for m in _NOT_BUT.finditer(text)])
    put("threes", [m.group(0) for m in _THREES.finditer(text)])
    paras = _paragraphs(text)
    closers = []
    for p in paras:
        ss = [s for s in _SENT.split(p) if s.strip()]
        if len(ss) >= 2 and _SUMS_UP.search(ss[-1].strip().strip('"“”')):
            closers.append(ss[-1])
    put("sums_up", closers)
    put("named_feeling", [m.group(0) for m in _FEELING.finditer(text)])
    put("eyes_breath", [m.group(0) for m in _EYES_BREATH.finditer(text)])
    sents = sentences(text)
    put("stacked_similes", [s for s in sents if len(_SIMILE.findall(s)) >= 2])
    lens = [_words(p) for p in paras if _words(p) >= 8]
    even = (len(lens) >= 6 and statistics.mean(lens) > 0
            and statistics.pstdev(lens) / statistics.mean(lens) < 0.2)
    put("even_paragraphs", ["paragraphs of " + ", ".join(str(n) for n in lens[:6]) + " words"]
        if even else [])
    runs, i = [], 0
    firsts = [(re.findall(r"[A-Za-z']+", s) or [""])[0].lower() for s in sents]
    while i < len(firsts):
        j = i
        while j + 1 < len(firsts) and firsts[j + 1] == firsts[i] and firsts[i]:
            j += 1
        if j - i + 1 >= 3:
            runs.append(" / ".join(s[:40] for s in sents[i:j + 1]))
        i = j + 1
    put("same_openings", runs)
    return out


def rates(text: str) -> Dict[str, float]:
    n = max(_words(text), 1)
    return {k: c * 1000.0 / n for k, (c, _e) in counts(text).items()}


def find(text: str, baseline: Optional[str] = None) -> List[Tell]:
    """The habits the draft has clearly more often than the writer (or, with
    no baseline, than human prose). Most marked first."""
    n = max(_words(text), 1)
    mine = rates(baseline) if baseline and _words(baseline) >= 500 else None
    out = []
    for kind, (count, examples) in counts(text).items():
        rate = count * 1000.0 / n
        if count < MIN_COUNT[kind]:
            continue
        limit = HUMAN_LIMIT[kind]
        writer = None
        if mine is not None:
            writer = mine.get(kind, 0.0)
            limit = max(limit * 0.5, writer * 2 + 0.5)
        if rate > limit:
            out.append(Tell(kind, count, rate, writer, examples))
    return sorted(out, key=lambda t: -(t.rate / max(HUMAN_LIMIT[t.kind], 0.1)))
