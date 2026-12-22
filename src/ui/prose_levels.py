"""Prose Profile at every level, on screen (PC.1, PC.2).

**PC.1** gives the page's "Against your voice" column its true whole: the
open subproject, every part counted (a part not opened this session is
read from its file, no part is cut off), measured part by part in the
background by ``src/ai/prose_scope.py``. The column's heading is "Your
whole manuscript" in a project with one manuscript, as before, and "This
subproject" in a project with more than one (``change_words``).

**PC.2** gives the page its choice of scope and its drill-down
(points_of_change.md, (A)):

* **Measuring ▾** at the head of the "Project and scope" card: The part
  open in Write (first: today's page, exactly), The whole project, each
  subproject (with its kind), and under each its parts. ``show(widget,
  scope)`` is the one way in, for PC.3 and anyone else.
* **The breadcrumb** under the four figures: project › subproject › part,
  each step a link to that level.
* **By subproject / By part**: a small table at the project and
  subproject levels (name, kind, length in words or minutes, sentence
  length, dialogue, readability); a click on a row measures that row.
* **The page follows the scope:** the four figures, the radar and the
  "This chapter" panel show the scope's figures; "Against your voice"
  sets a part beside its subproject and a subproject beside the whole
  project; the notes card reads a part's text (open in Write or not) and,
  above a part, says "Pick a part to see its notes".
* **While a run goes:** "Measured 12 of 40 parts…" and **Stop**; the
  figures so far are marked "so far" until the last part of the scope is
  in.
* **Kept:** the scope last chosen, in the app's settings (``prose/scope``,
  with the project it was chosen in), never in the project. A scope that
  is gone falls back to the part open in Write.

Nothing in a project changes. No model. The run is ``prose_scope.run``:
in the background, one at a time, stopped by a new choice, by Stop, by
another project opened (``prose_scope.let_go``) and by the screen's being
hidden for ``HIDDEN_MS`` (PC.4).
"""

from __future__ import annotations

import dataclasses
import html
from typing import Any, Dict, List, Optional, Tuple

from PyQt6.QtCore import QEvent, QObject, QSettings, Qt, QTimer
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLabel, QPushButton,
    QSizePolicy, QTableWidget, QTableWidgetItem, QWidget,
)

from src.ui import change_words, theme

OPEN = "open"                               # the part open in Write (today's page)
SETTINGS_KEY = "prose/scope"
SETTINGS_OF = "prose/scope_of"              # the project the kept scope was chosen in
TABLE_ROWS = 6                              # rows shown before the table scrolls
HIDDEN_MS = 30_000                          # the screen hidden this long: its run is stopped (PC.4)


def _c(token: str) -> str:
    return theme.color(token)


# ── PC.1: the whole beside the open part ───────────────────────────────

def whole_heading(project: Any) -> str:
    """The column's heading: the words for the whole beside the open part."""
    if project is not None and getattr(project, "subprojects", None):
        return change_words.THIS_SUBPROJECT
    return change_words.WHOLE_MANUSCRIPT


def live_texts(window: Any) -> Dict[str, str]:
    """The part open in Write, as it is in its editor (typed, not saved)."""
    me = getattr(window, "manuscript_editor", None)
    ce = getattr(me, "current_chapter_editor", None)
    chapter = getattr(ce, "chapter", None)
    if chapter is None or getattr(ce, "editor", None) is None:
        return {}
    try:
        return {chapter.id: ce.editor.toPlainText()}
    except RuntimeError:                            # the editor has gone
        return {}


