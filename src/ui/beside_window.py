"""Beside, read-only (piece J.9; subprojects.md, *Beside, read-only*).

The writer, 10 Dec 2026, on what bringing in from another subproject
should do: "Show beside, read-only". One window, **Beside**, shows another
subproject's part or plot while the writer works, without switching to it.

* **The window** (``BesideWindow``): a top row with the project's
  subprojects, then what to show (**Plot**, then each part by number and
  title, in that subproject's kind's words), and a plain **Open in The
  Storm** at the right. Under it the reading area. No coloured button:
  there is nothing to do here but read.
* **A part**: its text in a read-only box, in the reading column (720 px at
  most, centred, ``page_sheet.Column``) on the page's paper, in the
  editor's face; its plan (outline and beats) under a fold, **Plan**,
  closed to start. The text is the open editor's when the part is the open
  chapter (so unsaved typing shows), else the chapter in memory, else its
  file, read here without loading it into the project.
* **A plot**: an outline, read only (summary, events by act with their
  outcomes, subplots, promises), then what it links from other
  subprojects under "From …" (``plot_links.with_linked``).
* **Current**: redrawn when activated, when the project is saved
  (``saved``), when subprojects change, after a switch, and when the open
  manuscript's list changes. A part or a subproject that has gone says so
  in a sentence; the lists are corrected; the window stays.
* **Opened from** the sidebar (``add_to_chapter_menu``, ``other_part_menu``,
  ``add_to_row_menu``) and a linked plot card (``plot_links_ui``). One
  window per main window: a second request shows the new thing in it.
* **Where it sits**: no larger than its screen, beside the main window when
  there is room at its right, over it otherwise; its size and screen are
  remembered (``ui_kit.remember_geometry``), never whether it was open.
  Esc closes it. It closes with the project (``close_for``) and goes with
  the main window (its parent).

**Never**: calls a model, writes a file, marks the project as changed,
switches the open subproject, or shows a private field (a chapter's notes,
to-dos and feedback, a plot event's notes). Every slot catches its own
errors (rule 7).
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any, List, Optional, Tuple

from PyQt6.QtCore import QEvent, QSize, Qt, QTimer
from PyQt6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton,
                             QStackedWidget, QTextBrowser, QVBoxLayout, QWidget)

from src.ui import subproject_words as sw

GEOMETRY_KEY = "beside_window"
PLOT = "plot"
MAIN = "main"
NAME_WIDTH = 220            # px: a list's longest name before "…"
DEFAULT = QSize(760, 680)
ROOM_RIGHT = 480            # px free at the main window's right to sit beside it
WIDE = 1280                 # below this the window is simply a second window
REDRAW_MS = 150
ATTR = "_beside_window"


def _key(scope: Any) -> str:
    return MAIN if scope in (None, "", MAIN) else str(scope)


def _scope(key: str) -> Optional[str]:
    return None if key == MAIN else key


def _alive(obj: Any) -> bool:
    if obj is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(obj)
    except Exception:
        return True


def several(project: Any) -> bool:
    return bool(project is not None and getattr(project, "subprojects", None))


def _name(project: Any, scope: Any) -> str:
    from src.data import plot_links
    return plot_links.name_of(project, _scope(_key(scope)))


def _present(project: Any, key: str) -> bool:
    if key == MAIN:
        return True
    try:
        return project.get_subproject(key) is not None
    except Exception:
        return False


def _manuscript(project: Any, key: str) -> Any:
    try:
        return project.get_manuscript_for(_scope(key))
    except Exception:
        return None


def _open_key(project: Any) -> str:
    return _key(getattr(project, "active_subproject_id", None))


# ── Words in the shown subproject's kind ───────────────────────────────

def part_label(project: Any, key: str, ch: Any) -> Tuple[str, str]:
    """(the list's words, the tooltip's) for a part: "2. Low Water" and
    "Episode 2: Low Water", in ``key``'s kind's words."""
    from src.models import project_kind as pk
    with pk.as_manuscript(project, _scope(key)):
        word = pk.word(project, "chapter", capital=True)
    title = (getattr(ch, "title", "") or "").strip()
    n = getattr(ch, "number", "")
    if title:
        return f"{n}. {title}", f"{word} {n}: {title}"
    return f"{word} {n}", f"{word} {n}"


def _say(project: Any, key: str, text: str) -> str:
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, _scope(key)):
            return sw.say(text, project)
    except Exception:
        return text


# ── Reading, never writing ─────────────────────────────────────────────

def _file_text(project: Any, ch: Any) -> str:
    """A part's text from its file, as ``Chapter.load_content_from_file``
    finds it, without putting it in the project (nothing is changed)."""
    pp = getattr(project, "project_path", "") or ""
    if not pp:
        return ""
    folder = Path(pp).parent
    tries: List[Path] = []
    try:
        rev = ch._get_active_revision()
    except Exception:
        rev = None
    fp = getattr(ch, "folder_path", None)
    if fp:
        if rev is not None and getattr(rev, "file_path", None):
            tries.append(folder / rev.file_path)
        if rev is not None:
            tries.append(folder / fp / f"revision_{rev.revision_number:03d}.md")
    for path in tries:
        try:
            if path.is_file():
                return path.read_text(encoding="utf-8")
        except Exception:
            continue
    if fp:
        try:
            for path in sorted((folder / fp).glob("revision_*.md"), reverse=True):
                text = path.read_text(encoding="utf-8")
                if text.strip():
                    return text
        except Exception:
            pass
    legacy = getattr(ch, "file_path", None)
    if legacy:
        try:
            path = folder / legacy
            if path.is_file():
                return path.read_text(encoding="utf-8")
        except Exception:
            pass
    return ""


def part_text(mw: Any, project: Any, key: str, ch: Any) -> str:
    """The open editor's text for the open chapter (unsaved typing too),
    else the chapter in memory, else its file."""
    me = getattr(mw, "manuscript_editor", None)
    if me is not None and _open_key(project) == key \
            and getattr(me, "_current_chapter_id", None) == ch.id \
            and getattr(me, "_active_draft", None) is None:
        ed = getattr(getattr(me, "current_chapter_editor", None), "editor", None)
        if _alive(ed):
            try:
                return ed.toPlainText()
            except Exception:
                pass
    if getattr(ch, "content", ""):
        return ch.content
    return _file_text(project, ch)


def plan_html(ch: Any) -> str:
    """The outline and the beats; never the notes, to-dos or feedback."""
    planning = getattr(ch, "planning", None)
    outline = (getattr(planning, "outline", "") or getattr(ch, "plan", "") or "").strip()
    about = (getattr(planning, "description", "") or "").strip()
    beats = sorted(getattr(planning, "events", None) or [], key=lambda e: getattr(e, "order", 0))
    out = []
    if about:
        out.append(f"<p>{_esc(about)}</p>")
    if outline:
        out.append(f"<h4>{_esc(sw.BESIDE_OUTLINE)}</h4>"
                   f"<p style='white-space: pre-wrap'>{_esc(outline)}</p>")
    if beats:
        rows = []
        for b in beats:
            line = ("✓ " if getattr(b, "completed", False) else "") + _esc(b.text or "")
            if (b.description or "").strip():
                line += f" · {_esc(b.description.strip())}"
            rows.append(f"<li>{line}</li>")
        out.append(f"<h4>{_esc(sw.BESIDE_BEATS)}</h4><ul>{''.join(rows)}</ul>")
    return "".join(out) or f"<p>{_esc(sw.BESIDE_NO_PLAN)}</p>"


def _esc(text: str) -> str:
    return html.escape(text or "", quote=False)


def _act_name(plot: Any, act: int) -> str:
    from src.ui import plot_links_ui
    return plot_links_ui._act_name(plot, act)


def _items_html(plot: Any, events: List[Any], subplots: List[Any], promises: List[Any],
                head: str = "h3") -> str:
    out = []
    if events:
        out.append(f"<{head}>{_esc(sw.BESIDE_EVENTS)}</{head}>")
        act = None
        for ev in sorted(events, key=lambda e: (getattr(e, "act", 1) or 1,
                                                getattr(e, "sort_order", 0))):
            a = getattr(ev, "act", 1) or 1
            if a != act:
                act = a
                out.append(f"<p><i>{_esc(_act_name(plot, a))}</i></p>")
            text = f"<a name='events-{_esc(ev.id)}'></a><b>{_esc(ev.title or '')}</b>"
            if (ev.description or "").strip():
                text += f"<br>{_esc(ev.description.strip())}"
            if (ev.outcome or "").strip():
                text += f"<br>{_esc(sw.BESIDE_OUTCOME)} {_esc(ev.outcome.strip())}"
            out.append(f"<p>{text}</p>")
    if subplots:
        out.append(f"<{head}>{_esc(sw.BESIDE_SUBPLOTS)}</{head}>")
        for sp in subplots:
            text = (f"<a name='subplots-{_esc(sp.id)}'></a><b>{_esc(sp.title or '')}</b>"
                    f" · {_esc(getattr(sp, 'status', '') or 'active')}")
            if (sp.description or "").strip():
                text += f"<br>{_esc(sp.description.strip())}"
            if (getattr(sp, "connection_to_main", "") or "").strip():
                text += f"<br>{_esc(sp.connection_to_main.strip())}"
            out.append(f"<p>{text}</p>")
    if promises:
        out.append(f"<{head}>{_esc(sw.BESIDE_PROMISES)}</{head}>")
        for pr in promises:
            text = f"<a name='promises-{_esc(pr.id)}'></a><b>{_esc(pr.title or '')}</b>"
            if getattr(pr, "promise_type", ""):
                text += f" · {_esc(pr.promise_type)}"
            if (pr.description or "").strip():
                text += f"<br>{_esc(pr.description.strip())}"
            out.append(f"<p>{text}</p>")
    return "".join(out)


def plot_html(project: Any, key: str) -> str:
    """``key``'s plot as an outline: its own items, then each subproject it
    links from under "From …". Read only; nothing is changed."""
    from src.data import plot_links
    from src.models import plot_reading
    from src.models import subproject_plots as plots
    scope = _scope(key)
    name = _name(project, scope)
    out = []
    try:
        if scope is not None and plots.state(project, scope) == plots.SHARES:
            out.append(f"<p><i>{_esc(sw.PLOT_SHARES.format(name=name, first=_name(project, None)))}"
                       f"</i></p>")
    except Exception:
        pass
    base = plot_reading.own_plot(project, scope)
    whole = plot_links.with_linked(project, scope, base=base) if base is not None else None
    if whole is None:
        return "".join(out) + f"<p>{_esc(sw.BESIDE_EMPTY_PLOT.format(name=name))}</p>"
    events = list(getattr(whole.freytag_pyramid, "events", None) or [])
    subplots = list(whole.subplots or [])
    promises = list(whole.promises or [])

    def own(items):
        return [x for x in items if plot_links.owner_of(x) is None]
    summary = (whole.main_plot or "").strip()
    if summary:
        out.append(f"<h3>{_esc(sw.BESIDE_SUMMARY)}</h3>"
                   f"<p style='white-space: pre-wrap'>{_esc(summary)}</p>")
    mine = _items_html(whole, own(events), own(subplots), own(promises))
    out.append(mine)
    owners: List[str] = []
    for x in events + subplots + promises:
        o = plot_links.owner_of(x)
        if o is not None and o not in owners:
            owners.append(o)
    for o in owners:
        def theirs(items, o=o):
            return [x for x in items if plot_links.owner_of(x) == o]
        oplot = plot_reading.own_plot(project, _scope(o)) or whole
        out.append(f"<h3>{_esc(sw.LINK_FROM.format(owner=_name(project, _scope(o))))}</h3>")
        out.append(_items_html(oplot, theirs(events), theirs(subplots), theirs(promises), "h4"))
    if not summary and not mine and not owners:
        out.append(f"<p>{_esc(sw.BESIDE_EMPTY_PLOT.format(name=name))}</p>")
    return "".join(out)


# ── The read-only box ──────────────────────────────────────────────────

class ReadOnlyText(QPlainTextEdit):
    """Selecting and copying as in any read-only box; nothing can be typed,
    dropped or pasted."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setUndoRedoEnabled(False)
        self.setAcceptDrops(False)
        self.viewport().setAcceptDrops(False)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse
                                     | Qt.TextInteractionFlag.TextSelectableByKeyboard)

    def canInsertFromMimeData(self, source) -> bool:     # noqa: N802 (Qt's name)
        return False

    def insertFromMimeData(self, source) -> None:        # noqa: N802
        return

    def dropEvent(self, event) -> None:                  # noqa: N802
        event.ignore()


