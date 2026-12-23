"""Marking a point of change, on the two timelines and in a part (piece
PC.6; points_of_change.md, *The point of change*).

The data is ``src/data/change_points.py``; this module draws it where the
events already are. Nothing here makes a timeline of its own (R4):

* **A plot event's box** (``plot_event_editor.py`` calls in): a tick, **A
  point of change**, and once ticked **In which part** (the subproject's
  parts, or none). Stored when the box is saved; Cancel changes nothing.
* **A plot event's card** on Plot ▸ Timeline (``plot_timeline.py``): a
  small chip, "Point of change", on a marked card; its right-click has **A
  point of change** (stored at once).
* **A world event's box and its row** on World ▸ History & Timeline
  (``timeline_builder.py``): the same tick; a marked row begins "◆ " with
  "A point of change" in its tooltip; its right-click has **A point of
  change** and, for one not placed in the story, **Place it…** (the box,
  with J.8's Appears in).
* **A part's right-click ▸ Mark a point of change here…**
  (``manuscript_tree.add_move_menu``): the plot's own event box, from the
  Plot screen's own Add, with the act and the part filled in and the tick
  on; OK adds the one event and marks it; Cancel adds nothing.
* **The chooser of points** (``entries``, ``fill_menu``, ``Chooser``): The
  start, then each subproject's points in story order, by act, with "Not
  placed in the story yet" and "In an act you have taken out". PC.8, PC.9,
  PC.11 and PC.12 use it.

Every slot catches its own errors (rule 7). Words: ``change_words``.
"""

from __future__ import annotations

from typing import Any, Callable, List, Optional, Tuple

from src.data import change_points as cp
from src.data import change_store
from src.ui import change_words as cw

TICK_NAME = "pointOfChangeTick"
PART_NAME = "pointOfChangePart"
MARK_NAME = "pointOfChangeMark"
WORLD_PREFIX = "◆ "


def _safe(fn: Callable, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot
        print(f"[change points] {getattr(fn, '__name__', 'slot')}: {e}")
        return None


def _alive(w: Any) -> bool:
    if w is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(w)
    except Exception:
        return True


def _part_word(project: Any, scope: Any) -> str:
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, scope):
            return pk.word(project, "chapter")
    except Exception:
        return "part"


def _reading_key(project: Any, scope: Any) -> str:
    from src.data import plot_links
    try:
        return plot_links._reading_key(project, scope)   # noqa: SLF001
    except Exception:
        return cp._key(scope)                    # noqa: SLF001


def _parts_scope(project: Any, key: str) -> Any:
    """Whose parts a plot's event may be placed in: the open subproject's
    when it reads that plot, else the owner's own."""
    from src.ui import subproject_plot_ui as spu
    open_scope = spu.open_scope(project)
    if _reading_key(project, open_scope) == key:
        return open_scope
    return cp._scope(key)                        # noqa: SLF001


def _part_list(project: Any, scope: Any) -> List[Tuple[str, str]]:
    try:
        ms = project.get_manuscript_for(scope)
    except Exception:
        ms = None
    out = []
    for ch in getattr(ms, "chapters", None) or []:
        title = (getattr(ch, "title", "") or "").strip() or "(untitled)"
        out.append((str(ch.id), f"{getattr(ch, 'number', '')}. {title}".lstrip(". ")))
    return out


# ── A plot event's box ─────────────────────────────────────────────────

class _PlotTick:
    def __init__(self, dialog: Any, project: Any, key: str):
        self.dialog, self.project, self.key = dialog, project, key
        eid = getattr(getattr(dialog, "event", None), "id", "") or ""
        self.before = bool(eid) and cp.is_marked(project, cp.plot_id(key, eid))
        self.before_part = cp.part_of(project, cp.plot_id(key, eid)) if self.before else None
        self.tick: Any = None
        self.part: Any = None
        self.part_label: Any = None

    def chosen_part(self) -> Optional[str]:
        if self.part is None:
            return None
        return self.part.currentData() or None

    def show_part(self, on: bool) -> None:
        for w in (self.part, self.part_label):
            if w is not None:
                w.setVisible(bool(on))


