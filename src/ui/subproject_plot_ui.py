"""A plot for each subproject, on screen (piece J.6; subprojects.md, *A plot
for each subproject*, dangers 2 and 3).

J.5 made ``project.story_planning`` the open subproject's plot. This module
lets the app live with that safely. ``MainWindow`` and a few small modules
call it in one line each.

**The Plot screen follows.** The screen knows which subproject's plot it
was loaded with (``widget._plot_scope``) and whether it has been changed
since (``widget._plot_dirty``, set by its ``content_changed``).

* ``before_switch`` (J.3's ``about_to_switch``, before its save): a
  changed screen is read back into the outgoing plot; a clean one is not
  (a no-op never replaces the plot's object).
* ``follow`` (a follower in ``subproject_switch.FOLLOWERS``, lazy when Plot
  is not in front): the incoming plot is loaded, with the character list
  pushed in as on open; when both use the same plot nothing is reloaded.
* ``read_back`` / ``collect`` (the save's "Plot" step and the chat's
  ``keep_typing``): the screen is read back only into the plot it shows.
  A screen still showing another subproject's plot (lazy, not yet shown)
  is never read into the open one.

**One line says whose plot it is** (``WhoseLine``), under the screen's
heading, only in a project with more than one subproject: "The Storm's
plot" · "The Fall shares The Storm's plot. Give it a plot of its own…" ·
"The Fall's own plot. Share The Storm's again…". Each link asks first and
says so on the status bar with Undo.

**Late results land where they were asked for** (rule 15). A chat request
and a Plot AI question note the open subproject when they start
(``stamp``, ``_ai_asked_scope``). When the answer's plot changes are made,
``landing`` points ``story_planning`` at that subproject's plot for the
time it takes, then back; the status line names it ("Added to The Storm's
plot"). If that subproject has gone, a box offers **Add to the open plot ·
Discard**; with no answer nothing is added.

**True-story "Told in" ticks** (``told_in_choices``): with an own plot open,
its own subproject's parts first, then the others under their names.
"""

from __future__ import annotations

import html as _html
import re
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional, Tuple

from src.models import plot_reading
from src.models import subproject_plots as plots
from src.ui import subproject_words as sw

UNSET = object()


def _esc(text: str) -> str:
    return _html.escape(text, quote=False)
LINE_NAME = "plotWhoseLine"

#: The model-made plot items and the chat's plot actions (A.1, A.5, A.15).
PLOT_KINDS = ("plot_event", "subplot", "promise", "tension", "theme")
PLOT_BLOCK = re.compile(r"<(?P<tag>create_(?:plot_event|subplot|promise|tension|theme))>"
                        r"\s*.*?\s*</(?P=tag)>", re.S | re.I)
PLOT_ACTIONS = {"update_story_outline", "update_plot_event", "delete_plot_event",
                "update_subplot", "update_promise", "update_tension", "update_theme"}

HERE, THERE, OPEN, DISCARD = "here", "there", "open", "discard"


# ── Small helpers ──────────────────────────────────────────────────────

def _project(mw: Any) -> Any:
    return getattr(mw, "current_project", None)


def _widget(mw: Any) -> Any:
    w = getattr(mw, "story_planning_widget", None)
    if w is None:
        return None
    try:
        from PyQt6 import sip
        if sip.isdeleted(w):
            return None
    except Exception:
        pass
    return w


def _sid(scope: Any) -> Optional[str]:
    return None if scope in (None, "", "main") else scope


def open_scope(project: Any) -> Optional[str]:
    """The open subproject (None: the first)."""
    return _sid(getattr(project, "active_subproject_id", None))


_NAMES: Dict[str, str] = {}      # a subproject's name when a request noted it (it may be dropped)


def scope_now(mw: Any) -> Any:
    """The open subproject, as a request notes it when it starts."""
    project = _project(mw)
    if project is None:
        return UNSET
    scope = open_scope(project)
    if scope is not None:
        _NAMES[scope] = name_of(project, scope)
    return scope


def name_of(project: Any, scope: Any) -> str:
    sid = _sid(scope)
    try:
        if sid is not None and project.get_subproject(sid) is None and sid in _NAMES:
            return _NAMES[sid]
        return project.scope_label(sid) or sw.say(sw.MAIN, project)
    except Exception:
        return sw.say(sw.MAIN, project)


