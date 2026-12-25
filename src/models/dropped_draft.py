"""A dropped draft of the manuscript, kept whole and put back (LF.25).

A draft lives only in the project file. Before it leaves the project,
``draft_versions.drop`` has :func:`keep` write all of it in one file,
``deleted.json``, in the folder ``_deleted/draft_<time>`` (where LF.18 puts the
versions that have no chapter to go to), whole or not at all. Beside what every
such file has (``deleted_store``), it holds::

    {"what": "draft", "scope": null, "from": "",     the subproject it is a draft of
     "chapters": 3, "went_home": 2,                  the chapters whose versions went to the manuscript's
     "order": ["d1", "d2"], "whole": {…}}            the drafts it stood among; the draft, words and all

:func:`put_back` puts it in the project's drafts again. Versions that went to the
manuscript's chapters stay there. A ``draft_`` folder with no such file is from
before this: only versions are in it, and there is no draft to put back.

``deleted_store`` lists it; ``src/ui/dropped_things.py`` has the words. No Qt.
"""

from __future__ import annotations

import copy
import json
import re
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, List, Optional

from src.data import safe_store
from src.models import deleted_store as store
from src.models import draft_versions
from src.models.folder_moves import Refused

#: ``draft_20261224_181500``, a subproject's id before it, ``_2`` after it when taken.
_NAME = re.compile(r"^(?:(?P<whose>.+)_)?draft_(?P<when>\d{8}_\d{6})(?:_\d+)?$")


def keep(project: Any, draft: Any, place: Path, went_home: int, now: datetime) -> None:
    """The whole of ``draft`` written in ``place``; whatever stops it is raised."""
    record = {
        "format": store.FORMAT, "what": store.DRAFT, "deleted_at": store._iso(now), "title": draft.name,
        "number": next((i for i, d in enumerate(project.drafts, 1) if d is draft), 1),
        "words": sum(len((c.content or "").split()) for c in draft.chapters), "changed": store._iso(_changed(draft)),
        "scope": draft.subproject_id, "from": store._name_of(project, draft.subproject_id, None),
        "chapters": len(draft.chapters), "went_home": went_home, "order": [d.id for d in project.drafts],
        "whole": draft.model_dump(mode="json")}
    safe_store.write_text(place / store.RECORD, json.dumps(record, indent=1))


def _changed(draft: Any) -> datetime:
    """The newest change to a chapter of it. (Its own ``updated_at`` moves when it is only looked at.)"""
    times = [t for c in draft.chapters for t in (c.updated_at, *(r.timestamp for r in c.revisions))]
    return max((t.replace(tzinfo=None) for t in times), default=draft.created_at)


def row(folder: Path, home: Path) -> Optional[store.Deleted]:
    """What ``folder`` of ``_deleted`` is in the window's list; None when it is no dropped draft's."""
    name = _NAME.match(folder.name)
    d = store.Deleted(folder.relative_to(home).as_posix(), "", what=store.DRAFT)
    if name:
        d.scope, d.deleted_at = name["whose"], store._time(name["when"], "%Y%m%d_%H%M%S")
    record = store.read_record(folder, d)
    if record is not None:
        try:
            if record["what"] != store.DRAFT:
                return None
            d.scope, d.name, d.chapters = record["scope"], record["from"], int(record["chapters"])
            d.went_home = int(record["went_home"])
            store.fill(d, record)
            record["order"], record["whole"]["id"]
            d.record = record
        except (KeyError, TypeError, ValueError) as e:
            print(f"[deleted] {folder / store.RECORD} cannot be read: {e}")
            d.problem = store.UNREADABLE
    elif not d.problem:                                    # from before LF.25: versions, and no draft
        chapters = [f for f in store._folders(folder) if store._versions(f)] if name else []
        if not chapters:
            return None
        d.what, d.chapters = store.VERSIONS, len(chapters)
        d.words = sum(len((store._read(f / f"revision_{n:03d}.md") or "").split())
                      for f in chapters for n in store._versions(f))
    return d


def in_the_way(project: Any, d: Any) -> Any:
    """The draft it would take the place of: one with its id, or one of the
    same manuscript with its name."""
    mine = d.record["whole"]["id"]
    return next((x for x in project.drafts if x.id == mine), None) or next(
        (x for x in project.drafts if x.subproject_id == d.scope and store.alike(x.name, d.title)), None)


def dated(project: Any, d: Any) -> str:
    return store.dated_title(d, {x.name for x in project.drafts})


def put_back(project: Any, d: Any, save: Callable[[], Any], answer: str = "") -> Any:
    """``d`` in the project's drafts again: the draft. ``answer`` and ``save``
    as for ``deleted_store.put_back``. :class:`Refused`: all is as it was."""
    home, was, there = store._home(project), project.drafts, in_the_way(project, d)
    if there is not None and answer not in (store.REPLACE, store.KEEP_BOTH):
        raise ValueError("one is in the way, and nothing was answered")
    new = _draft(d)
    if there is not None and answer == store.KEEP_BOTH:
        new.name = dated(project, d)
        there = None
    dropped, before = None, project.updated_at
    if there is not None:
        dropped = draft_versions.drop(project, there, False)      # refused: nothing has changed
    now = [x for x in was if x is not there]
    ids_of_its_own(project, new, now)
    now.insert(was.index(there) if there is not None else store.place(
        new.id, d.record["order"], d.number, [x.id for x in now]), new)
    project.drafts = now
    why = save()
    if why and store.written(project, before) is not True:
        project.drafts = was
        if dropped is not None:
            dropped.back()
        raise Refused(str(why), unsaved=True)
    _let_go_of_the_copies(home / d.folder, new)
    return new


def _draft(d: Any) -> Any:
    from src.models.project import ManuscriptDraft
    try:
        return ManuscriptDraft(**copy.deepcopy(d.record["whole"]))
    except (TypeError, ValueError) as e:
        raise Refused(str(e)) from e


def ids_of_its_own(project: Any, new: Any, others: List[Any]) -> None:
    """What the app keeps by an id stays with the one that has it now."""
    if any(x.id == new.id for x in others):
        new.id = str(uuid.uuid4())[:8]
    taken = {c.id for x in others for c in x.chapters} | {c.id for _s, c in project.all_chapters()}
    for c in new.chapters:
        if c.id in taken:
            c.id = str(uuid.uuid4())[:8]


def _let_go_of_the_copies(folder: Path, draft: Any) -> None:
    """The draft is whole in the project file. Its record goes, and the files of
    versions that had no chapter, when their words are the draft's; any other stays."""
    if not store._unlink(folder / store.RECORD):
        return
    held = {store._lines(w) for c in draft.chapters for w in (c.content, *(r.content for r in c.revisions))}
    for room in store._folders(folder):
        for n in store._versions(room):
            path = room / f"revision_{n:03d}.md"
            if store._lines(store._read(path)) in held:
                store._unlink(path)
        store._rmdir(room)
    store._rmdir(folder)


def undo(place: Path, made: bool) -> None:
    """The folder a drop just made goes: the draft is in the project, with all that is in it."""
    shutil.rmtree(place, ignore_errors=True)
    if made:
        store._rmdir(place.parent)
