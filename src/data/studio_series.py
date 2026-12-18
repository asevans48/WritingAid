"""A video series from the cards: how it is made (piece B.5;
subproject_studios.md, *A video series from today's Studio*).

The writer, 12 Dec: a project whose shared Studio has cards is **offered**
a Video series subproject made from them (B.6 is the offer and its
preview). This module is the making and its undoing, with no Qt:

* ``candidates(project)``: what could move, read from the **shared**
  Studio, by subproject (in the sidebar's order) and by part, with the
  cards tied to no part; and what is **not offered**, each with its reason
  (a part's, a subproject's or the project's own video, noted in
  ``kind.json``; a card of a part of a subproject that is already a Video
  series). ``anything(project)`` says whether there is a card to offer.
  An own Studio's cards are never candidates.
* ``plan(project, ticked, name)``: a ``SeriesPlan``, changing nothing: the
  new subproject's name, a Video for each ticked part in reading order
  (the part's title; a title used twice gets its subproject's name after
  it), the cards and decks that will move, the loose cards that will
  move, the lines that will no longer be drawn, and what stays.
* ``make(project, plan)``: a ``SeriesResult``. In this order, rolled back
  whole if any step fails (``SeriesError`` says what failed): the
  subproject (``create_subproject``: it has a Studio of its own, B.1), its
  kind Video series; a Video for each part, empty, added as the editor's
  ＋ adds a part (rule 15: no chapter file is written here; the normal
  save writes them); each Video Adapted from its part (``can_link`` no:
  made anyway, and said); each moving card's ``chapter_id`` (and
  ``chapter_number`` where it holds one) and each moving deck's
  ``chapter_id`` set to its Video; the shared Studio's part last worked
  on cleared if it named a ticked part; ``"sources"`` noted for each moved
  card and deck that had no note (B.4); the loose cards put in the new
  Studio (B.1 writes ``"cards"`` at the save); the new Studio's look from
  the shared one's; the Studios split again. The open subproject is not
  changed; no file under ``<project>_video_studio`` is touched; no part's
  text, title or id is changed; ``kind.json``'s video notes are not
  changed (the cards they name do not move).
* ``undo(project, result)``: every tie, note, link and the look put back
  and the new subproject dropped, **only if none of its Videos has gained
  text** (else refused, saying which). The caller offers it until the
  next save, as a move's Undo is.

The project file is not saved by ``make`` (the caller's normal save does
it, so the editors are flushed first). The side files a step writes
(``kind.json``, ``studios.json``) are written at once, as those stores
always are; their bytes before and after are kept, so a rollback, and an
Undo with nothing changed since, put them back exactly.
"""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

SERIES_KIND = "video_series"
LOOSE = "loose"                       # in ``ticked``: the cards tied to no part
MAIN = "main"
DECK_LISTS = ("chapter_decks", "slide_decks")

# Why a card is not offered (B.6 words them in the open subproject's words).
PART_VIDEO = "part_video"             # a part's own video (F.10): stays with its part
SUBPROJECT_VIDEO = "subproject_video"  # a subproject's own video (S.1)
PROJECT_VIDEO = "project_video"       # the project's own video (F.10)
IN_SERIES = "in_series"               # its part is in a subproject that is a Video series

REFUSED_TEXT = "The video series “{name}” was kept: {which}."
HAS_TEXT = "“{title}” has a script now"
REFUSED_OPEN = "The video series “{name}” is open: open another subproject first."
UNDONE = "The video series “{name}” was taken away again."
CHANGED = "The Studio has changed since this was planned. Look again."
UNSAVED = "Save the project first: the video series is kept beside it."


class SeriesError(RuntimeError):
    """A series that could not be made. Everything was put back."""


# ── What could move ────────────────────────────────────────────────────

@dataclass
class PartOffer:
    scope: Optional[str]              # None: the first subproject
    chapter_id: str
    number: int
    title: str
    cards: List[str] = field(default_factory=list)
    decks: List[str] = field(default_factory=list)


