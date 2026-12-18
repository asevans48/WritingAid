"""The Studio's screen follows a switch of subproject (piece B.2).

Since B.1 ``project.video_studio`` is the open subproject's Studio. The
Studio's screen (``VideoStudioWidget``) was built once and its board keeps
the Studio object it was given; here it is pointed at the one now open:

* ``switched``: called from the ``video_studio`` follower
  (``subproject_switch``). When the open Studio is another object (a
  subproject with a Studio of its own), the board, the strip, the inspector
  and the look's controls load it, once; when it is the same (two sharing
  subprojects), only the list of parts is filled again, as before. Nothing
  is built (J.3's rule).
* ``keeps_part``: the part last worked on is kept, not cleared, when it is
  a part of another subproject of the project (design danger: a sharing
  subproject's switch marked the project changed and lost the first
  subproject's part).
* ``delete_card``: a card's clip files are deleted only when no card in
  any Studio still names them (danger 7); the status line says when one
  is kept for another subproject.
* ``kept_providers``: an editor left open across a switch reads the
  Studio and the parts it opened on (danger 4).

Words on screen come from the Studio's own lines ("scene(s)", "hop(s)")
and the open subproject's name. No stored format changes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

calls: Dict[str, int] = {}          # "load" / "parts" → runs (the tests count them)


def _count(name: str) -> None:
    calls[name] = calls.get(name, 0) + 1


def _open_studio(project: Any) -> Any:
    try:
        from src.models import subproject_studios
        subproject_studios.sync(project)
    except Exception as e:                       # a project without subprojects' Studios
        print(f"[studio follow] {e}")
    return getattr(project, "video_studio", None)


def label(project: Any) -> str:
    """The open subproject's name where the project has more than one
    Studio; "" otherwise (the status line then reads as before)."""
    try:
        from src.models import subproject_studios as sps
        if len(sps.every(project)) < 2:
            return ""
        return sps.open_label(project)
    except Exception:
        return ""


def status(sw: Any) -> str:
    """"The Fall's Studio: 2 scene(s), 1 hop(s) — all chapters." (B.3:
    "Shared with The Storm: …" for a sharing subproject; the first
    subproject's name only where the project has more than one Studio;
    nothing added in a project with one subproject)."""
    project = getattr(sw, "_project", None)
    st = getattr(project, "video_studio", None) if project is not None else None
    if st is None:
        return ""
    combo = getattr(sw, "_chapter_combo", None)
    part = (combo.currentText() if combo is not None and combo.currentData() else "")
    if not part:
        from src.models.project_kind import say
        part = say(None, "all chapters")
    from src.ui import studio_own_ui                 # B.3: "The Fall's Studio" / "Shared with …"
    name = studio_own_ui.whose(project)
    head = f"{name}: " if name else ""
    return f"{head}{len(st.scenes)} scene(s), {len(st.hops)} hop(s) — {part}."


def switched(mw: Any) -> None:
    """The ``video_studio`` follower (in place of the bare
    ``_populate_chapter_combo``)."""
    sw = getattr(mw, "video_studio_widget", None)
    if sw is None:
        return
    follow(sw)


def follow(sw: Any) -> bool:
    """Point the Studio's screen at the open subproject's Studio. True when
    the board loaded another Studio; False when only the parts were filled
    again."""
    project = getattr(sw, "_project", None)
    canvas = getattr(sw, "_canvas", None)
    if project is None or canvas is None:
        if hasattr(sw, "_populate_chapter_combo"):
            sw._populate_chapter_combo()
        return False
    st = _open_studio(project)
    if st is None:
        # The project never had a Studio and none is open: as before, the
        # screen fills the parts and shows the empty board it has.
        _count("parts")
        sw._populate_chapter_combo()
        return False
    if getattr(canvas, "_studio", None) is st:
        _count("parts")
        sw._populate_chapter_combo()
        return False
    _count("load")
    canvas.load_studio(st)
    sw._populate_chapter_combo()
    for name in ("_sync_backends_from_settings", "_refresh_backend_info",
                 "_load_styles_into_toolbar"):
        fn = getattr(sw, name, None)
        if fn is not None:
            try:
                fn()
            except Exception as e:               # the board is loaded either way
                print(f"[studio follow] {name}: {e}")
    line = status(sw)
    if line:
        sw._update_status(line)
    return True


# ── The part last worked on ────────────────────────────────────────────

def keeps_part(project: Any, chapter_id: str) -> bool:
    """Whether a stored part that is not in the open subproject is kept
    (it is a part of another subproject of the project) rather than
    cleared (it is in no subproject: a deleted part)."""
    if project is None or not chapter_id:
        return False
    try:
        from src.models import subproject_studios
        return subproject_studios.part_elsewhere(project, chapter_id)
    except Exception:
        return False


# ── Deleting a card's files (danger 7) ─────────────────────────────────

def delete_card(sw: Any, studio: Any, scene: Any) -> Tuple[List[str], List[str]]:
    """Take ``scene`` out of ``studio``, then delete each of its clip files
    that no card in any Studio of the project still names. Returns
    (deleted, kept). A file another subproject's Studio uses is kept and
    the status line says so; a file that cannot go is kept."""
    project = getattr(sw, "_project", None)
    paths = []
    for c in getattr(scene, "clips", None) or []:
        for path_str in (c.file_path, c.sidecar_path):
            if path_str and path_str not in paths:
                paths.append(path_str)
    studio.delete_scene(scene.id)
    deleted: List[str] = []
    kept: List[str] = []
    elsewhere = 0
    for path_str in paths:
        try:
            p = Path(path_str)
            if not p.exists():
                continue
            if project is not None and _named_anywhere(path_str, project):
                kept.append(path_str)
                elsewhere += 1
                continue
            p.unlink()
            deleted.append(path_str)
        except Exception as e:
            print(f"[video_studio] clip cleanup: {e}")
            kept.append(path_str)
    if elsewhere:
        try:
            sw._update_status(f"Kept {elsewhere} file(s) another card still uses.")
        except Exception:
            pass
    return deleted, kept


def _named_anywhere(path: str, project: Any) -> bool:
    """Only the same file counts here (a clip's name, ``clip_001_…``, is
    the same in every card's folder)."""
    try:
        from src.models import subproject_studios
        return subproject_studios.still_used_anywhere(path, project, by_name=False)
    except Exception:
        return False


# ── Editors keep their Studio (danger 4) ───────────────────────────────

def kept_providers(sw: Any) -> Tuple[Callable[[], Any], Callable[[], Any]]:
    """(chapters provider, scenes provider) for a window left open: they
    read the manuscript and the Studio that were open when it opened."""
    project = getattr(sw, "_project", None)
    manuscript = getattr(project, "manuscript", None) if project is not None else None
    studio = sw._studio()

    def chapters():
        from src.ui.video_studio import part_choices   # B.4: and what its cards read elsewhere, read-only
        return part_choices.editor_rows(project, manuscript, studio, sw._chapters_snapshot_for_reading(manuscript))

    def scenes():
        return sw._scenes_snapshot_for_reading(studio)
    return chapters, scenes


def find_chapter(project: Any, chapter_id: str) -> Any:
    """A part by id in any subproject (the prose window saves to the part
    it opened on, whichever subproject is open now)."""
    if project is None or not chapter_id:
        return None
    try:
        return project.find_chapter_with_scope(chapter_id)[1]
    except Exception:
        ms = getattr(project, "manuscript", None)
        return next((c for c in (getattr(ms, "chapters", None) or [])
                     if getattr(c, "id", "") == chapter_id), None)


# ── After a checkpoint is restored ─────────────────────────────────────

def after_restore(mw: Any) -> None:
    """The project was read again from the restored files, so its Studios
    were split afresh (B.1's load). The Studio's screen is pointed at the
    new project and shows the open subproject's Studio; it no longer edits
    the project object from before the restore."""
    sw = getattr(mw, "video_studio_widget", None)
    project = getattr(mw, "current_project", None)
    if sw is None or project is None:
        return
    try:
        sw.set_project(project)
    except Exception as e:
        print(f"[studio follow] after restore: {e}")
