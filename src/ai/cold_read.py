"""Cold read (piece C.6; tests_tab.md T1 to T11; prompt 10).

What a beta reader gives: what they understood from the page alone, and
where they got lost. It reads the page, not a person, so it is offered for
every kind, a true story and an article included.

* **The scan (no model):** three things a first reader trips on, each with
  its words (Go to), named as a scan:

  - ``name``: a person named for the first time **in the manuscript** (the
    chapters before, and this one up to the passage) with nothing near the
    name to say who they are: no role word, relation or description in the
    same or the next sentence, and no ", who …" or ", the …" after it;
  - ``pronoun``: a "he", "she" or "they" in the narration before any name
    in the passage, or a "he" or "she" with two people of that pronoun named
    in the sentence before (or earlier in its own). The pronoun check's
    word families are used (``style_reports.PRONOUN_FAMILIES``), not a
    second list;
  - ``opening``: an opening paragraph (the passage begins a scene or the
    chapter) with no place or time word, from the short lists here and the
    chapter plan's own locations.

  Each part is shown only when its figure on
  ``benchmark/characters/cold.json`` is two in five or better (T6;
  ``character_prompts.COLD_SCAN_SCORE``).
* **Copy for a reader (every tier, T8):** the passage as it is (cues and
  speaker labels kept, F.4) with the six questions under it, for the
  clipboard. Nothing is sent and nothing stored.
* **With a model:** prompt 10 on nothing but the passage (no card, fact,
  note, source or title: F.7). The card sets each answer beside the
  writer's own material: WHO beside their notes, WHERE and WHEN beside the
  plan (and the timeline, on the card), NEXT beside the planned events that
  come after the passage (``plan_match``: "a first reader sees this
  coming"), UNCLEAR with Go to. NEXT and UNCLEAR are a model's notes.

Every result has ``character_tests.result``'s shape, kind ``"cold"``; its
``items`` are the quoted findings (``field``: "name", "pronoun", "opening"
for the scan; "unclear", "where", "when" for a model), offsets in the
chapter. A model's reading is kept as C.1's; a scan never (T9). Nothing
changes the text. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

COLD = "cold"

QUESTIONS = (
    "Who is in it, and who do you take each of them to be?",
    "Where does it happen?",
    "When does it happen?",
    "What happened?",
    "What do you expect to happen next?",
    "Was anything unclear? Where did you get lost?",
)
COPY_HEAD = "Reading this for the first time, with nothing else to go on:"

# ── The words the scan looks for ───────────────────────────────────────

HE_ROLES = frozenset("""father brother son husband uncle nephew grandfather grandson boy man
king prince lord sir mr dad daddy papa grandpa boyfriend widower monk priest""".split())
SHE_ROLES = frozenset("""mother sister daughter wife aunt niece grandmother granddaughter girl
woman queen princess lady mrs ms miss mum mom mummy mama nan granny grandma girlfriend widow
nun""".split())
ROLE_WORDS = HE_ROLES | SHE_ROLES | frozenset("""cousin friend neighbour neighbor partner
lover colleague boss manager clerk doctor dr nurse surgeon captain sergeant officer detective
inspector constable sheriff deputy chief agent spy soldier guard sailor pilot fisherman farmer
landlord landlady owner keeper harbourmaster harbormaster ferryman barman bartender waiter
waitress cook chef teacher professor student pupil tutor headmaster headmistress vicar
reverend rector bishop minister mayor councillor judge lawyer solicitor barrister editor
reporter journalist writer poet painter driver servant maid butler housekeeper nanny
secretary assistant baker butcher grocer shopkeeper stranger visitor guest child baby kid
twin twins orphan widow cousin fiance fiancé fiancee fiancée stepfather stepmother stepson
stepdaughter apprentice master mistress general colonel major lieutenant admiral commander
emperor empress duke duchess earl count countess baron witch wizard healer smith
engineer scientist banker merchant trader thief killer murderer witness suspect victim
client patient customer tenant ranger guide host presenter caller""".split())
DESCRIBE = frozenset("""tall short old young elderly older younger thin skinny fat heavy stout
grey gray white-haired grey-haired red-haired dark-haired fair-haired blonde blond bald
bearded freckled pale tanned plump slight wiry hunched limping aged teenage teenaged middle-aged
hair eyes beard moustache mustache glasses spectacles scar freckles wrinkled""".split())
_AGE = re.compile(r"\b(?:\d{1,2}|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)"
                  r"(?:[- ]\w+)?[- ]years?[- ]old\b|\baged\s+\d+", re.I)
_APPOSITION = re.compile(r"^[,\s]*(?:\(|,\s*(?:a|an|the|who|whose|my|his|her|our|their|your)\b)",
                         re.I)

PLACE_WORDS = frozenset("""room kitchen bedroom bathroom hall hallway corridor stairs stairwell
attic cellar basement garage garden yard porch doorway door window roof house home flat
apartment cottage cabin hut farm barn field meadow hill mountain valley forest wood woods
river stream lake sea ocean shore beach coast harbour harbor pier jetty dock quay port bay
island boat ship deck cabin street road lane alley square park bridge town city village
station platform train bus car taxi plane airport office desk shop store market cafe café
pub bar restaurant hotel inn church chapel school classroom college hospital ward clinic
prison cell court courtroom library museum castle palace tower camp tent desert jungle
cave tunnel studio stage theatre theater hall gym pool track border country capital
building lobby lift elevator basement warehouse factory mill mine dining parlour parlor
lounge study bed table fire hearth graveyard cemetery churchyard""".split())
TIME_WORDS = frozenset("""morning afternoon evening night nights midnight noon midday dawn dusk
sunrise sunset twilight daybreak nightfall today tonight yesterday tomorrow week weekend
month year years decade century spring summer autumn fall winter christmas easter
hour hours minute minutes later earlier ago before after since o'clock breakfast lunch
dinner supper teatime monday tuesday wednesday thursday friday saturday sunday january
february march april may june july august september october november december""".split())
_YEAR = re.compile(r"\b(?:1[5-9]\d\d|20\d\d)s?\b|\b\d{1,2}(?::\d\d)?\s*(?:am|pm|a\.m\.|p\.m\.)",
                   re.I)
_PLACE_NAME = re.compile(r"\b(?:in|at|on|near|outside|inside|into|from|across|through|under|"
                         r"behind|beside|toward|towards|to)\s+(?:the\s+)?([A-Z][a-z]+)")

SPEECH = ("said|asked|replied|shouted|whispered|called|answered|muttered|murmured|cried|"
          "snapped|nodded|smiled|laughed|sighed|shrugged|frowned|added|told")
NOT_NAMES = frozenset("""The A An He She They It We You I His Her Their Its Our My Your This
That These Those There Then When What Who Why How Where And But Or So Yes No Oh Ah Well Now
Just Still Even Only God Lord Sir Madam Mister Mrs Mr Ms Miss Dr Mum Mom Dad Father Mother
Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June
July August September October November December Christmas Easter Nobody Somebody Someone
Everyone Anyone Nothing Something Everything""".split())
_TITLE_HE = re.compile(r"\b(?:Mr|Sir|Lord|King|Uncle|Father|Brother|Prince|Master)\.?\s+$")
_TITLE_SHE = re.compile(r"\b(?:Mrs|Ms|Miss|Lady|Queen|Aunt|Sister|Mother|Princess|Madam)\.?\s+$")

GENDER_TEXT = 60000            # how much of the manuscript before is read for "he" or "she"
FLAGS_MAX = 12                 # findings shown at most


def _families():
    from src.utils import style_reports as sr
    return sr.PRONOUN_FAMILIES, {w: f for f, ws in sr.PRONOUN_FAMILIES.items() for w in ws}


def _in_dialogue(text: str, pos: int) -> bool:
    from src.utils.style_reports import _in_dialogue as inside
    # Per paragraph: a quotation does not run on across a line break.
    start = text.rfind("\n", 0, pos) + 1
    return inside(text[start:], pos - start)


def _sentences(text: str) -> List[Tuple[int, int, str]]:
    """Every sentence of ``text`` with its offsets, paragraph by paragraph."""
    from src.utils.style_checks import sentences_with_offsets
    out, offset = [], 0
    for line in (text or "").split("\n"):
        for a, b, s in sentences_with_offsets(line):
            out.append((offset + a, offset + b, s))
        offset += len(line) + 1
    return out


# ── The people in a passage ────────────────────────────────────────────

class Person:
    """Someone named in the passage: the writer's character, or a name the
    scan found beside a speech verb."""

    def __init__(self, name: str, variants: Sequence[str], carded: bool):
        self.name, self.carded = name, carded
        self.variants = sorted({v for v in variants if v}, key=len, reverse=True)
        self._rx = re.compile(r"\b(?:" + "|".join(re.escape(v) for v in self.variants) + r")\b")

    def spans(self, text: str) -> List[Tuple[int, int]]:
        return [(m.start(), m.end()) for m in self._rx.finditer(text or "")]

    def in_text(self, text: str) -> bool:
        return bool(self._rx.search(text or ""))


_KNOWN: Dict[str, Any] = {}
ORDINARY_AT = 2500             # a word this common in the spelling dictionary is not a name


def _dictionary_word(word: str) -> bool:
    """An ordinary English word, so a capital at a sentence's start is not a
    name ("Rain was falling"): common in the spelling dictionary the app
    already uses (which also lists rarer names, "Nadia", so only a common
    word counts)."""
    if "fn" not in _KNOWN:
        try:
            from spellchecker import SpellChecker
            freq = SpellChecker().word_frequency
            _KNOWN["fn"] = lambda w: freq[w.lower()] >= ORDINARY_AT
        except Exception:
            _KNOWN["fn"] = lambda w: False
    try:
        return bool(_KNOWN["fn"](word))
    except Exception:
        return False


_CAPS = re.compile(r"\b[A-Z][a-z]{2,}(?:[ \t]+[A-Z][a-z]{2,})*")
_LEAD_OUT = re.compile(r"\b(?:the|The|a|A|an|An|in|at|on|near|from|to|into|across|through|"
                       r"under|behind|beside|outside|inside|towards|toward|of|Of|In|At|On|"
                       r"From|To)\s+$")


def people(text: str, names: Sequence[str]) -> List[Person]:
    """The writer's characters named in ``text`` and the other names the
    scan finds there, in order of first use. Another name is a run of
    capitalised words that is not a place ("in Leith", "the Crown"): in mid
    sentence, or at a sentence's start when it is not an ordinary word or
    a speech verb follows ("Will said")."""
    text = text or ""
    index = cp.name_index([n for n in names if n])
    by_name: Dict[str, List[str]] = {}
    for variant, name in index.items():
        by_name.setdefault(name, []).append(variant)
    out = [Person(n, v, True) for n, v in by_name.items()]
    out = [p for p in out if p.in_text(text)]
    known = {v for p in out for v in p.variants} | set(index)
    lower = set(re.findall(r"\b[a-z][a-z'’]+\b", text))
    for m in _CAPS.finditer(text):
        words = [w for w in m.group(0).split() if w not in NOT_NAMES]
        if not words or len(words) > 3 or any(w in known for w in words):
            continue
        whole = " ".join(words)
        if whole in known:
            continue
        lead = text[max(0, m.start() - 12):m.start()]
        if _LEAD_OUT.search(lead) and m.group(0).split()[0] == words[0]:
            continue                                   # "in Leith", "the Crown"
        line_start = text.rfind("\n", 0, m.start()) + 1
        before = text[line_start:m.start()].rstrip()
        starts = not before or before[-1:] in ".!?\"“”'’—:"
        after = text[m.end():m.end() + 14]
        speech = bool(re.match(rf"(?:’s|'s)?\s+(?:{SPEECH})\b", after)) or \
            bool(re.search(rf"\b(?:{SPEECH})\s+$", lead))
        if starts and not speech and len(words) == 1 and (
                _dictionary_word(words[0]) or words[0].lower() in lower):
            continue                                   # "Rain was falling", "Still, …"
        if not starts and len(words) == 1 and words[0].lower() in lower:
            continue                                   # used as an ordinary word here too
        variants = [whole] + ([words[0], words[-1]] if len(words) > 1 else [])
        known.update(variants)
        out.append(Person(whole, variants, False))
    out.sort(key=lambda p: p.spans(text)[0][0] if p.spans(text) else len(text))
    return out


def _gender_votes(person: Person, text: str, others: Sequence[Person]) -> str:
    """"he", "she" or "" for a person, from a title or a relation word next
    to their name, else from the pronouns in the sentences that name them
    alone."""
    fams, family_of = _families()
    for a, b in person.spans(text):
        lead = text[max(0, a - 30):a]
        if _TITLE_HE.search(lead):
            return "he"
        if _TITLE_SHE.search(lead):
            return "she"
        # "her brother Tom", "Tom, her brother": the word next to the name
        m = re.search(r"\b([a-z]+)\s+$", lead.lower())
        after = re.match(r",\s+(?:the|her|his|my|our|their|your|a|an)\s+([a-z]+)",
                         text[b:b + 30].lower())
        for w in [x.group(1) for x in (m, after) if x is not None]:
            if w in HE_ROLES:
                return "he"
            if w in SHE_ROLES:
                return "she"
    he = she = 0
    for a, b, s in _sentences(text):
        if not person.in_text(s) or any(o.in_text(s) for o in others if o is not person):
            continue
        for w in re.findall(r"[A-Za-z]+", s):
            f = family_of.get(w.lower())
            he += f == "he"
            she += f == "she"
    if he > she * 2 and he:
        return "he"
    if she > he * 2 and she:
        return "she"
    return ""


def genders(persons: Sequence[Person], text: str) -> Dict[str, str]:
    return {p.name: _gender_votes(p, text, persons) for p in persons}


# ── The scan ───────────────────────────────────────────────────────────

def _sentence_of(sentences: Sequence[Tuple[int, int, str]], at: int) -> int:
    for i, (a, b, _s) in enumerate(sentences):
        if a <= at < b or at < a:
            return i
    return len(sentences) - 1


def introduced(text: str, start: int, end: int,
               sentences: Optional[Sequence[Tuple[int, int, str]]] = None) -> bool:
    """Something near the name at ``start``:``end`` says who they are: a
    role, a relation or a description in the same or the next sentence, or
    an apposition (", the ferryman", ", who …", "(her cousin)") after it."""
    if _APPOSITION.match(text[end:end + 40]):
        return True
    sentences = sentences if sentences is not None else _sentences(text)
    if not sentences:
        return False
    i = _sentence_of(sentences, start)
    near = " ".join(s for _a, _b, s in sentences[i:i + 2])
    if _AGE.search(near):
        return True
    words = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'’-]*", near)}
    return bool(words & (ROLE_WORDS | DESCRIBE))


def _clip_quote(text: str, a: int, b: int, words: int = 12) -> Tuple[int, int]:
    """The first ``words`` words of text[a:b]."""
    seg = text[a:b]
    ms = list(re.finditer(r"\S+", seg))
    if len(ms) > words:
        b = a + ms[words - 1].end()
    return a, b


def _opening(passage: cp.Passage, project: Any = None) -> Optional[Tuple[int, str]]:
    """(offset, words) of the first paragraph a reader meets: a heading or a
    script's cue-only line is skipped."""
    for offset, para in passage.paragraphs:
        if re.match(r"^#{1,6}\s", para) or re.fullmatch(r"\[[^\]]*\]", para.strip()):
            continue                                   # a heading, or a cue alone on its line
        spoken = para
        if project is not None:
            try:
                from src.data import script_marks
                if script_marks.applies(project):
                    spoken = script_marks.spoken_text(project, para)
            except Exception:
                spoken = para
        if spoken.strip():
            return offset, para
    return None


