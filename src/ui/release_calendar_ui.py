"""One release calendar, on the series page (piece G.15).

In a project with more than one manuscript (G.1), the series page (the
scorecard's Progress columns, F.13) has a choice above the table:

    Show: **This manuscript** · Everything, by date

(the first in the shown manuscript's words: "This season"). **Everything,
by date** puts every part of every manuscript in one table ordered by
publish date, the undated ones after in their own order
(``release_calendar.rows``): its publish date, its name in its own
manuscript's words ("Episode 1 “Low Tide”"), the manuscript, status,
length and link, and the part it is adapted from or as (G.2). The What's
next line reads across all of them. **Click** a date, a status or a link
to change it exactly as on the series page (the same store, so the other
view shows it); click any other cell to open the part in Write. Two links
beside the choice export the calendar: **CSV…** and **Calendar (.ics)…**
(the publish dates, titles only).

A project of one manuscript sees no choice and nothing new. Nothing is
stored (the choice is kept while the app is open); no model; nothing
fetched. The scorecard's grid is hidden, not changed, while the calendar
shows. Links only, so no counted button is added (rule 13).
"""

from __future__ import annotations

import html
import re
from typing import Any, List, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QAbstractItemView, QHeaderView, QLabel, QTableWidget,
                             QTableWidgetItem)

from src.data import release_calendar as rc
from src.data import series_status as ss
from src.models import project_kind as pk
from src.ui.ui_kit import PALETTE
from src.ui.seen import word_ink

DATE, NAME, WHERE, STATUS, LENGTH, LINK, PAIR = (
    "date", "name", "where", "status", "length", "link", "pair")
NONE = "—"
MAX_TEXT = 46                    # a long title or pair is elided; the hover has it all


def _alive(w: Any) -> bool:
    try:
        from PyQt6 import sip
        return w is not None and not sip.isdeleted(w)
    except Exception:
        return w is not None


# ── Patched in tests ───────────────────────────────────────────────────

def ask_save(parent: Any, title: str, name: str, filters: str) -> str:
    from PyQt6.QtWidgets import QFileDialog
    path, _ = QFileDialog.getSaveFileName(parent, title, name, filters)
    return path or ""


# ── Wiring ─────────────────────────────────────────────────────────────

def install(sc: Any) -> None:
    """The choice above the What's next line, and the calendar's table
    after the scorecard's (hidden until chosen). ``series_columns.install``
    calls this."""
    sc._calendar = False
    sc._calendar_project = None
    sc._calendar_rows = []
    sc.calendar_view = QLabel("")
    sc.calendar_view.setObjectName("calendar_view")
    sc.calendar_view.setTextFormat(Qt.TextFormat.RichText)
    sc.calendar_view.setWordWrap(True)                # wraps in a narrow window
    sc.calendar_view.setStyleSheet(f"color: {PALETTE['ink_soft']};")
    sc.calendar_view.setVisible(False)
    sc.calendar_view.linkActivated.connect(lambda h: on_view_link(sc, h))
    t = QTableWidget()
    t.setObjectName("release_calendar")
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
    t.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    t.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    hh = t.horizontalHeader()
    hh.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    hh.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    hh.setStretchLastSection(True)
    t.setWordWrap(False)
    t.setToolTip("Click a date, status or link to change it; click a title to open it in "
                 "Write.")
    # Handled once Qt has finished with the click (as the scorecard's own).
    t.cellClicked.connect(lambda r, c: QTimer.singleShot(0, lambda: on_cell(sc, r, c)))
    t.setVisible(False)
    sc.calendar_table = t
    outer = sc.layout()
    outer.insertWidget(max(0, outer.indexOf(sc.series_next)), sc.calendar_view)
    outer.insertWidget(outer.indexOf(sc.table) + 1, t)


def hide(sc: Any) -> None:
    """Nothing of the calendar shows (no report, or the columns are off)."""
    if not hasattr(sc, "calendar_view"):
        return
    sc.calendar_view.setVisible(False)
    sc.calendar_table.setVisible(False)
    sc.ribbon.setVisible(True)                    # the grid's stages: shown with the grid


def showing(sc: Any) -> bool:
    return bool(getattr(sc, "_calendar", False)) and rc.offered(sc.project)


