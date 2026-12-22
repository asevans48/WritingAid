"""Relationships across the book (piece C.10).

How two characters see each other, chapter by chapter, on a character's
page in Story ▸ Characters (**🤝 How they see ▸**, each other character who
shares a chapter with them). It reads the whole book, so it is not on the
Write ▸ Tests tab; the chapter-sized question is C.9's "Assumes, about …".

* **Without a model, or with the server off** (T1; :func:`together`): the
  chapters both appear in (P.8's presence, ``character_analysis``), how
  many of each one's lines there name the other (``lines_by_speaker``), and
  every kept C.9 reading (kind ``"knows"``) in which one assumes something
  about the other. "What the text shows; the reading needs a model."
* **With a model** (:func:`read_chapter`, prompt 14 in
  ``prompts_relation``): one request a chapter where both appear, holding
  only that chapter, the two cards (never a secret) and that chapter's
  Assumes lines: how each sees the other there (trust, warmth, tension, 0
  to 5, each with the chapter's words), what changes between them, and
  anything going against the writer's notes on either.
* **Across the book** (:func:`across`): the two lines (how A sees B, how B
  sees A) joined from the kept chapter readings, the turning points (the
  model's own TURN lines, and any measure that moves by two or more from
  one shared chapter to the next) and the notes against the writer's notes.
  No request of its own: a changed chapter is read again alone.
* **Kept** in the readiness file under C.1's Tests key, kind ``"relation"``,
  per chapter, per pair, per model, with the hash of the chapter's words
  and the model's prompt size (L.4's order: the larger shown first; a
  smaller model's never replaces it) (:func:`keep`).
* **The job** (:func:`run`): the pair's chapters read as a job like P.7's
  (``job_store.KIND_RELATION``), on the Book check & long reads model.

A model's reading is a model's: shown as the model's, notes not flags
(decision 3). Hidden in a true story (``character_tests.offered``). No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src.ai import character_tests as ct
from src.ai import prompts_relation as pr

KIND = ct.RELATION
VERSION = 1
NAME = "How they see each other"                 # the job's name (status line, notices)
REPLY = pr.REPLY_TOKENS
#: The cut for a model that is not large (characters): the parts that name them.
COMPACT_CHARS, STANDARD_CHARS = 14000, 40000
#: Readings kept per pair per chapter (one per model), and per chapter in all.
PER_PAIR, MAX_PER_CHAPTER = 4, 40
#: A measure that moves by this much between two shared chapters is a turn.
TURN_STEP = 2
#: Seconds a chapter, roughly, before the first chapter has been timed.
SECONDS = {"device": (40, 120), "home": (15, 45), "online": (5, 15)}
PLAIN_LINE = "What the text shows; the reading needs a model."
NEEDS_SERVER = "What the text shows; the reading needs the server or another model."


def pair_of(a: str, b: str) -> List[str]:
    """The pair as stored: the two names in order."""
    return sorted([a or "", b or ""])


def _character(project: Any, name: str) -> Any:
    return next((c for c in ct.characters(project) if c.name == name), None)


def chapter_word(project: Any) -> str:
    from src.ai import who_knows
    return who_knows.chapter_word(project)


def chapter_words(project: Any, n: int) -> str:
    """"chapter" or "chapters" in the project's words."""
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter", plural=n != 1)
    except Exception:
        return "chapter" if n == 1 else "chapters"


def text_hash(text: str) -> str:
    from src.ai.readiness import text_hash as th
    return th((text or "").replace("\r\n", "\n"))


# ── Where both appear (no model) ─────────────────────────────────────

@dataclass
class Together:
    """One chapter both appear in."""
    scope: Optional[str]
    book: str
    chapter_id: str
    title: str
    index: int                                   # 0-based, in its manuscript
    lines_a: int = 0                             # a's lines there that name b
    lines_b: int = 0                             # b's lines there that name a
    said_a: str = ""                             # the first of them (a Go to)
    said_b: str = ""
    first: str = ""                              # the first sentence naming one of them
    assumes: List[Dict[str, Any]] = field(default_factory=list)
    words: int = 0
    text: str = ""