def places_and_times(para: str, setting: Sequence[str] = (),
                     people_words: Set[str] = frozenset()) -> Tuple[List[str], List[str]]:
    """The place and time words in a paragraph (the lists here, the plan's
    locations, "in Leith"), for the opening's line."""
    low = para.lower()
    words = re.findall(r"[a-z][a-z'’]*", low)
    places = [w for w in words if w in PLACE_WORDS]
    places += [s for s in setting if s and s.lower() in low]
    places += [m.group(1) for m in _PLACE_NAME.finditer(para)
               if m.group(1) not in people_words and m.group(1) not in NOT_NAMES]
    times = [w for w in words if w in TIME_WORDS]
    times += [m.group(0) for m in _YEAR.finditer(para)]
    return places, times


def scan(passage: cp.Passage, names: Sequence[str] = (), before: str = "",
         setting: Sequence[str] = (), opens: bool = True, project: Any = None,
         parts: Optional[Sequence[str]] = None) -> List[Dict[str, Any]]:
    """The scan's findings, offsets in the passage: [{field, quote, start,
    end, para, why, who}]. ``before``: the manuscript before the passage
    (a name used there is not new); ``setting``: the plan's locations;
    ``opens``: the passage begins a scene or the chapter; ``parts``: which
    of ``cp.COLD_SCANS`` to run (all by default)."""
    text = passage.text
    parts = tuple(cp.COLD_SCANS if parts is None else parts)
    persons = people(text, names)
    sentences = _sentences(text)
    found: List[Dict[str, Any]] = []

    def add(field: str, a: int, b: int, why: str, who: str = "") -> None:
        if any(f["start"] == a and f["field"] == field for f in found):
            return
        found.append({"field": field, "quote": text[a:b], "start": a, "end": b,
                      "para": passage.paragraph_at(a), "why": why, "who": who})

    if "name" in parts:
        for p in persons:
            spans = p.spans(text)
            if not spans or p.in_text(before):
                continue
            a, b = spans[0]
            if not introduced(text, a, b, sentences):
                add("name", a, b, "named for the first time with nothing near the name to "
                                  "say who they are", p.name)
    if "pronoun" in parts:
        _fams, family_of = _families()
        named = sorted((a, p) for p in persons for a, _b in p.spans(text))
        sex = genders(persons, before[-GENDER_TEXT:] + "\n" + text) if persons else {}
        first_name_at = named[0][0] if named else len(text) + 1
        flagged_before = False
        for i, (sa, sb, s) in enumerate(sentences):
            for m in re.finditer(r"[A-Za-z]+", s):
                fam = family_of.get(m.group(0).lower())
                at = sa + m.start()
                if not fam or _in_dialogue(text, at):
                    continue
                if at < first_name_at:
                    if fam == "they" and m.group(0).lower() != "they":
                        continue                       # "one of them": often not people
                    if not flagged_before:
                        flagged_before = True
                        add("pronoun", at, at + len(m.group(0)),
                            f"“{m.group(0)}” before anyone is named here")
                    break
                if fam == "they":
                    break
                # Someone of that pronoun named earlier in its own sentence is
                # who it means, unless two are; else two in the sentence before.
                prev = sentences[i - 1] if i > 0 else None

                def same(lo: int, hi: int) -> List[str]:
                    out: List[str] = []
                    for a, p in named:
                        if lo <= a < hi and p.name not in out and sex.get(p.name) == fam:
                            out.append(p.name)
                    return out
                who = same(sa, at)
                if not who and prev is not None:
                    who = same(prev[0], prev[1])
                if len(who) >= 2:
                    add("pronoun", at, at + len(m.group(0)),
                        f"“{m.group(0)}” could be {' or '.join(who[:3])}")
                break                                 # the first pronoun of each sentence
    if "opening" in parts and opens:
        first = _opening(passage, project)
        if first is not None:
            offset, para = first
            people_words = {v for p in persons for v in p.variants for v in v.split()}
            places, times = places_and_times(para, setting, people_words)
            if not places and not times:
                a, b = _clip_quote(text, offset, offset + len(para))
                add("opening", a, b, "the opening paragraph says nothing of where or when")
    found.sort(key=lambda f: f["start"])
    return found[:FLAGS_MAX]