def _several(project: Any) -> bool:
    return bool(project is not None and getattr(project, "subprojects", None))


def _gone(project: Any, scope: Any) -> bool:
    sid = _sid(scope)
    return sid is not None and project.get_subproject(sid) is None


def open_plot(mw_or_project: Any) -> Any:
    """The open subproject's plot, whatever a landing points at now."""
    project = getattr(mw_or_project, "current_project", mw_or_project)
    if project is None:
        return None
    return plots.plot_of(project, open_scope(project))


def _dump(plot: Any) -> str:
    try:
        return plot.model_dump_json()
    except Exception:
        return repr(plot)


# ── What the Plot screen holds ─────────────────────────────────────────

def _mark_loaded(w: Any, scope: Any) -> None:
    w._plot_scope = _sid(scope)
    w._plot_dirty = False


def _changed(w: Any) -> None:
    w._plot_dirty = True


def shows_open(mw: Any) -> bool:
    """Whether the Plot screen shows the plot ``story_planning`` holds now
    (True when the screen was never tracked: as before J.6)."""
    project, w = _project(mw), _widget(mw)
    if project is None or w is None:
        return False
    s = getattr(w, "_plot_scope", UNSET)
    if s is UNSET:
        return True
    plots.sync(project)
    return (plots.plot_of(project, s)
            is plots.plot_of(project, getattr(project, "_plot_holder", None)))


def read_back(mw: Any, only_if_changed: bool = False) -> bool:
    """The Plot screen into the plot it shows, when that is the one open.
    A box Qt has deleted raises, as the save expects."""
    project, w = _project(mw), _widget(mw)
    from src.ui import project_screens
    if not project_screens.filled(mw, project_screens.PLOT):     # SP.12: not this project's
        return False
    if project is None or w is None or not shows_open(mw):
        return False
    if only_if_changed and not getattr(w, "_plot_dirty", True):
        return False
    project.story_planning = w.get_data()
    plots.sync(project)
    w._plot_dirty = False                        # what it shows is in its plot now
    return True


def collect(mw: Any) -> None:
    """The save's "Plot" step (``save_guard.parts``): as before, but never
    into another subproject's plot, and during a switch only if changed."""
    read_back(mw, only_if_changed=bool(getattr(mw, "_plot_switching", False)))


def load(mw: Any) -> None:
    """Load the open subproject's plot into the Plot screen (on open and
    after a switch), with the character list, and redraw the line."""
    project, w = _project(mw), _widget(mw)
    if project is None or w is None:
        return
    plots.sync(project)
    w.load_data(project.story_planning)
    _mark_loaded(w, getattr(project, "_plot_holder", None))
    try:
        mw._push_characters_to_plot_widget()
    except Exception as e:
        print(f"[subproject plot] characters: {e}")
    refresh_line(mw)


def show_open(mw: Any) -> None:
    """Redraw the Plot screen from the project after a change (the model's
    new items, the chat's changes, an Undo). While a late result lands in
    another subproject's plot, nothing is redrawn (``landing`` redraws the
    open one afterwards if it changed)."""
    project, w = _project(mw), _widget(mw)
    if project is None or w is None:
        return
    if getattr(mw, "_plot_landing", UNSET) is not UNSET:
        return
    w.load_data(project.story_planning)
    _mark_loaded(w, getattr(project, "_plot_holder", None))


# ── The switch (J.3's list) ────────────────────────────────────────────

def before_switch(mw: Any) -> None:
    """Before the swap: a changed Plot screen into the outgoing plot."""
    try:
        read_back(mw, only_if_changed=True)
    except Exception as e:                       # never stops a switch
        print(f"[subproject plot] before the switch: {e}")
    mw._plot_switching = True


def switch_done(mw: Any) -> None:
    mw._plot_switching = False


def follow(mw: Any) -> None:
    """The Plot screen follows the open subproject (lazy when not shown)."""
    project, w = _project(mw), _widget(mw)
    if project is None or w is None:
        return
    plots.sync(project)
    s = getattr(w, "_plot_scope", UNSET)
    if s is not UNSET and plots.plot_of(project, s) is project.story_planning:
        w._plot_scope = getattr(project, "_plot_holder", None)    # the same plot: not reloaded
        refresh_line(mw)
        return
    load(mw)


