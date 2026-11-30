"""Title variants (piece G.11): several headlines, standfirsts, titles and
thumbnail texts for a part, one marked as the one to use, each with its
length against the usual limit and whether the piece delivers it.

The variants are the package document's own text (``submission_store``),
so they save, reopen and keep Earlier versions as every package document
does:

* **Lines** (an article's Headline, a video's Title options and Thumbnail
  text, an episode's title): each line is a variant; "1. " numbering and
  bullets are left off; a line that is only a [bracketed] prompt is not one.
* **Paragraphs** (an article's Standfirst): each paragraph is a variant,
  once the writer has asked for more than one (the entry has ``"use"``).
  A standfirst from before reads as one variant: its whole text, exactly
  what the export printed before.

**The one to use** is stored in the document's entry as ``"use": {"text",
"n"}`` (the variant's words and its place), only when the writer picks
one; the words are matched first, then the place, then the first variant.
An entry without it uses the first (for a Standfirst: the whole text).

**Does the piece deliver it?** (no model): the variant's main words looked
for in the opening (the first 30 seconds heard of a script, at the
project's pace; an article's first 115 words, S.1's lede) and in the rest,
and a number in it ("seven mistakes") counted against the numbered items,
bullets or headings of the text ("the script lists five"). A note, never
a flag. A model, where the writer has one, adds its view per variant
(``model_prompt``, ``parse_model``), marked as the model's and scored from
the writer's answers (M.2, ``answer_scores.model_check("deliver", …)``).

No Qt. Nothing here writes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

HEADLINE = "article_headline"
STANDFIRST = "article_standfirst"
LINES, PARAS = "lines", "paras"
# doc: (how its variants are split, the usual limit, its unit, what the limit is)
LIMITS: Dict[str, Tuple[str, int, str, str]] = {
    HEADLINE: (LINES, 60, "characters", "search results and link previews show about 60"),
    STANDFIRST: (PARAS, 45, "words", "a standfirst is usually 20 to 45 words"),
    "video_titles": (LINES, 60, "characters", "a phone shows about 60"),
    "podcast_title": (LINES, 60, "characters", "a phone shows about 60"),
    "video_thumbnail": (LINES, 5, "words", "three to five words read at a glance"),
}
DOCS = tuple(LIMITS)
TITLES = frozenset({HEADLINE, "video_titles", "podcast_title"})   # can become the part's title
NOTE = "deliver"                       # M.2: the model's note, per model
OPENING_WORDS = 115                    # an article's lede (S.1)

_NUMBERING = re.compile(r"^\s*(?:\d{1,2}[.)]|[-•*✓★])\s+")
_PROMPT = re.compile(r"\[[^\[\]]*\](?!\()")
_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9'’-]*")
NUMBER_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty".split())}
_SAY = {v: k for k, v in NUMBER_WORDS.items()}


def is_variant_doc(doc: str) -> bool:
    return doc in LIMITS


def _only_prompt(line: str) -> bool:
    return not " ".join(_PROMPT.sub("", line).split()).strip(" .:;-–—")


def variants(doc: str, text: str, entry: Optional[Dict[str, Any]] = None) -> List[str]:
    """The variants in a document's text, in order (prompts left out)."""
    text = (text or "").replace("\r\n", "\n")
    how = LIMITS.get(doc, (LINES,))[0]
    if how == PARAS:
        if not isinstance((entry or {}).get("use"), dict):
            whole = text.strip()
            return [whole] if whole and not _only_prompt(whole) else []
        chunks = re.split(r"\n\s*\n", text)
    else:
        chunks = text.split("\n")
    out = []
    for c in chunks:
        c = _NUMBERING.sub("", c.strip()).strip() if how == LINES else c.strip()
        if c and not _only_prompt(c):
            out.append(c)
    return out


def chosen_index(doc: str, text: str, entry: Optional[Dict[str, Any]] = None) -> int:
    """The place of the variant to use (0 when none is marked, or none is
    left): its words first, then its place."""
    vs = variants(doc, text, entry)
    use = (entry or {}).get("use")
    if not vs or not isinstance(use, dict):
        return 0
    words = use.get("text")
    if isinstance(words, str):
        norm = " ".join(words.split())
        for i, v in enumerate(vs):
            if " ".join(v.split()) == norm:
                return i
    n = use.get("n")
    if isinstance(n, int) and not isinstance(n, bool) and 0 <= n < len(vs):
        return n
    return 0


