"""Ideas for a chapter and for the story (piece A.22, 4 Dec).

The chat is asked to bring something to the chapter, not only to take
dictation. It offers ideas twice, and asks first ("Would you like some
ideas for this chapter?"); a writer who says no is not asked again in the
session (``Session.ideas_declined``) and can ask at any time
(:func:`wants_ideas`).

* :func:`for_chapter` (Plot model): three to five ideas on a large model,
  two or three on a small, each of a different kind (:data:`KINDS`).
  With no model the chat says they need one.
* :func:`for_story`: up to three, each from something the app has found
  with no model (:func:`story_findings`: a subplot gone quiet, a person
  who has dropped out, a setup nothing has paid, a tension no recent
  chapter has touched, a theme the last chapters have not touched). A
  model, when there is one, words what could be done about each; with
  none they are shown as findings.

**Fit to offer** (:func:`fit`, code, before the writer sees an idea; one
that fails is dropped and not replaced by a guess): it names what it
rests on and that thing is in the brief; it is new to the story (earlier
chapters' plans, ticked beats, the facts, the ideas already offered); it
is not a worn device (:data:`WORN`) the project does not already use; it
contradicts no page and sees no one dead; it does not spend what the plot
keeps for later; it says what it serves; a name it brings that the
project does not hold is listed under "this would add".

Taking an idea (:func:`take`) marks it taken in the session and the
outline must use it (``draft_engine.check_outline``). An idea not taken is
kept only so it is not offered again, and never reaches the outline's
request (:func:`taken`).
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

#: The kinds a chapter idea is one of, and how the prompt names them.
KINDS = {
    "complication": "a complication on the way to the payoff",
    "staging": "a way to stage the payoff moment",
    "image": "an image or object that carries the chapter's meaning",
    "unused": "a use for a person or place the project holds and this chapter has not used",
    "reversal": "a reversal of what the reader expects from the chapters before",
    "subtext": "a line of subtext (what a person will not say)",
    "order": "a change to the order of telling",
}


def _said(project: Any, text: str) -> str:
    """S.15: the app's own ``text`` in the kind's words (a Novel's, and any
    with ``kind_drafting`` off, unchanged)."""
    from src.ai import prompt_standard
    return prompt_standard.words(project, text, switch="kind_drafting")


#: How many chapter ideas a tier is asked for.
COUNT = {"small": 3, "mid": 4, "large": 5, "frontier": 5}

#: Worn devices: (label, pattern). An idea matching one is dropped unless
#: the project already uses the device (its plot, plans or text say so).
WORN: Dict[str, Tuple[str, str]] = {
    "dream": ("it was all a dream",
              r"\b(?:(?:all|only|just)\s+(?:been\s+)?a\s+dream|wakes?\s+(?:up\s+)?(?:to\s+find|and\s+it\s+was)|"
              r"turns?\s+out\s+to\s+(?:have\s+been|be)\s+a\s+dream)\b"),
    "overheard": ("the overheard conversation",
                  r"\b(?:overhears?|overheard|eavesdrop\w*|listens?\s+at\s+the\s+door)\b"),
    "letter": ("the convenient letter",
               r"\b(?:finds?|found|discovers?|discovered|comes?\s+across)\s+(?:a|an|the)\s+"
               r"(?:\w+\s+){0,2}(?:letter|diary|journal|note)\b"),
    "mirror": ("the mirror description",
               r"\b(?:looks?|looking|gazes?|stares?|studies)\s+(?:at\s+)?(?:\w+\s+){0,2}"
               r"(?:in|into)\s+(?:a|the)\s+(?:\w+\s+)?mirror\b|\breflection\b.{0,40}\b(?:hair|eyes|face)\b"),
    "twin": ("a twin", r"\b(?:twin|identical\s+(?:brother|sister))\b"),
    "amnesia": ("amnesia", r"\b(?:amnesia|loses?\s+(?:his|her|their)\s+memory|can'?t\s+remember\s+who)\b"),
    "misunderstanding": ("the fight a word would have ended",
                         r"\b(?:misunderstanding|misunderstands|mistakes?\s+\w+\s+for|"
                         r"jumps?\s+to\s+(?:the\s+)?(?:wrong\s+)?conclusions?)\b"),
}

NEW_BELOW = 0.55            # similarity to something the story has done: dropped at or above
OVERLAP_SAME = 0.6          # share of an idea's words an earlier line holds: dropped at or above
RESTS_ON = 0.5              # share of what it rests on the brief must hold
_ASK = re.compile(r"(?i)\b(?:give\s+me\s+(?:some\s+)?ideas|any\s+ideas|(?:some|more)\s+ideas|"
                  r"ideas\s+(?:for|please)|suggest\s+(?:something|some\s+ideas)|"
                  r"more\s+like\s+(?:the\s+)?\w+)\b")
_ORD = {"last": -1, "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "one": 1,
        "two": 2, "three": 3, "four": 4, "five": 5}       # "the last one": "last" before "one"


@dataclass
class Idea:
    text: str
    kind: str = ""                     # one of KINDS, or "story"
    rests_on: str = ""
    serves: str = ""                   # the payoff, or the thread it moves
    adds: List[str] = field(default_factory=list)    # "this would add:"
    scope: str = "chapter"             # chapter | story
    finding: str = ""                  # a story idea: what the app found
    taken: bool = False
    how: str = ""                      # the writer's words when they took it

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Offer:
    ideas: List[Idea]
    dropped: List[Tuple[Idea, str]] = field(default_factory=list)   # (idea, why)
    said: str = ""                     # a line for the writer when there is nothing to show
    scope: str = "chapter"

    def words(self, word: str = "chapter") -> str:
        """The numbered list with what each rests on and would add, and the links."""
        if not self.ideas:
            return self.said
        head = (f"Ideas for this {word} (mine, to take or leave):" if self.scope == "chapter"
                else "From the story so far (what the app found, and what could be done):")
        lines = [head]
        for i, idea in enumerate(self.ideas, 1):
            body = idea.text if self.scope == "chapter" or not idea.finding else (
                f"{idea.finding}" + (f" {idea.text}" if idea.text != idea.finding else ""))
            lines.append(f"{i}. {body}")
            bits = []
            if idea.rests_on:
                bits.append(f"rests on {idea.rests_on}")
            if idea.serves:
                bits.append(f"serves {idea.serves}")
            if bits:
                lines.append("   " + "; ".join(bits) + ".")
            if idea.adds:
                lines.append("   This would add: " + ", ".join(idea.adds) + ".")
        links = " · ".join([f"Use {i}" for i in range(1, len(self.ideas) + 1)]
                           + ["None of these", "More"])
        return "\n".join(lines + ["", links])


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _sim(a: str, b: str) -> float:
    from src.ai.rewrite_quality import similarity
    return similarity(a, b)


def _overlap(a: str, b: str) -> float:
    from src.ai.rewrite_quality import content_words
    wa, wb = content_words(a), content_words(b)
    return len(wa & wb) / len(wa) if len(wa) >= 2 else 0.0


# ── Asking ──────────────────────────────────────────────────────────────

def wants_ideas(text: str) -> bool:
    """The writer asks for ideas, in words ("give me ideas", "more like the second")."""
    return bool(_ASK.search(text or ""))


def may_offer(session: Any) -> bool:
    """Whether the chat may ask "Would you like some ideas?": not after a no."""
    return not getattr(session, "ideas_declined", False)


def decline(session: Any) -> None:
    session.ideas_declined = True


def ask_line(word: str = "chapter") -> str:
    return f"Would you like some ideas for this {word}?"


# ── What makes an idea fit ─────────────────────────────────────────────

def _brief_text(brief: Any) -> str:
    try:
        return brief.as_prompt(40000)
    except Exception:
        return ""


def _brief_parts(brief: Any, room_chars: int) -> List[Any]:
    """X.9: the brief's parts, each within its share of ``room_chars``."""
    try:
        return list(brief.as_parts(None, room_chars))
    except Exception:
        from src.ai import context_budget as cb
        text = _brief_text(brief)[:room_chars]
        return [cb.Part("brief", text, cb.KNOWN, "the brief", keep="start")] if text else []


