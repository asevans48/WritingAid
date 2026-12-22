"""Pictures attached, and variations: how they are held (piece PC.10;
points_of_change.md, *(B) Pictures that change*, *Stored*).

A variation is a picture of its own (a ``GeneratedImage`` in the project
file's ``generated_images``, the shape the app writes today) with its own
notes, made from another picture, attached to **what it shows** (the
project, a character, a world element) and to **a point of change** (or The
start). Any picture can be attached the same way. The links are kept in
``<project>.changes.json`` (``change_store``) under ``"pictures"``, by the
picture's id::

    "pictures": {
      "img_42": {"variant_of": "img_17", "notes": "After the fire.",
                 "shows": [{"kind": "world", "section": "places", "id": "pl7"}],
                 "point": "plot:main:ev12", "seed": 1234567,
                 "file": "portrait.png"}
    }

``"file"`` is set for a picture brought in from a file (``bring_in``): its
name inside ``<project folder>/<project stem>_pictures/``, the folder made
at the first copy (question PC (c), answered 20 Dec). The entry's
``image_path`` stays absolute, as every entry's is; the name lets a moved
project, or one saved under a new name, find its own copy (``resolve``).

**Nothing is overwritten or lost** (R5): the writer's file is only read; a
copy never goes over a file already in the folder; deleting a picture
(``forget``) takes away its links only, a variation of it keeps
``variant_of``, and its file is deleted only when no other entry names it
(``may_delete_file``). Every key this version does not know is kept.

Generating a picture writes nothing here: its seed is in the generator's
file name (``generated_<time>_<seed>.png``) and ``seed_of`` reads it there;
``note_seed`` keeps it in the file only once the project already has one.

Reading changes nothing and is safe in a background thread. No Qt.
"""

from __future__ import annotations

import copy
import re
import shutil
import uuid
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from src.data import change_points as cp
from src.data import change_store as store

KEY = "pictures"
FOLDER = "_pictures"
IMPORTED = "imported"                 # ``image_type`` of a picture brought in from a file
PROJECT, CHARACTER, WORLD = "project", "character", "world"

# Why ``bring_in`` made nothing.
SAVE_FIRST, NOT_A_FILE, NOT_COPIED, NOT_KEPT = ("save first", "not a file", "not copied",
                                                "not kept")

_SEED_IN_NAME = re.compile(r"^generated_\d{8}_\d{6}_(\d+)\.[A-Za-z]+$")


# ── Where ──────────────────────────────────────────────────────────────

def folder(project: Any, project_path: Optional[str] = None) -> Optional[Path]:
    """``<project folder>/<project stem>_pictures/`` (it may not exist yet),
    or None for a project not saved."""
    pp = project_path if project_path is not None else (getattr(project, "project_path", "") or "")
    if not pp:
        return None
    p = Path(pp)
    return p.parent / f"{p.stem}{FOLDER}"


def _book(data: Dict[str, Any]) -> Dict[str, Any]:
    raw = data.get(KEY)
    return raw if isinstance(raw, dict) else {}


def _entry(project: Any, image_id: str) -> Dict[str, Any]:
    raw = _book(store.read(project)).get(str(image_id))
    return raw if isinstance(raw, dict) else {}


def _images(project: Any, images: Optional[Iterable[Any]]) -> List[Any]:
    return list(images if images is not None else (getattr(project, "generated_images", None) or []))


# ── The links ──────────────────────────────────────────────────────────

def links_of(project: Any, image_id: str) -> Dict[str, Any]:
    """A picture's links as stored (a copy; ``{}`` when it has none)."""
    return copy.deepcopy(_entry(project, image_id))


