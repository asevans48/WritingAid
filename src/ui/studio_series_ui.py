"""The offer of a video series and its preview (piece B.6;
subproject_studios.md, *A video series from today's Studio*).

The writer, 12 Dec: **offer one video series.** B.5 built the making
(``src/data/studio_series.py``); this is what the writer sees.

* **The line.** At the top of the Studio, above both views (B.3's quiet
  line, ``sw.own_line``), when the Studio showing is the shared one, the
  shared Studio has cards that could move (``studio_series.anything``) and
  the offer is not hidden: "These cards can become a video series of their
  own. **Make a video series…** · **Not now**". Only one quiet line shows
  at a time: this one first, B.3's after it is taken or hidden. Narrow, the
  sentence goes before the line wraps ("Make a video series…" stays whole).
* **Not now** hides the line for this project: ``"offer": {"hidden":
  true}`` in ``studios.json``, through the store's ``change`` (an unsaved
  project, or a file that cannot be written: hidden until the app closes).
* **The entry.** "Make a video series from these cards…" under **More ▾**
  (the Studio view) and the Board view's **+**, whenever the line could
  show, hidden line or not.
* **The box** (``SeriesBox``): the name, offered and checked as J.2's
  new-subproject box; a list with ticks, each subproject a heading and each
  part with cards under it, then the cards tied to no part; what stays
  where it is, not tickable; what will happen, from ``studio_series.plan``,
  redrawn as ticks change; **Make the video series** (the one coloured
  button) and **Cancel**.
* **Yes**: the Studio's waiting save flushed; the plan built from the ticks
  at that moment; ``studio_series.make``; the sidebar and the Studio
  redrawn; the project saved the window's normal way; "Made “…”: 12
  videos, 58 cards" on the status bar with **Undo** and **Open it**. The
  open subproject does not change by itself. A failure changes nothing and
  says why.
* **Undo** until the writer's next save (``forget``, from the save's
  call line, as a move's and an add's); a refused Undo says why in a box.

Nothing here writes a card, a chapter or the project file but through
B.5's ``make`` / ``undo`` and the window's own save.
"""

from __future__ import annotations

import html as _html
import json
import weakref
from typing import Any, Dict, List, Optional, Set, Tuple

from src.ui import studio_words as words
from src.ui.kind_words import kids

MAKE, NOT_NOW = "make", "not_now"               # the line's two links
FULL, SHORT = "series_offer_full", "series_offer_short"   # the line's two texts
ENTRY_NAME = "studioSeriesEntry"
_HIDDEN: List[Any] = []                         # weak refs: hidden for this session only


def _esc(text: str) -> str:
    return _html.escape(text or "", quote=False)


def _ss():
    from src.data import studio_series
    return studio_series


def _project(mw: Any) -> Any:
    return getattr(mw, "current_project", None)


def _sw(mw: Any) -> Any:
    from src.ui import studio_own_ui
    return studio_own_ui._sw(mw)                 # noqa: SLF001


def _part_word(project: Any, plural: bool = False, capital: bool = False) -> str:
    text = words.say(project, "chapters" if plural else "chapter")
    return text[:1].upper() + text[1:] if capital else text


# ── When the offer shows ───────────────────────────────────────────────

def _stored_hidden(project: Any) -> bool:
    """``"offer": {"hidden": true}`` in the studios file. Read only: a file
    that cannot be read is left for the store to deal with."""
    try:
        from src.data import studio_store
        p = studio_store.path(project)
        if p is None or not p.exists():
            return False
        data = json.loads(p.read_text(encoding="utf-8"))
        offer = data.get("offer") if isinstance(data, dict) else None
        return isinstance(offer, dict) and offer.get("hidden") is True
    except Exception:                            # noqa: BLE001 — unreadable: not hidden
        return False


def _hidden_now(project: Any) -> bool:
    _HIDDEN[:] = [r for r in _HIDDEN if r() is not None]
    return any(r() is project for r in _HIDDEN)


