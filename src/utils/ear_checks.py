"""Checks for the ear (piece F.5): a sentence that reads well can be hard to
say and hard to follow by ear.

Like P.2a's and P.2b's checks, each is a kind in ``style_checks.KINDS``, so
it shows in the editor's highlights, the hover card (its suggestion, Fix
all, "Not a problem"), ✓ Checks ▾ ▸ Style checks (with its count), the
Companion's list of style issues and the next-fix queue. All five are **off
until ticked** (``EAR_KINDS`` is left out of ``style_checks.DEFAULT_KINDS``
and ``check_switches.MEETS_TARGET``); a Video series or a Podcast starts
with those that met four in five on the marked scripts ticked
(``project_kind.CHECKS["…"]["style_on"]``). Plain word scans, no model.

  breath       — a sentence too long to say in one breath (25+ spoken
                 words, about ten seconds at 150 words a minute), or one
                 that stacks two or more clauses before its point
  hard_to_say  — a run of close but different opening sounds ("six slick
                 ships", "she sells sea shells"), four or more words with
                 the same opening sound (three are Alliteration's), or a
                 pile of consonants across two words ("asked strangers")
  say_aloud    — numbers, dates, symbols and abbreviations a speaker has to
                 turn into words ("50%", "$40m", "11/27/2026", "e.g.",
                 "1,250,000", "&"), with the words to say instead
  misheard     — words a listener can mishear: "can't" (heard as "can"),
                 "fifteen" and "fifty" before a quantity, and a few
                 sound-alikes whose spelling the listener never sees
                 ("patients" and "patience", "aid" and "aide")
  lost_thread  — a "he" or "she" far from the name it stands for,
                 and asides in brackets or between dashes, which a listener
                 cannot see

The editor gives them the paragraph with a script's cues, speaker labels and
headings blanked (``script_marks.mask``; F.4), so none of those is flagged
or counted. In a Novel nothing is blanked: the text is the text.

Only "Reads badly aloud" and "can't" carry a suggestion (the words to say);
the others are for the writer to judge.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

EAR_KINDS = ("breath", "hard_to_say", "say_aloud", "misheard", "lost_thread")
EAR_KIND_SET = frozenset(EAR_KINDS)

SPOKEN_PACE = 150             # words a minute (runtime.DEFAULT_PACE)
BREATH_WORDS = 25             # about ten seconds aloud
FRONT_WORDS = 12              # words held before the point
FRONT_BREAKS = 2              # clause breaks before it
THREAD_WORDS = 35             # words between a pronoun and its name
QUIET_WORDS = 15              # ... with no pronoun of its own in between
ASIDE_WORDS = 3               # words in brackets that make an aside
DASH_ASIDE_WORDS = 5
SAME_SOUND_RUN = 4            # Alliteration flags three
NEAR_SOUND_RUN = 3
CLUSTER = 6                   # consonant sounds across one word gap


# ── One breath ─────────────────────────────────────────────────────────

SUBORDINATORS = frozenset("""
after although as because before if once since though unless until when whenever where
whereas wherever while despite given with without following during whether
""".split())
_BREAK_RX = re.compile(r"\s*(?:,|;|:|—|–|\s-\s)\s*")


def speaking_pace() -> int:
    """Words a minute for the seconds in the message: the open project's
    speaking pace for a timed kind (F.3), as the Say it aloud card uses, so
    one line never shows two second counts (G.19); 150 otherwise. A
    paragraph is checked without its project, so this asks for the open
    one. The flag itself (25 words) does not move with the pace."""
    try:
        from src.data import runtime
        from src.models import project_kind as pk
        project = pk.current()
        if project is not None and runtime.timed(project):
            return int(runtime.pace(project)) or SPOKEN_PACE
    except Exception:
        pass
    return SPOKEN_PACE


def _breath(text: str, sentences, add) -> None:
    from src.utils.style_checks import StyleIssue, _WORD_RX
    wpm = None
    for start, end, sent in sentences:
        words = _WORD_RX.findall(sent)
        n = len(words)
        if n >= BREATH_WORDS:
            wpm = wpm or speaking_pace()
            secs = round(n * 60 / wpm)
            add(StyleIssue("breath", start, end, sent,
                           f"Too long for one breath ({n} words, about {secs} seconds aloud) "
                           f"— split it where you would pause.", sentence_level=True))
            continue
        first = words[0].lower() if words else ""
        if not (first in SUBORDINATORS or (first.endswith("ing") and len(first) > 4)):
            continue
        breaks = list(_BREAK_RX.finditer(sent))
        if len(breaks) < FRONT_BREAKS:
            continue
        # Held: everything before the last break; the point comes after it.
        held = len(_WORD_RX.findall(sent[:breaks[-1].start()]))
        rest = len(_WORD_RX.findall(sent[breaks[-1].end():]))
        if held >= FRONT_WORDS and rest >= 2:
            add(StyleIssue("breath", start, end, sent,
                           f"{len(breaks)} clauses before the point — a listener has to hold "
                           f"them all. Say the main point first.", sentence_level=True))


# ── Hard to say ────────────────────────────────────────────────────────

# Opening sounds that are close but not the same (where the tongue trips).
SOUND_FAMILIES = ({"s", "sh", "z", "ch", "j"}, {"p", "b"}, {"t", "d"}, {"k", "g"},
                  {"f", "v", "th"}, {"r", "l"}, {"m", "n"})


def _families(sound: str) -> List[int]:
    return [i for i, fam in enumerate(SOUND_FAMILIES) if sound in fam]


def _sound(word: str) -> str:
    from src.utils.style_reports import opening_sound
    low = word.lower()
    if low.startswith("sh") or low.startswith("ch"):
        return low[:2]
    return opening_sound(low)


_VOWELS = set("aeiouy")
_DIGRAPHS = ("tch", "ch", "sh", "th", "ph", "ck", "ng", "wh", "gh", "qu")


def _consonant_sounds(cluster: str) -> int:
    """Roughly how many consonant sounds ``cluster`` (letters) holds."""
    n, i = 0, 0
    while i < len(cluster):
        for d in _DIGRAPHS:
            if cluster.startswith(d, i):
                if d != "gh":                 # "night": silent
                    n += 2 if d == "qu" else 1
                i += len(d)
                break
        else:
            ch = cluster[i]
            if i + 1 < len(cluster) and cluster[i + 1] == ch:
                i += 1                         # a doubled letter is one sound
            n += 2 if ch == "x" else 1
            i += 1
    return n


def _tail(word: str) -> str:
    w = word.lower().replace("’", "'")
    w = re.sub(r"'s$", "s", w)
    if len(w) > 3 and w.endswith("ed") and w[-3] not in _VOWELS and w[-3] not in "td":
        w = w[:-2] + "d"                      # "asked": the e is not said
    elif len(w) > 3 and w.endswith("es") and w[-3] not in _VOWELS and w[-3] not in "sxzhgc":
        w = w[:-2] + "s"                      # "makes"
    elif len(w) > 2 and w.endswith("e") and w[-2] not in _VOWELS:
        w = w[:-1]                            # a silent e
    m = re.search(r"[^aeiouy']+$", w)
    return m.group(0) if m else ""


def _head(word: str) -> str:
    w = word.lower()
    m = re.match(r"[^aeiouy']+", w)
    return m.group(0) if m else ""


def _hard_to_say(text: str, sentences, add) -> None:
    from src.utils.style_checks import GLUE, StyleIssue, _WORD_RX
    flagged: List[Tuple[int, int]] = []

    def flag(s: int, e: int, message: str) -> None:
        if any(s < b and a < e for a, b in flagged):
            return
        flagged.append((s, e))
        add(StyleIssue("hard_to_say", s, e, text[s:e], message))

    for start, _end, sent in sentences:
        words = [(m.group(0), start + m.start(), start + m.end()) for m in _WORD_RX.finditer(sent)]
        # Runs of opening sounds (one small word may sit between two).
        run: List[Tuple[str, int, int, str]] = []
        fams: set = set()
        gap = 0

        def flush() -> None:
            if not run:
                return
            sounds = {r[3] for r in run}
            unique = len({r[0].lower() for r in run}) == len(run)
            if not unique:
                return                         # a repeated word is an echo
            if len(sounds) == 1 and len(run) >= SAME_SOUND_RUN:
                flag(run[0][1], run[-1][2], f"{len(run)} words in a row start with the same "
                     f"sound — hard to say cleanly aloud. Try it out loud; change one word.")
            elif len(sounds) > 1 and len(run) >= NEAR_SOUND_RUN:
                flag(run[0][1], run[-1][2], "Close but different sounds in a row (a "
                     "tongue-twister) — try it out loud; change one word if you trip.")

        prev_end = None
        for w, s, e in words:
            low = w.lower()
            if prev_end is not None and re.search(r"[,;:—–()]", text[prev_end:s]):
                flush()                        # a pause: the run starts again
                run, fams, gap = [], set(), 0
            prev_end = e
            if low in GLUE or len(low) < 3:
                gap += 1
                if gap > 1:
                    flush()
                    run, fams = [], set()
                continue
            gap = 0
            snd = _sound(low)
            f = set(_families(snd)) if snd else set()
            if run and f and (fams & f):
                run.append((w, s, e, snd))
                fams &= f
            else:
                flush()
                run, fams = ([(w, s, e, snd)], f) if f else ([], set())
        flush()
        # Consonants piled up across a word gap.
        for (w1, s1, _e1), (w2, _s2, e2) in zip(words, words[1:]):
            between = text[_e1:_s2]
            if between.strip():
                continue                       # a comma or dash: a pause
            n = _consonant_sounds(_tail(w1)) + _consonant_sounds(_head(w2))
            if n >= CLUSTER:
                flag(s1, e2, f"{n} consonant sounds in a row across “{w1} {w2}” — hard to "
                     f"say at speed. Try it out loud.")


# ── Reads badly aloud ──────────────────────────────────────────────────

ABBREVIATIONS: Dict[str, str] = {
    "e.g.": "for example", "i.e.": "that is", "etc.": "and so on", "vs.": "versus",
    "vs": "versus", "approx.": "about", "esp.": "especially", "incl.": "including",
    "w/": "with", "w/o": "without", "a.k.a.": "also known as", "cf.": "compare",
    "viz.": "namely", "et al.": "and others", "p.a.": "a year",
}
_ABBR_RX = re.compile(r"(?<![\w.])(" + "|".join(re.escape(k) for k in sorted(
    ABBREVIATIONS, key=len, reverse=True)) + r")(?![\w/])", re.I)
UNITS: Dict[str, str] = {
    "km": "kilometers", "kg": "kilograms", "mph": "miles an hour", "km/h": "kilometers an hour",
    "kph": "kilometers an hour", "lbs": "pounds", "lb": "pounds", "ft": "feet",
    "cm": "centimeters", "mm": "millimeters", "ml": "milliliters", "hrs": "hours",
    "hr": "hours", "mins": "minutes", "min": "minutes", "sq": "square", "mg": "milligrams",
    "oz": "ounces", "yds": "yards",
}
_UNIT_RX = re.compile(r"\b(\d[\d,.]*)\s?(" + "|".join(re.escape(u) for u in sorted(
    UNITS, key=len, reverse=True)) + r")\b(?!\.\w)")
CURRENCY = {"$": "dollars", "£": "pounds", "€": "euros"}
SCALE = {"k": "thousand", "m": "million", "mn": "million", "bn": "billion", "b": "billion",
         "thousand": "thousand", "million": "million", "billion": "billion",
         "trillion": "trillion", "tn": "trillion"}
_MONEY_RX = re.compile(r"([$£€])\s?(\d[\d,]*(?:\.\d+)?)(?:\s?(k|mn|m|bn|b|tn|thousand|million|"
                       r"billion|trillion)\b)?", re.I)
_PERCENT_RX = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s?%")
_DATE_RX = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})\b")
_ISO_RX = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_RANGE_RX = re.compile(r"\b(\d{1,4})\s?[–-]\s?(\d{1,4})\b(?!\s?[–-])")
_FRACTION_RX = re.compile(r"(?<![\d/])(1/2|1/3|2/3|1/4|3/4)(?![\d/])")
FRACTIONS = {"1/2": "a half", "1/3": "a third", "2/3": "two thirds", "1/4": "a quarter",
             "3/4": "three quarters"}
_BIG_RX = re.compile(r"(?<![\d.,$£€])(\d{1,3}(?:,\d{3}){2,}|\d{7,})(?:\.\d+)?(?![\d,])")
_SYMBOL_RX = re.compile(r"(?<=\s)(&|\+|=|@)(?=\s)")
_NUMBERED_RX = re.compile(r"(?<![\w&])(#|~|No\.\s?)(\d[\d,.]*)")
SYMBOLS = {"&": "and", "+": "plus", "=": "equals", "@": "at", "#": "number", "~": "about"}
_URL_RX = re.compile(r"\b(?:https?://|www\.)[^\s)\]]+", re.I)
_ST_RX = re.compile(r"\bSt\.(?=\s)")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")


def _plain(n: str) -> float:
    return float(n.replace(",", ""))


def _short_number(value: float) -> str:
    """1250000 → "1.25 million"; 1234567 → "about 1.2 million"."""
    for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if value >= size:
            x = value / size
            exact = round(x, 2)
            if abs(exact - x) < 1e-9:
                shown = f"{exact:g}"
                return f"{shown} {word}"
            return f"about {round(x, 1):g} {word}"
    return f"{value:,.0f}"


def _say_aloud(text: str, add) -> None:
    from src.utils.style_checks import StyleIssue
    taken: List[Tuple[int, int]] = []

    def flag(s: int, e: int, say: str, why: str) -> None:
        if any(s < b and a < e for a, b in taken):
            return
        taken.append((s, e))
        add(StyleIssue("say_aloud", s, e, text[s:e],
                       f"{why} — say it this way: “{say}”.", suggestions=[say]))

    for m in _URL_RX.finditer(text):
        url = m.group(0).rstrip(".,;:")
        host = re.sub(r"^(?:https?://)?(?:www\.)?", "", url, flags=re.I).split("/")[0]
        if host and host != url:
            flag(m.start(), m.start() + len(url), host, "A web address read out in full")
    for m in _MONEY_RX.finditer(text):
        sym, amount, scale = m.group(1), m.group(2), (m.group(3) or "").lower()
        word = SCALE.get(scale, "")
        if not word and _plain(amount) >= 1e6:
            flag(m.start(), m.end(), f"{_short_number(_plain(amount))} {CURRENCY[sym]}",
                 "A long figure with a symbol")
        elif word:
            flag(m.start(), m.end(), f"{amount} {word} {CURRENCY[sym]}",
                 "The symbol is said last")
    for m in _PERCENT_RX.finditer(text):
        flag(m.start(), m.end(), f"{m.group(1)} percent", "A symbol")
    for m in _DATE_RX.finditer(text):
        a, b, y = int(m.group(1)), int(m.group(2)), m.group(3)
        month, day = (a, b) if a <= 12 and b > 12 else (b, a) if a > 12 else (a, b)
        if not (1 <= month <= 12 and 1 <= day <= 31):
            continue
        year = y if len(y) == 4 else ("20" + y if int(y) < 50 else "19" + y)
        sure = a > 12 or b > 12 or a == b
        flag(m.start(), m.end(), f"{MONTHS[month - 1]} {day}, {year}",
             "A date in figures" + ("" if sure else " (month first? a listener can't tell)"))
    for m in _ISO_RX.finditer(text):
        month, day = int(m.group(2)), int(m.group(3))
        if 1 <= month <= 12 and 1 <= day <= 31:
            flag(m.start(), m.end(), f"{MONTHS[month - 1]} {day}, {m.group(1)}",
                 "A date in figures")
    for m in _BIG_RX.finditer(text):
        flag(m.start(), m.end(), _short_number(_plain(m.group(0))), "A long figure")
    for m in _UNIT_RX.finditer(text):
        flag(m.start(), m.end(), f"{m.group(1)} {UNITS[m.group(2)]}", "A short unit")
    for m in _FRACTION_RX.finditer(text):
        flag(m.start(), m.end(), FRACTIONS[m.group(1)], "A fraction in figures")
    for m in _RANGE_RX.finditer(text):
        a, b = m.group(1), m.group(2)
        if len(b) < len(a) and len(a) == 4:
            b = a[:len(a) - len(b)] + b            # "1990-95" → 1995
        if int(b) > int(a):
            flag(m.start(), m.end(), f"{a} to {b}", "A range with a dash")
    for m in _ABBR_RX.finditer(text):
        word = ABBREVIATIONS[m.group(1).lower()]
        flag(m.start(), m.end(), word, "An abbreviation")
    for m in _NUMBERED_RX.finditer(text):
        sign = m.group(1).strip()
        flag(m.start(), m.end(), f"{SYMBOLS.get(sign, 'number')} {m.group(2)}",
             "A symbol" if sign in "#~" else "An abbreviation")
    for m in _ST_RX.finditer(text):
        nxt = text[m.end():m.end() + 30].strip()
        prev = text[max(0, m.start() - 20):m.start()].strip().split()
        say = "Street" if prev and prev[-1][:1].isupper() and not nxt[:1].isupper() else "Saint"
        flag(m.start(), m.end(), say, "Saint or Street? A listener only hears what you say")
    for m in _SYMBOL_RX.finditer(text):
        flag(m.start(), m.end(), SYMBOLS[m.group(0)], "A symbol")


# ── Could be misheard ──────────────────────────────────────────────────

_CANT_RX = re.compile(r"\bcan['’]t\b(?=\s+(?:\w+))", re.I)
_TEEN_TY = ("thirteen fourteen fifteen sixteen seventeen eighteen nineteen thirty forty fifty "
            "sixty seventy eighty ninety").split()
QUANTITIES = ("percent per cent dollars pounds euros million billion thousand hundred people "
              "years months weeks days hours minutes seconds miles kilometers kilometres cases "
              "deaths votes seats times homes jobs workers students patients officers "
              "families children acres feet meters metres").split()
_NUMBER_RX = re.compile(r"\b(" + "|".join(_TEEN_TY) + r"|1[3-9]|[3-9]0)\b(?:[\s-]+(?:a\s+)?)("
                        + "|".join(QUANTITIES) + r")\b", re.I)
_PARTNER = {"thirteen": "thirty", "fourteen": "forty", "fifteen": "fifty", "sixteen": "sixty",
            "seventeen": "seventy", "eighteen": "eighty", "nineteen": "ninety"}
_PARTNER.update({v: k for k, v in list(_PARTNER.items())})
for _n in range(13, 20):
    _PARTNER[str(_n)] = str((_n - 10) * 10)
    _PARTNER[str((_n - 10) * 10)] = str(_n)
# Sound-alikes where either word could stand in the sentence: on the page the
# spelling says which; aloud nothing does. (Wrong spellings are Homonyms'.)
EAR_PAIRS = [("patients", "patience"), ("principal", "principle"),
             ("residence", "residents"), ("assistance", "assistants"), ("aid", "aide"),
             ("aids", "aides"), ("censor", "sensor"), ("censors", "sensors"),
             ("eminent", "imminent"), ("discreet", "discrete"),
             ("complement", "compliment")]
_TWIN: Dict[str, str] = {}
for _a, _b in EAR_PAIRS:
    _TWIN.setdefault(_a, _b)
    _TWIN.setdefault(_b, _a)
_PAIR_RX = re.compile(r"\b(" + "|".join(sorted(_TWIN, key=len, reverse=True)) + r")\b", re.I)


def _misheard(text: str, add) -> None:
    from src.utils.style_checks import StyleIssue
    for m in _CANT_RX.finditer(text):
        word = m.group(0)
        add(StyleIssue("misheard", m.start(), m.end(), word,
                       f"“{word}” is easily heard as “can” — “cannot” keeps the no.",
                       suggestions=["Cannot" if word[0].isupper() else "cannot"]))
    for m in _NUMBER_RX.finditer(text):
        n = m.group(1)
        twin = _PARTNER.get(n.lower(), "")
        add(StyleIssue("misheard", m.start(1), m.end(1), n,
                       f"“{n}” and “{twin}” are easy to mishear — if the figure matters, "
                       f"say it again or another way."))
    seen = set()
    for m in _PAIR_RX.finditer(text):
        word = m.group(0)
        low = word.lower()
        if low in seen or _TWIN[low] in seen or (word[:1].isupper() and not word.isupper()
                           and text[:m.start()].rstrip()[-1:] not in ("", ".", "!", "?", ":")):
            continue                            # once a pair a paragraph; not a name
        seen.add(low)
        twin = _TWIN[low]
        add(StyleIssue("misheard", m.start(), m.end(), word,
                       f"“{word}” sounds like “{twin}”, and a listener never sees the "
                       f"spelling — make the words around it say which you mean."))


# ── Losing the thread ──────────────────────────────────────────────────

PRONOUN_FAMILY = {"he": "he", "him": "he", "his": "he", "himself": "he",
                  "she": "she", "her": "she", "hers": "she", "herself": "she"}
_NOT_NAMES = frozenset("""
i i'm i've i'd i'll the a an and but or so yet then now later today tomorrow yesterday
nobody nothing everyone everybody someone somebody nothing no yes one this that these those
there here when where why how what who which while after before since because although if
in on at by for from with of to as it its it's he she they we you my our your his her their
monday tuesday wednesday thursday friday saturday sunday january february march april may
june july august september october november december mr mrs ms dr
""".split())
_ASIDE_RX = re.compile(r"\(([^()]*)\)")
_DASH_RX = re.compile(r"(?:—|–|\s-\s)([^—–]+?)(?:—|–|\s-\s)")


def _lost_thread(text: str, sentences, add) -> None:
    from src.utils.style_checks import StyleIssue, _WORD_RX
    words = [(m.group(0), m.start(), m.end()) for m in _WORD_RX.finditer(text)]
    starts = {s for s, _e, _t in sentences}
    caps_mid = {w for w, s, _e in words if w[:1].isupper() and s not in starts}
    last_name: Optional[Tuple[int, str]] = None
    last_said: Dict[str, int] = {}
    for i, (w, s, e) in enumerate(words):
        low = w.lower().replace("’", "'")
        fam = PRONOUN_FAMILY.get(low)
        if fam is None:
            if (w[:1].isupper() and low not in _NOT_NAMES and len(w) > 1
                    and (s not in starts or w in caps_mid)):
                last_name = (i, w)
                last_said.clear()
            continue
        since_name = i - last_name[0] if last_name else i
        since_same = i - last_said.get(fam, -10 ** 6)
        if since_name >= THREAD_WORDS and since_same >= QUIET_WORDS:
            who = f" ({last_name[1]})" if last_name else ""
            add(StyleIssue("lost_thread", s, e, w,
                           f"“{w}” comes {since_name} words after the name it stands for{who} "
                           f"— a listener may have lost who. Say the name again."))
        last_said[fam] = i
    for rx, least, what in ((_ASIDE_RX, ASIDE_WORDS, "Brackets"),
                            (_DASH_RX, DASH_ASIDE_WORDS, "An aside between dashes")):
        for m in rx.finditer(text):
            inside = m.group(1)
            if len(_WORD_RX.findall(inside)) < least:
                continue
            add(StyleIssue("lost_thread", m.start(), m.end(), m.group(0),
                           f"{what} can't be heard — a listener loses the sentence around "
                           f"it. Make the aside its own sentence, or cut it."))


# ── How each was measured (the menu's tooltip says it) ─────────────────

# From ``scripts/score_ear_checks.py`` on ``benchmark/spoken/marked.json``
# (27 Nov 2026): flags right, and whether that meets four in five.
SCORES = {"breath": (4, 5), "hard_to_say": (3, 5), "say_aloud": (11, 12),
          "misheard": (7, 11), "lost_thread": (3, 3)}


def why(kind: str, project=None) -> str:
    """A line for the Style checks menu's tooltip: how often the check was
    right on the marked scripts, and how it starts for this kind."""
    if kind not in SCORES:
        return ""
    from src.models import project_kind as pk
    right, of = SCORES[kind]
    line = f"\nOn the marked scripts, {right} of {of} of its flags were right"
    if right * 5 >= of * 4:
        here = kind in pk.starts_on(pk.kind_of(project), "style")
        return line + (" (meets four in five), so it starts ticked here." if here else
                       " (meets four in five): it starts ticked in a Video series or a "
                       "Podcast only.")
    return line + " (below four in five), so it starts unticked for every kind."


# ── Entry point (called by style_checks._analyze) ────────────────────────

def analyze(text: str, sentences, kinds, add, document: Optional[str] = None) -> None:
    if "breath" in kinds:
        _breath(text, sentences, add)
    if "hard_to_say" in kinds:
        _hard_to_say(text, sentences, add)
    if "say_aloud" in kinds:
        _say_aloud(text, add)
    if "misheard" in kinds:
        _misheard(text, add)
    if "lost_thread" in kinds:
        _lost_thread(text, sentences, add)
