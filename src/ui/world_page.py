"""World arranged as the mock ``story_worldbuilding_factions`` (piece N.16).

In both themes. The writer, 2 Dec: "the stitch docs are much more
compelling", and: "to switch between sections (e.g. factions, places and
landmarks) we still need a dropdown". So:

* **The Section dropdown** stays the way to switch sections; each entry
  shows its count ("Factions (5)"); it is no wider than it needs.
* In each section whose widget is a list with an editor (Factions,
  Places & Landmarks, Mythology, Technology, Flora, Fauna, Magic Systems,
  Climate Presets, Military, Economy): the elements as **cards**
  (a tile with its picture or its first letter, the name, its type, one
  line of description, its facts), and **the chosen one shown at the
  right** (``ElementDetail``): its picture large where it has one, name,
  type, up to four facts, its description, its relations as links that
  choose that element, "named N times in M chapters" from the text, and
  **Edit**, which opens today's editor (the writer's answer to N.16 (b)).
  Double-click on a card opens the editor as before.
* Culture (its editor sits beside its list already), Star Systems, History & Timeline, Power Hierarchies, Politics,
  Government, Justice, Services, Maps and the Encyclopedia keep their own
  views (restyled by the shared parts only).

Notes and anything private are shown where they are today (in the
editor), not in the detail. Nothing stored; nothing removed or renamed.
"""

from __future__ import annotations

import html
import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath
from PyQt6.QtWidgets import (
    QBoxLayout, QHBoxLayout, QLabel, QListWidget, QStyle, QStyledItemDelegate,
    QVBoxLayout, QWidget,
)

from src.ui import theme
from src.ui.seen import word_ink

SPECS: Dict[str, Tuple[str, str]] = {          # builder class → (main list, edit method)
    "FactionBuilderWidget": ("faction_list", "_edit_faction"),
    "PlaceBuilderWidget": ("list_widget", "_edit_place"),
    "MythologyBuilderWidget": ("myth_list", "_edit_myth"),
    "TechnologyBuilderWidget": ("tech_list", "_edit_technology"),
    "FloraBuilderWidget": ("list_widget", "_edit_flora"),
    "FaunaBuilderWidget": ("list_widget", "_edit_fauna"),
    "MagicSystemBuilderWidget": ("list_widget", "_edit_magic_system"),
    "ClimatePresetBuilderWidget": ("preset_list", "_edit_preset"),
    "MilitaryBuilderWidget": ("army_list", "_edit_army"),
    "EconomyBuilderWidget": ("list_widget", "_edit_economy"),
}
SKIP_FACT = {"id", "name", "description", "notes", "created_at", "updated_at", "image_path",
             "planet_image_path", "map_image_path", "icon", "secret", "private_notes"}
PICTURES = ("image_path", "planet_image_path", "map_image_path")


def _c(token: str) -> str:
    return theme.color(token)


def _say(text: str, widget: Any = None) -> str:
    try:
        from src.models import project_kind as pk
        project = getattr(widget.window(), "current_project", None) if widget is not None else None
        return pk.say(project, text)
    except Exception:
        return text


# ── Finding things ───────────────────────────────────────────────────────

def element_by_id(builder: Any, eid: str) -> Optional[Any]:
    """The element with ``eid`` in any list the builder holds."""
    if not eid:
        return None
    for v in vars(builder).values():
        if isinstance(v, list) and v and hasattr(v[0], "id"):
            for e in v:
                if getattr(e, "id", None) == eid:
                    return e
    return None


def elements(builder: Any, lst: QListWidget) -> List[Any]:
    """The builder's list of elements (the one the list's rows name)."""
    ids = {lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(lst.count())}
    best: List[Any] = []
    for v in vars(builder).values():
        if isinstance(v, list) and v and hasattr(v[0], "id") and hasattr(v[0], "name"):
            if not ids or any(getattr(e, "id", None) in ids for e in v):
                if len(v) > len(best):
                    best = v
    return best


def type_of(e: Any) -> str:
    for k, v in vars(e).items():
        if k.endswith("_type") and v:
            return str(getattr(v, "value", v)).replace("_", " ").title()
    return ""


def facts(e: Any, limit: int = 4) -> List[Tuple[str, str]]:
    out = []
    for k, v in vars(e).items():
        if k in SKIP_FACT or k.endswith("_type") or k.startswith("_"):
            continue
        if isinstance(v, str) and v.strip() and len(v) <= 48 and "\n" not in v:
            out.append((k.replace("_", " ").title(), v.strip()))
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and v:
            out.append((k.replace("_", " ").title(), f"{v:g}" if isinstance(v, float) else str(v)))
        if len(out) >= limit:
            break
    return out


