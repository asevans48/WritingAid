"""World ▸ Changes: the world at each point of change (piece PC.8;
points_of_change.md, *(C) The world at each point*, *What the writer sees*).

One page, reached two ways: the row **Changes** under World in the list
(``screen_rows.UNDER_WORLD``, as Timeline and Encyclopedia are) and the
section **Over the story** in World's section list
(``ComprehensiveWorldBuildingWidget``). At the left the points of change
in story order (``change_points_ui.entries``: The start, each subproject,
its acts); at the right the changes recorded at the chosen point as cards:
the element and its section, its note, each changed field as "Status:
ruined (was: standing)", "Appears here", "Gone from here". A card's
right-click: Change…, Remove… (asks first), Show the element. The page's
one coloured button, **Record a change…**, opens a box no taller than the
screen. With no point marked, one sentence and two links: Go to the plot's
Timeline · Go to the world's timeline.

The data is ``world_changes`` (PC.7); nothing here writes into the world.
Words: ``change_words``. Every slot catches its own errors (rule 7).
"""

from __future__ import annotations

import html
from typing import Any, Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QBoxLayout, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                             QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                             QListWidgetItem, QMenu, QPlainTextEdit, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from src.data import change_points as cp
from src.data import world_changes as wc
from src.ui import change_words as cw

ROLE = Qt.ItemDataRole.UserRole
FOLD_AT = 720                       # px: narrower than this, the points go above the cards

#: Which of World's sections shows an element of each list.
SECTION_WIDGETS: Dict[str, str] = {
    "factions": "factions_widget", "star_systems": "star_systems_widget",
    "stars": "star_systems_widget", "historical_events": "history_widget",
    "armies": "military_widget", "economies": "economy_widget",
    "hierarchies": "hierarchy_widget", "political_systems": "politics_widget",
    "government_systems": "government_widget", "justice_systems": "justice_widget",
    "service_systems": "services_widget", "myths": "mythology_widget",
    "technologies": "technology_widget", "magic_systems": "magic_system_widget",
    "climate_presets": "climate_preset_widget", "flora": "flora_widget",
    "fauna": "fauna_widget", "cultures": "culture_widget", "places": "places_widget",
    "maps": "maps_widget",
}


