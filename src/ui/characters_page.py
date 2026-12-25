"""Characters arranged as the mock ``story_characters_codex`` (piece N.16).

In both themes (the writer, 2 Dec: "the stitch docs are much more
compelling"; Characters and World rebuilt as their mocks, with the
features they show where the app can honestly have them, nothing dropped).

The list (``list_tools``, one call line in ``CharactersWidget``):
* a **search box** over the list: filters by name, role, traits or any
  story field of the record (never by a secret or the private notes);
* the **count** ("4 characters", the kind's word);
* each row with the character's **picture as a small round thumbnail**
  (the project's own ``image_path``; initials when there is none), the
  name, and the role under it;
* Add on its own row, Remove and Strengthen side by side under it.

A character's page (``dress``, one call line at the end of
``CharacterWidget._init_ui``):
* a **header strip**: the name, the role and the arc type as chips, and at
  the right the page's own actions (🎤 Interview…, 🔎 Who knows what ▸,
  🤝 How they see ▸: moved there from the page's foot);
* a **jump row**: each card's name; a click scrolls the page to it;
* each card's **small tag** at its top right (PORTRAIT, IDENTITY…);
* **Character Image**: the picture at the left, Upload, Generate, the
  type, the progress and the status beside it;
* the short cards **two across** from 1200 px (Story Arc Engine beside
  Character Depth; Love Interests beside Notes).

Nothing stored; no field, button or menu removed or renamed.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QEvent, QObject, QRect, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import (
    QBoxLayout, QHBoxLayout, QLabel, QLineEdit, QStyle, QStyledItemDelegate, QVBoxLayout,
    QWidget,
)

from src.ui import theme
from src.ui.kind_words import kids
from src.ui.seen import word_ink

TAGS = (("Character Image", "PORTRAIT"), ("Basic Information", "IDENTITY"),
        ("Physical Description", "APPEARANCE"), ("Personality Arc", "ARC"),
        ("Personality", "PSYCHOLOGY"), ("Backstory", "HISTORY"),
        ("Story Arc Engine", "ENGINE"), ("Character Depth", "DEPTH"),
        ("Love Interests", "BONDS"), ("Notes", "NOTES"))
JUMP = (("Character Image", "Image"), ("Basic Information", "Basics"),
        ("Physical Description", "Appearance"), ("Personality", "Personality"),
        ("Personality Arc", "Arc"), ("Backstory", "Backstory"),
        ("Story Arc Engine", "Engine"), ("Character Depth", "Depth"),
        ("Love Interests", "Bonds"), ("Notes", "Notes"))
PAIRS = (("Story Arc Engine", "Character Depth"), ("Love Interests", "Notes"))
SEARCHED = ("name", "character_type", "personality", "backstory", "physical_description",
            "motivations", "fears", "speaking_style", "emotional_baseline", "want", "need",
            "lie_they_believe", "ghost", "character_arc", "moral_code", "worldview",
            "contradictions", "defining_relationship", "quirks")   # never secret or notes


def _c(token: str) -> str:
    return theme.color(token)


def _say(project: Any, text: str) -> str:
    try:
        from src.models import project_kind as pk
        return pk.say(project, text)
    except Exception:
        return text


# ── The list ─────────────────────────────────────────────────────────────

def matches(character: Any, query: str) -> bool:
    q = (query or "").strip().lower()
    if not q:
        return True
    parts = [str(getattr(character, f, "") or "") for f in SEARCHED]
    parts += [str(t) for t in (getattr(character, "personality_traits", None) or [])]
    return all(word in " ".join(parts).lower() for word in q.split())


_AVATARS: Dict[str, QPixmap] = {}


def avatar(path: str, size: int) -> Optional[QPixmap]:
    if not path:
        return None
    key = f"{path}|{size}"
    if key in _AVATARS:
        return _AVATARS[key]
    from pathlib import Path
    if not Path(path).exists():
        return None
    from PyQt6.QtGui import QImageReader
    r = QImageReader(path)
    s = r.size()
    if s.isValid():
        s.scale(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        r.setScaledSize(s)
    img = r.read()
    if img.isNull():
        return None
    pm = QPixmap.fromImage(img)
    _AVATARS[key] = pm
    return pm


class RowDelegate(QStyledItemDelegate):
    """A row: a round picture (or initials), the name, the role under it."""
    SIZE = 34

    def __init__(self, character_of, parent=None):
        super().__init__(parent)
        self.character_of = character_of

    def sizeHint(self, option, index):                       # noqa: N802 (Qt)
        return QSize(1, self.SIZE + 16)        # as wide as the list: never scrolls sideways

    def paint(self, painter, option, index):                  # noqa: N802 (Qt)
        c = self.character_of(index.data(Qt.ItemDataRole.UserRole))
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = option.rect.adjusted(3, 2, -3, -2)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        if selected:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(word_ink("primary-fill", "on-primary")))
            painter.drawRoundedRect(r, 6, 6)
        elif option.state & QStyle.StateFlag.State_MouseOver:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(_c("card")))
            painter.drawRoundedRect(r, 6, 6)
        circle = QRect(r.left() + 8, r.top() + (r.height() - self.SIZE) // 2, self.SIZE, self.SIZE)
        pic, big = (getattr(c, "image_path", "") or "") if c is not None else "", self.SIZE * 2
        from src.ui import quiet_pictures                   # SP.12: read in a moment; the initials till then
        pm = quiet_pictures.get(_AVATARS, f"{pic}|{big}", pic, lambda: avatar(pic, big), self)
        path = QPainterPath()
        path.addEllipse(circle.x(), circle.y(), circle.width(), circle.height())
        if pm is not None:
            painter.save()
            painter.setClipPath(path)
            src = QRect((pm.width() - pm.height()) // 2 if pm.width() > pm.height() else 0, 0,
                        min(pm.width(), pm.height()), min(pm.width(), pm.height()))
            painter.drawPixmap(circle, pm, src)
            painter.restore()
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.tint(_c("primary"), 0.3, "card")))
            painter.drawEllipse(circle)
            name = (index.data(Qt.ItemDataRole.DisplayRole) or "?").strip()
            initials = "".join(w[0] for w in name.split()[:2]).upper() or "?"
            f = QFont(option.font)
            f.setWeight(QFont.Weight.DemiBold)
            painter.setFont(f)
            painter.setPen(QColor(_c("text")))
            painter.drawText(circle, int(Qt.AlignmentFlag.AlignCenter), initials)
        x = circle.right() + 10
        fm = option.fontMetrics
        from src.ui import fonts
        mono = QFont(fonts.family("metric"))
        mono.setPixelSize(fonts.px("metric"))
        sfm = QFontMetrics(mono)
        role = (getattr(c, "character_type", "") or "").capitalize() if c is not None else ""
        top = r.top() + (r.height() - fm.height() - (sfm.height() + 2 if role else 0)) // 2
        painter.setFont(option.font)
        painter.setPen(QColor(_c("on-primary") if selected else _c("text")))
        name = fm.elidedText(index.data(Qt.ItemDataRole.DisplayRole) or "",
                             Qt.TextElideMode.ElideRight, r.right() - x - 6)
        painter.drawText(QRect(x, top, r.right() - x - 6, fm.height()),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), name)
        if role:
            painter.setFont(mono)
            painter.setPen(QColor(_c("on-primary") if selected else _c("ink_soft")))
            painter.drawText(QRect(x, top + fm.height() + 2, r.right() - x - 6, sfm.height()),
                             int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), role)
        painter.restore()


def list_tools(widget: Any, left_layout: Any, list_label: Any) -> None:
    """The search box, the count, the rows and the buttons' rows."""
    try:
        lst = widget.character_list

        def character_of(cid):
            return next((c for c in (getattr(widget, "characters", None) or [])
                         if getattr(c, "id", None) == cid), None)
        lst.setItemDelegate(RowDelegate(character_of, lst))
        lst.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lst.setMouseTracking(True)
        search = QLineEdit()
        search.setObjectName("characterSearch")
        search.setPlaceholderText(_say(getattr(widget, "_project", None),
                                       "Search characters…"))
        search.setClearButtonEnabled(True)
        search.setToolTip("Find a character by name, role, a trait or anything in their "
                          "record (not their secret or private notes).")
        count = QLabel("")
        count.setObjectName("characterCount")
        from src.ui import fonts
        fonts.give(count, "metric", f"color: {_c('ink_soft')};")
        at = left_layout.indexOf(lst)
        left_layout.insertWidget(at, search)
        head = QHBoxLayout()
        head.addStretch(1)
        head.addWidget(count)
        left_layout.insertLayout(at, head)
        widget.character_search, widget.character_count = search, count

        def refresh(*_):
            from PyQt6 import sip
            if sip.isdeleted(lst) or sip.isdeleted(search) or sip.isdeleted(count):
                return
            q = search.text()
            shown = 0
            for i in range(lst.count()):
                item = lst.item(i)
                c = character_of(item.data(Qt.ItemDataRole.UserRole))
                ok = c is None or matches(c, q)
                item.setHidden(not ok)
                shown += ok
            n = lst.count()
            project = getattr(widget, "_project", None)
            word = _say(project, "characters" if n != 1 else "character")
            count.setText(f"{shown} of {n} {word}" if q.strip() else f"{n} {word}")
        search.textChanged.connect(refresh)
        from src.ui.kept import kept
        again = kept(lst, refresh)
        lst.model().rowsInserted.connect(again)
        lst.model().rowsRemoved.connect(again)
        lst.model().modelReset.connect(again)
        widget.refresh_character_search = refresh
        refresh()
        # Add on its own row; Remove and Strengthen side by side under it.
        for i in range(left_layout.count()):
            inner = left_layout.itemAt(i).layout()
            if inner is None or inner.count() != 2:
                continue
            a, b = inner.itemAt(0).widget(), inner.itemAt(1).widget()
            strengthen = getattr(widget, "strengthen_btn", None)
            if a is None or b is None or strengthen is None:
                continue
            inner.removeWidget(b)
            left_layout.removeWidget(strengthen)
            row = QHBoxLayout()
            row.addWidget(b)
            row.addWidget(strengthen)
            left_layout.insertLayout(i + 1, row)
            break
        panel = lst.parentWidget()
        if panel is not None:
            panel.setMaximumWidth(300)
    except Exception as e:                       # the list stays as it was
        print(f"[characters page] list: {e}")


