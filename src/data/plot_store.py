"""``<project>.plots.json``: each subproject's own plot (piece J.5;
subprojects.md, *Stored*).

    {"version": 1,
     "plots": {"a1b2c3d4": {"shared": false, "plot": {…a StoryPlanning…}}}}

The project file keeps holding the first subproject's plot under
``story_planning``, exactly as before; an older version of the app never
opens this file. It is written only when the project has an entry (a
subproject with a plot of its own, or one set to share again) or the file
already exists. It is read whole and written whole, so keys this version
does not know are kept, inside an entry too, and an entry for a subproject
that is not in the project is kept and not loaded. Read and written with
``safe_store``: a temporary file swapped in; an unreadable file is set
aside and the writer told, never treated as empty. A file from a newer app
(``"version"`` above 1) is read and never written.

A second copy of each entry's plot goes into the subproject's own
``subprojects/<id>/subproject.json`` under ``"plot"`` (with
``"plot_shared"``). When the plots file cannot be read, those copies are
used and the writer is told which.

No Qt.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

from src.data import safe_store

VERSION = 1


def path_for(file_path: str) -> Path:
    from src.data.state_files import own_path
    return own_path(SimpleNamespace(project_path=file_path, name=""), "plots", "plots_unsaved")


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


def _plot_from(raw: Any) -> Any:
    from src.models.project import StoryPlanning, WriterProject
    if not isinstance(raw, dict):
        return None
    return StoryPlanning(**WriterProject._repair_story_planning(copy.deepcopy(raw)))


# ── Loading ────────────────────────────────────────────────────────────

def load_into(project: Any) -> None:
    """Put the stored plots back on a project just loaded (before any repair
    save). Missing: every subproject shares, as before. Unreadable: set
    aside, the writer told, and each subproject's recovery copy used."""
    from src.models import subproject_plots as sp_plots
    p = path(project)
    if p is None:
        return
    existed = p.exists()
    data = safe_store.load(p, None, expect=dict)
    present = {sp.id for sp in project.subprojects}
    if data is None:
        if existed:
            recovered = _from_sidecars(project, present)
            if recovered:
                safe_store.tell(
                    "The plots of their own were taken from each subproject's recovery "
                    "copy: " + ", ".join(recovered) + ".")
        sp_plots.settle(project)
        return
    project._plots_newer = newer(data)
    plots = data.get("plots") if isinstance(data.get("plots"), dict) else {}
    for sid, entry in plots.items():
        if sid not in present or not isinstance(entry, dict):
            continue                        # kept in the file, not loaded
        try:
            plot = _plot_from(entry.get("plot"))
        except Exception as e:              # noqa: BLE001 — one bad plot never takes the rest
            print(f"[plot store] could not read the plot of {sid}: {e}")
            continue
        shared = entry.get("shared") is True or plot is None
        sp_plots.adopt(project, sid, plot, shared)
    sp_plots.settle(project)


def _sidecar(project_dir: Path, sid: str) -> Path:
    from src.models.project import SUBPROJECTS_DIR, SUBPROJECT_SIDECAR
    return Path(project_dir) / SUBPROJECTS_DIR / sid / SUBPROJECT_SIDECAR


def _from_sidecars(project: Any, present: set) -> List[str]:
    from src.models import subproject_plots as sp_plots
    folder = Path(project.project_path).parent
    names: List[str] = []
    for sp in project.subprojects:
        if sp.id not in present:
            continue
        if recover_one(project, sp.id, _read_json(_sidecar(folder, sp.id))):
            names.append(sp.name)
    sp_plots.sync(project)
    return names


def recover_one(project: Any, sid: str, payload: Any) -> bool:
    """A subproject's plot from its ``subproject.json`` payload, if it holds
    one. True when a plot was put back."""
    from src.models import subproject_plots as sp_plots
    if not isinstance(payload, dict) or not isinstance(payload.get("plot"), dict):
        return False
    try:
        plot = _plot_from(payload["plot"])
    except Exception as e:                  # noqa: BLE001
        print(f"[plot store] could not read the recovery copy of {sid}'s plot: {e}")
        return False
    sp_plots.adopt(project, sid, plot, payload.get("plot_shared") is True)
    return True


def _read_json(p: Path) -> Any:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:                       # noqa: BLE001 — a missing copy is no copy
        return None


# ── Saving ─────────────────────────────────────────────────────────────

def save(project: Any, file_path: str) -> bool:
    """Write the plots file beside ``file_path`` (called after the project
    file was swapped in). Only when the project has an entry or the file
    exists. A failure is reported and never raised."""
    from src.models import subproject_plots as sp_plots
    try:
        p = path_for(file_path)
        if not sp_plots.has_entries(project) and not p.exists():
            return True
        if getattr(project, "_plots_newer", False):
            print("[plot store] a newer app's plots file: read, not written")
            return False
        data = safe_store.load(p, {}, expect=dict)
        if not isinstance(data, dict) or newer(data):
            return False
        data.setdefault("version", VERSION)
        plots = data.get("plots")
        if not isinstance(plots, dict):
            plots = data["plots"] = {}
        for sid, held in sp_plots.entries(project).items():
            entry = plots.get(sid) if isinstance(plots.get(sid), dict) else {}
            entry["shared"] = held["shared"]
            if held["plot"] is not None:
                entry["plot"] = held["plot"].model_dump(mode="json")
            plots[sid] = entry
        text = json.dumps(data, indent=1, default=str)
        try:
            if p.exists() and p.read_text(encoding="utf-8") == text:
                return True
        except (OSError, UnicodeDecodeError):
            pass
        return safe_store.save(p, json.loads(text))
    except Exception as e:                  # noqa: BLE001 — never stops the project's save
        print(f"[plot store] could not save the plots file: {e}")
        return False


def sidecar_part(project: Any, sid: str, existing: Path) -> Dict[str, Any]:
    """What a subproject's ``subproject.json`` holds of its plot: its entry
    now, or, with no entry held, the copy the file already has (kept, so a
    recovery copy is never lost)."""
    from src.models import subproject_plots as sp_plots
    try:
        held = sp_plots.entries(project).get(sid)
        if held is not None:
            out: Dict[str, Any] = {"plot_shared": held["shared"]}
            if held["plot"] is not None:
                out["plot"] = held["plot"].model_dump(mode="json")
            return out
        old = _read_json(existing) if Path(existing).exists() else None
        if isinstance(old, dict) and isinstance(old.get("plot"), dict):
            return {k: old[k] for k in ("plot", "plot_shared") if k in old}
    except Exception as e:                  # noqa: BLE001
        print(f"[plot store] could not add the plot to {sid}'s recovery copy: {e}")
    return {}


# ── Counting (the safety check) ────────────────────────────────────────

def summary(data: Dict[str, Any]) -> str:
    """"2 plots of their own, 1 kept while sharing": counts only."""
    plots = data.get("plots") if isinstance(data.get("plots"), dict) else {}
    own = sum(1 for e in plots.values() if isinstance(e, dict) and e.get("shared") is not True
              and isinstance(e.get("plot"), dict))
    kept = sum(1 for e in plots.values() if isinstance(e, dict) and e.get("shared") is True
               and isinstance(e.get("plot"), dict))
    return f"{own} plot(s) of their own, {kept} kept while sharing"
