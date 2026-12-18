"""Cards brought in as a copy (piece B.7; subproject_studios.md, *Bring in ▸
Its cards, as a copy*; dangers 7 and 8).

A copy is the borrower's to change: new cards in this Studio, made from
another Studio's, with the owner's left exactly as they were.

* ``copy_in`` makes the copies: a deep copy of each card with a **new id**,
  and a new id for everything inside it that has one (clips, actions,
  their pictures, the narration, voice-over takes, a picture's text
  boxes); every reference to one of those ids inside the card follows
  (the favourite clip, an action's favourite picture, a take anchored to
  an action). **Every path is kept as it is: the files are shared, not
  duplicated.** Lines between two copied cards are copied; decks are not.
  The owner's Studio is not changed in any way.
* **Stored** in ``<project>.studios.json`` (B.1's file), through
  ``studio_store.change``, every other key kept::

      {"copied": {"scene_0a1b2c3d4e": {"from": "scene_9f8e7d6c5b", "scope": "main"}}}

  ``scope`` is the owner's Studio (``"main"``: the shared one; else a
  subproject's id). With it, B.4's ``"sources"`` note for each copy, so
  the copy reads the text its original read.
* ``undo`` takes the copies away again (until the writer's next save) and
  deletes no file.
* **Copy on first change** (danger 8): ``own_before_change`` is called by
  each place the Studio writes over a file a card names. A file another
  card names is never written over: the card gets its own file first.

Nothing here adds a field to a Studio model, and nothing under
``<project>_video_studio`` is moved, renamed or copied over: a file is only
ever copied to a name that holds no file. No Qt.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

KEY = "copied"
MAIN = "main"
NO_PART = ""


class CopyError(Exception):
    """A copy that cannot be made; the message is a sentence to show.
    Nothing was changed."""


@dataclass
class CopyResult:
    from_scope: str                       # the owner's Studio ("main" or a subproject id)
    to_scope: str                         # the borrowing subproject ("main" or an id)
    part_id: Optional[str]
    cards: List[Any] = field(default_factory=list)      # the copies, in story order
    hops: List[str] = field(default_factory=list)       # ids of the lines copied
    ids: Dict[str, str] = field(default_factory=dict)   # original card id → copy id
    pinned: List[str] = field(default_factory=list)     # copies named in "cards"
    noted: bool = False                   # "copied" (and "sources") written beside the project
    sources: Dict[str, Tuple[str, str]] = field(default_factory=dict)   # copy id → (scope, part)
    grid_rows: int = 0                    # the borrowing Studio's grid before the copy
    studio: Any = None                    # the borrowing Studio

    @property
    def count(self) -> int:
        return len(self.cards)


def _key(scope: Any) -> str:
    return scope or MAIN


def _sid(scope: Any) -> Optional[str]:
    return None if scope in (None, "", MAIN) else scope


# ── The Studios a card can be brought in from ─────────────────────────

def target(project: Any, to_scope: Any) -> Any:
    """The Studio of ``to_scope`` (made, the shared one, where the project
    never had one: a copy needs somewhere to go)."""
    from src.models import subproject_studios as sps
    st = sps.of(project, _sid(to_scope))
    if st is None and sps.state(project, _sid(to_scope)) != sps.OWN:
        st = sps.ensure_shared(project)
    return st


def owners(project: Any, to_scope: Any = None) -> List[Tuple[str, Any]]:
    """``[(scope, studio)]``: each other Studio that has cards, in the
    subprojects' order. A sharing subproject is the shared Studio, listed
    once under ``"main"``. The Studio of ``to_scope`` (the open one by
    default) is left out."""
    from src.models import subproject_studios as sps
    if project is None:
        return []
    if to_scope is None:
        to_scope = getattr(project, "active_subproject_id", None)
    here = sps.of(project, _sid(to_scope))
    return [(scope, st) for scope, st in sps.every(project)
            if st is not here and st.scenes]


def ordered(studio: Any) -> List[Any]:
    """A Studio's cards in story order (as ``scene_strip.ordered``)."""
    if studio is None:
        return []
    try:
        ids = studio._topological_or_creation_order()       # noqa: SLF001
    except Exception:                                       # noqa: BLE001
        ids = [s.id for s in studio.scenes]
    out = []
    for sid in ids:
        s = studio.get_scene(sid)
        if s is not None:
            out.append(s)
    return out