def hidden(project: Any) -> bool:
    """The writer said Not now for this project."""
    return project is not None and (_hidden_now(project) or _stored_hidden(project))


def shared_showing(project: Any) -> bool:
    """The Studio showing is the shared one (the first subproject's, or a
    subproject's that shares it)."""
    if project is None:
        return False
    try:
        from src.models import subproject_studios as sps
        from src.ui import studio_own_ui
        return sps.state(project, studio_own_ui.open_scope(project)) in (sps.FIRST, sps.SHARES)
    except Exception:                            # noqa: BLE001 — not a WriterProject
        return False


def offered(project: Any) -> bool:
    """The entry under More ▾ shows: the shared Studio is showing and has
    cards that could move."""
    return shared_showing(project) and _ss().anything(project)


def line_on(project: Any) -> bool:
    """The line shows: offered, and not hidden."""
    return offered(project) and not hidden(project)


def line_texts() -> Tuple[str, str]:
    """(the whole line, the line when narrow: the sentence gone)."""
    links = (f"<a href='{MAKE}'>{_esc(words.OFFER_MAKE)}</a> · "
             f"<a href='{NOT_NOW}'>{_esc(words.OFFER_NOT_NOW)}</a>")
    return f"{_esc(words.OFFER)} {links}", links


# ── The line, narrow: shorter words before it wraps ────────────────────

def _plain(rich: str) -> str:
    from PyQt6.QtGui import QTextDocument
    doc = QTextDocument()
    doc.setHtml(rich)
    return doc.toPlainText()


def _needs(line: Any, rich: str) -> int:
    m = line.contentsMargins()
    return (line.fontMetrics().horizontalAdvance(_plain(rich)) + m.left() + m.right()
            + 2 * max(0, line.margin()) + 12)


def pick(line: Any) -> None:
    """The whole line where it fits on one row, else the short one."""
    full, short = line.property(FULL), line.property(SHORT)
    if not full:
        return
    text = full if line.width() >= _needs(line, full) else short
    if line.text() != text:
        line.setText(text)


def _fitter(line: Any) -> None:
    if getattr(line, "_series_fit", None) is not None:
        return
    from PyQt6.QtCore import QEvent, QObject

    class _Fit(QObject):
        def eventFilter(self, obj, event):       # noqa: N802 — Qt's name
            try:
                if event.type() == QEvent.Type.Resize:
                    pick(obj)
            except Exception:                    # noqa: BLE001 — never escape a filter
                pass
            return False

    fit = _Fit(line)                             # goes with the line
    line.installEventFilter(fit)
    line._series_fit = fit
    line.setToolTip("")


def fill(sw: Any, line: Any, project: Any) -> bool:
    """Put the offer on the Studio's quiet line (True), or leave the line to
    B.3 (False). The entries under More ▾ and + follow too."""
    try:
        show_entries(sw, project)
        on = line_on(project)
    except Exception as e:                       # noqa: BLE001 — a line never breaks the screen
        print(f"[studio series] offer: {e}")
        on = False
    if not on:
        if line.property(FULL):
            line.setProperty(FULL, "")
            line.setProperty(SHORT, "")
            line.setToolTip("")
        return False
    full, short = line_texts()
    _fitter(line)
    line.setProperty(FULL, full)
    line.setProperty(SHORT, short)
    line.setToolTip(words.OFFER_NOT_NOW_TIP.format(entry=words.OFFER_ENTRY))
    line.setText(full)
    pick(line)
    line.setVisible(True)
    return True


# ── The entry under More ▾ and the Board's + ───────────────────────────

def _menus(sw: Any) -> List[Any]:
    out = []
    more = getattr(sw, "more_btn", None)
    if more is not None and more.menu() is not None:
        out.append(more.menu())
    from PyQt6.QtWidgets import QToolButton
    for b in kids(sw, QToolButton):
        if b.text().strip() == "+" and b.menu() is not None:
            out.append(b.menu())
            break
    return out


