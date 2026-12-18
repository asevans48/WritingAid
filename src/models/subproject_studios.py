"""A Studio for each subproject: how it is held (piece B.1;
subproject_studios.md, *Every card stays in the project file*).

``project.video_studio`` is the **open** subproject's Studio, the way
``project.manuscript`` is the open manuscript. The project file still holds
**every card of every subproject** under ``video_studio``, in the shape it
has always had: ``model_dump`` writes the merge (``merge_into``). The file
beside the project (``<project>.studios.json``, ``src/data/studio_store.py``)
says only which subproject a card belongs to when its part does not say it,
and each own Studio's look.

Private attributes on ``WriterProject``:

* ``_shared_studio``: the shared Studio (the first subproject's, and every
  sharing one's), or None where the project never had one;
* ``_studios``: ``{subproject id: VideoStudio}``, every own Studio held,
  those set to share again (kept, empty, with their look) included;
* ``_studio_holder``: whose Studio ``video_studio`` holds now (None: the
  first subproject; else a subproject's id);
* ``_studio_entries``: ``{"studios": {id: {"own": bool, "look": {...}}},
  "cards": {card id: subproject id}}``, as loaded and as changed here;
* ``_loose_hops``: lines whose two cards are in two Studios (drawn in
  neither, written back on every save);
* ``_studios_newer``: the file came from a newer app (read, never written).

Which Studio a card is in (``scope_of``): the subproject ``"cards"`` names,
if it has a Studio of its own; else the subproject of its part, if that one
has its own; else the shared one. A deck goes by its part. A line goes with
its cards. ``character_references`` and ``video_editor_sessions`` are the
project's: one list each, the same list object in every Studio.

Only pointers and list memberships change here: no card, file or id is
copied, renamed or deleted. No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

FIRST = "first"
SHARES = "shares"
OWN = "own"
MAIN = "main"

# What a Studio holds of its own, and what is the project's.
LISTS = ("scenes", "hops", "chapter_decks", "slide_decks")
PROJECT_LISTS = ("character_references", "video_editor_sessions")
DUMP_KEYS = ("mode", "by_alias", "exclude_unset", "exclude_defaults", "exclude_none",
             "round_trip", "warnings")


def look_fields() -> List[str]:
    """A Studio's look: every field of ``VideoStudio`` that is not a list
    (the style, the length, the grid, the refinement switch, the backend
    last picked and the part last worked on)."""
    from src.video_studio.models import VideoStudio
    return [n for n in VideoStudio.model_fields if n not in LISTS + PROJECT_LISTS]


def look_of(studio: Any) -> Dict[str, Any]:
    return studio.model_dump(mode="json", include=set(look_fields()))


def from_look(look: Any) -> Any:
    """A new, empty Studio with ``look`` (the model's default look where a
    value is missing or cannot be read)."""
    from src.video_studio.models import VideoStudio
    if not isinstance(look, dict):
        return VideoStudio()
    keep = {k: v for k, v in look.items() if k in look_fields()}
    try:
        return VideoStudio(**keep)
    except Exception:                           # noqa: BLE001 — a bad value is no look
        st = VideoStudio()
        for k, v in keep.items():
            try:
                setattr(st, k, getattr(VideoStudio(**{k: v}), k))
            except Exception:                   # noqa: BLE001
                pass
        return st


# ── The attributes ─────────────────────────────────────────────────────

def _ensure(project: Any) -> None:
    """Fill the private attributes for a project built without them."""
    if getattr(project, "_studios", None) is None:
        project._studios = {}
        project._shared_studio = getattr(project, "video_studio", None)
        project._studio_holder = None
    if getattr(project, "_studio_entries", None) is None:
        project._studio_entries = {}
    project._studio_entries.setdefault("studios", {})
    project._studio_entries.setdefault("cards", {})
    if getattr(project, "_loose_hops", None) is None:
        project._loose_hops = []


def entries(project: Any) -> Dict[str, Dict[str, Any]]:
    _ensure(project)
    return project._studio_entries["studios"]


def pins(project: Any) -> Dict[str, str]:
    _ensure(project)
    return project._studio_entries["cards"]


def has_entries(project: Any) -> bool:
    return bool(entries(project))


def _sid(scope: Optional[str]) -> Optional[str]:
    return None if scope in (None, "", MAIN) else scope


def _own_ids(project: Any) -> List[str]:
    """The subprojects with a Studio of their own, in the subprojects' order."""
    ent = entries(project)
    return [sp.id for sp in project.subprojects
            if (ent.get(sp.id) or {}).get("own") is True and sp.id in project._studios]