def _story_text(project: Any) -> str:
    """What the project already uses: plot, plans and chapter text (for WORN)."""
    sp = getattr(project, "story_planning", None)
    bits = [_s(getattr(sp, "main_plot", ""))]
    fp = getattr(sp, "freytag_pyramid", None)
    for e in getattr(fp, "events", None) or []:
        bits.append(_s(f"{e.title}. {e.description} {e.outcome}"))
    for ch in getattr(getattr(project, "manuscript", None), "chapters", None) or []:
        pl = getattr(ch, "planning", None)
        bits.append(_s(getattr(pl, "description", "")))
        bits += [_s(f"{e.text} {e.description}") for e in getattr(pl, "events", None) or []]
        bits.append(getattr(ch, "content", "") or "")
    return "\n".join(bits)


def worn(text: str, project: Any = None) -> str:
    """The worn device ``text`` matches that the project does not already use, or ""."""
    used = None
    for key, (label, rx) in WORN.items():
        if re.search(rx, text or "", re.I):
            if used is None:
                used = _story_text(project) if project is not None else ""
            if not re.search(rx, used, re.I):
                return label
    return ""


def _known_names(brief: Any) -> List[str]:
    names: List[str] = []
    project = getattr(brief, "project", None)
    for c in getattr(project, "characters", None) or []:
        names.append(_s(getattr(c, "name", "")))
        names += [_s(a) for a in getattr(c, "aliases", None) or []]
    wb = getattr(project, "worldbuilding", None)
    for p in getattr(wb, "places", None) or []:
        names.append(_s(getattr(p, "name", "")))
    names += list(getattr(brief, "named_people", None) or [])
    names += list(getattr(brief, "named_places", None) or [])
    return [n for n in names if n]