def whole_beside(page: Any, project: Any) -> Any:
    """Measure the open subproject as a whole for ``page`` (a
    ``prose_profile_page.Page``): its ``book_rows`` are filled when every
    part is in, and only while ``project`` is still the one open. Returns the
    task (``page._book_job``)."""
    from src.ai import prose_scope
    window = page.w.window()
    sub = prose_scope.open_sub(project)
    scope = prose_scope.Scope.of_sub(sub)
    live = live_texts(window)
    first = (sub, next(iter(live))) if live else None

    def still() -> bool:
        return (getattr(page.w.window(), "current_project", None) is project
                and page._book_of is project and prose_scope.open_sub(project) == sub)

    def done(result: Any) -> None:
        page._book_job = None
        if not still():
            return                                  # another project or subproject meanwhile
        snap = getattr(result, "snapshot", None)
        page.book_rows = {r.label: r.value for r in (getattr(snap, "rows", None) or [])}
        page._show_voice()

    # ``still`` is asked in ``done`` (not by the run), so the page always
    # learns that its run has ended.
    return prose_scope.run(project, scope, None, done, owner=page.w, live=live, first=first)


# ── PC.2: scopes as text (the combo's data, the links, the settings) ───

def encode(scope: Any) -> str:
    from src.ai import prose_scope as ps
    if scope == OPEN or scope is None:
        return OPEN
    if scope.level == ps.PROJECT:
        return "project"
    if scope.level == ps.SUB:
        return f"sub:{scope.sub}"
    return f"part:{scope.sub}:{scope.chapter}"


def decode(code: str) -> Any:
    from src.ai import prose_scope as ps
    code = code or OPEN
    if code == "project":
        return ps.Scope.whole()
    if code.startswith("sub:"):
        return ps.Scope(ps.SUB, code[4:])
    if code.startswith("part:"):
        rest = code[5:]
        sub, _, cid = rest.partition(":")
        if sub and cid:
            return ps.Scope(ps.PART, sub, cid)
    return OPEN


def exists(project: Any, scope: Any) -> bool:
    """The scope is still in ``project`` (a subproject or part not deleted)."""
    from src.ai import prose_scope as ps
    if scope == OPEN:
        return True
    if project is None:
        return False
    if scope.level == ps.PROJECT:
        return True
    if scope.sub not in ps.subs(project):
        return False
    return scope.level == ps.SUB or bool(ps.parts(project, scope))


def _settings() -> QSettings:
    return QSettings("WritingAid", "WritingAid")


def kept(project: Any) -> Any:
    """The scope last chosen in this project, if it is still there; else the
    part open in Write."""
    try:
        s = _settings()
        if str(s.value(SETTINGS_OF, "") or "") != (getattr(project, "project_path", "") or ""):
            return OPEN
        scope = decode(str(s.value(SETTINGS_KEY, OPEN) or OPEN))
    except Exception:
        return OPEN
    return scope if exists(project, scope) else OPEN


def keep(project: Any, scope: Any) -> None:
    try:
        s = _settings()
        s.setValue(SETTINGS_KEY, encode(scope))
        s.setValue(SETTINGS_OF, getattr(project, "project_path", "") or "")
    except Exception as e:
        print(f"[prose levels] {e}")


# ── The figures of a row ───────────────────────────────────────────────

def _row_value(snap: Any, label_: str) -> str:
    for r in getattr(snap, "rows", None) or []:
        if r.label == label_ or (label_ == "Dialogue" and r.label == "In quotation marks"):
            return r.value
    return "—"


def length_of(snap: Any) -> str:
    """Words, or minutes for a timed kind (a video series, a podcast)."""
    if snap is None:
        return "—"
    minutes = (snap.counts or {}).get("minutes")
    if minutes is not None:
        from src.data.runtime import fmt_minutes
        return fmt_minutes(minutes)
    return f"{snap.words:,} words"


# ── The levels on the page ─────────────────────────────────────────────

