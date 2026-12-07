"""What the project knows about one chapter, in one place (piece A.13, 4 Dec).

Before A.13 what a drafting request needed was scattered: the chapter's
plan in ``lookup_chapter`` (which left out the people, places, time,
to-dos and subplot notes), the people's cards, the facts the earlier
chapters established (``who_knows.facts_up_to``), the story so far
(``series_recap``), the writer's decisions (``story_memory``), the plot.
:func:`brief_for` gathers them, with no model, into a :class:`Brief`:

* each part named, so a stage can take only the parts it needs, and
  sized, so ``as_prompt`` fits the model's room;
* **every part redacted** (``privacy.terms``): this is a new block of
  context, which the lookups' redaction never sees;
* a real person's ``secret`` never included (the cards leave it out);
* :meth:`Brief.as_words` is what the chat shows the writer ("What I know
  for chapter 7"), short, with counts.

No Qt. Nothing is written.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

#: The order parts are given to a model, most needed first.
ORDER = ("plan", "people", "places", "before", "so_far", "facts", "story", "decisions",
         "existing", "voice", "genre")
TITLES = {"plan": "THE CHAPTER'S PLAN", "people": "WHO IS IN IT", "places": "WHERE",
          "before": "HOW THE CHAPTER BEFORE ENDS", "so_far": "THE STORY SO FAR",
          "facts": "WHAT THE EARLIER CHAPTERS ESTABLISHED", "story": "THE STORY",
          "decisions": "THE WRITER'S DECISIONS", "existing": "WHAT THIS CHAPTER HOLDS ALREADY",
          "voice": "THE WRITER'S VOICE",
          "genre": "WHAT A READER OF THE GENRE EXPECTS"}       # A.52: cut first
BEFORE_WORDS = 300
MAX_FACTS = 40


@dataclass
class Brief:
    project: Any
    chapter: Any
    scope: Optional[str]
    number: int
    parts: Dict[str, str] = field(default_factory=dict)
    people: List[Any] = field(default_factory=list)          # the featured characters' records
    named_people: List[str] = field(default_factory=list)    # names in the plan with no record
    places: List[Any] = field(default_factory=list)
    named_places: List[str] = field(default_factory=list)
    earlier: List[Any] = field(default_factory=list)         # chapters before, in order
    facts: List[Dict[str, Any]] = field(default_factory=list)
    person: str = ""                                         # measured from the chapters before
    tense: str = ""
    earlier_povs: List[str] = field(default_factory=list)
    private: List[str] = field(default_factory=list)

    @property
    def planning(self) -> Any:
        return getattr(self.chapter, "planning", None)

    def word(self) -> str:
        try:
            from src.models import project_kind as pk
            return pk.word(self.project, "chapter")
        except Exception:
            return "chapter"

    def as_prompt(self, room_chars: int = 24000, only: Optional[Tuple[str, ...]] = None) -> str:
        """The parts as one block, in :data:`ORDER`, each cut to its share of
        ``room_chars`` (a part's unused share goes to the ones after)."""
        names = [n for n in ORDER if self.parts.get(n) and (only is None or n in only)]
        out: List[str] = []
        left = max(1000, int(room_chars))
        if "genre" in names and sum(len(self.parts[n]) + len(TITLES[n]) + 10
                                    for n in names) > left:
            names.remove("genre")                  # A.52: the first part to go
        for i, name in enumerate(names):
            share = left // max(1, len(names) - i)
            text = self.parts[name]
            if len(text) > share:
                text = text[:max(0, share - 1)].rsplit(" ", 1)[0] + "…"
            out.append(f"=== {TITLES[name]} ===\n{text}")
            left -= len(text)
        return "\n\n".join(out)

    def as_words(self) -> str:
        """What the chat tells the writer it knows."""
        pl = self.planning
        beats = len(list(getattr(pl, "events", []) or []))
        bits = [f"{len(self.people) + len(self.named_people)} "
                f"{'person' if len(self.people) + len(self.named_people) == 1 else 'people'}",
                f"{len(self.places) + len(self.named_places)} "
                f"{'place' if len(self.places) + len(self.named_places) == 1 else 'places'}",
                f"{beats} {'beat' if beats == 1 else 'beats'}"]
        if self.facts and self.earlier:
            bits.append(f"{len(self.facts)} facts from {self.word()}s "
                        f"{self.earlier[0].number} to {self.earlier[-1].number}")
        elif self.earlier:
            bits.append(f"{len(self.earlier)} {self.word()}s before it")
        return f"What I know for {self.word()} {self.number}: " + ", ".join(bits) + "."


# ── Gathering ───────────────────────────────────────────────────────────

def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _text_of(project: Any, ch: Any) -> str:
    try:
        from src.ai import adaptation
        return adaptation.text_of(project, ch) or ""
    except Exception:
        return getattr(ch, "content", "") or ""


def _by_name(items: List[Any], name: str) -> Optional[Any]:
    want = _s(name).lower()
    if not want:
        return None
    for it in items:
        if _s(getattr(it, "name", "")).lower() == want:
            return it
    first = want.split()[0]
    hits = [it for it in items if _s(getattr(it, "name", "")).lower().split()[:1] == [first]
            or want in _s(getattr(it, "name", "")).lower()]
    return hits[0] if len(hits) == 1 else None


def _places_of(project: Any) -> List[Any]:
    wb = getattr(project, "worldbuilding", None)
    return list(getattr(wb, "places", []) or [])


def _plan_part(ch: Any) -> str:
    pl = getattr(ch, "planning", None)
    if pl is None:
        return ""
    lines = []
    for label, attr in (("What happens", "description"), ("Whose eyes", "pov_character"),
                        ("When", "timeline_position"), ("Tone", "tone"), ("Voice", "voice"),
                        ("Style", "style"), ("Pacing", "pacing")):
        v = _s(getattr(pl, attr, ""))
        if v:
            lines.append(f"{label}: {v}")
    for label, attr in (("Who is in it", "characters_featured"), ("Where", "locations"),
                        ("Themes", "themes")):
        v = [_s(x) for x in (getattr(pl, attr, None) or []) if _s(x)]
        if v:
            lines.append(f"{label}: " + ", ".join(v))
    events = sorted(list(getattr(pl, "events", []) or []), key=lambda e: getattr(e, "order", 0))
    if events:
        lines.append("Beats:")
        for i, e in enumerate(events, 1):
            mark = "[x]" if getattr(e, "completed", False) else "[ ]"
            stage = f" ({e.stage})" if _s(getattr(e, "stage", "")) else ""
            desc = f": {_s(e.description)}" if _s(getattr(e, "description", "")) else ""
            lines.append(f"  {i}. {mark} {_s(e.text)}{stage}{desc}")
    todos = [t for t in (getattr(pl, "todos", None) or []) if not getattr(t, "completed", False)]
    if todos:
        lines.append("To do: " + "; ".join(_s(t.text) for t in todos))
    try:
        notes = _s(pl.notes_as_text())
    except Exception:
        notes = ""
    if notes:
        lines.append(f"Notes: {notes}")
    try:
        subs = _s(pl.subplots_as_text())
    except Exception:
        subs = ""
    if subs:
        lines.append(f"Threads in this chapter: {subs}")
    return "\n".join(lines)


def _people_part(project: Any, people: List[Any], named: List[str], facts) -> str:
    from src.ai import character_prompts
    lines = []
    for c in people:
        card = character_prompts.card_text(c)
        extra = []
        for label, attr in (("needs", "need"), ("the lie they believe", "lie_they_believe"),
                            ("arc", "character_arc")):
            v = _s(getattr(c, attr, ""))
            if v:
                extra.append(f"{label}: {v}")
        about = [f["fact"] if isinstance(f, dict) and "fact" in f else f.get("text", "")
                 for f in facts if isinstance(f, dict)
                 and _s(c.name).lower().split()[0] in _s(f.get("subject", "") + " "
                                                          + str(f.get("fact", f.get("text", "")))).lower()]
        line = f"- {c.name}: {card}" + (("; " + "; ".join(extra)) if extra else "")
        if about:
            line += "\n  Established: " + " | ".join(_s(a) for a in about[:4] if _s(a))
        lines.append(line)
    for n in named:
        lines.append(f"- {n}: (no page yet)")
    return "\n".join(lines)


def _places_part(places: List[Any], named: List[str]) -> str:
    lines = [f"- {p.name}: {_s(getattr(p, 'description', ''))}" for p in places]
    lines += [f"- {n}: (no record yet)" for n in named]
    return "\n".join(lines)


def _story_part(project: Any, ch: Any) -> str:
    sp = getattr(project, "story_planning", None)
    if sp is None:
        return ""
    lines = []
    if _s(sp.main_plot):
        lines.append(f"Main plot: {_s(sp.main_plot)}")
    fp = getattr(sp, "freytag_pyramid", None)
    for stage in ("exposition", "rising_action", "climax", "falling_action", "resolution"):
        v = _s(getattr(fp, stage, ""))
        if v:
            lines.append(f"{stage.replace('_', ' ').capitalize()}: {v}")
    for ev in sorted(getattr(fp, "events", []) or [], key=lambda e: getattr(e, "sort_order", 0)):
        out = f" → {_s(ev.outcome)}" if _s(getattr(ev, "outcome", "")) else ""
        lines.append(f"Plot event ({ev.stage}): {_s(ev.title)}{out}")
    for s in getattr(sp, "subplots", []) or []:
        if getattr(s, "status", "active") == "active":
            lines.append(f"Open thread: {_s(s.title)}: {_s(s.description)}")
    for p in getattr(sp, "promises", []) or []:
        lines.append(f"Promise to the reader: {_s(p.title)}"
                     + (f": {_s(p.description)}" if _s(p.description) else ""))
    for t in getattr(sp, "tensions", []) or []:
        if getattr(t, "current_state", "") != "resolved":
            lines.append(f"Tension ({t.current_state}): {_s(t.title)}"
                         + (f"; stakes: {_s(t.stakes)}" if _s(t.stakes) else ""))
    themes = [_s(x) for x in getattr(sp, "themes", []) or [] if _s(x)]
    if themes:
        lines.append("Themes: " + ", ".join(themes))
    return "\n".join(lines)


def _measured(texts: List[str]) -> Tuple[str, str]:
    from collections import Counter
    from src.ai import rewrite_quality
    persons, tenses = Counter(), Counter()
    for t in texts:
        if len(t.split()) < 80:
            continue
        p, tn = rewrite_quality.person_and_tense(t)
        if p:
            persons[p] += 1
        if tn:
            tenses[tn] += 1
    return (persons.most_common(1)[0][0] if persons else "",
            tenses.most_common(1)[0][0] if tenses else "")


def brief_for(project: Any, chapter: Any, *, large: bool = False) -> Brief:
    """Everything the project holds for ``chapter``, gathered with no model."""
    scope = None
    try:
        scope, _ = project.find_chapter_with_scope(chapter.id)
    except Exception:
        pass
    try:
        chapters = list(project.get_manuscript_for(scope).chapters)
    except Exception:
        chapters = list(getattr(getattr(project, "manuscript", None), "chapters", []) or [])
    idx = next((i for i, c in enumerate(chapters) if c.id == chapter.id), len(chapters))
    earlier = chapters[:idx]
    b = Brief(project=project, chapter=chapter, scope=scope,
              number=getattr(chapter, "number", idx + 1) or idx + 1, earlier=earlier)
    from src.ai import privacy
    b.private = privacy.terms(project)
    pl = getattr(chapter, "planning", None)
    chars = list(getattr(project, "characters", []) or [])
    for name in (getattr(pl, "characters_featured", None) or []):
        rec = _by_name(chars, name)
        if rec is not None and rec not in b.people:
            b.people.append(rec)
        elif rec is None and _s(name):
            b.named_people.append(_s(name))
    pov = _s(getattr(pl, "pov_character", ""))
    if pov:
        rec = _by_name(chars, pov)
        if rec is not None and rec not in b.people:
            b.people.insert(0, rec)
    places = _places_of(project)
    for name in (getattr(pl, "locations", None) or []):
        rec = _by_name(places, name)
        if rec is not None and rec not in b.places:
            b.places.append(rec)
        elif rec is None and _s(name):
            b.named_places.append(_s(name))
    try:
        from src.ai import who_knows
        b.facts = list(who_knows.facts_up_to(project, chapter))[-MAX_FACTS:]
    except Exception as e:
        print(f"[draft brief] facts not read: {e}")
    texts = [_text_of(project, c) for c in earlier]
    b.person, b.tense = _measured(texts[-4:])
    b.earlier_povs = [_s(getattr(getattr(c, "planning", None), "pov_character", ""))
                      for c in earlier]

    parts: Dict[str, str] = {}
    parts["plan"] = _plan_part(chapter)
    parts["people"] = _people_part(project, b.people, b.named_people, b.facts)
    parts["places"] = _places_part(b.places, b.named_places)
    if earlier:
        last = texts[-1]
        w = last.split()
        parts["before"] = last if large else (("…" if len(w) > BEFORE_WORDS else "")
                                              + " ".join(w[-BEFORE_WORDS:]))
        try:                                   # A.39: kept summaries, fitted to the tier
            from src.ai import story_so_far
            parts["so_far"] = story_so_far.up_to(project, chapter, 12000 if large else 4000)
        except Exception as e:
            print(f"[draft brief] story so far: {e}")
    if b.facts:
        parts["facts"] = "\n".join(
            f"- ({f.get('chapter', '')}) {_s(f.get('fact') or f.get('text') or f.get('quote'))}"
            for f in b.facts)
    parts["story"] = _story_part(project, chapter)
    try:
        from src.ai import story_memory
        dec = story_memory.relevant(project, parts["plan"])
        parts["decisions"] = "\n".join(f"- {_s(getattr(e, 'text', e))}" for e in dec)
    except Exception:
        pass
    own = _text_of(project, chapter)
    if own.strip():
        w = own.split()
        parts["existing"] = (f"{len(w):,} words already. It stops: …" + " ".join(w[-200:]))
    voice = []
    ppro = getattr(project, "prose_profile", None)
    for label, attr in (("Voice", "voice"), ("Tone", "tone"), ("Style", "style")):
        v = _s(getattr(ppro, attr, ""))
        if v:
            voice.append(f"{label}: {v}")
    if b.person or b.tense:
        voice.append(f"The chapters before are told in the {b.person or '?'} person, "
                     f"{b.tense or '?'} tense.")
    parts["voice"] = "\n".join(voice)
    parts["genre"] = genre_part(project, "large" if large else "small")       # A.52
    b.parts = {k: privacy.redact(v, b.private) for k, v in parts.items() if _s(v)}
    return b


def genre_part(project: Any, tier: str, beat: str = "") -> str:
    """A.52: what a reader of the genre expects of the scene (the promise,
    the register line ``beat`` matches, the lines broken on purpose); ""
    with no card."""
    try:
        from src.data import genre_cards
        return genre_cards.for_task(project, "draft", tier, beat=beat)
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft brief] genre: {e}")
        return ""
