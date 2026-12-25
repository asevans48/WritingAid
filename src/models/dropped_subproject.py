"""A dropped subproject, kept whole and put back (LF.25).

``WriterProject.delete_subproject`` saves the project without it, then moves its
folder to ``subprojects/_deleted/<id>_<time>``. Its ``subproject.json`` has its
manuscript as the project file had it, and nothing of its drafts but their ids.
So before anything changes :func:`keep` writes ``deleted.json`` in its folder,
whole or not at all. Beside what every such file has (``deleted_store``)::

    {"what": "subproject", "scope": "a1b2c3d4", "chapters": 3,
     "order": [ids], "draft_order": [ids],         what it, and its drafts, stood among
     "whole": {…}, "drafts": [{…}],                as the project file held them
     "links": {chapter id: {…}},                   its chapters' Adapted-from links
     "plot": {…}, "plot_shared": …, "studio": {…}}   as in ``subproject.json``

:func:`put_back` moves the folder back and puts all of it in the project again.
What is kept elsewhere by its id never went: its plot and its Studio's look
(``<project>.plots.json``, ``.studios.json``), its kind, its groups. Its Studio
cards stay in the project file, which says whose each is: they go back to it.
One dropped before this has no ``deleted.json``: its drafts are gone.

**A folder in ``subprojects/`` with a ``deleted.json``** and no subproject in the
project is one whose drop, or whose putting back, was stopped part way. It is
listed as deleted, and an opening does not recover it: that would be without its
drafts. A save takes the file out of the folder of a subproject that is there. No Qt.
"""

from __future__ import annotations

import copy
import json
import os
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.data import safe_store
from src.models import deleted_store as store
from src.models import draft_versions, dropped_draft, folder_moves
from src.models.folder_moves import DELETED_DIR, Refused
from src.models.project import SUBPROJECT_SIDECAR, SUBPROJECTS_DIR, Subproject, WriterProject

_NAME = re.compile(r"^(?P<id>.+?)_(?P<when>\d{8}_\d{6})(?:_\d+)?$")


# ── Keeping ────────────────────────────────────────────────────────────

@dataclass
class Kept:
    """What :func:`keep` did, for when the drop after it fails."""
    record: Path
    made: List[Path] = field(default_factory=list)       # folders made for one with none

    def undo(self) -> None:
        store._unlink(self.record)
        for folder in reversed(self.made):
            store._rmdir(folder)


def keep(project: Any, sub: Any, home: Any) -> Kept:
    """All of ``sub`` that is only in the project file, written in its folder.
    :class:`Refused`, with nothing changed, when it could not be."""
    from src.data import plot_store, studio_store
    from src.models import subproject_studios as studios
    home, now = Path(home), datetime.now()
    folder = home / SUBPROJECTS_DIR / sub.id
    kept = Kept(folder / store.RECORD, [f for f in (folder.parent, folder) if not f.is_dir()])
    try:
        if not home.is_dir():
            raise FileNotFoundError(f"The project's folder is not there ({home})")
        chapters = sub.manuscript.chapters
        _write_words(project, chapters, home)
        studios.settle_pins(project)                      # which cards are its own, tied to no chapter
        whole = sub.model_dump(mode="json")
        own = f"{SUBPROJECTS_DIR}/{sub.id}/"
        whole["manuscript"]["chapters"] = [
            store._as_filed(c, home) if (c.folder_path or "").startswith(own) else _words_and_all(c, home)
            for c in chapters]
        links = {c.id: store._links(project, c.id) for c in chapters}
        record = {
            "format": store.FORMAT, "what": store.SUBPROJECT, "deleted_at": store._iso(now), "title": sub.name,
            "number": next((i for i, s in enumerate(project.subprojects, 1) if s is sub), 1),
            "words": sum(len((c.content or "").split()) for c in chapters),
            "changed": store._iso(max([t for t in (store._changed(home / c.folder_path) for c in chapters
                                                   if c.folder_path) if t], default=now)),
            "scope": sub.id, "chapters": len(chapters), "order": [s.id for s in project.subprojects],
            "draft_order": [d.id for d in project.drafts], "links": {k: v for k, v in links.items() if v},
            "whole": whole, "drafts": [d.model_dump(mode="json") for d in project.drafts_for_scope(sub.id)],
            **plot_store.sidecar_part(project, sub.id, folder / SUBPROJECT_SIDECAR),
            **studio_store.sidecar_part(project, sub.id, folder / SUBPROJECT_SIDECAR)}
        safe_store.write_text(kept.record, json.dumps(record, indent=1, default=str))
    except Exception as e:                                # noqa: BLE001 - whatever stopped it, it stays
        kept.undo()
        raise e if isinstance(e, Refused) else Refused(folder_moves._why(e, home)) from e
    return kept


