"""What the Studio's models read from the plot and the other subprojects
(piece B.9; subproject_studios.md, *Bring in ▸ Its plot, and what else
helps*).

The writer, 12 Dec, on what a Studio can bring in: "Its plot" and
"manuscript and other information that could be useful context". Both are
about what the Studio's **writing** models are given when they make cards
from a part (AI fill), rewrite a card, break a card into actions, or work
the slide agent. No second set of ticks and no new control:

**Which subprojects** (:func:`reads`): J.10's ``reads_from``, whose default
rule this module gives three more sources (:func:`install`, through
``subproject_context.add_default_source``): a subproject this Studio links
cards from (B.8), one it copied cards from (B.7), and one its cards' text
comes from (B.4's ``"sources"``). The writer's ticks in **Reads from ▸**
always win; nothing new is stored.

**The block** (:func:`for_card`, :func:`for_part`), each part left out when
empty, in this order:

1. **Adapted from**: the card's part's sources (G.2) in outline: each
   source part's name in its own words and the summary the app keeps for
   it (the story so far, else the digest, else the plan; no model is
   asked); the part whose text the request already holds is not repeated;
2. **the plot**: this subproject's with what it links (J.7,
   ``plot_reading.plot_for(..., marked=True)``) in outline, the events tied
   to the card's part (by its characters and subplots) first; the main
   plot's summary is not repeated (the director's PLOT CONTEXT has it);
3. **the other subprojects**: J.10's ``block`` for :func:`reads`.

The card's own text, characters and settings are already in each request.

**Fitted** (:func:`into`): the reply's room is kept first; the block gets
the tier's amount (``subproject_uses.room``, never more than a quarter of
the model's room) and never more than the request leaves, so a request
that fits without it fits with it and its reply is not lowered. Compact for
a model on this computer.

**Never given:** a private value (J.10's filter, for this subproject and
each one read); a part the spoiler guard holds back (G.12's publish dates:
a part dated after the part being worked on). While a use is on, the card's
own text is held back by the same rule when it is another subproject's
(:func:`card_text`, :func:`checked`).

**Where** (:data:`ON`): AI fill from chapter, a card's rewrite, a card
broken into actions, the slide agent. B.10 measured each with and without
the block and set the table by tier (AI fill on only for a model on this
computer); with a use off each request is byte for byte what it was.
A use that is on names what it gives where the Studio says what a request
does (:func:`shown`). With one subproject the block is empty. No Qt.
"""

from __future__ import annotations

import re
import threading
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from src.ai import context_budget as cb
from src.ai import subproject_context as sc

#: The Studio's uses of the block, by tier ("local": a model on this
#: computer; "server": any other), as B.10 measured them on 16 Dec (the box's
#: critic and fast roles, and Gemma 4): on where the block was no worse on
#: every count (A.53's rule). AI fill on a server was off on 16 Dec (the
#: critic's replies were cut short, asked without the thinking room the app
#: adds); measured again on 17 Dec as the app asks it (B.10 (a)): none cut
#: short, 5 facts kept against 2, so it is on. AI fill on this computer was
#: on by a tie (Gemma 4's replies half unread); measured again on 18 Dec with
#: the mended reader (B.10 (b)): every reply read, 0 facts kept with the block
#: against 1 without, so by the rule it is off. See :data:`DECIDED`.
ON: Dict[str, Any] = {"ai_fill": {"local": False, "server": True},
                      "rewrite": {"local": True, "server": True},
                      "actions": {"local": True, "server": True},
                      "slides": {"local": True, "server": True}}
#: The runs that decided each entry of :data:`ON` (in docs/publishing/tier_runs/).
_RUN = "2026-12-16-studio-context-"
DECIDED: Dict[str, Dict[str, Tuple[str, ...]]] = {
    use: {"local": (_RUN + "gemma-4.json",),
          "server": (_RUN + "box-critic.json", _RUN + "box-fast.json")}
    for use in ("ai_fill", "rewrite", "actions", "slides")}
DECIDED["ai_fill"]["server"] = ("2026-12-17-studio-context-box-critic-as-app.json",
                                _RUN + "box-fast.json")
DECIDED["ai_fill"]["local"] = ("2026-12-18-studio-context-gemma-4-reader.json",)

#: Why a subproject is read by default: the words after its name in Reads
#: from ▸ (``reads_from_ui.WHY_WORDS``).
LINKED_CARDS, COPIED_CARDS, CARD_TEXT = "cards linked", "cards copied", "cards' text"