# ── The project's material ─────────────────────────────────────────────

def _scope(project: Any, chapter: Any):
    try:
        return project.find_chapter_with_scope(chapter.id)[0]
    except Exception:
        return None


def before_text(project: Any, chapter: Any, passage: cp.Passage, text: str = "") -> str:
    """The open manuscript before the passage: the chapters before this one
    and this one up to the passage (``text``: as the editor has it now)."""
    cid = getattr(chapter, "id", "") or ""
    out: List[str] = []
    if project is not None and cid:
        scope = _scope(project, chapter)
        for s, _book, chapters in ct._texts(project):
            if s != scope:
                continue
            for ch, t in chapters:
                if getattr(ch, "id", "") == cid:
                    break
                out.append(t)
    own = text or (getattr(chapter, "content", "") or "")
    a = passage.start
    if 0 <= a <= len(own) and own[a:a + len(passage.text)] == passage.text:
        out.append(own[:a])
    else:
        at = own.find(passage.text)
        out.append(own[:at] if at >= 0 else "")
    return "\n".join(out)


def opens(project: Any, chapter: Any, passage: cp.Passage, text: str = "") -> bool:
    """The passage begins a scene or the chapter (so its first paragraph is
    an opening): the scene at the cursor, or a highlight that starts where
    a scene does."""
    if passage.scene:
        return True
    if not text:
        return passage.start == 0
    if not text[:passage.start].strip():
        return True
    try:
        from src.ai import emotion_report
        for a, _b in emotion_report.scenes_of(project, chapter, text):
            if not text[a:passage.start].strip():
                return True
    except Exception:
        pass
    return False