def state(project: Any, scope: Optional[str]) -> str:
    """``"first"``, ``"shares"`` or ``"own"``."""
    _ensure(project)
    sid = _sid(scope)
    if sid is None:
        return FIRST
    return OWN if sid in _own_ids(project) else SHARES


def _of(project: Any, sid: Optional[str]) -> Any:
    if sid is not None and sid in _own_ids(project):
        return project._studios[sid]
    return project._shared_studio


def of(project: Any, scope: Optional[str]) -> Any:
    """The ``VideoStudio`` that ``scope`` uses: the shared one for the first
    and for a sharing one (None where the project never had one: reading
    never makes one)."""
    sync(project)
    return _of(project, _sid(scope))


def every(project: Any) -> List[Tuple[str, Any]]:
    """``[(scope, studio)]``: the shared one once, under ``"main"``, then
    each own Studio in the subprojects' order."""
    sync(project)
    out: List[Tuple[str, Any]] = []
    if project._shared_studio is not None:
        out.append((MAIN, project._shared_studio))
    out += [(sid, project._studios[sid]) for sid in _own_ids(project)]
    return out


def all_cards(project: Any) -> List[Any]:
    return [card for _scope, st in every(project) for card in st.scenes]


def find_card(project: Any, card_id: str) -> Tuple[Optional[str], Any]:
    """``(scope, card)`` for a card in any Studio, or ``(None, None)``."""
    for scope, st in every(project):
        for card in st.scenes:
            if card.id == card_id:
                return scope, card
    return None, None


def _part_scopes(project: Any, own: List[str]) -> Dict[str, str]:
    """A part's id → the own-Studio subproject it is in."""
    out: Dict[str, str] = {}
    for sp in project.subprojects:
        if sp.id in own:
            for ch in sp.manuscript.chapters:
                out[ch.id] = sp.id
    return out


def scope_of(project: Any, card: Any) -> str:
    """Which Studio a card belongs in, by the three-step rule: ``"main"``
    for the shared Studio, else a subproject's id."""
    _ensure(project)
    own = _own_ids(project)
    pin = pins(project).get(getattr(card, "id", "") or "")
    if pin in own:
        return pin
    return _part_scopes(project, own).get(getattr(card, "chapter_id", None) or "") or MAIN


# ── Keeping the pointers right ─────────────────────────────────────────

def _content(studio: Any) -> bool:
    return studio is not None and any(getattr(studio, name) for name in LISTS)


def _held(project: Any) -> List[Any]:
    return [s for s in [project._shared_studio] + list(project._studios.values()) if s is not None]


def _link_lists(project: Any) -> None:
    """The project's lists, one object each, in every Studio. Items a Studio
    brought with it (a storyboard loaded into it) are added, never dropped."""
    held = _held(project)
    if not held:
        return
    base = held[0]
    for name in PROJECT_LISTS:
        common = getattr(base, name)
        for st in held[1:]:
            mine = getattr(st, name)
            if mine is common:
                continue
            have = {id(i) for i in common} | {getattr(i, "id", None) for i in common}
            for item in mine:
                if id(item) not in have and getattr(item, "id", None) not in have:
                    common.append(item)
                    have |= {id(item), getattr(item, "id", None)}
            setattr(st, name, common)