@dataclass
class ScopeOffer:
    scope: Optional[str]
    name: str
    parts: List[PartOffer] = field(default_factory=list)


@dataclass
class NotOffered:
    card_id: str
    name: str
    reason: str
    scope: Optional[str] = None
    chapter_id: str = ""


@dataclass
class Candidates:
    scopes: List[ScopeOffer] = field(default_factory=list)
    loose: List[str] = field(default_factory=list)
    not_offered: List[NotOffered] = field(default_factory=list)

    def parts(self) -> List[PartOffer]:
        return [p for s in self.scopes for p in s.parts]

    def cards(self) -> List[str]:
        return [c for p in self.parts() for c in p.cards] + list(self.loose)


def _shared(project: Any) -> Any:
    try:
        from src.models import subproject_studios as sps
        sps.sync(project)
        return project._shared_studio
    except Exception:                            # noqa: BLE001 — not a WriterProject
        return getattr(project, "video_studio", None)


def sidebar_order(project: Any) -> List[Optional[str]]:
    """The subprojects as the sidebar draws them (J.4): the project's own
    order, a group's members together where its first member stands."""
    scopes: List[Optional[str]] = [s for s, _ms in project.iter_manuscripts()]
    try:
        from src.data import subproject_store as store
        groups = store.groups(project) if store.can_keep(project) else []
        if not groups:
            return scopes
        group_of: Dict[Optional[str], List[Optional[str]]] = {}
        for g in groups:
            members = store.members(project, g["id"])
            for m in members:
                group_of.setdefault(m, [s for s in scopes if s in set(members)])
    except Exception:                            # noqa: BLE001 — the project's own order
        return scopes
    out: List[Optional[str]] = []
    for s in scopes:
        if s in out:
            continue
        for m in group_of.get(s, [s]):
            if m not in out:
                out.append(m)
    return out


def _videos_noted(project: Any) -> Tuple[set, set, set]:
    """(a part's, a subproject's, the project's own) video card ids, as
    ``kind.json`` notes them."""
    try:
        from src.video_studio import chapter_video as cv
        chapters, own = cv._stored(project)                 # noqa: SLF001
        by_ms = cv._stored_manuscripts(project)             # noqa: SLF001
    except Exception as e:                       # noqa: BLE001 — none known
        print(f"[studio series] the videos in kind.json not read: {e}")
        return set(), set(), set()
    return ({i for ids in chapters.values() for i in ids},
            {i for ids in by_ms.values() for i in ids}, set(own))


def _is_series(project: Any, scope: Optional[str]) -> bool:
    from src.models import project_kind as pk
    try:
        return pk.kind_of(project, scope) == SERIES_KIND
    except Exception:                            # noqa: BLE001
        return False


def candidates(project: Any) -> Candidates:
    """What the shared Studio could give a new video series. Reads only."""
    out = Candidates()
    shared = _shared(project) if project is not None else None
    if shared is None or not shared.scenes:
        return out
    from src.models import subproject_studios as sps
    part_v, ms_v, proj_v = _videos_noted(project)
    where: Dict[str, Tuple[Optional[str], Any]] = {}
    for scope, ms in project.iter_manuscripts():
        for ch in ms.chapters:
            where.setdefault(ch.id, (scope, ch))
    cards_by: Dict[str, List[str]] = {}
    for card in shared.scenes:
        reason = (PART_VIDEO if card.id in part_v else SUBPROJECT_VIDEO if card.id in ms_v
                  else PROJECT_VIDEO if card.id in proj_v else "")
        scope, ch = where.get(card.chapter_id or "", (None, None))
        if not reason and ch is not None and _is_series(project, scope):
            reason = IN_SERIES
        if not reason and ch is not None and sps.state(project, scope) == sps.OWN:
            continue                             # placed by a pin elsewhere: not the shared one's
        if reason:
            out.not_offered.append(NotOffered(card.id, card.name or "", reason, scope,
                                              card.chapter_id or ""))
            continue
        if ch is None:
            out.loose.append(card.id)
        else:
            cards_by.setdefault(ch.id, []).append(card.id)
    decks_by: Dict[str, List[str]] = {}
    for name in DECK_LISTS:
        for deck in getattr(shared, name, []) or []:
            if (deck.chapter_id or "") in cards_by:
                decks_by.setdefault(deck.chapter_id, []).append(deck.id)
    for scope in sidebar_order(project):
        ms = project.get_manuscript_for(scope)
        if ms is None:
            continue
        parts = [PartOffer(scope, ch.id, ch.number, ch.title or "", cards_by[ch.id],
                           decks_by.get(ch.id, []))
                 for ch in ms.chapters if ch.id in cards_by]
        if parts:
            out.scopes.append(ScopeOffer(scope, project.scope_label(scope), parts))
    return out