def _safe(fn: Callable, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot
        print(f"[world changes] {getattr(fn, '__name__', 'slot')}: {e}")
        return None


def _value_text(v: Any) -> str:
    if v is None or v == "":
        return cw.EMPTY_VALUE
    if hasattr(v, "value"):
        v = v.value
    if isinstance(v, bool):
        return cw.BOX_YES if v else cw.BOX_NO
    return str(v)


def _word(section: str) -> str:
    return cw.SECTION_WORDS.get(section, section.replace("_", " ").capitalize())


def before_point(project: Any, point: str) -> str:
    """The point just before ``point`` in its subproject's order (The start
    for the first)."""
    pts = cp.up_to(project, point)
    return pts[-2].id if len(pts) >= 2 and pts[-1].id == point else cp.START


def field_lines(project: Any, point: str, entry: Dict[str, Any]) -> List[str]:
    """Each changed field as "Status: ruined (was: standing)", then Appears
    here / Gone from here."""
    section, eid = str(entry.get("section", "")), str(entry.get("id", ""))
    before = wc.state_as_of(project, section, eid, before_point(project, point))
    known = {f.name for f in wc.fields_of(section)}
    out = []
    for name, value in (entry.get("fields") or {}).items():
        if name not in known:
            continue
        if before.element is not None:
            was = _value_text(getattr(before.element, name, None))
        else:
            was = cw.NOT_YET if before.status == wc.NOT_YET else cw.GONE
        out.append(f"{cw.field_words(name)}: " + cw.WAS.format(value=_value_text(value),
                                                               before=was))
    if entry.get("appears"):
        out.append(cw.APPEARS_HERE)
    if entry.get("gone"):
        out.append(cw.GONE_FROM_HERE)
    return out


# ── The page ───────────────────────────────────────────────────────────

class WorldChangesPage(QWidget):
    """World ▸ Changes. Finds the open project through the window above it
    (or ``set_project``) and fills itself each time it is shown."""

    content_changed = pyqtSignal()               # World connects it; nothing here changes the project

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("worldChangesPage")
        self._project: Any = None
        self.chosen: str = cp.START
        self.cards: List[QWidget] = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        head = QHBoxLayout()
        title = QLabel(cw.OVER_THE_STORY)
        title.setProperty("heading", True)
        title.setToolTip(cw.CHANGES_TIP)
        head.addWidget(title, 1)
        from src.ui import ui_kit
        self.record_btn = ui_kit.primary_button(cw.RECORD)
        self.record_btn.setObjectName("worldChangesRecord")
        self.record_btn.setToolTip(cw.RECORD_TIP)
        self.record_btn.clicked.connect(lambda: _safe(self.record))
        head.addWidget(self.record_btn)
        lay.addLayout(head)
        self.empty = QWidget()
        el = QVBoxLayout(self.empty)
        el.setContentsMargins(0, 8, 0, 8)
        self.empty_text = ui_kit.empty_state(cw.EMPTY)
        el.addWidget(self.empty_text)
        self.links = QLabel(f"<a href='plot'>{html.escape(cw.GO_PLOT)}</a> · "
                            f"<a href='world'>{html.escape(cw.GO_WORLD)}</a>")
        self.links.setTextFormat(Qt.TextFormat.RichText)
        self.links.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.links.linkActivated.connect(lambda href: _safe(self.go, href))
        el.addWidget(self.links)
        lay.addWidget(self.empty)
        self.body = QWidget()
        self.row = QBoxLayout(QBoxLayout.Direction.LeftToRight, self.body)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.points = QListWidget()
        self.points.setObjectName("worldChangesPoints")
        self.points.setMinimumWidth(180)
        self.points.currentItemChanged.connect(lambda cur, _p: _safe(self._picked, cur))
        self.row.addWidget(self.points, 2)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.holder = QWidget()
        self.card_col = QVBoxLayout(self.holder)
        self.card_col.setContentsMargins(0, 0, 0, 0)
        self.card_col.addStretch(1)
        self.scroll.setWidget(self.holder)
        self.row.addWidget(self.scroll, 3)
        lay.addWidget(self.body, 1)

    # ── The project ────────────────────────────────────────────────────

    def set_project(self, project: Any) -> None:
        self._project = project
        self.fill()

    def project(self) -> Any:
        from src.ui import timeline_links_ui as tlu
        p = tlu.project_of(self)
        return p if p is not None else self._project

    def showEvent(self, event) -> None:          # noqa: N802 (Qt)
        super().showEvent(event)
        _safe(self.fill)

    def resizeEvent(self, event) -> None:        # noqa: N802 (Qt)
        super().resizeEvent(event)
        want = (QBoxLayout.Direction.TopToBottom if self.width() < FOLD_AT
                else QBoxLayout.Direction.LeftToRight)
        if self.row.direction() != want:
            self.row.setDirection(want)

    # ── Drawing ────────────────────────────────────────────────────────

    def fill(self) -> None:
        """The points again, the chosen one kept when it is still there."""
        project = self.project()
        from src.ui import change_points_ui as cpu
        rows = cpu.entries(project)
        has_points = any(kind == cpu.POINT and pid != cp.START for kind, _t, pid in rows)
        self.empty.setVisible(not has_points)
        self.body.setVisible(has_points or any(kind == cpu.HEAD and t in (
            cw.POINTS_UNREAD, cw.POINTS_NEWER) for kind, t, _p in rows))
        self.record_btn.setEnabled(project is not None and has_points)
        self.points.blockSignals(True)
        self.points.clear()
        for kind, text, pid in rows:
            item = QListWidgetItem(text if kind == cpu.HEAD or pid == cp.START else "  " + text)
            item.setToolTip(text)
            if kind == cpu.HEAD:
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                f = item.font()
                f.setBold(True)
                item.setFont(f)
            else:
                item.setData(ROLE, pid)
            self.points.addItem(item)
        self.points.blockSignals(False)
        if not self.choose(self.chosen):
            self.choose(cp.START)
        self.draw_cards()

    def choose(self, point: str) -> bool:
        for i in range(self.points.count()):
            if self.points.item(i).data(ROLE) == point:
                self.points.blockSignals(True)
                self.points.setCurrentRow(i)
                self.points.blockSignals(False)
                self.chosen = point
                return True
        return False

    def _picked(self, item: Any) -> None:
        if item is None or not item.data(ROLE):
            return
        self.chosen = item.data(ROLE)
        self.draw_cards()

    def _clear_cards(self) -> None:
        for w in self.cards:
            w.hide()
            w.deleteLater()
        self.cards = []

    def draw_cards(self) -> None:
        self._clear_cards()
        project = self.project()
        if project is None:
            return
        if self.chosen == cp.START:
            self._add_line(cw.AT_START)
            return
        entries = wc.at(project, self.chosen)
        if not entries:
            self._add_line(cw.NOTHING_HERE)
            return
        for entry in entries:
            self._add_card(project, entry)

    def _add_line(self, text: str) -> None:
        from src.ui import ui_kit
        label = ui_kit.empty_state(text)
        self.card_col.insertWidget(self.card_col.count() - 1, label)
        self.cards.append(label)

    def _add_card(self, project: Any, entry: Dict[str, Any]) -> None:
        from src.ui import ui_kit
        section, eid = str(entry.get("section", "")), str(entry.get("id", ""))
        el = wc.element(project, section, eid)
        box = ui_kit.card()
        box.setObjectName("worldChangeCard")
        box._pc_entry = (section, eid)
        lay = box.layout()
        name = QLabel(f"<b>{html.escape(getattr(el, 'name', '') or eid)}</b> · "
                      f"{html.escape(_word(section))}")
        name.setTextFormat(Qt.TextFormat.RichText)
        name.setWordWrap(True)
        lay.addWidget(name)
        note = (entry.get("note") or "").strip()
        if note:
            n = QLabel(note)
            n.setTextFormat(Qt.TextFormat.PlainText)
            n.setWordWrap(True)
            lay.addWidget(n)
        for line in field_lines(project, self.chosen, entry):
            f = QLabel(line)
            f.setTextFormat(Qt.TextFormat.PlainText)
            f.setWordWrap(True)
            lay.addWidget(f)
        box.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        box.customContextMenuRequested.connect(
            lambda pos, b=box: _safe(self._menu_at, b, pos))
        self.card_col.insertWidget(self.card_col.count() - 1, box)
        self.cards.append(box)

    # ── A card's right-click ───────────────────────────────────────────

    def card_menu(self, box: Any) -> QMenu:
        section, eid = box._pc_entry
        menu = QMenu(box)
        for text, fn in ((cw.CHANGE, lambda: self.record(section, eid)),
                         (cw.REMOVE, lambda: self.remove(section, eid)),
                         (cw.SHOW_ELEMENT, lambda: self.show_element(section, eid))):
            act = menu.addAction(text)
            act.setData("own words")
            act.triggered.connect(lambda _=False, f=fn: _safe(f))
        return menu

    def _menu_at(self, box: Any, pos: Any) -> None:
        menu = self.card_menu(box)
        menu.exec(box.mapToGlobal(pos))
        menu.deleteLater()

    def remove(self, section: str, eid: str) -> bool:
        """Remove… asks first; then only that change goes."""
        project = self.project()
        el = wc.element(project, section, eid)
        from src.ui.ui_kit import confirm_delete
        if not confirm_delete(self, cw.CHANGE_KIND, getattr(el, "name", "") or "", verb="Remove"):
            return False
        ok = wc.remove(project, self.chosen, section, eid)
        self.draw_cards()
        return ok

    def show_element(self, section: str, eid: str) -> bool:
        """World's detail for the element: its section, its row chosen."""
        world = self._world()
        attr = SECTION_WIDGETS.get(section)
        builder = getattr(world, attr, None) if world is not None and attr else None
        if builder is None:
            return False
        from src.ui import project_title
        project_title._section(world, attr)                 # noqa: SLF001
        from src.ui import world_page
        spec = world_page.SPECS.get(type(builder).__name__)
        lst = getattr(builder, spec[0], None) if spec else None
        if lst is not None:
            for i in range(lst.count()):
                if lst.item(i).data(ROLE) == eid:
                    lst.setCurrentRow(i)
                    break
        return True

    def _world(self) -> Any:
        w = self.parentWidget()
        while w is not None:
            if hasattr(w, "section_combo") and hasattr(w, "stack"):
                return w
            w = w.parentWidget()
        from src.ui import timeline_links_ui as tlu
        return getattr(tlu.host_of(self), "worldbuilding_widget", None)

    # ── The empty page's links ─────────────────────────────────────────

    def go(self, href: str) -> bool:
        from src.ui import timeline_links_ui as tlu
        mw = tlu.host_of(self)
        if mw is None:
            return False
        if href == "world":
            from src.ui import project_title
            return project_title.go(mw, "timeline")
        return go_plot_timeline(mw)

    # ── Record a change… ───────────────────────────────────────────────

    def record(self, section: str = "", eid: str = "") -> bool:
        project = self.project()
        if project is None:
            return False
        box = RecordBox(project, self.chosen if self.chosen != cp.START else "", section, eid,
                        parent=self)
        ok = box.exec() == QDialog.DialogCode.Accepted and box.saved
        if ok:
            self.chosen = box.point() or self.chosen
            self.fill()
        return ok


#: World's section list's line for this page: the section "Over the story".
SECTION = (cw.OVER_THE_STORY, "changes_widget", WorldChangesPage)


def go_plot_timeline(mw: Any) -> bool:
    """Plot ▸ Timeline: the Plot screen, its Timeline in front."""
    sp = getattr(mw, "story_planning_widget", None)
    if sp is None:
        return False
    from src.ui import screen_groups
    screen_groups.show(mw, sp)
    timeline = getattr(getattr(sp, "plot_manager", None), "event_timeline", None)
    w = timeline
    while w is not None and w is not sp:
        parent = w.parentWidget()
        if parent is not None and parent.inherits("QStackedWidget"):
            tabs = parent.parentWidget()
            if tabs is not None and tabs.inherits("QTabWidget"):
                tabs.setCurrentWidget(w)
        w = parent
    return True


# ── The box ────────────────────────────────────────────────────────────

class RecordBox(QDialog):
    """Record a change…: the point, the element (by section, with a filter),
    the note, the element's fields (each with its value as of that point
    shown), Appears here / Gone from here. OK records; Cancel writes
    nothing."""

    def __init__(self, project: Any, point: str = "", section: str = "", eid: str = "",
                 parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.project, self.saved = project, False
        self.editors: Dict[str, Tuple[str, QWidget]] = {}
        self.setWindowTitle(cw.BOX_TITLE)
        from src.ui.ui_kit import fit_to_screen
        fit_to_screen(self, 560, 620)
        outer = QVBoxLayout(self)
        form = QFormLayout()
        from src.ui import change_points_ui as cpu
        self.chooser = cpu.Chooser(project, self)
        if point:
            self.chooser.set_point(point)
        self.chooser.currentIndexChanged.connect(lambda _i: _safe(self.draw_fields))
        form.addRow(cw.BOX_POINT, self.chooser)
        el_col = QVBoxLayout()
        self.filter = QLineEdit()
        self.filter.setPlaceholderText(cw.BOX_FILTER)
        self.filter.textChanged.connect(lambda t: _safe(self.filter_elements, t))
        el_col.addWidget(self.filter)
        self.elements = QListWidget()
        self.elements.setMaximumHeight(130)
        for sec, word in wc.sections():
            for e in getattr(project.worldbuilding, sec, None) or []:
                it = QListWidgetItem(f"{word} · {getattr(e, 'name', '') or e.id}")
                it.setData(ROLE, (sec, str(e.id)))
                self.elements.addItem(it)
        self.elements.currentItemChanged.connect(lambda *_: _safe(self.draw_fields))
        el_col.addWidget(self.elements)
        form.addRow(cw.BOX_ELEMENT, el_col)
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText(cw.BOX_NOTE_HINT)
        self.note.setMaximumHeight(80)
        form.addRow(cw.BOX_NOTE, self.note)
        flags = QHBoxLayout()
        self.appears = QCheckBox(cw.APPEARS_HERE)
        self.gone = QCheckBox(cw.GONE_FROM_HERE)
        flags.addWidget(self.appears)
        flags.addWidget(self.gone)
        flags.addStretch(1)
        form.addRow("", flags)
        outer.addLayout(form)
        head = QLabel(cw.BOX_FIELDS)
        head.setProperty("heading", True)
        outer.addWidget(head)
        self.fields_scroll = QScrollArea()
        self.fields_scroll.setWidgetResizable(True)
        self.fields_host = QWidget()
        self.fields_form = QFormLayout(self.fields_host)
        self.fields_scroll.setWidget(self.fields_host)
        outer.addWidget(self.fields_scroll, 1)
        self.hint = QLabel("")
        self.hint.setWordWrap(True)
        outer.addWidget(self.hint)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(lambda: _safe(self.accept_it))
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)
        self.ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        if section and eid:
            self.pick(section, eid)
        self.draw_fields()

    def point(self) -> str:
        p = self.chooser.point()
        return "" if p in ("", cp.START) else p

    def pick(self, section: str, eid: str) -> bool:
        for i in range(self.elements.count()):
            if tuple(self.elements.item(i).data(ROLE)) == (section, str(eid)):
                self.elements.setCurrentRow(i)
                return True
        return False

    def chosen(self) -> Optional[Tuple[str, str]]:
        it = self.elements.currentItem()
        return tuple(it.data(ROLE)) if it is not None else None

    def filter_elements(self, text: str) -> None:
        t = (text or "").strip().lower()
        for i in range(self.elements.count()):
            it = self.elements.item(i)
            it.setHidden(bool(t) and t not in it.text().lower())

    def draw_fields(self) -> None:
        while self.fields_form.rowCount():
            self.fields_form.removeRow(0)
        self.editors = {}
        el, point = self.chosen(), self.point()
        self.ok_button.setEnabled(bool(el and point))
        if not point:
            self.hint.setText(cw.BOX_PICK_POINT)
            return
        if el is None:
            self.hint.setText(cw.BOX_PICK_ELEMENT)
            return
        self.hint.setText("")
        section, eid = el
        now = wc.state_as_of(self.project, section, eid, before_point(self.project, point))
        had = wc.change_of(self.project, point, section, eid) or {}
        given = had.get("fields") if isinstance(had.get("fields"), dict) else {}
        self.note.setPlainText(had.get("note", "") or "" if had else self.note.toPlainText())
        if had:
            self.appears.setChecked(bool(had.get("appears")))
            self.gone.setChecked(bool(had.get("gone")))
        for f in wc.fields_of(section):
            was = _value_text(getattr(now.element, f.name, None)) if now.element is not None \
                else (cw.NOT_YET if now.status == wc.NOT_YET else cw.GONE)
            if f.kind in (wc.CHOICE, wc.FLAG):
                ed = QComboBox()
                ed.addItem(cw.BOX_UNCHANGED, None)
                opts = [(c, c) for c in f.choices] if f.kind == wc.CHOICE else \
                    [(cw.BOX_YES, True), (cw.BOX_NO, False)]
                for text, value in opts:
                    ed.addItem(text, value)
                if f.name in given:
                    at = ed.findData(given[f.name])
                    ed.setCurrentIndex(max(0, at))
            else:
                ed = QLineEdit()
                if f.name in given and given[f.name] is not None:
                    ed.setText(str(given[f.name]))
            ed.setToolTip(cw.BOX_NOW.format(value=was))
            if isinstance(ed, QLineEdit):
                ed.setPlaceholderText(cw.BOX_NOW.format(value=was))
            self.editors[f.name] = (f.kind, ed)
            self.fields_form.addRow(cw.field_words(f.name), ed)

    def values(self) -> Dict[str, Any]:
        """The fields the writer set (an empty box, or "(unchanged)", is no
        change). Numbers are read as numbers; anything else typed is kept as
        typed."""
        out: Dict[str, Any] = {}
        for name, (kind, ed) in self.editors.items():
            if isinstance(ed, QComboBox):
                if ed.currentIndex() > 0:
                    out[name] = ed.currentData()
                continue
            text = ed.text().strip()
            if not text:
                continue
            if kind == wc.NUMBER:
                try:
                    out[name] = int(text)
                except ValueError:
                    try:
                        out[name] = float(text)
                    except ValueError:
                        out[name] = text
            else:
                out[name] = text
        return out

    def accept_it(self) -> None:
        el, point = self.chosen(), self.point()
        if not el or not point:
            return
        self.saved = wc.record(self.project, point, el[0], el[1],
                               note=self.note.toPlainText(), fields=self.values(),
                               appears=self.appears.isChecked(), gone=self.gone.isChecked())
        if self.saved:
            self.accept()