class Levels(QObject):
    """Measuring ▾, the breadcrumb, the table and the quiet line; held as
    ``widget.levels``."""

    def __init__(self, widget: Any, page: Any):
        super().__init__(widget)
        self.w, self.page = widget, page
        self.scope: Any = OPEN
        self.result: Any = None
        self.project: Any = None              # the project the combo and scope are of
        self._filling = False
        self._rows: List[Any] = []            # the table's scopes, by row
        self.went = 0                         # how many times ``go`` has run (PC.3)
        # PC.4: the screen hidden for long stops its run (shown again, it
        # measures again, and what was measured is found in the store).
        self.away = QTimer(self)
        self.away.setSingleShot(True)
        self.away.setInterval(HIDDEN_MS)
        self.away.timeout.connect(self.hidden_long)
        widget.installEventFilter(self)

        # Measuring ▾, at the head of the "Project and scope" card.
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        lead = QLabel(change_words.MEASURING)
        lead.setStyleSheet(f"color: {_c('text-soft')};")
        h.addWidget(lead)
        self.combo = QComboBox()
        self.combo.setObjectName("proseMeasuring")
        self.combo.setToolTip(change_words.MEASURING_TIP)
        self.combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.combo.setMinimumContentsLength(14)            # a long name is cut short, not wide
        self.combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.combo.activated.connect(self._chosen)
        h.addWidget(self.combo, 1)
        self.choice_row = row

        # By subproject / By part, the quiet line and Stop.
        self.table_head = QLabel("")
        self.table_head.setProperty("subheading", True)
        self.table = QTableWidget(0, 0)
        self.table.setObjectName("proseLevelsTable")
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.table.verticalHeader().setVisible(False)
        self.table.setWordWrap(False)
        self.table.setToolTip(change_words.TABLE_TIP)
        self.table.cellClicked.connect(self._row_chosen)
        quiet_row = QWidget()
        q = QHBoxLayout(quiet_row)
        q.setContentsMargins(0, 0, 0, 0)
        q.setSpacing(8)
        self.quiet = QLabel("")
        self.quiet.setWordWrap(True)
        self.quiet.setStyleSheet(f"color: {_c('text-soft')};")
        q.addWidget(self.quiet, 1)
        self.stop_btn = QPushButton(change_words.STOP)
        self.stop_btn.setToolTip(change_words.STOP_TIP)
        self.stop_btn.clicked.connect(self.stop)
        q.addWidget(self.stop_btn)
        self.quiet_row = quiet_row
        for part in (self.table_head, self.table, self.quiet_row):
            part.setVisible(False)

        # The breadcrumb, under the four figures.
        self.crumb = QLabel("")
        self.crumb.setObjectName("proseCrumb")
        self.crumb.setTextFormat(Qt.TextFormat.RichText)
        self.crumb.setWordWrap(True)
        self.crumb.linkActivated.connect(self._crumb)

    def eventFilter(self, obj: Any, event: Any) -> bool:
        try:
            kind = event.type()
            if kind == QEvent.Type.Hide:
                self.away.start()
            elif kind == QEvent.Type.Show:
                self.away.stop()
        except Exception as e:                       # never an error inside Qt
            print(f"[prose levels] {e}")
        return False

    def hidden_long(self) -> None:
        """The screen has been hidden for ``HIDDEN_MS``: the run is let go."""
        from src.ai import prose_scope
        try:
            if self.w.isVisible() or not prose_scope.running():
                return
        except RuntimeError:                         # the page has gone
            return
        prose_scope.stop()

    # ── Where it sits ────────────────────────────────────────────────
    def place(self) -> None:
        card = getattr(self.page, "scope_card", None)
        if card is not None:
            lay = card.layout()
            lay.insertWidget(1, self.choice_row)            # under the card's title
            lay.insertWidget(2, self.table_head)
            lay.insertWidget(3, self.table)
            lay.insertWidget(4, self.quiet_row)
        tiles = getattr(self.page, "tiles", None)
        layout = getattr(self.w, "content_layout", None)
        if tiles is not None and layout is not None:
            for i in range(layout.count()):
                if layout.itemAt(i).widget() is tiles:
                    layout.insertWidget(i + 1, self.crumb)
                    break

    # ── The project and the choices ──────────────────────────────────
    def window_project(self) -> Any:
        try:
            return getattr(self.w.window(), "current_project", None)
        except RuntimeError:
            return None

    def sync(self) -> None:
        """Follow the open project: another one starts at its kept scope; the
        choices are filled again."""
        project = self.window_project()
        if project is not self.project:
            from src.ai import prose_scope
            if self.project is not None:
                prose_scope.stop()
            self.project, self.result = project, None
            self.scope = kept(project) if project is not None else OPEN
        elif not exists(project, self.scope):
            self.scope = OPEN
        self.fill()

    def entries(self) -> List[Tuple[str, str]]:
        """(words shown, scope code) for Measuring ▾, in order."""
        from src.ai import prose_scope as ps
        from src.models import project_kind as pk
        out = [(change_words.OPEN_PART, OPEN)]
        project = self.project
        if project is None:
            return out
        out.append((change_words.WHOLE_PROJECT, "project"))
        for k in ps.subs(project):
            try:
                kind = pk.label(pk.kind_of(project, ps.ms_scope(k)))
            except Exception:
                kind = ""
            name = ps.label(project, ps.Scope(ps.SUB, k))
            out.append((f"{name} · {kind}" if kind else name, f"sub:{k}"))
            for c in ps.chapters_of(project, k):
                out.append((change_words.INDENT + ps.part_title(project, k, c),
                            f"part:{k}:{getattr(c, 'id', '')}"))
        return out

    def fill(self) -> None:
        self._filling = True
        try:
            self.combo.clear()
            for text, code in self.entries():
                self.combo.addItem(text, code)
                self.combo.setItemData(self.combo.count() - 1, text.strip(),
                                       Qt.ItemDataRole.ToolTipRole)
            self._select()
        finally:
            self._filling = False
        self.draw_crumb()

    def _select(self) -> None:
        code = encode(self.scope)
        i = self.combo.findData(code)
        was = self.combo.blockSignals(True)
        self.combo.setCurrentIndex(max(0, i))
        self.combo.blockSignals(was)

    def _chosen(self, index: int) -> None:
        if self._filling:
            return
        self.go(decode(str(self.combo.itemData(index) or OPEN)))

    # ── Going to a scope ─────────────────────────────────────────────
    def go(self, scope: Any) -> None:
        """Show ``scope`` (``OPEN``: today's page for the part open in Write)."""
        from src.ai import prose_scope as ps
        self.went += 1
        if self.project is not self.window_project():
            self.sync()
        project = self.project
        if not exists(project, scope):
            scope = OPEN
        changed = encode(scope) != encode(self.scope)
        self.scope = scope
        keep(project, scope)
        self._select()
        self.draw_crumb()
        if scope == OPEN:
            self.stop(quiet=True)
            self.result = None
            for part in (self.table_head, self.table, self.quiet_row):
                part.setVisible(False)
            panel = getattr(self.w, "chapter_panel", None)
            if panel is not None:
                panel.refresh()                              # today's page, exactly
            return
        if changed:
            self.result = None
        if project is None:
            return
        if scope.level == ps.PART:
            run_scope, first = ps.Scope.of_sub(scope.sub), (scope.sub, scope.chapter)
        elif scope.level == ps.SUB:
            run_scope, first = ps.Scope.whole(), scope.sub
        else:
            run_scope, first = ps.Scope.whole(), None
        asked = encode(scope)

        def still() -> bool:
            return self.window_project() is project and encode(self.scope) == asked

        self.draw()
        ps.run(project, run_scope, self._landed, self._landed, owner=self.w,
               live=live_texts(self.w.window()), first=first, still=still)
        self.draw_quiet()

    def _landed(self, result: Any) -> None:
        if result is not None:
            self.result = result
        self.draw()

    def stop(self, *_args: Any, quiet: bool = False) -> None:
        from src.ai import prose_scope
        prose_scope.stop()
        if not quiet:
            self.draw_quiet(stopped=True)

    # ── Drawing ──────────────────────────────────────────────────────
    def figures(self) -> Tuple[Any, Any, bool, str]:
        """(the scope's snapshot, what it is set beside, whether the scope's
        figures are still partial, the name of what it is set beside)."""
        from src.ai import prose_scope as ps
        res, scope, project = self.result, self.scope, self.project
        if res is None or scope == OPEN:
            return None, None, True, ""
        if scope.level == ps.PART:
            snap = res.parts.get((scope.sub, scope.chapter))
            beside = res.snapshot if res.complete else None
            return snap, beside, snap is None, ps.label(project, ps.Scope(ps.SUB, scope.sub))
        if scope.level == ps.SUB:
            snap = res.subs.get(scope.sub)
            todo = len(ps.chapters_of(project, scope.sub))
            have = sum(1 for k, _c in res.parts if k == scope.sub) + \
                sum(1 for k, _c, _t in res.unread if k == scope.sub)
            beside = res.snapshot if res.complete else None
            return snap, beside, have < todo, change_words.WHOLE_PROJECT
        return res.snapshot, None, not res.complete, ""

    def draw(self) -> None:
        from src.ai import prose_scope as ps
        from src.ui import prose_radar
        if self.scope == OPEN:
            return
        page, project = self.page, self.project
        name = ps.label(project, self.scope)
        snap, beside, partial, beside_name = self.figures()
        if snap is not None:
            snap = dataclasses.replace(snap, chapter_title=name)
        page.snapshot = snap
        items = prose_radar.measures(snap) if snap is not None else []
        page.radar.set_measures(items)
        page.meters.set_measures(items)
        page.meters.setVisible(False)
        page.refresh_tiles()
        if snap is None:
            page.t_measured.figure.setText(change_words.MEASURING_NOW)
            page.t_measured.note.setText(name)
        elif partial:
            page.t_measured.note.setText(f"{name} {change_words.SO_FAR}")
        panel = getattr(self.w, "chapter_panel", None)
        if panel is not None:
            panel.title.setText(html.escape(name) + (f" {change_words.SO_FAR}" if partial else ""))
            panel.body.setText(panel._html(snap) if snap is not None else
                               f"<span style='color:{_c('text-soft')}'>"
                               f"{html.escape(change_words.MEASURING_NOW)}</span>")
        self.draw_notes()
        self.draw_voice(snap, beside, name, beside_name)
        self.draw_table()
        self.draw_quiet()

    def draw_notes(self) -> None:
        from src.ai import prose_scope as ps
        page, scope, project = self.page, self.scope, self.project
        soft = _c("text-soft")
        if scope.level != ps.PART:
            page.notes.setText(f"<span style='color:{soft}'>"
                               f"{html.escape(change_words.PICK_A_PART)}</span>")
            return
        found = ps.parts(project, scope)
        text = None
        if found:
            k, chapter = found[0]
            live = live_texts(self.w.window())
            text = live.get(scope.chapter)
            if text is None:
                text = ps.text_of(project, k, chapter)
        if text is None:
            page.notes.setText(f"<span style='color:{soft}'>"
                               f"{html.escape(change_words.COULD_NOT_READ_PART)}</span>")
            return
        page._notes(text, chapter_id=scope.chapter)

    def draw_voice(self, snap: Any, beside: Any, name: str, beside_name: str) -> None:
        from src.ai import prose_scope as ps
        page = self.page
        soft = _c("text-soft")
        if self.scope.level == ps.PROJECT:
            page.voice_card_body.setText(f"<span style='color:{soft}'>"
                                         f"{html.escape(change_words.VOICE_AT_PROJECT)}</span>")
            page._refit(page.voice_card_body)
            return
        if snap is None or not snap.rows:
            page.voice_card_body.setText(f"<span style='color:{soft}'>"
                                         f"{html.escape(change_words.MEASURING_NOW)}</span>")
            return
        whole = {r.label: r.value for r in (getattr(beside, "rows", None) or [])}
        rows = []
        for r in snap.rows:
            rows.append(f"<tr><td style='padding:3px 10px 3px 0; color:{soft}'>"
                        f"{html.escape(r.label)}</td><td style='padding:3px 10px;'>"
                        f"{html.escape(r.value)}</td><td style='padding:3px 0 3px 10px;"
                        f" color:{soft}'>{html.escape(whole.get(r.label, '…'))}</td></tr>")
        page.voice_card_body.setText(
            f"<table><tr><td></td><td style='padding:0 10px; color:{soft}'>"
            f"{html.escape(name)}</td><td style='padding:0 0 0 10px; color:{soft}'>"
            f"{html.escape(beside_name)}</td></tr>" + "".join(rows) + "</table>"
            f"<p style='color:{soft}'>{html.escape(change_words.VOICE_NOTE)}</p>")
        page._refit(page.voice_card_body)

    def draw_table(self) -> None:
        from src.ai import prose_scope as ps
        from src.models import project_kind as pk
        scope, project, res = self.scope, self.project, self.result
        show = scope != OPEN and scope.level in (ps.PROJECT, ps.SUB) and project is not None
        for part in (self.table_head, self.table):
            part.setVisible(show)
        if not show:
            return
        at_project = scope.level == ps.PROJECT
        heads = ([change_words.COL_NAME, change_words.COL_KIND] if at_project
                 else [change_words.COL_NAME]) + [change_words.COL_LENGTH,
                                                   change_words.COL_SENTENCE,
                                                   change_words.COL_DIALOGUE,
                                                   change_words.COL_READABILITY]
        self.table_head.setText(change_words.BY_SUB if at_project else change_words.BY_PART)
        unread = {(k, cid) for k, cid, _t in (getattr(res, "unread", None) or [])}
        lines: List[Tuple[Any, List[str]]] = []
        if at_project:
            for k in ps.subs(project):
                snap = (getattr(res, "subs", None) or {}).get(k)
                try:
                    kind = pk.label(pk.kind_of(project, ps.ms_scope(k)))
                except Exception:
                    kind = ""
                lines.append((ps.Scope(ps.SUB, k),
                              [ps.label(project, ps.Scope(ps.SUB, k)), kind.upper()]
                              + self._figs(snap)))
        else:
            for c in ps.chapters_of(project, scope.sub):
                cid = getattr(c, "id", "")
                snap = (getattr(res, "parts", None) or {}).get((scope.sub, cid))
                figs = ([change_words.COULD_NOT_READ, "", "", ""]
                        if (scope.sub, cid) in unread else self._figs(snap))
                lines.append((ps.Scope(ps.PART, scope.sub, cid),
                              [ps.part_title(project, scope.sub, c)] + figs))
        self._rows = [s for s, _w in lines]
        t = self.table
        t.setColumnCount(len(heads))
        t.setHorizontalHeaderLabels(heads)
        t.setRowCount(len(lines))
        for r, (_s, words) in enumerate(lines):
            for col, w in enumerate(words):
                item = QTableWidgetItem(w)
                item.setToolTip(w)
                if col > 0:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight
                                          | Qt.AlignmentFlag.AlignVCenter)
                t.setItem(r, col, item)
        hh = t.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, len(heads)):
            hh.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        rows_h = t.verticalHeader().defaultSectionSize()
        t.setFixedHeight(hh.sizeHint().height() + rows_h * min(max(1, len(lines)), TABLE_ROWS)
                         + 2 * t.frameWidth())

    @staticmethod
    def _figs(snap: Any) -> List[str]:
        if snap is None:
            return ["…", "…", "…", "…"]
        return [length_of(snap), _row_value(snap, "Sentence length"),
                _row_value(snap, "Dialogue"), _row_value(snap, "Readability")]

    def draw_quiet(self, stopped: bool = False) -> None:
        from src.ai import prose_scope
        res = self.result
        if self.scope == OPEN:
            self.quiet_row.setVisible(False)
            return
        running = prose_scope.running()
        words = []
        if res is not None and not res.complete:
            words.append(change_words.measured(res.done, res.total))
        elif res is None and running:
            words.append(change_words.MEASURING_NOW)
        if stopped and res is not None and not res.complete:
            words = [change_words.stopped(res.done, res.total)]
        if res is not None and res.unread:
            words.append(change_words.unread(len(res.unread)))
        self.quiet.setText(" · ".join(words))
        self.stop_btn.setVisible(running and not stopped)
        self.quiet_row.setVisible(bool(words))

    def draw_crumb(self) -> None:
        from src.ai import prose_scope as ps
        project = self.project
        if project is None:
            self.crumb.setVisible(False)
            return
        scope = self.scope
        if scope == OPEN:                                 # the part open in Write
            me = getattr(self.w.window(), "manuscript_editor", None)
            chapter = getattr(getattr(me, "current_chapter_editor", None), "chapter", None)
            sub = ps.open_sub(project)
            scope = (ps.Scope(ps.PART, sub, chapter.id) if chapter is not None
                     else ps.Scope(ps.SUB, sub))
        steps = [("project", ps.label(project, ps.Scope.whole()))]
        if scope.level in (ps.SUB, ps.PART):
            steps.append((f"sub:{scope.sub}", ps.label(project, ps.Scope(ps.SUB, scope.sub))))
        if scope.level == ps.PART:
            steps.append((encode(scope), ps.label(project, scope)))
        here = encode(self.scope) if self.scope != OPEN else None
        bits = []
        for code, name in steps:
            if code == here:
                bits.append(f"<b>{html.escape(name)}</b>")
            else:
                bits.append(f"<a href='{html.escape(code)}' style='color:{_c('text-soft')};"
                            f" text-decoration:none'>{html.escape(name)}</a>")
        self.crumb.setText(f" <span style='color:{_c('text-soft')}'>›</span> ".join(bits))
        self.crumb.setToolTip(change_words.CRUMB_TIP)
        self.crumb.setVisible(True)

    # ── Clicks ───────────────────────────────────────────────────────
    def _crumb(self, href: str) -> None:
        try:
            self.go(decode(href))
        except Exception as e:                       # never out of a slot
            print(f"[prose levels] {e}")

    def _row_chosen(self, row: int, _col: int = 0) -> None:
        try:
            if 0 <= row < len(self._rows):
                self.go(self._rows[row])
        except Exception as e:
            print(f"[prose levels] {e}")


