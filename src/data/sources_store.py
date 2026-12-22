"""The sources list of a true story (piece F.7).

One file per project, beside the project file and named after it, the R.7
way (``project_kind.sources_path``)::

    Water Rights.writerproj  →  Water Rights.sources.json

It is **created only when the writer adds the first source**, so a Novel
project (or any project that never uses sources) has none, and its project
file is never touched: the links from the text to a source are the
chapter's existing annotations (``source_links``), not a field of their own.

* Written only through ``safe_store`` (a temporary file swapped in; an
  unreadable file is set aside and the writer told, never saved over).
* Keys this version does not know are kept, in the file and in each source.
* A file stamped with a newer ``format_version`` is read, never written.
* **Private details stay on this computer.** "How to reach it" and the
  notes are private (``PRIVATE``); so is the name of a source that is not
  on the record. Nothing in the app puts this file into a prompt: no model
  code reads it, and ``public`` / ``public_list`` (the export) leave the
  private fields out. A web link's address is the one exception: it is the
  citation itself, so it is exported.

Layout (``format_version`` 1)::

    {"format_version": 1,
     "sources": [{"id": "s3f9a…", "name": "Maria Ortiz", "type": "person",
                  "about": "Clerk to the council", "date": "12 Nov 2026",
                  "reach": "555 0134, after six", "on_record": true,
                  "notes": "…", "added": "2026-11-27 10:04",
                  "changed": "2026-11-27 10:12"}]}

No Qt.
"""

from __future__ import annotations

import copy
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.data import safe_store

FORMAT_VERSION = 1
SOURCES = "sources"
# Z.12: six kinds of a reference after the four there before. "Book section"
# (Zotero's own word) for a chapter of a book: "chapter" is a word the kinds swap.
REFERENCE_TYPES: Tuple[str, ...] = ("article", "book", "chapter", "report", "thesis", "web")
TYPES: Tuple[str, ...] = ("person", "document", "link", "recording") + REFERENCE_TYPES
TYPE_WORDS: Dict[str, str] = {"person": "Person", "document": "Document",
                              "link": "Link", "recording": "Recording",
                              "article": "Article", "book": "Book", "chapter": "Book section",
                              "report": "Report", "thesis": "Thesis", "web": "Web page"}
# What each field is called on screen, in order.
FIELDS: Tuple[Tuple[str, str], ...] = (
    ("name", "Name"), ("type", "Kind"), ("about", "Who or what"), ("date", "Date"),
    ("reach", "How to reach it"), ("on_record", "On the record"), ("notes", "Notes"))
TEXT_FIELDS = ("name", "about", "date", "reach", "notes")
PRIVATE = ("reach", "notes")          # never exported (a link's address excepted)
UNNAMED = "Unnamed source"            # an off-the-record source, wherever it is shown outside
_lock = threading.RLock()
_cache: Dict[str, Tuple[int, Dict[str, Any]]] = {}


def path_for(project: Any) -> Path:
    from src.models import project_kind as pk
    return pk.sources_path(project)


def where(project: Any) -> str:
    """Where the list is kept, in words for the writer."""
    p = path_for(project)
    if getattr(project, "project_path", ""):
        return f"“{p.name}”, beside the project file"
    return f"“{p.name}” in the app's own folder until the project is saved"


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M")


# ── The file ───────────────────────────────────────────────────────────

def load(project: Any) -> Dict[str, Any]:
    """The whole file (a copy); an empty list when there is none."""
    if project is None:
        return {"format_version": FORMAT_VERSION, SOURCES: []}
    path = path_for(project)
    key = str(path)
    with _lock:
        try:
            stamp = os.stat(path).st_mtime_ns
        except OSError:
            _cache.pop(key, None)
            return {"format_version": FORMAT_VERSION, SOURCES: []}
        hit = _cache.get(key)
        if hit is None or hit[0] != stamp:
            data = safe_store.load(path, {}, expect=dict) or {}
            _cache[key] = (stamp, data)
            hit = _cache[key]
        data = copy.deepcopy(hit[1])
    data.setdefault("format_version", FORMAT_VERSION)
    if not isinstance(data.get(SOURCES), list):
        data[SOURCES] = []
    data[SOURCES] = [s for s in data[SOURCES] if isinstance(s, dict) and s.get("id")]
    return data


def is_read_only(data: Dict[str, Any]) -> bool:
    try:
        return int(data.get("format_version", FORMAT_VERSION)) > FORMAT_VERSION
    except (TypeError, ValueError):
        return True


def read_only(project: Any) -> bool:
    """The file is from a newer version of the app: shown, never written."""
    return is_read_only(load(project))


def _update(project: Any, change) -> bool:
    """Load, ``change(data)`` in place, save; under the lock."""
    if project is None:
        return False
    with _lock:
        data = load(project)
        if is_read_only(data):
            print("[sources] the sources file is from a newer version; not saving")
            return False
        if change(data) is False:
            return False
        out = {"format_version": data.get("format_version", FORMAT_VERSION),
               **{k: v for k, v in data.items() if k != "format_version"}}
        path = path_for(project)
        _cache.pop(str(path), None)
        return safe_store.save(path, out, indent=1)