def anything(project: Any) -> bool:
    """At least one card the shared Studio could give a new video series."""
    try:
        return bool(candidates(project).cards())
    except Exception as e:                       # noqa: BLE001 — no offer
        print(f"[studio series] {e}")
        return False


# ── The plan ───────────────────────────────────────────────────────────

@dataclass
class VideoPlan:
    title: str
    scope: Optional[str]              # the part's subproject (None: the first)
    source_id: str                    # the part it is made from
    cards: List[str] = field(default_factory=list)
    decks: List[str] = field(default_factory=list)


@dataclass
class SeriesPlan:
    name: str
    videos: List[VideoPlan] = field(default_factory=list)
    loose: List[str] = field(default_factory=list)
    lines_lost: List[str] = field(default_factory=list)   # hop ids: one end moves, one stays
    not_offered: List[NotOffered] = field(default_factory=list)

    def cards(self) -> List[str]:
        return [c for v in self.videos for c in v.cards] + list(self.loose)

    def decks(self) -> List[str]:
        return [d for v in self.videos for d in v.decks]

    def empty(self) -> bool:
        return not self.cards()


def _part_word(project: Any, scope: Optional[str]) -> str:
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, scope):
            return pk.word(project, "chapter", capital=True)
    except Exception:                            # noqa: BLE001
        return "Part"


def offered_name(project: Any) -> str:
    """The name offered for the new subproject, as J.2 offers one."""
    try:
        from src.ui import subproject_words
        name = subproject_words.offered_name(project, SERIES_KIND)
    except Exception:                            # noqa: BLE001
        name = ""
    return name or "Video series 1"


def plan(project: Any, ticked: Optional[Iterable[str]] = None,
         name: Optional[str] = None) -> SeriesPlan:
    """What ``make`` would do for the ticked parts (chapter ids, and
    ``LOOSE`` for the cards tied to no part; None: everything offered).
    Changes nothing."""
    cands = candidates(project)
    picked = None if ticked is None else set(ticked)
    out = SeriesPlan(name=(name or "").strip() or offered_name(project),
                     not_offered=list(cands.not_offered))
    names = {s.scope: s.name for s in cands.scopes}
    for part in cands.parts():
        if picked is not None and part.chapter_id not in picked:
            continue
        title = part.title.strip() or f"{_part_word(project, part.scope)} {part.number}"
        out.videos.append(VideoPlan(title, part.scope, part.chapter_id, list(part.cards),
                                    list(part.decks)))
    seen: Dict[str, int] = {}
    for v in out.videos:
        seen[v.title.casefold()] = seen.get(v.title.casefold(), 0) + 1
    for v in out.videos:
        if seen[v.title.casefold()] > 1:
            v.title = f"{v.title} ({names.get(v.scope) or project.scope_label(v.scope)})"
    if picked is None or LOOSE in picked:
        out.loose = list(cands.loose)
    moving = set(out.cards())
    shared = _shared(project)
    if shared is not None and moving:
        have = {c.id for c in shared.scenes}
        for hop in shared.hops:
            a, b = hop.from_scene_id in moving, hop.to_scene_id in moving
            if a != b and hop.from_scene_id in have and hop.to_scene_id in have:
                out.lines_lost.append(hop.id)
    return out


# ── The making ─────────────────────────────────────────────────────────