def follow_pictures(mw: Any) -> None:
    """Visuals' "Lookup plot beat…" lists the open subproject's events."""
    gen = getattr(mw, "image_generator", None)
    project = _project(mw)
    if gen is None or project is None or not hasattr(gen, "set_plot_events"):
        return
    plot = open_plot(project)
    events = getattr(getattr(plot, "freytag_pyramid", None), "events", None) or []
    gen.set_plot_events(events)


# ── Whose plot: the line under the heading ─────────────────────────────

def line_words(project: Any) -> Tuple[str, str]:
    """(the line's rich text, its link: "give", "share" or "")."""
    scope = open_scope(project)
    first = name_of(project, None)
    if scope is None:
        return _esc(sw.PLOT_FIRST.format(first=first)), ""
    name = name_of(project, scope)
    if plots.state(project, scope) == plots.OWN:
        text = _esc(sw.PLOT_OWN.format(name=name))
        link = _esc(sw.PLOT_SHARE_AGAIN.format(first=first))
        return f"{text} <a href='share'>{link}</a>", "share"
    text = _esc(sw.PLOT_SHARES.format(name=name, first=first))
    return f"{text} <a href='give'>{_esc(sw.PLOT_GIVE)}</a>", "give"


def _style(label: Any) -> None:
    from src.ui import story_look
    if story_look.on():
        from src.ui import fonts
        from src.ui.styles import T
        fonts.give(label, "body", f"color: {T['text-soft']}; padding: 0 0 6px 0;")
        label.setMaximumWidth(820)
    else:
        from src.ui.styles import COLORS
        label.setStyleSheet(f"color: {COLORS['ink_faint']}; font-size: 12px;")


def _holds(lay: Any, target: Any) -> bool:
    for i in range(lay.count()):
        item = lay.itemAt(i)
        if item.widget() is target:
            return True
        if item.layout() is not None and _holds(item.layout(), target):
            return True
    return False


def _place(lay: Any, target: Any, line: Any) -> bool:
    """Put ``line`` under ``target`` in the nearest column (a QVBoxLayout)
    holding it, however deep (N.8b's heading row puts the explanation in a
    row of its own inside a column)."""
    for i in range(lay.count()):
        item = lay.itemAt(i)
        sub = item.layout()
        if sub is not None and _holds(sub, target):
            if _place(sub, target, line):
                return True
            if lay.inherits("QVBoxLayout"):
                lay.insertWidget(i + 1, line)
                return True
            return False
        if item.widget() is target and lay.inherits("QVBoxLayout"):
            lay.insertWidget(i + 1, line)
            return True
    return False


def attach_line(widget: Any) -> Any:
    """The line under the Plot screen's heading (made once, hidden)."""
    line = getattr(widget, "_whose_line", None)
    if line is not None:
        return line
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel
    line = QLabel()
    line.setObjectName(LINE_NAME)
    line.setWordWrap(True)
    line.setTextFormat(Qt.TextFormat.RichText)
    line.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                 | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
    sw.mark(line)
    _style(line)
    line.setVisible(False)
    explanation = getattr(widget, "explanation_label", None)
    placed = False
    if explanation is not None:
        for host in (explanation.parentWidget(), widget):
            if host is not None and host.layout() is not None and _place(host.layout(), explanation, line):
                placed = True
                break
    if not placed:
        widget.layout().insertWidget(1, line)
    widget._whose_line = line
    return line


def show_line(widget: Any, project: Any) -> None:
    """Fill the line for ``project`` (hidden with one subproject)."""
    line = attach_line(widget)
    if not _several(project):
        line.setVisible(False)
        return
    text, _link = line_words(project)
    line.setText(text)
    line.setToolTip("")
    line.setVisible(True)


def refresh_line(mw: Any) -> None:
    w = _widget(mw)
    if w is None:
        return
    try:
        show_line(w, _project(mw))
    except Exception as e:
        print(f"[subproject plot] line: {e}")
    from src.ui import plot_links_ui              # J.7: the linked groups, read live
    plot_links_ui.refresh(mw)


