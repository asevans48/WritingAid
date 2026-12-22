"""Claims that need a source, found by pattern (piece F.8, the no-model tier).

A nonfiction writer's worst mistake is a fact nobody can back. This module
finds, in one paragraph, the sentences that state something a fact-checker
would ask the source of, by what can be seen without a model:

* **figures**: money ("$40 million", "40 million dollars"), percentages,
  vote tallies ("voted 5–2"), large numbers ("1,250", "ninety years",
  "three hundred homes") and counts of people or things ("4 deaths");
* **dates**: a month with a day or a year ("March 3", "May 2021"), a year
  after "in", "since", "by" … ("in 1998"), a written date ("11/27/2026");
* **quotes**: words in quotation marks, four or more of them (shorter ones
  are a title or a scare quote);
* **attributions in the text**: "according to …", "studies show",
  "officials said", "reportedly", "it is estimated" — the text names a
  source the sources list does not have;
* **superlatives with a scope**: "the largest in the county's history",
  "the first … in the state", "a record", "unprecedented" ("the best",
  "the worst" are judgements, not facts, and are left alone);
* **named allegations**: a named person (two capitalised words, or a title
  and a name: "Mayor Ruiz") and a word of accusation in the same sentence
  ("embezzled", "lied", "accused", "charged with" …).

One flag per sentence, from the first thing found to the last, with a
message saying what was found. Questions are not claims (a quote in one
still is). A heading line is not read. Nothing here knows about sources or
projects: ``claim_flags`` (the editor) and ``claims_report`` (the
Critique) drop the sentences a source is linked to.

**The app never says a claim is true.** It says whether a source is
attached; every message says so.

No Qt, no model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Sequence, Tuple

KIND = "claim"
LABEL = "Unsourced claims"
NOT_TRUE = "The app does not say whether it is true."

# What was found, in the words the message uses (one sentence can hold several).
FIGURE, DATE, QUOTE, ATTRIBUTED, SUPERLATIVE, ALLEGATION = (
    "figure", "date", "quote", "attributed", "superlative", "allegation")
TO_COME = "to_come"                 # Z.5: a journalist's TK, a fact still to come
TO_COME_NOTE = "TK: to come. A fact still to be put in before this goes out."
NEEDED = "citation_needed"          # Z.15: a paper's [citation needed], underlined as TK is
NEEDED_NOTE = ("Citation needed: a reference still to be put in before this goes out "
               "(Insert ▾ ▸ Citation…).")
WHAT_WORDS = {FIGURE: "figure", DATE: "date", QUOTE: "quote", TO_COME: "to come",
              ATTRIBUTED: "claim credited in the text", SUPERLATIVE: "superlative",
              ALLEGATION: "allegation against a named person", NEEDED: "citation needed"}
ORDER = (ALLEGATION, QUOTE, FIGURE, SUPERLATIVE, DATE, ATTRIBUTED, TO_COME, NEEDED)

# Measured on benchmark/nonfiction/claims.json (scripts/score_claims.py, 27 Nov
# 2026): flags right of flags made, and the clean passages' rate per 1,000
# words. Four in five and at most 3 per 1,000 is the target (decision 3), so
# it starts ticked for Journalism and Editorial series (project_kind.CLAIMS_ON).
# Re-scored 28 Nov 2026 (F.9) with three passages naming People: 22 of 24.
SCORES = {"right": 22, "flags": 24, "clean_per_1000": 0.0}


def meets() -> bool:
    return SCORES["right"] >= 0.8 * SCORES["flags"] and SCORES["clean_per_1000"] <= 3.0


def score_words() -> str:
    """"right 22 times in 24 on the marked passages"."""
    return f"right {SCORES['right']} times in {SCORES['flags']} on the marked passages"


@dataclass
class Claim:
    start: int                      # offsets in the paragraph
    end: int
    sentence: Tuple[int, int]       # the sentence it is in
    what: List[str] = field(default_factory=list)
    text: str = ""

    @property
    def message(self) -> str:
        return message_for(self.what)


def message_for(what: List[str]) -> str:
    """"No source attached to this figure and superlative. The app does not
    say whether it is true." (an allegation says so first)."""
    if TO_COME in what:                              # Z.5: TK reads "to come", first
        rest = [w for w in what if w != TO_COME]
        return TO_COME_NOTE + (" " + message_for(rest) if rest else "")
    if NEEDED in what:                               # Z.15: likewise [citation needed]
        rest = [w for w in what if w != NEEDED]
        return NEEDED_NOTE + (" " + message_for(rest) if rest else "")
    parts = [WHAT_WORDS[w] for w in ORDER if w in what]
    if not parts:
        parts = ["claim"]
    said = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    line = f"No source attached to this {said}. {NOT_TRUE}"
    if ALLEGATION in what:
        line += " An allegation against a named person needs a source above all."
    return line