def groups(project: Any, studio: Any) -> List[Tuple[str, Any, List[Any]]]:
    """A Studio's cards grouped by their parts: ``[(scope key, part,
    cards)]``, the parts in reading order (each subproject's in the
    sidebar's order), the cards in story order; last, the cards tied to no
    part (or to a part no longer there) as ``(NO_PART, None, cards)``."""
    cards = ordered(studio)
    out: List[Tuple[str, Any, List[Any]]] = []
    placed = set()
    try:
        manuscripts = project.iter_manuscripts()
    except Exception:                                       # noqa: BLE001
        manuscripts = [(None, getattr(project, "manuscript", None))]
    for scope, ms in manuscripts:
        for ch in (getattr(ms, "chapters", None) or []):
            mine = [c for c in cards if (c.chapter_id or "") == ch.id and c.id not in placed]
            if mine:
                out.append((_key(scope), ch, mine))
                placed.update(c.id for c in mine)
    rest = [c for c in cards if c.id not in placed]
    if rest:
        out.append((NO_PART, None, rest))
    return out


# ── The copy ───────────────────────────────────────────────────────────

def _walk(obj: Any, fn) -> None:
    """Call ``fn`` on every model inside ``obj`` (``obj`` included)."""
    from pydantic import BaseModel
    if isinstance(obj, BaseModel):
        fn(obj)
        for name in type(obj).model_fields:
            _walk(getattr(obj, name, None), fn)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            _walk(item, fn)
    elif isinstance(obj, dict):
        for item in obj.values():
            _walk(item, fn)


def fresh_copy(card: Any) -> Tuple[Any, Dict[str, str]]:
    """A deep copy of ``card`` with a new id for itself and for everything
    inside it that has one, and each reference to such an id (a field
    ending ``_id``) following it. Paths and every other value are kept.
    Returns (the copy, old id → new id)."""
    copy = card.model_copy(deep=True)
    ids: Dict[str, str] = {}

    def new_id(m: Any) -> None:
        info = type(m).model_fields.get("id")
        if info is None or info.default_factory is None:
            return
        old = getattr(m, "id", None)
        if not isinstance(old, str) or not old:
            return
        made = info.default_factory()
        while made in ids.values() or made == old:
            made = info.default_factory()
        ids[old] = made
        m.id = made

    def follow(m: Any) -> None:
        for name in type(m).model_fields:
            if name == "chapter_id" or not name.endswith("_id"):
                continue
            value = getattr(m, name, None)
            if isinstance(value, str) and value in ids:
                setattr(m, name, ids[value])

    _walk(copy, new_id)
    _walk(copy, follow)
    return copy, ids


def _part_of(project: Any, to_scope: Any, part_id: Optional[str]) -> Any:
    if not part_id:
        return None
    try:
        for scope, ms in project.iter_manuscripts():
            if _key(scope) == _key(to_scope):
                return next((c for c in ms.chapters if c.id == part_id), None)
    except Exception:                                       # noqa: BLE001
        return None
    return None


def copy_in(project: Any, from_scope: Any, card_ids: List[str], to_scope: Any,
            part_id: Optional[str] = None) -> CopyResult:
    """Copy the cards ``card_ids`` of the Studio of ``from_scope`` into the
    Studio of ``to_scope``, tied to ``part_id`` (a part of ``to_scope``) or
    to none. Returns what was made; ``CopyError`` (nothing changed) for a
    card no longer there, a part not in ``to_scope``, or one Studio."""
    from src.models import subproject_studios as sps
    if project is None:
        raise CopyError("There is no project open.")
    source = sps.of(project, _sid(from_scope))
    here = target(project, to_scope)
    if source is None or here is None:
        raise CopyError("That Studio has no cards to copy.")
    if source is here:
        raise CopyError("These cards are already in this Studio.")
    by_id = {c.id: c for c in source.scenes}
    missing = [cid for cid in card_ids if cid not in by_id]
    if missing:
        raise CopyError("Some of those cards are no longer there. Look again.")
    if not card_ids:
        raise CopyError("No card is ticked.")
    part = _part_of(project, to_scope, part_id)
    if part_id and part is None:
        raise CopyError("That part is not in this subproject.")
    chosen = set(card_ids)
    originals = [c for c in ordered(source) if c.id in chosen]
    result = CopyResult(from_scope=_key(from_scope), to_scope=_key(to_scope),
                        part_id=part_id or None, studio=here, grid_rows=here.grid_rows)
    try:
        from src.data import studio_sources
        own_sid = _sid(to_scope) if sps.state(project, _sid(to_scope)) == sps.OWN else None
        for orig in originals:
            copy, _inner = fresh_copy(orig)
            copy.chapter_id = part.id if part is not None else None
            copy.chapter_number = getattr(part, "number", None) if part is not None else None
            col, row = here._first_free_cell()              # noqa: SLF001 — the grid's own rule
            copy.grid_col, copy.grid_row = col, row
            here.add_scene(copy)
            result.cards.append(copy)
            result.ids[orig.id] = copy.id
            if own_sid is not None and part is None:      # its part does not say where it is
                sps.pins(project)[copy.id] = own_sid
                result.pinned.append(copy.id)
            try:
                scope, read = studio_sources.part_for(project, orig)
            except Exception:                             # noqa: BLE001 — no note, then
                scope, read = None, None
            if read is not None:
                result.sources[copy.id] = (scope or MAIN, read.id)
        for hop in list(source.hops):
            a, b = result.ids.get(hop.from_scene_id), result.ids.get(hop.to_scene_id)
            if a and b:
                made = here.add_hop(a, b, hop.label)
                if made is not None:
                    result.hops.append(made.id)
    except Exception:
        _take_out(project, result)
        raise
    result.noted = _note(project, result)
    return result


