"""Checks for a freshly drafted beat (piece A.18, 4 Dec; no model).

:func:`check` reads a beat's prose against what the app knows and returns
:class:`Finding` s, each with a weight (``fix``: a revision is asked for;
``note``: kept for the report), the quote, and the instruction a revision
is given. The design's table (176, *Checks for a fresh draft*):

* a name the project and the talk do not hold; tense or person unlike the
  chapters before; a banned phrase or do-not-write item; the beat's
  people, place or outcome missing; a sentence that differs from an
  established fact (a page's colour or number; someone dead seen again);
* someone knowing what they have not been told (a note);
* the voice: "not yours" (fix), "close" (note);
* machine-prose habits above the writer's rate (fix above twice, else note);
* length outside the beat's words by more than a third; a sentence that
  repeats the beat before;
* one of the writer's own lines missing or altered (fix); leaning on a
  favourite word more than the writer does (note); flat sentences above
  the writer's own rate (note, marked for sharpening);
* stopped mid-sentence, leftover tags or prompt words, degeneration;
* a speaker's line unlike their voice (note); a private term (fix).

And, with the chapter so far (:class:`SoFar`, built by A.23's running
record), five checks, all ``fix``: the beat starts from the state the last
one left; ends in the state the outline gives it; does not run ahead
(the payoff, or what a later beat resolves); pays a setup due in it; and
contradicts nothing said earlier in the chapter.

``rewrite_quality.check_rewrite`` keeps working as it does; the parts both
use (names, restatements, stock phrases) are called from both.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

FIX, NOTE = "fix", "note"


@dataclass
class Finding:
    kind: str
    weight: str
    quote: str = ""
    instruction: str = ""
    source: str = "app"                  # "app" measured; "model" never here

    @property
    def words(self) -> str:
        return self.instruction + (f" (“{self.quote[:120]}”)" if self.quote else "")


@dataclass
class Beat:
    """What the outline says of the beat being checked."""
    title: str = ""
    description: str = ""
    words: int = 0                        # the planned length, 0 if none
    people: List[str] = field(default_factory=list)
    place: str = ""
    outcome: str = ""                     # the state the beat must leave
    lines: List[str] = field(default_factory=list)    # the writer's own lines, word for word
    is_payoff: bool = False


@dataclass
class SoFar:
    """The chapter so far, as the running record (A.23) keeps it."""
    text: str = ""                        # the accepted prose before this beat
    present: List[str] = field(default_factory=list)  # who is in the scene at the end
    gone: List[str] = field(default_factory=list)     # who left and has not come back
    place: str = ""
    time: str = ""
    payoff: str = ""                      # the payoff's moment, if not this beat's
    later: List[str] = field(default_factory=list)    # what later beats resolve
    due: List[str] = field(default_factory=list)      # setups that fall due in this beat


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _count(text: str) -> int:
    return len(re.findall(r"[A-Za-z0-9’']+", text or ""))


def _sentences(text: str) -> List[str]:
    from src.ai.ai_tells import sentences
    return sentences(text)


def _names_in(text: str, names: Iterable[str]) -> List[str]:
    out = []
    for n in names:
        parts = [p for p in re.findall(r"[A-Za-z][A-Za-z’'-]+", n)
                 if p.lower() not in {"mr", "mrs", "miss", "dr", "the", "captain", "old"}]
        if any(re.search(r"\b" + re.escape(p) + r"\b", text) for p in parts if len(p) > 2):
            out.append(n)
    return out


def _alike(a: str, b: str) -> float:
    from src.ai.rewrite_quality import similarity
    return similarity(a, b)


def _weight_for(wanted: str) -> str:
    """A long, abstract outcome ("David gains a little trust …") is not said
    in the prose's own words, so matching words cannot judge it: a note,
    not a fix (A.25, the server's outline). A short, concrete one is a fix."""
    from src.ai.rewrite_quality import content_words
    return FIX if len(content_words(wanted)) <= 10 else NOTE


def _covered(text: str, wanted: str, threshold: float = 0.34) -> bool:
    """Whether some sentence (or two together) of ``text`` says ``wanted``."""
    from src.ai.rewrite_quality import content_words
    want = content_words(wanted)
    if len(want) < 2:
        return True
    sents = _sentences(text)
    pairs = sents + [f"{a} {b}" for a, b in zip(sents, sents[1:])]
    best = max((len(want & content_words(s)) / len(want) for s in pairs), default=0.0)
    return best >= threshold


# ── Flatness ───────────────────────────────────────────────────────────

@dataclass
class Flat:
    sentence: str
    score: float                         # 1 = could sit in any story
    why: str


_FREQ: Dict[str, Any] = {}


def _rare(word: str) -> bool:
    if "f" not in _FREQ:
        try:
            from spellchecker import SpellChecker
            f = SpellChecker().word_frequency
            _FREQ["f"], _FREQ["n"] = f, float(f.total_words)
        except Exception:
            _FREQ["f"], _FREQ["n"] = None, 0.0
    f = _FREQ["f"]
    if f is None:
        return len(word) >= 9
    return (f[word.lower()] / _FREQ["n"]) < 2e-5


def _story_terms(brief: Any) -> List[str]:
    recs = list(getattr(brief, "people", None) or []) + list(getattr(brief, "places", None) or [])
    out = [getattr(r, "name", r) for r in recs]
    out += list(getattr(brief, "named_people", None) or []) + list(
        getattr(brief, "named_places", None) or [])
    project = getattr(brief, "project", None)
    try:
        from src.ai.rewrite_quality import known_names_for
        out += known_names_for(project)
    except Exception:
        pass
    return [_s(x) for x in out if _s(x)]


def _flatness(sentence: str, terms: Sequence[str]) -> Tuple[float, str]:
    narration = re.sub(r"“[^”]*”|\"[^\"]*\"", " ", sentence)
    words = re.findall(r"[A-Za-z][A-Za-z’'-]*", narration)
    if len(words) < 8:
        return 0.0, ""          # short plain sentences, and speech, are breath, not flat
    if _names_in(sentence, terms):
        return 0.0, ""
    if re.search(r"\d", sentence):
        return 0.0, ""
    from src.ai import ai_tells
    stock = any(c for k, (c, _e) in ai_tells.counts(sentence).items()
                if k in ("stock", "named_feeling", "eyes_breath", "not_but"))
    concrete = [w for w in words[1:] if w[0].isupper()] + [w for w in words if _rare(w)]
    if concrete and not stock:
        return 0.0, ""
    score = 0.6 + (0.4 if stock else 0.0)
    return score, ("a stock turn, and nothing of this story in it" if stock
                   else "nothing in it that belongs to this story")


def flat_share(text: str, terms: Sequence[str]) -> float:
    sents = _sentences(text)
    if not sents:
        return 0.0
    return sum(1 for s in sents if _flatness(s, terms)[0] > 0) / len(sents)


def flat(text: str, brief: Any = None, *, own_text: str = "", top: int = 3) -> List[Flat]:
    """The flattest sentences, two or three at most, and only when the beat
    has more of them than the writer's own text does."""
    terms = _story_terms(brief) if brief is not None else []
    sents = _sentences(text)
    scored = [(s, *_flatness(s, terms)) for s in sents]
    flat_ones = [(s, sc, why) for s, sc, why in scored if sc > 0]
    if not sents or not flat_ones:
        return []
    mine = flat_share(own_text, terms) if own_text else 0.25
    if len(flat_ones) / len(sents) <= mine + 0.05:
        return []
    flat_ones.sort(key=lambda x: -x[1])
    return [Flat(s, sc, why) for s, sc, why in flat_ones[:top]]


# ── Favourite words leaned on ──────────────────────────────────────────

def leaning(text: str, lex: Any, own_text: str) -> List[Tuple[str, int, float, float]]:
    """(word, times here, per 1,000 here, per 1,000 in the writer's text)
    for a favourite used clearly more than the writer uses it."""
    n = max(_count(text), 1)
    m = max(_count(own_text), 1)
    low = (text or "").lower().replace("’", "'")
    own_low = (own_text or "").lower().replace("’", "'")
    out = []
    for w, _c, _r in (getattr(lex, "words", None) or []):
        k = len(re.findall(r"(?<![\w'])" + re.escape(w) + r"(?![\w'])", low))
        if k < 2:
            continue
        mine = len(re.findall(r"(?<![\w'])" + re.escape(w) + r"(?![\w'])", own_low)) * 1000.0 / m
        here = k * 1000.0 / n
        if here > max(2.5 * mine, mine + 3.0):
            out.append((w, k, here, mine))
    return out


# ── The chapter so far ─────────────────────────────────────────────────

def _said_of(text: str, names: Sequence[str]) -> Dict[Tuple[str, str], set]:
    from src.ai import facts_check as fc
    found = [(f, v, s) for f, v, s, _e in fc.colours(text)] + \
        [(f, v, s) for f, v, s, _e in fc.numbers(text)]
    if not found:
        return {}
    rows = fc.attributed(text, list(names))
    out: Dict[Tuple[str, str], set] = {}
    for feat, value, s in found:
        row = next((r for r in rows if r["start"] <= s < r["end"]), None)
        if row is None:
            continue
        before = [n for n, at in row["named"] if at <= s]
        owner = before[-1] if before else (row["about"][0] if row["about"] else "")
        if owner:
            out.setdefault((owner, feat), set()).add(value)
    return out


def _so_far(text: str, beat: Beat, so_far: SoFar, names: Sequence[str]) -> List[Finding]:
    out: List[Finding] = []
    opening = " ".join(_sentences(text)[:3])
    back = [n for n in _names_in(opening, so_far.gone) if n not in (beat.people or [])]
    for n in back:
        out.append(Finding("start_state", FIX, opening[:160],
                           f"{n} left earlier in the chapter and has not come back: bring them "
                           "back on the page first, or leave them out of this beat."))
    if so_far.place and beat.place and _s(so_far.place).lower() != _s(beat.place).lower():
        if not re.search(r"\b(?:went|came|walked|rode|sailed|reached|arrived|returned|"
                         r"carried|led|brought|crossed|climbed|entered|left)\b", opening, re.I):
            out.append(Finding("start_state", FIX, opening[:160],
                               f"The last beat ended at {so_far.place}; this one is at "
                               f"{beat.place}. Say how they got there at the start."))
    if beat.outcome:
        tail_n = max(1, len(_sentences(text)) // 3)
        tail = " ".join(_sentences(text)[-tail_n:])
        if not _covered(tail, beat.outcome) and not _covered(text, beat.outcome, 0.5):
            out.append(Finding("end_state", _weight_for(beat.outcome), "",
                               f"End where the outline ends this beat: {beat.outcome}"))
    if so_far.payoff and not beat.is_payoff and _covered(text, so_far.payoff, 0.6):
        out.append(Finding("runs_ahead", FIX, "",
                           "This beat delivers the payoff, which belongs to a later beat. "
                           "Stop before it."))
    for later in so_far.later:
        if later and _covered(text, later, 0.6):
            out.append(Finding("runs_ahead", FIX, "",
                               f"This resolves what a later beat resolves (“{later[:80]}”). "
                               "Leave it open."))
            break
    for setup in so_far.due:
        if setup and not _covered(text, setup):
            out.append(Finding("setup_due", _weight_for(setup), "",
                               f"Pay what was set up earlier in the chapter: {setup}"))
    earlier = _said_of(so_far.text, names)
    if earlier:
        now = _said_of(text, names)
        from src.ai import facts_check as fc
        for key, vals in now.items():
            before = earlier.get(key)
            if before and not any(fc._alike(v, b) for v in vals for b in before):
                out.append(Finding("contradicts_chapter", FIX, "",
                                   f"{key[0]}'s {key[1]}: “{sorted(vals, key=str)[0]}” here, "
                                   f"but “{sorted(before, key=str)[0]}” earlier in the chapter."))
    return out


# ── The whole check ────────────────────────────────────────────────────

def check(text: str, *, brief: Any = None, beat: Optional[Beat] = None,
          so_far: Optional[SoFar] = None, own: Any = None, lex: Any = None,
          before: str = "", known_names: Sequence[str] = (), talk: str = "",
          banned: Sequence[str] = ()) -> List[Finding]:
    """Every check on a beat's prose. ``before``: the beat before (for
    repeats); ``talk``: the session's words (names said there are known);
    ``own``: the writer's own words (``drafted_text.Own``), for the voice,
    the habits, the lexicon and flatness."""
    from src.ai import ai_tells, privacy
    from src.ai.output_sanitizer import is_degenerate_output, strip_meta_tokens
    from src.ai.rewrite_quality import (_name_problems, person_and_tense, restated_sentences,
                                        stock_phrases_in)
    beat = beat or Beat()
    project = getattr(brief, "project", None)
    own_text = getattr(own, "text", "") if own is not None else ""
    names = list(known_names) or _story_terms(brief)
    out: List[Finding] = []

    # Broken output first: a reply that is not prose is mended before anything else.
    cleaned = strip_meta_tokens(text or "")
    if cleaned.strip() != (text or "").strip() or re.search(r"</?\w+>|\[\[beat \d+\]\]", text or ""):
        out.append(Finding("leftovers", FIX, "", "Prose only: no tags, notes or prompt words."))
    if text and is_degenerate_output(text):
        out.append(Finding("degenerate", FIX, "", "The prose broke down; write the beat again."))
    t = (text or "").rstrip()
    if t and t[-1] not in ".!?…\"”’)*—-":
        out.append(Finding("stopped", FIX, t[-80:], "Finish the last sentence."))

    for p in _name_problems(text, (talk or "") + "\n" + before + "\n" + own_text[:20000], names):
        out.append(Finding("unknown_name", FIX, "",
                           f"The draft {p}. Use only the people and places the project has, "
                           "or ask first."))
    if brief is not None and getattr(brief, "person", "") and getattr(brief, "tense", ""):
        person, tense = person_and_tense(text)
        if person and person != brief.person:
            out.append(Finding("person", FIX, "",
                               f"Write in the {brief.person} person, as the chapters before."))
        if tense and tense != brief.tense:
            out.append(Finding("tense", FIX, "",
                               f"Write in the {brief.tense} tense, as the chapters before."))
    pp = getattr(project, "prose_profile", None)
    if pp is not None:
        from src.data import prose_extras as px
        for rule, n in px.broken(pp, text):
            out.append(Finding("banned", FIX, rule, f"Take out “{rule}” (your do-not-write list)."))
    for ph in stock_phrases_in(text, banned):
        out.append(Finding("banned", FIX, ph, f"Take out “{ph}” (a phrase you avoid)."))

    for person in beat.people:
        if not _names_in(text, [person]):
            out.append(Finding("beat_people", FIX, "", f"{person} is in this beat; bring them in."))
    if beat.place and not _names_in(text, [beat.place]) and not _covered(text, beat.place, 0.5):
        out.append(Finding("beat_place", FIX, "", f"The beat happens at {beat.place}; say so."))
    goal = beat.outcome or beat.description
    if goal and not _covered(text, goal, 0.25):
        out.append(Finding("beat_outcome", _weight_for(goal), "",
                           f"The beat must do what the outline says: {goal[:200]}"))

    if project is not None:
        from src.ai import facts_check as fc
        chars = list(getattr(project, "characters", None) or [])
        for d in fc.page_differs(text, chars):
            out.append(Finding("fact", FIX, d.get("quote", ""),
                               fc.differs_line(d) + " Keep to the page."))
        for n in _dead_seen(brief, text):
            out.append(Finding("fact", FIX, "", f"{n} died earlier in the book; they cannot "
                                                "be here alive."))

    if own_text:
        from src.ai import draft_voice as dv
        m = dv.measure(text, own_text)
        if m.verdict == dv.NOT_YOURS:
            out.append(Finding("voice", FIX, "", "Bring it to the writer's voice: "
                               + " ".join(d.words for d in m.differences)))
        elif m.verdict == dv.CLOSE:
            out.append(Finding("voice", NOTE, "", m.words))
    for tell in ai_tells.find(text, own_text or None):
        heavy = tell.writer_rate is None or tell.rate > 2 * max(tell.writer_rate, 0.25)
        out.append(Finding("habit", FIX if heavy else NOTE,
                           (tell.examples or [""])[0], tell.words + " Use fewer."))

    if beat.words:
        n = _count(text)
        if n < beat.words * 2 / 3 or n > beat.words * 4 / 3:
            out.append(Finding("length", FIX, "", f"The beat is planned at about {beat.words} "
                               f"words; this is {n}. "
                               + ("Give it room." if n < beat.words else "Tighten it.")))
    if before:
        for sent, _old in restated_sentences(text, before)[:3]:
            out.append(Finding("repeats", FIX, sent, "This says again what the beat before "
                                                    "said; move on."))

    for line in beat.lines:
        norm = lambda x: " ".join(x.replace("’", "'").replace("“", '"').replace("”", '"').split())
        if line.strip() and norm(line) not in norm(text):
            out.append(Finding("own_line", FIX, line,
                               "Put the writer's line in word for word, unchanged."))
    if lex is not None and own_text:
        for w, k, here, mine in leaning(text, lex, own_text):
            out.append(Finding("leans", NOTE, w, f"“{w}” {k} times here ({here:.1f} per 1,000; "
                                                 f"you use it {mine:.1f}). Use it once at most."))
    for f in flat(text, brief, own_text=own_text):
        out.append(Finding("flat", NOTE, f.sentence, "Flat: " + f.why
                           + ". Sharpen it with a detail from the beat's people or place."))

    if project is not None:
        out += _speech(project, text)
        out += _knows(project, brief, text)
        private = getattr(brief, "private", None) or privacy.terms(project)
        if private and privacy.carries(text, private):
            out.append(Finding("private", FIX, "", "Take out the private detail."))

    if so_far is not None:
        out += _so_far(text, beat, so_far, names)
    return out


def _dead_seen(brief: Any, text: str) -> List[str]:
    if brief is None:
        return []
    try:
        from src.ai import draft_blocks
        dead = draft_blocks._dead(brief)
    except Exception:
        return []
    out = []
    for b in dead:
        name = b.key.split(":", 1)[-1]
        people = [getattr(r, "name", r) for r in getattr(brief, "people", []) or []]
        people += list(getattr(brief, "named_people", []) or [])
        rec = next((p for p in people if _s(p).lower() == name), name)
        if _names_in(text, [rec]):
            out.append(rec)
    return out


def _speech(project: Any, text: str) -> List[Finding]:
    try:
        from src.ai import dialogue_craft as dc
        names = [c.name for c in getattr(project, "characters", []) or [] if c.name]
        said = dc.lines_by_speaker(text, tuple(names))
        if not said:
            return []
        profiles = dc.speech_profiles(project, only=list(said))
    except Exception as e:
        print(f"[draft checks] speech: {e}")
        return []
    out = []
    for who, lines in said.items():
        for line in lines:
            note = dc.line_fit(line, who, profiles)
            if note:
                out.append(Finding("speech", NOTE, line, note))
                break
    return out


def _knows(project: Any, brief: Any, text: str) -> List[Finding]:
    """Someone speaks of what they were not there for (who_knows' scan, a
    note while its measure has not earned more)."""
    try:
        from src.ai import who_knows
        chapter = getattr(brief, "chapter", None)
        facts = who_knows.facts_up_to(project, chapter, text)
        if not facts:
            return []
        from src.ai import character_prompts as cp, character_tests as ct
        here = [c.name for c in cp.named_in(text, ct.characters(project))]
        found = who_knows.speaks(project, chapter, text, facts, here)
    except Exception:
        return []
    return [Finding("knows", NOTE, _s(s.get("quote", "")),
                    f"{s.get('name', 'Someone')} speaks of something they were not there for.")
            for s in found[:3]]


def fixes(found: Iterable[Finding]) -> List[Finding]:
    return [f for f in found if f.weight == FIX]
