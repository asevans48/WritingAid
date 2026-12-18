"""Reading the plot of a subproject that is not the open one (piece J.6;
subprojects.md, danger 4).

``project.story_planning`` is the open subproject's plot (J.5). A reader
that works on another subproject (inside
``project_kind.as_manuscript(project, scope)``, a Critique of another
manuscript, a readiness run in a background thread) reads that one's plot
here instead:

* ``plot_for(project, scope)``: the plot ``scope`` uses (None or ``"main"``:
  the first subproject's). Changes nothing, so it is safe in any thread.
* ``plot_here(project)``: the plot for the manuscript ``as_manuscript``
  names on this thread; outside one, ``project.story_planning`` as before.
* ``plot_of_manuscript(project, manuscript)``: the same for a manuscript
  object (the Critique's ``manuscript_override``).

A project built without J.5's attributes, or a stand-in object, answers
with ``story_planning`` as before.

J.7: ``plot_for``, ``plot_here`` and ``plot_of_manuscript`` give the
subproject's **whole** plot: its own items and the ones it links from
other subprojects (``plot_links.with_linked``), as a copy; with no links,
the plot object itself, as before. ``marked=True`` ends a linked item's
title "(from The Storm)" (for a model's context and the Critique).
``own_plot`` is the plot without links. No Qt.
"""

from __future__ import annotations

from typing import Any, Optional


def _held(project: Any) -> bool:
    return getattr(project, "_first_plot", None) is not None


def own_plot(project: Any, scope: Optional[str]) -> Any:
    """The ``StoryPlanning`` ``scope`` uses, without syncing or repointing
    anything, and without what it links. When it is the open subproject's
    plot, the live object (``project.story_planning``, even if just
    assigned) is returned."""
    if project is None:
        return None
    live = getattr(project, "story_planning", None)
    if not _held(project):
        return live
    from src.models import project_kind as pk
    if scope is pk.PROJECT:
        return live
    from src.models import subproject_plots as plots
    try:
        want = plots._plot_of(project, scope)
        have = plots._plot_of(project, getattr(project, "_plot_holder", None))
    except Exception:
        return live
    return live if want is have else want


def _whole(project: Any, scope: Any, base: Any, marked: bool) -> Any:
    if base is None or not _held(project):
        return base
    from src.data import plot_links           # J.7: what it links, read live
    return plot_links.with_linked(project, scope, base=base, marked=marked)


def plot_for(project: Any, scope: Optional[str], marked: bool = False) -> Any:
    """``scope``'s whole plot (J.7: with what it links; with no links, the
    plot object ``own_plot`` gives). Changes nothing."""
    base = own_plot(project, scope)
    from src.models import project_kind as pk
    if project is None or scope is pk.PROJECT:
        return base
    return _whole(project, scope, base, marked)


def _open_whole(project: Any, marked: bool) -> Any:
    """``story_planning`` with what its holder links (the holder: whose
    plot it holds now, J.5)."""
    return _whole(project, getattr(project, "_plot_holder", None),
                  getattr(project, "story_planning", None), marked)


def plot_here(project: Any, marked: bool = False) -> Any:
    """The plot for the manuscript this thread works on: the one
    ``as_manuscript`` names, else the open one (``story_planning``), with
    what it links (J.7)."""
    if project is None:
        return None
    from src.models import project_kind as pk
    over = getattr(pk._LOCAL, "over", None)
    if over is None or over[0] is not project:
        return _open_whole(project, marked)
    if over[1] is pk.PROJECT:
        return getattr(project, "story_planning", None)
    return plot_for(project, over[1], marked)


def scope_of_manuscript(project: Any, manuscript: Any) -> Any:
    """The scope holding ``manuscript`` (None for the first), or ``pk.PROJECT``
    when it is none of the project's (a draft, a pasted text)."""
    from src.models import project_kind as pk
    try:
        for scope, ms in project.iter_manuscripts():
            if ms is manuscript:
                return scope
    except Exception:
        pass
    return pk.PROJECT


def plot_of_manuscript(project: Any, manuscript: Any, marked: bool = False) -> Any:
    if project is None:
        return None
    if manuscript is None:
        return _open_whole(project, marked)
    return plot_for(project, scope_of_manuscript(project, manuscript), marked)