def plot_tick(dialog: Any, form: Any) -> Any:
    """The tick and In which part in a plot event's box (``form``: its
    ``QFormLayout``). None, and no row, when no project is open."""
    from src.ui import timeline_links_ui as tlu
    project = tlu.project_of(dialog)
    if project is None:
        return None
    from PyQt6.QtWidgets import QCheckBox, QComboBox, QLabel, QVBoxLayout, QWidget
    mw = tlu.host_of(dialog)
    key = tlu.shown_key(mw, project) if mw is not None else _reading_key(
        project, getattr(project, "active_subproject_id", None))
    state = _PlotTick(dialog, project, key)
    pending = getattr(dialog.parentWidget(), "_pc_pending", None) if dialog.parentWidget() else None
    host = QWidget()
    col = QVBoxLayout(host)
    col.setContentsMargins(0, 0, 0, 0)
    tick = QCheckBox(cw.POINT_OF_CHANGE)
    tick.setObjectName(TICK_NAME)
    tick.setToolTip(cw.POINT_TIP)
    col.addWidget(tick)
    scope = _parts_scope(project, key)
    word = _part_word(project, scope)
    label = QLabel(cw.IN_WHICH.format(word=word))
    part = QComboBox()
    part.setObjectName(PART_NAME)
    part.setToolTip(cw.IN_WHICH_TIP.format(word=word))
    part.addItem(cw.NO_PART, "")
    for cid, text in _part_list(project, scope):
        part.addItem(text, cid)
        part.setItemData(part.count() - 1, text, 3)        # Qt.ToolTipRole: the whole title
    part.setMinimumContentsLength(12)
    part.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    row = QWidget()
    from PyQt6.QtWidgets import QHBoxLayout
    line = QHBoxLayout(row)
    line.setContentsMargins(0, 0, 0, 0)
    line.addWidget(label)
    line.addWidget(part, 1)
    col.addWidget(row)
    state.tick, state.part, state.part_label = tick, part, row
    want_part = state.before_part
    if pending:
        tick.setChecked(True)
        want_part = pending.get("part") or want_part
        if pending.get("shared"):
            note = QLabel(cw.SHARED_PLOT.format(name=tlu.name_of(project, pending["shared"])))
            note.setWordWrap(True)
            from src.ui.ui_kit import PALETTE
            note.setStyleSheet(f"color: {PALETTE['ink_faint']};")
            col.addWidget(note)
    else:
        tick.setChecked(state.before)
    if want_part:
        at = part.findData(want_part)
        if at >= 0:
            part.setCurrentIndex(at)
    state.show_part(tick.isChecked())
    tick.toggled.connect(lambda on: _safe(state.show_part, on))
    form.addRow(host)
    dialog._pc_tick = state
    return state


def commit_plot_tick(dialog: Any) -> bool:
    """On Save of a plot event's box, after its id is set: marked,
    unmarked or placed as the tick and In which part say. True when
    anything was stored."""
    state = getattr(dialog, "_pc_tick", None)
    if state is None or state.tick is None:
        return False
    eid = getattr(getattr(dialog, "event", None), "id", "") or ""
    if not eid:
        return False
    pid = cp.plot_id(state.key, eid)
    now, part = state.tick.isChecked(), state.chosen_part()
    changed = False
    if now and not state.before:
        changed = cp.mark(state.project, pid, part=part)
    elif now and part != state.before_part:
        changed = cp.place_in_part(state.project, pid, part)
    elif not now and state.before:
        changed = cp.unmark(state.project, pid)
    if changed:
        state.before, state.before_part = now, part if now else state.before_part
        from src.ui import timeline_links_ui as tlu
        mw = tlu.host_of(dialog)
        if mw is not None:
            from src.ui.soon import soon
            soon(lambda: _safe(refresh_plot_marks, mw), mw)   # once the card is drawn
    return changed


# ── A plot event's card ────────────────────────────────────────────────

def _key_for(widget: Any) -> Tuple[Any, Optional[str]]:
    from src.ui import timeline_links_ui as tlu
    project = tlu.project_of(widget)
    if project is None:
        return None, None
    mw = tlu.host_of(widget)
    key = tlu.shown_key(mw, project) if mw is not None else _reading_key(
        project, getattr(project, "active_subproject_id", None))
    return project, key


