"""X.13b (12 Dec): one voice block for every prompt that asks for a
character's voice.

A model sounds like a character mostly because of what the prompt shows
it. The 11 December reading (the X.13b brief, V1 to V6) found the
interview shown lines from after the point asked about (V1), the same
lines for every question (V2), traits as a clipped list with nothing on
how they show in speech (V3), "not read yet" when there was no reading
(V4), nothing for a character with no lines yet (V5), and drafting shown
each speaker's first two lines (V6). :func:`build` gathers, for one
character and one request:

* *who they are*: the writer's notes (``character_prompts.card_text``,
  without the "speaks:" part), then **how it shows when they speak**: the
  writer's own "speaks:" line first, as written, then one plain line for
  each trait the card names that :data:`TRAITS` has (X (j), answered
  11 Dec);
* *how they sound*: the measured reading as instructions (left out when
  there is no reading: V4);
* *their own lines*: chosen for this request (V2): those nearest the
  question's subject by the search's word score first, then the most
  characteristic (furthest from the cast's average) spread across the
  story, **never from after the point asked about** (V1); with a plain
  line that they are examples of manner, not things to repeat;
* with no lines at all (V5): a plain line that the voice is built from
  the notes and kept the same as in the answers so far.

Each part has a switch in ``prompt_mends.CHANGES`` (``voice_upto``,
``voice_block``, ``voice_tests``, ``voice_speech``, ``voice_critique``);
with a switch off the prompt it serves is sent as before, byte for byte.
:meth:`Block.record` reports, with no text, what was shown (for T.6).
The secret is never read; private values are taken out
(``privacy.redact``). No Qt.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import prompt_standard

END = "end"

#: How a trait shows when a character speaks: one plain line each. Only
#: the traits named here get a line; any other is left to the notes.
TRAITS: Dict[str, str] = {
    "guarded": "answers a question with a question; gives the short answer first",
    "secretive": "lets slip nothing they have not chosen to; changes the subject",
    "evasive": "answers a question with a question; never a plain yes or no",
    "terse": "says it in as few words as will do; no greetings, no softening",
    "taciturn": "says little; leaves silences others fill",
    "watchful": "notices and names small details; asks little, tells less",
    "blunt": "says what they think straight out; no hedging, no apology",
    "impatient": "cuts others short; wants the point first",
    "proud": "never admits a fault aloud; speaks of their own standing",
    "arrogant": "corrects others; talks down; rarely asks",
    "courteous": "polite forms of address; thanks and apologises",
    "formal": "full words, no contractions, titles and polite forms",
    "romantic": "reaches for comparisons and grand words; feelings said aloud",
    "vain": "brings talk back to themselves and how they look",
    "cheerful": "light, quick, makes a joke of trouble",
    "optimistic": "turns to what may still go right",
    "impulsive": "blurts; starts the next thought before finishing this one",
    "nervous": "hesitates, qualifies, apologises; trails off",
    "anxious": "asks for reassurance; imagines what could go wrong",
    "shy": "short answers; does not offer more unless asked",
    "timid": "softens every request; agrees too quickly",
    "kind": "asks after others; gentle words, no edge",
    "gentle": "soft words; never raises the voice",
    "warm": "uses names; shares feeling easily",
    "cold": "few words of feeling; flat statements",
    "sarcastic": "says the opposite of what they mean, dryly",
    "witty": "quick turns of phrase; answers with a joke",
    "cynical": "expects the worst of people and says so",
    "bitter": "returns to old wrongs; sharp edges",
    "angry": "short, hard sentences; accuses",
    "hot-tempered": "flares quickly; short, hard sentences",
    "stubborn": "repeats their position; will not be moved",
    "curious": "asks questions back; wants to know why",
    "cautious": "weighs words; hedges; avoids promises",
    "humble": "plays down their part; credits others",
    "pompous": "long words and set phrases; speaks as if to a crowd",
    "talkative": "runs on; one thought leads to another",
    "quiet": "says little; short replies",
    "melancholy": "slow, sad turns; dwells on what is lost",
    "loyal": "defends their own; will not hear them run down",
    "playful": "teases; makes a game of the talk",
    "brave": "says the hard thing plainly",
    "calm": "even, unhurried; does not rise to provocation",
    "manipulative": "flatters, then asks; answers what serves them",
    "honest": "says what is true even when it costs them",
}

TRAITS_FULL, TRAITS_SHORT = 4, 1
LINES_SHORT = 4
NOTES_SHORT = 120                #: characters of the writer's notes in the short form
MANNER = "examples of manner only: never repeat or paraphrase them"
#: Lines near the question shown at most (the first box run, 12 Dec: with
#: half the lines on the question's subject, the model recited them).
NEAR_MAX = 2
NO_LINES = ("none of their lines are written yet: build the voice from the notes above, "
            "and keep it the same as in the answers so far")
NO_LINES_YOU = ("none of your lines are written yet: build your voice from the notes above, "
                "and keep it the same as in your answers so far")
_WORD = re.compile(r"[a-z][a-z-]*")


# ── Which lines may be read (V1) ───────────────────────────────────────

def _texts(project: Any):
    try:
        from src.ai.character_analysis import _texts as texts
        return texts(project)
    except Exception:
        return []


def readable_chapters(project: Any, scope: Optional[str], point: str) -> List[Tuple[int, str]]:
    """[(story order, chapter text)] that may be read for a character as
    they are at the end of ``point``: every manuscript at the end of the
    manuscript (as before); for a part, the earlier books of a series and
    this manuscript up to and including the part. With ``voice_upto`` off,
    every chapter, as before."""
    from src.ai import prompt_mends as pm
    every = [(scope_, chs) for scope_, _book, chs in _texts(project)]
    if not point or point == END or not pm.on("voice_upto"):
        out, k = [], 0
        for _s, chs in every:
            for _ch, text in chs:
                out.append((k, text))
                k += 1
        return out
    try:
        from src.data import book_order
        earlier = set(book_order.earlier(project, scope))
    except Exception:
        earlier = set()
    out, k = [], 0
    for scope_, chs in every:
        mine = (scope_ or None) == (scope or None)
        if not mine and scope_ not in earlier:
            continue
        for ch, text in chs:
            out.append((k, text))
            k += 1
            if mine and getattr(ch, "id", None) == point:
                break
    return out


def lines_upto(project: Any, names: Sequence[str], scope: Optional[str],
               point: str, chapters: Optional[List[Tuple[int, str]]] = None
               ) -> Dict[str, List[Tuple[int, str]]]:
    """Each name's spoken lines, with their chapter's story order, from the
    chapters :func:`readable_chapters` allows."""
    try:
        from src.ai.character_analysis import _scan
    except Exception:
        return {}
    cast = tuple(c.name for c in (getattr(project, "characters", None) or [])
                 if getattr(c, "name", ""))
    out: Dict[str, List[Tuple[int, str]]] = {n: [] for n in names}
    if chapters is None:
        chapters = readable_chapters(project, scope, point)
    for k, text in chapters:
        if not text.strip():
            continue
        said = _scan(text, {}, cast)["lines"]
        for n in names:
            out[n].extend((k, l) for l in said.get(n, []))
    return out


# ── Choosing the lines (V2) ────────────────────────────────────────────

def _bm25(lines: Sequence[str], about: str) -> List[float]:
    """Each line's word score for ``about`` (BM25 over the lines, the
    search's stemmed words)."""
    from src.ai.retrieval import rank
    q = {}
    for w in rank.words(about or ""):
        q[w] = q.get(w, 0) + 1
    if not q or not lines:
        return [0.0] * len(lines)
    docs = [rank.words(l) for l in lines]
    n = len(docs)
    avg = sum(len(d) for d in docs) / n or 1.0
    df: Dict[str, int] = {}
    for d in docs:
        for w in set(d):
            df[w] = df.get(w, 0) + 1
    k1, b = getattr(rank, "K1", 1.2), getattr(rank, "B", 0.75)
    out = []
    for d in docs:
        tf: Dict[str, int] = {}
        for w in d:
            tf[w] = tf.get(w, 0) + 1
        norm = k1 * (1 - b + b * len(d) / avg)
        s = 0.0
        for w, qc in q.items():
            f = tf.get(w, 0)
            if f:
                idf = math.log(1.0 + (n - df[w] + 0.5) / (df[w] + 0.5))
                s += qc * idf * f * (k1 + 1) / (f + norm)
        out.append(s)
    return out