def picture(e: Any) -> str:
    for k in PICTURES:
        p = getattr(e, k, None)
        if p:
            return str(p)
    return ""


def relations(builder: Any, e: Any) -> List[Tuple[str, str, str]]:
    """``[(word, id, name)]`` for an element's allies and enemies (ids or
    names in the record), as far as the builder can name them."""
    out = []
    for word, attr in (("ally", "allies"), ("enemy", "enemies")):
        for ref in getattr(e, attr, None) or []:
            other = element_by_id(builder, ref)
            if other is None:
                for v in vars(builder).values():
                    if isinstance(v, list) and v and hasattr(v[0], "name"):
                        other = next((x for x in v if getattr(x, "name", None) == ref), None)
                        if other is not None:
                            break
            if other is not None:
                out.append((word, other.id, other.name))
    return out


def named_in_text(name: str, chapters: List[Any]) -> Tuple[int, int, str]:
    """(times, chapters, first chapter's id) the text names ``name``."""
    if not name.strip():
        return 0, 0, ""
    rx = re.compile(r"(?<!\w)" + re.escape(name.strip()) + r"(?!\w)", re.I)
    times = n_ch = 0
    first = ""
    for ch in chapters:
        k = len(rx.findall(getattr(ch, "content", "") or ""))
        if k:
            times += k
            n_ch += 1
            first = first or getattr(ch, "id", "")
    return times, n_ch, first


# ── Cards ────────────────────────────────────────────────────────────────

class CardDelegate(QStyledItemDelegate):
    H = 74

    def __init__(self, element_of: Callable[[str], Any], parent=None):
        super().__init__(parent)
        self.element_of = element_of

    def sizeHint(self, option, index):                       # noqa: N802 (Qt)
        return QSize(1, self.H)                # as wide as the list: never scrolls sideways

    def paint(self, painter, option, index):                  # noqa: N802 (Qt)
        e = self.element_of(index.data(Qt.ItemDataRole.UserRole))
        if e is None:
            return super().paint(painter, option, index)
        from src.ui import fonts
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = option.rect.adjusted(2, 3, -2, -3)
        chosen = bool(option.state & QStyle.StateFlag.State_Selected)
        painter.setPen(QColor(_c("primary") if chosen else _c("border")))
        painter.setBrush(QColor(theme.tint(_c("primary"), 0.10, "card") if chosen else _c("card")))
        painter.drawRoundedRect(r, 8, 8)
        tile = QRect(r.left() + 10, r.top() + 10, 44, 44)
        from src.ui.characters_page import avatar
        pm = avatar(picture(e), 88)
        clip = QPainterPath()
        clip.addRoundedRect(tile.x(), tile.y(), tile.width(), tile.height(), 6, 6)
        if pm is not None:
            painter.save()
            painter.setClipPath(clip)
            painter.drawPixmap(tile, pm)
            painter.restore()
        else:
            painter.fillPath(clip, QColor(theme.tint(_c("primary"), 0.22, "card")))
            f = QFont(option.font)
            f.setWeight(QFont.Weight.Bold)
            painter.setFont(f)
            painter.setPen(QColor(_c("text")))
            painter.drawText(tile, int(Qt.AlignmentFlag.AlignCenter), (e.name or "?")[:1].upper())
        x = tile.right() + 12
        w = r.right() - x - 10
        name_font = QFont(option.font)
        name_font.setWeight(QFont.Weight.DemiBold)
        nfm = QFontMetrics(name_font)
        kind = type_of(e)
        mono = QFont(fonts.family("metric"))
        mono.setPixelSize(fonts.px("metric"))
        mfm = QFontMetrics(mono)
        kind_w = mfm.horizontalAdvance(kind) + 12 if kind else 0
        painter.setFont(name_font)
        painter.setPen(QColor(_c("text")))
        painter.drawText(QRect(x, r.top() + 8, w - kind_w - 6, nfm.height()),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                         nfm.elidedText(e.name or "", Qt.TextElideMode.ElideRight, w - kind_w - 6))
        if kind:
            chip = QRect(r.right() - kind_w - 10, r.top() + 9, kind_w, mfm.height() + 2)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.tint(_c("primary"), 0.18, "card")))
            painter.drawRoundedRect(chip, 3, 3)
            painter.setFont(mono)
            painter.setPen(QColor(word_ink("primary-text")))
            painter.drawText(chip, int(Qt.AlignmentFlag.AlignCenter), kind)
        painter.setFont(option.font)
        painter.setPen(QColor(_c("ink_soft")))
        desc = (getattr(e, "description", "") or "").replace("\n", " ")
        fm = option.fontMetrics
        painter.drawText(QRect(x, r.top() + 10 + nfm.height(), w, fm.height()),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                         fm.elidedText(desc, Qt.TextElideMode.ElideRight, w))
        line = " · ".join(v for _k, v in facts(e, 3))
        rel = getattr(e, "allies", None), getattr(e, "enemies", None)
        if rel[0] or rel[1]:
            bits = []
            if rel[0]:
                bits.append(f"{len(rel[0])} all{'ies' if len(rel[0]) != 1 else 'y'}")
            if rel[1]:
                bits.append(f"{len(rel[1])} enem{'ies' if len(rel[1]) != 1 else 'y'}")
            line = " · ".join(x for x in (line, ", ".join(bits)) if x)
        painter.setFont(mono)
        painter.setPen(QColor(word_ink("text-faint") if not chosen else _c("ink_soft")))
        painter.drawText(QRect(x, r.bottom() - mfm.height() - 6, w, mfm.height()),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                         mfm.elidedText(line, Qt.TextElideMode.ElideRight, w))
        painter.restore()