def entries(sw: Any) -> List[Any]:
    """The entry in each menu (made once, hidden)."""
    have = getattr(sw, "series_entries", None)
    if have is not None:
        return have
    have = []
    for menu in _menus(sw):
        menu.addSeparator()
        act = menu.addAction(words.OFFER_ENTRY)
        act.setObjectName(ENTRY_NAME)
        act.setVisible(False)
        act.triggered.connect(lambda _=False, s=sw: _from_menu(s))
        menu.setToolTipsVisible(True)
        have.append(act)
    sw.series_entries = have
    return have


def show_entries(sw: Any, project: Any) -> None:
    on = offered(project)
    tip = words.OFFER_ENTRY_TIP.format(chapter=_part_word(project)) if on else ""
    for act in entries(sw):
        act.setVisible(on)
        act.setToolTip(tip)


def _from_menu(sw: Any) -> None:
    mw = getattr(sw, "_series_mw", None)
    try:
        if mw is not None:
            offer(mw)
    except Exception as e:                       # never escape a slot
        print(f"[studio series] {e}")


# ── Not now ────────────────────────────────────────────────────────────

def not_now(mw: Any) -> bool:
    """Hide the line for this project. True when it was written beside the
    project (False: hidden until the app closes)."""
    project = _project(mw)
    if project is None:
        return False
    from src.data import studio_store

    def hide(data: Dict[str, Any]) -> None:
        offer_ = data.get("offer") if isinstance(data.get("offer"), dict) else {}
        offer_["hidden"] = True
        data["offer"] = offer_

    stored = studio_store.change(project, hide)
    if not _hidden_now(project):
        _HIDDEN.append(weakref.ref(project))
    _refresh(mw)
    return stored


def _refresh(mw: Any) -> None:
    from src.ui import studio_own_ui
    studio_own_ui.refresh(mw)


def on_link(mw: Any, href: str) -> None:
    try:
        if href == MAKE:
            offer(mw)
        elif href == NOT_NOW:
            not_now(mw)
    except Exception as e:                       # never escape a slot
        print(f"[studio series] {href}: {e}")


# ── The box ────────────────────────────────────────────────────────────

def name_problem(project: Any, name: str) -> str:
    """J.2's check: a name, not used already (case ignored)."""
    name = (name or "").strip()
    if not name:
        return words.SERIES_NAME_EMPTY
    used = {sp.name.lower() for sp in project.subprojects}
    used.add((project.get_main_manuscript().title or "").lower())
    if name.lower() in used:
        return words.SERIES_NAME_TAKEN.format(name=name)
    return ""


def part_label(project: Any, part: Any) -> str:
    title = (part.title or "").strip()
    if title:
        head = f"{part.number}. {title}"
    else:
        from src.models import project_kind as pk
        try:
            with pk.as_manuscript(project, part.scope):
                head = f"{pk.word(project, 'chapter', capital=True)} {part.number}"
        except Exception:                        # noqa: BLE001
            head = str(part.number)
    return words.SERIES_PART.format(part=head, what=words.part_what(len(part.cards),
                                                                    len(part.decks)))


_STAYS = {"part_video": words.STAYS_PART_VIDEO, "subproject_video": words.STAYS_SUBPROJECT_VIDEO,
          "project_video": words.STAYS_PROJECT_VIDEO, "in_series": words.STAYS_IN_SERIES}


