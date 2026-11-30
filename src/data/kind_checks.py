"""Which checks a project uses, by its kind and the writer's switches (piece F.2).

The kind sets the **starting** switches only (``project_kind.CHECKS``, from
F.0 §3); the writer can turn every check on or off per project.

**Readiness checks** (the Critique's columns, the next fixes, the final
sweep) had no per-project switch before F.2. One list says which are off,
in the project's ``<stem>.companion_state.json`` beside the ✓ Checks ▾
switches (P.2a), under ``"checks"``::

    "checks": {"readiness_off": ["dialogue_fit", "pov_slips"], ...}

* **Absent** means the kind's starting switches. A Novel starts with none
  off, so a Novel with nothing stored runs exactly the checks it ran before.
* Written only when the writer changes a switch (never on opening), and
  removed again when the switches are back to the kind's own.
* A name this version does not know (a newer app's check) is kept.
* A check that is off is not run: it leaves the Critique, the next-fix
  queue and the final sweep. Its stored results stay in the readiness file,
  so turning it back on shows them again (nothing is deleted).

**Changing kind** (F.0 §5): a switch still at the old kind's starting value
moves to the new kind's; a switch that differs from it (the writer set it)
stays as it is. The same rule is used for the ✓ Checks ▾ style kinds and
the Critique's report tick boxes (``src/ui/kind_checks_ui.py``).

No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, Optional, Set

from src.models import project_kind as pk

KEY = "readiness_off"


def _known() -> Set[str]:
    from src.ai import readiness as rd
    rd._load_checks()
    return set(rd.REGISTRY)


def starting_off(project: Any) -> Set[str]:
    return set(pk.starts_off(pk.kind_of(project), "readiness"))


def _entry(project: Any) -> Dict[str, Any]:
    from src.data import check_switches
    try:
        return check_switches._stored(project)
    except Exception as e:                       # a file problem never stops a check
        print(f"[kind checks] could not read the switches: {e}")
        return {}


def stored_off(project: Any) -> Optional[Set[str]]:
    """What the writer set, or None when the kind's starting switches apply."""
    if project is None:
        return None
    from src.data import check_switches
    off = check_switches.for_kind(project, _entry(project)).get(KEY)   # G.1: per kind
    return {n for n in off if isinstance(n, str)} if isinstance(off, list) else None


def readiness_off(project: Any) -> Set[str]:
    """The readiness checks switched off in ``project`` (empty for a Novel
    whose writer switched nothing off)."""
    if project is None:
        return set()
    stored = stored_off(project)
    return starting_off(project) if stored is None else stored


def is_on(project: Any, name: str) -> bool:
    return name not in readiness_off(project)


def _write(project: Any, off: Optional[Set[str]]) -> None:
    """Store the list (``None``: remove it). Every other key is kept."""
    from src.data import check_switches, companion_state
    data = companion_state.load(project)
    entry = data.get(check_switches.KEY, {})
    if not isinstance(entry, dict):
        return                                   # not ours to overwrite (a newer app's)
    mine = check_switches.for_kind(project, entry, make=off is not None)   # G.1
    if off is None:
        if KEY not in mine:
            return
        mine.pop(KEY, None)
        by = entry.get(check_switches.BY_KIND)
        if mine is not entry and not mine and isinstance(by, dict):
            by.pop(pk.apart(project), None)      # nothing left for that kind
            if not by:
                entry.pop(check_switches.BY_KIND, None)
    else:
        mine[KEY] = sorted(off)
    created = check_switches._created(project)
    if created is not None and entry:
        entry.setdefault("project_created", created.isoformat(timespec="seconds"))
    if entry:
        data[check_switches.KEY] = entry
    else:
        data.pop(check_switches.KEY, None)
    companion_state.save(project, data)


def set_off(project: Any, off: Iterable[str]) -> None:
    """Switch exactly ``off`` off (names this version does not know, already
    stored, are kept). Back to the kind's own switches, the list is removed."""
    if project is None:
        return
    known = _known()
    old = stored_off(project) or set()
    new = {n for n in off if n in known} | {n for n in old if n not in known}
    _write(project, None if new == starting_off(project) else new)


def set_on(project: Any, name: str, on: bool) -> None:
    off = set(readiness_off(project))
    (off.discard if on else off.add)(name)
    set_off(project, off)


def reset(project: Any) -> None:
    """Every readiness check back to the kind's starting switch."""
    if project is not None and stored_off(project) is not None:
        _write(project, None)


def moved(stored: Set[str], universe: Iterable[str], old_start: Set[str],
          new_start: Set[str]) -> Set[str]:
    """F.0 §5 on a set of things switched off (or ticked): each one still at
    the old kind's starting value takes the new kind's; the rest stay."""
    out = set(stored)
    for name in universe:
        if (name in stored) == (name in old_start):
            (out.add if name in new_start else out.discard)(name)
    return out


def kind_moved(project: Any, old: str, new: str) -> None:
    """The kind changed from ``old`` to ``new``: move the stored switches
    that were still at the old kind's starting value (readiness checks and
    style kinds). Nothing stored, nothing to move: the new kind's own apply."""
    if project is None or old == new:
        return
    stored = stored_off(project)
    if stored is not None:
        known = _known()
        new_off = moved(stored, known, set(pk.starts_off(old, "readiness")),
                        set(pk.starts_off(new, "readiness")))
        _write(project, None if new_off == set(pk.starts_off(new, "readiness")) else new_off)
    _move_style(project, old, new)


def _move_style(project: Any, old: str, new: str) -> None:
    from src.data import check_switches, companion_state
    from src.utils.style_checks import KINDS
    data = companion_state.load(project)
    entry = data.get(check_switches.KEY)
    if not isinstance(entry, dict) or not isinstance(entry.get("style_kinds"), list):
        return
    base = check_switches.default_kinds(project, kind=pk.NOVEL)
    old_on = pk.style_start(old, base)
    new_on = pk.style_start(new, base)
    ticked = {k for k in entry["style_kinds"] if isinstance(k, str)}
    now = moved(ticked, KINDS, old_on, new_on)
    if now != ticked:
        entry["style_kinds"] = sorted(now)
        data[check_switches.KEY] = entry
        companion_state.save(project, data)


# ── For the readiness engine (call lines in ``readiness.py``) ────────

def genre_for(project: Any, genre: str) -> str:
    """The genre whose published figures set the thresholds: none (the
    fixed figures) for a kind that is not compared with novels."""
    return genre if pk.genre_figures(pk.kind_of(project)) else ""


def fingerprint(project: Any) -> str:
    """The kind, for the readiness context: "" for a Novel, so a Novel's
    cached results keep their keys."""
    kind = pk.kind_of(project)
    return "" if kind == pk.NOVEL else f"kind={kind}"


def history_marks(project: Any) -> Dict[str, Any]:
    """What a day's readiness figure was measured with, beyond the figure
    and thresholds versions: the kind and the checks switched off. Empty
    for a Novel with nothing off, so its history entries are as before."""
    out: Dict[str, Any] = {}
    kind = pk.kind_of(project)
    if kind != pk.NOVEL:
        out["kind"] = kind
    off = readiness_off(project)
    if off:
        out["checks_off"] = sorted(off)
    return out


def same_measure(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    """Two history entries measured with the same kind and switches."""
    return (a.get("kind", "") == b.get("kind", "")
            and list(a.get("checks_off") or []) == list(b.get("checks_off") or []))