def _note(project: Any, result: CopyResult) -> bool:
    """``"copied"`` and the copies' ``"sources"``, in one write."""
    from src.data import studio_sources, studio_store

    def fn(data: Dict[str, Any]) -> Any:
        part = data.get(KEY, {})
        src = data.get(studio_sources.KEY, {})
        if not isinstance(part, dict) or not isinstance(src, dict):
            return False                    # a newer app's shape: not ours to overwrite
        for old, new in result.ids.items():
            part[new] = {"from": old, "scope": result.from_scope}
        data[KEY] = part
        for new, (scope, chapter) in result.sources.items():
            entry = dict(src.get(new)) if isinstance(src.get(new), dict) else {}
            entry["scope"], entry["chapter"] = scope, chapter
            src[new] = entry
        if src:
            data[studio_sources.KEY] = src
    return studio_store.change(project, fn)


def _take_out(project: Any, result: CopyResult) -> None:
    from src.models import subproject_studios as sps
    here = result.studio
    ids = {c.id for c in result.cards}
    if here is not None:
        for cid in ids:
            here.delete_scene(cid)                       # its lines go with it
        here.hops = [h for h in here.hops if h.id not in set(result.hops)]
        here.grid_rows = result.grid_rows
    p = sps.pins(project)
    for cid in result.pinned:
        if p.get(cid):
            p.pop(cid, None)


def undo(project: Any, result: CopyResult) -> bool:
    """Take the copies away: their cards and lines, their pins and their
    notes. **No file is deleted.** A note the writer changed since is left."""
    if project is None or result is None:
        return False
    _take_out(project, result)
    if not result.noted:
        return True
    from src.data import studio_sources, studio_store

    def fn(data: Dict[str, Any]) -> Any:
        part = data.get(KEY)
        if isinstance(part, dict):
            for old, new in result.ids.items():
                if part.get(new) == {"from": old, "scope": result.from_scope}:
                    part.pop(new, None)
            if not part:
                data.pop(KEY, None)
        src = data.get(studio_sources.KEY)
        if isinstance(src, dict):
            for new, (scope, chapter) in result.sources.items():
                entry = src.get(new)
                if isinstance(entry, dict) and entry.get("scope") == scope \
                        and entry.get("chapter") == chapter:
                    src.pop(new, None)
            if not src:
                data.pop(studio_sources.KEY, None)
    return studio_store.change(project, fn)


# ── Where a copy came from ─────────────────────────────────────────────

def stored(project: Any) -> Dict[str, Any]:
    """``"copied"`` as stored (a copy; {} when none)."""
    from src.data import studio_store
    try:
        part = studio_store.load(project).get(KEY)
    except Exception:                                       # noqa: BLE001
        return {}
    return dict(part) if isinstance(part, dict) else {}


def copied_from(project: Any, card: Any, notes: Optional[Dict[str, Any]] = None
                ) -> Optional[Tuple[str, str]]:
    """``(original id, owner scope)`` for a copy; None for any other card."""
    cid = card if isinstance(card, str) else getattr(card, "id", "")
    entry = (stored(project) if notes is None else notes).get(cid or "")
    if not isinstance(entry, dict) or not isinstance(entry.get("from"), str):
        return None
    scope = entry.get("scope")
    return entry["from"], (scope if isinstance(scope, str) and scope else MAIN)


# ── Copy on first change (danger 8) ────────────────────────────────────

def studio_root(project: Any) -> Optional[Path]:
    """``<project>_video_studio`` beside the project file (as
    ``studio_widget._studio_root_dir``); None for an unsaved project."""
    pp = getattr(project, "project_path", "") or ""
    if not pp:
        return None
    p = Path(pp)
    if p.is_dir():
        return p
    return p.parent / f"{p.stem}_video_studio"


