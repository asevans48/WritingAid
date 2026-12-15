"""X.13b (12 Dec): does this sound like them? A measure with no model.

The writer, 11 Dec: "we should also help ensure that the prompts help
generate the appropriate personality/voice". A model sounds like a
character mostly because of what the prompt shows it; this module says,
with no model, how near an answer is to the character's own speech, so a
prompt can be mended and measured (``scripts/measure_x13b.py``), and T.6
can later tune a model's settings towards it.

* :data:`MEASURES`: eight measures of a spoken voice. Six are
  ``dialogue_craft.SpeechProfile``'s own (words a line, contractions per
  100 words, questions and exclamations as a share of lines, formal words
  and profanity per 100 words); two are computed here: the spread of words
  a line (their standard deviation) and word rarity (the share of words
  outside the 5,000 most common, from the frequency table
  ``draft_voice._frequency`` already loads).
  **A "line" here is a sentence of speech**, in the book's lines and in an
  answer alike: an interview answer is one turn of up to 120 words, a
  book's line a few words, and counting turns would make every answer
  sound like the character with the longest lines.
* :class:`Cast`: each character's eight measures and each measure's
  spread across the cast; the distance between two voices is
  ``dialogue_craft.feature_distance`` with each measure divided by its
  spread.
* :func:`spoken`: an answer against the cast: is the character the
  nearest, by how much (``margin``), how far (``distance``), and how much
  of it repeats five words or more of a line it was shown (``copied``).
  Under forty words ``Fit.sure`` is False: callers average over answers.
* :func:`written`: a text against the writer's own, by
  ``draft_voice.measure`` (400 words or more; :func:`written_joined` joins
  a task's outputs until they reach it).
* :func:`in_band`: a fit inside the voice's own spread is full marks;
  nearer earns nothing more, so nothing is rewarded for parody.
* :func:`check`: the measure checked before it is trusted (decision 3):
  held-out lines in groups of five, the nearest right four times in five;
  a pair that is not is reported "too alike to tell" and left out.

No Qt, no model.
"""

from __future__ import annotations

import math
import re
import statistics
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

#: The eight measures of a spoken voice, in this order.
MEASURES: Tuple[str, ...] = ("words_per_line", "contractions_per_100", "question_pct",
                             "exclaim_pct", "formal_per_100", "profanity_per_100",
                             "words_per_line_spread", "rare_words_pct")

#: The least spread a measure is given across a cast (so two characters
#: who happen to agree on a measure do not make a small difference count
#: for a great deal).
SPREAD_FLOOR: Tuple[float, ...] = (2.0, 1.5, 8.0, 8.0, 0.8, 0.5, 1.5, 2.0)
SURE_WORDS = 40                  #: under this an answer's fit is noisy
COPY_RUN = 5                     #: words in a row that count as copied
COMMON = 5000                    #: the most common words, for rarity
RIGHT_AT = 0.8                   #: four times in five (decision 3)
GROUP = 5                        #: held-out lines measured together
#: The share of a character's own held-out groups a fit must be as near
#: as to count as "as close as they are to themselves" (three in four, as
#: ``draft_voice.YOURS_BELOW`` is for a writer).
OWN_SHARE = 0.75

_SENTENCE = re.compile(r"[^.!?…]+(?:[.!?…]+[\"”’')\]]*|$)")
_ALPHA = re.compile(r"[A-Za-z][A-Za-z'’]*")


# ── A voice's eight measures ──────────────────────────────────────────

def units(text_or_lines: Any) -> List[str]:
    """The sentences of speech in a text or a list of lines (quotation
    marks and stage asides left as they are)."""
    lines = [text_or_lines] if isinstance(text_or_lines, str) else list(text_or_lines or [])
    out: List[str] = []
    for line in lines:
        for m in _SENTENCE.finditer((line or "").replace("\n", " ")):
            s = m.group(0).strip().strip("\"“”")
            if _ALPHA.search(s):
                out.append(s)
    return out