# ── Sentences ───────────────────────────────────────────────────────────

_ABBREV = re.compile(r"(?:^|[\s(“\"])(?:Mr|Mrs|Ms|Mx|Dr|St|Mt|Sr|Jr|Prof|Rev|Gov|Sen|Rep|Gen|"
                     r"Col|Lt|Sgt|Capt|Hon|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|"
                     r"No|Nos|vs|etc|Inc|Ltd|Co|Corp|approx|est|e\.g|i\.e|a\.m|p\.m|U\.S|U\.K|"
                     r"[A-Z])$")
_END = re.compile(r"[.!?…]+[\"”’')\]]*(?=\s+|$)")


def sentences(text: str) -> List[Tuple[int, int]]:
    """(start, end) of each sentence in ``text``. A full stop after a title,
    an initial or an abbreviation ("Dr.", "U.S.", "Sept.") does not end one,
    and neither does one inside a figure ("$4.5 million")."""
    out: List[Tuple[int, int]] = []
    start = 0
    for m in _END.finditer(text):
        if m.group(0).startswith(".") and len(m.group(0).rstrip("\"”’')]")) == 1:
            if _ABBREV.search(text[max(0, m.start() - 6):m.start()]):
                continue
        nxt = text[m.end():].lstrip()
        if nxt and nxt[0].islower():
            continue                            # "the U.S. economy", "4 p.m. yesterday"
        end = m.end()
        if text[start:end].strip():
            out.append(_trim(text, start, end))
        start = end
    if text[start:].strip():
        out.append(_trim(text, start, len(text)))
    return out


def _trim(text: str, s: int, e: int) -> Tuple[int, int]:
    while s < e and text[s].isspace():
        s += 1
    while e > s and text[e - 1].isspace():
        e -= 1
    return s, e


# ── The patterns ────────────────────────────────────────────────────────

_NUM = r"\d[\d,]*(?:\.\d+)?"
_SCALE = r"(?:thousand|million|billion|trillion|bn|m|k)\b"
_SPELLED_BIG = (r"(?:(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
                r"fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|a|several|"
                r"few)[\s-]+)?(?:hundred|thousand|million|billion|trillion)s?")
_TENS = (r"(?:ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|"
         r"nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)"
         r"(?:-(?:one|two|three|four|five|six|seven|eight|nine))?")
_COUNT_NOUNS = (r"(?:people|persons|residents|voters|votes|members|workers|employees|jobs|"
                r"homes|houses|households|families|children|students|patients|cases|deaths|"
                r"dead|victims|injuries|arrests|complaints|acres|hectares|gallons|litres|"
                r"liters|tons|tonnes|miles|kilometres|kilometers|wells|schools|stores|"
                r"companies|firms|signatures|counts|charges|years|months|days|"
                r"percent|properties|units|beds|buildings|businesses|officers|troops|"
                r"incidents|crimes|lawsuits|claims|accounts|sites|tests|samples|calls|letters|"
                r"emails|visits|flights|trips|cars|vehicles|trucks|boats|animals|trees|"
                r"milligrams|micrograms|grams|kilograms|kilos|ppm|degrees|feet|foot|metres|"
                r"meters|inches|centimetres|centimeters|millimetres|millimeters|mph|"
                r"megawatts|kilowatts|calories|doses|cubic|square)\b")

