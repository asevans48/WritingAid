"""Cards linked (piece B.8; subproject_studios.md, *Bring in ▸ Its cards,
linked*).

A link shows another subproject's cards in this Studio, read-only,
following their owner as it changes them, as a linked plot does in phase J
(``plot_links``; the same rules: a reference, never a copy; the owner's own
cards only; no chains). It is kept in ``<project>.studios.json`` (B.1's
file) under ``"card_links"``, through ``studio_store.change``, every other
key kept::

    "card_links": {
      "a1b2c3d4": [
        {"from": "main", "all": true},
        {"from": "e5f6a7b8", "cards": ["scene_9f8e7d6c5b"]}
      ]
    }

* Keys are **Studios**, not subprojects: ``"main"`` is the shared Studio (the
  first subproject's, and every sharing one's), else the id of a subproject
  with a Studio of its own. So a sharing subproject's link is to the shared
  Studio, and a sharing subproject links into the shared Studio it shows.
* A subproject cannot link its own Studio, nor the Studio it shares.
* Nothing is copied: ``linked`` reads the owner's Studio each time, in the
  owner's story order (``"all"``: every card it has now, new ones too;
  ``"cards"``: the ones named that it still has). What it hands out are
  copies, so nothing shown here can reach the owner's card.
* A link brings the owner's **own** cards only: a card linked into the
  owner is not in its ``scenes``, so a link of a link brings nothing.
* A card the owner no longer has is counted (``gone``); its id is kept. An
  owner that has been dropped, or that shares again, is kept and shown as
  not here.

A link never writes to the owner's Studio, nor to any file under
``<project>_video_studio``. No Qt.
"""

from __future__ import annotations

import copy
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

KEY = "card_links"
MAIN = "main"

_LOCK = threading.Lock()
_CACHE: Dict[str, Tuple[Tuple[int, int, int], Dict[str, Any]]] = {}


def _key(scope: Any) -> str:
    return MAIN if scope in (None, "", MAIN) else str(scope)


def _sid(key: str) -> Optional[str]:
    return None if key in (None, "", MAIN) else key


def _present(project: Any, key: str) -> bool:
    if key == MAIN:
        return True
    try:
        return project.get_subproject(key) is not None
    except Exception:                                       # noqa: BLE001
        return False


def studio_key(project: Any, scope: Any) -> str:
    """Whose Studio ``scope`` shows: its own id for a subproject with a
    Studio of its own, ``"main"`` for the first and every sharing one. A
    subproject no longer in the project keeps its own key (a link naming it
    is kept and ignored)."""
    from src.models import subproject_studios as sps
    key = _key(scope)
    if key == MAIN or not _present(project, key):
        return key
    try:
        return key if sps.state(project, key) == sps.OWN else MAIN
    except Exception:                                       # noqa: BLE001
        return MAIN


def several(project: Any) -> bool:
    return bool(project is not None and getattr(project, "subprojects", None))


def _can_keep(project: Any) -> bool:
    return bool(getattr(project, "project_path", "") or "")


_NO_OWNER = object()


def why_not(project: Any, scope: Any, owner: Any = _NO_OWNER) -> str:
    """"" when ``scope`` may link (from ``owner``, if given), else why not:
    ``"one"`` (one subproject), ``"unsaved"``, ``"self"`` (its own Studio, or
    the one it shares), ``"owner"`` (no such Studio in the project)."""
    if not several(project):
        return "one"
    if not _can_keep(project):
        return "unsaved"
    if owner is not _NO_OWNER:
        okey = studio_key(project, owner)
        if okey == studio_key(project, scope):
            return "self"
        if not _here(project, okey):
            return "owner"
    return ""


def _here(project: Any, okey: str) -> bool:
    """Whether ``okey`` names a Studio the project has now."""
    from src.models import subproject_studios as sps
    if okey == MAIN:
        return True
    if not _present(project, okey):
        return False
    try:
        return sps.state(project, okey) == sps.OWN
    except Exception:                                       # noqa: BLE001
        return False


def _owner_studio(project: Any, okey: str) -> Any:
    from src.models import subproject_studios as sps
    return sps.of(project, _sid(okey))                      # reading never makes one


# ── The stored links ───────────────────────────────────────────────────

def _stamp(path: Path) -> Optional[Tuple[int, int, int]]:
    try:
        st = path.stat()
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size, st.st_ino)


def _stored(project: Any) -> Dict[str, Any]:
    """``"card_links"`` as stored ({} when none). Shared: never changed."""
    from src.data import studio_store
    if project is None or not _can_keep(project):
        return {}
    p = studio_store.path(project)
    stamp = _stamp(p) if p is not None else None
    if stamp is None:
        return {}
    with _LOCK:
        hit = _CACHE.get(str(p))
        if hit is not None and hit[0] == stamp:
            return hit[1]
    data = studio_store.load(project)
    raw = data.get(KEY) if isinstance(data.get(KEY), dict) else {}
    with _LOCK:
        _CACHE[str(p)] = (stamp, raw)
    return raw


