"""What a genre promises its reader, as cards (A.48, 6 Dec 2026).

One card per genre the app knows (``src/data/genres.py``), in
``src/data/genre_cards/<key>.json``. A card says what the reader came for
(``promise``), what readers of the genre usually expect (``conventions``,
each with the question the critique asks about it and at least one
well-known book that did otherwise), the faults its editors name most,
the shapes a story in it has taken, and a few lines on what a kind of
scene gives its reader. Every idea is attributed to a work in the card's
``sources``, or to common craft advice.

A convention is a question, never a rule (decision 32): nothing here
fails a check or refuses anything.

* :func:`load` one card; :func:`cards_for` the project's (up to two, in
  the order the writer typed them; none for a kind without genre
  figures); :func:`blend` two into one view, with their tensions.
* The writer's own cards: a file of the same name in
  ``~/.creativeos/genre_cards/`` replaces the app's card; a new key adds a
  genre (matched by its ``name`` and ``aliases``). A file that cannot be
  read is not an empty card (rule 15): the app's card is used and the
  file is listed by :func:`problems`. Nothing here writes a file.
* :data:`USES` and :func:`on`: which of the three uses (critique,
  outline, draft) read the cards; A.53 sets them from the figures.

No Qt, no model.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent / "genre_cards"
USES = ("critique", "outline", "draft")
#: A.53 turns a use off here when it does worse with the card than without.
# A.53 (6 Dec): off where a figure was worse with the card than without, on
# Gemma 4 or the server's model (brief 223's Outcome; checklist section 3).
OFF: Tuple[str, ...] = ("outline", "draft")
MOST = 2                                   # genres read at once
SHORT_WORDS = 90                           # a card's short form, at most


def on(use: str) -> bool:
    return use in USES and use not in OFF


def own_folder() -> Path:
    return Path.home() / ".creativeos" / "genre_cards"


# ── The card ──────────────────────────────────────────────────────────

@dataclass
class Departure:
    work: str
    author: str
    year: int
    instead: str


@dataclass
class Convention:
    id: str
    name: str
    usually: str
    question: str
    owed: bool = False
    part: str = ""                          # opening | middle | end | "" (anywhere)
    words: List[str] = field(default_factory=list)
    departures: List[Departure] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)


@dataclass
class Shape:
    name: str
    usual: bool
    beats: List[str]
    seen_in: str = ""


@dataclass
class Register:
    words: List[str]
    line: str


@dataclass
class Source:
    id: str
    author: str
    title: str
    year: int


@dataclass
class Card:
    key: str
    name: str
    promise: str
    conventions: List[Convention]
    faults: List[str]
    shapes: List[Shape]
    register: List[Register]
    short: str
    sources: List[Source]
    aliases: List[str] = field(default_factory=list)
    tensions: List[Tuple[str, str]] = field(default_factory=list)   # (other genre's key, line)
    own: bool = False                       # the writer's file, not the app's

    def source(self, sid: str) -> Optional[Source]:
        return next((s for s in self.sources if s.id == sid), None)

    def convention(self, cid: str) -> Optional[Convention]:
        return next((c for c in self.conventions if c.id == cid), None)

    def cite(self, sids: List[str]) -> str:
        """"Regis (2003); Radway (1984)", or "common craft advice"."""
        out = []
        for sid in sids:
            s = self.source(sid)
            out.append(f"{_surname(s.author)} ({s.year})" if s else "common craft advice")
        return "; ".join(dict.fromkeys(out)) or "common craft advice"


CRAFT = "craft"                             # a source id: common craft advice


def _surname(author: str) -> str:
    """"Regis" for "Pamela Regis"; an organisation's whole name."""
    first = author.split(",")[0].split(" and ")[0].strip()
    if " of " in first or len(first.split()) > 4:
        return first
    return first.split()[-1]


def _card(d: Dict[str, Any], own: bool = False) -> Card:
    return Card(
        key=str(d["key"]), name=str(d["name"]), promise=str(d["promise"]),
        conventions=[Convention(
            id=str(c["id"]), name=str(c["name"]), usually=str(c["usually"]),
            question=str(c["question"]), owed=bool(c.get("owed", False)),
            part=str(c.get("part", "")), words=[str(w) for w in c.get("words", [])],
            departures=[Departure(str(x["work"]), str(x["author"]), int(x["year"]),
                                  str(x["instead"])) for x in c.get("departures", [])],
            sources=[str(s) for s in c.get("sources", [])]) for c in d["conventions"]],
        faults=[str(f) for f in d.get("faults", [])],
        shapes=[Shape(str(s["name"]), bool(s.get("usual", False)),
                      [str(b) for b in s.get("beats", [])], str(s.get("seen_in", "")))
                for s in d.get("shapes", [])],
        register=[Register([str(w) for w in r.get("words", [])], str(r["line"]))
                  for r in d.get("register", [])],
        short=str(d.get("short", "")),
        sources=[Source(str(s["id"]), str(s["author"]), str(s["title"]), int(s["year"]))
                 for s in d.get("sources", [])],
        aliases=[str(a) for a in d.get("aliases", [])],
        tensions=[(str(t["with"]), str(t["line"])) for t in d.get("tensions", [])],
        own=own)