def plan_of(chapter: Any) -> Dict[str, str]:
    """The chapter plan's setting and time (the writer's own material)."""
    plan = getattr(chapter, "planning", None)
    if plan is None:
        return {"where": "", "when": ""}
    locs = [str(l).strip() for l in (getattr(plan, "locations", None) or []) if str(l).strip()]
    return {"where": ", ".join(locs),
            "when": (getattr(plan, "timeline_position", "") or "").strip()}


def _setting(chapter: Any) -> List[str]:
    plan = getattr(chapter, "planning", None)
    return [str(l).strip() for l in (getattr(plan, "locations", None) or []) if str(l).strip()]


def word(project: Any, text: str) -> str:
    """``text`` in the kind's words ("manuscript", "chapter")."""
    try:
        from src.models import project_kind as pk
        return pk.say(project, text)
    except Exception:
        return text


def first_reader(project: Any) -> str:
    """"a first reader" ("a first listener" for a podcast, "a first viewer"
    for a video series: the kind's word for its audience)."""
    try:
        from src.models import project_kind as pk
        who = (pk.word(project, "audience") or "reader").strip().lower()
    except Exception:
        who = "reader"
    return f"a first {who or 'reader'}"


def reader_copy(text: str, questions=None, head: str = "") -> str:
    """Copy for a reader: the passage as it is (cues and speaker labels
    kept, F.4) and the six questions under it (C.17 passes its own three)."""
    body = (text or "").strip()
    qs = "\n".join(f"{n}. {q}" for n, q in enumerate(questions or QUESTIONS, 1))
    return f"{body}\n\n---\n{head or COPY_HEAD}\n{qs}\n"


