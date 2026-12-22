"""Bring in… : another subproject's cards, as a copy (piece B.7;
subproject_studios.md, *Bring in ▸ Its cards, as a copy*).

The one control phase B adds to the Studio's tools. Shown only in a project
with more than one subproject: as a button on the second row of tools in
the Board view, and in the Studio view beside **More ▾** where the row has
room, else as an entry under **More ▾** (above B.6's entry, which stays
last).

It opens one box: **From** (the other Studios that have cards; a sharing
subproject is the Studio it shares, listed once by that Studio's name), the
owner's cards in story order, grouped by the owner's parts, each with its
picture, name and length, ticked one by one or **All**; **Put them under**
(a part of this subproject, or none); one line on what a copy is; **Copy**
(the one coloured button; B.8 adds Link beside it) and Cancel.

After a copy the Studio shows the new cards, chosen, and the status bar
says "Copied 6 cards from The Storm · Undo". Undo, until the writer's next
save, takes the copies away and deletes no file. A copy's tooltip, in the
strip and on the board, ends "Copied from The Storm".

The making is ``src/data/studio_cards.py``; the words are in
``src/ui/studio_words.py``.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple

from src.ui import studio_words as words
from src.ui.kind_words import kids

BUTTON_NAME = "studioBringIn"
ENTRY_NAME = "studioBringInEntry"
ROOM = 24                                    # px kept free on the row beside the button


def _cards():
    from src.data import studio_cards
    return studio_cards


def _project(mw: Any) -> Any:
    return getattr(mw, "current_project", None)


def _sw(mw: Any) -> Any:
    from src.ui import studio_own_ui
    return studio_own_ui._sw(mw)                 # noqa: SLF001


def several(project: Any) -> bool:
    """More than one subproject: Bring in… is shown."""
    return bool(project is not None and getattr(project, "subprojects", None))


def open_key(project: Any) -> str:
    sid = getattr(project, "active_subproject_id", None) or None
    if sid is not None and project.get_subproject(sid) is None:
        sid = None
    return sid or "main"


def _word(project: Any, key: Optional[str], plural: bool = False, capital: bool = False) -> str:
    """The part word in the words of the subproject ``key`` ("main": the first)."""
    from src.models import project_kind as pk
    try:
        with pk.as_manuscript(project, None if key in (None, "", "main") else key):
            return pk.word(project, "chapter", plural=plural, capital=capital)
    except Exception:                            # noqa: BLE001 — a label never breaks a box
        w = "chapters" if plural else "chapter"
        return w.capitalize() if capital else w


# ── The control ────────────────────────────────────────────────────────

def _row_of(sw: Any) -> Any:
    """The layout holding More ▾ (the tools' second row)."""
    more = getattr(sw, "more_btn", None)
    if more is None:
        return None
    from PyQt6.QtWidgets import QLayout
    for lay in kids(sw, QLayout):
        try:
            if lay.indexOf(more) >= 0:
                return lay
        except Exception:                        # noqa: BLE001
            continue
    return None


def controls(sw: Any) -> Tuple[Any, Any]:
    """(the button, the More ▾ entry), made once, hidden."""
    have = getattr(sw, "bring_in_parts", None)
    if have is not None:
        return have
    from PyQt6.QtWidgets import QPushButton
    btn = QPushButton(words.BRING_IN)
    btn.setObjectName(BUTTON_NAME)
    btn.setToolTip(words.BRING_IN_TIP)
    btn.setVisible(False)
    btn.clicked.connect(lambda _=False, s=sw: _from_tools(s))
    row = _row_of(sw)
    if row is not None:
        at = row.indexOf(sw.more_btn)
        row.insertWidget(at + 1, btn)
    entry = None
    more = getattr(sw, "more_btn", None)
    menu = more.menu() if more is not None else None
    if menu is not None:
        from PyQt6.QtGui import QAction
        entry = QAction(words.BRING_IN, menu)
        entry.setObjectName(ENTRY_NAME)
        entry.setToolTip(words.BRING_IN_TIP)
        entry.setVisible(False)
        entry.triggered.connect(lambda _=False, s=sw: _from_tools(s))
        before = _before_series(menu, sw)
        if before is not None:
            menu.insertAction(before, entry)
        else:
            menu.addAction(entry)
        menu.setToolTipsVisible(True)
    sw.bring_in_parts = (btn, entry)
    _fitter(sw)                                  # looked at again as the Studio's width changes
    switch = getattr(sw, "view_switch", None)    # and as the view changes
    if switch is not None:
        switch.changed.connect(lambda _i, s=sw: show(s, getattr(s, "_project", None)))
    return sw.bring_in_parts


def _before_series(menu: Any, sw: Any) -> Any:
    """The separator above B.6's entry (which stays last), or None."""
    acts = list(menu.actions())
    series = [a for a in (getattr(sw, "series_entries", None) or []) if a in acts]
    if not series:
        return None
    i = acts.index(series[0])
    if i > 0 and acts[i - 1].isSeparator():
        return acts[i - 1]
    return series[0]


def _studio_view_showing(sw: Any) -> bool:
    views = getattr(sw, "views", None)
    try:
        return views is not None and views.currentIndex() == 0
    except Exception:                            # noqa: BLE001
        return False


def has_room(sw: Any, btn: Any) -> bool:
    """Whether the second row has room for the button beside More ▾ (the
    Studio view): the row's width less what its other visible tools need."""
    row = _row_of(sw)
    if row is None:
        return False
    width = row.geometry().width() or sw.width()
    need = 0
    shown = 0
    for i in range(row.count()):
        w = row.itemAt(i).widget()
        if w is None or w is btn or not w.isVisibleTo(sw):
            continue
        w.ensurePolished()
        if w is getattr(sw, "_backends_label", None) or w is getattr(sw, "_status_label", None):
            need += min(w.sizeHint().width(), 160 if w is sw._backends_label else 200)   # they elide
        else:
            need += w.sizeHint().width()
        shown += 1
    btn.ensurePolished()
    spacing = max(0, row.spacing())
    need += btn.sizeHint().width() + spacing * (shown + 1) + ROOM
    return need <= width


def show(sw: Any, project: Any) -> None:
    """Shown in a project with more than one subproject: the button in the
    Board view, and in the Studio view where the row has room (else the
    entry under More ▾)."""
    if sw is None:
        return
    try:
        btn, entry = controls(sw)
        on = several(project)
        studio_view = _studio_view_showing(sw)
        if not on:
            btn.setVisible(False)
            if entry is not None:
                entry.setVisible(False)
            return
        room = (not studio_view) or has_room(sw, btn)
        btn.setVisible(room)
        if entry is not None:
            entry.setVisible(studio_view and not room)
    except Exception as e:                       # noqa: BLE001 — the tools stay as they were
        print(f"[bring in] {e}")


def _from_tools(sw: Any) -> None:
    mw = getattr(sw, "_bring_in_mw", None)
    try:
        if mw is not None:
            open_box(mw)
    except Exception as e:                       # never escape a slot
        print(f"[bring in] {e}")


# ── Where a copy came from (its tooltip) ───────────────────────────────

_NOTES: Dict[str, Tuple[float, Dict[str, Any]]] = {}


def _notes(project: Any) -> Dict[str, Any]:
    """``"copied"``, read once a second at most (a tooltip per card)."""
    key = getattr(project, "project_path", "") or str(id(project))
    now = time.monotonic()
    held = _NOTES.get(key)
    if held is not None and now - held[0] < 1.0:
        return held[1]
    notes = _cards().stored(project) if getattr(project, "project_path", "") else {}
    _NOTES[key] = (now, notes)
    return notes


def forget_notes() -> None:
    _NOTES.clear()


def copied_line(project: Any, scene: Any) -> str:
    """"Copied from The Storm" for a copy; "" for any other card."""
    if project is None or scene is None:
        return ""
    try:
        got = _cards().copied_from(project, scene, _notes(project))
    except Exception:                            # noqa: BLE001
        return ""
    if got is None:
        return ""
    return words.COPIED_FROM.format(name=words.name_of(project, got[1]) or "another subproject")


def _tips(sw: Any) -> None:
    """The strip's and the board's cards end their tooltip with it."""
    def tip(scene: Any) -> str:
        project = getattr(sw, "_project", None)
        line = copied_line(project, scene)
        if line:
            return line
        from src.ui.video_studio import linked_cards_ui      # B.8: "From The Storm: …"
        return linked_cards_ui.linked_line(project, scene)
    canvas = getattr(sw, "_canvas", None)
    if canvas is not None:
        canvas.card_tip = tip
    view = getattr(sw, "studio_view", None)
    if view is not None:
        view.strip.card_tip = tip


# ── The box ────────────────────────────────────────────────────────────

def _box_base():
    from PyQt6.QtWidgets import QDialog
    return QDialog


class BringInBox(_box_base()):
    """From, the cards with ticks and All, Put them under, the line, Copy
    and Cancel. Cancel changes nothing."""

    def __init__(self, parent: Any, project: Any):
        super().__init__(parent)
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QGridLayout,
                                     QHBoxLayout, QLabel, QPushButton, QRadioButton,
                                     QTreeWidget, QVBoxLayout)
        from src.ui import subproject_words as sw_words
        from src.ui.ui_kit import DIALOG_MARGIN, GAP, main_button, text_style
        self.project = project
        self.key = open_key(project)
        self.owners = _cards().owners(project, None if self.key == "main" else self.key)
        self._filling = False
        self.setWindowTitle(words.BRING_TITLE)
        sw_words.mark(self)                      # names as the writer gave them
        outer = QVBoxLayout(self)
        outer.setContentsMargins(DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN, DIALOG_MARGIN)
        outer.setSpacing(GAP)
        grid = QGridLayout()
        grid.setHorizontalSpacing(GAP)
        grid.addWidget(QLabel(words.BRING_FROM), 0, 0)
        self.source = QComboBox()
        self.source.setToolTip(words.BRING_FROM_TIP)
        for scope, _st in self.owners:
            self.source.addItem(words.name_of(project, scope) or scope, scope)
        self.source.setMinimumContentsLength(12)
        self.source.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        grid.addWidget(self.source, 0, 1)
        grid.setColumnStretch(1, 1)
        outer.addLayout(grid)
        self.none = QLabel(words.BRING_NONE)
        self.none.setWordWrap(True)
        self.none.setStyleSheet(text_style("ink_soft"))
        self.none.setVisible(not self.owners)
        outer.addWidget(self.none)
        self.all = QCheckBox(words.BRING_ALL)
        self.all.setTristate(False)
        outer.addWidget(self.all)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(1)
        self.tree.setToolTip(words.BRING_LIST_TIP)
        self.tree.setProperty("kind_words_meant", True)   # the owner's parts, in its own words
        self.tree.setMinimumHeight(self.tree.fontMetrics().height() * 6)
        from PyQt6.QtCore import QSize
        self.tree.setIconSize(QSize(48, 28))
        self.tree.setTextElideMode(Qt.TextElideMode.ElideRight)
        outer.addWidget(self.tree, 1)
        under = QHBoxLayout()
        self.under_label = QLabel(words.BRING_UNDER)
        under.addWidget(self.under_label)
        self.under = QComboBox()
        self.under.setMinimumContentsLength(12)
        self.under.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self._fill_under()
        under.addWidget(self.under, 1)
        outer.addLayout(under)
        self.line = QLabel()
        self.line.setWordWrap(True)
        self.line.setStyleSheet(text_style("ink_faint"))
        outer.addWidget(self.line)
        # B.8: Link or Copy, above the button; the tick only Link can use.
        choice = QGridLayout()
        choice.setHorizontalSpacing(GAP)
        self.link_choice = QRadioButton(words.LINK_CHOICE)
        self.copy_choice = QRadioButton(words.COPY_CHOICE)
        self.link_says = QLabel()
        self.copy_says = QLabel(words.COPY_CHOICE_TIP)
        for row_at, (radio, says) in enumerate(((self.link_choice, self.link_says),
                                                (self.copy_choice, self.copy_says))):
            says.setWordWrap(True)
            says.setStyleSheet(text_style("ink_soft"))
            choice.addWidget(radio, row_at, 0)
            choice.addWidget(says, row_at, 1)
        choice.setColumnStretch(1, 1)
        self.choice = QButtonGroup(self)
        self.choice.addButton(self.link_choice)
        self.choice.addButton(self.copy_choice)
        self.copy_choice.setChecked(True)                  # as B.7 opened it
        outer.addLayout(choice)
        self.link_all = QCheckBox(words.LINK_ALL_NEW)
        self.link_all.setToolTip(words.LINK_ALL_NEW)
        outer.addWidget(self.link_all)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setToolTip(words.BRING_CANCEL_TIP)
        self.cancel_btn.setAutoDefault(False)
        self.cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(self.cancel_btn)
        self.copy_btn = main_button(words.BRING_COPY)
        self.copy_btn.setAutoDefault(False)
        self.copy_btn.clicked.connect(self.accept)
        buttons.addWidget(self.copy_btn)
        outer.addLayout(buttons)
        self.items: Dict[str, Any] = {}          # card id → its row
        self.source.currentIndexChanged.connect(lambda _i: self.fill())
        self.all.toggled.connect(self._all)
        self.link_choice.toggled.connect(lambda _on: self.refresh())
        self.link_all.toggled.connect(lambda _on: self.refresh())
        self.tree.itemChanged.connect(lambda *_: self.refresh())
        self.fill()
        from src.ui.ui_kit import scroll_dialog
        self.area = scroll_dialog(self, 560, 560)

    # ── What is shown ──
    def scope(self) -> Optional[str]:
        return self.source.currentData() if self.owners else None

    def owner_name(self) -> str:
        return words.name_of(self.project, self.scope()) if self.owners else ""

    def _fill_under(self) -> None:
        p, key = self.project, self.key
        self.under.addItem(words.BRING_NO_PART.format(chapter=_word(p, key)), "")
        try:
            from src.ui.video_studio import part_choices
            ms = next((m for s, m in p.iter_manuscripts() if (s or "main") == key), None)
            for ch in (getattr(ms, "chapters", None) or []):
                self.under.addItem(part_choices.part_label(p, key, ch), ch.id)
        except Exception as e:                   # noqa: BLE001
            print(f"[bring in] parts: {e}")
        self.under.setToolTip(words.BRING_UNDER_TIP.format(chapters=_word(p, key, plural=True)))
        from src.models import subproject_studios as sps
        studio = sps.of(p, None if key == "main" else key)   # reading never makes one
        cid = getattr(studio, "active_chapter_id", "") or ""
        at = self.under.findData(cid) if cid else -1
        if at >= 0:
            self.under.setCurrentIndex(at)

    def fill(self) -> None:
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QIcon
        from PyQt6.QtWidgets import QTreeWidgetItem
        from src.ui.video_studio import part_choices
        from src.ui.video_studio.scene_strip import clock, seconds, still_path, thumb
        self._filling = True
        try:
            self.tree.clear()
            self.items = {}
            scope = self.scope()
            st = dict(self.owners).get(scope) if scope is not None else None
            checkable = Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
            for key, part, cards in (_cards().groups(self.project, st) if st is not None else []):
                if part is None:
                    head_text = words.BRING_LOOSE.format(chapter=_word(self.project, scope))
                else:
                    head_text = part_choices.part_label(self.project, key, part)
                    if key != (scope or "main"):        # a sharing subproject's part
                        head_text = words.IN_OTHER.format(
                            name=words.name_of(self.project, key), part=head_text)
                head = QTreeWidgetItem([head_text])
                head.setFlags(checkable | Qt.ItemFlag.ItemIsAutoTristate)
                head.setToolTip(0, head_text)
                self.tree.addTopLevelItem(head)
                for card in cards:
                    secs = seconds(card)
                    text = words.BRING_CARD.format(name=card.name or "(unnamed)",
                                                   length=clock(secs)) if secs \
                        else (card.name or "(unnamed)")
                    item = QTreeWidgetItem([text])
                    item.setFlags(checkable)
                    item.setCheckState(0, Qt.CheckState.Unchecked)
                    item.setData(0, Qt.ItemDataRole.UserRole, card.id)
                    item.setToolTip(0, f"{card.name or '(unnamed)'}\n{card.description or ''}"
                                    .strip())
                    pm = thumb(still_path(card), 48, 28)
                    if pm is not None:
                        item.setIcon(0, QIcon(pm))
                    head.addChild(item)
                    self.items[card.id] = item
                head.setExpanded(True)
            self.all.setChecked(False)
        finally:
            self._filling = False
        self.refresh()

    def _all(self, on: bool) -> None:
        if self._filling:
            return
        from PyQt6.QtCore import Qt
        self._filling = True
        try:
            state = Qt.CheckState.Checked if on else Qt.CheckState.Unchecked
            for item in self.items.values():
                item.setCheckState(0, state)
        finally:
            self._filling = False
        self.refresh()

    def ticked(self) -> List[str]:
        from PyQt6.QtCore import Qt
        return [cid for cid, item in self.items.items()
                if item.checkState(0) == Qt.CheckState.Checked]

    def part_id(self) -> Optional[str]:
        return self.under.currentData() or None

    def mode(self) -> str:
        """``"link"`` or ``"copy"`` (B.8)."""
        return "link" if self.link_choice.isChecked() else "copy"

    def all_new(self) -> bool:
        """Link: all of its cards, and new ones as they are made."""
        return self.mode() == "link" and self.link_all.isChecked()

    def refresh(self) -> None:
        if self._filling:
            return
        try:
            name = self.owner_name()
            has = bool(self.owners)
            for w in (self.all, self.tree, self.under_label, self.under, self.line):
                w.setVisible(has)
            link = self.mode() == "link"
            for w in (self.link_choice, self.copy_choice, self.link_says, self.copy_says):
                w.setVisible(has)
            self.link_all.setVisible(has)
            self.link_all.setEnabled(link)
            self.link_says.setText(words.LINK_CHOICE_TIP.format(name=name or "Their"))
            whole = link and self.link_all.isChecked()
            self.tree.setEnabled(not whole)
            self.all.setEnabled(not whole)
            self.under.setEnabled(not link)                 # "Put them under" is off for a link
            self.under_label.setEnabled(not link)
            if link:
                self.line.setText(words.LINK_LINE.format(name=name))
                self.copy_btn.setText(words.BRING_LINK)
                self.copy_btn.setToolTip(words.BRING_LINK_TIP.format(name=name or "Their"))
            else:
                self.line.setText(words.BRING_SHARED.format(name=name))
                self.copy_btn.setText(words.BRING_COPY)
                self.copy_btn.setToolTip(words.BRING_COPY_TIP.format(name=name or "Their"))
            ticked = self.ticked()
            self.copy_btn.setEnabled(has and (bool(ticked) or whole))
            self._filling = True
            try:
                self.all.setChecked(bool(self.items) and len(ticked) == len(self.items))
            finally:
                self._filling = False
        except Exception as e:                   # never escape a slot
            print(f"[bring in] box: {e}")
            self.copy_btn.setEnabled(False)