_COMMON: Optional[FrozenSet[str]] = None


def common_words() -> FrozenSet[str]:
    """The :data:`COMMON` most frequent words of the spelling table (empty
    when the table cannot be read: rarity is then 0 for everyone)."""
    global _COMMON
    if _COMMON is None:
        try:
            import heapq
            from src.ai.draft_voice import _frequency
            freq, _total = _frequency()
            items = freq.dictionary.items() if freq is not None else []
            _COMMON = frozenset(w for w, _n in heapq.nlargest(COMMON, items, key=lambda kv: kv[1]))
        except Exception:
            _COMMON = frozenset()
    return _COMMON


def rarity(sentences: Sequence[str]) -> float:
    """Of every hundred words (names left out: a word with a capital
    inside a sentence), how many are outside the most common."""
    common = common_words()
    if not common:
        return 0.0
    n = rare = 0
    for s in sentences:
        for k, m in enumerate(_ALPHA.finditer(s)):
            w = m.group(0)
            if k and w[0].isupper():
                continue
            w = w.lower().replace("’", "'")
            base = w[:-2] if w.endswith("'s") else w
            n += 1
            if base not in common and w not in common:
                rare += 1
    return 100.0 * rare / n if n else 0.0


def vector(lines: Any) -> Optional[List[float]]:
    """The eight :data:`MEASURES` of some speech (a text or lines), or None
    when there are no words."""
    from src.ai import dialogue_craft as dc
    sents = units(lines)
    if not sents:
        return None
    p = dc._measure("", sents)
    if not p.words_per_line:
        return None
    per = [len(dc._words(s)) for s in sents]
    spread = statistics.pstdev(per) if len(per) > 1 else 0.0
    return [p.words_per_line, p.contractions_per_100, p.question_pct, p.exclaim_pct,
            p.formal_per_100, p.profanity_per_100, spread, rarity(sents)]


def as_dict(v: Optional[Sequence[float]]) -> Dict[str, float]:
    return {k: round(float(x), 2) for k, x in zip(MEASURES, v or [])}


def word_count(text: str) -> int:
    return len(_ALPHA.findall(text or ""))


# ── The cast ──────────────────────────────────────────────────────────

@dataclass
class Cast:
    """Each character's eight measures, each measure's spread across them."""
    vectors: Dict[str, List[float]] = field(default_factory=dict)
    scale: List[float] = field(default_factory=lambda: list(SPREAD_FLOOR))
    lines: Dict[str, List[str]] = field(default_factory=dict)

    def distance(self, a: Sequence[float], b: Sequence[float]) -> float:
        from src.ai.dialogue_craft import feature_distance
        return feature_distance(a, b, self.scale)

    def mean(self) -> List[float]:
        vs = list(self.vectors.values())
        if not vs:
            return [0.0] * len(MEASURES)
        return [sum(v[i] for v in vs) / len(vs) for i in range(len(MEASURES))]


def cast_of(lines_by_name: Mapping[str, Sequence[str]], min_lines: int = 1) -> Cast:
    """The cast from each character's lines (a character with fewer than
    ``min_lines`` lines is left out)."""
    c = Cast()
    for name, lines in lines_by_name.items():
        lines = [l for l in lines or [] if (l or "").strip()]
        if len(lines) < min_lines:
            continue
        v = vector(lines)
        if v is not None:
            c.vectors[name] = v
            c.lines[name] = list(lines)
    if len(c.vectors) >= 2:
        vs = list(c.vectors.values())
        c.scale = [max(statistics.pstdev([v[i] for v in vs]), SPREAD_FLOOR[i])
                   for i in range(len(MEASURES))]
    return c


def as_cast(profiles: Any) -> Cast:
    """A :class:`Cast` from a cast, ``{name: SpeechProfile}`` or
    ``{name: [lines]}``."""
    if isinstance(profiles, Cast):
        return profiles
    lines = {}
    for name, p in (profiles or {}).items():
        lines[name] = list(getattr(p, "lines", p) or [])
    return cast_of(lines)