def chosen(doc: str, text: str, entry: Optional[Dict[str, Any]] = None) -> str:
    """The variant to use ("" when there is none)."""
    vs = variants(doc, text, entry)
    return vs[chosen_index(doc, text, entry)] if vs else ""


def use_value(doc: str, text: str, index: int) -> Dict[str, Any]:
    """What ``"use"`` stores for the ``index``-th variant (``{"n": 0}`` when
    the document has none yet: variants are on, the first is used)."""
    vs = variants(doc, text, {"use": {}})
    if 0 <= index < len(vs):
        return {"text": vs[index], "n": index}
    return {"n": 0}


# ── Length ─────────────────────────────────────────────────────────────

def size(doc: str, variant: str) -> int:
    unit = LIMITS.get(doc, (LINES, 60, "characters"))[2]
    clean = " ".join(_PROMPT.sub("", variant).split())
    return len(clean.split()) if unit == "words" else len(clean)


def length_line(doc: str, variant: str) -> str:
    """"58 of about 60 characters", "72 of about 60 characters (12 over)"."""
    _how, limit, unit, _why = LIMITS.get(doc, (LINES, 60, "characters", ""))
    n = size(doc, variant)
    line = f"{n} of about {limit} {unit}"
    return line + (f" ({n - limit} over)" if n > limit else "")


# ── Does the piece deliver it? (no model) ──────────────────────────────

def _stem(w: str) -> str:
    w = w.lower().strip("'’-").replace("’", "'")
    if w.endswith("'s"):
        w = w[:-2]
    for end in ("ing", "ies", "es", "ed", "s"):
        if len(w) > len(end) + 3 and w.endswith(end):
            return w[: -len(end)] + ("y" if end == "ies" else "")
    return w


_MORE_STOP = set("""without within behind across against among toward towards beyond
nobody everyone anyone someone something nothing everything never ever yet""".split())


def _stop() -> set:
    from src.ai import media_package as mp
    return mp._STOP | _MORE_STOP


def main_words(variant: str) -> List[str]:
    """The variant's words that carry it: not the small words, not its
    number (which is counted on its own)."""
    stop = _stop()
    out = []
    for w in _WORD.findall(_PROMPT.sub("", variant)):
        lw = w.lower().strip("'’-")
        if len(lw) < 3 or lw in stop or lw.isdigit() or lw in NUMBER_WORDS:
            continue
        out.append(w.strip("'’-"))
    return list(dict.fromkeys(out))


def promised_number(variant: str) -> Optional[Tuple[int, str]]:
    """(7, "seven mistakes") for a variant that promises a count of things;
    None otherwise (a year, a time, an ordinal are not counts)."""
    words = _WORD.findall(variant)
    stop = _stop()
    for i, w in enumerate(words):
        lw = w.lower()
        n = int(lw) if lw.isdigit() and 2 <= int(lw) <= 50 else NUMBER_WORDS.get(lw)
        if n is None or n < 2 or i + 1 >= len(words):
            continue
        nxt = words[i + 1]
        if nxt.lower() in stop or nxt.isdigit():
            continue
        if i > 0 and words[i - 1].lower() in ("at", "in", "on", "by", "of", "since", "after"):
            continue                                  # "at 7 o'clock", "in 2 weeks"
        return n, f"{w} {nxt}"
    return None


_NUMBERED = re.compile(r"^\s*\d{1,2}[.)]\s+\S", re.M)
_BULLET = re.compile(r"^\s*[-*•]\s+\S", re.M)
_HEAD = re.compile(r"^\s*#{1,6}\s+\S", re.M)


def counted_items(text: str) -> int:
    """The most of: numbered lines, bullets, or headings (0 when none)."""
    text = text or ""
    return max(len(_NUMBERED.findall(text)), len(_BULLET.findall(text)),
               len(_HEAD.findall(text)))


def _say(n: int) -> str:
    return _SAY.get(n, str(n))