def stays_line(project: Any, not_offered: List[Any]) -> Tuple[str, str]:
    """(what stays where it is, one sentence a reason; the tooltip naming
    each card and where it is)."""
    by: Dict[str, List[Any]] = {}
    for n in not_offered:
        by.setdefault(n.reason, []).append(n)
    chapters, chapter = _part_word(project, plural=True), _part_word(project)
    said = [words.stays(_STAYS[r], len(by[r]), chapters, chapter) for r in _STAYS if r in by]
    text = ". ".join(s[:1].upper() + s[1:] for s in said) + ("." if said else "")
    tips = []
    for n in not_offered:
        where = ""
        try:
            ch = project.find_chapter(n.chapter_id) if n.chapter_id else None
            if ch is not None:
                where = f"{ch.number}. {ch.title}".strip()
                if getattr(project, "subprojects", None):
                    where = words.IN_OTHER.format(name=project.scope_label(n.scope) or "",
                                                  part=where)
            elif n.scope is not None or n.reason == "subproject_video":
                where = project.scope_label(n.scope) or ""
        except Exception:                        # noqa: BLE001
            pass
        tips.append(f"{n.name or n.card_id}" + (f" ({where})" if where else ""))
    return text, "\n".join(tips)


def will_text(project: Any, plan: Any) -> str:
    """The paragraph of what will happen, from the plan (rich text)."""
    n = _ss().summary(plan)
    chapter, chapters = _part_word(project), _part_word(project, plural=True)
    if plan.empty():
        return _esc(words.WILL_NOTHING.format(chapter=chapter))
    name = _esc(plan.name)
    if n["videos"]:
        text = words.WILL_NEW.format(name=name, videos=words.videos_word(n["videos"]))
        named = words.WILL_NAMED_ONE if n["videos"] == 1 else words.WILL_NAMED
        text += _esc(named.format(chapter=chapter))
        moving = n["cards"] - n["loose"]
        if moving or n["decks"]:
            what = words.plain_cards_word(moving)
            if n["decks"]:
                what += f" and {words.decks_word(n['decks'])}"
            one = moving + n["decks"] == 1
            text += _esc(words.WILL_MOVE.format(what=what, move="moves" if one else "move",
                                                their="its" if one else "their"))
    else:
        text = words.WILL_NEW_NONE.format(name=name)
    if n["loose"]:
        text += _esc(words.WILL_LOOSE.format(cards=words.plain_cards_word(n["loose"]),
                                             chapter=chapter,
                                             go="goes" if n["loose"] == 1 else "go"))
    text += _esc(words.WILL_NOT.format(chapters=chapters))
    if n["lines_lost"]:
        text += _esc(words.WILL_LINES.format(lines=words.lines_word(n["lines_lost"])
                                             .capitalize(),
                                             kept="it is kept" if n["lines_lost"] == 1
                                             else "they are kept"))
    return text


def same_plan(a: Any, b: Any) -> bool:
    """Two plans make the same thing (the box's, and the one built at Yes)."""
    def key(p):
        return (p.name, [(v.title, v.source_id, list(v.cards), list(v.decks)) for v in p.videos],
                list(p.loose), list(p.lines_lost))
    return key(a) == key(b)


def _box_base():
    from PyQt6.QtWidgets import QDialog
    return QDialog