# ── Loading ───────────────────────────────────────────────────────────

_PROBLEMS: Dict[str, str] = {}


def problems() -> Dict[str, str]:
    """The writer's card files that could not be read: {file name: why}."""
    return dict(_PROBLEMS)


def _read(path: Path, own: bool) -> Optional[Card]:
    try:
        card = _card(json.loads(path.read_text(encoding="utf-8")), own=own)
    except Exception as e:                                  # noqa: BLE001
        if own:
            _PROBLEMS[path.name] = f"{type(e).__name__}: {e}"
            return None
        raise
    if own:
        _PROBLEMS.pop(path.name, None)
    return card


def app_keys() -> List[str]:
    return sorted(p.stem for p in HERE.glob("*.json"))


def load(key: str, folder: Optional[Path] = None) -> Optional[Card]:
    """The card for ``key``: the writer's file when it reads, else the app's."""
    mine = (folder if folder is not None else own_folder()) / f"{key}.json"
    if mine.is_file():
        card = _read(mine, own=True)
        if card is not None:
            return card
    path = HERE / f"{key}.json"
    return _read(path, own=False) if path.is_file() else None


def all_cards(folder: Optional[Path] = None) -> List[Card]:
    """The app's cards (each replaced by the writer's when theirs reads)
    and the writer's new genres."""
    folder = folder if folder is not None else own_folder()
    keys = app_keys()
    if folder.is_dir():
        keys += sorted(p.stem for p in folder.glob("*.json") if p.stem not in keys)
    return [c for c in (load(k, folder) for k in keys) if c is not None]


# ── Which genres a project names ──────────────────────────────────────

def _norm(s: str) -> str:
    return " ".join(re.sub(r"[-_/]+", " ", (s or "").lower()).split())


def _aliases(card: Card) -> List[str]:
    from src.data import genres
    out = [card.name, card.key] + list(card.aliases)
    out += list(genres.GENRES.get(card.key, {}).get("aliases", []))
    return [a for a in dict.fromkeys(_norm(a) for a in out) if a]


def named(text: str, folder: Optional[Path] = None) -> List[str]:
    """The genres ``text`` names, in the order it names them: each alias
    found as whole words; where two found overlap, the longer wins
    ("planetary romance" is science fiction, not romance). A misspelling
    ``genres.match_genres`` forgives comes after those found exactly."""
    t = _norm(text)
    if not t:
        return []
    hits: List[Tuple[int, int, str]] = []                # (start, end, key)
    for card in all_cards(folder):
        for a in _aliases(card):
            for m in re.finditer(r"(?<![a-z0-9])" + re.escape(a) + r"(?![a-z0-9])", t):
                hits.append((m.start(), m.end(), card.key))
    hits.sort(key=lambda h: (h[0], -(h[1] - h[0])))
    kept: List[Tuple[int, int, str]] = []
    for h in sorted(hits, key=lambda h: -(h[1] - h[0])):
        if not any(h[0] < k[1] and k[0] < h[1] for k in kept):
            kept.append(h)
    order = [k for _s, _e, k in sorted(kept)]
    rest = t                                 # misspellings, in the words not already read
    for s_, e_, _k in kept:
        rest = rest[:s_] + " " * (e_ - s_) + rest[e_:]
    try:
        from src.data import genres
        order += genres.match_genres(rest)
    except Exception:                                       # noqa: BLE001
        pass
    return list(dict.fromkeys(order))


def genre_text(project: Any) -> str:
    pp = getattr(project, "prose_profile", None)
    return str(getattr(pp, "genre", "") or getattr(project, "genre", "") or "").strip()


def reads_genre(project: Any) -> bool:
    """A kind with genre figures (a Novel); every other kind gets no card."""
    try:
        from src.models import project_kind as pk
        return pk.genre_figures(pk.kind_of(project))
    except Exception:                                       # noqa: BLE001
        return True


