"""Voice for a draft (piece A.17, 4 Dec; no model).

Everything here reads the writer's text through ``drafted_text.own_words``
(A.16), so a model's words never stand for the writer's.

* :func:`voice_match` — how close a passage is to the writer's own
  chapters, with the differences named in words, both figures and the
  way to go (:class:`Match`).
* :func:`lexicon` — what is distinctive in the writer's words, not only
  their rhythm: favourite words and phrases (against the spelling
  dictionary's word-frequency table the app already bundles), where their
  comparisons come from, how paragraphs open and close, what the writer
  does not do (:class:`Lexicon`).
* :func:`voice_brief` — what a model is given to write in the writer's
  voice: the measures as plain instructions, the tense and person, the
  Prose Profile's words and rules, the writer's own passages chosen for
  the beat, the people's speech, and the lexicon's short form.

**The measure** (A.17's Outcome has the figures). ``voice_groups``'
``separation`` and its lines (0.45, 0.67) are calibrated on samples of
thirty ratings; a single passage against the writer's chapters does not
separate on them. Here a passage's fingerprint is compared with the
writer's own text cut into passages of the same length
(:data:`PASSAGE_WORDS`): the distance is the root mean square of each
measure's difference in the writer's own spread (floored at half the
spread of ordinary prose, so a few chapters are not over-trusted).
Measured on twelve public-domain novels: a held-out passage of the same
writer is under :data:`YOURS_BELOW` three times in four and under
:data:`NOT_YOURS_FROM` nine times in ten; another writer's passage is at
or over :data:`NOT_YOURS_FROM` half the time and more.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

#: The writer's text is cut into passages of this many words to compare
#: a passage with; a passage shorter than this is "too short to measure".
PASSAGE_WORDS = 400
YOURS_BELOW = 1.2
NOT_YOURS_FROM = 1.45
#: Half the spread of each measure across twelve novels' 400-word passages.
SPREAD_FLOOR = [0.52, 0.17, 5.89, 0.0, 0.08, 0.12, 0.6, 0.33, 2.44, 3.01, 1.12, 0.54,
                1.38, 1.51, 13.58, 4.8, 6.7, 4.21, 2.67, 1.73, 1.3, 4.71, 2.46]
YOURS, CLOSE, NOT_YOURS, TOO_SHORT = "yours", "close", "not yours", "too short to measure"


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9’']+", text or ""))


def _paras(text: str) -> List[str]:
    from src.data.drafted_text import paragraphs
    return paragraphs(text)


def passages(text: str, words: int = PASSAGE_WORDS) -> List[str]:
    """``text`` cut at paragraph ends into passages of about ``words``."""
    out, cur, n = [], [], 0
    for p in _paras(text):
        cur.append(p)
        n += _count(p)
        if n >= words:
            out.append("\n\n".join(cur))
            cur, n = [], 0
    return out


# ── The measure ────────────────────────────────────────────────────────

@dataclass
class Difference:
    measure: str
    yours: float
    this: float
    words: str


@dataclass
class Match:
    distance: float                    # nan when it could not be measured
    verdict: str                       # YOURS, CLOSE, NOT_YOURS or TOO_SHORT
    differences: List[Difference] = field(default_factory=list)
    enough: bool = False               # the passage and the writer's text long enough
    own_words: int = 0                 # the writer's words it was measured against
    note: str = ""

    @property
    def words(self) -> str:
        if self.verdict == TOO_SHORT:
            return self.note or "Too short to measure against your voice."
        head = {YOURS: "Close to your voice", CLOSE: "Near your voice",
                NOT_YOURS: "Not in your voice yet"}[self.verdict]
        out = f"{head} (distance {self.distance:.2f}; yours is under {YOURS_BELOW})."
        if self.differences:
            out += " " + " ".join(d.words for d in self.differences)
        return out + (" " + self.note if self.note else "")


_HOW = {
    "sentence_len_mean": ("Your sentences average {y:.0f} words; this averages {t:.0f}",
                          "shorten them", "lengthen them"),
    "sentence_len_spread": ("Your sentence lengths vary by {y:.1f} words; this varies by {t:.1f}",
                            "vary them less", "vary them more"),
    "short_sentences_pct": ("{y:.0f}% of your sentences are short; here {t:.0f}%",
                            "fewer short ones", "more short ones"),
    "sentences_per_paragraph": ("Your paragraphs run {y:.1f} sentences; these run {t:.1f}",
                                "shorter paragraphs", "longer paragraphs"),
    "dialogue_pct": ("{y:.0f}% of your words are dialogue; here {t:.0f}%",
                     "less talk", "more talk"),
    "contractions_per_100_words": ("You use {y:.1f} contractions in 100 words; this uses {t:.1f}",
                                   "fewer contractions", "more contractions"),
    "adverbs_per_100_words": ("You use {y:.1f} -ly adverbs in 100 words; this uses {t:.1f}",
                              "fewer adverbs", "more adverbs"),
    "word_len_mean": ("Your words average {y:.1f} letters; these {t:.1f}",
                      "plainer words", "longer words"),
    "past_tense_pct": ("Your narration is {y:.0f}% past tense; this is {t:.0f}%",
                       "more present tense", "more past tense"),
    "first_person_pct": ("Your pronouns are {y:.0f}% first person; here {t:.0f}%",
                         "less first person", "more first person"),
}


def _difference(measure: str, y: float, t: float) -> Difference:
    from src.ai.voice_fingerprint import LABELS
    if measure in _HOW:
        lead, down, up = _HOW[measure]
        words = lead.format(y=y, t=t) + ": " + (down if t > y else up) + "."
    else:
        label = LABELS.get(measure, measure.replace("_", " "))
        words = (f"Your {label}: {y:.1f}; here {t:.1f}: "
                 + ("fewer" if t > y else "more") + ".")
    return Difference(measure, y, t, words[0].upper() + words[1:])


def _reference(own_text: str) -> Optional[Tuple[np.ndarray, np.ndarray]]:
    from src.ai.voice_fingerprint import vector_of
    vs = [v for v in (vector_of(p) for p in passages(own_text)) if v is not None]
    if len(vs) < 2:
        return None
    m = np.asarray(vs, dtype=float)
    return m.mean(axis=0), m.std(axis=0, ddof=1)


def measure(text: str, own_text: str, *, top: int = 4) -> Match:
    """The match of ``text`` with ``own_text`` (the writer's own words)."""
    from src.ai.voice_fingerprint import MEASURES, vector_of
    n_own = _count(own_text)
    n = _count(text)
    if n < PASSAGE_WORDS:
        return Match(float("nan"), TOO_SHORT, own_words=n_own,
                     note=f"Too short to measure: {n} words; it takes {PASSAGE_WORDS}.")
    ref = _reference(own_text)
    v = vector_of(text)
    if ref is None or v is None:
        return Match(float("nan"), TOO_SHORT, own_words=n_own,
                     note=f"Too little of your own writing to measure against ({n_own:,} words).")
    mu, sd = ref
    sd = np.maximum(sd, np.asarray(SPREAD_FLOOR[:len(sd)], dtype=float))
    keep = sd > 1e-9
    z = np.zeros_like(mu)
    z[keep] = (np.asarray(v) - mu)[keep] / sd[keep]
    dist = float(math.sqrt(float((z[keep] ** 2).mean())))
    verdict = YOURS if dist < YOURS_BELOW else CLOSE if dist < NOT_YOURS_FROM else NOT_YOURS
    order = sorted((i for i in range(len(z)) if keep[i] and abs(z[i]) >= 1.0),
                   key=lambda i: -abs(z[i]))
    diffs = [_difference(MEASURES[i], float(mu[i]), float(v[i])) for i in order[:top]]
    from src.data import drafted_text as dt
    return Match(dist, verdict, diffs, enough=n_own >= dt.THIN_BELOW, own_words=n_own,
                 note="" if n_own >= dt.THIN_BELOW else
                 f"Measured against only {n_own:,} of your words: a rough match.")


def own_before(project: Any, chapter: Any = None):
    """The writer's own words in the chapters before ``chapter`` (all when
    None, or when it is the first)."""
    from src.data import drafted_text as dt
    chs = dt._chapters(project)
    if chapter is not None and chapter in chs and chs.index(chapter) > 0:
        chs = chs[:chs.index(chapter)]
    elif chapter is not None and chapter in chs:
        chs = [c for c in chs if c is not chapter]
    return dt.own_words(project, chs)


def voice_match(text: str, project: Any, *, chapter: Any = None, own: Any = None) -> Match:
    own = own if own is not None else own_before(project, chapter)
    return measure(text, own.text)


# ── What is distinctive ────────────────────────────────────────────────

@dataclass
class Lexicon:
    words: List[Tuple[str, int, float]] = field(default_factory=list)   # word, count, times ordinary
    phrases: List[Tuple[str, int]] = field(default_factory=list)
    comparisons: List[Tuple[str, List[str]]] = field(default_factory=list)  # where from, examples
    opens: str = ""
    closes: str = ""
    does_not: List[str] = field(default_factory=list)

    def short(self, n_words: int = 12) -> str:
        lines = []
        if self.words:
            lines.append("Words you favour (use one only where it belongs; never lean on them): "
                         + ", ".join(w for w, _c, _r in self.words[:n_words]) + ".")
        if self.phrases:
            lines.append("Turns of phrase you repeat: " + "; ".join(
                f"“{p}”" for p, _c in self.phrases[:5]) + ".")
        if self.comparisons:
            lines.append("Your comparisons come from " + "; ".join(
                f"{d} ({', '.join(ex[:3])})" for d, ex in self.comparisons[:3]) + ".")
        if self.opens:
            lines.append(self.opens)
        if self.closes:
            lines.append(self.closes)
        if self.does_not:
            lines.append("You do not: " + "; ".join(self.does_not) + ".")
        return "\n".join(lines)


_STOP = set("""a an the and or but if so of to in on at by for with from as is was were be been
being are am it its it's i me my we us our you your he him his she her they them their this that
these those there here then than not no nor too very can could would should will shall may might
must do does did done have has had having into out up down over under again once all any both each
few more most other some such only own same just now also what which who whom whose when where why
how one two about after before because while through during above below off s t don't didn't
i'm i'd i'll he'd she'd they'd we'd you'd it'd said upon""".split())
_DOMAINS = {"noun.animal": "animals", "noun.body": "the body", "noun.artifact": "made things",
            "noun.object": "the land and the sea", "noun.plant": "plants",
            "noun.phenomenon": "weather and nature", "noun.person": "people",
            "noun.food": "food", "noun.substance": "substances", "noun.event": "events",
            "noun.location": "places", "noun.feeling": "feelings", "noun.act": "acts",
            "noun.state": "states", "noun.communication": "speech and writing",
            "noun.time": "time", "noun.shape": "shapes", "noun.group": "groups"}
_SIMILE_NOUN = re.compile(r"\b(?:like|as if|as though)\s+(?:a|an|the|some)\s+"
                          r"(?:[a-z]+\s+){0,2}?([a-z]{3,})\b", re.I)


def _frequency():
    try:
        from spellchecker import SpellChecker
        f = SpellChecker().word_frequency
        return f, float(f.total_words)
    except Exception as e:                       # noqa: BLE001
        print(f"[draft voice] no word-frequency table: {e}")
        return None, 0.0


def _story_terms(project: Any) -> set:
    terms = set()
    try:
        from src.ai.rewrite_quality import known_names_for
        for n in known_names_for(project):
            terms |= {w.lower() for w in re.findall(r"[A-Za-z’']+", n)}
    except Exception:
        pass
    wb = getattr(project, "worldbuilding", None)
    try:
        from src.ai.chat_actions import element_lists
        for items in element_lists(project).values():
            for it in items or []:
                terms |= {w.lower() for w in re.findall(r"[A-Za-z’']+", getattr(it, "name", "") or "")}
    except Exception:
        pass
    _ = wb
    return terms


def _lexname(noun: str) -> str:
    try:
        from nltk.corpus import wordnet as wn
        syns = wn.synsets(noun, "n")
        return syns[0].lexname() if syns else ""
    except Exception:
        return ""


def lexicon(own: Any, project: Any = None, *, min_count: int = 4, times: float = 4.0) -> Lexicon:
    """What is distinctive in the writer's own words (``own``: an
    ``Own`` from ``drafted_text.own_words``, or plain text)."""
    text = own if isinstance(own, str) else getattr(own, "text", "") or ""
    by_ch = ({"all": text} if isinstance(own, str)
             else dict(getattr(own, "text_by_chapter", {}) or {"all": text}))
    out = Lexicon()
    if _count(text) < 300:
        return out
    tokens = re.findall(r"[A-Za-z][A-Za-z’']*", text)
    capital = Counter(t.lower() for t in tokens if t[0].isupper())
    low = [t.lower().replace("’", "'") for t in tokens]
    c = Counter(low)
    total = float(len(low))
    skip = _story_terms(project) if project is not None else set()
    in_chapters = Counter()
    for t in by_ch.values():
        for w in set(x.lower().replace("’", "'") for x in re.findall(r"[A-Za-z][A-Za-z’']*", t)):
            in_chapters[w] += 1
    freq, ftotal = _frequency()
    many = len(by_ch) > 1
    if freq is not None and ftotal:
        cands = []
        for w, n in c.items():
            if (n < min_count or w in _STOP or len(w) < 3 or w in skip
                    or capital[w] > n * 0.6 or (many and in_chapters[w] < 2)):
                continue
            ordinary = (freq[w] + 1.0) / ftotal
            ratio = (n / total) / ordinary
            if ratio >= times:
                cands.append((w, n, ratio))
        cands.sort(key=lambda x: -(math.log(x[2]) * math.sqrt(x[1])))
        out.words = [(w, n, round(r, 1)) for w, n, r in cands[:25]]
    grams = Counter()
    for t in by_ch.values():
        ws = [x.lower() for x in re.findall(r"[A-Za-z][A-Za-z’']*", t)]
        for k in (2, 3):
            for i in range(len(ws) - k + 1):
                g = ws[i:i + k]
                if all(x in _STOP for x in g) or any(x in skip for x in g):
                    continue
                if g[0] in _STOP and g[-1] in _STOP:
                    continue
                grams[" ".join(g)] += 1
    out.phrases = [(g, n) for g, n in grams.most_common(60) if n >= 3
                   and not any(capital[x] > c[x] * 0.6 for x in g.split())][:10]
    domains: Dict[str, List[str]] = {}
    for m in _SIMILE_NOUN.finditer(text):
        noun = m.group(1).lower()
        if noun in _STOP or noun in skip or capital[noun] > c[noun] * 0.6:
            continue
        d = _DOMAINS.get(_lexname(noun))
        if d:
            domains.setdefault(d, [])
            if noun not in domains[d]:
                domains[d].append(noun)
    out.comparisons = sorted(domains.items(), key=lambda kv: -len(kv[1]))[:4]
    paras = [p for t in by_ch.values() for p in _paras(t)]
    if len(paras) >= 8:
        def share(pred) -> float:
            return 100.0 * sum(1 for p in paras if pred(p)) / len(paras)
        talk = share(lambda p: p.lstrip()[:1] in "\"“'‘")
        pron = share(lambda p: (re.findall(r"[A-Za-z']+", p) or [""])[0].lower()
                     in {"i", "he", "she", "we", "they", "it"})
        out.opens = (f"Your paragraphs open with speech {talk:.0f}% of the time and with a "
                     f"pronoun {pron:.0f}%.")
        from src.ai.ai_tells import sentences
        lasts = [(sentences(p) or [p])[-1] for p in paras]
        short = 100.0 * sum(1 for s in lasts if _count(s) < 8) / len(lasts)
        out.closes = f"{short:.0f}% of your paragraphs end on a short sentence (under 8 words)."
    sents = len(re.findall(r"[.!?]", text)) or 1
    if text.count(";") * 100.0 / sents < 0.5:
        out.does_not.append("use semicolons")
    if (text.count("—") + text.count(" - ") + text.count("--")) * 100.0 / sents < 0.5:
        out.does_not.append("use dashes")
    if text.count("!") * 100.0 / sents < 0.5:
        out.does_not.append("use exclamation marks")
    saids = len(re.findall(r"\bsaid\b", text, re.I))
    if saids >= 15 and not re.search(r"\bsaid \w+ly\b", text, re.I):
        out.does_not.append("put adverbs on “said”")
    from src.ai import writer_voice as wv
    narr = wv._narration_only(text)
    if _count(narr) > 500 and not re.search(
            r"\b\w+(?:n't|'re|'ve|'ll|'d|'m)\b", narr.replace("’", "'"), re.I):
        out.does_not.append("use contractions in narration")
    return out


# ── The brief a model writes from ──────────────────────────────────────

_EXAMPLES = {"small": 2, "mid": 4, "large": 6, "frontier": 6}


def _scene_kind(text: str) -> str:
    from src.ai.dialogue_craft import dialogue_share
    try:
        return "talk" if dialogue_share(text) >= 0.35 else "action"
    except Exception:
        return "action"


def choose_examples(project: Any, chapter: Any, own: Any, *, n: int, pov: str = "",
                    kind: str = "", words: int = 220) -> List[str]:
    """The writer's own passages for a beat: the same point of view first
    (when there is one), then the same kind of scene, then the nearest
    chapter. Only the writer's own words."""
    from src.data import drafted_text as dt
    chs = dt._chapters(project)
    idx = {getattr(c, "id", ""): i for i, c in enumerate(chs)}
    here = idx.get(getattr(chapter, "id", ""), len(chs))
    by_id = {getattr(c, "id", ""): c for c in chs}
    cands = []
    for cid, text in (getattr(own, "text_by_chapter", {}) or {}).items():
        ch = by_id.get(cid)
        cpov = _s(getattr(getattr(ch, "planning", None), "pov_character", "")).lower()
        for k, p in enumerate(passages(text, words)):
            if _count(p) > words * 2:
                p = " ".join(p.split()[:words * 2])
            score = (0 if (pov and cpov == pov.lower()) else 1,
                     0 if (kind and _scene_kind(p) == kind) else 1,
                     abs(here - idx.get(cid, 0)), k)
            cands.append((score, p))
    cands.sort(key=lambda x: x[0])
    out, seen = [], set()
    for _sc, p in cands:
        key = p[:80]
        if key not in seen:
            seen.add(key)
            out.append(p)
        if len(out) >= n:
            break
    return out


def _instructions(own_text: str) -> List[str]:
    from src.ai.voice_fingerprint import fingerprint
    fp = fingerprint(own_text)
    if not fp.ok:
        return []
    d = fp.as_dict()
    commas = own_text.count(",") / max(1, len(re.findall(r"[.!?]", own_text)))
    marks = []
    if d["em_dashes_per_100_sentences"] >= 5:
        marks.append("dashes")
    if d["semicolons_per_100_sentences"] >= 5:
        marks.append("semicolons")
    if d["colons_per_100_sentences"] >= 3:
        marks.append("colons")
    lines = [
        f"Sentences average {d['sentence_len_mean']:.0f} words, varying by about "
        f"{d['sentence_len_spread']:.0f}; {d['short_sentences_pct']:.0f}% are under 8 words.",
        f"Paragraphs run about {d['sentences_per_paragraph']:.1f} sentences.",
        f"About {d['dialogue_pct']:.0f}% of the words are dialogue.",
        f"{d['opens_pronoun_pct'] + d['opens_name_pct']:.0f}% of sentences open on their subject "
        f"(a pronoun or a name); {d['opens_conjunction_pct']:.0f}% on And, But or So.",
        f"{d['contractions_per_100_words']:.1f} contractions and "
        f"{d['adverbs_per_100_words']:.1f} -ly adverbs per 100 words; about {commas:.1f} commas "
        "a sentence.",
    ]
    if marks:
        lines.append("Favourite marks: " + ", ".join(marks) + ".")
    return lines


def _speech(project: Any, people: Sequence[str], own_text: str, about: str = "") -> List[str]:
    from src.ai import prompt_mends as pm
    chosen = None
    if pm.on("voice_speech") and people:         # X.13b (V6): the most characteristic
        try:
            from src.ai import voice_block as vb
            chosen = vb.speaker_lines(project, people, own_text, about)
        except Exception:
            chosen = None
    out = []
    try:
        from src.ai.dialogue_craft import lines_by_speaker
        names = tuple(people)
        if pm.on("speech_names") and people:      # X.13b: attributed against every name
            names = tuple(c.name for c in getattr(project, "characters", []) or []
                          if getattr(c, "name", "")) + tuple(
                p for p in people if p not in {c.name for c in
                                               getattr(project, "characters", []) or []})
        said = lines_by_speaker(own_text, names) if people and chosen is None else {}
    except Exception:
        said = {}
    for name in people:
        rec = next((c for c in getattr(project, "characters", []) or []
                    if _s(c.name).lower() == _s(name).lower()), None)
        style = _s(getattr(rec, "speaking_style", "")) if rec is not None else ""
        lines = chosen.get(name, []) if chosen is not None else \
            [q for q in said.get(name, []) if 3 <= _count(q) <= 30][:2]
        if style or lines:
            bit = f"{name}: " + (style or "")
            if lines:
                bit += (" — " if style else "") + " / ".join(f"“{q}”" for q in lines)
            out.append(bit)
    return out


def voice_brief(project: Any, chapter: Any, tier: str = "mid", room: int = 6000, *,
                pov: str = "", people: Sequence[str] = (), beat_text: str = "",
                own: Any = None, lex: Optional[Lexicon] = None, skip: int = 0) -> str:
    """What the model is given to write in the writer's voice, fitted to
    ``room`` characters. Private terms are redacted. ``skip``: start the
    writer's passages that many further down the list (A.23: versions of
    a beat differ by the passages they are shown)."""
    from src.ai import privacy
    from src.ai.rewrite_quality import avoid_phrases, person_and_tense
    from src.data import prose_extras as px
    own = own if own is not None else own_before(project, chapter)
    own_text = own.text
    from src.ai import prompt_mends as pm
    parts: List[Tuple[str, str]] = []
    inst = _instructions(own_text)
    if inst:
        parts.append((pm.say(project, "THE WRITER'S VOICE (measured from their own chapters)"),
                      "\n".join("- " + x for x in inst)))
    person, tense = person_and_tense(own_text[-20000:])
    if person or tense:
        parts.append(("PERSON AND TENSE", pm.say(project, f"Write in the {person or 'same'} "
                                                          f"person, {tense or 'same'} tense, as "
                                                          "the chapters before.")))
    pp = getattr(project, "prose_profile", None)
    prof = []
    if pp is not None:
        for k in ("tone", "style", "voice", "genre"):
            v = _s(getattr(pp, k, ""))
            if v:
                prof.append(f"{k.capitalize()}: {v}")
        rules = px.rules(pp)
        if rules and not pm.on("said_once"):   # X.12: the house rules carry the list
            prof.append("Never write: " + "; ".join(rules))
        notes = _s(getattr(pp, "notes", ""))
        if notes:
            prof.append("Notes: " + notes)
    try:
        banned = avoid_phrases()
    except Exception:
        banned = []
    if banned:
        prof.append("Avoid these phrases: " + "; ".join(banned[:20]))
    try:                                              # A.23: habits the writer kept
        from src.ai import draft_habits
        prof += draft_habits.as_rules(project)
    except Exception:
        pass
    if prof:
        parts.append(("THE WRITER'S OWN WORDS ON THEIR STYLE", "\n".join(prof)))
    lex = lex if lex is not None else lexicon(own, project)
    short = lex.short()
    if short:
        parts.append(("WHAT IS DISTINCTIVE (material to draw on, not a list to tick)", short))
    speech = _speech(project, people, own_text, beat_text)
    if speech:
        parts.append(("HOW THE PEOPLE SPEAK", "\n".join(speech)))
    n = _EXAMPLES.get(tier, 4)
    examples = choose_examples(project, chapter, own, n=n + max(0, skip), pov=pov,
                               kind=_scene_kind(beat_text) if beat_text else "")[max(0, skip):]
    head = "\n\n".join(f"{t}:\n{b}" for t, b in parts)
    left = max(0, room - len(head) - 200)
    shown = []
    for ex in examples:
        if len("\n\n".join(shown + [ex])) > left:
            break
        shown.append(ex)
    if shown and pm.on("voice_order"):              # X.13b: measures, passages, then rules
        lead = sum(1 for t, _b in parts if t.startswith(("THE WRITER'S VOICE", "PERSON AND")))
        first = "\n\n".join(f"{t}:\n{b}" for t, b in parts[:lead])
        rest = "\n\n".join(f"{t}:\n{b}" for t, b in parts[lead:])
        passages_part = ("PASSAGES THE WRITER WROTE (for the voice only: never copy a line or "
                         "an event from them):\n" + "\n\n---\n\n".join(shown))
        head = "\n\n".join(x for x in (first, passages_part, rest) if x)
    elif shown:
        head += ("\n\nPASSAGES THE WRITER WROTE (for the voice only: never copy a line or "
                 "an event from them):\n" + "\n\n---\n\n".join(shown))
    terms = privacy.terms(project) if project is not None else []
    return privacy.redact(head[:room], terms) if terms else head[:room]