_CAP = re.compile(r"(?<![.!?]\s)(?<!^)\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)")
_COMMON = {"I", "The", "A", "An", "He", "She", "They", "It", "His", "Her", "Their", "When",
           "Then", "What", "Who", "Mr", "Mrs", "Miss", "Dr", "Captain", "Chapter", "Use", "One",
           "Two", "Three", "In", "On", "At", "As", "But", "And", "Or", "If", "This", "That"}


def _new_names(text: str, brief: Any, also: Sequence[str] = ()) -> List[str]:
    """Names in ``text`` that the project and ``also`` (the writer's words) do not hold."""
    known = " ".join(_known_names(brief) + list(also)).lower()
    out = []
    for m in _CAP.finditer(text or ""):
        name = m.group(1)
        parts = [w for w in name.split() if w not in _COMMON]
        if not parts:
            continue
        if any(w.lower() in known for w in parts):
            continue
        name = " ".join(parts)
        if name not in out:
            out.append(name)
    return out


def _earlier(brief: Any) -> List[str]:
    """Lines the story has done: earlier plans, ticked beats, the facts."""
    from src.ai.draft_payoff import _earlier_lines
    out = [line for _label, line in _earlier_lines(brief)]
    for f in getattr(brief, "facts", None) or []:
        out.append(_s(f.get("text") or f.get("fact") or " ".join(
            str(v) for v in f.values() if isinstance(v, str))))
    return [x for x in out if x]