SOURCES_HEAD = "ADAPTED FROM (what this part is made from, in outline; background only):"
PLOT_HEAD = "THE WHOLE PLOT (in outline, with what it brings in from other subprojects):"
#: The line after the block (J.11 found a bare block led to slips until a
#: line like this was added: ``subproject_uses.BEAT_ASK``).
ASK = ("Background only: where it touches this work, keep to its facts (who is dead stays dead, "
       "what was lost stays lost, a place keeps its name); make nothing of it that the work "
       "itself does not call for.")
SHOWN = "From other subprojects: "
#: Below this many tokens of room, no block is given.
LEAST = 80
_MAIN = "main"
_OPEN = object()


# ── The uses ──────────────────────────────────────────────────────────

def use_on(use: str, llm: Any = None) -> bool:
    """Whether ``use`` reads the block (an entry by tier: ``"local"`` for a
    model on this computer, else ``"server"``)."""
    v = ON.get(use, False)
    if isinstance(v, dict):
        try:
            from src.ai import model_profile
            where = "local" if model_profile.on_device(llm) else "server"
        except Exception:
            where = "server"
        return bool(v.get(where, False))
    return bool(v)


def _scope_here(project: Any, scope: Any) -> Optional[str]:
    if scope is _OPEN:
        return getattr(project, "active_subproject_id", None) or None
    return sc._scope(sc._key(scope))


# ── Which subprojects (three more sources of J.10's defaults) ──────────

_LOCK = threading.Lock()
_CACHE: Dict[str, Tuple[Tuple[int, int, int], Dict[str, Any]]] = {}


def _data(project: Any) -> Dict[str, Any]:
    """``studios.json`` as stored ({} when there is none), read once per
    change on disk. Shared: never changed."""
    from src.data import studio_store
    if project is None or not (getattr(project, "project_path", "") or ""):
        return {}
    p = studio_store.path(project)
    try:
        st = Path(p).stat()
    except (OSError, TypeError):
        return {}
    stamp = (st.st_mtime_ns, st.st_size, st.st_ino)
    with _LOCK:
        hit = _CACHE.get(str(p))
        if hit is not None and hit[0] == stamp:
            return hit[1]
    data = studio_store.load(project)
    with _LOCK:
        _CACHE[str(p)] = (stamp, data)
    return data


def forget_cache() -> None:
    with _LOCK:
        _CACHE.clear()


def _cards_of(project: Any, scope: Any) -> List[Any]:
    """The cards of the Studio ``scope`` shows, read without syncing or
    repointing anything (a reader may be on a worker's thread)."""
    from src.data import studio_links
    key = studio_links.studio_key(project, scope)
    studios = getattr(project, "_studios", None)
    if key != _MAIN and isinstance(studios, dict) and key in studios:
        st = studios[key]
    elif isinstance(studios, dict):
        st = getattr(project, "_shared_studio", None)
    else:
        st = getattr(project, "video_studio", None)
    return list(getattr(st, "scenes", None) or [])


def _linked_cards(project: Any, scope: Any) -> List[str]:
    """The subprojects this Studio links cards from (B.8)."""
    if not _data(project).get("card_links"):
        return []
    from src.data import studio_links
    return studio_links.owners(project, scope)


def _copied_cards(project: Any, scope: Any) -> List[str]:
    """The subprojects this Studio copied cards from (B.7)."""
    copied = _data(project).get("copied")
    if not isinstance(copied, dict) or not copied:
        return []
    out: List[str] = []
    for card in _cards_of(project, scope):
        e = copied.get(getattr(card, "id", ""))
        if isinstance(e, dict):
            k = e.get("scope") if isinstance(e.get("scope"), str) and e.get("scope") else _MAIN
            if k not in out:
                out.append(k)
    return out


def _cards_text(project: Any, scope: Any) -> List[str]:
    """The subprojects this Studio's cards' text comes from (B.4's notes)."""
    notes = _data(project).get("sources")
    if not isinstance(notes, dict) or not notes:
        return []
    from src.data import studio_sources
    out: List[str] = []
    for card in _cards_of(project, scope):
        if getattr(card, "id", "") not in notes:
            continue
        k, ch = studio_sources.part_for(project, card)
        if ch is not None and k and k not in out:
            out.append(k)
    return out


def install() -> None:
    """Give J.10's default rule the Studio's three sources (idempotent)."""
    sc.add_default_source(LINKED_CARDS, _linked_cards)
    sc.add_default_source(COPIED_CARDS, _copied_cards)
    sc.add_default_source(CARD_TEXT, _cards_text)