# ── A character's page ───────────────────────────────────────────────────

class _Tag(QObject):
    """Keeps a small label at its group box's top right."""

    def __init__(self, group: Any, words: str):
        super().__init__(group)
        from src.ui import fonts
        self.group = group
        self.label = QLabel(words, group)
        fonts.give(self.label, "eyebrow", f"color: {_c('ink_soft')}; background: transparent;")
        self.label.adjustSize()
        group.installEventFilter(self)
        self.place()

    def eventFilter(self, obj, event):                        # noqa: N802 (Qt)
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self.place()
        return False

    def place(self) -> None:
        self.label.adjustSize()
        self.label.move(max(0, self.group.width() - self.label.width() - 16), 14)
        self.label.raise_()


def _groups(root: Any) -> Dict[str, Any]:
    from PyQt6.QtWidgets import QGroupBox
    out = {}
    for g in kids(root, QGroupBox):
        t = g.title()
        for prefix, _tag in TAGS:
            if t.startswith(prefix) and prefix not in out:
                if prefix == "Personality" and t.startswith("Personality Arc"):
                    continue
                out[prefix] = g
                break
    return out


def _header(page: Any) -> QWidget:
    from src.ui.ui_kit import card
    head = card()
    head.setObjectName("uiCard")
    row = QHBoxLayout()
    words = QVBoxLayout()
    page.header_name = QLabel("")
    page.header_name.setProperty("subheading", True)
    words.addWidget(page.header_name)
    page.header_chips = QLabel("")
    page.header_chips.setTextFormat(Qt.TextFormat.RichText)
    words.addWidget(page.header_chips)
    row.addLayout(words, 1)
    page.header_actions = QHBoxLayout()
    page.header_actions.setSpacing(8)
    row.addLayout(page.header_actions)
    head.layout().addLayout(row)

    def chip(text: str, token: str) -> str:
        return (f"<span style='background:{theme.tint(_c(token), 0.18, 'card')};"
                f" color:{_c('text')}'>&nbsp;{html.escape(text)}&nbsp;</span>")

    def fill(*_):
        ch = getattr(page, "character", None)
        name = page.name_edit.text().strip() if hasattr(page, "name_edit") else ""
        page.header_name.setText(name or (getattr(ch, "name", "") or ""))
        bits = []
        role = page.type_combo.currentText() if hasattr(page, "type_combo") else ""
        if role:
            bits.append(chip(role, "primary"))
        arc = (getattr(ch, "character_arc", "") or "").strip()
        if arc:
            bits.append(chip(arc, "score-ready"))
        seen = getattr(page, "book_count", None)       # N.16 (c): once Across the book counted
        if seen is not None:
            n, total = seen
            words = _say(getattr(page, "_project", None),
                         f"in {n} of {total} chapter{'s' if total != 1 else ''}")
            bits.append(f"<span style='color:{_c('ink_soft')}'>{html.escape(words)}</span>")
        page.header_chips.setText("&nbsp; ".join(bits))
    if hasattr(page, "name_edit"):
        page.name_edit.textChanged.connect(fill)
    if hasattr(page, "type_combo"):
        page.type_combo.currentTextChanged.connect(fill)
    page.fill_header = fill
    fill()
    return head