def cards_for(project: Any, folder: Optional[Path] = None) -> List[Card]:
    """Up to :data:`MOST` cards for the project's genre, in the order the
    writer typed them; none with no genre or a kind without genre figures."""
    if project is None or not reads_genre(project):
        return []
    out = []
    for key in named(genre_text(project), folder):
        card = load(key, folder)
        if card is not None:
            out.append(card)
        if len(out) == MOST:
            break
    return out


# ── Two genres at once ────────────────────────────────────────────────

@dataclass
class Blend:
    cards: List[Card]
    tensions: List[str]

    @property
    def name(self) -> str:
        return " and ".join(c.name for c in self.cards)


def blend(cards: List[Card]) -> Blend:
    """Two cards read together: both promises and conventions (the card
    typed first leads), and the tension lines each card names for the
    other (written in the cards, not guessed)."""
    cards = list(cards)[:MOST]
    tensions: List[str] = []
    if len(cards) == 2:
        a, b = cards
        tensions = [line for other, line in a.tensions if other == b.key]
        if not tensions:                     # the card typed first leads; else the second's
            tensions = [line for other, line in b.tensions if other == a.key]
    return Blend(cards, tensions[:2])


# ── What the writer breaks on purpose (A.49) ──────────────────────────

@dataclass
class Standing:
    """Each convention of the cards read, standing or broken on purpose.
    ``broken``: {card key: {convention id}}; ``matched``: [(line, [(key,
    id)])]; ``own``: the lines that match no convention (still given to
    every model, in the writer's words)."""
    broken: Dict[str, set] = field(default_factory=dict)
    matched: List[Tuple[str, List[Tuple[str, str]]]] = field(default_factory=list)
    own: List[str] = field(default_factory=list)

    def is_broken(self, key: str, cid: str) -> bool:
        return cid in self.broken.get(key, set())


def _found(word: str, line: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(_norm(word)) + r"(?![a-z0-9])",
                     line) is not None


def standing(cards: List[Card], purposes: List[str]) -> Standing:
    """Match each line of **On purpose** to the conventions it breaks, by
    the conventions' ``words`` (whole words, any case; no model). Where a
    line names words of several conventions, the longest word found
    decides ("no happy ending" is the hopeful ending, not every
    convention that mentions an ending)."""
    out = Standing()
    for line in purposes or []:
        t = _norm(line)
        if not t:
            continue
        best: List[Tuple[str, str]] = []
        size = 0
        for card in cards or []:
            for c in card.conventions:
                n = max((len(_norm(w)) for w in c.words if _found(w, t)), default=0)
                if n and n > size:
                    best, size = [(card.key, c.id)], n
                elif n and n == size:
                    best.append((card.key, c.id))
        if best:
            out.matched.append((line, best))
            for key, cid in best:
                out.broken.setdefault(key, set()).add(cid)
        else:
            out.own.append(line)
    return out


# ── The prompts' genre part (A.50) ────────────────────────────────────

MARK = "(genre: {name})"
FIRST = ("The writer's voice, plan, Do not write and On purpose come first; these are "
         "questions to ask, not rules.")
FIRST_SHORT = "The writer's choices come first."
_SMALL_TIERS = ("none", "small", "mid")


def _purposes_of(project: Any) -> List[str]:
    try:
        from src.data import prose_extras as px
        return px.purposes(getattr(project, "prose_profile", None))
    except Exception:                                       # noqa: BLE001
        return []


def _redact(text: str, project: Any) -> str:
    try:
        from src.ai import privacy
        return privacy.redact(text, privacy.terms(project))
    except Exception:                                       # noqa: BLE001
        return text