def _on_link(mw: Any, href: str) -> None:
    try:
        if href == "give":
            give_own(mw)
        elif href == "share":
            share_again(mw)
    except Exception as e:                       # never escape a slot
        print(f"[subproject plot] {href}: {e}")


# ── Give it a plot of its own · Share again ───────────────────────────

def ask(mw: Any, title: str, text: str, yes: str) -> bool:
    """A sentence and two buttons; False without an answer (no app)."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return False
    box = QMessageBox(mw if hasattr(mw, "isWindow") else None)
    box.setWindowTitle(title)
    box.setText(text)
    go = box.addButton(yes, QMessageBox.ButtonRole.AcceptRole)
    box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(go)
    box.exec()
    return box.clickedButton() is go


def _announce(mw: Any, text: str, undo_fn: Any) -> None:
    tree = getattr(getattr(mw, "manuscript_editor", None), "manuscript_tree", None)
    try:
        if tree is not None and hasattr(tree, "announce"):
            tree.announce(text, undo=undo_fn is not None, undo_fn=undo_fn)
            return
    except Exception as e:
        print(f"[subproject plot] status: {e}")
    try:
        mw.statusBar().showMessage(text, 8000)
    except Exception:
        pass


def _events(plot: Any) -> str:
    n = len(getattr(getattr(plot, "freytag_pyramid", None), "events", None) or [])
    return sw.events_word(n)


def _after_change(mw: Any) -> None:
    load(mw)
    try:
        mw._on_content_changed()
    except Exception:
        pass


def give_own(mw: Any, scope: Any = UNSET, asking: bool = True) -> bool:
    """Give a sharing subproject a plot of its own (asked first). Undo on
    the status bar shares again; nothing is deleted either way."""
    project = _project(mw)
    if project is None:
        return False
    scope = open_scope(project) if scope is UNSET else _sid(scope)
    if scope is None or plots.state(project, scope) != plots.SHARES:
        return False
    name, first = name_of(project, scope), name_of(project, None)
    from src.data import plot_links               # J.7: a new plot links the one it shared
    kept = project._own_plots.get(scope) if hasattr(project, "_own_plots") else None
    linking = kept is None and plot_links.store.can_keep(project)
    if asking:
        ask_text = sw.PLOT_GIVE_ASK_LINKED if linking else sw.PLOT_GIVE_ASK
        text = (sw.PLOT_GIVE_BACK.format(name=name, first=first, events=_events(kept))
                if kept is not None else ask_text.format(name=name, first=first))
        if not ask(mw, sw.PLOT_GIVE_TITLE, text, sw.PLOT_GIVE_YES):
            return False
    try:
        read_back(mw, only_if_changed=True)      # the shared plot's typing kept first
    except Exception as e:
        print(f"[subproject plot] typing: {e}")
    plots.give_own(project, scope)
    links_before: Any = UNSET
    if linking:
        before = plot_links.stored(project)
        if plot_links.link_all(project, scope, None):
            links_before = before
    _after_change(mw)
    _announce(mw, sw.PLOT_GIVEN.format(name=name),
              lambda: _undo_give(mw, scope, links_before))
    return True


def _undo_give(mw: Any, scope: Any, links_before: Any) -> None:
    """Give's Undo: the link it made goes, then it shares again."""
    project = _project(mw)
    if project is not None and links_before is not UNSET:
        from src.data import plot_links
        plot_links.restore(project, links_before)
    share_again(mw, scope, asking=False, undo=False)


def share_again(mw: Any, scope: Any = UNSET, asking: bool = True, undo: bool = True) -> bool:
    """Set a subproject with its own plot to share the first's again (asked
    first). Its own plot is kept and comes back with ``give_own``."""
    project = _project(mw)
    if project is None:
        return False
    scope = open_scope(project) if scope is UNSET else _sid(scope)
    if scope is None or plots.state(project, scope) != plots.OWN:
        return False
    name, first = name_of(project, scope), name_of(project, None)
    if asking:
        text = sw.PLOT_SHARE_ASK.format(name=name, events=_events(plots.plot_of(project, scope)))
        if not ask(mw, sw.PLOT_SHARE_TITLE, text, sw.PLOT_SHARE_YES.format(first=first)):
            return False
    try:
        read_back(mw, only_if_changed=True)      # its own plot's typing kept first
    except Exception as e:
        print(f"[subproject plot] typing: {e}")
    plots.share_again(project, scope)
    _after_change(mw)
    _announce(mw, sw.PLOT_SHARED.format(name=name, first=first),
              (lambda: give_own(mw, scope, asking=False)) if undo else None)
    return True