@dataclass
class Delivery:
    opening: List[str] = field(default_factory=list)    # main words in the opening
    later: List[Tuple[str, str]] = field(default_factory=list)   # (word, where)
    missing: List[str] = field(default_factory=list)
    count: str = ""                                      # the number's line, or ""

    def line(self, made_from: str = "text") -> str:
        bits = []
        if self.opening:
            bits.append("In the opening: " + ", ".join(self.opening))
        if self.later:
            bits.append("Only later: " + ", ".join(f"{w} ({at})" if at else w
                                                    for w, at in self.later))
        if self.missing:
            bits.append(f"Not in the {made_from}: " + ", ".join(self.missing))
        if self.count:
            bits.append(self.count)
        return " · ".join(bits)


def deliver(project: Any, variant: str, text: str, *, heard: Optional[str] = None,
            timed: bool = False, made_from: str = "text") -> Delivery:
    """Where the variant's main words are in ``text`` (``heard``: what is
    said of a script, cues and labels left out), and whether its number
    matches the text's list. ``timed``: the opening is the first 30
    seconds at the project's pace, and later places are given as times."""
    heard = text if heard is None else heard
    tokens = _WORD.findall(heard or "")
    stems = [_stem(t) for t in tokens]
    if timed:
        try:
            from src.data import runtime
            n_open = max(1, runtime.pace(project) // 2)
        except Exception:
            n_open = 75
    else:
        n_open = OPENING_WORDS
    opening = set(stems[:n_open])
    out = Delivery()
    for w in main_words(variant):
        s = _stem(w)
        if s in opening:
            out.opening.append(w)
            continue
        at = next((i for i, x in enumerate(stems) if x == s), None)
        if at is None:
            out.missing.append(w)
            continue
        where = ""
        if timed:
            try:
                from src.data import runtime
                secs = runtime.seconds(project, at)
                where = f"at {secs // 60}:{secs % 60:02d}"
            except Exception:
                where = ""
        else:
            para = _paragraph_of(heard, s)
            where = f"paragraph {para}" if para else ""
        out.later.append((w, where))
    num = promised_number(variant)
    if num is not None:
        n, words = num
        have = counted_items(text)
        if have and have != n:
            out.count = f"“{words}”: the {made_from} lists {_say(have)}"
        elif not have:
            out.count = (f"“{words}”: nothing in the {made_from} is numbered or headed, so the "
                         f"{_say(n)} can't be counted")
    return out


def _paragraph_of(text: str, stem: str) -> int:
    paras = [p for p in re.split(r"\n+", text or "") if p.strip()]
    for i, p in enumerate(paras, 1):
        if any(_stem(t) == stem for t in _WORD.findall(p)):
            return i
    return 0


# ── With a model (one call for every variant) ─────────────────────────

SYSTEM = ("You check whether a piece delivers what its title promises. Judge only from the "
          "text you are given. Be brief and plain.")
ANSWER = re.compile(r"^\s*(\d{1,2})[.):]\s*(YES|PARTLY|NO)\b[\s:.,—–-]*(.*)$", re.I | re.M)
MAX_TOKENS = 260


def model_prompt(what: str, variants_: List[str], heard: str, compact: bool = False) -> str:
    """The request: the variants and what is said or written (never notes,
    sources or anything private: only the part's own text)."""
    limit = 3000 if compact else 10000
    body = " ".join((heard or "").split())
    if len(body) > limit:
        body = body[:limit].rsplit(" ", 1)[0] + " …"
    lines = "\n".join(f"{i}. {v}" for i, v in enumerate(variants_, 1))
    return (f"THE {what.upper()}:\n{body}\n\nTITLES OFFERED FOR IT:\n{lines}\n\n"
            f"For each title, does the {what} deliver what the title promises? Answer one "
            "line per title, in order, exactly as:\n1. YES|PARTLY|NO: why, in under 20 "
            "words\nNothing else.")


def parse_model(reply: str, count: int) -> Dict[int, Tuple[str, str]]:
    """{place: (yes|partly|no, why)} for each variant the reply answers."""
    out: Dict[int, Tuple[str, str]] = {}
    for m in ANSWER.finditer(reply or ""):
        i = int(m.group(1)) - 1
        if 0 <= i < count and i not in out:
            out[i] = (m.group(2).lower(), " ".join(m.group(3).split()).strip())
    return out
