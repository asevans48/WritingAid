"""As of ▾ on a world element's detail (piece PC.9; points_of_change.md,
*(C) The world at each point*).

On the World screen's detail for an element (``world_page.ElementDetail``),
**As of ▾** at its head: The start, then each point of change. It is drawn
only for an element with a change recorded; The start is chosen each time
an element is shown. At a point the detail shows the element as it is
there (``world_changes.state_as_of``, worked out on a copy): its facts, or
"Not yet" / "Gone"; under the facts a line for each change up to that
point, newest last ("Changed at The fire: Status, ruined"), each a link to
its point on World ▸ Changes.

Editing while As of is on a point still edits the element as the World
screen holds it (the start): the edit box opens as ever, with one line at
its top saying so. Nothing is stored here; nothing here writes the world.
Words: ``change_words``.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QWidget

from src.data import change_points as cp
from src.data import world_changes as wc
from src.ui import change_words as cw

#: The card sections' builders (``world_page.SPECS``) → their list in the world.
SECTION_OF: Dict[str, str] = {
    "FactionBuilderWidget": "factions", "PlaceBuilderWidget": "places",
    "MythologyBuilderWidget": "myths", "TechnologyBuilderWidget": "technologies",
    "FloraBuilderWidget": "flora", "FaunaBuilderWidget": "fauna",
    "MagicSystemBuilderWidget": "magic_systems", "ClimatePresetBuilderWidget": "climate_presets",
    "MilitaryBuilderWidget": "armies", "EconomyBuilderWidget": "economies",
}
NOTE_NAME = "asOfEditNote"


def _safe(fn, *args):
    try:
        return fn(*args)
    except Exception as e:                       # never escape a slot (rule 7)
        print(f"[as of] {getattr(fn, '__name__', 'slot')}: {e}")
        return None


def _value(v: Any) -> str:
    if hasattr(v, "value"):
        v = v.value
    if isinstance(v, bool):
        return cw.BOX_YES if v else cw.BOX_NO
    return cw.EMPTY_VALUE if v is None or v == "" else str(v)


def change_line(point_name: str, entry: Dict[str, Any]) -> str:
    """"Changed at The fire: Status, ruined; Appears here"."""
    parts = [f"{cw.field_words(k)}, {_value(v)}"
             for k, v in (entry.get("fields") or {}).items()]
    if entry.get("appears"):
        parts.append(cw.APPEARS_HERE)
    if entry.get("gone"):
        parts.append(cw.GONE_FROM_HERE)
    if not parts and (entry.get("note") or "").strip():
        note = " ".join(str(entry["note"]).split())
        parts.append(note if len(note) <= 60 else note[:59] + "…")
    return cw.CHANGED_AT.format(point=point_name, what="; ".join(parts))


class _EditNote(QObject):
    """Watches the builder for its edit box while As of is on a point, and
    puts the one line at the box's top when it is shown."""

    def __init__(self, asof: "AsOf"):
        super().__init__(asof.detail)
        self.asof = asof

    def eventFilter(self, obj, event):          # noqa: N802 (Qt)
        try:
            t = event.type()
            if t == QEvent.Type.ChildAdded and self.asof.on_point():
                child = event.child()            # half made: what it is shows when it is shown
                if child is not None:
                    child.installEventFilter(self)
            elif t == QEvent.Type.Show and obj.inherits("QDialog") \
                    and not obj.property("pcAsOfNoted") and self.asof.on_point():
                obj.setProperty("pcAsOfNoted", True)
                add_edit_note(obj)
        except Exception as e:                   # the box opens as ever
            print(f"[as of] edit note: {e}")
        return False


def add_edit_note(dialog: Any) -> Optional[QLabel]:
    """The one line at the top of an element's edit box."""
    lay = dialog.layout() if hasattr(dialog, "layout") else None
    if lay is None:
        return None
    note = QLabel(cw.EDIT_AT_START)
    note.setObjectName(NOTE_NAME)
    note.setWordWrap(True)
    if lay.inherits("QBoxLayout"):
        lay.insertWidget(0, note)
    elif lay.inherits("QFormLayout"):
        lay.insertRow(0, note)
    elif lay.inherits("QGridLayout"):
        return None                              # no top row to give it without moving the box's own
    return note