install()


def reads(project: Any, scope: Any) -> List[Optional[str]]:
    """The subprojects ``scope``'s Studio models are given (None: the
    first): J.10's ``reads_from``, the Studio's defaults among its own."""
    return sc.reads_from(project, scope)


# ── The parts of the block ────────────────────────────────────────────

def _find(project: Any, chapter_id: Any) -> Tuple[Optional[str], Any]:
    if project is None or not chapter_id:
        return None, None
    try:
        scope, ch = project.find_chapter_with_scope(chapter_id)
    except Exception:
        return None, None
    return (sc._key(scope), ch) if ch is not None else (None, None)


def _dates(project: Any, part_id: Optional[str]) -> Dict[str, Tuple[Any, Any]]:
    if not part_id:
        return {}
    try:
        from src.ai import spoiler_guard
        return spoiler_guard.dates(project)
    except Exception:
        return {}


def _summary(project: Any, key: str, ch: Any, stories: Any) -> str:
    """The summary kept for one part (J.10's rule: the story so far, else
    the digest made from its text as it is now, else the plan)."""
    try:
        from src.ai import chapter_digest
        digests = chapter_digest.Digests(project, sc._scope(key), [ch],
                                         {ch.id: getattr(ch, "content", "") or ""})
    except Exception:
        digests = None
    try:
        return sc._part_summary(project, key, ch, stories, digests)
    except Exception:
        return ""


def _part_name(project: Any, key: str, ch: Any) -> str:
    """"Chapter 2, Ash Road (Night Shift)": in its own subproject's words."""
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, sc._scope(key)):
            word = pk.word(project, "chapter")
    except Exception:
        word = "part"
    return f"{word.capitalize()} {getattr(ch, 'number', '')}, {sc._s(ch.title)} " \
           f"({sc.name_of(project, key)})"


def _source_lines(project: Any, own: Any, read: Any, dates: Dict, part_id: Optional[str],
                  compact: bool, stories: Any) -> Tuple[List[str], List[str]]:
    """The Adapted from lines, and the subprojects they come from."""
    if own is None:
        return [], []
    try:
        from src.data import adapted_from
        links = adapted_from.sources(project, own.id)
    except Exception:
        return [], []
    lines: List[str] = []
    names: List[str] = []
    for link in links:
        key, ch = _find(project, link.source)
        if ch is None or ch is read or sc._held_back(dates, part_id, ch.id):
            continue
        text = _summary(project, key, ch, stories)
        name = _part_name(project, key, ch)
        if text:
            lines.append(f"- {name}: {sc._first(text) if compact else text}")
        else:
            lines.append(f"- {name}")
        who = sc.name_of(project, key)
        if who not in names:
            names.append(who)
    return lines, names


def _tied(parts: Sequence[Any]) -> Tuple[set, set]:
    """The characters and subplots the card's parts name."""
    people, subplots = set(), set()
    for ch in parts:
        planning = getattr(ch, "planning", None)
        if planning is None:
            continue
        people |= {sc._s(n).lower() for n in (getattr(planning, "characters_featured", None)
                                              or []) if sc._s(n)}
        people |= {sc._s(getattr(planning, "pov_character", "")).lower()} - {""}
        subplots |= {getattr(n, "subplot_id", "") for n in (getattr(planning, "subplot_notes",
                                                                    None) or [])} - {""}
    return people, subplots