def run_box(box: Any) -> bool:
    """The box, shown (a test puts its own answer here)."""
    from PyQt6.QtWidgets import QApplication, QDialog
    if QApplication.instance() is None:
        return False
    return box.exec() == QDialog.DialogCode.Accepted


def tell(mw: Any, text: str) -> None:
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return
    QMessageBox.information(mw if hasattr(mw, "isWindow") else None, words.BRING_TITLE, text)


def open_box(mw: Any) -> bool:
    """Bring in…: the box, then the copy."""
    project = _project(mw)
    if not several(project):
        return False
    box = BringInBox(mw if hasattr(mw, "isWindow") else None, project)
    try:
        if not run_box(box):
            return False
        if box.mode() == "link":                         # B.8: a link, nothing copied
            from src.ui.video_studio import linked_cards_ui
            return linked_cards_ui.link_from(mw, box.scope(),
                                             None if box.all_new() else box.ticked())
        return copy_from(mw, box.scope(), box.ticked(), box.part_id())
    finally:
        box.deleteLater()


# ── Copy ───────────────────────────────────────────────────────────────

def _flush(mw: Any) -> None:
    from src.ui import studio_series_ui
    studio_series_ui._flush(mw)                  # noqa: SLF001 — the Studio's waiting save


def copy_from(mw: Any, scope: Any, card_ids: List[str], part_id: Optional[str]) -> bool:
    """Copy ``card_ids`` of the Studio ``scope`` into the open subproject's
    Studio, tied to ``part_id`` or none; the new cards shown and chosen, the
    status bar's line with Undo."""
    sc = _cards()
    project = _project(mw)
    if project is None or scope is None or not card_ids:
        return False
    _flush(mw)
    key = open_key(project)
    try:
        result = sc.copy_in(project, scope, list(card_ids), None if key == "main" else key,
                            part_id)
    except sc.CopyError as e:
        tell(mw, words.NOT_COPIED.format(why=str(e)))
        return False
    forget_notes()
    _shown(mw, result)
    name = words.name_of(project, result.from_scope)
    text = words.COPIED.format(cards=words.plain_cards_word(result.count), name=name)
    _holder(mw)._bring_in_last = {"project": project, "result": result, "mw": mw,
                                  "name": name}
    from src.ui import subproject_plot_ui
    subproject_plot_ui._announce(mw, text, _undo_marked(mw))    # noqa: SLF001
    return True


