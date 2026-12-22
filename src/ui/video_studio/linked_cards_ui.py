"""Cards linked, on screen (piece B.8; subproject_studios.md, *Bring in ▸ Its
cards, linked*).

A link (``src/data/studio_links.py``) shows another subproject's cards in
this Studio, read-only, following their owner. On screen:

* **The Studio view's strip:** after this Studio's own cards (and its "+"),
  a group for each owner, headed "From The Storm", each card with a chip
  naming its owner and a dashed edge. They cannot be dragged into the
  order, open no editor and are not counted in the running time (nor drawn
  in the sound and beat lanes, which are this Studio's).
* **The Board view:** not on the grid (their places are their owner's). The
  side panel lists "From The Storm · 6 cards"; a click offers its cards,
  and choosing one shows it in the Studio view.
* **Chosen:** the preview and the inspector show it; the prompt is
  read-only, Generate and Edit scene… are off, and the inspector says
  "From The Storm · read-only here."
* **Right-click** (and the inspector's More ▾): **Open in The Storm** (a
  switch to the owner, the card chosen), **Copy it here** (B.7's copy, one
  card), **Remove the link** (this card's, or the whole link when it is
  "all": the box says which; no card and no file is deleted).
* **Gone:** one quiet line, "1 linked card is no longer in The Storm ·
  Remove the link", in the Studio's one-line-at-a-time order (B.6's offer,
  then this, then B.3's line).
* **Bring in…'s box** gains Link or Copy (``bring_in_ui``); Link makes the
  link (``link_from``), with Undo on the status bar until the writer saves.
* **The deck editor** offers the linked cards as segments (``deck_cards``,
  ``deck_tools``), and renders the owner's clip.

Words are in ``studio_words``. Nothing here writes to the owner's Studio.
"""

from __future__ import annotations

import html as _html
from typing import Any, Dict, List, Optional, Tuple

from src.ui import studio_words as words
from src.ui.kind_words import kids

HEAD_NAME = "studioLinkedHead"
CHIP_NAME = "studioLinkedChip"
PANEL_NAME = "studioLinkedPanel"
NOTE_NAME = "studioLinkedNote"
DECK_BUTTON = "deckAddCard"
MAIN = "main"


def _links():
    from src.data import studio_links
    return studio_links


def _esc(text: str) -> str:
    return _html.escape(text or "", quote=False)


def _alive(w: Any) -> bool:
    if w is None:
        return False
    try:
        from PyQt6 import sip
        return not sip.isdeleted(w)
    except Exception:                                       # noqa: BLE001
        return True


def open_key(project: Any) -> str:
    from src.ui.video_studio import bring_in_ui
    return bring_in_ui.open_key(project)


def owner_name(project: Any, okey: str) -> str:
    """The owner's name (a dropped one's from its archived folder)."""
    try:
        from src.data import plot_links
        name = plot_links.name_of(project, okey)
    except Exception:                                       # noqa: BLE001
        name = words.name_of(project, okey)
    if name and name != "A subproject":
        return name
    pp = getattr(project, "project_path", "") or ""         # dropped, its folder not yet moved
    if pp and okey not in ("", MAIN):
        try:
            import json
            from pathlib import Path
            side = Path(pp).parent / "subprojects" / okey / "subproject.json"
            got = (json.loads(side.read_text(encoding="utf-8")).get("subproject") or {}).get("name")
            if isinstance(got, str) and got.strip():
                return got.strip()
        except Exception:                                   # noqa: BLE001
            pass
    return name or "A subproject"


def read(project: Any) -> List[Any]:
    """The links of the open Studio, read now ([] where there are none)."""
    if project is None or not getattr(project, "subprojects", None):
        return []
    try:
        return _links().read(project, open_key(project))
    except Exception as e:                                  # noqa: BLE001 — a link never breaks the screen
        print(f"[linked cards] {e}")
        return []