class SeriesBox(_box_base()):
    """The preview: the name, the ticks, what stays, what will happen, and
    Make the video series. Cancel changes nothing."""

    def __init__(self, parent: Any, project: Any):
        super().__init__(parent)
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPushButton,
                                     QTreeWidget, QTreeWidgetItem, QVBoxLayout)
        from src.ui import subproject_words as sw_words
        from src.ui.ui_kit import DIALOG_MARGIN, GAP, main_button, text_style
        ss = _ss()
        self.project = project
        self.cands = ss.candidates(project)
        self.plan = None
        self.setWindowTitle(words.SERIES_TITLE)
        sw_words.mark(self)                      # names as the writer gave them
        outer = QVBoxLayout(self)
        outer.setContentsMargins(DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN)
        outer.setSpacing(GAP)
        row = QHBoxLayout()
        row.addWidget(QLabel(words.SERIES_NAME))
        self.name_edit = QLineEdit(ss.offered_name(project))
        self.name_edit.setToolTip(words.SERIES_NAME_TIP)
        self.name_edit.selectAll()
        row.addWidget(self.name_edit, 1)
        outer.addLayout(row)
        self.problem = QLabel()
        self.problem.setWordWrap(True)
        self.problem.setStyleSheet(text_style("ink_soft"))
        self.problem.setVisible(False)
        outer.addWidget(self.problem)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(1)
        self.tree.setToolTip(words.SERIES_LIST_TIP)
        self.tree.setMinimumHeight(self.tree.fontMetrics().height() * 6)
        self.parts: Dict[str, Any] = {}          # chapter id → its row
        checkable = Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
        for scope in self.cands.scopes:
            head = QTreeWidgetItem([scope.name])
            head.setFlags(checkable | Qt.ItemFlag.ItemIsAutoTristate)
            self.tree.addTopLevelItem(head)
            for part in scope.parts:
                item = QTreeWidgetItem([part_label(project, part)])
                item.setFlags(checkable)
                item.setCheckState(0, Qt.CheckState.Checked)
                item.setData(0, Qt.ItemDataRole.UserRole, part.chapter_id)
                head.addChild(item)
                self.parts[part.chapter_id] = item
            head.setExpanded(True)
        self.loose = None
        if self.cands.loose:
            self.loose = QTreeWidgetItem([words.SERIES_LOOSE.format(
                chapter=_part_word(project), n=len(self.cands.loose))])
            self.loose.setFlags(checkable)
            self.loose.setCheckState(0, Qt.CheckState.Checked)
            self.loose.setData(0, Qt.ItemDataRole.UserRole, ss.LOOSE)
            self.tree.addTopLevelItem(self.loose)
        outer.addWidget(self.tree, 1)
        text, tip = stays_line(project, self.cands.not_offered)
        self.stays = QLabel(text)
        self.stays.setWordWrap(True)
        self.stays.setToolTip(tip)
        self.stays.setStyleSheet(text_style("ink_faint"))
        self.stays.setVisible(bool(text))
        outer.addWidget(self.stays)
        self.will = QLabel()
        self.will.setWordWrap(True)
        self.will.setTextFormat(Qt.TextFormat.RichText)
        outer.addWidget(self.will)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setToolTip(words.SERIES_CANCEL_TIP)
        self.cancel_btn.setAutoDefault(False)
        self.cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(self.cancel_btn)
        self.make_btn = main_button(words.SERIES_YES)
        self.make_btn.setToolTip(words.SERIES_YES_TIP)
        self.make_btn.setAutoDefault(False)      # Enter in the name makes nothing
        self.make_btn.clicked.connect(self.accept)
        buttons.addWidget(self.make_btn)
        outer.addLayout(buttons)
        self.tree.itemChanged.connect(lambda *_: self.refresh())
        self.name_edit.textChanged.connect(lambda _t: self.refresh())
        self.refresh()
        from src.ui.ui_kit import scroll_dialog
        self.area = scroll_dialog(self, 620, 560)

    def ticked(self) -> Set[str]:
        from PyQt6.QtCore import Qt
        out = {cid for cid, item in self.parts.items()
               if item.checkState(0) == Qt.CheckState.Checked}
        if self.loose is not None and self.loose.checkState(0) == Qt.CheckState.Checked:
            out.add(_ss().LOOSE)
        return out

    def name(self) -> str:
        return self.name_edit.text().strip()

    def refresh(self) -> None:
        try:
            problem = name_problem(self.project, self.name())
            self.problem.setText(problem)
            self.problem.setVisible(bool(problem))
            self.plan = _ss().plan(self.project, self.ticked(), self.name() or None)
            self.will.setText(will_text(self.project, self.plan))
            self.make_btn.setEnabled(not problem and not self.plan.empty())
        except Exception as e:                   # never escape a slot
            print(f"[studio series] preview: {e}")
            self.make_btn.setEnabled(False)


def run_box(box: Any) -> bool:
    """The box, shown (a test puts its own answer here)."""
    from PyQt6.QtWidgets import QApplication, QDialog
    if QApplication.instance() is None:
        return False
    return box.exec() == QDialog.DialogCode.Accepted