def apply(sc: Any) -> None:
    """At the end of the series columns' drawing: the choice (in a project
    with more than one manuscript) and, when chosen, the calendar in the
    grid's place."""
    if getattr(sc, "_calendar_project", None) is not sc.project:
        sc._calendar, sc._calendar_project = False, sc.project   # another project: as today
    if not rc.offered(sc.project):
        hide(sc)
        return
    on = showing(sc)
    sc.calendar_view.setText(_view_text(sc, on))
    sc.calendar_view.setToolTip(pk.say(sc.project, "Everything, by date: every part of every "
                                                   "manuscript in this project in one list, "
                                                   "by publish date."))
    sc.calendar_view.setVisible(True)
    if not on:
        sc.calendar_table.setVisible(False)
        sc.ribbon.setVisible(True)
        return
    sc.table.setVisible(False)                    # the grid and what goes with it
    sc.ribbon.setVisible(False)
    sc.legend.setVisible(False)
    sc.issues.setVisible(False)
    fill(sc)
    sc.calendar_table.setVisible(True)
    _show_next(sc)


def _view_text(sc: Any, on: bool) -> str:
    this = html.escape(pk.say(sc.project, "This manuscript"))
    every = "Everything, by date"
    link = f"color:{word_ink('primary')}"
    if not on:
        return f"Show: <b>{this}</b> · <a href='this-all' style='{link}'>{every}</a>"
    return (f"Show: <a href='this-one' style='{link}'>{this}</a> · <b>{every}</b>"
            f" &nbsp;·&nbsp; Export: <a href='export-csv' style='{link}'>CSV…</a> · "
            f"<a href='export-ics' style='{link}'>Calendar (.ics)…</a>")


def on_view_link(sc: Any, href: str) -> None:
    try:
        if not _alive(sc):
            return
        if href in ("this-all", "this-one"):
            sc._calendar = href == "this-all"
            sc._calendar_project = sc.project
            if sc.report is not None:
                sc._render(sc.report)
        elif href == "export-csv":
            export(sc, "csv")
        elif href == "export-ics":
            export(sc, "ics")
    except Exception as e:                       # never escape a slot
        print(f"[release calendar] {e}")


# ── The table ──────────────────────────────────────────────────────────

def _headers(any_pair: bool) -> List[tuple]:
    heads = [(DATE, "Publish date", "Typed by you (an article's is its package's Date). "
                                    "Click to change."),
             (NAME, "Title", "Each in its own words. Click to open it in Write."),
             (WHERE, "In", "Which part of the project it belongs to, and its kind."),
             (STATUS, "Status", "Planned, drafted, revised, recorded or filed, published. "
                                "Click to change."),
             (LENGTH, "Length", "Minutes for a video or an episode, words otherwise."),
             (LINK, "Link", "Its link, typed by you. Click to add or open it.")]
    if any_pair:
        heads.append((PAIR, "Adapted", "The part it is adapted from, or adapted as."))
    return heads


def _elide(text: str, n: int = MAX_TEXT) -> str:
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def _item(text: str, tip: str, key: str, faint: bool = False) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setToolTip(tip)
    item.setData(Qt.ItemDataRole.UserRole + 1, key)
    item.setForeground(QColor(PALETTE["ink_faint" if faint else "ink"]))
    return item