def _shows_ok(item: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(item, dict):
        return None
    kind = item.get("kind")
    if kind == PROJECT:
        return {**item, "kind": PROJECT}
    if kind == CHARACTER and item.get("id"):
        return {**item, "id": str(item["id"])}
    if kind == WORLD and item.get("id") and item.get("section"):
        return {**item, "id": str(item["id"]), "section": str(item["section"])}
    return None


def link(project: Any, image_id: str, variant_of: Optional[str] = None,
         notes: Optional[str] = None, shows: Optional[List[Dict[str, Any]]] = None,
         point: Optional[str] = None, seed: Optional[int] = None) -> bool:
    """Set what is given and leave the rest. ``notes=""`` clears the notes,
    ``point=""`` the point, ``shows=[]`` what it shows; ``None`` leaves each
    as it is. ``shows`` items: ``{"kind": "project"}``, ``{"kind":
    "character", "id"}``, ``{"kind": "world", "section", "id"}`` (others are
    left out). False when nothing changed or it could not be written."""
    if not image_id:
        return False
    iid = str(image_id)

    def fn(data):
        book = data.get(KEY, {})
        if not isinstance(book, dict):
            return False
        old = book.get(iid)
        entry = copy.deepcopy(old) if isinstance(old, dict) else {}
        before = copy.deepcopy(entry)
        if variant_of is not None:
            if variant_of:
                entry["variant_of"] = str(variant_of)
            else:
                entry.pop("variant_of", None)
        if notes is not None:
            text = notes.strip()
            if text:
                entry["notes"] = text
            else:
                entry.pop("notes", None)
        if shows is not None:
            got, seen = [], set()
            for item in shows:
                ok = _shows_ok(item)
                key = _shows_key(ok) if ok else None
                if ok and key not in seen:
                    seen.add(key)
                    got.append(ok)
            if got:
                entry["shows"] = got
            else:
                entry.pop("shows", None)
        if point is not None:
            if point and cp.parse(point) is not None:
                entry["point"] = point
            else:
                entry.pop("point", None)
        if seed is not None:
            try:
                entry["seed"] = int(seed)
            except (TypeError, ValueError):
                pass
        if entry == before:
            return False
        book[iid] = entry
        data[KEY] = book
    return store.change(project, fn)


def _shows_key(item: Dict[str, Any]) -> Tuple[str, str, str]:
    return (str(item.get("kind", "")), str(item.get("section", "")), str(item.get("id", "")))


def shows_of(project: Any, image_id: str) -> List[Dict[str, Any]]:
    got = _entry(project, image_id).get("shows")
    return [copy.deepcopy(s) for s in got if _shows_ok(s)] if isinstance(got, list) else []


def point_of(project: Any, image_id: str) -> str:
    """The point a picture is attached at (``""`` when none). One whose
    event is gone or unmarked is still returned: ``given`` says whether it
    is given out."""
    got = _entry(project, image_id).get("point")
    return got if isinstance(got, str) else ""


def notes_of(project: Any, image_id: str) -> str:
    got = _entry(project, image_id).get("notes")
    return got if isinstance(got, str) else ""


def variant_of(project: Any, image_id: str) -> str:
    got = _entry(project, image_id).get("variant_of")
    return got if isinstance(got, str) else ""


# ── Story order ────────────────────────────────────────────────────────

def ranks(project: Any) -> Dict[str, int]:
    """Every point given out, by id, with its place in story order: The
    start 0, then the subprojects' points in Order in the series."""
    out: Dict[str, int] = {cp.START: 0}
    for _key, points in cp.all_in_order(project):
        for p in points:
            out.setdefault(p.id, len(out))
    return out


def _ordered(project: Any, ids: List[str], images: Optional[Iterable[Any]]) -> List[str]:
    """``ids`` in story order of their points; a picture at no point (or at
    one not given out) after them; ties in the gallery's order."""
    if not ids:
        return []
    rank = ranks(project)
    place = {str(getattr(im, "id", "")): i for i, im in enumerate(_images(project, images))}
    last = len(rank) + 1
    return sorted(ids, key=lambda i: (rank.get(point_of(project, i), last), place.get(i, 1 << 30)))


def variations_of(project: Any, image_id: str,
                  images: Optional[Iterable[Any]] = None) -> List[str]:
    """The pictures made from ``image_id`` (their ids), in story order."""
    book = _book(store.read(project))
    ids = [k for k, v in book.items() if isinstance(v, dict) and v.get("variant_of") == str(image_id)]
    have = {str(getattr(im, "id", "")) for im in _images(project, images)}
    return _ordered(project, [i for i in ids if i in have], images)


def showing(project: Any, kind: str, eid: Optional[str] = None, section: Optional[str] = None,
            images: Optional[Iterable[Any]] = None) -> List[str]:
    """Every picture that shows an element (its ids), in story order: the
    project (``kind="project"``), a character, or a world element."""
    want = (kind, str(section or "") if kind == WORLD else "", str(eid or "") if kind != PROJECT else "")
    book = _book(store.read(project))
    have = {str(getattr(im, "id", "")) for im in _images(project, images)}
    ids = [k for k, v in book.items() if k in have and isinstance(v, dict)
           and any(_shows_key(s) == want for s in (v.get("shows") or []) if _shows_ok(s))]
    return _ordered(project, ids, images)


def given(project: Any, point: str) -> bool:
    """Whether ``point`` is The start or a point given out today."""
    return bool(point) and point in ranks(project)


# ── A picture from a file ──────────────────────────────────────────────

def _free_name(where: Path, name: str) -> Path:
    """``name`` in ``where``, or ``stem (2).ext`` and on: never a file there."""
    target = where / name
    if not target.exists():
        return target
    stem, suffix = Path(name).stem, Path(name).suffix
    n = 2
    while True:
        target = where / f"{stem} ({n}){suffix}"
        if not target.exists():
            return target
        n += 1


def bring_in(project: Any, path: Any, images: Optional[List[Any]] = None) -> Tuple[Any, str]:
    """Copy the picture at ``path`` into the project's pictures folder under
    a free name, add a ``GeneratedImage`` (``image_type`` "imported", the
    file's name as its name) to ``images`` (the project's
    ``generated_images`` when not given) and keep its name in the folder in
    ``"pictures"``. The writer's file is only read. Returns ``(image, "")``,
    or ``(None, why)``: SAVE_FIRST for a project not saved, NOT_A_FILE,
    NOT_COPIED, NOT_KEPT (copied, but the changes file could not be written:
    the copy is taken back)."""
    where = folder(project)
    if where is None:
        return None, SAVE_FIRST
    src = Path(str(path or ""))
    if not src.is_file():
        return None, NOT_A_FILE
    try:
        where.mkdir(parents=True, exist_ok=True)
        target = _free_name(where, src.name)
        shutil.copy2(src, target)
    except OSError as e:
        print(f"[pictures] not copied: {e}")
        return None, NOT_COPIED
    from src.models.project import GeneratedImage
    image = GeneratedImage(id=str(uuid.uuid4()), image_path=str(target.resolve()), prompt="",
                           image_type=IMPORTED, display_name=src.name)
    iid = image.id

    def fn(data):
        book = data.get(KEY, {})
        if not isinstance(book, dict):
            return False
        book[iid] = {"file": target.name}
        data[KEY] = book
    if not store.change(project, fn):
        try:
            target.unlink()              # our own copy, made a moment ago
        except OSError:
            pass
        return None, NOT_KEPT
    (images if images is not None else project.generated_images).append(image)
    return image, ""


def resolve(project: Any, image: Any) -> Optional[Path]:
    """The file of an entry: for a picture brought in, the copy in this
    project's own pictures folder when it is there (a project moved, or saved
    under another name); else its ``image_path``; else None."""
    if image is None:
        return None
    name = _entry(project, getattr(image, "id", "")).get("file")
    where = folder(project)
    if isinstance(name, str) and name and where is not None:
        own = where / Path(name).name
        if own.is_file():
            return own
    raw = getattr(image, "image_path", "") or ""
    if raw and Path(raw).is_file():
        return Path(raw)
    return None


# ── Deleting ───────────────────────────────────────────────────────────

def may_delete_file(project: Any, image: Any, images: Optional[Iterable[Any]] = None) -> bool:
    """Whether ``image``'s file may go with it: only when no other entry
    names the same file."""
    mine = resolve(project, image)
    if mine is None:
        return False
    try:
        mine = mine.resolve()
    except OSError:
        return False
    if _entry(project, getattr(image, "id", "")).get("file"):
        where = folder(project)                  # a picture brought in: only this project's own copy
        try:
            if where is None or mine.parent != where.resolve():
                return False
        except OSError:
            return False
    for other in _images(project, images):
        if getattr(other, "id", None) == getattr(image, "id", None):
            continue
        for raw in (resolve(project, other), getattr(other, "image_path", "") or ""):
            if not raw:
                continue
            try:
                if Path(raw).resolve() == mine:
                    return False
            except OSError:
                continue
    return True


def forget(project: Any, image_id: str) -> bool:
    """A picture is deleted (the screen asked first): its links go. A
    variation of it keeps ``variant_of`` (shown as made from a picture no
    longer here). Nothing is written for a picture with no links."""
    iid = str(image_id)
    if iid not in _book(store.read(project)):
        return False

    def fn(data):
        book = data.get(KEY)
        if not isinstance(book, dict) or iid not in book:
            return False
        book.pop(iid)
        if not book:
            data.pop(KEY, None)
    return store.change(project, fn)


# ── The seed ───────────────────────────────────────────────────────────

def seed_in_name(path: Any) -> Optional[int]:
    """The seed in the generator's file name, ``generated_<time>_<seed>.png``."""
    m = _SEED_IN_NAME.match(Path(str(path or "")).name)
    return int(m.group(1)) if m else None


def seed_of(project: Any, image: Any) -> Optional[int]:
    """The seed a picture was made with: kept in ``"pictures"``, else read
    from the generator's file name; None when neither says."""
    if image is None:
        return None
    got = _entry(project, getattr(image, "id", "")).get("seed")
    if isinstance(got, int) and not isinstance(got, bool):
        return got
    return seed_in_name(getattr(image, "image_path", ""))


def note_seed(project: Any, image: Any) -> bool:
    """A picture has just been generated: keep its seed beside its links,
    **only when the project already has a changes file** (generating is not
    phase PC, and makes no file; ``seed_of`` reads the file name)."""
    seed = seed_in_name(getattr(image, "image_path", ""))
    if seed is None or project is None or store.state(project) != store.OK:
        return False
    return link(project, getattr(image, "id", ""), seed=seed)


# ── Carried along ──────────────────────────────────────────────────────

def carry(project: Any, new_project_path: str) -> bool:
    """The project is about to be saved at ``new_project_path`` (Save As):
    its pictures folder is copied beside the new file, as
    ``<new stem>_pictures/``; a file already there is never written over,
    and the old folder is left. True when anything was copied."""
    old = folder(project)
    new = folder(project, str(new_project_path or "")) if new_project_path else None
    if old is None or new is None or not old.is_dir():
        return False
    try:
        if old.resolve() == new.resolve():
            return False
    except OSError:
        return False
    copied = False
    try:
        for f in sorted(old.iterdir()):
            if not f.is_file():
                continue
            target = new / f.name
            if target.exists():
                print(f"[pictures] {target.name} is already there: left as it is")
                continue
            new.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)
            copied = True
    except OSError as e:                         # a save never fails here
        print(f"[pictures] not carried: {e}")
    return copied