# ── An answer against the cast ────────────────────────────────────────

@dataclass
class Fit:
    nearest: bool = False           #: the character is the nearest voice
    margin: float = 0.0             #: how much nearer than the next (negative: further)
    distance: float = float("nan")  #: from the character's own voice
    copied: float = 0.0             #: share of the words repeating an example line
    words: int = 0
    sure: bool = False              #: long enough to count alone
    nearest_name: str = ""


def _grams(words: Sequence[str], n: int) -> Set[Tuple[str, ...]]:
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def _plain_words(text: str) -> List[str]:
    return [w.lower().replace("’", "'") for w in _ALPHA.findall(text or "")]


def copied(answer: str, examples: Iterable[str], run: int = COPY_RUN) -> float:
    """The share of ``answer``'s words inside a run of ``run`` words or
    more that one of ``examples`` also holds."""
    words = _plain_words(answer)
    if len(words) < run:
        return 0.0
    grams: Set[Tuple[str, ...]] = set()
    for ex in examples or []:
        grams |= _grams(_plain_words(ex), run)
    if not grams:
        return 0.0
    hit = [False] * len(words)
    for i in range(len(words) - run + 1):
        if tuple(words[i:i + run]) in grams:
            for j in range(i, i + run):
                hit[j] = True
    return sum(hit) / len(words)


def spoken(answer: str, name: str, profiles: Any, examples: Iterable[str] = (),
           ignore: Iterable[str] = ()) -> Fit:
    """``answer`` (what ``name`` said) against the cast. ``ignore``: the
    characters too alike to ``name`` to tell apart (left out of the
    comparison)."""
    cast = as_cast(profiles)
    n = word_count(answer)
    fit = Fit(words=n, sure=n >= SURE_WORDS, copied=copied(answer, examples))
    v = vector(answer)
    mine = cast.vectors.get(name)
    if v is None or mine is None:
        return fit
    skip = set(ignore)
    fit.distance = cast.distance(v, mine)
    others = [(cast.distance(v, w), other) for other, w in cast.vectors.items()
              if other != name and other not in skip]
    if not others:
        fit.nearest, fit.margin, fit.nearest_name = True, 0.0, name
        return fit
    d, who = min(others)
    fit.margin = d - fit.distance
    fit.nearest = fit.margin > 0
    fit.nearest_name = name if fit.nearest else who
    return fit


def written(text: str, own_text: str) -> Fit:
    """``text`` against the writer's own words (``draft_voice.measure``;
    ``sure`` is False under its 400 words, and the distance is then nan)."""
    from src.ai import draft_voice as dv
    m = dv.measure(text, own_text)
    n = dv._count(text)
    if m.verdict == dv.TOO_SHORT:
        return Fit(words=n, sure=False)
    return Fit(nearest=m.verdict == dv.YOURS, margin=dv.YOURS_BELOW - m.distance,
               distance=m.distance, words=n, sure=True)


def written_joined(texts: Sequence[str], own_text: str) -> List[Fit]:
    """A task's outputs joined, in order, until each group reaches the
    400 words :func:`written` needs; a short tail joins the last group."""
    from src.ai import draft_voice as dv
    groups: List[List[str]] = []
    cur: List[str] = []
    for t in texts:
        if not (t or "").strip():
            continue
        cur.append(t)
        if dv._count("\n\n".join(cur)) >= dv.PASSAGE_WORDS:
            groups.append(cur)
            cur = []
    if cur:
        if groups:
            groups[-1] += cur
        else:
            groups.append(cur)
    return [written("\n\n".join(g), own_text) for g in groups]