class AsOf:
    """As of ▾ on one ``ElementDetail``."""

    def __init__(self, detail: Any):
        self.detail = detail
        self.section = SECTION_OF.get(type(detail.builder).__name__, "")
        self.base: Any = None
        self.point = cp.START
        self._show = detail.show_element         # the detail's own drawing
        from src.ui import change_points_ui as cpu
        self.row = QWidget()
        self.row.setObjectName("asOfRow")
        rl = QHBoxLayout(self.row)
        rl.setContentsMargins(0, 0, 0, 0)
        label = QLabel(cw.AS_OF)
        label.setToolTip(cw.AS_OF_TIP)
        rl.addWidget(label)
        self.chooser = cpu.Chooser(None, self.row)
        self.chooser.setToolTip(cw.AS_OF_TIP)
        self.chooser.currentIndexChanged.connect(lambda _i: _safe(self.chosen))
        rl.addWidget(self.chooser)
        rl.addStretch(1)
        self.row.setVisible(False)
        hl = detail.head.layout()
        hl.insertWidget(0, self.row)
        self.status = QLabel("")
        self.status.setObjectName("asOfStatus")
        self.status.setVisible(False)
        hl.addWidget(self.status)
        self.lines = QLabel("")
        self.lines.setObjectName("asOfChanges")
        self.lines.setTextFormat(Qt.TextFormat.RichText)
        self.lines.setWordWrap(True)
        self.lines.setVisible(False)
        self.lines.linkActivated.connect(lambda href: _safe(self.go, href))
        hl.addWidget(self.lines)
        self.watch = _EditNote(self)
        detail.builder.installEventFilter(self.watch)
        # A method, never a lambda (round 299): a lambda here could be emptied
        # when Python collected the detail in a ring, while Qt still called it.
        detail.destroyed.connect(self._gone)
        detail.show_element = self.show_element

    def _gone(self, *_a) -> None:
        _safe(self._release)

    def _release(self) -> None:
        from PyQt6 import sip
        b = getattr(self.detail, "builder", None)
        if b is not None and not sip.isdeleted(b) and not sip.isdeleted(self.watch):
            b.removeEventFilter(self.watch)

    def project(self) -> Any:
        from src.ui import timeline_links_ui as tlu
        return tlu.project_of(self.detail.builder)

    def on_point(self) -> bool:
        return self.row.isVisibleTo(self.detail) and self.point not in ("", cp.START)

    def show_element(self, e: Any) -> None:
        """The element as the World screen holds it, The start chosen; As of ▾
        only when it has a change."""
        self.base, self.point = e, cp.START
        self._show(e)
        self._lines_off()
        project = self.project()
        has = bool(e is not None and project is not None and self.section
                   and wc.changes_of(project, self.section, str(e.id)))
        if has:
            self.chooser.blockSignals(True)
            self.chooser.fill(project)
            self.chooser.set_point(cp.START)
            self.chooser.blockSignals(False)
        self.row.setVisible(has)

    def _lines_off(self) -> None:
        self.status.setVisible(False)
        self.lines.setVisible(False)

    def chosen(self) -> None:
        self.show_at(self.chooser.point() or cp.START)

    def show_at(self, point: str) -> None:
        """The detail as of ``point``."""
        self.point = point or cp.START
        e, project = self.base, self.project()
        if e is None or project is None:
            return
        state = wc.state_as_of(project, self.section, str(e.id), self.point)
        self._show(state.element if state.element is not None and self.point != cp.START else e)
        if self.point == cp.START and state.status == wc.HERE:
            self._lines_off()
            return
        if state.status != wc.HERE:
            self.detail.facts.setText("")
            self.status.setText(cw.NOT_YET if state.status == wc.NOT_YET else cw.GONE)
            self.status.setVisible(True)
        else:
            self.status.setVisible(False)
        rows = [f"<a href='{html.escape(p.id, quote=True)}'>"
                f"{html.escape(change_line(_name(p), entry))}</a>"
                for p, entry in state.changes]
        self.lines.setText("<br>".join(rows))
        self.lines.setVisible(bool(rows))

    def go(self, point: str) -> bool:
        """World ▸ Changes at that point."""
        w = self.detail.parentWidget()
        while w is not None and not (hasattr(w, "section_combo") and hasattr(w, "changes_widget")):
            w = w.parentWidget()
        if w is None:
            return False
        from src.ui import project_title
        project_title._section(w, "changes_widget")         # noqa: SLF001
        page = w.changes_widget
        page.fill()
        page.choose(point)
        page.draw_cards()
        return True


def _name(p: cp.Point) -> str:
    from src.ui import change_points_ui as cpu
    return cpu.point_text(p)


def install(detail: Any) -> Optional[AsOf]:
    """As of ▾ on ``detail`` (a call line in ``world_page.dress_builder``)."""
    if detail is None or not SECTION_OF.get(type(detail.builder).__name__):
        return None
    try:
        detail.as_of = AsOf(detail)
        return detail.as_of
    except Exception as e:                       # the detail stays as it was
        print(f"[as of] {e}")
        return None