# ── The ways in ────────────────────────────────────────────────────────

def install(widget: Any, page: Any) -> Optional[Levels]:
    """Build Measuring ▾ and the rest on the Prose Profile page (one call
    line in ``prose_profile_page.build``)."""
    if getattr(widget, "levels", None) is not None:
        return widget.levels
    try:
        levels = Levels(widget, page)
        levels.place()
        widget.levels = levels
        return levels
    except Exception as e:                           # the page stays as it was
        print(f"[prose levels] {e}")
        return None


def elsewhere(widget: Any) -> bool:
    """The "This chapter" panel asks before it draws the open part: True when
    the page is at another scope (which is then measured again)."""
    levels = getattr(widget, "levels", None)
    if levels is None:
        return False
    try:
        levels.sync()
        if levels.scope == OPEN:
            levels.draw_quiet()
            return False
        levels.go(levels.scope)
        return True
    except Exception as e:
        print(f"[prose levels] {e}")
        return False


def show(widget: Any, scope: Any) -> bool:
    """The one way to open Prose Profile at a scope (``OPEN``, or a
    ``prose_scope.Scope``). Returns whether the page has levels."""
    levels = getattr(widget, "levels", None)
    if levels is None:
        return False
    levels.sync()
    levels.go(scope)
    return True