def _plot_lines(project: Any, scope: Optional[str], parts: Sequence[Any],
                compact: bool) -> Tuple[List[str], List[str]]:
    """The whole plot in outline (the tied events first), and the owners of
    what it links."""
    from src.data import plot_links
    from src.models import plot_reading
    try:
        plot = plot_reading.plot_for(project, scope, marked=True)
    except Exception:
        return [], []
    if plot is None:
        return [], []
    fp = getattr(plot, "freytag_pyramid", None)
    events = list(getattr(fp, "events", None) or [])
    people, subs = _tied(parts)

    def tied(e: Any) -> bool:
        return bool({sc._s(n).lower() for n in (getattr(e, "related_characters", None) or [])}
                    & people) or bool(set(getattr(e, "related_subplots", None) or []) & subs)
    order = {id(e): i for i, e in enumerate(events)}
    events.sort(key=lambda e: (not tied(e), getattr(e, "act", 1) or 1,
                               getattr(e, "sort_order", 0) or 0, order[id(e)]))
    subplots = list(getattr(plot, "subplots", None) or [])
    promises = list(getattr(plot, "promises", None) or [])
    owners: List[str] = []
    for item in events + subplots + promises:
        o = plot_links.owner_of(item)
        if o is not None:
            name = sc.name_of(project, o)
            if name not in owners:
                owners.append(name)
    lines: List[str] = []
    if events:
        lines.append("Events (those this part touches first):" if any(tied(e) for e in events)
                     else "Events:")
        for e in events:
            desc, out = sc._s(getattr(e, "description", "")), sc._s(getattr(e, "outcome", ""))
            if compact:
                lines.append(f"- {sc._s(e.title)}" + (f": {sc._end(sc._first(out))}" if out else ""))
                continue
            line = f"- Act {int(getattr(e, 'act', 1) or 1)}, {sc._s(e.title)}"
            if desc:
                line += f": {sc._end(desc)}"
            if out:
                line += f" Outcome: {sc._end(out)}"
            lines.append(line)
    if subplots and not compact:
        lines.append("Subplots:")
        for sp in subplots:
            desc = sc._s(getattr(sp, "description", ""))
            status = sc._s(getattr(sp, "status", "")) or "active"
            lines.append(f"- {sc._s(sp.title)} ({status})" + (f": {sc._end(desc)}" if desc else ""))
    if promises and not compact:
        lines.append("Promises:")
        for p in promises:
            desc = sc._s(getattr(p, "description", ""))
            kind = sc._s(getattr(p, "promise_type", ""))
            lines.append("- " + (f"[{kind}] " if kind else "") + sc._s(p.title)
                         + (f": {sc._end(desc)}" if desc else ""))
    return lines, owners


# ── The block ─────────────────────────────────────────────────────────

class Built:
    """The block's text and what it names (for :func:`shown`)."""

    def __init__(self) -> None:
        self.text = ""
        self.names: List[Tuple[str, List[str]]] = []
        self.left_out: List[str] = []

    def name(self, who: str, what: str) -> None:
        for n, whats in self.names:
            if n == who:
                if what not in whats:
                    whats.append(what)
                return
        self.names.append((who, [what]))


def _lines_within(head: str, lines: List[str], room: int, llm: Any) -> Tuple[str, bool]:
    """The part's head and as many whole lines as ``room`` holds ("" when
    not even one fits); and whether lines were left out."""
    keep = list(lines)
    while keep:
        text = "\n".join([head] + keep)
        if cb.count(llm, text) <= room:
            return text, len(keep) < len(lines)
        keep.pop()
    return "", bool(lines)


def _plot_names(text: str) -> bool:
    return bool(re.search(r"^(Plot:|Act \d+:|Events:|Subplots:|Promises:)", text, re.M))


def _summary_names(text: str) -> bool:
    heads = [l for l in text.split("\n")[1:] if l.endswith(":") and not l.startswith("- ")]
    return any(not re.match(r"^(Plot:|Act \d+:|Events:|Subplots:|Promises:)$", h) for h in heads)


def build(project: Any, scope: Any, *, card: Any = None, chapter: Any = None, llm: Any = None,
          room_tokens: Optional[int] = None, tier: Optional[str] = None) -> Built:
    """The block for a card (or, for AI fill, a part with no card yet)
    within ``room_tokens`` (None: no limit). Empty with one subproject.
    Asks no model and changes nothing."""
    out = Built()
    if project is None or not sc.several(project):
        return out
    try:
        return _build(project, _scope_here(project, scope), card, chapter, llm, room_tokens,
                      tier, out)
    except Exception as e:                                   # a request never breaks on it
        print(f"[studio context] {e}")
        return Built()


