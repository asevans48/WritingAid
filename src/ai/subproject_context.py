"""What a model reads from the other subprojects (piece J.10;
subprojects.md, *What a model reads from the other subprojects*).

The writer, 10 Dec: "the sub-project plots should also be used as context
when useful", and, asked which subprojects a model is given by default,
"Linked ones, others a tick away".

**Which** (:func:`reads_from`). A subproject reads, by default, every
subproject it links a plot from (J.7) and every subproject any of its
parts is Adapted from (G.2), most related first; the writer's ticks in
the sidebar's **Reads from ▸** add others and take defaults away. Only a
difference from the default is stored, in ``<project>.subprojects.json``
under ``"reads"`` (``subproject_store``; no key until a tick is changed)::

    "reads": {"a1b2c3d4": {"on": ["e5f6a7b8"], "off": []}}

A later piece adds a source of defaults with :func:`add_default_source`
(B.9: the Video Studio's), never a second store. A project with one
subproject reads nothing, always.

**What** (:func:`block`). One block of background, built from
``context_budget.Part``s, most related first: a heading line; per read
subproject its name and kind, its plot in outline (the main plot's
summary, the events by act with their outcomes, the subplots, the
promises; never what this subproject already links from it, which comes
with its own plot), and the summaries the app already keeps for its parts
in order (the story so far, else the chapter digest, else the plan); then
the project's timeline events connected to this subproject or a read one
(J.8), once, in date order. Compact for a model on this computer. No
model is asked for anything here: what has no summary kept gives only its
plot and plans.

**Never in it:** a private value (``privacy.terms``, for the open
subproject and for each read one: a source's contact and notes, an
off-the-record name, readers' names, a real person's notes and secret);
a part the spoiler guard holds back for the part being worked on (a part
of another subproject that comes out later, by G.12's publish dates).

**Fitted:** whole subprojects are dropped from the end and named in
``left_out``; a part's summary is never cut mid-sentence.

**Where it is used:** :data:`ON` names the uses; a use reads the block
only while its entry is on. The chat is the first (J.10); J.11 measures
the others. :func:`for_chat` and :func:`chat_search` are the chat's call
lines. No Qt.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from src.ai import context_budget as cb
from src.data import subproject_store as store

KEY = "reads"
MAIN = "main"

#: The uses of the block, and whether each reads it (an entry may also be a
#: dict by tier: {"local": …, "server": …}). Set by J.11's figures, 16 Dec
#: (``scripts/measure_subproject_context.py``; the brief's Outcome): the
#: chat, the Critique's reports and the Plot AI were no worse with it on the
#: box (critic, fast) and on Gemma 4, and better; drafting and the talk
#: about a beat kept more facts but drafted a little further from the voice
#: on Gemma 4 and on the box's fast role, so they stay off (question J.11 (a)).
ON: Dict[str, Any] = {"chat": True, "beat": False, "critique": True, "plot_ai": True}

#: Why a subproject is read: the words after its name in Reads from ▸.
LINKED, ADAPTED, HAND = "linked", "adapted from", "ticked"

HEADING = ("From other subprojects of this project (background: do not treat as part of "
           "the text being worked on)")
TIMELINE_HEAD = "On the project's timeline"
#: The block's share of the chat's tokens at the mid tier (``context_plan``
#: scales it by the tier; never more than a quarter of the model's room).
CHAT_TOKENS = 1500
CHAT_SHARE = 0.25


# ── Keys ──────────────────────────────────────────────────────────────

def _key(scope: Any) -> str:
    return MAIN if scope in (None, "", MAIN) else str(scope)


def _scope(key: str) -> Optional[str]:
    return None if key == MAIN else key


def _keys(project: Any) -> List[str]:
    """Every subproject's key, in the project's order (the first first)."""
    try:
        return [_key(s) for s, _ms in project.iter_manuscripts()]
    except Exception:
        return [MAIN]


def several(project: Any) -> bool:
    return bool(project is not None and getattr(project, "subprojects", None))


def name_of(project: Any, scope: Any) -> str:
    try:
        return project.scope_label(_scope(_key(scope)))
    except Exception:
        return "A subproject"


# ── Defaults ──────────────────────────────────────────────────────────

def _linked(project: Any, scope: Any) -> List[str]:
    """The subprojects ``scope`` links a plot from (a sharing one: the
    first's links, which its plot shows)."""
    from src.data import plot_links
    try:
        keys = [_key(scope)]
        reading = plot_links._reading_key(project, scope)
        if reading not in keys:
            keys.append(reading)
        out: List[str] = []
        for k in keys:
            for entry in plot_links.links(project, _scope(k)):
                f = entry.get("from")
                if isinstance(f, str) and f not in out:
                    out.append(f)
        return out
    except Exception as e:
        print(f"[subproject context] links: {e}")
        return []


def _adapted(project: Any, scope: Any) -> List[str]:
    """The subprojects any part of ``scope`` is Adapted from."""
    from src.data import adapted_from
    try:
        ms = project.get_manuscript_for(_scope(_key(scope)))
        mine = {ch.id for ch in getattr(ms, "chapters", None) or []}
        if not mine:
            return []
        out: List[str] = []
        for link in adapted_from.all_links(project):
            if link.adaptation not in mine:
                continue
            src_scope, _ch = project.find_chapter_with_scope(link.source)
            k = _key(src_scope)
            if k not in out:
                out.append(k)
        return out
    except Exception as e:
        print(f"[subproject context] adapted from: {e}")
        return []


#: (why, function(project, scope) -> keys): each a source of default ticks,
#: in order of how closely it ties two subprojects.
DEFAULT_SOURCES: List[Tuple[str, Callable[[Any, Any], Iterable[str]]]] = [
    (LINKED, _linked), (ADAPTED, _adapted)]


def add_default_source(why: str, fn: Callable[[Any, Any], Iterable[Any]]) -> None:
    """A later piece's source of default ticks (B.9: the Studio's), after
    those already here. The writer's own ticks still win."""
    if not any(w == why and f is fn for w, f in DEFAULT_SOURCES):
        DEFAULT_SOURCES.append((why, fn))


def defaults(project: Any, scope: Any) -> Dict[str, str]:
    """{key: why} of the subprojects ``scope`` reads by default, most
    related first (each once, under its first reason)."""
    if not several(project):
        return {}
    have = set(_keys(project))
    me = _key(scope)
    out: Dict[str, str] = {}
    for why, fn in DEFAULT_SOURCES:
        try:
            found = list(fn(project, scope) or [])
        except Exception as e:
            print(f"[subproject context] defaults ({why}): {e}")
            continue
        for k in found:
            k = _key(k)
            if k != me and k in have and k not in out:
                out[k] = why
    return out


# ── Stored ticks ──────────────────────────────────────────────────────

def _entry(data: Dict[str, Any], key: str) -> Dict[str, List[str]]:
    raw = data.get(KEY)
    e = raw.get(key) if isinstance(raw, dict) else None
    if not isinstance(e, dict):
        return {"on": [], "off": []}
    return {k: [x for x in (e.get(k) if isinstance(e.get(k), list) else [])
                if isinstance(x, str)] for k in ("on", "off")}


def stored(project: Any) -> Optional[Dict[str, Any]]:
    """The whole ``"reads"`` key as stored (None when absent), for Undo."""
    data = store.load(project) if store.can_keep(project) else {}
    return copy.deepcopy(data[KEY]) if isinstance(data.get(KEY), dict) else None


def restore(project: Any, before: Optional[Dict[str, Any]]) -> bool:
    """Undo: the ``"reads"`` key put back as it was (None: absent). Every
    other key is kept."""
    def fn(data):
        if before is None:
            if KEY not in data:
                return False
            data.pop(KEY, None)
        else:
            data[KEY] = copy.deepcopy(before)
    return store.change(project, fn)


def why(project: Any, scope: Any) -> Dict[str, str]:
    """{key: why} for every subproject ``scope`` reads, most related first:
    the defaults not unticked, then those ticked by hand."""
    if not several(project):
        return {}
    have = _keys(project)
    me = _key(scope)
    e = _entry(store.load(project), me)
    out = {k: w for k, w in defaults(project, scope).items() if k not in e["off"]}
    for k in have:                                    # by hand, in the project's order
        if k != me and k in e["on"] and k not in out:
            out[k] = HAND
    return out


def reads_from(project: Any, scope: Any) -> List[Optional[str]]:
    """The subprojects ``scope``'s models are given (None: the first),
    most related first. Nothing for a project with one subproject."""
    return [_scope(k) for k in why(project, scope)]


def set_reads(project: Any, scope: Any, other: Any, on: bool) -> bool:
    """Tick (``on``) or untick ``other`` for ``scope``. Only a difference
    from the default is stored; a tick that changes nothing writes
    nothing. False for an unsaved project or a single subproject."""
    if not several(project) or not store.can_keep(project):
        return False
    me, ok = _key(scope), _key(other)
    if ok == me or ok not in _keys(project):
        return False
    default = ok in defaults(project, scope)

    def fn(data):
        raw = data.get(KEY)
        if raw is not None and not isinstance(raw, dict):
            return False                      # a shape this version does not know: kept
        before = copy.deepcopy(raw)
        reads = raw if isinstance(raw, dict) else {}
        e = reads.get(me) if isinstance(reads.get(me), dict) else {}
        for k in ("on", "off"):
            lst = [x for x in (e.get(k) if isinstance(e.get(k), list) else []) if x != ok]
            e[k] = lst
        if on and not default:
            e["on"].append(ok)
        if not on and default:
            e["off"].append(ok)
        for k in ("on", "off"):
            if not e[k]:
                e.pop(k, None)
        if e:
            reads[me] = e
        else:
            reads.pop(me, None)
        if reads:
            data[KEY] = reads
        else:
            data.pop(KEY, None)
        if copy.deepcopy(data.get(KEY)) == before:
            return False
    return store.change(project, fn)


# ── For the search ────────────────────────────────────────────────────

def search_scopes(project: Any, scope: Any) -> Optional[Set[str]]:
    """The search filter's scopes ("" for the first) for ``scope`` and what
    it reads; None when it reads nothing."""
    reads = reads_from(project, scope)
    if not reads:
        return None
    return {(s or "") for s in [_scope(_key(scope))] + reads}


# ── The block ─────────────────────────────────────────────────────────

def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _first(text: str) -> str:
    m = re.match(r"(.+?[.!?])(?:\s|$)", text)
    return m.group(1) if m else text


def _end(text: str) -> str:
    text = _s(text)
    return text if not text or text[-1] in ".!?…\"”'’)" else text + "."


def _ids_linked(project: Any, scope: Any) -> Set[str]:
    """The ids of every item ``scope``'s plot already holds through a link."""
    from src.data import plot_links
    out: Set[str] = set()
    try:
        for link in plot_links.linked(project, scope):
            for kind in ("events", "subplots", "promises"):
                out |= {str(getattr(x, "id", "")) for x in getattr(link, kind, [])}
    except Exception as e:
        print(f"[subproject context] linked items: {e}")
    return out


def _plot_lines(project: Any, scope: Any, key: str, skip: Set[str], compact: bool) -> List[str]:
    from src.models import plot_reading
    plot = plot_reading.own_plot(project, _scope(key))
    if plot is None or plot is plot_reading.own_plot(project, _scope(_key(scope))):
        return []                              # the plot this subproject has already
    fp = getattr(plot, "freytag_pyramid", None)
    events = [e for e in (getattr(fp, "events", None) or []) if str(e.id) not in skip]
    events.sort(key=lambda e: (getattr(e, "act", 1) or 1, getattr(e, "sort_order", 0) or 0))
    subplots = [s for s in (getattr(plot, "subplots", None) or []) if str(s.id) not in skip]
    promises = [p for p in (getattr(plot, "promises", None) or []) if str(p.id) not in skip]
    lines: List[str] = []
    if compact:
        if events:
            lines.append("Events:")
            for e in events:
                out = _s(getattr(e, "outcome", ""))
                lines.append(f"- {_s(e.title)}" + (f": {_end(_first(out))}" if out else ""))
        return lines
    summary = _s(getattr(plot, "main_plot", ""))
    if summary:
        lines.append(f"Plot: {_end(summary)}")
    acts: Dict[int, List[Any]] = {}
    for e in events:
        acts.setdefault(int(getattr(e, "act", 1) or 1), []).append(e)
    for act in sorted(acts):
        lines.append(f"Act {act}:")
        for e in acts[act]:
            line = f"- {_s(e.title)}"
            desc, out = _s(getattr(e, "description", "")), _s(getattr(e, "outcome", ""))
            if desc:
                line += f": {_end(desc)}"
            if out:
                line += f" Outcome: {_end(out)}"
            lines.append(line)
    if subplots:
        lines.append("Subplots:")
        for sp in subplots:
            desc = _s(getattr(sp, "description", ""))
            status = _s(getattr(sp, "status", "")) or "active"
            lines.append(f"- {_s(sp.title)} ({status})" + (f": {_end(desc)}" if desc else ""))
    if promises:
        lines.append("Promises:")
        for p in promises:
            desc = _s(getattr(p, "description", ""))
            kind = _s(getattr(p, "promise_type", ""))
            lines.append(f"- " + (f"[{kind}] " if kind else "") + _s(p.title)
                         + (f": {_end(desc)}" if desc else ""))
    return lines


def _digest_line(d: Dict[str, Any]) -> str:
    what = [_s(s.get("what")) for s in (d.get("scenes") or []) if isinstance(s, dict)]
    return "; ".join(w for w in what if w)


def _part_summary(project: Any, key: str, ch: Any, stories: Any, digests: Any) -> str:
    """The summary kept for a part: the story so far, else the chapter
    digest, else the plan. Nothing is made."""
    from src.ai import story_so_far as ssf
    e = stories.get(ch.id) if stories is not None else None
    if e is not None and _s(e.summary) and (e.by == ssf.WRITER or not e.stale(ch)):
        return _s(e.summary)
    if digests is not None:
        try:
            d = digests.get(ch)
            line = _digest_line(d) if d else ""
            if line:
                return _end(line)
        except Exception:
            pass
    planning = getattr(ch, "planning", None)
    plan = _s(getattr(planning, "description", "")) or _s(getattr(planning, "outline", ""))
    return f"Planned: {_end(plan)}" if plan else ""


def _held_back(dates: Dict[str, Tuple[Any, Any]], part_id: Optional[str], cid: str) -> bool:
    """G.12: a part of another subproject that comes out after the part
    being worked on is held back from it."""
    if not part_id or part_id not in dates or cid not in dates:
        return False
    return dates[cid][1] > dates[part_id][1]


def _parts_lines(project: Any, key: str, compact: bool, stories: Any, dates: Dict,
                 part_id: Optional[str]) -> List[str]:
    from src.models import project_kind as pk
    ms = project.get_manuscript_for(_scope(key))
    chapters = list(getattr(ms, "chapters", None) or [])
    if not chapters:
        return []
    try:
        from src.ai import chapter_digest
        texts = {ch.id: (getattr(ch, "content", "") or "") for ch in chapters}
        digests = chapter_digest.Digests(project, _scope(key), chapters, texts)
    except Exception:
        digests = None
    with pk.as_manuscript(project, _scope(key)):
        word = pk.word(project, "chapter")
        words = pk.word(project, "chapter", plural=True)
    lines: List[str] = []
    for ch in chapters:
        if _held_back(dates, part_id, ch.id):
            continue
        text = _part_summary(project, key, ch, stories, digests)
        if not text:
            continue
        head = f"{word.capitalize()} {getattr(ch, 'number', '')}, {_s(ch.title)}"
        lines.append(f"- {head}: {_first(text) if compact else text}")
    return ([f"{words.capitalize()}:"] + lines) if lines else []


def _timeline_lines(project: Any, keys: Sequence[str], compact: bool) -> List[str]:
    """The project's timeline events connected to any of ``keys``, once,
    in date order."""
    from src.data import timeline_links as tl
    try:
        events = tl._date_order(tl._events_of(project, None))
    except Exception:
        return []
    found: Dict[int, Dict[str, Any]] = {}
    order = {id(e): i for i, e in enumerate(events)}
    for k in keys:
        try:
            rows = tl.for_model(project, _scope(k))
        except Exception as e:
            print(f"[subproject context] timeline: {e}")
            continue
        for row in rows:
            ev = next((e for e in events if (getattr(e, "name", "") or "") == row["name"]
                       and (getattr(e, "date", "") or "") == row["date"]
                       and (getattr(e, "description", "") or "") == row["description"]), None)
            at = order.get(id(ev), len(events) + len(found)) if ev is not None else \
                len(events) + len(found)
            have = found.get(at)
            if have is None:
                found[at] = dict(row, plot_items=list(row.get("plot_items") or []))
            else:
                for t in row.get("plot_items") or []:
                    if t not in have["plot_items"]:
                        have["plot_items"].append(t)
    if not found:
        return []
    lines = [f"{TIMELINE_HEAD}:"]
    for at in sorted(found):
        r = found[at]
        head = ", ".join(x for x in (_s(r.get("date")), _s(r.get("name"))) if x)
        if compact:
            lines.append(f"- {head}")
            continue
        line = f"- {head}"
        if _s(r.get("description")):
            line += f": {_end(r['description'])}"
        if _s(r.get("consequences")):
            line += f" What it does: {_end(r['consequences'])}"
        if _s(r.get("location")):
            line += f" Where: {_s(r['location'])}."
        if r.get("key_figures"):
            line += f" Who: {', '.join(_s(n) for n in r['key_figures'])}."
        if r.get("plot_items"):
            line += f" In the plot: {'; '.join(_s(t) for t in r['plot_items'])}."
        lines.append(line)
    return lines


def _private(project: Any, keys: Sequence[str]) -> List[str]:
    """Every private value for the open subproject and each read one (a
    true story's are its own kind's), and a real person's."""
    from src.ai import privacy
    from src.models import project_kind as pk
    out: Set[str] = set(privacy.terms(project))
    for k in keys:
        try:
            with pk.as_manuscript(project, _scope(k)):
                out |= set(privacy.terms(project))
        except Exception:
            pass
    try:
        if pk.real_people(project):
            from src.data import guest_sheet
            out |= set(guest_sheet.private_values(project))
    except Exception:
        pass
    return sorted(out, key=len, reverse=True)


def _compact(llm: Any, tier: str) -> bool:
    if llm is not None:
        try:
            from src.ai.chapter_analysis_agent import is_local_llm
            return bool(is_local_llm(llm))
        except Exception:
            return False
    return tier == "small"


def block(project: Any, scope: Any, *, llm: Any = None, room_tokens: Optional[int] = None,
          tier: str = "mid", part_id: Optional[str] = None,
          reads: Optional[Sequence[Any]] = None) -> cb.Fitted:
    """The background block for ``scope`` (``reads``: default
    :func:`reads_from`), within ``room_tokens`` (None or 0: no limit).
    Empty ``text`` when it reads nothing. ``part_id``: the part being
    worked on, for the spoiler guard. ``parts`` holds the heading, one
    part per subproject kept (named by its name) and the timeline;
    ``left_out`` the subprojects dropped for room. Asks no model."""
    empty = cb.Fitted(parts=[], text="")
    if project is None or not several(project):
        return empty
    me = _key(scope)
    keys = [_key(r) for r in (reads_from(project, scope) if reads is None else reads)]
    keys = [k for i, k in enumerate(keys) if k != me and k not in keys[:i]]
    if not keys:
        return empty
    compact = _compact(llm, tier)
    from src.ai import privacy, story_so_far
    try:
        stories = story_so_far.store_for(project)
    except Exception:
        stories = None
    try:
        from src.ai import spoiler_guard
        dates = spoiler_guard.dates(project) if part_id else {}
    except Exception:
        dates = {}
    private = _private(project, [me] + keys)
    skip = _ids_linked(project, scope)
    from src.models import project_kind as pk

    def scrub(text: str) -> str:
        return privacy.redact(text, private) if private else text

    subs: List[cb.Part] = []
    for k in keys:
        try:
            kind = pk.label(pk.kind_of(project, _scope(k)))
        except Exception:
            kind = ""
        name = name_of(project, k)
        lines = [f"{name} ({kind})" if kind else name]
        lines += _plot_lines(project, scope, k, skip, compact)
        lines += _parts_lines(project, k, compact, stories, dates, part_id)
        subs.append(cb.Part(name, scrub("\n".join(lines)), cb.WIDER, name,
                            items=[scrub(l) for l in lines]))
    head = cb.Part("heading", HEADING, cb.NEVER)

    def timeline(kept: Sequence[str]) -> Optional[cb.Part]:
        lines = _timeline_lines(project, [me] + list(kept), compact)
        return cb.Part("timeline", scrub("\n".join(lines)), cb.WIDER, "the project's timeline") \
            if lines else None

    kept = list(keys)
    left: List[str] = []
    tl_part = timeline(kept)
    joiner = "\n\n"

    def parts() -> List[cb.Part]:
        return [head] + subs + ([tl_part] if tl_part is not None else [])

    def used() -> int:
        return cb.count(llm, joiner.join(p.text for p in parts() if p.text))

    limit = int(room_tokens or 0)
    changed = False
    if limit > 0:
        while used() > limit and len(subs) > 1:          # whole subprojects, from the end
            gone = subs.pop()
            kept.pop()
            left.append(gone.name)
            tl_part = timeline(kept)
            changed = True
        if used() > limit and tl_part is not None:
            tl_part = None
            left.append("the project's timeline")
            changed = True
        if used() > limit and subs:                      # the last one, by whole lines
            last = subs[0]
            items = list(last.items or [])
            while len(items) > 1 and used() > limit:
                items.pop()
                last.text = "\n".join(items)
            if len(items) < len(last.items or []):
                left.append(f"{last.name} (shortened)")
            if used() > limit:
                subs.pop()
                left.append(last.name)
            changed = True
    if not subs and tl_part is None:
        out = cb.Fitted(parts=[], text="", changed=changed, left_out=left)
        out.fits = limit <= 0
        return out
    ps = parts()
    text = joiner.join(p.text for p in ps if p.text)
    return cb.Fitted(parts=ps, text=text, changed=changed, left_out=left,
                     tokens=cb.count(llm, text), room=limit)


def sizes(fitted: cb.Fitted, llm: Any = None) -> List[Tuple[str, int]]:
    """(name, tokens) of each subproject in the block, and the timeline."""
    return [(p.label or p.name, cb.count(llm, p.text)) for p in fitted.parts
            if p.rank != cb.NEVER and p.text]


# ── Uses ──────────────────────────────────────────────────────────────

def use_on(use: str, llm: Any = None) -> bool:
    """Whether ``use`` reads the block (for ``llm``'s tier when the entry
    is by tier: ``"local"`` for a model on this computer, else ``"server"``)."""
    v = ON.get(use, False)
    if isinstance(v, dict):
        try:
            from src.ai import model_profile
            where = "local" if model_profile.on_device(llm) else "server"
        except Exception:
            where = "server"
        return bool(v.get(where, False))
    return bool(v)


# ── The chat (J.10's call lines in main_window) ───────────────────────

def _open_scope(project: Any) -> Optional[str]:
    return getattr(project, "active_subproject_id", None) or None


def chat_search(w: Any, mode: str) -> Optional[Set[str]]:
    """The chat's search scopes beyond the open subproject's: what it
    reads (kept on the window as ``_chat_reads`` for ``retrieval.sites``).
    None in Worldbuilding (every manuscript already), with the use off, or
    when nothing is read."""
    try:
        project = getattr(w, "current_project", None)
        reads = None
        if project is not None and mode != "worldbuilding" and use_on("chat"):
            reads = search_scopes(project, _open_scope(project))
        w._chat_reads = reads
        return reads
    except Exception as e:
        print(f"[subproject context] chat search: {e}")
        return None


#: The scope line's words for a project that reads another subproject.
SCOPE_WORDS = {" (a novella in this universe)": " (a subproject of this project)",
               " (main manuscript)": " (the first subproject of this project)"}


def chat_room(mode: str, count: Callable[[int], int]) -> int:
    """Tokens for the block in the chat: the tier's amount (``context_plan``),
    never more than a quarter of the room the chat's model leaves (read
    from Settings without building it)."""
    amount = count(CHAT_TOKENS)
    try:
        from src.ai import context_plan
        task = {"writer": "rephrase", "chapter_focus": "plot"}.get(mode, "general")
        known = cb.task_model_room(task)
        if known is None:
            return amount
        return context_plan.ceiling(known, amount, CHAT_SHARE, 600)
    except Exception:
        return amount


def for_chat(w: Any, context: Dict[str, Any], mode: str, plan: Any = None) -> None:
    """Add the block to the chat's context when the open subproject reads
    another (``subproject_block``, after the project's own material), the
    scope line in a subproject's words, and what was given for the
    preview (``_subprojects_read``). Nothing changes when nothing is read."""
    try:
        project = getattr(w, "current_project", None)
        if project is None or not several(project) or not use_on("chat"):
            return
        scope = _open_scope(project)
        reads = reads_from(project, scope)
        if not reads:
            return
        line = context.get("manuscript_scope")
        if isinstance(line, str):
            for was, now in SCOPE_WORDS.items():
                line = line.replace(was, now, 1)
            context["manuscript_scope"] = line
        tier = getattr(plan, "tier", "mid") or "mid"
        count = getattr(plan, "count", None) or (lambda n: n)
        part_id = None
        try:
            part_id = w.manuscript_editor.current_chapter_editor.chapter.id
        except Exception:
            pass
        got = block(project, scope, room_tokens=chat_room(mode, count), tier=tier,
                    part_id=part_id, reads=reads)
        if got.text:
            context["subproject_block"] = got.text
        context["_subprojects_read"] = {"sizes": sizes(got), "left_out": list(got.left_out),
                                        "names": [name_of(project, r) for r in reads]}
    except Exception as e:                               # a context never breaks on it
        print(f"[subproject context] chat: {e}")


PREVIEW_HEAD = "=== From other subprojects ==="


def preview_lines(ctx: Dict[str, Any]) -> str:
    """The preview's lines: each subproject given and its size, and what
    was left out for room ("" when nothing is read)."""
    got = (ctx or {}).get("_subprojects_read")
    if not got:
        return ""
    lines = [PREVIEW_HEAD]
    for name, n in got.get("sizes") or []:
        lines.append(f"{name}: about {n:,} tokens")
    if not got.get("sizes"):
        lines.append("Nothing of theirs fitted this time.")
    if got.get("left_out"):
        lines.append("Left out for room: " + ", ".join(got["left_out"]) + ".")
    return "\n".join(lines)


# B.9: the Video Studio's three sources of default ticks (cards linked, cards
# copied, a card's text), given whenever this module is read.
from src.ai import studio_context as _studio_context  # noqa: E402,F401