# ── PC.3: the ways in that start at the right level ────────────────────

PROSE_ROW = "prose_profile"            # the project's row (E.13), its tab's key
SUB_ROW = "prose_profile_sub"          # the row under the open subproject (PC.3)


def open_at(window: Any, scope: Any) -> bool:
    """Show Prose Profile at ``scope``: the scope is set first, so the
    screen's showing measures it (and nothing else). Nothing is switched:
    not the open part, not the open subproject."""
    w = getattr(window, "prose_profile_widget", None)
    levels = getattr(w, "levels", None)
    if levels is None:
        return False
    levels.sync()
    if not exists(levels.project, scope):
        scope = OPEN
    levels.scope = scope
    keep(levels.project, scope)
    levels._select()
    went = levels.went
    from src.ui import screen_groups
    screen_groups.show(window, w)
    if levels.went == went:                # it was already shown: nothing asked it to measure
        levels.go(scope)
    return True


def from_row(window: Any, key: str) -> bool:
    """A click on the project's Prose Profile row (the whole project) or on
    the row under the open subproject (that subproject as a whole). False
    for any other row."""
    from src.ai import prose_scope as ps
    if key not in (PROSE_ROW, SUB_ROW):
        return False
    project = getattr(window, "current_project", None)
    scope = ps.Scope.whole() if key == PROSE_ROW or project is None \
        else ps.Scope.of_sub(ps.open_sub(project))
    return open_at(window, scope)