def for_task(project: Any, use: str, tier: str = "large", mark: bool = True,
             folder: Optional[Path] = None, beat: str = "") -> str:
    """The genre part of a prompt for ``use`` ("critique"; A.51 and A.52
    add theirs): "" with no card, a kind without genre figures, or the use
    turned off. A small or mid model gets each card's short form and the
    **On purpose** lines; a large one the promise, each convention that
    stands as its question, those broken on purpose as "read for whether
    it lands", the faults and the tension lines. ``mark``: ask that a
    note from a convention end "(genre: <its name>)"."""
    if not on(use):
        return ""
    cards = cards_for(project, folder)
    if not cards:
        return ""
    purposes = _purposes_of(project)
    stand = standing(cards, purposes)
    b = blend(cards)
    small = tier in _SMALL_TIERS
    if use == "outline":
        return _redact(_outline_part(cards, stand, purposes, b, small), project)
    if use == "draft":
        return _redact(_draft_part(cards, purposes, beat, small), project)
    if small:
        out = [f"=== THE GENRE: {b.name} ===", FIRST_SHORT]
        out += [c.short for c in cards]
        if purposes:
            out.append("On purpose (read for whether each lands): " + "; ".join(purposes) + ".")
    else:
        out = [f"=== THE GENRE: {b.name} (from criticism of the genre) ===", FIRST]
        for card in cards:
            out.append(f"{card.name}. What the reader came for: {card.promise}")
            asks = [c for c in card.conventions if not stand.is_broken(card.key, c.id)]
            if asks:
                out.append("Ask, where the chapter gives cause:")
                out += [f"- {c.name}: {c.question}" for c in asks]
            broke = [c for c in card.conventions if stand.is_broken(card.key, c.id)]
            if broke:
                out.append("Broken on purpose by the writer (do not ask whether; read for "
                           "whether it lands):")
                out += [f"- {c.name}" for c in broke]
            if card.faults:
                out.append("What editors of the genre often point out: "
                           + " ".join(card.faults))
        out += b.tensions
        if stand.own:
            out.append("The writer does this on purpose: " + "; ".join(stand.own) + ".")
    if mark and small:
        out.append("End a note from a convention with " + MARK.format(name="its name") + ".")
    elif mark:
        out.append("When a note comes from one of these conventions, end it with "
                   + MARK.format(name="the convention's name") + ".")
    return _redact("\n".join(out), project)


# ── Outlines (A.51) ───────────────────────────────────────────────────

DEPARTURE = "(a departure)"
IDEAS_DEPART = ("At least one idea departs from the genre's usual shape; end its text with "
                + DEPARTURE + ".")


def _outline_part(cards: List[Card], stand: Standing, purposes: List[str], b: Blend,
                  small: bool) -> str:
    """The promise, the owed moments that stand, and two shapes, each
    named as a way the genre has gone: the usual one and one other."""
    out = [f"=== THE GENRE: {b.name} ===" if small else
           f"=== THE GENRE: {b.name} (from criticism of the genre) ===",
           FIRST_SHORT if small else FIRST
           + " Leaving the usual shape is as good an outline as keeping it."]
    for card in cards:
        out.append(f"{card.name}. What the reader came for: {card.promise}")
        owed = [c for c in card.conventions if c.owed and not stand.is_broken(card.key, c.id)]
        if owed:
            out.append("Moments readers usually expect: " + "; ".join(
                c.name.lower() if small else f"{c.name.lower()} ({c.usually})" for c in owed)
                + ".")
        usual = next((sh for sh in card.shapes if sh.usual), None)
        other = next((sh for sh in card.shapes if not sh.usual), None)
        for word, sh in (("Often", usual), ("Also", other)):
            if sh is None:
                continue
            beats = "" if small else ": " + ", ".join(sh.beats)
            out.append(f"{word}: {sh.name} ({sh.seen_in}){beats}.")
    if not small:
        out += b.tensions
    if purposes:
        out.append("The writer breaks these on purpose; plan for them, do not mend them: "
                   + "; ".join(purposes) + ".")
    return "\n".join(out)


DRAFT_END = "The writer's voice, plan and rules come first."
DRAFT_WORDS, DRAFT_WORDS_SMALL = 60, 40


def register_for(cards: List[Card], beat: str) -> str:
    """The register line whose words the beat's words match most (whole
    words, any case); "" when none matches."""
    t = _norm(beat)
    if not t:
        return ""
    best, most = "", 0
    for card in cards:
        for r in card.register:
            n = sum(1 for w in r.words if _found(w, t))
            if n > most:
                best, most = r.line, n
    return best


def _cut(text: str, words: int) -> str:
    """``text`` in at most ``words`` words, cut at a comma where one is near."""
    w = text.split()
    if len(w) <= words:
        return text
    if words <= 0:
        return ""
    head = " ".join(w[:words])
    at = head.rfind(",")
    if at > len(head) // 2:
        head = head[:at]
    return head.rstrip(" ,;") + "…"