# ── The chosen element ───────────────────────────────────────────────────

class ElementDetail(QWidget):
    def __init__(self, builder: Any, lst: QListWidget, edit: Callable[[], None],
                 chapters: Callable[[], List[Any]], parent=None):
        super().__init__(parent)
        from src.ui.ui_kit import card
        self.builder, self.lst, self.edit, self.chapters = builder, lst, edit, chapters
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.head = card()
        hl = self.head.layout()
        top = QHBoxLayout()
        self.pic = QLabel()
        self.pic.setFixedSize(96, 96)
        self.pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pic.setStyleSheet(f"background: {_c('field')}; border-radius: 8px;"
                               f" color: {_c('ink_soft')};")
        top.addWidget(self.pic, 0, Qt.AlignmentFlag.AlignTop)
        words = QVBoxLayout()
        self.kind = QLabel("")
        self.kind.setTextFormat(Qt.TextFormat.RichText)
        words.addWidget(self.kind)
        self.name = QLabel("")
        self.name.setProperty("heading", True)
        self.name.setWordWrap(True)
        words.addWidget(self.name)
        self.in_text = QLabel("")
        self.in_text.setTextFormat(Qt.TextFormat.RichText)
        self.in_text.linkActivated.connect(self._go_text)
        words.addWidget(self.in_text)
        top.addLayout(words, 1)
        # A link, not a second button: the row above already has Edit (rule 13).
        self.edit_btn = QLabel(f"<a href='edit' style='color:{_c('link-ink')}'>Edit…</a>")
        self.edit_btn.setTextFormat(Qt.TextFormat.RichText)
        self.edit_btn.setToolTip("Edit: open this element's editor (as a double-click does).")
        self.edit_btn.linkActivated.connect(lambda _h: self.edit())
        top.addWidget(self.edit_btn, 0, Qt.AlignmentFlag.AlignTop)
        hl.addLayout(top)
        self.facts = QLabel("")
        self.facts.setTextFormat(Qt.TextFormat.RichText)
        self.facts.setWordWrap(True)
        hl.addWidget(self.facts)
        lay.addWidget(self.head)
        self.body = card()
        self.desc = QLabel("")
        self.desc.setWordWrap(True)
        self.desc.setTextFormat(Qt.TextFormat.PlainText)
        self.body.layout().addWidget(self.desc)
        self.rel = QLabel("")
        self.rel.setTextFormat(Qt.TextFormat.RichText)
        self.rel.setWordWrap(True)
        self.rel.linkActivated.connect(self._go_relation)
        self.body.layout().addWidget(self.rel)
        lay.addWidget(self.body)
        self.big = QLabel()
        self.big.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.big.setVisible(False)
        lay.addWidget(self.big)
        lay.addStretch(1)
        self._first_chapter = ""
        self.show_element(None)

    def show_element(self, e: Any) -> None:
        on = e is not None
        self.edit_btn.setEnabled(on)
        self.body.setVisible(on)
        self.pic.setVisible(on)
        if not on:
            self.kind.setText("")
            self.name.setText("")
            self.in_text.setText(f"<span style='color:{_c('ink_soft')}'>Choose one in the "
                                 "list to see it here.</span>")
            self.facts.setText("")
            self.pic.setText("")
            self.pic.setPixmap(__import__("PyQt6.QtGui", fromlist=["QPixmap"]).QPixmap())
            self.big.setVisible(False)
            return
        kind = type_of(e)
        self.kind.setText(f"<span style='color:{word_ink('primary-text')}'>{html.escape(kind)}</span>"
                          if kind else "")
        self.name.setText(e.name or "")
        times, n_ch, first = named_in_text(e.name or "", self.chapters())
        self._first_chapter = first
        if times:
            self.in_text.setText(_say(
                f"<a href='go' style='color:{_c('link-ink')}'>Named {times} time"
                f"{'s' if times != 1 else ''} in {n_ch} chapter{'s' if n_ch != 1 else ''}</a>",
                self))
        else:
            self.in_text.setText(_say(f"<span style='color:{_c('ink_soft')}'>Never named in "
                                      "the manuscript</span>", self))
        cells = "".join(
            f"<td style='padding:4px 18px 0 0'><span style='color:{_c('ink_soft')};"
            f" font-size:10px'>{html.escape(k.upper())}</span><br>{html.escape(v)}</td>"
            for k, v in facts(e))
        self.facts.setText(f"<table><tr>{cells}</tr></table>" if cells else "")
        from src.ui.characters_page import avatar
        path = picture(e)
        pm = avatar(path, 192)
        if pm is not None:
            self.pic.setPixmap(pm.scaled(96, 96, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                         Qt.TransformationMode.SmoothTransformation))
            self.big.setPixmap(pm.scaledToWidth(min(560, max(240, self.width() - 40)),
                                                Qt.TransformationMode.SmoothTransformation))
            self.big.setVisible(True)
        else:
            self.pic.setPixmap(__import__("PyQt6.QtGui", fromlist=["QPixmap"]).QPixmap())
            self.pic.setText((e.name or "?")[:1].upper())
            self.big.setVisible(False)
        self.desc.setText(getattr(e, "description", "") or "")
        rels = relations(self.builder, e)
        colour = {"ally": "ok-words", "enemy": "error-words"}
        self.rel.setText(" · ".join(
            f"<a href='{rid}' style='color:{word_ink(colour[w])}; text-decoration:none'>"
            f"{html.escape(name)} ({w})</a>" for w, rid, name in rels))
        self.rel.setVisible(bool(rels))

    def _go_relation(self, rid: str) -> None:
        for i in range(self.lst.count()):
            if self.lst.item(i).data(Qt.ItemDataRole.UserRole) == rid:
                self.lst.setCurrentRow(i)
                return

    def _go_text(self, _href: str) -> None:
        w = self.window()
        if self._first_chapter and hasattr(w, "_navigate_to_passage"):
            try:
                w._navigate_to_passage(self._first_chapter, self.name.text())
            except Exception as e:
                print(f"[world page] go to: {e}")