def fit(idea: Idea, brief: Any, offered: Sequence[str] = (), *,
        writer_words: Sequence[str] = ()) -> str:
    """Why ``idea`` may not be offered, or "" when it may. Adds to
    ``idea.adds`` any name the project does not hold."""
    text = _s(idea.text)
    if not text:
        return "it is empty"
    project = getattr(brief, "project", None)
    # It rests on the project.
    rests = _s(idea.rests_on)
    if not rests:
        return "it rests on nothing"
    if idea.scope == "chapter":
        held = _brief_text(brief)
        named = [n for n in _known_names(brief) if n.lower() in rests.lower()]
        chap = re.search(r"(?i)\b(?:chapter|part|episode|scene)\s+(\d+)", rests)
        in_brief = (named or _overlap(rests, held) >= RESTS_ON
                    or (chap and int(chap.group(1)) <= getattr(brief, "number", 0)))
        if not in_brief:
            return f"what it rests on (“{rests}”) is not in the project"
    # It is new to the story.
    for line in list(_earlier(brief)) + list(offered):
        if _sim(text, line) >= NEW_BELOW or _overlap(text, line) >= OVERLAP_SAME:
            return f"the story has done this (“{line[:80]}”)"
    # Not a stock turn.
    label = worn(text, project)
    if label:
        return f"it is a worn device ({label})"
    # Contradicts nothing.
    try:
        from src.ai import draft_checks, facts_check
        dead = draft_checks._dead_seen(brief, text)
        if dead:
            return f"{dead[0]} is dead by now"
        if facts_check.page_differs(text, list(getattr(brief, "people", None) or [])):
            return "it differs from a page"
    except Exception:
        pass
    # Spends nothing the plot keeps for later.
    from src.ai.draft_payoff import _later_plot
    for e in _later_plot(brief):
        if _overlap(_s(e.title), text) >= 0.6 or _sim(text, _s(f"{e.title}. {e.description}")) >= 0.5:
            return f"it spends what the plot keeps for later (“{e.title}”)"
    # Serves something.
    if not _s(idea.serves):
        return "it does not say what it serves"
    # Invents nothing as if known.
    for name in _new_names(text, brief, writer_words):
        if name not in idea.adds:
            idea.adds.append(name)
    return ""


# ── For the chapter ─────────────────────────────────────────────────────

def _offered(session: Any) -> List[str]:
    return [_s(i.get("text")) for i in getattr(session, "ideas", None) or [] if i.get("text")]


def taken(session: Any) -> List[Dict[str, Any]]:
    """The ideas the writer took: the only ones the outline and prose may use."""
    return [i for i in getattr(session, "ideas", None) or [] if i.get("taken")]


def _keep(session: Any, offer: Offer) -> None:
    if session is None:
        return
    for idea in offer.ideas:
        session.ideas.append(idea.as_dict())


def _parse(raw: str, scope: str) -> List[Idea]:
    from src.ai import tool_registry
    data = tool_registry.loads(raw or "") or {}
    out = []
    for it in data.get("ideas") or []:
        if not isinstance(it, dict):
            continue
        adds = it.get("adds") or it.get("would_add") or []
        if isinstance(adds, str):
            adds = [a.strip() for a in re.split(r"[;,]", adds) if a.strip()]
        out.append(Idea(text=_s(it.get("text") or it.get("idea")), kind=_s(it.get("kind")).lower(),
                        rests_on=_s(it.get("rests_on")), serves=_s(it.get("serves")),
                        adds=[_s(a) for a in adds if _s(a)], scope=scope,
                        finding=_s(it.get("finding"))))
    return out


