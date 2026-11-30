"""Quotations in a true story, and who the text says said them (piece G.9).

The quote ledger (``src/data/quote_ledger.py``) lists every quotation in a
manuscript with its speaker and its source. This module finds them in a
chapter's text by what can be seen, without a model:

* **Quotation marks:** curly double (“…”), straight double ("…") and curly
  single (‘…’) marks. A quotation of four words or more counts; a shorter
  one only when the text says who said it ("“No,” Ruiz said."), so a title,
  a scare quote or a word discussed ("the word “temporary”") is left out.
  An inch mark after a figure (6' 2") is not a quotation mark.
* **Run-on quotations:** a paragraph that opens a quotation and does not
  close it continues into the next paragraph that opens one (the newspaper
  way); the parts are one quotation.
* **A quotation split by its attribution** ("“The water is safe,” Ruiz
  said, “and always has been.”") is one quotation.
* **Block quotations:** lines starting ``>`` (Markdown, as the article
  export writes them); the speaker from the line before ("Ruiz wrote:") or
  a last line starting with a dash ("— Valley Water Board").
* **Who said it**, from the text's attribution: "said Mayor Ana Ruiz",
  "Ruiz said", "Ruiz told reporters", "she added" (a pronoun points back to
  the last person named as a speaker before it), "Ruiz said: “…”",
  "according to Maria Ortiz", "a company spokesperson said", a script's
  speaker label just before the quotation (``WALT: “…”``). When the text
  does not say, the speaker is "".

The finder knows nothing about sources, People or projects: the ledger
matches the speaker to People and the quotation to its source. **The app
never says a quote is accurate**: it lists them so the writer can check.

``SCORES`` holds the figures from ``scripts/score_claims.py`` (its Quotes
section, ``benchmark/nonfiction/quotes.json``); ``meets()`` says whether
the finder is right four times in five, which decides whether the ledger
shows the quotes with no source first, as issues.

No Qt, no model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

# Measured on benchmark/nonfiction/quotes.json (scripts/score_claims.py, its
# Quotes section, 28 Nov 2026): quotes found right of quotes found, the
# speaker right of the quotes found right, and the marked quotations. Four in
# five on both is the target (decision 3). First run (24 passages): 27 of 28,
# the speaker 23 of 27; a pronoun then pointed back to a name that opens its
# own paragraph; the eight "held-" passages were written after and changed
# nothing (8 of 8 found right, the speaker 5 of 8).
SCORES = {"right": 35, "found": 36, "speaker_right": 30, "marked": 36}


def meets() -> bool:
    """Right four times in five, and the speaker too: the ledger lists the
    quotes with no source first, as issues."""
    return (SCORES["found"] > 0 and SCORES["right"] >= 0.8 * SCORES["found"]
            and SCORES["speaker_right"] >= 0.8 * SCORES["right"])


def score_words() -> str:
    return (f"right {SCORES['right']} times in {SCORES['found']} on the marked passages, "
            f"the speaker {SCORES['speaker_right']} of {SCORES['right']}")


MIN_WORDS = 4                    # as F.8's quote rule: shorter is a title or a scare quote

_VERBS = (r"said|says|say|told|tells|tell|added|adds|asked|asks|recalled|recalls|explained|"
          r"explains|wrote|writes|noted|notes|replied|replies|insisted|insists|warned|warns|"
          r"admitted|admits|remembered|remembers|continued|continues|went\s+on|answered|"
          r"answers|argued|argues|declared|declares|stated|states|testified|testifies|"
          r"shouted|whispered|posted|tweeted|confirmed|confirms|acknowledged|conceded|"
          r"claimed|claims|complained|joked|laughed|sighed|recounted|recounts|read|reads|"
          r"described|describes|called|calls|put\s+it|puts\s+it|observed|added\s+later|"
          r"told\s+me|told\s+us")
_VERB = r"(?:" + _VERBS + r")"
_TITLES = (r"(?:Mr|Mrs|Ms|Mx|Dr|Mayor|Councillor|Councilor|Councilman|Councilwoman|Senator|"
           r"Sen|Rep|Representative|Gov|Governor|President|Judge|Justice|Officer|Detective|"
           r"Chief|Sheriff|Commissioner|Director|Professor|Prof|Minister|Secretary|Chair|"
           r"Superintendent|Principal|Inspector|Sergeant|Sgt|Captain|Capt|Father|Reverend|"
           r"Rev|Lord|Lady|Sir|Dame)\.?")
_CAP = r"[A-Z][\w'’-]+"
_NAME = (r"(?:" + _TITLES + r"\s+)?" + _CAP + r"(?:\s+(?:[A-Z]\.\s+)?" + _CAP + r"){0,3}")
_PRONOUNS = ("he", "she", "they", "i", "we", "it")
_PRONOUN = r"(?:[Hh]e|[Ss]he|[Tt]hey|I|[Ww]e|[Ii]t)"
_DESCRIBED = (r"(?:[Tt]he|[Aa]n?|[Oo]ne|[Aa]nother|[Hh]is|[Hh]er|[Tt]heir)\s+"
              r"(?:[\w'’-]+\s+){0,6}?[\w'’-]+")
_SPEAKER = r"(?P<who>" + _NAME + r"|" + _PRONOUN + r"|" + _DESCRIBED + r")"
# Capitalised words that start a sentence but are not a speaker.
_NOT_NAMES = {"The", "This", "That", "These", "Those", "But", "And", "When", "After",
              "Before", "Then", "So", "Yet", "Asked", "In", "On", "At", "For", "As", "If",
              "Now", "Still", "Later", "Today", "Yesterday", "Monday", "Tuesday", "Wednesday",
              "Thursday", "Friday", "Saturday", "Sunday", "HOST", "NOTE"}

# After the quotation: ", said Mayor Ana Ruiz" / ", Ruiz said" / ", she added".
_AFTER_VERB_FIRST = re.compile(r"^[\s,—–-]*" + _VERB + r"\s+(?P<who>" + _NAME + r"|"
                               + _DESCRIBED + r")(?=[\s,.;:!?)”\"]|$)")
_AFTER_WHO_FIRST = re.compile(r"^[\s,—–-]*" + _SPEAKER + r"\s+(?:\w+ly\s+)?" + _VERB + r"\b")
# Before it: "Paul Vance said: " / "said Ruiz, " / "she read me the entry for that night: ".
# Words between the verb and the quotation ("told the council") need the
# colon or comma that leads into it: "I read it in “The Valley Ledger”" is a title.
_BEFORE_WHO_VERB = re.compile(_SPEAKER + r"\s+(?:\w+ly\s+)?" + _VERB
                              + r"(?:\s+[\w'’ -]{0,40}?\s*[,:—–]|\s*[,:—–]?)\s*$")
_BEFORE_VERB_WHO = re.compile(r"\b" + _VERB + r"\s+(?P<who>" + _NAME + r")\s*[,:]\s*$")
_ACCORDING = re.compile(r"\baccording\s+to\s+(?P<who>" + _NAME + r"|" + _DESCRIBED + r")")
_LABEL = re.compile(r"^\s*(?P<who>[A-Z][A-Z0-9 .'’-]{0,30}):\s*$")
_DASH_LINE = re.compile(r"^\s*(?:[—―]|--|–)\s*(?P<who>.+?)\s*$")


@dataclass
class Quote:
    """One quotation, with offsets in the text it was found in."""
    start: int                     # the opening mark (or the block's first ``>``)
    end: int                       # after the closing mark
    words: str                     # what is quoted, marks and ``>`` taken off
    speaker: str = ""              # who the text says said it ("" when it does not)
    written: str = ""              # the attribution as written ("she", "Ruiz")
    block: bool = False
    closed: bool = True            # False: it runs on into the next paragraph
    pieces: List[Tuple[int, int]] = field(default_factory=list)   # each quoted span

    @property
    def named(self) -> bool:
        """The text names the speaker (not a pronoun, not a description)."""
        s = self.speaker
        return bool(s) and s[:1].isupper() and not re.match(_DESCRIBED + r"$", s)


# ── Quotation marks in one paragraph ───────────────────────────────────

def _spans(p: str) -> List[Tuple[int, int, bool]]:
    """(start, end, closed) of each quotation in the paragraph ``p``: from
    its opening mark to after its closing mark (or the paragraph's end when
    it is not closed)."""
    out: List[Tuple[int, int, bool]] = []
    i, n = 0, len(p)
    while i < n:
        ch = p[i]
        if ch == "“":
            j = p.find("”", i + 1)
            if j < 0:
                out.append((i, n, False))
                break
            out.append((i, j + 1, True))
            i = j + 1
            continue
        if ch == '"':
            if i > 0 and (p[i - 1].isdigit() or p[i - 1] in "'’"):
                i += 1                                   # 6' 2": an inch mark
                continue
            j = p.find('"', i + 1)
            if j < 0:
                if not p[:i].strip():
                    out.append((i, n, False))
                break
            out.append((i, j + 1, True))
            i = j + 1
            continue
        if ch == "‘" and (i == 0 or p[i - 1] in " \t(—–-“\"[") and i + 1 < n and p[i + 1] != " ":
            j = i + 1
            while True:
                j = p.find("’", j)
                if j < 0:
                    break
                after = p[j + 1:j + 2]
                if not after or not after.isalnum():
                    break
                j += 1
            if j > 0:
                out.append((i, j + 1, True))
                i = j + 1
                continue
        i += 1
    return out


def _inner(p: str, s: int, e: int, closed: bool) -> str:
    body = p[s + 1:e - 1] if closed else p[s + 1:e]
    return " ".join(body.split())


def _word_count(words: str) -> int:
    return len(re.findall(r"[\w'’-]+", words))


def _clean_who(who: str) -> str:
    who = " ".join((who or "").split()).strip(" ,.;:")
    who = re.sub(r"[’']s$", "", who)
    return who


def _ok_who(who: str) -> bool:
    if not who:
        return False
    first = who.split()[0]
    if first in _NOT_NAMES:
        return False
    if who.lower() in _PRONOUNS:
        return True
    if re.match(_DESCRIBED + r"$", who):
        return len(who.split()) >= 2
    return who[:1].isupper()


def _after(p: str, e: int) -> Optional[str]:
    tail = p[e:e + 120]
    for rx in (_AFTER_VERB_FIRST, _AFTER_WHO_FIRST):
        m = rx.match(tail)
        if m:
            who = _clean_who(m.group("who"))
            # "said Ruiz, the clerk": the name stops at the comma; a description
            # after the verb stops at the first comma too.
            if _ok_who(who):
                return who
    return None


def _before(p: str, s: int) -> Optional[str]:
    head = p[max(0, s - 160):s]
    m = _BEFORE_VERB_WHO.search(head)
    if m and _ok_who(_clean_who(m.group("who"))):
        return _clean_who(m.group("who"))
    # The sentence the quotation is in, up to it.
    cut = max(head.rfind(". "), head.rfind("? "), head.rfind("! "), head.rfind("”"),
              head.rfind('"'))
    clause = head[cut + 1:] if cut >= 0 else head
    m = None
    for m2 in _BEFORE_WHO_VERB.finditer(clause):
        m = m2
    if m is not None:
        who = _clean_who(m.group("who"))
        # "Paul Vance said", not "In a statement on Friday, Paul Vance said".
        if " " in who and not who.lower().startswith(("the ", "a ", "an ", "one ", "another ",
                                                       "his ", "her ", "their ")):
            parts = re.findall(_NAME, who)
            who = parts[-1] if parts else who
        if _ok_who(who):
            return who
    return None


def _according(sentence: str) -> Optional[str]:
    m = _ACCORDING.search(sentence)
    if m:
        who = _clean_who(re.split(r",", m.group("who"))[0])
        if _ok_who(who):
            return who
    return None


def _sentence_around(p: str, s: int, e: int) -> str:
    a = max(p.rfind(". ", 0, s), p.rfind("? ", 0, s), p.rfind("! ", 0, s))
    b_candidates = [x for x in (p.find(". ", e), p.find("? ", e), p.find("! ", e)) if x >= 0]
    b = min(b_candidates) if b_candidates else len(p)
    return p[a + 1 if a >= 0 else 0:b + 1]


def in_paragraph(p: str) -> List[Quote]:
    """The quotations in one paragraph (``>`` lines are read by ``find``),
    each with the speaker the text gives, in order. A run-on quotation (not
    closed) ends the list with ``end == len(p)``."""
    spans = _spans(p)
    out: List[Quote] = []
    k = 0
    while k < len(spans):
        s, e, closed = spans[k]
        pieces = [(s, e)]
        words = _inner(p, s, e, closed)
        who = _after(p, e) if closed else None
        # A quotation split by its attribution: “…,” Ruiz said, “…”
        while who is not None and k + 1 < len(spans) and words.rstrip().endswith(","):
            ns, ne, nclosed = spans[k + 1]
            gap = p[e:ns]
            if len(gap) > 60 or not re.search(_VERB, gap) or not gap.rstrip().endswith(","):
                break
            k += 1
            pieces.append((ns, ne))
            words = words + " … " + _inner(p, ns, ne, nclosed)
            e, closed = ne, nclosed
        if who is None:
            who = _before(p, s) or _according(_sentence_around(p, s, e))
        if who is None:
            # A second quotation of the same speaker after "Ruiz said." in the same paragraph.
            for prev in reversed(out):
                if prev.speaker and _after(p, prev.end) and re.match(
                        r"^[\s,—–-]*\S[^“\"‘]*[.!?]\s*$", p[prev.end:s]):
                    who = prev.speaker
                break
        words = words.rstrip(" ,;:")
        if _word_count(words) >= MIN_WORDS or who:
            out.append(Quote(s, e, words, who or "", who or "", closed=closed, pieces=pieces))
        k += 1
    return out


# ── A whole text ───────────────────────────────────────────────────────

def _block_lines(lines: List[str], i: int) -> int:
    j = i
    while j < len(lines) and re.match(r"^\s{0,3}>", lines[j]):
        j += 1
    return j


def find(text: str, mask: Optional[Callable[[str], str]] = None) -> List[Quote]:
    """Every quotation in ``text`` (a chapter), with offsets in ``text``.
    ``mask``: what blanks a paragraph's cues and speaker labels for a script
    (``script_marks.mask``), keeping its length; a label just before a
    quotation still names its speaker."""
    if not text:
        return []
    lines = text.split("\n")
    starts, pos = [], 0
    for ln in lines:
        starts.append(pos)
        pos += len(ln) + 1
    out: List[Quote] = []
    last_named = ""
    open_q: Optional[Quote] = None
    i = 0
    while i < len(lines):
        raw = lines[i]
        base = starts[i]
        if re.match(r"^\s{0,3}#{1,6}\s", raw):           # a heading
            open_q = None
            i += 1
            continue
        if re.match(r"^\s{0,3}>", raw):                  # a block quotation
            j = _block_lines(lines, i)
            body = [re.sub(r"^\s{0,3}>\s?", "", ln) for ln in lines[i:j]]
            who = ""
            if body and _DASH_LINE.match(body[-1]) and len(body) > 1:
                who = _clean_who(_DASH_LINE.match(body[-1]).group("who"))
                body = body[:-1]
            if not who and i > 0 and lines[i - 1].rstrip().endswith(":"):
                intro = lines[i - 1].rstrip()
                who = _before(intro + " “", len(intro) + 1) or ""
            if not who and j < len(lines) and _DASH_LINE.match(lines[j]):
                who = _clean_who(_DASH_LINE.match(lines[j]).group("who"))
            words = " ".join(" ".join(body).split())
            if words:
                written = who
                if who.lower() in _PRONOUNS:
                    who = last_named
                q = Quote(base, starts[j - 1] + len(lines[j - 1]), words, who, written,
                          block=True, pieces=[(starts[k], starts[k] + len(lines[k]))
                                              for k in range(i, j)])
                out.append(q)
                if q.named:
                    last_named = q.speaker
            open_q = None
            i = j
            continue
        para = mask(raw) if mask is not None else raw
        found = in_paragraph(para)
        # A paragraph that names someone first: "June Park runs the food bank."
        m = re.match(r"^\s*(" + _NAME + r")\b", para)
        if m and m.group(1).split()[0] not in _NOT_NAMES and len(m.group(1).split()) >= 2 \
                and (not found or found[0].start >= m.end()):
            last_named = _clean_who(m.group(1))
        indent = len(para) - len(para.lstrip())
        if open_q is not None and found and found[0].start == indent:
            q = found.pop(0)                       # the run-on quotation goes on here
            open_q.pieces += [(base + a, base + b) for a, b in q.pieces]
            open_q.words = open_q.words + " " + q.words
            open_q.end = base + q.end
            if not open_q.speaker and q.speaker:
                open_q.speaker = open_q.written = q.speaker
                if open_q.speaker.lower() in _PRONOUNS:
                    open_q.speaker = last_named if open_q.speaker.lower() != "i" else "I"
            if open_q.named:
                last_named = open_q.speaker
            open_q = open_q if not q.closed and not found else None
        else:
            open_q = None
        for q in found:
            if not q.speaker:
                m = _LABEL.match(raw[:q.start])
                if m:
                    label = m.group("who").strip()
                    q.speaker = q.written = label.title() if label.isupper() else label
            q.start += base
            q.end += base
            q.pieces = [(base + a, base + b) for a, b in q.pieces]
            if q.speaker.lower() in _PRONOUNS and q.speaker.lower() != "i":
                q.speaker = last_named
            out.append(q)
            if q.named:
                last_named = q.speaker
            open_q = q if not q.closed else None
        i += 1
    return [q for q in out if _word_count(q.words) >= MIN_WORDS or q.speaker]


# ── Comparing quotations ───────────────────────────────────────────────

_STOP = set("a an the and or but so of to in on at by for with from as is was were be been "
            "are it its this that i we you he she they me my our".split())
_TRANSLATE = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


def normal(words: str) -> str:
    """The words as compared: quotes straightened, lower case, spaces and
    the punctuation around them taken out."""
    t = (words or "").translate(_TRANSLATE).lower()
    return " ".join(re.findall(r"[\w']+", t))


def word_set(words: str) -> set:
    return {w for w in normal(words).split() if w not in _STOP}


def worded_differently(a: str, b: str) -> bool:
    """The same quotation given in other words: most of the shorter one's
    words are in the other, but they are not the same words."""
    if normal(a) == normal(b):
        return False
    sa, sb = word_set(a), word_set(b)
    if len(sa) < 3 or len(sb) < 3:
        return False
    shared = len(sa & sb)
    return shared >= 3 and shared >= 0.6 * min(len(sa), len(sb))


def same_speaker(a: str, b: str, names: Sequence[str] = ()) -> bool:
    """Two speakers as written are the same person ("Ruiz", "Mayor Ana Ruiz")."""
    wa, wb = _name_words(a), _name_words(b)
    if not wa or not wb:
        return False
    return wa[-1] == wb[-1] or set(wa) <= set(wb) or set(wb) <= set(wa)


def _name_words(who: str) -> List[str]:
    who = re.sub(r"^(?:the|a|an)\s+", "", (who or "").strip(), flags=re.I)
    words = [w for w in re.findall(r"[\w'’-]+", who) if not re.match(_TITLES + r"$", w)]
    return [w.lower() for w in words]