def _adopt(project: Any) -> None:
    """Like ``_sync_active_manuscript``: code assigns
    ``project.video_studio = …``. A new object is adopted as the holder's
    Studio; an object that is another scope's Studio is refused and the
    holder's restored. None is taken for the shared Studio (as before) and
    refused for an own one."""
    _ensure(project)
    holder = project._studio_holder
    expected = _of(project, holder)
    current = project.video_studio
    if current is expected:
        return
    if current is not None and any(current is s for s in _held(project)):
        print("[subproject studios] Refusing another subproject's Studio; "
              "restoring the open one's.")
        project.video_studio = expected
        return
    if state(project, holder) == OWN:
        if current is None:
            print("[subproject studios] An own Studio cannot be emptied to None; "
                  "restoring it.")
            project.video_studio = expected
            return
        project._studios[holder] = current
    else:
        project._shared_studio = current
    _link_lists(project)


def sync(project: Any) -> None:
    """Adopt what was assigned; follow the open subproject if the holder's
    left the list; fold back any Studio no longer in use."""
    _ensure(project)
    holder = project._studio_holder
    gone = holder is not None and project.get_subproject(holder) is None
    if gone and project.video_studio is project._studios.get(holder):
        _follow_open(project)                   # untouched: no assignment to adopt
    _adopt(project)
    if gone:
        _follow_open(project)
    own = set(_own_ids(project))
    if any(_content(st) for sid, st in project._studios.items() if sid not in own):
        settle_pins(project)
        _rebuild(project)


def _follow_open(project: Any) -> None:
    active = project.active_subproject_id
    project._studio_holder = active if project.get_subproject(active) is not None else None
    _repoint(project)


def _repoint(project: Any) -> None:
    project.video_studio = _of(project, project._studio_holder)


def swap(project: Any, new_scope: Optional[str]) -> None:
    """Sync, then point ``video_studio`` at ``new_scope``'s Studio. Only
    pointers move."""
    sync(project)
    project._studio_holder = _sid(new_scope)
    _repoint(project)


def settle(project: Any) -> None:
    """After stored Studios were put back: point ``video_studio`` at the
    open subproject's Studio."""
    _ensure(project)
    active = project.active_subproject_id
    project._studio_holder = active if project.get_subproject(active) is not None else None
    _repoint(project)


# ── Splitting and merging ──────────────────────────────────────────────

def settle_pins(project: Any) -> None:
    """``"cards"`` made to say where each card is now, where its part would
    not: a card of an own Studio tied to no part of that subproject is
    pinned to it; a pin that says no more than its part is dropped. Pins of
    cards no Studio has, and pins to a subproject that shares or is gone,
    are kept."""
    _ensure(project)
    own = _own_ids(project)
    p = pins(project)
    parts = _part_scopes(project, own)
    for sid in own:
        for card in project._studios[sid].scenes:
            if parts.get(card.chapter_id or "") == sid:
                p.pop(card.id, None)
            else:
                p[card.id] = sid
    if project._shared_studio is not None:
        for card in project._shared_studio.scenes:
            if p.get(card.id) in own:
                p.pop(card.id, None)


def _ordered(project: Any) -> List[Any]:
    """Every Studio held, in the merge's order: the shared one, the own ones
    in the subprojects' order, then any other held."""
    own = _own_ids(project)
    out = [project._shared_studio] if project._shared_studio is not None else []
    out += [project._studios[sid] for sid in own]
    out += [st for sid, st in project._studios.items() if sid not in own]
    return out


def _gather(project: Any) -> Dict[str, List[Any]]:
    out: Dict[str, List[Any]] = {name: [] for name in LISTS}
    seen: set = set()
    for st in _ordered(project):
        for name in LISTS:
            for item in getattr(st, name):
                if id(item) not in seen:
                    seen.add(id(item))
                    out[name].append(item)
    out["hops"] += [h for h in project._loose_hops if id(h) not in seen]
    return out


_MISSING = object()