def _shift(items: List[Dict[str, Any]], start: int) -> List[Dict[str, Any]]:
    out = []
    for i in items:
        i = dict(i)
        if i.get("start", -1) is not None and i.get("start", -1) >= 0:
            i["start"] += start
            i["end"] += start
        out.append(i)
    return out


# ── Without a model (T1) ───────────────────────────────────────────────

def shown_parts() -> List[str]:
    """The parts of the scan that earned their place (T6)."""
    return [p for p in cp.COLD_SCANS if cp.cold_scan_meets(p)]


def plain_cold(project: Any, passage: cp.Passage, chapter: Any = None, notice: str = "",
               text: str = "") -> Dict[str, Any]:
    """The scan (named as one), or with no part of it shown, the writer's
    plan and the six questions to ask a reader (T1.2, T1.3)."""
    parts = shown_parts()
    plan = plan_of(chapter)
    if not parts:
        return ct.result(COLD, ct.NOTES_BY, passage, chapter, notice=notice, plan=plan,
                         scan="off", empty=("The scan finds fewer than two in five of the "
                                            "planted confusions on the marked passages, so it "
                                            "is not shown. Copy for a reader to ask a person."))
    names = [c.name for c in ct.characters(project)]
    found = scan(passage, names, before_text(project, chapter, passage, text),
                 _setting(chapter), opens(project, chapter, passage, text), project, parts)
    for f in found:
        if f["field"] == "name":
            f["why"] = word(project, "named for the first time in the manuscript, with nothing "
                                     "near the name to say who they are")
    return ct.result(COLD, ct.SCAN, passage, chapter, items=_shift(found, passage.start),
                     notice=notice, plan=plan, parts=parts, figure=cp.cold_scan_figure())