def _draft_part(cards: List[Card], purposes: List[str], beat: str, small: bool) -> str:
    """The promise in one line, the beat's register line, the lines broken
    on purpose, and the closing sentence: at most 60 words (40 small); the
    register line goes first, then the promise is shortened."""
    limit = DRAFT_WORDS_SMALL if small else DRAFT_WORDS
    name = " and ".join(c.name for c in cards)
    reg = register_for(cards, beat)
    keep = ("On purpose: " + "; ".join(purposes) + ".") if purposes else ""
    n = lambda x: len(x.split())                                     # noqa: E731
    fixed = n(f"{name}:") + n(DRAFT_END) + n(keep)
    if reg and (limit - fixed - n(reg)) // max(1, len(cards)) < 10:
        reg = ""                                  # a readable promise before the register
    room = limit - fixed - n(reg)
    each = room // max(1, len(cards))
    promise = " ".join(_cut(c.promise, each) for c in cards)
    lines = [f"{name}: {promise}"] if each > 0 else []
    lines += [x for x in (reg, keep, DRAFT_END) if x]
    return " ".join(lines)


def plan_text(project: Any, chapter: Any = None) -> str:
    """The plan's words: a chapter's description and beats, or the story's
    outline fields, its plot events and every chapter's beats."""
    def beats(ch: Any) -> List[str]:
        pl = getattr(ch, "planning", None)
        out = [str(getattr(pl, "description", "") or ""), str(getattr(pl, "outline", "") or "")]
        for e in getattr(pl, "events", None) or []:
            out += [str(getattr(e, "text", "") or ""), str(getattr(e, "description", "") or "")]
        return out
    if chapter is not None:
        return "\n".join(x for x in beats(chapter) if x.strip())
    sp = getattr(project, "story_planning", None)
    fp = getattr(sp, "freytag_pyramid", None)
    out = [str(getattr(sp, "main_plot", "") or "")]
    out += [str(getattr(fp, f, "") or "") for f in ("exposition", "rising_action", "climax",
                                                     "falling_action", "resolution")]
    for e in getattr(fp, "events", None) or []:
        out += [str(getattr(e, x, "") or "") for x in ("title", "description", "outcome")]
    for ch in getattr(getattr(project, "manuscript", None), "chapters", None) or []:
        out += beats(ch)
    return "\n".join(x for x in out if x.strip())


def _part_of(project: Any, chapter: Any) -> str:
    """Which part of the story a chapter is in, by its place: the first
    third the opening, the last third the end."""
    chapters = list(getattr(getattr(project, "manuscript", None), "chapters", None) or [])
    ids = [getattr(c, "id", None) for c in chapters]
    try:
        i = ids.index(getattr(chapter, "id", None))
    except ValueError:
        return ""
    n = len(chapters)
    if n < 3:
        return "opening" if i == 0 else "end"
    return "opening" if i < n / 3 else "end" if i >= n - n / 3 else "middle"


def owed_missing(cards: List[Card], project: Any, chapter: Any = None
                 ) -> List[Tuple[Card, Convention]]:
    """By rule, no model: the owed moments (not broken on purpose) that no
    beat or outline field seems to hold, matched by the convention's
    ``words``. For a chapter, only the moments its card places in that
    chapter's part of the story; a moment the card places nowhere is not
    asked about for a chapter."""
    stand = standing(cards, _purposes_of(project))
    text = _norm(plan_text(project, chapter))
    part = _part_of(project, chapter) if chapter is not None else ""
    out = []
    for card in cards:
        for c in card.conventions:
            if not c.owed or stand.is_broken(card.key, c.id):
                continue
            if chapter is not None and (not c.part or c.part != part):
                continue
            if not any(_found(w, text) for w in c.words):
                out.append((card, c))
    return out


def owed_question(conv: Convention) -> str:
    return f"No beat seems to hold {conv.name[0].lower()}{conv.name[1:]}. On purpose?"


# ── Checking the words of a card (used by tests and by A.49's link) ───

RULE_WORDS = re.compile(r"\b(must|always|never|should always)\b", re.I)


def as_text(card: Card, broken: Optional[set] = None) -> str:
    """The card's words for the writer: promise, conventions with their
    departures and sources, faults. ``broken``: convention ids the writer
    breaks on purpose, marked."""
    broken = broken or set()
    lines = [f"{card.name}" + (" (your own card)" if card.own else ""),
             f"What the reader came for: {card.promise}", ""]
    for c in card.conventions:
        mark = " (you break this on purpose)" if c.id in broken else ""
        lines.append(f"• {c.name}{mark}: {c.usually} ({card.cite(c.sources)})")
        for d in c.departures:
            lines.append(f"   Done otherwise: {d.work} ({d.author}, {d.year}): {d.instead}")
    if card.faults:
        lines += ["", "What editors of the genre often point out:"]
        lines += [f"• {f}" for f in card.faults]
    lines += ["", "Sources: " + "; ".join(f"{s.author}, {s.title} ({s.year})"
                                          for s in card.sources)]
    return "\n".join(lines)