FIGURE_RES = [
    re.compile(r"[$£€¥]\s?" + _NUM + r"(?:\s?" + _SCALE + r")?", re.I),
    re.compile(r"\b" + _NUM + r"\s?(?:" + _SCALE + r"\s?)?(?:dollars|pounds|euros|yen)\b", re.I),
    re.compile(r"\b" + _NUM + r"\s?(?:%|percent\b|per\s?cent\b)", re.I),
    re.compile(r"\b(?:" + _TENS + r"|one|two|three|four|five|six|seven|eight|nine)\s+"
               r"(?:percent|per\s?cent)\b", re.I),
    re.compile(r"\b(?:voted|vote|votes|margin|won|lost|beat|defeated|passed|failed|"
               r"approved|rejected)\b[^.!?]{0,30}?\b\d{1,3}\s?(?:[–—-]|to)\s?\d{1,3}\b", re.I),
    re.compile(r"\b\d{1,3}(?:,\d{3})+(?:\.\d+)?\b"),
    re.compile(r"\b" + _NUM + r"\s(?:million|billion|trillion)\b", re.I),
    re.compile(r"\b" + _SPELLED_BIG + r"(?:\s+(?:of\s+)?[a-z]+)?\b", re.I),
    re.compile(r"\b" + _TENS + r"\s+(?:[a-z]+\s+)?" + _COUNT_NOUNS, re.I),
    re.compile(r"\b(?:[1-9]\d{1,2}|\d)\s+(?:[a-z]+\s+)?" + _COUNT_NOUNS, re.I),
]
# Numbers that are not figures to source: times, ages after a name, room
# and route numbers, ordinals, a chapter or page.
_NOT_FIGURE = re.compile(
    r"\b\d{1,2}:\d{2}\b|\b\d{1,2}\s?(?:a\.m\.|p\.m\.|am\b|pm\b)|"
    r"\b(?:room|route|highway|page|chapter|part|episode|no\.|number|flat|apartment|suite|"
    r"unit|interstate|platform|gate|bus|line|step)\s+\d+\b|"
    r"\b\d+(?:st|nd|rd|th)\b|"
    r"\b[\w-]+\s+(?:years|months|weeks|days|decades)\s+(?:ago|later|earlier|before)\b", re.I)
_YEAR = r"(?:1[6-9]\d\d|20\d\d)"
_MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
          r"Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
DATE_RES = [
    re.compile(r"\b" + _MONTH + r"\.?\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+" + _YEAR + r")?\b"),
    re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:of\s+)?" + _MONTH + r"(?:,?\s+" + _YEAR + r")?\b"),
    re.compile(r"\b" + _MONTH + r"\.?,?\s+" + _YEAR + r"\b"),
    re.compile(r"\b(?:in|since|by|until|from|before|after|during|of|between)\s+"
               r"(?:(?:early|late|mid|the\s+spring\s+of|the\s+summer\s+of|the\s+autumn\s+of|"
               r"the\s+fall\s+of|the\s+winter\s+of)[\s-]+)?" + _YEAR + r"\b(?!s)", re.I),
    re.compile(r"\b\d{1,2}/\d{1,2}/(?:\d{2}|\d{4})\b"),
]
# "May" is also a verb: only a month when a day or a year follows (above).
QUOTE_RE = re.compile(r"[“\"]([^”\"\n]{3,})[”\"]")
ATTRIBUTED_RES = [
    re.compile(r"\baccording\s+to\b[^,.;!?]{0,60}", re.I),
    re.compile(r"\b(?:studies|research|experts|scientists|officials|sources|critics|analysts|"
               r"reports?|data|figures|records|surveys?|polls?|statistics|documents|insiders)"
               r"\s+(?:\w+\s+)?(?:show|shows|showed|shown|suggest|suggests|suggested|say|says|"
               r"said|found|find|finds|indicate|indicates|indicated|confirm|confirms|"
               r"confirmed|estimate|estimates|estimated|reveal|reveals|revealed)\b", re.I),
    re.compile(r"\breportedly\b|\ballegedly\b|\bit\s+is\s+(?:widely\s+)?(?:believed|estimated|"
               r"reported|thought|understood)\b|\bis\s+said\s+to\b|\bwere\s+told\b", re.I),
]
_SUPER_WORDS = (r"largest|biggest|smallest|highest|lowest|oldest|youngest|longest|shortest|"
                r"fastest|slowest|richest|poorest|deadliest|costliest|wealthiest|busiest|"
                r"hottest|coldest|wettest|driest|heaviest|tallest|greatest|strongest|"
                r"most\s+\w+|least\s+\w+|fewest|first|only|last")
_SCOPE = (r"(?:in|of|on|across|since|anywhere\s+in)\s+(?:the\s+|its\s+|their\s+|his\s+|her\s+|"
          r"our\s+|a\s+)?(?:[\w'’-]+\s+){0,3}(?:history|county|city|state|country|nation|"
          r"world|region|province|district|town|valley|area|century|decade|decades|years|"
          r"record|records|memory|generation|europe|america|britain|england)\b|"
          r"\bever\b|\bon\s+record\b|\bof\s+all\s+time\b|\bsince\s+(?:records\s+began|"
          + _YEAR + r")\b|\bto\s+(?:be|become|win|hold|serve|reach|sell|build|open|run|lead|"
          r"head|chair|receive|earn|climb|cross|join|graduate|publish|own|found|enter)\b")