def forget_cache() -> None:
    with _LOCK:
        _CACHE.clear()


def _entries(raw: Any) -> List[Dict[str, Any]]:
    return [e for e in raw if isinstance(e, dict) and isinstance(e.get("from"), str)] \
        if isinstance(raw, list) else []


def _ids(entry: Dict[str, Any]) -> List[str]:
    raw = entry.get("cards")
    return [i for i in raw if isinstance(i, str)] if isinstance(raw, list) else []


def links(project: Any, scope: Any) -> List[Dict[str, Any]]:
    """The links of the Studio ``scope`` shows, as stored (copies), in order."""
    if project is None:
        return []
    return copy.deepcopy(_entries(_stored(project).get(studio_key(project, scope))))


def has_links(project: Any, scope: Any) -> bool:
    return bool(project is not None and
                _entries(_stored(project).get(studio_key(project, scope))))


def stored(project: Any) -> Optional[Dict[str, Any]]:
    """The whole ``"card_links"`` key as stored (None when absent), for Undo."""
    from src.data import studio_store
    if not _can_keep(project):
        return None
    data = studio_store.load(project)
    return copy.deepcopy(data[KEY]) if isinstance(data.get(KEY), dict) else None


def restore(project: Any, before: Optional[Dict[str, Any]]) -> bool:
    """Undo: ``"card_links"`` put back as it was (None: absent). Every other
    key is kept."""
    from src.data import studio_store

    def fn(data: Dict[str, Any]) -> Any:
        if before is None:
            data.pop(KEY, None)
        else:
            data[KEY] = copy.deepcopy(before)
    ok = studio_store.change(project, fn)
    forget_cache()
    return ok


def _change(project: Any, bkey: str, fn) -> bool:
    """Change the list of the Studio ``bkey`` in place (``fn(list)``); an
    empty list takes its key away, and an empty ``"card_links"`` goes too."""
    from src.data import studio_store

    def outer(data: Dict[str, Any]) -> Any:
        book = data.get(KEY)
        if book is None:
            book = {}
        if not isinstance(book, dict):
            return False                    # a newer app's shape: not ours to overwrite
        raw = book.get(bkey)
        if raw is None:
            raw = []
        if not isinstance(raw, list):
            return False
        if fn(raw) is False:
            return False
        if raw:
            book[bkey] = raw
        else:
            book.pop(bkey, None)
        if book:
            data[KEY] = book
        else:
            data.pop(KEY, None)
    ok = studio_store.change(project, outer)
    forget_cache()
    return ok


def _find(raw: List[Any], okey: str) -> Optional[Dict[str, Any]]:
    return next((e for e in raw if isinstance(e, dict) and e.get("from") == okey), None)


def link(project: Any, scope: Any, from_scope: Any, cards: Optional[List[str]] = None) -> bool:
    """Link the cards ``cards`` of the Studio ``from_scope`` shows into the
    Studio ``scope`` shows; ``cards=None``: all of them, new ones too. Ticked
    cards are added to what is linked from that owner already (an all-link
    stays an all-link). Refused (False, nothing written): one subproject, an
    unsaved project, its own or a shared-with Studio, an owner not here, or
    nothing to link."""
    if why_not(project, scope, from_scope):
        return False
    okey = studio_key(project, from_scope)
    bkey = studio_key(project, scope)
    if cards is not None:
        cards = [c for c in dict.fromkeys(cards) if isinstance(c, str) and c]
        if not cards:
            return False

    def fn(raw: List[Any]) -> Any:
        entry = _find(raw, okey)
        if cards is None:
            if entry is None:
                raw.append({"from": okey, "all": True})
                return True
            entry.pop("cards", None)
            entry["all"] = True
            return True
        if entry is None:
            raw.append({"from": okey, "cards": list(cards)})
            return True
        if entry.get("all") is True:
            return True                     # every card is linked already
        have = _ids(entry)
        entry["cards"] = have + [c for c in cards if c not in have]
    return _change(project, bkey, fn)


def unlink(project: Any, scope: Any, owner: Any, cards: Optional[List[str]] = None) -> bool:
    """Remove a link; **no card and no file is deleted.** ``owner`` is the
    key as stored (``"main"`` or a subproject's id; a dropped one too). With
    no ids, the whole link from ``owner``; with ids, those cards from a
    ticked-cards link (an all-link is taken away whole). True if anything
    changed."""
    okey = _key(owner)
    bkey = studio_key(project, scope)
    some = set(cards) if cards is not None else None

    def fn(raw: List[Any]) -> Any:
        entry = _find(raw, okey)
        if entry is None:
            return False
        if some is None or entry.get("all") is True:
            raw[:] = [e for e in raw if e is not entry]
            return True
        have = entry.get("cards")
        if not isinstance(have, list):
            return False
        kept = [i for i in have if i not in some]
        if len(kept) == len(have):
            return False
        if kept:
            entry["cards"] = kept
        else:
            raw[:] = [e for e in raw if e is not entry]
    return _change(project, bkey, fn)