def shown(project: Any) -> List[Any]:
    """The links that have cards to show."""
    return [link for link in read(project) if link.here and link.cards]


# ── The strip ──────────────────────────────────────────────────────────

def _chip_class():
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
    from src.ui import theme
    from src.ui.video_studio.scene_strip import CARD_W, SceneChip

    class LinkedChip(SceneChip):
        """A linked card: a dashed edge, a chip naming its owner; never
        dragged."""
        linked = True

        def __init__(self, scene: Any, owner: str, name: str, parent=None):
            super().__init__(scene, parent)
            self.owner = owner
            self.owner_name = name
            self.setObjectName(CHIP_NAME)
            self.setToolTip(f"{scene.name or '(unnamed)'}\n{scene.description or ''}".strip())

        def edge_pen(self) -> QPen:
            edge = theme.color("primary") if self.chosen else theme.color("border-strong")
            return QPen(QColor(edge), 2 if self.chosen else 1, Qt.PenStyle.DashLine)

        def mouseMoveEvent(self, e):                        # noqa: N802 (Qt) — no drag
            return

        def mouseDoubleClickEvent(self, e):                 # noqa: N802 (Qt) — no editor
            return

        def paintEvent(self, event):                        # noqa: N802 (Qt)
            super().paintEvent(event)
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            f = QFont(self.font())
            f.setPixelSize(max(9, f.pixelSize() - 2) if f.pixelSize() > 0 else 10)
            p.setFont(f)
            fm = QFontMetrics(f)
            text = fm.elidedText(self.owner_name, Qt.TextElideMode.ElideRight, CARD_W - 36)
            w = fm.horizontalAdvance(text) + 12
            r = QRectF(12, 12, w, fm.height() + 4)
            p.setPen(QPen(QColor(theme.color("border")), 1))
            p.setBrush(QColor(theme.color("card")))
            p.drawRoundedRect(r, 6, 6)
            p.setPen(QColor(theme.color("text-soft")))
            p.drawText(r, int(Qt.AlignmentFlag.AlignCenter), text)
            p.end()

    return LinkedChip


_CLASS: Dict[str, Any] = {}


def chip_class():
    if "chip" not in _CLASS:
        _CLASS["chip"] = _chip_class()
    return _CLASS["chip"]