def dress(page: Any, layout: Any, scroll: Any) -> None:
    """Arrange a character's page as the mock (both themes)."""
    try:
        groups = _groups(layout.parentWidget() or page)   # the page's content, not yet in its scroll
        # The page's own actions, from its foot to the header strip.
        head = _header(page)
        strengthen = getattr(page, "strengthen_char_btn", None)
        if strengthen is not None:
            at = layout.indexOf(strengthen)
            tail = []
            for i in range(at + 1, layout.count()):
                tail.append(layout.itemAt(i))
            for item in tail:
                w = item.widget()
                if w is not None:
                    layout.removeWidget(w)
                    page.header_actions.addWidget(w)
                elif item.layout() is not None:
                    sub = item.layout()
                    layout.removeItem(sub)
                    sub.setParent(None)
                    page.header_actions.addLayout(sub)
        layout.insertWidget(0, head)
        # The jump row.
        links = [f"<a href='{k}' style='color:{_c('link-ink')}; text-decoration:none'>{w}</a>"
                 for k, w in JUMP if k in groups]
        jump = QLabel(" · ".join(links))
        jump.setObjectName("characterJump")
        jump.setTextFormat(Qt.TextFormat.RichText)
        jump.setWordWrap(True)
        jump.setToolTip("Go straight to a part of the page.")

        def go(key: str) -> None:
            g = groups.get(key)
            if g is not None and scroll is not None:
                scroll.verticalScrollBar().setValue(max(0, g.mapTo(scroll.widget(),
                                                                  g.rect().topLeft()).y() - 8))
        jump.linkActivated.connect(go)
        layout.insertWidget(1, jump)
        page.jump_row = jump
        # Tags.
        for prefix, words in TAGS:
            if prefix in groups:
                _Tag(groups[prefix], words)
        # The picture beside its controls.
        image = groups.get("Character Image")
        label = getattr(page, "image_label", None)
        if image is not None and label is not None:
            il = image.layout()
            items = [il.itemAt(i) for i in range(il.count())]
            side = QVBoxLayout()
            side.setSpacing(8)
            for item in items:
                if item.widget() is label:
                    continue
                if item.widget() is not None:
                    w = item.widget()
                    il.removeWidget(w)
                    side.addWidget(w)
                elif item.layout() is not None:
                    sub = item.layout()
                    il.removeItem(sub)
                    sub.setParent(None)
                    side.addLayout(sub)
            side.addStretch(1)
            il.removeWidget(label)
            row = QHBoxLayout()
            row.setSpacing(16)
            row.addWidget(label, 0, Qt.AlignmentFlag.AlignTop)
            row.addLayout(side, 1)
            il.addLayout(row)
        # The short cards two across from 1200 px.
        from src.ui.revise_look import _columns
        for a, b in PAIRS:
            ga, gb = groups.get(a), groups.get(b)
            if ga is None or gb is None:
                continue
            at = layout.indexOf(ga)
            if at < 0 or layout.indexOf(gb) < 0:
                continue
            layout.removeWidget(ga)
            layout.removeWidget(gb)
            holder = QWidget()
            pair = QBoxLayout(QBoxLayout.Direction.LeftToRight, holder)
            pair.setContentsMargins(0, 0, 0, 0)
            pair.setSpacing(12)
            pair.addWidget(ga, 1, Qt.AlignmentFlag.AlignTop)
            pair.addWidget(gb, 1, Qt.AlignmentFlag.AlignTop)
            layout.insertWidget(at, holder)
            _columns(holder, pair, [1, 1])
    except Exception as e:                       # the page stays as it was
        print(f"[characters page] {e}")