def set_card_mark(card: Any, on: bool) -> None:
    """The chip on a card, put on or taken off."""
    mark = getattr(card, "_pc_mark", None)
    if on and not _alive(mark):
        from src.ui import ui_kit
        chip = ui_kit.status_chip(cw.MARK_CHIP, "info")
        chip.setObjectName(MARK_NAME)
        chip.setToolTip(cw.MARK_TIP)
        body = getattr(card, "body", None)
        if body is None:
            return
        body.insertWidget(min(1, body.count()), chip)
        card._pc_mark = chip
    elif not on and _alive(mark):
        mark.hide()
        mark.deleteLater()
        card._pc_mark = None


class Drawing:
    """What every card of one drawing of Plot ▸ Timeline needs (SP.19): the
    project, and the marked points with the plot's key, the changes file
    asked for once for the drawing, not once for each card. Made afresh for
    each drawing (``PlotTimelineWidget._render``), so a mark made
    between two drawings is drawn."""

    def __init__(self, timeline: Any):
        from src.ui import timeline_links_ui as tlu
        self.project = tlu.project_of(timeline)
        self.points: dict = {}
        self.key: Optional[str] = None
        if self.project is None:
            return
        data = change_store.read(self.project)
        if data.get(cp.POINTS):                  # no key worked out with no marks
            self.points = cp._book(data, cp.POINTS)  # noqa: SLF001
            self.key = _key_for(timeline)[1]


def decorate_card(timeline: Any, card: Any, drawing: Optional[Drawing] = None) -> None:
    """A card on Plot ▸ Timeline: its chip when marked, and its right-click
    (the call in ``PlotTimelineWidget._render_act_section``). ``drawing``:
    what the cards of this drawing share (SP.19); made here when not given."""
    if drawing is None:
        drawing = Drawing(timeline)
    project = drawing.project
    if project is None:
        return
    eid = getattr(card, "event_id", "") or ""
    if eid and drawing.key is not None:
        set_card_mark(card, cp.plot_id(drawing.key, eid) in drawing.points)
    if getattr(card, "_pc_menu", False):
        return
    from PyQt6.QtCore import Qt
    card._pc_menu = True
    card.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    card.customContextMenuRequested.connect(
        lambda pos, c=card: _safe(_card_menu_at, timeline, c, pos))


def card_menu(timeline: Any, card: Any) -> Any:
    """The card's right-click menu (built, not shown)."""
    from PyQt6.QtWidgets import QMenu
    project, key = _key_for(timeline)
    menu = QMenu(card)
    if project is None:
        return menu
    pid = cp.plot_id(key, card.event_id)
    act = menu.addAction(cw.POINT_OF_CHANGE)
    act.setCheckable(True)
    act.setChecked(cp.is_marked(project, pid))
    act.setToolTip(cw.POINT_TIP)
    act.setData("own words")
    menu.setToolTipsVisible(True)

    def toggled(on: bool) -> None:
        ok = cp.mark(project, pid) if on else cp.unmark(project, pid)
        if ok:
            set_card_mark(card, on)
    act.toggled.connect(lambda on: _safe(toggled, on))
    return menu


def _card_menu_at(timeline: Any, card: Any, pos: Any) -> None:
    menu = card_menu(timeline, card)
    menu.exec(card.mapToGlobal(pos))
    menu.deleteLater()


def refresh_plot_marks(mw: Any) -> None:
    """Every card on Plot ▸ Timeline, its chip as the marks are now."""
    pm = getattr(getattr(mw, "story_planning_widget", None), "plot_manager", None)
    timeline = getattr(pm, "event_timeline", None)
    if not _alive(timeline):
        return
    project, key = _key_for(timeline)
    if project is None:
        return
    from PyQt6.QtWidgets import QFrame
    from src.ui.kind_words import kids
    for card in kids(timeline, QFrame, "plotEventCard"):
        eid = getattr(card, "event_id", "") or ""
        if eid:
            set_card_mark(card, cp.is_marked(project, cp.plot_id(key, eid)))


# ── A world event's box and row ────────────────────────────────────────

def world_tick(dialog: Any, form: Any) -> Any:
    """The tick in a world event's box. None, and no row, with no project."""
    from src.ui import timeline_links_ui as tlu
    project = tlu.project_of(dialog)
    if project is None:
        return None
    from PyQt6.QtWidgets import QCheckBox
    event = getattr(dialog, "event", None)
    eid = event.id if event is not None else tlu.new_id(dialog)
    tick = QCheckBox(cw.POINT_OF_CHANGE)
    tick.setObjectName(TICK_NAME)
    tick.setToolTip(cw.POINT_TIP)
    before = cp.is_marked(project, cp.world_id(eid))
    tick.setChecked(before)
    form.addRow(tick)
    dialog._pc_world = (project, eid, before, tick)
    return tick