def for_chapter(llm: Any, brief: Any, session: Any = None, *, tier: str = "mid",
                like: Optional[Idea] = None) -> Offer:
    """Ideas for the brief's chapter, checked by :func:`fit`. ``like``: "more
    like the second"."""
    word = brief.word() if hasattr(brief, "word") else "chapter"
    if llm is None:
        return Offer([], said=f"Ideas for this {word} need a model: choose one for "
                              "Plot in Settings.")
    from src.ai import draft_prompts
    n = COUNT.get(tier, 4)
    offered = _offered(session)
    answers = session.answers_by_key() if session is not None else {}
    payoff = getattr(session, "payoff", None) or {}
    rest = ("THE WRITER'S ANSWERS:\n" + "\n".join(f"{k}: {v}" for k, v in answers.items() if v)
            + ("\n\nTHE PAYOFF:\n" + "\n".join(f"{k}: {v}" for k, v in payoff.items()
                                               if v and k != "agreed") if payoff else "")
            + "\n\nKINDS (one idea of each kind you use, no kind twice):\n"
            + "\n".join(f"{k}: {_said(getattr(brief, 'project', None), v)}"
                        for k, v in KINDS.items())
            + ("\n\nALREADY OFFERED (do not repeat):\n" + "\n".join(offered) if offered else "")
            + (f"\n\nMORE LIKE THIS ONE: {like.text}" if like is not None else "")
            + f"\n\nOffer {n} ideas.")
    from src.ai import context_budget as cb, draft_fit, request_fit
    system = draft_prompts.system("draft.ideas", tier, getattr(brief, "project", None),
                                  task="ideas")
    # X.9: the brief as parts, each kept to its share of the 9,000 characters
    # it had (before, its first 9,000 characters: a long plan left no room
    # for the story so far or the facts); then fitted to the model
    parts = _brief_parts(brief, 9000) + [cb.Part("asked", rest)]
    shaped = request_fit.shape(llm, "draft: ideas for the chapter", draft_fit.ideas_reply(n),
                               parts, system=system, want=1200)
    prompt = shaped.prompt
    try:
        raw = llm.generate_text(prompt, system_prompt=system, temperature=0.8,
                                max_tokens=shaped.max_tokens)
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft ideas] model: {e}")
        return Offer([], said="The model did not answer; no ideas this time.")
    ideas = _parse(raw, "chapter")
    writer_words = [str(v) for v in answers.values() if v]
    kept, dropped, kinds = [], [], set()
    for idea in ideas:
        if idea.kind not in KINDS:
            dropped.append((idea, "it is not one of the kinds"))
            continue
        if idea.kind in kinds and like is None:
            dropped.append((idea, "a second of the same kind"))
            continue
        why = fit(idea, brief, offered + [i.text for i in kept], writer_words=writer_words)
        if why:
            dropped.append((idea, why))
            continue
        kinds.add(idea.kind)
        kept.append(idea)
        if len(kept) >= n:
            break
    offer = Offer(kept, dropped, scope="chapter")
    if not kept:
        offer.said = f"I had no ideas for this {word} that rest on the project and are new to it."
    _keep(session, offer)
    return offer


# ── For the story ──────────────────────────────────────────────────────

@dataclass
class Finding:
    key: str
    words: str                         # "The subplot “…” has not been touched since chapter 4."
    rests_on: str
    serves: str


def _chapters(project: Any) -> List[Any]:
    from src.data.drafted_text import _chapters as chs
    return chs(project)


def _plan_text(ch: Any) -> str:
    pl = getattr(ch, "planning", None)
    if pl is None:
        return ""
    bits = [_s(pl.description)]
    bits += [_s(f"{e.text} {e.description}") for e in pl.events or []]
    bits += [_s(f"{n.title} {n.content}") for n in getattr(pl, "subplot_notes", None) or []]
    bits += list(getattr(pl, "characters_featured", None) or [])
    return " ".join(bits)