def _split(project: Any, whole: Dict[str, List[Any]]) -> None:
    from src.video_studio.models import VideoStudio
    own = _own_ids(project)
    others = [st for sid, st in project._studios.items() if sid not in own]
    if not own:
        if project._shared_studio is None and any(whole[n] for n in LISTS):
            project._shared_studio = VideoStudio()
            _link_lists(project)
        if project._shared_studio is not None:
            for name in LISTS:
                now = getattr(project._shared_studio, name)
                if [id(x) for x in now] != [id(x) for x in whole[name]]:
                    setattr(project._shared_studio, name, whole[name])
        for st in others:
            for name in LISTS:
                setattr(st, name, [])
        project._loose_hops = []
        return
    parts = _part_scopes(project, own)
    p = pins(project)
    buckets: Dict[Optional[str], Dict[str, List[Any]]] = {
        k: {name: [] for name in LISTS} for k in [None] + own}
    where: Dict[str, Optional[str]] = {}
    for card in whole["scenes"]:
        pin = p.get(card.id)
        scope = pin if pin in own else parts.get(card.chapter_id or "")
        where[card.id] = scope
        buckets[scope]["scenes"].append(card)
    loose: List[Any] = []
    for hop in whole["hops"]:
        a = where.get(hop.from_scene_id, _MISSING)
        b = where.get(hop.to_scene_id, _MISSING)
        if a is _MISSING and b is _MISSING:
            target = None
        elif a is _MISSING:
            target = b
        elif b is _MISSING or a == b:
            target = a
        else:
            loose.append(hop)
            continue
        buckets[target]["hops"].append(hop)
    for name in ("chapter_decks", "slide_decks"):
        for deck in whole[name]:
            buckets[parts.get(deck.chapter_id or "")][name].append(deck)
    shared_needed = any(buckets[None][n] for n in LISTS)
    if project._shared_studio is None and shared_needed:
        project._shared_studio = VideoStudio()
        _link_lists(project)
    if project._shared_studio is not None:
        for name in LISTS:
            setattr(project._shared_studio, name, buckets[None][name])
    for sid in own:
        for name in LISTS:
            setattr(project._studios[sid], name, buckets[sid][name])
    for st in others:
        for name in LISTS:
            setattr(st, name, [])
    project._loose_hops = loose


def _rebuild(project: Any) -> None:
    _split(project, _gather(project))
    _repoint(project)


def resplit(project: Any) -> None:
    """Merge every Studio, then split again by the rule (after a subproject
    is dropped or put back, a part moved, or an Undo). Cheap: tens of
    cards."""
    sync(project)
    settle_pins(project)
    _rebuild(project)


def split_loaded(project: Any) -> None:
    """After the stored entries were put back on a project just loaded:
    split the one Studio by the rule (pins as stored, not settled first)."""
    _ensure(project)
    _link_lists(project)
    _rebuild(project)


# ── Own, and sharing again ─────────────────────────────────────────────

def give_own(project: Any, scope: Optional[str]) -> Any:
    """Give a subproject a Studio of its own: the one it had, if it was set
    to share again (its look back), else a new empty one with the model's
    default look (or the look its entry keeps). The cards and decks tied to
    its parts go with it. Returns its Studio (None for the first subproject
    or one not in the project)."""
    sid = _sid(scope)
    if sid is None or project.get_subproject(sid) is None:
        return None
    sync(project)
    settle_pins(project)
    entry = entries(project).setdefault(sid, {})
    st = project._studios.get(sid)
    if st is None:
        st = from_look(entry.get("look"))
        project._studios[sid] = st
        _link_lists(project)
    entry["own"] = True
    _rebuild(project)
    return st


def share_again(project: Any, scope: Optional[str]) -> bool:
    """Set a subproject to share the shared Studio again (the Undo of
    ``give_own``). Its cards go to the shared Studio; its entry is kept
    with ``"own": false`` and its look. Nothing is deleted. True if it
    changed."""
    sid = _sid(scope)
    if sid is None or state(project, sid) != OWN:
        return False
    sync(project)
    settle_pins(project)
    entry = entries(project)[sid]
    entry["look"] = look_of(project._studios[sid])
    entry["own"] = False
    _rebuild(project)
    return True


def adopt(project: Any, sid: str, entry: Dict[str, Any]) -> None:
    """Put a stored entry back (the studios file, or a recovery copy)."""
    _ensure(project)
    own = entry.get("own") is True
    look = entry.get("look") if isinstance(entry.get("look"), dict) else None
    held = {"own": own}
    if look is not None:
        held["look"] = dict(look)
    entries(project)[sid] = held
    if own:
        project._studios[sid] = from_look(look)