def commit_world_tick(dialog: Any) -> bool:
    """On Save of a world event's box: marked or unmarked as ticked."""
    held = getattr(dialog, "_pc_world", None)
    if held is None:
        return False
    project, eid, before, tick = held
    now = tick.isChecked()
    if now == before:
        return False
    ok = cp.mark(project, cp.world_id(eid)) if now else cp.unmark(project, cp.world_id(eid))
    if ok:
        dialog._pc_world = (project, eid, now, tick)
    return ok


def mark_world_list(builder: Any) -> None:
    """Each row of World ▸ History & Timeline: "◆ " and the tooltip when
    marked (the call in ``TimelineBuilderWidget._update_list``)."""
    from src.ui import timeline_links_ui as tlu
    project = tlu.project_of(builder)
    lst = getattr(builder, "event_list", None)
    if project is None or lst is None:
        return
    points = cp.marked(project)
    from PyQt6.QtCore import Qt
    for i in range(lst.count()):
        item = lst.item(i)
        eid = item.data(Qt.ItemDataRole.UserRole)
        text, tip = item.text(), item.toolTip() or ""
        on = cp.world_id(str(eid)) in points
        bare = text[len(WORLD_PREFIX):] if text.startswith(WORLD_PREFIX) else text
        item.setText(WORLD_PREFIX + bare if on else bare)
        lines = [t for t in tip.split("\n") if t and t != cw.MARK_TIP]
        item.setToolTip("\n".join(lines + ([cw.MARK_TIP] if on else [])))


def attach_world_list(builder: Any) -> None:
    """The right-click of World ▸ History & Timeline's rows. Made once."""
    lst = getattr(builder, "event_list", None)
    if lst is None or getattr(builder, "_pc_attached", False):
        return
    from PyQt6.QtCore import Qt
    builder._pc_attached = True
    lst.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    lst.customContextMenuRequested.connect(lambda pos: _safe(_world_menu_at, builder, pos))