def _naming(names: Sequence[str]) -> Optional["re.Pattern"]:
    variants = sorted({v for v in names if v}, key=len, reverse=True)
    if not variants:
        return None
    return re.compile(r"\b(" + "|".join(re.escape(v) for v in variants) + r")\b")


def _variants(project: Any, name: str) -> List[str]:
    try:
        from src.ai.canon_index import character_name_variants
        c = _character(project, name)
        if c is not None:
            return list(character_name_variants([c]).get(name) or [name])
    except Exception:
        pass
    return [name]


def assumes_in(project: Any, chapter_id: str, text: str, a: str, b: str
               ) -> List[Dict[str, Any]]:
    """The chapter's kept C.9 readings (kind "knows", any model) in which
    one of the two assumes something about the other: [{who, about, belief,
    truth, quote, start, end, current, model}], the current ones first."""
    out: List[Dict[str, Any]] = []
    seen = set()
    rows = [r for r in ct.stored(project, chapter_id)
            if r.get("kind") == ct.KNOWS and r.get("by") == ct.MODEL]
    rows.sort(key=lambda r: 0 if ct.is_current(r, text) else 1)
    for res in rows:
        current = ct.is_current(res, text)
        items = res.get("items") or []
        for person in res.get("people") or []:
            who = person.get("name", "") if isinstance(person, dict) else ""
            if who not in (a, b):
                continue
            other = b if who == a else a
            for x in person.get("assumes") or []:
                if not isinstance(x, dict) or x.get("about") != other:
                    continue
                key = (who, str(x.get("belief", "")).lower())
                if key in seen:
                    continue
                seen.add(key)
                q = items[x["item"]] if isinstance(x.get("item"), int) and \
                    0 <= x["item"] < len(items) and isinstance(items[x["item"]], dict) else {}
                out.append({"who": who, "about": other, "belief": str(x.get("belief", "")),
                            "truth": str(x.get("truth", "")), "quote": q.get("quote", ""),
                            "start": q.get("start", -1) if current else -1,
                            "end": q.get("end", -1) if current else -1,
                            "current": current, "model": ct.short_name(res.get("model", ""))})
    return out


def together(project: Any, a: str, b: str, texts: Optional[Dict[str, str]] = None,
             scope: Any = "_all") -> List[Together]:
    """Every chapter both appear in (P.8's presence), in book order; with
    ``scope``, that manuscript's only."""
    if project is None or not a or not b or a == b:
        return []
    from src.ai import character_analysis as ca
    found = ca.analyse(project, texts)
    pa, pb = found.get(a), found.get(b)
    if pa is None or pb is None:
        return []
    in_b = {ap.chapter_id for bp in pb.books for ap in bp.appearances}
    by_id = {ch.id: (sc, name, ch, t) for sc, name, chs in ca._texts(project, texts)
             for ch, t in chs}
    names = tuple(c.name for c in ct.characters(project))
    rx_a, rx_b = _naming(_variants(project, a)), _naming(_variants(project, b))
    out: List[Together] = []
    for bp in pa.books:
        if scope != "_all" and (bp.scope or None) != (scope or None):
            continue
        for ap in bp.appearances:
            if ap.chapter_id not in in_b or ap.chapter_id not in by_id:
                continue
            sc, book, ch, text = by_id[ap.chapter_id]
            lines = ca._scan(text, {}, names)["lines"]
            said_a = [l for l in lines.get(a, []) if rx_b and rx_b.search(l)]
            said_b = [l for l in lines.get(b, []) if rx_a and rx_a.search(l)]
            out.append(Together(sc, book, ch.id, ap.title, ap.index, len(said_a), len(said_b),
                                said_a[0] if said_a else "", said_b[0] if said_b else "",
                                ap.first, assumes_in(project, ch.id, text, a, b),
                                len(text.split()), text))
    return out