# ── The window ─────────────────────────────────────────────────────────

class BesideWindow(QWidget):
    def __init__(self, mw: Any):
        parent = mw if isinstance(mw, QWidget) else None
        super().__init__(parent, Qt.WindowType.Window)
        self.mw = mw
        self.setObjectName("besideWindow")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowTitle(sw.BESIDE_EMPTY_TITLE)
        self.setMinimumSize(320, 240)
        self.key: str = MAIN
        self.what: str = PLOT
        self.item: Optional[Tuple[str, str]] = None
        self.gone: str = ""
        self._last_text_for: Optional[Tuple[str, str]] = None
        self._titles: dict = {}                  # a part's title, for when it has gone
        self._names: dict = {}                   # a subproject's name, for when it has gone
        from src.ui import page_sheet, theme, ui_kit

        root = QVBoxLayout(self)
        m = ui_kit.DIALOG_MARGIN
        root.setContentsMargins(m, m, m, m)
        root.setSpacing(ui_kit.GAP)

        row = QHBoxLayout()
        row.setSpacing(ui_kit.GAP)
        self.who = QComboBox()
        self.who.setObjectName("besideWho")
        self.what_box = QComboBox()
        self.what_box.setObjectName("besideWhat")
        for box in (self.who, self.what_box):
            box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
            sw.mark(box)
        self.who.setToolTip(sw.BESIDE_WHO_TIP)
        self.what_box.setToolTip(sw.BESIDE_WHAT_TIP)
        self.who.activated.connect(lambda i: self._safe(self._who_chosen, i))
        self.what_box.activated.connect(lambda i: self._safe(self._what_chosen, i))
        self.open_btn = QPushButton(sw.BESIDE_OPEN.format(name=""))
        self.open_btn.setObjectName("besideOpen")
        ui_kit.short_label(self.open_btn, "Open")
        sw.mark(self.open_btn)
        self.open_btn.clicked.connect(lambda _c=False: self._safe(self.open_in))
        row.addWidget(self.who)
        row.addWidget(self.what_box)
        row.addStretch(1)
        row.addWidget(self.open_btn)
        root.addLayout(row)
        ui_kit.flow_row(row)

        self.said = QLabel("")
        self.said.setObjectName("besideSaid")
        self.said.setWordWrap(True)
        self.said.setVisible(False)
        sw.mark(self.said)
        root.addWidget(self.said)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        # A part: the Plan fold, then the text.
        self.part_page = QWidget()
        pv = QVBoxLayout(self.part_page)
        pv.setContentsMargins(0, 0, 0, 0)
        pv.setSpacing(ui_kit.GAP)
        self.plan = ui_kit.CollapsibleSection(sw.BESIDE_PLAN, "beside_plan")
        self.plan.setObjectName("besidePlan")
        sw.mark(self.plan.header)
        self.plan_view = QTextBrowser()
        self.plan_view.setObjectName("besidePlanText")
        self.plan_view.setOpenLinks(False)
        self.plan_view.setMaximumHeight(220)
        self.plan.body_layout.addWidget(self.plan_view)
        self.plan.set_open(False)
        pv.addWidget(self.plan)
        self.text = ReadOnlyText()
        self.text.setObjectName("besideText")
        self.text.setStyleSheet(
            f"QPlainTextEdit#besideText {{ background: {theme.paper('page')};"
            f" color: {theme.paper('page-text')}; border: 1px solid {theme.paper('border')};"
            f" border-radius: 12px; padding: 8px; {self._face_css()} }}")
        self.column = page_sheet.Column(self.text)
        self.text.installEventFilter(self.column)
        pv.addWidget(self.text, 1)
        self.stack.addWidget(self.part_page)

        # A plot: an outline.
        self.plot_view = QTextBrowser()
        self.plot_view.setObjectName("besidePlot")
        self.plot_view.setOpenLinks(False)
        self.plot_column = page_sheet.Column(self.plot_view)
        self.plot_view.installEventFilter(self.plot_column)
        self.stack.addWidget(self.plot_view)

        # Nothing to show (a gone part or subproject): the sentence only.
        self.empty_page = QWidget()
        self.stack.addWidget(self.empty_page)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(REDRAW_MS)
        self._timer.timeout.connect(lambda: self._safe(self.redraw))
        self._wire()
        restored = ui_kit.remember_geometry(self, GEOMETRY_KEY, DEFAULT)
        if not restored:
            self._safe(self.place)

    # ── Plumbing ──

    def _safe(self, fn, *args) -> Any:
        try:
            return fn(*args)
        except Exception as e:                   # never escape a slot
            print(f"[beside] {getattr(fn, '__name__', 'slot')}: {e}")
            return None

    def _face_css(self) -> str:
        """The editor's reading face: the writer's font from the open editor,
        else the editor's default (Times New Roman, 12 pt)."""
        family, size = "Times New Roman", 12
        ed = getattr(getattr(getattr(self.mw, "manuscript_editor", None),
                             "current_chapter_editor", None), "editor", None)
        if _alive(ed):
            try:
                f = ed.font()
                family = f.family() or family
                size = int(f.pointSize()) if f.pointSize() > 0 else size
            except Exception:
                pass
        return f"font-family: \"{family}\"; font-size: {size}pt;"

    def _wire(self) -> None:
        me = getattr(self.mw, "manuscript_editor", None)
        if me is None:
            return
        for name in ("subproject_switched", "subprojects_changed"):
            sig = getattr(me, name, None)
            if sig is not None:
                try:
                    sig.connect(self.schedule)
                except Exception:
                    pass
        lst = getattr(me, "chapter_list", None)
        if lst is not None:
            model = lst.model()
            for sig in (model.rowsInserted, model.rowsRemoved, model.modelReset,
                        model.dataChanged):
                try:
                    sig.connect(self.schedule)
                except Exception:
                    pass

    def schedule(self, *_a) -> None:
        if _alive(self) and self.isVisible():
            self._timer.start()

    def project(self) -> Any:
        return getattr(self.mw, "current_project", None)

    # ── Showing ──

    def show_part(self, scope: Any, cid: str) -> None:
        self.key, self.what, self.item = _key(scope), str(cid), None
        self._last_text_for = None
        self.redraw()
        self.bring_forward()

    def show_plot(self, scope: Any, item: Optional[Tuple[str, str]] = None) -> None:
        self.key, self.what, self.item = _key(scope), PLOT, item
        self._last_text_for = None
        self.redraw()
        self.bring_forward()

    def bring_forward(self) -> None:
        self.show()
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()

    def place(self) -> None:
        """Beside the main window when there is room at its right, over its
        right side otherwise; never larger than the screen."""
        from PyQt6.QtGui import QGuiApplication
        mw = self.mw if isinstance(self.mw, QWidget) else None
        screen = (mw.screen() if mw is not None else None) or QGuiApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        w = min(DEFAULT.width(), max(320, avail.width() - 40))
        h = min(DEFAULT.height(), max(240, avail.height() - 60))
        if mw is None or not mw.isVisible():
            self.resize(w, h)
            self.move(avail.center().x() - w // 2, avail.center().y() - h // 2)
            return
        frame = mw.frameGeometry()
        h = min(max(h, min(frame.height(), avail.height() - 60)), avail.height() - 60)
        room = avail.right() - frame.right()
        if avail.width() >= WIDE and room >= ROOM_RIGHT:
            w = min(w, room - 8)
            x = frame.right() + 8
        else:
            x = min(frame.right() - w, avail.right() - w)
        x = max(avail.left(), x)
        y = max(avail.top() + 30, min(frame.top() + 30, avail.bottom() - h))
        self.resize(w, h)
        self.move(x, y)

    # ── Drawing ──

    def _busy(self) -> bool:
        return any(b.view().isVisible() for b in (self.who, self.what_box))

    def _fill(self, box: QComboBox, rows: List[Tuple[str, str, str]], current: Optional[str]) -> None:
        """(data, words, tooltip) rows; long words elided, whole in the tooltip.
        Rebuilt only when they changed."""
        fm = box.fontMetrics()
        want = [(d, fm.elidedText(w, Qt.TextElideMode.ElideRight, NAME_WIDTH), t)
                for d, w, t in rows]
        have = [(box.itemData(i), box.itemText(i), box.itemData(i, Qt.ItemDataRole.ToolTipRole))
                for i in range(box.count())]
        if want != have:
            box.blockSignals(True)
            box.clear()
            for d, w, t in want:
                box.addItem(w, d)
                box.setItemData(box.count() - 1, t, Qt.ItemDataRole.ToolTipRole)
            box.blockSignals(False)
        at = next((i for i in range(box.count()) if box.itemData(i) == current), -1)
        box.blockSignals(True)
        box.setCurrentIndex(at)
        box.blockSignals(False)
        tip = box.itemData(at, Qt.ItemDataRole.ToolTipRole) if at >= 0 else ""
        base = sw.BESIDE_WHO_TIP
        if box is not self.who:                  # J.14: "its episodes" in a podcast
            project = self.project()
            base = _say(project, self.key, sw.BESIDE_WHAT_TIP) if project is not None \
                else sw.BESIDE_WHAT_TIP
        box.setToolTip(f"{tip}\n{base}" if tip else base)

    def redraw(self) -> None:
        """Show what is there now. Reads only."""
        if not _alive(self):
            return
        project = self.project()
        if project is None:
            self.close()
            return
        if self._busy():
            self._timer.start()
            return
        rows = []
        for scope, _ms in project.iter_manuscripts():
            name = _name(project, scope)
            self._names[_key(scope)] = name
            rows.append((_key(scope), name, name))
        here = _present(project, self.key)
        self._fill(self.who, rows, self.key if here else None)
        name = self._names.get(self.key) if not here else None
        name = name or _name(project, _scope(self.key))
        self.gone = ""
        if not here:
            self._fill(self.what_box, [], None)
            self.gone = sw.BESIDE_SUB_GONE.format(name=name)
            self._draw_gone(name)
            return
        ms = _manuscript(project, self.key)
        chapters = list(getattr(ms, "chapters", None) or [])
        what_rows = [(PLOT, sw.BESIDE_PLOT, sw.BESIDE_PLOT)]
        for ch in chapters:
            words, tip = part_label(project, self.key, ch)
            what_rows.append((ch.id, words, tip))
            self._titles[ch.id] = (ch.title or "").strip() or words
        if self.what == PLOT:
            self._fill(self.what_box, what_rows, PLOT)
            self._draw_plot(project, name)
            return
        ch = next((c for c in chapters if c.id == self.what), None)
        if ch is None:
            self._fill(self.what_box, what_rows, None)
            title = self._title_of(project, self.what)
            other_scope, other = project.find_chapter_with_scope(self.what)
            if other is not None:
                title = (other.title or title)
                self.gone = sw.BESIDE_PART_MOVED.format(title=title, name=name,
                                                        other=_name(project, other_scope))
            else:
                self.gone = sw.BESIDE_PART_GONE.format(title=title, name=name)
            self._draw_gone(name)
            return
        self._fill(self.what_box, what_rows, ch.id)
        self._draw_part(project, name, ch)

    def _title_of(self, project: Any, cid: str) -> str:
        return self._titles.get(cid) or cid

    def _set_open(self, name: str, on: bool) -> None:
        from src.ui import ui_kit
        full = sw.BESIDE_OPEN.format(name=name)
        if ui_kit.full_text(self.open_btn) != full:
            self.open_btn.setText(full)
            ui_kit.short_label(self.open_btn, "Open")
        self.open_btn.setToolTip(sw.BESIDE_OPEN_TIP.format(name=name))
        self.open_btn.setEnabled(on)

    def _draw_gone(self, name: str) -> None:
        self.said.setText(self.gone)
        self.said.setVisible(True)
        self.stack.setCurrentWidget(self.empty_page)
        self.setWindowTitle(sw.BESIDE_EMPTY_TITLE)
        self._set_open(name, False)
        self._last_text_for = None

    def _draw_plot(self, project: Any, name: str) -> None:
        self.said.setVisible(False)
        bar = self.plot_view.verticalScrollBar()
        keep = bar.value() if self._last_text_for == (self.key, PLOT) else None
        body = plot_html(project, self.key)
        if self.plot_view.property("shown") != body:
            self.plot_view.setHtml(body)
            self.plot_view.setProperty("shown", body)
            if keep is not None:
                bar.setValue(keep)
        self.stack.setCurrentWidget(self.plot_view)
        self.setWindowTitle(sw.BESIDE_TITLE.format(name=name, what=sw.BESIDE_PLOT))
        self._set_open(name, True)
        if self._last_text_for != (self.key, PLOT) and self.item:
            kind, iid = self.item
            QTimer.singleShot(0, lambda: _alive(self.plot_view)
                              and self.plot_view.scrollToAnchor(f"{kind}-{iid}"))
        self._last_text_for = (self.key, PLOT)

    def _draw_part(self, project: Any, name: str, ch: Any) -> None:
        self.said.setVisible(False)
        text = part_text(self.mw, project, self.key, ch)
        if not text.strip():
            self.said.setText(_say(project, self.key, sw.BESIDE_EMPTY_PART))
            self.said.setVisible(True)
        same = self._last_text_for == (self.key, ch.id)
        if self.text.toPlainText() != text:
            bar = self.text.verticalScrollBar()
            keep = bar.value() if same else 0
            self.text.setPlainText(text)
            bar.setValue(keep)
        plan = plan_html(ch)
        if self.plan_view.property("shown") != plan:
            self.plan_view.setHtml(plan)
            self.plan_view.setProperty("shown", plan)
        if not same:
            self.plan.set_open(False)
        self.stack.setCurrentWidget(self.part_page)
        words, _tip = part_label(project, self.key, ch)
        self.setWindowTitle(sw.BESIDE_TITLE.format(name=name, what=words))
        self._set_open(name, True)
        self._last_text_for = (self.key, ch.id)

    # ── The lists ──

    def _who_chosen(self, i: int) -> None:
        key = self.who.itemData(i)
        if not key or key == self.key and not self.gone:
            return
        project = self.project()
        was_part = self.what != PLOT
        self.key, self.item = key, None
        self.what = PLOT
        if was_part and project is not None:
            chapters = list(getattr(_manuscript(project, key), "chapters", None) or [])
            if chapters:
                self.what = chapters[0].id
        self.redraw()

    def _what_chosen(self, i: int) -> None:
        what = self.what_box.itemData(i)
        if not what:
            return
        self.what, self.item = str(what), None
        self.redraw()

    # ── Open in… ──

    def open_in(self) -> bool:
        """Go to what is shown, in the main window, to change it there."""
        mw, project = self.mw, self.project()
        if project is None or self.gone or not _present(project, self.key):
            return False
        scope = _scope(self.key)
        if self.what == PLOT:
            from src.ui import plot_links_ui
            if self.item:
                done = plot_links_ui.open_in(mw, scope, *self.item)
            else:
                done = _open_plot(mw, scope)
        else:
            done = _open_part(mw, scope, self.what)
        if done and isinstance(mw, QWidget):
            mw.raise_()
            mw.activateWindow()
        return bool(done)

    # ── Events ──

    def keyPressEvent(self, ev) -> None:              # noqa: N802
        if ev.key() == Qt.Key.Key_Escape:
            self.close()
            return
        super().keyPressEvent(ev)

    def changeEvent(self, ev) -> None:                # noqa: N802
        super().changeEvent(ev)
        try:
            if ev.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
                self._safe(self.redraw)
        except Exception:
            pass

    def closeEvent(self, ev) -> None:                 # noqa: N802
        try:
            self._timer.stop()
        except Exception:
            pass
        super().closeEvent(ev)


# ── Going to it in the main window ─────────────────────────────────────

def _open_plot(mw: Any, scope: Optional[str]) -> bool:
    from src.data import plot_links
    from src.ui import screen_groups
    from src.ui import subproject_plot_ui as spu
    project = getattr(mw, "current_project", None)
    if project is None or not plot_links._present(project, _key(scope)):
        return False
    me = getattr(mw, "manuscript_editor", None)
    if me is not None and spu.open_scope(project) != scope:
        me.switch_subproject(scope)
    w = spu._widget(mw)
    if w is None:
        return False
    screen_groups.show(mw, w)
    if getattr(w, "_plot_scope", spu.UNSET) != scope:
        spu.load(mw)
    return True


def _open_part(mw: Any, scope: Optional[str], cid: str) -> bool:
    from src.ui import screen_groups
    me = getattr(mw, "manuscript_editor", None)
    tree = getattr(me, "manuscript_tree", None)
    if tree is None:
        return False
    if not tree.open_chapter(scope, cid):
        return False
    screen_groups.show(mw, me)
    return True


# ── The one window ─────────────────────────────────────────────────────

def window_of(mw: Any, make: bool = False) -> Optional[BesideWindow]:
    win = getattr(mw, ATTR, None)
    if win is not None and not _alive(win):
        win = None
    if win is None and make:
        win = BesideWindow(mw)
        try:
            setattr(mw, ATTR, win)
            from src.ui.kept import kept         # round 299: never a bare lambda here
            win.destroyed.connect(kept(win, lambda *_a, m=mw: _forget(m)))
        except Exception:
            pass
    return win


def _forget(mw: Any) -> None:
    try:
        setattr(mw, ATTR, None)
    except Exception:
        pass


def show_part(mw: Any, scope: Any, cid: str) -> Optional[BesideWindow]:
    """Show a part of any subproject (the open one too) beside."""
    if getattr(mw, "current_project", None) is None:
        return None
    win = window_of(mw, make=True)
    win.show_part(scope, cid)
    return win


def show_plot(mw: Any, scope: Any, item: Optional[Tuple[str, str]] = None) -> Optional[BesideWindow]:
    """Show a subproject's plot beside (at ``item``, (kind, id), if given)."""
    if getattr(mw, "current_project", None) is None:
        return None
    win = window_of(mw, make=True)
    win.show_plot(scope, item)
    return win


def saved(mw: Any) -> None:
    """The main window's call line after a save: what is shown is current."""
    win = window_of(mw)
    if win is not None and win.isVisible():
        win._safe(win.redraw)


def close_for(mw: Any) -> None:
    """The main window's call line when a project is loaded: Beside closes
    with the project it showed."""
    win = window_of(mw)
    if win is not None:
        try:
            win.close()
        except Exception:
            pass


# ── The sidebar's menus (call lines in manuscript_tree) ────────────────

def _main_window_of(tree_or_me: Any) -> Any:
    me = getattr(tree_or_me, "me", tree_or_me)
    from src.ui import project_title
    return project_title.main_window_of(me)


def add_to_row_menu(tree: Any, menu: Any, scope: Any, actions: dict) -> None:
    """A subproject's right-click ▸ **Show its plot beside** (with more than
    one subproject)."""
    try:
        project = tree.me.project
        if not several(project):
            return
        mw = _main_window_of(tree)
        if mw is None:
            return
        a = menu.addAction(sw.BESIDE_SHOW_PLOT)
        a.setData("own words")
        a.setToolTip(sw.BESIDE_SHOW_TIP)
        actions[a] = lambda s=scope: show_plot(mw, s)
    except Exception as e:
        print(f"[beside] row menu: {e}")


def add_to_chapter_menu(me: Any, menu: Any) -> None:
    """**Show beside** at the top of a part's right-click (the open
    subproject's parts; with more than one subproject)."""
    try:
        project = getattr(me, "project", None)
        if not several(project):
            return
        tree = getattr(me, "manuscript_tree", None)
        target = getattr(tree, "_menu_target", None) if tree is not None else None
        if target is not None:
            scope, cid = target
        else:
            item = me.chapter_list.currentItem()
            if item is None:
                return
            scope, cid = project.active_subproject_id, item.data(Qt.ItemDataRole.UserRole)
        mw = _main_window_of(me)
        if mw is None or not cid:
            return
        from PyQt6.QtGui import QAction
        act = QAction(sw.BESIDE_SHOW, menu)
        act.setData("own words")
        act.setToolTip(sw.BESIDE_SHOW_TIP)
        act.triggered.connect(lambda _c=False, s=scope, c=cid: show_part(mw, s, c))
        first = menu.actions()[0] if menu.actions() else None
        if first is None:
            menu.addAction(act)
        else:
            menu.insertAction(first, act)
            menu.insertSeparator(first)
    except Exception as e:
        print(f"[beside] chapter menu: {e}")


def other_part_menu(tree: Any, scope: Any, cid: str, global_pos: Any, choose: Any = None) -> bool:
    """A part of a subproject that is not the open one: a short menu first,
    **Show beside** (nothing switches) and **Open it and show every
    entry…** (the part's full menu, as before). True when shown here.
    ``choose``: a stand-in for tests (the menu → the action chosen)."""
    project = tree._project()
    if not several(project) or _key(scope) == _open_key(project):
        return False
    mw = _main_window_of(tree)
    if mw is None:
        return False
    from PyQt6.QtWidgets import QMenu
    menu = QMenu(tree)
    show = menu.addAction(sw.BESIDE_SHOW)
    show.setToolTip(sw.BESIDE_SHOW_TIP)
    menu.addSeparator()
    full = menu.addAction(sw.BESIDE_OPEN_FULL)
    for a in (show, full):
        a.setData("own words")
    from src.ui import prose_levels                       # PC.3: Prose Profile of this part
    prose = prose_levels.add_to_short_menu(menu, tree, scope, cid)
    menu.setToolTipsVisible(True)
    chosen = choose(menu) if choose is not None else menu.exec(global_pos)
    if chosen is show:
        show_part(mw, scope, cid)
    elif prose is not None and chosen is prose:
        prose_levels.open_part(tree, scope, cid)
    elif chosen is full:
        tree.chapter_menu(scope, cid, global_pos, full=True)
    menu.deleteLater()
    return True