@dataclass
class SeriesResult:
    sid: str
    name: str
    videos: List[Tuple[str, str, str]] = field(default_factory=list)   # (video id, source id, title)
    unlinked: List[Tuple[str, str]] = field(default_factory=list)      # (video id, source id)
    linked: List[Tuple[str, str]] = field(default_factory=list)
    ties: List[Tuple[str, str, Optional[str], Optional[int], str, Optional[int]]] = \
        field(default_factory=list)   # (list, id, old chapter, old number, new chapter, new number)
    loose: List[str] = field(default_factory=list)
    active_before: Optional[str] = None          # the shared Studio's part last worked on, if cleared
    notes: Dict[str, Tuple[str, str]] = field(default_factory=dict)   # card id → (scope, chapter)
    pins: Dict[str, str] = field(default_factory=dict)
    order: Dict[str, List[str]] = field(default_factory=dict)
    loose_hops: List[str] = field(default_factory=list)
    side: Dict[str, Tuple[Optional[bytes], Optional[bytes]]] = field(default_factory=dict)
    undone: bool = False


# Each step goes through these, so a test can make one fail part-way.
def _add_part(ms: Any, title: str) -> Any:
    """A new, empty part at the end, as the editor's ＋ makes one
    (``ManuscriptEditor._add_chapter``): no file is written here."""
    from src.models.project import Chapter
    ch = Chapter(id=str(uuid.uuid4()), number=len(ms.chapters) + 1, title=title,
                 folder_root=ms.folder_root)
    ms.chapters.append(ch)
    return ch


def _link(project: Any, video_id: str, source_id: str) -> bool:
    from src.data import adapted_from
    return adapted_from.link(project, video_id, source_id)


def _side_paths(project: Any) -> List[Path]:
    from src.data import plot_store, studio_store, subproject_store
    from src.models import project_kind as pk
    return [p for p in (pk.kind_path(project), studio_store.path(project),
                        plot_store.path(project), subproject_store.path(project))
            if p is not None]


def _read_bytes(path: Path) -> Optional[bytes]:
    try:
        return path.read_bytes() if path.is_file() else None
    except OSError:
        return None


def _put_bytes(path: Path, data: Optional[bytes]) -> None:
    """A side file put back exactly (or removed, if it was not there)."""
    if data is None:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _lists(studio: Any) -> Dict[str, List[Any]]:
    return {name: getattr(studio, name) for name in ("scenes", "hops") + DECK_LISTS}


def _find(project: Any, list_name: str, oid: str) -> Any:
    from src.models import subproject_studios as sps
    for _scope, st in sps.every(project):
        for obj in getattr(st, list_name, []) or []:
            if obj.id == oid:
                return obj
    return None


def _check(project: Any, p: SeriesPlan, shared: Any) -> None:
    """The plan still fits the Studio (nothing moved since the preview)."""
    if shared is None:
        raise SeriesError(CHANGED)
    cards = {c.id: c for c in shared.scenes}
    decks = {d.id: d for name in DECK_LISTS for d in getattr(shared, name)}
    for v in p.videos:
        if project.find_chapter(v.source_id) is None:
            raise SeriesError(CHANGED)
        for cid in v.cards:
            if cid not in cards or (cards[cid].chapter_id or "") != v.source_id:
                raise SeriesError(CHANGED)
        for did in v.decks:
            if did not in decks or (decks[did].chapter_id or "") != v.source_id:
                raise SeriesError(CHANGED)
    for cid in p.loose:
        if cid not in cards:
            raise SeriesError(CHANGED)