SUPERLATIVE_RES = [
    re.compile(r"\b(?:the|its|their|his|her|a)\s+(?:(?:single|second|third|fourth|fifth)\s+)?"
               r"(?:" + _SUPER_WORDS + r")\b(?:\s+[\w'’-]+){0,4}?\s+(?:" + _SCOPE + r")", re.I),
    re.compile(r"\b(?:a|an)\s+(?:all-time\s+)?record(?:-breaking|-setting)?\s+(?:high|low|"
               r"number|amount|year|turnout|sum|level|total|crowd|haul|\d|[$£€])[\w,.]*|"
               r"\bunprecedented\b|\bnever\s+before\b|\bfor\s+the\s+first\s+time\b", re.I),
]
_TITLES = (r"(?:Mr|Mrs|Ms|Mx|Dr|Mayor|Councillor|Councilor|Councilman|Councilwoman|Senator|"
           r"Sen|Rep|Representative|Gov|Governor|President|Judge|Justice|Officer|Detective|"
           r"Chief|Sheriff|Commissioner|Director|Professor|Prof|Minister|Secretary|Chair|"
           r"Chairman|Chairwoman|Superintendent|Principal|Inspector|Sergeant|Sgt|Captain|"
           r"Capt|Father|Reverend|Rev|Lord|Lady|Sir|Dame)\.?")
NAME_RE = re.compile(r"\b(?:" + _TITLES + r"\s+[A-Z][\w'’-]+(?:\s+[A-Z][\w'’-]+)?|"
                     r"[A-Z][a-z][\w'’-]*(?:\s+(?:[A-Z]\.\s+)?[A-Z][a-z][\w'’-]*)+)")
_ACCUSE = re.compile(
    r"\b(?:accused|accuses|accusing|alleged|alleges|allegedly|embezzl\w*|stole|steals|stolen|"
    r"defraud\w*|brib\w+|lied|lies\s+about|lying\s+about|misled|misleads|falsif\w+|"
    r"conceal\w*|covered\s+up|covers\s+up|launder\w*|harass\w*|assault\w*|abused|extort\w*|"
    r"cheated|colluded|conspired|plagiari[sz]\w*|fabricat\w+|kickbacks?|fraud\w*|corrupt\w*|"
    r"rigged|siphon\w*|misappropriat\w+|pocketed|charged\s+with|indicted|convicted|"
    r"arrested|sued|broke\s+the\s+law|violated|threatened|blackmail\w*|forged|"
    r"took\s+(?:a\s+)?bribes?|paid\s+off|hid\s+the)\b", re.I)
# Capitalised words that start a name match but are not people.
_NOT_NAMES = {"The", "This", "That", "These", "Those", "It", "In", "On", "At", "By", "For",
              "But", "And", "When", "After", "Before", "City", "County", "State", "Council",
              "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
              "January", "February", "March", "April", "May", "June", "July", "August",
              "September", "October", "November", "December", "New", "North", "South",
              "East", "West", "Last", "Next", "Our", "Their", "His", "Her", "A", "An"}


def _name_words(names: Sequence[str]) -> List[str]:
    """F.9: each word of a person's name from People ("Dana Shaw" → "Dana",
    "Shaw"), so "Shaw accused …" names a person."""
    out = []
    for n in names or ():
        for w in re.findall(r"[A-Z][\w'’-]+", n or ""):
            if len(w) >= 3 and w not in _NOT_NAMES and not re.match(_TITLES + r"$", w) \
                    and w not in out:
                out.append(w)
    return out