def _groups(sw: Any, strip: Any, lay: Any) -> None:
    """The strip's hook: each owner's group after the Studio's own cards."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel
    from src.ui import theme
    from src.ui.video_studio.scene_strip import CARD_H, _end_tip
    project = getattr(sw, "_project", None)
    links = shown(project)
    if not links:
        return
    Chip = chip_class()
    for link in links:
        name = owner_name(project, link.owner)
        head = QLabel(words.LINKED_HEAD.format(name=name))
        head.setObjectName(HEAD_NAME)
        head.setWordWrap(True)
        head.setFixedWidth(96)
        head.setFixedHeight(CARD_H)
        head.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        head.setStyleSheet(f"color: {theme.color('text-soft')}; padding-top: 4px;")
        head.setToolTip(words.LINKED_TIP.format(name=name))
        from src.ui import subproject_words as sw_words
        sw_words.mark(head)                                  # a name as the writer gave it
        lay.addWidget(head)
        for card in link.cards:
            chip = Chip(card, link.owner, name)
            _end_tip(chip, getattr(strip, "card_tip", None), card)
            chip.chosen = card.id == strip.chosen_id
            chip.clicked.connect(strip.choose)
            chip.menuRequested.connect(strip.menuRequested.emit)
            lay.addWidget(chip)
            strip.linked[card.id] = (link.owner, card)


def linked_line(project: Any, scene: Any) -> str:
    """The end of a linked card's tooltip (B.7's ``card_tip``, extended):
    "From The Storm: read-only here…"; "" for a card of the open Studio."""
    if project is None or scene is None or not getattr(project, "subprojects", None):
        return ""
    try:
        here = getattr(project, "video_studio", None)
        cid = getattr(scene, "id", "")
        if here is not None and here.get_scene(cid) is not None:
            return ""
        okey, _card = _links().find(project, open_key(project), cid)
    except Exception:                                       # noqa: BLE001
        return ""
    if okey is None:
        return ""
    return words.LINKED_TIP.format(name=owner_name(project, okey))


# ── Chosen: read-only ──────────────────────────────────────────────────

def lookup(view: Any, scene_id: str) -> Tuple[Optional[str], Any, str]:
    """(owner key, card, its part's title) for a linked card shown in the
    strip; (None, None, "") for any other id."""
    got = (getattr(view.strip, "linked", None) or {}).get(scene_id)
    project = getattr(view.sw, "_project", None)
    if got is None:
        if project is None or not scene_id:
            return None, None, ""
        try:
            got = _links().find(project, open_key(project), scene_id)
        except Exception:                                   # noqa: BLE001
            got = (None, None)
        if got[0] is None:
            return None, None, ""
    owner, card = got
    title = ""
    try:
        _scope, ch = project.find_chapter_with_scope(card.chapter_id or "")
        title = (getattr(ch, "title", "") or "") if ch is not None else ""
    except Exception:                                       # noqa: BLE001
        pass
    return owner, card, title


def read_only(view: Any, scene: Any, owner: Optional[str]) -> None:
    """A linked card shown: its fields read-only and its tools off; any
    other card: as before."""
    try:
        on = owner is not None and scene is not None
        insp, prompt, preview = view.inspector, view.prompt, view.preview
        for b in (insp.gen_clip, insp.gen_image, insp.edit_btn):
            b.setEnabled(scene is not None and not on)
        prompt.prompt.setReadOnly(on)
        if not on:
            insp.who.body.setProperty("kind_words_meant", False)
        prompt.edit_link.setVisible(not on)
        if on and preview.stack.currentWidget() is preview.empty:
            preview.empty.setText(_esc("Nothing made for this scene yet."))
        note = getattr(insp, "linked_note", None)
        if note is None:
            if not on:
                return
            from PyQt6.QtWidgets import QLabel
            from src.ui import subproject_words as sw_words
            from src.ui import theme
            note = QLabel()
            note.setObjectName(NOTE_NAME)
            note.setWordWrap(True)
            note.setStyleSheet(f"color: {theme.color('text-soft')};")
            sw_words.mark(note)
            insp.layout().insertWidget(0, note)
            insp.linked_note = note
        if on:
            project = getattr(view.sw, "_project", None)
            note.setText(words.LINKED_NOTE.format(name=owner_name(project, owner)))
            _part_line(insp, project, scene)
        note.setVisible(on)
    except Exception as e:                                  # noqa: BLE001 — the view shows the card
        print(f"[linked cards] read only: {e}")


def _part_line(insp: Any, project: Any, scene: Any) -> None:
    """The inspector names a linked card's part in its owner's words
    ("Chapter 1: Cold Case"), not the open subproject's."""
    try:
        insp.show_scene(scene, "", project)
        scope, ch = project.find_chapter_with_scope(scene.chapter_id or "")
        if ch is None:
            return
        from src.ui.video_studio import part_choices
        label = part_choices.part_label(project, scope or MAIN, ch)
        body = insp.who.body
        text = body.text()
        extra = _esc(label)
        body.setText(extra if "No characters or places" in text else f"{text}<br>{extra}")
        body.setProperty("kind_words_meant", True)          # the owner's part, in its words
        insp.gen_clip.setEnabled(False)
        insp.gen_image.setEnabled(False)
        insp.edit_btn.setEnabled(False)
    except Exception as e:                                  # noqa: BLE001
        print(f"[linked cards] part: {e}")


# ── Right-click ────────────────────────────────────────────────────────

def build_menu(view: Any, scene_id: str) -> Any:
    """The linked card's menu (None for any other card)."""
    owner, card, _title = lookup(view, scene_id)
    if owner is None:
        return None
    from PyQt6.QtWidgets import QMenu
    sw = view.sw
    project = getattr(sw, "_project", None)
    name = owner_name(project, owner)
    m = QMenu(view)
    m.setToolTipsVisible(True)
    a = m.addAction(words.OPEN_IN.format(name=name))
    a.setToolTip(words.OPEN_IN.format(name=name))
    a.triggered.connect(lambda _=False: _safe(open_in, sw, owner, scene_id))
    b = m.addAction(words.COPY_HERE)
    b.setToolTip(words.COPY_HERE_TIP)
    b.triggered.connect(lambda _=False: _safe(copy_here, sw, owner, scene_id))
    c = m.addAction(words.REMOVE_LINK)
    c.setToolTip(words.REMOVE_LINK_TIP.format(name=name))
    c.triggered.connect(lambda _=False: _safe(remove, sw, owner, scene_id))
    return m


def menu(view: Any, scene_id: str, pos: Any) -> bool:
    """Show the linked card's menu; False for any other card."""
    m = build_menu(view, scene_id)
    if m is None:
        return False
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is not None:
        m.exec(pos)
    return True


def _safe(fn, *args) -> Any:
    try:
        return fn(*args)
    except Exception as e:                                  # never escape a slot
        print(f"[linked cards] {getattr(fn, '__name__', fn)}: {e}")
        return False


def _mw(sw: Any) -> Any:
    return getattr(sw, "_bring_in_mw", None)


def _flush(mw: Any) -> None:
    from src.ui.video_studio import bring_in_ui
    bring_in_ui._flush(mw)                                  # noqa: SLF001


def _refresh(sw: Any) -> None:
    view = getattr(sw, "studio_view", None)
    if view is not None:
        view.refresh()


def redraw(mw: Any) -> None:
    """The line, the panel, the strip, the status line."""
    from src.ui import studio_own_ui
    studio_own_ui._redraw(mw)                               # noqa: SLF001
    sw = studio_own_ui._sw(mw)                              # noqa: SLF001
    if sw is not None:
        _refresh(sw)


def choose(sw: Any, card_id: str, studio_view: bool = False) -> None:
    """Choose ``card_id`` in the Studio's view (and on the board): the part
    filter set to All where it would hide the card."""
    try:
        if studio_view and getattr(sw, "view_switch", None) is not None:
            sw.view_switch.setCurrentIndex(0)
        view = getattr(sw, "studio_view", None)
        project = getattr(sw, "_project", None)
        st = getattr(project, "video_studio", None)
        card = st.get_scene(card_id) if st is not None else None
        combo = getattr(sw, "_chapter_combo", None)
        if card is not None and combo is not None and sw._active_chapter_id() \
                not in ("", card.chapter_id or ""):         # noqa: SLF001
            combo.setCurrentIndex(0)
        if view is not None:
            view.chosen = card_id
            view.refresh()
            view.strip.choose(card_id)
        if card is not None:
            sw._canvas.select_scene(card_id)                # noqa: SLF001
    except Exception as e:                                  # noqa: BLE001
        print(f"[linked cards] choose: {e}")


def open_in(sw: Any, owner: str, card_id: str) -> bool:
    """Open in The Storm: switch to the owner, the card chosen."""
    mw = _mw(sw)
    project = getattr(sw, "_project", None)
    if mw is None or project is None:
        return False
    if not _links()._here(project, owner):                  # noqa: SLF001
        from src.ui.video_studio import bring_in_ui
        bring_in_ui.tell(mw, words.GONE_DROPPED.format(name=owner_name(project, owner)) + ".")
        return False
    _flush(mw)
    target = None if owner == MAIN else owner
    me = getattr(mw, "manuscript_editor", None)
    from src.ui import studio_own_ui
    if studio_own_ui.open_scope(project) != target:
        if me is None:
            return False
        me.switch_subproject(target)
    sw = studio_own_ui._sw(mw) or sw                        # noqa: SLF001
    try:
        from src.ui import screen_groups
        screen_groups.show(mw, sw)
    except Exception as e:                                  # noqa: BLE001
        print(f"[linked cards] show: {e}")
    choose(sw, card_id)
    return True


def copy_here(sw: Any, owner: str, card_id: str) -> bool:
    """Copy it here: B.7's copy of this one card, under the part the Studio
    shows (or none)."""
    mw = _mw(sw)
    if mw is None:
        return False
    from src.ui.video_studio import bring_in_ui
    part = sw._active_chapter_id() or None                 # noqa: SLF001
    return bring_in_ui.copy_from(mw, owner, [card_id], part)


def ask(mw: Any, text: str) -> bool:
    from src.ui import subproject_plot_ui
    return subproject_plot_ui.ask(mw, words.REMOVE_TITLE, text, words.REMOVE_LINK)


def _entry(project: Any, owner: str) -> Optional[Dict[str, Any]]:
    return next((e for e in _links().links(project, open_key(project)) if e.get("from") == owner),
                None)


def remove(sw: Any, owner: str, card_id: str, asking: bool = True) -> bool:
    """Remove the link: this card's, or the whole link when it is "all".
    Asked first; no card and no file is deleted."""
    mw = _mw(sw)
    project = getattr(sw, "_project", None)
    if project is None:
        return False
    entry = _entry(project, owner)
    if entry is None:
        return False
    whole = entry.get("all") is True
    name = owner_name(project, owner)
    if whole:
        n = sum(link.count() for link in read(project) if link.owner == owner)
        text = words.REMOVE_ALL.format(name=name, cards=words.plain_cards_word(n))
    else:
        _o, card, _t = lookup(sw.studio_view, card_id) if getattr(sw, "studio_view", None) \
            else (None, None, "")
        text = words.REMOVE_ONE.format(card=getattr(card, "name", "") or "(unnamed)", name=name)
    if asking and not ask(mw, text):
        return False
    ok = _links().unlink(project, open_key(project), owner, None if whole else [card_id])
    if ok and mw is not None:
        redraw(mw)
        _say(mw, words.REMOVED.format(name=name))
    elif ok:
        _refresh(sw)
    return ok


def _say(mw: Any, text: str) -> None:
    try:
        mw.statusBar().showMessage(text, 8000)
    except Exception:                                       # noqa: BLE001
        pass


# ── The quiet line: linked cards no longer there ───────────────────────

def gone_words(project: Any) -> Tuple[str, Optional[Any]]:
    """(the line's rich text, its link) for the first link with cards no
    longer there; ("", None) when there is none."""
    for link in read(project):
        name = owner_name(project, link.owner)
        if not link.here:
            text = words.GONE_DROPPED.format(name=name)
        elif link.gone:
            text = words.GONE_LINE.format(cards=words.gone_words(len(link.gone)), name=name)
        else:
            continue
        return (f"{_esc(text)} · <a href='unlink_gone'>{_esc(words.REMOVE_LINK)}</a>", link)
    return "", None


def fill_gone(sw: Any, line: Any, project: Any) -> bool:
    """The Studio's one line, when a linked card is gone (after B.6's offer,
    before B.3's line). True when it took the line."""
    try:
        text, _link = gone_words(project)
    except Exception as e:                                  # noqa: BLE001
        print(f"[linked cards] gone: {e}")
        return False
    if not text:
        return False
    if line.text() != text:
        line.setText(text)
    line.setVisible(True)
    return True


def remove_gone(mw: Any, asking: bool = True) -> bool:
    """The line's Remove the link: the gone cards' ids (or a dropped
    owner's whole link) taken out. Asked first; nothing is deleted."""
    project = getattr(mw, "current_project", None)
    _text, link = gone_words(project)
    if link is None:
        return False
    name = owner_name(project, link.owner)
    if not link.here:
        text, ids = words.REMOVE_DROPPED.format(name=name), None
    else:
        text, ids = words.REMOVE_GONE.format(cards=words.plain_cards_word(len(link.gone)),
                                             name=name), list(link.gone)
    if asking and not ask(mw, text):
        return False
    ok = _links().unlink(project, open_key(project), link.owner, ids)
    if ok:
        redraw(mw)
    return ok


# ── The Board's side panel ─────────────────────────────────────────────

def panel(sw: Any) -> Any:
    """The side panel's "Linked cards" box (made once, hidden)."""
    box = getattr(sw, "linked_panel", None)
    if _alive(box):
        return box
    from PyQt6.QtWidgets import QGroupBox, QVBoxLayout
    status = getattr(sw, "_backend_status", None)
    info = status.parentWidget() if status is not None else None
    side = info.parentWidget() if info is not None else None
    lay = side.layout() if side is not None else None
    if lay is None:
        return None
    box = QGroupBox(words.LINKED_PANEL_TITLE)
    box.setObjectName(PANEL_NAME)
    QVBoxLayout(box)
    box.setVisible(False)
    lay.insertWidget(0, box)
    sw.linked_panel = box
    return box


def fill_panel(sw: Any, project: Any) -> None:
    """"From The Storm · 6 cards" for each owner; hidden where nothing is
    linked."""
    box = panel(sw)
    if box is None:
        return
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel
    from src.ui import subproject_words as sw_words
    from src.ui import theme
    lay = box.layout()
    while lay.count():
        w = lay.takeAt(0).widget()
        if w is not None:
            w.hide()
            w.deleteLater()
    links = shown(project)
    for link in links:
        name = owner_name(project, link.owner)
        text = words.LINKED_PANEL.format(name=name, cards=words.plain_cards_word(link.count()))
        lab = QLabel(f"<a href='{_esc(link.owner)}' style='color:{theme.color('link-ink')}'>"
                     f"{_esc(text)}</a>")
        lab.setTextFormat(Qt.TextFormat.RichText)
        lab.setWordWrap(True)
        lab.setToolTip(words.LINKED_PANEL_TIP.format(name=name))
        sw_words.mark(lab)
        lab.linkActivated.connect(lambda href, s=sw, w=lab: _safe(panel_menu, s, href, w, True))
        lay.addWidget(lab)
    box.setVisible(bool(links))


def panel_menu(sw: Any, owner: str, anchor: Any = None, run: bool = False) -> Any:
    """The owner's linked cards; choosing one shows it in the Studio view."""
    from PyQt6.QtWidgets import QMenu
    project = getattr(sw, "_project", None)
    link = next((x for x in shown(project) if x.owner == owner), None)
    if link is None:
        return None
    m = QMenu(anchor or sw)
    for card in link.cards:
        a = m.addAction(card.name or "(unnamed)")
        a.triggered.connect(lambda _=False, cid=card.id: choose(sw, cid, studio_view=True))
    if run and anchor is not None:
        from PyQt6.QtCore import QPoint
        m.exec(anchor.mapToGlobal(QPoint(0, anchor.height())))
    return m


def show_on(sw: Any, project: Any) -> None:
    """With the Studio's line (``studio_own_ui.show_on``): the side panel."""
    try:
        fill_panel(sw, project)
    except Exception as e:                                  # noqa: BLE001
        print(f"[linked cards] panel: {e}")


# ── Link, from Bring in…'s box ─────────────────────────────────────────

def _holder(mw: Any) -> Any:
    me = getattr(mw, "manuscript_editor", None)
    return me if me is not None else mw


def link_from(mw: Any, scope: Any, card_ids: Optional[List[str]]) -> bool:
    """Link the cards ``card_ids`` of the Studio ``scope`` (None: all of
    them, new ones too) into the open Studio; shown in the strip; the
    status bar's line with Undo until the writer saves."""
    project = getattr(mw, "current_project", None)
    if project is None or scope is None:
        return False
    if card_ids is not None and not card_ids:
        return False
    sl = _links()
    key = open_key(project)
    why = sl.why_not(project, key, scope)
    from src.ui.video_studio import bring_in_ui
    if why:
        reason = {"unsaved": "Save the project first, so the link can be kept beside it.",
                  "self": "These cards are already in this Studio.",
                  "owner": "That Studio is no longer in the project.",
                  "one": "The project has one subproject."}.get(why, why)
        bring_in_ui.tell(mw, words.NOT_LINKED.format(why=reason))
        return False
    _flush(mw)
    before = sl.stored(project)
    if not sl.link(project, key, scope, None if card_ids is None else list(card_ids)):
        bring_in_ui.tell(mw, words.NOT_LINKED.format(
            why="The file beside the project could not be written."))
        return False
    redraw(mw)
    name = owner_name(project, sl.studio_key(project, scope))
    text = (words.LINKED_ALL.format(name=name) if card_ids is None else
            words.LINKED.format(cards=words.plain_cards_word(len(card_ids)), name=name))
    _holder(mw)._card_link_last = {"project": project, "before": before, "name": name}
    from src.ui import studio_own_ui, subproject_plot_ui
    sw = studio_own_ui._sw(mw)                              # noqa: SLF001
    view = getattr(sw, "studio_view", None) if sw is not None else None
    if view is not None:
        have = list(getattr(view.strip, "linked", None) or {})
        first = next((cid for cid in (card_ids or []) if cid in have), None) or \
            next((cid for cid in have if (card_ids is None or cid in card_ids)), None)
        if first is not None:
            choose(sw, first)
    subproject_plot_ui._announce(mw, text, _undo_marked(mw))   # noqa: SLF001
    return True


def _undo_marked(mw: Any):
    fn = lambda: run_undo(mw)                               # noqa: E731
    fn._card_link = True
    return fn


def _last(mw: Any) -> Optional[Dict[str, Any]]:
    last = getattr(_holder(mw), "_card_link_last", None)
    if not last or last.get("project") is not getattr(mw, "current_project", None):
        return None
    return last


def undo_available(mw: Any) -> bool:
    return _last(mw) is not None


def run_undo(mw: Any) -> bool:
    """Take the link away again (nothing was copied; nothing is deleted)."""
    last = _last(mw)
    if last is None:
        return False
    _links().restore(last["project"], last["before"])
    _holder(mw)._card_link_last = None
    redraw(mw)
    said = words.LINKS_UNDONE.format(name=last["name"])
    tree = getattr(getattr(mw, "manuscript_editor", None), "manuscript_tree", None)
    try:
        if tree is not None:
            tree.announce(said, undo=False)
        else:
            mw.statusBar().showMessage(said, 8000)
    except Exception as e:                                  # noqa: BLE001
        print(f"[linked cards] status: {e}")
    return True


def forget(manuscript_editor: Any) -> None:
    """The writer saved: the link is no longer offered for Undo."""
    last = getattr(manuscript_editor, "_card_link_last", None)
    if not last:
        return
    manuscript_editor._card_link_last = None
    tree = getattr(manuscript_editor, "manuscript_tree", None)
    fn = getattr(tree, "_undo_fn", None)
    if tree is not None and getattr(fn, "_card_link", False):
        tree._hide_notice()                                 # noqa: SLF001


# ── The deck editor: linked cards as segments ──────────────────────────

def _scope_of(project: Any, studio: Any) -> Optional[str]:
    from src.models import subproject_studios as sps
    try:
        return sps.scope_of_studio(project, studio)
    except Exception:                                       # noqa: BLE001
        return None


def offered(project: Any, studio: Any) -> List[Any]:
    """The links into the deck's Studio that have cards."""
    scope = _scope_of(project, studio)
    if scope is None or not getattr(project, "subprojects", None):
        return []
    try:
        return [x for x in _links().read(project, scope) if x.here and x.cards]
    except Exception as e:                                  # noqa: BLE001
        print(f"[linked cards] deck: {e}")
        return []


def deck_cards(project: Any, studio: Any, deck: Any, scenes: List[Any]) -> List[Any]:
    """The cards a deck's segments name that are not among ``scenes``,
    found in every Studio (a linked card is its owner's; read-only here).
    A segment whose card is gone finds nothing and shows as missing."""
    if deck is None:
        return []
    from src.models import subproject_studios as sps
    have = {s.id for s in scenes}
    out: List[Any] = []
    for seg in getattr(deck, "segments", None) or []:
        cid = getattr(seg, "scene_id", None)
        if not cid or cid in have:
            continue
        try:
            _scope, card = sps.find_card(project, cid)
        except Exception:                                   # noqa: BLE001
            card = None
        if card is not None:
            out.append(card.model_copy(deep=True))          # never changed from here
            have.add(cid)
    return out


def deck_tools(dlg: Any, project: Any, studio: Any) -> Any:
    """"＋ Card…" beside the deck editor's segment buttons, only where this
    Studio links cards: this Studio's cards, then each owner's, grouped."""
    try:
        links = offered(project, studio)
        if not links:
            return None
        from PyQt6.QtWidgets import QLayout, QMenu, QPushButton
        add_file = getattr(dlg, "_add_file_btn", None)
        row = None
        for lay in kids(dlg, QLayout):
            if add_file is not None and lay.indexOf(add_file) >= 0:
                row = lay
                break
        btn = QPushButton(words.DECK_ADD)
        btn.setObjectName(DECK_BUTTON)
        btn.setToolTip(words.DECK_ADD_TIP)
        m = QMenu(btn)
        m.setToolTipsVisible(True)
        own = list(getattr(studio, "scenes", None) or [])
        head = m.addAction(words.DECK_OWN)
        head.setEnabled(False)
        for s in own:
            a = m.addAction(f"   {s.name or '(unnamed)'}")
            a.triggered.connect(lambda _=False, c=s: add_segment(dlg, c))
        for link in links:
            m.addSeparator()
            h = m.addAction(words.LINKED_HEAD.format(name=owner_name(project, link.owner)))
            h.setEnabled(False)
            for card in link.cards:
                a = m.addAction(f"   {card.name or '(unnamed)'}")
                a.triggered.connect(lambda _=False, c=card: add_segment(dlg, c))
        btn.setMenu(m)
        if row is not None:
            row.addWidget(btn)
        dlg.add_card_btn = btn
        return btn
    except Exception as e:                                  # noqa: BLE001 — the editor as before
        print(f"[linked cards] deck tools: {e}")
        return None


def add_segment(dlg: Any, card: Any) -> Any:
    """A segment for ``card`` at the end of the deck (it keeps the card's
    id, ``scene_id``)."""
    from src.video_studio.models import ChapterDeckSegment
    deck = dlg._deck
    if all(s.id != card.id for s in dlg._chapter_scenes):
        dlg._chapter_scenes.append(card)
    first = not deck.segments
    seg = ChapterDeckSegment(
        scene_id=card.id, label=card.name or f"Scene {len(deck.segments) + 1}",
        transition_in="cut" if first else deck.transition_default,
        transition_seconds=0.0 if first else deck.transition_seconds_default,
        order=len(deck.segments))
    deck.segments.append(seg)
    dlg._refresh_segments()
    return seg


# ── Install (from ``bring_in_ui.install``) ─────────────────────────────

def install_on(sw: Any) -> None:
    try:
        view = getattr(sw, "studio_view", None)
        if view is not None:
            view.strip.linked_groups = lambda strip, lay, s=sw: _groups(s, strip, lay)
        panel(sw)
    except Exception as e:                                  # noqa: BLE001
        print(f"[linked cards] not installed: {e}")