# ── Read live ──────────────────────────────────────────────────────────

@dataclass
class Linked:
    """One link, read from its owner now."""
    owner: str                          # the owner's Studio key ("main" or an id)
    all: bool
    here: bool                          # False: the owner has been dropped or shares again
    cards: List[Any] = field(default_factory=list)      # copies, in the owner's story order
    gone: List[str] = field(default_factory=list)       # named ids the owner no longer has

    def count(self) -> int:
        return len(self.cards)


def _ordered(studio: Any) -> List[Any]:
    from src.data import studio_cards
    return studio_cards.ordered(studio)


def read(project: Any, scope: Any) -> List[Linked]:
    """For each link of the Studio ``scope`` shows, the owner's own cards it
    names (all of them for an all-link), read from the owner's Studio now.
    Copies: the owner's cards are never handed out."""
    out: List[Linked] = []
    if project is None:
        return out
    try:
        bkey = studio_key(project, scope)
        entries = _entries(_stored(project).get(bkey))
    except Exception as e:                                  # noqa: BLE001
        print(f"[studio links] {e}")
        return out
    if not entries:
        return out
    here_studio = _owner_studio(project, bkey) if _here(project, bkey) else None
    for entry in entries:
        okey = entry["from"]
        whole = entry.get("all") is True
        if okey == bkey:                                    # never itself
            continue
        if not _here(project, okey):                        # dropped: kept, shown as gone
            out.append(Linked(owner=okey, all=whole, here=False, gone=_ids(entry)))
            continue
        st = _owner_studio(project, okey)
        item = Linked(owner=okey, all=whole, here=True)
        if st is None or (here_studio is not None and st is here_studio):
            if not whole:
                item.gone = _ids(entry)
            out.append(item)
            continue
        have = _ordered(st)
        if whole:
            chosen = have
        else:
            want = _ids(entry)
            by_id = {c.id: c for c in have}
            order = {c.id: n for n, c in enumerate(have)}
            chosen = sorted((by_id[i] for i in want if i in by_id), key=lambda c: order[c.id])
            item.gone = [i for i in want if i not in by_id]
        item.cards = [c.model_copy(deep=True) for c in chosen]
        out.append(item)
    return out


def linked(project: Any, scope: Any) -> List[Tuple[str, Any]]:
    """``[(owner key, card)]``: every linked card shown in the Studio
    ``scope`` shows, by owner, in each owner's story order (copies)."""
    return [(link.owner, card) for link in read(project, scope) if link.here
            for card in link.cards]


def owners(project: Any, scope: Any) -> List[str]:
    """The owner keys of the links of the Studio ``scope`` shows whose owner
    is here now (``read``'s ``here``), read without reading any card or
    syncing the Studios (B.9: the Studio's default Reads from)."""
    if project is None:
        return []
    try:
        bkey = studio_key(project, scope)
        out: List[str] = []
        for entry in _entries(_stored(project).get(bkey)):
            okey = entry["from"]
            if okey != bkey and okey not in out and _here(project, okey):
                out.append(okey)
        return out
    except Exception as e:                                  # noqa: BLE001
        print(f"[studio links] owners: {e}")
        return []


def gone(project: Any, scope: Any) -> int:
    """How many named linked cards their owners no longer have (a dropped
    owner's named cards included)."""
    return sum(len(link.gone) for link in read(project, scope))


def find(project: Any, scope: Any, card_id: str) -> Tuple[Optional[str], Any]:
    """``(owner key, card copy)`` for a card linked into ``scope``'s Studio,
    or ``(None, None)``."""
    for okey, card in linked(project, scope):
        if card.id == card_id:
            return okey, card
    return None, None


def borrowers(project: Any, owner: Any) -> List[str]:
    """The Studio keys that link from ``owner``'s Studio."""
    okey = studio_key(project, owner)
    return [k for k, raw in _stored(project).items()
            if k != okey and any(e["from"] == okey for e in _entries(raw))]


def summary(data: Dict[str, Any]) -> str:
    """For the safety check: counts only, no names."""
    book = data.get(KEY) if isinstance(data, dict) else None
    if not isinstance(book, dict):
        return ""
    n = sum(len(_entries(v)) for v in book.values())
    return f"{n} card link(s) in {len(book)} Studio(s)"