def in_band(fit: Fit, own_spread: float) -> float:
    """1.0 when ``fit`` is as near as the voice is to itself (its distance
    within ``own_spread``); less the further outside. Nearer than its own
    spread earns nothing more, so a copy or a parody gains nothing."""
    d = fit.distance
    if d != d or own_spread <= 0:            # nan: not measured
        return 0.0
    if d <= own_spread:
        return 1.0
    return own_spread / d


def own_spread(name: str, cast: Cast, group: int = GROUP) -> float:
    """How near the character's own held-out lines are to themselves: of
    each group of ``group`` lines measured against the rest of their
    lines, the distance that :data:`OWN_SHARE` of the groups are within."""
    lines = cast.lines.get(name) or []
    ds = []
    for k in range(0, len(lines) - group + 1, group):
        held, rest = lines[k:k + group], lines[:k] + lines[k + group:]
        a, b = vector(held), vector(rest)
        if a is not None and b is not None:
            ds.append(cast.distance(a, b))
    if not ds:
        return 0.0
    ds.sort()
    return ds[min(len(ds) - 1, int(math.ceil(OWN_SHARE * len(ds))) - 1)]


def summary(fits: Sequence[Fit]) -> Dict[str, Any]:
    """The average over answers: the share nearest their own character
    (of those sure), the mean margin and the mean copied share (of all)."""
    sure = [f for f in fits if f.sure and f.distance == f.distance]
    measured = [f for f in fits if f.distance == f.distance]
    return {"answers": len(fits), "sure": len(sure),
            "nearest": round(sum(f.nearest for f in sure) / len(sure), 3) if sure else None,
            "margin": round(sum(f.margin for f in measured) / len(measured), 3)
            if measured else None,
            "copied": round(sum(f.copied for f in fits) / len(fits), 4) if fits else None}


# ── The measure checked before it is trusted (decision 3) ─────────────

@dataclass
class Check:
    groups: int = 0
    right: int = 0
    by_name: Dict[str, Tuple[int, int]] = field(default_factory=dict)   #: name → (right, groups)
    confused: Dict[Tuple[str, str], int] = field(default_factory=dict)  #: (true, taken for) → n
    alike: List[Tuple[str, str]] = field(default_factory=list)

    @property
    def share(self) -> float:
        return self.right / self.groups if self.groups else 0.0

    @property
    def meets(self) -> bool:
        return self.groups > 0 and self.share >= RIGHT_AT


def check(lines_by_name: Mapping[str, Sequence[str]], group: int = GROUP) -> Check:
    """Each character's lines in turn held out ``group`` at a time, their
    profile built from the rest (the others' from all their lines): is the
    held-out group nearest its own character? A character right fewer
    than four times in five is reported, with whoever they were taken
    for, as "too alike to tell"."""
    out = Check()
    names = [n for n, ls in lines_by_name.items() if len(ls) >= 2 * group]
    for name in names:
        lines = list(lines_by_name[name])
        right = total = 0
        for k in range(0, len(lines) - group + 1, group):
            held, rest = lines[k:k + group], lines[:k] + lines[k + group:]
            pool = {n: list(lines_by_name[n]) for n in names if n != name}
            pool[name] = rest
            cast = cast_of(pool)
            fit = spoken(" ".join(held), name, cast)
            total += 1
            if fit.nearest:
                right += 1
            elif fit.nearest_name:
                key = (name, fit.nearest_name)
                out.confused[key] = out.confused.get(key, 0) + 1
        out.by_name[name] = (right, total)
        out.groups += total
        out.right += right
    seen: Set[FrozenSet[str]] = set()
    for (a, b), _n in sorted(out.confused.items(), key=lambda kv: -kv[1]):
        r, t = out.by_name.get(a, (0, 0))
        if t and r / t < RIGHT_AT and frozenset((a, b)) not in seen:
            seen.add(frozenset((a, b)))
            out.alike.append((a, b))
    return out


def too_alike(report: Check, name: str) -> List[str]:
    """The characters ``report`` found too alike to ``name`` to tell."""
    return [b if a == name else a for a, b in report.alike if name in (a, b)]