# ── With a model ───────────────────────────────────────────────────────

def sent(passage: cp.Passage, compact: bool) -> Tuple[str, int, int]:
    """(numbered paragraphs sent, how many, how many left out)."""
    limit = cp.COLD_PARAS_COMPACT if compact else cp.COLD_PARAS_FULL
    paras = passage.paragraphs[:limit]
    numbered = "\n".join(f"[{n}] {p}" for n, (_o, p) in enumerate(paras, 1))
    return numbered, len(paras), len(passage.paragraphs) - len(paras)


def read(llm: Any, passage: cp.Passage, compact: bool,
         names: Sequence[str] = ()) -> Dict[str, Any]:
    """Prompt 10 on the passage alone (the app's and the scorer's). Raises
    ``cp.Unreadable``."""
    numbered, count, cut = sent(passage, compact)
    system, user = cp.cold_prompt(numbered, compact)
    got = cp.parse_cold(ct._ask(llm, COLD, system, user), passage, names, compact, count=count)
    got["cut"] = cut
    return got


def _scenes(project: Any, chapter: Any, text: str):
    from src.ai import reverse_outline as ro
    marks: List[int] = []
    cid = getattr(chapter, "id", "") or ""
    if cid and project is not None:
        try:
            from src.data import scene_marks
            marks = scene_marks.offsets(project, cid, text)
        except Exception:
            marks = []
    return ro.outline(text, (), marks)