def forget(project: Any, sids: List[str]) -> Dict[str, Any]:
    """Take subprojects' Studios out (J.12's Undo and rollback, after the
    subprojects left the list). Their cards go to the shared Studio first.
    Returns what was held, for ``restore``."""
    _ensure(project)
    sync(project)
    held = {sid: (project._studios.get(sid), entries(project).get(sid)) for sid in sids}
    for sid in sids:
        project._studios.pop(sid, None)
        entries(project).pop(sid, None)
        for card, owner in list(pins(project).items()):
            if owner == sid:
                pins(project).pop(card, None)
    _rebuild(project)
    return held


def restore(project: Any, held: Dict[str, Any]) -> None:
    """Put back what ``forget`` took (an Undo that could not finish)."""
    _ensure(project)
    for sid, (st, entry) in held.items():
        if st is not None:
            project._studios[sid] = st
        if entry is not None:
            entries(project)[sid] = entry
    _link_lists(project)
    _rebuild(project)


# ── The dump ───────────────────────────────────────────────────────────

def merged(project: Any, passthrough: Optional[Dict[str, Any]] = None) -> Any:
    """What the project file holds under ``video_studio``: the shared
    Studio's dump with each own Studio's cards, decks and lines appended in
    the subprojects' order, the loose lines last. None where there is no
    Studio and no card."""
    from src.video_studio.models import VideoStudio
    pt = dict(passthrough or {})
    sync(project)
    settle_pins(project)
    own = [project._studios[sid] for sid in _own_ids(project)]
    base = project._shared_studio
    if base is None:
        if not any(_content(st) for st in own) and not project._loose_hops:
            return None
        base = VideoStudio()
        if own:
            for name in PROJECT_LISTS:
                setattr(base, name, getattr(own[0], name))
    out = base.model_dump(**pt)
    for st in own:
        for name in LISTS:
            out[name] += [item.model_dump(**pt) for item in getattr(st, name)]
    out["hops"] += [h.model_dump(**pt) for h in project._loose_hops]
    return out


def merge_into(project: Any, data: Any, kwargs: Dict[str, Any]) -> None:
    """In ``model_dump``: ``video_studio`` is the merge. A project with no
    Studio of its own and the shared one open is left as dumped: byte for
    byte what it was."""
    if not isinstance(data, dict) or "video_studio" not in data:
        return
    sync(project)
    if (not _own_ids(project) and not project._loose_hops
            and project.video_studio is project._shared_studio):
        return
    data["video_studio"] = merged(project, {k: v for k, v in kwargs.items() if k in DUMP_KEYS})


# ── Readers across Studios (piece B.2) ─────────────────────────────────

def scope_of_part(project: Any, chapter_id: Optional[str]) -> Optional[str]:
    """``"main"`` or the id of the subproject a part is in; None when no
    subproject has it."""
    if not chapter_id:
        return None
    for ch in getattr(project.get_main_manuscript(), "chapters", None) or []:
        if ch.id == chapter_id:
            return MAIN
    for sp in getattr(project, "subprojects", None) or []:
        for ch in sp.manuscript.chapters:
            if ch.id == chapter_id:
                return sp.id
    return None


def studio_for_part(project: Any, chapter_id: Optional[str]) -> Any:
    """The Studio that holds a part's cards and decks (rule 2): its
    subproject's own, else the shared one. A part in no subproject: the
    open one's."""
    scope = scope_of_part(project, chapter_id)
    if scope is None:
        sync(project)
        return project.video_studio
    return of(project, scope)


def part_elsewhere(project: Any, chapter_id: Optional[str]) -> bool:
    """Whether ``chapter_id`` is a part of a subproject of the project that
    is not the open one (the Studio keeps such a part as the one last
    worked on; danger found while planning)."""
    scope = scope_of_part(project, chapter_id)
    if scope is None:
        return False
    open_scope = _sid(getattr(project, "active_subproject_id", None))
    if open_scope is not None and project.get_subproject(open_scope) is None:
        open_scope = None
    return _sid(scope) != open_scope