def story_findings(project: Any, chapter: Any, *, quiet_for: int = 3) -> List[Finding]:
    """What the app finds in the story up to ``chapter``, with no model."""
    chapters = _chapters(project)
    ids = [c.id for c in chapters]
    at = ids.index(chapter.id) if chapter is not None and chapter.id in ids else len(chapters)
    before = chapters[:at]
    if not before:
        return []
    from src.models import project_kind as pk
    try:
        word = pk.word(project, "chapter")
    except Exception:
        word = "chapter"
    sp = getattr(project, "story_planning", None)
    out: List[Finding] = []
    recent = before[-quiet_for:]

    def touches(ch: Any, words: str) -> bool:
        text = _plan_text(ch) + " " + (getattr(ch, "content", "") or "")[:200000]
        return _overlap(words, text) >= 0.6

    # A subplot gone quiet.
    for sub in getattr(sp, "subplots", None) or []:
        if getattr(sub, "status", "active") != "active":
            continue
        last = None
        for ch in before:
            notes = getattr(getattr(ch, "planning", None), "subplot_notes", None) or []
            if any(getattr(n, "subplot_id", "") == sub.id for n in notes):
                last = ch
        if last is None:
            out.append(Finding(f"subplot:{sub.id}", f"No {word} has touched the subplot "
                               f"“{sub.title}” yet.", f"the subplot “{sub.title}”",
                               f"the subplot “{sub.title}”"))
        elif last not in recent:
            out.append(Finding(f"subplot:{sub.id}", f"The subplot “{sub.title}” has not been "
                               f"touched since {word} {last.number}.",
                               f"the subplot “{sub.title}”", f"the subplot “{sub.title}”"))
    # A person who has dropped out.
    try:
        from src.ai.canon_index import character_name_variants, find_mentions
        chars = list(getattr(project, "characters", None) or [])
        variants = character_name_variants(chars)
        per: Dict[str, List[int]] = {}
        for i, ch in enumerate(before):
            for name, m in find_mentions(getattr(ch, "content", "") or "", variants).items():
                per.setdefault(name, [0] * len(before))[i] = m["count"]
        featured = " ".join(getattr(getattr(chapter, "planning", None), "characters_featured",
                                    None) or [])
        for name, counts in per.items():
            seen = [i for i, n in enumerate(counts) if n]
            if (len(before) >= quiet_for + 2 and sum(counts) >= 8 and len(seen) >= 2
                    and seen[-1] < len(before) - quiet_for + 0 and name not in featured):
                last = before[seen[-1]]
                out.append(Finding(f"person:{name.lower()}", f"{name} has not appeared since "
                                   f"{word} {last.number}.", f"{name}'s page",
                                   f"{name}'s thread"))
    except Exception:
        pass
    # A setup nothing has paid (the stored outlines' setups).
    try:
        from src.ai import chapter_digest
        from src.ai.readiness import Book
        digests = chapter_digest.for_book(Book(project, None, {}))
        current = [(ch, d) for ch, d in digests.current() if ch.id in ids[:at]]
        later_text = {ch.id: " ".join(p.get("what", "") for p in d.get("payoffs", []))
                      for ch, d in current}
        for i, (ch, d) in enumerate(current[:-1]):
            for s in d.get("setups", []):
                what = _s(s.get("what"))
                after = " ".join(later_text[c.id] + " " + (c.content or "")[:50000]
                                 for c, _ in current[i + 1:])
                if what and _overlap(what, after) < 0.5:
                    out.append(Finding(f"setup:{what[:40].lower()}", f"Set up in {word} "
                                       f"{ch.number} and not paid yet: {what}.",
                                       f"{word} {ch.number}", f"the setup “{what}”"))
    except Exception:
        pass
    # A tension no recent chapter has touched.
    for t in getattr(sp, "tensions", None) or []:
        if getattr(t, "current_state", "") in ("resolved",):
            continue
        words = _s(f"{t.title} {' '.join(t.characters_involved or [])} {t.stakes}")
        if words and not any(touches(ch, _s(t.title)) for ch in recent):
            out.append(Finding(f"tension:{t.id}", f"The tension “{t.title}” "
                               f"({t.current_state or 'open'}) is in none of the last "
                               f"{len(recent)} {word}s' plans.", f"the tension “{t.title}”",
                               f"the tension “{t.title}”"))
    # A theme the last chapters have not touched.
    for th in getattr(sp, "themes", None) or []:
        name = _s(th if isinstance(th, str) else (getattr(th, "name", None)
                                                   or getattr(th, "title", None) or th))
        if name and not any(touches(ch, name) for ch in recent):
            out.append(Finding(f"theme:{name.lower()}", f"The theme “{name}” is not in the "
                               f"last {len(recent)} {word}s.", f"the theme “{name}”",
                               f"the theme “{name}”"))
    return out