# ── Late results ───────────────────────────────────────────────────────

def stamp(mw: Any, worker: Any) -> None:
    """A chat request notes the open subproject when it starts."""
    try:
        worker._plot_scope = scope_now(mw)
    except Exception:
        pass


def asked(worker: Any) -> Any:
    return getattr(worker, "_plot_scope", UNSET) if worker is not None else UNSET


def ask_gone(mw: Any, name: str, open_name: str) -> Optional[bool]:
    """True: add to the open plot; False: discard; None: no answer."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return None
    box = QMessageBox(mw if hasattr(mw, "isWindow") else None)
    box.setWindowTitle(sw.PLOT_GONE_TITLE)
    box.setText(sw.PLOT_GONE_ASK.format(name=name, open=open_name))
    add = box.addButton(sw.PLOT_GONE_ADD, QMessageBox.ButtonRole.AcceptRole)
    drop = box.addButton(sw.PLOT_GONE_DISCARD, QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(drop)
    box.exec()
    clicked = box.clickedButton()
    return True if clicked is add else (False if clicked is drop else None)


def where_to(mw: Any, scope: Any) -> str:
    """Where a late plot change goes: ``HERE`` (the open plot is the one it
    was asked for, or nothing was noted), ``THERE`` (another subproject's
    plot), ``OPEN`` (its subproject has gone; the writer said add it to the
    open plot) or ``DISCARD``."""
    project = _project(mw)
    if project is None or scope is UNSET:
        return HERE
    if _gone(project, scope):
        answer = ask_gone(mw, name_of(project, scope),
                          name_of(project, open_scope(project)))
        if answer is True:
            return OPEN
        try:
            mw.statusBar().showMessage(
                sw.PLOT_GONE_DROPPED.format(name=name_of(project, scope)), 8000)
        except Exception:
            pass
        return DISCARD
    if plots.plot_of(project, scope) is plots.plot_of(project, open_scope(project)):
        return HERE
    return THERE


@contextmanager
def into(mw: Any, scope: Any) -> Iterator[None]:
    """For the time inside, ``story_planning`` is ``scope``'s plot (the
    open subproject does not change); then the open one's again. The open
    plot's typing is read back first; the screen is redrawn after only if
    the open plot changed; the status line names where it landed."""
    project = _project(mw)
    if project is None:
        yield
        return
    home = getattr(project, "_plot_holder", None)
    try:
        read_back(mw, only_if_changed=True)
    except Exception as e:
        print(f"[subproject plot] typing: {e}")
    target, mine = plots.plot_of(project, scope), plots.plot_of(project, home)
    was_target, was_mine = _dump(target), _dump(mine)
    plots.swap(project, scope)
    mw._plot_landing = scope
    try:
        yield
    finally:
        mw._plot_landing = UNSET
        landed = project.story_planning
        plots.swap(project, home)
        if _dump(open_plot(project)) != was_mine:
            show_open(mw)
        if landed is not None and _dump(landed) != was_target:
            try:
                mw.statusBar().showMessage(
                    sw.PLOT_ADDED_TO.format(name=name_of(project, scope)), 8000)
            except Exception:
                pass


@contextmanager
def landing(mw: Any, scope: Any, way: str) -> Iterator[None]:
    if way == THERE:
        with into(mw, scope):
            yield
    else:
        yield


def has_plot_parts(text: str, actions: Any) -> bool:
    return bool(PLOT_BLOCK.search(text or "")) or any(
        t in PLOT_ACTIONS for t, _d in (actions or []))


def drop_plot_parts(text: str, actions: Any) -> Tuple[str, List[Tuple[str, Dict[str, Any]]]]:
    return (PLOT_BLOCK.sub("", text or ""),
            [(t, d) for t, d in (actions or []) if t not in PLOT_ACTIONS])


def sort_out(mw: Any, scope: Any, text: str, actions: Any) -> Tuple[str, Any, str]:
    """A chat reply's changes, before they are made: (text, actions, way).
    The box is asked only when the reply changes the plot and the
    subproject it was asked in has gone; a discard leaves the plot parts out
    (the rest of the reply is made as before)."""
    if scope is UNSET or not has_plot_parts(text, actions):
        return text, actions, HERE
    way = where_to(mw, scope)
    if way == DISCARD:
        text, actions = drop_plot_parts(text, actions)
    return text, actions, way


def card_add(mw: Any, kind: str, data: Dict[str, Any]) -> bool:
    """The Plot AI's "+ Add to project" card: a plot item lands in the plot
    of the subproject open when the question was asked."""
    create = getattr(mw, "_create_from_plot_ai_suggestion")
    w = _widget(mw)
    scope = getattr(getattr(w, "plot_manager", None), "_ai_asked_scope", UNSET)
    if kind not in PLOT_KINDS or scope is UNSET:
        return create(kind, data)
    way = where_to(mw, scope)
    if way == DISCARD:
        return False
    with landing(mw, scope, way):
        return create(kind, data)


def put_back(mw: Any, scope: Any, plot: Any) -> None:
    """An Undo's copy back into the plot it was taken from (in place, so a
    plot that is not open is not touched otherwise), and the screen redrawn
    if that is the open one. ``scope`` UNSET: as before J.6."""
    project = _project(mw)
    if project is None:
        return
    if scope is UNSET:
        project.story_planning = plot
        show_open(mw)
        return
    target = plots.plot_of(project, scope)
    if target is None or plot is None or target is plot:
        return
    for key, value in plot.__dict__.items():
        setattr(target, key, value)
    try:
        object.__setattr__(target, "__pydantic_fields_set__", set(plot.__pydantic_fields_set__))
    except Exception:
        pass
    extra = getattr(plot, "__pydantic_extra__", None)
    if isinstance(extra, dict) and getattr(target, "__pydantic_extra__", None) is not None:
        target.__pydantic_extra__.clear()
        target.__pydantic_extra__.update(extra)
    if target is open_plot(project):
        show_open(mw)


def holder_of(project: Any) -> Any:
    """Whose plot ``story_planning`` holds now (for an Undo's copy)."""
    if project is None or getattr(project, "_first_plot", None) is None:
        return UNSET
    return getattr(project, "_plot_holder", None)


# ── True-story "Told in" ticks (plot/timeline_fields.py) ──────────────

def _told_label(project: Any, ch: Any) -> str:
    """As ``people_timeline.chapter_choices`` labels a chapter, without
    its manuscript's name."""
    from src.models import project_kind as pk
    n = int(getattr(ch, "number", 0) or 0)
    head = pk.say(project, f"Chapter {n}") if n else pk.say(project, "Chapter")
    title = (getattr(ch, "title", "") or "").strip()
    return f"{head} · {title}" if title and title != head else head


def told_in_choices(project: Any) -> List[Tuple[str, str]]:
    """(chapter id, label) for "Told in": as before, unless the open
    subproject has its own plot: then its own parts first, then the
    others' under their names."""
    from src.data import people_timeline as pt
    rows = pt.chapter_choices(project)
    scope = open_scope(project) if project is not None else None
    if scope is None or plots.state(project, scope) != plots.OWN:
        return rows
    mine, others = [], []
    for s, _ms, ch in pt._chapters(project):
        if _sid(s) == scope:
            mine.append((ch.id, _told_label(project, ch)))
        else:
            others.append((ch.id, f"{_told_label(project, ch)} ({name_of(project, s)})"))
    return mine + others


# ── Install (one call line in MainWindow) ──────────────────────────────

def install(mw: Any) -> None:
    w = _widget(mw)
    if w is None:
        return
    w.content_changed.connect(lambda: _changed(w))
    line = attach_line(w)
    line.linkActivated.connect(lambda href: _on_link(mw, href))
    pm = getattr(w, "plot_manager", None)
    if pm is not None:
        pm._scope_now = lambda: scope_now(mw)
    from src.ui import plot_links_ui              # J.7: Bring in ▸ and the linked groups
    plot_links_ui.install(mw)