def _shown(mw: Any, result: Any) -> None:
    """The Studio shows the new cards, chosen."""
    from src.ui import studio_own_ui
    sw = _sw(mw)
    if sw is not None:
        try:
            combo = getattr(sw, "_chapter_combo", None)
            want = result.part_id or ""
            if combo is not None and sw._active_chapter_id() not in ("", want):  # noqa: SLF001
                at = combo.findData(want)
                combo.setCurrentIndex(at if at >= 0 else 0)
        except Exception as e:                   # noqa: BLE001
            print(f"[bring in] filter: {e}")
    studio_own_ui._redraw(mw)                    # noqa: SLF001 — the board, the line, the status
    if sw is None:
        return
    try:
        sw._canvas.refresh_all()                 # noqa: SLF001
        ids = [c.id for c in result.cards]
        scene = sw._canvas.scene()               # noqa: SLF001
        scene.clearSelection()
        for cid in ids:
            card = sw._canvas._cards.get(cid)    # noqa: SLF001
            if card is not None:
                card.setSelected(True)
        view = getattr(sw, "studio_view", None)
        if view is not None and ids:
            view.chosen = ids[0]
            view.refresh()
        sw.contentChanged.emit()
    except Exception as e:                       # noqa: BLE001 — copied; the screen catches up
        print(f"[bring in] show: {e}")