def _write_words(project: Any, chapters: List[Any], home: Path) -> None:
    """What is not in a file yet, written as a save writes it."""
    store.write_typed(chapters, home)
    new = [c for c in chapters if (c.content or c.revisions)
           and not (c.folder_path and (home / c.folder_path).is_dir())]
    if new:
        folder_moves.own_places(project, home)
        for c in new:
            c.save_content_to_file(home)


def _words_and_all(c: Any, home: Path) -> Dict[str, Any]:
    """A chapter whose folder is not in the subproject's own: that folder stays
    where it is, and the record has the words."""
    mine = copy.deepcopy(c)
    draft_versions.read_in(mine, home)
    mine.folder_path = ""
    mine.file_path = None
    for rev in mine.revisions:
        rev.file_path = ""
    return mine.model_dump(mode="json")


def _free(home: Path, sid: str) -> Path:
    from src.data.chapter_move import _numbered
    place = home / SUBPROJECTS_DIR / DELETED_DIR / f"{sid}_{datetime.now():%Y%m%d_%H%M%S}"
    return _numbered(place) if os.path.lexists(place) else place


def put_aside(home: Any, sid: str, way: Optional[folder_moves._Way] = None) -> None:
    """The folder of ``sid`` moved to ``subprojects/_deleted``: one rename, that
    happens or does not (an error). ``way``: it can be undone with others."""
    place = _free(Path(home), sid)
    place.parent.mkdir(parents=True, exist_ok=True)
    (way or folder_moves._Way()).go(Path(home) / SUBPROJECTS_DIR / sid, place)


# ── What is there ──────────────────────────────────────────────────────

def rows(project: Any, home: Path) -> List[store.Deleted]:
    """The dropped subprojects, for the window's list."""
    room, here = home / SUBPROJECTS_DIR, {s.id for s in project.subprojects}
    stopped = [f for f in store._folders(room) if f.name not in here and (f / store.RECORD).is_file()]
    found = [d for d in (_row(f, home) for f in store._folders(room / DELETED_DIR) + stopped) if d is not None]
    for d in found:
        if d.record is None and not d.problem and d.scope in here:       # LF.34: its folder may be the project's only one
            d.held = store.USED
    return found


def _row(folder: Path, home: Path) -> Optional[store.Deleted]:
    name = _NAME.match(folder.name)
    d = store.Deleted(folder.relative_to(home).as_posix(), "", what=store.SUBPROJECT)
    if name:
        d.scope, d.deleted_at = name["id"], store._time(name["when"], "%Y%m%d_%H%M%S")
    record = store.read_record(folder, d)
    if d.problem:
        return d
    try:
        if record is not None:
            if record["what"] != store.SUBPROJECT:
                return None
            store.fill(d, record)
            d.scope, d.chapters, d.drafts = record["scope"], int(record["chapters"]), len(record["drafts"])
            d.kind = record["whole"]["kind"]
            record["whole"]["manuscript"]["chapters"], record["order"], record["draft_order"]
            d.record = record
        elif name and (folder / SUBPROJECT_SIDECAR).is_file():       # from before LF.25
            old = json.loads((folder / SUBPROJECT_SIDECAR).read_text(encoding="utf-8"))
            whole = old["subproject"]
            if whole.get("id") != d.scope:
                d.held = store.UNSURE                     # another's file: not as the app left it
            chapters = whole["manuscript"]["chapters"]
            d.title, d.kind, d.drafts = str(whole["name"]), whole["kind"], len(old.get("draft_ids") or [])
            d.chapters, d.words = len(chapters), sum(int(c.get("word_count") or 0) for c in chapters)
            d.changed = max([t for t in map(store._changed, store._folders(folder / "chapters")) if t], default=None)
        elif not name or not store._folders(folder / "chapters"):
            return None                                   # nothing the app dropped
        else:
            d.problem = store.UNREADABLE                  # chapters, and nothing that says whose
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"[deleted] what was kept in {folder} cannot be read: {e}")
        d.problem = store.UNREADABLE
    return d


def in_the_way(project: Any, d: Any) -> Any:
    """The subproject it would take the place of: one with its id, or its name."""
    return project.get_subproject(d.scope) or next(
        (s for s in project.subprojects if store.alike(s.name, d.title)), None)