def fill(sc: Any) -> None:
    from src.ui.scorecard_widget import tint
    from src.ui.series_columns import TINTS
    p, t = sc.project, sc.calendar_table
    rows = rc.rows(p)
    sc._calendar_rows = rows
    mixed = pk.mixed(p)
    any_pair = any(r.adapted_from or r.adapted_as for r in rows)
    heads = _headers(any_pair)
    t.clear()
    t.setColumnCount(len(heads))
    t.setRowCount(len(rows))
    for c, (key, text, tip) in enumerate(heads):
        h = QTableWidgetItem(text)
        h.setToolTip(tip)
        h.setData(Qt.ItemDataRole.UserRole + 1, key)
        t.setHorizontalHeaderItem(c, h)
    live = sc._live()[0] if hasattr(sc, "_live") else {}
    for r, row in enumerate(rows):
        cells = {}
        if row.when:
            cells[DATE] = _item(ss.short_date(row.date_text), f"Publish date: "
                                f"{ss.long_date(row.when)}. Click to change.", DATE)
        elif row.date_text:
            cells[DATE] = _item(row.date_text, f"“{row.date_text}” doesn't read as a date, so "
                                "it is listed with the undated ones. Click to change.", DATE)
        else:
            cells[DATE] = _item(NONE, "No date yet. Click to type the publish date.", DATE,
                                faint=True)
        cells[NAME] = _item(_elide(row.name), f"{row.name}\nClick to open it in Write.", NAME)
        where = row.manuscript + (f" · {pk.label(row.kind)}" if mixed else "")
        cells[WHERE] = _item(_elide(where, 34), where, WHERE)
        st = _item(row.status_label, f"{row.status_label}. Click to change.", STATUS,
                   faint=row.status == ss.PLANNED)
        if row.status in TINTS:
            st.setBackground(tint(PALETTE[TINTS[row.status]]))
        cells[STATUS] = st
        cell, tip = rc.length_of(p, row, live)
        cells[LENGTH] = _item(cell, tip + ".", LENGTH, faint=cell == NONE)
        cells[LINK] = (_item("🔗", f"🔗 {row.link}\nClick to open or change it.", LINK)
                       if row.link else
                       _item(NONE, "No link yet. Click to add one.", LINK, faint=True))
        if any_pair:
            pair = rc.pair_text(rows, row)
            note = ""
            try:
                from src.data import adapted_from as af
                if af.changed(p, row.chapter_id):
                    note = " · changed since"
            except Exception:
                pass
            full = pair + (" (a source changed since it was written: right-click the part "
                           "in Write ▸ Adapted from ▸ Show what changed)" if note else "")
            cells[PAIR] = _item(_elide(pair + note) if pair else "", full, PAIR,
                                faint=not pair)
        for c, (key, _text, _tip) in enumerate(heads):
            t.setItem(r, c, cells[key])
    _fit(sc)