def _characteristic(lines: Sequence[str], cast: Any, name: str) -> List[float]:
    """How far each line sits from the cast's average voice, towards the
    character's own (a line that sounds like anyone scores low)."""
    from src.ai import voice_fit as vf
    if cast is None or name not in getattr(cast, "vectors", {}):
        return [0.0] * len(lines)
    mean = cast.mean()
    mine = cast.vectors[name]
    out = []
    for l in lines:
        v = vf.vector(l)
        if v is None:
            out.append(0.0)
            continue
        away = cast.distance(v, mean)
        toward = cast.distance(v, mine)
        out.append(away - 0.5 * toward)
    return out


def _alike(a: str, b: str) -> bool:
    from src.ai.retrieval import rank
    x, y = set(rank.words(a)), set(rank.words(b))
    return bool(x and y) and len(x & y) / min(len(x), len(y)) >= 0.6


def choose(found: Sequence[Tuple[int, str]], n: int, about: str = "", cast: Any = None,
           name: str = "") -> Tuple[List[str], List[float]]:
    """``n`` lines for this request and how near each is to ``about`` (0 to
    1): those nearest the subject first (at most :data:`NEAR_MAX`), then the most
    characteristic, spread across the story, most characteristic first."""
    found = [(k, l) for k, l in found if (l or "").strip()]
    if n <= 0 or not found:
        return [], []
    texts = [l for _k, l in found]
    near = _bm25(texts, about)
    top = max(near) if near else 0.0
    picked: List[int] = []
    if top > 0:
        for i in sorted(range(len(texts)), key=lambda i: (-near[i], i)):
            if near[i] <= 0 or len(picked) >= min(NEAR_MAX, max(1, n // 2)):
                break
            if any(_alike(texts[i], texts[j]) for j in picked):
                continue
            picked.append(i)
    char = _characteristic(texts, cast, name)
    rest = [i for i in range(len(texts)) if i not in picked]
    pool = sorted(rest, key=lambda i: (-char[i], i))[:max(0, 2 * (n - len(picked)))]
    pool.sort()                                       # story order, to spread
    want = n - len(picked)
    if len(pool) > want:
        step = len(pool) / want
        pool = [pool[int(j * step)] for j in range(want)]
    pool.sort(key=lambda i: (-char[i], i))
    order = picked + pool
    return [texts[i] for i in order], [round(near[i] / top, 3) if top else 0.0 for i in order]


# ── The block ──────────────────────────────────────────────────────────

def trait_lines(character: Any, limit: int = TRAITS_FULL) -> List[str]:
    """"guarded: answers a question with a question; …" for each trait the
    card names (its traits list, then its personality's words) that
    :data:`TRAITS` has, at most ``limit``."""
    named: List[str] = []
    for t in getattr(character, "personality_traits", None) or []:
        key = str(t).strip().lower()
        if key in TRAITS and key not in named:
            named.append(key)
    for w in _WORD.findall((getattr(character, "personality", "") or "").lower()):
        if w in TRAITS and w not in named:
            named.append(w)
    return [f"{t}: {TRAITS[t]}" for t in named[:limit]]


def notes_without_speaks(character: Any, compact: bool = False) -> str:
    """``card_text`` with no "speaks:" part (the block says it first)."""
    from src.ai import character_prompts as cp

    class _Plain:
        def __getattr__(self, k):
            return "" if k == "speaking_style" else getattr(character, k)
    return cp.card_text(_Plain(), compact)


def _clip_notes(text: str, compact: bool) -> str:
    if not compact:
        return text
    from src.ai import character_prompts as cp
    return cp._clip(text, NOTES_SHORT)


def sound_lines(profile: Any, lines: Sequence[str], compact: bool = False) -> List[str]:
    """The measured reading as instructions ([] when there is no reading:
    fewer than five lines)."""
    from src.ai import voice_fit as vf
    if profile is None or len(lines) < 5:
        return []
    v = vf.vector(lines)
    if v is None:
        return []
    m = dict(zip(vf.MEASURES, v))
    out = [f"sentences of about {m['words_per_line']:.0f} words"
           + (", some much longer than others" if m["words_per_line_spread"] >= 6 else "")]
    c = m["contractions_per_100"]
    out.append("contractions freely" if c >= 4 else "hardly ever a contraction" if c < 1
               else "some contractions")
    if m["question_pct"] >= 30:
        out.append("often speaks in questions")
    if m["exclaim_pct"] >= 20:
        out.append("exclaims often")
    if m["formal_per_100"] >= 1:
        out.append("a formal register")
    if m["profanity_per_100"] >= 0.5:
        out.append("swears now and then")
    if m["rare_words_pct"] >= 18:
        out.append("reaches for unusual words")
    fav = list(getattr(profile, "favourite_words", None) or [])[:3 if compact else 6]
    if fav:
        out.append("favourite words: " + ", ".join(fav))
    never = list(getattr(profile, "never", None) or [])
    if never:
        out.append("never says: " + ", ".join(never[:4]))
    return out[:2] if compact else out


@dataclass
class Block:
    name: str
    notes: str = ""                       # the writer's notes, without "speaks:"
    speaks: str = ""                      # the writer's own "speaks:" line, as written
    shows: List[str] = field(default_factory=list)    # how traits show in speech
    sound: List[str] = field(default_factory=list)    # the reading as instructions
    lines: List[str] = field(default_factory=list)    # their own lines, chosen
    near: List[float] = field(default_factory=list)   # each line's nearness to the question
    measures: Dict[str, float] = field(default_factory=dict)   # the target's own eight
    compact: bool = False

    def behaviour(self) -> List[str]:
        """The "how it shows when they speak" lines: the writer's own first."""
        return ([self.speaks] if self.speaks else []) + list(self.shows)

    def sound_text(self) -> str:
        return ("; ".join(self.sound) + ".") if self.sound else ""

    def lines_text(self) -> str:
        from src.ai import character_prompts as cp
        return cp.lines_block(self.lines)

    def record(self) -> Dict[str, Any]:
        """What was shown, with no text (for T.6)."""
        return {"lines": len(self.lines),
                "near": round(sum(self.near) / len(self.near), 3) if self.near else 0.0,
                "near_any": sum(1 for x in self.near if x > 0),
                "traits": len(self.shows), "speaks": bool(self.speaks),
                "reading": bool(self.sound), "measures": dict(self.measures),
                "compact": self.compact}


def build(project: Any, character: Any, *, scope: Optional[str] = None, point: str = END,
          about: str = "", compact: bool = False, n: Optional[int] = None,
          exclude: str = "") -> Block:
    """The voice block for ``character`` as they are at the end of ``point``,
    for a request about ``about``; no line found inside ``exclude`` (the
    passage being worked on)."""
    from src.ai import character_prompts as cp
    from src.ai import voice_fit as vf
    name = character.name
    n = n if n is not None else (cp.LINES_COMPACT if compact else cp.LINES_FULL)
    speaks = " ".join((getattr(character, "speaking_style", "") or "").split())
    # the short form: the writer's own "speaks:" line, or one trait's line when there is none
    traits = TRAITS_FULL if not compact else (0 if speaks else TRAITS_SHORT)
    b = Block(name=name, compact=compact, speaks=speaks,
              notes=_clip_notes(notes_without_speaks(character, compact), compact),
              shows=trait_lines(character, traits))
    names = [c.name for c in (getattr(project, "characters", None) or [])
             if getattr(c, "name", "")]
    if name not in names:
        names.append(name)
    chapters = readable_chapters(project, scope, point)
    found = lines_upto(project, names, scope, point, chapters)
    if exclude:
        found = {k: [(o, l) for o, l in v if l not in exclude] for k, v in found.items()}
    mine = found.get(name, [])
    cast = vf.cast_of({k: [l for _o, l in v] for k, v in found.items()}, min_lines=5)
    b.lines, b.near = choose(mine, n, about, cast, name)
    own = [l for _o, l in mine]
    b.measures = vf.as_dict(vf.vector(own)) if own else {}
    profile = _profile(project, name, own, [t for _k, t in chapters])
    b.sound = sound_lines(profile, own, compact)
    return _private(project, b)


def _profile(project: Any, name: str, lines: Sequence[str], texts: Sequence[str]) -> Any:
    """The character's speech profile from the chapters that may be read
    (favourite words against the others', and the words their notes say
    they never use)."""
    if len(lines) < 5:
        return None
    try:
        from src.ai import dialogue_craft as dc
        return dc.speech_profiles(project, texts=list(texts), only=[name]).get(name)
    except Exception:
        return None


def _private(project: Any, b: Block) -> Block:
    try:
        from src.ai import privacy
        terms = privacy.terms(project) if project is not None else []
    except Exception:
        terms = []
    if not terms:
        return b
    r = lambda t: privacy.redact(t, terms)
    b.notes, b.speaks = r(b.notes), r(b.speaks)
    b.shows = [r(x) for x in b.shows]
    b.sound = [r(x) for x in b.sound]
    b.lines = [r(x) for x in b.lines]
    return b


# ── The prompts that carry a voice ─────────────────────────────────────

def interview_parts(b: Block, you: bool = True) -> Dict[str, str]:
    """The interview's material from the block: the notes, the behaviour
    lines, the lines (with the manner line) or the no-lines line, and the
    reading ("" when none)."""
    who = "YOU" if you else "THEY"
    return {"card": b.notes or "(no notes yet)",
            "shows": "\n".join(f"- {x}" for x in b.behaviour()),
            "lines_head": (f"HOW {who} SPEAK (" + ("your" if you else "their")
                           + f" own lines; {MANNER}):"),
            "lines": b.lines_text() if b.lines else "",
            "no_lines": "" if b.lines else (NO_LINES_YOU if you else NO_LINES),
            "sound": b.sound_text(), "who": who}


def speech_entry(b: Block, profile: Any) -> str:
    """One speaker in the passage critique's HOW THESE CHARACTERS TALK: as
    ``SpeechProfile.to_prompt``, with the behaviour lines and the lines
    chosen for the passage (from before it) in place of their last three."""
    from src.ai.dialogue_craft import _short
    parts = [f"{b.name}:"]
    stated = getattr(profile, "stated", "") if profile is not None else ""
    if stated:
        parts.append(f"  Profile says: {stated}")
    if b.shows:
        parts.append("  How it shows: " + "; ".join(b.shows))
    if profile is not None and getattr(profile, "measured", False):
        p = profile
        habits = [f"lines average ~{p.words_per_line:.0f} words",
                  ("uses contractions freely" if p.contractions_per_100 >= 4 else
                   "rarely uses contractions" if p.contractions_per_100 < 1 else
                   "some contractions"),
                  f"{p.question_pct:.0f}% questions"]
        if p.formal_per_100 >= 1:
            habits.append("formal register")
        if p.profanity_per_100 >= 0.5:
            habits.append("swears")
        if p.favourite_words:
            habits.append("favourite words: " + ", ".join(p.favourite_words[:6]))
        parts.append(f"  {prompt_standard.words(None, 'In the manuscript')} ({len(p.lines)} lines): " + "; ".join(habits))
    if b.lines:
        parts.append(f"  Sounds like ({MANNER}): "
                     + " / ".join(f"“{_short(l, 70)}”" for l in b.lines[:3]))
    return "\n".join(parts) if len(parts) > 1 else ""


def interview_system(name: str, point: str, parts: Dict[str, str], known: str) -> str:
    """Prompt 5's system part, in character, from the block's parts: the
    opening paragraph as ``character_prompts.interview_system`` has it."""
    from src.ai import character_prompts as cp
    head = cp.interview_system(name, point, "", [], "", "").split("\n\nWHO YOU ARE", 1)[0]
    return head + "\n\n" + _material(parts, known)


def interview_ooc_system(name: str, point: str, parts: Dict[str, str], known: str) -> str:
    """Prompt 5 out of character: the same material the answer was given,
    so the model can say which of it it used."""
    from src.ai import character_prompts as cp
    head = cp.interview_ooc_system(name, point, "", [], "", "").split("WHO THEY ARE", 1)[0]
    return head + _material(parts, known)


def _material(parts: Dict[str, str], known: str) -> str:
    who = parts["who"]
    your = "YOU ARE" if who == "YOU" else "THEY ARE"
    sound_head = "HOW YOU SOUND" if who == "YOU" else "HOW THEY SOUND"
    out = [f"WHO {your} (the writer's notes): {parts['card']}"]
    if parts["shows"]:
        out.append(f"HOW IT SHOWS WHEN {who} SPEAK:\n{parts['shows']}")
    if parts["lines"]:
        out.append(f"{parts['lines_head']}\n{parts['lines']}")
    else:
        out.append(f"HOW {who} SPEAK: {parts['no_lines']}")
    if parts["sound"]:
        out.append(f"{sound_head} (the app's reading): {parts['sound']}")
    out.append(f"WHAT {who} KNOW BY NOW:\n{known}")
    return "\n".join(out)


def test_prompt(character: Any, b: Block, known: str, situation: str,
                compact: bool = False) -> Tuple[str, str]:
    """(system, user) for the Tests tab's "three lines in their voice"
    (prompt 3) from the block: as ``character_prompts.test_prompt``, with the
    behaviour lines, the lines chosen for the situation (never from after
    the chapter) and the reading as instructions, left out when none."""
    from src.ai import character_prompts as cp
    role = cp.ROLES.get((getattr(character, "character_type", "") or "").lower(), "character")
    parts = ["WHO THEY ARE (the writer's notes):",
             f"- {b.name} ({role}): {b.notes or '(no notes)'}", ""]
    if b.behaviour():
        parts += ["HOW IT SHOWS WHEN THEY SPEAK:"] + [f"- {x}" for x in b.behaviour()] + [""]
    if b.lines:
        parts += [f"HOW THEY SPEAK (their own lines from the book, exactly as written; "
                  f"{MANNER}):", b.lines_text(), ""]
    else:
        parts += [f"HOW THEY SPEAK: {NO_LINES}.", ""]
    if not compact:
        if b.sound:
            parts += ["HOW THEY SOUND (the app's reading):", b.sound_text(), ""]
        parts += ["WHAT THEY KNOW BY NOW:", known, ""]
    parts += [f"THE SITUATION: {situation}", "",
              'Write exactly three lines, each on its own line starting "LINE: ".',
              "Spoken words only: no actions, no narration, no quotation marks, each",
              "under 30 words. Then one line:",
              "WHY: <under 25 words: which of their habits you used>"]
    from src.ai import tests_words                           # S.12: the standard
    return tests_words.sent("character_test", cp.test_system(b.name), "\n".join(parts), compact)


def point_of(project: Any, chapter: Any) -> Tuple[Optional[str], str]:
    """(scope, point) for "as they are at the end of ``chapter``" (the end
    of the manuscript when there is no chapter)."""
    if project is None or chapter is None:
        return None, END
    try:
        scope, _ch = project.find_chapter_with_scope(chapter.id)
    except Exception:
        scope = None
    return scope, getattr(chapter, "id", "") or END


def speech_part(project: Any, chapter: Any, profiles: Dict[str, Any], about: str,
                exclude: str = "") -> str:
    """The passage critique's HOW THESE CHARACTERS TALK: each speaker's
    entry (:func:`speech_entry`) with lines from up to this chapter, none
    from the passage itself, nearest the passage first."""
    by_name = {c.name: c for c in (getattr(project, "characters", None) or [])
               if getattr(c, "name", "")}
    scope, point = point_of(project, chapter)
    out = []
    for name, p in profiles.items():
        c = by_name.get(name)
        if c is None:
            entry = p.to_prompt() if p is not None else ""
        else:
            b = build(project, c, scope=scope, point=point, about=about, n=3, exclude=exclude)
            entry = speech_entry(b, p)
        if entry:
            out.append(entry)
    return "\n".join(out)


def speaker_lines(project: Any, people: Sequence[str], own_text: str, about: str = "",
                  n: int = 2) -> Dict[str, List[str]]:
    """Drafting's per-speaker lines (V6): each person's lines from the
    writer's own text, attributed against every name in the project (not
    only the scene's), their ``n`` most characteristic, those nearest the
    beat first."""
    from src.ai import voice_fit as vf
    from src.ai.dialogue_craft import lines_by_speaker
    names = tuple(c.name for c in (getattr(project, "characters", None) or [])
                  if getattr(c, "name", ""))
    names = names + tuple(p for p in people if p not in names)
    said = lines_by_speaker(own_text, names) if own_text and names else {}
    cast = vf.cast_of({k: v for k, v in said.items()}, min_lines=5)
    out = {}
    for name in people:
        found = [(0, q) for q in said.get(name, []) if 3 <= vf.word_count(q) <= 30]
        out[name] = choose(found, n, about, cast, name)[0]
    return out