def dated(project: Any, d: Any) -> str:
    return store.dated_title(d, {s.name for s in project.subprojects} | {project.get_main_manuscript().title})


# ── Putting back ───────────────────────────────────────────────────────

class _Was:
    """The project's subprojects, drafts, plots and Studios before a put back."""

    def __init__(self, project: Any):
        from src.models import subproject_plots, subproject_studios
        subproject_plots.sync(project)
        subproject_studios.sync(project)
        subproject_studios.settle_pins(project)
        self.project, self.active = project, project.active_subproject_id
        self.subprojects, self.drafts = project.subprojects, project.drafts
        self.held = {n: dict(getattr(project, n)) for n in ("_own_plots", "_plot_shared", "_studios")}
        self.entries = copy.deepcopy(project._studio_entries)

    def put_back(self) -> None:
        from src.models import subproject_studios as studios
        p = self.project
        p.subprojects, p.drafts = self.subprojects, self.drafts
        p._normalize_manuscript_roots()
        p._plot_shared, p._own_plots, p._studio_entries = (
            self.held["_plot_shared"], self.held["_own_plots"], self.entries)
        studios.split_loaded(p)                           # cards leave a Studio before it goes
        p._studios = self.held["_studios"]
        studios.split_loaded(p)
        if p.active_subproject_id != self.active:
            p.activate_subproject(self.active)


def put_back(project: Any, d: Any, save: Callable[[], Any], answer: str = "") -> Any:
    """``d`` in the project again, with its drafts: the subproject. ``answer``
    and ``save`` as for ``deleted_store.put_back``. :class:`Refused`: all is as it
    was; or, not ``back``, the project has what the disk would leave it with."""
    from src.data import adapted_from
    home, there = store._home(project), in_the_way(project, d)
    if there is not None and answer not in (store.REPLACE, store.KEEP_BOTH):
        raise ValueError("one is in the way, and nothing was answered")
    new, drafts, held = _made(d, home)
    if there is not None and answer == store.KEEP_BOTH:
        new.name = new.manuscript.title = dated(project, d)
        there = None
    if any(s.id == new.id for s in project.subprojects if s is not there):
        new.id = _fresh(project, home)
    was, before, kept, way = _Was(project), project.updated_at, None, folder_moves._Way()
    src, dst = home / d.folder, home / SUBPROJECTS_DIR / new.id
    ids = {}
    try:
        if there is not None:
            kept = keep(project, there, home)
        if src != dst:
            if os.path.lexists(dst):                      # the one it replaces; or a folder nobody names
                put_aside(home, new.id, way)
            way.go(src, dst)
        ids = _read(project, new, d, home, there)
        _into(project, new, drafts, held, d, there)
    except Exception as e:                                # noqa: BLE001 - whatever stopped it, it goes back
        _undo(was, way, kept, there, src, dst, Refused(folder_moves._why(e, home)), save)
    why = save()
    if why and (done := store.written(project, before)) is not True:
        unsaved = Refused(str(why), unsaved=True)
        if done is None:                                  # the file cannot be read: nothing is renamed by guess
            unsaved.back = False
            raise unsaved
        _undo(was, way, kept, there, src, dst, unsaved, save)
    store._unlink(dst / store.RECORD)
    if there is not None:
        for c in there.manuscript.chapters:
            _quietly(adapted_from.forget_chapter, project, c.id)
        if there.id != new.id:
            _quietly(put_aside, home, there.id)           # if it will not go, its record says it is deleted
    if new.id != d.scope:                                 # what its id had that is not in its record
        from src.models import project_kind
        kind = project_kind.own_kind(project, d.scope)
        if kind:
            _quietly(project_kind.set_manuscript_kind, project, new.id, kind)
    for cid, links in (held.get("links") or {}).items():
        links = {way_: {ids.get(k, k): v for k, v in found.items()} for way_, found in links.items()}
        _quietly(adapted_from.put_links, project, ids.get(cid, cid), links)
    return new


def _quietly(do: Callable, *args: Any) -> None:
    try:
        do(*args)
    except Exception as e:                                # noqa: BLE001 - it is back; this is beside it
        print(f"[deleted] {getattr(do, '__name__', do)}: {e}")


def _made(d: Any, home: Path) -> Any:
    """The subproject, its drafts, and what is kept beside them."""
    try:
        held = d.record or json.loads((home / d.folder / SUBPROJECT_SIDECAR).read_text(encoding="utf-8"))
        raw = copy.deepcopy(held["whole"] if d.record else held["subproject"])
        raw["id"] = d.scope                               # its folder's, as an opening has it
        new = Subproject(**WriterProject._repair_subprojects([raw])[0])
        drafts = [dropped_draft._draft(store.Deleted("", "", record={"whole": x}))
                  for x in (held.get("drafts") or [] if d.record else [])]
        return new, drafts, held
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Refused(folder_moves._why(e, home)) from e