def _fit(sc: Any) -> None:
    """Columns to their contents; exactly tall enough for every row, up to
    about twelve and a third of the window, then it scrolls (as the grid)."""
    t = sc.calendar_table
    t.resizeColumnsToContents()
    t.resizeRowsToContents()
    row_h = max(t.rowHeight(0) if t.rowCount() else 0, t.fontMetrics().height() + 6)
    window = sc.window().height() if sc.window() is not None else 900
    fit = max(3, int(window * 0.34) // row_h - 2)
    shown = min(t.rowCount(), 12, fit)
    rows = sum(t.rowHeight(r) for r in range(shown)) or t.fontMetrics().height() + 10
    header = max(t.horizontalHeader().sizeHint().height(), t.horizontalHeader().minimumHeight())
    wide = t.horizontalHeader().length() > t.viewport().width()
    bar = t.horizontalScrollBar().sizeHint().height() if wide else 0
    height = header + rows + bar + 2 * t.frameWidth() + 2
    t.setMinimumHeight(height)
    t.setMaximumHeight(height)


def next_line(project: Any, rows: List[rc.Row]) -> str:
    """"What's next: “Low Tide” (The Fall), planned → drafted · 3 of 9
    published, across the project" (rich text), across every manuscript.
    The part is named by its title (G.2), so no other kind's word shows."""
    if not rows:
        return ""
    tail = f"{rc.published(rows)} of {len(rows)} published, across every manuscript"
    tail = pk.say(project, tail) if not pk.mixed(project) else \
        f"{rc.published(rows)} of {len(rows)} published, across the project"
    nxt = rc.next_row(rows)
    if nxt is None:
        return f"<b>Everything is published.</b> {html.escape(tail)}"
    row, now, to = nxt
    name = f"“{row.title}”" if row.title else row.part     # by its title, as G.2 names parts
    return (f"<b>What's next:</b> {html.escape(name)} ({html.escape(row.manuscript)}), "
            f"{html.escape(rc.next_label(project, row, now))} → "
            f"<b>{html.escape(rc.next_label(project, row, to))}</b> · {html.escape(tail)}")


def _show_next(sc: Any) -> None:
    rows = sc._calendar_rows
    text = next_line(sc.project, rows)
    if text:
        from src.ui import adapted_from_ui                  # G.2: a source changed
        text += adapted_from_ui.series_note(sc.project, [r.chapter for r in rows])
    sc.series_next.setText(text)
    sc.series_next.setToolTip("The first one, by date, not yet at the next status.")
    sc.series_next.setVisible(bool(text))


# ── Clicks ─────────────────────────────────────────────────────────────

def on_cell(sc: Any, row: int, col: int) -> None:
    try:
        if not _alive(sc) or not showing(sc):
            return
        rows = sc._calendar_rows
        if not 0 <= row < len(rows):
            return
        item = sc.calendar_table.horizontalHeaderItem(col)
        key = item.data(Qt.ItemDataRole.UserRole + 1) if item is not None else None
        r = rows[row]
        from src.ui import series_columns as sc_ui
        with pk.as_manuscript(sc.project, r.scope):         # the row's own kind (G.1)
            if key == DATE:
                sc_ui.ask_date(sc, r.chapter)
            elif key == STATUS:
                sc_ui.status_menu(sc, r.scope, r.chapter)
            elif key == LINK:
                sc_ui.video_menu(sc, r.chapter)
            else:
                open_part(sc, r.scope, r.chapter_id)
    except Exception as e:                       # never escape a slot
        print(f"[release calendar] {e}")


def _main_window(sc: Any) -> Any:
    from PyQt6.QtWidgets import QApplication
    seen = []
    try:
        seen.append(sc.window())
    except Exception:
        pass
    app = QApplication.instance()
    if app is not None:
        seen.extend(app.topLevelWidgets())
    for w in seen:
        me = getattr(w, "manuscript_editor", None)
        if me is not None and getattr(me, "project", None) is sc.project:
            return w
    return None


def open_part(sc: Any, scope: Optional[str], chapter_id: str) -> bool:
    """Open the part in Write (switching manuscripts when it is in another)."""
    me = getattr(sc, "_live_source", None)
    mw = _main_window(sc)
    if me is None and mw is not None:
        me = mw.manuscript_editor
    tree = getattr(me, "manuscript_tree", None)
    if tree is None or not tree.open_chapter(scope, chapter_id):
        if _alive(sc):
            sc.status_label.setText("Open the project in the app's window to open it in "
                                    "Write.")
        return False
    if mw is not None:
        try:
            from src.ui import screen_groups
            screen_groups.show(mw, me)
        except Exception as e:
            print(f"[release calendar] could not show Write: {e}")
    return True


# ── Export ─────────────────────────────────────────────────────────────

def _file_name(project: Any) -> str:
    name = re.sub(r"[^\w -]+", "", getattr(project, "name", "") or "").strip()
    return f"{name or 'Release'} calendar"


def export(sc: Any, what: str, path: str = "") -> str:
    """Write the calendar as CSV or ``.ics`` to a file the writer chooses.
    Returns the path written ("" when cancelled or nothing to write)."""
    from src.ui import notify
    p = sc.project
    rows = rc.rows(p)
    if not rows:
        return ""
    if what == "ics" and not any(r.when for r in rows):
        notify.empty(sc, "No publish dates", "Type a publish date for a part first: the "
                     "calendar file holds the dated ones.")
        return ""
    if not path:
        if what == "ics":
            path = ask_save(sc, "Export the release calendar", _file_name(p) + ".ics",
                            "Calendar (*.ics)")
        else:
            path = ask_save(sc, "Export the release calendar", _file_name(p) + ".csv",
                            "CSV (*.csv)")
    if not path:
        return ""
    text = rc.to_ics(p, rows) if what == "ics" else rc.to_csv(p, rows)
    from pathlib import Path
    try:
        from src.data import safe_store
        safe_store.write_text(Path(path), text, encoding="utf-8-sig" if what == "csv"
                              else "utf-8", newline="")
    except Exception as e:
        notify.notice(sc, "Export failed", f"The calendar could not be written:\n{e}")
        return ""
    dated = sum(1 for r in rows if r.when)
    notify.done(sc, "Exported", (f"{dated} publish date(s) are in:\n{path}" if what == "ics"
                                 else f"The calendar ({len(rows)} rows) is in:\n{path}"),
                path=path)
    if _alive(sc):
        sc.status_label.setText(f"Exported to {path}")
    return path