def sub_row(tops: List[Any]) -> Any:
    """The row under the open subproject: the Prose Profile tab's own words
    and icon (read from the project's row), its own key and tooltip."""
    row = next((r for r in tops if r.key == PROSE_ROW), None)
    if row is None or row.out:             # in its own window: its project row says so
        return None
    from src.ui.screen_rows import Row
    return Row(SUB_ROW, row.text, row.icon, change_words.SUB_ROW_TIP, False)


def part_words(project: Any, scope: Optional[str]) -> str:
    """"Prose Profile of this episode": the part's word in its own kind."""
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, scope):
            word = pk.word(project, "chapter")
    except Exception:
        word = "part"
    return change_words.OF_THIS_PART.format(word=word)


def _window_of(tree: Any) -> Any:
    try:
        from src.ui import beside_window
        return beside_window._main_window_of(tree)
    except Exception:
        return None


def add_to_chapter_menu(tree: Any, menu: Any) -> Any:
    """A part's right-click ▸ Prose Profile of this part (the call in
    ``manuscript_tree.add_move_menu``)."""
    try:
        project = tree._project()
        target = getattr(tree, "_menu_target", None)
        window = _window_of(tree)
        if project is None or target is None or window is None:
            return None
        scope, cid = target[0] or None, target[1]
        act = menu.addAction(part_words(project, scope))
        act.setData("own words")                   # its own words: not relabelled
        act.setToolTip(change_words.OF_THIS_PART_TIP)
        from src.ai import prose_scope as ps
        act.triggered.connect(
            lambda _=False, s=scope, c=cid: open_at(window, ps.Scope.of_part(s, c)))
        return act
    except Exception as e:                         # the menu still opens
        print(f"[prose levels] no Prose Profile entry: {e}")
        return None


def add_to_short_menu(menu: Any, tree: Any, scope: Optional[str], cid: str) -> Any:
    """The same entry in the short menu of a part of a subproject that is not
    open (J.9's): nothing is switched. Returns the action, or None."""
    try:
        project = tree._project()
        if project is None:
            return None
        act = menu.addAction(part_words(project, scope))
        act.setData("own words")
        act.setToolTip(change_words.OF_THIS_PART_TIP)
        return act
    except Exception as e:
        print(f"[prose levels] {e}")
        return None


def open_part(tree: Any, scope: Optional[str], cid: str) -> bool:
    from src.ai import prose_scope as ps
    window = _window_of(tree)
    return window is not None and open_at(window, ps.Scope.of_part(scope, cid))