# ── Putting it on the screen ─────────────────────────────────────────────

def _layout_holding(layout: Any, widget: Any):
    if layout is None:
        return None
    if layout.indexOf(widget) >= 0:
        return layout
    for i in range(layout.count()):
        inner = layout.itemAt(i).layout()
        found = _layout_holding(inner, widget) if inner is not None else None
        if found is not None:
            return found
    return None


def dress_builder(builder: Any, chapters: Callable[[], List[Any]]) -> Optional[ElementDetail]:
    spec = SPECS.get(type(builder).__name__)
    if spec is None:
        return None
    lst = getattr(builder, spec[0], None)
    edit = getattr(builder, spec[1], None)
    if lst is None or edit is None:
        return None
    lay = _layout_holding(builder.layout(), lst)
    if lay is None:
        return None
    from src.ui.revise_look import _columns
    lst.setItemDelegate(CardDelegate(lambda eid: element_by_id(builder, eid), lst))
    lst.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    lst.setSpacing(2)
    lst.setMouseTracking(True)
    detail = ElementDetail(builder, lst, edit, chapters)
    at = lay.indexOf(lst)
    lay.removeWidget(lst)
    holder = QWidget()
    row = QBoxLayout(QBoxLayout.Direction.LeftToRight, holder)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(14)
    row.addWidget(lst, 42)
    row.addWidget(detail, 58)
    lay.insertWidget(at, holder, 1)
    keeper = _columns(holder, row, [42, 58])
    k = getattr(holder, "_columns_keeper", None)
    if k is not None:
        k.least = 900
        k.fit()

    def chosen(*_):
        from PyQt6 import sip
        if sip.isdeleted(lst) or sip.isdeleted(detail):
            return
        item = lst.currentItem()
        detail.show_element(element_by_id(builder, item.data(Qt.ItemDataRole.UserRole))
                            if item is not None else None)
    lst.currentItemChanged.connect(chosen)
    from src.ui.kept import kept
    lst.model().modelReset.connect(kept(lst, chosen))
    lst.model().rowsInserted.connect(kept(lst, chosen))

    # A.1 part 1: when the list is filled again (a chat change, a load), the
    # same element stays chosen, by id, so a renamed one keeps its place.
    was = {"id": None}

    def note(current, _previous=None):           # the last one the writer chose
        if current is not None:
            was["last"] = current.data(Qt.ItemDataRole.UserRole)
    lst.currentItemChanged.connect(note)

    def before_reset():
        if was.get("last"):
            was["id"] = was["last"]

    def again():
        from PyQt6 import sip
        if sip.isdeleted(lst) or not was["id"]:
            return
        for i in range(lst.count()):
            if lst.item(i).data(Qt.ItemDataRole.UserRole) == was["id"]:
                lst.setCurrentRow(i)
                break
        was["id"] = None
    from PyQt6.QtCore import QTimer
    lst.model().modelAboutToBeReset.connect(kept(lst, before_reset))
    lst.model().modelReset.connect(kept(lst, lambda: QTimer.singleShot(0, again)))
    builder.element_detail = detail
    from src.ui import world_as_of; world_as_of.install(detail)  # PC.9: As of ▾
    from src.ui import over_the_story; over_the_story.install_detail(detail)  # PC.12: Over the story
    return detail