def for_story(project: Any, chapter: Any, llm: Any = None, session: Any = None, *,
              brief: Any = None, tier: str = "mid", most: int = 3) -> Offer:
    """Up to ``most`` story ideas, each from a finding. With no model the
    findings are shown as they are."""
    found = [f for f in story_findings(project, chapter)
             if f.words not in _offered(session) and f.key not in {
                 i.get("finding_key") for i in getattr(session, "ideas", None) or []}]
    found = found[:most]
    if not found:
        return Offer([], said="The story has no quiet thread, dropped person or unpaid setup "
                              "that I can find.", scope="story")
    ideas = [Idea(text=f.words, kind="story", rests_on=f.rests_on, serves=f.serves,
                  scope="story", finding=f.words) for f in found]
    if llm is not None:
        from src.ai import context_budget as cb, draft_fit, draft_prompts, request_fit
        asked = "WHAT THE APP FOUND:\n" + "\n".join(f"{i + 1}. {f.words}"
                                                    for i, f in enumerate(found)) + \
            ("\n\n" + _said(project, "For each, one idea for what could be done about it in or "
                                      "after this chapter.")
             + ' Reply {"ideas": [{"finding": <its number>, "text": "...", "adds": []}]}')
        # X.9: the brief as parts within the 6,000 characters it had (before,
        # its first 6,000), fitted to the model
        parts = (_brief_parts(brief, 6000) if brief is not None else []) + \
            [cb.Part("asked", asked)]
        system = draft_prompts.system("draft.ideas", tier, project, task="ideas")
        shaped = request_fit.shape(llm, "draft: ideas for the story",
                                   draft_fit.ideas_reply(len(found)), parts, system=system,
                                   want=700)
        prompt = shaped.prompt
        try:
            raw = llm.generate_text(prompt, system_prompt=system, temperature=0.7,
                                    max_tokens=shaped.max_tokens)
            from src.ai import tool_registry
            data = tool_registry.loads(raw or "") or {}
            for it in data.get("ideas") or []:
                try:
                    k = int(str(it.get("finding")).strip(" .#")) - 1
                except (TypeError, ValueError, AttributeError):
                    continue
                text = _s(it.get("text"))
                if 0 <= k < len(ideas) and text:
                    trial = Idea(text=text, kind="story", rests_on=ideas[k].rests_on,
                                 serves=ideas[k].serves, scope="story", finding=found[k].words)
                    adds = it.get("adds") or []
                    trial.adds = [_s(a) for a in (adds if isinstance(adds, list) else [adds]) if _s(a)]
                    if brief is None or not fit(trial, brief, _offered(session)):
                        ideas[k] = trial
        except Exception as e:                              # noqa: BLE001
            print(f"[draft ideas] story: {e}")
    offer = Offer(ideas, scope="story")
    if session is not None:
        for idea, f in zip(ideas, found):
            session.ideas.append(dict(idea.as_dict(), finding_key=f.key))
    return offer


# ── Taking one ──────────────────────────────────────────────────────────

def read_choice(text: str, offer: Offer) -> Tuple[str, Optional[int], str]:
    """The writer's answer to an offer: ("use", index, their words),
    ("none", None, ""), ("more", index-or-None, "") or ("", None, "")."""
    t = _s(text)
    low = t.lower()
    if re.match(r"(?i)^(?:none(?:\s+of\s+(?:these|them))?|no(?:\s+thanks?)?|neither|"
                r"not\s+these)\b", low):
        return "none", None, ""
    n = None
    m = re.search(r"\b(\d)\b", low)
    if m:
        n = int(m.group(1))
    else:
        for w, v in _ORD.items():
            if re.search(rf"\b{w}\b", low):
                n = v
                break
    if n is not None:
        n = len(offer.ideas) if n == -1 else n
        if not 1 <= n <= len(offer.ideas):
            n = None
    if re.search(r"(?i)\bmore\b", low):
        return "more", (n - 1) if n else None, ""
    if n is not None:
        rest = re.split(r"(?i)\bbut\b|,", t, maxsplit=1)
        how = re.sub(r"(?i)^(?:but|and)\s+", "", _s(rest[1])) if len(rest) > 1 else ""
        return "use", n - 1, how
    return "", None, ""


def take(session: Any, idea: Idea, how: str = "") -> None:
    """The writer took ``idea``: it becomes an answer, the chat's idea taken
    by the writer, and the outline must use it."""
    idea.taken, idea.how = True, how
    for d in session.ideas:
        if _s(d.get("text")) == _s(idea.text):
            d["taken"], d["how"] = True, how
            break
    else:
        session.ideas.append(idea.as_dict())
    key = f"idea_{sum(1 for d in session.ideas if d.get('taken'))}"
    session.answer(key, "An idea of the chat's, taken by you",
                   idea.text + (f" ({how})" if how else ""), "", saved=False)


def as_note(idea: Idea) -> Dict[str, Any]:
    """A story idea kept as a note in the plot instead (``update_chapter_plan``'s
    ``note``; the caller asks and gives Undo)."""
    return {"note": f"{idea.finding} {idea.text}".strip() if idea.finding != idea.text
            else idea.text}