def _named_person(sentence: str, names: Sequence[str] = ()) -> Tuple[int, int] | None:
    found = _named_by_pattern(sentence)
    if found is not None or not names:
        return found
    words = _name_words(names)
    if not words:
        return None
    m = re.search(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b", sentence)
    return m.span() if m else None


def _named_by_pattern(sentence: str) -> Tuple[int, int] | None:
    for m in NAME_RE.finditer(sentence):
        words = m.group(0).split()
        if re.match(_TITLES + r"$", words[0]) or words[0].rstrip(".") in {
                t.rstrip(".") for t in ("Mr", "Mrs", "Ms", "Dr")}:
            return m.span()
        if words[0] in _NOT_NAMES or any(w in _NOT_NAMES for w in words[1:]):
            continue
        if any(re.search(r"(?:Council|Department|Authority|Company|Corporation|Board|"
                         r"Agency|Committee|Court|Office|Water|Road|Street|Avenue|Park|"
                         r"River|Lake|Valley|Times|Post|News)$", w) for w in words[1:]):
            continue                              # an organisation or a place
        return m.span()
    return None


def _hits(sentence: str, names: Sequence[str] = ()) -> List[Tuple[int, int, str]]:
    out: List[Tuple[int, int, str]] = []
    blocked = [m.span() for m in _NOT_FIGURE.finditer(sentence)]

    def free(s: int, e: int) -> bool:
        return not any(bs <= s and e <= be for bs, be in blocked)
    taken: List[Tuple[int, int]] = []
    for rx in DATE_RES:
        for m in rx.finditer(sentence):
            out.append((m.start(), m.end(), DATE))
            taken.append(m.span())
    for rx in FIGURE_RES:
        for m in rx.finditer(sentence):
            s, e = m.span()
            if not free(s, e) or any(ts <= s < te for ts, te in taken):
                continue
            if re.fullmatch(_YEAR, m.group(0).strip()):
                continue                            # a year on its own is a date, above
            out.append((s, e, FIGURE))
    for m in QUOTE_RE.finditer(sentence):
        if len(m.group(1).split()) >= 4:
            out.append((m.start(), m.end(), QUOTE))
    for rx in ATTRIBUTED_RES:
        for m in rx.finditer(sentence):
            out.append((m.start(), m.end(), ATTRIBUTED))
    for rx in SUPERLATIVE_RES:
        for m in rx.finditer(sentence):
            out.append((m.start(), m.end(), SUPERLATIVE))
    for m in _TK.finditer(sentence):                 # Z.5: TK left in a draft
        out.append((m.start(), m.end(), TO_COME))
    for m in _NEEDED.finditer(sentence):             # Z.15: [citation needed] left in one
        out.append((m.start(), m.end(), NEEDED))
    acc = _ACCUSE.search(sentence)
    if acc is not None:
        name = _named_person(sentence, names)
        if name is not None:
            s, e = min(name[0], acc.start()), max(name[1], acc.end())
            out.append((s, e, ALLEGATION))
    return out


# The writer's own account ("I have written this column for twelve years"):
# first-hand, not a claim to source; a quote or an allegation in it still is.
_FIRST_PERSON = re.compile(r"(?<![“\"'‘])\b(?:I|I'm|I've|I'd|I'll|my|me|myself)\b")
_OWN_ACCOUNT_OK = (QUOTE, ALLEGATION, TO_COME, NEEDED)
_TK = re.compile(r"\bTK\b")
_NEEDED = re.compile(r"\[citation needed\]", re.I)


def _own_account(sentence: str) -> bool:
    outside = QUOTE_RE.sub(lambda m: " " * len(m.group(0)), sentence)
    return bool(_FIRST_PERSON.search(outside))


def find(paragraph: str, names: Sequence[str] = ()) -> List[Claim]:
    """The claims in one paragraph, one per sentence, in order. ``names``:
    the People of a true story (F.9), whose one-word names count as a named
    person in an allegation."""
    if not paragraph or not paragraph.strip():
        return []
    if re.match(r"^\s{0,3}#{1,6}\s", paragraph):
        return []                                    # a heading
    out: List[Claim] = []
    for s0, e0 in sentences(paragraph):
        sentence = paragraph[s0:e0]
        hits = _hits(sentence, names)
        if hits and _own_account(sentence):
            hits = [h for h in hits if h[2] in _OWN_ACCOUNT_OK]
        if not hits:
            continue
        what = sorted({h[2] for h in hits}, key=ORDER.index)
        if sentence.rstrip("\"”’')] ").endswith("?") and QUOTE not in what \
                and TO_COME not in what and NEEDED not in what:
            continue                                 # a question asks; it does not claim
        start = s0 + min(h[0] for h in hits)
        end = s0 + max(h[1] for h in hits)
        while end > start and paragraph[end - 1] in " ,;:":
            end -= 1
        out.append(Claim(start, end, (s0, e0), what, paragraph[start:end]))
    return out


def sentence_of(paragraph: str, at: int) -> Tuple[int, int]:
    for s, e in sentences(paragraph):
        if s <= at < e or (at == e and e == len(paragraph)):
            return s, e
    return 0, len(paragraph)


def plain_sentences(paragraph: str, names: Sequence[str] = ()) -> List[Tuple[int, int]]:
    """The sentences with no claim found by pattern (what a model is asked
    about), headings and questions left out."""
    if not paragraph.strip() or re.match(r"^\s{0,3}#{1,6}\s", paragraph):
        return []
    flagged = {c.sentence for c in find(paragraph, names)}
    return [(s, e) for s, e in sentences(paragraph)
            if (s, e) not in flagged and len(paragraph[s:e].split()) >= 5
            and not paragraph[s:e].rstrip("\"”’')] ").endswith("?")]