# ── Undo, until the writer's next save ─────────────────────────────────

def _holder(mw: Any) -> Any:
    me = getattr(mw, "manuscript_editor", None)
    return me if me is not None else mw


def _last(mw: Any) -> Optional[Dict[str, Any]]:
    last = getattr(_holder(mw), "_bring_in_last", None)
    if not last or last.get("project") is not _project(mw):
        return None
    return last


def undo_available(mw: Any) -> bool:
    return _last(mw) is not None


def _undo_marked(mw: Any):
    fn = lambda: run_undo(mw)                    # noqa: E731
    fn._bring_in = True
    return fn


def run_undo(mw: Any) -> bool:
    """Take the copies away (their files stay)."""
    last = _last(mw)
    if last is None:
        return False
    project, result = last["project"], last["result"]
    _flush(mw)
    _cards().undo(project, result)
    forget_notes()
    _holder(mw)._bring_in_last = None
    from src.ui import studio_own_ui
    studio_own_ui._redraw(mw)                    # noqa: SLF001
    sw = _sw(mw)
    if sw is not None:
        try:
            sw._canvas.refresh_all()             # noqa: SLF001
            sw.contentChanged.emit()
        except Exception:                        # noqa: BLE001
            pass
    said = words.COPIES_UNDONE.format(cards=words.plain_cards_word(result.count),
                                      name=last["name"])
    tree = getattr(getattr(mw, "manuscript_editor", None), "manuscript_tree", None)
    try:
        if tree is not None:
            tree.announce(said, undo=False)
        else:
            mw.statusBar().showMessage(said, 8000)
    except Exception as e:                       # noqa: BLE001
        print(f"[bring in] status: {e}")
    return True