def later_events(project: Any, chapter: Any, passage: cp.Passage, text: str) -> List[Any]:
    """The chapter's planned events that come after the passage: matched to
    a scene that starts after it, or not yet matched and planned after
    every event matched up to it (``plan_match``, with the writer's own
    corrections)."""
    from src.ai import plan_match as pm
    events = pm.planned_events(chapter)
    if not events or not text:
        return []
    names = [c.name for c in ct.characters(project)]
    scenes = _scenes(project, chapter, text)
    corrections = {}
    try:
        from src.data import plan_matches
        corrections = plan_matches.corrections(project, _scope(project, chapter),
                                               getattr(chapter, "id", ""))
    except Exception:
        corrections = {}
    comp = pm.compare(scenes, text, events, names, corrections)
    place = {e.id: i for i, e in enumerate(events)}
    at: Dict[str, int] = {}
    for scene, m in zip(scenes, comp.scenes):
        for eid in m.event_ids:
            at.setdefault(eid, scene.start)
    end = passage.end
    upto = [place[e] for e, a in at.items() if a < end]
    last = max(upto) if upto else -1
    out = []
    for e in events:
        if e.id in at:
            if at[e.id] >= end:
                out.append(e)
        elif place[e.id] > last:
            out.append(e)
    return out


def seen_coming(guess: str, events: Sequence[Any], names: Sequence[str] = ()) -> Optional[Any]:
    """The later planned event a reader's NEXT shares its distinctive words
    with (``plan_match.scores``), or None."""
    from src.ai import plan_match as pm
    if not (guess or "").strip() or not events:
        return None
    table = pm.scores([guess], list(events), names)
    best, share = None, 0.0
    for e, row in zip(events, table):
        s, distinctive = row[0]
        if s >= pm.THRESHOLD and distinctive and s > share:
            best, share = e, s
    return best


def model_cold(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
               text: str = "") -> Dict[str, Any]:
    """Prompt 10. Raises ``cp.Unreadable`` (and whatever the model raises)."""
    compact = ct.is_compact(llm)
    names = [c.name for c in ct.characters(project)]
    got = read(llm, passage, compact, names)
    items: List[Dict[str, Any]] = []
    for field in ("where", "when"):
        said = got.get(field)
        if said and said.get("quote"):
            items.append({"field": field, "quote": said["quote"], "start": said["start"],
                          "end": said["end"], "para": passage.paragraph_at(said["start"]),
                          "why": ""})
    for u in got["unclear"]:
        items.append({"field": "unclear", "quote": u["quote"], "start": u["start"],
                      "end": u["end"], "para": u["para"], "why": u["what"]})
    later = later_events(project, chapter, passage, text or getattr(chapter, "content", "") or "")
    coming = seen_coming(got["next"], later, names)
    nxt = {"text": got["next"], "coming": coming.label if coming is not None else "",
           "later": len(later)}
    return ct.result(COLD, ct.MODEL, passage, chapter, model=ct.model_name(llm),
                     items=_shift(items, passage.start), compact=compact,
                     dropped=got["dropped"], cut=got["cut"], who=got["who"],
                     where={k: v for k, v in (got["where"] or {}).items()
                            if k in ("answer", "unsure")},
                     when=({k: v for k, v in got["when"].items() if k in ("answer", "unsure")}
                           if got["when"] else None),
                     happened=got["happened"], next=nxt, read_on=got["read_on"])