def tell(mw: Any, text: str, title: str = words.SERIES_TITLE) -> None:
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return
    QMessageBox.information(mw if hasattr(mw, "isWindow") else None, title, text)


# ── Yes ────────────────────────────────────────────────────────────────

def offer(mw: Any) -> bool:
    """The line's Make a video series… and the entry: the box, then the
    making."""
    project = _project(mw)
    if project is None or not offered(project):
        return False
    if not getattr(project, "project_path", ""):
        tell(mw, _ss().UNSAVED)
        return False
    box = SeriesBox(mw if hasattr(mw, "isWindow") else None, project)
    try:
        if not run_box(box):
            return False
        return make_from(mw, box.ticked(), box.name(), shown=box.plan)
    finally:
        box.deleteLater()


def _flush(mw: Any) -> None:
    flush = getattr(mw, "_flush_video_studio_autosave", None)   # the Studio's waiting save
    if flush is None:
        flush = getattr(mw, "_auto_save_project", None)
    if flush is not None:
        try:
            flush()
        except Exception as e:                   # noqa: BLE001
            print(f"[studio series] flush: {e}")


def _sidebar(mw: Any) -> None:
    """The sidebar shows what is in the project now (the tree's own
    refresh, as a subproject made from ＋ New subproject…)."""
    me = getattr(mw, "manuscript_editor", None)
    if me is None:
        return
    for step in (lambda: me.subprojects_changed.emit(), me._refresh_subproject_tabs,
                 lambda: me.manuscript_tree.rebuild()):
        try:
            step()
        except Exception as e:                   # noqa: BLE001 — made; the screens catch up
            print(f"[studio series] sidebar: {e}")


def make_from(mw: Any, ticked: Set[str], name: str, shown: Any = None) -> bool:
    """Make the series from ``ticked`` (chapter ids and ``LOOSE``) and
    ``name``, the plan built now. ``shown``: the plan the box showed; a
    Studio changed since is refused."""
    ss = _ss()
    project = _project(mw)
    if project is None:
        return False
    _flush(mw)
    p = ss.plan(project, ticked, name or None)
    if shown is not None and not same_plan(p, shown):
        tell(mw, words.NOT_MADE.format(why=ss.CHANGED))
        return False
    try:
        result = ss.make(project, p)
    except ss.SeriesError as e:
        why = str(e).strip()
        why = why[:1].upper() + why[1:] if why else ""
        if why and why[-1] not in ".!?":
            why += "."
        tell(mw, words.NOT_MADE.format(why=why))
        return False
    from src.ui import studio_own_ui
    _sidebar(mw)
    studio_own_ui._redraw(mw)                    # noqa: SLF001 — the board, the line, the status
    save = getattr(mw, "_save_project", None)
    if save is not None:                         # the window's normal save
        try:
            save()
        except Exception as e:                   # noqa: BLE001
            print(f"[studio series] save: {e}")
    text = words.MADE.format(name=result.name, videos=words.videos_word(len(p.videos)),
                             cards=words.plain_cards_word(len(p.cards())))
    _holder(mw)._studio_series_last = {"project": project, "result": result, "text": text,
                                       "mw": mw}
    _announce(mw, text, result.sid)
    return True


def _announce(mw: Any, text: str, sid: str) -> None:
    from src.ui import subproject_plot_ui
    subproject_plot_ui._announce(mw, text, _undo_marked(mw))    # noqa: SLF001
    try:
        bar = mw.statusBar()
    except Exception:                            # noqa: BLE001
        return
    btn = getattr(mw, "_series_open_btn", None)
    if btn is None:
        from PyQt6.QtWidgets import QPushButton
        btn = QPushButton(words.OPEN_IT)
        btn.setFlat(True)
        btn.setStyleSheet("QPushButton { text-decoration: underline; padding: 0 6px; }")
        bar.addPermanentWidget(btn)
        mw._series_open_btn = btn
        bar.messageChanged.connect(
            lambda m, w=mw, b=btn: b.setVisible(bool(m) and m == getattr(w, "_series_open_text",
                                                                          None)))
    try:
        btn.clicked.disconnect()
    except TypeError:
        pass
    btn.clicked.connect(lambda _=False: open_it(mw, sid))
    name = words.name_of(_project(mw), sid)
    btn.setToolTip(words.OPEN_IT_TIP.format(name=name))
    mw._series_open_text = bar.currentMessage()
    btn.setVisible(True)