def forget(manuscript_editor: Any) -> None:
    """The writer saved: the copy is no longer offered for Undo (the save's
    call line, beside a move's, an add's and a series')."""
    from src.ui.video_studio import linked_cards_ui
    linked_cards_ui.forget(manuscript_editor)            # B.8: a link's Undo too
    last = getattr(manuscript_editor, "_bring_in_last", None)
    if not last:
        return
    manuscript_editor._bring_in_last = None
    tree = getattr(manuscript_editor, "manuscript_tree", None)
    fn = getattr(tree, "_undo_fn", None)
    if tree is not None and getattr(fn, "_bring_in", False):
        tree._hide_notice()                      # noqa: SLF001


# ── Install (one call line in studio_own_ui.install) ───────────────────

def install(mw: Any) -> None:
    sw = _sw(mw)
    if sw is None:
        return
    try:
        sw._bring_in_mw = mw
        controls(sw)
        _tips(sw)
        from src.ui.video_studio import linked_cards_ui
        linked_cards_ui.install_on(sw)                   # B.8: the strip's linked groups
        show(sw, _project(mw))
    except Exception as e:                       # noqa: BLE001
        print(f"[bring in] not installed: {e}")


def _fitter(sw: Any) -> None:
    """Looked at again when the Studio changes width."""
    from PyQt6.QtCore import QEvent, QObject, QTimer

    def _later(o: Any) -> None:
        try:
            from PyQt6 import sip
            if not sip.isdeleted(o):
                show(o, getattr(o, "_project", None))
        except Exception:                        # noqa: BLE001
            pass

    class _Fit(QObject):
        def eventFilter(self, obj, event):       # noqa: N802 — Qt's name
            try:
                if event.type() == QEvent.Type.Resize:
                    QTimer.singleShot(0, lambda o=obj: _later(o))
            except Exception:                    # noqa: BLE001
                pass
            return False

    f = _Fit(sw)
    sw.installEventFilter(f)
    sw._bring_in_fit = f