def world_menu(builder: Any, item: Any) -> Any:
    """A row's right-click menu (built, not shown); None with no project."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QMenu
    from src.data import timeline_links as tl
    from src.ui import timeline_links_ui as tlu
    project = tlu.project_of(builder)
    if project is None or item is None:
        return None
    eid = str(item.data(Qt.ItemDataRole.UserRole) or "")
    if not eid:
        return None
    pid = cp.world_id(eid)
    menu = QMenu(builder.event_list)
    act = menu.addAction(cw.POINT_OF_CHANGE)
    act.setCheckable(True)
    act.setChecked(cp.is_marked(project, pid))
    act.setToolTip(cw.POINT_TIP)
    act.setData("own words")

    def toggled(on: bool) -> None:
        if cp.mark(project, pid) if on else cp.unmark(project, pid):
            mark_world_list(builder)
    act.toggled.connect(lambda on: _safe(toggled, on))
    if cp.is_marked(project, pid) and not tl.of_event(
            project, eid, tlu.live_extra(tlu.host_of(builder), project)):
        place = menu.addAction(cw.PLACE_IT)
        place.setToolTip(cw.PLACE_IT_TIP)
        place.setData("own words")

        def open_box() -> None:
            builder.event_list.setCurrentItem(item)
            builder._edit_event()
        place.triggered.connect(lambda _=False: _safe(open_box))
    menu.setToolTipsVisible(True)
    return menu


def _world_menu_at(builder: Any, pos: Any) -> None:
    lst = builder.event_list
    menu = world_menu(builder, lst.itemAt(pos))
    if menu is None:
        return
    menu.exec(lst.viewport().mapToGlobal(pos))
    menu.deleteLater()


# ── Mark a point of change here… (a part's right-click) ────────────────

def _plot_manager(mw: Any) -> Any:
    pm = getattr(getattr(mw, "story_planning_widget", None), "plot_manager", None)
    return pm if _alive(pm) else None


def act_for_part(project: Any, pm: Any, scope: Any, cid: str) -> int:
    """The act a part's chapters fall in: from the plot's matches to the
    part (the writer's corrections) and the points already placed in it,
    else the last act used; 1 with no events."""
    fp = getattr(pm, "freytag_pyramid", None)
    events = list(getattr(fp, "events", None) or [])
    acts = {e.id: e.act for e in events}
    seen: List[int] = []
    try:
        from src.data import plan_matches
        for ids in plan_matches.corrections(project, scope, cid).values():
            seen += [acts[i] for i in ids if i in acts]
    except Exception:
        pass
    for pid, entry in cp.marked(project).items():
        got = cp.parse(pid)
        if got and got[0] == cp.PLOT and entry.get("part") == cid and got[2] in acts:
            seen.append(acts[got[2]])
    if seen:
        act = max(set(seen), key=seen.count)
    else:
        act = events[-1].act if events else 1
    try:
        top = max(1, int(getattr(fp, "num_acts", 1) or 1))
    except (TypeError, ValueError):
        top = 1
    return max(1, min(int(act or 1), top))


def can_mark_here(mw: Any, project: Any, scope: Any) -> bool:
    """The Plot screen shows the plot the part's subproject reads."""
    from src.ui import timeline_links_ui as tlu
    if _plot_manager(mw) is None or project is None:
        return False
    return tlu.shown_key(mw, project) == _reading_key(project, scope)


def mark_here(mw: Any, scope: Any, cid: str) -> bool:
    """The plot's own event box, from the Plot screen's own Add, with the
    act and the part filled in and the tick on. True when the one event
    was added (and marked by the box's Save)."""
    project = getattr(mw, "current_project", None)
    pm = _plot_manager(mw)
    if project is None or pm is None or not can_mark_here(mw, project, scope):
        return False
    from src.ui import timeline_links_ui as tlu
    owner = tlu.shown_key(mw, project)
    shared = owner if owner != cp._key(scope) else None      # noqa: SLF001
    act = act_for_part(project, pm, scope, cid)
    before = len(pm.freytag_pyramid.events)
    pm._pc_pending = {"part": cid, "shared": shared}
    try:
        pm._add_event(preselected_act=act)                   # noqa: SLF001 — its own Add
    finally:
        pm._pc_pending = None
    return len(pm.freytag_pyramid.events) > before


def add_to_chapter_menu(tree: Any, menu: Any) -> Any:
    """A part's right-click ▸ Mark a point of change here… (the call in
    ``manuscript_tree.add_move_menu``, after Prose Profile of this part)."""
    try:
        project = tree._project()
        target = getattr(tree, "_menu_target", None)
        from src.ui import beside_window
        mw = beside_window._main_window_of(tree)             # noqa: SLF001
        if project is None or target is None or mw is None:
            return None
        scope, cid = target[0] or None, target[1]
        act = menu.addAction(cw.MARK_HERE)
        act.setData("own words")
        if can_mark_here(mw, project, scope):
            act.setToolTip(cw.MARK_HERE_TIP.format(word=_part_word(project, scope)))
            act.triggered.connect(lambda _=False, s=scope, c=cid: _safe(mark_here, mw, s, c))
        else:
            act.setEnabled(False)
            act.setToolTip(cw.MARK_HERE_OTHER)
        return act
    except Exception as e:                       # the menu still opens
        print(f"[change points] no Mark a point of change here…: {e}")
        return None


# ── The chooser of points ──────────────────────────────────────────────

HEAD, POINT = "head", "point"


def _act_names(project: Any, key: str) -> List[str]:
    from src.models import plot_reading
    try:
        fp = plot_reading.plot_for(project, cp._scope(key)).freytag_pyramid   # noqa: SLF001
        return list(fp.act_names or [])
    except Exception:
        return []


def point_text(p: cp.Point) -> str:
    if p.kind == cp.START:
        return cw.START
    title = p.title or "(untitled)"
    return f"{title} · {p.date}" if p.kind == cp.WORLD and p.date else title


def entries(project: Any) -> List[Tuple[str, str, str]]:
    """What the chooser lists, in order: ``(HEAD, text, "")`` for a heading
    and ``(POINT, text, point id)`` for a point. The start first; then each
    subproject (named when the project has more than one), its acts, Not
    placed in the story yet and In an act you have taken out."""
    out: List[Tuple[str, str, str]] = [(POINT, cw.START, cp.START)]
    if project is None:
        return out
    state = change_store.state(project)
    if state == change_store.UNREADABLE:
        out.append((HEAD, cw.POINTS_UNREAD, ""))
    elif state == change_store.NEWER:
        out.append((HEAD, cw.POINTS_NEWER, ""))
    groups = cp.all_in_order(project)
    named = bool(getattr(project, "subprojects", None))
    from src.ui import timeline_links_ui as tlu
    for key, points in groups:
        if key == cp.LOOSE:
            out.append((HEAD, cw.NOT_IN_A_SUB if named else cw.NOT_PLACED, ""))
            out += [(POINT, point_text(p), p.id) for p in points]
            continue
        if named:
            out.append((HEAD, tlu.name_of(project, cp._scope(key)), ""))   # noqa: SLF001
        names = _act_names(project, key)
        last = None
        for p in points:
            if p.group == cp.G_ACT:
                head = names[p.act - 1] if 0 < p.act <= len(names) else f"Act {p.act}"
            elif p.group == cp.G_TAKEN_OUT:
                head = cw.TAKEN_OUT
            else:
                head = cw.NOT_PLACED
            if head != last:
                out.append((HEAD, head, ""))
                last = head
            out.append((POINT, point_text(p), p.id))
    if not groups and state not in (change_store.UNREADABLE, change_store.NEWER):
        out.append((HEAD, cw.NONE_YET, ""))
    return out


def fill_menu(menu: Any, project: Any, pick: Callable[[str], Any],
              chosen: Optional[str] = None) -> int:
    """The chooser as a menu: headings as sections, each point an entry
    (the chosen one ticked). ``pick(point id)`` on a choice. Returns how
    many points (The start not counted)."""
    menu.clear()
    n = 0
    for kind, text, pid in entries(project):
        if kind == HEAD:
            act = menu.addAction(text)
            act.setEnabled(False)
            act.setData("own words")
            continue
        act = menu.addAction(text)
        act.setCheckable(True)
        act.setChecked(pid == (chosen or cp.START))
        act.setData(pid)
        if pid == cp.START:
            act.setToolTip(cw.START_TIP)
        else:
            n += 1
        act.triggered.connect(lambda _=False, i=pid: _safe(pick, i))
    menu.setToolTipsVisible(True)
    return n


def _chooser_class():
    from PyQt6.QtCore import pyqtSignal
    from PyQt6.QtWidgets import QComboBox

    class Chooser(QComboBox):
        """The chooser as a drop-down list: The start, then the points with
        their headings (not choosable). ``picked(point id)``."""

        picked = pyqtSignal(str)

        def __init__(self, project: Any, parent: Any = None):
            super().__init__(parent)
            self.setObjectName("pointOfChangeChooser")
            self.setMinimumContentsLength(14)
            self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            self.fill(project)
            self.activated.connect(lambda _i: _safe(self._send))

        def fill(self, project: Any) -> None:
            keep = self.point()
            self.blockSignals(True)
            self.clear()
            model = self.model()
            for kind, text, pid in entries(project):
                if kind == HEAD:
                    self.addItem(text, "")
                    item = model.item(self.count() - 1)
                    if item is not None:
                        item.setEnabled(False)
                else:
                    self.addItem(("    " + text) if pid != cp.START else text, pid)
                    self.setItemData(self.count() - 1, text, 3)   # Qt.ToolTipRole
            self.set_point(keep or cp.START)
            self.blockSignals(False)

        def point(self) -> str:
            return self.currentData() or "" if self.count() else ""

        def set_point(self, point: str) -> bool:
            at = self.findData(point) if point else -1
            if at < 0:
                at = self.findData(cp.START)
            if at >= 0:
                self.setCurrentIndex(at)
            return at >= 0 and self.currentData() == point

        def points(self) -> List[str]:
            return [self.itemData(i) for i in range(self.count()) if self.itemData(i)]

        def _send(self) -> None:
            if self.point():
                self.picked.emit(self.point())

    return Chooser


_CHOOSER = None


def Chooser(project: Any, parent: Any = None) -> Any:   # noqa: N802 — a widget's name
    """A new chooser widget (the class made once, with Qt loaded)."""
    global _CHOOSER
    if _CHOOSER is None:
        _CHOOSER = _chooser_class()
    return _CHOOSER(project, parent)
