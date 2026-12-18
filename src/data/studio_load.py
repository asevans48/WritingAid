"""Load storyboard brings a card another Studio holds as a copy (B.11 (b)).

Before phase B there was one Studio, so **Load storyboard** always replaced
it. With a Studio for each subproject, a board saved from one Studio and
loaded into another kept its cards' ids while the Studio they came from
still had them: the project file then held each card twice, and the safety
check said "… card(s) are in two Studios".

Here, before the loaded board takes the open Studio's place:

* ``prepare``: each loaded card whose id a Studio other than the open one
  holds becomes a copy with new ids (B.7's ``studio_cards.fresh_copy``);
  the board's lines and decks that name its old ids follow. A line whose
  id another Studio holds gets a new id. A copy whose part is not this
  Studio's is tied to no part, as B.7's copies are. Cards the other Studios
  do not hold are loaded as they were (the board's own cards, loaded back).
  A deck another Studio holds is left out when its part is that Studio's
  (it is there already, and still in the board's file; a deck cannot be a
  copy, since its part decides its Studio), and gets a new id otherwise.
* ``settle``: after the board is the open Studio's, a copy in a Studio of
  its own is pinned there (``settle_pins``, which every save runs anyway),
  and each copy is noted under ``"copied"`` in ``studios.json`` with the
  card it came from, as B.7 does, so the card says where it was copied
  from.
* ``line``: the words added to the status line.

Nothing is deleted, no file under the Studio's folder is touched (a copy's
clips name the original's files; B.7's copy on first change keeps them
apart), and no field is added to a Studio model. A board loaded into the
Studio it was saved from, and every project without Studios of their own,
loads exactly as before.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel


@dataclass
class LoadCopies:
    """What ``prepare`` changed on a board about to be loaded."""
    copies: List[Tuple[str, str, str]] = field(default_factory=list)  # (old, new, owner scope)
    untied: int = 0                                  # copies whose part was another Studio's
    decks_left: int = 0                              # decks left out: another Studio's already
    ids: Dict[str, str] = field(default_factory=dict)                # every old id → new id

    @property
    def count(self) -> int:
        return len(self.copies)


def _others(project: Any, open_studio: Any) -> Tuple[Dict[str, str], set, set]:
    """(card id → owner scope, hop ids, deck ids) of every Studio but the
    open one, the lines drawn between two Studios included."""
    from src.models import subproject_studios as sps
    cards: Dict[str, str] = {}
    hops: set = set()
    decks: set = set()
    for scope, st in sps.every(project):
        if st is open_studio:
            continue
        for card in st.scenes:
            cards.setdefault(card.id, scope)
        hops |= {h.id for h in st.hops}
        decks |= {d.id for d in list(st.chapter_decks) + list(st.slide_decks)}
    hops |= {h.id for h in getattr(project, "_loose_hops", None) or []}
    return cards, hops, decks


def _new_id(model: Any, taken: set) -> str:
    make = type(model).model_fields["id"].default_factory
    made = make()
    while made in taken or made == model.id:
        made = make()
    return made


def _follow(obj: Any, ids: Dict[str, str]) -> None:
    """Every reference (a field ending ``_id``, not ``chapter_id``) to an id
    in ``ids`` follows it, through the whole of ``obj``."""
    if isinstance(obj, BaseModel):
        for name in type(obj).model_fields:
            value = getattr(obj, name, None)
            if (name.endswith("_id") and name != "chapter_id"
                    and isinstance(value, str) and value in ids):
                setattr(obj, name, ids[value])
            else:
                _follow(value, ids)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            _follow(item, ids)
    elif isinstance(obj, dict):
        for item in obj.values():
            _follow(item, ids)


def prepare(project: Any, loaded: Any) -> LoadCopies:
    """Make ``loaded`` safe to become the open Studio (see the module).
    Changes ``loaded`` only; the project is not touched."""
    from src.data import studio_cards
    from src.models import subproject_studios as sps
    result = LoadCopies()
    if project is None or loaded is None:
        return result
    try:
        open_studio = getattr(project, "video_studio", None)
        if len(sps.every(project)) < 2:
            return result                            # one Studio: Load replaces it, as before
        held, hop_ids, deck_ids = _others(project, open_studio)
    except Exception as e:                           # noqa: BLE001 — load as before
        print(f"[studio load] {e}")
        return result
    if not held and not hop_ids and not deck_ids:
        return result
    scenes = list(loaded.scenes)
    for i, card in enumerate(scenes):
        owner = held.get(card.id)
        if owner is None:
            continue
        copy, inner = studio_cards.fresh_copy(card)
        result.ids.update(inner)
        result.copies.append((card.id, copy.id, owner))
        if copy.chapter_id and sps.studio_for_part(project, copy.chapter_id) is not open_studio:
            copy.chapter_id = None
            copy.chapter_number = None
            result.untied += 1
        scenes[i] = copy
    if result.copies:
        loaded.scenes = scenes
    for hop in loaded.hops:
        if hop.id in hop_ids:
            made = _new_id(hop, hop_ids)
            result.ids[hop.id] = made
            hop.id = made
    for name in ("chapter_decks", "slide_decks"):
        kept = []
        for deck in getattr(loaded, name):
            if deck.id not in deck_ids:
                kept.append(deck)
            elif sps.studio_for_part(project, deck.chapter_id or None) is not open_studio:
                result.decks_left += 1
            else:
                deck.id = _new_id(deck, deck_ids)
                kept.append(deck)
        if len(kept) != len(getattr(loaded, name)):
            setattr(loaded, name, kept)
    if result.ids:
        copied = {new for _old, new, _o in result.copies}
        for name in ("hops", "chapter_decks", "slide_decks"):
            _follow(getattr(loaded, name), result.ids)
        _follow([c for c in loaded.scenes if c.id not in copied], result.ids)
    return result


def settle(project: Any, result: Optional[LoadCopies]) -> bool:
    """After the board is the open Studio's: pin the copies where their part
    would not keep them, and note each under ``"copied"``. True when the
    notes were written (or there were none to write)."""
    if project is None or result is None or not result.count:
        return True
    from src.data import studio_cards, studio_store
    from src.models import subproject_studios as sps
    try:
        sps.sync(project)
        sps.settle_pins(project)
    except Exception as e:                           # noqa: BLE001 — the save settles them
        print(f"[studio load] {e}")

    def fn(data: Dict[str, Any]) -> Any:
        part = data.get(studio_cards.KEY, {})
        if not isinstance(part, dict):
            return False                             # a newer app's shape: not ours
        for old, new, owner in result.copies:
            part[new] = {"from": old, "scope": owner}
        data[studio_cards.KEY] = part
    try:
        return studio_store.change(project, fn)
    except Exception as e:                           # noqa: BLE001 — the cards are loaded
        print(f"[studio load] {e}")
        return False


def line(result: Optional[LoadCopies]) -> str:
    """The status line's words for the copies ("" when there are none)."""
    if result is None or not (result.count or result.decks_left):
        return ""
    n = result.count
    if not n:
        return (f" {result.decks_left} deck(s) already in another Studio were "
                f"left out; the file still has them.")
    said = (f" {n} card(s) were already in another Studio, so they came in "
            f"as copies with new ids.")
    if result.untied:
        said += f" {result.untied} of the copies are tied to no part."
    if result.decks_left:
        said += (f" {result.decks_left} deck(s) already in another Studio were "
                 f"left out; the file still has them.")
    return said