def _build(project: Any, scope: Optional[str], card: Any, chapter: Any, llm: Any,
           room_tokens: Optional[int], tier: Optional[str], out: Built) -> Built:
    from src.ai import privacy, story_so_far
    if tier is None:
        try:
            from src.ai import model_tier
            tier = model_tier.tier_of(llm) if llm is not None else "mid"
        except Exception:
            tier = "mid"
    compact = sc._compact(llm, tier)
    if card is not None:
        _k, own = _find(project, getattr(card, "chapter_id", None))
        try:
            from src.data import studio_sources
            read = studio_sources.part_for(project, card)[1]
        except Exception:
            read = own
    else:
        own = read = chapter
    worked = own if own is not None else read
    part_id = getattr(worked, "id", None)
    dates = _dates(project, part_id)
    me = sc._key(scope)
    keys = [sc._key(r) for r in reads(project, scope)]
    private = sc._private(project, [me] + keys)

    def scrub(text: str) -> str:
        return privacy.redact(text, private) if private else text
    try:
        stories = story_so_far.store_for(project)
    except Exception:
        stories = None

    src_lines, src_names = _source_lines(project, own, read, dates, part_id, compact, stories)
    plot_lines, plot_owners = _plot_lines(project, scope, [p for p in (own, read) if p is not None],
                                          compact)
    src_lines = [scrub(l) for l in src_lines]
    plot_lines = [scrub(l) for l in plot_lines]
    limit = int(room_tokens or 0)
    texts: List[str] = []
    joiner = "\n\n"
    left = limit
    for head, lines, label in ((SOURCES_HEAD, src_lines, "Adapted from"),
                               (PLOT_HEAD, plot_lines, "the plot")):
        if not lines:
            continue
        if limit > 0:
            text, cut = _lines_within(head, lines, left - (cb.count(llm, joiner) if texts else 0),
                                      llm)
            if cut:
                out.left_out.append(f"{label} (shortened)" if text else label)
        else:
            text = "\n".join([head] + lines)
        if text:
            if limit > 0:
                left -= cb.count(llm, text) + (cb.count(llm, joiner) if texts else 0)
            texts.append(text)
            if label == "Adapted from":
                for n in src_names:
                    out.name(n, "summary")
            else:
                for n in plot_owners:
                    out.name(n, "plot")
    if keys:
        room = None
        if limit > 0:
            room = left - (cb.count(llm, joiner) if texts else 0)
        if room is None or room >= LEAST:
            got = sc.block(project, scope, llm=llm, room_tokens=room, tier=tier, part_id=part_id,
                           reads=[sc._scope(k) for k in keys])
            out.left_out += list(got.left_out)
            if got.text:
                texts.append(got.text)
                for p in got.parts:
                    if p.rank == cb.NEVER or not p.text or p.name == "timeline":
                        continue
                    if _plot_names(p.text):
                        out.name(p.name, "plot")
                    if _summary_names(p.text):
                        out.name(p.name, "summary")
        else:
            out.left_out += [sc.name_of(project, k) for k in keys]
    out.text = joiner.join(texts)
    return out


def for_card(project: Any, scope: Any, card: Any, *, llm: Any = None,
             room_tokens: Optional[int] = None) -> str:
    """The block for a card's request (rewrite, actions; a deck for the
    slide agent): "" when there is nothing to give."""
    return build(project, scope, card=card, llm=llm, room_tokens=room_tokens).text


def for_part(project: Any, scope: Any, chapter: Any, *, llm: Any = None,
             room_tokens: Optional[int] = None) -> str:
    """The same for AI fill, which has a part and no card yet."""
    return build(project, scope, chapter=chapter, llm=llm, room_tokens=room_tokens).text


# ── Into a request ────────────────────────────────────────────────────

def room_for(llm: Any, text: str, other: str, max_tokens: int) -> int:
    """Tokens the block may take in a request of ``text`` and ``other``
    (its prompt and system prompt) with a reply of ``max_tokens``: the
    tier's amount, never more than the request leaves."""
    from src.ai import subproject_uses
    reply = int(max_tokens or 0)
    cap = cb._output_cap(llm)
    if cap and reply > cap:
        reply = cap
    try:
        from src.ai import model_tier
        tier = model_tier.tier_of(llm)
    except Exception:
        tier = "mid"
    amount = subproject_uses.room(llm, tier, reply)
    free = (cb.room(llm, reply) - cb.count_messages(llm, text, other)
            - cb.count(llm, ASK) - 2 * cb.PER_MESSAGE)
    return max(0, min(amount, free))


def into(use: str, text: str, other: Optional[str] = None, *, project: Any, scope: Any = _OPEN,
         card: Any = None, chapter: Any = None, llm: Any = None, max_tokens: int = 0,
         before: str = "") -> str:
    """``text`` (a request's prompt, or the slide agent's system prompt) with
    the block and :data:`ASK` put before ``before`` (at the end when it is
    not there), when ``use`` is on for ``llm`` and there is something to
    give that fits. ``text`` itself otherwise, byte for byte."""
    if not use_on(use, llm) or project is None or not sc.several(project):
        return text
    try:
        room = room_for(llm, text, other or "", max_tokens)
        if room < LEAST:
            return text
        got = build(project, scope, card=card, chapter=chapter, llm=llm, room_tokens=room)
        if not got.text:
            return text
        insert = got.text + "\n" + ASK
        at = text.find(before) if before else -1
        new = (text[:at] + insert + "\n\n" + text[at:]) if at >= 0 \
            else (text.rstrip() + "\n\n" + insert)
        reply = int(max_tokens or 0)
        if cb.count_messages(llm, new, other) > cb.room(llm, reply) >= \
                cb.count_messages(llm, text, other):
            return text                                     # never what made it not fit
        return new
    except Exception as e:                                  # a request never breaks on it
        print(f"[studio context] {use}: {e}")
        return text


