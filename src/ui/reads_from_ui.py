"""**Reads from ▸** on a subproject's right-click in the sidebar (piece
J.10; subprojects.md, *What a model reads from the other subprojects*).

Each other subproject with a tick: ticked for those the subproject's
models are given. "(linked)" or "(adapted from)" after one that is on by
default (``subproject_context.defaults``). A tick changes what is stored
only where it differs from the default; the status bar says what changed,
with Undo. Shown only in a project with more than one subproject; greyed
in an unsaved project. The words are here (``subproject_words`` holds the
sidebar's others).
"""

from __future__ import annotations

from typing import Any, Optional

from src.ai import subproject_context as sc
from src.ui import subproject_words as sw

READS_FROM = "Reads from"
READS_TIP = ("Reads from: the other subprojects whose plot, summaries and connected timeline "
             "events this subproject's models are given as background (the chat, for now). "
             "Linked and adapted-from subprojects, and those the Studio brings cards or a card's "
             "text from, are ticked to start. Nothing is copied into "
             "your writing, and private details are never given.")
READS_UNSAVED = ("Save the project first: what a subproject reads is kept in the file beside "
                 "the project.")
from src.ai import studio_context as _stc  # noqa: E402  (B.9: the Studio's three reasons)
WHY_WORDS = {sc.LINKED: "linked", sc.ADAPTED: "adapted from",
             _stc.LINKED_CARDS: "cards linked", _stc.COPIED_CARDS: "cards copied",
             _stc.CARD_TEXT: "cards' text"}
ITEM_TIP = ("{other}: its plot in outline, the summaries kept for its parts and the timeline "
            "events connected to it are given to {name}'s models as background. Nothing is "
            "copied into {name}.")
NOW_READS = "{name}'s models now read {other}."
NO_LONGER = "{name}'s models no longer read {other}."
DATA = "reads"                                   # the kind filter leaves these texts alone


def label(project: Any, other: Any, default_why: Optional[str]) -> str:
    name = sc.name_of(project, other)
    words = WHY_WORDS.get(default_why or "")
    return f"{name} ({words})" if words else name


def add_to_row_menu(tree: Any, menu: Any, scope: Any, actions: dict) -> None:
    """A subproject's right-click ▸ **Reads from ▸** (more than one
    subproject only)."""
    try:
        project = tree.me.project
        if not sc.several(project):
            return
        sub = menu.addMenu(READS_FROM)
        sub.menuAction().setData(DATA)
        sub.menuAction().setToolTip(READS_TIP)
        sub.setToolTipsVisible(True)
        sw.mark(sub)
        if not sc.store.can_keep(project):
            sub.setEnabled(False)
            sub.menuAction().setToolTip(READS_UNSAVED)
            return
        me = sc._key(scope)
        defaults = sc.defaults(project, scope)
        reading = set(sc.why(project, scope))
        name = sc.name_of(project, scope)
        for key in sc._keys(project):
            if key == me:
                continue
            act = sub.addAction(label(project, key, defaults.get(key)))
            act.setData(DATA)
            act.setCheckable(True)
            act.setChecked(key in reading)
            act.setToolTip(ITEM_TIP.format(other=sc.name_of(project, key), name=name))
            act.triggered.connect(lambda checked=False, k=key: tick(tree, scope, k, checked))
    except Exception as e:                       # a menu never breaks on it
        print(f"[reads from] row menu: {e}")


def tick(tree: Any, scope: Any, other: Any, on: bool) -> bool:
    """Tick or untick ``other`` for ``scope``; said on the status bar with
    Undo (the whole ``"reads"`` key put back)."""
    try:
        project = tree.me.project
        before = sc.stored(project)
        if not sc.set_reads(project, scope, sc._scope(sc._key(other)), on):
            return False
        words = (NOW_READS if on else NO_LONGER).format(name=sc.name_of(project, scope),
                                                         other=sc.name_of(project, other))
        if hasattr(tree, "announce"):
            tree.announce(words, undo=True, undo_fn=lambda: undo(tree, before))
        return True
    except Exception as e:
        print(f"[reads from] tick: {e}")
        return False


def undo(tree: Any, before: Any) -> None:
    try:
        sc.restore(tree.me.project, before)
    except Exception as e:
        print(f"[reads from] undo: {e}")