def make(project: Any, p: SeriesPlan) -> SeriesResult:
    """Make the video series ``p`` describes. Everything or nothing."""
    from src.models import project_kind as pk
    from src.models import subproject_studios as sps
    if project is None or not getattr(project, "project_path", ""):
        raise SeriesError(UNSAVED)
    if p.empty():
        raise SeriesError(CHANGED)
    shared = _shared(project)
    _check(project, p, shared)
    result = SeriesResult(sid="", name=p.name)
    for path in _side_paths(project):
        result.side[str(path)] = (_read_bytes(path), None)
    result.pins = dict(sps.pins(project))
    result.order = {name: [x.id for x in lst] for name, lst in _lists(shared).items()}
    result.loose_hops = [h.id for h in project._loose_hops]          # noqa: SLF001
    try:
        sp = project.create_subproject(p.name)                        # 1. its own Studio (B.1)
        result.sid = sp.id
        if not pk.set_manuscript_kind(project, sp.id, SERIES_KIND):
            raise SeriesError("its kind could not be saved")
        for v in p.videos:                                            # 2. a Video each, empty
            ch = _add_part(sp.manuscript, v.title)
            result.videos.append((ch.id, v.source_id, v.title))
        project._normalize_manuscript_roots()                          # noqa: SLF001
        for vid, src, _t in result.videos:                             # 3. Adapted from
            from src.data import adapted_from
            if not adapted_from.can_link(project, vid, src):
                result.unlinked.append((vid, src))
                continue
            if not _link(project, vid, src):
                raise SeriesError("an Adapted from link could not be saved")
            result.linked.append((vid, src))
        numbers = {ch.id: ch.number for ch in sp.manuscript.chapters}
        by_source = {src: vid for vid, src, _t in result.videos}
        moving_cards = {cid: v.source_id for v in p.videos for cid in v.cards}
        moving_decks = {did: v.source_id for v in p.videos for did in v.decks}
        for card in shared.scenes:                                     # 4. the ties
            if card.id in moving_cards:
                vid = by_source[moving_cards[card.id]]
                new_num = numbers[vid] if card.chapter_number is not None else None
                result.ties.append(("scenes", card.id, card.chapter_id, card.chapter_number,
                                    vid, new_num))
                card.chapter_id = vid
                if new_num is not None:
                    card.chapter_number = new_num
        for name in DECK_LISTS:
            for deck in getattr(shared, name):
                if deck.id in moving_decks:
                    vid = by_source[moving_decks[deck.id]]
                    result.ties.append((name, deck.id, deck.chapter_id, None, vid, None))
                    deck.chapter_id = vid
        if (shared.active_chapter_id or "") in by_source:
            result.active_before = shared.active_chapter_id
            shared.active_chapter_id = ""
        from src.data import studio_sources                            # 5. where the text is
        noted = studio_sources.stored(project)
        notes = []
        for v in p.videos:
            key = studio_sources._key(v.scope)                         # noqa: SLF001
            for oid in list(v.cards) + list(v.decks):
                if oid not in noted:
                    notes.append((oid, key, v.source_id))
                    result.notes[oid] = (key, v.source_id)
        if notes and not studio_sources.note_all(project, notes):
            raise SeriesError("the notes of where each card's text is could not be saved")
        own = sps.of(project, sp.id)                                   # 6. the loose cards
        for card in list(shared.scenes):
            if card.id in set(p.loose):
                shared.scenes.remove(card)
                own.scenes.append(card)
                result.loose.append(card.id)
        for k, v in sps.look_of(shared).items():                       # 7. the look
            if k != "active_chapter_id":
                setattr(own, k, v)
        sps.resplit(project)                                           # 8. split again
        for path in _side_paths(project):
            result.side[str(path)] = (result.side.get(str(path), (None, None))[0],
                                      _read_bytes(path))
        return result
    except Exception as e:
        _roll_back(project, result)
        if isinstance(e, SeriesError):
            raise
        raise SeriesError(str(e) or type(e).__name__) from e


# ── Putting it back ────────────────────────────────────────────────────

def _in_order(items: List[Any], order: List[str]) -> List[Any]:
    at = {i: n for n, i in enumerate(order)}
    known = sorted((x for x in items if x.id in at), key=lambda x: at[x.id])
    return known + [x for x in items if x.id not in at]