def holds_back(project: Any, card: Any, part: Any) -> bool:
    """G.12 for a card's own text: ``part`` is another subproject's than the
    card's own part, and comes out after it."""
    if project is None or card is None or part is None:
        return False
    k_own, own = _find(project, getattr(card, "chapter_id", None))
    if own is None or part is own:
        return False
    k_part, _p = _find(project, getattr(part, "id", None))
    if k_part == k_own:
        return False
    return sc._held_back(_dates(project, own.id), own.id, part.id)


def checked(use: str, project: Any, card: Any, part: Any, llm: Any = None) -> Any:
    """The part a card's request reads, or None while ``use`` is on and the
    spoiler guard holds it back (:func:`holds_back`). ``part`` itself when
    the use is off."""
    if not use_on(use, llm):
        return part
    return None if holds_back(project, card, part) else part


def card_text(use: str, project: Any, card: Any, text: str, llm: Any = None) -> str:
    """A card's text for ``use``: "" while the use is on and the part it
    reads is held back; ``text`` itself otherwise."""
    if not use_on(use, llm) or project is None or not text:
        return text
    try:
        from src.data import studio_sources
        part = studio_sources.part_for(project, card)[1]
    except Exception:
        return text
    if part is not None and (getattr(part, "content", "") or "") == text \
            and holds_back(project, card, part):
        return ""
    return text


# ── Shown as what it is ───────────────────────────────────────────────

def shown(use: str, project: Any, scope: Any = _OPEN, *, card: Any = None, chapter: Any = None,
          llm: Any = None) -> str:
    """"From other subprojects: The Storm (plot), Night Shift (summary)"
    while ``use`` is on and gives something; "" otherwise."""
    if not use_on(use, llm) or project is None or not sc.several(project):
        return ""
    got = build(project, scope, card=card, chapter=chapter, llm=llm)
    if not got.names:
        return ""
    return SHOWN + ", ".join(f"{n} ({', '.join(w)})" for n, w in got.names)


def tip(widget: Any, use: str, project: Any, **kw: Any) -> None:
    """A control's tooltip ends with :func:`shown` (nothing while off)."""
    try:
        line = shown(use, project, **kw)
        if line and widget is not None:
            widget.setToolTip((widget.toolTip() or "") + "\n\n" + line)
    except Exception as e:
        print(f"[studio context] tip: {e}")


def say(label: Any, use: str, project: Any, **kw: Any) -> None:
    """A status line ends with :func:`shown` (nothing while off)."""
    try:
        line = shown(use, project, **kw)
        if line and label is not None:
            label.setText(((label.text() or "") + " · " + line).lstrip(" ·"))
    except Exception as e:
        print(f"[studio context] status: {e}")


# ── The slide agent ───────────────────────────────────────────────────

class SlidesBackground:
    """What the slide agent's panel calls once its model is known: the
    system prompt with the block for the deck's part (``into``), and the
    line for its status."""

    def __init__(self, project: Any, scope: Any, deck: Any) -> None:
        self.project, self.scope, self.deck = project, scope, deck

    def __call__(self, llm: Any, system: str, prompt: str) -> str:
        return into("slides", system, prompt, project=self.project, scope=self.scope,
                    card=self.deck, llm=llm, max_tokens=1200, before="CURRENT DECK STATE:")

    def line(self) -> str:
        return shown("slides", self.project, self.scope, card=self.deck)


def attach_slides(dialog: Any, project: Any, deck: Any) -> None:
    """The Studio's call line: the slide editor's assistant reads the
    Studio's background through :class:`SlidesBackground`."""
    try:
        panel = getattr(dialog, "_agent_panel", None)
        if panel is not None and project is not None and hasattr(panel, "set_background"):
            panel.set_background(SlidesBackground(
                project, getattr(project, "active_subproject_id", None) or None, deck))
    except Exception as e:
        print(f"[studio context] slides: {e}")
