"""A timeline event's date, chapters and sources, in the event editor (F.9).

For a true story the plot's events are the Timeline: what happened. The
event editor (Story ▸ Plot ▸ Timeline ▸ Edit, or ➕ Add Event) gains one
group under Event Details:

* **Date** — as the writer types it ("1962-03-04", "March 1962", "1962",
  "4 March 1962", "the 1960s"), with a line saying how it was read ("Read
  as 4 March 1962") or that it was not ("Not read as a date yet: try
  1962-03-04. The event stays under No date yet.");
* **Told in** — a tick per chapter (every manuscript), the chapters that
  tell this event;
* **Sources** — a tick per source in the sources list (F.7); a deleted
  one shows as "(source deleted)" until unticked.

The stage, act, order and intensity stay: they are how the story is told
(its shape), the date is when it happened. Stored by event id in
``<project>.kind.json`` (``people_timeline``), never on ``PlotEvent``.

**A project that is not a true story gets none of this** (``build``
returns None before making anything).
"""

from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFormLayout, QGroupBox, QLabel, QLineEdit, QListWidget, QListWidgetItem,
)

from src.data import people_timeline as pt
from src.models import project_kind as pk
from src.ui.ui_kit import PALETTE
from src.utils import timeline_checks as tc

TITLE = "When it happened"
EDITOR_TITLE = "Timeline Event"


def _ticks(rows, chosen) -> QListWidget:
    lst = QListWidget()
    for value, label in rows:
        item = QListWidgetItem(label)
        item.setData(Qt.ItemDataRole.UserRole, value)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Checked if value in chosen else Qt.CheckState.Unchecked)
        item.setToolTip(label)
        lst.addItem(item)
    lst.setMaximumHeight(max(48, min(130, 22 * max(1, len(rows)) + 8)))
    lst.setWordWrap(True)
    return lst


def _ticked(lst: QListWidget):
    return [lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(lst.count())
            if lst.item(i).checkState() == Qt.CheckState.Checked]


class TimelineFields(QGroupBox):
    def __init__(self, project: Any, event_id: str):
        super().__init__(TITLE)
        self.setObjectName("timelineFields")
        self.project = project
        stored = pt.event(project, event_id) if event_id else pt.event(project, "")
        form = QFormLayout(self)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)

        self.date_edit = QLineEdit(stored["date"])
        self.date_edit.setPlaceholderText("1962-03-04, March 1962, or 1962")
        self.date_edit.setToolTip("When it happened. The Timeline shows events in this order; "
                                  "the stage and act above are how your story tells it.")
        self.read_as = QLabel()
        self.read_as.setWordWrap(True)
        self.read_as.setStyleSheet(f"color: {PALETTE['ink_faint']}; font-size: 11px;")
        self.date_edit.textChanged.connect(self._show_reading)
        form.addRow("Date:", self.date_edit)
        form.addRow("", self.read_as)
        self._show_reading()

        from src.ui import subproject_plot_ui; chapters = subproject_plot_ui.told_in_choices(project)   # J.6: an own plot's parts first
        known = {c for c, _l in chapters}
        rows = chapters + [(c, pt.chapter_label(project, c)) for c in stored["chapters"]
                           if c not in known]
        self.chapters_list = _ticks(rows, set(stored["chapters"]))
        form.addRow(pk.say(project, "Told in:"), self.chapters_list)
        self.chapters_list.setToolTip(pk.say(project, "The chapters that tell this event."))

        from src.data import sources_store as store
        try:
            sources = store.sources(project)
        except Exception:
            sources = []
        rows = [(s.get("id", ""), f"{store.shown_name(s)} · {store.type_word(s)}") for s in sources]
        ids = {r[0] for r in rows}
        rows += [(sid, pt.DELETED_SOURCE) for sid in stored["sources"] if sid not in ids]
        if rows:
            self.sources_list = _ticks(rows, set(stored["sources"]))
            self.sources_list.setToolTip("Where this is known from (the sources list, "
                                         "Revise ▸ Attributions ▸ Sources).")
            form.addRow("Sources:", self.sources_list)
            self.no_sources = None
        else:
            self.sources_list = None
            self.no_sources = QLabel("No sources yet: add them in Revise ▸ Attributions ▸ "
                                     "Sources, then tick them here.")
            self.no_sources.setWordWrap(True)
            self.no_sources.setStyleSheet(f"color: {PALETTE['ink_faint']}; font-size: 11px;")
            form.addRow("Sources:", self.no_sources)

    def _show_reading(self) -> None:
        text = self.date_edit.text().strip()
        if not text:
            self.read_as.setText("No date yet: the event is listed under No date yet.")
            return
        w = tc.parse_date(text)
        self.read_as.setText(f"Read as {w.label()}." if w is not None else
                             "Not read as a date yet: try 1962-03-04, March 1962 or 1962. "
                             "The event stays under No date yet.")

    def save(self, event_id: str) -> bool:
        if not event_id:
            return False
        return pt.set_event(self.project, event_id, date=self.date_edit.text(),
                            chapters=_ticked(self.chapters_list),
                            sources=_ticked(self.sources_list) if self.sources_list else
                            pt.event(self.project, event_id)["sources"])


def build(editor: Any, layout: Any) -> Optional[TimelineFields]:
    """One call line in ``PlotEventEditor._init_ui``: the group for a true
    story, put after Event Details; None (nothing made) otherwise."""
    project = pk.current()
    if not pt.applies(project):
        return None
    try:
        part = TimelineFields(project, getattr(editor.event, "id", "") or "")
        layout.insertWidget(1, part)
        editor.setWindowTitle(EDITOR_TITLE)
        return part
    except Exception as e:
        print(f"[timeline] not shown: {e}")
        return None