def open_it(mw: Any, sid: str) -> bool:
    """Open the series made, on its Studio."""
    project = _project(mw)
    me = getattr(mw, "manuscript_editor", None)
    try:
        if project is None or me is None or project.get_subproject(sid) is None:
            return False
        if project.active_subproject_id != sid:
            me.switch_subproject(sid)
        sw = _sw(mw)
        if sw is not None:
            from src.ui import screen_groups
            screen_groups.show(mw, sw)
        return True
    except Exception as e:                       # never escape a slot
        print(f"[studio series] open it: {e}")
        return False


# ── Undo, until the writer's next save ─────────────────────────────────

def _holder(mw: Any) -> Any:
    """Where the last series is kept: the Write screen, whose save line
    forgets it (as a move's and an add's), else the window."""
    me = getattr(mw, "manuscript_editor", None)
    return me if me is not None else mw


def _last(mw: Any) -> Optional[Dict[str, Any]]:
    last = getattr(_holder(mw), "_studio_series_last", None)
    if not last or last.get("project") is not _project(mw):
        return None
    return last


def undo_available(mw: Any) -> bool:
    return _last(mw) is not None


def _undo_marked(mw: Any):
    fn = lambda: run_undo(mw)                    # noqa: E731
    fn._studio_series = True
    return fn


def forget(manuscript_editor: Any) -> None:
    """The writer saved: the series is no longer offered for Undo (the
    save's call line, beside a move's and an add's)."""
    last = getattr(manuscript_editor, "_studio_series_last", None)
    if not last:
        return
    manuscript_editor._studio_series_last = None
    tree = getattr(manuscript_editor, "manuscript_tree", None)
    fn = getattr(tree, "_undo_fn", None)
    if tree is not None and getattr(fn, "_studio_series", False):
        tree._hide_notice()                      # noqa: SLF001
    mw = last.get("mw")
    btn = getattr(mw, "_series_open_btn", None)
    if btn is not None:
        btn.setVisible(False)
        mw._series_open_text = None


def run_undo(mw: Any) -> bool:
    """Take the series away again (B.5's ``undo``); a refusal says why in a
    box and the series stays, its Undo still offered."""
    last = _last(mw)
    if last is None:
        return False
    project, result = last["project"], last["result"]
    me = getattr(mw, "manuscript_editor", None)
    try:
        if me is not None:
            me._flush_current_chapter()          # a script typed just now is seen
    except Exception:                            # noqa: BLE001
        pass
    _flush(mw)
    done, said = _ss().undo(project, result, project_file=project.project_path or None)
    if not done:
        if said:
            tell(mw, said, words.UNDO_TITLE)
        _announce(mw, last["text"], result.sid)  # still offered
        return False
    _holder(mw)._studio_series_last = None
    _sidebar(mw)
    from src.ui import studio_own_ui
    studio_own_ui._redraw(mw)                    # noqa: SLF001
    tree = getattr(me, "manuscript_tree", None)
    try:
        if tree is not None:
            tree.announce(said, undo=False)
        else:
            mw.statusBar().showMessage(said, 8000)
    except Exception as e:                       # noqa: BLE001
        print(f"[studio series] status: {e}")
    return True


# ── Install (one call line in studio_own_ui.install) ───────────────────

def install(mw: Any) -> None:
    sw = _sw(mw)
    if sw is None:
        return
    try:
        sw._series_mw = mw
        entries(sw)
    except Exception as e:                       # noqa: BLE001
        print(f"[studio series] not installed: {e}")