def carry(project: Any, new_project_path: str) -> bool:
    """Z.9 (found building it): the list goes with a project saved somewhere
    new. Copied beside the new project file on Save As (the old one left),
    moved from an unsaved project's scratch place at its first save; a file
    already at the new place is never written over. Before Z.9 Save As left
    the list behind, so the copy had no sources."""
    if project is None or not new_project_path:
        return False
    try:
        from src.data import side_carry
        old = path_for(project)
        new = side_carry.new_place(new_project_path, getattr(project, "name", ""), "sources",
                                   "sources_unsaved")
        if old == new:
            return False
        with _lock:
            _cache.pop(str(old), None)
            return side_carry.carry_file(old, new,
                                         saved=bool(getattr(project, "project_path", "") or ""))
    except Exception as e:                       # noqa: BLE001 — a save never fails here
        print(f"[sources] not carried: {e}")
        return False


# ── Reading ────────────────────────────────────────────────────────────

def _clean(source: Dict[str, Any]) -> Dict[str, Any]:
    s = dict(source)
    for f in TEXT_FIELDS:
        if not isinstance(s.get(f), str):
            s[f] = ""
    if s.get("type") not in TYPES:
        s["type"] = "person" if not isinstance(s.get("type"), str) or not s.get("type") \
            else s["type"]                       # a newer app's kind is kept as it is
    s["on_record"] = s.get("on_record") is not False
    return s


def sources(project: Any) -> List[Dict[str, Any]]:
    """Every source (copies), in the order added."""
    return [_clean(s) for s in load(project)[SOURCES]]


def get(project: Any, sid: str) -> Optional[Dict[str, Any]]:
    return next((s for s in sources(project) if s.get("id") == sid), None)


def has_any(project: Any) -> bool:
    return bool(load(project)[SOURCES]) if project is not None else False


def type_word(source: Dict[str, Any]) -> str:
    t = source.get("type") or "person"
    return TYPE_WORDS.get(t, str(t).capitalize())


def shown_name(source: Dict[str, Any]) -> str:
    """The name on the writer's own screens (never empty)."""
    name = " ".join(str(source.get("name") or "").split())
    return name or f"{type_word(source)} (no name yet)"


def outside_name(source: Dict[str, Any]) -> str:
    """The name wherever it goes beyond the writer's own screens (an
    export, the annotation an older app shows): withheld when the source
    is not on the record."""
    if source.get("on_record") is False:
        return UNNAMED
    return shown_name(source)


# ── Writing ────────────────────────────────────────────────────────────

def add(project: Any, name: str, kind: str = "person", **fields: Any) -> Optional[Dict[str, Any]]:
    """A new source (the file is created now if it was not there)."""
    source: Dict[str, Any] = {"id": "s" + uuid.uuid4().hex[:12], "name": (name or "").strip(),
                              "type": kind if kind in TYPES else "person",
                              "about": "", "date": "", "reach": "", "on_record": True,
                              "notes": "", "added": now(), "changed": now()}
    for k, v in fields.items():
        if k in TEXT_FIELDS and isinstance(v, str):
            source[k] = v
        elif k == "on_record":
            source[k] = bool(v)

    def change(data):
        data[SOURCES].append(source)
    return _clean(source) if _update(project, change) else None


def update(project: Any, sid: str, **fields: Any) -> bool:
    """Change some of a source's fields; True when something was saved."""
    def change(data):
        for s in data[SOURCES]:
            if s.get("id") != sid:
                continue
            changed = False
            for k, v in fields.items():
                if k in TEXT_FIELDS:
                    v = v if isinstance(v, str) else ""
                elif k == "on_record":
                    v = bool(v)
                elif k == "type":
                    if v not in TYPES:
                        continue
                else:
                    continue
                if s.get(k) != v:
                    s[k] = v
                    changed = True
            if changed:
                s["changed"] = now()
            return changed
        return False
    return _update(project, change)


def remove(project: Any, sid: str) -> bool:
    """Take the source off the list (the caller asked first, and takes its
    links off the text with ``source_links.unlink_all``; the text stays)."""
    def change(data):
        before = len(data[SOURCES])
        data[SOURCES] = [s for s in data[SOURCES] if s.get("id") != sid]
        return len(data[SOURCES]) != before
    return _update(project, change)


# ── The export (no private details) ────────────────────────────────────

def is_web(address: str) -> bool:
    a = (address or "").strip().lower()
    return a.startswith(("http://", "https://", "www."))


def public(source: Dict[str, Any]) -> Dict[str, str]:
    """What may leave the writer's computer: the kind, the name (withheld
    off the record), who or what it is and the date; a web link's address.
    Never how to reach a person, the notes, or anything this version does
    not know."""
    s = _clean(source)
    out = {"name": outside_name(s), "type": type_word(s), "about": s["about"].strip(),
           "date": s["date"].strip()}
    if s.get("type") == "link" and is_web(s["reach"]) and s.get("on_record") is not False:
        out["address"] = s["reach"].strip()
    from src.data import references              # Z.12: a reference's details, when it has any
    d = references.public_details(s)
    if d:
        out["details"] = d
    return out


def public_line(source: Dict[str, Any]) -> str:
    p = public(source)
    bits = [p["name"], p["type"].lower()]
    if p["about"]:
        bits.append(p["about"])
    if p["date"]:
        bits.append(p["date"])
    line = ", ".join([bits[0] + f" ({bits[1]})"] + bits[2:])
    if p.get("address"):
        line += f": {p['address']}"
    return line


def public_list(project: Any, title: str = "") -> str:
    """The sources list as plain Markdown lines, without private details."""
    rows = sources(project)
    head = f"# Sources{': ' + title if title else ''}"
    if not rows:
        return head + "\n\nNo sources yet.\n"
    return head + "\n\n" + "\n".join(f"- {public_line(s)}" for s in rows) + "\n"