def scope_of_studio(project: Any, studio: Any) -> Optional[str]:
    """The scope a Studio object is (``"main"`` for the shared one), or
    None when it is no Studio of the project's."""
    for scope, st in every(project):
        if st is studio:
            return scope
    return None


def is_open(project: Any, studio: Any) -> bool:
    """Whether ``studio`` is the one ``project.video_studio`` shows now."""
    sync(project)
    return studio is not None and studio is project.video_studio


def ensure_shared(project: Any) -> Any:
    """The shared Studio, made (empty, the model's look) where the project
    never had one: a card that belongs there (the project's own video) is
    added to it. The open subproject's pointer follows if it shares."""
    from src.video_studio.models import VideoStudio
    sync(project)
    if project._shared_studio is None:
        project._shared_studio = VideoStudio()
        _link_lists(project)
        _repoint(project)
    return project._shared_studio


def _names(studio: Any, path: str, by_name: bool, skip: Any) -> bool:
    if skip is None and by_name:
        from src.video_studio.pending_removals import still_used
        return still_used(path, studio)
    from src.video_studio.pending_removals import names_path
    try:
        data = studio.model_dump()
    except Exception:                           # noqa: BLE001 — cannot tell: kept
        return True
    if skip is not None:
        skip_id = getattr(skip, "id", None)
        data["scenes"] = [s for s in data.get("scenes", []) if s.get("id") != skip_id]
    return names_path(data, path, by_name)


def still_used_anywhere(path: str, project: Any, *, by_name: bool = True,
                        skip: Any = None) -> bool:
    """Whether any card, deck or line in **any** Studio of the project
    names ``path`` (danger 7). ``by_name`` also counts a file of the same
    name elsewhere (the editors' rule, for a moved project); without it,
    only the same file. ``skip`` is a card left out (the one being
    deleted). True when it cannot tell: keeping a file is safe."""
    if project is None:
        return True
    try:
        held = every(project)
    except Exception:                           # noqa: BLE001
        return True
    if not held:
        return True
    return any(_names(st, path, by_name, skip) for _scope, st in held)


def used_elsewhere(path: str, project: Any, here: Any, *, by_name: bool = True) -> bool:
    """Whether a Studio other than ``here`` names ``path`` (what the status
    line says when a file is kept for another subproject)."""
    try:
        return any(st is not here and _names(st, path, by_name, None)
                   for _scope, st in every(project))
    except Exception:                           # noqa: BLE001
        return False


def follow_parts(project: Any, chapter_ids: List[str],
                 put_back: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """After parts moved to another subproject (and after the move's Undo
    or rollback): their cards follow them (danger 11). Each card is first
    pinned where it is now (``settle_pins``), then the pins of the moved
    parts' cards are dropped, ``put_back`` (pins an earlier move dropped)
    is restored, and the Studios are split again. Returns the pins dropped
    that were there before, for an Undo."""
    sync(project)
    before = dict(pins(project))
    settle_pins(project)
    ids = {i for i in chapter_ids if i}
    dropped: Dict[str, str] = {}
    p = pins(project)
    for _scope, st in every(project):
        for card in st.scenes:
            if (card.chapter_id or "") in ids and card.id in p:
                p.pop(card.id)
                if card.id in before:
                    dropped[card.id] = before[card.id]
    if put_back:
        p.update(put_back)
    _rebuild(project)
    return dropped


def open_label(project: Any) -> str:
    """The open subproject's name (the first: the main manuscript's title)."""
    sp = project.get_active_subproject() if hasattr(project, "get_active_subproject") else None
    if sp is not None:
        return sp.name
    return getattr(project.get_main_manuscript(), "title", "") or ""


def whose_note(project: Any) -> str:
    """" It is in The Fall's Studio." where the project has more than one
    Studio; "" otherwise (the chat's reach says which it worked on)."""
    try:
        if len(every(project)) < 2:
            return ""
    except Exception:                           # noqa: BLE001
        return ""
    name = open_label(project)
    return f" It is in {name}'s Studio." if name else " It is in the open Studio."
