"""``<project>.studios.json``: which subproject a card belongs to, and each
own Studio's look (piece B.1; subproject_studios.md, *Stored*).

    {"version": 1,
     "studios": {"a1b2c3d4": {"own": true, "look": {"style_preset": "noir", …}}},
     "cards": {"scene_1a2b3c4d5e": "a1b2c3d4"}}

**It holds no card.** Every card, line and deck stays in the project file
under ``video_studio``, as before; an older version of the app never opens
this file and shows every card on its one board. If this file is lost, no
work is lost: the subprojects share one Studio again.

Written only when the project has an entry (a subproject with a Studio of
its own, or one set to share again) or the file already exists. Read whole
and written whole, so keys this version does not know are kept (at the top,
inside an entry and inside a look; later pieces add ``"sources"``,
``"card_links"``, ``"copied"`` and ``"offer"``, each through
``change``), and an entry for a
subproject that is not in the project is kept and not loaded. ``"cards"``
names only the cards whose part does not say where they are. Read and
written with ``safe_store``: a temporary file swapped in; an unreadable file
is set aside and the writer told, never treated as empty. A file from a
newer app (``"version"`` above 1) is read and never written.

A second copy of each entry (``own``, ``look`` and its cards' ids) goes into
the subproject's own ``subprojects/<id>/subproject.json`` under
``"studio"``. When this file is missing or cannot be read, those copies are
used and the writer is told which.

No Qt.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Optional

from src.data import safe_store

VERSION = 1


def path_for(file_path: str) -> Path:
    from src.data.state_files import own_path
    return own_path(SimpleNamespace(project_path=file_path, name=""), "studios", "studios_unsaved")


def path(project: Any) -> Optional[Path]:
    pp = getattr(project, "project_path", "") or ""
    return path_for(pp) if pp else None


def newer(data: Dict[str, Any]) -> bool:
    try:
        return int(data.get("version", VERSION)) > VERSION
    except (TypeError, ValueError):
        return True


def load(project: Any) -> Dict[str, Any]:
    """The file as stored ({} when there is none, or for an unsaved
    project). An unreadable file is set aside and the writer told."""
    p = path(project)
    if p is None:
        return {}
    data = safe_store.load(p, {}, expect=dict)
    return data if isinstance(data, dict) else {}


# ── Loading ────────────────────────────────────────────────────────────

def load_into(project: Any) -> None:
    """Put the stored Studios back on a project just loaded (before any
    repair save), then split its one Studio by the rule. Missing or
    unreadable: each subproject's recovery copy is used where there is one
    (and the writer told); otherwise every subproject shares, as before."""
    from src.models import subproject_studios as studios
    p = path(project)
    if p is None:
        return
    data = safe_store.load(p, None, expect=dict, hold=True)
    present = {sp.id for sp in project.subprojects}
    if data is None:
        recovered = _from_sidecars(project, present)
        safe_store.release(p, ("The Studios of their own were taken from each subproject's "
                               "recovery copy: " + ", ".join(recovered) + ".") if recovered else "")
    else:
        project._studios_newer = newer(data)
        stored = data.get("studios") if isinstance(data.get("studios"), dict) else {}
        for sid, entry in stored.items():
            if sid in present and isinstance(entry, dict):
                studios.adopt(project, sid, entry)
        cards = data.get("cards") if isinstance(data.get("cards"), dict) else {}
        studios.pins(project).update({str(k): v for k, v in cards.items() if isinstance(v, str)})
    if studios.has_entries(project):
        studios.split_loaded(project)
    studios.settle(project)


def _sidecar(project_dir: Path, sid: str) -> Path:
    from src.models.project import SUBPROJECTS_DIR, SUBPROJECT_SIDECAR
    return Path(project_dir) / SUBPROJECTS_DIR / sid / SUBPROJECT_SIDECAR


def _read_json(p: Path) -> Any:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:                       # noqa: BLE001 — a missing copy is no copy
        return None


def _from_sidecars(project: Any, present: set) -> List[str]:
    folder = Path(project.project_path).parent
    names: List[str] = []
    for sp in project.subprojects:
        if sp.id in present and recover_one(project, sp.id, _read_json(_sidecar(folder, sp.id))):
            names.append(sp.name)
    return names


def recover_one(project: Any, sid: str, payload: Any) -> bool:
    """A subproject's Studio entry from its ``subproject.json`` payload, if
    it holds one: its look, and its cards (by id) pinned to it. True when an
    entry was put back."""
    from src.models import subproject_studios as studios
    if not isinstance(payload, dict) or not isinstance(payload.get("studio"), dict):
        return False
    part = payload["studio"]
    studios.adopt(project, sid, part)
    if part.get("own") is True:
        p = studios.pins(project)
        for card_id in part.get("cards") or []:
            if isinstance(card_id, str):
                p.setdefault(card_id, sid)
    return True


# ── Saving ─────────────────────────────────────────────────────────────

def save(project: Any, file_path: str) -> bool:
    """Write the studios file beside ``file_path`` (called after the project
    file was swapped in). Only when the project has an entry or the file
    exists. A failure is reported and never raised."""
    from src.models import subproject_studios as studios
    try:
        p = path_for(file_path)
        if not studios.has_entries(project) and not p.exists():
            return True
        if getattr(project, "_studios_newer", False):
            print("[studio store] a newer app's studios file: read, not written")
            return False
        data = safe_store.load(p, {}, expect=dict)
        if not isinstance(data, dict) or newer(data):
            return False
        _fill(project, data)
        text = json.dumps(data, indent=1, default=str)
        try:
            if p.exists() and p.read_text(encoding="utf-8") == text:
                return True
        except (OSError, UnicodeDecodeError):
            pass
        return safe_store.save(p, json.loads(text))
    except Exception as e:                  # noqa: BLE001 — never stops the project's save
        print(f"[studio store] could not save the studios file: {e}")
        return False


def _fill(project: Any, data: Dict[str, Any]) -> None:
    """The entries and pins held, written into ``data`` (every other key
    kept)."""
    from src.models import subproject_studios as studios
    studios.sync(project)
    studios.settle_pins(project)
    data.setdefault("version", VERSION)
    stored = data.get("studios")
    if not isinstance(stored, dict):
        stored = data["studios"] = {}
    for sid, held in studios.entries(project).items():
        entry = stored.get(sid) if isinstance(stored.get(sid), dict) else {}
        entry["own"] = held.get("own") is True
        look = _look(project, sid, held)
        if look is not None:
            old = entry.get("look") if isinstance(entry.get("look"), dict) else {}
            old.update(look)
            entry["look"] = old
        stored[sid] = entry
    pins = studios.pins(project)
    if pins or "cards" in data:
        data["cards"] = dict(pins)


def change(project: Any, fn: Callable[[Dict[str, Any]], Any]) -> bool:
    """Read the whole file, let ``fn`` change it in place, write the whole
    back (B.4's ``"sources"``, and later pieces' keys, the way
    ``subproject_store.change`` does). False, and nothing written, for an
    unsaved project, a newer app's file, a file that cannot be read (it is
    set aside and the writer told; the project's next save writes it
    afresh), or when ``fn`` returns False. A file made here for a project
    that holds Studios of their own starts with them, so it never stands in
    for them empty."""
    from src.models import subproject_studios as studios
    try:
        p = path(project)
        if p is None or getattr(project, "_studios_newer", False):
            return False
        existed = p.exists()
        data = safe_store.load(p, None, expect=dict)
        if data is None:
            if existed:
                return False
            data = {}
        if newer(data):
            return False
        work = copy.deepcopy(data)
        if not existed and studios.has_entries(project):
            _fill(project, work)
        before = copy.deepcopy(work)
        if fn(work) is False:
            return False
        if work == before:
            return True                     # nothing changed: nothing written
        work.setdefault("version", VERSION)
        return safe_store.save(p, json.loads(json.dumps(work, default=str)))
    except Exception as e:                  # noqa: BLE001 — a note is never worth a crash
        print(f"[studio store] could not change the studios file: {e}")
        return False


def _look(project: Any, sid: str, held: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    from src.models import subproject_studios as studios
    st = project._studios.get(sid) if held.get("own") is True else None
    if st is not None:
        return studios.look_of(st)
    return held.get("look") if isinstance(held.get("look"), dict) else None


def sidecar_part(project: Any, sid: str, existing: Path) -> Dict[str, Any]:
    """What a subproject's ``subproject.json`` holds of its Studio: its
    entry now (with its cards' ids), or, with no entry held, the copy the
    file already has (kept, so a recovery copy is never lost)."""
    from src.models import subproject_studios as studios
    try:
        held = studios.entries(project).get(sid)
        if held is not None:
            part: Dict[str, Any] = {"own": held.get("own") is True}
            look = _look(project, sid, held)
            if look is not None:
                part["look"] = look
            if part["own"] and studios.state(project, sid) == studios.OWN:
                part["cards"] = [c.id for c in project._studios[sid].scenes]
            return {"studio": part}
        old = _read_json(existing) if Path(existing).exists() else None
        if isinstance(old, dict) and isinstance(old.get("studio"), dict):
            return {"studio": old["studio"]}
    except Exception as e:                  # noqa: BLE001
        print(f"[studio store] could not add the Studio to {sid}'s recovery copy: {e}")
    return {}


# ── Counting (the safety check) ────────────────────────────────────────

def summary(data: Dict[str, Any]) -> str:
    """"2 Studio(s) of their own, 1 sharing again, 3 card(s) placed by
    name": counts only."""
    stored = data.get("studios") if isinstance(data.get("studios"), dict) else {}
    own = sum(1 for e in stored.values() if isinstance(e, dict) and e.get("own") is True)
    again = sum(1 for e in stored.values() if isinstance(e, dict) and e.get("own") is not True)
    cards = data.get("cards") if isinstance(data.get("cards"), dict) else {}
    return (f"{own} Studio(s) of their own, {again} sharing again, "
            f"{len(cards)} card(s) placed by name")


def problems(project: Any, raw_project: Dict[str, Any]) -> List[str]:
    """The safety check's proof: every card in exactly one Studio, and the
    merge holds as many cards, lines and decks as the project file."""
    from src.models import subproject_studios as studios
    out: List[str] = []
    seen: Dict[str, int] = {}
    for _scope, st in studios.every(project):
        for card in st.scenes:
            seen[card.id] = seen.get(card.id, 0) + 1
    twice = [c for c, n in seen.items() if n > 1]
    if twice:
        out.append(f"{len(twice)} Studio card(s) are in two Studios")
    stored = raw_project.get("video_studio") if isinstance(raw_project, dict) else None
    stored = stored if isinstance(stored, dict) else {}
    merged = studios.merged(project, {"mode": "json"}) or {}
    for name in ("scenes", "hops", "chapter_decks", "slide_decks"):
        a, b = len(stored.get(name) or []), len(merged.get(name) or [])
        if a != b:
            out.append(f"the Studio's {name}: {a} in the project file, {b} held")
    in_file = {c.get("id") for c in stored.get("scenes") or [] if isinstance(c, dict)}
    if in_file - set(seen):
        out.append(f"{len(in_file - set(seen))} Studio card(s) in the project file are in no Studio")
    return out
