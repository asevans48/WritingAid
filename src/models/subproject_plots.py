"""A plot for each subproject: how it is held (piece J.5; subprojects.md,
*A plot for each subproject*).

``project.story_planning`` is the **open** subproject's plot, the way
``project.manuscript`` is the open manuscript. The project file still holds
the first subproject's plot under ``story_planning`` (``model_dump`` is
canonical); the others' own plots are kept in ``<project>.plots.json``
(``src/data/plot_store.py``).

Four private attributes on ``WriterProject`` hold it:

* ``_first_plot``: the first subproject's ``StoryPlanning``, always;
* ``_own_plots``: ``{subproject id: StoryPlanning}``;
* ``_plot_shared``: ``{subproject id: bool}`` (an entry: True, it shares
  again and its own plot is kept unseen; False, it uses its own);
* ``_plot_holder``: whose plot ``story_planning`` holds now (None: the
  first subproject's, or a subproject's id).

Three states (``state``): ``"first"``, ``"shares"`` (no entry, or an entry
set to share again: the first's plot, the same object, editable) and
``"own"``. Only pointers move; nothing is copied, and nothing here deletes
a plot.

No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

FIRST = "first"
SHARES = "shares"
OWN = "own"


def _ensure(project: Any) -> None:
    """Fill the private attributes for a project built without them."""
    if getattr(project, "_first_plot", None) is None:
        holder = getattr(project, "_plot_holder", None)
        own = getattr(project, "_own_plots", None) or {}
        # Never adopt an own plot as the first's.
        if holder is None or not any(project.story_planning is p for p in own.values()):
            project._first_plot = project.story_planning
    if getattr(project, "_own_plots", None) is None:
        project._own_plots = {}
    if getattr(project, "_plot_shared", None) is None:
        project._plot_shared = {}


def _sid(scope: Optional[str]) -> Optional[str]:
    return None if scope in (None, "", "main") else scope


def state(project: Any, scope: Optional[str]) -> str:
    """``"first"``, ``"shares"`` or ``"own"``."""
    _ensure(project)
    sid = _sid(scope)
    if sid is None:
        return FIRST
    if project._plot_shared.get(sid) is False and sid in project._own_plots:
        return OWN
    return SHARES


def _plot_of(project: Any, scope: Optional[str]) -> Any:
    sid = _sid(scope)
    if state(project, sid) == OWN:
        return project._own_plots[sid]
    return project._first_plot


def plot_of(project: Any, scope: Optional[str]) -> Any:
    """The ``StoryPlanning`` that ``scope`` uses (the first's, for a
    sharing one). None and ``"main"`` both mean the first subproject."""
    sync(project)
    return _plot_of(project, scope)


def all_plots(project: Any) -> List[Any]:
    """Every plot object held: the first's, then each own plot."""
    _ensure(project)
    return [project._first_plot] + list(project._own_plots.values())


def sync(project: Any) -> None:
    """Like ``_sync_active_manuscript``. Code assigns
    ``project.story_planning = …``: a new object found there is adopted as
    the holder's plot; an object that is another scope's plot is refused
    and the holder's restored."""
    _ensure(project)
    holder = getattr(project, "_plot_holder", None)
    expected = _plot_of(project, holder)
    current = project.story_planning
    if current is not expected:
        if current is None or any(current is p for p in all_plots(project)):
            print("[subproject plots] Refusing another subproject's plot; "
                  "restoring the open one's.")
            project.story_planning = expected
        elif state(project, holder) == OWN:
            project._own_plots[holder] = current
        else:
            project._first_plot = current
    # The holder's subproject left the list without a switch: follow the
    # open one (its plot, if it had its own, stays held).
    if holder is not None and project.get_subproject(holder) is None:
        active = project.active_subproject_id
        target = active if project.get_subproject(active) is not None else None
        project.story_planning = _plot_of(project, target)
        project._plot_holder = target


def swap(project: Any, new_scope: Optional[str]) -> None:
    """Sync, then point ``story_planning`` at ``new_scope``'s plot."""
    sync(project)
    sid = _sid(new_scope)
    project.story_planning = _plot_of(project, sid)
    project._plot_holder = sid


def _repoint(project: Any) -> None:
    holder = getattr(project, "_plot_holder", None)
    project.story_planning = _plot_of(project, holder)


def give_own(project: Any, scope: Optional[str]) -> Optional[Any]:
    """Give a subproject a plot of its own: the one it had before, if it was
    set to share again, else a new empty one. Returns its plot (None for
    the first subproject, which always has its own)."""
    sid = _sid(scope)
    if sid is None:
        return None
    sync(project)
    if sid not in project._own_plots:
        from src.models.project import StoryPlanning
        project._own_plots[sid] = StoryPlanning()
    project._plot_shared[sid] = False
    _repoint(project)
    return project._own_plots[sid]


def share_again(project: Any, scope: Optional[str]) -> bool:
    """Set a subproject to share the first one's plot again. Its own plot
    is kept, unseen, and comes back with ``give_own``. True if it changed."""
    sid = _sid(scope)
    if sid is None or state(project, sid) != OWN:
        return False
    sync(project)
    project._plot_shared[sid] = True
    _repoint(project)
    return True


def has_entries(project: Any) -> bool:
    _ensure(project)
    return bool(project._plot_shared)


def entries(project: Any) -> Dict[str, Dict[str, Any]]:
    """``{id: {"shared": bool, "plot": StoryPlanning or None}}`` for every
    subproject with an entry, those dropped meanwhile included."""
    sync(project)
    return {sid: {"shared": bool(shared), "plot": project._own_plots.get(sid)}
            for sid, shared in project._plot_shared.items()}


def adopt(project: Any, sid: str, plot: Any, shared: bool) -> None:
    """Put a stored plot back (the plots file, or a recovery copy)."""
    _ensure(project)
    if plot is not None:
        project._own_plots[sid] = plot
    project._plot_shared[sid] = bool(shared)


def settle(project: Any) -> None:
    """After stored plots were put back: point ``story_planning`` at the
    open subproject's plot."""
    sync(project)
    active = project.active_subproject_id
    target = active if project.get_subproject(active) is not None else None
    project._plot_holder = target
    _repoint(project)


def canonical(project: Any, data: Any, passthrough: Dict[str, Any]) -> None:
    """In a dump, ``story_planning`` is always the first subproject's."""
    sync(project)
    first = project._first_plot
    if (first is not project.story_planning and isinstance(data, dict)
            and "story_planning" in data):
        data["story_planning"] = first.model_dump(**passthrough)