def _memory_back(project: Any, result: SeriesResult) -> None:
    """The project in memory as it was: ties, the part last worked on, the
    subproject and its Studio and plot gone, the pins and every list's
    order. A card added to the series' Studio since goes to the shared
    one, at the end: nothing is lost."""
    from src.models import subproject_plots as plots
    from src.models import subproject_studios as sps
    for list_name, oid, old, old_num, new, new_num in result.ties:
        obj = _find(project, list_name, oid)
        if obj is None or (obj.chapter_id or "") != new:
            continue                                 # deleted or tied elsewhere since: left
        obj.chapter_id = old
        if list_name == "scenes" and new_num is not None and obj.chapter_number == new_num:
            obj.chapter_number = old_num
    sid = result.sid
    if sid:
        project.subprojects = [s for s in project.subprojects if s.id != sid]
        project.drafts = [d for d in project.drafts if d.subproject_id != sid]
        try:
            project._own_plots.pop(sid, None)             # noqa: SLF001
            project._plot_shared.pop(sid, None)           # noqa: SLF001
            plots.settle(project)
        except Exception as e:                           # noqa: BLE001
            print(f"[studio series] the plot could not be taken away: {e}")
        sps.sync(project)                                # its cards fold back first
        sps.forget(project, [sid])
        project._normalize_manuscript_roots()             # noqa: SLF001
    pins = sps.pins(project)
    pins.clear()
    pins.update(result.pins)
    sps._rebuild(project)                                # noqa: SLF001
    shared = project._shared_studio                      # noqa: SLF001
    if shared is not None:
        if result.active_before is not None and not shared.active_chapter_id:
            shared.active_chapter_id = result.active_before
        for name, lst in _lists(shared).items():
            ordered = _in_order(lst, result.order.get(name, []))
            if [id(x) for x in ordered] != [id(x) for x in lst]:
                setattr(shared, name, ordered)
    project._loose_hops = _in_order(project._loose_hops, result.loose_hops)   # noqa: SLF001
    sps.settle(project)


def _roll_back(project: Any, result: SeriesResult) -> None:
    """A step failed: everything put back as it was before ``make``."""
    from src.models import project_kind as pk
    try:
        _memory_back(project, result)
    except Exception as e:                               # noqa: BLE001
        print(f"[studio series] could not put the project back in memory: {e}")
    for path, (before, _after) in result.side.items():
        try:
            if _read_bytes(Path(path)) != before:
                _put_bytes(Path(path), before)
        except Exception as e:                           # noqa: BLE001
            print(f"[studio series] could not put {Path(path).name} back: {e}")
    pk.forget(project)


def _json(path: Path) -> Any:
    from src.data import safe_store
    return safe_store.load(path, None, expect=dict)


def _finish(path: Path, before: Optional[bytes]) -> None:
    """After taking out only what the make put in: a file the make created
    that now says nothing is removed; one that says what it said before
    gets its bytes back."""
    data = _json(path)
    if not isinstance(data, dict):
        return
    if before is None:
        rest = {k: v for k, v in data.items() if k not in ("version", "format_version")}
        if not any(v not in ({}, [], None) for v in rest.values()):
            _put_bytes(path, None)
        return
    try:
        if json.loads(before.decode("utf-8")) == data:
            _put_bytes(path, before)
    except Exception:                                    # noqa: BLE001 — left as it is
        pass


def _take_out(project: Any, path: Path, result: SeriesResult) -> None:
    """A side file changed since the make (a save, another change): take
    out only what the make put in."""
    from src.data import plot_store, runtime, safe_store, studio_store
    from src.models import project_kind as pk
    sid = result.sid
    video_ids = {vid for vid, _s, _t in result.videos}
    if path == pk.kind_path(project):
        if sid and pk.own_kind(project, sid) is not None:
            pk.set_manuscript_kind(project, sid, None)

        def change(data):
            part = data.get("adapted_from")
            if isinstance(part, dict):
                part = {k: v for k, v in part.items() if k not in video_ids}
                if part:
                    data["adapted_from"] = part
                else:
                    data.pop("adapted_from", None)
        runtime._update(project, change)                  # noqa: SLF001
        pk.forget(project)
    elif path == studio_store.path(project):
        def fn(data):
            src = data.get("sources")
            if isinstance(src, dict):
                for cid, (scope, chapter) in result.notes.items():
                    e = src.get(cid)
                    if isinstance(e, dict) and e.get("scope") == scope and e.get("chapter") == chapter:
                        src.pop(cid)
                if not src:
                    data.pop("sources", None)
            if isinstance(data.get("studios"), dict):
                data["studios"].pop(sid, None)
            if isinstance(data.get("cards"), dict):
                data["cards"] = {k: v for k, v in data["cards"].items() if v != sid}
        studio_store.change(project, fn)
    elif path == plot_store.path(project):
        data = _json(path)
        if isinstance(data, dict) and isinstance(data.get("plots"), dict) and sid in data["plots"]:
            data["plots"].pop(sid, None)
            safe_store.save(path, data)
    else:
        return