# ── A chat change keeps the chosen character (A.1 part 1) ────────────────

def before_load(widget: Any) -> Dict[str, Any]:
    """Which character is chosen and where its page is scrolled, before the
    list is filled again. The open page's typing is written to the
    character first (as choosing another did before), unless the chat
    already did that and let the page go (``chat_reach_ui.keep_typing``):
    writing it after the chat's change would put the old words back."""
    from PyQt6 import sip
    lst = getattr(widget, "character_list", None)
    item = lst.currentItem() if lst is not None and not sip.isdeleted(lst) else None
    bar = widget.details_scroll.verticalScrollBar() if hasattr(widget, "details_scroll") else None
    keep = {"id": item.data(Qt.ItemDataRole.UserRole) if item is not None else None,
            "scroll": bar.value() if bar is not None else 0}
    page = getattr(widget, "current_character_widget", None)
    if page is not None and not sip.isdeleted(page):
        try:
            page.save_to_model()
        except RuntimeError:
            pass
    widget.current_character_widget = None
    return keep


def after_load(widget: Any, keep: Dict[str, Any]) -> None:
    """Choose the same character again (by id, so a renamed one stays
    chosen) and scroll its page back."""
    cid = (keep or {}).get("id")
    lst = widget.character_list
    for i in range(lst.count()):
        if lst.item(i).data(Qt.ItemDataRole.UserRole) == cid:
            lst.setCurrentRow(i)
            bar = widget.details_scroll.verticalScrollBar()
            value = keep.get("scroll", 0)
            from src.ui.soon import soon
            soon(lambda: bar.setValue(value), bar)
            return
    if cid is not None:                       # it is gone: show no stale page
        from src.ui.ui_kit import empty_state
        widget.details_scroll.setWidget(empty_state("Select or add a character"))


def counted(section: Any) -> None:
    """Across the book has read the book: the header strip says in how many
    chapters the character appears (N.16 (c): only once it has counted)."""
    page = getattr(section, "owner", None)
    a = getattr(section, "analysis", None)
    if page is None or a is None or not hasattr(page, "fill_header"):
        return
    books = getattr(a, "books", None) or []
    total = sum(getattr(b, "total", 0) for b in books)
    if not total:
        return
    page.book_count = (sum(len(b.appearances) for b in books), total)
    try:
        page.fill_header()
    except RuntimeError:
        pass