def partners(project: Any, name: str, texts: Optional[Dict[str, str]] = None
             ) -> List[Tuple[str, int]]:
    """[(another character, chapters shared)] for each character who shares
    a chapter with ``name``, the most shared first."""
    if project is None or not name:
        return []
    from src.ai import character_analysis as ca
    found = ca.analyse(project, texts)
    me = found.get(name)
    if me is None:
        return []
    mine = {ap.chapter_id for bp in me.books for ap in bp.appearances}
    out = []
    for other, an in found.items():
        if other == name:
            continue
        n = len(mine & {ap.chapter_id for bp in an.books for ap in bp.appearances})
        if n:
            out.append((other, n))
    order = [c.name for c in ct.characters(project)]
    out.sort(key=lambda p: (-p[1], order.index(p[0]) if p[0] in order else 0))
    return out


# ── Reading a chapter with a model ────────────────────────────────────

def _excerpt(text: str, names: Sequence[str], chars: int) -> str:
    """The whole chapter when it fits ``chars``; else the paragraphs that
    name either of them, with one on each side, gaps marked "[…]", then the
    first and last halves of that if it is still too long."""
    if len(text) <= chars:
        return text
    rx = _naming(names)
    paras = [p for p in text.split("\n")]
    keep = set()
    for i, p in enumerate(paras):
        if p.strip() and rx is not None and rx.search(p):
            keep.update({i - 1, i, i + 1})
    if not keep:
        out = text
    else:
        parts, last = [], -2
        for i in sorted(k for k in keep if 0 <= k < len(paras)):
            if not paras[i].strip():
                continue
            if last >= 0 and i > last + 1:
                parts.append("[…]")
            parts.append(paras[i])
            last = i
        out = "\n".join(parts)
    if len(out) > chars:
        out = out[:chars // 2] + "\n[…]\n" + out[-(chars // 2):]
    return out


def _start(llm: Any, compact: bool) -> int:
    from src.ai import model_profile
    if compact:
        return COMPACT_CHARS
    if model_profile.is_large(llm):              # 8.3: the whole chapter, up to 12,000 words
        return max(STANDARD_CHARS, model_profile.WHOLE_CHAPTER * 7)
    return STANDARD_CHARS


def _label(project: Any, chapter: Any, index: Optional[int]) -> str:
    word = chapter_word(project)
    n = (index + 1) if index is not None else getattr(chapter, "number", None)
    title = (getattr(chapter, "title", "") or "").strip()
    head = f"{word} {n}" if n else word
    return head + (f": “{title}”" if title else "")


def prompt_for(llm: Any, project: Any, chapter: Any, text: str, a: str, b: str,
               index: Optional[int] = None) -> Tuple[str, str, int, bool]:
    """(system, user, characters read, compact) for one chapter: only that
    chapter, the two cards and its Assumes lines (fitted through L.7)."""
    from src.ai import character_prompts as cp
    from src.ai import context_budget
    compact = ct.is_compact(llm)
    chars = [c for c in (_character(project, a), _character(project, b)) if c is not None]
    cards = cp.cards(chars, compact)
    assumes = [x for x in assumes_in(project, chapter.id, text, a, b) if x["current"]]
    names = _variants(project, a) + _variants(project, b)
    label = _label(project, chapter, index)
    system = pr.relation_prompt(cards, a, b, label, "", assumes, compact)[0]   # S.12: as sent
    build = lambda n: pr.relation_prompt(cards, a, b, label, _excerpt(text, names, n),  # noqa
                                         assumes, compact)[1]
    user, cap = context_budget.shrink_size(llm, build, system, _start(llm, compact), REPLY,
                                           least=3000, actual=len(text))
    return system, user, cap, compact


def read_chapter(llm: Any, project: Any, chapter: Any, text: str, a: str, b: str,
                 index: Optional[int] = None) -> Dict[str, Any]:
    """One chapter's reading of the pair by ``llm``, ready to keep. Raises
    when the model fails or its answer can't be read."""
    from src.ai import model_profile
    text = (text or "").replace("\r\n", "\n")
    system, user, cap, compact = prompt_for(llm, project, chapter, text, a, b, index)
    from src.ai import check_room                 # X.10: what was read, said on every path
    read = f"read the parts that name them, of {len(text.split()):,} words" \
        if cap < len(text) else ""
    asked = check_room.ask(llm, user, system, REPLY, temperature=pr.cp.READING_TEMPERATURE,
                           task_type="character_relation")
    reply = asked.text
    if asked.cut and "\n" in reply.strip():       # a cut last line is not a whole one
        reply = reply.strip().rsplit("\n", 1)[0]
    try:
        got = pr.parse_relation(reply, text, a, b, compact)
    except pr.cp.Unreadable as e:
        raise pr.cp.Unreadable(check_room.with_line(
            str(e), check_room.read_line(read),
            asked.line or check_room.reply_line(llm, REPLY, user, system))) from e
    model = ct.model_name(llm)
    entry: Dict[str, Any] = {
        "kind": KIND, "by": ct.MODEL, "model": model, "short": ct.short_name(model),
        "chapter_id": getattr(chapter, "id", ""), "title": getattr(chapter, "title", "") or "",
        "pair": pair_of(a, b), "sees": got["sees"], "turn": got["turn"],
        "against": got["against"], "dropped": got["dropped"], "compact": compact,
        "assumes": len([x for x in assumes_in(project, chapter.id, text, a, b)
                        if x["current"]]),
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"), "text_hash": text_hash(text),
        "v": VERSION}
    try:
        entry["size"] = model_profile.size(llm)
    except Exception:
        pass
    if read:                                     # rule L9: said when not all was read
        entry["read"] = read
    if asked.line:
        entry["cut"] = asked.line
    return entry


# ── Keeping them (C.1's Tests key, kind "relation") ───────────────────

def _rows(project: Any, chapter_id: str) -> List[Dict[str, Any]]:
    return [r for r in ct.stored(project, chapter_id) if r.get("kind") == KIND]


def readings(project: Any, chapter_id: str, pair: Sequence[str]) -> List[Dict[str, Any]]:
    """The pair's kept readings of a chapter (every model)."""
    want = sorted(pair)
    return [r for r in _rows(project, chapter_id) if sorted(r.get("pair") or []) == want]


def is_current(entry: Dict[str, Any], text: str) -> bool:
    return entry.get("v") == VERSION and entry.get("text_hash") == text_hash(text)


def current(project: Any, chapter_id: str, text: str, pair: Sequence[str]
            ) -> Optional[Dict[str, Any]]:
    """The reading to show for these words: the larger model's, then the
    newer (L5). None when none is of the words as they are now."""
    from src.ai import second_reading
    now = [r for r in readings(project, chapter_id, pair) if is_current(r, text)]
    return second_reading.order(now)[0] if now else None


def _rank(size: str) -> int:
    from src.ai.second_reading import SIZE_RANK
    return SIZE_RANK.get(size or "standard", 1)


def is_read(project: Any, chapter_id: str, text: str, pair: Sequence[str],
            size: str = "standard") -> bool:
    """A current reading by a model at least as large as ``size`` is kept."""
    return any(is_current(r, text) and _rank(r.get("size", "standard")) >= _rank(size)
               for r in readings(project, chapter_id, pair))


def keep(project: Any, chapter_id: str, entry: Dict[str, Any]) -> bool:
    """Store a chapter's reading of a pair: the same model's earlier one of
    the pair goes; other models' stay (current first, ``PER_PAIR`` a pair);
    every other reading of the chapter is left as it was."""
    if project is None or not chapter_id or not isinstance(entry, dict) \
            or entry.get("kind") != KIND:
        return False
    pair = sorted(entry.get("pair") or [])
    try:
        from src.data import readiness_state as rs

        def change(data):                         # every other key and reading is kept
            part = data.get(ct.KEY)
            if not isinstance(part, dict):
                part = data[ct.KEY] = {}
            old = part.get(chapter_id) if isinstance(part.get(chapter_id), list) else []
            old = [r for r in old if isinstance(r, dict)]
            others = [r for r in old if r.get("kind") != KIND]
            mine = [r for r in old if r.get("kind") == KIND
                    and sorted(r.get("pair") or []) == pair
                    and r.get("model") != entry.get("model")]
            fresh = [r for r in mine if r.get("text_hash") == entry.get("text_hash")]
            stale = [r for r in mine if r.get("text_hash") != entry.get("text_hash")]
            rest = [r for r in old if r.get("kind") == KIND
                    and sorted(r.get("pair") or []) != pair]
            rows = ([dict(entry, chapter_id=chapter_id)] + fresh + stale)[:PER_PAIR]
            part[chapter_id] = others + (rows + rest)[:MAX_PER_CHAPTER]
        return bool(rs.update(project, change))
    except Exception as e:
        print(f"[relations] not kept: {e}")
        return False


# ── Across the book ───────────────────────────────────────────────────

@dataclass
class Point:
    """One chapter's mark on a line: how ``who`` sees the other there."""
    chapter_id: str
    title: str
    index: int
    trust: Optional[int] = None
    warmth: Optional[int] = None
    tension: Optional[int] = None
    quote: str = ""                               # the first measure's quote (a Go to)
    quotes: Dict[str, str] = field(default_factory=dict)
    short: str = ""


@dataclass
class Across:
    a: str
    b: str
    chapters: List[Together] = field(default_factory=list)
    readings: Dict[str, Dict[str, Any]] = field(default_factory=dict)   # chapter id → reading
    stale: List[str] = field(default_factory=list)       # chapters read before a change
    lines: Dict[str, List[Point]] = field(default_factory=dict)        # who → points
    turns: List[Dict[str, Any]] = field(default_factory=list)
    against: List[Dict[str, Any]] = field(default_factory=list)
    models: List[str] = field(default_factory=list)
    cut: int = 0                                         # chapters not read whole (L9)

    @property
    def todo(self) -> int:
        return len([t for t in self.chapters if t.chapter_id not in self.readings])


def _point(t: Together, reading: Dict[str, Any], who: str) -> Optional[Point]:
    seen = (reading.get("sees") or {}).get(who)
    if not isinstance(seen, dict):
        return None
    p = Point(t.chapter_id, t.title, t.index, short=str(seen.get("short", "")))
    for m in pr.MEASURES:
        x = seen.get(m) if isinstance(seen.get(m), dict) else {}
        setattr(p, m, x.get("score"))
        if x.get("quote"):
            p.quotes[m] = x["quote"]
            p.quote = p.quote or x["quote"]
    return p


_MEASURE_WORDS = {"trust": "trust in", "warmth": "warmth towards", "tension": "tension with"}


def _moves(who: str, other: str, points: List[Point]) -> List[Tuple[Point, str]]:
    """(the chapter, its words) for each measure that moves by ``TURN_STEP``
    or more from the last chapter that showed it."""
    out: List[Tuple[Point, str]] = []
    for m in pr.MEASURES:
        last = None
        for p in points:
            y = getattr(p, m)
            if y is None:
                continue
            if last is not None and abs(y - last) >= TURN_STEP:
                out.append((p, f"{who}'s {_MEASURE_WORDS[m]} {other} "
                               f"{'rises' if y > last else 'falls'} from {last} to {y}"))
            last = y
    return out


def across(project: Any, a: str, b: str, texts: Optional[Dict[str, str]] = None) -> Across:
    """The pair across the book from what is kept: never asks a model."""
    out = Across(a, b, together(project, a, b, texts))
    pair = pair_of(a, b)
    models = []
    for t in out.chapters:
        r = current(project, t.chapter_id, t.text, pair)
        if r is None:
            if readings(project, t.chapter_id, pair):
                out.stale.append(t.chapter_id)
            continue
        out.readings[t.chapter_id] = r
        if r.get("read"):
            out.cut += 1
        name = ct.short_name(r.get("model", "")) or "the model"
        if name not in models:
            models.append(name)
    out.models = models
    for who in (a, b):
        other = b if who == a else a
        pts = []
        for t in out.chapters:
            r = out.readings.get(t.chapter_id)
            p = _point(t, r, who) if r else None
            if p is not None:
                pts.append(p)
        out.lines[who] = pts
    by_chapter: Dict[str, Dict[str, Any]] = {}
    for t in out.chapters:
        r = out.readings.get(t.chapter_id)
        turn = (r or {}).get("turn")
        if isinstance(turn, dict) and turn.get("what"):
            by_chapter[t.chapter_id] = {"chapter_id": t.chapter_id, "title": t.title,
                                        "index": t.index, "what": turn["what"],
                                        "quote": turn.get("quote", ""), "moves": [],
                                        "model": ct.short_name(r.get("model", ""))}
    for who in (a, b):
        other = b if who == a else a
        for now, words in _moves(who, other, out.lines[who]):
            row = by_chapter.setdefault(now.chapter_id, {
                "chapter_id": now.chapter_id, "title": now.title, "index": now.index,
                "what": "", "quote": now.quote, "moves": [],
                "model": ct.short_name(out.readings[now.chapter_id].get("model", ""))})
            row["moves"].append(words)
    order = {t.chapter_id: i for i, t in enumerate(out.chapters)}
    out.turns = sorted(by_chapter.values(), key=lambda r: order.get(r["chapter_id"], 0))
    for t in out.chapters:
        r = out.readings.get(t.chapter_id)
        for x in (r or {}).get("against") or []:
            if isinstance(x, dict) and x.get("what"):
                out.against.append(dict(x, chapter_id=t.chapter_id, title=t.title,
                                        index=t.index, model=r.get("model", ""),
                                        short=ct.short_name(r.get("model", ""))))
    return out


def note_result(item: Dict[str, Any]) -> Dict[str, Any]:
    """A note against the writer's notes as a result Right · Not right reads
    (``character_tests.answer``: counted under its model)."""
    return {"kind": KIND, "by": ct.MODEL, "model": item.get("model", "")}


# ── The job ───────────────────────────────────────────────────────────

def scopes(project: Any, a: str, b: str, texts: Optional[Dict[str, str]] = None
           ) -> List[Optional[str]]:
    """The manuscripts that hold a chapter both appear in, in order."""
    out: List[Optional[str]] = []
    for t in together(project, a, b, texts):
        if (t.scope or None) not in out:
            out.append(t.scope or None)
    return out


def work(project: Any, scope: Optional[str], pair: Sequence[str],
         texts: Optional[Dict[str, str]] = None, size: str = "") -> Tuple[int, int]:
    """(chapters still to read, chapters both appear in) in one manuscript.
    Without a size, every one with no current reading is counted."""
    if not pair or len(pair) != 2 or not ct.offered(project):
        return 0, 0
    a, b = pair
    shared = together(project, a, b, texts, scope=scope)
    todo = 0
    for t in shared:
        if not t.text.strip():
            continue
        if size:
            if not is_read(project, t.chapter_id, t.text, pair, size):
                todo += 1
        elif current(project, t.chapter_id, t.text, pair) is None:
            todo += 1
    return todo, len(shared)


def _minutes(seconds: float) -> str:
    if seconds < 90:
        return "about a minute"
    minutes = round(seconds / 60)
    if minutes < 90:
        return f"about {minutes} minutes"
    return f"about {seconds / 3600:.1f} hours"


def estimate(project: Any, chapters: int, where: str, name: str = "") -> str:
    """"6 chapters, about 8 minutes on Cydonia 24B": a rough figure until
    the first chapter is timed (then :func:`left` says what is left)."""
    lo, hi = SECONDS.get(where, SECONDS["home"])
    word = chapter_words(project, chapters)
    on = f" on {name}" if name else ""
    return f"{chapters} {word}, {_minutes(chapters * (lo + hi) / 2)}{on}"


def left(done: int, total: int, seconds_each: float) -> str:
    """"about 4 minutes left", from the chapters timed so far."""
    if total <= done or seconds_each <= 0:
        return ""
    return f"{_minutes((total - done) * seconds_each)} left"


@dataclass
class Report:
    """What the job did (the runner reads ``complete`` and ``chapters``)."""
    scope: Optional[str] = None
    pair: List[str] = field(default_factory=list)
    chapters: List[str] = field(default_factory=list)
    read: List[str] = field(default_factory=list)
    skipped: int = 0
    failed: int = 0
    complete: bool = True
    no_model: bool = False
    tier: str = "model"


def run(project: Any, scope: Optional[str], pair: Sequence[str], *,
        make_llm: Callable[[], Any], texts: Optional[Dict[str, str]] = None,
        stop: Callable[[], bool] = lambda: False,
        progress: Optional[Callable[[int, int, str], None]] = None,
        land: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
        held: Any = None, on_model: Optional[Callable[[Any], None]] = None,
        give_way: Optional[float] = None) -> Tuple[Report, Any]:
    """The job, for one pair in one manuscript: (its report, the watch). The
    same shape as ``reader_eye.run``: on the job's thread, inside the job's
    project's "Keep this project on my own machines", as background work."""
    from src.ai import book_check_job as bcj
    from src.ai import own_machines, task_server
    from src.models import project_kind as pk
    report = Report(scope=scope, pair=list(pair or []))
    with own_machines.for_project(project), task_server.background(), \
            pk.as_manuscript(project, scope):
        try:
            llm = make_llm()
        except Exception as e:
            print(f"[relations] model unavailable: {e}")
            llm = None
        w = bcj.watch(llm, held=held, give_way=give_way, stop=stop)
        if on_model is not None:
            on_model(llm)
        a, b = (list(pair) + ["", ""])[:2]
        shared = together(project, a, b, texts, scope=scope) if ct.offered(project) else []
        report.chapters = [t.chapter_id for t in shared]
        if llm is None:
            report.no_model = True
            return report, w
        halt = lambda: bool(stop() or w.gone)     # noqa: E731
        try:
            from src.ai import model_profile
            try:
                size = model_profile.size(llm)
            except Exception:
                size = "standard"
            chapters = {}
            try:
                from src.ai import readiness as rd
                ms = rd._manuscript(project, scope)
                chapters = {c.id: c for c in getattr(ms, "chapters", None) or []}
            except Exception:
                pass
            total = len(shared)
            for i, t in enumerate(shared):
                if halt():
                    report.complete = False
                    break
                if progress is not None:
                    progress(i, total, t.title)
                ch = chapters.get(t.chapter_id)
                if ch is None or not t.text.strip() or \
                        is_read(project, t.chapter_id, t.text, pair, size):
                    report.skipped += 1
                    continue
                try:
                    entry = read_chapter(llm, project, ch, t.text, a, b, t.index)
                except bcj.GoneError:
                    report.complete = False
                    break
                except Exception as e:
                    if halt():
                        report.complete = False
                        break
                    print(f"[relations] {t.title}: {str(e)[:120]}")
                    report.failed += 1            # that chapter's alone; read next time
                    continue
                if land is not None and not land(t.chapter_id, {"text_hash": text_hash(t.text)}):
                    continue                      # rule 15: changed, or another project
                keep(project, t.chapter_id, entry)
                report.read.append(t.chapter_id)
            else:
                if progress is not None:
                    progress(total, total, "")
        finally:
            bcj.unwatch(llm)
    return report, w