def _has_text(project: Any, result: SeriesResult) -> List[str]:
    """The titles of the Videos that have text now (in memory or saved)."""
    out = []
    root = Path(project.project_path).parent if getattr(project, "project_path", "") else None
    for vid, _src, title in result.videos:
        ch = project.find_chapter(vid)
        if ch is None:
            continue
        text = (ch.content or "").strip()
        if not text and root is not None and ch.folder_path:
            for f in sorted((root / ch.folder_path).glob("revision_*.md")):
                try:
                    if f.read_text(encoding="utf-8").strip():
                        text = "saved"
                        break
                except (OSError, UnicodeDecodeError):
                    text = "unreadable"                  # cannot tell: kept
                    break
        if text:
            out.append(ch.title or title)
    return out


def undo(project: Any, result: SeriesResult, *,
         project_file: Optional[str] = None) -> Tuple[bool, str]:
    """Take the series away again: every tie, note, link and the look put
    back, and the new subproject dropped. Refused, changing nothing, once
    a Video has text, or while the series is open. When the series was
    saved (its folder is on disk) the project is saved, then its folder
    (empty Videos only) removed, so no orphan is found at the next open.
    Returns (done, a sentence)."""
    from src.models import project_kind as pk
    from src.models.project import SUBPROJECTS_DIR, _remove_tree
    if project is None or result is None or result.undone:
        return False, ""
    sp = project.get_subproject(result.sid)
    name = sp.name if sp is not None else result.name
    if sp is not None:
        texts = _has_text(project, result)
        if texts:
            which = ", ".join(HAS_TEXT.format(title=t) for t in texts)
            return False, REFUSED_TEXT.format(name=name, which=which)
        if project.active_subproject_id == result.sid:
            return False, REFUSED_OPEN.format(name=name)
    # The side files first, while the Videos are still in the project.
    for path, (before, after) in result.side.items():
        p = Path(path)
        try:
            if _read_bytes(p) == after:
                if after != before:
                    _put_bytes(p, before)
            else:
                _take_out(project, p, result)
                _finish(p, before)
        except Exception as e:                           # noqa: BLE001
            print(f"[studio series] could not put {p.name} back: {e}")
    pk.forget(project)
    _memory_back(project, result)
    result.undone = True
    folder = None
    if getattr(project, "project_path", "") and result.sid:
        folder = Path(project.project_path).parent / SUBPROJECTS_DIR / result.sid
    if folder is not None and folder.is_dir():
        project.save_project(project_file or project.project_path)
        _remove_tree(folder)
    elif project_file:
        project.save_project(project_file)
    return True, UNDONE.format(name=name)


def summary(p: SeriesPlan) -> Dict[str, int]:
    """Counts for a preview: videos, cards, decks, loose cards, lines that
    will no longer be drawn, cards that stay."""
    return {"videos": len(p.videos), "cards": len(p.cards()), "decks": len(p.decks()),
            "loose": len(p.loose), "lines_lost": len(p.lines_lost),
            "not_offered": len(p.not_offered)}


__all__ = ["Candidates", "NotOffered", "PartOffer", "ScopeOffer", "SeriesError", "SeriesPlan",
           "SeriesResult", "VideoPlan", "anything", "candidates", "make", "plan", "undo",
           "sidebar_order", "offered_name", "summary", "LOOSE"]