def counts(widget: Any) -> None:
    """Each Section entry with its count: "Factions (5)"."""
    combo = getattr(widget, "section_combo", None)
    stack = getattr(widget, "stack", None)
    if combo is None or stack is None:
        return
    names = getattr(widget, "_section_names", None)
    if names is None:
        names = [combo.itemText(i) for i in range(combo.count())]
        widget._section_names = names
    for i, base in enumerate(names):
        n = count_of(_builder_in(stack.widget(i)))
        combo.setItemText(i, f"{base} ({n})" if n is not None else base)


OWN = ("cultures", "star_systems", "events", "hierarchies", "political_systems", "systems", "maps")


def count_of(builder: Any) -> Optional[int]:
    """How many elements a section holds: its list's rows for the card
    sections; its own stored list for the rest; None (no count shown)
    where it has no list of its own (the Encyclopedia gathers others')."""
    if builder is None:
        return None
    spec = SPECS.get(type(builder).__name__)
    lst = getattr(builder, spec[0], None) if spec else None
    if lst is not None:
        return lst.count()
    for name in OWN:
        v = getattr(builder, name, None)
        if isinstance(v, list):
            return len(v)
    return None


def _builder_in(page: Any) -> Any:
    if page is None:
        return None
    w = page.widget() if hasattr(page, "widget") and callable(page.widget) else page
    return w


def install(widget: Any) -> None:
    """World as the mock (both themes): counts, cards and the detail."""
    try:
        combo = getattr(widget, "section_combo", None)
        if combo is not None:
            combo.setSizeAdjustPolicy(combo.SizeAdjustPolicy.AdjustToContents)
            combo.setMaximumWidth(360)

        def chapters():
            w = widget.window()
            project = getattr(w, "current_project", None) or getattr(widget, "_project", None)
            try:
                ms = project.get_main_manuscript()
            except Exception:
                ms = getattr(project, "manuscript", None)
            return list(getattr(ms, "chapters", None) or [])
        stack = getattr(widget, "stack", None)
        for i in range(stack.count() if stack is not None else 0):
            b = _builder_in(stack.widget(i))
            if b is not None:
                dress_builder(b, chapters)
                sig = getattr(b, "content_changed", None)
                if sig is not None:
                    sig.connect(lambda *_: counts(widget))
        counts(widget)
    except Exception as e:                       # World stays as it was
        print(f"[world page] {e}")