def card_folder(project: Any, card: Any) -> Optional[Path]:
    root = studio_root(project)
    cid = getattr(card, "id", "") or ""
    return root / "scenes" / cid if (root is not None and cid) else None


def _strings(data: Any):
    if isinstance(data, str):
        yield data
    elif isinstance(data, dict):
        for v in data.values():
            yield from _strings(v)
    elif isinstance(data, (list, tuple)):
        for v in data:
            yield from _strings(v)


def _same(a: str, b: str) -> bool:
    try:
        return Path(a).resolve() == Path(b).resolve()
    except Exception:                                       # noqa: BLE001
        return a == b


def names(card: Any, path: str) -> bool:
    """Whether ``card`` names ``path`` (the same file)."""
    try:
        data = card.model_dump()
    except Exception:                                       # noqa: BLE001
        return False
    return any(s and (s == path or (("/" in s or "\\" in s) and _same(s, path)))
               for s in _strings(data))


def named_by_another(project: Any, card: Any, path: str) -> bool:
    """Whether a card other than ``card`` (or a deck, or a line), in any
    Studio, names the file ``path``. True when it cannot tell."""
    from src.models import subproject_studios as sps
    return sps.still_used_anywhere(str(path), project, by_name=False, skip=card)


def _taken(project: Any, card: Any, p: Path) -> bool:
    side = p.with_name(p.name + ".json")
    return (p.exists() or side.exists() or named_by_another(project, card, str(p))
            or names(card, str(p)))


def free_name(project: Any, card: Any, path: Path) -> Path:
    """``path``, or the first ``<stem>_2<suffix>``, ``_3``… beside it that
    holds no file (nor a sidecar) and that no card names."""
    path = Path(path)
    if not _taken(project, card, path):
        return path
    n = 2
    while True:
        cand = path.with_name(f"{path.stem}_{n}{path.suffix}")
        if not _taken(project, card, cand):
            return cand
        n += 1


def _repoint(card: Any, old: str, new: str) -> int:
    """Every path field of ``card`` (at any depth) that names ``old`` names
    ``new`` now. Returns how many."""
    changed = [0]

    def fn(m: Any) -> None:
        for name in type(m).model_fields:
            value = getattr(m, name, None)
            if isinstance(value, str) and value and (value == old or (
                    ("/" in value or "\\" in value) and _same(value, old))):
                setattr(m, name, new)
                changed[0] += 1
    _walk(card, fn)
    return changed[0]


def own_before_change(project: Any, card: Any, path: Any, *, fresh: bool = False) -> Path:
    """The path to write, given that ``card`` is about to write ``path``.

    * The file is not there, or no other card names it (nor its sidecar):
      ``path``, written in place as today.
    * Another card, in any Studio, names it, and ``card`` is **changing**
      it (``fresh=False``): the file is first copied into ``card``'s own
      folder (``scenes/<its id>/``) under a name that holds no file,
      ``card`` is pointed at the copy, and the copy is returned to be
      changed. The other card's file is not touched.
    * Another card names it and ``card`` is writing a **new** file there
      (``fresh=True``: a clip, a still, a slideshow, a narration made at a
      name worked out from a count or a fixed name): the first free name
      beside it, so the other card's file is not written over.

    Never raises: when it cannot tell, it keeps the other card's file and
    returns a free name. No file is moved, renamed or copied over."""
    p = Path(path)
    try:
        if project is None or card is None:
            return p
        side = p.with_name(p.name + ".json")
        shared = ((p.exists() and named_by_another(project, card, str(p)))
                  or (side.exists() and named_by_another(project, card, str(side))))
        if not shared:
            return p
        if fresh or not names(card, str(p)) or not p.exists():
            return free_name(project, card, p)
        folder = card_folder(project, card)
        if folder is None:
            return free_name(project, card, p)
        within = _within_card(p)
        dest = free_name(project, card, folder / within)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():                                   # never copied over
            return free_name(project, card, p)
        shutil.copy2(p, dest)
        _repoint(card, str(p), str(dest))
        return dest
    except Exception as e:                                  # noqa: BLE001 — keep the other's file
        print(f"[studio cards] own before change: {e}")
        try:
            return free_name(project, card, p)
        except Exception:                                   # noqa: BLE001
            return p.with_name(f"{p.stem}_own{p.suffix}")


def _within_card(p: Path) -> Path:
    """The part of ``p`` under ``scenes/<card id>/`` (``audio/n.aiff``);
    its name alone when it is not in a card's folder."""
    parts = p.parts
    for i in range(len(parts) - 2, -1, -1):
        if parts[i] == "scenes" and i + 2 < len(parts):
            return Path(*parts[i + 2:])
    return Path(p.name)