def _fresh(project: Any, home: Path) -> str:
    while True:
        sid = uuid.uuid4().hex[:8]
        if project.get_subproject(sid) is None and not os.path.lexists(home / SUBPROJECTS_DIR / sid):
            return sid


def _read(project: Any, new: Any, d: Any, home: Path, there: Any) -> Dict[str, str]:
    """Its chapters name their folders where they are now, and have their words.
    One whose id a chapter here has gets another: {old: new}."""
    from src.data.chapter_move import _repoint
    ids, was, now = {}, f"{SUBPROJECTS_DIR}/{d.scope}/", f"{SUBPROJECTS_DIR}/{new.id}/"
    taken = {c.id for s, c in project.all_chapters() if there is None or s != there.id}
    new.manuscript.folder_root = new.chapters_root
    for c in new.manuscript.chapters:
        if c.id in taken:
            ids[c.id] = str(uuid.uuid4())
            c.id = ids[c.id]
        if (c.folder_path or "").startswith(was):
            _repoint(c, c.folder_path, now + c.folder_path[len(was):])
            c.load_content_from_file(home)
            if d.record is None:
                c.load_plan_from_file(home)
    return ids


def _into(project: Any, new: Any, drafts: List[Any], held: Dict[str, Any], d: Any, there: Any) -> None:
    """In the project's lists, in its place, with its plot and its Studio."""
    from src.data import plot_store, studio_store
    from src.models import subproject_plots as plots
    from src.models import subproject_studios as studios
    if there is not None and project.active_subproject_id == there.id:
        project.activate_subproject(None)
    subs = [s for s in project.subprojects if s is not there]
    at = project.subprojects.index(there) if there is not None else store.place(
        new.id, held.get("order") or [], d.number, [s.id for s in subs]) if d.record else len(subs)
    subs.insert(at, new)
    mine = [x for x in project.drafts if there is None or x.subproject_id != there.id]
    project.subprojects = subs
    project._normalize_manuscript_roots()
    for draft in drafts:
        old = draft.id
        draft.subproject_id = new.id
        dropped_draft.ids_of_its_own(project, draft, mine)
        order = held["draft_order"]
        mine.insert(store.place(old, order, len(order), [x.id for x in mine]), draft)
    project.drafts = mine
    if there is not None and there.id == new.id:          # what is held under the id is the other one's
        project._own_plots.pop(new.id, None)
        project._plot_shared[new.id] = True
        plot_store.recover_one(project, new.id, held)
    elif new.id not in plots.entries(project):
        stored = (plot_store.load(project).get("plots") or {}).get(new.id)
        plot_store.recover_one(project, new.id, {"plot": stored.get("plot"), "plot_shared": stored.get("shared")}
                               if isinstance(stored, dict) else held)
    studio = held.get("studio")
    if new.id not in studios.entries(project):
        stored = (studio_store.load(project).get("studios") or {}).get(new.id)
        studio = stored if isinstance(stored, dict) else studio
        if isinstance(studio, dict):
            studios.adopt(project, new.id, studio)
    plots.settle(project)
    # By where each card says it belongs. ``resplit`` would first settle it where it
    # is, on the shared board since the drop, and forget that it was this one's.
    studios.split_loaded(project)


def _undo(was: _Was, way: folder_moves._Way, kept: Optional[Kept], there: Any, src: Path, dst: Path,
          refused: Refused, save: Callable[[], Any]) -> None:
    """Every folder where it was, and ``refused`` raised. If the disk will not
    have that, the project has what is in its folders: one in ``_deleted``, or with
    a record in its folder, is in the window's list."""
    was.put_back()
    if way.back():
        if kept is not None:
            kept.undo()
    else:
        refused.back = False
        if there is not None and there.id == dst.name and way.now(dst) != dst:
            p = was.project                               # its folder is in ``_deleted``, with its record
            p.activate_subproject(None)
            p.subprojects = [s for s in p.subprojects if s is not there]
            p.drafts = [x for x in p.drafts if x.subproject_id != there.id]
            from src.models import subproject_studios
            subproject_studios.resplit(p)
            if not refused.unsaved:
                save()
        elif kept is not None:
            kept.undo()
    raise refused
